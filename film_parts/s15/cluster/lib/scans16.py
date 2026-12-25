"""render script"""
import bpy, bmesh, math, random, os
from mathutils import Vector as V, Matrix as M, Euler, noise
D=bpy.data; pi=math.pi
PATH=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets','market_scans.blend')
_done=set()
def _load():
    """render script"""
    if D.objects.get('SCAN_wood_crate'): return
    with D.libraries.load(PATH) as (a,b): b.objects=[n for n in a.objects if n.startswith(('SCAN_','SWAP_'))]
def names(): _load(); return sorted(o.name[5:] for o in D.objects if o.name.startswith('SCAN_'))
def _col():
    c=D.collections.get('SCAN_DRESS')
    if not c: c=D.collections.new('SCAN_DRESS'); bpy.context.scene.collection.children.link(c)
    return c
def _src(n): return D.objects.get('SCAN_'+n) or D.objects.get('SWAP_'+n)
def put(name,loc,rz=0,tip=None,scale=1,parent=None):
    """render script"""
    _load(); s=_src(name); o=D.objects.new('DR_'+name,s.data); _col().objects.link(o)
    for m in s.modifiers: k=o.modifiers.new(m.name,m.type); k.thickness=m.thickness; k.offset=m.offset
    R=M.Rotation(rz,4,'Z')@(Euler((*tip,0)).to_matrix().to_4x4() if tip else M()); o.rotation_euler=R.to_euler(); sc=scale if hasattr(scale,'__len__') else (scale,)*3; o.scale=sc
    d=V((0,0,0))
    if tip: X=R@M.Diagonal((*sc,1)); C=[X@v.co for v in s.data.vertices]; d=V([(min(c[k] for c in C)+max(c[k] for c in C))/2 for k in(0,1)]+[min(c.z for c in C)])
    o.location=V(loc)-d; o.parent=parent; return o

FISH={'cod':'Object_0.030','grouper':'Object_0.010','snapper':'Object_0.028','amberjack':'Object_0.020','mackerel':'Object_0.004','squid':'Object_0.024'}
def _refine(m,seed):
    """render script"""
    b=bmesh.new(); b.from_mesh(m); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5)
    for _ in range(2):
        L=[e for e in b.edges if e.calc_length()>.075]
        if L: bmesh.ops.subdivide_edges(b,edges=L,cuts=2,use_grid_fill=True)
    b.normal_update(); o=V((seed*3.7,seed*1.9,seed*.7)); C=[v.co for v in b.verts]; mid=sum((V((min(c[k] for c in C) if k==i else 0 for k in range(3)))+V((max(c[k] for c in C) if k==i else 0 for k in range(3))) for i in range(3)),V())/2
    mv=[]
    for v in b.verts:
        p=v.co; sharp=sum(1 for e in v.link_edges if len(e.link_faces)==2 and e.calc_face_angle(0)>.7); d=v.normal*(noise.noise(p*9+o)*.0028+noise.noise(p*26+o)*.0011)
        if sharp: d+=(mid-p).normalized()*max(0,noise.noise(p*14+o*2)+.12)*.0125*(1.7 if sharp>2 else 1)
        mv.append((v,d))
    for v,d in mv: v.co+=d
    b.to_mesh(m); b.free(); m.update()
def replace(refine=True,skip=()):
    """render script"""
    _load(); out=[]
    for s in [o for o in D.objects if o.name.startswith('SWAP_')]:
        n=s.name[5:]; old=D.meshes.get(n)
        if not old or n in _done or n in skip: continue
        for o in [o for o in D.objects if o.type=='MESH' and o.data==old]:
            for sl in o.material_slots: sl.link='DATA'
            o.data=s.data
        _done.add(n); out.append(n)
    for n in('LOOK_LITTER_冰粒','LOOK_LITTER_泡沫箱'):
        if n in D.objects: D.objects[n].hide_render=True
    if refine and 'boxes' not in _done:
        i=0
        for m in list(D.meshes):
            if m.users and m.name.startswith(('黄纸箱','纸箱_开')) and len(m.vertices)<400: _refine(m,i); i+=1
        _done.add('boxes'); out.append(f'{i} cartons')
    print('SCANS replace:',out); return out

def _icebed(o,z,L,W,seed,round_=False):
    n,k=30,16 if not round_ else 30; vs=[]; fs=[]
    for i in range(n):
        for j in range(k):
            u,v=(i/(n-1)-.5)*L,(j/(k-1)-.5)*W
            if round_: a,b=u/L*2,v/W*2; u,v=a*math.sqrt(1-b*b/2)*L/2,b*math.sqrt(1-a*a/2)*W/2
            p=V((u*16,v*16,seed)); vs.append((u,v,z+.018*noise.noise(p*.5)+.013*noise.noise(p*1.7)+.006*noise.noise(p*4)))
    for i in range(n-1):
        for j in range(k-1): fs.append((i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1))
    m=D.meshes.new('DR_icebed'); m.from_pydata(vs,[],fs); m.materials.append(D.materials.get('碎冰') or D.materials['SCANMAT_water_ice'])
    for p in m.polygons: p.use_smooth=True
    q=D.objects.new('DR_icebed',m); _col().objects.link(q); q.parent=o; return q
def fill(o,kind='cod',seed=1,n=4):
    """render script"""
    r=random.Random(seed); C=[v.co for v in o.data.vertices]; hi=[max(c[k] for c in C) for k in range(3)]; long='long' in o.name; L,W=hi[0]*2-(.07 if long else .17),hi[1]*2-(.16 if long else .06)
    z=.19 if not long else hi[2]*.62; out=[_icebed(o,z,L,W,seed)]
    for i in range(22): out.append(put(f'ice_{r.randrange(5)}',(r.uniform(-.46,.46)*L,r.uniform(-.46,.46)*W,z+r.uniform(-.004,.010)),r.uniform(0,6),(r.uniform(0,6),r.uniform(0,6)),r.uniform(.5,1.15),o))
    f=next((x for x in D.objects if x.type=='MESH' and x.data.name==FISH.get(kind,kind)),None)
    if f:
        C=[v.co for v in f.data.vertices]; fl=max(max(c[k] for c in C)-min(c[k] for c in C) for k in range(3)); sc=min(1,(max(L,W)-.03)/fl)
        for i in range(n):
            q=D.objects.new('DR_fish',f.data); _col().objects.link(q); q.parent=o
            for a,b in zip(q.material_slots,f.material_slots):
                if b.link=='OBJECT': a.link='OBJECT'; a.material=b.material
            t=((i+.5)/n-.5)*(min(L,W)-.08); a=r.uniform(-.13,.13)+(pi if r.random()<.4 else 0)+(0 if long else pi/2); q.scale=(sc*r.uniform(.86,1),)*3; q.rotation_euler=(r.uniform(-.12,.12),r.uniform(-.2,.2),a)
            q.location=((t,r.uniform(-.03,.03)) if long else (r.uniform(-.03,.03),t))+(z+.004+.022*(i%2),); out.append(q)
    return out
class _Dress:
    def __init__(s,c,rad,seed,avoid,cam,frames):
        s.c=V(c) if len(c)==3 else V((*c,0)); s.rad=rad; s.r=random.Random(seed); s.avoid=list(avoid); s.out=[]; s.taken=[]; s.sc=bpy.context.scene; s.path=[]
        s.avoid+=[(*o.matrix_world.translation.xy,.17) for o in D.objects if o.name.startswith('HAT_') and o.parent is None and o.users_scene]
        if cam:
            now=s.sc.frame_current; a,b=frames or (s.sc.frame_start,s.sc.frame_end)
            for f in range(int(a),int(b)+1,12): s.sc.frame_set(f); s.path.append(cam.matrix_world.translation.copy())
            s.sc.frame_set(now)
        s.dg=bpy.context.evaluated_depsgraph_get(); s.hid=set()
        def walk(c,h):
            h=h or c.hide_render
            if h: s.hid.update(o.name for o in c.objects)
            for k in c.children: walk(k,h)
        walk(s.sc.collection,False)
    def drop(s,x,y,z0=2.6):
        """render script"""
        o=V((x,y,z0))
        for _ in range(12):
            ok,p,n,_i,ob,_m=s.sc.ray_cast(s.dg,o,V((0,0,-1)))
            if not ok: return None
            if ob.hide_render or ob.name in s.hid or ob.name.startswith(('LOOK','RIPPLE','DR_')): o=p-V((0,0,.002)); continue
            return p.z,n,ob
        return None
    def flat(s,x,y,hx,hy,a,tol,lo,hi,z0=2.6):
        """render script"""
        zs=[]; c,sn=math.cos(a),math.sin(a)
        for i in(-1,-.5,0,.5,1):
            for j in(-1,-.5,0,.5,1):
                u,v=i*hx,j*hy; h=s.drop(x+u*c-v*sn,y+u*sn+v*c,z0)
                if not h or not lo<=h[0]<=hi or h[1].z<.8: return None
                if any(k in h[2].name for k in('冰面','挂秤','鱼_','旗鱼','龙虾','咖啡','HEARSE','CASKET','HERO','手套','秤')) or h[2].name.startswith('Object_'): return None
                zs.append(h[0])
        return max(zs) if max(zs)-min(zs)<tol else None
    def free(s,x,y,hx,hy,a):
        """render script"""
        r=math.hypot(hx,hy); P=V((x,y))
        if (P-s.c.xy).length>s.rad or any((P-V((q[0],q[1]))).length<r+q[2] for q in s.avoid) or any((P-p.xy).length<r+.45 for p in s.path): return False
        for X,Y,HX,HY,A in s.taken:
            d=V((X-x,Y-y))
            if d.length>r+math.hypot(HX,HY)+.02: continue
            ax=[V((math.cos(t),math.sin(t))) for t in(a,a+pi/2,A,A+pi/2)]
            if all(abs(d.dot(u))<abs(ax[0].dot(u))*hx+abs(ax[1].dot(u))*hy+abs(ax[2].dot(u))*HX+abs(ax[3].dot(u))*HY+.015 for u in ax): return False
        return True
    def spot(s,hx,hy,tol=.03,lo=-.05,hi=.12,tries=60,near=None,a=None,z0=2.6):
        rr=math.hypot(hx,hy)*.86
        for _ in range(tries):
            t=s.r.uniform(0,2*pi)
            if near: d=(near[4]+rr)*s.r.uniform(.60,.95)+s.r.uniform(0,.07); x,y=near[0]+d*math.cos(t),near[1]+d*math.sin(t)
            else: d=s.rad*math.sqrt(s.r.random()); x,y=s.c.x+d*math.cos(t),s.c.y+d*math.sin(t)
            q=s.r.uniform(0,2*pi) if a is None else a+s.r.uniform(-.12,.12)
            if not s.free(x,y,hx,hy,q): continue
            z=s.flat(x,y,hx,hy,q,tol,lo,hi,z0)
            if z is not None: s.taken.append((x,y,hx,hy,q)); return x,y,z,q,rr
        return None
    def add(s,o): s.out.append(o); return o
    def ice(s,x,y,r,n):
        """render script"""
        for k in range(max(1,n//9)):
            for _ in range(12):
                t=s.r.uniform(0,2*pi); d=r+s.r.uniform(-.05,.30); q=(x+d*math.cos(t),y+d*math.sin(t)); h=s.drop(*q); sc=s.r.choice((.35,.45,.6,.9))
                if h and h[0]<.05 and h[1].z>.8 and s.flat(*q,.16*sc,.16*sc,0,.03,-.05,.05) is not None and not any((V(q)-V((k_[0],k_[1]))).length<.16*sc+min(k_[2],k_[3]) for k_ in s.taken):
                    s.add(put(f'冰堆{s.r.randrange(4)}',(*q,h[0]),s.r.uniform(0,6),None,(sc,sc*s.r.uniform(.75,1.2),min(1,sc*1.3)))); break
        for _ in range(3):
            t=s.r.uniform(0,2*pi); d=r+abs(s.r.gauss(0,.12)); q=(x+d*math.cos(t),y+d*math.sin(t)); h=s.drop(*q)
            if h and h[0]<.05 and h[1].z>.8 and not any((V(q)-V((k[0],k[1]))).length<min(k[2],k[3]) for k in s.taken): s.add(put(f'ice_{s.r.randrange(5)}',(*q,h[0]-.002),s.r.uniform(0,6),(s.r.uniform(0,6),s.r.uniform(0,6)),s.r.uniform(.3,1.0)))

    def wood(s):
        p=s.spot(.435,.24)
        if not p: return
        x,y,z,a,rr=p; r=s.r; n=r.choice((1,1,2,2,3)); g0=z
        for i in range(n): s.add(put('wood_crate',(x+r.uniform(-.02,.02),y+r.uniform(-.015,.015),z),a+r.uniform(-.09,.09)+(pi if r.random()<.5 else 0))); z+=.332
        o=s.add(put('wood_crate_open',(x+r.uniform(-.03,.03),y+r.uniform(-.02,.02),z),a+r.uniform(-.14,.14))); s.out+=fill(o,r.choice(('cod','cod','mackerel','amberjack')),r.randrange(999),r.choice((3,4,5)))

        ln=1.04; hc=.33*(n+1); u=V((-math.sin(a),math.cos(a),0)); side=V((math.cos(a),math.sin(a),0)); w=.205
        for sg in s.r.sample((-1,1),2):
            th=math.radians(r.uniform(66,74)); f=(w+.05)+min(hc,ln*math.sin(th))/math.tan(th); b=V((x,y,0))+u*sg*f
            if s.flat(b.x,b.y,.24,.05,a,.03,-.05,.12) is None or not s.free(b.x,b.y,.24,.03,a): continue
            ax=(-u*sg*math.cos(th)+V((0,0,math.sin(th)))).normalized(); nr=side.cross(ax); c=V((b.x,b.y,g0+.012))+ax*ln/2-(nr*.067 if nr.dot(u*sg)<0 else V()); o=s.add(put('wood_lid',(0,0,0))); o.matrix_world=M.Translation(c)@M((side,ax,nr)).transposed().to_4x4(); s.taken.append((b.x,b.y,.26,.10,a)); break
        q=s.spot(.42,.21,near=p,tries=25)
        if q:
            tip=r.random()<.5; o=s.add(put('wood_crate_open',q[:3],q[3],(r.choice((-1,1))*pi/2,0) if tip else None))
            if not tip: s.out+=fill(o,'cod',r.randrange(999),3)
        q=s.spot(.2,.2,near=p,tries=20)
        if q: s.add(put('rope',q[:3],q[3]))
        s.ice(x,y,rr,26)
    def plastic(s):
        k=s.r.choice(('a','b','b','c')); hx,hy,h={'a':(.15,.205,.250),'b':(.255,.205,.242),'c':(.242,.134,.254)}[k]; p=s.spot(hx+.025,hy+.025)
        if not p: return
        x,y,z,a,rr=p; r=s.r
        for i in range(r.randint(2,5)): s.add(put('plastic_crate_'+k,(x+r.uniform(-.012,.012),y+r.uniform(-.012,.012),z),a+r.uniform(-.06,.06)+(pi if r.random()<.5 else 0))); z+=h
        q=s.spot(hx,.15,near=p,tries=25)
        if q: s.add(put('plastic_crate_'+k,q[:3],q[3],(pi/2,0)))
        q=s.spot(.165,.16,near=p,tries=25)
        if q: s.add(put('白桶',q[:3],q[3]))
        if r.random()<.6:
            n=r.choice(('jerrycan','trashbag','boots')); q=s.spot(*{'jerrycan':(.14,.18),'trashbag':(.27,.24),'boots':(.15,.14)}[n],near=p,tries=20)
            if q: s.add(put(n,q[:3],q[3]))
        s.ice(x,y,rr,14)
    def carton(s):
        p=s.spot(.25,.31)
        if not p: return
        x,y,z,a,rr=p; r=s.r
        for i in range(r.randint(1,3)): sq=r.uniform(.86,1); s.add(put('carton',(x+r.uniform(-.03,.03),y+r.uniform(-.03,.03),z),a+r.uniform(-.18,.18),None,(1,1,sq))); z+=.335*sq
        q=s.spot(.18,.27,near=p,tries=25)
        if q: s.add(put('carton',q[:3],q[3],(0,pi/2),(1,1,.92)))
        q=s.spot(.30,.20,near=p,tries=15)
        if q: s.add(put('burlap',q[:3],q[3]))
    def tubs(s):
        p=s.spot(.31,.31)
        if not p: return
        r=s.r; o=s.add(put('wood_tub' if s.old else 'tote',p[:3],p[3]))
        if 'tub' in o.name:
            s.add(_icebed(o,.21,.50,.50,r.randrange(99),True))
            for i in range(16): t=r.uniform(0,6.3); d=.19*math.sqrt(r.random()); s.add(put(f'ice_{r.randrange(5)}',(d*math.cos(t),d*math.sin(t),.205),0,(r.uniform(0,6),r.uniform(0,6)),r.uniform(.5,1.2),o))
        for n,hx,hy in(('wood_bucket' if s.old else '白桶',.18,.17),('gallon',.08,.07),('bleach',.05,.04),('boots',.15,.14),('can_rusted',.065,.065)):
            if r.random()<.62:
                q=s.spot(hx,hy,near=p,tries=20)
                if q: s.add(put(n,q[:3],q[3]))
        k=r.choice(('broom','spade')); q=s.spot(.25 if k=='broom' else .09,.72 if k=='broom' else .55,near=p,tries=25)
        if q: s.add(put(k,q[:3],q[3],(-pi/2,0)))
        s.ice(p[0],p[1],p[4],16)
    oldtubs=lambda s: s.tubs()
    def top(s,n):
        """render script"""
        r=s.r; K_=[('cutting_board',.23,.13),('rag',.18,.15),('clipboard',.12,.17),('gloves',.12,.15),('tape_roll',.025,.025),('can_rusted',.065,.065),('jug',.10,.10),('pliers',.03,.09),('basket',.19,.15),('enamel_pot',.13,.09),('hatchet',.06,.15)]; r.shuffle(K_)
        for nme,hx,hy in K_[:n]:
            p=s.spot(hx,hy,.008,.4,1.25,40,z0=1.9)
            if not p: continue
            a=p[3]; tip={'pliers':(-pi/2,0),'hatchet':(0,pi/2)}.get(nme); q=p[:3]
            s.add(put(nme,q,a,tip))
            if nme=='cutting_board': e=a+.4; s.add(put('knife',(p[0],p[1],p[2]+.041),e,(0,pi/2)))
def dress(center,radius=1.5,seed=1,density=1.0,avoid=(),cam=None,frames=None,kinds=('plastic','carton','tubs','plastic','carton','wood'),tops=6):
    """render script"""
    _load(); bpy.context.view_layer.update(); s=_Dress(center,radius,seed,avoid,cam,frames); s.old='oldtubs' in kinds; n=max(1,round(radius*radius*1.5*density)); ks=list(kinds)
    for i in range(n):
        if i%len(ks)==0: s.r.shuffle(ks)
        getattr(s,ks[i%len(ks)])()
    if tops: s.top(tops)
    print('SCANS dress',tuple(round(q,2) for q in s.c),'piles',n,'objects',len(s.out)); return s.out
