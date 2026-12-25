"""render script"""
import bpy, math, random, os, json
from mathutils import Vector, Matrix, noise
from s02 import mat, link
D=bpy.data
HERE=os.path.dirname(os.path.abspath(__file__)); W,H=.127,.089

DATES=['9-12-91','1/16/92',"Feb 9 '92",'4-27-92','6/11/92',"July 30 '92",'11-3-92','1-19-93','8-8-93']
Y0,STEP=1.60,.20
def _rope(y):
    """render script"""
    u=(2.24-y)/(2.24+.42); return Vector((.455-.68*u,y,2.075-.045*u-.030*4*u*(1-u)))
def layout():
    r=random.Random(91); out=[]
    for i in range(10):
        y=Y0-STEP*i+(r.uniform(-.012,.012) if i not in(8,9) else 0)
        out.append(dict(loc=_rope(y),yaw=math.pi+math.radians(25+r.uniform(-9,9)),tilt=math.radians(r.uniform(-3.5,3.5))))
    return out
def rest(i,L=None):
    a=(L or layout())[i]; return Matrix.Translation(a['loc'])@Matrix.Rotation(a['yaw'],4,'Z')@Matrix.Rotation(a['tilt'],4,'Y')

def _once(n,f):
    m=D.materials.get(n)
    if not m: m=f(); m.name=n
    return m
def _nodes(m):
    t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); return t,b,t.nodes.new,t.links.new
def _coord(A,L,scale,seed=True):
    tc=A('ShaderNodeTexCoord'); oi=A('ShaderNodeObjectInfo'); v=A('ShaderNodeVectorMath'); v.operation='MULTIPLY_ADD'; v.inputs[1].default_value=(scale,)*3
    L(tc.outputs['Object'],v.inputs[0]); cm=A('ShaderNodeVectorMath'); cm.operation='SCALE'; cm.inputs[0].default_value=(37,19,53); L(oi.outputs['Random'],cm.inputs['Scale']); L(cm.outputs[0],v.inputs[2]); return v.outputs[0],tc
def _noise(A,L,v,scale,detail=6,rough=.6):
    n=A('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough; L(v,n.inputs['Vector']); return n.outputs[0]
def _range(A,L,s,a,b,c,d):
    n=A('ShaderNodeMapRange'); L(s,n.inputs[0]); n.inputs[1].default_value,n.inputs[2].default_value,n.inputs[3].default_value,n.inputs[4].default_value=a,b,c,d; return n.outputs[0]
def _mix(A,L,f,a,b):
    n=A('ShaderNodeMix'); n.data_type='RGBA'; S=[s for s in n.inputs if s.enabled]
    for s,v in zip(S,(f,a,b)):
        if isinstance(v,tuple): s.default_value=(*v,1)
        else: L(v,s)
    return next(o for o in n.outputs if o.enabled)
def _img(n,A,col=False):
    p=os.path.join(HERE,'photos',n); im=next((q for q in D.images if q.get('src')==n),None)
    if not im:
        im=D.images.load(p); im['src']=n
        if not col: im.colorspace_settings.name='Non-Color'
    t=A('ShaderNodeTexImage'); t.image=im; t.extension='EXTEND'; return t
def back(i):
    """render script"""
    m=mat(f'ph_back_{i+1}',(.6,.55,.45),.7); t,b,A,L=_nodes(m); c=_img(f'back_{i+1}.jpg',A,True); h=_img(f'h_{i+1}.jpg',A); r=_img(f'r_{i+1}.jpg',A)
    L(c.outputs[0],b.inputs['Base Color']); L(r.outputs[0],b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value=.38
    tc=A('ShaderNodeTexCoord'); fine=A('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value=1500; fine.inputs['Detail'].default_value=3; L(tc.outputs['Object'],fine.inputs['Vector'])
    b1=A('ShaderNodeBump'); b1.inputs['Strength'].default_value=.12; b1.inputs['Distance'].default_value=.0002; L(fine.outputs[0],b1.inputs['Height'])
    b2=A('ShaderNodeBump'); b2.inputs['Strength'].default_value=.75; b2.inputs['Distance'].default_value=.0011; L(h.outputs[0],b2.inputs['Height']); L(b1.outputs[0],b2.inputs['Normal']); L(b2.outputs[0],b.inputs['Normal'])
    tl=A('ShaderNodeBsdfTranslucent'); w=A('ShaderNodeMix'); w.data_type='RGBA'; w.blend_type='MULTIPLY'; w.inputs[0].default_value=1; L(c.outputs[0],w.inputs[6]); w.inputs[7].default_value=(1,.80,.55,1); L(w.outputs[2],tl.inputs[0]); L(b2.outputs[0],tl.inputs[1])
    mx=A('ShaderNodeMixShader'); mx.inputs[0].default_value=.30; L(b.outputs[0],mx.inputs[1]); L(tl.outputs[0],mx.inputs[2]); out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); L(mx.outputs[0],out.inputs[0]); return m
def front():
    """render script"""
    m=mat('ph_front',(.03,.035,.04),.10,coat=.5); t,b,A,L=_nodes(m); v,tc=_coord(A,L,1.0); vo=A('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=34; L(v,vo.inputs['Vector'])
    k=_mix(A,L,_range(A,L,_noise(A,L,v,11,3),.42,.60,0,1),(.05,.045,.045),(.30,.27,.24)); k=_mix(A,L,_range(A,L,vo.outputs[0],.10,.24,1,0),k,(.75,.52,.28)); L(k,b.inputs['Base Color'])
    lp=A('ShaderNodeLightPath'); tr=A('ShaderNodeBsdfTransparent'); L(_mix(A,L,_range(A,L,_noise(A,L,v,11,3),.40,.62,0,1),(.40,.36,.32),(.95,.92,.86)),tr.inputs[0]); mx=A('ShaderNodeMixShader'); L(lp.outputs['Is Shadow Ray'],mx.inputs[0]); L(b.outputs[0],mx.inputs[1]); L(tr.outputs[0],mx.inputs[2])
    L(mx.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]); return m
def wood():
    m=mat('ph_wood',(.42,.29,.16),.7); t,b,A,L=_nodes(m); tc=A('ShaderNodeTexCoord'); mp=A('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(520,900,30); L(tc.outputs['Object'],mp.inputs[0]); oi=A('ShaderNodeObjectInfo'); v,_=_coord(A,L,1.0)
    n=_noise(A,L,mp.outputs[0],1,6); c=_mix(A,L,_range(A,L,n,.33,.66,0,1),(.40,.31,.21),(.20,.135,.08)); c=_mix(A,L,_range(A,L,oi.outputs['Random'],0,1,0,.5),c,(.17,.14,.11)); c=_mix(A,L,_range(A,L,_noise(A,L,v,130,5),.52,.70,0,.7),c,(.07,.05,.035))
    s=A('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],s.inputs[0]); q=A('ShaderNodeMath'); q.operation='SUBTRACT'; L(s.outputs[2],q.inputs[0]); q.inputs[1].default_value=.0165; q2=A('ShaderNodeMath'); q2.operation='ABSOLUTE'; L(q.outputs[0],q2.inputs[0]); q3=A('ShaderNodeMath'); q3.operation='MULTIPLY_ADD'; L(_noise(A,L,v,240,5),q3.inputs[0]); q3.inputs[1].default_value=-.012; L(q2.outputs[0],q3.inputs[2])
    c=_mix(A,L,_range(A,L,q3.outputs[0],-.003,.004,.9,0),c,(.17,.055,.018)); L(c,b.inputs['Base Color'])
    bp=A('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.0004; L(n,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
def rust():
    m=mat('ph_clipwire',(.3,.2,.13),.6,.7); t,b,A,L=_nodes(m); v,_=_coord(A,L,1.0); n=_noise(A,L,v,420,6,.7); L(_mix(A,L,_range(A,L,n,.42,.60,0,1),(.30,.27,.24),(.19,.062,.02)),b.inputs['Base Color']); L(_range(A,L,n,.42,.60,1,0),b.inputs['Metallic']); L(_range(A,L,n,.42,.60,.35,.92),b.inputs['Roughness'])
    bp=A('ShaderNodeBump'); bp.inputs['Strength'].default_value=.6; bp.inputs['Distance'].default_value=.0002; L(n,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m

def photo(i,parent=None):
    """render script"""
    r=random.Random(500+i); nx,nz=80,56; meta=json.load(open(os.path.join(HERE,'photos',f'meta_{i+1}.json'))); V=[];F=[];c1,c2,c3,c4=r.uniform(2.2,4.6)*(-1 if i in(3,6) else 1),r.uniform(-2.4,4.0),r.uniform(.002,.011),r.uniform(.0,.006)
    for b in range(nz+1):
        for a in range(nx+1):
            x=(a/nx-.5)*W; z=-b/nz*H; g=min(1,-z/H*1.6); u,w=max(0,x/W+.5-.55)/.45,max(0,-z/H-.45)/.55; q=max(0,.5-x/W-.72)/.28*max(0,-z/H-.5)/.5
            V.append((x,-c1*x*x*(.18+.82*g)-c2*z*z*.5-c3*(u*w)**1.6-c4*q**1.5+.0007*noise.noise((x*38,z*38,i*7)),z))
    for b in range(nz):
        for a in range(nx): q=b*(nx+1)+a; F.append((q,q+nx+1,q+nx+2,q+1))
    n1=nx+1; nib=lambda t,k: .00016+.00020*noise.noise((t*90,k*7.3,i*3.1))+.00055*max(0,noise.noise((t*260,k*5.7,i*4.7))-.42)*2
    for b in range(nz+1): z=V[b*n1][2]; q=b*n1; V[q]=(V[q][0]+nib(z,1),*V[q][1:]); q+=nx; V[q]=(V[q][0]-nib(z,2),*V[q][1:])
    for a in range(n1): x=(a/nx-.5)*W; V[a]=(*V[a][:2],V[a][2]-nib(x,3)); q=nz*n1+a; V[q]=(*V[q][:2],V[q][2]+nib(x,4))
    for q,sx,sz in((0,1,-1),(nx,-1,-1),(nz*n1,1,1),(nz*n1+nx,-1,1)): e=r.uniform(.0003,.0009); V[q]=(V[q][0]+sx*e,V[q][1],V[q][2]+sz*e)
    UV=[(x/W+.5,1+z/H) for x,_,z in V]
    if 'ear' in meta:
        c,lo,vx,hy,deg=meta['ear']; p=Vector(((.5-vx if c else vx-.5)*W,0,-H if lo else 0)); q=Vector(((c-.5)*W,0,-(1-hy)*H if lo else -hy*H)); t=(q-p).normalized(); nrm=Vector((0,1,0)).cross(t); cor=Vector(((c-.5)*W,0,-H if lo else 0))
        if (cor-p).dot(nrm)<0: nrm=-nrm
        sg=-1 if i%2 else 1; th=math.radians(deg); rr=.0022
        for j,(x,y,z) in enumerate(V):
            d=(Vector((x,0,z))-p).dot(nrm)
            if d>0: a=min(th,d/rr*.5) if d<rr*2*th else th; k=max(0,d-rr*th); V[j]=(x-nrm.x*k*(1-math.cos(a)),y+sg*k*math.sin(a),z-nrm.z*k*(1-math.cos(a)))
    me=D.meshes.new(f'photo_{i+1}'); me.from_pydata(V,[],F); uv=me.uv_layers.new()
    for l in me.loops: uv.data[l.index].uv=UV[l.vertex_index]
    for m in (_once(f'ph_back_{i+1}',lambda:back(i)),_once('ph_front',front),_once('ph_edge',lambda:mat('ph_edge',(.50,.45,.36),.85))): me.materials.append(m)
    me.polygons.foreach_set('use_smooth',[True]*len(F)); me.update()
    if me.polygons[0].normal.y>0: me.flip_normals()
    o=link(D.objects.new(f'photo_{i+1}',me)); o.parent=parent; so=o.modifiers.new('厚','SOLIDIFY'); so.thickness=.00034; so.offset=-1; so.material_offset=1; so.material_offset_rim=2
    if 'clip_x' in meta:
        c=D.curves.new('paperclip','CURVE'); c.dimensions='3D'; c.bevel_depth=.00045; c.bevel_resolution=3; sp=c.splines.new('NURBS'); x0=(meta['clip_x']-.5)*W-.003+r.uniform(-.0012,.0022)
        P=[(.0,-.012),(.0,.0),(.0,.0045),(.0060,.0045),(.0060,0),(.0060,-.020),(.0060,-.0255),(-.0018,-.0255),(-.0018,-.020),(-.0018,-.004),(-.0018,.0075),(.0078,.0075),(.0078,.002),(.0078,-.016)]
        sp.points.add(len(P)-1); sp.use_endpoint_u=True; sp.order_u=3
        for q,(a,b) in zip(sp.points,P): x=x0+a; g=min(1,max(0,.004-b)/H*1.6); q.co=(x,-.0008-c1*x*x*(.18+.82*g)-c2*b*b*.5,-.004+b,1)
        c.materials.append(_once('ph_clipwire',rust)); q=link(D.objects.new(f'paperclip_{i+1}',c)); q.parent=o
    return o
def clip(i,parent=None):
    """render script"""
    V=[];F=[];K=[]; w=.0095
    def box(pts,k):
        n=len(V); m=len(pts)
        for x in(-w/2,w/2): V.extend((x,y,z) for y,z in pts)
        F.append(tuple(n+a for a in range(m))[::-1]); F.append(tuple(n+m+a for a in range(m)))
        for a in range(m): b=(a+1)%m; F.append((n+a,n+b,n+m+b,n+m+a))
        K.extend([k]*(m+2))
    for s in(-1,1): box([(s*.0005,-.0145),(s*.0026,-.0150),(s*.0040,-.0135),(s*.0052,-.004),(s*.0060,.006),(s*.0061,.0135),(s*.0052,.0150),(s*.0052,.0185),(s*.0062,.0200),(s*.0072,.030),(s*.0098,.054),(s*.0094,.0572),(s*.0074,.0580),(s*.0062,.0565),(s*.0030,.030),(s*.0010,.0185),(s*.0024,.0150),(s*.0026,.0085),(s*.0008,.0050),(s*.0021,.0015),(s*.0021,-.0020),(s*.0006,-.0045)][::s],0)
    me=D.meshes.new('pin'); me.from_pydata(V,[],F); me.materials.append(_once('ph_wood',wood)); o=link(D.objects.new(f'pin_{i+1}',me)); o.parent=parent; bv=o.modifiers.new('b','BEVEL'); bv.width=.00055; bv.segments=3; bv.limit_method='ANGLE'; bv.angle_limit=.6
    c=D.curves.new('spring','CURVE'); c.dimensions='3D'; c.bevel_depth=.0007; sp=c.splines.new('POLY'); P=[(-w/2-.0011+k*.0,.0062*math.cos(a),.017+.0034*math.sin(a)) for k,a in enumerate([x*math.pi/6 for x in range(13)])]+[(w/2+.0011,.0062*math.cos(a),.017+.0034*math.sin(a)) for a in [x*math.pi/6 for x in range(13)]]
    sp.points.add(len(P)-1)
    for q,p in zip(sp.points,P): q.co=(*p,1)
    c.materials.append(_once('ph_clipwire',rust)); q=link(D.objects.new(f'spring_{i+1}',c)); q.parent=o; return o
BINDER={2:.013,6:.013}
def enamel():
    """render script"""
    m=mat('ph_enamel',(.012,.012,.013),.32); t,b,A,L=_nodes(m); v,tc=_coord(A,L,1.0); n=_noise(A,L,v,330,7,.72); g=A('ShaderNodeNewGeometry'); q=A('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; L(g.outputs['Pointiness'],q.inputs[0]); q.inputs[1].default_value=2.2; q.inputs[2].default_value=-1.1; q2=A('ShaderNodeMath'); q2.operation='ADD'; L(q.outputs[0],q2.inputs[0]); L(n,q2.inputs[1])
    w=_range(A,L,q2.outputs[0],.575,.60,0,1); rs=_range(A,L,_noise(A,L,v,700,5),.40,.58,0,1); L(_mix(A,L,w,(.013,.013,.014),_mix(A,L,rs,(.26,.24,.22),(.17,.055,.018))),b.inputs['Base Color']); L(_range(A,L,w,0,1,.30,.72),b.inputs['Roughness'])
    bp=A('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.00012; bp.invert=True; L(w,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
def binder(i,parent=None):
    """render script"""
    d=BINDER[i]; w=.0125; P=[]
    for k in range(9): a=math.radians(250-k*30); P.append((.0019+.0012*math.cos(a),-.0125+.0012*math.sin(a)))
    P=[(y,z) for y,z in P]+[(.0052,.0012),(.0050,.0022),(.0042,.0027)]; P=P+[(-y,z) for y,z in P[::-1]]
    V=[];F=[]; nx=10
    for a in range(nx+1):
        x=(a/nx*2-1)*w
        for y,z in P: V.append((x,y,z-d+.001))
    for a in range(nx):
        for b in range(len(P)-1): q=a*len(P)+b; F.append((q,q+1,q+len(P)+1,q+len(P)))
    me=D.meshes.new('binder'); me.from_pydata(V,[],F); me.materials.append(_once('ph_enamel',enamel)); me.polygons.foreach_set('use_smooth',[True]*len(F)); o=link(D.objects.new(f'pin_{i+1}',me)); o.parent=parent
    so=o.modifiers.new('厚','SOLIDIFY'); so.thickness=.0004; so.offset=0; bv=o.modifiers.new('b','BEVEL'); bv.width=.00012; bv.segments=2; bv.limit_method='ANGLE'; bv.angle_limit=.7
    for sgn,lean in((1,.0),(-1,.0)):
        c=D.curves.new('ear','CURVE'); c.dimensions='3D'; c.bevel_depth=.00062; c.bevel_resolution=3; sp=c.splines.new('NURBS'); y0=.0019*sgn; zt=.0045; Q=[(-.0118,y0,-.0125),(-.0095,y0,-.0125),(-.0088,y0*2.2,-.010),(-.0062,.0058*sgn,.001),(-.0046,.0030*sgn,d-.004),(-.0050,.0016*sgn,d+zt-.004),(-.0036,.0012*sgn,d+zt),(0,.0012*sgn,d+zt+.0012)]; Q=Q+[(-x,y,z) for x,y,z in Q[-2::-1]]
        sp.points.add(len(Q)-1); sp.use_endpoint_u=True; sp.order_u=3
        for q,(x,y,z) in zip(sp.points,Q): q.co=(x,y,z-d+.001,1)
        c.materials.append(_once('ph_clipwire',rust)); q=link(D.objects.new(f'binder_ear_{i+1}',c)); q.parent=o
    return o
def rope(parent=None):
    """render script"""
    c=D.curves.new('photo_rope','CURVE'); c.dimensions='3D'; c.bevel_depth=.00085; c.bevel_resolution=2; e=_rope(-.42); r=random.Random(7); P=[Vector((.49,2.262,2.085)),Vector((.48,2.25,2.082))]+[_rope(2.24-.002*k) for k in range(1331)]+[e+Vector((0,-.003,.004*k)) for k in range(1,26)]+[Vector((e.x,-.40,2.352))]
    for k in range(3):
        sp=c.splines.new('POLY'); sp.points.add(len(P)-1)
        for j,(q,p) in enumerate(zip(sp.points,P)): a=j*.002/.0085*6.2832+k*2.0944; q.co=(p.x+.00082*math.cos(a),p.y,p.z+.00082*math.sin(a),1)
    fz=D.curves.new('rope_fuzz','CURVE'); fz.dimensions='3D'; fz.bevel_depth=.00005; fz.bevel_resolution=0
    for _ in range(2600):
        p=_rope(r.uniform(-.40,2.2)); a=r.uniform(0,6.28); d=Vector((math.cos(a),r.uniform(-.9,.9),math.sin(a))); l=r.uniform(.0015,.0060); sp=fz.splines.new('POLY'); sp.points.add(2); bd=Vector((r.gauss(0,.4),r.gauss(0,.4),r.gauss(0,.4)))*l
        for q,v in zip(sp.points,(p,p+d*l*.55,p+d*l+bd)): q.co=(*v,1)
    c.materials.append(_once('ph_rope',lambda:mat('ph_rope',(.30,.23,.14),.95))); fz.materials.append(_once('ph_fuzz',lambda:mat('ph_fuzz',(.42,.34,.22),.9))); o=link(D.objects.new('photo_rope',c)); o.parent=parent; q=link(D.objects.new('rope_fuzz',fz)); q.parent=o; return o

def sway(i,f,empty=1.0):
    """render script"""
    t=f/30; n=lambda k,s:noise.noise((t*s,i*5.1+k,9.1))
    if i==9: a=math.radians(17)*empty*math.exp(-max(0,t-10)/9.0); return (a*.9*math.sin(t*4.1)+.05*n(1,.6), a*math.sin(t*6.9+.8), a*.35*math.sin(t*5.3))
    return (.10*n(1,.35)+.02*math.sin(t*2.3+i), .035*n(2,.6)+.012*math.sin(t*5.2+i*1.7), .02*n(3,.5))
def pose(i,f,L=None,empty=1.0):
    a,b,c=sway(i,f,empty); return rest(i,L)@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(b,4,'X')@Matrix.Rotation(c,4,'Y')
def hang(van,N,sway=True,step=2,empty=1.0):
    L=layout(); ph=[photo(i,van) for i in range(9)]; cl=[(binder if i in BINDER else clip)(i,van) for i in range(10)]; ro=rope(van)
    for i in range(10):
        for o in ([cl[i]]+([ph[i]] if i<9 else [])):
            o.rotation_mode='QUATERNION'; off=Matrix.Translation((0,0,.002-BINDER.get(i,0) if o is not cl[i] else 0))
            fs=range(1,N+step,1 if i==9 else step) if sway else [1]
            for f in fs:
                M=(pose(i,f,L,empty) if sway else rest(i,L))@off; o.location=M.translation; o.rotation_quaternion=M.to_quaternion()
                if sway: o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    return dict(photos=ph,clips=cl,rope=ro,layout=L)
