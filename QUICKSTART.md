# Quick Start Guide

Get up and running with RDT Screener in 5 minutes.

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: If you encounter issues with `ta-lib`, you can comment it out in `requirements.txt` - it's optional.

## 2. Test with Mock Data

Run the screener immediately with synthetic data (no API key needed):

```bash
python main.py --mock
```

This will:
- Generate mock SPY data
- Evaluate market conditions
- Scan default watchlist
- Generate alerts if conditions are favorable

## 3. View Examples

See various usage patterns:

```bash
python example_usage.py
```

This demonstrates:
- Basic scanning
- Custom watchlists
- Market analysis only
- Custom processing
- Alert notifications
- Scheduled scans

## 4. Connect to Tradier API

### Get API Key

1. Sign up at [Tradier](https://tradier.com)
2. Get your API key from the dashboard
3. Start with sandbox mode (free)

### Configure

Option 1 - Environment variable:
```bash
export TRADIER_API_KEY="your_key_here"
python main.py
```

Option 2 - Config file:
```python
# In config.py
TRADIER_API_KEY = "your_key_here"
USE_SANDBOX = True  # or False for production
```

Option 3 - .env file:
```bash
cp .env.example .env
# Edit .env and add your key
```

### Run with Live Data

```bash
python main.py
```

## 5. Customize Configuration

Edit `config.py` to adjust:

```python
# Watchlist
DEFAULT_WATCHLIST = ["AAPL", "MSFT", "GOOGL", ...]

# Technical parameters
EMA_SHORT_PERIOD = 21
EMA_LONG_PERIOD = 50
ATR_PERIOD = 14

# Market condition thresholds
VWAP_THRESHOLD = 0.0
REQUIRE_EMA_ALIGNMENT = True
ATR_EXPANSION_THRESHOLD = 1.5

# Relative strength criteria
MIN_RELATIVE_STRENGTH = 0.5
MIN_AVERAGE_VOLUME = 500_000

# Alert thresholds
VWAP_PROXIMITY_PERCENT = 0.3
VOLATILITY_COMPRESSION_RATIO = 0.7
```

## Common Commands

```bash
# Mock data (testing)
python main.py --mock

# Custom watchlist
python main.py --symbols AAPL MSFT NVDA AMD

# JSON output
python main.py --output json

# Text output
python main.py --output text

# With live API
python main.py
```

## Understanding Output

### Market Favorable
```
MARKET CONDITION:
  Status: FAVORABLE
  Reasons:
    - SPY above VWAP (0.45%)
    - EMA alignment bullish (21 > 50)
    - Volatility stable (ATR ratio: 1.12x)

RELATIVE STRENGTH STOCKS (8):
  NVDA: +2.34%
  AMD: +1.89%
  ...

ALERTS (3):
  [1] NVDA - vwap_reclaim
      Reclaimed VWAP (3 bars above). RS: +2.34%
```

✅ **Actionable**: Review alerts, validate setups, consider trades

### Market Unfavorable
```
MARKET CONDITION:
  Status: UNFAVORABLE
  Reasons:
    - SPY below VWAP (-0.23%)

STATUS: Market conditions unfavorable - no stocks scanned
```

✅ **Actionable**: Stay patient, wait for better conditions

## Next Steps

1. **Backtest** your parameters with historical data (future feature)
2. **Monitor** alerts in real-time during market hours
3. **Customize** alert types for your trading style
4. **Integrate** with your trading workflow (notifications, logging, etc.)
5. **Paper trade** any signals before using real money

## Troubleshooting

**No data returned?**
- Check API key is set correctly
- Verify market hours (9:30 AM - 4:00 PM ET)
- Try `--mock` flag first

**Market always unfavorable?**
- Review `config.py` thresholds
- Check SPY data is loading correctly
- Adjust `ATR_EXPANSION_THRESHOLD` or disable `REQUIRE_EMA_ALIGNMENT`

**No alerts generated?**
- Ensure market is favorable first
- Lower `MIN_RELATIVE_STRENGTH` threshold
- Adjust alert proximity thresholds

## Support

- Read the full [README.md](README.md) for detailed documentation
- Check [example_usage.py](example_usage.py) for code samples
- Review logs for detailed error messages

---

**Remember**: This tool surfaces opportunities for your review. Always validate setups manually before trading.
