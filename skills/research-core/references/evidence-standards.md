# Evidence audit

## Trace the claim

Start with the exact sentence, its location and its intended scope. Split it into checkable parts. For each, locate the relevant run, table, proof step, dataset version or passage. Record the source version, locator, evidence stage and inference. A search result, an abstract and a full methods section support different levels of detail.

When sources disagree, identify which one addresses each question. A protocol describes intent. A run configuration and log describe execution. A results table may aggregate several runs. Prefer evidence tied to the specific observation, check for corrections, and keep alternatives visible if no source settles the discrepancy. A newer filename alone carries little weight.

## Reconcile measurements

- Match the metric definition, direction, unit, denominator and aggregation. Check task, population, data version, split, preprocessing and exclusions.
- Identify the comparison, baseline configuration, tuning budget and evaluation procedure. Distinguish published values from local reruns. Check run count, selection rule and the unit over which uncertainty was estimated.
- Recompute differences from unrounded inputs when available. Report rounding limits. Keep failed, missing, zero and inapplicable outcomes distinct. State the missing-data rule and effective sample size for any partial aggregate.
- Trace the result through the abstract, body, captions, tables, appendix and conclusion within scope. Check that the wording preserves the comparison direction and uncertainty.

Example — accuracy rose from 80% to 84% on the same split. The change is **4 percentage points**, or **5% relative** to 80%. Those numbers alone give neither a significance test nor a result on another split. If the split differs, report the two measurements separately.

## Check citations

For a large manuscript, use a citation inventory from `research-literature` if available. Inspect included files and the rendered bibliography where numbering matters. For one sentence go straight to the source.

1. Resolve the work and version. Verify title, authors, year, venue, identifier and any correction or withdrawal relevant to the result.
2. Read the passage with its assumptions, comparison and limits. For grouped references, map each to the clause it supports. Check attribution to original sources for borrowed data, methods and metrics.
3. Record support for the **sentence** separately from identity checks and evidence provenance.

| Support | Interpretation |
| --- | --- |
| `supported` | The inspected source supports the entire claim at the stated strength. |
| `partly` | Some clauses or a narrower scope hold. Name the unsupported extension. |
| `unsupported` | The inspected material fails to substantiate the assertion or conflicts with it. Distinguish absence from direct contradiction. |
| `unread` | The relevant source or passage could not be checked. State what remains to inspect. |

Use `partly` only when you can identify a supported clause or specify the supported scope. Association alone leaves a purely causal assertion `unsupported`. If the sentence separately reports an association and proposes a cause, assess each clause independently. A DOI that resolves to a paywalled article can establish identity while the claimed mechanism remains unread.

## Report

Lead with the highest-impact issue. For each material finding give the manuscript location, disputed claim, source locator, evidence and smallest remedy. Describe what remains valid. Separate a central contradiction or unsupported headline claim (blocking) from material scope or protocol errors (major), local inaccuracies (minor) and checks still open. An inaccessible source leaves uncertainty about support. Do not call it fabricated.

State the coverage and outstanding checks. Provide a complete ledger when requested. Otherwise omit routine passing rows. Keep the original files unchanged for an audit-only request.
