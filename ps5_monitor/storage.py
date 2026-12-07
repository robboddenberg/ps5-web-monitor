"""Atomare Zustands-Persistenz mit Backup-Rotation und Alert-Cooldown-Logik."""

from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ps5_monitor.models import CheckResult, CycleSummary, StockStatus

logger = logging.getLogger(__name__)

MAX_BACKUPS = 5


def _default_state() -> dict[str, Any]:
    return {
        "cycle_count": 0,
        "status_message_id": None,
        "last_heartbeat_at": None,
        "targets": {},
    }


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class MonitorStateStorage:
    """Verwaltet den Monitor-Zustand atomar mit rotierenden Backups (.bak.1..5)."""

    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self._state: dict[str, Any] = _default_state()
        self.load()

    @property
    def state(self) -> dict[str, Any]:
        return self._state

    @property
    def cycle_count(self) -> int:
        return int(self._state.get("cycle_count", 0))

    @property
    def status_message_id(self) -> str | None:
        val = self._state.get("status_message_id")
        return str(val) if val else None

    @status_message_id.setter
    def status_message_id(self, value: str | None) -> None:
        self._state["status_message_id"] = value

    @property
    def last_heartbeat_at(self) -> str | None:
        val = self._state.get("last_heartbeat_at")
        return str(val) if val else None

    @last_heartbeat_at.setter
    def last_heartbeat_at(self, value: str | None) -> None:
        self._state["last_heartbeat_at"] = value

    def load(self) -> dict[str, Any]:
        """Laedt den Zustand; faellt bei fehlender oder defekter Datei sicher zurueck."""
        if not self.state_path.exists():
            self._state = _default_state()
            return self._state

        try:
            raw = json.loads(self.state_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Zustandsdatei enthaelt kein JSON-Objekt")
            merged = _default_state()
            merged["cycle_count"] = int(raw.get("cycle_count", 0))
            merged["status_message_id"] = raw.get("status_message_id")
            merged["last_heartbeat_at"] = raw.get("last_heartbeat_at")
            targets = raw.get("targets", {})
            merged["targets"] = targets if isinstance(targets, dict) else {}
            self._state = merged
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            logger.warning(
                "Zustandsdatei %s beschaedigt, starte mit leerem Zustand (%s)",
                self.state_path,
                exc,
            )
            self._state = _default_state()
        return self._state

    def _rotate_backups(self) -> None:
        if not self.state_path.exists():
            return
        for idx in range(MAX_BACKUPS, 1, -1):
            src = Path(f"{self.state_path}.bak.{idx - 1}")
            dst = Path(f"{self.state_path}.bak.{idx}")
            if src.exists():
                shutil.copy2(src, dst)
        shutil.copy2(self.state_path, Path(f"{self.state_path}.bak.1"))

    def save(self) -> None:
        """Speichert den Zustand atomar ueber Tempdatei, fsync und Backup-Rotation."""
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self._rotate_backups()

        payload = json.dumps(self._state, ensure_ascii=False, indent=2)
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self.state_path.parent),
                prefix=f".{self.state_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as tmp:
                tmp_path = Path(tmp.name)
                tmp.write(payload)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_path, self.state_path)
        except Exception:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

    def should_alert_hit(
        self,
        target_id: str,
        price_cents: int | None,
        cooldown_minutes: int,
        now: datetime | None = None,
    ) -> bool:
        """Prueft ob fuer einen Hit ein neuer Discord-Alarm gesendet werden soll."""
        current = now or datetime.now(timezone.utc)
        target_state = self._state.get("targets", {}).get(target_id)
        if not isinstance(target_state, dict):
            return True

        last_alert_at = _parse_iso(target_state.get("last_alert_at"))
        if last_alert_at is None:
            return True

        if target_state.get("last_status") != StockStatus.HIT.value:
            return True

        last_alert_price = target_state.get("last_alert_price_cents")
        if (
            price_cents is not None
            and isinstance(last_alert_price, int)
            and price_cents < last_alert_price
        ):
            return True

        elapsed_seconds = (current - last_alert_at).total_seconds()
        return elapsed_seconds >= cooldown_minutes * 60

    def mark_hit_alerted(
        self, result: CheckResult, now: datetime | None = None
    ) -> None:
        """Merkt sich einen erfolgreich gesendeten Hit-Alarm fuer den Cooldown."""
        current = now or datetime.now(timezone.utc)
        targets = self._state.setdefault("targets", {})
        entry = targets.setdefault(result.target.id, {})
        entry["last_alert_at"] = current.isoformat()
        entry["last_alert_price_cents"] = result.price_cents

    def record_cycle(self, summary: CycleSummary, dry_run: bool = False) -> None:
        """Aktualisiert Zykluszaehler und Target-Stati und speichert bei Bedarf."""
        self._state["cycle_count"] = summary.cycle_number
        targets = self._state.setdefault("targets", {})

        for res in summary.results:
            entry = targets.setdefault(res.target.id, {})
            entry["last_status"] = res.status.value
            entry["last_price_cents"] = res.price_cents
            entry["last_checked_at"] = res.checked_at
            if res.status in {
                StockStatus.BLOCKED,
                StockStatus.RATE_LIMITED,
                StockStatus.ERROR,
            }:
                entry["consecutive_errors"] = int(entry.get("consecutive_errors", 0)) + 1
            else:
                entry["consecutive_errors"] = 0

        if not dry_run:
            self.save()
