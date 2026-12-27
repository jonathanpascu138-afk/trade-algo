# NQ-Scalps bis 60 Minuten, Lauf vom 27.12.2026

Minutenkurse Juni 2018 bis 2023 von Dukascopy, 2024 bis November 2026 von Capital.com (CFD). Dezember 2026 bleibt unberührt.
Suche bis 2022, Prüfzeit 2023-2024, Endzeit 2025-2026.

- 1548 Regeln, zweimal gerechnet: Kosten fest 1,5 Punkte, danach im Verhältnis zur Schwankung von 2026.
  Der zweite Lauf kam erst nach dem Blick auf den ersten dazu.
- Über der Zufalls-Hürde: 0 bzw. 1. Diese eine Regel verlor in Prüf- und Endzeit.
- Suche t>2 und Prüfzeit t>1,5: 0. Zusammenhang der t-Werte Suche/Prüfzeit: 0,03.
- 8 Modelle, jährlich nur mit älteren Jahren trainiert: keines in allen Abschnitten gut. Linear, 60 Minuten, 90 %:
  2025-2026 t rund 2,2, davor um null. Bestes von acht, daher nur beobachten.
- zufall.py: auf Zufallskursen ohne Kosten 0,003 R je Trade, der Code erfindet keinen Vorteil.

Ablauf: load.py (../nq_ohne_ict), cap1.py, duka2.py, bau.py, scalp.py, modell.py, warum.py, zufall.py.
Für den zweiten Kostenlauf wurde in handel() `kosten=kosten/41.8*M.atr[i]` gesetzt.
