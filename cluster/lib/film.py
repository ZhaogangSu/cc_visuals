#!/usr/bin/env python3
"""Render the whole film on this machine. Started by ../run.sh; run.sh --help shows the options."""
import sys,os,argparse,subprocess as sp,threading,time,json,socket,shutil,signal,re,statistics as st
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk
A=argparse.ArgumentParser(prog='bash cluster/run.sh',formatter_class=argparse.RawDescriptionHelpFormatter,epilog='''examples
  bash cluster/run.sh --test            one frame per take, a page to look at, time estimate
  bash cluster/run.sh --draft           rough version of the whole film, to see it soon
  bash cluster/run.sh --half            every other frame first (15 pictures a second), whole film in half the time
  bash cluster/run.sh                   everything that is still missing, then the film
  bash cluster/run.sh 05 07-02          only scene 05 and take 07-02
  bash cluster/run.sh --res 1080
Stop with Ctrl-C at any time; the same command continues where it stopped.''')
A.add_argument('only',nargs='*',help='scenes (05) or takes (05-03); default all');A.add_argument('--test',action='store_true',help='one small frame per take');A.add_argument('--half',action='store_true',help='odd frames only');A.add_argument('--draft',action='store_true',help='rough version of the whole film first: 270p, few samples, 15 pictures a second')
A.add_argument('--res',default='540',choices=list(tk.SIZE));A.add_argument('--spp',type=int,help='samples per pixel');A.add_argument('--part',default='1/1',help='1/8 = first of 8 machines WITHOUT a shared disk')
A.add_argument('--cpu',action='store_true',help='ignore graphics cards');A.add_argument('--workers',type=int,help='Blender processes at once');A.add_argument('--threads',type=int,help='CPU threads per process');A.add_argument('--gpus',help='0,2 = use only these cards')
A.add_argument('--jpg',action='store_true',help='JPEG frames, about 1/5 of the disk space');A.add_argument('--no-video',action='store_true');a=A.parse_args()
if a.draft:a.res,a.half='270',not a.test
os.environ['CUDA_DEVICE_ORDER']='PCI_BUS_ID'      # same numbering as nvidia-smi
B=os.environ.get('BLENDER') or shutil.which('blender');ME=f'{socket.gethostname()}:{os.getpid()}';E=dict(os.environ);only=','.join(a.only);J=tk.pick(tk.takes(),only);N={j['take']:j['frames'] for j in J}
def say(*x):print(time.strftime('[%H:%M:%S]'),*x,flush=True)
if not J:sys.exit('no takes found / 没有找到要渲的镜')
if not re.fullmatch(r'\d+/\d+',a.part) or not 1<=int(a.part.split('/')[0])<=int(a.part.split('/')[1]):sys.exit('--part looks like 1/8')
for d in('logs','stats','claims'):os.makedirs(os.path.join(tk.WORK,d),exist_ok=True)

# ---- what have we got ----
def cores():
    n=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count()
    try:
        q,p=open('/sys/fs/cgroup/cpu.max').read().split()
        if q!='max':n=min(n,max(1,int(int(q)/int(p))))
    except Exception:pass
    return n
def ram():      # GB free
    v=1e9
    try:v=int(re.search(r'MemAvailable:\s+(\d+)',open('/proc/meminfo').read())[1])/1e6
    except Exception:
        try:v=os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')/1e9*.7
        except Exception:v=16
    try:v=min(v,(int(open('/sys/fs/cgroup/memory.max').read())-int(open('/sys/fs/cgroup/memory.current').read()))/1e9)
    except Exception:pass
    return v
NC=cores();dev=dict(type='CPU',names=[])
if not a.cpu:
    o=sp.run([B,'-b','--factory-startup','--python-exit-code','1','-P',os.path.join(tk.LIB,'devices.py')],capture_output=True,text=True,errors='replace').stdout;m=re.search(r'DEVICES (.*)',o)
    if m:dev=json.loads(m[1])
gpu=dev['type']!='CPU';G=[int(x) for x in a.gpus.split(',')] if a.gpus else list(range(len(dev['names'])))
if gpu and any(g>=len(dev['names']) for g in G):sys.exit(f"--gpus: cards are numbered 0 to {len(dev['names'])-1} / 显卡编号是 0 到 {len(dev['names'])-1}")
spp=a.spp or tk.spp(a.res,gpu);say(f"{socket.gethostname()}: {NC} CPU threads, {ram():.0f} GB free memory, "+(f"{len(G)} x {dev['type']} ({', '.join(sorted(set(dev['names'])))})" if gpu else 'no graphics card, using the CPU / 没有认到显卡，用 CPU 渲'))
say(f"{len(J)} takes, {sum(N.values())} frames, {sum(N.values())/1800:.1f} minutes; {tk.SIZE[a.res][0]}x{tk.SIZE[a.res][1]}, {spp} samples"+(', every other frame' if a.half else ''))

# ---- memory problems: remembered per take, next try is lighter ----
LV=os.path.join(tk.WORK,f'lowmem_{socket.gethostname()}.json');low=json.load(open(LV)) if os.path.exists(LV) else {};lock=threading.RLock();fails={};live={};stop=threading.Event();vmem={}
def lower(t,why):
    with lock:
        low[t]=dict(level=low.get(t,{}).get('level',0)+1,why=why);json.dump(low,open(LV,'w'),indent=1)
        say(f"{t}: out of memory, next try "+{1:'with 2K textures',2:'with 1K textures',3:'on the CPU'}.get(low[t]['level'],'gives up')+' / 显存不够，自动降一档')
def cmd(j,slot,threads,extra):
    t=j['take'];lv=low.get(t,{}).get('level',0);cpu=not gpu or lv>=3
    c=[B,'-b','--factory-startup',tk.blend(j),'--python-exit-code','1','-P',os.path.join(tk.LIB,'hero_local.py'),'-P',tk.script(j),'-P',os.path.join(tk.LIB,'render.py'),'--',t,'--res',a.res,'--spp',str(spp if not(cpu and gpu) else tk.spp(a.res,False)),'--device','CPU' if cpu else dev['type'],'--index',str(G[slot%len(G)] if gpu else 0),'--level',str(min(lv,2)),'--owner',f'{ME}:{slot}']
    if cpu and threads:c+=['--threads',str(threads)]
    if a.jpg:c.append('--jpg')
    return c+extra
def run(j,slot,threads,extra,log,pin=None):
    t=j['take'];L=os.path.join(tk.WORK,'logs',log)
    if not os.path.exists(tk.blend(j)):
        open(L,'w').write('missing set '+j['set']);return 2,L
    def pre():
        os.setpgrp()
        if pin:os.sched_setaffinity(0,pin)
    with open(L,'w') as f:
        p=sp.Popen(cmd(j,slot,threads,extra),stdout=f,stderr=sp.STDOUT,stdin=sp.DEVNULL,cwd=j['root'],preexec_fn=pre if os.name=='posix' else None)
        with lock:live[slot]=(p,t)
        while True:
            try:r=p.wait(20);break
            except sp.TimeoutExpired:
                q=time.time()-os.path.getmtime(L);v=[x['sec'] for x in tk.stats(t)[-40:]]
                if q>max(3600,25*max(v,default=0)):
                    say(f'{t}: no frame for {q/60:.0f} minutes, restarting it / 卡住了，重开')
                    with open(L,'a') as h:h.write('Error: hung, killed\n')
                    try:os.killpg(p.pid,signal.SIGKILL) if os.name=='posix' else p.kill()
                    except OSError:pass
                    r=p.wait();r=6;break
        with lock:live.pop(slot,None)
    for q in tk.mine(a.res,f'{ME}:{slot}'):
        if open(os.path.join(q,'who')).read()==f'{ME}:{slot}':tk.release(q)
    if r and r not in(2,3,5):
        x=open(L,errors='replace').read()[-6000:].lower()
        if 'out of memory' in x or 'out of gpu memory' in x or 'memory_allocation' in x or r==-9:r=5
    return r,L
def last(L):
    X=[l.strip() for l in open(L,errors='replace') if 'WARNING' not in l and 'script failed' not in l];x=[l for l in X if re.match(r'\[render\].*ERROR',l)] or [l for l in X if re.match(r'(\w+\.)*\w*(Error|Exception)\b',l)] or [l for l in X if re.search(r'Error|No such file|missing',l)]
    return x[-1][:240] if x else 'see log'
def beat():     # keeps this machine's claims alive; reads the cards' memory
    k=0
    while not stop.wait(3):
        k+=1
        if k%10==0:
            for q in tk.mine(a.res,ME+':'):
                try:os.utime(q)
                except OSError:pass
        if dev['type'] in('OPTIX','CUDA') and shutil.which('nvidia-smi'):
            try:
                v=[int(x) for x in sp.run(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10).stdout.split()]
                with lock:
                    for s,(p,t) in live.items():
                        g=G[s%len(G)]
                        if g<len(v):vmem[t]=max(vmem.get(t,0),v[g])
            except Exception:pass
threading.Thread(target=beat,daemon=True).start()
def space():return shutil.disk_usage(tk.OUT).free/1e9
def bye(*_):
    stop.set();say('stopping; run the same command again to continue / 停了，再跑同一条命令接着来')
    for p,_ in list(live.values()):
        try:os.killpg(p.pid,signal.SIGTERM) if os.name=='posix' else p.kill()
        except OSError:pass
    time.sleep(1)
    for q in list(tk.mine(a.res,ME+':')):tk.release(q)
    os._exit(130)
signal.signal(signal.SIGINT,bye);signal.signal(signal.SIGTERM,bye)

# ---- processes and threads ----
def order():    # logical CPUs, both threads of a core together, one socket after the other
    if not hasattr(os,'sched_getaffinity'):return None
    def k(c):
        try:b=f'/sys/devices/system/cpu/cpu{c}/topology/';return int(open(b+'physical_package_id').read()),int(open(b+'core_id').read()),c
        except Exception:return 0,c,c
    return sorted(os.sched_getaffinity(0),key=k)
CPUS=order()
def pins(n,t):return [CPUS[i*t:(i+1)*t] for i in range(n)] if CPUS and len(CPUS)>=n*t and NC==len(CPUS) else [None]*n
def need():     # GB per process, from what earlier runs used
    v=[]
    for j in J:
        for r in tk.stats(j['take']):v.append(r['rss'])
    return max(3,(sorted(v)[int(len(v)*.9)] if v else 5)*1.15)
def par(jobs):      # run [(j,slot,threads,extra,log,pin)] together
    R=[None]*len(jobs);T=[]
    for i,x in enumerate(jobs):
        h=threading.Thread(target=lambda i=i,x=x:R.__setitem__(i,run(*x)));h.start();T.append(h)
    for h in T:h.join()
    return R
def tune():     # CPU: how many processes x threads is fastest? Measured on real frames of the film, which are kept.
    if a.workers or a.threads:
        w=a.workers or max(1,NC//a.threads);return w,a.threads or max(1,NC//w)
    if NC<16:return 1,NC
    p=os.path.join(tk.WORK,f'tune_{socket.gethostname()}.json')
    if os.path.exists(p):
        x=json.load(open(p))
        if x['cores']==NC:return x['workers'],x['threads']
    mem=int(ram()*.85/need()) or 1;C=[(min(NC//t,mem),t) for t in(8,12,16,24,32,64) if NC//t>=1];C=[c for i,c in enumerate(C) if c[0]*c[1]>=NC*.4] or [(max(1,min(mem,NC//16)),NC//max(1,min(mem,NC//16)))]
    ok=[j for j in J if not low.get(j['take']) and j['frames']>200] or J;best=None;say('CPU speed test, a few minutes, frames are kept / 先试哪种开法最快，渲出来的帧不浪费')
    for w,t in C:
        j=ok[0];M=[f for f in tk.missing(a.res,j['take'],j['frames']) if f%2][:w*3]
        if len(M)<w*3:break
        t0=time.time();R=par([(j,i,t,['--frames',','.join(map(str,M[i*3:i*3+3]))],f'tune_{w}x{t}_{i}.log',pins(w,t)[i]) for i in range(w)])
        if any(r[0] for r in R):say('  test take failed:',last(R[0][1]));ok=ok[1:] or ok;continue
        v=[r['sec'] for r in tk.stats(j['take']) if r['threads']==t and r['frame'] in M and not r['first']];s=w/st.mean(v);say(f'  {w} processes x {t} threads: {s*3600:.0f} frames an hour')
        if best and s<best[0]*.9:break
        if not best or s>best[0]:best=(s,w,t)
    if not best:w=max(1,min(mem,NC//12));return w,NC//w
    json.dump(dict(cores=NC,workers=best[1],threads=best[2]),open(p,'w'));return best[1],best[2]

# ---- video ----
def ffmpeg_ok():
    if a.no_video:return False
    p=os.path.join(tk.LIB,'assemble.py');return os.path.exists(p) and sp.run([sys.executable,p,'--check-tools']).returncode==0
vlock=threading.Lock();made=set()
def video(sc=None):
    with vlock:
        k=sc or 'film'
        if k in made or not VID:return
        q=tk.claim(a.res,'video_'+k+('_half' if a.half else ''),0,f'{ME}:video')
        if not q:return
        L=os.path.join(tk.WORK,'logs',f'video_{k}.log')
        with open(L,'w') as f:r=sp.run([sys.executable,os.path.join(tk.LIB,'assemble.py'),a.res]+(['--scenes',sc] if sc else [])+(['--half'] if a.half else []),stdout=f,stderr=sp.STDOUT,cwd=tk.ROOT).returncode
        tk.release(q);made.add(k);h='_half' if a.half else ''
        say((f'scene {sc} -> cluster/out/scenes/{sc}_{a.res}{h}.mp4' if sc else f'FILM -> cluster/out/The_Under-ground_{a.res}{h}.mp4') if r==0 else f'video {k} failed, see {L}: {last(L)}')
allN={j['take']:j['frames'] for j in tk.takes()};done=set()
def left(t,mine=True):
    if t in done:return []
    M=set(tk.missing(a.res,t,allN[t]));F=[f for _,c in tk.chunks(t,allN[t],a.half,a.part if mine else '1/1') for f in c if f in M]
    if not F and (not mine or a.part=='1/1'):done.add(t)
    return F
def scenes():
    if a.part!='1/1':return
    for sc in sorted({t[:2] for t in N}):
        if sc not in made and all(not left(t,False) for t in allN if t[:2]==sc):video(sc)

# ---- test: one frame per take ----
def test():
    O=os.path.join(tk.OUT,'test_'+a.res);W,T=(len(G),0) if gpu else ((a.workers or max(1,min(NC//8,int(ram()*.8/need()) or 1))),None);T=T if gpu else (a.threads or max(1,NC//W));Q=list(J);R={}
    if a.part!='1/1':sys.exit('--test is for one machine')
    def w(i):
        while not stop.is_set():
            with lock:
                if not Q:return
                j=Q.pop(0)
            t=j['take'];f=(j['frames']+1)//2;im=os.path.join(O,t,f'{t}_{f:04d}.'+('jpg' if a.jpg else 'png'))
            for _ in range(4):
                if tk.good(im):os.unlink(im)
                r,L=run(j,i,T,['--frames',str(f),'--no-claim','--out',O],f'test_{t}.log')
                if r==5 and gpu and low.get(t,{}).get('level',0)<3:lower(t,last(L));continue
                break
            s=next((x['sec'] for x in reversed(tk.stats(t)) if x['frame']==f),None) if r==0 else None;R[t]=dict(img=im,sec=s,err='' if r==0 else last(L),frame=f)
            say(f"{t} "+(f"{s:.1f}s"+(f", {vmem[t]/1024:.1f} GB card memory" if t in vmem else '') if r==0 else 'FAILED '+R[t]['err']))
    H=[threading.Thread(target=w,args=(i,)) for i in range(W)];[h.start() for h in H];[h.join() for h in H]
    ok=[x for x in R.values() if x['sec']];tot=sum(R[t]['sec']*n for t,n in N.items() if t in R and R[t]['sec']);bad=[t for t in R if not R[t]['sec']]
    if ok and bad:tot*=sum(N.values())/max(1,sum(N[t] for t in R if R[t]['sec']))
    h=tot/W/3600;msg=f'{len(ok)}/{len(J)} takes fine; whole selection about {h:.1f} hours on this machine at {a.res}p, {spp} samples (a bit less in practice, loading happens once per take); --half takes half'+(' (as the --draft version: half of that)' if a.draft else '')
    json.dump({t:dict(R[t],img=os.path.relpath(R[t]['img'],tk.C),vram_mb=vmem.get(t)) for t in sorted(R,key=tk.key)},open(os.path.join(O,'test.json'),'w'),ensure_ascii=False,indent=1)
    with open(os.path.join(O,'index.html'),'w',encoding='utf-8') as f:
        f.write('<!doctype html><meta charset=utf-8><title>The Under-ground, test</title><style>body{background:#111;color:#ccc;font:14px sans-serif;margin:20px}div{display:inline-block;width:31%;min-width:300px;margin:0 1% 18px 0;vertical-align:top}img{width:100%}b{color:#fff}i{color:#f66}</style><p>'+msg+'<p>')
        for j in sorted(J,key=lambda j:tk.key(j['take'])):
            t=j['take'];x=R.get(t,{});f.write(f"<div>"+(f"<img src='{t}/{os.path.basename(x['img'])}'>" if x.get('sec') else f"<i>{x.get('err','not run')}</i>")+f"<br><b>{t}</b> frame {x.get('frame')}/{j['frames']}, {x.get('sec') or 0:.1f}s{', %.1f GB'%(vmem[t]/1024) if t in vmem else ''}<br>{j.get('note','')}</div>\n")
    say(msg);say('look at / 看这里：',os.path.join(O,'index.html'))
    V=sorted(((R[t]['sec'],t) for t in R if R[t]['sec']),reverse=True)
    if len(V)>3:
        say('slowest takes, seconds per frame and hours for the take / 最慢的镜（每帧几秒，整镜几小时）:')
        for s,t in V[:12]:say(f"  {t}  {s:.1f}s  {s*N[t]/W/3600:.1f}h  ({100*s*N[t]/max(1e-9,sum(x*N[y] for x,y in V)):.0f}% of everything)")
    for t in bad:say('FAILED',t,R[t]['err'])
    os._exit(1 if bad else 0)
if a.test:test()

# ---- everything ----
VID=ffmpeg_ok()
if gpu:W,T=(a.workers or len(G)),0
else:W,T=tune();say(f'{W} Blender processes x {T} threads')
os.makedirs(tk.OUT,exist_ok=True);P=pins(W,T) if not gpu else [None]*W;t00=time.time();n0=sum(len(left(t)) for t in N);bad={};code={}
MB=tk.SIZE[a.res][0]*tk.SIZE[a.res][1]/1e6*(.45 if a.jpg else 5.2);GB=n0*MB/1e3;say(f'{n0} frames to do, about {GB:.0f} GB of disk; {space():.0f} GB free'+('' if space()>GB*1.05 else '   <- NOT ENOUGH, --jpg needs a tenth / 不够，加 --jpg 只要十分之一'))
if a.part!='1/1':say(f'part {a.part}: {n0} frames for this machine')
def choose():
    C=tk.claimed(a.res)
    with lock:
        busy={}
        for _,t in live.values():busy[t]=busy.get(t,0)+1
        for sc in sorted({t[:2] for t in N}):      # finish scenes in order; inside a scene spread over the takes
            c=[]
            for t in N:
                if t[:2]!=sc or t in bad:continue
                M=set(left(t))
                free=sum(1 for i,F in tk.chunks(t,N[t],a.half,a.part) if f'{t}_{i:03d}' not in C and any(f in M for f in F))
                if free:c.append((busy.get(t,0),-free,t))
            if c:return min(c)[2]
def work(i):
    slot=i;time.sleep(i*.7)
    while not stop.is_set():
        if not gpu and i and ram()<need():time.sleep(20);continue      # not enough memory for one more right now
        with lock:
            t=choose()
            if t and space()<1.5:say('DISK FULL, stopping. Free some space or use --jpg, then run the same command / 硬盘满了，腾出地方或加 --jpg 再跑同一条命令');bye()
            if t:live[slot]=(sp.Popen(['true']) if os.name=='posix' else None,t)
        if not t:return
        j=next(x for x in J if x['take']==t);r,L=run(j,slot,T,['--part',a.part]+(['--half'] if a.half else []),f'{t}_{slot}_{socket.gethostname()}.log',P[i])
        if stop.is_set():return
        if r==5:
            if gpu and low.get(t,{}).get('level',0)<3:lower(t,last(L));continue
            if not gpu and W>1 and fails.get(t,0)<3:fails[t]=fails.get(t,0)+1;say(f'{t}: out of memory, waiting a minute');time.sleep(60);continue
        if r:
            fails[t]=fails.get(t,0)+1;say(f'{t} failed ({fails[t]}): {last(L)}   log: {os.path.relpath(L,tk.ROOT)}')
            code[t]=r
            if r==2 or fails[t]>=2:bad[t]=last(L);say(f'{t}: skipped for now, the rest goes on / 先跳过，别的照渲')
        else:threading.Thread(target=scenes).start()
def progress():
    while not stop.wait(60):
        k=n0-sum(len(left(t)) for t in N)
        if k>0 and a.part=='1/1':v=k/(time.time()-t00);say(f'{100*(1-(n0-k)/max(1,n0)):.1f}%  {k} of {n0} frames, about {(n0-k)/v/3600:.1f} hours left')
        elif k>0:say(f'{k} frames done')
scenes();threading.Thread(target=progress,daemon=True).start();H=[threading.Thread(target=work,args=(i,)) for i in range(W)];[h.start() for h in H];[h.join() for h in H]
if bad and any(x!=2 for x in code.values()) and not stop.is_set():      # once more: a driver hiccup should not leave holes
    X=[t for t in bad if code.get(t)!=2];say('second try / 失败的再来一次：',*X)
    for t in X:bad.pop(t);fails.pop(t,None)
    H=[threading.Thread(target=work,args=(i,)) for i in range(W)];[h.start() for h in H];[h.join() for h in H]
if a.part!='1/1':say(f'part {a.part} finished. Copy cluster/out/{a.res} of every machine together, then run: bash cluster/run.sh --res {a.res}'+(' --half' if a.half else ''));os._exit(1 if bad else 0)
while any(left(t,False) for t in N if t not in bad) and tk.claimed(a.res):time.sleep(20)      # another machine is still busy with the last ones
scenes()
if not bad and all(not left(t,False) for t in allN):video()
for t,w in low.items():say(f"note: {t} was rendered with less memory (level {w['level']})")
if bad:
    say('NOT finished / 这几镜没渲成：')
    for t,e in bad.items():say(' ',t,e)
sp.run([sys.executable,os.path.join(tk.LIB,'check_frames.py'),'--res',a.res]+(['--half'] if a.half else [])+(['--only',only] if only else []));os._exit(1 if bad else 0)
