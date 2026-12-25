"""render script"""
import bpy, sys, os, json, math, time, re, ast, hashlib, io, contextlib, traceback, subprocess
import numpy as np
from collections import defaultdict
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..')); CL=ROOT+'/cluster'
T0=time.time(); BAD=[]; INFO=[]; W,H=1920,1080
def bad(*a): BAD.append(' '.join(str(x) for x in a))
def info(*a): INFO.append(' '.join(str(x) for x in a))
def left(sec): return time.time()-T0<sec
def runs(fr,step):
    """render script"""
    fr=sorted(set(fr)); o=[]
    for f in fr:
        if o and f-o[-1][1]<=step: o[-1][1]=f
        else: o.append([f,f])
    return ', '.join(f'{a}-{b}' if a!=b else f'{a}' for a,b in o)
def longruns(fr,step,n):
    """render script"""
    fr=sorted(set(fr)); o=[]
    for f in fr:
        if o and f-o[-1][-1]<=step: o[-1].append(f)
        else: o.append([f])
    return [f for r in o if r[-1]-r[0]>=n for f in r]

def scan(files):
    render=False
    for p in files:
        try: tr=ast.parse(open(p,encoding='utf-8').read())
        except SyntaxError as e: bad('语法错',os.path.basename(p),e); continue
        def dot(n):
            r=[]
            while isinstance(n,ast.Attribute): r.append(n.attr); n=n.value
            return '.'.join(reversed(r+([n.id] if isinstance(n,ast.Name) else ['?'])))
        for n in ast.walk(tr):
            w=f'{os.path.basename(p)}:{getattr(n,"lineno",0)}'
            if isinstance(n,ast.Call):
                d=dot(n.func)
                if 'ops.render.' in d: bad('禁：渲染',w,d); render=True
                elif re.search(r'ops\.wm\.(save|open|read)|ops\.(rigidbody|fluid|ptcache)|\.save_render$|ops\.export|libraries\.write',d): bad('禁：存盘/烘焙',w,d); render=True
                elif re.match(r'(subprocess|urllib|requests|socket|http)\b',d) or d in('os.system','os.popen'): bad('禁：联网/外部程序',w,d); render=True
    return render

WATCH=[False]; SEEN_IO=[]
def hook(ev,a):
    if not WATCH[0]: return
    if ev=='open':
        p,m,fl=a
        if isinstance(p,(str,bytes)): SEEN_IO.append((os.path.abspath(os.fsdecode(p)),m or '',fl or 0))
    elif ev in('socket.connect','subprocess.Popen','os.system','os.remove','os.rename'): SEEN_IO.append((ev,'!',0))
sys.addaudithook(hook); FOCUS=[]; EXEC_OUT=[]
def settings():
    s=bpy.context.scene; r=s.render; c=getattr(s,'cycles',None)
    d=dict(engine=r.engine,res=(r.resolution_x,r.resolution_y,r.resolution_percentage),filepath=r.filepath,threads=(r.threads_mode,r.threads))
    if c: d.update(samples=c.samples,device=c.device,adaptive=c.adaptive_threshold,denoise=c.use_denoising)
    return d
def run(p):
    for k,m in list(sys.modules.items()):
        f=getattr(m,'__file__',None) or ''
        if f.startswith(CL) and k!='__main__': del sys.modules[k]
    if CL+'/lib' not in sys.path: sys.path.insert(0,CL+'/lib')
    path=list(sys.path); env=os.environ.pop('FILM_SUBS',None); FOCUS.clear(); np.random.seed(None)
    import random; random.seed()
    import look; lc=look.camera
    def cam_(cam,focus=None,*a,**k): FOCUS[:]=[focus]; return lc(cam,focus,*a,**k)
    look.camera=cam_; buf=io.StringIO(); WATCH[0]=True; a=time.time()
    try:
        with contextlib.redirect_stdout(buf): exec(compile(open(p,encoding='utf-8').read(),p,'exec'),{'__name__':'__main__','__file__':p})
    finally: WATCH[0]=False; sys.path[:]=path; EXEC_OUT[:]=buf.getvalue().splitlines()
    return time.time()-a
def digest(frames):
    s=bpy.context.scene; out=[]
    for f in frames:
        s.frame_set(f); d={}
        for o in s.objects:
            v=[round(x,5)+0. for r in o.matrix_world for x in r]+[o.hide_render]
            if o.type=='LIGHT': v+=[round(o.data.energy,4)]
            if o.type=='CAMERA': v+=[round(o.data.lens,4),round(o.data.dof.focus_distance,4),round(o.data.dof.aperture_fstop,3)]
            if o.type=='MESH' and f==frames[0] and len(o.data.vertices):
                a=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',a); v.append(hashlib.md5(np.round(a,5).tobytes()).hexdigest())
            d[o.name]=hashlib.md5(repr(v).encode()).hexdigest()
        out.append(d)
    return out
def diff(A,B):
    r={}
    for i,(a,b) in enumerate(zip(A,B)):
        for k in a.keys()|b.keys():
            if a.get(k)!=b.get(k): r.setdefault(k,i)
    return r

def sync(s):
    """render script"""
    vl=bpy.context.view_layer
    def lc(l):
        l.hide_viewport=False; l.collection.hide_viewport=False
        for c in l.children: lc(c)
    lc(vl.layer_collection); vis=set()
    def walk(l):
        if l.exclude or l.collection.hide_render: return
        for o in l.collection.objects: vis.add(o.name)
        for c in l.children: walk(c)
    walk(vl.layer_collection); an=set()
    for o in vl.objects:
        A=[f.data_path for f in fcurves(o)]
        if 'hide_render' in A: an.add(o.name)
        show=o.name in vis and (not o.hide_render or o.name in an)
        if 'hide_viewport' not in A: o.hide_viewport=not show
        if show:
            try: o.hide_set(False)
            except RuntimeError: pass
        for m in o.modifiers:
            if m.show_viewport!=m.show_render: m.show_viewport=m.show_render
            if m.type in('SUBSURF','MULTIRES') and m.levels!=m.render_levels: m.levels=m.render_levels
    return vis,an
def fcurves(d):
    ad=getattr(d,'animation_data',None)
    if not ad or not ad.action: return []
    a=ad.action
    try: return [f for l in a.layers for st in l.strips for b in st.channelbags if b.slot==ad.action_slot for f in b.fcurves]
    except AttributeError: return list(a.fcurves)
MK={}
def mkind(m):
    """render script"""
    if m is None: return 'opaque'
    if m.name in MK: return MK[m.name]
    k='opaque'; nt=m.node_tree
    if nt:
        out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if out is None or not out.inputs['Surface'].is_linked: k='none'
        else:
            seen=set(); st=[out.inputs['Surface'].links[0].from_node]
            while st:
                n=st.pop()
                if n in seen: continue
                seen.add(n)
                if n.type in('BSDF_TRANSPARENT','BSDF_GLASS','BSDF_REFRACTION'): k='thin'
                if n.type=='BSDF_PRINCIPLED':
                    a=n.inputs['Alpha']; t=n.inputs['Transmission Weight']
                    if a.is_linked or a.default_value<.6 or t.default_value>.5: k='thin'
                if n.type.startswith(('BSDF','MIX_SHADER','ADD_SHADER','GROUP')):
                    for i in n.inputs:
                        for l in i.links: st.append(l.from_node)
    MK[m.name]=k; return k
FOG=re.compile('LOOK_HAZE|雾|浮尘|灰尘|尘|汽|气|烟|火苗|雪花|细雪|飘雪|落雪|毛絮|dust|haze|smoke|steam|spark',re.I)
def okind(o,ev=None,idx=-1):
    me=(ev or o).data; ms=getattr(me,'materials',None)
    if not ms: return 'opaque'
    if idx>=0 and hasattr(me,'polygons') and idx<len(me.polygons):
        sl=o.material_slots; i=me.polygons[idx].material_index; m=sl[i].material if i<len(sl) else (ms[i] if i<len(ms) else None); return mkind(m)
    k=[mkind(s.material) for s in o.material_slots] or ['opaque']; return 'opaque' if 'opaque' in k else k[0]
class Ray:
    def __init__(s,vis): s.vis=vis; s.s=bpy.context.scene; s.new()
    def new(s): s.dg=bpy.context.evaluated_depsgraph_get(); s.k={}; s.ev={}
    def kind(s,o,i):
        a=(o.name,i)
        if a not in s.k:
            if o.name not in s.ev: s.ev[o.name]=o.evaluated_get(s.dg)
            s.k[a]=okind(o,s.ev[o.name] if o.type=='MESH' else None,i)
        return s.k[a]
    def cast(s,p,d,far=1e4,thin=True,cam=True,shadow=False):
        """render script"""
        t=0.; p=Vector(p)
        for _ in range(40):
            if t>=far: return None
            h,l,n,i,o,m=s.s.ray_cast(s.dg,p+d*t,d,distance=far-t)
            if not h: return None
            t2=(l-p).dot(d)
            if o.hide_render or o.name not in s.vis or (cam and not o.visible_camera) or (shadow and not o.visible_shadow): k='none'
            else: k=s.kind(o,i)
            if k=='opaque' or (k=='thin' and not thin): return t2,o,l,n,i,m
            t=max(t2,t)+max(2e-5,t2*1e-6)
        return None
def cinfo(cam,dg):
    c=cam.evaluated_get(dg); m=c.matrix_world.copy(); d=cam.data; z=d.dof.focus_distance
    if d.dof.use_dof and d.dof.focus_object: z=max(.001,-(m.inverted()@d.dof.focus_object.evaluated_get(dg).matrix_world.translation).z)
    return dict(p=m.translation.copy(),R=m.to_3x3().normalized(),lens=d.lens,sw=d.sensor_width,sx=d.shift_x,sy=d.shift_y,z=z,N=d.dof.aperture_fstop if d.dof.use_dof else 0,near=d.clip_start)
def direction(c,u,v):
    """render script"""
    k=c['sw']/c['lens']; return c['R']@Vector(((u-.5+c['sx'])*k,((v-.5)*H/W+c['sy'])*k,-1))
def project(c,p):
    q=c['R'].transposed()@(Vector(p)-c['p']); z=-q.z
    if z<=1e-6: return None
    k=c['lens']/c['sw']; return (q.x/z*k+.5-c['sx'],(q.y/z*k-c['sy'])*W/H+.5,z)
def coc(c,z):
    """render script"""
    if not c['N']: return 0.
    f=c['lens']/1000; d=max(c['z'],f*1.01); return f*f/c['N']*abs(z-d)/(z*(d-f))/(c['sw']/1000)*W

def campath(s,cam,n0,n1):
    F=list(range(n0,n1+1)); chain=[]; o=cam; simple=True
    while o:
        chain.append(o); simple&=not(o.constraints or (o.animation_data and (o.animation_data.drivers or o.animation_data.nla_tracks)) or (o.parent and o.parent_type!='OBJECT')); o=o.parent
    def val(o,f):
        g=defaultdict(dict)
        for c in fcurves(o): g[c.data_path][c.array_index]=c.evaluate(f)
        def v(p): return [g[p].get(i,x) for i,x in enumerate(getattr(o,p))]
        rm=o.rotation_mode
        if rm=='QUATERNION': r=Quaternion(v('delta_rotation_quaternion')).normalized()@Quaternion(v('rotation_quaternion')).normalized()
        elif rm=='AXIS_ANGLE': a=v('rotation_axis_angle'); r=Quaternion(a[1:],a[0])
        else: r=Euler([a+b for a,b in zip(v('rotation_euler'),v('delta_rotation_euler'))],rm).to_quaternion()
        M=Matrix.LocRotScale(Vector(v('location'))+Vector(v('delta_location')),r,Vector([a*b for a,b in zip(v('scale'),v('delta_scale'))])); return (o.matrix_parent_inverse@M) if o.parent else M
    def mat(f):
        M=Matrix.Identity(4)
        for o in chain: M=val(o,f)@M
        return M
    if simple:
        for f in (n0,(n0+n1)//2,n1):
            s.frame_set(f); a=mat(f); b=cam.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
            if max(abs(a[i][j]-b[i][j]) for i in range(3) for j in range(4))>1e-4: simple=False; break
    L=[]; Z=[]; lf=next((c for c in fcurves(cam.data) if c.data_path=='lens'),None); zf=next((c for c in fcurves(cam.data) if c.data_path=='dof.focus_distance'),None)
    MM=[]
    for f in F:
        if simple: MM.append(mat(f))
        else: s.frame_set(f); MM.append(cam.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy())
        L.append(lf.evaluate(f) if lf else cam.data.lens); Z.append(zf.evaluate(f) if zf else cam.data.dof.focus_distance)
    return F,MM,np.array(L),np.array(Z)
def smooth(a,n):
    a=np.asarray(a,float); k=np.ones(n)/n; p=n//2; b=np.concatenate([np.repeat(a[:1],p,0),a,np.repeat(a[-1:],p,0)]);
    return np.stack([np.convolve(b[:,i],k,'valid') for i in range(a.shape[1])],1) if a.ndim>1 else np.convolve(b,k,'valid')
def motion(F,M,L,Z,sw=36):
    P=np.array([m.translation for m in M]); Q=[m.to_quaternion() for m in M]
    rot=[]
    for a,b in zip(Q,Q[1:]):
        d=b@a.inverted();
        if d.w<0: d.negate()
        an=2*math.atan2(Vector((d.x,d.y,d.z)).length,d.w); ax=Vector((d.x,d.y,d.z)); rot.append(tuple(ax.normalized()*an) if ax.length>1e-9 else (0,0,0))
    rot=np.array(rot); v=np.diff(P,axis=0); sp=np.linalg.norm(v,axis=1)*30; dg=np.degrees(np.linalg.norm(smooth(rot,3),axis=1))*30
    info(f'机位 速度 平均{sp.mean():.2f} 最高{sp.max():.2f} m/s（第{F[int(sp.argmax())]}帧），转动最高 {dg.max():.0f}°/s（第{F[int(dg.argmax())]}帧），焦段 {L.min():.0f}-{L.max():.0f}')
    fast=[F[i] for i in np.where(dg>40)[0]]
    if fast: bad(f'转得太快 >40°/s：{runs(fast,3)}，最高{dg.max():.0f}°/s')

    z=np.maximum(Z[:-1],.05)[:,None]; px=(L[:-1]/sw*W)[:,None]; w=(v/z)*px; r=rot*px
    a=np.linalg.norm(np.diff(w,axis=0),axis=1)+np.linalg.norm(np.diff(r,axis=0),axis=1)
    med=np.median(a)+.15; J=[i for i in range(len(a)) if a[i]>5 and a[i]>8*med]
    if J: bad(f'速度突变（一帧之内顿一下/弹一下）：{runs([F[i+1] for i in J],3)}，最大 {max(a[i] for i in J):.0f} 像素/帧²')

    n=min(31,len(P)//2*2-1); sm=smooth(P,n); sr=np.cumsum(np.vstack([np.zeros(3),smooth(rot,n)]),0); st=[]
    for i in range(6,len(P)-6):
        q=np.linalg.norm(sm[i+6]-sm[i-6])/max(.05,Z[i])*L[i]/sw*W+np.linalg.norm(sr[i+6]-sr[i-6])*L[i]/sw*W+abs(L[i+6]/L[i-6]-1)*W/2
        if q<3: st.append(F[i])
    st=longruns(st,1,12)
    if st: bad(f'镜头停住超过12帧：{runs(st,1)}')
    return P

def uvscale(mat):
    """render script"""
    out=[]; nt=mat and mat.node_tree
    if not nt: return out
    for n in nt.nodes:
        if n.type!='TEX_IMAGE' or not n.image or not any(l for o in n.outputs for l in o.links): continue
        sc=1.; how='uv'; lay=None; s=n.inputs['Vector']; ok=True
        while s.is_linked:
            l=s.links[0]; q=l.from_node
            if q.type=='MAPPING':
                if q.inputs['Scale'].is_linked: ok=False; break
                v=q.inputs['Scale'].default_value; sc*=(abs(v[0]*v[1]) or 1)**.5 if n.projection=='FLAT' else (abs(v[0]*v[1]*v[2]) or 1)**(1/3); s=q.inputs['Vector']
            elif q.type=='TEX_COORD': how={'UV':'uv','Object':'obj'}.get(l.from_socket.name); ok=bool(how) and not q.object; break
            elif q.type=='UVMAP': lay=q.uv_map or None; break
            elif q.type=='REROUTE': s=q.inputs[0]
            else: ok=False; break
        if ok: out.append((n.image,how,sc,lay))
    return out
def density(o,ev,idx,mw,mat):
    """render script"""
    me=ev.data; best=None; pg=me.polygons[idx]
    for im,how,sc,lay in uvscale(mat):
        w,h=im.size
        if not w or not h: continue
        if how=='obj': s=abs(mw.to_3x3().determinant())**(1/3) or 1; d=(w*h)**.5*sc/s
        else:
            u=(me.uv_layers.get(lay) if lay else None) or next((x for x in me.uv_layers if x.active_render),None)
            if not u: continue
            li=list(pg.loop_indices); vs=[mw@me.vertices[i].co for i in pg.vertices]; uv=[u.data[i].uv for i in li]
            A=sum((( vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length for i in range(1,len(vs)-1))/2; B=abs(sum(uv[i].x*uv[(i+1)%len(uv)].y-uv[(i+1)%len(uv)].x*uv[i].y for i in range(len(uv))))/2
            if A<1e-12: continue
            d=(B*w*h/A)**.5*sc
        if best is None or d>best[0]: best=(d,im.name,w)
    return best

def facets(o,ev,c,mw):
    """render script"""
    me=ev.data; nv=len(me.vertices); np_=len(me.polygons)
    if not 8<=np_<=400000: return None
    co=np.empty(nv*3); me.vertices.foreach_get('co',co); m=np.array(mw); X=co.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    ls=np.empty(np_,'i4'); lt=np.empty(np_,'i4'); me.polygons.foreach_get('loop_start',ls); me.polygons.foreach_get('loop_total',lt); le=np.empty(len(me.loops),'i4'); me.loops.foreach_get('edge_index',le); lv=np.empty(len(me.loops),'i4'); me.loops.foreach_get('vertex_index',lv)
    pn=np.empty(np_*3); me.polygons.foreach_get('normal',pn); nm=pn.reshape(-1,3)@np.linalg.inv(m[:3,:3]); nm/=np.linalg.norm(nm,axis=1)[:,None]+1e-12
    pi=np.repeat(np.arange(np_),lt); od=np.argsort(le,kind='stable'); e=le[od]; q=pi[od]; two=np.where((e[1:]==e[:-1]))[0]; E=e[two]; a=q[two]; b=q[two+1]
    ed=np.empty(len(me.edges)*2,'i4'); me.edges.foreach_get('vertices',ed); ed=ed.reshape(-1,2)
    cp=np.array(c['p']); fa=np.einsum('ij,ij->i',nm[a],X[lv[ls[a]]]-cp)<0; fb=np.einsum('ij,ij->i',nm[b],X[lv[ls[b]]]-cp)<0; cs=np.einsum('ij,ij->i',nm[a],nm[b])
    S=E[(fa!=fb)|((cs<.8)&(fa|fb))]
    if not len(S) or len(S)>200000: return None
    q=(X-cp)@np.array(c['R']); z=-q[:,2]; k=c['lens']/c['sw']*W; z1=np.maximum(z,1e-4); x=np.stack([q[:,0]/z1*k+W/2-c['sx']*W,q[:,1]/z1*k+H/2-c['sy']*W],1)
    nb=defaultdict(list)
    for i,j in ed[S]: nb[i].append(j); nb[j].append(i)
    hit=[]
    for v,(ns) in nb.items():
        if len(ns)!=2 or z[v]<=c['near'] or z[ns[0]]<=c['near'] or z[ns[1]]<=c['near'] or not(0<x[v,0]<W and 0<x[v,1]<H): continue
        if coc(c,z[v])>5: continue
        d1=x[v]-x[ns[0]]; d2=x[ns[1]]-x[v]; l1=math.hypot(*d1); l2=math.hypot(*d2); L=min(l1,l2)
        if L<12: continue
        t=math.degrees(abs(math.atan2(d1[0]*d2[1]-d1[1]*d2[0],d1@d2)))
        if 6<t<40 and max(l1,l2)<3*L and L*math.radians(t)/8>.35: hit.append((L,t,v))
    G={v for _,_,v in hit}; hit=[h for h in hit if any(n in G for n in nb[h[2]])]
    if len(hit)<4: return None
    return sorted(hit,key=lambda h:-h[0]*h[1]),X,x

class Shape:
    def __init__(s,o,dg):
        ev=o.evaluated_get(dg); me=ev.data; n=len(me.vertices); a=np.empty(n*3); me.vertices.foreach_get('co',a); s.o=o; s.M=ev.matrix_world.copy(); s.I=s.M.inverted_safe(); m=np.array(s.M); s.X=a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        s.lo=s.X.min(0); s.hi=s.X.max(0); s.dim=s.hi-s.lo; s.t=None; s.dg=dg; e=np.empty(len(me.edges)*2,'i4'); me.edges.foreach_get('vertices',e); s.E=e.reshape(-1,2); s.np=len(me.polygons); s._c=None; s.me=me
    def tree(s):
        if s.t is None: s.t=BVHTree.FromObject(s.o,s.dg)
        return s.t
    def closed(s):
        if s._c is None: le=np.empty(len(s.me.loops),'i4'); s.me.loops.foreach_get('edge_index',le); s._c=len(le)>0 and bool((np.bincount(le,minlength=len(s.E))==2).all())
        return s._c
    def near(s,p):
        p=Vector(p); l,n,i,d=s.tree().find_nearest(s.I@p)
        return (1e9,None) if l is None else ((s.M@l-p).length,s.M@l)
    def inside(s,p):
        q=s.I@Vector(p)
        for d in (Vector((.13,.27,.95)),Vector((.91,.21,-.33)),Vector((-.4,.88,.2))):
            d=d.normalized(); a=q.copy(); k=0
            while k<60:
                l,n,i,t=s.tree().ray_cast(a,d)
                if l is None: break
                k+=1; a=l+d*1e-6
            if k%2==0: return False
        return True
def boxnear(a,b,g): return bool((a.lo-g<=b.hi).all() and (b.lo-g<=a.hi).all())
def pick(X,o,g,n):
    i=np.where(((X>=o.lo-g)&(X<=o.hi+g)).all(1))[0]
    return X[i[np.linspace(0,len(i)-1,min(n,len(i))).astype(int)]] if len(i) else X[:0]
def touch(a,b,g=.005):
    for u,v in ((a,b),(b,a)):
        for p in pick(u.X,v,g,2500):
            if v.near(p)[0]<=g: return True
    for u,v in ((a,b),(b,a)):
        if not v.np: continue
        m=(u.X[u.E[:,0]]+u.X[u.E[:,1]])/2; ok=np.where(((np.minimum(u.X[u.E[:,0]],u.X[u.E[:,1]])<=v.hi+g)&(np.maximum(u.X[u.E[:,0]],u.X[u.E[:,1]])>=v.lo-g)).all(1))[0]
        for i in ok[:3000]:
            p=v.I@Vector(u.X[u.E[i,0]]); q=v.I@Vector(u.X[u.E[i,1]]); d=q-p
            if d.length>1e-9 and v.tree().ray_cast(p,d.normalized(),d.length)[0] is not None: return True
        for t in (.25,.5,.75):
            for i in ok[:800]:
                if v.near(u.X[u.E[i,0]]*(1-t)+u.X[u.E[i,1]]*t)[0]<=g: return True
    return False
def depth(a,b):
    """render script"""
    if not b.closed(): return 0,None
    m=(0,None)
    for p in pick(a.X,b,0,250):
        d=b.near(p)[0]
        if d>max(m[0],.005) and b.inside(p): m=(d,p)
    return m
def anc(o):
    r={o.name}
    while o.parent: o=o.parent; r.add(o.name)
    return r
def moving(o):
    while o:
        if any(f.data_path.startswith(('location','rotation','scale','delta')) and len({round(k.co.y,5) for k in f.keyframe_points})>1 for f in fcurves(o)): return True
        o=o.parent
    return False
def subs(cues,n,fps,path):
    J=None
    if os.path.exists(path): J=json.load(open(path,encoding='utf-8'))['cues']
    C=sorted(cues,key=lambda c:c['f0'])
    for i,c in enumerate(C):
        if c['k'] not in('line','narr'): continue
        z=re.sub(r'[^\w%]|_','',c['zh']); d=(c['f1']-c['f0'])/fps; need=len(re.findall(r'[\u3400-\u9fff]',z))/6+len(re.findall(r'[A-Za-z0-9.%]+',z))*.35+.6
        if d<need-.05: bad(f'字幕太短：“{c["zh"][:12]}” 第{c["f0"]:.0f}帧，{d:.1f}秒，至少{need:.1f}秒')
        if c['f1']>n: bad(f'字幕超出片尾：“{c["zh"][:12]}” 到{c["f1"]:.0f}帧，片长{n}')
        if c['f0']<1: bad(f'字幕早于第1帧：“{c["zh"][:12]}”')
        for b in C[:i]:
            if b['k'] in('line','narr') and b['f1']>c['f0']+.5: bad(f'字幕重叠：“{b["zh"][:10]}”（到{b["f1"]:.0f}帧）和“{c["zh"][:10]}”（从{c["f0"]:.0f}帧）')
    A=[(c['zh'],round((c['f0']-1)/fps,2),round((c['f1']-1)/fps,2)) for c in C if c['k']!='note']
    if J is None:
        if A: bad('没有 cluster/subs/ 里的字幕文件')
    elif sorted(A)!=sorted((c['zh'],round(c['t0'],2),round(c['t1'],2)) for c in J if c['k']!='note'): bad('cluster/subs 的字幕文件是旧的，跟 take.py 对不上')
def files(tdir):
    try: tr=set(subprocess.run(['git','-C',ROOT,'ls-files','-z','cluster'],capture_output=True).stdout.decode().split('\0'))
    except Exception: tr=None
    def chk(kind,name,fp,packed):
        if packed or not fp or fp.startswith('<'): return
        p=os.path.abspath(bpy.path.abspath(fp))
        if not os.path.exists(p): bad(f'{kind}丢了：{name} {p}')
        elif not p.startswith(CL+'/'): bad(f'{kind}没打包，在 cluster/ 外面：{name} {p}')
        elif tr is not None and os.path.relpath(p,ROOT) not in tr: bad(f'{kind}还没进 git：{os.path.relpath(p,ROOT)}')
    for i in bpy.data.images:
        if i.source in('FILE','SEQUENCE','MOVIE','TILED') and i.users: chk('贴图',i.name,i.filepath,i.packed_file or len(i.packed_files))
    for f in bpy.data.fonts:
        if f.users: chk('字体',f.name,f.filepath,f.packed_file)
    for l in bpy.data.libraries:
        if any(getattr(x,'library',None)==l for x in (*bpy.data.objects,*bpy.data.materials,*bpy.data.meshes)): chk('外链 blend',l.name,l.filepath,l.packed_file)
    for v in bpy.data.volumes: chk('体积',v.name,v.filepath,v.packed_file)
    for x in bpy.data.cache_files: chk('缓存',x.name,x.filepath,None)
    done=set(); r=True
    for p,m,fl in SEEN_IO:
        if (p,m) in done: continue
        done.add((p,m)); w=m=='!' or any(k in m for k in 'wax+') or fl&3
        if m=='!': bad('take.py 调了',p); continue
        if '__pycache__' in p or p.endswith('.pyc') or p=='/dev/null': continue
        if w: bad('take.py 写了文件：',p)
        elif not p.startswith((CL+'/',sys.prefix,os.path.dirname(bpy.app.binary_path))) and not p.startswith(('/usr/','/proc/','/sys/','/etc/')): bad('take.py 读了 cluster/ 外的文件：',p)
        elif p.startswith(CL+'/') and tr is not None and os.path.isfile(p) and os.path.relpath(p,ROOT) not in tr: bad('读的文件还没进 git：',os.path.relpath(p,ROOT))
def main(arg):
    tdir=arg if arg.startswith('/') else f'{CL}/takes/{arg}'; p=tdir+'/take.py'; name=os.path.basename(tdir.rstrip('/')); J=json.load(open(tdir+'/take.json',encoding='utf-8')); setp=bpy.data.filepath
    src=[p]+[os.path.join(tdir,f) for f in os.listdir(tdir) if f.endswith('.py') and f!='take.py' and re.search(r'\b(import|from)\s+[\w, ]*\b'+re.escape(f[:-3])+r'\b',open(p,encoding='utf-8').read())]
    if scan(src): return bad('有禁用的调用，没有往下跑')
    if setp and os.path.basename(setp)!=J.get('set'): bad(f'打开的景 {os.path.basename(setp)} 跟 take.json 的 {J.get("set")} 不一样')
    before=settings(); MSG=None
    try: sec=run(p)
    except BaseException: return bad('take.py 跑不通：\n'+'\n'.join(traceback.format_exc().splitlines()[-6:]))
    s=bpy.context.scene; after=settings(); n=J['frames']; fps=s.render.fps/s.render.fps_base
    info(f'take.py 跑了 {sec:.0f} 秒');
    if sec>300: bad(f'take.py 跑了 {sec:.0f} 秒，太久')
    for l in EXEC_OUT:
        if re.search(r'LOG |Traceback|坏字(?! 没有)',l): info('take.py 自己打印：',l[:150])
    for k in before:
        if before[k]!=after[k]: bad(f'take.py 改了渲染设置 {k}：{before[k]} → {after[k]}')
    cut=next((c['frames'] for t in [CL+'/cuts/'+name[:2]+'.json'] if os.path.exists(t) for c in json.load(open(t))['takes'] if c['take']==name),None)
    if (s.frame_start,s.frame_end)!=(1,n): bad(f'帧段 {s.frame_start}-{s.frame_end}，take.json 是 1-{n}')
    if cut and cut!=n: bad(f'take.json {n} 帧，cuts/{name[:2]}.json 是 {cut} 帧')
    if J.get('take')!=name: bad('take.json 的 take 写的是',J.get('take'))
    if abs(fps-30)>1e-6: bad('帧率',fps)
    cam=s.camera
    if not cam or cam.type!='CAMERA': return bad('场景没有机位')
    for m in s.timeline_markers:
        if m.camera and m.camera!=cam: bad('时间线标记会换机位',m.frame,m.camera.name)
    if s.render.use_motion_blur is False: bad('运动模糊没打开')
    Tm=sys.modules.get('text3d'); subs(list(Tm.CUES) if Tm else [],n,fps,f'{CL}/subs/{name}.json'); files(tdir)
    F8=[round(1+(n-1)*i/7) for i in range(8)]; D1=digest(F8); focus=FOCUS[0] if FOCUS else None
    key=hashlib.md5(b''.join(open(q,'rb').read() for q in src+[CL+'/lib/'+x for x in ('look.py','s20.py','text3d.py') if os.path.exists(CL+'/lib/'+x)])+(str(os.path.getmtime(setp)) if setp else '').encode()).hexdigest(); cache=os.path.join(bpy.app.tempdir,'..',f'check_take_{name}.json')
    nd={}
    try:
        old=json.load(open(cache))
        if old['key']==key: nd=diff(old['d'],D1)
    except Exception: pass
    json.dump({'key':key,'d':D1},open(cache,'w'))
    vis,an=sync(s); s.frame_set(1); R=Ray(vis); dgset=R
    info(f'进程间对比{"过" if not nd else "不同"}')

    F,M,L,Z=campath(s,cam,1,n); P=motion(F,M,L,Z,cam.data.sensor_width)

    step=max(4,math.ceil(n/90)); GX,GY=40,22; fr=sorted({*range(1,n+1,step),n}); sph=[]
    for i in range(120): y=1-2*(i+.5)/120; r=(1-y*y)**.5; t=i*2.39996; sph.append(Vector((r*math.cos(t),r*math.sin(t),y)))
    near=[];ins=defaultdict(list);clip=defaultdict(list);thru=defaultdict(list);soft=[];sharpshare=[];cover=[];emptyf=[];seen=set();big=defaultdict(float);hits8={};sub=defaultdict(list);cen=[];nearobj={}
    pick8={min(fr,key=lambda f:abs(f-x)) for x in np.linspace(1,n,10)}; LS=[o for o in s.objects if o.type=='LIGHT' and o.name in vis]; share=defaultdict(float); done=[]
    for f in fr:
        if not left(150): break
        done.append(f); s.frame_set(f); R.new(); c=cinfo(cam,R.dg); G=[]
        for j in range(GY):
            for i in range(GX):
                u,v=(i+.5)/GX,(j+.5)/GY; d=direction(c,u,v); k=d.length; d/=k; h=R.cast(c['p'],d); G.append((u,v,h,h[0]/k if h else 1e4,d))
        for g in G:
            if g[2]: seen.add(g[2][1].name)

        C=[coc(c,g[3]) for g in G]; nn=sum(1 for g in G if g[3]<.4)/len(G); nb=sum(1 for g,b in zip(G,C) if g[3]<.4 and b>25)/len(G); cover.append((nn,f));
        if nb>.6: near.append(f)
        sh=sum(1 for g,b in zip(G,C) if b<4 and g[1]>.15 and g[2])/len(G); sharpshare.append(sh)
        if sh<.015: soft.append(f)
        if sum(1 for g in G if g[2])<.03*len(G): emptyf.append(f)
        m=[(g[3],b) for g,b in zip(G,C) if .4<g[0]<.6 and .4<g[1]<.6 and g[2]]
        if m: cen.append((f,float(np.median([x[0] for x in m])),float(np.median([x[1] for x in m])),c['z']))

        if focus is not None:
            o=None
            if isinstance(focus,list):
                k=[x for x in focus if x[0]<=f] or focus[:1]; q=k[-1]; o=q[1] if q[0]>=f or (len(k)==len(focus)) or next(x for x in focus if x[0]>f)[1]==q[1] else None
            else: o=focus
            if o is not None:
                ob=o if hasattr(o,'matrix_world') else None; w=ob.evaluated_get(R.dg).matrix_world.translation if ob else Vector(o); q=project(c,w)
                if not q or not(-.02<q[0]<1.02 and -.02<q[1]<1.02): sub['主体（对焦的点）在画外'].append(f)
                else:
                    if coc(c,q[2])>12: sub['主体没对上焦'].append(f)
                    d=w-c['p']; k=d.length; h=R.cast(c['p'],d/k); r=max(ob.dimensions)/2 if ob else 0
                    if h and h[0]<k-max(.03,.12*k,r) and h[1]!=ob and coc(c,q[2]*h[0]/k)<60: sub[f'主体被挡住（{h[1].name}）'].append(f)
                    if not ob and coc(c,q[2])<=12 and (not h or h[0]>k*1.35):
                        if sh<.05: sub['对焦在空气里，画面几乎没有清楚的地方'].append(f)

        back=defaultdict(int); mind=(9,None); dl=max(c['near']*1.3,.004)
        for d in sph:
            h=R.cast(c['p'],d,far=4)
            if h:
                if h[3].dot(d)>0: back[h[1].name]+=1
                if h[0]<mind[0]: mind=(h[0],h[1].name)
        for k,v in back.items():
            o=bpy.data.objects[k]
            if v>84 and o.type=='MESH' and max(o.dimensions)<3:
                if Shape(o,R.dg).closed(): ins[k].append(f)
        g=min(G,key=lambda g:g[3])
        if g[2] and g[3]<dl: clip[g[2][1].name].append(f)
        elif mind[0]<.003: clip[mind[1]].append(f)

        for i in range(f-1,min(f-1+step,n-1)):
            a,b=Vector(P[i]),Vector(P[i+1]); d=b-a
            if d.length<1e-7: continue
            h=R.cast(a,d.normalized(),far=d.length)
            if h:
                if moving(h[1]): s.frame_set(i+1); R.new(); h=R.cast(a,d.normalized(),far=d.length); s.frame_set(f); R.new()
                if h: thru[h[1].name].append(i+1)
        if f in pick8:
            hits8[f]=1; cnt=defaultdict(list)
            for g,b in zip(G,C):
                if g[2]: cnt[g[2][1].name].append((g,b))

            pts=[g for g in G if g[2]][::9]; lit=defaultdict(float)
            for g in pts:
                t,o,l,nr,i,mw=g[2]; nr=nr if nr.dot(g[4])<0 else -nr; e=g[4]-2*g[4].dot(nr)*nr; h=R.cast(l+nr*1e-3,e,cam=False)
                if h: seen.add(h[1].name)
                for lo in LS:
                    if lo.hide_render or lo.data.energy<=0: continue
                    le=lo.evaluated_get(R.dg); mat=le.matrix_world; ld=lo.data; ax=-(mat.to_3x3().col[2]).normalized()
                    if ld.type=='SUN': dd=-ax; k=1e3; I=ld.energy*math.pi
                    else:
                        dd=mat.translation-l; k=dd.length; dd=dd/max(k,1e-6); I=ld.energy/(4*math.pi*max(k,.05)**2); co=(-dd).dot(ax)
                        if ld.type=='AREA': I*=max(0,co)*4
                        if ld.type=='SPOT' and co<math.cos(ld.spot_size/2): I=0
                    I*=max(0,dd.dot(nr))*max(ld.color)
                    if I<=0: continue
                    h=R.cast(l+nr*1e-3,dd,far=max(k-.03,.001),cam=False,shadow=True)
                    if h: seen.add(h[1].name); continue
                    lit[lo.name]+=I
            tt=sum(lit.values()) or 1
            for k,v in lit.items(): share[k]=max(share[k],v/tt)

            for nm,gs in sorted(cnt.items(),key=lambda kv:-len(kv[1])):
                if len(gs)<.012*len(G) or not left(140): continue
                o=bpy.data.objects[nm]
                if o.type!='MESH': continue
                ev=o.evaluated_get(R.dg); zz=min(g[3] for g,b in gs); nearobj[nm]=min(nearobj.get(nm,(9e9,0)),(zz,f)); rr=[]
                sg=[g for g,b in gs if b<5]
                if len(sg)>=.012*len(G) and not FOG.search(nm):
                    for g in sg[::max(1,len(sg)//10)]:
                        i=g[2][4]
                        if i>=len(ev.data.polygons): continue
                        mi=ev.data.polygons[i].material_index; mt=o.material_slots[mi].material if mi<len(o.material_slots) else None; d=density(o,ev,i,g[2][5],mt)
                        if d: rr.append((d[0]/(c['lens']/c['sw']*W/g[3]),d[1],d[2]))
                    if len(rr)>=3:
                        rr.sort(); q=rr[len(rr)//2]
                        if q[0]<.7: big[(nm,q[1],q[2])]=min(big.get((nm,q[1],q[2]),(9,0,0)),(q[0],f,len(sg)/len(G)))
                if zz<6 and not FOG.search(nm):
                    fc=facets(o,ev,c,gs[0][0][2][5])
                    if fc:
                        hh,X,x=fc; ok=0
                        for Lp,t,v in hh[:12]:
                            q=Vector(X[v]); d=q-c['p']; k=d.length; h=R.cast(c['p'],d/k,far=k*.995); ok+=(not h) or h[1]==o and h[0]>k*.97
                        if ok>=4 and hh[0][0]*hh[0][1]>big.get(('折',nm),(0,))[0]: big[('折',nm)]=(hh[0][0]*hh[0][1],f,hh[0][0],hh[0][1],[round(q/1) for q in x[hh[0][2]]])
    last=done[-1]
    if last!=n: info(f'时间到，只查到第{last}帧')
    for k,v in ins.items(): bad(f'镜头在东西里面：{k} 帧 {runs(v,step)}')
    for k,v in clip.items(): bad(f'镜头贴到/切到东西（近裁切{cam.data.clip_start:.3f}m）：{k} 帧 {runs(v,step)}')
    for k,v in thru.items(): bad(f'镜头穿过面：{k} 帧 {runs(v,2)}')
    if (x:=longruns(soft,step,10)): bad(f'画面里没有清楚的东西（虚圈都 >4 像素）：{runs(x,step)}')
    if (x:=longruns(near,step,20)): bad(f'0.4 米内的虚影盖住 60% 以上画面：{runs(x,step)}')
    if (x:=longruns(emptyf,step,8)): bad(f'画面是空的：{runs(x,step)}')
    for k,v in sub.items():
        if (x:=longruns(v,step,10)): bad(f'{k}：{runs(x,step)}')
    m=max(cover); info(f'0.4 米内的面最多盖住画面 {m[0]*100:.0f}%（第{m[1]}帧），超过一半的帧：{runs([f for v,f in cover if v>.5],step) or "无"}')
    if cen: info('中心 帧:实际距离/对焦距离/虚圈像素  '+'  '.join(f'{f}:{a:.2f}/{z:.2f}/{b:.0f}' for f,a,b,z in cen[::max(1,len(cen)//8)]))
    for k,v in sorted(((k,v) for k,v in big.items() if len(k)==3),key=lambda kv:kv[1][0])[:8]: bad(f'贴图不够细：{k[0]} 用 {k[1]}（{k[2]}px），每屏幕像素只有 {v[0]:.2f} 个贴图像素，第{v[1]}帧，占画面{v[2]*100:.0f}%')
    for k,v in sorted(((k,v) for k,v in big.items() if len(k)==2),key=lambda kv:-kv[1][0])[:8]: bad(f'圆边看得出折角：{k[1]} 第{v[1]}帧，一段 {v[2]:.0f} 像素折 {v[3]:.0f}°，屏幕位置（左下起，1080p）{v[4]}')
    info('最近的东西：'+'，'.join(f'{k} {z:.2f}m@{f}' for k,(z,f) in sorted(nearobj.items(),key=lambda kv:kv[1])[:6]))

    fl={};pen={};cache_={}
    for f in sorted(pick8)[1::2]:
        if not left(165): info('时间不够，悬空只查了一部分'); break
        s.frame_set(f); R.new(); c=cinfo(cam,R.dg); SH={}; cp=np.array(c['p'])
        def shp(o):
            if o.name not in SH:
                try: SH[o.name]=Shape(o,R.dg)
                except Exception: SH[o.name]=None
            return SH[o.name]
        A=[]
        for o in s.objects:
            if o.type!='MESH' or o.name not in vis or o.hide_render or not o.visible_camera or okind(o)=='none' or not len(o.data.vertices): continue
            b=np.array([tuple(o.matrix_world@Vector(q)) for q in o.bound_box]); A.append((o,b.min(0),b.max(0)))
        def nbr(sh): return [o for o,l,h in A if o!=sh.o and (l<=sh.hi+.006).all() and (h>=sh.lo-.006).all()]
        def con(a,b):
            k=(f,*sorted((a.o.name,b.o.name)))
            if k not in cache_: cache_[k]=boxnear(a,b,.005) and touch(a,b)
            return cache_[k]
        for o,l,h in A:
            d=np.linalg.norm(np.maximum(0,np.maximum(l-cp,cp-h)))
            if d>2 or o.name not in seen or o.name in fl or FOG.search(o.name) or max(h-l)>1.5 or max(h-l)<.004 or okind(o)!='opaque' or cam.name in anc(o) or not left(165): continue
            a=shp(o)
            if not a or not project(c,(a.lo+a.hi)/2): continue
            q=[a]; got={o.name}; ok=False
            while q and not ok and len(got)<30:
                x=q.pop()
                for y in nbr(x):
                    if y.name in got: continue
                    ys=shp(y)
                    if not ys: continue
                    if con(x,ys):
                        got.add(y.name)
                        if max(ys.dim)>1.5: ok=True; break
                        q.append(ys)
            if not ok and len(got)<30 and not moving(o):
                g=1e9
                for y in A:
                    if y[0].name in got: continue
                    if (y[1][:2]<=a.hi[:2]).all() and (y[2][:2]>=a.lo[:2]).all() and y[1][2]<a.lo[2]:
                        ys=shp(y[0]); low=a.X[a.X[:,2]<a.lo[2]+.002][:40]
                        for p in low:
                            r=ys and ys.tree().ray_cast(ys.I@Vector(p),(ys.I.to_3x3()@Vector((0,0,-1))).normalized())
                            if r and r[0] is not None: g=min(g,(ys.M@r[0]-Vector(p)).length)
                for k in got: fl[k]=None
                fl[o.name]=(f,g,len(got))
            if max(a.dim)<1.2:
                for y in nbr(a):
                    k=tuple(sorted((o.name,y.name)))
                    if k in pen or anc(o)&anc(y) or okind(y)!='opaque' or re.search('雪|snow|LOOK',y.name): continue
                    ys=shp(y); pen[k]=None
                    if not ys: continue
                    e=depth(a,ys)
                    if e[0]>max(.006,.2*min(a.dim.min(),ys.dim.min())): pen[k]=(e[0],f,o.name,y.name)
    X=[(k,v) for k,v in fl.items() if v]
    for k,(f,g,m) in X[:8]: bad(f'悬空：{k}{f"（连着它的共{m}件）" if m>1 else ""} 第{f}帧，'+(f'离下面 {g*1000:.0f} 毫米' if g<9 else '下面什么也没有'))
    if len(X)>8: bad(f'悬空还有 {len(X)-8} 件：'+'，'.join(k for k,v in X[8:20]))
    for d,f,a,b in sorted((v for v in pen.values() if v),reverse=True)[:6]: bad(f'穿插：{a} 插进 {b} {d*1000:.0f} 毫米，第{f}帧')

    on=[o for o in LS if not o.hide_render or o.name in an]; idle=[o.name for o in on if share.get(o.name,0)<.005]
    info(f'灯 {len(on)} 盏；直射占比最高：'+'，'.join(f'{k} {v*100:.0f}%' for k,v in sorted(share.items(),key=lambda x:-x[1])[:6])+(f'；没照到看得见的地方（{len(idle)}）：'+'，'.join(idle[:10]) if idle else ''))
    tris=0;cnt={};uniq={};s.frame_set(max(1,n//2)); dg=bpy.context.evaluated_depsgraph_get(); mats=set()
    for i in dg.object_instances:
        o=i.object.original
        if o.type not in('MESH','CURVE','FONT','SURFACE') or o.name not in vis or (o.hide_render and o.name not in an): continue
        for sl in o.material_slots:
            if sl.material: mats.add(sl.material)
        if o.type!='MESH': continue
        me=i.object.data; t=len(me.loops)-2*len(me.polygons); tris+=t; k=me.original.name if not o.modifiers and me.original else o.name; uniq[k]=t; cnt[o.name]=cnt.get(o.name,0)+t
    ims=set(); st=[m.node_tree for m in mats if m.node_tree]+([s.world.node_tree] if s.world and s.world.node_tree else []); sn=set()
    while st:
        t=st.pop()
        if t in sn: continue
        sn.add(t)
        for q in t.nodes:
            if getattr(q,'image',None): ims.add(q.image)
            if q.type=='GROUP' and q.node_tree: st.append(q.node_tree)
    sz={i.name:i.size[0]*i.size[1]*4*(2 if i.is_float else 1) for i in ims}; tx=sum(sz.values())/2**30; gm=sum(uniq.values())*220/2**30
    info(f'三角面 {tris/1e6:.1f}M（不重复 {sum(uniq.values())/1e6:.1f}M≈{gm:.1f}GB），贴图 {len(ims)} 张≈{tx:.1f}GB，合计≈{tx+gm:.1f}GB')
    if tx+gm>10: bad(f'显存估计 {tx+gm:.1f}GB，超过 10GB；最大：'+'，'.join(f'{k} {v/2**20:.0f}MB' for k,v in sorted(sz.items(),key=lambda x:-x[1])[:5]))
    un=sorted(((t,k) for k,t in cnt.items() if k not in seen and t>20000),reverse=True)
    if un and last==n:
        keep=[]
        bx={k:[bpy.data.objects[k].matrix_world@Vector(q) for q in bpy.data.objects[k].bound_box] for t,k in un[:60] if not moving(bpy.data.objects[k])}; vis_=set()
        for f in range(0,n,max(1,n//60)):
            c=dict(p=M[f].translation,R=M[f].to_3x3().normalized(),lens=L[f],sw=cam.data.sensor_width,sx=0,sy=0)
            for k,b in bx.items():
                q=[project(c,p) for p in b]
                if any(z is None for z in q) and not all(z is None for z in q): vis_.add(k)
                q=[z for z in q if z]
                if q and min(z[0] for z in q)<1.05 and max(z[0] for z in q)>-.05 and min(z[1] for z in q)<1.05 and max(z[1] for z in q)>-.05: vis_.add(k)
        keep=[(t,k) for t,k in un if k in bx and k not in vis_]
        if keep: info(f'一直在画外、倒影和影子里也没碰到，可以关掉（{sum(t for t,k in keep)/1e6:.2f}M 面）：'+'，'.join(f'{k} {t//1000}k' for t,k in keep[:8]))

    if left(170-sec) :
        if setp: bpy.ops.wm.open_mainfile(filepath=setp)
        else: bpy.ops.wm.read_factory_settings()
        MK.clear()
        try: run(p); nd.update(diff(D1,digest(F8)))
        except BaseException as e: bad('同一进程第二遍跑不通：',repr(e)[:200])
    else: info('时间不够，没有在同一进程里跑第二遍')
    if nd: bad(f'两次结果不一样（{len(nd)} 件）：'+'，'.join(f'{k}@{F8[i]}' for k,i in list(nd.items())[:8]))
if __name__=='__main__':
    A=sys.argv[sys.argv.index('--')+1:]
    try: main(A[0])
    except BaseException: BAD.append('查镜工具自己出错：\n'+traceback.format_exc())
    print(f'═══ 查镜 {A[0]}  {time.strftime("%H:%M",time.gmtime())} UTC，用时 {time.time()-T0:.0f} 秒')
    for x in BAD: print('坏',x)
    if not BAD: print('没有坏的')
    for x in INFO: print('数',x)
    sys.stdout.flush()
