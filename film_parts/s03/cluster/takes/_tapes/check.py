"""render script"""
import bpy,sys,os,time,math
sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib'))); import s02_tapes as TP
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def bvh(o,sh=0.): M=o.matrix_world; me=o.data; return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons],epsilon=0)
def rep(name,items,sup,pins=(),tol=.0006):
    bpy.context.view_layer.update(); T={o:bvh(o) for o in items+sup}; bad=0; box={o:[Vector(map(f,zip(*[(o.matrix_world@Vector(c))[:] for c in o.bound_box]))) for f in(min,max)] for o in T}
    for i,a in enumerate(items):
        for b in items[i+1:]+sup:
            if any(box[a][0][k]>box[b][1][k] or box[b][0][k]>box[a][1][k] for k in range(3)): continue
            ov=T[a].overlap(T[b])
            if ov and pins:
                ov=[q for q in ov if not any(math.hypot(c.x-p[0],c.z-p[1])<.0085 for c in [sum((a.matrix_world@a.data.vertices[i].co for i in a.data.polygons[q[0]].vertices),Vector())/len(a.data.polygons[q[0]].vertices)] for p in pins)]
            if ov:
                bad+=1
                if bad<14: vs=[a.matrix_world@a.data.vertices[a.data.polygons[p].vertices[0]].co for p,_ in ov[:400]]; print('  cut',a.name,a.get('year'),'x',b.name,b.get('year'),len(ov),'faces at',[round(v*1000) for v in sum(vs,Vector())/len(vs)])
    print(name,'objects',len(items),'faces',sum(len(o.data.polygons) for o in items+sup),'collisions',bad)
    return T
t=time.time(); S=TP.shelf(dims=(.90,.20,.62),seed=1); print('shelf',round(time.time()-t,1),'s'); T=rep('shelf',S['items'],S['wood'])
for o in S['items']:
    lo=min((o.matrix_world@v.co).z for v in o.data.vertices); c=[o.matrix_world@v.co for v in o.data.vertices if (o.matrix_world@v.co).z<lo+.0015]; best=min(min((h[3] for k,b in T.items() if k is not o for h in [b.ray_cast(p+Vector((0,0,.0002)),Vector((0,0,-1)),.05)] if h[0]),default=9) for p in c[::max(1,len(c)//12)])
    if best>.0008: print('  floats',o.name,o['kind'],round(best*1000,1))
import collections; print(collections.Counter(o['kind'] for o in S['items']),[ (o['kind'],o['year'],round(o.location.x*1000)) for o in S['items'] if o.location.z<.1][:40])
t=time.time(); W=TP.wall((0,0,0),(0,0,0),.9,.7,1); print('wall',round(time.time()-t,1),'s','pins',len(W['pins']),'prints',len(W['prints']),'notes',len(W['notes'])); print('kinds',collections.Counter(o['kind'] for o in W['items'])); rep('wall',W['items'],W['thread'],[(p[0],p[1]+3*0) for p in W['pins']]); print('pile mm',round(max(W['top'](x/20-.4,z/20-.3) for x in range(17) for z in range(13))*1000,1))
B=TP.pastry_box((0,0,6)); rep('pastry',B['items'],[]); C=TP.pastry_box((0,0,9),open_=0); rep('pastry shut',C['items'],[])
V=bpy.data.objects.new('van',None); bpy.context.scene.collection.objects.link(V); R=TP.tape_rack(V); print('rack',len(R),collections.Counter(o['kind'] for o in R),[(o['kind'],o['year'],round(o.location.x*1000)) for o in R if o.location.z<.1]); rep('rack',R,[])
P=TP.print_wall(V); print('print_wall',len(P),P[0].location,P[0].rotation_euler); rep('print_wall',P,[],[]); TP.photo(3)
