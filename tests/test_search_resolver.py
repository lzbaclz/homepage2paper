"""Tests for search resolver and mock provider."""

from unittest.mock import MagicMock, patch

import pytest

from homepage2paper.parser.title_cleaner import clean_title
from homepage2paper.resolver.search_provider import MockSearchProvider, SearchResult
from homepage2paper.resolver.search_resolver import build_search_query, resolve_via_search
from homepage2paper.models import PaperCandidate


def test_build_search_query():
    q = build_search_query("Attention Is All You Need", "Vaswani et al.", "2017")
    assert "Attention" in q
    assert "2017" in q
    assert '"' in q


def test_build_search_query_empty_title():
    assert build_search_query("") == ""
    assert build_search_query("   ") == ""


def test_mock_provider_empty():
    p = MockSearchProvider()
    assert p.search("test") == []


def test_mock_provider_fixture():
    fixture = [SearchResult(url="https://example.com/paper.pdf", title="Paper PDF")]
    p = MockSearchProvider(fixture_results=fixture)
    assert len(p.search("test")) == 1
    assert p.search("test")[0].url == "https://example.com/paper.pdf"


def test_resolve_via_search_mock_no_pdf():
    """Search with mock provider returning non-PDF URLs - should return empty."""
    fixture = [SearchResult(url="https://example.com/abstract", title="Abstract")]
    provider = MockSearchProvider(fixture_results=fixture)
    paper = PaperCandidate(title_guess="Test Paper", source_url="https://example.com/")
    mock_session = MagicMock()
    with patch("homepage2paper.resolver.search_resolver.verify_pdf_url", return_value=False):
        candidates = resolve_via_search(paper, provider, mock_session, timeout=5)
    assert candidates == []
