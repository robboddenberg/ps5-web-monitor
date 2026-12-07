# Discord-Textvorlagen fuer den PS5 Web-Monitor

Hier findest du fertig formatierte Textbloecke fuer deinen Discord-Server (und ganz oben eine kurze Nachricht fuer deinen Vater, falls er die Alarme direkt ueber **Telegram** ohne Discord bekommt). Jeder Block passt in eine einzelne Discord-Nachricht (unter 2.000 Zeichen, bei `#monitor-infos` sauber in 3 Nachrichten aufgeteilt) und nutzt reines Discord-Markdown. Du kannst den Inhalt jedes Codeblocks direkt kopieren und einfuegen.

---

## Block 0: Kurze Nachricht direkt zum Weiterleiten an deinen Vater (fuer Telegram / WhatsApp)

```markdown
Hallo Papa,

ich habe fuer uns einen kostenlosen PS5-Monitor eingerichtet, der ab jetzt rund um die Uhr alle 5 Minuten automatisch 24 Angebote bei 9 deutschen Online-Shops prueft (MediaMarkt, Saturn, PlayStation Direct inkl. zertifizierter Refurbished-Geraete, Alternate, Coolblue, Euronics, Voelkner, Coolshop und SpieleGrotte).

Du musst nichts weiter tun und kein PC muss laufen. Du bekommst auf Telegram **nur dann** eine Nachricht, wenn wirklich eine PS5 zu einem fairen Preis bestellbar ist (ueberteuerte Mondpreise werden automatisch herausgefiltert):
- PS5 Slim Digital: bis 650 EUR
- PS5 Slim mit Laufwerk: bis 750 EUR
- PS5 Bundles: bis 850 EUR
- PS5 Certified Refurbished (von Sony mit 12 Monaten Garantie): bis 900 EUR
- PS5 Pro: bis 1.050 EUR

Einmalige Vorbereitung fuer dich (dauert 2 Minuten):
1. Oeffne in Telegram unseren neuen Bot (ich schicke dir gleich den Namen/Link) und tippe dort einmal auf "Start".
2. Suche in Telegram kurz nach @userinfobot, tippe auf "Start" und schick mir die Zahl hinter "Id:". Dann verknuepfe ich dich direkt mit dem Alarm.
3. Lege am besten schon mal ein Konto bei PlayStation Direct (PSN), MediaMarkt/Saturn und Alternate an und halte PayPal oder deine Kreditkarte plus Bank-TAN-App griffbereit, damit es bei einem Treffer schnell geht.

Wenn eine Nachricht kommt:
1. Direkt auf den Link "HIER DIREKT ZUM SHOP" tippen.
2. Kurz pruefen, dass Preis und bekannter Shop als Verkaeufer stimmen.
3. Sofort mit PayPal oder Kreditkarte bestellen (Warenkorb reserviert noch nicht!).
```

---

## Block 1: Einleitungstext fuer deinen Vater (Kanal `#willkommen`)

```markdown
# Willkommen beim PS5-Monitor

Hallo Papa, dieser Discord-Server hilft uns dabei, ganz entspannt eine PlayStation 5 zum fairen Preis zu finden, ohne dass du staendig selbst alle Online-Shops durchsuchen musst.

## So funktioniert der Monitor
- Ein kleines Programm prueft rund um die Uhr **alle 5 Minuten** automatisch **24 Angebote bei 9 deutschen Online-Shops** (darunter MediaMarkt, Saturn, PlayStation Direct, Alternate, Coolblue, Euronics, Voelkner, Coolshop und SpieleGrotte).
- Dein Computer oder Handy muss dafuer nicht eingeschaltet sein. Der Dienst laeuft kostenlos im Hintergrund und meldet sich nur, wenn wirklich etwas Passendes verfuegbar ist.

## So stellst du Discord am Handy richtig ein
Auf diesem Server gibt es zwei wichtige Kanaele fuer die Meldungen:

1. **#ps5-status (bitte auf Stumm schalten):**
   Hier steht still im Hintergrund, wann zuletzt geprueft wurde, ob "Noch kein Hit gefunden" gemeldet wird oder ob eine Shop-Seite kurzzeitig einen Fehler hatte.
   *Einstellung am Handy:* Kanal `#ps5-status` oeffnen -> oben auf den Kanalnamen tippen -> **Benachrichtigungen** -> **Stumm** (oder "Nichts") waehlen.

2. **#ps5-alarm (bitte laut lassen):**
   Hier klingelt es sofort laut auf deinem Handy, sobald eine PlayStation 5 innerhalb unseres Preislimits tatsaechlich bestellbar ist.
   *Einstellung am Handy:* Kanal `#ps5-alarm` oeffnen -> oben auf den Kanalnamen tippen -> **Benachrichtigungen** -> **Alle Nachrichten** aktivieren.

## Was tun, wenn der Alarm klingelt? (3 Schritte)
1. **Link antippen:** Oeffne direkt den Link aus der Alarm-Nachricht im `#ps5-alarm`.
2. **Kurz pruefen:** Schau kurz, ob der Preis stimmt und der bekannte Shop selbst der Verkaeufer ist (kein ueberteuerter Drittanbieter).
3. **Sofort bestellen:** Logge dich mit deinem vorbereiteten Konto ein und bezahle moeglichst schnell per **PayPal** oder hinterlegter **Kreditkarte** (Bank-App fuer die Freigabe bereithalten).
```

---

## Block 2: Parameter, Budget & alle 9 Shops (Kanal `#monitor-infos`)

Da Discord pro Nachricht maximal 2.000 Zeichen erlaubt, ist dieser Kanal sauber in **3 kopierbare Nachrichten** aufgeteilt.

### Nachricht 1 von 3: Aktive Parameter & Preislimits

```markdown
# Monitor-Einstellungen & Preislimits

Hier siehst du jederzeit, nach welchen Regeln unser PS5-Monitor automatisch prueft:

## Takt & Schutzregeln
- **Pruefintervall:** alle **5 Minuten** rund um die Uhr (ueber GitHub Actions)
- **Hit-Cooldown:** **15 Minuten** Pause pro Angebot nach einem Treffer (ausser der Preis faellt weiter, dann kommt sofort ein neuer Alarm)
- **Domain-Schutzabstand:** mindestens **5 Sekunden** Wartezeit zwischen zwei Abfragen bei derselben Website, damit kein Shop uns blockiert

## Aktive Konsolen-Varianten & Preislimits
Alles ueber diesen Obergrenzen wird automatisch als **OVER_BUDGET** herausgefiltert, damit du keinen Spam von ueberteuerten Mondpreisen bekommst:
- **PS5 Slim Digital (`slim_digital`):** maximal **650 EUR**
- **PS5 Slim mit Laufwerk (`slim_disc`):** maximal **750 EUR**
- **PS5 Bundles (`bundle`):** maximal **850 EUR**
- **PS5 Certified Refurbished (`refurbished`):** maximal **900 EUR**
- **PS5 Pro (`pro`):** maximal **1.050 EUR**
```

### Nachricht 2 von 3: Ueberwachte Shops (Teil 1: Shops 1 bis 5)

```markdown
## Ueberwachte Shops & Direktlinks (1/2)

Insgesamt werden **24 Produktseiten bei 9 Shops** geprueft:

**1. MediaMarkt (3 Produkte)**
- PS5 Slim (mit Laufwerk): <https://www.mediamarkt.de/de/product/_sony-playstationr5-slim-d-chassis-2907071.html>
- PS5 Slim Digital Edition: <https://www.mediamarkt.de/de/product/_sony-playstationr5-digital-edition-slim-825-gb-3012188.html>
- PS5 Pro (2 TB): <https://www.mediamarkt.de/de/product/_sony-playstationr5-pro-2-tb-konsole-3018022.html>

**2. Saturn (2 Produkte)**
- PS5 Slim Digital Edition: <https://www.saturn.de/de/product/_sony-playstationr5-digital-edition-slim-825-gb-3012188.html>
- PS5 Pro (2 TB): <https://www.saturn.de/de/product/_sony-playstationr5-pro-2-tb-konsole-3018022.html>

**3. Alternate (3 Produkte)**
- PS5 Slim (mit Laufwerk): <https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Slim-E-Chassis-Spielkonsole/html/product/100155463>
- PS5 Slim Digital Edition: <https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Slim-Digital-Edition-E-Chassis-Spielkonsole/html/product/100155464>
- PS5 Pro (2 TB): <https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Pro-2-TB-E-Chassis-Spielkonsole/html/product/100160951>

**4. Coolblue (4 Produkte)**
- PS5 Slim (mit Laufwerk): <https://www.coolblue.de/produkt/941835/playstation-5-slim-mit-laufwerk.html>
- PS5 Slim Digital Edition: <https://www.coolblue.de/produkt/941836/playstation-5-slim-digital-edition.html>
- PS5 Slim + Astro Bot Bundle: <https://www.coolblue.de/produkt/977468/playstation-5-slim-disc-edition-astro-bot.html>
- PS5 Pro Digital Edition: <https://www.coolblue.de/en/product/954519/playstation-5-pro-digital-edition.html>
```

### Nachricht 3 von 3: Ueberwachte Shops (Teil 2: Shops 5 bis 9)

```markdown
## Ueberwachte Shops & Direktlinks (2/2)

**5. PlayStation Direct (6 Produkte, inkl. Certified Refurbished)**
- PS5 Pro (2 TB): <https://direct.playstation.com/de-de/buy-consoles/playstation5-pro-console-2-tb>
- PS5 Slim (mit Laufwerk): <https://direct.playstation.com/de-de/buy-consoles/playstation5-console-model-group-slim>
- PS5 Slim Digital Edition: <https://direct.playstation.com/de-de/buy-consoles/playstation5-digital-edition-console-model-group-slim>
- PS5 Slim (mit Laufwerk, Certified Refurbished): <https://direct.playstation.com/de-de/buy-consoles/certified-refurbished-playstation5-console-model-group-slim>
- PS5 Slim Digital (Certified Refurbished): <https://direct.playstation.com/de-de/buy-consoles/certified-refurbished-playstation5-digital-edition-console-model-group-slim>
- PS5 Pro (Certified Refurbished): <https://www.playstation.com/de-de/ps5/certified-refurbished-playstation-5-pro-console/>

**6. Voelkner (2 Produkte)**
- PS5 Slim (mit Laufwerk) + 2 Controller: <https://www.voelkner.de/products/9521560/Sony-PlayStation-5-Konsole-Slim-Standard-Edition-1.02-TB-Weiss-Schwarz-inkl.-2-Controller.html>
- PS5 Konsole 825 GB: <https://www.voelkner.de/products/12890783/Sony-Playstation-5-Konsole-825-GB-Weiss-Schwarz.html>

**7. Euronics (2 Produkte)**
- PS5 Slim (mit Laufwerk): <https://www.euronics.de/spiele-und-konsolen-film-und-musik/playstation-5/spielekonsole/playstation-5-slim-mit-laufwerk-4065465234182>
- PS5 Pro Konsole: <https://www.euronics.de/spiele-und-konsolen-film-und-musik/playstation-5/spielekonsole/playstation-5-pro-konsole-4065465245393>

**8. Coolshop (1 Produkt)**
- PS5 Slim Digital 30th Anniversary Bundle: <https://www.coolshop.de/produkt/sony-playstation-5-digital-edition-30th-anniversary-limited-edition-bundle-slim/23NY9F/>

**9. SpieleGrotte (1 Produkt)**
- PS5 Pro Digital: <https://spielegrotte.de/index.php?kat=100100&anr=353>
```

---

## Block 3: Allgemeine PS5-Schnellkauf-Checkliste fuer Deutschland (Kanal `#schnellkauf-tipps`)

```markdown
# PS5-Schnellkauf-Checkliste (Vorbereitung vor dem Alarm)

Wenn gute PS5-Angebote online gehen, entscheiden oft Minuten. Mit dieser Vorbereitung bestellst du entspannt:

## 1. Vorab einmalig einrichten
- **Kundenkonten anlegen:** Erstelle vorab Konten bei **PlayStation Direct** (PSN-Konto), **MediaMarkt**, **Saturn**, **Alternate**, **Coolblue** und **SpieleGrotte** und bleibe eingeloggt.
- **Adressen speichern:** Liefer- und Rechnungsadresse komplett im Shop-Konto und bei PayPal identisch hinterlegen.
- **Zahlung vorbereiten:** **PayPal** (am besten mit **One Touch** oder Passkey am Handy) oder **Kreditkarte** hinterlegen. **Bank-TAN-App** fuer 3D-Secure oder PayPal-2FA griffbereit halten.
- **Keine Vorkasse:** Bei Vorkasse wird Ware spaeter verschickt. Fuer den Schnellkauf immer **PayPal**, **Apple Pay / Google Pay** oder **Kreditkarte** nutzen.

## 2. Typische Stolperfallen vermeiden
- **Warenkorb ist KEINE Reservierung:** Erst mit Abschluss auf "Zahlungspflichtig bestellen" und der Bestaetigung ist die PS5 fuer dich gesichert.
- **Drittanbieter erkennen:** Bei Plattformen mit Marktplatz (MediaMarkt, Saturn, Voelkner, teils Euronics) auf **"Verkauf und Versand durch..."** achten. Keine ueberteuerten Drittanbieter kaufen.
- **Warteschlange nicht neu laden:** In einer virtuellen Warteschlange (z. B. PlayStation Direct) den Tab **niemals neu laden**, sonst landest du wieder ganz hinten.
- **App + Browser bereithalten:** Haengt die Website, hilft oft der Wechsel auf die Shop-App oder **Apple Pay / Google Pay**.

## 3. Hinweis zu "Certified Refurbished"
- Ueber PlayStation Direct verkauft Sony offiziell generalueberholte Konsolen (**Certified Refurbished**).
- Die Geraete werden von Sony geprueft, gereinigt, bei Bedarf repariert, mit Originalzubehoer geliefert und haben **12 Monate Sony-Herstellergarantie**. Leichte optische Spuren sind moeglich.
```

---

## Block 4: Shop-Anleitung MediaMarkt (Kanal `#shop-mediamarkt`)

```markdown
# MediaMarkt: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim (mit Laufwerk):** <https://www.mediamarkt.de/de/product/_sony-playstationr5-slim-d-chassis-2907071.html>
- **PS5 Slim Digital Edition:** <https://www.mediamarkt.de/de/product/_sony-playstationr5-digital-edition-slim-825-gb-3012188.html>
- **PS5 Pro (2 TB):** <https://www.mediamarkt.de/de/product/_sony-playstationr5-pro-2-tb-konsole-3018022.html>

## Vorbereitung vorab
- **myMediaMarkt-Konto** anlegen (Gastbestellung geht zwar, kostet aber Sekunden), Adresse und **Stamm-Markt** speichern.
- Wunschmodelle auf den **Merkzettel** legen (laedt bei Ansturm oft stabiler) und optional die **MediaMarkt-App** einloggen.

## Schnellster Checkout Schritt fuer Schritt
1. Link oeffnen und pruefen, ob **"Verkauf und Versand durch MediaMarkt"** steht.
2. In den Warenkorb legen und direkt **PayPal Express**, **Apple Pay** oder **Google Pay** waehlen (uebernimmt Adresse sofort).
3. Alternativ im normalen Checkout **PayPal**, **Kreditkarte** (Visa, Mastercard, Amex) oder **Amazon Pay** nutzen.
4. Wenn Versand klemmt: **Marktabholung (Click & Collect)** pruefen. Bei Filialbestand ist die PS5 oft in **30 Minuten** abholbereit (Bezahlung online oder im Markt).

## Typische Fallen & Tipps
- **Marketplace-Drittanbieter:** Externe Haendler haben eigene Ruecksenderegeln und eingeschraenkte Zahlungsarten (z. B. bei Gutscheinen oder Finanzierung). Immer auf **MediaMarkt als Verkaeufer** achten.
- **Keine Warenkorb-Reservierung:** Erst die Bestaetigungsseite sichert die Konsole.
- **Fallback bei Fehlern:** Haengt der Warenkorb im Browser, klappen **Apple Pay / Google Pay** oder die **MediaMarkt-App** oft zuverlaessiger.
```

---

## Block 5: Shop-Anleitung Saturn (Kanal `#shop-saturn`)

```markdown
# Saturn: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim Digital Edition:** <https://www.saturn.de/de/product/_sony-playstationr5-digital-edition-slim-825-gb-3012188.html>
- **PS5 Pro (2 TB):** <https://www.saturn.de/de/product/_sony-playstationr5-pro-2-tb-konsole-3018022.html>

## Vorbereitung vorab
- Da Saturn und MediaMarkt zur selben Gruppe gehoeren, funktioniert der Ablauf fast identisch: **Saturn-Konto** anlegen, Adresse speichern und deine **Wunschfiliale vor Ort** festlegen.
- Wichtige Konsolen vorab auf dem **Merkzettel** speichern und bei Bedarf zusaetzlich die **Saturn-App** am Handy einloggen.
- **PayPal**, **Kreditkarte** oder **Apple Pay / Google Pay** bereithalten.

## Schnellster Checkout Schritt fuer Schritt
1. Direktlink aus dem Alarm oeffnen und kurz checken, ob **Saturn selbst** der Verkaeufer ist.
2. Artikel in den Warenkorb legen und moeglichst den **PayPal Express-Button** (oder Apple Pay / Google Pay) waehlen.
3. Alternativ im Kassenbereich mit **PayPal**, **Kreditkarte**, **Amazon Pay** oder **Klarna Sofortueberweisung** bezahlen.
4. Tipp bei knapper Online-Ware: Oben oder auf der Produktseite die **Marktabholung** pruefen. Vorraetige Konsolen in der Filiale sind oft in ca. **30 Minuten** abholbereit (Bezahlung online vorab oder bei Abholung im Markt).

## Typische Fallen & Tipps
- **Marketplace-Filter beachten:** Auch bei Saturn bieten externe Drittanbieter Konsolen oft ueber Budget oder mit eingeschraenkten Zahlungsarten an. Pruefe immer den Verkaeufernamen unter dem Preis.
- **Gastbestellung vs. Konto:** Eine Gastbestellung ist moeglich, aber ein bereits eingeloggtes Konto spart im Ernstfall das Ausfuellen aller Adressfelder.
- **Lastspitzen umgehen:** Wenn auf Saturn.de der klassische Checkout haengt, hilft oft der Wechsel zwischen Browser und **Saturn-App** oder der direkte Express-Checkout per Wallet (**Apple Pay / Google Pay / PayPal Express**).
```

---

## Block 6: Shop-Anleitung Alternate (Kanal `#shop-alternate`)

```markdown
# Alternate: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim (mit Laufwerk):** <https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Slim-E-Chassis-Spielkonsole/html/product/100155463>
- **PS5 Slim Digital Edition:** <https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Slim-Digital-Edition-E-Chassis-Spielkonsole/html/product/100155464>
- **PS5 Pro (2 TB):** <https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Pro-2-TB-E-Chassis-Spielkonsole/html/product/100160951>

## Vorbereitung vorab
- Bei Alternate kannst du ein **Kundenkonto** anlegen oder direkt als **Gast mit PayPal Express** bestellen.
- Pruefe vorab, ob deine **Lieferadresse bei PayPal** aktuell ist!
- Zahlungsarten: **PayPal & PayPal Express**, **Kreditkarte** (Visa, Mastercard, Amex), **Apple Pay**, **Klarna** (Sofort, Rechnung) und Vorkasse.

## Schnellster Checkout Schritt fuer Schritt
1. Link oeffnen und pruefen, ob der Status auf **"Auf Lager"** steht.
2. In den Warenkorb legen und sofort **PayPal Express** (oder **Apple Pay**) anklicken. Das ueberspringt alle Formulare und schliesst in Sekunden ab.
3. Zahlung in PayPal per 2FA / Passkey freigeben und Bestaetigung abwarten. Bei Lagerware versendet Alternate meist in 1 bis 2 Werktagen.

## Typische Fallen & Tipps
- **PayPal-Adresse ist bindend:** Bei PayPal nutzt Alternate zwingend die bei **PayPal hinterlegte Lieferadresse**. Eine nachtraegliche Aenderung ist meist nicht moeglich.
- **Keine Gutscheine bei Express:** Bei PayPal Express lassen sich Aktions- oder Newsletter-Gutscheine oft nicht einloesen. Fuer den Schnellkauf zaehlt das Tempo.
- **Keine Reservierung & keine Vorkasse:** Erst die Zahlungsbestaetigung sichert die PS5; Vorkasse verzoegert den Versand.
```

---

## Block 7: Shop-Anleitung Coolblue (Kanal `#shop-coolblue`)

```markdown
# Coolblue: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim (mit Laufwerk):** <https://www.coolblue.de/produkt/941835/playstation-5-slim-mit-laufwerk.html>
- **PS5 Slim Digital Edition:** <https://www.coolblue.de/produkt/941836/playstation-5-slim-digital-edition.html>
- **PS5 Slim + Astro Bot Bundle:** <https://www.coolblue.de/produkt/977468/playstation-5-slim-disc-edition-astro-bot.html>
- **PS5 Pro Digital Edition:** <https://www.coolblue.de/en/product/954519/playstation-5-pro-digital-edition.html>

## Vorbereitung vorab
- Du kannst bei Coolblue mit Kundenkonto oder bequem als **Gast** bestellen. Ein vorbereitetes Konto mit gespeicherter Adresse spart im Ernstfall Zeit.
- Zahlungsarten: **PayPal**, **Kreditkarte** (Visa, Mastercard), **Apple Pay**, **Google Pay**, **Klarna** (Rechnung/Ratenkauf) und Vorkasse.

## Schnellster Checkout Schritt fuer Schritt
1. Link oeffnen und auf den gruenen Verfuegbarkeitshinweis achten (Lieferung per **DHL** meist schon **am naechsten Werktag**).
2. Konsole in den Warenkorb legen und zur Kasse gehen.
3. Mit **PayPal**, **Apple Pay**, **Google Pay** oder hinterlegter **Kreditkarte** sofort abschliessen.
4. Alternative fuer NRW (u. a. Duesseldorf, Essen): Auf der Produktseite pruefen, ob eine **Store-Abholung** moeglich ist. Ist das Geraet im Store vorraetig, kannst du es oft **noch am selben Tag** (sonst am naechsten Tag) abholen. Die Reservierung haelt **5 Tage**, gezahlt werden kann online oder vor Ort (EC-Karte, Kreditkarte, Bar).

## Typische Fallen & Tipps
- **Kein Marketplace-Chaos:** Coolblue ist ein klassischer Direktversender ohne fremde Drittanbieter. Was dort verfuegbar ist, kommt direkt von Coolblue selbst.
- **Sprache bei PS5 Pro Link:** Der Link fuer die PS5 Pro Digital Edition oeffnet auf Coolblue eventuell auf Englisch (`/en/`). Der Checkout und die Lieferung nach Deutschland funktionieren trotzdem ganz normal ueber deinen deutschen Wohnsitz (oder oben rechts wieder auf Deutsch umstellen).
```

---

## Block 8: Shop-Anleitung PlayStation Direct (Kanal `#shop-ps-direct`)

```markdown
# PlayStation Direct: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks (inkl. Certified Refurbished)
- **PS5 Pro (2 TB):** <https://direct.playstation.com/de-de/buy-consoles/playstation5-pro-console-2-tb>
- **PS5 Slim (mit Laufwerk):** <https://direct.playstation.com/de-de/buy-consoles/playstation5-console-model-group-slim>
- **PS5 Slim Digital:** <https://direct.playstation.com/de-de/buy-consoles/playstation5-digital-edition-console-model-group-slim>
- **PS5 Slim Disc (Refurbished):** <https://direct.playstation.com/de-de/buy-consoles/certified-refurbished-playstation5-console-model-group-slim>
- **PS5 Slim Digital (Refurbished):** <https://direct.playstation.com/de-de/buy-consoles/certified-refurbished-playstation5-digital-edition-console-model-group-slim>
- **PS5 Pro (Refurbished):** <https://www.playstation.com/de-de/ps5/certified-refurbished-playstation-5-pro-console/>

## Vorbereitung vorab (Wichtig!)
- **PSN-Konto ist Pflicht:** Ohne aktives **PlayStation Network (PSN)** Konto kannst du nichts kaufen. Login + 2FA bereithalten und im Browser eingeloggt bleiben.
- **Land muss passen:** Rechnungs- und Lieferadresse muessen in **Deutschland** liegen und zum PSN-Konto passen, sonst bricht die Zahlung ab.
- Zahlungsarten: **PayPal**, **Visa / Mastercard** und **Apple Pay** (nicht bei Vorbestellungen).

## Checkout & Warteschlange
1. Link oeffnen. Bei Andrang startet eine **virtuelle Warteschlange**.
2. **Tab niemals neu laden!** Sonst fliegst du ans Ende zurueck. Ein zweiter Browser oder Handy per Mobilfunk kann zusaetzlich helfen (nicht zu viele Tabs ueber eine IP).
3. Im Shop einloggen, "In den Einkaufswagen" klicken und per **PayPal** oder **Kreditkarte** abschliessen.

## Certified Refurbished
- Direkt von Sony gepruefte, gereinigte und reparierte Konsolen mit Originalzubehoer und **12 Monaten Sony-Herstellergarantie** (kleine optische Spuren moeglich).
```

---

## Block 9: Shop-Anleitung Voelkner (Kanal `#shop-voelkner`)

```markdown
# Voelkner: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim (mit Laufwerk) + 2 Controller:** <https://www.voelkner.de/products/9521560/Sony-PlayStation-5-Konsole-Slim-Standard-Edition-1.02-TB-Weiss-Schwarz-inkl.-2-Controller.html>
- **PS5 Konsole 825 GB:** <https://www.voelkner.de/products/12890783/Sony-Playstation-5-Konsole-825-GB-Weiss-Schwarz.html>

## Vorbereitung vorab
- Ein **Kundenkonto** ist fuer den Schnellkauf praktisch (Lieferadresse vorab hinterlegen), alternativ ist aber auch eine **Gastbestellung** moeglich.
- Zahlungsarten: **PayPal**, **Kreditkarte**, **Sofortueberweisung (Klarna)**, sowie bonitaetsabhaengig **SEPA-Lastschrift** oder **Rechnungskauf** und Vorkasse.

## Schnellster Checkout Schritt fuer Schritt
1. Link oeffnen und **unbedingt auf die Verkaeuferzeile achten** ("Verkauf & Versand durch...").
2. Lieferstatus pruefen (Lagerware wird in der Regel innerhalb von **2 bis 4 Werktagen** verschickt).
3. In den Warenkorb legen und ueber **PayPal** (mit PayPal-Kaeuferschutz) oder **Kreditkarte** abschliessen.
4. Ab **150 EUR Warenwert** entfallen bei Voelkner die Standard-Versandkosten (sonst ca. 5,95 EUR), bei einer PS5 bestellst du also in der Regel versandkostenfrei.

## Typische Fallen & Tipps
- **Marketplace-Falle:** Voelkner oeffnet die Plattform auch fuer externe Drittanbieter. Liegen Artikel von verschiedenen Verkaeufern im Warenkorb, koennen **pro Haendler separate Versandkosten** und ganz andere Lieferzeiten anfallen.
- **Preis genau pruefen:** Bei externen Haendlern auf dem Voelkner-Marktplatz schwanken die Preise oft stark. Unser Monitor filtert extreme Mondpreise zwar heraus, aber ein kurzer Blick auf Verkaeufer und Gesamtpreis im Warenkorb ist Pflicht.
- **Keine Vorkasse nutzen:** Wenn es schnell gehen muss, immer PayPal oder Kreditkarte statt Ueberweisung waehlen.
```

---

## Block 10: Shop-Anleitung Euronics (Kanal `#shop-euronics`)

```markdown
# Euronics: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim (mit Laufwerk):** <https://www.euronics.de/spiele-und-konsolen-film-und-musik/playstation-5/spielekonsole/playstation-5-slim-mit-laufwerk-4065465234182>
- **PS5 Pro Konsole:** <https://www.euronics.de/spiele-und-konsolen-film-und-musik/playstation-5/spielekonsole/playstation-5-pro-konsole-4065465245393>

## Vorbereitung vorab
- Euronics ist ein Verbund vieler regionaler Elektrofachhaendler. Auf **euronics.de** empfiehlt es sich, ein **Kundenkonto** mit hinterlegter **Postleitzahl** einzurichten.
- Zahlungsarten im zentralen Checkout: **PayPal**, **Kreditkarte**, **Apple Pay**, **Google Pay**, **Wero** und Vorkasse.

## Schnellster Checkout Schritt fuer Schritt
1. Direktlink oeffnen und pruefen, ob der Artikel fuer den **Online-Versand** verfuegbar ist oder ob deine **Postleitzahl** einen lokalen Markt in der Naehe anzeigt.
2. Falls ein Markt in der Naehe Bestand hat: **Kostenlose Marktabholung (Click & Collect)** waehlen. Das spart Versandkosten und geht oft am schnellsten.
3. Fuer Versandbestellungen sofort ueber **PayPal**, **Apple Pay**, **Google Pay** oder **Kreditkarte** bezahlen.

## Typische Fallen & Tipps
- **Regionale Verfuegbarkeit:** Manche Euronics-Haendler liefern deutschlandweit, andere bieten die PS5 nur fuer ihren lokalen Umkreis oder zur Marktabholung an. Wenn der Monitor "auf Lager" meldet, kann es je nach deiner Postleitzahl trotzdem Unterschiede beim Versand geben.
- **Vertragspartner ist der lokale Haendler:** Bei Euronics kaufst du ueber die Plattform direkt beim jeweiligen Fachhaendler. Versandkosten und Lieferzeiten koennen je nach Haendler leicht variieren, immer im Warenkorb gegenpruefen.
- **Ausweis bei Abholung nicht vergessen:** Bei persoenlicher Abholung im Markt (Click & Collect) verlangt Euronics in der Regel einen gueltigen **Personalausweis oder Fuehrerschein** sowie die Abholbestaetigung.
```

---

## Block 11: Shop-Anleitung Coolshop (Kanal `#shop-coolshop`)

```markdown
# Coolshop: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Slim Digital 30th Anniversary Bundle:** <https://www.coolshop.de/produkt/sony-playstation-5-digital-edition-30th-anniversary-limited-edition-bundle-slim/23NY9F/>

## Vorbereitung vorab
- Ein **Coolshop-Konto** vorab anlegen und Lieferadresse speichern, damit im Ernstfall keine Zeit verloren geht.
- Zahlungsarten: **PayPal**, **Kreditkarte** (Visa, Mastercard, Maestro), **Apple Pay** sowie **Klarna** (Sofortueberweisung, Rechnung, Ratenkauf).

## Schnellster Checkout Schritt fuer Schritt
1. Link oeffnen und pruefen, ob der Artikel wirklich bestellbar ist und der Preis zu unseren Limits passt.
2. In den Warenkorb legen und sofort ueber **PayPal**, **Apple Pay** oder **Kreditkarte** bezahlen.
3. Bei PayPal und Kreditkarte wird der Betrag zunaechst nur **autorisiert (vorgemerkt)** und meist erst beim tatsaechlichen Versand abgebucht.

## Typische Fallen & Tipps
- **Versand aus Daenemark (kein Zoll!):** Coolshop.de hat seinen Logistikstandort in **Noerresundby (Daenemark)**. Da Daenemark in der EU liegt, fallen **keine Zollgebuehren** oder Extra-Steuern an.
- **Laengere Lieferzeit einplanen:** Die Zustellung nach Deutschland dauert meist **3 bis 6 Werktage** (bei hohem Aufkommen teils bis zu 7 bis 10 Tage). Die deutsche Sendungsverfolgung (DHL/Hermes) aktualisiert sich oft erst nach Grenzuebertritt.
- **Wichtige Retouren-Regel:** Solltest du einen Kauf widerrufen wollen, traegt bei Coolshop in der Regel der **Kaeufer die Ruecksendekosten** direkt nach Daenemark. Darum vor dem Klick auf "Kaufen" sicher sein, dass du das Modell bzw. Bundle wirklich moechtest.
```

---

## Block 12: Shop-Anleitung SpieleGrotte (Kanal `#shop-spielegrotte`)

```markdown
# SpieleGrotte: Schnellkauf-Anleitung & Tipps

## Ueberwachte Direktlinks
- **PS5 Pro Digital:** <https://spielegrotte.de/index.php?kat=100100&anr=353>

## Vorbereitung vorab (Besonders wichtig!)
- Lege vorab ein **Kundenkonto** bei `spielegrotte.de` an und hinterlege deine **Lieferanschrift** (auf Wunsch auch eine **DHL-Packstation** im Konto einrichten).
- **Wichtig zu Zahlungsarten:** Im Shop stehen vor allem **PayPal**, **Vorkasse** und **Nachnahme** bereit (Rechnung erst ab der **5. erfolgreichen Bestellung**). Kreditkarte oder Sofortueberweisung sind meist nicht verfuegbar. Halte also zwingend **PayPal** bereit!
- Fuer spaetere USK-18-Spiele kann das Konto vorab einmalig per Ausweis freigeschaltet werden.

## Schnellster Checkout Schritt fuer Schritt
1. Link oeffnen und auf "sofort lieferbar" bzw. "auf Lager" achten.
2. Mit deinem Kundenkonto **einloggen**.
3. Konsole in den Warenkorb legen, **PayPal** waehlen und Bestellung abschliessen.
4. Ab **150 EUR Bestellwert** liefert SpieleGrotte in Deutschland **versandkostenfrei** (bei der PS5 also kostenlos).

## Typische Fallen & Tipps
- **Keine Vorbestellungen mit Lagerware mischen:** Lege keine Vorbesteller-Spiele zusammen mit einer sofort lieferbaren Konsole in einen Auftrag, sonst verzoegert sich der Versand oder du musst Teillieferungen im Konto trennen.
- **Schlichtes Design, schneller Versand:** Die Seite wirkt aelter, der Shop ist aber etabliert und versendet Lagerware sehr fix per DHL/Post (im Raum Kaarst/Neuss/Duesseldorf teils per Abend-SameDay-Service).
- **Kein Gebraucht-Marktplatz:** Nicht mit dem privaten Nutzer-Marktplatz verwechseln, sondern direkt beim Neuwaren-Link bestellen.
```
