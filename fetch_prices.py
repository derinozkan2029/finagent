"""
Phase 1 (price side): pull daily prices for the project universe and
provide a forward-return helper aligned to filing dates.

Saves long-format daily closes to prices.csv: date, ticker, close.
"""

import pandas as pd
import yfinance as yf

from universe import TICKERS

START_DATE = "2023-01-01"  # buffer before the earliest 10-Q in the lookback window
OUTPUT_FILE = "prices.csv"
FORWARD_WINDOW_TRADING_DAYS = 21  # ~1 month, see HYPOTHESIS.md


def download_prices(tickers=TICKERS, start=START_DATE):
    """Download daily close prices for all tickers, long format."""
    data = yf.download(tickers, start=start, auto_adjust=True, progress=False)["Close"]
    long_df = data.reset_index().melt(id_vars="Date", var_name="ticker", value_name="close")
    long_df = long_df.dropna(subset=["close"]).sort_values(["ticker", "Date"])
    long_df.columns = ["date", "ticker", "close"]
    return long_df


def forward_return(prices, ticker, filing_date, horizon=FORWARD_WINDOW_TRADING_DAYS):
    """
    Return over `horizon` trading days following filing_date, for one ticker.
    Returns None if there isn't enough future price data yet (e.g. a filing
    from the last few weeks).
    """
    series = prices[prices["ticker"] == ticker].reset_index(drop=True)
    after = series[series["date"] >= pd.Timestamp(filing_date)]
    if len(after) <= horizon:
        return None
    start_price = after.iloc[0]["close"]
    end_price = after.iloc[horizon]["close"]
    return end_price / start_price - 1


def sector_relative_return(prices, ticker, filing_date, universe=TICKERS, horizon=FORWARD_WINDOW_TRADING_DAYS):
    """Ticker's forward return minus the equal-weighted forward return of the rest of the universe."""
    own = forward_return(prices, ticker, filing_date, horizon)
    if own is None:
        return None
    peers = [t for t in universe if t != ticker]
    peer_returns = [
        r for t in peers
        if (r := forward_return(prices, t, filing_date, horizon)) is not None
    ]
    if not peer_returns:
        return None
    peer_avg = sum(peer_returns) / len(peer_returns)
    return own - peer_avg


def main():
    print(f"Downloading prices for {len(TICKERS)} tickers from {START_DATE}...")
    prices = download_prices()
    prices.to_csv(OUTPUT_FILE, index=False)
    print(f"Saved {len(prices)} rows to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
