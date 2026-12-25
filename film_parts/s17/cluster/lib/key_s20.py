"""render script"""
import bpy,bmesh,math,os
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__))
def _mat(name,col,rough,metal=0,coat=0):
    m=bpy.data.materials.get(name)
    if m: return m,None,None
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); i=p.inputs
    i['Base Color'].default_value=(*col,1); i['Roughness'].default_value=rough; i['Metallic'].default_value=metal; i['Coat Weight'].default_value=coat; return m,nt,p
def _brass():
    m,nt,p=_mat('KEY_旧黄铜',(.60,.40,.14),.34,1)
    if nt:
        N=nt.nodes.new; L=nt.links.new; tc=N('ShaderNodeTexCoord'); a=N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=95; a.inputs['Detail'].default_value=8; b=N('ShaderNodeTexNoise'); b.inputs['Scale'].default_value=900; b.inputs['Detail'].default_value=3
        for t in(a,b): L(tc.outputs['Object'],t.inputs['Vector'])
        r=N('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.36; e[0].color=(.075,.048,.024,1); e[1].position=.58; e[1].color=(.66,.44,.16,1); L(a.outputs[0],r.inputs[0]); L(r.outputs[0],p.inputs['Base Color'])
        q=N('ShaderNodeMapRange'); q.inputs[1].default_value=.35; q.inputs[2].default_value=.62; q.inputs[3].default_value=.58; q.inputs[4].default_value=.22; L(a.outputs[0],q.inputs[0]); L(q.outputs[0],p.inputs['Roughness'])
        u=N('ShaderNodeBump'); u.inputs['Strength'].default_value=.35; u.inputs['Distance'].default_value=.0002; L(b.outputs[0],u.inputs['Height']); L(u.outputs[0],p.inputs['Normal'])
    return m
def _obj(name,data,parent):
    o=bpy.data.objects.new(name,data); bpy.context.scene.collection.objects.link(o); o.parent=parent; return o
def _tube(bm,P,rad,seg=20,cap=True):
    """render script"""
    R=[]
    for (x,r) in P: R.append([bm.verts.new((x,r*math.cos(6.28318*k/seg),rad+r*math.sin(6.28318*k/seg))) for k in range(seg)])
    for a,b in zip(R,R[1:]):
        for k in range(seg): bm.faces.new((a[k],b[k],b[(k+1)%seg],a[(k+1)%seg]))
    if cap: bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
def key_and_slip(loc=(0,0,0),scale=1):
    root=bpy.data.objects.new('KEY_AND_SLIP',None); bpy.context.scene.collection.objects.link(root); root.location=loc; root.scale=(scale,)*3

    W,H=.150,.100; nx,ny=72,18; m,nt,p=_mat('KEY_寄存单',(.8,.7,.5),.82)
    if nt:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.join(HERE,'key_slip.jpg'),check_existing=True); t.image.pack(); nt.links.new(t.outputs[0],p.inputs['Base Color'])
        z=nt.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=260; z.inputs['Detail'].default_value=6; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],z.inputs['Vector']); b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.4; b.inputs['Distance'].default_value=.0003; nt.links.new(z.outputs[0],b.inputs['Height']); nt.links.new(b.outputs[0],p.inputs['Normal']); p.inputs['Specular IOR Level'].default_value=.25
    def h(u,v):
        a=.0024*max(0,1-abs(u-1/3)/.17)+.0010*max(0,1-abs(u-2/3)/.12)*(.6+.4*v)
        a+=.0125*max(0,(u-2/3)*3)**1.6*(.75+.35*v)+.0020*max(0,1-u*9)*(1-v)+.0007*math.sin(9*u+5*v)*math.sin(7*v+1.)
        return a+.0013
    bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); g=[[bm.verts.new(((i/nx-.5)*W,(j/ny-.5)*H,h(i/nx,j/ny))) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            f=bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i])); f.smooth=True
            for l,(a,b) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(a/nx,b/ny)
    me=bpy.data.meshes.new('SLIP'); bm.to_mesh(me); bm.free(); me.materials.append(m); s=_obj('SLIP',me,root); q=s.modifiers.new('t','SOLIDIFY'); q.thickness=.00018; q.offset=-1

    k=_obj('KEY_ROOT',None,root); k.location=(-.026,-.041,.0036); k.rotation_euler=(0,0,math.radians(-9)); br=_brass(); r=.0031
    bm=bmesh.new(); _tube(bm,[(-.016,.0030),(-.0145,.0046),(-.0125,.0046),(-.0115,.0031),(-.010,.0031),(-.0092,.0041),(-.0078,.0041),(-.0070,.0030),(.036,.0027),(.0365,.0033),(.0385,.0033),(.039,.0026),(.0405,.0021),(.041,.0010)],.0046)
    def plate(pts,z0,z1):
        a=[bm.verts.new((x,y,z0)) for x,y in pts]; b=[bm.verts.new((x,y,z1)) for x,y in pts]; bm.faces.new(a[::-1]); bm.faces.new(b)
        for i in range(len(pts)): j=(i+1)%len(pts); bm.faces.new((a[i],a[j],b[j],b[i]))
    plate([(.0235,-.0015),(.0235,-.0145),(.0262,-.0145),(.0262,-.0085),(.0278,-.0085),(.0278,-.0145),(.0310,-.0145),(.0310,-.0105),(.0326,-.0105),(.0326,-.0145),(.0350,-.0145),(.0350,-.0015)],.0034,.0058)

    seg=56; C=[]
    for i in range(seg):
        t=6.28318*i/seg; x=-.0285-.0125*math.cos(t)-.0022*math.cos(2*t); y=.0142*math.sin(t)+.0016*math.sin(3*t); C.append(Vector((x,y,.0046)))
    R=[]
    for i in range(seg):
        d=(C[(i+1)%seg]-C[i-1]).normalized(); n=d.cross(Vector((0,0,1))); R.append([bm.verts.new(C[i]+n*(.0025*math.cos(a))+Vector((0,0,.0019*math.sin(a)))) for a in[6.28318*j/12 for j in range(12)]])
    for i in range(seg):
        a,b=R[i],R[(i+1)%seg]
        for j in range(12): bm.faces.new((a[j],b[j],b[(j+1)%12],a[(j+1)%12]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('KEY'); bm.to_mesh(me); bm.free(); me.materials.append(br)
    for f in me.polygons: f.use_smooth=True
    me.set_sharp_from_angle(angle=math.radians(38)); o=_obj('KEY',me,k); b=o.modifiers.new('b','BEVEL'); b.width=.0004; b.segments=2; b.limit_method='ANGLE'; b.angle_limit=math.radians(40)

    sm,nt,p=_mat('KEY_红绳',(.46,.012,.010),.8)
    if nt:
        w=nt.nodes.new('ShaderNodeTexWave'); w.bands_direction='DIAGONAL'; w.inputs['Scale'].default_value=420; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],w.inputs['Vector']); b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.7; b.inputs['Distance'].default_value=.0004; nt.links.new(w.outputs[1],b.inputs['Height']); nt.links.new(b.outputs[0],p.inputs['Normal']); p.inputs['Sheen Weight'].default_value=.3
    def string(pts,rad=.00085):
        c=bpy.data.curves.new('KEY_STRING','CURVE'); c.dimensions='3D'; c.bevel_depth=rad; c.bevel_resolution=3; c.resolution_u=10; s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
        for q,v in zip(s.bezier_points,pts): q.co=v; q.handle_left_type=q.handle_right_type='AUTO'
        c.materials.append(sm); return _obj('KEY_STRING',c,k)
    string([(-.0335,.0030,.0012),(-.0385,.0045,.0085),(-.0440,.0025,.0060),(-.0520,.0040,.0016),(-.0600,.0105,.0010),(-.0670,.0215,-.0016),(-.0600,.0330,-.0018),(-.0470,.0345,.0010),(-.0400,.0270,.0012),(-.0455,.0170,.0024),(-.0515,.0060,.0040),(-.0445,.0010,.0065),(-.0385,-.0010,.0088),(-.0335,.0005,.0012)])
    string([(-.0515,.0025,.0014),(-.0545,.0062,.0046),(-.0510,.0088,.0036),(-.0488,.0050,.0014),(-.0520,.0032,.0048),(-.0550,.0060,.0020)],.0010)
    string([(-.0530,.0050,.0030),(-.0590,-.0020,.0012),(-.0640,-.0110,-.0018),(-.0610,-.0200,-.0018),(-.0520,-.0235,-.0018)]); string([(-.0525,.0040,.0030),(-.0545,-.0060,.0012),(-.0500,-.0150,-.0016),(-.0420,-.0185,-.0016),(-.0350,-.0235,-.0018)])
    return root
