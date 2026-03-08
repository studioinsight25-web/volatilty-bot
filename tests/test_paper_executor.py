"""
Tests voor PaperExecutor.
"""

import pytest

from core import Executor
from execution_layer import PaperExecutor
from schemas import StrategyProposal, TradeLeg
from datetime import datetime


def _approved_proposal():
    """Goedgekeurd proposal met limit prices."""
    return StrategyProposal(
        proposal_id="exec-test-1",
        timestamp=datetime.utcnow(),
        strategy_name="short_strangle",
        underlying="BTC",
        legs=[
            TradeLeg("BTC-15MAR26-100000-C", "sell", 1, 120.0),
            TradeLeg("BTC-15MAR26-95000-P", "sell", 1, 110.0),
        ],
        total_premium=230.0,
        target_delta=0.0,
        expiry=datetime.utcnow(),
        estimated_delta=0.0,
        rationale="test",
    )


class TestPaperExecutor:
    """Tests voor paper executor."""

    def test_implements_interface(self):
        """Executor voldoet aan Executor interface."""
        executor = PaperExecutor()
        assert isinstance(executor, Executor)

    def test_execute_returns_filled_reports(self):
        """Execute retourneert filled reports voor geldig proposal."""
        executor = PaperExecutor(simulate_fills=True)
        proposals = [_approved_proposal()]
        reports = executor.execute(proposals)
        assert len(reports) == 2  # 2 legs
        assert all(r.status == "filled" for r in reports)
        assert all(r.fill_quantity == 1 for r in reports)
        assert all(r.fill_price > 0 for r in reports)

    def test_execute_skipped_when_simulate_fills_false(self):
        """Execute retourneert skipped wanneer simulate_fills=False."""
        executor = PaperExecutor(simulate_fills=False)
        proposals = [_approved_proposal()]
        reports = executor.execute(proposals)
        assert len(reports) == 2
        assert all(r.status == "skipped" for r in reports)

    def test_execute_rejects_missing_limit_price(self):
        """Execute reject bij ontbrekende limit_price."""
        executor = PaperExecutor(simulate_fills=True)
        bad_proposal = StrategyProposal(
            proposal_id="bad",
            timestamp=datetime.utcnow(),
            strategy_name="short_strangle",
            underlying="BTC",
            legs=[TradeLeg("BTC-C", "sell", 1, None)],  # no limit_price
            total_premium=0,
            target_delta=0,
            expiry=datetime.utcnow(),
            rationale="test",
        )
        reports = executor.execute([bad_proposal])
        assert len(reports) == 1
        assert reports[0].status == "rejected"
        assert reports[0].error_message is not None

    def test_execute_empty_list_returns_empty(self):
        """Execute met lege lijst retourneert lege lijst."""
        executor = PaperExecutor()
        reports = executor.execute([])
        assert reports == []

    def test_reports_have_order_id_and_instrument(self):
        """Reports bevatten order_id en instrument_name."""
        executor = PaperExecutor(simulate_fills=True)
        reports = executor.execute([_approved_proposal()])
        for r in reports:
            assert r.order_id
            assert r.instrument_name
            assert r.side in ("buy", "sell")
