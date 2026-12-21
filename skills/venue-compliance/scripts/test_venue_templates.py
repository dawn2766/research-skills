#!/usr/bin/env python3
"""Tests for venue template pointer manifest integrity and resolve_pointers.py."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

        digests = {target: hashlib.sha256((TEMPLATES / target).read_bytes()).hexdigest()
                   for target in set(manifest.values())}
        for rel, target in manifest.items():
            src = TEMPLATES / rel
            dst = TEMPLATES / target
            self.assertTrue(src.is_file(), f"manifest pointer missing: {rel}")
            self.assertTrue(dst.is_file(), f"manifest target missing: {target}")
            stub = src.read_text(encoding="utf-8").splitlines()
            self.assertEqual(stub[0], "# Identical to " + target, rel)
            self.assertEqual(stub[1], "# sha256 " + digests[target], rel)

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

    def test_case_variant_uses_canonical_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertGreater(resolve_pointers.resolve("cvpr", tmp), 0)
            self.assertFalse((Path(tmp) / "main.tex").read_bytes().startswith(MARKER))

    def test_existing_manuscript_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paper = Path(tmp) / "main.tex"
            paper.write_bytes(b"author draft")
            with self.assertRaises(SystemExit):
                resolve_pointers.resolve("CVPR", tmp)
            self.assertEqual([paper], list(Path(tmp).iterdir()))
            self.assertEqual(paper.read_bytes(), b"author draft")

    def test_incomplete_manifest_fails_before_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, patch.object(json, "load", return_value={}):
            dest = Path(tmp) / "out"
            with self.assertRaises(SystemExit):
                resolve_pointers.resolve("CVPR", dest)
            self.assertFalse(dest.exists())

    def test_mismatched_mapping_fails_before_copy(self) -> None:
        manifest = json.loads((SHARED / "MANIFEST.json").read_text(encoding="utf-8"))
        manifest["CVPR/main.tex"] = manifest["CVPR/preamble.tex"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(json, "load", return_value=manifest):
            dest = Path(tmp) / "out"
            with self.assertRaisesRegex(SystemExit, "mapping"):
                resolve_pointers.resolve("CVPR", dest)
            self.assertFalse(dest.exists())

    def test_corrupt_shared_bytes_fail_before_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp) / "templates"
            shared = here / "_shared"
            shared.mkdir(parents=True)
            (here / "Example").mkdir()
            manifest = {"Example/class.cls": "_shared/class.cls"}
            (shared / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            (shared / "class.cls").write_bytes(b"corrupt")
            digest = hashlib.sha256(b"original").hexdigest()
            (here / "Example/class.cls").write_text(
                f"# Identical to _shared/class.cls\n# sha256 {digest}\n", encoding="utf-8")
            dest = Path(tmp) / "out"
            with patch.multiple(resolve_pointers, HERE=here, SHARED=shared):
                with self.assertRaisesRegex(SystemExit, "checksum"):
                    resolve_pointers.resolve("Example", dest)
            self.assertFalse(dest.exists())

    def test_template_library_is_read_only(self) -> None:
        with self.assertRaisesRegex(SystemExit, "outside"):
            resolve_pointers.resolve("CVPR", SHARED / "demo")

    def test_resolve_rejects_traversal_and_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ("..", "../CVPR", "/CVPR", "_shared", "__pycache__", "", ".", "NONEXISTENT_VENUE_XYZ"):
                with self.subTest(venue=bad):
                    with self.assertRaises(SystemExit):
                        resolve_pointers.resolve(bad, str(Path(tmp) / "out"))


if __name__ == "__main__":
    unittest.main()
