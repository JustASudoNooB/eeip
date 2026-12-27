"""CompanySnapshot — the standardized interface between the data layer and every engine.

This is the Phase 1 contract: the data layer's job is to populate this model from
free sources (yfinance / NSE archives / supplementary). Engines never touch raw
sources (constitution §9). All monetary values in ₹ Cr; series oldest -> latest.
"""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class FYPoint(BaseModel):
    fy: int          # fiscal year, e.g. 2024
    value: float


class CompanySnapshot(BaseModel):
    ticker: str
    name: str = ""
    sector: str = "Unknown"
    is_financial: bool = False           # banks / NBFCs / insurers -> spec §3 variant
    as_of: date
    source: str = "fixture"
    quarters_stale: int = 0              # feeds caveat C6

    # Latest TTM / FY statement fields
    pat: float | None = None
    equity: float | None = None          # shareholders' equity (avg where available)
    ebit: float | None = None
    revenue: float | None = None
    total_assets: float | None = None
    current_liabilities: float | None = None
    total_debt: float | None = None
    interest_expense: float | None = None
    cash: float | None = None
    ebitda: float | None = None
    price: float | None = None               # ₹ per share, latest close
    shares_outstanding: float | None = None  # raw count

    # Series (annual, oldest -> latest)
    revenue_series: list[FYPoint] = Field(default_factory=list)
    pat_series: list[FYPoint] = Field(default_factory=list)
    ocf_series: list[FYPoint] = Field(default_factory=list)
    capex_series: list[FYPoint] = Field(default_factory=list)
    op_margin_series: list[FYPoint] = Field(default_factory=list)  # %

    # Quarterly promoter holding %, oldest -> latest (free shareholding-pattern sliver)
    promoter_holding_series: list[float] = Field(default_factory=list)

    sector_peer_count: int | None = None     # peers sharing this sector in the loaded universe

    # Context computed by the data layer across the universe
    sector_pctl: dict[str, float] = Field(default_factory=dict)   # metric key -> raw-value pctl
    hist_avg: dict[str, float] = Field(default_factory=dict)      # metric key -> 5Y self-avg
    sector_avg: dict[str, float] = Field(default_factory=dict)    # metric key -> sector mean
