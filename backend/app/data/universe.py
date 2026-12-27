"""Universe loader — NIFTY 500 constituents from a committed CSV (authoritative for
sector + is_financial). Seed CSV ships with 15 majors so the pipeline runs day one;
scripts/fetch_universe.py builds the full 500 on your machine from NSE's official list.
"""
from __future__ import annotations

import csv
from pathlib import Path

from pydantic import BaseModel

DEFAULT_CSV = Path(__file__).resolve().parents[3] / "data" / "universe" / "nifty500.csv"


class UniverseMember(BaseModel):
    ticker: str
    name: str
    sector: str
    is_financial: bool


def load_universe(path: Path | None = None) -> list[UniverseMember]:
    p = path or DEFAULT_CSV
    with open(p, newline="", encoding="utf-8") as f:
        return [UniverseMember(ticker=row["ticker"], name=row["name"], sector=row["sector"],
                               is_financial=row["is_financial"].strip().lower() in ("1", "true", "yes"))
                for row in csv.DictReader(f)]
