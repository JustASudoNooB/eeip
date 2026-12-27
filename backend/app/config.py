"""EEIP config — thresholds are opinions encoded here, never inline in engine code.

Bands are ordered check-lists: for higher-is-better, (threshold, grade) means
value >= threshold -> grade (checked top-down); for lower-is-better, value <= threshold.
Final tuple is the catch-all. Starting values from interpret spec v1.0 — tune with
evidence after the first NIFTY 500 sweep.
"""

UNIVERSE = "NIFTY500"

FINANCIAL_BANDS: dict[str, list[tuple[float | None, str]]] = {
    # higher is better
    "roe":              [(20, "excellent"), (15, "good"), (10, "adequate"), (5, "weak"), (None, "poor")],
    "roce":             [(20, "excellent"), (15, "good"), (10, "adequate"), (6, "weak"), (None, "poor")],
    "interest_coverage":[(8, "excellent"), (5, "good"), (3, "adequate"), (1.5, "weak"), (None, "poor")],
    "op_margin":        [(25, "excellent"), (15, "good"), (8, "adequate"), (3, "weak"), (None, "poor")],
    "net_margin":       [(18, "excellent"), (12, "good"), (6, "adequate"), (2, "weak"), (None, "poor")],
    "revenue_cagr":     [(18, "excellent"), (12, "good"), (7, "adequate"), (2, "weak"), (None, "poor")],
    "pat_cagr":         [(20, "excellent"), (14, "good"), (8, "adequate"), (2, "weak"), (None, "poor")],
    "cash_conversion":  [(100, "excellent"), (80, "good"), (60, "adequate"), (40, "weak"), (None, "poor")],
    # lower is better
    "debt_to_equity":   [(0.3, "excellent"), (0.7, "good"), (1.2, "adequate"), (2.0, "weak"), (None, "poor")],
    "margin_stability": [(1.5, "excellent"), (3.0, "good"), (5.0, "adequate"), (8.0, "weak"), (None, "poor")],
}

VALUATION_BANDS: dict[str, list[tuple[float | None, str]]] = {
    # lower is better (India-market starting priors; tune with evidence)
    "pe":        [(12, "excellent"), (20, "good"), (30, "adequate"), (45, "weak"), (None, "poor")],
    "pb":        [(1.5, "excellent"), (3.0, "good"), (5.0, "adequate"), (8.0, "weak"), (None, "poor")],
    "ev_ebitda": [(8, "excellent"), (12, "good"), (16, "adequate"), (22, "weak"), (None, "poor")],
    # higher is better: earnings-yield SPREAD over the configured 10Y G-sec, in pp
    "ey_spread": [(3, "excellent"), (1, "good"), (-1, "adequate"), (-3, "weak"), (None, "poor")],
}

BQ_BANDS: dict[str, list[tuple[float | None, str]]] = {
    # std dev of YoY revenue growth, pp — lower is steadier compounding
    "growth_stability": [(3, "excellent"), (6, "good"), (10, "adequate"), (15, "weak"), (None, "poor")],
}
BQ_ROCE_BAR = 12.0   # % — "high-return year" threshold for ROCE persistence

LOWER_IS_BETTER = {"debt_to_equity", "margin_stability", "pe", "pb", "ev_ebitda", "growth_stability"}

# --- Valuation engine parameters (all shown to the user; all caveated) ---
INDIA_10Y_GSEC = 7.0   # % — PLACEHOLDER: set from current RBI/CCIL data before live use
DCF_WACC = 0.12        # simplified India-equity discount rate; stated in every DCF output
DCF_TERMINAL_G = 0.04
DCF_YEARS = 5
DCF_GROWTH_CAP = 0.15  # growth input = clamp(revenue CAGR, floor, cap)
DCF_GROWTH_FLOOR = 0.04
assert DCF_WACC > DCF_TERMINAL_G, "DCF requires WACC > terminal growth"
# margin-of-safety verdict bands (upside %, higher better)
DCF_MOS_BANDS = [(30, "excellent"), (10, "good"), (-10, "adequate"), (-30, "weak"), (None, "poor")]

# M12 promoter holding (bespoke, level->verdict)
PROMOTER_COMFORT = 50.0
PROMOTER_MODERATE = 30.0
PROMOTER_DECLINE_PP = 3.0   # decline over 4 quarters that triggers downgrade

# Caveat trigger thresholds (spec §4)
C1_DE_THRESHOLD = 1.2       # leverage-inflated ROE
C3_GROWTH_GAP_PP = 10.0     # PAT CAGR exceeding revenue CAGR
C5_CONVERSION_FLOOR = 60.0  # weak cash conversion vs strong profit growth
C6_STALENESS_QUARTERS = 2
BASE_EFFECT_DEPRESSION = 0.70  # start-year < 70% of neighbour -> depressed base


# --- Research Priority (constitution §4) — transparent weighted composite ---
# Weights are POLICY, shown to the user. Components without a built engine or
# sufficient data are excluded and the total renormalises VISIBLY (never silently).
RP_WEIGHTS = {
    "financial": 25,
    "valuation": 20,
    "business_quality": 15,   # engine planned (Tier-2, constitution phase 10)
    "risk": 15,               # engine gated on price-history validation (phase 5)
    "industry": 10,           # engine planned (Tier-2, phase 10)
    "technical": 10,          # engine gated on price-history validation (phase 6)
    "governance": 5,          # Tier-3 data; deferred, never faked
}
RP_VERDICT_POINTS = {
    "strong_positive": 100, "positive": 75, "neutral": 50,
    "caution": 25, "negative": 0,           # insufficient_data -> excluded, not zeroed
}
RP_MIN_METRICS = 3            # a component needs >=3 scored metrics to count
RP_MIN_ACTIVE_WEIGHT = 20     # below this, the headline itself is insufficient
RP_BANDS = [(80, "strong_positive"), (65, "positive"), (45, "neutral"),
            (30, "caution"), (None, "negative")]
