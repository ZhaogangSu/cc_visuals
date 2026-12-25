"""render script"""
import numpy as np,os,math
from PIL import Image,ImageDraw,ImageFilter
H=os.path.dirname(os.path.abspath(__file__))+'/'; S=2048; r=np.random.default_rng(13)
def noise(s,oct=5,base=4,seed=0):
    q=np.random.default_rng(seed); a=np.zeros((s,s)); w=1; t=0
    for i in range(oct):
        n=base*2**i; g=q.random((n,n)); g=np.pad(g,2,mode='wrap'); im=Image.fromarray((g*255).astype('uint8')).resize((s*(n+4)//n,)*2,Image.BICUBIC); k=s*2//n; b=np.asarray(im,float)[k:k+s,k:k+s]/255; a+=b*w; t+=w; w*=.55
    a/=t; return (a-a.min())/(a.max()-a.min())
R=np.zeros((S,S))
def stamp(A,cx,cy,q):
    h,w=q.shape; ys=(np.arange(h)+int(cy)-h//2)%S; xs=(np.arange(w)+int(cx)-w//2)%S; A[np.ix_(ys,xs)]=np.maximum(A[np.ix_(ys,xs)],q)
px=S/130
n1=noise(400,5,5,3); n2=noise(400,5,5,4)
for k in range(34):
    w=400; y,x=np.mgrid[-1:1:w*1j,-1:1:w*1j]; a=r.uniform(0,6.28); u=x*math.cos(a)+y*math.sin(a); v=-x*math.sin(a)+y*math.cos(a); sc=w/2/px
    U,V=u*sc,v*sc; W=np.roll(n1,r.integers(400),0)*2.2+np.roll(n2,r.integers(400),1)*1.1
    d=np.hypot(U*1.15,(V+1.5)*.72+.25*np.abs(U))+W; rid=.5+.5*np.sin(d*6.28/.5); m=np.clip(1.15-np.hypot(U/7.6,V/10.2)**4,0,1)*np.clip(np.roll(n2,r.integers(400),0)*2.3-.55,0,1)
    smear=r.random()<.35; q=m*(rid*.75+.2)*r.uniform(.45,1)
    if smear: L=r.integers(20,70); q=sum(np.roll(q,i,0) for i in range(0,L,3))/len(range(0,L,3))
    stamp(R,r.integers(S),r.integers(S),q)
cl=noise(S,6,3,9); R=np.clip(R+np.clip(cl-.55,0,1)*1.1,0,1)
im=Image.new('L',(S,S),0); d=ImageDraw.Draw(im)
for k in range(1500):
    x,y=r.random(2)*S; a=r.normal(.5,.9); l=min(900,r.exponential(90)); b=r.normal(0,.12); g=int(r.uniform(30,255)*(.4 if r.random()<.8 else 1)); P=[(x+l*t*math.cos(a+b*t),y+l*t*math.sin(a+b*t)) for t in np.linspace(0,1,8)]
    for ox in(0,-S):
        for oy in(0,-S): d.line([(p[0]+ox,p[1]+oy) for p in P],fill=g,width=1 if r.random()<.93 else 2)
G=np.asarray(im,float)/255
im=Image.new('L',(S,S),0); d=ImageDraw.Draw(im)
for k in range(5200): x,y=r.random(2)*S; s=r.exponential(.9)+.4; d.ellipse((x-s,y-s,x+s,y+s),fill=int(r.uniform(60,255)))
for k in range(130):
    x,y=r.random(2)*S; a=r.random()*6; P=[]
    for i in range(int(r.integers(8,40))): P.append((x,y)); a+=r.normal(0,.35); x+=5*math.cos(a); y+=5*math.sin(a)
    d.line(P,fill=int(r.uniform(90,220)),width=int(r.integers(1,3)))
Bm=np.asarray(im.filter(ImageFilter.GaussianBlur(.6)),float)/255*np.clip(cl*1.6-.1,0,1)
Image.fromarray((np.stack([R,G,Bm],2)*255).astype('uint8')).save(H+'pk_grime.jpg',quality=86); print(os.path.getsize(H+'pk_grime.jpg'))
