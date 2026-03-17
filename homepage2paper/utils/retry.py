"""Retry with exponential backoff."""

import time
from typing import Callable, TypeVar

T = TypeVar("T")


def retry_with_backoff(
    fn: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: tuple = (Exception,),
) -> T:
    """Execute fn with exponential backoff on failure."""
    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except exceptions as e:
            last_exc = e
            if attempt == max_retries:
                raise
            delay = min(base_delay * (2**attempt), max_delay)
            time.sleep(delay)
    raise last_exc  # type: ignore
