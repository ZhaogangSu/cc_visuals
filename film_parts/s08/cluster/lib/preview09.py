"""render script"""
import bpy,sys,os,time,runpy
a=sys.argv[sys.argv.index('--')+1:];t=time.time();runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hero_local.py'));runpy.run_path(a[0],run_name='__main__');S=bpy.context.scene;R=S.render
import json;n=json.load(open(os.path.join(os.path.dirname(a[0]),'take.json')))['frames'];assert S.frame_end==n and S.frame_start==1,('帧数不对',S.frame_end,n)
F=[int(x) for x in a[2].split(',')] if len(a)>2 and a[2] else [1+round((n-1)*i/5) for i in range(6)];w=int(a[4]) if len(a)>4 else 320
C=S.cycles;R.engine='CYCLES';C.device='CPU';C.samples=int(a[3]) if len(a)>3 else 16;C.use_adaptive_sampling=False;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.denoising_use_gpu=False;R.compositor_device='CPU';R.resolution_x,R.resolution_y=960,540;R.resolution_percentage=round(w/9.6);R.use_persistent_data=True;R.image_settings.file_format='JPEG' ;os.makedirs(a[1],exist_ok=True)
print('时 建',round(time.time()-t,1),flush=True)
for f in F:
    t=time.time();S.frame_set(f);R.filepath=f'{a[1]}/{f:04d}.jpg';bpy.ops.render.render(write_still=True);print('时 帧',f,round(time.time()-t,1),flush=True)
