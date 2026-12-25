"""Palash Nivas (Old Boys Hostel): turns the mapped indoor rooms into rooms you can walk into. Adds to world.json, per room, the
doorway, the window and the furniture, and for the building its entrances, staircases and window positions. Runs after tidy_world.py."""
import json, math, os
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely.prepared import prep
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "..", "public", "data", "world.json")
KX = 111320 * math.cos(math.radians(17.4455)); KY = 110540
raw = {}
for e in json.load(open(os.path.join(HERE, "cache", "osm_raw.json")))["elements"]:
    t = e.get("tags") or {}
    if e["type"] == "way" and t.get("indoor") == "room" and "level" in t and len(e.get("geometry", [])) > 4:
        p = [((q["lon"] - 78.349) * KX, (q["lat"] - 17.4455) * KY) for q in e["geometry"]][:-1]
        for L in t["level"].split(";"): raw.setdefault(int(L), []).append((t.get("ref", ""), t.get("room", "room"), Polygon(p).buffer(0)))
w = json.load(open(W)); b = next(q for q in w["b"] if q["k"] == "palash"); hull = Polygon(b["rings"][0], b["rings"][1:]).buffer(0); well = hull.buffer(-.36, join_style=2)
ENTRY = [(-312.92, -44.58, 3.6), (-332.04, -46.93, 2.4), (-364.66, -18.0, 1.7), (-313.12, -63.7, 2.4), (-280.3, -92.74, 1.7)]
r2 = lambda v: round(v, 2)
def edges(P):
    c = list(P.exterior.coords)[:-1]
    if Polygon(c).exterior.is_ccw is False: c = c[::-1]
    return [(c[i], c[(i + 1) % len(c)]) for i in range(len(c))]
def unit(a, b): L = math.dist(a, b); return ((b[0] - a[0]) / L, (b[1] - a[1]) / L), L
# ---- staircases: the largest rectangle that opens on the hall side and stays inside the walls
stairs = []; seen = []
solid0 = {l: prep(unary_union([p for _, k, p in R if k != "stairs"])) for l, R in raw.items()}
for _, k, P in raw[0]:
    if k != "stairs": continue
    best = None
    for a, c in edges(P.simplify(.25)):
        (dx, dy), L = unit(a, c)
        if L < 2.8: continue
        m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2); o = (dy, -dx); free = sum(well.contains(Point(m[0] + o[0] * k_, m[1] + o[1] * k_)) and not solid0[0].contains(Point(m[0] + o[0] * k_, m[1] + o[1] * k_)) for k_ in (.4, .9, 1.4, 1.9, 2.4))
        if free >= 4 and (best is None or free * 10 + L > best[0]): best = (free * 10 + L, a, c, (dx, dy), L)
    if not best: print("stair without a hall side", P.centroid); continue
    _, a, c, d, L = best; n = (-d[1], d[0]); room = P.buffer(.12); m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2); fit = None
    for wd in [x / 10 for x in range(56, 27, -2)]:
        if wd > L: continue
        for ln in [x / 10 for x in range(56, 33, -2)]:
            q = [(m[0] + d[0] * s + n[0] * t, m[1] + d[1] * s + n[1] * t) for s, t in ((-wd / 2, 0), (wd / 2, 0), (wd / 2, ln), (-wd / 2, ln))]
            if room.contains(Polygon(q)): sc = min(wd, 3.6) + 1.2 * min(ln, 5.2); fit = max(fit or (0,), (sc, wd, ln, q)); break
    _, wd, ln, q = fit; print("stair", [r2(v) for v in m], "width", wd, "length", ln)
    stairs.append([[r2(v) for v in q[1]], [r2(v) for v in q[0]], [r2(v) for v in q[2]]])       # near right, near left, far right as seen climbing
SR = [Polygon([s[1], s[0], s[2], (s[2][0] + s[1][0] - s[0][0], s[2][1] + s[1][1] - s[0][1])]).buffer(0) for s in stairs]
su = unary_union(SR)
# ---- rooms
out = {}; win = {}; st = dict(door=0, none=0, win=0, furn=0)
for l in sorted(raw):
    allr = unary_union([p.difference(su.buffer(.08)).buffer(.02) for _, k, p in raw[l] if k != "stairs" and p.difference(su.buffer(.08)).area > 1.5]); pr = prep(allr); R = []; WN = []
    for ref, k, P0 in raw[l]:
        if k == "stairs" : continue
        P = P0.intersection(well).difference(su.buffer(.08))
        if P.geom_type != "Polygon": P = max(P.geoms, key=lambda g: g.area) if not P.is_empty else P
        P = P.simplify(.12)
        if P.area < 1.5: continue
        E = edges(P); o = dict(r=ref, k=k, p=[[r2(x), r2(y)] for (x, y), _ in E]); cand = []; o["o"] = []
        for i, (a, c) in enumerate(E):
            (dx, dy), L = unit(a, c); nx, ny = dy, -dx
            at = lambda s, q: Point(a[0] + dx * s + nx * q, a[1] + dy * s + ny * q)
            hall = lambda s: all(well.contains(at(s, q)) and not pr.contains(at(s, q)) and not su.buffer(.3).contains(at(s, q)) for q in (.25, .6, 1.0))
            if L > 1.0:
                S = [s for s in [.6 + .1 * j for j in range(int(max(1, (L - 1.1) / .1)))] if hall(s) and hall(s - .4) and hall(s + .4)]
                if S: cand.append((len(S), i, S[0] if (len(R) % 2) else S[-1], L))
            if any(not pr.contains(at(L * f, .3)) for f in (.25, .5, .75)): o["o"].append(i)                 # face seen from outside the room
            if L > 1.5 and not hull.contains(at(L / 2, .75)) and k not in ("storage", "utility"):
                wd = min(2.3, L - .7) if k == "room" or k == "office" or k == "meeting" else min(1.2, L - .7); q = at(L / 2, 0); o.setdefault("w", []).append([i, r2(L / 2), r2(wd)]); WN.append([r2(q.x), r2(q.y), r2(wd)]); st["win"] += 1
        if cand: _, i, s, L = max(cand); o["d"] = [i, r2(s)]; st["door"] += 1
        else: st["none"] += 1
        # furniture in the frame of the doorway wall: s along it, t into the room
        if "d" in o:
            i, s = o["d"]; a, c = E[i]; (dx, dy), L = unit(a, c); n = (-dy, dx); F = []; core = P.buffer(-.04)
            at = lambda x, y: (a[0] + dx * x + n[0] * y, a[1] + dy * x + n[1] * y); T = max(LineString([at(L / 2, 0), at(L / 2, 9)]).intersection(P).length, .1); taken = [Polygon([at(s - .55, -.1), at(s + .55, -.1), at(s + .55, 1.0), at(s - .55, 1.0)])]
            def put(kind, x, y, face, wd, dp, gap=0):      # x,y centre of the footprint; face: unit vector in (s,t)
                hx, hy = (wd / 2, dp / 2) if abs(face[1]) > .5 else (dp / 2, wd / 2); q = Polygon([at(x - hx, y - hy), at(x + hx, y - hy), at(x + hx, y + hy), at(x - hx, y + hy)])
                if not core.contains(q) or any(q.intersects(z) for z in taken): return False
                taken.append(q.buffer(-.01)); p = at(x - face[0] * dp / 2, y - face[1] * dp / 2) if kind not in ("chair", "desk", "monitor") else at(x, y); g = (dx * face[0] + n[0] * face[1], dy * face[0] + n[1] * face[1]); F.append([kind, r2(p[0]), r2(p[1]), r2(math.atan2(g[0], -g[1]))]); st["furn"] += 1; return True
            e = 1 if s < L / 2 else -1; near = .1 if e > 0 else L - .1; far = L - .1 if e > 0 else .1    # the doorway is on the "near" side
            if k in ("room", "office", "meeting"):
                put("bed", far - e * .5, T - 1.1, (0, -1), .95, 2.0) or put("bed", far - e * 1.05, T - .55, (-e, 0), .95, 2.0)
                (put("desk", near + e * .72, T - .42, (0, 1), 1.2, .6) and put("chair", near + e * .72, T - 1.05, (0, 1), .5, .5)) or (put("desk", near + e * .36, T - .9, (-e, 0), 1.2, .6) and put("chair", near + e * .98, T - .9, (-e, 0), .5, .5))
                put("cupboard", far - e * .5, .3, (0, 1), .9, .45) or put("cupboard", far - e * .3, .55, (-e, 0), .9, .45)
            elif k == "toilets":
                y = T - .83
                for j in range(int((L - .2) / 1.02)): put("stall", .62 + j * 1.02, y, (0, -1), 1.0, 1.5)
                for j in range(int((T - 2.2) / .8)): put("basin", far - e * .28, .5 + j * .8, (-e, 0), .75, .5)
            else:
                for j in range(int((L - .2) / 1.05)): put("store", .62 + j * 1.05, T - .28, (0, -1), 1.0, .45)
            o["f"] = F
        R.append(o)
    out[str(l)] = R; win[str(l)] = WN
w["palash"] = out; w["hostel"] = dict(entry=[list(e) for e in ENTRY], stairs=stairs, win=win)
json.dump(w, open(W, "w"), separators=(",", ":")); print(st, {l: len(r) for l, r in out.items()}, os.path.getsize(W) // 1024, "KB")
