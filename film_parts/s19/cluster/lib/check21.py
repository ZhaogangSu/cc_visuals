"""render script"""
import bpy,sys,os,re,math,time,json,collections
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
T0=time.time();LIMIT=float(os.environ.get('CHK_T',100));ALL=bool(os.environ.get('CHK_ALL'))
D=bpy.data;S=bpy.context.scene;VL=bpy.context.view_layer
BAD=[];WARN=[];GOOD=[]
def bad(s):BAD.append(s)
def warn(s):WARN.append(s)
def good(s):GOOD.append(s)
def base(n):
    m=re.sub(r'(\.\d+)+$','',n);return re.sub(r'[_\-]?\d+$','',m) or m
def ranges(fs,gap=1):
    out=[]
    for f in sorted(fs):
        if out and f-out[-1][1]<=gap:out[-1][1]=f
        else:out.append([f,f])
    return out
def rtxt(rs,n=6):return '、'.join(f'{a}–{b}' if a!=b else str(a) for a,b in rs[:n])+(f' 等{len(rs)}处' if len(rs)>n else '')
def cm(x):return f'{x*100:.1f}厘米' if x<1 else f'{x:.1f}米'

TP=next((a for a in sys.argv if a.replace('\\','/').endswith('take.py')),'');TK=os.path.basename(os.path.dirname(os.path.abspath(TP))) if TP else '?'
try:J=json.load(open(os.path.join(os.path.dirname(os.path.abspath(TP)),'take.json')))
except Exception:J={}
N=int(J.get('frames') or S.frame_end);CAM=S.camera
RX,RY=1920,1080

def nodes_of(nt,seen=None):
    seen=set() if seen is None else seen
    if nt is None or nt in seen:return
    seen.add(nt)
    for n in nt.nodes:
        if n.type=='GROUP':yield from nodes_of(n.node_tree,seen)
        else:yield n
def outnode(nt):
    for n in nt.nodes:
        if n.type=='OUTPUT_MATERIAL' and n.is_active_output:return n
def lum(c):return .2126*c[0]+.7152*c[1]+.0722*c[2]
MI={}
def matinfo(m):
    k=m.name if m else None
    if k in MI:return MI[k]
    r=dict(see=False,vol=False,emit=0.,imgs=[],normal=False,disp=False,bevel=False,proc=False);MI[k]=r
    nt=m.node_tree if m else None
    if not nt:return r
    o=outnode(nt)
    if o and not o.inputs['Surface'].is_linked:r['see']=True;r['vol']=o.inputs['Volume'].is_linked;return r
    if o and o.inputs['Displacement'].is_linked:r['disp']=True
    trans=opaque=0
    for n in nodes_of(nt):
        t=n.type;used=any(x.is_linked for x in n.outputs)
        if not used:continue
        if t=='BSDF_PRINCIPLED':
            P=n.inputs
            if (P['Transmission Weight'].default_value>=.5 and not P['Transmission Weight'].is_linked) or (P['Alpha'].default_value<.3 and not P['Alpha'].is_linked):trans+=1
            else:opaque+=1
            if P['Normal'].is_linked:r['normal']=True
            if P['Emission Strength'].is_linked or P['Emission Strength'].default_value>0:
                c=P['Emission Color'];r['emit']+=(1. if P['Emission Strength'].is_linked else P['Emission Strength'].default_value)*(.5 if c.is_linked else lum(c.default_value))
        elif t=='EMISSION':
            c=n.inputs['Color'];s=n.inputs['Strength'];r['emit']+=(1. if s.is_linked else s.default_value)*(.5 if c.is_linked else lum(c.default_value))
        elif t in('BSDF_GLASS','BSDF_TRANSPARENT','BSDF_REFRACTION'):trans+=1
        elif t.startswith('BSDF') or t=='SUBSURFACE_SCATTERING':opaque+=1
        elif t=='TEX_IMAGE' and n.image:r['imgs'].append((n.image,*uvscale(n)))
        elif t.startswith('TEX_') and t not in('TEX_ENVIRONMENT','TEX_COORD'):r['proc']=True
        elif t=='BEVEL':r['bevel']=True
        elif t in('BUMP','NORMAL_MAP'):r['normal']=True
    r['see']=trans>0 and opaque==0
    return r
def uvscale(n):
    """render script"""
    s=1.;so=n.inputs['Vector']
    for _ in range(12):
        if not so.is_linked:return ('UV',s)
        l=so.links[0];p=l.from_node
        if p.type=='MAPPING':
            v=p.inputs['Scale'].default_value;s*=(abs(v[0]*v[1]) or 1)**.5;so=p.inputs['Vector']
        elif p.type=='VECT_MATH':
            if p.operation=='SCALE' and not p.inputs['Scale'].is_linked:s*=abs(p.inputs['Scale'].default_value)
            if p.operation=='MULTIPLY':v=p.inputs[1].default_value;s*=(abs(v[0]*v[1]) or 1)**.5
            so=p.inputs[0]
        elif p.type=='TEX_COORD':return ({'UV':'UV','Object':'OBJ','Generated':'GEN'}.get(l.from_socket.name,'?'),s)
        elif p.type=='UVMAP' or p.type=='ATTRIBUTE':return ('UV',s)
        elif p.type=='NEW_GEOMETRY':return ('WORLD',s)
        else:
            c=[i for i in p.inputs if i.is_linked]
            if not c:return ('?',s)
            so=c[0]
    return ('?',s)

class Geo:
    __slots__=('ob','bvh','M','Mi','name','root','mats','pm','inst','key','tris','see','diag')
    def ray(s,o,d):
        """render script"""
        lo=s.Mi@o;ld=s.Mi.to_3x3()@d
        if ld.length_squared<1e-30:return None
        if s.bvh is not None:p,n,i,_=s.bvh.ray_cast(lo,ld.normalized());ok=p is not None
        else:ok,p,n,i=s.ob.ray_cast(lo,ld.normalized())
        if not ok:return None
        w=s.M@p;return ((w-o).dot(d),w,(s.Mi.to_3x3().transposed()@n).normalized(),i)
    def near(s,p,r):
        lo=s.Mi@p;k=1/max(1e-9,min(c.length for c in s.M.to_3x3().transposed()))
        if s.bvh is not None:q,n,i,_=s.bvh.find_nearest(lo,r*k*1.01);ok=q is not None
        else:ok,q,n,i=s.ob.closest_point_on_mesh(lo,distance=r*k*1.01)
        if not ok:return None
        w=s.M@q;e=(w-p).length
        return (e,w,(s.Mi.to_3x3().transposed()@n).normalized(),i) if e<=r else None
    def mat(s,i):
        if not s.mats:return None
        if s.bvh is not None:k=s.pm[i] if s.pm is not None and i<len(s.pm) else 0
        else:
            P=s.ob.data.polygons;k=P[i].material_index if i<len(P) else 0
        return s.mats[min(k,len(s.mats)-1)]
MESHC={}
def sync_vis():
    """render script"""
    n=0
    for o in S.objects:
        if o.hide_viewport!=o.hide_render:o.hide_viewport=o.hide_render;n+=1
    return n
def static_vis():
    ch=[]
    def walk(lc):
        c=lc.collection
        if lc!=VL.layer_collection:
            if c.hide_viewport!=c.hide_render:c.hide_viewport=c.hide_render
            if lc.hide_viewport:lc.hide_viewport=False
        for k in lc.children:walk(k)
    walk(VL.layer_collection)
    for o in S.objects:
        try:
            if o.hide_get():o.hide_set(False)
        except RuntimeError:pass
class Frame:pass
def grab(f):
    S.frame_set(f)
    if sync_vis():VL.update()
    dg=bpy.context.evaluated_depsgraph_get();F=Frame();F.f=f;F.dg=dg
    G=[];LO=[];HI=[];bb={};F.lights=[];F.emit=[];F.keep=[]
    for i in dg.object_instances:
        o=i.object;t=o.type
        if t=='LIGHT':
            if i.is_instance or not o.original.hide_render:F.lights.append((o.original.name,o.data.original.name,i.matrix_world.copy(),o.evaluated_get(dg).data if not i.is_instance else o.data))
            continue
        if t not in('MESH','CURVE','FONT','SURFACE','META','CURVES','POINTCLOUD'):continue
        if not o.visible_camera and not i.is_instance:continue
        if t in('CURVES','POINTCLOUD'):continue
        M=i.matrix_world.copy()
        if abs(M.determinant())<1e-18:continue
        g=Geo();g.ob=o;g.bvh=None;g.pm=None;g.inst=i.is_instance;g.M=M;g.key=None
        org=o.original;g.name=org.name if not i.is_instance else (i.parent.original.name+'›'+o.data.name if i.parent and i.parent.original.name==org.name and o.data else org.name)
        g.root=org
        if t!='MESH' or i.is_instance:
            me=o.data;real=t=='MESH' and me and org.name in D.objects and org.data and me.name==org.data.name and i.parent and i.parent.original!=org
            k=(t,org.name if t!='MESH' else me.name,len(me.polygons) if t=='MESH' else 0,len(me.vertices) if t=='MESH' else 0)
            if real:g.ob=org.evaluated_get(dg);k=('R',org.name)
            c=MESHC.get(k)
            if c is None:
                if real:c=(None,None,len(me.loop_triangles) or len(me.polygons)*2,[Vector(x) for x in g.ob.bound_box],list(me.materials))
                else:
                    try:m2=me if t=='MESH' else o.to_mesh()
                    except RuntimeError:m2=None
                    if not m2 or not len(m2.polygons):c=()
                    else:
                        n=len(m2.vertices);V=np.empty(n*3,np.float32);m2.vertices.foreach_get('co',V);V=V.reshape(-1,3);lo,hi=V.min(0),V.max(0);np_=len(m2.polygons)
                        pm=np.empty(np_,np.int32);m2.polygons.foreach_get('material_index',pm)
                        if np_<250000:b=BVHTree.FromPolygons(V.tolist(),[tuple(p.vertices) for p in m2.polygons])
                        else:b=BVHTree.FromPolygons([(x,y,z) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);pm=pm[:6]
                        c=(b,pm,np_*2,[Vector((x,y,z)) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])],list(m2.materials))
                        if t!='MESH':o.to_mesh_clear()
                MESHC[k]=c
            if not c:continue
            g.bvh,g.pm,g.tris,B,ms=c;g.key=k;g.mats=[x.original if x else None for x in ms]
        else:
            if not len(o.data.polygons):continue
            B=[Vector(x) for x in o.bound_box];g.mats=[s.material.original if s.material else None for s in o.material_slots];g.tris=len(o.data.polygons)*2;g.ob=o.evaluated_get(dg);F.keep.append(g.ob)
        I=[matinfo(m) for m in g.mats]
        if I and all(x['vol'] for x in I):continue
        g.see=bool(I) and any(x['see'] for x in I)
        g.Mi=M.inverted();W=np.array([M@p for p in B]);lo=W.min(0);hi=W.max(0);G.append(g);LO.append(lo);HI.append(hi);g.diag=float(np.linalg.norm(hi-lo))
        e=max((x['emit'] for x in I),default=0)
        if e>.2 and g.diag<8:F.emit.append((len(G)-1,e))
    F.G=G;F.lo=np.array(LO).reshape(-1,3);F.hi=np.array(HI).reshape(-1,3)
    c=S.camera.evaluated_get(dg);F.C=c.matrix_world.copy();k=c.data;F.lens=k.lens;F.sensor=k.sensor_width;F.focus=(-(F.C.inverted()@k.dof.focus_object.evaluated_get(dg).matrix_world.translation).z if k.dof.focus_object else k.dof.focus_distance) if k.dof.use_dof else None;F.fst=k.dof.aperture_fstop;F.clip=k.clip_start;F.shift=(k.shift_x,k.shift_y)
    return F
def cast(F,o,d,maxd=1e9,skip=(),light=False):
    """render script"""
    F.glass=[];oo=np.array(o);dd=np.array(d);dd=np.where(np.abs(dd)<1e-12,1e-12,dd)
    a=(F.lo-oo)/dd;b=(F.hi-oo)/dd;tn=np.minimum(a,b).max(1);tf=np.maximum(a,b).min(1);ix=np.nonzero((tn<=tf+1e-6)&(tf>0)&(tn<maxd))[0];ix=ix[np.argsort(tn[ix])]
    best=None;bt=maxd
    for i in ix:
        if tn[i]>bt:break
        if i in skip:continue
        g=F.G[i]
        if light and not g.inst and not g.root.visible_shadow:continue
        r=through(F,g,o,d,int(i))
        if r and r[0]<bt:bt=r[0];best=(*r,int(i))
    return best
def through(F,g,o,d,i):
    off=0;p=o
    for _ in range(8):
        r=g.ray(p,d)
        if not r:return None
        if g.see and matinfo(g.mat(r[3]))['see']:
            F.glass.append((off+r[0],r[1],r[2],r[3],i));s=r[0]+max(2e-4,1e-4*r[0]);off+=s;p=p+d*s;continue
        return (off+r[0],r[1],r[2],r[3])
    return None
GW,GH=56,32
def grid(F):
    """render script"""
    C=F.C;Ci=C.inverted();o=C.translation;R=C.to_3x3().normalized();tw=F.sensor/F.lens/2;th=tw*RY/RX;F.tw=tw;F.th=th
    n=len(F.G);H=[[None]*GW for _ in range(GH)];F.H=H;F.gl=[]
    if not n:return

    lo,hi=F.lo,F.hi;P=np.stack([np.stack([np.where(a,hi[:,0],lo[:,0]),np.where(b,hi[:,1],lo[:,1]),np.where(c,hi[:,2],lo[:,2])],1) for a in(0,1) for b in(0,1) for c in(0,1)],1)
    m=np.array(Ci);Q=P@m[:3,:3].T+m[:3,3];z=-Q[...,2];zn=z.min(1);zf=z.max(1);cross=zn<1e-3;zz=np.maximum(z,1e-3)
    X=Q[...,0]/zz/tw-2*F.shift[0];Y=Q[...,1]/zz/th-2*F.shift[1]*RX/RY
    x0=np.where(cross,-9,X.min(1));x1=np.where(cross,9,X.max(1));y0=np.where(cross,-9,Y.min(1));y1=np.where(cross,9,Y.max(1))
    vis=np.nonzero((zf>F.clip)&(x1>-1)&(x0<1)&(y1>-1)&(y0<1))[0];zn=np.maximum(zn,0)
    for r in range(GH):
        y=1-(r+.5)*2/GH;row=vis[(y0[vis]<=y)&(y1[vis]>=y)]
        for c in range(GW):
            x=(c+.5)*2/GW-1;ix=row[(x0[row]<=x)&(x1[row]>=x)]
            if not len(ix):continue
            ix=ix[np.argsort(zn[ix])];v=Vector(((x+2*F.shift[0])*tw,(y+2*F.shift[1]*RX/RY)*th,-1));L=v.length;d=(R@v).normalized();oo=o+d*F.clip*L;b=None;bz=1e9;F.glass=[]
            for i in ix:
                if zn[i]>bz:break
                h=through(F,F.G[i],oo,d,int(i))
                if h:
                    q=h[0]/L+F.clip
                    if q<bz:bz=q;b=(int(i),q,h[1],h[2],h[3])
            H[r][c]=b
            for h in F.glass:
                q=h[0]/L+F.clip
                if q<bz:F.gl.append((r,c,h[4],q,h[1],h[2],h[3]))
    return H

print('\n═══════ 量一镜',TK,time.strftime('%H:%M:%SZ',time.gmtime()),'═══════')
if not CAM:
    print('坏　没有机位：take.py 没跑完，往上翻报错');raise SystemExit
if getattr(sys,'last_value',None) is not None or getattr(sys,'last_exc',None) is not None:bad('take.py 可能中途报错，往上翻 Traceback')
static_vis()

def section_cam():
    t=D.scenes.new('_量镜头');t.render.fps=S.render.fps;seen=set();q=[CAM]
    while q:
        o=q.pop()
        if o is None or o in seen:continue
        seen.add(o);t.collection.objects.link(o);q+=[o.parent]+[getattr(c,'target',None) for c in o.constraints]
        if o==CAM and o.data.dof.focus_object:q.append(o.data.dof.focus_object)
    t.frame_set(1);t.view_layers[0].update();dg=t.view_layers[0].depsgraph;P=[];Q=[];L=[];Z=[]
    if dg is None:
        with bpy.context.temp_override(scene=t,view_layer=t.view_layers[0]):dg=bpy.context.evaluated_depsgraph_get()
    for f in range(1,N+1):
        t.frame_set(f);c=CAM.evaluated_get(dg);m=c.matrix_world;P.append(m.translation.copy());Q.append(m.to_quaternion());L.append(c.data.lens);Z.append(c.data.dof.focus_distance)
    D.scenes.remove(t);fps=S.render.fps;P=np.array(P);L=np.array(L)
    ang=np.array([Q[i].rotation_difference(Q[i+1]).angle for i in range(N-1)]);ang=np.degrees(np.minimum(ang,2*np.pi-ang))*fps;v=np.linalg.norm(np.diff(P,axis=0),axis=1)*fps;hf=2*np.degrees(np.arctan(CAM.data.sensor_width/2/L[1:]));flow=ang/hf
    dv=np.linalg.norm(np.diff(P,2,axis=0),axis=1)*fps*fps

    k=15;Ps=np.stack([np.convolve(np.pad(P[:,i],k//2,'edge'),np.ones(k)/k,'valid') for i in range(3)],1);vs=np.linalg.norm(np.diff(Ps,axis=0),axis=1)*fps
    ks=np.convolve(np.pad(ang,k//2,'edge'),np.ones(k)/k,'valid')
    print(f'【镜头】{N}帧 {N/fps:.0f}秒　焦段 {L.min():.0f}–{L.max():.0f}毫米　全程走 {np.linalg.norm(np.diff(Ps,axis=0),axis=1).sum():.1f}米')
    print('  秒 走速米/秒 加速度 转速度/秒 画面每秒扫过几个画宽')
    for s in range(0,N//fps):
        a=slice(s*fps,min(N-1,(s+1)*fps));
        if a.start>=N-1:break
        print(f'  {s+1:>2} {vs[a].mean():6.2f} {dv[max(0,a.start-1):a.stop].mean():6.1f} {ang[a].mean():6.1f} {flow[a].mean():6.2f}')
    still=[r for r in ranges([i+1 for i in range(N-1) if vs[i]<.012 and ks[i]<.35]) if r[1]-r[0]>=12]
    slow=[r for r in ranges([i+1 for i in range(N-1) if vs[i]<.035 and ks[i]<1.2]) if r[1]-r[0]>=30]
    zoom=np.abs(np.diff(np.log(L)))*fps
    if still:
        still2=[r for r in still if zoom[r[0]-1:r[1]].max()<.03]
        (bad if still2 else warn)('镜头停死：'+rtxt(still2 or still)+'帧')
    elif slow:warn('镜头几乎不动（只剩手持的晃）：'+rtxt(slow)+'帧')
    else:good('镜头一直在走')
    whip=ranges([i+1 for i in range(N-1) if ang[i]>40],3);wide=[r for r in whip if flow[r[0]-1:r[1]].max()>.74]
    if whip:
        px=max(flow[r[0]-1:r[1]].max() for r in whip)*RX/fps*S.render.motion_blur_shutter
        (bad if wide else warn)(f'甩：{rtxt(whip)}帧，最快 {ang.max():.0f}度/秒，1080p 上一帧糊 {px:.0f} 像素')

    j=[]
    da=np.abs(np.diff(ang));lv=np.array([np.median(dv[max(0,i-6):i+7]) for i in range(len(dv))]);la=np.array([np.median(da[max(0,i-6):i+7]) for i in range(len(da))])
    for i in range(len(dv)):
        if dv[i]>max(6.,6*lv[i]) or da[i]>max(9.,7*la[i]):j.append(i+2)
    if j:
        a=max(dv[i-2] for i in j);b=max(da[i-2] for i in j);(bad if a>15 or b>15 else warn)(f'镜头突变（一帧里速度跳了一下；落地的顿、有意的可以留）：{rtxt(ranges(j,3))}帧，平移最多 {a:.0f}米/秒²，转速一帧差 {b:.0f}度/秒')
    if L.min()<28:warn(f'焦段最短 {L.min():.0f}毫米，太广')
    lv_=np.abs(np.diff(L));
    if lv_.max()>2:bad(f'焦段跳变：第{int(lv_.argmax())+2}帧')
    return P
CP=section_cam()

t=time.time();S.frame_set(1);S.frame_set(2);tf=time.time()-t
if os.environ.get('CHK_FRAMES'):FR=[int(x) for x in os.environ['CHK_FRAMES'].split(',')]
else:
    n=max(6,min(15,int(LIMIT*.45/max(.6,tf+1.8))));FR=sorted({round(1+(N-1)*i/(n-1)) for i in range(n)})
RES=[];NEARV={};MOV=set();near_cam=[];inside=[];CONT=[]
def anim(o):
    while o:
        a=o.animation_data
        if a and (a.action or a.drivers):return True
        if o.parent is None:return False
        o=o.parent
WALL=re.compile(r'墙|天空|sky|wall|穹|拱|顶|地面|地板|ground|floor|雪|snow|vault|ceiling|柱',re.I);SKIPF=re.compile(r'火|焰|flame|烟|steam|汽|雾|haze|雪|snow|尘|dust|光|水纹|影|落叶|飘|纱|花瓣|瓣|霜|冰|露|水珠|鸟|云|sky|天|树|枝|叶|草',re.I)
def dof(F):
    if F.focus is None:return 0,1e9
    f=F.lens/1000;c=2.5e-5;H=f*f/(max(.1,F.fst)*c)+f;s=max(F.focus,f*1.01);return s*(H-f)/(H+s-2*f),(s*(H-f)/(H-s) if s<H else 1e9)
def camnear(F):
    p=F.C.translation;q=np.array(p);ix=np.nonzero(((F.lo-.04<=q)&(F.hi+.04>=q)).all(1))[0];best=None
    for i in ix:
        g=F.G[i];r=g.near(p,.04)
        if r and (best is None or r[0]<best[0]):best=(r[0],g.name)
        if g.diag<6 and not g.see:
            odd=0
            for d in(Vector((.3,.2,.93)).normalized(),Vector((-.8,.55,.1)).normalized(),Vector((.4,-.9,-.2)).normalized()):
                o=p.copy();k=0
                while k<40:
                    h=g.ray(o,d)
                    if not h:break
                    k+=1;o=h[1]+d*1e-4
                odd+=k%2
            if odd==3:inside.append((F.f,g.name))
    if best:near_cam.append((F.f,*best))
def uvd(g,poly):
    """render script"""
    me=g.ob.data if g.bvh is None else None;sc=abs(g.M.determinant())**(1/3)
    if me is None or poly>=len(me.polygons):return None,None,sc
    p=me.polygons[poly];V=[g.M@me.vertices[i].co for i in p.vertices];A=sum(((V[i]-V[0]).cross(V[i+1]-V[0])).length/2 for i in range(1,len(V)-1));e=sum((V[i]-V[i-1]).length for i in range(len(V)))/len(V);u=None
    if me.uv_layers.active and A>0:
        U=[me.uv_layers.active.uv[i].vector for i in p.loop_indices];a=sum(abs((U[i]-U[0]).cross(U[i+1]-U[0]))/2 for i in range(1,len(U)-1));u=(a/A)**.5
    return u,e,sc
def top(o):
    while o.parent:o=o.parent
    return o
def solids(F):
    """render script"""
    H=F.cand
    def pts(i,n=160):
        k=(F.f,i)
        if k in PT:return PT[k]
        g=F.G[i]
        if g.bvh is not None:
            r=[(F.lo[i]+F.hi[i])/2*0+np.array([F.lo[i][0] if a else F.hi[i][0],F.lo[i][1] if b else F.hi[i][1],F.lo[i][2] if c else F.hi[i][2]]) for a in(0,1) for b in(0,1) for c in(0,1)];PT[k]=np.array(r);return PT[k]
        me=g.ob.data;m=len(me.vertices);V=np.empty(m*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)
        if m<n:
            E=np.empty(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',E);E=E.reshape(-1,2);V=np.concatenate([V]+[V[E[:,0]]*(1-u)+V[E[:,1]]*u for u in(.25,.5,.75)])
        M=np.array(g.M);W=V@M[:3,:3].T+M[:3,3];rg=np.random.default_rng(5)
        if len(W)>n:W=np.concatenate([W[np.argsort(W[:,2])[:50]],W[rg.choice(len(W),n,replace=False)]])
        PT[k]=W;return W
    PT={}
    def nb(i,pad):
        q=((F.lo-pad<=F.hi[i])&(F.hi+pad>=F.lo[i])).all(1);q[i]=False;return [int(x) for x in np.nonzero(q)[0]]
    def touch(i,j):
        A,B=F.G[i].root,F.G[j].root;R=.025 if A.parent==B or B.parent==A else .01
        for a,b in((i,j),(j,i)):
            W=pts(a);W=W[((W>=F.lo[b]-R)&(W<=F.hi[b]+R)).all(1)]
            for p in W[:90]:
                if F.G[b].near(Vector(p),R):return True
        return False
    isl=set()
    for i in H:
        if time.time()-T0>LIMIT*.93:return
        g=F.G[i];DONE.add(g.name)

        seen={i};q=[i];ok=False;first=False;n=0
        while q and not ok and n<30:
            a=q.pop(0);n+=1
            for j in sorted(nb(a,.01),key=lambda j:-F.G[j].diag)[:25]:
                if j in seen:continue
                if touch(a,j):
                    seen.add(j)
                    if a==i:first=True
                    if F.G[j].diag>4:ok=True;break
                    q.append(j)
        if not ok and n<30 and not (seen&isl):
            isl|=seen;lo=F.lo[list(seen)].min(0);c=(F.lo[i]+F.hi[i])/2;h=cast(F,Vector((c[0],c[1],lo[2]+.002)),Vector((0,0,-1)),20,skip=seen);FLOAT.append((F.f,g.name,h[0] if h else None,len(seen),any(re.search('COFFIN|接口_棺材',top(F.G[k].root).name) or '寿板' in F.G[k].name for k in seen)))

        W=pts(i);
        for j in nb(i,0)[:30]:
            b=F.G[j]
            if b.see or b.root.parent==g.root or g.root.parent==b.root or (top(b.root)==top(g.root) and not b.root.animation_data and not g.root.animation_data) or (g.root.parent==b.root and g.diag<.02):continue
            w=W[((W>=F.lo[j])&(W<=F.hi[j])).all(1)][:80];dep=0;k=0
            for p in w:
                p=Vector(p);r=b.near(p,.25)
                if not r or r[0]<.004 or (p-r[1]).dot(r[2])>=0:continue
                odd=0
                for d in(Vector((.12,.2,.97)).normalized(),Vector((.95,-.2,.24)).normalized()):
                    o=p.copy();m=0
                    while m<30:
                        x=b.ray(o,d)
                        if not x:break
                        m+=1;o=x[1]+d*1e-4
                    odd+=m%2
                if odd==2:k+=1;dep=max(dep,r[0])
            if dep>.01:PEN.append((F.f,g.name,b.name,dep,k/len(W),anim(g.root) or anim(b.root)))
FLOAT=[];PEN=[];DONE=set()
def lights(F,pt,see):
    """render script"""
    out=collections.defaultdict(float);dirs={}
    def add(n,e,v):
        n=base(n);
        if e>dirs.get(n,(0,))[0]:dirs[n]=(e,v)
        out[n]+=e
    def clear(v,dist):
        d=v.normalized();h=cast(F,pt+d*.012,d,dist-.03,light=True);return h is None
    L=[]
    for n,dn,M,d in F.lights:
        P=d.energy*2**getattr(d,'exposure',0)*lum(d.color)
        if getattr(d,'use_temperature',False):P*=.9
        if d.use_nodes and d.node_tree:
            for x in d.node_tree.nodes:
                if x.type=='EMISSION' and not x.inputs['Strength'].is_linked:P*=x.inputs['Strength'].default_value
        p=M.translation;v=p-pt;r=max(v.length,.01);ax=-(M.to_3x3()@Vector((0,0,1))).normalized()
        if P<=0:continue
        if d.type=='SUN':e=P;v=-ax;r=500
        elif d.type=='AREA':
            c=max(0,ax.dot(-v/r));A=d.size*(d.size_y if d.shape in('RECTANGLE','ELLIPSE') else d.size);e=P*c/(math.pi*max(r*r,A/math.pi))
            if not getattr(d,'normalize',True):e*=A
        else:
            e=P/(4*math.pi*max(r*r,1e-4))
            if d.type=='SPOT':
                a=math.acos(max(-1,min(1,ax.dot(-v/r))));h=d.spot_size/2
                if a>h:e=0
                else:e*=min(1,(1-a/h)/max(.02,d.spot_blend*.5))
        if e>0:L.append((e,n,v,r))
    for i,s in F.emit:
        c=Vector((F.lo[i]+F.hi[i])/2);v=c-pt;r=max(v.length,.02);x,y,z=F.hi[i]-F.lo[i];A=(x*y+y*z+x*z)*.45
        L.append((s*A/(r*r+A),'自发光 '+F.G[i].name,v,r))
    L.sort(key=lambda x:-x[0]);top=L[0][0] if L else 0
    for k,(e,n,v,r) in enumerate(L[:260]):
        if e<top*1e-4:break
        if k<60:

            dist=r-(.03 if not n.startswith('自发光') else .06)
            if not clear(v,max(.02,dist)):continue
        add(n,e,v)
    w=S.world
    if w:
        s=WORLD();
        if s>0:
            rg=np.random.default_rng(3);k=0;vv=Vector()
            for _ in range(28):
                d=rg.normal(size=3);d[2]=abs(d[2]);d=Vector(d).normalized()
                if cast(F,pt+d*.012,d,300,light=True) is None:k+=1;vv+=d
            if k:add('天光',s*2*math.pi*k/28*.5,vv)
    return out,dirs
_W=[None]
def WORLD():
    if _W[0] is None:
        s=0
        nt=S.world.node_tree
        if nt:
            for n in nt.nodes:
                if n.type=='BACKGROUND' and any(o.is_linked for o in n.outputs):
                    c=n.inputs['Color'];a=lum(c.default_value)
                    if c.is_linked:
                        a=.5
                        for x in nt.nodes:
                            if x.type=='TEX_ENVIRONMENT' and x.image:
                                im=x.image;w,h=im.size
                                if 0<w*h<=9e6:
                                    b=np.empty(w*h*im.channels,np.float32);im.pixels.foreach_get(b);b=b.reshape(h,w,-1)[::4,::4,:3];y=(np.arange(b.shape[0])+.5)/b.shape[0]*math.pi;W=np.sin(y)[:,None];l=np.minimum(b@np.array([.2126,.7152,.0722]),50);a=float((l*W).sum()/(W.sum()*b.shape[1]))
                                    if len([1]) and im.packed_file:im.buffers_free()
                    st=n.inputs['Strength'];s=max(s,a*(1 if st.is_linked else st.default_value))
        _W[0]=s
    return _W[0]
print(f'【构图】抽 {len(FR)} 帧（走一帧 {tf/2:.1f}秒）　主体=对焦处打到的东西；占=占画面')
prev=None;KEYS=[];FARS=[];AIR=[];LOWS=[]
for f in FR:
    if time.time()-T0>LIMIT*.68:warn(f'时间到，只看了到 {prev} 帧');break
    F=grab(f);camnear(F);H=grid(F);prev=f
    tot=GW*GH;cnt=collections.Counter();dep={};low=collections.Counter();glass=collections.Counter()
    a,b=dof(F);z=F.focus;foc=collections.Counter();fh={};allz=[]
    def infocus(q):return z is not None and (abs(q-z)<max(.03*z,.004) or max(a,z*.8)<q<min(b,z*1.25))
    for r in range(GH):
        for c in range(GW):
            h=H[r][c]
            if not h:cnt['天/空']+=1;continue
            g=F.G[h[0]];n=base(g.name.split('›')[0]);cnt[n]+=1;dep[n]=min(dep.get(n,1e9),h[1]);allz.append(h[1])
            if r>=GH*.8:low[n]+=1
            if infocus(h[1]):
                wt=1/(.35+((c/GW-.5)*2)**2+((r/GH-.5)*2)**2);foc[n]+=wt
                if n not in fh or wt>fh[n][0]:fh[n]=(wt,h)
            if h[1]<1.5:
                k=g.name.split('›')[0];e=NEARV.setdefault(k,dict(d=9,n=0,area=0,f=f,lens=F.lens,hit=None));e['cur']=e.get('cur',0)+1
                if h[1]<e['d']:
                    u=uvd(g,h[4]);e.update(d=h[1],lens=F.lens,uv=u,mat=g.mat(h[4]),mats=g.mats,g=(g.name,g.tris),foc=infocus(h[1]))
    for r,c,i,q,*x in F.gl:
        if infocus(q) and .2<c/GW<.8 and .1<r/GH<.9:
            n=base(F.G[i].name);foc[n]+=.6
            if n not in fh or fh[n][0]<.5:fh[n]=(.5,(i,q,x[0],x[1],x[2]))
        glass[base(F.G[i].name)]+=1
    for k,e in NEARV.items():
        if e.get('cur'):
            if e['cur']>e['area']:e['area']=e['cur'];e['f']=f
            e['cur']=0
    air=not foc and z is not None
    if foc:sub=foc.most_common(1)[0][0];h=fh[sub][1]
    else:
        m=[(abs(c/GW-.5)+abs(r/GH-.5),H[r][c]) for r in range(GH) for c in range(GW) if H[r][c]]
        h=min(m,key=lambda x:x[0])[1] if m else None;sub=base(F.G[h[0]].name.split('›')[0]) if h else '空的'
    d=h[1] if h else 1e9;sh=cnt[sub]/tot if cnt[sub] else glass[sub]/tot
    if air:AIR.append((f,z,min(allz,key=lambda q:abs(q-z)) if allz else None))
    walls=sum(v for k,v in cnt.items() if k=='天/空' or WALL.search(k))/tot
    if d>30 or walls>.93:FARS.append((f,sub,d,walls))
    li,di=lights(F,h[2]+h[3]*.004*(1 if h[3].dot(F.C.translation-h[2])>0 else -1),F) if h else ({},{})
    s=sum(li.values()) or 1;top=sorted(li.items(),key=lambda x:-x[1])[:3];kt=''
    if top:
        v=di[top[0][0]][1].normalized();toc=(F.C.translation-h[2]).normalized();an=math.degrees(v.angle(toc));side='前' if an<45 else '侧' if an<110 else '后';loc=F.C.to_3x3().inverted()@v
        KEYS.append((f,top[0][0],top[0][1]/s,side,an,top[1][1]/top[0][1] if len(top)>1 else 0,top[1][0] if len(top)>1 else '',s));kt=f'　主光 {top[0][0]} {top[0][1]/s:.0%} 从{side}{"左" if loc.x<0 else "右"}({an:.0f}度)'+(f'　第二 {top[1][0]} {top[1][1]/s:.0%}' if len(top)>1 else '')
    print(f'  {f:>3}　主体 {sub} {cm(d)} 占{sh:.0%}{"（没对准，焦在"+cm(z)+"）" if air else ""}{kt}')
    print('　　　 '+' '.join(f'{k}{v/tot:.0%}' +(f'@{dep[k]:.1f}' if k in dep else '') for k,v in cnt.most_common(10))+'　｜下方20%：'+' '.join(f'{k}{v/(tot*.2):.0%}' for k,v in low.most_common(3)))
    if sub in low and low[sub]>.5*cnt[sub] and cnt[sub]>8:LOWS.append((f,sub))
    RES.append((f,sub,d,sh))

    c=collections.Counter(h[0] for r in H for h in r if h);can=[]
    for i,k in c.most_common():
        g=F.G[i]
        if g.name in DONE or g.diag>3.5 or SKIPF.search(g.name) or (g.inst and g.bvh is not None):continue
        zz=min(h[1] for r in H for h in r if h and h[0]==i)
        if zz<2 or (anim(g.root) and zz<8):can.append(i)
    F.cand=can[:14];t=time.time();solids(F);del F
print(f'  （用了 {time.time()-T0:.0f}秒）')

extra=[f for f in range(1,N+1,max(6,N//60)) if f not in FR]
CROSS=[]
for f in extra:
    if time.time()-T0>LIMIT*.8 or tf>2.5:break
    F=grab(f);camnear(F)
    q=min(N,f+max(6,N//60));a=Vector(CP[f-1]);b=Vector(CP[q-1]);v=b-a
    if v.length>.01:
        h=cast(F,a,v.normalized(),v.length)
        if h and not anim(F.G[h[4]].root):CROSS.append((f,F.G[h[4]].name))
nc=collections.defaultdict(list)
for f,d,n in near_cam:nc[n].append((d,f))
if nc:
    for n,x in sorted(nc.items(),key=lambda x:min(x[1]))[:5]:(bad if min(x)[0]<.02 else warn)(f'镜头离「{n}」只有 {min(x)[0]*100:.1f}厘米（{rtxt([[f,f] for _,f in sorted(x,key=lambda y:y[1])])}帧）')
else:good('镜头没有贴到东西（抽查）')
if inside:
    c=collections.defaultdict(list)
    for f,n in inside:c[n].append(f)
    for n,x in list(c.items())[:4]:bad(f'镜头钻进「{n}」里：{rtxt([[f,f] for f in x])}帧')
if CROSS:bad('镜头穿过东西：'+'、'.join(f'{f}帧穿「{n}」' for f,n in CROSS[:5]))
if AIR:(bad if len(AIR)>=max(2,.2*len(RES)) else warn)('焦点上没有东西：'+'、'.join(f'{f}帧焦在{cm(z)}，最近的东西在{cm(q) if q else "?"}' for f,z,q in AIR[:5]))
elif RES:good('每个抽查帧焦点上都有东西')
if FARS:(bad if len(FARS)>1 else warn)('空镜头：'+'、'.join(f'{f}帧（{s}，{cm(d) if d<1e8 else "天"}，墙地天{w:.0%}）' for f,s,d,w in FARS[:5]))
if LOWS:warn('主体压在字幕区（下方20%）：'+'、'.join(f'{f}帧{s}' for f,s in LOWS[:6]))

print('【近景】1.5米内看得见的（最近距离、最大占画面、三角面、贴图每厘米像素/1080p 要多少）')
S.frame_set(FR[0]);rows=[]
for k,e in NEARV.items():
    share=e['area']/(GW*GH);o=D.objects.get(k)
    if share<.004 or o is None:continue
    need=e['lens']/CAM.data.sensor_width*RX/(e['d']*100);u,edge,sc=e.get('uv') or (None,None,1);mi=[matinfo(m) for m in e['mats']] or [matinfo(None)];hm=matinfo(e.get('mat'));tris=e['g'][1]
    bev=any(m.type=='BEVEL' and m.show_render for m in o.modifiers);dis=any(m.type=='DISPLACE' and m.show_render for m in o.modifiers) or any(x['disp'] for x in mi);px=[]
    for im,kind,s in hm['imgs']:
        r=(max(im.size[0],1)*max(im.size[1],1))**.5
        if kind=='UV' and u:px.append(r*u*s/100)
        elif kind=='OBJ':px.append(r*s/max(sc,1e-6)/100)
        elif kind=='WORLD':px.append(r*s/100)
        elif kind=='GEN':px.append(r*s/(max(o.dimensions)*100+1e-6))
    have=max(px) if px else None;dm=sorted(o.dimensions);flat=dm[0]<.012*max(dm[2],1e-6) or dm[0]<.003
    crude=tris<300 and not flat and not bev;facet=(edge or 0)*100*need
    tag=[]
    if crude:tag.append('粗')
    if not hm['imgs']:tag.append('没贴图'+('(程序纹理)' if hm['proc'] else ''))
    elif have and have<need*.5:tag.append('贴图糊')
    if tris<3000 and not (bev or hm['bevel']):tag.append('没倒角')
    if not hm['normal'] and not dis:tag.append('没法线')
    rows.append((share,k,e,tris,have,need,tag,crude,flat,hm,facet))
rows.sort(key=lambda x:-x[0]);seen=set();shown=0;nb=collections.defaultdict(list)
for share,k,e,tris,have,need,tag,crude,flat,hm,facet in rows:
    b=(base(k),tuple(tag))
    if b not in seen and (shown<18 or ALL):
        seen.add(b);shown+=1;print(f'  {k}　{cm(e["d"])} {share:.0%} 第{e["f"]}帧　{tris}面　{f"{have:.0f}" if have else "–"}/{need:.0f}　{" ".join(tag) or "行"}')
    if SKIPF.search(k) and not crude:continue
    if crude and share>=.02 and not (hm['imgs'] and hm['normal']):nb['粗模型（面太少、没倒角、没贴图）'].append((k,e,share))
    elif crude and share>=.02:nb['~面数少'].append((k,e,share))
    if have and have<need*.25 and share>=.03 and e['foc']:nb['贴图太糊（不到该有的四分之一）'].append((k,e,share))
    elif have and have<need*.5 and share>=.02:nb['~贴图不够细'].append((k,e,share))
    if not hm['imgs'] and not hm['proc'] and share>=.03 and hm['emit']<.2 and not hm['see']:nb['纯色材质，没贴图也没纹理'].append((k,e,share))
for t,x in nb.items():
    u={}
    for k,e,s in x:u.setdefault(base(k),(k,e,s))
    (warn if t[0]=='~' else bad)(t.lstrip('~')+'：'+'、'.join(f'「{k}」{cm(e["d"])} 占{s:.0%} 第{e["f"]}帧' for k,e,s in list(u.values())[:8])+(f' 等{len(u)}件' if len(u)>8 else ''))
if rows and not any(t[0]!='~' for t in nb):good('近景没有粗模型和纯色块')
if not rows:print('  （没有）')

fl={}
for f,n,h,k,mv in FLOAT:fl.setdefault(base(n),(f,n,h,k,mv))
print(f'【悬空和穿插】查了 {len(DONE)} 件')
for f,n,h,k,mv in fl.values():
    if h is not None and h<.01:continue
    if mv:warn(f'棺材（和它身上的「{n}」等{k}件）第{f}帧离地 {cm(h) if h else "?"}：有人抬或吊着的才对，别让观众看见下面的空档');continue
    s=f'「{n}」第{f}帧悬空，下面{cm(h) if h is not None else "20米内"}没东西'+(f'（连着{k-1}件一起悬着）' if k>1 else '');(bad if h is None or h>.02 else warn)(s)
pn={}
for f,n,m,d,q,mv in sorted(PEN,key=lambda x:-x[3]):pn.setdefault(tuple(sorted((base(n),base(m)))),(f,n,m,d,q,mv))
for i,(f,n,m,d,q,mv) in enumerate(pn.values()):
    s=f'「{n}」插进「{m}」{d*100:.1f}厘米（{q:.0%}的点，第{f}帧）'
    if d>.03 and q>.08 and i<8:bad(s)
    elif i<12:warn(s)
if not fl and not pn and DONE:good('没有悬空、没有穿插')

print('【灯】')
if KEYS:
    c=collections.Counter(k[1] for k in KEYS);
    for n,k in c.most_common(4):
        x=[y for y in KEYS if y[1]==n];print(f'  {n}：{k}/{len(KEYS)}帧是主光，占 {np.mean([y[2] for y in x]):.0%}，方向 '+' '.join(f'{a}{b}' for a,b in collections.Counter(y[3] for y in x).items())+f'，第二名是它的 {np.mean([y[5] for y in x]):.0%}')
    fr=[k for k in KEYS if k[3]=='前' and k[2]>.4];fl_=[k for k in KEYS if k[5]>.6]
    if len(fr)>.4*len(KEYS):bad('主光从镜头方向来（平光）：'+'、'.join(f'{k[0]}帧{k[1]}' for k in fr[:8]))
    elif fr:warn('主光从镜头方向来：'+'、'.join(f'{k[0]}帧{k[1]}' for k in fr[:6]))
    else:good('主光都从侧面或背后来')
    if len(fl_)>.4*len(KEYS):bad('分不出主光（第二名超过主光的六成）：'+'、'.join(f'{k[0]}帧{k[1]}对{k[6]}' for k in fl_[:8]))
    elif fl_:warn('分不出主光：'+'、'.join(f'{k[0]}帧{k[1]}对{k[6]}' for k in fl_[:6]))
else:bad('对焦点上一盏灯都照不到')

print('【字幕】');Q=[];tx=sys.modules.get('text3d')
if tx and getattr(tx,'CUES',None):Q=[dict(c) for c in tx.CUES]
else:
    p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'subs',TK+'.json')
    if os.path.exists(p):
        j=json.load(open(p));j=j.get('cues',j) if isinstance(j,dict) else j
        for c in j:c=dict(c);c['f0']=round(c.get('t0',0)*30)+1;c['f1']=round(c.get('t1',0)*30)+1;Q.append(c)
Q=[c for c in Q if c.get('f1') is not None];Q.sort(key=lambda c:c['f0']);ok=True;last=None
for c in Q:
    s=str(c.get('zh') or (c.get('name','')+c.get('role','')));n=len(re.findall(r'[\u3400-\u9fff]',s))+len(re.findall(r'[A-Za-z0-9]+',s));need=n/6+.6;have=(c['f1']-c['f0'])/S.render.fps
    print(f'  {c["f0"]}–{c["f1"]}　{have:.1f}秒/要{need:.1f}　{s}')
    if have<need-.05:ok=False;bad(f'字幕太短：{c["f0"]}帧「{s}」{have:.1f}秒，要 {need:.1f}秒（{math.ceil(need*30)}帧）')
    e=c.get('en') or ''
    if len(e)/have>20:warn(f'英文读不完：{c["f0"]}帧「{e}」每秒 {len(e)/have:.0f} 个字母')
    if c['f1']>N:ok=False;bad(f'字幕超出片尾：{c["f0"]}–{c["f1"]}，全长 {N}')
    if last and c['f0']<last['f1'] and c.get('k')!='note' and last.get('k')!='note':ok=False;bad(f'字幕重叠：{last["f0"]}–{last["f1"]} 和 {c["f0"]}–{c["f1"]}')
    last=c
if not Q:print('  （这一镜没有登记字幕）')
elif ok:good(f'{len(Q)} 条字幕时长都够、不重叠')

dg=bpy.context.evaluated_depsgraph_get();uq={};tot=0;MA=set()
for i in dg.object_instances:
    o=i.object
    if o.type!='MESH' or not o.data:continue
    x=0
    if not i.is_instance:
        for m in o.original.modifiers:
            if m.type in('SUBSURF','MULTIRES') and m.show_render:x+=m.render_levels-(m.levels if m.show_viewport else 0)
    t=max(0,len(o.data.loops)-2*len(o.data.polygons))*4**max(0,x);tot+=t;uq[(o.data.name,t)]=t
    for s in o.material_slots:
        if s.material:MA.add(s.material.name)
ims={im.name:im for m in MA for im,*_ in matinfo(D.materials.get(m))['imgs']}
if S.world and S.world.node_tree:
    for n in nodes_of(S.world.node_tree):
        if n.type=='TEX_ENVIRONMENT' and n.image:ims[n.image.name]=n.image
B=lambda im:im.size[0]*im.size[1]*4*(2 if im.is_float else 1);tb=sum(map(B,ims.values()))/2**30;ut=sum(uq.values());gb=ut*170/2**30
print(f'【显存】三角面 {ut/1e6:.1f}百万（不重复）/ {tot/1e6:.1f}百万（算实例）　贴图 {len(ims)}张 {tb:.1f}GB　估计共 {tb+gb+.8:.1f}GB　最大的：'+'、'.join(f'{k}{B(v)/2**20:.0f}MB' for k,v in sorted(ims.items(),key=lambda x:-B(x[1]))[:3])+'；'+'、'.join(f'{k[0]}{v/1e6:.1f}百万面' for k,v in sorted(uq.items(),key=lambda x:-x[1])[:3]))
(bad if tb+gb>15 else warn if tb+gb>7.5 else good)(f'显存估计 {tb+gb+.8:.1f}GB')

try:
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import checks
    for o in S.objects:o.hide_viewport=o.hide_render
    for s in checks.scene(J)[:6]:(warn if s.startswith(('像是人体','场景 frame_end')) else bad)(s)
except Exception as e:warn(f'checks.py 没跑成：{e}')
print(f'\n───── 汇总 {TK}　坏 {len(BAD)}　注意 {len(WARN)}　好 {len(GOOD)}　用时 {time.time()-T0:.0f}秒 ─────')
for t,x in(('坏',BAD),('注意',WARN),('好',GOOD)):
    for s in x if ALL or t!='注意' else x[:14]:print(f'{t}　{s}')
print('═══════ 完 ═══════')
