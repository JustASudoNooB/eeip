# EEIP — `interpret.py` Rule Specification
## Financial Intelligence Engine (Spec v1.0)

> Companion to `EEIP_MASTER_ARCHITECTURE.md` (v1.2). Implements §1.1's scalability
> mandate: **interpretation is generated from threshold rules, never hand-authored per
> stock.** This document defines the rules for every Financial-engine metric. Cursor
> implements exactly this; deviations require a spec revision, not silent improvisation.

---

## 1. Architecture of a rule

Every metric is registered as a `MetricRule`. `interpret.py` evaluates a rule against a
company's data + context and emits a fully-populated `MetricResult` (per constitution §1.1).

```python
# backend/app/explain/interpret.py — core shapes

@dataclass
class Band:
    upper: float | None        # None = +inf
    grade: str                 # "excellent" | "good" | "adequate" | "weak" | "poor"

@dataclass
class MetricRule:
    key: str                   # "roe"
    label: str                 # "Return on Equity"
    unit: str                  # "%"
    higher_is_better: bool
    absolute_bands: list[Band]         # axis 1
    applicable_sectors: str            # "all" | "ex_financials" | "financials_only"
    caveat_triggers: list[CaveatRule]  # conditional caveats (see §4)
    why_it_matters: str                # static per-metric education text
    limitations: str                   # static per-metric limitation text
```

### 1.1 The two-axis verdict (the core algorithm)

**Axis A — absolute grade:** where the value falls in `absolute_bands`.
**Axis B — relative grade:** position vs `MetricContext` —
- `sector_pctl`: percentile within the company's sector (NIFTY 500 constituents)
- `hist_delta`: value vs company's own 5Y average, in relative terms

Relative grade =
`strong` if sector_pctl ≥ 75 **and** value ≥ hist_avg;
`weak` if sector_pctl ≤ 25 **or** value < 0.8 × hist_avg (for higher-is-better);
`inline` otherwise. (Invert comparisons when `higher_is_better = False`.)

**Verdict matrix (Axis A × Axis B → constitution `Verdict`):**

| absolute ↓ / relative → | strong | inline | weak |
|---|---|---|---|
| excellent | strong_positive | strong_positive | positive |
| good | strong_positive | positive | neutral |
| adequate | positive | neutral | caution |
| weak | neutral | caution | negative |
| poor | caution | negative | negative |

**Missing-data law:** if the value itself is missing → `insufficient_data`, full stop.
If value exists but context is partial (e.g. no sector percentile), grade on the axes
available and *say so* in the caveat ("sector comparison unavailable"). Never guess.

### 1.2 Interpretation text composition

Interpretation is assembled from slot templates, one clause per axis, joined naturally:

```
[VALUE CLAUSE] + [SECTOR CLAUSE] + [HISTORY CLAUSE] + [TREND CLAUSE if 3Y+ series]
```

Template library per grade (illustrative — implementer may vary phrasing, not meaning):

- excellent: "At {value}{unit}, {label} is excellent in absolute terms."
- good: "…is healthy in absolute terms."
- adequate: "…is adequate but unremarkable."
- weak / poor: "…is weak / a clear concern."
- sector strong: "It ranks in the top quartile of its sector ({sector_pctl}th percentile, sector average {sector_avg}{unit})."
- sector weak: "It sits in the bottom quartile of its sector."
- history above: "The company is running above its own 5-year average of {hist_avg}{unit}."
- history below: "This is below the company's own 5-year average of {hist_avg}{unit} — worth understanding why."
- trend up/down (3Y slope sign, material = |Δ| > 10% of hist_avg): "The 3-year trend is improving/deteriorating."

**Rules for text:** plain English, no exclamation marks, no hype words ("massive",
"incredible"), no advice verbs ("buy", "avoid"). A beginner must be able to read it;
an analyst must not cringe at it.

---

## 2. Metric registry — the 12 Financial-engine metrics (v1)

All ratios computed from standardised statement fields in the DB (Phase 1 output), never
recomputed ad-hoc inside engines. TTM where available, else latest FY. All bands below are
**starting values** — stored in `config.py`, tunable, and shown to the user (constitution §4).

### M1 — Return on Equity (ROE)
- **Formula:** PAT / avg shareholders' equity. **Unit:** %. **Higher better.** Sectors: all.
- **Bands:** ≥20 excellent · 15–20 good · 10–15 adequate · 5–10 weak · <5 poor
- **Special:** negative equity → `insufficient_data`, caveat "negative net worth makes ROE meaningless; examine the balance sheet directly."
- **why_it_matters:** "ROE measures how efficiently the company turns shareholders' capital into profit — a core signal of business quality and capital allocation."
- **limitations:** "ROE can be inflated by leverage or one-off gains; it says nothing about the price you pay for that quality."

### M2 — Return on Capital Employed (ROCE)
- **Formula:** EBIT / (total assets − current liabilities). **Unit:** %. Sectors: **ex_financials** (capital-employed framing is not meaningful for lenders → `insufficient_data` with explanation).
- **Bands:** ≥20 excellent · 15–20 good · 10–15 adequate · 6–10 weak · <6 poor
- **why_it_matters:** "ROCE shows returns on *all* capital — debt and equity — so it can't be flattered by leverage the way ROE can."
- **limitations:** "Capital-light businesses naturally score high; compare within sector, not across."

### M3 — Debt-to-Equity
- **Formula:** total debt / shareholders' equity. **Unit:** x. **Lower better.** Sectors: **ex_financials** (leverage is a bank's business model, not a red flag → `insufficient_data` + explanation).
- **Bands (lower-better):** ≤0.3 excellent · 0.3–0.7 good · 0.7–1.2 adequate · 1.2–2.0 weak · >2.0 poor
- **Special:** negative equity → `insufficient_data` + solvency caveat.
- **why_it_matters:** "Leverage amplifies both returns and distress; high debt narrows a company's room for error in downturns or rate spikes."
- **limitations:** "Optimal leverage is sector-dependent (utilities and infra run structurally higher); book equity may understate real asset values."

### M4 — Interest Coverage
- **Formula:** EBIT / interest expense. **Unit:** x. **Higher better.** Sectors: ex_financials.
- **Bands:** ≥8 excellent · 5–8 good · 3–5 adequate · 1.5–3 weak · <1.5 poor
- **Special:** interest ≈ 0 (debt-free) → verdict `strong_positive`, interpretation "effectively debt-free; interest coverage is not a constraint." Do NOT divide by zero and do NOT return insufficient_data — debt-free is *information*.
- **why_it_matters:** "Shows how comfortably operating profit covers interest — the first line of defence against financial distress."
- **limitations:** "EBIT-based coverage ignores principal repayments and lease obligations."

### M5 — Operating (EBIT) Margin
- **Unit:** %. **Higher better.** Sectors: ex_financials. **Sector-relative axis is dominant** here: absolute bands are wide (≥25 excellent · 15–25 good · 8–15 adequate · 3–8 weak · <3 poor) but the verdict matrix naturally lets sector percentile drive the outcome — a 6% margin retailer can still grade well.
- **why_it_matters:** "Margins measure pricing power and cost discipline — the profitability of the core business before financing effects."
- **limitations:** "Margin *level* is sector-structural; margin *trend* and *stability* carry more signal than the raw number."

### M6 — Net Profit Margin
- Same structure as M5. Bands: ≥18 excellent · 12–18 good · 6–12 adequate · 2–6 weak · <2 poor.
- **limitations:** "Net margin absorbs one-offs, tax quirks and other income; reconcile with operating margin before concluding."

### M7 — Revenue CAGR (5Y, fallback 3Y with caveat)
- **Unit:** %. **Higher better.** Sectors: all.
- **Bands:** ≥18 excellent · 12–18 good · 7–12 adequate · 2–7 weak · <2 poor
- **Special:** base-year effect check — if start-year revenue is depressed >30% below its neighbours (e.g. FY21 COVID trough), append caveat "growth is measured off a depressed base and likely overstates trend growth."
- **why_it_matters:** "Sustained revenue growth is the raw material of long-term value; profit growth without revenue growth eventually exhausts itself."
- **limitations:** "CAGR hides volatility and acquisitions; check the year-by-year series."

### M8 — PAT CAGR (5Y, fallback 3Y with caveat)
- Bands: ≥20 excellent · 14–20 good · 8–14 adequate · 2–8 weak · <2 poor.
- **Special:** negative-to-positive or negative base → CAGR undefined → `insufficient_data` + "earnings crossed zero over the window; CAGR is not meaningful — inspect the trajectory directly."
- **Cross-caveat:** if PAT CAGR exceeds revenue CAGR by >10pp, append "profit is growing much faster than revenue — margin expansion drives this and cannot compound forever."

### M9 — Cash Conversion (OCF / PAT, 3Y cumulative)
- **Unit:** %. **Higher better.** Sectors: ex_financials.
- **Bands:** ≥100 excellent · 80–100 good · 60–80 adequate · 40–60 weak · <40 poor
- **why_it_matters:** "Profits are an opinion, cash is a fact: this checks whether reported earnings actually arrive as operating cash."
- **limitations:** "Working-capital cycles distort single years — hence the 3Y cumulative basis; capex intensity is a separate question (see FCF)."
- This metric doubles as the **accruals-quality proxy** feeding the Business Quality engine (T2) later — one computation, two consumers.

### M10 — Free Cash Flow trend (OCF − capex, 5Y)
- **Verdict from pattern, not bands:** 4–5 positive yrs & rising → strong_positive · 4–5 positive, flat → positive · 3 positive → neutral · mostly negative but capex-driven with revenue growth → caution + investment-phase caveat · persistently negative without growth → negative.
- **why_it_matters:** "FCF is what's left for shareholders after keeping the business running and growing — the ultimate source of dividends, buybacks and debt reduction."
- **limitations:** "Heavy-capex phases legitimately depress FCF; judge alongside growth and ROCE."

### M11 — Margin Stability (σ of operating margin, 5Y)
- **Unit:** pp (std dev). **Lower better.** Sectors: ex_financials.
- **Bands:** ≤1.5 excellent · 1.5–3 good · 3–5 adequate · 5–8 weak · >8 poor
- **why_it_matters:** "Stable margins signal durable pricing power and cost control; volatile margins signal commodity exposure or weak competitive position."
- **limitations:** "Stability isn't quality if margins are stably *low*; read jointly with margin level." → doubles as a **moat proxy** input (T2 engine) later.

### M12 — Promoter Holding Level & Trend *(free-data governance sliver)*
- **Source:** shareholding-pattern data where freely available; if unavailable → `insufficient_data` honestly (this is the T1-available fragment of the otherwise-T3 Governance engine; do not stretch it further).
- **Level bands:** ≥50 comfortable · 30–50 moderate · <30 low (descriptive grades, mapped to positive/neutral/caution).
- **Trend rule:** decline >3pp over 4 quarters → downgrade one verdict step + caveat "promoter stake has been reducing — investigate why before assuming the worst; reasons range from benign (fund-raising, regulatory) to concerning."
- **limitations:** "Holding level says nothing about pledging or quality of governance; full governance analysis requires data this platform does not currently have (Tier 3)."

---

## 3. Financial-sector variant (banks / NBFCs / insurers)

Sector classification from the universe table decides applicability. For financials, M2/M3/M4/M5/M9/M11 return `insufficient_data` with the honest explanation "standard industrial ratios are not meaningful for lenders." **v1 does not fake a bank engine.** A proper financials variant (NIM, GNPA/NNPA, CAR, credit cost) is a **named future rule-pack** — listed in the roadmap, not silently absent. ROE (M1), growth (M7/M8) and promoter holding (M12) still apply, giving banks partial coverage now, honestly labelled.

---

## 4. Caveat trigger rules (conditional — fire only when true)

| ID | Trigger | Appended caveat | Attaches to |
|----|---------|-----------------|-------------|
| C1 | ROE grade ≥ good **and** D/E > 1.2 | "This ROE is partly a product of leverage (D/E {de}x) — ROCE of {roce}% is the cleaner quality read." | M1 |
| C2 | net margin > operating margin | "Net margin exceeds operating margin — other income is contributing; core profitability is lower than the headline." | M6 |
| C3 | PAT CAGR − Rev CAGR > 10pp | (text in M8) | M8 |
| C4 | growth window shortened to 3Y | "Only 3 years of data available; treat trend conclusions as tentative." | M7, M8 |
| C5 | cash conversion < 60 **and** PAT CAGR grade ≥ good | "Strong reported profit growth with weak cash conversion is a classic earnings-quality warning — dig into receivables and working capital." | M9 |
| C6 | data staleness > 2 quarters | "Latest available statements are {n} quarters old; conclusions may be outdated." | all |

Static `limitations` (per-metric education) and dynamic caveats (C-rules) are **concatenated** into the single `caveats` field of `MetricResult` — the contract stays unchanged.

---

## 5. Test cases (these go into `tests/test_interpret_financial.py`)

1. **Happy path:** ROE 22%, sector avg 15%, hist avg 18%, D/E 0.4 → `strong_positive`, no C1, interpretation mentions top-quartile + above own history.
2. **Leverage caveat:** ROE 24%, D/E 1.8 → verdict per matrix **plus C1 fires** with both numbers interpolated.
3. **Bank exclusion:** HDFC Bank → M3 returns `insufficient_data` with lender explanation; M1 still computes.
4. **Debt-free:** zero interest expense → M4 `strong_positive`, no division error.
5. **Zero-crossing CAGR:** PAT −₹50 Cr → +₹200 Cr over 5Y → M8 `insufficient_data`, trajectory message.
6. **Negative equity:** → M1 and M3 `insufficient_data` with net-worth caveat.
7. **Base effect:** FY21-trough revenue base → C-caveat appended to M7.
8. **Partial context:** no sector percentile available → verdict computed from absolute + history axes only, caveat notes the missing comparison.
9. **Golden-rule sweep:** for a random sample of 25 NIFTY 500 tickers, every emitted `MetricResult` has non-empty `interpretation`, `why_it_matters`, `caveats`, a valid `Verdict`, and `source`/`as_of` set. (This is the constitution's `test_golden_rule.py` applied to this engine.)
10. **No advice-verbs sweep:** no interpretation string contains "buy", "sell", "avoid", or an exclamation mark (regex test — enforces the regulatory posture mechanically).

---

## 6. What this spec deliberately excludes

Valuation ratios (P/E, EV/EBITDA — Valuation engine, own spec) · risk metrics (Risk engine) ·
technical indicators · the bank/NBFC rule-pack (named future work) · any ML-generated text.
Interpretation here is **template + rules**, deterministic and auditable — that *is* the product.

---

*Spec v1.0. Thresholds are opinions encoded in config — tune them with evidence, never inline.*
