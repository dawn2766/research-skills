# The Quality Bar

Gates check that records exist. This file is what you apply **inside** a stage, because a project can pass every gate and still be unpublishable. Read the section for the stage you are in.

A high-quality result is one where a competent reader, trying to break it, fails. Everything below serves that one test.

## What Separates Publishable From Competent

A paper that is correct, well written, and uninteresting fails review. The difference is almost never effort; it is one of these:

| Signal | Weak version | Strong version |
| --- | --- | --- |
| The question | "X is important and understudied" | "Current methods fail at Y **because** of Z, and that has a consequence" |
| The gap | "Few papers study X" | "Every method that does X assumes Z; the assumption fails in setting S; here is the measurement" |
| The insight | "We combine A and B" | "A's failure under S follows from Z; removing Z's constraint makes S tractable" |
| The evidence | "Our method beats the baseline" | "The gain disappears when Z is removed, which is what the mechanism predicts" |
| The scope | Claimed for everything | Stated for exactly where it was measured, and it still matters there |

If you cannot fill the strong column for at least the insight and the evidence row, the work is not ready — regardless of how much of it there is.

## Per-Stage Quality Checks

### question

- The question has a **scope the reader can picture**: a setting, a population, a regime.
- The falsifier is an **observation**, not a slogan. "If Y is flat" is checkable; "if it does not work" is not.
- The question's answer would **change someone's decision**. If nothing changes whichever way it comes out, it is a curiosity, and say so if you still want to pursue it.

### prior_art

- You have the **nearest competitor**, not just the neighbours. If two works are equally close, both are recorded.
- You read enough of it to state what it does, not what its abstract claims.
- You record what it **would need to be wrong about** for your gap to be real.

### gap

- The gap is stated as a **testable absence**, not a rhetorical one: "no work evaluates X under S" is checkable; "X remains underexplored" is not.
- `verified` means you checked the closer works. `assumed` is honest and allowed, but never let an assumed gap carry a submission claim.

### hypothesis

- `mechanism` names an **operation and why it addresses the named limitation**. Not a module name, not "we introduce a novel framework".
- `prediction` is a **consequence only this mechanism produces**. If a simpler explanation predicts the same thing, the prediction is weak.
- `falsifier` is what you would observe if the mechanism is wrong. If you cannot name it, you have a design, not a hypothesis.

### design

This is where most papers are actually lost. Check each of these against the design you are about to run:

1. **The comparison cannot fail.** Design a test where the alternative outcome would be embarrassing. If every outcome supports you, you have no experiment.
2. **The baseline is weak or stale.** A gain over a 2019 baseline is a claim about 2019.
3. **The protocol drifted.** Data, split, budget, and evaluation code must match, and must match what the baseline used. Say `not matched` when it is not.
4. **The decision rule came after the number.** Pre-register it; see `research-pipeline` §4.
5. **One run, no variance.** A single-run delta is not a result. Report run count and aggregation.

**The cheapest killing test.** Before the expensive run, design the setting where your mechanism should fail if it is wrong, and run *that* first. A pilot exists to kill the idea cheaply, not to show that the code runs.

### pilot

The pilot's question is not "does it run" but "**is the effect there, and is it big enough to survive a real test**". A pilot that only validates plumbing has produced no information about the science. Record `verdict` as `keep`, `revise`, or `kill` and accept `kill` — a killed pilot costs a day, a killed submission costs a year.

### run

- Command, seed, config in the ledger. A run you cannot reproduce is a story.
- Record the **number and its identity**: metric direction, split, sample size, aggregation, run count.
- If you changed anything mid-series, the earlier numbers are no longer comparable. Say which series the number belongs to.

### analysis

- Each comparison answers a **question**, not just "ours is higher".
- For every favourable result, write the **alternative explanation** that you have not excluded, and then exclude it or bound the claim.
- A gain that vanishes under a matched protocol is not a gain. A gain that reverses on one setting is a scope condition, not a win.
- Negative and null results are results. Record them at the same quality as the positive ones.

### claim

Every asserted claim must be traceable to a table, figure, theorem, or run id. The test:

> Point at the evidence. Then ask: **does the evidence support the claim at the strength written?**

Three failures this catches:

- **Claim outruns evidence** — "demonstrates" for a two-setting result. Downgrade to what was measured.
- **Contribution inflation** — three unrelated things presented as one insight. Pick the one that survives.
- **Scope creep** — a claim true on one dataset, stated generally.

### write

- The abstract makes a **promise the body keeps**. Every claim in the abstract appears later with its evidence.
- The closest competitor is **named early** and differentiated specifically, not buried in a related-work list.
- The method is reconstructable from the text without the code.
- Limitations bound the claim; they are not a defensive paragraph.

### red_team

A good result dies when its author is the only reviewer. Adversarial review must try to **kill the paper**, in this order:

1. Is the central claim actually supported by the strongest available baseline?
2. Is there a simpler explanation for the effect that the paper did not exclude?
3. Would a competent reader reconstruct the same conclusion from the numbers alone, without the prose?

Answer the objection, or change the paper. Do not soften the objection.

### submit

- The venue was pinned to the **current year's official call**, with the date it was checked. A remembered rule is not a rule.
- The checklist records `pass` with evidence, or an explicit `waived` with a reason. The script refuses a waiver without one.

## The Three Failure Modes To Watch For In Yourself

1. **Narrative smoothing.** The story becomes cleaner than the evidence. Every "we then" that hides a decision that was actually made after seeing a number is a trace of this.
2. **Guardrail erosion.** Constraints get relaxed one at a time, each for a good reason, until the claim is unsupported. The ledger's history exists to make this visible — read your own `back` edges.
3. **Scale substitution.** When the science stalls, run more experiments, read more papers, add more sections. Volume feels like progress. If the loop has not moved in two iterations, the next action is a decision, not more work.
