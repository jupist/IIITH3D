// Lab signs. Vindhya: a blue plate with white lettering above the doorway, as on the one door plate visible in a campus photograph.
// Kohli Research Block: a standing signboard on each floor, where the passage to a lab leaves the main corridor.
import * as THREE from 'three';
// full names as the institute's own list of research centres gives them
const CENTRES = [[/CSTAR|Security Identity/, 'Center for Security, Theory and Algorithmic Research'], [/SPCRC/, 'Signal Processing and Communication Research Center'], [/CCNSB|CCPM/, 'Center for Computational Natural Sciences and Bioinformatics'],
  [/CSG|Compilers/, 'Computer Systems Group'], [/CVEST/, 'Center for VLSI and Embedded System Technologies'], [/Robotics/, 'Robotics Research Center (RRC)'], [/SERC/, 'Software Engineering Research Centre'], [/EERC|Structural|CASE|Material Testing/, 'Earthquake Engineering Research Center'],
  [/LSI/, 'Lab for Spatial Informatics'], [/CIE\b/, 'Center for Innovation and Entrepreneurship'], [/Anusaaraka/, 'Language Technologies Research Center (LTRC)'], [/CVIT/, 'Center for Visual Information Technology'], [/CEH/, 'Center for Exact Humanities']];
export const centreOf = n => { const c = CENTRES.find(([r]) => r.test(n)); return c && !n.includes(c[1].replace(/ \(.*/, '')) ? c[1] : ''; };
export const isLab = r => r[4] === 'lab' && !/student workspace|staff|foyer|common work/i.test(r[0]);
const W = 400, H = 150, COLS = 5;
export const PLATE = [1.12, 1.12 * H / W];
// one texture for every plate of a building: room number, lab, centre
export function labPlates(rooms) {
  const key = r => r[1] + '|' + r[0], keys = [...new Set(rooms.map(key))], rows = Math.max(1, Math.ceil(keys.length / COLS)), c = document.createElement('canvas'); c.width = W * COLS; c.height = H * rows; const x = c.getContext('2d'); x.textAlign = 'center'; x.textBaseline = 'middle';
  const fit = (t, size, weight, w) => { do x.font = `${weight} ${size}px Arial`; while (x.measureText(t).width > w && --size > 12); };
  keys.forEach((k, i) => {
    const [no, name] = k.split('|'), X = i % COLS * W, Y = (i / COLS | 0) * H, cx = X + W / 2, sub = centreOf(name); x.fillStyle = '#3a6296'; x.fillRect(X, Y, W, H); x.strokeStyle = '#c9d3de'; x.lineWidth = 3; x.strokeRect(X + 6, Y + 6, W - 12, H - 12); x.fillStyle = '#fff';
    const ws = name.split(' '), cut = name.length > 24 ? ws.reduce((b, _, k) => Math.abs(ws.slice(0, k).join(' ').length - name.length / 2) < Math.abs(ws.slice(0, b).join(' ').length - name.length / 2) ? k : b, 1) : 0, L = cut ? [[ws.slice(0, cut).join(' '), 34, 700, 37], [ws.slice(cut).join(' '), 34, 700, 37]] : [[name, 44, 700, 46]]; if (no) L.unshift([no, 27, 600, 32]); if (sub) L.push([sub, 23, 500, 28]); let y = Y + H / 2 - L.reduce((s, l) => s + l[3], 0) / 2;
    for (const [t, s, w, h] of L) { fit(t, s, w, W - 34); x.fillText(t, cx, y + h / 2 + 1); y += h; }
  });
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  return { map, uv: r => { const i = keys.indexOf(key(r)), u = i % COLS / COLS, v = 1 - (i / COLS | 0) / rows; return [u, v - 1 / rows, u + 1 / COLS, v]; } };
}
// true when a room lies directly behind a door: no wall, other door or courtyard in between. d = [u, v, width, thickness, 'h' | 'v']
export function direct(d, r, doors, seen, free) {
  if (!seen(d, r)) return false; const p = [d[0], d[1]], q = [r[2], r[3]], n = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / .3);
  for (let k = 2; k < n; k++) if (free(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) < 0) return false;
  return !doors.some(o => { if (o === d) return false; const a = o[4] !== 'v' ? 1 : 0, t = (o[a] - p[a]) / (q[a] - p[a]); return t > 0 && t < 1 && Math.abs(p[1 - a] + (q[1 - a] - p[1 - a]) * t - o[1 - a]) < o[2] / 2 + .1; });
}
// which lab a door leads to when read from one side; n = -1 or 1 is the lab's side along the door's normal
export function labBeyond(d, n, rooms, ok) {
  const V = d[4] === 'v', side = r => V ? r[2] - d[0] : r[3] - d[1], near = (s, D) => rooms.filter(r => side(r) * s > .3).map(r => [Math.hypot(r[2] - d[0], r[3] - d[1]), r]).filter(q => q[0] < D).sort((a, b) => a[0] - b[0]).find(q => ok(q[1]));
  const far = near(n, 14), here = near(-n, 6); if (!far || !isLab(far[1])) return null;
  return here && /cabin|office|toilet|store|service|meeting|conference|discussion|cubicle/i.test(here[1][0]) ? null : far[1];
}
// labs entered through an open gap rather than a door: the plate goes on the wall beside it. floor, room, u, v, facing along v
export const OPEN = { vindhya: [[1, 'CIE Lab 1', 17.3, 33.02, -1], [2, 'CIE Workspace', 17.5, 31.7, 1], [2, 'CIE Workspace', 17.5, 34.6, -1], [2, 'ISWOC Lab', -72.4, 34.35, -1]] };
// corridors that belong to one centre: its name goes over the doors at both ends. floor, name, u, v of the door
export const WINGS = { vindhya: [[0, 'CSTAR', -52.5, -34], [0, 'CSTAR', -4.1, -34], [1, 'SPCRC', -52.5, -34], [1, 'SPCRC', -4.1, -34], [2, 'CCNSB', -52.5, -34], [2, 'CCNSB', -4.1, -34]] };
const KOHLI = [ // floor, lab, centre, wing
  [1, 'LTRC', 'Language Technologies|Research Center', [1, 2, 3, 4]],
  [2, 'CVIT', 'Center for Visual|Information Technology', [1, 3, 4]], [2, 'MLL', 'Machine Learning Lab', [2]],
  [3, 'DSAC', 'Data Sciences and|Analytics Center', [1, 2]], [3, 'CogSci', 'Cognitive Science Lab', [4]]];
const AT = { 1: [-133.75, 4.1, .78, -.62], 2: [-112.75, 4.1, -.78, -.62], 3: [-112.75, .95, -.78, .62], 4: [-133.75, .95, .78, .62] }, STOREY = ['Ground', 'First', 'Second', 'Third'];
export function kohliBoards({ K, B, world, scene }) {
  const steel = [.72, .75, .77], out = [], all = KOHLI.flatMap(([f, a, full, ws]) => ws.map(w => [f, a, full, w])), n = all.length, bw = 400, bh = 460;
  const c = document.createElement('canvas'); c.width = bw * 5; c.height = bh * Math.ceil(n / 5); const x = c.getContext('2d'); x.textAlign = 'center'; x.textBaseline = 'middle'; const pos = [], nor = [], uvs = [];
  all.forEach(([f, abbr, full, w], i) => {
    const X = i % 5 * bw, Y = (i / 5 | 0) * bh, L = full.split('|'); x.fillStyle = '#f3f7f8'; x.fillRect(X, Y, bw, bh); x.fillStyle = '#1b5f96'; x.fillRect(X, Y, bw, 170); x.fillStyle = '#fff'; x.font = '700 104px Arial'; x.fillText(abbr, X + bw / 2, Y + 90, bw - 40);
    x.fillStyle = '#1d3f5c'; x.font = '700 45px Arial'; L.forEach((t, k) => x.fillText(t, X + bw / 2, Y + 252 + (k - (L.length - 1) / 2) * 54, bw - 26)); x.fillStyle = '#a9ccd0'; x.fillRect(X + 40, Y + 336, bw - 80, 4); x.fillStyle = '#1b5f96'; x.font = '700 46px Arial'; x.fillText(`Wing ${w}`, X + bw / 2, Y + 376); x.font = '600 32px Arial'; x.fillText(`${STOREY[f]} floor`, X + bw / 2, Y + 420);
    const [u, v, nu, nv] = AT[w], y = B.base + f * B.H, T = [-nv, nu], at = (a, b, h) => [u + T[0] * a + nu * b, h, v + T[1] * a + nv * b];
    for (const e of [-.43, .43]) { K.bm('metal', at(e, 0, y + .03), at(e, 0, y + 1.78), .045, steel); K.bm('metal', at(e, -.2, y + .03), at(e, .2, y + .03), .05, steel); }
    for (const h of [.79, 1.78]) K.bm('metal', at(-.43, 0, y + h), at(.43, 0, y + h), .04, steel);
    const P = K.P(u, v, 0), Q = K.P(u + nu, v + nv, 0), l = Math.hypot(Q[0] - P[0], Q[2] - P[2]), u0 = i % 5 / 5, u1 = u0 + .2, v1 = 1 - Y / c.height, v0 = v1 - bh / c.height;
    for (const s of [1, -1]) { const N = [(Q[0] - P[0]) / l * s, (Q[2] - P[2]) / l * s], r = [N[1], -N[0]], p = (a, h) => [P[0] + N[0] * .03 + r[0] * a, y + h, P[2] + N[1] * .03 + r[1] * a], q = [p(-.41, .82), p(.41, .82), p(.41, 1.76), p(-.41, 1.76)], t = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]; for (const k of [0, 1, 2, 0, 2, 3]) { pos.push(...q[k]); nor.push(N[0], 0, N[1]); uvs.push(...t[k]); } }
    world.post(P[0], P[2], .3, y, y + 1.8); out.push([f, w, u, v, nu, nv, abbr]);
  });
  const g = new THREE.BufferGeometry(), map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  scene.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map, roughness: .55 }))); return out;
}
