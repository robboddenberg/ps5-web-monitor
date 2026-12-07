"""Tests fuer atomare Zustandsspeicherung, Backup-Rotation und Cooldown."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from ps5_monitor.models import CheckResult, CycleSummary, ShopTarget, StockStatus
from ps5_monitor.storage import MonitorStateStorage


def _sample_hit(price_cents: int = 53999) -> CheckResult:
    target = ShopTarget(
        id="mm_slim_disc",
        shop="MediaMarkt",
        domain="mediamarkt.de",
        name="PS5 Slim",
        model="slim_disc",
        url="https://www.mediamarkt.de/ps5",
    )
    return CheckResult(
        target=target,
        status=StockStatus.HIT,
        in_stock=True,
        price_cents=price_cents,
        max_price_cents=62000,
        raw_availability="instock",
        detected_title="PS5 Slim",
        http_status=200,
        detail="Verfuegbar",
        checked_at="2026-12-07T01:50:00+01:00",
    )


def test_atomic_save_and_backup_rotation(tmp_path: Path):
    state_file = tmp_path / "data" / "monitor_state.json"
    storage = MonitorStateStorage(state_file)
    assert storage.cycle_count == 0

    for i in range(1, 8):
        summary = CycleSummary(
            cycle_number=i,
            checked_at="2026-12-07T01:50:00+01:00",
            results=[],
        )
        storage.record_cycle(summary, dry_run=False)

    assert state_file.exists()
    for b in range(1, 6):
        assert Path(f"{state_file}.bak.{b}").exists()
    assert not Path(f"{state_file}.bak.6").exists()

    reloaded = MonitorStateStorage(state_file)
    assert reloaded.cycle_count == 7


def test_corrupted_state_recovers_cleanly(tmp_path: Path):
    state_file = tmp_path / "monitor_state.json"
    state_file.write_text("{kaputtes json", encoding="utf-8")

    storage = MonitorStateStorage(state_file)
    assert storage.cycle_count == 0
    assert storage.status_message_id is None


def test_hit_cooldown_and_price_drop_and_restock(tmp_path: Path):
    state_file = tmp_path / "monitor_state.json"
    storage = MonitorStateStorage(state_file)
    t0 = datetime(2026, 12, 7, 1, 50, tzinfo=timezone.utc)
    hit = _sample_hit(54999)

    assert storage.should_alert_hit(hit.target.id, hit.price_cents, 15, now=t0) is True

    storage.mark_hit_alerted(hit, now=t0)
    storage.record_cycle(CycleSummary(1, t0.isoformat(), [hit]), dry_run=False)

    # Innerhalb von 15 Minuten zum selben Preis: kein neuer Spam
    t1 = t0 + timedelta(minutes=5)
    assert storage.should_alert_hit(hit.target.id, 54999, 15, now=t1) is False

    # Preissenkung innerhalb des Cooldowns: sofort erneut alarmieren
    assert storage.should_alert_hit(hit.target.id, 49999, 15, now=t1) is True

    # Nach Ablauf des Cooldowns: wieder alarmieren
    t2 = t0 + timedelta(minutes=16)
    assert storage.should_alert_hit(hit.target.id, 54999, 15, now=t2) is True

    # Wenn zwischenzeitlich OUT_OF_STOCK war, loest erneuter HIT sofort Restock-Alarm aus
    oos = CheckResult(
        target=hit.target,
        status=StockStatus.OUT_OF_STOCK,
        in_stock=False,
        price_cents=54999,
        max_price_cents=62000,
        raw_availability="outofstock",
        detected_title="PS5 Slim",
        http_status=200,
        detail="Ausverkauft",
        checked_at=t1.isoformat(),
    )
    storage.record_cycle(CycleSummary(2, t1.isoformat(), [oos]), dry_run=False)
    assert storage.should_alert_hit(hit.target.id, 54999, 15, now=t1) is True
