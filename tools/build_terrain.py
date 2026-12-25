"""Terrain: public elevation tiles (AWS Terrain Tiles, terrarium encoding) -> public/data/terrain.bin

The source is a ~30 m surface model, so it carries tree canopy and roofs. It is smoothed until only the lie of
the land is left, then every campus building, court, pool and plaza is levelled: each levelled pad gets one
height, and the ground between pads is the smoothest surface that joins them (a sparse least-squares solve).

The slope down to Bakul Nivas is steeper and sharper than that source can show, so it is laid out by hand in src/bakul.json
(from photos, the satellite image, the mapped steps and roads, and what people who live there say) on its own half-metre grid.

File: int16 centimetres above the reference height, outer 16 m grid, inner 4 m grid, 0.5 m Bakul patch, rows north to south.
"""
import json, math, os, sys, time, urllib.request
import numpy as np, scipy.ndimage as nd, scipy.sparse as sp, scipy.sparse.linalg as sl
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely import contains_xy
from PIL import Image

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = R + '/tools/cache/dem'; os.makedirs(D, exist_ok=True)
LAT, LON = 17.4455, 78.3490; KX, KY = 111320 * math.cos(math.radians(LAT)), 110540; Z = 14; N = 2 ** Z
fx = lambda e: ((LON + e / KX) + 180) / 360 * N
fy = lambda n: (1 - np.arcsinh(np.tan(np.radians(LAT + n / KY))) / math.pi) / 2 * N
X0, Y0 = int(fx(0)) - 1, int(fy(0)) - 1
def tile(x, y):
    f = f'{D}/{Z}_{x}_{y}.png'
    if not os.path.exists(f):
        open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png', headers={'User-Agent': 'terrain-fetch'}), timeout=30).read())
    a = np.asarray(Image.open(f).convert('RGB')).astype(float); return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
SM = float(os.environ.get("SM", 22))
M = np.vstack([np.hstack([tile(X0 + i, Y0 + j) for i in range(3)]) for j in range(3)])
px = 40075016.7 * math.cos(math.radians(LAT)) / N / 256
# canopy and roofs only ever add height: lean towards the lower envelope before smoothing
low = nd.percentile_filter(M, 35, size=5); S = nd.gaussian_filter(low, SM / px)
def dem(e, n): return nd.map_coordinates(S, [(fy(n) - Y0) * 256 - .5, (fx(e) - X0) * 256 - .5], order=1)

IX0, IX1, IN0, IN1, C = -704, 576, -624, 624, 4          # inner grid, metres east / north
OX0, OX1, ON0, ON1, B = -1760, 1648, -1552, 1472, 16      # outer grid
ox, on = np.arange(OX0, OX1 + 1, B), np.arange(ON1, ON0 - 1, -B); ix, iN = np.arange(IX0, IX1 + 1, C), np.arange(IN1, IN0 - 1, -C)
assert (IX0 - OX0) % B == 0 and (ON1 - IN1) % B == 0 and (IX1 - OX0) % B == 0 and (ON1 - IN0) % B == 0
OE, ONN = np.meshgrid(ox, on); O = dem(OE, ONN); IE, INN = np.meshgrid(ix, iN); d = dem(IE, INN)

w = json.load(open(R + '/public/data/world.json')); fl = json.load(open(R + '/public/data/floors.json')); pads = []
P = lambda r, b: Polygon(r).buffer(0).buffer(b, join_style=2)
def wp(i, u, v): x = w['xf'][i]; return (x['o'][0] + u * x['r'][0] + v * x['d'][0], x['o'][1] + u * x['r'][1] + v * x['d'][1])
sh = {i: unary_union([P([wp(i, *p) for p in s[0]], 0) for f in fl[i]['floors'] for s in f['shape']]) for i in fl}
street = LineString([wp('himalaya', u, 34) for u in (-150, 5)]).buffer(15, cap_style=2)
pads.append(unary_union([sh['himalaya'].buffer(3), sh['vindhya'].buffer(3.5), street])); pads.append(sh['nilgiri'].buffer(3.5))
INC = {'palash': 2, 'kadamba': 2, 'mess': 2, 'guest': 2, 'quarters': 2, 'small': 1.5, 'campus': 2, 'bakul': 2, 'kiosk': 4.5, 'shed': 2, 'construction': 1.5, 'nab': 2.5}
for b in w['b']:
    if b['name'] in ('Bakul Nivas', 'Bakul Mess'): continue   # in the hand-made low level below
    if b['k'] in INC and IX0 + 40 < b['rings'][0][0][0] < IX1 - 40 and IN0 + 40 < b['rings'][0][0][1] < IN1 - 40: pads.append(P(b['rings'][0], INC[b['k']]))
for p in w['pitch']: pads.append(P(p['r'], 1))
for r in w['water']: pads.append(P(r, 1.5))
for x, n, r in [(251, 46, 15), (272, 6, 7), (38, 62, 4)]: pads.append(Point(x, n).buffer(r))
for p in w['parts']:
    if p['part'] == 'porch' and p['id'] != 1573869800: pads.append(P(p['rings'][0], 1.5))
BK = json.load(open(R + '/src/bakul.json')); SE = BK['seats']; cx, cn = SE['c']; polar = lambda a, r: (cx + math.cos(math.radians(a)) * r, cn + math.sin(math.radians(a)) * r)
bak, mess = [Polygon(next(b for b in w['b'] if b['name'] == k)['rings'][0]).buffer(0) for k in ('Bakul Nivas', 'Bakul Mess')]
shuttle = [Polygon(p['r']) for p in w['pitch'] if p['s'] == 'badminton' and p['r'][0][1] > 290]
ra, rb = np.array(BK['road']['a'], float), np.array(BK['road']['b'], float); ru = (rb - ra) / np.hypot(*(rb - ra)); rq = np.array([-ru[1], ru[0]]) * (-1 if -ru[1] * .67 + ru[0] * .742 < 0 else 1)   # along the road, towards Bakul
low = unary_union([unary_union([bak, *shuttle]).convex_hull.buffer(1.1, join_style=2), mess.buffer(2.5, join_style=2), Point(-85, 280).buffer(8.6), LineString([(-109, 304), (-88, 285)]).buffer(5), LineString([(-72, 279), (-68.5, 273.5)]).buffer(3.2),
    Polygon([polar(a, SE['r0']) for a in np.linspace(SE['a0'], 292, 30)] + [(-94, 278), (-90, 284), (-104, 303), (-113, 302), (-120, 294), (-127, 287.5)])])
pads = [p for p in pads if not low.contains(p.centroid)]
court = P(next(p['r'] for p in w['pitch'] if p['n'] == 'BB Ground'), 1); hub = Point(*ra).buffer(5)
u = unary_union([p.buffer(.4) for p in pads]); comp = [g.buffer(-.4) for g in getattr(u, 'geoms', [u])]
lab = np.zeros(IE.shape, int)
for i, g in enumerate(comp): lab[contains_xy(g.buffer(2.9), IE, INN)] = i + 1   # every grid cell touching the pad is level
nl = len(comp); H, Wd = lab.shape; n = H * Wd; flat = lab.ravel(); idx = np.arange(n)
border = np.zeros((H, Wd), bool); border[[0, -1]] = True; border[:, [0, -1]] = True; lab[border] = 0; flat = lab.ravel()
var = np.where(flat > 0, flat - 1, nl + np.cumsum(flat == 0) - 1); T = sp.csr_matrix((np.ones(n), (idx, var)), (n, var.max() + 1))
def diff(a, b): m = len(a); return sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[np.arange(m)] .tolist() * 2, np.r_[a, b])), (m, n))
G = idx.reshape(H, Wd); E = sp.vstack([diff(G[:, 1:].ravel(), G[:, :-1].ravel()), diff(G[1:].ravel(), G[:-1].ravel())]); L = E.T @ E
fixv = np.zeros((H, Wd)); fix = np.zeros((H, Wd), bool); UP = float(dem(np.array([-95.]), np.array([243.]))[0]); LO = UP - BK['court']
west = LineString([(-200, 343), (-151, 299), (-126, 329)]).buffer(5); juice = P(next(b for b in w['b'] if b['name'] == 'Juice Canteen')['rings'][0], 4.5)
for g, v in ((west, d - 1.4), (low, LO), (court, UP), (juice, UP + .2), (hub, LO + BK['hub'])): m = contains_xy(g.buffer(2.9 if g not in (hub, west) else 0), IE, INN); fix |= m; fixv[m] = np.broadcast_to(v, m.shape)[m]
A = sp.diags(fix.ravel() * 1e4) + L + 9 * (L.T @ L) + sp.identity(n) * .004 + sp.diags(border.ravel() * 1e4)
# the inner border has to lie exactly on the outer grid's edges
bd = d.copy(); oi = lambda e, nn: nd.map_coordinates(O, [(ON1 - nn) / B, (e - OX0) / B], order=1); bd[border] = oi(IE[border], INN[border])
Q = (T.T @ A @ T).tocsc(); rhs = T.T @ (A @ d.ravel() + 1e4 * border.ravel() * (bd - d).ravel() + 1e4 * fix.ravel() * (fixv - d).ravel()); t0 = time.time(); h = (T @ sl.spsolve(Q, rhs)).reshape(H, Wd); h[border] = bd[border]
ref = h[lab == lab[(IN1 - 34) // C, (int(wp('himalaya', -70, 34)[0]) - IX0) // C]].mean() if False else float(np.percentile(h[contains_xy(Polygon(w['campus']), IE, INN)], 1))
hi, ho = np.round((h - ref) * 100).astype('<i2'), np.round((O - ref) * 100).astype('<i2')
f16 = lambda e, nn: nd.map_coordinates((O - ref) * 100, [(ON1 - nn) / B, (e - OX0) / B], order=1)
# ---- the Bakul patch, 0.5 m
FX0, FX1, FN0, FN1, FC = -160, -16, 232, 320, .5; FE, FN = np.meshgrid(np.arange(FX0, FX1 + .01, FC), np.arange(FN1, FN0 - .01, -FC)); fh, fw = FE.shape
co = lambda e, nn: nd.map_coordinates(hi / 100 + ref, [(IN1 - nn) / C, (e - IX0) / C], order=1)
base = co(FE, FN); f = np.full(FE.shape, np.nan)
def put(m, v): f[m] = np.broadcast_to(v, f.shape)[m]
rs, rp = (FE - ra[0]) * ru[0] + (FN - ra[1]) * ru[1], (FE - ra[0]) * rq[0] + (FN - ra[1]) * rq[1]
def road(s):
    a, b, e = BK['road']['from'], BK['road']['to'], BK['road']['ease']; x = np.arange(0, 60, .05); g = np.clip(np.minimum(x - a, b - x) / e, 0, 1); q = np.cumsum(g); q /= q[-1]; return BK['hub'] * (1 - np.interp(s, x, q))
r, an = np.hypot(FE - cx, FN - cn), np.degrees(np.arctan2(FN - cn, FE - cx)) % 360; rout = SE['r0'] + SE['rows'] * SE['tread']
cone = np.clip((r - SE['r0']) / SE['tread'] * SE['rise'] - .32, 0, BK['rim'] - .06); seat = (an >= SE['a0']) & (an <= SE['a1']) & (r >= SE['r0'] - .5) & (r <= rout + .2)
onroad = (rs > -1) & (rs < 42) & (np.abs(rp) < 5.4); under = np.where(seat, cone, np.where(onroad, road(rs), 0.))
put(contains_xy(Point(*ra).buffer(8), FE, FN), LO + BK['hub'])
put((an > SE['a0'] - 6) & (an < 290) & (r > rout) & (r < rout + 5), LO + BK['rim'])
put(contains_xy(low, FE, FN), LO)
for g in comp:
    m = contains_xy(g.buffer(.8), FE, FN)
    if m.any(): put(m, float(co(np.array([g.representative_point().x]), np.array([g.representative_point().y]))[0]))
put((rs > -1) & (rs < 42) & (np.abs(rp) < 3.72), LO + road(rs))
put(contains_xy(court.buffer(.8), FE, FN), UP)
def side(W):   # signed distance (positive: high side) and retained height at the nearest point of a wall
    best = np.full(FE.shape, 1e9); sd = np.zeros(FE.shape); top = np.zeros(FE.shape); W = np.array(W, float); D = np.diff(W[:, :2], axis=0); ln = np.hypot(*D.T); D = D / ln[:, None]
    for i in range(len(D)):
        t0_ = (FE - W[i, 0]) * D[i, 0] + (FN - W[i, 1]) * D[i, 1]; t = np.clip(t0_, 0, ln[i]); px_, pn = W[i, 0] + D[i, 0] * t, W[i, 1] + D[i, 1] * t; dd = np.hypot(FE - px_, FN - pn); j = i + (1 if t0_ is None else 0)
        nv = np.zeros(FE.shape + (2,)); nv[...] = (D[i, 1], -D[i, 0])
        if i: nv[t0_ <= 0] = (D[i, 1] + D[i - 1, 1], -D[i, 0] - D[i - 1, 0])
        if i + 1 < len(D): nv[t0_ >= ln[i]] = (D[i, 1] + D[i + 1, 1], -D[i, 0] - D[i + 1, 0])
        sg = np.sign((FE - px_) * nv[..., 0] + (FN - pn) * nv[..., 1]); end = ((i == 0) & (t0_ < -.3)) | ((i == len(D) - 1) & (t0_ > ln[i] + .3)); m = dd < best - 1e-9
        best[m] = dd[m]; sd[m] = np.where(end, np.nan, sg * dd)[m]; top[m] = (W[i, 2] + (W[i + 1, 2] - W[i, 2]) * t / ln[i])[m]
    return sd, top
ST = BK['steps']; sa, sb = np.array(ST['a']), np.array(ST['b']); sl_ = np.hypot(*(sb - sa)); su = (sb - sa) / sl_; ss = (FE - sa[0]) * su[0] + (FN - sa[1]) * su[1]; sp_ = np.abs((FE - sa[0]) * -su[1] + (FN - sa[1]) * su[0]); stair = BK['hub'] * (1 - np.clip(ss / sl_, 0, 1))
for wi, W in enumerate(BK['walls']):
    sd, top = side(W)
    with np.errstate(invalid='ignore'): keep = np.abs(rp) >= 3.72; put((sd > .75) & (sd < 3) & ~seat & (keep | (rs < 0)), LO + top); put((sd <= .75) & (sd > -1.7) & keep, LO + (np.where(seat, cone, 0) if wi else under))   # no triangle may cross the wall face; the scene covers the gap behind it
put(seat, LO + cone); m = (an >= SE['a0'] - 5) & (an < SE['a0']) & (r >= SE['r0']) & (r <= rout); put(m, LO + np.clip(cone + .2, 0, BK['rim']))
sd2 = side(BK['walls'][1])[0]
with np.errstate(invalid='ignore'): put((ss > 0) & (ss < sl_) & (rp > 4.1) & (sp_ < 1.9) & (sd2 > .75), LO + np.maximum(0, stair - .28))
edge = np.zeros(f.shape, bool); edge[[0, -1]] = True; edge[:, [0, -1]] = True; f[edge] = base[edge]
kn = np.isfinite(f); N2 = fh * fw; I2 = np.arange(N2).reshape(fh, fw); df = lambda a, b: sp.csr_matrix((np.r_[np.ones(len(a)), -np.ones(len(a))], (np.r_[np.arange(len(a)), np.arange(len(a))], np.r_[a, b])), (len(a), N2))
E2 = sp.vstack([df(I2[:, 1:].ravel(), I2[:, :-1].ravel()), df(I2[1:].ravel(), I2[:-1].ravel())]); K = (E2.T @ E2).tocsr(); k = kn.ravel(); fv = np.where(kn, f, 0).ravel(); K = K + 2 * (K.T @ K) + sp.identity(N2) * 2e-4
rhs2 = (2e-4 * base.ravel() - K @ np.where(k, fv, 0))[~k]; fv[~k] = sl.spsolve(K[~k][:, ~k].tocsc(), rhs2); f = fv.reshape(fh, fw); hf = np.round((f - ref) * 100).astype('<i2')
z = lambda e, nn: float(f[int(round((FN1 - nn) / FC)), int(round((e - FX0) / FC))] - ref); print('bakul patch: court', round(UP - ref, 2), 'hub', z(-50, 249), 'rim', z(-117, 261), 'floor', z(-112, 273), 'ring', z(-85, 280), 'west bank', [round(z(x, 290), 1) for x in range(-116, -160, -4)], 'road', [round(z(*(ra + ru * s)), 1) for s in range(0, 42, 4)])
open(R + '/public/data/terrain.bin', 'wb').write(ho.tobytes() + hi.tobytes() + hf.tobytes())
if os.environ.get('SHOW'):
    import cv2; v = f - ref; q = np.clip((v - v.min()) / (v.max() - v.min()) * 255, 0, 255).astype('uint8'); im = cv2.applyColorMap(cv2.resize(q, None, fx=9, fy=9, interpolation=0), cv2.COLORMAP_TURBO); g1, g2 = np.gradient(f); hs = cv2.resize(np.clip(1 + (g1 - g2) * .5, .4, 1.5).astype('float32'), None, fx=9, fy=9); im = np.clip(im * hs[..., None], 0, 255).astype('uint8'); X = lambda P: np.int32([[((x - FX0) * 9 + 4, (FN1 - y) * 9 + 4) for x, y in P]])
    for l in w['lines']: cv2.polylines(im, X(l['p']), False, (255, 255, 255), 1)
    for b in w['b']: cv2.polylines(im, X(b['rings'][0]), True, (0, 0, 0), 2)
    for W in BK['walls']: cv2.polylines(im, X([p[:2] for p in W]), False, (255, 0, 255), 2)
    cv2.imwrite(os.environ['SHOW'], im)
gy, gx = np.gradient(h, C); s = np.hypot(gx, gy) * 100; inC = contains_xy(Polygon(w['campus']), IE, INN)
print(f'solve {time.time()-t0:.1f}s  pads {nl}  reference {ref:.1f} m  campus relief {h[inC].min()-ref:.1f}..{h[inC].max()-ref:.1f} m  slope% p50 {np.percentile(s[inC],50):.1f} p95 {np.percentile(s[inC],95):.1f} max {s[inC].max():.1f}')
hh = lambda x, nn: float(h[int(round((IN1 - nn) / C)), int(round((x - IX0) / C))] - ref)
for name, x, nn in [('gate', 250, 46), ('street', *wp('himalaya', -70, 34)), ('nilgiri', *wp('nilgiri', 0, 0)), ('palash', -323, 0), ('kadamba', -178, 162), ('bakul', -52, 300), ('football', -58, 137), ('nab', -55, 50), ('quarters', -95, -185), ('amphi', -113, 276), ('tennis', -304, 45), ('guest', -169, 6)]: print(f'{name:9s} {hh(x,nn):5.1f}', end='  ')
print()
for l in w['lines']:
    if not l['c'] or l['k'] == 'footway': continue
    q = LineString(l['p']); 
    if q.length < 60: continue
    z = [hh(*q.interpolate(t).coords[0]) for t in np.arange(0, q.length, 8)]; g = np.abs(np.diff(z)) / 8 * 100
    if g.max() > 6: print(f"  {l['k']:12s}{l['n'][:20]:20s} len {q.length:4.0f} rise {z[-1]-z[0]:5.1f} max grade {g.max():4.1f}% at {[round(c) for c in q.interpolate(8*int(g.argmax())).coords[0]]}")
if len(sys.argv) > 1:
    import cv2
    v = (h - ref); v = (v - v.min()) / (v.max() - v.min()) * 255; im = cv2.applyColorMap(v.astype('uint8'), cv2.COLORMAP_VIRIDIS); im = cv2.resize(im, None, fx=3, fy=3, interpolation=0)
    for g in [q for c in comp for q in getattr(c, "geoms", [c])]: cv2.polylines(im, [np.int32([[(x - IX0) / C * 3, (IN1 - y) / C * 3] for x, y in g.exterior.coords])], True, (255, 255, 255), 1)
    for l in w['lines']: cv2.polylines(im, [np.int32([[(x - IX0) / C * 3, (IN1 - y) / C * 3] for x, y in l['p']])], False, (0, 0, 220), 1)
    cv2.imwrite(sys.argv[1], im)
