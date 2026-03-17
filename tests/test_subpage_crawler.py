"""Tests for sub-page crawler."""

from pathlib import Path

import pytest

from homepage2paper.fetcher.subpage_crawler import (
    discover_subpage_urls,
    crawl_subpages,
    CrawledPage,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_discover_subpage_urls():
    html = (FIXTURE_DIR / "homepage_with_subpages.html").read_text()
    base = "https://example.com/"
    urls = discover_subpage_urls(html, base)
    assert len(urls) >= 2
    path_strs = [u for u in urls]
    assert any("publication" in u for u in path_strs)
    assert any("paper" in u for u in path_strs)


def test_discover_subpage_urls_excludes_cv():
    html = """
    <html><body>
      <a href="/publications">Publications</a>
      <a href="/cv">CV</a>
      <a href="/papers">Papers</a>
    </body></html>
    """
    urls = discover_subpage_urls(html, "https://example.com/")

    assert "https://example.com/publications" in urls
    assert "https://example.com/papers" in urls
    assert "https://example.com/cv" not in urls


def test_crawl_subpages_mock():
    """Test crawl with mocked fetch - returns multiple pages."""
    pages_fetched = []

    def mock_fetch(url, timeout=30):
        pages_fetched.append(url)
        if "publication" in url or "/publications" in url:
            return (FIXTURE_DIR / "publications_subpage.html").read_text()
        return (FIXTURE_DIR / "homepage_with_subpages.html").read_text()

    results = crawl_subpages(
        "https://example.com/",
        mock_fetch,
        max_pages=5,
        max_depth=2,
    )
    assert len(results) >= 1
    assert all(isinstance(r, CrawledPage) for r in results)
    assert results[0].url == "https://example.com/"
