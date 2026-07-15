"""
fetch_data.py
--------------
Downloads historical daily commodity futures prices from Yahoo Finance
(using the free `yfinance` library, no API key required) and saves a
cleaned, combined dataset to data/processed/commodity_prices.csv.

If the download fails (no internet, Yahoo Finance issue, etc.), the
script will try to fall back to any previously cached raw CSV files in
data/raw/ so the rest of the project can still run from cached data.

Run this file directly:
    python src/fetch_data.py
"""

import os
import sys
from datetime import datetime

import pandas as pd
import yfinance as yf

# ---------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------
# Default commodity futures tickers. Add more tickers here later if needed.
TICKERS = {
    "CL=F": "WTI Crude Oil",
    "BZ=F": "Brent Crude Oil",
    "GC=F": "Gold",
    "NG=F": "Natural Gas",
    "HG=F": "Copper",
}

# How much history to download
START_DATE = "2018-01-01"
END_DATE = datetime.today().strftime("%Y-%m-%d")

# Relative paths so the project works on any computer
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
OUTPUT_FILE = os.path.join(PROCESSED_DIR, "commodity_prices.csv")


def download_ticker(ticker: str) -> pd.DataFrame:
    """
    Download historical daily price data for a single ticker using yfinance.
    Returns a DataFrame with columns: Date, Close, ticker, name
    Raises an exception if download fails or returns no data.
    """
    df = yf.download(
        ticker,
        start=START_DATE,
        end=END_DATE,
        progress=False,
        auto_adjust=True,  # gives us an adjusted "Close" column directly
    )

    if df is None or df.empty:
        raise ValueError(f"No data returned for ticker {ticker}")

    df = df.reset_index()

    # yfinance sometimes returns MultiIndex columns when downloading a
    # single ticker with newer versions - flatten just in case.
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] if c[0] else c[1] for c in df.columns]

    df = df[["Date", "Close"]].copy()
    df["ticker"] = ticker
    df["name"] = TICKERS[ticker]
    return df


def save_raw_copy(ticker: str, df: pd.DataFrame) -> None:
    """Save a per-ticker raw CSV as a local cache / fallback for next time."""
    safe_name = ticker.replace("=", "_")
    raw_path = os.path.join(RAW_DIR, f"{safe_name}.csv")
    df.to_csv(raw_path, index=False)


def load_cached_copy(ticker: str) -> pd.DataFrame:
    """Load a previously cached raw CSV for a ticker, if it exists."""
    safe_name = ticker.replace("=", "_")
    raw_path = os.path.join(RAW_DIR, f"{safe_name}.csv")
    if os.path.exists(raw_path):
        df = pd.read_csv(raw_path, parse_dates=["Date"])
        return df
    raise FileNotFoundError(f"No cached data found for {ticker} at {raw_path}")


def fetch_all_tickers() -> pd.DataFrame:
    """
    Try to download fresh data for every ticker. If a download fails,
    fall back to any cached raw CSV for that ticker. Combines everything
    into a single long-format DataFrame.
    """
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    all_frames = []

    for ticker, name in TICKERS.items():
        print(f"Fetching {ticker} ({name})...")
        try:
            df = download_ticker(ticker)
            save_raw_copy(ticker, df)
            print(f"  -> Downloaded {len(df)} rows for {ticker}")
        except Exception as e:
            print(f"  -> WARNING: Download failed for {ticker}: {e}")
            print("  -> Trying local cached CSV fallback...")
            try:
                df = load_cached_copy(ticker)
                print(f"  -> Loaded {len(df)} cached rows for {ticker}")
            except Exception as cache_error:
                print(f"  -> ERROR: No cached data available for {ticker}: {cache_error}")
                continue

        all_frames.append(df)

    if not all_frames:
        raise RuntimeError(
            "No data could be downloaded or loaded from cache for any ticker. "
            "Check your internet connection or add cached CSV files to data/raw/."
        )

    combined = pd.concat(all_frames, ignore_index=True)
    combined = combined.sort_values(["ticker", "Date"]).reset_index(drop=True)

    # Basic cleaning: drop missing prices, remove duplicate rows
    combined = combined.dropna(subset=["Close"])
    combined = combined.drop_duplicates(subset=["ticker", "Date"])

    return combined


def main():
    print("=" * 60)
    print("Commodity Price Risk Dashboard - Data Fetch")
    print("=" * 60)

    combined = fetch_all_tickers()
    combined.to_csv(OUTPUT_FILE, index=False)

    print("-" * 60)
    print(f"Saved combined dataset to: {OUTPUT_FILE}")
    print(f"Total rows: {len(combined)}")
    print(f"Tickers included: {sorted(combined['ticker'].unique().tolist())}")
    print("Done.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FATAL ERROR: {exc}")
        sys.exit(1)
