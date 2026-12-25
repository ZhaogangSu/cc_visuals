"""render script"""
import json,math,os
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); N=540
LIGHT=np.array([0,3.75,1.25])

KEYS=[(1,   (-1.25,12.55,.735),  10.5, -5.5, 45),
      (84,  (-1.40,12.52,.735),  10.5, -5.5, 45),
      (200, (-3.05,12.25,.740),  12.0, -5.5, 45),
      (300, (-4.45,11.98,.800),  12.0, -5.5, 45),
      (345, (-4.78,11.90,1.22),   6.0, -9.0, 48),
      (392, (-4.98,11.78,1.38),   4.0,-10.0, 50),
      (447, (-5.06,11.71,.775),  10.5, -6.0, 46),
      (N,   (-5.07,11.70,.735),  10.5, -5.5, 47)]
def spline(x,Y,soft=9.0):
    """render script"""
    x=np.asarray(x,float); Y=np.asarray(Y,float); h=np.diff(x)[:,None]; d=np.diff(Y,axis=0)/h; m=np.zeros_like(Y); w1=2*h[1:]+h[:-1]; w2=h[1:]+2*h[:-1]; ok=d[1:]*d[:-1]>0
    with np.errstate(divide='ignore',invalid='ignore'): m[1:-1]=np.where(ok,(w1+w2)/(w1/d[:-1]+w2/d[1:]),0)
    def raw(q):
        q=np.clip(q,x[0],x[-1]); i=np.clip(np.searchsorted(x,q,side='right')-1,0,len(x)-2); H=h[i]; t=((q-x[i])[:,None])/H; return Y[i]*(2*t**3-3*t*t+1)+m[i]*H*(t**3-2*t*t+t)+Y[i+1]*(-2*t**3+3*t*t)+m[i+1]*H*(t**3-t*t)
    def f(q):
        g=np.arange(-24,25); w=np.exp(-g*g/(2*soft*soft)); w/=w.sum(); return sum(a*raw(np.asarray(q,float)+b) for a,b in zip(w,g))
    return f
def camera():
    """render script"""
    f=np.arange(1,N+1); A=spline([k[0] for k in KEYS],[[*k[1],*k[2:]] for k in KEYS])(f); p=A[:,:3]; b=LIGHT-p; yaw=np.arctan2(b[:,0],-b[:,1])-np.radians(A[:,3]); e=np.radians(A[:,4]); D=np.stack([np.sin(yaw)*np.cos(e),-np.cos(yaw)*np.cos(e),np.sin(e)],1); return f,p,p+D*5,A[:,5]
def view(H,frames,z=.05):
    """render script"""
    f,p,t,lens=camera(); out=[]; H=np.asarray(H,float)+[0,0,z]
    for a in frames:
        k=int(min(N,max(1,a)))-1; D=t[k]-p[k]; D/=np.linalg.norm(D); R=np.cross(D,[0,0,1]); R/=np.linalg.norm(R); U=np.cross(R,D); q=H-p[k]; zz=q@D; m=np.maximum(zz,1e-6); out.append((q@R/m*lens[k]/18,q@U/m*lens[k]/18*16/9,zz))
    return out
def table(): return json.load(open(HERE+'/../../lib/hats16.json',encoding='utf-8'))['1605']['hats']
LAST=451
def landings(T):
    """render script"""
    F=[None]*len(T); H=np.array([h['p'] for h in T]); near=[i for i,h in enumerate(T) if h.get('role') and h['role']!='benny']; r=np.random.default_rng(1605)
    V=view(H,range(1,N+1)); X=np.array([v[0] for v in V]); Z=np.array([v[2] for v in V])
    for i,h in enumerate(T):
        if h.get('role')=='benny': F[i]=LAST
        elif h.get('role')=='felt': F[i]=-3
        elif h.get('role'):
            s=np.where((X[:,i]<.60)&(Z[:,i]>.3))[0]; F[i]=int(s[0])+1 if len(s) else 300
    f,p,*_=camera(); rest=[i for i in range(len(T)) if F[i] is None]
    d=np.min(np.linalg.norm(H[:,None,:2]-p[None,::12,:2],axis=2),axis=1); key={i:d[i]+.5*math.sin(H[i,0]*1.9+H[i,1])+r.normal()*.35-(.9 if d[i]<1.5 else 0) for i in rest}; order=sorted(rest,key=key.get)
    u=np.linspace(0,1,4000); q=.05+np.sin(np.pi*np.clip(u,0,1)**1.55)**1.5; c=np.cumsum(q); c=(c-c[0])/(c[-1]-c[0]); beat=np.interp((np.arange(len(order))+.5)/len(order),c,70+(436-70)*u)
    for b,i in zip(beat,order): F[i]=int(round(b))
    for i in rest:
        s=np.where((np.abs(X[:,i])<1.05)&(Z[:,i]>.2)&(Z[:,i]<1.35))[0]
        if len(s): F[i]=min(F[i],max(-3,int(s[0])+1+int(r.integers(-20,22))))
    return F
def report():
    f,p,t,lens=camera(); v=np.linalg.norm(np.diff(p,axis=0),axis=1)*30; a=np.linalg.norm(np.diff(p,2,axis=0),axis=1)*900; D=(t-p)/5; w=np.degrees(np.arccos(np.clip((D[1:]*D[:-1]).sum(1),-1,1)))
    print('speed max %.2f m/s at %d; accel max %.2f at %d; turn max %.2f deg/frame at %d'%(v.max(),v.argmax()+1,a.max(),a.argmax()+1,w.max(),w.argmax()+1)); T=table(); F=np.array(landings(T)); H=np.array([h['p'] for h in T]); print('hats',len(T),'near',[(h['role'],int(F[i])) for i,h in enumerate(T) if h.get('role')])
    for k in range(1,N+1,20):
        x,y,z=view(H,[k])[0]; vis=(abs(x)<1)&(abs(y)<1)&(z>.2); px=.25/np.maximum(z,.1)*lens[k-1]/36*1920; dn=vis&(F<=k); i=np.where(vis&(z<1.6))[0]
        print('f%3d v%.2f z%.2f lens%.0f | landed in view %3d, now %2d | close:'%(k,v[min(k,N-2)],p[k-1][2],lens[k-1],dn.sum(),((F>k-6)&(F<=k)&vis).sum()),' '.join('%s%s x%.2f y%.2f %dpx'%(T[j]['role'] or T[j]['k'][4:],'' if F[j]<=k else '(not yet)',.5+x[j]/2,.5+y[j]/2,px[j]) for j in i[np.argsort(z[i])][:4]))
if __name__=='__main__': report()
