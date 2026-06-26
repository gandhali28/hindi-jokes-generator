import asyncio
import random
import time
from typing import Callable, TypeVar

T = TypeVar("T")


def retry_with_backoff(func: Callable[[], T], max_retries: int = 3) -> T:
    """Retry synchronous function with exponential backoff + jitter."""
    last_exc = None
    for attempt in range(1, max_retries + 1):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < max_retries:
                delay = (2 ** (attempt - 1)) + random.uniform(0, 0.3)
                time.sleep(delay)
    if last_exc:
        raise last_exc
    raise RuntimeError("retry_with_backoff failed without exception")


async def async_sleep_backoff(attempt: int) -> None:
    delay = (2 ** (attempt - 1)) + random.uniform(0, 0.3)
    await asyncio.sleep(delay)

