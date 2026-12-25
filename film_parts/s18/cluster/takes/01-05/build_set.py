

import bpy,os,sys,tempfile
from mathutils import Matrix,Vector as V
import bmesh
CLU=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));D=bpy.data;O=D.objects;S=bpy.context.scene
def drop(os_):
    os_=[o for o in os_]
    D.batch_remove(os_)
def off(os_):
    for o in list(os_):o.hide_render=o.hide_viewport=True
def allin(c):return {o for o in c.all_objects}
def purge():
    for _ in range(6):D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)

KEEPC=('灵车外壳','圣卡','车钥匙');KEEPL=('雪地反光','屏幕仪表','圣诞彩灯','后厢垫光','手机','顶灯')
keep=set()
for c in D.collections:
    if c.name in KEEPC or c.name in['灯_'+k for k in KEEPL]:keep|=set(c.objects)
keep-={o for o in keep if o.name.startswith(('WHEEL_','DOOR_REAR'))}
drop([o for o in O if o not in keep])
body=O['BODY'];b=bmesh.new();b.from_mesh(body.data);k=[i for i,s in enumerate(body.material_slots) if s.material and s.material.name in('N_风挡玻璃','H_caliper','H_plate','H_tail','H_tailbar','H_satin','H_under')]
bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in k or not -1.95<f.calc_center_median().y<2.9 or f.calc_center_median().z<.40],context='FACES');b.to_mesh(body.data);b.free()
for c in list(D.collections):
    if not c.all_objects:D.collections.remove(c)
purge()
for m in list(D.materials):
    if not m.name.startswith('H_'):m.name='旧_'+m.name
for i in list(D.images):i.name='旧_'+i.name

sys.path.insert(0,os.path.join(CLU,'lib'));import hero
hero.add('cabin',at=(0,.675,0),rotz=180);bpy.context.view_layer.update();HC=D.collections['HERO_cabin']
print('CAR',[round(v,4) for r in O['HERO_cabin_CAR'].matrix_world for v in r])
off([o for o in allin(HC) if o.name.startswith(('车钥匙','钥匙','纸杯','纸巾团','CURTAIN_TIED','CURTAIN_SIDE','帘_拉开','帘_拉开','DOME_LAMP_R','镜位_')) and o not in keep ])
for s_,d in(('L','DOOR_FL'),('R','DOOR_FR')):
    for n in('DOOR_TRIM_','DOOR_GLASS_','DOOR_FRAME_','DOOR_SEAL_'):
        o=O[n+s_];w=o.matrix_world.copy();o.parent=O[d];o.matrix_parent_inverse=O[d].matrix_world.inverted();o.matrix_world=w
hero.add('casket',at=(0,2.05,.7505),rotz=180);CK=D.collections['HERO_casket'];gone={o for o in allin(CK) if o.name.endswith(('_PUFF','_TUFT','_BUTTONS'))}
for n in('CASKET_THROW','CASKET_MATTRESS','CASKET_FALSE_BOTTOM','CASKET_TAG','CASKET_CRANK','CASKET_INTERIOR'):gone|=allin(D.collections[n])
assert O['MATTRESS'] in gone and O['LINING_SIDES'] in gone
gone|={O[n] for n in('CASKET_INNER_WALL','CASKET_KEYHOLE','HANDLE_FOOT','LID_FOOT_HINGES')};off(gone)

M=Matrix.Translation((0,2.05,.7505+.6065))@Matrix.Rotation(3.141592653589793,4,'Z');CUT=1.515
hero.add('roses',matrix=M);bpy.context.view_layer.update()
off([o for o in allin(D.collections['HERO_roses']) if o.type=='MESH' and (o.name.startswith('BASE') or o.matrix_world.translation.y>CUT)])
hero.add('roses',name='roses_far',matrix=M,lod=True);bpy.context.view_layer.update()
for c in[D.collections['HERO_roses_far_LOD'],*D.collections['HERO_roses_far_LOD'].children_recursive]:c.hide_render=c.hide_viewport=False
for o in allin(D.collections['HERO_roses_far_LOD']):o.hide_render=o.hide_viewport=False
off([o for o in allin(D.collections['HERO_roses_far_LOD']) if o.type=='MESH' and not CUT<o.matrix_world.translation.y<2.35])
hero.add('cupphone',matrix=Matrix.Translation((0,0,-3)))
purge()

BIG={'phone_his_grime.png':(710,1470),'通话.png':(64,137),'CFX_leather_nor':None,'ROSE_petal_vein_bruise_crease':(2048,2048),'hc_marks.jpg':(2048,2048),'cluster.png':None,'icons.png':None,'screen.png':None}
tmp=tempfile.mkdtemp(prefix='cab0105_')
for i in list(D.images):
    if not i.name.startswith('旧_') or i.source not in('FILE','GENERATED') or not i.size[0] or not i.users:continue
    w,h=i.size;t=BIG.get(i.name,0) if i.name in BIG else (round(w*min(1,1024/max(w,h))),round(h*min(1,1024/max(w,h))))
    if not t or (w,h)==tuple(t):continue
    cs=i.colorspace_settings.name;i.scale(*t);a=i.name.lower().endswith('.png');fp=os.path.join(tmp,'%d.%s'%(hash(i.name)%10**9,'png' if a else 'jpg'));i.file_format='PNG' if a else 'JPEG';i.filepath_raw=fp;i.save(quality=90)
    if i.packed_file:i.unpack(method='REMOVE')
    i.source='FILE';i.filepath=fp;i.reload();i.pack();i.colorspace_settings.name=cs;i.filepath='//'+os.path.basename(fp)
purge()
for i in D.images:
    if i.users and i.source=='FILE' and not i.packed_file:raise SystemExit('没打包 '+i.name)
print('余',len(O),'物体',sum(len(m.polygons) for m in D.meshes),'面',[(i.name,tuple(i.size),i.packed_file and i.packed_file.size//1024) for i in D.images])
hero.done(os.path.join(CLU,'sets','cab_0105.blend'))
