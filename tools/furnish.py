"""Furnishes the three CAD buildings. Every floor is drawn on a 5 cm grid with its doors shut, which splits it into rooms; each room then gets the
furniture its label calls for, set against its real walls and clear of its doors. Chairs the plans draw without a desk get one, or go.
A last pass takes furniture out again wherever it would cut a room off. Reads tools/cache/floors_tidy.json, writes public/data/floors.json."""
import json, math, os, re, sys, numpy as np, cv2
from multiprocessing import Pool
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "cache", "floors_tidy.json"); OUT = os.path.join(HERE, "..", "public", "data", "floors.json")
S = .05; DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]
# whose room it is says nothing about its furniture: "Library Work Room" is a work room
OWNER = re.compile(r"^(power research center|library|director's( office)?|administrative office|outreach|product design|lecture hall|seminar hall|video conference) (?=cabin|front desk|work room|ac room|lobby|ante|conference|waiting|meeting|store|stage)")
def kind(name, cat, area):
    n = OWNER.sub("", name.lower())
    if cat == "lift" or cat == "atm": return cat
    if re.search(r"toilet|wash ?room|rest ?room", n): return "toilet"
    if re.search(r"stair|corridor|lobby|passage|foyer|void|shaft|duct|stage|green room|ante|vacant|open to|terrace|balcony|sit-out|court\b|courtyard|open space", n): return "none"
    if cat == "lab" and re.search(r"\blab\b|workstations|research center", n): return "open"   # "Building Control Lab" is no switch room
    if re.search(r"data cent|server|network|(?<!i-)hub", n): return "rack"
    if re.search(r"ahu|ups|electric|panel|power|ac room|dg |battery|lt room|control", n): return "power"
    if re.search(r"store|storage|janitor|record(?!ing)|xerox|godown|service room", n) or cat == "utility": return "store"
    if re.search(r"cabin|office|admin|director|dean|registrar|manager|secretary|accounts", n): return "office" if area < 34 else "open"
    if "seating" in n: return "seat"
    if re.search(r"pantry|kitchen", n): return "pantry"
    if re.search(r"cafe|canteen|dining|lounge", n): return "cafe"
    if re.search(r"librar|reading", n): return "library"
    if re.search(r"reception|front desk|^desk|help ?desk|waiting", n): return "reception"
    if cat == "entrance": return "none"
    if re.search(r"class|lecture|seminar|auditorium|tutorial|training", n) or cat == "classroom": return "class" if area > 22 else "meeting"
    if re.search(r"confer|meeting|discuss|interview|board", n) or cat == "meeting": return "meeting" if area < 90 else "class"
    if cat == "office": return "office" if area < 34 else "open"
    if cat == "food": return "pantry"
    if cat == "library": return "library"
    return "office" if area < 13 and cat != "lab" else "open"
SOFT = {"basin", "counter"}   # rather not under a window: they carry a mirror or wall cabinets
TALL = {"cupboard", "store", "rack", "books", "fridge", "epanel"}
def floor(a):
    key, f, stairs, entries = a; P = np.array([p for q in f["slab"] for p in q[0]]); o = P.min(0) - 1; sz = np.ceil((P.max(0) + 1 - o) / S).astype(int); shape = (sz[1], sz[0]); px = lambda u, v: (int(round((u - o[0]) / S)), int(round((v - o[1]) / S)))
    def fill(polys):
        m = np.zeros(shape, np.uint8)
        for q in polys:
            t = np.zeros(shape, np.uint8) if len(q) > 1 else m; cv2.fillPoly(t, [np.array([px(*p) for p in r], np.int32) for r in q], 1)
            if t is not m: m |= t
        return m.astype(bool)
    rect = lambda u, v, w, d: [[[u - w / 2, v - d / 2], [u + w / 2, v - d / 2], [u + w / 2, v + d / 2], [u - w / 2, v + d / 2]]]
    def rot(u, v, w, d, deg): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return [[[u + c * x - s * y, v + s * x + c * y] for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]]
    E = lambda L: fill(L) if L else np.zeros(shape, bool)
    slab = fill(f["slab"]) & fill(f["shape"]); wall = E(f["walls"]) | E([rect(*c[:4]) for c in f["cols"]]) | ~slab; solid = wall | E([rect(s[0], s[1], s[2], s[3]) for s in f["shelves"]])
    # the outer walls stand .36 m inside the outline; open railings take no room
    edge = np.zeros(shape, np.uint8); railed = lambda m: any(np.hypot(*(m - (np.array(q[:2]) + np.clip(np.dot(m - q[:2], np.subtract(q[2:], q[:2])) / max(1e-9, np.dot(np.subtract(q[2:], q[:2]), np.subtract(q[2:], q[:2]))), 0, 1) * np.subtract(q[2:], q[:2])))) < .3 for q in f.get("rail", []))
    for q in f["shape"]:
        for r in q:
            for a_, b_ in zip(r, r[1:] + r[:1]):
                if not railed((np.array(a_) + b_) / 2): cv2.line(edge, px(*a_), px(*b_), 1, int(round(.7 / S)))
    outer = edge.astype(bool) | ~slab; bare = solid.copy(); wall |= edge.astype(bool) & slab; solid |= wall   # bare: without the outer walls' thickness, which does not stop a walker
    dr = [rect(d[0], d[1], *((d[2] + .3, max(d[3], .2)) if d[4] == "u" else (max(d[3], .2), d[2] + .3))) for d in f["doors"]]; shut = E(dr)
    # keep doorways, stairs and building entrances clear
    keep = E([rect(d[0], d[1], *((d[2] + .15, 2.3) if d[4] == "u" else (2.3, d[2] + .15))) for d in f["doors"]] + [rect((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, abs(q[2] - q[0]) + 2.6, abs(q[3] - q[1]) + 2.6) for q in stairs] + [rect(e[0], e[1], 4.4, 4.4) for e in entries])
    # rooms: what is left when every opening narrower than 1.1 m counts as shut, grown back to the walls
    op = slab & ~solid & ~shut; core, nc = nd.label(cv2.erode(op.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))); dc, (jy, jx) = nd.distance_transform_edt(core == 0, return_indices=True); lab = np.where(op & (dc * S < .85), core[jy, jx], 0); rest, nr_ = nd.label(op & (lab == 0)); ra = np.bincount(rest.ravel()) * S * S; ra[0] = 0; big_ = ra > 1.6; lab = np.where(big_[rest], rest + nc, lab); d3, (ky, kx) = nd.distance_transform_edt(lab == 0, return_indices=True); lab = np.where(op & (lab == 0) & (d3 * S < .8), lab[ky, kx], lab); n = nc + nr_; area = np.bincount(lab.ravel(), minlength=n + 1) * S * S; busy = E([rot(*t) for t in f["tables"]])
    owner = {}; dist, (iy, ix) = nd.distance_transform_edt(lab == 0, return_indices=True)
    for i, r in enumerate(f["rooms"]):
        x, y = px(r[2], r[3])
        if 0 <= x < shape[1] and 0 <= y < shape[0] and dist[y, x] * S < 1: owner.setdefault(int(lab[iy[y, x], ix[y, x]]), []).append(i)
    fit = []; chairs = []; tabs = [np.array(t[:2]) for t in f["tables"]]; free0 = slab & ~solid; stat = {}
    I = lambda m: np.pad(np.cumsum(np.cumsum(m, 0, dtype=np.int32), 1, dtype=np.int32), ((1, 0), (1, 0)))
    tight = cv2.erode((slab & ~solid).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); taken = busy.copy(); used = np.zeros(len(f["chairs"]), bool); C0 = np.array([c[:2] for c in f["chairs"]]) if f["chairs"] else np.zeros((0, 2))
    groups = {}
    def paint(u, v, w, d): x0, y0 = px(u - w / 2, v - d / 2); x1, y1 = px(u + w / 2, v + d / 2); taken[max(0, y0):y1, max(0, x0):x1] = True
    def is_free(m, u, v, w, d): x0, y0 = px(u - w / 2, v - d / 2); x1, y1 = px(u + w / 2, v + d / 2); return x0 >= 0 and y0 >= 0 and x1 < shape[1] and y1 < shape[0] and bool((m[y0:y1, x0:x1] & ~taken[y0:y1, x0:x1]).all())
    class Room:
        def __init__(s, mask, g):
            ys, xs = np.nonzero(mask); s.g = g; s.y0, s.x0 = max(0, ys.min() - 8), max(0, xs.min() - 8); s.sl = (slice(s.y0, ys.max() + 9), slice(s.x0, xs.max() + 9)); s.m = mask[s.sl]; s.ok = s.m & tight[s.sl]; s.nodoor = ~keep[s.sl]; s.wall = wall[s.sl]; s.items = 0; s.IW = I(s.wall); s.IO = I(outer[s.sl]); s.area = s.m.sum() * S * S; s.lo = (o[0] + xs.min() * S, o[1] + ys.min() * S); s.hi = (o[0] + xs.max() * S, o[1] + ys.max() * S); s.c = ((s.lo[0] + s.hi[0]) / 2, (s.lo[1] + s.hi[1]) / 2); s.big = max(1, len(xs))
        # put a set of furniture against a wall. parts: (kind, sideways, out from the wall to its reference point, turned round, size sideways, size out)
        def wall_set(s, parts, w, d, near=None, front=.0, back=.8, limit=1, spread=0):
            done = 0; last = near; tall = any(p[0] in TALL or p[0] in SOFT for p in parts); soft = any(p[0] in SOFT for p in parts)   # tall things keep off the outer walls, where the windows are
            for _ in range(limit):
                A = s.ok & s.nodoor & ~taken[s.sl]; IA = I(A); best = None; W, D, B = round(w / S), round((d + front) / S), 3
                for q, (fu, fv) in enumerate(DIRS):
                    h, wd = (D, W) if fv else (W, D)
                    if IA.shape[0] <= h + B or IA.shape[1] <= wd + B: continue
                    full = (IA[h:, wd:] - IA[:-h, wd:] - IA[h:, :-wd] + IA[:-h, :-wd]) == h * wd; Y, X = np.nonzero(full)
                    if not len(Y): continue
                    if (fu, fv) == (0, 1): y0, y1, x0, x1 = Y - B, Y, X, X + wd
                    elif (fu, fv) == (0, -1): y0, y1, x0, x1 = Y + h, Y + h + B, X, X + wd
                    elif (fu, fv) == (1, 0): y0, y1, x0, x1 = Y, Y + h, X - B, X
                    else: y0, y1, x0, x1 = Y, Y + h, X + wd, X + wd + B
                    H_, W_ = s.IW.shape; good = (y0 >= 0) & (x0 >= 0) & (y1 < H_) & (x1 < W_); y0, y1, x0, x1, Y, X = (z[good] for z in (y0, y1, x0, x1, Y, X)); strip = s.IW[y1, x1] - s.IW[y0, x1] - s.IW[y1, x0] + s.IW[y0, x0]; g2 = strip >= back * W * B * .66
                    Y, X = Y[g2], X[g2]
                    if not len(Y): continue
                    cu, cv = o[0] + (s.x0 + X + wd / 2) * S, o[1] + (s.y0 + Y + h / 2) * S; sc = np.zeros(len(Y)) if last is None else np.hypot(cu - last[0], cv - last[1]) * (-1 if spread else 1)
                    if last is None: sc = -np.hypot(cu - s.c[0], cv - s.c[1])
                    if tall: y0, y1, x0, x1 = (z[g2] for z in (y0, y1, x0, x1)); at_win = (s.IO[y1, x1] - s.IO[y0, x1] - s.IO[y1, x0] + s.IO[y0, x0]) >= .4 * W * B; sc = sc + 40 * at_win
                    j = int(np.argmin(sc))
                    if best is None or sc[j] < best[0]: best = (sc[j], cu[j], cv[j], fu, fv, bool(tall and at_win[j]))
                if best is None or best[5] and not soft and (done or s.items): break
                _, cu, cv, fu, fv, _w = best; bu, bv = cu - fu * (d + front) / 2, cv - fv * (d + front) / 2; su, sv = -fv, fu; T = []
                for k, a_, b_, turn, *z in parts: T.append([k, bu + su * a_ + fu * b_, bv + sv * a_ + fv * b_, math.atan2(-fv, -fu) if turn else math.atan2(fv, fu), *(z or [1, 1])])
                s.add(T); m_ = (bu + fu * d / 2, bv + fv * d / 2); paint(m_[0], m_[1], *((w, d) if fv else (d, w))); s.nodoor &= True; done += 1; last = (cu, cv)
                # floor in front stays open
                if front: q0 = (bu + fu * (d + front / 2), bv + fv * (d + front / 2)); aisle.append((q0[0], q0[1], *((w, front) if fv else (front, w))))
            return done
        def free_set(s, parts, w, d, limit=1, near=None, dirs=(0, 1), gap=.0):
            done = 0
            for _ in range(limit):
                A = s.ok & s.nodoor & ~taken[s.sl]; IA = I(A); best = None
                for q in dirs:
                    fu, fv = DIRS[q]; W, D = round(w / S), round(d / S); h, wd = (D, W) if fv else (W, D)
                    if IA.shape[0] <= h or IA.shape[1] <= wd: continue
                    Y, X = np.nonzero((IA[h:, wd:] - IA[:-h, wd:] - IA[h:, :-wd] + IA[:-h, :-wd]) == h * wd)
                    if not len(Y): continue
                    cu, cv = o[0] + (s.x0 + X + wd / 2) * S, o[1] + (s.y0 + Y + h / 2) * S; n0 = near or s.c; sc = np.hypot(cu - n0[0], cv - n0[1]); j = int(np.argmin(sc))
                    if best is None or sc[j] < best[0]: best = (sc[j], cu[j], cv[j], fu, fv)
                if best is None: break
                _, cu, cv, fu, fv = best; su, sv = -fv, fu
                s.add([[k, cu + su * a_ + fu * b_, cv + sv * a_ + fv * b_, math.atan2(fv, fu) + t_, *(z or [1, 1])] for k, a_, b_, t_, *z in parts]); paint(cu, cv, *((w, d) if fv else (d, w))); done += 1
            return done
        def add(s, T): groups.setdefault(s.g, []).append(T); s.items += 1
    aisle = []
    # sets traced from the drawing (tools/vindhya_plan.py); a room listed in full gets nothing else
    full = {int(lab[iy[y, x], ix[y, x]]) for x, y in (px(*q) for q in f.pop("full", []))}; inroom = lambda q: (lambda p: 0 <= p[0] < shape[1] and 0 <= p[1] < shape[0] and int(lab[iy[p[1], p[0]], ix[p[1], p[0]]]) in full)(px(q[0], q[1]))
    if full: f["chairs"] = [c for c in f["chairs"] if not inroom(c)]; f["tables"] = [t for t in f["tables"] if not inroom(t)]; C0 = np.array([c[:2] for c in f["chairs"]]) if f["chairs"] else np.zeros((0, 2)); used = np.zeros(len(f["chairs"]), bool)
    for q, T in enumerate(f.pop("fixed", [])):
        groups.setdefault(-100000 - q, []).append([list(t) for t in T])
        for t in T: paint(t[1], t[2], .8, .8)
    def note(k, r): stat[k] = stat.get(k, 0) + 1
    DESK = [("work", 0, .36, 1), ("chair", 0, 1.0, 1)]
    def furnish(m, k, r, gi, gents, single):
        if full and int(np.bincount(lab[m]).argmax()) in full: return
        R = Room(m, gi); A = R.area; inside = [i for i in range(len(C0)) if not used[i] and (lambda p: 0 <= p[0] < shape[1] and 0 <= p[1] < shape[0] and m[p[1], p[0]])(px(*C0[i]))]; tin = [t for t in f["tables"] if (lambda p: 0 <= p[0] < shape[1] and 0 <= p[1] < shape[0] and m[p[1], p[0]])(px(t[0], t[1]))]; note(k, r)
        # chairs the plans draw: keep the ones at a table, give the others a desk where one fits
        kept = 0; near_t = lambda c: min(((max(abs(c[0] - t[0]) - (t[2] if t[4] % 180 == 0 else t[3]) / 2, abs(c[1] - t[1]) - (t[3] if t[4] % 180 == 0 else t[2]) / 2), t) for t in tin), key=lambda q: q[0], default=(9, None))
        for i in inside:
            used[i] = True; c = f["chairs"][i]; d_, t = near_t(c)
            if k in ("none", "reception", "library", "cafe", "pantry", "class", "meeting", "open", "office") and t is not None and d_ < .75:
                a_ = c[2]
                if a_ == 9: x, y = t[0] - c[0], t[1] - c[1]; w_, h_ = (t[2], t[3]) if t[4] % 180 == 0 else (t[3], t[2]); a_ = (math.pi / 2 if y > 0 else -math.pi / 2) if abs(y) - h_ / 2 > abs(x) - w_ / 2 else (0 if x > 0 else math.pi)
                kept += 1; scr = 1 if k == "open" and d_ < .5 and t[2] * t[3] < 6 else 0; chairs.append([c[0], c[1], round(a_, 2), scr]); paint(c[0], c[1], .5, .5); continue
            if k not in ("class", "open") or c[2] == 9: continue
            a_ = c[2]; q = round(a_ / (math.pi / 2)) % 4; fu, fv = DIRS[q]; off = abs((a_ - q * math.pi / 2 + math.pi) % (2 * math.pi) - math.pi)
            if off > .15 or k == "meeting": continue
            su, sv = -fv, fu; side = [abs((p[0] - c[0]) * su + (p[1] - c[1]) * sv) for j, p in enumerate(C0) if j != i and abs((p[0] - c[0]) * fu + (p[1] - c[1]) * fv) < .3 and np.hypot(*(p - C0[i])) < 1.6]; wd = max(.62, min([1.3 if k == "open" else 1.2] + side)); kd, dp, at = ("work", .68, .64) if k == "open" else ("cdesk", .45, .52)
            for wd in (wd, .8, .62):
                cu, cv = c[0] + fu * at, c[1] + fv * at
                if is_free(m & tight & ~keep, cu, cv, *((wd - .04, dp) if fv else (dp, wd - .04))) and is_free(m & tight, c[0], c[1], .4, .4): break
            else: continue
            R.add([[kd, cu, cv, a_, round(wd / (1.3 if k == "open" else 1.2), 3), 1], ["chair", c[0], c[1], a_, 1, 1]]); paint(cu, cv, *((wd, dp) if fv else (dp, wd))); paint(c[0], c[1], .5, .5); kept += 1
        near = (r[2], r[3]) if r else None
        if k == "office":
            if not kept: R.wall_set([("desk", 0, 1.15, 0), ("chair", 0, .5, 0), ("chair", -.35, 1.85, 1), ("chair", .35, 1.85, 1)], 1.5, 2.2, front=.4) or R.wall_set([("desk", 0, 1.1, 0), ("chair", 0, .48, 0), ("chair", 0, 1.75, 1)], 1.3, 2.05, front=.2) or R.wall_set([("desk", 0, .32, 1), ("chair", 0, .95, 1)], 1.25, 1.25, front=.3)
            R.wall_set([("cupboard", 0, 0, 0)], .95, .47, front=.6, limit=1 if A < 16 else 2)
            if A > 9: R.wall_set([("books", 0, 0, 0)], 1.02, .36, front=.6)
            if A > 15: R.wall_set([("pot", 0, .25, 0)], .5, .5)
            if A > 20: R.wall_set([("sofa", 0, 0, 0)], 1.8, .85, front=.7)
        elif k == "open":
            want = int(min(60, A / 4.6)) - kept
            if want > 0: want -= R.wall_set(DESK, 1.32, 1.3, front=.55, limit=want, back=.6)
            if want > 1 and A > 30:
                for wd in (4, 3, 2):
                    parts = [p for j in range(wd) for e, t in ((1, math.pi), (-1, 0)) for p in (("work", (j - (wd - 1) / 2) * 1.31, e * .345, t), ("chair", (j - (wd - 1) / 2) * 1.31, e * .98, t))]
                    while want > wd:
                        if not R.free_set(parts, wd * 1.31 + .9, 3.5): break
                        want -= 2 * wd
            R.wall_set([("cupboard", 0, 0, 0)], .95, .47, front=.6, limit=1 + int(A / 45))
            if A > 40: R.wall_set([("cooler", 0, 0, 0)], .5, .5, front=.6)
        elif k == "class":
            if kept < 6 and len(tin) < 3:
                L = (R.hi[0] - R.lo[0], R.hi[1] - R.lo[1]); q = 0 if L[0] > L[1] else 1; fu, fv = DIRS[q]; ln, wd = L[q], L[1 - q]; cols = int((wd - 1.2) / 1.45); rows = int((ln - 3.2) / 1.35)
                for i in range(max(0, rows)):
                    for j in range(max(0, cols)):
                        a_, b_ = (j - (cols - 1) / 2) * 1.45, ln / 2 - 2.9 - i * 1.35; cu, cv = R.c[0] + (fu * b_ if fu else a_), R.c[1] + (fv * b_ if fv else a_); hu, hv = cu - fu * .52, cv - fv * .52
                        if is_free(m & tight & ~keep, (cu + hu) / 2, (cv + hv) / 2, *((1.2, 1.0) if fv else (1.0, 1.2))): R.add([["cdesk", cu, cv, math.atan2(fv, fu), 1, 1]] + [["chair", hu + (0 if fu else e * .3), hv + (e * .3 if fu else 0), math.atan2(fv, fu), 1, 1] for e in (-1, 1)]); paint((cu + hu) / 2, (cv + hv) / 2, *((1.2, 1.05) if fv else (1.05, 1.2)))
                p = (R.c[0] + fu * (ln / 2 - 1.1) + (0 if fu else wd * .28), R.c[1] + fv * (ln / 2 - 1.1) + (wd * .28 if fu else 0))
                if is_free(m & tight & ~keep, *p, .7, .7): R.add([["podium", *p, math.atan2(-fv, -fu), 1, 1]]); paint(*p, .7, .7)
            R.wall_set([("cupboard", 0, 0, 0)], .95, .47, front=.6)
        elif k == "meeting":
            if not tin:
                for ln, wd in ((4.2, 1.3), (3.4, 1.2), (2.6, 1.1), (1.8, 1.0), (1.2, .9)):
                    nS = max(1, int(ln / .72)); parts = [("mtable", 0, 0, 0, ln, wd)] + [("chair", (j - (nS - 1) / 2) * ln / nS, e * (wd / 2 + .3), 0 if e < 0 else math.pi) for j in range(nS) for e in (-1, 1)] + ([("chair", e * (ln / 2 + .3), 0, -math.pi / 2 if e > 0 else math.pi / 2) for e in (-1, 1)] if ln > 2 else [])
                    if R.free_set(parts, ln + (1.4 if ln > 2 else .2), wd + 1.5): break
            R.wall_set([("cupboard", 0, 0, 0)], .95, .47, front=.6)
            if A > 14: R.wall_set([("pot", 0, .25, 0)], .5, .5)
        elif k == "toilet":
            acc = "access" in (r[0].lower() if r else ""); R.wall_set([("stall", 0, 0, 0)], 1.02, 1.55, front=.75, limit=1 if acc or A < 6 else min(7, int(A / 3.6))) or R.wall_set([("stall", 0, 0, 0, .86, 1)], .88, 1.52, front=.4, limit=max(1, min(4, int(A / 4))), back=.5); R.wall_set([("basin", 0, 0, 0)], .78, .5, front=.65, limit=1 if A < 7 else min(4, int(A / 6)))
            if gents and A > 7: R.wall_set([("urinal", 0, 0, 0)], .75, .42, front=.65, limit=min(5, int(A / 5)))
        elif k in ("pantry", "cafe"):
            R.wall_set([("counter", 0, 0, 0)], 1.2, .62, front=.7, limit=2 if A < 14 else 4); R.wall_set([("fridge", 0, 0, 0)], .7, .68, front=.6); R.wall_set([("cooler", 0, 0, 0)], .48, .5, front=.6)
            if A > 12 and not tin: R.free_set([("rtable", 0, 0, 0)] + [("chair", math.sin(t) * .72, -math.cos(t) * .72, -t) for t in (0, math.pi / 2, math.pi, -math.pi / 2)], 2.1, 2.1, limit=min(14, int(A / 9)))
        elif k == "library":
            if not f["shelves"]: R.free_set([("books", (j - 1.5) * 1.0, e * .0, 0 if e > 0 else math.pi) for j in range(4) for e in (-1, 1)], 5.4, 1.9, limit=int(A / 24)); R.wall_set([("books", 0, 0, 0)], 1.0, .36, front=.8, limit=int(A / 9))
            if not tin: R.free_set([("mtable", 0, 0, 0, 2.2, 1.0)] + [("chair", (j - 1) * .7, e * .8, 0 if e < 0 else math.pi) for j in range(3) for e in (-1, 1)], 2.8, 2.6, limit=int(A / 26))
        elif k == "reception":
            R.free_set([("reception", 0, 0, 0), ("chair", 0, -.62, 0)], 2.9, 2.2, near=near, dirs=(0, 1, 2, 3)); R.wall_set([("sofa", 0, 0, 0)], 1.8, .85, near=near, front=.8, limit=2); R.wall_set([("pot", 0, .25, 0)], .5, .5, near=near, limit=2)
        elif k == "seat":
            R.wall_set([("sofa", 0, 0, 0)], 1.8, .85, near=near, front=.9, limit=2 if A < 40 else 4); R.wall_set([("pot", 0, .25, 0)], .5, .5, near=near, limit=2)
            if A > 14: R.free_set([("rtable", 0, 0, 0)] + [("chair", math.sin(t) * .72, -math.cos(t) * .72, -t) for t in (0, math.pi / 2, math.pi, -math.pi / 2)], 2.1, 2.1, limit=min(4, int(A / 16)))
        elif k == "rack":
            R.free_set([("rack", (j - 1) * .62, 0, 0) for j in range(3)], 2.6, 2.4, limit=max(1, int(A / 11))); R.wall_set([("epanel", 0, 0, 0)], .85, .32, front=.7)
        elif k == "power": R.wall_set([("epanel", 0, 0, 0)], .84, .32, front=.8, limit=max(2, min(6, int(A / 4))))
        elif k == "store": R.wall_set([("store", 0, 0, 0)], 1.02, .47, front=.7, limit=max(1, min(10, int(A / 3))))
    dt = cv2.distanceTransform(np.pad(op, 1).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1] * S
    wide = nd.maximum(dt, lab, np.arange(n + 1)); passage = lambda A, h: A > 9 and (A / max(.3, 2 * h) ** 2 > 4.6 or 2 * h < 1.9)   # long and thin: a corridor, whatever number is written in it
    way = np.zeros(n + 1, bool)
    for q in stairs + entries:
        x, y = px((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) if len(q) > 5 and isinstance(q[4], str) else px(q[0], q[1]); way[np.unique(lab[max(0, y - 40):y + 41, max(0, x - 40):x + 41])] = True
    lift = []; order = sorted(owner.items(), key=lambda q: -area[q[0]]); halls = []
    for c, L in order:
        if c == 0: continue
        m = lab == c; A = area[c]
        drawn = sum(1 for t in f["tables"] if (lambda p: 0 <= p[0] < shape[1] and 0 <= p[1] < shape[0] and m[p[1], p[0]])(px(t[0], t[1]))) + sum(.25 for q in C0 if (lambda p: 0 <= p[0] < shape[1] and 0 <= p[1] < shape[0] and m[p[1], p[0]])(px(*q)))
        if passage(A, wide[c]) and drawn < 4 and len(L) == 1 and kind(f["rooms"][L[0]][0], f["rooms"][L[0]][4], A) in ("open", "office", "class", "meeting", "store"): continue
        ks = [kind(f["rooms"][i][0], f["rooms"][i][4], A / len(L)) for i in L]
        if len(L) == 1 and A < 420:
            r = f["rooms"][L[0]]; k = ks[0]
            if k == "lift":
                if A < 14: lift.append((c, L[0]))
                continue
            if A > 2.2 and k not in ("none", "atm"): furnish(m, k, r, c, "gents" in r[0].lower(), True)
        else: # several labels share one space: each gets what lies nearest to it
            if A / len(L) > 130: halls.append((m, L)); rad = 4.2; sel = [i for i, k in zip(L, ks) if k in ("reception", "cafe", "pantry", "library")]
            else: rad = 7.5; sel = L
            if not sel: continue
            ys, xs = np.nonzero(m); pt = np.array([px(f["rooms"][i][2], f["rooms"][i][3]) for i in L]); D = np.stack([(xs - p[0]) ** 2 + (ys - p[1]) ** 2 for p in pt]); own = D.argmin(0); mn = D.min(0)
            for j, i in enumerate(L):
                if i not in sel: continue
                q = (own == j) & (mn < (rad / S) ** 2); mm = np.zeros(shape, bool); mm[ys[q], xs[q]] = True
                if mm.sum() * S * S < 3: continue
                r = f["rooms"][i]; k = kind(r[0], r[4], mm.sum() * S * S)
                h_ = dt[mm].max()
                if passage(A, wide[c]) and re.match(r"room \d", r[0].lower()) and k == "open": continue      # a door number written in the corridor
                if k in ("open", "office", "class", "meeting", "store") and (2 * h_ < 2.9 or passage(A, wide[c]) and drawn / max(1, A / 60) < 2): continue
                if k not in ("none", "lift", "atm", "toilet"): furnish(mm, k, r, c * 1000 + i, False, False)
    # rooms the plans leave unnamed
    for c in range(1, n + 1):
        A = area[c]
        if c in owner or way[c] or A < 7 or A > 420 or 2 * wide[c] < 2.3 or passage(A, wide[c]): continue
        rim = nd.binary_dilation((lab == c)[::2, ::2], iterations=2); outside = (~slab)[::2, ::2]; walled = wall[::2, ::2] & slab[::2, ::2]
        if (rim & outside).sum() > .5 * (rim & walled).sum(): continue      # a ledge or terrace along the edge
        furnish(lab == c, "office" if A < 16 else "class" if A > 45 and c % 3 == 0 else "open", None, c, False, False)
    # lifts: steel doors across the opening, and the label moves out in front of them
    for c, i in lift:
        r = f["rooms"][i]; best = min(f["doors"], key=lambda d: (d[0] - r[2]) ** 2 + (d[1] - r[3]) ** 2, default=None)
        if best is None or math.hypot(best[0] - r[2], best[1] - r[3]) > 2.6: continue
        u = best[4] == "u"; e = (1 if best[1] > r[3] else -1) if u else (1 if best[0] > r[2] else -1); fu, fv = (0, e) if u else (e, 0); p = px(best[0] + fu * 1.0, best[1] + fv * 1.0)
        if not (0 <= p[0] < shape[1] and 0 <= p[1] < shape[0]) or not free0[p[1], p[0]]: continue
        fit.append(["lift", best[0] - fu * .02, best[1] - fv * .02, math.atan2(fv, fu), max(.75, best[2] / 1.1), 1]); best[5:] = [2]; r[2], r[3] = round(best[0] + fu * 1.0, 2), round(best[1] + fv * 1.0, 2); note("lift", r)
    # corridors and halls: a few benches, coolers and plants along the walls
    big = [c for c in range(1, n + 1) if area[c] > 45 and passage(area[c], wide[c]) or area[c] > 60 and (c in owner and any(lab_m is not None and lab_m[0][lab == c].any() for lab_m in halls))]
    for c in big:
        if c in full: continue
        R = Room(lab == c, -c); hall = area[c]
        for kd, w, d, cnt in (("cooler", .5, .5, hall / 260), ("sofa", 1.8, .85, hall / 130), ("pot", .5, .5, hall / 90)):
            for j in range(int(min(14, cnt)) + 1): 
                a_ = (j * .618 + .2) % 1; ys, xs = np.nonzero(R.m); z = int(a_ * (len(xs) - 1)); nr = (o[0] + (R.x0 + xs[z]) * S, o[1] + (R.y0 + ys[z]) * S); R.wall_set([(kd, 0, .25 if kd == "pot" else 0, 0)], w, d, near=nr, front=1.9)
    for i in np.nonzero(~used)[0]:
        c = f["chairs"][i]; t = min((max(abs(c[0] - t[0]) - t[2] / 2, abs(c[1] - t[1]) - t[3] / 2) for t in f["tables"]), default=9)
        if t < .75: chairs.append([c[0], c[1], c[2], 0])
    # nothing may cut a room off: a person (30 cm radius) must still get from the door to the label
    SZ = dict(desk=(1.2, .6, 1), work=(1.3, .68, 1), cdesk=(1.2, .45, 1), mtable=(1, 1, 1), rtable=(.9, .9, 1), cupboard=(.9, .45, 0), books=(1, .34, 0), basin=(.75, .5, 0), urinal=(.7, .4, 0), counter=(1.2, .6, 0), fridge=(.65, .65, 0), cooler=(.42, .4, 0), sofa=(1.7, .8, 0), rack=(.6, .9, 0), epanel=(.8, .28, 0), store=(1, .45, 0), podium=(.6, .5, 1), reception=(2.2, .7, 1), pot=(.4, .4, 1))
    def body(t):
        k, u, v, a_, sx, sz = t
        if k == "stall": x, y = -math.sin(a_), math.cos(a_); return [rot(u + math.cos(a_) * .75 + x * e * .49, v + math.sin(a_) * .75 + y * e * .49, .04, 1.5, math.degrees(a_) - 90) for e in (-1, 1)]
        if k not in SZ: return []
        w_, d_, c_ = SZ[k]; g = 0 if c_ else d_ / 2; return [rot(u + math.cos(a_) * g, v + math.sin(a_) * g, w_ * sx, d_ * sz, math.degrees(a_) - 90)]
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)); base = slab & ~bare & ~busy; cut = 0
    def reach(block): L2, _ = nd.label(cv2.erode((base & ~block).astype(np.uint8), disc)); return L2
    before = reach(np.zeros(shape, bool)); main = np.bincount(before.ravel()) * S * S; main[0] = 0; mains = [c for c in range(1, len(main)) if main[c] > 60 or c == main.argmax()]; M = np.isin(before, mains)   # wings that only meet by the stairs each count
    def joined(L):
        ok = []
        for c in mains: q = np.bincount(L[before == c].ravel()); q[0] = 0; ok.append(int(q.argmax()))
        return np.isin(L, [k for k in ok if k])
    # rooms traced in full keep every set as drawn: there the label moves to open floor instead
    drawn = np.isin(lab[iy, ix], list(full)) if full else np.zeros(shape, bool)
    if full:
        now0 = lz = reach(E([b for g in groups if g <= -100000 for T in groups[g] for t in T for b in body(t)])); now0 = joined(lz); room_ = cv2.filter2D(now0.astype(np.float32), -1, np.ones((53, 53), np.float32), borderType=cv2.BORDER_CONSTANT) * S * S
        Lz, nz = nd.label(drawn & M & ~now0 & (lz > 0)); az = np.bincount(Lz.ravel()) * S * S
        for z in range(1, nz + 1):
            if az[z] > 1.5: ys, xs = np.nonzero(Lz == z); print("  cut off by traced furniture", key, round(az[z], 1), "m2 near", round(o[0] + xs.mean() * S, 1), round(o[1] + ys.mean() * S, 1))
        for q in f["rooms"]:
            p = px(q[2], q[3])
            if not drawn[p[1], p[0]] or room_[p[1], p[0]] > 1.9 and now0[p[1], p[0]]: continue
            ys, xs = np.nonzero(now0 & (lab[iy, ix] == lab[iy[p[1], p[0]], ix[p[1], p[0]]]) & (room_ > 1.9))
            if not len(xs): print("  no clear standing place in", key, q[:4]); continue
            z = ((xs - p[0]) ** 2 + (ys - p[1]) ** 2).argmin(); q[2], q[3] = round(o[0] + float(xs[z]) * S, 2), round(o[1] + float(ys[z]) * S, 2)
    for _ in range(16):
        allg = [(g, j) for g in groups for j in range(len(groups[g]))]; L2 = reach(E([b for g, j in allg for t in groups[g][j] for b in body(t)])); now = joined(L2); lost = M & (L2 > 0) & ~now; Lb, nb = nd.label(lost); ar = np.bincount(Lb.ravel()) * S * S; bad = [z for z in range(1, nb + 1) if ar[z] > .25 and not drawn[Lb == z].all()]
        def roomy(r): # enough floor around the label to stand and turn, as much as the bare room allows
            p = px(r[2], r[3]); w = (slice(max(0, p[1] - 26), p[1] + 27), slice(max(0, p[0] - 26), p[0] + 27)); a0 = M[w].sum() * S * S; return a0 < .15 or now[w].sum() * S * S >= min(1.7, .62 * a0)
        labels = [i for i, r in enumerate(f["rooms"]) if not roomy(r) and not drawn[px(r[2], r[3])[1], px(r[2], r[3])[0]]]
        if not bad and not labels: break
        zone = cv2.dilate(np.isin(Lb, bad).astype(np.uint8), np.ones((37, 37), np.uint8)).astype(bool) & cv2.dilate(now.astype(np.uint8), np.ones((37, 37), np.uint8)).astype(bool)
        for i in labels: p = px(f["rooms"][i][2], f["rooms"][i][3]); zone[max(0, p[1] - 24):p[1] + 25, max(0, p[0] - 24):p[0] + 25] = True
        for g in [g for g in groups if g > -100000]:
            hit = [j for j, T in enumerate(groups[g]) if any((E([b]) & zone).any() for t in T for b in body(t))] if any(zone[max(0, px(t[1], t[2])[1] - 50):px(t[1], t[2])[1] + 50, max(0, px(t[1], t[2])[0] - 50):px(t[1], t[2])[0] + 50].any() for T in groups[g] for t in T) else []
            if hit: cut += 1; groups[g].pop(hit[-1])
    for g in groups:
        for T in groups[g]: fit += T
    f["chairs"] = chairs + [[t[1], t[2], t[3], 0] for t in fit if t[0] == "chair"]; f["chairs"] = [[round(c[0], 2), round(c[1], 2), round(c[2], 2), c[3]] for c in f["chairs"]]; f["fit"] = [[t[0], round(t[1], 2), round(t[2], 2), round(t[3], 3)] + ([] if t[4] == t[5] == 1 else [round(t[4], 3), round(t[5], 3)]) for t in fit if t[0] != "chair"]
    for t in f["fit"]:
        if t[0] in SOFT:
            y, x = px(t[1] - math.cos(t[3]) * .12, t[2] - math.sin(t[3]) * .12)[::-1]
            if 0 <= y < shape[0] and 0 <= x < shape[1] and outer[y, x]: t[0] += "w"
    # a board on the wall a class faces, before the windows only where nothing else is free (as CR-1's is drawn)
    doors_ = np.zeros(shape, bool)
    for d in f["doors"]: q = rect(d[0], d[1], *((d[2] + .5, 1.2) if d[4] == "u" else (1.2, d[2] + .5))); doors_ |= E([q])
    tallm = np.zeros(shape, bool)
    for t in f["fit"]:
        if t[0] in TALL: tallm |= E([rot(t[1] + math.cos(t[3]) * .3, t[2] + math.sin(t[3]) * .3, 1.1, .7, math.degrees(t[3]) - 90)])
    for c, idx in owner.items():
        r = f["rooms"][idx[0]]
        if kind(r[0], r[4], area[c]) != "class" or "uditorium" in r[0]: continue
        H_ = [q for q in f["chairs"] if (lambda p: 0 <= p[0] < shape[1] and 0 <= p[1] < shape[0] and lab[p[1], p[0]] == c)(px(q[0], q[1]))]
        if len(H_) < 8: continue
        n4 = [sum(math.cos(q[2] - g * math.pi / 2) > .8 for q in H_) for g in range(4)]; g = int(np.argmax(n4))
        if n4[g] < .6 * len(H_): stat["no front"] = stat.get("no front", 0) + 1; continue
        fu, fv = DIRS[g]; su, sv = -fv, fu; cu, cv = np.mean([q[0] for q in H_]), np.mean([q[1] for q in H_]); hit = None
        for off, wd, ow in [(o_, z_, w0) for z_, w0 in ((1, 0), (.62, 0), (1, 1)) for o_ in (0, .5, -.5, 1, -1, 1.5, -1.5, 2, -2, 2.6, -2.6, 3.2, -3.2)]:
            D_ = []
            for e in (-1.25 * wd, -.6 * wd, 0, .6 * wd, 1.25 * wd):
                a0, b0 = cu + su * (off + e), cv + sv * (off + e); z = 0; dd = None
                while z < 14:
                    p = px(a0 + fu * z, b0 + fv * z)
                    if not (0 <= p[0] < shape[1] and 0 <= p[1] < shape[0]): break
                    if wall[p[1], p[0]] or outer[p[1], p[0]]: dd = z; w_ = bool(outer[px(a0 + fu * (z + .1), b0 + fv * (z + .1))[1], px(a0 + fu * (z + .1), b0 + fv * (z + .1))[0]]); break
                    z += S
                if dd is None: break
                m_ = px(a0 + fu * (dd - .2), b0 + fv * (dd - .2))
                if w_ and not ow or doors_[m_[1], m_[0]] or tallm[m_[1], m_[0]]: dd = None; break
                D_.append(dd)
            if len(D_) == 5 and max(D_) - min(D_) < .12: hit = (cu + su * off + fu * (min(D_) - .01), cv + sv * off + fv * (min(D_) - .01), wd); break
        if hit: f["fit"].append(["board", round(hit[0], 2), round(hit[1], 2), round(math.atan2(-fv, -fu), 3)] + ([wd, 1] if wd < 1 else [])); note("board", r)
        else: note("board: no wall free", r); print("  no board:", key, r[:4])
    return key, f, stat, cut
if __name__ == "__main__":
    D = json.load(open(SRC)); jobs = []; only = sys.argv[1:]
    for b in D.values(): # rooms better not pointed out on a public map
        for q in b["floors"]:
            for r in q["rooms"]:
                if re.search(r"data cent|battery|locker|network|hub room|server|power|strong|ups\b|control room|panel", r[0], re.I): r[0], r[4] = "Service room", "utility"
    for id in D:
        for i, f in enumerate(D[id]["floors"]):
            st = list(f["up"]) + (D[id]["floors"][i - 1]["up"] if i else []); en = [e for e in D[id]["entry"] if (e[3] if len(e) > 3 else 0) == i]
            if id == "himalaya" and i < 4: en += [[-67.4, 1.2], [-119.4, 3.6], [-126.6, 3.8], [-92.3, 3.6]]
            if id == "himalaya" and i == 0: en += [[-28, 1.2], [-28, 3.2], [-110.2, 22.5]]
            if id == "vindhya" and i == 1: en += [[-0.64, -37.11]]
            jobs.append(((id, i), f, st, en))
    # floors that have not changed since the last run are taken from the cache
    import hashlib; me = open(os.path.abspath(__file__), "rb").read(); CA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", "furnished"); os.makedirs(CA, exist_ok=True)
    tag = lambda j: os.path.join(CA, "_".join(map(str, j[0])) + "_" + hashlib.md5(me + json.dumps(j[1:], sort_keys=True).encode()).hexdigest() + ".json"); tags = {j[0]: tag(j) for j in jobs}; todo = []
    for j in jobs:
        if os.path.exists(tags[j[0]]): D[j[0][0]]["floors"][j[0][1]] = json.load(open(tags[j[0]]))
        else: todo.append(j)
    print("unchanged floors", len(jobs) - len(todo)); jobs = todo
    with Pool(max(1, min(6, os.cpu_count() - 2))) as p:
        for (id, i), f, st, cut in p.imap_unordered(floor, jobs): D[id]["floors"][i] = f; [os.remove(os.path.join(CA, q)) for q in os.listdir(CA) if q.startswith(f"{id}_{i}_")]; json.dump(f, open(tags[(id, i)], "w")); print(id, i, st, "pieces", len(f["fit"]), "chairs", len(f["chairs"]), "taken out", cut, flush=True)
    # the standing lab signboards in the Kohli block (src/labs.js) keep their spots
    for f in D["himalaya"]["floors"][1:4]:
        near = lambda x, y: any(abs(x - u) < 1.5 and abs(y - v) < 1.2 for u in (-133.75, -112.75) for v in (.95, 4.1))
        f["fit"] = [t for t in f["fit"] if not near(t[1], t[2])]; f["chairs"] = [c for c in f["chairs"] if not near(c[0], c[1])]
    json.dump(D, open(OUT, "w"), separators=(",", ":")); print(os.path.getsize(OUT) // 1024, "KB")
