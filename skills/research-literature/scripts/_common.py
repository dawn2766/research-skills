#!/usr/bin/env python3
"""Shared helpers for the citation/BibTeX tooling in this skill.

Standard library only. Supplies citation-key generation, BibTeX parsing and
rendering, page-range normalization, and title protection.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

__all__ = [
    "FIELD_ORDER",
    "citation_key",
    "format_pages",
    "protect_title",
    "parse_bibtex",
    "parse_bibtex_file",
    "render_entry",
    "use_utf8_stdout",
]


def use_utf8_stdout() -> None:
    """Force UTF-8 on stdout so a non-UTF-8 console cannot crash the output.

    A Chinese-locale Windows console defaults to GBK. Printing a bibliography
    that contains any character outside GBK (a German sharp-s, Greek letters,
    accented Latin) raises UnicodeEncodeError and discards the formatted result
    the user asked for. Reconfigure once at import time; fall back silently on
    interpreters or stream objects that do not support it.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError, OSError):
            pass


use_utf8_stdout()

# Canonical field order when rendering an entry.
FIELD_ORDER = [
    "author", "title", "journal", "booktitle", "year",
    "volume", "number", "pages", "publisher", "address",
    "editor", "series", "edition", "month", "note",
    "doi", "url", "isbn", "issn", "eprint", "archivePrefix",
    "primaryClass", "keywords", "abstract",
]


def _ascii(text: str) -> str:
    """Fold accents so keys stay portable."""
    return "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))


def _first_author_surname(author: str) -> str:
    """Surname of the first author in a BibTeX `and`-separated field."""
    if not author:
        return "Anon"
    first = re.split(r"\s+and\s+", author.strip(), flags=re.I)[0].strip()
    if not first:
        return "Anon"
    if "," in first:                      # "Surname, Given"
        surname = first.split(",")[0].strip()
    else:                                  # "Given Surname"
        parts = first.split()
        surname = parts[-1] if parts else "Anon"
    surname = _ascii(surname)
    surname = re.sub(r"[^A-Za-z]", "", surname)
    return surname or "Anon"


def _title_token(title: str) -> str:
    """First meaningful word of the title, for disambiguation."""
    if not title:
        return ""
    for word in re.split(r"[\s:]+", _ascii(title)):
        w = re.sub(r"[^A-Za-z]", "", word)
        if len(w) > 3 and w.lower() not in {
            "the", "and", "for", "with", "from", "into", "using",
            "towards", "toward", "about", "based", "via",
        }:
            return w.capitalize()
    return ""


def citation_key(author: str = "", year: str = "", title: str = "") -> str:
    """Build a stable `SurnameYearToken` key, e.g. `Vaswani2017Attention`.

    Stable for the same inputs, so re-running a pipeline does not churn keys.
    """
    surname = _first_author_surname(author)
    yr = re.sub(r"[^0-9]", "", str(year or ""))[:4] or "0000"
    token = _title_token(title)
    return f"{surname}{yr}{token}"


def format_pages(pages: Optional[str]) -> str:
    """Normalize a page range: strip `pp.`, use an en dash, expand `123-5`.

    Idempotent.
    """
    if not pages:
        return ""
    p = str(pages).strip()
    p = re.sub(r"^pp?\.?\s*", "", p, flags=re.I)
    p = p.replace("--", "\u2013").replace("-", "\u2013")
    m = re.fullmatch(r"(\d+)\u2013(\d+)", p)
    if m:
        start, end = m.group(1), m.group(2)
        if len(end) < len(start) and end.startswith("") and len(start) > len(end):
            # 1234-5 -> 1234-1235
            end = start[: len(start) - len(end)] + end
        p = f"{start}\u2013{end}"
    return p


# Words whose capitalisation must survive BibTeX even in braces.
_PROTECT = {
    "transformer", "transformers", "bert", "gpt", "llm", "llms", "cnn", "rnn",
    "gan", "gans", "vae", "vae", "rgb", "gpu", "gpus", "cpu", "cpus", "nerf",
    "rag", "clip", "vit", "lora", "moe", "nlp", "cv", "ml", "ai",
}


def protect_title(title: str) -> str:
    """Brace capitalised acronyms and CamelCase terms so BibTeX cannot lowercase them."""
    if not title:
        return ""

    def wrap(match: re.Match) -> str:
        word = match.group(0)
        if word.startswith("{") and word.endswith("}"):
            return word
        if len(word) >= 2 and (word.isupper() or word.lower() in _PROTECT
                              or re.search(r"[a-z][A-Z]", word)):
            return "{" + word + "}"
        return word

    return re.sub(r"[A-Za-z][A-Za-z0-9\-]*", wrap, title)


# ---------------------------------------------------------------- BibTeX I/O

_ENTRY_START = re.compile(r"@([A-Za-z]+)\s*([{(])\s*([^,\s]+)\s*,", re.M)


def _split_entries(text: str) -> List[Tuple[str, str, str]]:
    """Yield (entry_type, key, body) triples from BibTeX source."""
    out: List[Tuple[str, str, str]] = []
    for m in _ENTRY_START.finditer(text):
        etype, opener, key = m.group(1), m.group(2), m.group(3)
        closer = "}" if opener == "{" else ")"
        # The entry's own brace precedes `m.end()`, so the body starts at depth 0
        # and only braces inside the body are counted. Tracking the delimiter from
        # the match group (not from a fixed offset) keeps `{...}` and `(...)`
        # entries from desynchronising.
        depth, i = 0, m.end()
        while i < len(text):
            ch = text[i]
            if ch == opener:
                depth += 1
            elif ch == closer:
                if depth == 0:
                    break
                depth -= 1
            i += 1
        out.append((etype, key, text[m.end():i]))
    return out


def _parse_fields(body: str) -> "OrderedDict[str, str]":
    """Parse `name = {value}` / `name = "value"` / `name = number` pairs."""
    fields: "OrderedDict[str, str]" = OrderedDict()
    i, n = 0, len(body)
    while i < n:
        while i < n and body[i] in ", \t\r\n":
            i += 1
        m = re.match(r"([A-Za-z][A-Za-z0-9_\-]*)\s*=\s*", body[i:])
        if not m:
            i += 1
            continue
        name = m.group(1).lower()
        i += m.end()
        if i >= n:
            break
        ch = body[i]
        if ch == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                if body[j] == "{":
                    depth += 1
                elif body[j] == "}":
                    depth -= 1
                j += 1
            value = body[i + 1: j - 1]
            i = j
        elif ch == '"':
            j = i + 1
            while j < n and body[j] != '"':
                j += 1
            value = body[i + 1: j]
            i = j + 1
        else:
            j = i
            while j < n and body[j] not in ",\n":
                j += 1
            value = body[i:j].strip()
            i = j
        fields[name] = re.sub(r"\s+", " ", value).strip()
    return fields


def parse_bibtex(text: str) -> List[Dict]:
    """Parse BibTeX source into `[{key, type, fields}]`."""
    entries = []
    for etype, key, body in _split_entries(text):
        if etype.lower() in {"comment", "string", "preamble"}:
            continue
        entries.append({"key": key, "type": etype.lower(), "fields": _parse_fields(body)})
    return entries


def parse_bibtex_file(filepath: str) -> List[Dict]:
    return parse_bibtex(Path(filepath).read_text(encoding="utf-8-sig"))


def render_entry(entry_type: str, key: str, fields: Dict[str, str]) -> str:
    """Render one BibTeX entry with a stable field order."""
    ordered = [f for f in FIELD_ORDER if f in fields]
    extras = [f for f in fields if f not in FIELD_ORDER]
    lines = [f"@{entry_type}{{{key},"]
    for name in ordered + extras:
        value = fields[name]
        if value is None or str(value).strip() == "":
            continue
        lines.append(f"  {name:<13} = {{{value}}},")
    if len(lines) > 1:
        lines[-1] = lines[-1].rstrip(",")
    lines.append("}")
    return "\n".join(lines)
