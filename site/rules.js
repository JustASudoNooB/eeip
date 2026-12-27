// JavaScript copy of the project's rules (backend/app/engines, app/data/context.py, app/explain/interpret.py).
// Checked against the Python on load: every reading, verdict and sentence of the seven patients, then 60 altered ones.
const LOW = new Set(D.lower), C = D.cfg, IND = ["roce", "debt_to_equity", "interest_coverage", "op_margin", "net_margin", "cash_conversion", "margin_stability", "ev_ebitda"];
const avg = a => a.reduce((s, v) => s + v, 0) / a.length, sd = a => { const m = avg(a); return Math.sqrt(avg(a.map(v => (v - m) ** 2))) };
const R0 = (x) => { const [fy, rev, ebit, pat, ocf, capex, eq, debt, int, ta, cl, cash, ebitda] = x; return { fy, rev, ebit, pat, ocf, capex, eq, debt, int, ta, cl, cash, ebitda } };
const cagr = v => { const w = v.length >= 6 ? v.slice(-6) : v.length >= 4 ? v.slice(-4) : null; if (!w || w[0] <= 0 || w.at(-1) <= 0) return null; return ((w.at(-1) / w[0]) ** (1 / (w.length - 1)) - 1) * 100 };

function rowVals(r) { const o = {}; o.roe = r.pat / r.eq * 100; o.roce = r.ebit / (r.ta - r.cl) * 100; o.debt_to_equity = r.debt / r.eq; if (r.int >= .5) o.interest_coverage = r.ebit / r.int; o.op_margin = r.ebit / r.rev * 100; o.net_margin = r.pat / r.rev * 100; return o }
function latest(p) {
  const l = p.rows.at(-1), o = rowVals(l), o3 = p.rows.slice(-3), P3 = o3.reduce((s, r) => s + r.pat, 0), O3 = o3.reduce((s, r) => s + r.ocf, 0);
  if (P3 > 0) o.cash_conversion = O3 / P3 * 100;
  o.margin_stability = sd(p.rows.slice(-5).map(r => r.ebit / r.rev * 100));
  const m = p.mcap = p.price * p.shares / 1e7;
  if (l.pat > 0) { o.pe = m / l.pat; o.earnings_yield = l.pat / m * 100 }
  if (l.eq > 0) o.pb = m / l.eq;
  if (l.ebitda > 0) { const ev = m + l.debt - l.cash; if (ev > 0) o.ev_ebitda = ev / l.ebitda }
  const a = cagr(p.rows.map(r => r.rev)), b = cagr(p.rows.map(r => r.pat)); if (a != null) o.revenue_cagr = a; if (b != null) o.pat_cagr = b;
  if (p.bank) IND.forEach(k => delete o[k]); return o
}
function hist(p) { const per = {}; p.rows.slice(-5).forEach(r => { for (const [k, v] of Object.entries(rowVals(r))) (per[k] ??= []).push(v) }); const o = {}; for (const k in per) if (per[k].length >= 3 && !(p.bank && IND.includes(k))) o[k] = avg(per[k]); return o }

const absG = (k, v) => { for (const [t, g] of D.bands[k]) { if (t == null) return g; if (LOW.has(k) ? v <= t : v >= t) return g } };
function relG(k, v, c) {
  const { p, h } = c, n = []; if (p == null && h == null) return ["inline", ["Sector and historical comparisons are unavailable for this metric."]];
  if (p == null) n.push("Sector comparison unavailable."); if (h == null) n.push("Company historical average unavailable.");
  const up = !LOW.has(k), S = up ? p != null && p >= 75 && (h == null || v >= h) : p != null && p <= 25 && (h == null || v <= h), W = up ? (p != null && p <= 25) || (h != null && v < .8 * h) : (p != null && p >= 75) || (h != null && v > 1.2 * h);
  return [S ? "strong" : W ? "weak" : "inline", n]
}
const f1 = v => { const s = pyFix(v, 1); return s.endsWith(".0") ? s.slice(0, -2) : s };
const pyFix = (v, d) => { const m = 10 ** d, x = v * m, r = Math.round(x); return ((Math.abs(x - Math.trunc(x)) === .5 ? 2 * Math.round(x / 2) : r) / m).toFixed(d).replace(/^-0(\.0*)?$/, "0$1") };
const SAY = { excellent: "is excellent in absolute terms.", good: "is healthy in absolute terms.", adequate: "is adequate but unremarkable.", weak: "is weak in absolute terms.", poor: "is a clear concern in absolute terms." };
function parts(k, v, c, g, trend) { // the sentence, in the three pieces the rules write
  const [label, u] = D.rules[k], up = !LOW.has(k), out = [["abs", `At ${f1(v)}${u}, ${label} ${SAY[g]}`]];
  if (c.p != null) { const q = up ? c.p : 100 - c.p, b = c.s != null ? ` (sector average ${f1(c.s)}${u})` : ""; out.push(["sec", q >= 75 ? `It ranks in the top quartile of its sector on this measure${b}.` : q <= 25 ? `It sits in the bottom quartile of its sector on this measure${b}.` : `It is broadly in line with sector peers${b}.`]) }
  if (c.h != null) { const ok = up ? v >= c.h : v <= c.h, a = `the company's own 5-year average of ${f1(c.h)}${u} — worth understanding why.`; out.push(["own", ok ? `The company is currently running better than its own 5-year average of ${f1(c.h)}${u}.` : up ? `This is below ${a}` : `This is worse than ${a}`]) }
  if (trend) out.push(["own", trend]); return out
}
const dcfValue = (base, g, w, tg, n = C.years) => { let pv = 0, f = base; for (let t = 1; t <= n; t++) { f *= 1 + g; pv += f / (1 + w) ** t } return pv + f * (1 + tg) / (w - tg) / (1 + w) ** n };
const BANK = "Standard industrial ratios are not meaningful for lenders, whose balance sheets are built on leverage by design. A dedicated financials rule-pack (NIM, GNPA, capital adequacy) is planned future work; this platform does not fake one.";

function readAll(list) { // every reading for every patient, against the others in the list
  const L = list.map(latest), pool = {}; list.forEach((p, i) => { for (const [k, v] of Object.entries(L[i])) (pool[p.s + k] ??= []).push(v) });
  return list.map((p, i) => {
    const mine = L[i], h = hist(p), l = p.rows.at(-1), out = {}, peers = list.filter(q => q.s === p.s).length;
    const ctx = k => { const a = pool[p.s + k], v = mine[k]; let P = null, S = null; if (v != null && a.length >= 3) { P = 100 * (a.filter(x => x < v).length + .5 * (a.filter(x => x === v).length - 1)) / (a.length - 1); S = avg(a) } return { p: P, s: S, h: h[k] ?? null } };
    const two = (k, v, cav = [], trend, over, ck = k) => { const c = ctx(ck), g = absG(k, v), [r, n] = relG(k, v, c), ps = over ? [["abs", over]] : parts(k, v, c, g, trend); out[k] = { k, v, c, g, r, ver: D.matrix[g + "|" + r], ps, cav: [D.rules[k][3], ...cav, ...n].join(" ") } };
    const own = (k, v, ver, text, cav = []) => out[k] = { k, v, c: ctx(k), g: null, r: null, ver, ps: [["abs", text]], cav: [D.rules[k][3], ...cav].join(" ") };
    const none = (k, why, cav = []) => own(k, null, "insufficient_data", why, cav);
    const inv = l.int < 1e-9, roe = l.pat / l.eq * 100, roce = l.ebit / (l.ta - l.cl) * 100, de = l.debt / l.eq, om = l.ebit / l.rev * 100, nm = l.pat / l.rev * 100, B = p.bank;
    const revs = p.rows.map(r => r.rev), pats = p.rows.map(r => r.pat), rc = cagr(revs), pc = cagr(pats), t3 = p.rows.slice(-3), P3 = t3.reduce((s, r) => s + r.pat, 0), O3 = t3.reduce((s, r) => s + r.ocf, 0), cc = P3 > 0 ? O3 / P3 * 100 : null;
    two("roe", roe, de > 1.2 && ["excellent", "good"].includes(absG("roe", roe)) ? [`This ROE is partly a product of leverage (D/E ${pyFix(de, 1)}x) — ROCE of ${pyFix(roce, 1)}% is the cleaner quality read.`] : []);
    B ? none("roce", BANK) : two("roce", roce);
    B ? none("debt_to_equity", BANK) : two("debt_to_equity", de);
    B ? none("interest_coverage", BANK) : inv ? own("interest_coverage", null, "strong_positive", "The company is effectively debt-free; interest coverage is not a constraint on the business.") : two("interest_coverage", l.ebit / l.int);
    const ms = p.rows.map(r => r.ebit / r.rev * 100), a = ms.at(-3), z = ms.at(-1), tr = Math.abs(z - a) > .1 * (Math.abs(h.op_margin ?? a) || 1) ? `The 3-year margin trend is ${z > a ? "improving" : "deteriorating"}.` : null;
    B ? none("op_margin", BANK) : two("op_margin", om, [], tr);
    two("net_margin", nm, nm > om ? ["Net margin exceeds operating margin — other income is contributing; core profitability is lower than the headline."] : []);
    two("revenue_cagr", rc, revs[0] < .7 * revs[1] ? ["Growth is measured off a depressed base year and likely overstates trend growth."] : []);
    if (pc == null) none("pat_cagr", "Earnings crossed zero over the measurement window; CAGR is not meaningful — inspect the trajectory directly.");
    else { const c = []; if (pc - rc > 10) c.push("Profit is growing much faster than revenue — margin expansion drives this and cannot compound forever."); if (cc != null && cc < 60 && ["excellent", "good"].includes(absG("pat_cagr", pc))) c.push("Strong reported profit growth with weak cash conversion is a classic earnings-quality warning — dig into receivables and working capital."); two("pat_cagr", pc, c) }
    B ? none("cash_conversion", BANK) : cc == null ? none("cash_conversion", "Cumulative 3-year profit is not positive, so cash conversion is not meaningful; inspect cash flows directly.") : two("cash_conversion", cc);
    const F = p.rows.slice(-5).map(r => r.ocf - r.capex), n = F.length, pos = F.filter(v => v > 0).length;
    if (pos >= n - 1) { const up = F.at(-1) > F[0] * 1.1; own("fcf_trend", pos, up ? "strong_positive" : "positive", `Free cash flow has been positive in ${pos} of the last ${n} years${up ? " and is rising." : " and broadly stable."}`) }
    else if (pos === n - 2) own("fcf_trend", pos, "neutral", `Free cash flow has been positive in ${pos} of the last ${n} years — an inconsistent record worth watching.`);
    else if (rc >= 7) own("fcf_trend", pos, "caution", "Free cash flow has been mostly negative while revenue grows — consistent with an investment phase, but the eventual returns on that spending are unproven.", ["Negative FCF during heavy capex is not automatically bad; it becomes a problem if growth or returns fail to follow."]);
    else own("fcf_trend", pos, "negative", "Free cash flow has been persistently negative without accompanying growth — the business is consuming cash.");
    B ? none("margin_stability", BANK) : two("margin_stability", sd(ms.slice(-5)));
    const lv = p.prom.at(-1); own("promoter_holding", lv, lv >= 50 ? "positive" : lv >= 30 ? "neutral" : "caution", `Promoters hold ${pyFix(lv, 1)}% of the company — ${lv >= 50 ? "a comfortable majority-style stake" : lv >= 30 ? "a moderate stake" : "a low stake"}.`);
    const L5 = pats.slice(-5), py = L5.filter(v => v > 0).length, gy = L5.slice(1).filter((v, j) => v > L5[j]).length, N = L5.length, ev = py === N && gy >= N - 2 ? "strong_positive" : py >= N - 1 && gy >= N - 2 ? "positive" : py >= N - 1 ? "neutral" : py >= N - 2 ? "caution" : "negative";
    own("earnings_consistency", py, ev, `Profitable in ${py} of the last ${N} years, with profit growing year-on-year in ${gy} of ${N - 1} transitions — ${/positive/.test(ev) ? "a consistent compounding record." : ev === "neutral" ? "a record with interruptions worth understanding." : "a patchy record that shifts the burden of proof onto the bull case."}`);
    two("growth_stability", sd(revs.slice(1).map((v, j) => (v / revs[j] - 1) * 100)));
    const cp = ctx("roce"), hr = h.roce, bar = 12; // two readings the page scores but draws together with others
    if (B) out.roce_persistence = { ver: "insufficient_data" }; else out.roce_persistence = { ver: roce >= bar && hr >= bar ? "strong_positive" : hr >= bar ? "caution" : roce >= bar ? "neutral" : "negative" };
    out.accruals_quality = { ver: out.cash_conversion.ver };
    const m = p.mcap;
    if (l.pat > 0) { two("pe", m / l.pat); const ey = l.pat / m * 100, s = ey - C.gsec; two("ey_spread", s, [], null, `The earnings yield is ${pyFix(ey, 1)}% against a configured 10-year G-sec yield of ${C.gsec.toFixed(1)}% — a spread of ${s >= 0 ? "+" : ""}${pyFix(s, 1)} percentage points. ${s > 0 ? "The equity currently out-yields the bond on trailing earnings." : "On trailing earnings alone, the bond currently yields more than this equity; the price embeds growth expectations."}`, "earnings_yield") }
    else { none("pe", "The company is loss-making (or profit is unavailable), so a price-to-earnings ratio is not meaningful."); none("ey_spread", "Earnings yield requires positive profit; the company is loss-making or profit is unavailable.") }
    two("pb", m / l.eq, B ? ["For a lender, P/B is the primary valuation lens; read it against ROE and asset quality."] : []);
    const EV = m + l.debt - l.cash;
    B ? none("ev_ebitda", BANK) : l.ebitda <= 0 ? none("ev_ebitda", "EBITDA is unavailable or non-positive, so EV/EBITDA is not meaningful.") : two("ev_ebitda", EV / l.ebitda);
    const f3 = t3.reduce((s, r) => s + r.ocf - r.capex, 0);
    if (B) none("dcf", BANK); else if (f3 <= 0) none("dcf", "A cash-flow-based valuation needs at least three years of positive average free cash flow; this company does not have that on free data — the model stays silent rather than guessing.");
    else {
      const base = f3 / 3, g = clamp((revs.at(-1) / revs[0]) ** (1 / (revs.length - 1)) - 1, C.floor, C.cap), eqv = dcfValue(base, g, C.wacc, C.tg) - l.debt + l.cash, ps = eqv * 1e7 / p.shares;
      const as = `Assumptions, stated in full: base FCF ₹${(+pyFix(base, 0)).toLocaleString("en-US")} Cr (3-year average), growth ${pyFix(g * 100, 1)}% for ${C.years} years (clamped revenue trend), WACC ${pyFix(C.wacc * 100, 0)}%, terminal growth ${pyFix(C.tg * 100, 0)}%.`;
      if (ps <= 0) own("dcf", null, "negative", "Under these assumptions, debt exceeds the estimated firm value — the model assigns the equity no positive value. " + as, [as]);
      else { const up = (ps - p.price) / p.price * 100, gr = D.mos.find(([t]) => t == null || up >= t)[1]; own("dcf", up, { excellent: "strong_positive", good: "positive", adequate: "neutral", weak: "caution", poor: "negative" }[gr], `The model estimates intrinsic value at ₹${(+pyFix(ps, 0)).toLocaleString("en-US")} per share against a market price of ₹${(+pyFix(p.price, 0)).toLocaleString("en-US")} — the estimate sits roughly ${pyFix(Math.abs(up), 0)}% ${up > 0 ? "above" : "below"} the price. ${as}`) }
      out.dcf.base = base; out.dcf.gr = g; out.dcf.worth = ps
    }
    // the research-priority score: verdict points averaged inside each engine, then weighted; missing readings are left out
    const pts = ks => ks.map(k => D.points[out[k].ver]).filter(v => v != null), cl = v => D.points[{ excellent: "positive", good: "positive", adequate: "neutral", weak: "caution", poor: "caution" }[v]];
    const sr = pool[p.s + "roe"], sg = pool[p.s + "revenue_cagr"], st = ["roe", "roce", "op_margin", "net_margin", "revenue_cagr", "pat_cagr"].map(k => ctx(k).p).filter(v => v != null), ra = st.filter(v => v > 50).length / st.length;
    const ind = []; if (sr.length >= 3) ind.push(cl(absG("roe", avg(sr)))); if (sg.length >= 3) ind.push(cl(absG("revenue_cagr", avg(sg)))); if (st.length >= 3) ind.push(D.points[ra >= .8 && st.length >= 4 ? "strong_positive" : ra >= .6 ? "positive" : ra >= .4 ? "neutral" : ra >= .2 ? "caution" : "negative"]); ind.push(50);
    const G = { financial: [D.keys.slice(0, 12), 12], valuation: [["pe", "pb", "ev_ebitda", "ey_spread", "dcf"], 5], business_quality: [["earnings_consistency", "roce_persistence", "accruals_quality", "growth_stability"], 4] };
    const comp = {}; for (const k in G) { const a = pts(G[k][0]); comp[k] = [a.length >= 3 ? avg(a) : null, a.length, G[k][1], a.reduce((s, v) => s + v, 0) / G[k][1]] } comp.industry = [ind.length >= 3 ? avg(ind) : null, ind.length, 4, ind.reduce((s, v) => s + v, 0) / 4];
    let W = 0, S = 0, Z = 0, ZW = 0; for (const k in comp) { const w = D.weights[k]; if (comp[k][0] != null) { W += w; S += w * comp[k][0] } Z += w * comp[k][3]; ZW += w }
    out.comp = comp; out.score = S / W; out.zero = Z / ZW; out.W = W; return out
  })
}
function adjust(p, [debt, ebit, cash, price]) { // the sliders: change the latest year, let interest and tax follow
  const q = { ...p, rows: p.rows.map(r => ({ ...r })) }, x = q.rows.at(-1), d0 = x.debt, e0 = x.ebit, rate = d0 ? x.int / d0 : .09;
  x.debt = d0 ? d0 * debt : Math.max(0, debt - 1) * x.eq; x.int = x.debt * rate; x.ebit = e0 * ebit; x.ebitda += x.ebit - e0; x.pat = (x.ebit - x.int) * .75; x.ta += x.debt - d0; q.rows.slice(-3).forEach(r => r.ocf *= cash); q.price *= price; return q
}
const RAW = D.patients.map(p => ({ ...p, rows: p.rows.map(R0) }));
