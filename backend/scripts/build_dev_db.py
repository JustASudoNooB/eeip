#!/usr/bin/env python3
"""Build a DEV database from synthetic fixtures so the frontend renders before live
ingestion. Every record carries source="fixture" and the UI displays it — honest by
construction (constitution §2). Replace with real data by running live ingestion:
    python scripts/run_ingestion.py   (after validate_sources.py passes)
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))

from test_data_layer import FakeAdapter, make_raw  # reuse tested fixtures
from app.data.cache import SnapshotStore
from app.data.ingestion import refresh_universe
from app.data.universe import UniverseMember

OUT = Path(__file__).resolve().parents[2] / "data" / "eeip.db"

MEMBERS = [
    UniverseMember(ticker="STEADYMFG", name="Steady Manufacturing (fixture)", sector="Industrials", is_financial=False),
    UniverseMember(ticker="FASTGROW", name="Fastgrow Consumer (fixture)", sector="Consumer", is_financial=False),
    UniverseMember(ticker="LEVERCO", name="Leverco Infra (fixture)", sector="Industrials", is_financial=False),
    UniverseMember(ticker="QUIETFMCG", name="Quiet FMCG (fixture)", sector="Consumer", is_financial=False),
    UniverseMember(ticker="DEMOBANK", name="Demo Bank (fixture)", sector="Financial Services", is_financial=True),
    UniverseMember(ticker="MIDCONS", name="Midline Consumer (fixture)", sector="Consumer", is_financial=False),
    UniverseMember(ticker="HEAVYIND", name="Heavy Industries (fixture)", sector="Industrials", is_financial=False),
]


class VariedAdapter(FakeAdapter):
    PROFILES = {
        "STEADYMFG": dict(roe_num=180, debt=300),
        "FASTGROW": dict(roe_num=320, debt=200),
        "LEVERCO": dict(roe_num=260, debt=1900),
        "QUIETFMCG": dict(roe_num=140, debt=100),
        "DEMOBANK": dict(),
        "MIDCONS": dict(roe_num=200, debt=350, price=150.0),
        "HEAVYIND": dict(roe_num=160, debt=900, price=90.0),
    }

    def fetch(self, ticker, *, sector, is_financial, name):
        raw = make_raw(ticker, sector=sector, is_financial=is_financial,
                       **self.PROFILES.get(ticker, {}))
        raw.name = name
        return raw


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    report = refresh_universe(MEMBERS, VariedAdapter(), SnapshotStore(OUT), today=date.today())
    print(f"Dev DB written -> {OUT}  |  {report}")
