#!/usr/bin/env python3
"""Tests for venue template pointer manifest integrity and resolve_pointers.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "assets" / "templates"
SHARED = TEMPLATES / "_shared"
MARKER = b"# Identical to _shared/"

sys.path.insert(0, str(TEMPLATES))
import resolve_pointers  # noqa: E402


class TestVenueTemplates(unittest.TestCase):
    def test_manifest_integrity(self) -> None:
        manifest_path = SHARED / "MANIFEST.json"
        self.assertTrue(manifest_path.is_file(), "MANIFEST.json missing")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertGreater(len(manifest), 0)

        for rel, target in manifest.items():
            src = TEMPLATES / rel
            dst = TEMPLATES / target
            self.assertTrue(src.is_file(), f"manifest pointer missing: {rel}")
            self.assertTrue(dst.is_file(), f"manifest target missing: {target}")
            with src.open("rb") as f:
                self.assertTrue(
                    f.read(len(MARKER)) == MARKER,
                    f"manifest entry is not a pointer stub: {rel}",
                )

        for path in TEMPLATES.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(TEMPLATES).as_posix()
            if rel.startswith("_shared/") or "/" not in rel:
                continue
            with path.open("rb") as f:
                if f.read(len(MARKER)) == MARKER:
                    self.assertIn(rel, manifest, f"untracked pointer file: {rel}")

    def test_resolve_normal_venue(self) -> None:
        manifest = json.loads((SHARED / "MANIFEST.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "cvpr_out"
            count = resolve_pointers.resolve("CVPR", str(dest))
            self.assertGreater(count, 0)
            for path in dest.rglob("*"):
                if path.is_file():
                    with path.open("rb") as f:
                        self.assertNotEqual(f.read(len(MARKER)), MARKER, f"unresolved: {path}")
            expected = (TEMPLATES / manifest["CVPR/main.tex"]).read_bytes()
            self.assertEqual((dest / "main.tex").read_bytes(), expected)

    def test_resolve_trailing_slash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "cvpr_slash"
            count = resolve_pointers.resolve("CVPR/", str(dest))
            self.assertGreater(count, 0)
            with (dest / "main.tex").open("rb") as f:
                self.assertNotEqual(f.read(len(MARKER)), MARKER)

    def test_resolve_rejects_traversal_and_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ("..", "../CVPR", "_shared", "", ".", "NONEXISTENT_VENUE_XYZ"):
                with self.subTest(venue=bad):
                    with self.assertRaises(SystemExit):
                        resolve_pointers.resolve(bad, str(Path(tmp) / "out"))


if __name__ == "__main__":
    unittest.main()
