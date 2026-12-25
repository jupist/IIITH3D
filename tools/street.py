"""Research Street as the photographs show it: concrete from wall to wall with hexagonal paving in front of the auditorium and D block,
tree beds where the satellite image has crowns, no striped kerbs. Coordinates are Himalaya's plan frame (u along the front, v towards the street).
Safe to run again. Runs after tidy_world.py; the structures standing on it are in src/street.js."""
import json, os
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "data"); P = os.path.join(D, "world.json"); w = json.load(open(P)); F = json.load(open(os.path.join(D, "floors.json"))); X = w["xf"]["himalaya"]
g = lambda u, v: (X["o"][0] + u * X["r"][0] + v * X["d"][0], X["o"][1] + u * X["r"][1] + v * X["d"][1])
def inv(p): a, b = p[0] - X["o"][0], p[1] - X["o"][1]; return a * X["r"][0] + b * X["r"][1], a * X["d"][0] + b * X["d"][1]
W = lambda q: Polygon([g(*p) for p in q.exterior.coords])
def plan(b): x = w["xf"][b]; return unary_union([Polygon([(x["o"][0] + p[0] * x["r"][0] + p[1] * x["d"][0], x["o"][1] + p[0] * x["r"][1] + p[1] * x["d"][1]) for p in q[0]]).buffer(0) for q in F[b]["floors"][0]["shape"]])
solid = unary_union([plan("himalaya"), plan("vindhya")]).buffer(-.45)   # paving runs a little under the walls, so no soil shows at their foot
B = lambda u0, u1, v0, v1: W(box(u0, v0, u1, v1))
area = unary_union([B(-149, 3.9, 18, 49), B(-156, -149, 35.4, 49)]).difference(B(-14, 6, 43.4, 60)).difference(solid)
pave = unary_union([B(-61.8, -19.5, 18.9, 36.4), B(-90, -61.8, 34, 36.4)]).intersection(area)
conc = unary_union([B(-156, 3.9, 35.4, 49), B(-128.9, -108.5, 27.9, 35.5), B(-94.6, -90, 23, 35.5), B(-19.5, 3.9, 32.4, 35.5)]).intersection(area).difference(pave)
polys = lambda q: [p for p in getattr(q, "geoms", [q]) if p.geom_type == "Polygon" and p.area > .15]
rings = lambda q: [[[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]] for r in (q.exterior, *q.interiors)]
for k, L in w["surf"].items():
    out = []
    for r in L:
        q = Polygon(r[0], r[1:])
        if not q.intersects(area): out.append(r)
        else: out += [rings(p) for p in polys(q.buffer(0).difference(area))]
    w["surf"][k] = out
w["surf"]["paver"] += [rings(p) for p in polys(pave.simplify(.02))]; w["worn"] = len(w["surf"]["concrete"]); w["surf"]["concrete"] += [rings(p) for p in polys(conc.simplify(.02))]
keep = area.buffer(.7); K = []
for l in w["kerb"]:
    q = LineString(l).difference(keep); K += [[[round(x, 2), round(y, 2)] for x, y in s.coords] for s in getattr(q, "geoms", [q]) if s.length > .4]
w["kerb"] = K
new = [(-66, 27, 4.4, 9.2, 2), (-70.6, 31.2, 4.1, 8.4, 0), (-64.6, 32, 3.6, 7.8, 2), (-76.4, 29.6, 4.2, 8.6, 0), (-72.5, 24.4, 3.6, 8, 2), (-16, 29.4, 4.8, 9.6, 2), (-9.4, 28.5, 4.4, 9, 0), (-2.9, 29.7, 4.7, 9.4, 2), (-34.2, 31.2, 1.9, 3.7, 0),
       (-97.4, 27, 2.4, 6.4, 6), (-101.2, 28.4, 2.3, 6, 6), (-97.8, 32, 3.6, 7.6, 2), (-95.7, 43.9, 1.7, 4.6, 0), (-97.6, 42.9, 1.2, 3.4, 0)] + [(u, 32.4, .95, 8.4 + (i * 7 % 5) * .3, 4) for i, u in enumerate((-136.2, -138.3, -140.4, -144.6, -146.7))]
N = [[round(c, 2) for c in g(u, v)] + [r, h, k] for u, v, r, h, k in new]; at = {tuple(t[:2]) for t in N}; hard = unary_union([pave, conc]); n0 = len(w["trees"])
bed = unary_union([B(-19.4, 3.9, 25.8, 32.4), B(-90, -61.8, 18, 34), B(-108.5, -94.6, 24, 35)])
T = [t for t in w["trees"] if tuple(t[:2]) not in at and not hard.buffer(.35).contains(Point(t[:2])) and not any((t[0] - q[0]) ** 2 + (t[1] - q[1]) ** 2 < 2.2 ** 2 for q in N)]
w["trees"] = T + N
w["lamps"] = [l for l in w["lamps"] if not (-30 < inv(l)[0] < -12 and 30 < inv(l)[1] < 36)] ; l0 = list(w["lamps"][0]); p = g(-13, 33.1); w["lamps"].append([round(p[0], 2), round(p[1], 2)] + l0[2:])
w["bench"] = [b for b in w["bench"] if not area.contains(Point(b[:2]))]
# mapped footpaths that cross the raised court, its steps and the sculpture: passers-by would walk through them
w["lines"] = [l for l in w["lines"] if not all(-44 < inv(p)[0] < -21 and 20 < inv(p)[1] < 39.6 for p in l["p"])]
w["pois"] = [p for p in w["pois"] if p[0] != "Server Room"]
json.dump(w, open(P, "w"), separators=(",", ":")); print("street: concrete", round(conc.area), "paving", round(pave.area), "m2; trees", n0, "->", len(w["trees"]), "kerb lines", len(K), l0)
