#!/usr/bin/env python3
"""Publication-ready plots from CSV with one consistent style.

Subcommands
-----------
bar       Grouped bars with optional error columns (bars start at zero).
line      Line chart over one axis variable (log-x/log-y available).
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

Environment: this script needs matplotlib and pandas in ONE interpreter.
That is not always the interpreter the agent defaults to (a runtime-bundled
Python often lacks matplotlib), so pick by capability rather than by habit:
check `python -c "import matplotlib"` for the candidate interpreter before use.
The script reports a clear error instead of an import traceback when the chosen
interpreter cannot plot.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: E402
    import pandas as pd  # noqa: E402
except ModuleNotFoundError as exc:  # pragma: no cover - environment guard
    sys.exit(
        f"error: this script needs matplotlib and pandas in the same "
        f"interpreter (missing: {exc.name}). Run it with a Python that has both; "
        f"probe candidates first with "
        f"`python -c \"import matplotlib, pandas\"`. If none has them, report that "
        f"plotting is unavailable rather than substituting a lower-quality path."
    )

# Okabe-Ito: distinguishable under the common forms of color vision deficiency.
PALETTE = [
    "#0072B2", "#E69F00", "#009E73", "#CC79A7",
    "#56B4E9", "#D55E00", "#F0E442", "#000000",
]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
LINESTYLES = ["-", "--", "-.", ":", (0, (5, 1)), (0, (3, 1, 1, 1))]

RCPARAMS = {
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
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


def fail(msg: str) -> "NoReturn":  # type: ignore[name-defined]
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def load(path: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        fail(f"CSV not found: {path}")
    try:
        df = pd.read_csv(p, encoding="utf-8-sig")
    except Exception as exc:  # noqa: BLE001 - surface any parse failure plainly
        fail(f"cannot parse {path} as CSV: {exc}")
    if df.empty:
        fail(f"{path} has no rows")
    return df


def require(df: pd.DataFrame, cols: list[str], path: str) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        fail(f"{path} is missing column(s) {missing}; available: {list(df.columns)}")


def save(fig, out: str, extra: list[str]) -> list[str]:
    written: list[str] = []
    seen: set[Path] = set()
    base = Path(out)
    targets = [base] + [base.with_suffix(f".{ext.lstrip('.')}") for ext in extra]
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


def cmd_bar(args: argparse.Namespace) -> None:
    df = load(args.csv)
    require(df, [args.x, args.y], args.csv)
    series_col = args.series or args.x
    yerr_col = args.yerr or ""

    if series_col == args.x:
        key = df[args.x].astype(str)
        means = df.groupby(key, sort=False)[args.y].mean()
        ordered = list(means.index)
        heights = [float(v) for v in means.values]
        errs = None
        if yerr_col:
            require(df, [yerr_col], args.csv)
            e_means = df.groupby(key, sort=False)[yerr_col].mean().reindex(ordered)
            errs = [float(v) for v in e_means.values]
        fig, ax = plt.subplots(figsize=(args.width, args.height))
        ax.bar(ordered, heights, yerr=errs, capsize=2, width=0.6,
               color=PALETTE[0], edgecolor="black", linewidth=0.5,
               error_kw={"elinewidth": 0.6, "capthick": 0.6})
        ax.set_xticks(range(len(ordered)))
        ax.set_xticklabels(ordered, rotation=args.rotate)
        y_clean = pd.Series(heights).dropna()
    else:
        require(df, [series_col], args.csv)
        pivot_err = None
        if yerr_col:
            require(df, [yerr_col], args.csv)
            pivot_err = df.pivot_table(index=args.x, columns=series_col, values=yerr_col, aggfunc="mean")
        piv = df.pivot_table(index=args.x, columns=series_col, values=args.y, aggfunc="mean")
        fig, ax = plt.subplots(figsize=(args.width, args.height))
        n = len(piv.columns)
        idx = range(len(piv.index))
        w = 0.8 / max(n, 1)
        for i, colname in enumerate(piv.columns):
            offs = [x + (i - (n - 1) / 2) * w for x in idx]
            errs = pivot_err[colname].reindex(piv.index).values if pivot_err is not None else None
            ax.bar(offs, piv[colname].values, width=w * 0.9, yerr=errs, capsize=2,
                   label=str(colname), color=PALETTE[i % len(PALETTE)],
                   edgecolor="black", linewidth=0.5,
                   error_kw={"elinewidth": 0.6, "capthick": 0.6})
        ax.set_xticks(list(idx))
        ax.set_xticklabels([str(v) for v in piv.index], rotation=args.rotate)
        ax.legend(title=args.legend_title or None, ncol=min(n, 4))
        y_clean = pd.Series(piv.to_numpy().ravel()).dropna()

    ax.set_xlabel(args.xlabel or "")
    ax.set_ylabel(args.ylabel or args.y)
    if not y_clean.empty:
        if y_clean.min() >= 0:
            ax.set_ylim(bottom=0)
        elif y_clean.max() <= 0:
            ax.set_ylim(top=0)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def cmd_line(args: argparse.Namespace) -> None:
    df = load(args.csv)
    cols = [args.x, args.y] + ([args.series] if args.series else [])
    require(df, cols, args.csv)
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
        ax.legend(title=args.legend_title or args.series, ncol=args.legend_cols)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def cmd_scatter(args: argparse.Namespace) -> None:
    df = load(args.csv)
    cols = [args.x, args.y] + ([args.label] if args.label else [])
    require(df, cols, args.csv)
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
        valid = df[[args.x, args.y]].dropna()
        pts = sorted(zip(valid[args.x], valid[args.y]), key=lambda p: (p[0], -p[1]))
        fx, fy, best = [], [], float("-inf")
        for x, y in pts:
            if y > best:
                best = y
                fx.append(x)
                fy.append(y)
        ax.plot(fx, fy, color="black", linewidth=0.7, linestyle="--",
                label="Pareto frontier", zorder=2)
    if args.label or args.frontier:
        legend_title = (args.legend_title or args.label) if args.label else args.legend_title
        ax.legend(title=legend_title, ncol=args.legend_cols)
    ax.set_xlabel(args.xlabel or args.x)
    ax.set_ylabel(args.ylabel or args.y)
    if args.title:
        ax.set_title(args.title)
    finish(args, fig)


def cmd_box(args: argparse.Namespace) -> None:
    df = load(args.csv)
    require(df, [args.x, args.y], args.csv)
    fig, ax = plt.subplots(figsize=(args.width, args.height))
    groups = list(dict.fromkeys(df[args.x].astype(str)))
    data = [df.loc[df[args.x].astype(str) == g, args.y].dropna().values for g in groups]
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
    extra = [e for e in (args.also or [])]
    if "pdf" not in Path(args.out).suffix.lower():
        extra = sorted(set(extra + ["pdf"]))
    written = save(fig, args.out, extra)
    plt.close(fig)
    print("wrote " + ", ".join(written))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    plt.rcParams.update(RCPARAMS)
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
    b.add_argument("--err", "--yerr", dest="yerr", default=None, help="error/uncertainty column")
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
    s.add_argument("--frontier", action="store_true", help="mark the upper-left Pareto frontier")
    s.set_defaults(func=cmd_scatter)

    bx = sub.add_parser("box", help="box plot per group over raw replicate rows")
    common(bx)
    bx.add_argument("--x", required=True)
    bx.add_argument("--y", required=True)
    bx.set_defaults(func=cmd_box)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
