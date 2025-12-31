"""
RDT Screener - Main entry point.
Discretionary trading support tool for filtering market conditions and surfacing candidates.

This tool evaluates market conditions and identifies stocks with relative strength
that are approaching technically interesting areas.
"""

import logging
import json
import sys
from datetime import datetime
from typing import List, Dict
import os

import config
from src.data.market_data import get_data_provider, MarketDataError
from src.analysis.market_condition import MarketConditionAnalyzer
from src.analysis.relative_strength import RelativeStrengthAnalyzer
from src.alerts.alert_engine import AlertEngine

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RDTScreener:
    """
    Main screener orchestrator.

    Coordinates the full workflow:
    1. Fetch market data (SPY)
    2. Evaluate market conditions
    3. If favorable, scan stocks for relative strength
    4. Generate alerts for interesting setups
    """

    def __init__(self, use_mock_data: bool = False):
        """
        Initialize the screener.

        Args:
            use_mock_data: If True, uses mock data instead of live API
        """
        self.data_provider = get_data_provider(use_mock=use_mock_data)
        self.market_analyzer = MarketConditionAnalyzer()
        self.rs_analyzer = RelativeStrengthAnalyzer()
        self.alert_engine = AlertEngine()

        logger.info("=" * 60)
        logger.info("RDT Screener initialized")
        logger.info(f"  Data source: {'MOCK' if use_mock_data else 'Tradier API'}")
        logger.info(f"  Market proxy: {config.MARKET_PROXY}")
        logger.info(f"  Watchlist size: {len(config.DEFAULT_WATCHLIST)}")
        logger.info("=" * 60)

    def run(self, watchlist: List[str] = None) -> Dict:
        """
        Execute the full screening workflow.

        Args:
            watchlist: List of symbols to screen (uses DEFAULT_WATCHLIST if None)

        Returns:
            Dictionary with screening results
        """
        watchlist = watchlist or config.DEFAULT_WATCHLIST

        logger.info(f"Starting screening run at {datetime.now()}")
        logger.info(f"Analyzing {len(watchlist)} symbols")

        results = {
            "timestamp": datetime.now().isoformat(),
            "market_condition": None,
            "relative_strength": [],
            "alerts": [],
            "summary": {}
        }

        # Step 1: Fetch and analyze SPY (market condition)
        logger.info("-" * 60)
        logger.info("STEP 1: Market Condition Analysis")
        logger.info("-" * 60)

        try:
            spy_data = self.data_provider.get_intraday_bars(
                config.MARKET_PROXY,
                interval=config.TIMEFRAME,
                lookback_bars=config.LOOKBACK_BARS
            )

            if spy_data.empty:
                logger.error("Failed to fetch SPY data")
                results["summary"]["error"] = "Failed to fetch market data"
                return results

            market_condition = self.market_analyzer.analyze(spy_data)
            results["market_condition"] = market_condition.to_dict()

            logger.info(f"Market condition: {market_condition}")
            for reason in market_condition.reasons:
                logger.info(f"  - {reason}")

        except MarketDataError as e:
            logger.error(f"Market data error: {str(e)}")
            results["summary"]["error"] = str(e)
            return results

        # Step 2: If market is unfavorable, stop here
        if not market_condition.favorable:
            logger.warning("Market conditions are UNFAVORABLE - stopping scan")
            logger.info("No alerts will be generated in unfavorable conditions")
            results["summary"]["status"] = "MARKET_UNFAVORABLE"
            results["summary"]["message"] = "Screening halted due to unfavorable market conditions"
            return results

        logger.info("Market conditions are FAVORABLE - proceeding with stock scan")

        # Step 3: Fetch data for watchlist
        logger.info("-" * 60)
        logger.info("STEP 2: Fetching Watchlist Data")
        logger.info("-" * 60)

        stock_data_dict = {}
        failed_symbols = []

        for symbol in watchlist:
            try:
                data = self.data_provider.get_intraday_bars(
                    symbol,
                    interval=config.TIMEFRAME,
                    lookback_bars=config.LOOKBACK_BARS
                )
                if not data.empty:
                    stock_data_dict[symbol] = data
                    logger.debug(f"  ✓ {symbol}: {len(data)} bars")
                else:
                    failed_symbols.append(symbol)
                    logger.warning(f"  ✗ {symbol}: No data")
            except MarketDataError as e:
                failed_symbols.append(symbol)
                logger.warning(f"  ✗ {symbol}: {str(e)}")

        logger.info(f"Fetched data for {len(stock_data_dict)}/{len(watchlist)} symbols")
        if failed_symbols:
            logger.info(f"Failed: {', '.join(failed_symbols)}")

        # Step 4: Analyze relative strength
        logger.info("-" * 60)
        logger.info("STEP 3: Relative Strength Analysis")
        logger.info("-" * 60)

        rs_results = self.rs_analyzer.analyze_universe(stock_data_dict, spy_data)
        outperformers = [r for r in rs_results if r.outperforming]

        logger.info(f"Found {len(outperformers)} stocks with relative strength:")
        for rs in outperformers[:10]:  # Show top 10
            logger.info(f"  {rs.symbol}: {rs.rs_score:+.2f}%")

        if len(outperformers) > 10:
            logger.info(f"  ... and {len(outperformers) - 10} more")

        results["relative_strength"] = [r.to_dict() for r in outperformers]

        # Step 5: Generate alerts
        logger.info("-" * 60)
        logger.info("STEP 4: Alert Generation")
        logger.info("-" * 60)

        alerts = self.alert_engine.scan_for_alerts(outperformers, stock_data_dict)

        if alerts:
            logger.info(f"Generated {len(alerts)} alerts:")
            for alert in alerts:
                logger.info(f"  [{alert.priority}] {alert.symbol} - {alert.alert_type.value}")
                logger.info(f"      {alert.message}")
        else:
            logger.info("No alerts generated")

        results["alerts"] = [a.to_dict() for a in alerts]

        # Summary
        results["summary"] = {
            "status": "SUCCESS",
            "market_favorable": True,
            "symbols_scanned": len(watchlist),
            "symbols_with_data": len(stock_data_dict),
            "outperformers": len(outperformers),
            "alerts": len(alerts)
        }

        logger.info("=" * 60)
        logger.info("Screening complete")
        logger.info(f"  Symbols scanned: {len(watchlist)}")
        logger.info(f"  Outperformers: {len(outperformers)}")
        logger.info(f"  Alerts: {len(alerts)}")
        logger.info("=" * 60)

        return results

    def output_results(self, results: Dict, output_format: str = None):
        """
        Output results in specified format.

        Args:
            results: Results dictionary from run()
            output_format: Format (json, text, csv) - defaults to config
        """
        output_format = output_format or config.ALERT_OUTPUT_FORMAT

        if output_format == "json":
            self._output_json(results)
        elif output_format == "text":
            self._output_text(results)
        else:
            logger.warning(f"Unknown output format: {output_format}")

    def _output_json(self, results: Dict):
        """Output results as JSON."""
        output_path = os.path.join(
            config.OUTPUT_DIRECTORY,
            f"screening_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        if config.ENABLE_FILE_OUTPUT:
            os.makedirs(config.OUTPUT_DIRECTORY, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2)
            logger.info(f"Results written to {output_path}")

        if config.ENABLE_CONSOLE_OUTPUT:
            print(json.dumps(results, indent=2))

    def _output_text(self, results: Dict):
        """Output results as formatted text."""
        lines = []
        lines.append("=" * 80)
        lines.append("RDT SCREENER RESULTS")
        lines.append("=" * 80)
        lines.append(f"Timestamp: {results['timestamp']}")
        lines.append("")

        # Market condition
        mc = results.get("market_condition")
        if mc:
            lines.append("MARKET CONDITION:")
            lines.append(f"  Status: {'FAVORABLE' if mc['favorable'] else 'UNFAVORABLE'}")
            lines.append("  Reasons:")
            for reason in mc.get("reasons", []):
                lines.append(f"    - {reason}")
            lines.append("")

        # Summary
        summary = results.get("summary", {})
        if summary.get("status") == "MARKET_UNFAVORABLE":
            lines.append("STATUS: Market conditions unfavorable - no stocks scanned")
            lines.append("")
        else:
            # Relative strength
            rs_list = results.get("relative_strength", [])
            if rs_list:
                lines.append(f"RELATIVE STRENGTH STOCKS ({len(rs_list)}):")
                for rs in rs_list[:15]:  # Top 15
                    lines.append(f"  {rs['symbol']}: {rs['rs_score']:+.2f}%")
                lines.append("")

            # Alerts
            alerts = results.get("alerts", [])
            if alerts:
                lines.append(f"ALERTS ({len(alerts)}):")
                for alert in alerts:
                    lines.append(f"  [P{alert['priority']}] {alert['symbol']} - {alert['alert_type']}")
                    lines.append(f"      {alert['message']}")
                lines.append("")
            else:
                lines.append("No alerts generated")
                lines.append("")

        lines.append("=" * 80)

        output = "\n".join(lines)

        if config.ENABLE_FILE_OUTPUT:
            os.makedirs(config.OUTPUT_DIRECTORY, exist_ok=True)
            output_path = os.path.join(
                config.OUTPUT_DIRECTORY,
                f"screening_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            )
            with open(output_path, 'w') as f:
                f.write(output)
            logger.info(f"Results written to {output_path}")

        if config.ENABLE_CONSOLE_OUTPUT:
            print(output)


def main():
    """Main entry point for command-line usage."""
    import argparse

    parser = argparse.ArgumentParser(description="RDT Screener - Discretionary Trading Support Tool")
    parser.add_argument("--mock", action="store_true", help="Use mock data instead of API")
    parser.add_argument("--output", choices=["json", "text"], default=None, help="Output format")
    parser.add_argument("--symbols", nargs="+", help="Custom symbol list (space-separated)")

    args = parser.parse_args()

    # Create screener
    screener = RDTScreener(use_mock_data=args.mock)

    # Run screening
    try:
        results = screener.run(watchlist=args.symbols)
        screener.output_results(results, output_format=args.output)
    except KeyboardInterrupt:
        logger.info("Screening interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Screening failed: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
