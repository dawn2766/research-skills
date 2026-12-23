"""Shared scanner for the key checker and the sentence-to-source ledger."""

from __future__ import annotations

import re
from pathlib import Path

from _common import read_text_file


LATEX_CITE = r"\\(?P<command>(?i:(?:no|paren|text|auto|super|foot|title|author|smart|full)?cite[a-z]*))\*?"
MULTICITES = {"cites", "parencites", "textcites", "autocites", "smartcites",
              "supercites", "footcites", "footcitetexts"}
MULTICITE_NOTES = re.compile(r"(?:\s*\([^)]*\)){0,2}")
CITE_GROUP = re.compile(r"(?:\s*\[[^\]]*\]){0,2}\s*\{([^{}]*)\}")
# Pandoc / Markdown: [@key], [@key, p. 3], [see @a; @b]
# The left-context guard rejects an e-mail address (`foo@bar.com`) and escaped `\@`.
PANDOC_CITE = re.compile(r"(?<![A-Za-z0-9_.\-\\])-?@([A-Za-z0-9_](?:[A-Za-z0-9_:.\-+/]*[A-Za-z0-9_])?)")
# Numeric styles: [?] is unresolved; [3], [3,4], [3-5]
NUMERIC_CITE = re.compile(r"(?<!\\)\[(\d+(?:\s*[,\u2013\-]\s*\d+)*)\]")

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\u4e00-\u9fff(\\])|(?<=[。！？])\s*")
CITE_OR_SPLIT = re.compile(SENTENCE_SPLIT.pattern + "|" + LATEX_CITE)
WHITESPACE = re.compile(r"\s+")


def _sentences(block: str, style: str, nocite_keys: set[str] | None):
    """Yield each sentence and its in-text keys, tracking bibliography selections separately."""
    text = WHITESPACE.sub(" ", block).strip()
    tokens = CITE_OR_SPLIT if style in {"auto", "latex"} else SENTENCE_SPLIT
    start = citation_end = 0
    keys = []
    for token in tokens.finditer(text):
        # A period in a citation note such as [see Fig. A] must not split the sentence.
        if token.start() < citation_end:
            continue
        if not token.lastgroup:
            yield text[start:token.start()], keys
            start = token.end()
            keys = []
            continue
        name = token["command"].lower()
        multi = name in MULTICITES
        pos = token.end()
        if multi:
            pos = MULTICITE_NOTES.match(text, pos).end()
        while group := CITE_GROUP.match(text, pos):
            citation_end = group.end()
            group_keys = [k.strip() for k in group[1].split(",") if k.strip()]
            if name != "nocite":
                keys.extend(group_keys)
            elif nocite_keys is not None:
                nocite_keys.update(group_keys)
            if not multi:
                break
            pos = citation_end
    if start < len(text):
        yield text[start:], keys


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
                      nocite_keys: set[str] | None = None) -> list[dict]:
    r"""One row per (key, citing sentence). Collect \nocite selections separately if requested."""
    rows: list[dict] = []

    for block in blocks:
        for sentence, keys in _sentences(block, style, nocite_keys):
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
