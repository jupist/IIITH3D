"""For every door, the rooms it really opens into: each floor is flooded with all doors shut, so a door across a corridor can no longer borrow the
name of a toilet or cabin further along. Writes `near` (for each door, the room indices on either side, the smaller space first) into public/data/floors.json; safe to repeat."""
import json, os
import numpy as np, cv2
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/data/floors.json"); F = json.load(open(D)); S = 10   # cells per metre
for b, B in F.items():
    for f in B["floors"]:
        P = np.array([p for s in f["shape"] for p in s[0]]); o = P.min(0) - 2; w, h = ((P.max(0) - o + 2) * S).astype(int)
        px = lambda r: np.round((np.array(r) - o) * S).astype(np.int32)
        M = np.zeros((h, w), np.uint8)
        for s in f["slab"]: cv2.fillPoly(M, [px(r) for r in s], 1)
        M = cv2.erode(M, np.ones((9, 9), np.uint8))   # the outer walls are .4 m thick and inner ones stop at their inside face
        for s in f["walls"]: m = np.zeros_like(M); cv2.fillPoly(m, [px(r) for r in s], 1); M[m > 0] = 0
        for d in f["doors"]:   # shut the door: a bar across the opening, a little wider than it
            v = d[4] == "v"; e = d[2] / 2 + .12; a, c = ((d[0], d[1] - e), (d[0], d[1] + e)) if v else ((d[0] - e, d[1]), (d[0] + e, d[1])); cv2.line(M, tuple(map(int, px(a))), tuple(map(int, px(c))), 0, 2)
        n, L, Z, _ = cv2.connectedComponentsWithStats(M, connectivity=4); A = Z[:, 4]
        def at(u, v, R=6):   # component at a point, or the nearest one within R cells
            x, y = px((u, v)); W = L[max(0, y - R):y + R + 1, max(0, x - R):x + R + 1]; k = L[y, x] if 0 <= y < h and 0 <= x < w else 0
            if k or not W.any(): return int(k)
            ys, xs = np.nonzero(W); i = np.argmin((ys + max(0, y - R) - y) ** 2 + (xs + max(0, x - R) - x) ** 2); return int(W[ys[i], xs[i]])
        R = [at(r[2], r[3]) for r in f["rooms"]]; f["near"] = []; same = 0
        for d in f["doors"]:
            v = d[4] == "v"; k = d[3] / 2 + .25; q = [at(d[0] + (k * e if v else 0), d[1] + (0 if v else k * e), 1) for e in (-1, 1)]; q.sort(key=lambda g: A[g] if g else 1e9); same += q[0] == q[1]; f["near"].append([[i for i, c in enumerate(R) if c and c == g] for g in q])
        if __name__ == "__main__" and os.environ.get("V"): print(b, len(f["doors"]), "doors with the same space on both sides:", same)
json.dump(F, open(D, "w"), separators=(",", ":"), ensure_ascii=False)
