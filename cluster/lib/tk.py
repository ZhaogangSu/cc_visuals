"""Shared helpers (runs in plain python3 and inside Blender; stdlib only)."""
import os,json,glob,re
LIB=os.path.dirname(os.path.abspath(__file__));C=os.path.dirname(LIB);ROOT=os.path.dirname(C)
PARTS=os.path.join(ROOT,'film_parts');WORK=os.path.join(C,'work');OUT=os.path.join(C,'out')
SIZE={'270':(480,270),'540':(960,540),'720':(1280,720),'1080':(1920,1080),'2160':(3840,2160),'180':(320,180)}
def key(t):
    m=re.match(r'(\d+)-(\d+)$',t);return (int(m[1]),int(m[2])) if m else (999,0)
def cuts():
    """{'05':[['05-01',435],...],'06a':[...]} from cluster/cuts/: which takes are in the film, in which order"""
    r={}
    for p in glob.glob(os.path.join(C,'cuts','*.json')):
        k=os.path.basename(p)[:-5]
        if not re.fullmatch(r'\d\d[ab]?',k):continue
        try:r[k]=[[x['take'],int(x['frames'])] for x in json.load(open(p,encoding='utf-8-sig'))['takes']]
        except (ValueError,KeyError,TypeError):print('cannot read',p)
    return r
def takes(everything=False):
    """every take. j['root'] is the folder that holds the cluster/ its author worked in (film_parts/<machine>/, outside cluster/ so that '/cluster/' appears once in a path), so each take runs with exactly the files it was tested with"""
    r={}
    for p in glob.glob(os.path.join(PARTS,'*','cluster','takes','*','take.json'))+glob.glob(os.path.join(C,'takes','*','take.json')):
        try:j=json.load(open(p,encoding='utf-8-sig'))
        except ValueError:continue
        n=os.path.basename(os.path.dirname(p))
        if not re.match(r'\d\d-\d+$',n) or not isinstance(j.get('frames'),int) or j['frames']<1:continue
        j.update(take=n,root=os.path.normpath(os.path.join(p,'..','..','..','..')),set=os.path.basename(j.get('set') or 'none'));r.setdefault(n,j)
    CU={} if everything else cuts();pos={x[0]:(k,i) for k,v in CU.items() for i,x in enumerate(v)}
    def part(n):
        s,k=n[:2],n[:2]+('b' if int(n[3:])>50 else 'a');return s if s in CU else k if k in CU else None
    def order(j):
        n=j['take'];s=n[:2];q='b' if int(n[3:])>50 else 'a';return (int(s),q if pos.get(n,(s,))[0]!=s else 'a',pos[n][1] if n in pos else int(n[3:]))
    return sorted((j for j in r.values() if not part(j['take']) or j['take'] in pos),key=order)
def take(name):return next(j for j in takes() if j['take']==name)
def blend(j):return os.path.join(j['root'],'cluster','sets',j['set'])
def script(j):return os.path.join(j['root'],'cluster','takes',j['take'],'take.py')
def frame(res,name,f,ext='png'):return os.path.join(OUT,str(res),name,f'{name}_{f:04d}.{ext}')
def good(p):
    """complete image file? (header + end marker), cheap"""
    try:
        n=os.path.getsize(p)
        if n<400:return False
        with open(p,'rb') as h:
            a=h.read(26);h.seek(-12,2);z=h.read(12)
        if a[:8]==b'\x89PNG\r\n\x1a\n':return z[4:8]==b'IEND'
        return a[:2]==b'\xff\xd8' and z[-2:]==b'\xff\xd9'
    except OSError:return False
def find(res,name,f):
    for e in('png','jpg'):
        p=frame(res,name,f,e)
        if good(p):return p
def missing(res,name,n):
    d=os.path.join(OUT,str(res),name)
    have=set(os.listdir(d)) if os.path.isdir(d) else set()
    return [f for f in range(1,n+1) if not ((f'{name}_{f:04d}.png' in have or f'{name}_{f:04d}.jpg' in have) and find(res,name,f))]
def pick(all_,sel):
    """'05', '05-03', '05,07-02' or 'all'"""
    if not sel or sel=='all':return all_
    s=set(sel.replace(' ',',').split(','));return [j for j in all_ if j['take'] in s or j['take'][:2] in s]

# ---- quality, devices ----
GPU=['OPTIX','CUDA','HIP','ONEAPI','METAL']
def spp(res,gpu):return {'270':48,'540':256,'720':224,'1080':192,'2160':96}.get(str(res),64) if gpu else {'270':12,'540':32,'720':28,'1080':24}.get(str(res),16)
def devices(P,t):
    try:P.compute_device_type=t
    except TypeError:return []
    try:P.refresh_devices()
    except Exception:
        try:P.get_devices()
        except Exception:return []
    return [d for d in P.devices if d.type==t]
def rss():
    try:
        import resource,sys as y;return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1e9 if y.platform=='darwin' else 1e6)
    except Exception:return 0

# ---- frame runs and claims (mkdir is atomic, also on NFS) ----
RUN=24          # frames per claim; must be the same on every machine
def chunks(name,n,half=False,part='1/1'):
    """half: odd frames only. part i/n: every n-th run, for machines without a shared disk"""
    i,m=map(int,part.split('/'));h=sum(map(ord,name))
    for c in range((n+RUN-1)//RUN):
        if (c+h)%m!=i-1:continue
        yield c,[f for f in range(c*RUN+1,min(n,(c+1)*RUN)+1) if not half or f%2]
def _q(res):
    d=os.path.join(WORK,'claims',str(res));os.makedirs(d,exist_ok=True);return d
def now(d):     # the file server's clock, so machines with wrong clocks do not matter
    import tempfile
    h,p=tempfile.mkstemp(dir=d,prefix='.t');os.close(h);t=os.stat(p).st_mtime;os.unlink(p);return t
STALE=300
def claim(res,name,i,owner=''):
    d=_q(res);p=os.path.join(d,f'{name}_{i:03d}')
    for _ in range(2):
        try:
            os.mkdir(p)
            with open(os.path.join(p,'who'),'w') as f:f.write(owner)
            return p
        except FileExistsError:
            try:
                if now(d)-os.stat(p).st_mtime<STALE:return None
                g=f'{p}.dead{os.getpid()}';os.rename(p,g);release(g)      # its machine died: rename is atomic, one winner
            except OSError:return None
def release(p):
    for f in('who',):
        try:os.unlink(os.path.join(p,f))
        except OSError:pass
    try:os.rmdir(p)
    except OSError:pass
def mine(res,owner):
    d=_q(res)
    for x in os.listdir(d):
        p=os.path.join(d,x)
        try:
            if open(os.path.join(p,'who')).read().startswith(owner):yield p
        except OSError:pass
def claimed(res):
    d=_q(res);t=now(d);r=set()
    for x in os.listdir(d):
        try:
            if x[0]!='.' and '.dead' not in x and t-os.stat(os.path.join(d,x)).st_mtime<STALE:r.add(x)
        except OSError:pass
    return r
def stats(name):
    r=[]
    try:
        for l in open(os.path.join(WORK,'stats',name+'.csv')):
            x=l.strip().split(',')
            if len(x)>=9:r.append(dict(res=x[0],frame=int(x[1]),sec=float(x[2]),dev=x[3],spp=int(x[4]),threads=int(x[5]),host=x[6],rss=float(x[7]),first=x[8]=='1'))
    except OSError:pass
    return r
