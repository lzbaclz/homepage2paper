"""HTTP client with timeout and retry."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from homepage2paper.utils.retry import retry_with_backoff

DEFAULT_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def create_session(timeout: int = 30, max_retries: int = 3) -> requests.Session:
    """Create a requests session with retry and timeout."""
    session = requests.Session()
    session.headers.update({"User-Agent": DEFAULT_UA})
    retry_strategy = Retry(
        total=max_retries,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def fetch_url(url: str, session: requests.Session, timeout: int = 30) -> requests.Response:
    """Fetch URL with retry on transient errors."""
    def _get() -> requests.Response:
        resp = session.get(url, timeout=timeout)
        resp.raise_for_status()
        return resp

    return retry_with_backoff(
        _get,
        max_retries=2,
        base_delay=1.0,
        exceptions=(requests.RequestException,),
    )
