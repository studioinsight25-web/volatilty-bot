"""
Risk schemas - Beslissing van RiskManager.
Output: goedgekeurde/afgewezen proposals, input voor Executor.
"""

from dataclasses import dataclass
from datetime import datetime

from .strategy import StrategyProposal


@dataclass
class RiskDecision:
    """
    Risk check resultaat per proposal.
    Approved proposals gaan door naar Executor.
    """

    proposal_id: str
    timestamp: datetime
    proposal: StrategyProposal
    approved: bool
    reason: str | None = None
    notes: str | None = None
    modified_proposal: StrategyProposal | None = None
    checks_passed: list[str] | None = None
    checks_failed: list[str] | None = None
