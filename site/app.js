const D = __DATA__;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
/* include rules.js */
/* include bones.js */
const VN = { strong_positive: "strong", positive: "sound", neutral: "ordinary", caution: "thin", negative: "broken", insufficient_data: "blank" };
const PRICE = [["pe", "Price for ₹1 of profit"], ["pb", "Price against net worth"], ["ev_ebitda", "Whole firm against operating cash profit"], ["ey_spread", "Earnings yield against a government bond"], ["dcf", "Price against future cash"]];
const NAME = { roe: "Return on equity", roce: "Return on all capital", debt_to_equity: "Debt to equity", interest_coverage: "Interest cover", op_margin: "Operating margin", net_margin: "Net margin", revenue_cagr: "Sales growth a year", pat_cagr: "Profit growth a year", cash_conversion: "Profit that became cash", fcf_trend: "Years with free cash", margin_stability: "Swing in the margin", promoter_holding: "Promoters' stake", earnings_consistency: "Years in profit", growth_stability: "Swing in sales growth", pe: "Price to earnings", pb: "Price to book", ev_ebitda: "EV to EBITDA", ey_spread: "Yield over the bond", dcf: "Model value against price" };
const YRS = ["fcf_trend", "earnings_consistency"], n1 = v => Math.abs(v) >= 100 ? pyFix(v, 0) : pyFix(v, 1);
const val = (k, v, short) => v == null ? (k === "interest_coverage" ? "no debt" : "none") : YRS.includes(k) ? `${v} of 5` : (v < 0 ? "−" : k === "ey_spread" || k === "dcf" ? "+" : "") + n1(Math.abs(v)) + ({ x: "x", pp: short ? "" : " pts" }[D.rules[k][1]] ?? "%");
const rupee = v => "₹" + Math.round(v).toLocaleString("en-IN");
const base = readAll(RAW); let cur = 3, sel = "debt_to_equity", knob = [1, 1, 1, 1], res = base[cur], me = RAW[cur];

function pen(cv) { const r = cv.getBoundingClientRect(), q = Math.min(2.5, devicePixelRatio || 1), w = r.width, h = r.height; cv.width = Math.round(w * q); cv.height = Math.round(h * q); const g = cv.getContext("2d"); g.setTransform(q, 0, 0, q, 0, 0); return [g, w, h] }
const run2 = new Map();
function develop(cv, fn) { // paint the new film off screen, then let it come up over the old one
  const r = cv.getBoundingClientRect(), q = Math.min(2, devicePixelRatio || 1), W = Math.round(r.width * q), H = Math.round(r.height * q); if (!W || !H) return;
  const n = document.createElement("canvas"); n.width = W; n.height = H; const c = n.getContext("2d"); c.setTransform(q, 0, 0, q, 0, 0); fn(c, r.width, r.height);
  let o = null; if (cv.width === W && cv.height === H) { o = document.createElement("canvas"); o.width = W; o.height = H; o.getContext("2d").drawImage(cv, 0, 0) } cv.width = W; cv.height = H; const g = cv.getContext("2d"); cancelAnimationFrame(run2.get(cv)); let t0;
  const step = t => { t0 ??= t; const u = still || !o ? 1 : clamp((t - t0) / 280, 0, 1); g.globalAlpha = 1; if (u < 1) g.drawImage(o, 0, 0); g.globalAlpha = u; g.drawImage(n, 0, 0); if (u < 1) run2.set(cv, requestAnimationFrame(step)) }; if (still || !o) step(0); else { g.drawImage(o, 0, 0); run2.set(cv, requestAnimationFrame(step)) }
}

// where each part sits on the full film: a ring for the pencil, a place for its note, and the arrow for a broken bone
const MARK = { promoter_holding: [[310, 104, 72, 88], [398, 62], [350, 62, 396, 34]], earnings_consistency: [[310, 214, 122, 36], [452, 186], [246, 206, 202, 168]], op_margin: [[250, 316, 62, 112], [14, 316], [220, 350, 204, 404]], net_margin: [[370, 316, 62, 112], [506, 316], [400, 350, 416, 404]], cash_conversion: [[310, 302, 92, 98], [506, 262], [274, 268, 236, 206]], fcf_trend: [[326, 340, 58, 62], [506, 356], [352, 356, 398, 428]], debt_to_equity: [[314, 440, 44, 84], [506, 440], [336, 432, 392, 446]], interest_coverage: [[310, 540, 114, 92], [506, 506], [392, 498, 440, 462]], roe: [[172, 368, 44, 186, .16], [14, 316], [172, 300, 122, 272]], roce: [[448, 368, 44, 186, -.16], [506, 316], [448, 300, 498, 272]], margin_stability: [[138, 588, 52, 64], [14, 690], [126, 600, 84, 646]], revenue_cagr: [[236, 740, 54, 200], [40, 760], [220, 664, 164, 640]], pat_cagr: [[384, 740, 54, 200], [476, 760], [400, 664, 456, 640]], growth_stability: [[310, 958, 98, 40], [436, 926], [230, 964, 176, 936]] };
function ring(g, x, y, a, b, t = 0) { const r = seeded(Math.round(x + y * 3)); g.beginPath(); for (let i = 0; i <= 66; i++) { const u = i / 60 * Math.PI * 2 - 2.3, w = 1 + .035 * Math.sin(u * 2.3 + x) + i / 66 * .05, X = Math.cos(u) * a * w, Y = Math.sin(u) * b * w; g[i ? "lineTo" : "moveTo"](x + X * Math.cos(t) - Y * Math.sin(t), y + X * Math.sin(t) + Y * Math.cos(t)) } g.stroke() }
function arrow(g, x1, y1, x2, y2, s = 9) { const a = Math.atan2(y1 - y2, x1 - x2); g.beginPath(); g.moveTo(x2, y2); g.quadraticCurveTo((x1 + x2) / 2 + (y1 - y2) * .12, (y1 + y2) / 2 - (x1 - x2) * .12, x1, y1); g.moveTo(x1 - Math.cos(a - .5) * s, y1 - Math.sin(a - .5) * s); g.lineTo(x1, y1); g.lineTo(x1 - Math.cos(a + .5) * s, y1 - Math.sin(a + .5) * s); g.stroke() }
function word(g, t, x, y, size, col, al = "left") { g.font = `400 ${size}px Pen`; g.textAlign = al; g.lineWidth = 5; g.lineJoin = "round"; g.strokeStyle = "rgba(4,12,18,.75)"; g.strokeText(t, x, y); g.fillStyle = col; g.fillText(t, x, y) }
function marks() {
  const [g, w, h] = pen($("#pA")), k = w / FULL[2], X = x => (x - FULL[0]) * k + w / 2, Y = y => (y - FULL[1]) * k + h / 2; g.lineCap = g.lineJoin = "round";
  g.fillStyle = "rgba(236,247,253,.92)"; g.font = "700 25px P"; g.textAlign = "left"; g.fillText("R", 15, 40); g.lineWidth = 2; g.strokeStyle = "rgba(236,247,253,.8)"; g.strokeRect(8.5, 17.5, 28, 30); g.font = "600 14px P"; me.n.split(/ (?=\S+$)/).forEach((t, i, a) => g.fillText(t, 12, h - 13 - (a.length - i) * 17)); g.font = "400 14px P"; g.fillText("31 Mar 2026", 12, h - 13);
  g.strokeStyle = "#ff5d48"; g.lineWidth = 2.6; PARTS.forEach(([p]) => { if (res[p].ver === "negative" && p !== sel) { const a = MARK[p][2]; arrow(g, X(a[0]), Y(a[1]), X(a[2]), Y(a[3]), 8) } });
  if (MARK[sel]) { const [r, t] = MARK[sel]; g.strokeStyle = "#ffd84a"; g.lineWidth = 2.8; ring(g, X(r[0]), Y(r[1]), r[2] * k, r[3] * k, r[4]); word(g, res[sel].ver === "insufficient_data" ? "blank" : val(sel, res[sel].v), X(t[0]), Y(t[1]), Math.max(27, w * .085), "#ffd84a") }
}

// the step wedge: five grades from dark to bright, with this company, its sector and its own past marked on it
const edges = k => { const t = D.bands[k].map(b => b[0]).filter(v => v != null).reverse(), lo = t[0] - (t[1] - t[0]) * 1.1, hi = t[3] + (t[3] - t[2]) * 1.1; const pos = !["pat_cagr", "revenue_cagr", "roe", "roce", "op_margin", "net_margin", "ey_spread"].includes(k); return [pos ? Math.max(0, lo) : lo, ...t, pos ? Math.max(0, hi) : hi] };
const toPos = (k, v) => { const e = edges(k), up = e[5] > e[0]; for (let i = 0; i < 5; i++) { const a = e[i], b = e[i + 1]; if (up ? v < b || i === 4 : v > b || i === 4) return clamp((i + (v - a) / (b - a)) / 5, .012, .988) } }, toVal = (k, u) => { const e = edges(k), i = Math.min(4, Math.floor(u * 5)); return e[i] + (e[i + 1] - e[i]) * (u * 5 - i) };
const TONE = ["#16232c", "#3a4d59", "#6d8594", "#adc3cf", "#eff9ff"], GR = ["poor", "weak", "fair", "good", "best"];
function wedge(g, w, y, k, m) {
  const x0 = 16, W = w - 32, H = 27; g.textAlign = "center"; g.lineWidth = 1;
  if (D.bands[k]) {
    TONE.forEach((c, i) => { g.fillStyle = c; g.fillRect(x0 + W * i / 5, y, W / 5 + .5, H); g.fillStyle = i > 2 ? "#0b1a24" : "#e6f2f8"; g.font = "600 14px P"; g.fillText(GR[i], x0 + W * (i + .5) / 5, y + 18) }); g.strokeStyle = "rgba(230,242,248,.5)"; g.strokeRect(x0 + .5, y + .5, W - 1, H - 1);
    const pin = (v, col, t, dy) => { const x = x0 + W * toPos(k, v); g.strokeStyle = g.fillStyle = col; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y + H); g.lineTo(x, y + H + dy - 11); g.stroke(); g.font = "400 14px P"; const tw = g.measureText(t).width; g.textAlign = "left"; g.fillText(t, clamp(x - tw / 2, 6, w - tw - 6), y + H + dy); g.textAlign = "center" };
    if (m.c.s != null) pin(m.c.s, "#8fd3ff", `sector ${val(k, m.c.s, 1)}`, 19); if (m.c.h != null) pin(m.c.h, "#ffab92", `own five years ${val(k, m.c.h, 1)}`, 38);
    if (m.v != null) { const x = x0 + W * toPos(k, m.v); g.fillStyle = "#ffd84a"; g.beginPath(); g.moveTo(x, y + 3); g.lineTo(x - 9, y - 12); g.lineTo(x + 9, y - 12); g.fill() }
  } else if (k === "promoter_holding") { [0, 30, 50, 100].slice(0, 3).forEach((a, i) => { const b = [30, 50, 100][i]; g.fillStyle = TONE[[0, 2, 4][i]]; g.fillRect(x0 + W * a / 100, y, W * (b - a) / 100 + .5, H); g.fillStyle = i > 1 ? "#0b1a24" : "#e6f2f8"; g.font = "600 14px P"; g.fillText(["low", "medium", "half or more"][i], x0 + W * (a + b) / 200, y + 18) }); const x = x0 + W * m.v / 100; g.fillStyle = "#ffd84a"; g.beginPath(); g.moveTo(x, y + 3); g.lineTo(x - 9, y - 12); g.lineTo(x + 9, y - 12); g.fill() }
  else { me.rows.slice(-5).forEach((r, i) => { const ok = k === "fcf_trend" ? r.ocf - r.capex > 0 : r.pat > 0, x = x0 + W * i / 5; g.fillStyle = ok ? TONE[4] : TONE[0]; g.fillRect(x, y, W / 5 - 3, H); g.strokeStyle = "rgba(230,242,248,.5)"; g.strokeRect(x + .5, y + .5, W / 5 - 4, H - 1); g.fillStyle = ok ? "#0b1a24" : "#e6f2f8"; g.font = "600 14px P"; g.fillText(ok ? "yes" : "no", x + W / 10 - 1, y + 18); g.fillStyle = "#cfe2ec"; g.font = "400 14px P"; g.fillText(r.fy, x + W / 10 - 1, y + H + 19) }) }
}
const NOTE = { promoter_holding: [342, 60], earnings_consistency: [256, 208], op_margin: [214, 318], net_margin: [404, 318], cash_conversion: [266, 300], fcf_trend: [342, 340], debt_to_equity: [334, 436], interest_coverage: [372, 508], roe: [184, 306], roce: [436, 306], margin_stability: [150, 596], revenue_cagr: [226, 664], pat_cagr: [394, 664], growth_stability: [250, 960] };
const viewB = (k, w, h) => { const [x, y, vw] = PART[k][2]; return [x, y + (vw * h / w) * .085, vw] };
function noteB() {
  const cv = $("#pB"); if (!cv.getBoundingClientRect().width) return; const [g, w, h] = pen(cv), m = res[sel], P = PART[sel]; g.lineCap = g.lineJoin = "round"; const v = viewB(sel, w, h), k = w / v[2], [tx, ty] = NOTE[sel], X = (tx - v[0]) * k + w / 2, Y = (ty - v[1]) * k + h / 2;
  const gr = g.createLinearGradient(0, h - 150, 0, h); gr.addColorStop(0, "rgba(3,9,14,0)"); gr.addColorStop(.45, "rgba(3,9,14,.82)"); gr.addColorStop(1, "rgba(3,9,14,.9)"); g.fillStyle = gr; g.fillRect(0, h - 150, w, 150); g.textAlign = "left"; g.font = "700 22px P"; const tw = g.measureText(P[1]).width; g.fillStyle = "rgba(4,12,18,.82)"; g.fillRect(8, 15, tw + 16, 33); g.fillStyle = "rgba(236,247,253,.96)"; g.fillText(P[1], 16, 39);
  const col = { negative: "#ff5d48", caution: "#ffb13d", insufficient_data: "#cfe2ec" }[m.ver] || "#ffd84a", big = Math.max(40, w * .15), lx = X > w / 2 ? w * .1 : w * .56, ly = clamp(Y - h * .17, 116, h - 230); g.strokeStyle = col; g.lineWidth = 3.2; if (m.ver !== "insufficient_data") { word(g, val(sel, m.v), lx, ly, big, col); g.strokeStyle = col; g.lineWidth = 3; arrow(g, X, Y, lx + (X > w / 2 ? w * .2 : w * .1), ly + 12, 12) } else word(g, "not on this film", 16, ly + 10, 38, col);
  wedge(g, w, h - 84, sel, m)
}

function clipboard() {
  const m = res[sel], P = PART[sel], U = { abs: "u1", sec: "u2", own: "u3" }; $("#clip").innerHTML = `<div class="pt"><b>${me.n}</b><span>Research priority ${Math.round(res.score)} of 100</span></div><h2>${P[1]}: ${NAME[sel].toLowerCase()}</h2><h3>${P[3][0].toUpperCase() + P[3].slice(1)}</h3><div class="num"><strong>${m.ver === "insufficient_data" ? "blank" : val(sel, m.v)}</strong><span class="v v-${m.ver}">${m.ver === "insufficient_data" ? "refused" : VN[m.ver]}</span></div><div class="more" tabindex="0"><p>${m.ps.map(([t, s]) => `<u class="${U[t]}">${s}</u>`).join(" ")}</p><p><b>Why it matters.</b> ${D.rules[sel][2]}</p><p><b>Doubt.</b> ${m.cav}</p></div><div class="nav"><button data-s="-1">Previous bone</button><button data-s="1">Next bone</button></div>`;
  $("#hint").innerHTML = `<b>${P[1]}</b> stands for ${NAME[sel].toLowerCase()}. Press any bone on the ${matchMedia("(max-width:860px)").matches ? "" : "left "}film.`
}
const thumbs = () => $$("#queue canvas").forEach((cv, i) => setTimeout(() => { const [g, w, h] = pen(cv); film(g, w, h, stateOf(i === cur ? res : base[i]), [MX, 470, 620], 0) }, still ? 0 : 40 * i));
let lastS = "";
function shoot(force) { // redraw the films only when a verdict has changed
  const S = stateOf(res), sig = cur + JSON.stringify(S); $("#fA").setAttribute("aria-label", `X-ray of ${me.n}. ` + PARTS.map(([k, n]) => `${n}: ${VN[res[k].ver]}`).join(", ")); $("#fB").setAttribute("aria-label", `Close-up: ${PART[sel][1]}, ${VN[res[sel].ver]}`);
  if (force || sig !== lastS) { develop($("#fA"), (c, w, h) => film(c, w, h, S, FULL)); if (sig !== lastS) { const cv = $$("#queue canvas")[cur]; if (cv) { const [g, w, h] = pen(cv); film(g, w, h, S, [MX, 470, 620], 0) } } }
  if (force || sig !== lastS || shoot.sel !== sel) develop($("#fB"), (c, w, h) => film(c, w, h, S, viewB(sel, w, h))); lastS = sig; shoot.sel = sel; marks(); noteB(); clipboard()
}
function rows() {
  $("#rname").textContent = me.n; const open = new Set($$(".r>button[aria-expanded=true]").map(b => b.dataset.k)), av = (k, c, w) => c[w] == null || k === "ey_spread" ? "" : val(k, c[w], 1), row = (k, pn) => { const m = res[k]; return `<div class="r"><button data-k="${k}" aria-expanded="${open.has(k)}"><span class="pn">${pn}</span><span class="nm">${NAME[k]}</span><span class="n">${m.ver === "insufficient_data" ? "" : val(k, m.v)}</span><span class="m">${av(k, m.c, "s")}</span><span class="m">${av(k, m.c, "h")}</span><span class="v v-${m.ver}">${VN[m.ver]}</span></button><div class="open"${open.has(k) ? "" : " hidden"}><p><b>The reading</b>${m.ps.map(p => p[1]).join(" ")}</p><p><b>Why it matters</b>${D.rules[k][2]}</p><p><b>Doubt</b>${m.cav}</p></div></div>` };
  $("#rows").innerHTML = `<div class="r h"><div><span>Bone</span><span>Measure</span><span>This company</span><span>Sector average</span><span>Own five years</span><span>Finding</span></div></div>` + PARTS.map(([k, n]) => row(k, n)).join("") + `<h3 class="grp">What the market charges for this body</h3>` + PRICE.map(([k, n]) => row(k, n)).join("")
}
const KN = [["Debt", 0, 3, r => rupee(r.debt) + " cr"], ["Operating profit", .3, 1.8, r => rupee(r.ebit) + " cr"], ["Cash from operations", 0, 2.5, r => rupee(r.ocf) + " cr"], ["Share price", .3, 2.5, (r, p) => rupee(p.price)]];
$("#knobs").innerHTML = KN.map(([n, a, b], i) => `<label class="rg">${n} <b></b><input type="range" min="${a}" max="${b}" step="0.01" data-i="${i}"></label>`).join("");
$("#queue").innerHTML = RAW.map((p, i) => `<button data-i="${i}"><canvas aria-hidden="true"></canvas><span style="margin:0"><b>${p.n}</b><span>${p.note}</span></span></button>`).join("");
function compute() { me = knob.every(v => v === 1) ? RAW[cur] : adjust(RAW[cur], knob); res = me === RAW[cur] ? base[cur] : readAll(RAW.map((p, i) => i === cur ? me : p))[cur] }
function knobs() {
  const l = me.rows.at(-1); $$("#knobs label").forEach((e, i) => { $("b", e).textContent = KN[i][3](l, me); $("input", e).value = knob[i] }); $("#reset").disabled = knob.every(v => v === 1);
  const ch = [...PARTS.map(([k, n]) => [k, n]), ...PRICE.map(([k]) => [k, NAME[k]])].filter(([k]) => res[k].ver !== base[cur][k].ver), a = Math.round(base[cur].score), b = Math.round(res.score);
  $("#chg").innerHTML = knob.every(v => v === 1) ? `Change this company's accounts and the film is taken again. Tax and interest follow by themselves.` : ch.length ? `<b>${ch.length} ${ch.length > 1 ? "findings" : "finding"} changed.</b> ${ch.slice(0, 4).map(([k, n]) => `${n}: ${VN[base[cur][k].ver]}, now ${VN[res[k].ver]}.`).join(" ")}${ch.length > 4 ? ` And ${ch.length - 4} more.` : ""} Score ${a}, now ${b}.` : `The numbers moved and no finding has changed yet. Score ${a}, now ${b}.`
}
function choose(i, keep) { cur = i; knob = [1, 1, 1, 1]; compute(); $$("#queue button").forEach((b, j) => b.setAttribute("aria-pressed", j === i)); { const q = $("#queue"), b = q.children[i]; if (q.scrollWidth > q.clientWidth + 4) q.scrollTo({ left: b.offsetLeft - 16, behavior: choose.n && !still ? "smooth" : "auto" }); choose.n = 1 } if (!keep) { const worst = PARTS.find(([k]) => res[k].ver === "negative"); sel = worst ? worst[0] : i === 6 ? "debt_to_equity" : "op_margin"; if (i === 0) sel = "debt_to_equity"; if (i === 1) sel = "cash_conversion"; if (i === 3) sel = "debt_to_equity" } knobs(); rows(); shoot() }
function pick(k) { sel = k; shoot() }

function partAt(x, y) { // body coordinates under the pointer
  const dx = x - MX, ell = (a, b, c, d) => ((x - a) / c) ** 2 + ((y - b) / d) ** 2 < 1, seg = (a, b, c, d) => { const t = clamp(((x - a) * (c - a) + (y - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1); return Math.hypot(x - a - t * (c - a), y - b - t * (d - b)) };
  if (ell(310, 102, 66, 82)) return "promoter_holding"; if (Math.abs(dx) < 19 && y > 176 && y < 500) return "debt_to_equity"; if (ell(332, 342, 46, 46)) return "fcf_trend"; if (y > 186 && y < 232 && Math.abs(dx) < 108) return "earnings_consistency";
  if (ell(262, 304, 34, 66) || ell(358, 280, 34, 52)) return "cash_conversion"; if (ell(310, 318, 108, 124)) return dx < 0 ? "op_margin" : "net_margin"; if (ell(140, 594, 46, 60) || ell(480, 594, 46, 60)) return "margin_stability";
  for (const s of [-1, 1]) if (Math.min(seg(MX + s * 114, 212, MX + s * 140, 388), seg(MX + s * 140, 388, MX + s * 168, 545)) < 26) return s < 0 ? "roe" : "roce";
  if (Math.abs(dx) < 112 && y > 460 && y < 622) return "interest_coverage"; if (y > 926 && Math.abs(dx) < 120) return "growth_stability"; if (y >= 600 && Math.abs(dx) < 118 && Math.abs(dx) > 26) return dx < 0 ? "revenue_cagr" : "pat_cagr"; return null
}
const fa = $(".film.a"), at = e => { const r = fa.getBoundingClientRect(), k = FULL[2] / r.width; return partAt((e.clientX - r.left - r.width / 2) * k + FULL[0], (e.clientY - r.top - r.height / 2) * k + FULL[1]) };
fa.addEventListener("click", e => { const k = at(e); if (k) { pick(k); if (matchMedia("(max-width:860px)").matches) zoom(true) } });
fa.addEventListener("pointermove", e => { if (e.pointerType === "touch") return; const k = at(e) || sel; $("#hint").innerHTML = `<b>${PART[k][1]}</b> stands for ${NAME[k].toLowerCase()}: ${val(k, res[k].v)}, ${VN[res[k].ver]}.` }); fa.addEventListener("pointerleave", () => clipboard());
const zb = document.createElement("button"); zb.className = "zoomb"; $(".strip").insertBefore(zb, $("#lamp")); const zoom = v => { $("#box").classList.toggle("zoom", v); zb.textContent = v ? "Whole body" : "Close-up"; zb.setAttribute("aria-pressed", v); shoot.sel = null; shoot(true) }; zb.textContent = "Close-up"; zb.addEventListener("click", () => zoom(!$("#box").classList.contains("zoom")));
$("#queue").addEventListener("click", e => { const b = e.target.closest("button"); if (b) choose(+b.dataset.i) });
$("#clip").addEventListener("click", e => { const b = e.target.closest("[data-s]"); if (!b) return; const i = PARTS.findIndex(p => p[0] === sel), d = b.dataset.s; pick(PARTS[(i + +d + PARTS.length) % PARTS.length][0]); $(`[data-s="${d}"]`).focus() });
$("#knobs").addEventListener("input", e => { knob[e.target.dataset.i] = +e.target.value; if (Math.abs(knob[e.target.dataset.i] - 1) < .025) knob[e.target.dataset.i] = 1; compute(); knobs(); shoot(); clearTimeout(rows.t); rows.t = setTimeout(rows, 180) });
$("#reset").addEventListener("click", () => { knob = [1, 1, 1, 1]; compute(); knobs(); rows(); shoot() });
$("#rows").addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; const o = b.getAttribute("aria-expanded") !== "true"; b.setAttribute("aria-expanded", o); b.nextElementSibling.hidden = !o });
const lamp = v => { $("#box").classList.toggle("off", !v); $("#box").classList.toggle("on", v); $("#lamp").setAttribute("aria-pressed", v) }; $("#lamp").addEventListener("click", () => lamp($("#box").classList.contains("off")));

// two questions
const MK = { roe: [16, 62, 15], debt_to_equity: [1.5, 30, 1.1], interest_coverage: [3.4, 50, 3], cash_conversion: [72, 18, 90], pe: [24, 40, 21] }, ROWS = ["excellent", "good", "adequate", "weak", "poor"], COLS = ["weak", "inline", "strong"]; let mk = "debt_to_equity", Q = [...MK[mk]];
$("#mk").innerHTML = Object.keys(MK).map(k => `<button data-k="${k}">${NAME[k]}</button>`).join("");
$("#grid").innerHTML = `<span></span><span class="t">Behind</span><span class="t">In line</span><span class="t">Ahead</span>` + ROWS.map(r => `<span>${{ excellent: "Excellent", good: "Good", adequate: "Fair", weak: "Weak", poor: "Poor" }[r]}</span>` + COLS.map(c => { const v = D.matrix[r + "|" + c], i = { strong_positive: 4, positive: 3, neutral: 2, caution: 1, negative: 0 }[v]; return `<div class="cell" data-c="${r}|${c}" style="background:${TONE[i]};color:${i > 2 ? "#0b1a24" : "#e6f2f8"}${i > 3 ? ";box-shadow:0 0 26px rgba(225,245,255,.45)" : ""}">${VN[v]}</div>` }).join("")).join("");
function question(set) {
  if (set) { $("#x1").value = toPos(mk, Q[0]) * 1000; $("#x2").value = Q[1]; $("#x3").value = toPos(mk, Q[2]) * 1000 } const v = Q[0], c = { p: LOW.has(mk) ? 100 - Q[1] : Q[1], h: Q[2], s: null }, g = absG(mk, v), [r] = relG(mk, v, c), ver = D.matrix[g + "|" + r];
  $("#q1").textContent = val(mk, v); $("#q2").textContent = `better than ${Q[1]}% of them`; $("#q3").textContent = val(mk, Q[2]); $$("#mk button").forEach(b => b.setAttribute("aria-pressed", b.dataset.k === mk)); $$(".cell").forEach(e => e.classList.toggle("on", e.dataset.c === g + "|" + r));
  $("#grid").setAttribute("aria-label", `Row ${g}, column ${{ weak: "behind", inline: "in line", strong: "ahead" }[r]}: ${VN[ver]}`); $("#says").innerHTML = parts(mk, v, c, g).map(([t, s]) => `<span class="${{ abs: "c1", sec: "c2", own: "c3" }[t]}">${s}</span>`).join(" ")
}
$("#mk").addEventListener("click", e => { const b = e.target.closest("button"); if (b) { mk = b.dataset.k; Q = [...MK[mk]]; question(true) } });
[["x1", 0], ["x2", 1], ["x3", 2]].forEach(([id, i]) => $("#" + id).addEventListener("input", e => { Q[i] = i === 1 ? +e.target.value : toVal(mk, clamp(e.target.value / 1000, 0, .9999)); question() }));

// blanks
const bank = base[6], SB = stateOf(bank), SZ = Object.fromEntries(Object.entries(SB).map(([k, s]) => [k, s[2] ? [.5, 1, 0] : s])); $("#sc").innerHTML = `<div><strong>${Math.round(bank.score)}</strong>Blanks left out. The score uses the ${bank.W} points that have evidence.</div><div><strong>${Math.round(bank.zero)}</strong>Blanks counted as zero. Same bank, same accounts.</div>`;
const VS = [MX, 500, 700], bankFilms = () => { [["#s1", SB], ["#s2", SZ]].forEach(([id, S]) => { const [g, w, h] = pen($(id)); film(g, w, h, S, [MX, 508, Math.max(640, 1010 * w / h)]); g.font = "700 20px P"; g.fillStyle = "rgba(236,247,253,.95)"; g.textAlign = id === "#s1" ? "left" : "right"; g.fillText(id === "#s1" ? "Left blank" : "Scored as zero", id === "#s1" ? 16 : w - 16, 34) }) };
const split = v => { v = clamp(v, 0, 100); $("#split").style.setProperty("--x", v + "%"); $("#bar").setAttribute("aria-valuenow", Math.round(v)); split.v = v }; split(58);
{ const s = $("#split"), mv = e => { const r = s.getBoundingClientRect(); split((e.clientX - r.left) / r.width * 100) }; s.addEventListener("pointerdown", e => { s.setPointerCapture(e.pointerId); split.on = 1; mv(e) }); s.addEventListener("pointermove", e => split.on && mv(e)); ["pointerup", "pointercancel"].forEach(t => s.addEventListener(t, () => split.on = 0)); $("#bar").addEventListener("keydown", e => { const d = { ArrowLeft: -4, ArrowRight: 4 }[e.key]; if (d) { e.preventDefault(); split(split.v + d) } }) }

// the machine
const FOUR = RAW.map((p, i) => [p, base[i].dcf]).filter(([, d]) => d.base).map(([p, d]) => ({ n: p.n, p, base: d.base, g: d.gr, net: p.rows.at(-1).debt - p.rows.at(-1).cash })); let wacc = C.wacc, tg = C.tg; const HUE = ["#142d28", "#7a1fa0", "#0b5fa5", "#b3341c"];
const gap = (f, w, t, g = f.g) => clamp(((dcfValue(f.base, g, w, t) - f.net) * 1e7 / f.p.shares / f.p.price - 1) * 100, -100, 400), needs = f => { let a = -.5, z = 3; for (let i = 0; i < 60; i++) { const m = (a + z) / 2; gap(f, wacc, tg, m) < 0 ? a = m : z = m } return a * 100 };
function machine() {
  $("#d1").value = wacc * 100; $("#d2").value = tg * 100; $("#w1").textContent = pyFix(wacc * 100, 1) + "%"; $("#w2").textContent = pyFix(tg * 100, 1) + "%"; const [g, w, h] = pen($("#dcf")), sm = w < 600, L = sm ? 56 : 62, R = sm ? 20 : 200, T = 16, B = 38, X = v => L + (v - 7) / 8 * (w - L - R), Y = v => T + (100 - v) / 200 * (h - T - B); g.lineJoin = "round";
  g.fillStyle = "rgba(255,255,255,.34)"; g.fillRect(L, Y(10), w - L - R, Y(-10) - Y(10)); g.font = "400 15px P"; [-100, -50, 0, 50, 100].forEach(v => { g.strokeStyle = v ? "rgba(20,45,40,.28)" : "#142d28"; g.lineWidth = v ? 1 : 2.4; g.beginPath(); g.moveTo(L, Y(v)); g.lineTo(w - R, Y(v)); g.stroke(); g.fillStyle = "#142d28"; g.textAlign = "right"; g.fillText((v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v) + "%", L - 8, Y(v) + 5) }); g.textAlign = "center"; for (let v = 7; v <= 15; v += sm ? 2 : 1) g.fillText(v + "%", X(v), h - 12);
  g.textAlign = "left"; g.font = "600 16px P"; g.fillText(sm ? "Worth more" : "The model says the shares are worth more than their price", L + 10, Y(100) + 20); g.fillText(sm ? "Worth less" : "The model says they are worth less", L + 10, Y(-100) - 12);
  const x = X(wacc * 100); g.strokeStyle = "#e2541f"; g.lineWidth = 3; g.beginPath(); g.moveTo(x, T); g.lineTo(x, h - B); g.stroke();
  const ends = FOUR.map((f, i) => { g.strokeStyle = HUE[i]; g.lineWidth = 3.4; g.beginPath(); let on = 0; for (let v = 7; v <= 15.001; v += .1) { if (v / 100 - tg < .012) continue; const y = gap(f, v / 100, tg); if (y > 100) { on = 0; continue } g[on ? "lineTo" : "moveTo"](X(v), Y(y)); on = 1 } g.stroke(); const y = gap(f, wacc, tg); if (wacc - tg >= .012 && y <= 100) { g.fillStyle = HUE[i]; g.beginPath(); g.arc(x, Y(y), 6.5, 0, 7); g.fill(); g.lineWidth = 2; g.strokeStyle = "#fff"; g.stroke() } return [Y(gap(f, .15, tg)), i] }).sort((a, b) => a[0] - b[0]);
  if (!sm) { let ly = -99; ends.forEach(([y, i]) => { ly = Math.max(y + 5, ly + 20); g.fillStyle = HUE[i]; g.font = "700 16px P"; g.textAlign = "left"; g.fillText(FOUR[i].n, w - R + 10, Math.min(ly, h - B + 8 - (ends.length - 1 - ends.findIndex(e => e[1] === i)) * 20)) }) }
  const bad = FOUR.filter(f => gap(f, wacc, tg) < -10).length, ok = wacc - tg >= .012;
  $("#need").innerHTML = FOUR.map((f, i) => `<div style="border-color:${HUE[i]}"><b>${f.n}</b><strong>${ok ? pyFix(needs(f), 0) + "%" : "–"}</strong>growth a year for five years to earn its price. The model allows ${pyFix(f.g * 100, 0)}%.</div>`).join("");
  $("#after").textContent = !ok ? "Growth for ever is now almost as high as the discount rate. The sum runs away, which is why the project refuses to start with these settings the wrong way round." : `At ${pyFix(wacc * 100, 1)}% the model calls ${["none", "one", "two", "three", "all"][bad]} of the four too expensive. ${bad === 4 ? "A verdict that never changes tells you about the setting, so this reading should not count until it has been tuned on real companies." : bad === 0 ? "Same companies, same cash. Only the dial moved." : "The order of the four hardly changes. The verdict does."} Monsoon Steel stays at the bottom because its cash is averaged over three years that include its worst ones.`
}
["d1", "d2"].forEach((id, i) => $("#" + id).addEventListener("input", e => { if (i) tg = e.target.value / 100; else wacc = e.target.value / 100; machine() }));

// second opinion
$("#ok").innerHTML = RAW.map((p, i) => `<button data-i="${i}">${p.n}</button>`).join("");
function opinion(i) {
  $$("#ok button").forEach((b, j) => b.setAttribute("aria-pressed", j === i)); const t = D.patients[i].thesis, lines = s => s.split(/(?<=\.) (?=[A-Z])/), li = s => { const m = s.match(/^(.*?) \((.*): (.*?)\)\.$/); return m ? `<li>${m[1]}<small>${m[2]}: ${m[3]}</small></li>` : `<li>${s}</li>` };
  $("#notes").innerHTML = [["For", t[0]], ["Against", t[1]], ["Watch", t[2] + " " + t[3]]].map(([h, s]) => `<div class="note"><h3>${h}</h3><ul>${lines(s).slice(0, 5).map(li).join("")}</ul></div>`).join("")
}
$("#ok").addEventListener("click", e => { const b = e.target.closest("button"); if (b) opinion(+b.dataset.i) });

// the page checks its own rules against the Python before anyone reads it
{ let bad = 0; D.patients.forEach((p, i) => D.keys.forEach(k => { const [v, ver, tx] = p.read[k], m = base[i][k]; if (m.ver !== ver || (v == null) !== (m.v == null) || (v != null && Math.abs(v - m.v) > .06) || m.ps.map(x => x[1]).join(" ") !== tx) bad++ })); D.cases.forEach(([i, a, ex]) => { const r = readAll(RAW.map((q, j) => j === i ? adjust(q, a) : q))[i]; D.keys.forEach((k, j) => { if (r[k].ver !== ex[j][1]) bad++ }) }); if (bad) console.error(bad + " readings differ from Python") }
function paint() { shoot(true); thumbs(); bankFilms(); machine() }
document.fonts.load("400 30px Pen").catch(() => { }); document.fonts.load("600 15px P").catch(() => { });
document.fonts.ready.then(() => { choose(3); question(true); opinion(0); lamp(true); paint() }); let rz, rw = innerWidth; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { if (Math.abs(innerWidth - rw) > 1 || innerWidth > 860) { rw = innerWidth; paint() } }, 160) });
