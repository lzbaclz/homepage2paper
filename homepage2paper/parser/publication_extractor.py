"""Extract publication entries from homepage HTML."""

import re

from bs4 import BeautifulSoup

from homepage2paper.models import PaperCandidate
from homepage2paper.utils.url_tools import normalize_url


def _extract_authors_and_year(text: str) -> tuple[str, str]:
    """Extract authors and year from citation-style text."""
    authors_guess = ""
    year_guess = ""
    # Year: 19xx or 20xx
    year_match = re.search(r"\b(19|20)\d{2}\b", text)
    if year_match:
        year_guess = year_match.group(0)
    # Authors: format 1 - "Author1, Author2, and Author3, \"Title.\""
    match = re.search(r'^([^"]+?)(?:\s*[,.]\s*["\']|\.\s+["\'])', text)
    if match:
        authors_guess = match.group(1).strip()
    else:
        # Format 2 - "Title Author1, Author2, Author3 Venue Year" (authors at end before venue)
        in_match = re.search(r"^(.+?)\s+In\s+[A-Z]", text, re.IGNORECASE)
        if in_match:
            authors_guess = in_match.group(1).strip()
        else:
            # Format 3 - "Title ... Author1, Author2, Author3" - last comma-separated list
            parts = re.split(r"\s+(?:NSDI|OSDI|EuroSys|ASPLOS|SOSP|ATC|ICML|NeurIPS)\s+\d{4}", text, flags=re.I)
            if len(parts) >= 2:
                tail = parts[0]
                name_match = re.search(r"([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s*,\s*[A-Z][a-z]+\s+[A-Z][a-z]+)*)\s*$", tail)
                if name_match:
                    authors_guess = name_match.group(1).strip()
    return authors_guess, year_guess


def extract_publications(html: str, base_url: str) -> list[PaperCandidate]:
    """Extract paper candidates from HTML."""
    soup = BeautifulSoup(html, "html.parser")
    candidates: list[PaperCandidate] = []

    # Collect likely publication containers: li, article, div with class hints
    containers = []
    for tag in soup.find_all(["li", "article", "div"]):
        text = tag.get_text(separator=" ", strip=True)
        if len(text) < 20:  # Too short to be a paper
            continue
        # Heuristic: publication-like blocks often have links
        links = tag.find_all("a", href=True)
        if not links and "publication" not in str(tag.get("class", [])).lower():
            continue
        containers.append(tag)

    seen_titles: set[str] = set()
    for tag in containers:
        text = tag.get_text(separator=" ", strip=True)
        # Normalize for dedup
        title_key = text[:80].lower()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)

        links: list[tuple[str, str]] = []
        for a in tag.find_all("a", href=True):
            href = a.get("href", "").strip()
            if href and not href.startswith("#") and not href.startswith("mailto:"):
                full_url = normalize_url(href, base_url)
                if full_url:
                    links.append((full_url, a.get_text(strip=True)))

        # Guess title: first line or first 200 chars
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        title_guess = lines[0][:300] if lines else text[:300]
        authors_guess, year_guess = _extract_authors_and_year(text)

        candidates.append(
            PaperCandidate(
                title_guess=title_guess,
                authors_guess=authors_guess,
                year_guess=year_guess,
                out_links=[u for u, _ in links],
                out_links_with_anchors=links,
                source_url=base_url,
                needs_review=len(links) == 0,
            )
        )

    return candidates
