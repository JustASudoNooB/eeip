"""Investment Thesis — cited, deterministic, honest when evidence is thin."""
from conftest import bank_snapshot, make_snapshot

from app.engines.base import Verdict
from app.engines.company import CompanyEngine
from app.engines.financial import FinancialEngine
from app.engines.thesis import InvestmentThesisEngine
from app.engines.valuation import ValuationEngine

E = InvestmentThesisEngine()


def by_key(results, key):
    return next(r for r in results if r.key == key)


def test_bull_and_bear_both_assemble_and_cite():
    res = E.analyse(make_snapshot())
    bull, bear = by_key(res, "thesis_bull"), by_key(res, "thesis_bear")
    assert bull.verdict == Verdict.positive and bull.value >= 2
    assert "Return on Equity" in bull.interpretation      # citation present
    assert bear.verdict == Verdict.caution
    assert "cash-flow estimate" in bear.interpretation    # fixture's DCF drag cited
    # valuation multiples deduped to at most one line per side
    assert bear.interpretation.count("demanding multiple") <= 1


def test_cited_values_keep_a_space_before_worded_units():
    bull = by_key(E.analyse(make_snapshot()), "thesis_bull").interpretation
    assert "of 5 yrs" not in bull or " of 5 yrs" in bull


def test_rupee_sign_comes_before_the_amount():
    for r in E.analyse(make_snapshot()):
        assert not any(a.isdigit() and b == "₹" for a, b in zip(r.interpretation, r.interpretation[1:]))


def test_monitor_derives_from_engine_caveats():
    res = E.analyse(make_snapshot(total_debt=1800.0))     # triggers C1
    mon = by_key(res, "thesis_monitor")
    assert "ROE-versus-ROCE" in mon.interpretation


def test_invalidators_reference_top_drivers():
    inv = by_key(E.analyse(make_snapshot()), "thesis_invalidators")
    assert "Sustained deterioration" in inv.interpretation
    assert "would soften the bear case" in inv.interpretation


def test_bare_company_gets_honest_absence_everywhere():
    bare = make_snapshot(
        pat=None, equity=None, ebit=None, revenue=None, total_debt=None,
        interest_expense=None, total_assets=None, current_liabilities=None,
        cash=None, ebitda=None, price=None, shares_outstanding=None,
        revenue_series=[], pat_series=[], ocf_series=[], capex_series=[],
        op_margin_series=[], promoter_holding_series=[],
        sector_pctl={}, hist_avg={}, sector_avg={})
    res = E.analyse(bare)
    for key in ("thesis_bull", "thesis_bear", "thesis_monitor", "thesis_invalidators"):
        assert by_key(res, key).verdict == Verdict.insufficient


def test_bank_thesis_uses_applicable_readings_only():
    res = E.analyse(bank_snapshot())
    bull = by_key(res, "thesis_bull")
    assert bull.verdict != Verdict.insufficient
    assert "leverage" not in bull.interpretation.lower()  # excluded industrial ratios stay out


def test_precomputed_results_produce_identical_thesis():
    snap = make_snapshot()
    pre = {"company": CompanyEngine().analyse(snap),
           "financial": FinancialEngine().analyse(snap),
           "valuation": ValuationEngine().analyse(snap)}
    a = E.analyse(snap)
    b = E.analyse(snap, precomputed=pre)
    assert [r.interpretation for r in a] == [r.interpretation for r in b]
