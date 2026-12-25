
import sys,os,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFile; ImageFile.MAXBLOCK=1<<26
SRC,OUT=sys.argv[1:3]; ONLY=sys.argv[3:]; HERE=os.path.dirname(os.path.abspath(__file__)); FD=os.path.join(HERE,'..','fonts')+'/'
def fbm(h,w,beta=1.6,seed=0,ax=1.,ay=1.,lo=0,hi=1e9):
    """render script"""
    r=np.random.default_rng(seed); s=np.fft.rfft2(r.standard_normal((h,w)).astype(np.float32))
    fy=np.fft.fftfreq(h)[:,None]*h*ay; fx=np.fft.rfftfreq(w)[None]*w*ax; f=np.sqrt(fx*fx+fy*fy); f[0,0]=1
    a=f**(-beta/2*1.0); a[(f<lo)|(f>hi)]=0; a[0,0]=0; n=np.fft.irfft2(s*a,(h,w)); n=(n-n.mean())/n.std(); return np.clip(n*.18+.5,0,1).astype(np.float32)
def st(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def sv(n,a,q=86):
    if a.ndim==3: Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{n}.jpg',quality=q,subsampling=0,optimize=True)
    else: Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{n}.jpg',quality=q,optimize=True)
    print(n,a.shape,os.path.getsize(f'{OUT}/{n}.jpg')//1024,'kB',flush=True)
def line(im,p,v,t=1):
    """render script"""
    m=np.zeros(im.shape,np.uint8); q=(np.asarray(p,np.float32)*16).round().astype(np.int32)
    x0,y0=np.maximum(q.min(0)//16-6,0); x1,y1=q.max(0)//16+7
    if x1<=0 or y1<=0 or x0>=im.shape[1] or y0>=im.shape[0]: return
    s=np.zeros((min(y1,im.shape[0])-y0,min(x1,im.shape[1])-x0),np.uint8); cv2.polylines(s,[q-np.array([x0,y0])*16],False,255,t,cv2.LINE_AA,4); im[y0:y0+s.shape[0],x0:x0+s.shape[1]]+=s.astype(np.float32)/255*v
def tile(f,p,v,t,H):
    for o in (-H,0,H): line(f,[(x,y+o) for x,y in p],v,t)
want=lambda n:not ONLY or n in ONLY
def weave():
    N=1024;T=40;c=N/T; y,x=np.mgrid[0:N,0:N].astype(np.float32); r=np.random.default_rng(3)
    x=x+(fbm(N,N,2.4,1,lo=1,hi=60)-.5)*9; y=y+(fbm(N,N,2.4,2,lo=1,hi=60)-.5)*9
    i=np.floor(x/c).astype(int)%T; j=np.floor(y/c).astype(int)%T; u=x/c%1-.5; v=y/c%1-.5
    ww=.92+.13*r.standard_normal(T); wf=.92+.13*r.standard_normal(T)
    up=((i+j)%2==0)
    cw=np.sqrt(np.clip(1-(u/(.5*np.clip(ww[i],.7,1.05)))**2,0,1)); cf=np.sqrt(np.clip(1-(v/(.5*np.clip(wf[j],.7,1.05)))**2,0,1))
    a=cw*(.55+.45*np.cos(np.pi*v)*np.where(up,1,-1)); b=cf*(.55+.45*np.cos(np.pi*u)*np.where(up,-1,1))
    fib=fbm(N,N,.6,5,ay=6,lo=60)*.10*(a>b)+fbm(N,N,.6,6,ax=6,lo=60)*.10*(a<=b)
    h=np.maximum(a,b)*.86+fib; h=cv2.GaussianBlur(np.tile(h,(3,3)),(0,0),1.6)[N:2*N,N:2*N]
    h=h*(.75+.5*fbm(N,N,2,8,hi=12)); sv('belt_weave',h/h.max(),90)
def belt():
    W,H=2048,6144; pm=W/.686; r=np.random.default_rng(11)
    big=fbm(H,W,2.2,1,ay=.5,hi=30); mid=fbm(H,W,1.5,2,lo=8); fine=fbm(H,W,.5,3,lo=300); lng=fbm(H,W,1.3,4,ay=26,lo=3)
    x=(np.arange(W)/W-.5)*.686; X=x[None]
    lane=np.exp(-((np.abs(X)-.215)/.045)**2)*.8+np.exp(-((np.abs(X)-.05)/.12)**2)*.35+np.exp(-((np.abs(X)-.335)/.012)**2)*.9
    dust=.30*st(big,.42,.80)+.20*st(mid,.5,.85)+.16*(fine-.5); scuff=lane*st(lng,.52,.86)*(.35+.65*st(mid,.35,.7))*.55
    f=np.zeros((H,W),np.float32); cut=np.zeros((H,W),np.float32)
    for k in range(900):
        L=r.gamma(1.6,.07)*pm; x0=r.choice([-1,1])*r.normal(.2,.1) if r.random()<.75 else r.uniform(-.34,.34); x0=(x0/.686+.5)*W; y0=r.uniform(0,H); a=r.normal(0,.05) if r.random()<.8 else r.uniform(-1.5,1.5); b=r.normal(0,.10); n=14
        t=np.linspace(0,1,n); p=np.stack([x0+L*t*np.sin(a+b*t),y0+L*t*np.cos(a+b*t)],1)+r.normal(0,.5,(n,2)); tile(f,p,r.uniform(.06,.42)*min(1,60/(L+1)+.4),1 if r.random()<.82 else 2,H)
    for k in range(60):
        x0,y0=r.uniform(0,W),r.uniform(0,H); a=r.normal(0,.5); L=r.uniform(.02,.12)*pm; w=int(r.integers(5,26)); b=r.normal(0,.5)
        for q in range(w):
            t=np.linspace(r.uniform(0,.3),r.uniform(.6,1),9); px=x0+q*2.2; p=np.stack([px+L*t*np.sin(a+b*t),y0+L*t*np.cos(a+b*t)],1); tile(f,p,r.uniform(.03,.20),1,H)
    for k in range(16):
        x0,y0=r.uniform(0,W),r.uniform(0,H); a=r.uniform(-1.2,1.2); L=r.uniform(.012,.05)*pm; t=np.linspace(0,1,6); p=np.stack([x0+L*t*np.sin(a),y0+L*t*np.cos(a)],1)+r.normal(0,1.,(6,2)); tile(cut,p,1,2,H); tile(f,p+[2.2,0],.35,1,H)
    res=np.zeros((H,W),np.float32)
    tn=fbm(H,W,1.8,21,lo=20)
    for (cx,cy,w,h,a) in ((-.16,.31,.048,.16,8),(.21,.83,.048,.10,-4),(.02,1.22,.024,.12,33),(-.25,1.52,.048,.07,85),(.12,1.83,.05,.21,2),(-.04,.62,.019,.09,-60)):
        yy,xx=np.mgrid[0:H,0:W]; dx=xx/pm-.343-cx; dy=yy/pm-cy; ca,sa=np.cos(np.radians(a)),np.sin(np.radians(a)); u=dx*ca+dy*sa; v=-dx*sa+dy*ca; d=np.minimum(w/2-np.abs(u),h/2-np.abs(v))*1000+(tn-.5)*4
        res=np.maximum(res,st(d,0,.6)*(.28*st(tn,.44,.58)+.75*np.exp(-np.clip(d,0,9)/1.1)*st(tn,.40,.6)))
    spots=st(fbm(H,W,.9,31,lo=60,hi=500),.90,1.0)*.7
    R=.10+dust*.55+scuff+f*.8+spots*.5+res*.55; edge=st(np.abs(X),.328,.343); R=R*(1-.0*edge)+edge*.30*st(lng,.3,.7)
    G=.5-cut*.45+res*.16+(mid-.5)*.12+f*.04; B=.55+.35*(mid-.5)+res*.35-scuff*.5-f*.25+(big-.5)*.5
    sv('belt_wear',np.stack([R,G,B],2),80)

    h=768; yy,xx=np.mgrid[0:h,0:W].astype(np.float32); n1=fbm(h,W,2,41); y=(yy/h-.5)*.257; xm=xx/pm
    z=y+(n1-.5)*.012; flat=st(.083-np.abs(z),0,.004)*(.82+.3*(n1-.5)); s=np.zeros((h,W),np.float32); p=[]; pit=.0145; k=0
    while k*pit/2<.70: p.append((k*pit/2*pm,(.5+(1 if k%2 else -1)*.036/.257)*h)); k+=1
    p=np.array(p)+np.random.default_rng(5).normal(0,1.1,(len(p),2)); line(s,p,1,3); s=s*(.45+.9*st(fbm(h,W,1.6,43,lo=6),.35,.65)); d=cv2.GaussianBlur(s,(0,0),4)*2.2*st(fbm(h,W,1.6,44,lo=5),.4,.7)
    pl=np.exp(-((np.abs(z)-.083)/.0011)**2)
    sv('belt_joint',np.stack([flat,np.clip(s*.8+pl*.5,0,1),np.clip(d+pl*.4*n1,0,1)],2),88)
def strips():

    w,H=768,3292; pm=w/.14; out=[]
    for q in range(4):
        r=np.random.default_rng(100+q); f=np.zeros((H,w),np.float32); g=np.zeros((H,w),np.float32); yv=np.linspace(0,1,H)[:,None]; low=st(yv,.45,1.)
        m=fbm(H,w,1.7,110+q,lo=2); fi=fbm(H,w,.6,120+q,lo=120); ru=fbm(H,w,1.4,130+q,ay=14,lo=2); big=fbm(H,w,2.4,140+q,hi=20)
        for k in range(520):
            y0=H*(1-abs(r.normal(0,.28))); x0=r.uniform(-20,w+20); a=r.normal(0,.16) if r.random()<.7 else r.normal(1.57,.35); L=r.gamma(1.5,.022)*pm; t=np.linspace(0,1,8); b=r.normal(0,.3)
            line(f,np.stack([x0+L*t*np.sin(a+b*t),y0-L*t*np.cos(a+b*t)],1)+r.normal(0,.5,(8,2)),r.uniform(.08,.6),1 if r.random()<.75 else 2)
        for k in range(26):
            x0,y0=r.uniform(0,w),H*(1-abs(r.normal(0,.3))); a=r.normal(0,.3); L=r.uniform(.02,.09)*pm
            for z in range(int(r.integers(6,30))): t=np.linspace(r.uniform(0,.3),r.uniform(.5,1),6); line(f,np.stack([x0+z*2+L*t*np.sin(a),y0-L*t*np.cos(a)],1),r.uniform(.03,.22),1)
        for k in range(5): x0,y0=r.uniform(0,w),H*r.uniform(.5,1); L=r.uniform(.01,.04)*pm; a=r.uniform(0,3.1); line(g,[(x0,y0),(x0+L*np.cos(a),y0+L*np.sin(a))],1,2)

        c=np.zeros((H,w),np.float32)
        for yc in r.uniform(.45,.85,3):
            xs=np.linspace(0,w,30); line(c,np.stack([xs,H*yc+np.cumsum(r.normal(0,3.5,30))],1),r.uniform(.3,.8),2)
        c=cv2.GaussianBlur(c,(0,0),1.6)*2*st(fbm(H,w,1.5,150+q,lo=4),.42,.62)
        x=np.abs(np.linspace(-1,1,w))[None]; ed=st(x,.955,1.)
        R=.10+.24*low*st(m,.45,.8)+.30*low**2*st(ru,.5,.8)+.10*(fi-.5)+f*(.25+.75*low)*.75+c*.40+ed*.30*st(m,.4,.6)+.35*st(yv,.985,1.)*st(ru,.4,.6)
        st_=st(big,.55,.72)*low; G=.5-g*.45-c*.22+(m-.5)*.10+f*.03; B=st_*.8+.2*st(m,.6,.8)
        out.append(np.stack([R,G,B],2))
    sv('strip_dirt',np.concatenate(out,1),80)
def masks():
    g=lambda a,k:np.asarray(Image.open(f'{SRC}/{a}/{a}_2K-JPG_{k}.jpg').convert('L'),np.float32)/255
    sv('mask_scratch',np.stack([g('Scratches004','Opacity'),g('Scratches005','Opacity'),g('Scratches002','Opacity')],2),76)
    sv('mask_dirt',np.stack([g('Fingerprints002','Opacity'),g('SurfaceImperfections003','Opacity'),g('SurfaceImperfections013','Opacity')],2),74)
    z=lambda a,s:cv2.resize(a,(s,s),interpolation=cv2.INTER_AREA)
    sv('vinyl_grain',z(g('Leather014','Displacement'),1024),88); sv('fabric_h',np.stack([g('Fabric061','Displacement'),g('Fabric061','AmbientOcclusion'),g('Fabric030','Displacement')],2)[:1536,:1536] if 0 else np.stack([g('Fabric061','Displacement'),g('Fabric061','AmbientOcclusion'),g('Fabric061','Color')],2),80)
def tape():

    W,H=3072,256; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); n=fbm(H,W,1.7,61,ax=1,lo=6); n2=fbm(H,W,1.2,62,lo=30)
    s=((xx+yy+(n2-.5)*2)%(256))/256; y=st(s,.0,.012)*(1-st(s,.5,.512))
    e=np.minimum(yy,H-yy)/H; g=st(n+e*.55-.0,.37,.385); g*=1-st(fbm(H,W,1.5,63,lo=14),.735,.745)
    r=np.random.default_rng(6); f=np.zeros((H,W),np.float32)
    for k in range(160): x0,y0=r.uniform(0,W),r.uniform(0,H); a=r.normal(0,.35); L=r.gamma(1.5,60); t=np.linspace(0,1,7); line(f,np.stack([x0+L*t*np.cos(a),y0+L*t*np.sin(a)],1)+r.normal(0,.7,(7,2)),r.uniform(.2,.9),1 if r.random()<.8 else 2)
    g=g*(1-st(f*n*2,.55,.8)); sv('tape',np.stack([y,g,np.clip(st(n2,.45,.8)*.5+f*.5+(1-g)*.3,0,1)],2),72)
def F(n,s): return ImageFont.truetype(FD+n,s)
def labels():
    A=Image.new('RGB',(2048,1024),(200,200,196)); d=ImageDraw.Draw(A); B='NotoSansSC-Bold.otf'; Rg='NotoSansSC-Regular.otf'

    d.rectangle((0,0,1023,699),fill=(222,170,20)); d.rectangle((22,22,1001,677),outline=(18,17,16),width=10); d.rectangle((22,22,1001,190),fill=(18,17,16)); d.text((512,104),'CAUTION',font=F(B,132),fill=(222,170,20),anchor='mm')
    cx,cy=230,440
    for k in range(3): d.pieslice((cx-150,cy-150,cx+150,cy+150),k*120-30+0,k*120+30,fill=(18,17,16))
    d.ellipse((cx-46,cy-46,cx+46,cy+46),fill=(222,170,20)); d.ellipse((cx-30,cy-30,cx+30,cy+30),fill=(18,17,16))
    for i,(t,s) in enumerate((('X-RAYS PRODUCED',62),('WHEN ENERGIZED',62),('Do not insert any part of the',36),('body when system is on.',36))): d.text((425,(280,360,470,520)[i]),t,font=F(B if i<2 else Rg,s),fill=(18,17,16),anchor='lm')

    d.rectangle((1040,0,2039,329),fill=(205,204,198)); d.rectangle((1040,0,2039,96),fill=(150,24,18)); d.text((1540,48),'KEEP HANDS CLEAR',font=F(B,70),fill=(225,222,215),anchor='mm'); d.text((1540,170),'Wait for the belt to stop before',font=F(Rg,48),fill=(25,25,25),anchor='mm'); d.text((1540,240),'reaching for your belongings',font=F(Rg,48),fill=(25,25,25),anchor='mm')

    d.rectangle((1040,350,1839,799),fill=(150,151,150));
    for i,(a,b) in enumerate((('TYPE','BL-7055 D'),('UNIT NO.','0 4 1 7'),('SUPPLY','208 V  60 Hz  1 PH'),('MAX LOAD','165 kg'),('BELT','0.21 m/s'),('YEAR','2014'))): y=392+i*68; d.text((1066,y),a,font=F(Rg,30),fill=(28,28,30),anchor='lm'); d.text((1290,y),b,font=F(B,34),fill=(28,28,30),anchor='lm'); d.line((1058,y+34,1822,y+34),fill=(60,60,62),width=2)

    d.rectangle((0,720,459,959),fill=(214,212,204)); r=np.random.default_rng(9); x=30
    while x<425: w=int(r.choice([3,3,6,9])); d.rectangle((x,745,x+w,870),fill=(20,20,20)); x+=w+int(r.choice([3,6,9]))
    d.text((230,912),'LANE 07 - 0417',font=F(Rg,40),fill=(20,20,20),anchor='mm')

    d.rectangle((500,720,999,959),fill=(214,212,204)); d.polygon([(540,800),(800,800),(800,755),(960,840),(800,925),(800,880),(540,880)],fill=(25,60,120))
    a=np.asarray(A,np.float32)/255; n=fbm(1024,2048,1.5,71,lo=10)[...,None]; a=a*(.86+.22*n); r=np.random.default_rng(12); f=np.zeros((1024,2048),np.float32)
    for k in range(260): x0,y0=r.uniform(0,2048),r.uniform(0,1024); an=r.uniform(-.6,.6); L=r.gamma(1.5,40); t=np.linspace(0,1,6); line(f,np.stack([x0+L*t*np.cos(an),y0+L*t*np.sin(an)],1)+r.normal(0,.6,(6,2)),r.uniform(.1,.6),1)
    a=a*(1-.5*f[...,None])+.62*.5*f[...,None]; sv('labels',a,88)
def name():

    W,H=2400,1200; A=Image.new('L',(W,H),0); d=ImageDraw.Draw(A); d.text((W/2,520),'陈建平',font=F('NotoSerifSC-Bold.otf',520),fill=255,anchor='mm',features=None); d.text((W/2,985),'CHEN  JIANPING',font=F('NotoSerifSC-Regular.otf',118),fill=255,anchor='mm')
    t=np.asarray(A,np.float32)/255; t=np.roll(t,(0,0)); t=cv2.GaussianBlur(t,(0,0),1.5); t=st(t+(fbm(H,W,.7,81,lo=250)-.5)*.35,.38,.62); hole=st(fbm(H,W,.6,82,lo=200),.86,.93); t*=1-.75*hole; t*=.93+.10*(fbm(H,W,2,83,ax=30,ay=.4)-.5)*2
    sp=st(fbm(H,W,.3,84,lo=500),.965,1.)*.5; ink=np.clip(t+sp,0,1); M=cv2.getRotationMatrix2D((W/2,H/2),.7,1); ink=cv2.warpAffine(ink,M,(W,H)); sv('slip_ink',ink,90)
def crease():

    W,H=2048,1024; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r=np.random.default_rng(91); h=np.zeros((H,W),np.float32); rid=np.zeros((H,W),np.float32); wob=(fbm(H,W,2.2,92)-.5)*60
    for k in range(34):
        a=r.uniform(0,np.pi); c=r.uniform(-.1,1.1)*W*np.cos(a)+r.uniform(-.1,1.1)*H*np.sin(a); d=(xx*np.cos(a)+yy*np.sin(a)-c+wob); am=r.gamma(1.4,.35)*(1 if r.random()<.5 else -1); loc=st(fbm(H,W,2.6,200+k,hi=9),.40,.62)
        h+=am*np.abs(d)/W*loc; rid+=np.exp(-(d/2.2)**2)*loc*min(1,abs(am))
    c2=np.abs(xx-W*.5+wob*.12); h+=1.2*c2/W; rid+=np.exp(-(c2/2.)**2)*1.2
    h=h-cv2.GaussianBlur(h,(0,0),260); h=(h-h.min())/(h.max()-h.min()); sv('crease',np.stack([h,np.clip(rid,0,1),h*0],2),82)
def papers():

    for q in range(2):
        W,H=1275,1650; A=Image.new('L',(W,H),255); d=ImageDraw.Draw(A); r=np.random.default_rng(300+q)
        def words(x,y,x1,h,g=40):
            while x<x1-20:
                w=int(r.uniform(18,86)); w=min(w,x1-int(x)); n=int(max(2,w//9))
                for i in range(n): a=x+i*w/n; hh=h*(1 if r.random()<.3 else .68); d.rectangle((a,y+h-hh,a+w/n*.62,y+h),outline=g,width=2)
                x+=w+11
        if q==0:
            words(430,95,850,26,20); words(500,140,790,16)
            y=210
            for k in range(13):
                hh=int(r.choice([62,62,88])); d.rectangle((90,y,W-90,y+hh),outline=70,width=2); xs=[90]
                for c in range(int(r.integers(0,3))): x=int(r.uniform(.25,.8)*W); d.line((x,y,x,y+hh),fill=70,width=2); xs.append(x)
                for x in xs: words(x+10,y+8,min(x+r.uniform(120,220),W-110),9,90); (r.random()<.8) and words(x+26,y+32,min(x+r.uniform(150,300),W-110),17,25)
                y+=hh
            for k in range(6): words(92,y+34+k*26,W-(95 if k<5 else 600),12,60)
        else:
            y=150
            for k in range(34): words(110,y,W-(110 if r.random()<.8 else r.uniform(300,800)),13,45); y+=30 if r.random()<.82 else 62
        a=np.asarray(A,np.float32)/255; a=cv2.GaussianBlur(a,(0,0),.8);
        if q==0:
            s=Image.new('L',(W,H),0); e=ImageDraw.Draw(s); e.ellipse((820,1290,1090,1560),outline=255,width=9); e.ellipse((850,1320,1060,1530),outline=255,width=4);
            for k in range(14): t=k*2*np.pi/14; e.rectangle((955+118*np.cos(t)-6,1425+118*np.sin(t)-6,955+118*np.cos(t)+6,1425+118*np.sin(t)+6),fill=255)
            m=np.asarray(s,np.float32)/255*st(fbm(H,W,1.5,310,lo=10),.35,.6)*.8; a=np.stack([a*(1-m*.35),a*(1-m*.85),a*(1-m*.75)],2)
        else: a=np.stack([a]*3,2)
        sv(f'paper{q}',a*np.array([.93,.925,.90]),80)
def screen():

    W,H=1536,864; A=np.zeros((H,W),np.float32); im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); a=np.zeros((H,W),np.float32)
    def add(f,v,bl=2.):
        nonlocal a; im=Image.new('L',(W,H),0); f(ImageDraw.Draw(im)); a+=cv2.GaussianBlur(np.asarray(im,np.float32)/255,(0,0),bl)*v
    add(lambda d:d.polygon([(330,330),(1150,330),(1118,640),(362,640)],fill=255),.07); add(lambda d:d.line([(330,322),(330,335),(362,640),(1118,640),(1150,335),(1150,322)],fill=255,width=9,joint='curve'),.30);
    add(lambda d:d.rectangle((520,250,930,622),fill=255),.20); add(lambda d:d.rectangle((520,250,930,622),outline=255,width=17),.42,1.6); add(lambda d:d.rectangle((546,276,904,596),fill=255),.10,5); add(lambda d:d.ellipse((590,380,860,585),fill=255),.13,22)
    for x in (533,917):
        for y in (262,350,436,523,610): add(lambda d:d.ellipse((x-5,y-5,x+5,y+5),fill=255),.35,1.)
    a+=(fbm(H,W,.4,401,lo=60)-.5)*.05+.03*(np.sin(np.arange(W)*.9)[None]); a=np.clip(a,0,1)[...,None]; bg=np.array([.045,.085,.115]); hi=np.array([.55,.86,1.]); o=bg*(1-a)+hi*a
    o[780:]=np.array([.05,.06,.07]);
    for k in range(12): x=60+k*118; o[800:846,x:x+92]=np.array([.10,.13,.15])+.05*(k%5==2)
    o[806:840,66+118*7:66+118*7+80]=np.array([.10,.42,.22]); sv('screen',o,90)
for n,f in dict(screen=screen,weave=weave,belt=belt,strips=strips,masks=masks,tape=tape,labels=labels,name=name,crease=crease,papers=papers).items():
    if want(n): f()
