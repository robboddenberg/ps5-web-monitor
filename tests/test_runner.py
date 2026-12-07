"""End-to-End-Tests fuer Fetcher, Runner und Domain-Rate-Limit-Cooldown."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx

from ps5_monitor.config import MonitorConfig, load_config
from ps5_monitor.fetcher import ShopFetcher
from ps5_monitor.models import ShopTarget, StockStatus
from ps5_monitor.notifier import DiscordNotifier
from ps5_monitor.runner import format_cycle_report, run_single_cycle
from ps5_monitor.storage import MonitorStateStorage


def test_e2e_single_cycle_hit_over_budget_and_429_cooldown(tmp_path: Path):
    shops = [
        ShopTarget(
            id="shop_hit",
            shop="ShopA",
            domain="shopa.de",
            name="PS5 Slim",
            model="slim_disc",
            url="https://shopa.de/ps5",
        ),
        ShopTarget(
            id="shop_over",
            shop="ShopB",
            domain="shopb.de",
            name="PS5 Pro",
            model="pro",
            url="https://shopb.de/ps5-pro",
        ),
        ShopTarget(
            id="shop_429_a",
            shop="ShopC",
            domain="shopc.de",
            name="PS5 C1",
            model="slim_digital",
            url="https://shopc.de/1",
        ),
        ShopTarget(
            id="shop_429_b",
            shop="ShopC",
            domain="shopc.de",
            name="PS5 C2",
            model="slim_disc",
            url="https://shopc.de/2",
        ),
    ]

    shopc_requests = 0

    def shop_handler(request: httpx.Request) -> httpx.Response:
        nonlocal shopc_requests
        host = request.url.host
        if host == "shopa.de":
            return httpx.Response(
                200,
                text='<script type="application/ld+json">{"@type":"Product","name":"PS5 Slim","offers":{"@type":"Offer","price":"539.99","availability":"https://schema.org/InStock"}}</script>',
            )
        if host == "shopb.de":
            return httpx.Response(
                200,
                text='<script type="application/ld+json">{"@type":"Product","name":"PS5 Pro","offers":{"@type":"Offer","price":"1499.00","availability":"https://schema.org/InStock"}}</script>',
            )
        if host == "shopc.de":
            shopc_requests += 1
            return httpx.Response(429, text="Too Many Requests")
        return httpx.Response(404)

    discord_calls: list[dict] = []

    def discord_handler(request: httpx.Request) -> httpx.Response:
        discord_calls.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"id": "m1"})

    async def _run():
        cfg = MonitorConfig(
            discord_status_webhook_url="https://discord.com/api/webhooks/1/status_tok",
            discord_hit_webhook_url="https://discord.com/api/webhooks/2/hit_tok",
            domain_min_delay_seconds=0.0,
            max_prices_cents={
                "slim_digital": 65000,
                "slim_disc": 75000,
                "pro": 105000,
                "bundle": 85000,
                "refurbished": 90000,
            },
            state_path=tmp_path / "state.json",
        )
        storage = MonitorStateStorage(cfg.state_path)
        async with httpx.AsyncClient(transport=httpx.MockTransport(shop_handler)) as s_client, httpx.AsyncClient(
            transport=httpx.MockTransport(discord_handler)
        ) as d_client:
            fetcher = ShopFetcher(cfg, client=s_client)
            notifier = DiscordNotifier(cfg, storage, client=d_client)
            summary, info = await run_single_cycle(
                cfg, shops, fetcher, storage, notifier, dry_run=False
            )
            return summary, info

    summary, info = asyncio.run(_run())
    assert len(summary.hits) == 1
    assert summary.hits[0].target.id == "shop_hit"
    assert len(summary.over_budget) == 1
    assert summary.over_budget[0].target.id == "shop_over"
    # Bei 429 auf shopc.de darf die zweite Anfrage nicht mehr ans Netz gehen
    assert shopc_requests == 1
    assert all(
        r.status == StockStatus.RATE_LIMITED
        for r in summary.results
        if r.target.domain == "shopc.de"
    )
    assert info["hits_sent"] == 1
    assert info["status_action"] == "created"
    assert len(discord_calls) == 2
    report = format_cycle_report(summary, info)
    assert "HIT GEFUNDEN" in report


def test_model_filtering_and_refurbished_limit_via_load_config(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "ENABLED_MODELS=pro,refurbished\nMAX_PRICE_PRO_EUR=1050\nMAX_PRICE_REFURBISHED_EUR=900\n",
        encoding="utf-8",
    )
    shops_file = tmp_path / "shops.json"
    shops_file.write_text(
        json.dumps(
            [
                {
                    "id": "a",
                    "shop": "A",
                    "domain": "a.de",
                    "name": "Slim",
                    "model": "slim_disc",
                    "url": "https://a.de/1",
                },
                {
                    "id": "b",
                    "shop": "B",
                    "domain": "b.de",
                    "name": "Pro",
                    "model": "pro",
                    "url": "https://b.de/2",
                },
                {
                    "id": "c",
                    "shop": "C",
                    "domain": "c.de",
                    "name": "Refurb",
                    "model": "refurbished",
                    "url": "https://c.de/3",
                },
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv("ENABLED_MODELS", raising=False)
    monkeypatch.delenv("ENABLED_SHOPS", raising=False)
    monkeypatch.delenv("MAX_PRICE_PRO_EUR", raising=False)
    monkeypatch.delenv("MAX_PRICE_REFURBISHED_EUR", raising=False)
    cfg, targets = load_config(env_path=env_file, shops_path=shops_file)
    assert [t.id for t in targets] == ["b", "c"]
    assert cfg.max_price_for_model("pro") == 105000
    assert cfg.max_price_for_model("refurbished") == 90000


def test_enabled_shops_filter_and_source_label(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "ENABLED_SHOPS=MediaMarkt,Saturn,Euronics\nMONITOR_SOURCE_LABEL=PC Heim-WLAN\n",
        encoding="utf-8",
    )
    shops_file = tmp_path / "shops.json"
    shops_file.write_text(
        json.dumps(
            [
                {
                    "id": "mm",
                    "shop": "MediaMarkt",
                    "domain": "mediamarkt.de",
                    "name": "Slim",
                    "model": "slim_disc",
                    "url": "https://mediamarkt.de/1",
                },
                {
                    "id": "alt",
                    "shop": "Alternate",
                    "domain": "alternate.de",
                    "name": "Pro",
                    "model": "pro",
                    "url": "https://alternate.de/2",
                },
                {
                    "id": "eur",
                    "shop": "Euronics",
                    "domain": "euronics.de",
                    "name": "Slim",
                    "model": "slim_disc",
                    "url": "https://euronics.de/3",
                },
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv("ENABLED_SHOPS", raising=False)
    monkeypatch.delenv("MONITOR_SOURCE_LABEL", raising=False)
    cfg, targets = load_config(env_path=env_file, shops_path=shops_file)
    assert [t.id for t in targets] == ["mm", "eur"]
    assert cfg.monitor_source_label == "PC Heim-WLAN"
