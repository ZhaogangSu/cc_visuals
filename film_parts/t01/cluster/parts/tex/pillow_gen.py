
import numpy as np,time,math,sys
NX,NY,A,B=104,70,.375,.25; SUB=64; FPS=30; rn=np.random.default_rng(3); u=np.linspace(-1,1,NX+1); v=np.linspace(-1,1,NY+1); X,Y=np.meshgrid(A*u,B*v,indexing='ij'); r=.045
dx,dy=np.abs(X)-(A-r),np.abs(Y)-(B-r); m=(dx>0)&(dy>0); k=np.where(m,np.maximum(dx,dy)/np.maximum(1e-9,np.hypot(dx,dy)),1); X=np.where(m,np.sign(X)*(A-r+dx*k),X); Y=np.where(m,np.sign(Y)*(B-r+dy*k),Y)
R0=np.stack([X,Y,0*X],-1); x=np.stack([R0,R0]).astype(np.float64); from numpy.lib.stride_tricks import sliding_window_view
bd=np.zeros((NX+1,NY+1),bool); bd[0]=bd[-1]=True; bd[:,0]=bd[:,-1]=True
nz=np.zeros((NX+1,NY+1))
for s in(6,13,29):
    g=rn.normal(size=(s+3,s+3)); gx,gy=(u+1)/2*s,(v+1)/2*s; i,j=gx.astype(int),gy.astype(int); fx,fy=(gx-i)[:,None],(gy-j)[None]; nz+=((g[i][:,j]*(1-fy)+g[i][:,j+1]*fy)*(1-fx)+(g[i+1][:,j]*(1-fy)+g[i+1][:,j+1]*fy)*fx)/s
x[0,...,2]+=np.where(bd,0,.004+.004*nz); x[1,...,2]-=np.where(bd,0,.004+.004*nz[::-1])
R=np.stack([R0,R0]); S=slice
C=[]
def add(a,b,comp):
    L=np.linalg.norm(R[a]-R[b],axis=-1); C.append((a,b,L,comp))
E=S(None)
def pairs(n,st):
    out=[]
    for o in range(2*st): a=np.arange(o,n+1-st,2*st); out.append((a,a+st)) if len(a) else None
    return out
def cont(a): return S(a[0],a[-1]+1,(a[1]-a[0]) if len(a)>1 else 1)
for st,cp in((1,0.0),(2,None)):
    for a,b in pairs(NX,st): add((E,cont(a),E),(E,cont(b),E),cp)
    for a,b in pairs(NY,st): add((E,E,cont(a)),(E,E,cont(b)),cp)
for o in(0,1):
    a=np.arange(o,NX,2)
    add((E,cont(a),S(0,-1)),(E,cont(a+1),S(1,None)),3e-7); add((E,cont(a+1),S(0,-1)),(E,cont(a),S(1,None)),3e-7)
MASS=1.25/(2*(NX+1)*(NY+1)); W=1/MASS
def nrm(x):
    n=np.zeros_like(x); d1=x[:,1:,1:]-x[:,:-1,:-1]; d2=x[:,:-1,1:]-x[:,1:,:-1]; f=np.cross(d1,d2)*.5; f[1]*=-1; n[:,1:,1:]+=f/4;n[:,:-1,:-1]+=f/4;n[:,1:,:-1]+=f/4;n[:,:-1,1:]+=f/4
    c=(x[:,1:,1:]+x[:,:-1,:-1]+x[:,1:,:-1]+x[:,:-1,1:])/4; vol=(c*f).sum()/3; w=n[0]+n[1]; n[0][wd]=w[wd]; n[1][wd]=w[wd]; return n,vol
wd=bd.copy()
def tear(e): wd[:]=bd; q=np.abs(u+.04)<e; wd[q,-1]=False
def weld(x): a=(x[0][wd]+x[1][wd])*.5; x[0][wd]=a; x[1][wd]=a
_d=np.load('pillow_bed.npz'); _H=_d['H'].copy(); ZR=.75
for _ in range(3): _H[1:-1,1:-1]=(_H[1:-1,1:-1]*2+_H[2:,1:-1]+_H[:-2,1:-1]+_H[1:-1,2:]+_H[1:-1,:-2])/6
def bed(x):
    c,s=math.cos(-1.22),math.sin(-1.22); X=.41+c*x[...,0]-s*x[...,1]; Y=1.47+s*x[...,0]+c*x[...,1]; a=np.clip((X-_d['xs'][0])/.01,0,_H.shape[0]-1.01); b=np.clip((Y-_d['ys'][0])/.01,0,_H.shape[1]-1.01); i,j=a.astype(int),b.astype(int); a-=i; b-=j; return (_H[i,j]*(1-a)+_H[i+1,j]*a)*(1-b)+(_H[i,j+1]*(1-a)+_H[i+1,j+1]*a)*b-ZR
def solve(x,dt,ben):
    for a,b,L,cp in C:
        d=x[a]-x[b]; l=np.linalg.norm(d,axis=-1)+1e-12; bnd=cp is None; c=l-L; al=(ben if bnd else cp+0*c)/dt**2
        if bnd: k=np.where(c<0,c,0)/(2*W+al)*1.0
        else: k=c/(2*W+al)
        d*=(W*k/l)[...,None]; x[a]-=d; x[b]+=d
    weld(x)
def rot(ax,an): ax=np.array(ax,float)/np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+math.sin(an)*K+(1-math.cos(an))*K@K
v_=np.zeros_like(x); RD=0; dt=1/FPS/SUB; P0=float(sys.argv[1]) if len(sys.argv)>1 else 45.; t=time.time(); out=[]; TI=30; VT=34.
def rigid(x,v):
    q=x.reshape(-1,3); w=v.reshape(-1,3); c=q.mean(0); m=w.mean(0); r=q-c; L=np.cross(r,w-m).sum(0); I=(r*r).sum()*np.eye(3)-r.T@r; return m+np.cross(np.linalg.solve(I,L),x-c)
def step(g,Vt,air,ben,floor,thick,fr=.55):
    global x,v_
    n,vol=nrm(x); e=(Vt/1000-vol)/(Vt/1000); P=P0*np.clip(e*8,0,1)+1200*np.clip(e-.12,0,.5)*(floor and 1 or 0)*(Vt/34.)**2; v_[:]+=dt*(np.array((0,0,g))+n*P*W); rg=rigid(x,v_); v_=rg*math.exp(-RD*dt)+(v_-rg)*math.exp(-air*dt)
    if True:
        s=v_.copy(); s[:,1:-1,1:-1]=(v_[:,2:,1:-1]+v_[:,:-2,1:-1]+v_[:,1:-1,2:]+v_[:,1:-1,:-2])/4; v_+=.12*(s-v_)
    xp=x.copy(); x=x+v_*dt; solve(x,dt,ben)

    if thick is not None:
        d=x[0]-x[1]; nn=n[0]-n[1]; nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-12; h=(d*nn).sum(-1); k=np.maximum(0,thick-h)*.25; x[0]+=nn*k[...,None]; x[1]-=nn*k[...,None]
    if floor:
        z0=bed(x)-.018*np.exp(-((x[...,0]**2+x[...,1]**2)/.05)); pen=z0-x[...,2]; c=pen>0; x[...,2]+=np.where(c,pen,0); t_=x[...,:2]-xp[...,:2]; l=np.linalg.norm(t_,axis=-1)+1e-12; f=np.where(c,np.minimum(1,(fr*pen+.00004)/l),0); x[...,:2]-=t_*f[...,None]
    weld(x); v_=(x-xp)/dt; return vol
for f in range(TI):
    for _ in range(SUB): vol=step(0,VT*min(1,(f+2)/12),14,9e-5,False,None)
    if f%5==4: print('充',f,round(time.time()-t,1),'大小',np.ptp(x.reshape(-1,3),axis=0).round(3),'体积L',round(vol*1000,2),flush=True)
x-=x.reshape(-1,3).mean(0); H0=x[0,...,2]-x[1,...,2]; THK=np.clip(H0,0,None)
base=x.copy(); M=rot((0,0,1),.0)@rot((1,0,0),.46)@rot((0,1,0),-.30); HIT=9; VEL=np.array((-.75,1.9,-5.2)); YAW=-1.22; c,s=math.cos(-YAW),math.sin(-YAW); vl=np.array((c*VEL[0]-s*VEL[1],s*VEL[0]+c*VEL[1],VEL[2])); om=np.array((-1.6,1.0,.5))
x=x@M.T; T=HIT/FPS; x[...,2]+=-x[...,2].min(); x+=np.array((0,0,0))-vl*T+np.array((0,0,.5*9.81*T*T))*1.0; x[...,:2]+=0; cen=x.reshape(-1,3).mean(0); v_=np.cross(om,x-cen)+vl-np.array((0,0,-9.81))*0; v_[...,2]-=0
out=[x.copy()]
for f in range(1,HIT+62):
    n=f-HIT; P=VT*(1 if n<1 else .50+.30*math.exp(-(n-1)/5)); th=None; tear(0 if n<1 else min(.42,.16*n)); RD=0 if n<1 else 11*math.exp(-n/9)
    for _ in range(SUB): vol=step(-9.81,P,12 if n<3 else 16,9e-5,True,th)
    out.append(x.copy())
    if n in(-3,-1,0,1,2,3,4,6,8,10,14,20,30,45,60): q=x.reshape(-1,3); print('帧',n,round(time.time()-t,1),'心',q.mean(0).round(3),'尺寸',np.ptp(q,axis=0).round(3),'低',q[:,2].min().round(3),'体积',round(vol*1000,1),flush=True)
k=13000; np.savez_compressed('pillow_sim.npz',P=np.round(np.array(out)*k).astype(np.int16),base=np.round(base*k).astype(np.int16),HIT=HIT)
