#!/usr/bin/env python3
"""Build a citation-support ledger: what each in-text citation is attached to.

Structural validity is not content validity. `validate_citations.py` proves an
entry is well formed and resolvable; it cannot say whether the sentence citing
it is actually supported by that work. That call requires reading the paper, so
this script does not judge. It produces the one artifact that makes the reading
tractable and reviewable:

    sentence (with its \\cite / [@key] / [n])  ->  entry it resolves to  ->  fields

Every row gets a `claim_supported` cell left empty for the auditor to fill.
Empty means unaudited, not supported. The ledger is also the deliverable a
reviewer can check, which is why it is written as a table rather than a report.

Usage:
    python audit_citation_support.py paper.tex refs.bib -o ledger.md
    python audit_citation_support.py paper.md refs.bib --format tsv
    python audit_citation_support.py paper.tex refs.bib --only-uncited

Exit codes: 0 = ledger written, 2 = citations with no matching entry.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import parse_bibtex_file, read_text_file, use_utf8_stdout  # noqa: E402

# LaTeX: \cite{a,b}, \citep, \citet, \citeauthor, \parencite, \textcite, starred
LATEX_CITE = re.compile(
    r"\\(?:no)?(?:paren|text|auto|super|foot|title|author)?cite[a-zA-Z]*\*?"
    r"\s*(?:\[[^\]]*\]\s*){0,2}\{([^}]*)\}",
    re.IGNORECASE,
)
# Pandoc / Markdown: [@key], [@key, p. 3], [see @a; @b]
# The left-context guard rejects an e-mail address (`foo@bar.com`) and escaped `\@`.
PANDOC_CITE = re.compile(r"(?<![A-Za-z0-9_.\-\\])@([A-Za-z0-9_:.\-+/]+[A-Za-z0-9])")
# Numeric styles: [?] is unresolved; [3], [3,4], [3-5]
NUMERIC_CITE = re.compile(r"(?<!\\)\[(\d+(?:\s*[,\u2013\-]\s*\d+)*)\]")

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\u4e00-\u9fff(\\])")
LATEX_NOISE = re.compile(r"\\(?:label|ref|eqref|autoref|cref|Cref|begin|end)\{[^}]*\}")
WHITESPACE = re.compile(r"\s+")

MAX_QUOTE = 240


def split_sentences(text: str) -> list[str]:
    """Sentence-ish units. Good enough to attribute a citation to its context."""
    flat = WHITESPACE.sub(" ", text).strip()
    return [s.strip() for s in SENTENCE_SPLIT.split(flat) if s.strip()]


def strip_latex(text: str) -> str:
    text = LATEX_NOISE.sub("", text)
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", "", text)
    text = text.replace("~", " ").replace("{", "").replace("}", "")
    # A removed citation command leaves "text ." behind; restore "text."
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    return WHITESPACE.sub(" ", text).strip()


def iter_blocks(path: Path) -> list[str]:
    """Paragraph-level blocks; a citation is attributed within its paragraph."""
    raw = read_text_file(str(path))
    # Drop comments and the preamble so @misc{...} patterns are not read as citations.
    if path.suffix.lower() == ".tex":
        raw = re.sub(r"(?<!\\)%.*$", "", raw, flags=re.M)
        body = re.search(r"\\begin\{document\}(.*)\\end\{document\}", raw, re.S)
        if body:
            raw = body.group(1)
    blocks = re.split(r"\n\s*\n", raw)
    return [b for b in blocks if b.strip()]


def collect_citations(blocks: list[str], style: str, *, is_tex: bool = False) -> list[dict]:
    """One row per (citation key, citing sentence)."""
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for block in blocks:
        for sentence in split_sentences(block):
            keys: list[str] = []
            if style in {"auto", "latex"}:
                for match in LATEX_CITE.finditer(sentence):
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
                if (key, sentence) in seen:
                    continue
                seen.add((key, sentence))
                rows.append({"key": key, "context": strip_latex(sentence)})
    return rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a citation-support ledger linking each in-text citation to its "
        "bibliography entry. Does not judge support; leaves that cell for the auditor.",
    )
    parser.add_argument("manuscript", help="manuscript file (.tex or .md)")
    parser.add_argument("bib", help="BibTeX file")
    parser.add_argument(
        "-o", "--output", help="write ledger here (default: stdout)"
    )
    parser.add_argument(
        "--format",
        choices=["md", "tsv"],
        default="md",
        help="ledger format (default: md)",
    )
    parser.add_argument(
        "--style",
        choices=["auto", "latex", "pandoc", "numeric"],
        default="auto",
        help="citation syntax to scan (default: auto for LaTeX + Pandoc)",
    )
    parser.add_argument(
        "--only-uncited",
        action="store_true",
        help="list only bibliography entries never cited",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    use_utf8_stdout()
    args = build_parser().parse_args(argv)

    manuscript = Path(args.manuscript)
    bib_path = Path(args.bib)
    for path in (manuscript, bib_path):
        if not path.is_file():
            sys.stderr.write(f"error: not a file: {path}\n")
            return 1

    try:
        entries = parse_bibtex_file(str(bib_path))
    except Exception as error:  # parser raises a variety of shapes on bad input
        sys.stderr.write(f"error: cannot parse {bib_path}: {error}\n")
        return 1

    by_key = {entry["key"]: entry for entry in entries}
    try:
        blocks = iter_blocks(manuscript)
    except (OSError, UnicodeDecodeError) as error:
        sys.stderr.write(f"error: cannot read {manuscript}: {error}\n")
        return 1
    rows = collect_citations(blocks, args.style, is_tex=manuscript.suffix.lower() == ".tex")

    cited = {row["key"] for row in rows}
    missing = sorted(k for k in cited if k not in by_key)
    uncited = sorted(k for k in by_key if k not in cited)

    # Numeric keys cannot be resolved here; a numeric ledger needs the .bbl order.
    unresolved_numeric = [k for k in missing if k.startswith("#")]

    out_lines: list[str] = []
    if args.format == "md":
        out_lines.append(f"# Citation support ledger\n")
        out_lines.append(
            f"Manuscript: `{manuscript.name}`  |  Bibliography: `{bib_path.name}` "
            f"({len(entries)} entries)  |  Citation instances: {len(rows)}  "
            f"|  Distinct keys cited: {len(cited)}\n"
        )
        out_lines.append(
            "`claim_supported` is deliberately empty: empty means **unaudited**, not "
            "supported. Fill it by reading each cited work against its sentence.\n"
        )
        if missing:
            out_lines.append(
                f"**{len(missing)} citation(s) have no matching entry:** "
                + ", ".join(f"`{m}`" for m in missing)
                + "\n"
            )
        if not args.only_uncited:
            out_lines.append("| # | Citation | Entry | Context | claim_supported |")
            out_lines.append("| --- | --- | --- | --- | --- |")
            for index, row in enumerate(rows, start=1):
                entry = by_key.get(row["key"])
                if entry:
                    title = str(entry["fields"].get("title", "")).replace("|", "/")
                    year = str(entry["fields"].get("year", ""))
                    label = f"{title[:90]}{'...' if len(title) > 90 else ''} ({year})"
                elif row["key"].startswith("#"):
                    label = "_numeric style: resolve via .bbl_"
                else:
                    label = "**MISSING ENTRY**"
                context = row["context"]
                if len(context) > MAX_QUOTE:
                    context = context[:MAX_QUOTE] + "..."
                context = context.replace("|", "\\|")
                out_lines.append(f"| {index} | `{row['key']}` | {label} | {context} |  |")
            out_lines.append("")
        if uncited:
            out_lines.append(
                f"\n**{len(uncited)} entries never cited:** "
                + ", ".join(f"`{u}`" for u in uncited)
            )
    else:
        out_lines.append("index\tkey\ttitle\tyear\tcontext\tclaim_supported")
        if not args.only_uncited:
            for index, row in enumerate(rows, start=1):
                entry = by_key.get(row["key"]) or {"fields": {}}
                title = str(entry["fields"].get("title", "")).replace("\t", " ")
                year = str(entry["fields"].get("year", ""))
                context = row["context"].replace("\t", " ")
                out_lines.append(
                    f"{index}\t{row['key']}\t{title}\t{year}\t{context}\t"
                )
        # Same uncited block as the markdown ledger, as tab-separated rows
        # (key, title, year). `--only-uncited` used to print the header alone.
        if uncited:
            out_lines.append("")
            out_lines.append(f"# {len(uncited)} entries never cited")
            out_lines.append("key\ttitle\tyear")
            for uncited_key in uncited:
                fields = by_key[uncited_key]["fields"]
                title = str(fields.get("title", "")).replace("\t", " ")
                year = str(fields.get("year", ""))
                out_lines.append(f"{uncited_key}\t{title}\t{year}")

    text = "\n".join(out_lines) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        sys.stderr.write(
            f"ledger: {args.output} ({len(rows)} citation instances, "
            f"{len(missing)} missing, {len(uncited)} uncited)\n"
        )
    else:
        sys.stdout.write(text)

    if args.only_uncited:
        return 0
    # Numeric citations cannot be resolved without the .bbl; do not fail on them.
    if len(missing) > len(unresolved_numeric):
        sys.stderr.write(
            "citations with no matching entry: "
            + ", ".join(m for m in missing if not m.startswith("#"))
            + "\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
