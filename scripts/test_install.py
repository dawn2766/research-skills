#!/usr/bin/env python3
"""Tests for scripts/install.py frontmatter validation and manifest drift."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import install  # noqa: E402


def _make_skill(root: Path, name: str, content: bytes | str) -> Path:
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    p = d / "SKILL.md"
    if isinstance(content, bytes):
        p.write_bytes(content)
    else:
        p.write_text(content, encoding="utf-8")
    return d


class TestCheckFrontmatter(unittest.TestCase):
    def test_single_line_valid_and_quotes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            s = _make_skill(
                Path(tmp), "demo",
                '---\nname: "demo"\ndescription: "Short \'quoted\' desc."\n---\n# Body\n',
            )
            self.assertIsNone(install.check_frontmatter(s, desc_cap=500))

    def test_multiline_folded_and_literal_respect_cap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for marker in (">", "|", ">-", "|-"):
                with self.subTest(marker=marker):
                    s = _make_skill(
                        root, f"ml-{len(marker)}",
                        f"---\nname: ml-{len(marker)}\ndescription: {marker}\n"
                        f"  {'a' * 30}\n  {'b' * 30}\nmetadata:\n  k: v\n---\n",
                    )
                    self.assertIsNone(install.check_frontmatter(s, desc_cap=100))
                    err = install.check_frontmatter(s, desc_cap=40)
                    self.assertIsNotNone(err)
                    self.assertIn("chars", err)
                    self.assertIsNone(install.check_frontmatter(s, desc_cap=0))

    def test_bom_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            s = _make_skill(
                Path(tmp), "bom-skill",
                b"\xef\xbb\xbf---\nname: bom-skill\ndescription: ok\n---\n",
            )
            err = install.check_frontmatter(s)
            self.assertIsNotNone(err)
            self.assertIn("BOM", err)

    def test_invalid_utf8_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            s = _make_skill(Path(tmp), "bad-utf8", b"---\nname: bad-utf8\n\xff\xfe\n---\n")
            err = install.check_frontmatter(s)
            self.assertIsNotNone(err)
            self.assertIn("UTF-8", err)


class TestManifestDrift(unittest.TestCase):
    def test_drift_detected(self) -> None:
        manifest = {"skills": [{"name": "a"}, {"name": "b"}]}
        self.assertEqual(install.check_manifest(manifest, [Path("a"), Path("b")]), [])
        errs = install.check_manifest(manifest, [Path("a"), Path("c")])
        self.assertEqual(len(errs), 2)
        self.assertIn("c", errs[0])
        self.assertIn("b", errs[1])

    def test_repo_manifest_matches_disk(self) -> None:
        self.assertEqual(install.check_manifest(install.load_manifest(), install.discover()), [])


if __name__ == "__main__":
    unittest.main()
