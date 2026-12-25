"""Navjeevan, the banyan in the circle outside Palash Nivas: the inner ring path round it and room for its crown.
The map draws the loop only 4 m across, too tight for the trunk, so it is widened to 6.4 m. Safe to run again. Runs after tidy_world.py."""
import json, math, os
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "data", "world.json"); w = json.load(open(P)); C = (-293.95, -23.65); R, W = 3.2, 2.0; c = Point(C)
d = lambda p: math.hypot(p[0] - C[0], p[1] - C[1])
S = w["surf"]["paver"]; i = next(i for i, r in enumerate(S) if Polygon(r[0]).distance(c) < 1 and Polygon(r[0]).area < 160)
old = Polygon(S[i][0]).buffer(0); arms = old.difference(c.buffer(R)); g = unary_union([arms, c.buffer(R + W / 2, 24)]).buffer(.01).difference(c.buffer(R - W / 2, 24)).simplify(.02); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
S[i] = [[[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]] for r in (g.exterior, *g.interiors)]
for l in w["lines"]:
    if l["k"] != "footway" or min(map(d, l["p"])) > R + .3: continue
    if max(map(d, l["p"])) < 5: l["p"] = [[round(C[0] + R * math.cos(k / 24 * math.tau), 2), round(C[1] + R * math.sin(k / 24 * math.tau), 2)] for k in range(25)]
    else:
        q = LineString(l["p"]).difference(c.buffer(R, 24)); l["p"] = [[round(x, 2), round(y, 2)] for x, y in q.coords]
n = len(w["trees"]); w["trees"] = [t for t in w["trees"] if d(t) > 9.2]
json.dump(w, open(P, "w"), separators=(",", ":")); print("ring", round(g.area, 1), "m2; trees cleared", n - len(w["trees"]))
