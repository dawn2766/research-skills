#!/usr/bin/env python3
"""Copy a venue template directory and replace every pointer with its real bytes.

Usage (from the templates/ directory, or with a path to this script):
    python resolve_pointers.py <Venue> <new-or-empty-directory>

Example:
    python resolve_pointers.py CVPR my_paper

Pointers are 3-line stub files that stand in for bytes stored once in _shared/.
This script resolves them through _shared/MANIFEST.json, which is the authority,
so it handles every extension and nested subdirectory (.tex/.sty/.cls/.bst/.bib/
.dtx/.ins/.png/.pdf/Makefile/...), unlike a shell glob over a few extensions.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE / "_shared"
MARKER = b"# Identical to _shared/"


def resolve(venue, dest):
    # Windows may open a case variant even though JSON keys are case-sensitive.
    key = venue.rstrip("/\\").casefold()
    matches = [p for p in HERE.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))
               and p.name.casefold() == key]
    if len(matches) != 1:
        sys.exit(f"error: unknown or ambiguous venue: {venue!r}")
    src = matches[0]
    dest = Path(dest).resolve()
    if HERE == dest or HERE in dest.parents:
        sys.exit("error: choose a destination outside the template library")
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        sys.exit(f"error: choose a new or empty directory to protect existing files: {dest}")
    try:
        with (SHARED / "MANIFEST.json").open(encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError) as exc:
        sys.exit(f"error: cannot read _shared/MANIFEST.json: {exc}")
    if not isinstance(manifest, dict):
        sys.exit("error: invalid _shared/MANIFEST.json")

    # Preflight before copying so an incomplete installation cannot silently
    # leave a three-line stub in place of a class, image, or nested example.
    resolved = {}
    files = 0
    for path in src.rglob("*"):
        if not path.is_file():
            continue
        files += 1
        rel = path.relative_to(HERE).as_posix()
        with path.open("rb") as stream:
            if stream.read(len(MARKER)) != MARKER:
                continue
            stub_target = stream.readline().rstrip()
            checksum = stream.readline().rstrip()
        mapping = manifest.get(rel)
        if not isinstance(mapping, str) or b"_shared/" + stub_target != mapping.encode("utf-8"):
            sys.exit(f"error: missing or mismatched template mapping for {rel}")
        target = (HERE / mapping).resolve()
        if target.parent != SHARED or not target.is_file():
            sys.exit(f"error: missing or invalid template mapping for {rel}")
        # Check the installed bytes, including on machines with line-ending conversion.
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if checksum != f"# sha256 {digest}".encode("ascii"):
            sys.exit(f"error: template checksum mismatch for {rel} in {mapping}")
        resolved[path] = target
    if not files or len(resolved) != sum(k.startswith(src.name + "/") for k in manifest):
        sys.exit(f"error: template library is incomplete for {src.name}")

    def copy_file(source, destination):
        return shutil.copy2(resolved.get(Path(source), source), destination)

    shutil.copytree(src, dest, dirs_exist_ok=True, copy_function=copy_file)
    return len(resolved)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    n = resolve(sys.argv[1], sys.argv[2])
    print("resolved {} pointer(s) into {}".format(n, sys.argv[2]))
