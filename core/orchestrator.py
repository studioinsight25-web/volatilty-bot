"""
Centrale orchestrator - Verbindt de volledige trading pipeline.
Eén cyclus: market data -> signals -> strategy -> risk -> execution -> portfolio -> logging.
"""

from dataclasses import dataclass
from typing import Any

from schemas.execution import ExecutionReport
from schemas.market_data import MarketDataSnapshot
from schemas.portfolio import PortfolioState
from schemas.risk import RiskDecision
from schemas.signals import SignalOutput
from schemas.strategy import StrategyProposal

# Lazy import om circulaire dependency te vermijden
def _log_market_snapshot(snap: MarketDataSnapshot) -> None:
    from logging_layer import log_market_snapshot
    log_market_snapshot(snap)

def _log_signal(signal: SignalOutput) -> None:
    from logging_layer import log_signal
    log_signal(signal)

def _log_strategy_proposal(proposal: StrategyProposal) -> None:
    from logging_layer import log_strategy_proposal
    log_strategy_proposal(proposal)

def _log_risk_decision(decision: RiskDecision) -> None:
    from logging_layer import log_risk_decision
    log_risk_decision(decision)

def _log_execution_report(report: ExecutionReport) -> None:
    from logging_layer import log_execution_report
    log_execution_report(report)

def _log_error(msg: str, exc: BaseException | None = None) -> None:
    from logging_layer import log_error
    log_error(msg, exc)


@dataclass
class CycleResult:
    """Resultaat van één orchestrator cyclus."""

    market_data: MarketDataSnapshot | None
    signals: SignalOutput | None
    proposals: list[StrategyProposal]
    risk_decisions: list[RiskDecision]
    approved_proposals: list[StrategyProposal]
    execution_reports: list[ExecutionReport]
    portfolio_state: PortfolioState | None
    error: str | None = None


class Orchestrator:
    """
    Voert één volledige bot-cyclus uit.
    Dependency injection voor alle modules.
    """

    def __init__(
        self,
        market_data_provider: Any,
        signal_engine: Any,
        strategy_engine: Any,
        risk_manager: Any,
        executor: Any,
        portfolio_manager: Any,
    ) -> None:
        self.market_data_provider = market_data_provider
        self.signal_engine = signal_engine
        self.strategy_engine = strategy_engine
        self.risk_manager = risk_manager
        self.executor = executor
        self.portfolio_manager = portfolio_manager

    def run_cycle(self, underlying: str = "BTC") -> CycleResult:
        """
        Voer één volledige pipeline-cyclus uit.
        """
        market_data: MarketDataSnapshot | None = None
        signals: SignalOutput | None = None
        proposals: list[StrategyProposal] = []
        risk_decisions: list[RiskDecision] = []
        approved_proposals: list[StrategyProposal] = []
        execution_reports: list[ExecutionReport] = []
        portfolio_state: PortfolioState | None = None
        error: str | None = None

        try:
            # 1. Market data ophalen
            market_data = self._fetch_market_data(underlying)
            if market_data is None:
                error = "Geen market data ontvangen"
                return CycleResult(
                    market_data=None,
                    signals=None,
                    proposals=[],
                    risk_decisions=[],
                    approved_proposals=[],
                    execution_reports=[],
                    portfolio_state=self.portfolio_manager.get_state() if self.portfolio_manager else None,
                    error=error,
                )
            _log_market_snapshot(market_data)

            # 2. Signals genereren
            signals = self.signal_engine.generate_signals(market_data)
            _log_signal(signals)

            # 3. Strategy proposals maken
            portfolio_state = self.portfolio_manager.get_state()
            proposals = self._generate_proposals(signals, portfolio_state, market_data)
            for p in proposals:
                _log_strategy_proposal(p)

            # 4. Risk checks
            risk_decisions = self.risk_manager.evaluate_all(
                proposals,
                portfolio_state,
                account_state=None,
            )
            approved_proposals = [d.modified_proposal or d.proposal for d in risk_decisions if d.approved]
            for d in risk_decisions:
                _log_risk_decision(d)

            # 5. Trade uitvoeren als approved
            if approved_proposals:
                execution_reports = self.executor.execute(approved_proposals)
                for r in execution_reports:
                    _log_execution_report(r)

            # 6. Portfolio state updaten
            if execution_reports:
                filled_reports = [r for r in execution_reports if r.status in ("filled", "partial")]
                if filled_reports:
                    self.portfolio_manager.update(filled_reports, market_data)
            else:
                self.portfolio_manager.mark_to_market(market_data)

            portfolio_state = self.portfolio_manager.get_state()

        except Exception as e:
            error = str(e)
            _log_error(error, e if isinstance(e, BaseException) else None)
            portfolio_state = self.portfolio_manager.get_state() if self.portfolio_manager else None

        return CycleResult(
            market_data=market_data,
            signals=signals,
            proposals=proposals,
            risk_decisions=risk_decisions,
            approved_proposals=approved_proposals,
            execution_reports=execution_reports,
            portfolio_state=portfolio_state,
            error=error,
        )

    def _fetch_market_data(self, underlying: str) -> MarketDataSnapshot | None:
        """Haal market data op. Ondersteunt get_snapshot of interface methods."""
        try:
            if hasattr(self.market_data_provider, "get_snapshot"):
                return self.market_data_provider.get_snapshot(underlying)
            return None
        except Exception:
            return None

    def _generate_proposals(
        self,
        signals: SignalOutput,
        portfolio_state: PortfolioState,
        market_data: MarketDataSnapshot,
    ) -> list[StrategyProposal]:
        """Genereer strategy proposals. Ondersteunt market_data als kwarg."""
        try:
            if hasattr(self.strategy_engine, "generate_trades"):
                result = self.strategy_engine.generate_trades(
                    signals,
                    portfolio_state,
                    market_data=market_data,
                )
                return result if isinstance(result, list) else []
            return []
        except Exception:
            return []
