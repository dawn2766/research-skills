# CCF Conference LaTeX Templates

This directory caches LaTeX kits and partial examples from conference websites, publisher repositories and community projects. Check the target cycle's official author instructions before using any file. A folder name does not establish a kit's provenance or validity for that venue.

**Note:** Most conferences use publisher templates (ACM acmart, IEEEtran, Springer LNCS, etc.) which are shared across many conferences. Only conferences with distinctive per-conference templates have dedicated folders with their own files.

## Structure

Flat directory — all conference folders are at the top level.

**Files are either real or pointers.** Most conferences ship the same publisher files (`acmart.cls`, `IEEEtran.cls`, `llncs.cls`, `ACM-Reference-Format.bst`, `sampleteaser.pdf`, and the other acmart sample assets). Those bytes are stored once under `_shared/`, and each redundant copy is a 3-line pointer file:

```
# Identical to _shared/7665b2a48d6f6cc50be2.cls
# sha256 7665b2a48d6f6cc50be2c9478b9dd70e87b14ece69c99edd109b921e0aa416db
# This venue's template set includes this file; the identical bytes are at the path above.
```

A venue whose file genuinely differs keeps a **real** file at its own path — for example `VLDB/acmart.cls` is stock acmart v1.70, stored in full because the newer version changed layout. Pointers exist only where the bytes are identical to another copy.

To use a template:

1. Resolve the selected directory into a new or empty location outside this library.
   ```bash
   python path/to/templates/resolve_pointers.py CVPR my_paper
   ```
   The bundled `resolve_pointers.py` checks each pointer against `_shared/MANIFEST.json` and the stored SHA-256 digest before copying. It handles every extension and nested subdirectories. A checksum match confirms consistency with the cached bytes only.
2. Confirm no pointer is left behind — every remaining file should be real content. This works on Linux/macOS and in Git Bash:
   ```bash
   grep -rl '^# Identical to _shared/' my_paper
   ```
   In Windows PowerShell:
   ```powershell
   Get-ChildItem my_paper -Recurse -File | Where-Object {
     (Get-Content $_.FullName -TotalCount 1) -like '# Identical to _shared/*' }
   ```
   Both commands must print nothing.
3. Verify the resolved class, year, preamble and required companion files against the official kit. Compile with the supplied build instructions.

`_shared/MANIFEST.json` maps every pointer path to its target. That manifest is the authority: resolve a pointer through it rather than trusting the file's own first line, and never assume a path listed above is real content because it is listed. `resolve_pointers.py` resolves only pointers — real venue files are copied verbatim and never overwritten.

```
venue-compliance/assets/templates/
|-- README.md
|
|-- [Publisher Base Templates - shared across multiple conferences]
|-- ACM/                           # ACM SIGPLAN/SIGPROC acmart class
|   |-- acmart.cls                 # Main class -> _shared
|   |-- ACM-Reference-Format.bst   # BibTeX style -> _shared
|   |-- acmart.dtx / acmart.ins    # Source + installer -> _shared
|-- IEEE/                          # IEEEtran class
|   |-- IEEEtran.cls               # Main class -> _shared
|-- USENIX/                        # USENIX conference style
|   |-- usenix-2020-09.sty         # Style file -> _shared
|   |-- usenix2019_v3.sty          # -> _shared
|   |-- usenix2019_v3.1.tex        # Template -> _shared
|-- Springer/                      # Springer LNCS
|   |-- llncs.cls                  # LNCS class -> _shared
|   |-- splncs04.bst               # Bibliography style -> _shared
|-- ACL/                           # ACL/NAACL/EMNLP/CoNLL style
|   |-- acl.sty                    # ACL style (from github.com/acl-org/acl-style-files) -> _shared
|   |-- acl_latex.tex              # Template -> _shared
|-- LIPIcs/                        # LIPIcs (Dagstuhl)
|   |-- lipics-v2021.cls           # LIPIcs v2021 class -> _shared (name must match \ProvidesClass)
|   |-- lipics-v2021-authors-guidelines.pdf
|   |-- lipics-v2021-sample-article.tex / .bib
|-- SIAM/                          # SIAM
|   |-- siamltex.cls               # SIAM class (real file)
|   |-- siamltex.sty
|   |-- siam10.clo
|   |-- siam.bst
|   |-- lexample.tex               # Example
|
|-- [Conference-Specific Templates - distinctive per-conference files]
|-- AAAI/                          # AAAI 2026
|   |-- aaai2026.sty              # (from github.com/lizhemin15/AAAI-2026-Latex-Unified)
|   |-- aaai2026.bst
|   |-- aaai2026_template.tex
|-- NeurIPS/                       # NeurIPS 2026
|   |-- neurips_2026.sty          # (verified, Jan 2026)
|   |-- neurips_2026.tex
|   |-- checklist.tex             # Required checklist
|-- ICML/                          # ICML 2026
|   |-- icml2026.sty             # (verified, Oct 2025)
|   |-- icml2026.bst
|   |-- algorithm.sty / algorithmic.sty / fancyhdr.sty / natbib.sty
|   |-- example_paper.tex / .bib
|-- CVPR/                          # CVPR 2026 (CVF/TheCVF)
|   |-- cvpr.sty                  # (verified 2026)
|   |-- main.tex / preamble.tex / rebuttal.tex
|   |-- main.bib
|   |-- ieeenat_fullname.bst
|   |-- sec/
|-- ICCV/                          # CVPR 2026 sample under an ICCV folder, verify against the ICCV kit
|   |-- iccv.sty                   # same bytes as CVPR's cvpr.sty
|   |-- cvpr.sty                   # the sample does \usepackage{cvpr}; TeX resolves by filename
|   |-- main.tex / preamble.tex / rebuttal.tex
|   |-- main.bib
|   |-- ieeenat_fullname.bst
|   |-- sec/
|-- ECCV/                          # ECCV 2026
|   |-- eccv.sty                  # (from github.com/paolo-favaro/paper-template)
|   |-- eccvabbrv.sty
|   |-- llncs.cls                 # LNCS v2.22 real file: ECCV pins the 2022 class, _shared has v2.24
|   |-- main.tex / main.bib
|   |-- splncs04.bst              # -> _shared
|   |-- ECCV_2026_Paper_Template.pdf
|-- IJCAI/                         # IJCAI 2026
|   |-- ijcai26.sty               # (from ijcai.org, Dec 2025)
|   |-- ijcai26.tex
|   |-- ijcai26.bib
|   |-- named.bst
|-- ICLR/                          # ICLR (OpenReview)
|   |-- iclr2026_conference.sty   # (from github.com/ICLR/Master-Template)
|   |-- iclr2025_conference.sty
|   |-- iclr2021_conference.sty
|   |-- iclr2020_conference.sty
|   |-- iclr2019_conference.sty
|-- MICRO/                         # MICRO 2026
|   |-- main.tex                  # (from microarch.org/micro59, Feb 2026)
|   |-- acmart.cls                # stock acmart v2.14 real file: newer than the shared v1.55
|   |-- ACM-Reference-Format.bst  # real file: acmart v1.90 bst (Mar 2023), newer than the shared 2017 one
|   |-- sample-base.bib           # real file: short 4-entry bib, unlike the shared 265-entry one
|-- VLDB/                          # VLDB/PVLDB
|   |-- acmart.cls                # older stock acmart v1.70 real file: retained because the newer versions changed layout
|   |-- main.tex                  # PVLDB template
|   |-- sample.bib
|   |-- ACM-Reference-Format.bst  # real file: 2017 bst plus later upstream ACM fixes (articleno, location), so it differs from the shared copy
|   |-- figures/
|-- MICCAI/                        # MICCAI 2026
|   |-- MICCAI2026-main conference paper template.tex
|   |-- llncs.cls                 # LNCS base class -> _shared
|   |-- splncs04.bst              # -> _shared
|   |-- fig1.eps / history.txt / readme.txt
|   |-- (from conferences.miccai.org/2026)
|-- NDSS/                          # NDSS 2026
|   |-- bare_conf_NDSS2026.tex    # (from ndss-symposium.org, Jan 2026)
|   |-- IEEEtran.cls              # Conference-specific version (real file)
|-- SoCG/                          # SoCG (Computational Geometry)
|   |-- socg-lipics-v2021.cls     # (from computational-geometry.org, v0.9, 2022)
|   |-- lipics-v2021.cls          # -> _shared; the wrapper \LoadClass{lipics-v2021}, so it must be present
|   |-- (uses LIPIcs base class, line-counting instead of page-counting)
|
|-- [Per-Conference ACM Folders - full acmart package]
|-- ACM-MM/ / SIGGRAPH/ / SIGCOMM/ / SOSP/ / ASPLOS/ / ...
|
|-- [Per-Conference IEEE Folders]
|-- SC/ / INFOCOM/ / ICDE/ / ICDM/ / RTSS/ / ...
|
|-- [Per-Conference USENIX Folders]
|-- NSDI/ / FAST/ / OSDI/ / USENIX-ATC/ / USENIX-Security/ / LISA/ / HotStorage/ / IMC/
|
|-- [Per-Conference Springer/LNCS Folders]
|-- CRYPTO/ / EUROCRYPT/ / ESORICS/ / CADE/ / CAV/ / CONCUR/ / ...
|
|-- [Per-Conference ACL Folders]
|-- ACL/ / EMNLP/ / NAACL/ / COLING/ / CoNLL/
```

## Historical source notes

These notes are leads for locating upstream files. They do not document current venue approval or a complete verification history.

| Conference | Source | URL |
|-----------|--------|-----|
| AAAI 2026 | GitHub (community) | github.com/lizhemin15/AAAI-2026-Latex-Unified |
| NeurIPS 2026 | Official (Jan 2026) | media.neurips.cc / github.com/EmAstro/LaTeX-templates |
| ICML 2026 | Official (Oct 2025) | media.icml.cc/Conferences/ICML2026 |
| CVPR 2026 | CVF (TheCVF) | github.com/cvpr-org/author-kit |
| ECCV 2026 | GitHub (paolo-favaro) | github.com/paolo-favaro/paper-template |
| IJCAI 2026 | Official (Dec 2025) | ijcai.org (FormattingGuidelines-IJCAI-ECAI-26.zip) |
| ICLR 2026 | GitHub (emeryberger) | github.com/emeryberger/iclr-tex |
| MICRO 2026 | Official (Feb 2026) | microarch.org/micro59 |
| VLDB/PVLDB | GitHub (cwida) | github.com/cwida/pvldbstyle |
| MICCAI 2026 | Official | conferences.miccai.org/2026 |
| NDSS 2026 | Official | ndss-symposium.org/ndss2026 |
| SoCG | computational-geometry.org | computational-geometry.org/documents/socg-lipics-v2021.cls |
| ACL/NAACL/EMNLP | ACL Org | github.com/acl-org/acl-style-files |
| ACM acmart | borisveytsman | github.com/borisveytsman/acmart |
| IEEEtran | CTAN/mirrors | mirrors.ctan.org/macros/latex/contrib/IEEEtran |
| Springer LNCS | prosysscience | github.com/prosysscience/llncs |
| LIPIcs | Dagstuhl | drops.dagstuhl.de/styles/lipics |
| SIAM | GitHub | github.com/tgkolda/siam-latex |
| USENIX | Official | usenix.org/conferences/author-resources |

## Usage Examples

### ACM Conferences (sigconf)
```latex
\documentclass[sigconf]{acmart}
```

### ACM SIGPLAN (PPoPP, PLDI, POPL, ICFP, ASPLOS)
```latex
\documentclass[sigplan,screen]{acmart}
```

### IEEE Conferences
```latex
\documentclass[conference]{IEEEtran}
```

### USENIX
```latex
\documentclass[11pt]{article}
\usepackage{usenix-2020-09}
```

### Springer/LNCS (CRYPTO, EUROCRYPT, ESORICS, CADE, etc.)
```latex
\documentclass{llncs}
```

### ACL/EMNLP/NAACL/COLING/CoNLL
```latex
\documentclass{article}
\usepackage{acl}
```

### AAAI 2026
```latex
\documentclass{article}
\usepackage{aaai2026}
```

### NeurIPS 2026
```latex
\usepackage{neurips_2026}
```

### ICML 2026
```latex
\usepackage{icml2026}
```

### CVPR 2026
```latex
\documentclass[10pt,twocolumn,letterpaper]{article}
\usepackage[review]{cvpr} % Use \usepackage{cvpr} for camera-ready
```

### ECCV 2026
```latex
\documentclass[runningheads]{llncs}
\usepackage[review,year=2026,ID=*****]{eccv} % Use \usepackage{eccv} for camera-ready
```

### IJCAI 2026
```latex
\documentclass{article}
\usepackage{ijcai26}
```

### ICLR 2026
```latex
\documentclass{article}
\usepackage{iclr2026_conference,times}
% \iclrfinalcopy % Enable only for camera-ready
```

For ICLR 2027, obtain the complete official bundle from the current ICLR author guidelines, including the year's `.sty` and `.bst`. This directory ships style files up to 2026 only. The local 2026 file remains valid for historical projects; renaming it does not adapt the template to a later year.

### MICRO 2026
```latex
\documentclass[sigplan,review,anonymous]{acmart}
```

### VLDB/PVLDB
```latex
\documentclass[sigconf,pagewide]{acmart}
```

### SoCG (uses line-counting)
```latex
\documentclass{socg-lipics-v2021}
```

### MICCAI 2026
```latex
\documentclass{llncs}
```

### NDSS 2026
```latex
\documentclass[conference]{IEEEtran}
% (use provided bare_conf_NDSS2026.tex template)
```

## Notes

- Always verify templates on official conference websites before submission
- Templates may be updated between conference cycles
- Check page limits, anonymity requirements, and supplementary material policies
- Most conferences use the same base templates (ACM, IEEE, Springer) - check publisher folders
- ACM conferences: use `\documentclass[sigconf]{acmart}` for most SIG conferences
- ACM SIGPLAN: use `\documentclass[sigplan,screen]{acmart}` for PLDI, POPL, ICFP, PPoPP, etc.
- CIDR has no LaTeX template (open-access online proceedings only)
- CASA uses Wiley journal format (not a conference template)
