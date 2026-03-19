from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

NOISE_QUERY_KEYS = {"utm_source", "utm_medium", "utm_campaign", "ref", "source"}


def normalize_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    parsed = urlparse(url)
    query_pairs = [(k, v) for k, v in parse_qsl(parsed.query) if k not in NOISE_QUERY_KEYS]
    cleaned = parsed._replace(fragment="", query=urlencode(query_pairs))
    return urlunparse(cleaned)


def canonicalize_url(url: str) -> str:
    parsed = urlparse(normalize_url(url))
    path = parsed.path or "/"
    cleaned = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower(),
        path=path.rstrip("/") or "/",
    )
    return urlunparse(cleaned)
