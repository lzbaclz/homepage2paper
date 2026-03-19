from __future__ import annotations

import re

NOISE_RE = re.compile(r"\b(pdf|slides|code|poster|supplementary|download)\b", re.I)
YEAR_SUFFIX_RE = re.compile(r"[\(\[\-\,\s]*(19|20)\d{2}[\)\]]?\s*$")
SPACE_RE = re.compile(r"\s+")


def clean_title(raw: str) -> str:
    s = raw.strip()
    s = NOISE_RE.sub(" ", s)
    s = YEAR_SUFFIX_RE.sub("", s)
    s = s.strip(" -,:;|")
    s = SPACE_RE.sub(" ", s).strip()
    return s


def build_query(title: str, authors_guess: str = "", year_guess: str = "") -> str:
    parts = [f"\"{clean_title(title)}\""]
    if authors_guess:
        parts.append(authors_guess.split(",")[0].strip())
    if year_guess:
        parts.append(year_guess)
    return " ".join([p for p in parts if p])
