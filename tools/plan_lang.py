"""Reads the small language the hand-traced floor plans are written in (vindhya_plan.py, nilgiri_plan.py, himalaya_plan.py).
Lines:  H v u0 u1 | doors     wall along u          V u v0 v1 | doors     wall along v          door = centre, or centre/width, with "o" for an opening without a door
        P u,v u,v ...         curved or slanting wall        G u v w      gap in a P wall        C u v [w d]  column (C u v w: a round one)
        @A6                   block the next rooms are in    R u v kind name|number              S u0 v0 u1 v1 axis side [well [1 = up on the other side [1 = stands free, with railings all round]]]   staircase to the next floor (well -1: one straight flight with a landing half way, starting at that side)
Seats:  X u v  this room's furniture is all listed here      K axis sign first step rows | u,u,u u,u  rows of chairs with desks (k: chairs only) facing +/- axis
        Y u v deg  three desks round a point      D u v w d n [deg]  table with n chairs a side      O u v n  round table      F kind u v deg [sx sz]      B u v w d  bookshelf
        Q u v w [n]  square table with n (2) chairs on every side      L u0 v0 u1 v1 n side  n chairs in a line, facing its left (1) or right (-1)      J ... the same with writing desks
A floor drawn on a slightly different grid passes fit = (a, b, c, d): u' = a u + b, v' = c v + d. Staircases are always given on the building's own grid."""
import math
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely.affinity import affine_transform

def parse(text, T=.14, fit=None):
    """-> walls (one shape), doors [u, v, width, thickness, axis], rooms, stairs, columns"""
    W, cut, doors, rooms, st, cols, gaps, curved = [], [], [], [], [], [], [], []; blk = ""
    for ln in text.splitlines():
        if not ln.strip() or ln[0] == "#": continue
        k = ln.split()
        if k[0] in "HV" and len(k[0]) == 1:
            a, _, d = ln[2:].partition("|"); c, p, q = map(float, a.split()); u = k[0] == "H"
            W.append(box(p - T / 2, c - T / 2, q + T / 2, c + T / 2) if u else box(c - T / 2, p - T / 2, c + T / 2, q + T / 2))
            for t in d.split():
                o = t.endswith("o"); t = t.rstrip("o"); s, _, w = t.partition("/"); s = float(s); w = float(w or .95); assert p < s < q, ln
                cut.append(box(s - w / 2, c - .2, s + w / 2, c + .2) if u else box(c - .2, s - w / 2, c + .2, s + w / 2))
                doors.append([round(s if u else c, 2), round(c if u else s, 2), w, T, k[0] == "H" and "u" or "v"] + (["open"] if o else []))
        elif k[0] == "P": curved.append(LineString([tuple(map(float, p.split(","))) for p in k[1:]]).buffer(.06, cap_style=2, join_style=1, quad_segs=2))
        elif k[0] == "G": gaps.append(Point(float(k[1]), float(k[2])).buffer(float(k[3]) / 2 + .02))
        elif k[0] == "C": cols.append([float(k[1]), float(k[2]), float(k[3]), float(k[3]), 1] if len(k) == 4 else [float(k[1]), float(k[2]), *(map(float, k[3:5]) if len(k) > 3 else (.32, .5)), 0])
        elif k[0] == "S": st.append([*map(float, k[1:5]), k[5], int(k[6]), *map(float, k[7:10])])
        elif k[0][0] == "@": blk = k[0][1:]
        elif k[0] == "R":
            n, _, num = ln.split(None, 4)[4].partition("|"); rooms.append([n, ((blk + "-" if blk else "") + num.replace(" ", "")) if num else "", float(k[1]), float(k[2]), k[3]])
        else: raise ValueError(ln)
    walls = unary_union([unary_union(W).difference(unary_union(cut)), unary_union(curved).difference(unary_union(gaps))])
    if fit:
        a, b, c, d = fit; walls = affine_transform(walls, [a, 0, 0, c, b, d])
        for q in doors + cols: q[0], q[1] = round(a * q[0] + b, 2), round(c * q[1] + d, 2)
        for q in rooms: q[2], q[3] = round(a * q[2] + b, 2), round(c * q[3] + d, 2)
    return walls, doors, rooms, st, cols

def seats(text, fit=None):
    """-> furniture as sets that stand or go together: [kind, u, v, facing, width scale, depth scale], shelves, and a point in each room that is listed in full"""
    sets, shelves, full = [], [], []; at = lambda u, v, a, d: (u + math.cos(a) * d, v + math.sin(a) * d)
    for ln in text.splitlines():
        k = ln.split()
        if not k or k[0][0] == "@": continue
        if k[0] in "Kk":
            a, _, g = ln.partition("|"); _, ax, sg, p, st, n = a.split(); f = (0 if ax == "u" else math.pi / 2) + (0 if sg == "+" else math.pi); st = float(st) * 1.0
            for q in range(int(n)):
                for grp in g.split():
                    P = [float(x) for x in grp.split(",")]; c = float(p) + st * q; w = P[-1] - P[0] + .74; m = (P[0] + P[-1]) / 2; uv = (lambda x: (c, x)) if ax == "u" else (lambda x: (x, c))
                    sets.append([["chair", *uv(x), f, 1, 1] for x in P] + ([["cdesk", *at(*uv(m), f, .52), f, round(w / 1.2, 3), 1]] if k[0] == "K" else []))
            continue
        if k[0] == "F": u, v, a = map(float, k[2:5]); sets.append([[k[1], u, v, math.radians(a), *(map(float, k[5:7]) if len(k) > 5 else (1, 1))]]); continue
        x = list(map(float, k[1:]))
        if k[0] in "LJ":
            u0, v0, u1, v1, n, s = x; a = math.atan2(v1 - v0, u1 - u0) + s * math.pi / 2; n = int(n)
            for j in range(n):
                t = j / max(1, n - 1); u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t; sets.append([["chair", u, v, a, 1, 1]] + ([["cdesk", *at(u, v, a, .52), a, .5, 1]] if k[0] == "J" else []))
            continue
        if k[0] == "Q":
            u, v, w = x[:3]; n = int(x[3]) if len(x) > 3 else 2
            sets.append([["mtable", u, v, 0, w, w]] + [["chair", *at(*at(u, v, g, w / 2 + .3), g + math.pi / 2, (j - (n - 1) / 2) * w / n), g + math.pi, 1, 1] for q in range(4) for g in [q * math.pi / 2] for j in range(n)]); continue
        if k[0] == "X": full.append(x)
        elif k[0] == "B": shelves.append(x)
        elif k[0] == "Y": sets.append([t for j in range(3) for b in [math.radians(x[2] + 120 * j)] for t in (["work", *at(x[0], x[1], b, .73), b + math.pi, .98, 1], ["chair", *at(x[0], x[1], b, 1.38), b + math.pi, 1, 1])])
        elif k[0] == "O": sets.append([["rtable", x[0], x[1], 0, 1, 1]] + [["chair", *at(x[0], x[1], b, .74), b + math.pi, 1, 1] for j in range(int(x[2])) for b in [2 * math.pi * j / x[2]]])
        elif k[0] == "D":
            u, v, w, d, n = x[:5]; g = math.radians(x[5]) if len(x) > 5 else 0; T = [["mtable", u, v, g + math.pi / 2, w, d]]
            for j in range(int(n)):
                for e in (-1, 1): c = at(*at(u, v, g, (j - (n - 1) / 2) * w / n), g + math.pi / 2, e * (d / 2 + .3)); T.append(["chair", *c, g - e * math.pi / 2, 1, 1])
            sets.append(T)
        else: raise ValueError(ln)
    if fit:
        a, b, c, d = fit
        for t in [t for q in sets for t in q]: t[1], t[2] = a * t[1] + b, c * t[2] + d
        for q in shelves + full: q[0], q[1] = a * q[0] + b, c * q[1] + d
    return sets, shelves, full
