"""
Market condition analysis module.
Evaluates overall market health using SPY as a proxy.

The principle: Individual stock setups are only traded when the market
environment is favorable. This module determines that favorable state.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from datetime import datetime
import logging

import config
from src.indicators.technicals import add_all_indicators, is_above_vwap, is_ema_aligned

logger = logging.getLogger(__name__)


class MarketCondition:
    """
    Represents the current market condition assessment.

    Attributes:
        favorable: Boolean flag indicating if market conditions are favorable
        timestamp: When the assessment was made
        metrics: Dictionary of supporting metrics
        reasons: List of reasons for the favorable/unfavorable determination
    """

    def __init__(
        self,
        favorable: bool,
        timestamp: datetime,
        metrics: Dict,
        reasons: list
    ):
        self.favorable = favorable
        self.timestamp = timestamp
        self.metrics = metrics
        self.reasons = reasons

    def __repr__(self):
        status = "FAVORABLE" if self.favorable else "UNFAVORABLE"
        return f"MarketCondition({status}, {self.timestamp})"

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "favorable": self.favorable,
            "timestamp": self.timestamp.isoformat(),
            "metrics": self.metrics,
            "reasons": self.reasons
        }


class MarketConditionAnalyzer:
    """
    Analyzes market conditions using SPY as a proxy.

    Evaluates three key dimensions:
    1. Price position relative to VWAP
    2. Trend alignment (short-term vs long-term EMA)
    3. Volatility stability (ATR behavior)
    """

    def __init__(
        self,
        vwap_threshold: float = None,
        require_ema_alignment: bool = None,
        atr_expansion_threshold: float = None
    ):
        """
        Initialize market condition analyzer.

        Args:
            vwap_threshold: Minimum distance from VWAP (% or None for config)
            require_ema_alignment: Whether to require bullish EMA alignment
            atr_expansion_threshold: Maximum ATR expansion ratio (or None for config)
        """
        self.vwap_threshold = vwap_threshold if vwap_threshold is not None else config.VWAP_THRESHOLD
        self.require_ema_alignment = require_ema_alignment if require_ema_alignment is not None else config.REQUIRE_EMA_ALIGNMENT
        self.atr_expansion_threshold = atr_expansion_threshold if atr_expansion_threshold is not None else config.ATR_EXPANSION_THRESHOLD

        logger.info("Initialized MarketConditionAnalyzer")
        logger.debug(f"  VWAP threshold: {self.vwap_threshold}%")
        logger.debug(f"  Require EMA alignment: {self.require_ema_alignment}")
        logger.debug(f"  ATR expansion threshold: {self.atr_expansion_threshold}x")

    def analyze(self, spy_data: pd.DataFrame) -> MarketCondition:
        """
        Analyze market conditions based on SPY data.

        Args:
            spy_data: DataFrame with SPY OHLCV data

        Returns:
            MarketCondition object with assessment and supporting data
        """
        if len(spy_data) < config.EMA_LONG_PERIOD:
            logger.warning("Insufficient data for market analysis")
            return MarketCondition(
                favorable=False,
                timestamp=datetime.now(),
                metrics={},
                reasons=["Insufficient data for analysis"]
            )

        # Add technical indicators
        spy_data = add_all_indicators(
            spy_data,
            ema_short=config.EMA_SHORT_PERIOD,
            ema_long=config.EMA_LONG_PERIOD,
            atr_period=config.ATR_PERIOD
        )

        # Get latest values
        latest = spy_data.iloc[-1]
        timestamp = latest["timestamp"]

        # Collect metrics
        metrics = {
            "spy_price": float(latest["close"]),
            "spy_vwap": float(latest["vwap"]),
            "spy_ema_21": float(latest[f"ema_{config.EMA_SHORT_PERIOD}"]),
            "spy_ema_50": float(latest[f"ema_{config.EMA_LONG_PERIOD}"]),
            "spy_atr": float(latest["atr"]),
            "distance_from_vwap_pct": float(latest["distance_from_vwap"]),
            "atr_percent": float(latest["atr_percent"])
        }

        # Evaluate conditions
        reasons = []
        checks = []

        # 1. Check price relative to VWAP
        above_vwap = is_above_vwap(spy_data, self.vwap_threshold)
        checks.append(above_vwap)
        if above_vwap:
            reasons.append(f"SPY above VWAP ({metrics['distance_from_vwap_pct']:.2f}%)")
        else:
            reasons.append(f"SPY below VWAP ({metrics['distance_from_vwap_pct']:.2f}%)")

        # 2. Check EMA alignment (if required)
        if self.require_ema_alignment:
            ema_aligned = is_ema_aligned(
                spy_data,
                short_col=f"ema_{config.EMA_SHORT_PERIOD}",
                long_col=f"ema_{config.EMA_LONG_PERIOD}"
            )
            checks.append(ema_aligned)
            if ema_aligned:
                reasons.append("EMA alignment bullish (21 > 50)")
            else:
                reasons.append("EMA alignment bearish (21 < 50)")

        # 3. Check ATR expansion (volatility stability)
        atr_ratio = self._calculate_atr_expansion(spy_data)
        metrics["atr_expansion_ratio"] = float(atr_ratio)

        atr_stable = atr_ratio < self.atr_expansion_threshold
        checks.append(atr_stable)
        if atr_stable:
            reasons.append(f"Volatility stable (ATR ratio: {atr_ratio:.2f}x)")
        else:
            reasons.append(f"Volatility elevated (ATR ratio: {atr_ratio:.2f}x)")

        # Overall determination: all checks must pass
        favorable = all(checks)

        condition = MarketCondition(
            favorable=favorable,
            timestamp=timestamp,
            metrics=metrics,
            reasons=reasons
        )

        logger.info(f"Market condition: {condition}")
        logger.debug(f"  Metrics: {metrics}")

        return condition

    def _calculate_atr_expansion(self, df: pd.DataFrame, lookback: int = 20) -> float:
        """
        Calculate ATR expansion ratio.

        Compares current ATR to its recent average to detect volatility spikes.

        Args:
            df: DataFrame with ATR column
            lookback: Number of bars to average

        Returns:
            Ratio of current ATR to average ATR
        """
        if "atr" not in df.columns or len(df) < lookback:
            return 1.0

        current_atr = df["atr"].iloc[-1]
        avg_atr = df["atr"].tail(lookback).mean()

        if avg_atr == 0:
            return 1.0

        return current_atr / avg_atr

    def get_context_summary(self, spy_data: pd.DataFrame) -> Dict:
        """
        Get a detailed context summary for display/logging.

        Args:
            spy_data: DataFrame with SPY data

        Returns:
            Dictionary with formatted market context
        """
        condition = self.analyze(spy_data)

        summary = {
            "status": "FAVORABLE" if condition.favorable else "UNFAVORABLE",
            "timestamp": condition.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "spy_price": f"${condition.metrics['spy_price']:.2f}",
            "spy_vwap": f"${condition.metrics['spy_vwap']:.2f}",
            "distance_from_vwap": f"{condition.metrics['distance_from_vwap_pct']:.2f}%",
            "ema_21": f"${condition.metrics['spy_ema_21']:.2f}",
            "ema_50": f"${condition.metrics['spy_ema_50']:.2f}",
            "atr": f"${condition.metrics['spy_atr']:.2f}",
            "atr_percent": f"{condition.metrics['atr_percent']:.2f}%",
            "reasons": condition.reasons
        }

        return summary


def quick_check(spy_data: pd.DataFrame) -> bool:
    """
    Quick boolean check for market favorability.

    Convenience function for simple yes/no checks without full analysis.

    Args:
        spy_data: DataFrame with SPY data

    Returns:
        True if market is favorable, False otherwise
    """
    analyzer = MarketConditionAnalyzer()
    condition = analyzer.analyze(spy_data)
    return condition.favorable
