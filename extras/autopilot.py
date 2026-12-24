"""
Autopilot: drop an episode into inbox/ and walk away.

Start it by double-clicking start-autopilot (Windows: start-autopilot.bat, Mac: start-autopilot.command).
Leave the window open (minimised is fine). It checks inbox/ every minute.

What you drop in inbox/:
  - a folder (any name) containing the transcript (.txt) and, if you have them,
    the videos and guest.md
  - or just a transcript .txt file on its own
When files stop changing for 2 minutes (so half-copied videos aren't picked up),
it moves them into episodes/ and runs Claude Code on the full pipeline.
Each run's log goes to episodes/<folder>/output/autopilot-log.txt
"""
import pathlib, shutil, subprocess, sys, time, datetime, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
INBOX, EPISODES = ROOT / "inbox", ROOT / "episodes"
STABLE_SECONDS = 120
MODEL = "sonnet"


def snapshot(p):
    files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()]
    return tuple(sorted((str(f), f.stat().st_size, int(f.stat().st_mtime)) for f in files))


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "episode"


def claim(item):
    stamp = datetime.date.today().strftime("%Y-%m")
    dest = EPISODES / f"{stamp}-{slug(item.stem if item.is_file() else item.name)}"
    n = 2
    while dest.exists():
        dest = dest.with_name(f"{dest.name}-{n}")
        n += 1
    dest.mkdir(parents=True)
    if item.is_file():
        shutil.move(str(item), dest / "transcript.txt")
    else:
        for f in item.iterdir():
            shutil.move(str(f), dest / f.name)
        item.rmdir()
        txts = [f for f in dest.glob("*.txt")]
        if txts and not (dest / "transcript.txt").exists():
            max(txts, key=lambda f: f.stat().st_size).rename(dest / "transcript.txt")
    return dest


def run(dest):
    (dest / "output").mkdir(exist_ok=True)
    log = dest / "output" / "autopilot-log.txt"
    prompt = (f"Run the full Podcast OS pipeline in CLAUDE.md on episodes/{dest.name}. "
              "The files were just moved from the inbox, so first name the videos final.mp4 / guest-raw.mp4 / "
              "host-raw.mp4 by best guess if they have other names. Never ask questions. "
              "Finish every step including learning, then write the 5-line summary.")
    # Sonnet keeps runs efficient; change to "opus" for richer writing if your plan allows
    cmd = ["claude", "-p", prompt, "--model", MODEL, "--permission-mode", "acceptEdits"]
    print(f"[{time.strftime('%H:%M')}] Running {dest.name} …")
    with open(log, "w", encoding="utf-8") as fh:
        res = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, shell=(sys.platform == "win32"))
    ok = (dest / "output" / "run-report.md").exists()
    print(f"[{time.strftime('%H:%M')}] {'Done' if ok else 'Stopped early'}: {dest.name}. "
          f"{'Open output/run-report.md' if ok else 'See output/autopilot-log.txt, or run /new-episode ' + dest.name + ' in VS Code.'}")
    return res.returncode


def main():
    INBOX.mkdir(exist_ok=True)
    print("Autopilot on. Drop episodes into the inbox folder. Leave this window open.")
    seen = {}
    while True:
        now = time.time()
        for item in list(INBOX.iterdir()):
            if item.name.startswith(".") or item.name.lower() == "readme.txt":
                continue
            if item.is_file() and item.suffix.lower() != ".txt":
                continue
            snap = snapshot(item)
            prev = seen.get(item.name)
            if not prev or prev[0] != snap:
                seen[item.name] = (snap, now)
                continue
            if now - prev[1] >= STABLE_SECONDS:
                seen.pop(item.name, None)
                has_txt = item.is_file() or any(f.suffix.lower() == ".txt" for f in item.rglob("*"))
                if not has_txt:
                    continue
                run(claim(item))
        time.sleep(60)


if __name__ == "__main__":
    main()
