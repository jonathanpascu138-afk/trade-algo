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
