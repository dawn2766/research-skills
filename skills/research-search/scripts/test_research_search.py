#!/usr/bin/env python3
"""Offline unit and regression tests for skills/research-search/scripts.

No network calls are made; HTTP responses are mocked or fed via temp files.
Run: python -X utf8 -B test_research_search.py
"""

from __future__ import annotations

import http.client
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import arxiv_atom  # noqa: E402
import openalex_abstract  # noqa: E402
import paginate  # noqa: E402
from _common import format_pages, parse_bibtex, protect_title  # noqa: E402
from _io_common import InputError, Reconciliation, redact_url  # noqa: E402

try:
    import extract_metadata  # noqa: E402
    HAS_REQUESTS = True
except ModuleNotFoundError:
    extract_metadata = None  # type: ignore[assignment]
    HAS_REQUESTS = False


SAMPLE_ARXIV_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"
      xmlns:arxiv="http://arxiv.org/schemas/atom">
  <link href="https://export.arxiv.org/api/query?search_query=all:rag" rel="self" type="application/atom+xml"/>
  <title type="html">ArXiv Query: search_query=all:rag OR all:retrieval</title>
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>https://arxiv.org/abs/1706.03762v7</id>
    <updated>2023-08-02T00:00:00Z</updated>
    <published>2017-06-12T17:57:34Z</published>
    <title>Attention Is
      All You Need</title>
    <summary>The dominant
      sequence models.</summary>
    <author><name>Ashish Vaswani</name></author>
    <arxiv:primary_category term="cs.CL"/>
    <category term="cs.CL"/>
    <link href="https://arxiv.org/abs/1706.03762v7" rel="alternate" type="text/html"/>
    <link href="https://arxiv.org/pdf/1706.03762v7" rel="related" type="application/pdf"/>
  </entry>
</feed>
"""

ERROR_ARXIV_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>https://arxiv.org/api/errors#incorrect_id_format</id>
    <title>Error</title>
    <summary>incorrect id format</summary>
  </entry>
</feed>
"""


class TestArxivAtom(unittest.TestCase):
    def test_split_version_and_id_from_url(self):
        self.assertEqual(arxiv_atom.split_version("1706.03762v7"), ("1706.03762", "7"))
        self.assertEqual(arxiv_atom.split_version("hep-th/9901001"), ("hep-th/9901001", None))
        self.assertEqual(arxiv_atom.id_from_url("https://arxiv.org/abs/hep-th/9901001v2"), "hep-th/9901001v2")

    def test_cli_parses_feed_and_emits_or_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            xml_path = Path(tmp) / "feed.xml"
            out_path = Path(tmp) / "out.json"
            xml_path.write_text(SAMPLE_ARXIV_XML, encoding="utf-8")
            rc = arxiv_atom.main([str(xml_path), "-o", str(out_path)])
            payload = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(rc, 0)
        self.assertEqual(payload["returned"], 1)
        self.assertIn("query_warning", payload)
        entry = payload["entries"][0]
        self.assertEqual(entry["arxiv_id"], "1706.03762")
        self.assertEqual(entry["title"], "Attention Is All You Need")
        self.assertEqual(entry["abstract"], "The dominant sequence models.")
        self.assertEqual(entry["pdf_url"], "https://arxiv.org/pdf/1706.03762v7")

    def test_cli_exits_3_on_error_feed_and_5_on_rate_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            err_path = Path(tmp) / "err.xml"
            err_path.write_text(ERROR_ARXIV_XML, encoding="utf-8")
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                arxiv_atom.main([str(err_path)])
            self.assertEqual(cm.exception.code, 3)

            rate_path = Path(tmp) / "rate.txt"
            rate_path.write_text("Rate exceeded.", encoding="utf-8")
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm2:
                arxiv_atom.main([str(rate_path)])
            self.assertEqual(cm2.exception.code, 5)


class TestOpenAlexAbstract(unittest.TestCase):
    def test_reconstruct_handles_collisions_and_gaps(self):
        text, anomalies = openalex_abstract.reconstruct({
            "Hello": [0],
            "world": [1],
            "again": [1, 3],
        })
        self.assertEqual(text, "Hello world again again")
        self.assertEqual(len(anomalies), 2)

    def test_works_from_accepts_paginate_records_and_rejects_error(self):
        work = {"id": "https://openalex.org/W1", "title": "T"}
        self.assertEqual(openalex_abstract.works_from({"records": [work]}), [work])
        self.assertEqual(openalex_abstract.works_from({"results": [work]}), [work])
        self.assertEqual(openalex_abstract.works_from([work]), [work])
        self.assertEqual(openalex_abstract.works_from(work), [work])
        with self.assertRaises(InputError):
            openalex_abstract.works_from({"error": "Rate limit exceeded"})


class TestPaginateAndIoCommon(unittest.TestCase):
    def test_redact_url(self):
        url = "https://api.openalex.org/works?search=rag&api_key=SECRET&mailto=me@x.org"
        redacted = redact_url(url)
        self.assertNotIn("SECRET", redacted)
        self.assertNotIn("me@x.org", redacted)
        self.assertIn("api_key=REDACTED", redacted)
        self.assertIn("mailto=REDACTED", redacted)

    def test_reconciliation_states(self):
        complete = Reconciliation(expected=10, retrieved=10, pages=1)
        self.assertTrue(complete.complete and complete.ok)

        bounded = Reconciliation(expected=100, retrieved=10, pages=1, stopped_at_limit=True)
        self.assertFalse(bounded.complete)
        self.assertTrue(bounded.ok)

        short = Reconciliation(expected=10, retrieved=7, pages=1)
        self.assertFalse(short.complete)
        self.assertFalse(short.ok)

        unknown = Reconciliation(expected=None, retrieved=2, pages=1)
        self.assertFalse(unknown.complete)
        self.assertTrue(unknown.ok)
        excess = Reconciliation(expected=1, retrieved=2, pages=1)
        self.assertEqual(excess.as_dict()["excess"], 1)
        self.assertFalse(excess.ok)

    def test_walk_detects_inconsistent_pages_even_when_counts_match(self):
        for last_id, total in (("W1", 2), ("W2", 3), ("W2", 2)):
            pages = [
                {"meta": {"count": 2, "next_cursor": "p2"}, "results": [{"id": "W1"}]},
                {"meta": {"count": total}, "results": [{"id": last_id}]},
            ]
            output = io.StringIO()
            with patch.object(paginate, "fetch", side_effect=pages), patch.object(paginate.time, "sleep"), \
                    redirect_stdout(output), redirect_stderr(io.StringIO()):
                args = ["--api", "openalex", "--query", "search=maps&api_key=PRIVATE", "--page-size", "1"]
                valid = last_id == "W2" and total == 2
                if valid:
                    self.assertEqual(paginate.main(args), 0)
                else:
                    with self.assertRaises(SystemExit) as exc:
                        paginate.main(args)
                    self.assertEqual(exc.exception.code, 4)
            self.assertNotIn("PRIVATE", output.getvalue())
            result = json.loads(output.getvalue())
            self.assertEqual(result["reconciliation"]["complete"], valid)
            self.assertEqual(result["provenance"]["page_size"], 1)
            self.assertIn("started_utc", result["provenance"])

    def test_api_parsers(self):
        rxiv_page = paginate._rxiv_parse(
            {"messages": [{"status": "ok", "total": 50, "count": 30}], "collection": [{"doi": "10.1/a"}] * 30},
            0,
        )
        self.assertEqual(rxiv_page.total, 50)
        self.assertEqual(rxiv_page.next_state, 30)

        rxiv_empty = paginate._rxiv_parse(
            {"messages": [{"status": "no articles found"}], "collection": []},
            0,
        )
        self.assertEqual(rxiv_empty.records, [])
        self.assertIsNone(rxiv_empty.next_state)

        epmc_page = paginate._europepmc_parse(
            {"hitCount": 2, "resultList": {"result": [{"id": "1"}]}, "nextCursorMark": "abc"},
            "*",
        )
        self.assertEqual(epmc_page.next_state, "abc")
        with self.assertRaises(RuntimeError):
            paginate._europepmc_parse({"errCode": 400, "errMsg": "bad"}, "*")

        oa_page = paginate._openalex_parse(
            {"meta": {"count": 1, "next_cursor": None}, "results": [{"id": "W1"}]},
            "*",
        )
        self.assertEqual(oa_page.total, 1)
        self.assertIsNone(oa_page.next_state)

        cr_page = paginate._crossref_parse(
            {"message": {"total-results": 5, "items-per-page": 10, "items": [{"DOI": "10.1/a"}], "next-cursor": "c2"}},
            "*",
        )
        self.assertIsNone(cr_page.next_state)

    def test_fetch_wraps_timeout_and_http_exception(self):
        for exc in (TimeoutError("timed out"), http.client.IncompleteRead(b"partial"), OSError("reset")):
            with patch("urllib.request.urlopen", side_effect=exc):
                with self.assertRaises(RuntimeError):
                    paginate.fetch("https://api.openalex.org/works?api_key=SECRET")


class TestSearchCommon(unittest.TestCase):
    def test_protect_title_and_format_pages_and_quoted_fields(self):
        raw = "Using {BERT} and \\LaTeX with GPT"
        once = protect_title(raw)
        self.assertEqual(once, "Using {BERT} and \\LaTeX with {GPT}")
        self.assertEqual(protect_title(once), once)

        self.assertEqual(format_pages("pp. 1234-5"), "1234\u20131235")
        self.assertEqual(format_pages("129-5"), "129\u20135")

        entry = parse_bibtex('@article{K, author = "M{\\"u}ller, Hans", year = 2020}')[0]
        self.assertEqual(entry["fields"]["author"], r'M{\"u}ller, Hans')


@unittest.skipUnless(HAS_REQUESTS, "requests not installed")
class TestExtractMetadata(unittest.TestCase):
    def test_identify_type(self):
        ex = extract_metadata.MetadataExtractor()
        self.assertEqual(ex.identify_type("doi: 10.1109/CVPR.2016.90"), ("doi", "10.1109/CVPR.2016.90"))
        self.assertEqual(ex.identify_type("2301.00001v2"), ("arxiv", "2301.00001v2"))
        self.assertEqual(ex.identify_type("hep-th/9901001"), ("arxiv", "hep-th/9901001"))
        self.assertEqual(ex.identify_type("https://arxiv.org/pdf/1706.03762.pdf"), ("arxiv", "1706.03762"))
        self.assertEqual(ex.identify_type("12345678"), ("pmid", "12345678"))
        self.assertEqual(ex.identify_type("PMC123456"), ("pmcid", "PMC123456"))

    def test_read_identifiers_records_works_and_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_records = Path(tmp) / "paginated.json"
            p_records.write_text(
                json.dumps({"records": [{"doi": "10.1000/a"}, {"arxiv_id": "2301.00001"}]}),
                encoding="utf-8-sig",
            )
            self.assertEqual(
                extract_metadata.read_identifiers(str(p_records)),
                ["10.1000/a", "2301.00001"],
            )

            p_works = Path(tmp) / "works.json"
            p_works.write_text(
                json.dumps({"works": [{"doi": "10.1000/b"}]}),
                encoding="utf-8",
            )
            self.assertEqual(extract_metadata.read_identifiers(str(p_works)), ["10.1000/b"])

    def test_metadata_to_bibtex_and_arxiv_rate_limit(self):
        ex = extract_metadata.MetadataExtractor()
        bib = ex.metadata_to_bibtex({
            "type": "arxiv",
            "entry_type": "misc",
            "arxiv_id": "1706.03762",
            "title": "Attention with GPT and \\LaTeX",
            "authors": "Vaswani, Ashish",
            "year": "2017",
            "url": "https://arxiv.org/abs/1706.03762",
        })
        self.assertIn("@misc{Vaswani2017Attention,", bib)
        self.assertIn("Attention with {GPT} and \\LaTeX", bib)
        self.assertIn("howpublished  = {arXiv:1706.03762}", bib)
        self.assertIn("{770--778}", ex.metadata_to_bibtex({
            "type": "doi", "entry_type": "inproceedings", "pages": "770-778",
            "title": "Example", "year": "2016", "authors": "Example, A",
        }))

        rate_resp = MagicMock(status_code=200, text="Rate exceeded.", content=b"Rate exceeded.")
        ex.session.get = MagicMock(return_value=rate_resp)
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(ex.extract_from_arxiv("1706.03762"))

        ok_resp = MagicMock(
            status_code=200,
            text=SAMPLE_ARXIV_XML,
            content=SAMPLE_ARXIV_XML.encode("utf-8"),
        )
        ex._last_arxiv_request = None
        ex.session.get = MagicMock(return_value=ok_resp)
        meta = ex.extract_from_arxiv("1706.03762")
        self.assertIsNotNone(meta)
        self.assertEqual(meta["title"], "Attention Is All You Need")
        self.assertEqual(meta["abstract"], "The dominant sequence models.")

    def test_arxiv_enrichment_keeps_version_and_publication_separate(self):
        xml = SAMPLE_ARXIV_XML.replace("<arxiv:primary_category",
            "<arxiv:doi>10.1000/other</arxiv:doi><arxiv:journal_ref>Conf 2022</arxiv:journal_ref>"
            "<arxiv:primary_category")
        with tempfile.TemporaryDirectory() as tmp:
            feed, results = Path(tmp) / "feed.xml", Path(tmp) / "results.json"
            feed.write_text(xml, encoding="utf-8")
            arxiv_atom.main([str(feed), "-o", str(results)])
            self.assertEqual(extract_metadata.read_identifiers(str(results)), ["1706.03762v7"])
        ex = extract_metadata.MetadataExtractor()
        ex.session.get = MagicMock(return_value=MagicMock(status_code=200, text=xml, content=xml.encode()))
        with redirect_stderr(io.StringIO()), patch.object(extract_metadata.time, "sleep"):
            record = ex.extract_record("1706.03762")
            self.assertEqual(record["doi"], "10.1000/other")
            self.assertIn("1706.03762v7", record["bibtex"])
            self.assertNotIn("10.1000/other", record["bibtex"])
            self.assertIsNone(ex.extract_record("1706.03762v1"))

    def test_crossref_doi_confirmation_and_collective_authors(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "crossref.json"
            results.write_text('{"records":[{"DOI":"10.1000/a"}]}', encoding="utf-8")
            self.assertEqual(extract_metadata.read_identifiers(str(results)), ["10.1000/a"])
        ex = extract_metadata.MetadataExtractor()
        response = MagicMock(status_code=200)
        response.json.return_value = {"message": {"DOI": "10.1000/A", "author": [{"name": "A and B"}]}}
        ex.session.get = MagicMock(return_value=response)
        self.assertEqual(ex.extract_from_doi("10.1000/a")["authors"], "{A and B}")
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(ex.extract_from_doi("10.1000/b"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
