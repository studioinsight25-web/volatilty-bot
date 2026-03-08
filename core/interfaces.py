"""
Abstract interfaces voor de BTC volatility options bot.
Definieert contracten voor alle kernmodules zodat ze los getest en vervangen kunnen worden.

Pipeline flow:
    market data -> signals -> strategy -> risk -> execution -> logging
    (feed)       (signals)  (strategy)  (risk)  (executor)  (logger)
"""

from abc import ABC, abstractmethod
from typing import Any


# -----------------------------------------------------------------------------
# 1. MarketDataProvider
# -----------------------------------------------------------------------------


class MarketDataProvider(ABC):
    """
    Haalt marktdata op (options, underlying, IV).
    Doel: Eén bron van waarheid voor prijzen en Greeks van Deribit.
    """

    @abstractmethod
    def get_options_chain(self, underlying: str) -> Any:
        """
        Input:  underlying symbol (bijv. 'BTC')
        Output: Options chain met strikes, expiries, bids/asks, IV
        """
        ...

    @abstractmethod
    def get_underlying_price(self, underlying: str) -> float:
        """
        Input:  underlying symbol
        Output: Huidige spotprijs
        """
        ...


# -----------------------------------------------------------------------------
# 2. SignalEngine
# -----------------------------------------------------------------------------


class SignalEngine(ABC):
    """
    Genereert trading signals uit marktdata.
    Doel: IV rank/percentile, regime detectie, entry/exit signalen.
    """

    @abstractmethod
    def generate_signals(self, market_data: Any) -> Any:
        """
        Input:  market_data (options chain, underlying price, historische IV)
        Output: Signalen (IV rank, regime, aanbevolen actie)
        """
        ...


# -----------------------------------------------------------------------------
# 3. StrategyEngine
# -----------------------------------------------------------------------------


class StrategyEngine(ABC):
    """
    Vertaalt signals naar concrete trade beslissingen.
    Doel: Short vol strategieën (strangle, straddle), delta-neutral sizing.
    """

    @abstractmethod
    def generate_trades(
        self,
        signals: Any,
        portfolio_state: Any,
    ) -> list[Any]:
        """
        Input:  signals, huidige portfolio state
        Output: Lijst van voorgestelde trades (instrument, size, side)
        """
        ...


# -----------------------------------------------------------------------------
# 4. RiskManager
# -----------------------------------------------------------------------------


class RiskManager(ABC):
    """
    Valideert trades tegen risk limits en exposure.
    Doel: Position limits, max drawdown, delta bounds.
    """

    @abstractmethod
    def validate(
        self,
        proposed_trades: list[Any],
        portfolio_state: Any,
    ) -> list[Any]:
        """
        Input:  voorgestelde trades, huidige portfolio
        Output: Goedgekeurde trades (afgewezen trades worden gefilterd)
        """
        ...


# -----------------------------------------------------------------------------
# 5. Executor
# -----------------------------------------------------------------------------


class Executor(ABC):
    """
    Plaatst orders op de exchange en rapporteert fills.
    Doel: Order submission, fill tracking, execution reporting.
    """

    @abstractmethod
    def execute(self, orders: list[Any]) -> list[Any]:
        """
        Input:  lijst goedgekeurde orders
        Output: execution results (fills, status, order ids)
        """
        ...


# -----------------------------------------------------------------------------
# 6. PortfolioStateManager
# -----------------------------------------------------------------------------


class PortfolioStateManager(ABC):
    """
    Houdt posities, Greeks en P&L bij.
    Doel: Single source of truth voor portfolio state.
    """

    @abstractmethod
    def get_state(self) -> Any:
        """
        Input:  -
        Output: Huidige portfolio (posities, Greeks, unrealized/realized P&L)
        """
        ...

    @abstractmethod
    def update(self, executions: list[Any], market_data: Any) -> None:
        """
        Input:  nieuwe executions, marktdata voor marking
        Output: -
        """
        ...


# -----------------------------------------------------------------------------
# 7. LoggerService
# -----------------------------------------------------------------------------


class LoggerService(ABC):
    """
    Gestructureerde logging en audit trail.
    Doel: Consistente logs voor debugging, compliance en monitoring.
    """

    @abstractmethod
    def log_event(self, event: str, data: dict[str, Any] | None = None) -> None:
        """
        Input:  event naam, optionele data dict
        Output: -
        """
        ...

    @abstractmethod
    def log_trade(self, trade: Any, status: str) -> None:
        """
        Input:  trade object, status (submitted/filled/rejected)
        Output: -
        """
        ...

    @abstractmethod
    def log_error(self, message: str, exception: BaseException | None = None) -> None:
        """
        Input:  error message, optionele exception
        Output: -
        """
        ...
