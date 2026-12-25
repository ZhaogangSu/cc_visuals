"""render script"""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
D=bpy.data; TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'s02_terminal_tex')
LF='/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'
MM=.001; T=None; U=19.05

def _col():
    c=D.collections.get('TERMINAL')
    if not c: c=D.collections.new('TERMINAL'); bpy.context.scene.collection.children.link(c)
    return c
def _ob(n,data,parent=None,M=None):
    o=D.objects.new(n,data); _col().objects.link(o); o.parent=parent
    if M is not None: o.matrix_basis=M
    return o
def _fc(idb):
    a=idb.animation_data.action if idb.animation_data else None
    if not a: return []
    sl=idb.animation_data.action_slot
    return [c for l in a.layers for s in l.strips for b in s.channelbags if b.slot==sl for c in b.fcurves]
def _key(owner,tree,prop,ks,interp='CONSTANT',extra=False):
    """render script"""
    n=len(_fc(tree)); path=owner.path_from_id(prop)
    for c in _fc(tree):
        if c.data_path==path: c.keyframe_points.clear()
    for f,v in ks: setattr(owner,prop,v); owner.keyframe_insert(prop,frame=f)
    for c in _fc(tree):
        if c.data_path==path:
            for k in c.keyframe_points: k.interpolation=interp
            if extra: c.extrapolation='LINEAR'
def _mesh(n,vs,fs,mat,smooth=True,attrs=None):
    me=D.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs)
    if mat: me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    for a,v in (attrs or {}).items(): me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.asarray(v,'f4'))
    me.validate(); return me
def ring(w,h,r,cx=0,cy=0,n=7,k=6):
    """render script"""
    r=min(r,w/2-.01,h/2-.01); P=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a0=i*math.pi/2; c=(sx*(w/2-r),sy*(h/2-r)); arc=[(c[0]+r*math.cos(a0+math.pi/2*j/n),c[1]+r*math.sin(a0+math.pi/2*j/n)) for j in range(n+1)]
        P+=arc; nx=((-1,1),(-1,-1),(1,-1),(1,1))[i]; a1=(i+1)*math.pi/2; q=(nx[0]*(w/2-r)+r*math.cos(a1),nx[1]*(h/2-r)+r*math.sin(a1)); p=arc[-1]
        P+=[(p[0]+(q[0]-p[0])*j/k,p[1]+(q[1]-p[1])*j/k) for j in range(1,k)]
    return [(x+cx,y+cy) for x,y in P]
def loft(rings,cap0=True,cap1=True,base=0):
    """render script"""
    m=len(rings[0]); vs=[p for r in rings for p in r]; fs=[]
    for i in range(len(rings)-1):
        for j in range(m): a,b=i*m+j,i*m+(j+1)%m; fs.append((base+a,base+a+m,base+b+m,base+b))
    if cap0: fs.append(tuple(base+j for j in range(m)))
    if cap1: fs.append(tuple(base+(len(rings)-1)*m+j for j in reversed(range(m))))
    return vs,fs
def rbox(w,h,d,r=3,f=1,k=4,cx=0,cy=0,z=0):
    """render script"""
    R=[(f+.5,0)]+[(f*(1-math.sin(a)),f*(1-math.cos(a))) for a in(math.pi/2*i/k for i in range(k+1))]
    A=[[(x,y,z-dz) for x,y in ring(w-2*i,h-2*i,max(.05,r-i),cx,cy)] for i,dz in R]; B=[[(x,y,z-d+dz) for x,y in ring(w-2*i,h-2*i,max(.05,r-i),cx,cy)] for i,dz in reversed(R)]
    return A+B
def solid(n,rings,mat,parent,M=None,**k):
    vs,fs=loft(rings,**k); o=_ob(n,_mesh(n,[(x*MM,y*MM,z*MM) for x,y,z in vs],fs,mat),parent,M); return o

class NT:
    """render script"""
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.B=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.I=s.B.inputs
    def n(s,k,**a):
        q=s.t.nodes.new('ShaderNode'+k)
        for x,v in a.items(): setattr(q,x,v)
        return q
    def l(s,a,b):
        if hasattr(a,'links'): s.t.links.new(a,b)
        else: b.default_value=(*a,1) if isinstance(a,tuple) and len(a)==3 and len(b.default_value)==4 else a
    def M(s,op,a,b=None,c=None,cl=False):
        q=s.n('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):
            if v is not None: s.l(v,q.inputs[i])
        return q.outputs[0]
    def V(s,op,a,b=None):
        q=s.n('VectorMath',operation=op); s.l(a,q.inputs[0])
        if b is not None: s.l(b,q.inputs[1])
        return q.outputs[1 if op in('LENGTH','DOT_PRODUCT') else 0]
    def mr(s,x,a,b,c=0,d=1,sm=True):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP' if sm else 'LINEAR')
        for i,v in enumerate((x,a,b,c,d)): s.l(v,q.inputs[i])
        return q.outputs[0]
    def mix(s,f,a,b,op='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=op); s.l(f,q.inputs[0]); s.l(a,q.inputs[6]); s.l(b,q.inputs[7]); return q.outputs[2]
    def noise(s,v,sc,det=3,ro=.6,di=0,st=None):
        if st: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=st; s.l(v,mp.inputs[0]); v=mp.outputs[0]
        q=s.n('TexNoise'); s.l(v,q.inputs['Vector'])
        for k,x in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',di)): q.inputs[k].default_value=x
        return q.outputs[0]
    def val(s,v): q=s.n('Value'); q.outputs[0].default_value=v; return q.outputs[0]
    def xyz(s,v): q=s.n('SeparateXYZ'); s.l(v,q.inputs[0]); return q.outputs
    def vec(s,x=0,y=0,z=0):
        q=s.n('CombineXYZ')
        for i,v in enumerate((x,y,z)): s.l(v,q.inputs[i])
        return q.outputs[0]
    def attr(s,n,obj=False): q=s.n('Attribute',attribute_name=n,attribute_type='OBJECT' if obj else 'GEOMETRY'); return q.outputs['Fac']
    def bump(s,h,st,di,nm=None):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=di; s.l(h,q.inputs['Height'])
        if nm is not None: s.l(nm,q.inputs['Normal'])
        return q.outputs[0]
    def img(s,im,v,interp='Closest',ext='EXTEND'): q=s.n('TexImage',interpolation=interp,extension=ext,image=im); s.l(v,q.inputs[0]); return q
def _load(f,seq=False):
    im=D.images.load(TEX+'/'+f,check_existing=not seq)
    if seq: im.source='SEQUENCE'
    return im
def _seq(q,start=1):
    """render script"""
    u=q.image_user; u.frame_duration=1; u.frame_start=-1000; u.use_auto_refresh=True; u.use_cyclic=False; return u

def _lcd(n,color,px,py,o):
    """render script"""
    P=n.M; geo=n.n('NewGeometry'); vt=n.n('VectorTransform',vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT'); n.l(geo.outputs['Incoming'],vt.inputs[0]); ix,iy,iz=n.xyz(vt.outputs[0]); iz=P('MAXIMUM',iz,.05)
    tv=P('DIVIDE',iy,iz); th=P('ABSOLUTE',P('DIVIDE',ix,iz)); wash=P('ADD',P('MULTIPLY',n.mr(tv,.12,1.6),.75),P('MULTIPLY',n.mr(th,.45,2.2),.55),cl=True); below=n.mr(P('MULTIPLY',tv,-1),.05,1.1)
    cg=n.n('Gamma'); n.l(color,cg.inputs[0]); n.l(P('ADD',P('SUBTRACT',1.06,P('MULTIPLY',wash,.62)),P('MULTIPLY',below,1.1)),cg.inputs[1]); c=n.mix(P('MULTIPLY',wash,.30),cg.outputs[0],(.62,.60,.50))
    u=P('DIVIDE',px,1280.); v=P('DIVIDE',py,1024.); uv=n.vec(u,v,o['seed']); ex=P('MINIMUM',u,P('SUBTRACT',1.,u)); ey=P('MINIMUM',v,P('SUBTRACT',1.,v))
    un=P('MULTIPLY',n.mr(ex,0,.26,.62,1),n.mr(ey,0,.24,.66,1)); un=P('MULTIPLY',un,n.mr(n.noise(uv,2.3,2),.32,.68,.80,1.08)); un=P('MULTIPLY',un,n.mr(v,.0,1.,.94,1.04,False))
    leak=P('ADD',P('MULTIPLY',P('EXPONENT',P('MULTIPLY',P('SUBTRACT',1.,v),-26.)),n.mr(n.noise(n.vec(u,o['seed']),5,1),.42,.72,.15,1)),P('MULTIPLY',P('EXPONENT',P('MULTIPLY',ex,-34.)),n.mr(n.noise(n.vec(v,o['seed']+4),4,1),.45,.7,.0,.8)))
    black=n.V('ADD',(.0042,.0048,.0062),n.V('SCALE',(.030,.034,.044))); sc=black.node.inputs[1].links[0].from_node; n.l(P('ADD',leak,P('MULTIPLY',wash,.5)),sc.inputs['Scale'])

    cam=n.n('CameraData'); k=o['lens']/80.; g=P('MULTIPLY',n.mr(cam.outputs['View Distance'],.50*k,1.25*k,1,0),o['grid']); fx=P('FRACT',px); fy=P('FRACT',py)
    def bar(a,b,x,e=.035): return P('MULTIPLY',n.mr(x,a-e,a+e),n.mr(x,b-e,b+e,1,0))
    op=P('MULTIPLY',bar(.10,.92,fy),P('SUBTRACT',1.,P('MULTIPLY',P('LESS_THAN',fy,.27),P('LESS_THAN',P('FRACT',P('MULTIPLY',px,3.)),.38)))); sub=n.vec(*[P('MULTIPLY',P('MULTIPLY',bar(a,b,fx),op),1/(.27*.75)*.93) for a,b in((.045,.315),(.375,.645),(.705,.975))])
    gm=n.n('Mix',data_type='VECTOR'); n.l(g,gm.inputs[0]); gm.inputs[4].default_value=(1,1,1); n.l(sub,gm.inputs[5]); c=n.V('MULTIPLY',n.V('ADD',c,black),gm.outputs[1])

    tc=n.n('TexCoord').outputs['Object']; W=o['wear']
    sm=n.mr(n.noise(tc,14,4,.6,1.8,(1,2.6,1)),.46,.70); fi=n.mr(n.noise(tc,95,3,.65,.5,(1,5,1)),.45,.72); smear=P('MULTIPLY',P('MULTIPLY',sm,P('ADD',.45,P('MULTIPLY',fi,.55))),W)
    vo=n.n('TexVoronoi',feature='F1'); n.l(tc,vo.inputs['Vector']); vo.inputs['Scale'].default_value=520; rs=n.xyz(vo.outputs['Color']); speck=P('MULTIPLY',P('LESS_THAN',vo.outputs['Distance'],P('MULTIPLY',rs[0],.17)),P('GREATER_THAN',rs[1],P('SUBTRACT',.78,P('MULTIPLY',n.mr(v,.55,1.),.35))))
    v2=n.n('TexVoronoi',feature='F1'); n.l(tc,v2.inputs['Vector']); v2.inputs['Scale'].default_value=62; r2=n.xyz(v2.outputs['Color']); drop=P('MULTIPLY',bar(.045,.075,P('DIVIDE',v2.outputs['Distance'],P('ADD',.6,r2[0])),.012),P('GREATER_THAN',r2[1],.86))
    dust=P('MULTIPLY',P('ADD',P('MULTIPLY',speck,.8),P('ADD',P('MULTIPLY',n.mr(v,.86,1.),.22),P('MULTIPLY',smear,.10))),W,cl=True)
    blk=P('SUBTRACT',1.,P('ADD',P('MULTIPLY',dust,.62),P('ADD',P('MULTIPLY',smear,.30),P('MULTIPLY',drop,.22))),cl=True)
    lp=n.n('LightPath'); st=P('MULTIPLY',P('MULTIPLY',P('MULTIPLY',un,blk),.38*o['pw']),P('SUBTRACT',1.,lp.outputs['Is Diffuse Ray']))
    n.l(c,n.I['Emission Color']); n.l(st,n.I['Emission Strength']); n.l(n.mix(P('ADD',dust,P('MULTIPLY',drop,.25),cl=True),(.010,.011,.013),(.24,.22,.19)),n.I['Base Color'])
    n.l(P('ADD',P('ADD',.27,P('MULTIPLY',smear,.26)),P('ADD',P('MULTIPLY',dust,.3),P('MULTIPLY',drop,.2))),n.I['Roughness']); n.l(n.bump(n.noise(tc,5200,2),.10,.00004),n.I['Normal']); n.m.cycles.emission_sampling='NONE'
def _px(n):
    uv=n.n('UVMap',uv_map='px').outputs[0]; x,y,_=n.xyz(uv); return x,y
def _fit(n,px,py,x0,y0,w,h,fw=None,fh=None):
    """render script"""
    P=n.M; return n.vec(P('DIVIDE',P('SUBTRACT',P('ADD',P('FLOOR',px),.5),float(x0)),float(w)),P('SUBTRACT',1.,P('DIVIDE',P('SUBTRACT',P('ADD',P('FLOOR',py),.5),float(y0)),float(h))))
def _cut(R,hole):
    """render script"""
    x0,y0,x1,y1=R; a,b,c,d=max(x0,hole[0]),max(y0,hole[1]),min(x1,hole[2]),min(y1,hole[3])
    if a>=c or b>=d: return [R]
    return [r for r in((x0,y0,x1,b),(x0,d,x1,y1),(x0,b,a,d),(c,b,x1,d)) if r[2]>r[0] and r[3]>r[1]]
CELL=(222,622,515,656)
FEED={1:(0,32),2:(641,32),3:(0,515),4:(641,515)}; FW,FH=639,480
def _panel(n0,aw,ah,parts,parent):
    """render script"""
    vs=[];fs=[];uv=[];mi=[];ms=[]
    for r,m in parts:
        if m not in ms: ms.append(m)
        i=len(vs)
        for x,y in((r[0],r[3]),(r[2],r[3]),(r[2],r[1]),(r[0],r[1])): vs.append(((x/1280-.5)*aw*MM,(.5-y/1024)*ah*MM,0)); uv+=[x,y]
        fs.append((i,i+1,i+2,i+3)); mi.append(ms.index(m))
    me=D.meshes.new(n0); me.from_pydata(vs,[],fs); [me.materials.append(m) for m in ms]; me.uv_layers.new(name='px').data.foreach_set('uv',[float(a) for a in uv]); me.polygons.foreach_set('material_index',mi); return _ob(n0,me,parent)

def plastic(name,color,yellow=.3,rough=.42,wear=1,dirt=(.035,.028,.02)):
    n=NT('屏件_'+name); P=n.M; tc=n.n('TexCoord').outputs['Object']; geo=n.n('NewGeometry'); up=n.xyz(geo.outputs['Normal'])[2]
    big=n.noise(tc,9,4,.6,.6); smear=n.noise(tc,38,4,.65,1.4,(1,2.4,1)); crev=n.attr('crev'); touch=n.attr('touch')
    c=n.mix(P('MULTIPLY',n.mr(big,.30,.72,.35,1),yellow),color,tuple(a*b for a,b in zip(color,(1.0,.80,.44))))
    c=n.mix(P('MULTIPLY',n.mr(smear,.50,.74),.20*wear),c,(.16,.13,.10)); c=n.mix(P('MULTIPLY',touch,n.mr(smear,.36,.62,.15,.62),cl=True),c,(.11,.085,.06)); c=n.mix(P('MULTIPLY',crev,n.mr(big,.25,.6,.7,1),cl=True),c,dirt)
    v=n.n('TexVoronoi'); n.l(tc,v.inputs['Vector']); v.inputs['Scale'].default_value=330; r=n.xyz(v.outputs['Color']); sp=P('MULTIPLY',P('LESS_THAN',v.outputs['Distance'],P('MULTIPLY',r[0],.16)),P('GREATER_THAN',r[1],.90)); c=n.mix(P('MULTIPLY',sp,.75*wear),c,(.05,.038,.026))
    dust=P('MULTIPLY',n.mr(up,.45,.95),P('MULTIPLY',n.mr(n.noise(tc,420,4,.75),.36,.62),n.mr(big,.3,.6,.55,1))); c=n.mix(P('MULTIPLY',dust,.62*wear),c,(.27,.25,.22)); n.l(c,n.I['Base Color'])
    sc=n.mr(n.noise(tc,60,2,.5,0,(1,46,1)),.66,.72); n.l(P('ADD',P('SUBTRACT',P('ADD',rough,P('MULTIPLY',P('SUBTRACT',smear,.5),.30)),P('MULTIPLY',touch,.16)),P('ADD',P('MULTIPLY',dust,.4),P('MULTIPLY',sc,.08)),cl=True),n.I['Roughness'])
    gr=n.noise(tc,1500,2,.5); n.l(n.bump(P('ADD',P('MULTIPLY',gr,P('SUBTRACT',1.,P('MULTIPLY',touch,.7))),P('ADD',P('MULTIPLY',dust,.8),P('MULTIPLY',sc,-.25))),.30,.00012),n.I['Normal']); n.I['Specular IOR Level'].default_value=.45; return n.m
def simple(name,c,r=.5,emit=None,p=0):
    n=NT('屏件_'+name); n.I['Base Color'].default_value=(*c,1); n.I['Roughness'].default_value=r
    if emit: n.I['Emission Color'].default_value=(*emit,1); n.I['Emission Strength'].default_value=p
    return n.m
def paper(name,file,sheen=.75,trans=.0):
    n=NT('屏件_'+name); uv=n.n('UVMap',uv_map='UVMap').outputs[0]; q=n.img(_load(file),uv,'Cubic'); tc=n.n('TexCoord').outputs['Object']; ns=n.noise(tc,45,4); n.l(n.mix(n.mr(ns,.45,.75,0,.35),q.outputs[0],(.33,.25,.13)),n.I['Base Color']); n.I['Roughness'].default_value=sheen; n.l(n.bump(n.noise(tc,900,4,.7),.35,.0001),n.I['Normal'])
    if trans: tl=n.n('BsdfTranslucent'); n.l(n.mix(1.,q.outputs[0],(1,.80,.55),'MULTIPLY'),tl.inputs[0]); mx=n.n('MixShader'); mx.inputs[0].default_value=trans; n.t.links.new(n.B.outputs[0],mx.inputs[1]); n.t.links.new(tl.outputs[0],mx.inputs[2]); n.t.links.new(mx.outputs[0],next(x for x in n.t.nodes if x.type=='OUTPUT_MATERIAL').inputs[0])
    return n.m
def sheet(n,w,h,f,mat,parent,M,nx=24,ny=24):
    """render script"""
    vs=[];uv=[]
    for j in range(ny+1):
        for i in range(nx+1): u,v=i/nx,j/ny; d=f(u,v); vs.append((((u-.5)*w+d[0])*MM,((v-.5)*h+d[1])*MM,d[2]*MM)); uv.append((u,v))
    fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]; me=_mesh(n,vs,fs,mat); L=me.uv_layers.new(name='UVMap');
    for l in me.loops: L.data[l.index].uv=uv[l.vertex_index]
    o=_ob(n,me,parent,M); s=o.modifiers.new('厚','SOLIDIFY'); s.thickness=.00011; s.offset=0; return o
def wire(n,pts,r,mat,parent):
    cu=D.curves.new(n,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r*MM; cu.bevel_resolution=4; cu.use_fill_caps=True; sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for b,p in zip(sp.bezier_points,pts): b.co=Vector(p)*MM; b.handle_left_type=b.handle_right_type='AUTO'
    cu.materials.append(mat); return _ob(n,cu,parent)

def _monitor(side,aw,ah,bz,parts,shell,o,root):
    """render script"""
    bs,bt,bb=bz; W,H=aw+2*bs,ah+bt+bb; cy=(bt-bb)/2; q=random.Random(side)
    X,Z,tilt,toe=o['pose'][side]; E=_ob('屏组_'+side,None,root,Matrix.Translation((X*MM,0,Z*MM))@Matrix.Rotation(toe,4,'Z')@Matrix.Rotation(math.radians(90)-tilt,4,'X')); E.empty_display_size=.05
    scr=_panel('屏面_'+side,aw,ah,parts,E)
    R=[];cr=[]
    def add(w,h,r,z,c=0,s=0): R.append([(x,y,z) for x,y in ring(w,h,r,0,cy*s,k=10)]); cr.append(c)
    add(aw-.2,ah-.2,.6,-.6,1); add(aw+.1,ah+.1,.6,.0,1); add(aw+.5,ah+.5,.7,.6,.8,.0); add(aw+1.6,ah+1.6,1.0,2.6,.35,.0)
    for i in range(1,6): a=math.pi/2*i/5; add(aw+1.6+2*1.2*(1-math.cos(a)),ah+1.6+2*1.2*(1-math.cos(a)),1.0+i*.25,2.6+1.2*math.sin(a),0,0)
    add(aw+6,ah+6,3,3.82,0,.12); add(W-14,H-14,9,3.75,0,.85); add(W-8,H-8,11,3.6,0,1)
    for i in range(0,8): a=math.pi/2*i/7; add(W-2*3.2*(1-math.sin(a)),H-2*3.2*(1-math.sin(a)),12+2*math.sin(a),3.4-3.2*(1-math.cos(a)),0,1)
    add(W,H,14,-7.6,0,1); add(W-.25,H-.25,14,-7.95,.5,1); add(W-1.6,H-1.6,13.4,-8.0,1,1); add(W-1.6,H-1.6,13.4,-8.75,1,1); add(W-.5,H-.5,14,-8.8,.5,1); add(W-.3,H-.3,14,-9.1,0,1)
    add(W-1.5,H-1.5,14,-20,0,1); add(W-4,H-4,15,-33,0,1)
    for i in range(1,7): a=math.pi/2*i/6; add(W-4-2*11*(1-math.cos(a)),H-4-2*11*(1-math.cos(a)),15+4*math.sin(a),-33-11*math.sin(a),0,1)
    add(W-90,H-90,24,-46,0,1); add(W-104,H-104,22,-58,.3,1); add(W-150,H-150,20,-60,0,1)
    vs,fs=loft(R,cap0=False); m=len(R[0]); crev=[c for c in cr for _ in range(m)]; bx=(W/2-60)
    touch=[max(0,1-math.hypot((x-bx)/48,(y+H/2-cy-10)/13))*(z>0)+.7*max(0,1-math.hypot((abs(x)-W/2)/14,(y-20)/70))*(z>-9) for x,y,z in vs]
    sh=_ob('屏壳_'+side,_mesh('屏壳_'+side,[(x*MM,y*MM,z*MM) for x,y,z in vs],fs,shell,attrs={'crev':crev,'touch':touch}),E)
    dark=o['m_dark']; yb=cy-H/2+bb*.46
    for i in range(5):
        x=W/2-34-i*15; solid(f'屏_钮缝_{side}{i}',rbox(10.9,4.9,.3,2.4,.1,1,x,yb,3.80),dark,E); solid(f'屏_钮_{side}{i}',rbox(10,4,2.2,2,.6,3,x,yb,4.55 if i!=q.randrange(5) else 4.1),o['m_btn'],E)
    solid('屏_灯眼_'+side,rbox(3.2,3.2,1,1.5,.3,3,W/2-16,yb,4.05),o['m_led'],E); solid('屏_撕掉的牌_'+side,rbox(27,7.5,.05,.8,.01,1,0,yb,3.84),o['m_ghost'],E)
    for i in range(34): solid(f'屏_散热_{side}{i}',rbox(3,9,.12,1.4,.02,1),dark,E,Matrix.Translation(Vector(((i-16.5)*6.6,cy+H/2-1.55+.03,-20.5))*MM)@Matrix.Rotation(-math.pi/2-.11,4,'X'))

    G=Matrix.Translation((X*MM,0,0))@Matrix.Rotation(toe,4,'Z')
    solid('屏_脖子_'+side,rbox(74,Z*.92,20,9,3,4,0,Z*.46,-66),shell,root,G@Matrix.Rotation(math.radians(90),4,'X')); solid('屏_底座_'+side,rbox(236,172,13,60,5,5,0,34,14),shell,root,G); solid('屏_脚垫_'+side,rbox(200,140,2,50,.3,1,0,34,1.2),dark,root,G)

    d=D.lights.new('灯_屏_'+('左' if side=='L' else '右'),'AREA'); d.shape='RECTANGLE'; d.size,d.size_y=aw*MM,ah*MM; d.color=(.80,.93,1) if side=='R' else (.84,1,.93); d.energy=(.27 if side=='R' else .10)*o['pw']*o['light']; l=_ob(d.name,d,E,Matrix.Translation((0,0,.0045))@Matrix.Rotation(math.pi,4,'Y')); l.visible_camera=False; l.visible_glossy=False

    if o['wear']>0:
        S=[(.21,-.08,20),(.225,-.02,34),(.36,-.30,-15),(-.02,.31,8),(-.31,-.36,-30),(.43,.05,50),(.08,-.42,12)] if side=='R' else [(.28,.22,14),(.31,.17,25),(-.12,-.08,-10),(.40,-.41,30),(-.40,.40,-24)]
        for i,(u,v,a) in enumerate(S):
            s=q.uniform(.9,1.15); me=_mesh('p',[(-8*s*MM,-10.5*s*MM,0),(8*s*MM,-10.5*s*MM,0),(8*s*MM,10.5*s*MM,0),(-8*s*MM,10.5*s*MM,0)],[(0,1,2,3)],o['m_print'],False); me.uv_layers.new(name='UVMap').data.foreach_set('uv',[0,0,1,0,1,1,0,1.]); p=_ob(f'屏_指印_{side}{i}',me,E,Matrix.Translation((u*aw*MM,v*ah*MM,.00006))@Matrix.Rotation(math.radians(a),4,'Z')); p.visible_shadow=False
    return E,W,H,cy
def _printmat(w):
    n=NT('屏件_指印'); uv=n.n('UVMap',uv_map='UVMap').outputs[0]; q=n.img(_load('print.png'),uv,'Cubic'); q.image.colorspace_settings.name='Non-Color'; t=n.n('BsdfTransparent'); mx=n.n('MixShader'); n.I['Base Color'].default_value=(.10,.095,.085,1); n.I['Roughness'].default_value=.20; n.I['Specular IOR Level'].default_value=.8
    n.l(n.M('MULTIPLY',q.outputs[0],.68*min(w,1.2)),mx.inputs[0]); n.t.links.new(t.outputs[0],mx.inputs[1]); n.t.links.new(n.B.outputs[0],mx.inputs[2]); ou=next(x for x in n.t.nodes if x.type=='OUTPUT_MATERIAL'); n.t.links.new(mx.outputs[0],ou.inputs[0]); return n.m

def _layout():
    K=[]; A=lambda i,l,x,y,w,r:K.append((i,l,x,y,w,r))
    A('esc','Esc',0,0,1,0); x=2
    for i in range(12): A(f'f{i+1}',f'F{i+1}',x,0,1,0); x+=1.5 if i in(3,7) else 1
    for c,s,i in zip('`1234567890-=','~!@#$%^&*()_+',range(13)): A(c,(s,c),i,1.25,1,1)
    A('backspace','Backspace',13,1.25,2,1); A('tab','Tab',0,2.25,1.5,2)
    for i,c in enumerate('qwertyuiop'): A(c,c.upper(),1.5+i,2.25,1,2)
    A('[',('{','['),11.5,2.25,1,2); A(']',('}',']'),12.5,2.25,1,2); A('\\',('|','\\'),13.5,2.25,1.5,2); A('caps','Caps Lock',0,3.25,1.75,3)
    for i,c in enumerate('asdfghjkl'): A(c,c.upper(),1.75+i,3.25,1,3)
    A(';',(':',';'),10.75,3.25,1,3); A("'",('"',"'"),11.75,3.25,1,3); A('enter','Enter',12.75,3.25,2.25,3); A('lshift','Shift',0,4.25,2.25,4)
    for i,c in enumerate('zxcvbnm'): A(c,c.upper(),2.25+i,4.25,1,4)
    A(',',('<',','),9.25,4.25,1,4); A('.',('>','.'),10.25,4.25,1,4); A('/',('?','/'),11.25,4.25,1,4); A('rshift','Shift',12.25,4.25,2.75,4)
    for i,l,x,w in(('lctrl','Ctrl',0,1.5),('lalt','Alt',2.5,1.25),('space','',3.75,6.25),('ralt','Alt',10,1.25),('menu','Menu',12.25,1.25),('rctrl','Ctrl',13.5,1.5),('fn','Fn',1.5,1),('ralt2','Fn',11.25,1)): A(i,l,x,5.25,w,5)
    for i,(a,l) in enumerate((('prtsc','Print'),('scroll','Scroll'),('pause','Pause'))): A(a,l,15.25+i,0,1,0)
    for i,(a,l) in enumerate((('ins','Insert'),('home','Home'),('pgup','Page Up'),('del','Delete'),('end','End'),('pgdn','Page Dn'))): A(a,l,15.25+i%3,1.25+i//3,1,1+i//3)
    for a,l,x,y in(('up','\u2191',16.25,4.25),('left','\u2190',15.25,5.25),('down','\u2193',16.25,5.25),('right','\u2192',17.25,5.25)): A(a,l,x,y,1,4 if y<5 else 5)
    for i,c in enumerate('789456123'): A('n'+c,c,18.5+i%3,2.25+i//3,1,2+i//3)
    for a,l,x,y,w,r in(('num','Num',18.5,1.25,1,1),('n/','/',19.5,1.25,1,1),('n*','*',20.5,1.25,1,1),('n-','-',21.5,1.25,1,1),('n0','0',18.5,5.25,2,5),('n.','.',20.5,5.25,1,5),('n+','+',21.5,2.25,1,2),('n+b','',21.5,3.25,1,3),('nent','Enter',21.5,4.25,1,4),('nentb','',21.5,5.25,1,5)): A(a,l,x,y,w,r)
    return K
KEYS=_layout()
ROW={0:(9.9,9.5),1:(9.9,9.5),2:(8.4,6),3:(7.9,0.5),4:(8.1,-6),5:(8.1,-6)}
WEAR=dict(zip('etaoinsrhldcumfpgwybvkxjqz',(1,.92,1,.86,.78,.84,.97,.74,.6,.8,.55,.72,.46,.7,.4,.42,.36,.5,.34,.42,.3,.34,.2,.18,.15,.12)))
WEAR.update(space=1,enter=.95,backspace=.9,lshift=.85,lctrl=.6,tab=.5,up=.7,down=.85,left=.5,right=.5,nent=.6,**{'n%d'%i:.5 for i in range(10)},**{str(i):.35 for i in range(10)})
def _top(w,row,x,y):
    """render script"""
    h,t=ROW[row]; hw=(w*U-6.4)/2; z=h+(y-1.0)*math.tan(math.radians(t))
    if w>5: return z+.5-.9*((y-1)/7)**2
    e=max(0,abs(x)-max(0,hw-6.4))/6.4; return z-.55+.95*e*e
def _cap(w,row):
    k=f'屏件_帽_{w}_{row}'
    if k in D.meshes: return D.meshes[k]
    W=w*U-.95; n,kk=5,(6 if w<3 else 24); b=ring(W,18.1,1.0,0,0,n,kk); t=ring(W-5.2,13.9,2.7,0,1.0,n,kk); ti=ring(W-7.0,12.1,1.9,0,1.0,n,kk); B=[(x,y,0) for x,y in b]; TT=[(x,y,_top(w,row,x,y)) for x,y in t]; TI=[(x,y,_top(w,row,x,y)) for x,y in ti]; R=[]
    L=lambda p,q,s:tuple(a+(c-a)*s for a,c in zip(p,q))
    for s in(0,.04,.2,.4,.6,.78,.88): R.append([(*[v*(1-.012*math.sin(math.pi*s)) for v in L(p,q,s)[:2]],L(p,q,s)[2]) for p,q in zip(B,TT)])
    P0=R[-1]
    for i in range(1,8): u=i/7; R.append([tuple((1-u)**2*a+2*u*(1-u)*c+u*u*d for a,c,d in zip(p,q,r)) for p,q,r in zip(P0,TT,TI)])
    for s in(.92,.78,.6,.42,.24,.08): R.append([(x*s,1+(y-1)*s,_top(w,row,x*s,1+(y-1)*s)) for x,y in ti])
    vs,fs=loft(R[::-1],cap0=True,cap1=False); return _mesh(k,[(x*MM,y*MM,z*MM) for x,y,z in vs],fs,T.m_cap)
_FN={}
def _legend(id_,lab,w,row,cap,ink,wear):
    f=_FN.setdefault('R',D.fonts.load(LF%'Bold')) if not _FN.get('R') else _FN['R']; items=[]
    x0=-(w*U-6.4)/2+1.5
    if isinstance(lab,tuple): items=[(lab[0],x0+.3,2.6,3.0),(lab[1],x0+.3,-3.2,3.0)]
    elif len(lab)==1: items=[(lab,x0+.2,1.7,4.6 if lab.isalpha() else 4.2)]
    elif lab: items=[(p,x0-.3,2.9-2.6*i,2.35) for i,p in enumerate(lab.split() if w<1.5 else [lab])]
    bm=bmesh.new()
    for t,x,y,s in items:
        cu=D.curves.new('l','FONT'); cu.body=t; cu.font=f; cu.size=s; cu.resolution_u=5; cu.align_y='CENTER' if len(t)==1 else 'BOTTOM_BASELINE'; o=D.objects.new('l',cu); me=o.to_mesh(); k=len(bm.verts); bm.from_mesh(me); bm.verts.ensure_lookup_table(); o.to_mesh_clear(); D.objects.remove(o)
        for v in bm.verts[k:]: v.co.x+=x; v.co.y+=y
    if not bm.verts: bm.free(); return
    xs=[v.co.x for v in bm.verts]; q=math.floor(min(xs)*2)/2
    while q<max(xs): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(q,0,0),plane_no=(1,0,0)); q+=.5
    for v in bm.verts: v.co=Vector((v.co.x,v.co.y,_top(w,row,v.co.x,v.co.y)+.022))*MM
    me=D.meshes.new('屏_字'); bm.to_mesh(me); bm.free(); me.materials.append(T.m_ink); o=_ob('屏_字_'+id_,me,cap); o.color=(*ink,1); o['wear']=wear; o['rnd']=(sum(map(ord,id_))*.618)%1*9; o.visible_shadow=False
def _capmat(wear):
    n=NT('屏件_键帽'); P=n.M; tc=n.n('TexCoord').outputs['Object']; oi=n.n('ObjectInfo'); w=P('MULTIPLY',n.attr('wear',True),wear); rn=P('MULTIPLY',oi.outputs['Random'],7.); x,y,z=n.xyz(tc); wv=n.V('ADD',tc,n.vec(rn,rn,rn)); geo=n.n('NewGeometry'); nz=n.xyz(geo.outputs['Normal'])[2]
    big=n.noise(wv,120,4,.6,.5); gm=n.noise(wv,420,4,.7); W=n.attr('hw',True)
    ex=P('DIVIDE',P('MAXIMUM',P('SUBTRACT',P('ABSOLUTE',x),P('SUBTRACT',W,.0064)),0.),.0056); ey=P('DIVIDE',P('ADD',y,.0002),.0062); rr=P('ADD',n.V('LENGTH',n.vec(ex,ey,0)),P('MULTIPLY',P('SUBTRACT',big,.5),1.1)); pol=P('MULTIPLY',P('MULTIPLY',n.mr(rr,.45,1.25,1,0),n.mr(z,.0045,.0062)),w,cl=True)
    low=n.mr(z,.0002,.0042,1,0); edge=P('MULTIPLY',n.mr(rr,1.05,1.7),n.mr(z,.0045,.006)); c=n.mix(P('MULTIPLY',n.mr(big,.35,.7),.38),oi.outputs['Color'],n.mix(1.,oi.outputs['Color'],(1,.80,.50),'MULTIPLY'))
    c=n.mix(P('MULTIPLY',low,n.mr(gm,.3,.62,.35,.92)),c,(.030,.023,.016)); c=n.mix(P('MULTIPLY',P('MULTIPLY',edge,w),n.mr(gm,.42,.66,.0,.55),cl=True),c,(.07,.052,.035)); c=n.mix(P('MULTIPLY',pol,.16),c,(.30,.24,.15))
    dust=P('MULTIPLY',P('MULTIPLY',n.mr(nz,.7,.98),P('SUBTRACT',1.,P('MULTIPLY',w,1.2),cl=True)),n.mr(n.noise(wv,900,3,.75),.48,.66)); c=n.mix(P('MULTIPLY',dust,.45),c,(.30,.28,.25)); n.l(c,n.I['Base Color'])
    n.l(P('ADD',P('ADD',P('SUBTRACT',.50,P('MULTIPLY',pol,.33)),P('MULTIPLY',P('SUBTRACT',gm,.5),.16)),P('MULTIPLY',dust,.3)),n.I['Roughness'])
    n.l(n.bump(P('ADD',P('MULTIPLY',n.noise(tc,3000,2,.5),P('SUBTRACT',1.,P('MULTIPLY',pol,.93))),P('ADD',P('MULTIPLY',dust,.8),P('MULTIPLY',gm,P('MULTIPLY',pol,.25)))),.34,.00009),n.I['Normal']); n.I['Subsurface Weight'].default_value=.12; n.I['Subsurface Radius'].default_value=(1,.7,.4); n.I['Subsurface Scale'].default_value=.0012; return n.m
def _inkmat():
    n=NT('屏件_键帽字'); P=n.M; tc=n.n('TexCoord').outputs['Object']; oi=n.n('ObjectInfo'); w=n.attr('wear',True); r=n.attr('rnd',True); v=n.V('ADD',tc,n.vec(r,r,r)); x,y,z=n.xyz(tc); n.l(oi.outputs['Color'],n.I['Base Color']); n.I['Roughness'].default_value=.42
    a=P('ADD',P('MULTIPLY',n.noise(v,330,3,.6),.75),P('ADD',P('MULTIPLY',n.noise(v,1700,3,.7,0,(1,3,1)),.35),P('MULTIPLY',P('ABSOLUTE',P('ADD',x,.0008)),18.))); n.l(n.mr(P('SUBTRACT',a,n.mr(w,.15,1.,.12,.70,False)),-.015,.035),n.I['Alpha']); return n.m
def _keyboard(o,root):
    """render script"""
    KB=_ob('屏组_键盘',None,root,Matrix.Translation(Vector(o['kb'][:3])*MM)@Matrix.Rotation(o['kb'][3],4,'Z')@Matrix.Rotation(math.radians(4.6),4,'X')); KB.empty_display_size=.05; W=22.5*U; Hh=6.25*U; T.kb=KB; ZT=17.5

    g=1.0; wells=[(0,0,15,6.25),(15.25,0,18.25,3.25-.0),(15.25,4.25,18.25,6.25),(18.5,1.25,22.5,6.25)]; cut=lambda a:a*U; xs=sorted({-9-W/2,W/2+9}|{v for a,_,c,_ in wells for v in(cut(a)-W/2-g,cut(c)-W/2+g)}); ys=sorted({-Hh/2-11,Hh/2+27}|{v for _,b,_,d in wells for v in(Hh/2-cut(b)+g,Hh/2-cut(d)-g)})
    inw=lambda x,y:any(cut(a)-W/2-g-.01<=x<=cut(c)-W/2+g+.01 and Hh/2-cut(d)-g-.01<=y<=Hh/2-cut(b)+g+.01 for a,b,c,d in wells); bm=bmesh.new(); VC={}
    def v(x,y,z):
        k=(round(x,3),round(y,3),z)
        if k not in VC: VC[k]=bm.verts.new((x*MM,y*MM,z*MM))
        return VC[k]
    cells={(i,j):inw((xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2) for i in range(len(xs)-1) for j in range(len(ys)-1)}; ZF=ZT-6.5
    for (i,j),c in cells.items():
        z=ZF if c else ZT; x0,x1,y0,y1=xs[i],xs[i+1],ys[j],ys[j+1]; bm.faces.new((v(x0,y0,z),v(x1,y0,z),v(x1,y1,z),v(x0,y1,z)))
        for di,dj,a,b in((1,0,(x1,y0),(x1,y1)),(-1,0,(x0,y1),(x0,y0)),(0,1,(x1,y1),(x0,y1)),(0,-1,(x0,y0),(x1,y0))):
            nb=cells.get((i+di,j+dj));
            if nb is None: bm.faces.new((v(*b,ZT),v(*a,ZT),v(*a,0),v(*b,0)))
            elif c and not nb: bm.faces.new((v(*b,ZF),v(*a,ZF),v(*a,ZT),v(*b,ZT)))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); me=D.meshes.new('屏_键盘壳'); bm.to_mesh(me); bm.free(); me.materials.append(o['m_kb'])
    n_=len(me.vertices); me.attributes.new('crev','FLOAT','POINT').data.foreach_set('value',[1. if ZF*MM-1e-6<a.co.z<ZF*MM+1e-6 else 0. for a in me.vertices]); me.attributes.new('touch','FLOAT','POINT').data.foreach_set('value',[.55 if a.co.y<-.055 else .05 for a in me.vertices]); kb=_ob('屏_键盘壳',me,KB)
    b=kb.modifiers.new('外角','BEVEL'); b.width=.0011; b.segments=4; b.limit_method='ANGLE'; b.angle_limit=1; b.harden_normals=False; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); wn=kb.modifiers.new('法线','WEIGHTED_NORMAL'); wn.keep_sharp=False
    for s in(-1,1): solid(f'屏_撑脚{s}',rbox(26,9,12,2,.8,2,s*185,Hh/2+16,2),o['m_dark'],KB)
    for i in range(3): solid(f'屏_锁灯{i}',rbox(3.6,1.8,.5,.8,.2,2,W/2-19-i*24,Hh/2+13,ZT+.25),o['m_led'] if i==2 else o['m_ledoff'],KB)
    beige,grey,odd=(.56,.53,.45),(.34,.33,.30),(.030,.032,.036); q=random.Random(8); T.keys={}
    for i,l,x,y,w,r in KEYS:
        m=_cap(w,r); c=_ob('屏_键_'+i,m,KB); c.location=((x+w/2)*U*MM-W/2*MM+q.uniform(-.12,.12)*MM,(Hh/2-(y+.5)*U)*MM,(ZT-1.6+q.uniform(-.25,.2))*MM); c.rotation_euler=(q.gauss(0,.008),q.gauss(0,.010),q.gauss(0,.010)); wr=WEAR.get(i,.12)*q.uniform(.9,1.05); c['wear']=wr; c['hw']=(w*U-6.4)/2*MM
        base=odd if i==o['odd'] else (grey if (len(l)>1 and isinstance(l,str)) or i in('up','left','down','right','n+','n+b','nent','nentb','n-','n*','n/') else beige); k=q.uniform(.93,1.05); c.color=(*[a*k for a in base],1); T.keys[i]=c
        _legend(i,l,w,r,c,(.78,.77,.72) if i==o['odd'] else (.022,.022,.024),wr if i!=o['odd'] else .25)

    vs=[];fs=[]; t=(1+5**.5)/2; V0=[Vector(a).normalized() for a in((-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1))]; F0=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]; hairs=[]
    def crumb(x,y,z,s):
        i=len(vs); e=Euler([q.uniform(0,6) for _ in range(3)]).to_matrix(); a=(q.uniform(.6,1.3),q.uniform(.6,1.2),q.uniform(.35,.8))
        for p in V0: d=e@Vector([p[k]*a[k]*s*q.uniform(.7,1.2) for k in range(3)]); vs.append(((x+d.x)*MM,(y+d.y)*MM,(z+d.z)*MM))
        fs.extend([tuple(k+i for k in f) for f in F0])
    M0=[k for k in KEYS if k[2]<15]
    for j in range(int(330*o['wear'])):
        _,_,x,y,w,r=q.choice(M0 if q.random()<.8 else KEYS); s=.22+1.25*q.random()**2.2; z=ZT-1.6+max(0,(2*s-.9))*ROW[r][0]/5.2; X=x*U-W/2; Y=Hh/2-y*U
        if q.random()<.55: X+=q.uniform(0,.2); Y-=q.uniform(2,17)
        else: X+=q.uniform(2,w*U-2); Y-=0
        if y==0 and abs(Y-Hh/2)<.1: Y-=U
        crumb(X,Y,z,s)
        if q.random()<.30: hairs.append((X,Y,z+q.uniform(.3,2)))
    for j in range(int(46*o['wear'])): s=.15+.5*q.random()**2; crumb(q.uniform(-W/2,W/2),q.choice((Hh/2+q.uniform(3,24),-Hh/2-q.uniform(3,9))),ZT+s*.4,s)
    cm=NT('屏件_饼干屑'); tc=cm.n('TexCoord').outputs['Object']; g_=cm.n('NewGeometry'); cm.l(cm.mix(cm.mr(g_.outputs['Random Per Island'],0,1,0,1,False),(.46,.27,.10),(.62,.47,.27)),cm.I['Base Color']); cm.I['Roughness'].default_value=.8; cm.l(cm.bump(cm.noise(tc,2600,3,.7),.8,.0002),cm.I['Normal']); _ob('屏_饼干屑',_mesh('屏_饼干屑',vs,fs,cm.m,False),KB)
    cu=D.curves.new('屏_毛','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.000022; cu.bevel_resolution=0
    for x,y,z in hairs+[(q.uniform(-200,200),Hh/2+q.uniform(4,20),ZT+.1) for _ in range(6)]:
        L=q.uniform(2,8); a=q.uniform(0,6.3); sp=cu.splines.new('POLY'); sp.points.add(9)
        for i,p in enumerate(sp.points): a+=q.gauss(0,.45); x+=math.cos(a)*L/9; y+=math.sin(a)*L/9; z+=q.uniform(-.12,.14); p.co=(x*MM,y*MM,z*MM,1)
    cu.materials.append(simple('灰絮',(.36,.34,.31),.9)); _ob('屏_毛',cu,KB)

def build(loc=(0,0,0),rot=0.,parent=None,power=1.,light=1.,grid=1.,lens=80,wear=1.,odd='k',notes=True):
    """render script"""
    global T
    class _T: pass
    T=_T(); root=_ob('屏_根',None,parent,None); root.location=loc; root.rotation_euler=(0,0,rot) if isinstance(rot,(int,float)) else rot; T.root=root; T.cur=[]
    o=dict(pw=power,light=light,grid=float(grid),lens=lens,wear=wear,odd=odd,pose={'L':(-232,222,math.radians(6),math.radians(9)),'R':(228,238,math.radians(8),math.radians(-10))},kb=(52,-172,1.5,math.radians(-2.2))); T.opt=o; T.type=None
    o['m_dark']=simple('黑缝',(.012,.011,.010),.6); o['m_btn']=plastic('按钮',(.36,.35,.32),.3,.36); o['m_led']=simple('绿灯',(.02,.05,.02),.25,(.12,1,.25),3.5*power); o['m_ledoff']=simple('灭灯',(.16,.20,.13),.3); o['m_ghost']=plastic('牌印',(.60,.58,.52),.1,.55); o['m_kb']=plastic('键盘',(.47,.44,.37),.75,.44,wear); o['m_print']=_printmat(wear); T.m_cap=_capmat(wear); T.m_ink=_inkmat()

    parts=[]; o['seed']=2.7
    for r in range(2):
        for c in range(3):
            R=(c*512,r*512,min(1280,c*512+512),r*512+512); n=NT(f'屏_表_{c}{r}'); px,py=_px(n); _lcd(n,n.img(_load(f'right_{c}{r}.png'),_fit(n,px,py,R[0],R[1],R[2]-R[0],512)).outputs[0],px,py,o); parts+=[(q,n.m) for q in _cut(R,CELL)]
    n=NT('屏_名字格'); px,py=_px(n); P=n.M; T.celln=n; q=n.n('TexImage',interpolation='Closest',extension='EXTEND'); n.l(_fit(n,px,py,CELL[0],CELL[1],CELL[2]-CELL[0],CELL[3]-CELL[1]),q.inputs[0]); T.cellimg=q; rv=n.val(227.); bl=n.val(1.); T.reveal,T.blink=rv,bl
    fpx=P('ADD',P('FLOOR',px),.5); c=n.mix(P('LESS_THAN',fpx,rv),tuple(_lin(v) for v in(250,222,92)),q.outputs[0]); dx=P('SUBTRACT',fpx,rv); cur=P('MULTIPLY',P('MULTIPLY',P('GREATER_THAN',dx,0.),P('LESS_THAN',dx,2.)),P('MULTIPLY',P('MULTIPLY',P('GREATER_THAN',py,626.),P('LESS_THAN',py,652.)),bl))
    _lcd(n,n.mix(cur,c,(.004,.004,.005)),px,py,o); parts.append((CELL,n.m)); _cellimage('')
    sR=plastic('壳右',(.30,.295,.27),.35,.40,wear); sL=plastic('壳左',(.54,.50,.40),.95,.44,wear)
    T.screen={}; T.dim={}; T.screen['R'],*d=_monitor('R',376.3,301.1,(18,19,31),parts,sR,o,root); T.dim['R']=(376.3,301.1,*d)

    parts=[]; o['seed']=9.1; holes=[(x,y,x+FW,y+FH) for x,y in FEED.values()]
    for r in range(2):
        for c in range(3):
            R=(c*512,r*512,min(1280,c*512+512),r*512+512); n=NT(f'屏_录像机_{c}{r}'); px,py=_px(n); _lcd(n,n.img(_load(f'left_{c}{r}.png'),_fit(n,px,py,R[0],R[1],R[2]-R[0],512)).outputs[0],px,py,o); L=[R]
            for h in holes: L=[z for k in L for z in _cut(k,h)]
            parts+=[(k,n.m) for k in L]
    T.feed={}; S=bpy.context.scene; N=max(S.frame_end,30)
    for ch,(x0,y0) in FEED.items():
        n=NT(f'屏_监控{ch}'); px,py=_px(n); P=n.M; uv=_fit(n,px,py,x0,y0,FW,FH); a=n.img(_load(f'ch{ch}_01.jpg',True),uv,'Linear'); ua=_seq(a); q=random.Random(ch); k=1; ks=[]
        for f in range(1,N+1,3): k=(k+q.randint(1,6))%8; ks.append((f+q.choice((0,0,0,1)),k))
        _key(ua,n.t,'frame_offset',ks); c=a.outputs[0]; col=n.val(0.); row=n.val(0.); sw=None; up=None
        if ch==2: b=n.img(_load('play_01.jpg',True),uv,'Linear'); up=_seq(b); sw=n.val(0.); c=n.mix(sw,c,b.outputs[0])
        _key(row,n.t,'default_value',[(1+30*i-(11 if i else 0),float(min(i,24))) for i in range(N//30+2)])
        ox=P('SUBTRACT',P('ADD',P('FLOOR',px),.5),float(x0+366)); oy=P('SUBTRACT',P('ADD',P('FLOOR',py),.5),float(y0+436)); inn=P('MULTIPLY',P('MULTIPLY',P('GREATER_THAN',ox,0.),P('LESS_THAN',ox,256.)),P('MULTIPLY',P('GREATER_THAN',oy,0.),P('LESS_THAN',oy,20.)))
        od=n.img(_load('osd.png'),n.vec(P('DIVIDE',P('ADD',ox,P('MULTIPLY',col,256.)),512.),P('SUBTRACT',1.,P('DIVIDE',P('ADD',oy,P('MULTIPLY',row,20.)),512.)))); c=n.mix(P('MULTIPLY',inn,od.outputs[1]),c,od.outputs[0]); _lcd(n,c,px,py,o); parts.append(((x0,y0,x0+FW,y0+FH),n.m)); T.feed[ch]=(n,ua,up,sw,row,col)
    T.screen['L'],*d=_monitor('L',337.9,270.3,(20,20,29),parts,sL,o,root); T.dim['L']=(337.9,270.3,*d)
    _keyboard(o,root); blink(1,N)

    bk=simple('线黑',(.020,.019,.018),.42); gy=simple('线灰',(.30,.28,.23),.5)
    wire('屏_键盘线',[(60,-88,10),(48,-50,4),(-12,-22,3.2),(-8,40,3.2),(24,110,3.2),(16,175,3.2)],2.1,gy,root)
    wire('屏_线R1',[(262,52,150),(268,78,96),(250,104,30),(200,118,5),(90,132,4.5),(20,176,4.5)],3.4,bk,root); wire('屏_线R2',[(190,50,150),(182,82,80),(160,96,14),(120,150,5),(110,180,5)],2.7,bk,root); wire('屏_线L1',[(-250,54,140),(-258,82,84),(-226,112,18),(-120,128,5),(-20,150,5),(6,178,5)],3.4,gy,root); wire('屏_线L2',[(-200,52,140),(-190,88,70),(-160,122,9),(-60,160,4),(-30,182,4)],2.7,bk,root)
    if notes: _notes(o)
    bpy.context.view_layer.update(); return T
def _lin(v): v/=255; return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def _notes(o):
    L,R=T.screen['L'],T.screen['R']; aw,ah,W,H,cy=T.dim['L']
    curl=lambda u,v:(0,0,.12+14*max(0,.62-v)**2.2*(1+.5*u)+1.1*math.sin(u*3)*(1-v))
    sheet('屏_便签',76,76,curl,paper('便签','note.png',trans=.38),L,Matrix.Translation(Vector((-W/2+16,cy+H/2-62,3.95))*MM)@Matrix.Rotation(.07,4,'Z'))
    rag=lambda u,v:((u>.5)*1.2*noise.noise((v*9,1,0))-(u<.5)*1.0*noise.noise((v*9,5,0)),0,.05+.05*noise.noise((u*6,v*4,2)))
    sheet('屏_胶带L',58,15.8,rag,paper('胶带L','tapeL.png',.6),L,Matrix.Translation(Vector((-W/2+58,cy-H/2+15,3.95))*MM)@Matrix.Rotation(-.025,4,'Z')); aw,ah,W,H,cy=T.dim['R']; sheet('屏_胶带R',58,15.8,rag,paper('胶带R','tapeR.png',.6),R,Matrix.Translation(Vector((-W/2+62,cy-H/2+16,3.95))*MM)@Matrix.Rotation(.02,4,'Z'))
def in_van(van,tidy=True,**k):
    """render script"""
    k.setdefault('loc',(-.635,1.01,1.483)); T_=build(rot=math.pi/2,parent=van,**k)
    if tidy:
        al=list(van.children_recursive); R3=van.matrix_world.to_3x3()
        for pre,col,d in((('录音机箱','录音面板','脚垫'),None,(0,-.045,0)),(('保温杯',),None,(.02,.045,0)),(('耳机',),None,(.03,-.03,0)),(('三角盒','价签','盒边','三明治','手电','咬痕','生菜','火鸡','芝士'),'V_sandwich',(.085,0,0)),(('本子','记录页'),None,(.0,.035,0)),(('餐巾纸',),None,(.02,-.08,0))):
            g=[o for o in al if (pre and o.name.startswith(pre)) or (col and any(c.name==col for c in o.users_collection))]; ws=[(o,o.matrix_world.copy()) for o in g if o.parent not in g]
            for o,m in ws: o.matrix_world=Matrix.Translation(R3@Vector(d))@m
    for o in van.children_recursive:
        b=o.name.split('.')[0]
        if b.startswith(('显示器壳','画面1','画面2','键盘','灯_屏')) and '灯_屏_' not in b: o.hide_render=True; o.hide_viewport=True
    return T_

def _cellimage(text,spacing=2):
    z=np.load(TEX+'/glyphs.npz'); G,A=z['G'],z['adv']; w,h=CELL[2]-CELL[0],CELL[3]-CELL[1]; a=np.ones((h,w,3),'f4')*np.array((250,222,92),'f4'); ink=np.array((150,16,10),'f4'); x=227-CELL[0]; xs=[227]
    for ch in text:
        g=G[ord(ch)-32]; x0=x-2; y0=626-CELL[1]; hh=min(34,h-y0); c0=max(0,x0); c1=min(w,x0+32)
        if c1>c0: s=g[:hh,c0-x0:c1-x0]; a[y0:y0+hh,c0:c1]=a[y0:y0+hh,c0:c1]*(1-s)+ink*s
        x+=int(A[ord(ch)-32])+spacing; xs.append(x+CELL[0])
    im=D.images.new('屏_名字格',w,h,alpha=False); f=np.ones((h,w,4),'f4'); f[...,:3]=a[::-1]/255; im.pixels.foreach_set(f.ravel()); im.update(); im.pack(); T.cellimg.image=im; return xs
def blink(f0,f1,busy=()):
    """render script"""
    ks=[]; f=f0; on=True;
    while f<=f1:
        b=next((e for s,e in busy if s<=f<=e),None)
        if b: ks.append((f,1.)); f=b+12; on=False; continue
        nx=min([s for s,e in busy if s>f]+[f+16]); ks.append((f,float(on))); on=not on; f=max(nx,f+1)
    _key(T.blink,T.celln.t,'default_value',ks)
def press(name,f,hold=2,depth=3.5):
    """render script"""
    k=T.keys[name.lower()]; z=k.get('z0');
    if z is None: z=k['z0']=k.location.z
    for df,v in((-3,0),(-2,.12),(-1,.62),(0,1),(hold,.96),(hold+1,.45),(hold+2,-.05),(hold+4,0)): k.location.z=z-v*depth*MM; k.keyframe_insert('location',index=2,frame=f+df)
    for c in _fc(k):
        for p in c.keyframe_points: p.interpolation='LINEAR'
def type_text(f0,text,interval=6,frames=None,jitter=1,hold=2,seed=1,spacing=2):
    """render script"""
    q=random.Random(seed); F=list(frames or []); f=f0
    if not F:
        for i in range(len(text)): F.append(f); iv=interval[min(i,len(interval)-1)] if isinstance(interval,(list,tuple)) else interval; f+=max(3,iv+(q.randint(-jitter,jitter) if jitter else 0)+(2 if text[i]==' ' else 0))
    sh=dict(zip('~!@#$%^&*()_+{}|:"<>?','`1234567890-=[]\\;\',./')); xs=_cellimage(text,spacing); last={}
    for ch,f in zip(text,F):
        k='space' if ch==' ' else sh.get(ch,ch.lower());
        if ch in sh or ch.isupper(): press('lshift',f-3,hold=5)
        h=hold
        if k in last and f-last[k]<hold+7: h=1
        press(k,f,h); last[k]=f
    _key(T.reveal,T.celln.t,'default_value',[(1,227.)]+[(f,float(x)) for f,x in zip(F,xs[1:])]); blink(1,max(bpy.context.scene.frame_end,F[-1]+60),[(F[0]-6,F[-1])]); T.type=F; return F
def replay(f0,hold=3,loop=True,first=1,last=40,until=None):
    """render script"""
    n,ua,up,sw,row,col=T.feed[2]; N=max(bpy.context.scene.frame_end,f0+1); L=(last-first+1)*hold; ks=[]; rs=[(1+30*i-(11 if i else 0),float(min(i,24))) for i in range(N//30+2) if 1+30*i<f0+11]; rs=[r for r in rs if r[0]<f0]; f=f0
    while f<=N:
        ks+=[(f+hold*i,first-1+i) for i in range(last-first+1)]; rs+=[(f+s,float(s*(3/hold)//30)) for s in range(0,L,max(1,round(30*hold/3)))]
        if not loop: break
        f+=L
    _key(up,n.t,'frame_offset',ks); _key(row,n.t,'default_value',rs)
    for s in(sw,col): _key(s,n.t,'default_value',[(1,0.),(f0,1.)]+([(until,0.)] if until else []))
    return L

def _w(o,p): bpy.context.view_layer.update(); return o.matrix_world@Vector(p)
def at(side,px,py,mm=0): aw,ah=T.dim[side][:2]; return _w(T.screen[side],((px/1280-.5)*aw*MM,(.5-py/1024)*ah*MM,mm*MM))
def cell(u=.3,mm=0): return at('R',220+300*u,639,mm)
def key(name,mm=0):
    k=T.keys[name.lower()]; i=next(z for z in KEYS if z[0]==name.lower()); return _w(k,(0,.001,(_top(i[4],i[5],0,1)+mm)*MM))
def normal(side): bpy.context.view_layer.update(); return (T.screen[side].matrix_world.to_3x3()@Vector((0,0,1))).normalized()
def up(side): bpy.context.view_layer.update(); return (T.screen[side].matrix_world.to_3x3()@Vector((0,1,0))).normalized()
