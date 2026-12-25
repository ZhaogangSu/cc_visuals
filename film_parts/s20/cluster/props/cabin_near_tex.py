"""render script"""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O=sys.argv[1]; ONLY=sys.argv[2:]; os.makedirs(O,exist_ok=True)
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts'); F=lambda n,s: ImageFont.truetype(os.path.join(FD,n),s)
SR,SB='NotoSansSC-Regular.otf','NotoSansSC-Bold.otf'
A=lambda im: np.asarray(im).astype(np.float32)/255
def save(a,n,q=90):
    im=a if isinstance(a,Image.Image) else Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)); im.save(os.path.join(O,n),quality=q,subsampling=0); print(n,im.size,os.path.getsize(os.path.join(O,n))//1024,'KB')
def blur(a,r):
    a=np.asarray(a,np.float32); H,W=a.shape
    if r>6: k=max(2,int(r/3)); return rs(blur(rs(a,(max(8,W//k),max(8,H//k))),r/k),(W,H))
    n=int(3*r+1); w=np.exp(-(np.arange(-n,n+1)/r)**2/2); w/=w.sum()
    for ax in(0,1):
        p=np.pad(a,((n,n),(0,0)) if ax==0 else ((0,0),(n,n)),'edge'); a=sum(w[i]*(p[i:i+H] if ax==0 else p[:,i:i+W]) for i in range(2*n+1)).astype(np.float32)
    return a
def rs(a,wh): return np.asarray(Image.fromarray(a.astype(np.float32),'F').resize(wh,Image.BICUBIC))
def fbm(w,h,base,seed,oct=6,gain=.55,tile=False,ax=1,ay=1):
    g=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); amp=1; tot=0; f=base
    for o in range(oct):
        nx,ny=max(2,int(f*ax)),max(2,int(f*ay*h/w))
        if nx>w or ny>h: break
        q=g.random((ny,nx)).astype(np.float32)
        if tile: q=np.pad(q,((4,4),(4,4)),'wrap'); r=rs(q,(int(w*(nx+8)/nx),int(h*(ny+8)/ny))); oy,ox=int(h*4/ny),int(w*4/nx); r=r[oy:oy+h,ox:ox+w]
        else: r=rs(q,(w,h))
        out+=amp*r; tot+=amp; amp*=gain; f*=2
    return out/tot
ss=lambda x,a,b: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def job(f):
    if not ONLY or f.__name__ in ONLY: f()
    return f

@job
def weave():
    """render script"""
    N=2048; n=64; p=N//n; r=np.random.default_rng(3)
    Y,X=np.mgrid[0:N,0:N].astype(np.float32); wob=(fbm(N,N,16,5,3,tile=True)-.5)*7; wob2=(fbm(N,N,16,6,3,tile=True)-.5)*7
    Xw,Yw=(X+wob)%N,(Y+wob2)%N; i,j=(Xw//p).astype(int)%n,(Yw//p).astype(int)%n; u,v=(Xw%p)/p*2-1,(Yw%p)/p*2-1
    warp=((i+j)%4<2)
    M=np.zeros((n,n),bool)
    for cy in range(0,n,16):
        for cx in range(0,n,16):
            o=8 if (cy//16)%2 else 0
            for k in range(6): M[(cy+4+k)%n,(cx+o+3+k//2)%n]=True; M[(cy+4+k)%n,(cx+o+4+k//2)%n]=k in(1,2,3,4)
    acc=M[j,i]; warp=warp&~acc

    run_w=((i+j)%4+(v+1)/2)/2; run_f=(((i+j)%4)-2+(u+1)/2)/2
    hw=np.sqrt(np.clip(1-(u*.96)**2,0,1))*(.62+.38*np.sin(np.pi*np.clip(run_w,0,1))); hf=np.sqrt(np.clip(1-(v*.96)**2,0,1))*(.62+.38*np.sin(np.pi*np.clip(run_f,0,1)))
    hf=np.where(acc,np.sqrt(np.clip(1-(v*.9)**2,0,1))*1.08,hf); h=np.where(warp,hw,hf)

    tw=np.where(warp,np.sin((Yw/p*2.0+u*.9)*np.pi*2),np.sin((Xw/p*2.0+v*.9)*np.pi*2)); fib_w=fbm(N,N,256,8,2,tile=True,ay=.18); fib_f=fbm(N,N,256,9,2,tile=True,ax=.18); fib=np.where(warp,fib_w,fib_f)
    h=np.clip(h*(.86+.10*tw)+(fib-.5)*.34,0,1.2)/1.2
    yw,yf=r.random(n),r.random(n); tone=np.where(warp,yw[i],yf[j])
    navy,char,ac=np.array([.050,.062,.092]),np.array([.034,.036,.044]),np.array([.30,.215,.105])
    c=np.where(warp[...,None],navy,char)*(.78+.5*tone[...,None]); c=np.where(acc[...,None],ac*(.8+.4*tone[...,None]),c)
    fl=fbm(N,N,300,12,2,tile=True); c=c*(.55+.65*h[...,None])*(.72+.56*fib[...,None])+ss(fl,.70,.82)[...,None]*.05
    save(np.clip(c,0,1)**(1/2.2),'fabric_col.jpg',88); save(blur(h,.7),'fabric_h.jpg',88)

@job
def cotton():
    N=1024; n=64; p=N//n; Y,X=np.mgrid[0:N,0:N].astype(np.float32); X=(X+(fbm(N,N,12,1,3,tile=True)-.5)*8)%N; Y=(Y+(fbm(N,N,12,2,3,tile=True)-.5)*8)%N
    i,j=(X//p).astype(int)%n,(Y//p).astype(int)%n; u,v=(X%p)/p*2-1,(Y%p)/p*2-1; r=np.random.default_rng(1); tw=.75+.5*r.random(n); tf=.75+.5*r.random(n)
    a=np.clip(1-(u/tw[i])**2,0,1)**.5*(.55+.45*np.cos(v*np.pi/2)); b=np.clip(1-(v/tf[j])**2,0,1)**.5*(.55+.45*np.cos(u*np.pi/2)); h=np.where((i+j)%2==0,a,b)*.9+(fbm(N,N,200,5,2,tile=True)-.5)*.25
    save(blur(np.clip(h,0,1),.8),'cotton_h.jpg',85)

def finger(r,s,ang=0,seed=0):
    """render script"""
    W,H=int(17*s),int(23*s); Y,X=np.mgrid[0:H,0:W].astype(np.float32); x=(X-W/2)/s; y=(Y-H/2)/s
    wx,wy=(fbm(W,H,5,seed,3)-.5)*3.2,(fbm(W,H,5,seed+1,3)-.5)*3.2; x2,y2=x+wx,y+wy; cx,cy=r.uniform(-1.5,1.5),r.uniform(-1,3); k=r.random()
    if k<.6: d=np.where(y2<cy,np.hypot(x2-cx,(y2-cy)*.85),np.abs(x2-cx-(y2-cy)*r.uniform(-.5,.5))*1.0+.0*y2); d=np.where(y2<cy,d,np.maximum(d,np.hypot(x2-cx,(y2-cy)*.25)))
    else: d=np.hypot((x2-cx)*1.1,(y2-cy)*.8)
    rid=.5+.5*np.sin(d*2*np.pi/.47); rid=ss(rid,.25,.8); pres=np.exp(-((x/6.4)**2+(y/9.0)**2)**2.2)
    brk=fbm(W,H,30,seed+2,3); a=pres*(rid*ss(brk,.28,.52)*.85+.22*fbm(W,H,8,seed+3,4)); a=a*(.45+.9*fbm(W,H,3,seed+5,3))
    q=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).rotate(ang,expand=True,resample=Image.BICUBIC); return A(q)
def stamp(D,p,cx,cy,g=1):
    h,w=p.shape; x0,y0=int(cx-w/2),int(cy-h/2); a,b,c,d=max(0,y0),min(D.shape[0],y0+h),max(0,x0),min(D.shape[1],x0+w)
    if a<b and c<d: D[a:b,c:d]=np.maximum(D[a:b,c:d],p[a-y0:b-y0,c-x0:d-x0]*g)

@job
def prints():
    """render script"""
    W=4096; H=int(W*.146/.240); s=W/240; r=random.Random(5); D=np.zeros((H,W),np.float32)
    for k in range(34):
        x,y=r.gauss(.45,.27)*W,r.gauss(.60,.24)*H; stamp(D,finger(r,s,r.gauss(-12,28),100+10*k),x,y,r.uniform(.25,1.0))

    im=Image.new('L',(W,H),0)
    sw=np.zeros((H,W),np.float32)
    for k in range(11):
        L,wd=int(r.uniform(35,95)*s),int(r.uniform(9,13)*s); st=np.random.default_rng(k).random((wd//3,1)).astype(np.float32); st=rs(np.repeat(st,2,1),(L,wd)); al=np.linspace(0,1,L)[None]; vv=np.linspace(-1,1,wd)[:,None]
        p=st*np.clip(1-vv**4,0,1)*ss(al,0,.08)*(1-ss(al,.35,1))*(.6+.6*fbm(L,wd,6,k+40,3)); p=A(Image.fromarray((np.clip(p,0,1)*255).astype(np.uint8)).rotate(r.gauss(4,20)+(180 if r.random()<.4 else 0),expand=True,resample=Image.BICUBIC)); stamp(sw,p,r.uniform(.12,.88)*W,r.uniform(.2,.85)*H,r.uniform(.2,.5))

    Y,X=np.mgrid[0:H,0:W].astype(np.float32); R=np.hypot(X-W*.2,Y-H*2.1); g=np.random.default_rng(9).random(4096).astype(np.float32); g=np.convolve(g,np.ones(5)/5,'same'); arc=g[(R/2.0).astype(int)%4096]; arc=ss(arc,.5,.8)*ss(fbm(W,H,4,77,4),.45,.66)
    haze=ss(fbm(W,H,3,31,5),.40,.72); edge=1-np.minimum(np.minimum(X,W-X),np.minimum(Y,H-Y))/s/7; edge=ss(edge,0,1)*ss(fbm(W,H,20,8,4),.35,.6)
    g=np.maximum(np.maximum(D,sw*.8),np.maximum(arc*.16,haze*.13)); g=np.maximum(g,edge*.35)
    dst=Image.new('L',(W,H),0); d=ImageDraw.Draw(dst)
    for k in range(1700):
        x,y=r.random()*W,H*(1-r.random()**1.6); q=r.random()**5*3.2+.8; d.ellipse([x-q,y-q,x+q,y+q],fill=r.randint(70,255))
    for k in range(46):
        x,y,a=r.random()*W,r.random()*H,r.random()*6.28; L=r.uniform(10,55); c=r.uniform(-.06,.06); pts=[]
        for t in range(14): pts.append((x,y)); a+=c+r.uniform(-.1,.1); x+=math.cos(a)*L/14*2; y+=math.sin(a)*L/14*2
        d.line(pts,fill=r.randint(90,190),width=2)
    dst=A(dst.filter(ImageFilter.GaussianBlur(.8))); save(np.dstack([g,dst,g*0]),'prints.jpg',86)

def scratches(W,H,r,n,Lm,s,ang=None,seg=14,wmin=1):
    im=Image.new('F',(W,H),0); c2=Image.new('F',(W,H),0); s2=Image.new('F',(W,H),0); d=[ImageDraw.Draw(q) for q in(im,c2,s2)]
    for k in range(n):
        x,y=r.uniform(-.05,1.05)*W,r.uniform(-.05,1.05)*H; a=ang(r) if ang else r.uniform(0,6.283); L=min(r.expovariate(1/Lm),Lm*5)*s; cv=r.gauss(0,.9)/max(8,L/s)/3; v=r.random()**2.6*.9+.1; w=wmin if r.random()<.93 else wmin+1
        for t in range(seg):
            a+=cv*L/s/seg; x1,y1=x+math.cos(a)*L/seg,y+math.sin(a)*L/seg; f=v*(math.sin(math.pi*(t+.5)/seg)**.5)*r.uniform(.6,1); q=[(x,y),(x1,y1)]
            d[0].line(q,fill=f,width=w); d[1].line(q,fill=math.cos(2*a),width=w+2); d[2].line(q,fill=-math.sin(2*a),width=w+2); x,y=x1,y1
    return [np.asarray(q) for q in(im,c2,s2)]

@job
def pane():
    """render script"""
    W,H=3072,4778; s=W/360; r=random.Random(21); I,C,S=scratches(W,H,r,5200,16,s)
    I2,C2,S2=scratches(W,H,r,420,55,s,lambda r:r.gauss(.25,.45),24,2); m=I2>0; I=np.maximum(I,I2); C=np.where(m,C2,C); S=np.where(m,S2,S)
    save(np.dstack([I,C*.5+.5,S*.5+.5]),'pane_scratch.jpg',82)
    w,h=1536,2389; s=w/360; Y,X=np.mgrid[0:h,0:w].astype(np.float32); hz=ss(fbm(w,h,4,3,6),.38,.75)*.5; wip=fbm(w,h,40,5,3,ax=.12,ay=1); D=np.zeros((h,w),np.float32)
    for k in range(9): stamp(D,finger(r,s,r.uniform(-60,60),700+k*9),r.uniform(.2,.8)*w,r.uniform(.42,.8)*h,r.uniform(.3,.8))

    fx=np.exp(-(((X-w*.52)/(w*.17))**2+((Y-h*.60)/(h*.07))**2)**1.5)*ss(fbm(w,h,14,12,5),.36,.62); im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im)
    for k in range(26):
        x=r.uniform(.08,.92)*w; y=r.uniform(.35,.9)*h; L=r.uniform(.02,.22)*h; pts=[(x,y)];
        for t in range(12): x+=r.gauss(0,1.1); y+=L/12; pts.append((x,y))
        d.line(pts,fill=r.randint(35,110),width=r.choice((2,3,4))); d.ellipse([x-3,y-3,x+3,y+5],fill=130)
    dr=A(im.filter(ImageFilter.GaussianBlur(1.2))); e=ss(1-np.minimum(np.minimum(X,w-X),np.minimum(Y,h-Y))/s/16,0,1)*fbm(w,h,20,14,4)
    save(np.maximum.reduce([hz*(.35+.8*ss(wip,.4,.7)),D*.8,fx*.75,dr*.7,e*.8]),'pane_dirt.jpg',85)

@job
def frost():
    """render script"""
    N=3072; s=N/200; r=random.Random(33); im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im); hx,hy=.5*N,.70*N; draws=[]
    def fern(x,y,a,L,w,dep,b):
        st=max(5,int(L/11));
        for i in range(st):
            f=i/st; a+=r.gauss(0,.018); x1,y1=x+math.cos(a)*L/st,y+math.sin(a)*L/st; ww=max(1,w*(1-f*.85)); draws.append((dep,[(x,y),(x1,y1)],int(max(1,round(ww))),int(b*(1-.35*f))))
            if dep>0 and i>0:
                for sg in(-1,1):
                    if r.random()<.93: fern(x1,y1,a+sg*(1.047+r.gauss(0,.03)),L*.36*(1-f)**.8*r.uniform(.7,1.15)*(1.35 if dep==2 else 1)+3,w*.55,dep-1,b*.86)
            x,y=x1,y1
    for k in range(58):
        a=r.uniform(0,6.283); L=r.uniform(9,38)*s*(1+.35*math.sin(a-1.2))*(.75+.6*(r.random()<.25)); q=r.uniform(1.6,7)*s; fern(hx+math.cos(a)*q,hy+math.sin(a)*q,a+r.gauss(0,.25),L,r.uniform(3.2,7),2,r.randint(120,235))
    for k in range(130):
        R=r.uniform(14,95)*s; a=r.uniform(0,6.283); x,y=hx+math.cos(a)*R,hy+math.sin(a)*R*.9; L=r.uniform(.8,6.5)*s*(1-.5*R/(95*s)); t=r.random()
        for q in range(6): fern(x,y,t+q*math.pi/3,L*r.uniform(.7,1.05),2.4,1,r.randint(110,240))
    for dep,p,w,b in sorted(draws,key=lambda q:-q[0]): d.line(p,fill=b,width=w)
    a=A(im); Y,X=np.mgrid[0:N,0:N].astype(np.float32); R=np.hypot(X-hx,(Y-hy)*1.08)/s; melt=ss(fbm(N,N,9,4,5),.36,.60); film=np.exp(-(R/26)**2)*.20*fbm(N,N,60,6,4)*ss(R,1.4,3)
    g=np.maximum(np.maximum(a,blur(a,3)*.8)*(.35+.75*melt),film*1.4+blur(a,16)*.35); out=1-ss(R,78,97); save(g*out,'frost.jpg',84)

@job
def tray():
    """render script"""
    W=4096; H=int(W*.29/.43); s=W/430; r=random.Random(8); I,_,_=scratches(W,H,r,2600,14,s); J,_,_=scratches(W,H,r,130,75,s,lambda r:r.gauss(.0,.6),24,2); I=np.maximum(I*.75,J)
    Y,X=np.mgrid[0:H,0:W].astype(np.float32); px=lambda x,y:(x*s,H-y*s)
    G=np.zeros((H,W),np.float32); n1,n2=fbm(W,H,18,4,5),fbm(W,H,90,5,4)
    def ring(cx,cy,R,wd,gn,seed,gap=.42):
        x,y=px(cx,cy); th=np.arctan2(Y-y,X-x); q=fbm(W,H,7,seed,4); d=np.abs(np.hypot(X-x,Y-y)/s-R-(n1-.5)*1.3); k=np.exp(-(d/wd)**2)*ss(q,gap-.12,gap+.1)+np.exp(-((np.hypot(X-x,Y-y)/s-R+.9)/.35)**2)*.5*ss(q,gap,gap+.1); return k*gn

    G=np.maximum(G,ring(94,97,27.5,.75,1.0,40,.36)); G=np.maximum(G,ring(63,110,27.2,.5,.55,41,.50)); G=np.maximum(G,ring(318,196,33,.6,.3,42,.52))
    def drop(cx,cy,R,sd):
        x,y=px(cx,cy); th=np.arctan2(Y-y,X-x); rr=R*(1+.14*np.sin(th*2+sd)+.07*np.sin(th*5+sd*3)); d=np.hypot(X-x,Y-y)/s; return np.maximum(np.exp(-((d-rr)/.28)**2),.35*(d<rr))
    for k in range(17): G=np.maximum(G,drop(r.gauss(105,38),r.gauss(105,36),r.random()**2*3.4+.5,r.random()*6)*r.uniform(.4,1))
    x,y=px(128,120); bl=ss(1-np.hypot((X-x)/s/27+(n1-.5)*.7,(Y-y)/s/13+(n1-.5)*.9),.0,.16); G=np.maximum(G,bl*(.16+.10*n2)+np.exp(-((bl-.35)/.2)**2)*.32)
    g=ss(fbm(W,H,5,60,6),.42,.72)*.5; e=np.minimum(np.minimum(X,W-X),np.minimum(Y,H-Y))/s; g=np.maximum(g,(1-ss(e,4,15))*(.35+.8*ss(n2,.4,.6))*ss(n1,.3,.6)); w=ss(fbm(W,H,60,13,3,ay=.10),.60,.80)*ss(n1,.45,.62)*.6
    P=np.zeros((H,W),np.float32)
    for k in range(10): stamp(P,finger(r,s,r.uniform(-50,50),900+k*9),r.uniform(.05,.95)*W,r.uniform(.05,.6)*H,r.uniform(.3,.8))
    save(np.dstack([I,G,np.maximum.reduce([g,w,P*.7])]),'tray.jpg',84)

LON0,LON1,LAT0,LAT1=113.5,145.5,22.55,38.0
LAND={'cn':[(110,39),(110,21.5),(113.5,22.2),(114.3,22.5),(115.2,22.8),(116.6,23.1),(117.3,23.7),(118.1,24.4),(118.7,24.8),(119.1,25.3),(119.6,25.5),(119.45,26.0),(119.9,26.6),(120.4,27.2),(120.8,27.9),(121.5,28.3),(121.6,29.1),(122.0,29.8),(121.2,30.25),(120.8,30.35),(121.9,30.9),(121.8,31.5),(120.9,31.95),(121.8,32.1),(120.9,32.9),(120.3,34.1),(119.3,34.8),(119.6,35.4),(120.5,36.1),(122.4,36.9),(122.3,37.4),(121.1,37.6),(119.9,37.3),(118.9,37.4),(118.9,38.1),(117.7,38.7),(117.7,39.5)],
 'kr':[(126,39.5),(125.0,38.0),(126.6,37.4),(126.4,36.6),(126.6,35.6),(126.3,34.6),(127.5,34.7),(129.0,35.1),(129.5,36.0),(129.3,37.2),(128.3,38.6),(128,39.5)],
 'ky':[(130.9,33.9),(130.0,33.5),(129.7,32.7),(130.3,32.6),(130.2,31.3),(130.7,31.1),(131.3,31.4),(131.9,32.8),(131.6,33.6)],
 'sh':[(132.1,33.4),(132.9,32.8),(133.6,33.5),(134.2,33.3),(134.7,33.9),(134.1,34.35),(133.0,34.1)],
 'ho':[(130.9,34.0),(131.0,34.45),(132.6,35.4),(133.3,35.5),(135.2,35.7),(136.0,35.8),(136.1,36.2),(136.7,37.3),(137.3,37.5),(137.1,36.8),(138.3,37.2),(139.2,38.1),(139.8,39.4),(142,39.4),(141.5,38.3),(140.95,38.0),(141.0,37.0),(140.6,36.3),(140.85,35.7),(140.3,35.15),(139.85,34.95),(139.95,35.6),(139.65,35.2),(138.8,34.65),(138.2,34.6),(137.0,34.6),(136.8,35.05),(136.6,34.6),(136.9,34.25),(135.8,33.5),(135.1,34.2),(135.3,34.7),(134.0,34.6),(132.5,34.2),(131.6,34.0)],
 'tw':[(121.5,25.3),(122.0,25.0),(121.6,24.0),(120.9,21.95),(120.3,22.6),(120.1,23.5),(120.7,24.6)],
 'i1':[(128.1,26.8),(128.3,26.7),(127.75,26.1),(127.7,26.3)],'i2':[(129.4,28.5),(129.7,28.4),(129.3,28.1)],'i3':[(126.2,33.4),(126.9,33.5),(126.8,33.25),(126.3,33.2)],'i4':[(130.4,30.4),(130.65,30.35),(130.5,30.2)],'i5':[(124.1,24.55),(124.3,24.5),(124.15,24.35)],'i6':[(129.2,34.6),(129.4,34.5),(129.25,34.15)]}
FZ,NRT=(119.66,25.93),(140.39,35.77); MID=(131.6,28.9)
def UV(lo,la): return (lo-LON0)/(LON1-LON0),(la-LAT0)/(LAT1-LAT0)
@job
def map_():
    W,H=4096,2304; K=2; r=random.Random(4); XY=lambda lo,la:((lo-LON0)/(LON1-LON0)*W,(1-(la-LAT0)/(LAT1-LAT0))*H)
    def rough(p,q,d,am):
        if d==0: return [p]
        dx,dy=q[0]-p[0],q[1]-p[1]; o=r.gauss(0,am); m=((p[0]+q[0])/2-dy*o,(p[1]+q[1])/2+dx*o); return rough(p,m,d-1,am)+rough(m,q,d-1,am)
    L=Image.new('L',(W,H),0); d=ImageDraw.Draw(L); lines=[]
    for k,pts in LAND.items():
        out=[]
        for a,b in zip(pts,pts[1:]+pts[:1]): out+=rough(XY(*a),XY(*b),5,.13)
        d.polygon(out,fill=255); lines.append(out)
    for k in range(150):
        a=r.choice(LAND['cn'][3:26]); x,y=XY(a[0]+abs(r.gauss(.12,.22)),a[1]+r.gauss(0,.25)); q=r.uniform(1.5,6); d.ellipse([x-q,y-q*r.uniform(.5,1),x+q,y+q],fill=255)
    m=A(L); shelf=blur(m,55)*.6+blur(m,160)*.6; n=fbm(W,H,14,2,7,.6); hgt=fbm(W,H,22,6,7,.56)*blur(m,20); gx=np.gradient(blur(hgt,1.5),axis=1)-np.gradient(blur(hgt,1.5),axis=0)*-1; rel=np.clip(gx*46,-1,1)
    deep,shal=np.array([.012,.055,.135]),np.array([.045,.20,.33]); sea=deep+(shal-deep)*np.clip(shelf*(.8+.5*n),0,1)[...,None]; sea*=(.86+.28*n)[...,None]
    lo_,hi_=np.array([.17,.27,.14]),np.array([.42,.36,.22]); land=lo_+(hi_-lo_)*ss(hgt,.42,.62)[...,None]; land=np.clip(land*(1+.75*rel[...,None]),0,1); im=Image.fromarray((np.clip(np.where(m[...,None]>.5,land,sea),0,1)*255).astype(np.uint8)); d=ImageDraw.Draw(im)
    for o in lines: d.line(o+o[:1],fill=(150,186,176),width=3,joint='curve')
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); q=ImageDraw.Draw(ov)
    for lo in range(115,146,5): x=XY(lo,30)[0]; q.line([(x,0),(x,H)],fill=(190,220,240,26),width=2)
    for la in range(25,38,5): y=XY(120,la)[1]; q.line([(0,y),(W,y)],fill=(190,220,240,26),width=2)
    P=lambda t:tuple((1-t)**2*a+2*t*(1-t)*b+t*t*c for a,b,c in zip(NRT,MID,FZ)); PT=[XY(*P(t/900)) for t in range(901)]; acc=0; on=True; seg=[PT[0]]
    for a,b in zip(PT,PT[1:]):
        acc+=math.dist(a,b); seg.append(b)
        if acc>(44 if on else 26):
            if on: q.line(seg,fill=(255,214,110,255),width=11,joint='curve')
            seg=[b]; acc=0; on=not on
    im.paste(ov,(0,0),ov)
    def lab(lo,la,zh,en,size,an='l',big=False,dx=26,dy=0):
        x,y=XY(lo,la); R=20 if big else 10; d.ellipse([x-R-5,y-R-5,x+R+5,y+R+5],fill=(8,22,40)); d.ellipse([x-R,y-R,x+R,y+R],fill=(255,96,52) if big else (232,238,240)); x+=dx if an=='l' else -dx; y+=dy
        kw=dict(stroke_width=6,stroke_fill=(7,22,42)); d.text((x,y),zh,font=F(SB if big else SR,size),fill=(255,255,255) if big else (222,230,234),anchor=an+'s',**kw); d.text((x,y+6),en,font=F(SR,int(size*.52)),fill=(196,210,218),anchor=an+'t',**kw)
    lab(*FZ,'福州','Fuzhou',150,'r',True,44,-10); lab(*NRT,'东京 成田','Tokyo Narita',104,'r',True,-330,-60); lab(121.47,31.23,'上海','Shanghai',84); lab(121.55,25.05,'台北','Taipei',74,dx=30,dy=24); lab(118.1,24.5,'厦门','Xiamen',70,'r',dy=24); lab(135.5,34.7,'大阪','Osaka',74,dy=-44); lab(127.0,37.55,'首尔','Seoul',74); lab(120.4,36.1,'青岛','Qingdao',70,'r'); lab(127.7,26.2,'冲绳','Okinawa',66); lab(130.4,33.6,'福冈','Fukuoka',66,dy=-50)
    ft=F(SR,92);
    for (lo,la,t) in((123.6,28.6,'东  海'),(136.5,30.6,'太  平  洋')): x,y=XY(lo,la); d.text((x,y),t,font=ft,fill=(74,128,164),anchor='mm')
    save(im,'map.jpg',88)

@job
def ui():
    """render script"""
    W,H=2048,256; im=Image.new('RGB',(W,H),(6,17,34)); d=ImageDraw.Draw(im); d.rectangle([0,0,W,5],fill=(48,110,150)); f=F(SR,58); f2=F(SR,38); g=(150,180,198); w=(238,243,245)
    d.text((60,66),'距目的地',font=f,fill=g,anchor='lm'); d.text((60,142),'Distance to destination',font=f2,fill=(98,128,148),anchor='lm'); d.text((760,96),'km',font=f,fill=w,anchor='lm')
    d.text((980,66),'剩余时间',font=f,fill=g,anchor='lm'); d.text((980,142),'Time remaining',font=f2,fill=(98,128,148),anchor='lm'); d.text((1500,96),'min',font=f,fill=w,anchor='lm')
    d.text((1988,66),'福州长乐',font=f,fill=w,anchor='rm'); d.text((1988,142),'FOC',font=f2,fill=(98,128,148),anchor='rm'); save(im,'strip.png')
    D=Image.new('L',(1280,192),0); d=ImageDraw.Draw(D)
    for k in range(10): d.text((128*k+64,96),str(k),font=F(SB,168),fill=255,anchor='mm')
    save(D,'digits.png')
    P=Image.new('L',(1024,1024),0); d=ImageDraw.Draw(P); c=512; M=lambda pts:[(c+x*4.4,c-y*4.4) for x,y in pts]
    half=[(0,100),(5,94),(8,82),(9,60),(9,34),(98,-20),(98,-32),(9,-8),(8,-58),(38,-82),(38,-92),(3,-80),(0,-88)]; d.polygon(M(half+[(-x,y) for x,y in half[::-1]]),fill=255)
    for sx in(-1,1):
        for ex,ey in((34,12),):
            d.rounded_rectangle([c+(sx*ex-5)*4.4,c-(ey+6)*4.4,c+(sx*ex+5)*4.4,c-(ey-14)*4.4],20,fill=255)
    P=P.resize((256,256),Image.LANCZOS); hal=P.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(2)); save(np.dstack([A(P),A(hal),A(P)*0]),'plane.png')

@job
def card():
    """render script"""
    W,H=1200,1920; im=Image.new('RGB',(W,H),(236,238,234)); d=ImageDraw.Draw(im); red,ink,blu=(188,44,34),(34,40,48),(38,84,128)
    d.rectangle([0,0,W,300],fill=red); d.text((70,120),'安全须知',font=F(SB,150),fill=(250,248,240),anchor='lm'); d.text((74,232),'SAFETY  INSTRUCTIONS',font=F(SB,62),fill=(250,230,214),anchor='lm'); d.text((1130,232),'请勿带离飞机',font=F(SR,40),fill=(250,230,214),anchor='rm')
    def person(x,y,s,c=(214,176,146),sh=(70,112,150)): d.ellipse([x-26*s,y-120*s,x+26*s,y-62*s],fill=c,outline=ink,width=4); d.rounded_rectangle([x-46*s,y-58*s,x+46*s,y+60*s],int(26*s),fill=sh,outline=ink,width=4)
    for k in range(6):
        x0,y0=60+(k%2)*550,350+(k//2)*510; d.rounded_rectangle([x0,y0,x0+530,y0+470],22,fill=(250,250,247),outline=(120,130,136),width=4); d.ellipse([x0+16,y0+16,x0+76,y0+76],fill=blu); d.text((x0+46,y0+45),str(k+1),font=F(SB,44),fill=(255,255,255),anchor='mm'); cx,cy=x0+265,y0+260
        if k==0: person(cx,cy,1.5); d.line([(cx-80,cy+50),(cx+80,cy+64)],fill=ink,width=26); d.rounded_rectangle([cx-26,cy+34,cx+30,cy+82],6,fill=(196,200,204),outline=ink,width=4)
        if k==1: person(cx-60,cy+30,1.3); d.polygon([(cx-90,cy-60),(cx-28,cy-60),(cx-44,cy-16),(cx-74,cy-16)],fill=(238,200,60),outline=ink); d.line([(cx-58,cy-60),(cx+40,cy-190),(cx+120,cy-190)],fill=ink,width=6)
        if k==2: person(cx,cy,1.4,sh=(236,190,40)); d.line([(cx-20,cy-60),(cx-20,cy+80)],fill=red,width=10); d.line([(cx+20,cy-60),(cx+20,cy+80)],fill=red,width=10); d.rectangle([cx-70,cy+8,cx+70,cy+28],fill=ink)
        if k==3: d.rounded_rectangle([cx-190,cy-110,cx+190,cy+110],90,fill=(206,214,218),outline=ink,width=5); [d.rounded_rectangle([cx-150+i*62,cy-24,cx-116+i*62,cy+22],8,fill=(90,120,146)) for i in range(5)]; d.rectangle([cx-24,cy-70,cx+24,cy+80],fill=(60,150,84)); [d.polygon([(cx-60*q,cy+130),(cx-120*q,cy+130),(cx-120*q,cy+112),(cx-170*q,cy+146),(cx-120*q,cy+180),(cx-120*q,cy+160),(cx-60*q,cy+160)],fill=(60,150,84)) for q in(-1,1)]
        if k==4: d.rounded_rectangle([cx-70,cy-120,cx+70,cy+130],20,fill=(44,48,56),outline=ink,width=4); d.rounded_rectangle([cx-54,cy-96,cx+54,cy+96],6,fill=(120,170,200)); d.line([(cx-140,cy-140),(cx+140,cy+140)],fill=red,width=20); d.ellipse([cx-196,cy-190,cx+196,cy+196],outline=red,width=20)
        if k==5: d.rounded_rectangle([cx-130,cy-14,cx+100,cy+22],8,fill=(250,250,250),outline=ink,width=4); d.rectangle([cx+60,cy-14,cx+100,cy+22],fill=(230,140,60)); [d.arc([cx+70+i*22,cy-120,cx+120+i*22,cy-20],90,270,fill=(120,124,128),width=6) for i in range(2)]; d.line([(cx-140,cy-140),(cx+140,cy+140)],fill=red,width=20); d.ellipse([cx-196,cy-190,cx+196,cy+196],outline=red,width=20)
    a=A(im); n=fbm(W,H,6,3,6); r=random.Random(3); I,_,_=scratches(W,H,r,420,20,8); a=a*(1-.18*ss(n,.45,.75))[...,None]*np.array([1,.985,.95]); a=np.maximum(a,I[...,None]*.5); e=np.roll(a[...,0],3,1); a[...,0]=e; save(a,'card.jpg',88)
