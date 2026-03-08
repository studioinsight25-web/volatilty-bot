"""
Market data schemas - Snapshot van marktdata voor de pipeline.
Output van MarketDataProvider, input voor SignalEngine.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class OptionInstrument:
    """
    Eén optie-instrument uit de chain.
    Deribit: instrument_name, strike, expiry, mark_iv, delta, bid/ask.
    """

    instrument_name: str
    underlying: str
    strike: float
    expiry: datetime
    option_type: str  # "call" | "put"
    bid: float
    ask: float
    mark_price: float
    mark_iv: float
    delta: float
    open_interest: int = 0


@dataclass
class MarketDataSnapshot:
    """
    Volledige marktdata snapshot op een moment.
    Bevat spot, futures, options chain en IV/RV voor signalen.
    """

    timestamp: datetime
    underlying: str
    spot_price: float
    options_chain: list[OptionInstrument]
    futures_price: float | None = None
    index_price: float | None = None  # Deribit index price
    mark_iv_atm: float | None = None  # ATM IV voor quick reference
    realized_vol_24h: float | None = None
    rv_7d: float | None = None  # 7-day realized volatility
