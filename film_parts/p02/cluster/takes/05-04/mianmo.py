"""render script"""
import numpy as np
NX,NY,DX=34,37,.0060
G=np.stack(np.meshgrid((np.arange(NX)-(NX-1)/2)*DX,(np.arange(NY)-(NY-1)/2)*DX),-1)
def start(H):
    """render script"""
    x,y=G[...,0].copy(),G[...,1].copy();z=np.zeros_like(x)
    f=.030+.30*x
    k=y>f;y2=np.where(k,f-(y-f)*.86,y);x2=np.where(k,x+(y-f)*.34,x);z=np.where(k,.0050+.0040*np.sin(x*90)*np.sin(y*70+1)*(y>f+.01),0)
    f2=-.058-.12*y2;k2=x2<f2;z=np.where(k2,z+.0075,z);x2=np.where(k2,f2-(x2-f2)*.8,x2)
    z=z+.0030*(1+np.sin(x2*120+y2*45))+.0020*(1+np.sin(y2*150-x2*30))
    c,s=.940,.342;X=x2*c-y2*s;Y=x2*s+y2*c;return np.stack([X*.90+.004,Y*.93+.072,z+H+.004],-1).reshape(-1,3)
def _cons():
    I=np.arange(NX*NY).reshape(NY,NX);out=[]
    def add(a,b,k):
        a,b=a.ravel(),b.ravel();out.append((a,b,k))
    for o in(0,1):add(I[:,o:-1:2],I[:,o+1::2],1.)
    for o in(0,1):add(I[o:-1:2,:],I[o+1::2,:],1.)
    for o in(0,1):add(I[o:-1:2,:-1],I[o+1::2,1:],.35);add(I[o:-1:2,1:],I[o+1::2,:-1],.35)
    for o in(0,1,2,3):
        a,b=I[:,o:-2:4],I[:,o+2::4];add(a,b,.045)
        a,b=I[o:-2:4,:],I[o+2::4,:];add(a,b,.045)
    g=G.reshape(-1,2);return [(a,b,k,np.sqrt(((g[a]-g[b])**2).sum(1))) for a,b,k in out]
def run(t0,t1,creep,drop,H=.062,fps=30,pre=1.2,sub=8):
    """render script"""
    p=start(H);v=np.zeros_like(p);C=_cons();dt=1/fps/sub;R=.007;g=G.reshape(-1,2);out=[];n=len(p);iu,ju=np.triu_indices(n,1)
    far=(np.abs(g[iu]-g[ju]).max(1)>DX*2.5);iu,ju=iu[far],ju[far];wet=np.zeros(n)
    F=int(round((t1-t0)*fps))+1;PR=int(pre*fps);T=.0032
    for fr in range(-PR,F):
        d=p[iu]-p[ju];k=(np.abs(d[:,0])<.008)&(np.abs(d[:,1])<.008)&(np.abs(d[:,2])<.008);a,b=iu[k],ju[k]
        for ss in range(sub):
            t=t0+(fr*sub+ss)/sub/fps;q0=p.copy();v[:,2]-=9.8*dt;v[:,1]-=(5.5*dt)*((t>=drop)&(p[:,2]>.012));v*=.985 if fr<0 else .9975;p=p+v*dt
            for it in range(4):
                for ia,ib,ks,L in C:
                    e=p[ib]-p[ia];l=np.sqrt((e*e).sum(1))+1e-12;c=(ks*.5*(l-L)/l)
                    if ks<.1:c=np.where(l<L*.86,c,0)
                    e=e*c[:,None];p[ia]+=e;p[ib]-=e
            if len(a):
                e=p[b]-p[a];l=np.sqrt((e*e).sum(1))+1e-12;c=np.where(l<T,.35*(l-T)/l,0)[:,None]*e
                np.add.at(p,a,c);np.add.at(p,b,-c)

            y,z=p[:,1],p[:,2];cy,cz=R,H-R;top=(y>=cy)&(z<H)&(z>H-.03);face=(y>0)&(y<cy)&(z<=cz);cor=(y<cy)&(z>cz);ry,rz=y-cy,z-cz;rr=np.sqrt(ry*ry+rz*rz)+1e-12;cor&=rr<R
            z=np.where(top,H,z);y=np.where(cor,cy+ry/rr*R,y);z=np.where(cor,cz+rz/rr*R,z);y=np.where(face,0,y);fl=z<.0006;z=np.where(fl,.0006,z);on=top|cor

            cv=creep(t) if fr>=0 else 0.;x=p[:,0];hold=1. if t<drop else 0.
            mu=on*(.985*hold+.004)
            u=cv*dt;x=x+(q0[:,0]-x)*mu;y=np.where(top,y+(q0[:,1]-u-y)*mu,y);sy=cor|face
            x=np.where(face,x+(q0[:,0]-x)*.03,x)
            sl=.45 if drop<=t<drop+.30 else .06
            wet=np.where(fl,1.,wet*.0);x=np.where(fl,q0[:,0]+(x-q0[:,0])*sl,x);y=np.where(fl,q0[:,1]+(y-q0[:,1])*sl,y)
            p=np.stack([x,y,z],1);v=(p-q0)/dt
            v[fl]*=.2
            s=np.sqrt((v*v).sum(1))+1e-9;v*=np.minimum(1,2.2/s)[:,None]
        if fr>=0:out.append(p.reshape(NY,NX,3).copy())
    return np.array(out)
def creep(t):
    a=min(1,max(0,(t-11.7)/.9));b=min(1,max(0,(t-13.3)/1.9));return .0055*a*a*(3-2*a)+.030*b*b*b
def bspl(P,x,y):
    """render script"""
    fx=np.clip(x/DX+(NX-1)/2,1,NX-2.001);fy=np.clip(y/DX+(NY-1)/2,1,NY-2.001);i,j=fx.astype(int),fy.astype(int);u,w=fx-i,fy-j
    b=lambda t:((1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6)
    r=0
    for a,bu in enumerate(b(u)):
        for c,bw in enumerate(b(w)):r=r+(bu*bw)[:,None]*P[np.clip(j+c-1,0,NY-1),np.clip(i+a-1,0,NX-1)]
    return r
