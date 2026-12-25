"""OSM + satellite -> world.json (vector world in metres, x east / y north) + ground mask png."""
import json, math, os, random, sys
import numpy as np, cv2
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union, polygonize
from shapely.prepared import prep
from scipy import ndimage as ndi
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,"..","public","data"); D101=os.environ.get("D101",os.path.join(HERE,"..","..","D101"))
random.seed(7); np.random.seed(7)
KX=111320*math.cos(math.radians(17.4455)); KY=110540
E=json.load(open(os.path.join(HERE,"cache","osm_raw.json")))["elements"]
xy=lambda p:((p["lon"]-78.349)*KX,(p["lat"]-17.4455)*KY)
W={e["id"]:e for e in E if e["type"]=="way" and "geometry" in e}
for e in W.values(): e["xy"]=[xy(p) for p in e["geometry"]]; e.setdefault("tags",{})
def poly(pts):
    p=Polygon(pts); p=p if p.is_valid else p.buffer(0); return max(p.geoms,key=lambda g:g.area) if isinstance(p,MultiPolygon) else p
BX=box(-720,-640,600,560); CORE=box(-470,-330,300,400)
campus=poly(W[31355320]["xy"])
# ------------------------------------------------------------ buildings
PLAN_IDS={6163041,21844460,6203684}; PLAN_WAYS={1578309129,1578309122,1173384711}
rel={e["id"]:e for e in E if e["type"]=="relation"}
def relpoly(e):
    o=[poly([xy(p) for p in m["geometry"]]) for m in e["members"] if m["role"]=="outer" and len(m.get("geometry",[]))>3]
    i=[poly([xy(p) for p in m["geometry"]]) for m in e["members"] if m["role"]=="inner" and len(m.get("geometry",[]))>3]
    g=unary_union(o).difference(unary_union(i)); return [q for q in (g.geoms if hasattr(g,"geoms") else [g]) if q.area>4]
rings=lambda p,t=.12:[[ [round(x,2),round(y,2)] for x,y in r.coords[:-1]] for r in ([p.simplify(t).exterior]+list(p.simplify(t).interiors))]
def lv(t,d): 
    try: return max(1,int(float(t.get("building:levels",d))))
    except: return d
bld=[]; planpoly=[]
STY={"Bakul Nivas":"bakul","Kadamba Nivas (New Boys Hostel)":"kadamba","Parijat Nivas Main Block":"kadamba","Palash Nivas (Old Boys Hostel)":"palash","New Academic Block":"nab","Ananda Nivas":"quarters","Buddha Nivas":"quarters","Block C":"quarters","Block D":"quarters","Block E":"quarters","Sahana Athidi Nivas":"guest","Palash Mess":"mess","Bakul Mess":"shed"}
def addb(p,t,i):
    n=t.get("name",""); c=p.centroid
    if not BX.contains(c): return
    if t.get("building")=="stadium": k="arena" if "Indoor" in n else "stadium"
    elif n in STY: k=STY[n]
    elif t.get("building")=="construction": k="construction"
    elif t.get("building")=="kiosk": k="kiosk"
    elif i in (412936000,1573262940): k="kadamba"
    elif campus.contains(c): k="small" if p.area<400 else "campus"
    elif "Hill" in t.get("addr:housenumber","") or n.startswith("Block"): k="tower"
    elif 180<p.area<420 and c.y<-180 and c.x<0: k="villa"
    else: k="generic"
    L=lv(t,{"villa":2,"tower":8,"generic":3 if p.area<900 else 4,"small":1,"campus":2}.get(k,2))
    bld.append(dict(id=i,name=n,k=k,levels=L,rings=rings(p),area=round(p.area)))
for r in rel.values():
    if "building" not in r["tags"]: continue
    if r["id"] in PLAN_IDS: planpoly+=relpoly(r); continue
    for p in relpoly(r): addb(p,r["tags"],r["id"])
for w in W.values():
    t=w["tags"]
    if "building" not in t or len(w["xy"])<4: continue
    p=poly(w["xy"])
    if w["id"] in PLAN_WAYS: planpoly.append(p); continue
    if p.area<6: continue
    addb(p,t,w["id"])
parts=[dict(id=w["id"],levels=lv(w["tags"],1),min=int(w["tags"].get("building:min_level",0)),part=w["tags"]["building:part"],rings=rings(poly(w["xy"])),glass=w["tags"].get("building:material")=="glass") for w in W.values() if "building:part" in w["tags"] and len(w["xy"])>3 and CORE.contains(Point(w["xy"][0]))]
planU=unary_union(planpoly).buffer(.1); allB=unary_union([Polygon(b["rings"][0],b["rings"][1:]).buffer(0) for b in bld]+[planU])
# ------------------------------------------------------------ floors: real slabs of the plan buildings (they differ slightly from OSM)
fl=[]
for f in ("nilgiri_0","vindhya_1","himalaya_1"):
    fp=os.path.join(HERE,"cache",f"floor_{f}.json")
    if os.path.exists(fp): fl.append((f.split("_")[0],json.load(open(fp))))
sys.path.insert(0,os.path.join(D101,"tools"))
import georef
XF={}
for b in ("nilgiri","vindhya","himalaya"):
    p=georef.PARAMS[b]; a=math.radians(p["right"]); r=(math.sin(a),math.cos(a)); d=(math.sin(a+math.pi/2),math.cos(a+math.pi/2)); XF[b]=dict(o=[round(p["aw"][0],3),round(p["aw"][1],3)],r=r,d=d)
def l2w(b,u,v): t=XF[b]; return (t["o"][0]+u*t["r"][0]+v*t["d"][0], t["o"][1]+u*t["r"][1]+v*t["d"][1])
slabs=unary_union([poly([l2w(b,*q) for q in s[0]]).buffer(.15) for b,f in fl for s in f["slab"]])
solidU=unary_union([allB,slabs]).buffer(0)
# ------------------------------------------------------------ roads
RW={"primary":15,"secondary":11,"primary_link":7,"residential":6,"service":5.6,"track":4.5,"pedestrian":8.5,"construction":5,"footway":2.0,"path":1.7,"steps":2.0}
R={"asphalt":[],"concrete":[],"paver":[],"dirt":[]}; lines=[]
for w in W.values():
    t=w["tags"]; h=t.get("highway")
    if not h or len(w["xy"])<2: continue
    l=LineString(w["xy"]); 
    if not l.intersects(BX): continue
    wd=RW.get(h,4); s=t.get("surface",""); inC=campus.buffer(4).contains(l.centroid)
    if t.get("name")=="Campus Road": wd=6.4
    if h=="service" and t.get("service")=="driveway": wd=5
    kind="asphalt"
    if s in("concrete","concrete:plates"): kind="concrete"
    elif s in("paving_stones","sett","paving_stones:lanes"): kind="paver"
    elif s in("dirt","compacted","ground","unpaved","gravel","earth"): kind="dirt"
    elif h in("footway","steps"): kind="paver"
    elif h in("path","track"): kind="dirt" if s=="" else "asphalt"
    closed=w["xy"][0]==w["xy"][-1] and h=="pedestrian" and t.get("area")=="yes"
    g=poly(w["xy"]) if closed else l.buffer(wd/2,join_style=1,cap_style=1 if h in("service","residential","primary","secondary") else 2)
    if h!="steps": R[kind].append((g,inC))
    lines.append(dict(k=h,s=kind,w=wd,n=t.get("name",""),c=int(inC),o=int(t.get("oneway")=="yes"),p=[[round(x,2),round(y,2)] for x,y in l.intersection(BX).coords] if l.intersection(BX).geom_type=="LineString" else [[round(x,2),round(y,2)] for x,y in w["xy"]]))
U={k:unary_union([g for g,_ in v]) if v else Polygon() for k,v in R.items()}
park=[(poly(w["xy"]),w["tags"].get("surface","")) for w in W.values() if w["tags"].get("amenity")=="parking" and len(w["xy"])>3]
block=solidU.buffer(.25)
U["asphalt"]=U["asphalt"].difference(block)
U["concrete"]=U["concrete"].difference(unary_union([block,U["asphalt"]]))
U["paver"]=U["paver"].difference(unary_union([block,U["asphalt"],U["concrete"]]))
def plist(g,t=.08,amin=.6):
    g=g.simplify(t); gs=g.geoms if hasattr(g,"geoms") else [g]
    return [rings(q,.0) for q in gs if q.geom_type=="Polygon" and q.area>amin]
clip=lambda g:g.intersection(BX)
# kerbs: campus road edges, with gaps where other hard surfaces / parking touch
campR=unary_union([g for g,c in R["asphalt"] if c]+[g for g,c in R["concrete"] if c and g.area>120]).difference(block).intersection(campus.buffer(6))
gapz=unary_union([U["paver"].buffer(.3),U["dirt"].buffer(.2),unary_union([p for p,_ in park]).buffer(.4)])
kerb=[]
for g in (campR.geoms if hasattr(campR,"geoms") else [campR]):
    for r in [g.exterior]+list(g.interiors):
        q=LineString(r.coords).simplify(.06).difference(gapz)
        for s in (q.geoms if hasattr(q,"geoms") else [q]):
            if s.geom_type=="LineString" and s.length>1.2: kerb.append([[round(x,2),round(y,2)] for x,y in s.coords])
hard=unary_union([U["asphalt"],U["concrete"],U["paver"]])
# ------------------------------------------------------------ satellite -> canopy, soil, grass
C=json.load(open(os.path.join(D101,"app/public/data/campus.json")))["sat"]; sat=cv2.imread(os.path.join(D101,"app/public/data/sat.jpg")); SH,SW=sat.shape[:2]
mpx=(C["x1"]-C["x0"])/SW; mpy=(C["y0"]-C["y1"])/SH
s2=cv2.GaussianBlur(sat,(0,0),1.2).astype(np.float32); Bc,G_,Rc=s2[...,0],s2[...,1],s2[...,2]; lum=.3*Rc+.59*G_+.11*Bc
gray=cv2.cvtColor(sat,cv2.COLOR_BGR2GRAY).astype(np.float32); tex=np.sqrt(np.maximum(0,cv2.blur(gray*gray,(9,9))-cv2.blur(gray,(9,9))**2))
canopy=((G_>Rc-4)&(G_>Bc-2)&(lum<98)).astype(np.uint8)|((G_>Rc+7)&(lum<120)).astype(np.uint8)
scrub=((Rc-G_<22)&(lum<92)).astype(np.uint8)
soil=((Rc-Bc>34)&(lum>88)).astype(np.uint8)
flower=((Rc-G_>32)&(Rc-Bc>40)&(lum<118)&(cv2.blur(canopy.astype(np.float32),(25,25))>.45)).astype(np.uint8)
canopy=cv2.morphologyEx(canopy,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
def s_at(m,x,y):
    i,j=int((C["y0"]-y)/mpy),int((x-C["x0"])/mpx); return m[i,j] if 0<=i<SH and 0<=j<SW else 0
cden=cv2.blur(canopy.astype(np.float32),(9,9)); sden=cv2.blur(scrub.astype(np.float32),(9,9)); fden=cv2.blur(flower.astype(np.float32),(7,7)); 
# trees: dart throwing with canopy-dependent spacing; keep trunks off roads, buildings, pitches
pitch=[(poly(w["xy"]),w["tags"]) for w in W.values() if w["tags"].get("leisure") in("pitch","track","swimming_pool") and len(w["xy"])>3]
nog=unary_union([solidU.buffer(1.5),hard.buffer(.7),U["dirt"].buffer(.3),unary_union([p for p,_ in pitch]).buffer(.6)]+[poly(w["xy"]).buffer(1) for w in W.values() if (w["tags"].get("natural")=="water" or w["tags"].get("building")=="construction") and len(w["xy"])>3])
png=prep(nog); trees=[]; cell={}
def ok(x,y,r):
    ci,cj=int(x//4),int(y//4)
    for a in range(ci-2,ci+3):
        for b in range(cj-2,cj+3):
            for t in cell.get((a,b),()):
                if (t[0]-x)**2+(t[1]-y)**2<(r+t[2])**2*.30: return False
    return True
def put(x,y,r,h,sp): trees.append([round(x,2),round(y,2),round(r,2),round(h,2),sp]); cell.setdefault((int(x//4),int(y//4)),[]).append((x,y,r))
buf=campus.buffer(25); pc=prep(buf); near=prep(campus.buffer(170))
N=0
for _ in range(150000):
    x=random.uniform(-720,580); y=random.uniform(-630,515); d=float(s_at(cden,x,y)); f=float(s_at(fden,x,y)); sc=float(s_at(sden,x,y)); p=Point(x,y); inC=pc.contains(p)
    if not inC and not near.contains(p) and random.random()<.55: continue
    if d<.42 and f<.3 and (sc<.62 or random.random()>(.5 if inC else .3)): continue
    dense=d>.8; r=random.uniform(2.6,4.8) if d>.42 else random.uniform(1.4,2.5)
    if not ok(x,y,r) or png.contains(p): continue
    if f>.22: sp=1
    elif d<=.42: sp=5
    else: sp=random.choices([0,2,3,6],[.46,.34,.13,.07])[0]     # 0 rain/copperpod umbrella, 2 neem, 3 tall tree, 6 palm
    h={0:random.uniform(6.5,10.5),1:random.uniform(5,7.5),2:random.uniform(6,10),3:random.uniform(9,14),5:random.uniform(1.6,3),6:random.uniform(6,9)}[sp]
    if sp==3: r*=.7
    put(x,y,r,h,sp)
nd=len(trees)
# avenue planting along campus roads where canopy hides the kerb in the photos
for l in lines:
    if not l["c"] or l["k"] not in("service","residential") : continue
    L=LineString(l["p"]); 
    for side in(-1,1):
        s=random.uniform(2,6)
        while s<L.length:
            a=L.interpolate(s); b=L.interpolate(min(L.length,s+.5)); dx,dy=b.x-a.x,b.y-a.y; n=math.hypot(dx,dy) or 1; o=l["w"]/2+random.uniform(1.5,2.4)
            x,y=a.x-dy/n*o*side,a.y+dx/n*o*side; p=Point(x,y); r=random.uniform(3.2,4.8)
            if campus.contains(p) and not png.contains(p) and ok(x,y,r*.62): put(x,y,r,random.uniform(7,10.5),1 if random.random()<.16 else 0)
            s+=random.uniform(6.5,9.5)
# ashoka (mast) trees along Kohli block front (photos 006-012), palms in Vindhya
hb=XF["himalaya"]
for u in list(np.arange(-168,-148,2.1))+list(np.arange(-134,-122,2.1))+list(np.arange(-117,-101,2.1)): x,y=l2w("himalaya",u,32.4); put(x,y,.8,random.uniform(7,9.5),4)
for u in np.arange(-26,-4,3.0): x,y=l2w("himalaya",u,23.5+random.uniform(-.5,.5)); put(x,y,1.0,random.uniform(6,8.5),4)
# ------------------------------------------------------------ ground mask, 0.25 m px, 1024 m square
S=4096; mx0,my1=-590.0,520.0; g2p=lambda x,y:(int(round((x-mx0)*4)),int(round((my1-y)*4)))
def fill(m,g,v):
    for q in (g.geoms if hasattr(g,"geoms") else [g]):
        if q.geom_type!="Polygon" or q.is_empty: continue
        t=np.zeros_like(m); cv2.fillPoly(t,[np.array([g2p(*c) for c in q.exterior.coords],np.int32)],1)
        for i in q.interiors: cv2.fillPoly(t,[np.array([g2p(*c) for c in i.coords],np.int32)],0)
        m[t>0]=v
yy,xx=np.mgrid[0:S,0:S].astype(np.float32); mapx=((mx0+xx/4)-C["x0"])/mpx; mapy=(C["y0"]-(my1-yy/4))/mpy
rs=lambda m:cv2.remap(cv2.GaussianBlur(m.astype(np.float32),(0,0),1.6),mapx,mapy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
gr=np.clip(rs(((G_>Rc-10)&(lum<125)).astype(np.float32))*1.1,0,1); so=np.clip(rs(soil)*1.15,0,1); ca=np.clip(rs(canopy)*1.1,0,1)
lawn=np.zeros((S,S),np.uint8); green=[poly(w["xy"]) for w in W.values() if (w["tags"].get("landuse")=="grass" or w["tags"].get("leisure")=="park" or w["tags"].get("natural")=="grassland") and len(w["xy"])>3]
for g in green: fill(lawn,g,1)
for b,f in fl:   # courtyards are planted
    if b=="nilgiri":
        for r in ((-32.7,-10.3,-21.8,11.4),(-7,-10.3,6.2,11.4),(15,-10.3,32.6,11.4)): fill(lawn,Polygon([l2w(b,r[0],r[1]),l2w(b,r[2],r[1]),l2w(b,r[2],r[3]),l2w(b,r[0],r[3])]),1)
    if b=="vindhya": fill(lawn,poly([l2w(b,-62,-30),l2w(b,62,-30),l2w(b,62,30),l2w(b,-62,30)]),1); fill(lawn,poly([l2w(b,-80,41),l2w(b,80,41),l2w(b,60,62),l2w(b,-60,62)]),1)
    if b=="himalaya": fill(lawn,poly([l2w(b,-74,-22),l2w(b,-61,-22),l2w(b,-61,0),l2w(b,-74,0)]),1)
lawnf=cv2.GaussianBlur(lawn.astype(np.float32),(0,0),2)
cr=np.zeros((S,S),np.uint8); fill(cr,campus,1)
r_=np.clip(np.maximum(gr*(.55+.3*(1-ca)),lawnf),0,1); g_=np.clip(ca*.9+.1,0,1)*(1-lawnf*.8); b_=np.clip(so,0,1)*(1-lawnf)
for p,t in pitch:
    v=np.zeros((S,S),np.uint8); fill(v,p,1); vf=cv2.GaussianBlur(v.astype(np.float32),(0,0),1.5)
    if t.get("sport")=="soccer" and campus.contains(p.centroid): r_=r_*(1-vf)+vf*.06; g_*=1-vf; b_=b_*(1-vf)+vf
os.makedirs(OUT,exist_ok=True); cv2.imwrite(os.path.join(OUT,"ground.webp"),np.dstack([b_*255,g_*255,r_*255]).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90])
# ------------------------------------------------------------ walls / fences
bar=[]
for w in W.values():
    t=w["tags"]
    if t.get("barrier") in("wall","fence","retaining_wall","hedge") and t.get("indoor")!="yes" and LineString(w["xy"]).intersects(BX): bar.append(dict(k=t["barrier"],h=1.1 if t.get("fence_type")=="railing" else 1.9,p=[[round(x,2),round(y,2)] for x,y in w["xy"]]))
# ------------------------------------------------------------ street furniture
lamps=[]; bikes=[]; cars=[]; bench=[]
for l in lines:
    if not l["c"] or l["k"] not in("service","residential","pedestrian"): continue
    L=LineString(l["p"]); s=9; sd=1
    while s<L.length:
        a=L.interpolate(s); b=L.interpolate(min(L.length,s+.5)); dx,dy=b.x-a.x,b.y-a.y; n=math.hypot(dx,dy) or 1
        for q in (sd,-sd):
            x,y=a.x-dy/n*(l["w"]/2+.75)*q,a.y+dx/n*(l["w"]/2+.75)*q
            if not hard.contains(Point(x,y)) and not solidU.buffer(.4).contains(Point(x,y)) and all((x-k[0])**2+(y-k[1])**2>14**2 for k in lamps):
                lamps.append([round(x,2),round(y,2),round(math.atan2(dx*q,-dy*q)+math.pi,3)]); break
        s+=27; sd=-sd
    s=16
    while s<L.length and l["k"]!="residential":
        a=L.interpolate(s); b=L.interpolate(min(L.length,s+.5)); dx,dy=b.x-a.x,b.y-a.y; n=math.hypot(dx,dy) or 1; q=random.choice((-1,1)); x,y=a.x-dy/n*(l["w"]/2+1.5)*q,a.y+dx/n*(l["w"]/2+1.5)*q; P=Point(x,y)
        if not hard.buffer(.5).contains(P) and not solidU.buffer(.8).contains(P): bench.append([round(x,2),round(y,2),round(math.atan2(dy,dx)+(0 if q>0 else math.pi),3)])
        s+=random.uniform(28,60)
occ=[]
for p,sf in park:
    if not campus.buffer(5).contains(p.centroid): continue
    m=p.minimum_rotated_rectangle; c=list(m.exterior.coords); e=max(range(4),key=lambda i:math.dist(c[i],c[i+1])); a=c[e]; b=c[e+1]; d=c[(e+2)%4]; Lg=math.dist(a,b); Wd=math.dist(b,d); ux,uy=(b[0]-a[0])/Lg,(b[1]-a[1])/Lg; vx,vy=(d[0]-b[0])/Wd,(d[1]-b[1])/Wd
    row=2.8
    while row<Wd-2:
        t=2
        while t<Lg-2:
            x,y=a[0]+ux*t+vx*row,a[1]+uy*t+vy*row; P=Point(x,y)
            if p.buffer(-1.4).contains(P) and not solidU.buffer(1).contains(P) and not U["asphalt"].buffer(.4).contains(P):
                if random.random()<.6: cars.append([round(x,2),round(y,2),round(math.atan2(vy,vx)+random.uniform(-.05,.05)+(math.pi if random.random()<.4 else 0),3),random.randrange(6)]); occ.append((x,y))
            t+=2.7
        row+=9.5
for l in lines:      # two-wheelers lined up at the kerb near the hostels / academic blocks
    if not l["c"] or l["k"]!="service": continue
    L=LineString(l["p"]); s=random.uniform(12,30)
    while s<L.length-10:
        if random.random()<.55:
            q=random.choice((-1,1))
            for i in range(random.randint(4,11)):
                a=L.interpolate(s+i*.85); b=L.interpolate(s+i*.85+.4); dx,dy=b.x-a.x,b.y-a.y; n=math.hypot(dx,dy) or 1; o=l["w"]/2-1.05; x,y=a.x-dy/n*o*q,a.y+dx/n*o*q
                if not solidU.buffer(1).contains(Point(x,y)): bikes.append([round(x,2),round(y,2),round(math.atan2(dx*q,-dy*q)+random.uniform(-.12,.12),3),random.randrange(5)])
        s+=random.uniform(30,70)
cu=unary_union([Point(*c).buffer(2.6) for c in occ]) if occ else Polygon(); pcu=prep(cu); trees=[t for t in trees if not pcu.contains(Point(t[0],t[1]))]
# ------------------------------------------------------------ Palash rooms (OSM indoor)
pal={}
for w in W.values():
    t=w["tags"]
    if t.get("indoor")=="room" and "level" in t and len(w["xy"])>3:
        for L in t["level"].split(";"): pal.setdefault(L,[]).append(dict(r=t.get("ref",""),k=t.get("room","room"),p=[[round(x,2),round(y,2)] for x,y in w["xy"][:-1]]))
water=[[[round(x,2),round(y,2)] for x,y in w["xy"]] for w in W.values() if (w["tags"].get("natural")=="water" or w["tags"].get("leisure")=="swimming_pool") and len(w["xy"])>3]
flat=lambda k:[dict(s=t.get("sport",""),f=t.get("surface",""),n=t.get("name",""),k=t.get("leisure"),r=[[round(x,2),round(y,2)] for x,y in p.exterior.coords[:-1]]) for p,t in pitch if BX.contains(p.centroid)]
pois=[]
for e in E:
    t=e.get("tags",{}); n=t.get("name")
    if not n or "highway" in t or t.get("landuse"): continue
    if e["type"]=="node": q=xy(e)
    elif e["type"]=="way": c=poly(e["xy"]).centroid if len(e["xy"])>3 else Point(e["xy"][0]); q=(c.x,c.y)
    else:
        gs=relpoly(e); c=unary_union(gs).centroid if gs else None; q=(c.x,c.y) if c else None
    if q and CORE.contains(Point(q)): pois.append([n,round(q[0],1),round(q[1],1)])
w=dict(campus=[[round(x,2),round(y,2)] for x,y in campus.exterior.coords[:-1]],xf=XF,surf={k:plist(clip(v)) for k,v in U.items()},park=[dict(r=rings(p.difference(U["asphalt"]) if p.difference(U["asphalt"]).geom_type=="Polygon" else p)) for p,_ in park if BX.contains(p.centroid)],
  kerb=kerb,lines=lines,b=bld,parts=parts,bar=bar,pitch=flat(0),water=water,trees=trees,lamps=lamps,bench=bench,cars=cars,bikes=bikes,palash=pal,pois=pois,mask=dict(x0=mx0,y1=my1,size=1024))
json.dump(w,open(os.path.join(OUT,"world.json"),"w"),separators=(",",":"))
print("buildings",len(bld),"trees",len(trees),"(sat",nd,") kerbs",len(kerb),round(sum(LineString(k).length for k in kerb)),"m lamps",len(lamps),"bench",len(bench),"cars",len(cars),"bikes",len(bikes),"bar",len(bar),"palash",{k:len(v) for k,v in pal.items()},"json KB",os.path.getsize(os.path.join(OUT,"world.json"))//1024)
import collections; print(collections.Counter(b["k"] for b in bld)); print([ (b["name"],b["id"],b["k"],b["area"]) for b in bld if campus.contains(Point(b["rings"][0][0]))])
# debug picture
im=np.full((1500,1500,3),235,np.uint8); q=lambda x,y:(int((x+480)*1.85),int((420-y)*1.85)); dr=lambda r,c,t=-1:cv2.fillPoly(im,[np.array([q(*p) for p in r],np.int32)],c) if t<0 else cv2.polylines(im,[np.array([q(*p) for p in r],np.int32)],True,c,t)
for k,c in(("dirt",(150,190,220)),("asphalt",(120,120,120)),("concrete",(180,180,180)),("paver",(120,150,200))):
    for p in w["surf"][k]:
        dr(p[0],c); [dr(h,(235,235,235)) for h in p[1:]]
for b in bld: dr(b["rings"][0],(200,170,140)); [dr(h,(225,240,225)) for h in b["rings"][1:]]
for b,f in fl:
    for s in f["slab"]: dr([l2w(b,*p) for p in s[0]],(150,120,230)); [dr([l2w(b,*p) for p in h],(225,240,225)) for h in s[1:]]
for t in trees: cv2.circle(im,q(t[0],t[1]),max(1,int(t[2]*.7)),[(60,140,60),(40,60,230),(90,160,60),(40,100,40),(160,120,0),(110,180,150),(0,160,200)][t[4]],-1)
for l in lamps: cv2.circle(im,q(l[0],l[1]),2,(0,220,255),-1)
for c in cars: cv2.circle(im,q(c[0],c[1]),2,(255,0,0),-1)
for c in bikes: cv2.circle(im,q(c[0],c[1]),1,(255,0,255),-1)
dr(w["campus"],(0,0,0),2); cv2.imwrite(os.path.join(HERE,"cache","dbg_world.png"),im)
