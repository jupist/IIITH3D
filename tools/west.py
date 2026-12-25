"""The hostel side after the photographs: the football-ground road runs into the main road opposite the dining hall, a painted compound wall
follows both round the New Academic Block, and Vindhya canteen has its earth yard. Reads and writes public/data/world.json; safe to repeat."""
import json, os
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/data/world.json"); w = json.load(open(D))
R = lambda p: [round(p[0], 2), round(p[1], 2)]
poly = lambda q: Polygon(q[0], q[1:]).buffer(0); polys = lambda g: [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .3]
rings = lambda p: [[R(c) for c in r.coords[:-1]] for r in (p.exterior, *p.interiors)]
hard = lambda *k: unary_union([poly(q) for s in k for q in w["surf"][s]])
if not w.get("west"):
    a, b = (-124.46, 145.5), (-30.98, 68.57); L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5; d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); s = (d[1], -d[0])   # s: away from the ground
    g = lambda t, k: (a[0] + d[0] * t + s[0] * k, a[1] + d[1] * t + s[1] * k)
    # the last few metres of road, up to the main road
    join = Polygon([g(1, -2.25), g(-13.5, -2.25), g(-13.5, 2.25), g(1, 2.25)]).difference(hard("asphalt")); w["surf"]["asphalt"] += [rings(p) for p in polys(join)]
    # brick footpath between its kerb and the wall
    path = Polygon([g(-4.5, 2.45), g(78, 2.45), g(78, 4.65), g(-4.5, 4.65)]).difference(hard("asphalt", "concrete", "paver")); w["surf"]["paver"] += [rings(p) for p in polys(path)]
    gate = Polygon([(-148.92, 158.48), (-143.71, 164.43), (-141.9, 160.3), (-144.2, 157.2)]).difference(hard("asphalt", "concrete", "paver")); w["surf"]["paver"] += [rings(p) for p in polys(gate)]
    yard = Polygon([(16.2, 65.6), (25.6, 77), (20, 82), (9, 85), (3.5, 78.5), (8.5, 68)]).difference(hard("asphalt", "concrete", "paver", "dirt")); w["surf"]["dirt"] += [rings(p) for p in polys(yard)]
    strip = Polygon([(16.67, 65.34), (25.29, 75.84), (23.3, 77.5), (14.7, 67)]).difference(hard("asphalt", "concrete")); w["surf"]["dirt"] = [r for q in w["surf"]["dirt"] for r in ([q] if not poly(q).intersects(strip) else [rings(p) for p in polys(poly(q).difference(strip))])]; w["surf"]["paver"] += [rings(p) for p in polys(strip)]
    keep = join.buffer(.45); K = []
    for l in w["kerb"]:
        q = LineString(l).difference(keep) if len(l) > 1 else None; K += [[R(c) for c in x.coords] for x in getattr(q, "geoms", [q]) if x is not None and x.length > .4]
    w["kerb"] = K
    # walls that carry paintings; m is the painted side seen along the points: 1 = left, -1 = right
    for q in w["bar"]:
        if q["k"] == "wall" and R(q["p"][0]) in ([-189.01, 106.31], [-137.08, 165.59]): q["m"] = -1 if q["p"][0][0] < -180 else 1
        if q["k"] == "wall" and R(q["p"][0]) == [-156.78, 158.12]: q["m"] = -1
    nab = [(-160.4, 113.8), (-139.2, 139.7), (-133.6, 146.5), g(-6, 4.95), g(78, 4.95)]; w["bar"].append(dict(k="wall", h=1.9, p=[R(p) for p in nab], m=1))
    line = LineString(nab); clear = unary_union([line.buffer(1.1), join.buffer(.8), path.buffer(.3), gate.buffer(1.6), strip.buffer(1.2), Polygon([(20.51, 62.44), (28.16, 73.45), (25.29, 75.84), (16.67, 65.34)]).buffer(.8), Point(12.6, 68.6).buffer(2.9)])
    n = {}
    for k in ("trees", "lamps", "bench", "cars", "bikes"):
        m = [q for q in w[k] if not clear.contains(Point(q[:2]))]; n[k] = len(w[k]) - len(m); w[k] = m
    w["west"] = 1; print("west: cleared", n)
# Parijat's wall is painted along the road only
q = next((q for q in w["bar"] if q["k"] == "wall" and R(q["p"][0]) == [-131.06, 172.33]), None)
if q and len(q["p"]) > 3: w["bar"].append(dict(q, p=q["p"][2:])); q["p"] = q["p"][:3]; q["m"] = -1
# the two hostel name boards stand clear of trees
w["trees"] = [t for t in w["trees"] if min((t[0] - x) ** 2 + (t[1] - y) ** 2 for x, y in ((-111.1, 187.1), (-169.1, 120.2))) > 2.6 ** 2]
for b in w["b"]:
    if b["id"] == 1573262940: b["name"] = "Dining Hall"
json.dump(w, open(D, "w"), separators=(",", ":"))
