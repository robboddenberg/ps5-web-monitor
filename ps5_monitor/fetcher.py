"""Asynchroner HTTP-Fetcher mit Per-Domain-Pacing und Rate-Limit-Cooldown."""

from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timezone

import httpx

from ps5_monitor.config import MonitorConfig
from ps5_monitor.models import CheckResult, ShopTarget, StockStatus
from ps5_monitor.parser import evaluate_response

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}

_INITIAL_429_COOLDOWN_SECONDS = 180
_MAX_429_COOLDOWN_SECONDS = 600


class ShopFetcher:
    """Ruft Shop-Produktseiten parallel je Domain, aber gebremst pro Domain ab."""

    def __init__(
        self,
        config: MonitorConfig,
        client: httpx.AsyncClient | None = None,
        max_concurrency: int = 6,
    ) -> None:
        self.config = config
        self._external_client = client
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._domain_locks: dict[str, asyncio.Lock] = {}
        self._last_request_at: dict[str, float] = {}
        self._domain_cooldown_until: dict[str, float] = {}
        self._domain_backoff_seconds: dict[str, int] = {}

    def _get_domain_lock(self, domain: str) -> asyncio.Lock:
        lock = self._domain_locks.get(domain)
        if lock is None:
            lock = asyncio.Lock()
            self._domain_locks[domain] = lock
        return lock

    async def fetch_target(
        self, target: ShopTarget, client: httpx.AsyncClient
    ) -> CheckResult:
        """Prueft eine einzelne Shop-URL unter Beachtung von Pacing und Cooldown."""
        now_iso = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        max_price_cents = self.config.max_price_for_model(target.model)
        domain = target.domain.lower()

        lock = self._get_domain_lock(domain)
        async with lock:
            now_mono = time.monotonic()
            cooldown_until = self._domain_cooldown_until.get(domain, 0.0)
            if now_mono < cooldown_until:
                remaining = int(cooldown_until - now_mono)
                return CheckResult(
                    target=target,
                    status=StockStatus.RATE_LIMITED,
                    in_stock=False,
                    price_cents=None,
                    max_price_cents=max_price_cents,
                    raw_availability=None,
                    detected_title=None,
                    http_status=429,
                    detail=f"Domain pausiert wegen Rate-Limit (noch ca. {remaining}s)",
                    checked_at=now_iso,
                )

            min_delay = self.config.domain_min_delay_seconds
            last_req = self._last_request_at.get(domain)
            if last_req is not None and min_delay > 0:
                jitter = random.uniform(0.3, 1.0)
                target_time = last_req + min_delay + jitter
                wait_for = target_time - time.monotonic()
                if wait_for > 0:
                    await asyncio.sleep(wait_for)

            async with self._semaphore:
                self._last_request_at[domain] = time.monotonic()
                try:
                    response = await client.get(target.url)
                except httpx.HTTPError as exc:
                    return CheckResult(
                        target=target,
                        status=StockStatus.ERROR,
                        in_stock=False,
                        price_cents=None,
                        max_price_cents=max_price_cents,
                        raw_availability=None,
                        detected_title=None,
                        http_status=None,
                        detail=f"Netzwerkfehler ({type(exc).__name__})",
                        checked_at=datetime.now(timezone.utc)
                        .astimezone()
                        .isoformat(timespec="seconds"),
                    )

            checked_ts = (
                datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
            )
            if response.status_code == 429:
                prev = self._domain_backoff_seconds.get(domain, 0)
                next_cooldown = (
                    _INITIAL_429_COOLDOWN_SECONDS
                    if prev == 0
                    else min(prev * 2, _MAX_429_COOLDOWN_SECONDS)
                )
                self._domain_backoff_seconds[domain] = next_cooldown
                self._domain_cooldown_until[domain] = time.monotonic() + next_cooldown
            elif response.status_code < 400:
                self._domain_backoff_seconds.pop(domain, None)
                self._domain_cooldown_until.pop(domain, None)

            return evaluate_response(
                target=target,
                html=response.text,
                http_status=response.status_code,
                max_price_cents=max_price_cents,
                checked_at=checked_ts,
            )

    async def check_all(self, targets: list[ShopTarget]) -> list[CheckResult]:
        """Prueft alle uebergebenen Targets parallel ueber verschiedene Domains."""
        if not targets:
            return []

        if self._external_client is not None:
            tasks = [self.fetch_target(t, self._external_client) for t in targets]
            return list(await asyncio.gather(*tasks))

        timeout = httpx.Timeout(self.config.request_timeout_seconds)
        async with httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            timeout=timeout,
            follow_redirects=True,
        ) as client:
            tasks = [self.fetch_target(t, client) for t in targets]
            return list(await asyncio.gather(*tasks))
