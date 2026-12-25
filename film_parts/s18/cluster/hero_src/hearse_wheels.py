"""render script"""
import bpy,bmesh,math,os,sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hearse_spec import *
import hearse_paint as HP
R=TYRE_R;PI=math.pi;TAU=2*PI
SINK=.0125;BULGE=.0075
DEF_LOAD=.6
GD=.0068
SIW=.236
NPER=6;NP=10
TILE=TAU*R/NPER;WMAP=.210

class M:
    """render script"""
    def __init__(s): s.v=[];s.f=[];s.m=[];s.a={};s.n=0
    def add(s,v,f,mat=0,**at):
        v=np.asarray(v,float).reshape(-1,3);k=len(v);s.v.append(v);f=[tuple(i+s.n for i in q) for q in f];s.f+=f
        s.m+=(list(mat) if hasattr(mat,'__len__') else [mat]*len(f))
        for q in set(s.a)|set(at):
            if q not in s.a: s.a[q]=[np.zeros(s.n)] if s.n else []
            x=at.get(q,0.);s.a[q].append(np.broadcast_to(np.asarray(x,float).reshape(-1) if np.ndim(x) else x,(k,)).copy())
        s.n+=k;return s.n-k
    def grid(s,P,cu=False,cv=False,mat=0,flip=False,**at):
        """render script"""
        P=np.asarray(P,float);nv,nu=P.shape[:2];F=[]
        for j in range(nv if cv else nv-1):
            j2=(j+1)%nv
            for i in range(nu if cu else nu-1):
                i2=(i+1)%nu;q=(j*nu+i,j*nu+i2,j2*nu+i2,j2*nu+i);F.append(q[::-1] if flip else q)
        at={k:(np.broadcast_to(np.asarray(x),(nv,nu)).reshape(-1) if np.ndim(x) else x) for k,x in at.items()}
        return s.add(P.reshape(-1,3),F,mat,**at)
    def mesh(s,name,mats,mirror=False,ang=35,weld=0.,fix=False,wn=False):
        v=np.concatenate(s.v);f=s.f
        if mirror: v=v*np.array([-1,1,1]);f=[q[::-1] for q in f]
        me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f);me.polygons.foreach_set('material_index',s.m);me.polygons.foreach_set('use_smooth',[True]*len(f))
        for k,x in s.a.items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.concatenate(x).astype('f'))
        if weld or fix:
            b=bmesh.new();b.from_mesh(me)
            if weld: bmesh.ops.remove_doubles(b,verts=b.verts,dist=weld);bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=1e-7)
            if fix: bmesh.ops.recalc_face_normals(b,faces=b.faces)
            b.to_mesh(me);b.free()
        me.validate();me.set_sharp_from_angle(angle=math.radians(ang))
        for m in mats: me.materials.append(m)
        if wn:
            o=bpy.data.objects.new('t',me);bpy.context.scene.collection.objects.link(o);w=o.modifiers.new('w','WEIGHTED_NORMAL');w.keep_sharp=True;w.weight=60;dg=bpy.context.evaluated_depsgraph_get();dg.update()
            k=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);bpy.data.objects.remove(o);bpy.data.meshes.remove(me);k.name=name;me=k
        return me
def pol(x,r,a): return np.stack([np.broadcast_to(x,np.broadcast(x,r,a).shape),r*np.cos(a),r*np.sin(a)],-1)
def lathe(m,prof,seg=128,a0=0.,a1=None,mat=0,flip=False,**at):
    p=np.array(prof,float);cu=a1 is None;a=np.linspace(a0,TAU+a0,seg,endpoint=False) if cu else np.linspace(a0,a1,seg)
    return m.grid(pol(p[:,0:1],p[:,1:2],a[None]),cu=cu,mat=mat,flip=flip,**{k:(np.asarray(x)[:,None] if np.ndim(x) else x) for k,x in at.items()})
def frame(d):
    d=Vector(d).normalized();u=d.orthogonal().normalized();return np.array(u),np.array(d.cross(u)),np.array(d)
def tube(m,pts,r,seg=10,mat=0,cap=True,**at):
    P=np.asarray(pts,float);n=len(P);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];u,_,_=frame(T[0]);rr=np.broadcast_to(np.asarray(r,float),(n,));a=np.linspace(0,TAU,seg,endpoint=False);Q=[]
    for i in range(n):
        u=u-T[i]*np.dot(u,T[i]);u/=np.linalg.norm(u);w=np.cross(T[i],u);Q.append(P[i]+rr[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    b=m.grid(np.array(Q),cu=True,mat=mat,**at)
    if cap: m.f+=[tuple(b+i for i in range(seg))[::-1],tuple(b+(n-1)*seg+i for i in range(seg))];m.m+=[mat]*2
def spin(m,o,d,prof,seg=24,mat=0,hexa=False,phase=0.,**at):
    """render script"""
    u,w,d=frame(d);p=np.array(prof,float);a=np.linspace(0,TAU,seg,endpoint=False)+phase;k=np.ones(seg)
    if hexa: k=1/np.cos((np.linspace(0,TAU,seg,endpoint=False)+1e-9)%(PI/3)-PI/6)
    m.grid(np.asarray(o,float)+p[:,None,0:1]*d+p[:,None,1:2]*k[None,:,None]*(np.cos(a)[None,:,None]*u+np.sin(a)[None,:,None]*w),cu=True,mat=mat,**at)
def box(m,c,size,b=.003,mat=0,rot=None,**at):
    """render script"""
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=size,verts=bm.verts);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=b,segments=2,affect='EDGES',profile=.6)
    bm.verts.index_update();v=np.array([q.co for q in bm.verts]);v=v@np.array(rot).T if rot is not None else v;m.add(v+np.array(c),[[q.index for q in f.verts] for f in bm.faces],mat,**at);bm.free()

_P=np.array([(0,R),(.02,R-.0002),(.04,R-.0007),(.06,R-.0016),(.08,R-.0032),(.092,R-.0049),(.1005,.3738),(.1065,.3680),(.1108,.3590),(.1135,.3480),(.1158,.3340),(.1172,.3180),(.1175,.3020),(.1166,.2860),(.1144,.2720),(.1105,.2600),(.1058,.2530),(.1005,.2490),(.0965,.2468),(.0951,.2400),(.0950,.2300)])
def _spline(P,n=600):
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];Q=np.vstack([[-P[1,0],P[1,1]],P,2*P[-1]-P[-2]]);T=np.r_[-t[1],t,2*t[-1]-t[-2]];d=(Q[2:]-Q[:-2])/(T[2:]-T[:-2])[:,None]
    s=np.linspace(0,t[-1],n);i=np.clip(np.searchsorted(t,s,'right')-1,0,len(t)-2);h=(t[i+1]-t[i]);u=((s-t[i])/h)[:,None];h=h[:,None]
    return s,P[i]*(2*u**3-3*u**2+1)+d[i]*h*(u**3-2*u**2+u)+P[i+1]*(-2*u**3+3*u**2)+d[i+1]*h*(u**3-u**2)
_S,_Q=_spline(_P);_T=np.gradient(_Q,axis=0);_T/=np.linalg.norm(_T,axis=1)[:,None]
def prof(s,h=0.):
    """render script"""
    a=np.abs(s);g=np.where(np.asarray(s)<0,-1,1);x,r=(np.interp(a,_S,_Q[:,i]) for i in (0,1));tx,tr=(np.interp(a,_S,_T[:,i]) for i in (0,1));return g*(x-tr*h),r+tx*h
def s_of_r(r): k=_Q[:,1]<=r;return _S[np.argmax(k)]
SE=s_of_r(.3530)
GROOVE=[(-.0525,.0082),(-.0175,.0092),(.0185,.0092),(.0530,.0078)]
def ribs():
    e=[-SE]
    for c,w in GROOVE:e+=[c-w/2,c+w/2]
    e.append(SE);return [(e[i],e[i+1]) for i in range(0,len(e),2)]
PIT=np.array([1.,1.1,.9,1.,.88,1.12,1.02,.9,1.08,1.]);PIT=PIT/PIT.sum()*TILE;PST=np.r_[0,np.cumsum(PIT)[:-1]]
PH=[.10,.42,.0,.58,.16]
def sweep(s):
    """render script"""
    a=np.abs(s)/.1;return .034*np.minimum(a,1.25)**1.25+.0035*np.sin(np.asarray(s)*62)
def zig(s): t=(np.asarray(s)/.0108)%1;return .0011*(4*np.abs(t-.5)-1)
def fade(s,a=.107,b=SE): t=np.clip((b-np.abs(s))/(b-a),0,1);return t*t*(3-2*t)
def columns(k,p0=0,lod=False):
    """render script"""
    C=[]
    for p,st in zip(PIT,PST):
        o=st+PH[k]*p;mid=k==2;wl,dl=(.0018,.0050) if mid else ((.0050,.0060) if k in(1,3) else (.0058,.0064))
        b=.0004 if mid else .0008
        C+=[(o-wl/2-b,0,0),(o-wl/2,-b,0),(o-wl/2+wl*.18,-dl,0),(o+wl/2-wl*.18,-dl,0),(o+wl/2,-b,0),(o+wl/2+b,0,0)]
        if not lod:
            for f in ((.27,.5,.75) if k!=2 else (.25,.5,.75)):
                c=o+f*p;C+=[(c-.00038,0,1),(c,-.0056,1),(c+.00038,0,1)]
    return np.array(C)
def tread(m,lod=False):
    for k,(s0,s1) in enumerate(ribs()):
        C=columns(k,lod=True);C=C[np.argsort(C[:,0])];u=np.concatenate([C[:,0]+i*TILE for i in range(NPER)]);d=np.tile(C[:,1],NPER);sp=np.tile(C[:,2],NPER)
        L=k==0;H=k==4;lo=s0 if not L else -SE;hi=s1 if not H else SE
        inner=np.linspace(lo+.0014,hi-.0014,(6 if k in(0,4) else 3))[1:-1] if not lod else np.array([(lo+hi)/2]) if k in(1,2,3) else np.linspace(lo,hi,4)[1:-1]
        rows=[]
        if not L: rows+=[(lo,-9),(lo+.0007,-.0007),(lo+.0014,0)]
        else: rows+=[(lo,0)]
        rows+=[(q,0) for q in inner]
        if not H: rows+=[(hi-.0014,0),(hi-.0007,-.0007),(hi,-9)]
        else: rows+=[(hi,0)]
        P=[];Z=[];D=[]
        for q,t in rows:
            f=fade(q)*np.where(sp>0,fade(q,.098,.116),1.);h=np.full(len(d),-GD) if t<-1 else np.minimum(t,d*f)
            x,r=prof(q,h);a=(u+sweep(q)+np.where(sp>0,zig(q)*fade(q,.098,.116),0.))/R;P.append(pol(x,r,a));Z.append(np.clip(1+h/.0012,0,1)*(abs(q)<.103));D.append(np.clip(-h/GD,0,1))
        m.grid(P,cu=True,flip=True,top=np.array(Z),deep=np.array(D),arc=np.array([[q]*len(u) for q,_ in rows]),drop=np.array([[R-min(R,prof(min(abs(q),.1))[1])]*len(u) for q,_ in rows]))

    for c,w in GROOVE:
        q=np.linspace(c-w/2-.0002,c+w/2+.0002,4);n=96;a=np.arange(n)/n*TAU;h=np.full((4,n),-GD-.0003);h[1:3]-=.0005
        if not lod:
            a2=[];b2=[]
            for i in range(NPER):
                z=i*TAU/NPER+.30+sweep(c)/R;a2+=[z-.0075/R,z-.006/R,z+.006/R,z+.0075/R];b2+=[0,1,1,0]
            o=np.argsort(np.r_[a%TAU,np.array(a2)%TAU]);aa=np.r_[a%TAU,np.array(a2)%TAU][o];bb=np.r_[np.zeros(n),b2][o]
            for i in range(NPER):
                z=(i*TAU/NPER+.30+sweep(c)/R)%TAU;bb[np.abs((aa-z+PI)%TAU-PI)<.0061/R]=1
            a=aa;h=np.repeat(h[:,:1],len(a),1)+bb[None]*.0019
        x,r=prof(q[:,None],h);m.grid(pol(x,r,a[None]),cu=True,flip=True,deep=1.,drop=R-prof(c)[1])
def sipe_image():
    """render script"""
    im=bpy.data.images.get('HW_sipes')
    if im: return im
    W,H,q=2048,1024,2;u=(np.arange(W*q)+.5)/(W*q)*TILE;s=((np.arange(H*q)+.5)/(H*q)-.5)*SIW;h=height(u[None],s[:,None],True).reshape(H,q,W,q).mean((1,3));g=np.clip(1+h/.0056,0,1).astype('f');px=np.ones((H,W,4),'f');px[...,:3]=g[...,None]
    im=bpy.data.images.new('HW_sipes',W,H,is_data=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(px.ravel());f=os.path.join(bpy.app.tempdir,'HW_sipes.jpg');im.file_format='JPEG';im.save(filepath=f,quality=88);bpy.data.images.remove(im)
    im=bpy.data.images.load(f);im.name='HW_sipes';im.colorspace_settings.name='Non-Color';im.pack();im.filepath='//HW_sipes.jpg';return im
def sidewall(m,sg,seg,full=True):
    rr=[.3545,.3535,.3522,.3514,.3490,.3462,.3456,.3448,.3442,.3380,.3310,.3230,.3150,.3070,.2990,.2928,.2922,.2914,.2908,.2865,.2810,.2765,.2725,.2705,.2680,.2652,.2632,.2600,.2560,.2525,.2490,.2468,.2400,.2320]
    hh={.3535:.0009,.3522:.0009,.3514:.0001,.3456:.0007,.3448:.0007,.2922:.0006,.2914:.0006,.2725:.0003,.2705:.0026,.2680:.0032,.2652:.0026,.2632:.0004,.3545:-.0006}
    if not full: rr=rr[:4]+[r for r in rr[4:] if r in(.3380,.3230,.3070,.2865,.2705,.2652,.2632,.2525,.2490,.2468,.2320)]
    s=np.array([s_of_r(r) for r in rr])*sg;h=np.array([hh.get(r,0.) for r in rr]);x,r=prof(s,h);a=np.arange(seg)/seg*TAU
    m.grid(pol(x[:,None],r[:,None],a[None]),cu=True,flip=sg>0,side=1.,drop=R-prof(.1)[1])
FONT={}
def font(p):
    if p not in FONT: FONT[p]=bpy.data.fonts.load(p) if os.path.exists(p) else None
    return FONT[p]
F1='/usr/share/fonts/opentype/inter/InterDisplay-BoldItalic.otf';F2='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
def text(m,sg,s,size,a0,rc,raise_=.0006,f=F2,res=1,sp=1.12,sx=1.,extra=None):
    """render script"""
    bm=bmesh.new();me=None
    if s:
        c=bpy.data.curves.new('t','FONT');c.body=s;c.size=size/.72;c.align_x='CENTER';c.space_character=sp;c.resolution_u=res;c.extrude=1.;c.dimensions='2D';c.fill_mode='BOTH'
        if font(f): c.font=font(f)
        o=bpy.data.objects.new('t',c);bpy.context.scene.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();dg.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));bpy.data.objects.remove(o);bpy.data.curves.remove(c)
        bm.from_mesh(me);bpy.data.meshes.remove(me)
    if extra: extra(bm)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.normal.z<-.5],context='FACES_ONLY')
    xs=[q.co.x for q in bm.verts];st=.014
    if size>.011:
        for y in np.arange(.0065,size-.002,.0065): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,y,0),plane_no=(0,1,0))
        for x in np.arange(min(xs)+st,max(xs),st): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(x,0,0),plane_no=(1,0,0))
    bm.verts.index_update();V=np.array([q.co for q in bm.verts]);top=V[:,2]>0
    r=rc+V[:,1]-size/2;ss_=np.interp(-r,-_Q[60:,1],_S[60:]);x,r2=prof(ss_,np.where(top,raise_,-.0004));a=math.radians(a0)-sg*V[:,0]*sx/rc
    P=pol(x,r2,a);P[:,0]*=1.;FF=[[q.index for q in f.verts] for f in bm.faces]
    m.add(P*np.array([sg,1,1]),FF,side=1.,txt=np.where(top,1.,.0),drop=R-prof(.1)[1]);bm.free()
def _poly(bm,pts,z=1.):
    b=[bm.verts.new((*p,-z)) for p in pts];t=[bm.verts.new((*p,z)) for p in pts];bm.faces.new(t);n=len(pts)
    for i in range(n): bm.faces.new((b[i],b[(i+1)%n],t[(i+1)%n],t[i]))
def _bar(bm,a,b,w):
    a=np.array(a);b=np.array(b);d=(b-a)/np.linalg.norm(b-a);n=np.array([-d[1],d[0]])*w/2;_poly(bm,[a-n,b-n,b+n,a+n])
def snow(bm):
    """render script"""
    o=[(-.0095,0),(-.0072,.0062),(-.0050,.0040),(0,.0150),(.0050,.0040),(.0072,.0062),(.0095,0)]
    for i in range(6): _bar(bm,o[i],o[i+1],.0007)
    _bar(bm,(-.0095,0),(.0095,0),.0007)
    for i in range(3): t=i*PI/3+PI/2;d=np.array([math.cos(t),math.sin(t)])*.0032;_bar(bm,np.array([0,.0050])-d,np.array([0,.0050])+d,.0006)
def arrow(sg):
    def f(bm):
        g=sg
        p=[(-.022,.0035),(.012,.0035),(.012,.0005),(.023,.0060),(.012,.0115),(.012,.0085),(-.022,.0085)]
        _poly(bm,p if g>0 else [(-x,y) for x,y in p[::-1]])
    return f
def tri(bm): _poly(bm,[(-.0028,0),(.0028,0),(0,.0046)])
def letters(m,sg):
    T=lambda *a,**k:text(m,sg,*a,**k)
    T('HALVERK',.0270,90,.3225,raise_=.0009,f=F1,res=2,sx=1.28)
    T('HALVERK',.0270,270,.3225,raise_=.0009,f=F1,res=2,sx=1.28)
    T('NORDSKAR 4S',.0130,22,.3260,raise_=.0007,f=F1,sx=1.12);T('NORDSKAR 4S',.0130,202,.3260,raise_=.0007,f=F1,sx=1.12)
    T('235/65R18  106H',.0150,152,.3240,raise_=.0008,sx=1.05);T('235/65R18  106H',.0150,332,.3240,raise_=.0008,sx=1.05)
    T('M+S',.0085,178,.3215,raise_=.0006);T('',.015,186,.3240,raise_=.0006,extra=snow);T('M+S',.0085,358,.3215);T('',.015,6,.3240,extra=snow)
    k=dict(raise_=.00042,res=1,sp=1.16)
    T('DOT 4XK 7HRV2 WQ3819',.0062,318,.2985,**k)
    T('MAX LOAD 950 kg (2094 LBS)  AT 350 kPa (51 PSI) MAX PRESS',.0042,90,.2850,**k)
    T('TREADWEAR 480  TRACTION A  TEMPERATURE A',.0042,205,.2850,**k)
    T('TREAD: 2 POLYESTER + 2 STEEL + 1 POLYAMIDE   SIDEWALL: 2 POLYESTER',.0036,322,.2850,**k)
    T('TUBELESS   RADIAL   REINFORCED SHOULDER',.0045,222,.3000,**k);T('ROTATION',.0050,48,.3000,**k);T('',.012,60 if sg>0 else 36,.3000,raise_=.0006,extra=arrow(sg))
    for i in range(NPER): T('',.005,(i*60+17.2) if sg>0 else 180-(i*60+17.2),.3490,raise_=.0006,extra=tri)
def hairs(m,rng,n=110):
    """render script"""
    for i in range(n):
        side=1 if rng.random()<.7 else -1;s=side*(rng.choice([.1075,.1165,.128,.1655,.198])+rng.normal(0,.0006));a=rng.integers(0,72)*TAU/72+rng.normal(0,.003);L=rng.uniform(.0015,.0068)*(.55 if abs(s)<.112 else 1)
        x,r=prof(s,-.0003);x2,r2=prof(s,L);p=pol(x,r,a);e=pol(x2,r2,a);b=rng.normal(0,.35,3)*L;q=[p,p*.45+e*.55+b*.3,e+b]
        tube(m,q,[.00045,.0004,.00022],3,cap=False,side=1.,drop=R-prof(.1)[1])
def stones(m,rng,n=9):
    """render script"""
    for i in range(n):
        c,w=GROOVE[rng.integers(0,4)];b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=1,radius=1);x,r=prof(c+rng.normal(0,.0005),-GD+.0022);a=rng.uniform(0,TAU);p=pol(x,r,a)
        b.verts.index_update();v=np.array([q.co for q in b.verts])*rng.uniform(.75,1.15,(len(b.verts),3))*np.array([w*.5,.0036,.0028]);m.add(v+p,[[q.index for q in f.verts] for f in b.faces],stone=1.,drop=R-prof(c)[1]);b.free()
def tyre_mesh(sg,lod=False):
    if lod:
        m=M();q=np.array([-.165,-.13,-.098,-.05,.05,.098,.13,.165]);x,r=prof(q);lathe(m,np.stack([x,r],1),40,flip=True,top=[0,0,1,1,1,1,0,0],side=[1,1,0,0,0,0,1,1]);me=m.mesh('HW_tyre_LOD_'+('R' if sg>0 else 'L'),[mat('HW_tyre')],mirror=sg<0,ang=50)
        v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);me.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',v);return me
    n='HW_tyre_'+('R' if sg>0 else 'L')+('_LOD' if lod else '');m=M();tread(m,lod);sidewall(m,1,72 if lod else 128,not lod);sidewall(m,-1,48 if lod else 80,False)
    if not lod: rng=np.random.default_rng(18);hairs(m,rng);stones(m,rng)
    if sg<0: m.v=[v*np.array([-1,1,1]) for v in m.v];m.f=[q[::-1] for q in m.f]
    if not lod: letters(m,sg)
    me=m.mesh(n,[mat('HW_tyre')],ang=32);v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);me.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',v);return me

def squash_group():
    """render script"""
    t=bpy.data.node_groups.get('HW_squash')
    if t: return t
    t=bpy.data.node_groups.new('HW_squash','GeometryNodeTree');I=t.interface
    I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('不转的参考点',in_out='INPUT',socket_type='NodeSocketObject');I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=t.nodes;Lk=t.links.new;cnt=[0]
    def n(k,**kw):
        q=N.new(k);cnt[0]+=1;q.location=((cnt[0]%10)*180,-(cnt[0]//10)*220)
        for a,b in kw.items(): setattr(q,a,b)
        return q
    def put(s,v):
        if hasattr(v,'is_output'): Lk(v,s)
        else: s.default_value=v
    def mt(op,*a):
        q=n('ShaderNodeMath',operation=op)
        for i,v in enumerate(a): put(q.inputs[i],v)
        return q.outputs[0]
    def mr(v,a,b,c,d):
        q=n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,x in enumerate((v,a,b,c,d)): put(q.inputs[i],x)
        return q.outputs[0]
    gi=n('NodeGroupInput');go=n('NodeGroupOutput');oi=n('GeometryNodeObjectInfo',transform_space='RELATIVE');Lk(gi.outputs[1],oi.inputs['Object'])
    si=n('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT');po=n('GeometryNodeInputPosition');Lk(oi.outputs['Geometry'],si.inputs['Geometry']);Lk(po.outputs[0],si.inputs['Value']);sx=n('ShaderNodeSeparateXYZ')

    inv=n('FunctionNodeInvertMatrix');Lk(oi.outputs['Transform'],inv.inputs[0]);tp0=n('FunctionNodeTransformPoint');Lk(si.outputs[0],tp0.inputs[0]);Lk(inv.outputs[0],tp0.inputs[1]);Lk(tp0.outputs[0],sx.inputs[0])
    d=sx.outputs[2];v=mt('DIVIDE',d,SINK)
    tp=n('FunctionNodeTransformPoint');Lk(po.outputs[0],tp.inputs[0]);Lk(inv.outputs[0],tp.inputs[1]);s=n('ShaderNodeSeparateXYZ');Lk(tp.outputs[0],s.inputs[0]);x,y,z=s.outputs
    r=mt('SQRT',mt('ADD',mt('MULTIPLY',y,y),mt('MULTIPLY',z,z)));cs=mt('DIVIDE',mt('MULTIPLY',z,-1.),mt('MAXIMUM',r,.01));th=mt('ARCCOSINE',mt('MINIMUM',mt('MAXIMUM',cs,-1.),1.))
    dr=n('GeometryNodeInputNamedAttribute',data_type='FLOAT');dr.inputs[0].default_value='drop';dp=next(o for o in dr.outputs if o.name=='Attribute' and o.enabled)
    own=mt('SUBTRACT',R,dp);grow=mt('ADD',own,mt('MULTIPLY',d,mr(th,.45,1.75,1.,0.)));plane=mt('DIVIDE',R,mt('MAXIMUM',cs,.05))
    surf=mt('SMOOTH_MIN',grow,plane,mt('MULTIPLY',v,.0025));dl=mt('SUBTRACT',surf,own)
    sr=mr(r,.250,.352,0.,1.);r2=mt('ADD',r,mt('MULTIPLY',dl,sr));k=mt('DIVIDE',r2,mt('MAXIMUM',r,.01))
    bell=mt('MULTIPLY',mr(r,.247,.300,0.,1.),mr(r,.310,.374,1.,.12));bx=mt('MULTIPLY',mt('MULTIPLY',mt('MULTIPLY',v,BULGE),bell),mr(th,.10,.85,1.,0.))
    x2=mt('ADD',x,mt('MULTIPLY',bx,mt('MULTIPLY',mr(mt('ABSOLUTE',x),.02,.10,0.,1.),mt('SIGN',x))))
    c=n('ShaderNodeCombineXYZ');put(c.inputs[0],x2);put(c.inputs[1],mt('MULTIPLY',y,k));put(c.inputs[2],mt('MULTIPLY',z,k));tb=n('FunctionNodeTransformPoint');Lk(c.outputs[0],tb.inputs[0]);Lk(oi.outputs['Transform'],tb.inputs[1])
    sp=n('GeometryNodeSetPosition');Lk(gi.outputs[0],sp.inputs['Geometry']);Lk(tb.outputs[0],sp.inputs['Position']);Lk(sp.outputs[0],go.inputs[0]);return t

NS=10;RI,RO=.084,.2115
def _sst(t): t=min(max(t,0.),1.);return t*t*(3-2*t)
def xf(r): t=np.clip((np.asarray(r)-.088)/(RO-.088),0,1.05);return .0620+.0315*t**1.35
def dep(r): t=np.clip((np.asarray(r)-RI)/(RO-RI),0,1);return .029-.010*t
def spokes(m,lod=False):
    """render script"""
    L0,L1=.016,.026;k=5 if lod else 8;full=lambda r:PI/NS*r
    base=lambda r:.0098+.0030*np.cos((r-RI)/(RO-RI)*PI)**2+.0016*(r-RI)/(RO-RI)
    ph=np.linspace(PI/2,0,k);rows=[]
    for p in ph: r=RI+L0*(1-math.sin(p));rows.append((r,base(r)+(full(r)-base(r))*(1-math.cos(p))))
    for r in np.linspace(RI+L0,RO-L1,4 if lod else 6)[1:-1]: rows.append((r,base(r)))
    for p in ph[::-1]: r=RO-L1+L1*math.sin(p);rows.append((r,base(r)+(full(r)-base(r))*(1-math.cos(p))))
    q=np.array(rows);t=np.gradient(q,axis=0);t[0]=(1e-9,-1);t[-1]=(1e-9,1);t/=np.linalg.norm(t,axis=1)[:,None];nrm=np.stack([-t[:,1],t[:,0]],1)
    b=.0026;E=[(-b,0.),(-b*.45,-b*.16),(-b*.10,-b*.62),(.0002,-b*1.15)] if not lod else [(-b*.7,0),(0,-b*.8)]
    G1,G2=.0020,.0044;P=[];A=[]
    ring0=.0785;ring1=.2165
    def line(r,hw,n,c):
        """render script"""
        gd=.0022*_sst((r-RI-.010)/.022)*_sst((RO-.010-r)/.030);o=[(r,0.,xf(r)-gd),(r,G1,xf(r)-gd),(r,G2,xf(r))];X=xf(r)
        for e,h in E: rr=r+n[0]*e;yy=full(rr) if hw>full(r)-1e-7 else min(hw+n[1]*e,full(rr));o.append((rr,yy,xf(rr)+h))
        d=dep(r)
        for e,h in ((.0012,-d*.6),(.0022,-d+.002),(.0006,-d)): rr=r+n[0]*e;yy=full(rr) if hw>full(r)-1e-7 else min(hw+n[1]*e,full(rr));o.append((rr,yy,xf(rr)+h))
        o.append((r,0.,X-d));return o
    Lp=[line(r,hw,n,1) for (r,hw),n in zip(q,nrm)];nc=len(Lp[0]);ne=3+len(E)-1
    def solid(r,like):
        y=[0,G1,G2];o=[(r,v,xf(r)) for v in y]+[(r,full(r),xf(r))]*(len(E))+[(r,full(r),xf(r)-dep(r))]*3+[(r,0,xf(r)-dep(r))];return o
    rowsP=[solid(ring0,0)]+Lp+[solid(ring1,0)]
    for sgn in (1,-1):
        for i in range(NS):
            c=i*TAU/NS+PI/2;V=[];F=[];mc=[];dt=[]
            for o in rowsP:
                for j,(r,y,x) in enumerate(o): V.append(pol(x,r,c+sgn*y/r));mc.append(1. if 2<=j<=3 else float(np.clip(1-(xf(r)-x)/.0022,0,1)) if j<2 else 0.);dt.append(.12 if j<=ne else .75)
            n=len(rowsP)
            for a in range(n-1):
                for j in range(nc-1):
                    if a in(0,n-2) and 3<=j<nc-2:
                        if not(a==0 and j==3 and False): continue
                    f=(a*nc+j,a*nc+j+1,(a+1)*nc+j+1,(a+1)*nc+j);F.append(f if sgn>0 else f[::-1])
            m.add(np.array(V),F,mach=np.array(mc),dirt=np.array(dt))
def hubface(m):
    """render script"""
    r0=.0785;cr=.0345;xh=float(xf(r0));B=[];ed=[]
    def ring(c,r,n,ph=0): i0=len(B);B.extend([(c[0]+r*math.cos(ph+TAU*i/n),c[1]+r*math.sin(ph+TAU*i/n)) for i in range(n)]);ed.extend([(i0+i,i0+(i+1)%n) for i in range(n)])
    a=[]
    for i in range(NS):
        c=i*TAU/NS+PI/2
        for y in (-PI/NS*r0,-.0044,-.0020,0,.0020,.0044): a.append(c+y/r0)
    B.extend([(r0*math.cos(t),r0*math.sin(t)) for t in a]);n=len(B);ed.extend([(i,(i+1)%n) for i in range(n)]);ring((0,0),cr,48);H=[(.05715*math.cos(PI/2+i*TAU/5),.05715*math.sin(PI/2+i*TAU/5)) for i in range(5)]
    for h in H: ring(h,.0147,20)
    v,e,f,*_=delaunay_2d_cdt([Vector(p) for p in B],ed,[],0,1e-7);F=[]
    for q in f:
        c=sum((v[i] for i in q),Vector((0,0)))/3
        if c.length<r0 and c.length>cr*.998 and all((c-Vector(h)).length>.0146 for h in H): F.append(tuple(q))
    m.add([(xh,p.x,p.y) for p in v],F,mach=1.,dirt=.12)
    for h in H: spin(m,(0,*h),(1,0,0),[(xh,.0147),(xh-.0007,.0141),(xh-.0016,.0137),(.0445,.0133),(.0440,.0125),(.0440,.004)],20,dirt=.8)
    lathe(m,[(.0445,.0335),(xh-.001,.0338),(xh,cr)],48,dirt=.5)
RIM=[(None,.2165,1),(-.0014,.2172,.6),(-.0014,.2182,.6),(.0004,.2192,.3),(.0965,.2235,.1),(.1006,.2300,.05),(.1040,.2362,0),(.1062,.2410,0),(.1070,.2440,0),(.1062,.2460,0),(.1040,.2465,0),(.1005,.2459,.1),(.0972,.2440,.3),(.0955,.2400,.4),(.0951,.2290,.5),(.0900,.2275,.5),(.078,.2262,.5),(.062,.2120,.5),(-.004,.2110,.5),(-.022,.2235,.5),(-.090,.2280,.5),(-.0951,.2292,.5),(-.0955,.2400,.6),(-.0980,.2450,.6),(-.1030,.2466,.6),(-.1062,.2450,.6),(-.1066,.2410,.7),(-.1040,.2360,.8),(-.0990,.2280,.9),(-.0930,.2235,1),(-.030,.2185,1),(-.012,.2062,1),(.0560,.2062,1),(.0660,.2080,1),(None,.2166,.9)]
def rim_mesh(sg,lod=False):
    if lod:
        m=M();lathe(m,[(.094,.206),(.1065,.243),(.095,.246)],40,mach=[.6,1,0]);lathe(m,[(.03,.200),(-.05,.200)],24,dirt=1.);lathe(m,[(.020,.200),(.020,.0001)],20,dirt=1.);lathe(m,[(.062,.0001),(.062,.078),(.035,.082)],20,flip=True,mach=[1,1,0])
        for i in range(NS):
            c=i*TAU/NS+PI/2;V=[pol(x,r,c+y/r) for r,w,x in((.075,.016,.062),(.150,.010,float(xf(.15))),(.212,.017,float(xf(.21)))) for y,x in((-w,x-.022),(-w,x),(w,x),(w,x-.022))]
            m.add(V,[(a*4+j,a*4+j+1,a*4+j+5,a*4+j+4) for a in(0,1) for j in range(3)],mach=[0,1,1,0]*3,dirt=[.8,.1,.1,.8]*3)
        return m.mesh('HW_rim_LOD_'+('R' if sg>0 else 'L'),[mat('HW_alloy')],mirror=sg<0,ang=30,fix=False)
    m=M();spokes(m,lod);X=float(xf(.2165));rng=np.random.default_rng(3)
    if not lod: hubface(m)
    else: lathe(m,[(.062,.0785),(.062,.02)],30,mach=1.)
    p=[];d=[]
    for x,r,k in RIM: p.append((X if (x is None and k==1) else X-float(dep(.2165)) if x is None else X+x if abs(x)<.0021 else x,r));d.append(k)
    n=60 if lod else 88;a=np.arange(n)/n*TAU+PI/2;P=np.array(p);Q=pol(P[:,0:1],P[:,1:2],a[None])
    if not lod:
        for c,w,h in ((.6,.10,.0011),(.86,.035,.0016),(3.9,.16,.0008),(5.2,.025,.0013)):
            g=np.exp(-(((a-c+PI)%TAU-PI)/w)**2)*(.55+.45*rng.random(n))*h
            for j,kk in ((7,.5),(8,1),(9,.9),(10,.4)): Q[j,:,0]-=g*kk
    m.grid(Q,cu=True,flip=False,dirt=np.array(d)[:,None],lip=np.array([1. if 6<=i<=10 else 0. for i in range(len(p))])[:,None],mach=np.array([1. if i in(0,3,4,5,6) else 0. for i in range(len(p))])[:,None])
    return m.mesh('HW_rim_'+('R' if sg>0 else 'L')+('_LOD' if lod else ''),[mat('HW_alloy')],mirror=sg<0,ang=30,weld=2e-6,wn=True)
def rimbits_mesh(sg):
    """render script"""
    m=M();xh=float(xf(.07))
    lathe(m,[(xh+.0052,0.0001),(xh+.0050,.010),(xh+.0042,.0190),(xh+.0036,.0225),(xh+.0026,.0230),(xh+.0026,.0242),(xh+.0034,.0248),(xh+.0022,.0300),(xh+.0004,.0325),(xh-.0018,.0333),(.046,.0333)],44,flip=True,mach=.0,dirt=.15)
    for i in range(5):
        t=PI/2+i*TAU/5;o=(.044,.05715*math.cos(t),.05715*math.sin(t));spin(m,o,(1,0,0),[(0,.0122),(.0016,.0122),(.0022,.0118)],24,mat=1)
        ph=i*1.7;w=.0104;spin(m,o,(1,0,0),[(.0020,w),(.0125,w)],24,mat=1,hexa=True,phase=ph);u=np.linspace(0,1,6)

        spin(m,o,(1,0,0),[(.0125,w),(.0138,w*.985),(.0146,w*.93)],24,mat=1,hexa=True,phase=ph);spin(m,o,(1,0,0),[(.0144,w*1.02),(.0156,w*.90),(.0168,w*.64),(.0174,w*.32),(.0175,.0001)],24,mat=1)

    t=PI/2+PI/NS;e=np.array([0,math.cos(t),math.sin(t)]);o=np.array([.083,0,0])+e*.2215;d=np.array([.80,0,0])-e*.60
    spin(m,o,d,[(-.006,.0078),(0,.0076),(.003,.0066),(.012,.0054),(.024,.0050),(.0245,.0042)],16,mat=2)
    spin(m,o,d,[(.0245,.0042),(.0250,.0047),(.0345,.0047),(.0352,.0042),(.0353,.0001)],18,mat=1)

    a=np.linspace(4.05,4.05+.040/.24,10);pr=np.array([(.0935,.2355),(.0990,.2330),(.1040,.2370),(.1078,.2432),(.1072,.2468),(.1045,.2478),(.1035,.2466)]);b=m.grid(pol(pr[:,0:1],pr[:,1:2],a[None]),mat=3,flip=False)
    for k in (0,9): m.f.append(tuple(b+j*10+k for j in range(len(pr)))[::1 if k else -1]);m.m.append(3)

    for i in range(6): t=1.2+i*.095;box(m,pol(-.045,.2140,t),(.018,.018,.0035),.0007,mat=3,rot=np.array([[1,0,0],[0,-math.sin(t),math.cos(t)],[0,math.cos(t),math.sin(t)]]).T)
    return m.mesh('HW_rimbits_'+('R' if sg>0 else 'L'),[mat('HW_alloy'),mat('HW_nut'),mat('H_rubber'),mat('HW_iron')],mirror=sg<0,ang=32,wn=True)

DX0,DX1=-.002,-.030;DR0,DR1=.094,.163
def disc_mesh(sg):
    m=M();NH=12
    holes=[(r,(k+o)*TAU/NH) for k in range(NH) for r,o in ((.108,0),(.122,.27),(.136,.54),(.150,.81))]
    B=[];ed=[]
    def ring(cx,cy,r,n): i0=len(B);B.extend([(cx+r*math.cos(TAU*i/n),cy+r*math.sin(TAU*i/n)) for i in range(n)]);ed.extend([(i0+i,i0+(i+1)%n) for i in range(n)])
    ring(0,0,DR1-.001,88);ring(0,0,DR0,60);H=[(r*math.cos(t),r*math.sin(t)) for r,t in holes]
    for h in H: ring(*h,.0042,10)
    v,e,f,*_=delaunay_2d_cdt([Vector(p) for p in B],ed,[],0,1e-7);hv=np.array(H);F=[]
    for q in f:
        c=sum((v[i] for i in q),Vector((0,0)))/3
        if DR0*.999<c.length<DR1 and np.min(np.hypot(hv[:,0]-c.x,hv[:,1]-c.y))>.0041: F.append(tuple(q))
    for x,s in ((DX0,1),(DX1,-1)):
        m.add([(x,p.x,p.y) for p in v],F if s>0 else [q[::-1] for q in F])
        for h in H: spin(m,(x-s*.0095 if s>0 else x,*h),(1,0,0),[(0,.0038),(.0089,.0038),(.0095,.0042)] if s>0 else [(0,.0042),(.0095,.0042)],10,phase=0.)
        w=.0095;lathe(m,[(x,DR1-.001),(x-s*.001,DR1),(x-s*w,DR1),(x-s*w,DR0+.004),(x,DR0)],88,flip=s<0)
    for i in range(32):
        t=i*TAU/32;e=np.array([0,math.cos(t),math.sin(t)]);n=np.array([0,-e[2],e[1]]);p=[e*(DR0+.005)-n*.0022,e*(DR0+.005)+n*.0022,e*(DR1-.004)+n*.0022,e*(DR1-.004)-n*.0022];V=[q+np.array([x,0,0]) for x in(-.0112,-.0208) for q in p];m.add(V,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    lathe(m,[(.0325,.030),(.0325,.0735),(.0315,.0765),(.0290,.0775),(.004,.0790),(-.001,.0810),(-.002,.0940)],96,flip=True,hat=1.);lathe(m,[(-.0115,.0940),(-.006,.0830),(.000,.0745),(.027,.0730),(.027,.030)],64,flip=False,hat=1.)
    lathe(m,[(-.075,.0001),(-.075,.030),(-.045,.036),(-.040,.058),(-.004,.060),(.0,.050),(.0320,.034),(.0540,.0320),(.0540,.0240),(.048,.0235),(.048,.0001)],48,flip=False,hat=1.)
    return m.mesh('HW_disc_'+('R' if sg>0 else 'L'),[mat('HW_disc')],mirror=sg<0,ang=30,weld=1e-6,wn=True)
def caliper_mesh(sg,front=True):
    """render script"""
    m=M();c=PI-.10 if front else PI-.55;hw=.40 if front else .32
    out=[(-.0330,.1675),(-.0010,.1675),(-.0010,.1060),(.0050,.1000),(.0200,.1010),(.0262,.1080),(.0290,.1500),(.0262,.1780),(.0180,.1868),(-.0550,.1885),(-.0660,.1800),(-.0720,.1600),(-.0720,.1120),(-.0660,.1020),(-.0400,.1010),(-.0335,.1070)]
    P=np.array(out);cx=P.mean(0);T=np.r_[-1,-.985,-.93,np.linspace(-.8,.8,25),.93,.985,1];S=[]
    for t in T:
        k=1-.0 if abs(t)<.9 else (.985 if abs(t)<.95 else .955 if abs(t)<.99 else .90);q=P.copy();ctr=np.array([[-.045 if x<-.0166 else .013,.145] for x,_ in P]);q=ctr+(P-ctr)*k
        if abs(t)>.9: q[:,0]=np.where((P[:,0]>-.0335)&(P[:,0]<0),P[:,0],q[:,0])
        rib=.0026*_sst((.17-abs(abs(t)-.42))/.05);q[6:9]+=np.array([[rib,0],[rib,rib],[0,rib]]);S.append(pol(q[:,0],q[:,1],c+t*hw))
    b=m.grid(np.array(S),cv=False,cu=True,mat=0);n=len(out);m.f+=[tuple(b+i for i in range(n)),tuple(b+(len(T)-1)*n+i for i in range(n))[::-1]];m.m+=[0,0]
    for x0,x1 in ((-.0013,.0008-.0013),):pass
    for sx_ in (1,-1):
        x=DX0+.0060 if sx_>0 else DX1-.0060;a=np.linspace(c-hw*1.07,c+hw*1.07,16);pr=[(x-.0055,.1080),(x+.0055,.1080),(x+.0055,.1600),(x-.0055,.1600)]
        b=m.grid(pol(np.array(pr)[:,0:1],np.array(pr)[:,1:2],a[None]),cv=True,mat=3);m.f+=[tuple(b+j*16+k for j in range(4)) for k in(0,15)];m.m+=[3,3]
    for t in (-1,1):
        a=c+t*hw*1.16;p=pol(-.050,.150,a);e=pol(0,1,a);rot=np.array([[1,0,0],[0,e[1],-e[2]],[0,e[2],e[1]]]);box(m,p+np.array([.010,0,0]),(.074,.052,.020),.004,mat=1,rot=rot);box(m,pol(-.066,.118,c+t*hw*.95),(.016,.075,.034),.004,mat=1,rot=rot)
        q=pol(-.085,.158,a);spin(m,q,(1,0,0),[(0,.0001),(0,.0085),(.008,.0085)],18,mat=1,hexa=True);spin(m,q+np.array([.008,0,0]),(1,0,0),[(0,.0075),(.002,.0098),(.004,.0076),(.006,.0098),(.008,.0076),(.010,.0098),(.012,.0070)],16,mat=2)
    p=pol(-.066,.172,c-hw*.45);spin(m,p,(-1,0,0),[(-.01,.0045),(.012,.0045),(.012,.0032),(.020,.0032),(.020,.0055),(.029,.0048),(.029,.0001)],14,mat=2)
    p=pol(-.068,.140,c);Q=[p,p+np.array([-.035,.004,.006]),p+np.array([-.075,.010,.050]),p+np.array([-.105,.012,.120])];t=np.linspace(0,1,18)[:,None];B=(1-t)**3*Q[0]+3*t*(1-t)**2*Q[1]+3*t*t*(1-t)*Q[2]+t**3*Q[3];tube(m,B,.0052,10,mat=2)
    lathe(m,[(-.0410,.052),(-.0410,.090),(-.0415,.0915),(-.0415,.100)],40,a0=c+hw*1.35,a1=c-hw*1.35+TAU,mat=1);lathe(m,[(-.0425,.100),(-.0415,.0915),(-.0420,.090),(-.0420,.052)],40,a0=c+hw*1.35,a1=c-hw*1.35+TAU,mat=1)

    spin(m,(-.040,0,0),(-1,0,0),[(0,.0001),(0,.050),(.004,.054),(.040,.052),(.055,.040),(.070,.034),(.072,.0001)],32,mat=1)
    box(m,(-.088,0,.075),(.030,.058,.110),.008,mat=1);box(m,(-.080,0,-.075),(.034,.052,.100),.008,mat=1);box(m,(-.110,0,-.100),(.085,.046,.030),.006,mat=1);box(m,(-.095,-.055 if front else .055,0),(.028,.120,.040),.008,mat=1)
    return m.mesh('HW_caliper_'+('F' if front else 'R')+('R' if sg>0 else 'L'),[mat('HW_caliper'),mat('HW_iron'),mat('H_rubber'),mat('HW_pad')],mirror=sg<0,ang=32,fix=True,wn=True)

def bez(a,b,c,n=14): t=np.linspace(0,1,n)[:,None];a,b,c=map(np.array,(a,b,c));return (1-t)**2*a+2*t*(1-t)*b+t*t*c
def helix(m,a,b,r,turns,wire,mat):
    a=np.array(a);b=np.array(b);u,w,d=frame(b-a);n=int(turns*26);t=np.linspace(0,1,n);z=np.clip((t*turns-.7)/(turns-1.4),0,1);ph=t*turns*TAU
    tube(m,a+(b-a)*(.0+z[:,None]*1.)+r*(np.cos(ph)[:,None]*u+np.sin(ph)[:,None]*w),wire,9,mat=mat)
def susp_meshes(sg,front):
    """render script"""
    A,B=M(),M();y=AXF if front else AXR;z=R;mats=[mat('HW_iron'),mat('HW_spring'),mat('HW_rod'),mat('H_rubber')]
    if front:
        bt=np.array([.622,y-.004,.468]);tp=np.array([.572,y-.034,.930]);d=(tp-bt)/np.linalg.norm(tp-bt)
        spin(A,bt,d,[(-.055,.0001),(-.055,.027),(.150,.027),(.152,.030),(.160,.030),(.162,.0262),(.335,.0262),(.336,.0001)],28);spin(A,bt,d,[(.306,.030),(.308,.062),(.314,.074),(.322,.076),(.318,.060),(.316,.028)],32);box(A,(.655,y,.475),(.075,.040,.060),.006);[spin(A,(.640,y-.026,.475+dz),(0,1,0),[(0,.0001),(0,.010),(.052,.010),(.052,.0001)],12,hexa=True) for dz in(-.018,.020)]
        spin(B,bt,d,[(.30,.0001),(.30,.0105),(.45,.0105)],16,mat=2);helix(B,bt+d*.322,bt+d*.448,.062,3.4,.0066,1)
        spin(B,bt,d,[(.345,.024)]+[(.348+i*.008,.024 if i%2 else .031) for i in range(12)]+[(.445,.026)],20,mat=3);spin(B,bt,d,[(.448,.0001),(.448,.073),(.456,.078),(.464,.072),(.478,.045),(.490,.045),(.491,.0001)],32,mat=3)
        ball=np.array([.668,y,.235]);A2=[(ball,(.50,y+.02,.215),(.36,y+.10,.245)),(ball,(.46,y-.03,.210),(.36,y-.27,.250))]
        for q in A2: tube(A,bez(*q),np.linspace(.020,.024,14),12)
        tube(A,bez((.42,y+.09,.238),(.44,y-.08,.225),(.40,y-.22,.244)),.014,10);spin(A,ball,(0,0,1),[(-.022,.0001),(-.022,.020),(.004,.026),(.022,.018),(.040,.012),(.060,.011)],20)
        for q in (A2[0][2],A2[1][2]): spin(A,np.array(q)-np.array([0,.03,0]),(0,1,0),[(0,.010),(0,.030),(.06,.030),(.06,.010)],20,mat=3)
        tr=np.array([.690,y-.078,.360]);tube(A,[tr,(.62,y-.080,.355),(.40,y-.086,.350),(.30,y-.086,.350)],[.009,.010,.0095,.0095],10);spin(A,tr,(0,0,1),[(-.02,.0001),(-.02,.014),(0,.017),(.016,.010),(.03,.008)],16)
        spin(A,(.30,y-.086,.350),(1,0,0),[(i*.012,.018+.012*i/12+(.006 if i%2 else 0)) for i in range(12)],18,mat=3)
        spin(A,(.18,y,z-.02),np.array([.55,0,.02]),[(0,.0125),(.33,.0125)],14);spin(A,(.47,y,z-.01),(1,0,0),[(0,.018)]+[(.01+i*.011,.026+.018*i/9+(.007 if i%2 else 0)) for i in range(10)]+[(.125,.046),(.18,.046)],24,mat=3)
        tube(A,[(.595,y+.030,.545),(.570,y+.045,.42),(.535,y+.065,.30),(.515,y+.085,.266),(.42,y+.17,.262),(.10,y+.19,.262)],.0095,10)
    else:
        bt=np.array([.610,y-.130,.235]);tp=np.array([.560,y-.050,.800]);d=(tp-bt)/np.linalg.norm(tp-bt)
        spin(A,bt-np.array([.022,0,0]),(1,0,0),[(0,.008),(0,.022),(.044,.022),(.044,.008)],20,mat=3);spin(A,bt,d,[(.015,.0001),(.015,.0235),(.215,.0235),(.218,.018),(.219,.0001)],24)
        spin(B,bt,d,[(.15,.0001),(.15,.0075),(.37,.0075)],14,mat=2);spin(B,bt,d,[(.225,.026),(.225,.0285),(.355,.0285),(.355,.012)],24,mat=3);spin(B,bt,d,[(.352,.0001),(.352,.050),(.362,.052),(.380,.030),(.392,.0001)],24)
        c=np.array([.455,y-.02,.262]);helix(B,c+np.array([0,0,.010]),(.450,y-.02,.555),.062,5.4,.0072,1);spin(A,c,(0,0,1),[(-.012,.0001),(-.012,.050),(.0,.074),(.009,.076),(.004,.050),(.004,.0001)],28);spin(B,(.450,y-.02,.55),(0,0,1),[(0,.0001),(0,.074),(.02,.078),(.05,.06),(.051,.0001)],28)

        L=np.linspace(0,1,14);w=np.interp(L,[0,.3,.6,1],[.026,.075,.078,.028]);xx=np.linspace(.690,.250,14);zz=np.interp(L,[0,.45,1],[.225,.238,.250]);sec=[]
        for i in range(14): sec.append([(xx[i],y-.02-w[i],zz[i]+.020),(xx[i],y-.02-w[i]+.003,zz[i]-.022),(xx[i],y-.02-w[i]*.4,zz[i]-.012),(xx[i],y-.02+w[i]*.4,zz[i]-.012),(xx[i],y-.02+w[i]-.003,zz[i]-.022),(xx[i],y-.02+w[i],zz[i]+.020),(xx[i],y-.02+w[i]-.005,zz[i]+.020),(xx[i],y-.02+w[i]-.010,zz[i]-.004),(xx[i],y-.02-w[i]+.010,zz[i]-.004),(xx[i],y-.02-w[i]+.005,zz[i]+.020)])
        A.grid(np.array(sec),cu=True);tube(A,bez((.700,y+.02,.490),(.56,y+.03,.540),(.36,y+.03,.500)),.015,12);tube(A,bez((.690,y+.05,.330),(.66,y+.30,.300),(.58,y+.56,.330)),[.017]*14,12);spin(A,(.55,y+.56,.330),(1,0,0),[(0,.010),(0,.034),(.06,.034),(.06,.010)],20,mat=3)
        spin(A,(.15,y,z),(1,0,0),[(0,.014),(.36,.014)],14);spin(A,(.48,y,z),(1,0,0),[(0,.018)]+[(.01+i*.011,.026+.018*i/9+(.007 if i%2 else 0)) for i in range(10)]+[(.125,.046),(.17,.046)],24,mat=3)
        tube(A,[(.600,y+.14,.42),(.60,y+.15,.30),(.52,y+.16,.285),(.10,y+.16,.285)],.008,10)
    n=('F' if front else 'R')+('R' if sg>0 else 'L');return A.mesh('HW_susp_low_'+n,mats,mirror=sg<0,ang=32,fix=True),B.mesh('HW_susp_up_'+n,mats,mirror=sg<0,ang=32,fix=True)
def mid_mesh():
    """render script"""
    m=M();y=AXF
    for a in (-.300,.150): tube(m,[(-.40,y+a,.262),(-.20,y+a,.285),(.20,y+a,.285),(.40,y+a,.262)],.026,10)
    for sx in (1,-1): box(m,(sx*.375,y-.08,.258),(.060,.52,.050),.008)
    y=AXR
    for a in (-.21,.20): tube(m,[(-.42,y+a,.400),(-.26,y+a,.300),(.26,y+a,.300),(.42,y+a,.400)],.026,10)
    for sx in (1,-1): box(m,(sx*.270,y-.02,.268),(.050,.46,.050),.008)
    spin(m,(0,y+.19,R-.005),(0,-1,0),[(0,.0001),(0,.045),(.04,.050),(.09,.085),(.16,.105),(.25,.105),(.29,.085),(.30,.0001)],28);spin(m,(-.15,y,R),(1,0,0),[(0,.0001),(0,.045),(.03,.06),(.09,.09),(.21,.09),(.27,.06),(.30,.045),(.30,.0001)],24)
    return m.mesh('HW_susp_mid',[mat('HW_iron')],ang=32,fix=True)
def liner_mesh(sg,front,arch=None):
    """render script"""
    m=M();y=AXF if front else AXR;n=56;a0,a1=(-.24 if front else -.09,PI+(.09 if front else .06));a=np.linspace(a0,a1,n);xi=np.array([(.500+.185*_sst((.40-abs(t-PI/2-.04))/.10)) if front else .630 for t in a])
    dw=np.where(front,.115*np.clip((.685-xi)/.185,0,1),.150)*np.ones(n)
    def outer(t):
        yy=y+ARCH_R*np.cos(t);zz=R+ARCH_R*np.sin(t)
        if arch is None: return np.full_like(t,.925)
        try: x,_=arch(yy,np.maximum(zz,.31));return np.where(np.isfinite(x),x,.925)
        except Exception: return np.full_like(t,.925)
    X=outer(a)-.034;X=X-np.where((not front)&(np.cos(a)<0)&(R+ARCH_R*np.sin(a)<.66),.055,0.);rl=.462+.010*np.sin(a)
    rib=-.0050*np.array([_sst((.016-abs(((q*.47)%.115)-.0575))/.008) for q in a])
    rows=[(X-.001,np.full(n,.4295)),(X-.010,np.full(n,.4300)),(X-.016,np.full(n,.4340)),(X-.026,rl-.006),(X-.040,rl)]
    for f in np.linspace(.08,.94,6): rows.append(((X-.04)*(1-f)+xi*f,rl+.004*math.sin(f*9)+rib*(1 if .1<f<.9 else 0)))
    rows+=[(xi+.006,rl-.002),(xi,rl-.010),(xi-.002,rl-.010-dw*.25),(xi-.004,rl-.014-dw),(xi-.010,rl-.017-dw)]
    P=np.array([pol(x,r,a) for x,r in rows]);P[...,1]+=y;P[...,2]+=R;m.grid(P,mat=0,flip=True)
    N=np.gradient(P,axis=0);K=np.cross(N,np.gradient(P,axis=1));K/=np.linalg.norm(K,axis=2)[...,None]+1e-12;Q=P+K*.003*np.sign(np.sum(K*np.array([0,1,1])*(P-np.array([0,y,R])),axis=2).mean() or 1);m.grid(np.stack([P[0],Q[0],Q[1],Q[2],Q[3],Q[5]]),mat=0)
    for t in np.linspace(.05,PI-.05,8):
        for f in (.10,.82):
            x=float(np.interp(t,a,(X-.04)*(1-f)+xi*f));rr=float(np.interp(t,a,rl))-.0005;p=pol(x,rr,t)+np.array([0,y,R]);spin(m,p,-pol(0.,1.,t),[(-.004,.0098),(.0008,.0098),(.0022,.0088),(.0026,.0050),(.0016,.0045),(.0016,.0001)],16,mat=0)
    return m.mesh('HW_liner_'+('F' if front else 'R')+('R' if sg>0 else 'L'),[mat('HW_liner')],mirror=sg<0,ang=32)

def _salt(g): return g.knob('salt')*.82+.18
def _polar(g,P):
    x,y,z=g.sep(P);r=(y*y+z*z).sqrt();a=g.math('ARCTAN2',z,y);return x,y,z,r,a
def _streak(g,r,a,k,seed=0.):
    """render script"""
    return g.noise(g.vec(g.math('SINE',a)*k,g.math('COSINE',a)*k,r*5.+seed),1.,4.,.62)
def _tyre(g):
    P=g.attr('rest','GEOMETRY','Vector');x,y,z,r,a=_polar(g,P);top=g.attr('top');deep=g.attr('deep');side=g.attr('side');tx=g.attr('txt');st=g.attr('stone');s=_salt(g);wear=g.knob('wear');dk=g.knob('dust')
    big=g.noise(P,9.,5.,.62);mid=g.noise(P,55.,4.,.65);fine=g.noise(P,850.,2.,.7);str_=_streak(g,r,a,14.);sh=r.ss(.330,.360)

    bloom=(big.ss(.42,.75)*side)*.28;scuffb=(r.ss(.2620,.2650)*r.ss(.2735,.2705)*side)*mid.ss(.42,.6)*wear
    film=(s*.36*(.10+str_.ss(.45,.78)*.62+sh*.30+r.ss(.262,.250)*.35)*(.30+big.ss(.30,.70)*.9)*(.45+fine*.65)*side*(1.-tx*.75)).min(.88)

    lat=g.noise(g.vec(x*160.,a*30.,0.),1.,3.,.6);wt=top*(.30+lat*.45)*wear;gr=deep.ss(.25,1.)*(s*.34+dk*.08)*(.25+mid*.9)
    wp=g.vm('ADD',P,g.vm('SCALE',g.noise(P,170.,2.,col=True),scale=.0035));ring,_=HP.f_rings(g,wp,110.,.0036,s*.20*side);sp,_,_=HP.f_specks(g,wp,520.,.0011,s*.45*big.ss(.4,.65))
    c=g.mixc(bloom,(.0135,.0135,.0140),(.031,.026,.021));c=g.mixc(scuffb,c,(.060,.058,.056));c=g.mixc(tx*.75*wear,c,(.046,.045,.045));c=g.mixc(wt,c,(.058,.056,.054))
    dc=g.mixc(big,(.30,.30,.297),(.170,.158,.142));f2=(film*.62+ring*.05+sp*.09*(side+top*.25)).min(.85);c=g.mixc(f2,c,dc);c=g.mixc(gr.min(.8),c,(.120,.110,.098));c=g.mixc(st,c,(.30,.27,.235))
    d,_=g.vor(g.vm('MULTIPLY',P,(2.2,1.,1.)),300.,'DISTANCE_TO_EDGE');cr=(d/.00010).ss(1.,.2)*g.noise(P,16.,3.).ss(.52,.68)*wear*side
    ser=(a*210.).sin().ss(.0,.5)*r.ss(.3372,.3376)*r.ss(.3440,.3436)*side*(1.-tx)
    fingr=g.noise(g.vec(r*1.,0.,a*.01),2600.,1.)*side
    ti=g.n('ShaderNodeTexImage');ti.image=sipe_image();ti.interpolation='Cubic';g.put(ti.inputs[0],g.vec(a/(TAU/NPER),g.attr('arc')/SIW+.5,0.));tr=g.attr('top').ss(.6,.95);sip=(1.-HP.S(g,ti.outputs[0]))*(1.-side)*(1.-deep.ss(.0,.3));c=g.mixc(sip.ss(.12,.75)*.93,c,(.0025,.0025,.0025))
    h=sip*-1.1e-3+fine*2.6e-5+mid*3e-5+fingr*6e-6-cr*9e-5+ser*1.5e-4+(f2*fine)*7e-5+gr*mid*4e-4+top*lat*9e-5;dh,dm=HP.f_drops(g,P,g.sep(P)[0])
    g.out(g.bsdf(Base_Color=c,Roughness=(g.mix(side,.68,.50)+f2*.35+gr*.25-tx*.06-bloom*.03).min(.95)*(1.-dm*.85),Specular_IOR_Level=.42,Sheen_Weight=.06,Sheen_Roughness=.5,Normal=g.bump(h+dh)))
def _wheel_alloy(g):
    tc=g.n('ShaderNodeTexCoord');P=HP.S(g,tc.outputs['Object']);x,y,z,r,a=_polar(g,P);dirt=g.attr('dirt');mach=g.attr('mach').ss(.4,.9);lip=g.attr('lip').ss(.2,.8);s=_salt(g);wear=g.knob('wear')
    big=g.noise(P,17.,4.,.62);mid=g.noise(P,80.,4.,.65);fine=g.noise(P,1100.,2.,.7);st=_streak(g,r,a,11.,3.)
    geo=g.n('ShaderNodeNewGeometry');ao=g.n('ShaderNodeAmbientOcclusion');ao.samples=4;ao.only_local=True;ao.inputs['Distance'].default_value=.014;cav=HP.S(g,ao.outputs['AO']).ss(.95,.35)
    lathe_=g.noise(None,5200.,1.,.6,w=r)

    root=mach.max(.35)*(r.ss(.100,.080)*r.ss(.058,.074)+r.ss(.200,.214)*r.ss(.222,.215))
    bd=((cav.ss(.25,.9)*.75+root*.30)*(.30+big*.9)+dirt.ss(.35,1.)*(.22+st.ss(.45,.8)*.35)*(.35+big*.9))*(.6+fine*.5);bd=(bd*(g.knob('dust')*.9+.30)).min(.85)

    wm=g.noise(g.vm('ADD',P,g.vm('SCALE',g.noise(P,38.,4.,.7,col=True),scale=.022)),21.,2.,.5);edge=((wm-.60).abs()/.0045).ss(1.,.15)*mid.ss(.42,.62)*.30+wm.ss(.60,.70)*.045

    dr=g.noise(g.vec(y*230.,z*7.,x*20.),1.,3.,.55).ss(.63,.74)*g.noise(g.vec(y*40.,z*16.,2.),1.,2.).ss(.50,.66)
    salt=((edge+dr*.34)*(s*1.6)*(.55+fine*.7)*(1.-dirt*.6)).min(.5)

    arc=g.noise(None,1.,2.,.5,w=a*1.35+4.).ss(.53,.60);sc=lip*arc*g.noise(g.vec(r*1500.,a*16.,x*900.),1.,3.,.7).ss(.44,.56)*wear.ss(0.,.4);hl=g.noise(g.vm('MULTIPLY',P,(1.,.06,1.)),1700.,1.).ss(.66,.75)*.5+g.noise(g.vm('MULTIPLY',P,(1.,1.,.05)),1500.,1.).ss(.68,.76)*.5;hl=hl*wear*.6
    chip,_,_=HP.f_specks(g,P,150.,.0013,wear*.05)
    c=g.mixc(mach,(.34,.343,.35),(.70,.705,.71));c=g.mixc(sc,c,(.42,.42,.42));c=g.mixc(chip,c,(.30,.30,.30));c=g.mixc(bd,c,g.mixc(big,(.024,.020,.017),(.062,.043,.031)));c=g.mixc(salt,c,(.44,.435,.425));dh,dm=HP.f_drops(g,P,x)
    fl,fc=g.vor(P,2800.);rough=g.mix(mach,.26,.17)+hl*.10+sc*.22;film=bd.max(salt)
    n=g.bump(lathe_*mach*1.6e-6-hl*2.5e-6-sc*1.6e-4-chip*6e-5+film*fine*3.5e-5);cn=g.bump(g.noise(P,260.,1.)*4e-6+dh-sc*1.6e-4)
    g.out(g.bsdf(Base_Color=c,Metallic=(1.-film*.97),Roughness=g.mix(film,rough,.86),Coat_Weight=(1.-film.ss(.15,.7))*(1.-sc)*.8,Coat_Roughness=film*.4+hl*.06+.025,Coat_Normal=cn,Normal=n))
def _disc(g):
    tc=g.n('ShaderNodeTexCoord');P=HP.S(g,tc.outputs['Object']);x,y,z,r,a=_polar(g,P);hat=g.attr('hat').ss(.4,.6);big=g.noise(P,26.,4.,.65);fine=g.noise(P,700.,3.,.7);wob=(big-.5)*.0035
    nx=HP.S(g,g.sep(HP.S(g,tc.outputs['Normal']))[0].o).abs();sw=(r+wob*.4).ss(.0995,.1010)*(r+wob*.4).ss(.1605,.1592)*nx.gt(.9)*(1.-hat)
    gr=g.noise(None,2600.,3.,.65,w=r);gv=g.noise(None,420.,2.,.6,w=r);flash=g.noise(P,48.,4.,.6).ss(.50,.68)*_salt(g)*.55
    rust=g.mixc(fine,(.075,.026,.011),(.235,.092,.034));rust=g.mixc(big.ss(.5,.75)*.5,rust,(.040,.022,.016));steel=g.mixc(gv,(.40,.40,.405),(.53,.525,.52));k=(sw*(1.-flash*.62)).sat();c=g.mixc(k,rust,steel)
    g.out(g.bsdf(Base_Color=c,Metallic=k*.95,Roughness=g.mix(k,.88,gr*.14+.20),Anisotropic=k*.6,Normal=g.bump(k*(gr*7e-6+gv*2.6e-5)+(1.-k)*(fine*1.2e-4+big*1.6e-4))))
def _cast(g,base,var,met,ro,rust,bump):
    P,x,y,z,nx,ny,nz=g.car();big=g.noise(P,21.,4.,.65);fine=g.noise(P,620.,3.,.7);mid=g.noise(P,90.,4.,.65);s=_salt(g)
    ru=(big*.6+mid*.55).ss(1.-rust*.75,1.12-rust*.75);d=((s*.55+g.knob('dust')*.38)*(.35+mid*.95)*(nz.ss(-.8,.8,.55,1.15))*(.5+fine*.6)).min(.85)
    c=g.mixc(mid,base,var);c=g.mixc(ru,c,g.mixc(fine,(.060,.024,.012),(.19,.078,.032)));c=g.mixc(d,c,(.165,.140,.115))
    g.out(g.bsdf(Base_Color=c,Metallic=(1.-ru)*(1.-d)*met,Roughness=g.mix(d.max(ru),ro,.9),Normal=g.bump(fine*bump+ru*mid*1.8e-4+d*fine*5e-5)))
def _nut(g):
    P,x,y,z,nx,ny,nz=g.car();big=g.noise(P,120.,3.,.6);fine=g.noise(P,900.,2.,.7);ru=(big*.7+fine*.4).ss(.68,.80)*g.knob('wear')*1.2;s=_salt(g)*(.3+fine*.8)*big*1.1
    c=g.mixc(ru,(.52,.525,.53),(.13,.055,.026));c=g.mixc(s.min(.8),c,(.25,.225,.20));g.out(g.bsdf(Base_Color=c,Metallic=(1.-ru.sat())*(1.-s.sat()),Roughness=(ru*.5+s*.7+.16).min(.9),Normal=g.bump(ru*fine*6e-5+fine*4e-6)))
def _liner(g):
    P,x,y,z,nx,ny,nz=g.car();dy=y-g.mix(y.gt(.3),AXR,AXF);dz=z-R;a=g.math('ARCTAN2',dz,dy.abs());big=g.noise(P,7.,5.,.65);mid=g.noise(P,46.,5.,.66);fine=g.noise(P,520.,3.,.7);s=_salt(g)
    run=g.noise(g.vec(x*26.,a*2.2,0.),1.,4.,.6);sp,_,sc=HP.f_specks(g,g.vm('MULTIPLY',P,(1.,.7,.7)),105.,.0055,.42);sp2,_,_=HP.f_specks(g,P,330.,.0018,.5)
    mud=((big*.75+run*.62-.30)*(z.ss(.95,.25,.55,1.25))).ss(.18,.72)*(.62+fine*.4);mud=(mud*.72+sp*.22+sp2*.16).min(.85);salt=(s*mid.ss(.42,.7)*run.ss(.4,.65)*(.4+fine)).min(.8)
    c=g.mixc(fine*.5,(.014,.014,.0145),(.028,.028,.028));c=g.mixc(mud,c,g.mixc(mid,(.036,.032,.028),(.095,.085,.073)));c=g.mixc(salt*.55,c,(.30,.30,.295))
    g.out(g.bsdf(Base_Color=c,Roughness=g.mix(mud.max(salt),.55,.94),Specular_IOR_Level=.4,Normal=g.bump(fine*3e-5+mud*(mid*2.2e-3+fine*2.5e-4)+sp*7e-4)))
def _rod(g):
    P,x,y,z,nx,ny,nz=g.car();f=g.noise(P,700.,2.);g.out(g.bsdf(Base_Color=(.56,.56,.57),Metallic=1.,Roughness=f*.12+.10))
_B={'HW_tyre':_tyre,'HW_alloy':_wheel_alloy,'HW_disc':_disc,'HW_nut':_nut,'HW_liner':_liner,'HW_rod':_rod,
 'HW_caliper':lambda g:_cast(g,(.150,.152,.155),(.215,.215,.215),.35,.55,.20,1.3e-4),'HW_iron':lambda g:_cast(g,(.020,.020,.021),(.034,.033,.032),.0,.58,.52,1.4e-4),
 'HW_spring':lambda g:_cast(g,(.016,.017,.019),(.030,.030,.032),.0,.36,.24,3e-5),'HW_pad':lambda g:_cast(g,(.045,.042,.040),(.075,.066,.058),.2,.85,.45,2e-4)}
def mat(n):
    if n not in _B: return HP.mat(n)
    m=bpy.data.materials.get(n)
    if m and m.get('h_v'): return m
    m=m or bpy.data.materials.new(n)
    if m.node_tree is None: m.use_nodes=True
    m.node_tree.nodes.clear();_B[n](HP.G(m.node_tree));m['h_v']=1;m.diffuse_color=(.03,.03,.03,1) if n in('HW_tyre','HW_iron','HW_liner','HW_spring','HW_pad') else (.4,.4,.4,1);return m

def _wpos(o):
    p=Vector()
    while o: p+=o.matrix_parent_inverse.to_translation()+o.location;o=o.parent
    return p
def _node(col,name,pos,parent=None,size=.12):
    """render script"""
    o=bpy.data.objects.get(name)
    if o: return o
    o=bpy.data.objects.new(name,None);o.empty_display_size=size;col.objects.link(o)
    if parent: o.parent=parent
    o.location=Vector(pos)-(_wpos(parent) if parent else Vector());return o
def _put(col,name,me,parent,pos=(0,0,0)):
    o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=parent;o.location=Vector(pos)-_wpos(parent);return o
def build(col,suffix='',lod=False):
    """render script"""
    try:
        import hearse_surface as HS;arch=HS.side
    except Exception: arch=None
    s=suffix;root=_node(col,ROOT+s,(0,0,0));body=_node(col,BODY+s,(0,AXR,.5),root);out={};T={}
    for sg in (1,-1): T[sg]=dict(t=tyre_mesh(sg,lod),r=rim_mesh(sg,lod),**({} if lod else dict(b=rimbits_mesh(sg),d=disc_mesh(sg))))
    for ax,yy in (('F',AXF),('R',AXR)):
        for sd,sg in (('L',-1),('R',1)):
            n=ax+sd;p=Vector((sg*TRACK/2,yy,R));hub=_node(col,'STEER_'+n+s,p,root) if ax=='F' else root;w=_node(col,'WHEEL_'+n+s,p,hub,.3);w.rotation_mode='XYZ'
            ty=_put(col,'TYRE_'+n+s,T[sg]['t'],w,p);_put(col,'RIM_'+n+s,T[sg]['r'],w,p)
            if lod: continue
            _put(col,'RIMBITS_'+n,T[sg]['b'],w,p);_put(col,'DISC_'+n,T[sg]['d'],w,p)
            me=bpy.data.meshes.new('HW_squash_'+n);me.from_pydata([(0,0,0)],[],[]);q=_put(col,'SQUASH_'+n,me,hub,p);q.shape_key_add(name='Basis',from_mix=False);k=q.shape_key_add(name='压扁',from_mix=False);k.data[0].co=(0,0,SINK);k.slider_min=0;k.slider_max=1.2;k.value=DEF_LOAD;q.show_name=False
            md=ty.modifiers.new('HW_squash','NODES');md.node_group=squash_group();sk=next(i.identifier for i in md.node_group.interface.items_tree if i.name=='不转的参考点');getattr(md.properties.inputs,sk).value=q
            if ax=='F' and sg>0: _put(col,'SUSP_MID',mid_mesh(),root)
            _put(col,'CALIPER_'+n,caliper_mesh(sg,ax=='F'),hub,p);A,B=susp_meshes(sg,ax=='F');_put(col,'SUSP_'+n,A,root);_put(col,'SUSP_UP_'+n,B,body);_put(col,'LINER_'+n,liner_mesh(sg,ax=='F',arch),body);out[n]=w
    return out

def height(u,s,only=False):
    """render script"""
    h=np.full(np.broadcast(u,s).shape,0. if only else -GD);u=np.broadcast_to(u,h.shape);s=np.broadcast_to(s,h.shape)
    for k,(a,b) in enumerate(ribs()):
        q=(s>=a)&(s<=b);C=columns(k);ss_=s[q];uu=u[q]-sweep(ss_)
        lat=C[C[:,2]==0];sp=C[C[:,2]>0]
        def look(c,x,w):
            o=np.argsort(c[:,0]);X=c[o,0];Y=c[o,1];return np.interp(x,X,Y,period=TILE)
        v=look(sp,uu-zig(ss_)*fade(ss_,.098,.116),0)*fade(ss_,.098,.116)
        if only: h[q]=v;continue
        v=np.minimum(v,look(lat,uu,0)*fade(ss_))
        e=np.minimum(ss_-a if k else 9,b-ss_ if k<4 else 9);v=np.where(e<.0007,np.minimum(v,-GD+(e/.0007)*(GD-.0007)),np.where(e<.0014,np.minimum(v,-(.0014-e)),v));h[q]=v
    return h
def write_tread(path,W=2048,H=1024):
    ss=2;u=(np.arange(W*ss)+.5)/(W*ss)*TILE;s=((np.arange(H*ss)+.5)/(H*ss)-.5)*WMAP;h=height(u[None],s[:,None]);x,r=prof(s);h=h+(r-R)[:,None]*.0
    h=h.reshape(H,ss,W,ss).mean((1,3));g=np.clip(1+h/GD,0,1).astype('f');px=np.ones((H,W,4),'f');px[...,:3]=g[...,None]
    im=bpy.data.images.new('hearse_tread',W,H,is_data=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(px.ravel());im.file_format='JPEG';im.save(filepath=path,quality=93);bpy.data.images.remove(im);print('胎纹图',path,W,H,'真实',round(TILE,5),'x',WMAP)
def stats(col):
    dg=bpy.context.evaluated_depsgraph_get();t=0
    for o in col.all_objects:
        if o.type=='MESH': e=o.evaluated_get(dg).to_mesh();e.calc_loop_triangles();n=len(e.loop_triangles);t+=n;print(f'{o.name:16s} 三角 {n:7d}  尺寸 {[round(x,4) for x in o.dimensions]}')
    print('合计三角',t);return t
if __name__=='__main__':
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    c=bpy.data.collections.new('HERO_hearse');bpy.context.scene.collection.children.link(c);build(c);bpy.context.view_layer.update();stats(c)
    if '--tread' in sys.argv: write_tread(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'hero','hearse_tread.jpg'))
    HP.finish(c);bpy.data.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath='/opt/重/灵车/轮.blend',compress=True)
