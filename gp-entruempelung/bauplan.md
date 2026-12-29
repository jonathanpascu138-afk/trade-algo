# Bauplan: Website für GP/Entrümpelung

**Ziel:** Eine schlichte, statische Website, die Besucher zum Anrufen bringt.

**Aufbau:** Drei HTML-Seiten teilen sich ein Stylesheet. Das Raumbild entsteht aus einem Blender-Skript und wird in zwei Zuschnitten ausgeliefert (quer und hoch). Ein Prüfskript öffnet die Seiten in Chromium und kontrolliert die Regeln aus dem Konzept.

**Werkzeuge:** HTML, CSS, Blender 5.3 (Python-Paket `bpy`), Playwright für die Prüfung.

**Konzept:** `gp-entruempelung/konzept.md`

## Regeln für alles

- Name immer „GP/Entrümpelung“, Anrede „Sie“, Sprache Deutsch.
- Nur bestätigte Aussagen aus dem Konzept. Fehlende Angaben stehen als Platzhalter da: Telefon `02921/00 00 00`, sonst eckige Klammern.
- Kein Formular, keine Schaltfläche außer Links. Das einzige Skript blendet die Abschnitte der Startseite beim Scrollen ein. Nichts wird von fremden Servern geladen.
- Farben: Wand, Stein, Nachtgrün, Tinte, Besenrot. Rot nur für den Weg zum Anruf.
- Text mindestens 16 px, Kontrast mindestens 4,5 : 1.
- Kein seitliches Scrollen ab 320 px Breite.

## Worauf besonders zu achten ist

- **Lange Wörter bei 320 px** („Haushaltsauflösungen“): dürfen nicht aus dem Bild laufen.
- **Schrift auf 200 % vergrößert:** Überschrift und Knopf bleiben lesbar.
- **Bild lädt nicht:** Die Überschrift bleibt auf der Wandfarbe lesbar.
- **Dunkelmodus im Browser:** Die Seite behält ihre Farben.
- **Platzhalter vergessen:** Die Prüfung mit `--online` muss dann fehlschlagen.

## Aufgabe 1: Prüfskript

**Datei:** `gp-entruempelung/pruefen/pruefen.cjs`

**Aufruf:** `node pruefen.cjs [--online]`, Ordner `../website`, Ende mit Code 0 oder 1.

- [x] Prüfungen schreiben:
  - nur Anfragen an den eigenen Server
  - kein seitliches Scrollen bei 320, 360, 390, 720, 1024, 1440 und 1920 px, auf allen drei Seiten
  - die Überschrift nennt Büros, Lager, Läden und Wohnungen, aber nicht Abend oder Wochenende
  - der erste Anruf-Link liegt bei 360 × 640, 390 × 844 und 1440 × 900 im ersten Bildschirm
  - am Handy ist beim Scrollen immer eine Nummer zum Antippen da, Impressum und Datenschutz bleiben frei
  - verbotene Aussagen aus dem Konzept kommen nirgends vor
  - jeder interne Link hat ein Ziel
  - genau eine Hauptüberschrift, `lang="de"`, Bilder mit Alternativtext und Maßen
  - keine Formulare oder Schaltflächen, kein Skript außer dem Einblenden auf der Startseite
  - kein Text bleibt unsichtbar: nach dem Scrollen, ohne Skript und bei abgeschalteter Bewegung
  - mit `--online`: keine Platzhalter mehr
- [x] Laufen lassen: muss fehlschlagen, weil es noch keine Seite gibt

## Aufgabe 2: Raumbild

**Dateien:** `gp-entruempelung/bild/raum.py`, Ergebnis `website/bild/raum-quer.webp` und `raum-hoch.webp`, dazu je eine JPG-Fassung

- [x] Raum mit Rückwand, rechter Wand, Steinboden, Sockelleiste und Sonnenlicht von links
- [x] Besen lehnt an der rechten Wand, Neigung wie der Schrägstrich der Schrift
- [x] Obere Bildkante geht in die Wandfarbe über, untere in die Steinfarbe
- [x] Jede Datei unter 200 KB

## Aufgabe 3: Seiten

**Dateien:** `website/index.html`, `website/impressum.html`, `website/datenschutz.html`, `website/stil.css`, `website/schrift/*.woff2`, `website/symbol.svg`

- [x] Texte schreiben und mit der Schreibhilfe gegenlesen
- [x] Schriftzug mit Besen-Strich als SVG
- [x] Seiten und Stylesheet bauen, bis alle Prüfungen bestehen

## Aufgabe 4: Ansehen

- [x] Bildschirmfotos bei 360, 390, 720, 1024, 1440 und 1920 px anschauen und nachbessern
- [x] Barrierefreiheit mit axe prüfen
- [x] Die fünf Punkte aus „Worauf besonders zu achten ist“ durchgehen

## Aufgabe 5: Ausliefern

- [x] Private Vorschau erstellen
- [x] `gp-entruempelung/LIESMICH.md`: was fehlt, wie die Seite online geht
- [x] Auf den Arbeitszweig schreiben und hochladen
