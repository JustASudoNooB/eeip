"""Valuation engine — multiples honesty + the transparent DCF, hand-verified."""
from conftest import bank_snapshot, fy, make_snapshot

from app import config
from app.engines.base import Verdict
from app.engines.valuation import ValuationEngine

E = ValuationEngine()


def by_key(results, key):
    return next(r for r in results if r.key == key)


def test_pe_exact_and_two_axis():
    r = by_key(E.analyse(make_snapshot()), "pe")
    assert r.value == 25.0                      # 5,500 Cr mcap / 220 Cr PAT
    assert r.verdict == Verdict.neutral         # adequate band x inline percentile


def test_loss_maker_gets_no_pe():
    r = by_key(E.analyse(make_snapshot(pat=-40.0)), "pe")
    assert r.verdict == Verdict.insufficient and "loss-making" in r.interpretation


def test_bank_keeps_pb_loses_ev_and_dcf():
    res = E.analyse(bank_snapshot())
    pb = by_key(res, "pb")
    assert pb.verdict != Verdict.insufficient
    assert abs(pb.value - 2.5) < 0.01 and "primary valuation lens" in pb.caveats
    assert by_key(res, "ev_ebitda").verdict == Verdict.insufficient
    assert by_key(res, "dcf").verdict == Verdict.insufficient


def test_missing_price_disables_engine_loudly():
    res = E.analyse(make_snapshot(price=None))
    for key in ("pe", "pb", "ev_ebitda", "ey_spread", "dcf"):
        r = by_key(res, key)
        assert r.verdict == Verdict.insufficient
        assert "price" in r.interpretation.lower()


def test_ey_spread_states_configured_rate():
    r = by_key(E.analyse(make_snapshot()), "ey_spread")
    ey = 220 / 5500 * 100                        # 4.0%
    assert abs(r.value - (ey - config.INDIA_10Y_GSEC)) < 0.01
    assert "configured" in (r.interpretation + r.caveats).lower()


def test_dcf_matches_independent_math_and_prints_assumptions():
    # clean numbers: FCF = 100 flat for 3y; revenue grows exactly 10%/yr
    snap = make_snapshot(
        ocf_series=fy([150, 160, 170], start=2024),
        capex_series=fy([50, 60, 70], start=2024),
        revenue_series=fy([1000, 1100, 1210, 1331, 1464.1, 1610.51]),
        total_debt=400.0, cash=100.0, shares_outstanding=1e8, price=100.0,
    )
    r = by_key(E.analyse(snap), "dcf")

    # independent re-computation (different code path from the engine)
    base, g, w, tg, n = 100.0, 0.10, config.DCF_WACC, config.DCF_TERMINAL_G, config.DCF_YEARS
    pv, f = 0.0, base
    for t in range(1, n + 1):
        f *= 1 + g
        pv += f / (1 + w) ** t
    pv += f * (1 + tg) / (w - tg) / (1 + w) ** n
    expected_ps = (pv - 400 + 100) * 1e7 / 1e8
    expected_upside = (expected_ps - 100) / 100 * 100

    assert abs(r.value - expected_upside) < 0.5
    assert r.verdict == Verdict.strong_positive          # ~+36% upside
    for word in ("WACC", "terminal", "base FCF", "Assumptions"):
        assert word in r.interpretation


def test_dcf_sentence_measures_the_gap_from_the_price():
    # The percentage is (estimate - price) / price, so the sentence must place the estimate against the price.
    # A dear share: the estimate is a small fraction of the price, never "99% above the estimate".
    dear = by_key(E.analyse(make_snapshot(price=2000.0)), "dcf")
    assert dear.value < 0 and f"the estimate sits roughly {abs(dear.value):.0f}% below the price" in dear.interpretation
    cheap = by_key(E.analyse(make_snapshot(price=1.0)), "dcf")
    assert cheap.value > 0 and f"the estimate sits roughly {cheap.value:.0f}% above the price" in cheap.interpretation


def test_dcf_refuses_without_positive_fcf_history():
    snap = make_snapshot(ocf_series=fy([10, 12], start=2025), capex_series=fy([50, 60], start=2025))
    r = by_key(E.analyse(snap), "dcf")
    assert r.verdict == Verdict.insufficient and "stays silent" in r.interpretation


def test_stale_statements_warn_about_live_price_mismatch():
    res = E.analyse(make_snapshot(quarters_stale=4))
    for key in ("pe", "pb", "ev_ebitda", "ey_spread", "dcf"):
        assert "4 quarters old" in by_key(res, key).caveats
