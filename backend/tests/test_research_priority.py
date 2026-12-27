"""Research Priority — transparent aggregation, visible renormalisation, honest floors."""
from conftest import bank_snapshot, make_snapshot

from app import config
from app.engines.base import Verdict
from app.engines.business_quality import BusinessQualityEngine
from app.engines.financial import FinancialEngine
from app.engines.industry import IndustryEngine
from app.engines.research_priority import ResearchPriorityEngine
from app.engines.valuation import ValuationEngine

E = ResearchPriorityEngine()


def by_key(results, key):
    return next(r for r in results if r.key == key)


def _independent_headline(snap):
    """Recompute via the same policy constants but an independent aggregation path."""
    parts = []
    for name, weight, engine in (("financial", 25, FinancialEngine()), ("valuation", 20, ValuationEngine()),
                                  ("business_quality", 15, BusinessQualityEngine()),
                                  ("industry", 10, IndustryEngine())):
        pts = [config.RP_VERDICT_POINTS[r.verdict.value]
               for r in engine.analyse(snap) if r.verdict != Verdict.insufficient]
        if len(pts) >= config.RP_MIN_METRICS:
            parts.append((weight, sum(pts) / len(pts)))
    aw = sum(w for w, _ in parts)
    return (sum(w * s for w, s in parts) / aw, aw) if aw else (None, 0)


def test_headline_matches_independent_aggregation():
    snap = make_snapshot()
    r = by_key(E.analyse(snap), "research_priority")
    expected, aw = _independent_headline(snap)
    assert abs(r.value - round(expected, 0)) < 0.51
    assert f"{aw} active weight points" in r.interpretation
    assert "renormalis" in (r.interpretation + r.caveats)
    assert "Strongest single reading" in r.interpretation


def test_all_seven_components_present_pending_ones_honest():
    res = E.analyse(make_snapshot())
    for name, weight in config.RP_WEIGHTS.items():
        card = by_key(res, f"rp_{name}")
        if name in ("financial", "valuation", "business_quality", "industry"):
            assert card.verdict != Verdict.insufficient  # phase 10: pending -> ACTIVE
        else:  # risk, technical, governance stay honestly pending
            assert card.verdict == Verdict.insufficient
            assert f"{weight}%" in card.interpretation


def test_bare_company_headline_is_honestly_insufficient():
    bare = make_snapshot(
        pat=None, equity=None, ebit=None, revenue=None, total_debt=None,
        interest_expense=None, total_assets=None, current_liabilities=None,
        cash=None, ebitda=None, price=None, shares_outstanding=None,
        revenue_series=[], pat_series=[], ocf_series=[], capex_series=[],
        op_margin_series=[], promoter_holding_series=[],
        sector_pctl={}, hist_avg={}, sector_avg={})
    r = by_key(E.analyse(bare), "research_priority")
    assert r.verdict == Verdict.insufficient
    assert "weight points" in r.interpretation


def test_bank_gets_a_headline_from_applicable_evidence():
    r = by_key(E.analyse(bank_snapshot()), "research_priority")
    # banks lose many industrial readings but keep enough (ROE, growth, P/B...) to rank
    assert r.verdict != Verdict.insufficient
    assert 0 <= r.value <= 100


def test_no_advice_language_in_headline():
    r = by_key(E.analyse(make_snapshot()), "research_priority")
    assert "not a rating" in r.interpretation
