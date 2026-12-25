
import bpy,numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
SKIPN=('LOOK_HAZE','dt_尘','ext_','冷凝','BUBB','气泡','FLUTE_dew','BUCKET_dew','BOTTLE_dew','CH_u_','绒簇','WINE','杯里香槟','薯条渣','坠','珠','CORKBITS')
class Tree:
    def __init__(s,objs):
        dg=bpy.context.evaluated_depsgraph_get();P=[];F=[];s.names=[];s.start=[];n=0;nf=0
        for o in objs:
            if o.type not in('MESH','CURVE'):continue
            e=o.evaluated_get(dg)
            try:me=e.to_mesh()
            except Exception:continue
            if me is None or not len(me.polygons):continue
            me.calc_loop_triangles();k=len(me.vertices);a=np.empty(k*3);me.vertices.foreach_get('co',a);M=np.array(e.matrix_world);a=a.reshape(-1,3)@M[:3,:3].T+M[:3,3];t=np.empty(len(me.loop_triangles)*3,dtype=np.int64);me.loop_triangles.foreach_get('vertices',t)
            P.append(a);F.append(t.reshape(-1,3)+n);s.names.append(o.name);s.start.append(nf);n+=k;nf+=len(t)//3;e.to_mesh_clear()
        s.start=np.array(s.start);s.b=BVHTree.FromPolygons(np.concatenate(P).tolist(),np.concatenate(F).tolist(),all_triangles=True) if P else None
    def cast(s,p,d,far=30):
        if not s.b:return None
        h=s.b.ray_cast(p,d,far)
        return None if h[0] is None else (h[3],s.names[int(np.searchsorted(s.start,h[2],'right'))-1],h[1])
def around(lo=(-4.7,-3.7,-1),hi=(2.3,1.9,1.9),skip=()):
    out=[]
    for o in bpy.context.view_layer.objects:
        if o.type not in('MESH','CURVE') or o.hide_render or o.name in skip or o.name.startswith(SKIPN) or not o.visible_get():continue
        q=[o.matrix_world@V(c) for c in o.bound_box]
        if all(min(v[i] for v in q)<hi[i] and max(v[i] for v in q)>lo[i] for i in range(3)):out.append(o)
    return out
