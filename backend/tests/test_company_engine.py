"""Company Intelligence engine — Phase 2."""
from conftest import bank_snapshot, make_snapshot

from app.engines.base import Verdict
from app.engines.company import CompanyEngine

E = CompanyEngine()


def by_key(results, key):
    return next(r for r in results if r.key == key)


def test_scale_and_profitability_descriptive():
    res = E.analyse(make_snapshot())
    scale = by_key(res, "revenue_scale")
    assert scale.verdict == Verdict.neutral and "small-cap-scale" in scale.interpretation
    prof = by_key(res, "profitability_status")
    assert prof.verdict == Verdict.positive and "net margin of 11.0%" in prof.interpretation


def test_loss_maker_flagged_with_caution():
    r = by_key(E.analyse(make_snapshot(pat=-50.0)), "profitability_status")
    assert r.verdict == Verdict.caution and "loss-making" in r.interpretation


def test_sector_position_honest_without_pool():
    # conftest fixtures have no 'revenue' percentile -> honest insufficient
    r = by_key(E.analyse(make_snapshot()), "sector_position")
    assert r.verdict == Verdict.insufficient and "universe" in r.interpretation
    # with a pool present, it positions
    snap = make_snapshot()
    snap.sector_pctl["revenue"] = 88.0
    r = by_key(E.analyse(snap), "sector_position")
    assert r.verdict == Verdict.neutral and "88%" in r.interpretation


def test_data_coverage_meta_metric():
    full = by_key(E.analyse(make_snapshot()), "data_coverage")
    assert full.verdict == Verdict.positive and full.value == 100.0
    bare = by_key(E.analyse(make_snapshot(
        ebit=None, total_assets=None, current_liabilities=None, interest_expense=None,
        ocf_series=[], capex_series=[])), "data_coverage")
    assert bare.verdict == Verdict.caution and "insufficient data" in bare.interpretation


def test_bank_gets_financial_note():
    r = by_key(E.analyse(bank_snapshot()), "revenue_scale")
    # bank fixture has no revenue -> insufficient, honestly
    assert r.verdict == Verdict.insufficient
