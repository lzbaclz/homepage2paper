from __future__ import annotations

import re
import unicodedata


def slugify(text: str) -> str:
    s = text.strip()
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[^\w\s-]", " ", s)
    s = re.sub(r"[\s_]+", "_", s).strip("_")
    s = s[:120] or "paper"
    return s


def make_filename(title: str, authors_guess: str = "", year_guess: str = "") -> str:
    first_author = ""
    if authors_guess:
        raw = authors_guess.split(",")[0].strip()
        parts = raw.split()
        first_author = parts[-1] if parts else raw
    first_author = first_author or "unknown"
    year = year_guess or "unknown"
    return f"{slugify(first_author)}_{year}_{slugify(title)}.pdf"
