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
from urllib.parse import unquote, urlsplit

__all__ = [
    "FIELD_ORDER",
    "citation_key",
    "format_pages",
    "normalize_doi",
    "normalize_authors",
    "protect_title",
    "parse_bibtex",
    "parse_bibtex_document",
    "parse_bibtex_document_file",
    "parse_bibtex_file",
    "read_text_file",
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
        if len(end) < len(start):
            candidate = start[: len(start) - len(end)] + end
            if int(candidate) >= int(start):
                # 1234-5 -> 1234-1235; leave inverted ranges untouched.
                end = candidate
        p = f"{start}\u2013{end}"
    return p


# Words whose capitalisation must survive BibTeX even in braces.
_PROTECT = {
    "transformer", "transformers", "bert", "gpt", "llm", "llms", "cnn", "rnn",
    "gan", "gans", "vae", "rgb", "gpu", "gpus", "cpu", "cpus", "nerf",
    "rag", "clip", "vit", "lora", "moe", "nlp", "cv", "ml", "ai",
}


def protect_title(title: str) -> str:
    """Brace capitalised acronyms and CamelCase terms so BibTeX cannot lowercase them."""
    if not title:
        return ""

    def wrap(match: re.Match) -> str:
        word = match.group(0)
        if word.startswith("{") or word.startswith("\\"):
            return word
        if len(word) >= 2 and (word.isupper() or word.lower() in _PROTECT
                              or re.search(r"[a-z][A-Z]", word)):
            return "{" + word + "}"
        return word

    return re.sub(r"\{[^{}]*\}|\\[A-Za-z]+|[A-Za-z][A-Za-z0-9\-]*", wrap, title)


# ---------------------------------------------------------------- BibTeX I/O

# A block starts at `@type` and its `{` or `(` delimiter.
_BLOCK_START = re.compile(r"@([A-Za-z]+)\s*([{(])")
# An entry's head: `key,` or a fieldless `key`.
_ENTRY_HEAD = re.compile(r"\s*([^,\s]+)\s*(?:,|$)")
_SPECIAL_TYPES = {"comment", "string", "preamble"}


class _Macro(str):
    """A bare value like `booktitle = cvpr`: a reference to an `@string` macro.

    Kept as a marker type so rendering can re-emit it unbraced; `{cvpr}` would
    turn the reference into the literal text "cvpr" and silently lose the
    proceedings name the macro expands to.
    """


def normalize_doi(value: str) -> str:
    """Strip resolver decoration while preserving literal # and ? in bare DOIs."""
    if isinstance(value, _Macro):
        return value
    value = re.sub(r"^doi:\s*", "", value.strip(), flags=re.I)
    if re.match(r"^https?://(?:dx\.)?doi\.org/", value, re.I):
        value = unquote(urlsplit(value).path.lstrip("/"))
    return value.strip()


def normalize_authors(value: str) -> str:
    """Only top-level separators divide names. Preserve group names and TeX."""
    if isinstance(value, _Macro):
        return value
    depth = 0
    result = []
    for i, ch in enumerate(value):
        if i == 0 or value[i-1] != "\\":
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            elif depth == 0 and (ch == ";" or (ch == "&" and value[i-1:i+2] == " & ")):
                ch = " and "
        result.append(ch)
    return " ".join("".join(result).split())


def _scan_blocks(text: str) -> List[Tuple[str, str, str, int, int, bool]]:
    """Every `@type{...}` / `@type(...)` block as (type, body, raw, start, end, closed).

    Scanning all blocks, not only the `@type{key,` shape, is what lets a caller
    notice a block the entry parser cannot represent (e.g. `@article[Key`) and
    keep it instead of silently dropping it.
    """
    blocks: List[Tuple[str, str, str, int, int, bool]] = []
    pos = 0
    while True:
        m = _BLOCK_START.search(text, pos)
        if not m:
            return blocks
        opener = m.group(2)
        closer = "}" if opener == "{" else ")"
        # The block's own brace precedes `m.end()`, so the body starts at depth 0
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
        closed = i < len(text)
        end = i + 1 if closed else len(text)
        blocks.append((m.group(1), text[m.end():i], text[m.start():end],
                       m.start(), end, closed))
        pos = end


def _split_entries(text: str) -> List[Tuple[str, str, str]]:
    """Yield (entry_type, key, body) triples from BibTeX source."""
    out: List[Tuple[str, str, str]] = []
    for etype, body, _raw, _start, _end, closed in _scan_blocks(text):
        if not closed or etype.lower() in _SPECIAL_TYPES:
            continue
        head = _ENTRY_HEAD.match(body)
        if head:
            out.append((etype, head.group(1), body[head.end():]))
    return out


def _parse_fields(body: str, *, strict: bool = False) -> "OrderedDict[str, str]":
    """Parse `name = {value}` / `name = "value"` / `name = number` pairs."""
    fields: "OrderedDict[str, str]" = OrderedDict()
    i, n = 0, len(body)
    while i < n:
        while i < n and body[i] in ", \t\r\n":
            i += 1
        if i == n:
            break
        m = re.match(r"([A-Za-z][A-Za-z0-9_\-]*)\s*=\s*", body[i:])
        if not m:
            if strict:
                raise ValueError("unsupported field syntax")
            i += 1
            continue
        name = m.group(1).lower()
        i += m.end()
        if strict and (name in fields or i >= n):
            raise ValueError("duplicate or incomplete field")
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
            if strict and depth:
                raise ValueError("unbalanced braces")
            value = body[i + 1: j - 1]
            i = j
        elif ch == '"':
            depth, j = 0, i + 1
            while j < n:
                if body[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if body[j] == "{":
                    depth += 1
                elif body[j] == "}" and depth:
                    depth -= 1
                elif body[j] == '"' and depth == 0:
                    break
                j += 1
            if strict and j == n:
                raise ValueError("unclosed quote")
            value = body[i + 1: j]
            i = j + 1
        else:
            j = i
            while j < n and body[j] not in ",\n":
                j += 1
            bare = body[i:j].strip()
            if strict and not (bare.isidentifier() or bare.isdigit()):
                raise ValueError("unsupported bare value or concatenation")
            value = _Macro(bare) if bare.isidentifier() else bare
            i = j
        if strict and body[i:].lstrip() and not body[i:].lstrip().startswith(","):
            raise ValueError("unsupported concatenation or missing comma")
        normalized = re.sub(r"\s+", " ", value).strip()
        fields[name] = _Macro(normalized) if isinstance(value, _Macro) else normalized
    return fields


def parse_bibtex(text: str) -> List[Dict]:
    """Parse BibTeX source into `[{key, type, fields}]`."""
    entries = []
    for etype, key, body in _split_entries(text):
        entries.append({"key": key, "type": etype.lower(), "fields": _parse_fields(body)})
    return entries


# Encodings tried in order. A Chinese-locale Windows console and editors there
# still default to GBK (cp936); a UTF-8-only read fails on the whole manuscript.
_TEXT_ENCODINGS = ("utf-8-sig", "utf-8", "gbk")


def read_text_file(filepath: str) -> str:
    """Read a text file, falling back through the usual locale encodings.

    Raises the last decode error when nothing works, so a caller can report a
    real failure instead of silently producing empty content.
    """
    raw = Path(filepath).read_bytes()
    error: Optional[Exception] = None
    for encoding in _TEXT_ENCODINGS:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError as exc:
            error = exc
    raise error  # type: ignore[misc]


def parse_bibtex_document(text: str) -> Tuple[List[Dict], List[str], List[str]]:
    """Parse BibTeX source into (entries, preserved blocks, dropped blocks).

    `preserved` holds the `@comment` / `@string` / `@preamble` blocks, or the raw
    text of any block the entry parser cannot represent -- both come back verbatim
    so a rewriter can re-emit them instead of deleting them. `dropped` names input
    the rewriter cannot represent at all: an unterminated block, or an `@` inside
    text between blocks (e.g. `@article[Key`), either of which would vanish.
    """
    entries: List[Dict] = []
    preserved: List[str] = []
    dropped: List[str] = []
    prev_end = 0
    for etype, body, raw, start, end, closed in _scan_blocks(text):
        gap = text[prev_end:start]
        if "@" in gap:
            dropped.append(_snippet(gap))
        elif gap.strip():
            preserved.append(gap.strip())
        prev_end = end
        if not closed:
            dropped.append(_snippet(raw))
        elif etype.lower() in _SPECIAL_TYPES:
            preserved.append(raw.strip())
        else:
            head = _ENTRY_HEAD.match(body)
            if not head:
                dropped.append(_snippet(raw))
            else:
                try:
                    fields = _parse_fields(body[head.end():], strict=True)
                except ValueError as error:
                    dropped.append(f"{_snippet(raw)} ({error})")
                    continue
                entries.append({"key": head.group(1), "type": etype.lower(), "fields": fields})
    tail = text[prev_end:]
    if "@" in tail:
        dropped.append(_snippet(tail))
    elif tail.strip():
        preserved.append(tail.strip())
    return entries, preserved, dropped


def _snippet(text: str) -> str:
    """First line of unrepresented text, for the refusal message."""
    return text.strip().splitlines()[0].strip()[:120]


def parse_bibtex_document_file(filepath: str) -> Tuple[List[Dict], List[str], List[str]]:
    return parse_bibtex_document(read_text_file(filepath))


def parse_bibtex_file(filepath: str) -> List[Dict]:
    return parse_bibtex(read_text_file(filepath))


def render_entry(entry_type: str, key: str, fields: Dict[str, str]) -> str:
    """Render one BibTeX entry with a stable field order."""
    ordered = [f for f in FIELD_ORDER if f in fields]
    extras = [f for f in fields if f not in FIELD_ORDER]
    lines = [f"@{entry_type}{{{key},"]
    for name in ordered + extras:
        value = fields[name]
        if value is None or str(value).strip() == "":
            continue
        if isinstance(value, _Macro):
            lines.append(f"  {name:<13} = {value},")
        else:
            lines.append(f"  {name:<13} = {{{value}}},")
    if len(lines) > 1:
        lines[-1] = lines[-1].rstrip(",")
    lines.append("}")
    return "\n".join(lines)
