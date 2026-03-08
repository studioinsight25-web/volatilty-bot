"""
Portfolio schemas - State van PortfolioStateManager.
Output voor StrategyEngine, RiskManager en monitoring.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Position:
    """
    Eén positie in de portfolio.
    """

    instrument_name: str
    underlying: str
    quantity: int  # Positief = long, negatief = short
    avg_entry_price: float
    mark_price: float
    delta: float
    unrealized_pnl: float


@dataclass
class PortfolioState:
    """
    Huidige portfolio state.
    Posities, Greeks, P&L en margin.
    """

    timestamp: datetime
    positions: list[Position]
    open_trades_count: int  # Aantal open strategieën (bijv. strangles)
    total_delta: float
    total_gamma: float
    total_theta: float
    total_vega: float
    unrealized_pnl: float
    realized_pnl: float
    margin_used: float
    equity: float
