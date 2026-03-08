"""
Dummy market data provider voor development en testing.
Implementeert MarketDataProvider met statische BTC data, geen API calls.
"""

from datetime import datetime, timedelta

from core.interfaces import MarketDataProvider
from schemas.market_data import MarketDataSnapshot, OptionInstrument


def _build_dummy_options_chain(underlying: str, spot: float) -> list[OptionInstrument]:
    """Bouw een kleine options chain rond ATM voor BTC."""
    expiry = datetime.utcnow().replace(microsecond=0) + timedelta(days=7)
    expiry_str = expiry.strftime("%d%b%y").upper()

    strikes = [90_000.0, 95_000.0, 100_000.0, 105_000.0, 110_000.0]
    chain: list[OptionInstrument] = []

    for strike in strikes:
        moneyness = abs(spot - strike) / spot
        base_iv = 0.55 + moneyness * 0.05

        # Call delta: ITM > 0.5, OTM < 0.5
        call_delta_raw = 0.5 + (spot - strike) / (spot * 0.15)
        call_delta = max(0.05, min(0.95, round(call_delta_raw, 2)))

        # Put delta: put_delta = call_delta - 1 (put-call parity)
        put_delta = round(call_delta - 1.0, 2)

        # Premium scales met strike distance van ATM
        atm_dist = abs(strike - spot) / 1000
        base_premium = 200.0 - atm_dist * 5
        base_premium = max(50.0, base_premium)
        spread = base_premium * 0.02

        chain.append(
            OptionInstrument(
                instrument_name=f"{underlying}-{expiry_str}-{int(strike)}-C",
                underlying=underlying,
                strike=strike,
                expiry=expiry,
                option_type="call",
                bid=base_premium - spread,
                ask=base_premium + spread,
                mark_price=base_premium,
                mark_iv=base_iv,
                delta=call_delta,
                open_interest=100,
            )
        )
        chain.append(
            OptionInstrument(
                instrument_name=f"{underlying}-{expiry_str}-{int(strike)}-P",
                underlying=underlying,
                strike=strike,
                expiry=expiry,
                option_type="put",
                bid=base_premium - spread - 10,
                ask=base_premium + spread - 10,
                mark_price=base_premium - 10,
                mark_iv=base_iv + 0.02,
                delta=put_delta,
                open_interest=80,
            )
        )

    return chain


class DummyDataProvider(MarketDataProvider):
    """
    Dummy implementatie van MarketDataProvider.
    Retourneert gestandaardiseerde BTC market snapshots met realistische testdata.
    """

    DEFAULT_SPOT = 97_500.0
    DEFAULT_FUTURES = 97_520.0
    DEFAULT_ATM_IV = 0.56
    DEFAULT_RV_24H = 0.48
    DEFAULT_RV_7D = 0.52

    def __init__(
        self,
        spot_price: float | None = None,
        futures_price: float | None = None,
        atm_iv: float | None = None,
        rv_7d: float | None = None,
    ) -> None:
        self._spot = spot_price or self.DEFAULT_SPOT
        self._futures = futures_price or self.DEFAULT_FUTURES
        self._atm_iv = atm_iv or self.DEFAULT_ATM_IV
        self._rv_7d = rv_7d or self.DEFAULT_RV_7D

    def get_snapshot(self, underlying: str = "BTC") -> MarketDataSnapshot:
        """
        Retourneer een volledige market data snapshot.
        Primaire methode voor de pipeline.
        """
        chain = _build_dummy_options_chain(underlying, self._spot)
        return MarketDataSnapshot(
            timestamp=datetime.utcnow().replace(microsecond=0),
            underlying=underlying,
            spot_price=self._spot,
            options_chain=chain,
            futures_price=self._futures,
            index_price=self._spot,
            mark_iv_atm=self._atm_iv,
            realized_vol_24h=self.DEFAULT_RV_24H,
            rv_7d=self._rv_7d,
        )

    def get_options_chain(self, underlying: str) -> list[OptionInstrument]:
        """Interface: retourneer options chain uit snapshot."""
        snapshot = self.get_snapshot(underlying)
        return snapshot.options_chain

    def get_underlying_price(self, underlying: str) -> float:
        """Interface: retourneer spotprijs."""
        snapshot = self.get_snapshot(underlying)
        return snapshot.spot_price
