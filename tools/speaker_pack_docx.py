"""
Turn output/speaker-pack.md into a Word document Onyi can open, tweak and send to the speaker.

Usage:  python tools/speaker_pack_docx.py episodes/<episode-folder>
Writes: output/speaker-pack.docx  (also readable in Google Docs / Pages)
"""
import re, sys, pathlib
from docx import Document
from docx.shared import Pt, RGBColor


def add_runs(par, text):
    for i, chunk in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        r = par.add_run(chunk)
        r.bold = i % 2 == 1


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    src = ep / "output" / "speaker-pack.md"
    if not src.exists():
        print("No speaker-pack.md (solo episode?). Nothing to convert.")
        return
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    para = []

    def flush():
        if para:
            add_runs(doc.add_paragraph(), " ".join(para))
            para.clear()

    for line in src.read_text(encoding="utf-8").splitlines():
        s = line.rstrip()
        if s.startswith("# "):
            flush(); doc.add_heading(s[2:], 0)
        elif s.startswith("## "):
            flush(); doc.add_heading(s[3:], 1)
        elif s.startswith("### "):
            flush(); doc.add_heading(s[4:], 2)
        elif s.startswith("- "):
            flush(); add_runs(doc.add_paragraph(style="List Bullet"), s[2:])
        elif s.startswith("> "):
            flush(); p = doc.add_paragraph(); r = p.add_run(s[2:]); r.italic = True
        elif not s.strip():
            flush()
        else:
            # keep hard line breaks in short lines (sign-offs, "Hi Name,")
            if len(s) < 40:
                flush(); doc.add_paragraph(s)
            else:
                para.append(s)
    flush()
    out = ep / "output" / "speaker-pack.docx"
    doc.save(out)
    print("Wrote", out)


if __name__ == "__main__":
    main()
