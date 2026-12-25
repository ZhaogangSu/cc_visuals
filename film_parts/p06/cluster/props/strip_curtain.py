"""render script"""
import bpy, math, json, os
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'strip_curtain')
FROST=1.0; KL,KW,GS=.42,.7,.20
W=.30; TH=.003; R=34; G=9.81
WEST=(0,47.96,0)
EXPLODE_20=[dict(frame=20,x=0.0,half_width=.5,speed=6.8,direction=1,bodies=1)]
PRESET_19_01=dict(hits=[dict(frame=55,x=0.0,half_width=.5,speed=6.8,direction=1,bodies=1)],frames=(1,465))
PRESET_19_04=dict(hits=[dict(path=[(1,.20,.66,1.46),(41,.20,-.16,1.46),(61,.20,-.57,1.46)],radius=.20,lead=.24)],frames=(1,240))

def _layout(width,height,seed):
    rg=np.random.default_rng(seed); n=int(round((width-.04-W)/.1975))+1; pitch=(width-.04-W)/(n-1)
    miss={int(n*.235),int(n*.765)}; new=int(n*.60)
    P=[]
    for i in range(n):
        q=dict(slot=i,x=-(width-.04)/2+W/2+i*pitch+rg.normal(0,.003),layer=i%2,new=i==new,var=int(rg.integers(8)),
               cut=float(np.clip(rg.normal(.075,.045),.02,.19)) if rg.random()<.8 else float(rg.uniform(.16,.30)),
               curl=float(rg.uniform(.002,.013)),curl2=float(rg.uniform(-.006,.010)),age=float(np.clip(rg.choice((.28,.5,.72,.95))+rg.normal(0,.06),.2,1)),seed=int(rg.integers(1<<30)))
        if i not in miss: P.append(q)

    for q in P: q['wear']=float(.12+.88*math.exp(-(q['x']/1.45)**4))
    for k,q in enumerate(P): q['yel']=0. if q['new'] else {4:.85,11:1.,18:.7,25:.9}.get(k,.10+.12*rg.random())
    P[0]['cut']=min(P[0]['cut'],.05); return P,height-.092,n,pitch

def _cross(a,b): return np.stack((a[...,1]*b[...,2]-a[...,2]*b[...,1],a[...,2]*b[...,0]-a[...,0]*b[...,2],a[...,0]*b[...,1]-a[...,1]*b[...,0]),-1)
def _unit(n): return n/np.sqrt(np.einsum('...i,...i',n,n))[...,None]
def _simulate(P,top,hits,frames,fps,seed,draught,width):
    """render script"""
    S=len(P); L=top-.004; h=L/(R-1); rg=np.random.default_rng(seed+7)
    x0=np.array([p['x'] for p in P]); y0=np.array([.0085 if p['layer'] else -.0085 for p in P]); slot=np.array([p['slot'] for p in P])
    X=np.zeros((S,R,2,3)); s=np.arange(R)*h
    X[...,0]=x0[:,None,None]+np.array([-W/2,W/2]); X[...,1]=y0[:,None,None]; X[...,2]=top-s[None,:,None]
    V=np.zeros_like(X); top0=X[:,:1].copy(); dg=math.hypot(h,W); pr=[]
    for k in(0,1):
        a=np.array([a for a in range(S-1) if slot[a+1]==slot[a]+1 and slot[a]%2==k],int); b=a+1; pr.append((a,b,np.where(y0[b]>y0[a],1.,-1.)[:,None]))
    same=[]
    for k in range(4):
        q=[(a,b) for a in range(S) for b in range(a+1,min(S,a+3)) if slot[b]==slot[a]+2 and slot[a]%4==k]; same.append(np.array(q,int).reshape(-1,2))
    gap=TH+.0016
    kl=(.22+.10*rg.random(S))[:,None,None]; g_=G*(1+GS*(np.array([.9,-.5,.2,-1,.6,-.2])[slot%6]+.1*rg.uniform(-1,1,S)))[:,None,None];
    ph=rg.random((S,6))*6.283; fr=.35+rg.random((S,6))*np.array([.5,.7,1.2,1.8,3.0,4.2]); amp=np.array([.05,.045,.05,.05,.09,.08])*draught
    low=(s/L)[None,:]**2; H=[]; C=[]
    for q in hits:
        if 'path' in q:
            K=np.array(q['path'],float); ff=K[:,0]/fps; C.append(dict(t=ff,K=K,r=float(q.get('radius',.2)),lead=float(q.get('lead',.24)),d=1 if K[-1,2]>K[0,2] else -1,side=np.where(x0<np.interp(0,sorted(K[:,2]),K[np.argsort(K[:,2]),1]),-1.,1.))); continue
        for b in range(int(q.get('bodies',1))):
            rr=np.random.default_rng(int(q['frame'])*31+b)
            H.append(dict(t=(q['frame']+b*9*(.8+.4*rr.random()))/fps if b else q['frame']/fps,x=q.get('x',0)+(rr.uniform(-.35,.35) if b else 0),a=float(q.get('half_width',.5)),v=float(q.get('speed',6.5)),d=1 if q.get('direction',1)>=0 else -1,skew=rr.uniform(-.25,.25)))
    f0,f1=frames; out=np.zeros((f1-f0+1,S,R,2,3))
    if H:
        near=np.max([np.exp(-((x0-q['x'])/(q['a']*KW))**4) for q in H],0)[:,None,None]; kl=kl*(1-near)*1.9+near*(KL+.03*rg.random(S))[:,None,None]
    red=(slice(1,R-1,2),slice(2,R,2)); blk=(slice(0,R-1,2),slice(1,R,2)); w_top=np.ones((1,R,1,1)); w_top[0,0]=0; w_top[0,-4:,0,0]=(.85,.7,.5,.36); im=w_top[...,0].copy(); im[0,0]=1
    def link(A,B,wa,wb,l,k=1.):
        d=B-A; n=np.sqrt(np.einsum('...i,...i',d,d))[...,None]; d*=k*(1-l/n)/(wa+wb); A+=wa*d; B-=wb*d
    def frame_(X):
        w=X[:,:,1]-X[:,:,0]; m=X.mean(2); T=np.empty_like(w); T[:,1:-1]=m[:,2:]-m[:,:-2]; T[:,0]=m[:,1]-m[:,0]; T[:,-1]=m[:,-1]-m[:,-2]; return w,_unit(_cross(w,T))
    rec=0.
    def contact(X,Y,e,o,ce,sg):
        p=X[e,:,ce]; A=X[o,:,0]; B=X[o,:,1]; w=B-A; T=np.empty_like(A); T[:,1:-1]=A[:,2:]-A[:,:-2]; T[:,0]=A[:,1]-A[:,0]; T[:,-1]=A[:,-1]-A[:,-2]
        n=_unit(_cross(w,T)); u=np.clip(np.einsum('...i,...i',p-A,w)/(W*W),0,1); d=sg*(np.einsum('...i,...i',p-A,n)-u*np.einsum('...i,...i',w,n))
        c=np.clip(gap-d,0,.02); c[:,0]=0
        if not c.any(): return
        k=sg[...,None]*n; pp=Y[e,:,ce]; AA=Y[o,:,0]; BB=Y[o,:,1]; u=u[...,None]
        ap=-np.einsum('...i,...i',(p-pp)-(A-AA)*(1-u)-(B-BB)*u,k); c1=np.clip(ap,0,c); c=np.minimum(c,c1+rec); m=(1/(1+(1-u)**2+u*u))
        lam=c[...,None]*m*k; X[e,:,ce]=p+lam; X[o,:,0]=A-lam*(1-u); X[o,:,1]=B-lam*u
        lam=(c-c1)[...,None]*m*k; Y[e,:,ce]=pp+lam; Y[o,:,0]=AA-lam*(1-u); Y[o,:,1]=BB-lam*u
    xl=width/2-.012
    for f in range(f0-45,f1+1):
        tf=f/fps; age=min([tf-q['t'] for q in H if tf-q['t']>-.05]+[9]); inC=any(q['t'][0]<=tf<=q['t'][-1]+.5 for q in C)
        ns=20 if age<.6 else 13 if age<2.2 or inC else 8; dt=1/fps/ns; rec=.8*dt
        for k in range(ns):
            t=(f-1+(k+1)/ns)/fps; w,n=frame_(X)
            vn=np.einsum('srci,sri->src',V,n); an=-vn*(.26*np.abs(vn)+kl)
            if draught:
                q=np.sin(fr[:,:,None]*6.283*t+ph[:,:,None]-np.array([.3,.5,.8,1.2,2.2,3.])[None,:,None]*s[None,None,:])*amp[None,:,None]
                an[...,0]+=(.03*draught+q[:,0]+q[:,1]+q[:,2]+q[:,3])*(.3+low)+(q[:,4]+q[:,5])*low; an[...,1]+=(.03*draught+q[:,0]+q[:,1]+q[:,2]-q[:,3])*(.3+low)-(q[:,4]+q[:,5])*low
            A=(an*im)[...,None]*n[:,:,None]; A[...,2]-=g_; A[...,0]-=.5*V[...,0]
            M=.007/h**4*(X[:,2:]-2*X[:,1:-1]+X[:,:-2]); A[:,1:-1]+=2*M+.02/h**2*(V[:,2:]-2*V[:,1:-1]+V[:,:-2]); A[:,2:]-=M; A[:,:-2]-=M
            V+=dt*A; V[:,0]=0; Q=X+dt*V; Q[:,:1]=top0
            for a,b in(blk,red): link(Q[:,a],Q[:,b],w_top[:,a],w_top[:,b],h)
            link(Q[:,1:,0],Q[:,1:,1],1,1,W)
            for (a,b) in(blk,red):
                link(Q[:,a,0],Q[:,b,1],w_top[:,a,0],w_top[:,b,0],dg,.7); link(Q[:,a,1],Q[:,b,0],w_top[:,a,0],w_top[:,b,0],dg,.7)
            for q in H:
                tt=t-q['t']; y=q['v']*tt-.27
                if tt<0 or y>.95: continue
                z=Q[...,2]; dx=Q[...,0]-q['x']; d=q['d']; hh=np.clip((1.92-z)/.45,0,1)**.5; e=1-(dx/(q['a']*np.maximum(hh,.05)))**2
                yf=y+.27*np.sqrt(np.maximum(e,0))+q['skew']*dx; ins=(e>0)&(z<1.9)&(Q[...,1]*d<yf)&(Q[...,1]*d>yf-.9)
                if ins.any(): Q[...,1]=np.where(ins,d*np.maximum(Q[...,1]*d,np.minimum(yf,X[...,1]*d+q['v']*dt*1.05)),Q[...,1]); Q[...,0]+=np.where(ins,np.sign(dx)*np.minimum(np.abs(dx),.3)*dt*2.2,0)
            for q in C:
                if t<q['t'][0] or t>q['t'][-1]: continue
                cx,cy,cz=(np.interp(t,q['t'],q['K'][:,j]) for j in(1,2,3)); m=Q.mean(2); dy=(m[...,1]-cy)*q['d']; b=np.where(dy>0,q['lead'],.30)
                ee=1-(dy/b)**2; hh=np.clip((cz+.42-m[...,2])/.35,0,1)**.5; need=q['r']*np.sqrt(np.maximum(ee,0))*hh
                sd=q['side'][:,None]; edge=np.where(sd<0,Q[...,0].max(2)-cx,cx-Q[...,0].min(2)); c=np.where((ee>0)&(hh>0),np.clip(edge+need,0,1.3*dt),0)
                if c.any(): Q[...,0]+=(sd*c)[...,None]; Q[...,1]+=((c>0)*q['d']*dt*.25)[...,None]
            for a,b,sg in pr: contact(Q,X,b,a,0,sg); contact(Q,X,a,b,1,-sg)
            for q in same:
                a,b=q[:,0],q[:,1]; D=Q[b,:,0]-Q[a,:,1]; w=(Q[a,:,1]-Q[a,:,0])/W; gx=np.einsum('...i,...i',D,w); r2=np.einsum('...i,...i',D,D)-gx*gx
                c=np.where((gx<.002)&(gx>-.2)&(r2<.012**2),np.clip(.002-gx,0,.003),0)*.5
                if c.any(): c[:,0]=0; c=(c[...,None]*w)[:,:,None]; Q[a]-=c; Q[b]+=c; X[a]-=c; X[b]+=c
            d=Q-top0; r=np.sqrt(np.einsum('...i,...i',d,d)); Q[:]=top0+d*np.minimum(1,s[None,:,None]*1.0005/np.maximum(r,1e-9))[...,None]
            np.maximum(Q[...,2],.004,out=Q[...,2]); Q[...,0]=np.where(np.abs(Q[...,1])<.14,np.clip(Q[...,0],-xl,xl),Q[...,0])
            V=(Q-X)/dt; X=Q; sp=np.sqrt(np.einsum('...i,...i',V,V))[...,None]; V*=np.minimum(1,13/np.maximum(sp,1e-6))
        if f>=f0: out[f-f0]=X
    d=np.diff(out,axis=2); l=np.sqrt((d*d).sum(-1,keepdims=True)); out[:,:,1:]=out[:,:,:1]+np.cumsum(d*h/l,axis=2)
    return out.astype(np.float32)

def _weights(sr):
    i=np.clip(np.floor(sr).astype(int),0,R-2); t=np.clip(sr-i,0,1); ext=np.maximum(sr-(R-1),0)
    w=np.stack((-.5*t+t*t-.5*t**3,1-2.5*t*t+1.5*t**3,.5*t+2*t*t-1.5*t**3,-.5*t*t+.5*t**3),-1)
    d=np.stack((-.5+2*t-1.5*t*t,-5*t+4.5*t*t,.5+4*t-4.5*t*t,-t+1.5*t*t),-1); w+=ext[:,None]*d
    I=i[:,None]+np.arange(-1,3); a=I[:,0]<0; b=I[:,3]>R-1
    for M in(w,d):
        g=M[a,0]; M[a,1]+=2*g; M[a,2]-=g; M[a,0]=0; g=M[b,3]; M[b,2]+=2*g; M[b,1]-=g; M[b,3]=0
    return np.clip(I,0,R-1),w,d
def _curl(p,s,u,L):
    """render script"""
    lay=1 if p['layer'] else -1; end=L-p['cut']
    return lay*(p['curl']*(np.maximum(s,0)/L)**.7*(2*u-1)**2+max(p['curl2'],0)*np.clip((s-(end-.5))/.5,0,1.1)**2*1.5)

def _strip_sheet(p,L):
    """render script"""
    rg=np.random.default_rng(p['seed']); e=.0022/W
    U=np.concatenate(([0,e],np.linspace(.035,.965,15),[1-e,1])); nu=len(U); end=L-p['cut']; fine=.34
    S=np.concatenate((np.linspace(0,end-fine,66,endpoint=False),np.linspace(end-fine,end,38))); ns=len(S)
    s=np.repeat(S[:,None],nu,1); u=np.repeat(U[None],ns,0); n=np.zeros(ns*nu); x=U*W
    o=rg.normal(0,.05)*(x-W/2)+sum(rg.normal(0,a)*np.sin(x*f*6.283+rg.random()*6.283) for a,f in((.004,4),(.003,9),(.0018,21)))
    jag=np.cumsum(rg.normal(0,.0016,nu)); o+=jag-jag.mean()
    if not p['new'] and rg.random()<.45:
        c=rg.uniform(.05,.14); hgt=rg.uniform(.04,.13); xx=x if rg.random()<.5 else W-x; o-=np.maximum(0,1-xx/c)**.8*hgt
    if p['new']: o*=.12
    o=np.minimum(o,p['cut']-.012); s=s+np.clip((s-(end-fine))/fine,0,1)**1.5*o[None]; slits=[]
    if not p['new']:
        for _ in range(rg.integers(0,3)):
            c=int(rg.integers(4,nu-4))
            if all(abs(c-a[0])>4 for a in slits): slits.append((c,rg.uniform(.05,.30),rg.uniform(-1,1)))
    vid=np.arange(ns*nu).reshape(ns,nu); s0=s.ravel().copy(); u0=u.ravel().copy(); sv=[s0]; uv=[u0]; nv=[n]; base=ns*nu; left=vid.copy()
    for c,hg,b in slits:
        rows=np.arange(max(ns-36,min(ns-3,int(np.searchsorted(S,end-hg)))),ns); m=len(rows); g=np.arange(1,m+1)/m; wob=np.cumsum(rg.normal(0,.0012,m)); op=.0012+.006*g*abs(b)
        idx=vid[rows,c]; ss=s0[idx].copy(); uu=u0[idx].copy(); u0[idx]=uu+(wob+op)/W
        left[rows,c]=np.arange(base,base+m); base+=m; sv.append(ss-.004*g*b); uv.append(uu+(wob-op)/W); nv.append(np.zeros(m))
        lift=.028*b*g**1.6
        for j in range(0,4): n[vid[rows,c+j]]+=lift*(1-j/4)
    sv,uv,nv=map(np.concatenate,(sv,uv,nv))
    F=np.stack((vid[:-1,:-1],left[:-1,1:],left[1:,1:],vid[1:,:-1]),-1).reshape(-1,4)
    return sv,uv,nv+_curl(p,sv,uv,L),F

def _skin(P,top,ice,seed):
    L=top-.004; h=L/(R-1); VS,VU,VN,VK=[],[],[],[]; Fq=[]; Ft=[]; Mq=[]; Mt=[]; base=0
    def add(s,u,n,k):
        nonlocal base
        VS.append(s);VU.append(u);VN.append(n);VK.append(np.full(len(s),k)); b=base; base+=len(s); return b
    ico=np.array([(0,0,1)]+[(math.cos(a)*math.sin(b),math.sin(a)*math.sin(b),math.cos(b)) for b in(.42,.85,1.3,1.8,2.35) for a in np.arange(10)*math.pi/5]+[(0,0,-1)])

    iq=np.array([(1+r*10+j,1+r*10+(j+1)%10,1+(r+1)*10+(j+1)%10,1+(r+1)*10+j) for r in range(4) for j in range(10)]); it=np.array([(0,1+(j+1)%10,1+j) for j in range(10)]+[(51,41+j,41+(j+1)%10) for j in range(10)]); ang=np.arctan2(ico[:,1],ico[:,2])
    for k,p in enumerate(P):
        s,u,n,F=_strip_sheet(p,L); m=len(s)
        E=np.concatenate([F[:,[a,(a+1)%4]] for a in range(4)]); key=np.sort(E,1); _,ix,ct=np.unique(key[:,0]*100000+key[:,1],return_index=True,return_counts=True); ix=ix[ct==1]; B=E[ix]; ef=np.tile(np.arange(len(F)),4)[ix]
        b0=add(s,u,n+TH/2,k); b1=add(s,u,n-TH/2,k); Fq+= [F[:,::-1]+b0,F+b1]; Mq.append(np.zeros(2*len(F),int))
        be=np.unique(B); mp=np.full(m,-1); mp[be]=np.arange(len(be))
        tx=(u[B[:,1]]-u[B[:,0]])*W; ty=s[B[:,1]]-s[B[:,0]]; nx,ny=ty,-tx; ox=(u[B].mean(1)-u[F].mean(1)[ef])*W; oy=s[B].mean(1)-s[F].mean(1)[ef]; sg=np.sign(nx*ox+ny*oy)/(np.hypot(nx,ny)+1e-9); du=np.zeros(m); ds=np.zeros(m)
        for c in(0,1): np.add.at(du,B[:,c],nx*sg); np.add.at(ds,B[:,c],ny*sg)
        ln=np.hypot(du,ds)[be]+1e-9; b2=add(s[be]+ds[be]/ln*.0009,u[be]+du[be]/ln*.0009/W,n[be],k); a,b=B[:,0],B[:,1]
        Fq+=[np.stack((a+b0,b+b0,mp[b]+b2,mp[a]+b2),-1),np.stack((mp[a]+b2,mp[b]+b2,b+b1,a+b1),-1)]; Mq.append(np.zeros(2*len(B),int))
        if ice>0:
            r2=np.random.default_rng(p['seed']+5); A=[]; end=L-p['cut']; bi=B[np.abs(ny)>np.abs(nx)]; bi=np.unique(bi); hem=bi[(s[bi]>end-.2)&(u[bi]>.01)&(u[bi]<.99)]
            for _ in range(int(26*ice*(.4+p['age'])*(.5 if p['new'] else 1))):
                i=r2.choice(hem); r=r2.lognormal(-5.45,.42); A.append((s[i]+r2.uniform(-.006,.003),u[i]+r2.normal(0,.007)/W,n[i]+r2.normal(0,.002),r*r2.uniform(.8,1.5),r,r*r2.uniform(.7,1.0)))
            for _ in range(int(8*ice*p['age']*r2.random())):
                i=r2.choice(hem); l=r2.uniform(.010,.032); r=l*r2.uniform(.13,.2); A.append((s[i]+l*.6,u[i],n[i],l,r,r))
            for _ in range(int(44*ice*(.3+p['age']))):
                r=r2.lognormal(-6.35,.5); sd=r2.choice((-1,1)); ss=end-.02-abs(r2.normal(0,.10)); uu=r2.uniform(.04,.96); A.append((ss,uu,float(_curl(p,ss,uu,L))+sd*TH/2,r*r2.uniform(.8,1.7),r,r*.55))
            for a_ in A:
                q3=r2.random(3)*6.283; lump=1+.13*np.sin(2*ang+q3[0])+.10*np.sin(3*ico[:,0]+q3[1])*np.sin(3*ang+q3[2])+.035*r2.normal(0,1,52); j=ico*lump[:,None]; tp=1
                if a_[3]>3.5*a_[4]: v_=np.clip((ico[:,0]+1)/2,0,1); rr=np.hypot(ico[:,1],ico[:,2]); tp=np.where(rr>.01,((1-v_)**.75*(1+.16*np.sin(v_*17+q3[0]))+.05)*1.25/np.maximum(rr,.01),0); j=ico*(.9+.1*lump[:,None])
                b_=add(np.minimum(a_[0]+j[:,0]*a_[3],L-.002),np.clip(a_[1]+j[:,1]*a_[4]*tp/W,-.01,1.01),a_[2]+j[:,2]*a_[5]*tp,k); Fq.append(iq+b_); Mq.append(np.ones(len(iq),int)); Ft.append(it+b_); Mt.append(np.ones(len(it),int))
    s,u,n,k=map(np.concatenate,(VS,VU,VN,VK)); Fq=np.concatenate(Fq); Ft=np.concatenate(Ft) if Ft else np.zeros((0,3),int); mat=np.concatenate(Mq+Mt)
    x=np.array([p['x'] for p in P]); y=np.array([.0085 if p['layer'] else -.0085 for p in P]); co=np.stack((x[k]+(u-.5)*W,y[k]+n,top-s),-1)

    nq,nt=len(Fq),len(Ft); me=bpy.data.meshes.new('条帘皮'); me.vertices.add(len(s)); me.loops.add(nq*4+nt*3); me.polygons.add(nq+nt); li=np.concatenate((Fq.ravel(),Ft.ravel())).astype(np.int32)
    me.loops.foreach_set('vertex_index',li); me.polygons.foreach_set('loop_start',np.concatenate((np.arange(nq)*4,nq*4+np.arange(nt)*3)).astype(np.int32)); me.vertices.foreach_set('co',co.ravel().astype(np.float32)); me.polygons.foreach_set('material_index',mat.astype(np.int32)); me.update(calc_edges=True)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); li=np.zeros(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); me.polygons.foreach_set('use_smooth',np.ones(nq+nt,bool))
    I,w,d=_weights(s/h); I=I*2+(k*2*R)[:,None]
    def at(nm,ty,v): a=me.attributes.new(nm,ty,'POINT'); a.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.ascontiguousarray(v).ravel().astype(np.int32 if ty=='INT' else np.float32))
    for j in range(4): at(f'i{j}','INT',I[:,j])
    at('wa','FLOAT_VECTOR',w[:,:3]); at('wb','FLOAT',w[:,3]); at('da','FLOAT_VECTOR',d[:,:3]); at('db','FLOAT',d[:,3]); at('u','FLOAT',u); at('n','FLOAT',n)
    g=lambda key:np.array([float(p[key]) for p in P])[k]
    at('age','FLOAT',np.where(g('new')>0,.06,g('age'))); at('rnd','FLOAT',np.modf(np.abs(np.sin((k+1)*12.9898)*43758.5453))[0]); at('hgt','FLOAT',top-s); at('wear','FLOAT',g('wear')); at('yel','FLOAT',g('yel')); at('fresh','FLOAT',g('new'))
    uv=me.uv_layers.new(name='UV'); uv.data.foreach_set('uv',np.stack((u*W+k*.37,s),-1)[li].ravel().astype(np.float32))
    uv=me.uv_layers.new(name='UV8'); uv.data.foreach_set('uv',np.stack(((g('var')+.02+.96*np.clip(u,0,1))/8,(top-s)/L),-1)[li].ravel().astype(np.float32)); return me

def _nodes(cage):
    ng=bpy.data.node_groups.new('条帘跟随','GeometryNodeTree'); ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=ng.nodes; K=ng.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput'); oi=N.new('GeometryNodeObjectInfo'); oi.transform_space='ORIGINAL'; oi.inputs['Object'].default_value=cage
    pos=N.new('GeometryNodeInputPosition').outputs[0]
    def attr(nm,ty):
        a=N.new('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs['Name'].default_value=nm; return next(o for o in a.outputs if o.enabled and o.name=='Attribute')
    def vm(op,*a):
        q=N.new('ShaderNodeVectorMath'); q.operation=op
        for i,v in enumerate(a): K.new(v,q.inputs[i])
        return q.outputs[0]
    def sc(v,f): q=N.new('ShaderNodeVectorMath'); q.operation='SCALE'; K.new(v,q.inputs[0]); K.new(f,q.inputs['Scale']); return q.outputs[0]
    def sep(v): q=N.new('ShaderNodeSeparateXYZ'); K.new(v,q.inputs[0]); return list(q.outputs)
    def samp(i):
        q=N.new('GeometryNodeSampleIndex'); q.data_type='FLOAT_VECTOR'; q.domain='POINT'; K.new(oi.outputs['Geometry'],q.inputs['Geometry']); K.new(pos,next(s for s in q.inputs if s.enabled and s.name=='Value')); K.new(i,q.inputs['Index']); return next(o for o in q.outputs if o.enabled)
    w=sep(attr('wa','FLOAT_VECTOR'))+[attr('wb','FLOAT')]; d=sep(attr('da','FLOAT_VECTOR'))+[attr('db','FLOAT')]; u=attr('u','FLOAT'); n=attr('n','FLOAT'); C=T=D=None
    for j in range(4):
        i=attr(f'i{j}','INT'); q=N.new('ShaderNodeMath'); q.operation='ADD'; K.new(i,q.inputs[0]); q.inputs[1].default_value=1; a=samp(i); b=samp(q.outputs[0]); ab=vm('SUBTRACT',b,a); p=vm('ADD',a,sc(ab,u))
        x,y,z=sc(p,w[j]),sc(p,d[j]),sc(ab,w[j]); C=vm('ADD',C,x) if C else x; T=vm('ADD',T,y) if T else y; D=vm('ADD',D,z) if D else z
    nn=vm('NORMALIZE',vm('CROSS_PRODUCT',D,T)); st=N.new('GeometryNodeSetPosition'); K.new(gi.outputs[0],st.inputs['Geometry']); K.new(vm('ADD',C,sc(nn,n)),st.inputs['Position']); K.new(st.outputs[0],go.inputs[0]); return ng

class _B:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.out=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,t,*inp,I={},**k):
        q=s.t.nodes.new('ShaderNode'+t)
        for a,b in k.items(): setattr(q,a,b)
        for i,v in [*enumerate(inp),*I.items()]: s.set(q.inputs[i],v)
        return q
    def set(s,i,v):
        if v is None: return
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        else: i.default_value=v
    def f(s,op,a,b=None,c=None,cl=False): return s.n('Math',a,b,c,operation=op,use_clamp=cl).outputs[0]
    def mr(s,x,a,b,c=0,d=1): return s.n('MapRange',x,a,b,c,d,interpolation_type='SMOOTHSTEP').outputs[0]
    def at(s,nm): return s.n('Attribute',attribute_name=nm).outputs['Fac']
    def mix(s,f,a,b): q=s.n('Mix',data_type='RGBA'); s.set(q.inputs[0],f); s.set(q.inputs[6],a); s.set(q.inputs[7],b); return q.outputs[2]
    def img(s,file,uv,rep='REPEAT'):
        q=s.n('TexImage',uv,extension=rep); im=bpy.data.images.load(os.path.join(TEX,file),check_existing=True); im.colorspace_settings.name='Non-Color'; q.image=im; return s.n('SeparateColor',q.outputs[0]).outputs
def _mat_pvc():
    b=_B('旧PVC条帘'); uv=b.n('UVMap',uv_map='UV').outputs[0]; age=b.at('age'); rnd=b.at('rnd'); hgt=b.at('hgt'); f=b.f
    if os.path.exists(TEX+'/macro.jpg'):
        off=b.n('CombineXYZ',f('MULTIPLY',rnd,7.3),f('MULTIPLY',rnd,3.1),0.).outputs[0]; v=b.n('VectorMath',uv,off,operation='ADD').outputs[0]; v=b.n('VectorMath',v,operation='SCALE',I={'Scale':1/.45}).outputs[0]
        scr,smear,drop=b.img('detail.jpg',v)[:3]; milk0,grime,fog=b.img('macro.jpg',b.n('UVMap',uv_map='UV8').outputs[0],'EXTEND')[:3]
    else:
        st=b.n('Mapping',uv,I={'Scale':(1,.05,1)}).outputs[0]; no=lambda v,sc:b.n('TexNoise',v,I={'Scale':sc,'Detail':4}).outputs[0]
        scr=b.mr(no(st,300),.6,.75); smear=no(uv,9); drop=0.; milk0=no(uv,3); grime=b.mr(no(uv,2),.45,.8); fog=b.mr(hgt,1.6,.2)
    wave=b.n('TexNoise',b.n('Mapping',uv,I={'Scale':(1,.6,1)}).outputs[0],I={'Scale':6.5,'Detail':1.5}).outputs[0]
    wear=b.at('wear'); cloud=b.n('TexNoise',uv,I={'Scale':3.4,'Detail':5,'Roughness':.6,'Distortion':.7}).outputs[0]
    band=f('MULTIPLY',b.mr(f('ADD',hgt,f('MULTIPLY',cloud,.5)),.62,1.0),b.mr(f('ADD',hgt,f('MULTIPLY',cloud,.6)),2.15,1.6)); band=f('MULTIPLY',f('MULTIPLY',band,wear),b.mr(cloud,.36,.62,.18,1.))
    milk=f('MULTIPLY',f('ADD',f('MULTIPLY',milk0,.70),f('MULTIPLY',scr,.45)),f('MULTIPLY',f('ADD',f('MULTIPLY',age,.85),.05),f('ADD',f('MULTIPLY',wear,.55),.45))); milk=f('ADD',milk,f('MULTIPLY',band,.80)); milk=f('ADD',milk,f('MULTIPLY',fog,.26),cl=True)
    dirt=f('MULTIPLY',grime,f('ADD',f('MULTIPLY',age,.9),.03),cl=True)
    yel=b.at('yel'); fresh=b.at('fresh'); tint=b.mix(yel,(.865,.872,.835,1),(.90,.80,.54,1)); tint=b.mix(fresh,tint,(.94,.965,.97,1));
    tint=b.mix(f('MULTIPLY',dirt,.8),tint,(.20,.135,.065,1))
    fine=b.n('TexNoise',uv,I={'Scale':55,'Detail':2}).outputs[0]
    hh=f('ADD',f('ADD',f('MULTIPLY',wave,1.8),f('MULTIPLY',fine,.10)),f('MULTIPLY',scr,-.06)); bump=b.n('Bump',I={'Strength':.6,'Distance':.0018,'Height':hh}).outputs[0]
    wet=b.mr(fog,.25,.6); bump=b.n('Bump',I={'Strength':.8,'Distance':.0011,'Height':f('MULTIPLY',drop,wet),'Normal':bump}).outputs[0]; bead=f('MULTIPLY',b.mr(drop,.05,.2),wet)
    rough=f('MULTIPLY',f('ADD',f('ADD',f('MULTIPLY',milk,.42),f('MULTIPLY',smear,.16)),.03,cl=True),f('SUBTRACT',1.,f('MULTIPLY',bead,.85)))
    pb=b.n('BsdfPrincipled',I={'Base Color':tint,'Roughness':rough,'IOR':1.53,'Transmission Weight':1.0,'Normal':bump}).outputs[0]
    mc=b.mix(yel,(.735,.745,.705,1),(.74,.66,.47,1)); mc=b.mix(dirt,mc,(.13,.085,.045,1))
    tr=b.n('BsdfTranslucent',mc,bump).outputs[0]; df=b.n('BsdfDiffuse',mc,.5,bump).outputs[0]; ml=b.n('MixShader',.30,tr,df).outputs[0]
    fac=f('ADD',f('ADD',f('MULTIPLY',f('POWER',milk,1.25),.56),f('MULTIPLY',f('MULTIPLY',scr,.42),f('ADD',.2,f('MULTIPLY',age,wear)))),f('MULTIPLY',dirt,.34),cl=True); fac=f('MULTIPLY',fac,f('SUBTRACT',1.,f('MULTIPLY',bead,.6))); body=b.n('MixShader',fac,pb,ml).outputs[0]

    n1=b.n('TexNoise',uv,I={'Scale':14,'Detail':5,'Roughness':.62}).outputs[0]; n2=b.n('TexVoronoi',uv,I={'Scale':520}).outputs['Distance']; n3=b.n('TexNoise',uv,I={'Scale':210,'Detail':4,'Roughness':.7}).outputs[0]
    lvl=f('ADD',b.mr(hgt,.36,.03),f('MULTIPLY',f('SUBTRACT',n1,.5),1.5)); fr=f('MULTIPLY',b.mr(f('ADD',lvl,f('MULTIPLY',f('SUBTRACT',n3,.5),.8)),.42,.95),b.mr(n2,.62,.25,.35,1.),cl=True); fr=f('MULTIPLY',fr,FROST)
    fn=b.n('Bump',I={'Strength':.9,'Distance':.0012,'Height':f('ADD',n3,f('MULTIPLY',n2,-.8)),'Normal':bump}).outputs[0]
    fs=b.n('MixShader',.55,b.n('BsdfTranslucent',(.86,.90,.94,1),fn).outputs[0],b.n('BsdfPrincipled',I={'Base Color':(.88,.92,.95,1),'Roughness':.38,'IOR':1.31,'Normal':fn}).outputs[0]).outputs[0]; body=b.n('MixShader',f('MULTIPLY',fr,.85),body,fs).outputs[0]; fac=f('MAXIMUM',fac,f('MULTIPLY',fr,.8))
    lp=b.n('LightPath').outputs; tp=b.n('BsdfTransparent',b.mix(f('MULTIPLY',fac,.55),tint,(.10,.08,.05,1))).outputs[0]
    b.t.links.new(b.n('MixShader',lp['Is Shadow Ray'],body,tp).outputs[0],b.out.inputs[0]); return b.m
def _mat_ice():
    b=_B('底边的冰'); tc=b.n('TexCoord').outputs['Object']; no=b.n('TexNoise',tc,I={'Scale':240,'Detail':3}).outputs[0]
    p=b.n('BsdfPrincipled',I={'Base Color':(.93,.96,.98,1),'Roughness':b.mr(no,.35,.7,.05,.45),'IOR':1.31,'Transmission Weight':1.0,'Normal':b.n('Bump',I={'Strength':.4,'Distance':.001,'Height':no}).outputs[0]}).outputs[0]
    m=b.n('MixShader',.28,p,b.n('BsdfTranslucent',(.86,.9,.93,1)).outputs[0]).outputs[0]; lp=b.n('LightPath').outputs
    b.t.links.new(b.n('MixShader',lp['Is Shadow Ray'],m,b.n('BsdfTransparent',(.8,.84,.88,1)).outputs[0]).outputs[0],b.out.inputs[0]); return b.m
def _mat_zinc():
    b=_B('镀锌横轨'); tc=b.n('TexCoord').outputs['Object']; g=b.n('SeparateColor',b.n('TexVoronoi',tc,I={'Scale':70}).outputs['Color']).outputs[0]; no=b.n('TexNoise',tc,I={'Scale':14,'Detail':8,'Roughness':.7}).outputs[0]
    ru=b.mr(no,.57,.70); c=b.mix(g,(.36,.37,.375,1),(.52,.53,.535,1)); c=b.mix(b.mr(no,.42,.6),c,(.62,.62,.60,1)); c=b.mix(ru,c,(.16,.062,.022,1))
    ro=b.f('ADD',b.f('MULTIPLY',g,.14),b.f('ADD',.38,b.f('MULTIPLY',ru,.4))); me=b.f('SUBTRACT',.95,b.f('MULTIPLY',ru,.9))
    b.t.links.new(b.n('BsdfPrincipled',I={'Base Color':c,'Roughness':ro,'Metallic':me,'Normal':b.n('Bump',I={'Strength':.35,'Distance':.0008,'Height':no}).outputs[0]}).outputs[0],b.out.inputs[0]); return b.m

def _rail(P,top,width,height,seed):
    rg=np.random.default_rng(seed+11); V=[];F=[]
    def box(c,s,bv=.0008,rot=0.):
        half=np.array(s)/2; b_=min(bv,half.min()*.45); i0=len(V); ca,sa=math.cos(rot),math.sin(rot)
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1):
                    for ax in range(3):
                        q=(half-b_)*(sx,sy,sz); q[ax]=half[ax]*(sx,sy,sz)[ax]; V.append((c[0]+q[0]*ca-q[2]*sa,c[1]+q[1],c[2]+q[0]*sa+q[2]*ca))
        ix=lambda t,ax:i0+((t[0]*2+t[1])*2+t[2])*3+ax; Q=[]
        for ax in range(3):
            o=[k for k in range(3) if k!=ax]
            for sd in(0,1):
                l=[]
                for e in((0,0),(1,0),(1,1),(0,1)): t=[0,0,0]; t[ax]=sd; t[o[0]],t[o[1]]=e; l.append(ix(t,ax))
                Q.append(l)
            for e in((0,0),(0,1),(1,0),(1,1)):
                l=[]
                for k,axx in((0,o[0]),(1,o[0]),(1,o[1]),(0,o[1])): t=[0,0,0]; t[ax]=k; t[o[0]],t[o[1]]=e; l.append(ix(t,axx))
                Q.append(l)
        for x in(0,1):
            for y in(0,1):
                for z in(0,1): Q.append([ix((x,y,z),k) for k in range(3)])
        cen=np.array(c)
        for l in Q:
            p=[np.array(V[k]) for k in l]; F.append(l if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),sum(p)/len(p)-cen)>0 else l[::-1])
    def dome(x,y,z,r,hgt,dirn,seg=12):
        i0=len(V)
        for a,b in((1,0),(.94,.35),(.72,.72),(.38,.95)):
            for j in range(seg): t=j*6.28318/seg; V.append((x+r*a*math.cos(t),y+dirn*hgt*b,z+r*a*math.sin(t)))
        V.append((x,y+dirn*hgt,z))
        for k in range(3):
            for j in range(seg): q=[i0+k*seg+j,i0+k*seg+(j+1)%seg,i0+(k+1)*seg+(j+1)%seg,i0+(k+1)*seg+j]; F.append(q if dirn<0 else q[::-1])
        for j in range(seg): q=[i0+3*seg+j,i0+3*seg+(j+1)%seg,i0+4*seg]; F.append(q if dirn<0 else q[::-1])
    Wd=width-.02
    box((0,-.052,height-.030),(Wd,.004,.060)); box((0,-.026,height-.002),(Wd,.056,.004)); box((0,0,height-.022),(Wd,.004,.044))
    for i in range(int(Wd/.45)+1): x=-Wd/2+.08+i*.45; dome(x,-.050,height-.036,.009,.005,1); dome(x,.002,height-.012,.0055,.003,1)
    for p in P:
        y=.0085 if p['layer'] else -.0085; x=p['x']; zc=top+.024; tl=rg.normal(0,.006)
        for sd in(-1,1): box((x,y+sd*(TH/2+.0009),zc),(W-.012+rg.normal(0,.002),.0016,.046),.0004,tl)
        for j in range(5):
            xx=x+(j-2)*.062+rg.normal(0,.001); zz=zc-.004+(j-2)*.062*tl+rg.normal(0,.0008)
            for sd in(-1,1): dome(xx,y+sd*(TH/2+.0016),zz,.0046,.0022,sd)
    me=bpy.data.meshes.new('条帘横轨'); me.from_pydata(V,[],F); me.update(); return me

def _solve(root):
    J=json.loads(root['strip_curtain']); P,top,n,pitch=_layout(J['width'],J['height'],J['seed']); f0,f1=J['frames']
    X=_simulate(P,top,J['hits'],(f0,f1),J['fps'],J['seed'],J['draught'],J['width']); cage=next(o for o in root.children if o.name.startswith('条帘骨架')); me=cage.data
    if me.shape_keys: me.shape_keys.animation_data_clear(); cage.shape_key_clear()
    nf=len(X)
    for i in range(nf): cage.shape_key_add(name=f'f{f0+i}',from_mix=False)
    sk=me.shape_keys; sk.use_relative=False; kb=sk.key_blocks
    for i in range(nf): kb[i].data.foreach_set('co',X[i].ravel()); kb[i].interpolation='KEY_LINEAR'
    for f,v in((f0,kb[0].frame),(f1,kb[-1].frame)): sk.eval_time=v; sk.keyframe_insert('eval_time',frame=f)
    for l in sk.animation_data.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points: k.interpolation='LINEAR'
    me.update_tag(); cage.update_tag(); return X
def make(loc=(0,0,0),rot=0,width=6.4,height=4.4,hits=(),frames=(1,480),seed=19,draught=1.0,ice=1.0,solve=True):
    sc=bpy.context.scene; col=sc.collection; root=bpy.data.objects.new('塑料门帘',None); col.objects.link(root); root.empty_display_size=.3; root.location=loc; root.rotation_euler=rot if hasattr(rot,'__len__') else (0,0,rot)
    P,top,n,pitch=_layout(width,height,seed); S=len(P)
    root['strip_curtain']=json.dumps(dict(width=width,height=height,seed=seed,frames=[int(frames[0]),int(frames[1])],fps=sc.render.fps/sc.render.fps_base,draught=draught,hits=[dict(h) for h in hits]))
    x=np.array([p['x'] for p in P]); y=np.array([.0085 if p['layer'] else -.0085 for p in P]); h=(top-.004)/(R-1); C=np.zeros((S,R,2,3)); C[...,0]=x[:,None,None]+np.array([-W/2,W/2]); C[...,1]=y[:,None,None]; C[...,2]=top-np.arange(R)[None,:,None]*h
    me=bpy.data.meshes.new('条帘骨架'); i=np.arange(S*R*2).reshape(S,R,2); me.from_pydata(C.reshape(-1,3).tolist(),[],np.stack((i[:,:-1,0],i[:,1:,0],i[:,1:,1],i[:,:-1,1]),-1).reshape(-1,4).tolist())
    cage=bpy.data.objects.new('条帘骨架',me); cage.hide_render=True; cage.display_type='WIRE'
    sk=_skin(P,top,ice,seed); sk.materials.append(_mat_pvc()); sk.materials.append(_mat_ice()); skin=bpy.data.objects.new('条帘皮',sk); skin.modifiers.new('跟随','NODES').node_group=_nodes(cage)
    rm=_rail(P,top,width,height,seed); rm.materials.append(_mat_zinc()); rail=bpy.data.objects.new('条帘横轨',rm)
    for o in(cage,skin,rail): col.objects.link(o); o.parent=root
    if solve: _solve(root)
    return root
def burst(root,frame,x=0.,strength=1.,dirn=1,half_width=.5,bodies=1,solve=True):
    J=json.loads(root['strip_curtain']); J['hits'].append(dict(frame=float(frame),x=float(x),half_width=float(half_width),speed=6.5*float(strength),direction=1 if dirn>=0 else -1,bodies=int(bodies))); root['strip_curtain']=json.dumps(J)
    if solve: _solve(root)
    return root
