"""
Pick the best photos of the guest (and host) for the slides.

Usage:
  python tools/frames.py episodes/<episode-folder> [--count 12]

Photos first: any .jpg/.jpeg/.png/.webp in the episode folder (or episode/photos/). A name containing
"host" or "onyi" is the host; anything else is the guest. Photos are NEVER cropped or zoomed here: the
renderer places the face (see fx/fy below) so the text never covers it and the picture stays sharp.

If there are no photos, it samples the video instead (first match wins):
  guest-raw.*   the guest's own Riverside track (best: clean background, no captions)
  final.*       the edited episode (fallback)
  host-raw.*    optional, used for the host photos

Writes:
  frames/guest-01.jpg ... frames/host-01.jpg ...
  frames/frames.json  {file: {pos, shade, score, ar, fx, fy, fh}}  ranked best first
      ar = width/height, fx/fy = where the face centre is (0-1), fh = face height (0-1)
"""
import json, subprocess, sys, tempfile, pathlib, shutil
import cv2
import numpy as np

VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
HOST_WORDS = ("host", "onyi")
FACE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
EYES = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye_tree_eyeglasses.xml")


def find(ep, stem):
    for p in sorted(ep.iterdir()):
        if p.stem.lower() == stem and p.suffix.lower() in VIDEO_EXT:
            return p
    return None


def duration(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(video)], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def sample(video, tmp, every):
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps=1/{every}",
                    "-q:v", "2", str(tmp / "f_%05d.jpg")], check=True)
    return sorted(tmp.glob("f_*.jpg"))


def detect_face(img):
    """Main face as fractions of the image: (x, y, face height). Second, looser pass for tilted heads or
    hands near the face. None if no face is found."""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = FACE.detectMultiScale(gray, 1.1, 6, minSize=(int(w * 0.05), int(w * 0.05)))
    if len(faces) == 0:
        faces = FACE.detectMultiScale(gray, 1.05, 3, minSize=(int(w * 0.05), int(w * 0.05)))
    if len(faces) == 0:
        return None
    x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
    return round((x + fw / 2) / w, 3), round((y + fh / 2) / h, 3), round(fh / h, 3)


def score_frame(path):
    img = cv2.imread(str(path))
    if img is None:
        return None
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = FACE.detectMultiScale(gray, 1.1, 6, minSize=(int(w * 0.08), int(w * 0.08)))
    if len(faces) == 0:
        return None
    x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])      # largest face = main speaker
    face = gray[y:y + fh, x:x + fw]
    sharp = cv2.Laplacian(face, cv2.CV_64F).var()
    eyes = EYES.detectMultiScale(face[: fh // 2 + fh // 6], 1.1, 5, minSize=(fw // 10, fw // 10))
    if sharp < 40 or len(eyes) < 2:                           # blurry or blinking
        return None
    size = (fw * fh) / (w * h)
    bright = float(gray.mean())
    score = min(sharp / 400, 1.0) * 0.45 + min(size / 0.08, 1.0) * 0.35 + 0.2
    cx, cy = (x + fw / 2) / w * 100, (y + fh / 2) / h * 100
    pos = f"{cx:.0f}% {max(0, cy - 12):.0f}%"
    shade = round(min(0.8, max(0.35, 0.35 + (bright - 90) / 200)), 2)
    return {"score": round(score, 3), "pos": pos, "shade": shade, "bright": round(bright)}


def head_top(img, fx):
    """Top of the hair as a fraction of photo height. The face detector's box starts at the forehead, 60-130px
    below the real hair, so text placed from it touches the head. Darker-than-wall pixels above the face = hair."""
    import cv2, numpy as np
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    s = 1350 / g.shape[0]
    g = cv2.resize(g, (round(g.shape[1] * s), 1350)).astype(float)
    cx, half = round(fx * g.shape[1]), round(0.11 * g.shape[1])
    sub = g[:, max(0, cx - half):cx + half]
    wall = np.median(sub[230:300])
    cnt = (sub < wall - 55)[:1000].sum(axis=1)
    for y in range(250, 990):                       # hair = a solid dark band, not a thin lamp rim
        if all(cnt[y + k] >= 40 for k in range(10)):
            return round(y / 1350, 4)
    return None


def add_geometry(c, img):
    c["ar"] = round(img.shape[1] / img.shape[0], 3)
    f = detect_face(img)
    if f:
        c["fx"], c["fy"], c["fh"] = f
        ht = head_top(img, f[0])
        if ht:
            c["ht"] = ht


def pick(video, prefix, outdir, count, meta):
    dur = duration(video)
    every = max(2, int(dur / 400)) if dur else 4              # ~400 samples max
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        cands = []
        for i, f in enumerate(sample(video, tmp, every)):
            s = score_frame(f)
            if s:
                s["t"] = i * every
                s["src"] = f
                cands.append(s)
        cands.sort(key=lambda c: -c["score"])
        chosen = []
        for c in cands:                                       # spread across the episode
            if all(abs(c["t"] - k["t"]) >= 20 for k in chosen):
                chosen.append(c)
            if len(chosen) == count:
                break
        for n, c in enumerate(chosen, 1):
            name = f"{prefix}-{n:02d}.jpg"
            src = c.pop("src")
            shutil.copy(src, outdir / name)
            add_geometry(c, cv2.imread(str(outdir / name)))
            meta[name] = c
        return len(chosen), len(cands)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ingest_stills(ep, outdir, meta):
    """Photos dropped in the episode folder (or episode/photos/). 'host' or 'onyi' in the name = the host,
    everything else = the guest. A photo with no detectable face is still kept."""
    found = {"guest": [], "host": []}
    for folder in (ep, ep / "photos"):
        if not folder.exists():
            continue
        for p in sorted(folder.iterdir()):
            if p.suffix.lower() in IMAGE_EXT and p.is_file():
                kind = "host" if any(w in p.stem.lower() for w in HOST_WORDS) else "guest"
                found[kind].append(p)
    for kind, files in found.items():
        scored = []
        for p in files:
            img = cv2.imread(str(p))
            if img is None:
                continue
            tmp = pathlib.Path(tempfile.mkdtemp()) / "x.jpg"
            cv2.imwrite(str(tmp), img)
            s = score_frame(tmp)
            if not s:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                bright = float(gray.mean())
                s = {"score": 0.1, "pos": "50% 25%", "bright": round(bright),
                     "shade": round(min(0.8, max(0.35, 0.35 + (bright - 90) / 200)), 2)}
            s["src"] = p
            scored.append(s)
        scored.sort(key=lambda c: -c["score"])
        for n, c in enumerate(scored, 1):
            name = f"{kind}-{n:02d}.jpg"
            img = cv2.imread(str(c.pop("src")))
            cv2.imwrite(str(outdir / name), img, [cv2.IMWRITE_JPEG_QUALITY, 95])   # original size, no crop
            add_geometry(c, img)
            meta[name] = c
        if scored:
            print(f"{kind.capitalize()}: used {len(scored)} uploaded photo(s)")
    return len(found["guest"]) + len(found["host"])


def main():
    ep = pathlib.Path(sys.argv[1]).resolve()
    count = int(sys.argv[sys.argv.index("--count") + 1]) if "--count" in sys.argv else 12
    outdir = ep / "frames"
    outdir.mkdir(exist_ok=True)
    meta = {}
    if ingest_stills(ep, outdir, meta):
        (outdir / "frames.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return
    guest = find(ep, "guest-raw") or find(ep, "final")
    if not guest:
        print("NO PHOTOS OR VIDEO: drop photos (or guest-raw.mp4) in the episode folder. Designs will use each template's own sample-tone background.")
        (outdir / "frames.json").write_text("{}", encoding="utf-8")
        return
    if guest.stem.lower() == "final":
        print("NOTE: using final.mp4. If it has the yellow background or captions, add guest-raw.mp4 for cleaner photos.")
    kept, usable = pick(guest, "guest", outdir, count, meta)
    print(f"Guest: kept {kept} of {usable} usable frames from {guest.name}")
    if kept < 3:
        print("WARNING: fewer than 3 good guest photos. Check lighting or add guest-raw.mp4.")
    host = find(ep, "host-raw")
    if host:
        k, u = pick(host, "host", outdir, 4, meta)
        print(f"Host: kept {k} of {u} usable frames")
    (outdir / "frames.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
