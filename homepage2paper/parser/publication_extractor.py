from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from homepage2paper.models import PaperCandidate

YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
NUMBERED_CITE_RE = re.compile(r"^\s*\[(\d+)\]\s*")
VENUE_TYPE_RE = re.compile(r"\[([JCM](?:/OL)?)\]", re.I)
PATENT_RE = re.compile(r"(专利|patent|CN\s?\d{6,}|US\s?Patent)", re.I)
NAV_KEYWORDS = re.compile(
    r"^(首页|登录|注册|联系|关于|English|Toggle|Copyright|版权|地址|电话|邮箱|ICP)",
    re.I,
)


def extract_publications(soup: BeautifulSoup, base_url: str) -> list[PaperCandidate]:
    results: list[PaperCandidate] = []
    seen_titles: set[str] = set()

    results += _extract_numbered_citations(soup, base_url, seen_titles)
    if len(results) < 3:
        results += _extract_structured_blocks(soup, base_url, seen_titles)
    return results


def _extract_numbered_citations(
    soup: BeautifulSoup, base_url: str, seen_titles: set[str]
) -> list[PaperCandidate]:
    results: list[PaperCandidate] = []
    for p_tag in soup.find_all(["p", "div", "span", "td"]):
        text = p_tag.get_text(" ", strip=True)
        text = " ".join(text.split())
        m = NUMBERED_CITE_RE.match(text)
        if not m:
            continue
        body = NUMBERED_CITE_RE.sub("", text).strip()
        if len(body) < 20:
            continue
        if PATENT_RE.search(body):
            continue
        title = _parse_citation_title(body)
        if not title or len(title) < 8:
            continue
        title_key = title.lower().strip()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        authors = _parse_citation_authors(body)
        year_match = YEAR_RE.search(text)
        anchors = p_tag.find_all("a", href=True) if isinstance(p_tag, Tag) else []
        out_links = [urljoin(base_url, a["href"]) for a in anchors]
        results.append(
            PaperCandidate(
                title_guess=title,
                source_link=base_url,
                out_links=out_links,
                authors_guess=authors,
                year_guess=year_match.group(0) if year_match else "",
                confidence=0.9,
                needs_review=False,
            )
        )
    return results


def _parse_citation_title(body: str) -> str:
    vm = VENUE_TYPE_RE.search(body)
    if vm:
        before_venue = body[: vm.start()]
        parts = re.split(r"\.\s+", before_venue)
        if len(parts) >= 2:
            return parts[-1].strip().rstrip(".")
        return before_venue.strip().rstrip(".")

    parts = re.split(r"\.\s+", body)
    if len(parts) >= 2:
        candidate = parts[1] if len(parts) > 2 else parts[-1]
        return candidate.strip().rstrip(".")[:240]
    return ""


def _parse_citation_authors(body: str) -> str:
    parts = re.split(r"\.\s+", body, maxsplit=1)
    if len(parts) >= 2:
        return parts[0].strip()
    return ""


def _extract_structured_blocks(
    soup: BeautifulSoup, base_url: str, seen_titles: set[str]
) -> list[PaperCandidate]:
    blocks = soup.select("li, article, div.publication, div.paper")
    results: list[PaperCandidate] = []
    for block in blocks:
        anchors = block.find_all("a", href=True)
        if not anchors:
            continue
        text = " ".join(block.get_text(" ", strip=True).split())
        if len(text) < 20 or NAV_KEYWORDS.match(text):
            continue
        if _is_nav_item(block, text):
            continue
        title = _guess_title(block, anchors, text)
        if not title or len(title) < 8:
            continue
        title_key = title.lower().strip()
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        year_match = YEAR_RE.search(text)
        out_links = [urljoin(base_url, a["href"]) for a in anchors]
        confidence = 0.8 if len(title.split()) >= 4 else 0.5
        authors = _guess_authors(block)
        results.append(
            PaperCandidate(
                title_guess=title,
                source_link=base_url,
                out_links=out_links,
                authors_guess=authors,
                year_guess=year_match.group(0) if year_match else "",
                confidence=confidence,
                needs_review=confidence < 0.6,
            )
        )
    return results


def _is_nav_item(block: Tag, text: str) -> bool:
    if len(text) < 30 and block.find("a") and not block.find(["strong", "b", "em"]):
        inner_links = block.find_all("a")
        link_text_len = sum(len(a.get_text(strip=True)) for a in inner_links)
        if link_text_len > len(text) * 0.7:
            return True
    parent = block.parent
    if parent and parent.name in ("nav", "ul"):
        if parent.name == "nav":
            return True
        siblings = parent.find_all(block.name, recursive=False)
        if len(siblings) > 8:
            short = sum(1 for s in siblings if len(s.get_text(strip=True)) < 20)
            if short > len(siblings) * 0.6:
                return True
    return False


def _guess_authors(block: Tag) -> str:
    author_div = block.select_one(".author, [class*=author]")
    if author_div:
        return author_div.get_text(" ", strip=True)
    return ""


def _guess_title(block: Tag, anchors, block_text: str) -> str:
    title_div = block.select_one(".title, [class*=title]")
    if title_div and title_div.get_text(strip=True):
        txt = title_div.get_text(" ", strip=True)
        if len(txt) >= 8:
            return txt
    for tag_name in ["strong", "b"]:
        found = block.find(tag_name)
        if found and found.get_text(strip=True):
            txt = found.get_text(" ", strip=True)
            if len(txt) >= 8:
                return txt
    for a in anchors:
        txt = a.get_text(" ", strip=True)
        words = txt.split()
        if len(words) >= 4 and "pdf" not in txt.lower():
            return txt
    segments = [s.strip() for s in block_text.split(".") if s.strip()]
    if segments and len(segments[0]) >= 8:
        return segments[0][:240]
    return ""
