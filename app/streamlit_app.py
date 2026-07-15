"""
streamlit_app.py
-----------------
Commodity Price Risk Monitoring Dashboard.

Run with:
    streamlit run app/streamlit_app.py

This dashboard reads the pre-downloaded dataset at:
    data/processed/commodity_prices.csv

The dataset is created by:
    python src/fetch_data.py

The dashboard displays commodity price movements, moving-average trends,
rolling volatility, descriptive risk metrics, and a simple linear trend
projection.

This project is intended for educational and portfolio purposes only.
It does not provide financial advice or trading recommendations.
"""

import os
import sys
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ---------------------------------------------------------------------
# PROJECT PATHS
# ---------------------------------------------------------------------
BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

SRC_DIR = os.path.join(
    BASE_DIR,
    "src",
)

DATA_PATH = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "commodity_prices.csv",
)

# Allow imports from the src folder regardless of where Streamlit is run.
if SRC_DIR not in sys.path:
    sys.path.append(SRC_DIR)


from forecasting import simple_linear_forecast  # noqa: E402
from indicators import build_full_indicators  # noqa: E402
from risk_metrics import (  # noqa: E402
    build_latest_snapshot,
    calculate_ytd_return,
)


# ---------------------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="Commodity Price Risk Dashboard",
    page_icon="📊",
    layout="wide",
)


# ---------------------------------------------------------------------
# DATA FUNCTIONS
# ---------------------------------------------------------------------
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    """
    Load and clean the processed commodity-price dataset.
    """
    data = pd.read_csv(path)

    required_columns = {
        "Date",
        "Close",
        "ticker",
        "name",
    }

    missing_columns = required_columns.difference(
        data.columns
    )

    if missing_columns:
        raise ValueError(
            "The processed dataset is missing required columns: "
            f"{sorted(missing_columns)}"
        )

    data["Date"] = pd.to_datetime(
        data["Date"],
        errors="coerce",
    )

    data["Close"] = pd.to_numeric(
        data["Close"],
        errors="coerce",
    )

    data = (
        data
        .dropna(
            subset=[
                "Date",
                "Close",
                "ticker",
                "name",
            ]
        )
        .drop_duplicates(
            subset=[
                "Date",
                "ticker",
            ],
            keep="last",
        )
        .sort_values(
            [
                "ticker",
                "Date",
            ]
        )
        .reset_index(drop=True)
    )

    return data


def get_ticker_options(
    df: pd.DataFrame,
) -> dict:
    """
    Return a display-name-to-ticker mapping.

    Example:
        Gold (GC=F) -> GC=F
    """
    lookup = (
        df[
            [
                "ticker",
                "name",
            ]
        ]
        .drop_duplicates()
        .sort_values("name")
    )

    return {
        f"{row['name']} ({row['ticker']})": row["ticker"]
        for _, row in lookup.iterrows()
    }


def format_percentage(
    value: float | None,
) -> str:
    """
    Format a decimal value as a percentage.
    """
    if value is None or pd.isna(value):
        return "N/A"

    return f"{value:.2%}"


def format_price(
    value: float | None,
) -> str:
    """
    Format a price as US dollars.
    """
    if value is None or pd.isna(value):
        return "N/A"

    return f"${value:,.2f}"


# ---------------------------------------------------------------------
# APP HEADER
# ---------------------------------------------------------------------
st.title(
    "Commodity Price Risk Monitoring Dashboard"
)

st.caption(
    "A portfolio project analysing commodity price movement, "
    "rolling volatility, moving-average trends, and descriptive "
    "risk indicators."
)

st.info(
    "**Disclaimer:** This dashboard is for educational and portfolio "
    "purposes only. It does not provide financial advice, trading "
    "signals, or investment recommendations."
)


# ---------------------------------------------------------------------
# LOAD DATA
# ---------------------------------------------------------------------
if not os.path.exists(DATA_PATH):
    st.error(
        f"Data file not found at:\n\n"
        f"`{DATA_PATH}`\n\n"
        "Run the following command first:\n\n"
        "```bash\n"
        "python src/fetch_data.py\n"
        "```"
    )

    st.stop()


try:
    raw_df = load_data(DATA_PATH)

except (ValueError, OSError, pd.errors.ParserError) as error:
    st.error(
        "The processed commodity dataset could not be loaded."
    )

    st.exception(error)
    st.stop()


if raw_df.empty:
    st.error(
        "The processed commodity dataset does not contain any "
        "valid observations."
    )

    st.stop()


# ---------------------------------------------------------------------
# SIDEBAR CONTROLS
# ---------------------------------------------------------------------
st.sidebar.header(
    "Dashboard Controls"
)

ticker_options = get_ticker_options(
    raw_df
)

selected_label = st.sidebar.selectbox(
    "Select Commodity",
    options=list(
        ticker_options.keys()
    ),
)

selected_ticker = ticker_options[
    selected_label
]

commodity_df = (
    raw_df[
        raw_df["ticker"] == selected_ticker
    ]
    .copy()
    .sort_values("Date")
    .reset_index(drop=True)
)

min_date = commodity_df[
    "Date"
].min().date()

max_date = commodity_df[
    "Date"
].max().date()

date_range = st.sidebar.date_input(
    "Date Range",
    value=(
        min_date,
        max_date,
    ),
    min_value=min_date,
    max_value=max_date,
)


# Streamlit returns two dates when a complete range is selected.
if (
    isinstance(
        date_range,
        (tuple, list),
    )
    and len(date_range) == 2
):
    start_date, end_date = date_range

elif isinstance(date_range, date):
    st.sidebar.warning(
        "Please select both a start date and an end date."
    )
    st.stop()

else:
    st.sidebar.warning(
        "Please select both a start date and an end date."
    )
    st.stop()


if start_date > end_date:
    st.sidebar.error(
        "The start date must be earlier than the end date."
    )

    st.stop()


# Temporary visible confirmation that the selected dates are being used.
st.sidebar.caption(
    f"Active range: {start_date} to {end_date}"
)

forecast_days = st.sidebar.slider(
    "Projection Horizon (business days)",
    min_value=3,
    max_value=14,
    value=7,
    step=1,
)

st.sidebar.caption(
    "Rolling indicators use observations before the selected start "
    "date when available. This prevents the start of the chart from "
    "losing valid moving-average and volatility calculations."
)


# ---------------------------------------------------------------------
# PROCESS SELECTED COMMODITY
# ---------------------------------------------------------------------
selected_period_mask = (
    (
        commodity_df["Date"].dt.date
        >= start_date
    )
    & (
        commodity_df["Date"].dt.date
        <= end_date
    )
)

selected_raw_df = commodity_df.loc[
    selected_period_mask
].copy()


if selected_raw_df.empty:
    st.warning(
        "No price observations are available for the selected date range."
    )

    st.stop()


# Include all observations up to the selected end date.
#
# This allows rolling calculations to use earlier observations while
# ensuring the snapshot, YTD return, and projection do not use data
# after the selected end date.
analysis_history_df = commodity_df[
    commodity_df["Date"].dt.date
    <= end_date
].copy()


try:
    full_indicators_df = build_full_indicators(
        analysis_history_df
    )

except ValueError as error:
    st.error(
        "The selected commodity data could not be processed."
    )

    st.exception(error)
    st.stop()


# Only this date range is displayed in the charts and used for
# selected-period snapshot metrics such as maximum drawdown.
display_df = full_indicators_df[
    (
        full_indicators_df["Date"].dt.date
        >= start_date
    )
    & (
        full_indicators_df["Date"].dt.date
        <= end_date
    )
].copy()


if display_df.empty:
    st.warning(
        "No valid processed observations are available for the "
        "selected period."
    )

    st.stop()


# Snapshot metrics describe the selected dashboard period.
snapshot = build_latest_snapshot(
    display_df
)

# YTD return uses the first available price in the calendar year of the
# selected end date and the latest available price up to that end date.
snapshot["ytd_return"] = calculate_ytd_return(
    full_indicators_df
)

# The projection uses only data available up to the selected end date.
forecast_df = simple_linear_forecast(
    full_indicators_df,
    days_ahead=forecast_days,
)


# ---------------------------------------------------------------------
# RISK SNAPSHOT
# ---------------------------------------------------------------------
st.subheader(
    f"Risk Snapshot: "
    f"{snapshot['name']} "
    f"({snapshot['ticker']})"
)

metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = (
    st.columns(5)
)

metric_col1.metric(
    "Latest Price",
    format_price(
        snapshot["latest_price"]
    ),
)

metric_col2.metric(
    "Latest Daily Return",
    format_percentage(
        snapshot["latest_daily_return"]
    ),
)

metric_col3.metric(
    "Trend Signal",
    snapshot["trend_signal"],
)

metric_col4.metric(
    "Volatility Risk Level",
    snapshot["volatility_risk_level"],
)

metric_col5.metric(
    "Max Drawdown",
    format_percentage(
        snapshot["max_drawdown"]
    ),
)

st.markdown(
    f"**Risk note:** "
    f"{snapshot['risk_note']}"
)

st.markdown(
    f"**Year-to-date return:** "
    f"{format_percentage(snapshot['ytd_return'])}"
)

st.caption(
    f"Snapshot date: "
    f"{pd.to_datetime(snapshot['latest_date']).date()}. "
    "The trend classification compares the 7-day and 20-day moving "
    "averages with the latest selected price. Maximum drawdown describes "
    "the largest peak-to-trough decline within the selected date range."
)

st.divider()


# ---------------------------------------------------------------------
# PRICE MOVEMENT CHART
# ---------------------------------------------------------------------
st.subheader(
    "Price Movement"
)

fig_price = go.Figure()

fig_price.add_trace(
    go.Scatter(
        x=display_df["Date"],
        y=display_df["Close"],
        name="Close Price",
        mode="lines",
    )
)

fig_price.update_layout(
    xaxis_title="Date",
    yaxis_title="Price (USD)",
    height=400,
    hovermode="x unified",
    margin=dict(
        l=20,
        r=20,
        t=30,
        b=20,
    ),
)

fig_price.update_yaxes(
    tickprefix="$",
    separatethousands=True,
)

st.plotly_chart(
    fig_price,
    use_container_width=True,
)


# ---------------------------------------------------------------------
# MOVING AVERAGE TREND CHART
# ---------------------------------------------------------------------
st.subheader(
    "Moving Average Trend"
)

fig_ma = go.Figure()

fig_ma.add_trace(
    go.Scatter(
        x=display_df["Date"],
        y=display_df["Close"],
        name="Close Price",
        mode="lines",
        line=dict(
            width=1,
        ),
    )
)

fig_ma.add_trace(
    go.Scatter(
        x=display_df["Date"],
        y=display_df["ma_7"],
        name="7-day Moving Average",
        mode="lines",
    )
)

fig_ma.add_trace(
    go.Scatter(
        x=display_df["Date"],
        y=display_df["ma_20"],
        name="20-day Moving Average",
        mode="lines",
    )
)

fig_ma.update_layout(
    xaxis_title="Date",
    yaxis_title="Price (USD)",
    height=400,
    hovermode="x unified",
    margin=dict(
        l=20,
        r=20,
        t=30,
        b=20,
    ),
)

fig_ma.update_yaxes(
    tickprefix="$",
    separatethousands=True,
)

st.plotly_chart(
    fig_ma,
    use_container_width=True,
)

st.caption(
    "Uptrend means the 7-day moving average and latest price are "
    "above the 20-day moving average. Downtrend means both are below it. "
    "Mixed conditions are classified as Neutral."
)


# ---------------------------------------------------------------------
# DAILY RETURNS CHART
# ---------------------------------------------------------------------
st.subheader(
    "Daily Returns"
)

fig_returns = go.Figure()

fig_returns.add_trace(
    go.Bar(
        x=display_df["Date"],
        y=display_df["daily_return"],
        name="Daily Return",
    )
)

fig_returns.add_hline(
    y=0,
    line_width=1,
    line_dash="dot",
)

fig_returns.update_layout(
    xaxis_title="Date",
    yaxis_title="Daily Return",
    height=350,
    hovermode="x unified",
    margin=dict(
        l=20,
        r=20,
        t=30,
        b=20,
    ),
)

fig_returns.update_yaxes(
    tickformat=".1%",
)

st.plotly_chart(
    fig_returns,
    use_container_width=True,
)

st.caption(
    "Daily returns measure the percentage change in closing price "
    "between consecutive trading observations. Weekends and market "
    "holidays may appear as gaps."
)


# ---------------------------------------------------------------------
# ROLLING VOLATILITY CHART
# ---------------------------------------------------------------------
st.subheader(
    "Rolling Volatility (Annualised)"
)

volatility_columns = [
    "volatility_30d",
    "volatility_90d",
]

has_volatility_data = (
    display_df[
        volatility_columns
    ]
    .notna()
    .any()
    .any()
)


if not has_volatility_data:
    st.warning(
        "There are not enough valid trading-day observations to "
        "display rolling volatility for this period. The 30-day "
        "measure requires at least 30 daily returns, while the "
        "90-day measure requires at least 90."
    )

else:
    fig_vol = go.Figure()

    if display_df[
        "volatility_30d"
    ].notna().any():
        fig_vol.add_trace(
            go.Scatter(
                x=display_df["Date"],
                y=display_df["volatility_30d"],
                name="30-day Volatility",
                mode="lines",
            )
        )

    if display_df[
        "volatility_90d"
    ].notna().any():
        fig_vol.add_trace(
            go.Scatter(
                x=display_df["Date"],
                y=display_df["volatility_90d"],
                name="90-day Volatility",
                mode="lines",
            )
        )

    fig_vol.update_layout(
        xaxis_title="Date",
        yaxis_title="Annualised Volatility",
        height=350,
        hovermode="x unified",
        margin=dict(
            l=20,
            r=20,
            t=30,
            b=20,
        ),
    )

    fig_vol.update_yaxes(
        tickformat=".0%",
    )

    st.plotly_chart(
        fig_vol,
        use_container_width=True,
    )


st.caption(
    "Rolling volatility is calculated from the standard deviation of "
    "daily returns and annualised using 252 trading days. Earlier price "
    "history may be used to calculate the first visible values in the "
    "selected period."
)


# ---------------------------------------------------------------------
# SIMPLE LINEAR TREND PROJECTION
# ---------------------------------------------------------------------
st.subheader(
    f"Simple {forecast_days}-Business-Day Trend Projection"
)

st.caption(
    "This feature fits a basic linear regression to recent closing "
    "prices and extends that fitted trend across future business days. "
    "It does not account for seasonality, futures contract rolls, "
    "changing volatility, economic events, or nonlinear market "
    "behaviour. It is not a trading signal or financial advice."
)


if forecast_df.empty:
    st.warning(
        "At least 10 valid price observations are required to create "
        "the linear trend projection."
    )

else:
    fig_forecast = go.Figure()

    recent_history = full_indicators_df.tail(
        60
    )

    fig_forecast.add_trace(
        go.Scatter(
            x=recent_history["Date"],
            y=recent_history["Close"],
            name="Recent Price History",
            mode="lines",
        )
    )

    fig_forecast.add_trace(
        go.Scatter(
            x=forecast_df["Date"],
            y=forecast_df["forecast_price"],
            name="Linear Trend Projection",
            mode="lines",
            line=dict(
                dash="dash",
            ),
        )
    )

    fig_forecast.update_layout(
        xaxis_title="Date",
        yaxis_title="Price (USD)",
        height=400,
        hovermode="x unified",
        margin=dict(
            l=20,
            r=20,
            t=30,
            b=20,
        ),
    )

    fig_forecast.update_yaxes(
        tickprefix="$",
        separatethousands=True,
    )

    st.plotly_chart(
        fig_forecast,
        use_container_width=True,
    )


st.divider()


# ---------------------------------------------------------------------
# RISK SUMMARY TABLE
# ---------------------------------------------------------------------
st.subheader(
    "Risk Summary: All Commodities"
)

st.caption(
    "This comparison uses the latest available full-history data for "
    "each commodity and is not affected by the selected date range."
)

summary_rows = []


for ticker in raw_df[
    "ticker"
].dropna().unique():
    ticker_df = raw_df[
        raw_df["ticker"] == ticker
    ].copy()

    try:
        ticker_indicators = build_full_indicators(
            ticker_df
        )

        ticker_snapshot = build_latest_snapshot(
            ticker_indicators
        )

        summary_rows.append(
            ticker_snapshot
        )

    except ValueError:
        continue


if not summary_rows:
    st.warning(
        "No commodity summaries could be calculated."
    )

else:
    summary_df = pd.DataFrame(
        summary_rows
    )

    summary_display = summary_df[
        [
            "name",
            "ticker",
            "latest_price",
            "latest_daily_return",
            "trend_signal",
            "volatility_risk_level",
            "max_drawdown",
            "ytd_return",
        ]
    ].rename(
        columns={
            "name": "Commodity",
            "ticker": "Ticker",
            "latest_price": "Latest Price",
            "latest_daily_return": "Latest Daily Return",
            "trend_signal": "Trend",
            "volatility_risk_level": "Volatility Risk",
            "max_drawdown": "Max Drawdown",
            "ytd_return": "YTD Return",
        }
    )

    st.dataframe(
        summary_display.style.format(
            {
                "Latest Price": "${:,.2f}",
                "Latest Daily Return": "{:.2%}",
                "Max Drawdown": "{:.2%}",
                "YTD Return": "{:.2%}",
            },
            na_rep="N/A",
        ),
        use_container_width=True,
        hide_index=True,
    )


# ---------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------
st.caption(
    "Data source: Yahoo Finance through the free yfinance Python "
    "library. Educational and portfolio use only."
)