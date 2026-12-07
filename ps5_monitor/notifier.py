"""Discord-Webhook-Benachrichtigungen mit strikter Kanal-Trennung und Fehlerdetails."""

from __future__ import annotations

import html as html_lib
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from ps5_monitor.config import (
    MonitorConfig,
    format_cents_eur,
    redact_telegram_token,
    redact_webhook_url,
)
from ps5_monitor.models import CheckResult, CycleSummary, StockStatus
from ps5_monitor.storage import MonitorStateStorage

logger = logging.getLogger(__name__)

_COLOR_HIT = 0x22C55E
_COLOR_NO_HIT = 0x64748B
_COLOR_WARN = 0xF59E0B
_COLOR_TEST = 0x3B82F6
_SILENT_MESSAGE_FLAGS = 4096  # Discord SUPPRESS_NOTIFICATIONS (kein Push-Ton)
_MAX_FIELD_CHARS = 1000

_MODEL_LABELS = {
    "slim_digital": "PS5 Slim Digital Edition",
    "slim_disc": "PS5 Slim (mit Laufwerk)",
    "pro": "PS5 Pro",
    "bundle": "PS5 Bundle",
    "refurbished": "PS5 Certified Refurbished",
}

_SHORT_MODEL_LABELS = {
    "slim_digital": "Digital",
    "slim_disc": "Disc",
    "pro": "Pro",
    "bundle": "Bundle",
    "refurbished": "Refurb",
}


_SHOP_CHANNEL_HINTS = {
    "MediaMarkt": "#shop-mediamarkt",
    "Saturn": "#shop-saturn",
    "Alternate": "#shop-alternate",
    "Coolblue": "#shop-coolblue",
    "PlayStation Direct": "#shop-ps-direct",
    "Voelkner": "#shop-voelkner",
    "Euronics": "#shop-euronics",
    "Coolshop": "#shop-coolshop",
    "SpieleGrotte": "#shop-spielegrotte",
}


def _model_label(model: str) -> str:
    return _MODEL_LABELS.get(model, model)


def _format_german_timestamp(iso_ts: str) -> str:
    """Formatiert ISO-Zeitstempel ruhig als deutsches Datum + Uhrzeit."""
    dt = _parse_iso(iso_ts)
    if dt is None:
        return iso_ts
    return dt.strftime("%d.%m.%Y um %H:%M:%S")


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


def _truncate_lines(lines: list[str], limit: int = _MAX_FIELD_CHARS) -> str:
    """Kuerzt eine Zeilenliste sauber unter Discords 1024-Zeichen-Feldgrenze."""
    if not lines:
        return ""
    kept: list[str] = []
    used = 0
    for idx, line in enumerate(lines):
        extra = len(line) + (1 if kept else 0)
        remaining_count = len(lines) - idx
        reserve = 30 if remaining_count > 1 else 0
        if used + extra + reserve > limit:
            if not kept:
                return line[: limit - 3] + "..."
            kept.append(f"... und {remaining_count} weitere")
            break
        kept.append(line)
        used += extra
    return "\n".join(kept)


class DiscordNotifier:
    """Sendet laute Hit-Alarme und stille, detaillierte Status-Uebersichten an Discord."""

    def __init__(
        self,
        config: MonitorConfig,
        storage: MonitorStateStorage,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self.storage = storage
        self._external_client = client

    def _build_hit_payload(self, res: CheckResult) -> dict[str, Any]:
        price_str = format_cents_eur(res.price_cents)
        limit_str = (
            format_cents_eur(res.max_price_cents)
            if res.max_price_cents is not None
            else "kein Limit"
        )
        shop_channel = _SHOP_CHANNEL_HINTS.get(res.target.shop, "#schnellkauf-tipps")
        checked_pretty = _format_german_timestamp(res.checked_at)
        embed = {
            "title": f"JETZT KAUFEN: {res.target.name} ({price_str})",
            "description": (
                "**Sofort hier klicken zum Bestellen:**\n"
                f"### >>> [HIER DIREKT ZUM SHOP ({res.target.shop})]({res.target.url}) <<<\n\n"
                f"Tipp: Direkt einloggen, mit PayPal oder Kreditkarte zahlen und kurz pruefen, "
                f"dass **{res.target.shop}** selbst der Verkaeufer ist."
            ),
            "url": res.target.url,
            "color": _COLOR_HIT,
            "fields": [
                {"name": "Shop", "value": f"**{res.target.shop}**", "inline": True},
                {"name": "Preis", "value": f"**{price_str}**", "inline": True},
                {"name": "Dein Limit", "value": limit_str, "inline": True},
                {
                    "name": "Modell",
                    "value": _model_label(res.target.model),
                    "inline": True,
                },
                {
                    "name": "Verfuegbarkeit",
                    "value": res.raw_availability or "Verfuegbar",
                    "inline": True,
                },
                {
                    "name": "Kauf-Anleitung",
                    "value": f"Siehe {shop_channel}",
                    "inline": True,
                },
            ],
            "footer": {"text": f"PS5 Monitor Alarm | Gefunden am {checked_pretty}"},
        }
        mention_prefix = (
            f"{self.config.discord_hit_mention} "
            if self.config.discord_hit_mention
            else ""
        )
        payload: dict[str, Any] = {
            "username": "PS5 Monitor Alarm",
            "content": (
                f"{mention_prefix}**PS5 HIT bei {res.target.shop} ({price_str})!** "
                f"Direkt kaufen: {res.target.url}"
            ),
            "embeds": [embed],
        }
        return payload

    def _build_limits_summary(self) -> str:
        if self.config.max_price_override_cents is not None:
            if self.config.max_price_override_cents <= 0:
                return "Preislimit deaktiviert (alle Preise werden gemeldet)"
            return f"Einheitliches Limit: <= {format_cents_eur(self.config.max_price_override_cents)}"

        parts: list[str] = []
        for model in self.config.enabled_models:
            label = _SHORT_MODEL_LABELS.get(model, model)
            limit = self.config.max_price_for_model(model)
            limit_txt = format_cents_eur(limit) if limit is not None else "kein Limit"
            parts.append(f"{label}: <= {limit_txt}")
        return _truncate_lines([" | ".join(parts)])

    def _build_shop_overview_lines(self, summary: CycleSummary) -> list[str]:
        by_shop: dict[str, list[CheckResult]] = {}
        for res in summary.results:
            by_shop.setdefault(res.target.shop, []).append(res)

        lines: list[str] = []
        for shop_name, items in by_shop.items():
            hits = sum(1 for i in items if i.status == StockStatus.HIT)
            oos = sum(1 for i in items if i.status == StockStatus.OUT_OF_STOCK)
            over = sum(1 for i in items if i.status == StockStatus.OVER_BUDGET)
            errs = sum(
                1
                for i in items
                if i.status
                in {
                    StockStatus.BLOCKED,
                    StockStatus.RATE_LIMITED,
                    StockStatus.ERROR,
                    StockStatus.UNKNOWN,
                }
            )
            badge = "[HIT]" if hits else ("[FEHLER]" if errs else "[OK]")
            parts: list[str] = []
            if hits:
                parts.append(f"**{hits} HIT**")
            if oos:
                parts.append(f"{oos} ausverkauft")
            if over:
                parts.append(f"{over} ueber Budget")
            if errs:
                parts.append(f"{errs} Fehler/Block")
            lines.append(
                f"{badge} **{shop_name}** ({len(items)}): {', '.join(parts) if parts else 'k. A.'}"
            )
        return lines

    def _build_error_lines(self, summary: CycleSummary) -> list[str]:
        lines: list[str] = []
        for res in summary.blocked_or_errors:
            http_part = f"HTTP {res.http_status}" if res.http_status is not None else "Netzwerk"
            lines.append(
                f"- **{res.target.shop}** ({res.target.name}) [{res.status.value} / {http_part}]: {res.detail}"
            )
        return lines

    def _build_status_payload(
        self, summary: CycleSummary, *, include_silent_flag: bool
    ) -> dict[str, Any]:
        checked_pretty = _format_german_timestamp(summary.checked_at)
        interval_min = max(1, round(self.config.check_interval_seconds / 60))

        total = len(summary.results)
        hits_count = len(summary.hits)
        oos_count = len(summary.out_of_stock)
        over_count = len(summary.over_budget)
        error_items = summary.blocked_or_errors
        err_count = len(error_items)

        source_prefix = (
            f"PS5 Monitor ({self.config.monitor_source_label})"
            if self.config.monitor_source_label
            else "PS5 Monitor"
        )
        if hits_count > 0:
            title = f"{source_prefix}: {hits_count} HIT(S) GEFUNDEN (sofort in #ps5-alarm schauen!)"
            color = _COLOR_HIT
        elif err_count > 0:
            title = f"{source_prefix}: Noch kein Hit gefunden (mit Website-Hinweisen)"
            color = _COLOR_WARN
        else:
            title = f"{source_prefix}: Noch kein Hit gefunden"
            color = _COLOR_NO_HIT

        desc_lines = [
            f"**Letzter Check:** {checked_pretty} (Durchlauf **#{summary.cycle_number}**)",
            (
                f"**Ergebnis:** **{hits_count} Treffer im Budget gefunden!** Alle Kauflinks stehen sofort in `#ps5-alarm`."
                if hits_count > 0
                else "**Ergebnis:** Noch kein Hit gefunden. Der Monitor laeuft stabil weiter."
            ),
            (
                f"**Zahlen:** Geprueft **{total}** | Hits **{hits_count}** | Ausverkauft **{oos_count}** | "
                f"Ueber Budget **{over_count}** | Fehler/Blockiert **{err_count}**"
            ),
        ]

        fields: list[dict[str, Any]] = [
            {
                "name": "Aktive Preislimits",
                "value": self._build_limits_summary(),
                "inline": False,
            },
            {
                "name": f"Shop-Uebersicht ({len({r.target.shop for r in summary.results})} Shops)",
                "value": _truncate_lines(self._build_shop_overview_lines(summary)) or "Keine Shops",
                "inline": False,
            },
        ]

        if summary.hits:
            hit_lines = [
                f"- **{r.target.shop}** ({r.target.name}): **{format_cents_eur(r.price_cents)}** -> [Direkt kaufen]({r.target.url})"
                for r in summary.hits
            ]
            fields.insert(
                0,
                {
                    "name": "Aktuelle Treffer (Direktlinks)",
                    "value": _truncate_lines(hit_lines),
                    "inline": False,
                },
            )

        if summary.over_budget:
            over_lines = [
                f"- **{r.target.shop}** ({r.target.name}): **{format_cents_eur(r.price_cents)}** "
                f"(Limit: {format_cents_eur(r.max_price_cents)})"
                for r in summary.over_budget
            ]
            fields.append(
                {
                    "name": "Ueber Budget (verfuegbar, aber ueber Limit)",
                    "value": _truncate_lines(over_lines),
                    "inline": False,
                }
            )

        error_lines = self._build_error_lines(summary)
        fields.append(
            {
                "name": "Website-Fehler & Blockierungen",
                "value": (
                    _truncate_lines(error_lines)
                    if error_lines
                    else "Keine (alle Websites sauber erreichbar)"
                ),
                "inline": False,
            }
        )

        embed = {
            "title": title,
            "description": "\n".join(desc_lines),
            "color": color,
            "fields": fields,
            "footer": {
                "text": (
                    f"Automatischer Takt: alle {interval_min} Min. | "
                    f"Dieser Kanal ist stumm geschaltet"
                )
            },
        }
        payload: dict[str, Any] = {
            "username": "PS5 Monitor Status",
            "embeds": [embed],
        }
        if include_silent_flag:
            payload["flags"] = _SILENT_MESSAGE_FLAGS
        return payload

    async def _post_json(
        self,
        client: httpx.AsyncClient,
        url: str,
        payload: dict[str, Any],
        method: str = "POST",
    ) -> httpx.Response:
        if method == "PATCH":
            return await client.patch(url, json=payload)
        return await client.post(url, json=payload)

    def _build_telegram_hit_text(self, res: CheckResult) -> str:
        price_str = format_cents_eur(res.price_cents)
        limit_str = (
            format_cents_eur(res.max_price_cents)
            if res.max_price_cents is not None
            else "kein Limit"
        )
        checked_pretty = _format_german_timestamp(res.checked_at)
        shop_esc = html_lib.escape(res.target.shop)
        name_esc = html_lib.escape(res.target.name)
        model_esc = html_lib.escape(_model_label(res.target.model))
        avail_esc = html_lib.escape(res.raw_availability or "Verfuegbar")
        url_esc = html_lib.escape(res.target.url, quote=True)
        return (
            f"<b>PS5 HIT GEFUNDEN: {shop_esc} ({price_str})</b>\n\n"
            f"<b>Modell:</b> {name_esc} ({model_esc})\n"
            f"<b>Preis:</b> {price_str} (Limit: {limit_str})\n"
            f"<b>Status:</b> {avail_esc}\n\n"
            f'<b>&gt;&gt;&gt; <a href="{url_esc}">HIER DIREKT ZUM SHOP ({shop_esc})</a> &lt;&lt;&lt;</b>\n'
            f"{url_esc}\n\n"
            f"Tipp: Direkt einloggen, mit PayPal oder Kreditkarte zahlen und kurz pruefen, "
            f"dass {shop_esc} selbst der Verkaeufer ist.\n"
            f"<i>Gefunden am {checked_pretty}</i>"
        )

    async def _send_telegram_message(
        self,
        client: httpx.AsyncClient,
        chat_id: str,
        html_text: str,
    ) -> tuple[bool, str]:
        token = self.config.telegram_bot_token
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": html_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }
        try:
            resp = await client.post(url, json=payload)
            if 200 <= resp.status_code < 300:
                return True, f"OK (Chat {chat_id})"
            return (
                False,
                f"Telegram HTTP {resp.status_code} (Bot {redact_telegram_token(token)}, Chat {chat_id})",
            )
        except httpx.HTTPError as exc:
            return (
                False,
                f"Telegram Netzwerkfehler {type(exc).__name__} (Bot {redact_telegram_token(token)}, Chat {chat_id})",
            )

    async def send_test_message(self) -> tuple[bool, str]:
        """Sendet getrennte Testnachrichten an Discord (Status/Alarm) und optional Telegram."""
        status_hook = self.config.effective_status_webhook
        hit_hook = self.config.effective_hit_webhook
        has_tg = self.config.has_telegram
        if not status_hook and not hit_hook and not has_tg:
            return (
                False,
                "Keine gueltige Discord-Webhook-URL und kein Telegram-Bot konfiguriert.",
            )

        async def _send_one(
            client: httpx.AsyncClient,
            url: str,
            title: str,
            description: str,
            color: int,
            *,
            silent: bool,
            content: str = "",
        ) -> tuple[bool, str]:
            payload: dict[str, Any] = {
                "username": "PS5 Monitor Test",
                "embeds": [
                    {
                        "title": title,
                        "description": description,
                        "color": color,
                    }
                ],
            }
            if silent:
                payload["flags"] = _SILENT_MESSAGE_FLAGS
            if content:
                payload["content"] = content
            try:
                resp = await client.post(f"{url}?wait=true", json=payload)
                if 200 <= resp.status_code < 300:
                    return True, f"OK ({redact_webhook_url(url)})"
                return (
                    False,
                    f"HTTP {resp.status_code} ({redact_webhook_url(url)})",
                )
            except httpx.HTTPError as exc:
                return (
                    False,
                    f"{type(exc).__name__} ({redact_webhook_url(url)})",
                )

        async def _run(client: httpx.AsyncClient) -> tuple[bool, str]:
            results: list[str] = []
            all_ok = True
            if status_hook and hit_hook and status_hook == hit_hook:
                ok, info = await _send_one(
                    client,
                    status_hook,
                    "PS5 Monitor Test erfolgreich (kombinierter Kanal)",
                    "Status-Updates erscheinen stumm; echte PS5-Hits melden sich laut mit Ping.",
                    _COLOR_TEST,
                    silent=False,
                )
                all_ok = all_ok and ok
                results.append(f"Discord: {info}")
            else:
                if status_hook:
                    ok, info = await _send_one(
                        client,
                        status_hook,
                        "PS5 Monitor Test (Status-Kanal, stumm)",
                        "Dieser Kanal erhaelt alle Durchlaeufe und Website-Fehler ohne Push-Ton.",
                        _COLOR_NO_HIT,
                        silent=True,
                    )
                    all_ok = all_ok and ok
                    results.append(f"Status-Kanal: {info}")

                if hit_hook:
                    ok, info = await _send_one(
                        client,
                        hit_hook,
                        "PS5 Monitor Test (Alarm-Kanal, laut)",
                        "Dieser Kanal klingelt sofort laut, sobald eine PS5 im Preislimit verfuegbar ist.",
                        _COLOR_HIT,
                        silent=False,
                        content=self.config.discord_hit_mention,
                    )
                    all_ok = all_ok and ok
                    results.append(f"Alarm-Kanal: {info}")

            if has_tg:
                tg_text = (
                    "<b>PS5 Monitor Test erfolgreich</b>\n"
                    "Dein Telegram-Alarm ist verbunden! Du bekommst hier nur dann eine Nachricht, "
                    "wenn wirklich eine PS5 in deinem Preislimit bestellbar ist."
                )
                for chat_id in self.config.telegram_chat_ids:
                    ok, info = await self._send_telegram_message(
                        client, chat_id, tg_text
                    )
                    all_ok = all_ok and ok
                    results.append(f"Telegram: {info}")

            return all_ok, " | ".join(results)

        if self._external_client is not None:
            return await _run(self._external_client)

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self.config.request_timeout_seconds)
        ) as client:
            return await _run(client)

    async def notify_cycle(
        self, summary: CycleSummary, dry_run: bool = False
    ) -> dict[str, Any]:
        """Versendet laute Hit-Alarme (Discord + Telegram) und aktualisiert den Status-Kanal."""
        if dry_run:
            return {
                "hits_sent": 0,
                "telegram_hits_sent": 0,
                "no_hit_action": "skipped_dry_run",
                "status_action": "skipped_dry_run",
                "errors": [],
            }

        hit_hook = self.config.effective_hit_webhook
        status_hook = self.config.effective_status_webhook
        has_tg = self.config.has_telegram
        if not hit_hook and not status_hook and not has_tg:
            return {
                "hits_sent": 0,
                "telegram_hits_sent": 0,
                "no_hit_action": "skipped_no_webhook",
                "status_action": "skipped_no_webhook",
                "errors": [],
            }

        if self._external_client is not None:
            return await self._notify_with_client(
                self._external_client, hit_hook, status_hook, summary
            )

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self.config.request_timeout_seconds)
        ) as client:
            return await self._notify_with_client(
                client, hit_hook, status_hook, summary
            )

    async def _send_hit_alerts(
        self,
        client: httpx.AsyncClient,
        hit_hook: str,
        summary: CycleSummary,
        now: datetime,
        errors: list[str],
    ) -> tuple[int, int]:
        has_tg = self.config.has_telegram
        if not summary.hits or (not hit_hook and not has_tg):
            return 0, 0

        discord_hits_sent = 0
        telegram_hits_sent = 0
        for hit in summary.hits:
            if not self.storage.should_alert_hit(
                hit.target.id,
                hit.price_cents,
                self.config.hit_cooldown_minutes,
                now=now,
            ):
                continue

            delivered_any = False

            if hit_hook:
                payload = self._build_hit_payload(hit)
                try:
                    resp = await self._post_json(
                        client, f"{hit_hook}?wait=true", payload
                    )
                    if 200 <= resp.status_code < 300:
                        discord_hits_sent += 1
                        delivered_any = True
                    else:
                        errors.append(
                            f"Hit-Alarm fehlgeschlagen HTTP {resp.status_code} ({redact_webhook_url(hit_hook)})"
                        )
                except httpx.HTTPError as exc:
                    errors.append(
                        f"Hit-Alarm Netzwerkfehler {type(exc).__name__} ({redact_webhook_url(hit_hook)})"
                    )

            if has_tg:
                tg_text = self._build_telegram_hit_text(hit)
                for chat_id in self.config.telegram_chat_ids:
                    ok, info = await self._send_telegram_message(
                        client, chat_id, tg_text
                    )
                    if ok:
                        telegram_hits_sent += 1
                        delivered_any = True
                    else:
                        errors.append(info)

            if delivered_any:
                self.storage.mark_hit_alerted(hit, now=now)

        return discord_hits_sent, telegram_hits_sent

    async def _send_status_update(
        self,
        client: httpx.AsyncClient,
        status_hook: str,
        summary: CycleSummary,
        now: datetime,
        errors: list[str],
    ) -> str:
        if not status_hook:
            return "skipped_no_status_webhook"

        mode = self.config.no_hit_discord_mode
        if mode == "console_only":
            return "console_only"

        if mode == "edit":
            msg_id = self.storage.status_message_id
            if msg_id:
                patch_payload = self._build_status_payload(
                    summary, include_silent_flag=False
                )
                try:
                    resp = await self._post_json(
                        client,
                        f"{status_hook}/messages/{msg_id}",
                        patch_payload,
                        method="PATCH",
                    )
                    if 200 <= resp.status_code < 300:
                        return "edited"
                    if resp.status_code == 404:
                        self.storage.status_message_id = None
                        msg_id = None
                    else:
                        errors.append(
                            f"Status-Update fehlgeschlagen HTTP {resp.status_code} ({redact_webhook_url(status_hook)})"
                        )
                        return "error"
                except httpx.HTTPError as exc:
                    errors.append(
                        f"Status-Update Netzwerkfehler {type(exc).__name__} ({redact_webhook_url(status_hook)})"
                    )
                    return "error"

            if not msg_id:
                post_payload = self._build_status_payload(
                    summary, include_silent_flag=True
                )
                try:
                    resp = await self._post_json(
                        client, f"{status_hook}?wait=true", post_payload
                    )
                    if 200 <= resp.status_code < 300:
                        data = resp.json()
                        if isinstance(data, dict) and data.get("id"):
                            self.storage.status_message_id = str(data["id"])
                        return "created"
                    errors.append(
                        f"Status-Erstellung fehlgeschlagen HTTP {resp.status_code} ({redact_webhook_url(status_hook)})"
                    )
                    return "error"
                except (httpx.HTTPError, ValueError) as exc:
                    errors.append(
                        f"Status-Erstellung Fehler {type(exc).__name__} ({redact_webhook_url(status_hook)})"
                    )
                    return "error"

        post_payload = self._build_status_payload(summary, include_silent_flag=True)

        if mode == "always":
            try:
                resp = await self._post_json(client, status_hook, post_payload)
                if 200 <= resp.status_code < 300:
                    return "posted"
                errors.append(
                    f"Status-Post fehlgeschlagen HTTP {resp.status_code} ({redact_webhook_url(status_hook)})"
                )
                return "error"
            except httpx.HTTPError as exc:
                errors.append(
                    f"Status-Post Netzwerkfehler {type(exc).__name__} ({redact_webhook_url(status_hook)})"
                )
                return "error"

        if mode == "heartbeat":
            last_hb = _parse_iso(self.storage.last_heartbeat_at)
            should_send = (
                last_hb is None
                or (now - last_hb).total_seconds() >= self.config.heartbeat_minutes * 60
            )
            if not should_send:
                return "heartbeat_skipped"
            try:
                resp = await self._post_json(client, status_hook, post_payload)
                if 200 <= resp.status_code < 300:
                    self.storage.last_heartbeat_at = now.isoformat()
                    return "heartbeat_sent"
                errors.append(
                    f"Heartbeat fehlgeschlagen HTTP {resp.status_code} ({redact_webhook_url(status_hook)})"
                )
                return "error"
            except httpx.HTTPError as exc:
                errors.append(
                    f"Heartbeat Netzwerkfehler {type(exc).__name__} ({redact_webhook_url(status_hook)})"
                )
                return "error"

        return "unknown_mode"

    async def _notify_with_client(
        self,
        client: httpx.AsyncClient,
        hit_hook: str,
        status_hook: str,
        summary: CycleSummary,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        errors: list[str] = []

        hits_sent, telegram_hits_sent = await self._send_hit_alerts(
            client, hit_hook, summary, now, errors
        )
        status_action = await self._send_status_update(
            client, status_hook, summary, now, errors
        )

        return {
            "hits_sent": hits_sent,
            "telegram_hits_sent": telegram_hits_sent,
            "no_hit_action": status_action,
            "status_action": status_action,
            "errors": errors,
        }
