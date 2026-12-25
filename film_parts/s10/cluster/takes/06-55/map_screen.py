"""render script"""
import math,random,os
from PIL import Image,ImageDraw,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); W,T=1542,720; K=3; R=random.Random(4)
def base():
    im=Image.new('RGB',(W*K,T*K),(196,199,196)); d=ImageDraw.Draw(im); a=math.radians(-17); c,s=math.cos(a),math.sin(a)
    P=lambda x,y:((W/2+c*x-s*y)*K,(T/2+s*x+c*y)*K)
    poly=lambda q,f:d.polygon([P(*p) for p in q],fill=f)
    X=[-1010+i*118+R.uniform(-16,16) for i in range(19)]; Y=[-720+i*84+R.uniform(-8,8) for i in range(19)]
    for i in range(18):
        for j in range(18):
            x0,x1,y0,y1=X[i]+7,X[i+1]-7,Y[j]+6,Y[j+1]-6; g=R.randint(-5,5); poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],(214+g,214+g,207+g)); x=x0+4
            while x<x1-14:
                w=R.uniform(9,26); w=min(w,x1-4-x)
                for u0,u1 in ((y0+3,(y0+y1)/2-3),((y0+y1)/2+3,y1-3)):
                    if R.random()<.8: h=R.randint(-6,4); poly([(x,u0),(x+w-2,u0),(x+w-2,u1-R.uniform(0,12)),(x,u1-R.uniform(0,12))],(200+h,199+h,193+h))
                x+=w
    poly([(X[5]+7,Y[10]+6),(X[7]-7,Y[10]+6),(X[7]-7,Y[13]-6),(X[5]+7,Y[13]-6)],(160,184,150))
    L=lambda q,w,f:(d.line([P(*p) for p in q],fill=f,width=round(w*K),joint='curve'),[d.ellipse([P(*p)[0]-w*K/2,P(*p)[1]-w*K/2,P(*p)[0]+w*K/2,P(*p)[1]+w*K/2],fill=f) for p in q])
    for i in (3,8,12): L([(X[i],-900),(X[i],900)],17,(236,236,232))
    for j in (6,11): L([(-1100,Y[j]),(1100,Y[j])],17,(236,236,232))
    shore=[(330,-900),(352,-420),(318,-250),(372,-90),(350,60),(410,230),(388,420),(450,900)]
    poly(shore+[(1500,900),(1500,-900)],(128,160,178))
    for y in range(-520,560,74): l=R.uniform(90,170); poly([(322,y),(372+l,y-3),(372+l,y+25),(322,y+28)],(188,190,186))
    hw=[(-1100,360),(-700,250),(-300,205),(20,120),(190,-60),(235,-300),(240,-900)]
    L(hw,30,(170,140,84)); L(hw,23,(226,190,116)); L(hw,2,(170,140,84))
    return im,P,X,Y
def dot(im,P,p,trail):
    d=ImageDraw.Draw(im,'RGBA'); q=[P(*t) for t in trail]
    for a,b in zip(q,q[1:]):
        n=max(1,int(math.dist(a,b)/(17*K)))
        for k in range(n): x,y=a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n; r=4.2*K; d.ellipse([x-r,y-r,x+r,y+r],fill=(30,92,190,150))
    x,y=P(*p)
    for r,f in ((128,(40,120,235,52)),(123,(40,120,235,34)),(56,(20,40,70,70)),(52,(252,253,255,255)),(39,(12,88,240,255))): r*=K; d.ellipse([x-r,y-r,x+r,y+r],fill=f)

    for cx,cy in ((W-70,T-150),(W-70,T-70)): d.ellipse([(cx-31)*K,(cy-31)*K,(cx+31)*K,(cy+31)*K],fill=(246,247,248,255))
    cx,cy=W-70,T-70; d.ellipse([(cx-13)*K,(cy-13)*K,(cx+13)*K,(cy+13)*K],outline=(60,70,84,255),width=4*K); d.ellipse([(cx-5)*K,(cy-5)*K,(cx+5)*K,(cy+5)*K],fill=(60,70,84,255))
    cx,cy=W-70,T-150; d.rectangle([(cx-13)*K,(cy-2)*K,(cx+13)*K,(cy+2)*K],fill=(60,70,84,255)); d.rectangle([(cx-2)*K,(cy-13)*K,(cx+2)*K,(cy+13)*K],fill=(60,70,84,255))
    im=im.resize((W,T),Image.LANCZOS); m=Image.new('L',(W*2,T*2),0); ImageDraw.Draw(m).rounded_rectangle([0,0,W*2-1,T*2-1],150,fill=255); o=Image.new('RGB',(W,T)); o.paste(im,(0,0),m.resize((W,T),Image.LANCZOS)); return o
im,P,X,Y=base(); x3,x8=X[8],X[8]; A=(X[8],Y[11]); B=(X[8],Y[9]); tr=[(X[3],Y[11]+230),(X[3],Y[11]),A]
for n,p,t in (('map_a',A,tr),('map_b',B,tr+[B])):
    o=dot(im.copy(),P,p,t); o.save(f'{H}/{n}_flat.png'); o.rotate(-90,expand=True).save(f'{H}/{n}.png',optimize=True)
