---
name: paper-figures
description: "Create or audit scientific plots, result tables, method diagrams and captions for papers, posters or slides (科研绘图、消融图、三线表、模型架构图、图注). Use for visualizing existing data and methods. Experimental design belongs to research-experiments."
metadata:
  family: research
  pipeline_stages: write
---

# Paper Figures

Identify the comparison, distribution or mechanism the reader needs to see. Preserve the requested medium, language and size. For a visual audit, report defects by panel, cell or connector and give the smallest correction. For creation, deliver the requested asset and enough source information to regenerate it. Use `research-core` if available for a broader claim audit.

## Establish what the figure can show

- Trace values to the supplied table, run or paper location. Match dataset, split, metric definition and direction, units, protocol, budget and aggregation before ranking. Separate incompatible comparisons. Distinguish percentage points from relative changes.
- Identify the independent unit and count. Keep paired observations together. Label the interval type and calculation (SD, SE, confidence level, bootstrap unit). Never infer significance from error-bar overlap or pool reported error widths by averaging them.
- Distinguish zero, missing, failed and unmeasured. Preserve missingness in the visual and explain exclusions. If only a screenshot is available, use legible labels. Mark any requested digitization approximate. For a design with no observations, use a labeled schematic or empty layout.
- If figures disagree with logs or prose, identify the conflicting values and sources before choosing one. Keep raw inputs unchanged.

## Choose a representation

| Reader's question | Useful representation and checks |
| --- | --- |
| Which methods differ? | Dot and interval plot, paired points or grouped bars. Bars include zero and the full error range. |
| How does a metric change? | Line for ordered observations. Disclose smoothing, retain raw variation and avoid bridging missing observations. Use a log axis only for positive values. |
| How variable are the results? | Show replicates for small samples. For boxes or violins, define the summary and sample size. |
| Which settings trade off cost and performance? | Scatter. Name each optimization direction and mark only observed nondominated settings. |
| What do the outputs look like? | Matched examples with consistent transforms, crop and scale. Give the selection rule and include relevant failures. |
| What are the exact values? | Table with units, direction and consistent precision per column. State the tie rule, mark missing cells and restrict best-value emphasis to comparable rows. Use `booktabs` for LaTeX when allowed. |
| How does the method work? | Editable SVG or TikZ. Trace each input to its outputs, including conditions, tensor shapes where useful, training-only losses and frozen components. Mark proposed or uncertain links. |

## Generate and inspect

For a simple CSV use [plot_figure.py](scripts/plot_figure.py) with Python, matplotlib and pandas. Replace `<skill>` with the directory containing this file. Run from the project so all data and output paths stay there.

```bash
python "<skill>/scripts/plot_figure.py" bar data.csv --x method --y accuracy_pct --yerr sd_pct --ylabel "Accuracy (%)" --width 3.4 --out fig/accuracy.pdf --also png
```

- `bar` takes one row per category and optional `--series` combination. `--yerr` is a symmetric half-width in the same units. For equally weighted replicates, `--aggregate mean` explicitly averages values without error bars. For missing combinations or asymmetric intervals, use a custom plot or table.
- `line` takes one numeric x per observation per series. Use separate series for runs. `box` takes raw replicate rows. For `scatter --frontier`, the defaults are `--x-goal min --y-goal max`.
- The script exports PDF plus requested formats. Width and height are in inches. Use `--font` with an installed family for Chinese labels. For more complex figures, preserve the rendering code or editable source and record data transformations.

Inspect the rendered output at placement size. Check labels, units, glyphs, clipping, legend overlap, panel scales and alignment. Use a second cue such as shape or line style when color carries a comparison. Check plotted values, intervals, table highlights and arrows against the source. The caption should identify the setting, evidence and warranted takeaway. If rendering or inspection was unavailable, state exactly what remains unchecked.
