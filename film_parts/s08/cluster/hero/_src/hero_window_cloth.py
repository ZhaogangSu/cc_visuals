"""render script"""
import numpy as np,sys,time
from scipy.spatial import cKDTree
seed=int(sys.argv[1]);out=sys.argv[2];rg=np.random.default_rng(seed)
CLOSED=1.33;STACK=.36;H=2.80;FL=float(sys.argv[3]) if len(sys.argv)>3 else 2.70
dx=.019;nu=int(round(FL/dx))+1;nv=int(round(H/dx))+1;RN=12;TH=.0095
gate=.8
iu=np.linspace(0,1,nu);iv=np.linspace(0,1,nv)

ring=np.round(np.linspace(1,nu-2,RN)).astype(int)
def ring_y(s):
    """render script"""
    y0=np.linspace(.0,CLOSED,RN)+YJ;y1=np.linspace(.0,STACK,RN);lead=CLOSED+(STACK-CLOSED)*s;gap=(STACK/(RN-1));y=y0.copy()
    for k in range(RN-1,-1,-1):y[k]=min(y0[k],lead-gap*(RN-1-k))
    return np.maximum(y,y1)
amp=.055
rj=rg.normal(0,1,RN);YJ=np.r_[0,rg.normal(0,.016,RN-2),0]
def top(s):
    """render script"""
    ry=ring_y(s);yy=np.interp(np.arange(nu),ring,ry);seg=np.clip(np.searchsorted(ring,np.arange(nu),side='right')-1,0,RN-2)
    u=np.clip((np.arange(nu)-ring[seg])/(ring[seg+1]-ring[seg]),0,1);span=ry[seg+1]-ry[seg];L=(ring[seg+1]-ring[seg])*dx
    d=np.sqrt(np.maximum(L*L-span*span,1e-6))*.40
    x=-d*np.sin(np.pi*u)*(1+.16*np.clip(rj[seg],-1.6,1.6))*1.02+d*.42;lean=.05*span*np.sin(2*np.pi*u);return np.stack([x,yy+lean,np.full(nu,H)],1)
idx=lambda j,i:j*nu+i
P=np.zeros((nv*nu,3));T0=top(0.)
for j in range(nv):
    f=j/(nv-1);q=T0.copy();q[:,2]=H*(1-f);q[:,0]*=(1-.15*f);q[:,1]+=.02*f*np.sin(np.arange(nu)*.11+seed)+.0;P[j*nu:(j+1)*nu]=q
P[:,:2]+=rg.normal(0,.0012,P[:,:2].shape)

C=[]
J,I=np.meshgrid(np.arange(nv),np.arange(nu),indexing='ij')
def add(dj,di,comp,L):
    m=(J+dj<nv)&(I+di<nu)&(I+di>=0);a=idx(J,I)[m];b=idx(J+dj,I+di)[m];p=((I[m]//max(1,abs(di))%2) if di and not dj else (J[m]//max(1,dj)%2))
    if di and dj:p=J[m]%2
    for c in(0,1):C.append((a[p==c],b[p==c],comp,L))
add(0,1,2e-9,dx);add(1,0,1e-9,dx);add(1,1,6e-7,dx*2**.5);add(1,-1,6e-7,dx*2**.5);add(0,2,3e-4,2*dx);add(2,0,1e-5,2*dx);add(0,4,6e-3,4*dx);add(4,0,6e-5,4*dx)
w=np.ones(len(P));w[:nu]=0;w[-3*nu:]*=.45
rho=.42*dx*dx;w=w/rho;hand=idx(int((H-1.22)/H*(nv-1)),nu-3);hp=np.array([idx(j,i) for j in range(-3,4) for i in range(-3,2)])+hand
V=np.zeros_like(P);X=P;h=1/600.;g=np.array([0,0,-9.8])
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def sched(t):
    """render script"""
    u=t/gate
    if u<0:return 0.
    if u<1:return float(1-(1-u)**1.6) if 0 else float(smooth(u)**.85)
    b=(t-gate);return 1-.055*np.exp(-b*7)*abs(np.sin(b*15))
SET=2.4;OPEN=3.6;frames=[];times=[];rings=[];t0=time.time();off=None
nst=int((SET+OPEN)/h);pairs=None;save_at=[0.]+list(np.arange(1,31)/30*1.0)+list(1.+np.cumsum(np.linspace(.045,.16,24)));save_at=[s for s in save_at if s<OPEN-.05];si=0
for n in range(nst+1):
    t=n*h-SET;s=sched(t)
    if t>=-1e-9 and si<len(save_at) and t>=save_at[si]-1e-9:frames.append(X.copy());times.append(save_at[si]);rings.append(ring_y(s));si+=1
    damp=.990 if t<-.8 else .9965;Vn=V*damp+g*h;air=np.clip(1-h*1.6,0,1);Vn[:,0]*=air;Vn[:,1]*=1-h*.8;Q=X+Vn*h
    Q[:nu]=T=top(s) if 1 else 0

    pull=(22. if t<-.1 else 11.)*h*h;Q3=Q.reshape(nv,nu,3);Q3[1:,:,1]+=pull*(T[None,:,1]-Q3[1:,:,1]);Q3[1:,:,0]+=pull*(3.4 if t<-.05 else 2.6)*(T[None,:,0]*.9-Q3[1:,:,0]);Q=Q3.reshape(-1,3)
    wn=w
    if -.12<t<gate*1.02:
        if off is None:off=X[hp].copy()
        k=smooth((t+.12)/.12);u=np.clip(t/gate,0,1);d=np.array([.05*np.sin(np.pi*min(1,u*1.1)),(STACK-CLOSED)*min(1.03,smooth(min(1,(t+.07)/gate))**.8),.0]);tar=off+d*np.array([1,1,1]);Q[hp]+= (tar-Q[hp])*.35*k
    for a,b,comp,L in C:
        d=Q[a]-Q[b];l=np.sqrt((d*d).sum(1))+1e-12;wa,wb=wn[a],wn[b];lam=(l-L)/(wa+wb+comp/(h*h)+1e-12);d*=(lam/l)[:,None];Q[a]-=d*wa[:,None];Q[b]+=d*wb[:,None]
    if n%5==0:
        p=cKDTree(Q).query_pairs(TH*1.5,output_type='ndarray')
        if len(p):
            di=np.abs(p[:,0]%nu-p[:,1]%nu);dj=np.abs(p[:,0]//nu-p[:,1]//nu);p=p[(di>2)|(dj>2)]
        pairs=p
    if pairs is not None and len(pairs):
        a,b=pairs.T;d=Q[a]-Q[b];l=np.sqrt((d*d).sum(1))+1e-9;m=l<TH;a,b,d,l=a[m],b[m],d[m],l[m];c=(.5*(TH-l)*.6/l)[:,None]*d;np.add.at(Q,a,c*(w[a]>0)[:,None]);np.add.at(Q,b,-c*(w[b]>0)[:,None])
        rv=(Q[a]-X[a])-(Q[b]-X[b]);np.add.at(Q,a,-rv*.08*(w[a]>0)[:,None]);np.add.at(Q,b,rv*.08*(w[b]>0)[:,None])
    Q[:,2]=np.maximum(Q[:,2],.004)
    m=Q[:,0]<-.17;Q[m,0]=-.17
    V=(Q-X)/h;sp=np.sqrt((V*V).sum(1));V*=np.minimum(1,9/(sp+1e-9))[:,None];X=Q
    if n%300==0:print(n,round(t,2),'环',round(s,3),'速',round(sp.max(),2),'范围',X.min(0).round(3),X.max(0).round(3),'碰',0 if pairs is None else len(pairs),round(time.time()-t0,1),flush=True)
F=np.array([(idx(j,i),idx(j+1,i),idx(j+1,i+1),idx(j,i+1)) for j in range(nv-1) for i in range(nu-1)],np.int32)
np.savez_compressed(out,V=np.array(frames,np.float16),t=np.array(times,np.float32),ring=np.array(rings,np.float32),shape=np.array([nv,nu]),ringcol=ring,H=H);print('好',len(frames),nv,nu)
