
import bpy,sys,math
import numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];OUT,W,N,V=a[0],int(a[1]),int(a[2]),a[3]
S=bpy.context.scene;w=bpy.data.worlds.new('w');S.world=w;t=w.node_tree;bg=[n for n in t.nodes if n.type=='BACKGROUND'][0]
e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load('/home/user/vrcg/cluster/tex/pano_bridge.exr');t.links.new(e.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=float(a[4]) if len(a)>4 else 1.
def area(loc,to,size,e,col):
    l=bpy.data.lights.new('L','AREA');l.size=size;l.energy=e;l.color=col;o=bpy.data.objects.new('L',l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
def em(loc,r,c,s):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc);m=bpy.data.materials.new('E');nt=m.node_tree;nt.nodes.clear();x=nt.nodes.new('ShaderNodeEmission');x.inputs[0].default_value=(*c,1);x.inputs[1].default_value=s;q=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(x.outputs[0],q.inputs[0]);bpy.context.object.data.materials.append(m)
area((-.55,.10,.30),(0,0,0),.10,.9,(1,.62,.30));area((.35,-.45,.25),(0,-.03,.03),.12,1.6,(1,.55,.22));area((.4,.5,.35),(0,0,0),.3,.25,(.6,.75,1))
em((-.15,3.0,.12),.018,(1,.6,.25),260);em((.35,3.3,.05),.012,(1,.05,.03),120);em((-.55,3.6,.2),.02,(.8,.9,1),160)
bpy.ops.mesh.primitive_cylinder_add(radius=.28,depth=1.9,location=(0,2.6,-.35),rotation=(math.pi/2,0,0));m=bpy.data.materials.new('铜');p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.55,.30,.12,1);p.inputs['Metallic'].default_value=1;p.inputs['Roughness'].default_value=.25;bpy.context.object.data.materials.append(m)
area((.5,2.2,.5),(0,2.3,-.1),.15,6,(1,.7,.4))
VW={'A':((.10,.385,-.017),(.004,0,.002),75,None),'B':((.24,.22,.16),(.0,-.05,.022),60,None),'C':((-.02,.30,-.01),(.085,.0,-.013),100,None),'D':((-.10,.24,-.10),(.0,-.02,-.02),75,None),'E':((-.30,-.30,.10),(0,-.06,.02),60,None),'F':((.02,.34,.0),(-.01,.0,-.036),100,None)}
r=S.render;S.render.engine='CYCLES';c=S.cycles;c.samples=N;c.use_denoising=True;c.use_adaptive_sampling=False;c.max_bounces=6;r.resolution_x=W;r.resolution_y=W*9//16;r.resolution_percentage=100
cd=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cd);S.collection.objects.link(co);S.camera=co;cd.clip_start=.01;ims=[]
r.image_settings.file_format='PNG'
for v in V:
    l,to,f,_=VW[v];l,to=Vector(l),Vector(to);co.location=l;co.rotation_euler=(to-l).to_track_quat('-Z','Y').to_euler();cd.lens=f;cd.dof.use_dof=True;cd.dof.focus_distance=(to-l).length;cd.dof.aperture_fstop=11
    r.filepath=f'{OUT}.{v}.png';bpy.ops.render.render(write_still=True);i=bpy.data.images.load(r.filepath);q=np.empty(W*r.resolution_y*4,np.float32);i.pixels.foreach_get(q);ims.append(q.reshape(r.resolution_y,W,4))
A=np.concatenate(ims[::-1],0);i=bpy.data.images.new('o',W,A.shape[0]);i.pixels.foreach_set(A.ravel());i.filepath_raw=OUT;i.file_format='PNG';i.save()
