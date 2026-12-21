#!/usr/bin/env python3
"""Build a citation-support ledger: what each in-text citation is attached to.

Structural checks can identify missing keys. Judging support requires reading
the cited work in context. The ledger pairs each occurrence with nearby text:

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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import parse_bibtex_document_file, use_utf8_stdout  # noqa: E402

from _citations import collect_citations, iter_blocks  # noqa: E402

MAX_QUOTE = 240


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
        help="list only bibliography entries with no citation detected in this file",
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

    numeric = args.style == "numeric"
    if numeric and args.only_uncited:
        sys.stderr.write("error: finding uncited entries requires mapping numbers via the rendered bibliography or .bbl\n")
        return 1
    try:
        entries, _, dropped = parse_bibtex_document_file(str(bib_path))
        if dropped:
            raise ValueError(f"unsupported or malformed BibTeX: {dropped[0]}")
    except Exception as error:  # parser raises a variety of shapes on bad input
        sys.stderr.write(f"error: cannot parse {bib_path}: {error}\n")
        return 1

    by_key = {entry["key"]: entry for entry in entries} if not numeric else {}
    if not numeric and len(by_key) != len(entries):
        sys.stderr.write("error: duplicate bibliography key, cannot map citations unambiguously\n")
        return 1
    try:
        blocks = iter_blocks(manuscript)
    except (OSError, UnicodeDecodeError) as error:
        sys.stderr.write(f"error: cannot read {manuscript}: {error}\n")
        return 1
    rows = collect_citations(blocks, args.style, is_tex=manuscript.suffix.lower() == ".tex")

    cited = {row["key"] for row in rows}
    missing = sorted(cited - by_key.keys()) if not numeric else []
    uncited = sorted(by_key.keys() - cited)
    if numeric:
        sys.stderr.write("numeric citations require manual mapping via the rendered bibliography or .bbl\n")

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
                elif numeric:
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
                f"\n**{len(uncited)} entries with no citation detected in this file:** "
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
            out_lines.append(f"# {len(uncited)} entries with no citation detected in this file")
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
            + ("numeric mapping pending)\n" if numeric else f"{len(missing)} missing, {len(uncited)} uncited)\n")
        )
    else:
        sys.stdout.write(text)

    if args.only_uncited:
        return 0
    # Numeric citations cannot be resolved without the .bbl; do not fail on them.
    if missing:
        sys.stderr.write(
            "citations with no matching entry: "
            + ", ".join(missing)
            + "\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
