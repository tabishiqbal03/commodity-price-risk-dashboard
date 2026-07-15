"""
Simple educational price projection for commodity data.

The method fits a linear regression to recent closing prices and
extends that fitted trend across future business days.

This is a descriptive portfolio feature, not a trading model or
financial recommendation.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

MINIMUM_OBSERVATIONS = 10


def prepare_forecast_data(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Validate and clean the price data used by the forecast.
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

    return prepared


def simple_linear_forecast(
    df: pd.DataFrame,
    days_ahead: int = 7,
    lookback_days: int = 60,
) -> pd.DataFrame:
    """
    Project a fitted linear price trend across future business days.

    Parameters
    ----------
    df:
        Single-commodity price history containing Date and Close.

    days_ahead:
        Number of future business days to project.

    lookback_days:
        Maximum number of recent trading observations used to fit
        the regression.

    Returns
    -------
    pandas.DataFrame
        Columns: Date and forecast_price.

        An empty DataFrame is returned when fewer than 10 valid
        observations are available.
    """
    if days_ahead <= 0:
        raise ValueError(
            "days_ahead must be greater than zero."
        )

    if lookback_days < MINIMUM_OBSERVATIONS:
        raise ValueError(
            f"lookback_days must be at least "
            f"{MINIMUM_OBSERVATIONS}."
        )

    prepared = prepare_forecast_data(df)

    recent = prepared.tail(
        lookback_days
    ).reset_index(drop=True)

    if len(recent) < MINIMUM_OBSERVATIONS:
        return pd.DataFrame(
            columns=[
                "Date",
                "forecast_price",
            ]
        )

    observation_index = np.arange(
        len(recent),
        dtype=float,
    ).reshape(-1, 1)

    closing_prices = recent[
        "Close"
    ].to_numpy(dtype=float)

    model = LinearRegression()

    model.fit(
        observation_index,
        closing_prices,
    )

    future_index = np.arange(
        len(recent),
        len(recent) + days_ahead,
        dtype=float,
    ).reshape(-1, 1)

    projected_prices = model.predict(
        future_index
    )

    last_observed_date = recent[
        "Date"
    ].iloc[-1]

    future_dates = pd.bdate_range(
        start=last_observed_date
        + pd.offsets.BDay(1),
        periods=days_ahead,
    )

    return pd.DataFrame(
        {
            "Date": future_dates,
            "forecast_price": projected_prices,
        }
    )