"""HTML page fetcher."""

import requests

from homepage2paper.fetcher.http_client import create_session, fetch_url


def fetch_html(url: str, timeout: int = 30, max_retries: int = 3) -> str:
    """Fetch HTML content from URL."""
    session = create_session(timeout=timeout, max_retries=max_retries)
    return fetch_html_with_session(url, session, timeout)


def fetch_html_with_session(
    url: str, session: requests.Session, timeout: int = 30
) -> str:
    """Fetch HTML using an existing session (for multi-page crawl)."""
    resp = fetch_url(url, session, timeout=timeout)
    resp.encoding = resp.apparent_encoding or "utf-8"
    return resp.text
