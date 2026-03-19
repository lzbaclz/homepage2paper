"""Tests for search resolver and provider."""

from unittest.mock import MagicMock, patch

from homepage2paper.config import Config
from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.models import NoResultError, PaperCandidate
from homepage2paper.parser.title_cleaner import build_query, clean_title
from homepage2paper.resolver.search_provider import NoopSearchProvider, SearchResult
from homepage2paper.resolver.search_resolver import SearchResolver


def test_build_query():
    q = build_query("Attention Is All You Need", "Vaswani et al.", "2017")
    assert "Attention" in q
    assert "2017" in q
    assert '"' in q


def test_build_query_empty_title():
    q = build_query("")
    assert q == '""'


def test_noop_provider_returns_empty():
    p = NoopSearchProvider()
    assert p.search("test") == []


def test_resolver_noop_raises_no_result():
    cfg = Config(search_max_attempts=1, search_max_results=3)
    client = MagicMock(spec=HttpClient)
    resolver = SearchResolver(NoopSearchProvider(), client, cfg)
    paper = PaperCandidate(
        title_guess="Test Paper",
        source_link="https://example.com/",
        out_links=[],
    )
    try:
        resolver.resolve(paper)
        assert False, "should have raised"
    except NoResultError:
        pass
