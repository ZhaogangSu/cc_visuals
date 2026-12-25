"""render script"""
import bpy, json, math, os, random, re
from mathutils import Vector as V, Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); SETS=os.path.join(os.path.dirname(HERE),'sets'); BLEND=os.path.join(SETS,'props_hats.blend'); TABLE=os.path.join(HERE,'hats16.json')
FILES={'props_hats.blend':['HAT_benny','HAT_benny_hero','HAT_knit1','HAT_knit2','HAT_knit3','HAT_knit4'],
       'hero/hats_crowd.blend':['HAT_cap1','HAT_cap2','HAT_cap3','HAT_cap4','HAT_cap5','HAT_cap6','HAT_trapper','HAT_trapper2','HAT_beret','HAT_beret2','HAT_rain','HAT_felt','HAT_felt2'],
       'hero/knit_hat.blend':['HERO_knit_hat','HAT_knit_lod'],'hero/hat_felt.blend':['HERO_hat_felt'],'hero/hat_caps.blend':['HERO_hat_cap','HERO_hat_kid'],'hero/hat_trapper.blend':['HERO_hat_trapper'],'hero/hat_soft.blend':['HERO_hat_beret','HERO_hat_rain']}
KINDS=[k for v in FILES.values() for k in v]; CROWD=[k for k in KINDS if k.startswith('HAT_') and 'benny' not in k]

def wine(names):
    """render script"""
    f=lambda c:(c[2]*.95,c[0]*.32+c[2]*.03,c[1]*.42,1) if c[2]>c[0]*1.25 else tuple(c)
    seen=set()
    for n in names:
        for o in bpy.data.collections[n].objects:
            for sl in o.material_slots:
                m=sl.material
                if not m or m.name in seen or not m.node_tree or any(k in m.name.upper() for k in('ICE','SALT','SCALE','BEAD','DROP')): continue
                seen.add(m.name)
                for nd in m.node_tree.nodes:
                    for i in nd.inputs:
                        if i.type=='RGBA' and not i.is_linked: i.default_value=f(i.default_value)
                    if nd.type=='VALTORGB':
                        for e in nd.color_ramp.elements: e.color=f(e.color)
                    if nd.type=='RGB': nd.outputs[0].default_value=f(nd.outputs[0].default_value)

def append(kinds=None):
    """render script"""
    kinds=kinds or KINDS
    for f,ks in FILES.items():
        miss=[k for k in ks if k in kinds and k not in bpy.data.collections]
        if not miss: continue
        with bpy.data.libraries.load(os.path.join(SETS,f)) as (x,y): y.collections=[k for k in miss if k in x.collections]
        if 'knit' in f or 'props' in f: wine([k for k in miss if ('knit' in k or 'benny' in k) and k in bpy.data.collections])
    return {k:bpy.data.collections[k] for k in kinds if k in bpy.data.collections}

def put(kind,pos,rot=(0,0,0),scale=1.0,name=None,role=''):
    """render script"""
    e=bpy.data.objects.new(name or kind,None); e.empty_display_size=.05; e.instance_type='COLLECTION'; e.instance_collection=append([kind])[kind]
    e.location=pos; e.rotation_euler=rot; e.scale=(scale,)*3; e['kind']=kind; e['role']=role
    c=bpy.data.collections.get('HATS')
    if not c: c=bpy.data.collections.new('HATS'); bpy.context.scene.collection.children.link(c)
    c.objects.link(e); return e

def put_crates(L,off=lambda x,y:False):
    """render script"""
    c=bpy.data.collections.get('HATBOXES')
    if not c: c=bpy.data.collections.new('HATBOXES'); bpy.context.scene.collection.children.link(c)
    out=[]
    for i,b in enumerate(L):
        src=bpy.data.objects.get(b['m'])
        if not src or off(*b['p'][:2]): continue
        o=bpy.data.objects.new(f'HATBOX_{i:02d}',src.data); o.location=b['p']; o.rotation_euler=b['r']; o.scale=src.scale; o['mesh']=b['m']; c.objects.link(o); out.append(o)
        for a,q in zip(o.material_slots,src.material_slots):
            if q.link=='OBJECT': a.link='OBJECT'; a.material=q.material
    return out

def place_all(seed=16,ymin=-90,ymax=45,skip=None,check=True,crates=True,clear=()):
    D=json.load(open(TABLE,encoding='utf-8')); D=D.get(str(seed)) or solve(seed); T=D['hats']; S=bpy.context.scene; ok=[]
    off=lambda x,y: any((x-a)**2+(y-b)**2<r*r for a,b,r in clear)
    if crates: put_crates(D['crates'],off)
    if check:
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    for i,h in enumerate(T):
        p=V(h['p'])
        if not ymin<=p.y<=ymax or off(p.x,p.y) or (not crates and h['on'].startswith('HATBOX')) or (skip and skip(h['k'],p)): continue
        if check:
            hit,q,*_=S.ray_cast(dg,p+V((0,0,.30)),V((0,0,-1)),distance=.6)
            if not hit or abs(q.z-p.z)>.035: continue
        ok.append((i,h,p))
    return [(put(h['k'],p,h['r'],h['s'],f'HAT_{i:03d}',h.get('role','')),p) for i,h,p in ok]

GOOD=('HATBOX','泡沫箱','蜡纸箱白','黄纸箱','冰面','台秤','磅秤','空箱','鱼箱','Wilson坐的箱','叉车','白桶','蓝桶','龙虾木箱','金枪鱼钢台','大砧板','旗鱼钢台','旗鱼碎冰','不锈钢冰槽','plastic_crate_','industrial_storage_cart','metal_trash_can','挂秤')
SOFT=('冰面','旗鱼碎冰')
class Rays:
    """render script"""
    def __init__(s,y0=-93,y1=48):
        import numpy as np
        from mathutils.bvhtree import BVHTree
        s.cell={}; dg=bpy.context.evaluated_depsgraph_get(); tree={}
        for i in dg.object_instances:
            o=i.object
            if o.type!='MESH' or o.hide_render or (i.parent and i.parent.hide_render) or not len(o.data.polygons): continue
            M=i.matrix_world.copy(); b=[M@V(c) for c in o.bound_box]; lo=[min(q[k] for q in b) for k in range(3)]; hi=[max(q[k] for q in b) for k in range(3)]
            if hi[1]<y0 or lo[1]>y1 or lo[2]>2.3 or hi[2]<.03 or hi[0]<-10 or lo[0]>10 or hi[1]-lo[1]>60: continue
            k=o.data.as_pointer()
            if k not in tree: tree[k]=BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices for p in o.data.polygons])
            e=(re.sub(r'[.\d]+$','',o.original.name) if o.original.name[-1].isdigit() else o.original.name,M,M.inverted(),tree[k],lo,hi)
            for a in range(math.floor(lo[0]),math.floor(hi[0])+1):
                for c in range(math.floor(lo[1]),math.floor(hi[1])+1): s.cell.setdefault((a,c),[]).append(e)
    def down(s,x,y,z=2.3):
        best=(0.,'floor',V((0,0,1)))
        for n,M,I,t,lo,hi in s.cell.get((math.floor(x),math.floor(y)),()):
            if not(lo[0]<=x<=hi[0] and lo[1]<=y<=hi[1]) or hi[2]<=best[0]: continue
            a=I@V((x,y,z)); d=(I.to_3x3()@V((0,0,-1))); q,N,_,_=t.ray_cast(a,d)
            if q is None: continue
            w=M@q
            if best[0]<w.z<z: best=(w.z,n,(I.transposed().to_3x3()@N).normalized())
        return best

_PROF={}
def verts(kind):
    """render script"""
    import numpy as np
    if kind not in _PROF:
        L=[]
        for o in append([kind])[kind].objects:
            if o.type!='MESH' or len(o.data.vertices)<800: continue
            a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); L.append(a.reshape(-1,3))
        a=np.concatenate(L); _PROF[kind]=a[::max(1,len(a)//6000)]
    return _PROF[kind]
CELL=.022
def cells(kind,yaw,s=1.0):
    """render script"""
    import numpy as np
    a=verts(kind)*s; c,q=math.cos(yaw),math.sin(yaw); x=a[:,0]*c-a[:,1]*q; y=a[:,0]*q+a[:,1]*c; k=np.round(np.stack([x,y],1)/CELL).astype(int); C={}
    for (i,j),z in zip(map(tuple,k),a[:,2]):
        b=C.get((i,j)); C[(i,j)]=(min(z,b[0]),max(z,b[1])) if b else (z,z)
    return C
def fit(R,kind,x,y,yaw,s=1.0,taken=(),good=GOOD):
    """render script"""
    import numpy as np
    z0,n0,N0=R.down(x,y)
    if not .10<z0<2.02 or not n0.startswith(good): return None
    soft=n0.startswith(SOFT); C=cells(kind,yaw,s); K=list(C); D=np.array(K)*CELL; lo=np.array([C[k][0] for k in K])
    if any((round(x/CELL)+a+u,round(y/CELL)+b+v) in taken for a,b in K for u,v in((0,0),(1,0),(-1,0),(0,1),(0,-1))): return None
    h=np.empty(len(K)); on=np.zeros(len(K),bool)
    for i in np.argsort(-np.hypot(D[:,0],D[:,1])):
        z,n,_=R.down(x+D[i,0],y+D[i,1])
        if z>z0+(.07 if soft else .03): return None
        h[i]=z; on[i]=n.startswith(good)
    low=lo<.014; near=low&(h>z0-(.07 if soft else .02))
    if near.sum()<max(6,.55*low.sum()): return None
    c=np.zeros(3)
    if soft or N0.z<.9995:
        c,*_=np.linalg.lstsq(np.c_[D[near],np.ones(near.sum())],h[near],rcond=None)
        if math.hypot(c[0],c[1])>.40: return None
        plane=D@c[:2]+c[2]
    else: plane=np.full(len(K),z0)
    r=h-plane-lo; z=r.max()
    if r.max()-np.quantile(r[near],.90)>.016: return None
    z=min(z,np.quantile(r[near],.90)+.004) if soft else z
    if z>(.022 if soft else .009): return None
    touch=near&on&(z+lo-(h-plane)<(.014 if soft else .008)); sh=touch.sum()/low.sum()
    if sh<.45 or len({(a>0,b>0) for a,b in D[touch]})<4 or np.hypot(*D[touch].mean(0))>.045: return None
    N=V((-c[0],-c[1],1)).normalized() if soft or N0.z<.9995 else V((0,0,1)); return float(z+(c[2] if soft or N0.z<.9995 else z0)),N,n0,sh

def solve(seed=16,total=1000,log=None):
    R=Rays(); r=random.Random(seed); out=[]; pos=[]; boxes=[]
    kinds=[(n,flip) for n,flip in(('空箱0',True),('泡沫箱',False),('蜡纸箱白',False),('空箱3',True),('黄纸箱',False)) for n in[next((o.name for o in bpy.data.objects if o.name==n or (o.name.startswith(n) and o.name[len(n):len(n)+1] in '._0123456789' and '空' not in o.name[1:])),None)] if n]
    if log: log('box meshes',kinds)
    def cluster(x,y):
        """render script"""
        for i in range(12):
            a=i*math.tau/12
            if R.down(x+.55*math.cos(a),y+.62*math.sin(a))[0]>.03 or R.down(x+.28*math.cos(a),y+.3*math.sin(a))[0]>.03: return False
        n=r.choice([2,2,3]); yaw=r.uniform(-.25,.25)+math.pi/2
        for j in range(n):
            cx,cy=x+r.uniform(-.05,.05),y+(j-(n-1)/2)*.60; z=0
            for lv in range(r.choice([1,1,2,2,3])):
                m,flip=r.choice(kinds); bb=[V(c) for c in bpy.data.objects[m].bound_box]; sc=bpy.data.objects[m].scale; lo,hi=[min(b.z for b in bb)*sc.z,max(b.z for b in bb)*sc.z]
                wide=(max(b.x for b in bb)-min(b.x for b in bb))*sc.x>(max(b.y for b in bb)-min(b.y for b in bb))*sc.y
                e=[math.pi if flip else 0,0,yaw-(math.pi/2 if wide else 0)+r.uniform(-.07,.07)]; boxes.append(dict(m=m,p=[round(cx+r.uniform(-.03,.03),3),round(cy+r.uniform(-.02,.02),3),round(z+(hi if flip else -lo)+.001,4)],r=[round(v,4) for v in e])); z+=hi-lo
        return True
    def bank(s,y0,y1):
        """render script"""
        y=y0; run=r.uniform(3.2,5.2); W=[k for k in kinds if '空' not in k[0]]
        while y>y1:
            if run<0: y-=r.uniform(.55,.95); run=r.uniform(3.2,5.6)
            for t,x in enumerate((3.42,3.92,4.42,4.92)):
                if r.random()<.05: continue
                cx,cy=s*(x+r.uniform(-.03,.05)),y+r.uniform(-.03,.03)
                if max(R.down(cx+a,cy+b)[0] for a in(-.27,0,.27) for b in(-.36,0,.36))>.03: continue
                z=0; yaw=math.pi/2+r.uniform(-.05,.05)
                for lv in range(max(1,t+1-(r.random()<.30)-(t==3))):
                    m,flip=r.choice(W); q=bpy.data.objects[m]; bb=[c[:] for c in q.bound_box]; lo,hi=[f(c[2] for c in bb)*q.scale.z for f in(min,max)]; wide=(max(c[0] for c in bb)-min(c[0] for c in bb))*q.scale.x>(max(c[1] for c in bb)-min(c[1] for c in bb))*q.scale.y
                    boxes.append(dict(m=m,p=[round(cx+r.uniform(-.015,.015),3),round(cy+r.uniform(-.012,.012),3),round(z-lo+.001,4)],r=[0,0,round(yaw-(0 if wide else math.pi/2)+r.uniform(-.03,.03)+(math.pi if r.random()<.5 else 0),4)])); z+=hi-lo
            y-=.70; run-=.70
    bank(-1,9.0,-14.2); bank(1,10.4,-12.6)
    for y in [43-3.3*i for i in range(41)]:
        for s in(-1,1):
            if -16<y<17: continue
            for t in range(12):
                if cluster(s*r.uniform(3.5,5.2),y+r.uniform(-1.6,1.6)): break

    for x,y,yaw,st in((-4.25,11.0,.35,'空箱0 泡沫箱0'),(-4.30,12.75,-.2,'泡沫箱0 空箱0 蜡纸箱白0'),(-2.95,12.0,.2,'空箱3 泡沫箱0'),(-2.88,12.47,.17,'空箱0 泡沫箱0'),(2.05,-14.4,.2,'蜡纸箱白0 空箱0 泡沫箱0')):
        if log: log('stack floor',x,y,max(R.down(x+a,y+b)[0] for a in(-.4,0,.4) for b in(-.4,0,.4)))
        z=0
        for m in st.split():
            q=bpy.data.objects.get(m)
            if not q: continue
            lo,hi=[f(c[2] for c in q.bound_box)*q.scale.z for f in(min,max)]; flip=m.startswith('空'); boxes.append(dict(m=m,p=[x,y,round(z+(hi if flip else -lo)+.001,4)],r=[math.pi if flip else 0,0,yaw+r.uniform(-.08,.08)])); z+=hi-lo
    put_crates(boxes); bpy.context.view_layer.update(); R=Rays()
    taken=set()
    def add(kind,x,y,yaw,f,s=1.0,role=''):
        m=V((0,0,1)).rotation_difference(f[1]).to_matrix()@Matrix.Rotation(yaw,3,'Z'); out.append(dict(k=kind,p=[round(x,4),round(y,4),round(f[0],4)],r=[round(v,4) for v in m.to_euler()],s=round(s,3),on=f[2],role=role)); pos.append((x,y))
        taken.update((round(x/CELL)+a,round(y/CELL)+b) for a,b in cells(kind,yaw,s))
    def near(kind,role,x,y,yaw,rad,zlo=.2,good=GOOD,turn=0.):
        A=[]
        for a in [x-rad+.03*i for i in range(int(rad*2/.03)+1)]:
            for b in [y-rad+.03*i for i in range(int(rad*2/.03)+1)]:
                for w in((yaw,) if not turn else (yaw,yaw+turn,yaw-turn)):
                    f=fit(R,kind,a,b,w,1.0,taken,good)
                    if f and f[0]>zlo: A.append(((a-x)**2+(b-y)**2-.004*f[3],a,b,w,f))
        if log: log(role,len(A),A and min(A,key=lambda q:q[0])[1:])
        if A: _,a,b,w,f=min(A,key=lambda q:q[0]); add(kind,a,b,w,f,1.0,role)
    near('HERO_knit_hat','benny',-6.06,9.97,2.76,.22,good=SOFT,turn=.3)
    near('HERO_hat_cap','scal_cap',-4.25,11.0,-2.18,.14); near('HERO_hat_trapper','scal_trapper',-4.30,12.75,-2.05,.14); near('HERO_hat_rain','scal_orange',-2.92,12.22,-2.50,.26,turn=.3); near('HERO_hat_kid','last',2.05,-14.4,-.55,.14)

    W=['HAT_knit_lod']*12+['HAT_knit1']*9+['HAT_knit2']*12+['HAT_knit3']*8+['HAT_knit4']*12+['HAT_cap1']*8+['HAT_cap2']*7+['HAT_cap3']*6+['HAT_cap4']*6+['HAT_cap5']*5+['HAT_cap6']*5+['HAT_trapper']*5+['HAT_trapper2']*3+['HAT_beret']*4+['HAT_beret2']*2+['HAT_rain']*5
    bins=[(s,45-3*i) for i in range(45) for s in(-1,1)]; wt=[5.0 if -13<b<12 else 1.2 if -30<b<27 else .8 for s,b in bins]; k=(total-len(out))/sum(wt); carry=0; last=[]
    for (s,b),w in zip(bins,wt):
        want=w*k+carry; got=0
        for _ in range(7000):
            if got>=int(want+.5): break
            x=s*min(9.3,1.6+r.expovariate(1/2.2)); y=b-r.uniform(0,3)
            if not -90<=y<=45: continue
            kind=r.choice([q for q in W if q not in last[-2:]]); yaw=r.uniform(-math.pi,math.pi); sc=r.uniform(.97,1.05); f=fit(R,kind,x,y,yaw,sc,taken)
            if not f: continue
            last.append(kind); add(kind,x,y,yaw,f,sc); got+=1
        carry=max(-1,min(2,want-got))
        if log and got<int(want+.5): log('bin',s,b,'got',got,'of',round(want,1))
    T=sorted(out,key=lambda h:-h['p'][1]); bad=verify(T); worst={b[0] for b in bad if not T[b[0]]['role'] and ('sinks' in b[3] or 'touches' in b[3])}
    if log: log('thrown out',len(worst),'left',[b for b in bad if b[0] not in worst])
    out=[h for i,h in enumerate(T) if i not in worst]
    return dict(hats=sorted(out,key=lambda h:-h['p'][1]),crates=boxes)

def solve_field(path,near,base,seed=1605,log=None):
    """render script"""
    import numpy as np
    r=random.Random(seed); P=np.asarray(path)[:,:2]; boxes=[b for b in base['crates'] if b['p'][1]<4.2]; put_crates(boxes); bpy.context.view_layer.update(); R=Rays(3,14); out=[h for h in base['hats'] if h['p'][1]<4.2]; taken=set(); done=[]
    W=[n for n in ('泡沫箱0','蜡纸箱白0','黄纸箱0') if bpy.data.objects.get(n)]
    def stack(x,y,yaw,n,meshes=W):
        z=0
        for _ in range(n):
            m=r.choice(meshes); q=bpy.data.objects[m]; bb=[c[:] for c in q.bound_box]; lo,hi=[f(c[2] for c in bb)*q.scale.z for f in(min,max)]; wide=(max(c[0] for c in bb)-min(c[0] for c in bb))*q.scale.x>(max(c[1] for c in bb)-min(c[1] for c in bb))*q.scale.y
            boxes.append(dict(m=m,p=[round(x+r.uniform(-.012,.012),3),round(y+r.uniform(-.012,.012),3),round(z-lo+.001,4)],r=[0,0,round(yaw+(0 if wide else math.pi/2)+r.uniform(-.03,.03)+(math.pi if r.random()<.5 else 0),4)])); z+=hi-lo
        done.append((x,y))
    free=lambda x,y,a=.30,b=.24: max(R.down(x+i,y+j)[0] for i in(-a,0,a) for j in(-b,0,b))<.05
    for role,kind,x,y,yaw in near:
        if log and not free(x,y): log('near stack stands on something',role,x,y)
        stack(x,y,r.uniform(-.12,.12),2,W[1:2])
    y=11.6; row=0
    while y>4.5:
        x=-5.9+(row%2)*.2+r.uniform(0,.12)
        while x<5.9:
            if abs(x)>1.32-.02*y and np.hypot(P[:,0]-x,P[:,1]-y).min()>.62 and all(abs(x-a)>.64 or abs(y-b)>.45 for a,b in done) and free(x,y) and r.random()>.05: stack(x,y,r.uniform(-.06,.06),1 if r.random()<.45 else 2)
            x+=.66
        y-=.47; row+=1
    c=bpy.data.collections['HATBOXES']; [bpy.data.objects.remove(o) for o in list(c.objects)]; put_crates(boxes); bpy.context.view_layer.update(); R=Rays(3,14)
    def add(kind,x,y,yaw,f,s=1.0,role=''):
        m=V((0,0,1)).rotation_difference(f[1]).to_matrix()@Matrix.Rotation(yaw,3,'Z'); out.append(dict(k=kind,p=[round(x,4),round(y,4),round(f[0],4)],r=[round(v,4) for v in m.to_euler()],s=round(s,3),on=f[2],role=role)); taken.update((round(x/CELL)+a,round(y/CELL)+b) for a,b in cells(kind,yaw,s))
    for role,kind,x,y,yaw in near:
        A=[]
        for i in range(-6,7):
            for j in range(-6,7):
                for w in(yaw,yaw+.25,yaw-.25):
                    f=fit(R,kind,x+i*.03,y+j*.03,w,1.0,taken)
                    if f and f[0]>.2: A.append(((i*i+j*j)*.0009-.004*f[3],x+i*.03,y+j*.03,w,f))
        if log: log(role,len(A),A and min(A,key=lambda q:q[0])[1:])
        if A: _,a,b,w,f=min(A,key=lambda q:q[0]); add(kind,a,b,w,f,1.0,role)
    K=['HAT_knit_lod']*9+['HAT_knit1','HAT_knit2','HAT_knit3','HAT_knit4']*2+['HAT_felt']*5+['HAT_felt2']*5+['HAT_cap1','HAT_cap2','HAT_cap3','HAT_cap4','HAT_cap5']*2+['HAT_trapper']*4+['HAT_trapper2']*3+['HAT_beret']*3+['HAT_beret2']*2+['HAT_rain']; last=[]; n=0
    for x,y in done:
        close=np.hypot(P[:,0]-x,P[:,1]-y).min()<1.25
        for _ in range(1 if close else 3):
            for t in range(60):
                k=r.choice([q for q in K if q not in last[-2:] and not(close and q in('HAT_knit1','HAT_knit2','HAT_knit3','HAT_knit4','HAT_beret','HAT_beret2'))]); a,b,w,sc=x+r.uniform(-.24,.24),y+r.uniform(-.15,.15),r.uniform(-math.pi,math.pi),r.uniform(.97,1.05)
                if r.random()<.6: w=r.gauss(math.pi,.8)
                f=fit(R,k,a,b,w,sc,taken)
                if f: add(k,a,b,w,f,sc); last.append(k); n+=1; break
    far=[h for h in out if h['p'][1]<4.2]; out=[h for h in out if h['p'][1]>=4.2]; bad=verify(out,R); worst={b[0] for b in bad if not out[b[0]]['role']}
    if log: log('field boxes',len(done),'hats',n,'thrown out',len(worst),'left',[b for b in bad if b[0] not in worst])
    return dict(hats=far+[h for i,h in enumerate(out) if i not in worst],crates=boxes)

def verify(T,R=None):
    """render script"""
    import numpy as np
    bad=[]; R=R or Rays(); occ={}
    for i,h in enumerate(T):
        M=np.array(Matrix.LocRotScale(V(h['p']),__import__('mathutils').Euler(h['r']),V((h['s'],)*3))); a=verts(h['k'])@M[:3,:3].T+M[:3,3]; k=np.round(a[:,:2]/CELL).astype(int); C={}
        for c,z in zip(map(tuple,k),a[:,2]): b=C.get(c); C[c]=(min(z,b[0]),max(z,b[1])) if b else (z,z)
        soft=h['on'].startswith(SOFT); g=np.array([lo-R.down(c[0]*CELL,c[1]*CELL,min(2.3,hi+.25))[0] for c,(lo,hi) in C.items()]); deep=-g.min(); gap=np.sort(g)[len(g)//12]
        if deep>(.024 if soft else .006): bad.append((i,h['k'],h['on'],'sinks %.0f mm'%(deep*1000)))
        if gap>(.020 if soft else .008): bad.append((i,h['k'],h['on'],'floats %.0f mm'%(gap*1000)))
        for c in C:
            if c in occ and occ[c]!=i: bad.append((i,h['k'],h['on'],f'touches hat {occ[c]}')); break
        occ.update({c:i for c in C})
    return bad
