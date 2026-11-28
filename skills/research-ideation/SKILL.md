---
name: research-ideation
description: "Judge and develop research ideas. Use for 思路审核, 靠谱吗, 值得做吗, 创新够不够, idea review, 找方向, 方向探索, 优化idea, 具象化idea, and rescue routes — both evaluating whether an idea is worth pursuing and shaping a rough idea into a testable one. Concept stage only; does not assess manuscript evidence, write prose, or run experiments."
metadata:
  family: research
  requires: research-core
  pipeline_stages: question, hypothesis
---

# Research Ideation

Load `research-core` first. This skill works at the concept stage: given an idea, decide whether it is worth doing and make it concrete enough to test.

Two modes. Pick by what the user asked, and say which mode you used only if the distinction matters to them.

- **Judge** — the user wants a verdict on an existing idea.
- **Develop** — the user wants help making an idea work, or has no idea yet.

## 1. Reconstruct The Idea

Before judging, restate the idea as a claim you can test. Fill what is available; mark what is not.

| Field | Question |
| --- | --- |
| Problem | What phenomenon or capability is at stake? |
| Limitation | What specifically do current approaches not do, and why? |
| Insight | What changed understanding makes a different approach possible? |
| Mechanism | What operation does the idea perform that prior work does not? |
| Prediction | What observation would confirm or defeat it? |
| Setting | On what data, system, or population, under what conditions? |

A "limitation" that is only `existing methods perform poorly` is not a limitation. Push for the behavior and its cause. A "novelty" that is only `few papers study X` is coverage, not an insight.

If the insight is missing but the mechanism is plausible, that is a develop case: help locate the insight rather than reject the idea.

## 2. Judge

Score the dimensions that exist for this idea. Do not force a fixed rubric.

| Dimension | Fails when |
| --- | --- |
| Significance | Nobody's decision or capability changes if this succeeds |
| Novelty | The mechanism already exists under another name |
| Insight | The approach is a recombination with no stated reason it should work |
| Testability | No observation distinguishes success from failure |
| Feasibility | The required compute, data, or access is not available |
| Scope | It needs three papers' worth of work to say one thing |

Two hard checks that catch most bad ideas:
- **Defeat test.** Name the observation that would show the idea is wrong. If nothing could, the idea is not scientific yet.
- **Prior-art test.** Name the closest existing work and the specific difference. If you cannot name one, the field may not exist — or you have not looked.

Deliver a verdict with its reason, not a score without one. A numeric score is useful only if the user asked for one or is ranking several ideas; if you score, state the scale and what each level means.

Verdict shapes:

- **Pursue** — the idea has a defensible insight and a testable prediction.
- **Pursue if** — blocked on a specific resolvable condition (access, a missing comparison).
- **Reframe** — the real contribution is different from what the user described.
- **Drop** — state the specific reason, and what would have to change.

Do not soften a drop into a pursue-if to be agreeable, and do not manufacture a fatal flaw to look rigorous. The assessment follows the evidence, not the mood of the conversation.

## 3. Develop

When the idea is weak, fix the weakest link, not all of them.

Diagnostic order — stop at the first that fails:

1. **Is there a problem?** If not, find one from the field's actual open questions rather than inventing one.
2. **Is the limitation real?** Verify it rather than assuming it. A presumed failure of all prior work is not evidence.
3. **Is there an insight?** Ask what is now known or available that was not before. If the answer is "more compute", say so plainly.
4. **Does the mechanism follow?** The operation must address the limitation you named.
5. **Can it be tested?** Design the cheapest experiment that distinguishes this idea from the obvious baseline.

Common rescue routes:

- Narrow the setting until the claim becomes true and still interesting.
- Replace a claimed general benefit with a specific mechanism the method can actually show.
- Reframe an engineering result as a measurement or characterization contribution.
- Turn a failed method into a negative result with a cause analysis.

Do not rescue an idea by weakening it into something trivial, and do not add an unrelated module to manufacture novelty.

## 4. Develop Output

When development is the deliverable, return:

1. The restated claim, with its stage marked (`proposed`).
2. The insight, in one sentence a reader could repeat without module names.
3. The mechanism, in terms of the operation and the information it uses.
4. The evidence plan: the cheapest decisive test, the comparison, and what result would change the conclusion.
5. The main risk, and what would falsify the idea.

Keep it short. A developed idea the user cannot use is worse than a rough one they can.

## Boundaries

- Judging a manuscript's evidence or writing → `research-review`.
- Finding the prior art an idea needs → `research-search`.
- Turning the idea into an experiment protocol → `research-experiments`.
- Editing the manuscript that presents the idea → `research-writing`.

Never present a proposed mechanism as established, and never predict a performance number.
