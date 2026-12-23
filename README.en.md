<div align="center">

# Research Skills

**Trace research decisions and manuscript claims back to the evidence, from idea to submission.**

[简体中文](README.md) · **English**

[Skill guide](#skill-guide) · [Quick start](#quick-start) · [Research pipeline](#research-pipeline) · [Project ledger](#project-ledger) · [Validation](#validation)

</div>

Research Skills provides **10 specialist skills** and **one project coordinator** for agents that support [Agent Skills](https://agentskills.io/specification). Each skill works in English and Chinese and can be installed independently.

When an abstract claims that a method “consistently outperforms the baseline,” a reviewer needs to know how the baseline was chosen, whether the comparison was fair and how the results varied across runs. Check any of these separately, or use `research-pipeline` to link the claim to the source paper, prespecified criteria and run logs for review and revision.

## Skill guide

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

**Combining skills in a citation audit.** `research-search` identifies the paper and version. `research-literature` builds a [map of citations to bibliography entries](skills/research-literature/scripts/audit_citation_support.py). Then `research-core` checks the cited passages to determine how much of each claim they support.

## Quick start

With Node.js installed, use the [Skills CLI](https://skills.sh/) to install all 11 skills globally.

```bash
npx skills add dawn2766/research-skills --global --skill "*"
```

Reload skills in your agent. Describe the task or name a skill. You can try this review offline without creating a project.

> Use `research-review` to assess the abstract’s claim that “the new method consistently outperforms the baseline.” On the same test set, Table 1 reports the best accuracy over 10 runs for the new method (88%) and the mean over 10 runs for the baseline (85%). Identify the main concern and the minimum analysis needed to address it. Leave the draft unchanged.

**Example review comment.** Table 1 compares a maximum with a mean, so the 3-point gap cannot establish a consistent advantage. Please report the mean and standard deviation over 10 runs for each method. If runs are paired, also report the paired differences and their uncertainty.

<details>
<summary><strong>Individual skills, project installs and updates</strong></summary>

To install only the experiment design and analysis skill, use the command below. Replace `--global` with `--project` to limit installation to the current project.

```bash
npx skills add dawn2766/research-skills --global --skill research-experiments
```

List the skills in this repository or update only the global skills installed from it.

```bash
npx skills add dawn2766/research-skills --list
npx skills update --global --source dawn2766/research-skills
```

</details>

<details>
<summary><strong>Local installation and directory structure</strong></summary>

Each `SKILL.md` defines the scope, evidence requirements and expected outputs of a skill. For a manual installation, copy the complete subdirectory from [skills/](skills/) with its scripts, references and assets.

Alternatively, run the installer from the repository root. Use `--list` to confirm the default destination, then replace the example path with a directory your agent scans.

```bash
python scripts/install.py --list
python scripts/install.py --dest "./my-skills"
```

An explicit `--dest` takes precedence. The installer defaults to `~/.agents/skills` and uses the `skills/` directory under `AGENTS_HOME` when set. It skips existing skills. Back up local edits before replacing them with `--force`. Use `--link` to create symbolic links for development or `--uninstall` to remove the collection from the selected directory.

</details>

<details>
<summary><strong>Runtime requirements and submission templates</strong></summary>

Analyzing supplied text requires no Python. Running scripts, retrieving sources online and writing files require the corresponding tools and permissions.

| Task | Requirements |
| --- | --- |
| Local installation, ledger, offline citation checks, [prose checks](skills/research-writing/scripts/check_prose.py) and template resolution | Python 3.9+ standard library |
| Online metadata queries, DOI conversion to BibTeX and DOI resolution checks | `requests` and network access |
| Plotting with [plot_figure.py](skills/paper-figures/scripts/plot_figure.py) | `matplotlib`, `pandas` and a font that supports the labels |
| Compiling manuscripts and inspecting PDFs | The appropriate LaTeX toolchain, plus `pdfinfo` and `pdftotext` as needed |

The [template cache](skills/venue-compliance/assets/templates/README.md) contains historical kits and pointer files. Resolve the selected template into a new or empty directory outside the cache. Compare the resulting files with the official kit for the target year, track and submission stage. The sample in the ICCV directory, for instance, is labeled CVPR 2026.

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR research-work/cvpr-kit
```

</details>

## Research pipeline

To start a project with `research-pipeline`, give the agent a working directory, a research question, the available materials and a stopping point for this session. The agent coordinates specialist skills across [13 stages from intake to submission checks](skills/research-pipeline/SKILL.md#decide-what-to-do-next), using the [evidence requirements for each stage](skills/research-pipeline/references/quality-bar.md) to decide when to proceed, pause or revisit an earlier decision.

### A simulated study with a failed prediction

Does changing the positional encoding improve subject consistency by **at least 5 percentage points** in videos longer than 10 seconds?

1. **Choose the baseline.** `research-search` finds no comparison under a matching protocol in the two papers examined. The team adopts the closest method as the baseline. A search of two papers cannot establish priority.
2. **Set the decision rule.** `research-experiments` designs a paired comparison using 50 held-out prompts. Before the experiment, the team agrees to reject the prediction if the upper bound of the 95% confidence interval for the paired difference falls below 5 percentage points.
3. **Assess the claim.** `research-core` checks the analysis against that rule. The upper bound of 4.9 points rules out the predicted gain. The interval also includes zero, leaving the direction of the effect uncertain.
4. **Revise and review.** `research-review` flags the attempt to explain the intervention result through a correlation between attention entropy and video length. The team reassesses the claims and uses `research-writing` to remove the causal interpretation and report the two findings separately. The revised draft goes through review again before submission checks.

**Revised results passage**

> For videos longer than 10 seconds, subject consistency was 82.0% with the original positional encoding and 84.1% with the modified encoding. The paired difference was +2.1 percentage points (95% CI [−0.8, 4.9]). The interval rules out a gain of 5 points or more but leaves the direction of the effect uncertain. Under the original encoding, mean attention entropy was positively correlated with video length across duration groups (Spearman ρ = 0.91).

[Replay the full example](docs/WALKTHROUGH.md) · [Design and decision rules](docs/DESIGN.md) · [Budgets and stopping rules](skills/research-pipeline/references/autonomy.md)

## Project ledger

For work that spans sessions, `research-pipeline` links decision rules, observations, evidence locations and manuscript versions in a local `research.json` file. Single tasks and one-off combinations of skills require no ledger.

- **Detect conflicting records.** In the example, the team links the claim to its prediction with `--prereg` and records a mismatch. The ledger then rejects an attempt to mark the claim as `supported`. Both the link and the comparison must be entered explicitly.
- **Track revisions.** Use `back` to record the reason for returning to an earlier stage. Returning to design requires a new protocol and fresh runs. Returning to writing preserves the measurements and requires registering and reviewing a revised draft. Earlier records remain available.
- **Resume work.** Keep the project directory and source materials. Run `next` for guidance and `check` to find inconsistencies across records. `STATE.md` is an optional summary. If only the summary remains, locate `research.json` or a backup. **Never use `init --force` for recovery.** It overwrites the records.

<details>
<summary><strong>CLI example · Create a project and check the research question</strong></summary>

From the repository root, use Python 3.9+ to create an example project in `research-work/demo/`. If you installed the skill separately, substitute the path to your installed `research_state.py`.

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init research-work/demo --question "Does changing the positional encoding improve subject consistency by at least 5 percentage points in videos longer than 10 seconds?"
python -X utf8 skills/research-pipeline/scripts/research_state.py advance research-work/demo --to question
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

The first check returns `stage question | gate fail`. The question is on record. Specify the scope and an observation that would refute the hypothesis.

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py set-question research-work/demo --scope "Fixed generation and evaluation protocols, paired by held-out prompt" --falsifier "The upper limit of the 95% confidence interval for the paired difference in subject consistency is below 5 percentage points"
python -X utf8 skills/research-pipeline/scripts/research_state.py next research-work/demo
```

The next check returns `stage question | gate pass`. The next stage is the literature search (`prior_art`). Use `next` for guidance and `advance` to check the current stage and move forward.

</details>

The [ledger script](skills/research-pipeline/scripts/research_state.py) checks records and the relationships between them. The agent uses available tools to find papers, run experiments or edit drafts within the scope you authorize. Researchers still need to verify the sources, study design and timing of preregistration. Passing the checks never submits a paper.

[Ledger commands and recovery](skills/research-pipeline/references/state.md)

## Validation

From the repository root, validate skill metadata and test installation, the bundled scripts and the walkthrough. Tests that require missing optional dependencies are skipped.

```bash
python scripts/install.py --check
python scripts/test_all.py
```

To evaluate an agent, use [28 bilingual prompt pairs](docs/ROUTING.md) to assess skill selection and [11 research scenarios with acceptance criteria](docs/EVALUATION.md) to assess scientific reasoning, evidence use and adherence to scope.

## License

This project uses the [MIT license](LICENSE). Third-party templates retain their own license terms.
