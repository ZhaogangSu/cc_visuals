"""render script"""
import bpy,math,os,random
from mathutils import Vector
import p02
D=bpy.data;FPS=30;SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg'}
fr=lambda t:1+round(t*FPS)
def _curves(d): return [c for l in d.animation_data.action.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if d.animation_data and d.animation_data.action else []
def _const(d,path=None):
    for c in _curves(d):
        if path is None or c.data_path==path:
            for k in c.keyframe_points: k.interpolation='CONSTANT'
def load(loc=(2.75,5.5,.8815),rz=math.pi/2):
    if 'BENCH' not in D.collections:
        with D.libraries.load(os.path.join(p02.ROOT,'sets','bench_p02.blend')) as (a,b): b.collections=['BENCH']
    c=D.collections['BENCH']
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    r=D.objects['案板_根'];r.location=loc;r.rotation_euler.z=rz;bpy.context.view_layer.update();return r
class Machine:
    def __init__(s,root,parts): s.root=root;s.parts=parts
    def get(s,pre): return [o for b,o in s.parts if b.startswith(pre)]
    def one(s,b): return next(o for q,o in s.parts if q==b)
def _own(m):
    mp={}
    for b,o in m.parts:
        if o.type=='LIGHT': o.data=o.data.copy();continue
        for sl in o.material_slots:
            if sl.material and sl.material.name.split('.')[0] in('计数屏_亮','计数屏_底','计数屏_小字','计数屏_暗段'):
                k=sl.material.name
                if k not in mp: mp[k]=sl.material.copy()
                if o.data.users>1: o.data=o.data.copy()
                o.material_slots[sl.slot_index].material=mp[k]
    m.lit=list(mp.values());m.base=[q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value for q in m.lit];return m
def machine():
    r=D.objects['点钞机_根'];return _own(Machine(r,[(o.name,o) for o in r.children_recursive]))
def clone(m,loc,rz=0.,number=None):
    c=D.collections['BENCH'];mp={}
    def cp(o,par):
        q=o.copy();q.animation_data_clear();c.objects.link(q);q.parent=par;mp[o]=q
        for k in o.children: cp(k,q)
        return q
    r=cp(m.root,m.root.parent);r.location=loc;r.rotation_euler.z=rz;return _own(Machine(r,[(b,mp[o]) for b,o in m.parts]))
def count(m,ks):
    """render script"""
    ks=sorted(ks,key=lambda k:k[0]);S=bpy.context.scene;last={};lamp=m.one('计数屏_光').data;e0=lamp.energy or .02;on0=None
    seg={(k,s):m.one('计数屏_段%d%s'%(k,s)) for k in range(3) for s in 'abcdefg'}
    for f in range(1,S.frame_end+1):
        t=(f-1)/FPS;i=max([j for j,k in enumerate(ks) if k[0]<=t+1e-6] or [0]);a=ks[i];v=a[1]
        if v is not None and i+1<len(ks) and ks[i+1][1] is not None and t>=a[0]: v=int(v+(ks[i+1][1]-v)*(t-a[0])/(ks[i+1][0]-a[0]))
        tx='   ' if v is None else ('%3d'%min(999,v))
        for (k,s),o in seg.items():
            w=s in SEG.get(tx[k],'')
            if last.get((k,s))!=w: o.hide_render=not w;o.keyframe_insert('hide_render',frame=f);last[k,s]=w
        if on0!=(v is not None):
            on0=v is not None;lamp.energy=e0 if on0 else 0;lamp.keyframe_insert('energy',frame=f)
            for q,b in zip(m.lit,m.base): p=q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];p.default_value=b if on0 else 0;p.keyframe_insert('default_value',frame=f)
    for o in seg.values(): _const(o)
    _const(lamp)
    for q in m.lit: _const(q.node_tree)
def run(m,t0,t1,n,seed=1,amp=.00022):
    """render script"""
    R=random.Random(seed);notes=[m.one('走钞_%d'%k) for k in range(3)];P=[(o.location.copy(),o.rotation_euler.copy()) for o in notes];P.append((Vector((0,.057,.047)),P[2][1].copy()));P[3][1].x=math.radians(15)
    r=m.root;l0=r.location.copy();N=[p02.fbm(n,12,seed*9+i) for i in range(3)];a=0.;w=0.;wheels=m.get('出钞叶轮')+m.get('进钞胶轮');fend=fr(t1);st=m.one('出钞沓');sl=st.location.copy();sr=st.rotation_euler.copy()
    for f in range(1,n+1):
        go=t0<=(f-1)/FPS<t1
        if go or f==1:
            a+=1/3;w+=.62
            for k,o in enumerate(notes):
                u=(k+a)%3;j=int(u);q=u-j;o.location=P[j][0].lerp(P[j+1][0],q);o.rotation_euler=[P[j][1][i]*(1-q)+P[j+1][1][i]*q+(R.uniform(-.09,.09)*(1 if i==0 else .45) if go else 0) for i in range(3)]
                o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
                if (k+a+1/3)%3<u:
                    for c in _curves(o): c.keyframe_points[-1].interpolation='CONSTANT'
            for o in wheels: o.rotation_euler.x=w;o.keyframe_insert('rotation_euler',frame=f)
        if go or f==1:
            u=min(1.,max(0.,((f-1)/FPS-t0)/max(.1,t1-t0)));st.scale=(1,1,.55+.5*u+R.uniform(0,.07)*go);st.location=sl+Vector((R.uniform(-.0009,.0009)*go,R.uniform(-.0006,.0006)*go,0));st.rotation_euler=(sr.x+R.uniform(0,.022)*go,0,R.uniform(-.008,.008)*go)
            for c in('scale','location','rotation_euler'): st.keyframe_insert(c,frame=f)
        d=min(1.,max(0.,1-((f-1)/FPS-t1)/.25)) if not go and (f-1)/FPS>=t1 else float(go)
        r.location=l0+Vector((N[0][f-1],N[1][f-1],abs(N[2][f-1])))*amp*d;r.keyframe_insert('location',frame=f)
    if fend<n:
        o=notes[0]
        for k in(1,2):
            q=notes[k];q.hide_render=False;q.keyframe_insert('hide_render',frame=fend);q.hide_render=True;q.keyframe_insert('hide_render',frame=fend+1);_const(q,'hide_render')
        for d,loc,rx in((1,(0,.076,.074),50),(5,(0,.066,.060),30),(9,(0,.059,.052),9),(14,(0,.057,.050),19),(20,(0,.057,.0485),14),(26,(0,.057,.0485),15)):
            o.location=loc;o.rotation_euler=(math.radians(rx),0,.02);o.keyframe_insert('location',frame=fend+d);o.keyframe_insert('rotation_euler',frame=fend+d)
def water(ks,n):
    nt=D.materials['纸杯水面'].node_tree;s=nt.nodes['纹强'].outputs[0];p=nt.nodes['相位'].outputs[0]
    for t,v in ks: s.default_value=v;s.keyframe_insert('default_value',frame=fr(t))
    for f,v in((1,0.),(n,(n-1)/FPS*47.)): p.default_value=v;p.keyframe_insert('default_value',frame=f)
    for c in _curves(nt):
        if '相位' in c.data_path:
            for k in c.keyframe_points: k.interpolation='LINEAR'
def shake(name,ks,n,path=None,seed=3):
    """render script"""
    o=D.objects[name];l0=o.location.copy();r0=o.rotation_euler.copy();R=random.Random(seed)
    A=lambda t:p02.path([(k[0],(k[1],0)) for k in ks],t)[0];acc=[0.]
    for f in range(n): acc.append(acc[-1]+max(0,A(f/FPS)))
    for f in range(1,n+1):
        t=(f-1)/FPS;a=max(0.,A(t));b=l0.copy()
        if path: q=p02.path(path,t);b.x,b.y=q[0],q[1]
        rad=max(o.dimensions.x,.004)/2;tx,ty=R.uniform(-1,1)*a*.5/rad,R.uniform(-1,1)*a*.5/rad
        o.location=b+Vector((R.uniform(-.4,.4)*a,R.uniform(-.4,.4)*a,rad*(abs(tx)+abs(ty))*.8));o.rotation_euler=(r0[0]+tx,r0[1]+ty,r0[2]+acc[f]*9)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
