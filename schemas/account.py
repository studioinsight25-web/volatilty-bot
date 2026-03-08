"""
Account schemas - Account state voor risk checks.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class AccountState:
    """
    Account state: equity, margin en beschikbare ruimte.
    Voor risk checks en position sizing.
    """

    timestamp: datetime
    equity: float
    margin_used: float
    available_margin: float
    balance: float = 0.0  # Cash balance
