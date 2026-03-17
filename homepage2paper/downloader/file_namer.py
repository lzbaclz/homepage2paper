"""File naming for downloaded PDFs."""

import re
import unicodedata
from typing import Optional

from homepage2paper.parser.title_cleaner import clean_title


def slugify(s: str, max_len: int = 80) -> str:
    """Convert string to a compact ASCII filesystem-safe slug."""
    s = unicodedata.normalize("NFKD", s.strip())
    s = s.encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "_", s)
    s = s.strip("_")
    return s[:max_len] if len(s) > max_len else s


def first_author_surname(authors: str) -> str:
    """Extract first author surname (last word before comma or first word)."""
    if not authors or not authors.strip():
        return "unknown"
    first_author = re.split(r",|\band\b", authors, maxsplit=1, flags=re.IGNORECASE)[0]
    parts = re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)?", first_author)
    return parts[-1].lower() if parts else "unknown"


def make_pdf_filename(
    title: str,
    authors: str = "",
    year: str = "",
    first_author: Optional[str] = None,
) -> str:
    """Generate filename: {title}__{first_author}_{year}.pdf."""
    if first_author and first_author != "unknown":
        author = first_author
    else:
        author = first_author_surname(authors)
    year_part = year.strip() if year else "unknown"
    title_slug = slugify(clean_title(title) or title, max_len=120) or "paper"
    author_slug = slugify(author, max_len=32) or "unknown"
    return f"{title_slug}__{author_slug}_{year_part}.pdf"
