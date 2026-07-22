SEC EDGAR Filings Fetcher

Downloads and extracts text from SEC 10-Q filings via the EDGAR full-text submissions API.
Status
Week 1: early stage. Currently fetches NVIDIA 10-Q filings only.

What the project currrently does:
Queries data.sec.gov/submissions/CIK{cik}.json for a company's filing history.
Filters for 10-Q filings.
Downloads the primary document for the 4 most recent 10-Qs from EDGAR's archive.
Strips HTML with BeautifulSoup and saves plain text to filings/nvda_10Q_{date}.txt.

Notes / known limitations
Hardcoded to a single ticker (NVDA) and a single form type (10-Q).
get_text() flattens tables sp financial statement structure (balance sheet, income statement) is lost in the output. Fine for full-text search, not for structured data extraction, which I will update in the future.
0.5s delay between requests; SEC allows up to 10 req/sec, so this is conservative but should be increased if scaling to more filings/companies.
No retry/backoff on rate limiting or transient failures.

Learning Log:

Tutorials I have watched so far to implement the project are as follows: 

Web Scraping with Python - Beautiful Soup Crash Course — freeCodeCamp.org
Requests Library in Python - Beginner Crash Course — NeuralNine
A Beginner's Guide to Vector Embeddings — Colin Talks Tech
Python OOP Tutorials — Corey Schafer