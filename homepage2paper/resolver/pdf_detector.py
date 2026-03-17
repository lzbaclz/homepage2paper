"""PDF link detection and validation."""

import requests
from urllib.parse import urlparse

from homepage2paper.models import PdfCandidate

PDF_EXT = (".pdf",)
PDF_HINTS = ("pdf", "full text", "download", "fulltext")


def is_likely_pdf_url(url: str, anchor_text: str = "") -> bool:
    """Check if URL or anchor suggests PDF."""
    if not url:
        return False
    url_lower = url.lower()
    anchor_lower = anchor_text.lower()
    if any(url_lower.endswith(ext) for ext in PDF_EXT):
        return True
    if any(h in url_lower for h in PDF_HINTS):
        return True
    if any(h in anchor_lower for h in PDF_HINTS):
        return True
    return False


def verify_pdf_url(url: str, session: requests.Session, timeout: int = 15) -> bool:
    """Verify URL returns valid PDF (Content-Type or %PDF- prefix)."""
    try:
        resp = session.head(url, timeout=timeout, allow_redirects=True)
        ct = resp.headers.get("Content-Type", "").lower()
        if "application/pdf" in ct:
            return True
        # Some servers don't set Content-Type on HEAD, try GET for first bytes
        if resp.status_code == 200 and "application/pdf" not in ct:
            resp2 = session.get(url, timeout=timeout, stream=True)
            chunk = resp2.raw.read(8)
            return chunk.startswith(b"%PDF-")
        return False
    except Exception:
        return False


def extract_pdf_candidates_from_links(
    links: list[tuple[str, str]], base_url: str
) -> list[PdfCandidate]:
    """From (url, anchor) pairs, return PDF candidates."""
    from homepage2paper.utils.url_tools import normalize_url

    candidates = []
    for href, anchor in links:
        full_url = normalize_url(href, base_url)
        if full_url and is_likely_pdf_url(full_url, anchor):
            candidates.append(
                PdfCandidate(url=full_url, source="direct_homepage", anchor_text=anchor)
            )
    return candidates
