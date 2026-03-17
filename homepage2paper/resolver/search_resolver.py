"""Search-based PDF resolution for papers without direct links."""

import time
from typing import Optional

from homepage2paper.models import PaperCandidate, PdfCandidate
from homepage2paper.parser.title_cleaner import clean_title
from homepage2paper.resolver.pdf_detector import is_likely_pdf_url, verify_pdf_url
from homepage2paper.resolver.search_provider import SearchProvider, SearchResult
import requests


def build_search_query(title: str, authors: str = "", year: str = "") -> str:
    """Build search query: quoted title + author surname + year."""
    clean = clean_title(title)
    if not clean:
        return ""
    parts = [f'"{clean}"']
    if authors:
        # First author surname
        first = authors.split(",")[0].strip().split()
        if first:
            parts.append(first[-1])
    if year:
        parts.append(year)
    return " ".join(parts)


def extract_pdf_urls_from_search_results(
    results: list[SearchResult],
    session: requests.Session,
    timeout: int = 10,
    max_verify: int = 5,
) -> list[PdfCandidate]:
    """From search results, find URLs that look like PDFs and verify."""
    candidates: list[PdfCandidate] = []
    for r in results[:max_verify]:
        if is_likely_pdf_url(r.url, r.title) or is_likely_pdf_url(r.url, r.snippet):
            if verify_pdf_url(r.url, session, timeout):
                candidates.append(
                    PdfCandidate(url=r.url, source="search_fallback", title=r.title)
                )
                break  # First valid PDF wins
    return candidates


def resolve_via_search(
    paper: PaperCandidate,
    provider: SearchProvider,
    session: requests.Session,
    timeout: int = 15,
    max_results: int = 10,
    rate_limit_delay: float = 0.5,
) -> list[PdfCandidate]:
    """Try to find PDF via search for a paper without direct link."""
    query = build_search_query(
        paper.title_guess, paper.authors_guess, paper.year_guess
    )
    if not query:
        return []
    results = provider.search(query, max_results=max_results)
    time.sleep(rate_limit_delay)  # Rate limit
    return extract_pdf_urls_from_search_results(results, session, timeout)
