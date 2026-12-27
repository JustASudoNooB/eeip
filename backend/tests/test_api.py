"""API layer — the contract must survive the HTTP boundary intact."""
from datetime import date

from fastapi.testclient import TestClient
from test_data_layer import FakeAdapter, _members

from app.api.deps import get_store
from app.data.cache import SnapshotStore
from app.data.ingestion import refresh_universe
from app.main import app


def make_client(tmp_path) -> TestClient:
    store = SnapshotStore(tmp_path / "api.db")
    refresh_universe(_members(), FakeAdapter(), store, today=date(2026, 7, 12))
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app)


def test_companies_list(tmp_path):
    c = make_client(tmp_path)
    body = c.get("/companies").json()
    assert {x["ticker"] for x in body} == {"A", "B", "C", "D", "BANK1"}
    assert next(x for x in body if x["ticker"] == "BANK1")["is_financial"] is True


def test_company_detail_contract_survives_http(tmp_path):
    c = make_client(tmp_path)
    body = c.get("/company/b").json()  # case-insensitive
    assert body["ticker"] == "B" and body["quarters_stale"] == 1
    engines = {e["engine"] for e in body["engines"]}
    assert {"research_priority", "thesis", "company", "financial", "valuation"} <= engines
    for block in body["engines"]:
        for r in block["results"]:
            assert r["interpretation"].strip() and r["caveats"].strip() and r["why_it_matters"].strip()
            assert r["verdict"] and r["source"]


def test_unknown_ticker_404(tmp_path):
    c = make_client(tmp_path)
    assert c.get("/company/NOPE").status_code == 404
