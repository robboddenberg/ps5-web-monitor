# Session-State (`web-monitor`)

**Letztes Update:** 2026-12-07 17:08 (CET)
**Aktueller Status:** 25 Produktseiten ueber 10 Shops (inkl. Sony Certified Refurbished & asgoodasnew; Rebuy entfernt), Telegram-Alarme, Dual-Discord-Kanaele und `cron-job.org` 5-Minuten-Dispatch aktiv.

## Was gebaut wurde
- **25 Shop-Targets ueber 10 deutsche Haendler** in `shops.json`: MediaMarkt, Saturn, Alternate, Coolblue, PlayStation Direct DE (inklusive 3 Sony Certified Refurbished Konsolen), Voelkner, Euronics, Coolshop, SpieleGrotte und asgoodasnew (30 Monate Garantie). Alle 4 Rebuy-Targets wurden auf Robins Wunsch entfernt.
- **Konfiguration & grosszuegige Preislimits** (`ps5_monitor/config.py`, `.env.example`):
  - `ENABLED_MODELS=slim_digital,slim_disc,pro,bundle,refurbished`
  - Limits: Digital <= 650 EUR, Disc <= 750 EUR, Bundle <= 850 EUR, Pro <= 1.050 EUR, Certified Refurbished <= 900 EUR.
  - Getrennte Webhooks: `DISCORD_STATUS_WEBHOOK_URL` (`#ps5-status`, stumm) und `DISCORD_HIT_WEBHOOK_URL` (`#ps5-alarm`, laut mit `@everyone`), Fallback auf `DISCORD_WEBHOOK_URL`.
- **Detaillierte Discord-Ausgabe & strikte Trennung** (`ps5_monitor/notifier.py`):
  - Hit-Alarme nur an Alarm-Webhook ohne Silent-Flag.
  - Status-Updates bei jedem Durchlauf mit `flags: 4096` (bei `POST`), inklusive aktiven Preislimits, Shop-Uebersicht, Ueber-Budget-Liste und expliziter Auflistung jeder Website mit `403`, `429`, `5xx`, Netzwerkfehler oder `UNKNOWN`.
- **GitHub Actions Cloud-Workflow** (`.github/workflows/ps5-monitor.yml`):
  - `*/5 * * * *` (alle 5 Minuten kostenlos im oeffentlichen Repo), `permissions: contents: read`, `actions/cache` fuer `data/monitor_state.json`.
- **Copy-Paste-Vorlagen & Shop-Anleitungen** (`docs/DISCORD-VORLAGEN.md`):
  - Einleitungstext fuer den Vater, Parameter-/Shop-Uebersicht, Schnellkauf-Checkliste und 9 eigene Shop-Anleitungen (alle Bloecke unter 2.000 Zeichen fuer kostenloses Discord).

## Letzte Pruefergebnisse
- `py -3.12 -m pytest -v`: **21 passed** (`0` Fehler, `0` Skips).
- `py -3.12 -m ps5_monitor --once --dry-run --env .env.example`: 24 gepruefte Produktseiten -> `Noch kein Hit gefunden.` (`Ausverkauft=20`, `Ueber Budget=3`, `Blockiert=0`, `RateLimit=1`, `Fehler/Unklar=0`).

## Naechste Schritte fuer Robin
1. Falls beim Push auf GitHub ein fehlender `workflow`-Scope gemeldet wird, einmalig `gh auth refresh -h github.com -s workflow` und `git push -u origin main` ausfuehren.
2. Im GitHub-Repo unter **Settings -> Secrets and variables -> Actions** die Secrets `DISCORD_STATUS_WEBHOOK_URL` und `DISCORD_HIT_WEBHOOK_URL` eintragen.
3. Texte aus `docs/DISCORD-VORLAGEN.md` in die Discord-Kanaele kopieren.
