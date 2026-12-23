from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup


SOURCES = {
    "us": {
        "company": "Apple Inc.",
        "path": "data/raw/apple/apple_2024_10k.html",
        "url": (
            "https://www.sec.gov/Archives/edgar/data/"
            "320193/000032019324000123/aapl-20240928.htm"
        )
    },

    "india": {
        "company": "Infosys Limited",
        "path": "data/raw/infosys/financials_2024.pdf",
        "url": (
            "https://www.infosys.com/investors/reports-filings/"
            "quarterly-results/2023-2024/q4/documents/"
            "consolidated/consol-fy24-annual-finstatement.pdf"
        )
    }
}


def split_text(text, size=180, overlap=40):

    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("Invalid chunk configuration.")

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = min(start + size, len(words))

        chunks.append(" ".join(words[start:end]))

        if end == len(words):
            break

        start = end - overlap

    return chunks


def load_chunks(market):

    source = SOURCES[market]

    path = Path(source["path"])

    if not path.exists():
        raise FileNotFoundError(path)

    sections = []

    if path.suffix.lower() == ".pdf":

        with pymupdf.open(path) as document:

            for number, page in enumerate(document, start=1):

                text = page.get_text(sort=True)

                sections.append((f"PDF page {number}", text))

    else:

        soup = BeautifulSoup(
            path.read_bytes(),
            "html.parser"
        )

        for tag in soup.find_all(
            ["script", "style", "head", "ix:hidden", "ix:header"]
        ):
            tag.decompose()

        sections.append(
            ("HTML annual report", soup.get_text(" ", strip=True))
        )

    chunks = []

    for location, text in sections:

        for part in split_text(text):

            chunk_id = f"{market}-{len(chunks) + 1:04d}"

            chunks.append({
                "id": chunk_id,
                "market": market,
                "company": source["company"],
                "year": 2024,
                "source_url": source["url"],
                "location": location,
                "text": part
            })

    if not chunks:
        raise ValueError("No document text extracted.")

    return chunks