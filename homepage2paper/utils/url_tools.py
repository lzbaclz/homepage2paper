"""URL normalization and utilities."""

from urllib.parse import urljoin, urlparse, urlunparse


def normalize_url(url: str, base: str = "") -> str:
    """Normalize URL: add scheme, remove fragment, resolve relative."""
    if not url or not url.strip():
        return ""
    url = url.strip()
    if base and not url.startswith(("http://", "https://")):
        # Ensure base ends with / for correct relative resolution (e.g. files/foo.pdf)
        base_for_join = base if base.rstrip("/").endswith((".html", ".htm", ".pdf")) else base.rstrip("/") + "/"
        url = urljoin(base_for_join, url)
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
        parsed = urlparse(url)
    # Remove fragment
    normalized = urlunparse(
        (parsed.scheme, parsed.netloc, parsed.path or "/", parsed.params, parsed.query, "")
    )
    return normalized
