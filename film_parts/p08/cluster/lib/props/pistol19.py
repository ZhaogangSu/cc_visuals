"""render script"""
import bpy,math
from mathutils import Vector,Matrix
D=bpy.data; ZC=.0160
def _mat(name,col,rough,metal,grain=0,gs=900,edge=0,stip=0,scr=0):
    m=D.materials.get(name)
    if m: return m
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']; P=b.inputs
    P['Base Color'].default_value=(*col,1); P['Roughness'].default_value=rough; P['Metallic'].default_value=metal
    tc=N.new('ShaderNodeTexCoord')
    def noise(s,d=4,v=None): n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=s; n.inputs['Detail'].default_value=d; L.new(v or tc.outputs['Object'],n.inputs['Vector']); return n.outputs[0]
    def ramp(x,a,b_,c,d): r=N.new('ShaderNodeMapRange'); L.new(x,r.inputs[0]); [setattr(r.inputs[i+1],'default_value',v) for i,v in enumerate((a,b_,c,d))]; return r.outputs[0]
    def math_(op,a,b_): q=N.new('ShaderNodeMath'); q.operation=op; [L.new(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v) for i,v in enumerate((a,b_))]; return q.outputs[0]
    rg=ramp(noise(38,5),.35,.7,rough-.10,rough+.12)
    if scr:
        mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(60,900,60); mp.inputs['Rotation'].default_value=(0,0,.12); L.new(tc.outputs['Object'],mp.inputs[0]); s=ramp(noise(1,2,mp.outputs[0]),.66,.74,0,scr); rg=math_('SUBTRACT',rg,s)
    L.new(rg,P['Roughness'])
    if edge:
        bv=N.new('ShaderNodeBevel'); bv.samples=6; bv.inputs['Radius'].default_value=.0011; ge=N.new('ShaderNodeNewGeometry'); dt=N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; L.new(bv.outputs[0],dt.inputs[0]); L.new(ge.outputs['Normal'],dt.inputs[1])
        e=ramp(dt.outputs['Value'],.985,.90,0,1); sy=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sy.inputs[0]); mz=ramp(sy.outputs[1],.050,.084,.0,.16); e=math_('MULTIPLY',e,ramp(math_('ADD',noise(110,6),mz),.45,.62,0,edge)); fs=N.new('ShaderNodeMapping'); fs.inputs['Scale'].default_value=(420,40,420); L.new(tc.outputs['Object'],fs.inputs[0]); e=math_('MAXIMUM',e,math_('MULTIPLY',ramp(noise(1,3,fs.outputs[0]),.60,.72,0,.30),ramp(sy.outputs[1],.045,.082,0,1)))
        mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(e,mx.inputs[0]); mx.inputs[6].default_value=(*col,1); mx.inputs[7].default_value=(.21,.205,.20,1); L.new(mx.outputs[2],P['Base Color'])
    h=noise(gs,2)
    if stip:
        vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=720; vo.inputs['Randomness'].default_value=.35; L.new(tc.outputs['Object'],vo.inputs['Vector']); sp=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sp.inputs[0])
        k=math_('MULTIPLY',ramp(sp.outputs[0],.066,.069,0,1),ramp(sp.outputs[0],.114,.111,0,1)); h=math_('ADD',math_('MULTIPLY',h,.3),math_('MULTIPLY',ramp(vo.outputs['Distance'],.0,.62,stip,0),k))
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=grain; bp.inputs['Distance'].default_value=.0005; L.new(h,bp.inputs['Height']); L.new(bp.outputs[0],P['Normal']); return m
def _round(P,seg=5):
    """render script"""
    out=[]; n=len(P)
    for i in range(n):
        a,b,c=Vector(P[i-1][:2]),Vector(P[i][:2]),Vector(P[(i+1)%n][:2]); r=P[i][2] if len(P[i])>2 else .001; u,v=(a-b),(c-b); r=min(r,u.length*.48,v.length*.48); p,q=b+u.normalized()*r,b+v.normalized()*r
        for k in range(seg+1): t=k/seg; out.append((1-t)**2*p+2*t*(1-t)*b+t*t*q)
    return out
def _plate(name,loops,half,bevel,m,root,z=0,res=4):
    """render script"""
    cu=D.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=half-bevel; cu.bevel_depth=bevel; cu.bevel_resolution=res; cu.offset=-bevel
    for P in loops:
        s=cu.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=True
        for i,p in enumerate(P): s.points[i].co=(p[0],p[1],0,1)
    t=D.objects.new(name,cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update(); me=D.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(t); D.curves.remove(cu)
    o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=root; o.location.z=z; me.materials.clear(); me.materials.append(m); me.shade_smooth()
    w=o.modifiers.new('焊','WELD'); w.merge_threshold=1e-6; return o
def _box(name,a,b,m,root,bev=.0006,rz=0,seg=3):
    c=[(p+q)/2 for p,q in zip(a,b)]; d=[(q-p)/2 for p,q in zip(a,b)]; V=[(x*d[0],y*d[1],z*d[2]) for x in(-1,1) for y in(-1,1) for z in(-1,1)]; me=D.meshes.new(name); me.from_pydata(V,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=root; o.location=c; o.rotation_euler.z=rz; m and me.materials.append(m); me.shade_smooth()
    if bev: q=o.modifiers.new('倒角','BEVEL'); q.width=bev; q.segments=seg; q.harden_normals=True
    return o
def _tube(name,r0,r1,y0,y1,x,m,root,n=40):
    """render script"""
    V=[]
    for y,r in((y0,r0),(y1-.0008,r0),(y1,r0-.0008),(y1,r1+.0005),(y1-.0006,r1),(y0,r1)): V+=[(x+r*math.cos(6.2832*i/n),y,r*math.sin(6.2832*i/n)) for i in range(n)]
    F=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(5) for i in range(n)]; me=D.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(m); me.shade_smooth(); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=root; return o
def _cut(o,cutters):
    for i,c in enumerate(cutters):
        b=o.modifiers.new(f'切{i}','BOOLEAN'); b.object=c; b.operation='DIFFERENCE'; b.solver='EXACT'
    bpy.context.view_layer.update(); me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); old=o.data; ms=list(old.materials); o.data=me; me.materials.clear(); [me.materials.append(x) for x in ms]
    for p in me.polygons: p.material_index=0
    for c in cutters: D.objects.remove(c)
    import bmesh; b=bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b,verts=b.verts,dist=2e-6)
    for e in b.edges: e.smooth=not(len(e.link_faces)==2 and e.calc_face_angle(0)>.55)
    b.to_mesh(me); b.free(); me.shade_smooth() if False else [setattr(p,'use_smooth',True) for p in me.polygons]
def _make():
    root=D.objects.new('手枪19_母本',None); bpy.context.scene.collection.objects.link(root)
    sl=_mat('枪19_套筒',(.018,.018,.020),.42,.75,.10,1500,edge=.85,scr=.12); po=_mat('枪19_聚合物',(.0125,.0125,.013),.60,0,.55,1700,edge=.10,stip=1.6); st=_mat('枪19_枪管钢',(.060,.060,.063),.40,1,.05,900,scr=.14); bk=_mat('枪19_洞',(.002,.002,.002),.9,0); wh=_mat('枪19_白点',(.55,.54,.48),.6,0); mg=_mat('枪19_弹匣底',(.012,.012,.0125),.52,0,.4,1300,edge=.12)

    fr=_round([(.0215,.0775,.001),(.0330,.0785,.004),(.0365,.066,.006),(.0375,.022,.003),(.0420,.0205,.003),(.0570,.0190,.004),(.0655,.0125,.005),(.0680,.000,.008),(.0672,-.0200,.006),(.0660,-.0268,.004),(.0735,-.0312,.004),(.0800,-.0305,.004),(.0868,-.0352,.004),(.0945,-.0348,.004),(.1010,-.0400,.004),(.1085,-.0402,.004),(.1165,-.0445,.002),(.1190,-.0905,.002),(.1120,-.0935,.006),(.0850,-.0880,.010),(.0620,-.0770,.012),(.0430,-.0725,.010),(.0320,-.0800,.007),(.0262,-.0950,.0025),(.0215,-.0955,.001)])
    gd=_round([(.0412,.0135,.003),(.0555,.0125,.004),(.0618,.0060,.004),(.0632,-.0040,.006),(.0618,-.0195,.006),(.0560,-.0262,.006),(.0450,-.0258,.006),(.0410,-.0195,.004)])
    body=_plate('枪身',[fr,gd],.0148,.0042,po,root,ZC)
    C=[_box('c',(.034,y,-.02),(.040,y+.0052,.05),None,None,0) for y in(.054,)]
    C+=[_box('c',(.0268,.030,ZC+s*.0118-.002),(.0300,.0790,ZC+s*.0118+.002),None,None,0) for s in(1.18,-1.18)]
    _cut(body,C)

    top=[_box('c',(.0405,-.0190,ZC+.0052),(.0720,.0300,ZC+.02),None,None,0),_box('c',(.0405,-.0190,-.01),(.0720,.0300,ZC-.0052),None,None,0)]; _cut(body,top)

    cs=_round([(-.0125,-.0102,.0009),(-.0098,-.0120,.0010),(.0100,-.01275,.0008),(.0118,-.01275,.0006),(.0118,.01275,.0006),(.0100,.01275,.0008),(-.0098,.0120,.0010),(-.0125,.0102,.0009)],3)
    s=_plate('套筒',[[(p[0],p[1]) for p in cs]],.0870,.0010,sl,root,0,2); s.data.transform(Matrix(((1,0,0,.0100),(0,0,1,0),(0,1,0,0),(0,0,0,1)))); s.location=(0,0,ZC); s.data.flip_normals()
    C=[]
    for sg in(1,-1):
        for i in range(7): C.append(_box('c',(-.0050,-.0815+i*.0042,ZC+sg*.0133-.0011),(.0260,-.0800+i*.0042,ZC+sg*.0133+.0011),None,None,0,.05))
    C.append(_box('c',(-.0060,.0060,ZC+.0030),(.0105,.0355,ZC+.02),None,None,0)); C.append(_box('c',(-.0060,.0060,ZC-.0070),(.0005,.0355,ZC+.02),None,None,0))
    _cut(s,C)
    fa=_box('枪管尾块',(-.0014,.0062,ZC-.0086),(.0095,.0353,ZC+.0096),st,root,.0007)
    _box('抽壳钩',(.0105,.0010,ZC+.0112),(.0142,.0225,ZC+.0131),sl,root,.0005)

    _tube('枪管口',.0066,.0046,.0800,.0880,.0072,st,root).location.z=ZC; _tube('枪口黑圈',.0078,.0066,.0860,.08715,.0072,bk,root).location.z=ZC
    for r,x,y,m in((.0047,.0072,.0852,bk),(.0040,.0176,.08712,bk)):
        me=D.meshes.new('洞'); n=28; me.from_pydata([(x+r*math.cos(6.2832*i/n),y,ZC+r*math.sin(6.2832*i/n)) for i in range(n)],[],[tuple(range(n))]); me.materials.append(m); o=D.objects.new('洞',me); bpy.context.scene.collection.objects.link(o); o.parent=root
    _tube('复进簧导杆',.0030,.0012,.0850,.0876,.0176,po,root,24).location.z=ZC

    _box('准星',(-.0068,.0760,ZC-.0018),(-.0018,.0815,ZC+.0018),po,root,.0005); _box('照门',(-.0074,-.0810,ZC-.0098),(-.0018,-.0735,ZC+.0098),po,root,.0008); _box('照门缺口',(-.0077,-.0815,ZC-.0018),(-.0045,-.0730,ZC+.0018),bk,root,0); _box('准星白点',(-.0062,.0757,ZC-.0009),(-.0044,.07605,ZC+.0009),wh,root,.0003)

    tr=_round([(.0370,-.0040,.001),(.0370,.0030,.001),(.0450,.0028,.003),(.0535,.0060,.0012),(.0548,.0042,.0012),(.0480,-.0012,.004),(.0430,-.0040,.003)]); _plate('扳机',[tr],.0036,.0009,po,root,ZC); _plate('扳机保险片',[[Vector((p[0]*.94+.003,p[1]+.0011)) for p in tr]],.0011,.0004,sl,root,ZC)
    for x,y,r in((.0290,-.0040,.0014),(.0300,-.0660,.0014),(.0275,.0140,.0012)):
        n=18; me=D.meshes.new('销'); z=ZC+.01485; me.from_pydata([(x+r*math.cos(6.2832*i/n),y+r*math.sin(6.2832*i/n),z) for i in range(n)],[],[tuple(range(n))]); me.materials.append(sl); o=D.objects.new('销',me); bpy.context.scene.collection.objects.link(o); o.parent=root
    _box('拆卸杆',(.0255,.0225,ZC+.0140),(.0295,.0265,ZC+.0156),sl,root,.0005)
    mb=_round([(.1175,-.0425,.0015),(.1240,-.0420,.0025),(.1262,-.0930,.003),(.1180,-.0935,.0015)]); _plate('弹匣底板',[mb],.0142,.0022,mg,root,ZC)

    _box('握把底缝',(.11755,-.0920,ZC-.0135),(.1182,-.0440,ZC+.0135),bk,root,0,-.04)
    for o in root.children: o.hide_render=o.hide_viewport=True
    return root
_M=[None]
def build(loc=(.40,9.96,.735),rz=2.30,name='手枪'):
    if not _M[0]: _M[0]=_make()
    e=D.objects.new(name,None); e.empty_display_size=.03; bpy.context.scene.collection.objects.link(e); e.location=loc; e.rotation_euler=(0,0,rz)
    for o in _M[0].children:
        q=o.copy(); q.hide_render=q.hide_viewport=False; bpy.context.scene.collection.objects.link(q); q.parent=e; q.matrix_parent_inverse=Matrix(); q.location.x-=.045
    return e
