---
name: research-writing
description: "Draft, rewrite, polish, compress, or translate research manuscript prose. Use for 写作, 写论文, 润色论文, 改写, 完整初稿, 实验留空 results-pending drafts, abstract, introduction, method and experiments sections, 压缩论文, page fitting, and slides from a paper. Content before page fitting; never invents evidence. Assessing a manuscript belongs to research-review; answering reviewers belongs to research-rebuttal."
metadata:
  family: research
  requires: research-core
  pipeline_stages: write
---

# Paper Writing

Load `research-core` first. Return the text in the user's format. This skill owns the words; it does not own the science.

## 1. Fix The Task

Identify three things before writing:

| Question | Why it changes the work |
| --- | --- |
| Which artifact and which part? | Whole draft, one section, one paragraph, a caption |
| What phase is authorized? | Content draft, or fitting to a length |
| What is supplied vs missing? | Determines what may be asserted |

Then pick the mode:

- **Local edit** (`polish`, `润色`, one paragraph) — edit in place. No whole-paper analysis, no outline, no report.
- **Section draft** — plan paragraph roles internally, then write.
- **Whole manuscript** — follow §4.
- **Compress / page fit** — follow §5.
- **Translate** — follow §6.
- **Slides from a paper** — this skill writes the beats and the words on each slide (see `references/section-guide.md` § Cover Letter, Slides, Poster Text). Building the deck file is a layout task: `python-pptx` or the environment's presentation tooling, with figure placement covered by `paper-figures`.

Naming a venue does not impose a page limit. Read §5 only when fitting is requested.

## 2. Gather The Material

Read the supplied documents whole, not just their headings. Then sort the facts.

| Material | You need |
| --- | --- |
| Problem and motivation | The actual unresolved question, not `X is important` |
| Prior work | What the closest approach does and its limit |
| Method | The operation, its inputs, and why it addresses the limit |
| Evidence | Which comparison answers which question |
| Setting | Dataset, protocol, and what the result does not cover |

Then mark every fact's stage per `research-core` §1. Discrepancies between documents (two datasets described differently, an optimistic summary against an actual config) are resolved per fact from the most authoritative source; never blend two versions into a third. If a core choice is unresolved, state what you left out and continue with everything that does not depend on it.

## 3. The Writing Standard

Write from the science. Each paragraph carries one point, and its sentences are connected by the actual reason, consequence, evidence, or contrast between them.

Full sentence rules, repair table, and what not to "fix": `prose-rules.md` in the `research-core` skill directory — that is the base directory the `skill` tool reported when `research-core` loaded, not a path under this skill.

Section roles, length heuristics, and per-section checklists: `references/section-guide.md`.

Learning expression from real papers without copying them: `references/exemplars.md`.

Hard prohibitions — these are what make a draft unusable:

- No invented mechanism, citation, measurement, baseline, or claim of superiority.
- No empirical claim before the evidence exists, including soft ones (`clearly outperforms`, `substantially better`).
- No reviewer-facing argument inside the manuscript. Persuade with the science.
- No `TBD`, no editing instructions, no placeholder commentary in the prose.

## 4. From Materials To A Full Draft

| Phase | Work | Done when |
| --- | --- | --- |
| Content | Write every section substantively | Explanations cover the supplied science |
| Align | Check claim–evidence, terminology, numbers, definitions across sections | No unresolved contradiction is stated as fact |
| Fit | Apply the venue's length | The core explanation survived |

Do not compress before the content exists. Do not leave the draft as an outline.

**Results not available yet.** Default behaviour: write everything that does not depend on the missing outcome, leave missing values as placeholders, and leave the dependent analysis unwritten. A rationale for a mechanism is not a result, and it does not need a closing note that experiments are pending.

Placeholders: `\emptycell` (defined once as `\textemdash`) or `—` in Markdown. Use `N/A` only for genuinely inapplicable. Missing, zero, failed, and not-applicable are four different states.

When the user explicitly wants a complete draft with results still to come, fill outcome-dependent passages with conditional analysis that names what observation would support which reading, and label the artifact `Results-pending draft / 结果待填初稿`. Never invent numbers to make it read smoothly.

Full rules including conflicting materials and the alignment gate: `references/materials-to-draft.md`.

## 5. Compress And Fit

Only when the user asks, supplies a limit, or wants a submission-ready file.

For a new draft, exceed the limit freely first; fit afterwards.

Cut in this order: repeated motivation → generic background → promotional adjectives → duplicate definitions → long transitions → implementation detail that can move to the appendix → secondary experiments → low-impact related work → caveats already in Limitations.

Protect: the problem, the core insight, the mechanism, claim-supporting evidence, numbers and baseline names, limitations that bound the claim, required reproducibility and ethics details.

Slightly over (≤10%): tighten wording. Substantially over: plan section-level cuts before rewriting.

Keep a canonical file. Overwrite in place; no `v2`, no `final-final`.

## 6. Translate

Recover the propositions and their relations first, then compose in the target language. Preserve actors, operations, conditions, negation, comparison direction, quantities, units, citations, and uncertainty. Do not follow source clause order mechanically, and do not add a causal link the original did not state. Chinese-to-English is the common direction; the same rules apply in reverse.

## 7. Check Before Delivering

Read the result once as an argument, then run the mechanical check:

```
python -X utf8 scripts/check_prose.py <file>        # or: ... - (stdin)
```

`scripts/check_prose.py` is relative to this skill's base directory — the directory the `skill` tool reported when it loaded. `cd` there first or prefix the script path with it; from the user's workspace the same command fails with `can't open file`.

It reports candidate defensive and mechanical patterns. Treat hits as prompts to inspect, not as errors — justified technical language stays. A clean run does not prove the writing is good.

Then confirm:

1. Every claim matches its evidence stage.
2. Terminology is one canonical term per concept.
3. Numbers, units, and citations are unchanged from the source unless the user authorized a change.
4. The abstract's promises all appear in the body.
5. Nothing was silently dropped from a supplied passage except what the task authorized.

If LaTeX and a compiler are available, compile and check for errors, broken references, and overflowing tables. Page count is informational until fitting was requested.

## Output

**Text or file first**, then a short note. For a local edit: just the text. For a full artifact: the path, what changed materially, what checks ran, and the specific inputs still needed from the author.

Do not report completion of the paper as completion of the science.

## Boundaries

- Judging the manuscript's claims and evidence → `research-review`.
- Verifying citations and numbers against sources → `research-core` (evidence audit).
- Finding papers to cite, or building the .bib → `research-search`, `research-literature`.
- Answering reviewers → `research-rebuttal`.
- Figures, tables, diagrams → `paper-figures`.
- Template, page limit, anonymity, submission package → `venue-compliance`.
