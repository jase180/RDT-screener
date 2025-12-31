"""
Relative strength analysis module.
Compares individual stock performance against market proxy (SPY).

Core principle: We want stocks that are outperforming the market,
particularly those that hold key technical levels better than SPY.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

import config
from src.indicators.technicals import add_all_indicators

logger = logging.getLogger(__name__)


class RelativeStrengthResult:
    """
    Represents relative strength analysis for a single stock.

    Attributes:
        symbol: Stock ticker
        rs_score: Relative strength score vs SPY (percentage points)
        outperforming: Boolean - is stock outperforming SPY
        metrics: Dictionary of supporting metrics
        timestamp: When analysis was performed
    """

    def __init__(
        self,
        symbol: str,
        rs_score: float,
        outperforming: bool,
        metrics: Dict,
        timestamp: datetime
    ):
        self.symbol = symbol
        self.rs_score = rs_score
        self.outperforming = outperforming
        self.metrics = metrics
        self.timestamp = timestamp

    def __repr__(self):
        return f"RS({self.symbol}: {self.rs_score:+.2f}%, {'OUT' if self.outperforming else 'UNDER'})"

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "symbol": self.symbol,
            "rs_score": self.rs_score,
            "outperforming": self.outperforming,
            "metrics": self.metrics,
            "timestamp": self.timestamp.isoformat()
        }


class RelativeStrengthAnalyzer:
    """
    Analyzes stocks for relative strength vs market.

    Evaluates:
    1. Performance vs SPY over multiple timeframes
    2. Technical positioning (VWAP, EMAs)
    3. Liquidity and volume characteristics
    """

    def __init__(
        self,
        min_relative_strength: float = None,
        rs_lookback_periods: List[int] = None,
        min_avg_volume: int = None,
        min_dollar_volume: int = None,
        min_price: float = None
    ):
        """
        Initialize relative strength analyzer.

        Args:
            min_relative_strength: Minimum RS to qualify (% points vs SPY)
            rs_lookback_periods: List of periods to calculate RS over
            min_avg_volume: Minimum average volume
            min_dollar_volume: Minimum average dollar volume
            min_price: Minimum stock price
        """
        self.min_relative_strength = min_relative_strength if min_relative_strength is not None else config.MIN_RELATIVE_STRENGTH
        self.rs_lookback_periods = rs_lookback_periods if rs_lookback_periods is not None else config.RS_LOOKBACK_PERIODS
        self.min_avg_volume = min_avg_volume if min_avg_volume is not None else config.MIN_AVERAGE_VOLUME
        self.min_dollar_volume = min_dollar_volume if min_dollar_volume is not None else config.MIN_DOLLAR_VOLUME
        self.min_price = min_price if min_price is not None else config.MIN_PRICE

        logger.info("Initialized RelativeStrengthAnalyzer")

    def analyze(
        self,
        stock_data: pd.DataFrame,
        spy_data: pd.DataFrame,
        symbol: str
    ) -> RelativeStrengthResult:
        """
        Analyze relative strength of a stock vs SPY.

        Args:
            stock_data: DataFrame with stock OHLCV data
            spy_data: DataFrame with SPY OHLCV data
            symbol: Stock ticker symbol

        Returns:
            RelativeStrengthResult with analysis
        """
        # Ensure both datasets have same length for comparison
        min_length = min(len(stock_data), len(spy_data))

        if min_length < max(self.rs_lookback_periods):
            logger.warning(f"{symbol}: Insufficient data for RS analysis")
            return RelativeStrengthResult(
                symbol=symbol,
                rs_score=0.0,
                outperforming=False,
                metrics={"error": "Insufficient data"},
                timestamp=datetime.now()
            )

        stock_data = stock_data.tail(min_length).reset_index(drop=True)
        spy_data = spy_data.tail(min_length).reset_index(drop=True)

        # Add technical indicators
        stock_data = add_all_indicators(stock_data)
        spy_data = add_all_indicators(spy_data)

        # Calculate relative strength over multiple periods
        rs_scores = {}
        for period in self.rs_lookback_periods:
            if len(stock_data) >= period:
                stock_return = self._calculate_return(stock_data["close"], period)
                spy_return = self._calculate_return(spy_data["close"], period)
                rs_scores[f"rs_{period}"] = stock_return - spy_return

        # Primary RS score (weighted average, favoring shorter periods)
        if rs_scores:
            weights = [1.0 / (i + 1) for i in range(len(rs_scores))]
            weighted_rs = sum(score * weight for score, weight in zip(rs_scores.values(), weights))
            rs_score = weighted_rs / sum(weights)
        else:
            rs_score = 0.0

        # Get latest values
        latest_stock = stock_data.iloc[-1]
        latest_spy = spy_data.iloc[-1]

        # Collect metrics
        metrics = {
            "price": float(latest_stock["close"]),
            "vwap": float(latest_stock["vwap"]),
            "distance_from_vwap_pct": float(latest_stock["distance_from_vwap"]),
            "ema_21": float(latest_stock[f"ema_{config.EMA_SHORT_PERIOD}"]),
            "ema_50": float(latest_stock[f"ema_{config.EMA_LONG_PERIOD}"]),
            "atr": float(latest_stock["atr"]),
            "atr_percent": float(latest_stock["atr_percent"]),
            "volume": int(latest_stock["volume"]),
            "avg_volume": int(stock_data["volume"].tail(20).mean()),
            "dollar_volume": float(latest_stock["close"] * latest_stock["volume"]),
            **rs_scores
        }

        # Check liquidity filters
        passes_liquidity = self._check_liquidity(metrics)
        metrics["passes_liquidity"] = passes_liquidity

        # Determine if outperforming
        outperforming = (
            rs_score >= self.min_relative_strength and
            passes_liquidity
        )

        result = RelativeStrengthResult(
            symbol=symbol,
            rs_score=rs_score,
            outperforming=outperforming,
            metrics=metrics,
            timestamp=latest_stock["timestamp"]
        )

        logger.debug(f"{symbol}: RS={rs_score:+.2f}%, outperforming={outperforming}")

        return result

    def analyze_universe(
        self,
        stock_data_dict: Dict[str, pd.DataFrame],
        spy_data: pd.DataFrame
    ) -> List[RelativeStrengthResult]:
        """
        Analyze relative strength for multiple stocks.

        Args:
            stock_data_dict: Dictionary of {symbol: DataFrame}
            spy_data: SPY DataFrame

        Returns:
            List of RelativeStrengthResult objects, sorted by RS score
        """
        results = []

        for symbol, stock_data in stock_data_dict.items():
            try:
                result = self.analyze(stock_data, spy_data, symbol)
                results.append(result)
            except Exception as e:
                logger.error(f"Error analyzing {symbol}: {str(e)}")
                continue

        # Sort by RS score (highest first)
        results.sort(key=lambda x: x.rs_score, reverse=True)

        logger.info(f"Analyzed {len(results)} stocks for relative strength")
        outperformers = sum(1 for r in results if r.outperforming)
        logger.info(f"  {outperformers} stocks outperforming SPY")

        return results

    def get_outperformers(
        self,
        stock_data_dict: Dict[str, pd.DataFrame],
        spy_data: pd.DataFrame
    ) -> List[RelativeStrengthResult]:
        """
        Get only stocks that are outperforming SPY.

        Args:
            stock_data_dict: Dictionary of {symbol: DataFrame}
            spy_data: SPY DataFrame

        Returns:
            List of RelativeStrengthResult objects for outperformers only
        """
        all_results = self.analyze_universe(stock_data_dict, spy_data)
        return [r for r in all_results if r.outperforming]

    def _calculate_return(self, series: pd.Series, periods: int) -> float:
        """
        Calculate percentage return over specified periods.

        Args:
            series: Price series
            periods: Number of periods to look back

        Returns:
            Percentage return
        """
        if len(series) < periods:
            return 0.0

        start_price = series.iloc[-periods]
        end_price = series.iloc[-1]

        if start_price == 0:
            return 0.0

        return ((end_price - start_price) / start_price) * 100

    def _check_liquidity(self, metrics: Dict) -> bool:
        """
        Check if stock meets liquidity requirements.

        Args:
            metrics: Dictionary with stock metrics

        Returns:
            True if passes all liquidity filters
        """
        # Price filter
        if metrics["price"] < self.min_price:
            return False

        # Volume filter
        if metrics["avg_volume"] < self.min_avg_volume:
            return False

        # Dollar volume filter
        avg_dollar_volume = metrics["price"] * metrics["avg_volume"]
        if avg_dollar_volume < self.min_dollar_volume:
            return False

        return True


def compare_to_spy(
    stock_data: pd.DataFrame,
    spy_data: pd.DataFrame,
    periods: int = 20
) -> Tuple[float, float, float]:
    """
    Quick comparison of stock to SPY.

    Convenience function for simple comparisons.

    Args:
        stock_data: Stock DataFrame
        spy_data: SPY DataFrame
        periods: Lookback period

    Returns:
        Tuple of (stock_return, spy_return, relative_strength)
    """
    if len(stock_data) < periods or len(spy_data) < periods:
        return 0.0, 0.0, 0.0

    stock_return = ((stock_data["close"].iloc[-1] - stock_data["close"].iloc[-periods]) /
                    stock_data["close"].iloc[-periods]) * 100

    spy_return = ((spy_data["close"].iloc[-1] - spy_data["close"].iloc[-periods]) /
                  spy_data["close"].iloc[-periods]) * 100

    rs = stock_return - spy_return

    return stock_return, spy_return, rs
