
import bpy,sys,math
from mathutils import Vector
SRC,OUT=sys.argv[sys.argv.index('--')+1:][:2];D=bpy.data;bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
with D.libraries.load(SRC) as(f,t):t.collections=['ESCALADE']
S.collection.children.link(t.collections[0]);A=[o for o in list(t.collections[0].all_objects) if o]
for o in A:
    if o.type=='LIGHT':o.hide_render=True
E=D.objects['ESC'];E.animation_data_clear();E.location=(0,0,0)
def mat(n,c,r,e=0):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(*c,1);b['Roughness'].default_value=r;b['Emission Color'].default_value=(*c,1);b['Emission Strength'].default_value=e;return m
def quad(v,m):me=D.meshes.new('q');me.from_pydata(v,[],[(0,1,2,3)]);me.materials.append(m);o=D.objects.new('q',me);S.collection.objects.link(o);return o
g=mat('地',(.045,.045,.05),.3);nt=g.node_tree;n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.3;n.inputs['Detail'].default_value=9;r=nt.nodes.new('ShaderNodeMapRange');r.inputs[1].default_value=.42;r.inputs[2].default_value=.62;r.inputs[3].default_value=.08;r.inputs[4].default_value=.6
co=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(co.outputs['Object'],n.inputs['Vector']);nt.links.new(n.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Roughness'])
quad([(-40,-30,-.02),(40,-30,-.02),(40,30,-.02),(-40,30,-.02)],g)

b=mat('背景',(.5,.55,.62),1,1);nt=b.node_tree;co=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Location'].default_value=(0,0,-.12);mp.inputs['Scale'].default_value=(.085,1,.16);gr=nt.nodes.new('ShaderNodeTexGradient');gr.gradient_type='SPHERICAL'
nt.links.new(co.outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],gr.inputs[0]);ma=nt.nodes.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';ma.inputs[1].default_value=.75;ma.inputs[2].default_value=.05;nt.links.new(gr.outputs[1],ma.inputs[0]);nt.links.new(ma.outputs[0],nt.nodes['Principled BSDF'].inputs['Emission Strength'])
quad([(-40,16,-1),(40,16,-1),(40,16,24),(-40,16,24)],b)
def area(l,r,e,sx,sy,c=(1,1,1)):
    a=D.lights.new('a','AREA');a.shape='RECTANGLE';a.size=sx;a.size_y=sy;a.energy=e;a.color=c;o=D.objects.new('a',a);S.collection.objects.link(o);o.location=l;o.rotation_euler=(Vector(r)-Vector(l)).to_track_quat('-Z','Y').to_euler();return o
area((0,-3.0,5.2),(0,-1.8,.8),300,5,.8);area((-6,-4.6,2.0),(0,-2.4,.9),300,.5,3.5,(.8,.9,1));area((6.5,-2.5,2.4),(0,-1.5,.9),260,.6,4,(1,.85,.68));area((-1.6,-11,.7),(0,-2.7,.8),70,4,.35)
w=D.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.56,.64,1);w.node_tree.nodes['Background'].inputs[1].default_value=.10
c=D.cameras.new('c');o=D.objects.new('c',c);S.collection.objects.link(o);S.camera=o;o.location=(1.5,-8.6,.42);c.lens=56;o.rotation_euler=(Vector((.0,-2.4,1.06))-o.location).to_track_quat('-Z','Y').to_euler()
r=S.render;r.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=48;S.cycles.use_denoising=True;S.cycles.max_bounces=5;r.resolution_x,r.resolution_y=1400,1040;r.filepath=OUT;S.view_settings.view_transform='AgX';S.view_settings.exposure=.1;bpy.ops.render.render(write_still=True)
