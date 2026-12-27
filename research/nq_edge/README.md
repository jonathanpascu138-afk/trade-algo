# Suche nach einer Edge, Lauf vom 27.12.2026

Nasdaq-Minutenkurse, höchstens bis 15:55 gehalten. Auswahl 2018-2023 (1 Punkt Kosten), Prüfung 2024 bis Dez 2026 (2 Punkte).

- suche.py: 124 neue Ideen, 5.580 Varianten, Zufalls-Hürde t 3,83. Eine Variante darüber (Trend um 13:30 folgen, t 4,46), danach nur t 1,13: nicht bestätigt.
  Kontrolle auf Kursen mit Zufallsvorzeichen: -0,016 R je Trade ohne Kosten, bester t 2,67.
- filter.py: 17 Umstände je Strategie. Bester Filter 2018-2023: Rauschzone nur in Richtung des 20-Tage-Durchschnitts (t 5,05 statt 4,49).
  Danach bestätigt: +0,209 R je Trade (t 2,98), gegen den Trend -0,002 R. Für Volatilität hat sich der beste Filter (Lücke) nicht bestätigt.
- haerte.py: 10 bis 50 Tage ähnlich gut, 5 und 100 Tage schwächer. Trend-Richtung zufällig vertauscht: so gut in 3,2 % (alt) und 1,4 % (neu) der Fälle.
  Plan 2024-26: 995 -> 654 Trades, +139 -> +140 R, größter Rückgang 29 -> 17 R. Leiter 2 Jahre, Mitte 27.738 -> 41.240 $.
  2018-2023 brachte der Filter keine höhere Summe (+350 -> +313 R), nur weniger Rückgang (29 -> 15 R).

Trend = Eröffnung über/unter dem Durchschnitt der letzten 20 Schlusskurse (nur Vortage).
Die Skripte erwarten be/ (= ../nq_breakeven, mit tage.pkl) und opt/ (= ../nq_payout_max) als Nachbarordner.

runden.py: Kontrakte runden. Combine auf die nächste ganze Zahl: 2026 im Schnitt 500 statt 419 $ Risiko, größtes 649 $.
Ergebnis fast gleich (Leiter 2024-26, Mitte 41.240 -> 41.701 $). Express bleibt abgerundet.
