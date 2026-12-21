# Materials To Draft

Drafting a paper from research documents, including the case where results are not final. Writing workflow only — it does not authorize redesigning the research or running experiments.

## Phase Contract

| Phase | Work | Done when |
| --- | --- | --- |
| Content | Write every section substantively, no page quota | Explanations cover the supplied science |
| Align | Check meaning, section roles, sentence relations, terminology, math, evidence, appendix agreement | No unresolved contradiction is presented as settled |
| Fit | Adapt to the requested length and verified venue rules | Core explanations survive compression |

Content first for a new paper. A venue name selects audience and format, not a length limit. Go to Fit when the user asks for compression, a fixed length, or a submission-ready file.

## Read And Reconcile

Read the relevant materials in full for a whole-paper draft, in chunks if needed. Identify any inaccessible sections. A filename alone cannot establish authority.

Extract these roles — you do not need seven separate files:

| Role | What you need out of it | Where it goes |
| --- | --- | --- |
| The idea | Scientific object, question, relationships, scope | Whole-paper storyline |
| Positioning | Motivation, claims, contribution names | Title, abstract, intro, conclusion |
| Task definition | Inputs, outputs, conditions, purpose | Task formulation |
| Data / benchmark | Sample unit, categories, annotation, sources, splits, quality checks, verified statistics, metrics | Data and evaluation sections |
| Method | Actual mechanisms, dependencies, objectives, supervision, inference | Method and appendix |
| I/O and examples | Meaning of objects, shapes, identities, output contract | Definitions and grounded examples |
| Experiment design or results | Tests, comparators, protocol, aggregation, ablations | Evaluation setup, tables, analysis |

Keep a compact internal map: fact, term, source location, evidence stage. Do not produce a report per skill.

### Conflicts

Resolve per fact. Use author decisions for intended scope and naming. Use run records for what was measured. Preserve discrepancies when the evidence is insufficient.

- A recently edited file does not override another experiment's actual configuration.
- Keep versions separate; never blend two mechanisms or two score sets into a third.
- Distinguish target size from actual count, population statistic from sample, planned run from completed run, training supervision from test input, scientific output from serialization field, independently trained ablation from fixed-checkpoint intervention.
- Known unfavorable evidence does not become an empty cell just because the draft is results-pending.

Ask about a core choice that changes the science, and continue with independent sections meanwhile. Never invent a compromise architecture.

## Build The Argument

Establish the object, problem, motivation, claims, actual contributions, and evidence stage before organizing sections.

Choose structure by contribution:

- **Method work** — problem and background, mechanism, training/inference, evaluation.
- **Task or benchmark work** — task and significance, construction, evaluation definition, analysis.
- **Combined work** — shared problem, task/data foundation, mechanism, evidence for the shared question.
- **Theory or empirical study** — formal statement and proof, or study design and findings. Do not fabricate a model innovation to fit a method template.

Several contributions can serve one theme. Do not force one insight per paper.

Give each section and paragraph a distinct role. Outline internally; deliver actual prose. The first draft must not stop at an outline or a list of instructions.

## Missing Results

Three cases. Decide per comparison which one applies.

### Default — results will come later

Write all setup, metrics, comparison and ablation definitions, and table structure. Leave missing values as placeholders. Leave the dependent analysis unwritten.

Do not write that experiments demonstrate improvement, achieve a rank, validate a mechanism, or establish generalization. Do not add qualitative superiority either — "clearly outperforms" without numbers is the same defect.

A rationale for a mechanism is not an observed benefit, and a passage explaining the rationale does not need a closing notice that experiments are unfinished.

Use `\emptycell` (define once with `\newcommand{\emptycell}{\textemdash}`) or `—` for pending values and state the meaning in the legend. Reserve `N/A` for inapplicable cells and label failed runs separately. Never `TBD` or editing instructions in the prose. Keep the list of outstanding author inputs in the delivery message, not smeared through the draft.

### Explicit request for a complete pending draft

Fill outcome-dependent passages with conditional analysis: name what observation would support which interpretation, and what an opposite result would change. Keep known unfavorable results. Label the artifact `Results-pending draft / 结果待填初稿` once.

Never invent numbers, runs, significance, rankings, or citations to close the story.

### Explicitly empty experiment section

Retain its position without populating it. Complete the independent sections.

## Alignment Gate

Before calling the content draft done:

- Title, abstract, contributions, method, and conclusion describe the same research.
- Every new term and comparator has an antecedent.
- Training and test inputs, supervision, inference, and outputs agree across prose, equations, and figures.
- Taxonomy, statistics, units, denominators, aggregation, splits, method versions agree across body, captions, appendix.
- Every asserted result has evidence; planned evaluations have not become completed experiments.
- Main text carries the core explanation; appendix supports without contradicting.
- Citations are traceable.

A missing authorized result does not block finishing the prose. An unsupported empirical assertion still needs repair.

## When Real Results Arrive

Reconcile metric and protocol identity first. Then update together: tables, plots, rankings, gains, analysis, abstract, contribution bullets, conclusion, appendix. Interpret what happened, not what the outline predicted. Recheck only the affected text.

## Delivery

One canonical complete draft, in the requested language and format, with bibliography and appendix when applicable. Preserve the original inputs. Report the path, the phase reached, the checks actually run, and the specific outstanding author inputs.

Draft completion is not evidence completeness and not submission readiness.

## Acceptance Cases

Behaviour checks for this workflow.

| Input | Expected behaviour |
| --- | --- |
| Several documents, venue named, results pending, no page limit | Substantive draft plus table scaffolds; no early compression; no invented gains |
| Entire experiment section deferred | Position retained, independent sections complete |
| Optimistic overview conflicts with the actual protocol | Evidence identity preserved, conflict isolated, no blended architecture |
| No verifiable citation for a core claim | Report the gap; do not fabricate a reference |
| Results arrive after a pending draft | All dependent summaries, tables, captions, analysis updated consistently |
| Aligned paper must fit a fixed limit | Fits under the rules while protecting the mechanism; dependencies rechecked |
| One paragraph needs polishing | Meaning and format preserved; no whole-paper intake, no compression workflow |
