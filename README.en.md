<div align="center">

# Research Skills

**11 standalone skills for research, with an optional ledger that connects questions, experiments and claims.**

[中文](README.md) · **English**

[Quick start](#quick-start) · [Choose a skill](#choose-a-skill) · [Project ledger](#project-ledger) · [Installation](#installation) · [Testing](#testing)

</div>

## Quick start

Install globally for Codex and GitHub Copilot using the [skills CLI](https://skills.sh/). Other agents that discover `SKILL.md` can use the same skill directories.

```bash
npx skills add dawn2766/research-skills -g -a codex github-copilot -y
```

In a fresh session, describe your task or name the skill explicitly.

> **Audit** — Use `$research-core` to trace the three numbers in the abstract to their tables. Check splits, units and discrepancies. Keep the manuscript unchanged.

> **Interpret** — Use `$research-experiments` to assess whether 80% to 84% reaches a preregistered target of 5 percentage points. The paired 95% interval is [1, 7] points.

> **Coordinate** — Use `$research-pipeline` to start a project on long-video consistency and take it through experimental design. Plan for two GPU-hours. Do not launch training yet.

In the second example the observed change is **4 percentage points**, a **5% relative increase**. The interval lies above zero and spans the 5-point threshold. A rule requiring a lower bound of at least 5 leaves the target inconclusive. The distinction matters in the analysis, chart, abstract and author response.

## Choose a skill

Choose by the deliverable. A search, translation, plot or review can stand alone. Use the ledger for a persistent project, cross-stage decisions or coordinated execution.

| Need | Skill | Output |
| --- | --- | --- |
| Resume a project | [research-pipeline](skills/research-pipeline/SKILL.md) | Stage, missing records, decisions and next step |
| Check a number or citation's support | [research-core](skills/research-core/SKILL.md) | Claim-level evidence, locators, conflicts and scope |
| Decide whether to pursue an idea | [research-ideation](skills/research-ideation/SKILL.md) | Testable question, rival explanation and early test |
| Establish prior art | [research-search](skills/research-search/SKILL.md) | Traceable sources, versions, search limits and gaps |
| Manage references | [research-literature](skills/research-literature/SKILL.md) | BibTeX, citation inventory, missing and duplicate entries |
| Design, reproduce or interpret experiments | [research-experiments](skills/research-experiments/SKILL.md) | Controls, protocol, code, measurements and uncertainty |
| Write from existing material | [research-writing](skills/research-writing/SKILL.md) | Sections, drafts, translations or length-constrained edits |
| Present data and methods | [paper-figures](skills/paper-figures/SKILL.md) | Plots, tables, diagrams and reproducible source |
| Critique a manuscript | [research-review](skills/research-review/SKILL.md) | Prioritized findings, locations and practical remedies |
| Answer reviewers | [research-rebuttal](skills/research-rebuttal/SKILL.md) | Responses, revision status and open concerns |
| Check a submission package | [venue-compliance](skills/venue-compliance/SKILL.md) | Official rules, file checks, violations and unknowns |

Combine discovery and bibliography management to find papers and produce BibTeX. To judge whether a source supports a particular assertion, inspect the relevant passage. A resolving DOI only identifies a record.

## Project ledger

Run these examples from the repository root. With a global installation, use the absolute path of `~/.agents/skills/research-pipeline/scripts/research_state.py` and keep the project in your workspace.

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init my-paper --question "Does the new encoding improve subject consistency by at least 5 percentage points?" --scope "Videos longer than 10 seconds, fixed generation protocol" --falsifier "The upper bound of the paired 95% interval is below 5 percentage points"
python -X utf8 skills/research-pipeline/scripts/research_state.py next my-paper
python -X utf8 skills/research-pipeline/scripts/research_state.py advance my-paper --to question
```

```text
intake → question → prior_art → gap → hypothesis → design → pilot
                                                               ↓
submit ← red_team ← write ← claim ← analysis ← run ─────────────┘
```

**Advance and re-enter.** `advance` checks the stage being left. A latest pilot verdict of `revise` or `kill` blocks normal advancement. Use `back --to ... --reason ...` to revisit earlier work. Affected records remain inspectable and require reassessment. Use `--force --note "reason"` for a genuinely inapplicable stage. The ledger records skipped stages, and `check` flags an unexplained override.

**Link predictions and claims.** Use `prereg add` to register the prediction and decision rule before the full run. Record all full runs, then use `prereg compare`. Use `--prereg P1` on `claim add` or `claim set` for each necessary prediction. A linked claim can reach `supported` only with an evidence locator and a current `matched=yes` for each link. Distinguish contradiction, uncertainty and scope limits. Unlinked claims still need manual comparison.

**Resume and manage scope.** Read the generated `STATE.md`, then run `next`, `check` and `gate`. The source of truth is `research.json`. Use `show --json` when the digest is stale. Keep a single writer. The CLI caps open branches at three. The agent applies budget and stopping rules under the [autonomy contract](skills/research-pipeline/references/autonomy.md).

**Verification limits.** The CLI checks records and their relationships. The ledger is an editable local file. Independently check sources, scientific inference, actual observation timing and applicable submission rules. A passing gate neither runs experiments nor submits a paper.

[Commands and legacy projects](skills/research-pipeline/references/state.md) · [Runnable synthetic walkthrough](docs/WALKTHROUGH.md) · [Design](docs/DESIGN.md)

## Installation

To install just one skill, select it by name.

```bash
npx skills add dawn2766/research-skills -g -a codex -s research-search -y
```

From a local clone, the Python installer copies into `~/.agents/skills` by default. Existing installations are skipped. Save local customizations before using `--force` to replace matching installations.

```bash
python scripts/install.py --list
python scripts/install.py --check
python scripts/install.py
python scripts/install.py --dest /path/to/skills
python scripts/install.py --link
python scripts/install.py --uninstall
```

| Component | Dependencies |
| --- | --- |
| Ledger, installer, offline citation checks, prose checker and template resolver | Python 3.9+ standard library |
| `extract_metadata.py`, `doi_to_bibtex.py`, `validate_citations.py --check-dois` | `requests` and network access for external lookups |
| `plot_figure.py` | `matplotlib` and `pandas`, plus an appropriate local font for Chinese labels |
| Building and inspecting PDFs | Applicable LaTeX toolchain, `pdfinfo` and `pdftotext` as needed |

### Venue templates

The [template cache](skills/venue-compliance/assets/templates/README.md) contains 139 venue or publisher directories from official, publisher and community sources. Its 781 pointers reference shared files. Resolve the selected directory into a new or empty location outside the cache, then compare it with the official kit for the target year, track and stage.

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR work/cvpr-kit
```

The resolver checks mappings and checksums. **The cached ICCV example identifies itself as CVPR 2026.** Verify the contents even when a folder name looks right. Do not copy unresolved pointers into a manuscript.

## Testing

```bash
python scripts/install.py --check
python scripts/test_all.py
python scripts/test_all.py -v
python scripts/test_all.py pipeline
```

The installer checks skill names, description length and the manifest. Adjust the default 500-character catalog cap with `--desc-cap`. Tests cover cross-directory use after installation, re-entry, bibliography tools, plots, templates and walkthrough replay in temporary workspaces. Install the optional Python packages above for full coverage. Related tests skip when dependencies are absent.

[Behavioral evaluation](docs/EVALUATION.md) provides tasks and outcome criteria to repeat with new versions or models.

## License

[MIT](LICENSE) for this project. Third-party template rights remain with their respective holders. Check upstream licenses before use or redistribution.
