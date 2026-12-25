"""render script"""
import bpy,sys,os,time,runpy,re,json,math,collections
import numpy as np
from mathutils import Vector as V,Matrix,Quaternion,Euler
from mathutils.bvhtree import BVHTree
T00=time.process_time();AR=sys.argv[sys.argv.index('--')+1:];TK=AR[0];OP=dict(a.split('=',1) for a in AR[1:] if '=' in a)
CL=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));CHK=os.environ.get('CHK','/tmp/claude-0/s/061104354471/scratchpad/chk');os.makedirs(CHK,exist_ok=True)
STEP=int(OP.get('步',30));LIM=float(OP.get('限',170));MORE=OP.get('详')=='1'
S=bpy.context.scene;D=bpy.data
OUT=[]
def say(lv,k,s):OUT.append((lv,k,s))
bad=lambda k,s:say('坏',k,s);warn=lambda k,s:say('注意',k,s);good=lambda k,s:say('好',k,s);info=lambda k,s:say('数',k,s)
TM={};_t=[time.process_time()]
def lap(k):n=time.process_time();TM[k]=TM.get(k,0)+n-_t[0];_t[0]=n
FN=lambda L:','.join(map(str,L))
def runs(F,gap):
    """render script"""
    r=[]
    for f in sorted(F):
        if r and f-r[-1][1]<=gap:r[-1][1]=f
        else:r.append([f,f])
    return ','.join(str(a) if a==b else f'{a}-{b}' for a,b in r)

def setting():
    R=S.render;C=getattr(S,'cycles',None)
    d={'宽':R.resolution_x,'高':R.resolution_y,'百分比':R.resolution_percentage,'引擎':R.engine}
    if C:d.update({'采样':C.samples,'自适应':C.use_adaptive_sampling,'降噪':C.use_denoising})
    return d
SET0=setting();TAKE=f'{CL}/takes/{TK}/take.py';READ=set();_on=[True]
def hook(ev,a):
    if _on[0] and ev=='open' and isinstance(a[0],(str,bytes)):
        p=os.fsdecode(a[0]);m=a[1] or '';READ.add((os.path.abspath(p),'写' if any(c in str(m) for c in 'wax+') else '读'))
sys.addaudithook(hook)
try:runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hero_local.py'));runpy.run_path(TAKE,run_name='__main__')
except BaseException as e:
    import traceback
    l=[x for x in traceback.extract_tb(e.__traceback__) if x.filename.startswith(CL) and 'check09' not in x.filename];w=l[-1] if l else None;t=f'{TK} 检查：坏 1\n坏\n  [跑不起来] {type(e).__name__}：{e}'+(f'（{w.filename[len(CL)+1:]} 第 {w.lineno} 行：{(w.line or "")[:120]}）' if w else '')+'\n'
    open(f'{CHK}/{TK}.txt','w',encoding='utf-8').write(t);print('\n========\n'+t,flush=True);sys.stdout.flush();os._exit(1)
_on[0]=False;BUILD=time.process_time()-T00;_t[0]=time.process_time()
N=S.frame_end;META=json.load(open(f'{CL}/takes/{TK}/take.json',encoding='utf-8'));R=S.render
src=open(TAKE,encoding='utf-8').read()
k='帧'
if S.frame_start!=1 or N!=META['frames']:bad(k,f'帧 {S.frame_start}-{N}，take.json 写的是 {META["frames"]}')
if META['set']!=os.path.basename(D.filepath):bad(k,f'打开的是 {os.path.basename(D.filepath)}，take.json 写的是 {META["set"]}')
fps=R.fps/R.fps_base
if abs(fps-30)>1e-3:bad(k,f'帧率 {fps}')
if not R.use_motion_blur:bad(k,'没开运动模糊')
elif not .3<=R.motion_blur_shutter<=.7:warn(k,f'快门 {R.motion_blur_shutter:.2f}，正常 0.5')
SET1=setting();ch=[f'{a} {SET0[a]}→{SET1[a]}' for a in SET1 if SET0.get(a)!=SET1[a]]
if ch:bad(k,'take.py 改了出图设置：'+'，'.join(ch))
if not any(l==k for _,l,_ in OUT):good(k,f'{N} 帧 30 帧/秒 快门 {R.motion_blur_shutter:.2f}，没改分辨率和采样')
k='文件';OKP=[CL+'/',os.path.dirname(bpy.app.binary_path)+'/','/usr/','/etc/','/proc/','/sys/','/dev/','/root/.config/blender',sys.prefix,os.path.dirname(os.__file__),bpy.utils.resource_path('LOCAL') or CL,bpy.utils.resource_path('SYSTEM') or CL]
out=[(p,m) for p,m in READ if not any(p.startswith(q) for q in OKP)]
wr=[p for p,m in READ if m=='写' and p.startswith(CL) and '__pycache__' not in p]
for p,m in out:bad(k,f'运行时{m}了 cluster/ 以外的文件 {p}')
for p in wr:warn(k,f'运行时写了 {p[len(CL)+1:]}')
IMG=[]
for i in D.images:
    if i.source not in('FILE','SEQUENCE','MOVIE','TILED') or not i.users:continue
    p=os.path.abspath(bpy.path.abspath(i.filepath,library=i.library)) if i.filepath else '';IMG.append(i)
    if i.packed_file or len(i.packed_files):continue
    if '<UDIM>' in p:continue
    if not p or not os.path.exists(p):bad(k,f'缺贴图 {i.name}（{p or "没有路径"}）')
    elif not p.startswith(CL+'/'):bad(k,f'贴图在 cluster/ 以外 {p}')
    elif i.size[0]==0:bad(k,f'贴图打不开 {p[len(CL)+1:]}')
for kind,L in(('链接库',D.libraries),('字体',D.fonts),('声音',D.sounds),('缓存',D.cache_files)):
    for i in L:
        if not i.filepath or i.filepath.startswith('<') or getattr(i,'packed_file',None) or not i.users:continue
        p=os.path.abspath(bpy.path.abspath(i.filepath))
        if not p.startswith(CL+'/'):bad(k,f'{kind}在 cluster/ 以外 {p}')
        elif not os.path.exists(p):bad(k,f'缺{kind} {p}')
if re.search(r'''['"](/tmp/|/home/)''',src):bad(k,'take.py 里写死了本机路径')
if not any(l==k for _,l,_ in OUT):good(k,f'只读 cluster/ 下的文件，{len(IMG)} 张贴图都在')
lap('文件')

FLOATY=re.compile(r'雪|snow|灰|尘|渣|屑|晕|尾气|白气|雾|haze|哈气|雨|flake|dust|倒影|光里|火星|脉冲|LOOK_',re.I)
def walk(nt,seen=None):
    seen=set() if seen is None else seen
    if not nt or nt in seen:return
    seen.add(nt)
    for n in nt.nodes:
        yield n,nt
        if n.type=='GROUP':yield from walk(n.node_tree,seen)
_MI={}
def minfo(m):
    """render script"""
    if m is None:return dict(透=False,发=0.,图=[],色=.4,程=False)
    if m.name_full in _MI:return _MI[m.name_full]
    r=dict(透=False,发=0.,图=[],色=.4,程=False);sh=set();pr=[]
    lum=lambda c:.2126*c[0]+.7152*c[1]+.0722*c[2]
    for n,nt in walk(m.node_tree):
        sh.add(n.type)
        if n.type=='TEX_IMAGE' and n.image:r['图'].append((n.image,n))
        if n.type in('TEX_NOISE','TEX_VORONOI','TEX_WAVE','TEX_MAGIC'):r['程']=True
        if n.type=='BSDF_PRINCIPLED':pr.append(n)
        if n.type=='EMISSION':
            s,c=n.inputs['Strength'],n.inputs['Color'];r['发']=None if s.is_linked else max(r['发'] or 0,s.default_value*(.5 if c.is_linked else lum(c.default_value)))
    solid=sh&{'BSDF_PRINCIPLED','BSDF_DIFFUSE','BSDF_GLOSSY','EMISSION','BSDF_TRANSLUCENT','SUBSURFACE_SCATTERING','BSDF_ANISOTROPIC','BSDF_METALLIC','BSDF_SHEEN'}
    if sh&{'BSDF_TRANSPARENT','BSDF_GLASS','BSDF_REFRACTION'} or (m.node_tree and not solid):r['透']=True
    for p in pr:
        I=p.inputs;t=I['Transmission Weight'];a=I['Alpha']
        if (not t.is_linked and t.default_value>.5) or a.is_linked or a.default_value<.95:r['透']=True
        if t.is_linked:r['透']=True
        b=I['Base Color'];r['色']=lum(b.default_value) if not b.is_linked else .35
        s,c=I['Emission Strength'],I['Emission Color']
        if s.is_linked:r['发']=None
        elif s.default_value>0:
            e=s.default_value*(.4 if c.is_linked else lum(c.default_value));r['发']=max(r['发'] or 0,e) if r['发'] is not None else None
    _MI[m.name_full]=r;return r
def mats(o):return [s.material for s in o.material_slots if s.material] or [None]
def chain(o):
    while o:yield o;o=o.parent
def colhide():
    """render script"""
    h=set()
    def rec(lc,off):
        off=off or lc.exclude or lc.collection.hide_render
        for o in lc.collection.objects:
            if off:h.add(o.name)
            else:vis.add(o.name)
        for c in lc.children:rec(c,off)
    vis=set();rec(bpy.context.view_layer.layer_collection,False);return h-vis
CH=colhide()
_G={}
class Geo:
    """render script"""
    def __init__(s,o,oe):
        s.o=o;s.oe=oe;s.tree=None;s.nv=0;s.np=0;s.me=None
        me=oe.data if oe.type=='MESH' else None
        if me is None:
            try:
                m=oe.to_mesh();n=len(m.vertices);co=np.empty(n*3,'f');m.vertices.foreach_get('co',co);s.co=co.reshape(-1,3);P=[tuple(p.vertices) for p in m.polygons];s.np=len(P);s.nv=n
                if P:s.tree=BVHTree.FromPolygons([tuple(c) for c in s.co],P)
                oe.to_mesh_clear()
            except RuntimeError:s.co=np.zeros((0,3),'f')
        else:
            s.me=me;s.nv=len(me.vertices);s.np=len(me.polygons);s.co=None
        s.pts=None
    def verts(s,n=240):
        """render script"""
        if s.pts is not None:return s.pts
        if s.co is None:
            co=np.empty(s.nv*3,'f');s.me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        else:co=s.co
        if len(co)>n:
            i=np.linspace(0,len(co)-1,n).astype(int);M3=np.array(s.o.matrix_world.to_3x3());z=co@M3[2];low=np.argpartition(z,60)[:60];ex=[f(co[:,a]) for a in range(3) for f in(np.argmin,np.argmax)];co=co[np.unique(np.concatenate([i,low,ex]))]
        s.pts=co.astype('d');return s.pts
    def ray(s,p,d,far):
        if s.tree:
            h=s.tree.ray_cast(p,d,far);return (h[0],h[1],h[2]) if h[0] is not None else None
        ok,l,n,i=s.oe.ray_cast(p,d,distance=far);return (l,n,i) if ok else None
    def near(s,p,far):
        if s.tree:
            h=s.tree.find_nearest(p,far);return (h[0],h[1]) if h[0] is not None else None
        ok,l,n,i=s.oe.closest_point_on_mesh(p,distance=far);return (l,n) if ok else None
class Snap:
    """render script"""
    def __init__(s,f):
        S.frame_set(f)
        for m in D.materials:
            if m.node_tree and (m.node_tree.animation_data or m.animation_data):_MI.pop(m.name_full,None)
        s.f=f;dg=bpy.context.evaluated_depsgraph_get();s.dg=dg;names=[];ob=[];M=[];BB=[];own=[];s.cnt=collections.Counter()
        dead={}
        def off(o):
            if o.name not in dead:dead[o.name]=o.hide_render or o.name in CH or not o.visible_camera
            return dead[o.name]
        skip=set()
        for i in dg.object_instances:
            o=i.object
            if o.type not in('MESH','CURVE','FONT','SURFACE','META'):continue
            oo=o.original;par=i.parent.original if i.is_instance and i.parent else None
            if par is not None:
                s.cnt[par.name]+=1
                if s.cnt[par.name]>6000 or par.name in skip or FLOATY.search(par.name) and s.cnt[par.name]>400:continue
                if par.hide_render or par.name in CH:skip.add(par.name);continue
            elif off(oo):continue
            if i.is_instance and oo.name not in D.objects:continue
            m=i.matrix_world.copy()
            if abs(m.determinant())<1e-15:continue
            bb=o.bound_box;a=np.array([tuple(c) for c in bb]);names.append(oo.name);own.append(par.name if par else '');M.append(np.array(m));BB.append(a)
        s.names=names;s.own=own;s.M=np.array(M);BB=np.array(BB);s.dim=BB[:,6]-BB[:,0]
        W=np.einsum('nij,nkj->nki',s.M[:,:3,:3],BB)+s.M[:,None,:3,3];s.lo=W.min(1);s.hi=W.max(1);s.inv=np.linalg.inv(s.M)
        s.geo=[None]*len(names);s.pas=np.array([ispass(n) for n in names]);s.size=(s.hi-s.lo).max(1);s.idx={n:i for i,n in reversed(list(enumerate(names)))}
    def g(s,i):
        if s.geo[i] is None:
            n=s.names[i];o=D.objects[n];oe=o.evaluated_get(s.dg);c=_G.get(n);k=(oe.data.as_pointer(),)
            if c is None or c[0]!=k:c=(k,Geo(o,oe));_G[n]=c
            c[1].oe=oe
            if c[1].me is not None:c[1].me=oe.data
            s.geo[i]=c[1]
        return s.geo[i]
    def cast(s,O_,D_,far=1e5,mask=None,anyhit=False):
        """render script"""
        O_=np.asarray(O_,'d').reshape(-1,3);D_=np.asarray(D_,'d').reshape(-1,3);n=len(D_)
        if len(O_)==1:O_=np.repeat(O_,n,0)
        far=np.broadcast_to(np.asarray(far,'d'),(n,)).copy();use=np.flatnonzero(~s.pas if mask is None else mask);I=np.full(n,-1);T=far.copy();NO=np.zeros((n,3));F=np.full(n,-1)
        lo,hi=s.lo[use]-1e-5,s.hi[use]+1e-5
        for a in range(0,n,256):
            o=O_[a:a+256,None];d=D_[a:a+256,None];d=np.where(np.abs(d)<1e-12,1e-12,d);t1=(lo-o)/d;t2=(hi-o)/d;t0=np.minimum(t1,t2).max(2);te=np.maximum(t1,t2).min(2);ok=(te>=np.maximum(t0,0))&(t0<far[a:a+256,None])
            for r in range(len(o)):
                c=np.flatnonzero(ok[r]);c=c[np.argsort(t0[r,c])];q=a+r
                for j in c:
                    if t0[r,j]>=T[q]:break
                    i=use[j];m=s.inv[i];p=m[:3,:3]@O_[q]+m[:3,3];v=m[:3,:3]@D_[q];l=math.sqrt(v@v)
                    h=s.g(i).ray(p,v/l,T[q]*l)
                    if h:
                        t=float(np.linalg.norm(np.array(h[0])-p))/l
                        if t<T[q]:
                            T[q]=t;I[q]=i;F[q]=h[2];nn=m[:3,:3].T@np.array(h[1]);NO[q]=nn/(np.linalg.norm(nn)+1e-12)
                            if anyhit:break
        return I,T,NO,F
    def closest(s,p,i,far):
        """render script"""
        m=s.inv[i];q=m[:3,:3]@p+m[:3,3];sc=np.linalg.norm(m[:3,:3],axis=0).max();h=s.g(i).near(q,far*sc*1.01)
        if not h:return None
        w=s.M[i][:3,:3]@np.array(h[0])+s.M[i][:3,3];return float(np.linalg.norm(w-p)),float((q-np.array(h[0]))@np.array(h[1]))<0
_P={}
def ispass(n):
    if n not in _P:
        o=D.objects[n];L=[minfo(m) for m in mats(o)];_P[n]=bool(all(x['透'] for x in L) or n.startswith('LOOK_') or (FLOATY.search(n) and o.type=='MESH' and not re.search(r'堆|街|壳|顶雪|屋顶|积雪',n)))
    return _P[n]

SJ=f'{CHK}/subjects.json';SUB=json.load(open(SJ,encoding='utf-8')).get(TK,[]) if os.path.exists(SJ) else []
for s_ in SUB:
    q=re.compile(s_['物']);s_['set']={o.name for o in S.objects if o.type in('MESH','CURVE','FONT') and any(q.search(a.name) for a in chain(o))}
    if not s_['set']:warn('主体',f'找不到“{s_["名"]}”（/{s_["物"]}/），没查；换了道具就把新名字写进 {SJ}')
SUB=[s_ for s_ in SUB if s_['set']]

CAM=S.camera;cd=CAM.data;ASP=R.resolution_y/R.resolution_x;PX=1920
def curves(idb):
    a=idb.animation_data and idb.animation_data.action;r={}
    if a:
        L=list(a.fcurves) if hasattr(a,'fcurves') else [fc for l in a.layers for st in l.strips for b in st.channelbags for fc in b.fcurves]
        for fc in L:r[(fc.data_path,fc.array_index)]=fc
    return r
simple=not CAM.parent and not CAM.constraints and not cd.dof.focus_object and not(CAM.animation_data and (CAM.animation_data.drivers or CAM.animation_data.nla_tracks));CA,CB=curves(CAM),curves(cd)
def campose(f):
    """render script"""
    if not simple:
        S.frame_set(int(f));return np.array(CAM.matrix_world.translation),np.array(CAM.matrix_world.to_3x3().normalized()),cd.lens,cd.dof.aperture_fstop,(cd.dof.focus_distance if not cd.dof.focus_object else (cd.dof.focus_object.matrix_world.translation-CAM.matrix_world.translation).length)
    e=lambda c,p,i,v:c[(p,i)].evaluate(f) if (p,i) in c else v
    p=np.array([e(CA,'location',i,CAM.location[i]) for i in range(3)])
    if CAM.rotation_mode=='QUATERNION':q=Quaternion([e(CA,'rotation_quaternion',i,CAM.rotation_quaternion[i]) for i in range(4)]).normalized().to_matrix()
    else:q=Euler([e(CA,'rotation_euler',i,CAM.rotation_euler[i]) for i in range(3)],CAM.rotation_mode if CAM.rotation_mode!='AXIS_ANGLE' else 'XYZ').to_matrix()
    return p,np.array(q),e(CB,'lens',0,cd.lens),e(CB,'dof.aperture_fstop',0,cd.dof.aperture_fstop),e(CB,'dof.focus_distance',0,cd.dof.focus_distance)
FR=range(1,N+1) if simple else range(1,N+1,3);DF=1 if simple else 3
C=[campose(f) for f in FR];CP=np.array([c[0] for c in C]);CR=np.array([c[1] for c in C]);LEN=np.array([c[2] for c in C]);FS=np.array([c[3] for c in C]);FD=np.array([c[4] for c in C]);FRA=np.array(list(FR))
dt=DF/30;vel=np.diff(CP,axis=0)/dt;spd=np.linalg.norm(vel,axis=1);ang=np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n',CR[1:],CR[:-1])-1)/2,-1,1)))/dt
FPX=LEN/cd.sensor_width*PX;dv=np.diff(CR[:,:,2]*-1,axis=0);pan=np.linalg.norm(dv,axis=1)*FPX[1:]/DF
par=spd/30/np.maximum(FD[1:],.05)*FPX[1:]
zoom=np.abs(np.diff(np.log(LEN)))*PX/2/DF;flow=np.sqrt(pan**2+par**2+zoom**2)
sm_=lambda x,k=5:np.convolve(np.pad(x,(k//2,k//2),'edge'),np.ones(k)/k,'valid') if len(x)>k else x
k='镜头';acc=np.abs(np.diff(sm_(spd)))/dt;s5=sm_(flow,7);q=len(spd)-1
info(k,f'焦距 {LEN.min():.0f}-{LEN.max():.0f} 毫米，光圈 F{FS.min():.1f}-{FS.max():.1f}，焦点 {FD.min():.2f}-{FD.max():.2f} 米；速度最快 {spd.max():.2f} 米/秒（帧{FRA[spd.argmax()]}），加速度最大 {acc.max():.2f} 米/秒²（帧{FRA[acc.argmax()]}），转速最快 {ang.max():.0f}°/秒（帧{FRA[ang.argmax()]}）')

j=[]
for i in range(2,len(flow)-2):
    o=max(flow[i-2],flow[i-1],flow[i+1],flow[i+2])
    if flow[i]>6*DF and flow[i]>o*2.5:j.append(FRA[i+1])
if j:bad(k,f'帧 {runs(j,2)} 镜头跳了一下（那一帧比前后都快两倍半以上）')
fast=FRA[1:][sm_(pan)>55]
if len(fast):warn(k,f'帧 {runs(fast,4)} 转得太快，每帧甩过 {sm_(pan).max():.0f} 像素（1920 宽），会糊成一片；想要甩镜就不用管')

W=max(2,round(8/DF));st=[];ss=[]
for i in range(len(s5)-W):
    a,b=s5[i],s5[i+W]
    if a>7 and b<a*.12:st.append(FRA[i+W])
    if b>7 and a<b*.12:ss.append(FRA[i])
if st:bad(k,f'帧 {runs(st,8)} 急停，8 帧之内刹死，没有缓')
if ss:warn(k,f'帧 {runs(ss,8)} 急起，8 帧之内从不动到快')
fl=lambda a:float(np.median(flow[a]));f0,f1=fl(slice(0,6)),fl(slice(-6,None))
for nm,v in(('第一帧',f0),('最后一帧',f1)):
    if v<.08:warn(k,f'{nm}镜头是死的（画面每帧只动 {v:.2f} 像素），剪上去像定格')
if min(f0,f1)>=.08:good(k,f'头尾都在动（每帧 {f0:.1f}、{f1:.1f} 像素）')
if LEN.min()<35:
    w=FRA[LEN<35];(warn if len(w)>.15*len(FRA) else info)(k,f'帧 {runs(w,DF)} 焦距短于 35 毫米（最短 {LEN.min():.0f}），全片规定 40-100')
if not cd.dof.use_dof:bad(k,'没开景深')
lap('镜头')

GW,GH=48,27
def rays(c):
    p,Q,ln=c[:3];x=(np.arange(GW)+.5)/GW-.5;y=(np.arange(GH)+.5)/GH-.5;X,Y=np.meshgrid(x,y);sw=cd.sensor_width/ln
    d=np.stack([(X+cd.shift_x)*sw,(Y*ASP+cd.shift_y)*sw,-np.ones_like(X)],-1).reshape(-1,3);l=np.linalg.norm(d,axis=1);return (d/l[:,None])@Q.T,1/l
def proj(P,c):
    p,Q,ln=c[:3];q=(P-p)@Q;z=-q[:,2];z_=np.where(z<1e-4,1e-4,z);return np.stack([.5+q[:,0]/z_*ln/cd.sensor_width-cd.shift_x,.5+(q[:,1]/z_*ln/cd.sensor_width-cd.shift_y)/ASP,z],1)
def coc(z,c):
    """render script"""
    ln,N_,fd=c[2],c[3],c[4];f=ln/1000;return f*f/(max(.1,N_)*max(1e-3,fd-f))*np.abs(z-fd)/np.maximum(z,1e-3)*1000/cd.sensor_width*PX if cd.dof.use_dof else z*0
FS_=sorted({1,N,*range(1+STEP//2,N,STEP),*[max(1,min(N,round(sum(s_['帧'])/2))) for s_ in SUB]})
at=lambda f:C[min(range(len(FRA)),key=lambda i:abs(FRA[i]-f))]
try:
    from s09 import SUBS
    CUES=[(1+a*30,1+b*30,zh) for _,zh,_,a,b in SUBS.get(TK,[])]
except Exception:CUES=[]
seen=collections.defaultdict(lambda:dict(cov=0,f=0,z=1e9,fr=set(),tex=[],hit=None));SHOT={};sr=collections.defaultdict(list);nears={};foc=[];prev=None;DONE=[];LATE=False;infr=collections.defaultdict(lambda:[0,0])
FS_=[int(x) for x in OP['帧'].split(',')] if '帧' in OP else FS_
order=[FS_[0],FS_[-1]]+[f for i in(4,2,1) for f in FS_[1:-1][::i]];order=list(dict.fromkeys(order));T0=time.process_time()
def texdens(sn,i,face,z,c,cosv):
    """render script"""
    o=D.objects[sn.names[i]];g=sn.g(i)
    if g.me is None or face<0 or face>=len(g.me.polygons):return None
    po=g.me.polygons[face];ms=o.material_slots;m=ms[po.material_index].material if po.material_index<len(ms) else None;mi=minfo(m)
    if not mi['图']:return None
    im,nd=max(mi['图'],key=lambda t:t[0].size[0]*t[0].size[1]);w,h=im.size
    if w<2:return None
    sc=np.ones(3);kind='UV';uvn=None;s=nd.inputs['Vector']
    for _ in range(6):
        if not s.is_linked:break
        l=s.links[0];b=l.from_node
        if b.type=='MAPPING':
            if b.inputs['Scale'].is_linked:return None
            sc=sc*np.array(b.inputs['Scale'].default_value);s=b.inputs['Vector']
        elif b.type=='UVMAP':uvn=b.uv_map;break
        elif b.type=='TEX_COORD':kind=l.from_socket.identifier;break
        elif b.type=='REROUTE':s=b.inputs[0]
        else:return None
    A=sn.M[i][:3,:3];vs=[A@np.array(g.me.vertices[v].co) for v in po.vertices];wa=.5*np.linalg.norm(sum(np.cross(vs[a]-vs[0],vs[a+1]-vs[0]) for a in range(1,len(vs)-1)))
    if wa<1e-12:return None
    sx=max(1e-9,abs(np.sort(np.abs(sc))[1]));osc=abs(np.linalg.det(A))**(1/3)
    if kind=='UV':
        L=g.me.uv_layers
        if not len(L):return None
        u=(L.get(uvn) if uvn else None) or next((x for x in L if x.active_render),L[0]);U=[np.array(u.uv[a].vector) for a in po.loop_indices];ua=.5*abs(sum(np.cross(np.append(U[a]-U[0],0),np.append(U[a+1]-U[0],0))[2] for a in range(1,len(U)-1)))
        if ua<1e-14:return None
        d=math.sqrt(ua*w*h/wa)*sx
    elif kind=='Object':d=math.sqrt(w*h)*sx/osc
    elif kind=='Generated':d=math.sqrt(w*h)*sx/max(1e-6,osc*sn.dim[i].max())
    else:return None
    return d/(c[2]/cd.sensor_width*PX/z),im.name,w
for f in order:
    if time.process_time()-T0>LIM*.62 and len(DONE)>=4:LATE=True;break
    sn=Snap(f);c=campose(f);DONE.append(f);p=c[0];dirs,cz=rays(c);I,T,NO,FA=sn.cast(p,dirs);z=T*cz;hit=I>=0;SHOT[f]=dict(I=I,T=T,NO=NO,p=p,d=dirs,names=sn.names,FA=FA)

    for i in np.unique(I[hit]):
        q=I==i;n=sn.names[i];e=seen[n];cv=q.mean();e['fr'].add(f);e['z']=min(e['z'],z[q].min())
        if cv>e['cov']:e.update(cov=float(cv),f=f,own=sn.own[i],blur=float(np.median(coc(z[q],c))))
        r=np.flatnonzero(q);td=[texdens(sn,i,FA[a],z[a],c,0) for a in r[::max(1,len(r)//6)]];td=[x for x in td if x]
        if td and cv>.004:m=sorted(td)[len(td)//2];e['tex'].append((m[0],m[1],m[2],f,float(np.median(coc(z[q],c))),float(cv)))
    foc.append((f,float((coc(z[hit],c)<4).mean()) if hit.any() else 0.,float(hit.mean())))

    cur=list(zip(range(len(FRA)),FRA));last=DONE[:-1]
    cand=np.flatnonzero(~sn.pas&(sn.lo-.1<p).all(1)&(sn.hi+.1>p).all(1))
    for i in cand:
        h=sn.closest(p,i,.08)
        if h and h[0]<nears.get(sn.names[i],(9,))[0]:nears[sn.names[i]]=(h[0],f,h[1])

    if simple:
        w=(FRA>f-STEP/2)&(FRA<=f+STEP/2);PP=CP[w];FF=FRA[w]
        st_=[i for i in np.flatnonzero(~sn.pas&(sn.lo-.03<PP.max(0)).all(1)&(sn.hi+.03>PP.min(0)).all(1)) if not any(a.animation_data and a.animation_data.action for a in chain(D.objects[sn.names[i]]))]
        for i in st_:
            for pp,ff in zip(PP[::2],FF[::2]):
                if (sn.lo[i]-.03<pp).all() and (sn.hi[i]+.03>pp).all():
                    h=sn.closest(pp,i,.03)
                    if h and h[0]<nears.get(sn.names[i],(9,))[0]:nears[sn.names[i]]=(h[0],int(ff),h[1])

    for s_ in SUB:
        if not s_['帧'][0]<=f<=s_['帧'][1]:continue
        ids=[i for i,n in enumerate(sn.names) if n in s_['set']]
        if not ids:sr[s_['名']].append(dict(f=f,gone=1));continue
        m3=[];
        for i in ids[:60]:
            v=sn.g(i).verts();v=v[::max(1,len(v)*len(ids[:60])//500)];m3.append(v@sn.M[i][:3,:3].T+sn.M[i][:3,3])
        P=np.concatenate(m3);J=proj(P,c);fr=J[:,2]>.02
        if not fr.any():sr[s_['名']].append(dict(f=f,gone=2));continue
        x,y=np.clip(J[fr,0],-1.5,2.5),np.clip(J[fr,1],-1.5,2.5);inn=(x>=0)&(x<=1)&(y>=0)&(y<=1);u=np.flatnonzero(fr)[inn];e=dict(f=f,h=float(np.clip(y,0,1).max()-np.clip(y,0,1).min()),w=float(np.clip(x,0,1).max()-np.clip(x,0,1).min()),raw=float(y.max()-y.min()),edge=float(min(x.min(),1-x.max(),y.min(),1-y.max())),inn=float((np.clip(x.max(),0,1)-np.clip(x.min(),0,1))*(np.clip(y.max(),0,1)-np.clip(y.min(),0,1))/max(1e-9,(x.max()-x.min())*(y.max()-y.min()))),cx=float(np.median(x)),cy=float(np.median(y)))
        if e['h']>0 and e['w']>0:

            only=np.zeros(len(sn.names),bool);only[ids]=True;x0,x1,y0,y1=[float(np.clip(t,0,1)) for t in(x.min(),x.max(),y.min(),y.max())];nn=26;X,Y=np.meshgrid(x0+(np.arange(nn)+.5)/nn*(x1-x0),y0+(np.arange(nn)+.5)/nn*(y1-y0));sw=cd.sensor_width/c[2]
            d=np.stack([(X-.5+cd.shift_x)*sw,((Y-.5)*ASP+cd.shift_y)*sw,-np.ones_like(X)],-1).reshape(-1,3);l=np.linalg.norm(d,axis=1);d=(d/l[:,None])@c[1].T;A,T1_,_,_=sn.cast(p,d,mask=only);g=np.flatnonzero(A>=0)
            if not len(g) and not len(u):e['gone']=3
            if len(g)<6 and len(u):
                u=u[::max(1,len(u)//90)];d=P[u]-p;T1_=np.linalg.norm(d,axis=1);d=d/T1_[:,None];l=np.linalg.norm(d,axis=1)*T1_/np.maximum(J[u,2],1e-3);g=np.arange(len(u));xy=J[u,:2]
            else:xy=np.stack([X.ravel(),Y.ravel()],1)
            mk=~sn.pas.copy();mk[ids]=False;Q=sn.cast(p,d[g],far=np.maximum(T1_[g]*(1-2e-3)-1e-4,1e-5),mask=mk,anyhit=True)[0] if len(g) else np.zeros(0);e['vis']=float((Q<0).mean()) if len(g) else 0.;ok=g[Q<0]
            if len(ok):e['low']=float((xy[ok,1]<.2).mean());e['blur']=float(np.percentile(coc(T1_[ok]/l[ok],c),10));e['pts']=1
        else:e['gone']=3
        sr[s_['名']].append(e)

    pr=proj((sn.lo+sn.hi)/2,c);rad=np.linalg.norm(sn.hi-sn.lo,axis=1)/2;zz=pr[:,2];pxr=rad/np.maximum(zz,.01)*c[2]/cd.sensor_width
    vis_=(zz>-rad)&(pr[:,0]>-pxr)&(pr[:,0]<1+pxr)&(pr[:,1]>-pxr/ASP)&(pr[:,1]<1+pxr/ASP)&(pxr*2*PX>6)
    for i in np.flatnonzero(vis_):
        a=infr[sn.names[i]]
        if min(1,pxr[i]*2)>a[0]:a[0]=min(1.,float(pxr[i]*2));a[1]=f
    LASTSN=sn
    if len(DONE)==1:
        NINST=sn.cnt
        for n,q in NINST.items():
            if q>3000:
                for m in D.objects[n].modifiers:
                    if m.type in('NODES','PARTICLE_SYSTEM'):m.show_viewport=False
lap('画面')
GAP=STEP+2
if LATE:warn('检查',f'时间到了，只看了 {len(DONE)}/{len(FS_)} 帧：{FN(sorted(DONE))}；想看全就加 限=400')
k='镜头'
nr=sorted((d,n,f,i) for n,(d,f,i) in nears.items() if d<.02)
for d,n,f,i in nr[:6]:bad(k,f'帧 {f} 镜头离“{n}”只有 {d*1000:.0f} 毫米，'+('而且在它里侧，可能穿进去了' if i else '会糊成一大块或者穿过去'))
if not nr:
    m=min(((d,n,f) for n,(d,f,i) in nears.items()),default=None);good(k,'没有穿进东西'+(f'，最近是帧 {m[2]} 离“{m[1]}” {m[0]*100:.1f} 厘米' if m else ''))
fb=[f for f,s,h in foc if h>.15 and s<.004]
if fb:(bad if len(fb)>=3 else warn)(k,f'帧 {runs(fb,GAP)} 焦点距离上没有东西，画面里没有一处是清楚的')
else:good(k,'每次抽查画面里都有清楚的地方，最少占 %.0f%%'%(100*min([s for _,s,h in foc if h>.15] or [0])))

k='主体'
for s_ in SUB:
    L=sorted(sr[s_['名']],key=lambda e:e['f']);nm=s_['名'];mh=s_.get('高',.08)
    if not L:continue
    n0=len(OUT);G=[e['f'] for e in L if 'gone' in e];ok=[e for e in L if e['f'] not in G]
    if len(G)==len(L) and all(e['gone']==1 for e in L):warn(k,f'“{nm}”被关掉不出图了（帧 {s_["帧"][0]}-{s_["帧"][1]}），没查；是换了道具就把新名字写进 {SJ}');continue
    if G:(bad if len(G)*2>=len(L) and len(G)>1 else warn)(k,f'“{nm}”帧 {runs(G,GAP)} 不在画面里（该在 {s_["帧"][0]}-{s_["帧"][1]}）')
    if not ok:continue
    a=[e['f'] for e in ok if e['h']<mh and e['w']<mh]
    if a:(bad if len(a)==len(ok) else warn)(k,f'“{nm}”帧 {runs(a,GAP)} 太小，最小只占画面高 {100*min(e["h"] for e in ok if e["f"] in a):.1f}%（要 {100*mh:.0f}%）')
    a=[e['f'] for e in ok if e.get('vis',0)<.35]
    if a:(bad if len(a)*2>=len(ok) and len(a)>1 else warn)(k,f'“{nm}”帧 {runs(a,GAP)} 被挡住，最少只看得见 {100*min(e.get("vis",0) for e in ok):.0f}%')
    if not s_.get('裁'):
        a=[e['f'] for e in ok if e['inn']<.8]
        if a:warn(k,f'“{nm}”帧 {runs(a,GAP)} 有一截出画，最多出去 {100*(1-min(e["inn"] for e in ok)):.0f}%')
        a=[e['f'] for e in ok if e['inn']>=.8 and e['edge']<.02 and e['h']<.9]
        if a:warn(k,f'“{nm}”帧 {runs(a,GAP)} 贴着画面边（不到 2%）')
    a=[e['f'] for e in ok if e.get('low',0)>.6 and any(x-5<=e['f']<=y_+5 for x,y_,_ in CUES)]
    if a:bad(k,f'“{nm}”帧 {runs(a,GAP)} 大半在下方 20% 字幕区，那时正好有字幕')
    b=[e for e in ok if 'blur' in e];a=[e['f'] for e in b if e['blur']>9]
    if b and len(a)==len(b):bad(k,f'“{nm}”从头到尾是虚的，最清楚时也糊 {min(e["blur"] for e in b):.0f} 像素（1920 宽）')
    elif len(a)*2>len(b):warn(k,f'“{nm}”帧 {runs(a,GAP)} 是虚的（糊 {max(e["blur"] for e in b):.0f} 像素），移焦是不是晚了')
    h=[e['h'] for e in ok];v=[e.get('vis',0) for e in ok];say('好' if len(OUT)==n0 else '数',k,f'“{nm}”占画面高 {100*min(h):.0f}-{100*max(h):.0f}%，看得见 {100*min(v):.0f}-{100*max(v):.0f}%，中心在 ({ok[len(ok)//2]["cx"]:.2f},{ok[len(ok)//2]["cy"]:.2f})')
lap('主体')

k='场景'
VIS={n:e for n,e in seen.items() if e['cov']>=.0015}
def npoly(o,g):
    n=g.np
    for m in o.modifiers:
        if m.type in('SUBSURF','MULTIRES') and m.show_render:n*=4**max(0,m.render_levels-(m.levels if m.show_viewport else 0))
    return n

def facet(n,g,o,mpx):
    """render script"""
    if g.me is None or any(m.type in('SUBSURF','MULTIRES') and m.render_levels>m.levels for m in o.modifiers):return 0
    me=g.me;sc=abs(o.matrix_world.determinant())**(1/3);E={}
    for q in me.polygons:
        for k_ in q.edge_keys:E.setdefault(k_,[]).append(q.index)
    c_=0;w=(14*mpx/sc)
    for (a,b),L in E.items():
        if len(L)!=2:continue
        p,q=me.polygons[L[0]],me.polygons[L[1]];l=(me.vertices[a].co-me.vertices[b].co).length
        t=math.degrees(p.normal.angle(q.normal,0));h=min(p.area,q.area)/l if l else 0
        if l>w and h>w and 12<t<50 and (not p.use_smooth or h/(mpx/sc)*math.radians(t)/8>2.5):c_+=1
    return c_
rough=[]
for n,e in VIS.items():
    o=D.objects[n]
    if e['z']>1.5 or FLOATY.search(n) or n not in LASTSN.idx and n not in _G:continue
    L=[minfo(m) for m in mats(o)]
    if any(x['图'] for x in L) or any(x['发'] is None or x['发']>.05 for x in L) or o.type!='MESH':continue
    g=_G[n][1];np_=npoly(o,g);dm=sorted(o.dimensions)
    if dm[0]<max(.0015,.012*dm[2]):continue
    bev=any(m.type=='BEVEL' for m in o.modifiers);px=math.sqrt(e['cov']*PX*PX*ASP/max(1,np_))
    if np_>=900 or max(o.dimensions)>.6 and np_>300 or e['cov']<.003 or e['blur']>25 or max(o.dimensions)>1. and re.search('墙|地板|天花|顶棚|踢脚|线|楼|街|雪',n):continue
    mpx=max(e['z'],.05)*cd.sensor_width/float(np.median(LEN))/PX
    fc_=facet(n,g,o,mpx)
    if np_<=12 and not bev or fc_>=5:rough.append((e['cov']*(4 if np_<=12 else 1),n,np_,e,bev,fc_))
rough.sort(key=lambda t:-t[0])
for _,n,q,e,b,fc_ in rough[:14 if MORE else 7]:(bad if q<=12 and e['cov']>.02 and e['z']<1 else warn)(k,f'粗模型嫌疑“{n}”：{q} 个面，没有图片贴图，最近 {e["z"]:.2f} 米，帧 {e["f"]} 占画面 {100*e["cov"]:.1f}%'+('，光秃秃的方块，没倒角' if q<=12 and not b else f'，圆的地方看得出 {fc_} 道棱'))
if len(rough)>7 and not MORE:info(k,f'粗模型嫌疑还有 {len(rough)-7} 件：'+'、'.join(r[1] for r in rough[7:27]))
if not rough:good(k,'1.5 米以内没有又粗又没贴图的东西')

low=[]
for n,e in VIS.items():
    q=[t for t in e['tex'] if t[0]<.5 and t[4]<1/max(t[0],.02)*1.2]
    if q:t=min(q,key=lambda t:t[0]);low.append((t[0],n,t))
low.sort()
for r,n,t in low[:10 if MORE else 6]:(bad if r<.2 and t[5]>.03 else warn)(k,f'贴图太糊“{n}”：{t[1]}（{t[2]} 宽）帧 {t[3]} 每个屏幕像素只有 {r:.2f} 个贴图像素，占画面 {100*t[5]:.1f}%')
nt_=sum(bool(e['tex']) for e in VIS.values())
if not low:good(k,f'有图片贴图的 {nt_} 件看得见的东西，像素都够')
elif len(low)>6 and not MORE:info(k,f'贴图不够的还有 {len(low)-6} 件：'+'、'.join(x[1] for x in low[6:20]))

root=lambda o:list(chain(o))[-1]
def touch(sn,a,b,tol):
    """render script"""
    best=9.;deep=0.
    for x,y in((a,b),(b,a)):
        v=sn.g(x).verts();P=v@sn.M[x][:3,:3].T+sn.M[x][:3,3];q=((P>sn.lo[y]-tol)&(P<sn.hi[y]+tol)).all(1);P=P[q]
        for p in P[::max(1,len(P)//70)]:
            h=sn.closest(p,y,max(tol,.05))
            if not h:continue
            best=min(best,0 if h[1] else h[0])
            if h[1] and x==a and h[0]>deep:
                deep=max(deep,h[0]) if odd(sn,p,y) else deep
        if best<=tol and x==b:break
    return best,deep
def odd(sn,p,i):
    """render script"""
    r=[]
    for d in((.36,.48,.8),(-.6,.64,-.48)):
        m=sn.inv[i];o=m[:3,:3]@p+m[:3,3];v=m[:3,:3]@np.array(d);l=np.linalg.norm(v);v=v/l;c=0
        for _ in range(24):
            h=sn.g(i).ray(o,v,1e6)
            if not h:break
            c+=1;o=np.array(h[0])+v*1e-5*max(1,l)
        r.append(c%2)
    return all(r)
def floating(f):
    sn=Snap(f);c=campose(f);BIG=1.2;par_={};fl=[];pen=[];memo={}
    sub=set().union(*[s_['set'] for s_ in SUB]) if SUB else set()
    now={n for n,e in VIS.items() if f in e['fr']}
    cand=[i for i,n in enumerate(sn.names) if n in now and not sn.own[i] and not FLOATY.search(n) and (sn.size[i]<BIG or n in sub) and sn.size[i]>.006]
    cand.sort(key=lambda i:-VIS[sn.names[i]]['cov']);cand=cand[:70]
    rt=[root(D.objects[n]).name for n in sn.names];anch=lambda i:sn.size[i]>=BIG and sn.names[i] not in sub or sn.own[i]
    grp=collections.defaultdict(list)
    for i,r in enumerate(rt):
        if not sn.own[i]:grp[r].append(i)
    solid=np.array([not(FLOATY.search(n) and not re.search('堆|街|壳|顶雪|积雪',n)) for n in sn.names])
    def nb(i):
        t=max(.002,.01*sn.size[i]);return [j for j in np.flatnonzero(solid&(sn.lo-t<sn.hi[i]).all(1)&(sn.hi+t>sn.lo[i]).all(1)) if j!=i],t
    ok=set();T1=time.process_time()
    for i0 in cand:
        if time.process_time()-T1>LIM*.13:return fl,pen,len(cand),True
        if i0 in ok:continue
        Q=[i0];vis={i0};hit=False;gap=9.;isgrp=grp[rt[i0]]
        while Q and not hit and len(vis)<60:
            i=Q.pop()
            if i in ok or (i!=i0 and anch(i)):hit=True;break
            for j in grp[rt[i]]:
                if j not in vis and rt[i]!=sn.names[i] or j!=i and j not in vis and D.objects[sn.names[j]].parent:
                    vis.add(j);Q.append(j)
                    if anch(j):hit=True
            if hit:break
            L,t=nb(i);L.sort(key=lambda j:(not anch(j),sn.size[j]))
            for j in L:
                if j in vis:continue
                kk=(min(i,j),max(i,j))
                if kk not in memo:
                    memo[kk]=touch(sn,i,j,t);d,dp=memo[kk];s0=min(sn.size[i],sn.size[j])
                    a_,b_=sn.names[i],sn.names[j]
                    if dp>max(.004,.06*s0) and rt[i]!=rt[j] and max(sn.size[i],sn.size[j])<BIG and {a_,b_}&now and a_[:2]!=b_[:2] and not((sn.lo[i]>=sn.lo[j]-.002).all() and (sn.hi[i]<=sn.hi[j]+.002).all() or (sn.lo[j]>=sn.lo[i]-.002).all() and (sn.hi[j]<=sn.hi[i]+.002).all()):pen.append((dp,a_,b_,f))
                d=memo[kk][0]
                if d<=t:
                    vis.add(j);Q.append(j)
                    if anch(j) or j in ok:hit=True;break
                else:gap=min(gap,d)
        if hit or len(vis)>=60:ok|=vis
        else:
            n=sn.names[i0]
            if gap*c[2]/cd.sensor_width*PX/max(.05,VIS[n]['z'])<6:continue
            fl.append((VIS[n]['cov'],n,gap,f,len(vis),vis));ok|=set()
    return fl,pen,len(cand),False
FL={};PE={};nc=0;cut=False
ff=sorted(DONE,key=lambda f:-sum(1 for n,e in VIS.items() if f in e['fr'] and e['z']<6))[:3]
for f in ff:
    if time.process_time()-T0>LIM*.85:cut=True;break
    a,b,n,c_=floating(f);nc=max(nc,n);cut|=c_
    done=set()
    for cv,n,g,fr,m,vs in a:
        r=root(D.objects[n]).name
        if r in done:continue
        done.add(r);done|={root(D.objects[LASTSN.names[j]]).name for j in vs if j<len(LASTSN.names)} if m>1 and False else set();FL.setdefault(n,(cv,g,fr,m))
    for d,x,y,fr in b:PE.setdefault(frozenset((x,y)),(d,x,y,fr))
for n,(cv,g,fr,m) in sorted(FL.items(),key=lambda t:-t[1][0])[:8]:(bad if cv>.01 and VIS[n]['z']<3 else warn)(k,f'悬空“{n}”'+(f'连同挨着它的 {m-1} 件' if m>1 else '')+f'，帧 {fr}，没有挨着任何大件'+(f'，离最近的东西 {g*1000:.0f} 毫米' if g<1 else ''))
for d,x,y,fr in sorted(PE.values(),reverse=True)[:6]:warn(k,f'穿插“{x}”和“{y}”互相扎进去 {d*1000:.0f} 毫米（帧 {fr}）')
if not FL and not PE and nc:good(k,f'抽查 {nc} 件看得见的小东西，没有悬空、没有互相扎进去')
if cut:info(k,'悬空和穿插没查完（时间不够）')
lap('悬空')

k='灯'
def kelvin(c):
    r,g,b=[max(1e-6,x) for x in c];X=.4124*r+.3576*g+.1805*b;Y=.2126*r+.7152*g+.0722*b;Z=.0193*r+.1192*g+.9505*b;s=X+Y+Z;x,y=X/s,Y/s
    n=(x-.332)/(.1858-y) if abs(.1858-y)>1e-6 else 0;K=449*n**3+3525*n**2+6823.3*n+5520.33
    u=(4*x)/(-2*x+12*y+3);v=(6*y)/(-2*x+12*y+3)
    if not 1000<K<20000 or g>max(r,b)*1.15 or b>2.5*r and K>15000:return '有色光'
    return f'{K:.0f}K'
def lights():
    L=[]
    for o in S.objects:
        if o.type!='LIGHT' or o.hide_render or o.name in CH:continue
        l=o.data
        if l.energy<=1e-6:continue
        if not o.visible_diffuse or o.light_linking.receiver_collection or l.diffuse_factor<=0:continue
        M=o.matrix_world;e=l.energy*l.diffuse_factor*2**getattr(l,'exposure',0);col=np.array(l.color);
        if getattr(l,'use_temperature',False):col=col*np.array(l.temperature_color)
        mul=1.
        if l.node_tree:
            for n in l.node_tree.nodes:
                if n.type=='EMISSION' and not n.inputs['Strength'].is_linked:mul=n.inputs['Strength'].default_value;col=col*np.array(n.inputs['Color'].default_value[:3]) if not n.inputs['Color'].is_linked else col
        L.append(dict(n=o.name,t=l.type,e=e*mul,col=col,lum=float(col@[.2126,.7152,.0722]),p=np.array(M.translation),d=-np.array(M.to_3x3().normalized().col[2]),A=(l.size*(l.size_y if l.shape in('RECTANGLE','ELLIPSE') else l.size)*(math.pi/4 if l.shape in('DISK','ELLIPSE') else 1) if l.type=='AREA' else 0)*abs(M.to_scale()[0]*M.to_scale()[1]),ca=math.cos(l.spot_size/2) if l.type=='SPOT' else 0,bl=getattr(l,'spot_blend',0),sh=l.use_shadow,r=l.shadow_soft_size if l.type!='AREA' and l.type!='SUN' else 0))
    return L
_FA={}
def facemat(n,face):
    o=D.objects[n];ms=o.material_slots;g=_G[n][1]
    if len(ms)<2 or g.me is None or not 0<=face<len(g.me.polygons):return minfo(mats(o)[0])
    return minfo(ms[min(g.me.polygons[face].material_index,len(ms)-1)].material)
def farea(sn,i):
    """render script"""
    n=sn.names[i]
    if n not in _FA:
        g=sn.g(i)
        if g.me is None:d=np.sort(sn.dim[i]);_FA[n]=np.array([float(d[1]*d[2])*.5])
        else:a=np.zeros(g.np,'f');g.me.polygons.foreach_get('area',a);mi=np.zeros(g.np,'i');g.me.polygons.foreach_get('material_index',mi);_FA[n]=np.bincount(np.minimum(mi,max(0,len(D.objects[n].material_slots)-1)),a,minlength=max(1,len(D.objects[n].material_slots)))
    return _FA[n]*abs(np.linalg.det(sn.M[i][:3,:3]))**(2/3)
def meshlights(sn,c):
    """render script"""
    L=[]
    for i,n in enumerate(sn.names):
        if n.startswith('LOOK_') or len(L)>400:continue
        o=D.objects[n];sl=[x.material for x in o.material_slots] or [None];e=[minfo(m)['发'] or 0 for m in sl]
        if not any(e) or not o.visible_diffuse or n.startswith('光晕') or '晕' in n:continue
        d=np.sort(sn.hi[i]-sn.lo[i]);aa=farea(sn,i);aa=aa[:len(e)];W_=float(np.dot(aa,e[:len(aa)]));A=float(aa[np.array(e[:len(aa)])>0].sum())
        if W_<1e-4 or sn.size[i]>40:continue
        L.append(dict(n='发光面 '+n,t='MESH',e=W_,col=np.ones(3),lum=1.,p=(sn.lo[i]+sn.hi[i])/2,d=None,i=i,A=A,sh=True,r=float(d[2])/2))
    return L
def irr(L,P,NN):
    """render script"""
    E=np.zeros((len(L),len(P)))
    for a,l in enumerate(L):
        if l['t']=='SUN':E[a]=l['e']*l['lum']*np.clip(-(NN@l['d']),0,1);continue
        v=l['p']-P;r2=np.maximum((v*v).sum(1),1e-4+l['r']**2);w=v/np.sqrt(r2)[:,None];cs=np.clip((NN*w).sum(1),0,1)
        if l['t']=='AREA':c2=np.clip(-(w@l['d']),0,1);E[a]=l['e']/math.pi*c2*cs/np.maximum(r2,l['A']/4)*l['lum']
        elif l['t']=='MESH':E[a]=l['e']*cs/np.maximum(r2,l['A']/4)*l['lum']*.5
        else:
            E[a]=l['e']/(4*math.pi)*cs/r2*l['lum']
            if l['t']=='SPOT':q=-(w@l['d']);x=np.clip((q-l['ca'])/max(1e-4,(1-l['ca'])*max(l['bl'],1e-3)),0,1);E[a]*=x*x*(3-2*x)
    return E
def lit(sn,L,P,NN,top=5):
    E=irr(L,P,NN);o=np.argsort(-E,axis=0)[:top]
    for q in range(o.shape[0]):
        a=o[q];tot=E.sum(0)+1e-12;w=np.flatnonzero((E[a,np.arange(len(P))]>.03*tot)&np.array([L[x]['sh'] for x in a]))
        if not len(w):continue
        T_=np.array([L[x]['p'] if L[x]['t']!='SUN' else P[y]-L[x]['d']*500 for x,y in zip(a[w],w)]);B=P[w]+NN[w]*.0015;d=T_-B;l=np.linalg.norm(d,axis=1);rr=np.array([L[x]['r'] for x in a[w]]);mk=~sn.pas.copy()
        for x in set(a[w]):
            if 'i' in L[x]:mk[L[x]['i']]=False
            for y in np.flatnonzero((sn.size<.6)&(np.linalg.norm((sn.lo+sn.hi)/2-L[x]['p'],axis=1)<.25)):
                if any(minfo(m)['发'] is None or minfo(m)['发']>0 for m in mats(D.objects[sn.names[y]])):mk[y]=False
        h=sn.cast(B,d/l[:,None],far=np.maximum(l-rr-.01,.002),mask=mk,anyhit=True)[0];E[a[w[h>=0]],w[h>=0]]=0
    return E
LF=sorted({min(DONE,key=lambda f:abs(f-x*N)) for x in(.15,.5,.88)}) if '帧' not in OP else DONE;keep=[];darks=[];MAX=collections.Counter();EXP=2**S.view_settings.exposure;unk=set()
info(k,f'曝光 {S.view_settings.exposure:+.1f} 档，{S.view_settings.view_transform}')
wc=0.;w_=S.world
if w_ and w_.node_tree:
    b=next((n for n in w_.node_tree.nodes if n.type=='BACKGROUND'),None)
    if b:wc=b.inputs['Strength'].default_value*(float(np.dot(b.inputs['Color'].default_value[:3],[.2126,.7152,.0722])) if not b.inputs['Color'].is_linked else .01)
for f in LF:
    if time.process_time()-T0>LIM and len(keep):info(k,f'帧 {f} 的灯没算（时间不够）');continue
    sn=Snap(f);c=campose(f);L=lights()+meshlights(sn,c)
    if not L:bad(k,f'帧 {f} 一盏灯都没有');continue
    H=SHOT[f];I,T,NO=H['I'],H['T'],H['NO'];q=np.flatnonzero(I>=0);P=H['p']+H['d'][q]*T[q,None];NN=NO[q]*np.where((NO[q]*H['d'][q]).sum(1)>0,-1,1)[:,None]

    if len(L)>80:s0=irr(L,P[::7],NN[::7]).sum(1);L=[L[a] for a in np.argsort(-s0)[:80]]
    E=lit(sn,L,P,NN,4);al=np.zeros(len(q));em=np.zeros(len(q))
    for a,i in enumerate(I[q]):
        mi=facemat(H['names'][i],H['FA'][q[a]]);al[a]=mi['色'];e=mi['发'];em[a]=(e if e is not None else .1)
    Y=(E.sum(0)*al/math.pi+em+wc*al*.5)*EXP;Y0=np.full(len(I),wc*EXP);Y0[q]=Y;darks.append((f,float((Y0<.01).mean()),float((Y0<.03).mean()),float((Y0>1).mean())))
    sub_=[]
    act=[s_ for s_ in SUB if any(e['f']==f and 'pts' in e for e in sr[s_['名']])]
    if act:
        s_=act[0];Pq=set(s_['set']);g=np.array([H['names'][i] in Pq for i in I[q]])
        if g.sum()>=4 and not s_.get('自亮') and (em[g]>.05).mean()<.5:sub_.append((s_['名'],g))

    gr={}
    for a,l in enumerate(L):
        st_=re.sub(r'[._]?\d+$','',l['n']);k_=next((q for q in gr if q[0]==st_ and np.linalg.norm(L[gr[q][0]]['p']-l['p'])<.7),None) or (st_,a);gr.setdefault(k_,[]).append(a)
    E_=E;L0=L
    for who,g in[('整幅画面',np.ones(len(q),bool))]+sub_:
     Es=E_[:,g].mean(1);LL=[];EE=[]
     for (st_,a),m in gr.items():
        L=L0;b_=max(m,key=lambda x:Es[x]);LL.append({**L[b_],'n':L[b_]['n']+(f'等{len(m)}盏' if len(m)>1 else ''),'e':sum(L[x]['e'] for x in m)});EE.append(sum(Es[x] for x in m))
     Es=np.array(EE);o=np.argsort(-Es);keep.append((f,who,[(LL[a],Es[a]) for a in o[:5] if Es[a]>0],Es.sum(),0))
for f,who,Z,tot,n in keep:
    if not Z:warn(k,f'帧 {f} “{who}”上一点直射光都没有（估）');continue
    r=Z[0][1]/(Z[1][1] if len(Z)>1 else 1e-9);rest=Z[0][1]/max(tot-Z[0][1],1e-9);cct=lambda l:kelvin(l['col']) if l['t']!='MESH' else ''
    info(k,f'帧 {f}“{who}”：'+'；'.join(f'{l["n"]} {l["t"]} {l["e"]:.3g}瓦 {cct(l)} 照度{e:.3g}'.replace('  ',' ') for l,e in Z[:4])+f'；主光是第二盏的 {min(r,999):.1f} 倍，是其余总和的 {min(rest,999):.1f} 倍（估）')
fl_=[(f,Z[0][1]/max(tot-Z[0][1],1e-9),Z[0][1]/max(Z[1][1] if len(Z)>1 else 0,1e-9)) for f,who,Z,tot,n in keep if Z and who=='整幅画面'];ft_=[f for f,r,r2 in fl_ if r<.6 and r2<1.6]
if ft_:warn(k,f'帧 {FN(ft_)} 没有明显的主光：最强的一盏不到第二盏的 1.6 倍，也压不过其余的，画面会平（估）')
elif fl_:good(k,'有明显的主光（估）')
for f,d1,d3,hi in darks:info(k,f'帧 {f} 画面 {100*d1:.0f}% 接近全黑、{100*d3:.0f}% 是暗部、{100*hi:.0f}% 过曝（估，不算反弹光）')
if darks:
    m=np.median([d[2] for d in darks])
    if m<.2:warn(k,f'暗部只有 {100*m:.0f}%，太亮太平（估）')
    if np.median([d[1] for d in darks])>.93:warn(k,'九成三以上接近全黑，可能什么都看不见（估）')
    if max(d[3] for d in darks)>.12:warn(k,f'帧 {max(darks,key=lambda d:d[3])[0]} 有 {100*max(d[3] for d in darks):.0f}% 过曝（估）')
lap('灯')

k='人'
EN=re.compile(r'(?<![a-z])(man|men|woman|person|people|human|mannequin|dummy|girl|boy|character|skeleton)(?![a-z])',re.I);EB=re.compile(r'(?<!casket_)(?<!hearse_)(?<![a-z])(body|torso)(?![a-z])(?!_)',re.I);EH=re.compile(r'(?<![a-z])(hand|finger|arm|leg|foot|head|face)(?![a-z])',re.I)
CN=re.compile(r'(?<!机器)(?<!无)人(?!行|造|工|民|字|孔)|假人|模特|(?<!把|扶|拉|副|助)手(?!机|柄|册|提|把|套|轮|刹|扶|袋|表|电|写|帕|巾|工|链|印|抄|绘)|(?<!笑)脸|身体|影子');hm=[]
for n,(px,f) in infr.items():
    o=D.objects[n];ns=' '.join({n,o.data.name if o.data else '',*[a.name for a in list(chain(o))[1:]]});d=max(o.dimensions);dd=sorted(o.dimensions)
    if EN.search(ns) or CN.search(ns) or EB.search(ns) and .7<d<2.2 and dd[1]<.75*d or re.search(r'(?<![a-z])(hand|finger)(?![a-z])',ns,re.I) and .1<d<.35:hm.append((px,n,f,d))
hm.sort(reverse=True)
for px,n,f,d in hm[:12]:(bad if n in seen else warn)(k,f'可能是人形“{n}”，{d:.2f} 米，帧 {f}'+('' if n in seen else '（在画面范围里，不一定露出来）'))
if not hm:good(k,'看得见的物体里没有名字像人、手、假人的（并进大网格里的查不出来）')
k='字';ft=collections.defaultdict(list);old=[]
for n,(px,f) in infr.items():
    o=D.objects[n]
    if re.match(r'(字_|句_|雪字|TXT)',n) :old.append((n,f))
    elif o.type=='FONT' and px*PX>12:
        a=next((x.name for x in list(chain(o))[1:]),'');M=max(o.dimensions);ft[re.sub(r'[._]?\d+$','',a) or '（没有父物体）'].append((o.data.body.replace('\n','/')[:16],M,f,o.data.extrude*max(o.matrix_world.to_scale())*2000))
for n,f in old[:10]:bad(k,f'还有立体字“{n}”，帧 {f} 在画面范围里')
if ft:
    for a,L in ft.items():
        th=max(x[3] for x in L);u=list(dict.fromkeys(f'{x[0]}({x[1]*100:.0f}厘米)' if x[1]>.2 else x[0] for x in L));(warn if max(x[1] for x in L)>.2 or th>4 else info)(k,f'FONT 挂在“{a}”上 {len(L)} 个：'+'、'.join(u[:12])+('…' if len(u)>12 else '')+(f'；厚 {th:.0f} 毫米' if th>1 else '')+('；请看是不是店招、路牌' if max(x[1] for x in L)>.2 else '；像是屏幕或小件上的字'))
elif not old:good(k,'画面里没有字物体')

k='重量';sn=LASTSN;pol=0;uni=0;pc={}
for o in S.objects:
    if o.hide_render or o.name in CH or o.type!='MESH':continue
    try:pc[o.name]=npoly(o,type('q',(),dict(np=len(o.evaluated_get(sn.dg).data.polygons))))
    except Exception:pass
uni=sum(pc.values());ins=sum(NINST.values());mem=0;big=[]
used={im for m in D.materials if m.users for im,_ in minfo(m)['图']}|{n.image for w in D.worlds if w.users for n,_ in walk(w.node_tree) if n.type in('TEX_IMAGE','TEX_ENVIRONMENT') and n.image}
for i in used:
    b=i.size[0]*i.size[1]*(16 if i.is_float else 4);mem+=b;big.append((b,i.name,i.size[0]))
big.sort(reverse=True);import resource
info(k,f'建场 {BUILD:.0f} 秒；{len(pc)} 个网格物体，{uni/1e6:.2f} 百万面（按出图细分级算，实例只算一份），实例 {ins/1e4:.1f} 万个；贴图 {len(used)} 张约 {mem/2**20:.0f} MB（估）；内存峰值 {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20:.1f} GB')
if BUILD>90:warn(k,f'建场 {BUILD:.0f} 秒太久，集群每台机器都要付一遍')
if mem>4*2**30:warn(k,f'贴图约 {mem/2**30:.1f} GB，最大的：'+'、'.join(f'{n}({w})' for _,n,w in big[:4]))
if uni>2e7:warn(k,'面太多，最多的：'+'、'.join(f'{n} {c/1e6:.1f}百万' for n,c in sorted(pc.items(),key=lambda t:-t[1])[:4]))
lap('其余')

c=collections.Counter(l for l,_,_ in OUT);H=f'{TK} 检查：坏 {c["坏"]}，注意 {c["注意"]}，好 {c["好"]}。看了 {len(DONE)} 帧（'+('点名的' if '帧' in OP else f'隔 {STEP}')+f'）；检查用时 {time.process_time()-T00-BUILD:.0f} 秒（'+' '.join(f'{a}{b:.0f}' for a,b in TM.items())+'）'
TX=[H]
for lv,ti in(('坏','坏'),('注意','注意'),('好','好'),('数','数字')):
    L=[f'  [{b}] {t}' for a,b,t in OUT if a==lv]
    if L:TX+=[ti]+L
TX='\n'.join(TX)+'\n';open(f'{CHK}/{TK}.txt','w',encoding='utf-8').write(TX);print('\n========\n'+TX,flush=True)
