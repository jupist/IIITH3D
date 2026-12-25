"""cache/floor_*.json -> public/data/floors.json : interior walls, slabs with stairwells, roofs, doors, room names."""
import json, os, math, re, sys
from shapely.geometry import Polygon, MultiPolygon, Point, box, LineString
from shapely.ops import unary_union
from shapely import make_valid
HERE=os.path.dirname(os.path.abspath(__file__)); D101=os.environ.get("D101",os.path.join(HERE,"..","..","D101"))
sys.path.insert(0,HERE); import vindhya_plan as VP
P={"nilgiri":dict(pages=[0,1,2],H=3.6,base=.45),"vindhya":dict(pages=[1,2,3],H=3.6,base=.45),"himalaya":dict(pages=[1,2,3,4,5,6],H=4.0,base=.6)}
# ground-floor entrances: u, v, width, outward direction (du,dv)
ENTRY={"nilgiri":[(-1.8,22.2,3.0,0,1),(-39.5,.6,2.6,-1,0),(39.9,.2,2.4,1,0)],
 "vindhya":VP.ENTRY,
 "himalaya":[(-111.65,27.9,3.7,0,1),(-123.5,4.6,3,0,1),(-153.4,7.3,2.6,0,1),(-73.2, .3, 1.8, 0, -1),(-37,4.6,2.6,0,1),(-21,20.6,2.8,0,1),(-64.3,4.4,2.6,0,1)]}
# porch slabs the drawing merged into the rooms (cut) and landings lost to a courtyard (fill)
CUT={"nilgiri":[(-3.6,22.1,0,27),(39.95,-1.3,42,1.9)],"vindhya":[(-58,37.4,-54.4,41.5),(56.2,37,59.8,41.6),(-57.2,-39.6,-52.4,-37.9),(-.4,-41,3,-38.2),(56.3,-43,60.6,-37.6)],"himalaya":[(-121,27.9,-109.15,32)]}
FILL={"nilgiri":[],"vindhya":[(60.4,-35,63.5,-32.5)],"himalaya":[(-151.7,7.0,-148.7,17.4)]}
def P_(r): return make_valid(Polygon(r[0],[h for h in r[1:] if len(h)>2]))
def parts(g,a=.05):
    if g.is_empty: return []
    return [q for q in (g.geoms if hasattr(g,"geoms") else [g]) for q in ([q] if q.geom_type=="Polygon" else [z for z in getattr(q,"geoms",[]) if z.geom_type=="Polygon"]) if q.area>a]
def out(g,a=.05,t=.03): 
    R=[]
    for q in parts(g,a):
        q=q.simplify(t); 
        for z in parts(q,a): R.append([[[round(x,2),round(y,2)] for x,y in r.coords[:-1]] for r in [z.exterior]+[i for i in z.interiors if Polygon(i).area>.2]])
    return R
camp=json.load(open(os.path.join(D101,"app/public/data/campus.json"))); K=camp["origin"]
sys.path.insert(0,os.path.join(D101,"tools")); import georef
def w2l(b,x,y):
    p=georef.PARAMS[b]; a=math.radians(p["right"]); dx,dy=x-p["aw"][0],y-p["aw"][1]; return dx*math.sin(a)+dy*math.cos(a), dx*math.sin(a+math.pi/2)+dy*math.cos(a+math.pi/2)
TITLE=re.compile(r"\b(dr|prof|mr|ms|mrs|smt|sri|shri)\b\.?",re.I)   # people are never exported by name
PRIVATE=set(open(os.path.join(HERE,"cache","names.txt")).read().split()) if os.path.exists(os.path.join(HERE,"cache","names.txt")) else set()   # first names to hide, kept out of the repository
PLACE=re.compile(r"centre|center|^prof\. of ",re.I)
PERSON=re.compile(r"&|^[A-Z][a-z]+ [A-Z][a-z]+( [A-Z][a-z]+)?$")
OKW=re.compile(r"lab|room|hall|cabin|centre|center|office|class|library|lounge|store|toilet|block|desk|workspace|work space|dining|pantry|lift|auditor|studio|entrance|reception|server|gallery|exhibition|board|conference|meeting|workshop|bank|stage|wing|area|surface|research|panel|staff|security|foyer|lobby|corridor|terrace|space|canteen|cafe|data|phd|project|discussion|interview|engineer|ups|ahu|electrical|storage|vip|slc",re.I)
def nice(n):
    if TITLE.search(n) and not PLACE.search(n): return "Faculty cabin" if re.search(r"\b(dr|prof)\b",n,re.I) else "Staff cabin"
    if re.search(r"^[A-Z]\. ?[A-Z][a-z]+",n) or n.split(" ")[0] in PRIVATE: return "Staff cabin"
    if OKW.search(n): return n
    return "Faculty cabin" if PERSON.search(n) else n
res={}
def traced():      # Vindhya: walls, doors, stairs and rooms from the hand tracing; seats, tables and shelves as found on the drawings
    A=VP.shell(); core=A.buffer(-.3,join_style=2); inside=A.buffer(-.36,join_style=2); fl=[]
    for i,pg in enumerate(P["vindhya"]["pages"]):
        f=json.load(open(os.path.join(HERE,"cache",f"floor_vindhya_{pg}.json"))); W,doors,rooms,up,cols=VP.parse(i); sets,shelf,full=VP.seats(i); W=W.intersection(core); st=up+(fl[i-1]["up"] if i else [])
        def well(q): m=(q[0]+q[2])/2; return box(m-q[6]/2,q[1],m+q[6]/2,q[3]-1.35 if q[5]<0 else q[3])
        W=W.difference(unary_union([box(*q[:4]).difference(well(q)) if len(q)>6 else box(*q[:4]) for q in st])) if st else W
        floor=A.difference(unary_union([box(*q[:4]) for q in fl[i-1]["up"]])) if i else A; near=unary_union([W.buffer(.1),*[box(*q[:4]).buffer(.2) for q in st]]); ok=lambda q: inside.contains(Point(q[0],q[1])) and not near.contains(Point(q[0],q[1]))
        fl.append(dict(page=pg,slab=out(floor,3,.01),shape=out(A,8,.01),walls=out(W,.01,.01),up=up,roof=out(A.buffer(-.35).buffer(.35),6,.05) if i==2 else [],doors=[d for d in doors if len(d)<6],rooms=rooms,chairs=[q for q in f["chairs"] if ok(q)],tables=[q for q in f["tables"] if ok(q)],cols=cols,shelves=shelf,fixed=sets,full=full))
        for n,_,u,v,_c in rooms: assert inside.contains(Point(u,v)) and not W.contains(Point(u,v)),(i,n,u,v)
        print("vindhya",pg,"traced: area",round(A.area),"walls",len(fl[-1]["walls"]),"doors",len(doors),"rooms",len(rooms),"chairs",len(fl[-1]["chairs"]),"of",len(f["chairs"]),"tables",len(fl[-1]["tables"]),"up",len(up))
    return fl
for b,c in P.items():
    if b=="vindhya": res[b]=dict(H=c["H"],base=c["base"],entry=[[u,v,w,0,du,dv] for u,v,w,du,dv in ENTRY[b]],floors=traced()); continue
    F=[]; S=[]
    for pg in c["pages"]:
        f=json.load(open(os.path.join(HERE,"cache",f"floor_{b}_{pg}.json"))); sl=unary_union([P_(s) for s in f["slab"]]).buffer(0)
        if b=="himalaya" and pg>=4: sl=sl.intersection(unary_union([box(-37,-20,1,22)]+([box(-147.5,-20,-99,27.4)] if pg==4 else [])))
        if b=="himalaya": sl=sl.difference(box(-90.5,11,-87.2,30)) if False else sl
        sl=sl.union(unary_union([box(*q) for q in FILL[b]])) if FILL[b] and pg<4 else sl
        sl=sl.difference(unary_union([box(*q) for q in CUT[b]]))
        sl=sl.buffer(.4,join_style=2).buffer(-.4,join_style=2).simplify(.18); sl=unary_union([q for q in parts(sl,60 if b=='himalaya' and pg>=4 else 8)]); S.append(sl); F.append((pg,f))
    if b!="himalaya":      # storeys share one footprint in reality; the drawings differ by a few cm
        A=unary_union(S+[box(q[0]-.3,q[1]-.3,q[2]+.3,q[3]+.3) for q in F[0][1]["stairs"]]).buffer(.5,join_style=2).buffer(-.5,join_style=2).simplify(.2).difference(unary_union([box(*q) for q in CUT[b]])); S=[A]*len(S)
    if b=="himalaya":      # Kohli tower: storeys 1-3 stand on one another, so give them one outline
        reg=box(-147.5,-30,-99,40); K3=S[3].intersection(reg)
        for i in (1,2): S[i]=S[i].difference(reg).union(K3).buffer(.3,join_style=2).buffer(-.3,join_style=2)
    fl=[]
    for i,(pg,f) in enumerate(F):
        sl=S[i]; core=sl.buffer(-.43,join_style=2)
        walls=unary_union([P_(w) for w in f["walls"]]).intersection(core)
        clear=[box(*q[:4]) for q in f["stairs"]]+([box(*q[:4]) for q in fl[i-1]["up"]] if i else [])
        if i==0:
            for u,v,w,du,dv in ENTRY[b]: clear.append(box(min(u-abs(dv)*w/2,u-du*2.4),min(v-abs(du)*w/2,v-dv*2.4),max(u+abs(dv)*w/2,u-du*2.4 if du<0 else u),max(v+abs(du)*w/2,v-dv*2.4 if dv<0 else v)))
        walls=walls.difference(unary_union(clear))
        st=[s for s in f["stairs"] if not (b=="himalaya" and abs(s[0]+90.2)<.1) and sl.buffer(1).intersects(box(*s[:4]))]
        up=[s for s in st if i+1<len(S) and S[i+1].buffer(1.5).intersects(Point((s[0]+s[2])/2,(s[1]+s[3])/2))]
        down=[box(s[0]+.0,s[1]+.0,s[2]-.0,s[3]-.0) for s in fl[i-1]["up"]] if i else []
        floor=sl.difference(unary_union(down)) if down else sl
        ab=S[i+1] if i+1<len(S) else Polygon(); roof=sl.difference(ab.buffer(.25)).buffer(-.35).buffer(.35)
        inner=sl.buffer(-.5)
        doors=[d for d in f["doors"] if inner.contains(Point(d[0],d[1]))]
        rooms=[]
        cf=next(z for z in camp["floors"] if z["id"]==f"{b}-{pg}"); G=cf["grid2world"]
        for r in cf["rooms"]:
            ci,cj=r["cell"]; wx=G[0][0]*ci+G[0][1]*cj+G[0][2]; wy=G[1][0]*ci+G[1][1]*cj+G[1][2]; u,v=w2l(b,wx,wy)
            if not sl.buffer(.5).contains(Point(u,v)): continue
            rooms.append([nice(r["name"]),r["num"] or "",round(u,1),round(v,1),r["cat"]])
        wp=walls.buffer(.02); chairs=[q for q in f["chairs"] if core.contains(Point(q[0],q[1])) and not wp.contains(Point(q[0],q[1]))]
        tables=[t for t in f["tables"] if core.contains(Point(t[0],t[1]))]
        cols=[q for q in f["cols"] if sl.buffer(.3).contains(Point(q[0],q[1])) and not wp.contains(Point(q[0],q[1])) and .25<=max(q[2],q[3])<=.95]
        fl.append(dict(page=pg,slab=out(floor,3,.05),shape=out(sl,8,.12),walls=out(walls,.03,.03),up=up,roof=out(roof,6,.1),doors=doors,rooms=rooms,chairs=chairs,tables=tables,cols=cols,shelves=f["shelves"]))
        print(b,pg,"area",round(sl.area),"rings",sum(len(p) for p in fl[-1]["shape"]),"walls",len(fl[-1]["walls"]),"pts",sum(len(r) for w in fl[-1]["walls"] for r in w),"doors",len(doors),"rooms",len(rooms),"chairs",len(chairs),"tables",len(tables),"up",len(up),"roof",round(sum(P_(r).area for r in fl[-1]["roof"])))
    res[b]=dict(H=c["H"],base=c["base"],entry=[[u,v,w,0,du,dv] for u,v,w,du,dv in ENTRY[b]],floors=fl)
json.dump(res,open(os.path.join(HERE,"..","public","data","floors.json"),"w"),separators=(",",":")); print(os.path.getsize(os.path.join(HERE,"..","public","data","floors.json"))//1024,"KB")
