"""Finds rooms the plans leave without any way in and cuts a doorway through the thinnest wall to the nearest reachable space.
Works on a 5 cm grid per floor; floors run in parallel. Called by tidy_world.py."""
import numpy as np, cv2, math
from scipy import ndimage as nd
from shapely.geometry import Polygon
from shapely.ops import unary_union
S = .05; HALF = .47
def boxu(u, v, hu, hv): return Polygon([(u - hu, v - hv), (u + hu, v - hv), (u + hu, v + hv), (u - hu, v + hv)])
def floor(a):
    key, f, stairs, entries = a; P = np.array([p for q in f["slab"] for p in q[0]]); o = P.min(0) - 1; sz = np.ceil((P.max(0) + 1 - o) / S).astype(int); shape = (sz[1], sz[0]); px = lambda u, v: (int(round((u - o[0]) / S)), int(round((v - o[1]) / S)))
    def fill(polys):
        m = np.zeros(shape, np.uint8)
        for q in polys:
            t = np.zeros(shape, np.uint8) if len(q) > 1 else m
            cv2.fillPoly(t, [np.array([px(*p) for p in r], np.int32) for r in q], 1)
            if t is not m: m |= t
        return m.astype(bool)
    rect = lambda u0, v0, u1, v1: [[[u0, v0], [u1, v0], [u1, v1], [u0, v1]]]
    slab, wall = fill(f["slab"]), fill(f["walls"]); col = fill([rect(c[0] - c[2] / 2, c[1] - c[3] / 2, c[0] + c[2] / 2, c[1] + c[3] / 2) for c in f["cols"]]) if f["cols"] else np.zeros(shape, bool)
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)); body = lambda blocked: cv2.erode((slab & ~blocked).astype(np.uint8), disc)
    lab, n = nd.label(body(wall | col)); area = np.bincount(lab.ravel(), minlength=n + 1) * S * S; good = area > 150; good[0] = False
    for q in stairs: a0, b0 = px(min(q[0], q[2]) - .6, min(q[1], q[3]) - .6); a1, b1 = px(max(q[0], q[2]) + .6, max(q[1], q[3]) + .6); good[np.unique(lab[max(0, b0):b1, max(0, a0):a1])] = True
    for e in entries: a0, b0 = px(e[0] - 1.6, e[1] - 1.6); a1, b1 = px(e[0] + 1.6, e[1] + 1.6); good[np.unique(lab[max(0, b0):b1, max(0, a0):a1])] = True
    good[0] = False; par = np.arange(n + 1)
    dist, (iy, ix) = nd.distance_transform_edt(lab == 0, return_indices=True); named = set()
    for r in f["rooms"]:
        x, y = px(r[2], r[3])
        if 0 <= x < shape[1] and 0 <= y < shape[0] and dist[y, x] * S < 1.5: named.add(int(lab[iy[y, x], ix[y, x]]))
    obj = nd.find_objects(lab); add = []; dead = set(); sealed0 = len([c for c in named if not good[c]])
    while True:
        todo = [c for c in {int(par[c]) for c in named} if not good[c] and c not in dead]
        if not todo: break
        g = min(todo, key=lambda c: area[c]); best = None
        for c in np.flatnonzero(par == g):
            if c == 0 or obj[c - 1] is None: continue
            sl = obj[c - 1]; m = lab[sl] == c; edge = m & ~nd.binary_erosion(m); y, x = np.nonzero(edge); y += sl[0].start; x += sl[1].start
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                seen = np.zeros(len(x), bool)
                for k in range(11, 27):
                    X, Y = x + dx * k, y + dy * k; ok = (X >= 0) & (Y >= 0) & (X < shape[1]) & (Y < shape[0]) & ~seen; t = np.where(ok, lab[np.clip(Y, 0, shape[0] - 1), np.clip(X, 0, shape[1] - 1)], 0); hit = (t > 0); other = hit & (par[t] != g); seen |= hit
                    i = np.flatnonzero(other)
                    if not len(i): continue
                    mx, my = x[i] + dx * k // 2, y[i] + dy * k // 2; at = lambda M, s: M[np.clip(my + (s if dx else 0), 0, shape[0] - 1), np.clip(mx + (0 if dx else s), 0, shape[1] - 1)]
                    fine = ~at(col, 0) & ~at(col, 8) & ~at(col, -8) & at(slab, 0); jam = at(wall, 11).astype(int) + at(wall, -11); T = t[i]; sc = k * S + np.where(good[par[T]], 0, .6) - np.minimum(area[par[T]], 60) / 200 + .25 * (2 - jam) + np.where(fine, 0, 99); j = int(np.argmin(sc))
                    if sc[j] < 50 and (best is None or sc[j] < best[0]): best = (float(sc[j]), o[0] + (x[i[j]] + dx * k / 2) * S, o[1] + (y[i[j]] + dy * k / 2) * S, k * S, "v" if dx else "u", int(T[j]))
        if best is None: dead.add(g); continue
        _, u, v, gap, ax, t = best; h = int(par[t]); par[par == g] = h; area[h] += area[g]; add.append([round(u, 2), round(v, 2), 2 * HALF, round(max(.1, gap - .5), 2), ax, gap])
    if add:
        W = unary_union([Polygon(q[0], q[1:]).buffer(0) for q in f["walls"]]).difference(unary_union([boxu(d[0], d[1], HALF if d[4] == "u" else d[5] / 2, d[5] / 2 if d[4] == "u" else HALF) for d in add]))
        f["walls"] = [[[[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]] for r in [p.exterior, *p.interiors]] for p in (W.geoms if hasattr(W, "geoms") else [W]) if p.area > .02]; f["doors"] += [d[:5] for d in add]; wall = fill(f["walls"])
    # narrow service hatches stay shut unless that would cut off a named room
    shut = 0; pts = [(r[2], r[3]) for r in f["rooms"]]
    for d in f["doors"]:
        del d[5:]
        if d[2] >= .72 or any(math.hypot(p[0] - d[0], p[1] - d[1]) < 1.3 for p in pts): continue
        a0, b0 = px(d[0] - 6, d[1] - 6); a0 = max(a0, 0); b0 = max(b0, 0); s = (slice(b0, b0 + 240), slice(a0, a0 + 240)); B = (wall | col)[s].copy(); hu, hv = (d[2] / 2, d[3] / 2) if d[4] == "u" else (d[3] / 2, d[2] / 2); c0, r0 = px(d[0] - hu - .05, d[1] - hv - .05); c1, r1 = px(d[0] + hu + .05, d[1] + hv + .05); B[max(0, r0 - b0):r1 - b0, max(0, c0 - a0):c1 - a0] = True
        L, _ = nd.label(cv2.erode((slab[s] & ~B).astype(np.uint8), disc)); rim = set(np.unique(np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]]))); cx, cy = px(d[0], d[1]); near = set(np.unique(L[max(0, cy - b0 - 16):cy - b0 + 17, max(0, cx - a0 - 16):cx - a0 + 17])) - {0} - rim; bad = False
        for p in pts:
            x, y = px(*p); x -= a0; y -= b0
            if 0 <= y < L.shape[0] and 0 <= x < L.shape[1] and any((L[max(0, y - 12):y + 13, max(0, x - 12):x + 13] == c).any() for c in near): bad = True
        if not bad: d.append(1); shut += 1
    return key, f, dict(rooms_sealed=sealed0, doorways_added=len(add), unsolved=len(dead), hatches_shut=shut)
def run(F):
    from multiprocessing import get_context
    jobs = [((k, i), f, f["up"] + (b["floors"][i - 1]["up"] if i else []), [e for e in b["entry"] if e[3] == i]) for k, b in F.items() for i, f in enumerate(b["floors"])]
    with get_context("fork").Pool(8) as p:
        for (k, i), f, info in p.imap_unordered(floor, jobs): F[k]["floors"][i] = f; print(k, i, info)
