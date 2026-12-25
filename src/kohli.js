// The way into the Kohli Research Block (Himalaya), after the ground-floor drawing and photographs of the front:
// steps and a ramp between the two wings, a curved balcony over them, and a paved open court with the round staircase at its far end.
// All positions are in the building's plan frame: u along the front, v out towards Research Street.
const WH = [.94, .94, .92], ST = [.72, .75, .77], SLATE = [1.25, 1.25, 1.24], CLAD = [.66, .67, .68];
export const COURT = [[-134.8, 4.65], [-111.8, 4.65], [-111.8, 13.75], [-119.3, 13.75], [-119.3, 28.3], [-127.35, 28.3], [-127.35, 13.75], [-134.8, 13.75]];
const WELL = [-127.1, 14.3, -123.25, 23.2], U0 = -127.35, U1 = -119.3, CU = (U0 + U1) / 2;          // the light well beside the path
export function kohliFront({ G, K, B, world, plant, addSign, face, letter }) {
  const y = B.base, H = B.H, P = (u, v, h) => K.P(u, v, h), seg = (a, b, y0, y1) => { const p = P(...a, 0), q = P(...b, 0); world.seg(p[0], p[2], q[0], q[2], y0, y1); };
  const n = (u, v) => { const o = P(0, 0, 0), p = P(u, v, 0); return [p[0] - o[0], 0, p[2] - o[2]]; }, UP = [0, 1, 0];
  // a quad that faces roughly along f, whatever order its corners come in
  const quad = (m, a, b, c, d, f, col = WH) => { const e = b.map((t, i) => t - a[i]), g = d.map((t, i) => t - a[i]), x = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]]; x[0] * f[0] + x[1] * f[1] + x[2] * f[2] >= 0 ? G.quad(m, a, b, c, d, col) : G.quad(m, d, c, b, a, col); };
  const ring = r => r.map(p => K.w(...p)), rect = (a, b, c, d) => [[a, b], [c, b], [c, d], [a, d]];
  // solid box with a walkable or blocking outline
  const solid = (m, a, b, c, d, y0, y1, col, walk) => { K.b(m, (a + c) / 2, y0, (b + d) / 2, c - a, y1 - y0, d - b, col); const r = rect(a, b, c, d); if (walk) world.surf([ring(r)], y1); else r.forEach((p, i) => seg(p, r[(i + 1) % 4], y0, y1)); };
  const rail = (pts, stop = true) => { for (let i = 0; i + 1 < pts.length; i++) { const [a, b] = [pts[i], pts[i + 1]], L = Math.hypot(b[0] - a[0], b[1] - a[1]), k = Math.max(1, Math.round(L / 1.3)); for (const [h, t] of [[1, .055], [.7, .03], [.4, .03]]) K.bm('metal', [a[0], a[2] + h, a[1]], [b[0], b[2] + h, b[1]], t, ST); for (let j = i ? 1 : 0; j <= k; j++) { const s = j / k, q = [0, 1, 2].map(e => a[e] + (b[e] - a[e]) * s); K.bm('metal', [q[0], q[2], q[1]], [q[0], q[2] + 1, q[1]], .045, ST); } if (stop) seg(a, b, Math.min(a[2], b[2]) - .3, Math.max(a[2], b[2]) + 1.05); } };
  const pot = (u, v, h, s = 1, col = [.55, .3, .22]) => { const p = P(u, v, h); G.cyl('plaster', p[0], h, p[2], .2 * s, .28 * s, .46 * s, 14, col); plant([p[0], h + .42 * s, p[2]], .9 * s); if (h < y) world.post(p[0], p[2], .28 * s, h, h + 1); };
  // ---- the court, level with the corridors, with the light well left open
  const c = ring(COURT), w = ring(rect(...WELL)); G.flat('floor', [c, w], y, true, SLATE); world.surf([c, w], y);
  { const [a, b, d, e] = WELL; for (const [p, q, s, t] of [[a - .1, b - .1, d + .1, b + .1], [a - .1, e - .1, d + .1, e + .1], [d - .1, b, d + .1, e]]) solid('plaster', p, q, s, t, 0, y + .42, WH); rail([[a, b, y + .3], [d, b, y + .3], [d, e, y + .3], [a, e, y + .3]]); G.flat('dirt', [w], .05, true); for (let i = 0; i < 9; i++) { const p = P(a + .7 + (i % 2) * 2, b + .7 + i * .95, 0); plant([p[0], .05, p[2]], 1.15 + (i * 7 % 5) * .12); } }
  for (const [u, v] of [[-119.75, 15], [-119.75, 18.2], [-119.75, 21.4], [-112.4, 13.1], [-134.2, 13.1], [-112.4, 5.4], [-134.2, 5.4]]) pot(u, v, y, 1.05, [.86, .86, .84]);
  // ---- steps up from the street, the planter on their left, the landing and ramp on their right
  const N = 4; for (let k = 0; k < N; k++) { const h = y * (N - k) / (N + 1); solid('floor', -126, 28.3 + k * .42, -120.4, 28.72 + k * .42, 0, h, SLATE, true); }
  { const a = P(-126, 28.3, 0), b = P(-120.4, 28.3, 0), t = y * N / (N + 1); quad('floor', [a[0], t, a[2]], [b[0], t, b[2]], [b[0], y, b[2]], [a[0], y, a[2]], n(0, 1), SLATE); }
  solid('concrete', -128.1, 28.1, -126, 30.5, 0, 1.15, CLAD); for (const [u, v] of [[-127.7, 28.6], [-127, 29.1], [-126.4, 28.6], [-127.6, 29.9], [-126.5, 29.9]]) { const p = P(u, v, 0); plant([p[0], 1.12, p[2]], .8); }
  solid('floor', -120.4, 28.3, -118.6, 30.5, 0, y, SLATE, true);
  const R0 = -118.6, R1 = -109.8, M = 24, at = u => y * Math.max(0, (R1 - u) / (R1 - R0)); for (let i = 0; i < M; i++) { const a = R0 + (R1 - R0) * i / M, b = R0 + (R1 - R0) * (i + 1) / M; world.surf([ring(rect(a, 29.2, b, 30.5))], at((a + b) / 2)); }
  { const q = (u, v) => P(u, v, at(u) + .012); quad('floor', q(R0, 29.2), q(R1, 29.2), q(R1, 30.5), q(R0, 30.5), UP, SLATE); }
  for (const [v0, v1] of [[29.04, 29.2], [30.5, 30.66]]) { const T = u => at(u) + .3, p = (u, v, h) => P(u, v, h); for (const [v, f] of [[v0, -1], [v1, 1]]) quad('concrete', p(R0, v, 0), p(R1, v, 0), p(R1, v, T(R1)), p(R0, v, T(R0)), n(0, f), CLAD); quad('concrete', p(R0, v0, T(R0)), p(R1, v0, T(R1)), p(R1, v1, T(R1)), p(R0, v1, T(R0)), UP, CLAD); quad('concrete', p(R1, v0, 0), p(R1, v1, 0), p(R1, v1, .3), p(R1, v0, .3), n(1, 0), CLAD); }
  solid('concrete', -120.4, 30.5, R0, 30.66, 0, y + .3, CLAD); rail([[-120.4, 28.75, y], [-120.4, 30.58, y + .28], [R0, 30.58, y + .28], [R1, 30.58, .28]]); rail([[R0, 29.12, y + .28], [R1, 29.12, .28]]); seg([U1, 28.3], [R0, 28.3], 0, y + 1.2); seg([R0, 28.3], [R0, 29.12], 0, y + 1.2);
  for (let i = 0; i < 6; i++) { const p = P(-117.6 + i * 1.5, 28.6, 0); plant([p[0], .05, p[2]], 1 + (i % 3) * .2); }
  // ---- the frame round the opening, its beam and the slatted ceiling
  K.b('plaster', CU, y + 2.95, 28.02, U1 - U0 + .9, H - 2.95, .3, WH); for (const u of [U0 - .22, U1 + .22]) K.b('plaster', u, 0, 28.02, .46, y + H, .3, WH);
  const cy = y + 3.42; for (let i = 0; i < 28; i++) K.bm('paint', [U0, cy, 23.45 + i * .16], [U1, cy, 23.45 + i * .16], .035, [.62, .6, .55]); for (const u of [-125.6, -121]) for (const v of [24.6, 26.6]) K.b('glow', u, cy - .03, v, 1.2, .03, .3, [1, .98, .92]);
  letter('KOHLI RESEARCH BLOCK', [CU, 28.19], y + 3.14, .32);
  // ---- curved balcony outside the first-floor sit-out
  const fy = y + H, A = 4.15, D = 1.9, S = 24, pt = (t, k = 0) => [CU + Math.cos(t) * (A + k), 28 + Math.sin(t) * (D + k)], T = i => i / S * Math.PI; const deck = []; for (let i = 0; i <= S; i++) deck.push(pt(T(i))); deck.push([CU - A, 27.76], [CU + A, 27.76]);
  G.flat('floor', [ring(deck)], fy + .012, true); G.flat('plaster', [ring(deck)], fy - .4, false, WH); world.surf([ring(deck)], fy);
  for (let i = 0; i < S; i++) { const a = pt(T(i)), b = pt(T(i + 1)), c2 = pt(T(i), -.15), d = pt(T(i + 1), -.15), m = (T(i) + T(i + 1)) / 2, o = n(Math.cos(m), Math.sin(m)), i1 = o.map(e => -e); quad('plaster', P(...a, fy - .4), P(...b, fy - .4), P(...b, fy + .92), P(...a, fy + .92), o); quad('plaster', P(...c2, fy), P(...d, fy), P(...d, fy + .92), P(...c2, fy + .92), i1); quad('plaster', P(...a, fy + .92), P(...b, fy + .92), P(...d, fy + .92), P(...c2, fy + .92), UP); seg(a, b, fy - .1, fy + 1.1); const e = pt(T(i), -.08), g = pt(T(i + 1), -.08); K.bm('metal', [e[0], fy + 1.08, e[1]], [g[0], fy + 1.08, g[1]], .055, ST); if (i % 4 === 0) K.bm('metal', [e[0], fy + .9, e[1]], [e[0], fy + 1.08, e[1]], .035, ST); }
  letter('HIMALAYA', null, fy + .06, .5, { c: [CU, 28], A: A + .03, B: D + .03, span: .66 });
  // white tubular bow in front of the glass above
  { const y1 = fy + H - .35, bow = (t, k) => [CU + Math.cos(t) * (4.3 + k), 28.1 + Math.sin(t) * (2 + k)], up = t => y1 + .35 + 2.7 * Math.sin(t); for (let i = 0; i < S; i++) { const a = T(i), b = T(i + 1); for (const k of [0, -.35]) { const p = bow(a, k), q = bow(b, k); K.bm('metal', [p[0], y1 - k * .5, p[1]], [q[0], y1 - k * .5, q[1]], .1, WH); } const p = bow(a, 0), q = bow(b, 0); K.bm('metal', [p[0], up(a), p[1]], [q[0], up(b), q[1]], .1, WH); if (i % 4 === 0 && i) K.bm('metal', [p[0], y1, p[1]], [p[0], up(a), p[1]], .07, WH); } }
  // ---- hanging glass sign, pots by the steps, the lamp at the foot of the ramp
  { const p = P(-126.35, 28.35, 0); addSign(['Kohli', 'Center on', 'Intelligent', 'Systems'], [p[0], y + 2.05, p[2]], face(B.xf.d), 1.25, 1.3, { w: 512, h: 532, bg: '#a9ccd0', fg: '#1f78b8', font: '500 84px Arial' }); for (const u of [-126.85, -125.85]) K.bm('metal', [u, y + 1.2, 28.31], [u, y + 3.2, 28.31], .035, ST); }
  for (const [u, v, s] of [[-125.75, 28, .8], [-120.6, 28, .8]]) pot(u, v, y, s); for (const [u, v, s] of [[-128.9, 31.3, 1.3], [-126.6, 31, .9], [-119.8, 31.2, .9], [-116.4, 31.5, 1.3], [-113.4, 31.5, 1.3], [-110.4, 31.5, 1.2]]) pot(u, v, 0, s);
  { const p = P(-119, 31.25, 0); G.cyl('metal', p[0], 0, p[2], .06, .045, 4.4, 10, ST); G.cyl('metal', p[0], 4.4, p[2], .3, .34, .06, 20, ST); G.cyl('glow', p[0], 4.35, p[2], .26, .26, .05, 20, [1, .98, .92]); world.post(p[0], p[2], .1, 0, 3); }
}
