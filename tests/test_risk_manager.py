"""
Tests voor RiskManagerImpl.
"""

import pytest

from core import RiskManager
from risk_layer import RiskManagerImpl
from schemas import PortfolioState, Position, StrategyProposal, TradeLeg
from datetime import datetime


def _portfolio_with_trades(n_trades: int) -> PortfolioState:
    """Portfolio met n open strangles (2 legs per strangle)."""
    positions = []
    for i in range(n_trades * 2):
        positions.append(
            Position(
                instrument_name=f"opt-{i}",
                underlying="BTC",
                quantity=-1,
                avg_entry_price=100.0,
                mark_price=100.0,
                delta=0.1,
                unrealized_pnl=0.0,
            )
        )
    total_delta = sum(p.delta * p.quantity for p in positions)
    return PortfolioState(
        timestamp=datetime.utcnow(),
        positions=positions,
        open_trades_count=n_trades,
        total_delta=total_delta,
        total_gamma=0.0,
        total_theta=0.0,
        total_vega=0.0,
        unrealized_pnl=0.0,
        realized_pnl=0.0,
        margin_used=5000.0,
        equity=100_000.0,
    )


class TestRiskManager:
    """Tests voor risk manager."""

    def test_implements_interface(self, risk_manager):
        """Risk manager voldoet aan RiskManager interface."""
        assert isinstance(risk_manager, RiskManager)

    def test_approves_valid_proposal(self, risk_manager, sample_proposal, empty_portfolio):
        """Goedkeurt proposal binnen limits."""
        approved = risk_manager.validate([sample_proposal], empty_portfolio)
        assert len(approved) == 1
        assert approved[0].proposal_id == sample_proposal.proposal_id

    def test_rejects_high_premium(self, risk_manager, empty_portfolio):
        """Afwijst proposal met premium > 2% equity."""
        high_premium = StrategyProposal(
            proposal_id="high",
            timestamp=datetime.utcnow(),
            strategy_name="short_strangle",
            underlying="BTC",
            legs=[TradeLeg("x", "sell", 1, 1000), TradeLeg("y", "sell", 1, 1500)],
            total_premium=2500,  # 2.5% van 100k
            target_delta=0,
            expiry=datetime.utcnow(),
            estimated_delta=0,
            rationale="test",
        )
        approved = risk_manager.validate([high_premium], empty_portfolio)
        assert len(approved) == 0

    def test_rejects_when_max_trades_reached(self, risk_manager, sample_proposal):
        """Afwijst wanneer max open trades bereikt."""
        full_portfolio = _portfolio_with_trades(3)
        approved = risk_manager.validate([sample_proposal], full_portfolio)
        assert len(approved) == 0

    def test_evaluate_all_returns_decisions(self, risk_manager, sample_proposal, empty_portfolio):
        """evaluate_all retourneert RiskDecision per proposal."""
        decisions = risk_manager.evaluate_all([sample_proposal], empty_portfolio)
        assert len(decisions) == 1
        d = decisions[0]
        assert d.proposal_id == sample_proposal.proposal_id
        assert d.approved in (True, False)
        assert d.checks_passed is not None or d.checks_failed is not None

    def test_approved_has_checks_passed(self, risk_manager, sample_proposal, empty_portfolio):
        """Goedgekeurde proposal heeft checks_passed."""
        decisions = risk_manager.evaluate_all([sample_proposal], empty_portfolio)
        d = decisions[0]
        if d.approved:
            assert d.checks_passed is not None
            assert len(d.checks_passed) > 0

    def test_rejected_has_checks_failed_and_reason(self, risk_manager, empty_portfolio):
        """Afgewezen proposal heeft checks_failed en reason."""
        high_premium = StrategyProposal(
            proposal_id="reject",
            timestamp=datetime.utcnow(),
            strategy_name="short_strangle",
            underlying="BTC",
            legs=[TradeLeg("x", "sell", 1, 2000)],
            total_premium=3000,
            target_delta=0,
            expiry=datetime.utcnow(),
            estimated_delta=0,
            rationale="test",
        )
        decisions = risk_manager.evaluate_all([high_premium], empty_portfolio)
        d = decisions[0]
        assert not d.approved
        assert d.checks_failed is not None
        assert d.reason is not None
