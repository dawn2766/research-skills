# Ledger commands

Use Python 3.9+ and the standard library. In these examples replace `<skill>` with the directory containing `SKILL.md` and `P` with the user's project directory. For later examples prefix each command with `python -X utf8 "<skill>/scripts/research_state.py"`. The CLI uses `DIR` for the same project path in its hints.

- [Orientation](#orientation)
- [Stages and re-entry](#stages-and-re-entry)
- [Question through design](#question-through-design)
- [Pre-registration and runs](#pre-registration-and-runs)
- [Claims](#claims)
- [Exploration and decisions](#exploration-and-decisions)
- [Review and submission](#review-and-submission)
- [Exit codes](#exit-codes)

## Orientation

```bash
python -X utf8 "<skill>/scripts/research_state.py" init P --question "Does X raise Y under S?"
python -X utf8 "<skill>/scripts/research_state.py" next P
python -X utf8 "<skill>/scripts/research_state.py" show P --json
python -X utf8 "<skill>/scripts/research_state.py" check P
python -X utf8 "<skill>/scripts/research_state.py" gate P
python -X utf8 "<skill>/scripts/research_state.py" log P --event "Recorded split audit in design/split.md"
```

`init` creates `research.json`, `STATE.md`, and the directories `q/`, `prior-art/`, `design/`, `runs/`, `analysis/`, `draft/`, `review/`, `submit/`. To resume, locate `research.json`. The optional `STATE.md` summary can orient a reader. Commands that inspect or update an existing project require the JSON record. Never run `init --force` to resume. It overwrites project state.

Use one writer at a time. The script replaces the ledger and then the generated digest, each atomically. A warning about a stale digest means the ledger write already succeeded. Read `show` to regenerate the view in memory. The next successful write refreshes the digest. Do not repeat a committed mutation. If the ledger is missing or corrupt, inspect backups before initializing anything.

## Stages and re-entry

`intake → question → prior_art → gap → hypothesis → design → pilot → run → analysis → claim → write → red_team → submit`

```bash
gate P --stage design --json
advance P --to question
advance P --to run --force --note "No pilot for this protocol replication, see design/plan.md"
back P --to design --reason "Train and test split share subjects"
```

`advance` checks the stage being left. Skips and failed gates require `--force` and are recorded as unverified transitions. Include a reason with `--note`. Without one, `check` records a major finding. `back` needs a nonblank reason and an earlier target. Common transitions such as `analysis → design` and `red_team → claim` receive a `known_reentry` label.

Re-entry invalidates affected stages from the destination onward. Inspect `show --json` for earlier values in `history[].previous_records`, rows marked `superseded`, archived `previous_comparisons` and `previous_assessments`. Reassessing a claim starts a fresh evidence list. Repeat `--evidence` for every locator that still applies.

| Re-enter | Reassess |
| --- | --- |
| intake or question | Enter the question again for intake. At question, the text remains available, but supply the scope and falsifier again. |
| prior_art, gap or hypothesis | Recheck works, gap or hypothesis from the destination onward. Re-record relevant works after a new search. |
| design | Supply a fresh protocol, baseline and prospective registration under new prediction IDs. |
| pilot or run | Keep the design rule, record fresh runs and compare again. Previous observations remain available. |
| analysis or claim | Use `claim set` with explicit status and evidence to reassess each selected claim, or remove its assertion. |
| write | Register the revised draft. A new draft also invalidates current reviews and submission checks. |
| red_team | Review again and repeat submission checks. |

Each row includes the obligations below it. Re-entry marks old records without deleting the user's files.

### Resuming older projects

Older schema-1 ledgers remain readable. Run `check` and `gate` before continuing. An old `back` entry may have left stale evidence active. Review the records and their source files. When the latest transition is a legacy return to the current stage, you can explicitly replay it once with `back P --to <current-stage> --reason "refresh legacy records"`. This retires the affected records. If the project has already advanced, go back to the affected stage normally. Verify outstanding review findings against the revised draft before resolving them.

## Question through design

```bash
set-question P --text "Does X improve accuracy?" --falsifier "Upper bound below 5 pp" --scope "D, split S"
prior P --work "Study A" --relation closest --locator prior-art/A.md
prior P --work "Study B" --relation background --locator prior-art/B.md
gap P --text "Neither checked study measures this split" --status verified --basis "prior-art/A.md:9, prior-art/B.md:18"
hyp P --mechanism "X reduces noise" --prediction "gain ≥5 pp" --falsifier "upper bound below 5 pp"
protocol P --data D --split S --metric "accuracy, paired difference in pp" --runs 5
baseline P --name "Study A" --locator prior-art/A.md:9
```

`prior` accepts `closest`, `competitor`, `contradicts`, `background` or `enabling`. At least one of the first three is required. Common DOI aliases count once. Check other aliases and paper versions yourself. `gap --status verified` needs `--basis` pointing to inspected sources. Use `assumed` for a provisional gap. It remains advisory on later gates and cannot justify a novelty claim.

## Pre-registration and runs

```bash
prereg add P --id P1 --prediction "gain ≥5 pp" --decision-rule "paired bootstrap 95% interval, lower ≥5 supports, upper <5 contradicts, otherwise inconclusive"
run P --phase pilot --command "python pilot.py" --outcome "pairing verified on dev split" --verdict keep
run P --phase full --command "python eval.py --runs 5" --seed 0 --config configs/main.yaml --outcome "gain 6 pp, CI [5.1,7.2]"
prereg compare P --id P1 --observed "6 pp, CI [5.1,7.2]" --matched yes
prereg list P
```

- `prereg add` defaults to `--stage design`. Specify a prediction and decision rule. Duplicate IDs and new registrations after a current full run are refused. The script tracks record order and cannot establish when data were actually observed.
- The latest pilot needs a command, outcome and `keep` verdict to advance normally. On `revise`, fix the issue. On `kill`, stop that direction or reframe. A full run needs a command, an outcome, and a seed or config to satisfy its gate. Keep code revision, environment and analysis plan with the raw evidence.
- Record all full runs before comparing the first design prediction. The comparison closes that sample. `--matched` accepts `yes`, `no` or `partial`. Document unresolved outcomes explicitly in `--observed`. A mismatch alone cannot decide whether the claim is contradicted or inconclusive. A comparison cannot be silently replaced. Preserve corrections in `log`. A fresh sample requires re-entry to `run` and a new comparison. A revised rule requires re-entry to `design`.

## Claims

```bash
claim add P --text "X improves accuracy by at least 5 pp" --scope "D, split S" --prereg P1
claim set P --id C1 --status tested --evidence analysis/table2.md:9
claim set P --id C1 --status supported --asserted
claim list P
artifact P --path draft/paper.md --kind draft
```

- `claim add` creates a `proposed` claim. Use `claim set` to attach evidence and change status. `tested` and every terminal status require a nonblank locator. Repeat `--evidence` for additional paths, run IDs or table references. A measured claim keeps its text, scope and falsifier. Create a new ID for a revised statement.
- Once the project leaves `claim`, return there with `back` before selecting or changing reported claims and their evidence. Re-register the revised draft and review it again.
- Link necessary predictions with repeatable `--prereg` on `add` or `set`. For `supported` every linked prediction must have a current observation with `matched=yes`. After redesign link the new IDs when reassessing. Unlinked claims, including legacy records, need manual matching.
- Mark the claims to report with `--asserted`. From `claim` onward at least one must be selected and all selected claims must have evidence and one of `supported`, `contradicted`, `inconclusive` or `scope_limited`. A contradicted claim can stay selected to report a negative result. For withdrawal record a reason, attach its locator and use `--status retired --unassert`.
- `artifact --kind` accepts `draft manuscript figure table analysis bib review package data note`. The gate checks the recorded path. Open the actual file to check content.

## Exploration and decisions

```bash
branch add P --question "Does the gain depend on the split?" --kill-criteria "gain survives matched re-split" --budget "one GPU-hour"
branch set P --id B1 --state killed
decision P --topic "B1" --chosen "close" --rejected "expand" --why "gain survived re-split" --reversal "group leakage found"
```

Branch states are `open explored killed promoted`. At most three may be open. Provide the stopping criterion and budget before self-directed work. Record the reason for closure with a separate decision. `check` flags missing kill criteria on open branches and missing reversal conditions on decisions.

## Review and submission

```bash
review P --round 1 --blocking 2 --major 3 --minor 5
review P --action resolve --round 1 --blocking 2
venue P --name ExampleConf --year 2026 --track main --source https://example.org/mock-call --checked 2026-11-28
checklist P --item "page limit" --status pass --evidence "submit/page-count.txt:1"
checklist P --item "artifact policy" --status waived --evidence "call §3 exempts this track"
checklist P --item "anonymity" --status unverified
```

Use the real venue's official source and actual check date. `review --action resolve --blocking N` sets the cumulative resolved count for that round. It cannot exceed the number raised. A later clean review cannot hide unresolved blockers on the same draft.

Changing the venue name, year, track or source invalidates prior checklist entries. The submission gate needs at least three distinct current items. Both `pass` and `waived` require `--evidence`. A `fail` or `unverified` item blocks the gate. Repeat `checklist` with the same item name after rechecking.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Successful command. `gate --json` also returns 0 for a successfully evaluated failing gate. Read its `status` field. |
| 1 | Refused advance, failing plain `gate`, or a blocking inconsistency from `check` including `check --json` |
| 2 | Usage error, missing or invalid ledger, or a refused record |

`next` is guidance. `gate` evaluates a stage. `check` evaluates cross-record consistency. Use both checks before reporting completion.
