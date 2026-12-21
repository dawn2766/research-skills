---
name: research-review
description: "Review a research manuscript, excerpt or revision for scientific soundness and submission readiness (论文审稿、预审、退稿风险、版本对比). Give prioritized findings. Use research-rebuttal for author responses and research-writing for prose edits."
metadata:
  family: research
  pipeline_stages: red_team
---

# Manuscript Review

Review the supplied version against its actual contribution and the requested scope. Leave the manuscript unchanged unless editing is also requested. For an excerpt, identify what the excerpt establishes and which questions require the rest of the paper. Do not infer omissions in unseen sections.

## Test the argument

Reconstruct the central claim in its strongest fair form. Trace each important clause to the supporting passage, table, figure, theorem or dataset. For a full review inspect the methods, results, appendix and limitations as available. Check whether the conclusion would survive the most plausible alternative explanation.

| Contribution | Checks that can change the verdict |
| --- | --- |
| Empirical method | Appropriate baselines, matched tuning and selection, leakage, independent units, run variability, mechanism controls, scope of generalization |
| Measurement or resource | Sampling frame, construct validity, annotation quality, licensing, missing cases and who is represented |
| Theory | Quantifiers, assumptions, boundary cases, proof dependencies and whether the stated result follows |
| System | Workload realism, reference implementation, end-to-end cost and quality under comparable conditions |
| Human or qualitative study | Recruitment, ethics, analysis procedure, uncertainty, counterexamples and transfer limits |

Compare the claimed contribution with the closest work actually checked. State limits of novelty assessment when prior art cannot be inspected. A comparison against an older method can support a narrow result. Claiming leadership over current methods needs stronger coverage.

Use `research-core` for a detailed evidence audit when available. Distinguish conflicting data, missing evidence, and material you could not access. For writing, check consistency of terminology and numbers, whether the reader can reconstruct the method and whether the abstract delivers the same claim as the evidence.

## Deliver a review the author can act on

Lead with the verdict and decisive reason, or the findings first if requested. Identify strengths worth preserving. Order findings by impact and give each a **location, observed evidence, consequence and smallest effective remedy**. When requesting an experiment, state which decision it would change and whether narrowing the claim would also suffice.

| Severity | Meaning |
| --- | --- |
| Blocking | The central inference fails or lacks essential support. |
| Major | A material conclusion, reproducibility or interpretation is at risk. |
| Minor | A local defect can be corrected without changing the main result. |
| Note | An optional improvement or unresolved question. |

Example — “Table 2 reports the best of ten runs for A and the mean for B. This cannot establish higher expected accuracy. Compare means under the same selection rule, or restrict the statement to the reported observations.”

Use the supplied rubric and scoring scale when provided. Treat readiness as a reasoned assessment, never a predicted acceptance probability. Report remaining checks even if no material defect was found. Avoid quotas for praise or criticism.

## Revisions and handoff

For a version comparison, map prior findings to the changed passages. Mark resolved, partial, open or unverifiable with evidence, and flag new regressions. A wording change resolves an overclaim only if the narrower version is supported everywhere it appears.

For an authorized project review, reconcile blocking counts with the actual findings and verify resolutions against the updated draft. Keep an open concern visible if the supporting file is missing. Use `research-rebuttal` for author responses and `venue-compliance` for formal submission rules when needed.
