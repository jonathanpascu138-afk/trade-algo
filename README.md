# Quant-Büro

Ein 3D-Büro mit 21 kleinen Figuren, die an der Kryptobörse handeln. 15 davon sind Händler mit eigener
Strategie, dazu kommen Chef, Risikomanagerin, Orderdesk, Datenpfleger, der BTC-Scalper als Praktikant und
eine Azubi, die noch auf Optionsdaten wartet. Die Seite zeigt nur das
Demo-Konto: Kontostand, Positionen, Orders und wer hinter jeder Wette steht. Ein Klick auf eine Figur zeigt ihre Wetten
mit Begründung und ihre Regeln.

Die Kurse sind echt (Binance-Perpetuals, stündlich, ab 2020), das Geld ist Spielgeld. Gehandelt wird
auf einem Demo-Konto bei Capital.com (`quantoffice/broker.py`). Die Datei `office/quant-buero.html` zeigt das Büro ohne dessen Kontostand.

## Ergebnis (Fassung 3)
Am 22. Dezember 2026 bekamen die acht Händler neue Regeln, die 2026 im Minus lagen. Zwei davon blieben im Minus und wurden ersetzt.

| | 2022 bis 2025 | Januar bis November 2026 |
|---|---|---|
| Gewinn | +43,4 % pro Jahr | **+43,3 %** (Fassung 2: +17,6 %, Bitcoin: −32,0 %) |
| Sharpe | 1,79 | 1,94 |
| Größter Rückgang | −17,6 % | −9,4 % |

Alle 15 Händler sind für sich im Plus, nach Gebühren: über 2022 bis November 2026 und auch 2026 allein. Das gilt auch bei
50 % höheren Gebühren. Ada und Zita liegen 2026 nur knapp darüber. (Gustav und Dora handeln erst seit 2023, vorher gab es ihre Daten nicht.)

> **Kein Beweis für einen Vorteil.** 2026 ist keine unberührte Prüfung mehr: Wer dort im Minus lag, wurde geändert oder
> ersetzt. Dass jetzt alle im Plus stehen, ist also zum Teil Auswahl. Sauber testen lässt sich Fassung 3 erst mit neuen
> Kursen, und dafür braucht es viele Monate. In den ersten 22 Dezembertagen lag sie mit +1,5 % leicht hinter
> Fassung 2 (+1,9 %).
> Nicht mit echtem Geld nachhandeln.

So lief die Auswahl:
1. 38 Ideen, geprüft nur mit Kursen bis Ende 2025. Danach standen acht neue Regeln und eine feste Ersatzliste fest.
2. Eine Prüfung auf Januar bis November 2026. Bestanden haben Kenji, Romy, Carla, Nils, Viktor und Ada. Theo (−6,6 %) und Noah (−1,7 %) nicht.
3. Die Ersatzliste der Reihe nach: Zins und Käufer (+23,4 %, jetzt Pia), Bitcoin mit Zins-Filter (−15,4 %, verworfen),
   Käufer ohne Kursanstieg (+11,8 %, jetzt Jonas). Insgesamt elf Versuche auf 2026.

Der Dezember 2026 spielte bei Regeln und Prüfung keine Rolle. Nur dass Nils überhaupt auf die Liste kam, lag am Dezember.

Mehrere neue Regeln nutzen dieselbe Messung wie Olga, den Anteil der eiligen Käufer. Verliert die ihre Wirkung, trifft
es mehrere Händler gleichzeitig. Der Chef gibt Händlern, die sich ähneln, deshalb weniger Budget.

Fassung 2 (Methode `f558278`) und Fassung 1 (Methode `70ee07f`, Büro `f61a8a5`) liegen in der Versionsgeschichte.

## Läuft alle vier Stunden von allein
`python -m quantoffice.hourly` holt die neuen Kurse, lässt alle Varianten weiterüben und baut die Seite nach
`office/live/`. Das dauert drei bis vier Minuten, auch auf einem frischen Rechner: Die Historie bis November 2026 liegt
gepackt in `quantoffice/history/`. An den Regeln ändert sich nichts, deshalb sind alle Tage ab dem 1. Dezember 2026
ein sauberer Test. Er steht in der Zeile „FERTIG“ des Laufs. Die Seite zeigt ihn nicht, nur das Demo-Konto.

Das Paket ist eingefroren, damit jeder Lauf dieselbe Vergangenheit trifft. Binance schreibt sein Archiv nämlich nachträglich
um, im Dezember 2026 zum Beispiel die Daten zur Positionierung. An den Tagen nach dem Paket kann so eine Korrektur den
Kontostand noch verschieben, bei einer Probe um höchstens 0,2 %.

Die neuesten Stunden (höchstens anderthalb Tage) sind vorläufig. Binance legt die Kurse der Perps erst am nächsten Vormittag ins
Archiv, bis dahin schreibt `live.py` sie mit Live-Kursen vom Kassamarkt fort. Für zwölf der 40 Coins gibt es dort im Dezember
2026 keinen passenden Kurs, der letzte bleibt dann stehen. Probe über 37 Stunden: Brücke +410 $, mit den echten Kursen
+901 $. Funding steht erst nach Monatsende im Archiv und wird bis dahin nach Binances Formel ausgerechnet.

Die Dateien `office/data.json` und `office/quant-buero.html` hier im Projekt sind der Stand vom 22. Dezember 2026.

## So lernt das Team
1. Jeder Händler hat 24 bis 108 Varianten seiner Regeln, zusammen 649.
2. Alle drei Monate handelt die Hälfte weiter, die im letzten Jahr besser war. Die andere übt.
3. Am Monatsersten bekommt Budget, wessen Varianten im Schnitt seit dem ersten Übungstag Geld verdient haben.
   Alle anderen sitzen auf der Ersatzbank.
4. Die Risikomanagerin verkleinert ab 8 % Rückgang alle Positionen, bei 20 % bleibt ein Drittel.

Gerechnet wird mit Gebühren, Aufschlag für den Preisunterschied und Funding. Gehandelt werden dürfen die 40
Coins, die in den 30 Tagen vor Monatsbeginn am meisten gehandelt wurden, auch solche, die später verschwanden.

## Aufbau
| Datei | Inhalt |
|---|---|
| `quantoffice/data.py` | lädt Kurse, Funding und Stimmungsdaten von Binance, S&P 500 und VIX von der Cboe |
| `quantoffice/universe.py`, `panel.py` | welche Coins wann handelbar waren, alles als eine große Tabelle |
| `quantoffice/signals.py`, `workers.py` | die 15 Strategien mit ihren Varianten |
| `quantoffice/engine.py` | Simulation mit Kosten, ohne Blick in die Zukunft |
| `quantoffice/training.py`, `boss.py`, `account.py` | Training, Budgets, gemeinsames Konto mit Bremse |
| `quantoffice/ledger.py`, `texts.py`, `export.py` | Trades mit Begründung, Ausgabe nach `office/data.json` |
| `quantoffice/hourly.py`, `live.py` | der automatische Lauf (alle vier Stunden) und die Live-Kurse |
| `quantoffice/pack.py`, `history/` | die gepackte Kurshistorie |
| `quantoffice/web/`, `page.py` | das 3D-Büro und der Bau der Einzeldatei |

## Neu berechnen
```bash
pip install -r requirements.txt
python -m quantoffice.data      # auch der laufende Monat, Tag für Tag; rund 1,5 GB laden, etwa 25 Minuten
python -m quantoffice.panel
python -m quantoffice.export    # Training und Prüfung, ein paar Minuten
python -m quantoffice.page      # baut office/quant-buero.html
```

---

# GEX-Wall-Algo für NQ-Futures (neu)

Legt Limit-Orders an die Gamma-Exposure-Walls: **Short an der Call Wall, Long an der Put Wall**,
jeweils mit Stop hinter der Wall und Ziel als Vielfaches des Risikos. Bisher gibt es nur den
**Backtest**. Die Live-Anbindung an Topstep (ProjectX) und MyFundedFutures folgt, wenn der Backtest
überzeugt.

| Datei | Inhalt |
|---|---|
| `gexalgo/gex.py` | GEX pro Strike aus der Optionskette, Call Wall, Put Wall, Zero Gamma |
| `gexalgo/cboe.py` | holt die NDX-Kette von Cboe (kostenlos, 15 Min verzögert), speichert Kette und Walls |
| `gexalgo/rebuild_levels.py` | berechnet Walls aus gespeicherten Ketten neu |
| `gexalgo/data.py` | lädt NQ-1m-Kerzen und Level-CSV, rechnet NDX-Walls in NQ-Preise um (Basis) |
| `gexalgo/backtest.py` | Bar-für-Bar-Simulation, Prop-Regeln (Tagesverlust, Trailing-Drawdown, Eval-Ziel) |
| `gexalgo/run_backtest.py` | Kommandozeile, Parameter-Raster |
| `gexalgo/config.py` | alle Einstellungen (Offset, Stop, R, Uhrzeiten, NQ/MNQ, Prop-Konto) |

### 1. Daten besorgen
**NQ-Kerzen:** 1-Minuten-CSV aus TopstepX, NinjaTrader, Tradovate o. Ä. exportieren. Gebraucht werden
eine Zeitspalte (`time`/`datetime`/`timestamp` oder `date`+`time`) und `open,high,low,close`.
Zeiten ohne Zeitzone gelten als New York, ansonsten `--tz` setzen (z. B. `--tz America/Chicago`).

**GEX-Level:** Historische GEX-Daten gibt es nicht kostenlos. Deshalb sammelt das Repo sie selbst,
einmal pro Handelstag nach Börsenschluss:

- `data/gex/levels.csv`: Call Wall, Put Wall, Zero Gamma, NDX-Spot (das liest der Backtest)
- `data/gex/chains/JJJJ-MM-TT.csv.gz`: Kette pro Strike (Gamma, OI, IV). Damit lassen sich die Walls
  später mit anderen Einstellungen neu berechnen:
  `python -m gexalgo.rebuild_levels --max-dte 7 --out data/gex/levels_dte7.csv`

*Automatisch über GitHub Actions* (`.github/workflows/gex-collect.yml`): läuft Mo–Fr um 21:35 UTC, ohne
deinen PC. Die Datei muss dafür auf dem Standard-Branch des Repos liegen. Ob es klappt, siehst du im Tab
**Actions**. Dort lässt sich der Job über "Run workflow" auch von Hand starten.

*Alternativ lokal*, z. B. über die Windows-Aufgabenplanung täglich um 22:45 (deutsche Zeit):
```bash
python -m gexalgo.cboe
```
Sind die Walls von einem Anbieter und schon in NQ-Preisen, `--levels-in nq` angeben.

### 2. Backtest
```bash
python -m gexalgo.run_backtest --demo                     # Probelauf mit künstlichen Daten
python -m gexalgo.run_backtest --bars data/nq_1m.csv          # Level: data/gex/levels.csv
python -m gexalgo.run_backtest --bars ... --levels ... --micro --stop 20 --rr 1.5
python -m gexalgo.run_backtest --bars ... --levels ... --grid   # Parameter-Raster
```
Die Trades landen in `data/gex_trades.csv`.

**Backtest-Regeln:** Pro Tag gelten nur Walls, die vor 09:30 ET bekannt waren. Fill erst, wenn der Kurs
das Limit um 1 Tick durchhandelt. Kommt der Kurs schon von jenseits des Limits, wird nicht gefüllt.
In der Fill-Kerze zählt nur der Stop. Treffen Stop und Ziel dieselbe Kerze, gewinnt der Stop.
1 Tick Slippage auf Stops. Flat um 15:55 ET. Nach einem Stop-Out ist die Wall für den Tag erledigt.

**Vorsicht beim Raster:** Auf reinen Zufallsdaten zeigt das beste Raster-Ergebnis schon Profit-Faktor 1,7,
obwohl es dort keinen Edge gibt. Parameter auf einem Zeitraum wählen und auf einem anderen prüfen.

---

# BTC-Perpetual Scalper

Trend-Pullback-Scalper für BTC-Perpetuals mit Backtester, Prop-Risikoregeln und Live-/Papier-Bot.

> **Status: NICHT profitabel. Nicht mit echtem Geld laufen lassen.**
> Getestet auf 17 Monaten echten Binance-BTCUSDT-Perp-1m-Daten (07/2025–11/2026),
> getrennt in In-Sample (60 %) und Out-of-Sample (40 %). Ergebnis unten.

## Aufbau
| Datei | Inhalt |
|---|---|
| `scalper/strategy.py` | Signale: EMA200 + VWAP Trendfilter, RSI-Pullback, Momentum-Dreh, ATR-Volatilitätsfilter, Session-Filter |
| `scalper/risk.py` | Positionsgröße (0,25 % Risiko/Trade, Hebel-Deckel), Tagesverlust-Limit 2 %, Max-DD 6 %, Trade-Limit, Cooldown |
| `scalper/backtest.py` | Bar-für-Bar-Simulation, Gebühren + Slippage, kein Look-Ahead, Stop vor Ziel bei Doppel-Treffer |
| `scalper/exchange.py` | Adapter: `PaperExchange` (Standard) und `CcxtExchange`; für West Markets eigene Klasse mit denselben Methoden |
| `scalper/bot.py` | Live-Loop, 1× pro geschlossenem Bar, Stop/Ziel liegen direkt auf der Börse |
| `scalper/data.py` | Download historischer 1m-Kerzen |
| `scalper/research_grid.py` | Raster über Timeframes, Gebühren, SL/TP |

## Nutzung
```bash
pip install -r requirements.txt
pytest -q
python -m scalper.run_backtest BTCUSDT 2026-01 2026-02 2026-03 2026-04 2026-05
python -m scalper.bot --exchange binanceusdm            # Papierhandel
```

## Ergebnisse (ohne Risk-Stops, damit alle Trades gezählt werden)
Profit-Faktor (PF > 1 = profitabel), IS / OOS:

| Timeframe | Gebühr/Seite | bestes SL/TP | PF IS | PF OOS | Rendite OOS |
|---|---|---|---|---|---|
| 1m | 0 % | 1,0 / 3,0 ATR | 1,10 | 1,03 | +2,7 % |
| 1m | 0,02 % | 1,0 / 3,0 ATR | 0,62 | 0,57 | −47 % |
| 1m | 0,05 % | 1,5 / 2,5 ATR | 0,31 | 0,30 | −65 % |
| 5m | 0 % | 2,0 / 2,0 ATR | 1,09 | 1,15 | +2,7 % |
| 5m | 0,02 % | 2,0 / 2,0 ATR | 0,86 | 0,86 | −3,0 % |
| 15m | 0 % | alle | < 1 | < 1 | negativ |

Mit Standard-Einstellungen (1m, 0,05 % Taker) stoppt der Risk-Guard das Konto in beiden Perioden
nach ~2 Wochen bei −6 %.

**Fazit:** Vor Gebühren liegt der Edge bei etwa null. Auf 1m beträgt der Stop-Abstand rund 0,1–0,15 %,
die Kosten pro Round-Trip 0,05–0,12 %. Die Gebühren fressen also 50–80 % des Risikos jedes Trades.
Ein Scalper auf BTC funktioniert nur mit einem echten Vorteil bei Ausführung oder Kosten
(Maker-Rebates, Orderbuch-Daten, Latenz). Candlestick-Indikatoren allein reichen dafür nicht.

## Automatisch auf einem Server betreiben (Demo)
Auf einem Ubuntu-Server als root:
```bash
git clone -b claude/dreamy-cori-i17vm5 https://github.com/jonathanpascu138-afk/trade-algo.git /opt/trade-algo
bash /opt/trade-algo/deploy/setup_server.sh
```
Das Skript fragt nach Demo-API-Key und Secret und richtet einen systemd-Dienst ein
(Start beim Booten, Neustart bei Absturz).

| Befehl | Zweck |
|---|---|
| `systemctl status trade-algo` | läuft der Bot? |
| `journalctl -u trade-algo -f` | Live-Log |
| `systemctl stop trade-algo` | Bot anhalten |
| `cd /opt/trade-algo && sudo -u trader git pull && systemctl restart trade-algo` | Update einspielen |
