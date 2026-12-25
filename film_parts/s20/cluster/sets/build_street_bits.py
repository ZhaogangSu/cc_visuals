
import bpy,sys,os
P=sys.argv[sys.argv.index('--')+1]; bpy.ops.wm.read_factory_settings(use_empty=True)
for n in ('desk_lamp_arm_01','side_table_01','small_lpg_tank','trashbag','cardboard_box_01','plastic_crate_01','cigarette_pack','brass_pan_01','croissant'):
    c=bpy.data.collections.new('件_'+n); bpy.context.scene.collection.children.link(c); old=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{P}/{n}/{n}.gltf')
    r=bpy.data.objects.new('根_'+n,None); c.objects.link(r)
    for o in set(bpy.data.objects)-old-{r}:
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
        if o.parent is None: o.parent=r
    bpy.context.view_layer.update(); M=[o for o in c.objects if o.type=='MESH']; print(n,[(o.name,[round(v,2) for v in o.dimensions],[round(v,2) for v in o.matrix_world.translation]) for o in M])
for n in ('snow_02','snow_03'):
    m=bpy.data.materials.new('雪贴图_'+n); m.use_nodes=True; m.use_fake_user=True
    for k in('Diffuse','nor_gl','Rough'):
        i=bpy.data.images.load(f'{P}/{n}/{k}.jpg'); i.name=f'{n}_{k}'; t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=i; t.name=k
        if k!='Diffuse': i.colorspace_settings.name='Non-Color'
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'street_bits.blend'),compress=True)
