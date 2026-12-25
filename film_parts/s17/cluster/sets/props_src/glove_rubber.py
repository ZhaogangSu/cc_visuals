"""render script"""
import sys,os,math
W=os.environ.get('GLOVE_TMP','/tmp/claude-0/s/585939827411/scratchpad/c/glove_rubber'); PY='/tmp/claude-0/s/585939827411/scratchpad/tts/v/bin/python'
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','glove_rubber_s20.blend')
import numpy as np
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

TH=.0024
CUFF=.066
FING=dict(index=((.168,-.0455),-7.5,.0655,.0143,.0139),middle=((.172,-.0150),-1.0,.090,.0145,.0134),ring=((.170,.0157),4.5,.084,.0143,.0132),little=((.160,.0455),13.,.062,.0132,.0120),thumb=((.090,-.030),-47.,.104,.0180,.0152))
STUMP='index'
FOLD=.0115
def halfw(x): return np.interp(x,[-.01,0,.02,.05,.066,.085,.11,.14,.165,.19],[.0475,.0470,.0445,.0425,.0435,.0485,.0565,.0600,.0610,.0610])
def fco(n,x,y):
    (ax,ay),a,L,r0,r1=FING[n]; a=math.radians(a); dx,dy=x-ax,y-ay; return dx*math.cos(a)+dy*math.sin(a),-dx*math.sin(a)+dy*math.cos(a)
def smax(a,b,k): h=np.clip(.5+.5*(a-b)/k,0,1); return b+(a-b)*h+k*h*(1-h)
def sdf(x,y):
    """render script"""
    top=.176-.010*(y/.055)**2-x; d=np.minimum(halfw(x)-np.abs(y),top); d=np.minimum(d,x)
    for n,((ax,ay),a,L,r0,r1) in FING.items():
        s,w=fco(n,x,y); r=r0+(r1-r0)*np.clip(s/L,0,1)
        if n==STUMP: q=np.minimum(r-np.abs(w),np.minimum(L-s,s+.03))
        else: q=r-np.hypot(w,s-np.clip(s,-.03,L-r1))
        d=smax(d,q,.009 if n=='thumb' else .003)
    return np.minimum(d,x)
def pattern(h):
    X=np.arange(-2*h,.275,h); Y=np.arange(-.125,.09,h); f=lambda p: sdf(p[:,0],p[:,1])
    cx,cy=np.meshgrid(X+h/2,Y+h/2,indexing='ij'); keep=sdf(cx,cy)>.12*h

    for _ in range(4):
        n=np.zeros(keep.shape,int); n[1:]+=keep[:-1]; n[:-1]+=keep[1:]; n[:,1:]+=keep[:,:-1]; n[:,:-1]+=keep[:,1:]; keep&=n>=2
        a=keep[:-1,:-1]&keep[1:,1:]&~keep[1:,:-1]&~keep[:-1,1:]; keep[:-1,:-1]&=~a; b=~keep[:-1,:-1]&~keep[1:,1:]&keep[1:,:-1]&keep[:-1,1:]; keep[1:,:-1]&=~b
    from scipy.ndimage import label
    lb,_=label(keep); keep=lb==np.bincount(lb[keep]).argmax()
    ii,jj=np.nonzero(keep); nx=len(X)+1; ny=len(Y)+1; q=np.stack([ii*ny+jj,(ii+1)*ny+jj,(ii+1)*ny+jj+1,ii*ny+jj+1],1); u,inv=np.unique(q,return_inverse=True); Q=inv.reshape(q.shape); P=np.stack([-2*h+(u//ny)*h,-.125+(u%ny)*h],1)
    E=np.concatenate([Q[:,[a,(a+1)%4]] for a in range(4)]); Es=np.sort(E,1); ue,c=np.unique(Es,axis=0,return_counts=True); be=ue[c==1]; bd=np.zeros(len(P),bool); bd[be.ravel()]=1
    def proj(p):
        for _ in range(6):
            e=1e-5; d=f(p); g=np.stack([f(p+[e,0])-f(p-[e,0]),f(p+[0,e])-f(p-[0,e])],1)/(2*e); g/=np.maximum(np.linalg.norm(g,axis=1),.3)[:,None]; p=p-g*np.clip(d,-h,h)[:,None]*.9
        return p
    from scipy.sparse import coo_matrix
    n=len(P); A=coo_matrix((np.ones(len(ue)*2),(np.r_[ue[:,0],ue[:,1]],np.r_[ue[:,1],ue[:,0]])),(n,n)).tocsr(); dg=np.asarray(A.sum(1)).ravel()
    B=coo_matrix((np.ones(len(be)*2),(np.r_[be[:,0],be[:,1]],np.r_[be[:,1],be[:,0]])),(n,n)).tocsr(); bg=np.maximum(np.asarray(B.sum(1)).ravel(),1)
    hem=bd&(P[:,0]<.6*h); hi=np.nonzero(hem)[0]; ct=[hi[P[hi,1].argmin()],hi[P[hi,1].argmax()]]
    for it in range(60):
        L=(A@P)/dg[:,None]; Lb=(B@P)/bg[:,None]; P=np.where(bd[:,None],P*.6+Lb*.4,P*.4+L*.6); P[bd]=proj(P[bd]); P[hem,0]=0; P[ct,1]=halfw(0)*np.sign(P[ct,1])
    return P,Q,bd,hem,be

def simulate(h=.0026,seed=9,pr=5e6,T0=.40,log=print):
    import numba as nb
    from scipy.sparse import coo_matrix
    P,Q,bd,hem,be=pattern(h); n=len(P); weld=bd&~hem; hi=np.nonzero(hem)[0]
    for k in(P[hi,1].argmin(),P[hi,1].argmax()): weld[hi[k]]=1
    bot=np.where(weld,np.arange(n),-1); free=np.nonzero(~weld)[0]; bot[free]=n+np.arange(len(free)); M=n+len(free)
    pat=np.concatenate([P,P[free]]); side=np.r_[np.zeros(n),np.ones(len(free))]; side[:n][weld]=.5
    QT=Q; QB=bot[Q][:,::-1]; F=np.concatenate([QT,QB]); d0=sdf(pat[:,0],pat[:,1])
    r=np.random.RandomState(seed); x=np.zeros((M,3)); x[:,:2]=pat; x[:,2]=np.where(side==0,1,np.where(side==1,-1,0))*TH*.55*np.clip(d0/.004,0,1)

    s,w=fco(STUMP,pat[:,0],pat[:,1]); L=FING[STUMP][2]; s0=L-FOLD; ring=(np.abs(w)<.016)&(s>s0-.020)&(s<L+.004); a=np.maximum(s-s0,0)*ring; R=.0021; th=np.minimum(a/R,math.pi); o=x[:,2].copy()
    al=math.radians(FING[STUMP][1]); ns=s0+R*np.sin(th); ns=np.where(a>math.pi*R,s0-(a-math.pi*R),ns); ns=np.where(a>0,ns,s); nz=-R*(1-np.cos(th)); ns=ns+o*np.sin(th); nz=nz+o*np.cos(th)
    wv=.0013*np.cos(w*1160+.4)+.0006*np.sin(w*610+2); ax,ay=FING[STUMP][0]; ww=w*(1-.17*ss(s0-.013,s0-.004,s))*(1-.08*ss(s0+.004,L,s)); ns=ns+wv*ss(s0-.004,s0,s)*.8
    m=ring&(s>s0-.012); x[m,0]=ax+ns[m]*math.cos(al)-ww[m]*math.sin(al); x[m,1]=ay+ns[m]*math.sin(al)+ww[m]*math.cos(al); x[m,2]=nz[m]+(w[m]*.10+wv[m]*.5)*ss(s0-.012,s0,s[m])

    ed=np.concatenate([F[:,[a_,(a_+1)%4]] for a_ in range(4)]); ed=np.unique(np.sort(ed,1),axis=0); di=np.unique(np.sort(np.concatenate([F[:,[0,2]],F[:,[1,3]]]),1),axis=0)
    A=coo_matrix((np.ones(len(ed)*2),(np.r_[ed[:,0],ed[:,1]],np.r_[ed[:,1],ed[:,0]])),(M,M)).tocsr(); bl=[]
    for i in range(M):
        nbk=A.indices[A.indptr[i]:A.indptr[i+1]]
        if i<n and weld[i]:
            for q in nbk:
                if q<n and not weld[q]: bl.append((q,bot[q],i))
            continue
        v=pat[nbk]-pat[i]; v=v/np.maximum(np.linalg.norm(v,axis=1),1e-9)[:,None]; used=set()
        for p in range(len(nbk)):
            if p in used: continue
            c=v@v[p]; k=int(c.argmin())
            if c[k]<-.6 and k not in used: used|={p,k}; bl.append((nbk[p],nbk[k],i))
    bl=np.array(bl); isw=bl[:,1]==np.where(bl[:,0]<n,bot[np.minimum(bl[:,0],n-1)],-9)
    pl=lambda i,j: np.linalg.norm(pat[i]-pat[j],axis=1)
    C=np.concatenate([ed,di,bl[:,:2]]); r0=np.r_[pl(ed[:,0],ed[:,1]),pl(di[:,0],di[:,1]),np.where(isw,h*1.84,pl(bl[:,0],bl[:,1]))]
    fl=ss(s0-.010,s0-.003,s)*ring; crn=r.uniform(.6,1.5,len(C)); kind=np.r_[np.zeros(len(ed)),np.ones(len(di)),np.full(len(bl),2)].astype(np.int32)
    od=r.permutation(len(C)); C=C[od]; r0=r0[od]; kind=kind[od]; crn=crn[od]; iw=np.r_[np.zeros(len(ed)+len(di),bool),isw][od]
    pm=(pat[C[:,0]]+pat[C[:,1]])/2; dm=np.maximum(d0[C[:,0]],d0[C[:,1]]); stf=1-.97*np.maximum(ss(.160,.180,pm[:,0]),ss(.016,.009,dm)*ss(.07,.10,pm[:,0]))
    W_=1-fl; vel=np.zeros_like(x); cell=.0032
    @nb.njit(fastmath=True)
    def con(x,w,C,r0,al,lam,dt):
        for c in range(len(C)):
            i=C[c,0]; j=C[c,1]; ww=w[i]+w[j]
            if ww==0: continue
            dx=x[i,0]-x[j,0]; dy=x[i,1]-x[j,1]; dz=x[i,2]-x[j,2]; l=math.sqrt(dx*dx+dy*dy+dz*dz)+1e-12; at=al[c]/(dt*dt); dl=-(l-r0[c]+at*lam[c])/(ww+at); lam[c]+=dl; k=dl/l
            x[i,0]+=w[i]*k*dx; x[i,1]+=w[i]*k*dy; x[i,2]+=w[i]*k*dz; x[j,0]-=w[j]*k*dx; x[j,1]-=w[j]*k*dy; x[j,2]-=w[j]*k*dz
    @nb.njit(fastmath=True)
    def coll(x,xp,w,pat,side,geo,cell,th,fr):
        M=len(x); H=1<<16; head=np.full(H,-1,np.int64); nxt=np.full(M,-1,np.int64); K=np.floor(x/cell).astype(np.int64)
        for i in range(M):
            q=((K[i,0]*73856093)^(K[i,1]*19349663)^(K[i,2]*83492791))&(H-1); nxt[i]=head[q]; head[q]=i
        for i in range(M):
            for a in range(-1,2):
                for b in range(-1,2):
                    for c in range(-1,2):
                        j=head[(((K[i,0]+a)*73856093)^((K[i,1]+b)*19349663)^((K[i,2]+c)*83492791))&(H-1)]
                        while j>=0:
                            if j>i:
                                dx=x[i,0]-x[j,0]; dy=x[i,1]-x[j,1]; dz=x[i,2]-x[j,2]; l2=dx*dx+dy*dy+dz*dz
                                if l2<th*th:
                                    px=pat[i,0]-pat[j,0]; py=pat[i,1]-pat[j,1]; g=math.sqrt(px*px+py*py)
                                    if abs(side[i]-side[j])>.75: g=max(g,geo[i]+geo[j])
                                    t=min(th,.55*g)
                                    if l2<t*t and w[i]+w[j]>0:
                                        l=math.sqrt(l2)+1e-9; k=(t-l)/l/(w[i]+w[j])*.8
                                        x[i,0]+=w[i]*k*dx; x[i,1]+=w[i]*k*dy; x[i,2]+=w[i]*k*dz; x[j,0]-=w[j]*k*dx; x[j,1]-=w[j]*k*dy; x[j,2]-=w[j]*k*dz
                                        for e in range(3):
                                            rv=(x[i,e]-xp[i,e])-(x[j,e]-xp[j,e]); x[i,e]-=.5*fr*rv*w[i]; x[j,e]+=.5*fr*rv*w[j]
                            j=nxt[j]
    def nrm(x):
        q=x[F]; f=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]); N=np.zeros_like(x)
        for a_ in range(4): N+=np.stack([np.bincount(F[:,a_],f[:,e],M) for e in range(3)],1)
        return N/8
    HUMP=.017; hum=lambda x,y: HUMP*np.exp(-((x-.150)/.050)**2)*ss(.050,-.030,y)*ss(-.098,-.072,y+.25*np.maximum(.150-x,0))
    fp_=(hum(P[:0,0],P[:0,1]) if 0 else None); pin0=x.copy(); pg=np.nonzero(fl>0)[0]; ax_=np.array([math.cos(al),math.sin(al),0]); lat=np.array([-math.sin(al),math.cos(al),0]); up_=np.array([0,0,1.]); pc=np.array([ax+(s0-.012)*math.cos(al),ay+(s0-.012)*math.sin(al),0.])
    def pinpose(k):
        q=pin0[pg]-pc; a_=math.radians(9)*k; b_=math.radians(-15)*k; u=q@ax_; v=q@lat; w_=q@up_; v,w_=v*math.cos(b_)-w_*math.sin(b_)*-1*-1,v*math.sin(b_)+w_*math.cos(b_); u,w_=u*math.cos(a_)-w_*math.sin(a_),u*math.sin(a_)+w_*math.cos(a_)
        return pc+u[:,None]*ax_+v[:,None]*lat+w_[:,None]*up_+np.array([-.006,.002,HUMP+.0035])*k
    grow=[0.]
    zf=-.0062
    def run(T,press,plate,goal,ab,aw,g=9.8,damp=.985,dt=1/240,sub=5,it=5,grip=.4):
        nonlocal x,vel
        al=np.choose(kind,[4e-9,5e-8,ab*np.ones(len(C))])*crn; al=np.where(iw,aw*crn,al); al=np.where(kind==2,al*stf,al) if T>.4 else al; N=int(T/dt); ds=dt/sub; mv=W_>0
        for f in range(N):
            t=(f+.5)/N; p=press(t); pz=plate(t)
            if p: vel+=nrm(x)*p*dt*W_[:,None]
            for _ in range(sub):
                xp=x.copy(); vel[:,2]-=g*ds; vel*=damp**(1/sub); x=x+vel*ds*mv[:,None]; lam=np.zeros(len(C))
                for k in range(it): con(x,W_,C,r0,al,lam,ds)
                for idx,tg,st in goal: x[idx]+=(tg(t)-x[idx])*st(t)*ds*30*W_[idx,None]
                coll(x,xp,W_,pat,side,d0,cell,TH,.25)
                if T==T0: grow[0]=float(ss(.0,.7,(t*N+_/sub)/N)); tg_=pinpose(grow[0]); x[pg]+=(tg_-x[pg])*fl[pg,None]
                gz=zf+hum(x[:,0],x[:,1])*grow[0]; b=(x[:,2]<gz)&mv; x[b,2]=gz[b]; x[b,:2]-=(x[b,:2]-xp[b,:2])*grip
                if pz is not None: hz=pz+hum(x[:,0],x[:,1])+.0045*ss(.075,.03,x[:,0])+.0016*np.sin(x[:,0]*95+1)*np.sin(x[:,1]*120); u=(x[:,2]>hz)&mv; x[u,2]=hz[u]; x[u,:2]-=(x[u,:2]-xp[u,:2])*.3
                vel=(x-xp)/ds; sp=np.linalg.norm(vel,axis=1); vel*=np.minimum(1,1.2/np.maximum(sp,1e-9))[:,None]
        e=np.linalg.norm(x[ed[:,0]]-x[ed[:,1]],axis=1).sum()/pl(ed[:,0],ed[:,1]).sum(); log('mm lo',(x.min(0)*1e3).round(1),'hi',(x.max(0)*1e3).round(1),'stretch %.3f'%e,flush=True)
    def relax(k):
        """render script"""
        nonlocal r0; l=np.linalg.norm(x[C[:,0]]-x[C[:,1]],axis=1); r0=np.where(kind==2,r0+(l-r0)*k,r0)
    def grab(nm,dv,st,rad=.013):
        (ax,ay),a_,L_,_,r1=FING[nm]; a_=math.radians(a_); c=np.array([ax+(L_-r1)*math.cos(a_),ay+(L_-r1)*math.sin(a_)]); idx=np.nonzero(np.linalg.norm(pat-c,axis=1)<rad)[0]; b=x[idx].copy(); dv=np.array(dv); return idx,(lambda t: b+dv*float(ss(0,.8,t))),(lambda t: st if t<.85 else 0)
    snaps=[]; no=lambda t:None
    pull=dict(index=(-.012,.005,0),middle=(-.007,-.004,0),ring=(-.008,-.003,0),little=(-.013,-.008,0),thumb=(.004,.026,-.012))
    run(T0,lambda t:pr*ss(0,.4,t)*(1-.5*ss(.6,1,t)),no,[],1e-4,1e-4,damp=.96); relax(.92); snaps.append(x.copy())
    run(.60,lambda t:0,lambda t:.032-.0225*float(ss(0,.75,t)),[grab(k,v,1.) for k,v in pull.items() if k!=STUMP],6e-7,1.2e-6,grip=.10,damp=.96); relax(.28); snaps.append(x.copy())
    run(.70,lambda t:0,no,[],6e-7,1.2e-6,damp=.95); snaps.append(x.copy())
    x[:,2]-=zf; return dict(x=x,F=F,pat=pat,side=side,n=n,weld=weld,hem=hem,bot=bot,snaps=np.array(snaps),nT=len(QT),s0=s0)

def subdiv(V,F,pat,fp):
    n=len(V); E=np.concatenate([F[:,[a,(a+1)%4]] for a in range(4)]); Es=np.sort(E,1); ue,inv,c=np.unique(Es,axis=0,return_inverse=True,return_counts=True); inv=inv.ravel(); fi=np.tile(np.arange(len(F)),4); m=len(ue)
    fc=V[F].mean(1); em=V[ue].mean(1); sf=np.stack([np.bincount(inv,fc[fi,k],m) for k in range(3)],1); ep=np.where((c==2)[:,None],em/2+sf/4,em)
    val=np.bincount(ue.ravel(),minlength=n); R=np.stack([np.bincount(ue[:,0],em[:,k],n)+np.bincount(ue[:,1],em[:,k],n) for k in range(3)],1)/val[:,None]
    nf=np.bincount(F.ravel(),minlength=n); Q=np.stack([np.bincount(F.ravel(),np.repeat(fc[:,k],4),n) for k in range(3)],1)/nf[:,None]; vp=(Q+2*R+(val-3)[:,None]*V)/val[:,None]
    b=ue[c==1]; bs=np.zeros((n,3)); bc=np.bincount(b.ravel(),minlength=n)
    for k in range(3): bs[:,k]=np.bincount(b[:,0],V[b[:,1],k],n)+np.bincount(b[:,1],V[b[:,0],k],n)
    vp=np.where((bc==2)[:,None],.75*V+bs/8,vp); ei=n+inv.reshape(4,-1).T; ce=n+m+np.arange(len(F)); G=np.concatenate([np.stack([F[:,a],ei[:,a],ce,ei[:,(a-1)%4]],1) for a in range(4)])
    return np.concatenate([vp,ep,fc]),G,np.concatenate([pat,pat[ue].mean(1),pat[F].mean(1)]),np.tile(fp,4)
def normals(x,F):
    q=x[F]; f=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]); N=np.zeros_like(x)
    for a in range(4): N+=np.stack([np.bincount(F[:,a],f[:,e],len(x)) for e in range(3)],1)
    return N/np.maximum(np.linalg.norm(N,axis=1),1e-15)[:,None]
def wob(x,y,f,seed,n=11):
    r=np.random.RandomState(seed); o=0
    for k in range(n): a=r.uniform(0,6.283); q=f*r.uniform(.5,1.9); o=o+np.sin((x*np.cos(a)+y*np.sin(a))*q+r.uniform(0,6.283))
    return o/math.sqrt(n/2)
U0,V0,USZ=-.006,-.135,.28
def dip(x,y,back):
    """render script"""
    d=sdf(x,y); n=wob(x,y,190,5)*.0009+wob(x,y,620,6)*.00045; wr=x-.084+wob(x,y,130,8)*.0016
    if not back: return np.minimum(wr,.02)+n
    t=.0046-d+wob(x,y,70,9)*.0009
    for k,(nm,((ax,ay),a,L,_,_)) in enumerate(FING.items()):
        s,w=fco(nm,x,y); e=(s-(L-FOLD-.0062) if nm==STUMP else s-(L-(.040 if nm=='thumb' else .027)))-55*w*w*(1 if nm==STUMP else -1)*.4+wob(x,y,240,20+k)*.0013
        t=np.maximum(t,np.where(np.abs(w)<.019,e,-1))
    return np.minimum(t,wr)+n
def crinkle(res=.00015,seed=3):
    """render script"""
    n=int(USZ/res); r=np.random.RandomState(seed); k=np.fft.fftfreq(n,res); K=np.hypot(k[:,None],k[None,:n//2+1])+1e-9
    def band(lam,w,s): q=np.random.RandomState(s).normal(size=(n,n)); u=np.fft.irfftn(np.fft.rfftn(q)*np.exp(-(np.log(K*lam)/w)**2/2),s=(n,n),axes=(0,1)); return u/u.std()
    from scipy.ndimage import map_coordinates
    I,J=np.meshgrid(np.arange(n),np.arange(n),indexing='ij'); wa=[band(.006,.5,s)*.00055/res for s in(11,12)]
    a,b,c=band(.0042,.38,1),band(.0021,.40,2),band(.0011,.45,4); m=ss(-1.2,1.2,band(.018,.6,5))
    h=(np.abs(a)+.03)**.62*(.45+.55*m)+(np.abs(b)+.03)**.62*(1.05-.45*m)+.30*(np.abs(c)+.03)**.7; h=map_coordinates(h,[I+wa[0],J+wa[1]],order=1,mode='wrap'); return (h-h.mean())/h.std()/1.6,res
def samp(A,res,x,y):
    from scipy.ndimage import map_coordinates
    return map_coordinates(A,[(np.ravel(y)-V0)/res-.5,(np.ravel(x)-U0)/res-.5],order=1,mode='nearest').reshape(np.shape(x))
def samp_grid(A,n):
    from scipy.ndimage import map_coordinates
    q=(np.arange(n)+.5)*(USZ/n)/CR-.5; return map_coordinates(A,np.meshgrid(q,q,indexing='ij'),order=1,mode='nearest').astype(np.float32)
CR=.00015
def stitches():
    """render script"""
    r=np.random.RandomState(11); s0=FING[STUMP][2]-FOLD; O=[]; ws=np.array([-.0112,-.0062,-.0008,.0050,.0106]); hs=s0-np.array([.0088,.0112,.0092,.0118,.0086])
    for i in range(5):
        a=np.linspace(0,1,40); sl=[.0022,.0012,.0026,.0010,.0002][i]; O.append((hs[i]+(s0+.0075-hs[i])*a,ws[i]+sl*a,np.where(a<.04,-.0012,.0006)))
    for i in (0,2,3):
        a=np.linspace(0,1,40); O.append((hs[i+1]-.0006+(s0+.0070-hs[i+1])*a,ws[i+1]+.0004+(ws[i]-ws[i+1]+.0006)*a,np.where(a<.04,-.0012,.0015)))
    for i in range(4):
        a=np.linspace(0,1,16); O.append((hs[i]+(hs[i+1]-hs[i])*a-.0002,ws[i]+.0002+(ws[i+1]-ws[i])*a,.0007-.0018*np.abs(2*a-1)**6))
    return O
def st2xy(s,w):
    (ax,ay),a,_,_,_=FING[STUMP]; a=math.radians(a); return ax+s*math.cos(a)-w*math.sin(a),ay+s*math.sin(a)+w*math.cos(a)
def plies(P,N,R,rp,pitch,r,k=3,n0=0.):
    """render script"""
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12; B=np.cross(T,N); B/=np.linalg.norm(B,axis=1)[:,None]+1e-12; M=np.cross(B,T); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    return [P+R*(np.cos(q)[:,None]*M+np.sin(q)[:,None]*B) for q in (l/pitch*2*math.pi+n0+j*2*math.pi/k for j in range(k))]
def geometry():
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    d=np.load(W+'/sim.npz'); V,F,pat=d['x'].copy(),d['F'],d['pat']; fp=(np.arange(len(F))>=d['nT']).astype(int); r=np.random.RandomState(2)
    for _ in range(2): V,F,pat,fp=subdiv(V,F,pat,fp)
    N=normals(V,F); vb=np.zeros(len(V)); np.add.at(vb,F.ravel(),np.repeat(fp,4)); vc=np.bincount(F.ravel(),minlength=len(V)); vb/=vc
    x,y=pat.T; tb=dip(x,y,True); tp=dip(x,y,False); t=np.where(vb<.5,tb,np.where(vb>.5,tp,np.maximum(tb,tp))); A,res=crinkle(); np.save(W+'/cr.npy',A.astype(np.float32))
    ed=ss(0,.0011,t); cr=np.tanh(samp(A,res,x,y)*.8)*.00030*(.70+.40*wob(x,y,45,31)).clip(.25,1.25)*ss(.0004,.0045,t); off=.0010*ed+.00022*np.exp(-((t-.0012)/.0007)**2)+cr
    ST=stitches(); sp=np.concatenate([np.stack(st2xy(s[2:],w[2:]),1) for s,w,h in ST]); D,_=cKDTree(sp).query(pat); fs,fw=fco(STUMP,x,y); near=(vb<=.5)*ss(FING[STUMP][2]-FOLD-.03,FING[STUMP][2]-FOLD-.012,fs)*(np.abs(fw)<.018)
    off=off-near*(.0013*np.exp(-(D/.0011)**2)-.0007*np.exp(-((D-.0025)/.0011)**2))
    V2=V+N*off[:,None]; V2[:,2]=np.maximum(V2[:,2]+.0010,0)
    tops=[]
    for p in(0,1):
        i=np.unique(F[fp==p]); tops.append(LinearNDInterpolator(pat[i],np.concatenate([V[i]+[0,0,.001],N[i],V2[i]],1)))
    def put(p,xy,h,skin=False):
        a=tops[p](xy); n=a[:,3:6]/np.maximum(np.linalg.norm(a[:,3:6],axis=1),1e-9)[:,None]; return (a[:,6:9] if skin else a[:,:3])+n*np.reshape(h,(-1,1)),n

    pts=[];ln=[];col=[];rad=[]
    def add(P,c,R): P=np.asarray(P); P[:,2]=np.maximum(P[:,2],.00015); pts.append(P); ln.append(len(P)); col.append(c); rad.append(np.broadcast_to(R,len(P)))
    def colour(x,y,j,tt):
        g=np.array([.175,.165,.128])*(1+.10*r.normal())*np.ones((len(x),3)); st=np.clip(.5+.5*wob(x,y,55,41),0,1); g=g*(1-.55*st[:,None])+np.array([.085,.066,.040])*(.55*st[:,None])
        pal=ss(.6,1.6,wob(x,y,90,42)); g=g*(1-.5*pal[:,None])+np.array([.27,.27,.215])*.5*pal[:,None]; rst=ss(.8,2.4,wob(x,y,75,43)+.55*wob(x,y,310,44)+.25*wob(x,y,1100,45)); g=g*(1-.5*rst[:,None])+np.array([.095,.048,.026])*.5*rst[:,None]
        bl=(ss(-.0030,.0,tt+wob(x,y,420,47)*.0008))[:,None]*.85; g=g*(1-.75*bl)+np.array([.030,.098,.092])*.75*bl; c=ss(.074,.058,x)[:,None]; g=g*(1-c)+g*np.array([1.35,1.25,1.12])*c; return np.concatenate([g,(ss(.3,-.6,wob(x,y,38,44))[:,None])],1)
    nl=0
    for p in(0,1):
        cs=.00178; xr=np.arange(.0012,.262,cs)
        for j,x0 in enumerate(xr):
            cuff=x0<.070; wl=.0021 if cuff else .00235
            if p==1 and x0>.092: continue
            tt=np.arange(-.125/wl,.085/wl,1/11.)*2*math.pi; q=tt/2/math.pi; k=np.floor(q+.25); hx=x0+.98*cs*np.cos(tt)*.98+wob(q*wl,x0,260,3)*.00010; hy=wl*q+.17*wl*np.sin(2*tt)*-1+wob(hx,q*wl,170,4)*.00012; h=.00050-.00026*np.cos(2*tt)
            if cuff: h=h+.00034*np.cos(math.pi*(q*1.0))*ss(.071,.066,x0)
            d0=sdf(hx,hy); dt=dip(hx,hy,p==0); ok=(d0>.0001)&(dt<.0013)&(hx>.0004); ok&=(d0<(.060 if x0>.040 else .012)) if p==1 else True
            if ok.sum()<6: continue
            P,n=put(p,np.stack([hx,hy],1),h); ok&=np.isfinite(P).all(1); cut=np.nonzero(np.diff(np.r_[0,ok.astype(int),0]))[0].reshape(-1,2); ph=r.uniform(0,6)
            for a,b in cut:
                if b-a<6: continue
                c=colour(hx[a:b],hy[a:b],j,dt[a:b]); nl+=(b-a)/11
                for s_ in plies(P[a:b],n[a:b],.000215,0,.0030,0,3,ph): add(s_,c,.00024*(1+.12*np.sin(np.arange(b-a)*1.7+ph)))
    bv=np.nonzero((vb==.5)&(sdf(pat[:,0],pat[:,1])<2e-5)&(pat[:,0]<.092)&(pat[:,0]>.0008)&(np.maximum(tb,tp)<.0002))[0]
    for sg in(-1,1):
        q=bv[np.sign(pat[bv,1])==sg]; q=q[np.argsort(pat[q,0])]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V[q],axis=0),axis=1))]; nt=int(l[-1]/.00178); a=np.linspace(0,nt*2*math.pi,nt*12); s_=a/(2*math.pi)*.00178; ip=lambda Z: np.stack([np.interp(s_,l,Z[:,k]) for k in range(3)],1); c=ip(V[q]+[0,0,.001]); n_=ip(N[q]); n_/=np.linalg.norm(n_,axis=1)[:,None]; T_=np.gradient(c,axis=0); T_/=np.linalg.norm(T_,axis=1)[:,None]; B_=np.cross(T_,n_)
        for f0 in(0,math.pi):
            H=c+n_*(.00045+.00035*np.cos(a+f0))[:,None]+B_*(.00095*np.sin(a+f0))[:,None]; xx=np.interp(s_,l,pat[q,0]); cc=colour(xx,np.full(len(xx),sg*.045),0,np.full(len(xx),-1.))
            for s2 in plies(H,n_,.000215,0,.0030,0,3,f0): add(s2,cc,.00024)
    yarn=(np.concatenate(pts),np.array(ln),np.concatenate(col),np.concatenate(rad)); log=print; log('loops',int(nl),'yarn pts',len(yarn[0]))

    pts,ln,col,rad=[],[],[],[]; q=r.choice(len(yarn[0]),11000); base=yarn[0][q]; nn=N[cKDTree(V).query(base)[1]]; di=nn*r.uniform(.1,.9,(len(q),1))+r.normal(size=(len(q),3))*.75; di/=np.linalg.norm(di,axis=1)[:,None]; L=(r.gamma(2.2,.00040,len(q))+.0004)[:,None]; be=r.normal(size=di.shape)*.8-nn*.45
    H=np.stack([base+nn*.0001+di*L*a+be*L*a*a*.6 for a in(0,.33,.66,1)],1); H[:,:,2]=np.maximum(H[:,:,2],.0001); fz=(H.reshape(-1,3),np.full(len(q),4),np.repeat(yarn[2][q]*[1.5,1.5,1.45,1],4,0),np.tile([1.1e-5,1e-5,.8e-5,.3e-5],len(q)))

    pts,ln,col,rad=[],[],[],[]
    def thr(P,n):
        for k,s_ in enumerate(plies(P,n,.00036,0,.0031,0,3,r.uniform(0,6))): add(s_,np.ones((len(P),4))*[.31,.018,.015,.35]*(1+.18*r.normal()),.00041)
    for s,w,h in ST:
        X,Y=st2xy(s,w); a=np.linspace(0,1,len(s)); b=np.linspace(0,1,len(s)*3); X,Y,h=(np.interp(b,a,np.broadcast_to(k,len(s))) for k in(X,Y,h)); h=h+.0011*(1-ss(-.0004,.0009,dip(X,Y,True)))*(h>-.0004); ok=sdf(X,Y)>.0003; P,n=put(0,np.stack([X,Y],1)[ok],h[ok],True); g=np.isfinite(P).all(1)
        if g.sum()>8: P=P[g]; Ps=P.copy();
        else: continue
        for _ in range(6): Ps[1:-1]=.5*Ps[1:-1]+.25*(Ps[:-2]+Ps[2:])
        thr(Ps,n[g])
    s,w,_=ST[-1]; X,Y=st2xy(s[-1:],w[-1:]); K,n=put(0,np.stack([X,Y],1),.0009,True); K=K[0]; n=n[0]; e1=np.cross(n,[0,0,1.]) if abs(n[2])<.9 else np.array([1.,0,0]); e2=np.cross(n,e1)
    a=np.linspace(0,2*math.pi,90); kn=K+np.stack([(np.sin(a)+2*np.sin(2*a))*.00052,(np.cos(a)-2*np.cos(2*a))*.00052,-np.sin(3*a)*.0006+.0004],1)@np.stack([e1,e2,n]); thr(kn,np.tile(n,(90,1)))
    for dx,dy in((-.0125,.0022),(-.0085,-.0058)):
        a=np.linspace(0,1,60); xy=np.stack([X[0]+dx*a+.0011*np.sin(a*5),Y[0]+dy*a+.0009*np.sin(a*7+dx*900)],1); P,n_=put(0,xy,.0016+.0011*np.sin(a*3.1)**2,True); g=np.isfinite(P).all(1); thr(P[g],n_[g])
    thread=(np.concatenate(pts),np.array(ln),np.concatenate(col),np.concatenate(rad))

    fi=np.nonzero(pat[F][:,:,0].max(1)<.052)[0]; u,inv=np.unique(F[fi],return_inverse=True); inv=inv.reshape(-1,4); iv=V2[u]-N[u]*.0011; iv[:,2]=np.maximum(iv[:,2],.0002); o=len(V2)
    E=np.concatenate([F[:,[a,(a+1)%4]] for a in range(4)]); Es=np.sort(E,1); ue,ii,c=np.unique(Es,axis=0,return_index=True,return_counts=True); rim=E[ii[c==1]]; mp=-np.ones(len(V2),int); mp[u]=np.arange(len(u))+o
    rim=rim[(mp[rim]>=0).all(1)]; rq=np.stack([rim[:,1],rim[:,0],mp[rim[:,0]],mp[rim[:,1]]],1); FF=np.concatenate([F,inv[:,::-1]+o,rq]); VV=np.concatenate([V2,iv]); PP=np.concatenate([pat,pat[u]]); mat=np.r_[fp,np.ones(len(fi),int)*2,np.ones(len(rq),int)*2]
    pts,ln,col,rad=[],[],[],[]; nx={a:b for a,b in rim}; st=rim[0,0]; loop=[st]
    while nx.get(loop[-1],st)!=st and len(loop)<5000: loop.append(nx[loop[-1]])
    R=V2[loop+[st]]; IR=VV[mp[loop+[st]]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=1))]; nt=int(l[-1]/.0017); a=np.linspace(0,nt*2*math.pi,nt*16); sL=a/(2*math.pi)*.0017+.0005*np.sin(a*.31); ip=lambda Z: np.stack([np.interp(sL%l[-1],l,Z[:,k]) for k in range(3)],1); c=(ip(R)+ip(IR))/2; ra=ip(R)-c; ra/=np.linalg.norm(ra,axis=1)[:,None]; ax=np.array([1.,0,0]); H=c+ax*.0013+np.cos(a)[:,None]*ra*.00135-np.sin(a)[:,None]*ax*.0021
    for s_ in plies(H,ra,.00021,0,.0025,0,2): add(s_,np.ones((len(H),4))*[.30,.13,.035,.5]*(1+.15*np.sin(a*.07))[:,None],.00027)
    hem=(np.concatenate(pts),np.array(ln),np.concatenate(col),np.concatenate(rad))

    nV=normals(V2,F); cand=np.nonzero((nV[:,2]>.35)&(vb<.5))[0]; sc=[];sf=[];suv=[]; b=0
    keep=cand[near[cand]<.2]
    for i in r.choice(keep,34,replace=False):
        R0=r.uniform(.0013,.0026); n=nV[i]+r.normal(size=3)*.16; n/=np.linalg.norm(n); e=np.cross(n,r.normal(size=3)); e/=np.linalg.norm(e); g=np.cross(n,e); a=np.linspace(0,2*math.pi,29)[:-1]; el=r.uniform(.8,1.0); cu=r.uniform(.05,.30)*r.choice([-1,1],p=[.7,.3]); v=[V2[i]+n*.0006]; q=[(0,0)]
        for k in(.35,.7,1.): rr=k*R0*(1+.05*np.cos(a*3+1)+.04*np.sin(a*7)*(k>.9)); v+=list(V2[i]+n*(.0006-cu*R0*k*k)[None,None][0]+0*n if 0 else V2[i]+n*(.0006-cu*R0*k*k)+np.outer(rr*np.cos(a),e)+np.outer(rr*np.sin(a)*el,g)); q+=[(k*math.cos(z),k*math.sin(z)) for z in a]
        f=[(b,b+1+j,b+1+(j+1)%28,b) for j in range(28)]+[(b+1+28*k+j,b+29+28*k+j,b+29+28*k+(j+1)%28,b+1+28*k+(j+1)%28) for k in(0,1) for j in range(28)]; sc+=v; sf+=f; suv+=q; b+=len(v)
    ks=r.choice(keep,460); isz=np.clip(r.lognormal(-7.35,.45,130),.0003,.0021); dz=np.clip(r.lognormal(-7.6,.5,330),.00015,.0013); tl=t[ks[130:]]
    O0=np.r_[(V2.min(0)+V2.max(0))[:2]/2,0].round(4); print('origin shift',O0)
    for o_ in(yarn,fz,thread,hem): o_[0][:]-=O0
    VV=VV-O0; V2=V2-O0; sc=np.array(sc)-O0
    q=VV[FF]; dd=sdf(PP[:,0],PP[:,1])[FF].min(1); hid=(mat==1)&(dd>.008)&(q[:,:,2].max(1)<.0016)&(PP[FF][:,:,0].min(1)>.055); FF=FF[~hid]; mat=mat[~hid]; ks_=np.unique(FF); mp=np.zeros(len(VV),int); mp[ks_]=np.arange(len(ks_)); VV=VV[ks_]; PP=PP[ks_]; FF=mp[FF]; vm=np.zeros(len(VV),int); vm[FF.ravel()]=np.repeat(mat,4); od=np.lexsort((PP[:,1],np.round(PP[:,0]/.00065),vm)); iv_=np.empty(len(od),int); iv_[od]=np.arange(len(od)); VV=VV[od]; PP=PP[od]; FF=iv_[FF]; FF=np.stack([np.roll(f,-f.argmin()) for f in FF]); fo=np.argsort(FF[:,0]); FF=FF[fo]; mat=mat[fo]; print('去掉压在台面上的底面',hid.sum())
    np.savez(W+'/geo.npz',V=VV,F=FF,P=PP,mat=mat,**{f'{k}{i}':z for k,o_ in(('yarn',yarn),('fuzz',fz),('thread',thread),('hem',hem)) for i,z in enumerate(o_)},sc=np.array(sc),sf=np.array(sf),suv=np.array(suv),ip=V2[ks[:130]]+nV[ks[:130]]*isz[:,None]*.45,isz=isz,dp=V2[ks[130:]][tl>.001],dn=nV[ks[130:]][tl>.001],dz=dz[tl>.001])
    ex=lambda s,w: ((put(0,np.stack(st2xy(np.array([s]),np.array([w])),1),0,True)[0][0]-O0)*1e3).round(1); open(W+'/stump.txt','w').write(str((ex(FING[STUMP][2]-FOLD,0)/1e3).tolist())); print('size',(V2.min(0)*1e3).round(1),(V2.max(0)*1e3).round(1),'quads',len(FF),'thread',len(thread[0]),'stump end',ex(FING[STUMP][2]-FOLD,0),'back centre',((tops[0](np.array([[.13,0.]]))[0,6:9]-O0)*1e3).round(1))
def textures():
    from PIL import Image
    from scipy.ndimage import gaussian_filter as gf, zoom
    A=np.load(W+'/cr.npy'); s8=lambda c: np.clip(np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-6)**(1/2.4)-.055),0,1)
    for nm,back,n in(('back',True,4096),('palm',False,1024)):
        r=np.random.RandomState(7); px=USZ/n; X,Y=np.meshgrid(U0+(np.arange(n//2)+.5)*px*2,V0+(np.arange(n//2)+.5)*px*2); up=lambda a: zoom(a.astype(np.float32),2,order=1)
        t=up(dip(X,Y,back)); g1=up(wob(X,Y,45,51)); g2=up(wob(X,Y,130,52)); wn=up((.70+.40*wob(X,Y,45,31)).clip(.25,1.25)); C=samp_grid(A,n)
        f1=gf(r.normal(size=(n,n)).astype(np.float32),1.1); f1/=f1.std(); f2=gf(r.normal(size=(n,n)).astype(np.float32),5); f2/=f2.std(); f3=gf(r.normal(size=(n,n)).astype(np.float32),16); f3/=f3.std()
        hi=np.tanh(C*.8); val=ss(-.05,-.85,hi); pk=ss(.35,.9,hi); L=ss(0,.0009,t)[...,None]
        o=np.array([.022,.118,.112])*np.exp(.16*g1+.10*f3+.05*f2)[...,None]; o=o*(1-.45*ss(.2,1.7,g2+.4*f3)[...,None])+np.array([.016,.062,.072])*.45*ss(.2,1.7,g2+.4*f3)[...,None]
        gr=ss(.5,1.6,-g1+.5*f3)[...,None]*.55; o=o*(1-gr)+np.array([.052,.075,.050])*gr; o=o*(1-.72*val[...,None])+np.array([.006,.013,.013])*.72*val[...,None]; pw=(pk*wn.clip(0,1)*(.5+.25*f2).clip(0,1))[...,None]*.5; o=o*(1-pw)+np.array([.16,.30,.27])*pw
        sp=(ss(2.6,3.4,f2+.5*f1)*.8)[...,None]; o=o*(1-sp)+np.array([.008,.014,.013])*sp; eg=np.exp(-((t-.0004)/.0005)**2)[...,None]*.5; o=o*(1-eg)+np.array([.010,.036,.038])*eg
        kn=np.array([.030,.036,.028]); c=kn*(1-L)+o*L; Image.fromarray((s8(c)[::-1]*255).astype('u1')).save(f'{W}/{nm}_c.jpg',quality=78)
        low=gf(C,.00045/px); H=(np.tanh(C*.8)-.85*np.tanh(low*.8))*.00026*wn+f1*.0000022+f2*.000007+f3*.000008; H=H*L[...,0]+(1-L[...,0])*0; gy,gx=np.gradient(H,px); q=np.stack([-gx,-gy,np.ones_like(gx)],2); q/=np.linalg.norm(q,axis=2)[...,None]; Image.fromarray(((q*.5+.5)[::-1]*255).round().astype('u1')).save(f'{W}/{nm}_n.jpg',quality=74,subsampling=0)
        wet=ss(-.2,.9,g2*.6-g1*.5+.35*f3+.5*val); ro=.50+.10*pk-.05*f2*.3+.12*val; Image.fromarray((np.stack([L[...,0],np.clip(ro*L[...,0]+.9*(1-L[...,0]),0,1),wet*L[...,0]],2)[::-1]*255).astype('u1')).resize((n//4,n//4)).save(f'{W}/{nm}_m.jpg',quality=86,subsampling=0)
if __name__=='__main__' and 'bpy' not in sys.modules:
    m=sys.argv[1]
    if 'sim' in m: np.savez(W+'/sim.npz',**simulate())
    if 'geo' in m: geometry()
    if 'tex' in m: textures()

def assemble():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; d=np.load(W+'/geo.npz'); COL=D.collections.new('GLOVE_RUBBER'); bpy.context.scene.collection.children.link(COL)
    qz=lambda a: (np.round(np.asarray(a)*2**17)/2**17).astype(np.float32)
    class M_:
        def __init__(s,n): s.m=D.materials.new(n); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=s.t.nodes['Principled BSDF']; s.out=s.t.nodes['Material Output']
        def n(s,k,**kw):
            x=s.t.nodes.new('ShaderNode'+k)
            for a,b in kw.items(): setattr(x,a,b)
            return x
        def l(s,a,b): s.t.links.new(a,b)
        def math(s,op,a,b=0,c=0):
            x=s.n('Math',operation=op)
            for i,v in enumerate((a,b,c)):
                if hasattr(v,'node'): s.l(v,x.inputs[i])
                else: x.inputs[i].default_value=v
            return x.outputs[0]
    def skin(k):
        g=M_('GLOVE_latex_'+k); P=g.p.inputs; im={}
        for c in 'cnm':
            i=D.images.load(f'{W}/{k}_{c}.jpg'); i.name=f'glove_{k}_{c}'; i.colorspace_settings.name='sRGB' if c=='c' else 'Non-Color'; i.pack(); x=g.n('TexImage',image=i,extension='EXTEND'); im[c]=x.outputs[0]
        g.l(im['c'],P['Base Color']); nm=g.n('NormalMap'); nm.uv_map='uv'; g.l(im['n'],nm.inputs['Color']); g.l(nm.outputs[0],P['Normal']); s=g.n('SeparateColor'); g.l(im['m'],s.inputs[0]); g.l(s.outputs[1],P['Roughness'])
        g.l(g.math('MULTIPLY',s.outputs[0],.10),P['Subsurface Weight']); P['Subsurface Radius'].default_value=(.25,.8,.7); P['Subsurface Scale'].default_value=.0010; P['IOR'].default_value=1.52
        g.l(g.math('MULTIPLY',s.outputs[2],.85),P['Coat Weight']); P['Coat Roughness'].default_value=.09; P['Coat IOR'].default_value=1.33; return g.m
    def fibre(n,rough,sheen,wet):
        g=M_(n); P=g.p.inputs; a=g.n('Attribute',attribute_name='col'); w=g.math('MULTIPLY',a.outputs['Alpha'],wet); h=g.n('HueSaturation'); g.l(a.outputs['Color'],h.inputs['Color']); g.l(g.math('SUBTRACT',1.12,g.math('MULTIPLY',w,.62)),h.inputs['Value'])
        tc=g.n('TexCoord'); nz=g.n('TexNoise'); nz.inputs['Scale'].default_value=2600; nz.inputs['Detail'].default_value=3; g.l(tc.outputs['Object'],nz.inputs['Vector']); mr=g.n('MapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.7; mr.inputs[3].default_value=.62; mr.inputs[4].default_value=1.3; g.l(nz.outputs[0],mr.inputs[0]); mx=g.n('VectorMath',operation='SCALE'); g.l(h.outputs[0],mx.inputs[0]); g.l(mr.outputs[0],mx.inputs['Scale']); g.l(mx.outputs[0],P['Base Color'])
        b=g.n('Bump'); b.inputs['Strength'].default_value=.5; b.inputs['Distance'].default_value=.00008; g.l(nz.outputs[0],b.inputs['Height']); g.l(b.outputs[0],P['Normal']); g.l(g.math('SUBTRACT',rough,g.math('MULTIPLY',w,.42)),P['Roughness']); P['Sheen Weight'].default_value=sheen; P['Sheen Roughness'].default_value=.4; return g.m
    def mesh(n,V,F,mats,uv=None,mi=None):
        me=D.meshes.new(n); me.from_pydata(qz(V).tolist(),[],[tuple(dict.fromkeys(f)) for f in F.tolist()]); [me.materials.append(m) for m in mats]
        if uv is not None: u=me.uv_layers.new(name='uv'); li=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',(np.round(uv[li]*2**14)/2**14).astype(np.float32).ravel())
        if mi is not None: me.polygons.foreach_set('material_index',mi.astype(np.int32))
        me.shade_smooth(); o=D.objects.new(n,me); COL.objects.link(o); return o
    def hair(n,k,mat):
        P,ln,c,r=(d[f'{k}{i}'] for i in range(4)); h=D.hair_curves.new(n); h.add_curves([int(x) for x in ln]); h.points.foreach_set('position',qz(P*.5).ravel()*2); a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',(np.round(r*5e5)/5e5).astype(np.float32)); a=h.attributes.new('col','BYTE_COLOR','POINT'); a.data.foreach_set('color',(np.round(np.clip(c,0,1)*96)/96).astype(np.float32).ravel()); h.materials.append(mat); o=D.objects.new(n,h); COL.objects.link(o); return o
    inn=M_('GLOVE_lining'); inn.p.inputs['Base Color'].default_value=(.10,.085,.060,1); inn.p.inputs['Roughness'].default_value=.95
    mesh('GLOVE_SKIN',d['V'],d['F'],[skin('back'),skin('palm'),inn.m],(d['P']-[U0,V0])/USZ,d['mat'])
    cot=fibre('GLOVE_cotton',.92,.25,1.); hair('GLOVE_YARN','yarn',cot); hair('GLOVE_FUZZ','fuzz',cot); hair('GLOVE_THREAD','thread',fibre('GLOVE_thread_red',.62,.15,.5)); hair('GLOVE_HEM','hem',cot)
    g=M_('GLOVE_fishscale'); P=g.p.inputs; uv=g.n('UVMap',uv_map='uv'); wv=g.n('TexWave',wave_type='RINGS',rings_direction='Z'); wv.inputs['Scale'].default_value=5.5; wv.inputs['Distortion'].default_value=1.2; g.l(uv.outputs[0],wv.inputs[0]); b=g.n('Bump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.00006; g.l(wv.outputs[1],b.inputs['Height']); g.l(b.outputs[0],P['Normal'])
    P['Base Color'].default_value=(.62,.64,.62,1); P['Roughness'].default_value=.22; P['Metallic'].default_value=.25; P['Transmission Weight'].default_value=.45; P['IOR'].default_value=1.45; P['Thin Film Thickness'].default_value=380; P['Thin Film IOR'].default_value=1.6; P['Alpha'].default_value=.80
    mesh('GLOVE_SCALES',d['sc'],d['sf'],[g.m],d['suv']*.5+.5)
    ic=M_('GLOVE_ice'); P=ic.p.inputs; P['Base Color'].default_value=(.93,.97,1,1); P['Roughness'].default_value=.16; P['Transmission Weight'].default_value=.92; P['IOR'].default_value=1.31
    wa=M_('GLOVE_water'); P=wa.p.inputs; P['Base Color'].default_value=(1,1,1,1); P['Roughness'].default_value=.0; P['Transmission Weight'].default_value=1; P['IOR'].default_value=1.33
    import bmesh; r=np.random.RandomState(4)
    def ico(s):
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=s,radius=1); v=np.array([x.co[:] for x in bm.verts]); f=np.array([[q.index for q in x.verts] for x in bm.faces]); bm.free(); return v,f
    v,f=ico(2); VV=[];FF=[]
    for i,(c,z) in enumerate(zip(d['ip'],d['isz'])):
        q=v.copy()
        for _ in range(9): n=r.normal(size=3); n/=np.linalg.norm(n); h=r.uniform(.45,.85); e=q@n-h; q-=np.maximum(e,0)[:,None]*n
        q=q@np.linalg.qr(r.normal(size=(3,3)))[0]*z*r.uniform(.7,1.2,3)+c; FF.append(f+len(v)*i); VV.append(q)
    o=mesh('GLOVE_ICE',np.concatenate(VV),np.concatenate(FF),[ic.m]); o.data.shade_flat()
    v,f=ico(2); VV=[];FF=[]
    for i,(c,n,z) in enumerate(zip(d['dp'],d['dn'],d['dz'])):
        h=v@n; VV.append((v-np.outer(h,n)+np.outer(np.where(h<0,h*.25,h*.62),n))*z*1.15+c); FF.append(f+len(v)*i)
    mesh('GLOVE_DROPS',np.concatenate(VV),np.concatenate(FF),[wa.m])
    tr=sum(len(p.vertices)-2 for o in COL.objects if o.type=='MESH' for p in o.data.polygons); print('tris',tr,[(o.name,o.type) for o in COL.objects])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True); print('MB',os.path.getsize(OUT)/1e6)
if __name__=='__main__' and 'bpy' in sys.modules: assemble()
