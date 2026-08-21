"""
Phase 1: Fetch SEC 10-Q filings for the project universe (see universe.py).

For each ticker: looks up its CIK via SEC's ticker-to-CIK mapping, pulls
filing history from the submissions API, downloads the primary document
for the most recent LOOKBACK_QUARTERS 10-Qs, strips HTML, and saves plain
text to filings/{ticker}_10Q_{date}.txt.

Idempotent: skips any (ticker, date) pair already saved on disk, so it's
safe to re-run after a partial failure or to bump LOOKBACK_QUARTERS later.
"""

import requests
from bs4 import BeautifulSoup
import os
import json
import time

from universe import TICKERS, LOOKBACK_QUARTERS

HEADERS = {"User-Agent": "Derin Ozkan derinozkan713@gmail.com"}
FILINGS_DIR = "filings"
TICKER_MAP_CACHE = "company_tickers.json"
REQUEST_DELAY_SECONDS = 0.3  # SEC allows up to 10 req/sec; stay well under it


def load_ticker_to_cik():
    """Return {ticker: zero-padded 10-digit CIK}, caching SEC's mapping file locally."""
    if not os.path.exists(TICKER_MAP_CACHE):
        resp = requests.get("https://www.sec.gov/files/company_tickers.json", headers=HEADERS)
        resp.raise_for_status()
        with open(TICKER_MAP_CACHE, "w") as f:
            f.write(resp.text)

    with open(TICKER_MAP_CACHE) as f:
        raw = json.load(f)

    return {
        entry["ticker"].upper(): str(entry["cik_str"]).zfill(10)
        for entry in raw.values()
    }


def fetch_10q_filings(cik, limit=LOOKBACK_QUARTERS):
    """Return up to `limit` most recent 10-Q filings for one company as
    (filing_date, doc_url) tuples, newest first."""
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    resp = requests.get(url, headers=HEADERS)
    resp.raise_for_status()
    recent = resp.json()["filings"]["recent"]

    tenq_indices = [i for i, form in enumerate(recent["form"]) if form == "10-Q"]

    results = []
    for i in tenq_indices[:limit]:
        accession_no_dashes = recent["accessionNumber"][i].replace("-", "")
        doc_url = (
            f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
            f"{accession_no_dashes}/{recent['primaryDocument'][i]}"
        )
        results.append((recent["filingDate"][i], doc_url))
    return results


def save_filing_text(ticker, filing_date, doc_url):
    """Download one filing, strip HTML, save as plain text. Skips if already saved."""
    out_path = f"{FILINGS_DIR}/{ticker.lower()}_10Q_{filing_date}.txt"
    if os.path.exists(out_path):
        return "skipped"

    resp = requests.get(doc_url, headers=HEADERS)
    if resp.status_code != 200:
        print(f"    Failed ({resp.status_code}) for {doc_url}")
        return "failed"

    soup = BeautifulSoup(resp.text, "html.parser")
    clean_text = soup.get_text(separator=" ", strip=True)

    with open(out_path, "w") as f:
        f.write(clean_text)
    return "saved"


def main():
    os.makedirs(FILINGS_DIR, exist_ok=True)
    ticker_to_cik = load_ticker_to_cik()

    summary = {"saved": 0, "skipped": 0, "failed": 0, "missing_cik": 0}

    for ticker in TICKERS:
        cik = ticker_to_cik.get(ticker)
        if cik is None:
            print(f"{ticker}: no CIK found in SEC mapping, skipping")
            summary["missing_cik"] += 1
            continue

        try:
            filings = fetch_10q_filings(cik)
        except requests.RequestException as e:
            print(f"{ticker}: failed to fetch filing list ({e}), skipping")
            summary["failed"] += 1
            continue

        print(f"{ticker}: found {len(filings)} 10-Q filings")
        time.sleep(REQUEST_DELAY_SECONDS)

        for filing_date, doc_url in filings:
            status = save_filing_text(ticker, filing_date, doc_url)
            summary[status] += 1
            print(f"  {filing_date}: {status}")
            if status != "skipped":
                time.sleep(REQUEST_DELAY_SECONDS)

    print(f"\nDone. {summary}")


if __name__ == "__main__":
    main()
