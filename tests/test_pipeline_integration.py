"""Integration test: HTML fixture extraction."""

from pathlib import Path

from bs4 import BeautifulSoup

from homepage2paper.parser.publication_extractor import extract_publications

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_extract_from_fixture():
    html = (FIXTURE_DIR / "sample_homepage.html").read_text()
    base = "https://example.com/"
    soup = BeautifulSoup(html, "html.parser")
    candidates = extract_publications(soup, base)
    assert len(candidates) >= 2
    titles = [c.title_guess for c in candidates]
    assert any("Attention" in t for t in titles)
    assert any("BERT" in t for t in titles)
    pdf_links = []
    for c in candidates:
        for u in c.out_links:
            if "pdf" in u.lower():
                pdf_links.append(u)
    assert len(pdf_links) >= 2


def test_extract_from_alfolio_fixture_prefers_bibliography_items():
    html = (FIXTURE_DIR / "alfolio_homepage.html").read_text()
    base = "https://huqianshan.github.io/"
    soup = BeautifulSoup(html, "html.parser")
    candidates = extract_publications(soup, base)

    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.title_guess == "R2Hash: A Read-Optimized and Resize-Friendly Hashing Index for Persistent Memory"
    assert candidate.year_guess == "2025"
    assert "Jinlei Hu" in candidate.authors_guess
    assert any(url.endswith("/assets/pdf/ICCD25_RRHash_Online.pdf") for url in candidate.out_links)
