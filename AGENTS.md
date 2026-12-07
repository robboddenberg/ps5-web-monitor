# AGENTS.md (PS5 Web-Monitor)

Verbindliche Projektleitplanken fuer `web-monitor`:

- Zentrale Canvas-Blaupause: `D:\G-Drive\Canvas\00-app-standard\HANDBUCH.md`
- Python-Interpreter auf diesem System: `py -3.12`
- Alle Preise intern als ganze Cent (`int`) ueber `Decimal` (`ROUND_HALF_UP`) verarbeiten.
- Zustand (`data/monitor_state.json`) ausschliesslich atomar (`tempfile` + `flush` + `os.fsync` + `os.replace`) mit Backup-Rotation (`.bak.1` bis `.bak.5`) speichern.
- Secrets (`.env`, Discord-Webhook-URLs) niemals ungeschwaerzt loggen oder einchecken.
- Keine CAPTCHA- oder Anti-Bot-Umgehung; blockierte Shops ehrlich als `BLOCKED` melden und Per-Domain-Pacing (`>= 5.0s`) respektieren.
- Deutsche Texte, Kommentare, Konsolenausgaben und Discord-Nachrichten immer in ruhiger `du`-Form und strikt ohne Gedankenstriche (kein En-Dash, kein Em-Dash).
- Nach jedem Meilenstein `docs/SESSION-STATE.md` aktualisieren.
