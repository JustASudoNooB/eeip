"""interpret.py — the Golden Rule engine (spec v1.0 §1).

Interpretation is GENERATED from threshold rules, never hand-authored per stock.
Author a rule once; it produces correct, contextual prose for all 500 companies.

No advice verbs, no exclamation marks, no hype — enforced by tests.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from app.config import BQ_BANDS, FINANCIAL_BANDS, LOWER_IS_BETTER, VALUATION_BANDS
from app.engines.base import DataTier, MetricContext, MetricResult, Verdict


@dataclass
class MetricRule:
    key: str
    label: str
    unit: str
    higher_is_better: bool
    why_it_matters: str
    limitations: str
    data_tier: DataTier = DataTier.T1
    bands: list[tuple[float | None, str]] = field(default_factory=list)

    def __post_init__(self):
        if not self.bands:
            self.bands = {**FINANCIAL_BANDS, **VALUATION_BANDS, **BQ_BANDS}[self.key]


# ---------------------------------------------------------------- verdict axes

def absolute_grade(rule: MetricRule, value: float) -> str:
    for threshold, grade in rule.bands:
        if threshold is None:
            return grade
        if rule.higher_is_better and value >= threshold:
            return grade
        if not rule.higher_is_better and value <= threshold:
            return grade
    return rule.bands[-1][1]  # pragma: no cover - defensive


def relative_grade(rule: MetricRule, value: float, ctx: MetricContext) -> tuple[str, list[str]]:
    """Axis B: vs sector percentile and own 5Y history. Returns (grade, missing-context notes)."""
    p, h = ctx.percentile, ctx.company_hist_avg
    notes: list[str] = []
    if p is None and h is None:
        return "inline", ["Sector and historical comparisons are unavailable for this metric."]
    if p is None:
        notes.append("Sector comparison unavailable.")
    if h is None:
        notes.append("Company historical average unavailable.")

    if rule.higher_is_better:
        strong = (p is not None and p >= 75) and (h is None or value >= h)
        weak = (p is not None and p <= 25) or (h is not None and value < 0.8 * h)
    else:
        strong = (p is not None and p <= 25) and (h is None or value <= h)
        weak = (p is not None and p >= 75) or (h is not None and value > 1.2 * h)
    return ("strong" if strong else "weak" if weak else "inline"), notes


_SP, _P, _N, _C, _NEG = (
    Verdict.strong_positive, Verdict.positive, Verdict.neutral, Verdict.caution, Verdict.negative,
)

VERDICT_MATRIX: dict[tuple[str, str], Verdict] = {
    ("excellent", "strong"): _SP, ("excellent", "inline"): _SP, ("excellent", "weak"): _P,
    ("good", "strong"): _SP,      ("good", "inline"): _P,       ("good", "weak"): _N,
    ("adequate", "strong"): _P,   ("adequate", "inline"): _N,   ("adequate", "weak"): _C,
    ("weak", "strong"): _N,       ("weak", "inline"): _C,       ("weak", "weak"): _NEG,
    ("poor", "strong"): _C,       ("poor", "inline"): _NEG,     ("poor", "weak"): _NEG,
}


# ---------------------------------------------------------------- text composer

def _fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


_VALUE_TMPL = {
    "excellent": "At {v}{u}, {label} is excellent in absolute terms.",
    "good": "At {v}{u}, {label} is healthy in absolute terms.",
    "adequate": "At {v}{u}, {label} is adequate but unremarkable.",
    "weak": "At {v}{u}, {label} is weak in absolute terms.",
    "poor": "At {v}{u}, {label} is a clear concern in absolute terms.",
}


def compose_interpretation(
    rule: MetricRule, value: float, ctx: MetricContext, abs_grade: str, trend: str | None = None,
) -> str:
    clauses = [_VALUE_TMPL[abs_grade].format(v=_fmt(value), u=rule.unit, label=rule.label)]

    p = ctx.percentile
    if p is not None:
        goodness = p if rule.higher_is_better else 100 - p
        sector_bit = f" (sector average {_fmt(ctx.sector_avg)}{rule.unit})" if ctx.sector_avg is not None else ""
        if goodness >= 75:
            clauses.append(f"It ranks in the top quartile of its sector on this measure{sector_bit}.")
        elif goodness <= 25:
            clauses.append(f"It sits in the bottom quartile of its sector on this measure{sector_bit}.")
        else:
            clauses.append(f"It is broadly in line with sector peers{sector_bit}.")

    h = ctx.company_hist_avg
    if h is not None:
        better = value >= h if rule.higher_is_better else value <= h
        if better:
            clauses.append(f"The company is currently running better than its own 5-year average of {_fmt(h)}{rule.unit}.")
        else:
            clauses.append(
                f"This is below the company's own 5-year average of {_fmt(h)}{rule.unit} — worth understanding why."
                if rule.higher_is_better
                else f"This is worse than the company's own 5-year average of {_fmt(h)}{rule.unit} — worth understanding why."
            )

    if trend:
        clauses.append(trend)
    return " ".join(clauses)


def _join_caveats(rule: MetricRule, dynamic: list[str]) -> str:
    parts = [rule.limitations] + [c for c in dynamic if c]
    return " ".join(p.strip() for p in parts if p and p.strip())


# ---------------------------------------------------------------- builders

def build_result(
    rule: MetricRule,
    value: float | None,
    ctx: MetricContext,
    as_of: date,
    source: str,
    dynamic_caveats: list[str] | None = None,
    trend: str | None = None,
    verdict_override: Verdict | None = None,
    interpretation_override: str | None = None,
) -> MetricResult:
    """Standard two-axis path, with hooks for bespoke/special-case metrics."""
    dynamic = list(dynamic_caveats or [])

    if value is None and verdict_override is None:
        return insufficient(rule, ctx, as_of, source,
                            reason="Required data is unavailable for this metric.",
                            dynamic_caveats=dynamic)

    if verdict_override is not None:
        return MetricResult(
            key=rule.key, label=rule.label, value=value, unit=rule.unit, context=ctx,
            interpretation=interpretation_override or "",
            why_it_matters=rule.why_it_matters,
            caveats=_join_caveats(rule, dynamic),
            verdict=verdict_override, data_tier=rule.data_tier, as_of=as_of, source=source,
        )

    abs_g = absolute_grade(rule, value)
    rel_g, notes = relative_grade(rule, value, ctx)
    dynamic.extend(notes)
    return MetricResult(
        key=rule.key, label=rule.label, value=round(value, 2), unit=rule.unit, context=ctx,
        interpretation=interpretation_override or compose_interpretation(rule, value, ctx, abs_g, trend),
        why_it_matters=rule.why_it_matters,
        caveats=_join_caveats(rule, dynamic),
        verdict=VERDICT_MATRIX[(abs_g, rel_g)],
        data_tier=rule.data_tier, as_of=as_of, source=source,
    )


def insufficient(
    rule: MetricRule, ctx: MetricContext, as_of: date, source: str,
    reason: str, dynamic_caveats: list[str] | None = None,
) -> MetricResult:
    """Honesty path (constitution §2): never fake — say exactly why."""
    return MetricResult(
        key=rule.key, label=rule.label, value=None, unit=rule.unit, context=ctx,
        interpretation=reason,
        why_it_matters=rule.why_it_matters,
        caveats=_join_caveats(rule, list(dynamic_caveats or [])),
        verdict=Verdict.insufficient, data_tier=rule.data_tier, as_of=as_of, source=source,
    )
