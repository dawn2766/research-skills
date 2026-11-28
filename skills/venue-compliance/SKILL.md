---
name: venue-compliance
description: "Check and prepare a submission package against one venue's exact rules. Use for 投稿检查, 会议格式, 模板套用, page limit, 页数超了, anonymity, 双盲, AI-use statement, ethics and reproducibility statements, PDF build, and camera-ready. Verifies the current official call for the specific venue, year, and track. Rewriting the manuscript belongs to research-writing."
metadata:
  family: research
  requires: research-core
  pipeline_stages: submit
---

# Venue Compliance

Load `research-core` first. Compliance is mechanical and exact — a correct paper in the wrong format is rejected without review.

## 1. Pin The Target

Never check against a remembered rule. Establish, and state back to the user:

- Venue, **year**, **track** (main / findings / short / SoK / artifact / workshop), and stage (abstract, submission, revision, camera-ready).
- The official source you are using for each rule.

If the user gives only a venue name, ask for the year and track, or look up the current call. A paper target changes every cycle — page budgets, anonymity, and required statements all move.

## 2. Get The Rules From The Official Source

Read the current call and author kit. Capture only what affects the artifact:

| Item | What to record |
| --- | --- |
| Class / style files | Exact filenames and where they came from |
| Page budget | Limit, what counts (references? appendix? acknowledgments?), and how it is measured |
| Anonymity | Double-blind, single-blind, or open; what must be removed (names, acknowledgments, links, metadata) |
| Required statements | Ethics, AI use, reproducibility, artifact, limitations, data availability |
| Reference style | BibTeX style file, and whether `\cite` forms are checked |
| Supplementary policy | Allowed? limited? reviewed? |
| Submission mechanics | Portal, PDF/A or size limits, metadata fields, conflicts |

If the official page contradicts a bundled template, **the official page wins**. Note the discrepancy rather than silently choosing.

## 3. Templates

LaTeX template kits ship under `assets/templates/<VENUE>/`, one directory per venue. `assets/templates/download_log.txt` records what was fetched and when.

**They are a snapshot, not an authority.** A bundled kit is a starting point; the official author kit for *this* submission cycle is the requirement. Where they differ, the official kit wins.

**Some files are pointers, not content.** Most venues ship the same publisher files (`acmart.cls`, `IEEEtran.cls`, `llncs.cls`, `ACM-Reference-Format.bst`, the sample PDFs). Those bytes are stored once under `assets/templates/_shared/`, and the redundant copies are three-line pointer files whose first line is `# Identical to _shared/<hash>.<ext>`. Every pointer is under 220 bytes and has exactly three lines, which is how you recognize one.

All commands in this section use paths relative to **this skill's base directory** — the directory the `skill` tool reported when it loaded. `cd` there first, or prefix each path with that base directory; a relative path run from the workspace silently misses.

Consequences you must handle:

- **Never treat a pointer as the file.** Copying `assets/templates/ACM/acmart.cls` into a project gives you a text comment, not a LaTeX class, and the build fails with a confusing error.
- **Resolve it first.** `assets/templates/_shared/MANIFEST.json` maps every pointer path to its target, so the portable route is a lookup rather than text parsing:

```bash
# ask the manifest: path -> _shared target
python -c "import json;m=json.load(open('assets/templates/_shared/MANIFEST.json'));print(m['ACM/acmart.cls'])"
```

- **A venue that has a genuinely distinct version keeps a real file.** If a venue's `acmart.cls` differs from the common one, it is stored in full at that venue's path and that is the one to use — pointers exist only where the bytes are identical to another copy. So: use the file if it is real; resolve it if it starts with `# Identical to`.
- **Full mapping:** `assets/templates/_shared/MANIFEST.json` lists every pointer path and its target; it is authoritative if you need to check one.

**Find files without listing the tree.** The directory is large; never enumerate it recursively into context. List one level, or one venue:

```bash
ls assets/templates            # venue directories
ls assets/templates/CVPR       # what this venue ships
```

Resolve the actual file before using a name. A venue's directory mixes real files and pointers, so:

1. List only that venue's directory.
2. Read its `README.md` if present.
3. Identify the real class, `.sty`, and `.bst` files — a first line of `# Identical to` means resolve it through the manifest first.
4. Use those exact filenames in the preamble.

Do not name a style file from memory — a plausible-looking `\usepackage{iclr2027_conference}` when only a 2026 file exists fails the build. Verify the file exists, then use it.

Copy the template into the project rather than editing it in place, and keep the class files alongside the `.tex` so the build is reproducible.

**Check the toolchain before promising a build.** Expect MiKTeX or TeX Live with `pdflatex`/`xelatex`/`latexmk`, plus `ctex` for Chinese, and Poppler (`pdftotext`, `pdfinfo`) for the anonymity grep. Verify rather than assume:

```bash
pdflatex --version; xelatex --version; latexmk -v; pdftotext -v
```

Use `xelatex` or `latexmk -xelatex` for Chinese manuscripts. If MiKTeX is configured to auto-install packages, a missing package turns `pdflatex` into an interactive prompt that hangs an agent — run with `-interaction=nonstopmode` and, if it stalls, set `MIKTEX_AUTOINSTALL=0` and report the missing package instead of waiting. Use `pdfinfo` for page count and `pdftotext` to grep a built PDF for names and affiliations during the anonymity check.

## 4. Build And Check

Compile, then check in this order:

1. **Compiles cleanly** — no errors. Warnings about references, labels, or overfull boxes are checked individually, not ignored.
2. **Page count** — measure the way the venue measures. `pdfinfo paper.pdf | grep Pages`; if references or the appendix count, verify with them included.
3. **Anonymity** — search the PDF and its metadata for author names, affiliations, emails, acknowledgments, funding, repository links, and "our previous work" self-references. `pdftotext paper.pdf - | grep -i <name>` and check `pdfinfo` metadata too.
4. **Required statements** — present, correctly placed, within their own page allowance if they have one.
5. **References** — style file applied; no `??` or unresolved citations.
6. **Floats** — no figure or table pushed to a page that breaks the layout; captions attached.
7. **Fonts and size** — not manually shrunk to fit; that is a compliance violation, not a fix.

For an over-limit paper, report the overage in pages and hand it to `research-writing` for compression. Do not shrink fonts, margins, or `\vspace` beyond what the class allows.

## 5. Camera-Ready

Beyond the submission checks:

- Remove line numbers and anonymization.
- Fill in author block, affiliations, emails, ORCID if required.
- Insert DOI, ISBN, copyright block, and conference metadata where the template expects them.
- Acknowledge funding per the funder's requirement.
- Confirm the class option is the final/camera-ready one.
- Re-check page limits; some venues allow an extra page for camera-ready.

## 6. Output

Return a checklist with an explicit status per item — pass, fail, or not verifiable — and the exact command or location of the evidence. State the source and date of every rule you applied.

Do not claim a package is compliant on the basis of a remembered requirement or a template's default. If you could not verify a rule against the official source, say `unverified` and name what the user must confirm.

## Boundaries

- Compressing content to fit → `research-writing`.
- Deciding whether the science is sound → `research-review`.
- Authoring figures → `paper-figures`.
- A deadline or format rule supplied by the user overrides this skill's defaults.
