"""No branches through walls, no two-wheelers parked in the way: a tree whose crown would reach into a building is slimmed until it fits, or taken out where it stands too close for that. Run last."""
import json, os
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "data"); w = json.load(open(D + "/world.json")); F = json.load(open(D + "/floors.json")); B = []
for b, q in F.items():
    x = w["xf"][b]; L = lambda p: (x["o"][0] + p[0] * x["r"][0] + p[1] * x["d"][0], x["o"][1] + p[0] * x["r"][1] + p[1] * x["d"][1])
    B.append(unary_union([Polygon([L(p) for p in s[0]]).buffer(0) for f in q["floors"] for s in f["shape"]]))
for b in w["b"]: B.append(Polygon(b["rings"][0]).buffer(0))
P = [p for g in B for p in getattr(g, "geoms", [g])]; T = STRtree(P); out = []; slim = 0
for t in w["trees"]:
    q = Point(t[0], t[1]); R = t[2] * 1.12 + .3; d = min((P[i].exterior.distance(q) if P[i].contains(q) else P[i].distance(q) for i in T.query(q.buffer(R))), default=99)
    if d < R:
        r = (d - .3) / 1.12 - .012
        if r < max(.9, .5 * t[2]): continue
        t[2] = round(r, 2); slim += 1
    out.append(t)
lanes = unary_union([LineString(l["p"]).buffer(l["w"] / 2 - 1.4) for l in w["lines"] if l["k"] in ("primary_link", "secondary", "service", "residential", "primary") and len(l["p"]) > 1] + [LineString([(153 + .755 * a, -40 - .656 * a) for a in (3, 17)]).buffer(2.1)])   # they park along the kerb, but not out in the lane at a junction; the last one: the slab path to Jagruti
n = len(w["bikes"]); w["bikes"] = [b for b in w["bikes"] if not lanes.intersects(Point(b[0], b[1]))]; print("two-wheelers moved off lanes and paths:", n - len(w["bikes"]), "of", n)
print("crowns: slimmed", slim, "taken out", len(w["trees"]) - len(out)); w["trees"] = out; json.dump(w, open(D + "/world.json", "w"), separators=(",", ":"))
