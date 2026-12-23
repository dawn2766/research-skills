#!/usr/bin/env python3
"""research_state.py - the research loop's state machine.

Single source of truth is <project>/research.json. Every mutation goes through
this script so the file stays valid and every transition leaves a history
record. A human- and model-readable digest is regenerated as STATE.md on each
save.

What this tool does: checks that the ledger holds the records a stage requires,
and that claim statuses never leap past the evidence recorded for them.
What this tool cannot do: judge whether the science is sound. A gate status of
`pass` means "the required records exist", not "the work is correct". Report it
that way.

Exit codes: 0 ok, 1 gate failure or inconsistency, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1
STATE_FILE = "research.json"
DIGEST_FILE = "STATE.md"

STAGES = [
    "intake", "question", "prior_art", "gap", "hypothesis", "design",
    "pilot", "run", "analysis", "claim", "write", "red_team", "submit",
]
STAGE_INDEX = {s: i for i, s in enumerate(STAGES)}

# Named back-edges. Cost is a hint for the model, not a rule.
BACK_EDGES = {
    ("prior_art", "question"): "gap not real; the question needs reframing",
    ("gap", "prior_art"): "gap asserted on memory, not verified",
    ("design", "hypothesis"): "no comparison can settle the prediction",
    ("pilot", "design"): "pilot shows the test is infeasible or broken",
    ("pilot", "hypothesis"): "cheap test already refutes the mechanism",
    ("run", "design"): "the protocol changed to get a number; restore it",
    ("analysis", "run"): "insufficient data; the claim needs more runs",
    ("analysis", "design"): "a confound was found after the fact",
    ("claim", "hypothesis"): "the claim came out contradicted; reframe",
    ("write", "claim"): "drafting found a claim asserted past its evidence",
    ("red_team", "write"): "the argument, not the science, failed",
    ("red_team", "claim"): "a claim does not survive adversarial reading",
    ("red_team", "run"): "a reviewer asked for evidence that does not exist yet",
}

CLAIM_STATUS = ["proposed", "tested", "supported", "contradicted",
                "inconclusive", "scope_limited", "retired"]
TERMINAL = {"supported", "contradicted", "inconclusive", "scope_limited", "retired"}
NEEDS_EVIDENCE = {"tested"} | TERMINAL
# Exploration is a budget, so the cap is enforced rather than advised.
MAX_OPEN_BRANCHES = 3


# --------------------------------------------------------------------------- io

def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def die(msg: str, code: int = 2):
    sys.stderr.write(f"error: {msg}\n")
    raise SystemExit(code)


def load(project: Path) -> dict:
    path = project / STATE_FILE
    if not path.exists():
        die(f"{path} not found. Check the project directory or restore {STATE_FILE} from backup. "
            f"{DIGEST_FILE} is only a summary. Use `init` only for a new project.")
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        die(f"{path} is not valid JSON: {exc}")
    except OSError as exc:
        die(f"cannot read {path}: {exc}")
    if not isinstance(state, dict):
        die(f"{path} must contain a ledger object")
    if state.get("schema") != SCHEMA:
        die(f"{path} schema {state.get('schema')} != {SCHEMA}")
    if state.get("stage") not in STAGES:
        die(f"{path} has unknown stage {state.get('stage')!r}")
    for key in ("question", "gap", "hypothesis", "protocol", "venue"):
        if not isinstance(state.get(key, {}), dict):
            die(f"{path}: invalid {key} record")
    for key in ("prior_art", "baselines", "prereg", "runs", "claims", "decisions",
                "branches", "artifacts", "reviews", "checklist", "history", "journal"):
        rows = state.get(key, [])
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            die(f"{path}: invalid {key} records")
    if not state.get("id") or not state.get("history"):
        die(f"{path}: missing project id or history")
    if any("from" not in entry or not isinstance(entry.get("note", ""), str)
           for entry in state["history"]):
        die(f"{path}: invalid history")
    for key, fields in {
        "history": ("at", "to", "gate"), "branches": ("id", "question"),
        "prior_art": ("id", "work", "locator"), "prereg": ("id", "stage", "prediction"),
        "runs": ("id", "phase"), "artifacts": ("kind", "path"),
        "decisions": ("id",), "checklist": ("item",), "claims": ("id", "text"),
    }.items():
        for row in state.get(key, []):
            if any(not isinstance(row.get(field), str) for field in fields):
                die(f"{path}: invalid {key} record")
    for claim in state.get("claims", []):
        if (not claim.get("id") or not claim.get("text") or claim.get("status") not in CLAIM_STATUS
                or not isinstance(claim.get("evidence"), list)
                or not isinstance(claim.get("prereg", []), list)):
            die(f"{path}: invalid claim record")
    for review in state.get("reviews", []):
        if any(type(review.get(f)) is not int or review[f] < 0
               for f in ("round", "blocking", "blocking_resolved")):
            die(f"{path}: invalid review counts")
    return state


def _atomic_write(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def save(project: Path, state: dict) -> None:
    state["updated"] = now()
    # Render before replacing either file. If publishing the derived view fails,
    # callers need to know the mutation already committed and must not be retried.
    digest = render_digest(state)
    text = json.dumps(state, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    try:
        _atomic_write(project / STATE_FILE, text)
    except OSError as exc:
        die(f"cannot save {project / STATE_FILE}: {exc}")
    try:
        _atomic_write(project / DIGEST_FILE, digest)
    except OSError as exc:
        sys.stderr.write(f"warning: ledger saved but {DIGEST_FILE} is stale ({exc}). "
                         "Use `show` to read the ledger. Do not repeat this command.\n")


# ------------------------------------------------------------------- rendering

def _claim_row(claim: dict) -> str:
    ev = len(claim.get("evidence") or [])
    flag = " asserted" if claim.get("asserted") else ""
    if claim.get("needs_review"):
        flag += " needs review"
    text = str(claim["text"])[:64].replace("\r\n", " ").replace("\n", " ").replace("|", r"\|")
    return f"| {claim['id']} | {claim['status']}{flag} | {text} | {ev} |"


def render_digest(state: dict) -> str:
    gate = evaluate_gate(state, state["stage"])
    out = [
        f"# {state['id']}",
        "",
        f"- stage: **{state['stage']}** (gate: {gate['status']})",
        f"- question: {state.get('question', {}).get('text') or '(unset)'}",
        f"- updated: {state.get('updated')}",
        f"- scope: {gate['scope']}",
        "",
        "## Claims",
        "",
        "| id | status | text | evidence |",
        "| --- | --- | --- | --- |",
    ]
    claims = state.get("claims") or []
    out += [_claim_row(c) for c in claims] or ["| - | - | none recorded | 0 |"]

    branches = [b for b in state.get("branches") or [] if b.get("state") == "open"]
    if branches:
        out += ["", "## Open branches", ""]
        out += [f"- {b['id']}: {b['question']} (kill: {b.get('kill_criteria')}, "
                f"budget: {b.get('budget') or 'unset'})"
                for b in branches]

    preregs = _current(state, "prereg")
    if preregs:
        out += ["", "## Predictions", ""]
        out += [f"- {p['id']} [{p.get('matched') or 'pending'}] {p['prediction']} "
                f"— {p.get('observed') or 'no comparison'}" for p in preregs]
    last = state["history"][-1]
    if last.get("gate") == "back" or last.get("skipped") or last.get("gate") == "fail":
        out += ["", f"Last transition ({last['from']} → {last['to']}): "
                f"{last.get('note') or 'unverified, no reason recorded'}"]
    blockers = [c for c in gate["checks"] if not c["ok"] and c["severity"] == "block"]
    if blockers:
        out += ["", "## Blocking the next advance", ""]
        out += [f"- {c['check']}: {c['detail']}" for c in blockers]
        out += ["", "Run `next` for the commands that clear them."]
    out.append("")
    return "\n".join(out)


def print_json(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


# ---------------------------------------------------------------------- gates

def _nonempty(value) -> bool:
    return bool(str(value or "").strip())


def _has_evidence(claim: dict) -> bool:
    return any(isinstance(loc, str) and loc.strip() for loc in claim.get("evidence") or [])


def _locator_key(locator: str) -> str:
    """Treat common DOI aliases as one work without folding case in file paths."""
    locator = locator.strip()
    lower = locator.lower()
    for prefix in ("doi:", "https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/"):
        if lower.startswith(prefix):
            return lower[len(prefix):].strip()
    return lower if lower.startswith("10.") and "/" in lower else locator


def _current(state, key):
    return [row for row in state.get(key, []) if not row.get("superseded")]


def _invalidate_from(state, stage):
    """Keep earlier iterations inspectable, without reusing obsolete decisions."""
    index = STAGE_INDEX[stage]
    previous = {}
    for owner, key in (("question", "question"), ("gap", "gap"),
                       ("hypothesis", "hypothesis"), ("design", "protocol")):
        if index <= STAGE_INDEX[owner] and state.get(key):
            previous[key] = state[key]
            state[key] = {}
    if stage == "question":
        state["question"] = {"text": previous.get("question", {}).get("text", "")}
    if index <= STAGE_INDEX["prior_art"]:
        for work in _current(state, "prior_art"):
            work["superseded"] = True
    if index <= STAGE_INDEX["design"]:
        for entry in _current(state, "prereg") + _current(state, "baselines"):
            entry["superseded"] = True
    elif index <= STAGE_INDEX["run"]:
        # A new sample requires a new comparison under the original rule.
        for p in _current(state, "prereg"):
            if p.get("observed"):
                p.setdefault("previous_comparisons", []).append({
                    k: p.get(k) for k in ("observed", "matched", "compared_at")})
                p.update(observed=None, matched=None, compared_at=None)
    for run in _current(state, "runs"):
        run_stage = "pilot" if run["phase"] == "pilot" else "run"
        if index <= STAGE_INDEX[run_stage]:
            run["superseded"] = True
    if index <= STAGE_INDEX["claim"]:
        for claim in state.get("claims", []):
            if (claim["status"] in NEEDS_EVIDENCE or claim.get("evidence")) and not claim.get("needs_review"):
                claim.setdefault("previous_assessments", []).append({
                    key: claim.get(key) for key in ("status", "evidence", "prereg", "asserted", "updated")})
                claim["needs_review"] = True
    if index <= STAGE_INDEX["write"]:
        for artifact in _current(state, "artifacts"):
            if artifact["kind"] in ("draft", "manuscript"):
                artifact["superseded"] = True
    if index <= STAGE_INDEX["red_team"]:
        for review in _current(state, "reviews"):
            review["superseded"] = True
    for item in _current(state, "checklist"):
        item["superseded"] = True
    return previous


def _claim_problem(claim, preregs):
    """An explicit link is a necessary prediction for this precise claim."""
    if claim["status"] not in TERMINAL or claim["status"] == "retired":
        return "unadjudicated or retired"
    if claim.get("needs_review") or not _has_evidence(claim):
        return "evidence needs review"
    if claim["status"] == "supported":
        for pid in claim.get("prereg", []):
            if not any(p["id"] == pid and p.get("matched") == "yes" and
                       _nonempty(p.get("observed")) for p in preregs):
                return f"{pid} does not record a current matched prediction"
    return ""


def evaluate_gate(state: dict, stage: str) -> dict:
    """Whether `stage` has produced the deliverable bearing its own name.

    A stage owns exactly one deliverable; you may not leave it until that
    deliverable is in the ledger. Records and statuses only, never scientific
    soundness: a pass means "the record exists", not "the claim is true".
    """
    checks: list[dict] = []

    def chk(name, ok, detail, hint="", severity="block"):
        checks.append({"check": name, "ok": bool(ok), "detail": detail,
                       "hint": hint, "severity": severity})

    q = state.get("question") or {}
    claims = state.get("claims") or []
    runs = _current(state, "runs")
    artifacts = _current(state, "artifacts")
    preregs = _current(state, "prereg")

    if stage == "intake":
        chk("a question exists", _nonempty(q.get("text")),
            "a project with no question cannot be steered",
            "set-question DIR --text ... --falsifier ... --scope ...")
    elif stage == "question":
        chk("a question exists", _nonempty(q.get("text")),
            "no research question recorded", "set-question DIR --text ...")
        chk("a falsifier exists", _nonempty(q.get("falsifier")),
            "a question with no defeat condition cannot drive the loop",
            "set-question DIR --text ... --falsifier '<observation that would refute it>'")
        chk("the question names a scope", _nonempty(q.get("scope")),
            "an unbounded question cannot be answered", "set-question DIR --scope ...")
        # CJK text has no spaces, so a whitespace word count calls any Chinese
        # falsifier a slogan. Count CJK characters instead when they dominate.
        falsifier = str(q.get("falsifier") or "")
        cjk = sum(1 for ch in falsifier if "\u4e00" <= ch <= "\u9fff")
        granularity = cjk if cjk > len(falsifier.split()) else len(falsifier.split())
        chk("the falsifier is a concrete observation",
            granularity >= 3,
            "a one- or two-word falsifier cannot be checked",
            "state the observation, not a slogan", severity="advisory")
    elif stage == "prior_art":
        prior = [p for p in _current(state, "prior_art") if _nonempty(p.get("work"))
                 and _locator_key(p.get("locator", ""))]
        count = len({_locator_key(p["locator"]) for p in prior})
        chk("at least two works located", count >= 2,
            f"{count} distinct locators recorded",
            "prior DIR --work W --relation closest|competitor|contradicts|background|enabling --locator DOI")
        chk("a nearest competitor is named",
            any(p.get("relation") in ("closest", "competitor", "contradicts") for p in prior),
            "related work with no closest work is a survey, not a gap",
            "prior DIR --work W --relation closest --locator ...")
    elif stage == "gap":
        gap = state.get("gap") or {}
        chk("gap statement recorded", _nonempty(gap.get("text")),
            "no gap text", "gap DIR --text ... --status verified|assumed")
        chk("gap is verified against sources", gap.get("status") == "verified" and _nonempty(gap.get("basis")),
            f"status={gap.get('status') or 'missing'}; an assumed gap may not carry a paper",
            "gap DIR --status verified --basis <locators>", severity="advisory")
    elif stage == "hypothesis":
        hyp = state.get("hypothesis") or {}
        for field in ("mechanism", "prediction", "falsifier"):
            chk(f"hypothesis.{field} recorded", _nonempty(hyp.get(field)),
                f"missing {field}", "hyp DIR --mechanism ... --prediction ... --falsifier ...")
    elif stage == "design":
        design_pregs = [p for p in preregs if p.get("stage") == "design"]
        chk("decision rule pre-registered",
            any(_nonempty(p.get("prediction")) and _nonempty(p.get("decision_rule")) for p in design_pregs),
            "no pre-registered rule: any result will read as support",
            "prereg add DIR --stage design --prediction ... --decision-rule ...")
        base = _current(state, "baselines")
        chk("baseline named with a locator",
            any(_nonempty(b.get("name")) and _nonempty(b.get("locator")) for b in base),
            f"{len(base)} baseline(s)",
            "baseline DIR --name ... --locator ...")
        proto = state.get("protocol") or {}
        missing = [f for f in ("data", "split", "metric", "runs") if not _nonempty(proto.get(f))]
        chk("protocol fields complete", not missing,
            f"missing: {', '.join(missing) if missing else 'none'}",
            "protocol DIR --data ... --split ... --metric ... --runs ...")
    elif stage == "pilot":
        pilots = [r for r in runs if r.get("phase") == "pilot"]
        latest = pilots[-1] if pilots else {}
        verdict = latest.get("verdict") or "missing"
        hint = {"revise": "back DIR --to design --reason ...",
                "kill": "stop this line or reframe with back DIR --to hypothesis --reason ..."}
        chk("latest pilot justifies a full run",
            _nonempty(latest.get("command")) and _nonempty(latest.get("outcome")) and verdict == "keep",
            f"{len(pilots)} pilot run(s), latest verdict: {verdict}",
            hint.get(verdict, "run DIR --phase pilot --command ... --outcome ... --verdict keep|revise|kill"))
    elif stage == "run":
        full = [r for r in runs if r.get("phase") == "full"]
        good = [r for r in full if _nonempty(r.get("command")) and _nonempty(r.get("outcome")) and
                (_nonempty(r.get("seed")) or _nonempty(r.get("config")))]
        chk("a full run records its inputs and outcome", bool(good),
            f"{len(full)} full run(s), {len(good)} with command, seed/config and outcome",
            "run DIR --phase full --command ... --seed ... --outcome ...")
    elif stage == "analysis":
        measured = [c for c in claims if c["status"] in NEEDS_EVIDENCE and not c.get("needs_review")]
        chk("a claim carries evidence", any(c["status"] != "retired" and _has_evidence(c) for c in measured),
            f"{len(measured)} claim(s) at tested-or-beyond",
            "claim add DIR --text ...; claim set DIR --id C1 --status tested --evidence <path:line>")
        naked = [c["id"] for c in measured if not _has_evidence(c)]
        chk("no measured claim without evidence", not naked,
            f"claims without evidence: {', '.join(naked) if naked else 'none'}",
            "claim set DIR --id <id> --evidence <locator>")
    elif stage == "write":
        chk("a draft artifact exists",
            any(a.get("kind") in ("draft", "manuscript") and _nonempty(a.get("path")) for a in artifacts),
            f"{len(artifacts)} artifact(s)",
            "artifact DIR --path draft/paper.md --kind draft")
        uncompared = [p["id"] for p in preregs if not p.get("observed")]
        chk("pre-registered predictions were compared to outcomes", not uncompared,
            f"uncompared: {', '.join(uncompared) if uncompared else 'none'}",
            "prereg compare DIR --id P1 --observed ... --matched yes|no|partial",
            severity="advisory")
    if stage in ("red_team", "submit"):
        reviews = _current(state, "reviews")
        if not reviews:
            chk("an adversarial review exists", False, "no review recorded",
                "review DIR --blocking N --major N --minor N")
        else:
            unresolved = [str(r['round']) for r in reviews if r["blocking"] != r["blocking_resolved"]]
            chk("no unresolved blocking finding", not unresolved,
                f"unresolved rounds: {', '.join(unresolved) or 'none'}",
                "review DIR --action resolve --round <n> --blocking <resolved>")
    if stage == "submit":
        venue = state.get("venue") or {}
        missing = [f for f in ("name", "year", "track", "source", "checked")
                   if not _nonempty(venue.get(f))]
        chk("venue pinned with a source and date", not missing,
            f"missing: {', '.join(missing) if missing else 'none'}",
            "venue DIR --name ... --year ... --track ... --source <url> --checked YYYY-MM-DD")
        items = _current(state, "checklist")
        bad = [i["item"] for i in items if i.get("status") not in ("pass", "waived")
               or not _nonempty(i.get("evidence"))]
        names = {i["item"].strip().casefold() for i in items if _nonempty(i["item"])}
        chk("checklist items pass or are explicitly waived", len(names) >= 3 and not bad,
            f"{len(items)} item(s); failing: {', '.join(bad) if bad else 'none'}",
            "checklist DIR --item 'page limit' --status pass --evidence ...")

    if STAGE_INDEX[stage] >= STAGE_INDEX["claim"]:
        chk("at least one claim selected for the draft", any(c.get("asserted") for c in claims),
            "mark the claims the paper will report, including negative findings",
            "claim set DIR --id <id> --asserted")
        issues = [f"{c['id']} ({problem})" for c in claims if c.get("asserted")
                  if (problem := _claim_problem(c, preregs))]
        chk("no asserted claim is left unadjudicated or inconsistent", not issues,
            ", ".join(issues) or "all asserted claims adjudicated",
            "claim set DIR --id <id> --status <verdict> --evidence <locator> or --unassert")

    # An assumed gap is not re-checked by later stages' gates, so warn about it
    # on every gate until it is verified. Otherwise the assumption is forgotten
    # between `gap` and `submit`.
    gap = state.get("gap") or {}
    if stage not in ("intake", "question", "prior_art", "gap") and _nonempty(gap.get("text")) \
            and (gap.get("status") != "verified" or not _nonempty(gap.get("basis"))):
        chk("the gap is still assumed, not verified", False,
            f"status={gap.get('status') or 'missing'}; an assumed gap may not carry a paper",
            "gap DIR --status verified --basis <locators>", severity="advisory")

    blocking = [c for c in checks if not c["ok"] and c["severity"] == "block"]
    advisory = [c for c in checks if not c["ok"] and c["severity"] == "advisory"]
    return {
        "stage": stage,
        "status": "fail" if blocking else ("advisory" if advisory else "pass"),
        "scope": "ledger records only; scientific soundness is not checked here",
        "checks": checks,
        "blocking": len(blocking),
        "advisory": len(advisory),
    }


def consistency(state: dict) -> list[dict]:
    """Invariants that must hold in every stage."""
    findings: list[dict] = []

    def add(sev, msg, fix=""):
        findings.append({"severity": sev, "finding": msg, "fix": fix})

    for claim in state.get("claims") or []:
        if claim["status"] in NEEDS_EVIDENCE and not _has_evidence(claim):
            add("major", f"{claim['id']} is {claim['status']} with no evidence locator",
                "claim set DIR --id %s --evidence <locator>" % claim["id"])
        if claim.get("asserted") and claim["status"] == "proposed":
            add("blocking", f"{claim['id']} is asserted in the deliverable but never tested",
                "test it, or drop the assertion")
        elif claim.get("asserted") and (problem := _claim_problem(claim, _current(state, "prereg"))):
            add("blocking", f"{claim['id']} is asserted but {problem}",
                "adjudicate it against the evidence, or drop the assertion")
    for prereg in _current(state, "prereg"):
        if not _nonempty(prereg.get("decision_rule")):
            add("major", f"{prereg['id']} has no decision rule; the outcome cannot contradict it")
    gap = state.get("gap") or {}
    if _nonempty(gap.get("text")) and (gap.get("status") != "verified" or not _nonempty(gap.get("basis"))):
        add("minor", "the gap is assumed, not verified",
            "gap DIR --status verified --basis <locators>")
    for branch in state.get("branches") or []:
        if branch.get("state") == "open" and not _nonempty(branch.get("kill_criteria")):
            add("major", f"branch {branch['id']} is open with no kill criteria",
                "it will be explored until the budget runs out, not until it is decided")
    for decision in state.get("decisions") or []:
        if not _nonempty(decision.get("reversal")):
            add("minor", f"decision {decision['id']} records no condition that would reverse it")
    history = state.get("history") or []
    refreshed_from = len(STAGES)
    for entry in reversed(history):
        if entry["gate"] != "back":
            continue
        index = STAGE_INDEX.get(entry["to"], 0)
        if "previous_records" in entry:
            refreshed_from = min(refreshed_from, index)
        elif index < refreshed_from:
            add("major", "legacy re-entry recorded without automatic invalidation",
                "inspect old evidence and reviews against the current design; "
                "use back with a reason to refresh affected stages if needed")
            break
    for entry in history:
        if (entry.get("gate") == "fail" or entry.get("skipped")) and not entry.get("note"):
            why = "a failing gate" if entry.get("gate") == "fail" else f"skipped {', '.join(entry['skipped'])}"
            add("major", f"stage moved {entry['from']} -> {entry['to']} with {why} and no note",
                "record why the transition was overridden")
    return findings


# ------------------------------------------------------------------ commands

def cmd_init(args):
    project = Path(args.dir).resolve()
    if not args.force:
        if (project / STATE_FILE).exists():
            die(f"{project / STATE_FILE} already exists. Use `next` to resume the project.")
        if (project / DIGEST_FILE).exists():
            die(f"{project / DIGEST_FILE} already exists. Locate or restore {STATE_FILE} before resuming.")
    project.mkdir(parents=True, exist_ok=True)
    for sub in ("q", "prior-art", "design", "runs", "analysis", "draft", "review", "submit"):
        (project / sub).mkdir(exist_ok=True)
    state = {
        "schema": SCHEMA,
        "id": args.id or project.name,
        "created": now(),
        "updated": now(),
        "stage": "intake",
        "question": {"text": args.question or "", "falsifier": args.falsifier or "",
                     "scope": args.scope or ""},
        "prior_art": [], "gap": {}, "hypothesis": {}, "protocol": {}, "baselines": [],
        "prereg": [], "runs": [], "claims": [], "decisions": [], "branches": [],
        "artifacts": [], "reviews": [], "venue": {}, "checklist": [],
        "history": [{"at": now(), "from": None, "to": "intake", "gate": "pass", "note": "created"}],
        "journal": [{"at": now(), "event": "project created"}],
    }
    save(project, state)
    print(f"initialised {project}")
    print(f"  ledger   {project / STATE_FILE}")
    print(f"  digest   {project / DIGEST_FILE}")
    gate = evaluate_gate(state, "intake")
    if gate["status"] == "fail":
        print("next: `next` lists what the intake gate needs, then `advance --to question`")
    else:
        print("next: `advance --to question`")


def cmd_set_question(args):
    project = Path(args.dir).resolve()
    state = load(project)
    q = dict(state.get("question") or {"text": "", "falsifier": "", "scope": ""})
    if args.text is not None:
        q["text"] = args.text
    if args.falsifier is not None:
        q["falsifier"] = args.falsifier
    if args.scope is not None:
        q["scope"] = args.scope
    if not _nonempty(q.get("text")):
        die("`set-question` needs --text when no question is recorded yet")
    if q != state.get("question") and STAGE_INDEX[state["stage"]] > STAGE_INDEX["question"]:
        die("go back to question with a reason before changing the question or its scope")
    state["question"] = q
    save(project, state)
    print("question set")


def _record(state, kind, record):
    state.setdefault(kind, []).append(record)
    state.setdefault("journal", []).append({"at": now(), "event": f"{kind}: {record.get('id') or record.get('item') or 'entry'}"})


def cmd_prior(args):
    project = Path(args.dir).resolve()
    state = load(project)
    existing = state.setdefault("prior_art", [])
    key = _locator_key(args.locator)
    if not key:
        die("prior needs a work locator")
    duplicate = next((p for p in _current(state, "prior_art") if _locator_key(p["locator"]) == key), None)
    if duplicate is not None:
        die(f"prior art {duplicate['id']} already records {args.work} at {args.locator}; "
            f"`prior` records one work per locator")
    _record(state, "prior_art", {
        "id": f"W{len(existing) + 1}", "work": args.work, "relation": args.relation,
        "locator": args.locator, "note": args.note or "", "at": now(),
    })
    save(project, state)
    print(f"prior art recorded ({len(_current(state, 'prior_art'))} total)")


def cmd_gap(args):
    project = Path(args.dir).resolve()
    state = load(project)
    gap = dict(state.get("gap") or {"text": "", "status": "", "basis": ""})
    if args.text is not None:
        gap["text"] = args.text
    if args.status is not None:
        gap["status"] = args.status
    if args.basis is not None:
        gap["basis"] = args.basis
    if not _nonempty(gap.get("text")):
        die("`gap` needs --text when no gap is recorded yet")
    if gap["status"] == "verified" and not _nonempty(args.basis):
        die("a verified gap needs --basis pointing to the sources actually checked")
    if (state.get("gap", {}).get("text") and gap["text"] != state["gap"]["text"]
            and STAGE_INDEX[state["stage"]] > STAGE_INDEX["gap"]):
        die("go back to gap with a reason before changing the gap statement")
    gap["at"] = now()
    state["gap"] = gap
    save(project, state)
    if gap["status"] != "verified":
        print("recorded as assumed. An assumed gap may not carry a paper; verify it before design.")
    else:
        print("gap recorded as verified")


def cmd_hyp(args):
    project = Path(args.dir).resolve()
    state = load(project)
    if STAGE_INDEX[state["stage"]] > STAGE_INDEX["hypothesis"] and state.get("hypothesis"):
        die("go back to hypothesis with a reason before replacing it")
    state["hypothesis"] = {"mechanism": args.mechanism, "prediction": args.prediction,
                           "falsifier": args.falsifier, "at": now()}
    save(project, state)
    print("hypothesis recorded")


def cmd_protocol(args):
    project = Path(args.dir).resolve()
    state = load(project)
    if any(r["phase"] == "full" for r in _current(state, "runs")) or (
            STAGE_INDEX[state["stage"]] > STAGE_INDEX["design"] and state.get("protocol")):
        die("go back to design with a reason before changing the protocol")
    state["protocol"] = {"data": args.data, "split": args.split, "metric": args.metric,
                         "runs": args.runs, "at": now()}
    save(project, state)
    print("protocol recorded")


def cmd_baseline(args):
    project = Path(args.dir).resolve()
    state = load(project)
    _record(state, "baselines", {"name": args.name, "locator": args.locator,
                                 "note": args.note or "", "at": now()})
    save(project, state)
    print("baseline recorded")


def cmd_prereg(args):
    project = Path(args.dir).resolve()
    state = load(project)
    items = state.setdefault("prereg", [])
    if args.action == "add":
        if any(run["phase"] == "full" for run in _current(state, "runs")):
            die("a full run is already recorded. Log post-hoc analyses as exploratory, "
                "or go back to design for a new prospective test")
        pid = args.id or f"P{len(items) + 1}"
        if any(p["id"] == pid for p in items):
            die(f"prereg {pid} already exists")
        if not _nonempty(args.prediction):
            die("a pre-registration needs --prediction; it is the observation to be tested")
        if not _nonempty(args.decision_rule):
            die("a pre-registration needs --decision-rule; without it any result reads as support")
        items.append({"id": pid, "stage": args.stage, "prediction": args.prediction,
                      "decision_rule": args.decision_rule, "at": now(),
                      "observed": None, "matched": None})
        save(project, state)
        print(f"pre-registered {pid}")
        return 0
    if args.action == "compare":
        if not args.id:
            die("`prereg compare` needs --id")
        target = next((p for p in items if p["id"] == args.id), None)
        if target is None:
            die(f"no prereg {args.id}")
        if target.get("superseded"):
            die(f"{args.id} belongs to an earlier design")
        if target.get("observed"):
            die(f"{args.id} was already compared. Log any correction with its reason, "
                "or go back to run for a fresh sample")
        if not _nonempty(args.observed):
            die("`prereg compare` needs --observed")
        if args.matched is None:
            die("`prereg compare` needs --matched yes|no|partial")
        if target.get("stage") == "design" and not any(r["phase"] == "full" for r in _current(state, "runs")):
            die("a design prediction must be compared against a recorded full run")
        target.update(observed=args.observed, matched=args.matched, compared_at=now())
        save(project, state)
        print(f"{args.id} compared: matched={args.matched}")
        if args.matched == "no":
            print("the prediction failed. That is a result: record what it rules out "
                  "before touching the protocol.")
        return 0
    for p in items:
        flag = " (superseded)" if p.get("superseded") else ""
        print(f"{p['id']} [{p['stage']}] {p['prediction'][:60]} -> matched={p.get('matched')}{flag}")
    return 0


def cmd_claim(args):
    project = Path(args.dir).resolve()
    state = load(project)
    claims = state.setdefault("claims", [])
    after_claim = STAGE_INDEX[state["stage"]] > STAGE_INDEX["claim"]
    if args.prereg:
        valid = {p["id"] for p in _current(state, "prereg")}
        for pid in args.prereg:
            if pid not in valid:
                die(f"no active prereg {pid}")
    if any(not _nonempty(item) for item in args.evidence or []):
        die("--evidence needs a non-empty locator")
    if args.action == "add":
        if after_claim and args.asserted:
            die("go back to claim before selecting a new claim for the draft")
        if not _nonempty(args.text):
            die("`claim add` needs --text; the claim text is the unit of scientific output")
        cid = args.id or f"C{len(claims) + 1}"
        if any(c["id"] == cid for c in claims):
            die(f"claim {cid} already exists")
        if args.status or args.evidence:
            die("claim add creates a proposal; use claim set to attach evidence and set its status")
        claims.append({"id": cid, "text": args.text or "", "status": "proposed",
                       "scope": args.scope or "", "falsifier": args.falsifier or "",
                       "prereg": args.prereg or [],
                       "evidence": [], "asserted": bool(args.asserted), "at": now()})
        save(project, state)
        print(f"claim {cid} added as proposed")
        if not args.asserted:
            print("not asserted: it is not in the deliverable yet (--asserted when it is)")
        return 0
    if args.action == "list":
        if not claims:
            print("no claims recorded")
            return 0
        for c in claims:
            mark = "*" if c.get("asserted") else " "
            flag = " (needs review)" if c.get("needs_review") else ""
            print(f"{mark}{c['id']:4} {c['status']:14} "
                  f"ev={len(c.get('evidence') or []):<2} {c['text'][:70]}{flag}")
        return 0
    if not args.id:
        die("`claim set` needs --id; `claim list` shows the ids")
    target = next((c for c in claims if c["id"] == args.id), None)
    if target is None:
        die(f"no claim {args.id}; `claim list` shows the ids")
    original = deepcopy(target)
    if target.get("needs_review") and args.evidence and args.status not in NEEDS_EVIDENCE:
        die("supply --status with --evidence when reassessing this claim")
    if args.prereg:
        current = [pid for pid in target.get("prereg", []) if pid in valid]
        target["prereg"] = list(dict.fromkeys(current + args.prereg))
    for field in ("text", "scope", "falsifier"):
        value = getattr(args, field)
        if value is not None and target.get(field) != value:
            if target["status"] in NEEDS_EVIDENCE or target["evidence"]:
                die("a measured claim cannot change its meaning; add the revised claim under a new id")
            target[field] = value
    if args.status:
        if args.status == "tested" and not (args.evidence or _has_evidence(target)):
            die("moving to tested needs --evidence; an untested claim cannot be 'tested'")
        if args.status in TERMINAL and not (args.evidence or _has_evidence(target)):
            die(f"{args.status} needs evidence; a withdrawn claim still needs the "
                f"record of what was withdrawn and why")
        # A status change never silently clears `asserted`: an asserted claim
        # that comes out contradicted is still in the deliverable, and the paper
        # may be the negative result. Use --unassert to drop it.
        if target.get("needs_review") and args.status in NEEDS_EVIDENCE:
            if not args.evidence:
                die("reassessing a claim after re-entry requires an explicit --evidence locator")
            target["evidence"] = []
            target.pop("needs_review")
        target["status"] = args.status
    if args.evidence:
        bucket = target.setdefault("evidence", [])
        for locator in args.evidence:
            if locator not in bucket:
                bucket.append(locator)
    if args.asserted is not None:
        target["asserted"] = args.asserted
    if after_claim and (original.get("asserted") or target.get("asserted")) and target != original:
        die("go back to claim with a reason before changing a reported claim or its evidence")
    if (target["status"] == "supported" and (args.status or args.prereg or args.asserted)
            and (problem := _claim_problem(target, _current(state, "prereg")))):
        die(f"{args.id} cannot be supported: {problem}")
    target["updated"] = now()
    save(project, state)
    flag = " (asserted)" if target.get("asserted") else ""
    print(f"{args.id}: {target['status']}{flag}, "
          f"{len(target['evidence'])} evidence locator(s)")
    if target["status"] == "contradicted" and target.get("asserted"):
        print("asserted and contradicted: write it as the negative result, "
              "not as a hedged positive one")
    return 0


def cmd_decision(args):
    project = Path(args.dir).resolve()
    state = load(project)
    items = state.setdefault("decisions", [])
    did = f"D{len(items) + 1}"
    items.append({"id": did, "topic": args.topic, "chosen": args.chosen,
                  "rejected": args.rejected or [], "why": args.why or "",
                  "reversal": args.reversal or "", "at": now()})
    save(project, state)
    print(f"decision {did} recorded")
    if not args.reversal:
        print("no reversal condition given; this decision will be unfalsifiable in review")


def cmd_branch(args):
    project = Path(args.dir).resolve()
    state = load(project)
    branches = state.setdefault("branches", [])
    if args.action == "add":
        if not _nonempty(args.question):
            die("`branch add` needs --question")
        opened = [b for b in branches if b.get("state") == "open"]
        if len(opened) >= MAX_OPEN_BRANCHES:
            die(f"{len(opened)} branches are already open; close one before opening another. "
                f"An unbounded set of open directions is how the budget gets consumed "
                f"instead of decided.")
        bid = f"B{len(branches) + 1}"
        branches.append({"id": bid, "question": args.question,
                         "kill_criteria": args.kill_criteria or "",
                         "budget": args.budget or "", "state": "open", "at": now()})
        save(project, state)
        print(f"branch {bid} opened")
        if not args.kill_criteria:
            print("no kill criteria: this branch has no stopping rule and will consume the budget")
        return 0
    if not args.id:
        die("`branch set` needs --id")
    if not args.state:
        die("`branch set` needs --state")
    target = next((b for b in branches if b["id"] == args.id), None)
    if target is None:
        die(f"no branch {args.id}")
    if args.state == "open" and target.get("state") != "open":
        opened = [b for b in branches if b.get("state") == "open"]
        if len(opened) >= MAX_OPEN_BRANCHES:
            die(f"{len(opened)} branches are already open; close one before reopening {args.id}")
    target["state"] = args.state
    if args.state == "open":
        target.pop("closed_at", None)
    else:
        target["closed_at"] = now()
    save(project, state)
    print(f"{args.id} -> {args.state}")
    return 0


def cmd_run(args):
    project = Path(args.dir).resolve()
    state = load(project)
    runs = state.setdefault("runs", [])
    if args.phase == "full" and args.verdict:
        die("--verdict applies only to pilot runs")
    if args.phase == "full" and any(p.get("observed") and p.get("stage") == "design"
                                    for p in _current(state, "prereg")):
        die("the design comparison is already recorded. Re-enter run with a reason "
            "for a fresh sample, or log an exploratory observation separately")
    rid = f"R{len(runs) + 1}"
    runs.append({"id": rid, "phase": args.phase, "command": args.command or "",
                 "seed": args.seed or "", "config": args.config or "",
                 "outcome": args.outcome or "", "verdict": args.verdict or "",
                 "at": now()})
    save(project, state)
    print(f"run {rid} recorded ({args.phase})")
    return 0


def cmd_artifact(args):
    project = Path(args.dir).resolve()
    state = load(project)
    artifacts = state.setdefault("artifacts", [])
    if args.kind in ("draft", "manuscript"):
        _invalidate_from(state, "red_team")
    artifacts.append({"path": args.path, "kind": args.kind,
                      "note": args.note or "", "at": now()})
    save(project, state)
    print(f"artifact recorded: {args.path} ({args.kind})")


def cmd_review(args):
    project = Path(args.dir).resolve()
    state = load(project)
    if args.blocking < 0 or args.major < 0 or args.minor < 0:
        die("review counts (--blocking, --major, --minor) cannot be negative")
    reviews = state.setdefault("reviews", [])
    if args.action == "resolve":
        if not reviews:
            die("no review rounds recorded")
        round_no = args.round if args.round is not None else reviews[-1]["round"]
        target = next((r for r in reviews if r["round"] == round_no), None)
        if target is None:
            die(f"no review round {round_no}")
        if target.get("superseded"):
            die(f"review round {round_no} belongs to an earlier draft")
        if args.blocking > target["blocking"]:
            die(f"cannot resolve more than {target['blocking']} blocking findings")
        target["blocking_resolved"] = int(args.blocking or 0)
        target["resolved_at"] = now()
        save(project, state)
        print(f"round {round_no}: {target['blocking_resolved']}/{target['blocking']} blocking resolved")
        return 0
    if args.round is not None and any(r["round"] == args.round for r in reviews):
        die(f"review round {args.round} already exists; "
            f"--action resolve updates it, a new round gets the next number")
    round_no = args.round if args.round is not None else max((r["round"] for r in reviews), default=0) + 1
    if round_no < 1:
        die("review round must be positive")
    reviews.append({"round": round_no, "blocking": args.blocking,
                    "major": args.major, "minor": args.minor,
                    "blocking_resolved": 0, "note": args.note or "", "at": now()})
    save(project, state)
    print(f"review round {round_no} recorded: "
          f"{args.blocking} blocking / {args.major} major / {args.minor} minor")
    return 0


def cmd_venue(args):
    project = Path(args.dir).resolve()
    state = load(project)
    old = state.get("venue") or {}
    if old and any(old.get(field) != getattr(args, field) for field in ("name", "year", "track", "source")):
        _invalidate_from(state, "submit")
    state["venue"] = {"name": args.name, "year": args.year, "track": args.track,
                      "source": args.source, "checked": args.checked or now()[:10], "at": now()}
    save(project, state)
    print("venue pinned")


def cmd_checklist(args):
    project = Path(args.dir).resolve()
    state = load(project)
    if args.status == "waived" and not _nonempty(args.evidence):
        die("a waived item needs a reason in --evidence; silence is not a waiver")
    if args.status == "pass" and not _nonempty(args.evidence):
        die("a passing item needs --evidence identifying the check")
    items = state.setdefault("checklist", [])
    for item in _current(state, "checklist"):
        if item["item"].strip().casefold() == args.item.strip().casefold():
            item["superseded"] = True
    items.append({"item": args.item, "status": args.status,
                  "evidence": args.evidence or "", "at": now()})
    state["checklist"] = items
    save(project, state)
    print(f"checklist: {args.item} -> {args.status}")


def cmd_gate(args):
    project = Path(args.dir).resolve()
    state = load(project)
    stage = args.stage or state["stage"]
    result = evaluate_gate(state, stage)
    if args.json:
        # --json exits 0 whenever the gate was evaluated, however it came out:
        # the payload carries the status, and a machine consumer that treats a
        # failing gate as a crashed command is wrong. A missing or corrupt
        # ledger still exits 2, because then no gate was evaluated at all.
        print_json(result)
        return 0
    print(f"gate {stage}: {result['status'].upper()} "
          f"({result['blocking']} blocking, {result['advisory']} advisory)")
    print(f"scope: {result['scope']}")
    for check in result["checks"]:
        mark = "ok  " if check["ok"] else ("FAIL" if check["severity"] == "block" else "warn")
        print(f"  [{mark}] {check['check']}: {check['detail']}")
        if not check["ok"] and check["hint"]:
            print(f"         -> {check['hint']}")
    return 0 if result["status"] != "fail" else 1


def cmd_advance(args):
    project = Path(args.dir).resolve()
    state = load(project)
    target = args.to
    if target not in STAGE_INDEX:
        die(f"unknown stage {target!r}; one of {', '.join(STAGES)}")
    current = state["stage"]
    if STAGE_INDEX[target] <= STAGE_INDEX[current]:
        die(f"cannot advance {current} -> {target}; use `back` for a re-entry")
    # Leaving a stage requires that stage's deliverable, not the next one's.
    gate = evaluate_gate(state, current)
    # Skipping a stage is an unverified transition by definition: the gate of
    # each skipped stage never ran. It is recorded as such rather than allowed
    # silently, and it is never a way to reach a stage whose own gate failed.
    skipped = STAGES[STAGE_INDEX[current] + 1:STAGE_INDEX[target]]
    if gate["status"] == "fail" and not args.force:
        print(f"cannot leave {current}: gate FAIL")
        for check in gate["checks"]:
            if not check["ok"] and check["severity"] == "block":
                print(f"  FAIL {check['check']}: {check['detail']}")
                if check["hint"]:
                    print(f"       -> {check['hint']}")
        return 1
    if skipped and not args.force:
        print(f"cannot skip {', '.join(skipped)}: use `back` to return, or "
              f"`advance --to {skipped[0]}` to take the stages in order")
        return 1
    if gate["status"] == "fail" or skipped:
        why = "a failing gate" if gate["status"] == "fail" else f"skipped {', '.join(skipped)}"
        print(f"WARNING: leaving {current} on {why}. The transition is recorded as unverified.")
    state["history"].append({"at": now(), "from": current, "to": target,
                             "gate": gate["status"], "note": args.note or "",
                             "skipped": skipped})
    state.setdefault("journal", []).append(
        {"at": now(), "event": f"stage {current} -> {target} ({gate['status']})"})
    state["stage"] = target
    save(project, state)
    print(f"stage: {target} (left {current}, gate {gate['status']})")
    return 0


def cmd_back(args):
    project = Path(args.dir).resolve()
    state = load(project)
    target = args.to
    if target not in STAGE_INDEX:
        die(f"unknown stage {target!r}")
    last = state["history"][-1]
    # Old back edges changed only the stage. An explicit replay can retire
    # the old evidence without sending the project back an extra stage.
    refresh_legacy = (target == state["stage"] and last["gate"] == "back"
                      and last["to"] == target and "previous_records" not in last)
    if STAGE_INDEX[target] >= STAGE_INDEX[state["stage"]] and not refresh_legacy:
        die(f"`back` moves to an earlier stage; {target} is not before {state['stage']}")
    if not args.reason:
        die("a back-edge needs --reason; an unexplained re-entry is how work gets lost")
    cost = BACK_EDGES.get((state["stage"], target), "")
    previous = _invalidate_from(state, target)
    state["history"].append({"at": now(), "from": state["stage"], "to": target,
                             "gate": "back", "note": args.reason,
                             "previous_records": previous,
                             "known_reentry": bool(cost)})
    state.setdefault("journal", []).append(
        {"at": now(), "event": f"back-edge {state['stage']} -> {target}: {args.reason}"})
    state["stage"] = target
    save(project, state)
    print(f"stage: {target} (back-edge recorded)")
    print(f"reason: {args.reason}")
    if cost:
        print(f"this is a known re-entry: {cost}")
    return 0


def cmd_next(args):
    project = Path(args.dir).resolve()
    state = load(project)
    gate = evaluate_gate(state, state["stage"])
    print(f"stage {state['stage']} | gate {gate['status']}")
    blockers = [c for c in gate["checks"] if not c["ok"] and c["severity"] == "block"]
    advisories = [c for c in gate["checks"] if not c["ok"] and c["severity"] == "advisory"]
    if blockers:
        print("clear these to leave this stage, in order:")
        for check in blockers + advisories:
            tag = "must" if check["severity"] == "block" else "should"
            print(f"  [{tag}] {check['check']}: {check['detail']}")
            if check["hint"]:
                print(f"        {check['hint']}")
        return 0
    if advisories:
        print("advisory warnings (not blocking):")
        for check in advisories:
            print(f"  [should] {check['check']}: {check['detail']}")
            if check["hint"]:
                print(f"        {check['hint']}")
    idx = STAGE_INDEX[state["stage"]]
    if idx + 1 >= len(STAGES):
        print("Final stage: verify the actual package and run check. "
              "This gate does not authorize submission.")
        return 0
    nxt = STAGES[idx + 1]
    print(f"gate clear.\nadvance with: advance DIR --to {nxt}")
    nxt_gate = evaluate_gate(state, nxt)
    if nxt_gate["blocking"]:
        print(f"\n`{nxt}` will then need:")
        for check in nxt_gate["checks"]:
            if not check["ok"] and check["severity"] == "block":
                print(f"  - {check['check']}: {check['hint'] or check['detail']}")
    return 0


def cmd_check(args):
    project = Path(args.dir).resolve()
    state = load(project)
    findings = consistency(state)
    if args.json:
        print_json(findings)
    else:
        if not findings:
            print("consistent. No invariant violated in the ledger.")
        for f in findings:
            print(f"[{f['severity']:8}] {f['finding']}")
            if f["fix"]:
                print(f"           fix: {f['fix']}")
        print("scope: ledger records only; scientific soundness is not checked here.")
    worst = any(f["severity"] == "blocking" for f in findings)
    return 1 if worst else 0


def cmd_show(args):
    project = Path(args.dir).resolve()
    state = load(project)
    if args.json:
        print_json(state)
        return 0
    sys.stdout.write(render_digest(state))
    gate = evaluate_gate(state, state["stage"])
    print(f"gate {state['stage']}: {gate['status']} "
          f"({gate['blocking']} blocking, {gate['advisory']} advisory)")
    if state.get("history"):
        print("\nrecent transitions:")
        for entry in state["history"][-5:]:
            note = f" - {entry['note'][:60]}" if entry.get("note") else ""
            print(f"  {entry['at'][:19]} {str(entry['from']) or '-':>11} -> {entry['to']:<12} "
                  f"[{entry['gate']}]{note}")
    return 0


def cmd_log(args):
    project = Path(args.dir).resolve()
    state = load(project)
    state.setdefault("journal", []).append({"at": now(), "event": args.event})
    save(project, state)
    print("logged")
    return 0


# ---------------------------------------------------------------------- entry

# Subcommands whose first positional is an action, plus the positional that
# follows it. `prereg add P1` is the canonical form; `prereg P1 add` is accepted
# because the argument order is easy to write the other way round, and an
# argparse error on a command the docs print verbatim reads as a broken tool.
ACTION_COMMANDS = {
    "prereg": ("add", "compare", "list"),
    "claim": ("add", "set", "list"),
    "branch": ("add", "set"),
}


def _normalize_argv(argv: list[str]) -> list[str]:
    """Move a leading directory argument after the action.

    `prereg <dir> add ...` -> `prereg add <dir> ...`, for the three subcommands
    that take an action. Anything already in canonical order is untouched.
    """
    if not argv or argv[0] not in ACTION_COMMANDS:
        return argv
    actions = ACTION_COMMANDS[argv[0]]
    for index, token in enumerate(argv[1:], start=1):
        if token.startswith("-"):
            return argv
        if token in actions:
            return argv
        # First non-flag token is not an action: it is the directory.
        if len(argv) > index + 1 and argv[index + 1] in actions:
            return [argv[0], argv[index + 1], token, *argv[index + 2:]]
        return argv
    return argv


def build_parser():
    parser = argparse.ArgumentParser(
        prog="research_state.py",
        description="Research loop state machine. Ledger at <project>/research.json.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add(name, func, help_text):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("dir", help="project directory (contains research.json)")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        p.set_defaults(func=func)
        return p

    def add_multi(name, func, help_text, actions, default_action=None):
        """`cmd [action] <dir> --flags`.

        `action` is a plain positional followed by the directory. Making it
        optional with nargs='?' would let argparse swallow the directory as the
        action whenever flags intervene, so a default action is resolved from
        `--action` instead.
        """
        p = sub.add_parser(name, help=help_text)
        if default_action is None:
            p.add_argument("action", choices=actions)
        else:
            p.add_argument("--action", choices=actions, default=default_action,
                           dest="action", help=f"default: {default_action}")
        p.add_argument("dir", help="project directory (contains research.json)")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        p.set_defaults(func=func)
        return p

    p = add("init", cmd_init, "create a project ledger and directory skeleton")
    p.add_argument("--question")
    p.add_argument("--falsifier")
    p.add_argument("--scope")
    p.add_argument("--id")
    p.add_argument("--force", action="store_true", help="overwrite the existing ledger and summary with a new project")

    p = add("set-question", cmd_set_question, "record or replace the research question")
    p.add_argument("--text")
    p.add_argument("--falsifier")
    p.add_argument("--scope")

    p = add("prior", cmd_prior, "record a located work and its relation")
    p.add_argument("--work", required=True)
    p.add_argument("--relation", required=True,
                   choices=["closest", "competitor", "contradicts", "background", "enabling"])
    p.add_argument("--locator", required=True)
    p.add_argument("--note")

    p = add("gap", cmd_gap, "record the gap and whether it is verified")
    p.add_argument("--text")
    p.add_argument("--status", required=True, choices=["verified", "assumed"])
    p.add_argument("--basis")

    p = add("hyp", cmd_hyp, "record mechanism, prediction, falsifier")
    p.add_argument("--mechanism", required=True)
    p.add_argument("--prediction", required=True)
    p.add_argument("--falsifier", required=True)

    p = add("protocol", cmd_protocol, "record data, split, metric, run count")
    for flag in ("data", "split", "metric", "runs"):
        p.add_argument(f"--{flag}", required=True)

    p = add("baseline", cmd_baseline, "record one baseline and where it is documented")
    p.add_argument("--name", required=True)
    p.add_argument("--locator", required=True)
    p.add_argument("--note")

    p = add_multi("prereg", cmd_prereg, "add, compare, or list pre-registered predictions",
                  ["add", "compare", "list"])
    p.add_argument("--id")
    p.add_argument("--stage", default="design")
    p.add_argument("--prediction")
    p.add_argument("--decision-rule", dest="decision_rule")
    p.add_argument("--observed")
    p.add_argument("--matched", choices=["yes", "no", "partial"])

    p = add_multi("claim", cmd_claim, "add, set, or list claims", ["add", "set", "list"])
    p.add_argument("--id")
    p.add_argument("--text")
    p.add_argument("--status", choices=CLAIM_STATUS)
    p.add_argument("--evidence", action="append")
    p.add_argument("--prereg", action="append",
                   help="necessary prediction for this claim (repeatable); supported requires matched=yes")
    p.add_argument("--falsifier")
    p.add_argument("--scope")
    p.add_argument("--asserted", dest="asserted", action="store_true", default=None)
    p.add_argument("--unassert", dest="asserted", action="store_false")

    p = add("decision", cmd_decision, "record a fork, what was rejected, and what would reverse it")
    p.add_argument("--topic", required=True)
    p.add_argument("--chosen", required=True)
    p.add_argument("--rejected", action="append")
    p.add_argument("--why")
    p.add_argument("--reversal")

    p = add_multi("branch", cmd_branch, "open or close an exploration branch", ["add", "set"])
    p.add_argument("--id")
    p.add_argument("--question")
    p.add_argument("--kill-criteria", dest="kill_criteria")
    p.add_argument("--budget")
    p.add_argument("--state", choices=["open", "explored", "killed", "promoted"])

    p = add("run", cmd_run, "record an experiment run")
    p.add_argument("--phase", required=True, choices=["pilot", "full"])
    p.add_argument("--command")
    p.add_argument("--seed")
    p.add_argument("--config")
    p.add_argument("--outcome")
    p.add_argument("--verdict", choices=["keep", "revise", "kill"])

    p = add("artifact", cmd_artifact, "register a produced file")
    p.add_argument("--path", required=True)
    p.add_argument("--kind", required=True,
                   choices=["draft", "manuscript", "figure", "table", "analysis",
                            "bib", "review", "package", "data", "note"])
    p.add_argument("--note")

    p = add_multi("review", cmd_review, "record or resolve an adversarial review round",
                  ["add", "resolve"], default_action="add")
    p.add_argument("--round", type=int,
                   help="round number; omit to append the next one. Re-adding an "
                        "existing round is refused — use --action resolve to update it")
    p.add_argument("--blocking", type=int, default=0)
    p.add_argument("--major", type=int, default=0)
    p.add_argument("--minor", type=int, default=0)
    p.add_argument("--note")

    p = add("venue", cmd_venue, "pin the target venue with its source and date")
    for flag in ("name", "year", "track", "source", "checked"):
        p.add_argument(f"--{flag}", required=(flag in ("name", "year", "track", "source")))

    p = add("checklist", cmd_checklist, "record one submission check")
    p.add_argument("--item", required=True)
    p.add_argument("--status", required=True, choices=["pass", "fail", "unverified", "waived"])
    p.add_argument("--evidence")

    add("gate", cmd_gate, "evaluate a stage gate").add_argument("--stage", choices=STAGES)

    p = add("advance", cmd_advance, "advance to a later stage through its gate")
    p.add_argument("--to", required=True)
    p.add_argument("--force", action="store_true")
    p.add_argument("--note")

    p = add("back", cmd_back, "record a re-entry to an earlier stage")
    p.add_argument("--to", required=True)
    p.add_argument("--reason", required=True)

    add("next", cmd_next, "what to do now")
    add("check", cmd_check, "check ledger invariants")
    add("show", cmd_show, "print the digest")

    p = add("log", cmd_log, "append a journal note")
    p.add_argument("--event", required=True)

    return parser


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(_normalize_argv(sys.argv[1:] if argv is None else argv))
    for key, value in vars(args).items():
        if isinstance(value, str) and not value.strip():
            die(f"{key.replace('_', '-')} cannot be blank")
    return args.func(args) or 0


if __name__ == "__main__":
    raise SystemExit(main())
