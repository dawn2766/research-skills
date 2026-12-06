---
name: research-experiments
description: "Design, implement, run, and interpret experiments supporting a research claim: ablation, benchmark planning, baseline and metric choice, results analysis, research code, reproducing a baseline, training and throughput debugging, dependency conflicts. Decides what to compare under what protocol, then builds and debugs the code without breaking comparability. Writing the manuscript belongs to research-writing."
metadata:
  family: research
  requires: research-core
  pipeline_stages: design, pilot, run, analysis
---

# Research Experiments

Load `research-core` first. This skill owns the path from a claim to a defensible measurement: what to compare, how to build and run it, and what the result does and does not show.

Three modes that share one discipline. Read §1–§2 always, then take the mode that matches the request.

| Mode | The user is asking | Go to |
| --- | --- | --- |
| Design | What should I compare? Which ablation? Which metric? Is this design enough? | §2–§6, output in §6 |
| Implement | Write/debug/reproduce the code, speed it up, fix training | §7–§9, output in §10 |
| Interpret | Here are my results, what do they say? | §5–§6, output in §6 |

The single rule binding all three: **a number is only valid inside the protocol that produced it.** Changing the protocol to get a better number destroys the measurement.

## 1. Start From The Claim

Before designing or coding anything, write the claim the work must support, in one sentence, with its scope. If you cannot, the work has no target.

Then name the two things most experiments get wrong:

- **The comparison.** Which baseline, configured how, under which matched condition.
- **The decision.** What observation changes the conclusion. An experiment that cannot fail is decoration.

## 2. Choose The Design

| Claim type | Needs | Does not need |
| --- | --- | --- |
| Method is more effective | Matched-protocol comparison to strong current baselines | A new benchmark |
| Component causes the gain | Ablation that isolates that component, holding everything else fixed | More datasets |
| Method works for a reason | Mechanism probe, controlled intervention, or analysis tied to the stated cause | A bigger table |
| Method is efficient | Same-accuracy comparison on cost (time, memory, params) under one protocol | Accuracy tables |
| Method generalizes | Evaluation on genuinely held-out settings, domains, or scales | More seeds on one setting |
| Resource or task is valuable | Construction, quality statistics, and evidence the resource measures what it claims | A model to top it |
| Theory | A proof and a check that assumptions are load-bearing | Empirical baselines |

Pick the smallest design that settles the claim. Do not add experiments to fill sections.

## 3. Protocol Discipline

These are the defects that get papers rejected. Check each one against the design you are about to run.

- **Baseline strength.** A weak or outdated baseline proves nothing. State why each baseline is the right comparison, and cite its source.
- **Matched protocol.** Data, split, preprocessing, resolution, training budget, and evaluation code must match. If they cannot match, say so and explain what the difference means.
- **Test-set discipline.** No tuning on test. If a checkpoint or hyperparameter was selected on the reported split, that is a finding.
- **Run count.** Report how many runs and how values are aggregated (mean, median, max, single run). Single-run differences need a variance estimate or an honest caveat.
- **Metric identity.** State direction, unit, and denominator. Prefer standard metrics; justify any new one.
- **Leakage.** Check for train/test overlap, duplicate samples, and preprocessing fitted across the split.
- **Fair selection.** Do not report your best run against a baseline's average.

## 4. Ablations And Analysis

An ablation removes or replaces one thing and measures the effect. It establishes that the component matters; it does not by itself establish the mechanism.

- Change one variable. A row that changes three things answers nothing.
- Remove the component rather than replacing it with something broken.
- Distinguish a retrained ablation from a fixed-checkpoint intervention — they support different claims.
- State what the ablation does **not** show before someone else does.

For a mechanism claim, prefer an analysis that could have refuted the proposed cause: a controlled probe, a prediction the mechanism makes that a rival does not, or a boundary case where the effect should vanish.

## 5. Reading Results

When the user brings results, interpret them; do not restate the table.

For each comparison state: the question it answers, the observation, the interpretation it supports, and the alternative explanation still open.

Then apply the honesty checks:

- A gain that vanishes under a matched protocol is not a gain.
- A gain on one setting that reverses on another is a scope condition, and must be reported as one.
- A small difference with no variance estimate is not a finding.
- A negative or null result is a result; report it with the same care.
- An ablation's large drop may indicate a broken configuration rather than importance.

Missing values stay missing. Never fill a cell to complete a table.

## 6. Design And Interpret Output

Design mode returns: the claims, the comparisons, the protocol, the runs required, and the table rows you expect to fill. Mark which are supplied and which are still unknown.

Interpret mode returns: per-comparison interpretation, the supported claim strength, the open questions, and any result that contradicts the stated claim.

**Record it before running anything.** A design that exists only in the reply is re-derived differently next session, and worse, it can be adjusted after the number arrives. In a project with a `research-pipeline` ledger, write the design down first:

```bash
python -X utf8 scripts/research_state.py protocol   <project> --data ... --split ... --metric ... --runs 3
python -X utf8 scripts/research_state.py baseline   <project> --name ... --locator ...
python -X utf8 scripts/research_state.py prereg add <project> --prediction "<the observation you expect>" \
  --decision-rule "<what outcome counts as support, fixed now>"
```

`scripts/research_state.py` is relative to the `research-pipeline` skill directory.

The decision rule is the part that must not move. Write it so that a result which refutes the idea is reachable — if every outcome would count as support, the design has no test in it.

## 7. Establish The Reference Point Before Coding

Research code exists to produce trustworthy measurements. Prefer the change that preserves comparability over the change that improves the number.

- What is the entry point, config, and expected output?
- What is the baseline number, and from which commit and config?
- Is the failure reproducible? Record the exact command, seed, and environment.

Never start optimizing against an unknown baseline. If a baseline result cannot be reproduced, that is the finding — report it rather than working around it.

## 8. Reproduce First

When reproducing a paper or codebase, in this order:

1. **Environment** — pin versions; record CUDA/driver, Python, and framework. Check version drift first.
2. **Data** — verify the split, sample count, and preprocessing actually used. Check this before looking at the model.
3. **Evaluation** — run the official evaluation code, not a reimplementation, before trusting any comparison.
4. **Training** — only then look at optimization.

Compare against the paper's number **and** the same code's number. A gap between them and a gap to the paper are different problems.

If a reproduction gap remains, report its size and its most likely cause with the evidence. Do not tune until it matches and then report the tuned setting as a reproduction.

## 9. Debug And Optimize From Evidence

Work from logs, shapes, gradients, and timings. For each hypothesis, name the observation that would confirm it, then make that observation.

Probes, cheapest first:

- Print or assert tensor shapes, dtypes, and value ranges at boundaries.
- Overfit a single batch — if the loss does not go to near zero, the bug is in the forward/loss wiring, not the training setup.
- Disable regularization, augmentation, and schedulers to isolate.
- Compare against a known-good reference implementation on identical inputs.
- Bisect across commits, configs, or seeds.
- Check for silent nulls: masked loss terms, detached tensors, frozen layers, unused params.

Do not change several things at once. Do not add a mask or a clamp to make a symptom disappear without knowing why.

When asked to make training faster, more memory-efficient, or more stable:

- Establish the measurement first: throughput, step time, peak memory, and where time goes.
- Change one thing; re-measure with the same config and seed.
- Verify correctness after any speed change — equal outputs within tolerance, not just faster.
- Report the accuracy cost, if any, alongside the speed gain. A speedup that loses accuracy is a trade, not a win.

Memory: distinguish transient activation peak from persistent parameter and optimizer state. Gradient checkpointing, mixed precision, and sharding trade compute for memory — say which.

Stability: loss spikes have causes (LR, warmup, data outliers, numerical range). Find the cause; do not just lower the LR.

## 10. Comparability And Reporting

- Change the code, then confirm the baseline still reproduces.
- Never compare a run from one config against a run from another without saying so.
- Keep an experiment log: commit, config, command, seed, result. A result you cannot reproduce from the log is not a result.
- Do not tune on the test split, and do not select checkpoints by test performance.
- Keep evaluation code separate from training code so it cannot silently drift.

When choosing a codebase to build on, prefer one that is maintained, widely cited, and has a reproducible baseline and clean evaluation. Weight the ease of reproducing its numbers above the elegance of its abstractions.

Implement mode returns: what changed or was compared, the command to reproduce it, the measured before/after numbers with their protocol, and what remains uncertain. If something did not work, say so and what it rules out.

Do not report a number you did not measure. Do not present a partial run as complete.

## Boundaries

- Judging whether the underlying idea is worth this work → `research-ideation`.
- Establishing the manuscript's overall argument → `research-review`.
- Writing the method or experiments section → `research-writing`.
- Building the plots and tables → `paper-figures`.
- Searching for baselines and prior art to compare against → `research-search`.
