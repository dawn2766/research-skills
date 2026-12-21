"""Shared scanner for the key checker and the sentence-to-source ledger."""

from __future__ import annotations

import re
from pathlib import Path

from _common import read_text_file


# LaTeX: \cite{a,b}, \citep, \citet, \citeauthor, \parencite, \textcite, starred
LATEX_CITE = re.compile(
    r"\\(?:no|paren|text|auto|super|foot|title|author|smart|full)?cite[a-zA-Z]*\*?"
    r"\s*(?:\[[^\]]*\]\s*){0,2}\{([^}]*)\}",
    re.IGNORECASE,
)
# Pandoc / Markdown: [@key], [@key, p. 3], [see @a; @b]
# The left-context guard rejects an e-mail address (`foo@bar.com`) and escaped `\@`.
PANDOC_CITE = re.compile(r"(?<![A-Za-z0-9_.\-\\])-?@([A-Za-z0-9_](?:[A-Za-z0-9_:.\-+/]*[A-Za-z0-9_])?)")
# Numeric styles: [?] is unresolved; [3], [3,4], [3-5]
NUMERIC_CITE = re.compile(r"(?<!\\)\[(\d+(?:\s*[,\u2013\-]\s*\d+)*)\]")

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\u4e00-\u9fff(\\])|(?<=[。！？])\s*")
WHITESPACE = re.compile(r"\s+")


def split_sentences(text: str) -> list[str]:
    """Sentence-ish units. Good enough to attribute a citation to its context."""
    flat = WHITESPACE.sub(" ", text).strip()
    return [s.strip() for s in SENTENCE_SPLIT.split(flat) if s.strip()]


def iter_blocks(path: Path) -> list[str]:
    """Paragraph-level blocks; a citation is attributed within its paragraph."""
    raw = read_text_file(str(path)).replace("\r\n", "\n").replace("\r", "\n")
    # Drop comments and the preamble so @misc{...} patterns are not read as citations.
    if path.suffix.lower() == ".tex":
        raw = re.sub(r"(?<!\\)%.*$", "", raw, flags=re.M)
        body = re.search(r"\\begin\{document\}(.*)\\end\{document\}", raw, re.S)
        if body:
            raw = body.group(1)
        raw = re.sub(r"\\begin\{(verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}", " ", raw, flags=re.S)
    else:
        raw = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "\n", raw, flags=re.M | re.S)
        raw = re.sub(r"(`+)[^\n]*?\1|<!--.*?-->", " ", raw, flags=re.S)
    blocks = re.split(r"\n\s*\n", raw)
    return [b for b in blocks if b.strip()]


def collect_citations(blocks: list[str], style: str, *, is_tex: bool = False,
                      include_nocite: bool = False) -> list[dict]:
    """One row per (citation key, citing sentence)."""
    rows: list[dict] = []

    for block in blocks:
        for sentence in split_sentences(block):
            keys: list[str] = []
            if style in {"auto", "latex"}:
                for match in LATEX_CITE.finditer(sentence):
                    if match.group(0).lower().startswith(r"\nocite"):
                        if not include_nocite or match.group(1).strip() == "*":
                            continue
                    keys.extend(k.strip() for k in match.group(1).split(",") if k.strip())
            if style == "pandoc" or (style == "auto" and not is_tex):
                keys.extend(PANDOC_CITE.findall(sentence))
            if style == "numeric":
                for match in NUMERIC_CITE.finditer(sentence):
                    for part in match.group(1).split(","):
                        part = part.strip()
                        range_match = re.fullmatch(r"(\d+)\s*[\u2013\-]\s*(\d+)", part)
                        if range_match:
                            lo, hi = int(range_match.group(1)), int(range_match.group(2))
                            if lo <= hi and hi - lo <= 100:
                                keys.extend(f"#{n}" for n in range(lo, hi + 1))
                            else:
                                keys.extend([f"#{lo}", f"#{hi}"])
                        elif part.isdigit():
                            keys.append(f"#{part}")

            for key in dict.fromkeys(keys):
                # Removing arbitrary LaTeX commands would erase qualifiers such as
                # \emph{only} as well as literal numbers inside \num{...}.
                rows.append({"key": key, "context": sentence})
    return rows
