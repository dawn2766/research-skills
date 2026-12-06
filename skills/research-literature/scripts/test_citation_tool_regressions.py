#!/usr/bin/env python3
"""Regression tests for the citation tools' silent-failure defects.

Every defect covered here reported success while losing data or inventing a
result: a rewritten bibliography that dropped its @string macros, an unreadable
manuscript certified as "0 citations", an e-mail address treated as a citation,
`--only-uncited` printing nothing in TSV, an unenforced "author or editor" rule,
and a raw traceback instead of a diagnostic for a missing file.

Each test drives the CLI the way a user does, so a fix that only exists in a
helper cannot pass it.

Run: python -X utf8 -B test_citation_tool_regressions.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

MACRO_BIB = """@string{cvpr = "Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition"}

@inproceedings{A2020,
  title = {Paper A},
  author = {Alpha, A},
  booktitle = cvpr,
  year = {2020}
}

@inproceedings{B2021,
  title = {Paper B},
  author = {Beta, B},
  booktitle = cvpr,
  year = {2021}
}
"""

BAD_ENTRY_BIB = """@article[Bad2021, title = {Broken}, year = {2021}]

@article{Good2022,
  title = {Fine},
  author = {Good, G},
  year = {2022}
}
"""

REFS_BIB = """@article{A2020,
  title = {Paper A},
  author = {Alpha, A},
  journal = {Journal},
  year = {2020}
}

@article{B2021,
  title = {Paper B},
  author = {Beta, B},
  journal = {Journal},
  year = {2021}
}

@article{C2022,
  title = {Paper C},
  author = {Gamma, C},
  journal = {Journal},
  year = {2022}
}
"""


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    """Run one tool as the user would; stdout/stderr decoded as UTF-8."""
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class TestInPlacePreservesUnrepresentableBlocks(unittest.TestCase):
    """D1: --in-place rewrote the file from parsed entries only."""

    def test_string_macro_survives_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(MACRO_BIB, encoding="utf-8")
            result = run("format_bibtex.py", str(path), "--in-place")
            content = path.read_text(encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("@string{cvpr", content, "the @string macro was deleted")
        self.assertIn("booktitle     = cvpr", content,
                      "the macro reference was braced into the literal word")

    def test_unparseable_entry_refuses_in_place_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(BAD_ENTRY_BIB, encoding="utf-8")
            before = path.read_bytes()
            result = run("format_bibtex.py", str(path), "--in-place")
            after = path.read_bytes()
        self.assertNotEqual(result.returncode, 0, "lossy rewrite exited 0")
        self.assertIn("refusing to write", result.stderr)
        self.assertEqual(after, before, "the input file was modified anyway")

    def test_stdout_mode_still_formats_the_parseable_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(BAD_ENTRY_BIB, encoding="utf-8")
            result = run("format_bibtex.py", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("@article{Good2022", result.stdout)


class TestManuscriptEncoding(unittest.TestCase):
    """D2: a GBK manuscript was unreadable, then certified as 0 citations."""

    def test_gbk_manuscript_citations_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex = Path(tmp) / "p.tex"
            tex.write_bytes("我们引用 \\cite{A2020}。\n\n另外 \\cite{B2021}。\n"
                            .encode("gbk"))
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Actual unique citations in manuscript: 2", result.stdout)
        self.assertNotIn("Unused in bib file: 3", result.stdout)

    def test_undecodable_manuscript_is_a_hard_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex = Path(tmp) / "p.tex"
            tex.write_bytes(b"\xff\xff\xff\xff")
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex))
        self.assertNotEqual(result.returncode, 0,
                            "a manuscript that was never read exited 0")
        self.assertNotIn("Actual unique citations in manuscript: 0", result.stdout)


class TestPandocCiteLeftContext(unittest.TestCase):
    """D3: the Pandoc regex turned `foo@bar.com` into a citation of `bar.com`."""

    def test_email_address_is_not_a_citation(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            md = Path(tmp) / "paper.md"
            md.write_text(
                "Contact foo@bar.com for data. We build on \\cite{A2020} here.\n",
                encoding="utf-8",
            )
            result = run("audit_citation_support.py", str(md), str(bib))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("bar.com", result.stdout)
        self.assertIn("A2020", result.stdout)


class TestOnlyUncitedTsv(unittest.TestCase):
    """D4: --only-uncited --format tsv printed the header row and nothing else."""

    def test_tsv_lists_uncited_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            md = Path(tmp) / "paper.md"
            md.write_text("We build on \\cite{A2020} here.\n", encoding="utf-8")
            result = run("audit_citation_support.py", str(md), str(bib),
                         "--only-uncited", "--format", "tsv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("B2021", result.stdout)
        self.assertIn("C2022", result.stdout)
        self.assertNotIn("A2020", result.stdout)


class TestBookAuthorOrEditor(unittest.TestCase):
    """D5: 'author' was absent from the book rule, so the editor branch never ran."""

    def test_book_with_neither_author_nor_editor_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "book.bib"
            bib.write_text(
                "@book{NoAuthor2020,\n  title = {A Book},\n"
                "  publisher = {MIT Press},\n  year = {2020}\n}\n",
                encoding="utf-8",
            )
            result = run("validate_citations.py", str(bib))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('author" or "editor', result.stdout)

    def test_book_with_editor_only_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "book.bib"
            bib.write_text(
                "@book{EditorOnly2020,\n  title = {An Edited Book},\n"
                "  editor = {Smith, John},\n  publisher = {MIT Press},\n"
                "  year = {2020}\n}\n",
                encoding="utf-8",
            )
            result = run("validate_citations.py", str(bib))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Errors: 0", result.stdout)


class TestMissingInputFile(unittest.TestCase):
    """D6: a missing input file raised FileNotFoundError instead of a diagnostic."""

    def test_both_tools_report_instead_of_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            for script in ("validate_citations.py", "format_bibtex.py"):
                result = run(script, str(Path(tmp) / "nope.bib"))
                with self.subTest(script=script):
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Input file not found", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)


class TestFormatBibtexRegressions(unittest.TestCase):
    def test_rekey_and_deduplicate_collapses_cross_source_duplicates(self):
        bib_text = (
            "@article{src1,\n  author = {Smith, Alice},\n  title = {Neural Scaling},\n  year = {2023}\n}\n\n"
            "@article{src2,\n  author = {Smith, Alice},\n  title = {Neural Scaling},\n  year = {2023}\n}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(bib_text, encoding="utf-8")
            result = run("format_bibtex.py", str(path), "--rekey", "--deduplicate")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("@article{"), 1)
        self.assertIn("@article{Smith2023Neural,", result.stdout)

    def test_rekey_suffix_safe_past_z(self):
        sys.path.insert(0, str(SCRIPTS))
        from format_bibtex import BibTeXFormatter

        entries = [
            {"type": "article", "key": f"k{i}", "fields": {"author": "Smith, A", "year": "2024", "title": "Same"}}
            for i in range(28)
        ]
        rekeyed = BibTeXFormatter().rekey_entries(entries)
        keys = [e["key"] for e in rekeyed]
        self.assertEqual(len(set(keys)), 28)
        self.assertEqual(keys[0], "Smith2024Same")
        self.assertEqual(keys[1], "Smith2024Sameb")
        self.assertEqual(keys[25], "Smith2024Samez")
        self.assertEqual(keys[26], "Smith2024Same27")
        self.assertTrue(all(k.isalnum() for k in keys))

    def test_deduplicate_key_collision_does_not_poison_seen_dois(self):
        sys.path.insert(0, str(SCRIPTS))
        from format_bibtex import BibTeXFormatter

        entries = [
            {"type": "article", "key": "DupKey", "fields": {"doi": "10.1000/a"}},
            {"type": "article", "key": "DupKey", "fields": {"doi": "10.1000/b"}},
            {"type": "article", "key": "OtherKey", "fields": {"doi": "10.1000/b"}},
        ]
        unique = BibTeXFormatter().deduplicate_entries(entries)
        self.assertEqual([e["key"] for e in unique], ["DupKey", "OtherKey"])

    def test_case_insensitive_doi_prefix_stripping(self):
        bib_text = (
            "@article{A,\n  author = {Alpha, A},\n  title = {T},\n  year = {2020},\n"
            "  doi = {HTTPS://DX.DOI.ORG/10.1000/abc}\n}\n\n"
            "@article{B,\n  author = {Beta, B},\n  title = {U},\n  year = {2021},\n"
            "  doi = {DOI: 10.1000/def}\n}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(bib_text, encoding="utf-8")
            result = run("format_bibtex.py", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("doi           = {10.1000/abc}", result.stdout)
        self.assertIn("doi           = {10.1000/def}", result.stdout)


class TestValidateCitationsRegressions(unittest.TestCase):
    def test_latex_optional_args_biblatex_comments_and_no_pandoc_in_tex(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex = Path(tmp) / "paper.tex"
            tex.write_text(
                "\\Citep[p. 5]{A2020} and \\parencite[see][ch. 2]{B2021} and \\textcite{C2022}.\n"
                "% \\cite{CommentedOut2099}\n"
                "\\makeatletter \\@internalmacro\n",
                encoding="utf-8",
            )
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Actual unique citations in manuscript: 3", result.stdout)
        self.assertIn("Missing/unresolved: 0", result.stdout)
        self.assertIn("Unused in bib file: 0", result.stdout)

    def test_case_insensitive_duplicate_doi_exits_nonzero(self):
        bib_text = (
            "@article{A2020,\n  author = {Alpha, A},\n  title = {Paper A},\n  journal = {J},\n"
            "  year = {2020},\n  doi = {10.1000/ABC}\n}\n\n"
            "@article{B2020,\n  author = {Alpha, A},\n  title = {Paper B},\n  journal = {J},\n"
            "  year = {2020},\n  doi = {10.1000/abc}\n}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "dup.bib"
            bib.write_text(bib_text, encoding="utf-8")
            result = run("validate_citations.py", str(bib))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Duplicates: 1", result.stdout)
        self.assertIn("Duplicate DOI 10.1000/abc", result.stdout)


class TestAuditCitationSupportRegressions(unittest.TestCase):
    def test_numeric_ranges_expand_and_pipe_is_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            md = Path(tmp) / "paper.md"
            md.write_text("Compare A | B across [3-5] and [7\u20138].\n", encoding="utf-8")
            result = run("audit_citation_support.py", str(md), str(bib), "--style", "numeric")
        self.assertEqual(result.returncode, 0, result.stderr)
        for num in ("#3", "#4", "#5", "#7", "#8"):
            self.assertIn(f"`{num}`", result.stdout)
        self.assertIn(r"A \| B", result.stdout)

    def test_gbk_tex_and_skip_pandoc_on_tex(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex = Path(tmp) / "paper.tex"
            tex.write_bytes(
                "我们引用 \\cite{A2020}。\\makeatletter \\@foo @notacite\n".encode("gbk")
            )
            result = run("audit_citation_support.py", str(tex), str(bib))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("`A2020`", result.stdout)
        self.assertIn("Citation instances: 1", result.stdout)
        self.assertNotIn("`notacite`", result.stdout)


class TestDoiToBibtexRegressions(unittest.TestCase):
    def test_utf8_fallback_when_charset_absent(self):
        sys.path.insert(0, str(SCRIPTS))
        from unittest.mock import MagicMock
        from doi_to_bibtex import DOIConverter

        converter = DOIConverter()
        resp = MagicMock()
        resp.status_code = 200
        resp.headers = {"Content-Type": "application/x-bibtex"}
        resp.content = (
            '@article{m2020, author = {M\u00fcller, Hans}, title = {Test}, year = {2020}}'
        ).encode("utf-8")
        resp.text = resp.content.decode("latin-1")  # Simulates requests' ISO-8859-1 default
        converter.session.get = MagicMock(return_value=resp)

        out = converter.doi_to_bibtex("10.1000/xyz")
        self.assertIsNotNone(out)
        self.assertIn("M\u00fcller, Hans", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
