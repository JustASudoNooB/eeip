import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.schemas.snapshot import CompanySnapshot, FYPoint  # noqa: E402


def fy(values, start=2020):
    return [FYPoint(fy=start + i, value=v) for i, v in enumerate(values)]


def make_snapshot(**over) -> CompanySnapshot:
    """Healthy industrial baseline; override fields per test case."""
    base = dict(
        ticker="GOODCO", name="Good Industries", sector="Consumer",
        as_of=date(2026, 7, 1), source="fixture", quarters_stale=0,
        pat=220.0, equity=1000.0, ebit=300.0, revenue=2000.0,
        total_assets=2500.0, current_liabilities=500.0,
        total_debt=400.0, interest_expense=40.0,
        cash=150.0, ebitda=360.0,
        price=200.0, shares_outstanding=2.75e8,  # mcap ₹5,500 Cr -> P/E exactly 25.0
        revenue_series=fy([1200, 1350, 1500, 1650, 1820, 2000]),
        pat_series=fy([110, 128, 148, 170, 195, 220]),
        ocf_series=fy([100, 120, 140, 165, 190, 215]),
        capex_series=fy([40, 45, 50, 55, 60, 65]),
        op_margin_series=fy([13.5, 13.8, 14.2, 14.6, 14.9, 15.0]),
        promoter_holding_series=[52.0, 51.8, 51.6, 51.5, 51.4],
        sector_pctl={"roe": 80, "roce": 78, "debt_to_equity": 30, "interest_coverage": 70,
                     "op_margin": 65, "net_margin": 66, "revenue_cagr": 62, "pat_cagr": 64,
                     "cash_conversion": 60, "margin_stability": 35,
                     "pe": 55, "pb": 50, "ev_ebitda": 45, "earnings_yield": 52},
        hist_avg={"roe": 18.0, "roce": 14.0, "debt_to_equity": 0.5, "interest_coverage": 6.0,
                  "op_margin": 14.0, "net_margin": 10.0, "revenue_cagr": 9.0, "pat_cagr": 11.0,
                  "cash_conversion": 85.0, "margin_stability": 1.2},
        sector_avg={"roe": 15.0, "op_margin": 12.0, "revenue_cagr": 9.5},
        sector_peer_count=8,
    )
    base.update(over)
    return CompanySnapshot(**base)


def bank_snapshot() -> CompanySnapshot:
    return make_snapshot(
        ticker="BIGBANK", name="Big Bank", sector="Financials", is_financial=True,
        equity=50000.0, pat=9000.0, total_debt=400000.0, interest_expense=25000.0,
        cash=None, ebitda=None, price=1500.0, shares_outstanding=8.333e8,  # P/B ~= 2.5
        revenue=None, ebit=None, total_assets=None, current_liabilities=None,
        ocf_series=[], capex_series=[], op_margin_series=[],
        sector_pctl={"roe": 70}, hist_avg={"roe": 16.0}, sector_avg={"roe": 14.0}, sector_peer_count=5,
    )
