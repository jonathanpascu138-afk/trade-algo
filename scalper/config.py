from dataclasses import dataclass, field


@dataclass
class StrategyConfig:
    timeframe: str = "1m"
    ema_fast: int = 9
    ema_slow: int = 21
    ema_trend: int = 200          # Trendfilter: nur in Trendrichtung handeln
    rsi_len: int = 7
    rsi_long_max: float = 35.0    # Pullback im Aufwärtstrend
    rsi_short_min: float = 65.0   # Pullback im Abwärtstrend
    atr_len: int = 14
    sl_atr: float = 1.5           # Stop-Loss = 1.5 x ATR
    tp_atr: float = 2.5           # Take-Profit = 2.5 x ATR
    min_atr_pct: float = 0.0008   # zu ruhiger Markt -> Gebühren fressen den Edge
    max_atr_pct: float = 0.006    # zu wilder Markt -> kein Scalping
    max_bars_in_trade: int = 30   # Zeit-Stop
    session_hours_utc: tuple = tuple(range(7, 21))  # EU + US Session


@dataclass
class RiskConfig:
    equity: float = 10_000.0
    risk_per_trade: float = 0.0025      # 0.25 % Konto pro Trade
    max_leverage: float = 5.0
    daily_loss_limit: float = 0.02      # 2 % Tagesverlust -> Stopp für den Tag
    max_drawdown: float = 0.06          # 6 % vom Hoch -> Bot stoppt komplett
    max_trades_per_day: int = 20
    cooldown_bars_after_loss: int = 5


@dataclass
class CostConfig:
    taker_fee: float = 0.0005     # 0.05 % pro Seite (an West Markets anpassen!)
    maker_fee: float = 0.0002
    slippage: float = 0.0001      # 0.01 % pro Fill


@dataclass
class Config:
    symbol: str = "BTC/USDT:USDT"
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    costs: CostConfig = field(default_factory=CostConfig)
