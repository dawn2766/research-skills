---
name: paper-figures
description: "Create or audit scientific plots, result tables, method diagrams and captions from existing data or methods. Covers ablation plots, LaTeX tables and model architectures."
metadata:
  family: research
  pipeline_stages: write
---

# Paper Figures

Preserve the requested medium, language and placement size. For an audit, locate each discrepancy by panel, cell or connector, cite the source value or relationship and suggest the smallest correction. For creation, deliver the requested asset and the source or command needed to regenerate it. A caption-only request needs no redraw.

## Establish what the figure can show

- Trace values to the supplied table, run or paper location. Match dataset, split, metric definition and direction, units, protocol, budget and aggregation before ranking. Separate incompatible comparisons. Distinguish percentage points from relative changes.
- Identify the independent unit and count. Keep paired observations together. Label the interval type and calculation (SD, SE, confidence level, bootstrap unit). Never infer significance from error-bar overlap or average reported error widths. For repeated summaries, establish what each row represents and obtain raw observations or sufficient group statistics before pooling.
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
| How does the method work? | Follow the requested editable format, such as SVG, TikZ or Mermaid. Trace each input to its outputs, including conditions, tensor shapes where useful, training-only losses and frozen components. Mark proposed or uncertain links. |

## Generate and inspect

For a simple CSV, [plot_figure.py](scripts/plot_figure.py) uses Python, matplotlib and pandas. Run from the project and replace `<skill>` with this skill's directory. Keep category IDs such as `01`, `1` and `NA` as strings. Numeric fields must be finite. Use a custom plot or table for gaps or asymmetric intervals.

```bash
python "<skill>/scripts/plot_figure.py" bar data.csv --x method --y accuracy_pct --yerr sd_pct --ylabel "Accuracy (%)" --width 3.4 --out fig/accuracy.pdf --also png
```

- `bar` needs one row per category and optional `--series` combination. `--yerr` is a symmetric half-width in the same units. Use `--aggregate mean` only for equally weighted replicates without `--yerr`.
- `line` requires unique numeric x values per series. It connects consecutive points after sorting, so check for omitted observations first. Use separate series for runs. `box` takes raw replicate rows. For `scatter --frontier`, the defaults are `--x-goal min --y-goal max`.
- The script exports PDF plus requested formats. Width and height are in inches. If the legend does not fit, adjust `--legend-cols` or labels before changing the requested size. Use `--font` with an installed family for Chinese labels. For more complex figures, preserve the rendering code or editable source and record data transformations.

Inspect the rendered output at placement size. Check labels, units, glyphs, clipping, legend overlap, panel scales and alignment. Use a second cue such as shape or line style when color carries a comparison. Check plotted values, intervals, table highlights and arrows against the source. The caption should identify the setting, evidence and warranted takeaway. If rendering or inspection was unavailable, state exactly what remains unchecked.
