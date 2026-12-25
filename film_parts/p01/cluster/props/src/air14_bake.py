"""render script"""
import numpy as np,sys,os,math
TMP=os.environ.get('AIR_TMP','/tmp/claude-0/s/751512884771/scratchpad/air');HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.path.join(os.path.dirname(HERE),'air14')
f4=np.float32
def tri(F,P):
    """render script"""
    k,nx,ny,nz=F.shape;x,y,z=(np.clip(P[i],0,s-1.001) for i,s in enumerate((nx,ny,nz)));i=x.astype(np.int32);j=y.astype(np.int32);l=z.astype(np.int32);a=(x-i).astype(f4);b=(y-j).astype(f4);c=(z-l).astype(f4)
    q=(i*ny+j)*nz+l;G=F.reshape(k,-1);s=ny*nz
    return ((G[:,q]*(1-c)+G[:,q+1]*c)*(1-b)+(G[:,q+nz]*(1-c)+G[:,q+nz+1]*c)*b)*(1-a)+((G[:,q+s]*(1-c)+G[:,q+s+1]*c)*(1-b)+(G[:,q+s+nz]*(1-c)+G[:,q+s+nz+1]*c)*b)*a
def splat(P,w,n):
    nx,ny,nz=n;ok=(P[0]>=0)&(P[1]>=0)&(P[2]>=0)&(P[0]<nx-1)&(P[1]<ny-1)&(P[2]<nz-1);P=P[:,ok];w=w[ok];I=P.astype(np.int32);a,b,c=P-I;q=(I[0]*ny+I[1])*nz+I[2];D=np.zeros(nx*ny*nz)
    for dx,wa in((0,1-a),(1,a)):
        for dy,wb in((0,1-b),(1,b)):
            for dz,wc in((0,1-c),(1,c)):D+=np.bincount(q+(dx*ny+dy)*nz+dz,w*wa*wb*wc,nx*ny*nz)
    return D.reshape(n).astype(f4)
def blur(D,k=1):
    for _ in range(k):
        for ax in range(3):D=.5*D+.25*(np.roll(D,1,ax)+np.roll(D,-1,ax))
    return D
def smooth(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def solve(name,n,dx,org,emit,frames,warm=0,sub=2,npf=6000,buoy=1.2,cool=.8,wind=(0,0,0),conf=.25,floor=None,life=(1.,2.),thr=.05,settle=0.,seed=1,loop=0,appear=.04,jitter=.0,tdecay=None,gain=1.,blurs=1,noise=.25,turb=.12):
    """render script"""
    r=np.random.default_rng(seed);n=tuple(n);dt=1/30/sub;U=np.zeros((3,*n),f4);U[0]+=wind[0];U[1]+=wind[1];Th=np.zeros(n,f4);G=np.stack(np.meshgrid(*[np.arange(s) for s in n],indexing='ij')).astype(f4);org=np.array(org,float)
    K=np.meshgrid(*[np.fft.fftfreq(s) for s in n[:2]],np.fft.rfftfreq(n[2]),indexing='ij');K=[np.sin(2*math.pi*k).astype(f4) for k in K];K2=sum(k*k for k in K);K2[K2<1e-9]=1
    e=np.minimum.reduce([np.minimum(G[i],n[i]-1-G[i]) for i in range(3)]) if floor is None else np.minimum.reduce([np.minimum(G[0],n[0]-1-G[0]),np.minimum(G[1],n[1]-1-G[1]),n[2]-1-G[2]]);sp=smooth(e,0,5).astype(f4)
    P=np.zeros((3,0));A=np.zeros(0);Lf=np.zeros(0);W=np.zeros(0);res=[];tot=warm
    def eddies(amp,sc):
        F=np.zeros((3,*n),f4);k2=sum(np.fft.fftfreq(s)[:,None,None].reshape([-1 if i==j else 1 for j in range(3)])**2 for i,s in enumerate(n[:2]))+np.fft.rfftfreq(n[2])[None,None,:]**2
        for i in range(3):F[i]=np.fft.irfftn(np.fft.rfftn(r.normal(0,1,n))*np.exp(-(np.sqrt(k2)*sc-1)**2*3),n,axes=(0,1,2))
        return F*(amp/F.std())
    U+=eddies(turb,16)+eddies(turb*.7,8);push=[eddies(turb*1.6,14)+eddies(turb*1.2,7) for _ in range(3)]
    tot=warm+frames+loop
    for f in range(tot):
        for s in range(sub):
            t=(f+s/sub)/30;p,v,rad,lev=emit(t,r,npf//sub)
            if lev>0:
                c=((p-org)/dx).T;S=splat(c,np.ones(len(p)),n);S=blur(S,2);S/=max(S.max(),1e-6);m=np.clip(S*3*lev,0,1)
                vm=v.mean(0)
                for i in range(3):U[i]+= (vm[i]*(1+noise*r.normal())+0*G[0]-U[i])*m*.8
                Th=np.maximum(Th,m*lev);keep=r.random(len(p))<lev;P=np.concatenate([P,c[:,keep]],1);A=np.concatenate([A,np.zeros(keep.sum())]);Lf=np.concatenate([Lf,r.uniform(*life,keep.sum())]);W=np.concatenate([W,np.ones(keep.sum())])

            a_=t*1.7;i_=int(a_);U+=(push[i_%3]*(1-a_+i_)+push[(i_+1)%3]*(a_-i_))*dt*1.4*(.25+Th)
            U[2]+=buoy*Th*dt
            if conf:
                d=lambda q,ax:(np.roll(q,-1,ax)-np.roll(q,1,ax))*.5
                w=np.stack([d(U[2],1)-d(U[1],2),d(U[0],2)-d(U[2],0),d(U[1],0)-d(U[0],1)]);wm=np.sqrt((w**2).sum(0))+1e-6;g=np.stack([d(wm,a) for a in range(3)]);g/=np.sqrt((g**2).sum(0))+1e-4
                U+=conf*np.cross(g,w,axis=0).astype(f4)*(dt*30)
            for i in range(3):U[i]=(U[i]-wind[i])*sp+wind[i]
            if floor is not None:q=int(round((floor-org[2])/dx));U[2,:,:,:q+1]=0;U[:2,:,:,:q]*=.5
            H=[np.fft.rfftn(u) for u in U];dv=sum(k*h for k,h in zip(K,H))/K2;U=np.stack([np.fft.irfftn(h-k*dv,n,axes=(0,1,2)) for k,h in zip(K,H)]).astype(f4)
            if floor is not None:U[2,:,:,:q+1]=np.maximum(U[2,:,:,:q+1],0)
            back=G-U*(dt/dx);X=tri(np.concatenate([U,Th[None]]),back.reshape(3,-1)).reshape(4,*n);U=X[:3];Th=X[3]*math.exp(-dt*cool)
            u=tri(U,P);mid=P+u*(dt/dx)*.5;u=tri(U,mid);P=P+u*(dt/dx);P[2]-=settle*dt/dx*(.4+1.2*(Lf-life[0])/(life[1]-life[0]+1e-6));P+=r.normal(0,1,P.shape)*jitter*math.sqrt(dt)/dx;A+=dt
            if floor is not None:P[2]=np.maximum(P[2],(floor-org[2])/dx+.3)
            k=(A<Lf)&(P[0]>1)&(P[1]>1)&(P[2]>-1)&(P[0]<n[0]-2)&(P[1]<n[1]-2)&(P[2]<n[2]-2);P=P[:,k];A=A[k];Lf=Lf[k];W=W[k]
        if f>=warm:
            w=smooth(A,0,appear)*(1-smooth(A/Lf,.35,1.));D=blur(splat(P,w,n),blurs);res.append(D)
        if f%15==0:print(name,f,P.shape[1],'umax %.2f'%np.abs(U).max(),flush=True)
    R=np.stack(res);q=np.percentile(R[R>0],99.);R/=q
    if loop:
        k=np.linspace(0,1,loop+2)[1:-1][:,None,None,None];a,b=np.sqrt(1-k),np.sqrt(k);R[:loop]=R[:loop]*b+R[frames:frames+loop]*a;R=R[:frames]
    R=np.maximum(R-thr,0)*gain;edge=smooth(e,1,7);R*=edge
    np.savez_compressed(f'{TMP}/{name}.npz',d=np.minimum(R,4).astype(np.float16),dx=dx,org=org);print(name,'done',R.shape,'nonzero %.3f'%(R>.004).mean())
def disc(r,m,rad,ax=0):
    a=r.uniform(0,2*math.pi,m);q=rad*np.sqrt(r.random(m));P=np.zeros((m,3));o=[i for i in range(3) if i!=ax];P[:,o[0]]=q*np.cos(a);P[:,o[1]]=q*np.sin(a);return P
def J(name):
    if name in('breath1','breath2'):

        s=int(name[-1]);T=.85 if s==1 else 1.05
        def em(t,r,m):
            l=smooth(t,0,.06)*(1-smooth(t,T*.55,T));y=.22*math.sin(t*23+s)+.1*math.sin(t*9);z=-.12+.20*math.sin(t*19+s*2);v=(2.6 if s==1 else 2.0)*(.35+.65*l);P=disc(r,m,.018);P[:,0]+=r.uniform(-.004,.004,m);return P,np.tile([[v,v*y,v*z]],(m,1)),.015,l if t<T else 0.
        solve(name,(96,64,64),.0085,(-.03,-.272,-.20),em,54,npf=26000,turb=.10,buoy=.75,cool=1.1,wind=(.03,.05*(-1)**s,0),conf=.32,life=(.6,1.9),thr=.02,seed=20+s,appear=.05,noise=.35,sub=2)
    if name=='steam':

        q=np.random.default_rng(5);H=disc(q,9,.22,2)
        def em(t,r,m):
            k=r.integers(0,9,m);g=.65+.35*math.sin(t*2.3)*math.sin(t*3.7+1);P=H[k]+disc(r,m,.035,2);return P,np.tile([[.05,.03*math.sin(t*3),.55*g]],(m,1)),.2,g
        solve('steam',(80,56,120),.018,(-.42,-.50,-.05),em,84,warm=70,loop=28,npf=7000,buoy=2.1,cool=.75,wind=(.16,.02,0),conf=.35,life=(1.,2.9),thr=.07,seed=31,appear=.12)
    if name=='exhaust':

        def em(t,r,m):
            g=.75+.25*math.sin(t*21)*math.sin(t*5.1);return disc(r,m,.027),np.tile([[2.5*g,.12*math.sin(t*6),-.25]],(m,1)),.03,g
        solve('exhaust',(120,64,64),.0155,(-.05,-.496,-.27),em,72,warm=60,loop=24,npf=9000,buoy=1.9,cool=.9,wind=(.22,.06,0),conf=.34,floor=-.25,life=(.6,2.2),thr=.055,seed=41,appear=.05)
    if name=='creep':

        q=np.random.default_rng(8);H=np.stack([q.uniform(-.1,.7,13),q.uniform(-.42,.42,13),np.full(13,.015)],1);ph=q.uniform(0,6.28,13);
        def em(t,r,m):
            w=np.clip(.5+.5*np.sin(ph+t*(1+ph*.35)),0,1)**1.5;k=r.choice(13,m,p=w/w.sum());P=H[k]+disc(r,m,.03,2);return P,np.tile([[.42,.05*math.sin(t*2),.16]],(m,1)),.3,.9
        solve('creep',(120,80,48),.0175,(-.25,-.70,-.02),em,96,warm=75,loop=30,npf=7000,buoy=.62,cool=.8,wind=(.30,.05,0),conf=.36,floor=0.,life=(.8,2.7),thr=.07,seed=51,appear=.15)
    if name=='wake':

        def em(t,r,m):
            g=.7+.3*math.sin(t*13)*math.sin(t*4.3+1);P=np.stack([r.uniform(-.05,.10,m),r.normal(0,.085,m),np.abs(r.normal(0,.05,m))+.02],1);return P,np.tile([[3.6*g,.35*math.sin(t*8),1.25*g]],(m,1)),.1,g
        solve('wake',(124,68,60),.026,(-.25,-.88,-.03),em,72,warm=45,loop=24,npf=9000,buoy=.0,cool=1.,wind=(.35,.05,0),conf=.36,floor=0.,life=(.5,2.1),thr=.045,settle=.22,seed=61,appear=.02)
def geyser():
    """render script"""
    r=np.random.default_rng(71);dx=.088;n=(64,52,122);org=np.array([-1.9,-2.25,-.1]);m=420000;g=9.81;K=.14;v0=13.95;T=math.log(1+K*v0/g)/K;per=2.
    q=np.linspace(0,per,400);rate=np.clip(1+.55*np.sin(q*math.pi*3)+.45*np.sin(q*math.pi*8+1)+.35*np.sin(q*math.pi*15+2),.05,None);c=np.cumsum(rate);tb=np.interp(r.random(m)*c[-1],c,q)
    s=T*1.05*r.random(m)**.62;e=np.exp(-K*s);z=(v0+g/K)*(1-e)/K-g/K*s;vz=(v0+g/K)*e-g/K;a=r.uniform(0,6.28,m)+0;rad=(.03+.09*(s/T)+.35*(s/T)**3)*np.sqrt(r.random(m));k=r.uniform(3.,9.,m)*np.where(r.random(m)<.35,.45,1.)
    lump=lambda f,ph:np.sin(tb*math.pi*f+ph);vx=np.cos(a)*r.gamma(2.,.32,m)*(.4+s/T)+.9*lump(5,s*3)*(s/T)+.5*lump(11,s*7);vy=np.sin(a)*r.gamma(2.,.32,m)*(.4+s/T)+.9*lump(6,1+s*3)*(s/T)+.5*lump(13,s*6);vz=vz*r.uniform(.6,1.,m)
    x0,y0=np.cos(a)*rad,np.sin(a)*rad;wx=.75+.2*r.normal(0,1,m);wy=.18*r.normal(0,1,m);w0=(.25+s/T)*np.where(k<3,.7,1.);life=r.uniform(1.0,3.2,m);res=[]
    for i in range(160):
        D=0;steady=i>=100
        for j in range(3):
            t=(i-100)/30+4. if steady else i/30;age=t-s-tb-j*per if not steady else ((t-s-tb)%per)+j*per;born=t-age-s;ok=(age>0)&(age<life)&((born>=0)|steady);A=age[ok];kk=k[ok];E=(1-np.exp(-kk*A))/kk;vt=g/kk*.8
            x=x0[ok]+(vx[ok]-wx[ok])*E+wx[ok]*A;y=y0[ok]+(vy[ok]-wy[ok])*E+wy[ok]*A;Z=z[ok]+(vz[ok]+vt)*E-vt*A;h=Z;x+=.16*A*np.sin(h*1.9+t*math.pi)+.07*A*np.sin(h*5.1+y*4-t*math.pi*2);y+=.16*A*np.cos(h*2.2+t*math.pi)+.07*A*np.sin(h*4.3+x*4+t*math.pi*2)
            u=Z>0;D=D+splat(((np.stack([x,y,Z],1)[u]-org)/dx).T,(w0[ok]*smooth(A,0,.10)*(1-smooth(A/life[ok],.3,1.)))[u],n)
        res.append(blur(D,1))
    R=np.stack(res);R/=np.percentile(R[R>0],98.5);R=np.maximum(R-.03,0);np.savez_compressed(f'{TMP}/geyser.npz',d=np.minimum(R,4).astype(np.float16),dx=dx,org=org);print('geyser done',R.shape,(R>.004).mean())
def vdb(names):
    import openvdb as V
    for k in names:
        z=np.load(f'{TMP}/{k}.npz');D=z['d'].astype(f4);dx=float(z['dx']);org=z['org'];os.makedirs(f'{OUT}/{k}',exist_ok=True)
        for p in os.listdir(f'{OUT}/{k}'):os.remove(f'{OUT}/{k}/{p}')
        for i,d in enumerate(D):
            d=np.where(d<.006,0,d);d=np.round(d*200)/200
            g=V.FloatGrid();g.copyFromArray(d.astype(f4),tolerance=0.);g.name='density';g.transform=V.createLinearTransform([[dx,0,0,0],[0,dx,0,0],[0,0,dx,0],[*org,1]]);g.gridClass=V.GridClass.FOG_VOLUME;g.saveFloatAsHalf=True;g.prune();V.write(f'{OUT}/{k}/{k}_{i+1}.vdb',grids=[g])
        print(k,len(D),'%.1f MB'%(sum(os.path.getsize(f'{OUT}/{k}/{p}') for p in os.listdir(f'{OUT}/{k}'))/1e6))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if a[0]=='vdb':vdb(a[1:])
    else:
        for k in a:geyser() if k=='geyser' else J(k)
