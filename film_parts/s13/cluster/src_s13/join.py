import bpy,os,sys
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;O='/root/w/ext/crates/out/'
for n in('crate','veg'):
    with D.libraries.load(O+n+'.blend') as (a,b):b.meshes=[m for m in a.meshes if m.startswith('菜筐_')]
with D.libraries.load(O+'cash.blend') as (a,b):b.materials=[m for m in a.materials if m.startswith(('旧钞','旧橡皮筋'))]
import collections
for m in D.meshes:m.use_fake_user=True

g=collections.defaultdict(list)
for m in D.materials:g[m.name.split('.')[0]].append(m)
for k,v in g.items():
    for x in v[1:]:x.user_remap(v[0]);D.materials.remove(x)
    v[0].name=k

sys.path.insert(0,'/root/w/ext/crates/src');sys.dont_write_bytecode=True;import mats,veg
old={m.name:m for m in D.materials}
for k,m in old.items():m.name='旧_'+k
def im(p):i=D.images.load(p);i.pack();return i
mats.plastic();mats.labels();mats.straw();mats.drops();mats.money(im(O+'note_a.jpg'),im(O+'note_b.jpg'));veg.materials()
for k,m in old.items():m.user_remap(D.materials[k]);D.materials.remove(m)
for i in list(D.images):
    if not i.users:D.images.remove(i)
for m in D.materials:
    m.use_fake_user=True;assert m.get('done'),m.name
for i in D.images:i.filepath='//'+os.path.basename(i.filepath);assert i.packed_file
D.orphans_purge(do_recursive=True);print(sorted(m.name for m in D.materials),[i.name for i in D.images],len(D.meshes))
p=O+'s13_a_crates.blend';bpy.ops.wm.save_as_mainfile(filepath=p,compress=True);print('存',os.path.getsize(p)/1e6)
