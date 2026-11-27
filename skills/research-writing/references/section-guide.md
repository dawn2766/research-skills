# Section Guide

Per-section responsibilities, moves, and checks. These are functional roles, not a mandatory outline. Choose sections by the actual contribution — a theory paper, dataset paper, and system paper need different ones.

## Contents

- Abstract
- Introduction
- Related work
- Method / theory / resource
- Experiments
- Related figures and tables (pointer)
- Discussion and limitations
- Conclusion
- Length heuristics

## Abstract

Answer four things: the question, the gap, the contribution, and the decisive evidence.

Moves: task and its stake → specific unresolved difficulty → core insight → the mechanism at a high level → the finding and what it supports.

Checks:
- Does every claim in the abstract appear later with support?
- Does the method name mean anything without context?
- Is it built around the contribution rather than a list of deltas?
- If results are pending, does it avoid implying a demonstrated gain?
- Would a reader in the field know what changed after one paragraph?

Do not open with `In recent years, X has attracted increasing attention`.

## Introduction

Make the reader want the answer, then show that the paper gives it.

Paragraph roles: setting → what prior work achieves → the specific unresolved relationship and its technical cause → the insight and proposed operation → contributions and the evidence behind them.

Checks:
- Does the core difficulty appear within the first page?
- Is the root cause technical, or only `existing methods fail`?
- Is the closest competitor described accurately, including its strengths?
- Does each contribution claim an actual artifact (mechanism, proof, construction, measurement), not a hope?
- Do contributions avoid empirical promises when results are pending?

Every prior-work claim needs a citation. Do not expand the citation list to look thorough.

## Related Work

Make novelty verifiable.

Group by the idea or assumption that matters to this paper, not by chronology. For each group: what the works do, what they assume, and how this paper's difference follows from that.

Checks:
- Is the closest competitor discussed explicitly, in its own sentence, with the exact difference?
- Are the strongest recent alternatives present?
- Is the distinction technical rather than evaluative?
- Does it prepare the reader for the method?
- Are you citing famous papers that are not actually relevant? Cut them.

If the closest work is unknown, say so rather than guessing. Get it via `research-search`; build the entries with `research-literature`.

## Method / Theory / Resource

Goal: a competent reader can reconstruct the computation.

Establish the setting and notation, then develop the mechanism in its dependency order: what representation is built, what information it depends on, what operation transforms it, what comes out.

- Introduce an equation or theorem by what question it answers, then explain what it implies. Do not let formalism replace explanation, and do not paraphrase every symbol.
- Define notation before use; one symbol, one meaning.
- Explain why each design choice follows from the stated limitation.
- Cite every borrowed component, base architecture, or adapted objective. Describe an existing module as existing.
- Distinguish a design rationale from an effect your results establish.

For theory: state assumptions first, make the proof roadmap visible, and put detail in the appendix without moving the idea there.

For a resource or dataset: give the sample unit, the construction decisions, quality checks, split policy, and verified statistics with their counting scope. Organize around why the resource measures the task, not around the pipeline script.

Avoid bold run-in labels (`\textbf{Input:}`) on every paragraph. Write connected prose.

## Experiments

Each part answers a question; a list of numbers answers nothing.

| Part | Question |
| --- | --- |
| Setup | What was compared, on what, with what protocol |
| Main comparison | Is the claim true? |
| Ablation | Does the named component cause the effect? |
| Analysis | Why does it work, and where does it stop? |
| Failure or boundary | What does the result not cover? |

Checks:
- Is every baseline strong, recent, and cited?
- Is the protocol matched, and if not, is the difference explained?
- Does every empirical claim trace to a specific table or figure?
- Is a negative or null result reported honestly?
- Are pending cells visibly pending rather than silently blank?

Design or interpretation problems belong to `research-experiments`.

## Figures And Tables

Structurally: each figure supports one concrete comparison; the caption states the object, the setting, and the takeaway; pending captions state scope without a conclusion; do not bold an unknown cell as best.

Visual design and generation belong to `paper-figures`.

## Discussion And Limitations

Only include what the venue requires or what changes the interpretation. A limitation earns its place by naming a specific condition and its consequence. Do not list unobserved deployment hazards, and do not weaken the claim in the discussion when the evidence supports it in the results.

## Conclusion

Restate what was established and why it matters in the studied setting. No new claims, no new technical material. Future work only when it names a concrete unresolved question.

Do not turn an empirical observation into a general principle, and do not end with a reflexive caveat.

## Cover Letter, Slides, Poster Text

For slides, carry the paper's argument into 5–8 beats: question, gap, idea, mechanism, evidence, boundary. One idea per slide, the takeaway as the title. This skill writes the words and the beat structure; visual layout belongs to `paper-figures`, and building the deck itself belongs to `python-pptx` or whatever presentation tool the environment provides.

## Length Heuristics

Only for fitting, only after the content exists. For a ~9-page AI/ML main text these are rough; adapt to the actual venue and paper type.

| Section | Share |
| --- | --- |
| Abstract | 150–250 words |
| Introduction | 1.0–1.5 pages |
| Related work | 0.75–1.25 pages, or merge with background |
| Method | 2.0–3.5 pages |
| Experiments | 2.0–3.0 pages |
| Discussion | 0.5–1.0 page |
| Conclusion | 0.2–0.4 page |

Method and experiments get whatever the contribution needs. Page occupancy does not establish completeness, and empty space is not a reason to expand.
