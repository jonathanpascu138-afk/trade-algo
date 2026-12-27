# NQ-Strategien ohne ICT, Lauf vom 27.12.2026

Kurse: US100 aus dem Capital.com-Demo-Konto (CFD, keine Futures): Tag ab 2010, Stunde ab 2018, 5 Minuten ab 2024.
Alles ab 1.12.2026 ist nicht geladen oder wird abgeschnitten und bleibt als saubere Prüfung.

    python3 load.py   # braucht CAPITAL_EMAIL, CAPITAL_PASSWORT und den Schlüssel der Cloud-Umgebung
    python3 lab.py && python3 top.py && python3 corr.py

1970 Varianten. Keine überschreitet die Zufalls-Hürde (höchstes t von 1000 Würfelläufen, 95 %).
Kosten: 2 Punkte je Hin- und Rückweg. Tagesstrategien: nur der Teil über den Marktanstieg hinaus zählt.

Grenzen: kurze Intraday-Historie (wenig Trennschärfe), einfache Nachbauten der drei laufenden Strategien,
also kein Urteil über diese. Beste Spur: Rücksetzer auf Tageskerzen (RSI, IBS, Bollinger) kaufen,
unter der Hürde, hält über Nacht (bei Topstep nicht erlaubt).
