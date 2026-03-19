from __future__ import annotations

import logging

import requests
from bs4 import BeautifulSoup

from homepage2paper.config import Config
from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.models import NoResultError, PaperCandidate
from homepage2paper.parser.title_cleaner import build_query, clean_title
from homepage2paper.resolver.pdf_detector import looks_like_pdf_url, validate_pdf_url
from homepage2paper.resolver.search_provider import SearchProvider

logger = logging.getLogger(__name__)


class SearchResolver:
    def __init__(self, provider: SearchProvider, client: HttpClient, config: Config):
        self.provider = provider
        self.client = client
        self.config = config

    def resolve(self, paper: PaperCandidate) -> str:
        query = clean_title(paper.title_guess)
        if not query:
            raise NoResultError(f"empty query for {paper.title_guess}")
        for attempt in range(self.config.search_max_attempts):
            results = self.provider.search(query, max_results=self.config.search_max_results)
            for result in results:
                pdf_url = self._try_result(result)
                if pdf_url:
                    return pdf_url
        raise NoResultError(f"no PDF from search fallback for {paper.title_guess}")

    def _try_result(self, result) -> str:
        url = result.url
        snippet = getattr(result, "snippet", "")

        if snippet == "unpaywall_doi":
            return self._try_unpaywall(url)

        if looks_like_pdf_url(url, result.title):
            try:
                if validate_pdf_url(self.client, url):
                    return url
            except Exception:
                pass

        try:
            resp = self.client.get(url, allow_redirects=True)
            final_url = resp.url if hasattr(resp, "url") else url
            ct = resp.headers.get("Content-Type", "")
            if "application/pdf" in ct.lower() or resp.content[:5] == b"%PDF-":
                return final_url
            html = resp.text
            for pdf in self._extract_pdf_links(final_url, html):
                try:
                    if validate_pdf_url(self.client, pdf):
                        return pdf
                except Exception:
                    continue
        except Exception as exc:
            logger.debug("failed to fetch search result %s: %s", url, exc)

        return ""

    def _try_unpaywall(self, api_url: str) -> str:
        try:
            resp = requests.get(api_url, timeout=15, headers={"User-Agent": "homepage2paper/0.1"})
            if resp.status_code != 200:
                return ""
            data = resp.json()
            best = data.get("best_oa_location") or {}
            pdf_url = best.get("url_for_pdf", "")
            if pdf_url:
                return pdf_url
            landing = best.get("url_for_landing_page", "")
            if landing:
                return self._try_landing_page(landing)
        except Exception as exc:
            logger.debug("unpaywall failed: %s", exc)
        return ""

    def _try_landing_page(self, url: str) -> str:
        try:
            resp = self.client.get(url, allow_redirects=True)
            for pdf in self._extract_pdf_links(url, resp.text):
                if validate_pdf_url(self.client, pdf):
                    return pdf
        except Exception:
            pass
        return ""

    @staticmethod
    def _extract_pdf_links(base_url: str, html: str) -> list[str]:
        soup = BeautifulSoup(html, "html.parser")
        links = []
        for a in soup.select("a[href]"):
            href = a["href"]
            if href.startswith("http"):
                u = href
            elif href.startswith("/"):
                from urllib.parse import urlparse
                p = urlparse(base_url)
                u = f"{p.scheme}://{p.netloc}{href}"
            else:
                continue
            if looks_like_pdf_url(u, a.get_text(" ", strip=True)):
                links.append(u)
        return links
