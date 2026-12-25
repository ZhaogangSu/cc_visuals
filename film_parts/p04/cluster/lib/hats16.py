"""render script"""
import bpy, json, math, os, random, re
from mathutils import Vector as V, Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); BLEND=os.path.join(os.path.dirname(HERE),'sets','props_hats.blend'); TABLE=os.path.join(HERE,'hats16.json')
KINDS=['HAT_benny','HAT_benny_hero','HAT_knit1','HAT_knit2','HAT_knit3','HAT_knit4','HAT_cap1','HAT_cap2','HAT_cap3','HAT_trapper','HAT_own_cap','HAT_own_trapper','HAT_own_orange','HAT_small']

def append():
    """render script"""
    miss=[k for k in KINDS if k not in bpy.data.collections]
    if miss:
        with bpy.data.libraries.load(BLEND) as (x,y): y.collections=[k for k in miss if k in x.collections]
    return {k:bpy.data.collections[k] for k in KINDS}

def put(kind,pos,rot=(0,0,0),scale=1.0,name=None,role=''):
    """render script"""
    e=bpy.data.objects.new(name or kind,None); e.empty_display_size=.05; e.instance_type='COLLECTION'; e.instance_collection=append()[kind]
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
    def __init__(s):
        import numpy as np
        from mathutils.bvhtree import BVHTree
        s.cell={}; dg=bpy.context.evaluated_depsgraph_get(); tree={}
        for i in dg.object_instances:
            o=i.object
            if o.type!='MESH' or o.hide_render or (i.parent and i.parent.hide_render) or not len(o.data.polygons): continue
            M=i.matrix_world.copy(); b=[M@V(c) for c in o.bound_box]; lo=[min(q[k] for q in b) for k in range(3)]; hi=[max(q[k] for q in b) for k in range(3)]
            if hi[1]<-93 or lo[1]>48 or lo[2]>2.3 or hi[2]<.03 or hi[0]<-10 or lo[0]>10 or hi[1]-lo[1]>60: continue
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

def fit(R,x,y,rad=.10,good=GOOD):
    """render script"""
    import numpy as np
    z0,n0,_=R.down(x,y)
    if not .10<z0<2.02 or not n0.startswith(good): return None
    soft=n0.startswith(SOFT); P=[(0,0,z0)]
    for r,k in((rad*.55,6),(rad,12)):
        for i in range(k):
            a=i*math.tau/k; u,v=r*math.cos(a),r*math.sin(a); z,n,_=R.down(x+u,y+v)
            if abs(z-z0)>(.085 if soft else .02) or not n.startswith(good): return None
            P.append((u,v,z))
    for i in range(12):
        a=i*math.tau/12+.2; z,n,_=R.down(x+rad*1.25*math.cos(a),y+rad*1.25*math.sin(a))
        if z>z0+.045: return None
    A=np.array(P); c,*_=np.linalg.lstsq(np.c_[A[:,:2],np.ones(len(A))],A[:,2],rcond=None); res=A[:,2]-np.c_[A[:,:2],np.ones(len(A))]@c
    if abs(res).max()>(.026 if soft else .007) or math.hypot(c[0],c[1])>.5: return None
    z=c[2]+(res.max()*.35-.002 if soft else res.max())
    return z,V((-c[0],-c[1],1)).normalized(),n0

def solve(seed=16,total=500,log=None):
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
    for s,ys in((-1,(1.0,-1.0,-3.0,-6.3,-9.0,-11.0,-13.0,-17.6)),(1,(-1.3,-3.3,-5.2,-7.0,-9.0,-11.0,-12.9,-14.9,-16.9))):
        for y in ys:
            for t in range(30):
                if cluster(s*r.uniform(3.7,4.9),y+r.uniform(-.35,.35)): break
            else:
                if log: log('no room for boxes',s,y)
    for y in [43-3.3*i for i in range(41)]:
        for s in(-1,1):
            if -20<y<5 or (y>5 and y<17): continue
            for t in range(12):
                if cluster(s*r.uniform(3.5,5.2),y+r.uniform(-1.6,1.6)): break

    for x,y,yaw,st in((-4.25,11.0,.35,'泡沫箱0 空箱0'),(-4.30,12.75,-.2,'泡沫箱0 蜡纸箱白0 空箱3'),(2.05,-14.4,.2,'泡沫箱0 蜡纸箱白0 空箱0')):
        if log: log('stack floor',x,y,max(R.down(x+a,y+b)[0] for a in(-.4,0,.4) for b in(-.4,0,.4)))
        z=0
        for m in st.split():
            q=bpy.data.objects.get(m)
            if not q: continue
            lo,hi=[f(c[2] for c in q.bound_box)*q.scale.z for f in(min,max)]; flip=m.startswith('空'); boxes.append(dict(m=m,p=[x,y,round(z+(hi if flip else -lo)+.001,4)],r=[math.pi if flip else 0,0,yaw+r.uniform(-.08,.08)])); z+=hi-lo
    put_crates(boxes); bpy.context.view_layer.update(); R=Rays()
    def add(kind,x,y,f,role='',yaw=None):
        q=V((0,0,1)).rotation_difference(f[1]).to_matrix(); m=q@Matrix.Rotation(r.uniform(0,math.tau) if yaw is None else yaw,3,'Z')
        out.append(dict(k=kind,p=[round(x,4),round(y,4),round(float(f[0]),4)],r=[round(v,4) for v in m.to_euler()],s=round(r.uniform(.96,1.07),3) if not role else 1.0,on=f[2],role=role)); pos.append((x,y))
    free=lambda x,y,d: all((x-a)**2+(y-b)**2>d*d for a,b in pos)

    B=[(x,y,f) for x in [-7.0+.03*i for i in range(45)] for y in [2.2+.04*i for i in range(205)] for f in[fit(R,x,y,.095,SOFT)] if f]
    if log: log('benny ice places',len(B),B[::max(1,len(B)//40)])
    if B: x,y,f=max(B,key=lambda b:b[0]-.25*abs(b[1]-9.6)); add('HAT_benny_hero',x,y,f,'benny',yaw=.5)
    def near(kind,role,x,y,yaw,rad=1.1,zlo=.2,test=lambda f:True):
        A=[(a,b,f) for a in [x-rad+.05*i for i in range(int(rad*40)+1)] for b in [y-rad+.05*i for i in range(int(rad*40)+1)] for f in[fit(R,a,b)] if f and f[0]>zlo and free(a,b,.4) and test(f)]
        if log: log(role,len(A),sorted({q[2][2] for q in A}))
        if A: a,b,f=min(A,key=lambda q:(q[0]-x)**2+(q[1]-y)**2); add(kind,a,b,f,role,yaw)
    near('HAT_own_cap','scal_cap',-4.25,11.0,-1.0,rad=.4,zlo=.4); near('HAT_own_trapper','scal_trapper',-4.30,12.75,-.6,rad=.4,zlo=.7); near('HAT_own_orange','scal_orange',-5.80,12.55,.9,rad=.5,zlo=.6)
    near('HAT_small','last',2.05,-14.4,-.35,rad=.4,zlo=.5)

    W=['HAT_knit1']*17+['HAT_knit2']*15+['HAT_knit3']*9+['HAT_knit4']*15+['HAT_cap1']*13+['HAT_cap2']*10+['HAT_cap3']*13+['HAT_trapper']*8+['HAT_benny']*5
    bins=[(s,45-3*i) for i in range(45) for s in(-1,1)]; wt=[1.9 if abs(b+4)<20 else 1.2 if abs(b+4)<36 else 1 for s,b in bins]; k=(total-len(out))/sum(wt); carry=0; last=[]
    for (s,b),w in zip(bins,wt):
        want=w*k+carry; got=0
        for _ in range(1500):
            if got>=int(want+.5): break
            x=s*min(9.3,1.6+r.expovariate(1/2.2)); y=b-r.uniform(0,3)
            if not -90<=y<=45 or not free(x,y,.25): continue
            f=fit(R,x,y)
            if not f: continue
            kind=r.choice([q for q in W if q not in last[-2:]]); last.append(kind); add(kind,x,y,f); got+=1
        carry=max(-1,min(3,want-got))
        if log and got<int(want+.5): log('bin',s,b,'got',got,'of',round(want,1))
    return dict(hats=sorted(out,key=lambda h:-h['p'][1]),crates=boxes)
