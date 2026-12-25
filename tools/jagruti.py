"""Jagruti, the mascot banyan south-east of Vindhya: bare red soil round its planter, and room for its crown and slab path.
Safe to run again. Runs after tidy_world.py. The spot must match JAG in src/jagruti.js."""
import json, math, os
from shapely.geometry import Point, LineString, Polygon
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "data", "world.json"); w = json.load(open(P)); C = (153, -40); F = (.755, -.656)
path = LineString([(C[0] + F[0] * a, C[1] + F[1] * a) for a in (3, 13.2)])
rim = Polygon([(C[0] + math.cos(k / 90 * math.tau) * (8 + .8 * math.sin(k / 90 * math.tau * 3 + 1) + .45 * math.sin(k / 90 * math.tau * 7)), C[1] + math.sin(k / 90 * math.tau) * (8 + .8 * math.sin(k / 90 * math.tau * 3 + 1) + .45 * math.sin(k / 90 * math.tau * 7))) for k in range(90)])
soil = rim.union(path.buffer(1.7)).buffer(1.5).buffer(-1.5).simplify(.03); D = w["surf"]["dirt"]
w["surf"]["dirt"] = [r for r in D if not (Polygon(r[0]).area < 400 and Polygon(r[0]).contains(Point(C)))] + [[[[round(x, 2), round(y, 2)] for x, y in soil.exterior.coords[:-1]]]]
n = len(w["trees"]); w["trees"] = [t for t in w["trees"] if math.dist(t[:2], C) > 7.6 and path.distance(Point(t[:2])) > 1.7]
json.dump(w, open(P, "w"), separators=(",", ":")); print("jagruti: soil", round(soil.area), "m2; trees cleared", n - len(w["trees"]))
