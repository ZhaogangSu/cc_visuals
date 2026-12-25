"""render script"""
import bpy,sys
src,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True); sys.path[:0]=[src,'/home/user/vrcg/cluster/lib']
import wool_coat as WC
r=WC.make(pose='cart',loc=(0,0,0),fuzz=.7,hair=False,wet=1.,stand=False)
c=bpy.data.collections.new('COAT19'); bpy.context.scene.collection.children.link(c)
for o in [r]+list(r.children_recursive):
    for q in list(o.users_collection): q.objects.unlink(o)
    c.objects.link(o)
for m in bpy.data.materials:
    nt=m.node_tree
    if nt and not nt.nodes.get('LOOK'): nt.nodes.new('NodeFrame').name='LOOK'
print('COAT19',[(o.name,o.type,len(o.data.polygons) if o.type=='MESH' else '') for o in r.children_recursive]); print([m.name for m in bpy.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
