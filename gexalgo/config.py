from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Instrument:
    symbol: str = "NQ"
    point_value: float = 20.0      # NQ = 20 $ pro Punkt, MNQ = 2 $
    tick_size: float = 0.25
    commission_rt: float = 4.00    # $ pro Kontrakt Round-Trip (an deine Firma anpassen)


MNQ = Instrument(symbol="MNQ", point_value=2.0, tick_size=0.25, commission_rt=1.50)


@dataclass
class StrategyConfig:
    # Einstieg: Limit-Order so viele Punkte VOR der Wall (Front-Running der Wall)
    entry_offset: float = 5.0
    # Stop: so viele Punkte HINTER der Wall
    stop_beyond: float = 15.0
    # Ziel als Vielfaches des Risikos (R). 0 = stattdessen target_points nutzen
    rr: float = 2.0
    target_points: float = 0.0
    # Fill-Regel: Kurs muss Limit um so viele Ticks durchhandeln (0 = Berührung reicht)
    fill_through_ticks: int = 1
    # Slippage auf Stop-Fills in Ticks
    stop_slippage_ticks: int = 1
    # Handelszeiten (US/Eastern)
    entry_start: str = "09:35"
    entry_end: str = "15:30"
    flatten_at: str = "15:55"      # Topstep: flat vor 16:10 ET
    trade_call_wall: bool = True   # Short an der Call Wall
    trade_put_wall: bool = True    # Long an der Put Wall
    max_trades_per_day: int = 3
    one_try_per_wall: bool = True  # Wall nach Stop-Out für den Tag deaktivieren


@dataclass
class PropConfig:
    """Prop-Firm-Regeln in Dollar (Beispiel: 50K-Konto)."""
    start_balance: float = 50_000.0
    contracts: int = 1               # feste Kontraktzahl ...
    risk_per_trade_usd: float = 0.0  # ... oder > 0: Kontrakte aus Risiko berechnen
    max_contracts: int = 5
    daily_loss_limit: float = 1_000.0   # Tagesverlust -> für den Tag stoppen
    max_loss_trailing: float = 2_000.0  # Trailing-Drawdown (End-of-Day, wie Topstep MLL)
    profit_target: float = 3_000.0      # Eval-Ziel, nur zur Auswertung
