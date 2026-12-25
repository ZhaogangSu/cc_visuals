"""render script"""
import bpy,sys,os,json
a=sys.argv[sys.argv.index('--')+1:];out=a[0];S=bpy.context.scene;N=S.frame_end;q=a[1] if len(a)>1 else '6';W=int(a[2]) if len(a)>2 else 320
F=[int(x) for x in q.split(',')] if ',' in q or int(q)>12 or int(q)==1 else [round(1+(N-1)*i/(int(q)-1)) for i in range(int(q))]
S.render.engine='CYCLES';c=S.cycles;c.device='CPU';c.samples=16;c.use_denoising=True;c.use_adaptive_sampling=False;c.max_bounces=5;S.render.resolution_x=W;S.render.resolution_y=W*9//16;S.render.resolution_percentage=100;S.render.use_persistent_data=True;S.render.threads_mode='FIXED';S.render.threads=3
im=S.render.image_settings;im.file_format='PNG';T=[]
for f in F:
    S.frame_set(f);p=f'{out}.{f:05d}.png';S.render.filepath=p;bpy.ops.render.render(write_still=True);T.append(p)
import subprocess
LP=os.path.join(os.path.dirname(os.path.abspath(__file__)),'look_post.py')
for i,p in enumerate(T):subprocess.run(['python3',LP,p,p+'.jpg'],check=True);os.remove(p);T[i]=p+'.jpg'
n=len(T);cols=3 if n>4 else min(n,2);rows=-(-n//cols);L=[]
for p in T:L+=['-i',p]
fc=''.join(f'[{i}:v]' for i in range(n))+f'xstack=inputs={n}:fill=black:layout='+'|'.join('+'.join(['w0']*(i%cols)) .replace('','') +('0' if i%cols==0 else '')+'_'+('0' if i//cols==0 else '+'.join(['h0']*(i//cols))) for i in range(n))
subprocess.run(['ffmpeg','-y','-loglevel','error']+L+(['-filter_complex',fc] if n>1 else [])+['-frames:v','1','-q:v','3',out],check=True)
for p in T:os.remove(p)
print('PREVIEW',out,'frames',F,flush=True)
