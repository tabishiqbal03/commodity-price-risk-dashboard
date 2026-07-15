# Commodity Price Risk Monitoring Dashboard

A Python and Streamlit dashboard for analysing commodity futures price movements, daily returns, moving-average trends, rolling volatility, drawdowns, and simple short-term trend projections.

The project is designed as an educational risk-monitoring and data analytics tool rather than a trading system.

> **Disclaimer:** This project is for educational and portfolio purposes only. Nothing in this dashboard constitutes financial advice, a trading signal, or a recommendation to buy or sell any asset.

---

## Project Overview

Commodity markets can experience substantial price movements due to changes in supply and demand, geopolitical developments, weather conditions, production decisions, and wider macroeconomic factors.

This project provides an interactive dashboard that:

- downloads historical daily commodity futures prices
- cleans and combines time-series data with Python and pandas
- calculates daily returns and moving averages
- measures annualised rolling volatility
- calculates maximum drawdown and year-to-date return
- classifies moving-average trends and volatility risk levels
- generates a simple short-term linear trend projection
- presents the results through an interactive Streamlit interface

The dashboard covers five widely followed commodity futures markets and can be extended to support additional instruments.

---

## Business Problem

Analysts and risk teams often need to quickly assess:

- whether a commodity is currently trending upward, downward, or showing mixed conditions
- whether recent volatility is relatively low, typical, or elevated
- how far the price has fallen from its previous peak
- how current performance compares with the beginning of the calendar year
- how risk conditions differ across several commodities
- what the recent price trend would look like if extended over the next few business days

This project brings these measures together in a single dashboard using freely available data and open-source Python tools.

---

## Why Commodity Risk Monitoring Matters

Commodity price movements can affect:

- energy and production costs
- manufacturer input costs
- transport and logistics costs
- producer and consumer hedging decisions
- investment portfolio risk
- inflation expectations
- corporate planning and budgeting

Monitoring price behaviour, volatility, and drawdown can help analysts identify periods in which market conditions have become less stable.

The indicators in this project are descriptive. They are intended to support analysis and reporting rather than predict future market movements with certainty.

---

## Dashboard Features

The dashboard includes:

- commodity selector
- custom date-range filter
- latest price snapshot
- latest daily return
- moving-average trend classification
- volatility risk classification
- maximum drawdown for the selected period
- year-to-date return up to the selected end date
- plain-English risk summary
- historical price chart
- 7-day and 20-day moving-average chart
- daily returns chart
- 30-day and 90-day annualised rolling volatility chart
- 3-to-14-business-day linear trend projection
- comparison table covering all supported commodities

Rolling indicators use earlier observations when available, even when the user selects a shorter display period. This allows moving averages and rolling volatility to remain available near the beginning of the selected chart range.

---

## Supported Commodities

| Ticker | Commodity |
|---|---|
| `CL=F` | WTI Crude Oil |
| `BZ=F` | Brent Crude Oil |
| `GC=F` | Gold |
| `NG=F` | Natural Gas |
| `HG=F` | Copper |

Additional tickers can be added by updating the ticker configuration in:

```text
src/fetch_data.py
```

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| pandas | Data cleaning and time-series processing |
| NumPy | Numerical calculations and annualisation |
| yfinance | Historical commodity futures data |
| Streamlit | Interactive dashboard interface |
| Plotly | Interactive financial and risk charts |
| scikit-learn | Simple linear regression trend projection |

No paid API keys, subscriptions, databases, or cloud services are required.

---

## Project Structure

```text
commodity-price-risk-dashboard/
│
├── app/
│   └── streamlit_app.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── outputs/
│   └── charts/
│
├── src/
│   ├── fetch_data.py
│   ├── forecasting.py
│   ├── indicators.py
│   └── risk_metrics.py
│
├── .gitignore
├── PROJECT_SETUP_GUIDE.md
├── README.md
└── requirements.txt
```

---

## Project Workflow

### 1. Data Collection

`src/fetch_data.py` downloads daily historical prices for each supported commodity.

The script:

- downloads price data through `yfinance`
- saves individual raw CSV files in `data/raw/`
- combines the cleaned observations
- saves the final dataset as:

```text
data/processed/commodity_prices.csv
```

If a live download fails and cached data is available, the script can fall back to the existing raw CSV file.

### 2. Time-Series Indicators

`src/indicators.py` calculates:

- daily percentage returns
- 7-day simple moving average
- 20-day simple moving average
- 30-day rolling volatility
- 90-day rolling volatility

Rolling volatility is annualised using 252 trading days.

### 3. Risk Metrics

`src/risk_metrics.py` calculates:

- moving-average trend classification
- volatility risk level
- maximum drawdown
- year-to-date return
- latest risk snapshot
- descriptive risk note

### 4. Trend Projection

`src/forecasting.py` fits a simple linear regression to recent closing prices and extends the fitted trend across future business days.

The model is deliberately simple and is included to demonstrate an understandable forecasting workflow rather than provide a trading prediction.

### 5. Dashboard

`app/streamlit_app.py` brings the data, indicators, metrics, charts, and projection together in an interactive Streamlit application.

---

## Indicator Methodology

### Daily Return

Daily return measures the percentage change between consecutive closing prices:

```text
Daily Return = Current Close / Previous Close - 1
```

Values are stored internally as decimals and displayed as percentages in the dashboard.

### Moving Averages

The dashboard uses:

- 7-day simple moving average
- 20-day simple moving average

These smooth short-term price movements and support the trend classification.

### Trend Classification

The latest trend is classified as:

- **Uptrend:** the 7-day moving average is above the 20-day moving average and the latest price is above the 20-day moving average
- **Downtrend:** the 7-day moving average is below the 20-day moving average and the latest price is below the 20-day moving average
- **Neutral:** the conditions are mixed or insufficient data is available

These labels describe recent price structure. They are not buy or sell signals.

### Rolling Volatility

Rolling volatility is calculated as the rolling standard deviation of daily returns and annualised using:

```text
Annualised Volatility =
Rolling Standard Deviation × Square Root of 252
```

The dashboard shows:

- 30-day annualised volatility
- 90-day annualised volatility

A valid rolling value requires enough preceding return observations. For this reason, short periods may not contain enough data to display both volatility measures.

### Volatility Risk Level

The latest 30-day volatility reading is compared with the available volatility distribution for the relevant analysis dataset.

The classification is:

- **Low:** below the 25th percentile
- **Medium:** between the 25th and 75th percentiles
- **High:** above the 75th percentile

This allows each commodity to be assessed relative to its own historical behaviour.

### Maximum Drawdown

Maximum drawdown measures the largest peak-to-trough price decline within the selected dashboard period.

A result of `-20%` means that the largest decline from a previous running peak was 20%.

### Year-to-Date Return

Year-to-date return is calculated from the first available observation in the calendar year of the selected end date to the latest available observation up to that end date.

Changing only the selected start date does not affect this metric. Changing the selected end date can change the result.

### Linear Trend Projection

The projection:

1. selects the most recent price observations available up to the selected end date
2. creates a numerical observation index
3. fits a linear regression model
4. extends the fitted line across the selected number of future business days

The result is a linear trend projection rather than a complete commodity forecasting model.

---

## Date-Range Behaviour

The dashboard applies the selected date range differently depending on the metric.

The following use the selected period:

- price chart
- moving-average chart
- daily returns chart
- rolling volatility chart
- latest selected price
- latest selected daily return
- trend classification
- selected-period maximum drawdown

Year-to-date return uses the beginning of the selected end date's calendar year through the selected end date.

The bottom **Risk Summary: All Commodities** table uses the latest full-history data for each commodity and is intentionally not affected by the date selector.

---

## Screenshots

### Dashboard Overview

![Commodity dashboard overview](outputs/charts/dashboard_overview.png)

### Price and Trend Analysis

![Commodity price and moving-average analysis](outputs/charts/price_and_trend_analysis.png)

### Returns and Rolling Volatility

![Daily returns and rolling volatility analysis](outputs/charts/returns_and_volatility.png)

### Trend Projection and Risk Summary

![Linear trend projection and commodity risk summary](outputs/charts/projection_and_risk_summary.png)

## Installation

### Requirements

- Python 3.12 recommended
- Git
- internet connection for the initial data download

The dashboard can subsequently use the locally stored processed CSV data.

### 1. Clone the Repository

```bash
git clone <repository-url>
cd commodity-price-risk-dashboard
```

### 2. Create a Virtual Environment

Windows:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download and Process the Data

```bash
python src/fetch_data.py
```

### 5. Launch the Dashboard

```bash
streamlit run app/streamlit_app.py
```

Streamlit will display the local dashboard address in the terminal, usually:

```text
http://localhost:8501
```

---

## Updating the Data

To refresh the local commodity dataset, run:

```bash
python src/fetch_data.py
```

Then restart or refresh the Streamlit dashboard.

The date displayed in the dashboard depends on the latest observation available in the downloaded dataset.

---

## Example Analytical Uses

The dashboard can be used to:

- compare current volatility conditions across commodities
- identify uptrend, downtrend, and neutral moving-average structures
- investigate periods of elevated price instability
- compare drawdown severity between selected periods
- review year-to-date performance
- explore how changing the date range affects risk metrics
- demonstrate an end-to-end time-series analytics workflow

---

## Limitations

- Yahoo Finance data may contain delays, gaps, adjustments, or changes in availability.
- The downloaded futures symbols represent continuous market series rather than individual contract-level datasets.
- Continuous futures data may contain effects associated with contract transitions.
- The linear trend projection does not account for seasonality.
- The projection does not explicitly model volatility changes.
- The projection does not incorporate economic announcements, geopolitical events, weather events, or supply-and-demand information.
- The projection assumes a linear relationship and does not model nonlinear market behaviour.
- Business-day dates do not guarantee that every projected date is an exchange trading session.
- Moving averages and volatility measures depend on the selected window lengths.
- The volatility risk classification is relative to the available historical observations and may change when the dataset is refreshed.
- Historical performance and descriptive indicators do not guarantee future results.

---

## Future Improvements

Potential extensions include:

- configurable moving-average and volatility windows
- commodity correlation matrix
- rolling correlations between energy and metals
- historical volatility percentile display
- monthly return and volatility seasonality charts
- benchmark comparison against a naive last-price projection
- model error metrics and backtesting
- downloadable CSV or Excel risk reports
- automated scheduled data refresh
- additional agricultural and soft commodity futures
- improved exchange-calendar handling
- deployment through Streamlit Community Cloud

---

## Skills Demonstrated

- Python programming
- pandas time-series processing
- financial data cleaning
- daily return calculations
- rolling-window analytics
- annualised volatility
- moving-average trend analysis
- maximum drawdown
- year-to-date performance
- regression modelling
- interactive dashboard development
- Plotly visualisation
- risk reporting
- input validation and error handling
- modular project organisation

---

## Disclaimer

This repository is an educational portfolio project.

The calculations, charts, classifications, risk notes, and projections are provided for demonstration purposes only. They should not be interpreted as financial advice, investment recommendations, or trading instructions.