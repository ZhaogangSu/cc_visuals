"""render script"""
import bpy,sys,itertools
from mathutils.bvhtree import BVHTree
import numpy as np
f=sys.argv[sys.argv.index('--')+1];D=bpy.data;SC=bpy.context.scene;OLD=('作业_98','作业_底下一张','杂志页','房租单')
with D.libraries.load(f) as(a,b):b.collections=['papers']
c=b.collections[0];SC.collection.children.link(c);A=list(c.objects)
def bv(o,dg):
    e=o.evaluated_get(dg);m=e.to_mesh();v=[o.matrix_world@x.co for x in m.vertices];p=[tuple(q.vertices) for q in m.polygons if m.materials[q.material_index] is None or not m.materials[q.material_index].name.startswith('订书钉')];z=min(x.z for x in v);e.to_mesh_clear();return BVHTree.FromPolygons(v,p),z,v
for w in(0,1,-1):
    for o in A:o.data.shape_keys.key_blocks['风'].value=w
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();B={o.name:bv(o,dg) for o in A}
    print('风',w,'最低mm',{n[6:]:round(b[1]*1000,2) for n,b in B.items()},'互穿',{(a[6:],b[6:]):len(r) for a,b in itertools.combinations(B,2) if(r:=B[a][0].overlap(B[b][0]))} or '无')
    if w==0 and len(D.objects)>30:
        for o in SC.objects:
            if o.type=='MESH' and o not in A and not o.name.startswith(OLD) and not o.hide_render and o.visible_get():
                mw=o.matrix_world;bb=[mw@__import__('mathutils').Vector(x) for x in o.bound_box];lo=[min(q[i] for q in bb) for i in range(3)];hi=[max(q[i] for q in bb) for i in range(3)]
                if hi[0]<.6 or lo[0]>1.42 or hi[1]<.2 or lo[1]>.6 or lo[2]>.12 or hi[2]<-.001 or len(o.data.polygons)>400000:continue
                t=bv(o,dg)[0]
                for n,b in B.items():
                    if r:=t.overlap(b[0]):print('  碰到现场的',o.name,n,len(r),'纸在此处高mm',round(np.mean([b[2][D.objects[n].data.polygons[k[1]].vertices[0]].z for k in r[:50] if k[1]<len(D.objects[n].data.polygons)])*1000,1))
