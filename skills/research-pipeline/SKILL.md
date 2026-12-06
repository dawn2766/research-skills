---
name: research-pipeline
description: "Drive a research project as a falsifiable loop rather than a document pipeline: question, cheapest killing test, pre-registered decision rule, claim ledger, adversarial review, submission. Use for the whole arc from idea to paper, what to do next, project state, whether to abandon a direction, interpreting results, or running the loop autonomously. Owns project state and stage gates; specialist skills own the work inside a stage."
metadata:
  family: research
  requires: research-core
  kind: orchestrator
---

# Research Pipeline

Load `research-core` first: it owns the evidence contract. This skill owns **where the project is, what may happen next, and what counts as done**. It does no scientific work itself — it decides which specialist skill works and refuses to move on while a stage's deliverable is missing.

Two rules run through everything here:

1. **A research project is a loop, not a funnel.** The order is not fixed; what is fixed is that every step can fail, and every failure changes a record.
2. **Autonomy is a budget, not the absence of control.** Unattended work is authorized only with a stopping rule and a recorded reason. Without both, exploration is drift.

## 1. Start Or Resume

Every project lives in one directory with one ledger:

```
<project>/research.json   # the only state; written only by scripts/research_state.py
<project>/STATE.md        # generated digest, read this to resume
```

- **Resuming** — read `STATE.md`, then `python -X utf8 scripts/research_state.py next <project>`. Never reconstruct the stage from conversation memory; conversations are compacted, the ledger is not.
- **Starting** — `init`, then one command per deliverable. When a gate blocks, the script prints the command template that clears it; substitute the project path and the placeholders.

`scripts/` is relative to this skill's base directory — `cd` there first, or prefix the path.

Full command reference: `references/state.md`. For the main loop only, this subset is enough:

```bash
python -X utf8 scripts/research_state.py init   <project> --question ... --falsifier ... --scope ...
python -X utf8 scripts/research_state.py next   <project>
python -X utf8 scripts/research_state.py advance <project> --to <stage>
```

## 2. The Loop

Thirteen stages. The arrows are the normal path; the loop is in the back-edges.

```
intake → question → prior_art → gap → hypothesis → design → pilot → run
                                                          ↑       ↓
                                        (kill or revise)  └──── analysis
                                                                  ↓
                                          submit ← red_team ← write ← claim
```

| Stage | Deliverable the gate demands | Specialist skill |
| --- | --- | --- |
| intake | a question | — |
| question | falsifier + scope | `research-ideation` |
| prior_art | ≥2 located works, one named competitor | `research-search` |
| gap | gap statement, verified or explicitly assumed | `research-search` |
| hypothesis | mechanism, prediction, falsifier | `research-ideation` |
| design | pre-registered decision rule, baseline, protocol | `research-experiments` |
| pilot | one adjudicated pilot (keep / revise / kill) | `research-experiments` |
| run | a full run reproducible from the ledger | `research-experiments` |
| analysis | a claim carrying evidence | `research-experiments` |
| claim | asserted claims adjudicated | `research-core` |
| write | a draft artifact | `research-writing`, `paper-figures`, `research-literature`, `research-rebuttal` |
| red_team | no unresolved blocking finding | `research-review`, `research-rebuttal` |
| submit | venue pinned, checklist passing | `venue-compliance` |

**Stages are skipped, not reordered.** Not every project needs a pilot or a `.bib`. Skipping forward requires `--force`, which records the transition as unverified with the stages it passed over — acceptable when you say why, never silent. Doing a later stage's work inside an earlier one is the same defect: it is how an untested claim reaches a draft.

## 3. Never Advance On A Narrative

A gate passes on **records**, never on confidence. The script checks presence and status only; it cannot check whether the science is right, and neither can you by rereading your own prose.

Three rules follow:

- **The gate is the floor, not the bar.** Passing a gate means the deliverable exists. Whether it is *good* is `references/quality-bar.md`, which you apply inside the stage.
- **Report the gate as it is.** `gate pass` means "the record exists". Writing "the design is sound" because the gate passed is a false claim about a check that never ran.
- **A failing gate is information, not an obstacle.** It usually means the previous stage was completed on paper. Go back with `back --reason` rather than filling the field to clear it.

## 4. Pre-Registration Is The Load-Bearing Wall

Before a full run, the decision rule must already be in the ledger:

```bash
python -X utf8 scripts/research_state.py prereg add <project> --prediction "y rises ≥5% over control" \
  --decision-rule "supported if the CI excludes 0; otherwise inconclusive"
```

The rule is refused if either `--prediction` or `--decision-rule` is missing: a pre-registration without a decision rule cannot be contradicted. After the run, compare:

```bash
python -X utf8 scripts/research_state.py prereg compare <project> --id P1 --observed "+5.1%, CI [1.2,9.0]" --matched yes
```

`matched no` is a result, not a failure. What you may never do is edit the rule after seeing the number. The `write` gate warns about any prediction never compared, because an uncompared prediction is indistinguishable from a post-hoc story.

## 5. Autonomy: When To Act And When To Stop

Self-direction is authorized by the loop, not by the user's silence. Read `references/autonomy.md` before running more than two consecutive steps unattended. The short form:

- **Continue without asking** while the next action is inside the current stage and reversible.
- **Ask** when the answer changes the science: the question itself, the claim's scope, whether to abandon a direction, or anything spending real compute.
- **Stop** when a kill criterion fires, a budget is exhausted, or two consecutive iterations produced no new record. An agent that keeps generating prose after the loop stalls is producing the appearance of progress.

## 6. Exploration Branches

Uncertainty is not a reason to stop; it is a set of branches to open, each with a kill criterion and a budget:

```bash
python -X utf8 scripts/research_state.py branch add <project> --question "is the gain an artifact of the split?" \
  --kill-criteria "dies if the gain survives a re-split" --budget "one afternoon"
```

At most three branches may be open; the fourth is refused. Each must be resolvable within its budget, and each closure is a `decision` record. A branch without a kill criterion is flagged as a consistency finding, because that is what it becomes: unbounded work.

## 7. Negative And Null Results

A contradicted hypothesis is a result, recorded as `contradicted` and written up as such. The loop's honest exits are:

- **contradicted** → back to `hypothesis` and reframe, or publish the negative finding.
- **inconclusive** → back to `design`; the test was underpowered, not the idea wrong.
- **scope_limited** → narrow the claim until it is true and still interesting.

Never convert any of these into `supported` by softening the wording. `retired` exists for a claim withdrawn entirely; it still needs an evidence locator and a reason in the text.

## 8. Boundaries

- **Doing the work** — writing, searching, coding, reviewing, formatting — belongs to the specialist skill for that stage. This skill routes and gates.
- **Evidence standards** — `research-core`. They apply whether or not a project ledger exists.
- **The manuscript's argument** — `research-review`, not the gates here. A gate never assesses scientific soundness.
