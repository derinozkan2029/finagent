import requests
from bs4 import BeautifulSoup
import os
import time

headers = {"User-Agent": "Derin Ozkan derinozkan713@gmail.com"}  

cik = "0001045810"  # Nvidia's CIK
url = f"https://data.sec.gov/submissions/CIK{cik}.json"

response = requests.get(url, headers=headers)
data = response.json()

recent = data["filings"]["recent"]
forms = recent["form"]
accession_numbers = recent["accessionNumber"]
filing_dates = recent["filingDate"]
primary_documents = recent["primaryDocument"]

tenq_indices = [i for i, form in enumerate(forms) if form == "10-Q"]
print(f"Found {len(tenq_indices)} 10-Q filings")

os.makedirs("filings", exist_ok=True)

for i in tenq_indices[:4]:
    accession_no_dashes = accession_numbers[i].replace("-", "")
    doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_no_dashes}/{primary_documents[i]}"

    print(f"Fetching {filing_dates[i]}: {doc_url}")
    doc_response = requests.get(doc_url, headers=headers)

    # if it is not success
    if doc_response.status_code != 200:
        print(f"  Failed with status {doc_response.status_code}, skipping")
        continue

    soup = BeautifulSoup(doc_response.text, "html.parser")
    # separating the text
    clean_text = soup.get_text(separator=" ", strip=True)

    filename = f"filings/nvda_10Q_{filing_dates[i]}.txt"
    with open(filename, "w") as f:
        f.write(clean_text)

    print(f"  Saved {len(clean_text)} characters to {filename}")
    time.sleep(0.5)

print("Done.")