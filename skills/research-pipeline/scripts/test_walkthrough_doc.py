#!/usr/bin/env python3
"""Replay docs/WALKTHROUGH.md as the regression test for the documented arc.

Extracts every fenced `bash` block in order, expands `$S`, runs each command in a
scratch directory, and checks the exit code: 0 unless the line ends in
`# exit N`. A doc that drifts from the tool fails here.

    python -X utf8 skills/research-pipeline/scripts/test_walkthrough_doc.py
"""

import json
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
REPO = SKILL.parent.parent
DOC = REPO / "docs" / "WALKTHROUGH.md"
STATE = HERE / "research_state.py"

BLOCK = re.compile(r"```bash\n(.*?)```", re.S)
EXIT = re.compile(r"#\s*exit\s+(\d+)\s*$")
# A token with no path separators, so shell-style splitting cannot eat them on
# Windows. Replaced with the real path after the split.
STATE_TOKEN = "STATE_SCRIPT"


def documented_commands():
    """Yield (command, expected_exit) for every command in the walkthrough."""
    text = DOC.read_text(encoding="utf-8")
    for block in BLOCK.findall(text):
        for raw in block.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            expect = 0
            match = EXIT.search(line)
            if match:
                expect = int(match.group(1))
                line = line[: match.start()].strip()
            yield line.replace("$S", STATE_TOKEN), expect


class TestWalkthroughDoc(unittest.TestCase):
    def setUp(self):
        if not DOC.exists():
            raise unittest.SkipTest(
                f"{DOC} is not installed with the skill; the doc replay test "
                f"only runs from a repository checkout")
        self._tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_doc_has_commands(self):
        commands = list(documented_commands())
        self.assertGreater(len(commands), 30)

    def test_every_documented_command_behaves_as_documented(self):
        """The whole arc, in the doc's own order."""
        for command, expect in documented_commands():
            argv = shlex.split(command)
            self.assertEqual(argv[:4], ["python", "-X", "utf8", STATE_TOKEN])
            args = [sys.executable, "-X", "utf8", str(STATE), *argv[4:]]
            proc = subprocess.run(args, cwd=str(self.cwd), capture_output=True,
                                  text=True, encoding="utf-8")
            self.assertEqual(
                proc.returncode, expect,
                f"\ncommand: {command}\nexpected exit {expect}, got {proc.returncode}"
                f"\nstdout: {proc.stdout[-600:]}\nstderr: {proc.stderr[-400:]}")
        path = self.cwd / "long-video" / "research.json"
        ledger = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(ledger["stage"], "submit")
        claims = {c["id"]: c for c in ledger["claims"]}
        self.assertEqual(claims["C1"]["status"], "contradicted")
        self.assertEqual(claims["C1"]["prereg"], ["P1"])
        self.assertEqual(claims["C2"]["prereg"], ["P2"])
        self.assertTrue(ledger["reviews"][0]["superseded"])
        self.assertFalse(ledger["reviews"][-1].get("superseded"))
        self.assertFalse(any(h.get("skipped") for h in ledger["history"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
