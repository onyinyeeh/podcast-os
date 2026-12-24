"""
Cut the guest out of their background (for the quote card and resources cover).

Usage:
  python tools/cutout.py episodes/<episode-folder> [--count 3]

Reads frames/frames.json (best first), writes:
  frames/cutout-01.png          transparent background (quote card)
  frames/cutout-01-outline.png  with a white sticker outline (resources cover)
Rejects cut-outs that look broken (too little or too much of the frame kept,
or a ragged edge) and moves on to the next-best frame.
"""
import json, sys, pathlib
import numpy as np
import cv2
from PIL import Image
from rembg import remove, new_session


def quality(alpha):
    a = (alpha > 128).astype(np.uint8)
    cover = a.mean()
    if not 0.08 < cover < 0.75:
        return False, f"kept {cover:.0%} of frame"
    cnts, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return False, "no subject found"
    big = max(cnts, key=cv2.contourArea)
    hull = cv2.convexHull(big)
    solidity = cv2.contourArea(big) / max(cv2.contourArea(hull), 1)
    if solidity < 0.6:
        return False, f"ragged edge (solidity {solidity:.2f})"
    if len(cnts) > 1 and sum(cv2.contourArea(c) for c in cnts if c is not big) > 0.15 * cv2.contourArea(big):
        return False, "stray pieces of background kept"
    return True, "ok"


def fill_holes(alpha):
    """Patterned clothes (polka dots, stripes) can get punched out. Fill any hole inside the person."""
    m = (alpha > 128).astype(np.uint8) * 255
    flood = m.copy()
    h, w = m.shape
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(flood, mask, (0, 0), 255)
    holes = cv2.bitwise_not(flood)
    return np.maximum(alpha, holes)


def portrait(cut, ratio=0.85):
    """Trim wide shoulders so the head stays large in a portrait slot."""
    w, h = cut.size
    if w / h <= ratio:
        return cut
    a = np.array(cut.split()[-1])
    top = a[: max(1, h // 4)]
    cols = np.where(top.max(axis=0) > 128)[0]
    cx = int(cols.mean()) if len(cols) else w // 2
    nw = int(h * ratio)
    left = min(max(0, cx - nw // 2), w - nw)
    return cut.crop((left, 0, left + nw, h))


def outline(img, px=14):
    a = np.array(img.split()[-1])
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px * 2 + 1, px * 2 + 1))
    grown = cv2.dilate(a, k)
    base = Image.new("RGBA", img.size, (255, 255, 255, 0))
    base.putalpha(Image.fromarray(grown))
    white = Image.new("RGBA", img.size, (255, 255, 255, 255))
    base = Image.composite(white, base, Image.fromarray(grown))
    base.alpha_composite(img)
    return base


def crisp(rgba, lo=0.30, hi=0.70, erode=3, blur=0.7):
    """Turn a soft matte into a clean edge: steepen the alpha, keep only the main person, shave a pixel or two,
    antialias lightly, and recolour edge pixels from the solid interior so no halo from the old background shows."""
    a = np.array(rgba.split()[-1]).astype(np.float32) / 255
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    a = t * t * (3 - 2 * t)
    hard = (a > 0.5).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(hard)
    if n > 1:
        a = a * (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])))
    if erode:
        a = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=erode)
    a = cv2.GaussianBlur(a, (0, 0), blur)
    rgb = np.array(rgba.convert("RGB")).astype(np.float32)
    inner = cv2.erode((a > 0.98).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    src = np.where(inner[..., None], rgb, 0).astype(np.float32)
    fill = cv2.GaussianBlur(src, (0, 0), 5) / (cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 5)[..., None] + 1e-4)
    edge = ((a > 0.02) & (a < 0.98))[..., None]
    rgb = np.where(edge, fill, rgb)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA")


def best_session():
    """BiRefNet-portrait gives much cleaner hair and hand edges (about 1 GB, downloaded once). Falls back to the small model."""
    try:
        return new_session("birefnet-portrait"), True
    except Exception as e:
        print(f"Note: cleaner cut-out model unavailable ({str(e)[:60]}); using the small one.")
        return new_session("u2net_human_seg"), False


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    count = int(sys.argv[sys.argv.index("--count") + 1]) if "--count" in sys.argv else 3
    fdir = ep / "frames"
    meta_f = fdir / "frames.json"
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    guests = [k for k in meta if k.startswith("guest-")]
    if not guests:
        print("NO FRAMES: run tools/frames.py first. Quote cards will render without a cut-out.")
        return
    session = new_session("u2net_human_seg")
    fine, is_fine = best_session()
    made = 0
    for name in guests:
        img = Image.open(fdir / name).convert("RGB")
        cut = remove(img, session=session, post_process_mask=True)
        cut.putalpha(Image.fromarray(fill_holes(np.array(cut.split()[-1]))))
        ok, why = quality(np.array(cut.split()[-1]))
        if not ok:
            print(f"Skipped {name}: {why}")
            continue
        made += 1
        if is_fine:
            raw = crisp(remove(img, session=fine))                       # quote cards: clean hair and hand edges
        else:
            raw = remove(img, session=session, post_process_mask=True)   # fallback: no hole-filling, light edge clean-up
            al = np.array(raw.split()[-1])
            n, lab, stats, _ = cv2.connectedComponentsWithStats((al > 128).astype(np.uint8))
            if n > 1:
                keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
                al = np.where(lab == keep, al, 0).astype(np.uint8)
            al = cv2.erode(al, np.ones((3, 3), np.uint8), iterations=1)
            al = cv2.GaussianBlur(al, (0, 0), 1.1)
            raw.putalpha(Image.fromarray(al))
        raw.crop(raw.getbbox()).save(fdir / f"cutraw-{made:02d}.png")   # used by the square quote cards
        cut = cut.crop(cut.getbbox())
        cut = portrait(cut)
        cut.save(fdir / f"cutout-{made:02d}.png")
        outline(cut).save(fdir / f"cutout-{made:02d}-outline.png")
        meta[f"cutout-{made:02d}.png"] = {"from": name}
        if made == count:
            break
    meta_f.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Made {made} cut-out(s).")
    if made == 0:
        print("WARNING: no clean cut-out. Quote cards will render without the guest photo.")


if __name__ == "__main__":
    main()
