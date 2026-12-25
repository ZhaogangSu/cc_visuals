import bpy,sys,os,time
k,fr,sp,w=sys.argv[sys.argv.index('--')+1:][:4]; s=bpy.context.scene; n=s.frame_end
F=[int(x) for x in fr.split(',')] if fr else [1+round((n-1)*i/5) for i in range(6)]
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(sp);s.cycles.use_adaptive_sampling=True;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.resolution_x=int(w);s.render.resolution_y=int(int(w)*9/16);s.render.resolution_percentage=100;s.render.use_persistent_data=True;s.render.image_settings.file_format='PNG';s.render.use_compositing=False;s.render.use_sequencer=False
s.cycles.max_bounces=6;s.cycles.transparent_max_bounces=24
D=f'/opt/t01/pv/{k}';os.makedirs(D,exist_ok=True);P=[]
for f in F:
    t=time.time();s.frame_set(f);p=f'{D}/{f:04d}.png';s.render.filepath=p;bpy.ops.render.render(write_still=True);P.append(p);print('PV',f,round(time.time()-t,1),flush=True)
import subprocess
out=f'/opt/t01/pv/{k}_x.jpg' if fr else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','preview',k+'.jpg')
c=min(3,len(P));r=-(-len(P)//c);a=[]
for p in P:a+=['-i',p]
W,Hh=int(w),int(int(w)*9/16)
lay='|'.join(f'{(i%c)*W}_{(i//c)*Hh}' for i in range(len(P)))
subprocess.run(['ffmpeg','-v','error','-y']+a+(['-filter_complex',''.join(f'[{i}]' for i in range(len(P)))+f'xstack=inputs={len(P)}:layout={lay}:fill=black'] if len(P)>1 else [])+['-frames:v','1','-q:v','3',out]);print('PV',os.path.abspath(out))
