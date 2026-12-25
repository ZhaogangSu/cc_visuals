import bpy
from mathutils import Vector
S=bpy.context.scene;o=bpy.data.objects['那捆钱'];cam=S.camera
for f in(1,35,69,103,120,128,137,145):
    S.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();C=cam.matrix_world.translation;R=[]
    for b in list(o.bound_box):
        t=o.matrix_world@(Vector(b)*.8);s=C.copy();d=(t-C).normalized();n='见'
        for _ in range(8):
            h=S.ray_cast(dg,s,d,distance=max(0,(t-s).length-.002))
            if not h[0] or h[4]==o:break
            if any(k in h[4].name for k in('HAZE','热气','冷气')):s=h[1]+d*.002;continue
            n=h[4].name;break
        R.append(n)
    print('@',f,[round(x,2) for x in o.matrix_world.translation],R)
