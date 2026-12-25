import bpy,time
from mathutils import Vector
S=bpy.context.scene;D=bpy.data;t=time.time();dg=bpy.context.evaluated_depsgraph_get();print('求值',round(time.time()-t,1))
from collections import Counter
c=Counter(o.data.name for o in D.objects if o.type=='MESH' and o.data.name.startswith('菜筐_'));print(c)
print('还用旧网格的',Counter(o.data.name for o in D.objects if o.type=='MESH' and any(o.data.name.startswith(k) for k in('钱捆','散张','大白菜','Cube.002','碎叶')) and not o.hide_render))
print('不重复的面',sum(len(D.meshes[k].polygons) for k in c),'实例面',sum(len(D.meshes[k].polygons)*v for k,v in c.items()))
for o in D.objects:
    if o.name.startswith(('搭着','落着','地上的草')) or '切半' in getattr(o.data,'name',''):
        b=[o.matrix_world@Vector(q) for q in o.bound_box];print(o.name,o.data.name,[round(min(q[i] for q in b),2) for i in range(3)],[round(max(q[i] for q in b),2) for i in range(3)],o.parent and o.parent.name)
