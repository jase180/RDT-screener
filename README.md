# RDT Screener

**Relative-strength Discretionary Trading Support Tool**

A modular Python application designed to filter market conditions and surface high-quality trading candidates for discretionary traders. The system evaluates overall market health before scanning for stocks with relative strength that are approaching technically interesting setups.

## Philosophy

This tool is built on three core principles:

1. **Market First**: Market conditions are evaluated before individual stocks. No alerts are generated when the market environment is unfavorable.

2. **Relative Strength**: Stocks are evaluated relative to the market (SPY), not in isolation. We want to see stocks that are outperforming.

3. **Human Decision Making**: Alerts indicate potential attention points, not trading decisions. Silence during poor conditions is expected and desirable.

## Features

- **Market Condition Analysis**: Evaluates SPY using VWAP, EMA alignment, and ATR to determine if conditions are favorable
- **Relative Strength Screening**: Identifies stocks outperforming the market with proper liquidity
- **Alert Generation**: Surfaces specific technical setups (VWAP pullbacks, reclaims, compression, etc.)
- **Tradier API Integration**: Ready to connect to live market data
- **Mock Data Mode**: Test and develop without API access
- **Modular Architecture**: Easy to extend and customize

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd RDT-screener

# Install dependencies
pip install -r requirements.txt
```

### Configuration

1. Edit `config.py` to set your preferences:
   - Add your Tradier API key (or set `USE_SANDBOX = True` for testing)
   - Customize technical parameters
   - Modify the watchlist

2. Or set environment variable:
```bash
export TRADIER_API_KEY="your-api-key-here"
```

### Running the Screener

```bash
# Using live data (requires Tradier API key)
python main.py

# Using mock data (for testing)
python main.py --mock

# Custom watchlist
python main.py --symbols AAPL MSFT GOOGL NVDA

# JSON output
python main.py --output json
```

## Project Structure

```
RDT-screener/
├── config.py              # Central configuration
├── main.py                # Entry point and orchestration
├── requirements.txt       # Dependencies
├── README.md
└── src/
    ├── data/
    │   └── market_data.py       # Data acquisition (Tradier API + Mock)
    ├── indicators/
    │   └── technicals.py        # Technical indicators (VWAP, EMA, ATR)
    ├── analysis/
    │   ├── market_condition.py  # Market health evaluation
    │   └── relative_strength.py # Relative strength vs SPY
    └── alerts/
        └── alert_engine.py      # Alert generation logic
```

## How It Works

### Workflow

1. **Market Condition Check**
   - Fetches SPY data
   - Calculates VWAP, 21/50 EMAs, ATR
   - Evaluates three conditions:
     - Price relative to VWAP
     - EMA alignment (21 > 50)
     - Volatility stability (no sharp ATR expansion)
   - If ANY condition fails → **STOP** (no alerts)

2. **Relative Strength Scan** (only if market is favorable)
   - Fetches data for watchlist
   - Compares each stock's performance to SPY
   - Filters by:
     - Outperformance threshold (default: +0.5%)
     - Liquidity (volume, dollar volume, price)

3. **Alert Generation**
   - Scans outperformers for technical setups:
     - **VWAP Pullback**: Stock pulling back toward VWAP from above
     - **VWAP Reclaim**: Stock reclaimed VWAP after being below
     - **Volatility Compression**: Range contraction after movement
     - **EMA Support**: Approaching 21 EMA support
     - **Breakout Setup**: Consolidating near recent highs

### Market Condition Logic

Market is considered **FAVORABLE** when:

```python
✓ SPY price >= VWAP (by configured threshold)
AND
✓ EMA(21) > EMA(50)  (if REQUIRE_EMA_ALIGNMENT = True)
AND
✓ Current ATR / Avg ATR < ATR_EXPANSION_THRESHOLD
```

If market is **UNFAVORABLE**, screening stops and returns no alerts.

### Relative Strength Calculation

RS Score = Weighted average of returns vs SPY across multiple periods

```
RS_10 = (Stock_Return_10bars - SPY_Return_10bars)
RS_20 = (Stock_Return_20bars - SPY_Return_20bars)
RS_50 = (Stock_Return_50bars - SPY_Return_50bars)

RS_Score = Weighted_Average(RS_10, RS_20, RS_50)
```

Stock qualifies as "outperforming" if:
- RS_Score >= MIN_RELATIVE_STRENGTH (default: 0.5%)
- Passes liquidity filters

## Configuration

All parameters are in `config.py`. Key settings:

### API Configuration
```python
TRADIER_API_KEY = ""      # Your API key
USE_SANDBOX = True        # Use sandbox for testing
```

### Technical Parameters
```python
EMA_SHORT_PERIOD = 21     # Short-term trend
EMA_LONG_PERIOD = 50      # Long-term trend
ATR_PERIOD = 14           # Volatility period
```

### Market Condition Criteria
```python
VWAP_THRESHOLD = 0.0              # SPY distance from VWAP
REQUIRE_EMA_ALIGNMENT = True      # Require 21 > 50
ATR_EXPANSION_THRESHOLD = 1.5     # Max ATR expansion ratio
```

### Relative Strength Criteria
```python
MIN_RELATIVE_STRENGTH = 0.5       # Minimum outperformance (%)
RS_LOOKBACK_PERIODS = [10, 20, 50]  # Comparison periods
MIN_AVERAGE_VOLUME = 500_000      # Liquidity filter
MIN_PRICE = 5.0                   # Price filter
```

### Alert Configuration
```python
VWAP_PROXIMITY_PERCENT = 0.3      # Alert distance from VWAP
VOLATILITY_COMPRESSION_RATIO = 0.7  # Range/ATR threshold
VWAP_RECLAIM_BARS = 3             # Bars to confirm reclaim
```

### Watchlist
```python
DEFAULT_WATCHLIST = [
    "AAPL", "MSFT", "GOOGL", ...
]
```

## Extending the System

The codebase is designed for extensibility. Here are common modifications:

### 1. Adding New Technical Indicators

Edit `src/indicators/technicals.py`:

```python
def calculate_custom_indicator(df: pd.DataFrame, period: int) -> pd.Series:
    """Your custom indicator logic."""
    # Your calculation
    return result

# Add to add_all_indicators() to make it available everywhere
```

### 2. Adding New Alert Types

Edit `src/alerts/alert_engine.py`:

```python
# 1. Add to AlertType enum
class AlertType(Enum):
    YOUR_ALERT = "your_alert"

# 2. Implement check method
def _check_your_alert(self, symbol, data, rs_result):
    # Your logic
    if condition_met:
        return Alert(...)
    return None

# 3. Add to scan_for_alerts()
alert_checks = [
    ...,
    self._check_your_alert
]
```

### 3. Custom Market Condition Logic

Edit `src/analysis/market_condition.py`:

```python
# Modify analyze() method to add new conditions
def analyze(self, spy_data):
    # ... existing code ...

    # Add your custom condition
    custom_check = self._your_custom_check(spy_data)
    checks.append(custom_check)

    # Overall favorability
    favorable = all(checks)
```

### 4. Different Data Sources

Implement new provider in `src/data/market_data.py`:

```python
class YourDataProvider:
    def get_intraday_bars(self, symbol, interval, lookback_bars):
        # Your data source logic
        return df  # Must return DataFrame with OHLCV columns

# Modify get_data_provider() to support it
```

### 5. Custom Watchlists

```python
# Option 1: In config.py
DEFAULT_WATCHLIST = ["YOUR", "SYMBOLS"]

# Option 2: Command line
python main.py --symbols YOUR SYMBOLS HERE

# Option 3: Programmatically
from main import RDTScreener
screener = RDTScreener()
custom_list = ["AAPL", "TSLA", "NVDA"]
results = screener.run(watchlist=custom_list)
```

### 6. Output Routing

Results can be routed anywhere. Edit `main.py`:

```python
def your_custom_output(results):
    # Send to database
    # Post to webhook
    # Send notification
    # etc.

# Add to output_results()
```

### 7. Backtesting (Future Extension)

The system is designed to support backtesting. To implement:

1. Create `src/backtest/` module
2. Use historical data instead of live
3. Run screening logic on each historical bar
4. Log alerts and track performance

```python
# Pseudocode for future implementation
for date in date_range:
    spy_data = get_historical_data("SPY", end_date=date)
    stock_data = get_historical_data(symbols, end_date=date)
    results = screener.run(...)
    log_results(results)
```

## Example Output

### Text Format

```
================================================================================
RDT SCREENER RESULTS
================================================================================
Timestamp: 2025-12-31T10:30:00

MARKET CONDITION:
  Status: FAVORABLE
  Reasons:
    - SPY above VWAP (0.45%)
    - EMA alignment bullish (21 > 50)
    - Volatility stable (ATR ratio: 1.12x)

RELATIVE STRENGTH STOCKS (8):
  NVDA: +2.34%
  AMD: +1.89%
  AVGO: +1.45%
  AAPL: +0.87%
  ...

ALERTS (3):
  [1] NVDA - vwap_reclaim
      Reclaimed VWAP (3 bars above). RS: +2.34%
  [2] AMD - vwap_pullback
      Pulling back to VWAP (0.28% away). RS: +1.89%
  [1] AVGO - breakout_setup
      Consolidating near highs (1.2% from high). RS: +1.45%

================================================================================
```

### JSON Format

```json
{
  "timestamp": "2025-12-31T10:30:00",
  "market_condition": {
    "favorable": true,
    "metrics": {
      "spy_price": 452.34,
      "spy_vwap": 450.12,
      ...
    }
  },
  "relative_strength": [...],
  "alerts": [...]
}
```

## Logging

The system uses Python's `logging` module. Configure in `config.py`:

```python
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
```

Logs show:
- Market condition evaluation
- Relative strength calculations
- Alert generation
- Data fetch status

## API Usage Notes

### Tradier API

- **Sandbox**: Free, uses simulated data (good for development)
- **Production**: Requires funded account, live market data
- **Rate Limits**: Be aware of API rate limits
- **Market Hours**: Data only available during market hours (9:30 AM - 4:00 PM ET)

### Mock Data

For development without API:
```bash
python main.py --mock
```

Mock data provider generates realistic synthetic data with:
- Proper OHLC relationships
- Volume patterns
- Trend characteristics

## Performance Considerations

- **Watchlist Size**: Larger watchlists = more API calls + longer runtime
- **Lookback Bars**: More bars = more data to process
- **Data Caching**: Consider caching data if running frequently
- **Rate Limits**: Space out API calls if hitting rate limits

## Best Practices

1. **Start with Mock Data**: Test configuration and logic before using live API
2. **Small Watchlist**: Start with 10-20 stocks, expand gradually
3. **Monitor Logs**: Use DEBUG level to understand system behavior
4. **Validate Alerts**: Always verify alerts with your own analysis
5. **Regular Updates**: Review and adjust parameters based on market conditions
6. **Paper Trade**: Test any generated signals with paper trading first

## Troubleshooting

### No Data Returned
- Check API key configuration
- Verify market hours (if using live data)
- Check symbol validity
- Review logs for specific errors

### Market Always Unfavorable
- Review market condition thresholds in `config.py`
- Check if SPY data is being fetched correctly
- Adjust `REQUIRE_EMA_ALIGNMENT` or `ATR_EXPANSION_THRESHOLD`

### No Alerts Generated
- Verify market is favorable first
- Lower `MIN_RELATIVE_STRENGTH` threshold
- Adjust alert proximity thresholds
- Check that stocks meet liquidity requirements

### API Errors
- Verify API key is correct
- Check rate limits
- Ensure market is open (for live data)
- Try sandbox mode first

## Future Enhancements

The architecture supports these planned features:

- [ ] **Backtesting Framework**: Test strategies on historical data
- [ ] **Signal Tagging**: Tag and track alerts over time
- [ ] **Performance Metrics**: Analyze alert success rates
- [ ] **Execution Interface**: Connect to broker API
- [ ] **Web Dashboard**: Visual interface for results
- [ ] **Database Storage**: Persist historical alerts and results
- [ ] **Multiple Timeframes**: Scan across different timeframes
- [ ] **Sector Analysis**: Analyze by sector/industry
- [ ] **Custom Scoring**: Rank stocks by composite scores

## License

[Your License Here]

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Disclaimer

This tool is for informational purposes only. It does not constitute financial advice.
All trading decisions should be made with proper due diligence and risk management.
Past performance does not guarantee future results.

## Support

For questions or issues:
- Open an issue on GitHub
- Review the code documentation
- Check the logs for detailed error messages

---

**Remember**: This is a discretionary trading support tool. The final decision is always yours.
