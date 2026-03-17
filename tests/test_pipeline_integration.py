"""Integration test: HTML fixture extraction."""

import json
from pathlib import Path

import pytest
from homepage2paper.parser.publication_extractor import extract_publications


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_extract_from_fixture():
    html = (FIXTURE_DIR / "sample_homepage.html").read_text()
    base = "https://example.com/"
    candidates = extract_publications(html, base)
    assert len(candidates) >= 2
    titles = [c.title_guess for c in candidates]
    assert any("Attention" in t for t in titles)
    assert any("BERT" in t for t in titles)
    # Check PDF links extracted
    pdf_links = []
    for c in candidates:
        for u, a in c.out_links_with_anchors:
            if "pdf" in u.lower() or "pdf" in a.lower() or "full text" in a.lower():
                pdf_links.append((u, a))
    assert len(pdf_links) >= 2
