"""Datenmodelle fuer den PS5 Web-Monitor."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class StockStatus(str, Enum):
    """Moegliche Pruefergebnisse eines Shop-Targets."""

    HIT = "HIT"
    OVER_BUDGET = "OVER_BUDGET"
    OUT_OF_STOCK = "OUT_OF_STOCK"
    BLOCKED = "BLOCKED"
    RATE_LIMITED = "RATE_LIMITED"
    ERROR = "ERROR"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ShopTarget:
    """Konfiguration einer einzelnen zu ueberwachenden Produktseite."""

    id: str
    shop: str
    domain: str
    name: str
    model: str
    url: str
    parser: str = "jsonld"
    product_id_hint: str | None = None
    in_stock_keywords: tuple[str, ...] = ()
    out_of_stock_keywords: tuple[str, ...] = ()
    enabled: bool = True


@dataclass(frozen=True)
class CheckResult:
    """Ergebnis eines einzelnen Produktseiten-Checks."""

    target: ShopTarget
    status: StockStatus
    in_stock: bool
    price_cents: int | None
    max_price_cents: int | None
    raw_availability: str | None
    detected_title: str | None
    http_status: int | None
    detail: str
    checked_at: str


@dataclass
class CycleSummary:
    """Zusammenfassung eines kompletten Pruefdurchlaufs ueber alle Shops."""

    cycle_number: int
    checked_at: str
    results: list[CheckResult] = field(default_factory=list)

    @property
    def hits(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == StockStatus.HIT]

    @property
    def over_budget(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == StockStatus.OVER_BUDGET]

    @property
    def out_of_stock(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == StockStatus.OUT_OF_STOCK]

    @property
    def blocked_or_errors(self) -> list[CheckResult]:
        return [
            r
            for r in self.results
            if r.status
            in {
                StockStatus.BLOCKED,
                StockStatus.RATE_LIMITED,
                StockStatus.ERROR,
                StockStatus.UNKNOWN,
            }
        ]

    @property
    def cheapest_in_stock(self) -> CheckResult | None:
        priced = [r for r in self.results if r.in_stock and r.price_cents is not None]
        if not priced:
            return None
        return min(priced, key=lambda r: r.price_cents if r.price_cents is not None else 0)
