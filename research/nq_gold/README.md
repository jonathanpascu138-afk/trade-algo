# Nasdaq und Gold, Lauf vom 27.12.2026

Kurse von Capital.com (CFD, keine Futures), Nasdaq 2018-2023 von Dukascopy. Minutenkurse Gold erst ab 2024.

- Nachbau der drei alten Strategien gegen die Büro-Liste Dezember 2026: 4,22/4,15, -7,55/-7,56, -2,38/-2,46 R (abgleich.py).
- Nasdaq 2024 bis Nov 2026: Rauschzone +72 R (t 1,82), Ausbruch +31 (0,94), Volatilität +53 (1,72). Gold: alle drei im Minus.
- 888 neue Regeln (Tag, Stunde): nur "Nasdaq immer long" über der Hürde, danach t 1,04. Gold-Trend auf Tagesbasis t 2,8 über alles,
  aber unter der Hürde und über Nacht. Haltezins ist geschätzt.
- Gold-Scalps 1488 Regeln, Nasdaq-Scalps 1452 auf Capital: 0 über der Hürde.
- Höchstens 60 Minuten, Rauschzone + Volatilität: 2018-23 t 3,80, 2024-26 t 2,28, seit 2025 t 1,16. Bei 4 Punkten Kosten t 1,46.
  Die 60 Minuten kamen aus der Vorgabe, die Auswahl der zwei Strategien erst nach dem Blick auf die Daten.
  Dezember 2026: +0,9 und -6,1 R. Die Regeln selbst wurden an diesen Jahren entwickelt.
- Korrektur zu ../nq_scalps: Die groben Nachbauten in warum.py zeigten bis 60 Minuten nichts, die genauen Regeln schon.

Gemeinsam genutzt: ../nq_scalps/scalp.py und fonds.py, Kursdateien liegen nicht im Repository.
