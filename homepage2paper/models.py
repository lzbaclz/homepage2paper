"""Data models for homepage2paper."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ResolutionMethod(str, Enum):
    """How the PDF was resolved."""

    DIRECT_HOMEPAGE = "direct_homepage"
    SEARCH_FALLBACK = "search_fallback"
    FAILED = "failed"


class FailureReason(str, Enum):
    """Categorized failure reasons."""

    NETWORK = "network"
    PARSE = "parse"
    FORBIDDEN = "forbidden"
    NO_RESULT = "no_result"
    INVALID_PDF = "invalid_pdf"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


@dataclass
class PaperCandidate:
    """A paper entry extracted from a homepage."""

    title_guess: str
    authors_guess: str = ""
    year_guess: str = ""
    out_links: list[str] = field(default_factory=list)
    out_links_with_anchors: list[tuple[str, str]] = field(default_factory=list)  # (url, anchor)
    source_url: str = ""
    needs_review: bool = False


@dataclass
class PdfCandidate:
    """A candidate PDF URL with metadata."""

    url: str
    source: str  # e.g. "direct_homepage", "search_fallback"
    title: str = ""
    anchor_text: str = ""


@dataclass
class DownloadResult:
    """Result of processing one paper."""

    title: str
    source_url: str
    resolution_method: ResolutionMethod
    status: str  # "success" | "failed"
    pdf_path: Optional[str] = None
    failure_reason: Optional[FailureReason] = None
    failure_detail: Optional[str] = None
