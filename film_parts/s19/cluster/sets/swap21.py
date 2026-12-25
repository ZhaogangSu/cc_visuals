"""render script"""
import bpy,sys,os,json,math
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../lib'));import hero
from mathutils import Matrix,Vector
D=bpy.data;P=D.filepath;w=os.path.basename(P);van=w.startswith('van');R=D.objects['COFFIN'];hero.HERO.setdefault('shouban',('s17','shouban.blend','HERO_shouban'))
box=lambda L:[[round(f((R.matrix_world.inverted()@o.matrix_world@Vector(b))[i] for o in L if o.type=='MESH' for b in o.bound_box),3) for i in range(3)] for f in(min,max)]
bpy.context.view_layer.update();old=[o for o in R.children_recursive if o.name.startswith('寿板')];body=lambda L:[o for o in L if not any(k in o.name for k in('抬杠','红布','麻绳','绳圈','板凳'))]
print('@@旧',box(body(old)),sorted(o.name for o in old));other=[o.name for o in R.children_recursive if o not in old];print('@@挂着的别的东西',other)
had='寿板_抬杠' in D.collections
for o in old:D.objects.remove(o,do_unlink=True)
SC=bpy.context.scene.collection
for c in [c for c in D.collections if c.name.startswith('寿板') and not c.library]:
    for o in c.objects:
        if o.name not in SC.objects:SC.objects.link(o)
for c in [c for c in D.collections if c.name.startswith(('寿板','HERO_shouban'))]:D.collections.remove(c)
bpy.ops.outliner.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
p=hero.add('shouban',matrix=Matrix.Rotation(math.pi,4,'Z'),parent=R,lod=False)
if van:
    for k,o in p.items():o.name=k.replace('_LOD','')
def drop(key):
    for c in [c for c in D.collections if key in c.name and not c.library]:
        for o in list(c.all_objects):D.objects.remove(o,do_unlink=True)
        D.collections.remove(c)
drop('寿板_矮板凳')
if not had:drop('寿板_抬杠')
for c in D.collections:
    if not c.library and c.name.startswith('寿板_抬杠'):c.name='寿板_抬杠'
for m in D.materials:
    if m.get('hero_mat') and m.node_tree and '灰量' in m.node_tree.nodes:
        for s in m.node_tree.nodes['灰量'].outputs:s.default_value=0
    if m.get('hero_mat') and m.name.endswith('_LOD'):m.name=m.name[:-4]

use={s.material for o in R.children_recursive for s in o.material_slots if s.material}
for m in [m for m in D.materials if m.get('hero_mat') and m not in use and not m.library]:D.materials.remove(m)
for m in use:
    if m.get('hero_mat'):m.name=m['hero_mat'].replace('_LOD','')
for n in('杉木_里子','杉木_底板','底漆_哑红'):
    for x in (D.materials[n].node_tree.nodes if n in D.materials else []):
        i=getattr(x,'image',None)
        if i and max(i.size)>512 and not any(getattr(y,'image',None)==i for m in use if m.name not in('杉木_里子','杉木_底板','底漆_哑红') and m.node_tree for y in m.node_tree.nodes):i.scale(512,512);i.pack()
bpy.context.view_layer.update();N=[o for o in R.children_recursive if o.name.startswith('寿板')];print('@@新',box(body(N)),sorted(o.name for o in N));print('@@材质',sorted(m.name for m in D.materials if m.get('hero_mat')),'贴图',sum(i.size[0]*i.size[1]*4 for i in D.images)//10**6,'MB')
bpy.ops.outliner.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
if w.startswith('cemetery'):
    for n in('寿板_底','寿板_榫','寿板_前挡_里','寿板_后挡_里'):
        o=D.objects.get(n)
        if o:D.objects.remove(o,do_unlink=True)
    lib=os.path.join(os.path.dirname(P),'cemetery21_green.blend');K=[m for m in D.meshes if not m.library and m.name in('柏树a','柏树b','紫杉a','紫杉b')]
    if K:
        D.libraries.write(lib,set(K),fake_user=True,compress=True);nm=[m.name for m in K]
        with D.libraries.load(lib,link=True) as (a_,b_):b_.meshes=list(nm)
        L={m.name:m for m in D.meshes if m.library and os.path.basename(m.library.filepath)=='cemetery21_green.blend'}
        for m in K:
            n=m.name;m.user_remap(L[n]);m.use_fake_user=False;D.meshes.remove(m)
        for l in D.libraries:
            if os.path.basename(l.filepath)=='cemetery21_green.blend':l.filepath='//cemetery21_green.blend'
        print('@@关联',nm,'%.1f MB'%(os.path.getsize(lib)/1e6))
    bpy.ops.outliner.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
out=P+'.new';bpy.ops.wm.save_as_mainfile(filepath=out,compress=True,copy=True,relative_remap=False);print('@@大小 %.1f MB'%(os.path.getsize(out)/1e6));json.dump(hero.used(),open(os.path.splitext(P)[0]+'.hero.json','w',encoding='utf-8'),indent=1)
