import bpy,glob,os,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;x=0
for i,p in enumerate(sorted(glob.glob('/root/w/ext/crates/dl/*/m.glb'))):
    b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=p);n=[o for o in bpy.data.objects if o not in b]
    ms=[o for o in n if o.type=='MESH'];bpy.context.view_layer.update()
    P=[o.matrix_world@Vector(c) for o in ms for c in o.bound_box];a=Vector([min(q[k] for q in P) for k in range(3)]);c=Vector([max(q[k] for q in P) for k in range(3)])
    s=1/max(c-a);print(os.path.basename(os.path.dirname(p)),'F',sum(len(o.data.polygons) for o in ms),'size',(c-a)[:],[(im.name,im.size[:]) for o in ms for m in o.data.materials if m and m.node_tree for q in m.node_tree.nodes if q.type=='TEX_IMAGE' for im in [q.image]][:4])
    e=bpy.data.objects.new('r',None);S.collection.objects.link(e)
    for o in n:
        if o.parent is None:o.parent=e
    e.scale=(s,)*3;e.location=Vector(((i%4)*1.15,-(i//4)*1.15,0))-s*(a+(c-a)/2)
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.35,.35,1)
l=bpy.data.lights.new('s','SUN');l.energy=3;l.angle=.1;o=bpy.data.objects.new('s',l);o.rotation_euler=(.7,.5,0);S.collection.objects.link(o)
c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);S.collection.objects.link(o);S.camera=o;o.location=(1.7,-4.2,6);o.rotation_euler=(Vector((1.7,-.6,0))-o.location).to_track_quat('-Z','Y').to_euler();c.lens=50
