#!/usr/bin/env python3
"""Copy a venue template directory and replace every pointer with its real bytes.

Usage (from the templates/ directory, or with a path to this script):
    python resolve_pointers.py <Venue> <destination>

Example:
    python resolve_pointers.py CVPR my_paper

Pointers are 3-line stub files that stand in for bytes stored once in _shared/.
This script resolves them through _shared/MANIFEST.json, which is the authority,
so it handles every extension and nested subdirectory (.tex/.sty/.cls/.bst/.bib/
.dtx/.ins/.png/.pdf/Makefile/...), unlike a shell glob over a few extensions.
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "_shared")


def resolve(venue, dest):
    venue = venue.strip("/\\")
    if venue in ("", ".", "..", "_shared") or "/" in venue or "\\" in venue:
        sys.exit(f"error: invalid venue name: {venue!r}")
    src = os.path.join(HERE, venue)
    if not os.path.isdir(src):
        sys.exit(f"error: venue directory not found: {venue}")
    with open(os.path.join(SHARED, "MANIFEST.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    shutil.copytree(src, dest, dirs_exist_ok=True)
    prefix = venue + "/"
    count = 0
    for rel, target in manifest.items():
        if rel.startswith(prefix):
            shutil.copyfile(
                os.path.join(HERE, target.replace("/", os.sep)),
                os.path.join(dest, rel[len(prefix):].replace("/", os.sep)),
            )
            count += 1
    return count


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    n = resolve(sys.argv[1], sys.argv[2])
    print("resolved {} pointer(s) into {}".format(n, sys.argv[2]))
