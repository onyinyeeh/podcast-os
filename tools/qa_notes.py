"""
Write the editor's note for Q&A carousels (Onyi's rule: show every break found, how it was fixed, and every edited caption).

Usage: python tools/qa_notes.py episodes/<episode-folder>
Reads output/carousels/*.json where format == "qa". Each carousel may carry
  "edit_log": {"breaks": [{"slide": "...", "break": "...", "fix": "..."}], "flags": ["..."]}
and each edited slide carries "original" (the exact transcript wording) next to its edited "caption".
Writes output/qa-edit-notes.md
"""
import json, sys, pathlib


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    out = ep / "output"
    lines = ["# Q&A editor's notes", "", "What the stranger read-through found, how each break was fixed, and every caption edited (original next to edited).", ""]
    for cf in sorted((out / "carousels").glob("*.json")):
        c = json.loads(cf.read_text(encoding="utf-8"))
        if c.get("format") != "qa" or c.get("status") == "rejected":
            continue
        lines += [f"## {c.get('name', cf.stem)}  (`{cf.name}`, source {c.get('source', '')})", ""]
        log = c.get("edit_log", {})
        lines.append("**Breaks found and how they were fixed**")
        for b in log.get("breaks", []):
            lines.append(f"- {b.get('slide', '')}: {b.get('break', '')} -> **{b.get('fix', '')}**")
        if not log.get("breaks"):
            lines.append("- none found")
        flags = log.get("flags", [])
        if flags:
            lines += ["", "**Flags for Onyi**"] + [f"- {f}" for f in flags]
        edited = [(i, s) for i, s in enumerate(c["slides"], 1) if s.get("original")]
        lines += ["", "**Captions edited (original -> edited)**"]
        for i, s in edited:
            lines += [f"- Slide {i}", f"  - original: {s['original']}", f"  - edited:   {s['caption']}"]
        if not edited:
            lines.append("- none: every caption is word for word from the transcript")
        lines.append("")
    (out / "qa-edit-notes.md").write_text("\n".join(lines), encoding="utf-8")
    print("Wrote", out / "qa-edit-notes.md")


if __name__ == "__main__":
    main()
