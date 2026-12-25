
import bpy,sys,os,math,numpy as np
from mathutils import Vector,Matrix,Quaternion
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K

from s12mess import *

N=420;S=K.start(N);O=bpy.data.objects;D=bpy.data;K.look(N)
for n in ('铁柱.001','柱帽.001','柱脚.001','茶渍圈'):O[n].hide_render=True
for o in O:
    if '飞钞' in o.name:
        for c in K.curves(o):
            if not any(m.type=='CYCLES' for m in c.modifiers):c.modifiers.new('CYCLES')
X=mess(0,N)
import s12liquid as W
for i,n in enumerate(('盖碗','公道杯','佟瑶的手机','茶杯_客2','茶杯3','茶杯4','茶杯5')):K.tremble(O[n],N,.0003,i+3)

HIS=Vector((-.27,9.93,.7645));c2=O['茶杯_客2'];c2.location.x+=.021;c2.location.y-=.012;bpy.context.view_layer.update()
his=W.surface('茶_他',HIS,.0265,[(1,0)],frames=N,cup='茶杯_客1',buzz=0)
ric=W.surface('茶_客2',(.571,9.928,.7455),.0265,[(1,0)],frames=N,cup='茶杯_客2',buzz=1)
bw=W.surface('茶_盖碗',(.17,10.37,.786),.038,[(1,0)],frames=N,cup='盖碗',buzz=1.6)
CAM0=Vector((-.285,9.62,.868));bl=W.backlight(HIS,CAM0,power=.10,back=.30,side=.03);K.key(bl.data,'energy',[(1,.0),(80,.0),(165,.10),(310,.10),(345,.02)])

l=D.lights.new('水里的灯影','AREA');l.shape='RECTANGLE';l.size,l.size_y=.62,.014;l.energy=.10;l.color=(.90,1,.92);l.diffuse_factor=0;lo=O.new('水里的灯影',l);S.collection.objects.link(lo);lo.location=(-.12,12.1,1.66);lo.rotation_euler=(Vector((-.2,10.0,.77))-lo.location).to_track_quat('-Z','Y').to_euler();lo.visible_camera=False

def calm(name,dist,scale):
    for m in D.materials:
        if m.name.startswith(name) and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='TEX_NOISE':n.inputs['Distortion'].default_value=dist;n.inputs['Scale'].default_value=scale
K.steam('他的热气',(-.27,9.93,.766),h=.22,r=.0115,density=14,speed=.05,frames=N,seed=1);calm('他的热气',.15,28)
sb=K.steam('盖碗热气',(.17,10.37,.787),h=.24,r=.028,density=15,speed=.12,frames=N,seed=2,amount=[(1,1.6),(90,1)]);K.steam('壶热气',(.95,10.4,.95),h=.2,r=.028,density=16,frames=N,seed=9)
K.key(sb,'rotation_euler',[(1,0),(318,0),(350,math.radians(24)),(385,math.radians(15)),(N,math.radians(13))],index=0);K.key(sb,'rotation_euler',[(1,math.radians(12)),(25,math.radians(-7)),(60,math.radians(3)),(110,0),(318,0),(350,math.radians(-13)),(N,math.radians(-8))],index=1)

import chair;chair.back(-41,.10,twist=3.);chair.sit(320);print('椅子的声音',chair.hits())

K.say_line('他','three',(0,9.6,1.2),words=(0,2));K.say_line('他','three',(0,9.6,1.2),words=(2,6),shift=.95);K.say_line('翁老板','speak',(.1,10.7,1),shift=.75);K.T.CUES[-1]['f1']=K.T.CUES[-1]['f0']+48
cam=K.camera(N,[(1,(.005,9.985,.905),(.072,10.300,.768),40),(30,(-.010,9.975,.900),(.058,10.290,.766),40),(60,(-.045,9.930,.888),(.030,10.255,.764),40),(95,(-.120,9.815,.876),(-.055,10.150,.764),42),(135,(-.215,9.690,.870),(-.180,10.010,.766),46),
 (178,(-.279,9.632,.869),(-.262,9.930,.759),50),(215,(-.287,9.622,.866),(-.265,9.930,.758),50.5),(296,(-.262,9.634,.861),(-.263,9.932,.7575),51.5),(330,(-.120,9.590,.985),(.075,10.75,.815),47),(355,(.010,9.620,1.030),(.150,11.05,.840),46),(N,(.105,9.700,1.035),(.170,11.05,.845),46)],shake=.3,fstop=5.6,seed=5)
for f,v in ((1,11),(60,9),(120,6),(180,4.5),(300,5),(345,7),(N,7)):cam.data.dof.aperture_fstop=v;cam.data.keyframe_insert('dof.aperture_fstop',frame=f)
K.done(cam)
