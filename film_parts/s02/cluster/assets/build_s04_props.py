"""render script"""
import bpy, sys, glob, os
from mathutils import Matrix
src, out = sys.argv[-2:]; D = bpy.data; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def imp(i): a = set(D.objects); bpy.ops.import_scene.gltf(filepath=f'{src}/{i}/{i}.gltf'); return {o.name: o for o in set(D.objects)-a if o.type == 'MESH'}
def join(L, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]
    if len(L) > 1: bpy.ops.object.join()
    o = L[0]; bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); o.name = o.data.name = name; return o
def rest(o):
    """render script"""
    v = [q.co for q in o.data.vertices]; c = [(min(q[i] for q in v)+max(q[i] for q in v))/2 for i in (0, 1)]; o.data.transform(Matrix.Translation((-c[0], -c[1], -min(q[2] for q in v)))); o.location = (0, 0, 0); KEEP.append(o)
KEEP = []
g = imp('covered_car'); o = join([g['covered_car']]+[x for n, x in g.items() if n != 'covered_car'], 'PH_盖布的车'); rest(o)
g = imp('wine_bottles_01')
for k, n in enumerate(('alsace', 'bordeaux', 'burgundy', 'champagne')): rest(join([g['wine_bottles_01_'+n]], f'PH_酒瓶_{k}'))
g = imp('brass_candleholders'); o = g.pop('brass_candleholder_01'); [D.objects.remove(x) for x in g.values()]; rest(join([o], 'PH_铜烛台'))
g = imp('cigarette_case'); a = g.pop('cigarette_case'); rest(join([a], 'PH_烟匣_合')); rest(join(list(g.values()), 'PH_烟匣_开'))
g = imp('stationery_supplies')
for n, k in (('pencil_used', '铅笔'), ('pencil_old', '秃铅笔'), ('pen_blue', '圆珠笔'), ('eraser', '橡皮')): rest(join([g['stationery_supplies_'+n]], 'PH_'+k))
g = imp('trashbag'); rest(join(list(g.values()), 'PH_垃圾袋'))
for i, n in (('caban', '呢料'), ('green_metal_rust', '旧漆'), ('fabric_leather_02', '皮面')):
    for k, q in (('Diffuse_L', '色'), ('Rough_L', '糙'), ('h', '高')): im = D.images.load(f'{src}/{i}/{i}_{k}.jpg'); im.name = f'PH_{n}_{q}'; im.colorspace_settings.name = 'Non-Color'; im.use_fake_user = True
for o in list(D.objects):
    if o not in KEEP: D.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_recursive=True); bpy.ops.file.pack_all()
for o in KEEP: print('GG', o.name, len(o.data.polygons), [round(x, 3) for x in o.dimensions], [m.name for m in o.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
