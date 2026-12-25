"""render script"""
import bpy,bmesh,math,random,sys,os
import numpy as np
from mathutils import Vector,noise
from mathutils.geometry import delaunay_2d_cdt
try: _D=os.path.dirname(os.path.abspath(__file__))
except NameError: _D='/home/user/vrcg/cluster/hero_src'
if _D not in sys.path: sys.path.insert(0,_D)
import hearse_spec as SP
import hearse_surface as SF
try: import hearse_paint as HP
except Exception as e: HP=None;print('hearse_rear: 没有 hearse_paint，用占位材质',repr(e)[:80])
RED=(1.0,.012,.004)
AMB=(1.0,.19,.002);WHT=(1.0,.86,.70)
pi=math.pi
def ss(a,b,x): t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t

def rear_arr(x,z):
    """render script"""
    return SF.rear(np.asarray(x,float),np.asarray(z,float))
def rear_y(x,z): return float(rear_arr([x],[z])[0][0])
class Warp:
    """render script"""
    def __init__(w,x0,x1,zm,side=1):
        w.side=side;w.X=np.linspace(x0,x1,300);Y,_=rear_arr(w.X,np.full(300,zm))
        w.S=np.concatenate([[0],np.cumsum(np.hypot(np.diff(w.X),np.diff(Y)))]);w.len=w.S[-1]
    def s(w,x): return np.interp(x,w.X,w.S)
    def x(w,s):
        s=np.asarray(s,float);a=(w.X[1]-w.X[0])/(w.S[1]-w.S[0]);b=(w.X[-1]-w.X[-2])/(w.S[-1]-w.S[-2])
        return np.where(s<0,w.X[0]+s*a,np.where(s>w.len,w.X[-1]+(s-w.len)*b,np.interp(s,w.S,w.X)))
    def many(w,Q):
        Q=np.asarray(Q,float);x=w.x(Q[:,0]);k,iv=np.unique(np.round(np.stack([x,Q[:,1]],1),7),axis=0,return_inverse=True);y,n=rear_arr(k[:,0],k[:,1]);iv=iv.ravel();y,n=y[iv],n[iv]
        P_=np.stack([x,y,Q[:,1]],1)-n*Q[:,2:3];P_[:,0]*=w.side;return P_
    def __call__(w,s,z,d=0): return Vector(w.many([(s,z,d)])[0])
    def nrm(w,s,z): n=rear_arr([float(w.x(s))],[z])[1][0];return Vector((n[0]*w.side,n[1],n[2]))

class M:
    def __init__(m): m.v=[];m.f=[];m.uv=[];m.mi=[]
    def add(m,v,f,uv=None,mi=0):
        o=len(m.v);m.v+=[tuple(p) for p in v];m.uv+=list(uv) if uv else [(p[0],p[2]) for p in v]
        m.f+=[tuple(i+o for i in q) for q in f];m.mi+=[mi]*len(f);return o
    def warp(m,w):
        """render script"""
        m.uv=[(p[0],p[1]) for p in m.v];m.v=[tuple(p) for p in w.many(m.v).tolist()];return m
    def obj(m,name,par,mats,col,ang=35,recalc=True,flat=False,flip=False):
        me=bpy.data.meshes.new(name);o0=PO[par]
        me.from_pydata([(p[0]-o0.x,p[1]-o0.y,p[2]-o0.z) for p in m.v],[],[q[::-1] for q in m.f] if flip else m.f);me.update()
        if recalc:
            b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
        u=me.uv_layers.new(name='UVMap');li=np.zeros(len(me.loops),int);me.loops.foreach_get('vertex_index',li)
        u.data.foreach_set('uv',np.array(m.uv,dtype=float)[li].ravel())
        for t in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(mt(t))
        me.polygons.foreach_set('material_index',np.array(m.mi,int))
        me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),not flat))
        if not flat: me.set_sharp_from_angle(angle=math.radians(ang))
        o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=P[par];return o
def grid(m,nu,nv,fn,mi=0,cu=False,cv=False,uv=None):
    v=[fn(i,j) for j in range(nv) for i in range(nu)];f=[]
    for j in range(nv-(0 if cv else 1)):
        for i in range(nu-(0 if cu else 1)):
            a,b=i,(i+1)%nu;c=(j+1)%nv;f.append((j*nu+a,j*nu+b,c*nu+b,c*nu+a))
    m.add(v,f,[uv(i,j) for j in range(nv) for i in range(nu)] if uv else None,mi)
def loft(m,R,cap0=True,cap1=True,mi=0,closed=False):
    n=len(R[0]);v=[p for r in R for p in r];f=[];k=len(R)
    for j in range(k if closed else k-1):
        for i in range(n): a,b=i,(i+1)%n;c=(j+1)%k;f.append((j*n+a,j*n+b,c*n+b,c*n+a))
    if not closed:
        if cap0: f.append(tuple(range(n))[::-1])
        if cap1: f.append(tuple((k-1)*n+i for i in range(n)))
    m.add(v,f,None,mi)
def rpoly(P_,R_,n=6):
    """render script"""
    out=[];k=len(P_)
    for i in range(k):
        p=Vector(P_[i]);a=(Vector(P_[i-1])-p).normalized();b=(Vector(P_[(i+1)%k])-p).normalized();r=R_[i] if isinstance(R_,(list,tuple)) else R_
        h=a.angle(b)/2;t=r/math.tan(h);c=p+(a+b).normalized()*(r/math.sin(h));s=p+a*t-c;e=p+b*t-c;g=s.angle(e);g*=1 if s.x*e.y-s.y*e.x>0 else -1
        for q in range(n+1):
            x=g*q/n;out.append((c.x+s.x*math.cos(x)-s.y*math.sin(x),c.y+s.x*math.sin(x)+s.y*math.cos(x)))
    return out
def rrect(cx,cy,w,h,r,n=6):
    w/=2;h/=2;return rpoly([(cx-w,cy-h),(cx+w,cy-h),(cx+w,cy+h),(cx-w,cy+h)],r,n)
def inset(L,d):
    """render script"""
    k=len(L);o=[]
    for i in range(k):
        a=Vector(L[i-1]);p=Vector(L[i]);b=Vector(L[(i+1)%k]);t=(b-a)
        if t.length<1e-9: o.append(tuple(p));continue
        t.normalize();o.append((p.x-t.y*d,p.y+t.x*d))
    return o
def pad(m,L,d0,d1,r=.001,n=3,mi=0,back=True):
    """render script"""
    R=[[(a,b,d0) for a,b in L]]
    for q in range(n+1):
        t=q/n*pi/2;I=inset(L,r*(1-math.cos(t)));R.append([(a,b,d1+r-r*math.sin(t)) for a,b in I])
    loft(m,R,back,True,mi)
def tube(m,path,sec,closed=False,up=None,mi=0,taper=None):
    """render script"""
    P_=[Vector(p) for p in path];k=len(P_);R=[]
    for i in range(k):
        a=P_[i-1] if (i or closed) else P_[0];b=P_[(i+1)%k] if (i<k-1 or closed) else P_[-1];t=(b-a).normalized();u=Vector(up or (0,0,1));l=t.cross(u).normalized();u=l.cross(t)
        g=taper(i/(k-1)) if taper else 1;R.append([tuple(P_[i]+l*(x*g)+u*(y*g)) for x,y in sec])
    loft(m,R,True,True,mi,closed)
def circ(r,n=12,ry=None): return [(r*math.cos(2*pi*i/n),(ry or r)*math.sin(2*pi*i/n)) for i in range(n)]
def rev(m,prof,c,ax,n=24,mi=0,cap0=False,cap1=False):
    """render script"""
    ax=Vector(ax).normalized();u=ax.orthogonal().normalized();w=ax.cross(u);c=Vector(c)
    loft(m,[[tuple(c+u*(r*math.cos(2*pi*i/n))+w*(r*math.sin(2*pi*i/n))+ax*h) for i in range(n)] for r,h in prof],cap0,cap1,mi)
def lines(a,b,step,fine=()):
    """render script"""
    L=set(np.linspace(a,b,max(2,int(round((b-a)/step))+1)).tolist())
    for c,h,st in fine: L|=set(x for x in np.arange(c-h,c+h+1e-9,st).tolist() if a<x<b)
    L=sorted(L);o=[L[0]]
    for x in L[1:]:
        if x-o[-1]>2e-4: o.append(x)
    o[-1]=b;return o
def sdr(x,y,cx,cy,w,h,r):
    qx=abs(x-cx)-w/2+r;qy=abs(y-cy)-h/2+r;return math.hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-r

def cap(m,p,n,r,h,rg,seg=14,K=4,long=0,sag=.18,bite=.0002):
    """render script"""
    n=Vector(n).normalized();dn=Vector((0,0,-1));t=(dn-n*dn.dot(n));t=t.normalized() if t.length>.05 else n.orthogonal().normalized();b=n.cross(t)
    a1,a2,f1,f2=rg.uniform(0,.13),rg.uniform(0,.07),rg.uniform(0,6.3),rg.uniform(0,6.3);R=[];p=Vector(p)
    for k in range(-1,K+1):
        q=max(0,k)/K*pi/2;rd=math.cos(q)**.75 if k<K else .06;ht=h*math.sin(q) if k>=0 else -bite;ring=[]
        for i in range(seg):
            a=2*pi*i/seg;rr=r*rd*(1+a1*math.cos(2*a+f1)+a2*math.cos(3*a+f2));x=math.cos(a)*rr;y=math.sin(a)*rr
            if long: x+=long*(.5 if math.cos(a)>0 else -.5)*rd;y*=(.62+.38*(math.cos(a)>0))
            ring.append(tuple(p+t*(x+sag*r*math.sin(q))+b*y+n*ht))
        R.append(ring)
    loft(m,R)
def hang(m,p,r,L,seg=11,mi=0):
    """render script"""
    pr=[(.32*r,.0012),(.45*r,0),(.42*r,-L*.25),(.62*r,-L*.5),(.95*r,-L*.72),(1*r,-L*.84),(.8*r,-L*.95),(.42*r,-L*.995),(.05*r,-L)]
    rev(m,pr,p,(0,0,1),seg,mi,True,True)
_ICO={}
def clump(m,p,n,r,rg,flat=.5,sub=2,mi=0,rough=.45):
    """render script"""
    if sub not in _ICO:
        b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);b.verts.ensure_lookup_table()
        _ICO[sub]=([v.co.copy() for v in b.verts],[tuple(v.index for v in f.verts) for f in b.faces]);b.free()
    V,F=_ICO[sub];n=Vector(n).normalized();t=n.orthogonal().normalized();b=n.cross(t);a=rg.uniform(0,6.3);t,b=t*math.cos(a)+b*math.sin(a),b*math.cos(a)-t*math.sin(a)
    o=Vector((rg.uniform(-99,99),rg.uniform(-99,99),rg.uniform(-99,99)));e=rg.uniform(.65,1.35);p=Vector(p);v=[]
    for c in V:
        g=1+rough*noise.noise(c*1.6+o)+rough*.5*noise.noise(c*4+o);q=c*g*r;h=q.z*flat
        v.append(tuple(p+t*(q.x*e)+b*(q.y/e)+n*(h if h>-.25*r else -.25*r)))
    m.add(v,F,None,mi)
def scatter(m0,n,wf,rg):
    """render script"""
    A=[];N=[];C=[]
    for f in m0.f:
        q=[Vector(m0.v[i]) for i in f[:4]];c=sum(q,Vector())/len(q);x=(q[2]-q[0]).cross(q[-1]-q[1]) if len(q)>3 else (q[1]-q[0]).cross(q[2]-q[0])
        A.append(x.length/2*wf(c));N.append(x);C.append(q)
    A=np.cumsum(A);o=[]
    for _ in range(n):
        i=min(int(np.searchsorted(A,rg.random()*A[-1])),len(C)-1);q=C[i];u,v=rg.random(),rg.random()
        p=(q[0]*(1-u)+q[1]*u)*(1-v)+(q[-1]*(1-u)+q[2]*u)*v if len(q)>3 else q[0]
        if N[i].length>0: o.append((p,N[i].normalized()))
    return o
def join(ms):
    r=M()
    for m in ms: r.add(m.v,m.f,m.uv)
    return r

def drive(idb,path,prop,k=1.0,base=0.0):
    fc=idb.driver_add(path);d=fc.driver;d.type='SUM'
    v=d.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=P['ROOT'];v.targets[0].data_path=f'["{prop}"]'
    for q in list(fc.modifiers): fc.modifiers.remove(q)
    while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
    g=fc.modifiers.new('GENERATOR');g.mode='POLYNOMIAL';g.poly_order=1;g.coefficients=(base,k)

_MT={};LODX=False
DRIVEN=('HR_guide','HR_em_')
class NB:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.n('OutputMaterial')
    def n(s,k,ins=None,**kw):
        q=s.t.nodes.new('ShaderNode'+k)
        for a,b in kw.items(): setattr(q,a,b)
        for a,b in (ins or {}).items(): s.set(q,a,b)
        return q
    def set(s,q,a,b):
        i=q.inputs[a]
        if isinstance(b,bpy.types.Node): b=b.outputs[0]
        if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,i)
        else:
            if isinstance(b,tuple) and len(b)==3 and i.type=='RGBA': b=b+(1,)
            i.default_value=b
    def mth(s,op,a,b=0.0,c=None,cl=False):
        q=s.n('Math',operation=op,use_clamp=cl);s.set(q,0,a);s.set(q,1,b)
        if c is not None: s.set(q,2,c)
        return q.outputs[0]
    def uv(s): return s.n('UVMap',uv_map='UVMap').outputs[0]
    def obj(s): return s.n('TexCoord').outputs['Object']
    def mp(s,v,sc,rot=(0,0,0),loc=(0,0,0)): return s.n('Mapping',{'Vector':v,'Scale':sc,'Rotation':rot,'Location':loc}).outputs[0]
    def noi(s,v,sc,det=4,ro=.55,dist=0): return s.n('TexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro,'Distortion':dist}).outputs[0]
    def rng(s,x,a,b,c=0.0,d=1.0): return s.n('MapRange',{0:x,1:a,2:b,3:c,4:d}).outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA');s.set(q,0,f);s.set(q,6,a);s.set(q,7,b);return q.outputs[2]
    def z(s): return s.n('SeparateXYZ',{0:s.uv()}).outputs[1]
    def scr(s,v,sc,rot,w=.012,seed=0.0):
        """render script"""
        x=s.noi(s.mp(v,sc,rot,(seed,seed*.7,0)),1,2,.4);x=s.mth('ABSOLUTE',s.mth('SUBTRACT',x,.5));return s.rng(x,0,w,1,0)
    def mul(s,a,b): return s.mth('MULTIPLY',a,b)
    def bump(s,h,dist,st=1.0,nrm=None):
        q=s.n('Bump',{'Height':h,'Distance':dist,'Strength':st})
        if nrm is not None: s.set(q,'Normal',nrm)
        return q.outputs[0]
    def pbr(s,**k):
        q=s.n('BsdfPrincipled');R={'col':'Base Color','ro':'Roughness','me':'Metallic','ior':'IOR','tr':'Transmission Weight','n':'Normal','coat':'Coat Weight','cr':'Coat Roughness','cn':'Coat Normal','ec':'Emission Color','es':'Emission Strength','sp':'Specular IOR Level','sss':'Subsurface Weight'}
        for a,b in k.items(): s.set(q,R[a],b)
        return q
    def end(s,sh): s.t.links.new(sh if isinstance(sh,bpy.types.NodeSocket) else sh.outputs[0],s.out.inputs[0]);return s.m
    def prop(s,p,k): q=s.n('Value',label=p);drive(s.t,f'nodes["{q.name}"].outputs[0].default_value',p,k);return q.outputs[0]
def see(b,sh,col):
    """render script"""
    t=b.n('BsdfTransparent',{0:col});l=b.n('LightPath');q=b.n('MixShader',{0:b.mth('MAXIMUM',l.outputs['Is Shadow Ray'],l.outputs['Is Diffuse Ray']),1:sh.outputs[0] if isinstance(sh,bpy.types.Node) else sh,2:t.outputs[0]});return q.outputs[0]
def grime(b,lo,hi,sp=1.0,run=.35):
    """render script"""
    u=b.uv();z=b.z();h=b.rng(z,lo,hi,1,0);n=b.noi(b.obj(),9,6,.62);st=b.noi(b.mp(u,(55,3.2,1)),1,3,.5)
    f=b.mth('ADD',b.mul(h,1.15),b.mth('SUBTRACT',b.mul(n,.9),.62));f=b.mth('SUBTRACT',f,b.mul(b.rng(st,.52,.66),run))
    v=b.n('TexVoronoi',{'Vector':b.obj(),'Scale':230,'Randomness':1.0});s1=b.mul(b.rng(v.outputs['Distance'],.10,.30,1,0),b.rng(b.noi(b.obj(),31,2),.50,.62));s1=b.mul(s1,b.rng(z,lo,hi+.25,1,.0))
    return b.mth('MAXIMUM',b.rng(f,.0,.75),b.mul(s1,.85*sp),cl=True)
SALT=(.46,.43,.39);MUD=(.16,.135,.11)
def lens(name,tint,shadow,dk=1.0):
    b=NB(name);u=b.uv();z=b.z();o=b.obj()
    d=b.mul(grime(b,.68,.92 if dk<1 else 1.02,.55),dk);fn=b.rng(b.noi(o,420,3,.7),.35,.75);film=b.mul(b.mth('ADD',.014,b.mul(d,.27)),b.mth('ADD',.45,fn))
    k=b.mul(b.scr(u,(9,210,1),(0,0,.5),.010,3.1),b.rng(b.noi(u,13,2),.5,.62));k2=b.mul(b.scr(u,(260,14,1),(0,0,-.35),.008,9.7),b.rng(b.noi(u,8,2),.52,.6));sc=b.mth('MAXIMUM',k,k2)
    g=b.pbr(col=tint,tr=1.0,ior=1.49,ro=b.mth('ADD',b.mth('ADD',.012,b.mul(sc,.25)),b.mul(d,.16)),n=b.bump(b.mth('ADD',b.mul(sc,-.6),b.mul(b.noi(u,55,2),.25)),.00012,.7))
    dd=b.n('BsdfDiffuse',{0:b.mix(b.noi(o,40),(.46,.455,.45),(.33,.325,.32)),1:.8});q=b.n('MixShader',{0:b.mth('ADD',film,b.mul(sc,.07),cl=True),1:g.outputs[0],2:dd.outputs[0]})
    return b.end(see(b,q,shadow))
def emis(name,col,ks,off,ro=.25,tr=0.0,tooth=False):
    """render script"""
    b=NB(name);e=None
    for p,k in ks.items(): x=b.prop(p,k);e=x if e is None else b.mth('ADD',e,x)
    if tooth:
        w=b.n('TexWave',{'Vector':b.obj(),'Scale':95,'Distortion':0.0},bands_direction='Z');e=b.mul(e,b.mth('ADD',.62,b.mul(w.outputs['Fac'],.55)));lw=b.n('LayerWeight',{0:.5}).outputs['Facing'];e=b.mul(e,b.mth('ADD',b.mth('POWER',b.mth('SUBTRACT',1,lw,cl=True),3.0),.10));e=b.mul(e,b.rng(b.noi(b.obj(),22,2),.3,.7,.82,1.12))
    return b.end(b.pbr(col=off,ro=ro,tr=tr,ior=1.49,ec=col,es=e))
def make(name):
    if name=='HR_lens_red': return lens(name,(.80,.030,.016),(.93,.10,.07))
    if name=='HR_lens_clear': return lens(name,(.985,.985,.985),(.95,.95,.94),.35)
    if name=='HR_guide': return emis(name,RED,{'tail':.62,'brake':7.5},(.55,.40,.38),.18,.0,True)
    if name=='HR_em_brake': return emis(name,RED,{'tail':.5,'brake':26},(.50,.42,.25))
    if name=='HR_em_chmsl': return emis(name,RED,{'brake':26},(.50,.42,.25))
    if name=='HR_em_reverse': return emis(name,(1,.93,.84),{'reverse':26},(.75,.68,.35))
    if name=='HR_em_turn_l': return emis(name,AMB,{'turn_l':11},(.70,.42,.10))
    if name=='HR_em_turn_r': return emis(name,AMB,{'turn_r':11},(.70,.42,.10))
    if name=='HR_em_plate': return emis(name,WHT,{'plate':14},(.7,.66,.5))
    b=NB(name);u=b.uv();o=b.obj()
    if name=='H_paint':
        n=b.bump(b.noi(o,260,2),.00006,.5);return b.end(b.pbr(col=(.0035,.0036,.0042),ro=.25,coat=1.0,cr=.02,cn=n))
    if name=='H_chrome':
        k=b.scr(o,(30,30,500),(.3,.2,0),.01);return b.end(b.pbr(col=(.80,.80,.79),me=1.0,ro=b.mth('ADD',b.rng(b.noi(o,60,4),.35,.75,.04,.13),b.mul(k,.12))))
    if name=='H_plastic':
        return b.end(b.pbr(col=(.012,.012,.013),ro=b.rng(b.noi(o,30),.3,.7,.42,.6),n=b.bump(b.noi(o,1400,2),.00012,.6)))
    if name=='H_rubber': return b.end(b.pbr(col=(.010,.010,.010),ro=.72,n=b.bump(b.noi(o,900,2),.0001,.5)))
    if name=='HR_valance':
        x=b.mth('ABSOLUTE',b.n('SeparateXYZ',{0:u}).outputs[0]);x=b.mth('ADD',x,b.mul(b.mth('SUBTRACT',b.noi(o,7,4),.5),.30))
        ex=b.rng(b.mth('ABSOLUTE',b.mth('SUBTRACT',x,.60)),.05,.20,1,0);wh=b.rng(x,1.12,1.55,0,1);w=b.mth('ADD',b.mul(b.mth('MAXIMUM',ex,wh),.72),.16);d=b.mul(grime(b,.27,.46,1.0,.0),w);g=b.n('TexVoronoi',{'Vector':o,'Scale':900.0}).outputs['Distance'];col=b.mix(d,(.013,.013,.0135),b.mix(b.noi(o,26,5),MUD,SALT))
        h=b.mth('ADD',b.mul(g,.35),b.mul(d,b.mth('ADD',.9,b.noi(o,300,4))));return b.end(b.pbr(col=col,ro=b.rng(d,0,1,.47,.88),n=b.bump(h,.00035,.8)))
    if name=='HR_bumper':
        d=b.mul(grime(b,.43,.62,.9),.75);n=b.bump(b.noi(o,260,2),.00005,.45);p=b.pbr(col=(.0035,.0036,.0042),ro=.28,coat=1.0,cr=b.rng(b.noi(o,35,4),.35,.8,.015,.09),cn=n)
        k=b.pbr(col=b.mix(b.noi(o,40,5),MUD,SALT),ro=.85,n=b.bump(b.noi(o,350,4),.0002,.8));return b.end(b.n('MixShader',{0:d,1:p.outputs[0],2:k.outputs[0]}))
    if name=='HR_tread':
        x=b.n('SeparateXYZ',{0:o}).outputs[0];mid=b.rng(b.mth('ABSOLUTE',x),.30,.42,1,.18)
        k=b.scr(o,(330,5,1),(0,0,.03),.02,1.3);k2=b.scr(o,(150,6,1),(0,0,-.09),.012,5.1);k3=b.scr(o,(60,9,1),(0,0,.32),.007,8.8);s=b.mul(b.mth('MAXIMUM',b.mth('MAXIMUM',k,k2),k3),mid)
        br=b.noi(b.mp(o,(14,1700,1700)),1,3);st=b.rng(b.noi(o,7,5,.65),.5,.72);col=b.mix(st,(.56,.555,.54),(.30,.285,.26));col=b.mix(b.mul(s,.55),col,(.86,.85,.83))
        return b.end(b.pbr(col=col,me=1.0,ro=b.mth('ADD',b.mth('ADD',b.rng(br,.3,.7,.20,.33),b.mul(st,.2)),b.mul(s,.10)),n=b.bump(b.mth('ADD',b.mul(s,-1.0),b.mul(br,.12)),.00025,.8)))
    if name=='HR_rib':
        x=b.n('SeparateXYZ',{0:o}).outputs[0];mid=b.rng(b.mth('ABSOLUTE',x),.30,.42,1,.15);s=b.mul(b.scr(o,(260,4,1),(0,0,.04),.03,2.2),mid);w=b.mul(b.rng(b.noi(o,18,5),.42,.7),.5)
        return b.end(b.pbr(col=b.mix(b.mth('MAXIMUM',b.mul(s,.7),b.mul(w,.4)),(.011,.011,.011),(.13,.125,.115)),ro=b.rng(w,0,.5,.62,.8),n=b.bump(b.mth('SUBTRACT',b.noi(o,700,3),b.mul(s,1.5)),.00025,.7)))
    if name=='HR_bowl':
        return b.end(b.pbr(col=(.86,.87,.88),me=1.0,ro=b.rng(b.noi(o,120,3),.3,.75,.035,.11)))
    if name=='HR_bezel': return b.end(b.pbr(col=(.20,.20,.21),me=1.0,ro=b.rng(b.noi(o,900,2),.3,.7,.24,.34)))
    if name=='HR_black': return b.end(b.pbr(col=(.008,.008,.009),ro=.38))
    if name=='HR_reflex':
        v=b.n('TexVoronoi',{'Vector':b.mp(u,(1,1,1),(0,0,.52)),'Scale':430.0,'Randomness':0.0},feature='F1',distance='MANHATTAN');d=grime(b,.30,.52,.7)
        g=b.pbr(col=(.42,.006,.004),me=.55,ro=.16,n=b.bump(v.outputs['Distance'],.0009,1.0),coat=1.0,cr=b.mth('ADD',.03,b.mul(d,.3)))
        k=b.n('BsdfDiffuse',{0:SALT});return b.end(b.n('MixShader',{0:b.mul(d,.38),1:g.outputs[0],2:k.outputs[0]}))
    if name=='HR_tip':
        s=b.n('SeparateXYZ',{0:u}).outputs[0];q=b.noi(o,45,5,.65);f=b.rng(b.mth('ADD',s,b.mul(b.mth('SUBTRACT',q,.5),.03)),.002,.028);d=grime(b,.26,.40,.8)
        col=b.mix(b.rng(s,-.03,.004),(.78,.77,.75),(.60,.47,.30));col=b.mix(f,col,(.006,.0055,.005));me=b.mth('SUBTRACT',1,f)
        p=b.pbr(col=col,me=me,ro=b.mth('ADD',b.rng(q,.3,.7,.07,.20),b.mul(f,.75)),n=b.bump(b.mul(b.noi(o,900,3),f),.0006,.8));k=b.n('BsdfDiffuse',{0:b.mix(q,MUD,SALT)});return b.end(b.n('MixShader',{0:b.mul(d,.55),1:p.outputs[0],2:k.outputs[0]}))
    if name=='HR_soot': return b.end(b.pbr(col=b.mix(b.noi(o,120,5),(.004,.004,.004),(.020,.017,.014)),ro=.95,n=b.bump(b.noi(o,700,5,.7),.0012,1.0)))
    if name=='HR_steel':
        q=b.noi(o,14,6,.65);return b.end(b.pbr(col=b.mix(b.rng(q,.42,.66),(.15,.15,.15),(.13,.055,.025)),me=b.rng(q,.42,.6,.7,0),ro=b.rng(q,.3,.7,.5,.9),n=b.bump(b.noi(o,240,4),.0006,.8)))
    if name=='HR_plate_bg':
        z=b.z();x=b.n('SeparateXYZ',{0:u}).outputs[0];c=b.mix(b.rng(z,-.064,-.030,1,0),(.66,.655,.62),(.20,.33,.42));c=b.mix(b.rng(z,.040,.072),c,(.30,.40,.46));d=b.rng(b.mth('ADD',b.noi(o,24,6,.62),b.rng(z,-.076,.03,.22,-.08)),.55,.82)
        c=b.mix(b.mul(d,.62),c,(.25,.225,.19));k=b.scr(u,(20,190,1),(0,0,.4),.008,4.4)
        return b.end(b.pbr(col=c,ro=b.mth('ADD',.34,b.mul(d,.35)),n=b.bump(b.mth('ADD',b.mul(k,-.4),b.mul(d,.5)),.0002,.7),coat=.35,cr=.12))
    if name=='HR_plate_ink':
        q=b.rng(b.noi(o,130,4),.56,.70);return b.end(b.pbr(col=b.mix(b.mul(q,.55),(.012,.022,.055),(.42,.41,.38)),ro=.38))
    if name=='HR_sticker': return b.end(b.pbr(col=(.55,.16,.03),ro=.45))
    if name=='HR_salt':
        q=b.noi(o,85,5,.6);return b.end(b.pbr(col=b.mix(b.rng(q,.35,.68),MUD,(.50,.475,.44)),ro=b.rng(q,.35,.7,.45,.92),n=b.bump(b.noi(o,900,4),.0005,.9),sss=.0))
    if name=='HR_water':
        return b.end(see(b,b.pbr(col=(.985,.99,.99),tr=1.0,ior=1.333,ro=0.0),(.96,.96,.96)))
    raise KeyError(name)
def mt(name):
    if name in _MT: return _MT[name]
    if LODX and name.startswith(DRIVEN):
        m=bpy.data.materials.get(name+'_LOD')
        if m: bpy.data.materials.remove(m)
        m=make(name);m.name=name+'_LOD';_MT[name]=m;return m
    m=bpy.data.materials.get(name)
    if m is None and HP and name.startswith('H_'):
        try: m=HP.mat(name)
        except Exception as e: print('hearse_paint.mat 失败',name,repr(e)[:100])
    if m is not None and name.startswith(DRIVEN): bpy.data.materials.remove(m);m=None
    if m is None: m=make(name)
    _MT[name]=m;return m

P={};PO={}
def parents(col):
    P.clear();PO.clear();_MT.clear()
    def g(n,par,loc):
        o=bpy.data.objects.get(n)
        if o is None: o=bpy.data.objects.new(n,None);o.empty_display_size=.1;col.objects.link(o);o.parent=par;o.location=Vector(loc)-(PO_[par.name] if par else Vector())

        l=Vector();q=o
        while q: l=l+q.matrix_parent_inverse.translation+q.location;q=q.parent
        PO_[n]=l;return o
    PO_={};h=SP.REAR_DOOR['hinge']
    r=g(SP.ROOT,None,(0,0,0));b=g(SP.BODY,r,(0,SP.AXR,.5));d=g('DOOR_REAR',b,(h[0],h[1],SP.REAR_DOOR['z'][0]))
    P.update(ROOT=r,BODY=b,DOOR=d);PO.update(ROOT=PO_[r.name],BODY=PO_[b.name],DOOR=PO_[d.name])
    for k in SP.LIGHT_PROPS:
        if k not in r: r[k]=0.0;r.id_properties_ui(k).update(min=0.0,max=1.0,soft_min=0.0,soft_max=1.0)
def area(col,name,par,loc,nrm,sx,sy,color,prop,watt,up=(0,0,1),spread=170):
    L=bpy.data.lights.new(name,'AREA');L.shape='RECTANGLE';L.size=sx;L.size_y=sy;L.color=color;L.energy=0;L.spread=math.radians(spread)
    o=bpy.data.objects.new(name,L);col.objects.link(o);o.parent=P[par];o.location=Vector(loc)-PO[par];o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector(nrm).to_track_quat('-Z','Y')
    o.visible_camera=o.visible_glossy=o.visible_transmission=False;drive(L,'energy',prop,watt);return o

LZ=SP.TAIL_LAMP['z'];ZS=.905
def lamp(col,side):
    side_=side
    T='R' if side>0 else 'L';x0,x1=SP.TAIL_LAMP['x'];w=Warp(x0,x1,.95,side);S=w.len;rg=random.Random(710+side)
    z0,z1=LZ;ZM=(z0+z1)/2;g=.0035
    U_=SF.outline('tail_lamp',150,-.003);O=[(float(a),float(b)) for a,b in zip(w.s(U_[:,0]),U_[:,1])]
    if sum(O[i-1][0]*O[i][1]-O[i][0]*O[i-1][1] for i in range(len(O)))<0: O=O[::-1]
    z0,z1=z0+.003,z1-.003
    def edge(z,right):
        """render script"""
        X=[]
        for i in range(len(O)):
            a,b=O[i-1],O[i]
            if (a[1]-z)*(b[1]-z)<=0 and abs(a[1]-b[1])>1e-9: X.append(a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]))
        return (max(X) if right else min(X)) if X else S/2
    def shell(za,zb,pitch,name,mat):
        m=M();e=1e-4;ed=[0,.003,.007,.012,.018];r=.0035
        def side(inner):
            nu=(int(round(S/pitch))*6 if inner else 26);zz=lines(za,zb,.030 if inner else .014,[(za+.002,.002,.0009),(zb-.002,.002,.0009)]);us=ed+list(np.linspace(.03,.97,nu))+[1-q for q in ed[::-1]]
            def P1(u,z):
                zq=min(max(z,z0+e),z1-e);a,b=edge(zq,0)+g*.3,edge(zq,1)-g*.3;q=a+(b-a)*u;dist=max(0,min(q-a,b-q,z-za,zb-z));roll=r-math.sqrt(max(0,r*r-(r-min(r,dist))**2))
                if inner: return (q,z,.0005+ss(.004,.010,dist)*.0011*(1-abs(math.sin(pi*q/pitch))))
                return (q,z,-.0030+roll*.9)
            G=[[P1(u,z) for u in us] for z in zz];nu=len(us);grid(m,nu,len(zz),lambda i,j:G[j][i]) if not inner else m.add([p for r_ in G for p in r_],[(y*nu+x,(y+1)*nu+x,(y+1)*nu+x+1,y*nu+x+1) for y in range(len(zz)-1) for x in range(nu-1)])
            return G
        a=side(0);n=len(m.v);side(1)
        rim=[(edge(z,0)+g*.3,z) for z in np.linspace(za+e,zb-e,60)];rim=rim[::-1]+[(q,za) for q in np.linspace(rim[0][0],edge(za+e,1)-g*.3,12)]+[(edge(z,1)-g*.3,z) for z in np.linspace(za+e,zb-e,60)]+[(q,zb) for q in np.linspace(edge(zb-e,1)-g*.3,rim[-1][0],12)]
        loft(m,[[(p,q,d) for p,q in rim] for d in (.00015,.0005)],0,0)
        m.warp(w);m.obj(name,'BODY',mat,col,40,False,flip=side_<0);return m,n
    red,nr=shell(ZS+.0006,z1-.001,.0072,f'HR_lens_red_{T}','HR_lens_red')
    clr,nc=shell(z0+.001,ZS-.0006,.0050,f'HR_lens_clear_{T}','HR_lens_clear')

    m=M();R=[]
    for ins,d in ((-.0040,.030),(-.0040,.0012),(-.0030,.0002),(-.0012,.0002),(-.0004,.0012),(-.0004,.030)): R.append([(a,b,d) for a,b in inset(O,ins)])
    loft(m,R,0,0,closed=True);m.warp(w).obj(f'HR_lamp_gasket_{T}','BODY','H_rubber',col)

    m=M();loft(m,[[(a,b,d) for a,b in inset(O,i)] for i,d in ((.0012,.0014),(.0030,.0014),(.0035,.030),(.008,.066),(.016,.078))],False,True);m.warp(w).obj(f'HR_lamp_tub_{T}','BODY','HR_black',col)

    mid=lambda z:(edge(z,0)+edge(z,1))/2;half=lambda z:(edge(z,1)-edge(z,0))/2-.0285
    B=[];z=ZS+.024+half(ZS+.07)
    while 1:
        r=min(.050,half(z));
        if z+r>z1-.027: break
        B.append((mid(z),z,r,'b'));r2=half(z+2*r);z+=r+r2+.011
    ZC=[(a[1]+a[2]+b[1]-b[2])/2 for a,b in zip(B,B[1:])]
    B+=[(mid(ZS-.050)-.004,ZS-.049,.034,'t'),(mid(z0+.050)-.004,z0+.049,.034,'r')];cx=mid(1.05)
    D=.034

    pl=inset(O,.0040);V=[Vector(p) for p in pl];E=[(i,(i+1)%len(pl)) for i in range(len(pl))];NH=40;HO=[]
    for (bx,bz,br,k) in B:
        o=len(V);V+=[Vector((bx+br*math.cos(2*pi*i/NH),bz+br*math.sin(2*pi*i/NH))) for i in range(NH)];E+=[(o+i,o+(i+1)%NH) for i in range(NH)]
    a=0.0
    for s in np.arange(.012,S,.014):
        for z in np.arange(z0+.012,z1,.014):
            if all(math.hypot(s-q[0],z-q[1])>q[2]+.005 for q in B) and edge(z,0)+.009<s<edge(z,1)-.009: V.append(Vector((s,z)))
    vo,_,fo,*_=delaunay_2d_cdt(V,E,[],1,1e-6)
    F=[f for f in fo if all(math.hypot(sum(vo[i].x for i in f)/len(f)-q[0],sum(vo[i].y for i in f)/len(f)-q[1])>q[2]*.985 for q in B)]
    def pd(s,z):
        d=D-.006*sum(math.exp(-((z-zz)/.007)**2) for zz in ZC+[ZS-.003,z0+.0905]);return d
    m=M();m.add([(p.x,p.y,pd(p.x,p.y)) for p in vo],F);m.warp(w).obj(f'HR_bezel_{T}','BODY','HR_bezel',col,40,False)
    m=M();L={'b':M(),'t':M(),'r':M()};base=M()
    for bx,bz,br,k in B:
        N=NH;K=6;dp=br*.62;R=[]
        for j in range(K+1):
            q=1-j/K*.86;r=br*q
            R.append([(bx+r*(1-(.012 if i%4 else 0))*math.cos(2*pi*i/N),bz+r*(1-(.012 if i%4 else 0))*math.sin(2*pi*i/N),pd(bx,bz)-.0004+(0 if j else -.0012)+dp*(1-q*q)) for i in range(N)])
        loft(m,R,False,False);dz=pd(bx,bz)+dp*(1-.14**2)
        loft(base,[[(bx+a,bz+b,dz+e) for a,b in circ(br*.16,16)] for e in (.004,-.002)])
        loft(L[k],[[(bx+a*q,bz+b*q,dz-.002-e) for a,b in circ(.0046 if k=='b' else .0058,16)] for q,e in ((1,-.001),(1,.001),(.86,.0030),(.5,.0044),(.1,.0049))])
    m.warp(w).obj(f'HR_bowls_{T}','BODY','HR_bowl',col,9,False);base.warp(w).obj(f'HR_led_base_{T}','BODY','HR_black',col)
    for k,nm in (('b','HR_em_brake'),('t','HR_em_turn_'+T.lower()),('r','HR_em_reverse')): L[k].warp(w).obj(f'HR_led_{dict(b="brake",t="turn",r="reverse")[k]}_{T}','BODY',nm,col)

    lo=ZS+.0135;tp=z1-.0150;e_=.0150;lx=edge(lo+.02,0)+e_;A=rpoly([(lx,lo),(edge(lo+.018,1)-e_,lo),(edge(tp-.014,1)-e_,tp),(lx,tp)],[.016,.018,.014,.014],8)
    C=A[:18]+[(edge(z,1)-e_,z) for z in np.linspace(lo+.022,tp-.018,60)]+A[18:];path=[]
    for i in range(len(C)):
        a,b=Vector(C[i]),Vector(C[(i+1)%len(C)]);n=max(1,int((b-a).length/.008))
        path+=[tuple(a.lerp(b,q/n)) for q in range(n)]
    gd=M();tr=M();sec=[(.0046*math.cos(t),.0046*math.sin(t)*(1 if math.sin(t)<0 else 1.15)) for t in np.linspace(0,2*pi,13)[:-1]]
    tube(gd,[(a,b,.0145) for a,b in path],sec,True,(0,0,-1))
    tube(tr,[(a,b,.0245) for a,b in path],[(-.0068,-.006),(.0068,-.006),(.0068,.0075),(.0058,.0075),(.0050,.0015),(-.0050,.0015),(-.0058,.0075),(-.0068,.0075)],True,(0,0,-1))

    q=[(edge(z,1)-.0105,z,.0125) for z in np.linspace(z0+.045,ZS-.012,16)];tube(gd,q,[(a*.62,b*.62) for a,b in sec],False,(0,0,-1));
    tube(tr,[(a,b,.0205) for a,b,_ in q],[(-.0046,-.005),(.0046,-.005),(.0046,.004),(-.0046,.004)],False,(0,0,-1))
    gd.warp(w).obj(f'HR_guide_{T}','BODY','HR_guide',col,50);tr.warp(w).obj(f'HR_guide_tray_{T}','BODY','HR_black',col)

    c=(cx,(ZS+z1)/2)
    for nm,pr,W in (('tail','tail',3.2),('brake','brake',13)): area(col,f'HR_L_{nm}_{T}','BODY',w(*c,.009),w.nrm(*c)+Vector((0,0,-.30)),S*.62,(z1-ZS)*.86,RED,pr,W)
    c=(cx,ZS-.050);area(col,f'HR_L_turn_{T}','BODY',w(*c,.009),w.nrm(*c),.07,.07,AMB,'turn_'+T.lower(),4)
    c=(cx,z0+.054);area(col,f'HR_L_reverse_{T}','BODY',w(*c,.009),w.nrm(*c)+Vector((0,0,-.25)),.08,.06,(1,.93,.84),'reverse',7)

    wat=M()
    for mm,n,c in ((red,nr,112),(clr,nc,36)):
        q=M();q.v=mm.v;q.f=mm.f[0:2*0] or [f for f in mm.f if all(i<n for i in f)]
        for p,nn in scatter(q,c,lambda c:1,rg):
            nn=nn if nn.y<0 or nn.x*side>0 else -nn
            if nn.dot(w.nrm(cx,ZM))<0: nn=-nn
            r=min(.0032,.00055*math.exp(rg.gauss(.35,.62)));lg=0
            if r>.0016 and rg.random()<.35: lg=rg.uniform(.008,.03)
            cap(wat,p,nn,r,r*rg.uniform(.45,.62),rg,14 if r>.0014 else 8,4 if r>.0014 else 3,lg)
    for i in range(5):
        s=rg.uniform(.03,S-.03);hang(wat,w(s,z0+.0022,-.0012),rg.uniform(.0016,.0025),rg.uniform(.004,.0065))
    wat.obj(f'HR_lamp_water_{T}','BODY','HR_water',col,80)

def chmsl(col):
    zc=SP.REAR_DOOR['z'][1]+.040;w=Warp(-.25,.25,zc);c=w.len/2;W=.40;H=.034
    m=M();pad(m,rrect(c,zc,W,H,.012),.020,-.0070,.004);m.warp(w).obj('HR_chmsl_body','BODY','H_plastic',col)
    m=M();L=rrect(c,zc,W-.018,H-.012,.007,8);pad(m,L,-.0068,-.0098,.0022);m.warp(w).obj('HR_chmsl_lens','BODY','HR_lens_red',col)
    m=M()
    for i in range(16): pad(m,rrect(c+(i-7.5)*.0232,zc,.0150,.0110,.002,3),-.0067,-.0078,.0006)
    m.warp(w).obj('HR_chmsl_led','BODY','HR_em_chmsl',col)
    area(col,'HR_L_chmsl','BODY',w(c,zc,-.012),w.nrm(c,zc),.36,.018,RED,'brake',2.5)

PZ=.800
def door(col):
    rg=random.Random(213);ax=0.0
    y=min(rear_y(x,z) for x in (-.16,0,.16) for z in (PZ-.08,PZ,PZ+.08));Y=y-.0065
    F=lambda s,z,d:(ax+s,Y+d,PZ+z)
    def flat(m): m.uv=[(p[0],p[1]) for p in m.v];m.v=[F(*p) for p in m.v];return m

    m=M();O=rrect(0,.012,.352,.222,.016,6);m2=[]
    loft(m,[[(a,b,(rear_y(ax+a,PZ+b)-Y)+.0015) for a,b in O]]+[[(a,b,.0030) for a,b in inset(O,.002)],[(a,b,.0015) for a,b in inset(O,.0035)]]);flat(m).obj('HR_plate_base','DOOR','H_plastic',col)

    W,H=.305,.152;m=M();N=rrect(0,0,W,H,.012,6);R=[[(a,b,.0008) for a,b in N],[(a,b,0) for a,b in N]]
    for i,d in ((.0035,0),(.0045,-.0008),(.0058,-.0011),(.0071,-.0008),(.0081,0)): R.append([(a,b,d-.0002) for a,b in inset(N,i)])
    loft(m,R);flat(m).obj('HR_plate','DOOR','HR_plate_bg',col,30)
    cu=bpy.data.curves.new('HR_plate_text','FONT');cu.body=SP.PLATE_TEXT;f='/home/user/vrcg/cluster/fonts/NotoSansSC-Bold.otf'
    f=f if os.path.exists(f) else os.path.join(_D,'../fonts/NotoSansSC-Bold.otf');fo=bpy.data.fonts.load(f,check_existing=True);cu.font=fo
    cu.size=.1;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.0005;cu.bevel_depth=.0005;cu.bevel_resolution=1;cu.resolution_u=5;cu.space_character=1.05
    to=bpy.data.objects.new('HR_tmp',cu);bpy.context.scene.collection.objects.link(to);dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(to.evaluated_get(dg))
    c=np.array([v.co[:] for v in me.vertices]);lo,hi=c.min(0),c.max(0);kx=.262/(hi[0]-lo[0]);kz=.072/(hi[1]-lo[1]);m=M()
    m.add([((p[0]-(lo[0]+hi[0])/2)*kx,(p[1]-(lo[1]+hi[1])/2)*kz-.002,-.0004-p[2]) for p in c],[tuple(q.vertices) for q in me.polygons]);flat(m).obj('HR_plate_letters','DOOR','HR_plate_ink',col,40)
    bpy.data.objects.remove(to);bpy.data.curves.remove(cu);bpy.data.meshes.remove(me)
    if fo.users==0: bpy.data.fonts.remove(fo)
    m=M()
    for sx in (-1,1): pad(m,rrect(sx*.118,.0605,.026,.018,.002,3),.0,-.0005,.0002)
    flat(m).obj('HR_plate_sticker','DOOR','HR_sticker',col)

    m=M();A=rrect(0,0,.322,.169,.017,8);R=[]
    for i,d in ((0,.0030),(0,-.0030),(.0008,-.0046),(.0026,-.0056),(.0072,-.0056),(.0092,-.0044),(.0100,-.0028),(.0100,.0012)): R.append([(a,b,d) for a,b in inset(A,i)])
    loft(m,R,0,0,closed=True);flat(m).obj('HR_plate_frame','DOOR','H_chrome',col,40)
    m=M()
    for sx in (-1,1):
        for sz in (-1,1):
            c0=Vector(F(sx*.089,sz*.0635,0));rev(m,[(.0068,.0002),(.0068,-.0012),(.0062,-.0017),(.0050,-.0017),(.0050,-.0048),(.0043,-.0056),(.0006,-.0058)],c0,(0,1,0),6 if 0 else 24,0,True,True)
            a=rg.uniform(0,3);u=Vector((math.cos(a),0,math.sin(a)));v=Vector((-u.z,0,u.x));q=c0+Vector((0,-.0059,0));m.add([q+u*(.0040*i)+v*(.0005*j) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,2,3)],None,1)
    m.obj('HR_plate_bolts','DOOR',['H_chrome','HR_black'],col,30)

    zl=PZ+.106;m=M();n=60;sec=[(.004,-.012),(.004,.013),(-.010,.0155),(-.026,.013),(-.0335,.006),(-.0350,-.002),(-.0335,-.0060),(-.0310,-.0062),(-.0300,-.002),(-.022,.0045),(-.008,.0045)]
    R=[]
    for i in range(n+1):
        x=-.150+.300*i/n;e=min(1,math.sin(min(1,(min(i,n-i)+.35)/5)*pi/2));yy=Y+.003;R.append([(ax+x,yy+a*(.35+.65*e),zl+b*(.5+.5*e)) for a,b in sec])
    loft(m,R);m.obj('HR_plate_hood','DOOR','H_chrome',col,45)
    h=M();b=M();l=M()
    for sx in (-1,1):
        x=ax+sx*.075;c0=(x,Y-.0165,zl+.0052)
        rev(h,[(.0125,.001),(.0125,-.0050),(.0112,-.0056),(.0105,-.0040)],c0,(0,0,1),24,0,True,False);rev(l,[(.0104,-.0030),(.0104,-.0052),(.008,-.0070),(.004,-.0078),(.0003,-.0080)],c0,(0,0,1),20,0,True,True);rev(b,[(.0045,-.0016),(.0045,-.0026),(.0004,-.0027)],c0,(0,0,1),12,0,True,True)
        area(col,f'HR_L_plate_{"R" if sx>0 else "L"}','DOOR',(x,Y-.0165,zl-.0045),(0,.42,-1),.016,.012,WHT,'plate',.10,spread=150)
    h.obj('HR_plate_lamp_body','DOOR','H_plastic',col);b.obj('HR_plate_lamp_led','DOOR','HR_em_plate',col);l.obj('HR_plate_lamp_lens','DOOR','HR_lens_clear',col)

    hx,hz=.485,1.046;w=Warp(hx-.13,hx+.13,hz);cs=w.len/2
    m=M();pad(m,rrect(cs,hz,.226,.062,.024,8),.001,-.0032,.0015);m.warp(w).obj('HR_handle_gasket','DOOR','H_rubber',col)
    m=M();E=rrect(cs,hz,.222,.058,.022,10);R=[[(a,b,d) for a,b in inset(E,i)] for i,d in ((0,-.0025),(0,-.0062),(.0006,-.0078),(.0020,-.0090),(.0050,-.0094),(.0068,-.0088),(.0085,-.0072),(.013,-.0064))];loft(m,R);m.warp(w).obj('HR_handle_plate','DOOR','H_chrome',col,45)
    m=M();n=44;pt=[]
    for i in range(n+1):
        t=i/n;x=cs-.088+.146*t;b=math.sin(pi*t)**.42 if 0<t<1 else 0;pt.append((x,hz,-.004-.0400*b))
    pt=[(p[0]+(.010 if i==0 else -.010 if i==n else 0),p[1],p[2]) for i,p in enumerate(pt)]
    tube(m,pt,[(a,b) for a,b in rrect(0,0,.0230,.0105,.0050,5)],False,(0,0,-1),taper=lambda t:1+.22*(2*t-1)**4);m.warp(w).obj('HR_handle_grip','DOOR','H_chrome',col,50)
    m=M();cl=(cs+.088,hz);
    for q in ([(.0125,-.0060),(.0125,-.0105),(.0115,-.0118),(.0092,-.0120),(.0088,-.0108)],[(.0086,-.0060),(.0086,-.0112),(.0080,-.0116)]): loft(m,[[(cl[0]+a,cl[1]+b,d) for a,b in circ(r,32)] for r,d in q],False,True)
    m.warp(w).obj('HR_handle_lock','DOOR','H_chrome',col,40)
    m=M();pad(m,rrect(cl[0],cl[1],.0016,.0088,.0006,3),-.0110,-.0118,.0001);m.warp(w).obj('HR_handle_keyway','DOOR','HR_black',col)

    wat=M()
    for i in range(55): x=rg.uniform(-.15,.15);z=rg.uniform(-.074,.074);r=min(.0024,.0006*math.exp(rg.gauss(.1,.5)));cap(wat,F(x,z,-.0002),(0,-1,0),r,r*.55,rg,12,4,rg.uniform(.006,.02) if r>.0013 and rg.random()<.3 else 0,bite=.0001)
    for i in range(5): hang(wat,F(rg.uniform(-.14,.14),-.0844,-.002),rg.uniform(.0014,.0022),rg.uniform(.004,.006))
    for i in range(6): hang(wat,(ax+rg.uniform(-.13,.13),Y-.031,zl-.0060),rg.uniform(.0012,.0020),rg.uniform(.003,.005))
    for i in range(4): t=rg.uniform(.25,.8);hang(wat,w(cs-.088+.146*t,hz-.0112,-.004-.040*math.sin(pi*t)**.42),rg.uniform(.0013,.0021),rg.uniform(.004,.006))
    wat.obj('HR_door_water','DOOR','HR_water',col,80)

STEP=.70;ZT=.602;ZTC=SP.BUMP_R['z'][1]-.003;ZB=SP.BUMP_R['z'][0];ZJ=.468
class Plan:
    """render script"""
    def __init__(p):
        xs=SP.W/2-.002;y0=SP.TAIL+.001;P0=[(x,y0+.026*(x/.66)**2) for x in np.linspace(0,.64,30)];a=Vector(P0[-1]);t=Vector((1,2*.026*.64/.66**2)).normalized();b=Vector((xs,-2.735));A=a+t*.175;B=b-Vector((0,1))*.150
        P0+=[tuple(a*(1-u)**3+A*3*u*(1-u)**2+B*3*u*u*(1-u)+b*u**3) for u in np.linspace(0,1,80)[1:]];p.y1=-1.90;P0+=[(xs,y) for y in np.linspace(-2.735,p.y1,60)[1:]]
        p.q=np.array(P0);p.s=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(p.q,axis=0).T))]);p.Sb=float(np.interp(-2.70,p.q[80:,1],p.s[80:]));p.end=p.s[-1];G=np.gradient(p.q,axis=0)/np.gradient(p.s)[:,None];K=np.ones(7)/7;G=np.stack([np.convolve(np.pad(G[:,i],3,'edge'),K,'valid') for i in (0,1)],1);p.nx=G[:,1];p.ny=-G[:,0];p.nx[0]=0
    def at(p,s):
        a=min(abs(s),p.end);e=.004;x,y=np.interp(a,p.s,p.q[:,0]),np.interp(a,p.s,p.q[:,1]);u,v=max(0,a-e),min(p.end,a+e)
        dx=np.interp(v,p.s,p.q[:,0])-np.interp(u,p.s,p.q[:,0]);dy=np.interp(v,p.s,p.q[:,1])-np.interp(u,p.s,p.q[:,1]);l=math.hypot(dx,dy) or 1;g=1 if s>=0 else -1
        if a<e: return Vector((x*g,y,0)),Vector((0,-1,0))
        return Vector((x*g,y,0)),Vector((dy/l*g,-dx/l,0))
    def sx(p,x): return float(np.interp(abs(x),p.q[:110,0],p.s[:110]))*(1 if x>=0 else -1)
class BW:
    """render script"""
    def __init__(w): w.p=Plan()
    def many(w,Q):
        Q=np.asarray(Q,float);pl=w.p;u,z,d=Q.T;a=np.abs(u);g=np.where(u<0,-1.,1.);fl=np.maximum(0,a-pl.end);a=np.minimum(a,pl.end)
        se=pl.Sb+(SP.AXR-np.sqrt(np.maximum(0,(SP.ARCH_R+.002)**2-(z-SP.TYRE_R)**2))+2.70);a=np.where(a>pl.Sb,pl.Sb+(a-pl.Sb)*(se-pl.Sb)/(pl.end-pl.Sb),a)
        x=np.interp(a,pl.s,pl.q[:,0]);y=np.interp(a,pl.s,pl.q[:,1]);nx=np.interp(a,pl.s,pl.nx);ny=np.interp(a,pl.s,pl.ny);l=np.hypot(nx,ny);nx/=l;ny/=l
        zr=z-np.maximum(0,z-.572)*np.abs(ny)**.5
        o=np.stack([x+nx*.12,y+ny*.12,zr],1);p,_=SF.ray(o,np.stack([-nx,-ny,0*nx],1),.36,18)
        X=p[:,0]-nx*d-fl*.96;Y=p[:,1]-ny*d+.002*(1-np.exp(-fl/.002));return np.stack([X*g,Y,z],1)
    def __call__(w,u,z,d=0): return Vector(w.many([(u,z,d)])[0])
def bumper(col):
    w=BW();pl=w.p;rg=random.Random(66);EX=.58;Sm=pl.end
    pt=lambda u,o,z:(u,z,-o)
    FL=[.0012,.003,.008,.026];fl=lambda L:[-Sm-q for q in FL[::-1]]+L+[Sm+q for q in FL]
    TX,TZ=pl.sx(-.30),.533;sst=pl.sx(STEP)
    top=lambda u:lerp(ZT,ZTC,ss(sst+.004,sst+.030,abs(u)))
    U=lines(-Sm,Sm,.022,[(sst+.017,.02,.0025),(-sst-.017,.02,.0025),(pl.sx(.80),.17,.009),(-pl.sx(.80),.17,.009)]);U=fl(U)

    Zf=lines(0,1,.06,[]);
    def face(u,z): return .0065*math.sin(pi*min(1,max(0,(z-ZJ)/(top(u)-ZJ))))
    zz=[ZT-.012-(ZT-.012-ZJ-.006)*q/12 for q in range(13)];rows=[]
    for o,dz in ((-.085,.0),(-.030,.0),(-.012,0),(-.0065,-.0009),(-.0030,-.0032),(-.0008,-.0070)): rows.append(('t',o,dz))
    for z in zz: rows.append(('f',0,z))
    for o,z in ((-.0012,ZJ+.0035),(-.0045,ZJ+.0015),(-.014,ZJ+.0008)): rows.append(('a',o,z))
    def fu(i,j):
        u=U[i];k,o,z=rows[j];T=top(u)
        if k=='t': return pt(u,o,T+z)
        if k=='a': return pt(u,o,z)
        t=(z-ZJ-.006)/(ZT-.012-ZJ-.006);z=lerp(ZJ+.006,T-.012,t) if abs(u)>sst else z;o=face(u,z)
        return pt(u,o,z)
    m=M();grid(m,len(U),len(rows),fu);m.warp(w);m.obj('HR_bumper_paint','BODY','H_paint',col,40,False,flip=True);paint=m

    US=fl(lines(-Sm,Sm,.030,[(pl.sx(.80),.20,.012),(-pl.sx(.80),.20,.012)]));m=M();sec=[(-.010,-.0050),(-.001,-.0052),(.0022,-.0036),(.0034,0),(.0022,.0036),(-.001,.0052),(-.010,.0050)]
    loft(m,[[pt(u,o,ZJ+b) for o,b in sec] for u in US]);m.warp(w).obj('HR_bumper_strip','BODY','H_chrome',col,40)

    def zb(u):
        x=abs(abs(float(np.interp(abs(u),pl.s,pl.q[:,0])))-EX) if abs(u)<pl.Sb else 9;return ZB+.080*(1-ss(.088,.110,x))+.030*ss(pl.Sb,Sm,abs(u))+.010*(1-ss(.18,.42,abs(u)))
    UV_=fl(lines(-Sm,Sm,.034,[(pl.sx(EX),.115,.0075),(-pl.sx(EX),.115,.0075),(pl.sx(.80),.17,.012),(-pl.sx(.80),.17,.012)]));PR=[]
    for o,t in ((-.014,0),(-.0055,.0005),(-.0040,.0040)): PR.append((o,t,0))
    for q in range(1,15): t=q/14;PR.append((-.004+.004*math.sin(pi*min(1,t*2.2)) if t<.45 else -.004-.050*((t-.45)/.55)**1.9,t,1))
    for o,dz in ((-.0575,-.0012),(-.063,-.0014),(-.075,.0005),(-.110,.004),(-.170,.012)): PR.append((o,dz,2))
    def fv(i,j):
        u=UV_[i];o,t,k=PR[j];b=zb(u);a=ZJ-.0052
        z=a-t if k==0 else lerp(a-.004,b,t) if k==1 else b+t
        if k==1:
            fz=(z-.345)/.045
            if 0<fz<1 and abs(u)<pl.sx(.42): o-=.007*ss(0,.12,fz)*ss(0,.12,1-fz)*ss(0,.03,pl.sx(.42)-abs(u))
        if k==1: o*=1-.7*ss(pl.Sb-.25,pl.Sb+.1,abs(u))
        return pt(u,o,z)
    m=M();grid(m,len(UV_),len(PR),fv);m.warp(w);m.obj('HR_bumper_valance','BODY','HR_valance',col,50,False,flip=True);val=m

    yi=-2.962;m=M();TU=lines(-sst+.012,sst-.012,.02);_u=np.linspace(-sst,sst,900);_e=w.many(np.stack([_u,0*_u+.565,0*_u],1));at=lambda u:Vector((float(np.interp(u,_u,_e[:,0])),float(np.interp(u,_u,_e[:,1])),0))
    R=[]
    for u in TU:
        p=at(u);y=p.y;c=[(y+.0010-.0062,ZT-.020),(y-.0068,ZT-.019),(y-.0072,ZT-.004)]
        c+=[(y-.0072+.0065*(1-math.cos(t)),ZT-.004+.0065*math.sin(t)) for t in np.linspace(.3,pi/2,5)]+[(yi,ZT+.0025),(yi,ZT+.0007),(y+.004,ZT+.0007),(y-.0040,ZT-.004)]
        R.append([(p.x,a,b) for a,b in c])
    loft(m,R);m.obj('HR_step_plate','BODY','HR_tread',col,35)
    m=M();fr=(.16,.33,.50,.67,.84)
    for q in fr:
        R=[]
        for i,u in enumerate(lines(-sst+.040,sst-.040,.030)):
            p=at(u);a=lerp(p.y,yi,q);n_=1 if .02<(u+sst-.04)/(2*sst-.08)<.98 else .75;wv=.0003*noise.noise(Vector((u*9,q*30,1)))
            R.append([(p.x,a+dx*n_,ZT+.0024+dz*n_+wv) for dx,dz in ((-.0046,-.0004),(-.0043,.0022),(-.0034,.0033),(-.0012,.0036),(-.0006,.0028),(.0006,.0028),(.0012,.0036),(.0034,.0033),(.0043,.0022),(.0046,-.0004))])
        loft(m,R)
    m.obj('HR_step_ribs','BODY','HR_rib',col,40)
    m=M()
    for x in np.linspace(-.66,.66,7): rev(m,[(.0052,0),(.0052,.0006),(.0042,.0014),(.0024,.0019),(.0003,.0020)],(x,-2.976,ZT+.0024),(0,0,1),20,0,True,True)
    m.obj('HR_step_rivets','BODY','H_chrome',col,50)

    def onto(mm,fz): mm.v=[(p[0],p[1],p[2]-fz(p[0],p[1])) for p in mm.v];return mm.warp(w)
    vo=lambda u,z:float(np.interp((ZJ-.0092-z)/(ZJ-.0092-zb(u)),[q[1] for q in PR if q[2]==1],[q[0] for q in PR if q[2]==1]))
    for sd in (-1,1):
        T='R' if sd>0 else 'L';c=sd*pl.sx(.80);L=[]
        def dens(P_):
            o=[]
            for i in range(len(P_)):
                a,b=Vector(P_[i]),Vector(P_[(i+1)%len(P_)]);n=max(1,int((b-a).length/.006));o+=[tuple(a.lerp(b,k/n)) for k in range(n)]
            return o
        O=dens(rrect(c,.415,.150,.034,.008,5));m=M();loft(m,[[(a,b,d) for a,b in inset(O,i)] for i,d in ((-.004,.002),(-.004,-.0012),(-.003,-.0024),(-.0008,-.0024),(0,-.0012),(0,.002))],0,0,closed=True);onto(m,vo).obj(f'HR_reflector_frame_{T}','BODY','H_plastic',col)

        m=M();us=lines(-.0745,.0745,.004,[(-.0745,.004,.0008),(.0745,.004,.0008)]);zs=lines(-.0165,.0165,.004,[(-.0165,.004,.0008),(.0165,.004,.0008)])
        def rf(i,j):
            a,b=us[i],zs[j];h=.0165;r=.0075
            if abs(b)>h-r: lim=.0745-r+math.sqrt(max(0,r*r-(abs(b)-h+r)**2));a=a*lim/.0745
            dd=-sdr(a,b,0,0,.149,.033,r);return (c+a,.415+b,-.0004-.0026*math.sqrt(max(0,1-(1-min(1,max(0,dd)/.0035))**2)))
        grid(m,len(us),len(zs),rf);onto(m,vo).obj(f'HR_reflector_{T}','BODY','HR_reflex',col,50,False)
    m=M()
    for x in (-.70,-.12,.16,.70):
        c=pl.sx(x);z=.505
        loft(m,[[(c+a*r,z+b*r,d) for a,b in circ(1,28)] for r,d in ((.0122,.002),(.0122,-.0008),(.0114,-.0016),(.0100,-.0016),(.0097,-.0002),(.0091,-.0002),(.0088,-.0014),(.0070,-.0018))])
    onto(m,face).obj('HR_parking_sensors','BODY','HR_black',col,40)

    dq=lambda L:[tuple(Vector(L[i-1]).lerp(Vector(L[i]),k/4)) for i in range(len(L)) for k in range(4)]
    O=dq(rrect(TX,TZ,.072,.072,.0110,6));m=M();loft(m,[[(a,b,d) for a,b in inset(O,i)] for i,d in ((0,.002),(0,-.00012),(.002,-.00012),(.002,.002))],0,0,closed=True);onto(m,face).obj('HR_tow_gap','BODY','HR_black',col)
    m=M();n=17;G=[]
    for j in range(n):
        for i in range(n):
            q=lambda k:.0349*math.copysign(1-(1-abs(2*k/(n-1)-1))**1.6,k-(n-1)/2);a,b=q(i),q(j);h=.0349;r=.010
            if abs(b)>h-r: a*=(h-r+math.sqrt(max(0,r*r-(abs(b)-h+r)**2)))/h
            dd=max(0,-sdr(a,b,0,0,2*h,2*h,r));G.append((TX+a,TZ+b,.0012-.0017*math.sqrt(max(0,1-(1-min(1,dd/.0015))**2))))
    grid(m,n,n,lambda i,j:G[j*n+i]);onto(m,face).obj('HR_tow_cover','BODY','H_paint',col,60,False)
    m=M();pad(m,rrect(TX+.026,TZ-.0352,.011,.0030,.0014,3),.0,-.0006,.0001);onto(m,face).obj('HR_tow_notch','BODY','HR_black',col)
    exhaust(col,w,EX,rg)

    mud=M();yr=lambda c:ss(-2.2,-3.0,c.y)
    for p,n in scatter(val,400,lambda c:(.05+2.2*ss(.45,.31,c.z))*(.05+math.exp(-((abs(c.x)-EX)/.11)**2)+1.2*ss(-2.62,-2.2,c.y)),rg):
        n=n if n.dot(Vector((p.x*.4,-.6,-.1)))>0 else -n;r=min(.0065,.0013*math.exp(rg.gauss(.10,.60)));clump(mud,p,n,r,rg,rg.uniform(.3,.6),2 if r>.0036 else 1)
    for p,n in scatter(paint,110,lambda c:(ss(.62,.47,c.z)+.03)*(.2+1.5*ss(.45,.93,abs(c.x))),rg):
        n=n if n.dot(Vector((p.x*.4,-.6,.0)))>0 else -n;r=min(.0040,.0009*math.exp(rg.gauss(.1,.5)));clump(mud,p,n,r,rg,.38,1)
    ed=[]
    j0=17*len(UV_);ed=[(u,Vector(val.v[j0+i])) for i,u in enumerate(UV_) if abs(u)<=Sm]
    nb=0
    for u,a in ed:
        near=math.exp(-((abs(a.x)-EX)/.13)**2)+ss(-2.62,-2.2,a.y);g=noise.noise(Vector((u*9,3.3,0)))*.8+.5*near-.22
        if g>.05 and rg.random()<.8*min(1,g*3):
            for k in range(rg.choice((1,2,3,4))): r=rg.uniform(.0018,.0058)*(.7+g);clump(mud,a+Vector((rg.uniform(-.010,.010),rg.uniform(0,.020),-.2*r*k)),(rg.uniform(-.4,.4),rg.uniform(-.4,.4),-1),r,rg,rg.uniform(.6,1.2),2 if r>.0036 else 1,rough=.7);nb+=1
    for i in range(70): u=rg.uniform(-sst,sst);p=at(u);a=lerp(p.y,yi,rg.random()**2*.9);clump(mud,(p.x,a,ZT+.0026),(0,0,1),rg.uniform(.0006,.0026),rg,.6,1)
    mud.obj('HR_salt_mud','BODY','HR_salt',col,60)
    wat=M()
    for i in range(46): u,a=rg.choice(ed);hang(wat,a+Vector((rg.uniform(-.006,.006),rg.uniform(0,.004),.0002)),rg.uniform(.0014,.0027),rg.uniform(.004,.008))
    for p,n in scatter(paint,170,lambda c:1 if c.z>ZJ+.012 else 0,rg):
        n=n if n.dot(Vector((p.x*.4,-.6,.25)))>0 else -n;r=min(.0030,.0007*math.exp(rg.gauss(.2,.6)));cap(wat,p,n,r,r*rg.uniform(.42,.6),rg,12 if r>.0014 else 8,4 if r>.0014 else 3,rg.uniform(.006,.03) if r>.0015 and rg.random()<.3 and n.z<.5 else 0)
    for i in range(60): u=rg.uniform(-sst+.03,sst-.03);p=at(u);r=min(.0045,.0010*math.exp(rg.gauss(.3,.6)));cap(wat,(p.x,lerp(p.y,yi,rg.uniform(.02,.98)),ZT+.0025),(0,0,1),r,r*.4,rg,12 if r>.0016 else 8,3)
    wat.obj('HR_bumper_water','BODY','HR_water',col,80)

def exhaust(col,w,EX,rg):
    zc=.324;wat=M()
    for sd in (-1,1):
        T='R' if sd>0 else 'L';x0=sd*EX;yf=w(w.p.sx(x0),.40).y+.020;n=8
        O=rpoly([(-.066,-.030),(.066,-.030),(.075,.031),(-.075,.031)],[.022,.022,.018,.018],n);O=[p for p in O]

        Q=[(.0050,.155),(.0004,.150),(0,.030),(0,.008),(.0005,.0030),(.0016,.0008),(.0030,0),(.0045,.0008),(.0055,.0030),(.0060,.010),(.0062,.040),(.0070,.090)];m=M();R=[];uv=[]
        for i,d in Q:
            I=inset(O,i);R.append([(x0+a*sd,yf+d+.10*max(0,-b)*max(0,1-d/.15)+.0,zc+b) for a,b in I])
        k=len(O);loft(m,R,False,False);m.uv=[((d if j>6 else -d)*1.0,zc) for j,(i,d) in enumerate(Q) for _ in range(k)];m.obj(f'HR_exhaust_tip_{T}','BODY','HR_tip',col,50)

        m=M();I=inset(O,.0065);loft(m,[[(x0+a*sd,yf+.078,zc+b) for a,b in I],[(x0+.0285*math.cos(t),yf+.082,zc+.0255*math.sin(t)) for t in [math.atan2(b,a*sd) for a,b in I]]],False,False);m.obj(f'HR_exhaust_baffle_{T}','BODY','HR_soot',col)
        N=56;R=[]
        for r,d,q in ((.0262,.13,0),(.0268,.092,.4),(.0275,.066,1),(.0268,.0600,1.3),(.0245,.0592,1.5),(.0222,.0625,1.6),(.0212,.075,1.2),(.0212,.115,.6),(.0212,.24,0)):
            ring=[]
            for i in range(N):
                t=2*pi*i/N;c=Vector((math.cos(t),math.sin(t),0));f=.0011*q*(noise.noise(c*5+Vector((sd,d*50,0)))+.6*noise.noise(c*14+Vector((d*90,sd,2)))+.5)*(.6+.5*math.sin(t));ring.append((x0+c.x*(r-(f if d>.0592 and r<.026 else -f)),yf+d-f*.6,zc+c.y*(r-(f if r<.024 else -f))))
            R.append(ring)
        m=M();loft(m,R,False,True);m.obj(f'HR_exhaust_pipe_{T}','BODY','HR_soot',col,60)

        m=M();Q=[Vector(p) for p in ((x0,yf+.12,zc),(x0,yf+.20,.312),(sd*.545,yf+.33,.297),(sd*.47,-2.515,.297),(sd*.43,-2.50,.308),(sd*.385,-2.50,.320))]
        cr=lambda a,b,c,d,t:.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
        way=lambda Q:[tuple(cr(Q[max(0,k-1)],Q[k],Q[k+1],Q[min(len(Q)-1,k+2)],t/5)) for k in range(len(Q)-1) for t in range(5)]+[tuple(Q[-1])]
        tube(m,way(Q),circ(.029,18),False,(0,0,1))
        if sd>0: tube(m,way([Vector(p) for p in ((.500,-2.285,.335),(.497,-2.33,.322),(.455,-2.395,.300),(.385,-2.44,.306),(.33,-2.46,.318))]),circ(.0325,18),False,(0,0,1))

        m=M();tube(m,[(x0-sd*.03,yf+.22,zc+.03),(x0-sd*.03,yf+.215,zc+.075),(x0-sd*.03,yf+.22,.402)],rrect(0,0,.012,.026,.004,3),False,(0,1,0));m.obj(f'HR_exhaust_hanger_{T}','BODY','H_rubber',col)

        for dx,r,L in ((.012,.0031,.0105),(-.020,.0019,.0052),(.034,.0015,.0040)): hang(wat,(x0+dx*sd,yf+.0040,zc-.0292),r,L,18)
        for i in range(14): cap(wat,(x0+rg.uniform(-.055,.055),yf+rg.uniform(.010,.045),zc-.0236),(0,0,1),rg.uniform(.001,.0035),rg.uniform(.0006,.0014),rg,12,4)
    wat.obj('HR_exhaust_water','BODY','HR_water',col,80)
    m=M();E=[(a,b) for a,b in circ(.105,36,.056)];R=[]
    for x,k in ((-.40,.90),(-.396,.97),(-.385,1),(.385,1),(.396,.97),(.40,.90)): R.append([(x,-2.50+a*k,.326+b*k) for a,b in E])
    loft(m,R);tube(m,[(-.385+.004*0,0,0),(-.38,0,0)],circ(.0001,3)) if 0 else None;m.obj('HR_muffler','BODY','HR_steel',col,40)

LODN={'HR_bumper_paint':1100,'HR_bumper_valance':1300,'HR_bumper_strip':380,'HR_lens_red':260,'HR_lens_clear':120,'HR_guide':320,'HR_step_ribs':160,'HR_plate_letters':420,'HR_plate_frame':140,'HR_handle_grip':160}
LODCUT=('water','salt_mud','led_base','rivets','sensors','sticker','bolts','keyway','lock','lamp_led','lamp_lens','tow_','hanger','baffle','guide_tray','notch','gasket','bowls','chmsl_led','plate_lamp','run_','pipe')
def build(col,lod=False):
    """render script"""
    global LODX;LODX=lod;had=set(col.objects);parents(col);bumper(col)
    for s in (1,-1): lamp(col,s)
    chmsl(col);door(col);L=[o for o in col.objects if o not in had and o.name.startswith('HR_')]
    if lod:
        for o in list(L):
            if o.type!='MESH' or any(k in o.name for k in LODCUT): L.remove(o);d=o.data;bpy.data.objects.remove(o);(bpy.data.lights if isinstance(d,bpy.types.Light) else bpy.data.meshes).remove(d);continue
            tri=sum(len(p.vertices)-2 for p in o.data.polygons);want=LODN.get(o.name.split('.')[0].replace('_L','').replace('_R',''),110)
            if tri>want:
                q=o.modifiers.new('d','DECIMATE');q.ratio=want/tri;q.use_collapse_triangulate=True;me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));old=o.data;o.modifiers.clear();o.data=me;bpy.data.meshes.remove(old)
            o.name=o.name.split('.')[0]+'_LOD';o.data.name=o.name
    return L

if __name__=='__main__':

    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    c=bpy.data.collections.new('HERO_hearse');bpy.context.scene.collection.children.link(c);L=build(c);bpy.context.view_layer.update()
    tot=0
    for o in L:
        if o.type!='MESH': continue
        me=o.data;t=sum(len(p.vertices)-2 for p in me.polygons);tot+=t;w=np.array([o.matrix_world@v.co for v in me.vertices]);b=bmesh.new();b.from_mesh(me);nm=sum(1 for e in b.edges if len(e.link_faces)>2);op=sum(1 for e in b.edges if len(e.link_faces)==1);b.free()
        if not np.isfinite(w).all(): print('!! 坏顶点',o.name)
        print(f'{o.name:26s} {t:7d} 面 非流形{nm} 开边{op}  min {w.min(0).round(3)} max {w.max(0).round(3)}')
    for n,d in (('HR_bumper_paint',(0,-1,0)),('HR_bumper_valance',(0,-1,0)),('HR_lens_red_R',(0,-1,0)),('HR_lens_red_L',(0,-1,0)),('HR_reflector_L',(0,-1,0))):
        me=bpy.data.objects[n].data;k=max(me.polygons,key=lambda f:-f.center.y);print(n,'最外面的法线',k.normal[:])
    print('三角面合计',tot);print('灯驱动对着',{v.targets[0].id.name for m in bpy.data.materials if m.name.startswith(DRIVEN) for f in m.node_tree.animation_data.drivers for v in f.driver.variables});X=bpy.data.collections.new('HERO_hearse_LOD');bpy.context.scene.collection.children.link(X);Q=build(X,lod=True);print('LOD',len(Q),sum(len(p.vertices)-2 for o in Q for p in o.data.polygons),[(o.name,len(o.data.polygons)) for o in Q if len(o.data.polygons)>300])
    for o in Q: o.hide_render=True;a=sys.argv
    if '--' in a and len(a)>a.index('--')+1: bpy.ops.wm.save_as_mainfile(filepath=a[a.index('--')+1],compress=True)
