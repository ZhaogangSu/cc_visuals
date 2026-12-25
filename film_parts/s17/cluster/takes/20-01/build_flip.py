"""render script"""
import bpy,bmesh,math,sys,os
from mathutils import Vector,Matrix,Euler
HERE=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,HERE+'../../lib')
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene
import text3d as T
C_=D.collections.new('FLIP'); S.collection.children.link(C_)
link=C_.objects.link
def mesh(name,bm,mat=None,smooth=False):
    me=D.meshes.new(name); bm.to_mesh(me); bm.free(); o=D.objects.new(name,me); link(o)
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return o
def box(name,lo,hi,mat,bev=.004,seg=2,parent=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector([lo[i]+(v.co[i]+.5)*(hi[i]-lo[i]) for i in range(3)])
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=seg,affect='EDGES')
    o=mesh(name,bm,mat,True); o.parent=parent; return o
def pbr(name,col,rough=.5,metal=0,coat=0,emit=0):
    m=D.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value=(*col,1); p['Roughness'].default_value=rough; p['Metallic'].default_value=metal; p['Coat Weight'].default_value=coat
    if emit: p['Emission Color'].default_value=(*col,1); p['Emission Strength'].default_value=emit
    return m
def linear(o):
    for fc in T._fc(o):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
def constant(o):
    for fc in T._fc(o):
        for k in fc.keyframe_points: k.interpolation='CONSTANT'
def empty(n,loc,parent=None):
    o=D.objects.new(n,None); link(o); o.location=loc; o.parent=parent; return o

ph=empty('FLIP',(0,0,0))
def rbox(name,lo,hi,mat,rad,bev,parent):
    """render script"""
    bm=bmesh.new(); V=[]
    for cx,cy,a0 in((hi[0]-rad,hi[1]-rad,0),(lo[0]+rad,hi[1]-rad,90),(lo[0]+rad,lo[1]+rad,180),(hi[0]-rad,lo[1]+rad,270)):
        for k in range(9): a=math.radians(a0+k*90/8); V.append(bm.verts.new((cx+rad*math.cos(a),cy+rad*math.sin(a),lo[2])))
    f=bm.faces.new(V); e=bmesh.ops.extrude_face_region(bm,geom=[f]); top=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)]
    for v in top: v.co.z=hi[2]
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bev: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>1.2],offset=bev,segments=3,affect='EDGES')
    o=mesh(name,bm,mat,True); o.parent=parent
    m=o.modifiers.new('wn','WEIGHTED_NORMAL'); return o
dark=pbr('ph_shell',(.020,.022,.028),.32,.35,.4); trim=pbr('ph_trim',(.42,.44,.47),.28,1); keyc=pbr('ph_keys',(.045,.05,.06),.35,0,.3); glyph=pbr('ph_glyph',(.55,.80,1.0),.4,0,0,1.6); red=pbr('ph_red',(.9,.05,.03),.4,0,0,.8); green=pbr('ph_green',(.05,.8,.15),.4,0,0,.8); glass=pbr('ph_glass',(.004,.005,.006),.12,0,1)
rbox('ph_base',(-.0245,-.0475,.001),(.0245,.0475,.0125),dark,.009,.0022,ph); rbox('ph_edge',(-.0248,-.0478,.0060),(.0248,.0478,.0072),trim,.009,0,ph)
rbox('ph_pad',(-.0215,-.044,.0122),(.0215,.030,.0129),pbr('ph_pad',(.03,.033,.04),.45,.5),.006,0,ph)
def txt(s,loc,size,mat,parent):
    c=D.curves.new('ph_t','FONT'); c.body=s; c.font=T.font('NotoSansSC-Bold.otf'); c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.00004; c.materials.append(mat); o=D.objects.new('ph_t',c); link(o); o.parent=parent; o.location=loc; return o
for r_ in range(4):
    for c_ in range(3):
        x=(c_-1)*.0138; y=-.0095-r_*.0092; box('ph_key',(x-.0062,y-.0038,.0126),(x+.0062,y+.0038,.0140),keyc,.0006,2,ph); txt('123456789*0#'[r_*3+c_],(x,y,.01405),.0056,glyph,ph)
for x,m in((-.0148,green),(.0148,red)): box('ph_key',(x-.0055,.0012,.0126),(x+.0055,.0082,.0140),keyc,.0006,2,ph); box('ph_mark',(x-.0024,.0041,.0139),(x+.0024,.0053,.01412),m,0,1,ph)
for x in(-.0148,.0148): box('ph_key',(x-.0055,.0125,.0126),(x+.0055,.0195,.0140),keyc,.0006,2,ph)
for rad,z,m in((.0088,.0133,trim),(.0048,.0139,keyc)):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=rad,radius2=rad-.0004,depth=.0017,matrix=Matrix.Translation((0,.0105,z))); mesh('ph_nav',bm,m).parent=ph
hinge=empty('FLIP_HINGE',(0,.0465,.0118),ph); hinge.rotation_euler=(math.radians(52),0,0)
bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=28,radius1=.0060,radius2=.0060,depth=.036,matrix=Euler((0,math.pi/2,0)).to_matrix().to_4x4()); mesh('ph_barrel',bm,dark,True).parent=hinge
rbox('ph_lid',(-.0245,.002,-.0085),(.0245,.0895,.0002),dark,.009,.0022,hinge); rbox('ph_ledge',(-.0248,.0017,-.0050),(.0248,.0898,-.0038),trim,.009,0,hinge)
rbox('ph_window',(-.0218,.010,.0),(.0218,.0862,.0007),glass,.005,0,hinge); box('ph_ear',(-.0062,.0795,.0006),(.0062,.0809,.0010),trim,.0001,1,hinge)

ph['screen']=0; ph['lit']=1.0; ph.id_properties_ui('screen').update(min=-1,max=9); ph.id_properties_ui('lit').update(min=0,max=1)
def drive(own,path,expr,**v):
    d=own.driver_add(path).driver; d.type='SCRIPTED'
    for k,prop in v.items(): q=d.variables.new(); q.name=k; q.targets[0].id=ph; q.targets[0].data_path=f'["{prop}"]'
    d.expression=expr
for i in range(10):
    bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); f=bm.faces.new([bm.verts.new(p) for p in((-.0197,.0175,.00085),(.0197,.0175,.00085),(.0197,.0693,.00085),(-.0197,.0693,.00085))])
    for l,u in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=u
    m=pbr(f'FLIP_screen{i}',(.004,.005,.007),.16,0,.3); nt=m.node_tree; b=nt.nodes['Principled BSDF']; im=nt.nodes.new('ShaderNodeTexImage'); im.image=D.images.load(HERE+f'tex/s{i}.png'); im.image.name=f'FLIP_s{i}'; im.extension='EXTEND'; nt.links.new(im.outputs[0],b.inputs['Emission Color']); drive(b.inputs['Emission Strength'],'default_value','lit*1.4',lit='lit')
    o=mesh(f'FLIP_SCREEN_{i}',bm,m); o.parent=hinge; drive(o,'hide_render',f'scr!={i}',scr='screen'); drive(o,'hide_viewport',f'scr!={i}',scr='screen')
drive(glyph.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value','lit*1.1',lit='lit')

def worn(m,base,under,rub):
    nt=m.node_tree; N=nt.nodes.new; L=nt.links.new; P=nt.nodes['Principled BSDF']
    tc=N('ShaderNodeTexCoord'); bv=N('ShaderNodeBevel'); bv.samples=8; bv.inputs['Radius'].default_value=.0011; ge=N('ShaderNodeNewGeometry'); dt=N('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; L(bv.outputs[0],dt.inputs[0]); L(ge.outputs['Normal'],dt.inputs[1])
    def nz(sc,det,st=None,rot=0):
        n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det
        if st: mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=st; mp.inputs['Rotation'].default_value=(0,0,rot); L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],n.inputs['Vector'])
        else: L(tc.outputs['Object'],n.inputs['Vector'])
        return n.outputs[0]
    def rg(x,a,b,c=0,d=1):
        q=N('ShaderNodeMapRange')
        L(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mu(a,b,op='MULTIPLY'):
        q=N('ShaderNodeMath'); q.operation=op; q.use_clamp=True
        for i,v in enumerate((a,b)):
            if hasattr(v,'links'): L(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    edge=mu(rg(dt.outputs['Value'],.992,.93),rg(nz(170,6),.44,.60)); s1=rg(nz(60,2,(1,46,1),.5),.665,.69,0,1); s2=rg(nz(75,2,(38,1,1),-.35),.68,.70,0,1); hair=mu(s1,s2,'MAXIMUM'); grease=nz(38,5)
    wear_=mu(mu(edge,rub),mu(hair,.35),'MAXIMUM'); mx=N('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(*base,1); mx.inputs[7].default_value=(*under,1); L(wear_,mx.inputs[0]); L(mx.outputs[2],P.inputs['Base Color'])
    L(mu(rg(grease,.35,.68,.24,.50),mu(wear_,.25),'ADD'),P.inputs['Roughness']); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.00015; bp.invert=True; L(hair,bp.inputs['Height']); L(bp.outputs[0],P.inputs['Normal'])
worn(dark,(.016,.018,.024),(.20,.20,.21),1.0); worn(keyc,(.035,.038,.045),(.12,.12,.125),.7); worn(trim,(.40,.41,.43),(.16,.14,.11),.8)
for m in D.materials:
    if not m.name.startswith('FLIP'): m.name='FLIP_'+m.name
    nt=m.node_tree
    if nt and not nt.nodes.get('LOOK'): nt.nodes.new('NodeFrame').name='LOOK'
for o in list(C_.objects):
    if not o.name.startswith('FLIP'): o.name='FLIP_'+o.name
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True); print('FLIP ok',len(C_.objects),[m.name for m in D.materials])
