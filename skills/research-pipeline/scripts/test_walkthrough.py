#!/usr/bin/env python3
"""End-to-end walkthrough of one complete research arc, run as a test.

This is the scenario the skill is written for: a hypothesis whose
pre-registered prediction FAILS, the reviewer catching the spin, the author
going back and narrowing the claim, then submitting the narrowed version.

    python -X utf8 scripts/test_walkthrough.py

Every step asserts on the ledger, so the scenario also documents what the
tooling actually enforces. If a guard is ever loosened, this test fails.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "research_state.py"


def cli(project, *args, expect=0):
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(STATE), *args, str(project)],
        capture_output=True, text=True, encoding="utf-8")
    if expect is not None and proc.returncode != expect:
        raise AssertionError(
            f"{args} exited {proc.returncode}, expected {expect}\n"
            f"out: {proc.stdout}\nem: {proc.stderr}")
    return proc


def cli_nodir(*args, expect=0):
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(STATE), *args],
        capture_output=True, text=True, encoding="utf-8")
    if expect is not None and proc.returncode != expect:
        raise AssertionError(f"{args} exited {proc.returncode}\nout: {proc.stdout}\nem: {proc.stderr}")
    return proc


class TestResearchArc(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.p = Path(self._tmp.name) / "arc"
        cli_nodir(
            "init", str(self.p),
            "--question", "长视频生成在 >10s 段落上时序一致性崩塌",
            "--falsifier", "长短段一致性差的 95% CI 全落在 ±1 个百分点内",
            "--scope", "长视频生成 2024-2026")

    def tearDown(self):
        self._tmp.cleanup()

    def ledger(self):
        return json.loads((self.p / "research.json").read_text(encoding="utf-8"))

    # -- the arc ---------------------------------------------------------

    def to_gap(self):
        p = self.p
        cli(p, "advance", "--to", "question")
        cli(p, "prior", "--work", "CogVideoX-2024", "--relation", "background",
            "--locator", "10.48550/arXiv.2408.06072")
        cli(p, "prior", "--work", "VideoCrafter2-2024", "--relation", "competitor",
            "--locator", "10.48550/arXiv.2402.01391")
        cli(p, "prior", "--work", "Self-Forcing-2025", "--relation", "closest",
            "--locator", "10.48550/arXiv.2506.08009")
        cli(p, "advance", "--to", "prior_art")
        cli(p, "advance", "--to", "gap")

    def to_design(self):
        p = self.p
        self.to_gap()
        cli(p, "gap",
            "--text", "所查两篇模拟文献未在匹配协议下报告 >10s 段的时序一致性衰减曲线",
            "--status", "verified", "--basis", "Self-Forcing-2025 §4.2 只报告 5s")
        cli(p, "advance", "--to", "hypothesis")
        cli(p, "hyp",
            "--mechanism", "现有 RoPE 在训练长度外推时相位混叠，注意力退化为近似均匀",
            "--prediction", ">10s 段注意力熵与长度强正相关，换可外推编码后崩塌消失",
            "--falsifier", ">10s 段注意力熵与 <=5s 无差异，或换编码后崩塌依旧")
        cli(p, "advance", "--to", "design")
        cli(p, "prereg", "add", "--id", "P1",
            "--prediction", "换用 NTK-aware 外推后 >10s 段 subject consistency 提升 ≥5 个百分点",
            "--decision-rule", "以百分点计，配对 bootstrap 95% CI 下限≥5 支持，上限<5 反驳，否则不确定")
        cli(p, "prereg", "add", "--id", "P2", "--prediction", "注意力熵与长度强正相关",
            "--decision-rule", "supported 当熵的 Spearman rho>0.8")
        cli(p, "baseline", "--name", "Self-Forcing-2025", "--locator", "10.48550/arXiv.2506.08009")
        cli(p, "protocol", "--data", "VBench-Long + 自建 >10s 集",
            "--split", "held-out 50 clips", "--metric", "subject consistency", "--runs", "3")

    def to_red_team(self):
        p = self.p
        self.to_design()
        cli(p, "advance", "--to", "pilot")
        cli(p, "run", "--phase", "pilot",
            "--command", "python eval_attn_entropy.py --lengths 2,5,10,20",
            "--outcome", "匹配子集上复现长段衰减", "--verdict", "keep")
        cli(p, "advance", "--to", "run")
        cli(p, "run", "--phase", "full", "--command", "python eval_vbench_long.py --runs 3",
            "--seed", "0", "--config", "configs/long10s.yaml",
            "--outcome", ">10s 0.82 vs <=5s 0.91; 熵 rho=0.91")
        cli(p, "advance", "--to", "analysis")
        cli(p, "claim", "add", "--id", "C1", "--text", "NTK-aware 外推使长段一致性提高至少 5 个百分点",
            "--asserted")
        cli(p, "claim", "set", "--id", "C1", "--status", "tested",
            "--evidence", "analysis/entropy_curve.png:1")
        cli(p, "advance", "--to", "claim")
        cli(p, "prereg", "compare", "--id", "P2", "--observed", "rho=0.91", "--matched", "yes")
        # The claim gate refuses to leave while an asserted claim is unadjudicated.
        # The first pass adjudicates it `supported` -- the spin the reviewer then
        # catches, and the reason the arc has to go back.
        cli(p, "claim", "set", "--id", "C1", "--status", "supported",
            "--evidence", "analysis/entropy_curve.png:1")
        cli(p, "advance", "--to", "write")
        cli(p, "artifact", "--path", "draft/paper.md", "--kind", "draft")
        cli(p, "advance", "--to", "red_team")

    # -- tests -----------------------------------------------------------

    def test_full_arc_with_failed_prediction(self):
        p = self.p
        self.to_design()
        self.assertEqual(self.ledger()["stage"], "design")

        # The pilot is the cheap killing test, not a plumbing check.
        cli(p, "advance", "--to", "pilot")
        cli(p, "run", "--phase", "pilot", "--command", "python eval_attn_entropy.py",
            "--outcome", "匹配子集上复现长段衰减", "--verdict", "keep")
        cli(p, "advance", "--to", "run")
        cli(p, "run", "--phase", "full", "--command", "python eval_vbench_long.py",
            "--seed", "0", "--outcome", ">10s 0.82 vs 0.91")
        cli(p, "advance", "--to", "analysis")

        cli(p, "claim", "add", "--id", "C1", "--text", "NTK-aware 外推使长段一致性提高至少 5 个百分点", "--asserted")
        cli(p, "claim", "set", "--id", "C1", "--status", "tested",
            "--evidence", "analysis/entropy.png:1")
        cli(p, "advance", "--to", "claim")
        cli(p, "claim", "set", "--id", "C1", "--status", "supported",
            "--evidence", "analysis/entropy.png:1")

        # P2 is an association. P1 tests the intervention and fails.
        cli(p, "prereg", "compare", "--id", "P2", "--observed", "rho=0.91", "--matched", "yes")
        proc = cli(p, "prereg", "compare", "--id", "P1",
                   "--observed", "+2.1 pp, CI [-0.8,4.9]", "--matched", "no")
        self.assertIn("prediction failed", proc.stdout)
        self.assertIn("record what it rules out", proc.stdout)

        prereg = {x["id"]: x for x in self.ledger()["prereg"]}
        self.assertEqual(prereg["P1"]["matched"], "no")

        # The reviewer catches the draft claiming support for the failed prediction.
        cli(p, "advance", "--to", "write")
        cli(p, "artifact", "--path", "draft/paper.md", "--kind", "draft")
        cli(p, "advance", "--to", "red_team")
        cli(p, "review", "--round", "1", "--blocking", "2", "--major", "4")
        proc = cli(p, "advance", "--to", "submit", expect=1)
        self.assertIn("blocking", proc.stdout)

        # The honest repair: the intervention claim is contradicted; a narrower
        # claim survives. This is a known back-edge from red_team.
        proc = cli(p, "back", "--to", "claim",
                   "--reason", "P1 未达预注册决策规则，不能按 supported 断言")
        self.assertIn("known re-entry", proc.stdout)
        self.assertIn("claim does not survive", proc.stdout)

        cli(p, "claim", "set", "--id", "C1", "--status", "contradicted",
            "--evidence", "analysis/P1_report.md:1")
        cli(p, "claim", "add", "--id", "C2",
            "--text", "本设置下注意力熵与视频长度正相关，因果机制未确定", "--asserted")
        cli(p, "claim", "set", "--id", "C2", "--status", "scope_limited",
            "--evidence", "analysis/P1_report.md:5")

        # A contradicted claim may still be asserted: the paper is the negative result.
        claims = {c["id"]: c for c in self.ledger()["claims"]}
        self.assertEqual(claims["C1"]["status"], "contradicted")
        self.assertTrue(claims["C1"]["asserted"])

        cli(p, "advance", "--to", "write")
        cli(p, "advance", "--to", "red_team", expect=1)
        cli(p, "artifact", "--path", "draft/paper.md", "--kind", "draft", "--note", "revised")
        cli(p, "advance", "--to", "red_team")
        cli(p, "review", "--round", "2", "--blocking", "1", "--major", "2")
        cli(p, "review", "--action", "resolve", "--round", "2", "--blocking", "1")
        cli(p, "advance", "--to", "submit")
        cli(p, "venue", "--name", "NeurIPS 2027", "--year", "2027", "--track", "main",
            "--source", "https://neurips.cc/Conferences/2027/CallForPapers",
            "--checked", "2026-11-28")
        for item in ("page limit", "anonymity", "limitations section"):
            cli(p, "checklist", "--item", item, "--status", "pass", "--evidence", "draft:1")

        state = self.ledger()
        self.assertEqual(state["stage"], "submit")
        self.assertEqual(cli(p, "check").stdout.splitlines()[0][:10], "consistent")
        hist = state["history"]
        self.assertTrue(any(h["gate"] == "back" for h in hist))
        self.assertTrue(any(h["gate"] == "fail" for h in hist) is False)

    def test_unresolved_review_blocks_submit(self):
        self.to_red_team()
        cli(self.p, "review", "--round", "1", "--blocking", "2")
        proc = cli(self.p, "advance", "--to", "submit", expect=1)
        self.assertIn("no unresolved blocking finding", proc.stdout)

    def test_draft_cannot_skip_claim_adjudication(self):
        """A claim asserted but never adjudicated blocks leaving `claim`."""
        p = self.p
        self.to_design()
        cli(p, "advance", "--to", "pilot")
        cli(p, "run", "--phase", "pilot", "--command", "c", "--outcome", "o", "--verdict", "keep")
        cli(p, "advance", "--to", "run")
        cli(p, "run", "--phase", "full", "--command", "c", "--seed", "0", "--outcome", "o")
        cli(p, "advance", "--to", "analysis")
        cli(p, "claim", "add", "--id", "C1", "--text", "unproven", "--asserted")
        cli(p, "claim", "set", "--id", "C1", "--status", "tested", "--evidence", "e:1")
        cli(p, "advance", "--to", "claim")
        proc = cli(p, "advance", "--to", "write", expect=1)
        self.assertIn("unadjudicated", proc.stdout)

    def test_write_gate_warns_on_uncompared_prediction(self):
        p = self.p
        self.to_design()
        cli(p, "advance", "--to", "pilot")
        cli(p, "run", "--phase", "pilot", "--command", "c", "--outcome", "o", "--verdict", "keep")
        cli(p, "advance", "--to", "run")
        cli(p, "run", "--phase", "full", "--command", "c", "--seed", "0", "--outcome", "o")
        cli(p, "advance", "--to", "analysis")
        cli(p, "claim", "add", "--id", "C1", "--text", "t")
        cli(p, "claim", "set", "--id", "C1", "--status", "supported", "--evidence", "e:1",
            "--asserted")
        cli(p, "advance", "--to", "claim")
        cli(p, "advance", "--to", "write")
        # P1 and P2 were never compared to an outcome
        proc = cli(p, "gate", "--json")
        gate = json.loads(proc.stdout)
        warn = [c for c in gate["checks"]
                if c["check"] == "pre-registered predictions were compared to outcomes"]
        self.assertEqual(warn[0]["severity"], "advisory")
        self.assertFalse(warn[0]["ok"])

    def test_digest_orients_the_next_session(self):
        """The summary identifies the question and stage. The ledger supplies the next step."""
        self.to_design()
        digest = (self.p / "STATE.md").read_text(encoding="utf-8")
        self.assertIn("长视频生成在 >10s 段落上时序一致性崩塌", digest)
        self.assertIn("design", digest)
        proc = cli(self.p, "next")
        self.assertIn("advance", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
