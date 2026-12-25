
import bpy,bmesh,math,random,sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.frame_end=64
def col(n,lo,hi):
    me=bpy.data.meshes.new(n); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector([lo[i]+(v.co[i]+.5)*(hi[i]-lo[i]) for i in range(3)])
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.012,segments=2,affect='EDGES'); bm.to_mesh(me); o=bpy.data.objects.new(n,me); s.collection.objects.link(o)
    m=o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=.006; o.collision.cloth_friction=30; return o
col('crate',(.5,4.44,.0),(1.40,5.06,.322)); col('floor',(-1,3,-.2),(4,7,0.0))

N=.0125
def inside(u,v):
    body=.27+.05*u if u>.1 else .13+.13*(u/.1)
    if u<0 or u>1.06: return False
    if abs(v)<=body: return True

    a=abs(v)-.27;
    if u>.05 and u<.72:
        c=.05+.20*(u-.05)/.67; return abs(a-c*.75)<.075 and a>-.02
    return False
def layer(bm,z,vs):
    for i in range(int(1.06/N)+1):
        for j in range(-int(.6/N),int(.6/N)+1):
            u,v=i*N,j*N
            if inside(u,v): vs[(i,j)]=bm.verts.new((1.02+u,4.76+v*.80,z+min(1,.12+u*2.2)*(.03*math.sin(u*9+z*60)*math.cos(v*11)+.02*math.sin(v*23))))
bm=bmesh.new(); uvL=bm.loops.layers.uv.new('UVMap'); kind=bm.verts.layers.int.new('top'); ku=bm.verts.layers.float.new('cu'); kv=bm.verts.layers.float.new('cv'); A,B={}, {}
layer(bm,.336,A); layer(bm,.350,B)
for D,f in((A,-1),(B,1)):
    for(i,j) in list(D):
        q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        if all(k in D for k in q): bm.faces.new([D[k] for k in (q if f>0 else q[::-1])])
bm.verts.index_update()
for e in [e for e in bm.edges if len(e.link_faces)==1]:
    pass
inv={v:k for k,v in A.items()}
for e in [e for e in bm.edges if len(e.link_faces)==1 and e.verts[0] in inv]:
    a,b=[inv[v] for v in e.verts]
    if a in B and b in B:
        f=e.link_faces[0];
        try: bm.faces.new((e.verts[0],e.verts[1],B[b],B[a]))
        except ValueError: pass
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('coat')
for D,t in((A,0),(B,1)):
    for(i,j),v in D.items(): v[kind]=t; v[ku]=i*N; v[kv]=j*N
for f in bm.faces:
    for l in f.loops: l[uvL].uv=(l.vert[ku],l.vert[kv]+l.vert[kind]*2)
bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('coat',me); s.collection.objects.link(o)
g=o.vertex_groups.new(name='pin'); at=me.attributes['cu'].data
g.add([i for i in range(len(me.vertices)) if at[i].value<.10],1,'ADD')
c=o.modifiers.new('cl','CLOTH'); S=c.settings; S.vertex_group_mass='pin'; S.quality=5; S.mass=.35; S.tension_stiffness=25; S.compression_stiffness=25; S.shear_stiffness=8; S.bending_stiffness=1.2; S.air_damping=2; S.tension_damping=10;S.bending_damping=2
c.collision_settings.use_self_collision=True; c.collision_settings.self_distance_min=.005; c.collision_settings.distance_min=.005; c.collision_settings.collision_quality=3; c.collision_settings.self_friction=10
c.point_cache.frame_end=64
for f in range(1,65): s.frame_set(f)
dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg); m2=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
o.modifiers.clear(); o.vertex_groups.clear(); o.data=m2
co=[v.co for v in m2.vertices]; print('BB',[(round(min(p[k] for p in co),2),round(max(p[k] for p in co),2)) for k in range(3)])

bm=bmesh.new(); bm.from_mesh(m2); kt=bm.verts.layers.int['top']; ku=bm.verts.layers.float['cu']; kv=bm.verts.layers.float['cv']; bm.normal_update()
def patch(test,off):
    fs=[f for f in bm.faces if all(v[kt]==1 for v in f.verts) and test(sum(v[ku] for v in f.verts)/4,sum(v[kv] for v in f.verts)/4)]
    r=bmesh.ops.duplicate(bm,geom=fs);
    for v in [x for x in r['geom'] if isinstance(x,bmesh.types.BMVert)]: v.co+=v.normal*off; v[kt]=2
    return fs
patch(lambda u,v: v>-.012 and u>.02 and abs(v)<.27,.007)
patch(lambda u,v: u<.095 and abs(v)<.16 and abs(v)>.03-.2*u,.017)
patch(lambda u,v: .07<u<.40 and .0<abs(v)-.0<.125*(1-abs((u-.13)/.27)) ,.012)
patch(lambda u,v: .62<u<.69 and .10<abs(v)<.245,.011)
patch(lambda u,v: .20<u<.225 and .10<v<.2,.010)
top=[v for v in bm.verts if v[kt]==1]
btn=[]
for u in(.43,.56,.69,):
    for vv in(.035,):
        b=min(top,key=lambda v:(v[ku]-u)**2+(v[kv]-vv)**2); btn.append((b.co+b.normal*.011,b.normal.copy()))
bm.to_mesh(m2); bm.free()
mo=o.modifiers.new('so','SOLIDIFY'); mo.thickness=.0035; mo.offset=0; mo=o.modifiers.new('su','SUBSURF'); mo.levels=1; mo.render_levels=1
for p in m2.polygons: p.use_smooth=True
M=bpy.data.materials.new('coat_wool'); M.use_nodes=True; nt=M.node_tree; P=nt.nodes['Principled BSDF']; L=nt.links; N_=nt.nodes.new
tc=N_('ShaderNodeTexCoord'); n1=N_('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=900; n1.inputs['Detail'].default_value=3; n2=N_('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=14; n2.inputs['Detail'].default_value=6
w=N_('ShaderNodeTexWave'); w.inputs['Scale'].default_value=130; w.bands_direction='DIAGONAL'; w.inputs['Distortion'].default_value=1.5
for n in(n1,n2): L.new(tc.outputs['Object'],n.inputs['Vector'])
L.new(tc.outputs['UV'],w.inputs['Vector'])
mx=N_('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(.012,.013,.017,1); mx.inputs[7].default_value=(.05,.05,.056,1); ad=N_('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.35; L.new(w.outputs[1],ad.inputs[0])
m3=N_('ShaderNodeMath'); m3.operation='MULTIPLY'; L.new(n1.outputs[0],m3.inputs[0]); L.new(n2.outputs[0],m3.inputs[1]); L.new(m3.outputs[0],ad.inputs[2]); L.new(ad.outputs[0],mx.inputs[0]); L.new(mx.outputs[2],P.inputs['Base Color'])
P.inputs['Roughness'].default_value=.95; P.inputs['Sheen Weight'].default_value=.5; P.inputs['Sheen Roughness'].default_value=.4; P.inputs['Sheen Tint'].default_value=(.6,.65,.75,1); P.inputs['Specular IOR Level'].default_value=.2
bp=N_('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.001; L.new(ad.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],P.inputs['Normal'])
m2.materials.clear(); m2.materials.append(M)
H=bpy.data.materials.new('coat_button'); H.use_nodes=True; H.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.02,.012,.008,1); H.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.25
C=bpy.data.collections.new('COAT'); s.collection.children.link(C); C.objects.link(o); s.collection.objects.unlink(o); o.name='coat_mens_overcoat'
for i,(p,n) in enumerate(btn):
    me=bpy.data.meshes.new('btn'); b=bmesh.new(); bmesh.ops.create_cone(b,cap_ends=True,segments=24,radius1=.0125,radius2=.0118,depth=.004); bmesh.ops.bevel(b,geom=[e for e in b.edges if e.calc_face_angle(0)>1],offset=.001,segments=2,affect='EDGES'); b.to_mesh(me); b.free(); me.materials.append(H)
    q=bpy.data.objects.new(f'btn{i}',me); q.location=p; q.rotation_euler=n.to_track_quat('Z','Y').to_euler(); C.objects.link(q)
for n in('crate','floor'): bpy.data.objects.remove(bpy.data.objects[n])
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
print('DONE',len(m2.vertices))
