"""
Ticker universe for the project: US-listed (domestic filer, standard 10-Q)
semiconductor companies. See HYPOTHESIS.md for why this sector/list.

Excludes foreign private issuers (e.g. ASML, TSMC) since they file 20-F
annual reports instead of 10-Qs and would break the fetch pipeline.
"""

TICKERS = [
    "NVDA", "AMD", "INTC", "TXN", "AVGO", "QCOM", "MU", "ADI", "LRCX",
    "AMAT", "KLAC", "MRVL", "ON", "MCHP", "SWKS", "QRVO", "TER", "ENTG",
    "MPWR", "DIOD", "POWI", "RMBS", "CRUS", "SITM", "ALGM",
]

LOOKBACK_QUARTERS = 12  # ~3 years, see HYPOTHESIS.md
