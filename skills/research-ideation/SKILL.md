---
name: research-ideation
description: "Assess whether an idea is worth pursuing or propose feasible research directions. Turn an intuition into a testable hypothesis and a low-cost way to distinguish rival explanations."
metadata:
  family: research
  pipeline_stages: question, hypothesis
---

# Research Ideation

Start with the decision the user needs. For a verdict, lead with the recommendation and its decisive reason. For development, repair the weakest part and give a concrete next test. When the user has only a topic, use their data, time and access constraints to propose genuinely different questions. Rank them by what would be learned, cost and risk.

## Turn the idea into a question

Recover the setting, observed limitation, proposed explanation and the consequence of resolving it. Separate supplied observations from conjecture. If the limitation itself is uncertain, test for it first.

- **Method** — identify the operation, what information it uses and what should change compared with a strong simple alternative.
- **Measurement, dataset or replication** — specify what estimate, coverage gap or reproducibility uncertainty matters, how quality will be checked and whose decision could change.
- **Theory** — state assumptions, target statement and nearest bound or counterexample. Ask which assumption makes the result possible.
- **Exploratory or qualitative work** — specify the population, sampling constraints, rival interpretations and what evidence would lead to revising them. Avoid imposing a numerical hypothesis on a descriptive question.

## Challenge novelty and feasibility

Compare the closest work by mechanism, assumptions and evaluation, including work under different terminology. If the deliverable is a list of prior work or a novelty search, use `research-search` when available. For a feasibility decision, explain whether finding a close predecessor would change the recommendation. Record a source locator for any specific priority claim. If offline or evidence is incomplete, say which difference remains unverified and what comparison could settle it. Few search hits cannot establish novelty.

Check whether the proposed evidence is obtainable within the available budget, access and ethics constraints. Prefer a measurement or negative result with a clear implication over adding an unrelated module. A replication can be worthwhile even when the mechanism is known.

## Design the smallest informative test

Name a plausible rival explanation, an observation where predictions differ and what to do for each outcome. Distinguish a failed test of the implementation, an inconclusive measurement and evidence against the hypothesis. Mark proposed thresholds as choices with a rationale. Never supply an expected performance number as a finding.

**Example.** A longer context may help because it contains earlier evidence or simply because the model gets more computation. Compare intact and shuffled histories at matched length and compute, preserving the relevant items. If shuffling preserves performance, the claim that temporal order drives the gain weakens. A drop could also reflect unnatural inputs, so check a task where order should be irrelevant.

## Deliver the decision

Choose **pursue**, **pursue if** (name a resolvable condition), **reframe** (state the new contribution) or **drop** (say what could reverse it) when a verdict helps. Ground it in the closest alternative, likely value, feasibility and main risk. Score only against an explicit scale when useful.

For a developed idea, give the proposed claim, rationale, differentiating test, stopping condition and open assumptions. A subgroup discovered after looking at results is exploratory until independently tested. Keep the original outcome visible.

An existing project can use the question, scope, mechanism, prediction and falsifier directly. Use `research-experiments` for a full protocol and `research-review` for a completed manuscript when available. A request for ideas alone does not start experiments.
