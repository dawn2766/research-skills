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

from _common import parse_bibtex, parse_bibtex_file  # noqa: E402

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
