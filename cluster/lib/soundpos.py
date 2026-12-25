"""把 3D 里物体相对镜头的位置写给 tracks.py 用（声音跟着画面走）。
  blender -b --factory-startup cluster/sets/X.blend --python-exit-code 1 -P cluster/takes/05-03/take.py -P cluster/lib/soundpos.py -- 05-03 Hearse Door.L "Cup*"
写 cluster/audio/pos/05-03.json：{"Hearse":[[秒,右米,前米],…]}，tracks.json 里写 "follow":"05-03:Hearse"。不写物体名就列出会动的物体。"""
import bpy,sys,os,json,fnmatch
from mathutils import Vector
C=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));a=sys.argv[sys.argv.index('--')+1:];s=bpy.context.scene;N=json.load(open(f'{C}/takes/{a[0]}/take.json',encoding='utf-8'))['frames']
O=[o for o in s.objects if any(fnmatch.fnmatch(o.name,p) for p in a[1:])]
if not a[1:]:
    P={};s.frame_set(1);P={o.name:o.matrix_world.translation.copy() for o in s.objects};mv=set()
    for f in(N//4,N//2,N*3//4,N):s.frame_set(max(1,f));mv|={o.name for o in s.objects if (o.matrix_world.translation-P[o.name]).length>.05}
    print('会动的物体：',', '.join(sorted(mv)[:200]));sys.exit(0)
if not O:sys.exit('没有匹配的物体')
R={o.name:[] for o in O}
for f in list(range(1,N,5))+[N]:
    s.frame_set(f);d=bpy.context.evaluated_depsgraph_get();m=s.camera.evaluated_get(d).matrix_world.inverted()
    for o in O:
        e=o.evaluated_get(d);c=sum((Vector(b) for b in e.bound_box),Vector())/8 if e.type=='MESH' else Vector();v=m@(e.matrix_world@c);R[o.name].append([round((f-1)/30,3),round(v.x,2),round(-v.z,2)])
p=f'{C}/audio/pos/{a[0]}.json';os.makedirs(os.path.dirname(p),exist_ok=True);old=json.load(open(p,encoding='utf-8')) if os.path.exists(p) else {};old.update(R);json.dump(old,open(p,'w',encoding='utf-8'),ensure_ascii=False);print('wrote',p,list(R))
