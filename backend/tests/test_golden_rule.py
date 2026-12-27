"""Constitution §1.1 enforcement — ANY registered engine, ANY fixture, full contract.

This is the test that makes the Golden Rule structural rather than aspirational.
"""
import re

from conftest import bank_snapshot, fy, make_snapshot

from app.engines.base import MetricResult, Verdict
from app.engines.registry import ENGINES

ADVICE = re.compile(r"\b(buy|sell|avoid)\b", re.IGNORECASE)

FIXTURES = [
    make_snapshot(),
    make_snapshot(ticker="LEVCO", total_debt=1800.0),
    bank_snapshot(),
    make_snapshot(ticker="DEBTFREE", total_debt=0.0, interest_expense=0.0),
    make_snapshot(ticker="DISTRESS", equity=-100.0, pat=-40.0,
                  pat_series=fy([60, 30, 10, -5, -20, -40]),
                  ocf_series=fy([50, 30, 10, -5, -15, -25])),
    make_snapshot(ticker="RAGGED", ocf_series=fy([100, 120, 140, 165, 190, 215]),
                  capex_series=fy([50, 55, 60, 65], start=2022)),  # misaligned series
    make_snapshot(ticker="BARE", revenue_series=[], pat_series=[], ocf_series=[],
                  capex_series=[], op_margin_series=[], promoter_holding_series=[],
                  sector_pctl={}, hist_avg={}, sector_avg={}),
]


def test_every_engine_honours_the_golden_rule():
    for engine in ENGINES:
        for snap in FIXTURES:
            results = engine.analyse(snap)
            assert results, f"{engine.name} returned no results for {snap.ticker}"
            for r in results:
                assert isinstance(r, MetricResult), f"{engine.name}:{snap.ticker} emitted a non-contract object"
                assert r.interpretation.strip()
                assert r.why_it_matters.strip()
                assert r.caveats.strip()
                assert isinstance(r.verdict, Verdict)
                assert r.as_of is not None and r.source
                blob = " ".join([r.interpretation, r.why_it_matters, r.caveats])
                assert not ADVICE.search(blob)
                assert "!" not in blob
