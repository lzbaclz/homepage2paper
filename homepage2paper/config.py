"""Configuration for homepage2paper."""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Config:
    """Runtime configuration."""

    timeout: int = 30
    max_retries: int = 3
    concurrency: int = 3
    search_api_key: Optional[str] = field(default_factory=lambda: os.environ.get("BING_SEARCH_API_KEY"))
    min_pdf_size: int = 20 * 1024  # 20KB
    # Sub-page crawl
    follow_sub_pages: bool = True
    max_sub_pages: int = 20
    max_crawl_depth: int = 2

    @classmethod
    def from_env(cls) -> "Config":
        """Load config from environment."""
        return cls(
            timeout=int(os.environ.get("HOMEPAGE2PAPER_TIMEOUT", "30")),
            max_retries=int(os.environ.get("HOMEPAGE2PAPER_MAX_RETRIES", "3")),
            concurrency=int(os.environ.get("HOMEPAGE2PAPER_CONCURRENCY", "3")),
            search_api_key=os.environ.get("BING_SEARCH_API_KEY"),
            follow_sub_pages=os.environ.get("HOMEPAGE2PAPER_FOLLOW_SUB_PAGES", "1").lower() in ("1", "true", "yes"),
            max_sub_pages=int(os.environ.get("HOMEPAGE2PAPER_MAX_SUB_PAGES", "20")),
            max_crawl_depth=int(os.environ.get("HOMEPAGE2PAPER_MAX_CRAWL_DEPTH", "2")),
        )
