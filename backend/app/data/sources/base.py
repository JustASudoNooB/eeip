"""Internal raw-data shapes. Adapters produce RawCompany; transform.py turns it into
a CompanySnapshot. All values in ₹ Cr AFTER the adapter (adapters own unit scaling).
"""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class AnnualRow(BaseModel):
    """One fiscal year of standardised statement fields (₹ Cr). None = source lacked it."""
    fy: int
    revenue: float | None = None
    ebit: float | None = None
    pat: float | None = None
    ocf: float | None = None
    capex: float | None = None            # positive number = spend
    equity: float | None = None
    total_debt: float | None = None
    interest_expense: float | None = None
    total_assets: float | None = None
    current_liabilities: float | None = None
    cash: float | None = None              # cash & equivalents (EV bridge)
    ebitda: float | None = None


class RawCompany(BaseModel):
    ticker: str
    name: str = ""
    sector: str = "Unknown"
    is_financial: bool = False
    statement_end: date | None = None      # period end of latest annual statements
    rows: list[AnnualRow] = Field(default_factory=list)   # oldest -> latest
    price: float | None = None             # latest close, ₹ per share
    shares_outstanding: float | None = None  # raw share count
    promoter_holding: list[float] = Field(default_factory=list)  # quarterly, oldest -> latest
    source: str = "unknown"


class SourceAdapter:
    """Protocol: fetch one company's raw data. Raise SourceError on hard failure."""

    name = "base"

    def fetch(self, ticker: str, *, sector: str, is_financial: bool, name: str) -> RawCompany:
        raise NotImplementedError


class SourceError(RuntimeError):
    pass
