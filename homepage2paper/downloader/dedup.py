"""URL and file deduplication."""

import hashlib
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse


# Query params to strip for canonical URL (tracking, session, etc.)
NOISE_QUERY_PARAMS = frozenset({
    "utm", "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term",
    "fbclid", "gclid", "ref", "source", "session", "sid", "token",
})


def canonical_url(url: str) -> str:
    """Normalize URL for dedup: strip fragment and noise query params."""
    if not url:
        return ""
    parsed = urlparse(url)
    query_params = parse_qs(parsed.query, keep_blank_values=False)
    filtered = {k: v for k, v in query_params.items() if k.lower() not in NOISE_QUERY_PARAMS}
    new_query = urlencode(filtered, doseq=True)
    return urlunparse((
        parsed.scheme or "https",
        parsed.netloc,
        parsed.path or "/",
        parsed.params,
        new_query,
        "",  # no fragment
    ))


def file_sha256(path: Path) -> str:
    """Compute SHA256 of file content."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def dedup_by_url(seen: set[str], url: str) -> bool:
    """Return True if url is new (not seen), and add to seen."""
    canon = canonical_url(url)
    if canon in seen:
        return False
    seen.add(canon)
    return True


def dedup_by_hash(seen: set[str], path: Path) -> bool:
    """Return True if file is new (hash not seen), and add hash to seen."""
    try:
        h = file_sha256(path)
        if h in seen:
            return False
        seen.add(h)
        return True
    except Exception:
        return True  # On error, allow (don't dedup)
