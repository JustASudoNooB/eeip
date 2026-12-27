"""Investment Thesis Engine (constitution engine #11 / phase 9).

What an analyst actually writes — bull case, bear case, what to monitor, and what
would invalidate the thesis — assembled DETERMINISTICALLY from the other engines'
MetricResults. Every sentence cites the reading it derives from, so the thesis is
auditable line by line. No free-form generation, no new data, no opinions the
underlying evidence does not carry.

Honesty rules: a side needs >= MIN_POINTS cited readings or it is declared
honestly absent ("no material bull case assembles from current evidence").
Monitor items derive from the caveats the engines themselves raised. The
invalidators section states, in advance, what would change the picture — the
difference between research and rationalisation.
"""
from __future__ import annotations

from app.engines.base import BaseEngine, MetricContext, MetricResult, Verdict
from app.engines.business_quality import BusinessQualityEngine
from app.engines.company import CompanyEngine
from app.engines.industry import IndustryEngine
from app.engines.financial import FinancialEngine
from app.engines.valuation import ValuationEngine
from app.explain.interpret import MetricRule, build_result, insufficient
from app.schemas.snapshot import CompanySnapshot

_BESPOKE = [(None, "adequate")]
MIN_POINTS = 2
MAX_POINTS = 5
_POS = {Verdict.strong_positive, Verdict.positive}
_NEG = {Verdict.caution, Verdict.negative}
_MULTIPLES = {"pe", "pb", "ev_ebitda"}  # deduped to one line per side

CORE_BULL = {
    "roe": "Shareholder capital is working efficiently",
    "roce": "Returns on total capital are strong without leaning on leverage",
    "debt_to_equity": "The balance sheet is conservatively financed",
    "interest_coverage": "Operating profit covers interest with a wide buffer",
    "op_margin": "Core profitability is healthy",
    "net_margin": "Bottom-line conversion of revenue is strong",
    "revenue_cagr": "The top line has compounded at a healthy rate",
    "pat_cagr": "Profits have compounded strongly",
    "cash_conversion": "Reported profits are backed by operating cash",
    "fcf_trend": "The business generates free cash consistently",
    "margin_stability": "Margins hold steady across years, suggesting durable pricing power",
    "promoter_holding": "Promoters retain meaningful skin in the game",
    "pe": "The market is not paying a demanding multiple for this business",
    "pb": "The market is not paying a demanding multiple for this business",
    "ev_ebitda": "The market is not paying a demanding multiple for this business",
    "ey_spread": "Trailing earnings out-yield the government bond",
    "dcf": "A conservative cash-flow model suggests the price under-counts the business",
    "profitability_status": "The company is solidly profitable",
    "earnings_consistency": "Profitability has been consistent year after year",
    "roce_persistence": "High returns on capital have persisted across years",
    "growth_stability": "Growth compounds steadily rather than arriving in lumps",
    "sector_standing": "The company outranks most sector peers on the measurable basics",
}

CORE_BEAR = {
    "debt_to_equity": "Leverage is high enough to narrow the room for error",
    "interest_coverage": "Interest cover is thin for comfort",
    "cash_conversion": "Reported profit is not arriving as operating cash",
    "margin_stability": "Margins swing widely across years",
    "revenue_cagr": "Top-line growth is weak",
    "pat_cagr": "Profit growth is weak",
    "op_margin": "Core profitability runs thin",
    "net_margin": "Little of each rupee of revenue reaches the bottom line",
    "roe": "Returns on shareholder capital are unimpressive",
    "roce": "Returns on total capital are unimpressive",
    "pe": "The market is already paying a demanding multiple",
    "pb": "The market is already paying a demanding multiple",
    "ev_ebitda": "The market is already paying a demanding multiple",
    "ey_spread": "On trailing earnings, the government bond out-yields this equity",
    "dcf": "The price sits well above a conservative cash-flow estimate of value",
    "promoter_holding": "Promoter commitment shows cracks worth investigating",
    "profitability_status": "The company is currently loss-making",
    "fcf_trend": "The business consumes cash rather than generating it",
    "earnings_consistency": "The profit record is patchy",
    "roce_persistence": "Returns on capital have not persisted",
    "growth_stability": "Growth arrives in lumps rather than a steady compound",
    "sector_standing": "The company trails most sector peers on the measurable basics",
}

# caveat substrings (our own generated text -> stable) -> monitoring items
MONITOR_MARKERS = [
    ("partly a product of leverage", "Whether returns hold as leverage normalises — watch the ROE-versus-ROCE gap."),
    ("margin expansion drives this", "Whether profit growth persists once margin expansion is exhausted."),
    ("earnings-quality warning", "Receivables and working-capital build against reported profit."),
    ("quarters old", "The next results release — several current readings are dated."),
    ("depressed base", "Growth prints as the base year normalises."),
    ("stake has been reducing", "Further promoter-holding changes and the stated reasons for them."),
    ("mix dated earnings with a live price", "Valuation readings once fresh statements arrive."),
]


def _fmt_val(r: MetricResult) -> str:
    if r.value is None:
        return "—"
    if isinstance(r.value, str):
        return r.value
    v = f"{r.value:,.1f}".rstrip("0").rstrip(".")
    if r.unit.startswith("of "):  # "5 of 5 yrs profitable"
        return f"{v} {r.unit}"
    if r.unit.startswith("₹"):    # "₹103 Cr", not "103₹ Cr"
        return f"₹{v}{r.unit[1:]}"
    return f"{v}{r.unit}" if r.unit else v


def _cite(core: str, r: MetricResult) -> str:
    if r.value is None:
        return f"{core} ({r.label})."
    return f"{core} ({r.label}: {_fmt_val(r)})."


def _pick(results: list[MetricResult], side: dict[str, str], verdicts: set[Verdict],
          extreme_first: Verdict) -> list[str]:
    cands = [r for r in results if r.key in side and r.verdict in verdicts]
    # dedup valuation multiples: keep only the most extreme one for this side
    mults = [r for r in cands if r.key in _MULTIPLES]
    if len(mults) > 1:
        keep = next((m for m in mults if m.verdict == extreme_first), mults[0])
        cands = [r for r in cands if r.key not in _MULTIPLES or r is keep]
    cands.sort(key=lambda r: 0 if r.verdict == extreme_first else 1)
    return [_cite(side[r.key], r) for r in cands[:MAX_POINTS]], cands[:MAX_POINTS]


class InvestmentThesisEngine(BaseEngine):
    name = "thesis"

    R = {
        "thesis_bull": MetricRule(
            "thesis_bull", "Bull Case", "readings", True,
            "Stating the optimistic case explicitly makes it checkable — each point below cites the exact reading it rests on.",
            "Assembled mechanically from current quantitative readings; it cannot see strategy, management intent, order books or news.",
            bands=_BESPOKE),
        "thesis_bear": MetricRule(
            "thesis_bear", "Bear Case", "readings", True,
            "Every serious thesis names its own opposition; each point below cites the exact reading it rests on.",
            "Assembled mechanically from current quantitative readings; risks that live outside the financial statements are not captured here.",
            bands=_BESPOKE),
        "thesis_monitor": MetricRule(
            "thesis_monitor", "What to Monitor", "items", True,
            "A thesis without tripwires is a belief; these are the specific things whose movement should update the view.",
            "Derived from the caveats the analysis itself raised; company-specific events (orders, regulation, litigation) require reading beyond this platform.",
            bands=_BESPOKE),
        "thesis_invalidators": MetricRule(
            "thesis_invalidators", "What Would Change This View", "items", True,
            "Knowing in advance what would change your mind is the difference between research and rationalisation.",
            "Framed as directional changes in the cited readings; magnitudes and timing are for the researcher to set.",
            bands=_BESPOKE),
    }

    def __init__(self):
        self._engines = {"company": CompanyEngine(), "financial": FinancialEngine(),
                         "valuation": ValuationEngine(),
                         "business_quality": BusinessQualityEngine(),
                         "industry": IndustryEngine()}

    def analyse(self, snap: CompanySnapshot,
                precomputed: dict[str, list[MetricResult]] | None = None) -> list[MetricResult]:
        as_of, src = snap.as_of, snap.source
        pre = precomputed or {}
        results: list[MetricResult] = []
        for name, engine in self._engines.items():
            results.extend(pre.get(name) or engine.analyse(snap))

        out: list[MetricResult] = []

        # ---- bull & bear ----
        bull_lines, bull_used = _pick(results, CORE_BULL, _POS, Verdict.strong_positive)
        bear_lines, bear_used = _pick(results, CORE_BEAR, _NEG, Verdict.negative)

        for key, lines, used, absent in (
            ("thesis_bull", bull_lines, bull_used,
             "No material bull case assembles from the current readings — the measurable evidence does not support an optimistic framing today, which is itself information."),
            ("thesis_bear", bear_lines, bear_used,
             "No material bear case assembles from the current readings — measured weaknesses are minor, though risks outside the statements always exist."),
        ):
            r = self.R[key]
            if len(lines) < MIN_POINTS:
                out.append(insufficient(r, MetricContext(), as_of, src, absent))
            else:
                out.append(build_result(
                    r, float(len(lines)), MetricContext(), as_of, src,
                    verdict_override=Verdict.positive if key == "thesis_bull" else Verdict.caution,
                    interpretation_override=" ".join(lines)))

        # ---- monitor (from the engines' own caveats) ----
        r = self.R["thesis_monitor"]
        seen, items = set(), []
        blob_pairs = [(res.caveats or "") for res in results]
        for marker, item in MONITOR_MARKERS:
            if any(marker in c for c in blob_pairs) and item not in seen:
                seen.add(item)
                items.append(item)
        if bull_used or bear_used:
            items.append("Quarterly results against the specific strengths and drags cited above.")
        if not items:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "With no measurable readings on this company, there is nothing concrete to monitor yet — coverage has to come first."))
        else:
            out.append(build_result(
                r, float(len(items)), MetricContext(), as_of, src,
                verdict_override=Verdict.neutral,
                interpretation_override=" ".join(items)))

        # ---- invalidators ----
        r = self.R["thesis_invalidators"]
        inv: list[str] = []
        for m in bull_used[:2]:
            inv.append(f"Sustained deterioration in {m.label} would remove a pillar of the bull case.")
        for m in bear_used[:2]:
            inv.append(f"Clear, sustained improvement in {m.label} would soften the bear case.")
        if any(m.key == "dcf" for m in bull_used + bear_used):
            inv.append("A material change in the cash-flow trajectory or the discount-rate environment would move the intrinsic-value estimate directly.")
        if not inv:
            out.append(insufficient(r, MetricContext(), as_of, src,
                       "No thesis has been assembled, so there is nothing yet to invalidate."))
        else:
            out.append(build_result(
                r, float(len(inv)), MetricContext(), as_of, src,
                verdict_override=Verdict.neutral,
                interpretation_override=" ".join(inv)))

        return out
