"""Research Priority Engine (constitution engine #10 / phase 8, pulled forward).

Replaces any notion of a "multibagger score" with one transparent question:
does this company deserve an investor's research attention today?

Mechanics (constitution §4, applied fractally):
- Each component = one engine's verdicts mapped to points (config.RP_VERDICT_POINTS),
  averaged over metrics that carry evidence; insufficient_data metrics are EXCLUDED,
  never zeroed (absence of evidence is not negative evidence).
- A component needs >= RP_MIN_METRICS scored metrics to count at all.
- Components whose engines are not yet built (Risk, Technical, Industry, Business
  Quality, Governance) appear as explicit placeholder results stating their weight,
  why they are missing, and that the headline RENORMALISES without them. The roadmap
  is visible inside the product — honesty as design.
- If active weight < RP_MIN_ACTIVE_WEIGHT, the headline itself is insufficient:
  too little evidence to prioritise is a legitimate, stated outcome.

The headline is a research-attention ranking, never advice; phrasing is regex-tested.
"""
from __future__ import annotations

from statistics import mean

from app import config
from app.engines.base import BaseEngine, MetricContext, MetricResult, Verdict
from app.engines.business_quality import BusinessQualityEngine
from app.engines.financial import FinancialEngine
from app.engines.industry import IndustryEngine
from app.engines.valuation import ValuationEngine
from app.explain.interpret import MetricRule, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot

_BESPOKE = [(None, "adequate")]

_PENDING = {  # component -> (reason, why_it_matters)
    "risk": (
        "engine gated on live price-history validation (phase 5)",
        "How much pain the path can inflict — volatility, drawdowns and leverage decide whether an investor can actually hold the thesis.",
    ),
    "technical": (
        "engine gated on live price-history validation (phase 6)",
        "Market context for the research — trend and participation, used as context, never as a signal.",
    ),
    "governance": (
        "requires paid/point-in-time data (Tier-3); deferred, never faked",
        "Whose interests actually run the company — pledging, insider activity and capital allocation history.",
    ),
}


def _rule(key: str, label: str, why: str, limits: str) -> MetricRule:
    return MetricRule(key, label, "/100", True, why, limits, bands=_BESPOKE)


class ResearchPriorityEngine(BaseEngine):
    name = "research_priority"

    HEADLINE = _rule(
        "research_priority", "Research Priority",
        "One number that ranks where research attention is best spent today, decomposable down to every underlying reading — the opposite of a black box.",
        "A research-attention ranking, not a forecast and not advice; it is only as complete as the components currently active, which are listed alongside it.",
    )

    def __init__(self):
        self._engines = {
            "financial": FinancialEngine(),
            "valuation": ValuationEngine(),
            "business_quality": BusinessQualityEngine(),
            "industry": IndustryEngine(),
        }

    # ---- component scoring ----
    @staticmethod
    def _score(results: list[MetricResult]) -> tuple[float | None, int, int, MetricResult | None, MetricResult | None]:
        scored = [(r, config.RP_VERDICT_POINTS[r.verdict.value])
                  for r in results if r.verdict != Verdict.insufficient]
        if len(scored) < config.RP_MIN_METRICS:
            return None, len(scored), len(results), None, None
        pts = [p for _, p in scored]
        best = max(scored, key=lambda x: x[1])[0]
        worst = min(scored, key=lambda x: x[1])[0]
        return mean(pts), len(scored), len(results), best, worst

    def analyse(self, snap: CompanySnapshot,
                precomputed: dict[str, list[MetricResult]] | None = None) -> list[MetricResult]:
        as_of, src = snap.as_of, snap.source
        out: list[MetricResult] = []

        pre = precomputed or {}
        component_results = {name: pre.get(name) or eng.analyse(snap)
                             for name, eng in self._engines.items()}

        active: list[tuple[str, int, float]] = []   # (name, weight, score)
        drivers: dict[str, tuple[MetricResult | None, MetricResult | None]] = {}
        comp_cards: list[MetricResult] = []

        for name, weight in config.RP_WEIGHTS.items():
            label = name.replace("_", " ").title()
            if name in component_results:
                score, n_scored, n_total, best, worst = self._score(component_results[name])
                r = _rule(f"rp_{name}", f"Component: {label}",
                          _PENDING.get(name, ("", "Contribution of this analytical lens to the overall research priority."))[1]
                          if name in _PENDING else
                          f"How the {label} engine's evidence contributes to overall research priority.",
                          "Component scores average verdict points over metrics with evidence; metrics honestly marked insufficient are excluded, not zeroed.")
                if score is None:
                    comp_cards.append(insufficient(
                        r, MetricContext(), as_of, src,
                        f"Only {n_scored} of {n_total} {label} readings carry evidence for this company — "
                        f"below the {config.RP_MIN_METRICS}-reading minimum, so this component's {weight}% weight is excluded and the headline renormalises."))
                else:
                    active.append((name, weight, score))
                    drivers[name] = (best, worst)
                    comp_cards.append(build_result(
                        r, round(score, 0), MetricContext(), as_of, src,
                        verdict_override=Verdict.neutral,
                        interpretation_override=(
                            f"{label} contributes a component score of {score:.0f}/100 at {weight}% weight, "
                            f"built from {n_scored} readings with evidence"
                            + (f" (of {n_total}; the rest are honest gaps)" if n_scored < n_total else "")
                            + (f". Strongest reading: {best.label}. Weakest reading: {worst.label}." if best and worst else ".")
                        ),
                    ))
            else:
                reason, why = _PENDING[name]
                r = _rule(f"rp_{name}", f"Component: {label} — pending", why,
                          "Pending components are excluded from the headline, which renormalises visibly; nothing is estimated in their place.")
                comp_cards.append(insufficient(
                    r, MetricContext(), as_of, src,
                    f"This {weight}%-weight component is not yet active: {reason}. "
                    "Its weight is excluded and the headline renormalises rather than pretending."))

        # ---- headline ----
        active_weight = sum(w for _, w, _ in active)
        if active_weight < config.RP_MIN_ACTIVE_WEIGHT:
            out.append(insufficient(
                self.HEADLINE, MetricContext(), as_of, src,
                f"Only {active_weight} of 100 weight points carry evidence for this company — "
                "too little to rank research priority honestly. The component list below shows exactly what is missing and why."))
            out.extend(comp_cards)
            return out

        headline = sum(w * s for _, w, s in active) / active_weight
        grade = next(g for thr, g in config.RP_BANDS if thr is None or headline >= thr)
        breakdown = "; ".join(f"{n.replace('_', ' ').title()} {s:.0f} at {w}%" for n, w, s in active)
        best_overall = max((drivers[n][0] for n, _, _ in active if drivers[n][0]), key=lambda r: config.RP_VERDICT_POINTS[r.verdict.value], default=None)
        worst_overall = min((drivers[n][1] for n, _, _ in active if drivers[n][1]), key=lambda r: config.RP_VERDICT_POINTS[r.verdict.value], default=None)
        driver_bit = ""
        if best_overall and worst_overall:
            driver_bit = f" Strongest single reading: {best_overall.label}. Biggest drag: {worst_overall.label}."

        out.append(build_result(
            self.HEADLINE, round(headline, 0), MetricContext(), as_of, src,
            dynamic_caveats=[
                f"Computed from {active_weight} of 100 weight points; pending components "
                f"({', '.join(n.replace('_', ' ') for n in config.RP_WEIGHTS if n not in dict((a, w) for a, w, _ in active))}) "
                "are excluded and the score renormalises visibly."
            ],
            verdict_override=Verdict(grade),
            interpretation_override=(
                f"Research Priority {headline:.0f}/100 — an attention ranking, not a rating of the stock. "
                f"Active components: {breakdown} (renormalised over {active_weight} active weight points).{driver_bit}"
            ),
        ))
        out.extend(comp_cards)
        return out
