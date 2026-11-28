---
name: research-literature
description: "Manage a bibliography: turn identifiers into BibTeX entries, format, deduplicate, and validate .bib files. Use for DOI to BibTeX, arXiv/PMID to BibTeX, BibTeX 生成, .bib 格式化, 去重, 引用校验, BibTeX 检查, citation key 规范, and reference list cleanup. Audits whether entries are complete and resolvable; finding papers and searching prior art is a separate skill."
metadata:
  family: research
  requires: research-core
  pipeline_stages: write
---

# Research Literature

Load `research-core` first. This skill owns the `.bib` file. It does not search for papers and does not audit what a manuscript claims its citations mean.

| The task | Where |
| --- | --- |
| Find papers, prior art, related work, track new work | `research-search` |
| Turn a DOI into a BibTeX entry | §2 |
| Turn a PMID, arXiv ID, or publisher URL into a BibTeX entry | §2 — it resolves to a DOI first, or hands the lookup to `research-search` |
| Clean, deduplicate, or renormalize an existing `.bib` | §3 |
| Check a citation list for duplicates, missing fields, or broken identifiers | §4 |
| Build the ledger for a claim–citation audit | §5 |
| Decide whether a citation supports the sentence it is attached to | read the cited work — the ledger in §5 makes this tractable, the judgement is yours |

## 1. Entry Conventions

A BibTeX entry is only useful if it can be rechecked later.

- **Complete fields.** Every required field for the entry type, plus `doi` or `eprint` so the source can be resolved again.
- **Stable key from author-year.** `Vaswani2017Attention` survives re-sorting and re-importing; `vaswani_paper_1` does not.
- **Consistent type.** A conference paper is `@inproceedings` with `booktitle`, not `@article` with a `journal` that is really a proceedings name.
- **Preserve supplied keys.** If the user hands you a `.bib`, keep existing keys unless asked to rekey; changing them breaks every `\cite` in the manuscript.
- **Protect capitalization.** Wrap acronyms and CamelCase terms in braces (`{BERT}`, `{Transformer}`) or the style file lowercases them.

Never fabricate an entry to fill a slot. If a needed citation does not exist, say so — that is often the paper's actual contribution.

## 2. Identifier To BibTeX

**Run every `scripts/...` command in this skill from its base directory** — the directory the `skill` tool reported when it loaded. A relative `scripts/` path run from the user's workspace fails with `can't open file ...\workspace\scripts\doi_to_bibtex.py`; `cd` to the base directory first or prefix the script path with it.

```bash
python scripts/doi_to_bibtex.py 10.1109/CVPR.2016.90
```

Resolves through DOI content negotiation (Crossref / DataCite / mEDRA) and prints a complete entry.

**Only two scripts here need `requests`:** `doi_to_bibtex.py` and `validate_citations.py` both import it at module level, so every invocation of either needs it installed — including plain `validate_citations.py refs.bib` without `--check-dois`. `format_bibtex.py` and `audit_citation_support.py` are standard-library only and run under any Python 3.9+.

If one of the two raises `ModuleNotFoundError: No module named 'requests'`, the interpreter you picked is not the one with the dependency — not a broken script. Probe and switch interpreter before installing anything:

```bash
python  -c "import sys, requests; print(sys.executable, requests.__version__)"
python3 -c "import sys, requests; print(sys.executable, requests.__version__)"
py -3   -c "import sys, requests; print(sys.executable, requests.__version__)"
```

Use the absolute path of the interpreter that succeeds for the rest of the task. On Windows the bare `python` may resolve to a Store stub with nothing installed. Only if no interpreter has `requests`, install it once (`python -m pip install requests`) or resolve the DOI through a browser and hand-write the entry from the publisher page — never present a partial entry as complete.

For identifiers other than DOI — PMID, PMCID, arXiv ID, or a publisher URL — this skill's scope ends at the DOI because resolving those forms is a lookup task. Use `research-search`, whose `extract_metadata.py` accepts all of them and can emit BibTeX directly:

```bash
# run from the research-search skill directory
python scripts/extract_metadata.py --arxiv 2301.00001 --format bibtex
```

If `research-search` is not installed, resolve the identifier to a DOI through the publisher or a DOI resolver first, then use `doi_to_bibtex.py`.

## 3. Formatting And Deduplication

```bash
python scripts/format_bibtex.py refs.bib -o fixed.bib     # write elsewhere
python scripts/format_bibtex.py refs.bib --in-place       # overwrite the input
```

Writing is **opt-in**: without `-o` or `--in-place` the result goes to stdout and the input is untouched.

Normalizes field order and spacing. Sorting and deduplication are **opt-in**: `--sort key|year|author|title` and `--deduplicate`. A plain run leaves the entry order and every duplicate untouched, so do not report a file clean after one.

Deduplication is exact: same DOI, or same citation key. Near-duplicates — same title under two keys, a preprint and its published version — are not detected and stay your judgement:

- Same DOI or arXiv ID under two keys → one entry, keep the key the manuscript already cites.
- Same title, different venue → almost always a preprint and its published version. Keep the published one unless the user needs the preprint.
- Same work under different capitalization or punctuation → same entry.
- Different sources with different key conventions hide duplicates → `--rekey` first, then deduplicate.

## 4. Validating A Citation List

```bash
python scripts/validate_citations.py refs.bib               # structural checks only
python scripts/validate_citations.py refs.bib --check-dois  # also resolve identifiers
python scripts/validate_citations.py refs.bib --manuscript paper.tex   # also align with a manuscript
```

Reports duplicate keys, malformed or missing required fields, and (with `--check-dois`) identifiers that do not resolve. Uncited entries and citations with no matching entry require `--manuscript`; a bare run cannot see a manuscript and does not report them.

What a clean run does **not** establish: that the cited work says what the sentence claims. Structural validity is not content validity — a perfectly formed entry can support nothing.

## 5. The Citation Support Ledger

Structural checks stop at the `.bib`. The question that actually decides whether a paper survives review — *does this work support the sentence it is attached to* — needs the sentence and the entry side by side, for every citation.

Build that table mechanically, then audit it by reading:

```bash
python scripts/audit_citation_support.py paper.tex refs.bib -o ledger.md
python scripts/audit_citation_support.py paper.md  refs.bib --format tsv
python scripts/audit_citation_support.py paper.tex refs.bib --only-uncited
```

It scans `\cite*{}` (all natbib/biblatex variants), `[@key]` Pandoc citations, and numeric `[3]` style (`--style numeric`), attributes each citation to its sentence, resolves it against the `.bib`, and leaves a `claim_supported` column **empty**. Empty means unaudited, not supported.

The script does not judge support and must not be reported as if it did. Its job is to make the reading finite and reviewable:

- One row per (citation, sentence) — a key cited in five places gets five rows, because a paper can be cited correctly in four and wrongly in the fifth.
- `**MISSING ENTRY**` and the never-cited list are the mechanical findings; report them as facts.
- For every row, open the cited work and fill `claim_supported` with one of: `supported`, `partly` (narrow the sentence), `unsupported` (fix or drop the citation), `unread` (say so — do not guess).

Exit `2` means at least one citation has no matching entry. That is a structural failure, not a content finding; fix it before auditing support.

The finished ledger is also a deliverable: it shows an auditor or reviewer exactly which claims rest on which sources.

## 6. CCF Venue Lookup

How to look up a venue's family and tier: `venue-map.md` in the `research-core` skill directory — that is the base directory the `skill` tool reported when `research-core` loaded, not a path under this skill. Never state a tier you have not confirmed; tiers change between editions and vary by track.

## Output

Deliver the modified or generated `.bib`, plus a short note on what changed: entries added, duplicates merged and which key survived, fields filled from a resolver, and anything you could not resolve. For a pure validation request, deliver the report and do not edit the file.

## Boundaries

- **Finding papers, prior art, related work, tracking new work** → `research-search`.
- **Auditing whether a manuscript's claims are supported by its citations** → `research-core` (evidence audit).
- **Writing related-work prose** → `research-writing`.
- **Managing a reference library in Zotero, EndNote, or a similar manager** → outside this family; this skill owns the `.bib` file, not the account behind it.