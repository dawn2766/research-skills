---
name: research-search
description: "Find, verify, and track research literature: related work, prior art, benchmarks, competitor and new-paper tracking, literature surveys, research opportunity maps. Retrieves from OpenAlex, arXiv, Crossref, Semantic Scholar, and Unpaywall with reproducible provenance, then verifies each hit before reporting it. Self-contained: Python 3.9+ stdlib for search/pagination, plus requests for extract_metadata.py."
metadata:
  family: research
  pipeline_stages: prior_art, gap
  standalone: true
---

# Research Search

Find papers, verify they are real, and report what they actually claim. Every source you return must be one you actually retrieved, with a locator.

This skill is self-contained. It does not require another skill to be installed, and it does not write or audit manuscript citations — that is a separate concern (§ Boundaries).

## 1. Search With A Question, Not A Topic

Convert the request into 2–4 findable sub-questions. `Related work on video generation` is not a search; `what handles long-range temporal consistency without full-frame attention, 2023-2025` is.

For each sub-question, fix four things before querying:

| Field | What to decide |
| --- | --- |
| Terms | The vocabulary the field actually uses. Include obsolete or competing names — fields rename things, and a search for only the current term misses the older work. |
| Venue set | Conferences, journals, or preprints that publish this kind of result. |
| Time window | And why that window: a method that has been superseded needs a narrower one; a foundational concept needs a wider one. |
| Inclusion test | A source qualifies only if it answers the sub-question. State this before looking, or every tangential hit looks relevant. |

## 2. Route By Intent

| You need | Use | Endpoint |
| --- | --- | --- |
| Papers on a topic, any field | OpenAlex | `api.openalex.org/works` |
| CS/AI preprints | arXiv | `export.arxiv.org/api/query` |
| A known paper by DOI | Crossref | `api.crossref.org/works/<doi>` |
| Citation graph, who cites whom | Semantic Scholar | `api.semanticscholar.org/graph/v1` |
| Open-access PDF for a DOI | Unpaywall | `api.unpaywall.org/v2/<doi>` |
| A specific conference paper | Official proceedings first, then OpenAlex | — |

Fan out only when a second index earns its place: identifier resolution, a coverage gap, or an open-access lookup. Two indexes returning the same ten papers cost time and add no coverage.

## 3. Retrieve

`arxiv_atom.py`, `openalex_abstract.py`, and `paginate.py` are standard-library only and run under any Python 3.9+. `extract_metadata.py` imports `requests` at module level, so **every** invocation of it needs the package, including `--help`.

**Run every command below from this skill's base directory.** `scripts/` is relative to it, so the same command run from the user's workspace fails with `can't open file ...\workspace\scripts\arxiv_atom.py`.

**If a script fails with `ModuleNotFoundError`, it is the wrong interpreter, not a broken skill.** `requests` is often installed in only one of several Pythons on the machine; on Windows a bare `python` may resolve to a Microsoft Store stub with nothing installed. Probe, then reuse the absolute path that works:

```bash
python -c "import sys, requests; print(sys.executable, requests.__version__)"
```

Other interpreters (`python3`, `py -3`) are worth trying only where they exist; on Windows `python3` is usually the Store stub and `py` may be absent.

```bash
# Topic search — relevance first. Use `curl.exe` on Windows: in PowerShell `curl`
# is an alias for Invoke-WebRequest and rejects these flags.
curl.exe -s --get "https://api.openalex.org/works" \
  --data-urlencode "filter=title.search:retrieval augmented generation" \
  --data-urlencode "per-page=10" \
  --data-urlencode "mailto=$OPENALEX_EMAIL"

# arXiv preprints — join terms with AND; the API turns spaces into OR (see below).
# Use https: the http endpoint answers 301 with an empty body, so a plain fetch pipes nothing.
curl.exe -s "https://export.arxiv.org/api/query?search_query=all:rag+AND+all:retrieval&max_results=10" | \
  python scripts/arxiv_atom.py -

# Read an OpenAlex abstract (the API returns an inverted index, not text)
curl.exe -s --get "https://api.openalex.org/works/W4400677132" | \
  python scripts/openalex_abstract.py - --text-only

# Bounded, count-reconciled walk over a large result set
python scripts/paginate.py --api openalex \
  --query "filter=title.search:diffusion model" --max-records 200

# Identifier -> metadata (DOI, PMID, PMCID, arXiv ID, or URL), as JSON or BibTeX
python scripts/extract_metadata.py --arxiv 2301.00001 --doi 10.1109/CVPR.2016.90 --format json
```

Use the bundled parsers instead of hand-rolled extraction:

| Script | Purpose | Non-zero exit means |
| --- | --- | --- |
| `arxiv_atom.py` | arXiv Atom XML → JSON records | `3` = arXiv error feed (arrives as HTTP 200); `5` = throttled |
| `openalex_abstract.py` | Rebuild `abstract_inverted_index` into readable text | malformed payload |
| `paginate.py` | Bounded walk with count reconciliation | `4` = walk ended short of the reported total |
| `extract_metadata.py` | Identifier → structured metadata (+ optional BibTeX) | unresolvable identifier |

**Query traps that silently return plausible garbage:**

- Default relevance ranking returns on-topic papers. Adding `sort=cited_by_count:desc` to a broad `search=` degrades it to loose full-text matching — top hits become famous papers that merely mention the terms.
- `filter=title.search:<terms>` is far tighter than `search=`. Use it for papers *about* the topic.
- **arXiv joins space-separated terms with OR, silently.** `all:retrieval augmented generation` runs as `all:retrieval OR all:augmented OR all:generation`, which is orders of magnitude broader than the AND you meant. The returned papers are still on-topic, so the broadening does not announce itself. Write `all:a+AND+all:b`, or `all:%22exact+phrase%22` for a phrase. `arxiv_atom.py` adds a `query_warning` when it sees a pure-OR expansion in the echoed query.
- `10.48550/arXiv.{id}` resolves at doi.org but is absent from Crossref and not universal in OpenAlex. Cross-reference by arXiv ID instead.
- APIs signal failure inside HTTP 200 bodies. Inspect the payload, not just the status code.
- A count mismatch between the reported total and the records you received is a finding, not a rounding error. Say the walk was short rather than presenting a partial list as complete.

## 4. Verify Before Reporting

Nothing enters the answer that fails these three:

1. **Does it exist** with that title, venue, and year? Check the identifier, not a title search — titles collide and get truncated in indexes.
2. **Did you read enough** to state what it claims? An abstract is the minimum; read the relevant section before any specific attribution.
3. **Is your attributed claim narrower** than what you read? If yes, narrow it.

Never report a source you have not retrieved. Never paraphrase a claim you only saw in someone else's related-work paragraph. `Likely exists` is not a finding — if you could not retrieve it, say so and name what you checked.

## 5. Organize The Answer

Sort by the argument each source serves, not by venue or date.

| Group | Contents |
| --- | --- |
| Directly addresses the question | What each does, what it leaves open |
| Closest competitors | The specific difference from the user's work |
| Enabling background | The technique or dataset the new work borrows |
| Contradicting evidence | Findings cutting against the user's claim |

Per source: citation, one-sentence contribution, why it is relevant, and the limitation that matters here. Keep what a paper *does* separate from your judgment of its quality.

Close with what is **missing** — the gap that survived the search, stated as testable. A search that found nothing is a result worth reporting; the absence of prior art is often the contribution.

## 6. Monitor Mode

For 竞品监控 / recurring tracking:

- Anchor a time window and state it explicitly, e.g. `2026-08-01 to 2026-11-11`.
- Report only what is **new since the stated baseline**. On a repeat scan, list additions and changes against the previous scan's date.
- Per item: what it does, and how it bears on the user's work — overlap, supersession, or enabling.
- Flag genuine overlap risk honestly. Do not soften a competing paper to reassure.

## Credentials

None are required; every source degrades to slower unauthenticated limits. These environment variables raise them:

| Variable | Effect |
| --- | --- |
| `OPENALEX_API_KEY` | Higher OpenAlex throughput |
| `OPENALEX_EMAIL` | OpenAlex polite pool; also the default contact email |
| `UNPAYWALL_EMAIL` | Unpaywall contact email; falls back to `OPENALEX_EMAIL` |
| `CROSSREF_MAILTO` | Crossref polite pool |
| `NCBI_EMAIL`, `NCBI_API_KEY` | NCBI E-utilities contact and rate limit, read by `extract_metadata.py` for PMID/PMCID |
| `S2_API_KEY` | Higher Semantic Scholar limits for calls you make yourself |

`paginate.py` reads `OPENALEX_API_KEY` and `CROSSREF_MAILTO`; `extract_metadata.py` reads the two `NCBI_*` variables. `OPENALEX_EMAIL`, `UNPAYWALL_EMAIL`, and `S2_API_KEY` are for the calls you issue yourself (§2) — no bundled script reads them. `paginate.py` also picks up the standard `<scheme>_proxy` variables through `urllib`, like any Python HTTP client.

Never echo a key, and never let one reach your output. `paginate.py` redacts `api_key`, `mailto`, and `email` from the provenance it emits; redact hand-built URLs the same way.

### Unpaywall: email only

Unpaywall needs **no key and no registration** — only a real contact email as a query parameter:

```
GET https://api.unpaywall.org/v2/{doi}?email={your-address}
```

Limits: 100,000 calls/day. A placeholder such as `test@example.com` is rejected with HTTP 422, so never hardcode an example address. Resolve the email as `UNPAYWALL_EMAIL`, falling back to `OPENALEX_EMAIL`, and send a matching `User-Agent` containing the address.

Two things Unpaywall cannot answer:

- **arXiv `10.48550/*` DOIs return HTTP 404.** They are absent from its index. Resolve the paper by arXiv ID or through OpenAlex instead — do not report the paper as nonexistent.
- **`/v2/search` is retired** (410 Gone since 2026-09-18). For discovery use OpenAlex `search`, whose results already carry `open_access` and `best_oa_location`; use Unpaywall only to resolve one known DOI.

### Two credential traps

**A host shell may not inherit the user's environment.** `os.environ` can come back empty while the variable is set for the user, which silently downgrades the request to an unauthenticated one. `paginate.py` already handles this: its `credential()` helper falls back to the User-scope value in `HKCU\Environment` on Windows. Hand-written scripts must do the same before concluding a key is missing — check `os.environ.get(name)`, then the registry, and only then report it as unset.

**OpenAlex without a key shares a per-IP daily budget that does run out.** When it does, the API answers `Rate limit exceeded` with `dailyRemainingUsd: 0` and a reset many hours away. This is not a transient rate limit to retry — supply the key, or report that the budget is exhausted and name the reset time. Do not spend a turn retrying.

## Boundaries

This skill finds and verifies sources. It does not do three adjacent things:

- **Managing a `.bib` file** — generating, formatting, deduplicating, or validating BibTeX entries — is `research-literature`. `extract_metadata.py` can emit BibTeX for a paper you just found (`--format bibtex`), which covers the common "found it, now cite it" moment; anything beyond that belongs there.
- **Auditing whether a manuscript's existing citations support its claims** — read-only diagnosis — is `research-core`'s evidence audit, and a separate step from finding sources.
- **Writing the related-work prose** — turning your findings into a paragraph — is `research-writing`, not a search task.

If only this skill is installed, do those steps directly and say which part of the job you covered.
