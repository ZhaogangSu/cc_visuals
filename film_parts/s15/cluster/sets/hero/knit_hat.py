"""render script"""
import bpy, numpy as np, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data; R=np.random.default_rng(1605)
for o in list(D.objects): D.objects.remove(o)
for c in list(D.collections): D.collections.remove(c)
z=np.load(HERE+'/knit_hat_src/drape.npz'); NU,RIB,BODY,CROWN=[int(v) for v in z['meta']]; NV=RIB+BODY+CROWN+1; W,H=5.644,4.233; FOLD=RIB//2
FRONT=math.pi+math.radians(0)
def prep(P):
    P=P.astype(float).copy()
    for _ in range(2):
        q=P.copy(); q+=.18*(np.roll(P,1,1)+np.roll(P,-1,1)-2*P); q[1:-1]+=.18*(P[2:]+P[:-2]-2*P[1:-1]); P=q
    c,s=math.cos(FRONT),math.sin(FRONT); return P@np.array([[c,-s,0],[s,c,0],[0,0,1]]).T
def seat(A,B):
    a,b=[P[:RIB,:,:2].reshape(-1,2) for P in(A,B)]; ca,cb=a.mean(0),b.mean(0); u_,_,v_=np.linalg.svd((a-ca).T@(b-cb)); r_=v_.T@u_.T; A=A.astype(float).copy(); A[...,:2]=(A[...,:2]-ca)@r_.T+cb; return A
G=[prep(.8*seat(z["P0"],z["P1"])+.2*z["P1"]),prep(z["P1"])]; ctr=(G[1].reshape(-1,3).min(0)+G[1].reshape(-1,3).max(0))/2; ctr[2]=0
G=[g-ctr for g in G]
def cr(P,v,u):
    """render script"""
    v=np.clip(v,-.6,NV-1.001); v0=np.floor(v).astype(int); a=(v-v0)[:,None]; u0=np.floor(u).astype(int); b=(u-u0)[:,None]
    w=lambda t:(-.5*t+t*t-.5*t**3,1-2.5*t*t+1.5*t**3,.5*t+2*t*t-1.5*t**3,-.5*t*t+.5*t**3); wa,wb=w(a),w(b); r=0
    for i in range(4):
        vi=np.clip(v0+i-1,0,NV-1)
        for j in range(4): r=r+wa[i]*wb[j]*P[vi,(u0+j-1)%NU]
    return r+np.minimum(v,0)[:,None]*(P[1,np.round(u).astype(int)%NU]-P[0,np.round(u).astype(int)%NU])*0
def nor(P,v,u):
    e=.35; du=cr(P,v,u+e)-cr(P,v,u-e); dv=cr(P,np.minimum(v+e,NV-1.01),u)-cr(P,np.maximum(v-e,0),u); n=np.cross(du,dv); return n/(np.linalg.norm(n,axis=1)[:,None]+1e-9)
sgn=1.
def noise1(p,f,seed,oc=3):
    """render script"""
    r=np.random.default_rng(seed); s=0; t=0
    for o in range(oc):
        for k in range(5):
            d=r.normal(size=3); d/=np.linalg.norm(d); s=s+np.sin(p@d*f*2**o*r.uniform(.7,1.4)+r.uniform(0,6.28))*.5**o; t+=.5**o
    return s/t*2.2
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))

K=18; q=W/5.08; a_,h_,h3,d_,d4,a4=[v*q for v in(1.236,2.975,.034,.92,.002,.059)]
rows=[]
for r in range(NV-1):
    k=0 if r<RIB+BODY else min(11,(r-RIB-BODY+1)//2); rows.append((r,12-k))
mv=np.array([m for _,m in rows]+[1.]);
U=[];VV=[];Z=[];ROW=[];COL=[];SID=[]; sid=0
for r,m in rows:
    n=7*m; t=np.arange(n*K)/K; c=np.floor(t).astype(int); p=(t-c)*2*np.pi
    js=R.normal(size=n)*.045; jx=R.normal(size=n)*.18; jz=R.normal(size=n)*.10; env=np.sin((t-c)*np.pi)**2
    x=t*W+a_*np.sin(2*p)+a4*np.sin(4*p)+jx[c]*env; y=-h_*np.cos(p)*(1+js[c]*env)-h3*np.cos(3*p); zz=-d_*np.cos(2*p)*(1+jz[c]*env)+d4*np.cos(4*p)

    s=np.ones(len(t))
    if r<RIB:
        kn=lambda i:np.where((np.floor(i)%4)<2,1.,-1.); f=t-c; s=np.where(f<.12,kn(c-1)+(kn(c)-kn(c-1))*(.5+f/.24),np.where(f>.88,kn(c)+(kn(c+1)-kn(c))*((f-.88)/.24),kn(c)))
        zz=zz*s+1.75*np.cos((x/W-1)*np.pi/2)
    v=r+.5+y/H+t/n-.5; v=np.clip(v,-.5,None); xi=x/W; mm=np.interp(v,np.arange(len(mv)),mv)
    sec=np.floor(t/m); xs=np.clip(xi-sec*m,-.6,None); lim=np.maximum(mm,1); over=xs>lim-.45; xs=np.where(over&(r>=RIB+BODY),lim-.45+(xs-lim+.45)*.35,xs)
    U.append(12*(sec+xs/np.where(r>=RIB+BODY,mm,m))); VV.append(v); Z.append(zz); ROW.append(np.full(len(t),r)); COL.append(c); SID.append(sid+c); sid+=n
U,VV,Z,ROW,COL,SID=[np.concatenate(a) for a in(U,VV,Z,ROW,COL,SID)]; NY=len(U); print('stitches',sid,'yarn points',NY)
B=[cr(P,VV,U) for P in G]; Nn=[nor(P,VV,U) for P in G]
o_=(cr(G[1],np.full(8,45.),np.arange(8)*10.5)-G[1][40:50].reshape(-1,3).mean(0));
if (o_*nor(G[1],np.full(8,45.),np.arange(8)*10.5)).sum()<0: sgn=-1.
G_n=lambda i,v,u:sgn*nor(G[i],v,u); Nn=[sgn*n for n in Nn]
Y=[b+n*Z[:,None] for b,n in zip(B,Nn)]

me=[tuple(p) for p in G[1].reshape(-1,3)]; F=[(v*NU+u,v*NU+(u+1)%NU,(v+1)*NU+(u+1)%NU,(v+1)*NU+u) for v in range(NV-1) for u in range(NU)]; tree=BVHTree.FromPolygons(me,F)
dirs=R.normal(size=(36,3)); dirs/=np.linalg.norm(dirs,axis=1)[:,None]; vis=np.zeros((NV,NU,2)); vv,uu=np.meshgrid(np.arange(NV)*1.,np.arange(NU)*1.,indexing='ij'); gn=G_n(1,vv.ravel(),uu.ravel()).reshape(NV,NU,3)
for v in range(NV):
    for u in range(NU):
        for k,s in enumerate((1,-1)):
            n=gn[v,u]*s; o=G[1][v,u]+n*2.2; hit=0; tot=0
            for d in dirs:
                w=d@n
                if w<.1: continue
                tot+=w
                if d[2]<0 and o[2]+d[2]*30<0: continue
                if tree.ray_cast(Vector(o+d*.5),Vector(d),250)[0] is None: hit+=w
            vis[v,u,k]=hit/max(tot,1e-6)
V2=[cr(np.repeat(vis[...,k:k+1],3,2),VV,U)[:,0] for k in(0,1)]; side=sm(-.9,.7,Z*1.0); expo=np.clip(V2[0]*side+V2[1]*(1-side),0,1); print('exposed',(expo>.12).mean())

P=Y[1]; hgt=P[:,2]; tw=(expo>.1)
wear=sm(.25,1.0,noise1(P,.045,3)+.5*noise1(P,.12,4)); ridge=sm(.45,.8,expo)*wear
edge=np.exp(-((VV-FOLD)/1.6)**2)+.8*np.exp(-((VV-0)/1.2)**2); wear=np.clip(ridge+.55*edge*sm(-.4,.6,noise1(P,.05,5)),0,1)
wet=np.clip(sm(17,3,hgt+5*noise1(P,.07,6))+sm(.55,.75,noise1(P,.032,8)),0,1)
f=noise1(P,.035,9)+.25*noise1(P,.16,10); salt=np.exp(-((f-.28)/.10)**2)*sm(-.6,.4,noise1(P,.06,11))+.45*np.exp(-((f+.22)/.05)**2); salt=np.clip(salt*(1-wet*.7)*sm(4,20,hgt),0,1)
fade=np.clip(.5+.35*noise1(P,.022,12)+.5*wear+.15*sm(20,60,hgt),0,1)
rad=1.10*(1+.09*noise1(np.c_[np.arange(NY)*.9,np.zeros(NY),np.zeros(NY)],.05,13))*(1-.24*wear)
ang=np.cumsum(np.r_[0,np.linalg.norm(np.diff(Y[1],axis=0),axis=1)])*2*np.pi/9.5

vv_mask=(expo>.45); cand=np.unique(SID[vv_mask&(Z>.3)&(ROW>=0)]); face=lambda i,s:(Nn[i]*np.where(s>0,1,-1)[:,None])
def outward(i,idx): return Nn[i][idx]*(1 if V2[0][idx]>V2[1][idx] else -1)
front=lambda idx:P[idx,1]<25
pick=[int(np.where(SID==s)[0][K//2]) for s in R.permutation(cand)]; pick=[i for i in pick if front(i)]
snags=pick[:7]
for j,i in enumerate(snags):
    w=np.exp(-((np.arange(NY)-i)/3.6)**2); l=R.uniform(2.2,4.5) if j else 6.5; tz=R.normal(size=3)*.35
    for k in(0,1): dd=outward(k,i)+tz; Y[k]+=w[:,None]*dd*l
    rad*=1-.25*w
polys=[(0,NY)]; pts=[Y[0]],[Y[1]]; nn=[Nn[0]],[Nn[1]]; rr=[rad]; aa=[ang]; mm_=[np.c_[wear,wet,salt,fade]]; spl=[np.zeros(NY)]; ex=[expo]; cnt=NY
def strand(p0,p1,n0,n1,r,m,s,e):
    """render script"""
    global cnt
    n=len(p0); pts[0].append(p0); pts[1].append(p1); nn[0].append(n0); nn[1].append(n1); rr.append(r); aa.append(np.cumsum(np.r_[0,np.linalg.norm(np.diff(p1,axis=0),axis=1)])*2*np.pi/9.5); mm_.append(m); spl.append(s); ex.append(np.full(n,e)); polys.append((cnt,cnt+n)); cnt+=n

t=np.arange(NU*10)/10; v=.02+.22*np.cos(t*2*np.pi); v=np.clip(v-.35,-.5,None); co=[cr(P_,np.zeros(len(t)),t) for P_ in G]; dn=[cr(P_,np.full(len(t),1.),t)-c for P_,c in zip(G,co)]; no=[G_n(i,np.zeros(len(t)),t) for i in(0,1)]
rib0=1.45*np.cos((t-1)*np.pi/2); wv=[co[i]-dn[i]*(.52+.16*np.cos(t*2*np.pi))[:,None]+no[i]*(rib0+1.25*np.sin(t*2*np.pi))[:,None] for i in(0,1)]
strand(wv[0],wv[1],no[0],no[1],np.full(len(t),1.0),np.c_[.5+0*t,.2+0*t,.2+0*t,.6+0*t],0*t,.6)

ends=pick[7:27]; Rm=[(1.0,26),(1.0,15),(.8,11)]+[(.52,R.uniform(6,20)) for _ in range(17)]
for i,(fr,L) in zip(ends,Rm):
    n=max(8,int(L/1.0)); o=[outward(k,i) for k in(0,1)]; T=Y[1][min(i+1,NY-1)]-Y[1][i-1]; T/=np.linalg.norm(T); d=o[1]*.8+T*R.choice([-1,1])*.8+R.normal(size=3)*.3; p=[np.zeros(3)]; cu=R.normal(size=3)*.16
    for s in range(n-1):
        d=d/np.linalg.norm(d); p.append(p[-1]+d*L/(n-1)); d=d+np.cross(cu,d)*1.1+R.normal(size=3)*.10+np.array([0,0,-.055*(1 if fr>.6 else .4)])
    p=np.array(p);
    Q=[Y[k][i]-o[k]*.5+p for k in(0,1)]
    for k in(0,1):
        for s in range(2,n):
            near=tree.find_nearest(Vector(Q[1][s])); dv=np.array(Q[1][s])-np.array(near[0]); l=np.linalg.norm(dv)
            if k==1 and l<3.4: sh=dv/(l+1e-6)*(3.4-l); Q[1][s]+=sh; Q[0][s]+=sh
        Q[k][:,2]=np.maximum(Q[k][:,2],1.2)
    e=np.linspace(0,1,n); m=np.tile([.5,.0,.1,.75],(n,1)); m[:,2]+=.25*(R.random()<.4)
    strand(Q[0],Q[1],np.tile(o[0],(n,1)),np.tile(o[1],(n,1)),1.05*fr*(1-.35*e),m,sm(.55,1,e)*1.1*(1 if fr>.6 else .6),.9)
P0,P1=[np.concatenate(a) for a in pts]; N0,N1=[np.concatenate(a) for a in nn]; rr=np.concatenate(rr); aa=np.concatenate(aa); mm_=np.concatenate(mm_); spl=np.concatenate(spl); ex=np.concatenate(ex); NC=cnt

w=(sm(.03,.30,ex)+.02)*(1-.45*mm_[:,1])*(1-.55*mm_[:,0])*(1+.5*(spl>0)); last=np.array([b-1 for a,b in polys]); w[last]=0
def table(w): c=np.cumsum(w); return np.searchsorted(c,(np.arange(NC)+R.random(NC))/NC*c[-1]).clip(0,NC-1)
tab=R.permutation(table(w))

Lk=[];Lp=[[],[]];Ln=[[],[]];Ls=[];Lm=[]
def loose(kind,i,size,off,jit=0,nrm=None):
    j=R.normal(size=3)*jit
    for k in(0,1):
        o=outward(k,i) if i<NY else N1[i]; Lp[k].append((P0,P1)[k][i]+o*off+j); Ln[k].append(o if nrm is None else nrm)
    Lk.append(kind); Ls.append(size); Lm.append(mm_[i])
def draw(w,n): c=np.cumsum(w[:NY]); return np.searchsorted(c,R.random(n)*c[-1])
E_=expo*(Z*np.where(V2[0]>V2[1],1,-1)>.2)*(expo>.2)
for i in draw(E_*(.1+sm(.1,.8,noise1(P,.06,21)))*(1-wet)*(1+edge),190): loose(1,i,R.choice([.55,.7,.9,1.2,1.7],p=[.3,.3,.2,.14,.06]),1.15+R.random()*.4)
for i in draw(E_*salt**2,3600): loose(2,i,.07*np.exp(abs(R.normal())*.55),1.05,.22)
for i in draw(E_*sm(75,10,hgt)*(.15+sm(.0,.7,noise1(P,.07,22))),150): loose(3,i,min(1.9,.38*np.exp(R.normal()*.62)),1.25)
for i in draw(E_*(1-.6*wet)*(.2+sm(-.2,.6,noise1(P,.05,23))),5200): loose(3,i,R.uniform(.045,.13),1.2+R.exponential(.75),.35)
def nearest(x,zv):
    c=np.where((abs(P[:,0]-x)<3)&(abs(P[:,2]-zv)<3)&(expo>.25)&(E_>0))[0]; return int(c[np.argmin(P[c,1])]) if len(c) else None
for x,h,s in((-38,26,1.0),(31,17,.82),(8,52,.72)):
    i=nearest(x,h)
    if i is None: print('no place for a scale',x,h); continue
    l=len(Lk); loose(4,i,s,1.9); o=sum(Nn[1][j]*(1 if V2[0][j]>V2[1][j] else -1) for j in range(i-27,i+27)); o=o/np.linalg.norm(o)+R.normal(size=3)*.16; o/=np.linalg.norm(o); Ln[0][l]=Ln[1][l]=o
NL=len(Lk); print('loose',NL)
A0=np.concatenate([P0,np.array(Lp[0])])*.001; A1=np.concatenate([P1,np.array(Lp[1])])*.001; g=2.**-17
def quant(a,s): return np.round(a/s)*s
base=np.percentile(A1[:NC,2],.15); A0[:,2]-=base; A1[:,2]-=base

def attr(m,n,t,a):
    x=m.attributes.new(n,t,'POINT'); key={'FLOAT':'value','INT':'value','INT8':'value','FLOAT_VECTOR':'vector','BYTE_COLOR':'color'}[t]; x.data.foreach_set(key,np.ascontiguousarray(a).ravel())
m=D.meshes.new('HERO_knit_hat_yarn'); E=np.concatenate([np.c_[np.arange(a,b-1),np.arange(a+1,b)] for a,b in polys])
m.vertices.add(NC+NL); m.edges.add(len(E)); m.vertices.foreach_set('co',quant(A0,g).astype('f').ravel()); m.edges.foreach_set('vertices',E.astype('i').ravel()); m.update()
pad=lambda a,b:np.concatenate([a,np.asarray(b)])
attr(m,'n0','FLOAT_VECTOR',quant(pad(N0,Ln[0]),1/256).astype('f')); attr(m,'n1','FLOAT_VECTOR',quant(pad(N1,Ln[1]),1/256).astype('f'))
attr(m,'size','FLOAT',quant(pad(rr*.001,np.array(Ls)*.001),2.**-22).astype('f')); attr(m,'ang','FLOAT',quant(pad(aa,R.random(NL)*6.28),1/128).astype('f')); attr(m,'splay','FLOAT',quant(pad(spl,np.zeros(NL)),1/64).astype('f'))
attr(m,'tab','INT',pad(tab,np.zeros(NL)).astype('i')); attr(m,'kind','INT',pad(np.zeros(NC),Lk).astype('i')); attr(m,'mask','BYTE_COLOR',np.clip(pad(mm_,Lm),0,1).astype('f'))
o=D.objects.new('HERO_knit_hat_yarn',m); col=D.collections.new('HERO_knit_hat'); bpy.context.scene.collection.children.link(col); col.objects.link(o)
o.shape_key_add(name='Basis'); sk=o.shape_key_add(name='Settle'); sk.data.foreach_set('co',quant(A1,g).astype('f').ravel()); sk.value=1.0; m.shape_keys.name='KNIT_HAT_SETTLE'
exec(open(HERE+'/knit_hat_src/nodes.py',encoding='utf-8').read())
exec(open(HERE+'/knit_hat_src/lod.py',encoding='utf-8').read())
if not os.environ.get('HAT_NOSAVE'):
    D.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('HAT_OUT',HERE+'/knit_hat.blend'),compress=True); print('SAVED',os.path.getsize(bpy.data.filepath)/1e6,'MB')
