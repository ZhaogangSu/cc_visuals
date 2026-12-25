
import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];sys.path.insert(0,R+'/cluster/parts');import bpy,math
from mathutils import Vector as V
D=bpy.data
for o in list(D.objects):D.objects.remove(o)
for c in list(D.collections):D.collections.remove(c)
D.orphans_purge(do_recursive=True);S=bpy.context.scene;S.frame_start=1;S.frame_end=190;S.render.fps=30;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=2.25
import duck;duck.window(power=.45)
def mat(n,c,r):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs[0].default_value=(*c,1);b.inputs['Roughness'].default_value=r;return m
def q(n,v,m):
    me=D.meshes.new(n);me.from_pydata(v,[],[(0,1,2,3)]);me.materials.append(m);o=D.objects.new(n,me);S.collection.objects.link(o)
T=mat('瓷砖',(.62,.60,.53),.25);t=T.node_tree;br=t.nodes.new('ShaderNodeTexBrick');br.inputs['Scale'].default_value=1;br.inputs['Brick Width'].default_value=.3;br.inputs['Row Height'].default_value=.1;br.inputs['Mortar Size'].default_value=.003;br.inputs[1].default_value=(.25,.20,.135,1);br.inputs[2].default_value=(.29,.235,.155,1);br.inputs[3].default_value=(.04,.03,.02,1);uv=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs[2].default_value=(math.pi/2,0,0);t.links.new(uv.outputs['Object'],mp.inputs[0]);t.links.new(mp.outputs[0],br.inputs[0]);t.links.new(br.outputs[0],t.nodes['Principled BSDF'].inputs[0])
q('后墙',[(-2.8,3.6,0),(2.8,3.6,0),(2.8,3.6,3),(-2.8,3.6,3)],T);q('左',[(-1.82,0,0),(-1.82,3.6,0),(-1.82,3.6,3),(-1.82,0,3)],T);q('右',[(2.8,0,0),(2.8,3.6,0),(2.8,3.6,3),(2.8,0,3)],T);q('顶',[(-2.8,0,3),(2.8,0,3),(2.8,3.6,3),(-2.8,3.6,3)],T);W=mat('外墙',(.09,.075,.06),.6);q('裙',[(-1.82,-.03,0),(1.82,-.03,0),(1.82,-.03,.8),(-1.82,-.03,.8)],W);q('楣',[(-6,-.05,2.62),(6,-.05,2.62),(6,-.05,5),(-6,-.05,5)],W);q('左墙',[(-6,-.05,0),(-1.82,-.05,0),(-1.82,-.05,3),(-6,-.05,3)],W)
g=mat('雪泥_雪',(.5,.52,.56),.5);t=g.node_tree;n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2.2;n.inputs['Detail'].default_value=8;r=t.nodes.new('ShaderNodeMapRange');r.inputs[1].default_value=.45;r.inputs[2].default_value=.55;r.inputs[3].default_value=.08;r.inputs[4].default_value=.6;b=t.nodes['Principled BSDF'];t.links.new(n.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Roughness']);mx=t.nodes.new('ShaderNodeMapRange');mx.inputs[1].default_value=.45;mx.inputs[2].default_value=.55;mx.inputs[3].default_value=.03;mx.inputs[4].default_value=.6;t.links.new(n.outputs[0],mx.inputs[0]);t.links.new(mx.outputs[0],b.inputs[0]);bp=t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.03;t.links.new(n.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
q('地',[(-9,-9,.2),(9,-9,.2),(9,-.05,.2),(-9,-.05,.2)],g)
S.world=S.world or D.worlds.new('W');S.world.use_nodes=True
for x in S.world.node_tree.nodes:
    if x.type=='BACKGROUND':x.inputs[0].default_value=(.10,.16,.30,1);x.inputs[1].default_value=.02
l=D.lights.new('街灯','SPOT');l.energy=90;l.color=(1,.62,.30);l.spot_size=1.6;l.shadow_soft_size=.1;o=D.objects.new('街灯',l);S.collection.objects.link(o);o.location=(-5,-6,7);o.rotation_euler=(V((-2,-1,0))-o.location).to_track_quat('-Z','Y').to_euler()
C=D.cameras.new('CAM');cam=D.objects.new('CAM',C);S.collection.objects.link(cam);S.camera=cam;C.dof.use_dof=True;cam.rotation_mode='QUATERNION';C.clip_start=.02
SH=[(100,(1.20,-.24,1.74),(1.385,.44,2.03),75,6.3,.80),(110,(.62,-.36,1.98),(.555,.44,2.225),75,6.3,.80),(120,(.25,-.56,1.17),(.40,.33,1.015),50,6.3,.86),(130,(3.4,-2.05,.80),(1.0,.3,1.86),60,4.5,3.4),(140,(1.72,-.62,1.10),(1.45,.30,.99),62,6.3,.80),(150,(-1.1,-.42,1.85),(-1.38,.44,2.05),75,6.3,.9),(160,(.9,-.62,1.95),(1.28,.44,1.93),50,5.6,1.05),(170,(.55,-3.7,1.42),(.02,.3,1.76),33,5.6,4.1),(180,(1.95,-1.15,1.52),(1.08,.46,2.05),42,6.3,1.75)]
for f,p,l,le,fs,fo in SH:
    cam.location=p;cam.rotation_quaternion=(V(l)-V(p)).to_track_quat('-Z','Y');C.lens=le;C.dof.aperture_fstop=fs;C.dof.focus_distance=fo
    for k in('location','rotation_quaternion'):cam.keyframe_insert(k,frame=f-5)
    C.keyframe_insert('lens',frame=f-5);C.dof.keyframe_insert('aperture_fstop',frame=f-5);C.dof.keyframe_insert('focus_distance',frame=f-5)
duck._ease(cam,'CONSTANT');duck._ease(C,'CONSTANT')
