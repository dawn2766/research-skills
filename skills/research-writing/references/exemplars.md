# Learning From Real Papers

How to use the exemplar library: transfer a paper's *argumentative and sentence structure*, never its claims, numbers, or distinctive wording.

## When To Use This

For substantive drafting or repairing a passage whose expression is unclear. Not for a local typo fix — that needs no exemplar.

## Select By Writing Question

Name the specific problem first: introducing a representation, explaining a bottleneck, connecting an observation to a design, narrating a theorem, interpreting a comparison. Then find a card whose `Use when` line matches.

The library is `assets/exemplar-cards/`, indexed in `assets/exemplar-cards/index.md`.

Rules:
- Use as few cards as answer the actual questions. There is no required count.
- Select by function and field fit, not by venue prestige or awards.
- A famous paper can contain weak prose. Do not adopt its whole outline.
- Reuse the same card across paragraphs when the question repeats.

## Read Before Drafting

Inspect a coherent passage that performs the function, including adjacent context. Recover:

- **Content** — the object, operation, condition, and inference.
- **Sentence construction** — what is the subject, what the main verb explains, where terms and variables enter, where qualifications attach.
- **Progression** — how known information introduces the next point, and how each sentence supports, contrasts, or qualifies it.
- **Paragraph function** — what the reader understands by the end, and why the next paragraph follows.

Anchor every observation to a page, section, or paragraph. Do not turn a source's layout into a sentence count.

## Compose Independently

Recover your own propositions from the user's material *before* consulting the source. Then borrow only the relational technique that helps express them.

Safe to transfer: define a computation, carry its dependency into the next sentence, derive the consequence; name concrete inputs and outputs before generalizing; separate a design rationale from an observed effect.

Not transferable: distinctive sentences, mechanisms, task lists, numerical results, confidence language, priority claims.

Rewriting a source sentence by swapping nouns is copying. Composed prose may reuse conventional academic phrasing and standard technical terms — that is not copying.

## Worked Example

Writing question: explain why a computation creates a bottleneck.

- Source observation (*Attention Is All You Need*, §1 ¶2): the paragraph explains how recurrent states depend on earlier states, connects that dependency to sequential computation, then explains the consequence for parallelization.
- Technique: introduce the operation, carry its dependency into the next sentence, derive the consequence.
- Adaptation, with the design supplied and no empirical claim:

> The memory retains only the latest state of each object. Updating an entry therefore removes the earlier state that a retrospective query requires. We retain observations with their timestamps so a query can select the state recorded at the requested time.

This states a storage rule and its logical consequence. It claims no accuracy gain and no observed failure. If the user did not supply the storage rule, do not invent it for smoother prose.

## Building Your Own Cards

When asked to build reusable cards, record the relevant technique for each selected paper. Keep these in the requested workspace.

```text
# <Venue Year>
Source: <citation + identifier>
Use when: <the writing question this helps with>

## Story Pattern
<what the paper argues, in 2-3 sentences; anchored to a section>

## Abstract / Introduction / Method / Evidence Moves
<source observation, then the transferable technique>

## Do-Not-Copy Boundary
<what belongs to the source and must not be transplanted>
```

Keep cards to roughly one screen. A card that summarizes the whole paper is less useful than one that points at a passage.

## Check The Adaptation

Re-read the new paragraph for its own scientific meaning. Confirm actors, operations, conditions, negation, quantities, comparison direction, and uncertainty survived. If the sentence now explains the source's paper rather than the user's, delete it and start again.
