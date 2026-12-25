
import bpy,sys,os
R='/home/user/vrcg' if os.path.isdir('/home/user/vrcg/cluster') else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,R+'/cluster/lib'); import hero
bpy.ops.wm.read_factory_settings(use_empty=True)
h=hero.add('hearse',at=(0,0,0));
try: bpy.ops.file.pack_all()
except Exception as e: print(e)
bpy.ops.wm.save_as_mainfile(filepath=R+'/cluster/sets/props_2004.blend',compress=True)
if hasattr(hero,'done'): hero.done()
bpy.ops.wm.save_as_mainfile(filepath=R+'/cluster/sets/props_2004.blend',compress=True)
import numpy as np
bpy.context.view_layer.update()
for n,o in sorted(h.items()):
    x=o.type=='MESH' and len(o.data.polygons); b=[o.matrix_world@__import__('mathutils').Vector(c) for c in o.bound_box]
    print('PART',n,o.type,o.parent.name if o.parent else '-',x,[round(min(q[i] for q in b),2) for i in range(3)],[round(max(q[i] for q in b),2) for i in range(3)],[m.name for m in o.data.materials][:4] if x else '', 'HIDE' if o.hide_render else '')
print('ROOT',{k:v for k,v in h['HEARSE_ROOT'].items() if not k.startswith('hero_rest')})
