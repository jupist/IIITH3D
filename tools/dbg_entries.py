import json,sys
from PIL import Image,ImageDraw
F=json.load(open('public/data/floors.json'));T=[]
def crop(b,fi,cu,cv,lab,R=11,S=22):
    f=F[b]['floors'][fi];im=Image.new('RGB',(2*R*S,2*R*S),'white');d=ImageDraw.Draw(im);q=lambda p:((p[0]-cu+R)*S,(p[1]-cv+R)*S)
    for s in f['slab']:
        d.polygon([q(p) for p in s[0]],fill='#e8f0ff')
        for h in s[1:]: d.polygon([q(p) for p in h],fill='#ffffff')
    for w in f['walls']: d.polygon([q(p) for p in w[0]],fill='#555')
    for s in f['shape']:
        for r in s: d.line([q(p) for p in r]+[q(r[0])],fill='red',width=3)
    for u in f['up']: d.rectangle([q((min(u[0],u[2]),min(u[1],u[3]))),q((max(u[0],u[2]),max(u[1],u[3])))],outline='green',width=3)
    for x in f['doors']: d.ellipse([q((x[0]-.2,x[1]-.2)),q((x[0]+.2,x[1]+.2))],fill='orange')
    x=q((cu,cv));d.ellipse([x[0]-6,x[1]-6,x[0]+6,x[1]+6],fill='blue');d.text((5,5),f'{lab} {b} ({cu},{cv})',fill='black');T.append(im)
for b in F:
    for i,e in enumerate(F[b]['entry']): crop(b,0,e[0],e[1],f'e{i}')
crop('himalaya',0,-150.2,12,'s0');crop('vindhya',0,61.7,-30,'s1');crop('himalaya',2,-150.2,12,'s2_0')
n=len(T);c=5;W=T[0].width;im=Image.new('RGB',(W*c,W*((n+c-1)//c)),'#ccc')
for i,t in enumerate(T): im.paste(t,((i%c)*W,(i//c)*W))
im.resize((im.width*4//5,im.height*4//5)).save(sys.argv[1])
