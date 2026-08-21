"""
This is for Phase 2: Chunking & Embeddings pipeline for SEC filings.

Takes the raw filing .txt files produced by fetch_filings.py and:
  Splits each filing into section-aware chunks, sub-chunking long sections so no single chunk is too
     large to embed well.
  Embeds each chunk using Voyage AI's embedding API bc it is compatible with anthropic.
  Saves chunks + embeddings + metadata to a single JSON file for the next part of the project. 
"""

import os
import re
import json
import glob
import time


FILINGS_DIR = "filings"
OUTPUT_FILE = "chunks_with_embeddings.json"
EMBEDDING_MODEL = "voyage-finance-2"   # domain-tuned for financial text
MAX_CHUNK_WORDS = 400                  # sub-chunk long sections to roughly this size
CHUNK_OVERLAP_WORDS = 50               # overlap between sub-chunks, to keep context across cuts
EMBED_BATCH_SIZE = 8                   # chunks per API call

# 10-Q item labels, by Part. (10-Ks reuse some numbers for different meanings,
# so this map is written specifically for 10-Q filings, matching what
# fetch_filings.py currently pulls. )
TENQ_ITEM_LABELS = {
    ("I", "1"): "Financial Statements",
    ("I", "2"): "Management's Discussion and Analysis (MD&A)",
    ("I", "3"): "Quantitative and Qualitative Disclosures About Market Risk",
    ("I", "4"): "Controls and Procedures",
    ("II", "1"): "Legal Proceedings",
    ("II", "1A"): "Risk Factors",
    ("II", "2"): "Unregistered Sales of Equity Securities",
    ("II", "3"): "Defaults Upon Senior Securities",
    ("II", "4"): "Mine Safety Disclosures",
    ("II", "5"): "Other Information",
    ("II", "6"): "Exhibits",
}


PART_RE = re.compile(r"\bPART\s+(I{1,3}|IV)\b", re.IGNORECASE)

ITEM_RE = re.compile(r"\bItem\s+(\d{1,2}[A-Z]?)\.", re.IGNORECASE)


def find_section_boundaries(text):
    """
    Scan filing text for PART / Item markers, tracking which Part each
    Item falls under. Returns a list of (char_index, part, item) tuples
    in document order.
    """
    current_part = "I"
    combined = []
    for m in PART_RE.finditer(text):
        combined.append((m.start(), "PART", m.group(1).upper()))
    for m in ITEM_RE.finditer(text):
        combined.append((m.start(), "ITEM", m.group(1).upper()))
    combined.sort(key=lambda x: x[0])

    markers = []
    for pos, kind, value in combined:
        if kind == "PART":
            current_part = value
        else:
            markers.append((pos, current_part, value))
    return markers


def split_into_sections(text):
    """
    Split filing text into  tuples. 10-Q/10-K filings  list every Item in a table of contents near
    the top before the real section bodies appear later in the document.
    That means naive splitting on the FIRST occurrence of "Item 2." would
    slice into the TOC, not the actual MD&A section. To handle this, we
    keep the LAST occurrence of each (part, item) pair -- in practice the
    real section body, since the TOC entries all cluster near the start
    and the true section headers appear once each, later, in order.

    Falls back to a single "Full Document" section if no Item markers are
    found (e.g. a non-standard or malformed filing).
    """
    markers = find_section_boundaries(text)
    if not markers:
        return [("", "", "Full Document", text)]

    last_occurrence = {}
    for pos, part, item in markers:
        last_occurrence[(part, item)] = pos
    dedup_markers = sorted(
        [(pos, part, item) for (part, item), pos in last_occurrence.items()],
        key=lambda x: x[0],
    )

    sections = []
    for i, (pos, part, item) in enumerate(dedup_markers):
        end = dedup_markers[i + 1][0] if i + 1 < len(dedup_markers) else len(text)
        section_text = text[pos:end].strip()
        label = TENQ_ITEM_LABELS.get((part, item), f"Item {item}")
        sections.append((part, item, label, section_text))
    return sections


def sub_chunk(text, max_words=MAX_CHUNK_WORDS, overlap_words=CHUNK_OVERLAP_WORDS):
    """Split long section text into overlapping fixed-size word chunks."""
    words = text.split()
    if len(words) <= max_words:
        return [text]

    chunks = []
    start = 0
    while start < len(words):
        end = start + max_words
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap_words
    return chunks


def build_chunks_for_file(filepath):
    """Parse one filing text file into a list of chunk dicts with metadata."""
    filename = os.path.basename(filepath)
    # Expects filenames like nvda_10Q_2025-08-27.txt (as written by fetch_filings.py)
    name_parts = filename.replace(".txt", "").split("_")
    ticker = name_parts[0].upper() if len(name_parts) > 0 else "UNKNOWN"
    form_type = name_parts[1] if len(name_parts) > 1 else "UNKNOWN"
    filing_date = name_parts[2] if len(name_parts) > 2 else "UNKNOWN"

    with open(filepath, "r") as f:
        text = f.read()

    sections = split_into_sections(text)

    chunks = []
    for part, item, label, section_text in sections:
        sub_chunks = sub_chunk(section_text)
        for idx, chunk_text in enumerate(sub_chunks):
            chunks.append({
                "ticker": ticker,
                "form_type": form_type,
                "filing_date": filing_date,
                "part": part,
                "item": item,
                "section_label": label,
                "sub_chunk_index": idx,
                "source": f"{form_type} {filing_date}, Part {part} Item {item} ({label})",
                "text": chunk_text,
            })
    return chunks


REQUEST_INTERVAL_SECONDS = 21  # accounts without billing on file are capped at 3 RPM


def embed_chunks(chunks, model=EMBEDDING_MODEL, batch_size=EMBED_BATCH_SIZE):
    """Call Voyage AI to embed each chunk's text, in batches."""
    import voyageai  # imported here so chunking can be tested without the package installed

    client = voyageai.Client()  # reads VOYAGE_API_KEY

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [c["text"] for c in batch]

        delay = REQUEST_INTERVAL_SECONDS
        for retry in range(6):
            try:
                result = client.embed(texts, model=model, input_type="document")
                break
            except voyageai.error.RateLimitError:
                print(f"  Rate limited, waiting {delay}s before retry...")
                time.sleep(delay)
                delay *= 1.5
        else:
            raise RuntimeError("Gave up after repeated rate-limit errors")

        for chunk, embedding in zip(batch, result.embeddings):
            chunk["embedding"] = embedding
        print(f"  Embedded chunks {i + 1}-{min(i + batch_size, len(chunks))} of {len(chunks)}")
        time.sleep(REQUEST_INTERVAL_SECONDS)
    return chunks


def main():
    filepaths = sorted(glob.glob(os.path.join(FILINGS_DIR, "*.txt")))
    if not filepaths:
        print(f"No .txt files found in {FILINGS_DIR}/. Run fetch_filings.py first.")
        return

    all_chunks = []
    for filepath in filepaths:
        print(f"Chunking {filepath}...")
        file_chunks = build_chunks_for_file(filepath)
        print(f"  -> {len(file_chunks)} chunks")
        all_chunks.extend(file_chunks)

    print(f"\nTotal chunks: {len(all_chunks)}")
    print(f"Embedding with {EMBEDDING_MODEL}...")
    all_chunks = embed_chunks(all_chunks)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(all_chunks, f)

    print(f"\nSaved {len(all_chunks)} chunks with embeddings to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()