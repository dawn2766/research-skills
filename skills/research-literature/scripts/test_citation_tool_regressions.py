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
import importlib.util
import json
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
        [sys.executable, *(["-S"] if sys.flags.no_site else []),
         "-X", "utf8", "-B", str(SCRIPTS / script), *args],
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
    def test_macro_values_and_page_ranges_survive_repeated_formatting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text('@string{who = "Team"}\n@string{link = "10.1000/example"}\n'
                            '@misc{A,author=who,doi=link,title={Work},pages={1234-5}}\n',
                            encoding="utf-8")
            original = path.read_bytes()
            self.assertEqual(run("format_bibtex.py", str(path), "-o", str(path)).returncode, 2)
            self.assertEqual(original, path.read_bytes())
            for _ in range(2):
                proc = run("format_bibtex.py", str(path), "--in-place")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                text = path.read_text(encoding="utf-8")
                self.assertIn("= who,", text)
                self.assertIn("= link", text)
                self.assertIn("{1234--1235}", text)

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


class TestResearchIntegrity(unittest.TestCase):
    def test_rekey_dedup_keeps_distinct_papers_with_the_same_prefix(self):
        bib_text = "".join(
            f"@misc{{{key},author={{Smith, A}},year=2024,title={{Neural {word}}},doi={{10.1000/{key}}}}}\n"
            for key, word in [("a", "Scaling"), ("b", "Networks")]
        )
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(bib_text, encoding="utf-8")
            result = run("format_bibtex.py", str(bib), "--rekey", "--deduplicate")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Smith2024Neural,", result.stdout)
            self.assertIn("Smith2024Neuralb,", result.stdout)
            self.assertIn("10.1000/b", result.stdout)
            self.assertIn("b -> Smith2024Neuralb", result.stderr)
            bib.write_text(bib_text.replace("@misc{b,", "@misc{a,"), encoding="utf-8")
            before = bib.read_bytes()
            result = run("format_bibtex.py", str(bib), "--deduplicate", "--in-place")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(bib.read_bytes(), before)

    def test_unsupported_fields_never_silently_disappear(self):
        for field in ['title = "first" # "second"', 'title={one}, title={two}']:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                bib = Path(tmp) / "refs.bib"
                bib.write_text(REFS_BIB + "@misc{other, year=2021, " + field + "}", encoding="utf-8")
                before = bib.read_bytes()
                result = run("format_bibtex.py", str(bib), "--in-place")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(bib.read_bytes(), before)
                result = run("validate_citations.py", str(bib))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Unsupported or malformed BibTeX", result.stdout)

    def test_preserve_group_authors_and_offline_validation_without_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text(r"@misc{A, author={{A \& B; Group};Smith, Alice}, title={T}, year=2023}", encoding="utf-8")
            result = run("format_bibtex.py", str(bib), "--in-place")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(r"{A \& B; Group} and Smith, Alice", bib.read_text(encoding="utf-8"))
            offline = subprocess.run(
                [sys.executable, "-S", "-B", str(SCRIPTS / "validate_citations.py"), str(bib)],
                capture_output=True,
            )
            self.assertEqual(offline.returncode, 0, offline.stdout + offline.stderr)

    def test_key_checks_and_ledger_agree_on_pandoc_citations(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib, md = Path(tmp) / "refs.bib", Path(tmp) / "paper.md"
            bib.write_text(REFS_BIB.replace("A2020", "A").replace("B2021", "B.21"), encoding="utf-8")
            md.write_text("第一项 [@A]。另一项 [-@B.21]。第一项 [@A]。\n"
                          "\n~~~\n[@example]\n~~~\n", encoding="utf-8")
            result = run("validate_citations.py", str(bib), "--manuscript", str(md))
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("Actual unique citations in manuscript: 2", result.stdout)
            ledger = run("audit_citation_support.py", str(md), str(bib), "--format", "tsv")
            self.assertEqual(ledger.returncode, 0, ledger.stderr)
            self.assertEqual(ledger.stdout.count("\t第一项 [@A]。\t"), 2)
            self.assertIn("\t另一项 [-@B.21]。\t", ledger.stdout)

    def test_biblatex_multicites_keep_every_group_and_its_sentence(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib, tex = Path(tmp) / "refs.bib", Path(tmp) / "paper.tex"
            bib.write_text(REFS_BIB, encoding="utf-8")
            first = r"第一项 \parencites{A2020}{B2021}。"
            second = r"\parencites[35]{A2020}[23]{C2022} 给出了第二项结果。"
            third = r"Compare \Textcites(see)(below)[ch. 2]{B2021} [also][p. 7]{A2020,C2022}."
            fourth = r"See \autocites[see Fig. A]{C2022}[见图。另见附录]{B2021}."
            tex.write_text(first + second + third + " " + fourth, encoding="utf-8")
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex))
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("Unused in bib file: 0", result.stdout)
            ledger = run("audit_citation_support.py", str(tex), str(bib), "--format", "tsv")
            self.assertEqual(ledger.returncode, 0, ledger.stderr)
            rows = [row.split("\t") for row in ledger.stdout.splitlines()[1:]]
            self.assertEqual([(r[1], r[4]) for r in rows], [
                ("A2020", first), ("B2021", first), ("A2020", second), ("C2022", second),
                ("B2021", third), ("A2020", third), ("C2022", third),
                ("C2022", fourth), ("B2021", fourth)])

    def test_missing_later_key_and_single_cite_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib, tex = Path(tmp) / "refs.bib", Path(tmp) / "paper.tex"
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex.write_text(r"\cite{A2020}{unrelated} \nocite{C2022} \cites{B2021}{missing}.",
                           encoding="utf-8")
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex))
            self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
            self.assertIn("Missing/unresolved: 1", result.stdout)
            self.assertIn("@missing", result.stdout)
            self.assertIn("Unused in bib file: 0", result.stdout)
            ledger = run("audit_citation_support.py", str(tex), str(bib), "--style", "latex")
            self.assertEqual(ledger.returncode, 2, ledger.stderr)
            self.assertIn("`missing`", ledger.stdout)
            self.assertNotIn("`unrelated`", ledger.stdout)
            self.assertIn("Citation instances: 3", ledger.stdout)

    def test_nocite_selects_entries_but_cannot_satisfy_a_citation_minimum(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib, tex, report = (Path(tmp) / name for name in ('refs.bib', 'paper.tex', 'report.json'))
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex.write_text(r"\nocite{A2020,B2021,missing} See \cite{A2020}.", encoding="utf-8")
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex),
                         "--min-count", "2", "--report", str(report))
            self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
            data = json.loads(report.read_text(encoding="utf-8"))
            manuscript = data["manuscript_results"]
            self.assertEqual(manuscript["cited_keys"], ["A2020"])
            self.assertEqual(manuscript["missing_keys"], ["missing"])
            self.assertEqual(manuscript["unused_keys"], ["C2022"])
            self.assertIn("manuscript_below_requested_minimum", {e["type"] for e in data["errors"]})

    def test_wildcard_nocite_is_a_selection_not_a_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib, tex = Path(tmp) / "refs.bib", Path(tmp) / "paper.tex"
            bib.write_text(REFS_BIB, encoding="utf-8")
            tex.write_text(r"\nocite{*} See \cite{A2020}.", encoding="utf-8")
            result = run("validate_citations.py", str(bib), "--manuscript", str(tex))
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("Actual unique citations in manuscript: 1", result.stdout)
            self.assertIn("Unused in bib file: 0", result.stdout)
            ledger = run("audit_citation_support.py", str(tex), str(bib))
            self.assertEqual(ledger.returncode, 0, ledger.stderr)
            self.assertIn("Citation instances: 1", ledger.stdout)
            self.assertIn("2 entries with no citation detected", ledger.stdout)

    def test_no_false_numeric_or_ambiguous_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib, md = Path(tmp) / "refs.bib", Path(tmp) / "paper.md"
            bib.write_text(REFS_BIB, encoding="utf-8")
            md.write_text("Result [2].", encoding="utf-8")
            result = run("audit_citation_support.py", str(md), str(bib), "--style", "numeric")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("resolve via .bbl", result.stdout)
            self.assertNotIn("no matching entry", result.stdout)
            self.assertNotIn("A2020", result.stdout)
            bib.write_text(REFS_BIB.replace("B2021", "A2020"), encoding="utf-8")
            md.write_text("Result [@A2020].", encoding="utf-8")
            result = run("audit_citation_support.py", str(md), str(bib))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("duplicate bibliography key", result.stderr)


@unittest.skipUnless(importlib.util.find_spec("requests"), "requests not installed")
class TestDoiToBibtexRegressions(unittest.TestCase):
    def test_standalone_record_distinguishes_provider_words_and_month_macros(self):
        sys.path.insert(0, str(SCRIPTS))
        from unittest.mock import MagicMock
        from doi_to_bibtex import DOIConverter

        converter = DOIConverter()
        for month, expected in (("June", "{June}"), ("jun", "jun"), ("{jun}", "{jun}")):
            with self.subTest(month=month):
                content = ("@misc{A,title={A},year=2023,pages={770–778},publisher=IEEE,doi={10.1000/a},month="
                           + month + "}").encode()
                converter.session.get = MagicMock(return_value=MagicMock(
                    status_code=200, headers={}, content=content))
                entry = converter.doi_to_bibtex("10.1000/a")
                self.assertIn("month         = " + expected + ",", entry)
                self.assertIn("publisher     = {IEEE}", entry)
                self.assertIn("pages         = {770--778}", entry)

    def test_resolved_but_different_doi_rejected_and_title_conflict_flagged(self):
        sys.path.insert(0, str(SCRIPTS))
        from unittest.mock import MagicMock
        from doi_to_bibtex import DOIConverter
        from validate_citations import CitationValidator

        converter = DOIConverter()
        converter.session.get = MagicMock(return_value=MagicMock(status_code=200, headers={},
            content=b"@misc{A, title={T}, doi={10.1000/another}}"))
        self.assertIsNone(converter.doi_to_bibtex("10.1000/original"))

        validator = CitationValidator()
        validator.verify_doi = MagicMock(return_value=(True, {"title": "Another paper"}))
        with tempfile.TemporaryDirectory() as tmp:
            bib = Path(tmp) / "refs.bib"
            bib.write_text("@misc{A, title={T}, year=2020, doi={10.1000/a}}", encoding="utf-8")
            report = validator.validate_file(str(bib), check_dois=True)
        self.assertIn("doi_title_mismatch", [w["type"] for w in report["warnings"]])
        self.assertEqual(report["errors"], [])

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
