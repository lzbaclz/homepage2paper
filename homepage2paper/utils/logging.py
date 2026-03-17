"""Logging utilities."""

import logging
import uuid

logger = logging.getLogger("homepage2paper")


def get_trace_id() -> str:
    """Generate a short trace ID for a paper processing flow."""
    return str(uuid.uuid4())[:8]


def log_paper_start(trace_id: str, title: str, stage: str) -> None:
    """Log start of a processing stage for a paper."""
    logger.info("[%s] %s | %s", trace_id, stage, title[:60] + ("..." if len(title) > 60 else ""))

