"""
Tests voor ShortStrangleStrategy.
"""

import pytest

from core import StrategyEngine
from data_layer import DummyDataProvider
from signal_layer import IVSignalEngine
from strategy_layer import ShortStrangleStrategy
from schemas.strategy import StrategyProposal, TradeLeg


class TestShortStrangleStrategy:
    """Tests voor short strangle strategy."""

    def test_implements_interface(self):
        """Strategy voldoet aan StrategyEngine interface."""
        strategy = ShortStrangleStrategy()
        assert isinstance(strategy, StrategyEngine)

    def test_proposal_when_trade_candidate(self, dummy_provider):
        """Genereert proposal bij trade_candidate signal."""
        snap = dummy_provider.get_snapshot("BTC")
        signals = IVSignalEngine().generate_signals(snap)
        strategy = ShortStrangleStrategy()
        proposals = strategy.generate_trades(signals, None, market_data=snap)
        assert len(proposals) == 1
        assert isinstance(proposals[0], StrategyProposal)


    def test_no_proposal_when_hold(self, dummy_provider_low_iv):
        """Geen proposal bij hold signal."""
        snap = dummy_provider_low_iv.get_snapshot("BTC")
        signals = IVSignalEngine().generate_signals(snap)
        strategy = ShortStrangleStrategy()
        proposals = strategy.generate_trades(signals, None, market_data=snap)
        assert len(proposals) == 0

    def test_proposal_has_two_legs(self, dummy_provider):
        """Proposal heeft 2 legs (sell call, sell put)."""
        snap = dummy_provider.get_snapshot("BTC")
        signals = IVSignalEngine().generate_signals(snap)
        strategy = ShortStrangleStrategy()
        proposals = strategy.generate_trades(signals, None, market_data=snap)
        p = proposals[0]
        assert len(p.legs) == 2
        assert all(leg.side == "sell" for leg in p.legs)
        assert all(leg.quantity == 1 for leg in p.legs)

    def test_proposal_has_strategy_name_and_premium(self, dummy_provider):
        """Proposal heeft strategy_name en total_premium."""
        snap = dummy_provider.get_snapshot("BTC")
        signals = IVSignalEngine().generate_signals(snap)
        strategy = ShortStrangleStrategy()
        proposals = strategy.generate_trades(signals, None, market_data=snap)
        p = proposals[0]
        assert p.strategy_name == "short_strangle"
        assert p.total_premium > 0
        assert p.target_delta == 0.0
