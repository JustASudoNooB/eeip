"""Data-layer orchestration: fetch -> transform -> cross-sectional context -> persist.

Engines never touch raw sources (constitution §9); they consume CompanySnapshot
loaded from the SnapshotStore. Failures are collected, never silently swallowed.
"""
from __future__ import annotations

import time
from datetime import date

from app.data.cache import SnapshotStore
from app.data.context import enrich
from app.data.sources.base import SourceAdapter, SourceError
from app.data.transform import to_snapshot
from app.data.universe import UniverseMember


def refresh_universe(
    members: list[UniverseMember],
    adapter: SourceAdapter,
    store: SnapshotStore,
    today: date | None = None,
    delay_seconds: float = 0.0,   # use >=0.5 for live yfinance runs; 500 tickers WILL throttle
) -> dict:
    """Fetch every member, compute context across successes, persist. Returns a report."""
    raws, failures = [], {}
    for m in members:
        try:
            raws.append(adapter.fetch(m.ticker, sector=m.sector,
                                      is_financial=m.is_financial, name=m.name))
        except SourceError as e:
            failures[m.ticker] = str(e)
        if delay_seconds:
            time.sleep(delay_seconds)

    snaps = [to_snapshot(r, today=today) for r in raws]
    enrich(raws, snaps)
    for raw, snap in zip(raws, snaps):
        store.upsert(raw, snap)

    return {"fetched": len(raws), "failed": len(failures), "failures": failures}


def get_snapshot(store: SnapshotStore, ticker: str):
    return store.load_snapshot(ticker)
