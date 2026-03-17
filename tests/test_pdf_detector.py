"""Tests for pdf_detector."""

import pytest
from homepage2paper.resolver.pdf_detector import is_likely_pdf_url, extract_pdf_candidates_from_links


def test_is_likely_pdf_url_extension():
    assert is_likely_pdf_url("https://example.com/paper.pdf") is True
    assert is_likely_pdf_url("https://example.com/paper.PDF") is True


def test_is_likely_pdf_url_anchor():
    assert is_likely_pdf_url("https://example.com/view", "PDF") is True
    assert is_likely_pdf_url("https://example.com/view", "full text") is True
    assert is_likely_pdf_url("https://example.com/view", "download") is True


def test_is_likely_pdf_url_negative():
    assert is_likely_pdf_url("https://example.com/paper.html") is False
    assert is_likely_pdf_url("https://example.com/view", "abstract") is False


def test_extract_pdf_candidates():
    links = [
        ("https://example.com/a.pdf", ""),
        ("https://example.com/b", "PDF"),
        ("/relative.pdf", "download"),
    ]
    base = "https://example.com/"
    candidates = extract_pdf_candidates_from_links(links, base)
    assert len(candidates) >= 2  # a.pdf and b with PDF anchor
    urls = [c.url for c in candidates]
    assert any("a.pdf" in u for u in urls)
    assert any("b" in u or "relative" in u for u in urls)
