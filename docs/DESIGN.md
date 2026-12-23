# How the research workflow makes decisions

## Select a deliverable before selecting a process

Each of the 11 skills can be installed independently. Its English description identifies the requested outcome. The [Chinese](../README.md) and [English](../README.en.md) indexes show how to ask for it. The entry point covers ordinary decisions and links to specialized procedures, commands or exemplars as needed.

For “verify these citations,” first identify what needs verification. `research-search` checks which work and version an identifier refers to. `research-literature` checks keys and DOI resolution in a bibliography. A resolving DOI can still identify the wrong paper. `research-core` compares the exact claim with the cited passage. A user may want all three checks in a single read-only answer.

The same distinction applies to an ablation. `research-experiments` designs controls or interprets measurements. `paper-figures` turns the measurements into a table, plot or caption. `research-writing` integrates the findings into the manuscript. A combined request needs a ledger only if the user wants to maintain project state.

## Separate provenance from verdicts

Suppose a user supplies a table reporting 84%. A faithful edit can preserve the value. Checking the table verifies that the table reports 84%. Checking an independent run would support a different proposition. Each step needs the measurement's identity, including split, denominator and aggregation.

| Question | Record |
| --- | --- |
| Where did this statement come from? | Evidence stage in the working analysis — supplied, verified, proposed or unknown |
| Does the citation substantiate this sentence? | Citation support — supported, partly, unsupported or unread |
| How did the observation compare with the original prediction? | Preregistration comparison — yes, no or partial, with the observation |
| What can the paper conclude? | Claim status — proposed, tested, supported, contradicted, inconclusive, scope_limited or retired |

These classifications have no automatic one-to-one mapping. An accurate measurement can contradict a prediction. An article can report a precise number without supporting a causal explanation. A reader can verify an identity while lacking access to the relevant passage.

## Make the rule as specific as the claim

For a target of at least 5 percentage points, decide in advance how to treat uncertainty. The following example uses a paired 95% interval for the difference and a rule based on the interval bounds.

| Interval in percentage points | Decision on the 5-point target | What remains true |
| --- | --- | --- |
| [5.1, 7.2] | Supported | The lower bound meets the threshold. |
| [1, 7] | Inconclusive | A positive effect is compatible with a gain smaller than the target. |
| [−0.8, 4.9] | Contradicted | The upper bound misses the target. The sign remains unresolved. |

This is an illustrative rule. Choose the estimand, design and decision procedure for the actual question. A change based on observed data belongs in the exploratory record until tested prospectively.

## What the ledger enforces

Normal advancement checks the stage being left. A pilot needs a recorded outcome and a current `keep` decision. A design registration must precede the recorded full run, and its comparison closes that sample. A claim linked to necessary predictions with `--prereg` needs matching observations to reach `supported`. A terminal status needs evidence. Changing the set of reported claims after drafting requires a return to the claim stage.

A return to design retires the earlier protocol, baselines and predictions and requires fresh downstream work. A return to writing keeps earlier measurements, requires a revised draft and makes earlier reviews and submission checks historical. A venue change calls for a new checklist. Re-entry preserves old records for inspection. See [the state reference](../skills/research-pipeline/references/state.md) for details and legacy projects.

The ledger checks recorded relationships. It cannot verify that a file supports the claim, that the linked predictions are exhaustive, that the analysis preceded exposure to results, or that the official rules were applied correctly. It is editable and is intended for one writer at a time. Keep source artifacts and any required independent registration or version history separately.

## Test each layer

The [walkthrough](WALKTHROUGH.md) exercises a failed prediction, a refused verdict, a flawed causal inference, revision and re-review. Its commands are replayed against the CLI, with expected return codes and final ledger assertions. [Paired Chinese and English requests](ROUTING.md) test skill selection separately from [behavioral cases](EVALUATION.md), which require reading, scientific judgment and respect for the user's scope.
