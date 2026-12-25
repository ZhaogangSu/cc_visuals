
import json,subprocess,os
from PIL import Image
H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'ph');curl=lambda *a:subprocess.run(['curl','-sf','-A','asset-fetch/1.0',*a],capture_output=True,check=True).stdout
def dl(u,p,sz,q):
    p=os.path.join(H,p);os.makedirs(os.path.dirname(p),exist_ok=True)
    if not os.path.exists(p):
        curl(u,'-o',p)
        if p.endswith('.jpg'): im=Image.open(p);im.load();im.resize((min(sz,im.width),)*2,Image.LANCZOS).save(p,quality=q)
for t,sz in(('leather_red_02',2048),('velour_velvet',1024),('dirty_carpet',1024)):
    d=json.loads(curl('https://api.polyhaven.com/files/'+t))
    for k in('Diffuse','Rough','nor_gl'):
        if k in d and '2k' in d[k] and not(t=='leather_red_02' and k=='Diffuse'): dl(d[k]['2k']['jpg']['url'],f'tx/{t}_{k.lower()}.jpg',sz,88)
g=json.loads(curl('https://api.polyhaven.com/files/television_02'))['gltf']['2k']['gltf'];dl(g['url'],'tv/tv.gltf',0,0)
for p,v in g['include'].items(): dl(v['url'],'tv/'+p,2048 if 'nor' not in p else 1024,88)

mk=os.path.join(H,'tv','.去字')
if not os.path.exists(mk):
    for k in('diff','arm','nor_gl'):
        p=os.path.join(H,f'tv/textures/television_02_{k}_2k.jpg');im=Image.open(p);im.load();s=im.width/2048
        b=lambda *a:tuple(round(v*s) for v in a);q=im.crop(b(558,1070,582,1145));im.paste(q,b(558,916));im.paste(q.transpose(Image.FLIP_TOP_BOTTOM),b(558,991));im.save(p,quality=90)
    open(mk,'w').close()
