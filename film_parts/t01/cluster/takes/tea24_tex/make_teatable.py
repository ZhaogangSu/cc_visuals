"""render script"""
import bpy,os,sys
from mathutils import Matrix
SRC='/opt/t01/p02ref/茶桌.blend'; OUT='/home/user/vrcg/cluster/parts/teatable.blend'; TMP='/opt/t01/pv/ttex'; os.makedirs(TMP,exist_ok=True)
with bpy.data.libraries.load(SRC,link=False) as (a,b): b.collections=['KIT_桌','KIT_茶具','KIT_瓜子壳']
for c in b.collections: bpy.context.scene.collection.children.link(c)
bpy.context.view_layer.update(); O=bpy.data.objects
tb=next(o for o in O if o.name.startswith('桌板')); wood=next(s.material for s in tb.material_slots if s.material); print('INFO 桌板材质',[(s.link,s.material and s.material.name) for s in tb.material_slots])
wood=bpy.data.materials['茶桌_扫描_桌面']; wood.use_fake_user=True
for n in wood.node_tree.nodes:
    if n.type in('TEX_IMAGE','MAPPING','NEW_GEOMETRY','TEX_COORD','BSDF_PRINCIPLED','HUE_SAT','GAMMA'): print('INFO 节点',n.type,n.image.name if n.type=='TEX_IMAGE' else '',[(i.name,[round(x,3) for x in i.default_value] if hasattr(i.default_value,'__len__') else round(i.default_value,3)) for i in n.inputs if hasattr(i,'default_value') and i.name in('Scale','Rotation','Location','Coat Weight','Coat Roughness','Roughness','Specular IOR Level')])
S=bpy.context.scene; S.render.image_settings.file_format='JPEG'
def shrink(im,px,q):
    if max(im.size)>px: im.scale(px,px)
    p=f'{TMP}/{os.path.splitext(im.name)[0]}_{px}.jpg'; S.render.image_settings.quality=q; cs=im.colorspace_settings.name; im.filepath_raw=p; im.file_format='JPEG'; im.save(filepath=p,quality=q); n=bpy.data.images.load(p); n.name=os.path.basename(p); n.colorspace_settings.name=cs; n.pack(); print('INFO 贴图',n.name,os.path.getsize(p)); return n
for n in wood.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image: n.image=shrink(n.image,4096 if 'Diff' in n.image.name else 2048,86)
keep=bpy.data.collections.new('TT'); S.collection.children.link(keep)
def grab(names,tag):
    for n in names:
        o=O[n]; M=o.matrix_world.copy(); o.parent=None; o.matrix_world=M; o.name='TT_'+tag+'_'+n; keep.objects.link(o)
grab(['茶盘','缝里的茶叶_茶盘','盘上水珠_茶盘'],'盘'); grab(['茶杯3','茶汤_茶杯3','沿边的泡_茶杯3','茶末_茶杯3'],'满杯'); grab(['茶杯4'],'空杯'); grab(['公道杯','茶汤_公道杯','外壁水珠_公道杯','里壁挂的茶_公道杯','沿边的泡_公道杯'],'公道'); grab(['茶叶罐'],'罐')
dg=bpy.context.evaluated_depsgraph_get()
for i in range(14):
    o=O[f'瓜子壳{i*4}']; me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); M=o.matrix_world.copy(); M.translation=(0,0,0); me.transform(M); n=bpy.data.objects.new(f'TT_壳_{i:02d}',me); keep.objects.link(n)
bpy.data.libraries.write(OUT,{keep,wood},fake_user=True,compress=True); print('INFO 写好',os.path.getsize(OUT)/1e6,'MB',[o.name for o in keep.objects][:14])
