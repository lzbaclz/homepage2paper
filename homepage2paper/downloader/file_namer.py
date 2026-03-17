"""File naming for downloaded PDFs."""

import re
from pathlib import Path
from typing import Optional


def slugify(s: str, max_len: int = 80) -> str:
    """Convert string to filesystem-safe slug."""
    s = s.strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "_", s)
    s = s.strip("_")
    return s[:max_len] if len(s) > max_len else s


def first_author_surname(authors: str) -> str:
    """Extract first author surname (last word before comma or first word)."""
    if not authors or not authors.strip():
        return "unknown"
    parts = authors.split(",")[0].strip().split()
    return parts[-1].lower() if parts else "unknown"


def make_pdf_filename(
    title: str,
    authors: str = "",
    year: str = "",
    first_author: Optional[str] = None,
) -> str:
    """Generate filename: {first_author}_{year}_{title_slug}.pdf"""
    if first_author and first_author != "unknown":
        author = first_author
    else:
        author = first_author_surname(authors)
    year_part = year.strip() if year else "unknown"
    title_slug = slugify(title) or "paper"
    return f"{author}_{year_part}_{title_slug}.pdf"
