# Hypothesis Doc

## Signal

**H1:** A quarter-over-quarter *deterioration* in tone (more hedging/negative
language, expanded or newly-added risk factors) in a company's 10-Q
Risk Factors and MD&A sections predicts *negative* excess return over the
following month, relative to the sector.

**H0 (null):** Filing-text tone changes carry no information about forward
returns beyond what's already priced in.

Why this signal: 10-Qs are dense, filed quarterly, and mostly read by
analysts rather than priced instantly line-by-line — MD&A and Risk Factors
in particular are qualitative and easy for the market to under-react to
relative to the numeric statements. An LLM agent extracting structured
tone/risk features from that qualitative text is a plausible edge case
where automation adds information a human wouldn't have time to re-derive
every quarter across a whole sector.

## Universe

25 US-listed semiconductor companies, all SEC domestic filers that file
standard 10-Qs (excludes ADRs / 20-F foreign private issuers like ASML,
TSMC — different filing regime, would break the pipeline):

NVDA, AMD, INTC, TXN, AVGO, QCOM, MU, ADI, LRCX, AMAT, KLAC, MRVL, ON,
MCHP, SWKS, QRVO, TER, ENTG, MPWR, DIOD, POWI, RMBS, CRUS, SITM, ALGM

Why one sector instead of the broad market: tone/language baselines differ
a lot by industry (a biotech risk factor reads nothing like a bank's), so
pooling cross-sector this early would mostly add noise. A single sector
keeps the "risk factor changed" signal comparable company-to-company. Semis
was the natural choice since the pipeline already targets NVDA and the
sector has clean quarterly earnings cycles.

## Lookback window

**3 years / ~12 quarters per company** (roughly 2023-Q3 through latest).

25 tickers x 12 quarters ≈ 300 filing observations — enough for a first
IC/regression read without a multi-week scrape. Extendable to 4-5 years
later if week 4's initial signal check looks promising and needs more
statistical power.

## Target variable

Forward return = stock return over the 21 trading days following the
filing date, **minus** the equal-weighted return of the other 24 tickers
in the universe over the same window (sector-relative, not raw — isolates
whether this filing said something *differently* than its peers, not
whether semis as a whole moved).

## Success criteria (go/no-go, checked end of Week 4)

- Information Coefficient (rank correlation between signal and forward
  excess return) magnitude ≥ 0.05 with p < 0.10 — a weak but real signal
  bar, not a high one, since this is a first pass.
- Sign of the relationship matches H1 (negative tone → negative excess
  return).
- If neither holds: don't force a Week 5 backtest on noise — revisit the
  signal definition (e.g. try Legal Proceedings section, or guidance
  language instead of Risk Factors/MD&A) before continuing.

## Known limitations (stated up front, not discovered later)

- **Small sample.** ~300 filing-quarters is thin for a rigorous backtest;
  treat results as directional, not a claim of a tradeable strategy.
- **Survivorship bias.** The universe is today's list of semis companies —
  anyone delisted/acquired in the lookback window is invisible. Worth a
  sentence in the final writeup, not worth fixing for a recruiting project.
- **Single sector, single signal family.** Findings won't generalize to
  other industries without re-validating tone baselines.
- **No look-ahead guardrails yet on the LLM step** — the extraction agent
  must only ever see one filing at a time, never future filings or price
  data, or the "signal" becomes contaminated. This is a correctness
  requirement for Week 3, not just a nice-to-have.
