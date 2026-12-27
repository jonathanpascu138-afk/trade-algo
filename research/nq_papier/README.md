# Papier-Handel ab 28.12.2026

papier.py liest US100-Minutenkurse aus dem Capital.com-Demo-Konto (nur Lesen, keine Orders) und rechnet alles seit dem Start neu.
Plan fest: Rauschzone (nur in Richtung des 20-Tage-Durchschnitts, siehe ../nq_edge) + Volatilität, RR 4, Break-even ab 1,5 R, spätestens 16 Uhr New York raus, 2 Punkte Kosten.
50K: 500/350 $ Risiko, Payout ab 2.000 $. 150K: 1.300/800 $, Payout ab 4.500 $ (aus ../nq_payout_max, umgestellt am 27.12.2026 vor dem ersten Handelstag). Kontrakte: Combine auf die nächste ganze Zahl, Express abgerundet (../nq_edge/runden.py). Kontoleiter wie in ../nq_leiter. Regeln während des Tests nicht ändern.

    python3 papier.py papier.json

Braucht numpy, pandas, requests und CAPITAL_EMAIL, CAPITAL_PASSWORT in der Umgebung. Halbe Handelstage zählen nicht, wie im Test.
Geprüft: 2024-26 ergibt mit Filter dieselben 654 Trades und +140 R wie ../nq_edge/haerte.py. test_papier.py: 300 Verläufe gegen leiter.c, 0 Abweichungen.

marken.py: Marken für den nächsten Handelstag (Terminal). Probe gegen alle Test-Trades 2024-26: 1.375 Prüfungen, 0 Fehler.
bild.py: Chart-Daten je Trade. seite/: Skripte der Reiter "Terminal" und "Trades" auf der Seite "NQ-Quants und Hedgefonds".
