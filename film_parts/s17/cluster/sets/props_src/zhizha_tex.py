"""render script"""
import sys,os,math,numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter as GF, map_coordinates as MC
OUT=sys.argv[1]; FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../fonts/')
sv=lambda a,n,q=90: Image.fromarray((np.clip(a,0,1)*255+.5).astype('uint8')).save(f'{OUT}/{n}.jpg',quality=q,subsampling=0 if 'nor' in n or 'face' in n else 2)
def noise(w,h,sc,seed,oct=4,ax=1.,wrap=False):
    r=np.random.default_rng(seed); o=np.zeros((h,w)); a=1; t=0; Y,X=np.mgrid[0:h,0:w].astype('f')
    for k in range(oct):
        nx,ny=max(2,round(w/sc*2**k)),max(2,round(h/sc*2**k*ax))
        if nx>w: break
        g=r.random((ny,nx)).astype('f'); o+=a*MC(g,[Y*ny/h,X*nx/w],order=1 if nx>w/4 else 3,mode='grid-wrap'); t+=a; a*=.55
    return o/t
def tin(n,seed,S):
    r=np.random.default_rng(seed); p=r.random((n,2)); z=r.normal(0,1,n); P=np.concatenate([p+(i,j) for i in(-1,0,1) for j in(-1,0,1)]); Z=np.tile(z,9); k=((P>-.25)&(P<1.25)).all(1)
    g=(np.arange(S)+.5)/S; return LinearNDInterpolator(Delaunay(P[k]),Z[k])(*np.meshgrid(g,g)).astype('f')
def nor(h,mm):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*mm); gy=(np.roll(h,-1,0)-np.roll(h,1,0))/(2*mm); N=np.stack([-gx,gy,np.ones_like(h)],-1); return N/np.linalg.norm(N,axis=-1,keepdims=True)*.5+.5
F=lambda n,s: ImageFont.truetype(FD+n,s)
def crumple():
    S=2048; mm=350/S; sel=noise(S,S,700,5,3); sel=np.clip((sel-.3)*2.6,.25,1.2)
    h=1.5*tin(170,1,S)+(.62*tin(900,2,S)+.2*tin(5200,3,S))*sel+.05*noise(S,S,5,9,2); h=GF(h,1.0,mode='wrap'); sv(nor(h,mm),'crump_nor',88)
    c=np.abs(GF(h,1.2,mode='wrap')-GF(h,3.5,mode='wrap')); c=np.clip((c/np.percentile(c,97)-.45)*1.3,0,1)*np.clip((noise(S,S,60,8,4)-.36)*5,0,1); sv(np.asarray(Image.fromarray((c*255).astype('uint8')).resize((1024,1024),Image.LANCZOS))/255.,'crump_crk',80)
def pulp():
    S=1536; mm=220/S; r=np.random.default_rng(4); h=np.zeros((S,S))
    for i in range(230):
        L,W=r.uniform(40,95)/mm,r.uniform(14,26)/mm; a=r.uniform(0,3.14); n=70; x=np.concatenate([np.linspace(-L/2,L/2,n),np.linspace(L/2,-L/2,n)]); y=np.concatenate([-W/2+r.normal(0,1.6,n).cumsum()*.8,W/2+r.normal(0,1.6,n).cumsum()*.8]); px=x*math.cos(a)-y*math.sin(a)+r.uniform(0,S); py=x*math.sin(a)+y*math.cos(a)+r.uniform(0,S)
        im=Image.new('L',(S,S)); d=ImageDraw.Draw(im)
        for i_ in(-S,0,S):
            for j_ in(-S,0,S): d.polygon(list(zip(px+i_,py+j_)),fill=255)
        m=np.asarray(im)/255.; h=h*(1-m*.45)+m*r.uniform(.18,.42)
    h=GF(h,1.0,mode='wrap')+.10*noise(S,S,40,3,5)+.030*noise(S,S,14,6,4,.12)+.35*tin(420,7,S)*.35*np.clip((noise(S,S,400,8)-.45)*5,0,1); sv(nor(GF(h,.7,mode='wrap'),mm),'pulp_nor',86)
def pattern():
    S=2048; K=2
    def canv(): im=Image.new('L',(S,S)); return im,ImageDraw.Draw(im)
    def tiled(fn,pts):
        im,d=canv()
        for x,y,s,a in pts:
            for i in(-S,0,S):
                for j in(-S,0,S):
                    if -s*1.3<x+i<S+s*1.3 and -s*1.3<y+j<S+s*1.3: fn(d,x+i,y+j,s,a)
        return np.asarray(im)/255.
    def medal(d,x,y,s,a):
        d.ellipse([x-s,y-s,x+s,y+s],outline=255,width=int(s*.09)); d.ellipse([x-s*.84,y-s*.84,x+s*.84,y+s*.84],outline=170,width=int(s*.03)); f=F('NotoSerifSC-Bold.otf',int(s*1.15)); d.text((x,y),'寿',font=f,fill=255,anchor='mm')
        for q in range(16): t=q*math.pi/8; d.ellipse([x+s*1.12*math.cos(t)-s*.06,y+s*1.12*math.sin(t)-s*.06,x+s*1.12*math.cos(t)+s*.06,y+s*1.12*math.sin(t)+s*.06],fill=220)
    def flower(d,x,y,s,a):
        for q in range(3): t=a+q*2.1; X,Y=x+s*1.15*math.cos(t),y+s*1.15*math.sin(t); d.line([(x,y),(X,Y)],fill=120,width=int(s*.07)); d.polygon([(X+s*.42*math.cos(t+p)*(1 if k%2 else .5),Y+s*.42*math.sin(t+p)*(1 if k%2 else .5)) for k,p in enumerate(np.linspace(0,6.28,11)[:-1])],fill=130)
        for R,v,n in((.86,255,6),(.52,150,5)):
            for q in range(n): t=a+q*6.283/n+R; r_=s*R*.52; X,Y=x+s*R*.5*math.cos(t),y+s*R*.5*math.sin(t); d.ellipse([X-r_,Y-r_,X+r_,Y+r_],fill=v,outline=60,width=max(2,int(s*.03)))
        d.ellipse([x-s*.16,y-s*.16,x+s*.16,y+s*.16],fill=255)
    def cloud(d,x,y,s,a):
        w=int(s*.12)
        for dx,dy,R,a0,a1 in((-.5,0,.42,120,440),(.05,-.22,.55,150,400),(.62,.06,.36,190,480)):
            d.arc([x+s*(dx-R),y+s*(dy-R),x+s*(dx+R),y+s*(dy+R)],a0,a1,fill=255,width=w); d.arc([x+s*(dx-R*.5),y+s*(dy-R*.5),x+s*(dx+R*.5),y+s*(dy+R*.5)],a0+60,a1,fill=255,width=w)
        d.line([(x-s*.9,y+s*.42),(x+s*1.3,y+s*.42)],fill=255,width=w)
    u=S/6; A=tiled(medal,[(u*(i+.5*(j%2)+.5),u*(j+.5),u*.30,0) for i in range(6) for j in range(6)]); r=np.random.default_rng(3); v=S/5
    B=tiled(flower,[(v*(i+.5*(j%2))+r.uniform(-20,20),v*(j+.5)+r.uniform(-20,20),v*r.uniform(.24,.33),r.uniform(0,6)) for i in range(5) for j in range(5)][:20]+[(v*(i+.5*(4%2)),v*4.5,v*.28,i) for i in range(5)])
    C=tiled(cloud,[(u*1.5*(i+.5*(j%2)+.3),u*(j+.5),u*.30,0) for i in range(4) for j in range(6)])
    P=np.stack([A,B,C],-1); n=noise(S,S,7,1,3); L=noise(S,S,90,2,4); P=np.stack([GF(P[...,k],1.1) for k in range(3)],-1); P*=np.clip(.35+1.6*n[...,None],0,1)*np.clip((L[...,None]-.18)*5,0,1)
    sv(P,'pattern',82)
def news():
    W,H=1024,1024; r=np.random.default_rng(8); im=Image.new('L',(W,H),214); d=ImageDraw.Draw(im); ch='天地人日月山水风云大小上下左右东西南北中年时分前后来去早晚平安行市民工商农学生活新闻记者报道本市消息昨日今天明公司电话地址有限价格出售招聘经理主任会议举行海港轮船货物运输气温晴转多云到阴偏北风三四级'
    for c in range(8):
        x=14+c*127; y=16
        while y<H-30:
            if r.random()<.17: s=int(r.integers(24,40)); d.text((x,y),''.join(r.choice(list(ch),max(1,112//s))),font=F('NotoSansSC-Bold.otf',s),fill=40); y+=s+14
            elif r.random()<.06: k=int(r.integers(60,120)); d.rectangle([x,y,x+112,y+k],fill=int(r.integers(90,150))); y+=k+10
            else:
                f=F('NotoSerifSC-Regular.otf',11)
                for q in range(int(r.integers(4,12))): d.text((x,y),''.join(r.choice(list(ch),10)),font=f,fill=52); y+=14
                y+=8
        d.line([(x+119,10),(x+119,H-10)],fill=130,width=1)
    a=GF(np.asarray(im)/255.,.6)*(.86+.28*noise(W,H,300,2)); sv(a[...,None]*np.array([1,.92,.74]),'news',82)
class Face:
    W=H=2048; K=2048/264.
    def __init__(s,k): s.r=np.random.default_rng(700+k); s.k=k
    def px(s,p): p=np.asarray(p,float); return np.stack([s.W/2+p[...,0]*s.K,s.H/2-p[...,1]*s.K],-1)
    def curve(s,pts,n=160):
        P=np.array(pts,float); P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); m=len(P)-3; o=[]
        for t in np.linspace(0,m-1e-6,n): i=int(t); f=t-i; a,b,c,d=P[i:i+4]; o.append(.5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
        return np.array(o)
    def stroke(s,pts,ws,hairs=30,dry=.25,load=1.,wob=.12):
        """render script"""
        r=s.r; C=s.curve(pts); n=len(C); t=np.linspace(0,1,n); w=np.interp(t,np.linspace(0,1,len(ws)),ws); C=C+GF(r.normal(0,1,(n,2)),(14,0))*wob*4; T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; N=np.stack([-T[:,1],T[:,0]],1); im=Image.new('L',(s.W,s.H)); d=ImageDraw.Draw(im)
        for b in r.permutation(hairs):
            o=(b+.5)/hairs*2-1; i0=int(n*r.uniform(0,.05)*abs(o)); i1=int(n*(1-dry*r.random()**1.5*(.35+abs(o)))); q=s.px(C+N*(o*w/2+GF(r.normal(0,1,n),9)*w*.12)[:,None]); v=int(255*min(1,load*r.uniform(.72,1.05)))
            for i in range(i0,i1-2,2): d.line([tuple(q[i]),tuple(q[min(i+3,n-1)])],fill=v,width=max(2,round(w[i]*s.K/hairs*2.4)))
        return GF(np.asarray(im)/255.,.8)
    def blob(s,pts,bl=1.2): im=Image.new('L',(s.W,s.H)); ImageDraw.Draw(im).polygon([tuple(p) for p in s.px(pts)],fill=255); return GF(np.asarray(im)/255.,bl)
    def ell(s,x,y,a,b,irr=.04,rot=0): t=np.linspace(0,2*math.pi,60)[:-1]; f=1+irr*(np.sin(2*t+s.r.uniform(0,6))+.6*np.sin(3*t+s.r.uniform(0,6))); X,Y=a*f*np.cos(t),b*f*np.sin(t); return s.blob(np.stack([x+X*math.cos(rot)-Y*math.sin(rot),y+X*math.sin(rot)+Y*math.cos(rot)],1))
def face(k):
    girl=k%2==1; f=Face(k); r=f.r; W=H=f.W; Y,X=np.mgrid[0:H,0:W]; xm=(X-W/2)/f.K; ym=(H/2-Y)/f.K; lay=lambda i,m,c: i+(np.array(c)-i)*np.clip(m,0,1)[...,None]
    A=noise(W,H,520,k,3); B=noise(W,H,90,k+30,5); G=noise(W,H,7,k+60,3); S1=noise(W,H,46,k+90,4,.10); S2=noise(W,H,46,k+120,4,5.)
    old=(.35,.7,.5,.25,.9,.6)[k]
    img=np.ones((H,W,3))*np.array([.70,.63,.52])*(.88+.24*G)[...,None]
    sk=np.array([(.905,.765,.665),(.93,.82,.745),(.88,.735,.63),(.925,.80,.72),(.895,.785,.685),(.91,.77,.685)][k]); st=np.where(A>.5,S1,S2)
    sk_=sk*(1+.055*(st-.5)*2+.05*(A-.5)*2+.02*(G-.5))[...,None]; thin=np.clip((st-.24)*6,0,1)*.35+.65; img=img+(sk_-img)*np.clip(thin,0,1)[...,None]
    for q in range(16):
        x,y=r.uniform(-85,85),r.uniform(-85,25); a=r.uniform(-.5,.5)+(1.3 if r.random()<.4 else 0); L=r.uniform(12,34); img=lay(img,f.stroke([(x-L*math.cos(a),y-L*math.sin(a)),(x,y+r.uniform(-3,3)),(x+L*math.cos(a),y+L*math.sin(a))],(7,10,6),26,.5,.7)*.22,sk*r.uniform(.94,1.05))
    ex=30.5+r.uniform(-1.5,1.5); ey=-9+r.uniform(-1.5,1.5); red=np.array((.70,.13,.12)); pink=np.array([(.86,.30,.31),(.90,.36,.44),(.85,.33,.26),(.88,.28,.36),(.80,.40,.38),(.90,.33,.33)][k])

    for sd in(-1,1):
        x,y=sd*(43+r.uniform(-2.5,2.5)),ey-23+r.uniform(-2.5,2.5); R=r.uniform(17,21); d=np.hypot(xm-x,(ym-y)*1.05)/R+.30*(B-.5)+.10*(G-.5); m=np.clip(1.12-d,0,1); m=np.clip(m*1.5,0,1); m=m*m*(3-2*m); img=lay(img,m*(.62+.5*(st-.5))*(.86 if sd==(1 if k%3 else -1) else .62),pink)
        for q in range(5): img=lay(img,f.stroke([(x-R*.7+r.uniform(-2,2),y+r.uniform(-9,9)),(x+R*.7,y+r.uniform(-9,9))],(3,6,2),14,.6,.6)*.16,pink*.93)
    ink=np.array((.085,.07,.065)); sty=k%3
    for sd in(-1,1):
        x=sd*(ex+r.uniform(-1,1.5)); y=ey+(21,23,20)[sty]+r.uniform(-1.6,1.6); a=(5.5,7,3.5)[sty]+r.uniform(-1,1); wd=(1.0,.8,1.25)[sty]
        img=lay(img,f.stroke([(x-sd*12.5,y-2.5+r.uniform(-1,1)),(x-sd*3,y+a*.55),(x+sd*6,y+a*.5),(x+sd*14.5,y-3)],(1.3*wd,3.4*wd,2.9*wd,.6),26,.35,.95)*.93,ink)
    for sd in(-1,1):
        x=sd*ex+r.uniform(-1,1); y=ey+r.uniform(-1.1,1.1); w=r.uniform(14.2,15.8); h=(9.2,10.2,8.4)[sty]*r.uniform(.94,1.06); up=2.0
        white=f.blob(f.curve([(x-sd*w,y-1.5),(x-sd*w*.55,y+h*.62),(x,y+h*.92),(x+sd*w*.6,y+h*.70),(x+sd*w*1.02,y+up),(x+sd*w*.55,y-h*.55),(x,y-h*.80),(x-sd*w*.6,y-h*.62),(x-sd*w,y-1.5)]),1.6); img=lay(img,white*(.90+.2*(G-.5)),(.945,.925,.87))
        ix,iy=x-sd*.9+r.uniform(-.5,.5),y+.4+r.uniform(-.5,.5); R=h*.76; ir=f.ell(ix,iy,R*.97,R,.025)*np.clip(white*1.5+f.ell(ix,iy,R*.8,R*.8)*.3,0,1); img=lay(img,ir*.95,(.21,.115,.07)); img=lay(img,f.ell(ix,iy,R*.66,R*.68,.03)*.97,(.055,.045,.045)); img=lay(img,ir*np.clip((np.hypot(xm-ix,ym-iy)/R-.86)*8,0,1)*.8,ink)
        img=lay(img,f.ell(ix-1.7+r.uniform(-.3,.3),iy+2.0+r.uniform(-.3,.3),1.35,1.15,.1)*.96,(.97,.96,.92))
        img=lay(img,f.stroke([(x-sd*(w+1),y-2.2),(x-sd*w*.55,y+h*.70),(x,y+h*1.02),(x+sd*w*.62,y+h*.78),(x+sd*(w+3.4),y+up+1.4)],(.7,1.7,2.2,1.9,.5),20,.12)*.96,ink)
        img=lay(img,f.stroke([(x-sd*w*.6,y-h*.70),(x,y-h*.90),(x+sd*w*.95,y+.2)],(.3,.8,.5),8,.35,.85)*.75,(.30,.16,.13))
        img=lay(img,f.stroke([(x-sd*w*.8,y+h*1.05),(x,y+h*1.55),(x+sd*w*.95,y+h*1.0)],(.3,.8,.3),8,.45,.8)*.55,(.55,.25,.19))
        if girl:
            for q in range(3): a=.35+.33*q; img=lay(img,f.stroke([(x+sd*(w+.5-q*2.6),y+up+1.5+q*1.6),(x+sd*(w+4.2-q*2.4),y+up+5+q*1.7)],(.9,.25),5,.2)*.9,ink)
    ny=ey-20
    for sd in(-1,1): img=lay(img,f.stroke([(sd*2.6,ny-1.6),(sd*4.4,ny-1.9),(sd*5.4,ny+.4)],(.9,1.0,.3),8,.3,.85)*.78,(.62,.27,.21))
    img=lay(img,f.stroke([(-1.2+r.uniform(-.5,.5),ny+13),(-1.6,ny+6),(-.6,ny+1)],(1.6,2.6,1.6),14,.4,.6)*.35,(.985,.92,.85))

    my=ey-37+r.uniform(-1,1); mw=(8.6,7.2,9.6)[sty]; mx=r.uniform(-1.2,1.2); tl=r.uniform(-.9,.9); up=(3.0,2.6,3.6)[sty]
    lip=f.blob(f.curve([(mx-mw,my+up-tl),(mx-mw*.45,my+3.2),(mx-1.6,my+3.6),(mx,my+2.4),(mx+1.8,my+3.7),(mx+mw*.45,my+3.1),(mx+mw,my+up+tl),(mx+mw*.5,my-3.4),(mx,my-5.2),(mx-mw*.5,my-3.3),(mx-mw,my+up-tl)]),1.5); img=lay(img,lip*(.90+.5*(st-.5)),red*(1 if k!=4 else 1.12))
    img=lay(img,f.stroke([(mx-mw-3.4,my+up+1.9-tl),(mx-mw*.5,my-.2),(mx,my-.9),(mx+mw*.5,my-.1),(mx+mw+3.4,my+up+2.1+tl)],(.5,1.1,1.2,1.1,.4),12,.2)*.88,(.27,.045,.05)); img=lay(img,f.stroke([(mx-4,my-2.8),(mx+3,my-3)],(1.,1.3,.5),9,.5,.7)*.45,(.93,.55,.50)); img=lay(img,f.stroke([(mx-5,my-8.6),(mx+5,my-8.8)],(.5,1.4,.4),9,.5,.6)*.30,(.70,.36,.29))
    if girl or k==4: img=lay(img,f.ell(r.uniform(-.8,.8),ey+22,2.6,3.1,.06)*.93,red)

    hl=(43,47,36,49,41,45)[k]; col=np.array((.075,.07,.075)); x_=np.arange(W); xmm=(x_-W/2)/f.K; base=hl-(np.abs(xmm)/78)**3.2*(46 if girl else 58)+2.0*(noise(W,4,60,k+200,3)[0]-.5)*2+1.0*(noise(W,4,10,k+201,2)[0]-.5)*2; m=np.clip((ym-base[None])*f.K/5+.5,0,1); cov=np.clip(.90+(S2-.36)*.9,0,1); cov2=noise(W,H,30,k+140,4,.05); cov=np.clip(.80+(cov2-.30)*1.4,0,1); hair=m*cov
    for q in range(130):
        x=r.uniform(-104,104); y=np.interp(x,xmm,base); hair=np.maximum(hair,0) if q else hair
        L=r.uniform(3,9); im=Image.new('L',(W,H)) if q==0 else im; d=ImageDraw.Draw(im); p=f.px([(x,y+6),(x+r.uniform(-1,1)-np.sign(x)*.4,y-L*.4),(x+r.uniform(-1.5,1.5),y-L)]); d.line([tuple(p[0]),tuple(p[1])],fill=235,width=int(r.integers(5,13))); d.line([tuple(p[1]),tuple(p[2])],fill=190,width=int(r.integers(2,6)))
    hair=np.maximum(hair,GF(np.asarray(im)/255.,1.2)*.93); img=lay(img,hair*.97,col); img=img+(np.array((.20,.185,.18))-img)*(np.clip((cov2-.56)*5,0,1)*m*.45)[...,None]

    img*=(1-old*.10*np.clip((A-.35)*3,0,1))[...,None]*np.array([1,1-.05*old,1-.13*old]); wt=noise(W,H,700,k+33,5); lv=.5+.05*r.normal(); ring=np.exp(-((wt-lv)/.007)**2)*.30+np.clip((lv-wt)*3,0,1)*.16; img=lay(img,ring*old*.8,(.56,.43,.29))
    pts=r.random((1500,2))*W; from scipy.spatial import cKDTree; q=np.stack([X+22*(noise(W,H,60,k+44)-.5)*2,Y+22*(noise(W,H,60,k+45)-.5)*2],-1).reshape(-1,2); dd,_=cKDTree(pts).query(q,k=2); cr=np.clip(1.25-np.abs(dd[:,1]-dd[:,0]).reshape(H,W)/1.6,0,1)*np.clip((noise(W,H,330,k+46,3)-.62+.05*old)*7,0,1); img=lay(img,cr*.62,(.40,.31,.23))
    ch=noise(W,H,120,k+47,6); chip=np.clip((ch-(.845-.05*old))*40,0,1); img=lay(img,chip,np.array((.74,.66,.55))*(.85+.3*G)[...,None]); img=lay(img,np.clip((ch-(.832-.05*old))*40,0,1)*(1-chip)*.35,(1,.93,.85))
    sp=np.clip((noise(W,H,15,k+39,1)-.985)*60,0,1)*np.clip((noise(W,H,400,k+38,2)-.5)*6,0,1); img=lay(img,sp*.5,(.33,.22,.13)); img=lay(img,np.clip((B-.60)*3,0,1)*old*.20,(.50,.45,.38))
    dx=(noise(W,H,170,k+41,3)-.5)*12; dy=(noise(W,H,170,k+43,3)-.5)*12; img=np.stack([MC(img[...,c],[Y+dy,X+dx],order=1,mode='nearest') for c in range(3)],-1); img=np.clip(img,0,1); lum=img.mean(2,keepdims=True); img=lum+(img-lum)*(1-.22*old)
    sv(img,f'face_{k}',84)
def plaque():
    for k,t in enumerate(('金童','玉女')):
        W,H=640,1120; r=np.random.default_rng(40+k); im=Image.new('L',(W,H));
        for i,c in enumerate(t):
            g=Image.new('L',(620,620)); ImageDraw.Draw(g).text((310,310),c,font=F('MaShanZheng-Regular.ttf',500),fill=255,anchor='mm'); g=g.rotate(r.uniform(-6,6),Image.BICUBIC).resize((int(620*r.uniform(.88,1.)),int(620*r.uniform(.84,.95)))); im.paste(g,(int(W/2-g.width/2+r.uniform(-14,14)),int(55+i*475)),g)
        Y,X=np.mgrid[0:H,0:W]; m=np.asarray(im)/255.; dx,dy=[(noise(W,H,120,60+k+j,3)-.5)*26 for j in(0,9)]; m=MC(m,[Y+dy,X+dx],order=1); m=GF(m,2.2); e=noise(W,H,9,70+k,3); m=np.clip((m-.42+.22*(e-.5))*5,0,1); a_=noise(H,W,70,73+k,4,.05); dr=noise(W,H,60,80+k,5,.10); m*=np.clip(.55+(dr-.33)*4,.25,1)
        A=noise(W,H,260,90+k,4); G=noise(W,H,5,95+k,2); base=np.array((.70,.085,.07))*(.82+.30*A+.06*G)[...,None]
        fr=((np.minimum(np.minimum(X,W-X),np.minimum(Y,H-Y))-30-6*(noise(W,H,100,99+k)-.5))); fm=np.clip(6-np.abs(fr),0,1)*np.clip((noise(W,H,40,97+k)-.33)*6,0,1); gold=np.array((.84,.63,.23) if k==0 else (.80,.62,.27))
        img=base+(gold*(.86+.3*G)[...,None]-base)*np.maximum(m*.97,fm*.8)[...,None]; ink=np.array((.09,.06,.05));
        if k==0: pass
        sv(img,f'plaque_{k}',88)
def sticker():
    W,H=512,320; r=np.random.default_rng(2); im=Image.new('RGB',(W,H),(236,120,44)); d=ImageDraw.Draw(im); d.rectangle([20,60,W-20,H-20],fill=(240,232,206)); d.text((W/2,31),'長樂壽品',font=F('NotoSansSC-Bold.otf',36),fill=(250,240,215),anchor='mm')
    t=Image.new('L',(W,H)); ImageDraw.Draw(t).text((W/2,H/2+22),'$ 38',font=F('LiuJianMaoCao-Regular.ttf',190),fill=235,anchor='mm'); im.paste((32,40,110),(0,0),t.rotate(3)); a=np.asarray(im)/255.*(.84+.25*noise(W,H,120,3))[...,None]; sv(a,'sticker',85)
if 'face' in sys.argv[2:]: [face(k) for k in range(6)]; plaque()
else: crumple(); pulp(); pattern(); news(); plaque(); sticker(); [face(k) for k in range(6)]
t=tin(230,11,1024); t=GF(t,1.6,mode='wrap'); np.save(f'{OUT}/tin.npy',(t/t.std()*.8).astype('f'))
