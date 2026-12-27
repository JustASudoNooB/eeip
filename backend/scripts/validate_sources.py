#!/usr/bin/env python3
"""PHASE 1 GATE — run this ON YOUR MACHINE. One command, one file to send back.

Fetches the seed universe live via yfinance and prints a field-coverage matrix:
which CompanySnapshot inputs actually come back for Indian tickers. Flags any
field under 70% coverage, checks spot price/shares availability (Valuation engine),
and prints TCS revenue so you can eyeball the ₹ Cr scaling (expect ~₹2.4-2.6 lakh Cr).

Writes everything to  validation_report.txt  at the repo root — send that file back.

Usage:  cd backend && pip install -r requirements.txt && python scripts/validate_sources.py
"""
import builtins
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data.sources.base import AnnualRow, SourceError
from app.data.sources.yfinance_source import YFinanceSource
from app.data.universe import load_universe

FIELDS = [f for f in AnnualRow.model_fields if f != "fy"]
REPORT = Path(__file__).resolve().parents[2] / "validation_report.txt"


def main():
    buf = io.StringIO()

    def tee(*args, **kwargs):
        builtins.print(*args, **kwargs)
        builtins.print(*args, **kwargs, file=buf)

    members = load_universe()
    src = YFinanceSource()
    coverage = {f: 0 for f in FIELDS}
    ok = price_ok = 0

    tee(f"{'ticker':12} years " + " ".join(f"{f[:6]:>6}" for f in FIELDS))
    for m in members:
        try:
            raw = src.fetch(m.ticker, sector=m.sector, is_financial=m.is_financial, name=m.name)
        except SourceError as e:
            tee(f"{m.ticker:12} FAILED: {e}")
            continue
        ok += 1
        latest = raw.rows[-1]
        marks = []
        for f in FIELDS:
            has = getattr(latest, f) is not None
            coverage[f] += has
            marks.append(f"{'Y' if has else '-':>6}")
        tee(f"{m.ticker:12} {len(raw.rows):5} " + " ".join(marks))
        if raw.price is not None and raw.shares_outstanding is not None:
            price_ok += 1
        else:
            tee(f"    !! {m.ticker}: spot price/shares missing -> Valuation engine will be honest-blank")
        if m.ticker == "TCS" and latest.revenue:
            tee(f"    -> TCS latest revenue: ₹{latest.revenue:,.0f} Cr (sanity-check the scale)")

    tee(f"\nField coverage across {ok} companies:")
    for f in FIELDS:
        pct = 100 * coverage[f] / ok if ok else 0
        flag = "  <-- WEAK, plan fallback" if pct < 70 else ""
        tee(f"  {f:22} {pct:5.0f}%{flag}")
    tee(f"  {'spot price+shares':22} {100 * price_ok / ok if ok else 0:5.0f}%")

    REPORT.write_text(buf.getvalue(), encoding="utf-8")
    builtins.print(f"\nReport written -> {REPORT}\nSend this file back to unblock the Risk/Technical phases.")


if __name__ == "__main__":
    main()
