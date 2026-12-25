"""Puts the source drawing and the built floor side by side for one area, in building metres. usage: compare_plan.py OUT building floor u0 v0 u1 v1 [px per metre] [floors.json]"""
import sys, os, json, math, numpy as np, cv2, pymupdf
import build_floors as bf
HERE = os.path.dirname(os.path.abspath(__file__))
def compare(out, bid, fi, u0, v0, u1, v1, Z=24, src=None):
    page = {"nilgiri": 0, "vindhya": 1, "himalaya": 1}[bid] + fi; k, loc, p = bf.load(bid, page); pg = pymupdf.open(os.path.join(bf.D101, "Maps", bf.B[bid]["pdf"]))[page]
    ox, oy = loc(0, 0); wf = bf.warp(bid, page); cu, cv = (u0 + u1) / 2, (v0 + v1) / 2; su, sv = 0, 0
    for _ in range(6): a = wf(cu + su, cv + sv); su += cu - a[0]; sv += cv - a[1]      # where this spot is on its own sheet
    x = lambda u: (u + su - ox) / k; y = lambda v: (v + sv - oy) / k; r = pymupdf.Rect(x(u0), y(v0), x(u1), y(v1)); s = Z * k
    m = pg.get_pixmap(matrix=pymupdf.Matrix(s, s), clip=r, alpha=False); a = np.frombuffer(m.samples, np.uint8).reshape(m.h, m.w, m.n)[:, :, :3][:, :, ::-1].copy(); W, H = int((u1 - u0) * Z), int((v1 - v0) * Z); a = cv2.resize(a, (W, H))
    if src == "cache": f = json.load(open(os.path.join(HERE, "cache", f"floor_{bid}_{page}.json"))); f["rooms"] = []; f["up"] = f["stairs"]
    else: f = json.load(open(src or os.path.join(HERE, "..", "public", "data", "floors.json")))[bid]["floors"][fi]
    b = np.full((H, W, 3), 255, np.uint8); q = lambda P: np.array([[(c[0] - u0) * Z, (c[1] - v0) * Z] for c in P], np.int32)
    for sl in f["slab"]: cv2.fillPoly(b, [q(c) for c in sl], (238, 243, 245))
    for w in f["walls"]: cv2.fillPoly(b, [q(c) for c in w], (50, 50, 50))
    def box(u, v, w, d, g, c, t=-1): C, S = math.cos(g), math.sin(g); P = q([(u + C * i - S * j, v + S * i + C * j) for i, j in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]); cv2.fillPoly(b, [P], c) if t < 0 else cv2.polylines(b, [P], True, c, t)
    for t in f["tables"]: box(*t[:4], math.radians(t[4]), (150, 190, 225))
    for c in f["chairs"]: cv2.circle(b, tuple(int(z) for z in q([c[:2]])[0]), 4, (160, 80, 30), -1)
    for c in f["shelves"]: box(*c[:4], 0, (60, 60, 200))
    for c in f["cols"]: box(*c[:4], math.radians(c[4]) if len(c) > 4 else 0, (90, 90, 90))
    for t in f.get("fit", []): cv2.circle(b, tuple(int(z) for z in q([t[1:3]])[0]), 6, (60, 160, 60), 2); cv2.putText(b, t[0][:6], tuple(int(z) for z in q([t[1:3]])[0] + 6), 0, .32, (40, 120, 40), 1, cv2.LINE_AA)
    for d in f["doors"]:
        w, h = (d[2], d[3]) if d[4] == "u" else (d[3], d[2]); box(d[0], d[1], w, h, 0, (0, 140, 255) if len(d) < 6 else (200, 0, 200), 2)
    for s0 in f["up"]: cv2.rectangle(b, tuple(int(z) for z in q([s0[:2]])[0]), tuple(int(z) for z in q([s0[2:4]])[0]), (0, 170, 0), 2)
    for n in f["rooms"]: cv2.putText(b, n[0][:18], tuple(int(z) for z in q([[n[2] - 1, n[3]]])[0]), 0, .42, (0, 0, 220), 1, cv2.LINE_AA)
    for im in (a, b):
        for u in range(math.ceil(u0 / 5) * 5, int(u1) + 1, 5): cv2.putText(im, str(u), (int((u - u0) * Z), 12), 0, .4, (0, 120, 0), 1)
        for v in range(math.ceil(v0 / 5) * 5, int(v1) + 1, 5): cv2.putText(im, str(v), (0, int((v - v0) * Z)), 0, .4, (0, 120, 0), 1)
    cv2.imwrite(out, np.hstack([a, np.zeros((H, 6, 3), np.uint8), b]), [1, 90])
if __name__ == "__main__": a = sys.argv; compare(a[1], a[2], int(a[3]), *map(float, a[4:8]), *(int(z) for z in a[8:9]), *a[9:10])
