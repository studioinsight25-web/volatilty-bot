"""
Structured logging voor de trading pipeline.
Console output + optionele JSON file logs in logs/.
"""

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from config.settings import LOG_DIR, LOG_JSON_FILE, LOG_LEVEL
from core.interfaces import LoggerService

# Pipeline event types
EVENT_MARKET_SNAPSHOT = "market_snapshot"
EVENT_SIGNAL_GENERATED = "signal_generated"
EVENT_STRATEGY_PROPOSAL = "strategy_proposal"
EVENT_RISK_DECISION = "risk_decision"
EVENT_EXECUTION_REPORT = "execution_report"
EVENT_ERROR = "error"


def _serialize(obj: Any) -> Any:
    """Converteer objecten naar JSON-serialiseerbaar formaat."""
    if hasattr(obj, "__dict__"):
        d = getattr(obj, "__dict__", {})
        return {k: _serialize(v) for k, v in d.items() if not k.startswith("_")}
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, (list, tuple)):
        return [_serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    return obj


class ConsoleFormatter(logging.Formatter):
    """Human-readable console format met event en data."""

    def format(self, record: logging.LogRecord) -> str:
        base = f"{self.formatTime(record, '%Y-%m-%d %H:%M:%S')} | {record.levelname:7} | {record.getMessage()}"
        data = getattr(record, "data", None)
        if data and isinstance(data, dict):
            parts = [f"{k}={v}" for k, v in data.items() if v is not None][:5]
            if parts:
                base += " | " + ", ".join(str(p) for p in parts)
        return base


class JsonFormatter(logging.Formatter):
    """Formatter die één JSON object per regel schrijft."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "event": getattr(record, "event", "log"),
            "message": record.getMessage(),
            "data": getattr(record, "data", None),
        }
        return json.dumps(log_obj, default=str)


class PipelineLogger(LoggerService):
    """
    Logger die voldoet aan LoggerService interface.
    Console + optionele JSON file output.
    """

    def __init__(
        self,
        name: str = "btc_vol_bot",
        log_level: str | None = None,
        json_to_file: bool | None = None,
        log_dir: str | None = None,
    ) -> None:
        self._name = name
        self._logger = logging.getLogger(name)
        self._logger.setLevel(getattr(logging, log_level or LOG_LEVEL, logging.INFO))
        self._logger.propagate = False
        self._logger.handlers.clear()

        # Console handler - human readable
        console = logging.StreamHandler(sys.stdout)
        console.setLevel(logging.DEBUG)
        console.setFormatter(ConsoleFormatter())
        self._logger.addHandler(console)

        # File handler - JSON lines
        if json_to_file if json_to_file is not None else LOG_JSON_FILE:
            log_path = Path(log_dir or LOG_DIR)
            log_path.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(
                log_path / "pipeline.jsonl",
                encoding="utf-8",
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(JsonFormatter())
            self._logger.addHandler(file_handler)

    def log_event(self, event: str, data: dict[str, Any] | None = None) -> None:
        """Log een pipeline event."""
        extra = {"event": event, "data": _serialize(data) if data else None}
        self._logger.info(event, extra=extra)

    def log_trade(self, trade: Any, status: str) -> None:
        """Log trade (proposal of execution)."""
        data = {"status": status, "trade": _serialize(trade)}
        self._logger.info("trade", extra={"event": "trade", "data": data})

    def log_error(self, message: str, exception: BaseException | None = None) -> None:
        """Log error met optionele exception."""
        data = {"message": message}
        if exception:
            data["exception"] = str(exception)
            data["exception_type"] = type(exception).__name__
        self._logger.error(message, extra={"event": EVENT_ERROR, "data": data})
        if exception:
            self._logger.exception(exception)


# -----------------------------------------------------------------------------
# Pipeline event helpers
# -----------------------------------------------------------------------------

_logger: PipelineLogger | None = None


def get_logger() -> PipelineLogger:
    """Retourneer de globale pipeline logger."""
    global _logger
    if _logger is None:
        _logger = PipelineLogger()
    return _logger


def log_market_snapshot(snapshot: Any) -> None:
    """Log ontvangen market snapshot."""
    get_logger().log_event(
        EVENT_MARKET_SNAPSHOT,
        {
            "underlying": getattr(snapshot, "underlying", None),
            "spot_price": getattr(snapshot, "spot_price", None),
            "mark_iv_atm": getattr(snapshot, "mark_iv_atm", None),
            "rv_7d": getattr(snapshot, "rv_7d", None),
            "chain_size": len(getattr(snapshot, "options_chain", [])),
        },
    )


def log_signal(signal: Any) -> None:
    """Log gegenereerd signal."""
    get_logger().log_event(
        EVENT_SIGNAL_GENERATED,
        {
            "underlying": getattr(signal, "underlying", None),
            "action": getattr(signal, "action", None),
            "regime": getattr(signal, "regime", None),
            "signal_score": getattr(signal, "signal_score", None),
            "iv_rank": getattr(signal, "iv_rank", None),
        },
    )


def log_strategy_proposal(proposal: Any) -> None:
    """Log strategy proposal."""
    get_logger().log_event(
        EVENT_STRATEGY_PROPOSAL,
        {
            "proposal_id": getattr(proposal, "proposal_id", None),
            "strategy_name": getattr(proposal, "strategy_name", None),
            "legs_count": len(getattr(proposal, "legs", [])),
            "total_premium": getattr(proposal, "total_premium", None),
            "estimated_delta": getattr(proposal, "estimated_delta", None),
        },
    )


def log_risk_decision(decision: Any) -> None:
    """Log risk decision."""
    get_logger().log_event(
        EVENT_RISK_DECISION,
        {
            "proposal_id": getattr(decision, "proposal_id", None),
            "approved": getattr(decision, "approved", None),
            "checks_passed": getattr(decision, "checks_passed", None),
            "checks_failed": getattr(decision, "checks_failed", None),
            "reason": getattr(decision, "reason", None),
        },
    )


def log_error(message: str, exception: BaseException | None = None) -> None:
    """Log error met optionele exception."""
    get_logger().log_error(message, exception)


def log_execution_report(report: Any) -> None:
    """Log execution report."""
    get_logger().log_event(
        EVENT_EXECUTION_REPORT,
        {
            "order_id": getattr(report, "order_id", None),
            "instrument": getattr(report, "instrument_name", None),
            "side": getattr(report, "side", None),
            "fill_quantity": getattr(report, "fill_quantity", None),
            "fill_price": getattr(report, "fill_price", None),
            "status": getattr(report, "status", None),
        },
    )
