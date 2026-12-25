"""render script"""
import bpy,os
S=os.path.dirname(os.path.abspath(__file__));D=bpy.data
for o in list(D.objects):D.objects.remove(o)
with D.libraries.load(os.path.join(S,'../hero/roses.blend')) as (a,b):b.collections=['HERO_rose_single','HERO_petals']
for c in b.collections:bpy.context.scene.collection.children.link(c)
bpy.context.view_layer.update()
for o in sorted((o for c in b.collections for o in c.all_objects),key=lambda o:o.name):print('@@',o.name,o.type,o.parent and o.parent.name,[round(v,3) for v in o.dimensions],len(o.data.polygons) if o.type=='MESH' else '',[m.name for m in o.data.materials] if o.type=='MESH' else '')
bpy.ops.outliner.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
p=os.path.join(S,'roses21.blend');bpy.ops.wm.save_as_mainfile(filepath=p,compress=True,copy=True);print('@@ %.1f MB'%(os.path.getsize(p)/1e6))
