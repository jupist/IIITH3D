"""Ground for the places in src/yards.js: the concrete forecourt of Palash Nivas, the hedge round Navjeevan's circle, the tidied canteen yards and gym.
Reads and writes public/data/world.json; safe to repeat. Runs after west.py and navjeevan.py."""
import json, math, os
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../public/data/world.json"); w = json.load(open(D))
R = lambda p: [round(p[0], 2), round(p[1], 2)]
poly = lambda q: Polygon(q[0], q[1:]).buffer(0); polys = lambda g: [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .3]
rings = lambda p: [[R(c) for c in r.coords[:-1]] for r in (p.exterior, *p.interiors)]
near = lambda g: unary_union([poly(q) for s in w["surf"] for q in w["surf"][s] if poly(q).intersects(g)])
C = (-293.95, -23.65); PORCH = Point(-309, -40)
front = PORCH.buffer(16).difference(Point(C).buffer(17.5)).difference(unary_union([poly(b["rings"]) for b in w["b"] if b["k"] == "palash"]))
front = max(polys(front), key=lambda p: p.area if p.distance(PORCH) < 1 else 0)
if not w.get("yards"):
    w["surf"]["concrete"] += [rings(p) for p in polys(front.difference(near(front).buffer(.02)))]
    K = []
    for l in w["kerb"]:
        q = LineString(l).difference(front.buffer(.6)) if len(l) > 1 else None
        K += [[R(c) for c in x.coords] for x in getattr(q, "geoms", [q]) if x is not None and x.length > .4]
    w["kerb"] = K
    # clipped hedge just inside the kerb of the circle, open at the two paths
    n = int(math.tau * 12.35 / .8)
    for i in range(n):
        a = i / n * math.tau
        if any(abs((a - b + math.pi) % math.tau - math.pi) * 12.35 < 2.1 for b in (math.radians(48), math.radians(228))): continue
        w["trees"].append([round(C[0] + 12.35 * math.cos(a), 2), round(C[1] + 12.35 * math.sin(a), 2), .7, round(1.0 + (i * 7 % 10) * .012, 2), 5])
    w["yards"] = 1
if w["yards"] < 2:   # paving under the parasol tables by the juice canteen, out to the tarpaulin stall
    j = lambda a, b: (-145.6 + a * .785 - .62 * b, 275.2 - a * .62 - .785 * b)
    yard = Polygon([j(-3.2, 1.6), j(3.2, 1.6), j(6.2, 3.5), j(6.2, 11), j(-2, 13), j(-8.5, 12), j(-8.5, 3)])
    w["surf"]["paver"] += [rings(p) for p in polys(yard.difference(near(yard).buffer(.01)))]; w["yards"] = 2
DOOR = LineString([(-98.24, 302.21), (-101.6, 298.35)])   # from Bakul Mess's doorway to the road
if w["yards"] < 3:
    path = DOOR.buffer(1.0, cap_style=2); w["surf"]["concrete"] += [rings(p) for p in polys(path.difference(near(path).buffer(.01)))]; K = []
    for l in w["kerb"]:
        q = LineString(l).difference(path.buffer(.15)) if len(l) > 1 else None
        K += [[R(c) for c in x.coords] for x in getattr(q, "geoms", [q]) if x is not None and x.length > .4]
    w["kerb"] = K; w["yards"] = 3
# the sheet-roofed building between the guest house and David's canteen, missing from the map: outline read off the satellite image (src/games.js draws it)
gp = lambda u, v: R((-206.08 - .9991 * u - .0415 * v, 33.95 - .0415 * u + .9991 * v)); GAMES = [gp(-3.45, 0), gp(-3.45, -13.1), gp(3.45, -13.1), gp(3.45, 0)]
GDOOR = LineString([gp(0, 0), gp(0, 2.2), (-204.2, 36.7), (-192.4, 36.9)])   # from its doorway to the end of the mapped footway
if w["yards"] < 4:
    w["b"].append({"id": 9000001, "name": "Table Tennis & Billiards", "k": "shed", "levels": 1, "rings": [GAMES], "area": 90}); w["pois"].append(["Table Tennis & Billiards", *gp(0, -6.5)])
    path = GDOOR.buffer(.85, cap_style=2, join_style=2).difference(unary_union([poly(b["rings"]).buffer(.05) for b in w["b"]])); w["surf"]["concrete"] += [rings(p) for p in polys(path.difference(near(path).buffer(.01)))]; w["yards"] = 4
w["hard"] = [[[-94.8, 263.2], [-88.4, 270.0], [-64.0, 252.3], [-72.2, 243.5]]]
O, t, nn = (-92.33, 215.91), (-.752, .660), (.660, .752); g = lambda s, q: Point(O[0] + t[0] * s + nn[0] * q, O[1] + t[1] * s + nn[1] * q)
A, B = (16.67, 65.34), (25.29, 75.84); L = math.dist(A, B); r = (-(B[0] - A[0]) / L, -(B[1] - A[1]) / L); d = (r[1], -r[0]); m = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
v = lambda a, b: Point(m[0] + r[0] * a + d[0] * b, m[1] + r[1] * a + d[1] * b)
keep = unary_union([g(43.6, 1.75).buffer(2.4), g(46.9, 1.6).buffer(1.3), g(32.6, 2.5).buffer(3.6), Point(-155.8, 268.6).buffer(2), Polygon([(-148.6, 275.6), (-144.6, 272.4), (-142.7, 274.7), (-146.7, 277.9)]).buffer(1),
    v(1.2, 6.5).buffer(2.2), v(-3.9, 5.2).buffer(.9), v(6.0, 4.4).buffer(1.6), v(-5.55, .35).buffer(1.9), Point(-45.6, 254.9).buffer(1.5), Point(-287.6, -21.6).buffer(1.5), Point(-114.6, 249.9).buffer(1), Point(-10.2, 95.4).buffer(2), front, DOOR.buffer(1.3), GDOOR.buffer(1.3), Polygon(GAMES).buffer(1.2), Polygon([gp(-9, .6), gp(-9, -3), gp(-3, -3), gp(-3, .6)]), Point(-300.2, -34.1).buffer(1), LineString([(-284.6, -13.2), (-291.2, -20.6)]).buffer(1.6)]
    + [Point(-145.6 + a * .785 - .62 * b, 275.2 - a * .62 - .785 * b).buffer(1.2) for a, b in ((-3.2, 5.4), (.4, 5.2), (3.4, 6.2), (-2.2, 8.8), (1.6, 9.4))])
for k in ("trees", "lamps", "bench", "cars", "bikes"):
    n = len(w[k]); w[k] = [q for q in w[k] if (k == "bikes" and front.contains(Point(q[:2]))) or not keep.contains(Point(q[:2])) or (k == "trees" and q[4] == 5)]
    if n - len(w[k]): print("yards: cleared", n - len(w[k]), k)
for l in (w["b"], w["pois"]):
    for i, b in enumerate(l):
        if isinstance(b, dict) and b.get("name") == "Chaat Canteen": b["name"] = "Sri Akshaya Food Court"
        elif isinstance(b, list) and b[0] == "Chaat Canteen": b[0] = "Sri Akshaya Food Court"
p = Point(-10.2, 95.4); print("parking board on", [s for s in w["surf"] for q in w["surf"][s] if poly(q).buffer(.4).contains(p)] or "bare ground")
json.dump(w, open(D, "w"), separators=(",", ":"))
