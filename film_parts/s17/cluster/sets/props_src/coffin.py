"""render script"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
HERE=os.path.dirname(os.path.abspath(__file__)); TX=os.environ.get('COFFIN_TX','/tmp/claude-0/s/585939827411/scratchpad/coffin2/t/'); VAR=(sys.argv[sys.argv.index('--')+1:] or ['set'])[0] if '--' in sys.argv else 'set'; HERO=VAR!='set'; LOD=VAR=='lod'; SUF='_LOD' if LOD else ''; Q_=4.4 if LOD else 1.; TX0=TX; TX=TX+'k1/' if LOD else TX; OUT=dict(set=os.path.join(HERE,'../coffin_s20.blend'),hero=os.path.join(HERE,'../../hero/shouban.blend'),lod=TX0+'lod.blend')[VAR]; HX,HZ=.78,.75
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def coll(n,p): c=bpy.data.collections.new(n+SUF); p.children.link(c); return c
TOP=coll('HERO_shouban' if HERO else '寿板2',sc.collection); CB,CL,CS=coll('寿板_棺身',TOP),coll('寿板_棺盖',TOP),coll('寿板_矮板凳',TOP)
ROOT=bpy.data.objects.new('寿板_根'+SUF,None); ROOT.empty_display_size=.3; TOP.objects.link(ROOT)
exec(open(os.path.join(HERE,'coffin_mat.py')).read())
class Noise:
    """render script"""
    def __init__(s,seed): s.t=np.random.default_rng(seed).uniform(-1,1,(32,32,32)).astype('f4')
    def __call__(s,P,f):
        q=P*np.asarray(f)+100; i=np.floor(q).astype(int); t=q-i; t=t*t*(3-2*t); o=0
        for a in(0,1):
            for b in(0,1):
                for c in(0,1): o=o+s.t[(i[...,0]+a)%32,(i[...,1]+b)%32,(i[...,2]+c)%32]*np.where(a,t[...,0],1-t[...,0])*np.where(b,t[...,1],1-t[...,1])*np.where(c,t[...,2],1-t[...,2])
        return o
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def taper(x,z,y):
    t=(y+1.1)/2.2; s=abs(2*t-1); X=x*(1-(1-HX)*t); Z=z*(1-(1-HZ)*t)+np.clip((z-.72)/.23,0,1)**1.5*(.056*s**2.6-.013)+np.clip(1-z/.12,0,1)*.034*np.clip((s-.45)/.55,0,1)**2
    return X,Z
def cr(P,n=24):
    """render script"""
    P=[np.array(p,float) for p in P]; Q=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-1]])
def profile(pieces):
    """render script"""
    R=[]
    for i,(P,step,tag,r) in enumerate(pieces):
        P=np.array(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; a,b=pieces[i-1][3],d[-1]-r; s=np.linspace(a,b,max(1,int(round((b-a)/step/Q_)))+1); R.append((np.stack([np.interp(s,d,P[:,j]) for j in(0,1)],1),tag,P[-1]))
    pts,tg=[],[]
    for i,(Q,tag,c) in enumerate(R):
        nx=R[(i+1)%len(R)]; pts+=list(Q); tg+=[tag]*len(Q)
        for t in (.2,.4,.6,.8): pts.append((1-t)**2*Q[-1]+2*t*(1-t)*c+t*t*nx[0][0]); tg.append(tag if t<.5 else nx[1])
    return np.array(pts),np.array(tg)
def tang(P): t=np.roll(P,-1,0)-np.roll(P,1,0); return t/(np.linalg.norm(t,axis=1)[:,None]+1e-9)
def inset(P,d): t=tang(P); return P+np.stack([-t[:,1],t[:,0]],1)*d
SIDE=[(cr([(.352,.181),(.408,.214),(.446,.300),(.4625,.430),(.455,.555),(.430,.650),(.402,.7005)]),.0085,1,.0032),
      ([(.402,.7005),(.292,.7005)],.012,2,.003),([(.292,.7005),(.292,.181)],.016,2,.003),([(.292,.181),(.352,.181)],.02,2,.003)]
LIDP=[([(.405,.7032),(.411,.686),(.4365,.6885)],.006,1,.0030),(cr([(.4365,.6885),(.4325,.735),(.405,.800),(.345,.860),(.250,.9085),(.13,.940),(0,.9505),(-.13,.940),(-.250,.9085),(-.345,.860),(-.405,.800),(-.4325,.735),(-.4365,.6885)]),.0085,1,.0030),
      ([(-.4365,.6885),(-.411,.686),(-.405,.7032)],.006,1,.003),([(-.405,.7032),(-.288,.7032)],.012,2,.004),(cr([(-.288,.7032),(-.255,.745),(-.18,.785),(-.09,.803),(0,.808),(.09,.803),(.18,.785),(.255,.745),(.288,.7032)]),.016,2,.004),([(.288,.7032),(.405,.7032)],.012,2,.003)]
BR=[(.262,0),(.362,0)],[(.362,0),(.372,.012)],cr([(.372,.012),(.384,.050),(.386,.100),(.374,.150),(.350,.180)]),[(.350,.180),(.302,.180)],[(.302,.180),(.300,.200)]
mir=lambda P:[(-x,z) for x,z in list(P)[::-1]]
BOT=[([(-.262,0),(-.24,0)],.006,3,.004),([(-.24,0),(.24,0)],.02,3,.004),([(.24,0),(.262,0)],.006,3,.004),(BR[0],.02,3,.003),(BR[1],.004,1,.003),(BR[2],.0085,1,.0032),(BR[3],.02,2,.0015),(BR[4],.02,2,.0015),([(.300,.200),(-.300,.200)],.0060,2,.0015),
     (mir(BR[4]),.02,2,.0015),(mir(BR[3]),.02,2,.0032),(mir(BR[2]),.0085,1,.003),(mir(BR[1]),.004,1,.003),(mir(BR[0]),.02,3,.004)]
N1,N2,N3=Noise(1),Noise(2),Noise(3); HF=np.load(TX0+'h_floor.npy')
def facets(v,y,seed,w=.043):
    """render script"""
    k=v/w+.35*np.sin(y*1.7+v*9+seed)+.2*np.sin(y*5.1+seed*2); f=k-np.floor(k); return -.00045*4*f*(1-f)
AT=(2.2,4.3); ROWS=dict(R=0.,L=.68,D=1.36,br=2.50,bl=2.76)
def mesh(name,V,F,mi,ua,uw,mats,c,sharp=38):
    me=bpy.data.meshes.new(name+SUF); me.from_pydata(V.tolist(),[],F); me.update(); o=bpy.data.objects.new(name+SUF,me); c.objects.link(o); o.parent=ROOT
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(mi,'i')); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); li=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',li)
    for nm,u in(('UVMap',ua),('木',uw)): l=me.uv_layers.new(name=nm); l.data.foreach_set('uv',(u[li] if len(u)==len(V) else u).astype('f').ravel())
    me.uv_layers.active_index=0; me.set_sharp_from_angle(angle=math.radians(sharp)); return o
def slab(prof,tg,y0,y1,rk0,rk1,key,ends,ys=None,wood=(0,0),flip=1,floor=False,seed=0):
    """render script"""
    n=len(prof); r=.0032; k=[(r*(1-math.sin(a)),r*(1-math.cos(a))) for a in np.linspace(0,math.pi/2,4)]
    ys=np.linspace(y0+r,y1-r,int((y1-y0)/.0135/Q_)) if ys is None else ys; ys=ys[(ys>y0+r*1.5)&(ys<y1-r*1.5)]; st=[(y0+d,i) for i,d in k]+[(y,0) for y in ys]+[(y1-d,i) for i,d in k[::-1]]
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]; g=d-d[np.where(tg==1)[0][0]]; t=tang(prof); nr=np.stack([t[:,1],-t[:,0]],1); out,inn=tg==1,tg==2
    if out[-1]: g=np.where(np.arange(n)>=n-2,g-d[-1],g)
    V=[];UA=[];UW=[]; ax=np.abs(prof[:,0]); top=inn&(prof[:,1]>.1985)&(ax<.2985); hollow=(tg==3)&(ax<.26); rowv=np.full(n,ROWS[key]) if not floor else np.where(prof[:,0]>0,ROWS['br'],ROWS['bl'])
    if floor: g=np.where(prof[:,0]>0,d-d[out&(prof[:,0]>0)].min(),d[out&(prof[:,0]<0)].max()-d)
    if floor: nr[top]=(0,1)
    flat=inn&(np.abs(prof[:,1]-.7018)<.0035)
    for y,ins in st:
        P=inset(prof,ins) if ins else prof; sx=-1 if flip<0 else 1; P3=np.stack([P[:,0]*sx,np.full(n,y),P[:,1]],1); f=np.zeros(n)
        f[out]=(N1(P3,(2.6,1.5,2.6))*.0030+N2(P3,(6.5,3.1,6.5))*.0011+facets(g,y,seed))[out]; f[inn]=(N3(P3,(4,2,4))*.0012+N2(P3,(17,5,17))*.0007)[inn]; f[flat]=0
        if floor:
            u=int(np.clip((y+1.1)/2.2*1100,0,1099)); vv=np.clip((P3[:,0]+.32)/.64*320,0,319).astype(int); f[top]=(HF[vv,u]*.0062+(P[:,0]/.3)**2*.0035-.001+N3(P3,(3,1.2,3))*.0016)[top]
        P=P+nr*f[:,None]; x,z=P[:,0],P[:,1]
        if floor: z=z+np.where(hollow,ss(y,-1.0,-.88)*(1-ss(y,.86,.98))*.118*(1-ss(ax,.228,.262)),0)
        if key=='D': z=np.where(inn&(prof[:,1]>.7035),.7032+(z-.7032)*(1-ss(abs(y+.004),.850,.893)),z)
        if flip<0: x=-x
        X,Z=taper(x,z,y); f0,f1=np.clip(1-(y-y0)/.35,0,1)**2,np.clip(1-(y1-y)/.35,0,1)**2; V.append(np.stack([X,y+(Z-.5)*(-rk0*f0+rk1*f1),Z],1))
        UA.append(np.stack([np.full(n,(y+1.1)/2.2),(rowv+.008+np.clip(g,-.004,1.1))/AT[1]],1)); UW.append(np.stack([np.full(n,(y+1.1)/2.2+wood[0]),((P[:,0]+.32)/.64 if floor else d/.64+wood[1])],1))
    V=np.concatenate(V); UA=np.concatenate(UA); UW=np.concatenate(UW); F=[];mi=[];m=len(st); fl=flip<0; tq=np.where(tg==1,0,np.where(tg==3,2,1))
    for i in range(m-1):
        for j in range(n):
            q=(j+1)%n; a=(i*n+j,i*n+q,(i+1)*n+q,(i+1)*n+j); F.append(a if fl else a[::-1]); mi.append(int(min(tq[j],tq[q])))
    LA=[UA[list(f)] for f in F]; LW=[UW[list(f)] for f in F]
    for e,b0,(ax_,az) in((0,0,ends[0]),(1,(m-1)*n,ends[1])):
        P=V[b0:b0+n]; ux=(P[:,0]-P[:,0].min()+ax_)/2.2; uz=(P[:,2]-P[:,2].min()+az+.008)/AT[1]
        for t3 in tessellate_polygon([[Vector((p[0],p[2],0)) for p in P]]):
            a,b,c=[P[q] for q in t3]; ny=np.cross(b-a,c-a)[1]; t3=list(t3) if (ny<0)==(e==0) else list(t3)[::-1]; F.append(tuple(b0+q for q in t3)); mi.append(0); LA.append(np.stack([ux[t3],uz[t3]],1)); LW.append(np.stack([P[t3,0]/2.2+.3,P[t3,2]/.64],1))
    return V,F,mi,np.concatenate(LA),np.concatenate(LW)
M=dict(L=lacquer('大漆_朱红'),S=lacquer('大漆_朱红_寿字',True),W=cedar('杉木_里子','side',True),F=cedar('杉木_底板','floor',False),U=under())
sp,st_=profile(SIDE); lp,lt=profile(LIDP); bp,bt=profile(BOT); print('profile points',len(sp),len(lp),len(bp))
mesh('寿板_右帮',*slab(sp,st_,-1.045,1.055,.10,.06,'R',((0,3.02),(.48,3.02)),seed=1),[M['L'],M['W']],CB)
mesh('寿板_左帮',*slab(sp,st_,-1.045,1.055,.10,.06,'L',((.24,3.02),(.72,3.02)),wood=(.43,.5),flip=-1,seed=4),[M['L'],M['W']],CB)
lid=mesh('寿板_盖',*slab(lp,lt,-1.082,1.088,.075,.05,'D',((.98,3.02),(1.34,4.02)),wood=(.21,.13),seed=6),[M['L'],M['W']],CL)
d=np.array([0,2.2,.70*(HZ-1)]); d/=np.linalg.norm(d); lid['推开方向']=[float(q) for q in d]
mesh('寿板_底',*slab(bp,bt,-1.062,1.066,.05,.05,'br',((1.34,3.60),(1.34,3.82)),ys=np.linspace(-1.05,1.05,int(360/Q_)),floor=True,seed=2),[M['L'],M['F'],M['U']],CB)
def board(name,y,th,sgn,at,mats,x1=.2985,z0=.1905,z1=.7005,dome=.0,rk=0.,wood=(0,0)):
    """render script"""
    t=(y+1.1)/2.2; hw=x1*(1-(1-HX)*t); kz=1-(1-HZ)*t; za,zb=z0*kz,z1*kz; r=.0035; gx=np.r_[-hw,-hw+r*.3,-hw+r,np.linspace(-hw+r*2.5,hw-r*2.5,int(44/Q_**.6)),hw-r,hw-r*.3,hw]; gz=np.r_[za,za+r*.3,za+r,np.linspace(za+r*2.5,zb-r*2.5,int(36/Q_**.6)),zb-r,zb-r*.3,zb]
    X,Z=np.meshgrid(gx,gz); e=np.minimum.reduce([X+hw,hw-X,Z-za,zb-Z]); rd=np.where(e<r,r-np.sqrt(np.clip(r*r-(r-e)**2,0,None)),0); q=np.clip(1-((X/hw)**4+((Z-(za+zb)/2)/((zb-za)/2))**4),0,1)
    P3=np.stack([X,np.full_like(X,y*3),Z],-1); dy=dome*ss(e,.012,.075)*(.35+.65*q)+N1(P3,(3.1,1,3.1))*.0022+N2(P3,(8,1,8))*.0008-rd; m,n=X.shape; V=np.stack([X,y+sgn*dy+(Z-.5)*rk,Z],-1).reshape(-1,3); F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(m-1) for j in range(n-1)]; F=F if sgn<0 else [f[::-1] for f in F]
    rim=list(range(n))+[i*n+n-1 for i in range(1,m)]+[(m-1)*n+j for j in range(n-2,-1,-1)]+[i*n for i in range(m-2,0,-1)]; k=len(V); B=V[rim].copy(); B[:,1]=y-sgn*th+(B[:,2]-.5)*rk; V=np.vstack([V,B]); L=len(rim); E=[(rim[j],k+j,k+(j+1)%L,rim[(j+1)%L]) for j in range(L)]+[tuple(range(k,k+L))[::-1]]; F+=E if sgn<0 else [f[::-1] for f in E]
    uv=np.stack([(V[:,0]*-sgn+hw+at[0])/2.2,(V[:,2]-za+at[1]+.015)/AT[1]],1); uw=np.stack([V[:,0]/2.2+wood[0],V[:,2]/.64+wood[1]],1); return mesh(name,V,F,([0]*((m-1)*(n-1))+[1]*(L+1)) if len(mats)>1 else [0]*len(F),uv,uw,mats,CB)
hd=board('寿板_前挡_寿字',-1.012,.034,-1,(0,3.60),[M['S'],M['W']],dome=.0075,rk=-.075,wood=(.1,.1)); board('寿板_后挡',1.022,.034,1,(.72,3.60),[M['L'],M['W']],dome=.007,rk=.045,wood=(.6,.2))
board('寿板_前挡_里',-.945,.030,1,(0,3.60),[M['W']],wood=(.3,.62),rk=-.02); board('寿板_后挡_里',.955,.030,-1,(0,3.60),[M['W']],wood=(.7,.3),rk=.02)
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
def gold():
    """render script"""
    Z0=.4492; W=.40; J=np.load(TX0+'gold_outline.npz'); inside=np.load(TX0+'gold_inside.npy'); st=.0026*Q_; V2=[];E=[]; at=lambda x,y:inside[int(np.clip(y,0,1)*1023),int(np.clip(x,0,1)*1023)]
    for k_ in J.files:
        P=J[k_][::4] if LOD else J[k_]; k=len(V2); V2+=[tuple(p) for p in P]; E+=[(k+i,k+(i+1)%len(P)) for i in range(len(P))]
    for i,y in enumerate(np.arange(0,1,st/W)): V2+=[(x,y) for x in np.arange(0,1,st/W)+(i%2)*st/W/2 if at(x,y)>1.6*min(Q_,2)]
    v,_,f,_,_,_=delaunay_2d_cdt([Vector(p) for p in V2],E,[],0,1e-7); v=np.array([p[:] for p in v]); keep=[list(t) for t in f if at(*v[list(t)].mean(0))>0]
    T=BVHTree.FromPolygons([q.co[:] for q in hd.data.vertices],[tuple(q.vertices) for q in hd.data.polygons]); X=(v[:,0]-.5)*W; ZZ=Z0+(.5-v[:,1])*W; Y=np.array([(T.ray_cast(Vector((x,-2,z)),Vector((0,1,0)))[0] or Vector((0,0,0))).y for x,z in zip(X,ZZ)])
    cn={}
    for t in keep:
        for i in range(3): e=tuple(sorted((t[i],t[(i+1)%3]))); cn[e]=cn.get(e,0)+1
    rim=[e for e,c in cn.items() if c==1]; on=np.zeros(len(v),bool); on[[i for e in rim for i in e]]=True; n=len(v); A=np.stack([X,Y-np.where(on,.00022,.00042),ZZ],1); B=np.stack([X,Y+.0006,ZZ],1)
    F=[tuple(t if np.cross(A[t[1]]-A[t[0]],A[t[2]]-A[t[0]])[1]<0 else t[::-1]) for t in keep]; S_={(t[i],t[(i+1)%3]) for t in F for i in range(3)}
    for a_,b_ in rim: a_,b_=(a_,b_) if (a_,b_) in S_ else (b_,a_); F.append((b_,a_,n+a_,n+b_))
    V=np.vstack([A,B]); idx=sorted({i for f_ in F for i in f_}); m=np.full(2*n,-1); m[idx]=np.arange(len(idx)); uv=np.vstack([v,v])[idx]; uv=np.stack([uv[:,0],1-uv[:,1]],1); return mesh('寿板_金寿',V[idx],[tuple(int(m[i]) for i in f_) for f_ in F],[0]*len(F),uv,uv,[goldleaf('金箔_寿')],CB,60)
gold()
def boxes(name,B,c,mats,bev=.002,uvs=1.):
    V=[];F=[]
    for b in B: k=len(V); V+=[tuple(p) for p in b]; F+=[tuple(k+i for i in f) for f in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    me=bpy.data.meshes.new(name+SUF); me.from_pydata(V,[],F); me.update(); o=bpy.data.objects.new(name+SUF,me); c.objects.link(o); o.parent=ROOT; [me.materials.append(m) for m in mats]
    b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces[:])
    if bev: bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=2,affect='EDGES',profile=.6)
    ul=b.loops.layers.uv.new('木')
    for f in b.faces:
        n=f.normal; f.smooth=False
        for q in f.loops: p=q.vert.co; w=(p.y,p.x) if c is not CS and abs(n.z)>.6 else ((p.x,p.y) if abs(n.z)>.6 else ((p.z,p.y) if abs(n.x)>.6 else (p.x,p.z))); q[ul].uv=(w[0]/2.2*uvs+.3,w[1]/.64*uvs+.2)
    b.to_mesh(me); b.free(); return o
def bx(x0,x1,y0,y1,z0,z1): return [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
T_=[]
for s_ in(-1,1):
    for i in range(6): y=-.80+i*.32; x,z=taper(np.array(.326*s_),np.array(.175),y); T_.append(bx(x-.011,x+.011,y-.032,y+.032,float(z)-.01,float(z)+.062))
boxes('寿板_榫',T_,CB,[M['W']],.0015)
OLD=cedar('旧板凳木','side',False,old=True)
def bench(name,seed,L=.92,W=.17,HH=.36):
    B=[bx(-L/2,L/2,-W/2,W/2,HH-.046,HH)]
    for sx in(-1,1):
        for sy in(-1,1):
            p=np.array([sx*(L/2-.045),sy*(W/2+.030),0]); q=np.array([sx*(L/2-.115),sy*(W/2-.045),HH-.04]); K=((-1,-1),(1,-1),(1,1),(-1,1)); B.append([tuple(p+[i*.024,j*.019,0]) for i,j in K]+[tuple(q+[i*.024,j*.019,0]) for i,j in K])
        x=sx*(L/2-.075); B.append(bx(x-.013,x+.013,-W/2-.002,W/2+.002,.125,.165))
    B.append(bx(-L/2+.06,L/2-.06,-.012,.012,.135,.160)); o=boxes(name,B,CS,[OLD],.0035,1.7); me=o.data
    b=bmesh.new(); b.from_mesh(me); bmesh.ops.subdivide_edges(b,edges=[e for e in b.edges if e.calc_length()>.05],cuts=2 if LOD else 6,use_grid_fill=True); b.to_mesh(me); b.free(); co=np.array([v.co[:] for v in me.vertices]); q=N1(co+seed,(5,5,5))*.0028+N2(co+seed,(16,16,16))*.0011; up=co[:,2]>HH-.004; co[:,2]-=np.where(up,np.abs(q)*.5,0); co[:,1]+=q; me.vertices.foreach_set('co',co.astype('f').ravel()); return o
for i,y in enumerate((-.62,.60)): b=bench(f'寿板_矮板凳{i+1}',5+i); b.location=(.01*(-1)**i,y,-.36); b.rotation_euler[2]=.03*(-1)**i
if HERO:
    CP=coll('寿板_抬杠',TOP); exec(open(os.path.join(HERE,'coffin_poles.py')).read())
    R180=np.array([-1.,-1.,1.])
    for o in TOP.all_objects:
        if o.type=='MESH': co=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',co); o.data.vertices.foreach_set('co',(co.reshape(-1,3)*R180).astype('f').ravel()); o.data.update()
        o.location=[-o.location[0],-o.location[1],o.location[2]]
    lid['推开方向']=[-lid['推开方向'][0],-lid['推开方向'][1],lid['推开方向'][2]]
bpy.context.view_layer.update(); tot=0
for o in TOP.all_objects:
    if o.type=='MESH': n=sum(len(p.vertices)-2 for p in o.data.polygons); tot+=n; P=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices]); vol=0; print(o.name,n,P.min(0).round(3),P.max(0).round(3))
def vol(o): b=bmesh.new(); b.from_mesh(o.data); v=b.calc_volume(signed=True); b.free(); return round(v,4)
print('tris',tot,'signed volumes',{o.name:vol(o) for o in CB.objects if o.type=='MESH'},vol(lid)); os.makedirs(os.path.dirname(OUT),exist_ok=True)
if VAR=='hero':
    with bpy.data.libraries.load(TX0+'lod.blend',link=False) as (x_,y_): y_.collections=['HERO_shouban_LOD']
    sc.collection.children.link(y_.collections[0]); bpy.context.view_layer.layer_collection.children['HERO_shouban_LOD'].exclude=True
bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True); print('MB',os.path.getsize(OUT)/1e6)
