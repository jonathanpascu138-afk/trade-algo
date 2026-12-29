# Website GP/Entrümpelung

Die fertige Website liegt im Ordner `website`. Zum Ansehen `website/index.html` im Browser öffnen.

## Vorschau

Die Vorschau steht unter https://claude.ai/artifact/ViRxMvxD7EgodQMcMwMzjk, öffnen kann sie nur der Inhaber.

Vor jeder Änderung vergleichen, ob sie neuer ist als der Ordner `website`. Sie lässt sich auch direkt auf ihrer Seite ändern. Das ist am 22. Dezember 2026 passiert, und die Dateien hier waren danach eine Woche lang veraltet. Unterscheiden dürfen sich nur zwei Zeilen in `index.html`: In der Vorschau lautet der Titel „GP/Entrümpelung Soest“, und darunter steht `claude:search`.

## Was noch fehlt

Die Seite kann erst online gehen, wenn diese Angaben drin sind. Bis dahin stehen Platzhalter da: `02921/00 00 00` als Telefonnummer, alles andere gelb hinterlegt in eckigen Klammern.

| Angabe | Steht in |
|---|---|
| Telefonnummer | allen drei Seiten: Startseite viermal, Impressum und Datenschutz je zweimal. Jedes Mal zum Lesen und im Link (`tel:+49…`) ändern |
| E-Mail-Adresse | allen drei Seiten |
| Vor- und Nachname, Rechtsform, Anschrift | `impressum.html`, `datenschutz.html` |
| Bei GmbH, UG, OHG oder KG zusätzlich: wer die Firma vertritt, Registergericht und Registernummer | `impressum.html` |
| Umsatzsteuer-ID, ersatzweise die Wirtschafts-Identifikationsnummer. Gibt es beide nicht, fällt der Abschnitt weg | `impressum.html` |
| Anbieter, bei dem die Seite liegt | `datenschutz.html` |
| Wie lange der Anbieter Protokolle speichert | `datenschutz.html` |
| Nach wie vielen Monaten Anfragen ohne Auftrag gelöscht werden | `datenschutz.html` |
| Wer Kundendaten sonst noch sieht (E-Mail-Anbieter, Steuerberatung) | `datenschutz.html` |

Feste Telefonzeiten sind freiwillig. Wenn es sie gibt, gehören sie unter die große Telefonnummer.

## Online stellen

1. Internetadresse und Webspace bestellen. Ein einfaches Paket reicht, die Seite braucht weder Datenbank noch Programme auf dem Server. Bei einem Anbieter in Deutschland bleibt der Datenschutztext so kurz, wie er ist.
2. Beim Anbieter den Vertrag zur Auftragsverarbeitung abschließen. Er liegt meist fertig im Kundenbereich.
3. Die fehlenden Angaben eintragen.
4. Prüfen: `node pruefen/pruefen.cjs --online`. Solange ein Platzhalter übrig ist, meldet das Skript einen Fehler.
5. Den Inhalt des Ordners `website` hochladen.
6. In `index.html` drei Dinge ergänzen, sobald die Adresse feststeht: `url` und `telephone` im Block für Google, die Zeile `<link rel="canonical">` und ein Vorschaubild (`og:image`) für WhatsApp.
7. Die Firma bei Google eintragen (Google Unternehmensprofil), mit derselben Telefonnummer.

Impressum und Datenschutz sind Entwürfe und keine Rechtsberatung. Vor dem Start sollte jemand vom Fach drüberschauen, zum Beispiel die IHK.

Bei mehr als zehn Beschäftigten am 31. Dezember des Vorjahres muss die Website außerdem sagen, ob die Firma an einer Schlichtung für Verbraucher teilnimmt (§ 36 VSBG).

## Regeln für neue Texte

Auf die Seite kommt nur, was stimmt. Diese Zusagen hat der Inhaber noch nicht bestätigt, darum fehlen sie: fester Preis, Versicherung, Entsorgungsnachweis, Aktenvernichtung, Ankauf, „besenrein“, „kostenlos“. Das Prüfskript schlägt an, wenn eine davon auftaucht. Trifft eine zu, den Eintrag in `pruefen/pruefen.cjs` unter `NICHT_BESTAETIGT` löschen.

## Dateien

| Datei | Inhalt |
|---|---|
| `konzept.md` | Was abgesprochen ist: Angaben, Idee, Aufbau |
| `bauplan.md` | Wie gebaut wurde |
| `website/` | Die Website selbst |
| `bild/raum.py` | Rechnet das Raumbild (Blender) |
| `pruefen/pruefen.cjs` | Prüft die Seite gegen die Regeln |

Die Schrift ist Ysabeau. Sie ist frei nutzbar, die Lizenz liegt daneben (`website/schrift/OFL.txt`). Das Raumbild ist am Computer entstanden. Sobald es echte Fotos von Aufträgen gibt, passen sie in einen eigenen Abschnitt nach „Räumung und Abbau“.
