"""
Risk metrics for processed commodity price data.

These calculations are descriptive and intended for educational
risk monitoring. They are not trading recommendations.
"""

import math

import pandas as pd


def prepare_metric_data(
    df: pd.DataFrame,
    price_col: str = "Close",
    date_col: str = "Date",
) -> pd.DataFrame:
    """
    Validate and prepare data used by the risk calculations.
    """
    required_columns = {price_col, date_col}
    missing_columns = required_columns.difference(df.columns)

    if missing_columns:
        raise ValueError(
            "Missing required columns: "
            f"{sorted(missing_columns)}"
        )

    prepared = df.copy()

    prepared[date_col] = pd.to_datetime(
        prepared[date_col],
        errors="coerce",
    )

    prepared[price_col] = pd.to_numeric(
        prepared[price_col],
        errors="coerce",
    )

    prepared = (
        prepared
        .dropna(subset=[date_col, price_col])
        .sort_values(date_col)
        .reset_index(drop=True)
    )

    if prepared.empty:
        raise ValueError(
            "No valid price records are available."
        )

    return prepared


def calculate_max_drawdown(
    df: pd.DataFrame,
    price_col: str = "Close",
) -> float:
    """
    Calculate the largest peak-to-trough price decline.

    The result is returned as a decimal, where -0.25 represents -25%.
    The calculation covers the full DataFrame passed to this function.
    """
    prices = pd.to_numeric(
        df[price_col],
        errors="coerce",
    ).dropna()

    if prices.empty:
        return float("nan")

    running_peak = prices.cummax()

    valid_peak = running_peak.replace(
        0,
        float("nan"),
    )

    drawdown = (
        prices / valid_peak
    ) - 1

    if drawdown.dropna().empty:
        return float("nan")

    return float(drawdown.min())


def calculate_ytd_return(
    df: pd.DataFrame,
    price_col: str = "Close",
    date_col: str = "Date",
) -> float:
    """
    Calculate the return from the first available observation in the
    latest calendar year to the latest observation in that year.
    """
    prepared = prepare_metric_data(
        df,
        price_col=price_col,
        date_col=date_col,
    )

    latest_year = prepared[date_col].dt.year.max()

    year_data = prepared[
        prepared[date_col].dt.year == latest_year
    ]

    if len(year_data) < 2:
        return float("nan")

    start_price = year_data.iloc[0][price_col]
    end_price = year_data.iloc[-1][price_col]

    if start_price == 0:
        return float("nan")

    return float(
        (end_price / start_price) - 1
    )


def calculate_trend_signal(
    latest_row: pd.Series,
    ma_short_col: str = "ma_7",
    ma_long_col: str = "ma_20",
) -> str:
    """
    Classify the latest moving-average trend.

    Uptrend:
        short moving average and price are above the long moving average

    Downtrend:
        short moving average and price are below the long moving average

    Neutral:
        mixed or insufficient information
    """
    required_values = [
        latest_row.get("Close"),
        latest_row.get(ma_short_col),
        latest_row.get(ma_long_col),
    ]

    if any(
        pd.isna(value)
        for value in required_values
    ):
        return "Neutral"

    price = latest_row["Close"]
    short_average = latest_row[ma_short_col]
    long_average = latest_row[ma_long_col]

    if (
        short_average > long_average
        and price > long_average
    ):
        return "Uptrend"

    if (
        short_average < long_average
        and price < long_average
    ):
        return "Downtrend"

    return "Neutral"


def calculate_volatility_risk_level(
    df: pd.DataFrame,
    vol_col: str = "volatility_30d",
) -> str:
    """
    Compare the latest volatility reading with the distribution of
    available volatility values in the supplied DataFrame.

    Low:
        below the 25th percentile

    Medium:
        between the 25th and 75th percentiles

    High:
        above the 75th percentile
    """
    if vol_col not in df.columns:
        return "Unknown"

    volatility = pd.to_numeric(
        df[vol_col],
        errors="coerce",
    ).dropna()

    if volatility.empty:
        return "Unknown"

    latest_volatility = volatility.iloc[-1]
    lower_percentile = volatility.quantile(0.25)
    upper_percentile = volatility.quantile(0.75)

    if latest_volatility < lower_percentile:
        return "Low"

    if latest_volatility > upper_percentile:
        return "High"

    return "Medium"


def build_risk_note(
    trend_signal: str,
    volatility_risk_level: str,
) -> str:
    """
    Build a descriptive risk-monitoring note.
    """
    notes = {
        (
            "Uptrend",
            "Low",
        ): (
            "Uptrend with relatively subdued price variability."
        ),
        (
            "Uptrend",
            "Medium",
        ): (
            "Uptrend with volatility near its typical range."
        ),
        (
            "Uptrend",
            "High",
        ): (
            "Uptrend with elevated volatility; price movements "
            "have recently been less stable."
        ),
        (
            "Downtrend",
            "Low",
        ): (
            "Downtrend with relatively subdued price variability."
        ),
        (
            "Downtrend",
            "Medium",
        ): (
            "Downtrend with volatility near its typical range."
        ),
        (
            "Downtrend",
            "High",
        ): (
            "Downtrend with elevated volatility and larger recent "
            "price movements."
        ),
        (
            "Neutral",
            "Low",
        ): (
            "No clear moving-average trend and volatility is subdued."
        ),
        (
            "Neutral",
            "Medium",
        ): (
            "No clear moving-average trend and volatility is near "
            "its typical range."
        ),
        (
            "Neutral",
            "High",
        ): (
            "No clear moving-average trend, while volatility is "
            "currently elevated."
        ),
    }

    return notes.get(
        (
            trend_signal,
            volatility_risk_level,
        ),
        (
            "Insufficient data is available to produce a detailed "
            "risk summary."
        ),
    )


def build_latest_snapshot(
    df: pd.DataFrame,
) -> dict:
    """
    Build the latest dashboard risk snapshot.
    """
    prepared = prepare_metric_data(df)

    latest_row = prepared.iloc[-1]

    trend_signal = calculate_trend_signal(
        latest_row
    )

    volatility_risk_level = (
        calculate_volatility_risk_level(
            prepared
        )
    )

    maximum_drawdown = calculate_max_drawdown(
        prepared
    )

    year_to_date_return = calculate_ytd_return(
        prepared
    )

    latest_daily_return = latest_row.get(
        "daily_return"
    )

    if pd.isna(latest_daily_return):
        latest_daily_return = None
    else:
        latest_daily_return = float(
            latest_daily_return
        )

    return {
        "ticker": latest_row.get(
            "ticker",
            "",
        ),
        "name": latest_row.get(
            "name",
            "",
        ),
        "latest_date": latest_row["Date"],
        "latest_price": float(
            latest_row["Close"]
        ),
        "latest_daily_return": latest_daily_return,
        "trend_signal": trend_signal,
        "volatility_risk_level": (
            volatility_risk_level
        ),
        "max_drawdown": maximum_drawdown,
        "ytd_return": year_to_date_return,
        "risk_note": build_risk_note(
            trend_signal,
            volatility_risk_level,
        ),
    }