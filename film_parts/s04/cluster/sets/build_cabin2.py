"""render script"""
import bpy,os,re,sys
from mathutils import Matrix
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','lib'))
import hero,cabin_fx as X
D=bpy.data;S=bpy.context.scene

KEEP=re.compile(r'HEARSE_ROOT$|BODY$|DOOR_|WHEEL_[FR][LR]$|外后视镜镜面|圣卡_|FRAME|PHOTO')
bpy.context.view_layer.update()
for o in list(D.objects):
    if o.type!='LIGHT' and not KEEP.match(o.name):D.objects.remove(o)
import bmesh
for n in('BODY','DOOR_FL','DOOR_FR'):
    me=D.objects[n].data;g=[i for i,m in enumerate(me.materials) if m and m.name.startswith(('N_风挡玻璃','N_前门玻璃'))];bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in g],context='FACES');bm.to_mesh(me);bm.free()
for c in list(D.collections):
    if not c.all_objects or c.name in('机位','棺材占位'):D.collections.remove(c)
S.camera=None
for _ in range(4):D.orphans_purge(do_local_ids=True,do_recursive=True)
def rm(P,rx):
    r=re.compile(rx);n=[]
    for k in list(P):
        if r.match(k):n.append(k);D.objects.remove(P.pop(k))
    print('去掉',len(n),n[:14])

C=hero.add('cabin');bpy.context.view_layer.update()
R=C['HERO_cabin_ROOT'];R.matrix_basis=C['HERO_cabin_CAR'].matrix_world.inverted()@R.matrix_basis;bpy.context.view_layer.update()
print('车内根应为单位阵',[round(v,4) for r in C['HERO_cabin_CAR'].matrix_world for v in r])
src=open(os.path.join(HERE,'..','hero','build_cabin.py'),encoding='utf-8').read();RN=dict(X.ALIAS);RN.update(eval(re.search(r"RN\.update\((\{'驾驶座'.*?\})\)",src).group(1)))
RN.update({'前门玻璃_左':'DOOR_GLASS_L','前门玻璃_右':'DOOR_GLASS_R','风挡_雾气和油膜':'WINDSHIELD_HAZE'})
for old,new in RN.items():
    if new in C:C[new].name=old
    else:print('没有',new)
rm(C,r'CURTAIN_TIED|帘_拉开')

H=hero.add('cupphone',matrix=Matrix.Translation((0,0,0)));m=Matrix.LocRotScale((-.048,-.030,.603),__import__('mathutils').Euler((1.3265,0,-3.0020)),None)
H['cupphone'].matrix_basis=m;H['cupphone'].name='iPhone'
for c in D.collections:
    if c.name.startswith('灯_'):
        for o in c.objects:
            if o.type=='LIGHT':o['cab']=1

for _ in range(4):D.orphans_purge(do_local_ids=True,do_recursive=True)
G={}
for i in list(D.images):
    if i.packed_file:
        k=(i.packed_file.size,tuple(i.size),i.colorspace_settings.name)
        if k in G and i.packed_file.data[:4000]==G[k].packed_file.data[:4000]:i.user_remap(G[k])
        else:G[k]=i
S.frame_set(1);hero.done(os.path.join(HERE,'cabin2.blend'))
print('图',sorted([(round(i.packed_file.size/1e6,1),i.name) for i in D.images if i.packed_file],reverse=True)[:14]);print('顶点',sum(len(m.vertices) for m in D.meshes))
