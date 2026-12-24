"""
Render carousels and quote cards for one episode.

Usage:
  python tools/render.py episodes/<episode-folder>            # everything
  python tools/render.py episodes/<episode-folder> c1-framework  # one carousel

Reads:   <episode>/guest.md, <episode>/output/meta.json,
         <episode>/output/carousels/*.json, <episode>/output/quote-cards.json,
         <episode>/frames/frames.json (photo positions + shade levels)
Writes:  <episode>/output/designs/<id>/4x5/NN.png, 9x16/NN.png, <id>-linkedin.pdf
         <episode>/output/render-qc.json   (problems the OS must fix before finishing)
"""
import json, re, shutil, re, sys, pathlib
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = (ROOT / "templates" / "slides.html").as_uri()
ASSETS = (ROOT / "assets").as_uri()
NUMBERED = {"step", "lesson", "quote", "sign"}
SIZES = {"4x5": (1080, 1350, False), "9x16": (1080, 1920, True)}
SQUARE = {"1x1": (1200, 1200, False)}      # quote cards


def read_guest(ep):
    g = {}
    f = ep / "guest.md"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*-?\s*([A-Za-z_ ]+):\s*(.+)", line)
            if m:
                g[m.group(1).strip().lower().replace(" ", "_")] = m.group(2).strip()
    if "first_name" not in g and "name" in g:
        g["first_name"] = g["name"].split()[0]
    return g


def photo_url(ep, ref, frames_meta):
    """ref: index into carousel photos, a path relative to the episode, or 'host'."""
    if ref is None:
        return None, {}
    if isinstance(ref, str) and ref.startswith("host"):
        ep_host = sorted((ep / "frames").glob("host-*.jpg"))
        if ep_host:
            # "host" = first photo, "host:3" = third (wraps round if there are fewer)
            k = (int(ref.split(":")[1]) - 1) if ":" in ref else 0
            h = ep_host[k % len(ep_host)]
            return h.resolve().as_uri(), frames_meta.get(h.name, {})
        hosts = sorted((ROOT / "assets" / "host").glob("*.png")) + sorted((ROOT / "assets" / "host").glob("*.jpg"))
        return (hosts[0].as_uri() if hosts else None), {}
    p = (ep / ref)
    if not p.exists():
        return None, {"missing": str(ref)}
    return p.resolve().as_uri(), frames_meta.get(p.name, {})


def ranked_guest_frames(frames_meta, roomy=False):
    allg = [k for k in frames_meta if k.startswith("guest-")]
    if roomy:   # text-heavy slides need space above the head: skip photos where the head sits high in the frame
        ok = [k for k in allg if (frames_meta[k].get("ht") or 1) >= 0.35]
        if len(ok) >= 2:
            return ok
    return allg


def build_slides(ep, car, guest, meta, frames_meta, car_index=0):
    photos = car.get("photos") or []
    auto = False
    if not photos:
        # no photos chosen: give each carousel a different top-ranked frame
        ranked = ranked_guest_frames(frames_meta, roomy=car.get("template") != "qa-captions")
        if ranked:
            # each carousel starts on a different photo, and the slides cycle through the rest,
            # so no two neighbouring slides repeat the same shot
            k = car_index % len(ranked)
            photos = ["frames/" + r for r in ranked[k:] + ranked[:k]]
            auto = True
    n_host = len(list((ep / "frames").glob("host-*.jpg")))
    out, n = [], 0
    for si, s in enumerate(car["slides"]):
        s = dict(s)
        s.setdefault("template", car["template"])
        if s.get("kind") in NUMBERED and car.get("numbered", True):
            n += 1
            s["number"] = n                      # numbers are never typed by hand
        for key, pos_key in (("photo", "photo_pos"), ("photo_top", "pos_top"), ("photo_bottom", "pos_bottom")):
            if key in s:
                ref = s[key]
                if ref == "host" and n_host:
                    ref = f"host:{(car_index + si) % n_host + 1}"
                elif isinstance(ref, int):
                    if auto and ref == 0 and key != "photo_top":
                        ref = si % len(photos)
                    ref = photos[ref] if ref < len(photos) else None
                url, fm = photo_url(ep, ref, frames_meta)
                s[key] = url
                if fm.get("pos") and pos_key not in s:
                    s[pos_key] = fm["pos"]
                if key == "photo" and fm.get("ar") and fm.get("fx") is not None:
                    s["photo_geo"] = {"ar": fm["ar"], "fx": fm["fx"], "fy": fm["fy"], "fh": fm.get("fh"), "ht": fm.get("ht")}
                if key == "photo" and fm.get("shade") is not None and "shade" not in s:
                    s["shade"] = fm["shade"]
        if s.get("kind") == "cover" and car.get("name_label", True):
            s.setdefault("name", guest.get("name"))
            role = guest.get("role", "")
            if guest.get("company") and guest["company"].lower() not in role.lower():
                role = ", ".join(x for x in [role, guest["company"]] if x)
            s.setdefault("role", role)
        out.append(s)
    # CTA is always added by the system, never written by hand
    out.append({
        "template": car.get("cta_template", "cta-dotted"),
        "keyword": car.get("cta_keyword", "EPISODE"),
        "guest_first": guest.get("first_name", ""),
        "episode_title": meta.get("title", ""),
    })
    return out


def render_set(ctx, slides, outdir, label, qc, sizes=None):
    """One fresh page per slide so data never leaks between slides."""
    pngs = {}
    for size, (w, h, tall) in (sizes or SIZES).items():
        d = outdir / size
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.png"):          # a shorter carousel must not keep slides from an earlier version
            old.unlink()
        pngs[size] = []
        for i, s in enumerate(slides, 1):
            page = ctx.new_page()
            page.set_viewport_size({"width": w, "height": h})
            page.add_init_script(f"window.SLIDE = {json.dumps(dict(s, tall=tall, square=(w == h), assets=ASSETS))};")
            page.goto(TEMPLATE)
            page.wait_for_function("window.RENDER_DONE === true", timeout=20000)
            for problem in page.evaluate("window.QC"):
                qc.append({"asset": label, "slide": i, "size": size, "problem": problem})
            f = d / f"{i:02d}.png"
            page.screenshot(path=str(f), clip={"x": 0, "y": 0, "width": w, "height": h})
            pngs[size].append(f)
            page.close()
    return pngs


def safe(s, n=60):
    s = re.sub(r"[{}*]", "", str(s))
    s = re.sub(r'[\/:?"<>|]', "", s)
    return re.sub(r"\s+", " ", s).strip(" .")[:n].strip()


def export_pngs(out):
    """Tidy copy of every finished 4:5 PNG, named by topic, ready to post or upload:
    output/PNGs/01 <topic>/<topic> - 01 of 08.png ...  and output/PNGs/Quote cards/."""
    dest = out / "PNGs"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    n = 0
    for cf in sorted((out / "carousels").glob("*.json")):
        car = json.loads(cf.read_text(encoding="utf-8"))
        src = out / "designs" / car["id"] / "4x5"
        if car.get("status") == "rejected" or not src.exists():
            continue
        n += 1
        pngs = sorted(src.glob("*.png"))
        topic = safe(car.get("name") or car["slides"][0].get("headline", car["id"]))
        folder = dest / f"{n:02d} {topic}"
        folder.mkdir()
        short = safe(topic, 40)
        for i, f in enumerate(pngs, 1):
            shutil.copy(f, folder / f"{n:02d} {short} - {i:02d} of {len(pngs):02d}.png")
    qs = sorted((out / "designs" / "quote-cards").glob("*/1x1/01.png"))
    if qs:
        (dest / "Quote cards").mkdir()
        for i, f in enumerate(qs, 1):
            shutil.copy(f, dest / "Quote cards" / f"Quote card {i:02d}.png")


def make_sheet(out):
    """One small image per carousel row, all slides side by side (4x5 only)."""
    rows = []
    for d in sorted((out / "designs").glob("*")):
        if d.name == "quote-cards":
            pngs = sorted(d.glob("*/1x1/01.png"))
        else:
            pngs = sorted((d / "4x5").glob("*.png"))
        if pngs:
            rows.append(pngs)
    if not rows:
        return
    w, h = 180, 225
    cols = max(len(r) for r in rows)
    sheet = Image.new("RGB", (w * cols, h * len(rows)), "white")
    for y, r in enumerate(rows):
        for x, p in enumerate(r):
            im = Image.open(p).convert("RGB")
            im.thumbnail((w, h))                                   # keep square quote cards square
            sheet.paste(im, (x * w, y * h))
    sheet.save(out / "designs" / "_contact-sheet.jpg", quality=80)


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    only = sys.argv[2] if len(sys.argv) > 2 else None
    out = ep / "output"
    guest = read_guest(ep)
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8")) if (out / "meta.json").exists() else {}
    fm_file = ep / "frames" / "frames.json"
    frames_meta = json.loads(fm_file.read_text(encoding="utf-8")) if fm_file.exists() else {}
    qc = []
    if not guest.get("name"):
        qc.append({"asset": "guest.md", "problem": "guest.md missing or has no name. Name label left blank."})

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(device_scale_factor=1)

        for ci, cf in enumerate(sorted((out / "carousels").glob("*.json"))):
            car = json.loads(cf.read_text(encoding="utf-8"))
            if only and car["id"] != only:
                continue
            if car.get("status") == "rejected":
                continue
            slides = build_slides(ep, car, guest, meta, frames_meta, ci)
            if len(slides) > 20:
                qc.append({"asset": car["id"], "problem": f"{len(slides)} slides; Instagram allows 20."})
            outdir = out / "designs" / car["id"]
            pngs = render_set(ctx, slides, outdir, car["id"], qc)
            imgs = [Image.open(p).convert("RGB") for p in pngs["4x5"]]
            imgs[0].save(outdir / f"{car['id']}-linkedin.pdf", save_all=True, append_images=imgs[1:])

        qfile = out / "quote-cards.json"
        if qfile.exists() and (not only or only == "quote-cards"):
            quotes = json.loads(qfile.read_text(encoding="utf-8"))
            cuts = sorted((ep / "frames").glob("cutraw-[0-9][0-9].png"))
            role = guest.get("role", "")
            if guest.get("company") and guest["company"].lower() not in role.lower():
                role = ", ".join(x for x in [role, guest["company"]] if x)
            sub = ("Author, " + guest["book"]) if guest.get("book") else ""
            for qi, q in enumerate(quotes.get("cards", [])):
                cut = q.get("cutout") or (f"frames/{cuts[qi % len(cuts)].name}" if cuts else None)
                s = {"template": "quote-square", "quote": q["quote"], "name": guest.get("name", ""),
                     "role": role, "sub": sub, "variant": "a" if qi % 2 == 0 else "b",   # both designs, alternating
                     "cutout": (ep / cut).resolve().as_uri() if cut and (ep / cut).exists() else None}
                if cut and not (ep / cut).exists():
                    qc.append({"asset": q["id"], "problem": f"Cut-out not found: {cut}"})
                render_set(ctx, [s], out / "designs" / "quote-cards" / q["id"], q["id"], qc, SQUARE)
        browser.close()

    make_sheet(out)
    export_pngs(out)
    (out / "render-qc.json").write_text(json.dumps(qc, indent=2), encoding="utf-8")
    print(f"Rendered. {len(qc)} problem(s) logged in output/render-qc.json")
    for p in qc:
        print(" -", p)


if __name__ == "__main__":
    main()
