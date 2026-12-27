"""Business Quality Engine (constitution engine #4 / phase 10, Tier-2).

Quality here means DURABILITY: is what the Financial engine measured a pattern or
an accident? Four statement-only proxies, every one honestly labelled Tier-2
inference — proxies for quality, not proof of it.

Bank rule: cash- and capital-employed-based proxies mirror the Financial engine's
lender exclusions; the profit-record proxies still apply.
"""
from __future__ import annotations

from statistics import pstdev

from app import config
from app.engines.base import BaseEngine, DataTier, MetricContext, MetricResult, Verdict
from app.engines.financial import FIN_EXCLUDED_REASON
from app.explain.interpret import MetricRule, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot

_BESPOKE = [(None, "adequate")]


def _ctx(snap: CompanySnapshot, key: str) -> MetricContext:
    return MetricContext(sector_avg=snap.sector_avg.get(key),
                         company_hist_avg=snap.hist_avg.get(key),
                         percentile=snap.sector_pctl.get(key))


class BusinessQualityEngine(BaseEngine):
    name = "business_quality"

    R = {
        "earnings_consistency": MetricRule(
            "earnings_consistency", "Earnings Consistency", "of 5 yrs profitable", True,
            "A business that makes money every year, through cycles, is telling you something a single great year cannot.",
            "Tier-2 proxy: consistency of reported profit says nothing about its quality or its future; pair with cash conversion.",
            data_tier=DataTier.T2, bands=_BESPOKE),
        "roce_persistence": MetricRule(
            "roce_persistence", "ROCE Persistence", "%", True,
            "Returns that stay high year after year usually mean something structural — persistence is the quantitative shadow of a moat.",
            f"Tier-2 proxy: measured as years with ROCE at or above {config.BQ_ROCE_BAR:.0f}%; persistence in the past is evidence, not a guarantee.",
            data_tier=DataTier.T2, bands=_BESPOKE),
        "accruals_quality": MetricRule(
            "accruals_quality", "Accruals Quality", "%", True,
            "Earnings that arrive as cash are higher-quality earnings; a persistent gap is the classic early warning of aggressive accounting.",
            "Tier-2 proxy sharing its input with the Financial engine's cash-conversion reading — one computation, two lenses (constitution design).",
            data_tier=DataTier.T2, bands=list({**config.FINANCIAL_BANDS}["cash_conversion"])),
        "growth_stability": MetricRule(
            "growth_stability", "Growth Stability", "pp", False,
            "Steady compounding and lumpy growth can produce the same CAGR; the steady kind is far easier to underwrite.",
            "Tier-2 proxy: standard deviation of year-on-year revenue growth; low volatility of growth is not the same as high growth.",
            data_tier=DataTier.T2),
    }

    def analyse(self, snap: CompanySnapshot) -> list[MetricResult]:
        out: list[MetricResult] = []
        as_of, src = snap.as_of, snap.source

        # ---- earnings consistency (bespoke) ----
        r = self.R["earnings_consistency"]
        pats = [p.value for p in snap.pat_series[-5:]]
        if len(pats) < 4:
            out.append(insufficient(r, _ctx(snap, "earnings_consistency"), as_of, src,
                       "Fewer than four years of profit history — not enough to judge consistency."))
        else:
            profit_years = sum(1 for v in pats if v > 0)
            growth_years = sum(1 for a, b in zip(pats, pats[1:]) if b > a)
            n = len(pats)
            if profit_years == n and growth_years >= n - 2:
                v = Verdict.strong_positive
            elif profit_years >= n - 1 and growth_years >= n - 2:
                v = Verdict.positive
            elif profit_years >= n - 1:
                v = Verdict.neutral
            elif profit_years >= n - 2:
                v = Verdict.caution
            else:
                v = Verdict.negative
            out.append(build_result(
                r, float(profit_years), _ctx(snap, "earnings_consistency"), as_of, src,
                verdict_override=v,
                interpretation_override=(
                    f"Profitable in {profit_years} of the last {n} years, with profit growing year-on-year in "
                    f"{growth_years} of {n - 1} transitions — "
                    + ("a consistent compounding record." if v in (Verdict.strong_positive, Verdict.positive)
                       else "a record with interruptions worth understanding." if v == Verdict.neutral
                       else "a patchy record that shifts the burden of proof onto the bull case.")
                )))

        # ---- ROCE persistence (bespoke, ex-financials) ----
        r = self.R["roce_persistence"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "roce_persistence"), as_of, src, FIN_EXCLUDED_REASON))
        else:
            hist = snap.hist_avg.get("roce")
            # An annual ROCE series is not stored on the snapshot; latest ROCE plus the
            # 5Y self-average judges persistence coarsely without inventing yearly data.
            latest = None
            if snap.ebit is not None and snap.total_assets is not None and snap.current_liabilities is not None:
                ce = snap.total_assets - snap.current_liabilities
                latest = snap.ebit / ce * 100 if ce > 0 else None
            if latest is None or hist is None:
                out.append(insufficient(r, _ctx(snap, "roce_persistence"), as_of, src,
                           "Not enough capital-structure history to judge return persistence for this company."))
            else:
                bar = config.BQ_ROCE_BAR
                if latest >= bar and hist >= bar:
                    v, tail = Verdict.strong_positive, "high returns both today and across the recent past — persistence, not a one-off."
                elif hist >= bar:
                    v, tail = Verdict.caution, "the multi-year record clears the bar but the latest year does not — worth investigating what changed."
                elif latest >= bar:
                    v, tail = Verdict.neutral, "the latest year clears the bar but the multi-year record does not — improvement, not yet persistence."
                else:
                    v, tail = Verdict.negative, "returns on capital have not been high recently or on average."
                out.append(build_result(
                    r, round(latest, 1), _ctx(snap, "roce_persistence"), as_of, src,
                    verdict_override=v,
                    interpretation_override=(
                        f"Latest ROCE {latest:.1f}% against a 5-year average of {hist:.1f}%, with "
                        f"{bar:.0f}% as the high-return bar: {tail}")))

        # ---- accruals quality (two-axis, shares the cash-conversion pool) ----
        r = self.R["accruals_quality"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "cash_conversion"), as_of, src, FIN_EXCLUDED_REASON))
        else:
            ocf3 = [p.value for p in snap.ocf_series[-3:]]
            pat3 = [p.value for p in snap.pat_series[-3:]]
            if len(ocf3) == 3 and len(pat3) == 3 and sum(pat3) > 0:
                out.append(build_result(r, sum(ocf3) / sum(pat3) * 100,
                                        _ctx(snap, "cash_conversion"), as_of, src))
            else:
                out.append(insufficient(r, _ctx(snap, "cash_conversion"), as_of, src,
                           "Cumulative three-year profit is unavailable or non-positive; accruals quality cannot be judged."))

        # ---- growth stability (two-axis via bands, pool degrades gracefully) ----
        r = self.R["growth_stability"]
        revs = [p.value for p in snap.revenue_series[-6:]]
        rates = [(b / a - 1) * 100 for a, b in zip(revs, revs[1:]) if a > 0]
        if len(rates) < 3:
            out.append(insufficient(r, _ctx(snap, "growth_stability"), as_of, src,
                       "Fewer than three year-on-year growth observations — stability cannot be judged."))
        else:
            out.append(build_result(r, pstdev(rates), _ctx(snap, "growth_stability"), as_of, src))

        return out
