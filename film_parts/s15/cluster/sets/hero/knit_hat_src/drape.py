"""render script"""
import numpy as np, sys, time, os
from scipy.spatial import cKDTree
SEED=int(sys.argv[1]) if len(sys.argv)>1 else 1; OUT=sys.argv[2] if len(sys.argv)>2 else 'sim.npz'
STIFF=float(sys.argv[3]) if len(sys.argv)>3 else 1.; LEAN=float(sys.argv[4]) if len(sys.argv)>4 else 1.
R=np.random.default_rng(SEED)
NU=84; RIB=28; BODY=26; CROWN=22; NV=RIB+BODY+CROWN+1; W,H=5.644,4.233
def m_of(v):
    k=np.clip((np.asarray(v,float)-(RIB+BODY))/2,0,11); return 12-k
wu=np.array([W*(.90 if v<RIB else 1.0)*m_of(v)/12 for v in range(NV)]); wu[-1]=1.6; wu[-2]=min(wu[-2],3.2)

F=RIB//2; th=np.arange(NU)*2*np.pi/NU; X=np.zeros((NV,NU,3)); rr=NU*W/2/np.pi
z=0; r=rr
prof=[]
for v in range(NV):
    if v<=F: prof.append((rr*.93+7.5*np.sin(np.pi*min(1,(F-v)/3)/2),(F-v)*H))
    elif v<=RIB+BODY: prof.append((rr*.93,(v-F)*H))
    else:
        rad=wu[v]*NU/2/np.pi; pr=prof[-1]; prof.append((min(rad,pr[0]),pr[1]+np.sqrt(max(.2,H*H-(pr[0]-min(rad,pr[0]))**2))))
for v,(a,b) in enumerate(prof):
    X[v,:,0]=a*np.cos(th); X[v,:,1]=a*np.sin(th); X[v,:,2]=b
ztop=prof[-1][1]
s=np.clip(X[...,2]/ztop,0,1)
a0=.5+.3*R.normal()
X[...,0]*=1.10; X[...,1]*=.90
X[...,0]+=LEAN*26*s**2*np.cos(a0+2.4); X[...,1]+=LEAN*26*s**2*np.sin(a0+2.4)
for k in range(9):
    a=R.uniform(0,6.28); f=R.integers(2,5); X[...,:2]*=(1+.012*np.sin(f*th+a)*s)[...,None]
T=np.array([[1,0,0],[0,np.cos(.16),-np.sin(.16)],[0,np.sin(.16),np.cos(.16)]]); X=X@T.T; X[...,2]+=12
P=np.ascontiguousarray(X.reshape(-1,3).copy()); idx=np.arange(NV*NU).reshape(NV,NU)
def gz(x,y): return 2.6*np.sin(x*.071+1)*np.cos(y*.083)+1.6*np.sin(x*.13-y*.11+2)+1.0*np.sin(x*.05+y*.19)

CS=.02
C=[]
def add(I,J,L,c,mode=0,colors=2,ax=0):
    pass
def pairs(dv,du,rest,comp,mode=0):
    n=max(abs(dv),abs(du));
    for col in range(2*n):
        if du and not dv:
            u=np.arange(NU)[(np.arange(NU)%(2*n))//1==col]; v=np.arange(NV); vv,uu=np.meshgrid(v,u,indexing='ij')
        else:
            v=np.arange(NV-dv)[(np.arange(NV-dv)%(2*n))==col]; vv,uu=np.meshgrid(v,np.arange(NU),indexing='ij')
        i=idx[vv,uu].ravel(); j=idx[vv+dv,(uu+du)%NU].ravel()

        C.append((i,j,rest(vv,uu).ravel(),np.broadcast_to(comp(vv) if callable(comp) else comp,vv.shape).ravel().astype(float),mode))
RU=lambda k:(lambda v,u: wu[v]*k*1.0)
rib=lambda v:(v<RIB)
pairs(0,1,RU(1),lambda v:np.where(rib(v),6e-5,4e-5))
pairs(1,0,lambda v,u:np.full(v.shape,H),2e-5)
pairs(1,1,lambda v,u:np.hypot(H,(wu[v]+wu[v+1])/2),4e-4); pairs(1,-1,lambda v,u:np.hypot(H,(wu[v]+wu[v+1])/2),4e-4)
def bl(k): return lambda v,u: 2*wu[v]*NU/2/np.pi*np.sin(np.pi*k/NU)*1.0
b=1/STIFF
pairs(0,2,RU(2*.985),lambda v:np.where(rib(v),6e-3,3e-2)*b,1); pairs(0,4,RU(4*.93),lambda v:np.where(rib(v),1.2e-2,9e-2)*b,1)
def sk(k):
    def g(v,u): return np.full(v.shape,H*k*(.985 if k==2 else .93))
    return g
def fold(k): return lambda v: np.where((v<=F)&(v+k>=F),1e3,np.where(v+k<RIB,3e-3,2e-2*(1 if k==2 else 3))*b)
pairs(2,0,sk(2),fold(2),1); pairs(4,0,sk(4),fold(4),1)

ti=np.concatenate([idx[v] for v in range(0,F-2)]); tj=np.concatenate([idx[2*F-v] for v in range(0,F-2)])
inv=np.ones(len(P)); V=np.zeros_like(P); dt=1/60/10; g=-9810.
vi=np.repeat(np.arange(NV),NU); ui=np.tile(np.arange(NU),NV)
Hc=6.0
import ctypes,os
lib=ctypes.CDLL(os.path.abspath('core.so')); dp=ctypes.POINTER(ctypes.c_double); ip=ctypes.POINTER(ctypes.c_int); D=lambda a:a.ctypes.data_as(dp); I_=lambda a:a.ctypes.data_as(ip); cd=ctypes.c_double
CI,CJ=[np.concatenate([c[k] for c in C]).astype(np.int32) for k in(0,1)]; CL,CC=[np.concatenate([c[k] for c in C]).astype(float) for k in(2,3)]; CM=np.concatenate([np.full(len(c[0]),c[4]) for c in C]).astype(np.int32)
TI,TJ=ti.astype(np.int32),tj.astype(np.int32); QQ=np.zeros_like(P); CC=CC*CS
def step(P,V,press,pinch,mu,damp,drag):
    acc=np.zeros_like(P)
    if press:
        Q=P.reshape(NV,NU,3); du=np.roll(Q,-1,1)-np.roll(Q,1,1); dv=np.zeros_like(Q); dv[1:-1]=Q[2:]-Q[:-2]; n=np.cross(du,dv).reshape(-1,3); a=np.linalg.norm(n,axis=1)/4
        n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; n[vi<=F]*=0; acc=n*np.minimum(a/(W*H),1.5)[:,None]*press*9810
    pt=np.zeros_like(P); pw=np.zeros(len(P))
    if pinch is not None: pt[pinch[0]]=pinch[1]; pw[pinch[0]]=.3
    i,j=nbr; i=i.astype(np.int32); j=j.astype(np.int32)
    lib.sub(len(P),D(P),D(V),len(CI),I_(CI),I_(CJ),D(CL),D(CC),I_(CM),len(TI),I_(TI),I_(TJ),cd(TL),len(i),I_(i),I_(j),cd(Hc),cd(dt),cd(drag),cd(mu),cd(.06),D(acc),D(pt),D(pw),6,cd(damp),D(QQ))
    return P,V
def neighbours(P):
    q=cKDTree(P).query_pairs(Hc*1.35,output_type='ndarray')
    i,j=q[:,0],q[:,1]; du=abs(ui[i]-ui[j]); du=np.minimum(du,NU-du); dv=abs(vi[i]-vi[j]); cr=(vi[i]>RIB+BODY)&(vi[j]>RIB+BODY)
    near=(dv<=2)&(du<=np.where(cr,99,2)); near|=(dv<=2)&(vi[i]>RIB+BODY+16); near|=cr&(dv<=2)&(du*wu[np.minimum(vi[i],vi[j])]<14)
    return i[~near],j[~near]
t0=time.time(); snaps={}
top=idx[RIB+BODY+3:RIB+BODY+20,:]; A=top[:,6:22].ravel(); B_=top[:,48:64].ravel(); I=np.r_[A,B_]
TL=float(os.environ.get("TL","9.5")); N0,N1=120,330; PR=float(os.environ.get("PR",".95")); PR1=float(os.environ.get("PR1",".3"))
for fr in range(N1):
    nbr=neighbours(P)
    pin=None; press=0
    if fr<45:
        c=P[I].mean(0); tgt=P[I].copy(); tgt[:,:2]=c[:2]+(P[I][:,:2]-c[:2])*.9; tgt[:,2]=P[I][:,2]-.02; pin=(I,tgt); press=.25
    elif fr<N0: press=PR
    elif fr<N0+130: press=PR+(PR1-PR)*(fr-N0)/130
    else: press=PR1
    drag=8 if fr<N1-60 else 25
    for k in range(10): P,V=step(P,V,press,pin,.6,.995,drag)
    if fr==N0-1: snaps['P0']=P.copy(); print('P0 top',np.sort(P[:,2])[-20:].mean(),flush=True)
    if fr%60==0: print(fr,round(time.time()-t0),'top',P[:,2].max().round(1),'v',np.linalg.norm(V,axis=1).mean().round(1),flush=True)
snaps['P1']=P
np.savez(OUT,**{k:v.reshape(NV,NU,3) for k,v in snaps.items()},wu=wu,meta=np.array([NU,RIB,BODY,CROWN]))
for k,v in snaps.items(): print(k,v.min(0).round(),v.max(0).round())
