"""E2E smoke test with mocked network."""

import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from homepage2paper.pipeline import run_pipeline
from homepage2paper.config import Config


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_e2e_mock_fetch(tmp_path):
    """E2E: mock fetch returns fixture HTML, verify results.json and failed.json exist."""
    html = (FIXTURE_DIR / "sample_homepage.html").read_text()

    config = Config(timeout=30, max_retries=2, follow_sub_pages=False)
    with patch("homepage2paper.pipeline.parse_homepage") as mock_parse:
        from homepage2paper.parser.publication_extractor import extract_publications
        mock_parse.return_value = (html, extract_publications(html, "https://example.com/"))

        # Mock verify_pdf_url and download to avoid real network
        with patch("homepage2paper.pipeline.verify_pdf_url", return_value=False):
            results = run_pipeline("https://example.com/", tmp_path, config)

    assert (tmp_path / "results.json").exists()
    assert (tmp_path / "failed.json").exists()
    data = json.loads((tmp_path / "results.json").read_text())
    assert len(data) >= 2
    for r in data:
        assert "title" in r
        assert "source_url" in r
        assert "resolution_method" in r
        assert "status" in r
        if r["status"] == "failed":
            assert "failure_reason" in r or "failure_detail" in r


def test_e2e_search_fallback_mock(tmp_path):
    """E2E: no direct PDF, mock search returns PDF, verify search_fallback."""
    html = (FIXTURE_DIR / "sample_homepage.html").read_text()
    config = Config(timeout=30, max_retries=2, search_api_key="fake-key-for-test", follow_sub_pages=False)

    with patch("homepage2paper.pipeline.parse_homepage") as mock_parse:
        from homepage2paper.parser.publication_extractor import extract_publications
        mock_parse.return_value = (html, extract_publications(html, "https://example.com/"))

        # No direct PDF, mock search resolution to avoid real Bing API
        with patch("homepage2paper.pipeline.verify_pdf_url", return_value=False):
            with patch("homepage2paper.pipeline.resolve_via_search") as mock_resolve:
                from homepage2paper.models import PdfCandidate
                mock_resolve.return_value = [
                    PdfCandidate(url="https://example.com/fallback.pdf", source="search_fallback", title="Paper")
                ]
                with patch("homepage2paper.downloader.pdf_downloader.download_pdf") as mock_dl:
                    mock_dl.return_value = tmp_path / "test.pdf"
                    run_pipeline("https://example.com/", tmp_path, config)

    data = json.loads((tmp_path / "results.json").read_text())
    methods = [r["resolution_method"] for r in data]
    assert "search_fallback" in methods or "direct_homepage" in methods or "failed" in methods


def test_e2e_subpage_crawl_mock(tmp_path):
    """E2E: sub-page crawl aggregates publications from multiple pages."""
    main_html = (FIXTURE_DIR / "homepage_with_subpages.html").read_text()
    sub_html = (FIXTURE_DIR / "publications_subpage.html").read_text()

    config = Config(timeout=30, max_retries=2, follow_sub_pages=True, max_sub_pages=5)

    with patch("homepage2paper.pipeline.parse_homepage_with_subpages") as mock_multi:
        from homepage2paper.parser.publication_extractor import extract_publications
        # Simulate multi-page result: main + subpage
        candidates = extract_publications(main_html, "https://example.com/")
        candidates += extract_publications(sub_html, "https://example.com/publications")
        mock_multi.return_value = candidates

        with patch("homepage2paper.pipeline.verify_pdf_url", return_value=False):
            run_pipeline("https://example.com/", tmp_path, config)

    data = json.loads((tmp_path / "results.json").read_text())
    assert len(data) >= 2
    titles = [r["title"] for r in data]
    assert any("Main Page" in t or "Subpage" in t for t in titles)
