"""
Portfolio state manager - In-memory state voor posities en P&L.
Single source of truth voor de risk layer en monitoring.
"""

from datetime import datetime

from core.interfaces import PortfolioStateManager
from schemas.execution import ExecutionReport
from schemas.market_data import MarketDataSnapshot
from schemas.portfolio import PortfolioState, Position


def _find_delta(instrument_name: str, market_data: MarketDataSnapshot) -> float:
    """Haal delta uit options chain, fallback 0."""
    for opt in market_data.options_chain:
        if opt.instrument_name == instrument_name:
            return opt.delta
    return 0.0


def _find_mark_price(instrument_name: str, market_data: MarketDataSnapshot) -> float:
    """Haal mark price uit options chain, fallback 0."""
    for opt in market_data.options_chain:
        if opt.instrument_name == instrument_name:
            return opt.mark_price
    return 0.0


class PortfolioStateManagerImpl(PortfolioStateManager):
    """
    Houdt portfolio state in-memory bij.
    Verwerkt execution resultaten en marktdata voor marking.
    """

    def __init__(self, initial_equity: float = 100_000.0) -> None:
        self._initial_equity = initial_equity
        self._positions: dict[str, Position] = {}
        self._realized_pnl: float = 0.0

    def get_state(self) -> PortfolioState:
        """
        Retourneer huidige portfolio state.
        """
        positions = list(self._positions.values())
        total_delta = sum(p.delta * p.quantity for p in positions)
        unrealized = sum(p.unrealized_pnl for p in positions)
        margin_used = self._estimate_margin(positions)
        equity = self._initial_equity + self._realized_pnl + unrealized
        open_trades = sum(abs(p.quantity) for p in positions) // 2

        return PortfolioState(
            timestamp=datetime.utcnow().replace(microsecond=0),
            positions=positions,
            open_trades_count=open_trades,
            total_delta=total_delta,
            total_gamma=0.0,
            total_theta=0.0,
            total_vega=0.0,
            unrealized_pnl=unrealized,
            realized_pnl=self._realized_pnl,
            margin_used=margin_used,
            equity=equity,
        )

    def update(
        self,
        executions: list[ExecutionReport],
        market_data: MarketDataSnapshot | None = None,
    ) -> None:
        """
        Verwerk execution resultaten en update posities.
        market_data gebruikt voor delta en mark price bij nieuwe/gewijzigde posities.
        """
        for ex in executions:
            if ex.status not in ("filled", "partial"):
                continue
            if ex.fill_quantity <= 0:
                continue

            qty = ex.fill_quantity if ex.side == "buy" else -ex.fill_quantity
            instrument = ex.instrument_name
            underlying = instrument.split("-")[0] if "-" in instrument else "BTC"

            if instrument in self._positions:
                self._update_existing(instrument, qty, ex.fill_price, market_data)
            else:
                self._add_new(instrument, underlying, qty, ex.fill_price, market_data)

        if market_data:
            self.mark_to_market(market_data)

    def _update_existing(
        self,
        instrument: str,
        qty_delta: int,
        fill_price: float,
        market_data: MarketDataSnapshot | None,
    ) -> None:
        """Update bestaande positie."""
        pos = self._positions[instrument]
        new_qty = pos.quantity + qty_delta

        if new_qty == 0:
            # Close: realiseer P&L
            if pos.quantity > 0:
                pnl = (fill_price - pos.avg_entry_price) * pos.quantity
            else:
                pnl = (pos.avg_entry_price - fill_price) * abs(pos.quantity)
            self._realized_pnl += pnl
            del self._positions[instrument]
            return

        # Gemiddelde entry price bij uitbreiding/vermindering
        total_cost = pos.avg_entry_price * pos.quantity + fill_price * qty_delta
        new_avg = total_cost / new_qty
        mark = _find_mark_price(instrument, market_data) if market_data else pos.mark_price
        delta = _find_delta(instrument, market_data) if market_data else pos.delta
        unrealized = (mark - new_avg) * new_qty if new_qty > 0 else (new_avg - mark) * abs(new_qty)

        self._positions[instrument] = Position(
            instrument_name=instrument,
            underlying=pos.underlying,
            quantity=new_qty,
            avg_entry_price=new_avg,
            mark_price=mark,
            delta=delta,
            unrealized_pnl=unrealized,
        )

    def _add_new(
        self,
        instrument: str,
        underlying: str,
        quantity: int,
        fill_price: float,
        market_data: MarketDataSnapshot | None,
    ) -> None:
        """Voeg nieuwe positie toe."""
        mark = _find_mark_price(instrument, market_data) if market_data else fill_price
        delta = _find_delta(instrument, market_data) if market_data else 0.0
        unrealized = (mark - fill_price) * quantity if quantity > 0 else (fill_price - mark) * abs(quantity)

        self._positions[instrument] = Position(
            instrument_name=instrument,
            underlying=underlying,
            quantity=quantity,
            avg_entry_price=fill_price,
            mark_price=mark,
            delta=delta,
            unrealized_pnl=unrealized,
        )

    def _estimate_margin(self, positions: list[Position]) -> float:
        """Eenvoudige margin schatting: 20% van notional per positie."""
        total = 0.0
        for p in positions:
            notional = abs(p.quantity) * p.mark_price
            total += notional * 0.20
        return total

    def mark_to_market(self, market_data: MarketDataSnapshot) -> None:
        """
        Update mark prices en unrealized P&L met actuele marktdata.
        Aanroepen na market data update.
        """
        for instrument, pos in list(self._positions.items()):
            mark = _find_mark_price(instrument, market_data)
            delta = _find_delta(instrument, market_data)
            unrealized = (mark - pos.avg_entry_price) * pos.quantity if pos.quantity > 0 else (pos.avg_entry_price - mark) * abs(pos.quantity)
            self._positions[instrument] = Position(
                instrument_name=pos.instrument_name,
                underlying=pos.underlying,
                quantity=pos.quantity,
                avg_entry_price=pos.avg_entry_price,
                mark_price=mark,
                delta=delta,
                unrealized_pnl=unrealized,
            )
