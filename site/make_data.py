"""Writes site/data.json: seven invented companies, read by the project's own engines.

    python site/make_data.py

The platform has not passed its live-data gate yet (backend/scripts/validate_sources.py), so nothing here is a real company.
Each "patient" is six years of made-up accounts with one clear condition. `cases` are altered patients with the verdicts the
Python gives; the page has a JavaScript copy of the rules and checks itself against them.
"""
import copy
import json
import random
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))

from app import config  # noqa: E402
from app.data.context import enrich  # noqa: E402
from app.data.sources.base import AnnualRow, RawCompany  # noqa: E402
from app.data.transform import to_snapshot  # noqa: E402
from app.engines.business_quality import BusinessQualityEngine  # noqa: E402
from app.engines.financial import FinancialEngine  # noqa: E402
from app.engines.registry import ENGINES  # noqa: E402
from app.engines.valuation import ValuationEngine  # noqa: E402
from app.explain.interpret import VERDICT_MATRIX  # noqa: E402

TODAY = date(2026, 6, 30)
FY = range(2021, 2027)
KEYS = ["roe", "roce", "debt_to_equity", "interest_coverage", "op_margin", "net_margin", "revenue_cagr", "pat_cagr", "cash_conversion", "fcf_trend", "margin_stability", "promoter_holding",
        "earnings_consistency", "growth_stability", "pe", "pb", "ev_ebitda", "ey_spread", "dcf"]


def firm(ticker, name, sector, rev, margin, debt, equity, ocf, capex, price, shares, promoter, rate=.09, da=.035, cash=.06, bank=False):
    rows = []
    for i, fy in enumerate(FY):
        r, d, e = rev[i], debt[i], equity[i]
        ebit = r * margin[i] / 100
        interest = d * rate
        pat = (ebit - interest) * .75
        rows.append(AnnualRow(fy=fy, revenue=r, ebit=round(ebit, 2), pat=round(pat, 2), ocf=round(ocf[i] * r / 100, 2), capex=round(capex[i] * r / 100, 2), equity=e, total_debt=d, interest_expense=round(interest, 2),
                              total_assets=round(e + d + r * .22, 2), current_liabilities=round(r * .18, 2), cash=round(r * cash, 2), ebitda=round(ebit + r * da, 2)))
    return RawCompany(ticker=ticker, name=name, sector=sector, is_financial=bank, statement_end=date(2026, 3, 31), rows=rows, price=price, shares_outstanding=shares, promoter_holding=promoter, source="invented")


PATIENTS = [
    (firm("BISCUIT", "Marigold Biscuits", "Consumer", [1180, 1335, 1500, 1698, 1915, 2168], [18.6, 18.9, 19.2, 19.0, 19.5, 19.8], [160, 150, 140, 130, 120, 110], [820, 930, 1050, 1190, 1350, 1530], [14, 14.4, 14.8, 14.6, 15.2, 15.5], [5, 5, 4.6, 5, 4.8, 4.6], 268, 2.2e8, [58, 58, 58.2, 58.2]), "Came in for a routine check"),
    (firm("KIRANA", "Quickcart Kirana", "Consumer", [610, 830, 1120, 1540, 2060, 2760], [4.2, 5.0, 5.6, 6.4, 7.1, 7.8], [90, 180, 310, 470, 640, 860], [420, 450, 490, 560, 650, 770], [1.6, 1.2, .8, .4, .3, -.4], [6, 7, 7.5, 7, 6.5, 6], 415, 1.8e8, [41, 39.5, 38, 36.4]), "Growing fast, always short of breath"),
    (firm("SOAP", "Grandfather Soap", "Consumer", [2900, 2985, 3060, 3170, 3240, 3330], [27.5, 27.8, 27.2, 27.6, 27.9, 28.1], [0, 0, 0, 0, 0, 0], [1720, 1760, 1800, 1840, 1870, 1900], [22.4, 22.6, 22.1, 22.7, 23, 23.2], [2.4, 2.2, 2.5, 2.4, 2.2, 2.1], 1480, 2.4e8, [62, 62, 62, 62]), "Eighty years old and never ill"),
    (firm("ROADS", "Toll and Tar Roads", "Industrials", [1450, 1590, 1720, 1910, 2060, 2250], [17.8, 18.1, 17.4, 17.9, 18.3, 18.0], [1700, 1950, 2200, 2450, 2700, 2950], [860, 910, 960, 1030, 1110, 1200], [11, 9.5, 12, 10.8, 11.2, 12], [16, 17, 15.5, 16, 15, 14.5], 96, 1.6e8, [52, 52, 51.5, 51.5]), "Bad back"),
    (firm("BEARING", "Kestrel Ball Bearings", "Industrials", [900, 1010, 1150, 1290, 1470, 1660], [17.4, 17.9, 17.6, 18.2, 18.4, 18.6], [140, 130, 120, 120, 110, 100], [560, 640, 730, 840, 960, 1100], [13.4, 13.8, 13.2, 14.1, 14.3, 14.6], [4.4, 4.6, 5, 4.4, 4.6, 4.2], 372, 1.5e8, [55, 55, 55, 54.8]), "Second opinion on the price"),
    (firm("STEEL", "Monsoon Steel", "Industrials", [3100, 4350, 4050, 3420, 3890, 4760], [5.1, 18.8, 11.4, 5.4, 7.6, 12.9], [1650, 1300, 1250, 1500, 1520, 1400], [1900, 2350, 2550, 2560, 2660, 2960], [6.2, 16, 9.8, 5.1, 7.4, 11.2], [7, 5, 8, 9, 6, 5], 118, 3.0e8, [48, 48, 47.6, 47.6]), "Fever that comes and goes"),
    (firm("BANK", "Harbour Street Bank", "Financial Services", [1650, 1790, 1960, 2140, 2330, 2540], [22, 22.4, 22.1, 22.8, 23.1, 23.3], [0] * 6, [1900, 2090, 2300, 2530, 2790, 3080], [15, 15.2, 15.1, 15.6, 15.8, 16], [1.5] * 6, 240, 2.6e8, [28, 28, 27.5, 27], bank=True), "Needs a different machine"),
]


def adjust(raw, debt=1.0, ebit=1.0, cash=1.0, price=1.0):
    """Change the latest year the way the sliders do. Extra interest and profit reach PAT after 25% tax."""
    r = copy.deepcopy(raw)
    x = r.rows[-1]
    d0, e0 = x.total_debt, x.ebit
    rate = x.interest_expense / d0 if d0 else .09
    x.total_debt = d0 * debt if d0 else max(0, debt - 1) * x.equity          # a debt-free patient borrows against equity
    x.interest_expense = x.total_debt * rate
    x.ebit = e0 * ebit
    x.ebitda += x.ebit - e0
    x.pat = (x.ebit - x.interest_expense) * .75
    x.total_assets += x.total_debt - d0
    for y in r.rows[-3:]:
        y.ocf = y.ocf * cash
    r.price *= price
    return r


def read(raws):
    snaps = [to_snapshot(r, today=TODAY) for r in raws]
    enrich(raws, snaps)
    return snaps


def main():
    raws = [p[0] for p in PATIENTS]
    snaps = read(raws)
    out = {"keys": KEYS, "patients": [], "bands": {k: v for k, v in {**config.FINANCIAL_BANDS, **config.VALUATION_BANDS, **config.BQ_BANDS}.items()}, "mos": config.DCF_MOS_BANDS, "lower": sorted(config.LOWER_IS_BETTER),
           "matrix": {f"{a}|{b}": v.value for (a, b), v in VERDICT_MATRIX.items()}, "weights": config.RP_WEIGHTS, "points": config.RP_VERDICT_POINTS,
           "cfg": {"gsec": config.INDIA_10Y_GSEC, "wacc": config.DCF_WACC, "tg": config.DCF_TERMINAL_G, "years": config.DCF_YEARS, "cap": config.DCF_GROWTH_CAP, "floor": config.DCF_GROWTH_FLOOR}}
    rules = {}
    for E in (FinancialEngine, BusinessQualityEngine, ValuationEngine):
        rules.update(E.R)
    out["rules"] = {k: [rules[k].label, rules[k].unit, rules[k].why_it_matters, rules[k].limitations] for k in KEYS}
    for (raw, note), s in zip(PATIENTS, snaps):
        res = {m.key: m for e in ENGINES for m in e.analyse(s)}
        rows = [[r.fy, r.revenue, r.ebit, r.pat, r.ocf, r.capex, r.equity, r.total_debt, r.interest_expense, r.total_assets, r.current_liabilities, r.cash, r.ebitda] for r in raw.rows]
        out["patients"].append({"t": raw.ticker, "n": raw.name, "s": raw.sector, "note": note, "bank": raw.is_financial, "price": raw.price, "shares": raw.shares_outstanding, "prom": raw.promoter_holding, "rows": rows,
                                "read": {k: [res[k].value, res[k].verdict.value, res[k].interpretation, res[k].caveats] for k in KEYS},
                                "thesis": [res[k].interpretation for k in ("thesis_bull", "thesis_bear", "thesis_monitor", "thesis_invalidators")], "rp": [res["research_priority"].value, res["research_priority"].verdict.value],
                                "comp": {k: res[f"rp_{k}"].value for k in config.RP_WEIGHTS}})
        print(raw.name.ljust(24), out["patients"][-1]["rp"], " ".join(f"{k}={res[k].value}:{res[k].verdict.value[:5]}" for k in KEYS))
    rnd, cases = random.Random(3), []
    while len(cases) < 60:
        i = rnd.randrange(len(raws))
        a = [round(rnd.uniform(.05, 2.6), 2), round(rnd.uniform(.35, 1.7), 2), round(rnd.uniform(0, 1.8), 2), round(rnd.uniform(.3, 2.4), 2)]
        new = adjust(raws[i], *a)
        s = read([new if j == i else r for j, r in enumerate(raws)])[i]
        res = {m.key: m for E in (FinancialEngine(), BusinessQualityEngine(), ValuationEngine()) for m in E.analyse(s)}
        cases.append([i, a, [[None if res[k].value is None else round(res[k].value, 1), res[k].verdict.value] for k in KEYS]])
    out["cases"] = cases
    (HERE / "data.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
