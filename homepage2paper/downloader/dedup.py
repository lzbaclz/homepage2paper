from __future__ import annotations

import hashlib
import threading
from pathlib import Path

from homepage2paper.utils.url_tools import canonicalize_url


class UrlDeduper:
    def __init__(self):
        self._seen: set[str] = set()
        self._lock = threading.Lock()

    def seen(self, url: str) -> bool:
        cu = canonicalize_url(url)
        with self._lock:
            if cu in self._seen:
                return True
            self._seen.add(cu)
            return False


class FileHashDeduper:
    def __init__(self):
        self._seen_hashes: set[str] = set()
        self._lock = threading.Lock()

    @staticmethod
    def sha256(path: Path) -> str:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def seen_hash(self, digest: str) -> bool:
        with self._lock:
            if digest in self._seen_hashes:
                return True
            self._seen_hashes.add(digest)
            return False
