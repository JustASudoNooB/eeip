"""Financial Intelligence Engine — implements interpret-spec v1.0 exactly.

12 metrics (M1-M12), two-axis verdicts via interpret.py, conditional caveats C1-C6,
bank/NBFC exclusions (§3), and honest insufficient_data paths. No advice verbs.
"""
from __future__ import annotations

from statistics import pstdev

from app import config
from app.engines.base import BaseEngine, DataTier, MetricContext, MetricResult, Verdict, downgrade
from app.explain.interpret import MetricRule, absolute_grade, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot, FYPoint

FIN_EXCLUDED_REASON = (
    "Standard industrial ratios are not meaningful for lenders, whose balance sheets are "
    "built on leverage by design. A dedicated financials rule-pack (NIM, GNPA, capital "
    "adequacy) is planned future work; this platform does not fake one."
)


def _ctx(snap: CompanySnapshot, key: str) -> MetricContext:
    return MetricContext(
        sector_avg=snap.sector_avg.get(key),
        company_hist_avg=snap.hist_avg.get(key),
        percentile=snap.sector_pctl.get(key),
    )


def _safe_div(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or b == 0:
        return None
    return a / b


def _cagr(series: list[FYPoint]) -> tuple[float | None, list[str], bool]:
    """Returns (cagr %, caveats, zero_crossed). 5Y window preferred, 3Y fallback (C4)."""
    caveats: list[str] = []
    if len(series) >= 6:
        window = series[-6:]
    elif len(series) >= 4:
        window = series[-4:]
        caveats.append("Only 3 years of data available; treat trend conclusions as tentative.")
    else:
        return None, caveats, False
    start, end = window[0].value, window[-1].value
    if start <= 0 or end <= 0:
        return None, caveats, True
    years = len(window) - 1
    return ((end / start) ** (1 / years) - 1) * 100, caveats, False


class FinancialEngine(BaseEngine):
    name = "financial"

    # ---- rule registry (why_it_matters / limitations verbatim from spec §2) ----
    R = {
        "roe": MetricRule(
            "roe", "Return on Equity", "%", True,
            "ROE measures how efficiently the company turns shareholders' capital into profit — a core signal of business quality and capital allocation.",
            "ROE can be inflated by leverage or one-off gains; it says nothing about the price you pay for that quality.",
        ),
        "roce": MetricRule(
            "roce", "Return on Capital Employed", "%", True,
            "ROCE shows returns on all capital — debt and equity — so it cannot be flattered by leverage the way ROE can.",
            "Capital-light businesses naturally score high; compare within sector, not across.",
        ),
        "debt_to_equity": MetricRule(
            "debt_to_equity", "Debt-to-Equity", "x", False,
            "Leverage amplifies both returns and distress; high debt narrows a company's room for error in downturns or rate spikes.",
            "Optimal leverage is sector-dependent (utilities and infra run structurally higher); book equity may understate real asset values.",
        ),
        "interest_coverage": MetricRule(
            "interest_coverage", "Interest Coverage", "x", True,
            "Shows how comfortably operating profit covers interest — the first line of defence against financial distress.",
            "EBIT-based coverage ignores principal repayments and lease obligations.",
        ),
        "op_margin": MetricRule(
            "op_margin", "Operating Margin", "%", True,
            "Margins measure pricing power and cost discipline — the profitability of the core business before financing effects.",
            "Margin level is sector-structural; margin trend and stability carry more signal than the raw number.",
        ),
        "net_margin": MetricRule(
            "net_margin", "Net Profit Margin", "%", True,
            "Net margin shows what finally reaches shareholders from each rupee of revenue after every cost.",
            "Net margin absorbs one-offs, tax quirks and other income; reconcile with operating margin before concluding.",
        ),
        "revenue_cagr": MetricRule(
            "revenue_cagr", "Revenue CAGR (5Y)", "%", True,
            "Sustained revenue growth is the raw material of long-term value; profit growth without revenue growth eventually exhausts itself.",
            "CAGR hides volatility and acquisitions; check the year-by-year series.",
        ),
        "pat_cagr": MetricRule(
            "pat_cagr", "Profit CAGR (5Y)", "%", True,
            "Compounding profit growth is what long-term shareholder returns are ultimately built on.",
            "CAGR is endpoint-sensitive and hides the path; inspect the year-by-year trajectory.",
        ),
        "cash_conversion": MetricRule(
            "cash_conversion", "Cash Conversion (OCF/PAT, 3Y)", "%", True,
            "Profits are an opinion, cash is a fact: this checks whether reported earnings actually arrive as operating cash.",
            "Working-capital cycles distort single years — hence the 3-year cumulative basis; capex intensity is a separate question.",
        ),
        "fcf_trend": MetricRule(
            "fcf_trend", "Free Cash Flow Trend (5Y)", "", True,
            "FCF is what remains for shareholders after keeping the business running and growing — the ultimate source of dividends, buybacks and debt reduction.",
            "Heavy-capex phases legitimately depress FCF; judge alongside growth and ROCE.",
            bands=[(None, "adequate")],  # bespoke pattern verdict, bands unused
        ),
        "margin_stability": MetricRule(
            "margin_stability", "Margin Stability (5Y std dev)", "pp", False,
            "Stable margins signal durable pricing power and cost control; volatile margins signal commodity exposure or a weak competitive position.",
            "Stability is not quality if margins are stably low; read jointly with margin level.",
        ),
        "promoter_holding": MetricRule(
            "promoter_holding", "Promoter Holding", "%", True,
            "Promoter skin-in-the-game aligns incentives with minority shareholders; sharp reductions deserve investigation.",
            "Holding level says nothing about pledging or quality of governance; full governance analysis requires data this platform does not currently have (Tier 3).",
            bands=[(None, "adequate")],  # bespoke level/trend verdict
        ),
    }

    # ------------------------------------------------------------------ engine
    def analyse(self, snap: CompanySnapshot) -> list[MetricResult]:
        out: list[MetricResult] = []
        as_of, src = snap.as_of, snap.source

        if snap.quarters_stale >= 90:  # sentinel: vintage unknown (transform.py)
            stale_caveat = ["The vintage of the latest statements could not be determined; treat all conclusions with caution."]
        elif snap.quarters_stale > config.C6_STALENESS_QUARTERS:
            stale_caveat = [f"Latest available statements are {snap.quarters_stale} quarters old; conclusions may be outdated."]
        else:
            stale_caveat = []

        # ---- precompute raw values shared across caveat triggers ----
        neg_equity = snap.equity is not None and snap.equity <= 0
        roe = None if neg_equity else _safe_div(snap.pat, snap.equity)
        roe = roe * 100 if roe is not None else None
        capital_employed = (
            snap.total_assets - snap.current_liabilities
            if snap.total_assets is not None and snap.current_liabilities is not None else None
        )
        roce = _safe_div(snap.ebit, capital_employed)
        roce = roce * 100 if roce is not None else None
        de = None if neg_equity else _safe_div(snap.total_debt, snap.equity)
        op_m = _safe_div(snap.ebit, snap.revenue)
        op_m = op_m * 100 if op_m is not None else None
        net_m = _safe_div(snap.pat, snap.revenue)
        net_m = net_m * 100 if net_m is not None else None
        rev_cagr, rev_cavs, _ = _cagr(snap.revenue_series)
        pat_cagr, pat_cavs, pat_zero_crossed = _cagr(snap.pat_series)
        ocf3 = sum(p.value for p in snap.ocf_series[-3:]) if len(snap.ocf_series) >= 3 else None
        pat3 = sum(p.value for p in snap.pat_series[-3:]) if len(snap.pat_series) >= 3 else None
        conversion = None
        if ocf3 is not None and pat3 is not None and pat3 > 0:
            conversion = (ocf3 / pat3) * 100

        # ================================================= M1 ROE
        r = self.R["roe"]
        if neg_equity:
            out.append(insufficient(r, _ctx(snap, "roe"), as_of, src,
                       "Shareholders' equity is negative, which makes ROE meaningless; examine the balance sheet directly.",
                       stale_caveat))
        else:
            cavs = list(stale_caveat)
            if roe is not None and de is not None and de > config.C1_DE_THRESHOLD:
                if absolute_grade(r, roe) in ("excellent", "good"):
                    roce_bit = f" — ROCE of {roce:.1f}% is the cleaner quality read" if roce is not None else ""
                    cavs.append(f"This ROE is partly a product of leverage (D/E {de:.1f}x){roce_bit}.")  # C1
            out.append(build_result(r, roe, _ctx(snap, "roe"), as_of, src, cavs))

        # ================================================= M2 ROCE (ex-financials)
        r = self.R["roce"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "roce"), as_of, src, FIN_EXCLUDED_REASON, stale_caveat))
        else:
            out.append(build_result(r, roce, _ctx(snap, "roce"), as_of, src, stale_caveat))

        # ================================================= M3 D/E (ex-financials)
        r = self.R["debt_to_equity"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "debt_to_equity"), as_of, src, FIN_EXCLUDED_REASON, stale_caveat))
        elif neg_equity:
            out.append(insufficient(r, _ctx(snap, "debt_to_equity"), as_of, src,
                       "Shareholders' equity is negative — the company has negative net worth, a solvency concern that a ratio cannot express.",
                       stale_caveat))
        else:
            out.append(build_result(r, de, _ctx(snap, "debt_to_equity"), as_of, src, stale_caveat))

        # ================================================= M4 Interest Coverage (ex-financials)
        r = self.R["interest_coverage"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "interest_coverage"), as_of, src, FIN_EXCLUDED_REASON, stale_caveat))
        else:
            debt_free = (snap.interest_expense is not None and abs(snap.interest_expense) < 1e-9) or (
                snap.total_debt is not None and snap.total_debt == 0 and snap.interest_expense in (None, 0)
            )
            if debt_free:
                out.append(build_result(
                    r, None, _ctx(snap, "interest_coverage"), as_of, src, stale_caveat,
                    verdict_override=Verdict.strong_positive,
                    interpretation_override="The company is effectively debt-free; interest coverage is not a constraint on the business.",
                ))
            else:
                icr = _safe_div(snap.ebit, snap.interest_expense)
                out.append(build_result(r, icr, _ctx(snap, "interest_coverage"), as_of, src, stale_caveat))

        # ================================================= M5 Operating margin (ex-financials)
        r = self.R["op_margin"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "op_margin"), as_of, src, FIN_EXCLUDED_REASON, stale_caveat))
        else:
            trend = None
            if len(snap.op_margin_series) >= 3:
                first, last = snap.op_margin_series[-3].value, snap.op_margin_series[-1].value
                base = abs(snap.hist_avg.get("op_margin", first)) or 1
                if abs(last - first) > 0.10 * base:
                    trend = ("The 3-year margin trend is improving." if last > first
                             else "The 3-year margin trend is deteriorating.")
            out.append(build_result(r, op_m, _ctx(snap, "op_margin"), as_of, src, stale_caveat, trend=trend))

        # ================================================= M6 Net margin
        r = self.R["net_margin"]
        cavs = list(stale_caveat)
        if net_m is not None and op_m is not None and net_m > op_m:  # C2
            cavs.append("Net margin exceeds operating margin — other income is contributing; core profitability is lower than the headline.")
        out.append(build_result(r, net_m, _ctx(snap, "net_margin"), as_of, src, cavs))

        # ================================================= M7 Revenue CAGR
        r = self.R["revenue_cagr"]
        cavs = list(stale_caveat) + rev_cavs
        s = snap.revenue_series
        if rev_cagr is not None and len(s) >= 3 and s[0].value < config.BASE_EFFECT_DEPRESSION * s[1].value:
            cavs.append("Growth is measured off a depressed base year and likely overstates trend growth.")
        if rev_cagr is None:
            out.append(insufficient(r, _ctx(snap, "revenue_cagr"), as_of, src,
                       "Insufficient revenue history to compute a meaningful growth rate.", cavs))
        else:
            out.append(build_result(r, rev_cagr, _ctx(snap, "revenue_cagr"), as_of, src, cavs))

        # ================================================= M8 PAT CAGR
        r = self.R["pat_cagr"]
        cavs = list(stale_caveat) + pat_cavs
        if pat_zero_crossed:
            out.append(insufficient(r, _ctx(snap, "pat_cagr"), as_of, src,
                       "Earnings crossed zero over the measurement window; CAGR is not meaningful — inspect the trajectory directly.",
                       cavs))
        elif pat_cagr is None:
            out.append(insufficient(r, _ctx(snap, "pat_cagr"), as_of, src,
                       "Insufficient profit history to compute a meaningful growth rate.", cavs))
        else:
            if rev_cagr is not None and pat_cagr - rev_cagr > config.C3_GROWTH_GAP_PP:  # C3
                cavs.append("Profit is growing much faster than revenue — margin expansion drives this and cannot compound forever.")
            pat_rule_grade = absolute_grade(r, pat_cagr)
            if conversion is not None and conversion < config.C5_CONVERSION_FLOOR and pat_rule_grade in ("excellent", "good"):  # C5
                cavs.append("Strong reported profit growth with weak cash conversion is a classic earnings-quality warning — dig into receivables and working capital.")
            out.append(build_result(r, pat_cagr, _ctx(snap, "pat_cagr"), as_of, src, cavs))

        # ================================================= M9 Cash conversion (ex-financials)
        r = self.R["cash_conversion"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "cash_conversion"), as_of, src, FIN_EXCLUDED_REASON, stale_caveat))
        elif conversion is None:
            reason = ("Cumulative 3-year profit is not positive, so cash conversion is not meaningful; inspect cash flows directly."
                      if pat3 is not None and pat3 <= 0
                      else "Insufficient cash-flow history to compute cash conversion.")
            out.append(insufficient(r, _ctx(snap, "cash_conversion"), as_of, src, reason, stale_caveat))
        else:
            out.append(build_result(r, conversion, _ctx(snap, "cash_conversion"), as_of, src, stale_caveat))

        # ================================================= M10 FCF trend (bespoke pattern)
        r = self.R["fcf_trend"]
        ocf_by_fy = {p.fy: p.value for p in snap.ocf_series}
        capex_by_fy = {p.fy: p.value for p in snap.capex_series}
        common_fys = sorted(set(ocf_by_fy) & set(capex_by_fy))[-5:]  # align by fiscal year
        fcf = [FYPoint(fy=y, value=ocf_by_fy[y] - capex_by_fy[y]) for y in common_fys]
        if len(fcf) < 3:
            out.append(insufficient(r, _ctx(snap, "fcf_trend"), as_of, src,
                       "Insufficient cash-flow history to judge the free-cash-flow pattern.", stale_caveat))
        else:
            pos = sum(1 for p in fcf if p.value > 0)
            n = len(fcf)
            cavs = list(stale_caveat)
            if pos >= n - 1:
                rising = fcf[-1].value > fcf[0].value * 1.1
                v = Verdict.strong_positive if rising else Verdict.positive
                text = (f"Free cash flow has been positive in {pos} of the last {n} years"
                        + (" and is rising." if rising else " and broadly stable."))
            elif pos == n - 2:
                v = Verdict.neutral
                text = f"Free cash flow has been positive in {pos} of the last {n} years — an inconsistent record worth watching."
            else:
                growing = rev_cagr is not None and rev_cagr >= 7
                if growing:
                    v = Verdict.caution
                    text = ("Free cash flow has been mostly negative while revenue grows — consistent with an investment phase, "
                            "but the eventual returns on that spending are unproven.")
                    cavs.append("Negative FCF during heavy capex is not automatically bad; it becomes a problem if growth or returns fail to follow.")
                else:
                    v = Verdict.negative
                    text = "Free cash flow has been persistently negative without accompanying growth — the business is consuming cash."
            out.append(build_result(r, float(pos), _ctx(snap, "fcf_trend"), as_of, src, cavs,
                                    verdict_override=v, interpretation_override=text))

        # ================================================= M11 Margin stability (ex-financials)
        r = self.R["margin_stability"]
        if snap.is_financial:
            out.append(insufficient(r, _ctx(snap, "margin_stability"), as_of, src, FIN_EXCLUDED_REASON, stale_caveat))
        elif len(snap.op_margin_series) < 3:
            out.append(insufficient(r, _ctx(snap, "margin_stability"), as_of, src,
                       "Insufficient margin history to judge stability.", stale_caveat))
        else:
            sd = pstdev([p.value for p in snap.op_margin_series[-5:]])
            out.append(build_result(r, sd, _ctx(snap, "margin_stability"), as_of, src, stale_caveat))

        # ================================================= M12 Promoter holding (bespoke)
        r = self.R["promoter_holding"]
        ph = snap.promoter_holding_series
        if not ph:
            out.append(insufficient(r, _ctx(snap, "promoter_holding"), as_of, src,
                       "Shareholding-pattern data is unavailable from free sources for this company.", stale_caveat))
        else:
            level = ph[-1]
            if level >= config.PROMOTER_COMFORT:
                v, desc = Verdict.positive, "a comfortable majority-style stake"
            elif level >= config.PROMOTER_MODERATE:
                v, desc = Verdict.neutral, "a moderate stake"
            else:
                v, desc = Verdict.caution, "a low stake"
            cavs = list(stale_caveat)
            text = f"Promoters hold {level:.1f}% of the company — {desc}."
            if len(ph) >= 5 and (ph[-5] - ph[-1]) > config.PROMOTER_DECLINE_PP:
                v = downgrade(v)
                cavs.append("Promoter stake has been reducing — investigate why before assuming the worst; reasons range from benign (fund-raising, regulatory) to concerning.")
                text += f" The stake has declined {ph[-5] - ph[-1]:.1f}pp over the last four quarters."
            out.append(build_result(r, level, _ctx(snap, "promoter_holding"), as_of, src, cavs,
                                    verdict_override=v, interpretation_override=text))

        return out
