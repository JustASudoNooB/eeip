"""yfinance adapter for .NS tickers.

Written defensively against yfinance's known quirks for Indian names:
- statement DataFrames use inconsistent row labels across versions -> candidate lists
- values arrive in raw INR -> scaled to ₹ Cr here (CRORE = 1e7)
- capex is reported negative -> stored positive (= spend)
- fundamentals are PATCHY for .NS: missing rows become None and flow through the
  contract's honest insufficient_data paths. That is by design (constitution §2).

NOT live-testable in the build sandbox (no network to Yahoo). Run
scripts/validate_sources.py on your machine as Phase 1 step 1 — it prints a
field-coverage matrix so we adapt strategy BEFORE trusting this at scale.
"""
from __future__ import annotations

from datetime import date

from app.data.sources.base import AnnualRow, RawCompany, SourceAdapter, SourceError

CRORE = 1e7

# candidate row labels per field (checked in order)
ROWS = {
    "revenue": ["Total Revenue", "Operating Revenue"],
    "ebit": ["EBIT", "Operating Income"],
    "pat": ["Net Income", "Net Income Common Stockholders"],
    "interest_expense": ["Interest Expense", "Interest Expense Non Operating"],
    "equity": ["Stockholders Equity", "Total Stockholder Equity",
               "Common Stock Equity", "Total Equity Gross Minority Interest"],
    "total_debt": ["Total Debt"],
    "total_assets": ["Total Assets"],
    "current_liabilities": ["Current Liabilities", "Total Current Liabilities"],
    "ocf": ["Operating Cash Flow", "Total Cash From Operating Activities",
            "Cash Flow From Continuing Operating Activities"],
    "capex": ["Capital Expenditure", "Capital Expenditures"],
    "cash": ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments",
             "Cash Financial"],
    "ebitda": ["EBITDA", "Normalized EBITDA"],
}

_STATEMENT_OF = {
    "revenue": "fin", "ebit": "fin", "pat": "fin", "interest_expense": "fin",
    "equity": "bs", "total_debt": "bs", "total_assets": "bs", "current_liabilities": "bs",
    "ocf": "cf", "capex": "cf", "cash": "bs", "ebitda": "fin",
}


def _pick(df, candidates):
    """Return the first matching row (as {timestamp: value}) or None."""
    if df is None or getattr(df, "empty", True):
        return None
    for label in candidates:
        if label in df.index:
            return df.loc[label].to_dict()
    return None


def frames_to_rows(fin, bs, cf) -> tuple[list[AnnualRow], date | None]:
    """Pure mapping from the three yfinance annual DataFrames -> AnnualRow list.

    Separated from network I/O so it is fully unit-testable with canned frames.
    """
    frames = {"fin": fin, "bs": bs, "cf": cf}
    per_field: dict[str, dict] = {}
    all_cols = set()
    for field, candidates in ROWS.items():
        series = _pick(frames[_STATEMENT_OF[field]], candidates)
        if series:
            per_field[field] = series
            all_cols |= set(series.keys())
    if not all_cols:
        return [], None

    cols = sorted(all_cols)  # timestamps, oldest -> latest
    rows: list[AnnualRow] = []
    for col in cols:
        fy = col.year if hasattr(col, "year") else int(str(col)[:4])
        vals = {}
        for field, series in per_field.items():
            v = series.get(col)
            if v is None or (isinstance(v, float) and v != v):  # NaN
                vals[field] = None
                continue
            v = float(v) / CRORE
            if field in ("capex", "interest_expense"):
                v = abs(v)  # yfinance reports these negative for many names; store magnitudes
            vals[field] = v
        rows.append(AnnualRow(fy=fy, **vals))

    latest = cols[-1]
    end = date(latest.year, latest.month, latest.day) if hasattr(latest, "year") else None
    return rows, end


class YFinanceSource(SourceAdapter):
    name = "yfinance"

    def fetch(self, ticker: str, *, sector: str, is_financial: bool, name: str) -> RawCompany:
        try:
            import yfinance as yf  # imported lazily; not needed for unit tests
        except ImportError as e:  # pragma: no cover
            raise SourceError("yfinance not installed — pip install yfinance") from e

        symbol = ticker if ticker.endswith(".NS") else f"{ticker}.NS"
        try:  # pragma: no cover - network path, exercised by validate_sources.py
            t = yf.Ticker(symbol)
            rows, end = frames_to_rows(t.financials, t.balance_sheet, t.cashflow)
        except Exception as e:  # pragma: no cover
            raise SourceError(f"{symbol}: {e}") from e

        if not rows:  # pragma: no cover
            raise SourceError(f"{symbol}: no statement data returned")

        price = shares = None
        try:  # pragma: no cover - network path; spot quote is best-effort
            fi = t.fast_info
            price = float(fi["last_price"]) if fi.get("last_price") else None
            shares = float(fi["shares"]) if fi.get("shares") else None
        except Exception:
            pass
        if shares is None:  # pragma: no cover
            try:
                shares = float(t.info.get("sharesOutstanding") or 0) or None
            except Exception:
                pass

        return RawCompany(
            ticker=ticker, name=name, sector=sector, is_financial=is_financial,
            statement_end=end, rows=rows, price=price, shares_outstanding=shares,
            promoter_holding=[],  # not available via yfinance; Phase 1.5 = NSE shareholding pattern
            source=self.name,
        )
