---
name: research-rebuttal
description: "Write rebuttals, author responses, revision letters, and resubmission plans. Covers response to reviewers, revision ledgers, and resubmission after rejection. Every promise must be backed by a change you can actually make or evidence you actually have. Writing the revised manuscript belongs to research-writing."
metadata:
  family: research
  requires: research-core
  pipeline_stages: red_team, write
---

# Paper Rebuttal

Load `research-core` first. A rebuttal is an argument addressed to specific human concerns under a hard length limit. It is not a summary of the paper.

## 1. Parse The Reviews

Before writing a word, convert each review into a ledger.

| Field | What to record |
| --- | --- |
| Reviewer | R1/R2/R3, and the reviewer's stated expertise if given |
| Concern | The objection, in the reviewer's own framing |
| Type | Misunderstanding / missing evidence / genuine flaw / scope dispute / style |
| Evidence | What you have that answers it, and where it lives |
| Action | Text change (with location), re-analysis, new result, or honest concession |
| Priority | Does this block acceptance? |

Do not start writing until the ledger is complete. A weak rebuttal answers the first and last sentence of a review and ignores the middle; the ledger is what prevents that.

## 2. Classify And Respond

| Reviewer concern | Wrong response | Right response |
| --- | --- | --- |
| Misread the paper | `We respectfully disagree` | Point to the exact location, then concede the text was unclear and fix it |
| Wants a missing baseline | Promise it without running it | Run it if feasible; otherwise state the limitation and why it does not change the conclusion |
| Genuine flaw | Defend the paper | Acknowledge, bound the claim, fix the text |
| Scope dispute | Argue the reviewer is out of scope | Restate the paper's actual claim and scope; agree the broader claim was not made |
| Style / clarity | Ignore | Accept, fix, note the location |

Rules:

- Concede what is true and move on. Arguing a correct criticism costs credibility on the ones that matter.
- Answer the strongest objection first and most fully.
- Never promise a change you cannot deliver before the deadline.
- Never claim a result you have not measured. `Preliminary results suggest` followed by actual numbers is fine; invented numbers are disqualifying.
- Do not argue about scores, and do not accuse a reviewer of bad faith.

## 3. Structure

Budget the space: the objections that could flip a decision get the most words; minor points get one line each, sometimes grouped.

Per response:

1. **Acknowledge** — the concern in one clause, showing you understood it.
2. **Answer** — the evidence, the clarification, or the new result. Reference the paper by section, figure, or line.
3. **State the change** — what was added or revised, and where. Mark it clearly so the reviewer can verify.

Use a compact table for several small points; prose for the two or three that matter.

When you must add content, say exactly what was added and to which section, and note whether it affects the page limit.

## 4. Evidence Honesty

- New results: report the protocol. A number that appeared only in the rebuttal will be scrutinized.
- Re-analysis: say what was recomputed and from what.
- If a requested experiment cannot be run, say why (compute, data access, time), and say what the paper's claim looks like without it.
- If the criticism reveals a real gap, narrow the contribution in the revision and say so. A smaller true claim survives; a defended false one does not.
- Never present a promise as a completed change.

## 5. Length And Tone

- Stay within the venue's limit; check the current call. Cutting a response to fit beats truncating the important one.
- Direct and specific. No `We thank the reviewer for their insightful comment` on every item — one brief thanks, then substance.
- No emotive language, no sarcasm, no implied incompetence.
- The authors' voice, plural, and consistent across reviewers.

Note where the same concern appears in two reviews and answer it once, referencing both.

## 6. Resubmission

For a resubmission to another venue:

1. Map each prior concern to its resolution status: fixed, reframed, disputed with reason, or out of scope.
2. Carry forward the real findings from the last review — they will recur.
3. Do not resubmit unchanged wording to a venue whose reviewers may overlap with the last.
4. Include a short summary of changes when the venue asks for one; separate it from the manuscript.

## Output

Deliver the response text in the venue's required format. Alongside it, give the revision ledger if it is long — but keep the response itself clean. Do not fill the response with process commentary.

## Boundaries

- Deciding what the revision should claim → `research-review`, then `research-writing`.
- Verifying a number you plan to cite in the response → `research-core` (evidence audit).
- Running the new experiment → `research-experiments`.
