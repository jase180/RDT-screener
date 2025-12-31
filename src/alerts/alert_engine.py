"""
Alert generation engine.
Identifies specific technical setups worthy of human attention.

Alerts are NOT trade signals. They are attention points that indicate
a stock may be approaching an interesting technical area.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from datetime import datetime
from enum import Enum
import logging

import config
from src.analysis.relative_strength import RelativeStrengthResult

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """Types of alerts the system can generate."""
    VWAP_PULLBACK = "vwap_pullback"  # Approaching VWAP from above
    VWAP_RECLAIM = "vwap_reclaim"  # Reclaimed VWAP after being below
    VOLATILITY_COMPRESSION = "volatility_compression"  # Range contraction
    EMA_SUPPORT = "ema_support"  # Approaching key EMA level
    BREAKOUT_SETUP = "breakout_setup"  # Consolidation near highs


class Alert:
    """
    Represents a specific alert for a stock.

    Attributes:
        symbol: Stock ticker
        alert_type: Type of alert (AlertType enum)
        timestamp: When alert was generated
        priority: Alert priority (1=highest, 3=lowest)
        metrics: Supporting data and context
        message: Human-readable description
    """

    def __init__(
        self,
        symbol: str,
        alert_type: AlertType,
        timestamp: datetime,
        priority: int,
        metrics: Dict,
        message: str
    ):
        self.symbol = symbol
        self.alert_type = alert_type
        self.timestamp = timestamp
        self.priority = priority
        self.metrics = metrics
        self.message = message

    def __repr__(self):
        return f"Alert({self.symbol}, {self.alert_type.value}, P{self.priority})"

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "symbol": self.symbol,
            "alert_type": self.alert_type.value,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority,
            "metrics": self.metrics,
            "message": self.message
        }

    def to_text(self) -> str:
        """Format as human-readable text."""
        return (
            f"[P{self.priority}] {self.symbol} - {self.alert_type.value.upper()}\n"
            f"  {self.message}\n"
            f"  Time: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"  Price: ${self.metrics.get('price', 0):.2f}"
        )


class AlertEngine:
    """
    Generates alerts based on technical setups.

    Scans stocks with relative strength for specific patterns
    that warrant attention.
    """

    def __init__(
        self,
        vwap_proximity_pct: float = None,
        volatility_compression_ratio: float = None,
        vwap_reclaim_bars: int = None
    ):
        """
        Initialize alert engine.

        Args:
            vwap_proximity_pct: Distance from VWAP to trigger alert (%)
            volatility_compression_ratio: Range/ATR ratio for compression
            vwap_reclaim_bars: Bars above VWAP to confirm reclaim
        """
        self.vwap_proximity_pct = vwap_proximity_pct if vwap_proximity_pct is not None else config.VWAP_PROXIMITY_PERCENT
        self.volatility_compression_ratio = volatility_compression_ratio if volatility_compression_ratio is not None else config.VOLATILITY_COMPRESSION_RATIO
        self.vwap_reclaim_bars = vwap_reclaim_bars if vwap_reclaim_bars is not None else config.VWAP_RECLAIM_BARS

        logger.info("Initialized AlertEngine")

    def scan_for_alerts(
        self,
        rs_results: List[RelativeStrengthResult],
        stock_data_dict: Dict[str, pd.DataFrame]
    ) -> List[Alert]:
        """
        Scan relative strength stocks for alert conditions.

        Args:
            rs_results: List of RelativeStrengthResult objects (should be outperformers)
            stock_data_dict: Dictionary of {symbol: DataFrame}

        Returns:
            List of Alert objects, sorted by priority
        """
        alerts = []

        for rs_result in rs_results:
            if not rs_result.outperforming:
                continue

            symbol = rs_result.symbol
            if symbol not in stock_data_dict:
                continue

            stock_data = stock_data_dict[symbol]

            # Check for each alert type
            alert_checks = [
                self._check_vwap_pullback,
                self._check_vwap_reclaim,
                self._check_volatility_compression,
                self._check_ema_support,
                self._check_breakout_setup
            ]

            for check_func in alert_checks:
                alert = check_func(symbol, stock_data, rs_result)
                if alert:
                    alerts.append(alert)

        # Sort by priority (lower number = higher priority)
        alerts.sort(key=lambda x: (x.priority, x.symbol))

        logger.info(f"Generated {len(alerts)} alerts from {len(rs_results)} stocks")

        return alerts

    def _check_vwap_pullback(
        self,
        symbol: str,
        data: pd.DataFrame,
        rs_result: RelativeStrengthResult
    ) -> Optional[Alert]:
        """
        Check if stock is pulling back toward VWAP from above.

        This is interesting because it may offer an entry at a better price
        while maintaining relative strength.
        """
        latest = data.iloc[-1]
        distance_pct = abs(latest["distance_from_vwap"])

        # Must be above VWAP but close to it
        if (latest["close"] > latest["vwap"] and
            distance_pct <= self.vwap_proximity_pct):

            # Check that it was further away recently (actual pullback)
            recent_distance = data["distance_from_vwap"].tail(10)
            max_recent_distance = recent_distance.max()

            if max_recent_distance > self.vwap_proximity_pct * 2:
                metrics = {
                    "price": float(latest["close"]),
                    "vwap": float(latest["vwap"]),
                    "distance_pct": float(distance_pct),
                    "rs_score": rs_result.rs_score,
                    "volume": int(latest["volume"]),
                    "avg_volume": rs_result.metrics["avg_volume"]
                }

                message = (
                    f"Pulling back to VWAP ({distance_pct:.2f}% away). "
                    f"RS: {rs_result.rs_score:+.2f}%"
                )

                return Alert(
                    symbol=symbol,
                    alert_type=AlertType.VWAP_PULLBACK,
                    timestamp=latest["timestamp"],
                    priority=2,
                    metrics=metrics,
                    message=message
                )

        return None

    def _check_vwap_reclaim(
        self,
        symbol: str,
        data: pd.DataFrame,
        rs_result: RelativeStrengthResult
    ) -> Optional[Alert]:
        """
        Check if stock has reclaimed VWAP after being below.

        Reclaiming VWAP can signal renewed strength.
        """
        if len(data) < self.vwap_reclaim_bars + 5:
            return None

        latest = data.iloc[-1]
        recent = data.tail(self.vwap_reclaim_bars + 5)

        # Currently above VWAP
        if latest["close"] <= latest["vwap"]:
            return None

        # Was below VWAP recently
        was_below = (recent["close"].iloc[:-self.vwap_reclaim_bars] <
                     recent["vwap"].iloc[:-self.vwap_reclaim_bars]).any()

        # Has been above for required bars
        recent_above = (recent["close"].tail(self.vwap_reclaim_bars) >
                       recent["vwap"].tail(self.vwap_reclaim_bars)).all()

        if was_below and recent_above:
            metrics = {
                "price": float(latest["close"]),
                "vwap": float(latest["vwap"]),
                "distance_pct": float(latest["distance_from_vwap"]),
                "rs_score": rs_result.rs_score,
                "bars_above": self.vwap_reclaim_bars
            }

            message = (
                f"Reclaimed VWAP ({self.vwap_reclaim_bars} bars above). "
                f"RS: {rs_result.rs_score:+.2f}%"
            )

            return Alert(
                symbol=symbol,
                alert_type=AlertType.VWAP_RECLAIM,
                timestamp=latest["timestamp"],
                priority=1,  # Higher priority - potential momentum shift
                metrics=metrics,
                message=message
            )

        return None

    def _check_volatility_compression(
        self,
        symbol: str,
        data: pd.DataFrame,
        rs_result: RelativeStrengthResult
    ) -> Optional[Alert]:
        """
        Check if stock is compressing (low volatility consolidation).

        Compression after a move often precedes the next move.
        """
        if len(data) < 20:
            return None

        latest = data.iloc[-1]
        recent = data.tail(10)

        # Calculate recent range as percentage of ATR
        recent_high = recent["high"].max()
        recent_low = recent["low"].min()
        recent_range = recent_high - recent_low

        avg_atr = recent["atr"].mean()

        if avg_atr == 0:
            return None

        range_ratio = recent_range / avg_atr

        # Check if compressed
        if range_ratio <= self.volatility_compression_ratio:
            # Must have shown movement before compression
            # Check if previous 10 bars had higher range
            prev_period = data.tail(20).head(10)
            prev_high = prev_period["high"].max()
            prev_low = prev_period["low"].min()
            prev_range = prev_high - prev_low
            prev_avg_atr = prev_period["atr"].mean()

            if prev_avg_atr > 0:
                prev_ratio = prev_range / prev_avg_atr

                if prev_ratio > range_ratio * 1.5:  # Previous was significantly wider
                    metrics = {
                        "price": float(latest["close"]),
                        "range_ratio": float(range_ratio),
                        "atr": float(latest["atr"]),
                        "rs_score": rs_result.rs_score,
                        "distance_from_vwap_pct": float(latest["distance_from_vwap"])
                    }

                    message = (
                        f"Volatility compression (range/ATR: {range_ratio:.2f}). "
                        f"RS: {rs_result.rs_score:+.2f}%"
                    )

                    return Alert(
                        symbol=symbol,
                        alert_type=AlertType.VOLATILITY_COMPRESSION,
                        timestamp=latest["timestamp"],
                        priority=2,
                        metrics=metrics,
                        message=message
                    )

        return None

    def _check_ema_support(
        self,
        symbol: str,
        data: pd.DataFrame,
        rs_result: RelativeStrengthResult
    ) -> Optional[Alert]:
        """
        Check if stock is approaching 21 EMA support.

        The 21 EMA often acts as dynamic support in uptrends.
        """
        latest = data.iloc[-1]
        ema_21 = latest[f"ema_{config.EMA_SHORT_PERIOD}"]

        # Calculate distance to 21 EMA
        distance_to_ema = ((latest["close"] - ema_21) / ema_21) * 100

        # Must be above EMA but close to it
        if 0 < distance_to_ema <= 1.0:  # Within 1% above EMA
            # Check that price is moving toward EMA
            recent = data.tail(5)
            distances = ((recent["close"] - recent[f"ema_{config.EMA_SHORT_PERIOD}"]) /
                        recent[f"ema_{config.EMA_SHORT_PERIOD}"]) * 100

            if distances.iloc[-1] < distances.iloc[0]:  # Getting closer
                metrics = {
                    "price": float(latest["close"]),
                    "ema_21": float(ema_21),
                    "distance_to_ema_pct": float(distance_to_ema),
                    "rs_score": rs_result.rs_score
                }

                message = (
                    f"Approaching 21 EMA support ({distance_to_ema:.2f}% away). "
                    f"RS: {rs_result.rs_score:+.2f}%"
                )

                return Alert(
                    symbol=symbol,
                    alert_type=AlertType.EMA_SUPPORT,
                    timestamp=latest["timestamp"],
                    priority=2,
                    metrics=metrics,
                    message=message
                )

        return None

    def _check_breakout_setup(
        self,
        symbol: str,
        data: pd.DataFrame,
        rs_result: RelativeStrengthResult
    ) -> Optional[Alert]:
        """
        Check if stock is consolidating near recent highs.

        Tight consolidation near highs with strong RS can precede breakouts.
        """
        if len(data) < 20:
            return None

        latest = data.iloc[-1]
        recent_20 = data.tail(20)

        # Find recent high
        recent_high = recent_20["high"].max()

        # Current price must be near recent high
        distance_from_high = ((recent_high - latest["close"]) / recent_high) * 100

        if distance_from_high > 3.0:  # More than 3% from high
            return None

        # Check for consolidation (low volatility near highs)
        recent_10 = data.tail(10)
        range_10 = recent_10["high"].max() - recent_10["low"].min()
        avg_atr = recent_10["atr"].mean()

        if avg_atr == 0:
            return None

        range_ratio = range_10 / avg_atr

        if range_ratio <= 1.5:  # Tight range
            metrics = {
                "price": float(latest["close"]),
                "recent_high": float(recent_high),
                "distance_from_high_pct": float(distance_from_high),
                "range_ratio": float(range_ratio),
                "rs_score": rs_result.rs_score,
                "volume": int(latest["volume"]),
                "avg_volume": rs_result.metrics["avg_volume"]
            }

            message = (
                f"Consolidating near highs ({distance_from_high:.2f}% from high). "
                f"RS: {rs_result.rs_score:+.2f}%"
            )

            return Alert(
                symbol=symbol,
                alert_type=AlertType.BREAKOUT_SETUP,
                timestamp=latest["timestamp"],
                priority=1,
                metrics=metrics,
                message=message
            )

        return None


def filter_alerts_by_priority(alerts: List[Alert], max_priority: int = 2) -> List[Alert]:
    """
    Filter alerts to only include high-priority ones.

    Args:
        alerts: List of alerts
        max_priority: Maximum priority to include (1=highest)

    Returns:
        Filtered list of alerts
    """
    return [a for a in alerts if a.priority <= max_priority]


def group_alerts_by_symbol(alerts: List[Alert]) -> Dict[str, List[Alert]]:
    """
    Group alerts by symbol.

    Args:
        alerts: List of alerts

    Returns:
        Dictionary of {symbol: [alerts]}
    """
    grouped = {}
    for alert in alerts:
        if alert.symbol not in grouped:
            grouped[alert.symbol] = []
        grouped[alert.symbol].append(alert)

    return grouped
