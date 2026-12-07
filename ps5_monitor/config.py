"""Konfigurations-, Waehrungs- und Datenschutz-Helfer fuer den PS5-Monitor."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

from ps5_monitor.models import ShopTarget

VALID_NO_HIT_MODES = ("edit", "always", "heartbeat", "console_only")
DEFAULT_ENABLED_MODELS = ("slim_digital", "slim_disc", "pro", "bundle", "refurbished")
DEFAULT_MAX_PRICES_EUR = {
    "slim_digital": "650",
    "slim_disc": "750",
    "bundle": "850",
    "pro": "1050",
    "refurbished": "900",
}

_WEBHOOK_PATTERN = re.compile(
    r"(https?://(?:canary\.|ptb\.)?discord(?:app)?\.com/api(?:/v\d+)?/webhooks/)([^/\s]+)/([^?\s/]+)",
    re.IGNORECASE,
)


def parse_eur_to_cents(value: str | int | float | Decimal) -> int:
    """Wandelt einen Euro-Betrag ueber Decimal (ROUND_HALF_UP) in ganze Cent um."""
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        dec = Decimal(str(value))
    elif isinstance(value, str):
        cleaned = value.strip()
        cleaned = re.sub(r"(?i)(eur|€|\s)", "", cleaned)
        cleaned = re.sub(r"[^0-9,.\-]", "", cleaned)
        if not cleaned or cleaned in {"-", ".", ","}:
            raise ValueError(f"Ungueltiger Euro-Betrag: {value!r}")

        if "," in cleaned and "." in cleaned:
            if cleaned.rfind(",") > cleaned.rfind("."):
                cleaned = cleaned.replace(".", "").replace(",", ".")
            else:
                cleaned = cleaned.replace(",", "")
        elif "," in cleaned:
            cleaned = cleaned.replace(",", ".")
        elif cleaned.count(".") > 1:
            parts = cleaned.split(".")
            cleaned = "".join(parts[:-1]) + "." + parts[-1]

        try:
            dec = Decimal(cleaned)
        except InvalidOperation as exc:
            raise ValueError(f"Ungueltiger Euro-Betrag: {value!r}") from exc
    else:
        raise ValueError(f"Nicht unterstuetzter Betragstyp: {type(value).__name__}")

    cents = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(cents)


def format_cents_eur(cents: int | None) -> str:
    """Formatiert ganze Cent als deutschen Euro-Text (z. B. 549,99 EUR)."""
    if cents is None:
        return "k. A."
    sign = "-" if cents < 0 else ""
    abs_cents = abs(cents)
    euros, rem = divmod(abs_cents, 100)
    euro_str = f"{euros:,}".replace(",", ".")
    return f"{sign}{euro_str},{rem:02d} EUR"


def redact_webhook_url(url: str) -> str:
    """Schwaerzt Webhook-ID und Token fuer Logs und Fehlermeldungen."""
    if not url:
        return ""
    if _WEBHOOK_PATTERN.search(url):
        return _WEBHOOK_PATTERN.sub(r"\1***/***", url)
    if "webhooks/" in url.lower():
        prefix = url.split("webhooks/", 1)[0]
        return f"{prefix}webhooks/***/***"
    return "***"


def redact_telegram_token(token: str) -> str:
    """Schwaerzt ein Telegram-Bot-Token fuer Logs und Fehlermeldungen."""
    if not token:
        return ""
    if ":" in token:
        bot_id = token.split(":", 1)[0]
        return f"{bot_id}:***"
    return "***"


def _is_usable_webhook(url: str) -> bool:
    return bool(url) and "DEINE_ID" not in url and "DEIN_TOKEN" not in url


def _is_usable_telegram_token(token: str) -> bool:
    return bool(token) and "DEIN_BOT_TOKEN" not in token and ":" in token


@dataclass(frozen=True)
class MonitorConfig:
    """Laufzeitkonfiguration fuer den PS5-Monitor."""

    discord_webhook_url: str = ""
    discord_hit_webhook_url: str = ""
    discord_status_webhook_url: str = ""
    telegram_bot_token: str = ""
    telegram_chat_ids: tuple[str, ...] = ()
    check_interval_seconds: int = 300
    domain_min_delay_seconds: float = 5.0
    request_timeout_seconds: float = 15.0
    no_hit_discord_mode: str = "edit"
    heartbeat_minutes: int = 30
    hit_cooldown_minutes: int = 15
    discord_hit_mention: str = "@everyone"
    enabled_models: tuple[str, ...] = DEFAULT_ENABLED_MODELS
    enabled_shops: tuple[str, ...] = ()
    monitor_source_label: str = ""
    max_prices_cents: dict[str, int] = field(default_factory=dict)
    max_price_override_cents: int | None = None
    state_path: Path = Path("data/monitor_state.json")
    shops_path: Path = Path("shops.json")

    @property
    def effective_hit_webhook(self) -> str:
        """Webhook fuer laute Hit-Alarme (faellt auf DISCORD_WEBHOOK_URL zurueck)."""
        if _is_usable_webhook(self.discord_hit_webhook_url):
            return self.discord_hit_webhook_url
        if _is_usable_webhook(self.discord_webhook_url):
            return self.discord_webhook_url
        return ""

    @property
    def effective_status_webhook(self) -> str:
        """Webhook fuer stille Status-Updates (faellt auf DISCORD_WEBHOOK_URL zurueck)."""
        if _is_usable_webhook(self.discord_status_webhook_url):
            return self.discord_status_webhook_url
        if _is_usable_webhook(self.discord_webhook_url):
            return self.discord_webhook_url
        return ""

    @property
    def has_telegram(self) -> bool:
        """Prueft ob Telegram-Bot-Token und mindestens eine Chat-ID gueltig gesetzt sind."""
        return _is_usable_telegram_token(self.telegram_bot_token) and bool(
            self.telegram_chat_ids
        )

    def max_price_for_model(self, model: str) -> int | None:
        """Liefert das aktive Cent-Preislimit fuer ein Modell oder None wenn deaktiviert."""
        if self.max_price_override_cents is not None:
            if self.max_price_override_cents <= 0:
                return None
            return self.max_price_override_cents
        limit = self.max_prices_cents.get(model)
        if limit is None or limit <= 0:
            return None
        return limit


def _parse_int(raw: str | None, default: int, minimum: int = 0) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        val = int(raw.strip())
    except ValueError:
        return default
    return max(val, minimum)


def _parse_float(raw: str | None, default: float, minimum: float = 0.0) -> float:
    if raw is None or not raw.strip():
        return default
    try:
        val = float(raw.strip().replace(",", "."))
    except ValueError:
        return default
    return max(val, minimum)


def load_shops(shops_path: Path) -> list[ShopTarget]:
    """Laedt Shop-Targets aus einer JSON-Datei."""
    raw_data = json.loads(shops_path.read_text(encoding="utf-8"))
    if not isinstance(raw_data, list):
        raise ValueError(f"shops.json muss eine Liste enthalten: {shops_path}")

    targets: list[ShopTarget] = []
    for item in raw_data:
        if not isinstance(item, dict):
            continue
        targets.append(
            ShopTarget(
                id=str(item["id"]),
                shop=str(item["shop"]),
                domain=str(item["domain"]).lower(),
                name=str(item["name"]),
                model=str(item["model"]),
                url=str(item["url"]),
                parser=str(item.get("parser", "jsonld")).lower(),
                product_id_hint=(
                    str(item["product_id_hint"])
                    if item.get("product_id_hint") is not None
                    else None
                ),
                in_stock_keywords=tuple(
                    str(k).lower() for k in item.get("in_stock_keywords", [])
                ),
                out_of_stock_keywords=tuple(
                    str(k).lower() for k in item.get("out_of_stock_keywords", [])
                ),
                enabled=bool(item.get("enabled", True)),
            )
        )
    return targets


def load_config(
    env_path: Path | None = None,
    shops_path: Path | None = None,
    state_path: Path | None = None,
) -> tuple[MonitorConfig, list[ShopTarget]]:
    """Laedt Konfiguration aus .env + Umgebungsvariablen sowie Shop-Liste."""
    resolved_env = env_path if env_path is not None else Path(".env")
    env_map: dict[str, Any] = {}
    if resolved_env.exists():
        env_map = {
            k: v for k, v in dotenv_values(resolved_env).items() if v is not None
        }

    def get_val(key: str, default: str = "") -> str:
        if key in os.environ and os.environ[key] != "":
            return os.environ[key]
        val = env_map.get(key)
        return str(val) if val is not None else default

    mode = get_val("NO_HIT_DISCORD_MODE", "edit").strip().lower()
    if mode not in VALID_NO_HIT_MODES:
        mode = "edit"

    models_raw = get_val("ENABLED_MODELS", ",".join(DEFAULT_ENABLED_MODELS))
    enabled_models = tuple(
        m.strip().lower() for m in models_raw.split(",") if m.strip()
    ) or DEFAULT_ENABLED_MODELS

    shops_raw = get_val("ENABLED_SHOPS", "").strip()
    enabled_shops = tuple(
        s.strip().lower() for s in shops_raw.split(",") if s.strip()
    )

    max_prices_cents: dict[str, int] = {}
    for model_key, default_eur in DEFAULT_MAX_PRICES_EUR.items():
        env_key = f"MAX_PRICE_{model_key.upper()}_EUR"
        raw_price = get_val(env_key, default_eur).strip()
        try:
            max_prices_cents[model_key] = parse_eur_to_cents(raw_price)
        except ValueError:
            max_prices_cents[model_key] = parse_eur_to_cents(default_eur)

    override_raw = get_val("MAX_PRICE_OVERRIDE_EUR", "").strip()
    max_price_override_cents: int | None = None
    if override_raw:
        try:
            max_price_override_cents = parse_eur_to_cents(override_raw)
        except ValueError:
            max_price_override_cents = None

    resolved_shops = shops_path if shops_path is not None else Path("shops.json")
    resolved_state = (
        state_path if state_path is not None else Path("data/monitor_state.json")
    )

    telegram_ids_raw = get_val("TELEGRAM_CHAT_ID", "").strip()
    telegram_chat_ids = tuple(
        cid.strip()
        for cid in telegram_ids_raw.split(",")
        if cid.strip() and "DEINE_CHAT_ID" not in cid
    )

    config = MonitorConfig(
        discord_webhook_url=get_val("DISCORD_WEBHOOK_URL", "").strip(),
        discord_hit_webhook_url=get_val("DISCORD_HIT_WEBHOOK_URL", "").strip(),
        discord_status_webhook_url=get_val("DISCORD_STATUS_WEBHOOK_URL", "").strip(),
        telegram_bot_token=get_val("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_ids=telegram_chat_ids,
        check_interval_seconds=_parse_int(
            get_val("CHECK_INTERVAL_SECONDS", "300"), default=300, minimum=10
        ),
        domain_min_delay_seconds=_parse_float(
            get_val("DOMAIN_MIN_DELAY_SECONDS", "5.0"), default=5.0, minimum=0.0
        ),
        request_timeout_seconds=_parse_float(
            get_val("REQUEST_TIMEOUT_SECONDS", "15.0"), default=15.0, minimum=1.0
        ),
        no_hit_discord_mode=mode,
        heartbeat_minutes=_parse_int(
            get_val("HEARTBEAT_MINUTES", "30"), default=30, minimum=1
        ),
        hit_cooldown_minutes=_parse_int(
            get_val("HIT_COOLDOWN_MINUTES", "15"), default=15, minimum=1
        ),
        discord_hit_mention=get_val("DISCORD_HIT_MENTION", "@everyone").strip(),
        enabled_models=enabled_models,
        enabled_shops=enabled_shops,
        monitor_source_label=get_val("MONITOR_SOURCE_LABEL", "").strip(),
        max_prices_cents=max_prices_cents,
        max_price_override_cents=max_price_override_cents,
        state_path=resolved_state,
        shops_path=resolved_shops,
    )

    targets = load_shops(resolved_shops) if resolved_shops.exists() else []
    active_targets = [
        t
        for t in targets
        if t.enabled
        and t.model.lower() in config.enabled_models
        and (not config.enabled_shops or t.shop.lower() in config.enabled_shops)
    ]
    return config, active_targets
