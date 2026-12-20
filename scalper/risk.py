from dataclasses import dataclass, field

from .config import RiskConfig


def position_size(equity: float, entry: float, stop: float, r: RiskConfig) -> float:
    """Menge in BTC, sodass ein Stop-Treffer genau risk_per_trade kostet (Hebel gedeckelt)."""
    dist = abs(entry - stop)
    if dist <= 0 or entry <= 0:
        return 0.0
    qty = equity * r.risk_per_trade / dist
    max_qty = equity * r.max_leverage / entry
    return max(0.0, min(qty, max_qty))


@dataclass
class RiskGuard:
    """Prop-Firm-Regeln: Tagesverlust, Max-Drawdown, Trade-Limit, Cooldown."""
    cfg: RiskConfig
    peak: float = 0.0
    day: object = None
    day_start_equity: float = 0.0
    trades_today: int = 0
    cooldown: int = 0
    halted: bool = False
    reasons: list = field(default_factory=list)

    def new_bar(self, ts, equity: float):
        d = ts.date()
        if d != self.day:
            self.day, self.day_start_equity, self.trades_today = d, equity, 0
        self.peak = max(self.peak, equity)
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.peak and (self.peak - equity) / self.peak >= self.cfg.max_drawdown and not self.halted:
            self.halted = True
            self.reasons.append(f"{ts}: Max-Drawdown erreicht -> Bot gestoppt")

    def can_trade(self, equity: float) -> bool:
        if self.halted or self.cooldown > 0 or self.trades_today >= self.cfg.max_trades_per_day:
            return False
        return (self.day_start_equity - equity) / self.day_start_equity < self.cfg.daily_loss_limit

    def on_trade_closed(self, pnl: float):
        self.trades_today += 1
        if pnl < 0:
            self.cooldown = self.cfg.cooldown_bars_after_loss
