"""render script"""
import os,json,glob,re
LIB=os.path.dirname(os.path.abspath(__file__));C=os.path.dirname(LIB);ROOT=os.path.dirname(C)
WORK=os.path.join(C,'work');OUT=os.path.join(C,'out')
SIZE={'540':(960,540),'720':(1280,720),'1080':(1920,1080),'2160':(3840,2160),'180':(320,180)}
def key(t):
    m=re.match(r'(\d+)-(\d+)$',t);return (int(m[1]),int(m[2])) if m else (999,0)
def takes():
    r=[]
    for p in glob.glob(os.path.join(C,'takes','*','take.json')):
        j=json.load(open(p,encoding='utf-8'));j['take']=os.path.basename(os.path.dirname(p));r.append(j)
    return sorted(r,key=lambda j:key(j['take']))
def take(name):
    j=json.load(open(os.path.join(C,'takes',name,'take.json'),encoding='utf-8'));j['take']=name;return j
def frame(res,name,f,ext='png'):return os.path.join(OUT,str(res),name,f'{name}_{f:04d}.{ext}')
def good(p):
    """render script"""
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
    """render script"""
    if not sel or sel=='all':return all_
    s=set(sel.replace(' ',',').split(','));return [j for j in all_ if j['take'] in s or j['take'][:2] in s]
