"""Crawl sub-pages of an academic homepage to discover publications."""

import re
from dataclasses import dataclass
from urllib.parse import urlparse, urlunparse

from bs4 import BeautifulSoup

from urllib.parse import urljoin as _urljoin

from homepage2paper.utils.url_tools import normalize_url


# Keywords in URL path or link text that suggest publication-related pages
PUBLICATION_PATH_HINTS = frozenset({
    "publication", "publications", "paper", "papers", "research", "pub",
    "publication-list", "publications.html", "pubs", "work", "works",
    "output", "outputs", "writing", "writings", "bibliography",
    "论文", "发表", "成果", "著作",
})
# Year pattern for links like /2024/, /papers/2023/
YEAR_IN_PATH = re.compile(r"/(19|20)\d{2}(/|$)")


def _canonical_crawl_url(url: str) -> str:
    """Canonical form for crawl dedup: strip trailing slash from path."""
    parsed = urlparse(url)
    path = (parsed.path or "/").rstrip("/") or "/"
    return urlunparse((parsed.scheme, parsed.netloc, path, parsed.params, parsed.query, ""))


def _same_domain(url: str, base: str) -> bool:
    """Check if url is same domain as base (or subdomain)."""
    try:
        return urlparse(url).netloc == urlparse(base).netloc
    except Exception:
        return False


# URL extensions we should NOT crawl (binary/media, not HTML pages)
NON_HTML_EXTENSIONS = frozenset({".pdf", ".ps", ".ppt", ".pptx", ".doc", ".docx", ".zip", ".tar", ".gz"})


def _is_publication_like_link(href: str, anchor: str, base_url: str) -> bool:
    """Heuristic: does this link look like a publication sub-page (HTML page to crawl)?"""
    if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
        return False
    full = normalize_url(_urljoin(base_url, href))
    if not full:
        return False
    parsed = urlparse(full)
    path_lower = (parsed.path or "").lower()
    # Exclude direct PDF/binary links - we want HTML pages that list papers, not the PDFs themselves
    if any(path_lower.endswith(ext) for ext in NON_HTML_EXTENSIONS):
        return False
    anchor_lower = anchor.lower()

    # Path hints
    for hint in PUBLICATION_PATH_HINTS:
        if hint in path_lower or hint in anchor_lower:
            return True
    # Year in path: /2024/, /papers/2023/
    if YEAR_IN_PATH.search(parsed.path or ""):
        return True
    # Anchor is a year
    if re.match(r"^(19|20)\d{2}$", anchor.strip()):
        return True
    # Short path with common patterns
    if re.search(r"/(pub|paper|research|work)s?/?$", path_lower):
        return True
    return False


def discover_subpage_urls(html: str, base_url: str) -> list[str]:
    """Extract URLs of likely publication sub-pages from HTML."""
    soup = BeautifulSoup(html, "html.parser")
    found: set[str] = set()
    base_domain = urlparse(base_url).netloc

    for a in soup.find_all("a", href=True):
        href = a.get("href", "").strip()
        anchor = a.get_text(strip=True)
        if not _is_publication_like_link(href, anchor, base_url):
            continue
        full = normalize_url(_urljoin(base_url, href))
        if not full or not _same_domain(full, base_url):
            continue
        # Skip if same page (ignore trailing slash)
        full_path = urlparse(full).path.rstrip("/") or "/"
        base_path = urlparse(base_url).path.rstrip("/") or "/"
        if full_path == base_path:
            continue
        # Use canonical form to avoid duplicates (e.g. /publications vs /publications/)
        canonical = _canonical_crawl_url(full)
        found.add(canonical)

    # Prioritize "publications" / "papers" links (most academic sites use these)
    def _priority(url: str) -> tuple[int, str]:
        p = (urlparse(url).path or "").lower()
        if "publication" in p or "publications" in p:
            return (0, url)
        if "paper" in p or "papers" in p:
            return (1, url)
        if "research" in p or "pub" in p:
            return (2, url)
        return (3, url)

    return sorted(found, key=_priority)


@dataclass
class CrawledPage:
    """A fetched page with its URL and HTML."""

    url: str
    html: str


def crawl_subpages(
    start_url: str,
    fetch_fn,
    max_pages: int = 20,
    max_depth: int = 2,
    timeout: int = 30,
) -> list[CrawledPage]:
    """
    BFS crawl from start_url, following publication-like links.
    Returns list of (url, html) for start_url and discovered sub-pages.
    """
    start_url = normalize_url(start_url)
    if not start_url:
        return []

    results: list[CrawledPage] = []
    seen: set[str] = set()
    queued: set[str] = {start_url}
    queue: list[tuple[str, int]] = [(start_url, 0)]  # (url, depth)

    while queue and len(results) < max_pages:
        url, depth = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)

        try:
            html = fetch_fn(url, timeout)
        except Exception:
            continue

        results.append(CrawledPage(url=url, html=html))

        if depth >= max_depth:
            continue

        sub_urls = discover_subpage_urls(html, url)
        for sub in sub_urls:
            sub_canon = _canonical_crawl_url(sub)
            if sub_canon not in queued and len(results) + len(queue) < max_pages:
                queued.add(sub_canon)
                queue.append((sub, depth + 1))  # keep original for fetch

    return results
