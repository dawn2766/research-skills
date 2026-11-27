#!/usr/bin/env python3
"""Run every test in the repository.

Each skill keeps its tests next to its scripts; this discovers and runs them so
a contributor does not have to know which skill owns which suite.

    python scripts/test_all.py            # everything
    python scripts/test_all.py -v         # verbose
    python scripts/test_all.py pipeline   # only suites whose path matches

Exit codes: 0 all passed, 1 a suite failed, 2 nothing found.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()


def discover(filters: list[str]) -> list[Path]:
    found = sorted(p for p in REPO.rglob("test_*.py")
                   if "__pycache__" not in p.parts and p.resolve() != SELF)
    if filters:
        found = [p for p in found
                 if any(f.lower() in str(p.relative_to(REPO)).lower() for f in filters)]
    return found


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    verbose = "-v" in argv
    filters = [a for a in argv if not a.startswith("-")]
    suites = discover(filters)

    if not suites:
        sys.stderr.write("no test suites matched\n")
        return 2

    print(f"{len(suites)} suite(s) found\n")
    failed: list[tuple[str, int]] = []
    for suite in suites:
        rel = suite.relative_to(REPO)
        cmd = [sys.executable, "-X", "utf8", str(suite)]
        if verbose:
            cmd.append("-v")
        proc = subprocess.run(cmd, cwd=str(suite.parent),
                              capture_output=True, text=True, encoding="utf-8")
        ok = proc.returncode == 0
        print(f"{'PASS' if ok else 'FAIL'}  {rel}")
        if not ok:
            failed.append((str(rel), proc.returncode))
            tail = (proc.stdout or "") + (proc.stderr or "")
            for line in tail.strip().splitlines()[-25:]:
                print(f"      {line}")

    print()
    if failed:
        print(f"{len(failed)} of {len(suites)} suite(s) failed:")
        for name, code in failed:
            print(f"  {name} (exit {code})")
        return 1
    print(f"all {len(suites)} suite(s) passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
