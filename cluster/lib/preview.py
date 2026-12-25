"""Six-frame contact sheet + sanity checks, for the machine that writes the take (CPU ok).

  blender -b --factory-startup cluster/sets/X.blend --python-exit-code 1 -P cluster/takes/05-03/take.py -P cluster/lib/preview.py -- 05-03 [--frames 1,100,690] [--spp 16] [--size 180]

写 cluster/preview/05-03.jpg（6格，开头到结尾）。顺带检查：机位、帧数、画面动没动、太黑、缺贴图缺字体、外部文件、没烘焙的模拟、人体残留。
"""
import bpy,sys,os,argparse,json,time
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk,checks
A=argparse.ArgumentParser();A.add_argument('take');A.add_argument('--frames');A.add_argument('--spp',type=int,default=16);A.add_argument('--size',default='180')
a=A.parse_args(sys.argv[sys.argv.index('--')+1:]);J=tk.take(a.take);N=J['frames'];s=bpy.context.scene
bad=checks.scene(J)
r=s.render;r.engine='CYCLES';s.cycles.device='CPU';W,H=tk.SIZE[a.size];r.resolution_x,r.resolution_y,r.resolution_percentage=W,H,100;s.cycles.samples=min(a.spp,16);s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True
try:s.cycles.denoiser='OPENIMAGEDENOISE'
except Exception:pass
I=r.image_settings
if hasattr(I,'media_type'):I.media_type='IMAGE'
I.file_format='PNG';I.color_mode='RGB';I.color_depth='8';r.use_file_extension=False;r.use_persistent_data=True
F=[int(x) for x in a.frames.split(',')] if a.frames else [round(1+(N-1)*i/5) for i in range(6)]
T=os.path.join(tk.WORK,'preview',a.take);os.makedirs(T,exist_ok=True);G=[]
for f in F:
    p=os.path.join(T,f'{f:04d}.png');t=time.time();s.frame_set(f);r.filepath=p;bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(p,check_existing=False);w,h=im.size;x=np.empty(w*h*4,np.float32);im.pixels.foreach_get(x);G.append(x.reshape(h,w,4)[:,:,:3].copy());bpy.data.images.remove(im);print(f'[preview] frame {f} {time.time()-t:.1f}s',flush=True)
for (f,x) in zip(F,G):
    if x.mean()<.012:bad.append(f'第{f}帧几乎全黑（平均亮度 {x.mean():.3f}）')
for i in range(len(G)-1):
    d=np.abs(G[i]-G[i+1]).mean()
    if d<.004:bad.append(f'第{F[i]}帧到第{F[i+1]}帧画面几乎没变（差 {d:.4f}），说明里不许停住')
while len(G)%3:G.append(G[0]*0)
S=np.vstack([np.hstack(G[i:i+3]) for i in range(0,len(G),3)][::-1]);h,w=S.shape[:2];im=bpy.data.images.new('sheet',w,h);x=np.ones((h,w,4),np.float32);x[:,:,:3]=S;im.pixels.foreach_set(x.ravel());o=os.path.join(tk.C,'preview',a.take+'.jpg');os.makedirs(os.path.dirname(o),exist_ok=True);im.filepath_raw=o;im.file_format='JPEG';im.save()
print('[preview] wrote',o,'frames',F)
for b in bad:print('[preview] 注意',b)
print('[preview] 检查通过' if not bad else f'[preview] {len(bad)} 处要看一眼')
