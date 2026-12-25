"""render script"""
import bpy,sys,os,time,argparse,json,socket
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk
A=argparse.ArgumentParser();A.add_argument('take');A.add_argument('--res',default=os.environ.get('RES','540'));A.add_argument('--frames');A.add_argument('--force',action='store_true');A.add_argument('--still',type=int)
a=A.parse_args(sys.argv[sys.argv.index('--')+1:]);J=tk.take(a.take);N=J['frames'];s=bpy.context.scene;E=os.environ.get
def log(*x):print('[render]',a.take,*x,flush=True)
if not s.camera:log('ERROR no camera');sys.exit(2)

def device():
    want=E('DEVICE','').upper();P=bpy.context.preferences.addons['cycles'].preferences
    for t in ([want] if want else ['OPTIX','CUDA','HIP','ONEAPI','METAL']):
        if t=='CPU':break
        try:P.compute_device_type=t;P.refresh_devices() if hasattr(P,'refresh_devices') else P.get_devices()
        except Exception:continue
        D=[d for d in P.devices if d.type==t]
        if D:
            for d in P.devices:d.use=d.type==t
            s.cycles.device='GPU';log('device',t,', '.join(d.name for d in D));return t
    if want!='CPU' and E('ALLOW_CPU')!='1':
        log('ERROR no GPU found on',socket.gethostname(),'- set ALLOW_CPU=1 to render on CPU / 这台机器没找到显卡，确定要用 CPU 就设 ALLOW_CPU=1');sys.exit(3)
    s.cycles.device='CPU';log('device CPU (slow)');return 'CPU'
r=s.render;r.engine='CYCLES';dev=device();c=s.cycles
r.resolution_x,r.resolution_y=tk.SIZE[a.res];r.resolution_percentage=100;r.pixel_aspect_x=r.pixel_aspect_y=1;r.fps=30;r.fps_base=1;r.use_border=False
s.frame_start,s.frame_end=1,N;s.render.use_multiview=False
c.samples=int(E('SAMPLES') or J.get('samples') or {'180':16,'540':256}.get(a.res,192));c.use_adaptive_sampling=True;c.adaptive_threshold=float(E('NOISE','0.015'));c.adaptive_min_samples=min(32,c.samples)
c.use_animated_seed=True;c.seed=int(tk.key(a.take)[0]*1000+tk.key(a.take)[1])
c.use_denoising=E('DENOISE','1')=='1'
if c.use_denoising:
    try:c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.denoising_prefilter='ACCURATE';c.denoising_use_gpu=dev!='CPU'
    except Exception as e:log('denoiser setting skipped:',e)
r.use_persistent_data=True;r.use_simplify=False;r.film_transparent=False;r.use_file_extension=False;r.use_overwrite=True;r.use_placeholder=False;r.use_stamp=False
fmt=E('FORMAT','PNG').upper();I=r.image_settings
if hasattr(I,'media_type'):I.media_type='IMAGE'
I.file_format=fmt;I.color_mode='RGB';ext='jpg' if fmt=='JPEG' else 'png'
if fmt=='PNG':I.color_depth='8';I.compression=30
else:I.quality=97
r.dither_intensity=1.0
if s.render.use_sequencer and s.sequence_editor and len(getattr(s.sequence_editor,'strips',[]) or [])>0:r.use_sequencer=False

lo,hi=(map(int,a.frames.split('-')) if a.frames and '-' in a.frames else (int(a.frames),)*2 if a.frames else (1,N))
if a.still:lo=hi=a.still
F=[f for f in range(lo,min(hi,N)+1) if a.force or not tk.find(a.res,a.take,f)]
log(f'{a.res}p {c.samples} spp frames {lo}-{hi}, {len(F)} to do');D=os.path.dirname(tk.frame(a.res,a.take,1));os.makedirs(D,exist_ok=True);os.makedirs(os.path.join(tk.WORK,'stats'),exist_ok=True)
for f in F:
    if not a.force and tk.find(a.res,a.take,f):continue
    t=time.time();o=tk.frame(a.res,a.take,f,ext);tmp=os.path.join(D,f'.tmp_{f:04d}_{socket.gethostname()}_{os.getpid()}.{ext}')
    s.frame_set(f);r.filepath=tmp;bpy.ops.render.render(write_still=True)
    if not tk.good(tmp):log('ERROR bad file for frame',f);sys.exit(4)
    os.replace(tmp,o);d=time.time()-t;log(f'frame {f}/{N} {d:.1f}s')
    with open(os.path.join(tk.WORK,'stats',f'{a.take}_{a.res}.csv'),'a') as h:h.write(f'{f},{d:.2f},{dev},{socket.gethostname()}\n')
log('done')
