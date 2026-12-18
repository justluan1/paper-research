"""Offline unit tests for scripts/search_papers.py."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import search_papers as sp  # noqa: E402
import _venue_rank as vr  # noqa: E402

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


class TestSearchPapersParsers(unittest.TestCase):
    def test_parse_arxiv_xml_extracts_fields_and_pdf_url(self) -> None:
        xml_text = (FIXTURES_DIR / "arxiv_sample.xml").read_text(encoding="utf-8")
        records = sp.parse_arxiv_xml(xml_text, abstract_chars=600)
        self.assertEqual(len(records), 2)

        first = records[0]
        self.assertEqual(first.arxiv_id, "2401.12345")
        self.assertEqual(first.year, 2024)
        self.assertEqual(first.authors, ["José García", "Alice Smith"])
        self.assertEqual(first.primary_category, "cs.CL")
        self.assertEqual(first.entry_type, "misc")
        self.assertEqual(first.source, "arxiv")
        self.assertIn("100% of Citation Hallucinations & Drift", first.title)
        self.assertEqual(first.url, "https://arxiv.org/abs/2401.12345")
        self.assertEqual(first.pdf_url, "https://arxiv.org/pdf/2401.12345.pdf")
        self.assertEqual(first.source_scope, "abstract-only")

    def test_parse_openalex_json_reconstructs_abstract(self) -> None:
        payload = json.loads((FIXTURES_DIR / "openalex_sample.json").read_text(encoding="utf-8"))
        records = sp.parse_openalex_json(payload, abstract_chars=600)
        self.assertEqual(len(records), 2)

        first = records[0]
        self.assertEqual(first.doi, "10.1145/3600001.3600002")
        self.assertEqual(first.arxiv_id, "2401.12345")
        self.assertEqual(first.venue, "Proceedings of ACL & NLP 2024")
        self.assertEqual(first.citation_count, 42)
        self.assertEqual(first.entry_type, "inproceedings")
        self.assertEqual(first.pdf_url, "https://arxiv.org/pdf/2401.12345.pdf")
        self.assertEqual(
            first.abstract,
            "We present a verified RAG framework that blocks hallucinated citations.",
        )

        second = records[1]
        self.assertEqual(second.volume, "12")
        self.assertEqual(second.number, "3")
        self.assertEqual(second.pages, "45-60")
        self.assertEqual(second.month, "Mar.")

    def test_parse_crossref_json_strips_jats_tags(self) -> None:
        payload = json.loads((FIXTURES_DIR / "crossref_sample.json").read_text(encoding="utf-8"))
        records = sp.parse_crossref_json(payload, abstract_chars=600)
        self.assertEqual(len(records), 2)

        first = records[0]
        self.assertEqual(first.doi, "10.1145/3600001.3600002")
        self.assertEqual(
            first.abstract,
            "A rigorous benchmark for citation verification & grounding.",
        )
        self.assertEqual(first.entry_type, "inproceedings")

        second = records[1]
        self.assertEqual(second.authors, ["Łukasz Kowalski"])
        self.assertEqual(second.year, 2023)
        self.assertEqual(second.month, "Nov.")
        self.assertEqual(second.volume, "60")
        self.assertEqual(second.number, "6")
        self.assertEqual(second.pages, "100123-100139")
        self.assertEqual(second.entry_type, "article")

    def test_abstract_truncation_respects_budget(self) -> None:
        text = "word " * 100
        truncated = sp.truncate_text(text.strip(), 50)
        self.assertLessEqual(len(truncated), 50)
        self.assertTrue(truncated.endswith("..."))
        self.assertEqual(sp.truncate_text(text.strip(), 0), text.strip())

    def test_parse_sources_validation(self) -> None:
        self.assertEqual(sp.parse_sources("all"), ["arxiv", "openalex", "crossref"])
        self.assertEqual(sp.parse_sources("arxiv, openalex, arxiv"), ["arxiv", "openalex"])
        with self.assertRaises(ValueError):
            sp.parse_sources("invalid_db")

    def test_default_out_dir_and_full_abstract_default(self) -> None:
        args = sp.build_arg_parser().parse_args(["--query", "test"])
        self.assertEqual(args.out_dir, "paper-research")
        self.assertEqual(args.abstract_chars, 0)


class TestSearchPapersFiltersCachePdfAndCLI(unittest.TestCase):
    def test_year_from_and_min_citations_filtering_and_priority(self) -> None:
        arxiv_bytes = (FIXTURES_DIR / "arxiv_sample.xml").read_bytes()
        openalex_bytes = (FIXTURES_DIR / "openalex_sample.json").read_bytes()
        crossref_bytes = (FIXTURES_DIR / "crossref_sample.json").read_bytes()
        seen_urls: list[str] = []

        def fake_fetcher(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
            seen_urls.append(url)
            if "arxiv.org" in url:
                return arxiv_bytes
            if "openalex.org" in url:
                return openalex_bytes
            return crossref_bytes

        result = sp.run_search(
            query="citation verification",
            sources=["arxiv", "openalex", "crossref"],
            limit=5,
            year_from=2024,
            min_citations=20,
            fetcher=fake_fetcher,
        )

        # OpenAlex URL must include both year and citation filters.
        oa_url = [u for u in seen_urls if "openalex.org" in u][0]
        self.assertIn("from_publication_date%3A2024-01-01", oa_url)
        self.assertIn("cited_by_count%3A%3E19", oa_url)
        # Crossref URL must include year filter.
        cr_url = [u for u in seen_urls if "crossref.org" in u][0]
        self.assertIn("from-pub-date%3A2024", cr_url)

        papers = result["papers"]
        # arXiv: 1 (2024 kept, 2021 filtered); OpenAlex: 1 (42>=20, 17 filtered); Crossref: 1 (38>=20, 2023/12 filtered)
        self.assertEqual(len(papers), 3)
        self.assertEqual(len([p for p in papers if p["citation_count"] is not None]), 2)

    def test_daily_cache_hit_stale_invalidation_and_no_cache_bypass(self) -> None:
        openalex_bytes = (FIXTURES_DIR / "openalex_sample.json").read_bytes()
        calls = {"count": 0}

        def fake_fetcher(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
            calls["count"] += 1
            return openalex_bytes

        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "paper-research" / ".cache"

            # 1st call: cold cache -> calls network and writes cache.
            r1 = sp.run_search(
                query="rag verification",
                sources=["openalex"],
                limit=5,
                fetcher=fake_fetcher,
                cache_dir=cache_dir,
                use_cache=True,
                today_iso="2026-12-17",
            )
            self.assertFalse(r1["metadata"]["cache_hit"])
            self.assertEqual(calls["count"], 1)

            # 2nd call same day: hits cache -> 0 extra network calls.
            r2 = sp.run_search(
                query="rag verification",
                sources=["openalex"],
                limit=5,
                fetcher=fake_fetcher,
                cache_dir=cache_dir,
                use_cache=True,
                today_iso="2026-12-17",
            )
            self.assertTrue(r2["metadata"]["cache_hit"])
            self.assertEqual(calls["count"], 1)

            # 3rd call with use_cache=False (--no-cache): bypasses cache.
            r3 = sp.run_search(
                query="rag verification",
                sources=["openalex"],
                limit=5,
                fetcher=fake_fetcher,
                cache_dir=cache_dir,
                use_cache=False,
                today_iso="2026-12-17",
            )
            self.assertFalse(r3["metadata"]["cache_hit"])
            self.assertEqual(calls["count"], 2)

            # 4th call on next day: stale cache -> fetches fresh.
            r4 = sp.run_search(
                query="rag verification",
                sources=["openalex"],
                limit=5,
                fetcher=fake_fetcher,
                cache_dir=cache_dir,
                use_cache=True,
                today_iso="2026-12-18",
            )
            self.assertFalse(r4["metadata"]["cache_hit"])
            self.assertEqual(calls["count"], 3)

    def test_fetch_pdf_downloads_valid_pdf_and_rejects_html_paywall(self) -> None:
        papers = [
            {
                "title": "Retrieval-Augmented Verification",
                "authors": ["José García"],
                "year": 2024,
                "arxiv_id": "2401.12345",
                "pdf_url": "https://arxiv.org/pdf/2401.12345.pdf",
                "source_scope": "abstract-only",
            },
            {
                "title": "Paywalled Journal Article",
                "authors": ["Alice Smith"],
                "year": 2024,
                "arxiv_id": "",
                "pdf_url": "https://publisher.example.com/paywall.pdf",
                "source_scope": "abstract-only",
            },
        ]

        def fake_pdf_fetcher(url: str, headers: dict[str, str] | None = None, timeout: int = 20) -> bytes:
            if "arxiv.org" in url:
                return b"%PDF-1.7\n%fake pdf payload\n%%EOF"
            return b"<html><body>Please sign in to access this PDF</body></html>"

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "paper-research"
            summary = sp.download_open_access_pdfs(papers, out_dir=out_dir, fetcher=fake_pdf_fetcher)

            self.assertEqual(summary["downloaded"], 1)
            self.assertEqual(summary["skipped"], 1)
            self.assertEqual(summary["failed"], 0)

            expected_pdf = out_dir / "pdfs" / "garcia2024retrieval.pdf"
            self.assertTrue(expected_pdf.exists())
            self.assertTrue(expected_pdf.read_bytes().startswith(b"%PDF"))
            self.assertEqual(papers[0]["source_scope"], "pdf-ready")
            self.assertEqual(papers[0]["suggested_source_scope"], "full-text")
            self.assertTrue(papers[0]["local_pdf"].endswith("pdfs/garcia2024retrieval.pdf"))
            self.assertEqual(papers[1].get("local_pdf", ""), "")

    def test_run_search_isolates_single_source_failure(self) -> None:
        arxiv_bytes = (FIXTURES_DIR / "arxiv_sample.xml").read_bytes()
        crossref_bytes = (FIXTURES_DIR / "crossref_sample.json").read_bytes()

        def fake_fetcher(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
            if "arxiv.org" in url:
                return arxiv_bytes
            if "openalex.org" in url:
                raise urllib.error.HTTPError(
                    url=url, code=429, msg="Too Many Requests", hdrs=None, fp=io.BytesIO(b"")  # type: ignore[arg-type]
                )
            return crossref_bytes

        result = sp.run_search(
            query="citation verification",
            sources=["arxiv", "openalex", "crossref"],
            limit=5,
            year_from=2022,
            fetcher=fake_fetcher,
        )
        self.assertEqual(result["source_status"]["arxiv"]["status"], "ok")
        self.assertEqual(result["source_status"]["arxiv"]["count"], 1)
        self.assertEqual(result["source_status"]["openalex"]["status"], "error")
        self.assertIn("429", result["source_status"]["openalex"]["error"])
        self.assertEqual(result["source_status"]["crossref"]["status"], "ok")
        self.assertEqual(result["metadata"]["total_retrieved"], 3)

    def test_fetch_url_retries_on_transient_error(self) -> None:
        class DummyResp(io.BytesIO):
            def __enter__(self) -> "DummyResp":
                return self

            def __exit__(self, *args: object) -> None:
                self.close()

        calls = {"count": 0}

        def fake_urlopen(req: object, timeout: int = 15) -> DummyResp:
            calls["count"] += 1
            if calls["count"] == 1:
                raise urllib.error.HTTPError(
                    url="https://example.org",
                    code=503,
                    msg="Service Unavailable",
                    hdrs=None,  # type: ignore[arg-type]
                    fp=io.BytesIO(b""),
                )
            return DummyResp(b'{"ok": true}')

        slept: list[float] = []
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            data = sp.fetch_url("https://example.org", max_retries=2, sleep_fn=slept.append)

        self.assertEqual(data, b'{"ok": true}')
        self.assertEqual(calls["count"], 2)
        self.assertEqual(len(slept), 1)

    def test_cli_save_into_dot_cache_and_append_offline(self) -> None:
        arxiv_bytes = (FIXTURES_DIR / "arxiv_sample.xml").read_bytes()
        openalex_bytes = (FIXTURES_DIR / "openalex_sample.json").read_bytes()

        def fake_fetch_url(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
            return arxiv_bytes if "arxiv.org" in url else openalex_bytes

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "paper-research"
            stdout_buf = io.StringIO()
            with mock.patch.object(sp, "fetch_url", side_effect=fake_fetch_url), mock.patch.object(
                sys, "stdout", stdout_buf
            ):
                rc1 = sp.main(
                    ["--query", "rag verification", "--source", "arxiv", "--limit", "5", "--out-dir", str(out_dir)]
                )
                self.assertEqual(rc1, 0)

                rc2 = sp.main(
                    [
                        "--query",
                        "rag verification",
                        "--source",
                        "openalex",
                        "--limit",
                        "5",
                        "--append",
                        "--out-dir",
                        str(out_dir),
                    ]
                )
                self.assertEqual(rc2, 0)

            stdout_text = stdout_buf.getvalue()
            # Compact 1-line-per-paper log: cite_key | year | citations | title | source | doi (no abstract).
            self.assertIn("garcia2024retrieval | 2024 | - |", stdout_text)
            self.assertIn("| arxiv | arXiv:2401.12345", stdout_text)
            self.assertIn("garcia2024retrieval | 2024 | 42 |", stdout_text)
            self.assertIn("| openalex | 10.1145/3600001.3600002", stdout_text)
            self.assertNotIn("citation_verification pipeline for scientific RAG", stdout_text)
            self.assertNotIn("blocks hallucinated citations", stdout_text)

            # research_log.md is auto-created and appended on each run (6 columns with Tag).
            log_path = out_dir / "research_log.md"
            self.assertTrue(log_path.exists())
            log_lines = [ln for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.startswith("|")]
            self.assertEqual(len(log_lines), 4)
            self.assertIn("| Timestamp (UTC) | Query | Year From | Tag | Results by Source | Papers Kept |", log_lines[0])
            self.assertIn("| rag verification | - | - | arxiv:2 | 2 |", log_lines[2])
            self.assertIn("| rag verification | - | - | openalex:2 | 2 |", log_lines[3])

            cache_file = out_dir / ".cache" / "search_results.json"
            self.assertTrue(cache_file.exists())
            self.assertFalse((out_dir / "search_results.json").exists())
            saved = json.loads(cache_file.read_text(encoding="utf-8"))
            self.assertEqual(saved["metadata"]["run_count"], 2)
            self.assertEqual(len(saved["papers"]), 4)
            # Full abstracts are preserved inside JSON for build_bib.py.
            self.assertIn("citation_verification pipeline for scientific RAG", saved["papers"][0]["abstract"])
            self.assertIn("blocks hallucinated citations.", saved["papers"][2]["abstract"])

    def test_tag_propagates_to_json_cache_and_research_log_with_spaces_in_path(self) -> None:
        arxiv_bytes = (FIXTURES_DIR / "arxiv_sample.xml").read_bytes()

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "My Research Project" / "paper-research"
            with mock.patch.object(sp, "fetch_url", return_value=arxiv_bytes):
                rc = sp.main(
                    [
                        "--query",
                        "rag verification",
                        "--source",
                        "arxiv",
                        "--tag",
                        "rag-audit",
                        "--year-from",
                        "2024",
                        "--out-dir",
                        str(out_dir),
                    ]
                )
            self.assertEqual(rc, 0)

            saved = json.loads((out_dir / ".cache" / "search_results.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["metadata"]["tag"], "rag-audit")
            self.assertEqual(len(saved["papers"]), 1)
            self.assertEqual(saved["papers"][0]["tag"], "rag-audit")

            log_text = (out_dir / "research_log.md").read_text(encoding="utf-8")
            self.assertIn("| rag verification | 2024 | rag-audit | arxiv:1 | 1 |", log_text)

    def test_snowball_doi_and_openalex_id_backward_forward_and_cache(self) -> None:
        seed_payload = json.dumps(
            {
                "id": "https://openalex.org/W2741809807",
                "doi": "https://doi.org/10.18653/v1/2024.sdp-1.25",
                "display_name": "Zero-shot Scientific Claim Verification",
                "publication_year": 2024,
                "referenced_works": [
                    "https://openalex.org/W1111111111",
                    "https://openalex.org/W2222222222",
                ],
            }
        ).encode("utf-8")
        backward_payload = json.dumps(
            {
                "results": [
                    {
                        "id": "https://openalex.org/W1111111111",
                        "doi": "https://doi.org/10.1000/back.2022.1",
                        "display_name": "Foundational Prior Work on Claim Checking",
                        "publication_year": 2022,
                        "publication_date": "2022-05-01",
                        "type": "article",
                        "cited_by_count": 55,
                        "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
                        "primary_location": {"source": {"display_name": "J. Verification"}},
                        "abstract_inverted_index": {"Prior": [0], "claim": [1], "work.": [2]},
                        "biblio": {"volume": "4", "issue": "1", "first_page": "1", "last_page": "12"},
                    }
                ]
            }
        ).encode("utf-8")
        forward_payload = json.dumps(
            {
                "results": [
                    {
                        "id": "https://openalex.org/W3333333333",
                        "doi": "https://doi.org/10.1000/fwd.2025.2",
                        "display_name": "Follow-up Citation Auditing Benchmark",
                        "publication_year": 2025,
                        "publication_date": "2025-02-10",
                        "type": "proceedings-article",
                        "cited_by_count": 12,
                        "authorships": [{"author": {"display_name": "Grace Hopper"}}],
                        "primary_location": {"source": {"display_name": "ACL 2025"}},
                        "abstract_inverted_index": {"Follow-up": [0], "benchmark.": [1]},
                    }
                ]
            }
        ).encode("utf-8")

        calls: list[str] = []

        def fake_fetch_url(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
            calls.append(url)
            if "works/https://doi.org/" in url or "works/W2741809807" in url:
                return seed_payload
            if "filter=openalex%3A" in url:
                return backward_payload
            if "filter=cites%3AW2741809807" in url:
                return forward_payload
            raise AssertionError(f"Unexpected URL: {url}")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "My Snowball Project" / "paper-research"
            stdout_buf = io.StringIO()
            with mock.patch.object(sp, "fetch_url", side_effect=fake_fetch_url), mock.patch.object(
                sys, "stdout", stdout_buf
            ):
                rc1 = sp.main(
                    [
                        "--snowball",
                        "https://doi.org/10.18653/v1/2024.sdp-1.25",
                        "--limit",
                        "5",
                        "--year-from",
                        "2022",
                        "--min-citations",
                        "10",
                        "--tag",
                        "snowball-seed",
                        "--out-dir",
                        str(out_dir),
                    ]
                )
                self.assertEqual(rc1, 0)
                self.assertEqual(len(calls), 3)

                # Second call with OpenAlex ID hits network fresh (different normalized seed or same cache?),
                # wait: same DOI seed on same day hits cache (0 new calls), while --no-cache forces refresh.
                rc2 = sp.main(
                    [
                        "--snowball",
                        "10.18653/v1/2024.sdp-1.25",
                        "--limit",
                        "5",
                        "--year-from",
                        "2022",
                        "--min-citations",
                        "10",
                        "--tag",
                        "snowball-seed",
                        "--out-dir",
                        str(out_dir),
                    ]
                )
                self.assertEqual(rc2, 0)
                self.assertEqual(len(calls), 3)  # Cache hit!

                # OpenAlex ID target + --no-cache triggers 3 fresh calls.
                rc3 = sp.main(
                    [
                        "--snowball",
                        "W2741809807",
                        "--limit",
                        "5",
                        "--year-from",
                        "2022",
                        "--min-citations",
                        "10",
                        "--tag",
                        "snowball-seed",
                        "--no-cache",
                        "--out-dir",
                        str(out_dir),
                    ]
                )
                self.assertEqual(rc3, 0)
                self.assertEqual(len(calls), 6)

            stdout_text = stdout_buf.getvalue()
            self.assertIn("lovelace2022foundational | 2022 | 55 |", stdout_text)
            self.assertIn("| openalex-backward | 10.1000/back.2022.1", stdout_text)
            self.assertIn("hopper2025follow | 2025 | 12 |", stdout_text)
            self.assertIn("| openalex-forward | 10.1000/fwd.2025.2", stdout_text)
            self.assertIn("[CACHE HIT]", stdout_text)

            log_text = (out_dir / "research_log.md").read_text(encoding="utf-8")
            self.assertIn("snowball:10.18653/v1/2024.sdp-1.25", log_text)
            self.assertIn("snowball-seed", log_text)
            self.assertIn("openalex_backward:1, openalex_forward:1", log_text)

            with self.assertRaises(ValueError):
                sp.normalize_snowball_target("not-a-doi-or-id")

    def test_fetch_fulltext_arxiv_html5_to_markdown_and_unavailable_skip(self) -> None:
        html_ok = (
            "<html><head><style>.x{color:red}</style><script>alert(1)</script></head>"
            "<body><nav>Navigation bar</nav><article>"
            "<h1>Retrieval-Augmented Verification</h1>"
            "<h2>1 Introduction</h2>"
            "<p>We evaluate citation precision with <math alttext=\"F_1 = 0.94\"><mi>F</mi></math> on real benchmarks. "
            "This paragraph provides sufficient technical context so the extracted full text passes length validation cleanly.</p>"
            "<ul><li>Zero-dependency HTML5 extraction</li><li>Preserves LaTeX math alttext</li></ul>"
            "</article><footer>Footer noise</footer></body></html>"
        ).encode("utf-8")
        html_unavailable = b"<html><body><p>HTML is not available for the source of this paper.</p></body></html>"

        papers = [
            {
                "title": "Retrieval-Augmented Verification",
                "authors": ["José García"],
                "year": 2024,
                "arxiv_id": "2401.12345",
                "source_scope": "abstract-only",
            },
            {
                "title": "Legacy Preprint Without HTML",
                "authors": ["Bob Nguyen"],
                "year": 2021,
                "arxiv_id": "2105.09876",
                "source_scope": "abstract-only",
            },
        ]

        def fake_html_fetcher(url: str, headers: dict[str, str] | None = None, timeout: int = 20) -> bytes:
            return html_ok if "2401.12345" in url else html_unavailable

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "paper-research"
            summary = sp.fetch_arxiv_fulltext_markdown(papers, out_dir=out_dir, fetcher=fake_html_fetcher)

            self.assertEqual(summary["downloaded"], 1)
            self.assertEqual(summary["skipped"], 1)
            self.assertEqual(summary["failed"], 0)

            ft_path = out_dir / "fulltext" / "garcia2024retrieval.md"
            self.assertTrue(ft_path.exists())
            md_text = ft_path.read_text(encoding="utf-8")
            self.assertIn("## 1 Introduction", md_text)
            self.assertIn("`F_1 = 0.94`", md_text)
            self.assertIn("- Zero-dependency HTML5 extraction", md_text)
            self.assertNotIn("alert(1)", md_text)
            self.assertNotIn("Navigation bar", md_text)
            self.assertEqual(papers[0]["source_scope"], "full-text")
            self.assertEqual(papers[0]["suggested_source_scope"], "full-text")
            self.assertTrue(papers[0]["local_fulltext"].endswith("fulltext/garcia2024retrieval.md"))
            self.assertFalse((out_dir / "fulltext" / "nguyen2021legacy.md").exists())


class TestV11SearchFeatures(unittest.TestCase):
    def test_compat_text_writer_preserves_lf_newlines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.txt"
            sp._write_text(path, "first\nsecond\n")
            self.assertEqual(path.read_bytes(), b"first\nsecond\n")

    def test_bm25_reorders_by_query_relevance(self) -> None:
        papers = [
            {"title": "Cooking with herbs", "abstract": "A recipe collection"},
            {"title": "Citation verification for RAG", "abstract": "citation citation verification"},
        ]
        self.assertEqual(sp.rerank_bm25("citation verification", papers)[0]["title"], papers[1]["title"])

    def test_bm25_preserves_order_for_equal_scores(self) -> None:
        papers = [{"title": "unrelated A"}, {"title": "unrelated B"}]
        self.assertEqual(sp.rerank_bm25("query", papers), papers)

    def test_arxiv_snowball_target_normalization(self) -> None:
        self.assertEqual(sp.normalize_snowball_target("2401.12345"), ("arxiv", "2401.12345"))
        self.assertEqual(sp.normalize_snowball_target("arXiv:2401.12345v2"), ("arxiv", "2401.12345"))

    def test_arxiv_snowball_resolves_seed_via_openalex(self) -> None:
        requested = []
        def fake_fetch(url, headers=None, timeout=15):
            requested.append(url)
            if "/abs/2401.12345" in url:
                return json.dumps({
                    "id": "https://openalex.org/W123",
                    "display_name": "Seed",
                    "publication_year": 2024,
                    "referenced_works": [],
                }).encode()
            return json.dumps({"results": []}).encode()
        result = sp.run_snowball("arXiv:2401.12345", fetcher=fake_fetch)
        self.assertEqual(result["metadata"]["seed_title"], "Seed")
        self.assertTrue(any("/abs/2401.12345" in url for url in requested))

    def test_cache_ttl_expires_old_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "query.json"
            sp.write_daily_cache(path, {"papers": [], "metadata": {}, "source_status": {}},
                                 now_dt=sp.datetime(2025, 1, 1, tzinfo=sp.timezone.utc))
            self.assertIsNotNone(sp.load_daily_cache(path, "2025-01-01", cache_ttl_days=1))
            self.assertIsNone(sp.load_daily_cache(path, "2025-01-03", cache_ttl_days=1))

    def test_cache_ttl_zero_disables_cache_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "query.json"
            sp.write_daily_cache(path, {"papers": [], "metadata": {}, "source_status": {}})
            self.assertIsNone(sp.load_daily_cache(path, cache_ttl_days=0))

    def test_clear_cache_cli_removes_only_known_cache_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / ".cache"
            cache.mkdir()
            (cache / "query_abcd.json").write_text("{}", encoding="utf-8")
            (cache / "search_results.json").write_text("{}", encoding="utf-8")
            (cache / "keep.txt").write_text("keep", encoding="utf-8")
            self.assertEqual(sp.main(["--clear-cache", "--out-dir", tmp]), 0)
            self.assertTrue((cache / "keep.txt").exists())
            self.assertFalse((cache / "query_abcd.json").exists())

    def test_doctor_checks_environment_and_connectivity(self) -> None:
        class FakeResponse:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return None
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sp.urllib.request, "urlopen", return_value=FakeResponse()):
            checks = sp.run_doctor(Path(tmp))
        self.assertTrue(all(ok for _, ok, _ in checks))
        self.assertIn("PAPER_RESEARCH_EMAIL", [name for name, _, _ in checks])

    def test_cache_cli_defaults_to_one_day(self) -> None:
        self.assertEqual(sp.build_arg_parser().parse_args(["--query", "test"]).cache_ttl, 1)

    def test_cache_ttl_cli_value_reaches_search(self) -> None:
        result = {
            "metadata": {"query": "example", "total_retrieved": 0, "cache_hit": False},
            "source_status": {"openalex": {"status": "ok", "count": 0, "error": ""}},
            "papers": [],
        }
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sp, "run_search", return_value=result) as search:
            self.assertEqual(
                sp.main(["--query", "example", "--source", "openalex", "--cache-ttl", "3", "--out-dir", tmp]),
                0,
            )
        self.assertEqual(search.call_args.kwargs["cache_ttl_days"], 3.0)

    def test_summary_displays_rank_or_explicit_none(self) -> None:
        paper = {"title": "Example", "venue": "NeurIPS", "rank_quartile": "CORE A*"}
        self.assertIn("[CORE A*]", sp.format_paper_summary_line("key", paper))
        paper["rank_quartile"] = "None"
        self.assertIn("[Rank: None]", sp.format_paper_summary_line("key", paper))

    def test_venue_quartiles_for_each_verified_percentile_band(self) -> None:
        self.assertEqual([vr.quartile_from_percentile(p) for p in (90, 60, 30, 10)],
                         ["Q1", "Q2", "Q3", "Q4"])

    def test_venue_percentile_invalid_values_return_none(self) -> None:
        for value in (None, -1, 0.9, 101, "90", True):
            with self.subTest(value=value):
                self.assertEqual(vr.quartile_from_percentile(value), "None")

    def test_openalex_journal_lookup_uses_verified_percentile(self) -> None:
        payload = {"summary_stats": {"2yr_mean_citedness": 5.2}, "topics": [{"percentile": 80}]}
        result = vr.journal_quartile("1234-567X", fetcher=lambda *a, **k: json.dumps(payload).encode())
        self.assertEqual(result, "Q1")

    def test_openalex_journal_lookup_without_percentile_is_none(self) -> None:
        payload = {"summary_stats": {"2yr_mean_citedness": 5.2}}
        result = vr.journal_quartile("1234-567X", fetcher=lambda *a, **k: json.dumps(payload).encode())
        self.assertEqual(result, "None")

    def test_conference_rankings_and_unknown_fallback(self) -> None:
        self.assertEqual(vr.conference_ranking("NeurIPS 2025"), "CORE A*")
        self.assertEqual(vr.conference_ranking("Proceedings of ACL 2024"), "CORE A*")
        self.assertEqual(vr.conference_ranking("EMNLP 2024"), "CORE A*")
        self.assertEqual(vr.conference_ranking("COLING 2024"), "CORE B")
        self.assertEqual(vr.conference_ranking("CTW"), "CORE C")
        self.assertEqual(vr.conference_ranking("Unknown Symposium"), "None")

    def test_unrelated_venue_acronym_text_does_not_get_a_rank(self) -> None:
        self.assertEqual(vr.conference_ranking("Journal of ACL Research"), "None")

    def test_preprints_never_receive_static_conference_rank(self) -> None:
        self.assertEqual(vr.rank_venue("arXiv preprint (NeurIPS submission)"), "None")

    def test_unknown_journals_without_issn_are_none(self) -> None:
        self.assertEqual(vr.rank_venue("Journal of Unverified Studies"), "None")


if __name__ == "__main__":
    unittest.main()
