from __future__ import annotations

import requests

from homepage2paper.config import Config
from homepage2paper.models import ForbiddenError, NetworkError
from homepage2paper.utils.retry import retry_with_backoff

DEFAULT_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
)


class HttpClient:
    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": DEFAULT_UA})

    def request(self, method: str, url: str, **kwargs) -> requests.Response:
        timeout = kwargs.pop("timeout", self.config.timeout)

        def _send() -> requests.Response:
            try:
                resp = self.session.request(method, url, timeout=timeout, **kwargs)
            except requests.RequestException as exc:
                raise NetworkError(f"{method} {url} failed: {exc}") from exc
            if resp.status_code == 403:
                raise ForbiddenError(f"403 forbidden: {url}")
            if resp.status_code >= 500:
                raise NetworkError(f"{method} {url} server error: {resp.status_code}")
            return resp

        return retry_with_backoff(
            _send,
            attempts=self.config.retries,
            base_seconds=self.config.backoff_base,
            retry_on=(NetworkError,),
        )

    def get(self, url: str, **kwargs) -> requests.Response:
        return self.request("GET", url, **kwargs)

    def head(self, url: str, **kwargs) -> requests.Response:
        return self.request("HEAD", url, **kwargs)
