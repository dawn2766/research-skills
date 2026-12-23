#!/usr/bin/env python3
"""Tests for research_state.py. Stdlib unittest; run from anywhere.

    python -X utf8 scripts/test_research_state.py
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "research_state.py"
sys.path.insert(0, str(HERE))
from research_state import MAX_OPEN_BRANCHES  # noqa: E402

MAX_OPEN = MAX_OPEN_BRANCHES


def run(project, *args, expect=0):
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(STATE), *args],
        capture_output=True, text=True, encoding="utf-8")
    if expect is not None and proc.returncode != expect:
        raise AssertionError(
            f"{args} exited {proc.returncode}, expected {expect}\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}")
    return proc


def jrun(project, *args, expect=0):
    proc = run(project, *args, "--json", expect=expect)
    return proc


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.p = Path(self._tmp.name)
        run(self.p, "init", str(self.p), "--id", "t")

    def tearDown(self):
        self._tmp.cleanup()

    def state(self):
        return json.loads((self.p / "research.json").read_text(encoding="utf-8"))

    def q(self):
        run(self.p, "set-question", str(self.p), "--text", "does x raise y",
            "--falsifier", "y flat at matched protocol")


class TestInitAndAdvance(Base):
    def test_init_creates_layout(self):
        for sub in ("q", "prior-art", "design", "runs", "analysis", "draft", "review", "submit"):
            self.assertTrue((self.p / sub).is_dir(), sub)
        self.assertTrue((self.p / "STATE.md").exists())
        self.assertEqual(self.state()["stage"], "intake")

    def test_init_refuses_overwrite(self):
        proc = run(self.p, "init", str(self.p), expect=2)
        self.assertIn("already exists", proc.stderr)

    def test_question_gate_blocks_without_falsifier(self):
        run(self.p, "set-question", str(self.p), "--text", "does x raise y", "--scope", "vision")
        run(self.p, "advance", str(self.p), "--to", "question")
        proc = run(self.p, "advance", str(self.p), "--to", "prior_art", expect=1)
        self.assertIn("falsifier", proc.stdout.lower())
        self.assertEqual(self.state()["stage"], "question")

    def test_question_gate_passes(self):
        self.q()
        run(self.p, "advance", str(self.p), "--to", "question")
        self.assertEqual(self.state()["stage"], "question")

    def test_cannot_skip_or_rewind_with_advance(self):
        self.q()
        run(self.p, "advance", str(self.p), "--to", "question")
        proc = run(self.p, "advance", str(self.p), "--to", "question", expect=2)
        self.assertIn("re-entry", proc.stderr)

    def test_force_records_unverified(self):
        # `intake` needs a question; leave without one, on force
        run(self.p, "advance", str(self.p), "--to", "question", "--force")
        hist = self.state()["history"][-1]
        self.assertEqual(hist["gate"], "fail")
        self.assertEqual(self.state()["stage"], "question")

    def test_skipping_a_stage_needs_force(self):
        """A gap in the record is a transition nothing checked."""
        self.q()
        proc = run(self.p, "advance", str(self.p), "--to", "design", expect=1)
        self.assertIn("cannot skip", proc.stdout)
        self.assertEqual(self.state()["stage"], "intake")

    def test_forced_skip_is_recorded(self):
        self.q()
        run(self.p, "advance", str(self.p), "--to", "design", "--force")
        hist = self.state()["history"][-1]
        self.assertEqual(self.state()["stage"], "design")
        self.assertIn("question", hist["skipped"])

    def test_action_dir_order_is_accepted(self):
        """Both `prereg add DIR` and `prereg DIR add` must work: the docs print both."""
        self.q()
        run(self.p, "prereg", "add", str(self.p), "--prediction", "p", "--decision-rule", "d")
        run(self.p, "prereg", str(self.p), "add", "--prediction", "p2", "--decision-rule", "d2")
        self.assertEqual(len(self.state()["prereg"]), 2)

    def test_unknown_stage_rejected(self):
        proc = run(self.p, "advance", str(self.p), "--to", "nonsense", expect=2)
        self.assertIn("unknown stage", proc.stderr)


class TestClaimGuards(Base):
    def setUp(self):
        super().setUp()
        self.q()
        run(self.p, "advance", str(self.p), "--to", "question")
        run(self.p, "claim", "add", str(self.p), "--id", "C1", "--text", "x raises y")

    def test_tested_requires_evidence(self):
        proc = run(self.p, "claim", "set", str(self.p), "--id", "C1",
                   "--status", "tested", expect=2)
        self.assertIn("needs --evidence", proc.stderr)

    def test_supported_requires_evidence(self):
        proc = run(self.p, "claim", "set", str(self.p), "--id", "C1",
                   "--status", "supported", expect=2)
        self.assertIn("needs evidence", proc.stderr)

    def test_supported_with_evidence(self):
        run(self.p, "claim", "set", str(self.p), "--id", "C1",
            "--status", "supported", "--evidence", "results/t.md:3")
        claim = self.state()["claims"][0]
        self.assertEqual(claim["status"], "supported")
        self.assertEqual(claim["evidence"], ["results/t.md:3"])

    def test_asserted_proposed_is_blocking(self):
        run(self.p, "claim", "add", str(self.p), "--id", "C2", "--text", "a bold claim",
            "--asserted")
        proc = run(self.p, "check", str(self.p), expect=1)
        self.assertIn("never tested", proc.stdout)

    def test_measured_claim_without_evidence_is_major(self):
        state = self.state()
        state["claims"][0]["status"] = "tested"
        (self.p / "research.json").write_text(json.dumps(state), encoding="utf-8")
        proc = run(self.p, "check", str(self.p))
        self.assertIn("no evidence locator", proc.stdout)

    def test_retired_needs_evidence_too(self):
        """Withdrawing a claim still records what was withdrawn."""
        proc = run(self.p, "claim", "set", str(self.p), "--id", "C1",
                   "--status", "retired", expect=2)
        self.assertIn("retired needs evidence", proc.stderr)
        run(self.p, "claim", "set", str(self.p), "--id", "C1",
            "--status", "retired", "--evidence", "log.md:1")
        self.assertEqual(self.state()["claims"][0]["status"], "retired")


class TestExplorationBudget(Base):
    def test_open_branch_cap(self):
        for index in range(MAX_OPEN):
            run(self.p, "branch", "add", str(self.p), "--question", f"q{index}",
                "--kill-criteria", "k", "--budget", "b")
        proc = run(self.p, "branch", "add", str(self.p), "--question", "one too many",
                   "--kill-criteria", "k", "--budget", "b", expect=2)
        self.assertIn("already open", proc.stderr)

    def test_closing_a_branch_frees_a_slot(self):
        for index in range(MAX_OPEN):
            run(self.p, "branch", "add", str(self.p), "--question", f"q{index}",
                "--kill-criteria", "k", "--budget", "b")
        run(self.p, "branch", "set", str(self.p), "--id", "B1", "--state", "killed")
        run(self.p, "branch", "add", str(self.p), "--question", "fits now",
            "--kill-criteria", "k", "--budget", "b")


class TestLoopStages(Base):
    def seek(self, *args, expect=0):
        return run(self.p, *args, expect=expect)

    def question_ready(self):
        self.seek("set-question", str(self.p), "--text", "does x raise y",
                  "--falsifier", "y is flat under a matched protocol", "--scope", "vision 2023-2026")

    def to_design(self):
        p = str(self.p)
        self.question_ready()
        self.seek("advance", p, "--to", "question")
        self.seek("prior", p, "--work", "Alpha2019", "--relation", "closest", "--locator", "10.1/a")
        self.seek("prior", p, "--work", "Beta2021", "--relation", "background", "--locator", "10.1/b")
        self.seek("advance", p, "--to", "prior_art")
        self.seek("gap", p, "--text", "no work tests y under a matched protocol",
                  "--status", "verified", "--basis", "10.1/a,10.1/b")
        self.seek("advance", p, "--to", "gap")
        self.seek("hyp", p, "--mechanism", "x removes the bottleneck",
                  "--prediction", "y rises over control", "--falsifier", "y flat")
        self.seek("advance", p, "--to", "hypothesis")
        self.seek("prereg", "add", p, "--id", "P1", "--prediction", "y +5% over control",
                  "--decision-rule", "supported if delta>0 with a CI excluding 0")
        self.seek("baseline", p, "--name", "Beta2021", "--locator", "10.1/b")
        self.seek("protocol", p, "--data", "d1", "--split", "test", "--metric", "acc",
                  "--runs", "5")
        self.seek("advance", p, "--to", "design")

    def to_red_team(self):
        p = str(self.p)
        self.to_design()
        self.seek("run", p, "--phase", "pilot", "--command", "python train.py --pilot",
                  "--outcome", "pipeline runs end to end", "--verdict", "keep")
        self.seek("advance", p, "--to", "pilot")
        self.seek("run", p, "--phase", "full", "--command", "python train.py",
                  "--seed", "0", "--outcome", "acc 0.81 vs 0.76")
        self.seek("advance", p, "--to", "run")
        self.seek("claim", "add", p, "--id", "C1", "--text", "x raises y")
        self.seek("claim", "set", p, "--id", "C1", "--status", "supported",
                  "--evidence", "analysis/t2.md:9", "--asserted")
        self.seek("advance", p, "--to", "analysis")
        self.seek("advance", p, "--to", "claim")
        self.seek("artifact", p, "--path", "draft/paper.md", "--kind", "draft")
        self.seek("prereg", "compare", p, "--id", "P1", "--observed", "+5.1%", "--matched", "yes")
        self.seek("advance", p, "--to", "write")
        self.seek("review", p, "--round", "1", "--blocking", "2", "--major", "3")
        self.seek("advance", p, "--to", "red_team")

    def test_full_happy_path_reaches_submit(self):
        p = str(self.p)
        self.to_red_team()
        self.seek("review", p, "--action", "resolve", "--round", "1", "--blocking", "2")
        self.seek("advance", p, "--to", "submit")
        self.seek("venue", p, "--name", "ICLR", "--year", "2027", "--track", "main",
                  "--source", "https://iclr.cc/call", "--checked", "2026-11-28")
        for item in ("page limit", "anonymity", "ai statement"):
            self.seek("checklist", p, "--item", item, "--status", "pass", "--evidence", "report:1")
        state = self.state()
        self.assertEqual(state["stage"], "submit")
        self.seek("gate", p)
        # one history row per transition: intake->...->submit is 13 hops
        self.assertEqual(len(state["history"]), 13)
        self.assertTrue(all(h["gate"] in ("pass", "advisory") for h in state["history"]),
                        [h for h in state["history"] if h["gate"] not in ("pass", "advisory")])

    def test_red_team_gate_requires_resolution(self):
        self.to_red_team()
        proc = self.seek("advance", str(self.p), "--to", "submit", expect=1)
        self.assertIn("blocking", proc.stdout.lower())

    def test_waived_item_needs_a_reason(self):
        """`waived` without a reason is a silent pass, so it is refused."""
        p = str(self.p)
        self.to_red_team()
        self.seek("review", p, "--action", "resolve", "--round", "1", "--blocking", "2")
        self.seek("advance", p, "--to", "submit")
        self.seek("venue", p, "--name", "ICLR", "--year", "2027", "--track", "main",
                  "--source", "https://iclr.cc/call")
        proc = self.seek("checklist", p, "--item", "artifact policy",
                         "--status", "waived", expect=2)
        self.assertIn("needs a reason", proc.stderr)
        self.seek("checklist", p, "--item", "artifact policy", "--status", "waived",
                  "--evidence", "not submitted this cycle")

    def test_each_stage_owns_its_deliverable(self):
        """A stage cannot be left before its own named artifact exists."""
        self.question_ready()
        run(self.p, "advance", str(self.p), "--to", "question")
        state = self.state()
        state["question"]["scope"] = ""
        (self.p / "research.json").write_text(json.dumps(state), encoding="utf-8")
        proc = run(self.p, "gate", str(self.p), "--json")
        checks = {c["check"]: c for c in json.loads(proc.stdout)["checks"]}
        self.assertFalse(checks["the question names a scope"]["ok"])
        # prior_art being empty is not this stage's business
        self.assertNotIn("at least two works located", checks)


class TestGapHonesty(Base):
    def test_assumed_gap_is_advisory_not_blocking(self):
        p = str(self.p)
        run(p, "set-question", p, "--text", "q", "--falsifier", "y is flat under matched protocol",
            "--scope", "s")
        run(p, "advance", p, "--to", "question")
        run(p, "advance", p, "--to", "prior_art")
        run(p, "prior", p, "--work", "A", "--relation", "closest", "--locator", "d")
        run(p, "prior", p, "--work", "B", "--relation", "background", "--locator", "e")
        run(p, "advance", p, "--to", "gap")
        run(p, "gap", p, "--text", "assumed", "--status", "assumed")
        proc = run(p, "gate", p, "--json")
        gate = json.loads(proc.stdout)
        warn = [c for c in gate["checks"] if c["check"] == "gap is verified against sources"]
        self.assertEqual(warn[0]["severity"], "advisory")
        self.assertFalse(warn[0]["ok"])
        self.assertEqual(gate["status"], "advisory")

    def test_assumed_gap_warns_at_later_stages(self):
        """An assumption must not be forgotten between `gap` and `submit`."""
        p = str(self.p)
        run(p, "set-question", p, "--text", "q", "--falsifier", "y is flat under matched protocol",
            "--scope", "s")
        run(p, "advance", p, "--to", "question")
        run(p, "advance", p, "--to", "prior_art")
        run(p, "prior", p, "--work", "A", "--relation", "closest", "--locator", "d")
        run(p, "prior", p, "--work", "B", "--relation", "background", "--locator", "e")
        run(p, "advance", p, "--to", "gap")
        run(p, "gap", p, "--text", "assumed", "--status", "assumed")
        run(p, "advance", p, "--to", "hypothesis")
        run(p, "hyp", p, "--mechanism", "m", "--prediction", "y rises", "--falsifier", "y flat")
        gate = json.loads(run(p, "gate", p, "--json").stdout)
        names = [c["check"] for c in gate["checks"]]
        self.assertIn("the gap is still assumed, not verified", names)
        self.assertEqual(gate["status"], "advisory")
        # `check` reports it without failing the ledger.
        self.assertIn("assumed", run(p, "check", p).stdout)


class TestBackEdges(Base):
    def test_back_edge_needs_reason(self):
        self.q()
        run(self.p, "advance", str(self.p), "--to", "question")
        proc = run(self.p, "back", str(self.p), "--to", "intake", expect=2)
        self.assertIn("--reason", proc.stderr)

    def test_back_edge_records_reentry(self):
        p = str(self.p)
        self.q()
        run(p, "advance", p, "--to", "question")
        proc = run(p, "back", p, "--to", "intake", "--reason", "question was not answerable")
        self.assertIn("back-edge recorded", proc.stdout)
        hist = self.state()["history"][-1]
        self.assertEqual(hist["gate"], "back")
        self.assertEqual(hist["to"], "intake")

    def test_back_rejects_forward_target(self):
        self.q()
        proc = run(self.p, "back", str(self.p), "--to", "submit", "--reason", "x", expect=2)
        self.assertIn("earlier stage", proc.stderr)


class TestDigestAndNext(Base):
    def test_state_md_mirrors_ledger(self):
        self.q()
        run(self.p, "claim", "add", str(self.p), "--id", "C1", "--text", "raised y")
        text = (self.p / "STATE.md").read_text(encoding="utf-8")
        self.assertIn("does x raise y", text)
        self.assertIn("C1", text)
        self.assertIn("intake", text)

    def test_next_lists_blockers(self):
        self.q()
        proc = run(self.p, "next", str(self.p))
        self.assertIn("scope", proc.stdout.lower())

    def test_next_says_clear_when_clear(self):
        self.q()
        proc = run(self.p, "next", str(self.p))
        self.assertIn("gate clear", proc.stdout)

    def test_show_json_roundtrips(self):
        self.q()
        proc = run(self.p, "show", str(self.p), "--json")
        self.assertEqual(json.loads(proc.stdout)["stage"], "intake")


class TestRobustness(Base):
    def test_missing_ledger_is_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp)
            proc = run(empty, "show", str(empty), expect=2)
            self.assertIn("not found", proc.stderr)

    def test_ledger_alone_supports_read_only_resume(self):
        self.q()
        digest = self.p / "STATE.md"
        digest.rename(self.p / "STATE.md.bak")
        ledger = self.p / "research.json"
        original = ledger.read_bytes()
        for action in ("next", "check", "gate", "show"):
            with self.subTest(action=action):
                run(self.p, action, str(self.p))
                self.assertEqual(ledger.read_bytes(), original)
                self.assertFalse(digest.exists())

    def test_digest_alone_keeps_recovery_read_only(self):
        digest = self.p / "STATE.md"
        original = digest.read_bytes()
        ledger = self.p / "research.json"
        ledger.rename(self.p / "research.json.bak")
        for action in ("next", "check", "init"):
            with self.subTest(action=action):
                proc = run(self.p, action, str(self.p), expect=2)
                self.assertIn("research.json", proc.stderr)
                self.assertIn("restore", proc.stderr.lower())
                self.assertNotIn("--force", proc.stderr)
                self.assertFalse(ledger.exists())
                self.assertEqual(digest.read_bytes(), original)

    def test_corrupt_ledger_reports_clearly(self):
        (self.p / "research.json").write_text("{not json", encoding="utf-8")
        proc = run(self.p, "show", str(self.p), expect=2)
        self.assertIn("not valid JSON", proc.stderr)

    def test_atomic_write_leaves_no_tmp(self):
        self.q()
        leftovers = list(self.p.glob("*.tmp"))
        self.assertEqual(leftovers, [])

    def test_cjk_survives_roundtrip(self):
        run(self.p, "claim", "add", str(self.p), "--id", "C1", "--text", "中文主张：X 提升 Y")
        state = self.state()
        self.assertEqual(state["claims"][0]["text"], "中文主张：X 提升 Y")


class TestAuditRegressions(Base):
    def test_prior_count_output(self):
        p = str(self.p)
        p1 = run(p, "prior", p, "--work", "A", "--relation", "closest", "--locator", "10.1/a")
        self.assertIn("(1 total)", p1.stdout)
        p2 = run(p, "prior", p, "--work", "B", "--relation", "background", "--locator", "10.1/b")
        self.assertIn("(2 total)", p2.stdout)

    def test_set_question_and_gap_merge_optional_text(self):
        p = str(self.p)
        run(p, "set-question", p, "--scope", "vision", expect=2)
        run(p, "set-question", p, "--text", "does x raise y", "--falsifier", "y flat under control")
        run(p, "set-question", p, "--scope", "vision 2026")
        q = self.state()["question"]
        self.assertEqual(q["text"], "does x raise y")
        self.assertEqual(q["falsifier"], "y flat under control")
        self.assertEqual(q["scope"], "vision 2026")

        run(p, "gap", p, "--status", "verified", "--basis", "10.1/a", expect=2)
        run(p, "gap", p, "--text", "no matched protocol", "--status", "assumed")
        run(p, "gap", p, "--status", "verified", "--basis", "10.1/a")
        gap = self.state()["gap"]
        self.assertEqual(gap["text"], "no matched protocol")
        self.assertEqual(gap["status"], "verified")
        self.assertEqual(gap["basis"], "10.1/a")

    def test_needs_evidence_and_claim_tested_existing_evidence(self):
        p = str(self.p)
        run(p, "claim", "add", p, "--id", "C1", "--text", "x raises y")
        run(p, "claim", "set", p, "--id", "C1", "--evidence", "runs/r1.md:1")
        run(p, "claim", "set", p, "--id", "C1", "--status", "tested")
        self.assertEqual(self.state()["claims"][0]["status"], "tested")

        for status in ("inconclusive", "retired"):
            state = self.state()
            state["claims"][0]["status"] = status
            state["claims"][0]["evidence"] = []
            (self.p / "research.json").write_text(json.dumps(state), encoding="utf-8")
            proc = run(p, "check", p)
            self.assertIn(f"C1 is {status} with no evidence locator", proc.stdout)

    def test_branch_validation_and_reopen_cap(self):
        p = str(self.p)
        run(p, "branch", "add", p, "--kill-criteria", "k", expect=2)
        for idx in range(MAX_OPEN):
            run(p, "branch", "add", p, "--question", f"q{idx}", "--kill-criteria", "k")
        run(p, "branch", "set", p, "--state", "killed", expect=2)
        run(p, "branch", "set", p, "--id", "B1", expect=2)
        run(p, "branch", "set", p, "--id", "B1", "--state", "killed")
        self.assertIn("closed_at", self.state()["branches"][0])
        run(p, "branch", "add", p, "--question", "q3", "--kill-criteria", "k")
        run(p, "branch", "set", p, "--id", "B1", "--state", "open", expect=2)
        run(p, "branch", "set", p, "--id", "B2", "--state", "killed")
        run(p, "branch", "set", p, "--id", "B1", "--state", "open")
        self.assertNotIn("closed_at", self.state()["branches"][0])

    def test_prereg_compare_validation(self):
        p = str(self.p)
        run(p, "prereg", "add", p, "--id", "P1", "--prediction", "p", "--decision-rule", "d")
        run(p, "prereg", "compare", p, "--id", "P1", "--matched", "yes", expect=2)
        run(p, "prereg", "compare", p, "--id", "P1", "--observed", "+5%", expect=2)
        self.assertIsNone(self.state()["prereg"][0]["observed"])

    def test_next_advances_on_advisory_and_gap_no_duplicate_warning(self):
        p = str(self.p)
        run(p, "set-question", p, "--text", "q", "--falsifier", "y is flat under control", "--scope", "s")
        run(p, "advance", p, "--to", "question")
        run(p, "advance", p, "--to", "prior_art")
        run(p, "prior", p, "--work", "A", "--relation", "closest", "--locator", "10.1/a")
        run(p, "prior", p, "--work", "B", "--relation", "background", "--locator", "10.1/b")
        run(p, "advance", p, "--to", "gap")
        run(p, "gap", p, "--text", "assumed gap", "--status", "assumed")
        gate = json.loads(run(p, "gate", p, "--json").stdout)
        self.assertEqual(gate["advisory"], 1)
        proc = run(p, "next", p)
        self.assertIn("advisory warnings", proc.stdout)
        self.assertIn("advance with: advance DIR --to hypothesis", proc.stdout)

    def test_gate_stage_choices_and_scope_disclaimer_and_skipped_check(self):
        p = str(self.p)
        run(p, "gate", p, "--stage", "bogus", expect=2)
        self.q()
        run(p, "advance", p, "--to", "design", "--force")
        proc = run(p, "check", p)
        self.assertIn("skipped", proc.stdout)
        self.assertIn("scientific soundness is not checked", proc.stdout)
        digest = (self.p / "STATE.md").read_text(encoding="utf-8")
        self.assertIn("scientific soundness is not checked", digest)

    def test_state_md_escapes_pipes_and_newlines_and_review_validation(self):
        p = str(self.p)
        run(p, "claim", "add", p, "--id", "C1", "--text", "line1\nline2 | pipe")
        digest = (self.p / "STATE.md").read_text(encoding="utf-8")
        self.assertIn("line1 line2 \\| pipe", digest)
        run(p, "review", p, "--round", "1", "--blocking", "-1", expect=2)
        run(p, "review", p, "--round", "1", "--blocking", "2", "--major", "1")
        run(p, "review", p, "--action", "resolve", "--blocking", "2")
        self.assertEqual(self.state()["reviews"][0]["blocking_resolved"], 2)


class TestEvidenceAndReentry(Base):
    def execute(self, command, *flags, expect=0):
        return run(self.p, *command.split(), str(self.p), *flags, expect=expect)

    def test_duplicate_doi_and_empty_verified_basis(self):
        self.execute("prior", "--work", "Title", "--relation", "closest", "--locator", "10.1000/AB")
        self.execute("prior", "--work", "Alias", "--relation", "background",
                     "--locator", "https://doi.org/10.1000/ab", expect=2)
        self.execute("gate", "--stage", "prior_art", expect=1)
        self.execute("gap", "--text", "matched test missing", "--status", "verified", expect=2)
        self.execute("gap", "--text", "matched test missing", "--status", "verified", "--basis", "  ", expect=2)
        self.assertFalse(self.state()["gap"])

    def test_latest_pilot_decides_and_full_run_needs_outcome(self):
        for verdict, expected in (("keep", 0), ("revise", 1), ("kill", 1)):
            self.execute("run", "--phase", "pilot", "--command", "sample", "--outcome", "small n",
                         "--verdict", verdict)
            self.execute("gate", "--stage", "pilot", expect=expected)
        self.execute("run", "--phase", "full", "--command", "measure", "--seed", "0")
        self.execute("gate", "--stage", "run", expect=1)

    def test_prediction_cannot_be_rewritten_or_backfilled(self):
        self.execute("prereg add", "--prediction", "gain >=5 pp", "--decision-rule", "lower >=5 pp")
        self.execute("claim add", "--text", "gain >=5 pp", "--prereg", "P1", "--asserted")
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "R1", expect=2)
        self.execute("prereg compare", "--id", "P1", "--observed", "6 pp", "--matched", "yes", expect=2)
        self.execute("run", "--phase", "full", "--command", "measure", "--seed", "0", "--outcome", "2 pp")
        self.execute("prereg add", "--prediction", "gain >=1 pp", "--decision-rule", "lower >=1 pp", expect=2)
        self.execute("prereg compare", "--id", "P1", "--observed", "2 pp [1,3]", "--matched", "no")
        self.execute("prereg compare", "--id", "P1", "--observed", "6 pp", "--matched", "yes", expect=2)
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "R1", expect=2)
        self.execute("claim set", "--id", "C1", "--status", "contradicted", "--evidence", "R1")
        self.execute("gate", "--stage", "claim")
        self.assertEqual(self.state()["prereg"][0]["matched"], "no")
        self.execute("run", "--phase", "full", "--command", "another", "--seed", "1",
                     "--outcome", "6 pp", expect=2)
        self.assertEqual(len(self.state()["runs"]), 1)

    def test_proposed_claim_cannot_reuse_earlier_evidence(self):
        self.execute("claim add", "--text", "result")
        self.execute("claim set", "--id", "C1", "--evidence", "R1")
        self.execute("advance", "--to", "analysis", "--force", "--note", "import")
        self.execute("back", "--to", "run", "--reason", "split overlap")
        self.execute("claim set", "--id", "C1", "--status", "supported", expect=2)
        self.execute("claim set", "--id", "C1", "--status", "tested", "--evidence", "R2")
        self.assertEqual(self.state()["claims"][0]["evidence"], ["R2"])

    def test_reported_claim_change_requires_reentry(self):
        self.execute("claim add", "--text", "result", "--asserted")
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "R1")
        self.execute("advance", "--to", "submit", "--force", "--note", "import")
        self.execute("review", "--blocking", "0")
        self.execute("claim set", "--id", "C1", "--status", "contradicted", expect=2)
        self.execute("claim add", "--text", "new", "--asserted", expect=2)
        self.execute("back", "--to", "claim", "--reason", "unexpected effect direction")
        self.execute("claim set", "--id", "C1", "--status", "contradicted", "--evidence", "R2")
        self.execute("review", "--action", "resolve", "--round", "1", "--blocking", "0", expect=2)
        self.execute("gate", "--stage", "red_team", expect=1)

    def test_legacy_back_edge_can_be_explicitly_refreshed(self):
        self.execute("run", "--phase", "full", "--command", "train", "--outcome", "8", "--seed", "1")
        ledger = self.state()
        ledger["stage"] = "design"
        ledger["history"].append({"gate": "back", "at": ledger["updated"], "from": "run",
                                  "to": "design", "note": "old design"})
        path = self.p / "research.json"
        path.write_text(json.dumps(ledger), encoding="utf-8")
        self.assertIn("legacy", self.execute("check").stdout)
        self.assertEqual(self.state(), ledger)
        self.execute("back", "--to", "design", "--reason", "refresh legacy records")
        self.assertTrue(self.state()["runs"][0]["superseded"])
        self.assertNotIn("legacy", self.execute("check").stdout)
        self.execute("back", "--to", "design", "--reason", "already refreshed", expect=2)
        self.execute("prereg add", "--prediction", "positive", "--decision-rule", "lower > 0")

    def test_reentry_needs_fresh_run_comparison_and_claim_review(self):
        self.execute("prereg add", "--prediction", "positive", "--decision-rule", "lower > 0")
        self.execute("run", "--phase", "full", "--command", "train", "--seed", "0", "--outcome", "8")
        self.execute("prereg compare", "--id", "P1", "--observed", "8 [4,12]", "--matched", "yes")
        self.execute("claim add", "--text", "positive", "--asserted", "--prereg", "P1")
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "R1")
        self.execute("advance", "--to", "analysis", "--force", "--note", "import")
        self.execute("back", "--to", "run", "--reason", "sample overlap")
        self.execute("advance", "--to", "analysis", expect=1)
        self.execute("run", "--phase", "full", "--command", "train", "--seed", "1", "--outcome", "5")
        self.execute("advance", "--to", "analysis")
        self.execute("advance", "--to", "claim", expect=1)
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "R2", expect=2)
        self.execute("prereg compare", "--id", "P1", "--observed", "5 [1,9]", "--matched", "yes")
        self.execute("claim set", "--id", "C1", "--status", "supported", expect=2)
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "R2")
        self.execute("advance", "--to", "claim")
        self.assertEqual(self.state()["prereg"][0]["previous_comparisons"][0]["observed"], "8 [4,12]")
        self.assertTrue(self.state()["runs"][0]["superseded"])
        claim = self.state()["claims"][0]
        self.assertEqual(claim["previous_assessments"][0]["evidence"], ["R1"])
        self.assertEqual(claim["evidence"], ["R2"])

    def test_question_change_preserves_old_design_without_reusing_it(self):
        self.execute("set-question", "--text", "old", "--scope", "a", "--falsifier", "y stays flat")
        self.execute("prior", "--work", "A", "--locator", "a", "--relation", "closest")
        self.execute("gap", "--text", "no test", "--status", "verified", "--basis", "a")
        self.execute("hyp", "--mechanism", "x", "--prediction", "larger", "--falsifier", "flat")
        self.execute("protocol", "--data", "a", "--metric", "y", "--split", "test", "--runs", "2")
        self.execute("prereg add", "--prediction", "larger", "--decision-rule", "lower > 0")
        self.execute("advance", "--to", "pilot", "--force", "--note", "import")
        self.execute("back", "--to", "question", "--reason", "scope changed")
        self.execute("gate", expect=1)
        for stage in ("gap", "hypothesis", "design"):
            self.execute("gate", "--stage", stage, expect=1)
        state = self.state()
        self.assertEqual(state["history"][-1]["previous_records"]["question"]["scope"], "a")
        self.assertTrue(state["prereg"][0]["superseded"])
        self.assertTrue(state["prior_art"][0]["superseded"])
        self.execute("prior", "--work", "A", "--locator", "a", "--relation", "closest")

    def test_measured_claim_cannot_be_rephrased_or_silently_dropped(self):
        self.execute("claim add", "--text", "bounded result", "--asserted")
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "  ", expect=2)
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "t:1")
        self.execute("claim set", "--id", "C1", "--text", "universal result", expect=2)
        self.execute("artifact", "--kind", "draft", "--path", "draft/paper.md")
        self.execute("gate", "--stage", "write")
        self.execute("claim set", "--id", "C1", "--unassert")
        self.execute("gate", "--stage", "write", expect=1)

    def test_review_rounds_and_submission_are_scoped(self):
        self.execute("claim add", "--text", "result", "--asserted")
        self.execute("claim set", "--id", "C1", "--status", "supported", "--evidence", "t:2")
        self.execute("review", "--round", "2", "--blocking", "1")
        self.execute("review", "--blocking", "0")
        self.assertEqual(self.state()["reviews"][-1]["round"], 3)
        self.execute("gate", "--stage", "red_team", expect=1)
        self.execute("review", "--action", "resolve", "--round", "2", "--blocking", "2", expect=2)
        self.execute("review", "--action", "resolve", "--round", "2", "--blocking", "1")
        self.execute("venue", "--name", "X", "--year", "2026", "--track", "main", "--source", "call")
        self.execute("checklist", "--item", "pages", "--status", "pass", expect=2)
        for item in ("pages", "identity", "policy"):
            self.execute("checklist", "--item", item, "--status", "pass", "--evidence", "report")
        self.execute("gate", "--stage", "submit")
        self.execute("checklist", "--item", "policy", "--status", "unverified")
        self.execute("gate", "--stage", "submit", expect=1)
        self.execute("checklist", "--item", "policy", "--status", "pass", "--evidence", "call")
        self.execute("gate", "--stage", "submit")
        self.execute("venue", "--name", "Y", "--year", "2026", "--track", "main", "--source", "call")
        self.execute("gate", "--stage", "submit", expect=1)
        self.assertTrue(all(i["superseded"] for i in self.state()["checklist"]))

    def test_stale_digest_warning_and_bad_ledger_shape(self):
        path = self.p / "STATE.md"
        path.unlink()
        path.mkdir()
        proc = self.execute("claim add", "--text", "one")
        self.assertIn("ledger saved", proc.stderr)
        self.assertEqual(len(self.state()["claims"]), 1)
        self.execute("show")
        broken = self.state()
        broken["reviews"] = [{"blocking": "oops"}]
        for content in ([], broken):
            (self.p / "research.json").write_text(json.dumps(content), encoding="utf-8")
            proc = self.execute("show", expect=2)
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
