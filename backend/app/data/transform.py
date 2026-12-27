"""RawCompany -> CompanySnapshot (context fields filled later by context.py)."""
from __future__ import annotations

from datetime import date

from app.data.sources.base import RawCompany
from app.schemas.snapshot import CompanySnapshot, FYPoint


def _series(raw: RawCompany, field: str) -> list[FYPoint]:
    return [FYPoint(fy=r.fy, value=getattr(r, field))
            for r in raw.rows if getattr(r, field) is not None]


def _op_margin_series(raw: RawCompany) -> list[FYPoint]:
    out = []
    for r in raw.rows:
        if r.ebit is not None and r.revenue not in (None, 0):
            out.append(FYPoint(fy=r.fy, value=r.ebit / r.revenue * 100))
    return out


def quarters_stale(statement_end: date | None, today: date) -> int:
    if statement_end is None:
        return 99  # unknown vintage -> loudly stale
    return max(0, (today - statement_end).days // 91)


def to_snapshot(raw: RawCompany, today: date | None = None) -> CompanySnapshot:
    today = today or date.today()
    latest = raw.rows[-1] if raw.rows else None
    return CompanySnapshot(
        ticker=raw.ticker, name=raw.name, sector=raw.sector,
        is_financial=raw.is_financial,
        as_of=raw.statement_end or today, source=raw.source,
        quarters_stale=quarters_stale(raw.statement_end, today),
        pat=latest.pat if latest else None,
        equity=latest.equity if latest else None,
        ebit=latest.ebit if latest else None,
        revenue=latest.revenue if latest else None,
        total_assets=latest.total_assets if latest else None,
        current_liabilities=latest.current_liabilities if latest else None,
        total_debt=latest.total_debt if latest else None,
        interest_expense=latest.interest_expense if latest else None,
        cash=latest.cash if latest else None,
        ebitda=latest.ebitda if latest else None,
        price=raw.price,
        shares_outstanding=raw.shares_outstanding,
        revenue_series=_series(raw, "revenue"),
        pat_series=_series(raw, "pat"),
        ocf_series=_series(raw, "ocf"),
        capex_series=_series(raw, "capex"),
        op_margin_series=_op_margin_series(raw),
        promoter_holding_series=list(raw.promoter_holding),
        # sector_pctl / sector_avg / hist_avg filled by context.py across the universe
    )
