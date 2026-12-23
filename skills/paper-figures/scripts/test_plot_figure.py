"""Exercise the actual plotting commands when the optional stack is installed."""
import io
import struct
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

PLOTTING = all(find_spec(name) is not None for name in ("matplotlib", "pandas"))
if PLOTTING:
    import plot_figure as plot


@unittest.skipUnless(PLOTTING, "optional matplotlib and pandas unavailable")
class TestPlots(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(plot.plt.close, "all")
        self.csv = Path(temp.name) / "data.csv"
        self.out = self.csv.with_suffix(".pdf")

    def run_plot(self, mode, csv, *extra):
        self.csv.write_text(csv, encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            plot.main([mode, str(self.csv), "--x", "x", "--y", "y", "--out", str(self.out), *extra])

    def axes(self, *args):
        with patch.object(plot, "finish") as finish:
            self.run_plot(*args)
        return finish.call_args.args[1].axes[0]

    def reject(self, *args):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
            self.run_plot(*args)
        self.assertEqual(err.exception.code, 2)
        self.assertFalse(self.out.exists())

    def test_error_bounds_and_distinct_category_ids(self):
        ax = self.axes("bar", "x,y,e\n01,1,2\n1,2,0.5\nNA,4,1\n", "--yerr", "e")
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], ["01", "1", "NA"])
        low, high = ax.get_ylim()
        self.assertLessEqual(low, -1)
        self.assertGreaterEqual(high, 5)

    def test_group_order_preserves_alignment(self):
        ax = self.axes("bar", "x,y,s\nZ,3,m\nA,5,m\nA,9,n\nZ,8,n\n", "--series", "s")
        self.assertEqual([p.get_height() for p in ax.patches], [3, 5, 8, 9])
        self.assertNotEqual(ax.patches[0].get_hatch(), ax.patches[2].get_hatch())
        self.assertEqual(ax.get_ylim()[0], 0)
        ax.figure.tight_layout()
        ax.figure.canvas.draw()
        bounds = ax.get_legend().get_window_extent()
        self.assertGreaterEqual(bounds.x0, ax.bbox.x1)
        self.assertLessEqual(bounds.x1, ax.figure.bbox.x1)
        self.reject("bar", "x,y,s\nZ,3,m\nA,5,m\nA,9,n\n", "--series", "s")

    def test_legend_preserves_literal_series_ids(self):
        csv = "x,y,s,e\n1,2,_base,0.1\n1,3,main,0.2\n"
        for mode, options in [("bar", ["--series", "s", "--yerr", "e"]),
                              ("line", ["--series", "s"]), ("scatter", ["--label", "s"])]:
            with self.subTest(mode=mode):
                ax = self.axes(mode, csv, *options)
                self.assertEqual([t.get_text() for t in ax.get_legend().get_texts()], ["_base", "main"])

    def test_clipped_legend_is_not_exported(self):
        self.reject("bar", "x,y,s\n1,2," + "W" * 60 + "\n1,3,main\n", "--series", "s")

    def test_replicates_are_never_silently_pooled(self):
        csv = "x,y,e\nA,1,0.1\nA,5,0.9\n"
        self.reject("bar", csv)
        self.reject("bar", csv, "--yerr", "e")
        self.reject("bar", csv, "--yerr", "e", "--aggregate", "mean")
        ax = self.axes("bar", csv, "--aggregate", "mean")
        self.assertEqual([p.get_height() for p in ax.patches], [3])

    def test_invalid_observations_cannot_disappear(self):
        self.reject("bar", "x,y,y\nA,1,2\n")
        self.reject("scatter", "x,y\n1,2,3\n")
        self.reject("bar", "x,y,e\nA,1,-1\n", "--yerr", "e")
        self.reject("scatter", "x,y,s\n1,1,\n", "--label", "s")
        self.reject("box", "x,y\nA,2\nA,\n")
        self.reject("line", "x,y\n1,0\n2,3\n", "--logy")
        self.reject("line", "x,y\n1,0\n1,3\n")
        for value in ("nan", "inf", "12%"):
            self.reject("scatter", f"x,y\n1,{value}\n")

    def test_numeric_sort_and_replication(self):
        ax = self.axes("line", "x,y\n1,1\n10,2\n2,3\n")
        self.assertEqual(list(ax.lines[0].get_xdata()), [1, 2, 10])
        self.assertEqual(list(ax.lines[0].get_ydata()), [1, 3, 2])
        ax = self.axes("box", "x,y\n01,1\n01,2\n1,3\nNA,4\n")
        self.assertEqual(len(ax.patches), 3)

    def test_pareto_ties_and_directions(self):
        csv = "x,y\n1,1\n1,2\n2,2\n3,3\n3,3\n"
        ax = self.axes("scatter", csv, "--frontier")
        self.assertEqual(ax.collections[-1].get_offsets().tolist(), [[1, 2], [3, 3]])
        self.assertEqual([t.get_text() for t in ax.get_legend().get_texts()], ["Pareto (min x, max y)"])
        ax = self.axes("scatter", csv, "--frontier", "--x-goal", "max", "--y-goal", "min")
        self.assertEqual(ax.collections[-1].get_offsets().tolist(), [[3, 3], [2, 2], [1, 1]])

    def test_actual_exports_and_physical_size(self):
        self.run_plot("line", "x,y\n1,3\n10,4\n2,5\n", "--also", "png", "svg",
                      "--width", "4", "--height", "2")
        self.assertTrue(self.out.read_bytes().startswith(b"%PDF"))
        self.assertIn("<svg", self.out.with_suffix(".svg").read_text(encoding="utf-8"))
        png = self.out.with_suffix(".png").read_bytes()
        self.assertEqual(struct.unpack(">II", png[16:24]), (1200, 600))


if __name__ == "__main__":
    unittest.main()
