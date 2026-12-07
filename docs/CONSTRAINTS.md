# Constraints & Qualitaetsvertrag (`web-monitor`)

1. **Test-Gate (Floor Guard):**
   - Alle Tests in `tests/` muessen vor jedem Abschluss mit `py -3.12 -m pytest -v` komplett gruen sein (`0` Fehler, `0` Skips).
   - Keine stillen Test-Skips, keine geloeschten Assertions, keine leeren `except`-Bloecke oder Platzhalter.

2. **Waehrungsarithmetik:**
   - Preise werden ueber `Decimal` (`ROUND_HALF_UP`) geparst und ausschliesslich als ganze Cent (`int`) verglichen.

3. **Atomare Persistenz & Recovery:**
   - `data/monitor_state.json` wird atomar via `tempfile` + `flush` + `os.fsync` + `os.replace` geschrieben.
   - Vor dem Ueberschreiben werden bis zu 5 Backups (`.bak.1` bis `.bak.5`) rotiert.
   - Bei defekter JSON-Datei faellt der Monitor ohne Absturz auf einen sauberen Ausgangszustand zurueck.

4. **Datenschutz, Secrets & Anti-Bot-Regeln:**
   - Discord-Webhook-URLs werden in Logs, Fehlermeldungen und Ausgaben immer geschwaerzt (`redact_webhook_url`).
   - `.env`, `data/`, `secrets/` und `*.bak.*` bleiben strikt ausserhalb von Git.
   - Keine Umgehung von CAPTCHAs, Turnstile, Cloudflare oder HTTP 403/429; pro Domain gilt mindestens `DOMAIN_MIN_DELAY_SECONDS` (Standard `5.0s`) plus Jitter sowie Domain-Cooldown bei HTTP `429`.

5. **Sprach- und Stilregel:**
   - Alle deutschen Texte, Kommentare, Konsolenausgaben und Discord-Meldungen verwenden die ruhige `du`-Form und enthalten niemals Gedankenstriche (kein En-Dash, kein Em-Dash).
