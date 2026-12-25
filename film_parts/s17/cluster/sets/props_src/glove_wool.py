"""render script"""
import sys, os, math, numpy as np
try: import bpy
except ImportError: pass
W=os.environ.get('GLOVE_TMP','/tmp/claude-0/s/585939827411/scratchpad/c/glove_wool'); RUB=os.environ.get('GLOVE_RUB','/tmp/claude-0/s/585939827411/scratchpad/c/glove_rubber/geo.npz')

WALE,COURSE=2.24,1.68
N=40; F=[(0,10,42),(10,10,50),(20,10,46),(30,10,35)]
RC,RP=22,60; R=RC+RP; M=2*N; K=11; TC=RC+27; TS=1; TL=36
def topo():
    V=[];Q=[];A=[]
    def nv(*p): V.append(p); return len(V)-1
    ring=[[nv('h',r,c) for c in range(M)] for r in range(R+1)]
    s=[M-TS-k for k in range(K+1)]; up={c:nv('u',TC,c) for c in s[1:-1]}
    def quad(q,*a):
        k=len(set(q))
        if k==4: Q.append(q); A.append(a)
        elif k==3: Q.append(q); A.append((a[0],a[1],a[2],-1))
    for r in range(R):
        lo=[up.get(c,ring[r][c]) if r==TC else ring[r][c] for c in range(M)]; hi=ring[r+1]
        for c in range(M): d=(c+1)%M; quad((lo[c],lo[d],hi[d],hi[c]),0 if r<RC else 1,r,c,int(r<RC and c%2))
    def tube(lo,L,part,rev,nb):
        m=len(lo); t='f' if part<6 else 't'
        for r in range(1,L+1):
            if r<L: hi=[nv(t,part-2,r,k,m) for k in range(m)]
            else: top=[nv(t,part-2,r,k,m) for k in range(nb)]; hi=top+[top[int(round((m-k)*(nb-1)/(m-nb+1)))] for k in range(nb,m)]
            for k in range(m):
                d=(k+1)%m; quad((lo[d],lo[k],hi[k],hi[d]) if rev else (lo[k],lo[d],hi[d],hi[k]),part,r-1,k,0)
            lo=hi
    for i,(a,n,L) in enumerate(F):
        back=[ring[R][c] for c in range(a,a+n+1)]; palm=[ring[R][(M-c)%M] for c in range(a+n,a-1,-1)]
        if i==3: palm=palm[1:]
        if i==0: palm=palm[:-1]
        tube(back+palm,L,2+i,False,n+1)
    tube([ring[TC][c%M] for c in s]+[up[c] for c in s[-2:0:-1]],TL,6,True,K+1)
    return V,Q,np.array(A),ring
def ell(t,a,b):
    T=np.linspace(0,2*np.pi,721); y=a*np.cos(T); z=b*np.sin(T); s=np.r_[0,np.cumsum(np.hypot(np.diff(y),np.diff(z)))]; th=np.interp(t%1,s/s[-1],T); return a*math.cos(th),b*math.sin(th)
def semi(per,k):
    a=1;b=k; p=math.pi*(3*(a+b)-math.sqrt((3*a+b)*(a+3*b))); return per/p,k*per/p
def hand_w(r): return .80-.05*math.sin(math.pi*r/RC) if r<RC else .80+.20*min(1,(r-RC)/18)**.7
tipw=lambda e:.40+.60*math.sqrt(1-(1-min(1,max(0,e/6.5)))**2)
sm=lambda t:(lambda x:x*x*(3-2*x))(min(1,max(0,t)))
def pose(V,up=.10,curl=(.40,.20,.33,.66)):
    """render script"""
    P=np.zeros((len(V),3)); xr=[-128.]; G=lambda x,w:math.exp(-(x/w)**2); ridge=lambda t:(1-abs(math.sin(t*.5)))**1.3*1.45-.45
    for r in range(R): xr.append(xr[-1]+COURSE*(1-.09*G(r-RC-5,9)-.05*G(r-TC-12,9)))
    def palmpos(r,c):
        ratio=.205+.075*sm(1-r/18)+.02*G(r-RC-8,8); a,b=semi(M*WALE*hand_w(r),ratio); y,z=ell(c/M,a,b); s_=y/a; back=c<=N; e=math.sqrt(max(0,1-s_*s_))
        w=2.3*G(r-RC-5,10)*ridge((r-RC)*.62+1.3*s_+.7*math.sin(3*s_+1))
        w+=2.9*G((r-TC-10)-13*(s_-.2),15)*G(s_-.45,.55)*ridge((r-TC)*.42-3.1*s_)
        w+=1.1*G(r-R+7,6)*ridge((r-R)*.72+2.2*math.sin(2.1*s_+.4))
        w+=.9*G(r-R+24,12)*(-G(s_+.35,.30))+.8*math.sin(r*.11+2.2*s_)*math.sin(s_*3.7+r*.05)
        z+=e*w*(1 if back else .25)
        if back: z-=e*1.2*sm(1-r/30)*G(s_-.25,.5)*3.0
        return np.array([xr[r]+1.5*math.sin(3*s_+.5)*sm(1-r/40),y+2.2*math.sin(r/R*5.0)*(1-r/R),z])
    ang=[math.radians(x) for x in (10,2,-3.5,-15)]; sway=(-3.0,1.8,2.6,-3.2); a0=semi(M*WALE,.15)[0]; dent=(0,.55,.2,.7); wide=(.36,.33,.37,.32)
    for i,v in enumerate(V):
        if v[0]=='h': P[i]=palmpos(v[1],v[2])
        elif v[0]=='u': P[i]=palmpos(v[1],v[2])+(1.0,0,-.4)
        elif v[0]=='f':
            _,f,r,k,m=v; a_,n,L=F[f]; yc=(N/2-(a_+n/2))*(2*a0/N); d=r*COURSE; LL=L*COURSE; t=d/LL
            rat=wide[f]*(1+.22*math.sin(t*7+f*2)); a,b=semi(m*WALE*tipw(L-r),rat if r<L else .05); j=(k-n/2)/m+.25; y,z=ell(j,a,b); s_=y/a; e=math.sqrt(max(0,1-s_*s_)); top=z>0
            z-=e*dent[f]*b*1.05*G(s_-.15*math.sin(f+t*4),.42)*sm((t-.18)/.25)*sm((1.02-t)/.2)*(1 if top else 0)
            z+=e*(1 if top else .3)*(1.5*G(d-.47*LL,9)*ridge((d-.47*LL)*.60+1.1*s_+f)+.9*G(d-.76*LL,6)*ridge((d-.76*LL)*.62-.8*s_)+.5*math.sin(d*.30+f*3+2*s_))

            N_=24; X=Y=Z=0.; ph=0.; dd=d/N_
            for q_ in range(N_):
                u=(q_+.5)*dd/LL; ph=curl[f]*(.55*sm((u-.36)/.2)+.45*sm((u-.62)/.2))-up*(1-sm(u/.25)) if up<=.10 else curl[f]*(.42*sm((u-.26)/.24)+.58*sm((u-.60)/.22))-up*(1-sm((u-.05)/.35)*.55); th=ang[f]+math.radians(sway[f])*math.sin(u*3.0); X+=dd*math.cos(ph)*math.cos(th); Y+=dd*math.cos(ph)*math.sin(th); Z-=dd*math.sin(ph)
            th=ang[f]+math.radians(sway[f])*math.sin(t*3.0) if d else ang[f]; q=sm(r/8)
            p=np.array([xr[R]+X-y*math.sin(th)+z*math.sin(ph)*math.cos(th),yc*(1+.10*q)+Y+y*math.cos(th),Z+z*math.cos(ph)])
            if q<1: c=a_+k if k<=n else (M-(a_+n-(k-n-1)-(1 if f==3 else 0)))%M; p=(palmpos(R,c)+(d,0,0))*(1-q)+p*q
            P[i]=p
        else:
            _,_,r,k,m=v; t=r/TL; a,b=semi(m*WALE*1.03*tipw(TL-r),.36*(1+.2*math.sin(t*6)) if r<TL else .05); y,z=ell(k/m,a,b); z=-z; s_=y/a; e=math.sqrt(max(0,1-s_*s_)); d=r*COURSE
            if z>0: z+=e*(1.1*G(d-27,7)*ridge((d-27)*.58+s_)-1.6*G(d-12,7)*G(s_,.5))
            an_=lambda e:math.radians(44*sm(e/12)-9*sm((e-18)/14)); A_=[an_(e) for e in range(r)]; an=an_(r)
            cen=palmpos(TC,M-TS-K/2)+np.array([1+sum(COURSE*math.cos(e) for e in A_),1.5+sum(COURSE*math.sin(e) for e in A_),-1-5.0*sm(r/6)+2.0*sm((r-8)/14)])
            P[i]=cen+np.array([-math.sin(an)*y,math.cos(an)*y,z])
    P[:,2]-=P[:,2].min()-1; return P

def simulate():
    from scipy.spatial import cKDTree
    import scipy.sparse as sp, time
    V,Q,A,ring=topo(); X=pose(V); n=len(X); print('verts',n,'stitches',len(Q))
    E={}
    def add(i,j,l,k):
        if i!=j:
            if k>.22: l=min(max(float(np.linalg.norm(X[i]-X[j])),.35*l),1.2*l)
            E.setdefault((min(i,j),max(i,j)),(l,k))
    nb={}
    for q,a in zip(Q,A):
        w=WALE*(.78 if a[0]==0 else hand_w(a[1]) if a[0]==1 else 1); L=0 if a[0]<2 else TL if a[0]==6 else F[a[0]-2][2]
        if L: w*=tipw(L-a[1]-.5)
        add(q[0],q[1],w,1); add(q[1],q[2],COURSE,1); add(q[0],q[3],COURSE,1); add(q[3],q[2],w,1); dg=math.hypot(w,COURSE); add(q[0],q[2],dg,.25); add(q[1],q[3],dg,.25)
        for t,i,j in(('u',0,1),('u',3,2),('v',0,3),('v',1,2)): nb.setdefault((t,q[i]),q[j])
    D=lambda i,j:float(np.linalg.norm(X[i]-X[j]))
    for (t,i),j in list(nb.items()):
        k=nb.get((t,j)); l=nb.get((t,k)) if k is not None else None; o4=nb.get((t,l)) if l is not None else None
        if k is not None and k!=i: add(i,k,D(i,k),.20)
        if o4 is not None and o4 not in(i,j): add(i,o4,D(i,o4),.14)
    I=np.array(list(E)); Lr=np.array([e[0] for e in E.values()]); Kk=np.array([e[1] for e in E.values()]); bend=Kk<.22; ii,jj=I.T; ne=np.arange(len(I))
    Inc=sp.csr_matrix((np.r_[Kk,-Kk],(np.r_[ii,jj],np.r_[ne,ne])),shape=(n,len(I))); deg=np.asarray(abs(Inc).sum(1)).ravel()
    adj=sp.csr_matrix((np.ones(2*len(I)),(np.r_[ii,jj],np.r_[jj,ii])),shape=(n,n)); r_,c_=((adj+adj@adj)>0).nonzero(); akey=np.unique(r_.astype(np.int64)*n+c_)
    TH=1.75; err=lambda X:np.abs(np.linalg.norm(X[ii]-X[jj],axis=1)/Lr-1)[~bend]
    def run(X,steps,ground,mu,mem,g=.006,damp=.90,ks=.0016):
        v=np.zeros_like(X)
        for st in range(steps):
            x0=X.copy(); v*=damp; v[:,2]-=g; v+=ks*(mem(X,st)-X); s=np.linalg.norm(v,axis=1); v*=np.minimum(1,.35/np.maximum(s,1e-9))[:,None]; X=X+v
            if st%5==0:
                pr=cKDTree(X).query_pairs(TH+1.0,output_type='ndarray').astype(np.int64); pr=pr[~np.isin(pr[:,0]*n+pr[:,1],akey)]
            for it in range(7):
                d=X[ii]-X[jj]; l=np.linalg.norm(d,axis=1); c=(l-Lr)/np.maximum(l,1e-9); X=X-(Inc@(d*(.5*c)[:,None]))/deg[:,None]*1.7
                if it%2 and len(pr):
                    d=X[pr[:,0]]-X[pr[:,1]]; l=np.linalg.norm(d,axis=1); m=l<TH
                    if m.any():
                        ab=pr[m].T.ravel(); q=d[m]*(((TH-l[m])/np.maximum(l[m],1e-6))*.5)[:,None]; cnt=np.bincount(ab,minlength=n); X=X+np.stack([np.bincount(ab,np.r_[q[:,k],-q[:,k]],minlength=n) for k in range(3)],1)/np.maximum(cnt,1)[:,None]
                h=ground(X,st)+.9; low=X[:,2]<h; X[low,2]=h[low]
            on=X[:,2]<ground(X,st)+1.0; X[on,:2]=x0[on,:2]+(X[on,:2]-x0[on,:2])*(1-mu); v=X-x0
            if st%50==0: print(st,'v',round(float(np.abs(v).max()),3),'zmax',round(float(X[:,2].max()),1),'stretch99',round(float(np.percentile(err(X),99)),3),flush=True)
        return X
    S0=int(os.environ.get('STEPS',150)); t0=time.time(); np.savez(W+'/pose.npz',X=X,Q=Q)
    T0=X.copy(); LO=os.environ.get('LEAN_ONLY'); X1=np.load(W+'/sim1.npz')['X1'] if LO else run(X,S0,lambda X,s:np.zeros(len(X)),.5,lambda X,s:T0); print('settled',round(time.time()-t0))
    tv=[i for i,v in enumerate(V) if v[0]=='f' and v[1]==1 and v[2]==F[1][2]-4]; c=np.r_[X1[tv,:2].mean(0)-[121.7,9.2],0]; c=np.r_[np.median(T0-X1,0)[:2],0] if LO else c; X1=X1 if LO else X1-c; T1=T0-c; out={'X1':X1}; np.savez(W+'/sim1.npz',Q=Q,A=A,X1=X1)

    g_=np.load(RUB); rv=g_['V']; A1=math.radians(-70.1); rot=lambda a:np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]); RZ=rot(math.radians(53.1)); dw=np.array([-.34,.94]); dw/=np.linalg.norm(dw)
    H1=RZ@[.030,.077]-rot(A1)@[.1037,-.0092]-dw*.014; q=((rv[:,:2]@RZ.T-H1)@rot(A1))*[1,-1]*1000; z=rv[:,2]*1000; dl=(dw@rot(A1))*[1,-1]; print('slide direction in wool frame',dl.round(3))
    GS=.7; lo=q.min(0)-90; nx,ny=((q.max(0)+90-lo)/GS).astype(int); Hf=np.zeros((nx,ny)); f_=g_['F'];
    for a_ in(0,.25,.5,.75,1):
        for b_ in(0,.25,.5,.75,1):
            w_=((1-a_)*(1-b_),a_*(1-b_),a_*b_,(1-a_)*b_); P_=sum(q[f_[:,k]]*w_[k] for k in range(4)); Z_=sum(z[f_[:,k]]*w_[k] for k in range(4)); ij=((P_-lo)/GS).astype(int); np.maximum.at(Hf,(ij[:,0],ij[:,1]),Z_)
    from scipy.ndimage import grey_dilation, map_coordinates
    Hf=np.where(Hf>0,Hf+1.15,0); Hf=grey_dilation(Hf,footprint=np.hypot(*np.mgrid[-2:3,-2:3])<2.3)
    SL=int(S0*1.6)
    def ob(X,s,full=False):
        k=1. if full else min(1,s/(SL*.6)); k=1-(1-k)**1.6; off=dl*60*(1-k); u=(X[:,:2]+off-lo)/GS; return map_coordinates(Hf,[u[:,0],u[:,1]],order=1,mode='constant')
    T2=pose(V,.30,(.72,.78,.74,.80))-c; fg=np.array([sm((v[2]-0)/10) if v[0]=='f' else 0. for v in V]); T2[:,2]+=1.0; T2=T1+(T2-T1)*fg[:,None]; T2[:,2]=np.where(fg>0,np.maximum(T2[:,2],1),T2[:,2])
    Lb=np.linalg.norm(T2[ii]-T2[jj],axis=1); L0=Lr.copy(); Lr[bend]=np.where((fg[ii]+fg[jj]>.5)[bend],Lb[bend],L0[bend])
    def mem2(X,s): k=min(1,s/(SL*.35)); return T1+(T2-T1)*k
    out['X2']=run(X1,SL,ob,.18,mem2,ks=(.0016+.0028*fg)[:,None]); out['X3']=out['X2'].copy(); x=out['X2']; print('all',round(time.time()-t0),'gap to rubber+yarn, mm: min',round(float((x[:,2]-ob(x,0,True))[ob(x,0,True)>1].min()),2),'touching',int(((x[:,2]-ob(x,0,True)<1.6)&(ob(x,0,True)>2)).sum()))
    for f in range(4): m=[i for i,v in enumerate(V) if v[0]=='f' and v[1]==f]; o_=ob(x,0,True)[m]; print('finger',f,'over rubber',int((o_>2).sum()),'closest',round(float((x[m,2]-o_)[o_>2].min()),2) if (o_>2).any() else None)
    np.savez(W+'/rub.npz',q=q,z=z,F=f_)
    for k,x in out.items(): print(k,'size',np.ptp(x,axis=0).round(1),'tips z',[round(float(x[[i for i,v in enumerate(V) if v[0]=='f' and v[1]==f and v[2]>F[f][2]-6]][:,2].mean()),1) for f in range(4)])
    np.savez(W+'/sim.npz',Q=Q,A=A,**out)

def yarn_png(path,n=1024):
    from numpy.fft import rfft2,irfft2
    r=np.random.default_rng(5); H=np.zeros((n//2,n),np.float32); T=np.zeros_like(H); yy=np.arange(n//2)
    for i in range(2600):
        x0=r.uniform(0,n); y0=r.uniform(0,n//2); L=int(r.uniform(150,620)); s=(-.55+r.normal(0,.16)); w=r.uniform(.8,2.0); t=np.arange(L); amp=r.uniform(0,9); y=y0+s*t+amp*np.sin(t*r.uniform(.006,.02)+r.uniform(0,6)); x=(x0+t).astype(int)%n
        tone=r.choice([.10,.22,.42,.95],p=[.42,.30,.18,.10])*r.uniform(.8,1.2); h=r.uniform(.35,1); f=np.sin(np.pi*(t+.5)/L)**.3
        for k in range(-2,3):
            yi=np.floor(y).astype(int)+k; d=np.clip(1-abs(yi+.5-y)/w,0,1)*f; yi%=n//2; m=h*d>H[yi,x]*.85; H[yi[m],x[m]]=np.maximum(H[yi[m],x[m]],(h*d)[m]); a=(d>.25)&m; T[yi[a],x[a]]=tone
    X,Y=np.meshgrid(np.arange(n),yy); ply=.5+.5*np.cos(2*np.pi*(X*2/n*2+Y*2/(n//2)*1)); H=H*.55+ply*.45; T=T*(.55+.45*ply)
    im=np.stack([T.clip(0,1),H.clip(0,1),ply],2)
    img=bpy.data.images.new('yarn',n,n//2,alpha=False); img.colorspace_settings.name='Non-Color'; img.pixels.foreach_set(np.concatenate([im,np.ones((n//2,n,1))],2).astype(np.float32).ravel()); img.filepath_raw=path; img.file_format='PNG'; img.save(); bpy.data.images.remove(img)
    img=bpy.data.images.load(path); img.colorspace_settings.name='Non-Color'; img.pack(); return img
class NT:
    """render script"""
    def __init__(s,t): s.t=t
    def __call__(s,typ,ins={},**kw):
        n=s.t.nodes.new(typ)
        for k,v in kw.items(): setattr(n,k,v)
        for k,v in ins.items():
            i=n.inputs[k]
            if hasattr(v,'is_output'): s.t.links.new(v,i)
            else: i.default_value=v
        return n
def wool_material(name,img,hair=False,dark=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; g=NT(m.node_tree); P=m.node_tree.nodes['Principled BSDF']; o=lambda n,k=0:n.outputs[k]
    M=lambda op,a,b=0.,c=0.,cl=False:o(g('ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=cl))
    fr=g('NodeFrame'); fr.name='LOOK'; fr.label='look.wear leaves this material alone'
    rnd=o(g('ShaderNodeAttribute',attribute_name='rnd'),'Fac'); tone=o(g('ShaderNodeAttribute',attribute_name='tone'),'Fac'); wd=o(g('ShaderNodeAttribute',attribute_name='wetd'),'Fac'); wet=o(g('ShaderNodeAttribute',attribute_type='OBJECT',attribute_name='湿'),'Fac')
    tc=o(g('ShaderNodeTexCoord'),'Object'); nz=o(g('ShaderNodeTexNoise',{'Vector':tc,'Scale':260.,'Detail':3.}))

    rad=M('MULTIPLY',wet,17.); edge=M('ADD',wd,M('MULTIPLY',M('SUBTRACT',nz,.5),9.)); w=M('MULTIPLY',M('DIVIDE',M('SUBTRACT',rad,edge),2.5,cl=True),M('GREATER_THAN',wet,.001))
    if hair:
        t=o(g('ShaderNodeAttribute',attribute_name='hv'),'Fac'); col=o(g('ShaderNodeMix',{0:M('POWER',t,2.2),6:(.095*dark,.096*dark,.100*dark,1),7:(.42,.42,.425,1)},data_type='RGBA'),2)
    else:
        uv=o(g('ShaderNodeAttribute',attribute_name='yuv'),'Vector'); off=g('ShaderNodeCombineXYZ',{0:M('MULTIPLY',rnd,17.3),1:M('MULTIPLY',rnd,31.7)}); v=o(g('ShaderNodeVectorMath',{0:uv,1:o(off)},operation='ADD')); tx=g('ShaderNodeTexImage',{0:v},image=img); s=g('ShaderNodeSeparateColor',{0:o(tx)})
        t=M('MULTIPLY',o(s,0),M('ADD',.55,M('MULTIPLY',tone,.9))); big=o(g('ShaderNodeTexNoise',{'Vector':tc,'Scale':38.,'Detail':4.})); t=M('MULTIPLY',t,M('ADD',.65,M('MULTIPLY',big,.7)))
        ao=o(g('ShaderNodeAmbientOcclusion',{'Distance':.0012},samples=4),1)
        c0=o(g('ShaderNodeMix',{0:t,6:(.034*dark,.035*dark,.038*dark,1),7:(.27*dark,.27*dark,.28*dark,1)},data_type='RGBA'),2); col=o(g('ShaderNodeMix',{0:M('ADD',.35,M('MULTIPLY',ao,.65)),6:(.009,.009,.010,1),7:c0},data_type='RGBA'),2)
        b=g('ShaderNodeBump',{'Height':o(s,1),'Strength':.9,'Distance':.00016}); m.node_tree.links.new(o(b),P.inputs['Normal'])
    col=o(g('ShaderNodeMix',{0:w,6:col,7:o(g('ShaderNodeMix',{0:.62,6:col,7:(.009,.009,.011,1)},data_type='RGBA'),2)},data_type='RGBA'),2)
    L=m.node_tree.links.new; L(col,P.inputs['Base Color']); L(o(g('ShaderNodeMapRange',{0:w,3:.92 if not hair else .55,4:.30})),P.inputs['Roughness']); L(o(g('ShaderNodeMapRange',{0:w,3:.22,4:.5})),P.inputs['Specular IOR Level'])
    if not hair: L(o(g('ShaderNodeMapRange',{0:w,3:.38,4:0.})),P.inputs['Sheen Weight']); P.inputs['Sheen Roughness'].default_value=.45; P.inputs['Sheen Tint'].default_value=(.55,.56,.6,1)
    return m
def simple_mat(name,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; P=m.node_tree.nodes['Principled BSDF']; fr=m.node_tree.nodes.new('NodeFrame'); fr.name='LOOK'
    for a,v in k.items(): P.inputs[a.replace('_',' ')].default_value=v
    return m
def stitch(u0=0,u1=1,lift=0,h=.62,rings=5,cross=4,seed=0,rib=0):
    """render script"""
    r=np.random.default_rng(seed); V=[];Fc=[];UV=[]; ts=np.array([0,.2,.46,.76,1.]) if rings==5 else np.array([0,.32,.72,1.]) if rings==4 else np.array([.12,.88])
    for sd in(-1,1):
        base=len(V); j=r.normal(0,.025,4);
        cu=.5+sd*np.interp(ts,[0,.2,.46,.76,1],[.05,.165,.275,.335,.31])+j[0]; cv=np.interp(ts,[0,1],[-.50,1.14])+j[1]
        ch=np.interp(ts,[0,.2,.46,.76,1],[-.10,.20,.27,.17,-.18])*(h/.62)+j[2]*.5; wd=np.interp(ts,[0,.2,.46,.76,1],[.13,.205,.235,.225,.15]); th=np.interp(ts,[0,.2,.46,.76,1],[.24,.40,.46,.40,.24])*(h/.62)
        for a in range(len(ts)):
            for b in range(cross):
                an=math.radians(-25+230*b/(cross-1)); u=cu[a]+math.cos(an)*wd[a]*(1.0); hh=ch[a]+math.sin(an)*th[a]; e=u-.5
                V.append((u0+(u1-u0)*u,cv[a]-.10*abs(math.cos(an))*0,hh+lift-rib*(2*e)**2)); UV.append((ts[a]*.30+(.5 if sd>0 else 0),b/(cross-1)*.28*sd,0))
        for a in range(len(ts)-1):
            for b in range(cross-1):
                p=base+a*cross+b; Fc.append((p,p+cross,p+cross+1,p+1))
    return V,Fc,UV
def purl(seed=0):
    """render script"""
    r=np.random.default_rng(seed); V=[];Fc=[];UV=[]
    for a,t in enumerate((0,.33,.67,1.)):
        for b in range(3):
            an=math.pi*(.02+.96*b/2); V.append((-.1+1.2*t,.5+.18*math.sin(math.pi*t)-math.cos(an)*.52,-.50+math.sin(an)*.36*(1-.3*abs(2*t-1)))); UV.append((t*.3,b*.14,0))
    for a in range(3):
        for b in range(2): p=a*3+b; Fc.append((p,p+3,p+4,p+1))
    return V,Fc,UV
def tmesh(name,V,Fc,UV,mat):
    me=bpy.data.meshes.new(name); me.from_pydata([(0,0,0)]*len(V),[],Fc); a=me.attributes.new('tp','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.array(V,np.float32).ravel()); a=me.attributes.new('yuv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.array(UV,np.float32).ravel()); me.shade_smooth(); me.materials.append(mat); return bpy.data.objects.new(name,me)
def tcurves(name,S,rad,hv,mat):
    cu=bpy.data.hair_curves.new(name); cu.add_curves([len(s) for s in S]); P=np.concatenate(S).astype(np.float32); cu.position_data.foreach_set('vector',np.zeros(P.size,np.float32)); a=cu.attributes.new('tp','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',P.ravel())
    rr=np.concatenate([np.linspace(1,.35,len(s))*q for s,q in zip(S,rad)]).astype(np.float32); at=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',rr); a=cu.attributes.new('hv','FLOAT','POINT'); a.data.foreach_set('value',np.concatenate([np.full(len(s),h) for s,h in zip(S,hv)]).astype(np.float32)); cu.materials.append(mat); return bpy.data.objects.new(name,cu)
def fuzz(seed,n=6):
    r=np.random.default_rng(100+seed); S=[];Rr=[];Hv=[]
    for i in range(n):
        L=r.choice([.9,1.6,2.6,4.5],p=[.34,.35,.22,.09])*r.uniform(.8,1.2); k=5 if L<2 else 8; an=r.uniform(0,2*math.pi); rise=r.uniform(.15,.95)*(1 if L<3 else .5); p=np.array([r.uniform(0,1)*2,r.uniform(0,1)*1.52,r.uniform(.05,.5)]); d=np.array([math.cos(an),math.sin(an),rise]); pts=[p.copy()]; ax=r.normal(0,1,3)*r.uniform(.2,1.1)
        for q in range(k-1):
            d=d/np.linalg.norm(d); d=d+np.cross(ax,d)*.45+r.normal(0,.12,3); d[2]-=.10*q*rise; p=p+d/np.linalg.norm(d)*L/(k-1); p[2]=max(p[2],.25); pts.append(p.copy())
        S.append(np.array(pts)/(2,1.52,1)); Rr.append(r.uniform(.8,1.3)*1.15e-5); Hv.append(r.uniform(0,1))
    return S,Rr,Hv
def pill(seed):
    r=np.random.default_rng(300+seed); S=[];Rr=[];Hv=[]; R0=r.uniform(.42,.75); c=np.array([1,.76,.55+R0*.8])
    for i in range(46):
        n=r.normal(0,1,3); n/=np.linalg.norm(n); a=np.cross(n,[.3,.5,.8]); a/=np.linalg.norm(a); b=np.cross(n,a); T=np.linspace(0,r.uniform(2.5,6),12)+r.uniform(0,6); q=R0*r.uniform(.45,1.08)*(1+.12*np.sin(T*2.3+i));
        pts=c+(np.cos(T)*q)[:,None]*a+(np.sin(T)*q)[:,None]*b*r.uniform(.7,1)+n*r.uniform(-.3,.3)*R0; pts=pts*(1,1,.85)
        if i<5: pts=np.vstack([[c[0]+r.normal(0,.3),c[1]+r.normal(0,.3),.1],pts])
        S.append(pts/(2,1.52,1)); Rr.append(1.3e-5); Hv.append(r.uniform(.1,.95))
    return S,Rr,Hv
def node_group(kn,rk,pu,lo,fz,pl,mats):
    ng=bpy.data.node_groups.new('GLOVE_KNIT','GeometryNodeTree'); ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); g=NT(ng); o=lambda n,k=0:[x for x in n.outputs if x.enabled][k]; L=ng.links.new
    gi=g('NodeGroupInput'); go=g('NodeGroupOutput')
    att=lambda n,t='FLOAT':o(g('GeometryNodeInputNamedAttribute',{'Name':n},data_type=t))
    M=lambda op,a,b=0.,c=0.:o(g('ShaderNodeMath',{0:a,1:b,2:c},operation=op))
    cmp=lambda a,b,op='EQUAL':o(g('FunctionNodeCompare',{'A':a,'B':b,'Epsilon':.1} if op=='EQUAL' else {'A':a,'B':b},data_type='FLOAT',operation=op))
    AND=lambda a,b:o(g('FunctionNodeBooleanMath',{0:a,1:b},operation='AND')); NOT=lambda a:o(g('FunctionNodeBooleanMath',{0:a},operation='NOT'))
    def sock(n,name,typ): return [s for s in n.outputs if s.name==name and s.type==typ][0]
    def store(geo,name,val,typ,dom,sel=None):
        n=g('GeometryNodeStoreNamedAttribute',data_type=typ,domain=dom); L(geo,n.inputs['Geometry']); n.inputs['Name'].default_value=name; s=[i for i in n.inputs if i.name=='Value' and i.enabled][0]
        if hasattr(val,'is_output'): L(val,s)
        else: s.default_value=val
        return o(n)
    sep=g('GeometryNodeSeparateGeometry',{'Geometry':o(gi),'Selection':cmp(att('solid'),1.)},domain='FACE'); solid,cloth=o(sep,0),o(sep,1)
    nrm=o(g('GeometryNodeInputNormal')); pos=o(g('GeometryNodeInputPosition')); idx=o(g('GeometryNodeInputIndex'))
    geo=cloth

    geo=store(geo,'vn',nrm,'FLOAT_VECTOR','POINT')
    for k in range(4):
        cf=g('GeometryNodeCornersOfFace',{'Face Index':idx,'Sort Index':k}); vc=g('GeometryNodeVertexOfCorner',{'Corner Index':o(cf)})
        for nm,src in(('p',pos),('n',att('vn','FLOAT_VECTOR'))): geo=store(geo,nm+str(k),o(g('GeometryNodeFieldAtIndex',{'Index':o(vc),'Value':src},data_type='FLOAT_VECTOR',domain='POINT')),'FLOAT_VECTOR','FACE')
    pts=o(g('GeometryNodeMeshToPoints',{'Mesh':geo},mode='FACES'))
    def inst(points,objs,sel,side,density=None):
        c=g('GeometryNodeGeometryToInstance')
        for ob in reversed(objs): L(g('GeometryNodeObjectInfo',{'Object':ob}).outputs['Geometry'],c.inputs[0])
        rn=g('FunctionNodeRandomValue',data_type='INT'); pk=o(rn)
        for s_ in rn.inputs:
            if s_.enabled and s_.name in('Min','Max','Seed'): s_.default_value={'Min':0,'Max':len(objs)-1,'Seed':len(objs)+side+3}[s_.name]
        i=g('GeometryNodeInstanceOnPoints',{'Points':points,'Instance':o(c),'Pick Instance':True,'Instance Index':pk});
        if sel is not None: L(sel,i.inputs['Selection'])
        r=o(g('GeometryNodeRealizeInstances',{'Geometry':o(i)}))
        t=g('ShaderNodeSeparateXYZ',{0:att('tp','FLOAT_VECTOR')}); u,v,h=o(t,0),o(t,1),o(t,2)

        def lerp(a,b,f):
            n=g('ShaderNodeMix',data_type='VECTOR',clamp_factor=False)
            for s_ in n.inputs:
                if s_.enabled: L({'Factor':f,'A':a,'B':b}[s_.name],s_)
            return o(n)
        bi=lambda n:lerp(lerp(att(n+'0','FLOAT_VECTOR'),att(n+'1','FLOAT_VECTOR'),u),lerp(att(n+'3','FLOAT_VECTOR'),att(n+'2','FLOAT_VECTOR'),u),v)
        P=o(g('ShaderNodeVectorMath',{0:bi('n'),1:M('MULTIPLY',h,.001*side),2:bi('p')},operation='MULTIPLY_ADD')); return o(g('GeometryNodeSetPosition',{'Geometry':r,'Position':P}))
    pt,pr,low=att('part'),att('purl'),att('low'); isrib=cmp(pt,0.); ok=cmp(pr,-.5,'GREATER_THAN'); up=cmp(low,0.); plain=AND(ok,NOT(isrib)); P1=cmp(pr,1.); P0=cmp(pr,0.); near=AND(isrib,cmp(att('row'),14.,'LESS_THAN'))
    parts=[inst(pts,kn,AND(plain,up),1),inst(pts,lo,AND(P0,NOT(up)),1),inst(pts,rk,AND(AND(isrib,up),P0),1),inst(pts,pu,AND(isrib,P1),1),inst(pts,rk,AND(near,P1),-1),inst(pts,pu,AND(near,P0),-1),inst(pts,fz,AND(ok,up),1),inst(pts,pl,cmp(att('pill'),1.),1)]

    base=o(g('GeometryNodeSetPosition',{'Geometry':geo,'Offset':o(g('ShaderNodeVectorMath',{0:att('vn','FLOAT_VECTOR'),'Scale':-.00022},operation='SCALE'))}))
    j=g('GeometryNodeJoinGeometry')
    for x in [solid,base,*parts]: L(x,j.inputs[0])
    out=o(j)
    for n in ['vn','tp',*[a+str(k) for a in 'pn' for k in range(4)]]: out=o(g('GeometryNodeRemoveAttribute',{'Geometry':out,'Name':n}))
    L(out,go.inputs[0]); return ng
def tube_mesh(C,rad,k=6,closed=False):
    """render script"""
    C=np.asarray(C,float); n=len(C); T=np.roll(C,-1,0)-np.roll(C,1,0) if closed else np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; up=np.array([0,0,1.]); A=np.cross(T,up); A/=np.linalg.norm(A,axis=1)[:,None]+1e-9; B=np.cross(A,T); an=np.arange(k)*2*np.pi/k; rad=np.broadcast_to(rad,n)
    V=(C[:,None]+(A[:,None]*np.cos(an)[None,:,None]+B[:,None]*np.sin(an)[None,:,None])*rad[:,None,None]).reshape(-1,3); Fc=[]
    for a in range(n if closed else n-1):
        for b in range(k): Fc.append((a*k+b,((a+1)%n)*k+b,((a+1)%n)*k+(b+1)%k,a*k+(b+1)%k))
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; UV=np.stack([np.repeat(s*.13,k),np.tile(np.arange(k)/k*.5,n),np.zeros(n*k)],1); return V,Fc,UV
def flake(r,R0,star):
    """render script"""
    nr,nt=9,48; V=[(0,0,R0*.42)]; ph=r.uniform(0,1); q=r.uniform(.7,1.15,6)
    for a in range(1,nr+1):
        for b in range(nt):
            th=b/nt*2*math.pi; arm=max(0,math.cos(3*(th-ph)))**3*q[int(((th-ph)/(math.pi/3)+.5))%6]; Rm=R0*(1-star*.55+star*.75*arm+.05*math.sin(th*2+ph*9)); f=a/nr; s=math.sin(f*math.pi/2); V.append((Rm*s*math.cos(th),Rm*s*math.sin(th),R0*(.42+.06*math.sin(th*5+f*7))*math.cos(f*math.pi/2)*(1-.4*star*(1-arm)*f)))
    V.append((0,0,-R0*.12)); Fc=[(0,1+b,1+(b+1)%nt) for b in range(nt)]
    for a in range(nr-1):
        for b in range(nt): p=1+a*nt; Fc.append((p+b,p+nt+b,p+nt+(b+1)%nt,p+(b+1)%nt))
    e=1+(nr-1)*nt; Fc+=[(e+(b+1)%nt,e+b,len(V)-1) for b in range(nt)]; return np.array(V),Fc
def bead(R0,k=10):
    V=[(0,0,R0)]; Fc=[]
    for a in range(1,k//2+2):
        for b in range(k): t=a/(k//2+2)*math.pi; V.append((R0*math.sin(t)*math.cos(b/k*2*math.pi),R0*math.sin(t)*math.sin(b/k*2*math.pi),R0*math.cos(t)*.92))
    V.append((0,0,-R0*.92)); n=k//2+1; Fc=[(0,1+b,1+(b+1)%k) for b in range(k)]+[(1+a*k+b,1+a*k+k+b,1+a*k+k+(b+1)%k,1+a*k+(b+1)%k) for a in range(n-1) for b in range(k)]+[(1+(n-1)*k+(b+1)%k,1+(n-1)*k+b,len(V)-1) for b in range(k)]; return np.array(V),Fc
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); d=np.load(W+'/sim.npz'); Q=d['Q']; A=d['A']; XS=[d[k].astype(float) for k in('X1','X2','X3')]; rs=np.random.default_rng(21); nQ=len(Q)

    nV=len(XS[0]); ea=np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); ea=np.unique(np.sort(ea[ea[:,0]!=ea[:,1]],1),axis=0); dg=np.bincount(ea.ravel(),minlength=nV)[:,None]
    wt=np.full(nV,.35); lens={2+i:F[i][2] for i in range(4)}; lens[6]=TL; tipd=np.array([lens[p]-r_ if p>1 else 99 for p,r_ in zip(A[:,0],A[:,1])]); near=np.full(nV,99.); [np.minimum.at(near,Q[:,k],tipd) for k in range(4)]
    for x in XS:
        for it in range(9):
            s_=np.zeros_like(x); np.add.at(s_,ea[:,0],x[ea[:,1]]); np.add.at(s_,ea[:,1],x[ea[:,0]]); w_=np.where(near<=3,.6,np.where(near<=5,.3,0.))[:,None]+(it<2)*.35; x+=(s_/dg-x)*np.minimum(w_,.7)
    for x in XS: x[:,2]-=XS[0][:,2].min()-.95
    for x in XS[1:]: x[:,2]-=.70*np.clip((x[:,0]-55)/30,0,1)
    def vnorm(X):
        q=X[Q]; n=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1]); v=np.zeros_like(X)
        for k in range(4): np.add.at(v,Q[:,k],n)
        return v/(np.linalg.norm(v,axis=1)[:,None]+1e-9)
    NS=[vnorm(x) for x in XS]; cen=[x[Q].mean(1) for x in XS]; fn=[n[Q].mean(1) for n in NS]
    print('up share',(fn[0][:,2]>0).mean(),'median nz back',np.median(fn[0][(A[:,0]==1)&(A[:,2]<N)][:,2]))
    low=np.all([f[:,2]<-.45 for f in fn],0).astype(float); part,row,col,pur=A.T
    find=lambda p,r,c:int(np.where((part==p)&(row==r)&(col==c))[0][0])
    def at(k,f,u,v,h):
        q=Q[f]; w=((1-u)*(1-v),u*(1-v),u*v,(1-u)*v); P=sum(XS[k][q[i]]*w[i] for i in range(4)); n=sum(NS[k][q[i]]*w[i] for i in range(4)); return P+n/np.linalg.norm(n)*h
    def frame(k,f):
        q=XS[k][Q[f]]; n=fn[k][f]/np.linalg.norm(fn[k][f]); t=(q[3]+q[2]-q[0]-q[1]); t-=n*(t@n); t/=np.linalg.norm(t); return q.mean(0),np.stack([np.cross(n,t)*-1,t,n],1)
    tipf=find(3,F[1][2]-4,5); tips=[at(k,tipf,.5,.5,.6) for k in range(3)]
    img=yarn_png(W+'/yarn.png'); wool=wool_material('wool_yarn',img); hair=wool_material('wool_hair',img,True); darn=wool_material('wool_darning',img,dark=.55)
    pearl=simple_mat('pearl',Base_Color=(.70,.665,.61,1),Roughness=.20,Specular_IOR_Level=.55,Coat_Weight=.7,Coat_Roughness=.06,Subsurface_Weight=.35,Subsurface_Scale=.0012,Thin_Film_Thickness=330.,Thin_Film_IOR=1.38)
    g=NT(pearl.node_tree); P=pearl.node_tree.nodes['Principled BSDF']; tc=g('ShaderNodeTexCoord'); wv=g('ShaderNodeTexNoise',{'Vector':tc.outputs['Object'],'Scale':330.,'Detail':3.,'Distortion':1.4}); cr=g('ShaderNodeMix',{0:wv.outputs[0],6:(.80,.75,.69,1),7:(.55,.56,.56,1)},data_type='RGBA'); pearl.node_tree.links.new(cr.outputs[2],P.inputs['Base Color'])
    ice=simple_mat('snow_melt',Base_Color=(.97,.985,1,1),Roughness=.12,IOR=1.31,Transmission_Weight=1.); drop=simple_mat('water_drop',Base_Color=(1,1,1,1),Roughness=.0,IOR=1.333,Transmission_Weight=1.)
    n_=NT(ice.node_tree); bp=n_('ShaderNodeBump',{'Height':n_('ShaderNodeTexNoise',{'Vector':n_('ShaderNodeTexCoord').outputs['Object'],'Scale':1500.,'Detail':3.}).outputs[0],'Strength':.35,'Distance':.0002}); ice.node_tree.links.new(bp.outputs[0],ice.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    MATS=[wool,darn,pearl,ice,drop]

    SV=[[],[],[]]; SF=[];SM=[];SUV=[]; ns=[0]
    def put(vs,Fc,mat,uv=None):
        for k in range(3): SV[k].append(vs[k])
        b=ns[0]; SF.extend([tuple(b+i for i in f) for f in Fc]); SM.extend([mat]*len(Fc)); SUV.append(np.zeros((len(vs[0]),3)) if uv is None else uv); ns[0]+=len(vs[0])
    def rigid(f,v,Fc,mat,du=0,h=0,turn=0):
        c,s=math.cos(turn),math.sin(turn); v=np.asarray(v)@np.array([[c,s,0],[-s,c,0],[0,0,1]]); out=[]
        for k in range(3): o_,R_=frame(k,f); out.append(o_+(v+(0,0,h))@R_.T)
        put(out,Fc,mat)
    def yarn(path,rad,mat,k=6):
        r_=[tube_mesh([at(s,*p) for p in path],rad,k) for s in range(3)]; put([x[0] for x in r_],r_[0][1],mat,r_[0][2])
    edge=[tube_mesh([XS[s][Q[find(0,0,c)][0]]+(-.15+.12*math.sin(c*2.1),0,.05*math.sin(c*1.3)) for c in range(M)],.62+.10*np.sin(np.arange(M)*math.pi),7,True) for s in range(3)]; put([e[0] for e in edge],edge[0][1],0,edge[0][2])

    m6=2*K; kc=K+K//2; r0=22; c0=kc-3
    def cell(x,y): return find(6,r0+int(y),(c0+int(x))%m6),1-(x%1),y%1
    for a in range(8):
        x=.4+a*.55+rs.normal(0,.05); lo_=rs.uniform(-.9,.3); hi_=5.2+rs.uniform(-.3,1.0); T=np.linspace(0,1,26); yarn([(*cell(x+.10*math.sin(t*5+a),1+lo_+(hi_-lo_)*t),.62+.17*math.cos(math.pi*((lo_+(hi_-lo_)*t)/.62+a))-(.5 if t in(0,1) else 0)) for t in T],.25,1,5)
    for b in range(8):
        y=1.0+b*.60+rs.normal(0,.05); l0=rs.uniform(-.1,.35); l1=4.5+rs.uniform(0,.5); T=np.linspace(0,1,24); yarn([(*cell(l0+(l1-l0)*t,y+.10*math.sin(t*4+b)),.62-.17*math.cos(math.pi*((l0+(l1-l0)*t-.4)/.55+(b)))-(.5 if t in(0,1) else 0)) for t in T],.25,1,5)

    fb=find(0,11,17); prof=[(0,1.05),(2.1,1.08),(2.7,1.35),(3.1,1.72),(3.6,1.86),(4.05,1.70),(4.28,1.30),(4.30,.95),(4.0,.55),(2.5,.25),(0,.2)]; nt=40; bv=[];bf=[]
    prof2=[];
    for a in range(len(prof)-1):
        for t in (0,.5): prof2.append((prof[a][0]*(1-t)+prof[a+1][0]*t,prof[a][1]*(1-t)+prof[a+1][1]*t))
    prof2=prof2[1:]+[(.01,.2)]
    for (r_,z_) in prof2:
        for b in range(nt): t=b/nt*2*math.pi; bv.append((1.36*r_*math.cos(t)*1.01,1.36*r_*math.sin(t)*.99,1.2*z_))
    bf=[((a+1)*nt+b,(a+1)*nt+(b+1)%nt,a*nt+(b+1)%nt,a*nt+b) for a in range(len(prof2)-1) for b in range(nt)]+[tuple(range(nt))]
    tl=np.array([[math.cos(.07),0,math.sin(.07)],[0,1,0],[-math.sin(.07),0,math.cos(.07)]]); rigid(fb,np.array(bv)@tl.T,bf,2,h=.75,turn=.5)
    for sx in(-1,1):
        pass
    for j in range(4):
        q=(j-1.5)*.24; T=np.linspace(-1,1,13); C=np.stack([T*1.4,np.full(13,q*1.3)+.05*np.sin(T*3+j),1.25+.48*np.sqrt(np.clip(1-T**2,0,1))+.05*j%2*.1],1); v,f_,u_=tube_mesh(C,.17,5); rigid(fb,v@tl.T,f_,1,h=.75,turn=1.1)

    vis=np.where((fn[0][:,2]>.75)&(part>0)&(pur==0))[0]
    spots=[(find(1,46,13),2.1,.95),(find(4,16,4),1.55,.8),(find(1,70,27),1.75,.55)]
    for f,R0,st in spots:
        v,f_=flake(rs,R0,st); rigid(f,v,f_,3,h=.95,turn=rs.uniform(0,6)); c0_=cen[0][f]
        near=vis[np.argsort(np.linalg.norm(cen[0][vis]-c0_,axis=1))[8:70]]
        for q in rs.choice(near,4,replace=False): R1=rs.uniform(.18,.5); v,f_=bead(R1,12); rigid(q,v,f_,4,h=.62+R1*.8)
    for q in rs.choice(vis,26,replace=False): R1=min(.7,.16+rs.exponential(.16)); v,f_=bead(R1,12); rigid(q,v,f_,4,h=.62+R1*.85)

    nv=len(XS[0]); CO=[np.vstack([XS[k],*SV[k]])*.001 for k in range(3)]; faces=[tuple(dict.fromkeys(q)) for q in Q.tolist()]+[tuple(int(nv+i) for i in f) for f in SF]
    me=bpy.data.meshes.new('GLOVE_WOOL'); me.from_pydata(CO[0].tolist(),[],faces); me.shade_smooth()
    for m in MATS: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.r_[np.zeros(nQ,int),SM].astype(np.int32))
    ne=len(SF); pad=lambda a,v=0.:np.r_[np.asarray(a,float),np.full(ne,float(v))].astype(np.float32)
    tone=np.zeros(nQ); lines={}
    for i,(p,r_,c) in enumerate(A[:,:3]): lines.setdefault((p,r_),rs.normal(0,.16)); tone[i]=.5+lines[(p,r_)]+.10*math.sin(c*.35+r_*1.7)+rs.normal(0,.07)
    wear=np.exp(-((cen[0][:,0]-cen[0][:,0].max())/25)**2)+.35+.5*np.exp(-((cen[0][:,0]+60)/18)**2); pl=np.zeros(nQ); cand=np.where((low==0)&(pur==0)&(part>0))[0]; pl[rs.choice(cand,58,replace=False,p=wear[cand]/wear[cand].sum())]=1
    for n,v in(('part',part),('row',row),('purl',pur),('low',low),('pill',pl),('rnd',rs.uniform(0,1,nQ)),('tone',tone)): me.attributes.new(n,'FLOAT','FACE').data.foreach_set('value',pad(v,.5 if n in('rnd','tone') else 0))
    me.attributes.new('solid','FLOAT','FACE').data.foreach_set('value',np.r_[np.zeros(nQ),np.ones(ne)].astype(np.float32)); me.attributes.new('wetd','FLOAT','FACE').data.foreach_set('value',np.r_[np.linalg.norm(cen[0]-tips[0],axis=1),np.full(ne,999.)].astype(np.float32))
    me.attributes.new('yuv','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.vstack([np.zeros((nv,3)),*SUV]).astype(np.float32).ravel())
    ob=bpy.data.objects.new('GLOVE_WOOL',me); C=bpy.data.collections.new('GLOVE_WOOL'); bpy.context.scene.collection.children.link(C); C.objects.link(ob)
    ob.shape_key_add(name='Basis')
    for n,k in(('lean',1),('lean_low',2)): s=ob.shape_key_add(name=n); s.data.foreach_set('co',CO[k].astype(np.float32).ravel()); s.value=0
    ob['湿']=0.; ob.id_properties_ui('湿').update(min=0.,max=1.,description='wet patch at the middle fingertip')
    T=lambda n,s,m=wool:tmesh(n,*s,m)
    kn=[T(f'gw_knit{i}',stitch(seed=i)) for i in range(6)]; rk=[T(f'gw_rib{i}',stitch(-.28,1.28,.30,rings=4,seed=10+i,rib=.34)) for i in range(4)]; pu=[T(f'gw_purl{i}',purl(i)) for i in range(2)]; lo=[T(f'gw_low{i}',stitch(rings=2,cross=3,seed=20+i)) for i in range(2)]
    fz=[tcurves(f'gw_fuzz{i}',*fuzz(i),hair) for i in range(24)]; pls=[tcurves(f'gw_pill{i}',*pill(i),hair) for i in range(5)]
    ob.modifiers.new('KNIT','NODES').node_group=node_group(kn,rk,pu,lo,fz,pls,MATS)
    for v in(0,1):
        ob.data.shape_keys.key_blocks['lean'].value=v; bpy.context.view_layer.update(); gs=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).evaluated_geometry(); e=gs.mesh; e.calc_loop_triangles(); p=np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co',p); p=p.reshape(-1,3); print('lean',v,'tris',len(e.loop_triangles),'min',p.min(0).round(4),'max',p.max(0).round(4),'curves',gs.curves and (len(gs.curves.curves),len(gs.curves.points)))
    ob.data.shape_keys.key_blocks['lean'].value=0; print('middle fingertip (m)',{n:(t*.001).round(4).tolist() for n,t in zip(('flat','lean','lean_low'),tips)},'button',(cen[0][fb]*.001).round(4))
    out=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'glove_wool_s20.blend'); out=os.environ.get('GLOVE_OUT',out); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print(out,round(os.path.getsize(out)/1e6,2),'MB')
if 'bpy' in sys.modules: build()

elif sys.argv[1:2]==['sim']: simulate()
