"""render script"""
import numpy as np,ctypes as C,subprocess,os,sys,cv2,math
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as gf,distance_transform_edt as edt,zoom,map_coordinates
D=sys.argv[1];FN='/home/user/vrcg/cluster/fonts/';HERE=os.path.dirname(os.path.abspath(__file__))
open(D+'/p.c','w').write(r'''
#include <math.h>
void stamp(float*cov,float*den,float*wet,int W,int H,int n,double*q){ /* x y r density wet */
 for(int s=0;s<n-1;s++){double*a=q+5*s,*b=a+5; double R=fmax(a[2],b[2])+1.5; int x0=fmin(a[0],b[0])-R,x1=fmax(a[0],b[0])+R+1,y0=fmin(a[1],b[1])-R,y1=fmax(a[1],b[1])+R+1; if(x0<0)x0=0;if(y0<0)y0=0;if(x1>=W)x1=W-1;if(y1>=H)y1=H-1;
  double dx=b[0]-a[0],dy=b[1]-a[1],L=dx*dx+dy*dy+1e-9; for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double t=((x-a[0])*dx+(y-a[1])*dy)/L; t=t<0?0:t>1?1:t; double ex=x-a[0]-t*dx,ey=y-a[1]-t*dy,r=a[2]+(b[2]-a[2])*t; double c=.5+r-sqrt(ex*ex+ey*ey); if(c<=0)continue; if(c>1)c=1; int i=y*W+x; float de=a[3]+(b[3]-a[3])*t,we=a[4]+(b[4]-a[4])*t; if(c>cov[i])cov[i]=c; if(c>.3){ if(de>den[i])den[i]=de; if(we>wet[i])wet[i]=we;}}}}
''');subprocess.check_call(['gcc','-O3','-ffast-math','-shared','-fPIC','-o',D+'/p.so',D+'/p.c','-lm']);L=C.CDLL(D+'/p.so')
def nz(h,w,cell,rg,oct=1,ay=1.):
    o=np.zeros((h,w),np.float32);a=1.
    for _ in range(oct):
        g=rg.normal(size=(max(3,int(h/cell/ay)+3),int(w/cell)+3)).astype(np.float32); o+=a*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC); cell/=2;a*=.5
    return o
def save(n,a,q=90):
    a=np.clip(a,0,1); a=(a*255+.5).astype(np.uint8); Image.fromarray(a).save(f'{D}/{n}.jpg',quality=q,subsampling=0)
class Page:
    def __init__(s,w,h,px,seed): s.w,s.h,s.px=w,h,px;s.W,s.H=int(w*px),int(h*px);s.c,s.d,s.t=[np.zeros((s.H,s.W),np.float32) for _ in range(3)];s.rg=np.random.default_rng(seed)
    def stroke(s,p,r,den,wet=0.):
        """render script"""
        n=len(p); q=np.c_[p*s.px,np.broadcast_to(r,n)*s.px,np.broadcast_to(den,n),np.broadcast_to(wet,n)].astype(float); f=lambda a:a.ctypes.data_as(C.POINTER(C.c_float)); L.stamp(f(s.c),f(s.d),f(s.t),s.W,s.H,n,q.ctypes.data_as(C.POINTER(C.c_double)))
def spline(p,step=.06):
    from scipy.interpolate import CubicSpline
    p=np.asarray(p,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)**.5+1e-3)]; c=CubicSpline(t,p); m=max(8,int(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()/step)); q=c(np.linspace(0,t[-1],m*3)); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; g=np.linspace(0,s[-1],m); return np.c_[np.interp(g,s,q[:,0]),np.interp(g,s,q[:,1])]
G=dict(
a=[(0,.05),(.35,.55),(.95,.93),(.6,1.0),(.25,.6),(.3,.1),(.65,.15),(.95,.9),(.92,.3),(1.08,.02),(1.35,.25)],
b=[(0,.05),(.4,.9),(.6,2.0),(.42,2.15),(.3,1.4),(.3,.2),(.6,.0),(.9,.4),(.75,.85),(.95,.75),(1.25,.75)],
c=[(0,.05),(.4,.7),(.8,.92),(.5,1.0),(.2,.5),(.4,.02),(.8,.1),(1.05,.3)],
d=[(0,.05),(.4,.65),(.9,.9),(.5,1.0),(.2,.5),(.4,.02),(.8,.4),(1.08,2.1),(.97,.5),(1.08,.02),(1.35,.25)],
e=[(0,.05),(.5,.4),(.75,.8),(.5,1.0),(.25,.6),(.35,.08),(.7,.03),(1.05,.3)],
f=[(0,.05),(.45,.9),(.7,2.0),(.5,2.15),(.38,1.2),(.25,-.9),(.45,-1.1),(.52,-.3),(.45,.1),(.9,.35)],
g=[(0,.05),(.35,.55),(.95,.93),(.6,1.0),(.25,.6),(.3,.1),(.65,.15),(.95,.9),(.85,-.6),(.5,-1.2),(.2,-.8),(.7,-.1),(1.3,.3)],
h=[(0,.05),(.4,1.0),(.6,2.0),(.42,2.15),(.3,1.2),(.25,.02),(.4,.6),(.75,1.0),(.9,.7),(.88,.1),(1.05,.0),(1.3,.25)],
i=[(0,.05),(.35,.6),(.5,.98),(.45,.3),(.6,.0),(.9,.25)],
j=[(0,.05),(.35,.6),(.5,.98),(.45,-.5),(.2,-1.1),(.05,-.7),(.8,.3)],
k=[(0,.05),(.4,1.0),(.6,2.0),(.42,2.15),(.3,1.2),(.25,.02),(.4,.6),(.8,.95),(.45,.5),(.8,.05),(1.15,.25)],
l=[(0,.05),(.4,1.0),(.6,2.0),(.42,2.15),(.3,1.2),(.32,.15),(.5,.0),(.8,.25)],
m=[(0,.05),(.25,.8),(.4,.95),(.4,.03),(.55,.6),(.8,1.),(.92,.7),(.9,.03),(1.05,.6),(1.3,1.),(1.42,.7),(1.4,.1),(1.55,0),(1.8,.25)],
n=[(0,.05),(.25,.8),(.4,.95),(.4,.03),(.55,.6),(.8,1.),(.92,.7),(.9,.1),(1.05,0),(1.3,.25)],
o=[(0,.05),(.4,.7),(.7,.96),(.35,.93),(.2,.4),(.45,.0),(.8,.35),(.75,.9),(.65,.82),(1.2,.8)],
p=[(0,.05),(.3,.7),(.42,1.0),(.25,-1.1),(.32,-.9),(.45,.6),(.75,1.),(.95,.6),(.7,.02),(.45,.1),(1.2,.2)],
q=[(0,.05),(.35,.55),(.95,.93),(.6,1.0),(.25,.6),(.3,.1),(.65,.15),(.95,.9),(.85,-1.0),(1.0,-1.1),(1.05,-.2),(1.4,.3)],
r=[(0,.05),(.3,.8),(.4,1.1),(.55,.9),(.75,.9),(.7,.3),(.85,.02),(1.1,.25)],
s=[(0,.05),(.4,.7),(.5,1.05),(.7,.5),(.5,.0),(.25,.08),(.7,.05),(1.0,.25)],
t=[(0,.05),(.4,.9),(.5,1.7),(.42,.4),(.55,0),(.85,.25)],
u=[(0,.05),(.3,.7),(.4,.95),(.35,.2),(.6,.02),(.9,.6),(.95,.95),(.92,.3),(1.08,.0),(1.35,.25)],
v=[(0,.05),(.3,.8),(.4,.95),(.45,.2),(.6,.02),(.85,.6),(.85,.95),(1.2,.8)],
w=[(0,.05),(.25,.8),(.35,.95),(.35,.2),(.5,.02),(.75,.6),(.8,.9),(.8,.2),(.95,.02),(1.2,.6),(1.2,.95),(1.5,.8)],
x=[(0,.05),(.3,.8),(.5,.9),(.6,.2),(.8,.02),(1.1,.25)],
y=[(0,.05),(.3,.7),(.4,.95),(.35,.2),(.6,.02),(.9,.6),(.95,.95),(.85,-.6),(.5,-1.2),(.2,-.8),(.7,-.1),(1.3,.3)],
z=[(0,.05),(.3,.85),(.6,.9),(.4,.4),(.25,.05),(.6,-.4),(.4,-1.1),(.3,-.6),(1.1,.2)])
CAP=dict(D=[(.5,2.0),(.42,1.0),(.3,.1),(.15,.1),(.6,.0),(1.4,.5),(1.4,1.6),(.7,2.1),(.1,1.8)],I=[(.1,1.6),(.6,2.05),(.9,1.95),(.6,1.0),(.45,.05),(.1,.2)],T=[(0,1.7),(.4,2.05),(1.3,1.95),(1.7,2.15),(.95,1.9),(.8,.8),(.6,.02),(.3,.15)],W=[(0,1.8),(.25,2.0),(.35,1.0),(.45,.05),(.9,1.3),(1.0,1.6),(1.05,.6),(1.15,.05),(1.7,1.6),(1.9,2.1)],Y=[(0,1.8),(.2,2.0),(.4,1.1),(.9,1.3),(1.2,2.0),(1.0,.4),(.5,-1.0),(.2,-.7),(1.2,.2)],B=[(.4,2.0),(.3,.9),(.2,.05),(.3,1.2),(.7,2.1),(1.1,1.7),(.5,1.1),(1.2,.8),(1.0,.1),(.3,.05)],S=[(.0,.3),(.8,1.4),(1.0,2.0),(.6,2.0),(.6,1.3),(1.0,.6),(.6,.0),(.1,.3)],M=[(0,.05),(.4,2.0),(.7,1.9),(.7,.6),(1.2,2.0),(1.45,1.8),(1.4,.2),(1.7,.1)])
def word(pg,wd,x,y,xh,sl,wetf=lambda x:0.,slur=1.,base=.21):
    """render script"""
    rg=pg.rg; P=[];cur=0.;late=[]; n=len(wd); lift=rg.normal(0,.05)
    for i,ch in enumerate(wd):
        if ch in ',.':
            X=x+cur*xh+.15*xh; late.append(np.array([(X,y-.02*xh),(X+.12,y+.05),(X-(.25 if ch==',' else -.05),y+(.35 if ch==',' else .02)*xh)])); continue
        g=np.array(CAP.get(ch) or G[ch.lower()],float); cap=ch in CAP
        col=1 if(i<1 or cap)else rg.uniform(.48,1.02) if slur else 1; wx=rg.uniform(.78,1.1)*(.86 if col<.7 else 1)
        if col<.62 and len(g)>7 and ch not in 'dbghlfkpty': g=g[[0]+sorted(rg.choice(np.arange(1,len(g)-1),len(g)-4,replace=False))+[-1]]
        g=g+rg.normal(0,.055,g.shape); g[:,0]*=wx; big=np.abs(g[:,1])>1.25; g[:,1]=np.where(big,g[:,1]*rg.uniform(.85,1.12),g[:,1]*col)
        if ch=='t': a=cur+.05;late.append((a,a+rg.uniform(.9,1.7),1.18*rg.uniform(.9,1.2)))
        if ch=='i': late.append((cur+.55+rg.uniform(0,.45),None,1.55+rg.uniform(-.1,.4)))
        g[:,0]+=cur
        if cap: P.append(('new',g)); cur=g[:,0].max()+.12
        else:
            if P and P[-1][0]=='run': P[-1]=('run',np.r_[P[-1][1][:-1],g[1:]+0])
            else:P.append(('run',g))
            cur=g[-1,0]-.02
            if i<n-1 and rg.random()<.13: P.append(('gap',None))
    def tr(g):
        X=g[:,0]*xh; Y=g[:,1]*xh; return np.c_[x+X+Y*sl,y-Y-lift*X]
    def ink(q,w0=1.):
        d=np.gradient(q,axis=0); sp=np.linalg.norm(d,axis=1)+1e-9; dn=d[:,1]/sp; m=len(q); t=np.linspace(0,1,m); cu=np.abs(np.gradient(np.unwrap(np.arctan2(d[:,1],d[:,0]))))
        r=base*w0*(1+.38*np.clip(gf(dn,3),-1,1)+.05*np.interp(t,np.linspace(0,1,9),rg.normal(size=9))); r*=np.clip(.55+t*m/7,0,1)*np.clip(.35+(1-t)*m/10,0,1)
        den=.60+.16*np.interp(t,np.linspace(0,1,7),rg.normal(size=7))+.22*np.exp(-(1-t)*m/9)+.1*np.clip(dn,0,1)+.25*np.clip(gf(cu,2)*2,0,.8); pg.stroke(q,r,np.clip(den,.3,1),np.array([wetf(a) for a in q[:,0]]))
    for k,g in P:
        if g is not None and len(g)>2: ink(spline(tr(g)))
    for l in late:
        if isinstance(l,np.ndarray): ink(spline(l),1.05);continue
        a,b,h=l
        if b is None: q=tr(np.array([(a,h),(a+.07,h-.05),(a+.16,h-.02)])); ink(spline(q),1.05)
        else: q=tr(np.array([(a,h),((a+b)/2,h+.07+rg.normal(0,.03)),(b,h+rg.uniform(-.02,.16))])); ink(spline(q),.85)
    return x+cur*xh
INK=np.array([.030,.042,.095])
def paper(pg,tone=(.905,.865,.765),seed=1):
    rg=np.random.default_rng(seed); H,W=pg.H,pg.W; f=nz(H,W,2.2,rg)*.010+nz(H,W,30,rg,3)*.006+nz(H,W,W/3,rg,2)*.008; c=np.array(tone,np.float32)*(1+f[...,None]); c[...,2]*=1-.02*nz(H,W,W/2,rg)[...]
    for _ in range(int(W*H/45000)):
        x,y=rg.uniform(0,W),rg.uniform(0,H);a=rg.uniform(0,6.3);l=rg.uniform(4,22);pts=np.array([(x+l*t*math.cos(a+t*1.2),y+l*t*math.sin(a+t*1.2)) for t in np.linspace(0,1,6)],np.int32); v=rg.uniform(.955,1.02); m=c[tuple(np.clip(pts[0][::-1],0,[H-1,W-1]))]*v; cv2.polylines(c,[pts],False,tuple(float(z) for z in m),1,cv2.LINE_AA)
    return c
def inked(pg,c,back=None):
    """render script"""
    rg=pg.rg; px=pg.px; cov=pg.c; j=nz(pg.H,pg.W,3,rg)*.4; yy,xx=np.mgrid[0:pg.H,0:pg.W].astype(np.float32); cov=cv2.remap(cov,xx+j,yy+np.roll(j,37,0),cv2.INTER_LINEAR); den=cv2.dilate(pg.d,np.ones((3,3)));den=cv2.GaussianBlur(den,(0,0),.10*px)
    ins=cv2.distanceTransform((cov>.5).astype(np.uint8),cv2.DIST_L2,3)/px; rim=np.exp(-(ins/.05)**2)*.12; fea=cv2.GaussianBlur(cov,(0,0),.07*px)*.12
    wet=cv2.GaussianBlur(pg.t*(cov>.4),(0,0),.05*px); a=np.clip(cov*(den*.86+.12+rim)+fea*(1-cov)+wet*.25*cov,0,.985)
    T=np.exp(-a[...,None]*np.array([4.9,4.2,2.75])*(.55+.9*a[...,None])); T=np.where(wet[...,None]>.3,T*.8,T); out=c*T+(1-T)*INK*.12
    if back is not None: out*=1-.035*cv2.GaussianBlur(back[:,::-1],(0,0),.35*px)[...,None]
    dome=np.clip(ins/.24,0,1)*wet; return out,dome,cov
def heading(pg,c,big=True):
    k=4; im=Image.new('L',(pg.W,int(34*pg.px)),0); d=ImageDraw.Draw(im); f=ImageFont.truetype(D+'/CormorantGaramond%5Bwght%5D.ttf',int(8.6*pg.px)); f.set_variation_by_axes([500]); t='The Carlyle'; w=d.textlength(t,font=f); d.text(((pg.W-w)/2,11*pg.px),t,font=f,fill=255); m=np.asarray(im,np.float32)/255; h=m.shape[0]; c[:h]=c[:h]*(1-m[...,None]*.93)+np.array([.10,.085,.075])*m[...,None]*.93; e=np.zeros((pg.H,pg.W),np.float32); e[:h]=m; return e
TXT1="Dear sir, I have begun this letter four times now and each time I find that the beginning is wrong, so I will simply begin in the middle and hope that you forgive me for it. The snow has been coming down since the morning and nobody here has slept very much. We were on the telephone for most of the night, and I am told that is not at all the same thing as doing something. When we first came to this city we had one room between us and a window that did not close, and in the winter we put newspaper in the frame, and your letter was the first one that came with our own name written on it. I kept it for a long time. I do not know if you would remember any of that. What I wanted to say then and did not say was only that somebody had been kind to us and that we noticed".split()
TXT2="Whatever you decide about the summer there will be a chair for you at our table and nobody will ask you any questions. You need not bring anything. The others say I should tell you what happened on the bridge but I think it is better if you hear it from them, with the hands and the noises. All I can tell you is that we are".split()
def write(pg,txt,x0,y0,xe,xh,lead,wet_last=0,sl=.42,maxy=1e9,indent=0):
    x=x0+indent;y=y0;rg=pg.rg;dr=0
    for i,w in enumerate(txt):
        est=len(w)*xh*1.0
        if x+est>xe+rg.uniform(-4,5): x=x0+rg.normal(0,.7);y+=lead*rg.uniform(.97,1.04);dr=rg.normal(0,.5)
        if y>maxy:break
        k=i-(len(txt)-wet_last); wf=(lambda X,k=k:float(np.clip((k+1)/wet_last*1.1,0,1))) if wet_last and k>=0 else (lambda X:0.)
        x=word(pg,w,x,y+rg.normal(0,.16)+dr*(x-x0)/150,xh*rg.uniform(.93,1.07),sl+rg.normal(0,.03),wf)+xh*rg.uniform(.75,1.25)
    return x,y
def letter(name,seed,px,mode):
    pg=Page(184,267,px,seed); c=paper(pg,seed=seed); e=heading(pg,c)
    if mode=='full': write(pg,TXT1,21,47,166,2.55,9.4,maxy=252)
    if mode=='half':
        x,y=write(pg,TXT2,20,49,165,2.75,10.2,wet_last=3); rg=pg.rg; print(name,'pen stops at mm',round(x,1),round(y,1))
        bx,by=x+9,y+5.5; t=np.linspace(0,2*np.pi,90); rr=2.3*(1+.10*np.sin(2*t+1)+.06*np.sin(3*t)+.04*np.sin(7*t+2)); xx,yy=np.meshgrid(np.arange(pg.W)/px-bx,np.arange(pg.H)/px-by); R=np.hypot(xx,yy);A=np.arctan2(yy,xx)%(2*np.pi); m=np.clip((np.interp(A,t,rr)-R)*px+.5,0,1).astype(np.float32); pg.c=np.maximum(pg.c,m);pg.d=np.maximum(pg.d,m*1.0);pg.t=np.maximum(pg.t,m*np.clip(1.25-R/2.6,.0,1))
        for _ in range(11):
            a=rg.uniform(0,6.3);q=rg.uniform(3,11); p=np.array([[bx+q*math.cos(a),by+q*math.sin(a)*.8]]); r=rg.uniform(.05,.28)*(1 if q<7 else .5); pg.stroke(np.r_[p,p+[[.01,.03]]],r,.9,.3)
        np.save(D+'/pen_stop.npy',np.array([x,y,bx,by]))
    if mode=='draft': write(pg,TXT2[14:60],20,49,165,2.7,10); p=spline([(18,70),(60,66),(120,78),(168,64)]); pg.stroke(p,.3,.9); p=spline([(168,66),(120,60),(60,84),(19,78)]); pg.stroke(p,.28,.8)
    out,dome,cov=inked(pg,c);
    if mode!='draft': out=np.minimum(out,1)
    save(name,out,88); m=np.stack([dome,cov,np.clip(.5+.16*nz(pg.H,pg.W,px*2.2,pg.rg,3),0,1)],-1); s=.6 if mode!='half' else 1; m=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); save(name+'_m',m,86)

def six(dx,s=1.):return [np.array([(.42,.02),(.24,.20),(.10,.48),(.07,.76),(.22,.97),(.42,.90),(.47,.70),(.33,.58),(.14,.70)])*s+[dx,0]]
YUE=[[(.22,.08),(.23,.35),(.19,.66),(.02,.98)],[(.22,.09),(.42,.055),(.66,.03),(.68,.10),(.665,.50),(.66,.93),(.60,.965),(.50,.86)],[(.24,.33),(.42,.31),(.58,.285)],[(.23,.56),(.40,.545),(.585,.515)]]
HAO=[[(.27,.07),(.275,.2),(.31,.345)],[(.27,.075),(.5,.05),(.72,.03),(.72,.09),(.665,.30)],[(.30,.325),(.5,.305),(.675,.29)],[(.02,.50),(.35,.47),(.7,.435),(.98,.415)],[(.40,.475),(.36,.585),(.335,.665),(.50,.645),(.70,.625),(.715,.68),(.665,.86),(.56,.99),(.47,.93),(.40,.86)]]
ZHUO=[[(.50,-.02),(.495,.1),(.49,.215)],[(.50,.095),(.62,.08),(.75,.065)],[(.24,.225),(.25,.34),(.275,.50)],[(.245,.235),(.5,.205),(.755,.18),(.765,.22),(.725,.475)],[(.27,.35),(.5,.335),(.735,.315)],[(.28,.48),(.5,.465),(.72,.45)],[(.0,.655),(.3,.625),(.7,.585),(1.0,.57)],[(.50,.49),(.505,.75),(.495,1.06)],[(.47,.645),(.33,.79),(.18,.89),(.03,.97)],[(.53,.63),(.66,.77),(.82,.88),(1.0,.935)]]
def pad():
    pg=Page(102,140,14.6,77); c=paper(pg,(.925,.905,.85),9); rg=pg.rg
    im=Image.new('L',(pg.W,pg.H),0); d=ImageDraw.Draw(im); f=ImageFont.truetype(D+'/CormorantGaramond%5Bwght%5D.ttf',int(5.2*pg.px)); f.set_variation_by_axes([500]); t='The Carlyle'; d.text(((pg.W-d.textlength(t,font=f))/2,128*pg.px),t,font=f,fill=255); m=np.asarray(im,np.float32)[...,None]/255; c=c*(1-.9*m)+np.array([.1,.085,.075])*.9*m

    e=Page(102,140,14.6,5); word(e,'Tuesday',22,60,4.6,.4); word(e,'noon',58,76,4.6,.4)
    def put(ch,ox,oy,S,k=1.,rot=-.035):
        for st in ch:
            p=np.array(st,float)+rg.normal(0,.011,(len(st),2)); p=p*S*[.95,1.]; p=np.c_[p[:,0]*math.cos(rot)-p[:,1]*math.sin(rot),p[:,0]*math.sin(rot)+p[:,1]*math.cos(rot)]+[ox,oy]; p[:,0]-= (p[:,1]-oy)*.07
            q=spline(p,.05); m=len(q); t=np.linspace(0,1,m); d=np.gradient(q,axis=0); sp=np.linalg.norm(d,axis=1)+1e-9; dn=gf(d[:,1]/sp,6); cu=np.abs(np.gradient(np.unwrap(np.arctan2(d[:,1],d[:,0]))))
            w=.37*k*(1+.30*np.clip(dn,-.7,1)+.07*np.interp(t,np.linspace(0,1,8),rg.normal(size=8))); w*=np.clip(.72+t*m/40,0,1)*(1+.22*np.exp(-t*m/22))*np.clip(.22+(1-t)*m/42,0,1)
            den=.56+.13*np.interp(t,np.linspace(0,1,6),rg.normal(size=6))+.30*np.exp(-(1-t)*m/26)+.18*np.exp(-t*m/15)+.4*np.clip(gf(cu,4)*3,0,.6); pg.stroke(q,w,np.clip(den,.35,1))
    y=52; S=17.5; put(six(0),11,y+1,S);put(YUE,24.5,y-.8,S*1.04); y=80; put(six(0),15,y+1.5,S*1.02);put(HAO,29,y-.5,S*1.06);put(ZHUO,51.5,y-2.2,S*1.12)
    p=spline([(19,104.5),(38,102.8),(60,102.6),(76,100.4)]); q=np.linspace(0,1,len(p)); pg.stroke(p,.27*np.clip(.3+(1-q)*6,0,1),.55+.3*q)
    out,dome,cov=inked(pg,c); dent=cv2.GaussianBlur(e.c,(0,0),2.2); save('pad',out,90); save('pad_m',np.stack([dome,cov,np.clip(.8-dent*.6,0,1)],-1),88)
def art():
    """render script"""
    W,H=2250,3150;k=W/150; rg=np.random.default_rng(42); S=2; F=lambda n,z:ImageFont.truetype(FN+n,int(z*k)); R=(206,14,22);Y=(255,214,10);K=(26,8,8);WH=(255,250,240)
    im=Image.new('RGB',(W,H),R);d=ImageDraw.Draw(im); cx,cy=W*.5,H*.40
    for i in range(36): a=i*np.pi/18; d.polygon([(cx,cy),(cx+4000*math.cos(a),cy+4000*math.sin(a)),(cx+4000*math.cos(a+.087),cy+4000*math.sin(a+.087))],fill=(228,40,20))
    g=np.asarray(im).astype(np.float32); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r=np.hypot(xx-cx,(yy-cy)*.9)/W; dots=(np.sin((xx+yy)*.34)*np.sin((xx-yy)*.34)*.5+.5); m=(dots<np.clip(1.05-r*1.9,0,1))[...,None]; g=np.where(m,np.array([255,176,8]),g); im=Image.fromarray(g.astype(np.uint8)); d=ImageDraw.Draw(im)

    def wave(y,a,col,ph): d.polygon([(0,H)]+[(x,y*k+a*k*math.sin(x/W*6.6+ph)) for x in range(0,W+9,9)]+[(W,H)],fill=col)
    wave(163,4,WH,.3);wave(165,4,Y,.3);wave(180,3,(12,120,52),1.3);wave(182,3,K,1.3)
    al=Image.new('L',(W,H),255);da=ImageDraw.Draw(al)
    wx0,wy0,wx1,wy1=[v*k for v in(27,98,123,160)]; t=np.linspace(0,2*np.pi,400); X=(wx0+wx1)/2+(wx1-wx0)/2*np.sign(np.cos(t))*np.abs(np.cos(t))**.62; Yy=(wy0+wy1)/2+(wy1-wy0)/2*np.sign(np.sin(t))*np.abs(np.sin(t))**.62+k*1.6*np.sin(5*t); poly=list(zip(X,Yy)); mx,my=(wx0+wx1)/2,(wy0+wy1)/2
    d.polygon([(mx+(a-mx)*1.07,my+(b-my)*1.10) for a,b in poly],fill=K); d.polygon([(mx+(a-mx)*1.055,my+(b-my)*1.08) for a,b in poly],fill=Y); d.polygon([(mx+(a-mx)*1.02,my+(b-my)*1.03) for a,b in poly],fill=WH); da.polygon(poly,fill=0)
    def big(ch,x,y,z,rot,f='ZCOOLKuaiLe-Regular.ttf',lay=((3.4,K),(2.3,WH),(1.25,(196,0,16)),(0,Y)),sh=1.8):
        f=F(f,z); q=Image.new('RGBA',(int(z*k*1.5*max(1,len(ch)*.8)),int(z*k*1.6)),(0,0,0,0)); e=ImageDraw.Draw(q); c=(q.width/2,q.height/2)
        if sh: e.text((c[0]+sh*k*.8,c[1]+sh*k),ch,font=f,anchor='mm',fill=K+(255,),stroke_width=int(lay[0][0]*k),stroke_fill=K+(255,))
        for w,col in lay: e.text(c,ch,font=f,anchor='mm',fill=col+(255,),stroke_width=int(w*k),stroke_fill=col+(255,))
        a=np.asarray(q).copy(); top=np.linspace(0,1,a.shape[0])[:,None]; sel=(a[...,:3]==Y).all(-1); a[...,1]=np.where(sel,(238-95*np.clip((top-.3)*2.2,0,1)).astype(np.uint8),a[...,1]); q=Image.fromarray(a).rotate(rot,Image.BICUBIC); im.paste(q,(int(x*k-q.width/2),int(y*k-q.height/2)),q)
    big('辣',47,60,56,7);big('条',102,58,56,-5)

    d.ellipse([8*k,9*k,58*k,30*k],fill=K);d.ellipse([9*k,10*k,57*k,29*k],fill=(12,120,52));d.ellipse([10.3*k,11*k,55.7*k,28*k],outline=Y,width=int(.6*k)); big('麻小满',33,19.5,11.5,3,'ZCOOLKuaiLe-Regular.ttf',((.9,K),(0,WH)),0)
    def chil(x,y,s,a,face=False):
        q=Image.new('RGBA',(int(40*s*k),int(40*s*k)),(0,0,0,0)); e=ImageDraw.Draw(q);z=s*k; pts=[(8,12),(14,7),(22,8),(27,14),(28,22),(25,30),(19,36),(20,29),(18,23),(12,20),(8,17)]; p=spline(pts+pts[:1],.5)*z; w=int(1.2*z); e.line([tuple(v) for v in p],fill=K+(255,),width=w*2,joint='curve'); e.polygon([tuple(v) for v in p],fill=(222,16,20,255)); e.line([tuple(v) for v in spline([(12,11),(19,10),(24,16),(25,23)],.5)*z],fill=(255,150,120,255),width=int(1.1*z)); e.line([(9*z,12*z),(6*z,7*z),(8*z,3*z)],fill=(12,120,52,255),width=int(2.4*z),joint='curve')
        if face:
            for ex in(15,21): e.ellipse([(ex-2.3)*z,11*z,(ex+2.3)*z,17*z],fill=WH+(255,),outline=K+(255,),width=int(.4*z)); e.ellipse([(ex-.6)*z,13*z,(ex+1.4)*z,16*z],fill=K+(255,))
            e.chord([15*z,16*z,24*z,24*z],10,170,fill=K+(255,)); e.ellipse([18*z,21*z,22*z,24*z],fill=(255,120,110,255))
        q=q.rotate(a,Image.BICUBIC); im.paste(q,(int(x*k-q.width/2),int(y*k-q.height/2)),q)
    chil(128,103,1.1,12,True);chil(19,101,.62,120);chil(24,158,.7,70);chil(132,158,.6,200)

    st=[((20 if i%2 else 14.5)*k*(1+.05*math.sin(i*2.1))*.72*math.cos(i*np.pi/14)+126*k,(20 if i%2 else 14.5)*k*.72*math.sin(i*np.pi/14)+24*k) for i in range(28)]; d.polygon([(a+1*k,b+1.2*k) for a,b in st],fill=K);d.polygon(st,fill=Y); d.text((126*k,20.5*k),'更劲道',font=F('ZCOOLQingKeHuangYou-Regular.ttf',7.2),anchor='mm',fill=R);d.text((126*k,28*k),'老味道',font=F('ZCOOLQingKeHuangYou-Regular.ttf',6),anchor='mm',fill=K)
    big('麻辣鲜香  越嚼越香',75,91.5,9,0,'ZCOOLQingKeHuangYou-Regular.ttf',((1.3,K),(0,WH)),0)
    d.text((9*k,172*k),'调味面制品',font=F('NotoSansSC-Bold.otf',6.2),anchor='lm',fill=R);d.text((9*k,178.2*k),'香辣味',font=F('NotoSansSC-Bold.otf',4.2),anchor='lm',fill=K);d.text((141*k,173.5*k),'净含量：106克',font=F('NotoSansSC-Bold.otf',4.6),anchor='rm',fill=K);d.text((75*k,191*k),'图案仅供参考  产品以实物为准  开袋即食',font=F('NotoSansSC-Regular.otf',2.7),anchor='mm',fill=WH)
    a=np.asarray(im).astype(np.float32)/255; sh=lambda c,dx,dy:np.roll(np.roll(a[...,c],dy,0),dx,1); a=np.stack([sh(0,0,0),sh(1,3,-2),sh(2,-2,2)],-1)
    a*=1+.02*nz(H,W,60,rg,2)[...,None]; pin=(nz(H,W,2.2,rg)>3.0)[...,None]; a=np.where(pin,a*.5+.5,a)
    save('art',a,88); A=np.asarray(al).astype(np.float32)/255; save('art_a',cv2.GaussianBlur(A,(0,0),1),85)
def crinkle():
    """render script"""
    rg=np.random.default_rng(8); n=2048; yy,xx=np.mgrid[0:n,0:n].astype(np.float32)/n; h=np.zeros((n,n),np.float32)
    from scipy.spatial import cKDTree
    for N,a,p in((26,1.,.9),(90,.45,.8),(420,.16,.8),(1700,.05,1)):
        P=rg.random((N,2)); hh=rg.normal(size=(N,3)); Q=np.concatenate([P+[i,j] for i in(-1,0,1) for j in(-1,0,1)]); wp=np.c_[yy.ravel(),xx.ravel()]; wp=wp+.010*np.c_[np.sin(xx.ravel()*2*np.pi*3),np.sin(yy.ravel()*2*np.pi*2)]
        dd,ii=cKDTree(Q).query(wp,2); d=(dd[:,1]-dd[:,0]).reshape(n,n)*math.sqrt(N); i=ii[:,0]%N; dl=wp-Q[ii[:,0]]; tilt=(hh[i,0]*dl[:,0]+hh[i,1]*dl[:,1]).reshape(n,n)*math.sqrt(N); h+=a*(np.exp(-(d/.16)**p)*.35*np.sign(hh[i,2].reshape(n,n)+.6)+tilt*.30).astype(np.float32)
    h=gf(h,1.3,mode='wrap'); h=(h-h.min())/(h.max()-h.min()); save('crinkle',h,92)
def nib():
    """render script"""
    W,H=1100,2200; r=Image.new('L',(W*2,H*2),128);d=ImageDraw.Draw(r); T=lambda u,v:(u*W*2,v*H*2); q=np.linspace(.23,1,300)
    hw=lambda v:np.interp(v,[0,.05,.25,.5,.62,.8,1],[.03,.05,.20,.42,.475,.46,.42])
    for off,wd in((.045,9),(.066,4),(.15,4)):
        for s in(-1,1): d.line([T(.5+s*max(hw(v)-off-(.0),.0),v) for v in q if hw(v)-off>.02],fill=30,width=wd,joint='curve')
    for s in(-1,1):
        for cy,rad,n0 in((.50,.085,0),(.62,.12,1),(.76,.10,2),(.88,.075,3)):
            t=np.linspace(0,4.6*np.pi/2*1.6,160); rr=rad*np.exp(-t*.20); d.line([T(.5+s*(.20+rr_*math.cos(a+n0)),cy+rr_*.5*math.sin(a+n0)) for a,rr_ in zip(t,rr)],fill=25,width=8,joint='curve')
            for j in range(7): a=j*.55+n0; d.line([T(.5+s*(.20+rad*1.04*math.cos(a)),cy+rad*.52*math.sin(a)),T(.5+s*(.20+rad*1.32*math.cos(a+.25)),cy+rad*.66*math.sin(a+.25))],fill=35,width=6)
    f=ImageFont.truetype(D+'/CormorantGaramond%5Bwght%5D.ttf',130); d.text((W,H*2*.70),'14K',font=f,anchor='mm',fill=20); d.text((W,H*2*.745),'585',font=ImageFont.truetype(D+'/CormorantGaramond%5Bwght%5D.ttf',90),anchor='mm',fill=20)
    r=np.asarray(r.resize((W,H),Image.LANCZOS),np.float32)/255; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); u=xx/W;v=yy/H; hv=hw(v); e=np.abs(u-.5); rh=np.clip((hv-.066-e)*W*.5,0,1)*np.clip((v-.27)*W*.2,0,1)*np.clip((.93-v)*200,0,1)
    rg=np.random.default_rng(2); n=nz(H,W,90,rg,3); wet=np.clip((.020+.06*np.exp(-((v-.0)/.10)**2)+.045*np.exp(-((v-.40)/.05)**2)+.012*n-e)*60,0,1); wet=np.maximum(wet,np.clip((.17-v+.03*n)*30,0,1)*np.clip((.13-e)*30,0,1)); blot=np.clip((n+.6*np.exp(-((v-.33)/.12)**2)-1.75)*9,0,1)*(v<.6); wet=np.maximum(wet,blot)
    save('nib',np.stack([r,rh,wet],-1),93)
def stain():
    """render script"""
    n=1800;rg=np.random.default_rng(31); yy,xx=np.mgrid[0:n,0:n].astype(np.float32)/n; o=np.zeros((n,n),np.float32);p=o.copy(); j=nz(n,n,120,rg,4)*.018
    for i in range(20):
        cx,cy,a,l,w=rg.uniform(.12,.88),rg.uniform(.12,.9),rg.uniform(0,3.14),rg.uniform(.01,.13),rg.uniform(.012,.034); X=(xx-cx)*math.cos(a)+(yy-cy)*math.sin(a);Yy=-(xx-cx)*math.sin(a)+(yy-cy)*math.cos(a); q=np.hypot(np.maximum(np.abs(X)-l,0),Yy)+j; o=np.maximum(o,np.clip((w*1.5-q)*90,0,1)*rg.uniform(.45,1)); s=nz(n,n,7,rg,2)+1.2*np.sin(Yy*900+nz(n,n,60,rg)*2); p=np.maximum(p,np.clip((w*.72-q)*70,0,1)*np.clip(.55+.33*s,0,1)*rg.uniform(.3,.95))
    d=((np.arange(n)[:,None]+np.arange(n)[None])%16<3)|((np.arange(n)[:,None]-np.arange(n)[None])%16<3); e=1-.0*d; k=200/n; em=np.zeros((n,n),np.float32); B=(np.minimum(np.minimum(xx,1-xx),np.minimum(yy,1-yy))*200); em[(B>4)&(B<9)]=1; X=(xx*200)%1.6-.8;Z=(yy*200)%1.6-.8; em*=np.clip((.5-np.hypot(X,Z))*5,0,1); save('stain',np.stack([gf(o,2),p,em],-1),88)
ALL=dict(letter1=lambda:letter('letter1',101,15.3,'half'),letter2=lambda:letter('letter2',202,11.,'full'),draft=lambda:letter('draft',303,9.,'draft'),pad=pad,art=art,crinkle=crinkle,nib=nib,stain=stain)
if __name__=='__main__':
    import time
    for w in(sys.argv[2].split(',') if len(sys.argv)>2 else ALL): t=time.time();ALL[w]();print(w,round(time.time()-t,1),'s',flush=True)
