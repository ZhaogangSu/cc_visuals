"""render script"""
import math, random
import numpy as np
from mathutils import Quaternion, Euler
HF_Y=[-.685,-.70,-.73,-.775,-.82,-.865,-.91,-.955,-1.0,-1.045]
HF_C=[.985,1.007,1.0175,1.031,1.0355,1.0355,1.0335,1.0265,1.0165,1.006]
def ground(x,y): return np.interp(-y,[-v for v in HF_Y],HF_C)+.0012
def glass(x,y): return 1.391-(-.55-y)*.673-.11*x*x-.008
S12=np.array([[a,b,c] for a in(-1,1) for b in(-1,1) for c in(-1,1)]+[[a,b,-1] for a in(-1,0,1) for b in(-1,0,1)],float)
class Box:
    __slots__=('c','q','h','R','ext')
    def __init__(s,c,q,h): s.h=np.array(h,float); s.ext=float(np.linalg.norm(s.h)); s.set(c,q)
    def set(s,c,q): s.c=np.array(c,float); s.q=q; s.R=np.array(q.to_matrix())
    def pts(s): return (S12*s.h)@s.R.T+s.c
def hits(b,Bs,tol=.0004):
    for o in Bs:
        d=o.c-b.c
        if float(d@d)>(o.ext+b.ext)**2: continue
        ax=[*b.R.T,*o.R.T]
        for u in b.R.T:
            for v in o.R.T:
                w=np.cross(u,v); n=float(w@w)
                if n>1e-6: ax.append(w/math.sqrt(n))
        ax=np.array(ax); r=(np.abs(ax@b.R)*b.h).sum(1)+(np.abs(ax@o.R)*o.h).sum(1)
        if not np.any(np.abs(ax@d)>r-tol): return True
    return False
def ok(b,Bs):
    p=b.pts(); x,y,z=p[:,0],p[:,1],p[:,2]
    if x.min()<-.72 or y.max()>-.652 or y.min()<-1.04 or np.any(z<ground(x,y)) or np.any(z>glass(x,y)): return False
    return not hits(b,Bs)
def lift(b,Bs,top=.12):
    c0=b.c.copy()
    for i in range(int(top/.0015)):
        b.set(c0+np.array([0,0,.0015*i]),b.q)
        if ok(b,Bs): return True
    b.set(c0,b.q); return False
def settle(b,Bs,r,n,ts=.0015,rs=.03,rz=.006):
    for i in range(n):
        k=1-.8*i/n; c0,q0=b.c.copy(),b.q.copy(); dq=Euler((r.gauss(0,rs*k),r.gauss(0,rs*k),r.gauss(0,rz*k))).to_quaternion()
        b.set(c0+np.array([r.gauss(0,ts*k),r.gauss(0,ts*k),-abs(r.gauss(0,.003*k))]),(dq@q0).normalized())
        if not ok(b,Bs):
            b.set(c0+np.array([0,0,-.001*k]),q0)
            if not ok(b,Bs): b.set(c0,q0)
    for st in(.003,.001,.0003):
        while True:
            c0=b.c.copy(); b.set(c0-np.array([0,0,st]),b.q)
            if not ok(b,Bs): b.set(c0,b.q); break
def flat(yaw,lean=88,roll=0):
    """render script"""
    return Euler((0,0,math.radians(180+yaw))).to_quaternion()@Euler((math.radians(90-lean),0,0)).to_quaternion()@Euler((0,0,math.radians(roll))).to_quaternion()
ORDER=[]
def stack(P):
    """render script"""
    n=len(P); g=np.linspace(-1,1,9); U,V=[a.ravel() for a in np.meshgrid(g,g)]; ab=[set() for _ in P]
    def z(b,x,y): u=b.R[:,2]; return b.c[2]-((x-b.c[0])*u[0]+(y-b.c[1])*u[1])/u[2]
    for i in range(n):
        for j in range(n):
            if i==j: continue
            a,b=P[i][1],P[j][1]; X=a.c+np.outer(U*a.h[0],a.R[:,0])+np.outer(V*a.h[1],a.R[:,1]); zb=z(b,X[:,0],X[:,1]); L=(np.c_[X[:,:2],zb]-b.c)@b.R; m=(abs(L[:,0])<b.h[0])&(abs(L[:,1])<b.h[1])
            if m.any(): (ab[i] if np.median(X[m,2]-zb[m])>0 else ab[j]).add(j if np.median(X[m,2]-zb[m])>0 else i)
    out=[]; left=sorted(range(n),key=lambda i:P[i][1].c[2])
    while left:
        k=next((i for i in left if not(ab[i]&set(left))),left[0]); left.remove(k); out.append(P[k][0]['id'])
    return out
def simulate(items,bumps,solid,seed=62):
    """render script"""
    r=random.Random(seed); out={}; P=[]; ORDER.clear()
    ev=sorted([(it['land'],1,i) for i,it in enumerate(items)]+[(f,0,-1) for f in bumps])
    for f,kind,i in ev:
        P=[p for p in P if p[0].get('gone',9e9)>f]; S=solid(f)
        if kind==0:
            P.sort(key=lambda p:p[1].c[2]); done=[]
            for it,b in P:
                c0,q0=b.c.copy(),b.q.copy(); good=False
                for t in range(7):
                    g=(1-t/6); dq=Euler((0,0,r.gauss(0,.035)*g)).to_quaternion(); b.set(c0+np.array([-it['slide']*r.uniform(.6,1.4)*g,r.uniform(-.001,.004)*g,0]),dq@q0)
                    if lift(b,done+S,.03 if t<6 else .15): good=True; break
                if good: settle(b,done+S,r,45)
                done.append(b); out[it['id']].append((f,'bump',b.c.copy(),b.q.copy(),.005+r.uniform(0,.006)+.10*max(0,c0[2]-1.04)))
        else:
            it=items[i]; Bs=[p[1] for p in P]+S; b=Box((*it['at'],1.12),it['q'],it['h'])
            for z in np.arange(1.125,1.03,-.004):
                b.set((*it['at'],z),it['q'])
                if ok(b,Bs): break
            else:
                if not lift(b,Bs): print('PILE 放不下',it['id'])
            settle(b,Bs,r,it.get('n',120)); P.append((it,b)); out[it['id']]=[(f,'land',b.c.copy(),b.q.copy(),0)]
        ORDER.append((f,stack(P)))
    B=[p[1] for p in P]; print('PILE 最后',len(B),'互穿',sum(hits(b,B[:i],.0008) for i,b in enumerate(B)))
    return out

class Drape:
    """render script"""
    def __init__(s,co,n=26):
        co=np.asarray(co,float); s.co=co; s.lo=co[:,:2].min(0); s.sz=np.maximum(co[:,:2].max(0)-s.lo,1e-6); s.n=n
        g=(co[:,:2]-s.lo)/s.sz*(n-1); s.i=np.clip(g.astype(int),0,n-2); s.f=g-s.i
        z=np.full((n,n),np.nan); k=np.rint(g).astype(int)
        for (a,b),v in zip(k,co[:,2]): z[b,a]=v if np.isnan(z[b,a]) else min(z[b,a],v)
        while np.isnan(z).any():
            q=np.pad(z,1,constant_values=np.nan); st=np.stack([q[:-2,1:-1],q[2:,1:-1],q[1:-1,:-2],q[1:-1,2:]]); c=(~np.isnan(st)).sum(0); m=np.where(c>0,np.nansum(st,0)/np.maximum(c,1),np.nan); z=np.where(np.isnan(z),m,z)
        s.z=z; u=np.linspace(0,1,n); X,Y=np.meshgrid(u*s.sz[0]+s.lo[0],u*s.sz[1]+s.lo[1]); s.P=np.stack([X,Y,z],-1).reshape(-1,3)
    def solve(s,c,q,top,sag=.10,eps=.0010,it=160,cap=.010):
        """render script"""
        R=np.array(q.to_matrix()); W=s.P@R.T+np.asarray(c); n=s.n; Z=W[:,2].reshape(n,n); S=np.array([top(x,y) for x,y in W[:,:2]]).reshape(n,n)+eps; S=np.where((S>Z+.014)&(S<5),Z-.0005,S); Q=np.pad(S,1,mode='edge'); S=np.maximum.reduce([Q[1+a:n+1+a,1+b:n+1+b] for a in(-1,0,1) for b in(-1,0,1)])
        Z=W[:,2].reshape(n,n)
        gap=Z-S; m=gap<.5; d0=np.quantile(gap[m],sag) if m.any() else 0; base=Z-max(d0,-.02); d=np.where(m,np.maximum(0,S-base),0.)
        lo=d.copy()
        for k in range(it):
            e=np.pad(d,1,mode='edge'); d=np.maximum(lo,.25*(e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])*.985)
        D_=d-max(d0,-.02); a,b=s.i[:,0],s.i[:,1]; fx,fy=s.f[:,0],s.f[:,1]
        v=D_[b,a]*(1-fx)*(1-fy)+D_[b,a+1]*fx*(1-fy)+D_[b+1,a]*(1-fx)*fy+D_[b+1,a+1]*fx*fy
        return np.outer(v,R.T@np.array([0,0,1.]))
