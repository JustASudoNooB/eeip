#!/usr/bin/env python3
"""Build the full NIFTY 500 universe CSV ON YOUR MACHINE from NSE's official list.

NSE moves/blocks endpoints periodically. If the URL 404s, download the
'ind_nifty500list.csv' manually from the NSE indices page and pass its path:
    python scripts/fetch_universe.py [downloaded.csv]
is_financial is derived from the Industry column (Financial Services / Bank / NBFC /
Insurance). Review the output CSV before committing — the flag drives bank exclusions.
"""
import csv
import io
import sys
from pathlib import Path

URL = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
OUT = Path(__file__).resolve().parents[2] / "data" / "universe" / "nifty500.csv"
FIN_WORDS = ("financial", "bank", "nbfc", "insurance")


def main():
    if len(sys.argv) > 1:
        text = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        import requests
        r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        r.raise_for_status()
        text = r.text

    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        industry = (row.get("Industry") or "").strip()
        rows.append({
            "ticker": row["Symbol"].strip(),
            "name": row["Company Name"].strip(),
            "sector": industry or "Unknown",
            "is_financial": str(any(w in industry.lower() for w in FIN_WORDS)).lower(),
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ticker", "name", "sector", "is_financial"])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} constituents -> {OUT}")


if __name__ == "__main__":
    main()
