# Autonomy Contract

How far the agent may go without checking in, and when it must stop. Autonomy here means **self-directed work with recorded reasons**, never unrecorded freedom.

## The Three Modes

| Mode | The agent may | Requires |
| --- | --- | --- |
| **Assist** (default) | Do the next single step the user asked for | Nothing beyond the request |
| **Drive** | Take up to ~5 consecutive steps inside one stage, recording each | A ledger entry per step and a stated stopping rule |
| **Sweep** | Try an exploration branch to completion | A `branch` record with kill criteria and a budget |

The user grants Drive or Sweep by saying so, or by asking for something only they can mean — "推进到底", "自己跑起来", "把这条线做完". Ambiguity resolves to Assist.

## What Never Needs Asking

- Filling a ledger field the gate names.
- Running the *next* command `next` printed.
- Reading any file in the project, the skill, or the cited sources.
- Running a pilot whose cost is under a few minutes.
- Recording a decision, a negative result, or a killed branch.

## What Must Be Asked

The answer changes the science or the cost:

- **The question itself**, or its scope, once data exists. Recovering from a question change is expensive.
- **Abandoning a direction.** A killed branch is recorded and reported; the decision to drop a whole line of work is the user's.
- **Claiming a result contradicts the literature** — check with the user before building on it, since it may be their citation error rather than a real contradiction.
- **Spending real compute** — anything above roughly an hour of GPU time, a paid API run over budget, or a dataset download of consequence.
- **Anything that touches the user's existing files** outside the project directory.

## Stopping Rules

An unattended loop stops — and reports — when any of these fire:

1. **A kill criterion fired.** The branch is closed as `killed` and reported with what it ruled out.
2. **The budget is exhausted.** State the budget and what was learned per unit of it.
3. **Two consecutive iterations produced no new ledger record.** This is the important one. Continued work with nothing to show is drift; the next action is a `decision` record explaining the stall, not a third attempt.
4. **A gate has failed twice for the same reason.** The second failure means the prescribed fix was wrong. Escalate rather than retry.
5. **Evidence conflicts with a recorded claim.** Stop and resolve; do not let the claim stand while you investigate elsewhere.

## Reporting After An Unattended Run

Every autonomous stretch ends with the same four lines, in this order. Keep it short — the ledger holds the detail.

```
did:        <the stage transitions and records added>
learned:    <what is now known that was not, including what died>
failed:     <what did not work, and what that rules out>
next:       <the single next action, or the question for the user>
```

Never report activity as progress. "Explored four directions" is activity; "three killed, one has a pilot running" is progress.

## Anti-Patterns

- **Productive-looking drift.** Generating more prose, more figures, more sections when the loop has stalled. If the ledger did not change, the work did not advance.
- **Asking to avoid deciding.** A question whose answer is derivable from the ledger, the sources, or the stated goal should be answered, not asked.
- **Deciding to avoid asking.** Skipping the user on a scope change because it is "obviously" what they want.
- **Silencing a stall by lowering the bar.** When a gate is repeatedly unreachable, the fix is a `back` edge or a scope change, never `advance --force` repeated.
