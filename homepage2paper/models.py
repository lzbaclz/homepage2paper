from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PaperCandidate:
    title_guess: str
    source_link: str
    out_links: list[str]
    authors_guess: str = ""
    year_guess: str = ""
    confidence: float = 0.0
    needs_review: bool = False
    trace_id: str = ""


@dataclass
class PdfCandidate:
    url: str
    source: str
    score: float = 0.0
    validated: bool = False


@dataclass
class DownloadResult:
    title: str
    source_link: str
    resolution_method: str
    status: str
    output_path: str = ""
    file_sha256: str = ""
    failure_reason: str = ""
    error_type: str = ""
    trace_id: str = ""
    extra: dict = field(default_factory=dict)


class Homepage2PaperError(Exception):
    """Base exception."""


class NetworkError(Homepage2PaperError):
    pass


class ParseError(Homepage2PaperError):
    pass


class ForbiddenError(Homepage2PaperError):
    pass


class NoResultError(Homepage2PaperError):
    pass


class ValidationError(Homepage2PaperError):
    pass


def classify_error(exc: Exception) -> tuple[str, str]:
    if isinstance(exc, ForbiddenError):
        return "forbidden", str(exc)
    if isinstance(exc, NetworkError):
        return "network", str(exc)
    if isinstance(exc, ParseError):
        return "parse", str(exc)
    if isinstance(exc, NoResultError):
        return "no_result", str(exc)
    if isinstance(exc, ValidationError):
        return "validation", str(exc)
    return "unknown", str(exc)
