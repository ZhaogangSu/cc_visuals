"""render script"""
import numpy as np
NS=14
D=.0036

P=[(-.22,.30),(-.05,.62),(.16,1.02),(.40,1.86),(.50,2.02),(.55,1.70),(.62,1.05),(.74,.42),(.84,.34),(1.00,.86),(1.24,1.70),(1.37,1.92),(1.42,1.55),(1.40,.80),(1.47,.20),(1.66,-.02),(1.93,.16),
   (2.22,.46),(2.49,.80),(2.46,1.03),(2.24,1.02),(2.06,.66),(2.10,.22),(2.32,-.02),(2.66,.10),(2.95,.52),(3.22,1.30),(3.37,2.02),(3.30,2.30),(3.13,2.16),(3.02,1.50),(2.99,.72),(3.08,.14),(3.30,-.03),(3.62,.20),(3.86,.52)]
SU,SV,SL=.0600,.0870,.16
def spine(n=18):
    p=np.array(P,float);q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);out=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3];t=np.linspace(0,1,n,endpoint=False)[:,None];out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    r=np.vstack(out+[p[-1:]]);r[:,0]+=SL*r[:,1];r=r*(SU,SV);r-=(r.min(0)+r.max(0))/2
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(r,axis=0).T))];return r,s/s[-1]
C,A=spine()
def _near(U,V):
    """render script"""
    d=np.full(U.shape,1e9);a=np.zeros(U.shape)
    for i in range(len(C)-1):
        p,q=C[i],C[i+1];e=q-p;L=e@e+1e-18;t=np.clip(((U-p[0])*e[0]+(V-p[1])*e[1])/L,0,1);x=np.hypot(U-p[0]-t*e[0],V-p[1]-t*e[1]);k=x<d;d[k]=x[k];a[k]=(A[i]+(A[i+1]-A[i])*t)[k]
    return d,a
def field(U,V):
    out=[];near={}

    e=np.linspace(0,1,NS+1);tot=None
    d,a=_near(U,V)
    q=np.sin(U*71+V*23+1.)*np.sin(V*58-U*31+.6)
    e0=np.hypot(U-C[0,0],V-C[0,1]);e1=np.hypot(U-C[-1,0],V-C[-1,1])
    w=.0088*(1+.20*q);dep=D*(1+.22*np.sin(U*47-V*38+2.))*np.clip(e0/.022+.35,0,1)*np.clip(e1/.030+.25,0,1)
    soft=np.exp(-(d/w)**2)
    cre=np.clip(1-d/.0030,0,1)**1.25
    lip=np.exp(-((d-.0155)/.0050)**2)
    h=-dep*(.50*soft+.50*cre)+dep*.13*lip
    ed=.35/NS
    for i in range(NS):
        lo=1. if i==0 else np.clip((a-e[i]+ed)/(2*ed),0,1);hi=1. if i==NS-1 else np.clip((e[i+1]-a+ed)/(2*ed),0,1);w_=lo*hi if 0<i<NS-1 else (hi if i==0 else lo);out.append(h*w_)
    return out,d

F=[(-.092,.072,-.172,.118,.75,4.6),(-.050,-.052,-.090,-.122,.7,4.4),(-.036,.076,.040,.108,.6,4.2),(-.008,-.082,.046,-.128,.65,4.2),(.104,.088,.176,.130,.8,4.8),(.108,-.056,.190,-.084,.7,4.6),(-.112,-.050,-.186,-.074,.7,4.6),(.050,.020,.086,.074,.4,3.2)]
def folds(U,V):
    h=np.zeros(U.shape)
    for u0,v0,u1,v1,a,w in F:
        e=np.array((u1-u0,v1-v0));L=np.hypot(*e);e/=L;s=((U-u0)*e[0]+(V-v0)*e[1])/L;x=-(U-u0)*e[1]+(V-v0)*e[0]+.0028*np.sin(s*4.2+u0*70);w_=w*1e-3*(.7+.9*np.clip(s,0,1))
        g=np.clip(s/.35,0,1)*np.clip((1-s)/.75,0,1);h+=a*1e-3*g*(np.exp(-(x/w_)**2)-.45*np.exp(-((x-1.9*w_)/w_)**2))
    return h
