# Project Setup Guide

Step-by-step instructions to run the Commodity Price Risk Monitoring Dashboard locally in VS Code. No paid tools, API keys, or Docker are required.

---

## 1. Open the Project in VS Code

1. Extract/unzip the `commodity-price-risk-dashboard` folder if it isn't already unzipped.
2. Open VS Code.
3. Go to **File → Open Folder...** and select the `commodity-price-risk-dashboard` folder.
4. Open a new terminal in VS Code: **Terminal → New Terminal**.

## 2. Create a Virtual Environment

In the VS Code terminal, run:

```bash
python -m venv .venv
```

Activate it:

**Windows (PowerShell or cmd):**
```bash
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

You should see `(.venv)` appear at the start of your terminal prompt once it's active.

> Tip: If VS Code shows a pop-up asking "Select interpreter", choose the one located inside `.venv`.

## 3. Install Requirements

With the virtual environment active, run:

```bash
pip install -r requirements.txt
```

This installs pandas, numpy, yfinance, streamlit, plotly, and scikit-learn — all free, open-source libraries.

## 4. Download and Process the Data

Run the data fetch script from the project's root folder:

```bash
python src/fetch_data.py
```

This will:
- Download historical daily prices for all 5 default commodities via `yfinance`
- Save per-ticker raw CSV backups in `data/raw/`
- Save a combined, cleaned dataset to `data/processed/commodity_prices.csv`

If you're offline or Yahoo Finance is temporarily unavailable, the script automatically tries to reuse any previously cached CSV files in `data/raw/` instead of failing completely.

## 5. Run the Streamlit Dashboard

Once the data has been fetched, launch the dashboard:

```bash
streamlit run app/streamlit_app.py
```

Streamlit will open a local browser tab (usually at `http://localhost:8501`) showing the dashboard.

---

## Common Errors and Simple Fixes

| Error | Likely Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'streamlit'` (or similar) | Virtual environment not activated, or requirements not installed | Activate `.venv` and re-run `pip install -r requirements.txt` |
| `Data file not found at .../commodity_prices.csv` (shown in the dashboard) | You haven't run the data fetch script yet | Run `python src/fetch_data.py` first |
| `No data returned for ticker ...` / download warnings in the terminal | No internet connection, or Yahoo Finance rate-limited/temporarily down | Wait a few minutes and re-run `fetch_data.py`, or rely on the automatic cached-CSV fallback if you've run it successfully before |
| `streamlit: command not found` | Virtual environment not activated | Re-activate `.venv` before running `streamlit run ...` |
| Port already in use when running Streamlit | Another Streamlit app is already running | Run `streamlit run app/streamlit_app.py --server.port 8502` (or close the other app) |
| Charts look empty / blank | Date range selected is outside available data | Widen the date range in the sidebar |

---

## What Screenshots to Add to GitHub

For a strong GitHub portfolio presentation, add screenshots to your README (e.g. in an `outputs/charts/` or a dedicated `screenshots/` folder) showing:

1. The full dashboard view with the risk insight box visible
2. The price movement + moving average trend chart
3. The rolling volatility chart
4. The simple forecast chart
5. The risk summary table across all 5 commodities

You can embed them in `README.md` using standard Markdown image syntax, e.g.:

```markdown
![Dashboard Overview](outputs/charts/dashboard_overview.png)
```

---

That's it — you now have a fully working, free, local commodity risk monitoring dashboard.
