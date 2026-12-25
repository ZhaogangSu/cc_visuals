

import bpy,bmesh,sys,os,math
from mathutils import Vector
coat,dl,out=sys.argv[-3:]
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
with bpy.data.libraries.load(coat,link=False) as (a,b): b.collections=['COAT']
C=bpy.data.collections['COAT']; s.collection.children.link(C); o=C.objects['coat_mens_overcoat']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); kt=bm.verts.layers.int['top']; uv=bm.loops.layers.uv['UVMap']
rim=[e for e in bm.edges if e.is_boundary]+[e for e in bm.edges if len(e.link_faces)==2 and e.verts[0][kt]==e.verts[1][kt]!=2 and any(len({v[kt] for v in f.verts})>1 for f in e.link_faces)]
nb={}
for e in rim:
    a,b=e.verts; nb.setdefault(a,[]).append(b); nb.setdefault(b,[]).append(a)
for it in range(14):
    new={v:v.co.lerp(sum((n.co for n in ns),Vector())/len(ns),.5) for v,ns in nb.items()}
    for v,c in new.items(): v.co=c
inner=[v for v in bm.verts if v not in nb]
for it in range(2): bmesh.ops.smooth_vert(bm,verts=inner,factor=.35,use_axis_x=True,use_axis_y=True,use_axis_z=True)
for f in bm.faces:
    for l in f.loops: l[uv].uv=(l[uv].uv[0]/.272,l[uv].uv[1]/.272)
bm.to_mesh(me); bm.free()
def img(p,nc=False,jpg=None):
    i=bpy.data.images.load(p);
    if jpg:
        q=os.path.join(dl,jpg); st=s.render.image_settings; st.media_type='IMAGE'; st.file_format='JPEG'; st.quality=88; st.color_mode='RGB'; s.view_settings.view_transform='Raw'; i.colorspace_settings.name='Non-Color'; i.save_render(q,scene=s); bpy.data.images.remove(i); i=bpy.data.images.load(q)
    i.colorspace_settings.name='Non-Color' if nc else 'sRGB'; return i
M=bpy.data.materials.new('coat_herringbone'); M.use_nodes=True; nt=M.node_tree; P=nt.nodes['Principled BSDF']; L=nt.links.new
def tex(i): n=nt.nodes.new('ShaderNodeTexImage'); n.image=i; return n
h=os.path.join(dl,'poly_wool_herringbone','poly_wool_herringbone_%s_2k.jpg'); d=tex(img(h%'diff')); r=tex(img(h%'rough',True)); n=tex(img(h%'nor_gl',True))
g=nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value=2.1; mu=nt.nodes.new('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=1; mu.inputs[7].default_value=(.42,.45,.52,1)
L(d.outputs[0],g.inputs[0]); L(g.outputs[0],mu.inputs[6]); L(mu.outputs[2],P.inputs['Base Color']); L(r.outputs[0],P.inputs['Roughness']); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value=1.6; L(n.outputs[0],nm.inputs[1]); L(nm.outputs[0],P.inputs['Normal']); P.inputs['Sheen Weight'].default_value=.22; P.inputs['Sheen Roughness'].default_value=.45; P.inputs['Specular IOR Level'].default_value=.25
me.materials.clear(); me.materials.append(M)
cb=os.path.join(dl,'crate','wooden_crate_02_4k.blend')
with bpy.data.libraries.load(cb,link=False) as (a,b): b.objects=[x for x in a.objects]
K=bpy.data.collections.new('CRATE'); s.collection.children.link(K); root=bpy.data.objects.new('CRATE_ROOT',None); K.objects.link(root)
for q in b.objects:
    if q.type=='MESH':
        K.objects.link(q); q.parent=root if not q.parent else q.parent; bpy.context.view_layer.update(); P_=[q.matrix_world@Vector(c) for c in q.bound_box]; print('CR',q.name,[round(min(p[k] for p in P_),3) for k in range(3)],[round(max(p[k] for p in P_),3) for k in range(3)])
t=os.path.join(dl,'crate','textures','wooden_crate_02_%s_4k.%s')
for m in {m for q in K.objects if q.type=='MESH' for m in q.data.materials}:
    for nd in list(m.node_tree.nodes):
        if nd.type!='TEX_IMAGE' or not nd.image: continue
        k=nd.image.name; print('IM',k)
        if 'diff' in k: nd.image=img(t%('diff','jpg'))
        elif 'nor' in k: nd.image=img(t%('nor_gl','exr'),True,'n.jpg')
        elif 'rough' in k: nd.image=img(t%('rough','exr'),True,'r.jpg')
        else:
            for l in list(nd.outputs[0].links): m.node_tree.links.remove(l)
            m.node_tree.nodes.remove(nd)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
