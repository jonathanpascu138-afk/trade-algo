# GEX-Wall-Algo für NQ-Futures (neu)

Legt Limit-Orders an die Gamma-Exposure-Walls: **Short an der Call Wall, Long an der Put Wall**,
jeweils mit Stop hinter der Wall und Ziel als Vielfaches des Risikos. Bisher gibt es nur den
**Backtest**. Die Live-Anbindung an Topstep (ProjectX) und MyFundedFutures folgt, wenn der Backtest
überzeugt.

| Datei | Inhalt |
|---|---|
| `gexalgo/gex.py` | GEX pro Strike aus der Optionskette, Call Wall, Put Wall, Zero Gamma |
| `gexalgo/cboe.py` | holt die NDX-Kette von Cboe (kostenlos, 15 Min verzögert), speichert Kette und Walls |
| `gexalgo/tv_levels.py` | Level-Zeilen für den TradingView-Indikator |
| `tradingview/gex_walls.pine` | TradingView-Indikator für Call/Put Wall |
| `gexalgo/from_csv.py` | Walls aus der von Hand geladenen Cboe-CSV berechnen |
| `gexalgo/rebuild_levels.py` | berechnet Walls aus gespeicherten Ketten neu |
| `gexalgo/data.py` | lädt NQ-1m-Kerzen und Level-CSV, rechnet NDX-Walls in NQ-Preise um (Basis) |
| `gexalgo/backtest.py` | Bar-für-Bar-Simulation, Prop-Regeln (Tagesverlust, Trailing-Drawdown, Eval-Ziel) |
| `gexalgo/run_backtest.py` | Kommandozeile, Parameter-Raster |
| `gexalgo/config.py` | alle Einstellungen (Offset, Stop, R, Uhrzeiten, NQ/MNQ, Prop-Konto) |

### 1. Daten besorgen
**NQ-Kerzen:** 1-Minuten-CSV aus TopstepX, NinjaTrader, Tradovate o. Ä. exportieren. Gebraucht werden
eine Zeitspalte (`time`/`datetime`/`timestamp` oder `date`+`time`) und `open,high,low,close`.
Zeiten ohne Zeitzone gelten als New York, ansonsten `--tz` setzen (z. B. `--tz America/Chicago`).

**GEX-Level (Weg A, gratis, offizielle Cboe-Daten):** Cboe blockt den automatischen Abruf (HTTP 403),
die CSV-Datei von der Webseite geht aber. Einmal pro Handelstag nach 16:15 ET (22:15 deutsche Zeit):
1. Im Browser https://www.cboe.com/delayed_quotes/ndx/quote_table öffnen, Options Range = All,
   Expiration = All, dann "Download CSV".
2. Im Terminal: `cd ~/trade-algo && .venv/bin/python -m gexalgo.from_csv`
   Das nimmt die neueste Cboe-Datei aus `~/Downloads`, zeigt die Walls für verschiedene Verfallsfenster,
   speichert sie in `data/gex/levels.csv` und gibt die Zeile für TradingView aus.

Der automatische Abruf (`python -m gexalgo.cboe`) ist unten noch beschrieben, funktioniert aber zurzeit nicht.

**Hintergrund:** Historische GEX-Daten gibt es nicht kostenlos. Deshalb sammelt das Repo sie selbst,
einmal pro Handelstag nach Börsenschluss:

- `data/gex/levels.csv`: Call Wall, Put Wall, Zero Gamma, NDX-Spot (das liest der Backtest)
- `data/gex/chains/JJJJ-MM-TT.csv.gz`: Kette pro Strike (Gamma, OI, IV). Damit lassen sich die Walls
  später mit anderen Einstellungen neu berechnen:
  `python -m gexalgo.rebuild_levels --max-dte 7 --out data/gex/levels_dte7.csv`

*Auf dem Mac (ein Befehl im Terminal):*
```bash
curl -fsSL https://raw.githubusercontent.com/jonathanpascu138-afk/trade-algo/claude/pensive-sagan-ftlljh/deploy/gex_setup_mac.sh | bash
```
Holt das Repo nach `~/trade-algo`, legt die Python-Umgebung an, richtet die tägliche Aufgabe ein
(Mo–Fr 22:45, launchd) und testet einmal. Fehlt die GitHub-Anmeldung, erklärt das Skript, was zu tun ist.

*Auf einem Windows-PC:* Cboe blockt Cloud-Server (HTTP 403), von einem normalen PC aus funktioniert
der Abruf. Unter Windows richtet dieser Befehl im Repo-Ordner die tägliche Aufgabe ein (Mo–Fr 22:45 Uhr):
```bash
powershell -ExecutionPolicy Bypass -File deploy\gex_task_windows.ps1
```
Die Aufgabe sammelt und lädt die Daten in den Branch `gex-data` hoch. Die Daten selbst liegen im Ordner
`trade-algo-gexdata` neben dem Repo. Einmal von Hand testen:
`powershell -ExecutionPolicy Bypass -File deploy\gex_collect_push.ps1 -Force`. Log: `data/gex_collect.log`.
Voraussetzung: `git push` funktioniert auf dem PC, du bist also bei GitHub angemeldet.

**Tägliche Claude-Nachricht:** Mo–Fr um 23:31 Uhr liest eine geplante Claude-Aufgabe den Branch `gex-data`
und schickt eine Push-Nachricht mit Call Wall, Put Wall, Zero Gamma, Änderung zum Vortag und der Zeile
für TradingView.

Der GitHub-Actions-Workflow (`.github/workflows/gex-collect.yml`) bleibt im Repo, scheitert aber zurzeit an
der Cboe-Sperre.

Sind die Walls von einem Anbieter und schon in NQ-Preisen, `--levels-in nq` angeben.

### TradingView-Indikator
`tradingview/gex_walls.pine` zeichnet Call Wall (rot), Put Wall (grün), Zero Gamma (orange) und die
Einstiegs-/Stop-Zonen des Algos in den NQ- oder MNQ-Chart. Mit Alarmen, wenn der Kurs eine Zone erreicht.

1. In TradingView den **Pine Editor** öffnen, den Inhalt der Datei einfügen, **Zum Chart hinzufügen**.
2. Nach dem täglichen Sammeln steht in der Ausgabe eine Zeile wie `2026-12-21,21650,20900,21200`.
   In den Einstellungen des Indikators ins Feld **Levels** einfügen (mehrere Tage mit `;` trennen).
   Alle gesammelten Tage auf einmal: `python -m gexalgo.tv_levels`
3. Die Walls sind NDX-Strikes. Der Indikator rechnet sie über den NDX-Kurs selbst in NQ-Preise um.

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
