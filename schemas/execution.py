"""
Execution schemas - Output van Executor.
Input voor PortfolioStateManager en LoggerService.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class ExecutionReport:
    """
    Resultaat van een uitgevoerde order (of deel daarvan).
    """

    order_id: str
    timestamp: datetime
    instrument_name: str
    side: str  # "buy" | "sell"
    quantity: int
    fill_price: float
    fill_quantity: int
    status: str  # "filled", "partial", "rejected", "cancelled", "skipped"
    fee: float = 0.0
    exchange_order_id: str | None = None  # Deribit order id
    error_message: str | None = None  # Bij reject
