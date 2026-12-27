"""Cross-sectional context — the piece that makes the two-axis verdict possible.

Computes, across the whole universe:
- sector_pctl[key]: RAW-VALUE percentile within the company's sector (interpret.py
  inverts for lower-is-better metrics — semantics documented in base.py)
- sector_avg[key]:  sector mean of the latest value
- hist_avg[key]:    company's own mean over up to the last 5 fiscal years

Rank-then-count percentile, no scipy (lesson carried over from MFRIP).
Pools need >= MIN_PEERS members or the percentile is honestly omitted.
"""
from __future__ import annotations

from collections import Counter
from statistics import mean, pstdev

from app.data.sources.base import AnnualRow, RawCompany
from app.schemas.snapshot import CompanySnapshot

MIN_PEERS = 3
HIST_YEARS = 5
MIN_HIST = 3

_INDUSTRIAL_ONLY = {"roce", "debt_to_equity", "interest_coverage",
                    "op_margin", "net_margin", "cash_conversion", "margin_stability",
                    "ev_ebitda"}


def _row_metrics(r: AnnualRow) -> dict[str, float | None]:
    def div(a, b, scale=100.0):
        return a / b * scale if a is not None and b not in (None, 0) else None
    ce = (r.total_assets - r.current_liabilities
          if r.total_assets is not None and r.current_liabilities is not None else None)
    return {
        "roe": div(r.pat, r.equity),
        "roce": div(r.ebit, ce),
        "debt_to_equity": div(r.total_debt, r.equity, scale=1.0),
        # near-zero interest = effectively debt-free; a 5000x ICR would wreck the pool
        "interest_coverage": (div(r.ebit, r.interest_expense, scale=1.0)
                              if r.interest_expense is not None and r.interest_expense >= 0.5 else None),
        "op_margin": div(r.ebit, r.revenue),
        "net_margin": div(r.pat, r.revenue),
    }


def _multi_year_stats(rows: list[AnnualRow]) -> dict[str, float]:
    """cash_conversion (3Y OCF/PAT) and margin_stability (5Y op-margin stdev) — the two
    multi-year metrics the engine expects sector pools for (M9/M11)."""
    out: dict[str, float] = {}
    ocf3 = [r.ocf for r in rows[-3:] if r.ocf is not None]
    pat3 = [r.pat for r in rows[-3:] if r.pat is not None]
    if len(ocf3) == 3 and len(pat3) == 3 and sum(pat3) > 0:
        out["cash_conversion"] = sum(ocf3) / sum(pat3) * 100
    margins = [r.ebit / r.revenue * 100 for r in rows[-5:]
               if r.ebit is not None and r.revenue not in (None, 0)]
    if len(margins) >= 3:
        out["margin_stability"] = pstdev(margins)
    return out


def _cagr(rows: list[AnnualRow], field: str) -> float | None:
    vals = [(r.fy, getattr(r, field)) for r in rows if getattr(r, field) is not None]
    if len(vals) >= 6:
        vals = vals[-6:]
    elif len(vals) >= 4:
        vals = vals[-4:]
    else:
        return None
    start, end = vals[0][1], vals[-1][1]
    if start <= 0 or end <= 0:
        return None
    return ((end / start) ** (1 / (len(vals) - 1)) - 1) * 100


def latest_values(raw: RawCompany) -> dict[str, float]:
    """Latest raw metric values used for sector pools."""
    out: dict[str, float] = {}
    if raw.rows:
        for k, v in _row_metrics(raw.rows[-1]).items():
            if v is not None:
                out[k] = v
        if raw.rows[-1].revenue is not None:
            out["revenue"] = raw.rows[-1].revenue  # size positioning (Company engine, Phase 2)
    out.update(_multi_year_stats(raw.rows))
    # valuation multiples (need spot price + shares)
    if raw.price and raw.shares_outstanding and raw.rows:
        mcap = raw.price * raw.shares_outstanding / 1e7  # ₹ Cr
        last = raw.rows[-1]
        if last.pat and last.pat > 0:
            out["pe"] = mcap / last.pat
            out["earnings_yield"] = last.pat / mcap * 100
        if last.equity and last.equity > 0:
            out["pb"] = mcap / last.equity
        if last.ebitda and last.ebitda > 0:
            ev = mcap + (last.total_debt or 0) - (last.cash or 0)
            if ev > 0:
                out["ev_ebitda"] = ev / last.ebitda
    rc, pc = _cagr(raw.rows, "revenue"), _cagr(raw.rows, "pat")
    if rc is not None:
        out["revenue_cagr"] = rc
    if pc is not None:
        out["pat_cagr"] = pc
    if raw.is_financial:
        for k in list(out):
            if k in _INDUSTRIAL_ONLY:
                del out[k]  # keep sector pools clean of not-meaningful bank ratios
    return out


def hist_averages(raw: RawCompany) -> dict[str, float]:
    per_key: dict[str, list[float]] = {}
    for r in raw.rows[-HIST_YEARS:]:
        for k, v in _row_metrics(r).items():
            if v is not None:
                per_key.setdefault(k, []).append(v)
    out = {k: mean(vs) for k, vs in per_key.items() if len(vs) >= MIN_HIST}
    if raw.is_financial:
        out = {k: v for k, v in out.items() if k not in _INDUSTRIAL_ONLY}
    return out


def percentile_rank(pool: list[float], v: float) -> float | None:
    n = len(pool)
    if n < MIN_PEERS:
        return None
    below = sum(1 for x in pool if x < v)
    equal = sum(1 for x in pool if x == v)
    return 100.0 * (below + 0.5 * (equal - 1)) / (n - 1)


def enrich(raws: list[RawCompany], snaps: list[CompanySnapshot]) -> None:
    """Fill sector_pctl / sector_avg / hist_avg in place across the universe."""
    latest = {r.ticker: latest_values(r) for r in raws}

    pools: dict[tuple[str, str], list[float]] = {}
    for r in raws:
        for k, v in latest[r.ticker].items():
            pools.setdefault((r.sector, k), []).append(v)

    sector_avgs = {sk: mean(vs) for sk, vs in pools.items() if len(vs) >= MIN_PEERS}

    sector_counts = Counter(r.sector for r in raws)
    raw_by_ticker = {r.ticker: r for r in raws}
    for s in snaps:
        r = raw_by_ticker[s.ticker]
        mine = latest[s.ticker]
        s.sector_pctl = {
            k: p for k, v in mine.items()
            if (p := percentile_rank(pools[(r.sector, k)], v)) is not None
        }
        s.sector_avg = {
            k: sector_avgs[(r.sector, k)]
            for k in mine if (r.sector, k) in sector_avgs
        }
        s.hist_avg = hist_averages(r)
        s.sector_peer_count = sector_counts[r.sector]
