"""A tiny per-user rate limiter that protects the AI budget from spam."""

from __future__ import annotations

import time


class Throttle:
    def __init__(self, interval: float) -> None:
        self.interval = interval
        self._last: dict[int, float] = {}

    def allow(self, user_id: int, now: float | None = None) -> bool:
        """True if the user may send another AI request now."""
        now = time.monotonic() if now is None else now
        last = self._last.get(user_id)
        if last is not None and now - last < self.interval:
            return False
        self._last[user_id] = now
        return True
