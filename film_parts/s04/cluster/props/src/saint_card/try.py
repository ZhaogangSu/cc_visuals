"""render script"""
import bpy,sys,math,os
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../../../lib');import s03
a=sys.argv[sys.argv.index('--')+1:];out=a[0];W=int(a[1]) if len(a)>1 else 960;N=int(a[2]) if len(a)>2 else 64;close=len(a)>3
D=bpy.data;S=bpy.context.scene
for o in list(D.objects):D.objects.remove(o)
DIST=.30 if close else .62
rod=D.meshes.new('rod');rod.from_pydata([(6.8e-3*math.cos(i*math.pi/16),y,6.8e-3*math.sin(i*math.pi/16)) for y in(-.05,.03) for i in range(32)],[],[(i,(i+1)%32,(i+1)%32+32,i+32) for i in range(32)])
for i,(x,v) in enumerate([(.045,-2.),(-.045,11)] if close else [(.135,12.),(.045,-3.),(-.045,-19.),(-.135,186.)]):
    r,M=s03.prop('saint_card',loc=(x,0,0),tag=str(i));M['圣卡_摆'].rotation_euler=(math.radians(1.5),math.radians((2,-3,1.5,-1)[i]),0);M['圣卡_转'].rotation_euler=(0,0,math.radians(v-math.degrees(math.atan(-x/DIST))))
    o=D.objects.new('rod',rod);S.collection.objects.link(o);o.location=(x,0,0);o.rotation_euler=(math.radians(-28),0,0)
def lamp(p,t,s,e,c):
    l=D.lights.new('l','AREA');l.size=s;l.energy=e;l.color=c;o=D.objects.new('l',l);S.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
lamp((.75,.42,.05),(0,0,-.16),.14,5.5,(1,.62,.28));lamp((-.55,.55,.25),(0,0,-.16),.3,.9,(.55,.72,1));lamp((-.35,-.45,-.05),(0,0,-.15),.12,1.6,(1,.66,.34))
import random;rn=random.Random(4);m=D.materials.new('斑');m.use_nodes=True;m.node_tree.nodes.clear();e=m.node_tree.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(1,.5,.16,1);e.inputs[1].default_value=5;q=m.node_tree.nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],q.inputs[0])
for i in range(16):
    x,z=rn.uniform(-2.2,2.2),rn.uniform(-1.3,.9);me=D.meshes.new('b');k=rn.uniform(.008,.02);me.from_pydata([(-k,0,-k),(k,0,-k),(k,0,k),(-k,0,k)],[],[(0,1,2,3)]);me.materials.append(m);o=D.objects.new('b',me);S.collection.objects.link(o);o.location=(x,-4,z)
w=D.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.0025,.003,.004,1)
c=D.cameras.new('c');co=D.objects.new('c',c);S.collection.objects.link(co);S.camera=co;tz=-.15 if close else -.160
co.location=(0,DIST,tz+.012);co.rotation_euler=(Vector((0,0,tz))-co.location).to_track_quat('-Z','Y').to_euler();c.lens=60;c.dof.use_dof=True;c.dof.focus_distance=DIST;c.dof.aperture_fstop=8;c.clip_start=.01
S.render.engine='CYCLES';S.cycles.samples=N;S.cycles.use_denoising=True;S.cycles.max_bounces=8;S.cycles.transparent_max_bounces=12;S.view_settings.view_transform='AgX';S.render.resolution_x=W;S.render.resolution_y=W*9//16;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.filepath=out
if '--dry' not in a:bpy.ops.render.render(write_still=True)
