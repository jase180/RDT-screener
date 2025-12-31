# RDT Screener - Project Summary

## Overview

A modular Python application for discretionary traders that filters market conditions and surfaces high-quality trading candidates based on relative strength analysis.

**Core Philosophy**: Market conditions are evaluated first. Individual stocks are only analyzed when the market is favorable. Alerts indicate attention points, not trading decisions.

## Project Structure

```
RDT-screener/
├── config.py                      # Central configuration (all parameters)
├── main.py                        # Main entry point and orchestrator
├── example_usage.py               # Usage examples and demonstrations
├── requirements.txt               # Python dependencies
├── README.md                      # Full documentation
├── QUICKSTART.md                  # 5-minute setup guide
├── .gitignore                     # Git ignore rules
├── .env.example                   # Environment variable template
│
└── src/
    ├── data/
    │   └── market_data.py         # Tradier API + Mock data provider
    │
    ├── indicators/
    │   └── technicals.py          # VWAP, EMA, ATR, RSI, etc.
    │
    ├── analysis/
    │   ├── market_condition.py    # SPY-based market health evaluation
    │   └── relative_strength.py   # Stock vs SPY performance comparison
    │
    └── alerts/
        ├── alert_engine.py        # Alert generation logic
        └── output.py              # Alert formatting utilities
```

## Module Descriptions

### Core Modules

#### `config.py`
- **Purpose**: Single source of truth for all configuration
- **Contains**: API settings, technical parameters, thresholds, watchlists
- **Design**: Easy to modify without touching code

#### `main.py`
- **Purpose**: Orchestrates the full screening workflow
- **Flow**:
  1. Fetch SPY data
  2. Evaluate market conditions
  3. If favorable → scan watchlist for relative strength
  4. Generate alerts for interesting setups
  5. Output results
- **Usage**: Command-line interface + programmatic API

### Data Layer

#### `src/data/market_data.py`
- **Purpose**: Abstract data acquisition
- **Providers**:
  - `TradierDataProvider`: Live/sandbox market data via Tradier API
  - `MockDataProvider`: Synthetic data for testing
- **Interface**: Standardized DataFrame output (OHLCV)
- **Extensibility**: Easy to add new data sources

### Indicators Layer

#### `src/indicators/technicals.py`
- **Purpose**: Technical indicator calculations
- **Indicators**:
  - VWAP (Volume-Weighted Average Price)
  - EMA (Exponential Moving Average)
  - ATR (Average True Range)
  - SMA, Bollinger Bands, RSI
- **Design**: Pure functions, composable, transparent
- **Helper Functions**: Consolidation detection, VWAP/EMA checks

### Analysis Layer

#### `src/analysis/market_condition.py`
- **Purpose**: Determine if market is favorable for trading
- **Evaluates**:
  - SPY price relative to VWAP
  - EMA alignment (21 > 50)
  - Volatility stability (ATR behavior)
- **Output**: `MarketCondition` object with boolean flag + supporting metrics
- **Design Principle**: Conservative - any failed check = unfavorable

#### `src/analysis/relative_strength.py`
- **Purpose**: Identify stocks outperforming the market
- **Calculates**: RS score = Stock performance - SPY performance (multiple periods)
- **Filters**:
  - Minimum relative strength threshold
  - Liquidity (volume, dollar volume)
  - Price minimums
- **Output**: `RelativeStrengthResult` objects, sorted by RS score

### Alert Layer

#### `src/alerts/alert_engine.py`
- **Purpose**: Generate alerts for specific technical setups
- **Alert Types**:
  - **VWAP Pullback**: Stock approaching VWAP from above
  - **VWAP Reclaim**: Stock reclaimed VWAP after being below
  - **Volatility Compression**: Range contraction after movement
  - **EMA Support**: Approaching 21 EMA level
  - **Breakout Setup**: Consolidating near highs
- **Design**: Each alert type = separate check function
- **Priorities**: P1 (high) to P3 (low)

#### `src/alerts/output.py`
- **Purpose**: Format and export alerts
- **Formats**: JSON, CSV, Markdown, HTML, Text
- **Features**: Alert logger for persistence, history tracking

## Workflow

### High-Level Flow

```
1. MARKET CONDITION CHECK
   ├─ Fetch SPY data
   ├─ Calculate indicators (VWAP, EMAs, ATR)
   ├─ Evaluate three conditions
   └─ FAVORABLE?
      ├─ YES → Continue to step 2
      └─ NO  → STOP (no alerts, return early)

2. RELATIVE STRENGTH SCAN
   ├─ Fetch watchlist data
   ├─ Calculate RS vs SPY for each stock
   ├─ Apply liquidity filters
   └─ Identify outperformers

3. ALERT GENERATION
   ├─ Scan outperformers for setups
   ├─ Check each alert condition
   └─ Return prioritized alerts

4. OUTPUT
   ├─ Format results (JSON/Text)
   └─ Display or save
```

### Decision Tree

```
Is market favorable?
├─ NO → Return "Market unfavorable" (no scan)
└─ YES → Continue
    │
    Are there outperformers?
    ├─ NO → Return "No relative strength" (no alerts)
    └─ YES → Continue
        │
        Do any match alert criteria?
        ├─ NO → Return "No setups found"
        └─ YES → Generate and return alerts
```

## Key Design Decisions

### 1. Market-First Approach
**Rationale**: Prevents chasing setups in poor market conditions. Most discretionary trading profits come from favorable environments.

### 2. Relative Strength Focus
**Rationale**: Outperforming stocks tend to continue outperforming. We want to be in the leaders, not the laggards.

### 3. Modular Architecture
**Rationale**: Each component has a single responsibility. Easy to test, extend, and modify independently.

### 4. Configuration Isolation
**Rationale**: All magic numbers in one place. Non-technical users can tune parameters without touching code.

### 5. Alerts, Not Signals
**Rationale**: Preserves human judgment. Tool surfaces opportunities; human validates and decides.

### 6. Mock Data Support
**Rationale**: Enables development and testing without API access or cost.

## Extension Points

The system is designed to be extended. Common modifications:

1. **New Indicators**: Add to `src/indicators/technicals.py`
2. **New Alert Types**: Extend `AlertEngine` in `src/alerts/alert_engine.py`
3. **Custom Market Conditions**: Modify `MarketConditionAnalyzer.analyze()`
4. **Different Data Sources**: Implement new provider in `src/data/market_data.py`
5. **Backtesting**: Create new module that replays historical data
6. **Notifications**: Integrate in `main.py` output methods
7. **Database Storage**: Add persistence layer for results/alerts
8. **Web Interface**: Build frontend that calls `RDTScreener.run()`

## Configuration Highlights

### Market Condition
```python
VWAP_THRESHOLD = 0.0               # SPY must be at/above VWAP
REQUIRE_EMA_ALIGNMENT = True       # 21 EMA > 50 EMA required
ATR_EXPANSION_THRESHOLD = 1.5      # Max ATR expansion allowed
```

### Relative Strength
```python
MIN_RELATIVE_STRENGTH = 0.5        # Minimum outperformance (%)
RS_LOOKBACK_PERIODS = [10, 20, 50] # Multiple timeframes
MIN_AVERAGE_VOLUME = 500_000       # Liquidity filter
```

### Alerts
```python
VWAP_PROXIMITY_PERCENT = 0.3       # Distance to VWAP for alert
VOLATILITY_COMPRESSION_RATIO = 0.7 # Range/ATR threshold
VWAP_RECLAIM_BARS = 3              # Bars to confirm reclaim
```

## Usage Patterns

### Basic Command-Line
```bash
python main.py                     # Live data
python main.py --mock              # Test mode
python main.py --symbols AAPL TSLA # Custom watchlist
python main.py --output json       # JSON format
```

### Programmatic
```python
from main import RDTScreener

screener = RDTScreener(use_mock_data=False)
results = screener.run(watchlist=["AAPL", "MSFT"])

if results["market_condition"]["favorable"]:
    for alert in results["alerts"]:
        print(alert["symbol"], alert["message"])
```

### Scheduled Scanning
```python
# Run every 5 minutes during market hours
import schedule

def scan():
    screener = RDTScreener()
    results = screener.run()
    # Process results...

schedule.every(5).minutes.do(scan)
```

## Output Examples

### Favorable Market
```
MARKET CONDITION: FAVORABLE
  - SPY above VWAP (0.45%)
  - EMA alignment bullish (21 > 50)
  - Volatility stable (ATR ratio: 1.12x)

RELATIVE STRENGTH STOCKS: 8
  NVDA: +2.34%
  AMD: +1.89%
  ...

ALERTS: 3
  [P1] NVDA - vwap_reclaim
       Reclaimed VWAP (3 bars above). RS: +2.34%
```

### Unfavorable Market
```
MARKET CONDITION: UNFAVORABLE
  - SPY below VWAP (-0.23%)

STATUS: Screening halted due to unfavorable market conditions
```

## Dependencies

- `pandas`: Data manipulation
- `numpy`: Numerical operations
- `requests`: API calls
- `python-dateutil`: Date handling
- `python-dotenv`: Environment variables

Optional:
- `ta-lib`: Advanced technical analysis (system-level install required)

## Future Enhancements

Planned features (architecture supports):

- [ ] Backtesting framework
- [ ] Signal performance tracking
- [ ] Database integration (PostgreSQL/MongoDB)
- [ ] Web dashboard (Flask/Streamlit)
- [ ] Multiple timeframe analysis
- [ ] Sector/industry filtering
- [ ] Position sizing recommendations
- [ ] Risk management integration
- [ ] Broker API execution (IB, Alpaca, etc.)
- [ ] Machine learning for pattern recognition

## Testing Strategy

1. **Unit Tests**: Test individual indicator calculations
2. **Integration Tests**: Test full workflow with mock data
3. **Validation Tests**: Compare output to manual analysis
4. **Backtest Validation**: Verify historical performance (future)

## Performance Considerations

- **API Rate Limits**: Tradier has rate limits - monitor usage
- **Watchlist Size**: ~20 stocks = ~21 API calls (1 for SPY + 20 stocks)
- **Execution Time**: Mock data: <1s, Live API: 5-10s (depends on network)
- **Memory Usage**: Minimal - operates on small DataFrames

## Best Practices

1. **Start with mock data** to understand behavior
2. **Small watchlist** initially (10-15 stocks)
3. **Monitor logs** (set LOG_LEVEL = DEBUG)
4. **Validate alerts** manually before acting
5. **Paper trade** signals before live trading
6. **Regular parameter review** based on market regime

## Support & Documentation

- **README.md**: Full documentation
- **QUICKSTART.md**: 5-minute setup
- **example_usage.py**: Code examples
- **Inline docstrings**: Every function documented
- **Config comments**: Every parameter explained

## Summary

RDT Screener is a production-ready, extensible tool for discretionary traders. It implements a systematic approach to opportunity identification while preserving human judgment in the decision-making process. The modular architecture makes it easy to customize and extend for specific trading styles and requirements.

**Key Strength**: Prevents bad trades by filtering out unfavorable conditions before looking at individual stocks.

**Primary Use Case**: Daily/intraday scanning during market hours to surface high-probability setups in strong stocks.

**Target User**: Discretionary traders who want systematic filtering but manual execution.
