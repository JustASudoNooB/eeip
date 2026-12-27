"""/companies and /company/{ticker} — every number crosses this boundary as a
full MetricResult (the Golden Rule survives serialization by construction)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_store
from app.data.cache import SnapshotStore
from app.engines.base import MetricResult
from app.engines.registry import ENGINES

router = APIRouter()


class CompanyListItem(BaseModel):
    ticker: str
    name: str
    sector: str
    is_financial: bool


class EngineBlock(BaseModel):
    engine: str
    results: list[MetricResult]


class CompanyResponse(BaseModel):
    ticker: str
    name: str
    sector: str
    is_financial: bool
    as_of: str
    source: str
    quarters_stale: int
    engines: list[EngineBlock]


@router.get("/companies", response_model=list[CompanyListItem])
def list_companies(store: SnapshotStore = Depends(get_store)):
    return [CompanyListItem(**m) for m in store.list_members()]


def _run_engines(snap) -> list[EngineBlock]:
    """Each engine computed exactly once; aggregators consume shared results."""
    base = {e.name: e.analyse(snap) for e in ENGINES
            if e.name in ("company", "financial", "valuation", "business_quality", "industry")}
    blocks = []
    for e in ENGINES:
        results = base.get(e.name) or e.analyse(snap, precomputed=base)
        blocks.append(EngineBlock(engine=e.name, results=results))
    return blocks


@router.get("/company/{ticker}", response_model=CompanyResponse)
def company_detail(ticker: str, store: SnapshotStore = Depends(get_store)):
    snap = store.load_snapshot(ticker.upper())
    if snap is None:
        raise HTTPException(status_code=404, detail=f"{ticker} not in the loaded universe")
    return CompanyResponse(
        ticker=snap.ticker, name=snap.name or snap.ticker, sector=snap.sector,
        is_financial=snap.is_financial, as_of=snap.as_of.isoformat(),
        source=snap.source, quarters_stale=snap.quarters_stale,
        engines=_run_engines(snap),
    )
