"""Tests fuer Discord-Webhook-Modi, Kanal-Trennung, Silent-Flag, Fehlerdetails und Redaktion."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx

from ps5_monitor.config import (
    MonitorConfig,
    redact_telegram_token,
    redact_webhook_url,
)
from ps5_monitor.models import CheckResult, CycleSummary, ShopTarget, StockStatus
from ps5_monitor.notifier import DiscordNotifier
from ps5_monitor.storage import MonitorStateStorage

WEBHOOK = "https://discord.com/api/webhooks/1234567890/superSecretTokenXYZ"
STATUS_WEBHOOK = "https://discord.com/api/webhooks/1111111111/statusSecretTokenAAA"
HIT_WEBHOOK = "https://discord.com/api/webhooks/2222222222/hitSecretTokenBBB"


def _make_config(
    tmp_path: Path,
    mode: str = "edit",
    *,
    separate_hooks: bool = False,
) -> MonitorConfig:
    return MonitorConfig(
        discord_webhook_url="" if separate_hooks else WEBHOOK,
        discord_status_webhook_url=STATUS_WEBHOOK if separate_hooks else "",
        discord_hit_webhook_url=HIT_WEBHOOK if separate_hooks else "",
        check_interval_seconds=300,
        no_hit_discord_mode=mode,
        heartbeat_minutes=30,
        hit_cooldown_minutes=15,
        discord_hit_mention="@everyone",
        enabled_models=("slim_digital", "slim_disc", "pro", "bundle", "refurbished"),
        max_prices_cents={
            "slim_digital": 65000,
            "slim_disc": 75000,
            "bundle": 85000,
            "pro": 105000,
            "refurbished": 90000,
        },
        state_path=tmp_path / "state.json",
    )


def _target(
    tid: str = "mm_slim",
    shop: str = "MediaMarkt",
    name: str = "PS5 Slim (mit Laufwerk)",
    model: str = "slim_disc",
) -> ShopTarget:
    return ShopTarget(
        id=tid,
        shop=shop,
        domain=f"{shop.lower()}.de",
        name=name,
        model=model,
        url=f"https://www.{shop.lower()}.de/ps5",
    )


def _no_hit_summary(cycle: int) -> CycleSummary:
    res = CheckResult(
        target=_target(),
        status=StockStatus.OUT_OF_STOCK,
        in_stock=False,
        price_cents=53999,
        max_price_cents=75000,
        raw_availability="outofstock",
        detected_title="PS5 Slim",
        http_status=200,
        detail="Ausverkauft",
        checked_at="2026-12-07T01:55:00+01:00",
    )
    return CycleSummary(
        cycle_number=cycle,
        checked_at="2026-12-07T01:55:00+01:00",
        results=[res],
    )


def _hit_summary(cycle: int) -> CycleSummary:
    res = CheckResult(
        target=_target(),
        status=StockStatus.HIT,
        in_stock=True,
        price_cents=53999,
        max_price_cents=75000,
        raw_availability="instock",
        detected_title="PS5 Slim",
        http_status=200,
        detail="Verfuegbar",
        checked_at="2026-12-07T01:55:00+01:00",
    )
    return CycleSummary(
        cycle_number=cycle,
        checked_at="2026-12-07T01:55:00+01:00",
        results=[res],
    )


def test_webhook_redaction():
    redacted = redact_webhook_url(WEBHOOK)
    assert "superSecretTokenXYZ" not in redacted
    assert "1234567890" not in redacted
    assert redacted.endswith("/webhooks/***/***")


def test_edit_mode_creates_then_patches_and_recovers_on_404(tmp_path: Path):
    calls: list[tuple[str, str, dict]] = []
    patch_should_404 = False

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        calls.append((request.method, str(request.url), body))
        if request.method == "POST":
            return httpx.Response(200, json={"id": "msg_999"})
        if request.method == "PATCH":
            if patch_should_404:
                return httpx.Response(404, json={"message": "Unknown Message"})
            return httpx.Response(200, json={"id": "msg_999"})
        return httpx.Response(400)

    async def _run():
        cfg = _make_config(tmp_path, mode="edit")
        storage = MonitorStateStorage(cfg.state_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            notifier = DiscordNotifier(cfg, storage, client=client)

            r1 = await notifier.notify_cycle(_no_hit_summary(1))
            assert r1["status_action"] == "created"
            assert calls[-1][2].get("flags") == 4096
            assert storage.status_message_id == "msg_999"

            r2 = await notifier.notify_cycle(_no_hit_summary(2))
            assert r2["status_action"] == "edited"
            assert "flags" not in calls[-1][2]

            nonlocal patch_should_404
            patch_should_404 = True
            r3 = await notifier.notify_cycle(_no_hit_summary(3))
            assert r3["status_action"] == "created"

    asyncio.run(_run())
    assert [c[0] for c in calls] == ["POST", "PATCH", "PATCH", "POST"]


def test_separate_hit_and_status_webhooks_with_errors_and_test_command(tmp_path: Path):
    sent: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        sent.append((str(request.url), body))
        return httpx.Response(200, json={"id": "msg_1"})

    summary = CycleSummary(
        cycle_number=4,
        checked_at="2026-12-07T02:10:00+01:00",
        results=[
            CheckResult(
                target=_target("alt_disc", "Alternate", "PS5 Slim Disc", "slim_disc"),
                status=StockStatus.HIT,
                in_stock=True,
                price_cents=54900,
                max_price_cents=75000,
                raw_availability="instock",
                detected_title="PS5 Slim",
                http_status=200,
                detail="Verfuegbar",
                checked_at="2026-12-07T02:10:00+01:00",
            ),
            CheckResult(
                target=_target("coolshop_b", "Coolshop", "PS5 Bundle", "bundle"),
                status=StockStatus.OVER_BUDGET,
                in_stock=True,
                price_cents=149900,
                max_price_cents=85000,
                raw_availability="instock",
                detected_title="PS5 Bundle",
                http_status=200,
                detail="Ueber Budget",
                checked_at="2026-12-07T02:10:00+01:00",
            ),
            CheckResult(
                target=_target("mm_err", "MediaMarkt", "PS5 Pro", "pro"),
                status=StockStatus.BLOCKED,
                in_stock=False,
                price_cents=None,
                max_price_cents=105000,
                raw_availability=None,
                detected_title=None,
                http_status=403,
                detail="HTTP 403 Zugriff durch Shop-Schutz blockiert",
                checked_at="2026-12-07T02:10:00+01:00",
            ),
        ],
    )

    async def _run():
        cfg = _make_config(tmp_path, mode="edit", separate_hooks=True)
        storage = MonitorStateStorage(cfg.state_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            notifier = DiscordNotifier(cfg, storage, client=client)
            res = await notifier.notify_cycle(summary, dry_run=False)
            assert res["hits_sent"] == 1
            assert res["status_action"] == "created"

            ok, msg = await notifier.send_test_message()
            assert ok is True
            assert "Status-Kanal" in msg and "Alarm-Kanal" in msg

    asyncio.run(_run())
    assert len(sent) == 4
    hit_req_url, hit_body = sent[0]
    status_req_url, status_body = sent[1]
    assert hit_req_url.startswith(HIT_WEBHOOK)
    assert hit_body.get("content", "").startswith("@everyone ")
    assert "https://www.alternate.de/ps5" in hit_body.get("content", "")
    assert "flags" not in hit_body
    assert "JETZT KAUFEN" in hit_body["embeds"][0]["title"]
    assert "HIER DIREKT ZUM SHOP" in hit_body["embeds"][0]["description"]

    assert status_req_url.startswith(STATUS_WEBHOOK)
    assert status_body.get("flags") == 4096
    status_fields = {f["name"]: f["value"] for f in status_body["embeds"][0]["fields"]}
    assert "Aktuelle Treffer (Direktlinks)" in status_fields
    assert "Aktive Preislimits" in status_fields
    assert "Refurb" in status_fields["Aktive Preislimits"]
    assert "MediaMarkt" in status_fields["Website-Fehler & Blockierungen"]
    assert "HTTP 403" in status_fields["Website-Fehler & Blockierungen"]

    # Testnachrichten: Status stumm (4096), Alarm laut (kein flags)
    assert sent[2][0].startswith(STATUS_WEBHOOK)
    assert sent[2][1].get("flags") == 4096
    assert sent[3][0].startswith(HIT_WEBHOOK)
    assert "flags" not in sent[3][1]


def test_status_error_field_truncates_safely_under_1024_chars(tmp_path: Path):
    errors = [
        CheckResult(
            target=_target(f"shop_{i}", f"Shop{i}", f"PS5 Modell Nummer {i}", "pro"),
            status=StockStatus.ERROR,
            in_stock=False,
            price_cents=None,
            max_price_cents=105000,
            raw_availability=None,
            detected_title=None,
            http_status=503,
            detail="Sehr langer Fehlertext zur sicheren Pruefung der Feldlaenge",
            checked_at="2026-12-07T02:10:00+01:00",
        )
        for i in range(25)
    ]
    summary = CycleSummary(
        cycle_number=1,
        checked_at="2026-12-07T02:10:00+01:00",
        results=errors,
    )
    cfg = _make_config(tmp_path, mode="edit", separate_hooks=True)
    storage = MonitorStateStorage(cfg.state_path)
    notifier = DiscordNotifier(cfg, storage)
    payload = notifier._build_status_payload(summary, include_silent_flag=True)
    for field in payload["embeds"][0]["fields"]:
        assert len(field["value"]) <= 1024


def test_hit_embed_with_mention_and_dry_run(tmp_path: Path):
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"id": "hit_1"})

    async def _run():
        cfg = _make_config(tmp_path, mode="edit", separate_hooks=True)
        storage = MonitorStateStorage(cfg.state_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            notifier = DiscordNotifier(cfg, storage, client=client)
            dry = await notifier.notify_cycle(_hit_summary(1), dry_run=True)
            assert dry["no_hit_action"] == "skipped_dry_run"
            assert len(calls) == 0

            live = await notifier.notify_cycle(_hit_summary(1), dry_run=False)
            assert live["hits_sent"] == 1
            assert len(calls) == 2
            assert calls[0]["content"].startswith("@everyone ")
            assert "JETZT KAUFEN" in calls[0]["embeds"][0]["title"]
            assert calls[1]["flags"] == 4096

    asyncio.run(_run())


def test_always_heartbeat_and_console_only_modes(tmp_path: Path):
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(204)

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            cfg_always = _make_config(tmp_path / "a", mode="always")
            st_always = MonitorStateStorage(cfg_always.state_path)
            n_always = DiscordNotifier(cfg_always, st_always, client=client)
            assert (await n_always.notify_cycle(_no_hit_summary(1)))["status_action"] == "posted"
            assert (await n_always.notify_cycle(_no_hit_summary(2)))["status_action"] == "posted"

            cfg_hb = _make_config(tmp_path / "b", mode="heartbeat")
            st_hb = MonitorStateStorage(cfg_hb.state_path)
            n_hb = DiscordNotifier(cfg_hb, st_hb, client=client)
            assert (await n_hb.notify_cycle(_no_hit_summary(1)))["status_action"] == "heartbeat_sent"
            assert (await n_hb.notify_cycle(_no_hit_summary(2)))["status_action"] == "heartbeat_skipped"

            cfg_con = _make_config(tmp_path / "c", mode="console_only")
            st_con = MonitorStateStorage(cfg_con.state_path)
            n_con = DiscordNotifier(cfg_con, st_con, client=client)
            assert (await n_con.notify_cycle(_no_hit_summary(1)))["status_action"] == "console_only"

    asyncio.run(_run())
    assert len(calls) == 3
    assert all(body.get("flags") == 4096 for body in calls)


def test_telegram_token_redaction():
    redacted = redact_telegram_token("123456789:AAFakeSecretTokenXYZ")
    assert "AAFakeSecretTokenXYZ" not in redacted
    assert redacted == "123456789:***"


def test_telegram_only_sends_real_hits_and_supports_multiple_chats(tmp_path: Path):
    tg_calls: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        tg_calls.append((str(request.url), json.loads(request.content.decode("utf-8"))))
        return httpx.Response(200, json={"ok": True})

    async def _run():
        cfg = MonitorConfig(
            discord_webhook_url="",
            discord_hit_webhook_url="",
            discord_status_webhook_url="",
            telegram_bot_token="123456789:AAFakeToken12345",
            telegram_chat_ids=("111111", "222222"),
            state_path=tmp_path / "state.json",
        )
        storage = MonitorStateStorage(cfg.state_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            notifier = DiscordNotifier(cfg, storage, client=client)

            no_hit = await notifier.notify_cycle(_no_hit_summary(1), dry_run=False)
            assert no_hit["telegram_hits_sent"] == 0
            assert len(tg_calls) == 0

            hit = await notifier.notify_cycle(_hit_summary(2), dry_run=False)
            assert hit["telegram_hits_sent"] == 2
            assert len(tg_calls) == 2

            ok, msg = await notifier.send_test_message()
            assert ok is True
            assert "Telegram" in msg

    asyncio.run(_run())
    assert tg_calls[0][1]["chat_id"] == "111111"
    assert tg_calls[1][1]["chat_id"] == "222222"
    assert "HIER DIREKT ZUM SHOP" in tg_calls[0][1]["text"]
    assert "https://www.mediamarkt.de/ps5" in tg_calls[0][1]["text"]
