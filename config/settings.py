"""
Configuration settings and environment variables.
Centralizes all configurable parameters for the bot.
"""

# Signal engine thresholds
SIGNAL_IV_MIN_THRESHOLD = 0.45  # Min IV voor trade candidate
SIGNAL_IV_RV_SPREAD_MIN = 0.02  # Min IV - RV spread (volatility premium)

# Risk limits
RISK_MAX_PCT_PER_TRADE = 0.02  # Max 2% equity at risk per trade
RISK_MAX_OPEN_TRADES = 3  # Max 3 open strangles/strategies
RISK_MAX_MARGIN_PCT = 0.30  # Max 30% margin usage
RISK_MAX_PORTFOLIO_DELTA = 10.0  # Max |total_delta| in BTC

# Logging
LOG_LEVEL = "INFO"
LOG_JSON_FILE = True  # Schrijf JSON logs naar logs/
LOG_DIR = "logs"
