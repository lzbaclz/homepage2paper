"""Title cleaning for search query generation."""

import re


# Common suffixes to strip (authors, venue, year patterns)
NOISE_PATTERNS = [
    r"\s*[-–—]\s*$",  # trailing dash
    r"\s*\(\d{4}\)\s*$",  # (2024)
    r"\s*\[\d{4}\]\s*$",  # [2024]
    r"\s*\d{4}\s*$",  # trailing year
    r"\s*\([^)]*\)\s*$",  # trailing parenthetical (venue, etc.)
    r"\s*\[[^\]]*\]\s*$",  # trailing bracket
    r"\s*[Pp]df\s*$",
    r"\s*[Ss]lides\s*$",
    r"\s*[Cc]ode\s*$",
    r"\s*\[[Pp]df\]\s*$",
    r"\s*\[[Ff]ull\s+[Tt]ext\]\s*$",
    r"\s*\[[Dd]ownload\]\s*$",
]


def clean_title(raw: str) -> str:
    """Clean paper title for search query."""
    if not raw or not raw.strip():
        return ""
    title = raw.strip()
    # Apply patterns repeatedly until stable
    for _ in range(3):
        prev = title
        for pat in NOISE_PATTERNS:
            title = re.sub(pat, "", title, flags=re.IGNORECASE)
        title = title.strip()
        if title == prev:
            break
    return title.strip()
