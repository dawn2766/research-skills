#!/usr/bin/env python3
"""Tests for scripts/install.py frontmatter validation and manifest drift."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_malformed_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for desc in ('"   "', 'ok\ndescription: other', '"unfinished'):
                s = _make_skill(Path(tmp), "demo", f"---\nname: demo\ndescription: {desc}\n---\n")
                self.assertIsNotNone(install.check_frontmatter(s))
            s = _make_skill(Path(tmp), "demo", "---\nname: demo\ndescription: ok\n---oops\n")
            self.assertIsNotNone(install.check_frontmatter(s))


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

    def test_bad_entrypoint_dependency_or_stage(self) -> None:
        for field, value in (("entry", False), ("requires", ["missing"]), ("stages", ["typo"])):
            manifest = install.load_manifest()
            manifest["skills"][0 if field == "entry" else 1][field] = value
            self.assertTrue(install.check_manifest(manifest, install.discover()))


class TestInstallLifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = _make_skill(self.root / "src", "demo",
                                  "---\nname: demo\ndescription: demo\n---\n")
        self.dest = self.root / "installed"
        self.dest.mkdir()
        self.path = self.dest / "demo"
        patched = patch.object(install, "SKILLS_DIR", self.source.parent)
        patched.start()
        self.addCleanup(patched.stop)

    def test_copy_skip_update_remove(self):
        install.install_skill(self.source, self.dest, False, False)
        (self.source / "extra").write_bytes(b"new")
        install.install_skill(self.source, self.dest, False, False)
        self.assertFalse((self.path / "extra").exists())
        install.install_skill(self.source, self.dest, False, True)
        self.assertEqual((self.path / "extra").read_bytes(), b"new")
        install.uninstall(self.dest, ["demo"])
        self.assertFalse(self.path.exists())

    def test_install_failure_preserves_working_copy(self):
        install.install_skill(self.source, self.dest, False, False)
        old = self.path / "extra"
        old.write_bytes(b"original")
        with patch.object(install.shutil, "copytree", side_effect=OSError("copy failed")):
            with self.assertRaises(OSError):
                install.install_skill(self.source, self.dest, False, True)
        self.assertEqual(old.read_bytes(), b"original")

    def test_failed_swap_restores_previous_installation(self):
        install.install_skill(self.source, self.dest, False, False)
        old = self.path / "extra"
        old.write_bytes(b"original")
        rename = Path.rename

        def fail_on_new(path, target):
            if path.name == "new":
                raise OSError("destination busy")
            return rename(path, target)

        with patch.object(Path, "rename", fail_on_new):
            with self.assertRaises(OSError):
                install.install_skill(self.source, self.dest, False, True)
        self.assertEqual(old.read_bytes(), b"original")

    def test_source_and_unrelated_directories_are_protected(self):
        self.path.mkdir()
        sentinel = self.path / "paper.md"
        sentinel.write_bytes(b"draft")
        for dest in (self.dest, self.source.parent, self.source):
            with self.assertRaises(OSError):
                install.install_skill(self.source, dest, False, True)
            with self.assertRaises(OSError):
                install.uninstall(dest, ["demo"])
        with self.assertRaises(OSError):
            install.uninstall(self.dest, ["../src/demo"])
        self.assertEqual(sentinel.read_bytes(), b"draft")
        self.assertTrue((self.source / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
