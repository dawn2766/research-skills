#!/usr/bin/env python3
"""Publication-ready plots from CSV with one consistent style.

Subcommands
-----------
bar       One row per category and series, optional symmetric error column.
line      One row per numeric x and series (log-x/log-y available).
scatter   Scatter with optional group labels and Pareto frontier.
box       Box plot per group over replicate rows.

Every subcommand writes PDF (vector), and optionally SVG/PNG. Defaults follow
the rules in SKILL.md: colorblind-safe palette, no chartjunk, axis labels with
units, bars from zero, distinct marker+linestyle per series.

Examples
--------
python plot_figure.py bar data.csv --x method --y accuracy --yerr std \
    --ylabel "Accuracy (%)" --out fig/acc.pdf

python plot_figure.py line data.csv --x epochs --y loss --series run \
    --logy --ylabel "Training loss" --out fig/loss.pdf

python plot_figure.py scatter data.csv --x latency_ms --y accuracy \
    --label method --out fig/pareto.pdf --frontier

Run `python plot_figure.py <subcommand> --help` for every option.

Environment: python -c "import matplotlib, pandas"
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import NoReturn

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: E402
    import pandas as pd  # noqa: E402
except ModuleNotFoundError as exc:  # pragma: no cover - environment guard
    sys.exit(
        f"error: this script needs matplotlib and pandas in the same "
        f"interpreter (missing: {exc.name}). Run it with a Python that has both; "
        f"probe candidates with `python -c \"import matplotlib, pandas\"`."
    )

# Okabe-Ito: distinguishable under the common forms of color vision deficiency.
PALETTE = [
    "#0072B2", "#E69F00", "#009E73", "#CC79A7",
    "#56B4E9", "#D55E00", "#F0E442", "#000000",
]
HATCHES = ["", "//", "\\\\", "xx", "..", "++", "oo", "--", "||"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
LINESTYLES = ["-", "--", "-.", ":", (0, (5, 1)), (0, (3, 1, 1, 1))]

RCPARAMS = {
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": None,  # cropping would change the requested physical dimensions
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.titlesize": 9,
    "axes.labelsize": 8,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.35,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.fontsize": 7,
    "legend.frameon": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
}


def fail(msg: str) -> NoReturn:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def load(path: str, numeric: list[str], labels: list[str]) -> pd.DataFrame:
    if set(numeric).intersection(labels):
        fail("use separate columns for numeric measures and category labels")
    p = Path(path)
    if not p.exists():
        fail(f"CSV not found: {path}")
    try:
        # Pandas silently renames repeated headers, potentially selecting the wrong result.
        with p.open(encoding="utf-8-sig", newline="") as stream:
            header = next((row for row in csv.reader(stream) if row), [])
        if len(header) != len(set(header)):
            fail("duplicate CSV headers; use a distinct name for each measure")
        # Preserve category IDs such as 01, 1 and NA as distinct strings.
        df = pd.read_csv(p, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    except Exception as exc:  # noqa: BLE001 - surface any parse failure plainly
        fail(f"cannot parse {path} as CSV: {exc}")
    if df.empty:
        fail(f"{path} has no rows")
    if not isinstance(df.index, pd.RangeIndex):
        fail("more fields than CSV headers; check the delimiter and quoted values")
    missing = [c for c in numeric + labels if c not in df.columns]
    if missing:
        fail(f"{path} is missing column(s) {missing}; available: {list(df.columns)}")
    for col in labels:
        if df[col].str.strip().eq("").any():
            fail(f"empty label in {col!r} would hide a group")
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        invalid = ~df[col].map(math.isfinite)
        if invalid.any():
            fail(f"expected finite numbers in {col!r}, first invalid record {invalid.idxmax() + 1}")
    return df


def save(fig, out: str, extra: list[str]) -> list[str]:
    written: list[str] = []
    seen: set[Path] = set()
    base = Path(out)
    targets = [base] + [base.with_suffix(f".{ext.lstrip('.')}") for ext in extra]
    supported = fig.canvas.get_supported_filetypes()
    for tp in targets:
        if tp.suffix[1:].lower() not in supported:
            fail(f"unsupported output format for {tp}; try PDF, SVG or PNG")
    for tp in targets:
        key = tp.resolve()
        if key in seen:
            continue
        seen.add(key)
        if tp.parent and str(tp.parent):
            tp.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(tp)
        written.append(str(tp))
    return written


def add_legend(ax, handles, group, args):
    outside = args.cmd == "bar" and args.tight
    # Matplotlib can hide names starting with "_", even on explicit handles in older releases.
    legend = ax.legend(handles, [""] * len(handles), title=args.legend_title or group,
                       ncol=args.legend_cols, loc="upper left" if outside else "best",
                       bbox_to_anchor=(1, 1) if outside else None)
    for text, handle in zip(legend.get_texts(), handles):
        text.set_text(handle.get_label())


def cmd_bar(args: argparse.Namespace) -> None:
    series = args.series if args.series != args.x else None
    keys = [args.x] + ([series] if series else [])
    df = load(args.csv, [args.y] + ([args.yerr] if args.yerr else []), keys)
    if args.yerr and (df[args.yerr] < 0).any():
        fail("--yerr must contain nonnegative half-widths")
    if args.aggregate:
        if args.yerr:
            fail("cannot average error bars; compute one estimate and interval per group first")
        df = df.groupby(keys, sort=False, as_index=False)[args.y].mean()
    elif df.duplicated(keys).any():
        fail(f"duplicate bars for {keys}; summarize replicates first or use --aggregate mean without --yerr")

    categories = df[args.x].unique()
    groups = df.groupby(series, sort=False) if series else [(None, df)]
    n = len(groups)
    if len(df) != n * len(categories):
        fail("missing category/series pairs could resemble zero bars; mark missing cells in a table or custom plot")
    fig, ax = plt.subplots(figsize=(args.width, args.height))
    bars = []
    w = 0.8 / n
    for i, (name, group) in enumerate(groups):
        rows = group.set_index(args.x).loc[categories]
        offsets = [x + (i - (n - 1) / 2) * w for x in range(len(categories))]
        bar = ax.bar(offsets, rows[args.y], width=w * 0.9 if series else 0.6,
                     yerr=rows[args.yerr] if args.yerr else None, capsize=2,
                     label=name, color=PALETTE[i % len(PALETTE)],
                     hatch=HATCHES[i % len(HATCHES)], edgecolor="black", linewidth=0.5,
                     error_kw={"elinewidth": 0.6, "capthick": 0.6})
        bars.append(bar)
    # Matplotlib anchors bars at zero and includes the full uncertainty range.
    # Clamping limits to the sign of the means would cut intervals crossing zero.
    ax.set_xticks(range(len(categories)))
    ax.set_xticklabels(categories, rotation=args.rotate)
    if series:
        add_legend(ax, bars, series, args)
    ax.set_xlabel(args.xlabel or "")
    ax.set_ylabel(args.ylabel or args.y)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def cmd_line(args: argparse.Namespace) -> None:
    series = [args.series] if args.series else []
    df = load(args.csv, [args.x, args.y], series)
    if df.duplicated([args.x] + series).any():
        fail("duplicate x values in a line; use --series per run or summarize replicates first")
    for flag, col in [(args.logx, args.x), (args.logy, args.y)]:
        if flag and (df[col] <= 0).any():
            fail(f"log scale requires positive values in {col!r}")
    fig, ax = plt.subplots(figsize=(args.width, args.height))
    groups = df.groupby(args.series, sort=False) if args.series else [(None, df)]
    for i, (gname, g) in enumerate(groups):
        g = g.sort_values(args.x)
        kw = {"label": str(gname) if gname is not None else None,
              "color": PALETTE[i % len(PALETTE)],
              "marker": MARKERS[i % len(MARKERS)],
              "linestyle": LINESTYLES[i % len(LINESTYLES)],
              "markersize": 3.2, "linewidth": 1.0}
        ax.plot(g[args.x], g[args.y], **kw)
    if args.logx:
        ax.set_xscale("log")
    if args.logy:
        ax.set_yscale("log")
    ax.set_xlabel(args.xlabel or args.x)
    ax.set_ylabel(args.ylabel or args.y)
    if args.series:
        add_legend(ax, ax.lines, args.series, args)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def cmd_scatter(args: argparse.Namespace) -> None:
    df = load(args.csv, [args.x, args.y], [args.label] if args.label else [])
    fig, ax = plt.subplots(figsize=(args.width, args.height))
    if args.label:
        for i, (gname, g) in enumerate(df.groupby(args.label, sort=False)):
            ax.scatter(g[args.x], g[args.y], label=str(gname),
                       color=PALETTE[i % len(PALETTE)],
                       marker=MARKERS[i % len(MARKERS)],
                       s=22, edgecolor="black", linewidth=0.4, zorder=3)
    else:
        ax.scatter(df[args.x], df[args.y], color=PALETTE[0], s=22,
                   edgecolor="black", linewidth=0.4, zorder=3)
    if args.frontier:
        # Sort best x first, breaking x ties by best y. A point must then
        # strictly improve y to escape domination by an earlier point.
        x_order = 1 if args.x_goal == "min" else -1
        y_score = 1 if args.y_goal == "max" else -1
        pts = sorted(zip(df[args.x], df[args.y]),
                     key=lambda p: (x_order * p[0], -y_score * p[1]))
        fx, fy, best = [], [], float("-inf")
        for x, y in pts:
            if y_score * y > best:
                best = y_score * y
                fx.append(x)
                fy.append(y)
        ax.scatter(fx, fy, facecolors="none", edgecolors="black", linewidths=0.7,
                   s=60, label=f"Pareto ({args.x_goal} x, {args.y_goal} y)", zorder=4)
    if args.label or args.frontier:
        handles = ax.collections if args.label else ax.collections[-1:]
        add_legend(ax, handles, args.label, args)
    ax.set_xlabel(args.xlabel or args.x)
    ax.set_ylabel(args.ylabel or args.y)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def cmd_box(args: argparse.Namespace) -> None:
    df = load(args.csv, [args.y], [args.x])
    fig, ax = plt.subplots(figsize=(args.width, args.height))
    groups = df[args.x].unique()
    data = [df.loc[df[args.x] == g, args.y].values for g in groups]
    bp = ax.boxplot(data, patch_artist=True, widths=0.5,
                    medianprops={"color": "black", "linewidth": 0.8},
                    boxprops={"linewidth": 0.6},
                    whiskerprops={"linewidth": 0.6},
                    capprops={"linewidth": 0.6},
                    flierprops={"markersize": 2.5})
    for patch, color in zip(bp["boxes"], PALETTE * len(groups)):
        patch.set_facecolor(color)
        patch.set_alpha(0.55)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels(groups, rotation=args.rotate)
    ax.set_xlabel(args.xlabel or args.x)
    ax.set_ylabel(args.ylabel or args.y)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def finish(args: argparse.Namespace, fig) -> None:
    if args.tight:
        fig.tight_layout()
    legend = fig.axes[0].get_legend()
    if legend is not None:
        bounds = legend.get_window_extent()
        if not all(fig.bbox.contains(x, y) for x, y in bounds.get_points()):
            fail("legend exceeds figure bounds. Increase --width or --height, adjust --legend-cols or shorten labels")
    extra = args.also or []
    if Path(args.out).suffix.lower() != ".pdf":
        extra = sorted(set(extra + ["pdf"]))
    written = save(fig, args.out, extra)
    plt.close(fig)
    print("wrote " + ", ".join(written))


def main(argv: list[str] | None = None) -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(
        description="Publication-ready plots from CSV with one consistent style.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("csv", help="input CSV (first row is the header)")
        sp.add_argument("--out", default="figure.pdf", help="output path; PDF is the default format")
        sp.add_argument("--also", nargs="*", default=None, help="extra formats, e.g. --also png svg")
        sp.add_argument("--xlabel", default=None)
        sp.add_argument("--ylabel", default=None)
        sp.add_argument("--title", default=None)
        sp.add_argument("--font", help="installed font family for all labels, e.g. Microsoft YaHei")
        sp.add_argument("--width", type=float, default=3.4, help="inches (default single column)")
        sp.add_argument("--height", type=float, default=2.4, help="inches")
        sp.add_argument("--rotate", type=float, default=0, help="x tick label rotation")
        sp.add_argument("--legend-title", default=None)
        sp.add_argument("--legend-cols", type=int, default=1)
        sp.add_argument("--tight", action=argparse.BooleanOptionalAction, default=True,
                        help="tighten the layout with fig.tight_layout() (default: on)")

    b = sub.add_parser("bar", help="grouped bars, zero baseline, optional error bars")
    common(b)
    b.add_argument("--x", required=True, help="category column")
    b.add_argument("--y", required=True, help="value column")
    b.add_argument("--series", default=None, help="group column; omit for one bar per category")
    b.add_argument("--err", "--yerr", dest="yerr", default=None, help="nonnegative symmetric error half-width")
    b.add_argument("--aggregate", choices=["mean"], help="explicitly average rows per bar (incompatible with --yerr)")
    b.set_defaults(func=cmd_bar)

    ln = sub.add_parser("line", help="line chart over one axis variable")
    common(ln)
    ln.add_argument("--x", required=True)
    ln.add_argument("--y", required=True)
    ln.add_argument("--series", default=None)
    ln.add_argument("--logx", action="store_true")
    ln.add_argument("--logy", action="store_true")
    ln.set_defaults(func=cmd_line)

    s = sub.add_parser("scatter", help="scatter, optionally with a Pareto frontier")
    common(s)
    s.add_argument("--x", required=True)
    s.add_argument("--y", required=True)
    s.add_argument("--label", default=None, help="column that names each point group")
    s.add_argument("--frontier", action="store_true", help="circle observed Pareto points (default min x, max y)")
    s.add_argument("--x-goal", choices=["min", "max"], default="min")
    s.add_argument("--y-goal", choices=["min", "max"], default="max")
    s.set_defaults(func=cmd_scatter)

    bx = sub.add_parser("box", help="box plot per group over raw replicate rows")
    common(bx)
    bx.add_argument("--x", required=True)
    bx.add_argument("--y", required=True)
    bx.set_defaults(func=cmd_box)

    args = p.parse_args(argv)
    if not Path(args.out).suffix:
        args.out += ".pdf"
    if any(not math.isfinite(v) or v <= 0 for v in [args.width, args.height, args.legend_cols]):
        fail("width, height and legend columns must be positive and finite")
    with plt.rc_context(RCPARAMS):
        if args.font:
            if args.font not in {f.name for f in matplotlib.font_manager.fontManager.ttflist}:
                fail(f"font family unavailable: {args.font}")
            plt.rcParams["font.family"] = args.font
        args.func(args)


if __name__ == "__main__":
    main()
