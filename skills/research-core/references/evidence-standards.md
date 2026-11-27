# Evidence Standards

Load when auditing claims, reconciling conflicting numbers, or verifying citations. Read-only by default: an audit reports, it does not rewrite.

## Claim Triage

For each claim in scope, record: the claim, its stage, and where it is supported.

| Stage | Test | If it fails |
| --- | --- | --- |
| `supplied` | The user's material states it | Downgrade to `unknown`; report the gap |
| `verified` | A named, checkable source states it | Cannot assert as fact |
| `proposed` | Introduced as design, hypothesis, or plan | Must be worded as proposal |
| `unknown` | — | Leave blank, do not fill |

A claim that moves from `proposed` to `verified` by rephrasing alone is the defect this audit exists to catch.

## Number Identity

A number is evidence only with its full identity. Check each of these; a missing one is a finding.

- **What** — the metric, and its direction (higher-is-better or lower-is-better).
- **Where** — dataset, split, version, preprocessing.
- **How much** — sample size, run count, seed aggregation (mean? max? single run?).
- **Compared to what** — the exact baseline configuration, under a matched protocol.
- **Scope** — what the number does not cover.

Common defects:

- Delta quoted without the baseline's absolute value.
- Best-of-N compared to single-run baseline.
- Better score on a different split presented as a fair comparison.
- Rounded value whose precision exceeds the measurement.
- `N/A`, `0`, missing, and failed shown as the same cell.
- Aggregate computed over rows that include unknown values.

## Citation Verification

For each citation in scope:

1. Does the cited work exist, and do the authors, venue, and year match? Prefer DOI or arXiv ID over title matching; titles collide and get truncated.
2. Does the cited work actually say what the sentence claims? A citation that supports a weaker statement than the sentence asserts is a finding, not a pass.
3. Is the attribution form right? `Prior work studies X` needs a source that studies X, not one that mentions it.
4. Is the closest competitor cited and named, not buried in a list?
5. Are there missing citations where the text borrows a mechanism, dataset, or metric?

When the user supplies a `.bib`, also check: duplicate keys, entries with no matching citation, citations with no entry, and field-level errors that break compilation.

## Internal Consistency

Cross-check the same fact across every place it appears: abstract, contributions, body, captions, tables, appendix, conclusion.

- Same entity, same name everywhere.
- Same number, same precision and units everywhere.
- Training inputs never described as test inputs.
- A claim in the conclusion no stronger than the evidence in the body.
- Caption values agreeing with the table values.

## Audit Output

Report findings, then stop. Do not repair unless asked.

| Severity | Meaning |
| --- | --- |
| Blocking | Claim is unsupported, contradicted, or fabricated; must not ship |
| Major | Misleading or unfair; needs a fix before submission |
| Minor | Imprecise, inconsistent, or unclear sourcing |
| Note | Worth checking; not clearly a defect |

Each finding: location, the claim as written, why it fails, the evidence status, and the smallest correct fix. If a claim is fine, do not list it. If everything is fine, say so in one line — do not manufacture findings to look thorough.

Do not soften a blocking finding to be agreeable, and do not raise one to seem rigorous. The severity follows the evidence.
