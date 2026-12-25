"""Lists doors in the three plan buildings with a wall standing in the opening, just in front of it or just behind it."""
import json, os
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
F = json.load(open(os.path.join(os.path.dirname(__file__), "../public/data/floors.json"))); n = 0
for b, i, f in [(b, i, f) for b in F for i, f in enumerate(F[b]["floors"])]:
    W = unary_union([Polygon(w[0], w[1:]) for w in f["walls"]])
    for d in f["doors"]:
        u, v, w, t, a = d[:5]
        for s in (-1, 1):
            k = t / 2 + .45; q = box(u - w / 2 + .1, min(v, v + s * k), u + w / 2 - .1, max(v, v + s * k)) if a == "u" else box(min(u, u + s * k), v - w / 2 + .1, max(u, u + s * k), v + w / 2 - .1); x = q.intersection(W)
            if x.area > .006: print(b, "floor", i, "door", d, "side", s, "area", round(x.area, 3), "at", [round(z, 2) for z in x.bounds]); n += 1
print(n, "blocked")
