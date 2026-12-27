"""Spec v1.0 §5 — the ten test cases, verbatim intent."""
import re

from conftest import bank_snapshot, fy, make_snapshot

from app.engines.base import Verdict
from app.engines.financial import FinancialEngine

E = FinancialEngine()


def by_key(results, key):
    return next(r for r in results if r.key == key)


# 1 — Happy path
def test_happy_path_roe():
    r = by_key(E.analyse(make_snapshot()), "roe")
    assert r.verdict == Verdict.strong_positive
    assert "top quartile" in r.interpretation
    assert "5-year average" in r.interpretation
    assert "partly a product of leverage" not in r.caveats  # C1 must NOT fire at D/E 0.4


# 2 — Leverage caveat C1
def test_leverage_caveat_fires():
    snap = make_snapshot(total_debt=1800.0)  # D/E 1.8
    r = by_key(E.analyse(snap), "roe")
    assert "partly a product of leverage" in r.caveats
    assert "1.8x" in r.caveats and "ROCE" in r.caveats


# 3 — Bank exclusion
def test_bank_exclusions_but_roe_computes():
    res = E.analyse(bank_snapshot())
    assert by_key(res, "debt_to_equity").verdict == Verdict.insufficient
    assert "lenders" in by_key(res, "debt_to_equity").interpretation
    assert by_key(res, "roe").verdict != Verdict.insufficient


# 4 — Debt-free special
def test_debt_free_interest_coverage():
    snap = make_snapshot(total_debt=0.0, interest_expense=0.0)
    r = by_key(E.analyse(snap), "interest_coverage")
    assert r.verdict == Verdict.strong_positive
    assert "debt-free" in r.interpretation


# 5 — Zero-crossing PAT CAGR
def test_pat_cagr_zero_crossing():
    snap = make_snapshot(pat_series=fy([-50, -10, 40, 90, 150, 200]))
    r = by_key(E.analyse(snap), "pat_cagr")
    assert r.verdict == Verdict.insufficient
    assert "crossed zero" in r.interpretation


# 6 — Negative equity
def test_negative_equity():
    snap = make_snapshot(equity=-100.0)
    res = E.analyse(snap)
    assert by_key(res, "roe").verdict == Verdict.insufficient
    assert by_key(res, "debt_to_equity").verdict == Verdict.insufficient
    assert "negative" in by_key(res, "roe").interpretation


# 7 — Depressed-base caveat
def test_base_effect_caveat():
    snap = make_snapshot(revenue_series=fy([600, 1000, 1200, 1450, 1700, 2000]))
    r = by_key(E.analyse(snap), "revenue_cagr")
    assert "depressed base" in r.caveats


# 8 — Partial context degrades gracefully
def test_partial_context():
    snap = make_snapshot()
    snap.sector_pctl.pop("roe")
    r = by_key(E.analyse(snap), "roe")
    assert r.verdict != Verdict.insufficient
    assert "Sector comparison unavailable" in r.caveats


# 9 — Golden Rule sweep across all fixtures (constitution test applied to this engine)
def _fixture_universe():
    return [
        make_snapshot(),
        make_snapshot(ticker="LEVCO", total_debt=1800.0),
        bank_snapshot(),
        make_snapshot(ticker="DEBTFREE", total_debt=0.0, interest_expense=0.0),
        make_snapshot(ticker="DISTRESS", equity=-100.0, pat=-40.0,
                      pat_series=fy([60, 30, 10, -5, -20, -40]),
                      ocf_series=fy([50, 30, 10, -5, -15, -25])),
        make_snapshot(ticker="STALE", quarters_stale=4),
    ]


def test_golden_rule_sweep():
    for snap in _fixture_universe():
        for r in E.analyse(snap):
            assert r.interpretation.strip(), f"{snap.ticker}:{r.key} empty interpretation"
            assert r.why_it_matters.strip(), f"{snap.ticker}:{r.key} empty why_it_matters"
            assert r.caveats.strip(), f"{snap.ticker}:{r.key} empty caveats"
            assert isinstance(r.verdict, Verdict)
            assert r.as_of is not None and r.source


# 10 — No advice verbs, no exclamation marks (regulatory posture, enforced mechanically)
ADVICE = re.compile(r"\b(buy|sell|avoid)\b", re.IGNORECASE)


def test_no_advice_verbs_anywhere():
    for snap in _fixture_universe():
        for r in E.analyse(snap):
            blob = " ".join([r.interpretation, r.why_it_matters, r.caveats])
            assert not ADVICE.search(blob), f"{snap.ticker}:{r.key} contains advice verb"
            assert "!" not in blob, f"{snap.ticker}:{r.key} contains exclamation"


# Bonus: staleness caveat C6
def test_staleness_caveat():
    snap = make_snapshot(quarters_stale=4)
    r = by_key(E.analyse(snap), "roe")
    assert "4 quarters old" in r.caveats
