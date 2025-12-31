"""
Example usage of RDT Screener.
Demonstrates programmatic usage and customization.
"""

from main import RDTScreener
from src.analysis.market_condition import MarketConditionAnalyzer
from src.alerts.alert_engine import filter_alerts_by_priority
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_basic_scan():
    """Basic screening with default settings."""
    print("\n" + "="*80)
    print("EXAMPLE 1: Basic Scan")
    print("="*80)

    # Create screener with mock data
    screener = RDTScreener(use_mock_data=True)

    # Run screening
    results = screener.run()

    # Output results
    screener.output_results(results, output_format="text")


def example_custom_watchlist():
    """Screening with custom watchlist."""
    print("\n" + "="*80)
    print("EXAMPLE 2: Custom Watchlist")
    print("="*80)

    screener = RDTScreener(use_mock_data=True)

    # Define custom watchlist
    tech_stocks = ["AAPL", "MSFT", "GOOGL", "NVDA", "AMD", "TSLA"]

    results = screener.run(watchlist=tech_stocks)

    # Process results programmatically
    if results["market_condition"]["favorable"]:
        print(f"\n✓ Market is favorable")
        print(f"  Found {results['summary']['outperformers']} outperformers")
        print(f"  Generated {results['summary']['alerts']} alerts")

        # Get high-priority alerts only
        all_alerts = results["alerts"]
        high_priority = [a for a in all_alerts if a["priority"] == 1]

        if high_priority:
            print(f"\n  HIGH PRIORITY ALERTS ({len(high_priority)}):")
            for alert in high_priority:
                print(f"    {alert['symbol']}: {alert['message']}")
    else:
        print("\n✗ Market is unfavorable - no scan performed")


def example_market_analysis_only():
    """Just analyze market condition without scanning stocks."""
    print("\n" + "="*80)
    print("EXAMPLE 3: Market Analysis Only")
    print("="*80)

    from src.data.market_data import get_data_provider
    import config

    # Get data
    data_provider = get_data_provider(use_mock=True)
    spy_data = data_provider.get_intraday_bars(
        config.MARKET_PROXY,
        interval=config.TIMEFRAME,
        lookback_bars=config.LOOKBACK_BARS
    )

    # Analyze market
    analyzer = MarketConditionAnalyzer()
    condition = analyzer.analyze(spy_data)

    # Display results
    print(f"\nMarket Status: {'FAVORABLE' if condition.favorable else 'UNFAVORABLE'}")
    print(f"Timestamp: {condition.timestamp}")
    print(f"\nMetrics:")
    for key, value in condition.metrics.items():
        print(f"  {key}: {value}")
    print(f"\nReasons:")
    for reason in condition.reasons:
        print(f"  - {reason}")


def example_custom_processing():
    """Custom processing of results."""
    print("\n" + "="*80)
    print("EXAMPLE 4: Custom Result Processing")
    print("="*80)

    screener = RDTScreener(use_mock_data=True)
    results = screener.run()

    if not results["market_condition"]["favorable"]:
        print("Market unfavorable - stopping")
        return

    # Get stocks with RS > 1.5%
    strong_stocks = [
        rs for rs in results["relative_strength"]
        if rs["rs_score"] > 1.5
    ]

    print(f"\nStocks with RS > 1.5%: {len(strong_stocks)}")
    for stock in strong_stocks:
        print(f"  {stock['symbol']}: {stock['rs_score']:+.2f}%")
        # Access detailed metrics
        if stock['metrics']['distance_from_vwap_pct'] > 0:
            print(f"    Above VWAP: {stock['metrics']['distance_from_vwap_pct']:.2f}%")

    # Group alerts by type
    alerts_by_type = {}
    for alert in results["alerts"]:
        alert_type = alert["alert_type"]
        if alert_type not in alerts_by_type:
            alerts_by_type[alert_type] = []
        alerts_by_type[alert_type].append(alert)

    print(f"\nAlerts by type:")
    for alert_type, alerts in alerts_by_type.items():
        print(f"  {alert_type}: {len(alerts)}")


def example_notification_integration():
    """Simulate sending alerts to external system."""
    print("\n" + "="*80)
    print("EXAMPLE 5: Alert Notification (Simulated)")
    print("="*80)

    screener = RDTScreener(use_mock_data=True)
    results = screener.run()

    # Only send if market is favorable and there are alerts
    if results["market_condition"]["favorable"] and results["alerts"]:
        # Simulate sending to external system
        # In real usage, this could be:
        # - Email notification
        # - Slack/Discord webhook
        # - Database insertion
        # - SMS alert
        # - Push notification

        for alert in results["alerts"]:
            if alert["priority"] == 1:  # Only P1 alerts
                notification = {
                    "title": f"{alert['symbol']} - {alert['alert_type']}",
                    "message": alert["message"],
                    "timestamp": alert["timestamp"],
                    "data": alert["metrics"]
                }

                # Simulate sending
                print(f"\n[SEND NOTIFICATION]")
                print(f"  {notification['title']}")
                print(f"  {notification['message']}")

                # In real implementation:
                # send_to_slack(notification)
                # send_email(notification)
                # etc.


def example_scheduled_scan():
    """Simulate a scheduled scan (e.g., every 5 minutes during market hours)."""
    print("\n" + "="*80)
    print("EXAMPLE 6: Scheduled Scan Simulation")
    print("="*80)

    import time
    from datetime import datetime

    def is_market_hours():
        """Check if current time is during market hours (9:30 AM - 4:00 PM ET)."""
        # Simplified - in production, handle timezone properly
        now = datetime.now()
        return 9 <= now.hour < 16

    # Simulate a few scan iterations
    iterations = 3

    for i in range(iterations):
        print(f"\n--- Scan {i+1}/{iterations} at {datetime.now()} ---")

        if not is_market_hours():
            print("Outside market hours - skipping")
            continue

        screener = RDTScreener(use_mock_data=True)
        results = screener.run()

        # Quick summary
        summary = results["summary"]
        print(f"Status: {summary.get('status')}")
        if summary.get('market_favorable'):
            print(f"Alerts: {summary.get('alerts', 0)}")

        # In real implementation:
        # - Store results in database
        # - Compare to previous scan
        # - Send notifications for new alerts
        # - Update dashboard

        # Sleep before next iteration (simulated)
        if i < iterations - 1:
            print("Waiting for next scan...")
            time.sleep(2)  # In production: 300 seconds (5 minutes)


if __name__ == "__main__":
    """Run all examples."""

    print("\n")
    print("*" * 80)
    print("RDT SCREENER - USAGE EXAMPLES")
    print("*" * 80)

    # Run examples
    example_basic_scan()
    example_custom_watchlist()
    example_market_analysis_only()
    example_custom_processing()
    example_notification_integration()
    example_scheduled_scan()

    print("\n" + "*" * 80)
    print("Examples complete!")
    print("*" * 80 + "\n")
