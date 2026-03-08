"""
Risk manager - Harde gate voor alle trades.
Geen goedkeuring = geen execution.
"""

from datetime import datetime

from config.settings import (
    RISK_MAX_MARGIN_PCT,
    RISK_MAX_OPEN_TRADES,
    RISK_MAX_PCT_PER_TRADE,
    RISK_MAX_PORTFOLIO_DELTA,
)
from core.interfaces import RiskManager
from schemas.account import AccountState
from schemas.portfolio import PortfolioState
from schemas.risk import RiskDecision
from schemas.strategy import StrategyProposal

# Check identifiers voor duidelijke output
CHECK_RISK_PER_TRADE = "risk_per_trade"
CHECK_MAX_OPEN_TRADES = "max_open_trades"
CHECK_MARGIN_USAGE = "margin_usage"
CHECK_DELTA_LIMIT = "portfolio_delta"


class RiskManagerImpl(RiskManager):
    """
    Valideert proposals tegen risk limits.
    Alle checks moeten slagen voor goedkeuring.
    """

    def __init__(
        self,
        max_pct_per_trade: float | None = None,
        max_open_trades: int | None = None,
        max_margin_pct: float | None = None,
        max_portfolio_delta: float | None = None,
    ) -> None:
        self.max_pct_per_trade = max_pct_per_trade or RISK_MAX_PCT_PER_TRADE
        self.max_open_trades = max_open_trades or RISK_MAX_OPEN_TRADES
        self.max_margin_pct = max_margin_pct or RISK_MAX_MARGIN_PCT
        self.max_portfolio_delta = max_portfolio_delta or RISK_MAX_PORTFOLIO_DELTA

    def validate(
        self,
        proposed_trades: list[StrategyProposal],
        portfolio_state: PortfolioState | None,
        account_state: AccountState | None = None,
    ) -> list[StrategyProposal]:
        """
        Interface: retourneer alleen goedgekeurde trades.
        Geen goedkeuring = geen execution.
        """
        decisions = self.evaluate_all(
            proposed_trades, portfolio_state, account_state
        )
        return [
            d.modified_proposal or d.proposal
            for d in decisions
            if d.approved
        ]

    def evaluate_all(
        self,
        proposed_trades: list[StrategyProposal],
        portfolio_state: PortfolioState | None,
        account_state: AccountState | None = None,
    ) -> list[RiskDecision]:
        """
        Evalueer alle proposals en retourneer RiskDecision per proposal.
        """
        portfolio = portfolio_state or _empty_portfolio()
        account = account_state or _account_from_portfolio(portfolio)
        return [
            self.evaluate_one(p, portfolio, account)
            for p in proposed_trades
        ]

    def evaluate_one(
        self,
        proposal: StrategyProposal,
        portfolio_state: PortfolioState,
        account_state: AccountState | None = None,
    ) -> RiskDecision:
        """
        Evalueer één proposal tegen alle risk checks.
        """
        account = account_state or _account_from_portfolio(portfolio_state)
        timestamp = datetime.utcnow().replace(microsecond=0)
        passed: list[str] = []
        failed: list[str] = []
        reasons: list[str] = []

        # 1. Max 2% risk per trade (premium / equity)
        ok_risk, msg = self._check_risk_per_trade(proposal, account)
        if ok_risk:
            passed.append(CHECK_RISK_PER_TRADE)
        else:
            failed.append(CHECK_RISK_PER_TRADE)
            reasons.append(msg)

        # 2. Max 3 open trades
        ok_trades, msg = self._check_max_open_trades(
            proposal, portfolio_state
        )
        if ok_trades:
            passed.append(CHECK_MAX_OPEN_TRADES)
        else:
            failed.append(CHECK_MAX_OPEN_TRADES)
            reasons.append(msg)

        # 3. Max 30% margin usage
        ok_margin, msg = self._check_margin_usage(
            proposal, portfolio_state, account
        )
        if ok_margin:
            passed.append(CHECK_MARGIN_USAGE)
        else:
            failed.append(CHECK_MARGIN_USAGE)
            reasons.append(msg)

        # 4. Portfolio delta limit
        ok_delta, msg = self._check_delta_limit(proposal, portfolio_state)
        if ok_delta:
            passed.append(CHECK_DELTA_LIMIT)
        else:
            failed.append(CHECK_DELTA_LIMIT)
            reasons.append(msg)

        approved = len(failed) == 0
        reason = "; ".join(reasons) if reasons else None
        notes = _build_notes(passed, failed, approved)

        return RiskDecision(
            proposal_id=proposal.proposal_id,
            timestamp=timestamp,
            proposal=proposal,
            approved=approved,
            reason=reason,
            notes=notes,
            modified_proposal=None,
            checks_passed=passed if passed else None,
            checks_failed=failed if failed else None,
        )

    def _check_risk_per_trade(
        self,
        proposal: StrategyProposal,
        account: AccountState,
    ) -> tuple[bool, str]:
        """Max 2% equity per trade (premium / equity)."""
        if account.equity <= 0:
            return False, "Equity <= 0"
        pct = proposal.total_premium / account.equity
        if pct <= self.max_pct_per_trade:
            return True, ""
        return False, (
            f"Premium {proposal.total_premium:.0f} = {pct:.1%} equity "
            f"(max {self.max_pct_per_trade:.1%})"
        )

    def _check_max_open_trades(
        self,
        proposal: StrategyProposal,
        portfolio: PortfolioState,
    ) -> tuple[bool, str]:
        """Max N open trades (1 strangle = 2 legs = 1 trade)."""
        current_trades = portfolio.open_trades_count
        if current_trades < self.max_open_trades:
            return True, ""
        return False, (
            f"Open trades {current_trades} >= max {self.max_open_trades}"
        )

    def _check_margin_usage(
        self,
        proposal: StrategyProposal,
        portfolio: PortfolioState,
        account: AccountState,
    ) -> tuple[bool, str]:
        """Max 30% margin usage (incl. nieuwe trade)."""
        # Eenvoudige margin estimate: 20% van notional per strangle
        # Notional ~ spot * 2 (call + put strikes), conservatief
        margin_estimate = proposal.total_premium * 4  # Ruwe schatting
        new_margin = portfolio.margin_used + margin_estimate
        if account.equity <= 0:
            return False, "Equity <= 0"
        pct = new_margin / account.equity
        if pct <= self.max_margin_pct:
            return True, ""
        return False, (
            f"Margin usage {pct:.1%} > max {self.max_margin_pct:.1%}"
        )

    def _check_delta_limit(
        self,
        proposal: StrategyProposal,
        portfolio: PortfolioState,
    ) -> tuple[bool, str]:
        """Portfolio delta binnen limiet na trade."""
        prop_delta = proposal.estimated_delta or proposal.target_delta
        new_delta = portfolio.total_delta + prop_delta
        if abs(new_delta) <= self.max_portfolio_delta:
            return True, ""
        return False, (
            f"Delta na trade {new_delta:.1f} buiten limiet "
            f"[-{self.max_portfolio_delta}, +{self.max_portfolio_delta}]"
        )


def _empty_portfolio() -> PortfolioState:
    """Lege portfolio voor wanneer geen state beschikbaar."""
    return PortfolioState(
        timestamp=datetime.utcnow().replace(microsecond=0),
        positions=[],
        open_trades_count=0,
        total_delta=0.0,
        total_gamma=0.0,
        total_theta=0.0,
        total_vega=0.0,
        unrealized_pnl=0.0,
        realized_pnl=0.0,
        margin_used=0.0,
        equity=0.0,
    )


def _account_from_portfolio(portfolio: PortfolioState) -> AccountState:
    """Leid account af uit portfolio wanneer geen account state beschikbaar."""
    equity = portfolio.equity if portfolio.equity > 0 else 100_000.0
    return AccountState(
        timestamp=portfolio.timestamp,
        equity=equity,
        margin_used=portfolio.margin_used,
        available_margin=max(0, equity - portfolio.margin_used),
    )


def _build_notes(passed: list[str], failed: list[str], approved: bool) -> str:
    """Bouw rationale string."""
    if approved:
        return f"Alle checks geslaagd: {', '.join(passed)}"
    return f"Afgewezen: {', '.join(failed)}"
