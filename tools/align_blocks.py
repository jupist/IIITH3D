"""Upper-floor sheets of Vindhya space their blocks differently from the ground floor. Matches each block's outline to the ground floor's and writes cache/blocks.json
(block box on its own sheet, shift) for build_floors.py. Run build_floors.py <b> <page> raw for every page first."""
import os, json, numpy as np, cv2
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache"); R = .05
BL = dict(A1=(-81, -41.5, -68, -26), A3w=(-53, -42, -33, -25.5), A3e=(-31, -42, -6, -25.5), A5w=(9, -42, 31, -25.5), A5e=(32, -42, 56, -25.5), A7=(69, -41.5, 81.5, -25.5), B2n=(-65, -22, -48, -5), B2s=(-59, 0, -48, 17), B3=(-43, -11, -13, 7), B4=(-9, -22, 7, -6), B4s=(-9, -6, 7, 5), B5=(10, -11, 43, 7), B6n=(50, -22, 67, -5), B6s=(50, 0, 67, 17), C1=(-82.5, 21, -67, 43), C3w=(-53, 20, -31, 43), C3e=(-31, 20, -8, 43), C4=(-8, 30, 8, 43), C5w=(9, 20, 31, 43), C5e=(31, 20, 54, 43), C7=(68, 20, 82.5, 43))
EX = {2: dict(A=(-1.8, 5.4), B=(-1.9, 3.0), C=(-1.9, .6)), 3: dict(A=(-.6, 3.6), B=(-1.3, 1.5), C=(-1.4, .1))}
def load(p):
    m = cv2.imread(f"{C}/inside_vindhya_{p}_raw.png", 0); o = json.load(open(f"{C}/inside_vindhya_{p}_raw.json")); e = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); return cv2.GaussianBlur(e.astype(np.float32), (0, 0), 3), o
G = {p: load(p) for p in (1, 2, 3)}; out = {}
for q in (2, 3):
    L = []
    for n, (u0, v0, u1, v1) in BL.items():
        eu, ev = EX[q][n[0]]; m = 60; g, o = G[1]; ix = lambda v, a: int(round((v - a) / R)); y0, x0 = ix(v0, o[1]), ix(u0, o[0]); T = g[y0:ix(v1, o[1]), x0:ix(u1, o[0])]; g2, o2 = G[q]; Y, X = ix(v0 + ev, o2[1]) - m, ix(u0 + eu, o2[0]) - m; X -= 40 if n == "B3" else 0; Y0, X0 = max(0, Y), max(0, X)
        W = g2[Y0:Y + T.shape[0] + 2 * m, X0:X + T.shape[1] + 2 * m + (40 if n == "B3" else 0)]
        c = cv2.matchTemplate(W, T, cv2.TM_CCOEFF_NORMED); _, s, _, l = cv2.minMaxLoc(c); du = (X0 + l[0]) * R + o2[0] - (x0 * R + o[0]); dv = (Y0 + l[1]) * R + o2[1] - (y0 * R + o[1]); L.append((n, round(du, 2), round(dv, 2), round(s, 2)))
    med = {r: (np.median([a[1] for a in L if a[0][0] == r and a[3] > .5]), np.median([a[2] for a in L if a[0][0] == r and a[3] > .5])) for r in "ABC"}; D = []
    for n, du, dv, s in L:
        ok = s > .75 or s > .45 and abs(dv - med[n[0]][1]) < .8
        if not ok: print("  weak", q, n, du, dv, s, "-> row", med[n[0]]); du, dv = med[n[0]]
        b = BL[n]; D.append([[b[0] + du, b[1] + dv, b[2] + du, b[3] + dv], [round(-du, 2), round(-dv, 2)]])
    S = {n: d[1] for (n, *_), d in zip(L, D)}      # stair cores and links: carried along with their neighbours
    for n, bx, (a, b) in (("A6", (55.7, -38.6, 69.4, -26), ("A5e", "A7")), ("A2", (-67.5, -38.6, -54, -26), ("A3w", "A3w")), ("A4", (-5.5, -38.6, 8.6, -24), ("A3e", "A5w")), ("C2", (-66.5, 20, -53.5, 38), ("C3w", "C3w")), ("C6", (54.6, 20, 67.5, 38), ("C7", "C7")), ("C4n", (-8, 18, 8, 30), ("C4", "C4")), ("B2m", (-65, -5, -48, 0), ("B2n", "B2s")), ("B6m", (50, -5, 67, 0), ("B6n", "B6s"))):
        du, dv = (S[a][0] + S[b][0]) / 2, (S[a][1] + S[b][1]) / 2; D.append([[bx[0] - du, bx[1] - dv, bx[2] - du, bx[3] - dv], [round(du, 2), round(dv, 2)]])
    print(q, L); out[f"vindhya-{q}"] = D
json.dump(out, open(f"{C}/blocks.json", "w"))
