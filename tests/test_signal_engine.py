"""
Tests voor IVSignalEngine.
"""

import pytest

from core import SignalEngine
from signal_layer import IVSignalEngine
from schemas.signals import SignalOutput


class TestIVSignalEngine:
    """Tests voor signal engine."""

    def test_implements_interface(self):
        """Engine voldoet aan SignalEngine interface."""
        engine = IVSignalEngine()
        assert isinstance(engine, SignalEngine)

    def test_generates_signal_output(self, dummy_provider):
        """generate_signals retourneert SignalOutput."""
        snap = dummy_provider.get_snapshot("BTC")
        engine = IVSignalEngine()
        out = engine.generate_signals(snap)
        assert isinstance(out, SignalOutput)
        assert out.underlying == "BTC"
        assert out.regime in ("high_iv", "elevated", "neutral", "low_iv")
        assert out.action in ("trade_candidate", "hold")
        assert -1 <= out.signal_score <= 1

    def test_trade_candidate_when_iv_above_rv(self, dummy_provider):
        """trade_candidate wanneer IV boven threshold en IV > RV."""
        snap = dummy_provider.get_snapshot("BTC")
        engine = IVSignalEngine()
        out = engine.generate_signals(snap)
        # Dummy heeft IV 56%, RV 52% -> trade_candidate
        assert out.action == "trade_candidate"
        assert out.signal_score > 0

    def test_hold_when_low_iv(self, dummy_provider_low_iv):
        """hold wanneer IV onder threshold."""
        snap = dummy_provider_low_iv.get_snapshot("BTC")
        engine = IVSignalEngine()
        out = engine.generate_signals(snap)
        assert out.action == "hold"

    def test_notes_present(self, dummy_provider):
        """Output heeft rationale/notes."""
        snap = dummy_provider.get_snapshot("BTC")
        engine = IVSignalEngine()
        out = engine.generate_signals(snap)
        assert out.notes is not None
        assert len(out.notes) > 0
