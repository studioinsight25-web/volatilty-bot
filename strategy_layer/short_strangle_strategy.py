"""
Short strangle strategy - Sell OTM call + sell OTM put.
Genereert strategy proposals wanneer signal TRADE_CANDIDATE is.
"""

import uuid
from datetime import datetime

from core.interfaces import StrategyEngine
from schemas.market_data import MarketDataSnapshot, OptionInstrument
from schemas.signals import SignalOutput
from schemas.strategy import StrategyProposal, TradeLeg

# Default delta targets voor OTM strangle (absolute waarde)
DEFAULT_CALL_DELTA_TARGET = 0.25  # Sell ~25 delta call
DEFAULT_PUT_DELTA_TARGET = -0.25  # Sell ~25 delta put


class ShortStrangleStrategy(StrategyEngine):
    """
    Short strangle: sell OTM call + sell OTM put.
    Strike selectie op basis van delta (eenvoudig en uitlegbaar).
    """

    STRATEGY_NAME = "short_strangle"

    def __init__(
        self,
        call_delta_target: float = DEFAULT_CALL_DELTA_TARGET,
        put_delta_target: float = DEFAULT_PUT_DELTA_TARGET,
    ) -> None:
        self.call_delta_target = call_delta_target
        self.put_delta_target = put_delta_target

    def generate_trades(
        self,
        signals: SignalOutput,
        portfolio_state: object,
        market_data: MarketDataSnapshot | None = None,
    ) -> list[StrategyProposal]:
        """
        Interface: genereer proposals.
        market_data is vereist voor strike selectie; portfolio_state kan None zijn.
        """
        if market_data is None:
            return []
        proposal = self.generate_proposal(signals, market_data)
        return [proposal] if proposal else []

    def generate_proposal(
        self,
        signals: SignalOutput,
        market_data: MarketDataSnapshot,
    ) -> StrategyProposal | None:
        """
        Genereer een short strangle proposal indien signal TRADE_CANDIDATE.
        """
        if signals.action != "trade_candidate":
            return None

        call_opt = self._select_call(market_data)
        put_opt = self._select_put(market_data)
        if call_opt is None or put_opt is None:
            return None

        legs = [
            TradeLeg(
                instrument_name=call_opt.instrument_name,
                side="sell",
                quantity=1,
                limit_price=call_opt.bid,  # Sell at bid
                order_type="limit",
            ),
            TradeLeg(
                instrument_name=put_opt.instrument_name,
                side="sell",
                quantity=1,
                limit_price=put_opt.bid,
                order_type="limit",
            ),
        ]

        premium = call_opt.bid + put_opt.bid
        estimated_delta = -(call_opt.delta + put_opt.delta)  # Short beide

        return StrategyProposal(
            proposal_id=f"strangle-{uuid.uuid4().hex[:8]}",
            timestamp=market_data.timestamp,
            strategy_name=self.STRATEGY_NAME,
            underlying=market_data.underlying,
            legs=legs,
            total_premium=premium,
            target_delta=0.0,
            expiry=call_opt.expiry,
            estimated_delta=round(estimated_delta, 4),
            rationale=(
                f"Sell {call_opt.strike:.0f} call (delta={call_opt.delta:.2f}) + "
                f"sell {put_opt.strike:.0f} put (delta={put_opt.delta:.2f}). "
                f"Premium ~{premium:.0f}, net delta ~{estimated_delta:.2f}. "
                f"Signal: {signals.notes or 'trade_candidate'}"
            ),
        )

    def _select_call(self, market_data: MarketDataSnapshot) -> OptionInstrument | None:
        """
        Selecteer OTM call: kleinste strike boven spot met delta dicht bij target.
        Eenvoudige logica: kies call met delta het dichtst bij call_delta_target.
        """
        spot = market_data.spot_price
        calls = [o for o in market_data.options_chain if o.option_type == "call"]
        otm_calls = [c for c in calls if c.strike > spot]
        if not otm_calls:
            return None
        return min(otm_calls, key=lambda c: abs(c.delta - self.call_delta_target))

    def _select_put(self, market_data: MarketDataSnapshot) -> OptionInstrument | None:
        """
        Selecteer OTM put: grootste strike onder spot met delta dicht bij target.
        """
        spot = market_data.spot_price
        puts = [o for o in market_data.options_chain if o.option_type == "put"]
        otm_puts = [p for p in puts if p.strike < spot]
        if not otm_puts:
            return None
        return min(otm_puts, key=lambda p: abs(p.delta - self.put_delta_target))
