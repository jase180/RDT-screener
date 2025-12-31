"""
Configuration module for RDT Screener.
Isolates all configuration values for easy modification and extension.
"""

# ============================================================================
# API Configuration
# ============================================================================
TRADIER_API_KEY = ""  # Set your Tradier API key here or via environment variable
TRADIER_BASE_URL = "https://api.tradier.com/v1"
TRADIER_SANDBOX_URL = "https://sandbox.tradier.com/v1"
USE_SANDBOX = True  # Set to False for production

# ============================================================================
# Market Proxy
# ============================================================================
MARKET_PROXY = "SPY"  # Symbol used as market benchmark

# ============================================================================
# Timeframe Settings
# ============================================================================
TIMEFRAME = "5min"  # Primary analysis timeframe
LOOKBACK_BARS = 100  # Number of bars to fetch for analysis

# ============================================================================
# Technical Indicator Parameters
# ============================================================================
# Moving Averages
EMA_SHORT_PERIOD = 21  # Short-term trend
EMA_LONG_PERIOD = 50   # Long-term trend

# Volatility
ATR_PERIOD = 14  # Average True Range period

# ============================================================================
# Market Condition Criteria
# ============================================================================
# Price relative to VWAP
VWAP_THRESHOLD = 0.0  # SPY must be above VWAP (0 = at VWAP, positive = above)

# EMA alignment
REQUIRE_EMA_ALIGNMENT = True  # 21 EMA must be above 50 EMA

# ATR expansion threshold
ATR_EXPANSION_THRESHOLD = 1.5  # Current ATR / Average ATR - flags sharp volatility spikes

# ============================================================================
# Relative Strength Criteria
# ============================================================================
# Performance comparison periods (in bars)
RS_LOOKBACK_PERIODS = [10, 20, 50]  # Multiple timeframes for RS calculation

# Minimum relative strength vs SPY (percentage points)
MIN_RELATIVE_STRENGTH = 0.5  # Stock must outperform SPY by at least 0.5%

# Volume and liquidity filters
MIN_AVERAGE_VOLUME = 500_000  # Minimum average daily volume
MIN_DOLLAR_VOLUME = 5_000_000  # Minimum average daily dollar volume
MIN_PRICE = 5.0  # Minimum stock price

# ============================================================================
# Alert Configuration
# ============================================================================
# VWAP proximity threshold
VWAP_PROXIMITY_PERCENT = 0.3  # Alert when price is within 0.3% of VWAP

# Volatility compression criteria
VOLATILITY_COMPRESSION_RATIO = 0.7  # Current range / ATR - lower = more compressed

# VWAP reclaim criteria
VWAP_RECLAIM_BARS = 3  # Must stay above VWAP for this many bars

# ============================================================================
# Stock Universe
# ============================================================================
# Default watchlist (can be extended or loaded from file)
DEFAULT_WATCHLIST = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
    "TSLA", "META", "AMD", "NFLX", "AVGO",
    "COST", "ABNB", "COIN", "SHOP", "SQ",
    "PLTR", "CRWD", "NET", "SNOW", "DDOG"
]

# ============================================================================
# Output Configuration
# ============================================================================
ALERT_OUTPUT_FORMAT = "json"  # json, csv, or text
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
ENABLE_CONSOLE_OUTPUT = True
ENABLE_FILE_OUTPUT = False
OUTPUT_DIRECTORY = "output"

# ============================================================================
# Extension Points
# ============================================================================
# These flags enable future functionality
ENABLE_BACKTESTING = False
ENABLE_SIGNAL_TAGGING = False
ENABLE_EXECUTION = False
