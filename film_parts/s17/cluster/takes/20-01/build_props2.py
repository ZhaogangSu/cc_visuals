

import bpy,sys,os
R='/home/user/vrcg'; sys.path.insert(0,R+'/cluster/lib'); import hero
for o in list(bpy.data.collections['COAT'].objects): bpy.data.objects.remove(o)
bpy.data.collections.remove(bpy.data.collections['COAT']); bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
c=hero.add('casket',at=(-1.55,6.3,.66),rotz=180)
bpy.context.view_layer.update()
from mathutils import Vector
for n in('CASKET_KEYHOLE','LID_HEAD_HINGE','LID_FOOT_HINGE','NAMEPLATE','TAG_FUNERAL_HOME','CASKET_ROOT'):
    if n in c: o=c[n]; q=[o.matrix_world@Vector(b) for b in o.bound_box] if o.type=='MESH' else [o.matrix_world.translation]; print('AT',n,[round(sum(v[i] for v in q)/len(q),3) for i in range(3)])
print('COL',[x.name for x in bpy.data.collections])
hero.done()
