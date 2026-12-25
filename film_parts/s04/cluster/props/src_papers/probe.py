import bpy,numpy as np
from mathutils import Vector
P={'作业_98','作业_底下一张','杂志页','房租单'}
dg=bpy.context.evaluated_depsgraph_get();sc=bpy.context.scene
xs=np.arange(.60,1.42,.004);ys=np.arange(.20,.66,.004);H=np.zeros((len(ys),len(xs)),'f4');T=np.zeros_like(H);from collections import Counter;C=Counter();U=Counter();B=Counter()
for o in P:
    b=bpy.data.objects.get(o);print(o,b and b.name,b and tuple(round(v,4) for v in b.matrix_world.translation),b and [round(v,3) for v in b.dimensions])
for j,y in enumerate(ys):
    for i,x in enumerate(xs):
        z=.5;hits=[]
        for k in range(24):
            r=sc.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)))
            if not r[0]:break
            hits.append((r[1].z,r[4].name));z=r[1].z-2e-5
            if z<-.02:break
        n=[h for h in hits if not any(h[1].startswith(p) for p in P)];pp=[h for h in hits if any(h[1].startswith(p) for p in P)]
        if n:
            H[j,i]=n[0][0]
            for h in {h[1] for h in n if h[0]>.0005}:C[h]+=1
            if pp:
                U[pp[0][1]+' 上面有 '+n[0][1] if n[0][0]>pp[0][0] else pp[0][1]+' 最上']+=1
print(C.most_common(60));print(U.most_common(60))
np.savez('/tmp/claude-0/s/922453322876/scratchpad/props_papers/probe.npz',H=H,xs=xs,ys=ys)
for l in(o for o in bpy.data.objects if o.type=='LIGHT'):print(l.name,l.data.type,[round(v,2) for v in l.location],round(l.data.energy,2),l.hide_render)
print('====小件')
for o in bpy.data.objects:
    if o.type=='MESH' and not o.hide_render:
        bb=[o.matrix_world@Vector(x) for x in o.bound_box];lo=[min(q[i] for q in bb) for i in range(3)];hi=[max(q[i] for q in bb) for i in range(3)]
        if hi[0]>.6 and lo[0]<1.42 and hi[1]>.2 and lo[1]<.56 and lo[2]<.06 and hi[0]-lo[0]<.5 and not o.name.startswith('药片'):print(o.name,[round(v,3) for v in(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2])])
