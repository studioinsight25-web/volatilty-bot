"""
Entrypoint voor de BTC volatility options bot.
Start de bot en coördineert de modules (data, signals, strategy, risk, execution).
"""

from core.orchestrator import Orchestrator
from data_layer import DummyDataProvider
from execution_layer import PaperExecutor
from logging_layer import get_logger
from portfolio import PortfolioStateManagerImpl
from risk_layer import RiskManagerImpl
from signal_layer import IVSignalEngine
from strategy_layer import ShortStrangleStrategy


def create_orchestrator() -> Orchestrator:
    """Factory: orchestrator met alle default modules."""
    return Orchestrator(
        market_data_provider=DummyDataProvider(),
        signal_engine=IVSignalEngine(),
        strategy_engine=ShortStrangleStrategy(),
        risk_manager=RiskManagerImpl(),
        executor=PaperExecutor(simulate_fills=True),
        portfolio_manager=PortfolioStateManagerImpl(initial_equity=100_000),
    )


def main() -> None:
    """Voer één volledige dummy pipeline cyclus uit."""
    # Initialiseer logger (console + optioneel logs/pipeline.jsonl)
    get_logger()

    print("=" * 60)
    print("btc_volatility_options_bot - Dummy pipeline")
    print("=" * 60)

    orchestrator = create_orchestrator()
    result = orchestrator.run_cycle(underlying="BTC")

    print("-" * 60)
    print("RESULTAAT")
    print("-" * 60)

    if result.error:
        print(f"Fout: {result.error}")
    else:
        if result.market_data:
            print(f"Market:  {result.market_data.underlying} spot={result.market_data.spot_price:.0f} IV={result.market_data.mark_iv_atm:.2%}")
        if result.signals:
            print(f"Signal:  action={result.signals.action} regime={result.signals.regime} score={result.signals.signal_score:.2f}")
        print(f"Proposals: {len(result.proposals)} | Approved: {len(result.approved_proposals)} | Fills: {len(result.execution_reports)}")
        for d in result.risk_decisions:
            status = "OK" if d.approved else "REJECTED"
            print(f"  Risk:   {d.proposal_id[:20]}... -> {status}")
        if result.portfolio_state:
            ps = result.portfolio_state
            print(f"Portfolio: trades={ps.open_trades_count} delta={ps.total_delta:.2f} equity={ps.equity:.0f} unrealized={ps.unrealized_pnl:.0f}")

    print("=" * 60)


if __name__ == "__main__":
    main()
