"""Extract publication entries from homepage HTML."""

import re

from bs4 import BeautifulSoup, Tag

from homepage2paper.models import PaperCandidate
from homepage2paper.utils.url_tools import normalize_url

PRIORITY_CONTAINER_SELECTORS = (
    ".publications ol.bibliography > li",
    "ol.bibliography > li",
    ".publications li",
    "#publications li",
    "li.entry",
)
DIV_CLASS_HINTS = (
    "publication",
    "publications",
    "pub",
    "paper",
    "papers",
    "bibliography",
    "entry",
)


def _normalize_text(text: str) -> str:
    """Collapse whitespace for cleaner title and author extraction."""
    return re.sub(r"\s+", " ", text).strip()


def _text_without_links(tag: Tag) -> str:
    """Get tag text with interactive link labels removed."""
    clone = BeautifulSoup(str(tag), "html.parser")
    for link in clone.find_all("a"):
        link.decompose()
    return _normalize_text(clone.get_text(separator=" ", strip=True))


def _dedup_containers(tags: list[Tag]) -> list[Tag]:
    """Keep container order while removing duplicates."""
    seen_ids: set[int] = set()
    deduped: list[Tag] = []
    for tag in tags:
        tag_id = id(tag)
        if tag_id in seen_ids:
            continue
        seen_ids.add(tag_id)
        deduped.append(tag)
    return deduped


def _collect_candidate_containers(soup: BeautifulSoup) -> list[Tag]:
    """Prefer bibliography/publication items over generic containers."""
    for selector in PRIORITY_CONTAINER_SELECTORS:
        tags = [tag for tag in soup.select(selector) if isinstance(tag, Tag)]
        if tags:
            return _dedup_containers(tags)

    containers: list[Tag] = []
    for tag in soup.find_all(["li", "article", "div"]):
        text = _normalize_text(tag.get_text(separator=" ", strip=True))
        if len(text) < 20:
            continue
        if tag.name == "div":
            class_text = " ".join(tag.get("class", []))
            if not any(hint in class_text.lower() for hint in DIV_CLASS_HINTS):
                continue
        links = tag.find_all("a", href=True)
        if not links and tag.select_one(".title") is None and tag.find("strong") is None:
            continue
        containers.append(tag)
    return containers


def _extract_title(tag: Tag) -> str:
    """Extract a title from structured publication markup when possible."""
    title_el = tag.select_one(".title")
    if title_el is not None:
        return _normalize_text(title_el.get_text(separator=" ", strip=True))[:300]

    strong_el = tag.find("strong")
    if strong_el is not None:
        strong_text = _normalize_text(strong_el.get_text(separator=" ", strip=True))
        if strong_text:
            return strong_text[:300]

    text = _text_without_links(tag)
    match = re.match(
        r"(.+?)(?:\s+\((?:19|20)\d{2}[^)]*\)|\s+\((?:[A-Za-z][^)]*?(?:19|20)\d{2})\)|$)",
        text,
    )
    if match:
        return _normalize_text(match.group(1))[:300]
    return text[:300]


def _extract_authors_fallback(text: str) -> str:
    """Best-effort author extraction from citation-style plain text."""
    match = re.search(r'^([^"]+?)(?:\s*[,.]\s*["\']|\.\s+["\'])', text)
    if match:
        return _normalize_text(match.group(1))

    in_match = re.search(r"^(.+?)\s+In\s+[A-Z]", text, re.IGNORECASE)
    if in_match:
        return _normalize_text(in_match.group(1))

    parts = re.split(
        r"\s+(?:NSDI|OSDI|EuroSys|ASPLOS|SOSP|ATC|ICML|NeurIPS|ICCD)\s+\d{4}",
        text,
        flags=re.I,
    )
    if len(parts) >= 2:
        tail = parts[0]
        name_match = re.search(
            r"([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s*,\s*[A-Z][a-z]+\s+[A-Z][a-z]+)*)\s*$",
            tail,
        )
        if name_match:
            return _normalize_text(name_match.group(1))
    return ""


def _extract_authors_and_year(tag: Tag, text: str) -> tuple[str, str]:
    """Extract authors and year, preferring structured bibliography fields."""
    authors_guess = ""
    year_guess = ""

    author_el = tag.select_one(".author")
    if author_el is not None:
        authors_guess = _normalize_text(author_el.get_text(separator=" ", strip=True)).strip(" ,")
    else:
        authors_guess = _extract_authors_fallback(text)

    periodical_text = " ".join(
        _normalize_text(el.get_text(separator=" ", strip=True)) for el in tag.select(".periodical")
    )
    year_candidates = re.findall(r"\b(?:19|20)\d{2}\b", periodical_text or text)
    if year_candidates:
        year_guess = year_candidates[-1]

    return authors_guess, year_guess


def _extract_links(tag: Tag, base_url: str) -> list[tuple[str, str]]:
    """Extract normalized links, preferring explicit publication action buttons."""
    link_tags = list(tag.select(".links a[href]"))
    if not link_tags:
        link_tags = tag.find_all("a", href=True)

    links: list[tuple[str, str]] = []
    for link in link_tags:
        href = link.get("href", "").strip()
        if not href or href.startswith("#") or href.startswith("mailto:"):
            continue
        full_url = normalize_url(href, base_url)
        if full_url:
            links.append((full_url, _normalize_text(link.get_text(separator=" ", strip=True))))
    return links


def extract_publications(html: str, base_url: str) -> list[PaperCandidate]:
    """Extract paper candidates from HTML."""
    soup = BeautifulSoup(html, "html.parser")
    candidates: list[PaperCandidate] = []
    containers = _collect_candidate_containers(soup)

    seen_titles: set[str] = set()
    for tag in containers:
        text = _normalize_text(tag.get_text(separator=" ", strip=True))
        title_guess = _extract_title(tag)
        title_key = _normalize_text(title_guess).lower()[:160] if title_guess else text[:160].lower()
        if not title_key or title_key in seen_titles:
            continue
        seen_titles.add(title_key)

        links = _extract_links(tag, base_url)
        authors_guess, year_guess = _extract_authors_and_year(tag, _text_without_links(tag))

        candidates.append(
            PaperCandidate(
                title_guess=title_guess,
                authors_guess=authors_guess,
                year_guess=year_guess,
                out_links=[u for u, _ in links],
                out_links_with_anchors=links,
                source_url=base_url,
                needs_review=(not title_guess) or len(links) == 0,
            )
        )

    return candidates
