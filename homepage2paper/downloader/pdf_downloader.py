"""PDF downloader with validation."""

from pathlib import Path

import requests

from homepage2paper.fetcher.http_client import create_session, fetch_url
from homepage2paper.downloader.file_namer import make_pdf_filename, first_author_surname
from homepage2paper.models import PaperCandidate

MIN_PDF_SIZE = 20 * 1024  # 20KB
PDF_MAGIC = b"%PDF-"


def is_valid_pdf_content(data: bytes) -> bool:
    """Check if content is valid PDF."""
    if len(data) < 8:
        return False
    return data.startswith(PDF_MAGIC)


def download_pdf(
    url: str,
    out_dir: Path,
    paper: PaperCandidate,
    session: requests.Session,
    timeout: int = 60,
    min_size: int = MIN_PDF_SIZE,
) -> Path | None:
    """Download PDF to out_dir, return path or None on failure."""
    try:
        resp = session.get(url, timeout=timeout, stream=True)
        resp.raise_for_status()
        data = resp.content
        if len(data) < min_size:
            return None
        if not is_valid_pdf_content(data):
            return None

        author = first_author_surname(paper.authors_guess)
        filename = make_pdf_filename(
            paper.title_guess,
            paper.authors_guess,
            paper.year_guess,
            author,
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / filename
        # Avoid overwrite: add suffix if exists
        if path.exists():
            stem, ext = path.stem, path.suffix
            i = 1
            while path.exists():
                path = out_dir / f"{stem}_{i}{ext}"
                i += 1
        path.write_bytes(data)
        return path
    except Exception:
        return None
