// 2.5-D collision: wall segments and posts in a spatial hash, walkable surfaces, dog-leg stairs.
import { inRings } from './geo.js'; import { H } from './terrain.js';
const C = 4;
export class World2 {
  constructor() { this.h = new Map(); this.s = []; this.sh = new Map(); this.stairs = []; this.stamp = 0; }
  key(i, j) { return i * 100003 + j; }
  put(m, x0, z0, x1, z1, o) { for (let i = Math.floor(x0 / C); i <= Math.floor(x1 / C); i++) for (let j = Math.floor(z0 / C); j <= Math.floor(z1 / C); j++) { const k = this.key(i, j); (m.get(k) || m.set(k, []).get(k)).push(o); } }
  seg(x0, z0, x1, z1, y0, y1) { if (Math.hypot(x1 - x0, z1 - z0) < .02) return; this.put(this.h, Math.min(x0, x1), Math.min(z0, z1), Math.max(x0, x1), Math.max(z0, z1), { a: x0, b: z0, c: x1, d: z1, y0, y1, t: 0 }); }
  ring(r, y0, y1) { for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; this.seg(a[0], -a[1], b[0], -b[1], y0, y1); } } // r in (x,north)
  post(x, z, r, y0 = 0, y1 = 3) { this.put(this.h, x - r, z - r, x + r, z + r, { a: x, b: z, r, y0, y1, t: 0, p: 1 }); }
  // y is measured from the ground below, or, with abs, a true height (or a function giving it) that stays put while the ground under it falls away
  surf(rings, y, abs = false) { let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (const p of rings[0]) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, -p[1]); z1 = Math.max(z1, -p[1]); } const o = { rings, y, abs, x0, x1, z0, z1 }; this.s.push(o); this.put(this.sh, x0, z0, x1, z1, o); return o; }
  inside(x, y, z) { const q = this.sh.get(this.key(Math.floor(x / C), Math.floor(z / C))); return !!q && q.some(s => s.inside && Math.abs(s.y - y) < .3 && x > s.x0 && x < s.x1 && z > s.z0 && z < s.z1 && inRings(x, -z, s.rings)); }
  // stair: o = near-left corner (x,z), e = across unit, f = climbing unit; w total width, l length, two flights with a landing
  stair(o, e, f, w, l, y, H, well = 0) { const s = { o, e, f, w, l, y, H, well, land: well < 0 ? 1.6 : 1.3 }; this.stairs.push(s); return s; }
  stairY(s, x, z) { const dx = x - s.o[0], dz = z - s.o[1], a = dx * s.e[0] + dz * s.e[1], b = dx * s.f[0] + dz * s.f[1]; if (a < 0 || a > s.w || b < -.05 || b > s.l) return null; if (s.well < 0) { const r = (s.l - s.land) / 2, k = Math.max(0, b); return [s.y + s.H / 2 * (k < r ? k / r : k < r + s.land ? 1 : 1 + (k - r - s.land) / r)]; } const run = s.l - s.land - .15, t = Math.min(1, Math.max(0, (b - .15) / run)); if (b > s.l - s.land) return [s.y + s.H / 2]; if (Math.abs(a - s.w / 2) < s.well / 2) return null; return a < s.w / 2 ? [s.y + s.H / 2 * t] : [s.y + s.H - s.H / 2 * t]; }
  ground(x, y, z, up = .5) { let g = 0; const q = this.sh.get(this.key(Math.floor(x / C), Math.floor(z / C))); if (q) for (const s of q) { if (x < s.x0 || x > s.x1 || z < s.z0 || z > s.z1) continue; const h = s.abs ? (s.y.call ? s.y(x, -z) : s.y) - H(x, z) : s.y; if (h <= y + up && h > g && inRings(x, -z, s.rings)) g = h; } for (const s of this.stairs) { if (y < s.y - 1 || y > s.y + s.H + 2) continue; const r = this.stairY(s, x, z); if (r) for (const h of r) if (h <= y + up + .12 && h > g) g = h; } return g; }
  resolve(p, r, feet) { // push a vertical capsule out of walls
    for (let it = 0; it < 3; it++) { const st = ++this.stamp, i0 = Math.floor((p.x - r) / C), i1 = Math.floor((p.x + r) / C), j0 = Math.floor((p.z - r) / C), j1 = Math.floor((p.z + r) / C); let hit = false; for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const q = this.h.get(this.key(i, j)); if (q) for (const s of q) { if (s.t === st) continue; s.t = st; if (feet + .42 > s.y1 || feet + 1.65 < s.y0) continue; let cx, cz, R = r; if (s.p) { cx = s.a; cz = s.b; R = r + s.r; } else { const ex = s.c - s.a, ez = s.d - s.b, t = Math.max(0, Math.min(1, ((p.x - s.a) * ex + (p.z - s.b) * ez) / (ex * ex + ez * ez))); cx = s.a + ex * t; cz = s.b + ez * t; } const dx = p.x - cx, dz = p.z - cz, d2 = dx * dx + dz * dz; if (d2 < R * R) { const d = Math.sqrt(d2) || 1e-4; p.x = cx + dx / d * R; p.z = cz + dz / d * R; hit = true; } } } if (!hit) break; }
  }
}
