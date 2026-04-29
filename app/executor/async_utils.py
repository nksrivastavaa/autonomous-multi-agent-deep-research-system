import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def timed_call(name: str, fn: Callable[[], Awaitable[T]]) -> tuple[str, T, float]:
    start = time.perf_counter()
    result = await fn()
    return name, result, (time.perf_counter() - start) * 1000
