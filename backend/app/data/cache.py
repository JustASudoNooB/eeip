"""Snapshot store (SQLite via SQLAlchemy; single env-var swap to Postgres later —
same pattern as GRID11/MFRIP). Stores BOTH raw and final snapshot JSON so
cross-sectional context can be recomputed without hitting sources again.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, String, Text, create_engine, select
from sqlalchemy.orm import declarative_base, sessionmaker

from app.data.sources.base import RawCompany
from app.schemas.snapshot import CompanySnapshot

Base = declarative_base()


class CompanyRecord(Base):
    __tablename__ = "companies"
    ticker = Column(String, primary_key=True)
    name = Column(String, nullable=False, default="")
    sector = Column(String, nullable=False, default="Unknown")
    is_financial = Column(Boolean, nullable=False, default=False)
    fetched_at = Column(DateTime, nullable=False)
    raw_json = Column(Text, nullable=False)
    snapshot_json = Column(Text, nullable=False)


class SnapshotStore:
    def __init__(self, db_path: str | Path):
        self.engine = create_engine(f"sqlite:///{db_path}", future=True)
        Base.metadata.create_all(self.engine)
        self._session = sessionmaker(bind=self.engine, future=True)

    def upsert(self, raw: RawCompany, snap: CompanySnapshot) -> None:
        with self._session() as s:
            s.merge(CompanyRecord(
                ticker=snap.ticker,
                name=snap.name or snap.ticker,
                sector=snap.sector,
                is_financial=snap.is_financial,
                fetched_at=datetime.now(timezone.utc),
                raw_json=raw.model_dump_json(),
                snapshot_json=snap.model_dump_json(),
            ))
            s.commit()

    def load_snapshot(self, ticker: str) -> CompanySnapshot | None:
        with self._session() as s:
            rec = s.get(CompanyRecord, ticker)
            return CompanySnapshot(**json.loads(rec.snapshot_json)) if rec else None

    def load_raw(self, ticker: str) -> RawCompany | None:
        with self._session() as s:
            rec = s.get(CompanyRecord, ticker)
            return RawCompany(**json.loads(rec.raw_json)) if rec else None

    def all_tickers(self) -> list[str]:
        with self._session() as s:
            return list(s.execute(select(CompanyRecord.ticker)).scalars())

    def list_members(self) -> list[dict]:
        """Lightweight listing — no snapshot JSON deserialization (500-company scale)."""
        with self._session() as s:
            rows = s.execute(
                select(CompanyRecord.ticker, CompanyRecord.name,
                       CompanyRecord.sector, CompanyRecord.is_financial)
                .order_by(CompanyRecord.ticker)
            ).all()
            return [dict(ticker=t, name=n, sector=sec, is_financial=f)
                    for t, n, sec, f in rows]
