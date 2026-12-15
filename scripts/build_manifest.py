#!/usr/bin/env python3
"""Import menorah photos and build resources/manifest.js.

Usage:
    python3 scripts/build_manifest.py --sort PHOTO.jpg ...
        Import photos: read the EXIF capture time, then write
          resources/<year>/<YYYY-MM-DD_HHMMSS>.jpg         (web size, 2400px)
          resources/<year>/thumbs/<YYYY-MM-DD_HHMMSS>.jpg  (grid size, 800px)
        Exact duplicates are skipped. Then rebuild the manifest.
    python3 scripts/build_manifest.py
        Rebuild the manifest only.

Videos: convert to resources/<year>/<YYYY-MM-DD_HHMMSS>.mp4 with ffmpeg and
put a poster frame at resources/<year>/thumbs/<same name>.jpg (see README).

Resizing uses macOS `sips`. The manifest is a JS file (not JSON) so
index.html also works when opened from file://.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "resources"
EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".webm"}
FULL_PX, THUMB_PX = 2400, 800
EXIF_TIME = re.compile(rb"((?:19|20)\d{2}):(\d{2}):(\d{2}) (\d{2}):(\d{2}):(\d{2})")
NAME_TIME = re.compile(r"^(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})(\d{2})")


def capture_time(path: Path):
    """Earliest EXIF timestamp in the file header, as (YYYY-MM-DD, HHMMSS).

    Edited photos carry both the capture time and a later edit time; the
    earliest one is the capture time.
    """
    head = path.read_bytes()[:256 * 1024]
    stamps = sorted({m.groups() for m in EXIF_TIME.finditer(head)})
    if not stamps:
        return None
    y, mo, d, h, mi, s = (x.decode() for x in stamps[0])
    return f"{y}-{mo}-{d}", f"{h}{mi}{s}"


def resize(src: Path, dest: Path, px: int):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("sips"):
        subprocess.run(
            ["sips", "-Z", str(px), "-s", "format", "jpeg",
             "-s", "formatOptions", "82", str(src), "--out", str(dest)],
            check=True, capture_output=True)
    else:
        shutil.copy2(src, dest)


def existing_hashes():
    hashes = set()
    for f in RES.glob("*/.sources"):
        hashes.update(f.read_text().split())
    return hashes


def import_files(files):
    seen = existing_hashes()
    for f in map(Path, files):
        if f.suffix.lower() not in EXTS:
            print(f"skip (not an image): {f}")
            continue
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        if digest in seen:
            print(f"skip (duplicate): {f}")
            continue
        t = capture_time(f)
        if not t:
            print(f"skip (no capture date): {f}")
            continue
        date, hms = t
        ydir = RES / date[:4]
        name = f"{date}_{hms}.jpg"
        n = 2
        while (ydir / name).exists():
            name = f"{date}_{hms}-{n}.jpg"
            n += 1
        resize(f, ydir / name, FULL_PX)
        resize(f, ydir / "thumbs" / name, THUMB_PX)
        with open(ydir / ".sources", "a") as fh:
            fh.write(digest + "\n")
        seen.add(digest)
        print(f"{f.name} -> {(ydir / name).relative_to(ROOT)}")


def build():
    years = {}
    for ydir in sorted(p for p in RES.iterdir() if p.is_dir() and p.name.isdigit()):
        photos = []
        for img in sorted(ydir.iterdir()):
            is_video = img.suffix.lower() in VIDEO_EXTS
            if not is_video and img.suffix.lower() not in EXTS:
                continue
            m = NAME_TIME.match(img.stem)
            thumb = ydir / "thumbs" / (img.stem + ".jpg" if is_video else img.name)
            photos.append({
                "type": "video" if is_video else "photo",
                "src": f"resources/{ydir.name}/{img.name}",
                "thumb": f"resources/{ydir.name}/thumbs/{thumb.name}" if thumb.exists()
                         else f"resources/{ydir.name}/{img.name}",
                "date": m.group(1) if m else (None if is_video else (capture_time(img) or (None,))[0]),
                "time": f"{m.group(2)}:{m.group(3)}" if m else None,
            })
        if photos:
            years[ydir.name] = photos
    out = RES / "manifest.js"
    out.write_text("window.MENORAHS = " + json.dumps(years, indent=2) + ";\n")
    n = sum(len(v) for v in years.values())
    print(f"wrote {out.relative_to(ROOT)}: {n} photos in {len(years)} years")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--sort":
        import_files(sys.argv[2:])
    build()
