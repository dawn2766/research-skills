# A research loop, not a checklist

A checklist tells an agent to consider related work, then design an experiment,
then write. The output looks complete and nothing in it can be wrong, because
nothing in it is checked.

This repository takes the opposite position. A research project is a sequence of
**claims that can fail**, and the only thing worth automating is the record of
which claim currently holds and on what evidence.

## The failure this prevents

An agent that can write will fill any gap in the story. Three ways:

**Narrative smoothing.** A test that half-worked becomes "we validate that…".
Nothing was rewritten dishonestly; each sentence is defensible in isolation. The
paper as a whole asserts more than the evidence supports. This is invisible
without a per-claim record, because the prose is the only artifact.

**Guardrail erosion.** A constraint is relaxed once for a good reason, then
again, and after five steps the claim rests on nothing. Each relaxation is
individually justifiable. The defence is a history that shows the relaxations
together.

**Scale substitution.** When the science stalls, the output grows: more
experiments, more related work, more sections. Volume reads as progress in every
other kind of work, and reads the same here unless something distinguishes
motion from advance.

## The three mechanisms

**A gate per stage.** Leaving a stage requires that stage's deliverable in the
ledger. The gate checks records, never quality — `gate pass` means "the record
exists", and every output says so. A gate that pretended to judge science would
be a gate you learn to satisfy, which is worse than no gate.

**Pre-registration.** The decision rule is written before the run and compared
after. This is the highest-value mechanism here, because it is the only one that
cannot be satisfied after the fact. `matched no` is a first-class outcome, not an
embarrassment.

**Evidence locators on claims.** A claim cannot reach a terminal status without a
locator, and an asserted claim that is still `proposed` is a blocking finding.
The tool refuses the write rather than warning, because warnings are what an
agent optimises past.

## What is explicitly not automated

Whether the science is right. Whether the baseline is strong enough. Whether the
result is interesting. Those are judgement, and they live in
`skills/research-pipeline/references/quality-bar.md` as standards to apply inside
a stage, not as checks to pass.

The ledger's job is narrower: make it impossible to *forget* what you have not
yet shown.
