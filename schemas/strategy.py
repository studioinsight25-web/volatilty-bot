"""
Strategy schemas - Trade proposals van StrategyEngine.
Input voor RiskManager.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class TradeLeg:
    """
    Eén been van een multi-leg strategie (strangle, straddle, etc.).
    """

    instrument_name: str
    side: str  # "buy" | "sell"
    quantity: int
    limit_price: float | None = None  # None = market
    order_type: str = "limit"  # "limit" | "market"


@dataclass
class StrategyProposal:
    """
    Voorgestelde trade van de strategy engine.
    Kan één of meerdere legs bevatten (bijv. strangle = put + call).
    """

    proposal_id: str
    timestamp: datetime
    strategy_name: str  # "strangle", "straddle", "iron_condor", etc.
    underlying: str
    legs: list[TradeLeg]
    total_premium: float  # Net premium received (credit)
    target_delta: float  # Gewenst net delta na trade
    expiry: datetime
    estimated_delta: float | None = None  # Geschatte net delta van de legs
    rationale: str | None = None
