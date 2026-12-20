"""Live-Loop. Läuft einmal pro geschlossenem 1m-Bar.

Start (Papierhandel, Standard):
    python -m scalper.bot --exchange binanceusdm
Echtgeld (erst nach Papierphase!):
    EX_KEY=... EX_SECRET=... python -m scalper.bot --exchange <id> --live
"""
import argparse
import logging
import os
import time

import pandas as pd

from .config import Config
from .exchange import CcxtExchange, PaperExchange
from .risk import RiskGuard, position_size
from .strategy import compute_signals

log = logging.getLogger("scalper")


class Bot:
    def __init__(self, ex, cfg: Config):
        self.ex, self.cfg = ex, cfg
        self.guard = RiskGuard(cfg.risk)
        self.entry_time = None
        self.last_bar = None
        self.last_pos = 0.0

    def step(self):
        s, sym = self.cfg.strategy, self.cfg.symbol
        df = self.ex.fetch_ohlcv(sym, s.timeframe, limit=s.ema_trend * 3)
        df = df.iloc[:-1]                         # letzten (noch offenen) Bar verwerfen
        bar_time = df.index[-1]
        if bar_time == self.last_bar:
            return
        self.last_bar = bar_time

        equity = self.ex.equity()
        self.guard.new_bar(bar_time, equity)
        pos = self.ex.position(sym)

        # Position wurde von der Börse (SL/TP) geschlossen
        if self.last_pos and not pos:
            self.guard.on_trade_closed(equity - self._eq_at_entry)
            log.info("Trade geschlossen | PnL %.2f | Equity %.2f", equity - self._eq_at_entry, equity)
            self.ex.cancel_all(sym)
            self.entry_time = None

        if pos:
            held = (bar_time - self.entry_time) / pd.Timedelta(s.timeframe.replace("m", "min")) if self.entry_time else 0
            if held >= s.max_bars_in_trade or self.guard.halted:
                self.ex.cancel_all(sym)
                self.ex.market_order(sym, "sell" if pos > 0 else "buy", abs(pos), reduce_only=True)
                log.info("Zeit-/Halt-Exit")
                pos = 0.0
                self.guard.on_trade_closed(self.ex.equity() - self._eq_at_entry)
                self.entry_time = None
            self.last_pos = pos
            return

        sig = int(compute_signals(df, s)["signal"].iloc[-1])
        if sig and self.guard.can_trade(equity):
            row = compute_signals(df, s).iloc[-1]
            side = "buy" if sig == 1 else "sell"
            ref = float(row.close)
            sl_ref = ref - sig * s.sl_atr * row.atr
            qty = position_size(equity, ref, sl_ref, self.cfg.risk)
            if qty > 0:
                self._eq_at_entry = equity
                fill = self.ex.market_order(sym, side, qty)
                sl = fill - sig * s.sl_atr * row.atr
                tp = fill + sig * s.tp_atr * row.atr
                self.ex.bracket(sym, side, qty, sl, tp)  # Stop liegt sofort auf der Börse
                self.entry_time = bar_time
                pos = qty * sig
                log.info("%s %.4f @ %.1f | SL %.1f | TP %.1f", side.upper(), qty, fill, sl, tp)
        self.last_pos = pos

    def run(self):
        while True:
            try:
                self.step()
            except Exception:                       # Netzwerkfehler etc. nicht crashen lassen
                log.exception("Fehler im Loop")
            if self.guard.halted:
                log.error("Risk-Guard: %s", self.guard.reasons[-1])
            time.sleep(max(1.0, 60 - time.time() % 60 + 2))   # 2 s nach Bar-Schluss


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--exchange", required=True, help="ccxt-ID der Börse (oder eigener Adapter)")
    p.add_argument("--symbol", default=Config.symbol)
    p.add_argument("--live", action="store_true", help="ECHTGELD. Ohne Flag: Papierhandel")
    p.add_argument("--testnet", action="store_true", help="Testnet der Börse (eigene Testnet-API-Keys)")
    p.add_argument("--demo", action="store_true", help="Demo-Trading-Konto der Börse (z. B. Bybit Demo)")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler("bot.log")])

    cfg = Config(symbol=a.symbol)
    real = CcxtExchange(a.exchange, os.getenv("EX_KEY", ""), os.getenv("EX_SECRET", ""), testnet=a.testnet, demo=a.demo)
    ex = real if (a.live or a.testnet or a.demo) else PaperExchange(real, cfg.risk.equity, cfg.costs.taker_fee)
    log.info("Start | %s | %s", "LIVE" if a.live else "TESTNET" if a.testnet else "DEMO" if a.demo else "PAPER", cfg.symbol)
    Bot(ex, cfg).run()


if __name__ == "__main__":
    main()
