"""
Time-series indicators for commodity price data.

The functions calculate:

- daily returns
- simple moving averages
- annualised rolling volatility
- a rules-based moving-average trend signal
"""

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252


def prepare_price_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate and prepare a single-commodity price DataFrame.
    """
    required_columns = {"Date", "Close"}
    missing_columns = required_columns.difference(df.columns)

    if missing_columns:
        raise ValueError(
            "Missing required columns: "
            f"{sorted(missing_columns)}"
        )

    prepared = df.copy()

    prepared["Date"] = pd.to_datetime(
        prepared["Date"],
        errors="coerce",
    )

    prepared["Close"] = pd.to_numeric(
        prepared["Close"],
        errors="coerce",
    )

    prepared = (
        prepared
        .dropna(subset=["Date", "Close"])
        .drop_duplicates(subset=["Date"], keep="last")
        .sort_values("Date")
        .reset_index(drop=True)
    )

    if prepared.empty:
        raise ValueError(
            "No valid price records remain after cleaning."
        )

    return prepared


def add_daily_returns(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Add the daily percentage change in closing price.

    Values are stored as decimal returns, where 0.01 represents 1%.
    """
    result = df.copy()

    result["daily_return"] = (
        result["Close"].pct_change(fill_method=None)
    )

    return result


def add_moving_averages(
    df: pd.DataFrame,
    short_window: int = 7,
    long_window: int = 20,
) -> pd.DataFrame:
    """
    Add short-term and long-term simple moving averages.
    """
    if short_window <= 0 or long_window <= 0:
        raise ValueError(
            "Moving-average windows must be positive."
        )

    if short_window >= long_window:
        raise ValueError(
            "The short moving-average window must be "
            "smaller than the long window."
        )

    result = df.copy()

    result[f"ma_{short_window}"] = (
        result["Close"]
        .rolling(
            window=short_window,
            min_periods=short_window,
        )
        .mean()
    )

    result[f"ma_{long_window}"] = (
        result["Close"]
        .rolling(
            window=long_window,
            min_periods=long_window,
        )
        .mean()
    )

    return result


def add_rolling_volatility(
    df: pd.DataFrame,
    short_window: int = 30,
    long_window: int = 90,
) -> pd.DataFrame:
    """
    Add annualised rolling volatility based on daily returns.
    """
    if short_window <= 1 or long_window <= 1:
        raise ValueError(
            "Volatility windows must be greater than 1."
        )

    if short_window >= long_window:
        raise ValueError(
            "The short volatility window must be "
            "smaller than the long window."
        )

    result = df.copy()

    if "daily_return" not in result.columns:
        result = add_daily_returns(result)

    annualisation_factor = np.sqrt(
        TRADING_DAYS_PER_YEAR
    )

    result[f"volatility_{short_window}d"] = (
        result["daily_return"]
        .rolling(
            window=short_window,
            min_periods=short_window,
        )
        .std()
        * annualisation_factor
    )

    result[f"volatility_{long_window}d"] = (
        result["daily_return"]
        .rolling(
            window=long_window,
            min_periods=long_window,
        )
        .std()
        * annualisation_factor
    )

    return result


def add_trend_signal(
    df: pd.DataFrame,
    short_window: int = 7,
    long_window: int = 20,
) -> pd.DataFrame:
    """
    Add a simple moving-average trend classification.

    Uptrend:
        short moving average is above the long moving average

    Downtrend:
        short moving average is below the long moving average

    Neutral:
        moving averages are equal or unavailable
    """
    result = df.copy()

    short_column = f"ma_{short_window}"
    long_column = f"ma_{long_window}"

    if (
        short_column not in result.columns
        or long_column not in result.columns
    ):
        result = add_moving_averages(
            result,
            short_window=short_window,
            long_window=long_window,
        )

    conditions = [
        result[short_column] > result[long_column],
        result[short_column] < result[long_column],
    ]

    choices = [
        "Uptrend",
        "Downtrend",
    ]

    result["trend_signal"] = np.select(
        conditions,
        choices,
        default="Neutral",
    )

    return result


def build_full_indicators(
    df: pd.DataFrame,
    short_ma_window: int = 7,
    long_ma_window: int = 20,
    short_volatility_window: int = 30,
    long_volatility_window: int = 90,
) -> pd.DataFrame:
    """
    Prepare the data and calculate all dashboard indicators.
    """
    result = prepare_price_data(df)

    result = add_daily_returns(result)

    result = add_moving_averages(
        result,
        short_window=short_ma_window,
        long_window=long_ma_window,
    )

    result = add_rolling_volatility(
        result,
        short_window=short_volatility_window,
        long_window=long_volatility_window,
    )

    result = add_trend_signal(
        result,
        short_window=short_ma_window,
        long_window=long_ma_window,
    )

    return result