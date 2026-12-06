# Ledger Commands

The only writer of `research.json` is `scripts/research_state.py`. Run it with `python -X utf8` — the ledger holds Chinese text and Windows defaults to a legacy code page.

`S` below is this skill's base directory. Run every command from there, or prefix `<S>/scripts/`. Scripts are standard-library only, Python 3.9+.

## Contents

- [Orientation](#orientation)
- [Stages and gates](#stages-and-gates)
- [Recording a stage](#recording-a-stage)
- [Pre-registration](#pre-registration)
- [Claims](#claims)
- [Exploration and decisions](#exploration-and-decisions)
- [Evidence and runs](#evidence-and-runs)
- [Review and submission](#review-and-submission)
- [Exit codes](#exit-codes)

## Orientation

```bash
python -X utf8 <S>/scripts/research_state.py init my-project \
  --question "does X raise Y under S" --falsifier "Y flat under matched protocol" --scope "vision, 2023-2026"

python -X utf8 <S>/scripts/research_state.py next   my-project   # what to do now
python -X utf8 <S>/scripts/research_state.py show   my-project   # digest + recent transitions
python -X utf8 <S>/scripts/research_state.py check  my-project   # invariant violations
python -X utf8 <S>/scripts/research_state.py gate   my-project   # current stage's gate
python -X utf8 <S>/scripts/research_state.py log    my-project --event "ran the re-split probe"
```

`init` creates the ledger, `STATE.md`, and the working skeleton:

```
my-project/
  research.json  STATE.md
  q/ prior-art/ design/ runs/ analysis/ draft/ review/ submit/
```

Initialize inside the user's project, not in a temp directory. Put derived files in the matching subdirectory so `artifact` paths stay meaningful.

`show --json` prints the whole ledger. `gate --json` prints a machine-readable gate result and exits 0 whenever it managed to evaluate one, however it came out; a missing or corrupt ledger is still exit 2. `check --json` exits 1 when blocking findings exist, unlike `gate --json`.

## Stages and gates

```bash
python -X utf8 scripts/research_state.py advance my-project --to design            # refused if the current stage's gate fails
python -X utf8 scripts/research_state.py advance my-project --to pilot --force     # records the transition as unverified
python -X utf8 scripts/research_state.py back    my-project --to hypothesis --reason "the mechanism predicts flat, not rising"
```

`advance` checks the gate **of the stage you are leaving**, because leaving means that stage's deliverable is done. It refuses a jump that passes over any stage unless `--force` is given, and a forced jump is recorded with the stages it skipped. `back` moves to any earlier stage, records the reason, and labels the edge `known_reentry` when it is one of the documented back-edges:

| From | To | Means |
| --- | --- | --- |
| prior_art | question | gap not real; question needs reframing |
| gap | prior_art | gap asserted on memory, not verified |
| design | hypothesis | no comparison can settle the prediction |
| pilot | design | the test is infeasible or broken |
| pilot | hypothesis | the cheap test already refuted the mechanism |
| run | design | the protocol drifted |
| analysis | run | insufficient data |
| analysis | design | a confound appeared after the fact |
| claim | hypothesis | the claim came out contradicted |
| write | claim | drafting found an assertion past its evidence |
| red_team | write | the argument, not the science, failed |
| red_team | claim | a claim does not survive adversarial reading |
| red_team | run | a reviewer wants evidence that does not exist yet |

Stage order: `intake question prior_art gap hypothesis design pilot run analysis claim write red_team submit`.

## Recording a stage

Each command exists because the corresponding gate names it.

```bash
set-question  --text ... --falsifier ... --scope ...
prior         --work "Alpha2019" --relation closest --locator 10.1/a --note "..."
gap           --text ... --status verified --basis "10.1/a,10.1/b"
hyp           --mechanism ... --prediction ... --falsifier ...
protocol      --data ... --split ... --metric ... --runs 5
baseline      --name "Beta2021" --locator 10.1/b
```

`prior --relation` is one of `closest competitor contradicts background enabling`. A project with only `background` works fails its gate — that is the point: related work without a nearest competitor is a survey.

`gap --status assumed` is allowed and recorded, but is an *advisory* warning on the `gap` gate and on every later gate until it is verified. An assumed gap may not carry a submission claim.

## Pre-registration

Record predictions and decision rules before the run, then compare outcomes without rewriting the rule:

```bash
python -X utf8 scripts/research_state.py prereg add my-project --id P1 --stage design \
  --prediction "y rises >=5% over control" --decision-rule "supported if 95% CI excludes 0"
python -X utf8 scripts/research_state.py prereg compare my-project --id P1 \
  --observed "+5.1%, CI [1.2,9.0]" --matched yes
python -X utf8 scripts/research_state.py prereg list my-project
```

`--stage` defaults to `design`. `--matched` is `yes`, `no`, or `partial`. Adding an existing `--id` is refused; a new rule needs a new ID.

## Claims

The claim is the unit of scientific output. Record it early as `proposed`, attach evidence as it appears, and adjudicate it before asserting.

```bash
python -X utf8 scripts/research_state.py claim add  my-project --text "X raises Y under S" --falsifier "Y flat" --scope "vision"
python -X utf8 scripts/research_state.py claim set  my-project --id C1 --status tested --evidence analysis/t2.md:9
python -X utf8 scripts/research_state.py claim set  my-project --id C1 --status supported --asserted
python -X utf8 scripts/research_state.py claim list my-project
```

Status values: `proposed`, `tested`, then a terminal status — `supported`, `contradicted`, `inconclusive`, `scope_limited`, or `retired`. The script does not enforce an order between them; it enforces the evidence each one requires.

Enforced by the script:

- `tested` and every terminal status **require at least one evidence locator**, including `retired` — this is refused, not warned.
- `asserted` marks a claim that appears in the deliverable. An asserted claim that is still `proposed` is a **blocking** consistency finding.
- `--asserted` / `--unassert` toggle that flag; a `contradicted` claim may still be asserted if the paper is about the negative result.

An evidence locator is a path with an optional `:line`, or a run id, or a table/figure reference. It must be something a reader could open.

## Exploration and decisions

```bash
python -X utf8 scripts/research_state.py branch add my-project --question "is the gain a split artifact?" \
  --kill-criteria "dies if the gain survives a re-split" --budget "one afternoon"
python -X utf8 scripts/research_state.py branch set my-project --id B1 --state killed

python -X utf8 scripts/research_state.py decision my-project --topic "baseline choice" --chosen "Beta2021" \
  --rejected "Alpha2019" --why "Alpha2019 predates the split used here" \
  --reversal "would reverse if Beta2021 turns out to be untrained on this split"
```

A branch is `open explored killed promoted`. At most three may be open; opening a fourth is refused until one is closed. A branch without `--kill-criteria` is a consistency finding: it has no stopping rule, so it will consume the budget instead of being decided.

`--reversal` is the condition that would change the decision. Without it the decision is unfalsifiable in review and is flagged accordingly.

## Evidence and runs

```bash
python -X utf8 scripts/research_state.py run my-project --phase pilot --command "python train.py --pilot 200" \
  --outcome "loss falls, effect visible at n=200" --verdict keep
python -X utf8 scripts/research_state.py run my-project --phase full --command "python train.py --seed 0" \
  --seed 0 --config configs/main.yaml --outcome "acc 0.81 vs 0.76"
python -X utf8 scripts/research_state.py artifact my-project --path draft/paper.md --kind draft
```

`--phase` is `pilot` or `full`; `--verdict` applies to pilots (`keep`, `revise`, `kill`). The `run` gate needs a full run with both a command and a seed or config, so the ledger holds what the result was produced from — record the environment and code commit too when the result has to be reproducible later.

`--kind` is one of `draft manuscript figure table analysis bib review package data note`.

## Review and submission

```bash
python -X utf8 scripts/research_state.py review my-project --round 1 --blocking 2 --major 3 --minor 5
python -X utf8 scripts/research_state.py review my-project --action resolve --round 1 --blocking 2

python -X utf8 scripts/research_state.py venue my-project --name ICLR --year 2027 --track main \
  --source https://iclr.cc/Conferences/2027/CallForPapers --checked 2026-11-28
python -X utf8 scripts/research_state.py checklist my-project --item "page limit" --status pass --evidence "pdfinfo: 9 pages"
python -X utf8 scripts/research_state.py checklist my-project --item "artifact policy" --status waived --evidence "not submitted"
```

The `red_team` gate needs the latest review round to have zero unresolved blocking findings. The `submit` gate needs the venue pinned with a source and check date, plus at least three checklist items none of which is `fail`.

`checklist --status` is `pass fail waived`. `waived` is refused without a reason in `--evidence`; silence is not a pass.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | the command succeeded; `gate --json` exits 0 even on failure, and `check` exits 0 when no blocking finding exists |
| 1 | an `advance` was refused, plain `gate` failed, or `check` (including `check --json`) found a blocking inconsistency |
| 2 | usage error: missing or corrupt ledger, bad stage, missing required flag, or a guard refused the write |

`advance` exiting 1 is normal operation, not a crash: it prints the blocking checks and the command that clears them. Fix the blockers or use `back`; do not retry. Plain `gate` also exits 1 when the gate fails, which is a verdict, not a crash.
