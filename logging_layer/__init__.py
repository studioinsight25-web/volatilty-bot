"""
Logging layer - Structured logging and audit trail.
"""

from .logger import (
    EVENT_EXECUTION_REPORT,
    EVENT_MARKET_SNAPSHOT,
    EVENT_RISK_DECISION,
    EVENT_SIGNAL_GENERATED,
    EVENT_STRATEGY_PROPOSAL,
    PipelineLogger,
    get_logger,
    log_error,
    log_execution_report,
    log_market_snapshot,
    log_risk_decision,
    log_signal,
    log_strategy_proposal,
)

__all__ = [
    "EVENT_EXECUTION_REPORT",
    "EVENT_MARKET_SNAPSHOT",
    "EVENT_RISK_DECISION",
    "EVENT_SIGNAL_GENERATED",
    "EVENT_STRATEGY_PROPOSAL",
    "PipelineLogger",
    "get_logger",
    "log_error",
    "log_execution_report",
    "log_market_snapshot",
    "log_risk_decision",
    "log_signal",
    "log_strategy_proposal",
]
