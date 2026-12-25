"""render script"""
import bpy,sys,math
from mathutils import Vector,Matrix
out=sys.argv[sys.argv.index('--')+1];S=bpy.context.scene;D=bpy.data
for o in list(D.objects):
    if o.type in('LIGHT','CAMERA') or o.name in('Mel_Rosary','Mel_Handset','Mel_Hands','Mel_Shoes'):o.hide_render=True
for n in('Mel_Head','Mel_BrowLash'):
    sk=D.objects[n].data.shape_keys
    if sk.animation_data:
        for d in list(sk.animation_data.drivers):sk.driver_remove(d.data_path)
        sk.animation_data.action=None
    for k in sk.key_blocks[1:]:
        k.value={'mouthSmileLeft':.42,'mouthSmileRight':.36,'cheekSquintLeft':.3,'cheekSquintRight':.25,'eyeBlinkLeft':.06,'eyeBlinkRight':.08,'browInnerUpLeft':.12,'browInnerUpRight':.1}.get(k.name,0)
bpy.context.view_layer.update();r=D.objects['Mel_Rig'];B=lambda n,a:r.matrix_world@getattr(r.pose.bones[n],a)
L,R=B('eye.L','head'),B('eye.R','head');E=(L+R)/2;X=(L-R).normalized();U=(B('head','tail')-B('head','head'));U=(U-X*U.dot(X)).normalized();Fw=X.cross(U).normalized()
if Fw.dot(B('eye.L','tail')-L)<0:Fw=-Fw
Rm=Matrix((U.cross(Fw),U,Fw)).transposed();fr=lambda x,y,z:E+Rm@Vector((x,y,z))
print('头',E[:],X[:],U[:],Fw[:])
def link(o):S.collection.objects.link(o);return o
c=D.cameras.new('c');c.lens=85;c.sensor_fit='VERTICAL';c.sensor_height=24;co=link(D.objects.new('c',c));p=fr(.28,.02,1.62);co.location=p
q=(fr(0,-.075,-.04)-p).normalized();rt=q.cross(U).normalized();up=rt.cross(q);co.rotation_mode='QUATERNION';co.rotation_quaternion=Matrix((rt,up,-q)).transposed().to_quaternion();S.camera=co
def lamp(n,pos,size,e,col,to=(0,-.05,0)):
    l=D.lights.new(n,'AREA');l.size=size;l.energy=e;l.color=col;o=link(D.objects.new(n,l));o.location=fr(*pos);o.rotation_mode='QUATERNION';o.rotation_quaternion=(fr(*to)-o.location).to_track_quat('-Z','Y')
lamp('主',(-.75,.55,.95),.55,13,(1,.90,.78));lamp('补',(.9,.05,1.1),.9,2.6,(.85,.92,1));lamp('发',(.55,.7,-.55),.3,7,(1,.93,.85));lamp('底',(.1,-.2,-.35),.5,2.2,(.8,.88,1),(0,0,-1.1))
m=D.materials.new('底布');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.10,.145,.19,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
me=D.meshes.new('底布');me.from_pydata([tuple(fr(x,y,-1.1)) for x,y in((-3,-3),(3,-3),(3,3),(-3,3))],[],[(0,1,2,3)]);me.materials.append(m);link(D.objects.new('底布',me))
w=S.world or D.worlds.new('w');S.world=w;w.use_nodes=True
for n in w.node_tree.nodes:
    if n.type=='BACKGROUND':
        for l in list(n.inputs[0].links):w.node_tree.links.remove(l)
        n.inputs[0].default_value=(.02,.022,.026,1);n.inputs[1].default_value=1
S.use_nodes=False if hasattr(S,'use_nodes') else None
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=72;S.cycles.use_denoising=True;S.view_settings.view_transform='AgX';S.view_settings.exposure=0
S.render.use_compositing=False;S.render.use_sequencer=False;S.render.resolution_x=480;S.render.resolution_y=600;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.filepath=out;bpy.ops.render.render(write_still=True)
