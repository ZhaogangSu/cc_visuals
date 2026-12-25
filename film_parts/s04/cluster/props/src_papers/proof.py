"""render script"""
import bpy,sys,math
from mathutils import Vector
f,out,v=sys.argv[sys.argv.index('--')+1:][:3];D=bpy.data;bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
with D.libraries.load(f) as(a,b):b.collections=['papers']
S.collection.children.link(b.collections[0])
def mat(n,c,r):m=D.materials.new(n);m.use_nodes=True;i=m.node_tree.nodes['Principled BSDF'].inputs;i['Base Color'].default_value=(*c,1);i['Roughness'].default_value=r;return m
def box(x0,x1,y0,y1,z0,z1,m):me=D.meshes.new('b');me.from_pydata([(x,y,z) for z in(z0,z1) for y in(y0,y1) for x in(x0,x1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m);o=D.objects.new('b',me);S.collection.objects.link(o)
box(-1,3,-1,2,-.03,0,mat('桌',(.055,.026,.013),.42));box(.93,1.13,.455,.70,.0002,.040,mat('书',(.03,.05,.06),.5));box(1.165,1.285,.475,.56,.0002,.025,mat('盒',(.3,.25,.18),.8))
def area(l,t,e,s,c):a=D.lights.new('a','AREA');a.size=s;a.energy=e;a.color=c;o=D.objects.new('a',a);S.collection.objects.link(o);o.location=l;o.rotation_euler=(Vector(t)-Vector(l)).to_track_quat('-Z','Y').to_euler()
V=dict(mag=((.995,.010,.266),(1.012,.410,.020),75,(1.0,.40,.022)),hw=((.93,.06,.27),(.815,.415,.004),75,(.82,.42,.006)),rent=((1.19,.01,.262),(1.225,.415,.012),66,(1.22,.41,.02)),low=((.70,-.02,.13),(.90,.38,.01),62,(.87,.33,.015)),note=((1.30,.09,.27),(1.33,.425,.004),75,(1.33,.42,.005)),lab=((.86,.02,.21),(.81,.27,.004),75,(.81,.26,.005)))[v]
t=V[1];area((t[0]-.50,t[1]+.62,.36),(t[0],t[1],0),4.2,.16,(1,.60,.28));area((1.6,1.6,.8),(1,.4,0),2.2,.7,(.45,.62,1))
c=D.cameras.new('c');o=D.objects.new('c',c);S.collection.objects.link(o);S.camera=o;o.location=V[0];o.rotation_euler=(Vector(V[1])-Vector(V[0])).to_track_quat('-Z','Y').to_euler();c.lens=V[2];c.clip_start=.01;c.dof.use_dof=True;c.dof.focus_distance=(Vector(V[3])-Vector(V[0])).length;c.dof.aperture_fstop=9
r=S.render;r.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=40;S.cycles.use_adaptive_sampling=False;S.cycles.use_denoising=True;S.cycles.max_bounces=6;r.resolution_x,r.resolution_y=1120,630;r.filepath=out;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=1.1;bpy.ops.render.render(write_still=True)
