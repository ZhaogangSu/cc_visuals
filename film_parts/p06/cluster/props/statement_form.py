"""render script"""
import bpy,math,random,bmesh
import numpy as np
from mathutils import Vector,Matrix,noise
from h19 import *
W,H=.2159,.2794
F32=np.float32
def _ss(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

G={
'F0':([[(.02,1),(.0,.5),(.01,0)],[(-.05,.99),(.25,1.0),(.58,1.03)],[(.0,.52),(.2,.53),(.43,.55)]],.60),
'F1':([[(.60,1.02),(.30,.99),(.03,.98),(.03,.98),(.01,.5),(.0,0)],[(.01,.50),(.42,.53)]],.60),
'F2':([[(.05,-.02),(.06,.5),(.07,.98),(.07,.98),(.35,1.03),(.66,1.02)],[(-.08,.47),(.18,.52),(.46,.50)]],.62),
'F3':([[(-.16,.80),(-.10,.95),(.08,1.01),(.30,.96),(.52,.97),(.70,1.08)],[(.30,.95),(.29,.6),(.22,.18),(.06,-.02),(-.12,.05),(-.10,.17),(.0,.17)],[(.06,.48),(.24,.51),(.46,.57)]],.60),
'F4':([[(-.05,.72),(-.13,.86),(-.02,.99),(.20,.98),(.44,.93),(.66,.99),(.72,1.08)],[(.36,.94),(.30,.72),(.26,.38),(.16,.06),(-.03,-.03),(-.18,.08),(-.10,.22),(.10,.20)],[(.05,.45),(.20,.53),(.33,.48),(.48,.53),(.50,.45)]],.64),
'F5':([[(.10,1),(.10,.5),(.10,.0)],[(-.03,1.0),(.30,1.0),(.64,1.0),(.64,1.0),(.64,.86)],[(.10,.52),(.44,.52),(.44,.52)],[(.44,.60),(.44,.44)],[(-.03,.0),(.24,.0)]],.74),
'F6':([[(.55,.93),(.42,1.06),(.24,.98),(.18,.6),(.14,.1),(.04,-.22),(-.12,-.20)],[(-.06,.52),(.18,.54),(.44,.58)]],.52),
'F7':([[(.62,1.04),(.3,1.0),(.02,.99),(.02,.99),(.01,.55),(.01,.55),(.40,.57),(.40,.57),(.05,.50),(.0,.48),(-.02,.0)]],.58),
'F8':([[(.0,1.02),(.01,.5),(-.01,.0)],[(.0,1.02),(.18,.97),(.62,.94),(.55,.88)],[(.0,.55),(.15,.50),(.50,.49)]],.66),
'F9':([[(-.02,.93),(.0,1.0),(.25,.97),(.66,1.04),(.64,.94)],[(.16,.98),(.17,.85),(.15,.4),(.13,.04),(.10,.0),(.02,.06)],[(.17,.50),(.36,.55),(.44,.52)]],.64),
'f0':([[(.44,.90),(.34,1.0),(.20,.90),(.17,.5),(.16,0)],[(-.03,.50),(.17,.51),(.38,.53)]],.38),
'f1':([['>'],[(.0,.05),(.20,.35),(.36,.85),(.28,1.04),(.17,.80),(.13,.2),(.09,-.35),(.17,-.42),(.24,-.15),(.18,.02),(.30,.08)]],.36),
'f2':([[(.40,.95),(.22,1.02),(.14,.75),(.12,.3),(.06,-.12),(-.08,-.16)],[(-.10,.46),(.36,.50)]],.36),
'i0':([[(.03,.52),(.02,.25),(.03,0)],['.',(.05,.76),(.055,.755)]],.17),
'i1':([['>'],[(.0,.08),(.10,.28),(.17,.50),(.17,.50),(.13,.22),(.17,.02),(.28,.08)],['.',(.21,.76),(.215,.75)]],.27),
'i2':([[(.02,.50),(.01,.2),(.06,.0),(.16,.07)],['.',(.05,.82),(.14,.88)]],.20),
'i3':([[(.03,.50),(.03,.0)],['.',(.03,.82),(-.03,.78),(.02,.72),(.08,.77),(.03,.82)]],.19),
'i4':([[(.05,.48),(.02,.2),(.0,.0)],['.',(.34,.90),(.345,.89)]],.17),
'i5':([['>'],[(.0,.06),(.12,.42),(.12,.42),(.10,.1),(.15,.0),(.24,.12)],['.',(.16,.72),(.30,.76)]],.24),
's0':([[(.33,.45),(.20,.53),(.05,.43),(.10,.31),(.25,.23),(.31,.10),(.18,-.02),(.0,.05)]],.42),
's1':([['>'],[(.0,.08),(.12,.32),(.22,.56),(.22,.56),(.24,.36),(.30,.14),(.18,-.02),(.05,.05),(.05,.05),(.20,.0),(.40,.10)]],.38),
's2':([[(.34,.50),(.10,.48),(.10,.48),(.06,.30),(.28,.26),(.30,.06),(.02,.0)]],.42),
's3':([[(.36,.52),(.14,.46),(.12,.32),(.28,.18),(.18,.0),(.0,.0),(.0,.0)]],.38),
's4':([['>'],[(.0,.06),(.16,.48),(.20,.50),(.20,.50),(.29,.16),(.16,.0),(.10,.06),(.34,.08)]],.33),
'h0':([[(.03,1.02),(.01,.5),(.02,.0),(.02,.0),(.05,.32),(.18,.51),(.31,.42),(.33,.18),(.34,.0)]],.44),
'h1':([['>'],[(.0,.08),(.16,.40),(.28,.90),(.20,1.03),(.12,.80),(.09,.35),(.07,.0),(.07,.0),(.13,.32),(.25,.48),(.35,.36),(.34,.10),(.40,.0),(.54,.12)]],.52),
'h2':([[(.03,1.0),(.02,.5),(.03,.0)],[(.02,.34),(.16,.52),(.32,.44),(.34,.2),(.35,.0)]],.46),
'h3':([['>'],[(.0,.08),(.14,.50),(.20,.98),(.13,.98),(.08,.4),(.05,.0),(.05,.0),(.16,.42),(.29,.40),(.29,.08),(.42,-.02),(.9,.16),(1.5,.20)]],.55),
'h4':([[(.06,1.05),(.02,.4),(.0,.0),(.0,.0),(.10,.40),(.24,.44),(.25,.15),(.20,-.10),(.10,-.12)]],.40),
'h5':([[(.02,.98),(.02,.0)],[(.02,.40),(.20,.48),(.32,.38),(.33,.0),(.33,.0),(.42,.0)],[(-.06,.98),(.05,1.0)]],.48),
'I0':([[(.04,1),(.03,.5),(.03,0)]],.24),'I1':([[(.18,1),(.18,0)],[(.0,1.0),(.36,1.0)],[(.0,.0),(.37,.01)]],.50),
'I2':([[(.10,.97),(.06,.45),(.03,.0)]],.25),
'S0':([[(.52,.86),(.34,1.02),(.10,.92),(.09,.68),(.32,.52),(.52,.33),(.44,.04),(.18,-.03),(.0,.14)]],.70),
'S1':([[(.56,1.0),(.14,.94),(.08,.62),(.08,.62),(.46,.52),(.52,.16),(.24,.0),(.0,.03)]],.70),
'S2':([[(.46,.94),(.24,1.03),(.06,.78),(.26,.52),(.44,.28),(.26,-.02),(-.04,.06)]],.58),
'H0':([[(.02,1),(.0,.5),(.02,0)],[(.52,1.02),(.50,.5),(.52,0)],[(.0,.5),(.25,.52),(.53,.51)]],.68),
'H1':([[(.03,1.02),(.0,.0)],[(.02,.46),(.50,.54),(.50,.54),(.55,1.04),(.55,1.04),(.50,.0),(.56,-.06)]],.70),
'H2':([[(.05,1),(.02,.0),(.02,.0),(.06,.42),(.44,.50),(.52,.98),(.52,.98),(.47,.3),(.50,.0)]],.66),
'H3':([[(.08,1),(.08,0)],[(.56,1),(.56,0)],[(.08,.52),(.56,.52)],[(.0,1),(.17,1)],[(.0,.0),(.17,.0)],[(.47,1),(.65,1)],[(.47,0),(.65,0)]],.80),
'..':([[(.03,.03),(.035,.025)]],.10),'.-':([[(.02,.04),(.12,.05)]],.12),'.o':([[(.05,.08),(.0,.03),(.05,-.01),(.09,.04),(.05,.08)]],.12),
}

BL,NV,BK,RD,GN=(.030,.060,.40),(.022,.030,.16),(.022,.021,.024),(.52,.030,.030),(.02,.19,.10)
TOOL={'bic':(.00055,.000045),'gel':(.0008,.00002),'felt':(.0016,.000008),'sharp':(.0026,0),'mark':(.0056,0),'pencil':(.0008,.00003),'carp':(.0026,.00002),'wax':(.0036,.00001),'carbon':(.0011,0),'rust':(.0011,0)}

HANDS=[('F0 i0 s0 h0 ..','bic',BL,44,.12,1.0,.012,.004,.03,.02,'C'),('F1 I0 S0 H0','mark',BK,70,.03,.95,.006,.002,.03,-.02,'C'),
('F3 i1 s1 h1 ..','gel',NV,46,.38,1.05,.014,.003,.02,.03,'C'),('F5 i0 s0 h5 ..','bic',BK,15,.0,1.1,.002,.002,.008,.0,'LP'),
('F0 i2 s3 h0','sharp',BK,54,.20,1.0,.028,.003,.05,.07,'X'),('f1 i1 s4 h3','bic',BL,38,.55,1.2,.030,.004,.05,.04,'O'),
('F2 i0 s0 h2 .-','sharp',BL,60,-.10,1.0,.012,.004,.04,-.05,'C'),('F1 I1 S0 H3 ..','felt',BK,40,.0,1.0,.003,.003,.012,.0,'UC'),
('F8 i4 s2 h2 ..','wax',RD,74,.08,1.05,.012,.006,.05,.03,'C'),('F4 i1 s1 h1 ..','bic',NV,30,.45,1.1,.010,.013,.02,.01,'L'),
('F7 I0 S1 H1','mark',BK,76,.14,.9,.022,.003,.05,.04,'C'),('f0 i0 s0 h0','pencil',(.10,.10,.11),17,.05,1.0,.014,.004,.05,-.01,'L'),
('F0 i3 s0 h0 .o','gel',(.30,.06,.30),42,-.04,1.15,.012,.002,.02,.01,'C'),('F6 i5 s4 h1','sharp',BK,56,.42,1.1,.034,.003,.04,.09,'CU'),
('F1 i0 s2 h2 ..','bic',BK,40,.02,.95,.006,.016,.05,-.04,'C'),('F0 I0 S0 H0 ..','carp',(.13,.13,.14),56,.10,1.0,.010,.004,.05,.02,'C'),
('F8 i2 s2 h2 ..','felt',BL,48,.04,.95,.004,.003,.03,.03,'C'),('F0 i0 s0 h2 ..','bic',BL,36,.10,1.0,.012,.005,.05,.0,'BX'),
('F3 i5 s4 h3','felt',NV,50,.48,1.25,.040,.003,.05,.06,'O'),('F5 I1 S1 H3 ..','sharp',BK,46,.0,1.0,.002,.003,.02,.0,'RC'),
('F9 i1 s1 h1 .-','gel',BK,44,.30,1.0,.016,.005,.03,-.02,'CU'),('F2 i0 s0 h0','mark',(.03,.05,.33),72,-.18,1.0,.012,.004,.05,-.06,'C'),
('f2 i2 s3 h4 ..','bic',BL,20,.25,.9,.024,.005,.06,.03,'L'),('F0 I2 S2 H1 ..','wax',BK,62,.16,.95,.020,.005,.06,.05,'C'),
('F1 i0 s0 h0 ..','felt',GN,46,.05,1.1,.012,.004,.04,.0,'C'),('F7 i4 s3 h4','sharp',BK,62,.30,1.0,.034,.004,.07,.10,'D'),
('F4 i1 s1 h1','gel',BL,50,.40,1.2,.012,.002,.02,.03,'CR'),('F0 i0 s0 h2 ..','bic',BK,13,.0,1.0,.008,.006,.05,.0,'L'),
('F8 I0 S1 H0 .-','mark',RD,56,.05,1.0,.007,.003,.04,-.02,'C'),('F2 i3 s0 h5 ..','sharp',(.03,.05,.33),48,.0,1.1,.008,.003,.03,.02,'UC'),
('F6 i1 s4 h1 ..','bic',NV,52,.50,1.1,.024,.004,.04,.05,'C'),('F1 I0 S2 H2','carp',(.14,.13,.13),60,.22,.95,.024,.005,.06,.06,'X'),
('F0 i0 s2 h0 ..','wax',(.03,.05,.33),52,.05,1.1,.012,.012,.06,-.03,'C'),('F9 i2 s0 h2 ..','felt',BK,38,.14,1.0,.012,.003,.03,.02,'P'),
('f0 i4 s3 h0','sharp',BK,58,.12,1.0,.030,.004,.06,.02,'C'),('F3 i1 s1 h3 ..','gel',BK,40,.42,1.1,.020,.004,.03,.07,'O'),
('F5 i0 s0 h2 ..','pencil',(.10,.10,.11),42,-.05,1.0,.006,.018,.04,-.02,'R'),('F1 I0 S0 H1 ..','sharp',BL,56,.10,.85,.014,.003,.04,.03,'C'),
('F2 i5 s4 h4 .-','bic',RD,40,.26,1.0,.022,.004,.05,.04,'C'),('F0 I1 S1 H0','felt',BK,44,-.08,1.05,.006,.005,.05,-.03,'X'),
('F8 i0 s0 h0 ..','mark',BK,64,.0,1.25,.012,.003,.04,.0,'C'),('F4 i5 s1 h1 ..','felt',BL,46,.35,1.0,.018,.010,.03,.02,'U'),
('F7 i2 s2 h4 ..','carp',(.13,.13,.14),50,.18,1.05,.018,.004,.05,.05,'C'),('F0 i0 s0 h0','gel',GN,28,.08,1.2,.012,.004,.04,.01,'L'),
('F6 i4 s3 h3','mark',BK,54,.34,1.1,.040,.003,.05,.05,'O'),('F1 I2 S0 H2 ..','bic',BL,50,.12,1.0,.016,.006,.05,.02,'RU'),
('F9 i3 s0 h2 ..','sharp',(.30,.03,.16),46,-.12,1.05,.012,.003,.03,-.04,'C'),('F0 I0 S1 H1 ..','wax',BK,50,.02,1.0,.010,.008,.07,.0,'D')]

def _curve(P,loose,step=.012):
    """render script"""
    P=np.array(P,float)
    if len(P)==1 or np.abs(P-P[0]).max()<.02:return P
    if len(P)==2:P=np.stack([P[0],P[0]*.65+P[1]*.35+(P[1]-P[0])[::-1]*(.018,-.018),P[1]])
    Q=np.concatenate([[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]);o=[]
    for k in range(1,len(Q)-2):
        a,b,c,d=Q[k-1:k+3];n=max(2,int(np.hypot(*(c-b))/step*1.3))
        if np.hypot(*(c-b))<1e-6:continue
        m1=(c-a)/2;m2=(d-b)/2;L=np.hypot(*(c-b))
        for m in(m1,m2):
            l=np.hypot(*m)
            if l>L*1.4:m*=L*1.4/l
        t=np.linspace(0,1,n,False)[:,None];o.append(b*(2*t**3-3*t**2+1)+m1*(t**3-2*t**2+t)+c*(3*t**2-2*t**3)+m2*(t**3-t**2))
    o=np.concatenate(o+[P[-1:]]);s=np.r_[0,np.cumsum(np.hypot(*np.diff(o,axis=0).T))];n=max(3,int(s[-1]/step));u=np.linspace(0,s[-1],n+1);o=np.stack([np.interp(u,s,o[:,0]),np.interp(u,s,o[:,1])],1)
    k=loose/step
    if k>.4:
        r=int(k*3)+1;g=np.exp(-.5*(np.arange(-r,r+1)/k)**2);g/=g.sum();e=np.concatenate([2*o[0]-o[r:0:-1],o,2*o[-1]-o[-2:-r-2:-1]]) if len(o)>r+1 else None
        if e is not None:o=np.stack([np.convolve(e[:,j],g,'valid') for j in(0,1)],1)
    return o
def word(hd,rs,x,y,cap,rot=0.,only=None):
    """render script"""
    gl,_,_,_,sl,sx,loose,trem,odd,_,_=hd;out=[];late=[];X=0.;cur=None;pn=rs.rand(8)*6.28
    for g in gl.split():
        strokes,adv=G[g];k=1+rs.randn()*odd*1.1;dy=rs.randn()*odd*.55;lean=sl+rs.randn()*odd;join=strokes[0]==['>'];wob=rs.randn(2)*odd*.5
        for n,st in enumerate(strokes[1:] if join else strokes):
            dot=st[0]=='.';p=np.array(st[1:] if dot else st,float);p=p+rs.randn(*p.shape)*odd*(.20 if len(p)>2 else .35)+(np.linspace(-1,1,len(p))[:,None]*wob*(.6 if not dot else 0));eq=np.r_[False,np.abs(np.diff(np.array(st[1:] if dot else st,float),axis=0)).max(1)<1e-9]
            for j in np.where(eq)[0]:p[j]=p[j-1]
            q=np.stack([X+(p[:,0]*sx)*k+lean*p[:,1],p[:,1]*k+dy],1)
            if dot:late.append(q);continue
            if n==0 and join and cur is not None:cur=np.concatenate([cur[:-1],(cur[-1:]+q[:1])/2,q[1:]])
            else:
                if cur is not None:out.append(cur)
                cur=q
        if not join:out.append(cur);cur=None
        X+=adv*sx*k+rs.randn()*odd*.5
    if cur is not None:out.append(cur)
    c,s=math.cos(rot),math.sin(rot);R=[]
    for p in out+late:
        q=_curve(p,max(loose,.017))
        if len(q)>3:
            a=np.arange(len(q))*.012;tr=lambda f,z:np.sin(a*f+pn[z])+.6*np.sin(a*f*1.9+pn[z+1]);q=q+np.stack([_vn(a*17+pn[0]*9,a*0+pn[1])+.6*_vn(a*41+pn[1]*9,a*0+pn[2])-.8,_vn(a*19+pn[2]*9,a*0+pn[3])+.6*_vn(a*37+pn[3]*9,a*0+pn[4])-.8],1)*(trem*1.6 if trem>.009 else trem*.9)+np.stack([tr(5,4),tr(6,5)],1)*odd*.10
            d=np.gradient(q,axis=0);dd=np.gradient(d,axis=0);v=np.hypot(*d.T)+1e-9;kp=np.abs(d[:,0]*dd[:,1]-d[:,1]*dd[:,0])/v**3
            sp=(1/(1+kp*.22))**(.55);e=np.minimum(np.arange(len(q)),np.arange(len(q))[::-1]*1.6)*.012;sp=sp*np.clip(.25+e*6,0,1);r=5;sp=np.convolve(np.pad(sp,r,'edge'),np.ones(2*r+1)/(2*r+1),'valid')
        else:sp=np.zeros(len(q))
        R.append((np.stack([x+cap*(q[:,0]*c-q[:,1]*s),y-cap*(q[:,0]*s+q[:,1]*c)],1),sp))
    return R,X*cap
def scrawl(rs,x,y,w,h):
    """render script"""
    n=rs.uniform(3,9);t=np.linspace(0,1,260);g=.25+2.2*_vn(t*rs.uniform(5,11)+rs.rand()*70,t*0+1.7)**2;ph=n*6.283*np.cumsum(g)/g.sum();sq=(1-t)**rs.uniform(.3,1.4)*.8+.12;am=sq*(.18+1.25*_vn(t*rs.uniform(5,12)+rs.rand()*90,t*0+3.3)**1.6);lp=h*(.75*_vn(t*rs.uniform(4,9)+rs.rand()*50,t*0+7)-rs.uniform(.05,.40))
    X=t*w+lp*np.sin(ph)+rs.uniform(.1,.6)*am*h;Y=am*h*(.5-.5*np.cos(ph))*(1+.8*(t<.16)*rs.rand())-h*.12*np.sin(t*5+rs.rand()*6)*rs.rand()
    if rs.rand()<.45:u=np.linspace(0,1,50);X=np.r_[X,X[-1]+(-w*rs.uniform(.5,.9))*u+h*.6*np.sin(u*3.1)];Y=np.r_[Y,Y[-1]*(1-u)-h*.30*np.sin(u*3.1)]
    else:u=np.linspace(0,1,30)[1:];X=np.r_[X,X[-1]+h*rs.uniform(.8,2.2)*u];Y=np.r_[Y,Y[-1]+h*rs.uniform(-.1,.7)*u*u]
    P=np.stack([x+X,y-Y],1);v=np.hypot(*np.gradient(P,axis=0).T);return P,np.clip(v/np.percentile(v,80),.1,1)*.85

_TB=np.random.RandomState(11).rand(256,256).astype(F32)
def _vn(a,b):
    ai=np.floor(a).astype(int);bi=np.floor(b).astype(int);fa=a-ai;fb=b-bi;fa=fa*fa*(3-2*fa);fb=fb*fb*(3-2*fb);T_=_TB;i0,i1,j0,j1=ai&255,(ai+1)&255,bi&255,(bi+1)&255
    return (T_[i0,j0]*(1-fa)+T_[i1,j0]*fa)*(1-fb)+(T_[i0,j1]*(1-fa)+T_[i1,j1]*fa)*fb
def _gn(X,Y,f,sd=0.):
    """render script"""
    o=0.
    for k,(a,w) in enumerate(((.61,.45),(1.93,.33),(2.77,.22))):c,z=math.cos(a)*f*1.83**k,math.sin(a)*f*1.83**k;o=o+w*_vn(X*c+Y*z+sd+k*31,Y*c-X*z+k*17)
    return np.clip((o-.5)*1.45+.5,0,1)
class Cv:
    def __init__(s,px,seed,x0=0.,y0=0.,w=W,h=H):
        s.k=px/w;s.w=int(px);s.h=int(round(h*s.k));s.x0,s.y0=x0,y0;s.W0,s.H0=w,h;s.rs=np.random.RandomState(seed)
        s.c=np.ones((s.h,s.w,3),F32);s.z=np.zeros((s.h,s.w),F32);s.d=np.zeros((s.h,s.w),F32);s.X=(x0+(np.arange(s.w,dtype=F32)+.5)/s.k)[None];s.Y=(y0+(np.arange(s.h,dtype=F32)+.5)/s.k)[:,None]
    def n(s,cell,seed=None,ay=None):
        """render script"""
        rs=np.random.RandomState(seed) if seed is not None else s.rs;ay=ay or cell;gx,gy=int(W/cell)+5,int(H/ay)+5;R=rs.rand(gy,gx).astype(F32)
        def B(c,step,n):
            t=c/step+1;i=np.clip(np.floor(t).astype(int),0,n-4);f=(t-i).astype(F32);return i,((1-f)**3/6,(3*f**3-6*f*f+4)/6,(-3*f**3+3*f*f+3*f+1)/6,f**3/6)
        iy,wy=B(s.Y[:,0],ay,gy);ix,wx=B(s.X[0],cell,gx);r=sum(R[iy+k]*wy[k][:,None] for k in range(4));o=np.zeros((s.h,s.w),F32)
        for k in range(4):q=r[:,ix+k];q*=wx[k];o+=q
        o-=.5;o*=1.7;o+=.5;return np.clip(o,0,1,out=o)
    def fb(s,cell,o=3,seed=None):
        a=0;t=0
        for k in range(o):
            if cell/2**k<1/s.k and k:break
            a=a+s.n(cell/2**k,None if seed is None else seed+k)*.55**k;t+=.55**k
        return a/t
    def mul(s,m,col):
        m=np.clip(m,0,1)[...,None];s.c*=1-m+m*np.array(col,F32)
    def poly(s,V,E,x,y,col,al=1.,grain=.25,rot=0.):
        """render script"""
        if rot:V=V@np.array(((math.cos(rot),math.sin(rot)),(-math.sin(rot),math.cos(rot))),F32)
        q=5;P=np.stack([(V[:,0]+x-s.x0)*s.k,(y-V[:,1]-s.y0)*s.k*q],1);lo=np.floor(P.min(0)).astype(int);hi=np.ceil(P.max(0)).astype(int)
        r0=max(0,lo[1]//q);r1=min(s.h,hi[1]//q+1);c0=max(0,lo[0]-1);c1=min(s.w,hi[0]+2)
        if r1<=r0 or c1<=c0:return
        A=np.zeros(((r1-r0)*q,c1-c0+2),F32)
        for a,b in zip(P[E[:,0]],P[E[:,1]]):
            sg=1.
            if a[1]>b[1]:a,b,sg=b,a,-1.
            j=np.arange(max(math.ceil(a[1]-.5),r0*q),min(math.ceil(b[1]-.5),r1*q))
            if not len(j):continue
            X=np.clip(a[0]+(b[0]-a[0])*(j+.5-a[1])/(b[1]-a[1])-c0,0,c1-c0);i=X.astype(int);f=X-i;np.add.at(A,(j-r0*q,i),sg*(1-f));np.add.at(A,(j-r0*q,i+1),sg*f)
        m=np.clip(np.abs(np.cumsum(A,1)),0,1)[:,:c1-c0].reshape(r1-r0,q,-1).mean(1);X,Y=s.X[:,c0:c1],s.Y[r0:r1];m=m*(1-(grain if s.k>6000 else grain*.3)*_gn(X,Y,5200)**2)*(.93+.14*_vn(X*60,Y*60));m=np.clip(m*al,0,1)[...,None];s.c[r0:r1,c0:c1]*=1-m+m*np.array(col,F32)
    def rule(s,x0,x1,y,t,col,al=1.):
        m=np.clip((t/2-np.abs(s.Y-y))*s.k+.5,0,1)*min(1,t*s.k+.15) if t*s.k<1 else np.clip((t/2-np.abs(s.Y-y))*s.k+.5,0,1);j=np.where(m[:,0]>0)[0]
        if not len(j):return
        a,b=j[0],j[-1]+1;g=m[a:b]*((s.X>x0)&(s.X<x1))*(.86+.22*_vn(s.X*420,s.Y[a:b]*420))*al;s.c[a:b]*=1-np.clip(g,0,1)[...,None]*(1-np.array(col,F32))
    def stroke(s,P,sp,tool,col,al=1.,width=None,seed=0):
        """render script"""
        if s.k>3000 and len(P)>4:
            Q=np.concatenate([2*P[:1]-P[1:2],P,2*P[-1:]-P[-2:-1]]);a_,b_,c_,d_=Q[:-3],Q[1:-2],Q[2:-1],Q[3:];o=np.stack([.5*(2*b_+(c_-a_)*t+(2*a_-5*b_+4*c_-d_)*t*t+(3*b_-a_-3*c_+d_)*t**3) for t in(0,1/3,2/3)],1).reshape(-1,2);sp=np.interp(np.arange(len(o)+1)/3,np.arange(len(P)),sp);P=np.concatenate([o,P[-1:]])
        big_=s.k>3000;w0,dep=TOOL[tool];w0=width or w0;n=len(P);sp=np.asarray(sp,float);rs=np.random.RandomState(seed);S_=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))] if n>1 else np.zeros(1)
        lift=S_[-1]-S_;fast=sp[-6 if s.k<3000 else -18:].mean() if n>6 else 0
        r={'bic':.88+.26*(1-sp),'gel':.86+.34*(1-sp),'felt':.82+.40*(1-sp),'sharp':(.80+.42*(1-sp))*(.90+.22*_vn(S_/w0*.22+seed,S_*0+3)),'mark':(.90+.20*(1-sp))*(.92+.17*_vn(S_/w0*.3+seed,S_*0+5)),'pencil':.80+.35*(1-sp),'carp':.80+.3*(1-sp),'wax':.80+.32*(1-sp)}.get(tool,np.ones(n))*w0/2*(1+.05*np.sin(S_/w0*.35+seed))
        if n>8:e0,e1={'bic':(.74,3.),'mark':(.88,1.),'sharp':(.72,2.),'gel':(.66,4.),'felt':(.55,5.)}.get(tool,(.7,3.));r=r*np.clip(e0+lift/(w0*(1.+e1*fast)),0,1)*np.clip(.82+S_/(w0*1.2),0,1)
        if tool in('sharp','mark','felt') and n>8:r=r*(1+(.20 if tool!='mark' else .07)*(np.exp(-(S_/(w0*.8))**2)*rs.uniform(.2,1.3)+np.exp(-(lift/(w0*.7))**2)*rs.uniform(-.6,1.2)*(1-.6*fast)))
        if n==1:P=np.repeat(P,2,0)+np.array([[0,0],[w0*.25,w0*.2]]);r=np.repeat(r,2)*1.22;S_=np.array([0,w0*.3]);sp=np.repeat(sp,2);n=2
        pm=.5/s.k;thin=np.clip((r.max()/pm)**.5,.72,1);r=np.maximum(r,pm*1.35);xp=.0009 if big_ and tool in('felt','sharp','mark') else 0.;pad=r.max()*1.35+2.5/s.k+xp
        c0=max(0,int((P[:,0].min()-pad-s.x0)*s.k));c1=min(s.w,int((P[:,0].max()+pad-s.x0)*s.k)+2);r0=max(0,int((P[:,1].min()-pad-s.y0)*s.k));r1=min(s.h,int((P[:,1].max()+pad-s.y0)*s.k)+2)
        if c1<=c0 or r1<=r0:return
        D=np.full((r1-r0,c1-c0),9.,F32);LA=np.zeros_like(D);AR=np.zeros_like(D);SP=np.zeros_like(D);RR=np.full_like(D,r[0])
        ch=np.array(( .78,-.62))
        for i in range(n-1):
            a,b=P[i],P[i+1];ra,rb=r[i],r[i+1];p=max(ra,rb)*1.35+2/s.k+xp;d=b-a;L=(d**2).sum()+1e-14
            if tool=='mark':t_=d/math.sqrt(L);k_=.50+.62*abs(t_[0]*ch[1]-t_[1]*ch[0]);ra*=k_;rb*=k_
            i0=max(c0,int((min(a[0],b[0])-p-s.x0)*s.k));i1=min(c1,int((max(a[0],b[0])+p-s.x0)*s.k)+2);j0=max(r0,int((min(a[1],b[1])-p-s.y0)*s.k));j1=min(r1,int((max(a[1],b[1])+p-s.y0)*s.k)+2)
            if i1<=i0 or j1<=j0:continue
            dx=s.X[0,i0:i1][None]-a[0];dy=s.Y[j0:j1]-a[1];u=np.clip((dx*d[0]+dy*d[1])/L,0,1);ex=dx-u*d[0];ey=dy-u*d[1];rr=ra+(rb-ra)*u;dist=np.sqrt(ex*ex+ey*ey);q=dist/rr
            sl=(slice(j0-r0,j1-r0),slice(i0-c0,i1-c0));m=q<D[sl]
            for A,v in((D,q),(LA,np.sign(ex*d[1]-ey*d[0])*q),(AR,S_[i]+u*math.sqrt(L)),(SP,sp[i]+(sp[i+1]-sp[i])*u),(RR,rr)):A[sl][m]=v[m] if v.shape==m.shape else np.broadcast_to(v,m.shape)[m]
        X,Y=s.X[:,c0:c1],s.Y[r0:r1];big=s.k>3000;gr=_gn(X,Y*.8,7500,seed) if big else _gn(X,Y,2600);gr2=_gn(X,Y,1900,seed+5);u=AR/w0
        if tool in('gel','felt','sharp','mark'):
            fz=_vn(X*5200+Y*900,Y*1500-X*700+seed);D=D+(.5-fz)*min(.42,.00046/w0*(1+.9*(1-SP).mean()))*(1 if big else .7)+(gr2-.5)*min(.22,.00030/w0)+((gr-.5)*min(.16,.00016/w0) if big else 0)
        edge=np.clip((1-D)*RR*s.k+.5,0,1);inside=D<1
        if tool=='bic':
            st=_vn(LA*3.2+40+seed,u*.05)*.6+_vn(LA*8+90,u*.12+seed)*.4;dn=.74+.26*np.abs(LA)**2+.42*(st-.5)+.22*(1-SP);dn-=np.clip((gr-.45)*1.5,0,1)*(.25+.45*SP);sk=_vn(u*.045+seed*3.7,np.full_like(u,seed*.7)+LA*.6);dn*=1-.92*_ss(sk,.80-.10*SP,.90)*_ss(SP,.35,.8);dn*=1-.75*np.clip(1-AR/(w0*3.5),0,1)*(gr2>.42)
        elif tool=='gel':dn=.86+.14*np.abs(LA)**3+.10*(1-SP)-.10*gr2
        elif tool=='felt':dn=.84+.14*np.abs(LA)**3+.16*(1-SP)-.22*gr*SP-.08*gr2
        elif tool=='sharp':dry=_ss(_vn(LA*6+seed,u*.045)*.65+_vn(LA*15+seed*2,u*.09)*.35+.22*(gr-.5),.50,.70)*_ss(SP,.62,.92)*_ss(AR/(S_[-1]+1e-9),.12,.55);dn=.93+.09*(1-SP)-.10*gr2*SP-.80*dry+.05*np.abs(LA)**3
        elif tool=='mark':dn=.955+.05*np.abs(LA)**4+.12*(1-SP)-.05*gr2-.88*_ss(_vn(LA*7+seed,u*.10)*.6+_vn(LA*19+seed,u*.16)*.4+.2*(gr-.5),.50,.72)*_ss(SP,.62,.92)*_ss(AR/(S_[-1]+1e-9),.35,.95)
        elif tool in('pencil','carp','wax'):
            g=gr*.6+gr2*.4 if big else gr;k_=.50 if tool=='wax' else .47;dn=_ss(g,k_-.02-.34*(1-SP)-.10*(1-np.abs(LA)),k_+.34-.28*(1-SP))*(.88 if tool!='pencil' else .80)*(1-.35*np.abs(LA)**3)+.10
        elif tool=='carbon':dn=(.72*np.exp(-D*D*1.4))*(.45+.8*gr2)*_ss(_vn(u*.08+seed,LA*0+seed),.02,.40);edge=(D<1.9).astype(F32)
        elif tool=='rust':dn=(.30+.60*np.abs(LA)**2)*_ss(_vn(X*420+seed,Y*420),.25,.75)*(.35+.6*gr2)+.30*np.exp(-np.clip(D-1,0,9)*1.6)*_vn(X*300,Y*300+9);edge=np.where(D<4,1,0)
        if tool in('felt','sharp','mark') and big:ha=np.exp(-np.clip(D-1,0,9)*RR/(.00010+.00016*fz))*(D>=1)*.62*(.25+gr);edge=np.maximum(edge,ha)
        dn=np.clip(dn*(1 if big or tool in('carbon','rust') else 1.22)*edge*thin*al,0,.985)
        if tool in('bic','gel') and big and n>8:
            for q in [j for j in range(8,n-8) if sp[j]<.42 and sp[j]<=sp[j-4:j].min() and sp[j]<=sp[j+1:j+5].min()][:9]+[n-6]:
                if rs.rand()<.6:e=np.exp(-(((X-P[q,0]-rs.randn()*w0*.10)**2+(Y-P[q,1]-rs.randn()*w0*.10)**2)/(w0*(.26+.22*rs.rand()))**2))*(.6+.9*gr2);dn=np.maximum(dn,np.clip(e*1.35,0,.985)*(D<1.12))
        s.c[r0:r1,c0:c1]*=1-dn[...,None]*(1-np.array(col,F32));s.d[r0:r1,c0:c1]=np.maximum(s.d[r0:r1,c0:c1],dn)
        if dep:s.z[r0:r1,c0:c1]-=dep*np.exp(-(D*.95)**2*1.3)*(1.15-.5*SP)*np.clip(1.6-D*.5,0,1)*(D<4)

    def dist(s,x,y,sx=1.,sy=1.,rot=0.):
        c,z=math.cos(rot),math.sin(rot);a,b=s.X-x,s.Y-y;return (a*c+b*z)/sx,(-a*z+b*c)/sy
    def tide(s,x,y,r,col,al,wet=None,k=.7,ay=1.):
        """render script"""
        a,b=s.dist(x,y,1,ay);d=np.sqrt(a*a+b*b)+(s.fb(min(.030,r*1.1),4)-.5)*r*k;e=np.zeros_like(d);o=1.
        for f in(1.,.80,.55):e=np.maximum(e,o*np.exp(-np.abs(d-r*f)/(.0009 if d.size else 1))*(d<r*f+.0004)+o*.35*np.exp(-np.clip(r*f-d,0,9)/.006)*(d<r*f));o*=.5
        s.mul((e*(.5+.6*s.n(.004))+.16*_ss(r-d,0,.003)*s.fb(.012))*al,col);s.z+=_ss(r-d,-.004,.02)*(s.fb(.022,2)-.5)*.0011;return _ss(r-d,-.001,.0025)
    def finger(s,x,y,rot,col,al,r=.0085):
        a,b=s.dist(x,y,1,1.32,rot);g=a*a+b*b
        if g.min()>r*r*1.2:return
        j=np.where(g.min(1)<r*r*1.3)[0];i=np.where(g.min(0)<r*r*1.3)[0];sl=(slice(j[0],j[-1]+1),slice(i[0],i[-1]+1));a,b=(np.broadcast_to(v,g.shape)[sl] for v in(a,b));X,Y=s.X[:,sl[1]],s.Y[sl[0]]
        q=np.where(b<0,np.sqrt(a*a+b*b*.75),np.abs(a+b*.22)*(1+.0*b));q=np.sqrt(q*q+1e-8)+(_vn(X*260,Y*260)-.5)*.0021+(_vn(X*900+5,Y*900)-.5)*.0003;rg=.5+.5*np.cos(q/.00047*6.283);rg=_ss(rg+(_vn(X*2100,Y*2100)-.5)*.75,.30,.72)
        if s.k<5000:rg=rg*0+.42
        m=_ss(r-np.sqrt(a*a+b*b)+(_vn(X*210+7,Y*210)-.5)*.0032,0,.0022)*(.25+.85*_vn(X*190+3,Y*210));t=np.clip(m*rg*al,0,1)[...,None];s.c[sl]*=1-t*(1-np.array(col,F32))
    def blur(s,a,m):
        n=max(0,int(m*s.k))
        if n<1:return a
        for ax in(0,1):
            for _ in range(2):q=np.pad(a,[(n+1,n) if k==ax else (0,0) for k in range(a.ndim)],'edge');q=np.cumsum(q,ax,dtype=np.float64);N=a.shape[ax];a=((q.take(range(2*n+1,2*n+1+N),ax)-q.take(range(0,N),ax))/(2*n+1)).astype(F32)
        return a
_GL={}
def _glyphs(t,fn,size):
    k=(t,fn)
    if k not in _GL:
        cu=bpy.data.curves.new('_t','FONT');cu.body=t;cu.font=T.font(fn);cu.size=1;cu.resolution_u=8
        o=bpy.data.objects.new('_t',cu);bpy.context.scene.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        V=np.empty(len(me.vertices)*3,F32);me.vertices.foreach_get('co',V);D=set()
        for f in me.polygons:v=f.vertices[:];D.update(zip(v,v[1:]+v[:1]))
        o_=[(a,b) for a,b in D if (b,a) not in D];bpy.data.objects.remove(o);bpy.data.curves.remove(cu);bpy.data.meshes.remove(me);V=V.reshape(-1,3)[:,:2]
        _GL[k]=(V,np.array(o_,int))
    V,E=_GL[k];return V*size,E
MX=.0165;LINES=[.0885+.0195*k for k in range(8)];PR=(.055,.062,.085)
def printed(c):
    """render script"""
    B,R_='NotoSansSC-Bold.otf','NotoSansSC-Regular.otf'
    def t(s,f,z,x,y,al=.93,right=False):
        V,E=_glyphs(s,f,z);c.poly(V,E,x-(V[:,0].max() if right else 0),y,PR,al)
    t('WITNESS STATEMENT',B,.0098,MX,.0235);t('No.',B,.0066,.1485,.0232);c.rule(MX,W-MX,.0288,.0011,PR,.92);c.rule(MX,W-MX,.0304,.00035,PR,.85)
    t('Time',B,.0055,MX,.0465,.97);c.rule(MX+.013,.082,.0472,.0003,PR,.7);t('Location',B,.0055,.087,.0465,.97);c.rule(.112,W-MX,.0472,.0003,PR,.7);t('What did you see?',B,.0088,MX,.0665,.97)
    for y in LINES:c.rule(MX,W-MX,y,.00028,(.22,.33,.47),.72)
    t('Signature',B,.0055,MX,.2525,.97);c.rule(MX+.0275,.140,.2532,.0003,PR,.75);t('PRESS HARD. 2 COPIES.',R_,.0034,W-MX,.2650,.75,True)
def put_word(c,h,tool=None,col=None,al=1.,dx=0.,dy=0.,sig=True):
    """render script"""
    hd=HANDS[h];_,tl,co,cap,sl,sx,loose,trem,odd,rot,q=hd;tool,co=tool or tl,col or co;cap/=1000;rs=np.random.RandomState(4000+h*7);J=[0]
    def go(R,a=al,t=tool,cc=co,w=None):
        for P,sp in R:J[0]+=1;c.stroke(P+np.array((dx,dy)),sp,t,cc,a,w,seed=h*31+J[0])
    def wd(cap,cx,y,left=None,rot=rot):
        st=rs.get_state();_,ln=word(hd,rs,0,0,cap,rot);k=min(1.,(W-2*MX-.012)/ln);rs.set_state(st);cap*=k;x=left if left is not None else max(.007+.004*rs.rand(),cx-ln*k/2-sl*cap*.3);return word(hd,rs,x,y,cap,rot)[0]
    main=None
    if 'L' in q:R=wd(cap,0,LINES[0 if cap<.018 else 1]-.0012+rs.randn()*.0008,left=MX+.004+rs.rand()*.012,rot=rot*.4)
    elif 'P' in q:
        y=LINES[2];cx=.092
        for yy in(y,y-cap/1000 if cap>1 else y-cap):go([(np.array([(MX,yy+.0004),(.1,yy-.0003),(W*.7,yy)]),np.full(3,.6))],.35,'pencil',(.3,.3,.3),.0004)
        R=wd(cap,cx,y,rot=0)
    elif 'X' in q:
        A=wd(cap*.78,.085,LINES[2]-.002+rs.randn()*.002,rot=rot*1.3);go(A);P=np.concatenate([p for p,_ in A]);a,b=P.min(0),P.max(0);m=(a+b)/2;hh=b[1]-a[1];z=[]
        for k in range(5 if h%2 else 3):z.append((b[0]+.006 if k%2 else a[0]-.006,m[1]+hh*(.18-.16*k/2)+rs.randn()*.003+(.0 if k%2 else .004)))
        q_=_curve((np.array(z)-a)/cap,.03)*cap+a;go([(q_,np.full(len(q_),.55))]);R=wd(cap,.112,LINES[5]+.004)
    elif 'D' in q:R=wd(cap,.10,.185,rot=.24+rot)
    else:
        k=rs.uniform(.62,1.18)
        if h%7==6 and 'O' not in q:cap*=rs.uniform(.36,.52);R=wd(cap,(.160,.050,.165)[h%3],(.232,.226,.108)[h%3]+rs.uniform(-.006,.006),rot=rot+rs.uniform(-.10,.16))
        else:cap*=k;R=wd(cap,.104+rs.uniform(-.034,.034),(.158 if cap>.035 else LINES[2]-.001)+rs.uniform(-.024,.040)*(cap>.035),rot=rot+rs.uniform(-.06,.09)*(h%3==0))
    if 'O' in q:
        k=max(range(len(R)),key=lambda j:R[j][0][-1,0]*(len(R[j][0])>5));P,sp=R[k];e=P[-1];v=np.array((W+.02-e[0],-.012-.02*rs.rand()));u=np.linspace(0,1,26)[1:,None];R[k]=(np.concatenate([P,e+v*u+np.array((0,.010))*np.sin(u*3.1)]),np.r_[sp[:-3],np.linspace(sp[-4],.95,28)])
    go(R)
    if 'R' in q:go([(P+rs.randn(2)*TOOL[tool][0]*.55+np.stack([_vn(P[:,0]*70,P[:,1]*70)-.5,_vn(P[:,1]*70,P[:,0]*70)-.5],1)*TOOL[tool][0]*1.6,sp) for P,sp in R])
    P=np.concatenate([p for p,_ in R]);lo,hi=P.min(0),P.max(0)
    if 'U' in q:y=hi[1]+.007;q_=_curve([(0,0),(.4,.03+.02*rs.randn()),(1,.0+.05*rs.rand())],.02)*(min(hi[0],W-.01)-lo[0])*np.array((1,-1))+(lo[0],y);go([(q_,np.full(len(q_),.6))])
    if 'B' in q:
        a=np.linspace(0,22,130);q_=np.stack([.183+a*.0003+.0042*np.cos(a),.079+.0058*np.sin(a)*(1-a*.012)],1);go([(q_[:45],np.full(45,.98))],al*.35);go([(q_[45:],np.full(85,.6))])
    if sig and al==1.:
        m=144+(h*23)%56;f=lambda t,z,x,y,a:c.poly(*_glyphs(t,'NotoSansSC-Bold.otf',z),x,y,(.10,.07,.36),a,.85,ro);ro=rs.uniform(-.05,.07);x,y=MX+.0145+rs.uniform(-.003,.004),.0462+rs.uniform(-.0022,.0015);k=rs.uniform(.68,.95);f(f'12/31/2026  {m//60}:{m%60:02d} AM',.0057,x,y,k)
        if h%9==4:f(f'12/31/2026  {m//60}:{m%60:02d} AM',.0057,x+.0006,y-.0005,k*.45)
    if sig and h%7!=3 and al==1.:
        st={'mark':'bic','carp':'pencil','wax':'bic','sharp':'sharp'}.get(tool,tool);P,sp=scrawl(rs,MX+.033,.2515,.050+.03*rs.rand(),.010+.006*rs.rand());c.stroke(P,sp,st,co if st==tool else BL,1.,.0011 if st=='sharp' else None,seed=h)
    return lo,np.minimum(hi,(W,H))

def ghost(c,h,al=.8):put_word(c,h,'carbon',(.10,.17,.62),al,.004,-.0125,False)

WHITE,CREAM,YEL,PINK=(.79,.785,.745),(.76,.735,.64),(.80,.655,.235),(.80,.47,.45)
SH=['flat','fold4','crumple','cockle','cockle','soak','curl','flat','dog','flat','cockle','roll','fold2','curl','cockle','dog']
def paper(j,c,hero=False,nail=False,ice=False,wetall=False):
    """render script"""
    c.rs=np.random.RandomState(700+j);rs=c.rs;base=(WHITE,WHITE,CREAM,WHITE,WHITE,CREAM,WHITE,YEL,WHITE,CREAM,YEL,PINK,WHITE,WHITE,WHITE,CREAM)[j];c.c*=np.array(base,F32)
    wet=np.zeros((c.h,c.w),F32);al=np.ones((c.h,c.w),F32);DIRT=(.36,.31,.24);BLOOD=(.50,.17,.12);WATER=(.62,.56,.43)
    c.c*=(1-.10*(c.fb(.05,4)-.35)-.05*(c.fb(.0011,2)-.5))[...,None]
    ed=np.minimum(np.minimum(c.X,W-c.X),np.minimum(c.Y,H-c.Y));c.mul(np.exp(-ed/.006)*(.10+.42*c.fb(.018,3)),DIRT)
    c.mul(_ss(c.fb(.028,4),.60,.82)*.26,DIRT);c.mul(_ss(c.fb(.0009,2),.80,.92)*_ss(c.n(.03),.62,.95)*.40,(.25,.2,.15))
    def crease(x0,y0,x1,y1,s=1,d=.00030,dirt=.60):
        L=math.hypot(x1-x0,y1-y0);nx,ny=-(y1-y0)/L,(x1-x0)/L;t=(c.X-x0)*nx+(c.Y-y0)*ny+(c.n(.012)-.5)*.0012;c.z+=s*d*np.exp(-np.abs(t)/.0011);u=((c.X-x0)*(x1-x0)+(c.Y-y0)*(y1-y0))/L;g=(u>0)&(u<L);c.mul(np.exp(-(t/.00035)**2)*g*dirt*(.25+c.n(.004)),DIRT);c.mul(np.exp(-np.abs(t)/.0016)*g*dirt*.3*c.n(.01),DIRT)
    if j in(1,12):crease(0,H*.497,W,H*.503,1,.0004)
    if j==1:crease(W*.503,0,W*.497,H,-1,.0004)
    if j in(2,9,11,15):
        for _ in range(26 if j==2 else 8):
            x,y,a,l=rs.rand()*W,rs.rand()*H,rs.rand()*6.28,.02+.09*rs.rand();crease(x,y,x+l*math.cos(a),y+l*math.sin(a),rs.choice((-1,1)),.00022 if j==2 else .00015,.30)
    if j==2:c.z+=(np.abs(c.fb(.035,3)-.5)+np.abs(c.fb(.022,2)-.5))*.0035
    if j==3:
        for x,y,r,a0 in((.150,.205,.0365,.4),(.1535,.2095,.0362,2.6)):
            a,b=c.dist(x,y);d=np.sqrt(a*a+b*b);th=np.arctan2(b,a);m=(np.exp(-((d-r)/.0007)**2)*.8+np.exp(-((d-r+.0016)/.0016)**2)*.35)*_ss(np.cos(th-a0)+(c.n(.012)-.5)*1.4,-.75,.25);c.mul(m*(.4+.7*c.n(.003)),(.42,.27,.14))
        c.tide(.175,.150,.008,(.5,.36,.2),.6)
    if j in(4,10,14,5):c.tide(*{4:(.180,.262,.066,BLOOD,.80),10:(.03,.18,.040,WATER,.8),14:(.19,.05,.055,WATER,.8),5:(.10,.30,.12,WATER,.9)}[j])
    if j==4:c.tide(.03,.275,.034,BLOOD,.85);c.tide(.190,.035,.012,BLOOD,.7)
    if j==5:wet=np.maximum(wet,_ss(c.Y+(c.fb(.05,4)-.5)*.07,.165,.172))
    if j in(10,14,4):
        for _ in range(34 if j!=4 else 16):
            x,y,r=rs.rand()*W,rs.rand()*H,.0006+.0035*rs.rand()**3;a,b=c.dist(x,y,1,1+.5*rs.rand(),rs.rand()*3);d=np.sqrt(a*a+b*b);c.mul((_ss(r-d,0,.0004)*.25+np.exp(-((d-r)/.00028)**2)*.7),BLOOD if j==4 else WATER)
    if j in(6,13,15,8):
        n=0
        for x,y,a in((.188,.232,-.6),(.196,.215,-.7),(.021,.150,.5),(.170,.262,-.2),(.018,.170,.45)):
            if j==6:a_,b_=c.dist(x,y,1,1.4,a);o_=_ss(.011-np.sqrt(a_*a_+b_*b_)+(c.fb(.009,3)-.5)*.010,0,.004);wet=np.maximum(wet,o_*.55);c.mul(o_*.35,(.75,.66,.42))
            c.finger(x,y,a,(.10,.12,.24) if j==13 else (.20,.15,.11),(.95,.6,.8,.5,.7)[n]);n+=1
    if j==13:c.mul(_ss(c.n(.05,ay=.012),.62,.9)*.22,(.2,.28,.62))
    if j in(7,13):ghost(c,(j*5+4)%48,.85 if j==7 else .5)
    if j in(8,11):
        x,y=.052,-.004;q=np.array([(0,.022),(0,.0335),(.0021,.0365),(.0045,.0365),(.0066,.0335),(.0066,.008),(.0048,.0052),(.0018,.0052),(0,.008),(.0,.012),(.0,.018)]);z=_curve(q/.03,.02,.03)*.03+(x,y);c.stroke(z,np.zeros(len(z)),'rust',(.42,.145,.045),.95,.00105,seed=j);q=np.array([(.0012,.030),(.0012,.0105),(.0033,.0082),(.0054,.0105),(.0054,.026)]);z=_curve(q/.03,.02,.03)*.03+(x,y);c.stroke(z,np.zeros(len(z)),'rust',(.42,.145,.045),.8,.00105,seed=j+1);a,b=c.dist(x+.0033,.017,1,2.6);c.mul(np.exp(-(a*a+b*b)/.0075**2)*.42*c.fb(.006,3),(.62,.33,.14))
    if j==9:
        a,b=c.dist(.128,.165,1,1,.35);bw=.043+.008*np.cos(b*34);m=(np.abs(a)<bw)*(np.abs(b)<.135)*1.;t=(b+np.abs(a)*.55)/.0135;t=t-np.floor(t);m=m*_ss(np.abs(t-.5),.13,.19)*(np.abs(np.abs(a)-.021)>.0016);m=c.blur(m.astype(F32),.0007)*_ss(c.fb(.024,4),.34,.62);c.mul(m*.68,(.40,.37,.32));c.z+=m*.00006
    if j==8:
        t=(c.X-W)*.82-(c.Y)*.55+.045+(c.fb(.012,5)-.5)*.013;al*=_ss(-t,0,.00025);c.c+=((_ss(t,-.0022,-.0004)*al*.6)*(.4+.6*c.n(.0012)))[...,None]*(np.array((.92,.91,.88),F32)-c.c)
    if j==12:
        for y in(.0035,):a=np.abs(((c.X/.0052)%1)-.5);al*=1-(c.Y<.0011+.0009*c.n(.0012))*(a<.33)
    if nail:
        a,b=c.dist(W/2,.011);d=np.sqrt(a*a+b*b);al*=1-(d<.0016+.0006*c.n(.002));c.mul(np.exp(-np.clip(d-.002,0,1)/.0032)*(.35+.6*c.n(.003)),(.50,.21,.08));c.mul(np.exp(-(a/.0016)**2)*np.exp(-np.clip(b,0,1)/.016)*(b>0)*.5*c.n(.003),(.5,.22,.09))
    if ice:e=c.Y+(c.fb(.03,4)-.5)*.045;wet=np.maximum(wet,_ss(e,H-.082,H-.074));c.mul(np.exp(-np.abs(e-(H-.080))/.0014)*.25,WATER)
    if wetall:wet=np.maximum(wet,1-.55*_ss(c.fb(.05,4),.60,.80));c.z+=(np.abs(c.fb(.03,2)-.5)<.02)*0+np.exp(-np.abs(c.fb(.045,2)-.5)/.012)*.0007
    c.z+=(c.fb(.00050,2)-.5)*.000013+(c.n(.00035,ay=.0011)-.5)*.000007+(c.n(.0011,ay=.00035)-.5)*.000007+(c.fb(.006,2)-.5)*.00004;return wet,al
def _slope(c,extra=None,k=1.):
    z=c.z+(0 if extra is None else extra);gy,gx=np.gradient(z,1/c.k);return -gx*k,gy*k
def _img(name,rgb,a=None,data=False):
    h,w=rgb.shape[:2];im=bpy.data.images.new(name,w,h,alpha=True,is_data=data);p=np.ones((h,w,4),F32);v=np.clip(rgb,0,1)
    p[...,:3]=v if data else np.where(v<.0031308,v*12.92,1.055*np.maximum(v,1e-6)**(1/2.4)-.055)
    if a is not None:p[...,3]=a
    p=p[::-1].copy();im.alpha_mode='CHANNEL_PACKED';im.pixels.foreach_set(p.ravel());im.update();return im
def _nrm(gx,gy):n=1/np.sqrt(gx*gx+gy*gy+1);return np.stack([gx*n*.5+.5,gy*n*.5+.5,n*.5+.5],-1)

def _numbers():
    """render script"""
    im=bpy.data.images.get('TXT记录单_编号')
    if im:return im
    g=[]
    for d in '0123456789-':
        c=Cv(48,1,0,0,.0048,.0088);V,E=_glyphs(d,'NotoSansSC-Bold.otf',.0088);c.poly(V,E,.0024-(V[:,0].max()+V[:,0].min())/2,.0078,(.60,.035,.045),.95,.5);g.append(c.c)
    h,w=g[0].shape[:2];r=np.random.RandomState(3);A=np.ones((64*h,16*w*7,3),F32)
    for k in range(1024):
        for q,ch in enumerate(f'26-{(k*389+417)%1024+1:04d}'):A[(k//16)*h:(k//16+1)*h,((k%16)*7+q)*w:((k%16)*7+q+1)*w]=np.roll(g['0123456789-'.index(ch)],int(r.randint(-3,4)),0)
    return _img('TXT记录单_编号',A)
def _mat(name,pr,ink,pap,nor,pn=None,hero=False,back=False,layer=False,two=False):
    """render script"""
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF'];out=[x for x in N if x.type=='OUTPUT_MATERIAL'][0]
    def nd(t,**k):
        n=N.new(t);[setattr(n,a,v) for a,v in k.items()];return n
    def lk(a,n,i):L.new(a,n.inputs[i])
    def M(op,*a,clamp=False):
        n=nd('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate(a):
            if hasattr(v,'links'):lk(v,n,i)
            else:n.inputs[i].default_value=v
        return n.outputs[0]
    def mix(f,a,c,bt='MIX'):
        n=nd('ShaderNodeMix',data_type='RGBA',blend_type=bt)
        for i,v in((0,f),(6,a),(7,c)):
            if hasattr(v,'links'):lk(v,n,i)
            else:n.inputs[i].default_value=v
        return n.outputs[2]
    def uv(n):return nd('ShaderNodeUVMap',uv_map=n).outputs[0]
    def tex(im,u,ext='EXTEND'):n=nd('ShaderNodeTexImage',image=im,extension=ext);lk(uv(u) if isinstance(u,str) else u,n,0);return n
    P=tex(pap,'纸');I_=tex(ink,'字');R=tex(pr,'页');Q=tex(nor,'纸');K=tex(_numbers(),'号','CLIP');ic=I_.outputs[0];ia=I_.outputs[1];npat=None
    if pn:
        mp=nd('ShaderNodeMapping');lk(uv('页'),mp,0);x0,y0,w,h=pn[2:];mp.inputs['Scale'].default_value=(W/w,H/h,1);mp.inputs['Location'].default_value=(-x0/w,-(H-y0-h)/h,0);t=tex(pn[0],mp.outputs[0]);tn=tex(pn[1],mp.outputs[0])
        s=nd('ShaderNodeSeparateXYZ');lk(mp.outputs[0],s,0);f=[M('SUBTRACT',.5,M('ABSOLUTE',M('SUBTRACT',s.outputs[k],.5))) for k in(0,1)];f=M('MULTIPLY',M('MINIMUM',f[0],f[1]),60.,clamp=True);both=mix(1.,ic,R.outputs[0],'MULTIPLY');ic=mix(f,both,t.outputs[0]);ia=M('ADD',M('MULTIPLY',ia,M('SUBTRACT',1.,f)),M('MULTIPLY',t.outputs[1],f));npat=(tn,f)
    else:ic=mix(1.,ic,R.outputs[0],'MULTIPLY')
    sq=nd('ShaderNodeSeparateXYZ');lk(uv('页'),sq,0);kc=mix(M('MULTIPLY',M('COMPARE',sq.outputs[0],(.159+.0168)/W,.0167/W),M('COMPARE',sq.outputs[1],1-(.0156+.0044)/H,.0043/H)),(1,1,1,1),K.outputs[0]);ic=mix(1.,ic,kc,'MULTIPLY');wet=Q.outputs[1]
    pc=P.outputs[0];oi=nd('ShaderNodeAttribute',attribute_name='深浅');hs=nd('ShaderNodeHueSaturation');lk(pc,hs,'Color');lk(M('ADD',.92,M('MULTIPLY',oi.outputs['Fac'],.13)),hs,'Value');pc=hs.outputs[0]
    pc=mix(wet,pc,mix(1.,pc,(.70,.69,.66,1),'MULTIPLY'));front=mix(1.,pc,ic,'MULTIPLY');thru=mix(.16,(1,1,1,1),ic);thru=mix(wet,thru,mix(.5,(1,1,1,1),ic));bk=mix(1.,pc,thru,'MULTIPLY')
    geo=nd('ShaderNodeNewGeometry')
    refl=bk if back else (front if layer else mix(geo.outputs['Backfacing'],front,bk))
    if layer and back:tr_c=pc
    else:tr_c=mix(1.,front,(1.0,.94,.82,1),'MULTIPLY')
    lk(refl,b,'Base Color');ro=M('SUBTRACT',M('SUBTRACT',.78,M('MULTIPLY',wet,.60)),M('MULTIPLY',0. if back else ia,.34),clamp=True)
    if not back:lk(ro,b,'Roughness')
    else:lk(M('SUBTRACT',.80,M('MULTIPLY',wet,.55)),b,'Roughness')
    b.inputs['Specular IOR Level'].default_value=.42
    nm=nd('ShaderNodeNormalMap',uv_map='页');lk(Q.outputs[0],nm,1);nm.inputs[0].default_value=1. if not back else .6;no=nm.outputs[0]
    if npat and not back:
        n2=nd('ShaderNodeNormalMap',uv_map='页');lk(npat[0].outputs[0],n2,1);lk(npat[1],n2,0);v=nd('ShaderNodeVectorMath',operation='ADD');lk(no,v,0);lk(n2.outputs[0],v,1);v2=nd('ShaderNodeVectorMath',operation='SUBTRACT');lk(v.outputs[0],v2,0);lk(geo.outputs['Normal'],v2,1);v3=nd('ShaderNodeVectorMath',operation='NORMALIZE');lk(v2.outputs[0],v3,0);no=v3.outputs[0]
    if hero:
        h=None
        for a,(sx,sy) in enumerate(((5200,800),(1000,6200),(10500,10500))):
            mp=nd('ShaderNodeMapping');lk(uv('页'),mp,0);mp.inputs['Scale'].default_value=(W*sx,H*sy,1);mp.inputs['Rotation'].default_value=(0,0,.35*a);t=nd('ShaderNodeTexNoise');lk(mp.outputs[0],t,'Vector');t.inputs['Scale'].default_value=1;t.inputs['Detail'].default_value=3;t.inputs['Distortion'].default_value=1.4;h=t.outputs[0] if h is None else M('ADD',h,t.outputs[0])
        bp=nd('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.000028;lk(h,bp,'Height');lk(no,bp,'Normal');no=bp.outputs[0];fb=M('ADD',.955,M('MULTIPLY',h,.03));cc=nd('ShaderNodeCombineColor');[lk(fb,cc,k) for k in range(3)];lk(mix(1.,refl,cc.outputs[0],'MULTIPLY'),b,'Base Color');cr=nd('ShaderNodeMapRange');lk(h,cr,0);cr.inputs[1].default_value=1.1;cr.inputs[2].default_value=1.9;cr.inputs[3].default_value=.72;cr.inputs[4].default_value=1.12;c3=nd('ShaderNodeCombineColor');[lk(cr.outputs[0],c3,k) for k in range(3)];tr_c=mix(1.,tr_c,c3.outputs[0],'MULTIPLY')
    lk(no,b,'Normal');tr=nd('ShaderNodeBsdfTranslucent');lk(tr_c,tr,0);lk(no,tr,'Normal');ms=nd('ShaderNodeMixShader');a,w_=(.44,.24) if layer else (.26,.26);lk(M('ADD',a,M('MULTIPLY',wet,w_)),ms,0);L.new(b.outputs[0],ms.inputs[1]);L.new(tr.outputs[0],ms.inputs[2])
    tp=nd('ShaderNodeBsdfTransparent');mo=nd('ShaderNodeMixShader');lk(P.outputs[1],mo,0);L.new(tp.outputs[0],mo.inputs[1]);L.new(ms.outputs[0],mo.inputs[2]);L.new(mo.outputs[0],out.inputs[0]);return m
def _m(name,*a,**k):return bpy.data.materials.get(name) or mat(name,*a,**k)
def _scale_mat():
    m=bpy.data.materials.get('TXT鱼鳞')
    if m:return m
    m=mat('TXT鱼鳞',(.62,.63,.58),.17,coat=.5,alpha=.38);n=m.node_tree;N=n.nodes;L=n.links;b=N['Principled BSDF'];b.inputs['Thin Film Thickness'].default_value=380;b.inputs['Thin Film IOR'].default_value=1.45;u=N.new('ShaderNodeUVMap');u.uv_map='页';w=N.new('ShaderNodeTexWave');w.wave_type='RINGS';w.rings_direction='Z';w.inputs['Scale'].default_value=5.2;w.inputs['Distortion'].default_value=1.1;w.inputs['Detail'].default_value=3;mp=N.new('ShaderNodeMapping');mp.inputs['Location'].default_value=(-.5,-.36,0);L.new(u.outputs[0],mp.inputs[0]);L.new(mp.outputs[0],w.inputs[0]);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.00006;L.new(w.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);r=N.new('ShaderNodeMapRange');r.inputs[3].default_value=.22;r.inputs[4].default_value=.50;L.new(w.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Alpha']);return m

RX={'flat':0.,'wet':0.,'clip':math.pi/2,'nail':math.pi/2,'ice':math.pi/2}
BURY=.045
def _sheet(nx,ny,mount,shape,rs,back=False):
    """render script"""
    u=np.linspace(-.5,.5,nx+1);r=np.linspace(0,1,ny+1);U,Rr=np.meshgrid(u,r);V=1-Rr if mount=='ice' else Rr;x=U*W;s=Rr*H
    y={'flat':(.5-V)*H,'wet':(.5-V)*H,'ice':(1-V)*H-BURY}.get(mount,-V*H+(.007 if mount=='clip' else .011));z=np.zeros_like(x)
    sd=float(rs.rand()*90);nz=np.vectorize(lambda a,b,c:noise.noise(Vector((a,b,c+sd))));free=_ss(Rr,.02,.30)
    ck={'flat':.0006,'fold4':.0007,'fold2':.0007,'crumple':.0034,'cockle':.0018,'soak':.0028,'curl':.0006,'roll':.0006,'dog':.0008}[shape]
    if mount=='wet':ck=.0007
    z+=ck*(nz(U*3.2,V*4.1,0)+.55*nz(U*7,V*8.5,3.)+(.45*np.abs(nz(U*13,V*17,6.)) if shape=='crumple' else 0))*(.35+.65*free)
    if mount=='flat':z+=ck*1.1
    if mount!='wet':
        if shape in('fold4','fold2'):z+=(.10 if mount!='flat' else .075)*np.clip(np.abs(V-.5)*-1+.5,0,1)*.0+np.abs(V-.5)*H*(.13 if mount!='flat' else .09)*(1 if mount=='flat' else (V>.5))
        if shape=='fold4':z+=np.abs(U)*W*.10
        z+=rs.choice((-1,1) if mount!='flat' else (1,))*(U*W)**2*rs.uniform(.3,1.2)*free

    def curl(ax,ay,d0,R,sg=1.):
        nonlocal x,y,z
        q=np.hypot(ax,ay);ax,ay=ax/q,ay/q;Vy=(.5-V)*H;e=np.maximum(0,U*W*ax+Vy*ay-d0);a=np.minimum(e/R,2.6);k=e-a*R;dz=R*(1-np.cos(a))+k*np.sin(a);sh=e-R*np.sin(a)-k*np.cos(a);x=x-ax*sh;y=y-ay*sh;z=z+sg*dz
    c0=np.hypot(W,H)/2
    if mount=='wet':
        if rs.rand()<.8:curl(rs.choice((-1,1)),-1.1,c0-rs.uniform(.018,.045),.03)
    else:
        k=dict(curl=2,roll=1,dog=2).get(shape,1);S=[(-1,-1.2),(1,-1.2)] if mount!='ice' else [(-1,1.2),(1,1.2)];rs.shuffle(S)
        if mount=='flat' and k==2:S[1]=(rs.choice((-1,1)),1.2)
        for q in S[:k]:curl(q[0],q[1],c0-rs.uniform(.03,.085),rs.uniform(.022,.06),1 if mount in('flat','nail') or rs.rand()<.75 else -1)
        if shape=='roll':curl(.06,-1 if mount!='ice' else 1,H/2-rs.uniform(.06,.11),rs.uniform(.03,.05))
    if mount in('clip','nail'):
        k=np.maximum(np.abs(U)*W-(.017 if mount=='clip' else .006),0)*np.exp(-V*4.5);z+=k*rs.uniform(.10,.30)*(1+.5*np.sign(U)*rs.uniform(-1,1));y-=k*k*rs.uniform(.35,.85)
    if mount=='nail':z=np.maximum(z+.0009,.0004)+np.hypot(U*W,V*H-.011)**1.5*.06
    if mount=='flat':z=np.maximum(z,.00012)
    if back and mount=='clip':z=np.maximum(z,-.0045+.0043*_ss(Rr,0,.12))
    if mount=='wet':z=np.maximum(z,.0)+.0002
    w={'clip':_ss(Rr,.02,.22),'nail':_ss(np.hypot(U*W,V*H-.011),.008,.07),'ice':_ss(Rr,BURY/H+.02,.62)}.get(mount)
    if w is None:g=rs.choice((-1,1));w=_ss(Rr+g*U*.9,.95 if mount=='flat' else 1.18,1.45)
    return np.stack([x,y,z],-1).reshape(-1,3),w.ravel(),s.ravel(),H/ny
DYN={'clip':(.62,.34,1.15),'nail':(.42,.62,1.5),'ice':(.30,.30,1.7),'flat':(.75,.66,1.9),'wet':(.50,.70,2.1)}

def _wind(o,wind,ref=(0,0,0)):
    if wind==0 or wind is False:return
    w=dict(power=1.,dir=(0,1,0),speed=9.,gust=None);w.update(wind or {});S=bpy.context.scene;fps=S.render.fps/S.render.fps_base
    t=bpy.data.node_groups.new('记录单_风','GeometryNodeTree');I=t.interface;I.new_socket('几何',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('时间',in_out='INPUT',socket_type='NodeSocketFloat');q=I.new_socket('风力',in_out='INPUT',socket_type='NodeSocketFloat');q.default_value=1.;I.new_socket('几何',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=t.nodes;L=t.links;gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput')
    def put(v,s):
        if hasattr(v,'links'):L.new(v,s)
        else:s.default_value=v
    def M(op,*a):
        n=N.new('ShaderNodeMath');n.operation=op;[put(v,n.inputs[k]) for k,v in enumerate(a)];return n.outputs[0]
    def V(op,*a):
        n=N.new('ShaderNodeVectorMath');n.operation=op
        for k,v in enumerate(a):put(v,n.inputs['Scale'] if op=='SCALE' and k==1 else n.inputs[k])
        return n.outputs['Value' if op=='DOT_PRODUCT' else 'Vector']
    def A(name,ty='FLOAT'):n=N.new('GeometryNodeInputNamedAttribute');n.data_type=ty;n.inputs[0].default_value=name;return n.outputs[0]
    def noi(x,sc):n=N.new('ShaderNodeTexNoise');n.noise_dimensions='1D';put(x,n.inputs['W']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=1.;return n.outputs[0]
    Tm=gi.outputs[1];d=Vector(w['dir']).normalized();lag=M('DIVIDE',V('DOT_PRODUCT',A('根','FLOAT_VECTOR'),tuple(d)),float(w['speed']));lt=M('SUBTRACT',Tm,lag)
    if w['gust']:
        g=sorted(w['gust']);t0,t1=g[0][0],max(g[-1][0],g[0][0]+.1);fc=N.new('ShaderNodeFloatCurve');mp=fc.mapping;mp.use_clip=True;mp.clip_max_y=2.;mp.extend='HORIZONTAL';c=mp.curves[0]
        for k,(a,b) in enumerate(g):
            p=((a-t0)/(t1-t0),b)
            if k in(0,len(g)-1):c.points[0 if k==0 else -1].location=p
            else:c.points.new(*p)
        for q in c.points:q.handle_type='AUTO_CLAMPED'
        mp.update();put(M('DIVIDE',M('SUBTRACT',lt,float(t0)),float(t1-t0)),fc.inputs['Value']);fc.inputs['Value'].links[0].from_node.use_clamp=True;G_=fc.outputs[0]
        G_=M('MULTIPLY',G_,M('ADD',.62,M('MULTIPLY',noi(M('ADD',lt,A('相')),1.6),.76)))
    else:G_=M('ADD',.06,M('MULTIPLY',M('POWER',noi(M('ADD',lt,M('MULTIPLY',A('相'),.08)),.42),2.2),1.5))
    G_=M('MULTIPLY',M('MULTIPLY',G_,gi.outputs[2]),float(w['power']));s=A('程');ph=A('相');fq=A('频')
    a=M('ADD',M('SUBTRACT',M('MULTIPLY',M('MULTIPLY',Tm,fq),6.2832),M('MULTIPLY',s,17.)),M('ADD',ph,M('MULTIPLY',A('横'),5.)))
    b=M('ADD',M('SUBTRACT',M('MULTIPLY',M('MULTIPLY',Tm,fq),6.2832*2.37),M('MULTIPLY',s,41.)),M('MULTIPLY',ph,3.1));sn=M('ADD',M('MULTIPLY',M('SINE',a),.78),M('MULTIPLY',M('SINE',b),.24));bi=A('偏');fr=A('悬');side=M('ADD',M('SUBTRACT',1.,fr),M('MULTIPLY',fr,V('DOT_PRODUCT',A('向','FLOAT_VECTOR'),tuple(d))))
    phi=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',A('幅'),G_),A('权')),M('ADD',M('MULTIPLY',bi,side),M('MULTIPLY',M('SUBTRACT',1.,bi),sn)));ds=A('距')
    def acc(x):
        n=N.new('GeometryNodeAccumulateField');n.data_type='FLOAT';n.domain='POINT';put(x,n.inputs[0]);put(A('列','INT'),n.inputs[1]);return n.outputs[0]
    off=V('ADD',V('SCALE',A('顺','FLOAT_VECTOR'),acc(M('MULTIPLY',ds,M('SUBTRACT',M('COSINE',phi),1.)))),V('SCALE',A('向','FLOAT_VECTOR'),acc(M('MULTIPLY',ds,M('SINE',phi)))))
    sp=N.new('GeometryNodeSetPosition');L.new(gi.outputs[0],sp.inputs[0]);L.new(off,sp.inputs['Offset']);L.new(sp.outputs[0],go.inputs[0])
    md=o.modifiers.new('风','NODES');md.node_group=t;ids=[x.identifier for x in I.items_tree if x.in_out=='INPUT'];q=getattr(md.properties.inputs,ids[1]);P=q.path_from_id()+'.value';getattr(md.properties.inputs,ids[2]).value=1.
    for f in(0,100):q.value=float(f/fps);q.keyframe_insert('value',frame=f)
    for fc in fcurves(o):
        if fc.data_path==P:
            fc.extrapolation='LINEAR'
            for k in fc.keyframe_points:k.interpolation='LINEAR'
def _build(name,items,nx,ny,seed,atlas,mats,parent):
    """render script"""
    VV=[];FF=[];U={k:[] for k in('页','字','纸','号')};at={k:[] for k in('权','程','横','相','频','偏','悬','幅','距','列','深浅','根','顺','向')};q=np.arange(ny*(nx+1)).reshape(ny,nx+1)[:,:-1].ravel();quad=np.stack([q,q+nx+1,q+nx+2,q+1],1);b=0;col=0
    for n,(Mx,mount,hd,pj,no) in enumerate(items):
        rs=np.random.RandomState(seed*977+n*13+5);P,w,s,ds=_sheet(nx,ny,mount,SH[pj],rs,no<0);bk_=no<0;no=abs(no);R3=np.array(Mx.to_3x3());P=P@R3.T+np.array(Mx.translation);sc=Mx.to_scale()[0];VV.append(P);c=len(P);up=mount=='ice'
        f=quad if not up else quad[:,::-1];FF.append(f+b);b+=c;a,bi,fq=DYN[mount];a,bi=(.40,.62) if bk_ else (a,bi);uu=np.tile(np.linspace(0,1,nx+1),ny+1);vv=np.repeat(np.linspace(0,1,ny+1) if up else np.linspace(1,0,ny+1),nx+1);e=.0015;pu,pv=uu[f.ravel()],vv[f.ravel()];U['页'].append(np.stack([pu,pv],1))
        for k,idx,g in(('字',hd,atlas and atlas[0]),('纸',pj,atlas and atlas[1])):
            U[k].append(np.stack([pu,pv],1) if not atlas else np.stack([(idx%g[0]+e+pu*(1-2*e))/g[0],1-(idx//g[0]+1-e-pv*(1-2*e))/g[1]],1))
        cx,cy=(pu*W-.1590)/.0336,((1-pv)*H-.0156)/.0088;U['号'].append(np.stack([(no%16+cx)/16,1-(no//16+cy)/64],1))
        d=R3@np.array((0,1. if up else -1.,0));z=R3@np.array((0,0,1.));z/=np.linalg.norm(z);d/=np.linalg.norm(d);one=np.ones(c)
        for k,v in(('权',w),('程',s),('横',uu-.5),('相',one*rs.rand()*60),('频',one*fq*rs.uniform(.8,1.3)),('偏',one*bi),('悬',one*(mount=='clip' and not bk_)),('幅',one*a*rs.uniform(.6,1.25)*(1.1 if SH[pj]!='soak' else .6)),('距',np.where(s>1e-9,ds*sc,0)),('列',np.tile(np.arange(nx+1),ny+1)+col),('深浅',one*rs.rand()),('根',np.tile(np.array(Mx.translation),(c,1))),('顺',np.tile(d,(c,1))),('向',np.tile(z,(c,1)))):at[k].append(v)
        col+=nx+1
    V=np.concatenate(VV);F=np.concatenate(FF);me=bpy.data.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.astype(F32).ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.update(calc_edges=True)
    for k,v in U.items():me.uv_layers.new(name=k).data.foreach_set('uv',np.concatenate(v).astype(F32).ravel())
    for k,v in at.items():
        v=np.concatenate(v);ty='INT' if k=='列' else 'FLOAT_VECTOR' if v.ndim==2 else 'FLOAT';a=me.attributes.new(k,ty,'POINT');a.data.foreach_set('vector' if v.ndim==2 else 'value',v.astype(np.int32 if ty=='INT' else F32).ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));[me.materials.append(m) for m in mats];o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=parent;return o

def _tube(V,F,P,r,n):
    P=[Vector(p) for p in P];b=len(V);up=None
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();a=t.cross(Vector((0,1,0)) if abs(t.y)<.9 else Vector((1,0,0))).normalized();c=t.cross(a)
        if up and a.dot(up)<0:a,c=-a,-c
        up=a;V+=[p+(a*math.cos(k*2*math.pi/n)+c*math.sin(k*2*math.pi/n))*r for k in range(n)]
    F+=[(b+i*n+j,b+i*n+(j+1)%n,b+(i+1)*n+(j+1)%n,b+(i+1)*n+j) for i in range(len(P)-1) for j in range(n)]
def _clip(V,F,mi,fine):
    """render script"""
    w=.016;t=.0005;pr=[(-.0062,.0006),(.0035,.0052),(.0075,.0058),(.0082,.0046),(.0082,-.0046),(.0075,-.0058),(.0035,-.0052),(-.0062,-.0006)]
    if fine:pr=[(-.0066,.0013),(-.0062,.0006)]+pr[1:-1]+[(-.0062,-.0006),(-.0066,-.0013)]
    m=len(pr);b=len(V);n0=len(F)
    for k,x in enumerate((-w,w)):
        for y,z in pr:V.append(Vector((x,y,z)))
        for i,(y,z) in enumerate(pr):
            a=pr[max(0,i-1)];c=pr[min(m-1,i+1)];ny,nz=(c[1]-a[1]),-(c[0]-a[0]);l=math.hypot(ny,nz);V.append(Vector((x,y+ny/l*t,z+nz/l*t)))
    for i in range(m-1):
        F+=[(b+i,b+i+1,b+2*m+i+1,b+2*m+i),(b+m+i,b+3*m+i,b+3*m+i+1,b+m+i+1),(b+i,b+m+i,b+m+i+1,b+i+1),(b+2*m+i,b+2*m+i+1,b+3*m+i+1,b+3*m+i)]
    for e in(0,m-1):F.append((b+e,b+2*m+e,b+3*m+e,b+m+e))
    mi+=[0]*(len(F)-n0)
    for sg,ang in((1,-.16),(-1,.10)):
        n0=len(F);L=.021;P=[(-.0068,0),(-.0066,.005),(-.0050,.014),(-.0044,.018),(-.0030,.0205),(0,.0213),(.0030,.0205),(.0044,.018),(.0050,.014),(.0066,.005),(.0068,0)]
        if not fine:P=P[::2]
        _tube(V,F,[(x,-.0062-y*math.cos(ang),sg*(.0016+y*abs(math.sin(ang))+.0004)) for x,y in P],.00062,8 if fine else 3);mi+=[1]*(len(F)-n0)
def _nail(V,F,mi,fine):
    n=16 if fine else 6;n0=len(F);b=len(V);ax=Vector((.10,.20,1)).normalized();a=ax.cross(Vector((1,0,0))).normalized();c=ax.cross(a);o=Vector((0,0,.0006));pf=[(.0013,-.02),(.0013,.0050),(.0033,.0053),(.0035,.0058),(.0034,.0066),(.0028,.0069),(.0,.0068)]
    for r,h in pf:V+=[o+ax*h+(a*math.cos(k*2*math.pi/n)+c*math.sin(k*2*math.pi/n))*r*(1+.07*math.sin(k*2.3)) for k in range(n)]
    F+=[(b+i*n+j,b+i*n+(j+1)%n,b+(i+1)*n+(j+1)%n,b+(i+1)*n+j) for i in range(len(pf)-1) for j in range(n)];mi+=[2]*(len(F)-n0)
_CH=[]
def _chips(V,F,mi,r,n):
    if not _CH:
        q=random.Random(9)
        for _ in range(8):
            bm=bmesh.new();[bm.verts.new([q.gauss(0,1),q.gauss(0,1),q.gauss(0,.8)]) for _ in range(11)];bmesh.ops.convex_hull(bm,input=bm.verts);bm.verts.ensure_lookup_table();vs=[v for v in bm.verts if v.link_faces];ix={v:k for k,v in enumerate(vs)};_CH.append(([v.co.normalized()*q.uniform(.7,1) for v in vs],[tuple(ix[v] for v in f.verts) for f in bm.faces]));bm.free()
    for _ in range(n):
        gv,gf=r.choice(_CH);s=.004+.011*r.random()**2;M_=Euler([r.uniform(0,6.3) for _ in range(3)]).to_matrix()@Matrix.Diagonal((1,r.uniform(.6,1),r.uniform(.5,.9)));x=r.uniform(-.135,.135);d=r.choice((-1,1));y=d*(s*.8+abs(r.gauss(0,.024)));b=len(V);c=Vector((x,.004+s*.25-abs(y)*.28+r.uniform(-.004,.006),-y))
        V+=[c+M_@p*s for p in gv];F+=[tuple(b+i for i in f) for f in gf];mi+=[3]*len(gf)
def _hard(name,items,fine,parent,seed):
    V=[];F=[];mi=[];r=random.Random(seed+1)
    for Mx,mount,*_ in items:
        if mount not in('clip','nail','ice'):continue
        b=len(V);{'clip':_clip,'nail':_nail}[mount](V,F,mi,fine) if mount!='ice' else _chips(V,F,mi,r,70 if fine else 14)
        for k in range(b,len(V)):V[k]=Mx@V[k]
    if not V:return None
    ms=[_m('记录单_夹壳',(.012,.012,.013),.38,.0,coat=.35,bump=.05,scale=300),_m('记录单_钢丝',(.55,.55,.56),.28,1.),_m('记录单_旧钉',(.17,.085,.045),.72,.7,bump=.5,scale=900),_m('记录单_碎冰',(.93,.97,1),.10,trans=1.,ior=1.31,bump=.25,scale=160)]
    o=mesh(name,V,F,None);[o.data.materials.append(m) for m in ms];o.data.polygons.foreach_set('material_index',mi);o.data.polygons.foreach_set('use_smooth',[m==1 for m in mi]);o.parent=parent
    if fine:q=o.modifiers.new('b','BEVEL');q.width=.00018;q.segments=2;q.limit_method='ANGLE'
    return o
def _scale(parent,host,hostP,nx,ny,u,v,size,rot,k):
    """render script"""
    P=hostP.reshape(ny+1,nx+1,3);j=int(v*ny);i=int((u+.5)*nx);p=Vector(P[j,i]);p=Vector();R=Matrix.Identity(3);V=[];uv=[];F=[];m=40
    for q in range(9):
        for t in range(m):
            h=t*2*math.pi/m;r=q/8*(1+.05*math.cos(h*2)+(.035*math.cos(h*9)*(math.sin(h)>.2)))*(1-.10*max(0,-math.sin(h))**3);x,y=r*math.cos(h),r*math.sin(h)*1.08;V.append(p+R@(Matrix.Rotation(rot,3,'Z')@Vector((x*size,y*size,.00012+.0006*(size/.005)*(x*x*.55+max(0,y)**2*.5)+.00005*math.sin(h*7+k)))));uv.append((x/2+.5,y/2+.5))
    for q in range(8):
        for t in range(m):F.append((q*m+t,q*m+(t+1)%m,(q+1)*m+(t+1)%m,(q+1)*m+t)[::-1])
    o=mesh('TXT鱼鳞',V,F,_scale_mat(),smooth=True);l=o.data.uv_layers.new(name='页');l.data.foreach_set('uv',[c for f in o.data.loops for c in uv[f.vertex_index]]);o.parent=parent
    t=bpy.data.node_groups.new('记录单_鳞贴纸','GeometryNodeTree');I=t.interface;I.new_socket('几何',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('几何',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=t.nodes;L=t.links
    gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput');ob=N.new('GeometryNodeObjectInfo');ob.transform_space='RELATIVE';ob.inputs[0].default_value=host;ps=N.new('GeometryNodeInputPosition')
    def at(jj,ii):q=N.new('GeometryNodeSampleIndex');q.data_type='FLOAT_VECTOR';q.domain='POINT';L.new(ob.outputs['Geometry'],q.inputs[0]);L.new(ps.outputs[0],q.inputs[1]);q.inputs['Index'].default_value=int(jj*(nx+1)+ii);return q.outputs[0]
    def V(op,a,b):q=N.new('ShaderNodeVectorMath');q.operation=op;L.new(a,q.inputs[0]);L.new(b,q.inputs[1]);return q.outputs[0]
    e=2;x=V('SUBTRACT',at(j,i+e),at(j,i-e));y=V('SUBTRACT',at(j-e,i),at(j+e,i));z=V('CROSS_PRODUCT',x,y);ax=N.new('FunctionNodeAxesToRotation');ax.primary_axis='Z';ax.secondary_axis='X';L.new(z,ax.inputs[0]);L.new(x,ax.inputs[1]);tf=N.new('GeometryNodeTransform');L.new(gi.outputs[0],tf.inputs[0]);L.new(at(j,i),tf.inputs['Translation']);L.new(ax.outputs[0],tf.inputs['Rotation']);L.new(tf.outputs[0],go.inputs[0]);md=o.modifiers.new('贴纸','NODES');md.node_group=t;return o

def _root(name,loc,rot):
    e=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(e);e.empty_display_size=.05;e.location=loc
    if isinstance(rot,(int,float)):e.rotation_euler.z=rot
    else:e.rotation_euler=rot
    return e
def _printed_img(px):
    n=f'TXT记录单_铅印{px}';im=bpy.data.images.get(n)
    if not im:c=Cv(px,5);printed(c);im=_img(n,c.c)
    return im
HERO_PAPER=13
def _single(h,j,mount,hero,px):
    key=f'TXT记录单_{h:02d}_{j:02d}_{mount if mount in("nail","ice","wet") else "x"}_{px}{"h" if hero else ""}'
    ms=[bpy.data.materials.get(key+s) for s in('','背')]
    if ms[0]:return ms
    c=Cv(px,h);lo,hi=put_word(c,h);ink=_img(key+'字',c.c,c.d);iz=c.z;p=Cv(px,j)
    wet,al=paper(j,p,hero,mount=='nail',mount=='ice',mount=='wet')
    if hero:
        p.rs=np.random.RandomState(90+h)
        if j not in(8,11):
            q=np.array([(0,.022),(0,.0335),(.0021,.0365),(.0045,.0365),(.0066,.0335),(.0066,.008),(.0048,.0052),(.0018,.0052),(0,.008),(.0,.012),(.0,.018)]);z=_curve(q/.03,.02,.03)*.03+(.104,-.004);p.stroke(z,np.zeros(len(z)),'rust',(.42,.145,.045),.9,.00105,seed=3);q=np.array([(.0012,.030),(.0012,.0105),(.0033,.0082),(.0054,.0105),(.0054,.026)]);z=_curve(q/.03,.02,.03)*.03+(.104,-.004);p.stroke(z,np.zeros(len(z)),'rust',(.42,.145,.045),.75,.00105,seed=4);a,b=p.dist(.1073,.017,1,2.6);p.mul(np.exp(-(a*a+b*b)/.0075**2)*.42*p.fb(.006,3),(.62,.33,.14))
        p.tide(.172,.205,.034,(.60,.50,.36),.85);p.tide(.030,.262,.026,(.50,.19,.13),.8);w2=p.tide(hi[0]-.018,hi[1]+.004,.0085,(.62,.60,.60),.6);wet=np.maximum(wet,w2*.35)
        if j not in(7,13):ghost(p,(h*5+4)%48,.55)
    pap=_img(key+'纸',p.c,al)
    gx,gy=_slope(p);
    if hero:nor=_img(key+'法',_nrm(gx,gy),wet,True)
    else:ax,ay=_slope(c);nor=_img(key+'法',_nrm(gx+ax,gy+ay),wet,True)
    pn=None
    if hero:
        m=.008;x0,y0=max(0,lo[0]-m),max(0,lo[1]-m);w_=min(W,hi[0]+m)-x0;h_=min(H,hi[1]+m)-y0;q=Cv(4096 if w_>h_ else int(4096*w_/h_),h,x0,y0,w_,h_);put_word(q,h,sig=False);gx,gy=_slope(q);printed(q);pn=(_img(key+'字块',q.c,q.d),_img(key+'字块法',_nrm(gx,gy),None,True),x0,y0,w_,q.h/q.k)
    pr=_printed_img(px);return [_mat(key,pr,ink,pap,nor,pn,hero,False,hero),_mat(key+'背',pr,ink,pap,nor,None,hero,True,True) if hero else None]
def make(loc=(0,0,0),rot=0,i=0,hero=False,mount='flat',paper=None,wind=None,seed=0,px=None,scales=None,back=False,**kw):
    assert mount in RX,mount
    h=i%48;j=paper if paper is not None else (HERO_PAPER if hero and mount!='wet' else (i*7+i//16+3)%16 if mount!='wet' else 3);root=_root(f'记录单{i:03d}',loc,rot);tilt={'ice':-.20}.get(mount,0.);it=[(Matrix.Rotation(RX[mount]+tilt,4,'X'),mount,h,j,((i*37+11)%1023+1)*(-1 if back else 1))]
    nx,ny=(150,194) if hero else (36,46);ms=_single(h,j,mount,hero,px or (2600 if hero else 1100));o=_build('记录单_纸',it,nx,ny,seed*101+i,None,[m for m in ms if m],root);P=np.empty(len(o.data.vertices)*3,F32);o.data.vertices.foreach_get('co',P);P=P.reshape(-1,3)
    _hard('记录单_五金',it,True,root,i)
    _wind(o,wind)
    if hero:s=o.modifiers.new('厚','SOLIDIFY');s.thickness=.0001;s.offset=-1;s.material_offset=1;s.material_offset_rim=1;s.use_quality_normals=True
    n=scales if scales is not None else (3 if hero else 0)
    if n and mount!='ice':
        r=random.Random(i+60)
        for k in range(n):_scale(root,o,P,nx,ny,(.24,-.30,.10)[k%3]+r.uniform(-.03,.03),(.44,.72,.30)[k%3]+r.uniform(-.02,.02),(.0052,.0036,.0024)[k%3],r.uniform(0,6),k)
    return root
def _atlas(res):
    k=f'TXT记录单_群{res}';m=bpy.data.materials.get(k)
    if m:return m
    h=int(round(res*H/W));A=np.ones((6*h,8*res,3),F32);a=np.zeros((6*h,8*res),F32)
    for i in range(48):c=Cv(res,i);put_word(c,i);s=(slice(i//8*h,i//8*h+h),slice(i%8*res,i%8*res+res));A[s]=c.c;a[s]=c.d
    ink=_img(k+'字',A,a);A=np.ones((4*h,4*res,3),F32);a=np.ones((4*h,4*res),F32);N_=np.zeros_like(A);w=np.zeros_like(a)
    for j in range(16):c=Cv(res,j);s=(slice(j//4*h,j//4*h+h),slice(j%4*res,j%4*res+res));w[s],a[s]=paper(j,c);A[s]=c.c;N_[s]=_nrm(*_slope(c))
    return _mat(k,_printed_img(1100),ink,_img(k+'纸',A,a),_img(k+'法',N_,w,True))
def many(points,seed=0,mount='clip',wind=None,res=512,scale=1.,hardware=True,grid=(10,14),back=False,loc=(0,0,0),rot=0,**kw):
    r=random.Random(seed*31+7);it=[];lh=[];lp=[];nos=r.sample(range(1,1024),1023)
    for n,p in enumerate(points):
        d=dict(p) if isinstance(p,dict) else dict(p=tuple(p)[:3],**({'rz':p[3]} if len(p)>3 else {}));mt=d.get('mount',mount);assert mt in RX,mt
        h=d.get('hand');q=d.get('paper')
        if h is None:c=[k for k in range(48) if k not in lh[-16:] and not(mt=='ice' and k%7==6 and k%3<2)];h=r.choices(c,[3. if HANDS[k][1] in('mark','sharp','wax','carp') else 1.6 if HANDS[k][1]=='felt' else .6 if 'L' in HANDS[k][10] else 1. for k in c])[0]
        if q is None:
            no=lp[-3:]+[k for g_ in((7,10),(11,)) if 10*(sum(x in g_ for x in lp)+1)>n+1 for k in g_];q=r.choice([k for k in range(16) if k not in no])
        lh.append(h);lp.append(q);s=d.get('s',scale)
        M_=Matrix.Translation(d['p'])@Matrix.Rotation(d.get('rz',0),4,'Z')@Matrix.Rotation(RX[mt]+d.get('tilt',-.20 if mt=='ice' else 0.),4,'X')@Matrix.Rotation(r.gauss(0,.045 if mt!='nail' else .10),4,'Z')@Matrix.Scale(s,4);it.append((M_,mt,h,q,nos[n%1023]*(-1 if d.get('back',back) else 1)))
    root=_root('记录单_群',loc,rot)
    if not it:return root
    o=_build('记录单_群纸',it,*grid,seed+1,((8,6),(4,4)),[_atlas(res)],root);_wind(o,wind)
    if hardware:_hard('记录单_群五金',it,False,root,seed)
    return root
