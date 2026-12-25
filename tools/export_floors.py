"""cache/floor_*.json -> public/data/floors.json : interior walls, slabs with stairwells, roofs, doors, room names."""
import json, os, math, re, sys
from shapely.geometry import Polygon, MultiPolygon, Point, box, LineString
from shapely.ops import unary_union
from shapely import make_valid
HERE=os.path.dirname(os.path.abspath(__file__)); D101=os.environ.get("D101",os.path.join(HERE,"..","..","D101"))
sys.path.insert(0,HERE); import vindhya_plan as VP, nilgiri_plan as NP, himalaya_plan as HP
PLAN={"vindhya":VP,"nilgiri":NP,"himalaya":HP}      # hand-traced plans
P={"nilgiri":dict(pages=[0,1,2],H=3.6,base=.45),"vindhya":dict(pages=[1,2,3],H=3.6,base=.45),"himalaya":dict(pages=[1,2,3,4,5,6],H=4.0,base=.6)}
# ground-floor entrances: u, v, width, outward direction (du,dv)
ENTRY={"nilgiri":NP.ENTRY,"vindhya":VP.ENTRY,
 "himalaya":HP.ENTRY}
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
res={}
def traced(b):      # walls, doors, stairs and rooms from the hand tracing; seats and tables as found on the drawings, in rooms the tracing does not list in full
    M=PLAN[b]; n=len(P[b]["pages"]); SH=[M.shell(i) for i in range(n)]; FIT=getattr(M,"FIT",[None]*n); fl=[]
    for i,pg in enumerate(P[b]["pages"]):
        A=SH[i]; core=A.buffer(-.3,join_style=2); inside=A.buffer(-.36,join_style=2); fa,fb,fc,fd=FIT[i] or (1,0,1,0)
        f=json.load(open(os.path.join(HERE,"cache",f"floor_{b}_{pg}.json"))); W,doors,rooms,up,cols=M.parse(i); sets,shelf,full=M.seats(i); W=W.intersection(core); st=up+(fl[i-1]["up"] if i else [])
        for k in ("chairs","tables"): f[k]=[[round(fa*q[0]+fb,2),round(fc*q[1]+fd,2),*q[2:]] for q in f[k]]
        def well(q): m=(q[0]+q[2])/2,(q[1]+q[3])/2; return box(m[0]-q[6]/2,q[1] if q[5]>0 else q[1]+1.35,m[0]+q[6]/2,q[3]-1.35 if q[5]<0 else q[3]) if q[4]=="v" else box(q[0],m[1]-q[6]/2,q[2],m[1]+q[6]/2)
        hole=[box(*q[:4]).difference(well(q)) if len(q)>6 and q[6]>0 and q[4]=="v" else box(*q[:4]) for q in st]; W=W.difference(unary_union(hole).buffer(-.2 if b=="nilgiri" else 0,join_style=2)) if st else W   # Nilgiri's upper drawings sit a few cm off the ground floor's stairs
        floor=A.difference(unary_union([box(*q[:4]) for q in fl[i-1]["up"]])) if i else A; X=lambda k: getattr(M,k,[[]]*n)[i]; floor=floor.difference(unary_union([Polygon(q[0]) for q in X("VOID")])) if X("VOID") else floor; near=unary_union([W.buffer(.1),*[box(*q[:4]).buffer(.2) for q in st]]); ok=lambda q: inside.contains(Point(q[0],q[1])) and not near.contains(Point(q[0],q[1]))
        roof=A.difference(SH[i+1].buffer(.25)) if i+1<n else A; roof=roof.difference(unary_union([box(*q).buffer(.1) for q in X("SKY")])) if X("SKY") else roof
        fl.append(dict(page=pg,slab=out(floor,3,.01),shape=out(A,8,.01),walls=out(W,.01,.01),up=up,roof=out(roof.buffer(-.35).buffer(.35),6,.05),doors=[d for d in doors if len(d)<6],rooms=rooms,chairs=[q for q in f["chairs"] if ok(q)],tables=[q for q in f["tables"] if ok(q)],cols=cols,shelves=shelf,fixed=sets,full=full)); fl[-1].update({k:v for k,v in (("rail",X("RAILS")),("void",X("VOID")),("sky",X("SKY"))) if v})
        for m,_,u,v,_c in rooms: assert inside.contains(Point(u,v)) and not W.contains(Point(u,v)) and (_c=="lift" or not any(box(*q[:4]).contains(Point(u,v)) for q in st)),(b,i,m,u,v)
        print(b,pg,"traced: area",round(A.area),"walls",len(fl[-1]["walls"]),"doors",len(doors),"rooms",len(rooms),"chairs",len(fl[-1]["chairs"]),"of",len(f["chairs"]),"tables",len(fl[-1]["tables"]),"up",len(up),"roof",round(sum(P_(r).area for r in fl[-1]["roof"])))
    return fl
for b,c in P.items(): res[b]=dict(H=c["H"],base=c["base"],entry=[[u,v,w,0,du,dv,*lvl] for u,v,w,du,dv,*lvl in ENTRY[b]],floors=traced(b))
json.dump(res,open(os.path.join(HERE,"..","public","data","floors.json"),"w"),separators=(",",":")); print(os.path.getsize(os.path.join(HERE,"..","public","data","floors.json"))//1024,"KB")
