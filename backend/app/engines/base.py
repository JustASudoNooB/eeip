"""EEIP keystone contract (constitution §1.1).

Every engine emits MetricResult — never a bare number. test_golden_rule.py enforces this.
"""
from __future__ import annotations

from datetime import date
from enum import Enum, IntEnum

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    strong_positive = "strong_positive"
    positive = "positive"
    neutral = "neutral"
    caution = "caution"
    negative = "negative"
    insufficient = "insufficient_data"  # honesty: no faking


VERDICT_ORDER = [
    Verdict.strong_positive,
    Verdict.positive,
    Verdict.neutral,
    Verdict.caution,
    Verdict.negative,
]


def downgrade(v: Verdict, steps: int = 1) -> Verdict:
    """Shift a verdict toward negative by `steps` (used by e.g. promoter-trend rule)."""
    if v == Verdict.insufficient:
        return v
    i = VERDICT_ORDER.index(v)
    return VERDICT_ORDER[min(i + steps, len(VERDICT_ORDER) - 1)]


class DataTier(IntEnum):
    T1 = 1  # fully available on free data
    T2 = 2  # proxy / degraded
    T3 = 3  # requires paid or point-in-time data (deferred, never faked)


class MetricContext(BaseModel):
    sector_avg: float | None = None
    company_hist_avg: float | None = None  # 5Y self-average
    percentile: float | None = None  # raw-value percentile within sector (0-100)


class MetricResult(BaseModel):
    key: str
    label: str
    value: float | str | None
    unit: str
    context: MetricContext = Field(default_factory=MetricContext)
    interpretation: str
    why_it_matters: str
    caveats: str
    verdict: Verdict
    data_tier: DataTier
    as_of: date
    source: str


class BaseEngine:
    name: str = "base"

    def analyse(self, snapshot) -> list[MetricResult]:  # pragma: no cover - interface
        raise NotImplementedError
