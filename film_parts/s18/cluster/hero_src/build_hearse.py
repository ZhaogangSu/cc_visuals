"""render script"""
import bpy,os,sys,time,traceback,math
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import numpy as np,hearse_spec as SP
from mathutils import Matrix,Vector
sys.stdout.reconfigure(line_buffering=True)
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];OUT=next((os.path.abspath(x) for x in a if x.endswith('.blend')),None)
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
for c in list(bpy.data.collections):bpy.data.collections.remove(c)
import hearse_body,hearse_front,hearse_rear,hearse_glass,hearse_wheels,hearse_paint
PARTS=(('车身',hearse_body),('车头',hearse_front),('车尾',hearse_rear),('玻璃',hearse_glass),('车轮',hearse_wheels))
def tris(c):return sum(len(p.vertices)-2 for o in c.all_objects if o.type=='MESH' for p in o.data.polygons)
def assemble(name,lod):
    col=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(col);hearse_body.rig(col);bad=[]
    for n,m in PARTS:
        t=time.time();k=tris(col)
        try:m.build(col,lod=lod)
        except Exception:traceback.print_exc();bad.append(n)
        print(f'{name} {n}: {tris(col)-k} 三角，{time.time()-t:.0f} 秒')
    bpy.context.view_layer.update();r=bpy.data.objects[SP.ROOT]
    for f in(lambda:hearse_paint.finish(col),lambda:hearse_paint.link_ctrl(r)):
        try:f()
        except Exception:traceback.print_exc();bad.append('材质收尾')

    s=set(col.all_objects)
    for o in list(bpy.data.objects):
        if o not in s and not o.name.endswith('_LOD') and (o.parent in s or any(q in s for q in o.children)):print('  集合外的物体收进来：',o.name);[c.objects.unlink(o) for c in o.users_collection];col.objects.link(o)
    r['tint']=.18
    top=[o.name for o in col.all_objects if o.parent is None]
    if top!=[SP.ROOT]:
        print('  没挂在根下的：',top)
        for n in top:
            if n!=SP.ROOT:o=bpy.data.objects[n];o.parent=bpy.data.objects[SP.BODY];o.matrix_parent_inverse=o.parent.matrix_world.inverted()
    miss=[n for n in SP.PIVOTS if n not in bpy.data.objects]
    if miss:bad.append('缺部件 '+str(miss))
    print(f'{name} 合计 {tris(col)} 三角，{len(col.all_objects)} 个物体','坏：'+str(bad) if bad else '');return col,bad
BAD=[]
if '高' not in a:
    c,b=assemble('HERO_hearse_LOD',True);BAD+=b
    for o in [q for q in bpy.data.objects if q.name not in c.all_objects]:print('  清掉散件',o.name);bpy.data.objects.remove(o)
    for o in list(c.all_objects):
        if not o.name.endswith('_LOD'):o.name=o.name+'_LOD'
    c.hide_render=True;c.hide_viewport=False
C,b=assemble('HERO_hearse',False);BAD+=b
dup=[o.name for o in C.all_objects if o.name[-4:-3]=='.' and o.name[-3:].isdigit()]
for n in dup:
    b=n[:-4];q=bpy.data.objects.get(b)
    if q:print('重名',n,'占名的在',[c.name for c in q.users_collection])
    else:bpy.data.objects[n].name=b
for o in C.all_objects:
    if o.data and o.data.name[-4:-3]=='.':o.data.name=o.name
if '查' in a:
    import hearse_check;hearse_check.run(C)
if OUT:
    lc=bpy.data.collections.get('HERO_hearse_LOD')
    if lc:
        def ex(v):
            for q in v.children:
                if q.collection==lc:q.exclude=False
                ex(q)
        ex(bpy.context.view_layer.layer_collection)
    os.makedirs(os.path.dirname(OUT),exist_ok=True);bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
    if os.path.exists(OUT+'1'):os.unlink(OUT+'1')
    print('存好',OUT,f'{os.path.getsize(OUT)/1e6:.1f} MB')
print('坏了：'+str(BAD) if BAD else '五个部位都装上了')
if BAD:sys.exit(1)
