---
name: research-review
description: "Review a research manuscript and say whether it will survive review: hard flaws, whether the conclusions hold, submission readiness, and version comparison. Returns a structured, severity-ranked review. Does not rewrite the paper — requested prose edits belong to research-writing; judging an idea before the work exists belongs to research-ideation."
metadata:
  family: research
  requires: research-core
  pipeline_stages: red_team
---

# Paper Review

Load `research-core` first. A review diagnoses; it does not edit. If the user asked for both, review first, then hand the accepted findings to `research-writing`.

## 1. Read Before Judging

Read the whole manuscript once at speed for the argument, then again against the details. Do not review from the abstract and figures.

Establish: the claim being made, the evidence for it, and the audience the venue serves. A paper that answers a small question well is not weaker than one that attempts a large question badly.

## 2. What To Judge

Work through these in order; earlier items dominate the verdict.

| Level | Question | Fails when |
| --- | --- | --- |
| Claim | Is there one identifiable contribution? | The paper does three unrelated things, or the real contribution is unstated |
| Novelty | Does the mechanism differ from the closest work? | The difference is a recombination with no stated reason it works |
| Evidence | Does the evidence support the claim at its stated strength? | Claim outruns the experiment; baseline is weak; protocol unmatched |
| Soundness | Are the method and analysis correct? | Hidden assumption, broken ablation, unstated leakage |
| Significance | Does anyone's decision change? | Result is true but uninteresting |
| Clarity | Can the argument be followed? | Reader cannot reconstruct the method or find the evidence |
| Completeness | Is what is needed to reproduce present? | Missing data, hyperparameters, or evaluation definition |

## 3. Evidence Checks That Matter Most

Rejections trace to these far more often than to prose quality; check them first.

- **Claim–evidence match.** For each headline claim, name the table, figure, or theorem that supports it. If none, that is the blocking finding.
- **Baseline strength.** Is the strongest available baseline present, recent, and cited? A weak baseline invalidates the comparison, not just weakens it.
- **Protocol.** Matched data, split, budget, and evaluation code. If not matched, does the paper say so?
- **Ablation logic.** Does removing the component actually isolate it? Is a retrained ablation being used to claim a mechanism?
- **Variance.** Single-run differences reported as gains?
- **Scope honesty.** Does the conclusion claim more than the evaluated setting?
- **Novelty against recent work.** If the closest competitor is missing, flag it as unresolved rather than assuming it does not exist.

Auditing numbers and citations against sources belongs to `research-core`'s evidence standards; apply them, and report findings here in review form.

## 4. Writing Review

Only after the scientific assessment. Judge whether the prose serves the argument:

- Does the abstract state the contribution, and does the body deliver it?
- Is the closest competitor named and differentiated?
- Can the method be reconstructed from the text?
- Is each experiment reported as an answer to a question, or as a list of numbers?
- Are claims stated at the strength the evidence supports — neither inflated nor needlessly hedged?
- Is terminology consistent, and are numbers consistent across abstract, body, tables, and conclusion?

Report writing problems as diagnostic findings with the location. Do not supply rewritten paragraphs unless the user asks for them separately.

## 5. Output

Return a review, not a summary of the paper.

**1. One-paragraph verdict.** The contribution as you understand it, and whether it holds.

**2. Strengths that matter.** Two to four, specific. Not `well written`.

**3. Findings**, severity-ranked:

| Severity | Meaning |
| --- | --- |
| Blocking | The central claim is unsupported or wrong; must be fixed before submission |
| Major | Significantly weakens the paper; reviewers will raise it |
| Minor | Should be fixed; unlikely to change the decision |
| Note | Worth the authors' consideration |

Each finding: location, what is wrong, why it matters, and the smallest fix. Findings should be actionable — `the baseline is weak` is not a finding; `Table 2 compares to X-2021 only, while Y-2024 reports +3.1 on the same split without being cited` is.

**4. The likely reviewer objection.** The single point most likely to sink it, stated plainly.

**5. Verdict.** Accept / borderline / reject with the reason, or a readiness level for the target venue. If asked to score, state the scale; scores without reasons are useless.

## 6. Honesty Rules

Severity follows the evidence: do not soften a finding to be agreeable, do not raise one to seem thorough, and do not penalize a paper for lacking something its contribution does not require. Do not ask for experiments that cannot change the conclusion. Distinguish `this is wrong` from `I would have done it differently`. If the work is sound, say so in one line and stop.

## 7. Version Comparison

When comparing revisions, review the delta: which prior findings were resolved, which were not, and whether the new text introduced new problems. Do not re-review from scratch, and do not credit a fix that only restates the claim.

## Boundaries

- Rewriting or polishing manuscript prose → `research-writing`.
- Judging an idea before the work exists → `research-ideation`.
- Drafting responses to reviewers or a revision plan → `research-rebuttal`.
- Finding missing prior art or recent competitors → `research-search`.
- Checking formatting, page limits, anonymity, or venue rules → `venue-compliance`.
