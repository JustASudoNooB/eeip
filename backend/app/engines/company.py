"""Company Intelligence Engine (constitution engine #1).

Descriptive, orientation-level intelligence: who is this company, how big, is it
profitable, where does it sit in its sector, and — distinctively EEIP — how much
of the analysis can free data actually support (the data-coverage meta-metric:
transparency about the evidence base is itself intelligence).

Size and position are facts, not virtues -> verdicts are mostly neutral; the
value lives in the interpretation. Golden Rule applies in full.
"""
from __future__ import annotations

from app.engines.base import BaseEngine, MetricContext, MetricResult, Verdict
from app.explain.interpret import MetricRule, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot

_BESPOKE = [(None, "adequate")]  # bands unused; these metrics use verdict_override paths

SIZE_CLASSES = [  # revenue ₹ Cr thresholds, descriptive only
    (50000, "a very large enterprise by revenue"),
    (20000, "a large enterprise by revenue"),
    (5000, "a mid-sized company by revenue"),
    (1000, "a small-cap-scale business by revenue"),
    (None, "a micro-scale business by revenue"),
]

# statement fields + series that the Financial engine's 12 metrics depend on
_COVERAGE_FIELDS = ["pat", "equity", "ebit", "revenue", "total_debt",
                    "interest_expense", "total_assets", "current_liabilities"]
_COVERAGE_SERIES = ["revenue_series", "pat_series", "ocf_series", "capex_series"]


class CompanyEngine(BaseEngine):
    name = "company"

    R = {
        "revenue_scale": MetricRule(
            "revenue_scale", "Revenue Scale", "₹ Cr", True,
            "Company size shapes everything downstream: liquidity, analyst coverage, volatility, and how much growth is realistically left.",
            "Scale is a fact, not a merit; large is not automatically safe and small is not automatically an opportunity.",
            bands=_BESPOKE,
        ),
        "profitability_status": MetricRule(
            "profitability_status", "Profitability Status", "₹ Cr", True,
            "Whether the business makes money at all is the first fork in any research process; everything else is read differently for loss-makers.",
            "A single year's profit or loss can be distorted by one-offs; the Financial engine's multi-year metrics carry the trend.",
            bands=_BESPOKE,
        ),
        "sector_position": MetricRule(
            "sector_position", "Sector Size Position", "pctl", True,
            "Where a company sits in its sector's size order signals competitive standing, bargaining power, and how peers should be chosen for comparison.",
            "Position is measured within the loaded universe only, by revenue; it says nothing about quality or valuation.",
            bands=_BESPOKE,
        ),
        "data_coverage": MetricRule(
            "data_coverage", "Free-Data Coverage", "%", True,
            "This platform only claims what its evidence supports; coverage tells you how complete that evidence base is for this company before you read any score.",
            "Coverage measures availability, not accuracy; a fully covered company can still have low-quality reported numbers.",
            bands=_BESPOKE,
        ),
    }

    def analyse(self, snap: CompanySnapshot) -> list[MetricResult]:
        out: list[MetricResult] = []
        as_of, src = snap.as_of, snap.source

        # ---- revenue scale (descriptive; neutral verdict) ----
        r = self.R["revenue_scale"]
        if snap.revenue is None:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "Revenue is unavailable from free sources for this company."))
        else:
            label = next(d for t, d in SIZE_CLASSES if t is None or snap.revenue >= t)
            fin_note = " As a financial-sector company, several standard industrial ratios are not applied here." if snap.is_financial else ""
            out.append(build_result(
                r, round(snap.revenue, 0), MetricContext(), as_of, src,
                verdict_override=Verdict.neutral,
                interpretation_override=(
                    f"{snap.name or snap.ticker} generated revenue of ₹{snap.revenue:,.0f} Cr in its latest "
                    f"reported year — {label}, operating in the {snap.sector} sector.{fin_note}"
                ),
            ))

        # ---- profitability status ----
        r = self.R["profitability_status"]
        if snap.pat is None:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "Reported profit is unavailable from free sources for this company."))
        else:
            margin_bit = ""
            if snap.revenue not in (None, 0):
                margin_bit = f", a net margin of {snap.pat / snap.revenue * 100:.1f}%"
            if snap.pat > 0:
                v, text = Verdict.positive, (
                    f"The company is profitable, with a reported profit of ₹{snap.pat:,.0f} Cr{margin_bit} in its latest year."
                )
            else:
                v, text = Verdict.caution, (
                    f"The company is currently loss-making, with a reported loss of ₹{abs(snap.pat):,.0f} Cr in its latest year — "
                    "research for loss-makers centres on the path to profitability and the cash runway."
                )
            out.append(build_result(r, round(snap.pat, 0), MetricContext(), as_of, src,
                                    verdict_override=v, interpretation_override=text))

        # ---- sector size position (needs the cross-sectional revenue pool) ----
        r = self.R["sector_position"]
        pctl = snap.sector_pctl.get("revenue")
        if pctl is None:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "Not enough sector peers in the currently loaded universe to position this company by size; the full NIFTY 500 universe enables this."))
        else:
            if pctl >= 75:
                desc = "among the largest companies in its sector here"
            elif pctl >= 40:
                desc = "a mid-pack company in its sector by size"
            else:
                desc = "among the smaller companies in its sector here"
            out.append(build_result(
                r, round(pctl, 0), MetricContext(percentile=pctl), as_of, src,
                verdict_override=Verdict.neutral,
                interpretation_override=(
                    f"By revenue, the company is larger than roughly {pctl:.0f}% of its {snap.sector} peers in the loaded universe — {desc}."
                ),
            ))

        # ---- data coverage (the honesty meta-metric) ----
        r = self.R["data_coverage"]
        field_hits = sum(1 for f in _COVERAGE_FIELDS if getattr(snap, f) is not None)
        series_hits = sum(1 for s in _COVERAGE_SERIES if len(getattr(snap, s)) >= 4)
        total = len(_COVERAGE_FIELDS) + len(_COVERAGE_SERIES)
        pct = 100 * (field_hits + series_hits) / total
        if pct >= 85:
            v, tail = Verdict.positive, "analysis on this company rests on a broad evidence base."
        elif pct >= 60:
            v, tail = Verdict.neutral, "most analyses will run, with some honest gaps marked as insufficient data."
        else:
            v, tail = Verdict.caution, "a significant share of analyses will honestly report insufficient data rather than guess."
        out.append(build_result(
            r, round(pct, 0), MetricContext(), as_of, src,
            verdict_override=v,
            interpretation_override=(
                f"Free data sources currently cover {field_hits} of {len(_COVERAGE_FIELDS)} core statement fields and "
                f"{series_hits} of {len(_COVERAGE_SERIES)} multi-year series for this company ({pct:.0f}% coverage) — {tail}"
            ),
        ))

        return out
