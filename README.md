# PS5 Web-Monitor fuer Deutschland (mit Discord & GitHub Actions)

Dieser kostenlose Python-Monitor prueft automatisch 24 Produktseiten bei 9 deutschen Online-Haendlern (MediaMarkt, Saturn, Alternate, Coolblue, PlayStation Direct DE inklusive Certified Refurbished, Voelkner, Euronics, Coolshop und SpieleGrotte) auf verfuegbare PlayStation 5 Konsolen und meldet sich direkt in deinem Discord-Server.

## Warum dieses Tool zuverlaessiger ist als Browser-Extensions
- **Laeuft kostenlos 24/7 in der Cloud (GitHub Actions):** Dein PC kann ausgeschaltet bleiben. Im oeffentlichen Repo sind alle 5 Minuten Prueftakt dauerhaft kostenlos.
- **Saubere Trennung von stummem Status und lautem Alarm:**
  - `#ps5-status` (`DISCORD_STATUS_WEBHOOK_URL`): Zeigt still per Live-Edit (`flags: 4096`) den aktuellen Stand, aktive Preislimits, eine Shop-Uebersicht und explizit jede Website mit Fehlern (`403`, `429`, `5xx`, `UNKNOWN`).
  - `#ps5-alarm` (`DISCORD_HIT_WEBHOOK_URL`): Klingelt nur bei echten PS5-Treffern im Budget laut mit Ping (`@everyone`).
- **Kein Spam bei Mondpreisen:** Erkennt Preise ueber JSON-LD und filtert ueberteuerte Drittanbieter (z. B. 1.499 EUR+) sauber als `OVER_BUDGET` heraus.

## Einrichtung fuer GitHub Actions (PC bleibt aus)

### 1. Zwei Webhooks in Discord anlegen
1. Erstelle auf deinem Discord-Server die Kanaele `#ps5-status` (am Handy stumm schalten) und `#ps5-alarm` (auf Alle Nachrichten lassen).
2. Gehe bei beiden Kanaelen in die **Kanaleinstellungen** -> **Integrationen** -> **Webhooks** -> **Neuer Webhook** und kopiere beide URLs.

### 2. GitHub Secrets eintragen
Oeffne dein GitHub-Repo unter **Settings** -> **Secrets and variables** -> **Actions** -> **New repository secret** und lege zwei Secrets an:
- `DISCORD_STATUS_WEBHOOK_URL` = Webhook-URL von `#ps5-status`
- `DISCORD_HIT_WEBHOOK_URL` = Webhook-URL von `#ps5-alarm`

Danach startet der Workflow `.github/workflows/ps5-monitor.yml` automatisch alle 5 Minuten (oder sofort manuell unter **Actions** -> **PS5 Stock Monitor** -> **Run workflow**).

## Lokaler Start am PC (optional)
```powershell
Copy-Item .env.example .env
notepad .env
py -3.12 -m ps5_monitor --test-discord
py -3.12 -m ps5_monitor --once --dry-run
py -3.12 -m ps5_monitor
```

## Fertige Texte & Shop-Anleitungen fuer Discord
In [docs/DISCORD-VORLAGEN.md](docs/DISCORD-VORLAGEN.md) findest du direkt kopierbare Texte fuer deinen Vater (Einleitung, Parameter-/Shop-Uebersicht, Schnellkauf-Checkliste sowie eine eigene Anleitung fuer jeden der 9 Shops).
