"""render script"""
import bpy, math, os, json, random
import numpy as np
from mathutils import Vector, Matrix, Euler
_L=os.path.dirname(os.path.abspath(__file__)); BLEND=os.path.join(os.path.dirname(_L),'sets','s02_tapes.blend'); D=bpy.data; pi=math.pi; mm=.001
MATS=('tp_label','tp_photo','tp_paper','tp_card','tp_plastic','tp_clear','tp_metal','tp_ply','tp_string','tp_cello','tp_greased')
_LAY=None
def layout():
    global _LAY
    if _LAY is None: _LAY=json.load(open(os.path.join(_L,'s02_tapes.json')))
    return _LAY
def _mats():
    miss=[n for n in MATS if n not in D.materials]
    if miss:
        with D.libraries.load(BLEND,link=False) as(a,b): b.materials=[n for n in miss if n in a.materials]
    return [D.materials[n] for n in MATS]
def _link(o,col='S02_TAPES'):
    c=D.collections.get(col)
    if not c: c=D.collections.new(col); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o
def _empty(name,loc,rot,parent):
    e=_link(D.objects.new(name,None)); e.empty_display_size=.03; e.location=loc; e.rotation_euler=rot
    if parent: e.parent=parent; e.matrix_parent_inverse=Matrix()
    return e

FR=np.array(((1,0,0),(0,0,-1),(0,1,0)),float)
def RY(a): c,s=math.cos(a),math.sin(a); return np.array(((c,0,s),(0,1,0),(-s,0,c)))
def RZ(a): c,s=math.cos(a),math.sin(a); return np.array(((c,-s,0),(s,c,0),(0,0,1)))
def RX(a): c,s=math.cos(a),math.sin(a); return np.array(((1,0,0),(0,c,-s),(0,s,c)))
class B:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.uv=[];s.c=[];s.e=[];s.n=0
    def add(s,v,f,mat,tint=(1,1,1),edge=None,uv=None,R=None,t=(0,0,0),fn=None):
        v=np.asarray(v,float);
        if fn is not None: v=fn(v)
        if R is not None: v=v@np.asarray(R).T
        v=v+np.asarray(t,float); k=len(v); s.v.append(v); s.f+=[tuple(i+s.n for i in q) for q in f]; s.m+=[MATS.index(mat)]*len(f)
        s.c.append(np.tile(np.array(tint,float),(k,1)) if np.ndim(tint)==1 else np.asarray(tint)); s.e.append(np.zeros(k) if edge is None else np.asarray(edge,float)); s.uv.append(np.zeros((k,2)) if uv is None else np.asarray(uv,float)); s.n+=k; return s
    def done(s,name,parent,loc=(0,0,0),rot=(0,0,0),**props):
        me=D.meshes.new(name); V=np.vstack(s.v)*mm; me.from_pydata(V.tolist(),[],s.f); used=sorted(set(s.m)); M=_mats()
        for u in used: me.materials.append(M[u])
        me.polygons.foreach_set('material_index',[used.index(m) for m in s.m]); me.polygons.foreach_set('use_smooth',[True]*len(s.f))
        l=me.uv_layers.new(name='UV'); idx=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.vstack(s.uv)[idx].astype('float32').ravel())
        a=me.color_attributes.new('tp_c','FLOAT_COLOR','POINT'); C=np.hstack([np.vstack(s.c),np.ones((s.n,1))]); a.data.foreach_set('color',C.astype('float32').ravel()); a=me.attributes.new('tp_e','FLOAT','POINT'); a.data.foreach_set('value',np.concatenate(s.e).astype('float32'))
        me.set_sharp_from_angle(angle=math.radians(50)); me.update(); o=_link(D.objects.new(name,me)); o.parent=parent; o.matrix_parent_inverse=Matrix(); o.location=loc; o.rotation_euler=rot
        for k,v in props.items(): o[k]=v
        return o
def _axis(L,r,ring,n,extra=()):
    h=L/2; a=[-h,-h+r*(1-math.tan(pi/8)),-h+r]; a+=([-h+r+ring] if h>r+ring*1.3 else []); q=h-r-ring
    if n>1 and q>0: a+=list(np.linspace(-q,q,n+1)[1:-1])
    a=a+[-x for x in a if x<-1e-9]+[x for x in extra if abs(x)<h-r]; a=sorted(a); o=[a[0]]
    for x in a[1:]:
        if x-o[-1]>1e-4: o.append(x)
    return np.array(o)
def rbox(w,d,h,r=.6,ring=1.5,n=(1,1,1),ex=((),(),()),open_=()):
    """render script"""
    A=[_axis(L,min(r,L*.45),ring,k,e) for L,k,e in zip((w,d,h),n,ex)]; r_=[min(r,L*.45) for L in(w,d,h)]; rr=min(r_); half=np.array((w,d,h))/2; V=[];F=[];n0=0
    for ax in range(3):
        u,v=(ax+1)%3,(ax+2)%3
        for sg in(-1,1):
            if (ax,sg) in open_: continue
            U,W_=np.meshgrid(A[u],A[v],indexing='ij'); P=np.zeros((*U.shape,3)); P[...,ax]=sg*half[ax]; P[...,u]=U; P[...,v]=W_; a,b=U.shape; V.append(P.reshape(-1,3))
            i=(np.arange(a-1)[:,None]*b+np.arange(b-1)[None]).ravel()+n0; q=np.stack([i,i+b,i+b+1,i+1],1); F.append(q if sg>0 else q[:,::-1]); n0+=a*b
    V=np.vstack(V); F=np.vstack(F); key=np.round(V*1e4).astype(np.int64); _,ix,iv=np.unique(key,axis=0,return_index=True,return_inverse=True); V=V[ix]; F=iv.ravel()[F]
    q=np.clip(V,-(half-rr),half-rr); dd=V-q; ln=np.linalg.norm(dd,axis=1,keepdims=True); V=q+dd/np.maximum(ln,1e-9)*rr; e=((np.abs(dd)>1e-6).sum(1)>1).astype(float); V[:,2]+=h/2; return V,F.tolist(),e
def tile(name,s,t):
    i=layout()[name]['u']-1001; return np.stack([i%10+.004+.992*s,i//10+.004+.992*t],1)
def sheet(w,h,z=None,nx=8,ny=4,th=.15,tl=None,jag=None):
    """render script"""
    s,t=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1),indexing='ij'); s,t=s.ravel(),t.ravel(); x,y=(s-.5)*w,(t-.5)*h
    if jag is not None: x=x+jag(s,t)
    zz=np.zeros_like(x) if z is None else z(x,y); a=np.stack([x,y,zz+th],1); b=np.stack([x,y,zz],1); n=len(a); I=lambda i,j:i*(ny+1)+j; F=[(I(i,j),I(i+1,j),I(i+1,j+1),I(i,j+1)) for i in range(nx) for j in range(ny)]; bk=[tuple(n+k for k in q[::-1]) for q in F]
    loop=[I(i,0) for i in range(nx)]+[I(nx,j) for j in range(ny)]+[I(i,ny) for i in range(nx,0,-1)]+[I(0,j) for j in range(ny,0,-1)]; rim=[(p,p+n,q+n,q) for p,q in zip(loop,loop[1:]+loop[:1])]
    uv=np.tile(tile(tl,s,t) if tl else np.stack([s,t],1),(2,1)); return np.vstack([a,b]),F,rim+bk,uv
def paste(b,tl,w,h,R=None,t=(0,0,0),z=None,nx=10,ny=4,th=.15,mat='tp_label',back=(.72,.66,.54),matte=0.,jag=None,fn=None):
    """render script"""
    v,f,g,uv=sheet(w,h,z,nx,ny,th,tl,jag); v=v@FR.T; b.add(v,f,mat,(1,1,1),np.full(len(v),matte),uv,R,t,fn); b.add(v,g,'tp_paper',back,None,None,R,t,fn)
def cello(b,l,w,R=None,t=(0,0,0),z=None,r=None,mat='tp_cello',fn=None,tint=(.80,.60,.28)):
    k=r.random() if r else .3; j=lambda s,q:np.where(s<.01,np.abs(((q*7+k*5)%1)-.5)*1.2,0)-np.where(s>.99,np.abs(((q*6+k*9)%1)-.5)*1.4,0); v,f,g,uv=sheet(l,w,z,12,4,.06,None,j); b.add(v@FR.T,f+g,mat,tint,None,uv,R,t,fn)
def lathe(b,prof,mat,tint,R=None,t=(0,0,0),seg=18,edge=None):
    a=np.arange(seg)*2*pi/seg; V=[(r*math.cos(x),r*math.sin(x),z) for r,z in prof for x in a]; F=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(len(prof)-1) for j in range(seg)]
    F+=[tuple(range(seg))[::-1],tuple((len(prof)-1)*seg+j for j in range(seg))]; b.add(V,F,mat,tint,None if edge is None else np.repeat(edge,seg),None,R,t)
def twine(b,P,r=.8,tint=(.78,.72,.60),pitch=None,seg=5,ply=2,mat='tp_string',fuzz=0,rng=None):
    """render script"""
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; pitch=pitch or r*5.5; N=max(8,int(d[-1]/pitch*8)); s=np.linspace(0,d[-1],N); C=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1)
    for _ in range(2): C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
    T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.zeros_like(T); q=np.array((0,0,1.)) if abs(T[0,2])<.8 else np.array((1.,0,0))
    for i in range(N): q=q-T[i]*(q@T[i]); q/=np.linalg.norm(q)+1e-9; u[i]=q
    w=np.cross(T,u); ph=s/pitch*2*pi; a=np.arange(seg)*2*pi/seg
    for k in range(ply):
        p=ph+2*pi*k/ply; c=C+(u*np.cos(p)[:,None]+w*np.sin(p)[:,None])*r*.5; V=c[:,None]+(u[:,None]*np.cos(a)[None,:,None]+w[:,None]*np.sin(a)[None,:,None])*r*.58
        F=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(N-1) for j in range(seg)]+[tuple(range(seg))[::-1],tuple((N-1)*seg+j for j in range(seg))]; b.add(V.reshape(-1,3),F,mat,tint)
    if fuzz and rng:
        for _ in range(int(d[-1]*fuzz)):
            i=rng.randrange(1,N-1); g=np.array([rng.gauss(0,1) for _ in range(3)]); g/=np.linalg.norm(g); l=rng.uniform(1.2,3.0)*r; e=np.cross(g,T[i])*r*.05; o=C[i]+g*r*.7; k=o+g*l+T[i]*l*rng.uniform(-1,1); b.add([o-e,o+e,k+e*.4,k-e*.4],[(0,1,2,3)],mat,tint)

BLACK=(.022,.021,.022)
_USED=set()
def pick(kind,y,r):
    """render script"""
    c=[(k,v['y']) for k,v in layout().items() if k.startswith(kind+':')]; free=[q for q in c if q[0] not in _USED] or c; k,yy=min(free,key=lambda q:abs(q[1]-y)*1.0+r.random()*.9); _USED.add(k); return k,yy
def _lift(w,h,r,k=1.0):
    """render script"""
    c=[(sx,sy,(r.random()**3)*3.0*k) for sx in(-1,1) for sy in(-1,1)]; bow=r.uniform(.0,.10)
    def z(x,y):
        u,v=2*x/w,2*y/h; o=bow*(1-v*v)*(.5+.5*np.sin(x*.21+bow*90))
        for sx,sy,a in c: o=o+a*np.clip((sx*x-w/2+14)/14+sy*y/h-.35,0,1.4)**2
        return o
    return z
def vhs(b,r,tl,y,sleeve=None):
    """render script"""
    w,d,h=188,103,25; dy=0
    if sleeve is not None:
        g=[(.05,.05,.055),(.70,.68,.63),(.33,.045,.045)][sleeve]; W,DD,H=191.5,105.5,27.6; c=[r.random()**2*3.0 for _ in range(8)]; bl=r.uniform(-.5,.7)
        def crush(p):
            q=p.copy();
            for i in range(8):
                s=np.array((1 if i&1 else -1,1 if i&2 else -1,1 if i&4 else -1)); k=np.array((W/2,DD/2,H/2)); dd=np.linalg.norm((p-np.array((0,0,H/2)))-s*k,axis=1); q-=(s*c[i]*.55)*np.clip(1-dd/13,0,1)[:,None]**2
            q[:,1]-=bl*np.cos(p[:,0]/W*pi)*(p[:,1]<0)*np.sin(np.clip(p[:,2]/H,0,1)*pi); return q
        V,F,e=rbox(W,DD,H,.75,2.2,(24,5,5)); b.add(V,F,'tp_card',g,e,None,fn=crush); paste(b,f'sleeve:{sleeve}',W-2.2,H-2.2,t=(0,-DD/2-.22,H/2),nx=26,ny=6,th=.05,back=g,matte=.3,fn=lambda p:crush(p)); dy=-DD/2-.34; H0=H
    else:
        for z0,zz in((0,1),(12.55,0)):
            V,F,e=rbox(w,d,12.45,.45,1.2,(3,1,1),((-75.2,-75,75,75.2),(),(-3.6,-3.4) if z0==0 else (3.4,3.6)))
            z=V[:,2]; ins=(V[:,1]<-d/2+.5)&(np.abs(V[:,0])<75.1)&((z>12.45/2-3.5) if z0==0 else (z<12.45/2+3.5)); V[ins,1]=-d/2+.55; b.add(V,F,'tp_plastic',BLACK,e,None,t=(0,0,z0))
        for sx in(-1,1):
            for i in range(5): V,F,e=rbox(1.1,.9,17,.35,.3); b.add(V,F,'tp_plastic',BLACK,e,None,t=(sx*(79+i*2.3),-d/2,4))
        dy=-d/2+.52; H0=h
    lf=_lift(148,18.6,r); xo=r.uniform(-5,5); zl=lf if sleeve is None else (lambda x,yy:lf(x,yy)+bl*np.cos((x+xo)/191.5*pi)+.12)
    paste(b,tl,148,18.6,RY(r.gauss(0,.008)) if sleeve is not None else RY(r.gauss(0,.002)),(xo if sleeve is not None else r.uniform(-.7,.7),dy,H0/2+r.uniform(-.2,.2)),zl,nx=30,ny=5)
    if y<2013 and r.random()<.35: s=r.choice((-1,1)); cello(b,r.uniform(17,26),r.uniform(12,15),RY(r.uniform(-.15,.15)),(s*r.uniform(72,76),dy-.35-(max(0,bl)*.5 if sleeve is not None else 0),H0/2),r=r)
    return (191.5,105.5,27.6) if sleeve is not None else (w,d,h)
def cased(b,r,tl,w,d,h,tw,th_,ins,core,clear=True,shell=(.03,.03,.032)):
    """render script"""
    if clear:
        V,F,e=rbox(w,d,h,.55,1.0,(2,1,1)); b.add(V,F,'tp_clear',(.94,.93,.88),e); V,F,e=rbox(*core,.8,1.5); b.add(V,F,'tp_plastic',shell,e,t=(0,ins*.4,(h-core[2])/2)); paste(b,tl,tw,th_,t=(r.uniform(-.8,.8),-d/2+ins,h/2),nx=6,ny=2,th=.18)
        for sx in(-1,1): V,F,e=rbox(.8,d*.9,h-1.2,.2,.2); b.add(V,F,'tp_clear',(.9,.9,.86),e,t=(sx*(w/2-3.2),0,.6))
    else: V,F,e=rbox(w,d,h,min(2.2,h*.2),1.5,(2,1,1)); b.add(V,F,'tp_plastic',shell,e); paste(b,tl,tw,th_,RY(r.gauss(0,.006)),(r.uniform(-3,3),-d/2-.05,h/2),_lift(tw,th_,r,.8),nx=20,ny=4)
    return w,d,h
def cassette(b,r,tl,y): return cased(b,r,tl,109,69.5,16.8,101,12.4,1.5,(100,63,11.6),shell=r.choice((BLACK,(.42,.40,.36),(.10,.10,.11))))
def micro(b,r,tl,y): return cased(b,r,tl,55,37,11,48,8.6,1.2,(50,31,7.4),shell=r.choice((BLACK,(.30,.29,.27))))
def minidv(b,r,tl,y): return cased(b,r,tl,68.5,52,18,58,14.2,1.3,(64,47,12),shell=r.choice(((.05,.05,.055),(.05,.07,.12))))
def jewel(b,r,tl,y): return cased(b,r,tl,142,124.5,10.3,116,7.6,1.1,(119,118,6.4),shell=r.choice(((.04,.04,.042),(.55,.54,.50))))
def dvdcase(b,r,tl,y):
    w,d,h=190.5,135,14.4; V,F,e=rbox(w,d,h,1.5,1.5,(6,2,1)); bo=r.uniform(-.8,.8); b.add(V,F,'tp_plastic',r.choice((BLACK,BLACK,(.42,.42,.42))),e); paste(b,tl,178,11.4,t=(r.uniform(-1,1),-d/2-.03,h/2),nx=10,ny=2,th=.12)
    V,F,e=rbox(184,1.2,13.2,.25,.4); b.add(V,F,'tp_clear',(.93,.93,.90),e,t=(0,-d/2+.15,.6)); return w,d+1,h
def hdd(b,r,tl,y):
    """render script"""
    w,d,h=147,101.6,26.1; al=(.50,.50,.49); V,F,e=rbox(w,d,19.5,.9,1.2,(4,1,1)); b.add(V,F,'tp_metal',al,e,t=(0,0,0)); V,F,e=rbox(w-1.6,d-1.4,6.2,1.1,1.2); b.add(V,F,'tp_metal',r.choice(((.62,.62,.61),(.10,.10,.105))),e,t=(0,0,19.8))
    for x in(-59,-17,43): lathe(b,[(2.9,0),(2.9,.12),(2.3,.16),(1.7,.1),(1.65,-.9),(0,-1.0)],'tp_metal',(.08,.08,.08),FR,(x,-d/2,6.4),14)
    s=.92; paste(b,tl,92*s,20*s,RY(r.gauss(0,.02)),(r.uniform(-14,14),-d/2-.2,13.6),_lift(92*s,20*s,r,.9),nx=22,ny=5); return w,d,h
def hdd_s(b,r,tl,y):
    w,d,h=115,78,15.2; V,F,e=rbox(w,d,h,3.2,1.5,(3,2,1)); b.add(V,F,'tp_plastic',r.choice((BLACK,(.09,.11,.16),(.16,.16,.17))),e); V,F,e=rbox(w-.6,d-.6,.5,.2,.4); b.add(V,F,'tp_plastic',(.01,.01,.01),e,t=(0,0,h*.58))
    paste(b,tl,58,12.6,RY(r.gauss(0,.02)),(r.uniform(-14,14),-d/2-.05,h/2),_lift(58,12.6,r,.7),nx=14,ny=4); return w,d,h
def carton(b,r,i,w,d,h):
    """render script"""
    y=layout()[f'box:{i}']['y']; age=(2026-y)/19; g=np.array((.43,.29,.165))*(1-.25*age)*r.uniform(.9,1.1); bf,bs,sg,sh=r.uniform(3,7)*(.5+.5*age),r.uniform(.8,2.4),r.uniform(2,8)*(.4+.6*age),r.uniform(-3,3); cr=[(r.random()**1.5)*(6+11*age) for _ in range(4)]
    def fn(p):
        q=p.copy(); u,v=np.clip(2*p[:,0]/w,-1.05,1.05),np.clip(p[:,2]/h,0,1.03); B_=np.cos(u*pi/2)*np.sin(np.clip(v,0,1)*pi)
        q[:,1]-=np.where(p[:,1]<0,bf,-bf*.5)*B_; q[:,0]+=np.sign(p[:,0])*bs*np.sin(np.clip(v,0,1)*pi)*np.clip(np.abs(u)*2-1,0,1); q[:,0]+=sh*v; q[:,2]-=sg*np.cos(u*pi/2)*np.clip(v*8-7,0,1)*np.cos(np.clip(p[:,1]/d,-.5,.5)*pi)
        for k,(sx,sy) in enumerate(((-1,-1),(1,-1),(-1,1),(1,1))): f=np.clip(1-np.linalg.norm(p-np.array((sx*w/2,sy*d/2,h)),axis=1)/26,0,1)**2; q[:,0]-=sx*cr[k]*.6*f; q[:,1]-=sy*cr[k]*.6*f; q[:,2]-=cr[k]*f
        q[:,1]+=.35*np.sin(p[:,0]*.09+bf*9)*np.sin(p[:,2]*.07+sg*5)*(p[:,1]<0); return q
    lid=min(38,h*.26); V,F,e=rbox(w-2.6,d-2.6,h-2,.9,2.5,(8,4,12)); b.add(V,F,'tp_card',g,e,fn=fn); V,F,e=rbox(w,d,lid,.9,2.2,(8,4,4),open_=((2,-1),)); V[:,2]+=h-lid; b.add(V,F,'tp_card',g*r.uniform(.92,1.06),e,fn=fn)
    s=min((w-9)/86,(h-lid-12)/54,1.0); lw,lh=86*s,54*s; zc=(h-lid)*.55; ta=r.gauss(0,.03); c=r.choice((0,1,2,3)); up=r.uniform(3,9)*(.35+.65*age)
    def z(x,yy): sx,sy=(1 if c&1 else -1),(1 if c&2 else -1); return up*np.clip((sx*x/lw+sy*yy/lh)*1.0-.42,0,1)**1.6*3.0+.05
    b.add(*_conf(f'box:{i}',lw,lh,z,RY(ta),(r.uniform(-1.5,1.5),-d/2+1.12,zc),fn))
    b.add(_LAST[0],_LAST[1],'tp_paper',(.70,.63,.50))
    if h-lid-(zc+lh/2)>9 or r.random()<.5:
        zz=h-lid*.5; za=h-lid-7; x0=r.uniform(-w*.18,w*.18); P=[]
        for z_,y_ in((zz,-d/2),(za,-d/2+1.3)): p=fn(np.array(((x0,y_,z_),)))[0]; P.append(p); lathe(b,[(6.2,0),(6.2,.9),(5.6,1.1),(1.7,1.1),(1.6,1.7),(0,1.8)],'tp_card',(.36,.10,.06),FR,p,16)
        a=[]
        for k in range(49): t=k/48*2*2*pi; s_=(1+math.cos(t))/2; q=P[0]*s_+P[1]*(1-s_); a.append(q+np.array((2.9*math.sin(t)*(1 if k<24 else .8),-.75-.35*(k%24)/24,0)))
        for k in range(14): a.append(a[48]+np.array((k*1.1*math.sin(k*.35+x0),-.25,-k*2.1)))
        twine(b,a,.55,(.62,.52,.36))
    return w,d,h+1
_LAST=None
def _conf(tl,w,h,z,R,t,fn):
    """render script"""
    global _LAST
    v,f,g,uv=sheet(w,h,None,14,10,.2,tl); base=fn((v@FR.T)@np.asarray(R).T+np.asarray(t)); base[:,1]-=z(v[:,0],v[:,1]); _LAST=(base,g); return base,f,'tp_label',(1,1,1),None,uv

UP=RY(pi/2)
def _stand(b0,dims):
    """render script"""
    w,d,h=dims; b=b0; b.v=[(v-np.array((0,0,h/2)))@UP.T+np.array((0,0,w/2)) for v in b.v]; return h,d,w
def _board(root,name,L,D_,T,x,y,z):
    b=B(); V,F,e=rbox(L,D_,T,.8,2.5,(8,3,1)); b.add(V,F,'tp_ply',(1,1,1),e); return b.done(name,root,(x*mm,y*mm,z*mm))
def _fill(root,L,Dp,Hc,z0,y0,r,years,upper,out,step):
    """render script"""
    x=-L/2+2.5; xe=L/2-3; hw=lambda k:k; LY=layout(); yr=lambda x_:int(min(years[1],max(years[0],round(years[0]+(years[1]-years[0])*(x_+L/2)/L+r.uniform(-1.2,1.2)))))
    last=None; tops=[]
    def put(b,kind,y,xx,z,yy=None,rot=(0,0,0),d=100):
        j=max(.6,Dp-d); yy=y0+min(j,r.uniform(2,9))+d/2 if yy is None else yy; yy=min(yy,y0+j+d/2); o=b.done(f'tp_{kind}',root,(xx*mm,yy*mm,z*mm),rot,year=y,kind=kind); o.rotation_euler=Euler(rot); out.append(o); return o
    def upright(kind,y,x_,lean=0.,touch=None):
        b=B(); sv=set(_USED); tl,y=pick(kind,y,r); dm=vhs(b,r,tl,y,r.choice((None,None,None,0,1,2))) if kind=='vhs' else {'dvd':dvdcase,'hdd':hdd,'cas':cassette}[kind](b,r,tl,y)
        def no(): _USED.clear(); _USED.update(sv)
        w,d,h=_stand(b,dm);
        if h>Hc-2: no(); return None
        if lean:
            ht=min(touch or h,h*math.cos(lean)); xb=x_+(touch*math.tan(lean) if touch and touch<h*math.cos(lean) else h*math.sin(lean)) if touch else x_
            if xb+w*math.cos(lean)>xe: no(); return None

            c,s=math.cos(lean),math.sin(lean); put(b,kind,y,xb+w/2*c,z0+w/2*s,rot=(0,-lean,0),d=d); return xb+w/c+.4,h
        yaw=r.gauss(0,.006); ww=w*math.cos(yaw)+d*abs(math.sin(yaw))
        if x_+ww>xe: no(); return None
        pull=(r.random()<.13)*r.uniform(7,20); put(b,kind,y,x_+ww/2,z0,y0+min(Dp-d,r.uniform(3,10))-pull+d/2,(0,0,yaw),d); return x_+ww+.35,h
    def stack(kind,y,x_,n,wmax,z1=None,room=None):
        z=zb=z0 if z1 is None else z1; W=0; bot=None
        for k in range(n):
            b=B(); lk={'cd':'dvd','hds':'hdd'}.get(kind,kind); sv=set(_USED); tl,yy=pick(lk,y+r.choice((-1,0,0,1)),r); dm=vhs(b,r,tl,yy,r.choice((None,0,1,2))) if kind=='vhs' else {'cas':cassette,'dv':minidv,'mic':micro,'cd':jewel,'hds':hdd_s,'hdd':hdd}[kind](b,r,tl,yy)
            w,d,h=dm
            if k==0: bot=w+5;
            if x_+bot>(room or xe) or z+h>z0+Hc-3: _USED.clear(); _USED.update(sv); break
            ya=r.gauss(0,.02); put(b,kind,yy,x_+bot/2+r.uniform(-1.3,1.3),z,y0+r.uniform(4,10)+d/2,(0,0,ya),d); z+=h+.12
        return (x_+bot+1.5,z-zb) if z>zb else None
    first=True; used={}
    while x<xe-9:
        t=(x+L/2)/L; y=yr(x); res=None; tall=Hc>192
        if (first and upper) or (upper and r.random()<.42) or (not upper and r.random()<.07 and L>1000):
            i=min(range(8),key=lambda i:abs(LY[f'box:{i}']['y']-y)+3*used.get(i,0)+r.random()); w=r.uniform(68,96) if Dp<180 else r.uniform(80,115); h=min(Hc-8,r.uniform(118,150) if Dp<180 else r.uniform(200,310)); d=min(Dp-7,320) if Dp>150 else min(Dp-7,112)
            if x+w+8<xe: used[i]=used.get(i,0)+1; b=B(); carton(b,r,i,w,d,h); o=put(b,'box',LY[f'box:{i}']['y'],x+w/2+3.6,z0,y0+6+d/2,(0,0,r.gauss(0,.006)),d); x+=w+7.6; last=('box',h); first=False; continue
        W=[('vhs',(5 if tall else 0)*max(0,1.15-t*1.45)),('cas',1.0*max(0,1-t*2.6)),('dvs',1.4*max(0,1-abs(t-.36)*3.4)),('mics',1.1*max(0,1-t*4)),('dvd',(2.4 if tall and Dp>=135 else 0)*max(0,1-abs(t-.60)*2.6)),('cds',1.1*max(0,1-abs(t-.52)*3)),('hdd',2.6*max(0,(t-.45)*2)),('hdss',1.3*max(0,(t-.55)*2.2)),('vhss',(.8 if L>900 else 0 if tall else 2.5)*max(0,1-t*1.5))]
        k=r.choices([a for a,_ in W],[max(1e-6,b_) for _,b_ in W])[0]
        run={'vhs':r.randrange(3,8),'cas':r.randrange(3,7),'dvd':r.randrange(3,7),'hdd':r.randrange(2,6)}.get(k,0)
        if run:
            ok=False; n=0; xa=x; hm=0
            for q in range(run):
                res=upright(k,yr(x),x)
                if not res: break
                x=res[0]; last=(k,res[1]); hm=max(hm,res[1]); ok=True
            if ok and r.random()<.75:
                o_=[q for q,wq in(('vhs',197),('hds',120),('cas',115),('cd',148),('dv',74),('mic',61)) if wq<x-xa-2 and wq>.45*(x-xa)]
                if o_: q=r.choice(o_[:3]); wq={'vhs':197,'hds':120,'cas':115,'cd':148,'dv':74,'mic':61}[q]; stack(q,yr(xa),xa+r.uniform(.15,.85)*(x-xa-wq),r.randrange(1,4),0,z0+hm+.15,x+1)
            if ok and r.random()<.40 and k!='cas':
                a=r.uniform(.10,.20); q=last[1]
                res=upright(k,yr(x),x,a,q)
                while res:
                    x=res[0]; n+=1
                    if n>=r.randrange(1,4): break
                    res=upright(k,yr(x),x,a,None)
                x+=3
            if not ok:
                res=stack('hds' if t>.6 else 'dv',yr(x),x,4,99)
                if not res: res=stack('mic',yr(x),x,6,60)
                if not res: break
                x=res[0]
        else:
            kk={'dvs':'dv','mics':'mic','cds':'cd','hdss':'hds','vhss':'vhs'}[k]; n={'dv':r.randrange(3,8),'mic':r.randrange(4,9),'cd':r.randrange(4,11),'hds':r.randrange(2,6),'vhs':r.randrange(2,5)}[kk]; res=stack(kk,y,x,n,0)
            if not res: res=stack('mic' if t<.5 else 'dv',y,x,4,0)
            if not res: break
            x=res[0]
        first=False
def shelf(loc=(0,0,0),rot=(0,0,0),dims=(.90,.20,.62),seed=1,years=(2007,2026),tiers=None,step=0.,ends=True,lip=True,parent=None,heights=None):
    """render script"""
    r=random.Random(seed); np.random.seed(seed); L,Dp,H=[v*1000 for v in dims]; T=16; n=tiers or max(1,int((H+20)//222)); hs=[h*1000 for h in heights] if heights else [(H-T*n)/n]*n; root=_empty('TP_SHELF',loc,rot,parent); _USED.clear(); out=[]; wood=[]; z=0
    for t in range(n):
        yf=-t*step*1000; wood.append(_board(root,'tp_board',L,Dp,T,0,yf+Dp/2,z)); z+=T
        if lip: b=B(); V,F,e=rbox(L,7,11,.7,1.2,(8,1,1)); b.add(V,F,'tp_ply',(.8,.8,.8),e); wood.append(b.done('tp_lip',root,(0,(yf-3.6)*mm,(z-T+3)*mm)))
        _fill(root,L,Dp-2,hs[t]-3,z+.1,yf+1,r,years,t>0,out,step)
        b=B()
        for k in range(max(2,int(L//230))):
            ks=[2007,2009,2011,2013,2015,2017,2019,2021,2023,2025,2026]; f=(k+.35+r.uniform(-.1,.1))/max(2,int(L//230)); yy=min(ks,key=lambda q:abs(q-(2007+19*f))); s=.56; j=r.uniform(.6,1.6); paste(b,f'year:{yy}',96*s,24*s,RY(r.gauss(0,.012)),((f-.5)*L,(yf-(7.2 if lip else .05)),z-T/2+.3),_lift(96*s,24*s,r,.6),nx=20,ny=5,back=(.62,.52,.32),jag=lambda a,c:np.where(a<.01,np.abs(((c*5)%1)-.5)*j*2,0)-np.where(a>.99,np.abs(((c*4+.3)%1)-.5)*j*2,0))
        wood.append(b.done('tp_years',root)); z+=hs[t]
    if ends:
        for sx in(-1,1): b=B(); V,F,e=rbox(T,Dp+(n-1)*step*1000,z+4,.8,2.5,(1,3,8)); b.add(V,F,'tp_ply',(1,1,1),e); wood.append(b.done('tp_side',root,(sx*(L/2+T/2+.2)*mm,(Dp-(n-1)*step*1000)/2*mm,0)))
    else:
        zz=0
        for t in range(n):
            zz+=T
            for sx in(-1,1): b=B(); V,F,e=rbox(1.2,Dp*.7,min(120,hs[t]*.7),.5,1.0,(1,3,3)); b.add(V,F,'tp_metal',(.20,.21,.19),e); wood.append(b.done('tp_bookend',root,(sx*(L/2+.4)*mm,(Dp*.55-t*step*1000)*mm,(zz-3)*mm)))
            zz+=hs[t]
    return {'root':root,'items':out,'wood':wood}

G=2.5
def _roll(H,k,op):
    o=H
    for ax in(0,1):
        a=o; c=o.copy()
        for s in range(1,k+1): c=op(c,np.roll(a,s,ax)); c=op(c,np.roll(a,-s,ax))
        o=c
    return o
def _drape(H,k):
    q=_roll(H,k,np.maximum)
    return _box(q,k)
def _box(q,k):
    for ax in(0,1):
        a=q.copy()
        for s in range(1,k+1): a=a+np.roll(q,s,ax)+np.roll(q,-s,ax)
        q=a/(2*k+1)
    return q
class Field:
    """render script"""
    def __init__(s,w,h,m=60): s.x0,s.y0=-w/2-m,-h/2-m; s.H=np.zeros((int((w+2*m)/G)+2,int((h+2*m)/G)+2)); s.pins=[]
    def at(s,F_,x,y): i=np.clip((x-s.x0)/G,0,F_.shape[0]-1.01); j=np.clip((y-s.y0)/G,0,F_.shape[1]-1.01); a,b_=i.astype(int),j.astype(int); u,v=i-a,j-b_; return F_[a,b_]*(1-u)*(1-v)+F_[a+1,b_]*u*(1-v)+F_[a,b_+1]*(1-u)*v+F_[a+1,b_+1]*u*v
    def grid(s): a,b_=s.H.shape; return np.meshgrid(s.x0+np.arange(a)*G,s.y0+np.arange(b_)*G,indexing='ij')
    def inside(s,cx,cy,w,h,an,pad=0): X,Y=s.grid(); c,n=math.cos(an),math.sin(an); lx,ly=(X-cx)*c+(Y-cy)*n,-(X-cx)*n+(Y-cy)*c; return (np.abs(lx)<w/2+pad)&(np.abs(ly)<h/2+pad),lx,ly
PINC=((.50,.035,.03),(.62,.60,.54),(.05,.17,.07),(.04,.08,.30),(.62,.40,.05),(.03,.03,.03))
def pushpin(b,p,r,col=None,tilt=None):
    """render script"""
    a,az=(r.uniform(0,.22),r.uniform(0,2*pi)) if tilt is None else tilt; R=RZ(az)@RX(a)@RZ(-az); g=1.3; lathe(b,[(.0,-6),(.55,-4.5),(.55,g),(0.5,g+.1)],'tp_metal',(.6,.6,.6),FR@R,FR@np.array(p),8)
    lathe(b,[(2.0,g),(5.0,g+.1),(5.3,g+.5),(5.2,g+1.2),(3.0,g+2.1),(2.35,g+3.2),(2.2,g+6),(2.7,g+8.4),(3.9,g+9.3),(4.25,g+9.8),(4.2,g+10.7),(3.8,g+11.1),(0.3,g+11.3)],'tp_plastic',col or r.choice(PINC),FR@R,FR@np.array(p),20,(0,0,1,0,0,0,0,0,.6,1,1,.4,0))
def tack(b,p,r): lathe(b,[(5.0,-.15),(5.15,.15),(4.9,.45),(3.6,1.05),(1.8,1.38),(.2,1.45)],'tp_metal',r.choice(((.55,.40,.16),(.50,.38,.18),(.55,.55,.54))),FR,FR@np.array(p),18,(1,1,.4,0,0,0))
def _print_mesh(b,key,w,h,F_,B_,cx,cy,an,curl,bow,r,top=.5):
    """render script"""
    lay=layout()[key]; c,n=math.cos(an),math.sin(an); ph=r.uniform(0,6); wv=r.uniform(.1,.5)
    def z(lx,ly):
        gx,gy=cx+lx*c-ly*n,cy+lx*n+ly*c; o=F_.at(B_,gx,gy)+.12; u,v=2*lx/w,2*ly/h
        for (sx,sy),a in curl: o=o+a*np.clip((sx*u+sy*v)*.5-.25,0,.8)**2/.5625
        dn=np.clip((1-v)/2,0,1.05); return o+bow*dn**2.4*(1+.25*u*u)+wv*(1+np.sin(u*3+ph)*np.sin(v*2+ph*2))*dn
    mt='tp_photo' if lay['s']=='P' else 'tp_label'; fm=lay.get('fmt',''); nx,ny=max(6,int(w/5.5)),max(6,int(h/5.5)); v,f,g,uv=sheet(w,h,z,nx,ny,.26 if mt=='tp_photo' and fm!='ink' else .14,key); return v,f,g,uv,mt,(.85 if fm=='ink' else .0),z
def wall(loc=(0,0,0),rot=(0,0,0),w=.9,h=.7,seed=1,n=None,backing=True,thread=True,cal=True,notes=5,years=(2007,2026),extra=(),parent=None,lead=(0,17,18,11,14)):
    """render script"""
    r=random.Random(seed); W,H=w*1000,h*1000; LY=layout(); root=_empty('TP_WALL',loc,rot,parent); F_=Field(W,H); prints=[]; note_=[]; cnt=np.zeros_like(F_.H); X,Y=F_.grid()
    pics=[k for k in LY if k.startswith('photo:')]; con=[k for k in LY if k.startswith('contact:')]; n=n or int(W*H/(152*102)*2.5); lead=[f'photo:{i}' for i in lead if f'photo:{i}' in LY]
    if backing:
        b=B(); jx=[r.uniform(-4,4) for _ in range(9)]; V,Fc,e=rbox(W+16,H+14,4.2,.7,2.5,(16,16,1)); V[:,0]+=np.interp(V[:,1],np.linspace(-H/2,H/2,9),jx)*np.clip(np.abs(V[:,0])/(W/2)*4-3,0,1); V[:,1]+=np.interp(V[:,0],np.linspace(-W/2,W/2,9),jx[::-1])*np.clip(np.abs(V[:,1])/(H/2)*4-3,0,1); V[:,2]-=4.2; b.add(V@FR.T,Fc,'tp_card',(.36,.25,.15),e); prints_b=b.done('tp_backing',root); F_.H+=.05

    seq=[]; pool=[]
    for i in range(n):
        if not pool: pool=pics[:]; r.shuffle(pool)
        seq.append(pool.pop())
    seq=[k for k in seq if k not in lead]; seq.sort(key=lambda k:LY[k]['y']+r.gauss(0,6)); L_=lead[:]; r.shuffle(L_); seq=(seq+L_)[-n:] if len(seq)+len(L_)>n else seq+L_
    items=[]
    if cal and W>420: items.append(('cal:2011',W*-.5+118,H*.5-96,r.gauss(0,.02),'pin')) if W>800 else None
    items=[q for q in items if q]
    if con and W>500: items+=[(con[0],r.uniform(-.3,.0)*W,r.uniform(-.15,.1)*H,r.gauss(0,.05),'tape')]
    for q,k in enumerate(seq):
        ww,hh=LY[k]['w'],LY[k]['h']; an=r.gauss(0,.055)+(r.random()<.10)*r.choice((-1,1))*pi/2; ex=(ww*abs(math.cos(an))+hh*abs(math.sin(an)))/2; ey=(ww*abs(math.sin(an))+hh*abs(math.cos(an)))/2
        c=[(r.uniform(-W/2+ex*.86,W/2-ex*.86),r.uniform(-H/2+ey*.86,H/2-ey*.86)) for _ in range(26)]; items.append((k,None,c,an,r.choices(('pin','tape','tack','tape2'),(3,3,2,1.5))[0]))
    if cal: items.append(('cal:2026',W*.5-122 if W>420 else 0,-H*.5+100 if W>800 else -H*.30,r.gauss(0,.015),'pin')) if W>480 else None
    items=[q for q in items if q]
    for (i,x,z_,a) in extra: items.append((f'photo:{i}',x*1000,z_*1000,a,'tape'))
    nk=[k for k in LY if k.startswith('note:')]; r.shuffle(nk)
    for k in nk[:notes]: items.append((k,None,[(r.uniform(-W/2+45,W/2-45),r.uniform(-H/2+45,H/2-45)) for _ in range(30)],r.gauss(0,.09),'stick'))
    for k,y in zip(range(6),(2007,2011,2015,2019,2023,2026)):
        if k<int(W/140): items.append((f'year:{y}',None,[((k+.5)/int(W/140+.999)*W*.95-W*.47+r.uniform(-30,30),r.uniform(-H/2+20,H/2-20)) for _ in range(16)],r.gauss(0,.05),'self'))
    plan=[]; pinned=[]; vis=[]
    for k,x,c,an,fx in items:
        ww,hh=LY[k]['w'],LY[k]['h'];
        if x is None:
            def cost(p):
                s=.65*cnt[max(0,int((p[0]-F_.x0)/G)-14):int((p[0]-F_.x0)/G)+15,max(0,int((p[1]-F_.y0)/G)-10):int((p[1]-F_.y0)/G)+11].mean()
                for (px,py) in pinned:
                    lx,ly=(px-p[0])*math.cos(an)+(py-p[1])*math.sin(an),-(px-p[0])*math.sin(an)+(py-p[1])*math.cos(an)
                    if abs(lx)<ww/2+7 and abs(ly)<hh/2+7: s+=50
                if fx in('stick','self'):
                    for (vx,vy) in vis: s+=2.5*math.exp(-((vx-p[0])**2+(vy-p[1])**2)/95**2)
                return s+r.random()*.35
            x,z_=min(c,key=cost); bad=cost((x,z_))>=50
            if bad and k not in lead: continue
        else: z_=c
        m,_,_=F_.inside(x,z_,ww,hh,an); cnt+=m; tx=r.uniform(-.18,.18)*ww if fx in('pin','tack') else 0; ty=hh/2-r.uniform(5,9); P=(x+tx*math.cos(an)-ty*math.sin(an),z_+tx*math.sin(an)+ty*math.cos(an))
        if fx=='pin': pinned.append(P)
        if fx in('stick','self') or k in lead: vis.append((x,z_))
        plan.append([k,x,z_,an,fx,tx,ty,ww,hh])
    own=np.full(F_.H.shape,-1)
    corner=[]
    for i,(k,x,z_,an,fx,tx,ty,ww,hh) in enumerate(plan):
        cs=[]
        for sx in(-1,1):
            for sy in(-1,1):
                px,py=x+sx*ww*.46*math.cos(an)-sy*hh*.46*math.sin(an),z_+sx*ww*.46*math.sin(an)+sy*hh*.46*math.cos(an); cov=False
                for (k2,x2,z2,a2,_,_,_,w2,h2) in plan[i+1:]:
                    lx,ly=(px-x2)*math.cos(a2)+(py-z2)*math.sin(a2),-(px-x2)*math.sin(a2)+(py-z2)*math.cos(a2)
                    if abs(lx)<w2/2+22 and abs(ly)<h2/2+22: cov=True;break
                cs.append(((sx,sy),cov))
        corner.append(cs)
    pins=[]
    for i,(k,x,z_,an,fx,tx,ty,ww,hh) in enumerate(plan):
        y=LY[k].get('y',2015); age=(2026-y)/19; under=any(cv for (sx,sy),cv in corner[i] if sy<0); cu=[]
        for (sx,sy),cv in corner[i]:
            a=(r.random()**1.6)*(3+9*age if sy<0 else (1.5+5*age if fx in('pin','tack') else .5)); cu.append(((sx,sy),.15*a*0+.1 if cv else a))
        bow=(.2 if under else r.uniform(.5,3.5)*(.5+age));
        if fx=='stick': bow=.3 if under else r.uniform(5,14)
        if fx=='self': bow=.05; cu=[(s,min(a,1.2)) for s,a in cu]
        if k.startswith(('cal','contact')): bow=.3 if under else r.uniform(1,4)
        B_=_drape(F_.H,5); b=B(); v,f,g,uv,mt,matte,zf=_print_mesh(b,k,ww,hh,F_,B_,x,z_,an,cu,bow,r)
        m,lx,ly=F_.inside(x,z_,ww,hh,an,1.5); top=zf(lx[m],ly[m])+.3; ox,oy=tx,ty; p0=float(zf(np.array([ox]),np.array([oy]))[0]); org=np.array((ox,oy,p0))
        F_.H[m]=np.maximum(F_.H[m],top); bk={'tp_photo':(.80,.78,.72),'tp_label':(.74,.68,.55)}[mt]; b.add((v-org)@FR.T,f,mt,(1,1,1),np.full(len(v),matte),uv); b.add((v-org)@FR.T,g,'tp_paper',bk)
        c,s=math.cos(an),math.sin(an); wp=np.array((x+ox*c-oy*s,z_+ox*s+oy*c))
        loc_=lambda qx,qy:(wp[0]+qx*c-qy*s,wp[1]+qx*s+qy*c)
        if fx=='pin':
            col=r.choice(PINC); pushpin(b,(0,0,.3),r,col); pins.append((wp[0],wp[1],p0))
            if k.startswith('cal'):
                pass
        elif fx=='tack': tack(b,(0,0,.3),r); q,_,_=F_.inside(wp[0],wp[1],10,10,0); F_.H[q]=np.maximum(F_.H[q],p0+1.9)
        elif fx in('tape','tape2'):
            tm=_drape(F_.H,1); spots=[(0,hh/2-2,0)] if fx=='tape' and ww<120 else [(-ww/2+4,hh/2-3,.75),(ww/2-4,hh/2-3,-.75)] if fx=='tape2' else [(-ww*.36,hh/2-2,r.gauss(0,.12)),(ww*.36,hh/2-2,r.gauss(0,.12))]
            for (qx,qy,ta) in spots:
                l,wd=r.uniform(26,44),r.uniform(12,19); ta+=r.gauss(0,.08); ta+=pi/2 if fx=='tape' and abs(ta)<.5 and ww>=120 else 0; cc,ss=math.cos(ta),math.sin(ta)
                zz=lambda a_,b_:F_.at(tm,*(lambda gx,gy:(wp[0]+(gx-ox)*c-(gy-oy)*s,wp[1]+(gx-ox)*s+(gy-oy)*c))(qx+a_*cc-b_*ss,qy+a_*ss+b_*cc))-p0+.10
                R=FR@RZ(ta)@FR.T; masking=y<2016 and r.random()<.5 or r.random()<.2; cello(b,l,wd,R,FR@np.array((qx-ox,qy-oy,0)),zz,r,'tp_paper' if masking else 'tp_cello',tint=(.60,.47,.24) if masking else (.86-.16*age,.74-.26*age,.50-.32*age))
                q,_,_=F_.inside(*(wp[0]+(qx-ox)*c-(qy-oy)*s,wp[1]+(qx-ox)*s+(qy-oy)*c),l,wd,an+ta,1); F_.H[q]=np.maximum(F_.H[q],_box(F_.H,1)[q]+.2)
        kd=k.split(':')[0]; o=b.done('tp_'+('print' if kd in('photo','contact') else kd),root,(wp[0]*mm,-p0*mm,wp[1]*mm),(0,0,0),year=y,kind=LY[k].get('fmt',kd)); o.rotation_euler=(0,-an,0)
        if kd=='photo': o['pic']=int(k.split(':')[1])
        (prints if kd in('photo','contact') else note_).append(o)
    th=[]
    if thread and len(pins)>2:
        b=B(); ok=pins[:]; r.shuffle(ok); hub=max(ok,key=lambda p:sum(math.hypot(p[0]-q[0],p[1]-q[1])<W*.6 for q in ok)); ends=sorted([p for p in ok if p is not hub],key=lambda p:-math.hypot(p[0]-hub[0],p[1]-hub[1])*r.uniform(.5,1))[:min(4,len(ok)-1)]
        for j,e in enumerate(ends):
            col=(.42,.035,.03) if j<3 else (.70,.66,.56); h0,h1=hub[2]+5.0+j*.9,e[2]+5.0; m=60; t=np.linspace(0,1,m); xs,ys=hub[0]+(e[0]-hub[0])*t,hub[1]+(e[1]-hub[1])*t; dx,dy=e[0]-hub[0],e[1]-hub[1]; l=math.hypot(dx,dy); sag=r.uniform(.004,.03)*l*(4*t*(1-t)); ys=ys-sag; zs=np.maximum(h0+(h1-h0)*t,F_.at(_roll(F_.H,1,np.maximum),xs,ys)+.9)
            P=np.stack([xs,ys,zs],1)
            def loop(c,z,k): return [(c[0]+2.9*math.cos(a),c[1]+2.9*math.sin(a),z+.35*a/6.3) for a in np.linspace(0,2*pi*k,int(14*k))]
            tail=[(e[0]+2.9+i*.5*math.sin(j+i*.5),e[1]-i*2.4,max(e[2]+5.6-i*.2,float(F_.at(F_.H,np.array([e[0]+3.]),np.array([e[1]-i*2.4]))[0])+.8)) for i in range(int(r.uniform(5,16)))]; twine(b,np.array([*loop(hub,h0,2)[::-1],*P[2:-2].tolist(),*loop(e,h1,2.0),*tail])*1.,.42,col,rng=r,fuzz=.12)
        b.v=[v@FR.T for v in b.v]; th.append(b.done('tp_thread',root))
    Hf=F_.H.copy(); return {'root':root,'items':prints+note_,'prints':prints,'notes':note_,'pins':[(p[0]*mm,p[1]*mm,p[2]*mm) for p in pins],'thread':th,'top':lambda x,z:float(F_.at(Hf,np.array([x*1000.]),np.array([z*1000.]))[0])*mm}

def pastry_box(loc=(0,0,0),rot=(0,0,0),open_=118.,seed=24,parent=None,note=True,string=True,crumbs=True):
    """render script"""
    r=random.Random(seed); W,DD,H,t=230.,230.,70.,.55; root=_empty('TP_PASTRY',loc,rot,parent); o_={}; wh=(.80,.785,.745); inn=(.60,.54,.44)
    def bow(ax,sg,k):
        def fn(p): q=p.copy(); v=np.clip(p[:,2]/H,0,1); u=2*p[:,1-ax]/W; q[:,ax]+=sg*k*np.cos(np.clip(u,-1,1)*pi/2)*v**1.3; q[:,2]+=.5*np.sin(p[:,1-ax]*.05+k)*(v>.95); return q
        return fn
    b=B(); V,F,e=rbox(W,DD,t,.2,2,(6,6,1)); b.add(V,F,'tp_card',wh,e)
    for ax,sg in((0,-1),(0,1),(1,-1),(1,1)):
        k=r.uniform(.8,2.6) if (ax,sg)!=(1,1) else .2; dm=(t,DD-2*t,H) if ax==0 else (W,t,H); V,F,e=rbox(*dm,.22,2,(1,14,8) if ax==0 else (14,1,8)); s=np.zeros(3); s[ax]=sg*(W/2-t/2); s[2]=.3; f_=bow(ax,sg,k); V=V+s; b.add(V,F,'tp_card',wh,e*.7,fn=f_)
        if ax==0:
            for sy in(-1,1): V,F,e=rbox(t,42,H*.80,.2,1.5,(1,4,5)); V=V+np.array((sg*(W/2-t*1.9),sy*(DD/2-24),2)); b.add(V,F,'tp_card',wh,e,fn=f_)
    o_['base']=b.done('tp_box_base',root)
    b=B(); LW=W+7; DL=DD+5; sag=r.uniform(1.5,3); fl=np.arange(1)
    def lf(p): q=p.copy(); q[:,2]-=sag*np.cos(np.clip(2*p[:,0]/LW,-1,1)*pi/2)*np.sin(np.clip(-p[:,1]/DD,0,1)*pi)*(p[:,2]>-1); q[:,2]+=.8*np.sin(p[:,0]*.03+1)*np.sin(p[:,1]*.041); return q
    V,F,e=rbox(LW,DL,t,.22,2.5,(14,14,1)); V=V+np.array((0,-DL/2+.4,0)); V=lf(V); b.add(V,F,'tp_card',wh,e)
    fh=46; sq=1. if open_>=1 else .12
    for ax,sg,fan in((1,-1,.10*sq),(0,-1,.22*sq),(0,1,.16*sq)):
        dm=(LW-6,t,fh) if ax==1 else (t,DD-14,fh-6); V,F,e=rbox(*dm,.22,2,(12,1,6) if ax==1 else (1,12,6)); V[:,2]-=dm[2]; u=-V[:,2]
        if ax==1: V[:,1]+=-DL+.4-u*math.sin(fan)-(u/fh)**2*3*sq; V[:,2]*=math.cos(fan)
        else: V[:,0]+=sg*(LW/2-t/2)+sg*(u*math.sin(fan)+(u/fh)**2*2.5*sq); V[:,1]-=DD/2; V[:,2]*=math.cos(fan)
        b.add(V,F,'tp_card',wh,e)
    lid=b.done('tp_box_lid',root,(0,(DD/2+.3)*mm,(H+1.9)*mm)); lid.rotation_euler=(-math.radians(open_),0,0); o_['lid']=lid

    b=B(); n=64; S=316.; s=np.linspace(-S/2,S/2,n+1); X,Y=np.meshgrid(s,s,indexing='ij'); a=.16; X,Y=X*math.cos(a)-Y*math.sin(a),X*math.sin(a)+Y*math.cos(a); q=W/2-5.5; ex,ey=np.clip(np.abs(X)-q,0,None),np.clip(np.abs(Y)-q,0,None)
    rs=np.random.default_rng(seed); N=np.zeros_like(X)
    for _ in range(26): an,p,k=rs.uniform(0,pi),rs.uniform(-S/2,S/2),rs.uniform(4,16); dl=X*math.cos(an)+Y*math.sin(an)-p; N+=rs.uniform(.3,1.7)*np.exp(-np.abs(dl)/k)*(.5+.5*np.sin((X*-math.sin(an)+Y*math.cos(an))*rs.uniform(.01,.05)+rs.uniform(0,6)))
    up=np.minimum(np.hypot(ex,ey),64); Z=1.0+N*1.15+up*.97; f=np.clip(up/64,0,1); XX=np.sign(X)*np.minimum(np.abs(X),q)*(1-.030*f)-np.sign(X)*(N*.8)*(ex>0); YY=np.sign(Y)*np.minimum(np.abs(Y),q)*(1-.030*f)-np.sign(Y)*(N*.8)*(ey>0); cr=(ex>0)&(ey>0); XX=np.where(cr,XX-np.sign(X)*ey*.35,XX); YY=np.where(cr,YY-np.sign(Y)*ex*.35,YY); lim=W/2-3.2; XX=np.clip(XX,-lim,lim); YY=np.clip(YY,-lim,lim)
    V=np.stack([XX,YY,Z],-1).reshape(-1,3); I=lambda i,j:i*(n+1)+j; F=[(I(i,j),I(i+1,j),I(i+1,j+1),I(i,j+1)) for i in range(n) for j in range(n)]; uv=np.stack([(X/S+.5).ravel(),(Y/S+.5).ravel()],1); b.add(V,F,'tp_greased',(.86,.81,.70),None,uv); o_['liner']=b.done('tp_box_liner',root); zl=lambda x,y:1.4+float(N[np.unravel_index(np.argmin((X-x)**2+(Y-y)**2),X.shape)])*1.15
    if crumbs:
        b=B()
        for _ in range(130):
            x,y=max(-100,min(100,r.gauss(8,48))),max(-100,min(100,r.gauss(-6,44))); s_=.35+2.0*r.random()**5; V,F,e=rbox(2,2*r.uniform(.5,1.3),2*r.uniform(.4,1),.7,.2); V=V+np.array([[r.gauss(0,.16) for _ in range(3)] for _ in V]); b.add(V*s_,F,'tp_card',r.choice(((.62,.40,.17),(.52,.30,.11),(.72,.54,.30))),None,None,RZ(r.uniform(0,6)),(x,y,zl(x,y)+.1))
        o_['crumbs']=b.done('tp_crumbs',root)
    if string:
        b=B(); c=(.76,.71,.61)
        if open_<1:
            hz=H+4.0; ln=lambda p,q,k=12:[tuple(np.array(p)+(np.array(q)-np.array(p))*i/k) for i in range(k)]
            for ax in(0,1):
                e_=W/2+6.6; P=[(-e_,3),(-e_,hz-2),(-e_+3,hz),(-e_*.5,hz-1.4),(0,hz-1.6+ax*1.2),(e_*.5,hz-1.4),(e_-3,hz),(e_,hz-2),(e_,3)]; P=[q for p0,p1 in zip(P,P[1:]) for q in ln(p0,p1,10)]+[P[-1]]; twine(b,[(x,3*ax,z) if ax==0 else (3,x,z) for x,z in P],.75,c,rng=r,fuzz=.2)
            for sg in(-1,1): twine(b,[(3+sg*(26*math.sin(a)**1)*(1 if 1 else 0),sg*14*math.sin(2*a)*.8,hz+1.4+7*math.sin(a)) for a in np.linspace(0,pi,30)],.75,c,rng=r,fuzz=.2); twine(b,[(3+sg*i*2.0,-i*1.5-4*math.sin(i*.4),hz+1.0+2*math.sin(i*.35)) for i in range(20)],.75,c,rng=r,fuzz=.3)
            V,F,e=rbox(5,5,3.4,1.5,.4); b.add(V,F,'tp_string',c,t=(3,0,hz-.3))
        else:
            P=[]; x,y,h=-95.,-150.,.3; a=np.linspace(0,1,150)
            for u in a: P.append((-120+215*u+20*math.sin(u*9),-162+30*math.sin(u*5.2+.6)+16*math.sin(u*13),.95+(1.7 if .43<u<.47 else 0)))
            twine(b,P,.75,c,rng=r,fuzz=.25); P=[(60+34*math.cos(q)*(1-q*.035),-160+22*math.sin(q)*(1-q*.03),1.0+q*.27) for q in np.linspace(0,9.5,120)]; twine(b,P,.75,c,rng=r,fuzz=.25)
        o_['string']=b.done('tp_box_string',root)
    if note:
        b=B(); bw=bow(1,-1,0); up_=5.0; w,h=(96,66) if open_>=1 else (84,58); ny_=-DD/2-3.0 if open_>=1 else -DD/2-8.4; z=lambda x,y:np.clip(-y/h*2-.1,0,1)**2*up_+np.clip((x/w-y/h)-.5,0,1)**2*22+.1; ta=.045
        paste(b,'conf:0',w,h,RY(ta),(-14,ny_,H*.50),z,nx=18,ny=14,th=.13,back=(.80,.79,.74)); cello(b,40,15,RY(ta+.06),(-20,ny_-.25,H*.50+h/2-1.5),r=r,tint=(.88,.80,.60)); o_['note']=b.done('tp_box_note',root)
    return {'root':root,'items':list(o_.values()),**o_}

def _arch():
    import s02_archive; return s02_archive
def tape_rack(van,years=(2007,2026),y0=.17,z0=1.955,pitch=.036,per_year=2,x=-.722,seed=61):
    """render script"""
    L=(years[1]-years[0]+1)*pitch; S=shelf((x+.0815,y0+L/2-pitch/2,z0-.0161),(0,0,pi/2),(L,.137,.40),seed,years,tiers=2,step=.075,ends=False,parent=van,heights=(.200,.165)); return S['items']
def print_wall(van,y=(-.31,.212),z=(1.50,2.10),n=None,seed=3,years=(2007,2026),extra=(),notes=4):
    """render script"""
    A=_arch(); base=max(A._wallx(yy,zz) for yy in(y[0],0,y[1]) for zz in(z[0],1.6)); top=A._wallx(0,z[1]); lean=math.atan2(top-base,z[1]-z[0]); cy,cz=(y[0]+y[1])/2,(z[0]+z[1])/2; w,h=y[1]-y[0],(z[1]-z[0])/math.cos(lean)
    W=wall(((base+top)/2+.026,cy,cz),(0,0,0),w,h,seed,n,parent=van,notes=notes,extra=[(i,yy-cy,(zz-cz)/math.cos(lean),a) for i,yy,zz,a in extra]); M=Matrix.Translation(((base+top)/2+.026,cy,cz))@Euler((lean,0,pi/2)).to_matrix().to_4x4(); root=W['root']
    for o in list(root.children):
        ro=o.rotation_euler.y; m=M@Matrix.Translation(o.location)@Euler(o.rotation_euler).to_matrix().to_4x4()
        if o in W['prints']: Q=Matrix(FR.tolist()).to_4x4(); o.data.transform(Q.inverted()); m=m@Q
        o.parent=van; o.matrix_parent_inverse=Matrix(); o.location=m.to_translation(); o.rotation_euler=m.to_euler('XYZ',Euler((pi/2+lean if o in W['prints'] else lean,ro,pi/2)))
    root.parent=van; root.location=M.to_translation(); root.rotation_euler=(lean,0,pi/2); print_wall.last=W; return W['prints']
def rear_wall(van,x=(-.74,.74),z=(1.50,2.14),n=84,seed=8,hide_vest=True,years=(2007,2026)):
    if hide_vest:
        for o in D.objects:
            if o.name.split('.')[0] in('反光背心','反光条','反光条竖','挂钩'): o.hide_render=True
    return wall((sum(x)/2,2.812,sum(z)/2),(0,0,0),x[1]-x[0],z[1]-z[0],seed,n,parent=van,notes=6)['prints']
def archive_lights(van,k=1.0): return _arch().archive_lights(van,k)
def archive(van,years=(2007,2026),light=1.0):
    return {'tapes':tape_rack(van,years),'prints':print_wall(van,years=years),'rear':rear_wall(van,years=years),'lights':archive_lights(van,light) if light else []}
def photo(i,w=None,seed=0,**k):
    """render script"""
    key=[q for q in layout() if q.startswith('photo:')]; key=key[i%len(key)]; l=layout()[key]; s=(w*1000/l['w']) if w else 1; r=random.Random(i*31+seed); W,H=l['w']*s,l['h']*s; c=[(sx,sy,r.random()**2*7) for sx in(-1,1) for sy in(-1,1)]; bow=r.uniform(1,4)
    z=lambda x,y:sum(a*np.clip((sx*2*x/W+sy*2*y/H)*.5-.25,0,.8)**2/.56 for sx,sy,a in c)+bow*np.clip((1-2*y/H)/2,0,1)**2.4; v,f,g,uv=sheet(W,H,z,18,14,.26,key); b=B(); b.add(v,f,'tp_photo',(1,1,1),np.full(len(v),.85 if l.get('fmt')=='ink' else 0),uv); b.add(v,g,'tp_paper',(.80,.78,.72)); o=b.done('tp_print',None); o['pic']=i; return o
