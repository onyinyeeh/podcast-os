"""
Automated quality check. Run after writing and rendering. Exit code 1 = blocking problems.

Usage:
  python tools/qc.py episodes/<episode-folder>

Checks (each one exists because a real published asset got it wrong once):
  - guest name / company spelled exactly as guest.md        ("Gigi" vs "Gigii")
  - quotes and Q&A captions really appear in the transcript  (no invented quotes)
  - percentage maths adds up                                 ("10% of 10,000 = 100")
  - doubled words                                            ("helps you helps you")
  - banned phrases from system/voice.md, "link in bio"
  - CTA keyword is EPISODE or ALL
  - snippet length 60–120s, in < out
  - wrong pronouns for the guest
  - anything the renderer flagged (text overflow, missing images, text over face)
Writes output/qc-report.md
"""
import json, re, sys, pathlib, difflib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILLERS = {"like", "you", "know", "um", "uh", "sorry", "yeah", "right", "so", "okay", "ok", "mm", "hmm",
           "i", "mean", "actually", "basically", "literally", "just", "really", "the", "a", "and", "do", "get"}
PRONOUNS = {"she": {"he", "him", "his"}, "he": {"she", "her", "hers"}, "they": set()}


def words(t):
    return re.findall(r"[a-z0-9']+", t.lower().replace("’", "'"))


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in {"template", "photo", "photo_top", "photo_bottom", "photo_pos", "pos_top", "pos_bottom",
                         "kind", "id", "status", "cta_template", "format", "original", "approved_wording", "fixes", "edit_log"}:
                yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


def read_guest(ep):
    g = {}
    f = ep / "guest.md"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*-?\s*([A-Za-z_ ]+):\s*(.+)", line)
            if m:
                g[m.group(1).strip().lower()] = m.group(2).strip()
    return g


def in_transcript(quote, tw):
    """Quote words (minus fillers) must appear in order inside a short stretch of the transcript."""
    q = [w for w in words(quote) if w not in FILLERS]
    if len(q) < 3:
        return True
    first = q[0]
    for i, w in enumerate(tw):
        if w != first:
            continue
        j, k = i, 0
        limit = i + int(len(q) * 3) + 12
        while j < len(tw) and j < limit and k < len(q):
            if tw[j] == q[k]:
                k += 1
            j += 1
        if k >= len(q) * 0.9:
            return True
    return False


def secs(t):
    total = 0.0
    for p in str(t).split(":"):
        total = total * 60 + float(p)
    return total


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    out = ep / "output"
    block, warn = [], []
    guest = read_guest(ep)
    tfile = next((p for p in [ep / "transcript.txt", ep / "transcript.md"] if p.exists()), None)
    raw = tfile.read_text(encoding="utf-8") if tfile else ""
    # drop speaker/timestamp header lines so quotes that span an interruption still match
    raw = "\n".join(l for l in raw.splitlines() if not re.match(r"^.{1,60}\(\d+:\d+(:\d+)?\)\s*$", l.strip()))
    tw = words(raw)
    tw_nofill = [w for w in tw if w not in FILLERS]
    if not tfile:
        block.append("No transcript.txt in the episode folder.")

    # gather all published text
    texts = {}
    for cf in sorted((out / "carousels").glob("*.json")) if (out / "carousels").exists() else []:
        car = json.loads(cf.read_text(encoding="utf-8"))
        if car.get("status") == "rejected":
            continue
        texts[cf.name] = "\n".join(strings(car["slides"]))
        if car.get("cta_keyword", "EPISODE") not in {"EPISODE", "ALL"}:
            block.append(f"{cf.name}: CTA keyword must be EPISODE or ALL.")
        dd = out / "designs" / car.get("id", cf.stem)
        if dd.exists():                                  # stale slides from an earlier, longer version would be uploaded by mistake
            want = len(car["slides"]) + 1
            for sd in sorted(x for x in dd.iterdir() if x.is_dir()):
                have = len(list(sd.glob("*.png")))
                if have != want:
                    block.append(f"{cf.name}: designs/{dd.name}/{sd.name} has {have} slides but the carousel has {want} (incl. CTA). Stale or missing slides: re-render.")
        if car.get("numbered", True):                   # number badges must start on the first slide after the cover
            first = next((i for i, s in enumerate(car["slides"], 1) if s.get("kind") in {"step", "lesson", "quote", "sign"}), None)
            if first and first > 2:
                block.append(f"{cf.name}: number badges start on slide {first}, not slide 2. Set \"numbered\": false, or make every slide after the cover part of the list.")
        heads = [(i, re.sub(r"[{}]", "", s["headline"]).strip()) for i, s in enumerate(car["slides"], 1) if s.get("kind") != "cover" and s.get("headline")]
        seen = {}
        for i, h in heads:                              # same opening on two headlines = a repeated pattern (carousel-writing section 11)
            key = " ".join(re.sub(r"^[\d.\s]+", "", h).lower().split()[:2])
            if key and len(h.split()) <= 8 and car.get("template") != "dark-statement":
                seen.setdefault(key, []).append(i)
        for key, idx in seen.items():
            if len(idx) > 1 and not key[:1].isdigit():
                block.append(f"{cf.name}: headlines on slides {idx} all start \"{key}\". Repeated pattern, rewrite so each states its own point.")
        for i, h in heads:
            if re.match(r"^(what|why|how).*", h, re.I) and len(h.split()) <= 6 and not h.rstrip().endswith("?"):
                warn.append(f"{cf.name} slide {i}: headline \"{h}\" reads like a topic label. State the point instead.")
        for i, s in enumerate(car["slides"], 1):
            for field in ("quote", "caption"):          # caption = Q&A slides (host question or guest answer), always verbatim
                if field == "caption" and s.get("approved_wording"):
                    warn.append(f"{cf.name} slide {i}: caption is not verbatim; wording supplied by Onyi ({s['approved_wording']}).")
                    continue
                if field == "caption" and s.get("original"):    # edited for clarity (Onyi's Q&A rule 5): the ORIGINAL must be verbatim
                    if tw and not in_transcript(re.sub(r"[{}]", "", s["original"]), tw_nofill):
                        block.append(f"{cf.name} slide {i}: 'original' not found in transcript: \"{s['original'][:70]}\"")
                    orig_w = set(words(s["original"]))
                    added = sorted({w for w in words(s["caption"]) if w not in orig_w and len(w) > 3})
                    warn.append(f"{cf.name} slide {i}: caption edited for clarity" + (f"; words not in the original: {added}" if added else "") + ".")
                    continue
                if field == "caption" and s.get("fixes"):       # declared transcription fixes: undo exactly those swaps, then it must be verbatim
                    cap = s["caption"]
                    for old, new in s["fixes"]:
                        cap = cap.replace(new, old)
                    warn.append(f"{cf.name} slide {i}: caption has declared transcription fixes {s['fixes']}.")
                    if tw and not in_transcript(re.sub(r"[{}]", "", cap), tw_nofill):
                        block.append(f"{cf.name} slide {i}: caption not found in transcript even after undoing its declared fixes: \"{s['caption'][:70]}\"")
                    continue
                if s.get(field) and tw and not in_transcript(re.sub(r"[{}]", "", s[field]), tw_nofill):
                    block.append(f"{cf.name} slide {i}: {field} not found in transcript: \"{s[field][:70]}…\"")
            if s.get("said") and s.get("headline") and tw and not in_transcript(re.sub(r"[{}]", "", s["headline"]), tw_nofill):
                block.append(f"{cf.name} slide {i}: '{s['said']} said' line not found in transcript: \"{s['headline'][:70]}…\"")
    for name in ["speaker-pack.md", "captions.md", "titles.md"]:
        if (out / name).exists():
            texts[name] = (out / name).read_text(encoding="utf-8")
    qf = out / "quote-cards.json"
    if qf.exists():
        qs = json.loads(qf.read_text(encoding="utf-8"))
        texts["quote-cards.json"] = "\n".join(q["quote"] for q in qs.get("cards", []))
        for q in qs.get("cards", []):
            if tw and not in_transcript(re.sub(r"<br\s*/?>", " ", q["quote"]), tw_nofill):
                block.append(f"quote card {q['id']}: not found in transcript: \"{q['quote'][:70]}…\"")

    # names
    for field in ("name", "company"):
        target = guest.get(field)
        if not target:
            if field == "name":
                block.append("guest.md has no name.")
            continue
        parts = [p for p in re.findall(r"[A-Za-z][A-Za-z'-]+", target) if len(p) > 2]
        for fname, t in texts.items():
            # only capitalised words that are not sentence starts; possessives stripped
            cands = set(m.group(1) for m in re.finditer(r"(?<![.!?]\s)(?<!^)\b([A-Z][A-Za-z-]+)", t))
            cands = {re.sub(r"'s$", "", c) for c in cands}
            for w in cands:
                for p in parts:
                    if w != p and w.lower() != p.lower() and w[0].lower() == p[0].lower() and abs(len(w) - len(p)) <= 2 \
                            and difflib.SequenceMatcher(None, w.lower(), p.lower()).ratio() >= 0.8:
                        block.append(f"{fname}: '{w}' looks like a misspelling of '{p}' (guest.md).")
            if field == "company" and target.lower().split()[0] in t.lower() and target.lower() not in t.lower():
                warn.append(f"{fname}: company appears without its full name '{target}'.")

    # pronouns
    pr = guest.get("pronouns", "").lower().split("/")[0].strip()
    for fname in ("speaker-pack.md", "captions.md"):
        if fname in texts and pr in PRONOUNS:
            bad = [w for w in words(texts[fname]) if w in PRONOUNS[pr]]
            if bad:
                warn.append(f"{fname}: uses {sorted(set(bad))} but guest pronouns are {guest.get('pronouns')}. Check each use refers to someone else.")

    # banned phrases
    voice = (ROOT / "system" / "voice.md").read_text(encoding="utf-8") if (ROOT / "system" / "voice.md").exists() else ""
    banned = []
    if "## Banned phrases" in voice:
        sec = voice.split("## Banned phrases", 1)[1].split("\n## ", 1)[0]
        banned = [l[2:].strip().strip('"').lower() for l in sec.splitlines() if l.startswith("- ")]
    banned.append("link in bio")
    for fname, t in texts.items():
        low = t.lower()
        for b in banned:
            if b and b in low:
                block.append(f"{fname}: banned phrase \"{b}\".")
        for m in re.finditer(r"\b(\w+)\s+\1\b", low):
            if m.group(1) not in {"that", "had", "very", "really", "no", "bye"}:
                block.append(f"{fname}: doubled word \"{m.group(0)}\".")
        # maths: "X ... P% ... Y" in one sentence
        for sent in re.split(r"(?<=[.!?])\s+", t):
            pcts = re.findall(r"(\d+(?:\.\d+)?)\s?%", sent)
            nums = [float(n.replace(",", "")) for n in re.findall(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d+)(?!\s?%)(?![\d.])", sent)]
            if len(pcts) == 1 and len(nums) >= 2:
                p = float(pcts[0])
                if not any(abs(a * p / 100 - b) < 0.01 * max(b, 1) for a in nums for b in nums if a != b):
                    block.append(f"{fname}: check the maths: \"{sent.strip()[:110]}\"")
        if "[episode link]" in low:
            warn.append(f"{fname}: [EPISODE LINK] placeholder. Fill once links exist (add them to guest.md).")

    # snippets
    sf = out / "snippets.json"
    if sf.exists():
        for s in json.loads(sf.read_text(encoding="utf-8")).get("snippets", []):
            a, b = secs(s["in"]), secs(s["out"])
            if b <= a:
                block.append(f"snippet {s['id']}: out point is before in point.")
            elif not 60 <= b - a <= 120:
                block.append(f"snippet {s['id']}: {b - a:.0f}s long; must be 60–120s.")

    # renderer findings
    rq = out / "render-qc.json"
    if rq.exists():
        for p in json.loads(rq.read_text(encoding="utf-8")):
            msg = f"{p.get('asset')} slide {p.get('slide', '-')} ({p.get('size', '')}): {p['problem']}"
            (warn if p["problem"].startswith("NOTE") else block).append(msg)
    else:
        warn.append("Designs not rendered yet (no render-qc.json).")

    def dedupe(xs):
        seen, res = set(), []
        for x in xs:
            if x not in seen:
                seen.add(x)
                res.append(x)
        return res
    block, warn = dedupe(block), dedupe(warn)
    report = ["# QC report", "", f"**Blocking: {len(block)}** · Warnings: {len(warn)}", ""]
    report += ["## Blocking (must fix before finishing)"] + [f"- {b}" for b in block] + [""]
    report += ["## Warnings (go in the run report)"] + [f"- {w}" for w in warn]
    (out / "qc-report.md").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    sys.exit(1 if block else 0)


if __name__ == "__main__":
    main()
