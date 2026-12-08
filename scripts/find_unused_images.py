#!/usr/bin/env python3
"""
List photographs in assets/images that nothing on the site points at.

These are usually left behind when someone uploads a photo, changes their
mind, and uploads a different one. They never appear on the site but they
are still stored and deployed.

This script only REPORTS. It never deletes anything, because an image may
have been uploaded deliberately, ready to be used in a moment.

Run by hand:  python3 scripts/find_unused_images.py
"""

import json
import os
import sys

IMAGE_DIR = "assets/images"
CONTENT_DIR = "content"


def referenced_names():
    """Every image filename mentioned anywhere in content/ or the HTML pages."""
    blobs = []

    if os.path.isdir(CONTENT_DIR):
        for name in os.listdir(CONTENT_DIR):
            if name.endswith(".json"):
                with open(os.path.join(CONTENT_DIR, name)) as fh:
                    blobs.append(fh.read())

    for name in os.listdir("."):
        if name.endswith(".html"):
            with open(name) as fh:
                blobs.append(fh.read())

    for sub in ("css", "js"):
        if os.path.isdir(sub):
            for name in os.listdir(sub):
                with open(os.path.join(sub, name)) as fh:
                    blobs.append(fh.read())

    return "\n".join(blobs)


def main():
    if not os.path.isdir(IMAGE_DIR):
        print(f"No {IMAGE_DIR} directory.")
        return 0

    haystack = referenced_names()
    unused = []

    for name in sorted(os.listdir(IMAGE_DIR)):
        path = os.path.join(IMAGE_DIR, name)
        if not os.path.isfile(path) or name.startswith("."):
            continue
        if name == "README.txt":
            continue
        if name not in haystack:
            unused.append((name, os.path.getsize(path)))

    if not unused:
        print("Every image is in use. Nothing to clean up.")
        return 0

    total = sum(size for _, size in unused)
    print(f"{len(unused)} image(s) are not used anywhere ({total/1048576:.1f} MB):\n")
    for name, size in unused:
        print(f"  {size/1024:7.0f} KB  {name}")
    print("\nNothing was deleted. Remove any you are sure about with:")
    print("  git rm \"assets/images/<filename>\"")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"\n### {len(unused)} unused image(s), {total/1048576:.1f} MB\n\n")
            fh.write("Not deleted automatically. Review when convenient.\n\n")
            for name, size in unused:
                fh.write(f"- `{name}` — {size/1024:.0f} KB\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
