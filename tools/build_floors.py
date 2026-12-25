"""CAD floor plan (PDF) -> walls, doors, stairs, slabs, furniture in building-local metres.
Local frame: u along the plan's +x, v along the plan's +y, origin at the building anchor.
usage: build_floors.py <building> <page>   (one floor per process, so floors can run in parallel)"""
import sys, os, math, json, collections, re
import numpy as np, cv2, pymupdf
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity
HERE=os.path.dirname(os.path.abspath(__file__)); D101=os.environ.get("D101", os.path.join(HERE,"..","..","D101"))
sys.path.insert(0, os.path.join(D101,"tools"))
RES=0.05   # metres per raster pixel
B={
 "nilgiri": dict(pdf="Nilgiri_Bhavan.pdf", H=3.6, crop={0:(60,60,1135,740),1:(60,45,1150,735),2:(80,50,1135,715)},
     courts=[], full=True, lcourt=[(-32.7,-10.3,-21.8,11.4),(-7,-10.3,6.2,11.4),(15,-10.3,32.6,11.4)],
     lback=[(-32.8,-6.8,-31,-3.2),(-32.8,4,-31,7.8),(31.2,-6.8,32.7,-3.2),(31.2,4,32.7,7.8),(14.9,-10.4,22.2,-7),(14.9,7.8,22.2,11.5)]),
 "vindhya": dict(pdf="Vindhya_bhavan.pdf", v2=True, H=3.6, crop={1:(40,80,1130,680),2:(35,105,1135,650),3:(30,100,1125,650)},
     courts=[(27,12.7),(-26.7,12.6),(28,-16),(-28,-16)]),
 # keep / slab / court rects are pixels of the 1700px-wide debug image of page 1 (0.11765 m/px, origin -185.5,-25.2)
 "himalaya":dict(pdf="Himalaya_Building.pdf", H=4.2, crop={1:(15,240,1185,600),2:(20,200,1185,560),3:(20,200,1185,560),4:(20,200,1185,560),5:(20,200,1185,560),6:(20,200,1185,560)}, courts=[],
     keep=[(112,192,300,438),(286,40,738,482),(720,214,856,254),(846,50,1242,440),(1230,190,1345,400),(1318,50,1592,404)],
     slab=[(134,214,254,414),(254,219,1335,254),(330,99,494,216),(412,60,494,100),(330,254,494,414),(412,330,494,452),(566,60,730,216),(566,254,730,452),
           (853,60,946,216),(853,254,946,336),(944,254,1032,376),(1058,60,1148,216),(1146,98,1238,254),(1058,254,1238,400),(1275,254,1300,356),(1318,60,1576,374)],
     court=[(494,60,566,216),(494,254,566,452),(946,60,1058,216),(1240,254,1275,376)]),
}
HPX=lambda r:(-185.5+r[0]*.11765,-25.2+r[1]*.11765,-185.5+r[2]*.11765,-25.2+r[3]*.11765)
SKIP=re.compile(r"furn|chair|text|hatch$|tree|plant|grass|green|toi|sani|elec|hvac|anno|dim|duct|equip|eqpm|data center|fur\b|fur marking|table|slab|beam|abov|floor|flor|tile|dienhoa|cay|garden|steel|parking|nplt|workstation|comp|stcs|step|stp|stair",re.I)
FURN=re.compile(r"furn|chair|table|workstation|fur\b|^fur|ch-ws|cn-fu|data center|comp|layer1|^0$|^$|pre-hat|fitting|new furn|id-bp|ch$",re.I)

STAIRS={"nilgiri":[(0,-20.6,3.5,-15.3,"v",1),(-36.4,-6.8,-31.5,-3.2,"u",-1),(31.7,4.0,36.7,7.8,"u",1)],
 "vindhya":[(-61.2,-32.6,-57.7,-27.3,"v",-1),(60,-32.6,63.5,-27.3,"v",-1),(1,23.4,7.7,31,"v",1),(-66.2,21,-59.6,25.3,"u",1),(60.2,20.5,66.6,25.1,"u",-1)],
 "himalaya":[(-151.5,7.2,-148.9,17.2,"v",-1),(-90.2,11.4,-87.5,21.2,"v",-1),(-35.5,7.1,-32.8,16.8,"v",-1),(-29.6,13.4,-26.3,20.4,"v",-1)]}
CLEAR={"himalaya":{1:[(-60.6,11.2,-40.8,27)],2:[(-60.6,6.2,-40.8,27)],3:[(-60.6,7.2,-40.8,27)],4:[(-118.4,-18.6,-101,-6.4)]}}
XSLAB={"himalaya":[(-156,4.3,-146.5,7.3),(-90.4,4.3,-87.2,11.5),(-36,4.3,-32.3,7.2),(-30,12.2,-19,20.6)]}
def load(bid,page):
    import georef
    s1,ax,ay,bx,by=georef.PAGE2REF[bid][page]; p=georef.PARAMS[bid]
    k=s1*p["s"]                                             # metres per pt on this page
    def loc(x,y): return ((bx+s1*(x-ax)-p["ap"][0])*p["s"], (by+s1*(y-ay)-p["ap"][1])*p["s"])
    return k,loc,p

def warp(bid,page):
    """Upper sheets space the blocks differently from the ground floor (and the satellite image): move every block onto its ground-floor place."""
    f=os.path.join(HERE,"cache","blocks.json"); D=json.load(open(f)).get(f"{bid}-{page}") if os.path.exists(f) else None
    if not D: return lambda u,v:(u,v)
    def g(u,v):
        W=X=Y=0
        for (u0,v0,u1,v1),(du,dv) in D:          # block box on this sheet, and its shift; full strength inside, blended between blocks
            d=math.hypot(max(u0-u,0,u-u1),max(v0-v,0,v-v1)); 
            if d<.01: return u+du,v+dv
            w=1/d**3; W+=w; X+=w*du; Y+=w*dv
        return u+X/W,v+Y/W
    return g
# "v2": loose pieces beside chairs are desks, not walls; glazed gaps are windows, gaps in the outer wall are windows unless an entrance is listed
def main(bid,page,raw=False):
    cfg=B[bid]; k,loc0,p=load(bid,page); cx0,cy0,cx1,cy1=cfg["crop"][page]; wf=(lambda u,v:(u,v)) if raw else warp(bid,page); loc=lambda x,y:wf(*loc0(x,y)); V2=bool(cfg.get("v2"))
    pg=pymupdf.open(os.path.join(D101,"Maps",cfg["pdf"]))[page]
    U0,V0=loc0(cx0,cy0); U1,V1=loc0(cx1,cy1)
    if V2: U0-=7; V0-=9; U1+=7; V1+=3
    W=int((U1-U0)/RES)+1; Hh=int((V1-V0)/RES)+1
    px=lambda u,v:((u-U0)/RES,(v-V0)/RES)
    segs=[]; fsegs=[]; curves=[]
    for g in pg.get_drawings():
        r=g["rect"]
        if r.x1<cx0 or r.x0>cx1 or r.y1<cy0 or r.y0>cy1: continue
        col=g.get("color") or g.get("fill")
        if col and min(col[:3])>.93: continue
        lay=g.get("layer") or ""; furn=bool(FURN.search(lay)); skip=bool(SKIP.search(lay))
        def add(a,b):
            a=loc(a[0],a[1]); b=loc(b[0],b[1]); L=math.hypot(a[0]-b[0],a[1]-b[1])
            if L<.02: return
            if not skip and L>=.22: segs.append((*a,*b,L))
            if furn or skip or V2: fsegs.append((*a,*b,L))
        for i in g["items"]:
            if i[0]=="l": add((i[1].x,i[1].y),(i[2].x,i[2].y))
            elif i[0]=="re":
                q=i[1]; P=[(q.x0,q.y0),(q.x1,q.y0),(q.x1,q.y1),(q.x0,q.y1)]
                for n in range(4): add(P[n],P[(n+1)%4])
            elif i[0]=="qu":
                q=i[1]; P=[(c.x,c.y) for c in (q.ul,q.ur,q.lr,q.ll)]
                for n in range(4): add(P[n],P[(n+1)%4])
            elif i[0]=="c":
                P=[loc(c.x,c.y) for c in i[1:5]]; curves.append((P,furn or skip))
    S=np.array(segs) if segs else np.zeros((0,5))
    # --- group by direction, pair parallels
    ang=np.degrees(np.arctan2(S[:,3]-S[:,1],S[:,2]-S[:,0]))%180; key=np.round(ang).astype(int)%180
    wall=np.zeros((Hh,W),np.uint8); stairs=[]
    for a in np.unique(key):
        idx=np.where(np.minimum(abs(ang-a),180-abs(ang-a))<=.8)[0]
        if len(idx)<2: continue
        t=math.radians(a); d=np.array([math.cos(t),math.sin(t)]); n=np.array([-d[1],d[0]])
        s=S[idx]; A=s[:,0:2]@d; Bb=s[:,2:4]@d; lo=np.minimum(A,Bb); hi=np.maximum(A,Bb); off=((s[:,0:2]+s[:,2:4])/2)@n
        o=np.argsort(off); lo,hi,off=lo[o],hi[o],off[o]
        # merge collinear duplicates
        m=[]
        for l,h,f in zip(lo,hi,off):
            hit=False
            for q in reversed(m[-40:]):
                if f-q[2]>.012: break
                if l<=q[1]+.03 and h>=q[0]-.03: q[0]=min(q[0],l); q[1]=max(q[1],h); hit=True; break
            if not hit: m.append([l,h,f])
        m=np.array(m); N=len(m)
        # stair treads: chains of near-equal length, spacing .24-.36
        used=np.zeros(N,bool)
        for i in range(N):
            if used[i] or not .8<m[i,1]-m[i,0]<13: continue
            chain=[i]; c=i
            while True:
                nx=None
                for j in range(c+1,min(N,c+400)):
                    g=m[j,2]-m[c,2]
                    if g>.38: break
                    if g>=.22 and abs(m[j,0]-m[c,0])<.2 and abs(m[j,1]-m[c,1])<.2: nx=j; break
                if nx is None: break
                chain.append(nx); c=nx
            if len(chain)>=4:
                gaps=np.diff(m[chain,2])
                if gaps.std()<.045:
                    lo_,hi_=np.median(m[chain,0]),np.median(m[chain,1])
                    used|=(m[:,2]>m[chain[0],2]-.02)&(m[:,2]<m[chain[-1],2]+.02)&(m[:,0]>lo_-.25)&(m[:,1]<hi_+.25)
                    stairs.append(dict(a=float(a),lo=float(np.median(m[chain,0])),hi=float(np.median(m[chain,1])),o0=float(m[chain[0],2]),o1=float(m[chain[-1],2]),n=len(chain)))
        for i in range(N):
            if used[i] or m[i,1]-m[i,0]<.3: continue
            for j in range(i+1,N):
                g=m[j,2]-m[i,2]
                if g>.42: break
                if g<.03 or used[j]: continue
                l,h=max(m[i,0],m[j,0]),min(m[i,1],m[j,1])
                if h-l<.28 or (h-l)<g*.9: continue
                long=max(m[i,1]-m[i,0],m[j,1]-m[j,0])
                if long<.75 and g<.14: continue
                q=[d*l+n*m[i,2],d*h+n*m[i,2],d*h+n*m[j,2],d*l+n*m[j,2]]
                cv2.fillPoly(wall,[np.array([px(*c) for c in q]).round().astype(np.int32)],255)
    # columns: filled dots / small closed squares sit on layers named col*
    colm=[]
    for g in pg.get_drawings():
        lay=(g.get("layer") or "").lower(); r=g["rect"]
        if not lay.startswith(("col","a-cols","cn-colm","columns")): continue
        w,h=r.width*k,r.height*k
        if .18<w<1.1 and .18<h<1.1 and max(w,h)/min(w,h)<3 and cx0<r.x0<cx1 and cy0<r.y0<cy1:
            a=loc(r.x0,r.y0); b=loc(r.x1,r.y1); rnd=any(i[0]=="c" for i in g["items"]); colm.append((round((a[0]+b[0])/2,2),round((a[1]+b[1])/2,2),round(w,2),round(h,2),int(rnd)))
    seen=[]; 
    for c in sorted(colm,key=lambda c:-c[2]*c[3]):
        if all(abs(c[0]-q[0])>.35 or abs(c[1]-q[1])>.35 for q in seen): seen.append(c)
    colm=seen
    K=lambda r:cv2.getStructuringElement(cv2.MORPH_RECT,(2*r+1,2*r+1))
    wall=cv2.morphologyEx(wall,cv2.MORPH_CLOSE,K(3)); 
    if V2:   # loose pieces: near chairs or full of short strokes = furniture
        fr2=RES; SG=np.zeros((Hh,W),np.uint8)
        for f in fsegs:
            if f[4]<.5: a=px(f[0],f[1]); b=px(f[2],f[3]); cv2.line(SG,(int(a[0]),int(a[1])),(int(b[0]),int(b[1])),1,1)
        for P,_ in curves:
            q=np.array(P); 
            if np.ptp(q[:,0])<.6 and np.ptp(q[:,1])<.6: a=px(*P[0]); b=px(*P[3]); cv2.line(SG,(int(a[0]),int(a[1])),(int(b[0]),int(b[1])),1,1)
        big=cv2.connectedComponentsWithStats(cv2.morphologyEx(wall,cv2.MORPH_CLOSE,K(5))); n,lab,st,_=big; loose=[]
        for i in range(1,n):
            x,y,w,h,A=st[i]; L=max(w,h)*RES
            if L>7: continue
            m=(lab[max(0,y-18):y+h+18,max(0,x-18):x+w+18]==i).astype(np.uint8); o=wall[max(0,y-18):y+h+18,max(0,x-18):x+w+18]; ring=(cv2.dilate(m,K(16))>0)&(m==0)&(o==0); d=float(SG[max(0,y-18):y+h+18,max(0,x-18):x+w+18][ring].mean()) if ring.any() else 0
            t=A*RES*RES/max(L,.1); loose.append((i,L,t,d))
            if d>.045 or (L<1.2 and d>.03): wall[(lab==i)]=0
    n,lab,st,_=cv2.connectedComponentsWithStats(wall)
    for i in range(1,n):
        if st[i,4]*RES*RES<(.05 if V2 else .12) or max(st[i,2],st[i,3])*RES<(.3 if V2 else .7): wall[lab==i]=0
    R2=lambda r:(max(0,int((r[0]-U0)/RES)),max(0,int((r[1]-V0)/RES)),int((r[2]-U0)/RES),int((r[3]-V0)/RES))
    if cfg.get("keep"):
        kp=np.zeros_like(wall)
        for r in cfg["keep"]:
            a=R2(HPX(r)); kp[a[1]:a[3],a[0]:a[2]]=1
        wall*=kp; colm=[c for c in colm if 0<=int((c[1]-V0)/RES)<Hh and 0<=int((c[0]-U0)/RES)<W and kp[int((c[1]-V0)/RES),int((c[0]-U0)/RES)]]
    shelves=[]; n,lab,st,ce=cv2.connectedComponentsWithStats(wall)
    for i in range(1,n):
        w,h=st[i,2]*RES,st[i,3]*RES; A=st[i,4]*RES*RES
        if bid=='vindhya' and page==1 and 11<U0+ce[i][0]*RES<31.5 and V0+ce[i][1]*RES<-26 and max(w,h)<7 and .3<min(w,h)<1.0 and A>.8*w*h: shelves.append([round(U0+ce[i][0]*RES,2),round(V0+ce[i][1]*RES,2),round(w,2),round(h,2)]); wall[lab==i]=0
    def wipe(m,r,o=0):
        a=R2(r); m[a[1]+o:a[3]+o,a[0]+o:a[2]+o]=0
    for st_ in STAIRS[bid]:
        if bid!='himalaya' or page<=3 or st_[0]>-40: wipe(wall,(st_[0]+.12,st_[1]+.12,st_[2]-.12,st_[3]-.12))
        n_=st_[5]; r=(st_[0]+.15,(st_[3]-.3 if n_>0 else st_[1]-1.3),st_[2]-.15,(st_[3]+1.3 if n_>0 else st_[1]+.3)) if st_[4]=='v' else ((st_[2]-.3 if n_>0 else st_[0]-1.3),st_[1]+.15,(st_[2]+1.3 if n_>0 else st_[0]+.3),st_[3]-.15)
        wipe(wall,r)
    if bid=='himalaya': wipe(wall,(-30.0,12.6,-22.7,20.5))
    for r in CLEAR.get(bid,{}).get(page,[]): wipe(wall,r)
    solid=wall.copy()
    for c in colm:
        a=px(c[0]-c[2]/2,c[1]-c[3]/2); b=px(c[0]+c[2]/2,c[1]+c[3]/2); cv2.rectangle(solid,tuple(map(int,a)),tuple(map(int,b)),255,-1)
    # --- doors: narrow gaps bridged by a directional closing
    doors=[]; ENT=cfg.get("exits",{}).get(page,[])
    if V2:
        LN={"u":np.zeros((Hh,W),np.uint8),"v":np.zeros((Hh,W),np.uint8)}
        for f in fsegs:
            if f[4]<.4: continue
            ax="u" if abs(f[3]-f[1])<.06*f[4] else "v" if abs(f[2]-f[0])<.06*f[4] else None
            if ax: a=px(f[0],f[1]); b=px(f[2],f[3]); cv2.line(LN[ax],(int(a[0]),int(a[1])),(int(b[0]),int(b[1])),1,1)
        def flood(sol,r):
            bg=cv2.copyMakeBorder(sol,80,80,80,80,cv2.BORDER_CONSTANT,value=0); c=cv2.morphologyEx(bg,cv2.MORPH_CLOSE,K(int(r/RES))); m0=np.zeros((c.shape[0]+2,c.shape[1]+2),np.uint8); cv2.floodFill(c,m0,(0,0),128); return (c==128)[80:-80,80:-80]
        def gaps(ax,mx):
            kr=cv2.getStructuringElement(cv2.MORPH_RECT,(int(mx/RES)|1,1) if ax=="u" else (1,int(mx/RES)|1)); q=80; pad=cv2.copyMakeBorder(solid,q,q,q,q,cv2.BORDER_CONSTANT,value=0)
            g=(cv2.morphologyEx(pad,cv2.MORPH_CLOSE,kr)[q:-q,q:-q]>0)&(solid==0); g=cv2.morphologyEx(g.astype(np.uint8),cv2.MORPH_OPEN,K(1)); n,lab,st,ce=cv2.connectedComponentsWithStats(g)
            for i in range(1,n):
                x,y,w,h,A=st[i]; al,ac=((w,h) if ax=="u" else (h,w)); al*=RES; ac*=RES
                if al<=mx+.05 and .06<=ac<=.5 and A*RES*RES>.65*w*h*RES*RES: yield x,y,w,h,al,ac
        wins=0
        for rnd in (0,1):                       # glazed gaps first, then plain gaps in the outer wall
            out_=flood(solid,2.4) if rnd else None
            for ax in "uv":
                for x,y,w,h,al,ac in list(gaps(ax,3.2)):
                    if al<.35: continue
                    e=3; b=LN[ax][max(0,y-(e if ax=="u" else 0)):y+h+(e if ax=="u" else 0),max(0,x-(e if ax=="v" else 0)):x+w+(e if ax=="v" else 0)]; cov=(b.mean(1) if ax=="u" else b.mean(0)); full=int((cov>.8).sum()); u,v=U0+(x+w/2)*RES,V0+(y+h/2)*RES
                    if any(math.hypot(u-c[0],v-c[1])<1.6 for c in ENT): continue
                    if rnd==0: ok=full>=2
                    else: r=9; ok=bool(out_[max(0,y-r):y+h+r,max(0,x-r):x+w+r].any())
                    if ok: solid[y:y+h,x:x+w]=255; wall[y:y+h,x:x+w]=255; wins+=1
        print("windows closed",wins)
    for ax,kr in (("u",cv2.getStructuringElement(cv2.MORPH_RECT,(int(1.9/RES)|1,1))),("v",cv2.getStructuringElement(cv2.MORPH_RECT,(1,int(1.9/RES)|1)))):
        pad=cv2.copyMakeBorder(solid,50,50,50,50,cv2.BORDER_CONSTANT,value=0)
        gap=(cv2.morphologyEx(pad,cv2.MORPH_CLOSE,kr)[50:-50,50:-50]>0)&(solid==0)
        gap=cv2.morphologyEx(gap.astype(np.uint8),cv2.MORPH_OPEN,K(1))
        n,lab,st,ce=cv2.connectedComponentsWithStats(gap)
        for i in range(1,n):
            w,h=st[i,2]*RES,st[i,3]*RES; al,ac=(w,h) if ax=="u" else (h,w)
            if .65<=al<=1.95 and .06<=ac<=.45 and st[i,4]*RES*RES>.7*w*h:
                doors.append([round(U0+(st[i,0]+st[i,2]/2)*RES,2),round(V0+(st[i,1]+st[i,3]/2)*RES,2),round(al,2),round(max(ac,.1),2),ax])
    # --- inside region / slab
    big=cv2.copyMakeBorder(solid,80,80,80,80,cv2.BORDER_CONSTANT,value=0)
    cl=cv2.morphologyEx(big,cv2.MORPH_CLOSE,K(int(1.65/RES))); ff=cl.copy(); m0=np.zeros((ff.shape[0]+2,ff.shape[1]+2),np.uint8)
    cv2.floodFill(ff,m0,(0,0),128); inside=(ff!=128).astype(np.uint8)
    n,lab,st,ce=cv2.connectedComponentsWithStats((cl==0).astype(np.uint8)&inside)
    voids=[]; courtmask=np.zeros(big.shape,np.uint8)
    fur=np.zeros(big.shape,np.uint8)
    for f in fsegs:
        if f[4]<2.5: 
            a=px(f[0],f[1]); b=px(f[2],f[3]); cv2.line(fur,(int(a[0])+80,int(a[1])+80),(int(b[0])+80,int(b[1])+80),1,1)
    for i in range(1,n):
        A=st[i,4]*RES*RES
        if A>55:
            dens=fur[lab==i].mean(); voids.append((round(A),round(float(dens),4),round(U0+(ce[i][0]-80)*RES,1),round(V0+(ce[i][1]-80)*RES,1)))
            if any(lab[int((c[1]-V0)/RES)+80,int((c[0]-U0)/RES)+80]==i for c in cfg["courts"]): courtmask|=(lab==i).astype(np.uint8)
    if courtmask.any():
        inside[courtmask>0]=0; g=courtmask.copy(); free=(big==0).astype(np.uint8)
        for _ in range(int(1.75/RES)): g=cv2.dilate(g,K(1))&free
        inside[g>0]=0
        n2,l2,s2,_=cv2.connectedComponentsWithStats(big)
        for i in range(1,n2):
            x,y,w,h,_a=s2[i]
            if max(w,h)*RES<5 and courtmask[max(0,y-40):y+h+40,max(0,x-40):x+w+40].mean()>.45: solid[l2[80:-80,80:-80]==i]=0; inside[l2==i]=0
    for q_,val in ((cfg.get("lcourt",[]),0),(cfg.get("lback",[]),1)):
        for r in q_:
            a=R2(r); inside[a[1]+80:a[3]+80,a[0]+80:a[2]+80]=val
            if val==0:
                n2,l2,s2,_=cv2.connectedComponentsWithStats(solid)
                for i in range(1,n2):
                    x,y,w,h,_a=s2[i]
                    if x>a[0]+4 and y>a[1]+4 and x+w<a[2]-4 and y+h<a[3]-4: solid[l2==i]=0
    for r in cfg.get("slab",[]):
        if page<=3 or r[0]>=1318 or (page==4 and 320<r[0]<700):
            a=R2(HPX(r)); inside[a[1]+80:a[3]+80,a[0]+80:a[2]+80]=1
    for r in XSLAB.get(bid,[]):
        if page<=3 or r[0]>-37: a=R2(r); inside[a[1]+80:a[3]+80,a[0]+80:a[2]+80]=1
    for r in cfg.get("court",[]):
        a=R2(HPX(r)); inside[a[1]+80:a[3]+80,a[0]+80:a[2]+80]=0
    inside=cv2.morphologyEx(inside,cv2.MORPH_OPEN,K(8)); inside=inside[80:-80,80:-80] if False else inside
    def polys(mask,off,eps,amin):
        cs,hi=cv2.findContours(mask.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
        if hi is None: return out
        def ring(c):
            q=cv2.approxPolyDP(c,eps/RES,True)[:,0,:].astype(float); return [(round(U0+(x-off+.5)*RES,3),round(V0+(y-off+.5)*RES,3)) for x,y in q]
        for i,c in enumerate(cs):
            if hi[0][i][3]!=-1 or cv2.contourArea(c)*RES*RES<amin: continue
            R=ring(c); hs=[]; j=hi[0][i][2]
            while j!=-1:
                if cv2.contourArea(cs[j])*RES*RES>.15: h=ring(cs[j]); len(h)>=3 and hs.append(h)
                j=hi[0][j][0]
            if len(R)>=3: out.append([R]+hs)
        return out
    walls=polys(solid,0,.07,.04); slab=polys(inside,80,.12,6)
    # --- furniture: closed rectangles = tables, compact blobs = chairs
    F=np.zeros((int(Hh*2.5),int(W*2.5)),np.uint8); fr=RES/2.5
    fp=lambda u,v:(int((u-U0)/fr),int((v-V0)/fr))
    for f in fsegs:
        if f[4]<7: cv2.line(F,fp(f[0],f[1]),fp(f[2],f[3]),255,1)
    wd=cv2.resize(cv2.dilate(wall,K(1)),(F.shape[1],F.shape[0]),interpolation=cv2.INTER_NEAREST)
    F[wd>0]=0
    tables=[]
    cs,hi=cv2.findContours(F,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    for i,c in enumerate(cs):
        if hi[0][i][3]==-1: continue
        (x,y),(w,h),a=cv2.minAreaRect(c); w*=fr; h*=fr; ar=cv2.contourArea(c)*fr*fr
        if min(w,h)<.42 or max(w,h)>6.5 or min(w,h)>2.2 or ar<.32 or ar<.88*w*h: continue
        tables.append([round(U0+x*fr,2),round(V0+y*fr,2),round(w,2),round(h,2),round(a,1)])
    keep=[]
    for t in sorted(tables,key=lambda t:-t[2]*t[3]):
        if all(math.hypot(t[0]-q[0],t[1]-q[1])>.3*min(max(q[2],q[3]),1.4) for q in keep): keep.append(t)
    tables=keep
    tm=np.zeros_like(F)
    for t in tables: cv2.fillPoly(tm,[(cv2.boxPoints((((t[0]-U0)/fr,(t[1]-V0)/fr),((t[2]+.02)/fr,(t[3]+.02)/fr),t[4]))).astype(np.int32)],255)
    G=np.zeros_like(F)
    for f in fsegs:
        if f[4]<.75: cv2.line(G,fp(f[0],f[1]),fp(f[2],f[3]),255,1)
    for P,ff_ in curves:
        if ff_ or bid!="himalaya":
            pts=np.array([fp(*(np.array(P[0])*(1-t)**3+3*np.array(P[1])*t*(1-t)**2+3*np.array(P[2])*t*t*(1-t)+np.array(P[3])*t**3)) for t in (0,.25,.5,.75,1)],np.int32); cv2.polylines(G,[pts],False,255,1)
    G[(wd>0)|(cv2.dilate(tm,K(1))>0)]=0; G=cv2.morphologyEx(G,cv2.MORPH_CLOSE,K(3))
    n,lab,st,ce=cv2.connectedComponentsWithStats(G); chairs=[]
    for i in range(1,n):
        w,h=st[i,2]*fr,st[i,3]*fr
        if .3<=min(w,h) and max(w,h)<=.95: chairs.append((round(U0+ce[i][0]*fr,2),round(V0+ce[i][1]*fr,2)))
    out=[]
    for c in chairs:
        best=None
        for t in tables:
            a=math.radians(t[4]); du,dv=c[0]-t[0],c[1]-t[1]; lx=du*math.cos(a)+dv*math.sin(a); ly=-du*math.sin(a)+dv*math.cos(a)
            qx=max(-t[2]/2,min(t[2]/2,lx)); qy=max(-t[3]/2,min(t[3]/2,ly)); D=math.hypot(lx-qx,ly-qy)
            if D<1.1 and (best is None or D<best[0]): best=(D,math.atan2((qx-lx)*math.sin(a)+(qy-ly)*math.cos(a),(qx-lx)*math.cos(a)-(qy-ly)*math.sin(a)))
        out.append([c[0],c[1],round(best[1],2) if best and best[0]>.02 else 9])
    zones=[r[:4] for r in STAIRS[bid]]+CLEAR.get(bid,{}).get(page,[])
    ins=lambda x,y:any(r[0]-.2<x<r[2]+.2 and r[1]-.2<y<r[3]+.2 for r in zones)
    def on(x,y):
        i,j=int((y-V0)/RES)+80,int((x-U0)/RES)+80; return 0<=i<inside.shape[0] and 0<=j<inside.shape[1] and inside[i,j]>0
    chairs=[c for c in out if not ins(c[0],c[1]) and on(c[0],c[1])]; tables=[t for t in tables if not ins(t[0],t[1]) and on(t[0],t[1])]
    doors=[d for d in doors if not ins(d[0],d[1])]
    cv2.imwrite(os.path.join(HERE,"cache",f"inside_{bid}_{page}{'_raw' if raw else ''}.png"),inside*255); json.dump([U0-80*RES,V0-80*RES],open(os.path.join(HERE,"cache",f"inside_{bid}_{page}{'_raw' if raw else ''}.json"),"w"))
    if raw: return
    json.dump(dict(id=f"{bid}-{page}",walls=walls,slab=slab,doors=doors,stairs=STAIRS[bid],cols=colm,tables=tables,chairs=chairs,shelves=shelves,bbox=[U0,V0,U1,V1]),open(os.path.join(HERE,"cache",f"floor_{bid}_{page}.json"),"w"))
    im=np.full((Hh,W,3),255,np.uint8); im[inside[80:80+Hh,80:80+W]>0]=(225,240,250); im[solid>0]=(40,40,40)
    q=lambda u,v:tuple(int(c) for c in px(u,v))
    for t in tables: cv2.polylines(im,[cv2.boxPoints((px(t[0],t[1]),(t[2]/RES,t[3]/RES),t[4])).astype(np.int32)],True,(200,120,0),2)
    for c in chairs: cv2.circle(im,q(c[0],c[1]),4,(0,160,0),-1)
    for d in doors: cv2.circle(im,q(d[0],d[1]),7,(0,0,255),2)
    for s in STAIRS[bid]:
        cv2.rectangle(im,q(s[0],s[1]),q(s[2],s[3]),(200,0,200),5)
    for x in range(int(U0//10)*10,int(U1),10):
        cv2.line(im,q(x,V0),q(x,V1),(210,180,140),1); cv2.putText(im,str(x),(q(x,V0)[0]+3,26),0,.9,(150,60,0),2)
    for y in range(int(V0//10)*10,int(V1),10):
        cv2.line(im,q(U0,y),q(U1,y),(210,180,140),1); cv2.putText(im,str(y),(3,q(U0,y)[1]-3),0,.9,(150,60,0),2)
    for r in shelves: cv2.rectangle(im,q(r[0]-r[2]/2,r[1]-r[3]/2),q(r[0]+r[2]/2,r[1]+r[3]/2),(0,140,255),-1)
    sc=min(1,1700/W); cv2.imwrite(os.path.join(HERE,"cache",f"dbg_{bid}_{page}.png"),cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA))
    print(bid,page,"walls",len(walls),"pts",sum(len(r) for w in walls for r in w),"doors",len(doors),"stairs",len(stairs),"cols",len(colm),"tables",len(tables),"chairs",len(chairs),"slab",len(slab),"shelves",len(shelves))
if __name__ == "__main__": main(sys.argv[1],int(sys.argv[2]),len(sys.argv)>3)
