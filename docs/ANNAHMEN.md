# Annahmen & Marktlage (`web-monitor`)

## Marktlage & Preisfilter (Stand Dezember 2026)
- Mehrere deutsche Shops zeigen Ende 2026 vereinzelt Bestaende als `InStock` an, allerdings teils ueber Drittanbieter zu stark ueberhoehten Preisen (z. B. 1.499 EUR bei Coolshop fuer ein limitiertes Bundle, 1.981,25 EUR bei Voelkner oder 1.999 EUR bei Euronics fuer die PS5 Pro).
- Da alle PS5-Varianten (inklusive Sony Certified Refurbished) gesucht werden, gelten grosszuegigere Obergrenzen gegen reine Mondpreise: `slim_digital` 650 EUR, `slim_disc` 750 EUR, `bundle` 850 EUR, `pro` 1.050 EUR, `refurbished` 900 EUR.

## Getestete Shops & GitHub Actions Cloud-IPs
- **Direkt ueber HTTP + JSON-LD/HTML abrufbar (24 Produktseiten in `shops.json`):**
  MediaMarkt, Saturn, Alternate, Coolblue, PlayStation Direct DE (inkl. 3 Certified Refurbished Konsolen), Voelkner, Euronics, Coolshop, SpieleGrotte.
- **Hinweis zu Cloud-IPs (GitHub Actions):**
  Da GitHub-Runner in Rechenzentren laufen, koennen einzelne Shops haeufiger HTTP `403` (Bot-Schutz) oder `429` (Rate-Limit) melden als ein deutsches Heim-WLAN. Deshalb listet das Status-Embed im Kanal `#ps5-status` jede betroffene Website explizit unter "Website-Fehler & Blockierungen" auf.
- **Im Direkt-HTTP-Check blockiert (bewusst nicht umgangen):**
  Amazon (`Bot-Check`), Otto (`HTTP 400`), Galaxus (`Access Denied`), Notebooksbilliger (`HTTP 403`), Smyths Toys (`Pardon Our Interruption`), Idealo / Geizhals / Caseking / Proshop / Conrad / Cyberport / Mueller (`HTTP 403` / Cloudflare / Client Challenge).
