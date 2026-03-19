from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class Config:
    timeout: int = 15
    concurrency: int = 4
    retries: int = 3
    backoff_base: float = 0.6
    min_pdf_bytes: int = 20 * 1024
    search_api_key: str = ""
    search_max_results: int = 5
    search_max_attempts: int = 2

    @classmethod
    def from_sources(
        cls,
        config_path: str | None = None,
        timeout: int | None = None,
        concurrency: int | None = None,
    ) -> "Config":
        cfg = cls()
        data: dict[str, Any] = {}
        if config_path:
            raw = Path(config_path).read_text(encoding="utf-8")
            data = json.loads(raw)
        cfg.timeout = int(os.getenv("H2P_TIMEOUT", data.get("timeout", cfg.timeout)))
        cfg.concurrency = int(
            os.getenv("H2P_CONCURRENCY", data.get("concurrency", cfg.concurrency))
        )
        cfg.search_api_key = os.getenv(
            "H2P_SEARCH_API_KEY", data.get("search_api_key", cfg.search_api_key)
        )
        cfg.retries = int(os.getenv("H2P_RETRIES", data.get("retries", cfg.retries)))
        cfg.backoff_base = float(
            os.getenv("H2P_BACKOFF_BASE", data.get("backoff_base", cfg.backoff_base))
        )
        cfg.search_max_results = int(
            os.getenv(
                "H2P_SEARCH_MAX_RESULTS",
                data.get("search_max_results", cfg.search_max_results),
            )
        )
        cfg.search_max_attempts = int(
            os.getenv(
                "H2P_SEARCH_MAX_ATTEMPTS",
                data.get("search_max_attempts", cfg.search_max_attempts),
            )
        )
        cfg.min_pdf_bytes = int(
            os.getenv("H2P_MIN_PDF_BYTES", data.get("min_pdf_bytes", cfg.min_pdf_bytes))
        )
        if timeout is not None:
            cfg.timeout = timeout
        if concurrency is not None:
            cfg.concurrency = concurrency
        return cfg
