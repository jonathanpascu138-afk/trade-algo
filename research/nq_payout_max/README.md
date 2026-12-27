# Konto-Einstellungen für mehr Payouts, Lauf vom 27.12.2026

Trades unverändert (../nq_breakeven, RR 4, Break-even 1,5 R). Geändert: Risiko fest oder als Anteil am Puffer, Payout-Schwelle, Payout-Weg.
8.672 Einstellungen, Auswahl nur auf 2018-2023: höchster Netto-Gewinn mit mindestens 95 % Chance auf einen Payout im ersten Jahr.

Ergebnis: 50K 500/350 $, Payout ab 2.000 $. 150K 1.300/800 $, Payout ab 4.500 $.

Leiter, zwei Jahre, Plan -> Vorschlag:
- 2024-26: 10,1 -> 10,9 Payouts/Jahr, Schnitt 35.014 -> 41.878 $, Mitte 26.373 -> 27.738 $
- seit 2025: 5,1 -> 6,2 Payouts/Jahr, Schnitt 12.196 -> 14.698 $, Mitte 5.518 -> 6.554 $
- eigenes Geld im schlechten Zehntel (2024-26): 2.673 -> 3.958 $

Höheres Express-Risiko (800 $) war nur auf 2018-2023 vorn. Risiko als Anteil am Puffer und der Weg über 3 Tage brachten nichts.
Der Weg über 3 Tage beruht auf Regeln aus Suchergebnissen, nicht auf der Topstep-Seite selbst.

opt.py (Raster, etwa 75 s), leiter2.py, sieger.py erwarten die Ordner be/ (= ../nq_breakeven) und opt/ nebeneinander, dazu tage.pkl.
Bauen: gcc -O3 -march=native -shared -fPIC -o libo.so opt.c
