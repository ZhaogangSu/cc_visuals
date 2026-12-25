"""render script"""
import bpy,sys,os,collections; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib'))); import s02_tapes as TP
from mathutils import Vector; from mathutils.bvhtree import BVHTree
O=bpy.data.objects; van=O['内皮']
while van.parent: van=van.parent
best=[]; arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for sd in range(1,2 if arg else 70):
    I=TP.tape_rack(van,seed=sd); lo=[o for o in I if o.location.z<.03]; k=collections.Counter(o['kind'] for o in lo if abs(o.rotation_euler[1])<9); mx=max(o.location.x for o in lo); v=[o for o in lo if o['kind']=='vhs']; ln=sum(abs(o.rotation_euler[1])>.05 for o in lo); hd=sum(o['kind']=='hdd' for o in lo)
    best.append((len(v)+min(ln,3)*.8+min(hd,4)*1.0+2*len(k)+(3 if mx>.29 else 0)+(2 if max(o['year'] for o in lo)>=2025 else 0),sd,dict(k),round(mx,2),ln)); r=I[0].parent; [bpy.data.objects.remove(o) for o in list(r.children_recursive)+[r]]
best.sort(reverse=True,key=lambda t:t[0]); print(*best[:6],sep='\n'); sd=int(arg[0]) if arg else best[0][1]
T=TP.tape_rack(van,seed=sd); P=TP.print_wall(van); Q=TP.rear_wall(van); bpy.context.view_layer.update(); mine=[o for o in O if o.type=='MESH' and o.users_collection and o.users_collection[0].name=='S02_TAPES']; oth=[o for o in O if o.type=='MESH' and o not in mine and not o.hide_render and len(o.data.polygons)<200000]
def bv(o): M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def bb(o): c=[o.matrix_world@Vector(q) for q in o.bound_box]; return [min(p[i] for p in c) for i in range(3)],[max(p[i] for p in c) for i in range(3)]
A=[(o,bb(o),bv(o)) for o in mine]; allb=[min(a[1][0][i] for a in A) for i in range(3)],[max(a[1][1][i] for a in A) for i in range(3)]; H=collections.defaultdict(collections.Counter)
for o in oth:
    b=bb(o)
    if any(b[0][i]>allb[1][i] or b[1][i]<allb[0][i] for i in range(3)): continue
    t=None
    for q,c,s in A:
        if any(b[0][i]>c[1][i] or b[1][i]<c[0][i] for i in range(3)): continue
        t=t or bv(o); n=len(t.overlap(s))
        if n: H[o.name][q.name.split('.')[0]]+=1
for k,v in H.items(): print('van',k,dict(v))
print('prints',len(P),'rear',len(Q),'rack',len(T),'faces',sum(len(o.data.polygons) for o in mine)); print([tuple(round(x,3) for x in (*o.location,*o.rotation_euler)) for o in P[-3:]])
