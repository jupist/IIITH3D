"""Debug: draw plan linework coloured by CAD layer group so wall layers can be chosen by eye."""
import sys,pymupdf,cv2,numpy as np,collections,re
pdf,page,z,out=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
crop=[float(v) for v in sys.argv[5].split(',')] if len(sys.argv)>5 else None
pg=pymupdf.open(pdf)[page]; x0,y0,x1,y1=crop or tuple(pg.rect)
im=np.full((int((y1-y0)*z),int((x1-x0)*z),3),255,np.uint8)
L=collections.Counter(); D=pg.get_drawings()
for g in D:
    for i in g['items']:
        if i[0]=='l': L[g.get('layer')]+=abs(i[1].x-i[2].x)+abs(i[1].y-i[2].y)
pal=[(0,0,0),(0,0,220),(220,0,0),(0,150,0),(200,0,200),(0,140,255),(160,160,0),(100,60,20),(130,130,130),(180,105,255)]
top=[k for k,_ in L.most_common(10)]
for g in D:
    k=g.get('layer'); c=pal[top.index(k)] if k in top else (200,200,120)
    P=lambda p:(int((p.x-x0)*z),int((p.y-y0)*z))
    for i in g['items']:
        if i[0]=='l': cv2.line(im,P(i[1]),P(i[2]),c,1)
        elif i[0]=='re': cv2.rectangle(im,P(i[1].tl),P(i[1].br),c,1)
        elif i[0]=='qu': cv2.polylines(im,[np.array([P(i[1].ul),P(i[1].ur),P(i[1].lr),P(i[1].ll)])],True,c,1)
for n,k in enumerate(top): cv2.putText(im,str(k)[:26],(6,16+15*n),0,.45,pal[n],1)
cv2.imwrite(out,im)
