"""
Cut snippet clips from the edited episode.

Usage:
  python tools/clips.py episodes/<episode-folder>

Reads  output/snippets.json   {"snippets":[{"id","in","out","hook","caption"}, ...]}
       final.mp4 (the edited episode; its timestamps match the transcript)
Writes output/clips/<id>.mp4  (same framing as the episode; vertical reframing is a later upgrade)
       Adds "actual_seconds" to each snippet and flags anything outside 60–120 seconds.
"""
import json, subprocess, sys, pathlib

VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v")


def secs(t):
    parts = [float(p) for p in str(t).split(":")]
    total = 0.0
    for p in parts:
        total = total * 60 + p
    return total


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    sf = ep / "output" / "snippets.json"
    if not sf.exists():
        print("No output/snippets.json yet.")
        return
    data = json.loads(sf.read_text(encoding="utf-8"))
    video = next((p for p in sorted(ep.iterdir()) if p.stem.lower() == "final" and p.suffix.lower() in VIDEO_EXT), None)
    if not video:
        print("NO FINAL VIDEO: add final.mp4 to cut clips. Snippet list is still in output/snippets.json.")
        return
    outdir = ep / "output" / "clips"
    outdir.mkdir(parents=True, exist_ok=True)
    problems = 0
    for s in data["snippets"]:
        start, end = secs(s["in"]), secs(s["out"])
        length = end - start
        s["actual_seconds"] = round(length)
        if not 60 <= length <= 120:
            s["flag"] = f"{length:.0f}s is outside 60–120s"
            problems += 1
        # 1s of padding each side: transcript times inside long answers are estimates
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, start - 1):.2f}", "-i", str(video),
                        "-t", f"{length + 2:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-c:a", "aac", "-b:a", "160k", str(outdir / f"{s['id']}.mp4")], check=True)
        print(f"Cut {s['id']}: {s['in']}–{s['out']} ({length:.0f}s)")
    sf.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done. {problems} clip(s) flagged for length.")


if __name__ == "__main__":
    main()
