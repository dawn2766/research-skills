---
name: venue-compliance
description: "Check official submission rules for a venue, cycle, track and stage. Verify templates, page limits, anonymity and disclosures, or prepare the review or camera-ready package."
metadata:
  family: research
  pipeline_stages: submit
---

# Venue Compliance

Match the requested scope. A rules question needs a sourced answer. A package audit needs checks against actual files. Edit or build only within the requested scope. Preparing a package gives no authority to upload it, sign declarations or submit it.

## 1. Identify the target

Establish venue, year or cycle, track, paper type and stage (abstract, review, author response, revision, camera-ready). Use project context first. If multiple targets remain plausible and their rules differ, ask only for the missing distinction. Continue independent file checks and label target-specific conclusions provisional.

## 2. Verify applicable rules

Use the exact cycle's official call, author instructions, updates and kit. For each applicable requirement record the source URL or document, section, date checked and actual rule. Distinguish mandatory requirements from recommendations. Apply the target track's explicit overrides to general rules. Quote unresolved conflicts between official sources and leave those checks unverified.

- Capture the page or line budget, included sections, required placement, class options, bibliography style, fonts, dimensions, file limits and supplementary policy.
- Check anonymity, self-citation, ethics, AI disclosure, limitations, data availability, reproducibility, conflicts and portal fields where applicable. Keep unknown author attestations open.
- For author responses check length units, per-reviewer limits, anonymity, external links and whether new results or files are allowed. Use `research-rebuttal` for drafting when available.
- For deadlines identify the event, time zone and original timestamp before converting.
- When browsing is unavailable or excluded, use the supplied documents and state their provenance and limits. Do not infer a rule from another cycle, a remembered policy or an example manuscript.

## 3. Use the template safely

Prefer the verified official kit. The [template cache](assets/templates/README.md) includes publisher and community copies, partial kits and historical examples. For example, the bundled ICCV sample names CVPR 2026. Check the actual venue, year and class options inside resolved files. Renaming an older style file does not update it.

Some cached files are three-line pointers. Resolve a selected directory into a **new or empty working directory outside the template library**. Replace `<skill>` with the directory containing this file.

```bash
python "<skill>/assets/templates/resolve_pointers.py" CVPR work/cvpr-kit
```

The [resolver](assets/templates/resolve_pointers.py) checks pointer mappings and stored checksums before copying. These checks establish cache consistency only. Compare resolved files to the official kit before integrating them. Preserve existing manuscripts and avoid editing the installed cache.

## 4. Inspect the deliverable

- Use the venue's build recipe in a working directory. Confirm the resulting PDF corresponds to the checked source. Inspect the build log for missing files, undefined citations, unresolved references and overfull boxes. If only a PDF is available, inspect it directly and leave source-only checks open.
- Use `pdfinfo` or equivalent for metadata, dimensions and total pages. Inspect rendered pages for actual counted content, floats, clipping, fonts and required sections. If references are exempt, locate the end of counted text, including any figures on later pages. Report the exact overage. Preserve required margins and type sizes.
- For anonymous review, inspect visible content and PDF text, metadata, annotations, link targets, filenames, acknowledgments, figures and supplements. A clean `pdftotext` search cannot exclude names embedded in images or metadata. Follow the specific self-citation policy.
- For final copy, verify author order, affiliations, funding, publication identifiers, rights blocks and final class settings against supplied information and official instructions. Recheck limits and disclosures after edits.

## 5. Report the decision

For an audit, lead with blocking issues and identify the artifact inspected. Pair each rule and source with observed evidence (page, file or command result), status and fix. Use `pass` for verified matches, `fail` for observed violations, `unverified` for missing evidence and `waived` only for a documented exception from the applicable authority. A user preference can narrow the audit but cannot waive venue policy. Flag uninspected parts before giving any readiness conclusion.

In an authorized `research-pipeline` project, record the verified target with `venue` and applicable checks with `checklist`, including evidence. Recheck affected items when the target, kit or files change. Avoid claiming that a ledger gate certifies compliance.
