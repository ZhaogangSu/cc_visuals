"""render script"""
import sys,os,math,random,types,numpy as np,cv2
from scipy.ndimage import gaussian_filter as GF, map_coordinates
import mathutils
HERE=os.path.dirname(os.path.abspath(__file__));SC='/tmp/claude-0/s/901010009134/scratchpad/n22/ph/';OUT=SC+'map_letters/'
_g=np.random.default_rng(7);_p=np.tile(_g.permutation(256),3).tolist();_gr=_g.normal(size=(256,3));_gr=(_gr/np.linalg.norm(_gr,axis=1)[:,None]*1.6).tolist()
def _noise(v):
    x,y,z=v;i,j,k=math.floor(x),math.floor(y),math.floor(z);x-=i;y-=j;z-=k;i&=255;j&=255;k&=255;f=[t*t*t*(t*(t*6-15)+10) for t in(x,y,z)];s=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1): g=_gr[_p[_p[_p[i+a]+j+b]+k+c]];s+=(f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])*(g[0]*(x-a)+g[1]*(y-b)+g[2]*(z-c))
    return s
mathutils.noise=types.SimpleNamespace(noise=_noise)
sys.path.insert(0,os.path.join(HERE,'../../takes/22-02'))
from layout22 import *
import layout22 as Y
sys.path.insert(0,HERE);import map_letters_sheets
from HersheyFonts import HersheyFonts
rg=np.random.default_rng(2202)
def fnoise(h,w,s,seed):
    a=np.random.default_rng(seed).normal(size=(max(4,int(h/s)+3),max(4,int(w/s)+3))).astype(np.float32);return np.clip(cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC)*.6,-1.5,1.5)
class Page:
    def __init__(s,w,h,seed): s.W,s.H=w,h;s.px,s.py=.184/w,.267/h;s.g=np.zeros((h,w),np.float32);s.d=np.zeros((h,w),np.float32);s.b=np.full((h,w),.5,np.float32);s.seed=seed
    def line(s,P,w,dark,press,soft=1.0):
        """render script"""
        n=len(P);w=np.broadcast_to(w,n);dark=np.broadcast_to(dark,n);press=np.broadcast_to(press,n);m=float(w.max())*2.2
        x0=max(0,int((P[:,0].min()-m)/s.px));x1=min(s.W,int((P[:,0].max()+m)/s.px)+2);y0=max(0,int((P[:,1].min()-m)/s.py));y1=min(s.H,int((P[:,1].max()+m)/s.py)+2)
        if x1<=x0 or y1<=y0 or n<2: return
        A=np.zeros((y1-y0,x1-x0),np.float32);B=np.zeros_like(A)
        for i in range(n-1):
            a,b=P[i],P[i+1];ww=(w[i]+w[i+1])/2;m=ww*2.2
            u0=max(x0,int((min(a[0],b[0])-m)/s.px));u1=min(x1,int((max(a[0],b[0])+m)/s.px)+2);v0=max(y0,int((min(a[1],b[1])-m)/s.py));v1=min(y1,int((max(a[1],b[1])+m)/s.py)+2)
            if u1<=u0 or v1<=v0: continue
            X=(np.arange(u0,u1,dtype=np.float32)+.5)*s.px-a[0];Z=((np.arange(v0,v1,dtype=np.float32)+.5)*s.py-a[1])[:,None];d=b-a;l=float(d@d)+1e-14;t=np.clip((X*d[0]+Z*d[1])/l,0,1);r2=((X-t*d[0])**2+(Z-t*d[1])**2)/(ww*ww)
            e=np.exp(-.8*r2*r2);q=(slice(v0-y0,v1-y0),slice(u0-x0,u1-x0));np.maximum(A[q],e*dark[i],out=A[q]);np.maximum(B[q],np.exp(-.9*r2)*press[i],out=B[q])
        q=(slice(y0,y1),slice(x0,x1));s.g[q]=1-(1-s.g[q])*(1-np.clip(A,0,.97));s.d[q]+=B

CW,CH=1365,2048;NS=len(SH)-1;PG=[Page(CW,CH,i) for i in range(NS)]
SHIFT={2:(.0021,-.0012,.010),5:(-.0016,.0014,-.009),9:(.0018,.0012,.008),12:(-.0014,-.0016,.010)}
def tops(P):
    k=np.full(len(P),-1);
    for h in SH:
        d=P-np.array(h['c']);x=d[:,0]*h['ca']+d[:,1]*h['sa'];y=-d[:,0]*h['sa']+d[:,1]*h['ca'];k[(abs(x)<=HW)&(abs(y)<=HL)]=h['k']
    return k
def local(k,P,true):
    h=SH[k];d=P-np.array(h['c']);q=np.stack([d[:,0]*h['ca']+d[:,1]*h['sa'],-d[:,0]*h['sa']+d[:,1]*h['ca']],1)
    if k in SHIFT and not true: a=SHIFT[k];c,s_=math.cos(a[2]),math.sin(a[2]);q=q@np.array([[c,s_],[-s_,c]])+np.array(a[:2])
    return q+np.array((HW,HL))
NST=0;TRUE=False;SOFT=1.0
def resample(pts,step):
    P=np.array([(float(p[0]),float(p[1])) for p in pts]);l=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    if l[-1]<1e-7: return P[:1],np.zeros(1),0
    n=max(2,int(l[-1]/step)+1);t=np.linspace(0,l[-1],n);return np.stack([np.interp(t,l,P[:,0]),np.interp(t,l,P[:,1])],1),t,l[-1]
def lay(P,w,dark,press,true=None):
    k=tops(P);i=0;true=TRUE if true is None else true
    while i<len(P):
        j=i
        while j+1<len(P) and k[j+1]==k[i]: j+=1
        if 0<=k[i]<NS:
            a,b=max(0,i-1),min(len(P),j+2)
            PG[k[i]].line(local(k[i],P[a:b],true),w[a:b],dark[a:b],press[a:b])
            if i>0 and k[i-1]>=0 and j-i>4: PG[k[i]].line(local(k[i],P[i:i+2],true),w[i:i+2]*1.25,dark[i:i+2]*0+.55,press[i:i+2]*1.6)
        i=j+1
def stroke(pts,w,t0=0,t1=None,wob=.0009,seed=None,press=.35,gap=None,dark=None):
    global NST
    NST+=1;seed=R.random()*99 if seed is None else seed;P,t,tot=resample(pts,.0012)
    if tot==0: return
    P=P+np.array([(nz(p[0]*38,p[1]*38,seed),nz(p[0]*38,p[1]*38,seed+31)) for p in P])*wob*.9
    v=np.array([nz(s*30,seed,3)+.5*nz(s*140,seed,8) for s in t]);end=np.minimum(1,np.minimum(t,tot-t)/.003);dk=dark or (.58 if w<.0006 else .68 if w<.001 else .74)
    W=w*.40*(1+.45*v)*(.6+.4*end)+.00010;Dk=np.clip(dk*(1+.45*v)*(.62+.38*end),.1,.95);Dk[:3]=np.minimum(.95,Dk[:3]*1.25);Pr=(.35+w*420)*(1+.7*v)*(.5+.5*end)
    if gap:
        ok=np.array([not gap(V(p)) for p in P]);i=0
        while i<len(P):
            j=i
            while j+1<len(P) and ok[j+1]==ok[i]: j+=1
            if ok[i] and j-i>1: lay(P[i:j+1],W[i:j+1],Dk[i:j+1],Pr[i:j+1])
            i=j+1
    else: lay(P,W,Dk,Pr)
HF=HersheyFonts();HF.load_default_font('scripts')
def glyphs(txt,size):
    k=size/21;out=[]
    for s in HF.strokes_for_text(txt):
        P=np.array(s,float)
        if len(P)>2:
            q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
            for i in range(1,len(q)-2):
                for u in np.linspace(0,1,6,endpoint=False): a,b,c,d=q[i-1:i+3];o.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
            P=np.array(o+[q[-2]])
        out.append(np.stack([P[:,0]*k,-(P[:,1]-9)*k],1))
    x0=min(o[:,0].min() for o in out);x1=max(o[:,0].max() for o in out);return [o-np.array((x0,0)) for o in out],x1-x0
def letter(txt,p,r,size,al='LEFT',hw=None,passes=1,dark=.72,true=None):
    global NST
    G,wd=glyphs(txt,size);r=np.array(r)/np.hypot(*r);u=np.array((-r[1],r[0]));ox={'LEFT':0,'RIGHT':-wd,'CENTER':-wd/2}[al];hw=hw or size*.017+.00010;p=np.array(p,float)
    for q in range(passes):
        for g in G:
            NST+=1;P,t,tot=resample(g,min(.0006,size/40));
            if len(P)<2: continue
            sd=R.random()*50;dy=np.gradient(P[:,1])/np.hypot(np.gradient(P[:,0])+1e-12,np.gradient(P[:,1]));dn=np.clip(-dy,0,1);end=np.minimum(1,np.minimum(t,tot-t)/(size*.10)+.25)
            j=np.array([(nz(s*60,sd),nz(s*60,sd+9)) for s in t])*size*.028*(1+q);X=P+j+np.array((ox,0));W_=X[:,:1]*r+X[:,1:]*u+p
            v=np.array([nz(s*110,sd,4) for s in t]);lay(W_,hw*(.70+.75*dn)*(1+.25*v)*end,np.clip(dark*(.62+.45*dn)*(1+.35*v)*(.6+.4*end),0,.95),(.25+.55*dn)*end*(size/.02)**.5*1.3,true)
    return wd
def write(txt,s,o,size,al,t0=0,dur=0,tilt=0):
    t=TAN(s);size=min(size,(.0865-abs(o))/glyphs(txt,1)[1]/.92);letter(txt,at(s,o),(t.y,-t.x),size*.92,al,passes=2,dark=.62)
def tdraw(s): return 0
_ns={}
PC=list(zip(PTS[::4],CUM[::4]))
def near_s(p):
    k=(round(p.x*250),round(p.y*250))
    if k not in _ns: _ns[k]=min(((q.x-p.x)**2+(q.y-p.y)**2,c) for q,c in PC)[1]
    return _ns[k]
END=ys(-.9)
def road(o,w,a,b,step=.02,**k): n=max(2,int((b-a)/step));stroke([at(a+(b-a)*i/n,o) for i in range(n+1)],w,**k)
LABS=[(.50,.545),(1.0,1.045),(1.50,1.54),(2.02,2.065),(2.86,2.90)]
def inlab(s): return any(a-.012<s<b+.012 for a,b in LABS)
B0,B1=1.78,S_JCT-.16

stroke([at(2.93,.0),at(2.95,-.03),at(2.955,-.085)],.0022,dark=.8);stroke([at(2.93,.004),at(2.952,-.028),at(2.96,-.085)],.0016,dark=.8);stroke([at(.40,.05),at(.47,.066),at(.56,.060)],.0014)
letter('Hunts Pt',at(2.17,-.024),(TAN(2.17).y,-TAN(2.17).x),.012,'LEFT',passes=2)
def erase(c,rx,ry,a):
    for k in range(NS):
        L=local(k,np.array([[c.x,c.y]]),True)[0];pg=PG[k];X=(np.arange(CW)+.5)*pg.px-L[0];Z=((np.arange(CH)+.5)*pg.py-L[1])[:,None];th=a-SH[k]['a'];u=X*math.cos(th)+Z*math.sin(th);v=-X*math.sin(th)+Z*math.cos(th);r=(u/rx)**2+(v/ry)**2
        if r.min()>1.4: continue
        m=np.clip((1.25-r)*3+.7*fnoise(CH,CW,60,k+3),0,1);sm=cv2.GaussianBlur(pg.g,(0,0),22,sigmaY=5)
        pg.g=(pg.g*(1-m)+m*(pg.g*.16+sm*.40+.035*(1+fnoise(CH,CW,14,k+9))*np.clip(sm*9,0,1))).clip(0,1).astype(np.float32);pg.b+=(m*.03).astype(np.float32)
ER=[(at(2.95,-.040),.062,.016,math.atan2(-TAN(2.95).x,TAN(2.95).y)),(at(.48,.060),.055,.011,math.pi),(at(2.176,-.062),.056,.013,math.atan2(-TAN(2.17).x,TAN(2.17).y))]
for e in ER: erase(*e)

for o in(.0135,-.0135): road(o,.0011,0,S_JCT-.30,seed=o*100);road(o,.0011,S_JCT+.02,END,seed=o*100+5)
road(.0135,.0011,S_JCT-.30,S_JCT-.02);road(-.0135,.0011,S_JCT-.30,S_JCT-.225)
stroke([(.20-.02,.1365),(.32,.1365),(.3365,.12),(.3365,0)],.0011);stroke([(.20,.1635),(.52,.166)],.0011);stroke([(.3635,-.0),(.3635,.12),(.38,.1365),(.52,.139)],.0011)
s=B0
while s<B1:
    if not inlab(s):
        for o in(.030,-.030):
            c=at(s,o);t=TAN(s);r=V((-t.y,t.x));q=.0042;box=[c+t*q+r*q,c+t*q-r*q,c-t*q-r*q,c-t*q+r*q,c+t*q+r*q];stroke(box,.0008,wob=.0004)
            for k in range(6): stroke([c+t*lerp(-q,q,(k+.1)/6)+r*q*.9,c+t*lerp(-q,q,(k+.9)/6)-r*q*.9],.0009,wob=.0003)
        stroke([at(s+.001,.026),at(s-.001,.0145)],.0006);stroke([at(s,-.0145),at(s,-.026)],.0006)
    s+=.046
for o in(.037,-.037): road(o,.0007,B0-.03,B1+.01,gap=lambda p:inlab(near_s(p)))
for ds in(.14,.36):
    for sg in(1,-1): stroke([at(ds+.012*nz(i*.6,ds*9),sg*lerp(.0135,.1,i/9)) for i in range(10)],.0016)
for i in range(26):
    ds,o=R.uniform(.165,.335),R.choice((-1,1))*R.uniform(.024,.08)
    if .20<ds<.26: continue
    l=R.uniform(.008,.016);stroke([at(ds+.0022*math.sin(j*1.5),o+l*(j/8-.5)) for j in range(9)],.0005,wob=.0002)
for i in range(12): ds=.15+i*.0185;stroke([at(ds,.0135),at(ds+.012,-.0135)],.0005)
RB=lambda s:B0-.05<s<S_JCT-.1
SMALL=[]

ST=[(.42,'Grand Concourse'),(.60,'Third Avenue'),(.78,'Alexander Avenue'),(.93,'Willis Avenue'),(1.13,'Brook Avenue'),(1.30,"St. Ann's Avenue"),(1.70,'East 141st Street'),(2.15,'East 149th Street'),(2.35,'Leggett Avenue'),(2.56,'Longwood Avenue'),(2.72,'Tiffany Street'),(2.99,'Barretto Street')]
s=.42;k=0;used=0
while s<S_JCT-.24:
    if not any(a-.016<s<b+.02 for a,b in LABS):
        name=None
        if used<len(ST) and s>=ST[used][0]-.001: name=ST[used][1];used+=1
        for sg in(1,-1):
            i0=.038 if RB(s) else .0135;kind=R.random();lab=name and sg==-1;e=.052 if kind<.12 and not lab else .090;sk=R.uniform(-.004,.004)
            stroke([at(s,sg*i0),at(s+sk*.5,sg*(i0+e)/2),at(s+sk,sg*e)],.0008)
            if lab:
                SMALL.append(s);a=at(s+.0032,sg*(i0+.004));b_=at(s+sk+.0032,sg*.088);d=b_-a;w1=glyphs(name,1)[1];letter(name,a,d,min(.0088,d.length*.97/w1),dark=.8);continue
            if kind<.12: stroke([at(s+sk-.006,sg*e),at(s+sk+.006,sg*e)],.0012)
            elif kind<.45:
                a=at(s-.010,sg*.050);b_=at(s-.010,sg*.078);d=(b_-a).normalized();n_=V((-d.y,d.x));stroke([a,b_],.0005);stroke([b_-d*.004+n_*.0028,b_,b_-d*.004-n_*.0028],.0005,wob=.0001)
            if kind>.4:
                for q in range(R.randint(1,3)):
                    a0=s+.010+q*.013;o0=sg*R.choice((.066,.040 if RB(s) else .018));o1=o0+sg*R.uniform(.010,.018);w_=R.uniform(.007,.010)
                    if a0+w_>s+.055 or inlab(a0) or inlab(a0+w_): break
                    stroke([at(a0,o0),at(a0+w_,o0),at(a0+w_,o1),at(a0,o1),at(a0,o0)],.0005,wob=.0003)
                    if R.random()<.55:
                        for z in range(6): stroke([at(a0+w_*z/6,lerp(o0,o1,.05)),at(a0+w_*(z+1)/6,lerp(o0,o1,.95))],.0004,wob=.0002)
    s+=R.uniform(.052,.066);k+=1
for sg in(1,-1): road(sg*.062,.0007,.40,S_JCT-.28,gap=lambda p:inlab(near_s(p)) or (sg==-1 and any(q+.001<near_s(p)<q+.0125 for q in SMALL)))
HP={-.045:'Garrison Avenue',-.33:'Seneca Avenue',-.43:'Lafayette Avenue',-.56:'Spofford Avenue',-.64:'Randall Avenue'}
for y in(-.045,-.235,-.33,-.43,-.56,-.64,-.77):
    for sg in(1,-1):
        a=V((.35+sg*.0135,y));b_=V((.35+sg*.088,y+R.uniform(-.006,.006)));stroke([a,a.lerp(b_,.5)+V((0,R.uniform(-.002,.002))),b_],.0009)
        if sg==-1 and y in HP: a=a+V((-.003,-.0032));b_=b_+V((0,-.0032));letter(HP[y],a,b_-a,min(.0095,(b_-a).length*.96/glyphs(HP[y],1)[1]),dark=.8)
HG=lambda p:p.x<.35 and any(y-.0135<p.y<y-.001 for y in HP) or -.232<p.y<-.198 or -.733<p.y<-.690
for x in(.287,.414): stroke([(x+R.uniform(-.004,.004),-.045),(x,-.24)],.0006,gap=HG);stroke([(x,-.24),(x+R.uniform(-.01,.01),-.74)],.0006,gap=HG)
def pair(a,b_,s,size,gap): write(a,s,gap,size,'RIGHT');write(b_,s,-gap,size,'LEFT')
for a_,b_,s_,z_,g_ in LABELS: pair(a_,b_,s_,z_,g_)

write('Fulton',ys(-.700),.018,.024,'RIGHT');write('Fish Market',ys(-.700),-.018,.019,'LEFT')

TRUE=True;kk=tops(np.array([tuple(at(i*.002,0)) for i in range(int(END/.002))]));SEAM=[i*.002 for i in range(1,len(kk)) if kk[i]!=kk[i-1] and min(kk[i],kk[i-1])>=0]
for s in SEAM:
    if any(int(q) in SHIFT for q in(kk[int(s/.002)-1],kk[int(s/.002)])):
        for o in(.0135,-.0135): road(o,.0012,s-.010,s+.016,step=.004,dark=.85)
for k in range(4):
    n=int(END/.02);road_=[at(END*i/n,.0016*nz(i*.23,k*7.7)+(k-1.5)*.0008) for i in range(n+1)];stroke(road_,.0015,seed=k*9+2,dark=.60)
stroke([(.235,.095),(.285,.092),(.307,.075),(.312,.03)],.0022,dark=.85);stroke([(.300,.043),(.312,.027),(.323,.045)],.0022,dark=.85)
print('笔画',NST,'接缝',len(SEAM),flush=True)

RING=[(at(.80,-.052),.0365,1.0,3),(at(1.93,.055),.0345,.8,11),(V((.415,-.52)),.036,.7,23)];FOLD=(1,6,11);SWEAT=(2,7,10,14)
for k,pg in enumerate(PG):
    g=pg.g;sm=cv2.GaussianBlur(g,(0,0),40,sigmaY=9);wide=cv2.GaussianBlur(g,(0,0),70);f=np.clip(.5+fnoise(CH,CW,170,k+40),0,1);pg.g=np.maximum(g,np.clip(sm*.30*f+wide*.10,0,.16))
    X=(np.arange(CW)+.5)*pg.px;Z=((np.arange(CH)+.5)*pg.py)[:,None];wm=np.zeros((CH,CW),np.float32)
    if k%2==0:
        r=np.hypot((X-.092)/.021,(Z-.1335)/.028);wm+=np.exp(-((r-1)/.03)**2)+np.exp(-((r-.86)/.018)**2);th=np.arctan2(Z-.1335,X-.092);q=np.hypot(X-.092,Z-.1335);wm+=np.exp(-((q-.011*(.45+.55*np.abs(np.cos(2*th))))/.0009)**2)
    pg.b+=(.045*np.clip(wm,0,1)+.010*np.sin(X*2*np.pi/.0011)*.4).astype(np.float32)
    for c,rr,am,sd in RING:
        L=local(k,np.array([[c.x,c.y]]),True)[0];d=np.hypot(X-L[0],Z-L[1])
        if d.min()>rr*1.3: continue
        th=np.arctan2(Z-L[1],X-L[0])+SH[k]['a'];brk=np.clip(.55+.5*np.sin(th*1+sd)+.35*np.sin(th*3+sd*2)+.2*np.sin(th*11+sd),0,1);d=d+.0005*np.sin(th*5+sd)+.0003*np.sin(th*13);e=d-rr
        ed=np.exp(-(e/.00045)**2)+.45*np.exp(-((e+.0021)/.0007)**2)+.22*((e<0)&(e>-.0021))+.035*(e<0);pg.b-=(am*.30*brk*ed).astype(np.float32)
    if k in SWEAT:
        d=np.hypot((X-.13)/.05,(Z-.07)/.07)+.22*fnoise(CH,CW,260,k+70);pg.b-=(.030*np.clip((1-d)*4,0,1)+.030*np.exp(-((d-1)/.03)**2)).astype(np.float32)
    H=-pg.d*.5
    if k in FOLD: e=(Z-.1335)+.0002*fnoise(CH,CW,90,k);cr=np.exp(-(e/.00035)**2);H=H-1.1*cr;pg.g=np.maximum(pg.g,.10*cr*np.clip(.5+fnoise(CH,CW,30,k),0,1));pg.b+=(.02*cr).astype(np.float32)
    pg.h=np.clip(.75+H*.25+(rg.random((CH,CW))-.5)*.004,0,1)
os.makedirs(OUT,exist_ok=True)
def save(n,r,g,b): cv2.imwrite(OUT+n,(np.dstack([b,g,r])[::-1]*255+.5).clip(0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
for a in range(3):
    T=np.zeros((4096,4096,3),np.float32);T[...,1]=.75;T[...,2]=.5
    for q in range(6):
        k=a*6+q
        if k<NS: x,y=(q%3)*CW,(q//3)*CH;T[y:y+CH,x:x+CW]=np.dstack([PG[k].g,PG[k].h,PG[k].b])
    save(f'atlas{a}.jpg',T[...,0],T[...,1],T[...,2])
print('十六张好了',flush=True)

MK=[(.045,.036,.150,.0032,.50),(.092,.030,.178,.0040,.90),(.141,.036,.170,.0044,1.55)]
RP=[(2,.52,.90,.0021,.10),(2,.22,.33,.0006,-.2),(1,.69,.82,.0007,.25)]
HP_=Page(4096,4096,99);r=random.Random(5);FZ=[]
for i,(mx,my,ml,mw,F) in enumerate(MK):
    y0=my+.024;ln=r.uniform(-.003,.003)

    for run in range((3,5,7)[i]):
        pts=[];pr=[];sd=run*3.1+i*50;up_=r.random()<.5;a=r.uniform(-.8,.8)
        for q in range(r.choice((7,8,9))):
            a2=max(-1,min(1,a+r.gauss(0,.55)));a2=a2*.9;lo_=r.gauss(.03,.035);hi=r.gauss(.955,.040)
            if r.random()<.18: lo_=r.uniform(.15,.55)
            t=(lo_+hi)/2-(hi-lo_)/2*np.cos(np.linspace(0,np.pi,64))**1*1.0;t=t if up_ else t[::-1];m=np.linspace(0,1,64);aa=a+(a2-a)*(3*m*m-2*m**3);w=mw*(.34+.66*np.clip(t,0,1.1)**.8);bow=np.sin(np.pi*np.clip(t,0,1))*((.0021 if up_ else .0012)+r.gauss(0,.0008))+.0009*np.sin(2*np.pi*m+sd)*r.uniform(-1,1)
            X=mx+ln*t+aa*w+bow+np.array([.0005*nz(x*4,sd,q)+.00014*nz(x*45,sd,q+2) for x in t]);pts+=list(zip(X,y0+ml*t));pr+=list((.72 if up_ else 1.05)*np.array([1+.7*nz(x*7,sd,q) for x in t]));up_=not up_;a=a2
        P=np.array(pts);P=np.stack([np.convolve(np.pad(P[:,c],3,'edge'),np.ones(7)/7,'valid') for c in(0,1)],1);e=np.array(pr).clip(.4,1.5)
        for q in range(0,len(P)-1,64): HP_.line(P[q:q+64],(.00021+.00005*i+.00004*run/7)*(.6+.4*e[q:q+64]),(.34*e[q:q+64]).clip(.08,.7),1.0*F*e[q:q+64])
        FZ+=[(p[0],p[1],i) for p in P[::5]]
    for q in range((2,3,4)[i]):
        g=np.linspace(0,1,420);sd=q*5+i*20;fi=.9+q*1.1+r.uniform(-.3,.3);b_=(-.96+1.92*g)+.10*np.array([nz(x*22,sd) for x in g]);a_=np.sin(2*np.pi*g*r.uniform(8,10)+sd)*np.sqrt(np.clip(1-b_*b_,.03,1))*(1+.22*np.array([nz(x*31,sd,8) for x in g]));P=np.stack([mx+.0038*(a_*math.cos(fi)-b_*math.sin(fi)),my+.0038*(a_*math.sin(fi)+b_*math.cos(fi))],1)
        for c in range(0,419,42): HP_.line(P[c:c+43],r.uniform(.00024,.00032),r.uniform(.45,.65),r.uniform(.8,1.2)*F)
        FZ+=[(p[0],p[1],i) for p in P[::9]]
px,py=HP_.px,HP_.py;gx=lambda a,s:GF(a,(s/py,s/px)) if s<.001 else cv2.GaussianBlur(cv2.resize(cv2.GaussianBlur(cv2.resize(a.astype(np.float32),(1024,1024),interpolation=cv2.INTER_AREA),(0,0),s/(.184/1024),sigmaY=s/(.267/1024)),(4096,4096),interpolation=cv2.INTER_LINEAR),(0,0),4)
DP=HP_.d;band=np.clip(DP/3,0,1);nb=gx(band,.0035);wide=gx(band,.010);Hh=-.00022*DP/(DP+7)+.00045*np.clip(nb*1.7,0,1)*(1-band)*(.75+.35*fnoise(4096,4096,90,5))+.0010*wide
XX=(np.arange(4096)+.5)*px;YY=((np.arange(4096)+.5)*py)[:,None]
for i,am in((1,.00022),(2,.00070)):
    mx,my,ml,mw,F=MK[i];d=XX-mx;f_=(YY-(my+.024))/ml;sg=np.sign(d);ph=(YY+sg*(.35+.5*(f_-.5))*np.abs(d))/.0125+.9*fnoise(4096,4096,420,60+i)+2.1*(d>0)
    w_=(1-np.abs(np.sin(np.pi*ph)))**2.2;env=np.exp(-((np.abs(d)-.0085)/.0095)**2)*np.clip(np.abs(d)/.0045-.6,0,1)*np.clip((f_+.10)*5,0,1)*np.clip((1.10-f_)*5,0,1);Hh+=(am*w_*env*(.55+.5*fnoise(4096,4096,520,70+i)).clip(0,1.3)).astype(np.float32)
Hh-=.000011*np.clip(DP-gx(DP,.0006),-2,2)

GR=HP_.g;gn=np.clip(.5+.42*fnoise(4096,4096,2.6,201)+.30*fnoise(4096,4096,6,202)+.22*fnoise(4096,4096,1.3,203),0,1);GR=GR*(.10+.90*np.clip((GR*1.75-gn*1.02)/.30,0,1));del gn
f=np.clip(.5+fnoise(4096,4096,300,6),0,1);GR=np.maximum(GR,np.clip(gx(GR,.0016)*.20+cv2.GaussianBlur(cv2.resize(GR,(1024,1024),interpolation=cv2.INTER_AREA),(0,0),34,sigmaY=10).repeat(4,0).repeat(4,1)*.22*f,0,.24))
AL=np.ones((4096,4096),np.float32);yy=(np.arange(4096)+.5)*py;xx=(np.arange(4096)+.5)*px;EDGE=[];RAW=np.zeros_like(AL)
for n_,(i,ta,tb,hw,of) in enumerate(RP):
    mx,my,ml,mw,F=MK[i];y0=my+.024;t=np.clip((yy-(y0+ml*ta))/(ml*(tb-ta)),0,1);J=lambda f1,f2,a,b,c:np.array([a*nz(v*f1,c,i)+b*nz(v*f2,c+3,i) for v in yy])
    cx=mx+of*mw+J(70,320,.0018,.0009,n_*9);jl=.8+J(150,520,1.0,.40,n_*9+1)+J(1500,3100,.10,.06,n_*9+4);jr=.8+J(150,520,1.0,.40,n_*9+2)+J(1500,3100,.10,.06,n_*9+5);env=np.sin(np.pi*t)**.7*(t>0)*(t<1);env=np.nan_to_num(env)
    L=xx[None]-cx[:,None];wl=(hw*env*np.clip(jl,.15,2))[:,None];wr=(hw*env*np.clip(jr,.15,2))[:,None];dl=-L-wl;dr=L-wr;e=env[:,None];AL[(dl<0)&(dr<0)&(e>.02)]=0;dd=np.clip(np.where(L<0,dl,dr),0,1);sc=hw/.0021;g1=lambda q,n=26:GF(q.ravel(),n)[:,None];Ls=xx[None]-g1(cx);ds=np.clip(np.where(Ls<0,-Ls-g1(wl),Ls-g1(wr)),0,1)
    Hh+=(e*np.where(L<0,.0021,-.0002)*np.exp(-ds/.0030)*sc).astype(np.float32);rw=e*np.exp(-(dd/(.00055*max(.5,sc)*(1+.5*fnoise(4096,4096,16,n_+20))))**2);RAW=np.maximum(RAW,rw);GR=GR*(1-.86*rw)
    for k in range(0,4096,6):
        if env[k]>.06: EDGE+=[(cx[k]-wl[k,0],yy[k],-1,i,env[k]*sc),(cx[k]+wr[k,0],yy[k],1,i,env[k]*sc)]
Hh=Hh.astype(np.float32);Hs=gx(Hh,.00030);lo=(Hh-Hs)*np.clip(gx(np.maximum(band,RAW),.0007)*8,0,1)+RAW*.00003*fnoise(4096,4096,3,33)
save('hero.jpg',GR.clip(0,1),np.clip(lo/.0003+.5+(rg.random(lo.shape)-.5)*.004,0,1),GF(AL,(1.0,1.4)))
np.savez_compressed(OUT+'geo.npz',Hs=cv2.resize(Hs,(2048,2048),interpolation=cv2.INTER_AREA).astype(np.float32),AL=cv2.resize(AL,(2048,2048),interpolation=cv2.INTER_AREA).astype(np.float16),edge=np.array(EDGE,np.float32),fz=np.array(FZ,np.float32),mk=np.array(MK),rp=np.array(RP),er=np.array([(e[0].x,e[0].y,e[1],e[2],e[3]) for e in ER]))
a=cv2.imread(SC+'paper/Paper001_2K-JPG_Displacement.jpg',0);b=cv2.resize(cv2.imread(SC+'paper/Paper003_2K-JPG_Displacement.jpg',0),(2048,1201));c=cv2.imread(SC+'paper/Paper001_2K-JPG_Color.jpg',0)
eq=lambda q:np.clip((q.astype(np.float32)-q.mean())/q.std()*42+128,0,255).astype(np.uint8);cv2.imwrite(OUT+'paper.jpg',np.dstack([eq(c),eq(b),eq(a)]),[cv2.IMWRITE_JPEG_QUALITY,93])
P=np.zeros((1100,1800,3),np.uint8);h=np.dstack([1-GR,AL,.5+lo/.0003*.5])[::-1];P[:1100,:758]=cv2.resize((h[...,0:1].repeat(3,2)*h[...,1:2]*255).clip(0,255).astype(np.uint8),(758,1100),interpolation=cv2.INTER_AREA)
for j,k in enumerate((2,8,11)): P[:510,770+j*343:770+j*343+340]=cv2.resize(((1-PG[k].g)[::-1]*255).astype(np.uint8),(340,510),interpolation=cv2.INTER_AREA)[...,None]
for j,k in enumerate((12,13,15)): P[530:1040,770+j*343:770+j*343+340]=cv2.resize(((1-PG[k].g)[::-1]*(PG[k].b[::-1]+.5)*255).clip(0,255).astype(np.uint8),(340,510),interpolation=cv2.INTER_AREA)[...,None]
cv2.imwrite('/tmp/claude-0/s/901010009134/scratchpad/n22/v/ml_tex.jpg',P);print('好了')
