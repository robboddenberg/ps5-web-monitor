"""Hauptschleife, Konsolenausgabe und CLI-Einstiegspunkt des PS5-Monitors."""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from ps5_monitor.config import (
    MonitorConfig,
    format_cents_eur,
    load_config,
    redact_webhook_url,
)
from ps5_monitor.fetcher import ShopFetcher
from ps5_monitor.models import CycleSummary, ShopTarget, StockStatus
from ps5_monitor.notifier import DiscordNotifier
from ps5_monitor.storage import MonitorStateStorage


def _configure_console_utf8() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def format_cycle_report(summary: CycleSummary, discord_info: dict | None = None) -> str:
    """Erstellt eine ruhige, klar lesbare deutsche Konsolenausgabe fuer einen Zyklus."""
    ts = summary.checked_at
    if "T" in ts:
        ts = ts.split("T", 1)[1][:8]

    lines = [
        f"=== PS5 Monitor | Durchlauf #{summary.cycle_number} | {ts} ===",
    ]

    if summary.hits:
        lines.append(f"HIT GEFUNDEN! ({len(summary.hits)} Treffer im Preislimit):")
        for hit in summary.hits:
            price = format_cents_eur(hit.price_cents)
            lines.append(
                f"  [HIT] {hit.target.shop} | {hit.target.name} | {price} | {hit.target.url}"
            )
    else:
        lines.append("Noch kein Hit gefunden.")

    oos = len(summary.out_of_stock)
    over = len(summary.over_budget)
    blocked = sum(1 for r in summary.results if r.status == StockStatus.BLOCKED)
    rate_limited = sum(
        1 for r in summary.results if r.status == StockStatus.RATE_LIMITED
    )
    errors = sum(
        1
        for r in summary.results
        if r.status in {StockStatus.ERROR, StockStatus.UNKNOWN}
    )

    lines.append(
        f"Statistik: Geprueft={len(summary.results)} | Ausverkauft={oos} | "
        f"Ueber Budget={over} | Blockiert={blocked} | RateLimit={rate_limited} | Fehler/Unklar={errors}"
    )

    if summary.over_budget:
        for res in summary.over_budget:
            lines.append(
                f"  [Ueber Budget] {res.target.shop} | {res.target.name} | "
                f"{format_cents_eur(res.price_cents)} (Limit: {format_cents_eur(res.max_price_cents)})"
            )

    if blocked or rate_limited or errors:
        for res in summary.blocked_or_errors:
            lines.append(
                f"  [{res.status.value}] {res.target.shop} | {res.target.name} | {res.detail}"
            )

    if discord_info is not None:
        action = discord_info.get("no_hit_action", "none")
        hits_sent = discord_info.get("hits_sent", 0)
        tg_sent = discord_info.get("telegram_hits_sent", 0)
        lines.append(
            f"Benachrichtigung: discord_hits={hits_sent} | telegram_hits={tg_sent} | status_aktion={action}"
        )
        for err in discord_info.get("errors", []):
            lines.append(f"  [Benachrichtigungs-Hinweis] {err}")

    return "\n".join(lines)


async def run_single_cycle(
    config: MonitorConfig,
    targets: list[ShopTarget],
    fetcher: ShopFetcher,
    storage: MonitorStateStorage,
    notifier: DiscordNotifier,
    dry_run: bool = False,
) -> tuple[CycleSummary, dict]:
    """Fuehrt genau einen kompletten Pruefzyklus inklusive Discord-Update aus."""
    cycle_no = storage.cycle_count + 1
    results = await fetcher.check_all(targets)
    checked_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    summary = CycleSummary(
        cycle_number=cycle_no,
        checked_at=checked_at,
        results=results,
    )
    discord_info = await notifier.notify_cycle(summary, dry_run=dry_run)
    storage.record_cycle(summary, dry_run=dry_run)
    return summary, discord_info


async def run_loop(
    config: MonitorConfig,
    targets: list[ShopTarget],
    once: bool = False,
    dry_run: bool = False,
    fetcher: ShopFetcher | None = None,
    storage: MonitorStateStorage | None = None,
    notifier: DiscordNotifier | None = None,
) -> int:
    """Startet den Monitor fuer einen Einzeldurchlauf oder den Dauerbetrieb."""
    active_storage = storage or MonitorStateStorage(config.state_path)
    active_fetcher = fetcher or ShopFetcher(config)
    active_notifier = notifier or DiscordNotifier(config, active_storage)

    webhook_status = (
        redact_webhook_url(config.effective_status_webhook)
        if config.effective_status_webhook
        else "nicht konfiguriert"
    )
    webhook_hit = (
        redact_webhook_url(config.effective_hit_webhook)
        if config.effective_hit_webhook
        else "nicht konfiguriert"
    )
    telegram_info = (
        f"aktiv ({len(config.telegram_chat_ids)} Chat(s))"
        if config.has_telegram
        else "nicht konfiguriert"
    )
    print(
        f"PS5 Monitor gestartet: {len(targets)} aktive Produktseiten | "
        f"Intervall={config.check_interval_seconds}s | "
        f"Status-Modus={config.no_hit_discord_mode} | "
        f"Status-Webhook={webhook_status} | "
        f"Alarm-Webhook={webhook_hit} | "
        f"Telegram={telegram_info}"
    )

    if not targets:
        print("Warnung: Keine aktiven Shop-Targets gefunden. Bitte shops.json und ENABLED_MODELS pruefen.")
        return 1

    while True:
        started = time.monotonic()
        summary, discord_info = await run_single_cycle(
            config=config,
            targets=targets,
            fetcher=active_fetcher,
            storage=active_storage,
            notifier=active_notifier,
            dry_run=dry_run,
        )
        print(format_cycle_report(summary, discord_info))
        print("", flush=True)

        if once:
            return 0

        elapsed = time.monotonic() - started
        sleep_for = max(5.0, config.check_interval_seconds - elapsed)
        await asyncio.sleep(sleep_for)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ps5_monitor",
        description="Ueberwacht deutsche Shops auf PS5-Verfuegbarkeit und benachrichtigt per Discord.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Fuehrt nur einen einzigen Pruefdurchlauf aus und beendet sich danach.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Prueft alle Shops, sendet aber keine Discord-Nachrichten.",
    )
    parser.add_argument(
        "--test-discord",
        "--test-alerts",
        dest="test_discord",
        action="store_true",
        help="Sendet eine Testnachricht an Discord und optional Telegram.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=None,
        help="Ueberschreibt das Pruefintervall in Sekunden (z. B. 60).",
    )
    parser.add_argument(
        "--shops",
        type=Path,
        default=None,
        help="Pfad zur Shop-Konfigurationsdatei (Standard: shops.json).",
    )
    parser.add_argument(
        "--env",
        type=Path,
        default=None,
        help="Pfad zur .env-Datei (Standard: .env).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_console_utf8()
    args = build_arg_parser().parse_args(argv)
    config, targets = load_config(env_path=args.env, shops_path=args.shops)

    if args.interval is not None:
        config = MonitorConfig(
            discord_webhook_url=config.discord_webhook_url,
            discord_hit_webhook_url=config.discord_hit_webhook_url,
            discord_status_webhook_url=config.discord_status_webhook_url,
            telegram_bot_token=config.telegram_bot_token,
            telegram_chat_ids=config.telegram_chat_ids,
            check_interval_seconds=max(10, args.interval),
            domain_min_delay_seconds=config.domain_min_delay_seconds,
            request_timeout_seconds=config.request_timeout_seconds,
            no_hit_discord_mode=config.no_hit_discord_mode,
            heartbeat_minutes=config.heartbeat_minutes,
            hit_cooldown_minutes=config.hit_cooldown_minutes,
            discord_hit_mention=config.discord_hit_mention,
            enabled_models=config.enabled_models,
            enabled_shops=config.enabled_shops,
            monitor_source_label=config.monitor_source_label,
            max_prices_cents=config.max_prices_cents,
            max_price_override_cents=config.max_price_override_cents,
            state_path=config.state_path,
            shops_path=config.shops_path,
        )

    if args.test_discord:
        storage = MonitorStateStorage(config.state_path)
        notifier = DiscordNotifier(config, storage)
        ok, msg = asyncio.run(notifier.send_test_message())
        print(msg)
        return 0 if ok else 1

    try:
        return asyncio.run(
            run_loop(
                config=config,
                targets=targets,
                once=args.once,
                dry_run=args.dry_run,
            )
        )
    except KeyboardInterrupt:
        print("\nPS5 Monitor sauber beendet.")
        return 0
