"""render script"""
import bpy,bmesh,math,os,random
import numpy as np
from mathutils import Vector as V,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'tex'); pi=math.pi
W,HT,Z0=1.0,2.05,.012; GAP=.005; FACE=.006; PIV=(.502,.020); ZB=(.42,1.08,1.74); THROW=.045; JX=.505; JZ=Z0+HT+GAP; FL=.008
ZL,XL=1.32,-.385
OLD=('门框','门框.001','门框.002','门槛','合页','合页.001','合页.002')

def _vn(x,y,s):
    xi=np.floor(x).astype(np.int64); yi=np.floor(y).astype(np.int64); fx=x-xi; fy=y-yi; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy)
    def h(a,b): n=(a*374761393+b*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
    return (h(xi,yi)*(1-fx)+h(xi+1,yi)*fx)*(1-fy)+(h(xi,yi+1)*(1-fx)+h(xi+1,yi+1)*fx)*fy
def fbm(x,y,s=0,o=4,r=.5):
    x=np.asarray(x,float); y=np.asarray(y,float); a=0; t=0; k=1.
    for i in range(o): a=a+k*(_vn(x*2**i+17.3*i,y*2**i+9.1*i,s+i)-.5); t+=k; k*=r
    return a/t*2
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)

class Kit:
    def __init__(s,root,sy): s.root=root; s.sy=sy; s.col=bpy.context.scene.collection
    def link(s,o,p=None): s.col.objects.link(o); o.parent=p or s.root; return o
    def empty(s,n,loc,p=None): o=bpy.data.objects.new(n,None); o.empty_display_size=.05; o.location=loc; return s.link(o,p)
    def mesh(s,n,v,f,m,p=None,e=None,uv=None,flip=False,ang=32,recalc=True,org=None):
        """render script"""
        v=np.array(v,float).reshape(-1,3)
        if flip and s.sy<0: v[:,1]*=-1; f=[tuple(q)[::-1] for q in f]
        if org is not None: v=v-np.array(org,float)
        me=bpy.data.meshes.new(n); me.from_pydata(v.tolist(),[],[tuple(int(i) for i in q) for q in f]); me.materials.append(m)
        if uv is not None:
            l=me.uv_layers.new(name='UV'); ix=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',ix); l.data.foreach_set('uv',np.asarray(uv,np.float32)[ix].ravel())
        a=me.attributes.new('e','FLOAT','POINT'); a.data.foreach_set('value',np.broadcast_to(np.asarray(0. if e is None else e,np.float32),(len(v),)).copy())
        if recalc: b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(ang))
        o=s.link(bpy.data.objects.new(n,me),p)
        if org is not None: o.location=org
        return o
def T(loc,ax='Z',rot=0):
    q={'Z':Matrix(),'X':Matrix.Rotation(pi/2,4,'Y'),'-X':Matrix.Rotation(-pi/2,4,'Y'),'Y':Matrix.Rotation(-pi/2,4,'X'),'-Y':Matrix.Rotation(pi/2,4,'X')}[ax]
    return Matrix.Translation(loc)@q@Matrix.Rotation(rot,4,'Z')
def ap(M,v): return [tuple(M@V(p)) for p in v]
def join(L):
    vs=[];fs=[];es=[]
    for v,f,e in L: n=len(vs); vs+=list(v); fs+=[tuple(i+n for i in q) for q in f]; es+=list(np.broadcast_to(np.asarray(e,float),(len(v),)))
    return vs,fs,es
def box(c,sz,r=.0012,e=.55,seg=2,M=None):
    """render script"""
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); [setattr(v,'co',V((v.co.x*sz[0],v.co.y*sz[1],v.co.z*sz[2]))) for v in b.verts]
    if r: bmesh.ops.bevel(b,geom=b.edges[:],offset=min(r,min(sz)*.45),segments=seg,profile=.5,affect='EDGES')
    b.verts.ensure_lookup_table(); v=[p.co.copy() for p in b.verts]; f=[tuple(x.index for x in q.verts) for q in b.faces]; b.free()
    return [tuple((M@p if M else p)+V(c)) for p in v],f,[e]*len(v)
def lathe(pr,M,seg=32,e=.5,hexn=False,wob=0.):
    """render script"""
    v=[];f=[];k=len(pr)
    for j,(r,h) in enumerate(pr):
        for i in range(seg):
            a=2*pi*i/seg; q=r
            if hexn: b=(a+pi/6)%(pi/3)-pi/6; q=min(r,hexn/math.cos(b))
            if wob: q*=1+wob*math.sin(3*a+j*1.7)+wob*.6*math.sin(7*a+j)
            v.append((q*math.cos(a),q*math.sin(a),h))
    for j in range(k-1): f+=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for i in range(seg)]
    if pr[0][0]>0: f.append(tuple(range(seg))[::-1])
    if pr[-1][0]>0: f.append(tuple(range((k-1)*seg,k*seg)))
    ee=[x for x in (e if isinstance(e,(list,tuple)) else [e]*k) for _ in range(seg)]
    return ap(M,v),f,ee
def rodp(r,h0,h1,c=.0015): return [(r-c,h0),(r-c*.3,h0+c*.3),(r,h0+c),(r,h1-c),(r-c*.3,h1-c*.3),(r-c,h1)]
def tube(P,r,seg=12,e=0.,cap=True):
    P=[V(p) for p in P]; v=[];f=[]; n=len(P); up=None
    for i,p in enumerate(P):
        t=(P[min(n-1,i+1)]-P[max(0,i-1)]).normalized()
        if up is None: up=t.orthogonal().normalized()
        up=(up-t*up.dot(t)).normalized(); b=t.cross(up); q=r(i/(n-1)) if callable(r) else r
        v+=[tuple(p+up*q*math.cos(2*pi*a/seg)+b*q*math.sin(2*pi*a/seg)) for a in range(seg)]
    for i in range(n-1): f+=[(i*seg+a,i*seg+(a+1)%seg,(i+1)*seg+(a+1)%seg,(i+1)*seg+a) for a in range(seg)]
    if cap: f+=[tuple(range(seg))[::-1],tuple(range((n-1)*seg,n*seg))]
    ee=[(e(i/(n-1)) if callable(e) else e) for i in range(n) for _ in range(seg)]
    return v,f,ee
def smooth_path(P,n=48):
    """render script"""
    P=[V(p) for p in P]; Q=[P[0]*2-P[1],*P,P[-1]*2-P[-2]]; o=[]
    for i in range(1,len(Q)-2):
        k=max(2,round(n/(len(P)-1)))
        for j in range(k): t=j/k; a,b,c,d=Q[i-1:i+3]; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-1]]
def bent(P,R,seg=10):
    """render script"""
    P=[V(p) for p in P]; o=[P[0]]
    for i in range(1,len(P)-1):
        a=(P[i-1]-P[i]).normalized(); b=(P[i+1]-P[i]).normalized(); th=a.angle(b); t=min(R/math.tan(th/2),.49*min((P[i-1]-P[i]).length,(P[i+1]-P[i]).length)); p0,p1=P[i]+a*t,P[i]+b*t
        for k in range(seg+1): u=k/seg; o.append(p0*(1-u)**2+P[i]*2*u*(1-u)+p1*u*u)
    o.append(P[-1]); q=[o[0]]
    for p in o[1:]:
        n=max(1,int((p-q[-1]).length/.012)); s=q[-1].copy(); q+=[s.lerp(p,(j+1)/n) for j in range(n)]
    return q
def ring2(w,h,rc,N):
    P=[];
    for cx,cy,a0 in((w/2-rc,h/2-rc,0),(-w/2+rc,h/2-rc,pi/2),(-w/2+rc,-h/2+rc,pi),(w/2-rc,-h/2+rc,3*pi/2)): P+=[(cx+rc*math.cos(a0+pi/2*k/8),cy+rc*math.sin(a0+pi/2*k/8)) for k in range(9)]
    P=[(w/2,0)]+P+[(w/2,0)]; P=np.array(P); d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; t=np.arange(N)/N*d[-1]; return np.c_[np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])]
def holeplate(w,h,rc,hw,hh,th,M,N=64,ch=.0008,e=.6,deep=None):
    """render script"""
    A=lambda k: ring2(w-2*k,h-2*k,max(1e-4,rc-k),N); B=lambda k: ring2(hw+2*k,hh+2*k,hh/2+k-1e-5,N)
    L=[(A(0),0,e),(A(0),th-ch,e),(A(ch),th,e),(B(ch),th,e*1.1),(B(0),th-ch,e*1.1),(B(0),-(deep or 0),e*.3)]
    v=[(x,y,z) for q,z,_ in L for x,y in q]; f=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(L)-1) for i in range(N)]
    return ap(M,v),f,[x for *_,x in L for _ in range(N)]
def weld(a,b,n,r=.0042,seed=0,pitch=.0042,fl=.6,spat=0):
    """render script"""
    a,b,n=V(a),V(b),V(n).normalized(); t=(b-a); L=t.length; t.normalize(); s=t.cross(n); m=max(6,int(L/.00095)); k=9; R=random.Random(seed); z=np.arange(m+1)/m*L
    w=1+.22*fbm(z*60,z*0+seed,seed,3); sh=.0011*fbm(z*38,z*0+3.3,seed+5,3); ph=np.cumsum(np.r_[0,np.diff(z)/(pitch*(1+.35*fbm(z[1:]*90,z[1:]*0,seed+9,2)))]); en=np.clip(np.minimum(z,L-z)/.004,0,1)**.5; v=[];f=[]
    for i in range(m+1):
        for j in range(k):
            c=pi*j/(k-1); x=math.cos(c); q=(ph[i]+.55*x*x)%1.; h=(.72+.34*q-(.13 if q>.93 else 0))*math.sin(c)**.8; v.append(tuple(a+t*z[i]+s*(x*r*1.15*w[i]*(.75+.25*en[i])*(1+.06*q)+sh[i])+n*(h*r*fl*w[i]*en[i]-.0004)))
    f=[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(m) for j in range(k-1)]
    for _ in range(int(L/.006) if spat else 0):
        p=a+t*R.uniform(.15,.85)*L+s*R.choice((-1,1))*R.uniform(r*1.4,spat); q=R.uniform(.0003,.0009); b0=len(v); v+=[tuple(p+t*q*x+s*q*y+n*q*z_) for x,y,z_ in((1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,.9))]; f+=[(b0,b0+1,b0+4),(b0+1,b0+2,b0+4),(b0+2,b0+3,b0+4),(b0+3,b0,b0+4)]
    return v,f,[.42]*len(v)

class G:
    def __init__(s,name):
        m=bpy.data.materials.new('钢门LOOK_'+name); m.use_nodes=True; s.m=m; s.N=m.node_tree.nodes; s.L=m.node_tree.links; s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED'); s.p=s.b.inputs; s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL')
        tc=s.n('TexCoord'); s.ob=tc.outputs['Object']; s.uv=tc.outputs['UV']; oi=s.n('ObjectInfo'); cb=s.n('CombineXYZ')
        for i in range(3): s.L.new(oi.outputs['Random'],cb.inputs[i])
        q=s.n('VectorMath'); q.operation='MULTIPLY_ADD'; s.L.new(cb.outputs[0],q.inputs[0]); q.inputs[1].default_value=(3.1,5.3,7.7); s.L.new(s.ob,q.inputs[2]); s.v=q.outputs[0]
    def n(s,t): return s.N.new('ShaderNode'+t)
    def put(s,v,i):
        if isinstance(v,(int,float)): i.default_value=v
        elif isinstance(v,tuple): i.default_value=(*v,1) if len(v)==3 else v
        else: s.L.new(v,i)
    def ma(s,op,a,b=0.,c=0.,clamp=False):
        q=s.n('Math'); q.operation=op; q.use_clamp=clamp
        for i,x in enumerate((a,b,c)): s.put(x,q.inputs[i])
        return q.outputs[0]
    def add(s,*a):
        r=a[0]
        for x in a[1:]: r=s.ma('ADD',r,x)
        return r
    def mul(s,*a):
        r=a[0]
        for x in a[1:]: r=s.ma('MULTIPLY',r,x)
        return r
    def inv(s,a): return s.ma('SUBTRACT',1.,a)
    def mix(s,f,a,b,op='MIX'): q=s.n('Mix'); q.data_type='RGBA'; q.blend_type=op; s.put(f,q.inputs[0]); s.put(a,q.inputs[6]); s.put(b,q.inputs[7]); return q.outputs[2]
    def nz(s,sc,det=4,ro=.6,st=None,dist=0,v=None):
        q=s.n('TexNoise'); v=v or s.v
        for k,x in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',dist)): q.inputs[k].default_value=x
        if st: m=s.n('Mapping'); m.inputs['Scale'].default_value=st; s.L.new(v,m.inputs[0]); v=m.outputs[0]
        s.L.new(v,q.inputs['Vector']); return q.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.,lin=False):
        q=s.n('MapRange'); q.interpolation_type='LINEAR' if lin else 'SMOOTHSTEP'; s.put(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def bump(s,h,d,st=1.,nrm=None):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=d; s.L.new(h,q.inputs['Height'])
        if nrm: s.L.new(nrm,q.inputs['Normal'])
        return q.outputs[0]
    def attr(s,n='e'): q=s.n('Attribute'); q.attribute_name=n; return q.outputs['Fac']
    def sep(s,x): q=s.n('SeparateColor'); s.L.new(x,q.inputs[0]); return q.outputs
    def img(s,f,cs='sRGB',v=None,box=0):
        q=s.n('TexImage'); i=bpy.data.images.load(os.path.join(TEX,f),check_existing=True); i.colorspace_settings.name=cs; q.image=i; v=v or s.uv
        if box: q.projection='BOX'; q.projection_blend=.2; m=s.n('Mapping'); m.inputs['Scale'].default_value=(box,)*3; s.L.new(s.v,m.inputs[0]); v=m.outputs[0]
        else: q.extension='EXTEND'
        s.L.new(v,q.inputs[0]); return q.outputs[0]
    def nrmz(s): q=s.n('NewGeometry'); x=s.n('SeparateXYZ'); s.L.new(q.outputs['Normal'],x.inputs[0]); return x.outputs[2]
    def done(s,col,ro,me=0.,nrm=None):
        s.put(col,s.p['Base Color']); s.put(ro,s.p['Roughness']); s.put(me,s.p['Metallic'])
        if nrm: s.L.new(nrm,s.p['Normal'])
        return s.m
def _paint(name,face=None,dirt=1.):
    """render script"""
    g=G(name); e=g.attr(); n1=g.nz(44,9,.66,dist=.35); n2=g.nz(6.5,4,.6); fine=g.nz(420,3,.6); v=g.add(n1,g.mul(e,.175),g.mul(g.ma('SUBTRACT',n2,.5),.34))
    if face: M=g.sep(g.img(face+'_mask.jpg','Non-Color')); D=g.img(face+'_dirt.jpg'); v=g.add(v,M[0],-.5); gl=g.mul(g.ma('SUBTRACT',M[1],.5),dirt); bl=M[2]
    else: gl=0.; bl=g.mul(g.ramp(v,.50,.66),.55,g.ramp(g.nz(30,4,.6,(1,1,.10)),.45,.7))
    a1=g.ramp(v,.662,.668); a2=g.ramp(v,.681,.688); a3=g.ramp(v,.704,.716); lift=g.ramp(v,.632,.661)
    brush=g.nz(150,3,.55,(1.,1.,.045)); lay=g.nz(2.4,4,.6)
    top=g.mix(lay,(.118,.158,.124),(.172,.210,.165)); top=g.mix(g.mul(g.ramp(brush,.35,.7),.22),top,(.21,.25,.20)); top=g.mix(g.mul(lift,.40),top,(.085,.070,.045))
    rust=g.img('steeldoor_rust.jpg',box=2.6); c=g.mix(a1,top,(.045,.098,.094)); c=g.mix(a2,c,g.mix(g.nz(70,3),(.17,.040,.020),(.27,.075,.035))); c=g.mix(a3,c,rust)
    c=g.mix(g.mul(bl,.62,g.inv(a3)),c,(.135,.058,.022))
    if face: c=g.mix(dirt,c,g.mix(1.,c,g.mix(1.,D,(3.05,3.05,3.05),'MULTIPLY'),'MULTIPLY'))
    else: ds=g.mul(g.ramp(g.nz(11,6,.65),.42,.72),.5*dirt); c=g.mix(ds,c,(.040,.036,.028))
    up=g.mul(g.ramp(g.nrmz(),.55,.95),.75*dirt); c=g.mix(up,c,(.150,.138,.115))
    bare=g.mul(g.ramp(e,.90,1.0),g.ramp(n1,.47,.60),a2); c=g.mix(bare,c,(.36,.35,.33))
    ro=g.add(.36,g.mul(n2,.22),g.mul(fine,.10),gl,g.mul(a3,.34),g.mul(up,.35),g.mul(bare,-.30)); ro=g.ma('MINIMUM',g.ma('MAXIMUM',ro,.16),.96)
    h=g.add(g.mul(a1,-.30),g.mul(a2,-.30),g.mul(a3,-.40),g.mul(lift,.16),g.mul(a3,rust_h:=g.nz(260,5,.7),.45)); nr=g.bump(g.add(g.mul(brush,.6),g.mul(fine,.25),g.mul(g.nz(24,3),1.1)),.00042,.8); nr=g.bump(h,.00075,1.,nr)
    g.p['Specular IOR Level'].default_value=.42; return g.done(c,ro,g.mul(bare,.95),nr)
def _steel(name,col,r0,r1,rusty=.5,scr=(1,1,1),polish=False,grease=0.):
    """render script"""
    g=G(name); e=g.attr(); n=g.nz(70,7,.68,dist=.4); n2=g.nz(9,4,.6); s1=g.nz(500,3,.6,scr); k=g.ramp(g.add(n,g.mul(n2,.5),-.25,g.mul(e,-.35) if polish else 0.),.62-.22*rusty,.80-.22*rusty)
    c=g.mix(g.mul(g.ramp(s1,.3,.7),.35),col,tuple(x*.55 for x in col)); c=g.mix(k,c,g.img('steeldoor_rust.jpg',box=3.4)); ro=g.add(r0,g.mul(k,r1-r0),g.mul(g.ma('SUBTRACT',s1,.5),.22),g.mul(g.ma('SUBTRACT',n2,.5),.20)); me=g.inv(g.mul(k,.8))
    if polish: c=g.mix(g.mul(g.ramp(e,.75,.15),.65),c,(.050,.043,.034)); ro=g.add(ro,g.mul(g.inv(e),.26))
    if grease: q=g.mul(g.ramp(g.nz(38,5,.62,(1,1,1),.8),.60-.25*grease,.70-.25*grease),.9); c=g.mix(q,c,(.030,.019,.009)); ro=g.mix(q,ro,(.17,.17,.17)); me=g.mul(me,g.inv(q));
    nr=g.bump(g.add(g.mul(s1,.35),g.mul(k,n,1.2)),.00035,.9); return g.done(c,g.ma('MAXIMUM',ro,.09) if not grease else ro,me,nr)
def _grease():
    g=G('旧黄油'); n=g.nz(90,5,.6,dist=.6); g.p['Coat Weight'].default_value=.6; g.p['Coat Roughness'].default_value=.12
    return g.done(g.mix(n,(.012,.008,.005),(.085,.045,.016)),g.ramp(n,.3,.7,.16,.42),0.,g.bump(n,.0012,.8))
def _dull(name,a,b,r0,r1,sc=40,bd=.0004,dust=.6,spec=.4):
    g=G(name); n=g.nz(sc,6,.65); f=g.nz(sc*9,3); c=g.mix(n,a,b); u=g.mul(g.ramp(g.nrmz(),.5,.95),dust,g.ramp(g.nz(25,4),.25,.6,.5,1.)); c=g.mix(u,c,(.17,.155,.13)); g.p['Specular IOR Level'].default_value=spec
    return g.done(c,g.add(r0,g.mul(n,r1-r0),g.mul(u,.4)),0.,g.bump(g.add(n,g.mul(f,.5)),bd,.8))
def _mortar():
    g=G('补的水泥'); n=g.nz(7,7,.66,dist=.4); f=g.nz(190,6,.72); p=g.nz(60,4,.6); t=g.nz(26,4,.55,(1,1,.12),.5); pit=g.ramp(p,.36,.30); c=g.mix(g.ramp(n,.3,.7),(.105,.100,.090),(.235,.225,.205)); c=g.mix(g.mul(f,.35),c,(.32,.31,.285)); c=g.mix(g.mul(pit,.7),c,(.045,.041,.035)); c=g.mix(g.mul(g.ramp(g.nz(15,5,.6,(1,1,.15)),.55,.75),.5),c,(.070,.052,.034))
    return g.done(c,.93,0.,g.bump(g.add(g.mul(t,.9),g.mul(f,.55),g.mul(pit,-.9)),.0026,.9))
def _note():
    g=G('纸条'); c=g.img('steeldoor_note.jpg'); g.p['Specular IOR Level'].default_value=.2; m=g.done(c,.88,0.,g.bump(g.add(g.nz(300,4),g.mul(g.nz(28,3),1.6)),.0005,.6))
    t=g.n('BsdfTranslucent'); g.L.new(c,t.inputs[0]); x=g.n('MixShader'); x.inputs[0].default_value=.18; g.L.new(g.b.outputs[0],x.inputs[1]); g.L.new(t.outputs[0],x.inputs[2]); g.L.new(x.outputs[0],g.out.inputs[0]); return m
def _alpha(g,a):
    t=g.n('BsdfTransparent'); x=g.n('MixShader'); g.put(a,x.inputs[0]); g.L.new(t.outputs[0],x.inputs[1]); g.L.new(g.b.outputs[0],x.inputs[2]); g.L.new(x.outputs[0],g.out.inputs[0]); return g.m
def _tape():
    g=G('旧胶带'); n=g.nz(60,4,.6,(1,.15,1)); e=g.attr(); g.done(g.mix(n,(.42,.31,.14),(.60,.48,.26)),g.ramp(n,.3,.7,.12,.34),0.,g.bump(n,.0006,.8)); return _alpha(g,g.add(.34,g.mul(e,.45),g.mul(g.ma('SUBTRACT',n,.5),.5)))
def _scratch(dirt):
    g=G('地上划痕'); r=g.sep(g.img('steeldoor_arc.jpg','Non-Color')); br=g.nz(120,5,.7); f=g.ramp(br,.30,.56); s=g.mul(r[0],f); k=g.mul(r[1],g.ramp(br,.36,.60)); d=g.mul(r[2],.20,f)
    c=g.mix(s,(.24,.23,.21),(.44,.43,.40)); c=g.mix(k,c,(.012,.012,.012)); g.done(c,.62,0.); return _alpha(g,g.ma('MINIMUM',g.add(g.mul(s,.85),g.mul(k,.80),d),.9))
def _led():
    g=G('门红灯'); q=g.p; q['Base Color'].default_value=(.22,.006,.004,1); q['Roughness'].default_value=.16; q['Coat Weight'].default_value=.5; q['Transmission Weight'].default_value=.25; q['Emission Color'].default_value=(1,.035,.012,1); q['Emission Strength'].default_value=.0; return g.m
def _lens():
    g=G('镜头玻璃'); g.p['Coat Weight'].default_value=1.; g.p['Coat Roughness'].default_value=.02; n=g.nz(200,4); return g.done((.006,.006,.012),g.ramp(n,.45,.75,.04,.30),0.)

def build(swing='in',note='in',cam=True,bell=True,scratch=True,mortar=1.,dirt=1.,seed=0,name='钢板门新'):
    root=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(root); root.empty_display_size=.15; sy=1 if swing=='in' else -1; k=Kit(root,sy); R=random.Random(2400+seed); mesh=k.mesh
    M=dict(pin=_paint('漆_里面','steeldoor_in',dirt),pout=_paint('漆_外面','steeldoor_out',dirt),paint=_paint('漆',None,dirt),iron=_steel('铁件',(.30,.285,.265),.34,.75,.62),bolt=_steel('门闩圆钢',(.60,.585,.56),.17,.6,.16,(.03,1,1),grease=.42),grip=_steel('磨亮的拉手',(.66,.63,.58),.13,.66,.42,(1,1,.1),polish=True),zinc=_steel('镀锌螺栓',(.42,.42,.41),.38,.8,.5),grease=_grease(),rub=_dull('黑胶',(.010,.010,.010),(.030,.028,.026),.55,.85,dust=.8),mor=_mortar(),dark=_dull('门腔里',(.016,.010,.008),(.050,.024,.016),.7,.95,dust=.9),
        shell=_dull('发黄的铁壳',(.30,.26,.17),(.43,.385,.27),.38,.62,14,.0003,.9),black=_dull('黑塑料',(.010,.010,.011),(.022,.022,.022),.32,.6,dust=.9),wire=_dull('门铃线',(.36,.33,.26),(.52,.48,.38),.4,.65,30),brass=_steel('黄铜锁芯',(.56,.37,.13),.22,.5,.25),led=_led(),lens=_lens(),note=_note(),tape=_tape())
    f3=lambda y: y*sy
    piv=(PIV[0],f3(PIV[1]),0); leaf=k.empty('leaf',piv); leaf.rotation_mode='XYZ'
    ym=f3(FACE-.025); yi,yo=ym+.025,ym-.025
    def lf(n,v,f,m,e=None,uv=None,**kw): return mesh(n,[(p[0]-piv[0],p[1]-piv[1],p[2]) for p in v],f,m,kw.pop('p',leaf),e,uv,**kw)

    def skin(n,inner,m):
        t=[0,.0003,.0009,.0017,.0028,.006,.012,.021]; xs=[-.5+a for a in t]+list(np.linspace(-.469,.469,80))+[.5-a for a in t[::-1]]; zs=t+list(np.linspace(.032,HT-.032,286))+[HT-a for a in t[::-1]]
        win=[(z,-.432,-.208,.026) for z in ZB] if inner else []
        for z,a,b,h in win:
            for q in(a,b): xs[min(range(len(xs)),key=lambda i:abs(xs[i]-q))]=q
            for q in(z-h-Z0,z+h-Z0): zs[min(range(len(zs)),key=lambda i:abs(zs[i]-q))]=q
        X,Zz=np.meshgrid(xs,zs); sg=1 if inner else -1; sd=11 if inner else 29
        d=np.minimum(np.minimum(X+.5,.5-X),np.minimum(Zz,HT-Zz)); r=.0024; y=-(r-np.sqrt(np.maximum(0,r*r-np.maximum(0,r-d)**2)))
        far=ss(0,.05,d); y=y+far*(.0009*np.cos((X+.5)*2*pi/.333)*np.cos(Zz*2*pi/.41)+.0011*fbm(X*2.6,Zz*2.6,sd,3))
        for x,z,s,h in(((-.17,.26,.055,.0045),(.10,.33,.038,.0032),(-.33,.62,.022,.0022),(.22,.19,.06,.0028)) if inner else ((-.16,.30,.062,.0075),(-.05,.24,.045,.0060),(-.26,.37,.040,.0042),(.13,.29,.055,.0050),(.27,.21,.05,.0034),(-.31,.17,.034,.0038),(.02,.86,.020,.0028),(-.22,.72,.016,.0022))):
            a=np.hypot(X-x,(Zz-z)*1.25)/s*(1+.22*fbm(X*22,Zz*22,sd+3,2)); y=y-far*h*(np.exp(-a**2.6)-.10*np.exp(-((a-1.35)/.3)**2))
        for i in range(20): x,z=R.uniform(-.47,.47),R.choice((R.uniform(.05,2),R.gauss(.5,.12))); y=y-far*R.uniform(.0004,.0013)*np.exp(-(np.hypot(X-x,Zz-z)/R.uniform(.006,.013))**2)
        nick=np.zeros_like(X)
        for i in range(34): z=R.uniform(.02,2.03); nick+=R.uniform(.0004,.0022)*np.exp(-((Zz-z)/R.uniform(.004,.012))**2)*np.exp(-((X+.5)/.004)**2)
        y=y-nick*.8; Xn=X+nick*.7; e=.95*np.exp(-d/.0085)+.30*np.exp(-d/.04)*ss(0,.35,.5+.5*fbm(X*5,Zz*5,sd+7,3)); nx,nz=len(xs),len(zs)
        v=np.c_[Xn.ravel(),(ym+sg*(.025+y)).ravel(),(Zz+Z0).ravel()]; uv=np.c_[(X+.5).ravel(),(Zz/HT).ravel()]
        F=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) if sg<0 else (j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1) for j in range(nz-1) for i in range(nx-1) if not any(a-1e-6<=xs[i] and xs[i+1]<=b+1e-6 and z-h-Z0-1e-6<=zs[j] and zs[j+1]<=z+h-Z0+1e-6 for z,a,b,h in win)]
        rim=[i for i in range(nx)]+[j*nx+nx-1 for j in range(1,nz)]+[(nz-1)*nx+i for i in range(nx-2,-1,-1)]+[j*nx for j in range(nz-2,0,-1)]; b0=len(v); q=v[rim].copy(); q[:,1]=ym+sg*.019; v=np.r_[v,q]; uv=np.r_[uv,uv[rim]]; e=np.r_[np.clip(e.ravel(),0,1),np.full(len(rim),.62)]; K=len(rim)
        F+=[(rim[i],rim[(i+1)%K],b0+(i+1)%K,b0+i)[::(-1 if sg<0 else 1)] for i in range(K)]
        return lf(n,v,F,m,e,uv,recalc=False,ang=40)
    skin('钢板_里',True,M['pin']); skin('钢板_外',False,M['pout'])

    B=[]; z1=Z0+.0015; z2=Z0+HT-.0015; cuts=[z1]+[q for z in ZB for q in(z-.030,z+.030)]+[z2]
    for i in range(0,len(cuts),2):
        a,b=cuts[i],cuts[i+1]; n=max(2,int((b-a)/.012)); zz=np.linspace(a,b,n+1); w=.0007*fbm(zz*25,zz*0,77+i,3); v=[];f=[]
        for j in range(n+1): v+=[(-.4985+w[j],ym-.0192,zz[j]),(-.4985+w[j]*.6+.0002,ym-.006,zz[j]),(-.4985+w[j]*.6,ym+.006,zz[j]),(-.4985+w[j],ym+.0192,zz[j])]
        f=[(j*4+c,j*4+c+1,j*4+c+5,j*4+c+4) for j in range(n) for c in range(3)]; B.append((v,f,.36))
    B+=[box((.4955,ym,Z0+HT/2),(.006,.038,HT-.003),0,.4),box((0,ym,z1+.003),(.99,.038,.006),0,.6),box((0,ym,z2-.003),(.99,.038,.006),0,.35)]
    v,f,e=join(B); lf('夹层扁铁',v,f,M['paint'],e)
    WL=[]
    for i,z in enumerate(np.arange(.10,2.0,.215)):
        for s_ in(-1,1):
            z_=z+(.06 if s_>0 else 0)+R.uniform(-.01,.01)
            if any(abs(z_+.025-q)<.075 for q in ZB): continue
            WL.append(weld((-.4988,ym+s_*.0190,z_),(-.4988,ym+s_*.0190,z_+R.uniform(.038,.058)),(-1,0,0),.0036,i*2+(s_>0),fl=.5)); WL.append(weld((.4988,ym+s_*.0190,z_),(.4988,ym+s_*.0190,z_+.045),(1,0,0),.0036,50+i*2+(s_>0),fl=.5))

    bolts=k.empty('bolts',(-.5-piv[0],ym-piv[1],0),leaf); BO=[]; PL=[]; DK=[]; GZ=[]; HP=[]
    for i,z in enumerate(ZB):

        PL.append(holeplate(.036,.092,.005,.0352,.0352,.0026,T((-.4985,ym,z),'-X',pi/2),deep=.012)); PL.append(holeplate(.262,.078,.010,.214,.040,.0045,Matrix.Translation((-.320,yi-.0004,z))@Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1))),96,.0012,.8,deep=.007))
        for x in(-.402,-.232): DK.append(lathe([(.0168,0),(.0225,0),(.0225,.014),(.0168,.014)],T((x-.007,ym,z),'X'),28,.5))
        DK.append(box((-.32,ym-.0165,z),(.30,.003,.10),0)); [DK.append(box((-.32,ym,z+q),(.30,.030,.003),0)) for q in(-.030,.030)]; [DK.append(box((q,ym,z),(.003,.032,.06),0)) for q in(-.462,-.168)]
        for x,s_ in((-.443,1),(-.197,-1)): HP+=[lathe([(.0052,0),(.0052,.0018),(.0040,.0030),(.0,.0032)],Matrix.Translation((x,yi+.0040,z+q))@Matrix.Rotation(-pi/2,4,'X'),14,.8) for q in(-.027,.027)]

        pr=[(0,-.0020),(.0100,-.0020),(.0112,-.0014),(.0148,.0026),(.0157,.0042),(.0160,.0062),(.0160,.3300),(.0150,.3310)]; q=join([lathe(pr,T((0,0,0),'X'),48,.6)]); b=mesh('bolt%d'%i,*q[:2],M['bolt'],bolts,q[2]); b.location=(0,0,z); BO.append(b)
        yk=yi-ym; pin=join([lathe(rodp(.0060,.010,yk+.030),Matrix.Translation((.200,0,0))@Matrix.Rotation(-pi/2,4,'X'),20,.7),lathe([(.006+.0075*math.sin(a),yk+.036-.0125*math.cos(a)) for a in np.linspace(.35,pi*.94,10)],Matrix.Translation((.200,0,0))@Matrix.Rotation(-pi/2,4,'X'),24,1.)]); mesh('门闩把%d'%i,*pin[:2],M['grip'],b,pin[2])
        r0=join([lathe([(.0162,0),(.0185,.0008),(.0190,.0022),(.0176,.0036),(.0162,.0040)],T((-.5022+x,ym,z),'X'),36,0,wob=w) for x,w in((.0032,.03),)]); GZ.append(r0)
        for x,zz in((-.386,.012),(-.250,-.009),(-.262,.014)): GZ.append(lathe([(.0,-.003),(.007,-.002),(.009,.001),(.005,.0035),(0,.004)],Matrix.Translation((x,ym+.0145,z+zz))@Matrix.Rotation(-pi/2,4,'X')@Matrix.Scale(1.5,4,(1,0,0)),18,0,wob=.10))
    v,f,e=join(PL); lf('门闩孔板',v,f,M['iron'],e); v,f,e=join(DK); lf('门闩槽里',v,f,M['dark'],e); v,f,e=join(HP); lf('槽框螺丝',v,f,M['zinc'],e)

    def pull(n,x,z,L,yf,sg,r=.011):
        P=bent([(x,yf,z-L/2),(x,yf+sg*.058,z-L/2),(x+.002,yf+sg*.058,z+L/2),(x,yf,z+L/2)],.024); q=[tube(P,r,20,lambda t: float(np.exp(-((t-.5)/.30)**4)))]; v,f,e=join(q); lf(n,v,f,M['grip'],e,ang=60)
        for s_ in(-1,1):
            c=(x,yf,z+s_*L/2); q=lathe([(.0245,-.0005),(.0245,.0035),(.0232,.0050),(.0125,.0052)],Matrix.Translation(c)@Matrix.Rotation(-sg*pi/2,4,'X'),36,.75); lf(n+'座',*q[:2],M['iron'],q[2])
            q=join([weld((x+.0125*math.cos(a),yf+sg*.0052,c[2]+.0125*math.sin(a)),(x+.0125*math.cos(a+.8),yf+sg*.0052,c[2]+.0125*math.sin(a+.8)),(0,sg,0),.0026,60+j,fl=.8) for j,a in enumerate(np.arange(0,6.2,.785))]+[lathe([(.0045,0),(.0043,.0018),(.0030,.0026),(0,.0027)],Matrix.Translation((x+dx*.0178,yf+sg*.005,c[2]))@Matrix.Rotation(-sg*pi/2,4,'X'),14,.9) for dx in(-1,1)]); lf(n+'焊',*q[:2],M['iron'],q[2])
    pull('拉手_里',-.400,.88,.23,yi,1); pull('拉手_外',-.400,1.05,.25,yo,-1,.0125)
    q=join([box((XL,yi+.003,ZL),(.074,.006,.112),.0022,.8),lathe([(.021,.005),(.021,.012),(.0195,.0135),(.0,.0135)],Matrix.Translation((XL,yi,ZL))@Matrix.Rotation(-pi/2,4,'X'),36,.9)]); lf('旋把座',*q[:2],M['iron'],q[2])
    q=join([lathe([(.0048,0),(.0047,.0016),(.0030,.0028),(0,.0030)],Matrix.Translation((XL+x,yi+.006,ZL+z))@Matrix.Rotation(-pi/2,4,'X'),14,.8) for x in(-.029,.029) for z in(-.047,.047)]); lf('旋把螺丝',*q[:2],M['zinc'],q[2])
    hd=k.empty('handle',(XL-piv[0],yi+.0135-piv[1],ZL),leaf); hd.rotation_mode='XYZ'
    q=join([lathe([(.0105,0),(.0105,.026),(.0145,.0275),(.0145,.040),(.0125,.0425),(0,.0430)],Matrix.Rotation(-pi/2,4,'X'),32,.7),tube(bent([(.004,.034,0),(.105,.034,0),(.150,.046,-.006)],.05),lambda t:.0082+.0012*ss(.6,1,t)-.004*ss(.97,1,t),18,lambda t:float(ss(.18,.5,t)))]); mesh('旋把',*q[:2],M['grip'],hd,q[2],ang=50)

    ry=lambda p: Matrix.Translation(p)@Matrix.Rotation(pi/2,4,'X')
    q=join([box((-.400,yo-.0025,1.285),(.060,.005,.105),.0018,.85),box((-.400,yo-.0032,1.285),(.046,.005,.090),.002,.7)]); lf('锁护板',*q[:2],M['iron'],q[2]); q=join([lathe([(.0165,0),(.0165,.009),(.0155,.0105),(.0125,.0108),(.0118,.0098),(0,.0098)],ry((-.400,yo-.004,1.300)),40,.8)]); lf('锁芯',*q[:2],M['brass'],q[2]); q=box((-.400,yo-.0139,1.300),(.0020,.0012,.0090),0); lf('钥匙眼',*q[:2],M['dark'],q[2])
    q=join([lathe([(.0135,0),(.0135,.0025),(.0115,.0045),(.0075,.0045),(.0070,.003)],ry((0,yo,1.52)),32,.8),lathe([(.0105,0),(.0105,.003),(.006,.004)],Matrix.Translation((0,yi,1.52))@Matrix.Rotation(-pi/2,4,'X'),28,.8)]+[lathe([(.0036,0),(.0034,.0012),(0,.0022)],ry((x,yo-.0002,z)),12,.7) for x,z in((.12,1.63),(.30,1.632),(.121,1.55),(.299,1.551))]); lf('猫眼',*q[:2],M['iron'],q[2]); q=lathe([(.0072,0),(.0060,.0014),(.003,.0022),(0,.0024)],ry((0,yo-.0025,1.52)),24); lf('猫眼玻璃',*q[:2],M['lens'],q[2])

    HF=[];HL=[];HG=[]
    for i,z in enumerate((.30,1.02,1.72)):
        c=(PIV[0],PIV[1])
        def kn(z0,z1,r=.0130): return lathe(rodp(r,z0,z1,.0014),Matrix.Translation((*c,0)),32,.75)
        HF+=[kn(z,z+.044),kn(z+.0935,z+.1375),lathe([(.0075,z+.1370),(.0098,z+.1385),(.0100,z+.1415),(.0085,z+.1450),(.0040,z+.1475),(.0032,z+.1490),(.0034,z+.1525),(.0018,z+.1545),(0,z+.1547)],Matrix.Translation((*c,0)),20,.9),box((.546,FL+.0025,z+.022),(.058,.005,.042),.001,.7),box((.546,FL+.0025,z+.1155),(.058,.005,.042),.001,.7)]
        HL+=[kn(z+.0458,z+.0918),box((.452,FACE+.0025,z+.0688),(.076,.005,.085),.001,.7),box((.484,FACE+.004,z+.0688),(.016,.008,.044),.001,.6)]
        for zz in(z+.0449,z+.0927): HG.append(lathe([(.0120,zz-.0016),(.0139,zz-.0011),(.0146,zz),(.0140,zz+.0009),(.0122,zz+.0014)],Matrix.Translation((*c,0)),30,0,wob=.035))
        for j in range(3): a=R.uniform(.5,2.6); x,y=c[0]+.0132*math.cos(a),c[1]+.0132*math.sin(a); L=R.uniform(.018,.055); z_=z+R.choice((.044,.0927)); HG.append(tube([(x,y,z_-L*t) for t in np.linspace(0,1,14)],lambda t:.0009+.0011*t**3+(.0008 if .9<t<.99 else 0)-(.0016 if t>=.99 else 0),8))
        WL_=[weld((.576,FL+.004,z+.002),(.576,FL+.004,z+.042),(.6,1,0),.0036,200+i,fl=.8),weld((.576,FL+.004,z+.096),(.576,FL+.004,z+.136),(.6,1,0),.0036,210+i,fl=.8),weld((.518,FL+.0035,z+.0435),(.574,FL+.0035,z+.0435),(0,1,.5),.0034,220+i,fl=.8),weld((.518,FL+.0035,z+.1375),(.574,FL+.0035,z+.1375),(0,1,.5),.0034,230+i,fl=.8)]; HF+=WL_
        HL+=[weld((.4135,FACE+.004,z+.028),(.4135,FACE+.004,z+.110),(-.6,1,0),.0040,240+i,fl=.8),weld((.415,FACE+.0035,z+.112),(.484,FACE+.0035,z+.112),(0,1,.5),.0038,250+i,fl=.8),weld((.415,FACE+.0035,z+.0258),(.484,FACE+.0035,z+.0258),(0,1,-.5),.0038,260+i,fl=.8)]
    fl=lambda L: ([(p[0],p[1]*sy,p[2]) for p in L[0]],L[1],L[2])
    q=join(HF); mesh('铰链_框',q[0],q[1],M['paint'],None,q[2],flip=True); q=fl(join(HL)); lf('铰链_扇',*q[:2],M['paint'],q[2]); q=join(HG); mesh('铰链黄油',q[0],q[1],M['grease'],None,flip=True)
    q=join(WL); lf('门边焊缝',*q[:2],M['paint'],q[2],recalc=False,ang=70); q=join(GZ); lf('门闩黄油',*q[:2],M['grease'],q[2])

    q=join([box((0,yi+.0095,.052),(.930,.0025,.028),.0006,.8)]+[lathe([(.0055,0),(.0052,.002),(.003,.0032),(0,.0035)],Matrix.Translation((x,yi+.0105,.052+R.uniform(-.002,.002)))@Matrix.Rotation(-pi/2,4,'X'),14,.8) for x in(-.43,-.22,.01,.21,.43)]); lf('胶条压条',*q[:2],M['iron'],q[2])
    n=230; x=np.linspace(-.472,.472,n); tear=.0010+.0014*np.abs(fbm(x*30,x*0,5,3))+.010*np.maximum(0,fbm(x*7,x*0+2,8,3)-.42)*2; bend=.0035+.0035*fbm(x*5,x*0,6,2); v=[]
    for z,yy,kz in((.066,0,0),(.040,.0003,0),(.022,.2,0),(.010,.6,0),(0,1,1)): v+=[(x[j],yi+.0015+bend[j]*yy*1.6,(tear[j] if kz else z)) for j in range(n)]
    v+=[(p[0],p[1]+.0055-(.0015 if a>=4*n else 0),p[2]) for a,p in enumerate(v)]; f=[]
    for s_ in(0,5): f+=[((s_+a)*n+j,(s_+a)*n+j+1,(s_+a+1)*n+j+1,(s_+a+1)*n+j) for a in range(4) for j in range(n-1)]
    f+=[(4*n+j,4*n+j+1,9*n+j+1,9*n+j) for j in range(n-1)]+[(j,j+1,5*n+j+1,5*n+j) for j in range(n-1)]+[(a*n+j,(a+1)*n+j,(a+6)*n+j,(a+5)*n+j) for a in range(4) for j in(0,n-1)]; lf('门底胶条',v,f,M['rub'],ang=50)

    r=.005; pf=[(0,-.067),(0,-.0435),(0,.0030)]+[(r-r*math.cos(a),FL-r+r*math.sin(a)) for a in np.linspace(0,pi/2,5)]+[(.020,FL),(.052,FL),(.0685,FL),(.070,FL-.0015),(.070,.0005),(.070,-.004)]; pe=[.7,.35,.55,.85,1.,1.,1.,.8,.25,.2,.8,.95,.6,.3]; FR=[];n=len(pf)
    for s_ in(-1,1):
        zs=sorted(set([0.]+[q for z in ZB for q in(z-.024,z+.024)]+[float(a) for a in np.linspace(.01,JZ,190) if not any(abs(a-z)<.030 for z in ZB)]+[JZ])); v=[];f=[];e=[]
        for zz in zs:
            w=.0008*float(fbm(zz*4,s_,31,3))
            for (u,y),q in zip(pf,pe): v.append((s_*(JX+u+w*(u<.06)),y,zz+u if zz>=JZ-1e-6 else zz)); e.append(q)
        for j in range(len(zs)-1):
            for c in range(n-1):
                if s_<0 and c==1 and any(abs((zs[j]+zs[j+1])/2-z)<.023 for z in ZB): continue
                f.append((j*n+c,j*n+c+1,(j+1)*n+c+1,(j+1)*n+c))
        FR.append((v,f,e))
    xs=np.linspace(-1,1,90); v=[];f=[];e=[]
    for q in xs:
        for (u,y),qe in zip(pf,pe): v.append((q*(JX+u),y,JZ+u)); e.append(qe)
    FR.append((v,[(j*n+c,j*n+c+1,(j+1)*n+c+1,(j+1)*n+c) for j in range(len(xs)-1) for c in range(n-1)],e))
    for z in ZB: FR.append(holeplate(.048,.0465,.0004,.040,.040,.0002,Matrix.Translation((-JX,-.02025,z))@Matrix(((0,0,1,0),(0,1,0,0),(-1,0,0,0),(0,0,0,1))),64,.0001,.95,deep=.03))
    FR+=[box((s_*(JX-.014),-.0535,JZ/2),(.030,.007,JZ),.001,.75) for s_ in(-1,1)]+[box((0,-.0535,JZ-.0145),(.96,.007,.030),.001,.6)]
    FR+=[weld((s_*(JX+.004),FL,JZ+.003),(s_*(JX+.069),FL,JZ+.069),(0,1,0),.0050,300+s_,fl=.55,spat=.016) for s_ in(-1,1)]
    FR+=[weld((s_*(JX-.0005),-.0495,z),(s_*(JX-.0005),-.0495,z+.05),(-s_,1,0),.0036,310+int(z*10)+s_,fl=.8) for s_ in(-1,1) for z in(.18,.62,.90,1.34,1.90)]
    q=join(FR); mesh('门框角钢',q[0],q[1],M['paint'],None,q[2],flip=True,ang=38)
    q=join([box((-JX-.045,-.0197,z),(.060,.055,.070),0) for z in ZB]); q=(q[0],[t_ for t_ in q[1]],q[2]); mesh('闩孔里',[(p[0],p[1],p[2]) for p in q[0]],q[1],M['dark'],None,flip=True)
    q=join([box((s_*(JX-.014),-.0478,JZ/2),(.018,.0044,JZ-.02),.0015,0) for s_ in(-1,1)]+[box((0,-.0478,JZ-.0145),(.94,.0044,.018),.0015,0)]); mesh('密封条',q[0],q[1],M['rub'],None,flip=True)
    q=box((0,-.055,-.0042),(1.01,.13,.010),.001,.9); mesh('门槛铁',q[0],q[1],M['iron'],None,q[2],flip=True)

    EB=[]
    for s_,z,u in[(s_,z,.043) for s_ in(-1,1) for z in(.16,.72,1.30,1.93)]+[(0,-.26,0),(0,.22,0)]:
        p=(s_*(JX+u),FL,z) if s_ else (z,FL,JZ+.043)
        if s_>0 and any(abs(z-q-.069)<.10 for q in(.30,1.02,1.72)): p=(p[0],p[1],z-.085)
        Q=Matrix.Translation(p)@Matrix.Rotation(R.uniform(-.035,.035),4,'Z')@Matrix.Rotation(-pi/2+R.uniform(-.03,.03),4,'X')@Matrix.Rotation(R.uniform(0,1),4,'Z')
        EB+=[lathe([(.0070,-.0005),(.0122,-.0005),(.0122,.0018),(.0116,.0023),(.0070,.0023)],Q,32,.7),lathe([(.0098,.0023),(.0112,.0030),(.0112,.0115),(.0098,.0123),(.0060,.0123)],Q,48,.85,hexn=.0095)]; h=R.uniform(.018,.030); pr=[(.0053,.010)]
        for j in range(int((h-.012)/.00175)): pr+=[(.0060,.012+j*.00175),(.0051,.012+j*.00175+.0009)]
        EB.append(lathe(pr+[(.0045,h),(0,h)],Q,18,.6))
    q=join(EB); mesh('膨胀螺栓',q[0],q[1],M['zinc'],None,q[2],flip=True,ang=40)

    def patch(n,side,amp):
        st=.0075; xs=np.arange(-.80,.80,st); zs=np.arange(-.004,2.36,st); X,Z=np.meshgrid(xs,zs); u=np.maximum(np.abs(X)-JX,Z-JZ); w=(.115+.055*fbm(X*3.1+9,Z*3.1,side+41,4)+.040*fbm(X*13,Z*13,side+47,3))*mortar*amp+.022
        h=.0095*ss(0,.05,w-u)+.0042*fbm(X*9,Z*9,side+51,4)*ss(0,.03,w-u)+.0016*fbm(X*40,Z*40,side+61,3)-.0022-.0030*ss(.012,-.02,w-u); h=np.where(u<.070,np.minimum(h,.0062+.0015*fbm(X*30,Z*30,3,2)),h)
        Xj=X+.0022*fbm(X*70,Z*70,71,2); Zj=Z+.0022*fbm(X*70,Z*70,75,2); ok=(h>-.0018)&(u>(.050 if side else -.012)); nx=len(xs); idx=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:]; J,I=np.nonzero(idx); a=J*nx+I; F=np.c_[a,a+nx,a+nx+1,a+1]; use=np.unique(F); mp=np.full(X.size,-1); mp[use]=np.arange(len(use)); v=np.c_[Xj.ravel(),(h if side else -.2-h).ravel(),np.maximum(Zj,-.003).ravel()][use]; F=mp[F]
        return mesh(n,v,F if side else F[:,::-1],M['mor'],None,flip=True,recalc=False,ang=80)
    if mortar>0:
        patch('水泥补边',1,1.); patch('水泥补边_背面',0,.6)
        L=[];
        for s_ in(-1,1):
            z=np.linspace(0,JZ+.012,150); y=np.linspace(-.203,-.066,12); Zg,Yg=np.meshgrid(z,y,indexing='ij'); xx=JX+.004+.0055*fbm(Yg*16,Zg*16,81+s_,4)+.0035*ss(-.10,-.066,Yg); v=np.c_[(s_*xx).ravel(),Yg.ravel(),Zg.ravel()]; m=len(y); L.append((v.tolist(),[(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(len(z)-1) for j in range(m-1)],0.))
        x=np.linspace(-JX-.02,JX+.02,80); y=np.linspace(-.203,-.066,12); Xg,Yg=np.meshgrid(x,y,indexing='ij'); v=np.c_[Xg.ravel(),Yg.ravel(),(JZ+.004+.005*fbm(Xg*16,Yg*16,91,4)).ravel()]; L.append((v.tolist(),[(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(79) for j in range(m-1)],0.)); q=join(L); mesh('洞里抹的水泥',q[0],q[1],M['mor'],None,flip=True,recalc=False,ang=80)

    q=join([box((-.335,FL+.0135,JZ+.022),(.250,.027,.040),.0020,.8),box((-.335,FL+.0275,JZ+.022),(.236,.0012,.030),.0004,.9)]); mesh('电磁锁',q[0],q[1],M['iron'],None,q[2],flip=True)
    y0=FL+.0290; q=join([box((-.335,y0+.0055,JZ+.022),(.180,.0110,.038),.0015,.9),box((-.335,y0+.0138,JZ+.004),(.150,.0050,.076),.001,.8),box((-.335,(FACE+y0+.0163)/2,JZ-.0365),(.150,y0+.0163-FACE,.005),.001,.7),box((-.335,FACE+.0025,JZ-.068),(.150,.0050,.066),.001,.8)]+[lathe([(.0075,0),(.0075,.004),(.006,.0055),(0,.0056)],Matrix.Translation((x,y,z))@Matrix.Rotation(-pi/2,4,'X'),20,.8) for x,y,z in((-.335,y0+.0163,JZ+.022),(-.385,FACE+.005,JZ-.076),(-.285,FACE+.005,JZ-.076))]); q=fl(q); lf('电磁锁吸板',*q[:2],M['iron'],q[2])
    q=join([tube(smooth_path([(-.212,FL+.014,JZ+.030),(-.196,FL+.014,JZ+.034),(-.186,FL+.006,JZ+.055),(-.187,.012,JZ+.085),(-.190,.010,JZ+.120)],30),.0032,10)]); mesh('电磁锁线',q[0],q[1],M['black'],None,flip=(sy>0))

    yw=0. if sy>0 else .2
    lx,lz=-.19,2.225; q=join([box((lx,yw+.011,lz),(.066,.034,.066),.004,.8),lathe([(.0215,.027),(.0215,.0335),(.0200,.0350),(.0165,.0350)],Matrix.Translation((lx,yw,lz))@Matrix.Rotation(-pi/2,4,'X'),36,.9)]); mesh('红灯盒',q[0],q[1],M['shell'],None,q[2])
    pr=[(.0168,.030)]+[(.0168-.0006*(j%2),.034+j*.0017) for j in range(9)]+[(.0160,.0505),(.0135,.0545),(.0085,.0575),(0,.0585)]; q=lathe(pr,Matrix.Rotation(-pi/2,4,'X'),36); led=mesh('led',q[0],q[1],M['led'],None); led.location=(lx,yw,lz)
    ld=bpy.data.lights.new('门红灯光','POINT'); ld.color=(1,.045,.015); ld.energy=0.; ld.shadow_soft_size=.012; ll=k.link(bpy.data.objects.new('门红灯光',ld)); ll.location=(lx,yw+.075,lz); ll.visible_camera=False
    if cam:
        cx,cz=.10,2.262; q=join([box((cx,yw+.003,cz+.030),(.060,.007,.074),.002,.8),tube(bent([(cx,yw+.005,cz+.040),(cx,yw+.060,cz+.040),(cx,yw+.092,cz+.030)],.02),.0075,16)]+[lathe([(.004,0),(.004,.002),(0,.003)],Matrix.Translation((cx+x,yw+.0065,cz+.030+z))@Matrix.Rotation(-pi/2,4,'X'),12) for x in(-.02,.02) for z in(-.027,.027)]); mesh('监控支架',q[0],q[1],M['shell'],None,q[2])
        ce=k.empty('cam',(cx,yw+.092,cz+.024)); ce.rotation_mode='XYZ'; ce.rotation_euler=(-.40,.02,-.22)
        q=join([lathe([(.004,-.012),(.0125,-.010),(.0150,-.002),(.0125,.007),(.006,.010)],Matrix(),24,.8),box((0,.022,-.041),(.064,.150,.058),.0032,.6),box((0,.034,-.0095),(.074,.186,.0022),.0009,.8),box((-.0365,.034,-.0180),(.0018,.186,.018),.0007,.8),box((.0365,.034,-.0180),(.0018,.186,.018),.0007,.8)]); mesh('监控壳',q[0],q[1],M['shell'],ce,q[2])
        q=join([box((0,.0972,-.041),(.056,.002,.050),.0008,.5),lathe([(.0205,.096),(.0205,.121),(.0195,.1225),(.0160,.1225),(.0150,.112)],Matrix.Translation((0,0,-.041))@Matrix.Rotation(-pi/2,4,'X'),36,.6)]+[lathe([(.0209,.103+j*.003),(.0209,.1045+j*.003)],Matrix.Translation((0,0,-.041))@Matrix.Rotation(-pi/2,4,'X'),36) for j in range(5)]); mesh('监控镜筒',q[0],q[1],M['black'],ce,q[2]); q=lathe([(.0152,.1145),(.0120,.1168),(.0060,.1185),(0,.1190)],Matrix.Translation((0,0,-.041))@Matrix.Rotation(-pi/2,4,'X'),32); mesh('监控镜片',q[0],q[1],M['lens'],ce)
        q=tube(smooth_path([(cx-.006,yw+.040,cz-.020),(cx-.030,yw+.022,cz-.034),(cx-.062,yw+.030,cz+.006),(cx-.052,yw+.022,cz+.070),(cx-.030,yw+.010,cz+.120),(cx-.026,yw+.008,2.418)],70),.0030,10); mesh('监控线',q[0],q[1],M['black'],None); root['cam']=ce
    if bell:
        bx,bz=.355,2.232; q=join([box((bx,yw+.016,bz),(.074,.034,.098),.005,.7)]); mesh('门铃盒',q[0],q[1],M['shell'],None,q[2]); q=join([box((bx,yw+.0333,bz-.020+j*.0072),(.046,.0010,.0026),0) for j in range(7)]); mesh('门铃栅',q[0],q[1],M['dark'],None)

        A=[(bx-.036,bz-.030)]; ex=-(JX+.118); hz=JZ+.112
        P=[(bx-.036,bz-.034),(bx-.060,hz+.012),(.22,hz+.002),(.02,hz+.004),(-.10,hz-.001),(-.33,hz+.003),(-.52,hz),(ex+.02,hz-.012),(ex,hz-.06),(ex+.003,1.86),(ex-.002,1.60),(ex+.002,1.40),(ex-.004,1.262)]; Q=[];ST=[]
        for i,(a,b) in enumerate(zip(P[:-1],P[1:])):
            L=math.hypot(b[0]-a[0],b[1]-a[1]); hz_=abs(b[0]-a[0])>abs(b[1]-a[1]); sg=R.uniform(.05,.11)*L
            for j in range(max(4,int(L/.012))): t=j/max(4,int(L/.012)); w=4*t*(1-t); Q.append(V((a[0]+(b[0]-a[0])*t+(0 if hz_ else .35*sg*w*R.choice((1,1))),yw+.0145+.004*w,a[1]+(b[1]-a[1])*t-(sg*w if hz_ else 0))))
            if i: ST.append(a)
        Q+=[V((ex-.004,yw+.010,1.254)),V((ex-.004,yw-.004,1.250))]; S1=[];S2=[]; ln=0
        for i,p in enumerate(Q):
            ln+=(p-Q[max(0,i-1)]).length
            t=(Q[min(len(Q)-1,i+1)]-Q[max(0,i-1)]).normalized(); n1=V((0,1,0)); n2=t.cross(n1).normalized(); a=ln/.026*2*pi*.5; o=(n1*math.cos(a)+n2*math.sin(a))*.00125; S1.append(p+o); S2.append(p-o)
        q=join([tube(S1,.00118,7),tube(S2,.00118,7)]); mesh('门铃线',q[0],q[1],M['wire'],None)
        q=join([tube(bent([(x+(-.004 if abs(z-hz)<.03 else 0),yw-.002,z+(0 if abs(z-hz)<.03 else -.004)),(x+(-.004 if abs(z-hz)<.03 else 0),yw+.0178,z+(0 if abs(z-hz)<.03 else -.004)),(x+(.004 if abs(z-hz)<.03 else 0),yw+.0178,z+(0 if abs(z-hz)<.03 else .004)),(x+(.004 if abs(z-hz)<.03 else 0),yw-.002,z+(0 if abs(z-hz)<.03 else .004))],.003,4),.0008,6) for x,z in ST]); mesh('线钉',q[0],q[1],M['zinc'],None)

    if note:
        sg=1 if note=='in' else -1; yf=yi if sg>0 else yo; nx,nz=26,18; w,h=.152,.105; cx,cz=(.015,1.40); v=[];uv=[]; tl=math.radians(-2.6)
        for j in range(nz+1):
            for i in range(nx+1):
                a,b=i/nx,j/nz; x=(a-.5)*w; z=(b-.5)*h; y=.0009+.0004*math.sin(a*9+b*4)+.020*max(0,(a-.62)/.38+(.45-b)/.45-.95)**1.7+.0065*max(0,(.30-a)/.30+(.30-b)/.30-1.0)**1.6+.0011*math.exp(-((a-.502)/.02)**2)+.0012*(1-b)*math.sin(a*pi); X,Zz=x*math.cos(tl)-z*math.sin(tl),x*math.sin(tl)+z*math.cos(tl); v.append((cx-sg*X,yf+sg*y,cz+Zz)); uv.append((a,b))
        f=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]; no=lf('note',v,f if sg<0 else [q[::-1] for q in f],M['note'],None,uv,recalc=False,ang=80); root['note']=no
        def strip(x,z,L,w,rot,sd):
            v=[];e=[]; n1,n2=22,5; c,s_=math.cos(rot),math.sin(rot)
            for i in range(n1+1):
                for j in range(n2+1): a=(i/n1-.5)*L; b=(j/n2-.5)*w; q=.0016+.0004*float(fbm(i*.5,j*.8,sd,2)); jag=.0012*(j%2)*(i in(0,n1)); v.append((cx-sg*(x+(a+jag)*c-b*s_),yf+sg*q,cz+z+a*s_+b*c)); e.append(1. if i in(0,n1) or j in(0,n2) else .25)
            return v,[(i*(n2+1)+j,(i+1)*(n2+1)+j,(i+1)*(n2+1)+j+1,i*(n2+1)+j+1) for i in range(n1) for j in range(n2)],e
        q=join([strip(-.062,.045,.058,.018,.62,1),strip(.060,.048,.062,.018,-.50,2),strip(-.071,-.030,.040,.018,1.45,3)]); lf('旧胶带',*q[:2],M['tape'],q[2],recalc=False,ang=80)

    if scratch:
        na,nr=70,16; A=math.radians(105); v=[];uv=[]
        for i in range(na+1):
            for j in range(nr+1): a=A*i/na; r=.30+.76*j/nr; v.append((PIV[0]-r*math.cos(a),PIV[1]+r*math.sin(a),.0007)); uv.append((i/na,1-j/nr))
        root['scratch']=mesh('地上划痕',v,[(i*(nr+1)+j,(i+1)*(nr+1)+j,(i+1)*(nr+1)+j+1,i*(nr+1)+j+1) for i in range(na) for j in range(nr)],_scratch(dirt),None,None,uv,flip=True,recalc=True)
    ed=k.empty('edge',(-.5-piv[0],ym-piv[1],ZB[1]),leaf); root['leaf']=leaf; root['bolts']=bolts; root['handle']=hd; root['led']=led; root['led_light']=ll; root['edge']=ed
    for i in range(3): root['bolt%d'%i]=BO[i]
    root['swing']=sy; root['angle']=0.; root['steeldoor']=1; leaf.empty_display_size=.1
    bpy.context.view_layer.update(); return root

RED,GLOW=9.,.10
def _fcs(idb):
    a=idb.animation_data.action if idb.animation_data else None
    return [f for ly in a.layers for st in ly.strips for b in st.channelbags for f in b.fcurves] if a else []
def _interp(idb,path,mode):
    for fc in _fcs(idb):
        if fc.data_path==path:
            for p in fc.keyframe_points: p.interpolation=mode
def _put(o,path,i,f,v): getattr(o,path)[i]=v; o.keyframe_insert(path,index=i,frame=f)
def _ang(d,f,a): _put(d['leaf'],'rotation_euler',2,f,-d['swing']*math.radians(a))
def pose(d,angle=0.,bolts=0.,red=None):
    d['leaf'].rotation_euler.z=-d['swing']*math.radians(angle); d['angle']=float(angle)
    for i in range(3): d['bolt%d'%i].location.x=-bolts
    d['handle'].rotation_euler.y=math.radians(90*bolts/THROW)
    if red is not None: _ledset(d,red)
def _emi(d): m=d['led'].data.materials[0]; return m,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
def _ledset(d,x,f=None):
    m,q=_emi(d); q.default_value=RED*x+.004; l=d['led_light'].data; l.energy=GLOW*x
    if f is not None: q.keyframe_insert('default_value',frame=f); l.keyframe_insert('energy',frame=f); _interp(m.node_tree,q.path_from_id('default_value'),'CONSTANT'); _interp(l,'energy','CONSTANT')
def led(d,keys):
    for f,x in keys: _ledset(d,x,f)
def _travel(p,brake):
    """render script"""
    u=np.linspace(0,1,401); v=u**p*(1-brake*u**3); s=np.r_[0,np.cumsum((v[1:]+v[:-1])/2)]; s/=s[-1]; return lambda x: float(np.interp(x,u,s))
def _shake(d,f,k=1.):
    c=d.get('cam')
    if not c: return
    r=.40;
    for j,a in enumerate((0,.011,-.008,.005,-.003,.0015,0)): _put(c,'rotation_euler',0,f-1+j,-r+a*k)
def open(d,f0,f1,angle=95.,start=None,bounce=1.):
    """render script"""
    a0=d['angle'] if start is None else start; D=angle-a0; soft=abs(D)<6 or not bounce; sg=1 if D>0 else -1; n=f1-f0; tr=_travel(1.75,1. if soft else .74); creep=min(.9,abs(D)*.06); st=min(9.,n*.16)
    f=f0
    _ang(d,f0-1,a0)
    while f<f1:
        t=f-f0; a=creep*(ss(0,.55*st,t)-.28*ss(.55*st,.85*st,t)*(1-ss(st,1.4*st,t)))
        u=max(0,(t-st*.7)/(n-st*.7)); a+=(abs(D)-creep)*tr(u); w=.035*float(fbm(f*.7,0,7,2))*min(1,u*8)*(1-u)
        _ang(d,f,a0+sg*(a+w)); f+=1
    _ang(d,f1,angle)
    if not soft:
        b=1.5*bounce*min(1.,abs(D)/60)
        for j in range(1,24):
            t=j; x=b*abs(math.sin(pi*min(t,11)/11)) if t<=11 else .32*b*abs(math.sin(pi*min(t-11,7)/7)) if t<=18 else .08*b*math.sin(pi*(t-18)/5); _ang(d,f1+j,angle-sg*max(0,x))
        dust(d,f1,.45)
    _ang(d,f1+24,angle); _interp(d['leaf'],'rotation_euler','LINEAR'); d['angle']=float(angle); return f1
def close(d,f0,f1,start=None,dusty=True):
    """render script"""
    a0=d['angle'] if start is None else start; n=f1-f0; tr=_travel(1.6,.62); _ang(d,f0-1,a0)
    f=f0
    while f<f1: u=(f-f0)/n; _ang(d,f,a0*(1-tr(u))+.03*float(fbm(f*.7,3,9,2))*min(1,u*8)*(1-u)); f+=1
    b=min(.6,a0*.03)
    for j,x in enumerate((0,.62,1.,.80,.25,0,.12,.05,0)): _ang(d,f1+j,b*x)
    _interp(d['leaf'],'rotation_euler','LINEAR'); d['angle']=0.; _shake(d,f1);
    if dusty: dust(d,f1,1.)
    return f1
def throw(d,i,keys,mode='LINEAR'):
    b=d['bolt%d'%i]
    for f,x in keys: _put(b,'location',0,f,-x)
    _interp(b,'location',mode)
def _bolts(d,f0,f1,a,b,order):
    n=(f1-f0)/3; h=d['handle']; hits=[]; up=b>a; h0,h1=(0,90) if up else (90,0); _put(h,'rotation_euler',1,f0-1,math.radians(h0))
    for q,i in enumerate(order):
        s=f0+n*q; m=min(n*.78,11.); s=s+n-m; e=s+m; hits.append(round(e,1)); K=[(s-1,a)]
        tr=_travel(1.5,.30)
        for j in range(int(m*2)): K.append((s+j/2,a+(b-a)*tr(j/2/m)))
        K+=[(e,b),(e+1,b-(b-a)*.050),(e+2,b-(b-a)*.018),(e+3,b)]; throw(d,i,K)
        g0,g1=h0+(h1-h0)*q/3,h0+(h1-h0)*(q+1)/3
        for j in range(0,int(m)+1): _put(h,'rotation_euler',1,s-1.5+j,math.radians(g0+(g1-g0)*tr(j/int(m))))
        for j,x in enumerate((-.10,.03,0)): _put(h,'rotation_euler',1,s+int(m)-.5+j,math.radians(g1+(g1-g0)*x))
    _interp(h,'rotation_euler','LINEAR'); return hits
def lock(d,f0,f1,red=True,dusty=True):
    H=_bolts(d,f0,f1,0.,THROW,(1,2,0))
    if red: led(d,[(f0-1,0),(H[-1]+2,1),(H[-1]+4,.15),(H[-1]+6,1)])
    if dusty: [dust(d,h,.28+.1*i) for i,h in enumerate(H)]
    return H
def unlock(d,f0,f1,red=True):
    H=_bolts(d,f0,f1,THROW,0.,(0,2,1))
    if red: led(d,[(f0-1,1),(H[-1]+2,0)])
    return H
def dust(d,f,amount=1.):
    """render script"""
    m=bpy.data.materials.get('钢门LOOK_落灰')
    if not m: g=G('落灰'); m=g.done((.30,.275,.235),.95)
    k=Kit(d,1); sy=d['swing']; R=random.Random(int(f*10)+int(amount*100)); s=bpy.context.scene; fps=s.render.fps/s.render.fps_base
    for c in range(max(4,int(22*amount))):
        big=c%4==0; x0=R.uniform(-.56,.56); y0=sy*(R.uniform(.004,.020)); z0=JZ+R.uniform(-.004,.010) if R.random()<.7 else JZ+.076; v=[];F=[]; n=9 if big else 46; sp=.012 if big else .030
        for _ in range(n):
            r=R.uniform(.0006,.0017) if big else R.uniform(.00016,.00042); p=V((R.gauss(0,sp),R.gauss(0,sp*.35),R.gauss(0,sp*1.2))); b=len(v); a=R.uniform(0,3); v+=[tuple(p+V(q)*r) for q in((math.cos(a),math.sin(a),0),(math.cos(a+2.1),math.sin(a+2.1),.3),(math.cos(a+4.2),math.sin(a+4.2),-.2),(0,0,1.1))]; F+=[(b,b+1,b+2),(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3)]
        o=k.mesh('落灰',v,F,m,None); vt=R.uniform(2.2,3.2) if big else R.uniform(.55,1.05); dl=R.uniform(0,3) if big else R.uniform(0,9); dx,dy=R.uniform(-.05,.05),sy*R.uniform(.01,.10); o.rotation_mode='XYZ'
        o.scale=(.001,)*3; o.keyframe_insert('scale',frame=f+dl-1); T_=0
        for j in range(0,140,3):
            t=j/fps; g=9.8; z=vt*vt/g*math.log(math.cosh(g*t/vt)); e=1-math.exp(-t*2.2); o.location=(x0+dx*e*(.2 if big else 1)+(0 if big else .012*math.sin(t*3+c)*e),y0+dy*e,max(.001,z0-z)); o.keyframe_insert('location',frame=f+dl+j); w=.35+1.5*e if not big else .5+.9*e; o.scale=(w,w,w); o.keyframe_insert('scale',frame=f+dl+j)
            if z0-z<=.001: T_=f+dl+j; break
        if T_ and not big: o.scale=(2.,2.,.02); o.keyframe_insert('scale',frame=T_+2)
        _interp(o,'location','LINEAR'); _interp(o,'scale','LINEAR')
        o.hide_render=True; o.keyframe_insert('hide_render',frame=int(f+dl)-1); o.hide_render=False; o.keyframe_insert('hide_render',frame=int(f+dl)); _interp(o,'hide_render','CONSTANT')

def fit(swing='in',**kw):
    """render script"""
    O=bpy.data.objects; hg=O.get('钢板门_转轴')
    for o in [O[n] for n in OLD if n in O]+(list(hg.children_recursive) if hg else []): o.hide_render=True; o.hide_viewport=True;
    if hg:
        for o in hg.children_recursive:
            if o.animation_data: o.animation_data_clear(); o.hide_render=True
    x0,x1,z=1.515,2.585,2.092
    for n,fn in(('前墙左',lambda w: V((x0,w.y,w.z)) if w.x>1.4 else w),('前墙右',lambda w: V((x1,w.y,w.z)) if w.x<2.7 else w),('前墙上',lambda w: V((x0-.001 if w.x<2.05 else x1+.001,w.y,z if w.z<2.2 else w.z)))):
        o=O.get(n)
        if o:
            if o.data.users>1: o.data=o.data.copy()
            for v in o.data.vertices: v.co=o.matrix_world.inverted()@fn(o.matrix_world@v.co)
            o.data.update()
    d=build(swing=swing,**kw); d.location=(2.05,0,0) if swing=='in' else (2.05,-.2,0); bpy.context.view_layer.update(); return d
