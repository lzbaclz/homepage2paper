"""Homepage parser - orchestrates extraction."""

from homepage2paper.fetcher.html_fetcher import fetch_html
from homepage2paper.parser.publication_extractor import extract_publications
from homepage2paper.utils.url_tools import normalize_url


def parse_homepage(url: str, timeout: int = 30) -> tuple[str, list]:
    """Fetch and parse homepage, return (html, paper_candidates)."""
    url = normalize_url(url)
    html = fetch_html(url, timeout=timeout)
    candidates = extract_publications(html, url)
    return html, candidates
