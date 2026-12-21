# Autonomy contract

The user's request determines the work. These modes describe the grant already given. They do not create new permissions.

| Mode | Scope | Record |
| --- | --- | --- |
| Assist | Complete the requested step or analysis, including routine checks | The requested deliverable. Respect read-only and plan-only constraints. |
| Drive | Progress through the requested stage or stages while the evidence permits | Key actions, outcomes and decisions in the authorized project ledger |
| Sweep | Explore a bounded branch | Open a branch with a question, stopping criterion and budget before committing resources |

For "推进到底" or "把这条线做完", identify the requested endpoint and any existing limits. A request to prepare a submission package ends at the package unless actual submission is authorized.

## Choosing actions

- Read relevant evidence and perform reversible checks within scope. Use the existing project conventions. A hint from `next` is a template to evaluate, never an instruction to run a command blindly.
- Check available budget, expected cost and authorization before launching jobs, downloading data, using paid APIs or transmitting material. A cheap pilot can still exceed the scope of a design-only request.
- Keep the original question, decision rule and supplied constraints visible. Where the evidence conflicts, check identities, versions, units and protocols. Record the disagreement even when it remains unresolved.
- Ask for a decision only when a consequential scope change, commitment or missing authorization exceeds the request. Continue independent work. Do not ask for facts the ledger or accessible sources already provide.

## Stopping rules

Pause the affected path and report the evidence when any of these occurs.

1. **Kill criterion met.** Record the outcome and close the branch. Distinguish a failed prediction, a broken test and a decision to abandon the larger project.
2. **Budget exhausted.** Record actual cost and remaining uncertainty. Do not silently extend the budget.
3. **Two iterations without a new substantive record.** Explain the stall and identify the next discriminating observation. Rewording a note adds no evidence.
4. **Same gate fails twice for the same reason.** Diagnose the cause and change the approach. Use `back` when earlier work needs revision. An authorized alternative may still be available.
5. **Evidence conflicts with a claim.** Suspend the affected assertion, preserve the original record and reassess before building on it.

These are agent decisions. The script enforces the cap of three open branches and records gate transitions. It cannot measure budgets or detect scientific disagreements in prose.

## Handoff

Summarize the records changed, findings with locators, closed branches, remaining budget and next decision. Follow the user's output format. Example:

> B2 closed after the matched split removed the gain (R4, analysis/split.md:12). One of three GPU-hours remains. C1 is now inconclusive. A held-out replication would distinguish split sensitivity from noise.
