"""Industry Intelligence Engine (constitution engine #2 / phase 10, Tier-2).

A company rarely outruns a weak industry for long. This engine reads the sector
through the cross-sectional context the data layer already computes — sector
averages and percentiles across the LOADED UNIVERSE. That scope is stated on
every card: with a 15-company seed universe these readings are indicative;
with the full NIFTY 500 they become meaningful. Nothing here pretends to be
market-wide data it is not.
"""
from __future__ import annotations

from app.engines.base import BaseEngine, DataTier, MetricContext, MetricResult, Verdict
from app.explain.interpret import MetricRule, absolute_grade, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot

_BESPOKE = [(None, "adequate")]

# a good sector climate is context, not company merit -> capped at positive
_CLIMATE_VERDICT = {"excellent": Verdict.positive, "good": Verdict.positive,
                    "adequate": Verdict.neutral, "weak": Verdict.caution,
                    "poor": Verdict.caution}

_STANDING_KEYS = ["roe", "roce", "op_margin", "net_margin", "revenue_cagr", "pat_cagr"]


def _scope_caveat(snap: CompanySnapshot) -> list[str]:
    n = snap.sector_peer_count
    if n is None:
        return ["Sector scope unknown for the loaded universe."]
    return [f"Computed within the loaded universe only ({n} {snap.sector} companies loaded); "
            "with the full NIFTY 500 this reading becomes materially more meaningful."]


class IndustryEngine(BaseEngine):
    name = "industry"

    R = {
        "sector_profit_climate": MetricRule(
            "sector_profit_climate", "Sector Profitability Climate", "%", True,
            "The average return on equity across the sector is the tide every company in it swims in.",
            "Tier-2, universe-scoped: a sector average within the loaded universe, not the whole market; sector composition drives it.",
            data_tier=DataTier.T2, bands=_BESPOKE),
        "sector_growth_climate": MetricRule(
            "sector_growth_climate", "Sector Growth Climate", "%", True,
            "Structural sector growth is the tailwind (or headwind) behind every company-level growth number.",
            "Tier-2, universe-scoped: average of constituent growth rates in the loaded universe; cyclicality is not separated from trend.",
            data_tier=DataTier.T2, bands=_BESPOKE),
        "sector_standing": MetricRule(
            "sector_standing", "Standing Within Sector", "%", True,
            "Whether the company ranks above or below its peers on the measurable basics is the cleanest one-line competitive read available from statements.",
            "Tier-2, universe-scoped: a count of above-median rankings, equal-weighted; it cannot see brand, distribution or strategy.",
            data_tier=DataTier.T2, bands=_BESPOKE),
        "sector_breadth": MetricRule(
            "sector_breadth", "Comparison Base", "peers", True,
            "Every sector-relative claim on this page is only as strong as the number of peers behind it; this card states that number.",
            "Meta-reading about evidence, not about the company; grows automatically as the universe grows.",
            data_tier=DataTier.T2, bands=_BESPOKE),
    }

    def analyse(self, snap: CompanySnapshot) -> list[MetricResult]:
        out: list[MetricResult] = []
        as_of, src = snap.as_of, snap.source
        scope = _scope_caveat(snap)
        few_peers = (f"Fewer than three {snap.sector} peers in the loaded universe — "
                     "sector context is honestly unavailable until the universe grows.")

        # ---- profitability climate ----
        r = self.R["sector_profit_climate"]
        sa = snap.sector_avg.get("roe")
        if sa is None:
            out.append(insufficient(r, MetricContext(), as_of, src, few_peers, scope))
        else:
            grade = absolute_grade(MetricRule("roe", "", "%", True, "", ""), sa)
            out.append(build_result(
                r, round(sa, 1), MetricContext(sector_avg=sa), as_of, src, scope,
                verdict_override=_CLIMATE_VERDICT[grade],
                interpretation_override=(
                    f"The average return on equity across loaded {snap.sector} companies is {sa:.1f}% — "
                    + ("a sector where capital generally earns its keep." if grade in ("excellent", "good")
                       else "a middling profitability climate." if grade == "adequate"
                       else "a sector where returns on capital run structurally thin.")
                )))

        # ---- growth climate ----
        r = self.R["sector_growth_climate"]
        sg = snap.sector_avg.get("revenue_cagr")
        if sg is None:
            out.append(insufficient(r, MetricContext(), as_of, src, few_peers, scope))
        else:
            grade = absolute_grade(MetricRule("revenue_cagr", "", "%", True, "", ""), sg)
            out.append(build_result(
                r, round(sg, 1), MetricContext(sector_avg=sg), as_of, src, scope,
                verdict_override=_CLIMATE_VERDICT[grade],
                interpretation_override=(
                    f"Loaded {snap.sector} companies have compounded revenue at {sg:.1f}% on average — "
                    + ("a genuine sector tailwind." if grade in ("excellent", "good")
                       else "modest sector momentum." if grade == "adequate"
                       else "a sector-level headwind the company must outrun.")
                )))

        # ---- standing within sector ----
        r = self.R["sector_standing"]
        pctls = [(k, snap.sector_pctl[k]) for k in _STANDING_KEYS if k in snap.sector_pctl]
        if len(pctls) < 3:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "Fewer than three sector-comparable readings for this company — standing cannot be judged.", scope))
        else:
            above = sum(1 for _, p in pctls if p > 50)
            n = len(pctls)
            ratio = above / n
            if ratio >= 0.8 and n >= 4:
                v = Verdict.strong_positive
            elif ratio >= 0.6:
                v = Verdict.positive
            elif ratio >= 0.4:
                v = Verdict.neutral
            elif ratio >= 0.2:
                v = Verdict.caution
            else:
                v = Verdict.negative
            out.append(build_result(
                r, round(ratio * 100, 0), MetricContext(), as_of, src, scope,
                verdict_override=v,
                interpretation_override=(
                    f"Ranks above the sector median on {above} of {n} comparable readings "
                    f"({', '.join(k.replace('_', ' ') for k, _ in pctls)}) — "
                    + ("a broad-based leader among loaded peers." if v == Verdict.strong_positive
                       else "ahead of peers on most basics." if v == Verdict.positive
                       else "a mixed competitive picture." if v == Verdict.neutral
                       else "behind peers on most measurable basics.")
                )))

        # ---- breadth (the honesty meta-card) ----
        r = self.R["sector_breadth"]
        n = snap.sector_peer_count
        if n is None:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "The loaded universe did not record a peer count for this sector."))
        else:
            out.append(build_result(
                r, float(n), MetricContext(), as_of, src,
                verdict_override=Verdict.neutral,
                interpretation_override=(
                    f"Every sector-relative reading on this page compares against {n} loaded {snap.sector} "
                    + ("companies — a reasonable base." if n >= 10
                       else "companies — treat sector claims as indicative until the full universe is loaded.")
                )))

        return out
