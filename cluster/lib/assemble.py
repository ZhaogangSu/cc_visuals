#!/usr/bin/env python3
"""Join rendered frames, captions, sound effects, music and credits into the film.  Needs python3 (standard library only) and ffmpeg.
把渲好的帧、字幕、各场音效、配乐、片尾合成影片。只要 python3 和 ffmpeg。

  bash cluster/assemble.sh 1080                       whole film -> cluster/out/The_Under-ground_1080.mp4 and .._1080_nosubs.mp4 (no captions)
  bash cluster/assemble.sh 540 --scenes 05            one scene, no title or credits -> cluster/out/scenes/05_540.mp4   (05,06 -> 05-06_540.mp4)
  bash cluster/assemble.sh 540 --takes 05-03          some takes -> cluster/out/scenes/05-03_540.mp4
  bash cluster/assemble.sh 540 --half                 only odd frames 1,3,5.. are rendered, each is shown twice -> ..._540_half.mp4, same length and sound
  python3 cluster/lib/assemble.py --check-tools       find or download ffmpeg; exit code 0 when everything is ready
  bash cluster/assemble.sh 540 --nosubs               only the version without captions; also works with --scenes
  bash cluster/assemble.sh 540 --allow-missing        missing frame = previous frame held, unrendered take = black slate with its number

Reads  cluster/out/<RES>/<take>/<take>_0001.png ..   cluster/subs/<take>.json, cluster/slugs.json   (captions, laid out by lib/subs.py)
       cluster/audio/SS.fx.flac (effects)   cluster/music/SS.music.flac (music)   cluster/cards/cards.json (title, credits)
       cluster/mix.json, optional: {"music_db":0,"scenes":{"04":{"music_db":-2,"fx_db":0}}}
Sound: the whole film is mixed once, one gain to -16 LUFS and a peak limiter; where cluster/music/让位.json says so the effects step back for the music; the music itself is added as it is.
A single scene is cut out of that same mix, so it sounds as it will in the film.

Exit code is 0 only if the film came out complete and checked.  Each take is encoded once into cluster/work/clips/<RES>[_half]/ and
re-encoded only if its frames, captions or settings change, so it can be interrupted and run again, also from several machines on one disk.  Env: FFMPEG=/path/to/ffmpeg, ROOT=/other/repo
"""
import argparse,array,glob,hashlib,json,operator,os,platform,re,shutil,signal,socket,struct,subprocess as sp,sys,threading,time,urllib.request,zipfile
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.abspath(os.environ.get('ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));C=os.path.join(ROOT,'cluster')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk;tk.ROOT,tk.C,tk.WORK,tk.OUT=ROOT,C,os.path.join(C,'work'),os.path.join(C,'out')
FPS=30;SR=48000;SPF=SR//FPS;SIZE={'180':(320,180),'270':(480,270),'540':(960,540),'720':(1280,720),'1080':(1920,1080),'2160':(3840,2160)};VERSION=7
CPU=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count() or 4
WARN=[];TMP=f'.tmp_{re.sub(chr(92)+"W","",socket.gethostname())[:20]}_{os.getpid()}'      # every file is written under a name of our own, then renamed: several machines may share the disk
MINE=set()
def tmp(p):t=os.path.join(os.path.dirname(p),TMP+'_'+os.path.basename(p));MINE.add(t);return t
def put(p,text):
    t=tmp(p)
    with open(t,'w',encoding='utf-8') as f:f.write(text)
    os.replace(t,p)
def clean():
    for t in MINE:
        try:os.remove(t)
        except OSError:pass
def say(*x):print('[assemble]',*x,flush=True)
def warn(m):
    if m not in WARN:WARN.append(m);say('WARNING',m)
def die(*m):
    for x in m:print('[assemble] ERROR',x,file=sys.stderr,flush=True)
    sys.exit(1)
def rj(p):
    try:
        with open(p,encoding='utf-8-sig') as f:return json.load(f)
    except ValueError as e:die(f'bad JSON {p}: {e} / 这个 JSON 坏了')
def tc(fr):s=fr/FPS;return f'{int(s//60):02d}:{s%60:06.3f}'
def key(t):m=re.fullmatch(r'(\d+)-(\d+)(\w*)',t);return (int(m[1]),int(m[2]),m[3]) if m else None

# ---------------------------------------------------------------- ffmpeg
def usable(x):
    """'' if this ffmpeg can do everything, else what it lacks"""
    try:
        f=sp.run([x,'-hide_banner','-filters'],capture_output=True,text=True,errors='replace',timeout=60);e=sp.run([x,'-hide_banner','-encoders'],capture_output=True,text=True,errors='replace',timeout=60)
    except Exception as z:return f'does not run ({z})'
    F=set(re.findall(r'^\s*[.A-Z|]{2,3}\s+(\w+)\s',f.stdout,re.M));N=set(re.findall(r'^\s*[.A-Z]{6}\s+(\S+)',e.stdout,re.M))
    L=[n+' filter' for n in('ass','ebur128','noise','scale','sidechaincompress','alimiter') if n not in F]+[n+' encoder' for n in('libx264','aac') if n not in N]
    if not L and ' latency ' not in sp.run([x,'-hide_banner','-h','filter=alimiter'],capture_output=True,text=True,errors='replace').stdout:L=['new enough alimiter filter (ffmpeg 5.1 or later)']
    return 'lacks '+', '.join(L) if L else ''
def pypi_ffmpeg(d):
    """the static ffmpeg inside the imageio-ffmpeg package, without pip"""
    J=json.load(urllib.request.urlopen('https://pypi.org/pypi/imageio-ffmpeg/json',timeout=30));mac=sys.platform=='darwin';arm=platform.machine().lower() in('arm64','aarch64')
    want=('macosx' if mac else 'manylinux','arm64' if mac and arm else 'aarch64' if arm else 'x86_64')
    u=next(x for x in J['urls'] if x['filename'].endswith('.whl') and all(w in x['filename'] for w in want));b=urllib.request.urlopen(u['url'],timeout=300).read()
    if hashlib.sha256(b).hexdigest()!=u['digests']['sha256']:raise OSError('download damaged')
    w=os.path.join(d,'x.whl')
    with open(w,'wb') as f:f.write(b)
    with zipfile.ZipFile(w) as z:z.extractall(d)
    os.remove(w)
def find_ffmpeg():
    """FFMPEG, then PATH, then cluster/.tools, then download into cluster/.tools (no root needed)"""
    tools=os.path.join(C,'.tools');home=os.path.join(tools,'ffmpeg');why=[]
    def tryit(x):
        w=usable(x)
        if w:why.append(f'{x}: {w}')
        return not w
    env=os.environ.get('FFMPEG')
    if env:
        if tryit(env):return env
        warn(f'FFMPEG={env} {usable(env)}; looking for another one')
    x=shutil.which('ffmpeg')
    if x and tryit(x):return x
    def local(d):
        for p in sorted(glob.glob(os.path.join(d,'imageio_ffmpeg','binaries','ffmpeg-*'))):
            try:os.chmod(p,0o755)
            except OSError:pass
            if tryit(p):return p
    p=local(home)
    if p:return p
    say('no suitable ffmpeg here, downloading one into cluster/.tools / 这台机器没有合用的 ffmpeg，下载一份到 cluster/.tools')
    d=home+TMP;ok=None
    for how in('pip','pypi.org'):
        shutil.rmtree(d,ignore_errors=True)
        try:
            os.makedirs(d)
            if how=='pip':
                r=sp.run([sys.executable,'-m','pip','install','--quiet','--no-deps','--only-binary',':all:','--disable-pip-version-check','--target',d,'imageio-ffmpeg'],capture_output=True,text=True,timeout=600,stdin=sp.DEVNULL)
                if r.returncode:raise OSError((r.stderr.strip().split('\n') or [''])[-1][:300])
            else:pypi_ffmpeg(d)
            ok=local(d)
        except Exception as e:why.append(f'{how}: {type(e).__name__} {e}'[:400])
        if ok:break
    if ok:
        for lap in range(2):
            try:os.rename(d,home);break
            except OSError:      # another machine was faster, or an old broken one is in the way
                if local(home):break
                shutil.rmtree(home,ignore_errors=True)
        shutil.rmtree(d,ignore_errors=True);p=local(home)
        if p:return p
    shutil.rmtree(d,ignore_errors=True)
    die('No usable ffmpeg. Rendering is not affected, only joining. It must have libx264 and libass (the "ass" filter). Put a static build anywhere and run:  FFMPEG=/path/to/ffmpeg bash cluster/assemble.sh ...',
        '没有能用的 ffmpeg。渲染不受影响，只是现在拼不了片。要带 libx264 和 libass；下载一个静态版放哪都行，用 FFMPEG=/路径/ffmpeg 指给脚本。',*['tried / 试过：'+w for w in dict.fromkeys(why)])

# ---------------------------------------------------------------- frames
def probe(p):
    """(width,height,fingerprint) of a complete PNG/JPEG, or None if it is broken.  Reads a few hundred bytes only."""
    try:
        n=os.path.getsize(p)
        with open(p,'rb') as f:
            h=f.read(32);f.seek(max(0,n-64));t=f.read()
            if h[:8]==b'\x89PNG\r\n\x1a\n':      # the last bytes before IEND are the checksum of the picture data
                if t[-12:]!=b'\0\0\0\0IEND\xaeB`\x82':return None
                w,hh=struct.unpack('>II',h[16:24]);return w,hh,f'{n}:{t.hex()}'
            if h[:2]==b'\xff\xd8':
                if t.rstrip(b'\0')[-2:]!=b'\xff\xd9':return None
                f.seek(2)
                while True:
                    m=f.read(4)
                    if len(m)<4 or m[0]!=0xff:return None
                    if m[1] in(0xc0,0xc1,0xc2):b=f.read(5);return struct.unpack('>H',b[3:5])[0],struct.unpack('>H',b[1:3])[0],f'{n}:{t.hex()}:{int(os.path.getmtime(p))}'
                    f.seek(struct.unpack('>H',m[2:4])[0]-2,1)
    except (OSError,struct.error):pass
    return None
def runs(L,step=1):
    o=[]
    for x in L:
        if o and x==o[-1][1]+step:o[-1][1]=x
        else:o.append([x,x])
    return ' '.join(f'{a}-{b}' if a!=b else str(a) for a,b in o)
def scan(take,n,res,step=1):
    """files[0..n-1] (None = missing), broken[], fingerprints"""
    d=os.path.join(C,'out',res,take);have={}
    try:names=os.listdir(d)
    except OSError:names=[]
    for f in names:
        m=re.fullmatch(re.escape(take)+r'_(\d+)\.(png|jpe?g)',f,re.I)
        if m:have.setdefault(m[2].lower().replace('jpeg','jpg'),{})[int(m[1])]=os.path.join(d,f)
    H={k:sum(1 for i in v if 1<=i<=n) for k,v in have.items()};ext='png' if H.get('png') or not H.get('jpg') else 'jpg';F={**have.get('jpg',{}),**have.get('png',{})}   # png wins if a frame has both
    if any(i>n for i in F):warn(f'{take} has frames past {n} (take.json), ignored / 有多出来的帧，不用')
    files=[F.get(i) for i in range(1,n+1,step)];bad=[];fp=[None]*len(files)
    with ThreadPoolExecutor(16) as ex:R=list(ex.map(lambda p:probe(p) if p else None,files))
    for i,(p,r) in enumerate(zip(files,R)):
        if p and (r is None or r[:2]!=SIZE[res]):bad.append((i*step+1,'broken file' if r is None else f'{r[0]}x{r[1]}'));files[i]=None
        elif p:fp[i]=r[2]
    return files,bad,fp,ext

# ---------------------------------------------------------------- sound map
def load_takes():
    T={j['take']:j['frames'] for j in tk.takes() if key(j['take'])}
    if not T:die(f'no takes found under {C} / 没有找到任何一镜')
    return T
def parts(T,kind,folder):
    """files such as 05.fx.flac or 06a.fx.flac + 06b.fx.flac -> [(file, [takes it covers])] """
    d=os.path.join(C,folder);names=[m[1] for f in sorted(os.listdir(d) if os.path.isdir(d) else []) for m in [re.fullmatch(r'(\d\d[a-z]?)\.'+kind+r'\.flac',f)] if m];out=[]
    for sc in dict.fromkeys(k.split('-')[0] for k in T):
        mine=[k for k in T if k.split('-')[0]==sc];half=[x for x in names if x[:2]==sc and len(x)==3]
        for a in half or [x for x in names if x==sc]:
            L=mine;c=next(iter([p for p in [os.path.join(C,'cuts',a+'.json')]+sorted(glob.glob(os.path.join(ROOT,'film_parts','*','cluster','cuts',a+'.json'))) if os.path.exists(p)]),'')
            if len(a)==3:
                L=[k for k in mine if (key(k)[1]<=50)==(a[2]=='a')]        # 06a: takes 01-50, 06b: 51 and up, unless its cuts file says otherwise
                try:L=[k for k in (x['take'] for x in rj(c)['takes']) if k in T] if c else L
                except (KeyError,TypeError):pass
            if L:out.append((os.path.join(d,f'{a}.{kind}.flac'),L))
    return out

# ---------------------------------------------------------------- captions
def film_subs():
    try:import subs;return subs
    except ImportError:die('cluster/lib/subs.py is missing, captions need it (or use --nosubs) / 缺 cluster/lib/subs.py，字幕排不了')
def slugs():
    """cluster/slugs.json, either {"04":{..}} or [{"scene":"04",..}]; a scene may have one or a list"""
    p=os.path.join(C,'slugs.json');J=rj(p) if os.path.exists(p) else {};o={}
    if isinstance(J,dict) and isinstance(J.get('slugs'),(list,dict)):J=J['slugs']
    if not J:warn('no cluster/slugs.json: no time and place at the start of scenes / 没有各场的时间地点')
    for sc,v in (J.items() if isinstance(J,dict) else ((str(x.get('scene','')),x) for x in J if isinstance(x,dict))):
        for x in (v if isinstance(v,list) else [v]):
            if not isinstance(x,dict) or not re.match(r'\d+$',str(sc)):continue
            t0=float(x.get('t0',.8));t1=float(x.get('t1',max(6.0,t0+4)));o.setdefault(int(sc),[]).append({**{k:q for k,q in x.items() if k!='scene'},'k':'slug','t0':t0,'t1':t1})
    return o
def cue_file(k,J):
    """caption cues of one take, times in seconds from the start of the take; anything unusable is left out with a warning"""
    n=J[k]['frames'];p=next((p for p in(os.path.join(C,'subs',k+'.json'),os.path.join(J[k]['root'],'cluster','subs',k+'.json')) if os.path.exists(p)),None)
    if not p:return None
    try:
        with open(p,encoding='utf-8-sig') as f:d=json.load(f)
        L=d['cues'] if isinstance(d,dict) else d;sec=d.get('seconds') if isinstance(d,dict) else None
    except (ValueError,KeyError,TypeError) as e:warn(f'cannot read captions {p}: {e} / 这一镜的字幕读不了');return []
    if sec and abs(sec*FPS-n)>1.5:warn(f'{k}: captions were made for {sec:.2f}s, the take is {n/FPS:.2f}s, write them again / 镜头长度改过，字幕要重写')
    o=[];S=film_subs()
    for c in L:
        try:
            c=dict(c);c['t0']=float(c['t0']);c['t1']=float(c['t1'])
            if c['t0']>=n/FPS or c['t1']<=c['t0']:continue
            if c['k'] in('note','card','slug'):c['t1']=min(c['t1'],n/FPS)      # these belong to the picture, not to the next one
            S.build(dict(cues=[c],seconds=n/FPS));o.append(c)
        except Exception as e:warn(f'{k}: caption left out ({type(e).__name__} {e}): {str(c)[:90]} / 这条字幕格式不对，没放')
    return o
def ass_time(x):h,m,s=x.split(':');return int(h)*3600+int(m)*60+float(s)
def scene_subs(sc,L,J,slug):
    """whole scene -> (ass text, [(start,end,line)], header).  Offsets are whole frames, so nothing can drift."""
    o=[];off=0;none=[]
    for k in L:
        c=cue_file(k,J);t=off/FPS
        if c is None:none.append(k)
        for x in c or []:
            x['t0']+=t;x['t1']+=t
            if x.get('path'):x['path']=[[q[0]+t,*q[1:]] for q in x['path']]
            o.append(x)
        off+=J[k]['frames']
    a=film_subs().build(dict(cues=slug+o,seconds=off/FPS));h,_,e=a.partition('Dialogue:');E=[]
    for l in (_+e).split('\n'):
        if l.startswith('Dialogue:'):f=l.split(',',3);E.append((ass_time(f[1]),ass_time(f[2]),l))
    return a,E,h,none

# ---------------------------------------------------------------- encoding
def x264(o):
    return ['-c:v','libx264','-profile:v','high','-level:v','5.2' if o.res=='2160' else '4.1','-preset',o.preset,'-tune','film','-crf',str(o.crf),'-g','60','-keyint_min','30','-bf','3','-refs','4',
        '-x264-params','aq-mode=3:aq-strength=0.9:open-gop=0:deblock=-2,-2:colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv',
        '-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','30000','-an','-sn','-map_metadata','-1','-f','mp4']
def grain(W,H,s0,s1,seed):
    """film grain added in 12 bits.  ffmpeg's noise filter only knows 8 bits, so it works on a grey card which is then laid over the picture.  Own seeds per take: no two takes share a pattern"""
    e=lambda i:int(hashlib.md5(f'{seed}{i}'.encode()).hexdigest()[:7],16);f=':'.join(f'c{i}s={round(v)}:c{i}f={"t+u" if s1 else "t"}:c{i}_seed={e(i)}' for i,v in enumerate((s0,s1,s1)) if round(v)>0)
    if not f:return 'null'
    y,u=(8.03 if s1 and round(v) and round(v)%2==0 else 0 for v in(s0,s1));r,g,b=1.164*y+1.596*u,1.164*y-1.205*u,1.164*y+2.017*u      # an even strength of ffmpeg's uniform noise averages -0.5, put that back
    return f'null[gp];color=c=0x808080:s={W}x{H}:r={FPS},format=yuv444p,noise={f},scale=in_range=tv:out_range=pc,format=gbrp12le,lutrgb=r=val{r:+.1f}:g=val{g:+.1f}:b=val{b:+.1f}[gn];[gp][gn]blend=all_mode=grainmerge:shortest=1'
def look(o,seed):
    """the film look of lib/look_post.py, kept in 12 bits: its three 8-bit-only filters are swapped for exact high-bit twins"""
    W,H=SIZE[o.res]
    try:import look_post;c=look_post.chain(H)
    except Exception as e:warn(f'cluster/lib/look_post.py not usable ({type(e).__name__}): no film look, plain light grain / 没有统一调色和成像效果');return grain(W,H,o.grain,0,seed) if o.grain>0 else 'null'
    c=c.replace('gbrp10le','gbrp12le').replace('format=yuv444p10le,','')
    m=re.search(r'eq=saturation=([\d.]+)(?=,|$)',c)
    if m:
        k=float(m[1]);L=(.299,.587,.114);c=c.replace(m[0],'colorchannelmixer='+':'.join(f'{a}{b}={L[q]*(1-k)+(k if a==b else 0):.5f}' for a in 'rgb' for q,b in enumerate('rgb')))
    m=re.search(r'vignette=angle=([\w./]+)(?=,|$)',c)
    if m:
        q=f'4095*pow(cos({m[1]}*min(1,hypot(X-W/2,Y-H/2)/hypot(W/2,H/2))),4)';c=c.replace(m[0],f"lutrgb=r=val*.9+269:g=val*.9+269:b=val*.9+269[vp];color=c=black:s={W}x{H}:r={FPS},trim=end_frame=1,format=gbrp12le,geq=r='{q}':g='{q}':b='{q}',loop=-1:1,setpts=N/{FPS}/TB[vm];[vp][vm]blend=all_mode=multiply:shortest=1,lutrgb=r=(val-269)/.9:g=(val-269)/.9:b=(val-269)/.9")      # the original darkens video levels, black sits at 16 there: same here
    m=re.search(r'noise=c0s=([\d.]+)[^,;]*$',c)
    if m:q=re.search(r'c1s=([\d.]+)',m[0]);c=c[:m.start()]+grain(W,H,float(m[1])*o.grain/2,float(q[1])*o.grain/2 if q else 0,seed)
    left=re.findall(r'(?:^|[,;\]])(eq|vignette|noise)=',c.replace('format=yuv444p,noise=',''))
    if left:warn(f'look_post.py uses {", ".join(left)}, which this script cannot do in high bit depth: a little banding possible / 调色里有只支持8位的滤镜')
    return c
def vf(o,src='pc',subs=None,off=0,seed=None):
    """picture -> 12-bit RGB -> look and grain -> 8-bit bt709 with dither, once, at the very end -> captions"""
    W,H=SIZE[o.res];f=[f'scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp'+(':in_range=pc' if src=='pc' else ':in_range=tv:in_color_matrix=bt709')+':out_range=pc','format=gbrp12le']
    if seed is not None:f.append(look(o,seed))
    f+=['scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_range=pc:out_range=tv:out_color_matrix=bt709','format=yuv420p']
    return ','.join(f+tail(subs,off))
def tail(subs=None,off=0):
    f=[]
    # .2 of a frame later than the frame itself: caption times are rounded to 1/100 s, this way each one still starts on its own frame
    if subs:f+=['settb=1/30000',f'setpts=PTS+{off+.2}/({FPS}*TB)',f'ass=filename={subs}:fontsdir=fonts','setpts=PTS-STARTPTS']
    return f+['setsar=1','setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709']
def look_check(o,j):
    """one frame before and after the film look (without its grain, which would pass for sharpness): (edges kept, brightness kept), None where there is nothing to measure"""
    W,H=SIZE[o.res];q=argparse.Namespace(**{**vars(o),'grain':0});L=[f for f in j['files'] if f];best=(None,None)
    for f in dict.fromkeys(L[len(L)*i//4] for i in(2,1,3)) if L else []:
        g=f'[0:v]scale={W}:{H}:flags=lanczos:in_range=pc:out_range=pc,format=gbrp12le,split[lc0][lc1];[lc1]{look(q,"x")},format=gbrp12le[lc2];[lc0][lc2]vstack,format=gray16le[lc3]'
        p=sp.run([FF,'-v','error','-i',f,'-filter_complex',g,'-map','[lc3]','-frames:v','1','-f','rawvideo','-'],capture_output=True,stdin=sp.DEVNULL);a=array.array('H');a.frombytes(p.stdout)
        if len(a)!=2*W*H:raise RuntimeError(f'{j["take"]}: look check failed: {p.stderr.decode(errors="replace")[-400:]}')
        m=[]
        for part in(0,H):
            e=b=0
            for y in range(part,part+H-1,3):
                u=a[y*W:y*W+W];v=a[y*W+W:y*W+2*W];b+=sum(u);e+=sum(map(abs,map(operator.sub,u,v)))+sum(map(abs,map(operator.sub,u,u[1:])))
            k=len(range(0,H-1,3))*W*257;m.append((e/k,b/k))      # in 8-bit steps
        best=(m[1][0]/m[0][0] if m[0][0]>.3 else None,m[1][1]/m[0][1] if m[0][1]>2 else None)
        if None not in best:break
    return best
def check_look(o,J):
    """stop before hours of encoding if the look blurs or darkens the film.  Results are kept per take"""
    d=os.path.join(C,'work','look');os.makedirs(d,exist_ok=True);base=json.dumps([VERSION,o.res,vf(o,seed='x')])
    def one(j):
        f=os.path.join(d,f"{j['take']}.{hashlib.sha256((base+json.dumps(j['fp'])).encode()).hexdigest()[:16]}.json")
        try:return j['take'],rj(f)
        except (OSError,ValueError):pass
        x=look_check(o,j);put(f,json.dumps(x));return j['take'],x
    with ThreadPoolExecutor(max(1,min(8,CPU//2))) as ex:R=list(ex.map(one,J))
    bad=[f'{k}: '+', '.join(w for w in(f'edges down to {e:.0%} / 清晰度只剩 {e:.0%}' if e is not None and e<.5 else '',f'brightness down to {b:.0%} / 亮度只剩 {b:.0%}' if b is not None and b<.7 else '') if w) for k,(e,b) in R if (e is not None and e<.5) or (b is not None and b<.7)]
    E=[e for _,(e,b) in R if e is not None];B=[b for _,(e,b) in R if b is not None]
    say(f'look check: edges kept {min(E):.0%} to {max(E):.0%}, brightness kept {min(B):.0%} to {max(B):.0%}, {len(bad)} of {len(R)} takes over the limit' if E and B else 'look check: nothing measurable in these takes / 画面太黑或太平，量不出')
    if bad:
        if not o.ignore_look:die(f'THE FILM LOOK DAMAGES {len(bad)} TAKES (limits: edges 50%, brightness 70%) / 成像滤镜把 {len(bad)} 镜弄糊或弄暗了：',*bad,'Fix cluster/lib/look_post.py, or add --ignore-look to go on. / 先修 look_post.py；确定没问题再加 --ignore-look。')
        for b in bad:warn('look check: '+b)
def packets(f):
    """count video packets and check that every frame lasts exactly 1/30 s.  Does not decode."""
    r=sp.run([FF,'-v','error','-i',f,'-map','0:v:0','-c','copy','-f','framecrc','-'],capture_output=True,text=True)
    tb=re.search(r'#tb 0: (\d+)/(\d+)',r.stdout);P=sorted(int(l.split(',')[2]) for l in r.stdout.split('\n') if re.match(r'\s*0,',l))
    if r.returncode or not tb or not P:return 0,False
    st=int(tb[2])/int(tb[1])/FPS;return len(P),all(abs(p-P[0]-i*st)<.01*st+1e-6 for i,p in enumerate(P)) and abs(P[0])<.01*st
def finish(p,out,n,err,what):
    if p.returncode==0:
        k,ok=packets(tmp(out))
        if k==n and ok:
            os.replace(tmp(out),out)
            for f in glob.glob(re.sub(r'\.\w+\.mp4$','.*.mp4',glob.escape(out))):      # older versions of this clip; young ones may be in use on another machine
                try:
                    if f!=out and time.time()-os.path.getmtime(f)>172800:os.remove(f)
                except OSError:pass
            return
        err=f'got {k} frames, wanted {n}'
    raise RuntimeError(f'{what}: ffmpeg failed: {err.strip()[-900:]}')
PROCS=set();STOP=[]
def encode_take(o,j):
    """one take; with j['also'] the version without captions comes out of the same pass"""
    files=list(j['files']);n=j['n'];step=o.step
    first=next((f for f in files if f),None)
    if first:
        cur=first
        for i in range(len(files)):cur=files[i]=files[i] or cur
        files=[f for f in files for _ in range(step)][:n]
        cmd=['-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg' if j['ext']=='jpg' else 'png','-i','-']
        # Blender JPEGs are full-range bt601 like all JPEGs; swscale reads that from the file
        v=vf(o,seed=j['take'])
    else:
        W,H=SIZE[o.res];s=os.path.join('work','subs',o.res,f"slate_{j['take']}_{j['key'][:8]}.ass")
        put(os.path.join(C,s),SLATE+f"Dialogue: 0,0:00:00.00,9:00:00.00,Default,,0,0,0,,{{\\an5\\pos(960,540)\\fs110\\1c&H505050&\\bord0}}{j['take']}\n")
        cmd=['-f','lavfi','-i',f'color=black:s={W}x{H}:r={FPS}'];v=f'ass=filename={s}:fontsdir=fonts,'+vf(o,src='tv')
    out=[j]+([j['also']] if j.get('also') else []);v='[0:v]'+v+(f',split={len(out)}' if len(out)>1 else '')+''.join(f'[a{i}]' for i in range(len(out)))+''.join(f';[a{i}]'+','.join(tail(q['subs'],q['off']))+f'[o{i}]' for i,q in enumerate(out))
    p=sp.Popen([FF,'-hide_banner','-nostats','-v','warning','-y',*cmd,'-filter_complex',v]+[x for i,q in enumerate(out) for x in('-map',f'[o{i}]','-frames:v',str(n),'-r',str(FPS),'-threads',str(o.threads),*x264(o),tmp(q['out']))],stdin=sp.PIPE if first else sp.DEVNULL,stderr=sp.PIPE,cwd=C);PROCS.add(p)
    E=[];t=threading.Thread(target=lambda:E.append(p.stderr.read()));t.start()
    if first:
        try:
            last=None
            for f in files:
                if f!=last:
                    with open(f,'rb') as h:b=h.read()
                    if j['ext']=='png' and b[:2]==b'\xff\xd8':b=sp.run([FF,'-v','error','-i',f,'-f','image2pipe','-c:v','png','-pix_fmt','rgb48be','-'],capture_output=True,stdin=sp.DEVNULL).stdout    # a jpg among pngs
                    last=f
                p.stdin.write(b)
            p.stdin.close()
        except BrokenPipeError:pass
        except BaseException:p.kill();raise
    p.wait();t.join();PROCS.discard(p);e=E[0].decode(errors='replace')
    for m in re.findall(r'Glyph 0x[0-9A-Fa-f]+ not found',e):warn(f'{j["take"]}: caption character {chr(int(m.split()[1],16))} is not in the caption font / 字幕字体里没有这个字')
    for q in out:finish(p,q['out'],n,e,j['take'])
def encode_card(o,j):
    p=sp.run([FF,'-hide_banner','-nostats','-v','error','-y','-i',j['src'],'-vf',f'fps={FPS},'+vf(o,src='tv'),'-frames:v',str(j['n']),'-r',str(FPS),'-threads',str(o.threads),*x264(o),tmp(j['out'])],capture_output=True,text=True,stdin=sp.DEVNULL)
    finish(p,j['out'],j['n'],p.stderr,j['take'])
SLATE='[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize\nStyle: Default,Film Sans,110\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n'
def font_check():
    """make sure libass really uses the film's fonts and does not quietly swap in others"""
    d=os.path.join(C,'work','subs');os.makedirs(d,exist_ok=True);a=tmp(os.path.join(d,'fontcheck.ass'));names=['Film Sans','Film Sans Light','Film Serif']
    with open(a,'w',encoding='utf-8') as f:f.write(SLATE+''.join(f'Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,{{\\fn{n}}}雪\n' for n in names))
    r=sp.run([FF,'-hide_banner','-v','verbose','-f','lavfi','-i',f'color=black:s=320x180:r={FPS}:d=1','-vf',f'ass=filename=work/subs/{os.path.basename(a)}:fontsdir=fonts','-frames:v','2','-f','null','-'],capture_output=True,text=True,errors='replace',cwd=C)
    if r.returncode:die('libass test failed / 字幕测试没过：'+r.stderr[-600:])
    bad=[n for n in names if not any(re.search(r'\('+n+r',.*->.*film',x,re.I) for x in re.findall(r'fontselect:.*',r.stderr))]
    if bad:warn(f'caption fonts {", ".join(bad)} not found in cluster/fonts, another font is used / 字幕字体没找到，用了别的字体')

# ---------------------------------------------------------------- sound
def pcm(src,start,n,h,gain=1.0,fin=0,fout=0,loud=''):
    """append exactly n stereo float samples of src, from sample `start`, to file h; silence where the source is short.  Returns samples really found."""
    left=n*8;got=0
    if src:
        af=(loud+',' if loud else '')+f'aresample={SR},aformat=sample_fmts=flt:channel_layouts=stereo,atrim=start_sample={start}:end_sample={start+n}'
        p=sp.Popen([FF,'-v','error','-i',src,'-map','0:a:0','-af',af,'-f','f32le','-'],stdout=sp.PIPE,stderr=sp.PIPE,stdin=sp.DEVNULL);pos=0
        while left:
            b=p.stdout.read(min(left,8*SR*4))
            if not b:break
            b=b[:len(b)//8*8];k=len(b)//8
            if gain!=1 or (fin and pos<fin) or (fout and pos+k>n-fout):
                a=array.array('f',b)
                for i in range(k):
                    g=gain*(min(1,(pos+i+1)/fin) if fin else 1)*(min(1,(n-pos-i)/fout) if fout else 1);a[2*i]*=g;a[2*i+1]*=g
                b=a.tobytes()
            h.write(b);left-=len(b);pos+=k
        p.stdout.close();e=p.stderr.read().decode(errors='replace');p.wait();got=pos
        if p.returncode and left:die(f'cannot read sound {src}: {e[-300:]} / 这个声音文件读不了')
    while left:k=min(left,1<<20);h.write(bytes(k));left-=k
    return got
def loudness(args):
    r=sp.run([FF,'-hide_banner','-nostats',*args,'-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True,errors='replace').stderr
    I=re.findall(r'I:\s+(-?[\d.]+|-?inf) LUFS',r);P=re.findall(r'Peak:\s+(-?[\d.]+|-?inf) dBFS',r)
    if not I or not P:die('could not measure loudness / 量不出响度：'+r[-300:])
    return float(I[-1]),float(P[-1])

def master(LAY,T,target=-16.0,ceil=-2.1):
    """mix the whole film once: cluster/work/sound/film.<key>.f32 (48 kHz stereo float), exactly 1600 samples per frame.  LAY: [(name, first frame, frames, card or None)]"""
    A={k:s for k,s,n,c in LAY};N=sum(n for k,s,n,c in LAY);G=os.path.join(C,'mix.json');mix=rj(G) if os.path.exists(G) else {};P=[];have=set();d=os.path.join(C,'work','sound');os.makedirs(d,exist_ok=True)
    G=os.path.join(C,'music','让位.json');U=rj(G) if os.path.exists(G) else {};DIP={}      # places where the effects step back for the music, seconds of the scene file
    for kind,folder in(('fx','audio'),('music','music')):
        for f,L in parts(T,kind,folder):
            if kind=='fx':
                w=float(U.get('fade',.5));e=[f"{float(x['db']):g}*max(0,min(1,min((t-{float(x['from'])-w:g})/{w:g},({float(x['to'])+w:g}-t)/{w:g})))" for x in U.get('duck',[]) if str(x['scene'])==os.path.basename(f).split('.')[0]]
                if e:DIP[f]=f"aresample={SR},asetnsamples=n=240:p=0,volume='pow(10,({'+'.join(e)})/20)':eval=frame:precision=float"
            o=0;db=float(mix.get(kind+'_db',0))+float(mix.get('scenes',{}).get(os.path.basename(f)[:2],{}).get(kind+'_db',0));run=[]      # a card may stand inside a scene: cut there
            for k in L:
                if run and run[-1][0]+run[-1][2]==A[k]:run[-1][2]+=T[k]
                else:run.append([A[k],o,T[k]])
                have.add((kind,k));o+=T[k]
            P+=[(kind,f,a,b,n,db,o,{}) for a,b,n in run]
    for k,s,n,c in LAY:
        if not c:continue
        f=os.path.join(C,c['sound']) if c.get('sound') else None
        if f and os.path.exists(f):P.append(('music',f,s,int(c.get('start',0)*FPS),n,float(c.get('db',0)),0,dict(fin=int(c.get('fade_in',0)*SR),fout=int(c.get('fade_out',0)*SR))))
        elif f and not c.get('sound_optional'):warn(f'card sound {f} is missing, silence / 字卡的声音不在')
    for kind,what in(('fx','no sound effects (audio/SS.fx.flac)'),('music','no music (music/SS.music.flac)')):
        m=sorted({k[:2] for k in T if (kind,k) not in have})
        if m:warn(f'{what} for scenes {" ".join(m)} / {"没有音效" if kind=="fx" else "没有配乐"}')
    P.sort(key=lambda p:(p[0],p[2]));K=hashlib.sha256(json.dumps([6,DIP,bool(mix.get('auto_duck',not U)),target,ceil,N,[(*p,os.path.getsize(p[1]),int(os.path.getmtime(p[1]))) for p in P]]).encode()).hexdigest()[:16];out=os.path.join(d,f'film.{K}.f32');info=out[:-4]+'.json'
    if os.path.exists(out) and os.path.getsize(out)==N*SPF*8 and os.path.exists(info):
        J=rj(info);[warn(w) for w in J['warn']];return out,J
    if not P:
        with open(tmp(out),'wb') as h:pcm(None,0,N*SPF,h)
        J=dict(gain=0,lufs=None,peak=None,warn=[]);put(info,json.dumps(J));os.replace(tmp(out),out);return out,J
    say('mixing the sound of the whole film / 混全片的声音');W0=len(WARN);raw={}
    for kind in('fx','music'):
        raw[kind]=tmp(os.path.join(d,kind+'.f32'));at=0
        with open(raw[kind],'wb') as h:
            for i,(q,f,a,b,n,db,tot,kw) in enumerate([p for p in P if p[0]==kind]):
                if a<at:warn(f'{f} overlaps the file before it, left out');continue
                pcm(None,0,(a-at)*SPF,h);g=pcm(f,b*SPF,n*SPF,h,loud=','.join(x for x in(f'volume={db}dB:precision=float' if db else '',DIP.get(f,'') if kind=='fx' else '') if x),**kw);at=a+n
                if tot and g!=n*SPF:warn(f'{os.path.basename(f)} is {(n*SPF-g)/SR:.3f}s shorter than its takes: silence at the end / 声音比画面短，镜头长度改过？')
                if tot and b+n==tot:
                    x=sp.run([FF,'-v','error','-i',f,'-af',f'aresample={SR},atrim=start_sample={tot*SPF}','-f','s16le','-ac','1','-'],capture_output=True).stdout
                    if len(x)//2>SPF:warn(f'{os.path.basename(f)} is {len(x)/2/SR:.3f}s longer than its takes, cut / 声音比画面长，多的切掉了')
            pcm(None,0,(N-at)*SPF,h)
    io=lambda f:['-f','f32le','-ar',str(SR),'-ac','2','-i',f];If,Pf=loudness(io(raw['fx']));Im,Pm=loudness(io(raw['music']));say(f'effects {If:.1f} LUFS, music {Im:.1f} LUFS')
    exact=f'apad,atrim=end_sample={N*SPF},asetpts=N/SR/TB';mixf=tmp(os.path.join(d,'mix.f32'))
    # ducking, only without music/让位.json (or "auto_duck":true in mix.json): 44% of the music goes through a compressor keyed by the effects, so even at full squeeze the music only loses 5 dB; the key runs 0.15 s ahead
    if mix.get('auto_duck',not U) and Im>-69 and If>-69:fc=f'[0:a]asplit[f][k0];[k0]atrim=start={.15},asetpts=N/SR/TB,apad=pad_dur=0.15[k];[1:a]asplit[m0][m1];[m1][k]sidechaincompress=threshold={min(.9,max(.001,10**((If-20)/20))):.5f}:ratio=20:attack=180:release=900:knee=6:detection=rms[c];[m0]volume=0.562:precision=float[a];[c]volume=0.438:precision=float[b];[f][a][b]amix=inputs=3:normalize=0,{exact}[o]'
    else:fc=f'[0:a][1:a]amix=inputs=2:normalize=0,{exact}[o]'
    def go(a,f):
        x=sp.run([FF,'-hide_banner','-v','error','-y',*a,'-f','f32le','-ar',str(SR),'-ac','2',f],capture_output=True,text=True,errors='replace')
        if x.returncode or os.path.getsize(f)!=N*SPF*8:die(f'sound mix failed, disk full? / 混音失败，是不是磁盘满了：{x.stderr[-500:]}')
    go([*io(raw['fx']),*io(raw['music']),'-filter_complex',fc,'-map','[o]'],mixf);[os.remove(raw[k]) for k in raw]
    I,Pk=loudness(io(mixf));g=0 if I<-69 else target-I;fin=tmp(out)
    if g>20:warn(f'the sound is very quiet, raised by {g:.0f} dB / 声音很小')
    for lap in range(4):
        go([*io(mixf),'-af',f'volume={g:.3f}dB:precision=float,aresample=192000,alimiter=limit={10**(ceil/20):.5f}:attack=4:release=120:level=disabled:latency=1,aresample={SR},{exact}'],fin);J1,P1=loudness(io(fin))
        if I<-69 or abs(J1-target)<.25:break
        g+=(target-J1)*.95
    os.remove(mixf);J=dict(gain=round(g,2),lufs=J1,peak=P1,fx=If,music=Im,over=round(Pk+g-ceil,1),warn=WARN[W0:]);say(f'whole film {J1:.1f} LUFS, true peak {P1:.1f} dBTP, one gain of {g:+.1f} dB, limiter catches up to {max(0,J["over"]):.1f} dB')
    put(info,json.dumps(J));os.replace(fin,out)
    for f in glob.glob(os.path.join(d,'film.*')):
        try:
            if K not in f and time.time()-os.path.getmtime(f)>7200:os.remove(f)
        except OSError:pass
    return out,J

# ---------------------------------------------------------------- join and check
def join(o,clips,final,aac,N,d):
    lst=tmp(os.path.join(d,'list.txt'));new=tmp(final)
    with open(lst,'w',encoding='utf-8') as f:
        f.write('ffconcat version 1.0\n')
        for j in clips:f.write(f"file '{os.path.basename(j['out'])}'\nduration {j['n']/FPS:.9f}\n")
    r=sp.run([FF,'-hide_banner','-v','error','-y','-f','concat','-safe','0','-i',lst,'-i',aac,'-map','0:v:0','-map','1:a:0','-c','copy','-video_track_timescale','30000','-movflags','+faststart','-metadata','title=The Under-ground','-f','mp4',new],capture_output=True,text=True,errors='replace')
    if r.returncode:die('joining failed / 接片失败：'+r.stderr[-900:])
    k,ok=packets(new);r=sp.run([FF,'-v','error','-i',new,'-map','0:v:0','-f','null','-'],capture_output=True,text=True,errors='replace');bad=[];I,P=loudness(['-i',new,'-map','0:a:0'])
    p=sp.Popen([FF,'-v','error','-i',new,'-map','0:a:0','-f','s16le','-ac','1','-'],stdout=sp.PIPE);an=0
    while True:
        b=p.stdout.read(1<<20)
        if not b:break
        an+=len(b)//2
    p.wait()
    if k!=N:bad.append(f'{k} frames, wanted {N} / 帧数不对')
    if not ok:bad.append('frame times are not even / 帧间隔不匀')
    if r.returncode or r.stderr.strip():bad.append('video decode errors / 画面解码有错：'+r.stderr.strip()[:300])
    if not -1<=an-N*SPF<=2048:bad.append(f'sound {an/SR:.3f}s, picture {N/FPS:.3f}s / 声音画面不一样长')
    if P>-1.4:bad.append(f'true peak {P:.1f} dBTP, should be -1.5 or lower / 真峰值太高')
    if bad:os.replace(new,final+'.bad.mp4');die(*bad,f'kept for a look / 留着给你看：{final}.bad.mp4')
    os.replace(new,final);say(f'checked {final}: {k} frames, sound {an/SR:.3f}s')

# ----------------------------------------------------------------
def main():
    global FF
    A=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    A.add_argument('res',nargs='?',default=os.environ.get('RES','1080'),choices=list(SIZE));A.add_argument('--scenes',help='e.g. 05,06');A.add_argument('--takes',help='e.g. 05-03,05-04')
    A.add_argument('--allow-missing',action='store_true',help='hold the previous frame / black slate instead of stopping / 缺帧也照出');A.add_argument('--crf',type=float,default=18,help='quality, lower = better and bigger (default 18)')
    A.add_argument('--preset',default='slow');A.add_argument('--grain',type=int,default=2,help='film grain, 2 = as designed, 0 = none');A.add_argument('--nosubs','--no-subs',action='store_true',help='only the version without captions / 只要不带字幕的');A.add_argument('--no-cards',action='store_true')
    A.add_argument('--jobs',type=int,default=max(1,CPU//6),help='takes encoded at once');A.add_argument('--force',action='store_true',help='encode everything again');A.add_argument('-o','--output')
    A.add_argument('--ignore-look',action='store_true',help='go on although the look check failed / 成像自检不过也照出')
    A.add_argument('--half',action='store_true',help='odd frames only, each shown twice / 只有奇数帧');A.add_argument('--check-tools',action='store_true',help='find or download ffmpeg, then stop')
    o=A.parse_args();o.step=2 if o.half else 1;h='_half' if o.half else '';o.threads=max(1,min(24,CPU//max(1,o.jobs)));t0=time.time();res=o.res
    if o.check_tools:
        FF=find_ffmpeg();FF=os.path.abspath(FF) if os.path.sep in FF else FF;font_check();say(f'tools ready / 工具齐了: {FF}');return
    META={j['take']:j for j in tk.takes()};T=load_takes();ALL=list(T);sel=ALL;tag=''
    seen=[];back=[]
    for k in ALL:
        sc=k.split('-')[0]
        if seen and sc==seen[-1]:continue
        if sc in seen:back.append(k)
        seen.append(sc)
    if back:die(f'tk.takes() goes back to a scene that was already over, at {" ".join(back[:10])}: sound and captions run per scene, so its takes must stand together / 同一场的镜被拆开了，请看 cluster/cuts/SS.json')
    if o.scenes:
        S={int(re.match(r'\d+',x)[0]) if re.match(r'\d+[a-z]?$',x) else die(f'bad scene {x}') for x in re.split(r'[, ]+',o.scenes.strip())};no=S-{key(k)[0] for k in ALL}
        if no:die(f'no takes for scene {sorted(no)} / 没有这一场')
        sel=[k for k in ALL if key(k)[0] in S];tag='-'.join(f'{x:02d}' for x in sorted(S))
    if o.takes:
        S=[x for x in re.split(r'[, ]+',o.takes.strip()) if x];no=[x for x in S if x not in T]
        if no:die(f'no such take {no} / 没有这一镜')
        sel=[k for k in sel if k in S] if o.scenes else [k for k in ALL if k in S];tag='_'.join(sel)
    if len(tag)>60:tag=tag[:50]+'_'+hashlib.md5(tag.encode()).hexdigest()[:6]
    if not sel:die('nothing selected / 一镜都没选上')
    whole=len(sel)==len(ALL) and not o.takes and not o.scenes
    clips=os.path.join(C,'work','clips',res+h);name=lambda ns:os.path.abspath(o.output) if o.output else os.path.join(C,'out',*(('scenes',tag) if tag else ('The_Under-ground',)))+f'_{res}{h}{"_nosubs" if ns else ""}.mp4'
    MODES=[True] if o.nosubs else [False] if tag or o.output else [False,True]      # True: without captions
    for d in(clips,os.path.join(C,'work','subs',res),os.path.dirname(name(0))):os.makedirs(d,exist_ok=True)
    FF=find_ffmpeg()
    if os.path.sep in FF:FF=os.path.abspath(FF)
    ver=sp.run([FF,'-version'],capture_output=True,text=True).stdout.split('\n')[0];say(f'{len(sel)} takes, {sum(T[k] for k in sel)} frames, {res}p{" half (odd frames only)" if o.half else ""}, {ver.split(" Copyright")[0]}, {CPU} cores')

    for f in glob.glob(os.path.join(clips,'.tmp_*'))+glob.glob(os.path.join(C,'work','sound','.tmp_*')):      # left by a machine that died
        try:
            if time.time()-os.path.getmtime(f)>86400:os.remove(f)
        except OSError:pass

    # frames
    J=[];gaps=[]
    for k in sel:
        f,bad,fp,ext=scan(k,T[k],res,o.step);need=len(f);miss=[i*o.step+1 for i,x in enumerate(f) if not x];J.append(dict(take=k,files=f,fp=fp,ext=ext,n=T[k]))
        if len(miss)==need and not bad:gaps.append(f'{k}: not rendered at all, {need} frames / 整镜没渲')
        elif miss:gaps.append(f'{k}: {len(miss)} of {need} missing / 缺帧: {runs(miss,o.step)}'+(f'   (bad files / 坏帧: {", ".join(f"{i} {w}" for i,w in bad[:8])}{" ..." if len(bad)>8 else ""})' if bad else ''))
    if gaps:
        if not o.allow_missing:die(f'{len(gaps)} takes are incomplete in {C}/out/{res} / 有 {len(gaps)} 镜没渲完：',*gaps,'Render them, or add --allow-missing to see the film anyway. / 先补渲，或者加 --allow-missing 先看个大概。')
        for g in gaps:warn(g)

    check_look(o,J)

    # captions: one file per scene; a clip is keyed by the caption lines that fall inside it, so a changed caption re-encodes only the takes that show it
    CAP={};scenes=list(dict.fromkeys(k.split('-')[0] for k in sel))
    if False in MODES:
        font_check();SL=slugs();none=[]
        for sc in scenes:
            L=[k for k in ALL if k.split('-')[0]==sc];a,E,head,no=scene_subs(sc,L,META,SL.get(int(sc),[]));none+=[k for k in no if k in sel];off=0
            if SL and int(sc) not in SL:say(f'scene {sc} has no time and place caption (not in slugs.json) / 这一场不打时间地点')
            f=os.path.join('work','subs',res,f'{sc}.{hashlib.sha256(a.encode()).hexdigest()[:12]}.ass');put(os.path.join(C,f),a)
            for k in L:
                mine=[l for x,y,l in E if x<(off+T[k])/FPS and y>off/FPS]
                if mine:CAP[k]=(f,off,hashlib.sha256((head+'\n'.join(mine)).encode()).hexdigest())
                off+=T[k]
        if none:warn(f'no captions file (subs/<take>.json) for {len(none)} takes: {" ".join(none[:12])}{" ..." if len(none)>12 else ""} / 这些镜没有字幕文件')
    fonts=sorted((os.path.basename(f),os.path.getsize(f)) for f in glob.glob(os.path.join(C,'fonts','Film*')));sett=json.dumps([VERSION,o.step,ver,res,x264(o),vf(o,seed='x')]);todo={};order={}
    def add(j,fn,k):
        j['fn']=fn;j['key']=hashlib.sha256(k.encode()).hexdigest();j['out']=os.path.join(clips,f"{j['take']}.{j['key'][:16]}.mp4")      # the name carries the fingerprint of everything that went in
        if o.force or not os.path.exists(j['out']):todo[j['out']]=j
        else:
            try:os.utime(j['out'])
            except OSError:pass
        return j
    for ns in([True] if o.nosubs else [False,True]):      # the version without captions costs almost nothing when made along with the other
        order[ns]=[]
        for j in J:
            f,off,h_=(None,0,None) if ns else CAP.get(j['take'],(None,0,None));order[ns].append(add(dict(j,subs=f,off=off),encode_take,json.dumps([sett,j['take'],j['ext'],j['fp'],[h_,off,fonts] if f else None])))

    # title and credits; the sound mix always covers the whole film, cards included
    cj=os.path.join(C,'cards','cards.json');cards=rj(cj) if os.path.exists(cj) else {};LAY=[[k,T[k],None] for k in ALL]
    if whole and not cards:warn('no cluster/cards/cards.json, film has no credits / 没有片尾')
    for nm in('credits','title'):
        c=cards.get(nm)
        if not c or c.get('enabled') is False or c.get('place')=='none':continue
        src=os.path.join(C,c['file'])
        if not os.path.exists(src):
            if whole:warn(f'card {src} is missing / 字卡文件不在')
            continue
        n,_=packets(src)
        if not n:die(f'cannot read {src} / 字卡读不了')
        pl=c.get('place','first' if nm=='title' else 'last');m=re.fullmatch(r'(after|before):(\S+)',pl)
        i=0 if pl=='first' else len(LAY) if pl=='last' else next((x+(m[1]=='after') for x,y in enumerate(LAY) if y[0]==m[2]),None) if m else None
        if i is None:warn(f'cards.json: place "{pl}" not found, using the default / 字卡位置写得不对，按默认放');i=0 if nm=='title' else len(LAY)
        LAY.insert(i,['card_'+nm,n,dict(c,src=src)])
        if whole and not o.no_cards:
            with open(src,'rb') as f:hh=hashlib.sha256(f.read()).hexdigest()
            j=add(dict(take='card_'+nm,src=src,n=n),encode_card,sett+hh)
            for ns in order:order[ns].insert(i,j)
    at=0
    for x in LAY:x.insert(1,at);at+=x[2]
    for a,b in zip(order.get(False,[]),order[True]):
        if a['out']!=b['out'] and a['out'] in todo and b['out'] in todo and a['take'][:5]!='card_':todo[a['out']]['also']=todo.pop(b['out'])
    todo=list(todo.values())

    # encode
    ready=len({j['out'] for v in order.values() for j in v})-len(todo)-sum('also' in j for j in todo)
    say(f'{ready} clips up to date, {len(todo)} to encode ({o.jobs} at once, {o.threads} threads each)');done=[0,0];tot=sum(j['n'] for j in todo) or 1;lock=threading.Lock();t1=time.time()
    def work(j):
        if STOP:raise RuntimeError('stopped')
        j['fn'](o,j)
        with lock:
            done[0]+=1;done[1]+=j['n'];s=time.time()-t1;say(f'encoded {j["take"]} ({done[0]}/{len(todo)}) {os.path.getsize(j["out"])/1e6:.1f} MB, {done[1]/s:.1f} fps, about {s/done[1]*(tot-done[1])/60:.0f} min left')
    fail=[]
    with ThreadPoolExecutor(o.jobs) as ex:
        F=[ex.submit(work,j) for j in todo]
        for f in F:
            try:f.result()
            except (RuntimeError,OSError) as e:fail.append(str(e))
    if fail:die(*fail,'Finished clips are kept; run the same command again. / 做好的分段都留着，修好后再跑同一条命令。')

    # sound: this film's part of the one big mix, cut at exact samples
    big,mixinfo=master([tuple(x) for x in LAY],T);A={x[0]:x[1] for x in LAY};raw=tmp(os.path.join(C,'work','sound.f32'));N=0;starts=[];blocks=[]
    for j in order[MODES[0]]:
        t=j['take']
        if t[:5]!='card_' and (not starts or starts[-1][0]!=t.split('-')[0]):starts.append([t.split('-')[0],t,N,0])
        if t[:5]!='card_':starts[-1][3]+=j['n']
        if blocks and sum(blocks[-1])==A[t]:blocks[-1][1]+=j['n']
        else:blocks.append([A[t],j['n']])
        N+=j['n']
    with open(raw,'wb') as out,open(big,'rb') as b:
        for a,n in blocks:
            b.seek(a*SPF*8);left=n*SPF*8;ramp=144 if len(blocks)>1 or not whole else 0;first=True      # 3 ms at the cuts, only to avoid clicks
            while left:
                q=b.read(min(left,1<<22))
                if not q:die('sound mix is too short / 混音文件短了')
                left-=len(q)
                if ramp and (first or not left):
                    z=array.array('f',q);k=len(z)//2
                    for i in range(min(ramp,k)):
                        if first:z[2*i]*=i/ramp;z[2*i+1]*=i/ramp
                        if not left:z[2*(k-1-i)]*=i/ramp;z[2*(k-1-i)+1]*=i/ramp
                    q=z.tobytes()
                out.write(q);first=False
    if os.path.getsize(raw)!=N*SPF*8:die('sound length is wrong, disk full? / 声音长度不对，是不是磁盘满了')
    rin=['-f','f32le','-ar',str(SR),'-ac','2','-i',raw];gain=0;aac=tmp(os.path.join(C,'work','sound.m4a'))
    for lap in range(6):    # the encoder can overshoot a little: then the whole thing goes down by that much
        r=sp.run([FF,'-hide_banner','-v','error','-y',*rin,'-af',f'volume={gain:.2f}dB:precision=float','-c:a','aac','-aac_coder','fast','-b:a','256k','-ar',str(SR),'-f','mp4',aac],capture_output=True,text=True,errors='replace')
        if r.returncode:die('sound encoding failed / 声音编码失败：'+r.stderr[-900:])
        I,P=loudness(['-i',aac])
        if P<=-1.5:break
        gain-=P+1.6
    os.remove(raw)
    for ns in MODES:join(o,order[ns],name(ns),aac,N,clips)

    print('\nstart         scene  first take  length / 每场起点')
    for a,t,s,n in starts:print(f'{tc(s)}     {a:5}  {t:10}  {n/FPS:7.2f}s')
    print(f'\nOK  '+'\n    '.join(name(ns) for ns in MODES)+f'\n    {N} frames = {tc(N)} at 30 fps, {SIZE[res][0]}x{SIZE[res][1]}, {" + ".join(f"{os.path.getsize(name(ns))/1e6:.1f}" for ns in MODES)} MB\n    sound {I:.1f} LUFS, true peak {P:.1f} dBTP; whole film {mixinfo["lufs"]} LUFS\n    took {(time.time()-t0)/60:.1f} min')
    if WARN:
        print(f'\n{len(WARN)} warnings / 提醒：')
        for w in WARN:print('  -',w)
def stop(*a):
    STOP.append(1)
    for p in list(PROCS):
        try:p.kill()
        except OSError:pass
    raise KeyboardInterrupt
if __name__=='__main__':
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:main()
    except KeyboardInterrupt:die('stopped; run the same command again to continue / 停了，再跑同一条命令会接着做')
    finally:clean()
