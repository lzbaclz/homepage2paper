from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import requests

from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.models import NetworkError

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str = ""


class SearchProvider:
    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        raise NotImplementedError


class NoopSearchProvider(SearchProvider):
    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        return []


class BingSearchProvider(SearchProvider):
    endpoint = "https://api.bing.microsoft.com/v7.0/search"

    def __init__(self, client: HttpClient, api_key: str):
        self.client = client
        self.api_key = api_key

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        if not self.api_key:
            return []
        resp = self.client.get(
            self.endpoint,
            params={"q": query, "count": max_results},
            headers={"Ocp-Apim-Subscription-Key": self.api_key},
        )
        if resp.status_code >= 400:
            raise NetworkError(f"bing search failed: {resp.status_code}")
        data = resp.json()
        items = data.get("webPages", {}).get("value", [])
        return [
            SearchResult(title=i.get("name", ""), url=i.get("url", ""), snippet=i.get("snippet", ""))
            for i in items
            if i.get("url")
        ]


class OpenAlexProvider(SearchProvider):
    """Free academic search via OpenAlex API (no key required, 10 req/s polite pool)."""

    SEARCH_URL = "https://api.openalex.org/works"
    MIN_INTERVAL = 0.15

    def __init__(self, email: str = "homepage2paper@example.com"):
        self._email = email
        self._last_request: float = 0.0
        self._session = requests.Session()
        self._session.headers["User-Agent"] = f"mailto:{email}"

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.MIN_INTERVAL:
            time.sleep(self.MIN_INTERVAL - elapsed)
        self._last_request = time.monotonic()

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        clean_query = query.strip().strip('"')
        if not clean_query:
            return []
        self._throttle()
        try:
            resp = self._session.get(
                self.SEARCH_URL,
                params={"search": clean_query, "per_page": max_results},
                timeout=20,
            )
        except requests.RequestException as exc:
            logger.warning("openalex request failed: %s", exc)
            return []

        if resp.status_code == 429:
            logger.warning("openalex rate limited, backing off 5s")
            time.sleep(5)
            return []
        if resp.status_code >= 400:
            logger.warning("openalex error: %s", resp.status_code)
            return []

        data = resp.json()
        results: list[SearchResult] = []
        for work in data.get("results", []):
            oa = work.get("open_access") or {}
            loc = work.get("primary_location") or {}
            pdf_url = loc.get("pdf_url") or oa.get("oa_url") or ""
            doi = work.get("doi") or ""
            title = work.get("title") or ""

            if pdf_url:
                results.append(SearchResult(title=title, url=pdf_url, snippet="openalex_pdf"))
            if doi:
                doi_id = doi.replace("https://doi.org/", "")
                unpaywall_url = f"https://api.unpaywall.org/v2/{doi_id}?email={self._email}"
                results.append(SearchResult(title=title, url=unpaywall_url, snippet="unpaywall_doi"))

        return results[:max_results]


class SemanticScholarProvider(SearchProvider):
    """Free academic search via Semantic Scholar API (no key required, strict rate limit)."""

    SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
    FIELDS = "title,openAccessPdf,externalIds,url"
    MIN_INTERVAL = 4.0

    def __init__(self, api_key: str = ""):
        self._api_key = api_key
        self._last_request: float = 0.0
        self._session = requests.Session()
        self._session.headers["User-Agent"] = "homepage2paper/0.1"
        if api_key:
            self._session.headers["x-api-key"] = api_key
            self.MIN_INTERVAL = 1.0

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.MIN_INTERVAL:
            time.sleep(self.MIN_INTERVAL - elapsed)
        self._last_request = time.monotonic()

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        clean_query = query.strip().strip('"')
        if not clean_query:
            return []
        self._throttle()
        try:
            resp = self._session.get(
                self.SEARCH_URL,
                params={"query": clean_query, "limit": max_results, "fields": self.FIELDS},
                timeout=20,
            )
        except requests.RequestException as exc:
            logger.warning("semantic scholar request failed: %s", exc)
            return []

        if resp.status_code == 429:
            logger.warning("semantic scholar rate limited")
            return []
        if resp.status_code >= 400:
            return []

        data = resp.json()
        results: list[SearchResult] = []
        for paper in data.get("data", []):
            oa = paper.get("openAccessPdf") or {}
            pdf_url = oa.get("url", "")
            ext_ids = paper.get("externalIds") or {}
            arxiv_id = ext_ids.get("ArXiv", "")

            if pdf_url:
                results.append(SearchResult(title=paper.get("title", ""), url=pdf_url, snippet="s2_pdf"))
            if arxiv_id:
                results.append(SearchResult(
                    title=paper.get("title", ""),
                    url=f"https://arxiv.org/pdf/{arxiv_id}.pdf",
                    snippet="arxiv",
                ))

        return results[:max_results]
