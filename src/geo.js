// Geometry accumulator: quads / boxes / prisms merged per material. World axes: x east, y up, z south (= -north).
import * as THREE from 'three';
export class Geo {
  constructor() { this.b = {}; }
  m(k) { return this.b[k] || (this.b[k] = { p: [], n: [], u: [], c: [], i: [] }); }
  quad(k, a, b, c, d, col = W, uv = null) {
    const g = this.m(k), o = g.p.length / 3;
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
    g.p.push(...a, ...b, ...c, ...d); for (let i = 0; i < 4; i++) { g.n.push(nx, ny, nz); g.c.push(col[0], col[1], col[2]); }
    if (uv) g.u.push(uv[0], uv[1], uv[2], uv[1], uv[2], uv[3], uv[0], uv[3]);
    else { const L = Math.hypot(ux, uy, uz), H = Math.hypot(vx, vy, vz); let s = 0, t = 0; if (Math.abs(ny) < .5) { s = Math.abs(nx) > Math.abs(nz) ? a[2] : a[0]; t = a[1]; } else { s = a[0]; t = a[2]; } g.u.push(s, t, s + L, t, s + L, t + H, s, t + H); }
    g.i.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  tri(k, a, b, c, col = W, n = null, uv = null) {
    const g = this.m(k), o = g.p.length / 3; 
    if (!n) { const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2]; n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx]; const l = Math.hypot(...n) || 1; n = n.map(v => v / l); }
    g.p.push(...a, ...b, ...c); for (const q of [a, b, c]) { g.n.push(...n); g.c.push(...col); } if (uv) g.u.push(...uv); else for (const q of [a, b, c]) g.u.push(q[0], q[2]); g.i.push(o, o + 1, o + 2);
  }
  // box centred at (cx,cz), standing on y0, rotated by ry about y
  box(k, cx, y0, cz, sx, sy, sz, ry = 0, col = W, skipBottom = true) {
    const c = Math.cos(ry), s = Math.sin(ry), x = sx / 2, z = sz / 2, P = (a, y, b) => [cx + a * c + b * s, y, cz - a * s + b * c], y1 = y0 + sy;
    this.quad(k, P(-x, y0, z), P(x, y0, z), P(x, y1, z), P(-x, y1, z), col); this.quad(k, P(x, y0, -z), P(-x, y0, -z), P(-x, y1, -z), P(x, y1, -z), col);
    this.quad(k, P(x, y0, z), P(x, y0, -z), P(x, y1, -z), P(x, y1, z), col); this.quad(k, P(-x, y0, -z), P(-x, y0, z), P(-x, y1, z), P(-x, y1, -z), col);
    this.quad(k, P(-x, y1, z), P(x, y1, z), P(x, y1, -z), P(-x, y1, -z), col); if (!skipBottom) this.quad(k, P(-x, y0, -z), P(x, y0, -z), P(x, y0, z), P(-x, y0, z), col);
  }
  // beam between two 3D points with square section
  beam(k, a, b, t, col = W) {
    const d = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), L = d.length(); if (L < 1e-4) return; d.divideScalar(L);
    const up = Math.abs(d.y) > .95 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0), r = new THREE.Vector3().crossVectors(d, up).normalize().multiplyScalar(t / 2), u = new THREE.Vector3().crossVectors(r, d).normalize().multiplyScalar(t / 2);
    const P = (e, i, j) => [e[0] + r.x * i + u.x * j, e[1] + r.y * i + u.y * j, e[2] + r.z * i + u.z * j];
    for (const [i, j, m, n] of [[-1, -1, -1, 1], [-1, 1, 1, 1], [1, 1, 1, -1], [1, -1, -1, -1]]) this.quad(k, P(a, i, j), P(a, m, n), P(b, m, n), P(b, i, j), col);
    this.quad(k, P(b, -1, -1), P(b, -1, 1), P(b, 1, 1), P(b, 1, -1), col); this.quad(k, P(a, -1, -1), P(a, 1, -1), P(a, 1, 1), P(a, -1, 1), col);
  }
  cyl(k, x, y0, z, r0, r1, h, seg = 12, col = W, cap = true) {
    const g = this.m(k), o = g.p.length / 3;
    for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), sl = (r0 - r1) / h; for (const [r, y] of [[r0, y0], [r1, y0 + h]]) { g.p.push(x + c * r, y, z + s * r); const l = Math.hypot(1, sl); g.n.push(c / l, sl / l, s / l); g.u.push(i / seg * Math.PI * 2 * Math.max(r0, r1), y); g.c.push(...col); } }
    for (let i = 0; i < seg; i++) { const a = o + i * 2; g.i.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    if (cap && r1 > .001) for (let i = 0; i < seg; i++) { const a = i / seg * Math.PI * 2, b = (i + 1) / seg * Math.PI * 2; this.tri(k, [x, y0 + h, z], [x + Math.cos(b) * r1, y0 + h, z + Math.sin(b) * r1], [x + Math.cos(a) * r1, y0 + h, z + Math.sin(a) * r1], col, [0, 1, 0]); }
  }
  ball(k, x, y, z, rx, ry, rz, col = W, seg = 10, rings = 7) {
    const g = this.m(k), o = g.p.length / 3; for (let j = 0; j <= rings; j++) { const t = j / rings * Math.PI; for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, nx = Math.sin(t) * Math.cos(a), ny = Math.cos(t), nz = Math.sin(t) * Math.sin(a); g.p.push(x + nx * rx, y + ny * ry, z + nz * rz); const l = Math.hypot(nx / rx, ny / ry, nz / rz); g.n.push(nx / rx / l, ny / ry / l, nz / rz / l); g.u.push(i / seg, j / rings); g.c.push(...col); } }
    for (let j = 0; j < rings; j++) for (let i = 0; i < seg; i++) { const a = o + j * (seg + 1) + i, b = a + seg + 1; g.i.push(a, a + 1, b, b, a + 1, b + 1); }
  }
  // polygon [outer, ...holes] in (x, north) coords -> flat face at height y; up=false flips it
  flat(k, rings, y, up = true, col = W) {
    const con = rings[0].map(p => new THREE.Vector2(p[0], p[1])), hs = rings.slice(1).map(h => h.map(p => new THREE.Vector2(p[0], p[1])));
    if (!THREE.ShapeUtils.isClockWise(con) === false) con.reverse(); hs.forEach(h => { if (THREE.ShapeUtils.isClockWise(h) === false) h.reverse(); });
    const T = THREE.ShapeUtils.triangulateShape(con, hs), V = con.concat(...hs), g = this.m(k), o = g.p.length / 3;
    for (const v of V) { g.p.push(v.x, y, -v.y); g.n.push(0, up ? 1 : -1, 0); g.u.push(v.x, v.y); g.c.push(...col); }
    for (const t of T) up ? g.i.push(o + t[0], o + t[1], o + t[2]) : g.i.push(o + t[0], o + t[2], o + t[1]);
  }
  // vertical sides of a ring; out=true -> faces outward for a CCW ring
  sides(k, ring, y0, y1, col = W) { const R = ccw(ring); for (let i = 0; i < R.length; i++) { const a = R[i], b = R[(i + 1) % R.length]; this.quad(k, [a[0], y0, -a[1]], [b[0], y0, -b[1]], [b[0], y1, -b[1]], [a[0], y1, -a[1]], col); } }
  prism(k, rings, y0, y1, col = W, topK = k, topCol = col) { rings.forEach((r, i) => { const R = i ? ccw(r).reverse() : ccw(r); for (let j = 0; j < R.length; j++) { const a = R[j], b = R[(j + 1) % R.length]; this.quad(k, [a[0], y0, -a[1]], [b[0], y0, -b[1]], [b[0], y1, -b[1]], [a[0], y1, -a[1]], col); } }); this.flat(topK, rings, y1, true, topCol); }
  build(mats, { cast = true, receive = true, name = '' } = {}) {
    const G = new THREE.Group(); G.name = name;
    for (const k in this.b) { const d = this.b[k]; if (!d.i.length) continue; if (!mats[k]) { console.warn('no material', k); continue; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(d.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(d.u, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(d.c, 3)); g.setIndex(d.p.length / 3 > 65535 ? new THREE.Uint32BufferAttribute(d.i, 1) : new THREE.Uint16BufferAttribute(d.i, 1));
      const m = new THREE.Mesh(g, mats[k]); m.castShadow = cast && !mats[k].userData.noCast; m.receiveShadow = receive; m.name = k; m.matrixAutoUpdate = false; G.add(m); }
    this.b = {}; G.matrixAutoUpdate = false; return G;
  }
}
export const W = [1, 1, 1];
export const area = r => { let s = 0; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; };
export const ccw = r => area(r) < 0 ? r.slice().reverse() : r.slice();
export function inPoly(x, y, r) { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const a = r[i], b = r[j]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; }
export const inRings = (x, y, R) => { if (!inPoly(x, y, R[0])) return false; for (let i = 1; i < R.length; i++) if (inPoly(x, y, R[i])) return false; return true; };
export function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const hex = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };
