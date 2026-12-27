"""Phase 1 data-layer tests — fixture-driven (live sources validated on the user's
machine via scripts/validate_sources.py, per constitution §7)."""
from datetime import date

from app.data.cache import SnapshotStore
from app.data.context import enrich, hist_averages, latest_values, percentile_rank
from app.data.ingestion import get_snapshot, refresh_universe
from app.data.sources.base import AnnualRow, RawCompany, SourceAdapter, SourceError
from app.data.transform import quarters_stale, to_snapshot
from app.data.universe import UniverseMember, load_universe
from app.engines.base import Verdict
from app.engines.financial import FinancialEngine

TODAY = date(2026, 7, 12)


def make_raw(ticker="GOODCO", sector="Consumer", is_financial=False,
             roe_num=220.0, equity=1000.0, debt=400.0,
             price=200.0, shares=2.0e8) -> RawCompany:
    rows = []
    for i, fy in enumerate(range(2021, 2027)):
        g = 1.10 ** i
        rows.append(AnnualRow(
            fy=fy, revenue=1200 * g, ebit=180 * g, pat=(roe_num / 2) * g if fy < 2026 else roe_num * equity / 1000,
            ocf=100 * g, capex=40 * g, equity=equity * (1 + 0.06 * i),
            total_debt=debt, interest_expense=debt * 0.09,
            total_assets=2500 * g, current_liabilities=500 * g,
            cash=120 * g, ebitda=230 * g,
        ))
    return RawCompany(ticker=ticker, name=ticker, sector=sector, is_financial=is_financial,
                      statement_end=date(2026, 3, 31), rows=rows, source="fixture",
                      price=price, shares_outstanding=shares)


# ---------------------------------------------------------------- transform

def test_transform_builds_series_and_staleness():
    snap = to_snapshot(make_raw(), today=TODAY)
    assert len(snap.revenue_series) == 6
    assert snap.revenue_series[0].fy == 2021 and snap.revenue_series[-1].fy == 2026
    assert abs(snap.op_margin_series[-1].value - snap.ebit / snap.revenue * 100) < 1e-9
    assert snap.quarters_stale == 1  # Mar-31 statements viewed on Jul-12
    assert snap.source == "fixture" and snap.as_of == date(2026, 3, 31)


def test_staleness_unknown_vintage_is_loud():
    assert quarters_stale(None, TODAY) == 99


def test_yfinance_frame_mapping_capex_sign_and_crore_scale():
    import pandas as pd

    from app.data.sources.yfinance_source import frames_to_rows
    cols = [pd.Timestamp("2025-03-31"), pd.Timestamp("2026-03-31")]
    fin = pd.DataFrame([[2.0e12, 2.4e12], [4.0e11, 4.8e11], [3.0e11, 3.6e11], [-2.0e10, -2.2e10]],
                       index=["Total Revenue", "Operating Income", "Net Income", "Interest Expense"], columns=cols)
    bs = pd.DataFrame([[9.0e11, 1.0e12], [1.5e12, 1.6e12], [4.0e11, 4.2e11]],
                      index=["Stockholders Equity", "Total Assets", "Current Liabilities"], columns=cols)
    cf = pd.DataFrame([[3.2e11, 3.9e11], [-6.0e10, -7.0e10]],
                      index=["Operating Cash Flow", "Capital Expenditure"], columns=cols)
    rows, end = frames_to_rows(fin, bs, cf)
    assert [r.fy for r in rows] == [2025, 2026] and end == date(2026, 3, 31)
    latest = rows[-1]
    assert latest.revenue == 2.4e12 / 1e7          # ₹ Cr scaling
    assert latest.capex == 7.0e10 / 1e7            # sign flipped to positive spend
    assert latest.ebit == 4.8e11 / 1e7 and latest.total_debt is None  # missing row -> None
    assert latest.interest_expense == 2.2e10 / 1e7  # negative reported -> stored as magnitude


# ---------------------------------------------------------------- context

def test_percentile_rank_semantics():
    pool = [5.0, 10.0, 15.0, 20.0, 25.0]
    assert percentile_rank(pool, 5.0) == 0.0
    assert percentile_rank(pool, 25.0) == 100.0
    assert percentile_rank(pool, 15.0) == 50.0
    assert percentile_rank([1.0, 2.0], 1.0) is None  # too few peers -> honest omission


def test_context_enrich_across_sector():
    raws = [make_raw("A", roe_num=100), make_raw("B", roe_num=200),
            make_raw("C", roe_num=300), make_raw("D", roe_num=400),
            make_raw("BANK1", sector="Financial Services", is_financial=True),
            make_raw("OTHER", sector="Energy")]
    snaps = [to_snapshot(r, today=TODAY) for r in raws]
    enrich(raws, snaps)

    by = {s.ticker: s for s in snaps}
    assert by["D"].sector_pctl["roe"] == 100.0 and by["A"].sector_pctl["roe"] == 0.0
    assert "roe" in by["A"].sector_avg
    assert "roe" in by["A"].hist_avg and by["A"].hist_avg["roe"] > 0
    # single-member sectors get no percentile (honest omission)
    assert "roe" not in by["OTHER"].sector_pctl
    # bank ratios kept out of industrial pools & bank has no D/E hist
    assert "debt_to_equity" not in by["BANK1"].hist_avg


# ---------------------------------------------------------------- cache + pipeline

class FakeAdapter(SourceAdapter):
    name = "fake"

    def __init__(self, fail: set[str] | None = None):
        self.fail = fail or set()

    def fetch(self, ticker, *, sector, is_financial, name):
        if ticker in self.fail:
            raise SourceError(f"{ticker}: simulated outage")
        return make_raw(ticker, sector=sector, is_financial=is_financial)


def _members():
    return [UniverseMember(ticker=t, name=t, sector="Consumer", is_financial=False)
            for t in ("A", "B", "C", "D")] + [
        UniverseMember(ticker="BANK1", name="BANK1", sector="Financial Services", is_financial=True)]


def test_pipeline_end_to_end_into_engine(tmp_path):
    store = SnapshotStore(tmp_path / "eeip.db")
    report = refresh_universe(_members(), FakeAdapter(), store, today=TODAY)
    assert report == {"fetched": 5, "failed": 0, "failures": {}}

    snap = get_snapshot(store, "B")
    assert snap is not None and snap.sector_pctl  # context survived persistence

    results = FinancialEngine().analyse(snap)     # THE integration: pipeline -> engine
    roe = next(r for r in results if r.key == "roe")
    assert roe.verdict != Verdict.insufficient
    assert "sector" in roe.interpretation.lower() or "quartile" in roe.interpretation.lower()
    for r in results:
        assert r.interpretation.strip() and r.caveats.strip() and r.why_it_matters.strip()


def test_pipeline_survives_partial_source_failure(tmp_path):
    store = SnapshotStore(tmp_path / "eeip.db")
    report = refresh_universe(_members(), FakeAdapter(fail={"C"}), store, today=TODAY)
    assert report["fetched"] == 4 and report["failed"] == 1 and "C" in report["failures"]
    assert get_snapshot(store, "C") is None and get_snapshot(store, "A") is not None


def test_universe_seed_loads_with_financial_flags():
    members = load_universe()
    assert len(members) >= 15
    banks = {m.ticker for m in members if m.is_financial}
    assert {"HDFCBANK", "ICICIBANK", "SBIN", "BAJFINANCE"} <= banks
    assert "TCS" in {m.ticker for m in members if not m.is_financial}


# ---------------------------------------------------------------- recheck regressions

def test_context_provides_multiyear_pools():
    """M9/M11 must get sector percentiles in PRODUCTION, not just in fixtures."""
    raws = [make_raw(t) for t in ("A", "B", "C", "D")]
    snaps = [to_snapshot(r, today=TODAY) for r in raws]
    enrich(raws, snaps)
    assert "cash_conversion" in snaps[0].sector_pctl
    assert "margin_stability" in snaps[0].sector_pctl


def test_unknown_vintage_message_not_absurd():
    raw = make_raw()
    raw.statement_end = None
    snap = to_snapshot(raw, today=TODAY)
    r = next(x for x in FinancialEngine().analyse(snap) if x.key == "roe")
    assert "99 quarters" not in r.caveats
    assert "could not be determined" in r.caveats


def test_icr_pool_guard_against_debt_free_distortion():
    from app.data.context import _row_metrics
    row = make_raw().rows[-1]
    row.interest_expense = 0.01  # ₹1 lakh — effectively debt-free
    assert _row_metrics(row)["interest_coverage"] is None


def test_cagr_parity_engine_vs_context():
    """Drift detector: the two CAGR implementations must never diverge."""
    from app.data.context import _cagr as ctx_cagr
    from app.engines.financial import _cagr as eng_cagr
    raw = make_raw()
    snap = to_snapshot(raw, today=TODAY)
    ev, _, _ = eng_cagr(snap.revenue_series)
    cv = ctx_cagr(raw.rows, "revenue")
    assert ev is not None and cv is not None and abs(ev - cv) < 1e-9
