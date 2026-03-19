from __future__ import annotations

from urllib.parse import urlparse

from homepage2paper.fetcher.http_client import HttpClient


def looks_like_pdf_url(url: str, anchor_text: str = "") -> bool:
    parsed = urlparse(url.lower())
    if parsed.path.endswith(".pdf"):
        return True
    text = anchor_text.lower()
    return any(k in text for k in ("pdf", "full text", "download"))


def is_pdf_response(content_type: str, first_bytes: bytes) -> bool:
    if "application/pdf" in (content_type or "").lower():
        return True
    return first_bytes.startswith(b"%PDF-")


def validate_pdf_url(client: HttpClient, url: str) -> bool:
    head = client.head(url, allow_redirects=True)
    ctype = head.headers.get("Content-Type", "")
    if "application/pdf" in ctype.lower():
        return True
    # Fallback to tiny GET for servers not supporting HEAD.
    resp = client.get(url, headers={"Range": "bytes=0-7"}, stream=False, allow_redirects=True)
    return is_pdf_response(resp.headers.get("Content-Type", ""), resp.content[:8])
