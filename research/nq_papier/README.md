# Papier-Handel ab 28.12.2026

papier.py liest US100-Minutenkurse aus dem Capital.com-Demo-Konto (nur Lesen, keine Orders) und rechnet alles seit dem Start neu.
Plan fest: Rauschzone (nur in Richtung des 20-Tage-Durchschnitts, siehe ../nq_edge) + Volatilität, RR 4, Break-even ab 1,5 R, spätestens 16 Uhr New York raus, 2 Punkte Kosten.
50K: 500/350 $ Risiko, Payout ab 2.000 $. 150K: 1.300/800 $, Payout ab 4.500 $ (aus ../nq_payout_max, umgestellt am 27.12.2026 vor dem ersten Handelstag). Kontrakte: Combine auf die nächste ganze Zahl, Express abgerundet (../nq_edge/runden.py). Kontoleiter wie in ../nq_leiter. Regeln während des Tests nicht ändern.

    python3 papier.py papier.json

Braucht numpy, pandas, requests und CAPITAL_EMAIL, CAPITAL_PASSWORT in der Umgebung. Halbe Handelstage zählen nicht, wie im Test.
Geprüft: 2024-26 ergibt mit Filter dieselben 654 Trades und +140 R wie ../nq_edge/haerte.py. test_papier.py: 300 Verläufe gegen leiter.c, 0 Abweichungen.

marken.py: Marken für den nächsten Handelstag (Terminal). Probe gegen alle Test-Trades 2024-26: 1.375 Prüfungen, 0 Fehler.
bild.py: Chart-Daten je Trade. seite/: Skripte der Reiter "Terminal" und "Trades" auf der Seite "NQ-Quants und Hedgefonds".

blind.py: Trades entstehen Minute für Minute, der Händler besitzt keine späteren Kurse. Ist in einer Minute unklar, was zuerst kam, zählt der schlechtere Fall.
test_blind.py (Kurse 2024-26): 4.000 Proben mit verfälschter Zukunft, 0 Abweichungen. Dieselben 647 Trades wie vorher, 5 davon schlechter: 122,7 statt 139,7 R, also +0,19 statt +0,22 R je Trade.
Payout-Rechnungen in den anderen Ordnern sind noch mit der alten, etwas besseren Annahme gerechnet.
