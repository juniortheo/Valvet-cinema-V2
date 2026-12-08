#!/usr/bin/env python3
"""
Shrink any oversized photograph in assets/images.

Runs automatically in GitHub Actions after someone uploads through the site
manager, so a 5 MB photo straight off a phone never reaches visitors. Safe to
run by hand too:  python3 scripts/compress_images.py

An image is left completely alone once it is under both limits, so repeated
runs never re-compress the same file and never degrade quality.
"""

import os
import sys

from PIL import Image, ImageOps

IMAGE_DIR = "assets/images"
MAX_EDGE = 2000           # longest side, pixels
MAX_BYTES = 400 * 1024    # 400 KB
MIN_QUALITY = 62
MIN_EDGE = 1400          # never shrink smaller than this
START_QUALITY = 82
EXTS = (".jpg", ".jpeg", ".png", ".webp")


def needs_work(path):
    """True if the file is bigger than our limits in bytes or pixels."""
    if os.path.getsize(path) > MAX_BYTES:
        return True
    try:
        with Image.open(path) as im:
            w, h = ImageOps.exif_transpose(im).size
        return max(w, h) > MAX_EDGE
    except Exception:
        return False


def compress(path):
    """Shrink the file IN PLACE, keeping its exact name and format.

    The filename must never change. The site manager writes the uploaded
    filename straight into content/*.json, so renaming the file here -- even
    just changing .JPG to .jpg -- would leave a broken image on the live site.
    """
    before = os.path.getsize(path)
    ext = os.path.splitext(path)[1].lower()
    fmt = "PNG" if ext == ".png" else "WEBP" if ext == ".webp" else "JPEG"

    with Image.open(path) as raw:
        im = ImageOps.exif_transpose(raw)
        im = im.convert("RGBA" if fmt == "PNG" else "RGB")
        im.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)

        if fmt == "PNG":
            im.save(path, "PNG", optimize=True)
        else:
            quality = START_QUALITY
            im.save(path, fmt, quality=quality, optimize=True, progressive=(fmt == "JPEG"))
            while os.path.getsize(path) > MAX_BYTES and quality > MIN_QUALITY:
                quality -= 6
                im.save(path, fmt, quality=quality, optimize=True, progressive=(fmt == "JPEG"))

            # Quality alone could not get it under the limit, so step the
            # dimensions down too. Without this the next run would find the
            # same file still oversized and compress it again, losing a
            # little quality every time.
            while os.path.getsize(path) > MAX_BYTES and max(im.size) > MIN_EDGE:
                im.thumbnail((int(max(im.size) * 0.85),) * 2, Image.LANCZOS)
                im.save(path, fmt, quality=MIN_QUALITY, optimize=True,
                        progressive=(fmt == "JPEG"))

    return before, os.path.getsize(path), path


def main():
    if not os.path.isdir(IMAGE_DIR):
        print(f"No {IMAGE_DIR} directory; nothing to do.")
        return 0

    saved = 0
    touched = []

    for name in sorted(os.listdir(IMAGE_DIR)):
        path = os.path.join(IMAGE_DIR, name)
        if not os.path.isfile(path) or not name.lower().endswith(EXTS):
            continue
        if not needs_work(path):
            continue

        before, after, target = compress(path)
        saved += before - after
        touched.append((name, before, after, os.path.basename(target)))
        print(f"  {name}: {before/1048576:.2f} MB -> {after/1024:.0f} KB")

    if not touched:
        print("Every image is already within limits. Nothing changed.")
        return 0

    print(f"\nCompressed {len(touched)} image(s), saving {saved/1048576:.1f} MB.")

    # Leave a note for the Actions summary, if we are running in CI
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"### Compressed {len(touched)} image(s)\n\n")
            fh.write(f"Saved **{saved/1048576:.1f} MB**.\n\n")
            fh.write("| File | Before | After |\n|---|---|---|\n")
            for name, before, after, _ in touched:
                fh.write(f"| `{name}` | {before/1048576:.2f} MB | {after/1024:.0f} KB |\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
