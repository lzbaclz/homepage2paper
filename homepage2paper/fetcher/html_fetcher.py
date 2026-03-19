from __future__ import annotations

from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.models import NetworkError
from homepage2paper.utils.url_tools import normalize_url


class HtmlFetcher:
    def __init__(self, client: HttpClient):
        self.client = client

    def fetch(self, url: str) -> tuple[str, str]:
        normalized = normalize_url(url)
        resp = self.client.get(normalized)
        if resp.status_code >= 400:
            raise NetworkError(f"html fetch failed: {resp.status_code} {normalized}")
        return normalized, resp.text
