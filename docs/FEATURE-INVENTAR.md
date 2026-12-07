# Feature-Inventar (`web-monitor`)

## Kernfunktionen
- **Paralleler Shop-Monitor mit Domain-Pacing:** Prueft 24 Produktseiten aus 9 deutschen Haendlern (inklusive 3 Sony Certified Refurbished Konsolen) parallel ueber verschiedene Domains hinweg, waehrend Anfragen an dieselbe Domain mindestens `5.0s` (+ Jitter) auseinanderliegen.
- **Zweistufige Verfuegbarkeits- und Preispruefung:**
  1. Strukturierte JSON-LD-Auswertung (`Product` und `ProductGroup`, inklusive Cross-Block-`@id`-Aufloesung, Schutz gegen `addOn`-/`hasVariant`-Fehlalarme und `product_id_hint`-Auswahl).
  2. Konservativer HTML-Keyword-Fallback mit Entity-Dekodierung (`html.unescape`, Ausverkauft-Schluesselwoerter schlagen immer Verfuegbar-Schluesselwoerter).
- **Scalper-/Drittanbieter-Preisfilter:** Prueft erkannte Preise in Cent gegen konfigurierbare Modell-Limits (`slim_digital` 650 EUR, `slim_disc` 750 EUR, `bundle` 850 EUR, `pro` 1.050 EUR, `refurbished` 900 EUR) oder `MAX_PRICE_OVERRIDE_EUR`.
- **Getrennte Discord-Benachrichtigung:**
  - `DISCORD_HIT_WEBHOOK_URL` (`#ps5-alarm`): Sendet laute Hit-Embeds (`@everyone`, ohne Silent-Flag) mit Direktlink, Preis und Cooldown.
  - `DISCORD_STATUS_WEBHOOK_URL` (`#ps5-status`): Sendet stille Status-Embeds (`flags: 4096` bei `POST`, bzw. `PATCH` im `edit`-Modus) mit aktiven Preislimits, Shop-Uebersicht, Ueber-Budget-Angeboten und expliziter Auflistung jeder fehlerhaften/blockierten Website.
- **GitHub Actions Cloud-Betrieb:** Workflow `.github/workflows/ps5-monitor.yml` mit 5-Minuten-Cron, `actions/cache` fuer `data/monitor_state.json` und minimalen `contents: read`-Rechten.
- **Atomare Zustands-Persistenz:** Speichert `cycle_count`, `status_message_id`, `last_heartbeat_at` und je Target den letzten Status/Preis/Alarmzeitpunkt atomar mit `.bak.1` bis `.bak.5`.

## CLI-Flags (`py -3.12 -m ps5_monitor`)
- `--once`: Fuehrt genau einen Pruefdurchlauf aus und beendet sich danach.
- `--dry-run`: Prueft alle Shops, sendet aber keine Discord-Nachrichten.
- `--test-discord`: Testet Status-Webhook (stumm) und Alarm-Webhook (laut).
- `--interval N`: Ueberschreibt `CHECK_INTERVAL_SECONDS`.
- `--shops PATH`: Pfad zu einer alternativen `shops.json`.
- `--env PATH`: Pfad zu einer alternativen `.env`.

## Definierte Test-Seams
- `ps5_monitor.config`: `parse_eur_to_cents`, `format_cents_eur`, `redact_webhook_url`, `load_config`, `effective_hit_webhook`, `effective_status_webhook`
- `ps5_monitor.parser`: `parse_price_cents`, `detect_bot_block`, `extract_jsonld_product`, `evaluate_response`
- `ps5_monitor.storage`: `MonitorStateStorage` (`load`, `save`, `should_alert_hit`, `record_cycle`)
- `ps5_monitor.fetcher`: `ShopFetcher` mit injizierbarem `httpx.AsyncClient` (`MockTransport`)
- `ps5_monitor.notifier`: `DiscordNotifier` mit injizierbarem `httpx.AsyncClient` (`MockTransport`)
- `ps5_monitor.runner`: `run_single_cycle`, `run_loop`
