# EEIP — Explainable Equity Intelligence Platform
## Master Architecture Document (v1.3)

> This is the **constitution** of the project. It is the single source of truth.
> Nothing in the codebase may violate it. It is not re-negotiated per session —
> it is revised deliberately, with a version bump, when we consciously change direction.
> Every implementation prompt begins with: *"Read this document. Do not violate it."*

---

## 0. One-line mission

Build the most comprehensive **explainable** equity research platform for Indian
(NIFTY 500) stocks that helps an investor discover, evaluate, monitor, and *understand*
businesses through transparent quantitative and qualitative analysis — never black-box
prediction.

The platform answers one question about every company:

> **"Does this company deserve an investor's attention today — and exactly why or why not?"**

---

## 1. Rule #1 — The Golden Rule (the whole product depends on this)

**Never show a number without its context, interpretation, limitations, and implication.**

This is not a UI preference. It is an architectural contract. Every metric the system
produces — from any engine — is emitted as the **same structured object**, never a raw float.
This single decision is what separates EEIP from "another stock screener."

### 1.1 The `MetricResult` contract (the keystone data structure)

Every engine emits a list of these. The frontend renders them uniformly. The scoring
layer aggregates their verdicts. Build this first; everything hangs off it.

```python
# backend/app/engines/base.py
from enum import Enum
from datetime import date
from pydantic import BaseModel

class Verdict(str, Enum):
    strong_positive = "strong_positive"
    positive        = "positive"
    neutral         = "neutral"
    caution         = "caution"
    negative        = "negative"
    insufficient    = "insufficient_data"   # honesty: no faking

class DataTier(int, Enum):
    T1 = 1   # fully available on free data
    T2 = 2   # available as a proxy / degraded
    T3 = 3   # requires paid or point-in-time data (deferred, never faked)

class MetricContext(BaseModel):
    sector_avg:       float | None = None
    company_hist_avg: float | None = None   # e.g. 5–10Y self-average
    percentile:       float | None = None   # rank within NIFTY 500 / sector

class MetricResult(BaseModel):
    key:            str            # "roe", "debt_to_equity"
    label:          str            # "Return on Equity"
    value:          float | str | None
    unit:           str            # "%", "x", "₹ Cr", ...
    context:        MetricContext
    interpretation: str            # plain-English "what this means"
    why_it_matters: str            # why an investor should care
    caveats:        str            # limitations / what could distort it
    verdict:        Verdict
    data_tier:      DataTier
    as_of:          date
    source:         str            # provenance, always shown
```

**Enforcement:** no engine is allowed to return a bare number. A test in
`tests/test_golden_rule.py` asserts every engine output is a `MetricResult` with
non-empty `interpretation`, `why_it_matters`, and `caveats`. CI fails otherwise.
This is the one rule we never let slip.

**Scalability of the Golden Rule (critical — this is what makes it survive 500 companies):**
interpretation text is **generated from rules, never hand-authored per stock.** ~40 metrics ×
500 companies = ~20,000 interpretations; hand-writing those is impossible and would leave the
Golden Rule working for 10 stocks and blank for 490. Instead, `explain/interpret.py` takes a
metric's `value` + `MetricContext` (sector avg, historical avg, percentile) and *composes* the
`verdict` and prose from threshold rules. You author the ROE rule **once** — value vs. sector,
vs. own history, driven-by-debt caveat — and it produces correct, contextual interpretation for
all 500 companies automatically. Rule authoring is per-metric; interpretation output is
per-company-per-metric and free. No engine writes interpretation strings inline; it calls
`interpret.py`.

### 1.2 The Four Questions (page-level law)

The Golden Rule governs every *metric*. This governs every *page*. Any screen in EEIP —
company page, engine panel, comparison view — must answer all four, in order:

1. **What is happening?** (the reading)
2. **Why is it happening?** (the driver)
3. **Why should I care?** (the investor implication)
4. **What should I monitor next?** (the forward action)

If a page cannot answer all four, it is not finished — it is redesigned. This is the
UI-level enforcement of the same "no number in isolation" principle.

---

## 2. Philosophy — what we do and do not build

**We DO build:** explainable research, company/business/financial/technical/risk/valuation
analysis, portfolio-fit, investment theses, monitoring.

**We DO NOT build:** price prediction, buy/sell signals, "guaranteed multibagger" scores,
hidden AI scores, or black-box ML. Every score decomposes into rules a human can audit.

**Honesty policy (non-negotiable):** when free data cannot support a metric, the system
returns `verdict = insufficient_data` and says so in plain English. It **never** fabricates
governance data, moat scores, or point-in-time history. A visibly honest gap is a strength;
mock data is the single fastest way to fail an interviewer's sniff test.

**Regulatory posture:** EEIP is a personal research/education tool. It shows *research
priority* and *analysis*, never "Buy X." It is not monetised and publishes no named-stock
"recommendations" as a service. (Revisit SEBI Research Analyst rules before any public
named-stock scoring — that framework was tightened recently; validate current rules at
that time, don't assume.)

---

## 2.5 Personas & the Research Journal

**Personas (design lens, not features):** beginner (needs education → served by the
interpretation fields), intermediate (valuation + comparison), advanced (factor/risk depth),
analyst (full financial intelligence), portfolio manager (portfolio-fit + monitoring), and
recruiter (architecture + rigor). Every design decision is checked against "which persona does
this serve, and does it break another?"

**Research Journal (differentiator — turns a viewer into a workspace):** every company page
lets the user save their own thesis, post-result notes, buy/reject reasons, and what changed
their mind over time. This is the feature almost no student project has, and it fits the
educational philosophy perfectly.
- **v1 scope:** single-user, local (a `journal_entries` table keyed to company + timestamp).
  No auth. This keeps scope flat.
- **v3:** multi-user accounts. Designed-for, not built now.

---

## 3. The engines, mapped to honest data tiers

The roadmap keeps **all 12** engines. Free data does not let us build them equally well,
so we build in feasibility-and-value order and mark each honestly. Tier 3 engines are
*designed into the architecture now but built only if a paid data source is later unlocked.*

| # | Engine | Data Tier | Notes |
|---|--------|-----------|-------|
| 1 | Company Intelligence | **T1** | Profile, sector, price/OHLCV, basic fundamentals |
| 2 | Financial Intelligence | **T1** | Growth, margins, ROE/ROCE, cash flow, leverage, trends |
| 3 | Valuation Intelligence | **T1** | P/E, P/B, EV/EBITDA, DCF, self-relative & peer-relative |
| 4 | Risk Intelligence | **T1** | Volatility, drawdown, beta, leverage risk, liquidity |
| 5 | Technical Intelligence | **T1** | Trend, momentum, MAs, RSI/MACD, volume — as *context*, not signals |
| 6 | Portfolio Intelligence | **T1** | Concentration, sector overlap, correlation, marginal fit |
| 7 | Industry Intelligence | **T2** | Sector aggregates from constituents; CAGR/market-size are proxies |
| 8 | Business Quality | **T2** | Consistency, capital efficiency, accruals quality proxies |
| 9 | Competitive Advantage (Moat) | **T2** | Rule-based proxies (margin stability, ROCE persistence); labelled as inference |
| 10 | Research Priority | **T1** | Transparent weighted aggregate of engines above |
| 11 | Investment Thesis | **T1/T2** | Auto bull/bear/catalysts/risks, generated *from* the engine outputs |
| 12 | Management & Governance | **T3** | Pledge/insider/RPT/auditor — deferred, not faked |
| 13 | Monitoring & Alerts | **T1/T2** | Change detection, watchlists, quarterly-result flags, staleness alerts |
| ★ | Conviction Timeline (feature) | **T3** | Needs point-in-time fundamentals — deferred, not faked |

**Two things that are deliberately NOT engines** (and why):
- **Explainability** is not an engine — it is the `MetricResult` contract (§1), enforced at
  emission by every engine. A separate "explainability engine" would let engines emit raw
  numbers and bolt generic explanations on afterward, which is the exact failure Rule #1
  prevents. Explainability is built *in*, not *on top*.
- **The Learning / educational layer** is not an engine — it is delivered through the
  `interpretation` and `why_it_matters` fields already present on every metric, plus a UI
  "explain this term" affordance. No separate analytical module.

---

## 4. Scoring methodology — Research Priority (0–100), fully transparent

`Research Priority` **replaces** any "multibagger score." It is a rules-based weighted
composite. No ML, no black box. Every sub-score is itself a decomposed set of
`MetricResult`s, so a user can drill from 92/100 down to the individual ROE reading that
contributed to it. The Golden Rule applies *fractally*.

**Default weights (v1 — tunable, stored in config, shown to the user):**

| Component | Weight | Tier fallback |
|-----------|-------:|---------------|
| Financial quality | 25% | — |
| Valuation | 20% | — |
| Business quality | 15% | proxy |
| Risk (inverse) | 15% | — |
| Industry | 10% | proxy |
| Technical (context) | 10% | — |
| Management & Governance | 5% | **defaults to *neutral* when T3 unavailable, and the UI states this explicitly** |

Rules: no component silently missing; if a Tier-3 input is unavailable, its weight is
shown as "neutral / excluded — data unavailable," and the total is renormalised **visibly**.
The score is never presented as precise; it is a *research-attention ranking*, and the UI
says so.

---

## 5. Technology stack

| Layer | Choice | Why |
|-------|--------|-----|
| Backend | **FastAPI + SQLAlchemy** | Reuses your GRID11 stack; async-friendly for 500-ticker ingestion |
| DB | **SQLite → Postgres/Supabase-ready** | Same pattern as MFRIP/GRID11; seed DB committed |
| Data | **yfinance (primary), NSE archives/bhavcopy, screener.in (supplementary)** | Free. See §7 honesty caveats |
| Cache | **Parquet snapshots + DB cache table** | 500 tickers on free APIs *will* rate-limit; caching is mandatory |
| Scheduler | **APScheduler** | Nightly refresh; staleness tracking (reuse MFRIP's NAV-freshness idea) |
| Frontend | **React + Vite + TypeScript + token CSS** (Tailwind optional later) | Signature verdict-spine system is cleaner as intentional tokens; amended v1.3 |
| Charts | **lightweight-charts (candles) + Recharts (fundamentals)** | Both free, professional |
| Testing | **pytest (backend), vitest + RTL (frontend)** | Target parity with MFRIP's rigor |

---

## 6. Folder structure (frozen — Cursor builds into this)

```
eeip/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app
│   │   ├── config.py               # weights, universe, source config
│   │   ├── db/
│   │   │   ├── models.py           # SQLAlchemy models
│   │   │   ├── session.py
│   │   │   └── schema.sql
│   │   ├── data/
│   │   │   ├── sources/            # yfinance / nse / screener adapters (one file each)
│   │   │   ├── ingestion.py        # orchestration
│   │   │   ├── cache.py            # parquet + DB cache, staleness flags
│   │   │   └── scheduler.py        # APScheduler nightly refresh
│   │   ├── engines/
│   │   │   ├── base.py             # BaseEngine, MetricResult, Verdict, DataTier
│   │   │   ├── company.py  financial.py  valuation.py  risk.py
│   │   │   ├── technical.py industry.py  business_quality.py  moat.py
│   │   │   ├── governance.py  portfolio.py  research_priority.py  thesis.py
│   │   ├── explain/interpret.py    # Golden Rule helper library (verdict + phrasing)
│   │   ├── api/routes/             # one router per engine + /company/{ticker}
│   │   └── schemas/                # Pydantic response models
│   └── tests/
│       ├── test_golden_rule.py     # enforces Rule #1 across all engines
│       └── test_<engine>.py
├── frontend/
│   └── src/{components,pages,lib,App.tsx}
├── data/                           # sqlite db, parquet cache (gitignored except seed)
├── docs/
│   ├── EEIP_MASTER_ARCHITECTURE.md # this file
│   └── EEIP_METHODOLOGY.md         # spins out of §4 as scoring rules grow
└── README.md
```

---

## 7. Data layer — the honest reality (read before Phase 1)

Free Indian-market data is the project's hardest constraint. Design accordingly:

- **yfinance** (`TICKER.NS`): reliable for OHLCV; **fundamentals are patchy** for Indian
  names — treat as best-effort, cross-check, and degrade gracefully.
- **NSE archives / bhavcopy**: official, free, good for prices and some corporate actions;
  scraping the live NSE site is fragile and periodically blocked — prefer archive files.
- **screener.in**: rich fundamentals but scraping is against ToS and structurally fragile.
  Use sparingly, cache hard, and be ready to lose it.
- **Point-in-time / governance data**: **not free.** These feed only Tier-3 engines, which
  stay deferred.

**Mandatory:** every ingested field carries a `source` and `as_of`; every `MetricResult`
surfaces staleness. **Validate live source availability at the start of Phase 1** — these
sources change, so do not assume today's behaviour holds.

---

## 8. Phase plan (each phase ends in something demoable + tested)

Explainability is **not** a phase — the Golden Rule is built into every engine from Phase 2 on.

| Phase | Deliverable | Interview-ready at end? |
|------:|-------------|:---:|
| **0** | This doc + repo scaffold + `MetricResult` + Golden-Rule test | — |
| **1** | Data layer: NIFTY 500 ingestion, cache, scheduler, DB schema, staleness | data pipeline story |
| **2** | Company Intelligence engine + `/company/{ticker}` API + first UI page | yes |
| **3** | Financial Intelligence engine | yes |
| **4** | Valuation engine (incl. transparent DCF) | yes |
| **5** | Risk engine | yes |
| **6** | Technical engine (context, not signals) | yes |
| **7** | Portfolio Intelligence | yes |
| **8** | Research Priority aggregator + full company dashboard | **strong demo** |
| **9** | Investment Thesis engine (bull/bear/catalysts/risks from engine outputs) | strong demo |
| **10** | Tier-2: Industry, Business Quality, Moat (labelled as inference) | yes |
| **11** | Monitoring & Alerts engine + Research Journal (single-user) + watchlists | flagship demo |
| **12** | UI/UX polish, explainability drill-downs, the Four-Questions pass on every page | flagship demo |
| **13** | Tier-3 (Governance, Conviction Timeline) — **only if paid data unlocked** | optional |

**Time reality:** at ~4 hrs/week with Cursor, Phases 0–8 (the genuinely impressive core)
land in roughly **5–7 months**; the full 12 is a **12-month** horizon. Every phase from 2
onward is independently demoable, so you can talk about EEIP in interviews from month ~2.

---

## 9. Engineering standards (inherited from MFRIP + GRID11)

- Each engine subclasses `BaseEngine` and implements `analyse(ticker) -> list[MetricResult]`.
- No engine reads a raw data source directly — it goes through the `data/` cache layer.
- Every engine ships with tests; Golden-Rule test must pass for all outputs.
- Config-driven weights and universe (no magic numbers in engine code).
- LaTeX/naming/UI: clean, professional, no AI-sounding filler text anywhere in the product.
- Seed SQLite committed so the app starts populated (MFRIP pattern).
- Commit discipline: one phase = one reviewable PR-sized change set.

---

## 10. What is explicitly out of scope for v1

Price prediction · buy/sell signals · any ML black box · real-money execution ·
paid-data engines (Governance, Conviction Timeline) · monetisation · mobile app.

---

---

## Changelog

- **v1.3** — Frontend styling amended from Tailwind to a hand-written design-token CSS system
  (verdict-spine signature). Deliberate, ratified change — not drift.
- **v1.2** — Made the Golden Rule's scalability explicit in §1.1: interpretation is *generated*
  from threshold rules via `interpret.py`, never hand-authored per stock (the ~20,000-interpretation
  trap). This is what lets the Golden Rule cover all of NIFTY 500.
- **v1.1** — Added §1.2 The Four Questions (page-level law); §2.5 Personas & Research Journal
  (single-user v1); Monitoring & Alerts as engine #13; explicit note that Explainability and
  the Learning layer are *not* engines. Rejected the 10-document split (docs spin out only when
  a section outgrows the constitution) and the free-data blind spot from the alternate draft.
- **v1.0** — Initial constitution.

*End of v1.2. Revise deliberately; bump the version; never let an implementation drift
silently past this document.*
