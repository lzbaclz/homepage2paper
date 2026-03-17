"""Parse homepage and sub-pages to aggregate publications."""

import logging
import time
from typing import Callable

from homepage2paper.fetcher.html_fetcher import fetch_html_with_session
from homepage2paper.fetcher.subpage_crawler import crawl_subpages
from homepage2paper.models import PaperCandidate
from homepage2paper.parser.publication_extractor import extract_publications
from homepage2paper.utils.url_tools import normalize_url

logger = logging.getLogger("homepage2paper")

# Delay between sub-page fetches (seconds) to be polite
CRAWL_DELAY = 0.5


def parse_homepage_with_subpages(
    url: str,
    fetch_fn: Callable[[str, int], str],
    max_pages: int = 20,
    max_depth: int = 2,
    timeout: int = 30,
) -> list[PaperCandidate]:
    """
    Fetch main page and publication-related sub-pages, extract and deduplicate publications.
    """
    url = normalize_url(url)
    pages = crawl_subpages(url, fetch_fn, max_pages=max_pages, max_depth=max_depth, timeout=timeout)

    if not pages:
        return []

    all_candidates: list[PaperCandidate] = []
    seen_title_keys: set[str] = set()

    for i, page in enumerate(pages):
        if i > 0:
            time.sleep(CRAWL_DELAY)
        logger.info("Parsing page %d/%d: %s", i + 1, len(pages), page.url[:80])
        candidates = extract_publications(page.html, page.url)
        for c in candidates:
            key = c.title_guess[:100].lower().strip()
            if key in seen_title_keys:
                continue
            seen_title_keys.add(key)
            all_candidates.append(c)

    return all_candidates
