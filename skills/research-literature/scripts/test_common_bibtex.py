#!/usr/bin/env python3
"""Regression tests for the BibTeX entry splitter.

The splitter previously desynchronised on every entry: it read the delimiter from
`text[m.end() - 1]` (the key's comma, not the brace) and started the depth at 1,
so the first field's closing brace ended the entry early and each body absorbed
every following entry. Every entry then parsed to the *last* entry's fields.

That is silent in both directions: `format_bibtex.py` rewrote a whole file to one
repeated record, and `validate_citations.py` reported duplicate-looking entries.
These tests fail loudly on that class of bug.

Run: python test_common_bibtex.py
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import (  # noqa: E402
    format_pages,
    parse_bibtex,
    parse_bibtex_document,
    parse_bibtex_file,
    protect_title,
    render_entry,
)

THREE = """@inproceedings{He2016Deep,
  title = {Deep Residual Learning for Image Recognition},
  author = {He, Kaiming},
  booktitle = {CVPR},
  year = {2016},
  doi = {10.1109/CVPR.2016.90}
}

@article{Vaswani2017Attention,
  title = {Attention is All you Need},
  author = {Vaswani, Ashish},
  year = {2017}
}

@article{NeverCited2020,
  title = {Orphan Entry},
  author = {Nobody, A},
  year = {2020}
}
"""


class TestEntryBoundaries(unittest.TestCase):
    def test_each_entry_keeps_its_own_fields(self):
        """The bug: all three entries reported the last entry's title."""
        entries = parse_bibtex(THREE)
        self.assertEqual(len(entries), 3)
        self.assertEqual(
            [e["key"] for e in entries],
            ["He2016Deep", "Vaswani2017Attention", "NeverCited2020"],
        )
        self.assertEqual(
            entries[0]["fields"]["title"],
            "Deep Residual Learning for Image Recognition",
        )
        self.assertEqual(entries[0]["fields"]["year"], "2016")
        self.assertEqual(entries[1]["fields"]["title"], "Attention is All you Need")
        self.assertEqual(entries[1]["fields"]["year"], "2017")
        self.assertEqual(entries[2]["fields"]["title"], "Orphan Entry")
        self.assertEqual(entries[2]["fields"]["year"], "2020")

    def test_titles_do_not_collapse_to_one_value(self):
        titles = {e["fields"]["title"] for e in parse_bibtex(THREE)}
        self.assertEqual(len(titles), 3, "entries are bleeding fields into each other")

    def test_nested_braces_survive(self):
        text = "@article{A,\n  title = {Deep {BERT} Models},\n  year = {2021}\n}\n"
        entry = parse_bibtex(text)[0]
        self.assertEqual(entry["fields"]["title"], "Deep {BERT} Models")
        self.assertEqual(entry["fields"]["year"], "2021")

    def test_quoted_and_bare_values(self):
        text = (
            '@article{A,\n  title = "Quoted Title",\n  year = 2021\n}\n\n'
            "@article{B,\n  title = {Second Entry},\n  year = {2022}\n}\n"
        )
        entries = parse_bibtex(text)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["fields"]["title"], "Quoted Title")
        self.assertEqual(entries[0]["fields"]["year"], "2021")
        self.assertEqual(entries[1]["fields"]["title"], "Second Entry")

    def test_parenthesised_entry(self):
        text = "@article(Paren,\n  title = {Paren Entry},\n  year = {2023}\n)\n"
        entries = parse_bibtex(text)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["key"], "Paren")
        self.assertEqual(entries[0]["fields"]["title"], "Paren Entry")

    def test_entry_at_end_of_file_without_trailing_newline(self):
        text = "@article{Last,\n  title = {No Trailing Newline},\n  year = {2024}\n}"
        entries = parse_bibtex(text)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["fields"]["title"], "No Trailing Newline")

    def test_utf8_bom_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "refs.bib"
            path.write_text(THREE, encoding="utf-8-sig")
            entries = parse_bibtex_file(str(path))
        self.assertEqual(len(entries), 3)
        self.assertEqual(entries[0]["fields"]["year"], "2016")


class TestDocumentBlocks(unittest.TestCase):
    """Blocks the entry parser skips must come back for the rewriter to keep."""

    def test_string_and_preamble_are_preserved(self):
        text = (
            '@string{cvpr = "Proc. CVPR"}\n\n'
            "@preamble{\"\\\\newcommand{\\\\noop}[1]{}\"}\n\n"
            "@article{A,\n  booktitle = cvpr,\n  year = {2021}\n}\n"
        )
        entries, preserved, dropped = parse_bibtex_document(text)
        self.assertEqual([e["key"] for e in entries], ["A"])
        self.assertEqual(dropped, [])
        self.assertEqual(len(preserved), 2)
        self.assertTrue(preserved[0].startswith("@string{cvpr"))
        self.assertTrue(preserved[1].startswith("@preamble"))

    def test_macro_value_renders_unbraced(self):
        """`booktitle = cvpr` must stay a macro reference, not become `{cvpr}`."""
        entry = parse_bibtex("@article{A,\n  booktitle = cvpr,\n  year = {2021}\n}\n")[0]
        self.assertIn("= cvpr", render_entry("article", "A", entry["fields"]))
        # A quoted or braced value is literal text and stays braced.
        literal = parse_bibtex('@article{B,\n  booktitle = {cvpr},\n  year = {2021}\n}\n')[0]
        self.assertIn("= {cvpr}", render_entry("article", "B", literal["fields"]))

    def test_unparseable_entry_is_reported_as_dropped(self):
        text = "@article[Bad2021, title = {Broken}]\n\n@article{Good,\n  year = {2022}\n}\n"
        entries, preserved, dropped = parse_bibtex_document(text)
        self.assertEqual([e["key"] for e in entries], ["Good"])
        self.assertEqual(preserved, [])
        self.assertEqual(len(dropped), 1)
        self.assertIn("@article[Bad2021", dropped[0])

    def test_unterminated_block_is_reported_as_dropped(self):
        text = "@article{A,\n  year = {2021}\n"   # no closing brace
        _entries, _preserved, dropped = parse_bibtex_document(text)
        self.assertEqual(len(dropped), 1)

    def test_plain_entries_produce_nothing_preserved(self):
        entries, preserved, dropped = parse_bibtex_document(THREE)
        self.assertEqual(len(entries), 3)
        self.assertEqual(preserved, [])
        self.assertEqual(dropped, [])


class TestHelpersAndQuotedFields(unittest.TestCase):
    def test_quoted_field_with_braced_and_escaped_quotes(self):
        text = (
            '@article{M2020,\n'
            '  author = "M{\\"u}ller, Hans",\n'
            '  title = "A {\"quoted\"} and \\"escaped\\" Title",\n'
            '  year = "2020"\n'
            '}\n'
        )
        entry = parse_bibtex(text)[0]
        self.assertEqual(entry["fields"]["author"], r'M{\"u}ller, Hans')
        self.assertEqual(entry["fields"]["title"], r'A {"quoted"} and \"escaped\" Title')
        self.assertEqual(entry["fields"]["year"], "2020")

    def test_protect_title_idempotent_and_preserves_latex_commands(self):
        raw = "Deep {BERT} and \\LaTeX for GPT and ResNet"
        once = protect_title(raw)
        self.assertEqual(once, "Deep {BERT} and \\LaTeX for {GPT} and {ResNet}")
        self.assertEqual(protect_title(once), once)

    def test_format_pages_expands_normal_and_guards_inverted_range(self):
        self.assertEqual(format_pages("pp. 1234-5"), "1234\u20131235")
        self.assertEqual(format_pages("129-5"), "129\u20135")
        self.assertEqual(format_pages("100--120"), "100\u2013120")


if __name__ == "__main__":
    unittest.main(verbosity=2)
