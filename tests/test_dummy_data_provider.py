"""
Tests voor DummyDataProvider.
"""

import pytest

from core import MarketDataProvider
from data_layer import DummyDataProvider
from schemas.market_data import MarketDataSnapshot, OptionInstrument


class TestDummyDataProvider:
    """Tests voor dummy data provider."""

    def test_implements_interface(self, dummy_provider):
        """Provider voldoet aan MarketDataProvider interface."""
        assert isinstance(dummy_provider, MarketDataProvider)

    def test_get_snapshot_returns_market_data_snapshot(self, dummy_provider):
        """get_snapshot retourneert geldige MarketDataSnapshot."""
        snap = dummy_provider.get_snapshot("BTC")
        assert isinstance(snap, MarketDataSnapshot)
        assert snap.underlying == "BTC"
        assert snap.spot_price > 0
        assert snap.mark_iv_atm is not None
        assert snap.rv_7d is not None
        assert len(snap.options_chain) > 0

    def test_options_chain_has_calls_and_puts(self, dummy_provider):
        """Options chain bevat zowel calls als puts."""
        snap = dummy_provider.get_snapshot("BTC")
        calls = [o for o in snap.options_chain if o.option_type == "call"]
        puts = [o for o in snap.options_chain if o.option_type == "put"]
        assert len(calls) > 0
        assert len(puts) > 0

    def test_option_instruments_have_required_fields(self, dummy_provider):
        """Elke optie heeft strike, delta, bid, ask, mark_iv."""
        snap = dummy_provider.get_snapshot("BTC")
        for opt in snap.options_chain:
            assert opt.strike > 0
            assert -1 <= opt.delta <= 1
            assert opt.bid >= 0
            assert opt.ask >= 0
            assert opt.mark_iv > 0

    def test_get_underlying_price(self, dummy_provider):
        """get_underlying_price retourneert spotprijs."""
        price = dummy_provider.get_underlying_price("BTC")
        assert price > 0
        assert price == dummy_provider.get_snapshot("BTC").spot_price

    def test_get_options_chain(self, dummy_provider):
        """get_options_chain retourneert lijst OptionInstrument."""
        chain = dummy_provider.get_options_chain("BTC")
        assert isinstance(chain, list)
        assert all(isinstance(o, OptionInstrument) for o in chain)
