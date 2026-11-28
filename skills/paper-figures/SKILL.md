---
name: paper-figures
description: "Create and fix scientific figures, tables, charts, and method or architecture diagrams for research papers and slides. Use for 绘图, 画图, 架构图, 方法示意图, 流程图, 多面板图, 消融可视化, 表格美化, booktabs, matplotlib plots, error bars, color and layout for publication, SVG, TikZ, PDF and PPTX export. Every number and arrow must match the supplied data and the described method. Deciding what to measure belongs to research-experiments."
metadata:
  family: research
  requires: research-core
---

# Paper Figures

Load `research-core` first. A figure is evidence, not decoration. Its first job is to be correct; its second is to be readable.

This skill owns every visual deliverable in a research artifact: quantitative plots, tables, and structural diagrams, plus the figure asset that goes into a deck or poster. Pick the section by what the figure has to prove, not by the tool you like.

| The figure must show | Section |
| --- | --- |
| Numbers, a comparison, a trend, a distribution | §1–§3, make with §6 |
| Tabulated values | §4 |
| The method, an architecture, or a data flow | §5 |
| Checking any of the above before delivery | §7 |

## 1. Choose The Figure From The Claim

State the sentence the figure must support before drawing anything. If you cannot, the figure has no job.

| Job | Right form |
| --- | --- |
| Compare methods on one metric | Grouped bar, or a table if exact values matter |
| Show a trend or scaling behavior | Line, with the x-axis in the natural scale (log if the trend is power-law) |
| Show spread over runs | Strip or box over seed runs, not a bare mean |
| Show a trade-off | Scatter, or a Pareto plot with the frontier marked |
| Show a method's structure | Block diagram with data flow (§5) |
| Show where a method looks | Qualitative grid with a stated selection rule |
| Show a distribution | Histogram, violin, or empirical CDF |
| Show a composition over time | Stacked area, or a stream graph when the total varies |
| Show a per-sample breakdown | Heatmap or matrix, ordered by something the reader can name |
| Show many settings at once | Small multiples, shared axes |

Do not use a figure for a handful of numbers that a sentence or a table states better.

## 2. Truthfulness Rules

These are not negotiable.

- **Take every value from the supplied data.** Never estimate a bar height from a screenshot or invent a plausible number.
- **Axis baseline.** Bars start at zero. Truncating a bar axis to magnify a difference misrepresents it; if the difference is small, show it honestly or use a different form.
- **Error bars** state what they are — std, standard error, min-max over N runs — in the caption or axis label.
- **No smoothing that hides variance.** If you smooth, show the raw trace or say so.
- **Qualitative examples follow a stated selection rule**, and include failures when the claim is general. Do not pick only favorable examples.
- **Diagrams match the described method.** Do not add a module that the text does not describe, and do not omit one it does.
- **Every visual difference must mean something.** Color must not show a dimension the data does not have.

## 3. Design For The Reader

- One message per figure. If the panel does not support the message, cut it.
- Caption states the object, the setting, and the takeaway. A reader should get the point from figure and caption alone.
- Label axes with quantity and unit. The reader should not need the text to read the plot.
- Legible at final print size: check font size after scaling to column width, not on screen at 100%.
- Colorblind-safe palette; do not encode a dimension by red/green alone. Distinguish series by shape or line style as well as color when there are more than three.
- Consistent visual language across all figures in one paper: same metric name, same palette, same marker per method.
- Do not use 3D effects, gradients, shadows, or heavy gridlines; they add ink without adding information.
- Prefer vector output (PDF/SVG) for plots and diagrams. Raster only for photographs.

## 4. Tables

- `booktabs`: `\toprule`, `\midrule`, `\bottomrule`; no vertical rules.
- One precision per column, matching the measurement. Do not print six decimals because the pipeline produced them.
- Bold the actual best value under one stated convention; mark ties and incomparable protocols explicitly.
- Unknown cells stay blank or use the paper's placeholder — never `0`, and never bold a blank as best.
- Fit to the text width by adjusting column widths and wrapping headers, not by shrinking the font below the body size.
- Caption above the table for LaTeX conventions; state what the comparison is.

## 5. Method And Architecture Diagrams

A method diagram is part of the argument, so the topology is a claim about the method.

**Content.**

- Show the data flow: what goes in, what each block computes, what comes out.
- Label tensors with shape or semantics where it matters.
- Keep the topology faithful to the text. If the pipeline has a branch on a condition, draw the branch.
- Distinguish what is trained from what is frozen, and what is a loss from what is a pathway; if the reader cannot tell, the diagram is wrong.

**Form.**

- One direction of flow — left to right, or top to bottom. Do not mix.
- Align blocks on a grid. Arrows orthogonal; no diagonal connectors, no crossing lines where a re-layout avoids them.
- Every arrow touches its endpoints. A label sits on a mask, never on the line.
- One visual channel carries one meaning: fill for role, stroke for boundary, not both for something else.
- Keep 4–9 nodes per diagram. Above that, split it or use a two-level diagram.
- Prefer borders to shadows, radii to gradients, and deletion to documentation. If a block can be removed without the reader losing information, remove it.
- Do not render diagrams as screenshots of default tool output: the default autolayout of any diagram tool propagates its spacing, not your argument.

**Output.** Hand-write SVG or use TikZ when the artifact is LaTeX, so the figure stays editable and version-controllable. Follow the paper's existing type and rules if it has them.

## 6. Making The File

Pick the tool from the output, not from habit:

| Need | Use |
| --- | --- |
| Quantitative plot | matplotlib, exported to PDF |
| Data-driven chart from a table or CSV | `scripts/plot_figure.py` (this skill) |
| Diagram inside a LaTeX paper | TikZ, or hand-written SVG converted to PDF |
| Editable vector for later revision | SVG or PDF |
| Figure at final size for a slide or poster | Regenerate at the target width; see below |

For any plotting code, write it to a file in the working directory so the figure can be regenerated, and record the data source. A figure you cannot regenerate is a liability at revision time.

**A figure placed at a size it was not designed for does not survive.** A plot authored at 3.4 in and placed at 12 in carries 3× oversized type; design the matplotlib figure at the final width instead, so its fonts match the surrounding body text:

```bash
python scripts/plot_figure.py bar data.csv --x method --y accuracy --yerr std \
    --ylabel "Accuracy (%)" --width 12 --out fig/acc.pdf --also png
```

Prefer PDF/SVG for vector plots and PNG only for raster content; an intermediate tool that rasterizes on export will otherwise destroy the type. Then check the rendered result at final size, not the inserted dimensions — text inside a picture can still be unreadable.

`scripts/plot_figure.py` produces publication-ready single and grouped figures with consistent styling, a colorblind-safe palette, correct error bars, and PDF/SVG/PNG output from a CSV. Read its `--help` for the exact interface; run it rather than copying matplotlib boilerplate, so every figure in a paper shares one style.

The `scripts/` path is relative to this skill's base directory — the directory the `skill` tool reported when it loaded. `cd` there first or prefix the script path with it; the CSV and `--out` paths are yours and resolve from wherever you run.

**Pick the interpreter by capability, not by habit.** The plotting stack is often absent from the interpreter an agent defaults to. On Windows the bare name `python` may resolve to a Microsoft Store stub that cannot import anything, so establish which interpreter actually ran before trusting a failure. Probe before writing a long script:

```bash
python   -c "import sys, matplotlib, pandas; print(sys.executable, 'can plot')"
python3  -c "import sys, matplotlib, pandas; print(sys.executable, 'can plot')"
py -3    -c "import sys, matplotlib, pandas; print(sys.executable, 'can plot')"
```

Run each candidate until one prints `can plot`, and use its **absolute path** for the rest of the task so every later call hits the same interpreter. If none works and the user has a specific Python in mind, ask for its path rather than guessing. Do not install into a managed runtime to paper over this. If no interpreter can plot, say so and deliver the script for the user to run rather than substituting a lower-quality path.

When a script cannot express the figure, write your own but reuse the same palette and rcParams conventions, and keep the script.

## 7. Check Before Delivering

1. Every number traces to the supplied data; spot-check several.
2. No axis truncation misrepresents a difference.
3. Legend, labels, and units are complete and match the text's terminology.
4. Text is legible at final size.
5. Colors are distinguishable and accessible.
6. Caption states the takeaway and the error-bar definition.
7. The diagram matches the described method, including branches and frozen parts.
8. Files are in the requested format and render at the target width.

## Boundaries

- Deciding which comparison is worth plotting, and what a result can show → `research-experiments`.
- Writing the caption's surrounding prose, or the text that cites the figure → `research-writing`.
- Poster and multi-column conference layout → outside this family. This skill stops at the figure asset; a poster class file and its page geometry are a layout concern.
- Slide deck construction → outside this family. This skill stops at the figure asset.
- Diagrams authored as text rather than drawn → outside this family if the environment provides that capability; quantitative plots stay here.
