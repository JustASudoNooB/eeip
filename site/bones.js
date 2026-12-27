// Draws one film. Every part of the body stands for one reading; its verdict sets how dense the bone is and whether it is broken.
const BW = 620, BH = 1000, MX = 310;
const LOOK = { strong_positive: [1, 0], positive: [.88, 0], neutral: [.66, 0], caution: [.52, .4], negative: [.5, 1], insufficient_data: [0, 0] };
const PARTS = [ // reading, part, centre and width of the close-up, why this part
  ["promoter_holding", "Skull", [310, 108, 190], "who is in charge"], ["earnings_consistency", "Shoulders", [310, 226, 262], "profit in bad years too"],
  ["op_margin", "Right ribs", [252, 312, 200], "profit on each sale"], ["net_margin", "Left ribs", [368, 312, 200], "what is left after everyone is paid"],
  ["cash_conversion", "Lungs", [310, 300, 236], "profit that turns up as cash"], ["fcf_trend", "Heart", [322, 322, 190], "cash left over each year"],
  ["debt_to_equity", "Spine", [310, 420, 210], "the load it carries"], ["interest_coverage", "Pelvis", [310, 540, 250], "whether profit covers the interest"],
  ["roe", "Right arm", [174, 350, 270], "what it lifts with the owners' money"], ["roce", "Left arm", [446, 350, 270], "what it lifts with all the money"],
  ["margin_stability", "Hands", [158, 584, 170], "how steady the margin is"], ["revenue_cagr", "Right leg", [238, 700, 330], "how fast sales grow"],
  ["pat_cagr", "Left leg", [382, 700, 330], "how fast profit grows"], ["growth_stability", "Feet", [310, 956, 196], "whether growth comes evenly"]];
const PART = Object.fromEntries(PARTS.map(p => [p[0], p]));
const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 };
const ink = a => `rgba(206,232,248,${Math.max(0, a).toFixed(3)})`;
const cubic = (a, b, c, d, n = 40) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, u = 1 - t; return [u * u * u * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t * t * t * d[0], u * u * u * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t * t * t * d[1]] });
const line = (a, b, n = 36, bow = 0) => cubic(a, [a[0] + (b[0] - a[0]) / 3 + bow, a[1] + (b[1] - a[1]) / 3], [a[0] + 2 * (b[0] - a[0]) / 3 + bow, a[1] + 2 * (b[1] - a[1]) / 3], b, n);
const flare = (a, m, b, r = .15) => t => m + (a - m) * Math.exp(-((t / r) ** 2) * 1.1) + (b - m) * Math.exp(-(((1 - t) / r) ** 2) * 1.1);

const lens = new WeakMap(), run = P => { let a = lens.get(P); if (!a) { a = [0]; for (let i = 1; i < P.length; i++) a.push(a[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); lens.set(P, a) } return a };
const dense = (P, step = 1.1) => { const a = run(P), T = a.at(-1), n = Math.max(6, Math.round(T / step)), E = Math.min(.22, 9 / T), out = []; let j = 1; for (let i = 0; i <= n; i++) { let u = i / n; const s = T * u; while (j < a.length - 1 && a[j] < s) j++; const f = (s - a[j - 1]) / (a[j] - a[j - 1] || 1), p = P[j - 1], q = P[j]; out.push([p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]) } return out };
function side(P, w, i) { const n = P.length - 1, p = P[i], q = P[Math.min(n, i + 1)], o = P[Math.max(0, i - 1)], dx = q[0] - o[0], dy = q[1] - o[1], m = Math.hypot(dx, dy) || 1, a = run(P), T = a[n], w0 = w(i / n), r = Math.min(w0 * .8, T * .4), z = Math.min(a[i], T - a[i]), h = w0 * (z >= r ? 1 : Math.sqrt(Math.max(.01, 1 - (1 - z / r) ** 2))); return [[p[0] - dy / m * h, p[1] + dx / m * h], [p[0] + dy / m * h, p[1] - dx / m * h], [dx / m, dy / m]] }
function ribbon(P, w, i0, i1, zig, atEnd) { // outline of the centre line between two points; zig is the broken edge
  const L = [], R = []; for (let i = i0; i <= i1; i++) { const [l, r] = side(P, w, i); L.push(l); R.push(r) }
  const cut = i => { const [l, r, d] = side(P, w, i); return zig.map(([f, z]) => [l[0] + (r[0] - l[0]) * f + d[0] * z, l[1] + (r[1] - l[1]) * f + d[1] * z]) };
  if (!zig) return [...L, ...R.reverse()]; return atEnd ? [...L, ...cut(i1), ...R.reverse()] : [...L, ...R.reverse(), ...cut(i0).reverse()]
}
const poly = (c, p) => { c.beginPath(); p.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.closePath() };

function lay(c, p, d, o = {}) { // one piece of bone: marrow, a bright cortex inside the edge, a soft halo
  const { fill = .27, edge = .62, thick = 5 } = o; poly(c, p); c.fillStyle = ink(fill * d); c.fill();
  c.lineJoin = "round";
  c.save(); c.clip(); [[2.3, .2], [1.6, .24], [1, .3], [.5, .22]].forEach(([k, a]) => { c.lineWidth = thick * k; c.strokeStyle = ink(edge * a * d); c.stroke() }); c.restore()
}
function holes(c, P, w, cr, rnd, n = 16) { // thin bone: small gaps in the marrow
  c.save(); c.globalCompositeOperation = "destination-out"; for (let i = 0; i < n; i++) { const t = .1 + .8 * rnd(), j = Math.round(t * (P.length - 1)), [l, r] = side(P, w, j), f = .22 + .56 * rnd(); c.fillStyle = `rgba(0,0,0,${.5 * Math.min(1, cr * 1.6)})`; c.beginPath(); c.ellipse(l[0] + (r[0] - l[0]) * f, l[1] + (r[1] - l[1]) * f, 1 + 2.6 * rnd(), 1.2 + 3.4 * rnd(), rnd() * 3, 0, 7); c.fill() } c.restore()
}
function bone(c, P, w, [d, cr, gone], o = {}) {
  P = dense(P);
  if (gone > .02) { c.save(); c.setLineDash([3.5, 4.5]); c.lineWidth = 1.3; c.strokeStyle = ink(.5 * gone); poly(c, ribbon(P, w, 0, P.length - 1)); c.stroke(); c.restore() }
  if (d < .02) return; const n = P.length - 1;
  if (cr < .03 || o.whole) { lay(c, ribbon(P, w, 0, n), d, o); return }
  const rnd = seeded(o.seed || 7), k = Math.round((o.at || .5) * n), hw = w(k / n), z = [0, .2, .38, .55, .74, 1].map((f, i) => [f, (i % 2 ? 1 : -1) * hw * (.32 + .5 * rnd()) + (f - .5) * hw * 1.3]);
  const q = clamp((cr - .4) / .6, 0, 1), [, , dir] = side(P, w, k), p = P[k]; lay(c, ribbon(P, w, 0, k, z, true), d, o);
  c.save(); const g = 1.1 * Math.min(1, cr / .4) + 3.6 * q; c.translate(p[0] + dir[0] * g - dir[1] * hw * .85 * q * (o.dir || 1), p[1] + dir[1] * g + dir[0] * hw * .85 * q * (o.dir || 1)); c.rotate((o.turn ?? .13) * q * (o.dir || 1)); c.translate(-p[0], -p[1]); lay(c, ribbon(P, w, k, n, z, false), d, o); if (o.with) o.with(); c.restore();
  if (q > .3) for (let i = 0; i < 3; i++) { const a = rnd() * 6, r = hw * (.9 + .8 * rnd()); lay(c, [0, 1, 2, 3].map(j => [p[0] + Math.cos(a) * r + Math.cos(a + j * 1.7) * hw * .2, p[1] + Math.sin(a) * r + Math.sin(a + j * 1.7) * hw * .26]), d * q, { halo: 0, thick: 2 }) }
  if (!o.solid) holes(c, P, w, cr, rnd)
}
const ball = (c, x, y, r, d, q = 1) => { glow(c, x, y, r, .2 * d); c.beginPath(); c.ellipse(x, y, r, r * q, 0, 0, 7); c.fillStyle = ink(.13 * d); c.fill(); c.lineWidth = 3.4; c.strokeStyle = ink(.16 * d); c.stroke(); c.lineWidth = 1.5; c.strokeStyle = ink(.26 * d); c.stroke() };
const glow = (c, x, y, r, a) => { const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, ink(a)); g.addColorStop(.55, ink(a * .55)); g.addColorStop(1, ink(0)); c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill() };
const curve = (c, s) => { c.beginPath(); const t = s.split(" "); let i = 0; while (i < t.length) { const m = t[i++], n = { M: 2, L: 2, C: 6, Q: 4, Z: 0 }[m], v = t.slice(i, i + n).map(Number); i += n; ({ M: () => c.moveTo(...v), L: () => c.lineTo(...v), C: () => c.bezierCurveTo(...v), Q: () => c.quadraticCurveTo(...v), Z: () => c.closePath() })[m]() } };
function shape(c, s, d, gone, o = {}) { const { fill = .2, edge = .6, thick = 5 } = o; curve(c, s); if (gone > .02) { c.save(); c.setLineDash([3.5, 4.5]); c.lineWidth = 1.3; c.strokeStyle = ink(.5 * gone); c.stroke(); c.restore() } if (d < .02) return; c.fillStyle = ink(fill * d); c.fill(); c.save(); c.clip(); [[2.4, .18], [1.7, .22], [1, .28], [.5, .2]].forEach(([k, a]) => { c.lineWidth = thick * k; c.strokeStyle = ink(edge * a * d); c.stroke() }); c.restore() }
function crackLine(c, pts, cr) { c.save(); c.globalCompositeOperation = "destination-out"; c.lineJoin = "miter"; c.lineWidth = 1.1 + 1.7 * cr; c.strokeStyle = `rgba(0,0,0,${Math.min(1, .35 + cr)})`; c.beginPath(); pts.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.stroke(); c.restore() }

function ribPath(i, s) { const y = 215 + i * 15.4, W = [44, 62, 74, 82, 88, 92, 95, 96, 95, 91, 82, 54][i], yl = y + [20, 27, 32, 36, 40, 44, 47, 50, 50, 46, 34, 20][i]; return { back: cubic([MX + s * 15, y], [MX + s * W * .5, y - 13], [MX + s * W * 1.05, y + 2], [MX + s * W, yl], 34), front: i < 10 ? cubic([MX + s * W, yl], [MX + s * W * .97, yl + 20], [MX + s * W * .82, yl + 34], [MX + s * (28 + Math.max(0, i - 5) * 9), yl + 34 - i * 1.6], 28) : null } }
const spineAt = (y, st) => { const [, cr] = st, q = clamp((cr - .2) / .8, 0, 1), u = clamp((y - 330) / 170, 0, 1); return MX + Math.sin(u * Math.PI) * 13 * q };

function drawBones(c, S) {
  const st = k => S[k], both = f => { f(-1); f(1) }; c.save(); c.globalCompositeOperation = "lighter"; c.lineCap = "round";
  // legs and feet
  [["revenue_cagr", -1], ["pat_cagr", 1]].forEach(([k, s]) => {
    const v = st(k), [d, cr, g] = v, X = a => MX + s * a, br = cr >= .4 ? [d, cr, g] : v;
    const shin = () => { bone(c, line([X(62), 763], [X(55), 930], 40, s * -2), flare(17, 7, 9.5, .16), v, { whole: 1 }); bone(c, line([X(80), 772], [X(69), 938], 36, s * 3), flare(6, 3, 5.4, .1), v, { whole: 1, thick: 3, fill: .18 }) };
    if (d > .02) ball(c, X(62), 556, 15, d); else { c.save(); c.setLineDash([3.5, 4.5]); c.beginPath(); c.arc(X(61), 555, 15, 0, 7); c.lineWidth = 1.3; c.strokeStyle = ink(.5 * g); c.stroke(); c.restore() }
    if (d > .02) { c.beginPath(); c.moveTo(X(72), 545); c.quadraticCurveTo(X(80), 556, X(91), 558); c.lineTo(X(87), 584); c.quadraticCurveTo(X(78), 578, X(66), 570); c.closePath(); c.fillStyle = ink(.24 * d); c.fill(); [[72, 545, 80, 556, 90, 558], [66, 570, 78, 578, 87, 585]].forEach(([a, b, e, f, h, i]) => { c.beginPath(); c.moveTo(X(a), b); c.quadraticCurveTo(X(e), f, X(h), i); c.lineWidth = 3; c.strokeStyle = ink(.3 * d); c.stroke() }) }
    bone(c, line([X(97), 564], [X(64), 752], 48, s * 3), flare(12, 9.4, 17, .11), br, { at: .5, seed: 11 + s, dir: s, turn: .1, with: null });
    if (d > .02) { ball(c, X(54), 747, 10.5, d * .7, .8); ball(c, X(74), 747, 10.5, d * .7, .8); c.beginPath(); c.ellipse(X(64), 733, 10, 11, 0, 0, 7); c.fillStyle = ink(.12 * d); c.fill() } shin();
  });
  const fe = st("growth_stability"); both(s => foot(c, s, fe));
  // pelvis
  const [pd, pc, pg] = st("interest_coverage"); both(s => {
    c.save(); c.translate(MX, 0); c.scale(s, 1); const q = clamp((pc - .4) / .6, 0, 1); if (s > 0 && q) { c.translate(9 * q, 7 * q); c.rotate(.05 * q) }
    shape(c, "M 18 505 C 28 482 56 462 86 470 C 107 479 105 507 94 527 C 88 538 87 546 85 553 C 85 575 78 590 70 604 C 64 620 47 622 38 613 C 28 606 16 603 5 605 L 5 578 C 18 572 30 571 40 561 C 41 545 32 533 23 522 Z", pd, pg, { fill: .19, thick: 6 });
    if (pd > .02) { c.save(); c.globalCompositeOperation = "destination-out"; c.fillStyle = "rgba(0,0,0,.8)"; c.beginPath(); c.ellipse(38, 590, 15, 10, .3, 0, 7); c.fill(); c.restore(); c.lineWidth = 4; c.strokeStyle = ink(.12 * pd); c.beginPath(); c.ellipse(38, 590, 16, 11, .3, 0, 7); c.stroke(); c.lineWidth = 1.6; c.strokeStyle = ink(.24 * pd); c.stroke(); c.lineWidth = 3; c.strokeStyle = ink(.26 * pd); c.beginPath(); c.arc(62, 556, 18.5, 3.4, 6.5); c.stroke(); glow(c, 58, 498, 34, .09 * pd); c.lineWidth = 4; c.strokeStyle = ink(.14 * pd); c.beginPath(); c.moveTo(22, 512); c.quadraticCurveTo(42, 540, 40, 562); c.stroke() }
    if (pc > .03 && s > 0) { crackLine(c, [[100, 492], [84, 498], [86, 506], [66, 510], [68, 519], [44, 524], [30, 538]], pc); if (q) crackLine(c, [[14, 570], [20, 582], [16, 588], [24, 606]], pc) } else if (pc > .5) crackLine(c, [[12, 574], [18, 586], [14, 592], [20, 608]], pc * .8); c.restore()
  });
  shape(c, `M ${MX - 23} 502 L ${MX + 23} 502 C ${MX + 20} 530 ${MX + 12} 552 ${MX + 5} 572 L ${MX - 5} 572 C ${MX - 12} 552 ${MX - 20} 530 ${MX - 23} 502 Z`, pd * .9, pg, { fill: .17 }); if (pd > .02) { c.save(); c.globalCompositeOperation = "destination-out"; c.fillStyle = "rgba(0,0,0,.6)"; [514, 527, 539, 550].forEach((y, i) => both(s => { c.beginPath(); c.ellipse(MX + s * (10 - i * 1.6), y, 2.6, 2, 0, 0, 7); c.fill() })); c.restore() }
  // shoulder blades and collarbones
  const sh = st("earnings_consistency"); both(s => { const [d, cr, g] = sh; c.save(); c.translate(MX, 0); c.scale(s, 1); shape(c, "M 104 205 C 84 208 66 212 57 222 C 53 234 60 256 66 276 C 70 292 74 306 80 305 C 88 298 92 270 101 246 C 108 236 112 214 104 205 Z", d * .62, g, { fill: .15, edge: .5, thick: 4 }); if (d > .02) { c.lineWidth = 3; c.strokeStyle = ink(.16 * d); c.beginPath(); c.moveTo(62, 232); c.quadraticCurveTo(84, 216, 108, 207); c.stroke() } c.restore(); bone(c, cubic([MX + s * 15, 219], [MX + s * 42, 194], [MX + s * 66, 222], [MX + s * 103, 203], 40), flare(8, 5, 6.5, .16), sh, { at: .52, seed: 5, dir: -s, turn: .22, thick: 4 }) });
  // arms and hands
  [["roe", -1], ["roce", 1]].forEach(([k, s]) => {
    const v = st(k), [d, , g] = v, X = a => MX + s * a; if (d > .02) { ball(c, X(111), 219, 14, d * .85); ball(c, X(131), 387, 7, d * .6); ball(c, X(147), 388, 6.5, d * .6) }
    bone(c, line([X(114), 212], [X(140), 388], 46, s * 1), flare(15, 7.4, 15, .11), v, { at: .56, seed: 21 + s, dir: s, turn: .12 });
    bone(c, line([X(148), 392], [X(174), 540], 40, s * 3), flare(7, 4.8, 9, .13), v, { whole: 1, thick: 4 }); bone(c, line([X(134), 384], [X(160), 542], 40, s * -2), flare(9, 4.6, 5.6, .13), v, { whole: 1, thick: 4 })
  });
  const ha = st("margin_stability"), qh = clamp((ha[1] - .15) / .85, 0, 1); both(s => { if (qh > .02) { [[-10, 3, .26], [9, -5, .34], [-4, -8, .26], [0, 0, .5]].forEach(([dx, dy, a], i) => { c.save(); c.translate(dx * qh * s, dy * qh); hand(c, s, [ha[0] * (a + .5 * (1 - qh)), 0, i ? 0 : ha[2]], (i - 1.5) * .05 * qh); c.restore() }) } else hand(c, s, ha, 0) });
  // ribs, back half then front half
  [["op_margin", -1], ["net_margin", 1]].forEach(([k, s]) => { const v = st(k); for (let i = 0; i < 12; i++) { const r = ribPath(i, s), bad = v[1] > .8 ? [3, 4, 5, 6, 7].includes(i) : v[1] > .1 ? [4, 6].includes(i) : false, w = v[1] > .8 ? 1 : v[1]; if (r.front) bone(c, r.front, t => 4.3, [v[0] * .5, 0, v[2] * .5], { halo: 0, thick: 3, fill: .2 }); bone(c, r.back, t => (3.6 + 1.1 * Math.sin(t * 3)), [v[0] * .86, bad ? w : 0, v[2]], { at: .58 + (i % 3) * .07, seed: 30 + i, dir: -s, turn: .1 + (i % 3) * .05, thick: 3.2, solid: 1 }) } });
  spine(c, st("debt_to_equity")); skull(c, st("promoter_holding")); c.restore()
}
function vert(c, x, y, w, h, tilt, d, gone, wedge = 0) {
  c.save(); c.translate(x, y); c.rotate(tilt); const a = w / 2, b = h / 2, t = -b + wedge * h * .5; c.beginPath(); c.moveTo(-a, -b + 1); c.quadraticCurveTo(0, -b + 1.6, a, t + 1); c.quadraticCurveTo(a - w * .09, (t + b) / 2, a, b - 1); c.quadraticCurveTo(0, b - 1.6, -a, b - 1); c.quadraticCurveTo(-a + w * .09, 0, -a, -b + 1); c.closePath();
  if (gone > .02) { c.setLineDash([3, 4]); c.lineWidth = 1.2; c.strokeStyle = ink(.5 * gone); c.stroke(); c.setLineDash([]) }
  if (d > .02) { c.fillStyle = ink(.24 * d); c.fill(); c.save(); c.clip(); c.lineWidth = 5; c.strokeStyle = ink(.24 * d); c.stroke(); c.restore(); c.lineWidth = 1.3; c.strokeStyle = ink(.46 * d); c.stroke(); if (h > 10) { [-1, 1].forEach(s => { c.beginPath(); c.ellipse(s * w * .29, -h * .06, w * .09, h * .2, 0, 0, 7); c.lineWidth = 1.7; c.strokeStyle = ink(.42 * d); c.stroke(); c.beginPath(); c.moveTo(s * a, -h * .08); c.quadraticCurveTo(s * (a + w * .2), -h * .2, s * (a + w * .28), -h * .02); c.lineWidth = 3.4; c.strokeStyle = ink(.13 * d); c.stroke() }); c.beginPath(); c.moveTo(0, -h * .12); c.quadraticCurveTo(w * .07, h * .3, 0, h * .44); c.quadraticCurveTo(-w * .07, h * .3, 0, -h * .12); c.fillStyle = ink(.34 * d); c.fill() } } c.restore()
}
function spine(c, st) {
  const [d, cr, g] = st, q = clamp((cr - .2) / .8, 0, 1), hurt = clamp(cr / .4, 0, 1); let y = 166;
  for (let i = 0; i < 7; i++) { vert(c, MX, y + 3, 25, 6.4, 0, d, g); y += 6.7 }
  for (let i = 0; i < 12; i++) { const h = 13.6; vert(c, spineAt(y, st), y + h / 2, 27 + i * .75, h, (spineAt(y + 9, st) - spineAt(y - 9, st)) / -26, d, g); y += 16 }
  for (let i = 0; i < 5; i++) { const crush = i === 1 || i === 2, h = 18.4, k = crush ? q * .62 + hurt * .1 : 0, x = spineAt(y, st); vert(c, x + (i === 2 ? 5 * q : 0), y + h / 2 + k * 4, 37 + i * 1.6 + (crush ? 5 * q : 0), h * (1 - k * .34), (spineAt(y + 11, st) - spineAt(y - 11, st)) / -26 + (crush ? .1 * q * (i === 1 ? 1 : -1) : 0), d * (crush ? 1 + .25 * q : 1), g, k); if (crush && cr > .1) crackLine(c, [[x - 20, y + 5], [x - 8, y + 9], [x - 2, y + 5], [x + 9, y + 11], [x + 22, y + 8]], cr * .5); y += 19.8 - (crush ? 0 : 0) }
}
const orbit = (c, s) => { c.beginPath(); c.moveTo(s * 7, 106); c.bezierCurveTo(s * 7, 95, s * 16, 92, s * 24, 93); c.bezierCurveTo(s * 34, 94, s * 37, 101, s * 35, 109); c.bezierCurveTo(s * 33, 118, s * 26, 121, s * 18, 119); c.bezierCurveTo(s * 11, 117, s * 7, 113, s * 7, 106); c.closePath() };
function skull(c, [d, cr, g]) {
  c.save(); c.translate(MX, 0); const vault = "M -45 109 C -61 84 -54 33 0 32 C 54 33 61 84 45 109 C 51 114 50 124 44 128 C 38 131 32 132 28 138 C 26 143 25 147 21 149 L -21 149 C -25 147 -26 143 -28 138 C -32 132 -38 131 -44 128 C -50 124 -51 114 -45 109 Z"; shape(c, vault, d, g, { fill: .2, edge: .95, thick: 6.5 });
  if (d > .02) {
    c.save(); c.scale(.87, .87); c.translate(0, 12); curve(c, vault); c.lineWidth = 1.6; c.strokeStyle = ink(.24 * d); c.stroke(); c.restore(); glow(c, 0, 66, 40, .09 * d);
    c.save(); c.globalCompositeOperation = "destination-out"; [-1, 1].forEach(s => { c.fillStyle = "rgba(0,0,0,.66)"; orbit(c, s); c.fill() }); c.beginPath(); c.moveTo(0, 110); c.quadraticCurveTo(12, 126, 8, 133); c.quadraticCurveTo(0, 137, -8, 133); c.quadraticCurveTo(-12, 126, 0, 110); c.fill(); c.restore();
    [-1, 1].forEach(s => { orbit(c, s); c.lineWidth = 4; c.strokeStyle = ink(.17 * d); c.stroke(); c.lineWidth = 1.8; c.strokeStyle = ink(.32 * d); c.stroke(); c.beginPath(); c.moveTo(s * 4, 98); c.quadraticCurveTo(s * 20, 85, s * 40, 99); c.lineWidth = 5; c.strokeStyle = ink(.17 * d); c.stroke(); c.beginPath(); c.moveTo(s * 8, 111); c.quadraticCurveTo(s * 24, 101, s * 42, 108); c.lineWidth = 4; c.strokeStyle = ink(.17 * d); c.stroke(); c.beginPath(); c.moveTo(s * 34, 114); c.quadraticCurveTo(s * 44, 122, s * 40, 134); c.lineWidth = 4; c.strokeStyle = ink(.2 * d); c.stroke() });
    c.beginPath(); c.moveTo(0, 110); c.lineTo(0, 134); c.lineWidth = 1.5; c.strokeStyle = ink(.4 * d); c.stroke(); c.beginPath(); c.moveTo(0, 110); c.quadraticCurveTo(12, 126, 8, 133); c.quadraticCurveTo(0, 137, -8, 133); c.quadraticCurveTo(-12, 126, 0, 110); c.lineWidth = 1.5; c.stroke();
    [0, 1].forEach(r => { for (let i = -5; i < 5; i++) { const x = (i + .5) * (4.7 - Math.abs(i + .5) * .1), y = (r ? 152.5 : 143) + (i + .5) ** 2 * -.14; c.beginPath(); c.roundRect(x - 2, y, 4, 8.4, 1.6); c.fillStyle = ink(.44 * d); c.fill(); c.lineWidth = .8; c.strokeStyle = ink(.4 * d); c.stroke() } });
  }
  const h = [...cubic([-40, 122], [-41, 134], [-39, 145], [-34, 153], 16), ...cubic([-34, 153], [-27, 163], [-15, 168], [0, 168], 16).slice(1)], J = [...h, ...h.slice(0, -1).reverse().map(([x, y]) => [-x, y])]; bone(c, J, t => 4.4 + 4.2 * Math.sin(t * Math.PI) ** 2, [d * .8, 0, g], { whole: 1, thick: 4, fill: .2 });
  if (cr > .03) crackLine(c, [[-30, 48], [-16, 58], [-20, 68], [-4, 74], [-9, 84], [2, 92]], cr); c.restore()
}
function digit(c, x, y, a, lens, wid, st, s) { let cr = st[1]; lens.forEach((L, i) => { const x2 = x + Math.sin(a) * L * s, y2 = y + Math.cos(a) * L; bone(c, line([x, y], [x2, y2], 12), flare(wid[i] * 1.45, wid[i], wid[i] * 1.3, .2), [st[0], i === 0 ? cr : 0, st[2]], { thick: 2.4, halo: .03, at: .5, seed: 40 + i, dir: s, turn: .3 }); x = x2 + Math.sin(a) * 1.8 * s; y = y2 + Math.cos(a) * 1.8 }) }
function blobs(c, list, st, s, x0, y0) { list.forEach(([x, y, r, q = 1]) => { c.beginPath(); c.ellipse(x0 + s * x, y0 + y, r, r * q, 0, 0, 7); if (st[2] > .02) { c.save(); c.setLineDash([2.5, 3.5]); c.lineWidth = 1; c.strokeStyle = ink(.45 * st[2]); c.stroke(); c.restore() } if (st[0] > .02) { c.fillStyle = ink(.24 * st[0]); c.fill(); c.lineWidth = 1.5; c.strokeStyle = ink(.38 * st[0]); c.stroke() } }) }
function hand(c, s, st, turn) {
  c.save(); const wx = MX + s * 169, wy = 550; c.translate(wx, wy); c.rotate(-s * (.1 + turn)); c.translate(-wx, -wy);
  blobs(c, [[-8, 0, 4.6], [0, -1, 5], [8, 1, 4.8], [-7, 8, 4], [0, 9, 5], [8, 9, 4.6]], st, s, wx, wy);
  digit(c, wx + s * 13, wy + 11, .82, [18, 14, 10], [3, 2.6, 2.2], st, s); [[7, .17, [27, 16, 10, 7]], [1.5, .05, [27, 18, 11, 7.5]], [-4, -.07, [25, 16.5, 10.5, 7]], [-9, -.2, [23, 12.5, 8, 6.5]]].forEach(([x, a, L]) => digit(c, wx + s * x, wy + 16, a, L, [2.9, 2.5, 2.2, 1.9], st, s)); c.restore()
}
function foot(c, s, st) {
  const wx = MX + s * 60, wy = 942; blobs(c, [[0, 2, 13, .62], [-6, 13, 5.6], [2, 14, 5.8], [9, 13, 5.4], [15, 10, 5]], st, s, wx, wy);
  [[-7, -.14, [17, 9, 7], 4], [-1, .06, [18, 7, 5], 2.8], [4.5, .24, [17, 6, 4.6], 2.6], [10, .42, [16, 5.6, 4.2], 2.6], [15.5, .62, [15, 5, 4], 2.6]].forEach(([x, a, L, w], i) => digit(c, wx + s * x, wy + 18 - i * .8, a, L, [w, w * .8, w * .7], [st[0], [1, 2, 3].includes(i) ? st[1] : 0, st[2]], s))
}

const SKIN = "M 0 28 C 40 28 64 62 60 104 C 58 140 42 176 34 184 C 36 194 60 200 96 204 C 128 208 140 226 146 262 C 152 306 164 350 172 392 C 182 444 190 496 192 540 C 206 566 204 604 190 632 C 178 652 156 646 152 624 C 146 598 150 570 150 546 C 142 496 128 442 120 396 C 112 356 106 316 104 284 C 104 330 100 392 96 432 C 100 468 116 500 118 552 C 120 622 108 690 98 746 C 96 800 98 838 88 890 C 84 914 82 928 88 944 C 100 960 104 986 88 996 C 64 1000 40 998 34 990 C 34 968 40 948 42 930 C 42 880 34 846 36 800 C 38 768 34 748 30 716 C 24 670 14 640 0 616";
const soft = document.createElement("canvas"), layer = document.createElement("canvas"), grain = document.createElement("canvas"); soft.width = BW / 4; soft.height = BH / 4; grain.width = grain.height = 160;
{ const g = grain.getContext("2d"), im = g.createImageData(160, 160), r = seeded(9); for (let i = 0; i < im.data.length; i += 4) { const v = 120 + r() * 135; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = r() * 26 } g.putImageData(im, 0, 0) }
const marrow = document.createElement("canvas"); marrow.width = marrow.height = 256; { const g = marrow.getContext("2d"), r = seeded(31); g.lineCap = "round"; for (let i = 0; i < 1500; i++) { const x = r() * 256, y = r() * 256, a = Math.PI / 2 + (r() - .5) * 1.5, L = 4 + r() * 12; g.strokeStyle = `rgba(0,0,0,${.05 + r() * .13})`; g.lineWidth = .8 + r() * 1.8; [-256, 0, 256].forEach(ox => [-256, 0, 256].forEach(oy => { if (x + ox < -20 || x + ox > 276 || y + oy < -20 || y + oy > 276) return; g.beginPath(); g.moveTo(x + ox, y + oy); g.lineTo(x + ox + Math.cos(a) * L, y + oy + Math.sin(a) * L); g.stroke() })) } }
function drawSoft(S) { // skin, lungs and heart on a small canvas, so scaling it up softens every edge
  const c = soft.getContext("2d"); c.setTransform(.25, 0, 0, .25, 0, 0); c.clearRect(0, 0, BW, BH); c.save(); c.translate(MX, 0);
  [1, -1].forEach(s => { c.save(); c.scale(s, 1); curve(c, SKIN + " L 0 28 Z"); c.fillStyle = "rgba(170,206,228,.15)"; c.fill(); c.lineWidth = 6; c.strokeStyle = "rgba(170,206,228,.06)"; c.stroke(); c.restore() });
  c.globalCompositeOperation = "lighter"; const belly = c.createRadialGradient(0, 470, 10, 0, 470, 120); belly.addColorStop(0, "rgba(170,206,228,.13)"); belly.addColorStop(1, "rgba(170,206,228,0)"); c.fillStyle = belly; c.fillRect(-120, 350, 240, 250);
  const [ld, lc, lg] = S.cash_conversion, LUNG = ["M -20 226 C -44 218 -66 238 -76 280 C -86 320 -88 356 -82 386 C -62 366 -38 362 -18 374 C -16 330 -16 270 -20 226 Z", "M 20 226 C 44 218 66 238 76 280 C 86 320 88 360 82 392 C 72 374 62 362 50 352 C 46 330 34 316 18 308 C 16 280 16 250 20 226 Z"];
  c.globalCompositeOperation = "destination-out"; LUNG.forEach(p => { curve(c, p); c.fillStyle = `rgba(0,0,0,${(.86 * (1 - lg)).toFixed(3)})`; c.fill() }); c.globalCompositeOperation = "lighter";
  if (lc > .03 || (ld > .02 && ld < .8)) { const r = seeded(17), n = lc > .8 ? 40 : lc > .1 ? 18 : 6, a = lc > .8 ? .15 : .1; LUNG.forEach((p, j) => { c.save(); curve(c, p); c.clip(); for (let i = 0; i < n; i++) { const x = (j ? 1 : -1) * (20 + r() * 58), y = 240 + Math.sqrt(r()) * 145, R = 12 + r() * 22, g = c.createRadialGradient(x, y, 0, x, y, R); g.addColorStop(0, `rgba(210,232,246,${a})`); g.addColorStop(1, "rgba(210,232,246,0)"); c.fillStyle = g; c.beginPath(); c.arc(x, y, R, 0, 7); c.fill() } c.restore() }) }
  const [hd, hc] = S.fcf_trend, big = 1 + .36 * hc; c.save(); c.translate(12, 336); c.scale(big, big * .98); c.beginPath(); c.moveTo(-26, -34); c.bezierCurveTo(-34, 0, -34, 24, -16, 38); c.bezierCurveTo(12, 48, 46, 42, 54, 28); c.bezierCurveTo(52, 6, 34, -14, 20, -42); c.bezierCurveTo(12, -66, -14, -64, -26, -34); c.closePath(); c.fillStyle = `rgba(190,222,240,${(.1 + .19 * hd).toFixed(3)})`; c.fill(); c.lineWidth = 5; c.strokeStyle = `rgba(190,222,240,${(.1 * hd).toFixed(3)})`; c.stroke(); c.restore(); c.restore()
}
function film(c, w, h, S, view, quality = 1) { // view: [x, y, width] of the part of the body shown
  const [vx, vy, vw] = view, k = w / vw, vh = h / k, g = c.createRadialGradient(w / 2, h * .42, w * .1, w / 2, h * .45, h * .75); g.addColorStop(0, "#0f2534"); g.addColorStop(.6, "#081621"); g.addColorStop(1, "#040b11"); c.globalCompositeOperation = "source-over"; c.fillStyle = g; c.fillRect(0, 0, w, h);
  const m = c.getTransform(), W = Math.round(w * m.a), H = Math.round(h * m.d); drawSoft(S); c.imageSmoothingQuality = "high"; c.globalCompositeOperation = "lighter"; c.drawImage(soft, (0 - vx + vw / 2) * k, (0 - vy + vh / 2) * k, BW * k, BH * k);
  layer.width = W; layer.height = H; const b = layer.getContext("2d"), q = k * m.a; b.setTransform(q, 0, 0, q, (vw / 2 - vx) * q, (vh / 2 - vy) * q); drawBones(b, S); b.globalCompositeOperation = "destination-out"; b.fillStyle = b.createPattern(marrow, "repeat"); b.save(); b.scale(.42, .42); b.fillRect(-200, -200, 2000, 3000); b.restore(); b.globalCompositeOperation = "source-over";
  [[Math.max(1.4, q * 1.15), .62], [Math.max(3, q * 5), .3]].forEach(([f, a]) => { const lw = Math.max(2, Math.round(W / f)), lh = Math.max(2, Math.round(H / f)); soft2.width = lw; soft2.height = lh; const e = soft2.getContext("2d"); e.imageSmoothingQuality = "high"; e.drawImage(layer, 0, 0, lw, lh); c.globalAlpha = a; c.drawImage(soft2, 0, 0, w, h) }); c.globalAlpha = .46; c.drawImage(layer, 0, 0, w, h); c.globalAlpha = 1;
  c.globalCompositeOperation = "source-over"; c.fillStyle = c.createPattern(grain, "repeat"); c.globalAlpha = .5; c.fillRect(0, 0, w, h); c.globalAlpha = 1
}
const soft2 = document.createElement("canvas"); const FULL = [MX, 512, 640];
const stateOf = r => Object.fromEntries(PARTS.map(([k]) => { const v = r[k].ver, [d, cr] = LOOK[v]; return [k, [d, cr, v === "insufficient_data" ? 1 : 0]] }));
