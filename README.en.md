<div align="center">

# Research Skills

**Trace the main claims in a paper back to sources, data and experiment records.**

[简体中文](README.md) · **English**

[Quick start](#quick-start) · [Try it](#try-it) · [Skill guide](#skill-guide) · [Project ledger](#project-ledger) · [Installation](#installation) · [Validation](#validation)

</div>

Research Skills includes **11 independent skills** for developing ideas, finding literature, running experiments, writing, peer review and submission checks. Each uses the [Agent Skills](https://agentskills.io/specification) `SKILL.md` format without requiring a particular harness or model. An optional local ledger lets another agent pick up where you left off.

## Quick start

Install all 11 skills globally with the [Skills CLI](https://skills.sh/). Your CLI settings or selections during installation determine which agents receive them.

```bash
npx skills add dawn2766/research-skills --global --skill "*"
```

If you only need to interpret results, install `research-experiments` on its own.

```bash
npx skills add dawn2766/research-skills --global --skill research-experiments
```

Reload skills and describe the task, or select a skill using your agent’s controls. [Other installation methods](#installation)

## Try it

### Accuracy rose from 80% to 84%. Did we meet the target?

Try this synthetic example without files or network access. If your agent has no skill loader, include the [experiment instructions](skills/research-experiments/SKILL.md) with the request.

> On the same test set, accuracy was 80% for the baseline and 84% for the new method. The paired 95% confidence interval for the difference was [1, 7] percentage points. Our preregistration required the lower bound to be at least 5 percentage points. The abstract says, “Accuracy improved by 5%, meeting our target.” Is this defensible? Give me one replacement sentence.

![The absolute gain is 4 percentage points and the relative gain is 5%. The paired 95% confidence interval of 1 to 7 points crosses the 5-point target.](docs/accuracy.svg)

**The 5% relative gain is correct. The claim that the method met the target is unsupported.** The absolute change is 4 percentage points (pp). Dividing 4 by 80 gives the 5% relative gain. The interval extends below and above 5 points, so the data remain compatible with gains on either side of the target.

> **Revised abstract** — Accuracy on this test set rose from 80% to 84% (paired difference of 4 percentage points, 95% CI 1 to 7), leaving it uncertain whether the gain reached the prespecified 5 percentage points.

### Try your own materials

| What you have | What to ask |
| --- | --- |
| Manuscript and cited papers | Audit the causal claim in the second paragraph of the introduction. Give the version, page and relevant passage for each citation. Distinguish evidence of association from inaccessible sources. Leave the files unchanged. |
| Run logs and a results table | Check Table 2 against the logs. Did we compare a best run with a mean? Identify comparable rows, conflicting values and missing records. |
| Reviews and two manuscript versions | Answer R2 point by point in 150 words. Cite the new page for each verified change. List proposed experiments separately. |
| An existing project | Check the project in read-only mode. The last pilot called for a preprocessing change. Can we start the full run? Give the evidence and next step. Do not start training. |

## Skill guide

Choose by the result you need. Ask in English or Chinese. If your agent lists only names, you can name the skill in the request.

- **Citations** — Identify a paper version with `research-search`, check keys and DOIs in a bibliography with `research-literature`, or evaluate support for a sentence with `research-core`.
- **Ablations** — Check the controls with `research-experiments`, make a table or fix a caption with `paper-figures`, or draft the results paragraph with `research-writing`.
- **Reviewer comments** — Check whether a revision resolves an issue with `research-review`, draft the author response with `research-rebuttal`, or verify the response rules with `venue-compliance`.

| Task | Skill | Typical output |
| --- | --- | --- |
| Assess an idea | [research-ideation](skills/research-ideation/SKILL.md) | Testable question, rival explanations and a low-cost test |
| Find prior work | [research-search](skills/research-search/SKILL.md) | Search trail, versions, closest work and coverage limits |
| Manage references | [research-literature](skills/research-literature/SKILL.md) | BibTeX deduplication, key and DOI checks, and a sentence-to-entry index |
| Design or analyze experiments | [research-experiments](skills/research-experiments/SKILL.md) | Ablations, reproduction code, training diagnostics, decision rules and interpretation with uncertainty |
| Audit evidence | [research-core](skills/research-core/SKILL.md) | Claim support, conflicting measurements and source locations, plus CCF tier verification |
| Make figures and tables | [paper-figures](skills/paper-figures/SKILL.md) | Plots, diagrams, tables, captions and reproducible source files |
| Write and revise | [research-writing](skills/research-writing/SKILL.md) | Manuscripts including drafts with results pending, translations and edits to a word limit |
| Review a manuscript | [research-review](skills/research-review/SKILL.md) | Prioritized findings, locations, remedies and checks on revisions |
| Answer reviewers | [research-rebuttal](skills/research-rebuttal/SKILL.md) | Point-by-point replies, revision letters and resubmission plans with verified changes and open issues |
| Check a submission | [venue-compliance](skills/venue-compliance/SKILL.md) | Rules for the target cycle, file checks, violations and unresolved items |
| Coordinate a project | [research-pipeline](skills/research-pipeline/SKILL.md) | Persistent ledger, decisions, missing evidence and the next step |

## Project ledger

A single search, plot or translation needs no ledger. For longer projects, `research-pipeline` records decisions so a new session can recover the original target, the measurements and the version of the draft that was reviewed.

If your agent can run Python and write to your workspace, start a project in plain language.

> Create a project in this workspace to test whether sampling frames more frequently improves subject consistency in long videos. I have 30 videos and two GPU-hours. Define the scope and an observation that would refute the hypothesis. Stop after recording both in the project ledger. Do not run experiments.

### Run a stage check

From a repository checkout, use Python 3.9+ to create a sample project in `research-work/demo/`. With an installed copy, run from your own workspace and substitute the actual path to `research-pipeline/scripts/research_state.py`.

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init research-work/demo --question "Does the new method improve test accuracy by at least 5 percentage points?"
python -X utf8 skills/research-pipeline/scripts/research_state.py advance research-work/demo --to question
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

Expect `stage question | gate fail`. The question is on record, but the scope and an observation that would refute the hypothesis are missing. Supply both and check again.

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py set-question research-work/demo --scope "Same held-out test set, paired by sample" --falsifier "The upper bound of the paired 95% confidence interval is below 5 percentage points"
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

Now expect `stage question | gate pass`. The next task is to check prior work (`prior_art`). The `next` command suggests an action. Use `advance` to check the current stage and move forward.

### Resume in another session

Bring the project directory and its evidence files. **Resuming requires `research.json`.** If only the `STATE.md` summary remains, locate the original ledger or a backup first. Never resume with `init --force`. It overwrites the records.

Run `next`, `check` and `gate` to verify the current stage. If the summary is missing or stale, use `show` for a fresh view or `show --json` for all records. Keep a single writer.

- **Pilot issues.** If the latest pilot verdict is `revise` or `kill`, normal advancement stops.
- **Claim support.** Register decision rules before the full run and link claims to predictions with `--prereg`. A `supported` claim needs an evidence locator and a match for each linked prediction. Check unlinked predictions manually.
- **Revisions.** Use `back` to record why you are revisiting a stage. Returning to design requires fresh downstream work. Returning to writing requires a new draft record and review. Prior records remain available.

The ledger is an editable local file. Stage checks cover the records and their relationships. Verify scientific validity, evidence and registration timing independently. Passing a gate never launches a run or submits a paper.

[All 13 stages](skills/research-pipeline/SKILL.md#decide-what-to-do-next) · [Walkthrough with a failed prediction](docs/WALKTHROUGH.md) · [Commands and older projects](skills/research-pipeline/references/state.md) · [Budgets and stopping rules](skills/research-pipeline/references/autonomy.md)

## Installation

Your agent controls discovery and invocation. Analyzing supplied text requires no Python. Live searches, scripts and file writes each need the relevant tools and permissions.

| Environment | Setup |
| --- | --- |
| Skills CLI | Follow the [quick start](#quick-start). Replace `--global` with `--project` for the current project only. |
| Local skill discovery | Copy the entire subdirectory you need from [skills/](skills/). Keep `<skill-root>/<name>/SKILL.md` alongside any bundled scripts, references and assets. |
| Text only | Supply the relevant `SKILL.md` instructions and references. You can run scripts separately and provide their output to the model. |

Use the CLI to list available skills or update only global skills installed from this repository.

```bash
npx skills add dawn2766/research-skills --list
npx skills update --global --source dawn2766/research-skills
```

<details>
<summary><strong>Install from a local checkout into a custom directory</strong></summary>

Run from the repository root. Replace the example path with a directory your agent scans.

```bash
python scripts/install.py --list
python scripts/install.py --check
python scripts/install.py --dest "./my-skills"
```

An explicit `--dest` takes precedence. Otherwise, the installer checks `AGENTS_HOME` for a `skills/` location, honors legacy settings and defaults to `~/.agents/skills`. Confirm the target with `--list`. Existing installations are skipped by default. Back up local changes before replacing them with `--force`. Use `--link` for development or `--uninstall` to remove this collection from the selected directory.

</details>

<details>
<summary><strong>Optional dependencies and venue templates</strong></summary>

| Task | Requirements |
| --- | --- |
| Installation and updates with the Skills CLI | Node.js and `npx` |
| Local installer, ledger, offline citation checks, prose checker and template resolver | Python 3.9+ standard library |
| `extract_metadata.py`, `doi_to_bibtex.py`, `validate_citations.py --check-dois` | `requests` and network access for external lookups |
| `plot_figure.py` | `matplotlib` and `pandas`, plus a suitable font for Chinese labels |
| Building and inspecting PDFs | The applicable LaTeX toolchain, `pdfinfo` and `pdftotext` as needed |

The [template cache](skills/venue-compliance/assets/templates/README.md) includes 139 venue or publisher directories. Some files are pointers. Resolve them into a new or empty directory outside the cache.

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR research-work/cvpr-kit
```

The resolver checks mappings and file contents. **The cached ICCV example identifies itself as CVPR 2026.** Verify the official kit and rules for your year, track and submission stage.

</details>

## Validation

Run from the repository root. Tests cover custom install paths, execution from other directories, stage re-entry, citations, plots, templates and the complete walkthrough. Tests requiring missing optional Python packages are skipped.

```bash
python scripts/install.py --check
python scripts/test_all.py
```

[Design notes](docs/DESIGN.md) explain how evidence provenance, prediction outcomes and scientific conclusions differ. Use [28 pairs of Chinese and English requests](docs/ROUTING.md) to test skill selection and [11 research scenarios](docs/EVALUATION.md) to evaluate judgment, evidence and scope.

## License

[MIT](LICENSE) for this project. Third-party template rights remain with their respective holders. Check upstream licenses before use or redistribution.
