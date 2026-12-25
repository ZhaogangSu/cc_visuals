"""render script"""
import os,sys,bpy,math
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(R,'lib'))
import m05_bridge as B
from mathutils import Vector as V
S=bpy.context.scene;S.frame_start=1;S.frame_end=504;S.render.fps=30;S.render.use_motion_blur=False;S.view_settings.exposure=0
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
W=S.world or bpy.data.worlds.new('W');S.world=W;W.use_nodes=True
bg=next(n for n in W.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.10,.16,.30,1);bg.inputs[1].default_value=.035
S.view_settings.view_transform='AgX'
try:S.view_settings.look='AgX - Medium High Contrast'
except Exception as e:print(e)
root=B.build('BRIDGE',1100,(-260,200));cars=B.traffic(root,(1,504),5)
with bpy.data.libraries.load(f'{R}/hero/hearse.blend') as (a,b): b.collections=[c for c in a.collections if c=='HERO_hearse']
c=b.collections[0];S.collection.children.link(c)
h=next(o for o in c.all_objects if o.name.startswith('HEARSE_ROOT'));h.rotation_euler=(0,0,math.pi/2)
for k,v in(('tail',1.),('head',1.),('plate',1.),('salt',.5),('dust',.3)):
    if k in h: h[k]=v

K=[( 60,(86,15.6,2.1),(58,14.2,1.4),50,(63,14.4,1.),36),
   (165,(177,12.6,1.5),(150,14.9,2.6),40,(167.5,14.4,1.),32),
   (76,(96.5,13.6,1.15),(90,12.9,0),60,(91.2,13.1,0),40),
   (100,(196,64,17),(118,14,14),45,(137,28,16),20),
   (70,(112,13.4,1.9),(88,14.2,6.2),35,(88.5,14.2,7),32),
   (40,(66.5,20.2,1.5),(56.7,23.7,1.15),60,(57,23.7,1.2),40),
   (20,(92,-2,16),(0,6,0),50,(20,14,0),16),
   (30,(52,9.0,1.6),(20,1.,2.2),70,(30,7,1.4),32)]
cd=bpy.data.cameras.new('TAKE');cam=bpy.data.objects.new('TAKE',cd);S.collection.objects.link(cam);S.camera=cam;cd.sensor_width=36;cd.clip_start=.05;cd.clip_end=3000;cd.dof.use_dof=True

MINI=1/300
for f,(hx,p,l,mm,fo,fs) in enumerate(K,1):
    p,l,fo=V(p),V(l),V(fo);cam.location=p;q=(l-p).to_track_quat('-Z','Y');cam.rotation_euler=q.to_euler();cd.lens=mm;h.location=(hx,B.HEARSE_Y,0)
    cd.dof.focus_distance=(fo-p).dot((l-p).normalized());cd.dof.aperture_fstop=fs*MINI
    for o,k in((cam,'location'),(cam,'rotation_euler'),(cd,'lens'),(h,'location'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop')): o.keyframe_insert(k,frame=f)
