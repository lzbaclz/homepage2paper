from __future__ import annotations

from bs4 import BeautifulSoup


def parse_homepage(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")
