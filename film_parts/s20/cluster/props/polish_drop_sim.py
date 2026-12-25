"""render script"""
import numpy as np, sys, copy, pickle
from scipy.linalg import solve_banded
RHO,G,GAM=1.03,9810.,27000.
class Sim:
    def __init__(s,R0,V,n=110,mu=1.5,top='pin'):
        s.R0,s.mu,s.top=R0,mu*1000.,top; s.g=G; s.lam=0.; s.nn=1.; s.muinf=0.

        w=np.linspace(1,0,n+1)**1.6; w=1-w; s.V=np.diff(w)*V
        L=2*V/(np.pi*R0**2); u=np.linspace(0,1,4000); r=R0*np.sqrt(1-u**2); c=np.cumsum(r**2); c/=c[-1]
        s.z=np.interp(w,c,u*L*0.75); s.z[0]=0; s.v=np.zeros(n+1); s.t=0
    def geo(s,z):
        d=np.diff(z); h=np.sqrt(s.V/(np.pi*d)); m=(z[1:]+z[:-1])/2; return d,h,m
    def area_grad(s,z):
        d,h,m=s.geo(z)
        a=np.concatenate([[z[0]],m,[z[-1]]]); r=np.concatenate([[s.R0 if s.top=='pin' else 0.],h,[0.]])
        da=np.diff(a); dr=np.diff(r); l=np.sqrt(da**2+dr**2)+1e-12; S=r[1:]+r[:-1]
        A=np.pi*(S*l).sum()
        gs=np.pi*l; ga=np.pi*S*da/l; gr=np.pi*S*dr/l
        Ga=np.zeros(len(a)); Gr=np.zeros(len(a))
        Ga[1:]+=ga; Ga[:-1]-=ga; Gr[1:]+=gs+gr; Gr[:-1]+=gs-gr
        gz=np.zeros(len(z)); gz[0]+=Ga[0]; gz[-1]+=Ga[-1]; gm=Ga[1:-1]; gz[1:]+=gm/2; gz[:-1]+=gm/2
        gd=Gr[1:-1]*(-h/(2*d)); gz[1:]+=gd; gz[:-1]-=gd
        return A,gz
    def grad(s,z,dt,zp,vp,inert=1.):
        A,gA=s.area_grad(z); g=GAM*gA
        w=RHO*s.g*s.V/2; g[1:]-=w; g[:-1]-=w
        d=np.diff(z); dp=np.diff(zp); f=3*s.me*s.V*np.log(d/dp)/dt/d; g[1:]+=f; g[:-1]-=f
        M=np.zeros(len(z)); M[1:]+=RHO*s.V/2; M[:-1]+=RHO*s.V/2
        g+=inert*M*(z-zp-vp*dt)/dt**2
        if s.top=='pin': g[0]=(z[0])*1e7
        return g
    def step(s,dt,inert=1.):
        zp,vp=s.z.copy(),s.v.copy(); z=zp.copy(); e=np.diff(s.v)/np.diff(s.z); s.me=s.mu*(1+(s.lam*e)**2)**((s.nn-1)/2)+s.muinf
        if inert: z=zp+vp*dt*.9
        if (np.diff(z)<=0).any(): z=zp.copy()
        n=len(z); B=3
        for it in range(25):
            g=s.grad(z,dt,zp,vp,inert); J=np.zeros((2*B+1,n))
            e=1e-6*np.minimum(np.concatenate([np.diff(z),[1e9]]),np.concatenate([[1e9],np.diff(z)]))
            for c in range(2*B+1):
                p=np.zeros(n); p[c::2*B+1]=e[c::2*B+1]; dg=s.grad(z+p,dt,zp,vp,inert)-s.grad(z-p,dt,zp,vp,inert)
                j=np.arange(c,n,2*B+1)
                for k in range(-B,B+1):
                    q=j[(j+k>=0)&(j+k<n)]; J[B+k,q]=dg[q+k]/(2*e[q])
            dz=-solve_banded((B,B),J,g); a=1.
            a=min(1.,.4/max(1e-12,np.max(np.abs(np.diff(dz))/np.diff(z))))
            z=z+a*dz
            if a==1. and np.abs(dz).max()<1e-6: break
        else: return False
        s.v=(z-zp)/dt; s.z=z; s.t+=dt; return True
    def remesh(s,lmax=.2):
        d,h,m=s.geo(s.z); lim=np.clip(.5*h,.05,lmax); k=d>lim*1.6
        if k.any():
            V,z,v=[],[s.z[0]],[s.v[0]]
            for i in range(len(d)):
                if k[i]: V+=[s.V[i]/2]*2; z+=[(s.z[i]+s.z[i+1])/2,s.z[i+1]]; v+=[(s.v[i]+s.v[i+1])/2,s.v[i+1]]
                else: V.append(s.V[i]); z.append(s.z[i+1]); v.append(s.v[i+1])
            s.V,s.z,s.v=map(np.array,(V,z,v))
    def prof(s):
        d,h,m=s.geo(s.z); return np.concatenate([[s.z[0]],m,[s.z[-1]]]),np.concatenate([[s.R0 if s.top=='pin' else 0.],h,[0.]])
def static(s,V,T=20.):
    """render script"""
    s.V*=V/s.V.sum(); s.v[:]=0; dt=1e-4; t=0
    while t<T:
        o=s.z.copy(); ok=s.step(dt,0.)
        if not ok or np.abs(s.z-o).max()>.3: s.z=o; dt/=3; assert dt>1e-9; continue
        t+=dt; r=np.abs(s.z-o).max()/dt; dt*=1.8
        if s.z[-1]>4*s.R0+3: return False
        if r<1e-4 and t>.5: break
    s.v[:]=0; return True
def run(q,T,name,zend=None):
    H=[(0.,)+q.prof()]; dt=2e-5; n=0
    while q.t<T:
        o=(q.V.copy(),q.z.copy(),q.v.copy(),q.t); ok=q.step(dt)
        if not ok or np.abs(q.z-o[1]).max()>.3:
            q.V,q.z,q.v,q.t=o; dt/=2; assert dt>1e-9,name; continue

        dz=np.diff(q.z); j=np.where(dz<.004)[0]
        if len(j) and len(q.V)>60:
            j=j[0]; i=j if j<len(q.V)-1 else j-1
            q.V=np.concatenate([q.V[:i],[q.V[i]+q.V[i+1]],q.V[i+2:]]); q.z=np.delete(q.z,i+1); q.v=np.delete(q.v,i+1)
        q.remesh(); H.append((q.t,)+q.prof()); dt=min(dt*1.2,.02); n+=1
        if n%100==0: print(name,'t %.4f z %.2f..%.2f rmax %.2f n %d dt %.6f'%(q.t,q.z[0],q.z[-1],H[-1][2].max(),len(q.V),dt),flush=True)
        if zend and q.z[-1]>zend: break
    print(name,'end t %.4f z %.2f..%.2f V %.2f v %.0f'%(q.t,q.z[0],q.z[-1],q.V.sum(),q.v[-1])); return H
def main(out):
    R0,mu=1.25,40.
    s=Sim(R0,1.,mu=mu); V=1.
    st=[]
    while static(s,V):
        z,r=s.prof(); st.append((V,z,r)); keep=(s.V.copy(),s.z.copy()); print('V %.2f L %.2f rmax %.2f'%(V,z[-1],r.max())); V*=1.06
    lo,hi=st[-1][0],V
    for _ in range(7):
        mid=(lo+hi)/2; s.V,s.z=keep[0].copy(),keep[1].copy(); s.v=np.zeros(len(s.z))
        if static(s,mid): lo=mid; keep=(s.V.copy(),s.z.copy())
        else: hi=mid
    print('Vcrit',lo,hi)
    s.V,s.z=keep[0]*1.02*lo/keep[0].sum(),keep[1].copy(); s.v=np.zeros(len(s.z)); s.t=0; dt=.01; H=[]; s.lam,s.nn,s.muinf=2.,.5,80.
    while s.t<30:
        old=(s.V.copy(),s.z.copy(),s.v.copy(),s.t)
        L0=s.z[-1]; ok=s.step(dt)
        if not ok or abs(s.z[-1]-L0)>.25:
            s.V,s.z,s.v,s.t=old; dt/=2
            if dt<1e-7: print('stall'); break
            continue
        s.remesh(); z,r=s.prof(); d,h,m=s.geo(s.z); lo_=m>.5*z[-1]; k=np.argmax(h*lo_); up=h[:max(k,1)].min(); H.append((s.t,z,r,up,s.v[-1]))
        if len(H)%25==0: print('t %.3f L %.2f min %.4f v %.1f n %d dt %.5f'%(s.t,z[-1],up,s.v[-1],len(z),dt),flush=True)
        dt=min(dt*1.15,.03)
        if up<.012: print('PINCH t %.3f L %.2f at z %.2f v %.1f'%(s.t,z[-1],m[np.argmin(h[:k])],s.v[-1])); break
    pickle.dump(dict(R0=R0,mu=mu,static=st,H=H,V=s.V,z=s.z,v=s.v),open(out+'/run.pkl','wb')); return s
def after(s,out):
    dd,h,m=s.geo(s.z); k0=np.argmax(h*(m>.5*s.z[-1])); k=np.argmin(h[:k0])
    def part(a,b,top): q=copy.copy(s); q.V=s.V[a:b].copy(); q.z=s.z[a:b+1].copy(); q.v=s.v[a:b+1].copy(); q.top=top; q.t=0; return q
    pickle.dump(run(part(k,len(s.V),'free'),.2,'low',60),open(out+'/low.pkl','wb')); pickle.dump(run(part(0,k,'pin'),4.,'up'),open(out+'/up.pkl','wb'))
if __name__=='__main__': after(main(sys.argv[1]),sys.argv[1])
