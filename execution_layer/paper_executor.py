"""
Paper executor - Simuleert order fills zonder exchange calls.
Vervangbaar door Deribit executor in latere fase.
"""

import uuid
from datetime import datetime

from core.interfaces import Executor
from schemas.execution import ExecutionReport
from schemas.strategy import StrategyProposal, TradeLeg

STATUS_FILLED = "filled"
STATUS_REJECTED = "rejected"
STATUS_SKIPPED = "skipped"


class PaperExecutor(Executor):
    """
    Simuleert order execution op basis van strategy proposals.
    Geen live exchange calls; vulprijs = limit_price uit proposal.
    """

    def __init__(self, simulate_fills: bool = True) -> None:
        """
        simulate_fills: True = vul orders, False = skip (status=skipped)
        """
        self.simulate_fills = simulate_fills

    def execute(self, orders: list[StrategyProposal]) -> list[ExecutionReport]:
        """
        Input:  lijst goedgekeurde strategy proposals
        Output: execution reports per leg
        """
        reports: list[ExecutionReport] = []
        for proposal in orders:
            reports.extend(self._execute_proposal(proposal))
        return reports

    def _execute_proposal(self, proposal: StrategyProposal) -> list[ExecutionReport]:
        """Simuleer execution van alle legs in een proposal."""
        if not self.simulate_fills:
            return [
                self._report(leg, proposal.proposal_id, STATUS_SKIPPED, 0.0, 0)
                for leg in proposal.legs
            ]

        if not proposal.legs:
            return []

        reports: list[ExecutionReport] = []
        for leg in proposal.legs:
            report = self._execute_leg(leg, proposal.proposal_id)
            reports.append(report)

        return reports

    def _execute_leg(
        self,
        leg: TradeLeg,
        proposal_id: str,
    ) -> ExecutionReport:
        """Simuleer fill van één leg."""
        fill_price = leg.limit_price
        if fill_price is None:
            return self._report(
                leg,
                proposal_id,
                STATUS_REJECTED,
                0.0,
                0,
                error_message="Geen limit_price voor paper execution",
            )

        if leg.quantity <= 0:
            return self._report(
                leg,
                proposal_id,
                STATUS_REJECTED,
                0.0,
                0,
                error_message="Quantity moet positief zijn",
            )

        return self._report(
            leg,
            proposal_id,
            STATUS_FILLED,
            fill_price,
            leg.quantity,
        )

    def _report(
        self,
        leg: TradeLeg,
        proposal_id: str,
        status: str,
        fill_price: float,
        fill_quantity: int,
        error_message: str | None = None,
    ) -> ExecutionReport:
        """Bouw execution report met orderdetails."""
        order_id = f"paper-{proposal_id}-{uuid.uuid4().hex[:6]}"
        return ExecutionReport(
            order_id=order_id,
            timestamp=datetime.utcnow().replace(microsecond=0),
            instrument_name=leg.instrument_name,
            side=leg.side,
            quantity=leg.quantity,
            fill_price=fill_price,
            fill_quantity=fill_quantity,
            status=status,
            fee=0.0,
            exchange_order_id=f"PAPER-{order_id}",
            error_message=error_message,
        )
