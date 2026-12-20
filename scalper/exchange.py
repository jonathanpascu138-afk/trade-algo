"""Börsen-Adapter.

Die API von West Markets kenne ich nicht. Deshalb gibt es eine schmale
Schnittstelle (Exchange) mit zwei Implementierungen:
  - PaperExchange: simuliert Fills lokal (Standard, kein Geld im Risiko)
  - CcxtExchange: für jede Börse, die ccxt unterstützt
Bietet West Markets eine eigene REST-API an, schreibt man nur eine dritte
Klasse mit denselben 5 Methoden.
"""
from abc import ABC, abstractmethod

import pandas as pd


class Exchange(ABC):
    @abstractmethod
    def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> pd.DataFrame: ...
    @abstractmethod
    def equity(self) -> float: ...
    @abstractmethod
    def position(self, symbol: str) -> float: ...           # +long / -short, in BTC
    @abstractmethod
    def market_order(self, symbol: str, side: str, qty: float, reduce_only: bool = False) -> float: ...  # gibt Fill-Preis zurück
    @abstractmethod
    def bracket(self, symbol: str, side: str, qty: float, sl: float, tp: float) -> None: ...  # Stop + Ziel auf der Börse
    def cancel_all(self, symbol: str) -> None: ...


def _to_df(rows) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("ts"), unit="ms", utc=True)
    return df.astype(float)


class CcxtExchange(Exchange):
    def __init__(self, exchange_id: str, api_key: str, secret: str, testnet: bool = False, demo: bool = False, **extra):
        import ccxt
        self.x = getattr(ccxt, exchange_id)({"apiKey": api_key, "secret": secret, "enableRateLimit": True,
                                             "options": {"defaultType": "swap"}, **extra})
        if testnet:
            self.x.set_sandbox_mode(True)
        if demo:                      # z. B. Bybit/Binance "Demo Trading"
            self.x.enable_demo_trading(True)
        self.x.load_markets()

    def fetch_ohlcv(self, symbol, timeframe, limit):
        return _to_df(self.x.fetch_ohlcv(symbol, timeframe, limit=limit))

    def equity(self):
        b = self.x.fetch_balance()
        return float(b["total"].get("USDT") or b["total"].get("USDC") or 0)

    def position(self, symbol):
        for p in self.x.fetch_positions([symbol]):
            amt = float(p.get("contracts") or 0) * float(p.get("contractSize") or 1)
            if amt:
                return amt if p.get("side") == "long" else -amt
        return 0.0

    def market_order(self, symbol, side, qty, reduce_only=False):
        qty = float(self.x.amount_to_precision(symbol, qty))
        o = self.x.create_order(symbol, "market", side, qty, params={"reduceOnly": reduce_only})
        return float(o.get("average") or o.get("price") or self.x.fetch_ticker(symbol)["last"])

    def bracket(self, symbol, side, qty, sl, tp):
        close = "sell" if side == "buy" else "buy"
        qty = float(self.x.amount_to_precision(symbol, qty))
        # ccxt-Standard-Parameter, funktionieren u. a. bei Bybit, Binance, OKX, Bitget
        self.x.create_order(symbol, "market", close, qty, None,
                            {"reduceOnly": True, "stopLossPrice": float(self.x.price_to_precision(symbol, sl))})
        self.x.create_order(symbol, "market", close, qty, None,
                            {"reduceOnly": True, "takeProfitPrice": float(self.x.price_to_precision(symbol, tp))})

    def cancel_all(self, symbol):
        self.x.cancel_all_orders(symbol)


class PaperExchange(Exchange):
    """Papierhandel: echte Kurse aus einer Datenquelle, simulierte Fills."""

    def __init__(self, data_source: Exchange | None, equity: float, fee: float = 0.0005):
        self.src, self._eq, self.fee = data_source, equity, fee
        self.pos, self.entry, self.sl, self.tp, self.last = 0.0, 0.0, None, None, None

    def fetch_ohlcv(self, symbol, timeframe, limit):
        df = self.src.fetch_ohlcv(symbol, timeframe, limit)
        self._check_brackets(df.iloc[-1])
        self.last = float(df["close"].iloc[-1])
        return df

    def _check_brackets(self, bar):
        if not self.pos:
            return
        long = self.pos > 0
        if self.sl is not None and ((long and bar.low <= self.sl) or (not long and bar.high >= self.sl)):
            self._close(self.sl)
        elif self.tp is not None and ((long and bar.high >= self.tp) or (not long and bar.low <= self.tp)):
            self._close(self.tp)

    def _close(self, px):
        self._eq += self.pos * (px - self.entry) - self.fee * abs(self.pos) * (px + self.entry)
        self.pos, self.sl, self.tp = 0.0, None, None

    def equity(self):
        return self._eq

    def position(self, symbol):
        return self.pos

    def market_order(self, symbol, side, qty, reduce_only=False):
        px = self.last
        if reduce_only:
            self._close(px)
        else:
            self.pos, self.entry = (qty if side == "buy" else -qty), px
        return px

    def bracket(self, symbol, side, qty, sl, tp):
        self.sl, self.tp = sl, tp

    def cancel_all(self, symbol):
        self.sl = self.tp = None
