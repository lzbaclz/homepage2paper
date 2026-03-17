"""Search provider abstraction - Bing implementation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

import requests


@dataclass
class SearchResult:
    """A single search result."""

    url: str
    title: str
    snippet: str = ""


class SearchProvider(ABC):
    """Abstract search provider interface."""

    @abstractmethod
    def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        """Search and return result URLs."""
        ...


class BingSearchProvider(SearchProvider):
    """Bing Web Search API v7 provider."""

    def __init__(self, api_key: str, timeout: int = 15):
        self.api_key = api_key
        self.timeout = timeout
        self.base_url = "https://api.bing.microsoft.com/v7.0/search"

    def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        """Search Bing and return web results."""
        if not self.api_key:
            return []
        headers = {"Ocp-Apim-Subscription-Key": self.api_key}
        params = {"q": query, "count": min(max_results, 50), "mkt": "en-us"}
        try:
            resp = requests.get(
                self.base_url,
                headers=headers,
                params=params,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            results = []
            for item in data.get("webPages", {}).get("value", [])[:max_results]:
                results.append(
                    SearchResult(
                        url=item.get("url", ""),
                        title=item.get("name", ""),
                        snippet=item.get("snippet", ""),
                    )
                )
            return results
        except Exception:
            return []


class MockSearchProvider(SearchProvider):
    """Mock provider for testing - returns no results or fixture data."""

    def __init__(self, fixture_results: Optional[list[SearchResult]] = None):
        self.fixture_results = fixture_results or []

    def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        """Return fixture or empty."""
        return self.fixture_results[:max_results]
