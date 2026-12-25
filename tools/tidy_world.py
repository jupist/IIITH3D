"""Last data step, safe to repeat: clears objects that block doors, paths or each other, and makes labels of
security-related rooms generic (the site is public). Run after build_world.py / export_floors.py."""
import json, math, re, os, collections
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely import STRtree
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "data")
w = json.load(open(f"{D}/world.json")); F = json.load(open(f"{D}/floors.json")); n = collections.Counter()
ROAD = {"service","residential","unclassified","living_street","pedestrian","primary","secondary","tertiary"}
lines = [l for l in w["lines"] if len(l["p"]) > 1]
roads = [(LineString(l["p"]), l["w"]) for l in lines if l["k"] in ROAD]
foot = [(LineString(l["p"]), l["w"]) for l in lines if l["c"] and l["k"] in {"footway","path","steps","pedestrian"}]
solid = unary_union([Polygon(b["rings"][0], b["rings"][1:]).buffer(0) for b in w["b"] if b["k"] != "construction"])
solidB = prep(solid.buffer(.6))
def drop(key, bad, why):
    keep = [t for t in w[key] if not bad(t)]; n[f"{key}: {why}"] += len(w[key]) - len(keep); w[key] = keep
def on(t, L, m): 
    p = Point(t[0], t[1]); return any(l.distance(p) < wd / 2 - m for l, wd in (L[i] for i in index(L).query(p, 'dwithin', 12)))
_ix = {}
def index(L):
    if id(L) not in _ix: _ix[id(L)] = STRtree([l for l, _ in L])
    return _ix[id(L)]
tree = lambda t: t[4] != 5
drop("trees", lambda t: tree(t) and (on(t, roads, .3)), "on a road")
drop("trees", lambda t: tree(t) and (on(t, foot, .1)), "on a footpath")
drop("trees", lambda t: tree(t) and solidB.contains(Point(t[0], t[1])), "in a building")
def near(t, L, r): return any(math.hypot(t[0] - q[0], t[1] - q[1]) < r for q in L)
drop("trees", lambda t: tree(t) and (near(t, w["lamps"], .8) or near(t, w["bench"], 1.1) or near(t, w["cars"], 1.7)), "touching a lamp, bench or car")
# the slope down to Bakul: nothing may grow through its walls, steps, seating or porch
bk = json.load(open(os.path.join(D, "..", "..", "src", "bakul.json"))); S = bk["seats"]; pol = lambda a, r: (S["c"][0] + math.cos(math.radians(a)) * r, S["c"][1] + math.sin(math.radians(a)) * r)
wl = unary_union([LineString([p[:2] for p in W]) for W in bk["walls"]]); seats = Polygon([pol(a, S["r0"] - 1) for a in range(S["a0"], S["a1"] + 1)] + [pol(a, S["r0"] + S["rows"] * S["tread"] + .8) for a in range(S["a1"], S["a0"] - 1, -1)])
stage = Point(*bk["stage"]["c"]).buffer(bk["stage"]["r"] + .5).intersection(Polygon([(-135, 272), (-94, 272), (-94, 284), (-119, 288), (-135, 288)])); porch = unary_union([Polygon(p["rings"][0]).buffer(1) for p in w["parts"] if p["part"] == "porch"]); stp = LineString([bk["steps"]["a"], bk["steps"]["b"]]).buffer(1.9)
keepout = prep(unary_union([wl.buffer(1.5), seats, stage, porch, stp, Point(*pol(S["gates"][0][0], 30)).buffer(2.6), Point(*pol(S["gates"][1][0], 30)).buffer(2.2)])); rd = LineString([bk["road"]["a"], bk["road"]["b"]]).buffer(4.4)
drop("trees", lambda t: tree(t) and keepout.contains(Point(t[0], t[1])), "in the Bakul slope")
drop("bench", lambda t: keepout.contains(Point(t[0], t[1])) or rd.contains(Point(t[0], t[1])) or math.hypot(t[0] + 83.9, t[1] - 280.4) < 2.4, "in the Bakul slope")
drop("bikes", lambda t: rd.contains(Point(t[0], t[1])) or keepout.contains(Point(t[0], t[1])), "on the Bakul slope")
drop("lamps", lambda t: keepout.contains(Point(t[0], t[1])), "in the Bakul slope")
# parked vehicles must leave the middle of any campus road free
def blocks(c):
    a = c[2]; pts = [Point(c[0] + s * math.cos(a) * 1.9 + q * math.sin(a) * .85, c[1] + s * math.sin(a) * 1.9 - q * math.cos(a) * .85) for s in (-1, -.5, 0, .5, 1) for q in (-1, 0, 1)]
    pts2 = [Point(c[0] + s * math.sin(a) * 1.9, c[1] - s * math.cos(a) * 1.9) for s in (-1, -.5, 0, .5, 1)]
    return any(l.distance(p) < 1.1 for l, _ in roads for p in pts + pts2)
drop("cars", blocks, "across a lane")
drop("bikes", lambda c: any(l.distance(Point(c[0], c[1])) < 1.0 for l, _ in roads), "in the middle of a lane")
GEN = [(r"strong room|record room", "Store room"), (r"server|\bups\b|surveil|panel|electrical room|mux", "Service room"), (r"^security( desk| room.*)?$", "Desk")]
for b in F.values():
    for f in b["floors"]:
        for r in f["rooms"]:
            for pat, to in GEN:
                if re.search(pat, r[0], re.I) and "lab" not in r[0].lower().split(): r[0] = to; n["room label made generic"] += 1; break
# door corridors: 9 m out, door width plus a body either side
import numpy as np
for k, b in F.items():
    x = w["xf"][k]; o, r, d = np.array(x["o"]), np.array(x["r"]), np.array(x["d"])
    for e in b["entry"]:
        if e[3]: continue
        def P(u, v): return o + r * u + d * v
        q = P(e[0], e[1]); t = P(e[0] + e[4], e[1] + e[5]) - q; t = t / np.hypot(*t)
        def inz(p, m):
            a = np.array(p[:2]) - q; f = a @ t; s = abs(a[0] * t[1] - a[1] * t[0]); return -1 < f < 9 and s < e[2] / 2 + m
        for key, m in (("bench", 1.0), ("bikes", .8), ("cars", 1.6), ("lamps", .4)): drop(key, lambda p: inz(p, m), "in front of a door")
        drop("trees", lambda p: inz(p, .7), "in front of a door")
# Vindhya's and Nilgiri's porches are paved from the steps to the road, as on the plans, with no kerb across them
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
road = unary_union([Polygon(p[0], p[1:]).buffer(0) for k in ("asphalt", "concrete") for p in w["surf"][k]]); pave = lambda: unary_union([Polygon(p[0], p[1:]).buffer(0) for p in w["surf"]["paver"]])
for bid, e in [(b, e) for b in ("nilgiri", "vindhya") for e in F[b]["entry"]]:
    x = w["xf"][bid]; o, r, d = np.array(x["o"]), np.array(x["r"]), np.array(x["d"]); far_max = 9 if bid == "vindhya" else 15
    P = lambda a, b: tuple(o + r * (e[0] + a * -e[5] + b * e[4]) + d * (e[1] + a * e[4] + b * e[5])); hw = max(e[2] / 2 + .4, 2.3) + .15 + (.9 if bid == "nilgiri" and e[5] else 0); far = next((t / 10 for t in range(5, 160) if road.contains(LineString([P(-.5, t / 10), P(.5, t / 10)]))), None)
    if not far or far > far_max: print("no road in front of", e[:2], far); continue
    box = Polygon([P(a * hw, b) for a, b in ((-1, -.1), (1, -.1), (1, far + .25), (-1, far + .25))]); new = box.difference(road).difference(pave())
    for g in getattr(new, "geoms", [new]):
        if g.area > .3: w["surf"]["paver"].append([[[round(a, 2), round(b, 2)] for a, b in ring.coords[:-1]] for ring in [g.exterior, *g.interiors]]); n["porch paving"] += 1
    K = []
    for L in w["kerb"]:
        c = LineString(L).difference(box.buffer(.12)); K += [[[round(a, 2), round(b, 2)] for a, b in s.coords] for s in getattr(c, "geoms", [c]) if s.length > .4] if LineString(L).intersects(box.buffer(.12)) else [L]
    w["kerb"] = K
    if bid == "nilgiri": porch = Polygon([P(a, b) for a, b in ((-5, 0), (5, 0), (5, 7.5), (-5, 7.5))]).union(box.buffer(.6)); drop("trees", lambda p: porch.contains(Point(p[:2])), "in a porch")
# the Kohli Research Block: a paved forecourt from its steps to the road, clear of trees and hedge
x = w["xf"]["himalaya"]; o, r, d = np.array(x["o"]), np.array(x["r"]), np.array(x["d"]); fore = Polygon([tuple(o + r * u + d * v) for u, v in ((-129.6, 28), (-109.2, 28), (-109.2, 37.7), (-129.6, 37.7))])
for g in (lambda q: getattr(q, "geoms", [q]))(fore.difference(road).difference(pave())):
    if g.area > .3: w["surf"]["concrete"].append([[[round(a, 2), round(b, 2)] for a, b in ring.coords[:-1]] for ring in [g.exterior, *g.interiors]]); n["Kohli forecourt"] += 1
w["kerb"] = [[[round(a, 2), round(b, 2)] for a, b in s.coords] for L in w["kerb"] for c in [LineString(L).difference(fore.buffer(.1))] for s in getattr(c, "geoms", [c]) if s.length > .4]
clear = fore.buffer(1); [drop(k, lambda p: clear.contains(Point(p[:2])), "in front of the Kohli block") for k in ("trees", "lamps", "bench", "bikes", "cars")]
wall_ = unary_union([Polygon([tuple(o + r * u + d * v) for u, v in q[0]], [[tuple(o + r * u + d * v) for u, v in h] for h in q[1:]]) for q in F["vindhya"]["floors"][0]["shape"]]).buffer(.8); from shapely.geometry import Point
x0, y0, x1, y1 = wall_.bounds; drop("trees", lambda p: x0 < p[0] < x1 and y0 < p[1] < y1 and wall_.contains(Point(p[:2])), "against a wall")
import open_rooms; open_rooms.run(F)   # doorways for rooms the plans leave sealed
json.dump(w, open(f"{D}/world.json", "w"), separators=(",", ":")); json.dump(F, open(f"{D}/floors.json", "w"), separators=(",", ":"))
json.dump(F, open(f"{D}/../../tools/cache/floors_tidy.json", "w"), separators=(",", ":"))   # next: build_hostel.py and furnish.py
print({k: v for k, v in n.items() if v})
