"""
Signal schemas - Output van SignalEngine.
Input voor StrategyEngine.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class SignalOutput:
    """
    Signalen gegenereerd uit marktdata.
    IV rank/percentile, regime en aanbevolen actie voor short vol.
    """

    timestamp: datetime
    underlying: str
    iv_rank: float  # 0-100, IV vs historisch bereik
    iv_percentile: float  # 0-100, percentiel van historische IV
    mark_iv: float
    realized_vol: float | None
    signal_score: float  # -1 (avoid) tot 1 (strong short vol opportunity)
    regime: str  # "high_iv", "elevated", "neutral", "low_iv"
    action: str  # "enter", "hold", "exit", "reduce"
    expiry_preference: str | None = None  # "weekly", "monthly", etc.
    notes: str | None = None
