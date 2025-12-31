"""
Installation and setup verification script.
Run this to ensure everything is configured correctly.
"""

import sys
import importlib


def test_python_version():
    """Check Python version."""
    print("Testing Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"  ✗ Python {version.major}.{version.minor}.{version.micro} (need 3.8+)")
        return False


def test_dependencies():
    """Check required dependencies."""
    print("\nTesting dependencies...")

    required = {
        "pandas": "Data manipulation",
        "numpy": "Numerical operations",
        "requests": "HTTP requests",
        "dateutil": "Date utilities"
    }

    optional = {
        "talib": "Technical analysis (optional)"
    }

    all_ok = True

    for module, description in required.items():
        try:
            importlib.import_module(module)
            print(f"  ✓ {module:15} - {description}")
        except ImportError:
            print(f"  ✗ {module:15} - {description} (REQUIRED)")
            all_ok = False

    print("\nOptional dependencies:")
    for module, description in optional.items():
        try:
            importlib.import_module(module)
            print(f"  ✓ {module:15} - {description}")
        except ImportError:
            print(f"  ⚠ {module:15} - {description} (optional - can skip)")

    return all_ok


def test_imports():
    """Test project imports."""
    print("\nTesting project imports...")

    modules = [
        ("config", "Configuration"),
        ("main", "Main module"),
        ("src.data.market_data", "Data provider"),
        ("src.indicators.technicals", "Technical indicators"),
        ("src.analysis.market_condition", "Market condition analyzer"),
        ("src.analysis.relative_strength", "Relative strength analyzer"),
        ("src.alerts.alert_engine", "Alert engine"),
    ]

    all_ok = True
    for module, description in modules:
        try:
            importlib.import_module(module)
            print(f"  ✓ {module:35} - {description}")
        except ImportError as e:
            print(f"  ✗ {module:35} - {description}")
            print(f"      Error: {str(e)}")
            all_ok = False

    return all_ok


def test_mock_data():
    """Test mock data generation."""
    print("\nTesting mock data generation...")

    try:
        from src.data.market_data import MockDataProvider

        provider = MockDataProvider()
        data = provider.get_intraday_bars("SPY", lookback_bars=100)

        if len(data) == 100:
            print(f"  ✓ Mock data generated ({len(data)} bars)")
            print(f"      Columns: {', '.join(data.columns.tolist())}")
            return True
        else:
            print(f"  ✗ Expected 100 bars, got {len(data)}")
            return False

    except Exception as e:
        print(f"  ✗ Mock data generation failed: {str(e)}")
        return False


def test_indicators():
    """Test indicator calculations."""
    print("\nTesting indicator calculations...")

    try:
        from src.data.market_data import MockDataProvider
        from src.indicators.technicals import add_all_indicators

        provider = MockDataProvider()
        data = provider.get_intraday_bars("SPY", lookback_bars=100)
        data_with_indicators = add_all_indicators(data)

        required_cols = ["vwap", "ema_21", "ema_50", "atr"]
        missing = [col for col in required_cols if col not in data_with_indicators.columns]

        if not missing:
            print(f"  ✓ All indicators calculated")
            print(f"      Added: {', '.join(required_cols)}")
            return True
        else:
            print(f"  ✗ Missing indicators: {', '.join(missing)}")
            return False

    except Exception as e:
        print(f"  ✗ Indicator calculation failed: {str(e)}")
        return False


def test_market_condition():
    """Test market condition analysis."""
    print("\nTesting market condition analysis...")

    try:
        from src.data.market_data import MockDataProvider
        from src.analysis.market_condition import MarketConditionAnalyzer

        provider = MockDataProvider()
        spy_data = provider.get_intraday_bars("SPY", lookback_bars=100)

        analyzer = MarketConditionAnalyzer()
        condition = analyzer.analyze(spy_data)

        print(f"  ✓ Market condition analyzed")
        print(f"      Favorable: {condition.favorable}")
        print(f"      Reasons: {len(condition.reasons)}")
        return True

    except Exception as e:
        print(f"  ✗ Market condition analysis failed: {str(e)}")
        return False


def test_relative_strength():
    """Test relative strength analysis."""
    print("\nTesting relative strength analysis...")

    try:
        from src.data.market_data import MockDataProvider
        from src.analysis.relative_strength import RelativeStrengthAnalyzer

        provider = MockDataProvider()
        spy_data = provider.get_intraday_bars("SPY", lookback_bars=100)
        stock_data = provider.get_intraday_bars("AAPL", lookback_bars=100)

        analyzer = RelativeStrengthAnalyzer()
        result = analyzer.analyze(stock_data, spy_data, "AAPL")

        print(f"  ✓ Relative strength calculated")
        print(f"      Symbol: {result.symbol}")
        print(f"      RS Score: {result.rs_score:+.2f}%")
        return True

    except Exception as e:
        print(f"  ✗ Relative strength analysis failed: {str(e)}")
        return False


def test_alert_generation():
    """Test alert generation."""
    print("\nTesting alert generation...")

    try:
        from src.data.market_data import MockDataProvider
        from src.analysis.relative_strength import RelativeStrengthAnalyzer
        from src.alerts.alert_engine import AlertEngine

        provider = MockDataProvider()
        spy_data = provider.get_intraday_bars("SPY", lookback_bars=100)

        # Analyze a few stocks
        analyzer = RelativeStrengthAnalyzer()
        stock_data_dict = {}
        rs_results = []

        for symbol in ["AAPL", "MSFT", "NVDA"]:
            stock_data = provider.get_intraday_bars(symbol, lookback_bars=100)
            stock_data_dict[symbol] = stock_data
            rs_result = analyzer.analyze(stock_data, spy_data, symbol)
            rs_results.append(rs_result)

        # Generate alerts
        engine = AlertEngine()
        alerts = engine.scan_for_alerts(rs_results, stock_data_dict)

        print(f"  ✓ Alert generation completed")
        print(f"      Stocks analyzed: {len(rs_results)}")
        print(f"      Alerts generated: {len(alerts)}")
        return True

    except Exception as e:
        print(f"  ✗ Alert generation failed: {str(e)}")
        return False


def test_full_workflow():
    """Test complete workflow."""
    print("\nTesting complete workflow...")

    try:
        from main import RDTScreener

        screener = RDTScreener(use_mock_data=True)
        results = screener.run(watchlist=["AAPL", "MSFT", "GOOGL"])

        print(f"  ✓ Full workflow completed")
        print(f"      Market favorable: {results['market_condition']['favorable']}")
        print(f"      Symbols scanned: {results['summary'].get('symbols_scanned', 0)}")
        print(f"      Alerts: {results['summary'].get('alerts', 0)}")
        return True

    except Exception as e:
        print(f"  ✗ Full workflow failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("=" * 80)
    print("RDT SCREENER - INSTALLATION TEST")
    print("=" * 80)

    tests = [
        test_python_version,
        test_dependencies,
        test_imports,
        test_mock_data,
        test_indicators,
        test_market_condition,
        test_relative_strength,
        test_alert_generation,
        test_full_workflow,
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"\n  ✗ Test failed with exception: {str(e)}")
            results.append(False)

    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    passed = sum(results)
    total = len(results)

    print(f"Passed: {passed}/{total}")

    if all(results):
        print("\n✓ All tests passed! Installation is complete and working.")
        print("\nNext steps:")
        print("  1. Review config.py and customize parameters")
        print("  2. Add your Tradier API key (or use mock data)")
        print("  3. Run: python main.py --mock")
        print("  4. Read QUICKSTART.md for more details")
    else:
        print("\n✗ Some tests failed. Please check the errors above.")
        print("\nTroubleshooting:")
        print("  1. Ensure all dependencies are installed: pip install -r requirements.txt")
        print("  2. Check Python version (3.8+ required)")
        print("  3. Review error messages for specific issues")

    print("=" * 80)

    return all(results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
