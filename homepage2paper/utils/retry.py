from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def retry_with_backoff(
    fn: Callable[[], T],
    attempts: int,
    base_seconds: float,
    retry_on: tuple[type[BaseException], ...],
) -> T:
    last_exc: BaseException | None = None
    for i in range(attempts):
        try:
            return fn()
        except retry_on as exc:
            last_exc = exc
            if i == attempts - 1:
                break
            time.sleep(base_seconds * (2**i))
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("retry_with_backoff failed without exception")
