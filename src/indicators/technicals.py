"""
Technical indicators module.
Implements core indicators used for market analysis and stock screening.

All functions accept pandas DataFrames and return Series or modified DataFrames.
Indicators are designed to be composable and transparent.
"""

import pandas as pd
import numpy as np
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def calculate_vwap(df: pd.DataFrame, reset_daily: bool = True) -> pd.Series:
    """
    Calculate Volume-Weighted Average Price (VWAP).

    VWAP = Cumulative(Typical Price * Volume) / Cumulative(Volume)
    Typical Price = (High + Low + Close) / 3

    Args:
        df: DataFrame with columns: timestamp, high, low, close, volume
        reset_daily: If True, reset VWAP calculation at start of each day

    Returns:
        Series with VWAP values
    """
    # Calculate typical price
    typical_price = (df["high"] + df["low"] + df["close"]) / 3

    if reset_daily:
        # Group by date and calculate VWAP separately for each day
        df_copy = df.copy()
        df_copy["date"] = pd.to_datetime(df_copy["timestamp"]).dt.date
        df_copy["tp_volume"] = typical_price * df["volume"]

        vwap = df_copy.groupby("date", group_keys=False).apply(
            lambda x: (x["tp_volume"].cumsum() / x["volume"].cumsum()),
            include_groups=False
        ).reset_index(drop=True)

        return vwap
    else:
        # Simple cumulative VWAP
        cumulative_tp_volume = (typical_price * df["volume"]).cumsum()
        cumulative_volume = df["volume"].cumsum()
        return cumulative_tp_volume / cumulative_volume


def calculate_ema(series: pd.Series, period: int) -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA).

    EMA gives more weight to recent prices, making it more responsive
    to current market conditions than Simple Moving Average.

    Args:
        series: Price series (typically close prices)
        period: EMA period (e.g., 21, 50)

    Returns:
        Series with EMA values
    """
    return series.ewm(span=period, adjust=False).mean()


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate Average True Range (ATR).

    True Range is the greatest of:
    - Current High - Current Low
    - |Current High - Previous Close|
    - |Current Low - Previous Close|

    ATR is the moving average of True Range.

    Args:
        df: DataFrame with columns: high, low, close
        period: ATR period (typically 14)

    Returns:
        Series with ATR values
    """
    high = df["high"]
    low = df["low"]
    close = df["close"]
    prev_close = close.shift(1)

    # Calculate True Range
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()

    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # Calculate ATR as EMA of True Range
    atr = true_range.ewm(span=period, adjust=False).mean()

    return atr


def calculate_sma(series: pd.Series, period: int) -> pd.Series:
    """
    Calculate Simple Moving Average (SMA).

    Args:
        series: Price series
        period: SMA period

    Returns:
        Series with SMA values
    """
    return series.rolling(window=period).mean()


def calculate_percent_change(series: pd.Series, periods: int = 1) -> pd.Series:
    """
    Calculate percentage change over specified periods.

    Args:
        series: Price series
        periods: Number of periods to look back

    Returns:
        Series with percentage change values
    """
    return series.pct_change(periods) * 100


def calculate_bollinger_bands(
    series: pd.Series,
    period: int = 20,
    num_std: float = 2.0
) -> pd.DataFrame:
    """
    Calculate Bollinger Bands.

    Args:
        series: Price series (typically close prices)
        period: Period for moving average
        num_std: Number of standard deviations for bands

    Returns:
        DataFrame with columns: middle, upper, lower
    """
    middle = series.rolling(window=period).mean()
    std = series.rolling(window=period).std()

    upper = middle + (std * num_std)
    lower = middle - (std * num_std)

    return pd.DataFrame({
        "middle": middle,
        "upper": upper,
        "lower": lower
    })


def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index (RSI).

    RSI = 100 - (100 / (1 + RS))
    where RS = Average Gain / Average Loss

    Args:
        series: Price series
        period: RSI period (typically 14)

    Returns:
        Series with RSI values (0-100)
    """
    delta = series.diff()

    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.ewm(span=period, adjust=False).mean()
    avg_loss = loss.ewm(span=period, adjust=False).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    return rsi


def add_all_indicators(
    df: pd.DataFrame,
    ema_short: int = 21,
    ema_long: int = 50,
    atr_period: int = 14
) -> pd.DataFrame:
    """
    Add all core indicators to a DataFrame.

    This is a convenience function that adds all standard indicators
    used by the screening system.

    Args:
        df: DataFrame with OHLCV data
        ema_short: Short-term EMA period
        ema_long: Long-term EMA period
        atr_period: ATR period

    Returns:
        DataFrame with added indicator columns
    """
    df = df.copy()

    # VWAP
    df["vwap"] = calculate_vwap(df)

    # EMAs
    df[f"ema_{ema_short}"] = calculate_ema(df["close"], ema_short)
    df[f"ema_{ema_long}"] = calculate_ema(df["close"], ema_long)

    # ATR
    df["atr"] = calculate_atr(df, atr_period)

    # Additional useful metrics
    df["atr_percent"] = (df["atr"] / df["close"]) * 100  # ATR as % of price
    df["distance_from_vwap"] = ((df["close"] - df["vwap"]) / df["vwap"]) * 100

    logger.debug(f"Added all indicators to DataFrame with {len(df)} rows")

    return df


def is_consolidating(df: pd.DataFrame, lookback: int = 10, threshold: float = 2.0) -> bool:
    """
    Determine if price is consolidating (low volatility).

    Consolidation is defined as price staying within a narrow range
    relative to ATR.

    Args:
        df: DataFrame with OHLC and ATR data
        lookback: Number of bars to analyze
        threshold: Maximum range as multiple of ATR

    Returns:
        True if consolidating, False otherwise
    """
    recent = df.tail(lookback)

    if len(recent) < lookback or "atr" not in recent.columns:
        return False

    price_range = recent["high"].max() - recent["low"].min()
    avg_atr = recent["atr"].mean()

    if avg_atr == 0:
        return False

    range_ratio = price_range / avg_atr

    return range_ratio < threshold


def is_above_vwap(df: pd.DataFrame, threshold: float = 0.0) -> bool:
    """
    Check if current price is above VWAP.

    Args:
        df: DataFrame with close and vwap columns
        threshold: Minimum percentage above VWAP (0.0 = at or above)

    Returns:
        True if above VWAP by at least threshold
    """
    if len(df) == 0 or "vwap" not in df.columns:
        return False

    latest = df.iloc[-1]
    distance_pct = ((latest["close"] - latest["vwap"]) / latest["vwap"]) * 100

    return distance_pct >= threshold


def is_ema_aligned(df: pd.DataFrame, short_col: str = "ema_21", long_col: str = "ema_50") -> bool:
    """
    Check if short-term EMA is above long-term EMA (bullish alignment).

    Args:
        df: DataFrame with EMA columns
        short_col: Name of short-term EMA column
        long_col: Name of long-term EMA column

    Returns:
        True if short EMA > long EMA
    """
    if len(df) == 0 or short_col not in df.columns or long_col not in df.columns:
        return False

    latest = df.iloc[-1]
    return latest[short_col] > latest[long_col]
