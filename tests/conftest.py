"""
Pytest fixtures voor de test suite.
"""

import sys
from pathlib import Path

import pytest

# Zorg dat project root in path staat
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from data_layer import DummyDataProvider
from risk_layer import RiskManagerImpl
from schemas import AccountState, PortfolioState, StrategyProposal, TradeLeg
from datetime import datetime


@pytest.fixture
def dummy_provider():
    """Dummy data provider met standaard BTC data."""
    return DummyDataProvider()


@pytest.fixture
def dummy_provider_low_iv():
    """Dummy provider met lage IV (geen trade_candidate)."""
    return DummyDataProvider(atm_iv=0.40, rv_7d=0.38)


@pytest.fixture
def empty_portfolio():
    """Lege portfolio state."""
    return PortfolioState(
        timestamp=datetime.utcnow(),
        positions=[],
        open_trades_count=0,
        total_delta=0.0,
        total_gamma=0.0,
        total_theta=0.0,
        total_vega=0.0,
        unrealized_pnl=0.0,
        realized_pnl=0.0,
        margin_used=0.0,
        equity=100_000.0,
    )


@pytest.fixture
def sample_proposal():
    """Strategy proposal voor testen."""
    return StrategyProposal(
        proposal_id="test-proposal-1",
        timestamp=datetime.utcnow(),
        strategy_name="short_strangle",
        underlying="BTC",
        legs=[
            TradeLeg("BTC-15MAR26-100000-C", "sell", 1, 100.0),
            TradeLeg("BTC-15MAR26-95000-P", "sell", 1, 90.0),
        ],
        total_premium=190.0,
        target_delta=0.0,
        expiry=datetime.utcnow(),
        estimated_delta=0.0,
        rationale="test",
    )


@pytest.fixture
def risk_manager():
    """Risk manager instance."""
    return RiskManagerImpl()
