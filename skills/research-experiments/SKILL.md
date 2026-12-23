---
name: research-experiments
description: "Design experiments, baselines and ablations. Implement or reproduce runs, debug training and interpret results against a protocol, including uncertainty and preregistered thresholds."
metadata:
  family: research
  pipeline_stages: design, pilot, run, analysis
---

# Research Experiments

- For **design**, give a feasible protocol and decision rule.
- For **implementation, reproduction or training failures**, use [the implementation guide](references/implementation.md) and deliver code or a diagnosis with the checks actually run.
- For **interpretation**, start with the measurements. If the question is whether a manuscript accurately reports the runs, use `research-core` when available.

A design or analysis request alone does not authorize launching runs.

## Define the comparison

State the question, target population, comparison and quantity being estimated. Match the evidence to the claim.

| Claim | Smallest informative comparison |
| --- | --- |
| More effective | Strong relevant baseline with matched data, tuning opportunity, selection and evaluation |
| Component matters | Remove or replace that component with a working control. Separate retraining from a fixed-checkpoint intervention. |
| Mechanism explains the effect | Prediction separating the mechanism from a rival cause, plus a probe or intervention that could refute it |
| More efficient | Quality at matched cost or cost at matched quality. State hardware, batch size, warm-up and measurement window. |
| Generalizes | Genuinely held-out domains, populations or scales |
| Resource is useful | Coverage, measurement validity, quality checks and a downstream test appropriate to the intended use |

An ablation measures the effect of a specific change. Capacity, optimization and input quality can also change. Use a matched control or narrow the interpretation. For observational data, describe confounding and selection before using causal language.

## Design before observing outcomes

- Specify data and version, split unit, preprocessing, protocol, baseline source and compute budget. Check duplication, group overlap, future information and preprocessing fitted on held-out data. Keep tuning and checkpoint selection off the test split.
- Define the primary metric, direction, denominator, aggregation, exclusions, stopping rule and practically meaningful effect. State which secondary comparisons are exploratory. Plan multiplicity control when making several confirmatory claims.
- Identify the independent sampling unit and sources of randomness. Justify the sample and run counts against precision, power or feasibility. Preserve pairing on matched items and account for clusters such as frames within a video. Repeated seeds and more independent subjects address different uncertainty.
- Specify the comparison statistic, uncertainty method and decision rule, including what would be inconclusive. When available, use pilot data to test feasibility, instrumentation and the most fragile assumption. Separate pilot-based choices from confirmation on fresh data.

**Example decision.** Suppose the target is an accuracy gain of at least 5 percentage points. Under a prespecified paired 95% interval for the difference, a lower bound of at least 5 supports the target, an upper bound below 5 contradicts it, and an interval spanning the threshold leaves it unresolved. An observed gain of 4 points with interval [1, 7] is compatible with improvement but inconclusive for the 5-point target.

In an authorized `research-pipeline` project, use its `scripts/research_state.py` and state reference. Record `protocol`, `baseline` and `prereg add` with prediction and decision rule before the confirmatory run. Retain a locator for the full analysis plan. Record pilot verdict, full runs and `prereg compare` with the actual outcome. Link affected claims to the prediction. If outcomes were already seen, label analysis exploratory and preserve the original rule. A new confirmatory question needs a prospective test.

## Interpret and report

1. Establish comparability. Separate published numbers, measured runs, failed runs and missing values. Never compare a selected best run with a baseline mean as if selection were matched.
2. Give the baseline and comparison values, signed change with units, sample size, run count, aggregation and uncertainty when available. State what varies across replicates. Keep absolute percentage points distinct from relative percent change.
3. Apply the original decision rule if available. Missing a success criterion can leave the target unresolved. Label thresholds chosen after seeing the results exploratory. A single run can document an observation while leaving variability unknown. A non-significant result alone cannot establish equivalence. For equivalence, use a justified margin and an appropriate test or interval.
4. Give the strongest defensible conclusion, any reversal or negative result, plausible alternative explanations and the check most likely to change the conclusion. If the evidence is insufficient, identify the missing quantity instead of estimating it from unrelated runs.

Return the requested result in the user's format. For a plan include the comparisons, required inputs, feasibility and decision criteria. For measurements preserve run locators and protocol deviations so a later manuscript can trace each claim.
