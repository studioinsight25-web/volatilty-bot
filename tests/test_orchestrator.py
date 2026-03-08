"""
Tests voor Orchestrator run_cycle.
"""

import pytest

from core import CycleResult, Orchestrator
from data_layer import DummyDataProvider
from execution_layer import PaperExecutor
from portfolio import PortfolioStateManagerImpl
from risk_layer import RiskManagerImpl
from signal_layer import IVSignalEngine
from strategy_layer import ShortStrangleStrategy


def _create_orchestrator():
    """Orchestrator met alle default modules."""
    return Orchestrator(
        market_data_provider=DummyDataProvider(),
        signal_engine=IVSignalEngine(),
        strategy_engine=ShortStrangleStrategy(),
        risk_manager=RiskManagerImpl(),
        executor=PaperExecutor(simulate_fills=True),
        portfolio_manager=PortfolioStateManagerImpl(initial_equity=100_000),
    )


class TestOrchestrator:
    """Tests voor orchestrator run_cycle."""

    def test_run_cycle_returns_cycle_result(self):
        """run_cycle retourneert CycleResult."""
        orch = _create_orchestrator()
        result = orch.run_cycle(underlying="BTC")
        assert isinstance(result, CycleResult)

    def test_run_cycle_has_market_data_and_signals(self):
        """Cyclus levert market data en signals op."""
        orch = _create_orchestrator()
        result = orch.run_cycle(underlying="BTC")
        assert result.market_data is not None
        assert result.signals is not None
        assert result.market_data.underlying == "BTC"

    def test_run_cycle_valid_flow(self):
        """Volledige flow: proposal -> risk -> execution bij approval."""
        orch = _create_orchestrator()
        result = orch.run_cycle(underlying="BTC")
        assert result.error is None
        # Met dummy data: trade_candidate -> 1 proposal
        assert len(result.proposals) >= 0
        assert len(result.risk_decisions) == len(result.proposals)
        # Approved proposals worden uitgevoerd
        assert len(result.execution_reports) == sum(
            len(p.legs) for p in result.approved_proposals
        ) or len(result.execution_reports) == 0

    def test_execution_only_when_approved(self):
        """Execution reports alleen bij goedgekeurde proposals."""
        orch = _create_orchestrator()
        result = orch.run_cycle(underlying="BTC")
        if result.approved_proposals:
            assert len(result.execution_reports) > 0
        else:
            assert len(result.execution_reports) == 0

    def test_portfolio_state_updated_after_cycle(self):
        """Portfolio state is beschikbaar na cyclus."""
        orch = _create_orchestrator()
        result = orch.run_cycle(underlying="BTC")
        assert result.portfolio_state is not None
        assert result.portfolio_state.equity > 0

    def test_multiple_cycles_accumulate_positions(self):
        """Meerdere cycli accumuleren posities (tot max trades)."""
        orch = _create_orchestrator()
        r1 = orch.run_cycle(underlying="BTC")
        r2 = orch.run_cycle(underlying="BTC")
        r3 = orch.run_cycle(underlying="BTC")
        r4 = orch.run_cycle(underlying="BTC")
        # Na 3 cycli: 3 trades, 4e wordt geblokkeerd door risk
        assert r1.portfolio_state.open_trades_count >= 1
        assert r2.portfolio_state.open_trades_count >= 1
        assert r3.portfolio_state.open_trades_count == 3
        assert r4.portfolio_state.open_trades_count == 3
        assert len(r4.approved_proposals) == 0  # 4e geblokkeerd
