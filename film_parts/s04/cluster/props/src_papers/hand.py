"""render script"""
import numpy as np,cv2,math
G={}
def _d(t):
    for l in t.strip().split('\n'):
        k,_,v=l.strip().partition(' ');G[k]=[np.array([[float(q) for q in p.split(',')] for p in s.split()]) for s in v.split('|')]
_d('''0 3,9 1,7.2 .3,4 1.3,.7 3,0 5,1.6 5.6,5 4.6,8.2 3,9 2.1,8.6
1 .5,7 2.2,9 2.2,9 2.1,4 2,0
2 .5,7 1.6,8.8 3.6,8.8 4.6,7 3.4,4.2 .4,.2 .4,.2 2.6,.4 5,.2
3 .6,8.3 2.6,9 4.3,7.7 3.6,5.7 1.8,4.9 1.8,4.9 4,4.4 5,2.6 3.6,.4 1.6,0 .2,1.2
4 3.2,9 1.8,6 .3,3.2 .3,3.2 3,3.3 5.6,3.5|4.1,6.4 4,3 3.8,-.2
5 1.2,8.8 1,7 .8,4.9 .8,4.9 3,5.6 4.9,4.2 4.6,1.4 2.6,0 .3,.7|1.1,8.8 3,8.8 5.1,9.1
6 4.2,9 1.8,6.6 .5,3 1.4,.4 3.4,0 4.8,1.6 4.2,3.8 2.4,4.2 .8,2.6
7 .3,8.6 2.6,8.6 5,8.9 5,8.9 3,4.5 2,0
8 4.7,7.7 3.2,9 1.4,7.9 1.8,5.8 4,3.9 4.9,1.8 3.1,0 1,1 1.1,3 3.4,5.2 4.8,7.2 4.5,8.5
9 4.7,7.3 3.2,8.9 1.2,8.2 .6,6 1.8,4.5 3.6,5 4.8,7.7 4.8,7.7 4.6,4 3.6,0
$ 4.9,7.3 3,8.4 1,7.2 1.5,5.3 3.8,4 4.8,2.3 3,.6 .5,1.6|3.3,10.2 2.9,4 2.5,-1.2
, .9,.8 1,.1 .2,-1.7
. .5,.35 .8,.15
= 0,4.2 2,4.3 4.2,4.4|.2,2 2,2 4.3,2.2
+ 0,3.2 2.4,3.2 4.6,3.4|2.5,5.8 2.4,3 2.2,.8
- 0,3.2 1.6,3.2 3.2,3.4
/ 0,-.6 1.8,4.5 3.4,9.4
÷ 0,3.3 2,3.4 4.8,3.6|2.3,5.5 2.6,5.2|2.2,1.6 2.4,1.3
( 2,10 .5,6.5 .5,2.5 2,-1
) 0,10 1.5,6.5 1.5,2.5 0,-1
! .9,9.2 .8,6 .6,2.8|.5,.4 .7,.2
¡ .6,4.9 .8,4.7|.7,3 .7,0 .5,-3
' .6,9.3 .3,7.6
: .5,3.6 .7,3.4|.5,.5 .7,.3
? .4,7.4 2,9 3.8,7.6 2.2,4.8 1.9,2.8|1.8,.4 2,.2
> 0,5.4 4.2,3.2 4.2,3.2 .2,.8
a 4,4.5 2.4,5 .6,3.6 .4,1.4 1.6,.1 3.2,1 4.1,4.5 4.1,4.5 3.9,1.4 4.9,.1
b .7,9.2 .5,4 .5,0 .5,0 .8,3.3 2.3,4.9 4,3.8 4,1.4 2.4,0 .6,.7
c 3.8,4.1 2.4,5 .7,3.8 .4,1.6 1.7,.1 3.9,.9
d 4,4.2 2.3,4.9 .6,3.4 .5,1.1 1.9,0 3.5,1.4 4.3,5 4.5,9.2 4.5,9.2 4.2,2 4.9,0
e .5,2.5 2.2,2.6 3.7,3.4 3.2,4.8 2,5 .6,3.4 .6,1.3 2,0 4,1
f 3.7,8.6 2.4,9 1.5,7.4 1.4,3 1.3,0|0,4.7 1.5,4.8 3,5
g 4,4.4 2.3,5 .6,3.6 .7,1.3 2.2,.3 3.6,1.8 4.1,4.7 4.1,4.7 3.9,-1.6 2.6,-3.8 .4,-2.8
h .7,9.2 .5,4 .5,0 .5,0 1,3.2 2.6,4.9 3.9,3.8 3.9,0
i .6,4.9 .5,2 .7,0|.8,7.2 1,6.9
j 1.4,4.9 1.3,-2 .2,-3.7 -.8,-3|1.6,7.1 1.8,6.8
k .7,9.2 .5,4 .5,0|3.6,4.9 2,3.4 .7,2.1 .7,2.1 2.2,1.4 3.9,0
l .7,9.2 .6,4 .7,0
m .4,4.9 .4,0 .4,0 .9,3.6 2,4.9 2.8,3.8 2.8,0 2.8,0 3.2,3.6 4.5,4.9 5.4,3.8 5.6,0
n .5,4.9 .5,0 .5,0 1,3.4 2.6,4.9 3.8,3.8 4,0
o 2.6,5 .8,3.9 .5,1.5 2,0 3.9,1.2 4,3.7 2.5,5 1.7,4.7
p .6,4.8 .5,0 .4,-4 .4,-4 .6,3.4 2.3,5 4,3.8 4,1.3 2.4,0 .6,.7
q 4,4.5 2.3,5 .6,3.5 .7,1.1 2.1,.1 3.7,1.6 4.1,4.7 4.1,4.7 4,0 3.9,-4
r .5,4.9 .5,0 .5,0 1,3.3 2.2,4.8 3.4,4.5
s 3.6,4.3 2.2,5 .8,4 1.6,2.7 3.3,1.8 3.2,.4 1.7,0 .2,.7
t 1.7,7.8 1.5,4 1.4,1 2.4,0 3.3,.5|0,4.9 1.6,4.9 3.3,5.1
u .5,4.9 .5,1.3 1.7,0 3.2,1 3.9,4.9 3.9,4.9 3.9,1.2 4.7,0
v .2,4.9 1,2.4 1.9,0 1.9,0 2.8,2.4 3.8,5
w .2,4.9 1.3,0 1.3,0 2.8,4.2 2.8,4.2 4.1,0 4.1,0 5.6,5
x .3,4.9 2,2.6 3.9,0|3.7,5 2,2.5 .1,0
y .4,4.9 1,2.2 2.2,1.6 3.8,4.9 3.8,4.9 2.6,-1 .6,-3.8
z .3,4.7 3.8,4.9 3.8,4.9 .2,.1 .2,.1 4,.1
A 0,0 1.5,4.6 2.9,9 2.9,9 4.3,4.6 5.6,-.1|1,3.2 2.8,3.3 4.9,3.6
B .6,9 .5,4 .5,0|.5,8.8 3.4,8.8 4.3,7 3,5 .7,4.8 .7,4.8 4,4.6 5,2.4 3.4,.1 .4,.1
C 5,7.6 3.2,9 1,7.2 .4,3.8 1.6,.6 3.6,0 5.3,1.4
D .6,9 .5,4 .5,0|.2,8.8 3.6,8.5 5.6,5 4.2,1.2 .3,.1
E 4.6,9 2.6,8.8 .7,8.8 .7,8.8 .5,4 .5,.1 .5,.1 2.6,0 4.8,.2|.6,4.7 2,4.7 3.9,4.9
F 4.8,9 2.6,8.8 .7,8.8 .7,8.8 .5,4 .5,0|.6,4.7 2,4.7 3.7,4.9
G 5,7.6 3.2,9 1,7.3 .4,3.8 1.7,.4 4,.2 5.3,2 5.3,4 5.3,4 3.2,3.9
H .6,9 .5,4 .4,0|4.9,9 4.8,4 4.8,0|.5,4.6 2.6,4.6 4.8,4.8
I 1.8,9 1.7,4 1.6,0|.2,8.9 1.8,8.9 3.4,9|0,0 1.6,0 3.3,.2
J 3.6,9 3.5,2 2,0 .3,1.3
K .6,9 .5,4 .5,0|4.6,9 2.6,6 .7,4 .7,4 2.6,2.5 5,0
L .7,9 .5,4 .5,.1 .5,.1 2.4,0 4.5,.2
M .4,0 .7,4.6 1,9 1,9 3.3,3.4 3.3,3.4 5.8,9 5.8,9 6.1,4 6.3,0
N .4,0 .5,4.6 .6,9 .6,9 2.8,4.6 4.9,0 4.9,0 5,4.6 5.1,9.1
O 3.2,9 1,7.3 .4,4 1.6,.6 3.4,0 5.4,1.8 5.8,5.2 4.6,8.4 3.2,9 2.4,8.8
P .6,9 .5,4 .5,0|.3,8.7 3.4,8.8 4.8,6.8 3.5,4.6 .6,4.2
R .6,9 .5,4 .5,0|.3,8.7 3.4,8.8 4.6,6.9 3.4,4.8 .6,4.4 .6,4.4 2.8,2.4 5,0
S 4.8,7.8 3,9 1.1,7.6 1.8,5.4 4.2,3.8 4.8,1.7 3,0 .4,1.2
T 2.8,8.8 2.7,4 2.6,0|0,8.7 2.8,8.8 5.6,9.1
U .5,9 .5,2.4 2.4,0 4.4,1.6 5,9
V .1,9 1.4,4.4 2.7,0 2.7,0 4,4.4 5.4,9.1
W .1,9 1,4.4 2,0 2,0 3.8,7 3.8,7 5.4,0 5.4,0 6.6,4.4 7.6,9.1
X .3,9 2.6,4.6 5,0|4.9,9 2.6,4.6 0,0
Y .2,9 2.7,4.6|5.2,9 2.7,4.6 2.4,0
Z .3,8.7 5,8.9 5,8.9 .2,.1 .2,.1 5.2,.2''')

C={}
_g=G;G=C
_d('''l .1,.8 1.6,4 2.5,7.8 1.9,9.2 1,7.4 .9,1.6 1.7,0 2.9,.8
b .1,.8 1.6,4 2.4,7.8 1.8,9.2 .9,7.4 .8,1.4 1.8,0 3.3,1 3.4,3.6 2.8,4.4 4.2,3.9
h .1,.8 1.6,4 2.4,7.8 1.8,9.2 .9,7.4 .7,0 .7,0 1.4,3.4 2.8,4.9 3.8,3.6 3.8,1 4.8,.3
k .1,.8 1.6,4 2.4,7.8 1.8,9.2 .9,7.4 .7,0 .7,0 1.4,3 3,4.8 3.4,3.6 1.4,2.6 1.4,2.6 3.2,.2 4.4,.5
f .1,.8 1.9,4.4 2.8,8 2,9.2 1.2,7 .9,-2.6 1.5,-3.8 2,-2.4 1.5,.4 3,1
e .2,1.4 2.4,2.6 3,4.2 2,5 .8,3.4 .8,1.2 2,0 3.8,1
r .2,.6 1.3,4.6 1.3,5.2 2.8,4.5 2.8,4.5 2.6,1 3.8,.4
s .1,.6 2.2,4.9 2.2,4.9 3,2 2.2,.1 .6,.5 .6,.5 3.6,.7
i .3,1.6 1.1,4.8 1.1,4.8 .9,1.1 1.6,0 2.6,.8|1.4,7.1 1.7,6.9
t .3,1.6 1.5,7.6 1.5,7.6 1.1,1.1 1.9,0 3,.8|.1,5.3 1.6,5.4 3.4,5.7
v .2,4.2 1,4.9 1.5,2 2.2,0 3.7,3 3.7,4.8 4.6,4.4
n .2,4 .9,4.8 .8,0 .8,0 1.5,3.6 2.8,4.9 3.6,3.6 3.6,1 4.6,.3
m .2,4 .9,4.8 .8,0 .8,0 1.4,3.6 2.4,4.9 3,3.6 3,0 3,0 3.6,3.6 4.6,4.9 5.4,3.6 5.4,1 6.4,.3
g 4,4.4 2.3,5 .6,3.6 .7,1.3 2.2,.3 3.6,1.8 4.1,4.7 4.1,4.7 3.7,-2 2.2,-4 1.2,-2.8 3.4,-.6 5,.6
y .4,4.6 .8,2 2,1 3.7,3 4.1,4.8 4.1,4.8 3.5,-2 2,-4 1.1,-2.8 3.4,-.6 5,.6''')
G=_g
AC=dict(zip('áéíóúñü','aeioun'+'u'))
def glyph(c,cur):
    b=AC.get(c,c);s=(C.get(b) if cur else None) or G.get(b)
    if s is None:raise KeyError(c)
    s=[p.copy() for p in s]
    if c in 'íi' and c=='í':s=s[:1]
    if c in 'áéíóú':x=2.4 if b!='i' else 1.;s.append(np.array([[x,6.3],[x+.7,7.2],[x+1.3,8.]]))
    if c=='ñ':s.append(np.array([[.6,6.3],[1.6,7.1],[2.8,6.4],[3.9,7.2]]))
    return s
def smooth(P,n=14):
    """render script"""
    out=[];seg=[P[0]]
    def run(Q):
        Q=np.array(Q)
        if len(Q)<2:return
        E=np.vstack([2*Q[0]-Q[1],Q,2*Q[-1]-Q[-2]]);t=np.linspace(0,1,n,endpoint=False)[:,None]
        for i in range(1,len(E)-2):
            a,b,c,d=E[i-1:i+3];out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        out.append(Q[-1:])
    for p in P[1:]:
        if np.allclose(p,seg[-1]):run(seg);seg=[p]
        else:seg.append(p)
    run(seg);return np.vstack(out)
def wander(n,step,R):
    """render script"""
    k=max(2,int(n/step)+3);return np.interp(np.arange(n)/step,np.arange(k),np.convolve(R.normal(size=k+4),[.25,.5,.25],'same')[2:2+k]*1.6)
class Pen:
    """render script"""
    def __init__(s,W,H,ppm,seed):s.W,s.H,s.k=W,H,ppm;s.M=np.zeros((H,W),'f4');s.E=np.zeros((H,W),'f4');s.R=np.random.default_rng(seed)
    def stroke(s,P,w=.42,kind='ball',press=1.,dry=.1,ss=3):
        R=s.R;P=np.asarray(P,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];L=d[-1]
        if L<.05:P=np.vstack([P,P[-1:]+.12]);d=np.r_[d,L+.17];L=d[-1]
        n=max(12,int(L*s.k*1.6));t=np.linspace(0,L,n);Q=np.c_[np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])]
        mm=n/L;Q+=np.c_[wander(n,mm*1.1,R),wander(n,mm*1.1,R)]*.035*min(1,L/3)
        T=np.gradient(Q,axis=0);an=np.unwrap(np.arctan2(T[:,1],T[:,0]));cu=np.abs(np.gradient(an))*mm;cu=np.convolve(cu,np.ones(9)/9,'same')
        pr=.78+.22*np.clip(cu/2.5,0,1)+.10*wander(n,mm*4,R);dn=T[:,1]/(np.hypot(*T.T)+1e-9);pr+=.13*dn
        e=np.minimum(t/(.5+.6*R.random()),1);x=np.clip((L-t)/(1.1+1.2*R.random()),0,1);pr*=(.72+.28*e)*(.45+.55*x**.7) if kind=='ball' else (.9+.1*e)*(.8+.2*x)
        pr=np.clip(pr*press,.12,1.35);r=w/2*(.72+.32*pr) if kind=='ball' else w/2*(.86+.16*pr+.05*wander(n,mm*2,R))
        den=np.clip(.62+.42*pr+.13*wander(n,mm*.8,R),0,1.15) if kind=='ball' else np.clip(.80+.12*wander(n,mm*5,R)+.10*(1-e)+.12*(1-x),0,1)
        if kind=='ball':
            g=wander(n,mm*.45,R)+.7*wander(n,mm*3,R);den*=1-np.clip((g-2.6+dry*2.2)*2,0,.85)
        m=w*1.6;x0,y0=np.floor((Q.min(0)-m)*s.k).astype(int);x1,y1=np.ceil((Q.max(0)+m)*s.k).astype(int)+1
        x0,y0=max(0,x0),max(0,y0);x1,y1=min(s.W,x1),min(s.H,y1)
        if x1-x0<2 or y1-y0<2:return
        K=s.k*ss;a=np.zeros(((y1-y0)*ss,(x1-x0)*ss),'f4');X=(Q[:,0]*K-x0*ss)*16;Y=(Q[:,1]*K-y0*ss)*16
        for i in range(n):cv2.circle(a,(int(X[i]),int(Y[i])),max(8,int(r[i]*K*16)),float(den[i]),-1,cv2.LINE_8,4)
        if kind=='ball':
            nx,ny=-T[:,1],T[:,0];l=np.hypot(nx,ny)+1e-9;o=r*.35*wander(n,mm*6,R)
            q=np.c_[X+nx/l*o*K*16,Y+ny/l*o*K*16].astype(int);on=wander(n,mm*3,R)>-.1
            for i in range(0,n-1):
                if on[i]:cv2.line(a,tuple(map(int,q[i])),tuple(map(int,q[i+1])),float(den[i]*.62),max(1,int(w*K*.16)),cv2.LINE_8,4)
            for i in ([0] if R.random()<.5 else [])+list(np.nonzero(cu>3.2)[0][::max(1,int(mm*2))]):
                if R.random()<.35:cv2.circle(a,(int(X[i]),int(Y[i])),int(r[i]*K*16*R.uniform(1.,1.28)),1.15,-1,cv2.LINE_8,4)
        a=cv2.resize(a,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)
        if kind!='ball':
            S=s.M[y0:y1,x0:x1];S[:]=np.maximum(S,a)+.16*np.minimum(S,a)
        else:S=s.M[y0:y1,x0:x1];S[:]=np.maximum(S,a)+.12*np.minimum(S,a)
        S=s.E[y0:y1,x0:x1];S[:]=np.maximum(S,np.minimum(a,1)*(.5+.5*press))
    def text(s,xy,t,h=6.,cur=False,slant=.08,sp=1.,w=.42,kind='ball',press=1.,dry=.1,jit=1.,rise=0.,word=1.):
        """render script"""
        R=s.R;u=h/9;x,y0=xy;last=None;b=wander(len(t)+2,3.5,R)*h*.045*jit;sz=1+wander(len(t)+2,4,R)*.05*jit;sl=slant+wander(len(t)+2,5,R)*.045*jit;X0=x
        for i,c in enumerate(t):
            if c==' ':
                if last is not None:s.stroke(smooth(last),w,kind,press,dry);last=None
                x+=u*3.9*word*R.uniform(.85,1.2);continue
            S=glyph(c,cur);k=u*sz[i]*R.uniform(.97,1.03);ks=R.uniform(.93,1.08);wd=max(p[:,0].max() for p in S)-min(0,min(p[:,0].min() for p in S));y=y0+b[i]-rise*(x-X0);rot=R.normal()*.025*jit
            out=[]
            for p in S:
                q=p+R.normal(size=p.shape)*.17*jit;eq=np.r_[False,np.all(np.isclose(p[1:],p[:-1]),1)];q[eq]=q[np.nonzero(eq)[0]-1]
                px=(q[:,0]*ks+q[:,1]*sl[i])*k;py=-q[:,1]*k;out.append(np.c_[x+px*math.cos(rot)-py*math.sin(rot),y+px*math.sin(rot)+py*math.cos(rot)])
            if cur and c.isalpha():
                if last is not None:out[0]=np.vstack([last,out[0]])
                last=out.pop(0)
                if c.isupper() or c in '.,!':s.stroke(smooth(last),w,kind,press,dry);last=None
            elif last is not None:s.stroke(smooth(last),w,kind,press,dry);last=None
            for q in out:s.stroke(smooth(q),w,kind,press,dry)
            x+=(wd*ks+(1.05 if cur and c.isalpha() and not c.isupper() else 1.75)*sp)*k*R.uniform(.92,1.1) if not(cur and c.isalpha() and not c.isupper()) else (wd*ks+.75*sp-.5)*k
        if last is not None:s.stroke(smooth(last),w,kind,press,dry)
        return x
    def line(s,pts,**k):s.stroke(smooth(np.array(pts,float)),**k)
    def ring(s,c,rx,ry,turns=1.15,rot=0.,a0=-2.2,**k):
        R=s.R;t=np.linspace(0,2*math.pi*turns,int(26*turns));g=1+.05*wander(len(t),6,R)+np.linspace(.03,-.04,len(t))*R.choice([-1,1]);x=rx*g*np.cos(a0-t);y=ry*g*np.sin(a0-t)+np.linspace(0,ry*.07,len(t))
        s.stroke(smooth(np.c_[c[0]+x*math.cos(rot)-y*math.sin(rot),c[1]+x*math.sin(rot)+y*math.cos(rot)]),**k)
def T(M,rgb):
    """render script"""
    return np.power(np.array(rgb,'f4'),M[...,None])
if __name__=='__main__':
    import sys
    k=8;p=Pen(1700,1500,k,1)
    y=12
    for t in('Wilson Peralta 0123456789 $1,500 98','I = V / R = 12 / 4   5 A (3 A x 1.25 = 3.75)','Every part in the line uses up some of the','abcdefghijklmnopqrstuvwxyz! ABCDEFGHIJKLMNOP','RSTUVWXYZ jumped quickly fox'):p.text((8,y),t,h=6);y+=13
    for t in('Hay arroz con pollo en la nevera.','Aféitate ese bigote, mi amor. No llegues tarde.','Abrígate, está nevando. Dios te bendiga','La renta es el día primero - Abuela'):p.text((8,y),t,h=8,cur=True,slant=.22,w=.5);y+=15
    p.text((15,y+28),'98',h=30,w=1.3,kind='felt');p.text((70,y+20),'$1,500',h=20,w=1.6,kind='felt',slant=.12);p.ring((110,y+10),52,16,w=1.4,kind='felt')
    cv2.imwrite(sys.argv[1],(255*np.minimum(T(p.M,(.06,.10,.42))[...,::-1]**.45,1)))
