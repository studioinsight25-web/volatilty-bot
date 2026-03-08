"""
IV-based signal engine - Eenvoudige volatility premium detectie.
Detecteert wanneer IV boven RV ligt (short vol opportunity).
"""

from config.settings import SIGNAL_IV_MIN_THRESHOLD, SIGNAL_IV_RV_SPREAD_MIN
from core.interfaces import SignalEngine
from schemas.market_data import MarketDataSnapshot
from schemas.signals import SignalOutput


class IVSignalEngine(SignalEngine):
    """
    Eenvoudige signal engine op basis van IV vs RV.
    TRADE_CANDIDATE wanneer atm_iv boven threshold en rv_7d < atm_iv.
    """

    def __init__(
        self,
        iv_min_threshold: float | None = None,
        iv_rv_spread_min: float | None = None,
    ) -> None:
        self.iv_min_threshold = iv_min_threshold or SIGNAL_IV_MIN_THRESHOLD
        self.iv_rv_spread_min = iv_rv_spread_min or SIGNAL_IV_RV_SPREAD_MIN

    def generate_signals(self, market_data: MarketDataSnapshot) -> SignalOutput:
        """
        Input:  MarketDataSnapshot
        Output: SignalOutput met action, score en rationale
        """
        timestamp = market_data.timestamp
        underlying = market_data.underlying
        atm_iv = market_data.mark_iv_atm
        rv_7d = market_data.rv_7d

        # Fallback als ATM IV niet beschikbaar: gemiddelde van chain
        if atm_iv is None and market_data.options_chain:
            atm_iv = sum(o.mark_iv for o in market_data.options_chain) / len(
                market_data.options_chain
            )
        elif atm_iv is None:
            atm_iv = 0.0

        rv = rv_7d if rv_7d is not None else market_data.realized_vol_24h
        rv = rv if rv is not None else 0.0

        # Eenvoudige regime: high_iv vs neutral vs low_iv
        regime = self._derive_regime(atm_iv)
        iv_rank, iv_percentile = self._derive_iv_metrics(atm_iv, rv)

        # Kernlogica: TRADE_CANDIDATE wanneer IV hoog en IV > RV
        is_trade_candidate = (
            atm_iv >= self.iv_min_threshold
            and (atm_iv - rv) >= self.iv_rv_spread_min
        )

        if is_trade_candidate:
            action = "trade_candidate"
            signal_score = self._compute_score(atm_iv, rv)
            notes = (
                f"IV ({atm_iv:.2%}) boven threshold ({self.iv_min_threshold:.2%}) "
                f"en hoger dan RV_7d ({rv:.2%}). Volatility premium aanwezig."
            )
        else:
            action = "hold"
            signal_score = self._compute_score(atm_iv, rv)
            if atm_iv < self.iv_min_threshold:
                notes = f"IV ({atm_iv:.2%}) onder threshold ({self.iv_min_threshold:.2%})."
            elif rv >= atm_iv:
                notes = f"RV_7d ({rv:.2%}) >= IV ({atm_iv:.2%}). Geen premium."
            else:
                notes = f"IV-RV spread te klein (< {self.iv_rv_spread_min:.2%})."

        return SignalOutput(
            timestamp=timestamp,
            underlying=underlying,
            iv_rank=iv_rank,
            iv_percentile=iv_percentile,
            mark_iv=atm_iv,
            realized_vol=rv if rv > 0 else None,
            signal_score=signal_score,
            regime=regime,
            action=action,
            expiry_preference=None,
            notes=notes,
        )

    def _derive_regime(self, atm_iv: float) -> str:
        """Bepaal regime op basis van IV niveau."""
        if atm_iv >= 0.60:
            return "high_iv"
        if atm_iv >= 0.45:
            return "elevated"
        if atm_iv >= 0.30:
            return "neutral"
        return "low_iv"

    def _derive_iv_metrics(self, atm_iv: float, rv: float) -> tuple[float, float]:
        """
        Eenvoudige iv_rank en iv_percentile zonder historische data.
        Gebruikt IV niveau en IV/RV ratio als proxy.
        """
        # iv_rank: 0-100, hoger = meer elevated
        iv_rank = min(100.0, max(0.0, (atm_iv - 0.20) / 0.50 * 100))
        # iv_percentile: vergelijkbaar
        iv_percentile = iv_rank
        return (round(iv_rank, 1), round(iv_percentile, 1))

    def _compute_score(self, atm_iv: float, rv: float) -> float:
        """
        Signal score -1 tot 1.
        Positief wanneer IV > RV (short vol opportunity).
        """
        if rv <= 0:
            return 0.0
        spread = atm_iv - rv
        # Normaliseer: spread van 0.1 -> score ~0.5, spread 0.2 -> ~1.0
        raw = spread / 0.15
        score = max(-1.0, min(1.0, raw))
        return round(score, 2)
