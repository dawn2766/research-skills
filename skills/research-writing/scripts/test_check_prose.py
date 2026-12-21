#!/usr/bin/env python3
"""Tests for check_prose.py. Run: python test_check_prose.py"""

import importlib.util
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "check_prose", Path(__file__).with_name("check_prose.py"))
check_prose = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_prose)


def codes(text, limit=None):
    return [i["code"] for i in check_prose.inspect(text, limit)["issues"]]


def sev(text, severity, limit=None):
    return [i for i in check_prose.inspect(text, limit)["issues"]
            if i["severity"] == severity]


class TestDefensivePatterns(unittest.TestCase):
    def test_imagined_reviewer(self):
        self.assertIn("defensive/imagined_reviewer",
                      codes("To address reviewer concerns, we add an ablation."))

    def test_imagined_reviewer_chinese(self):
        self.assertIn("defensive/imagined_reviewer",
                      codes("为了避免审稿人质疑，我们增加消融实验。"))

    def test_denial_led_scope(self):
        self.assertIn("defensive/denial_led_scope",
                      codes("We do not claim to solve the general problem."))

    def test_stacked_hedging(self):
        self.assertIn("defensive/stacked_hedging",
                      codes("These results may potentially suggest a trend."))

    def test_empty_assurance(self):
        self.assertIn("defensive/empty_assurance",
                      codes("We carefully ensure fairness and rigor."))

    def test_apologetic(self):
        self.assertIn("defensive/apologetic_framing",
                      codes("Although merely a simple extension, it is useful."))

    def test_opening_filler(self):
        self.assertIn("opening_filler",
                      codes("It is important to note that X holds."))

    def test_opening_filler_chinese(self):
        self.assertIn("opening_filler", codes("需要强调的是，该方法有效。"))


class TestNoFalsePositives(unittest.TestCase):
    """Legitimate scientific language must not be reported as a warning."""

    def test_calibrated_uncertainty_kept(self):
        self.assertEqual([], sev("The method may generalize to nearby scenes.", "warning"))

    def test_negation_kept(self):
        self.assertEqual([], [i for i in sev("We do not evaluate outdoor scenes.", "warning")
                              if i["code"] == "defensive/denial_led_scope"])

    def test_technical_terms_not_warned(self):
        text = "We optimize a robust objective over a multimodal loss landscape."
        self.assertEqual([], [i for i in sev(text, "advisory")
                              if "robust" in json_str(i) or "landscape" in json_str(i)])

    def test_real_contrast_kept(self):
        text = ("Unlike the fixed-budget baseline, the proposed policy stops "
                "retrieval when candidates agree.")
        self.assertNotIn("repeated_contrast", codes(text))

    def test_scope_limit_kept(self):
        self.assertEqual([], sev("Results hold only for indoor scenes.", "warning"))

    def test_single_semicolon_ok(self):
        self.assertNotIn("semicolon_cluster",
                         codes("The tracker keeps one state; older states are dropped."))

    def test_defined_label_ok(self):
        self.assertNotIn("capability_label_cluster",
                         codes("The framework is verifiable under Assumption 2."))


class TestMasking(unittest.TestCase):
    def test_inequalities_do_not_hide_prose(self):
        text = "p < 0.05.\nIt is important to note that x > 3."
        hits = sev(text, "warning")
        self.assertEqual([(i["code"], i["line"]) for i in hits], [("opening_filler", 2)])
        self.assertIn("opening_filler", codes("x<y. It is important to note that y>z."))

    def test_markup_keeps_visible_text(self):
        text = ('<span title="It is important to note that X">Visible</span>\n'
                '<!-- It is important to note that X -->\n'
                '<b>It is important to note that X.</b>')
        self.assertEqual([i["line"] for i in sev(text, "warning")], [3])

    def test_verbatim_ignored(self):
        text = "\\begin{verbatim}\nIt is important to note that\n\\end{verbatim}"
        self.assertNotIn("opening_filler", codes(text))

    def test_equation_ignored(self):
        text = ("\\begin{equation}\ny=x \\quad \\text{it is important to note that}\n"
                "\\end{equation}")
        self.assertNotIn("opening_filler", codes(text))

    def test_inline_math_ignored(self):
        self.assertNotIn("opening_filler",
                         codes("Let $S$ be the state. It is fine."))

    def test_tex_comment_ignored(self):
        self.assertNotIn("opening_filler",
                         codes("% It is important to note that this is a comment\nText."))

    def test_percent_value_preserved(self):
        # Unescaped 12.5% must not mask the rest of the line as a TeX comment.
        self.assertIn("opening_filler",
                      codes("Accuracy rises 12.5%, and it is important to note that X holds."))

    def test_spaced_percent_preserves_prose(self):
        for gap in (" ", "\u00a0", "\u202f"):
            self.assertIn("opening_filler", codes(f"准确率为 95{gap}%。值得注意的是，结果有变化。"))

    def test_markdown_and_tex_comments(self):
        import subprocess
        import tempfile
        text = "A 95% It is worth noting that this is a comment.\n" \
               "A 95\\% It is worth noting that this is visible.\n"
        with tempfile.TemporaryDirectory() as tmp:
            for suffix, lines in ((".tex", [2]), (".md", [1, 2])):
                path = Path(tmp) / ("paper" + suffix)
                path.write_text(text, encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, check_prose.__file__, str(path), "--format", "json"],
                    encoding="utf-8", capture_output=True, check=True)
                import json
                self.assertEqual([i["line"] for i in json.loads(result.stdout)["issues"]], lines)

    def test_code_fence_ignored(self):
        text = "```\nIt is important to note that\n```"
        self.assertNotIn("opening_filler", codes(text))

    def test_citation_key_ignored(self):
        self.assertEqual([], sev("Prior work \\cite{important-note} studies this.", "warning"))

    def test_raw_url_ignored(self):
        url = "https:" + "//example.org/delve/in-the-realm-of"
        text = f"See {url} for details."
        self.assertNotIn("overused_vocabulary", codes(text))
        self.assertNotIn("opening_filler", codes(text))

    def test_unclosed_curly_quote_does_not_span_lines(self):
        text = "He wrote \u201cunclosed quote\nIt is important to note that X holds.\u201d"
        self.assertIn("opening_filler", codes(text))


class TestAdvisories(unittest.TestCase):
    def test_ordinal_template(self):
        self.assertIn("ordinal_template",
                      codes("First, we encode. Second, we train. Third, we evaluate."))

    def test_soft_filler_is_advisory_not_warning(self):
        hits = sev("In order to compare, we match the budget.", "advisory")
        self.assertIn("soft_filler", [i["code"] for i in hits])

    def test_overused_vocabulary_advisory(self):
        self.assertIn("overused_vocabulary",
                      codes("We delve into a tapestry of ideas."))

    def test_no_duplicate_per_hit_noise(self):
        # Warnings are reported per occurrence.
        text = "It is important to note that " * 4 + "done."
        hits = [i for i in check_prose.inspect(text, None)["issues"]
                if i["code"] == "opening_filler"]
        self.assertEqual(4, len(hits))

    def test_chinese_semicolon_cluster(self):
        text = "甲；乙；丙；丁。" + "测试文本" * 50
        self.assertIn("semicolon_cluster", codes(text))


class TestExitAndLimits(unittest.TestCase):
    def test_clean_text_no_issues(self):
        r = check_prose.inspect("The model predicts depth from posed images.", None)
        self.assertEqual(0, len(r["issues"]))

    def test_em_dash_limit_error(self):
        r = check_prose.inspect("A \u2014 B \u2014 C", 1)
        self.assertEqual(1, r["counts"]["error"])

    def test_em_dash_no_default_limit(self):
        self.assertEqual(0, check_prose.inspect("A \u2014 B \u2014 C", None)["counts"]["error"])

    def test_em_dash_off(self):
        self.assertEqual(0, check_prose.inspect("A \u2014 B", "off")["counts"]["error"])

    def test_strict_exit_code(self):
        import subprocess
        script = Path(__file__).with_name("check_prose.py")
        p = subprocess.run([sys.executable, str(script), "-", "--strict", "--quiet"],
                           input="It is worth noting that X.", text=True,
                           capture_output=True)
        self.assertEqual(2, p.returncode)

    def test_clean_exit_zero(self):
        import subprocess
        script = Path(__file__).with_name("check_prose.py")
        p = subprocess.run([sys.executable, str(script), "-", "--strict", "--quiet"],
                           input="The model predicts depth.", text=True,
                           capture_output=True)
        self.assertEqual(0, p.returncode)

    def test_render_line_one(self):
        out = check_prose.render(check_prose.inspect("It is important to note that X holds.", None))
        self.assertIn("opening_filler line 1", out)

    def test_render_document_level(self):
        res = check_prose.inspect("We delve into this problem.", None)
        self.assertEqual(0, res["issues"][0]["line"])
        self.assertIn("overused_vocabulary document", check_prose.render(res))

    def test_format_json(self):
        import json
        from subprocess import run as run_cmd
        script = Path(__file__).with_name("check_prose.py")
        p = run_cmd([sys.executable, str(script), "-", "--format", "json"],
                    input="需要强调的是，方法有效。", text=True, encoding="utf-8",
                    capture_output=True)
        self.assertEqual(0, p.returncode)
        data = json.loads(p.stdout)
        self.assertEqual(["opening_filler"], [i["code"] for i in data["issues"]])


def json_str(obj):
    import json
    return json.dumps(obj, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main(verbosity=1)
