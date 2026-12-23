---
name: research-writing
description: "Draft, revise, polish, translate or shorten research manuscripts and slide text from supplied materials, including drafts with results pending. Use research-rebuttal for author responses."
metadata:
  family: research
  pipeline_stages: write
---

# Research Writing

Deliver the requested text or file in the requested language and format. Preserve the author's scientific meaning, uncertainty, notation, citation keys and file boundaries. Use the smallest workflow that fits.

## Choose the task

| Request | How to proceed |
| --- | --- |
| Local polish or translation | Work from the passage and necessary context. Return only the edited passage when requested. Keep actors, negation, comparison direction, conditions, numbers, units and citation scope. |
| Section draft or slide narrative | Give each paragraph or slide a purpose. Use [the section guide](references/section-guide.md) for the relevant part. If a deck is requested, carry the verified text into the available presentation workflow. |
| Full manuscript or conflicting materials | Use [materials to draft](references/materials-to-draft.md) to reconcile the sources, write substantive sections and align claims from abstract through appendix. |
| Compression or page fit | Use the stated limit and counting rules. Shorten repetition before cutting substance. Verify the actual count or build when feasible. |

For a caption or table that must match specific visual encodings or values, use `paper-figures` when available. Use a venue name to identify the audience. Meet explicit length limits and check applicable rules for submission-ready text.

## Keep the evidence intact

Map each central claim to the relevant source, version and setting. A supplied result may be faithfully reported. Independent verification requires a separate check. Where a plan conflicts with a run, describe what was planned and what was measured separately. If evidence is missing, continue with the portions it supports.

- Explain the operation, what information it uses and why it might address the problem. Reserve empirical claims for observed findings. Preserve known failures, reversals, caveats, disclosures and protocol deviations.
- When results are pending, write the motivation, method and planned evaluation. Keep dependent conclusions unwritten or explicitly conditional as requested. For table scaffolds use a defined `\emptycell` or an em dash with a legend for pending measurements. Mark failed and inapplicable cases separately. Zero is a value.
- In a faithful translation or copyedit, preserve the meaning even if a source claim looks suspect. Flag a substantive conflict separately when the format permits. Avoid silently rewriting the science.
- A local result cannot establish broad generalization. Do not add unsupported causal links, novelty claims, citations, significance, rankings or assurances of fairness.

**Example.** “在所测的两个数据集上，误差可能降低。” can become “The error may decrease on the two datasets evaluated.” Both the uncertainty and scope matter. “Consistently reduces error” loses both.

For sentence-level repairs, consult `research-core/references/prose-rules.md` when available. Use [exemplars](references/exemplars.md) only for a specific writing problem. Derive the new argument from the user's material and avoid borrowing distinctive wording.

## Fit and verify

Cut repeated motivation, generic background, duplicate definitions and long transitions first. Move secondary details only when the bibliography, appendix and submission rules permit. Protect the mechanism, decisive comparisons, limitations, reproducibility details and required statements. If the limit conflicts with essential content, identify the tradeoff.

For a local edit, compare the revision with the supplied text. For a substantive draft, check numbers and citations against available sources and reconcile the abstract, contributions, tables, captions and conclusion. When results arrive, update every dependent claim within scope.

For longer edits or a requested style check, use the optional read-only checker. Resolve the script from this skill's directory and pass an absolute input path or `-` for stdin.

```bash
python -X utf8 scripts/check_prose.py draft.tex
```

Inspect hits in context. Preserve technical terms and necessary hedging. The checker cannot judge evidence or enforce a venue word count. For requested build or fit verification, check the compiled artifact, references, overflow and page rules. Report only checks actually performed.

Keep sources intact and edit the designated file when authorized. For a file delivery, give the path, material changes and any unresolved inputs. Keep editing notes outside manuscript prose.
