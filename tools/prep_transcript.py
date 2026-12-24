"""
Shrink the transcript before Claude reads it (saves usage on every run).
Merges a speaker's broken-up lines, drops "Mm-hmm"/"Yeah" interjections, keeps timestamps.

Usage: python tools/prep_transcript.py episodes/<episode-folder>
Writes: transcript-clean.txt  (Claude reads this; the original stays the source for quote checks)
"""
import re, sys, pathlib

HDR = re.compile(r"^(.+?) \((\d+:\d+(?::\d+)?)\)\s*$")
FILLER = re.compile(r"^((mm-?hmm|mm+|hmm+|yeah|yes|okay|ok|right|wow|exactly|true|sure|uh-huh|oh|nice|god|my god)[.,!?\s]*)+$", re.I)


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    src = ep / "transcript.txt"
    turns, cur = [], None
    for line in src.read_text(encoding="utf-8").splitlines():
        m = HDR.match(line.strip())
        if m:
            cur = [m.group(1).strip(), m.group(2), []]
            turns.append(cur)
        elif line.strip() and cur:
            cur[2].append(line.strip())
    if not turns:                                   # unknown format: copy as is
        (ep / "transcript-clean.txt").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        print("Transcript format not recognised; copied unchanged.")
        return
    out = []
    for who, t, lines in turns:
        text = " ".join(lines)
        if FILLER.match(text):
            continue
        if out and out[-1][0] == who:
            out[-1][2] += " " + text
        else:
            out.append([who, t, text])
    clean = "\n\n".join(f"[{t}] {who}: {text}" for who, t, text in out)
    (ep / "transcript-clean.txt").write_text(clean, encoding="utf-8")
    before, after = len(src.read_text(encoding="utf-8")), len(clean)
    print(f"transcript-clean.txt: {after:,} characters (was {before:,}, {100 - after * 100 // before}% smaller)")


if __name__ == "__main__":
    main()
