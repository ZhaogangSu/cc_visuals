"""render script"""
import bpy,sys,os,math
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','lib'));import s03,can_fx
OUT,VW,W,SP=sys.argv[sys.argv.index('--')+1:][:4];W=int(W);S=s03.scene(600);v=S.view_settings;v.view_transform='AgX';v.look='AgX - Medium High Contrast';v.exposure=2.1
root,O=can_fx.swap();print(can_fx.close(root,508,565))
VS=dict(front=(500,(-.10,-.50,.17),(.0,0,.075),75),mouth=(500,(-.16,-.40,.27),(-.004,0,.120),75),lid=(600,(-.14,-.40,.27),(.0,0,.115),75),seam=(600,(-.40,-.32,.13),(0,0,.075),75),macro=(500,(-.08,-.22,.25),(-.012,0,.13),75),act=(530,(-.12,-.5,.17),(.01,0,.10),62),act2=(549,(-.12,-.5,.17),(.01,0,.10),62))
c=S.cycles;S.render.engine='CYCLES';c.device='CPU';c.samples=int(SP);c.use_adaptive_sampling=False;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=8;c.sample_clamp_indirect=4;c.caustics_reflective=c.caustics_refractive=False
S.render.resolution_x,S.render.resolution_y,S.render.resolution_percentage=W,W*9//16,100;S.render.image_settings.file_format='PNG';P=[]
cd=bpy.data.cameras.new('T');co=bpy.data.objects.new('T',cd);S.collection.objects.link(co);S.camera=co
for n in VW.split(','):
    f,p,l,z=VS[n];S.frame_set(f);b=root.matrix_world.translation;co.location=b+Vector(p);co.rotation_euler=(Vector(l)-Vector(p)).to_track_quat('-Z','Y').to_euler();cd.lens=z;cd.clip_start=.01;d=(Vector(l)-Vector(p)).length
    cd.dof.use_dof=True;cd.dof.focus_distance=d-.035;cd.dof.aperture_fstop=11;S.render.filepath=OUT[:-4]+'_'+n+'.png';bpy.ops.render.render(write_still=True)
import shutil;shutil.copy(S.render.filepath,OUT)
