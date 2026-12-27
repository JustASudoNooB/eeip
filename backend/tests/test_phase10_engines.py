"""Business Quality + Industry (Tier-2) — proxies that say they are proxies."""
from conftest import bank_snapshot, fy, make_snapshot

from app.engines.base import DataTier, Verdict
from app.engines.business_quality import BusinessQualityEngine
from app.engines.industry import IndustryEngine

BQ, IND = BusinessQualityEngine(), IndustryEngine()


def by_key(results, key):
    return next(r for r in results if r.key == key)


def test_bq_all_tier2_and_consistent_compounder_scores_high():
    res = BQ.analyse(make_snapshot())
    assert all(r.data_tier == DataTier.T2 for r in res)
    ec = by_key(res, "earnings_consistency")
    assert ec.verdict == Verdict.strong_positive and ec.value == 5.0
    gs = by_key(res, "growth_stability")
    assert gs.verdict != Verdict.insufficient and gs.value < 1.0  # fixture grows a steady 10%


def test_bq_patchy_profits_flagged():
    snap = make_snapshot(pat_series=fy([110, -20, 148, -5, 195, 220]))
    ec = by_key(BQ.analyse(snap), "earnings_consistency")
    assert ec.verdict in (Verdict.caution, Verdict.negative)
    assert "patchy" in ec.interpretation


def test_bq_bank_keeps_profit_record_loses_capital_proxies():
    res = BQ.analyse(bank_snapshot())
    assert by_key(res, "earnings_consistency").verdict != Verdict.insufficient
    assert by_key(res, "roce_persistence").verdict == Verdict.insufficient
    assert by_key(res, "accruals_quality").verdict == Verdict.insufficient


def test_industry_reads_climate_and_standing_with_scope_caveat():
    res = IND.analyse(make_snapshot())
    climate = by_key(res, "sector_profit_climate")
    assert climate.verdict == Verdict.positive and climate.value == 15.0
    assert "loaded universe" in climate.caveats
    standing = by_key(res, "sector_standing")
    assert standing.verdict in (Verdict.strong_positive, Verdict.positive)
    assert "above the sector median" in standing.interpretation
    breadth = by_key(res, "sector_breadth")
    assert breadth.value == 8.0 and "indicative" in breadth.interpretation


def test_industry_honest_when_sector_too_small():
    snap = make_snapshot(sector_avg={}, sector_pctl={}, sector_peer_count=2)
    res = IND.analyse(snap)
    assert by_key(res, "sector_profit_climate").verdict == Verdict.insufficient
    assert by_key(res, "sector_standing").verdict == Verdict.insufficient


def test_rp_active_weight_now_70():
    from app.engines.research_priority import ResearchPriorityEngine
    r = by_key(ResearchPriorityEngine().analyse(make_snapshot()), "research_priority")
    assert "70 active weight points" in r.interpretation
