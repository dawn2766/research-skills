---
name: research-literature
description: "Generate or clean BibTeX, check citation keys and DOI resolution, or build a sentence-to-source ledger (参考文献整理、去重、引用校验、引文台账). Use research-search to discover papers and research-core to judge claim support."
metadata:
  family: research
  standalone: "true"
  pipeline_stages: write
---

# Research Literature

Use `research-core` for the shared evidence rules when available. Choose the operation the user requested. A validation or audit request leaves the bibliography and manuscript untouched. A generated record is a candidate until its identity and fields have been checked.

Run examples with `scripts/` resolved from this skill directory and absolute workspace paths for inputs and outputs. Python 3.9+ suffices for offline work. Only `doi_to_bibtex.py` and `validate_citations.py --check-dois` need `requests`.

## 1. Preserve identity

- Keep existing keys unless a change was requested. For new records generate readable, unique keys. The same author, year and title prefix can identify distinct papers.
- Match title, authors, year, venue and version against the primary record. Preserve group authors, acronyms, TeX escapes and stable identifiers when available. Use `booktitle` for proceedings and `journal` for journal articles. Identify preprints as such.
- Treat similar titles, preprint/publication pairs and reused keys as candidates for review. Check the version that contains the cited result before substituting a later publication. Never invent missing fields.

## 2. Generate entries

```bash
python scripts/doi_to_bibtex.py 10.1109/CVPR.2016.90
```

DOI content negotiation can return incomplete metadata. Check the resulting entry and list unresolved identifiers. For PMID, PMCID, arXiv ID or publisher URLs, use `scripts/extract_metadata.py --arxiv 1706.03762 --format bibtex` from `research-search` with the appropriate flag, or use the official record directly. Both converters can return usable partial results with exit 2.

## 3. Format or merge

```bash
python scripts/format_bibtex.py refs.bib --no-fix
python scripts/format_bibtex.py refs.bib -o cleaned.bib --sort key
```

Preview on stdout first. Default fixes include author separators, pages and DOI prefixes. Inspect these especially for corporate authors. `--no-fix` skips the fixes. An unsupported field or concatenation can produce a partial preview and block writing. Use a compatible parser or targeted edits in that case.

Use `--deduplicate` only after checking which key and fields must survive. The tool keeps the first record per normalized DOI and can merge identical metadata with author, year and title. Review both records and reconcile additional fields. Shared keys alone cannot establish identity. `--rekey` disambiguates generated keys and logs the mapping to stderr. When keys change, track old → new, check `crossref` and related fields, and verify every manuscript file. If dependent files are outside scope, provide the mapping and flag pending changes. Use `--in-place` only for requested edits with a reviewed diff.

## 4. Check structure and resolution

```bash
python scripts/validate_citations.py refs.bib --manuscript paper.tex --verbose
python scripts/validate_citations.py refs.bib --check-dois
```

Omit `--manuscript` for a bibliography-only check. `--check-dois` contacts external registries. Separate malformed entries, missing keys, duplicate candidates, confirmed resolution failures and inconclusive lookups. A resolving DOI can still identify the wrong work. Check title mismatch warnings against the original, including translated titles and TeX markup. Verify identity even when no warning is emitted. A venue count heuristic is never a submission rule.

## 5. Build a citation support ledger

```bash
python scripts/audit_citation_support.py paper.tex refs.bib -o ledger.md
python scripts/audit_citation_support.py paper.md refs.bib --format tsv
```

The scanner pairs citation keys with nearby text and leaves `claim_supported` blank. Treat it as an index to inspect. Both manuscript tools scan a single file. Resolve ambiguous duplicate keys before generating a ledger. The key checker includes explicit `\nocite{key}` selections while the ledger needs a citing sentence. Check included files, custom macros, sentence boundaries and code examples before reporting unused entries. For numeric references use `--style numeric` and map numbers via the rendered bibliography or `.bbl`. Never infer the numbering from `.bib` order. Exit 2 on a normal keyed ledger flags missing entries. Continue with resolvable rows.

For a support audit, use `research-core` when available. Compare the original sentence and cited passage directly. Record the version, section or page, and which part of the claim each citation supports. Mark `supported`, `partly`, `unsupported` or `unread` and explain any gap. A correlation supports the association alone. Mark a purely causal assertion unsupported. An inaccessible paper remains unread. Return the requested report or edited file, including unresolved cases and any key changes.
