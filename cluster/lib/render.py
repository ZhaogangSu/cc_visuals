"""Render one take: claims small runs of frames, skips what is already there, keeps going until the take has none left.
Started by film.py. By hand:
  blender -b --factory-startup cluster/sets/X.blend --python-exit-code 1 -P cluster/takes/05-03/take.py -P cluster/lib/render.py -- 05-03 --res 540
Frames are written to a temp name and renamed when complete, so stopping at any moment is safe.
Exit codes: 0 fine, 2 the take is broken, 3 no such device, 4 render failed, 5 out of memory
"""
import bpy,sys,os,time,argparse,json,socket
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk
A=argparse.ArgumentParser();A.add_argument('take');A.add_argument('--res',default='540');A.add_argument('--frames',help='1,3,5-20');A.add_argument('--half',action='store_true');A.add_argument('--part',default='1/1')
A.add_argument('--spp',type=int);A.add_argument('--device',default='auto');A.add_argument('--index',type=int,default=0);A.add_argument('--threads',type=int,default=0);A.add_argument('--out');A.add_argument('--level',type=int,default=0);A.add_argument('--owner',default='');A.add_argument('--no-claim',action='store_true');A.add_argument('--jpg',action='store_true')
a=A.parse_args(sys.argv[sys.argv.index('--')+1:]);T0=time.time();J=tk.take(a.take);N=J['frames'];s=bpy.context.scene
def log(*x):print('[render]',a.take,*x,flush=True)
if not s.camera:log('ERROR no camera');sys.exit(2)

# ---- device ----
def device():
    if a.device=='CPU':return 'CPU'
    P=bpy.context.preferences.addons['cycles'].preferences
    for t in ([a.device] if a.device!='auto' else tk.GPU):
        D=tk.devices(P,t)
        if D:
            k=D[min(a.index,len(D)-1)] if a.index>=0 else None
            for d in P.devices:d.use=(d==k) if k else d.type==t      # one card per process
            s.cycles.device='GPU';log('device',t,k.name if k else 'all');return t
    if a.device!='auto':log('ERROR no',a.device);sys.exit(3)
    return 'CPU'
r=s.render;r.engine='CYCLES';dev=device();c=s.cycles;gpu=dev!='CPU'
if not gpu:c.device='CPU'
if a.threads:r.threads_mode='FIXED';r.threads=a.threads
r.resolution_x,r.resolution_y=tk.SIZE[a.res];r.resolution_percentage=100;r.pixel_aspect_x=r.pixel_aspect_y=1;r.fps=30;r.fps_base=1;r.use_border=False;r.use_multiview=False
s.frame_start,s.frame_end=1,N
spp=c.samples=max(1,int((a.spp or tk.spp(a.res,gpu))*min(4,max(.25,float(J.get('spp_mul',1))))))       # take.json may ask for more: "spp_mul":2;c.use_adaptive_sampling=spp>=64
if c.use_adaptive_sampling:c.adaptive_threshold=.012;c.adaptive_min_samples=48
k=tk.key(a.take);c.use_animated_seed=True;c.seed=k[0]*1000+k[1]
c.use_denoising=True
try:c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.denoising_prefilter='ACCURATE';c.denoising_quality='HIGH' if gpu or spp>=64 else 'BALANCED';c.denoising_use_gpu=gpu
except Exception as e:log('denoiser setting skipped:',e)
r.use_persistent_data=a.level<1;r.film_transparent=False;r.use_file_extension=False;r.use_overwrite=True;r.use_placeholder=False;r.use_stamp=False
r.use_simplify=False
if a.level:      # ran out of memory before: smaller textures
    r.use_simplify=True;r.simplify_subdivision_render=6;c.texture_limit_render={1:'2048',2:'1024'}.get(a.level,'1024');log('LOW MEMORY level',a.level,'textures limited to',c.texture_limit_render)
I=r.image_settings
if hasattr(I,'media_type'):I.media_type='IMAGE'
ext='jpg' if a.jpg else 'png';I.file_format='JPEG' if a.jpg else 'PNG';I.color_mode='RGB'
if a.jpg:I.quality=95
else:I.color_depth='16';I.compression=15      # 16 bit: the film look is applied later, in assemble.py
r.dither_intensity=1.0 if a.jpg else 0.0
if s.sequence_editor and len(getattr(s.sequence_editor,'strips',[]) or [])>0:r.use_sequencer=False

# ---- which frames ----
O=a.out or os.path.join(tk.OUT,a.res);D=os.path.join(O,a.take);os.makedirs(D,exist_ok=True);path=lambda f:os.path.join(D,f'{a.take}_{f:04d}.{ext}')
have=lambda f:any(tk.good(os.path.join(D,f'{a.take}_{f:04d}.{e}')) for e in('png','jpg'))
def runs():
    if a.frames:
        yield None,[f for x in a.frames.split(',') for f in (range(int(x.split('-')[0]),int(x.split('-')[-1])+1)) if f<=N];return
    for i,F in tk.chunks(a.take,N,a.half,a.part):
        F=[f for f in F if not have(f)]
        if not F:continue
        if a.no_claim:yield None,F;continue
        q=tk.claim(a.res,a.take,i,a.owner)
        if q:
            try:yield q,F
            finally:tk.release(q)
os.makedirs(os.path.join(tk.WORK,'stats'),exist_ok=True);n=0;load=time.time()-T0
log(f'{a.res}p {spp} spp on {dev}')
for q,F in runs():
    for f in F:
        if have(f):continue
        t=time.time();tmp=os.path.join(D,f'.tmp_{f:04d}_{socket.gethostname()}_{os.getpid()}.{ext}')
        s.frame_set(f);r.filepath=tmp
        try:bpy.ops.render.render(write_still=True)
        except RuntimeError as e:
            m=str(e);log('ERROR frame',f,m[:300]);oom='memory' in m.lower()
            if q:tk.release(q)
            sys.exit(5 if oom else 4)
        if not tk.good(tmp):log('ERROR frame',f,'was not written');q and tk.release(q);sys.exit(4)
        os.replace(tmp,path(f));d=time.time()-t;n+=1;log(f'frame {f}/{N} {d:.1f}s')
        with open(os.path.join(tk.WORK,'stats',f'{a.take}.csv'),'a') as h:h.write(f'{a.res},{f},{d:.2f},{dev},{spp},{a.threads},{socket.gethostname()},{tk.rss():.2f},{int(n==1)}\n')
log(f'done, {n} frames')
