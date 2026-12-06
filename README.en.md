<div align="center">

# Research Skills

**A research loop for AI agents: turning "paper writing" from a document pipeline into a falsifiable research workflow.**

Research has stages, stages have gates, and gates check records—not prose.

[中文](README.md) · **English**

[Quick Start](#quick-start) · [Design](#design) · [Skills](#skills) · [Commands](#pipeline-commands) · [Installation](#installation) · [Development](#development)

Python 3.9+ · Zero runtime dependencies for core · DeepSeek Harness / Claude Code / any agent supporting `SKILL.md`

</div>

---

## What This Is

A set of pure-Markdown agent skills paired with a **project state machine** written using only the Python standard library.

It addresses the most common failure mode in AI-assisted research: agents are great at writing, so hypotheses get written up as conclusions, a single run gets reported as verified, and nobody remembers which claim actually has evidence. These skills don't make an agent write more—they make it **refuse to move forward** when evidence is missing.

```
intake → question → prior_art → gap → hypothesis → design → pilot → run
                                    ↑                              ↓
                                  (backtrack on failure)        analysis
                                                                   ↓
                              submit ← red_team ← write ← claim
```

Thirteen stages, each owning **exactly one deliverable**, which must be recorded in `research.json` before moving on. This is not a gentleman's agreement in a prompt—`advance` will actually fail.

## Quick Start

```bash
git clone https://github.com/dawn2766/research-skills.git
cd research-skills
python scripts/install.py            # Install to ~/.agents/skills
```

In your agent, say:

> Help me run a research project on "temporal consistency in long video generation"

Or jump straight into the pipeline:

```
/research-pipeline
```

Initialize the ledger first, then advance stage by stage:

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py init my-paper \
  --question "Why does temporal consistency collapse in >10s segments of long video generation" \
  --falsifier "No significant difference between >10s and <=5s segments under a matched protocol" \
  --scope "Long video generation 2024-2026"

python -X utf8 skills/research-pipeline/scripts/research_state.py next my-paper
```

`next` always tells you what to do right now, which record is missing, and which command to run.

## Design

Four principles, all enforced by code or tests rather than prose.

**1. Gates check records, not confidence.** Each stage has a gate that checks whether the stage's deliverable is present in the ledger. Passing a gate only means "the record exists," never "the science is right"—this caveat appears in every `gate`, `check`, and `STATE.md` output so passing a gate is never misreported as reliable work.

**2. Preregistration is load-bearing.** Before running full-scale experiments, the decision rule must be written to disk:

```bash
python -X utf8 skills/research-pipeline/scripts/research_state.py prereg add my-paper \
  --prediction "Extrapolatable encoding improves >10s segments by >=5%" \
  --decision-rule "supported iff paired bootstrap 95% CI excludes 0"
```

Omitting `--prediction` or `--decision-rule` is rejected outright: a preregistration that no outcome can refute is not an experiment.

Compare after the run. `matched no` is not a project failure—it is the most valuable record you can produce, provided nobody changed the rule after seeing the numbers.

**3. Claims require evidence.** `claim set --status supported` without evidence is rejected outright (exit 2); the same goes for `retired`—a withdrawn claim must still record what was withdrawn. If a claim written into the manuscript is still `proposed`, `check` reports it as blocking.

**4. Backtracking requires a reason.** `back --reason` is required, and known backtrack edges (e.g., "confounder found in analysis → back to design") are automatically recognized and tagged. The project's `history` serves as a tamper-evident audit trail.

Skipping stages requires a reason too: `advance` refuses to skip any stage, while `--force` records it as an unverified transition and lists every skipped stage.

### Autonomy Is Budgeted, Not Unbounded

`skills/research-pipeline/references/autonomy.md` defines three levels: **Assist** (default: execute the step the user asked for), **Drive** (advance continuously within one stage, logging every step), and **Sweep** (run through a branch with kill criteria and a budget).

Five hard-coded stop rules, the most critical being:

> **Stop after two consecutive iterations that produce no new ledger record.** Work without a record is not progress—it is drift.

At most three exploratory branches may be `open` at once; a fourth is rejected—without a branch cap, a budget isn't a budget.

## Skills

| Skill | Role | Stages |
| --- | --- | --- |
| **`research-pipeline`** | Ledger, stage gates, autonomy contract, orchestration | All (entry point) |
| **`research-core`** | 4-tier evidence model, scope authorization, routing table, CCF venue map | Global contract, claim |
| `research-ideation` | Judge whether an idea is worth pursuing and sharpen it into a testable claim | question, hypothesis |
| `research-search` | OpenAlex/arXiv/Crossref/S2 retrieval and verification with provenance | prior_art, gap |
| `research-experiments` | Design comparisons, preregister, run, interpret; protect comparability | design, pilot, run, analysis |
| `research-literature` | DOI→BibTeX, deduplication, citation validation, claim–citation audit | write |
| `research-writing` | Draft manuscript prose from staged evidence without inventing claims | write |
| `research-review` | Severity-ranked review: will this manuscript survive peer review? | red_team |
| `research-rebuttal` | Reviewer ledger, response letters, revision plans | red_team, write |
| `venue-compliance` | Audit submission packages against current official venue rules (139 templates bundled) | submit |
| `paper-figures` | Publication-grade plots, tables, and method diagrams | write |

Each skill works standalone: if you only want to search literature, just load `research-search`—no pipeline required. **You only need `research-pipeline` when coordinating across stages or letting an agent advance autonomously.**

### Venue Templates

`venue-compliance` bundles 139 conference templates. Most venues share the same publisher files (`acmart.cls`, `IEEEtran.cls`, `llncs.cls`, etc.), so those bytes are stored once under `assets/templates/_shared/`, while each venue directory holds 3-line pointer files starting with `# Identical to _shared/<hash>.<ext>`. Dereference them before use:

```bash
python skills/venue-compliance/assets/templates/resolve_pointers.py CVPR my_paper
```

It restores all 781 pointers to real bytes using `_shared/MANIFEST.json` as the source of truth, covering arbitrary extensions and nested subdirectories rather than globbing a few suffixes. Copying pointer files directly gives you a comment block instead of a LaTeX class and produces a cryptic compile error.

## Pipeline Commands

All commands run via `python -X utf8 skills/research-pipeline/scripts/research_state.py`, using only the standard library.

```bash
init        Create a project ledger
next        Show what to do next (with copyable commands)
gate        Check the current stage gate and list what is missing
advance     Advance to the next stage (fails if gate fails or stages are skipped)
back        Backtrack to an earlier stage (reason required)
check       Check ledger invariants (claims without evidence, branches without kill criteria, etc.)
show        Human-readable progress summary and recent transitions

claim add / set / list      Claims and evidence
prereg add / compare        Preregistered predictions and comparisons
branch add / set            Exploratory branches (at most 3 open)
run --phase pilot|full      Experiment records (command + seed for reproducibility)
decision / artifact         Record trade-offs and produced files
review / venue / checklist  Review rounds and submission checks
```

`STATE.md` is regenerated on every write and is the **only** resume entry point—read it after context compaction instead of relying on memory.

Full reference: [`skills/research-pipeline/references/state.md`](skills/research-pipeline/references/state.md)
Full walkthrough: [`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md)

## Installation

### Install via `skills` CLI

```bash
npx skills add dawn2766/research-skills -g -y
```

### Script Install (From Local Clone)

```bash
python scripts/install.py                       # Copy to ~/.agents/skills
python scripts/install.py --link                # Symlink so edits take effect immediately (for development)
python scripts/install.py --dest /path/to/skills  # Install to a custom skill root
python scripts/install.py --list                # List only without installing
python scripts/install.py --uninstall           # Uninstall
```

`--check` verifies that every skill can be loaded: frontmatter is present, `name` matches the directory name, and `description` fits within the catalog display limit. Catch issues before installing instead of discovering later that a skill is never selected.

Some harnesses truncate overly long descriptions, cutting off trigger keywords so the skill stops being routed. Limits vary by harness; pass `--desc-cap` to specify one (default `500`; `0` disables the check):

```bash
python scripts/install.py --check --desc-cap 1024
```

### Manual Install

Skills are plain directories—just copy them into the skill root scanned by your agent:

```bash
cp -r skills/research-* skills/venue-compliance skills/paper-figures ~/.agents/skills/
```

Skill roots vary by harness; common ones are project-level `<project>/.agents/skills` and user-level `~/.agents/skills`. DeepSeek Harness also scans `.dsh/skills` and `~/.dsh/skills` in priority order: project `.dsh/skills` → project `.agents/skills` → user `~/.dsh/skills` → user `~/.agents/skills`.

### Dependencies

| Component | Requirement |
| --- | --- |
| Ledger, installer, tests | **Python 3.9+, standard library only** |
| `research-search` | `requests` (only `extract_metadata.py`, imported at module level so required on every call) |
| `research-literature` | `requests` (only `doi_to_bibtex.py`, `validate_citations.py`) |
| `venue-compliance` | LaTeX toolchain (`xelatex`/`latexmk`), `pdfinfo`/`pdftotext`—only when actually compiling PDFs |
| `paper-figures` | `matplotlib` + `pandas` (only `plot_figure.py`) |

## Development

```bash
python scripts/test_all.py           # Run all tests
python scripts/test_all.py -v
python scripts/test_all.py pipeline  # Run only tests matching the path filter
```

Tests cover the state machine, literature tools, prose checker, and the full research arc in `docs/WALKTHROUGH.md`—including an intentionally designed **failure scenario**: preregistered prediction misses → draft still claims `supported` → reviewer catches a blocking issue → backtrack and re-adjudicate as `contradicted` → finalize with a negative result. This is the exact place real research is most easily glossed over, and now it is blocked in code.

Every command in `docs/WALKTHROUGH.md` is replayed by tests and checked for its exit code, so documentation and tooling cannot drift apart.

```
skills/<name>/SKILL.md        Skill definition (frontmatter + instructions)
skills/<name>/references/     Detailed docs loaded on demand
skills/<name>/scripts/        Executable scripts (standard library first)
skills/<name>/assets/         Data bundled with skills (venue templates, sample cards)
skills/venue-compliance/
  assets/templates/_shared/   Deduplicated shared bytes + MANIFEST.json
  assets/templates/resolve_pointers.py  Restores pointer files to real files
scripts/install.py            Installer
scripts/test_all.py           Test runner
manifest.json                 Skill manifest and stage mapping
```

After changing skills, run `install.py --check` and `test_all.py`. `test_all.py` auto-discovers `test_*.py` under each skill's `scripts/` directory, so adding new regression tests requires no changes to it.

## License

MIT; see [LICENSE](LICENSE).

Conference templates under `skills/venue-compliance/assets/templates/` come from their respective official venues, remain copyrighted by their publishers, and are subject to their original licenses (see each directory's `LICENSE`/`README`). This repository only caches them for distribution and does not alter their licensing.
