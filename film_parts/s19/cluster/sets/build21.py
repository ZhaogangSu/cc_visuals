
import bpy,sys,math
from mathutils import Vector
D=bpy.data;S=bpy.context.scene;a=sys.argv[sys.argv.index('--')+1:];w,out,shou=a[:3]
def bring(f,cs):
    with D.libraries.load(f) as (x,y):y.collections=[c for c in x.collections if c in cs];
    for c in y.collections:S.collection.children.link(c)
def 删集(n):
    c=D.collections.get(n)
    if c:
        for o in list(c.all_objects):D.objects.remove(o,do_unlink=True)
        D.collections.remove(c)
bring(shou,['寿板']);删集('寿板_矮板凳')
R=D.objects['寿板_根'];R.name='COFFIN'
for m in D.materials:
    if m.name.startswith('大漆_朱红') and m.node_tree:
        n=m.node_tree.nodes.get('灰量')
        if n:
            for s in list(n.outputs)+list(n.inputs):
                try:s.default_value=0
                except Exception:pass
for i in D.images:
    if '.001' in i.name or '.002' in i.name or i.name in('Diffuse.jpg','Rough.jpg'):
        if i.size[0]==2048 and i.packed_file:i.scale(512,512);i.pack()
if w=='church':
    R.location=(0,-1.7,.52);R.rotation_euler=(0,0,math.pi)
if w=='van':
    R.location=(0,-1.7,.52);R.rotation_euler=(0,0,0)
    for n in('祭坛','彩窗','灯_彩窗','座位点'):删集(n)
    for o in list(D.collections['内景_细节'].objects):D.objects.remove(o,do_unlink=True)
    bring(a[3],['车']);
    for n in('铁架','架上杂物','折叠桌设备','转椅','毛毯','三明治_桌上','三明治_手持','灯_车内'):删集(n)
    v=D.objects['车_根'];v.location=(-.9,-18.6,-1.27);v.rotation_euler=(0,0,math.pi/2);v.name='VAN'
if w=='cemetery':
    e=D.objects['接口_棺材'];R.parent=e;R.location=(0,0,0);R.rotation_euler=(0,0,0)
    删集('占位_棺材');删集('寿板_抬杠')
    for l in D.libraries:l.filepath='//cemetery21_trees.blend'
    for o in list(D.collections['机位'].objects):D.objects.remove(o,do_unlink=True)
S.render.engine='CYCLES';S.render.fps=30
if w!='cemetery':bpy.ops.file.pack_all()
D.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True,relative_remap=False)
print('@@',w,[c.name for c in S.collection.children])
