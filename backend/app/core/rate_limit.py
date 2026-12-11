import asyncio
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class ProcessRateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    def dependency(self, limit: int, window_seconds: int):
        async def check(request: Request) -> None:
            client_ip = request.client.host if request.client else "unknown"
            key = f"{client_ip}:{request.method}:{request.url.path}"
            now = time.monotonic()
            async with self._lock:
                events = self._events[key]
                while events and events[0] <= now - window_seconds:
                    events.popleft()
                if len(events) >= limit:
                    raise HTTPException(
                        status.HTTP_429_TOO_MANY_REQUESTS,
                        "Too many requests. Please try again later.",
                        headers={"Retry-After": str(window_seconds)},
                    )
                events.append(now)

        return check


auth_rate_limiter = ProcessRateLimiter()
