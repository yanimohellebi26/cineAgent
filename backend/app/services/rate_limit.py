"""Quotas that protect the server-side API key of the public demo.

In-memory, so they hold for a single process (one Render/HF instance). That is the
deployment target; a multi-instance setup would move this to Redis.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import UTC, datetime


class QuotaExceeded(Exception):
    def __init__(self, message: str, retry_after_s: int) -> None:
        super().__init__(message)
        self.retry_after_s = retry_after_s


class GenerationQuota:
    def __init__(self, per_ip_per_hour: int, per_day: int, clock=time.time) -> None:
        self._per_ip = per_ip_per_hour
        self._per_day = per_day
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._day = ""
        self._day_count = 0

    def check_and_consume(self, ip: str) -> None:
        now = self._clock()
        day = datetime.fromtimestamp(now, UTC).strftime("%Y-%m-%d")
        if day != self._day:
            self._day, self._day_count = day, 0
        if self._per_day and self._day_count >= self._per_day:
            raise QuotaExceeded("The demo has reached its daily limit. Try again tomorrow.", 3600)

        if self._per_ip:
            hits = self._hits[ip]
            while hits and now - hits[0] >= 3600:
                hits.popleft()
            if len(hits) >= self._per_ip:
                retry = int(3600 - (now - hits[0])) + 1
                raise QuotaExceeded(
                    f"Limit of {self._per_ip} generations per hour reached. "
                    f"Try again in {retry // 60 + 1} min.",
                    retry,
                )
            hits.append(now)
        self._day_count += 1

    def remaining(self, ip: str) -> int | None:
        if not self._per_ip:
            return None
        now = self._clock()
        return self._per_ip - sum(1 for t in self._hits.get(ip, ()) if now - t < 3600)
