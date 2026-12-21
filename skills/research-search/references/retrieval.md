# Retrieval notes

Resolve `scripts/` from the installed research-search directory. Use absolute paths for workspace inputs and outputs. Python 3.9+ suffices for the parsers and paginator. Only `extract_metadata.py` requires `requests`.

## Reproducible queries

```bash
python scripts/paginate.py --list-apis
python scripts/paginate.py --api openalex --query "filter=title.search:diffusion model" --max-records 100 --dry-run
python scripts/paginate.py --api openalex --query "filter=title.search:diffusion model" --max-records 100 -o works.json
python scripts/openalex_abstract.py works.json
python scripts/extract_metadata.py --arxiv 1706.03762 --doi 10.1109/CVPR.2016.90 --format json
```

Use a new workspace file in place of `works.json` when saving results. For OpenAlex, a `title.search` filter favors precision. Broaden with `search` for recall. Citation counts can prioritize reading but do not measure relevance. Reconstructed abstracts with gaps or collisions need checking against the original.

For arXiv, use HTTPS and explicit operators or a quoted phrase. Check the echoed query for unintended OR expansion. Allow at least three seconds between API calls. In PowerShell use `curl.exe` in place of `curl`.

```bash
curl -fsS "https://export.arxiv.org/api/query?search_query=all:retrieval+AND+all:generation&max_results=10" | python scripts/arxiv_atom.py -
```

Use `extract_metadata.py -i` on a newline list or supported JSON results for enrichment. The reader prefers versioned arXiv IDs over DOIs. An arXiv lookup cites the inspected preprint version. Its JSON may include a related publication DOI and free-text journal reference. Verify the publication record separately before citing it. Check failed identifiers individually. Some publisher URLs lack an embedded DOI.

## Read the outcome before drawing conclusions

- `arxiv_atom.py` exits 3 for an error feed and 5 for a throttle body. An HTTP 200 response alone does not confirm a successful search.
- `paginate.py` emits redacted provenance and reconciliation. Use the UTC start, requested limits and actual URLs to reconstruct a scan. A user-set bound can exit 0 with `stopped_at_limit` true. A missing total leaves `complete` false. Exit 4 flags inconsistent counts, changing totals or repeated OpenAlex/Crossref record IDs. Inspect notes, retrieved records and IDs before asserting coverage. Counts describe one query, never an entire field.
- `extract_metadata.py` exits 1 if none resolve and 2 for partial extraction. A generated entry is candidate metadata. Check author names, venue, key collisions and publication status.
- On a quota or access failure, use another appropriate source or report the gap. Respect service limits and reset times. Avoid repeated requests against an exhausted daily budget.

## Access and privacy

Check current service requirements. Use credentials only for their intended host. The paginator redacts standard credential parameters but retains search terms. Keep contact details, keys and private queries out of public logs and shared URLs. Never upload a private manuscript as a search query.

| Service | Access |
| --- | --- |
| OpenAlex, Crossref | `paginate.py` reads `OPENALEX_API_KEY` or `CROSSREF_MAILTO` respectively, including Windows user-scope fallback. |
| NCBI | `extract_metadata.py` uses `NCBI_EMAIL` and `NCBI_API_KEY` for PubMed. |
| Semantic Scholar | For direct calls to `api.semanticscholar.org/graph/v1` use the configured `S2_API_KEY` when required. |
| Unpaywall | For a known DOI, `api.unpaywall.org/v2/{doi}` requires a valid contact email. Use only an authorized contact. OpenAlex OA links or repository records are alternatives. |
