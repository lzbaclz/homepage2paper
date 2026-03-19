from __future__ import annotations

import logging
from pathlib import Path
from urllib.parse import urlparse

from homepage2paper.config import Config
from homepage2paper.downloader.dedup import FileHashDeduper
from homepage2paper.downloader.file_namer import make_filename
from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.models import ValidationError
from homepage2paper.resolver.pdf_detector import is_pdf_response

logger = logging.getLogger(__name__)


class PdfDownloader:
    def __init__(self, client: HttpClient, config: Config, hash_deduper: FileHashDeduper):
        self.client = client
        self.config = config
        self.hash_deduper = hash_deduper

    def download(
        self,
        pdf_url: str,
        out_root: Path,
        domain: str,
        title: str,
        authors_guess: str = "",
        year_guess: str = "",
        trace_id: str = "",
    ) -> tuple[Path, str]:
        year_dir = year_guess or "unknown"
        out_dir = out_root / "downloads" / domain / year_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        output = out_dir / make_filename(title, authors_guess, year_guess)
        logger.info("[%s] downloading %s -> %s", trace_id, pdf_url, output)
        resp = self.client.get(pdf_url, stream=True, allow_redirects=True)
        content = resp.content
        if not is_pdf_response(resp.headers.get("Content-Type", ""), content[:8]):
            raise ValidationError(f"not a PDF payload: {pdf_url}")
        if len(content) < self.config.min_pdf_bytes:
            raise ValidationError(f"pdf too small: {len(content)} bytes")
        output.write_bytes(content)
        digest = self.hash_deduper.sha256(output)
        if self.hash_deduper.seen_hash(digest):
            output.unlink(missing_ok=True)
            raise ValidationError("duplicate file hash")
        return output, digest


def get_domain(url: str) -> str:
    return urlparse(url).netloc.replace(":", "_")
