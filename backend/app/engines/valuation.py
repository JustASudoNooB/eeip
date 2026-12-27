"""Valuation Intelligence Engine (constitution engine #6 / phase 4).

Five readings: P/E, P/B, EV/EBITDA, earnings-yield spread over the configured
10Y G-sec, and a deliberately simple, fully-transparent DCF whose interpretation
STATES EVERY ASSUMPTION (base FCF, growth, WACC, terminal growth). The Golden Rule
applied to a model: a valuation you cannot audit is a prediction in a costume.

Honesty rules: loss-makers get no P/E; lenders get no EV/EBITDA or FCF-DCF
(P/B is the bank-primary multiple and stays); missing price disables the engine
loudly rather than silently.
"""
from __future__ import annotations

from app import config
from app.engines.base import BaseEngine, MetricContext, MetricResult, Verdict
from app.engines.financial import FIN_EXCLUDED_REASON
from app.explain.interpret import MetricRule, absolute_grade, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot

_BESPOKE = [(None, "adequate")]


def _ctx(snap: CompanySnapshot, key: str) -> MetricContext:
    return MetricContext(sector_avg=snap.sector_avg.get(key),
                         company_hist_avg=snap.hist_avg.get(key),
                         percentile=snap.sector_pctl.get(key))


def _grade_from(bands, value) -> str:
    for thr, g in bands:
        if thr is None or value >= thr:
            return g
    return bands[-1][1]


def run_dcf(base_fcf: float, growth: float, wacc: float, tg: float, years: int) -> float:
    """PV of `years` growing cash flows + Gordon terminal value. Pure, auditable."""
    pv, f = 0.0, base_fcf
    for t in range(1, years + 1):
        f *= (1 + growth)
        pv += f / (1 + wacc) ** t
    terminal = f * (1 + tg) / (wacc - tg)
    return pv + terminal / (1 + wacc) ** years


class ValuationEngine(BaseEngine):
    name = "valuation"

    R = {
        "pe": MetricRule(
            "pe", "Price / Earnings (TTM)", "x", False,
            "P/E is the price of one rupee of current profit — the fastest read on what the market already expects from this business.",
            "P/E ignores growth, leverage and earnings quality; cheap can be cheap for a reason, and one bad year distorts it.",
        ),
        "pb": MetricRule(
            "pb", "Price / Book", "x", False,
            "P/B anchors price to accounting net worth — the primary valuation lens for banks and lenders, and a sanity check elsewhere.",
            "Book value understates brands and technology and can overstate stale assets; interpret jointly with ROE.",
        ),
        "ev_ebitda": MetricRule(
            "ev_ebitda", "EV / EBITDA", "x", False,
            "EV/EBITDA compares the whole-firm price tag (equity plus net debt) with pre-depreciation operating profit, making differently-leveraged peers comparable.",
            "EBITDA ignores capex entirely; capital-heavy businesses look deceptively cheap on it.",
        ),
        "ey_spread": MetricRule(
            "ey_spread", "Earnings Yield vs 10Y G-Sec", "pp", True,
            "Comparing the earnings yield with the government bond yield asks the most basic allocation question: is the equity paying you for its risk?",
            f"Compared against a CONFIGURED 10-year G-sec yield of {config.INDIA_10Y_GSEC:.1f}% — verify the current rate before relying on this reading. Earnings yield uses one year of accounting profit.",
        ),
        "dcf": MetricRule(
            "dcf", "DCF: Price vs Intrinsic Estimate", "%", True,
            "A discounted-cash-flow estimate makes the assumptions behind a price explicit; the gap between market price and the estimate shows how much optimism or pessimism is already paid for.",
            "This is a deliberately simple model: average past FCF grown at a clamped revenue-trend rate, a single configured discount rate, and a Gordon terminal value. It is an assumptions-made-visible tool, not a target price.",
            bands=_BESPOKE,
        ),
    }

    def analyse(self, snap: CompanySnapshot) -> list[MetricResult]:
        out: list[MetricResult] = []
        as_of, src = snap.as_of, snap.source

        stale = (
            [f"Statements are {snap.quarters_stale} quarters old while the market price is current — "
             "these readings mix dated earnings with a live price."]
            if snap.quarters_stale > config.C6_STALENESS_QUARTERS else []
        )

        no_price = snap.price is None or snap.shares_outstanding in (None, 0)
        mcap = None if no_price else snap.price * snap.shares_outstanding / 1e7  # ₹ Cr

        def need_price(rule):
            out.append(insufficient(rule, _ctx(snap, rule.key), as_of, src,
                       "Market price or share count is unavailable, so this valuation reading cannot be computed."))

        # ---------------- P/E ----------------
        r = self.R["pe"]
        if no_price:
            need_price(r)
        elif snap.pat is None or snap.pat <= 0:
            out.append(insufficient(r, _ctx(snap, "pe"), as_of, src,
                       "The company is loss-making (or profit is unavailable), so a price-to-earnings ratio is not meaningful."))
        else:
            pe = mcap / snap.pat
            out.append(build_result(r, pe, _ctx(snap, "pe"), as_of, src, list(stale)))

        # ---------------- P/B ----------------
        r = self.R["pb"]
        if no_price:
            need_price(r)
        elif snap.equity is None or snap.equity <= 0:
            out.append(insufficient(r, _ctx(snap, "pb"), as_of, src,
                       "Shareholders' equity is unavailable or negative, so price-to-book is not meaningful."))
        else:
            cavs = stale + (["For a lender, P/B is the primary valuation lens; read it against ROE and asset quality."] if snap.is_financial else [])
            out.append(build_result(r, mcap / snap.equity, _ctx(snap, "pb"), as_of, src, cavs))

        # ---------------- EV/EBITDA (ex-financials) ----------------
        r = self.R["ev_ebitda"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "ev_ebitda"), as_of, src, FIN_EXCLUDED_REASON))
        elif no_price:
            need_price(r)
        elif snap.ebitda is None or snap.ebitda <= 0:
            out.append(insufficient(r, _ctx(snap, "ev_ebitda"), as_of, src,
                       "EBITDA is unavailable or non-positive, so EV/EBITDA is not meaningful."))
        else:
            ev = mcap + (snap.total_debt or 0) - (snap.cash or 0)
            if ev <= 0:
                out.append(insufficient(r, _ctx(snap, "ev_ebitda"), as_of, src,
                           "Net cash exceeds market capitalisation, producing a non-positive enterprise value; the ratio is not meaningful — examine the balance sheet directly."))
            else:
                cavs = list(stale) + ([] if snap.cash is not None else ["Cash figure unavailable; enterprise value is computed without netting cash and is therefore overstated."])
                out.append(build_result(r, ev / snap.ebitda, _ctx(snap, "ev_ebitda"), as_of, src, cavs))

        # ---------------- Earnings yield spread ----------------
        r = self.R["ey_spread"]
        if no_price:
            need_price(r)
        elif snap.pat is None or snap.pat <= 0:
            out.append(insufficient(r, _ctx(snap, "ey_spread"), as_of, src,
                       "Earnings yield requires positive profit; the company is loss-making or profit is unavailable."))
        else:
            ey = snap.pat / mcap * 100
            spread = ey - config.INDIA_10Y_GSEC
            out.append(build_result(
                r, spread, _ctx(snap, "earnings_yield"), as_of, src, list(stale),
                interpretation_override=(
                    f"The earnings yield is {ey:.1f}% against a configured 10-year G-sec yield of "
                    f"{config.INDIA_10Y_GSEC:.1f}% — a spread of {spread:+.1f} percentage points. "
                    + ("The equity currently out-yields the bond on trailing earnings."
                       if spread > 0 else
                       "On trailing earnings alone, the bond currently yields more than this equity; the price embeds growth expectations.")
                ),
            ))

        # ---------------- Transparent DCF (ex-financials) ----------------
        r = self.R["dcf"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "dcf"), as_of, src, FIN_EXCLUDED_REASON))
        elif no_price:
            need_price(r)
        else:
            ocf = {p.fy: p.value for p in snap.ocf_series}
            cap = {p.fy: p.value for p in snap.capex_series}
            fys = sorted(set(ocf) & set(cap))[-3:]
            fcf = [ocf[y] - cap[y] for y in fys]
            if len(fcf) < 3 or sum(fcf) <= 0:
                out.append(insufficient(r, _ctx(snap, "dcf"), as_of, src,
                           "A cash-flow-based valuation needs at least three years of positive average free cash flow; this company does not have that on free data — the model stays silent rather than guessing."))
            else:
                base = sum(fcf) / len(fcf)
                rev_g = None
                if len(snap.revenue_series) >= 4:
                    v0, v1 = snap.revenue_series[0].value, snap.revenue_series[-1].value
                    n = len(snap.revenue_series) - 1
                    if v0 > 0 and v1 > 0:
                        rev_g = (v1 / v0) ** (1 / n) - 1
                growth = min(max(rev_g if rev_g is not None else config.DCF_GROWTH_FLOOR,
                                 config.DCF_GROWTH_FLOOR), config.DCF_GROWTH_CAP)
                firm_value = run_dcf(base, growth, config.DCF_WACC,
                                     config.DCF_TERMINAL_G, config.DCF_YEARS)
                equity_value = firm_value - (snap.total_debt or 0) + (snap.cash or 0)
                intrinsic_ps = equity_value * 1e7 / snap.shares_outstanding
                assumptions = (
                    f"Assumptions, stated in full: base FCF ₹{base:,.0f} Cr (3-year average), "
                    f"growth {growth * 100:.1f}% for {config.DCF_YEARS} years "
                    f"({'clamped revenue trend' if rev_g is not None else 'floor default — revenue history insufficient'}), "
                    f"WACC {config.DCF_WACC * 100:.0f}%, terminal growth {config.DCF_TERMINAL_G * 100:.0f}%."
                )
                if intrinsic_ps <= 0:
                    out.append(build_result(
                        r, None, _ctx(snap, "dcf"), as_of, src,
                        dynamic_caveats=stale + [assumptions],
                        verdict_override=Verdict.negative,
                        interpretation_override=(
                            "Under these assumptions, debt exceeds the estimated firm value — the model assigns the equity no positive value. "
                            + assumptions),
                    ))
                else:
                    upside = (intrinsic_ps - snap.price) / snap.price * 100
                    grade = _grade_from(config.DCF_MOS_BANDS, upside)
                    verdict = {"excellent": Verdict.strong_positive, "good": Verdict.positive,
                               "adequate": Verdict.neutral, "weak": Verdict.caution,
                               "poor": Verdict.negative}[grade]
                    rel = "above" if upside > 0 else "below"
                    out.append(build_result(
                        r, round(upside, 1), _ctx(snap, "dcf"), as_of, src, list(stale),
                        verdict_override=verdict,
                        interpretation_override=(
                            f"The model estimates intrinsic value at ₹{intrinsic_ps:,.0f} per share against a market price of "
                            f"₹{snap.price:,.0f} — the estimate sits roughly {abs(upside):.0f}% {rel} the price. {assumptions}"
                        ),
                    ))

        return out
