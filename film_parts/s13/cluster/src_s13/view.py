"""render script"""
import bpy,math,os,sys,random
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;D=bpy.data;O='/root/w/ext/crates/out/'
def load(n):
    with D.libraries.load(O+n+'.blend') as (a,b):b.meshes=[m for m in a.meshes if m.startswith('菜筐_')]
def ob(n,at,rz=0,rot=None,col=(.62,.155,.012,1)):
    o=D.objects.new(n,D.meshes[n]);S.collection.objects.link(o);o.location=at;o.rotation_euler=rot or(0,0,rz);o.color=col;return o
def light(at,to,size,e,c=(1,1,1)):
    l=D.lights.new('l','AREA');l.size=size;l.energy=e;l.color=c;o=D.objects.new('l',l);S.collection.objects.link(o);o.location=at;o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler()
def cam(at,to,mm,fs,foc=None):
    c=D.cameras.new('c');c.lens=mm;c.dof.use_dof=True;c.dof.aperture_fstop=fs;c.dof.focus_distance=(Vector(foc or to)-Vector(at)).length;c.clip_start=.01;o=D.objects.new('c',c);S.collection.objects.link(o);o.location=at;o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler();o.keyframe_insert('location',frame=1);S.camera=o;return o
me=D.meshes.new('g');me.from_pydata([(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[],[(0,1,2,3)]);m=D.materials.new('g');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.16,.155,.145,1);me.materials.append(m);S.collection.objects.link(D.objects.new('g',me))
w=D.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.03,.035,.04,1)
S.view_settings.view_transform='AgX'
light((.9,1.4,1.5),(0,0,.1),.35,38,(.90,1,.94));light((-1.6,-1.2,1.1),(0,0,.1),1.2,9,(1,.86,.68))
