"""不渲图，几十秒查完一镜：主体、穿模悬空、镜头、近景质量、光、动静、字幕、显存、资源。

  blender -b --factory-startup cluster/sets/X.blend --python-exit-code 1 -P cluster/takes/05-03/take.py -P cluster/lib/check.py -- 05-03 [--subject "Coffin*,Phone"] [--json] [--samples 40] [--budget 60]

只看不改。--json 另写 cluster/work/check/05-03.json。退出码：0 没有必须改的；1 有必须改的；3 本脚本自己出错（take.py 出错是 Blender 给的 1，而且不会有“[check] 结论”这一行）。
只要同目录的 checks.py、tk.py。
take.json 里可以加（都可不写）：
  "subject":"Coffin*,Phone"  主体，物体名，可用 * ；父物体、集合实例的名字也行，算上底下所有的
  "flicker":true             灯本来就该闪
  "cuts":[31]                第31帧是剪辑点或故意瞬间换位置（新画面的第一帧），不报突跳
  "still":true               镜头有意停住，不报
  "ignore":["Rope*"]         这些物体不查穿模、悬空、棱角
光照是按灯的功率、距离、角度、遮挡粗算的，没算反弹光和贴图发光，只用来比大小。
"""
import bpy,sys,os,json,math,time,argparse,fnmatch,re,collections,traceback
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
T00=time.time();FW,FH=1920,1080
MUST,LOOK,DATA='必须改','看一眼','数据'

# ============ 小工具 ============
class Report:
    def __init__(s):s.r=[]
    def add(s,lv,cat,msg,score=1.,**k):s.r.append(dict(level=lv,cat=cat,msg=msg,score=float(score),**k))
    def pick(s,lv):return [x for x in s.r if x['level']==lv]
def spans(F):
    """[1,2,3,9] -> '1-3、9'"""
    F=sorted(set(F));o=[]
    for f in F:
        if o and f-o[-1][1]<=1:o[-1][1]=f
        else:o.append([f,f])
    s='、'.join(str(a) if a==b else f'{a}-{b}' for a,b in o[:5]);return s+(f' 等{len(o)}段' if len(o)>5 else '')
def srange(F,step):
    """抽样帧合并成段：相邻抽样算连着"""
    F=sorted(set(F));o=[]
    for f in F:
        if o and f-o[-1][1]<=step*1.6:o[-1][1]=f
        else:o.append([f,f])
    return '、'.join(str(a) if a==b else f'{a}-{b}' for a,b in o[:4])+(f' 等{len(o)}段' if len(o)>4 else '')
def fcs(idb):
    """5.x 分层动作里的曲线"""
    ad=getattr(idb,'animation_data',None);r=[]
    if not ad:return r
    if ad.action:
        a=ad.action
        try:
            for l in a.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        if ad.action_slot is None or cb.slot_handle==ad.action_slot.handle:r+=list(cb.fcurves)
        except AttributeError:r+=list(getattr(a,'fcurves',[]))
    return r
def anim_paths(idb):
    ad=getattr(idb,'animation_data',None)
    if not ad:return []
    p=[]
    for c in fcs(idb):
        k=c.keyframe_points
        if len(k)>1 or c.modifiers:
            if not c.modifiers and len(k)<4000:
                a=np.empty(len(k)*2);k.foreach_get('co',a)
                if np.ptp(a[1::2])<1e-9:continue
            p.append(c.data_path)
    p+=[d.data_path for d in ad.drivers]
    for t in ad.nla_tracks:
        if t.strips and not t.mute:p.append('location')
    return p
def fmt(x):return f'{x:.3g}'
def cm(x):return f'{x*100:.1f}厘米' if x>=.01 else f'{x*1000:.1f}毫米'
def short(n):return n if len(n)<34 else n[:31]+'…'

# ============ 材质 ============
_mc={}
def mat_class(m):
    """solid / clear（玻璃、叠加发光、透明贴图）/ volume / none"""
    if m is None:return 'solid'
    k=m.as_pointer()
    if k in _mc:return _mc[k]
    r='solid'
    try:
        t=m.node_tree
        if t and t.nodes:
            out=t.get_output_node('CYCLES') or t.get_output_node('ALL')
            if out:
                S,Vo=out.inputs['Surface'],out.inputs['Volume']
                if not S.is_linked:r='volume' if Vo.is_linked else 'solid'
                else:
                    seen=set();q=[l.from_node for l in S.links];clear=False
                    while q:
                        n=q.pop()
                        if n.as_pointer() in seen:continue
                        seen.add(n.as_pointer());ty=n.bl_idname
                        if ty in('ShaderNodeBsdfTransparent','ShaderNodeBsdfGlass','ShaderNodeBsdfRefraction','ShaderNodeHoldout'):clear=True
                        elif ty=='ShaderNodeBsdfPrincipled':
                            tr=n.inputs.get('Transmission Weight');al=n.inputs['Alpha']
                            if tr and (tr.is_linked or tr.default_value>.3):clear=True
                            if al.is_linked or al.default_value<.6:clear=True
                        elif ty=='ShaderNodeGroup' and n.node_tree:
                            q+=[x for x in n.node_tree.nodes if 'Bsdf' in x.bl_idname]
                        if ty in('ShaderNodeMixShader','ShaderNodeAddShader','ShaderNodeGroup','NodeReroute'):
                            q+=[l.from_node for i in n.inputs if i.type=='SHADER' or ty=='NodeReroute' for l in i.links]
                    if clear:r='clear'
    except Exception:pass
    _mc[k]=r;return r
def const_col(sock,d=0):
    """常数颜色/强度的粗估；连了贴图就给个中间值"""
    if not sock.is_linked:
        v=sock.default_value
        return sum(v[:3])/3 if hasattr(v,'__len__') else float(v)
    n=sock.links[0].from_node
    if d<6:
        if n.bl_idname=='ShaderNodeValue':return n.outputs[0].default_value
        if n.bl_idname=='ShaderNodeRGB':return sum(n.outputs[0].default_value[:3])/3
        if n.bl_idname=='ShaderNodeBlackbody':return .8
        if n.bl_idname=='ShaderNodeMath' and n.operation in('MULTIPLY','ADD'):
            a,b=const_col(n.inputs[0],d+1),const_col(n.inputs[1],d+1);return a*b if n.operation=='MULTIPLY' else a+b
    return .35 if sock.type=='RGBA' else .5
_em={}
def emission(m):
    """材质自发光的平均辐亮度（粗估）"""
    if m is None or not m.node_tree:return 0.
    k=m.as_pointer()
    if k in _em:return _em[k]
    e=0.
    try:
        out=m.node_tree.get_output_node('CYCLES') or m.node_tree.get_output_node('ALL')
        if out and out.inputs['Surface'].is_linked:
            q=[(out.inputs['Surface'].links[0].from_node,1.)];g=0
            while q and g<40:
                n,w=q.pop();g+=1;ty=n.bl_idname
                if ty=='ShaderNodeEmission':e+=w*const_col(n.inputs['Color'])*const_col(n.inputs['Strength'])
                elif ty=='ShaderNodeBsdfPrincipled':e+=w*const_col(n.inputs['Emission Color'])*const_col(n.inputs['Emission Strength'])
                elif ty in('ShaderNodeMixShader','ShaderNodeAddShader'):
                    f=n.inputs[0].default_value if ty=='ShaderNodeMixShader' and not n.inputs[0].is_linked else (.5 if ty=='ShaderNodeMixShader' else 1.)
                    s=[i for i in n.inputs if i.type=='SHADER'];W=[1-f,f] if ty=='ShaderNodeMixShader' and not n.inputs[0].is_linked else [f,f]
                    for i,x in zip(s,W):
                        if i.is_linked and x>0:q.append((i.links[0].from_node,w*x))
    except Exception:e=0.
    _em[k]=e;return e
def is_default(m):
    """没材质，或者是没动过的默认灰"""
    if m is None:return True
    try:
        t=m.node_tree
        if not t:return True
        o=t.get_output_node('CYCLES') or t.get_output_node('ALL')
        if not o or not (o.inputs['Surface'].is_linked or o.inputs['Volume'].is_linked):return True
        if not o.inputs['Surface'].is_linked:return False
        b=o.inputs['Surface'].links[0].from_node
        if b.bl_idname!='ShaderNodeBsdfPrincipled' or any(i.is_linked for i in b.inputs):return False
        if anim_paths(t) or (b.inputs['Emission Strength'].default_value>0 and max(b.inputs['Emission Color'].default_value[:3])>0):return False
        c=b.inputs['Base Color'].default_value;return all(abs(x-.8)<.003 for x in c[:3]) and abs(b.inputs['Roughness'].default_value-.5)<.003 and b.inputs['Metallic'].default_value==0
    except Exception:return False
_ti={}
def tex_info(m):
    """[(图, 坐标 'UV'/'OBJ'/'GEN', uv名, 缩放, 是否盒式)]"""
    if m is None or not m.node_tree:return []
    k=m.as_pointer()
    if k in _ti:return _ti[k]
    r=[]
    def coord(sock,sc,d=0):
        if not sock.is_linked:return None,None,sc
        l=sock.links[0];n=l.from_node;ty=n.bl_idname
        if d>12:return None,None,sc
        if ty=='ShaderNodeUVMap':return 'UV',n.uv_map or None,sc
        if ty=='ShaderNodeTexCoord':return {'UV':'UV','Object':'OBJ','Generated':'GEN'}.get(l.from_socket.name,'?'),None,sc
        if ty=='ShaderNodeNewGeometry':return 'WORLD',None,sc
        if ty=='ShaderNodeAttribute':return 'UV',n.attribute_name,sc
        if ty=='ShaderNodeMapping':
            i=n.inputs['Scale']
            if i.is_linked:return '?',None,sc
            v=[abs(x) for x in i.default_value];return coord(n.inputs['Vector'],sc*max(1e-6,(v[0]*v[1])**.5),d+1)
        for i in n.inputs:
            if i.is_linked and i.type in('VECTOR','RGBA'):
                if ty=='ShaderNodeVectorMath' and n.operation in('SCALE','MULTIPLY'):return '?',None,sc
                return coord(i,sc,d+1)
        return '?',None,sc
    try:
        todo=[(m.node_tree,n) for n in m.node_tree.nodes if n.bl_idname=='ShaderNodeTexImage']
        for t,n in todo:
            im=n.image
            if im is None or im.size[0]<2 or not any(o.is_linked for o in n.outputs):continue
            c,u,sc=coord(n.inputs['Vector'],1.)
            if c is None:c='UV'
            if c!='?':r.append((im,c,u,sc,n.projection=='BOX'))
        # 主要看颜色贴图；没有就都算
    except Exception:pass
    _ti[k]=r;return r
def has_bevel_node(m,d=0):
    if not m or not m.node_tree:return False
    return any(n.bl_idname=='ShaderNodeBevel' for n in m.node_tree.nodes)

# ============ 几何缓存 ============
class Geo:
    """一份网格：顶点、材质号，用到时才建 BVH"""
    __slots__=('v','np','mi','_bvh','_tri','_tp','src','ok','diag','extra')
    def __init__(g,me,src=None):
        n=len(me.vertices);g.v=np.empty(n*3,np.float32);me.vertices.foreach_get('co',g.v);g.v=g.v.reshape(-1,3)
        g.np=len(me.polygons);g.mi=np.zeros(g.np,np.int32)
        if g.np:me.polygons.foreach_get('material_index',g.mi)
        g._bvh=g._tri=g._tp=None;g.src=src;g.ok=g.np>0;g.diag=float(np.linalg.norm(np.ptp(g.v,0))) if n else 0;g.extra={}
        if src is None and g.ok:g.tris(me)
    def tris(g,me=None):
        if g._tri is None:
            me=me or g.src();me.calc_loop_triangles();k=len(me.loop_triangles);t=np.empty(k*3,np.int32);me.loop_triangles.foreach_get('vertices',t);p=np.empty(k,np.int32);me.loop_triangles.foreach_get('polygon_index',p);g._tri=t.reshape(-1,3);g._tp=p
        return g._tri
    def bvh(g):
        if g._bvh is None:
            t=g.tris();g._bvh=BVHTree.FromPolygons(g.v.tolist(),t.tolist(),all_triangles=True)
        return g._bvh
    def poly(g,i):return int(g._tp[i])
def geo_of(e):
    """曲线、文字、融球这类没有 polygons 的：转成网格再用；转不成就当没有实体（None），不报错"""
    try:
        me=e.to_mesh();g=Geo(me) if me and len(me.polygons) else None;e.to_mesh_clear();return g
    except (RuntimeError,AttributeError,ReferenceError):return None
class Inst:
    __slots__=('i','name','grp','ob','key','slots','cls','mov','cam','par','kind','ptr')

def hero_sets():
    """景里的主角道具：[(集合, 叫什么, 是哪一样或空)]。hero.py 摆的带 ["hero"]；自己加载的靠集合名 HERO_* 或库路径认"""
    r=[];kid=set()
    for c in bpy.data.collections:
        if c.get('hero'):r.append((c,str(c.get('hero_as') or c['hero']),str(c['hero'])));kid|=set(c.children_recursive)
    for c in bpy.data.collections:
        lib='/hero/' in bpy.path.abspath(c.library.filepath).replace('\\','/') if c.library else False
        if c.get('hero') or c in kid or not(c.name.startswith('HERO_') or lib):continue
        if any(c in d.children_recursive for d in bpy.data.collections if d is not c and (d.name.startswith('HERO_') or d.get('hero'))):continue
        r.append((c,c.name,''))
    return r
class World:
    def __init__(w,s,ign):
        w.s=s;w.geo={};w.oi={};w.ign=ign;w.deform={};w.grpof={};w.f=None;w.grpc={};w.big=0;w.dust={};w.dustn=0;w.nc=0;w.skipped=collections.Counter()
    def info(w,o):
        """原物体的不变信息"""
        k=o.as_pointer();r=w.oi.get(k)
        if r is None:
            sl=[x.material for x in o.material_slots] or [None];cl=[mat_class(m) for m in sl]
            p=anim_paths(o);dp=anim_paths(o.data) if o.data else []
            de=any(x.startswith('modifiers') for x in p) or bool(dp and o.type!='LIGHT')
            sk=getattr(o.data,'shape_keys',None)
            if sk and anim_paths(sk):de=True
            for m in o.modifiers:
                if not m.show_viewport:continue
                if m.type in('ARMATURE','HOOK','LATTICE','CURVE','MESH_DEFORM','SURFACE_DEFORM','SHRINKWRAP','CAST','WARP','CLOTH','SOFT_BODY','FLUID','OCEAN','WAVE','BUILD','EXPLODE','MESH_CACHE','MESH_SEQUENCE_CACHE','DYNAMIC_PAINT','PARTICLE_INSTANCE'):de=True
                if m.type=='BOOLEAN' and m.object and anim_paths(m.object):de=True
                if m.type=='NODES' and m.node_group and w.timed(m.node_group):de=True
            r=w.oi[k]=dict(gn=any(m.type=='NODES' and m.show_viewport for m in o.modifiers),slots=sl,cls=cl,deform=de,name=o.name,grp=w.group(o),cam=o.visible_camera,
                kind='volume' if all(c=='volume' for c in cl) and cl else 'mesh',anim=bool(p),ig=any(fnmatch.fnmatch(o.name,g) for g in w.ign),vt=o.visible_shadow)
        return r
    def timed(w,g,d=0):
        k=g.name_full
        if k in w.deform:return w.deform[k]
        w.deform[k]=False;r=bool(anim_paths(g))
        for n in g.nodes:
            if n.bl_idname in('GeometryNodeInputSceneTime','GeometryNodeSimulationInput','GeometryNodeInputActiveCamera'):r=True
            if n.bl_idname in('GeometryNodeObjectInfo','GeometryNodeCollectionInfo'):
                i=n.inputs[0].default_value if not n.inputs[0].is_linked else None
                if isinstance(i,bpy.types.Object) and (anim_paths(i) or i.parent):r=True
            t=getattr(n,'node_tree',None)
            if t and d<6 and w.timed(t,d+1):r=True
        w.deform[k]=r;return r
    def hero(w):
        """主角道具（集合带 ["hero"] 属性，hero.py 放进来的）：里面的零件算一件东西"""
        if not hasattr(w,'_hero'):
            w._hero={}
            for c,n,_ in hero_sets():
                for o in c.all_objects:w._hero.setdefault(o.name,n)
                for o in bpy.data.objects:
                    if o.instance_collection==c:w._hero.setdefault(o.name,n)
        return w._hero
    def group(w,o):
        """装配：往上找父级，直到上级大得像整个场景"""
        h=w.hero().get(o.name)
        if h:return h
        r=o;d=0
        while r.parent and d<20:
            q=r.parent;d+=1
            if q.name in w.grpc:big=w.grpc[q.name]
            else:
                P=[c.matrix_world@V(b) for c in q.children_recursive[:400] if c.type=='MESH' for b in (c.bound_box[0],c.bound_box[6])]
                big=w.grpc[q.name]=bool(P) and max(max(p[i] for p in P)-min(p[i] for p in P) for i in range(3))>9.
            if big:break
            r=q
        return r.name
    def collect(w,f,sub=0.):
        """走到 f 帧，列出所有要渲的实例"""
        s=w.s;s.frame_set(f,subframe=sub);dg=bpy.context.evaluated_depsgraph_get();w.dg=dg;w.f=f
        L=[];M=[];B=[];w.lights=[];cnt=collections.Counter();dat={}
        w.skipped.clear();w.nc+=1;dust=w.dust;dn=set(k[0] for k in dust)
        for q in dg.object_instances:
            if dn and q.is_instance:        # 雪粒、灰尘一类成千上万的小碎屑：头两次看过以后跳过
                P=q.parent
                if P is not None and P.name in dn and (P.name,q.object.name) in dust:continue
            ob=q.object;ty=ob.type
            if ty in('EMPTY','CAMERA','ARMATURE','LIGHT_PROBE','SPEAKER','LATTICE'):continue
            o=ob.original
            if q.is_instance:
                if not q.show_self:continue
                P=q.parent
                if P is not None and P.original.hide_render:continue
                if o.hide_render and False:continue
            elif o.hide_render or not q.show_self:continue
            if ty=='LIGHT':w.lights.append((o,np.array(q.matrix_world)));continue
            if ty not in('MESH','CURVE','FONT','SURFACE','META'):w.skipped[ty]+=1;continue
            I=w.info(o)
            if I['kind']=='volume':w.skipped['volume']+=1;continue
            x=Inst();x.ob=o;x.slots=I['slots'];x.cls=I['cls'];x.cam=I['cam'];x.kind=I
            if q.is_instance and P is not None:
                pn=P.original.name;x.par=P.original;x.name=f'{pn}/{o.name}' if pn!=o.name else o.name;x.grp=w.info(P.original)['grp'] if P.original.type!='EMPTY' else pn
            else:x.name=o.name;x.par=None;x.grp=I['grp']
            cnt[x.name]+=1;c=cnt[x.name];w.grpof[x.name]=x.grp
            x.key=(x.name,c)
            d=ob.data;dp=d.as_pointer() if d else 0
            fr=f if I['deform'] else 0
            if ty=='MESH' and not hasattr(d,'polygons'):w.skipped['空网格']+=1;continue
            if ty=='MESH':
                if q.is_instance and P is not None and P.original==o:x.ptr=('G',o.name,len(d.vertices),dp)   # 几何节点里的网格实例
                else:x.ptr=('O',o.name_full,fr) if len(o.modifiers) or I['deform'] else ('D',o.data.name_full,fr)
                if x.ptr not in w.geo and (x.ptr[0]=='G' or fr):
                    if len(d.polygons)>400000 and x.ptr[0]=='G':w.geo[x.ptr]=None
                    else:w.geo[x.ptr]=None if not len(d.polygons) else Geo(d)
            else:
                x.ptr=('C',o.name_full,fr)
                if x.ptr not in w.geo:
                    w.geo[x.ptr]=geo_of(ob)
            if ty=='MESH' and (x.ptr[0]=='G' or I['gn']):     # 几何节点里给的材质
                sk=('S',)+x.ptr;v=dat.get(sk)
                if v is None:
                    ms=[m.original if m else None for m in d.materials] or I['slots']
                    if x.ptr[0]!='G':
                        for a,t in enumerate(ob.material_slots):
                            if t.link=='OBJECT' and t.material and a<len(ms):ms[a]=t.material.original
                    v=dat[sk]=(ms,[mat_class(m) for m in ms])
                x.slots,x.cls=v
                if all(k=='volume' for k in x.cls):w.skipped['volume']+=1;continue
            b=dat.get(x.ptr)
            if b is None:b=dat[x.ptr]=np.array([ob.bound_box[0][:],ob.bound_box[6][:]],np.float64)
            x.i=len(L);L.append(x);M.append(q.matrix_world.copy());B.append(b)
        w.L=L;n=len(L)
        w.M=np.array([[*r[0],*r[1],*r[2],*r[3]] for r in M],np.float64).reshape(-1,4,4) if n else np.zeros((0,4,4))
        B=np.array(B).reshape(-1,2,3);C=np.stack([np.stack([B[:,a,0],B[:,b,1],B[:,c,2]],1) for a in(0,1) for b in(0,1) for c in(0,1)],1)
        W=np.einsum('nij,nkj->nki',w.M[:,:3,:3],C)+w.M[:,None,:3,3]
        w.lo=W.min(1);w.hi=W.max(1);w.soa=np.concatenate([w.lo.T-1e-4,w.hi.T+1e-4]).astype(np.float32);w.corner=W;w.dim=w.hi-w.lo;w.diag=np.linalg.norm(w.dim,axis=1)
        w.camok=np.array([x.cam for x in L],bool);w.valid=(np.abs(np.linalg.det(w.M[:,:3,:3]))>1e-15)&(w.diag>1e-5)
        if w.nc==2 and n>20000:
            ct=collections.defaultdict(lambda:[0,0.])
            for x in L:
                if x.par is not None:t=ct[(x.par.name,x.ob.name)];t[0]+=1;t[1]=max(t[1],w.diag[x.i])
            for k,(m,d) in ct.items():
                if m>1500 and d<.12:w.dust[k]=m
            w.dustn=sum(w.dust.values())
        w.inv={};old=[k for k in w.geo if k[2] and k[0]!='G' and k[2]!=f or (k[0]=='G' and False)]
        for k in old:del w.geo[k]
        gk=[k for k in w.geo if k[0]=='G']
        if len(gk)>400:
            for k in gk[:-200]:del w.geo[k]
        return dg
    def g(w,x):
        k=x.ptr
        if k not in w.geo:
            o=x.ob
            def src(o=o):return o.evaluated_get(w.dg).data
            me=src();w.geo[k]=(Geo(me,src) if len(me.polygons) else None) if hasattr(me,'polygons') else geo_of(o.evaluated_get(w.dg))
        return w.geo[k]
    def minv(w,i):
        m=w.inv.get(i)
        if m is None:
            a=Matrix(w.M[i].tolist());m=w.inv[i]=(a,a.inverted_safe());
        return m
    def cands(w,O,D,mask):
        """方盒初筛：返回 每条线 -> [(进入距离, 实例号)…]"""
        idx=np.nonzero(mask)[0];X=w.soa[:,idx] if len(idx)<w.soa.shape[1] else w.soa;O=np.asarray(O,np.float32);D=np.asarray(D,np.float32);iv=1/np.where(np.abs(D)<1e-9,np.float32(1e-9),D)
        R=[];st=max(1,min(256,int(1.5e6/max(1,len(idx)))))
        for a in range(0,len(D),st):
            tn=tf=None
            for k in range(3):
                o=O[a:a+st,k:k+1];v=iv[a:a+st,k:k+1];t1=(X[k]-o)*v;t2=(X[k+3]-o)*v;lo=np.minimum(t1,t2);hi=np.maximum(t1,t2)
                if tn is None:tn,tf=lo,hi
                else:np.maximum(tn,lo,tn);np.minimum(tf,hi,tf)
            np.maximum(tn,0,tn);h=tf>=tn-1e-5
            for r in range(len(h)):
                j=np.nonzero(h[r])[0];t=tn[r,j]
                if len(j)>1:k=np.argsort(t);j=j[k];t=t[k]
                R.append(list(zip((t-1e-4).tolist(),idx[j].tolist())))
        return R
    def hit1(w,i,o,d,t0,tmax,through=True):
        """一条线打一个实例，穿过透明材质。返回 (距离, 面号, 世界法线·方向, 位置)"""
        x=w.L[i];g=w.g(x)
        if g is None:return None
        if g.np>1500000:return None
        m,mi=w.minv(i);b=g.bvh();dl=mi.to_3x3()@d;ln=dl.length
        if ln<1e-12:return None
        t=t0
        for _ in range(10):
            p=mi@(o+d*t);L,n,k,ds=b.ray_cast(p,dl,(tmax-t)*ln)
            if L is None:return None
            t+=ds/ln;po=g.poly(k);c=x.cls[min(int(g.mi[po]),len(x.cls)-1)]
            if c=='solid' or not through:return t,po,n.dot(dl)/ln,k,c
            t+=max(1e-5,t*1e-6)
        return None
    def cast(w,o,d,cand,t0=0.,tmax=1e9,skip=(),through=True):
        best=None;bi=-1
        for te,i in cand:
            if te>tmax:break
            if i in skip:continue
            h=w.hit1(i,o,d,t0,tmax,through)
            if h:best=h;bi=i;tmax=h[0]
        return (bi,best) if best else None

# ============ 主流程 ============
def find_take(name):
    """优先用命令行里那份 take.py 所在的目录，再找当前目录，再找仓库"""
    av=sys.argv;c=[av[i+1] for i,x in enumerate(av[:-1]) if x in('-P','--python')]
    P=[os.path.dirname(os.path.abspath(p)) for p in c if os.path.basename(os.path.dirname(os.path.abspath(p)))==name]+[os.path.join(os.getcwd(),'cluster','takes',name)]
    for d in P:
        p=os.path.join(d,'take.json')
        if os.path.exists(p):
            j=json.load(open(p,encoding='utf-8-sig'));j.setdefault('take',name);return j,os.path.normpath(os.path.join(d,'..','..'))
    import tk
    j=tk.take(name);return j,os.path.join(j['root'],'cluster')

class Check:
    def __init__(c,a):
        c.a=a;c.J,c.C=find_take(a.take);c.N=int(c.J.get('frames',0));c.R=Report();c.s=bpy.context.scene;c.notes=[];c.t0=time.time()
        ig=c.J.get('ignore') or [];c.w=World(c.s,[ig] if isinstance(ig,str) else ig)
        cu=c.J.get('cuts') or [];c.cuts=set(cu if isinstance(cu,list) else [cu])
    def left(c):return c.a.budget-(time.time()-c.t0)
    # ---------- 准备 ----------
    def prep(c):
        s=c.s
        for col in [s.collection]+list(s.collection.children_recursive):
            if col is not s.collection and col.hide_viewport!=col.hide_render:col.hide_viewport=col.hide_render
        for o in s.objects:
            an=any(p=='hide_render' for p in anim_paths(o));h=False if an else o.hide_render
            if o.hide_viewport!=h:o.hide_viewport=h
            try:
                if o.hide_get():o.hide_set(False)
            except RuntimeError:pass
            for m in o.modifiers:
                if m.show_viewport!=m.show_render:m.show_viewport=m.show_render
    # ---------- 镜头和会动的东西：逐帧，用只装空物体的临时场景算，不碰重模型 ----------
    def track(c):
        s=c.s;N=c.N;T=bpy.data.scenes.new('__chk');T.render.fps,T.render.fps_base=s.render.fps,s.render.fps_base;T.frame_start,T.frame_end=1,N
        cams=[];mk=[(m.frame,m.camera) for m in s.timeline_markers if m.camera];cams=list(dict.fromkeys([s.camera]+[k for _,k in mk]))
        fo=[]
        for k in cams:
            T.collection.objects.link(k)
            if k.data.dof.focus_object and k.data.dof.focus_object not in fo:fo.append(k.data.dof.focus_object)
        T.camera=s.camera
        for m in s.timeline_markers:
            if m.camera:q=T.timeline_markers.new(m.name,frame=m.frame);q.camera=m.camera
        lights=[o for o in s.objects if o.type=='LIGHT' and (anim_paths(o) or anim_paths(o.data) or anim_paths(getattr(o.data,'node_tree',None)) or o.parent or o.constraints)]
        TR=('location','rotation','scale','delta','matrix','constraints','["')
        an=[]
        for o in s.objects:
            if o in cams:continue
            if any(p.startswith(TR) for p in anim_paths(o)) or (o.constraints and any(not k.mute for k in o.constraints)):an.append(o)
        c.anim=an
        if len(an)>3000:c.notes.append(f'会动的物体有 {len(an)} 个，瞬移只查前 3000 个');an=an[:3000]
        px={}
        for o in fo+an+lights:
            if o.name in px:continue
            e=bpy.data.objects.new('__p',None);T.collection.objects.link(e);k=e.constraints.new('COPY_TRANSFORMS');k.target=o;px[o.name]=e
        for o in lights:T.collection.objects.link(o)
        vl=T.view_layers[0];c.T,c.px,c.vl,c.trk=T,px,vl,an
        hid=[o for o in an if any(p=='hide_render' for p in anim_paths(o))];hidc={o.name:[x for x in fcs(o) if x.data_path=='hide_render'][:1] for o in hid}
        P=np.zeros((N,3));Q=np.zeros((N,3,3));Ln=np.zeros(N);Fd=np.zeros(N);Fs=np.zeros(N);TP=np.zeros((len(an),N,3),np.float32);an_=set(an);rt=[j for j,o in enumerate(an) if not any(q in an_ for q in anc(o))][:500];RM=np.zeros((len(rt),N,3,3),np.float32);c.cam=[None]*N;c.lp={};c.camname=[None]*N
        t=time.time();c.step=1
        def at(f,sub=0.):
            T.frame_set(f,subframe=sub);dg=vl.depsgraph;dg.update();k=T.camera or cams[0];e=k.evaluated_get(dg);M=np.array(e.matrix_world);return dg,k,e,M
        c.at=at
        for f in range(1,N+1):
            dg,k,e,M=at(f);i=f-1;P[i]=M[:3,3];R=M[:3,:3];Q[i]=R/np.maximum(np.linalg.norm(R,axis=0),1e-12);d=e.data;Ln[i]=d.lens if d.type!='ORTHO' else 1e3
            fo_=d.dof.focus_object
            if fo_:
                q=px[k.data.dof.focus_object.name].evaluated_get(dg).matrix_world.translation;Fd[i]=abs(float(np.dot(np.array(q)-P[i],Q[i][:,2])))
            else:Fd[i]=d.dof.focus_distance
            Fs[i]=d.dof.aperture_fstop if d.dof.use_dof else 0
            c.cam[i]=(M,d.lens,d.sensor_width,d.sensor_height,d.sensor_fit,d.shift_x,d.shift_y,d.clip_start,d.type);c.camname[i]=k.name
            for j,o in enumerate(an):TP[j,i]=px[o.name].evaluated_get(dg).matrix_world.translation
            for j,q in enumerate(rt):RM[j,i]=px[an[q].name].evaluated_get(dg).matrix_world.to_3x3()
            for o in lights:
                l=o.evaluated_get(dg);c.lp.setdefault(o.name,[]).append((light_power(l.data),tuple(l.matrix_world.translation),bool(l.hide_render)))
        c.rt,c.RM=rt,RM;c.P,c.Q,c.Ln,c.Fd,c.Fs,c.TP=P,Q,Ln,Fd,Fs,TP;c.hid=hidc;c.ttrack=time.time()-t
        s.frame_set(1)
    def proj(c,f):
        M,ln,sw,sh,fit,sx,sy,clip,ty=c.cam[f-1];r=c.s.render;W,H=r.resolution_x*r.pixel_aspect_x,r.resolution_y*r.pixel_aspect_y
        W,H=(1920,1080) if W<=0 else (W,H);asp=W/H
        fx=ln/sw if fit=='HORIZONTAL' or (fit=='AUTO' and asp>=1) else (ln/sh/asp if fit=='VERTICAL' else ln/sw/asp)
        return M,fx,asp,sx,sy,clip
    def project(c,f,X):
        """世界点 -> (u 0..1 左到右, v 0..1 下到上, 深度)"""
        M,fx,asp,sx,sy,_=c.proj(f);R=c.Q[f-1];p=(np.asarray(X)-M[:3,3])@R;z=-p[...,2];zz=np.where(np.abs(z)<1e-9,1e-9,z)
        return np.stack([.5+p[...,0]/zz*fx-sx,.5+(p[...,1]/zz*fx-sy)*asp,z],-1)
    def rays(c,f,uv):
        M,fx,asp,sx,sy,_=c.proj(f);uv=np.asarray(uv);d=np.stack([(uv[:,0]-.5+sx)/fx,((uv[:,1]-.5)/asp+sy)/fx,-np.ones(len(uv))],1);L=np.linalg.norm(d,axis=1);return (d/L[:,None])@c.Q[f-1].T,1/L
    def inview(c,f,pad=0.,near=True):
        """粗判每个实例的方盒在不在画面里；返回 mask, 屏幕框, 近深度"""
        U=c.project(f,c.w.corner);z=U[...,2];fr=z>1e-4;any_=fr.any(1);al=fr.all(1)
        u=np.where(fr,U[...,0],np.nan);v=np.where(fr,U[...,1],np.nan)
        with np.errstate(all='ignore'):
            import warnings;warnings.simplefilter('ignore');u0,u1,v0,v1=np.nanmin(u,1),np.nanmax(u,1),np.nanmin(v,1),np.nanmax(v,1)
        ok=any_&(~al|((u1>-pad)&(u0<1+pad)&(v1>-pad)&(v0<1+pad)));bx=np.stack([u0,v0,u1,v1],1);bx[~al]=(0,0,1,1);return ok&c.w.valid,bx,z.min(1)
    # ---------- 抽样帧 ----------
    def sample(c):
        n=c.a.samples or min(60,max(30,round(c.N/12)));n=min(n,c.N);c.F=sorted(set(round(1+(c.N-1)*i/max(1,n-1)) for i in range(n)));c.full=len(c.F)
        c.GX,c.GY=(48,27);c.S={};c.near=[];c.vis=collections.defaultdict(lambda:collections.Counter());c.cov=collections.defaultdict(dict);c.surf={};c.wt=collections.Counter();c.mats={};c.movd={};c.prev=None;c.pairs={};c.lightT={};c.noMat={};c.lowp={};c.tex={};c.clipd={};c.inside={};c.crossed={}
        c.static0=None;c.first={}
        ev=[];t1=time.time();i=0;order=list(c.F);full=list(c.F);c.done=[];cost=[]
        # 先走首、中、尾，量一下多慢，再定抽多少
        while order:
            f=order.pop(0);t=time.time();c.one(f);cost.append(time.time()-t);c.done.append(f)
            if len(cost) in(4,7,11,16,22,30,40) and order:
                room=c.left()-c.a.budget*.25;per=np.mean(cost[2:][-6:]);can=max(3,int(room/max(per,1e-3)));al=[x for x in full if x>f]
                if can<len(al):order=[al[q] for q in np.unique(np.round(np.linspace(0,len(al)-1,can)).astype(int))]
                else:order=al
            elif order and c.left()<c.a.budget*.2:order=[order[-1]] if len(order)>1 else order
        c.F=c.done;c.dstep=max(1,(c.N-1)/max(1,len(c.F)-1))
        if len(c.F)<c.full:c.notes.append(f'场景重，为了赶在 {c.a.budget:.0f} 秒内，时刻从 {c.full} 个降到 {len(c.F)} 个')
    def one(c,f):
        w=c.w;w.collect(f);L=w.L;n=len(L);D={};c.S[f]=D
        if not n:D['none']=True;return
        ok,bx,zn=c.inview(f);D['ninst']=n
        M,fx,asp,sx,sy,clip=c.proj(f);o=V(M[:3,3].tolist())
        gx,gy=c.GX,c.GY;uv=np.array([((i+.5)/gx,(j+.5)/gy) for j in range(gy) for i in range(gx)]);dr,cz=c.rays(f,uv);cam=M[:3,3]
        t=time.time();C=w.cands(np.repeat(cam[None],len(dr),0),dr,ok&w.camok);hits=[None]*len(dr);cl=collections.Counter()
        for r in range(len(dr)):
            if not C[r]:continue
            d=V(dr[r].tolist());h=w.cast(o,d,C[r])
            if h and h[1][0]*cz[r]<clip:
                cl[h[0]]+=1;h=w.cast(o,d,C[r],t0=clip/cz[r])
            hits[r]=h
        zc=[h[1][0]*cz[r] for r,h in enumerate(hits) if h and abs(uv[r][0]-.5)<.25 and abs(uv[r][1]-.5)<.25];D['zc']=float(np.median(zc)) if zc else 5.
        D['hits']=1;cnt=collections.Counter(h[0] for h in hits if h);tot=len(dr);D['fill']=sum(cnt.values())/tot
        for i,k in cl.items():
            if k>=2:c.clipd.setdefault(L[i].name,[]).append((f,k/tot))
        # 可见、占比、推主体
        fd=c.Fd[f-1] if c.Fs[f-1] else 0;D['vis']={}
        gw=collections.Counter()
        for r,h in enumerate(hits):
            if not h:continue
            i=h[0];z=h[1][0]*cz[r];u,v=uv[r];wt=math.exp(-((u-.5)**2+((v-.55)*.6)**2)/.045)
            if fd:wt*=.25+math.exp(-(math.log(max(z,1e-3)/max(fd,1e-3))/.18)**2)
            if w.dim[i].max()>7 or w.L[i].kind['ig']:wt*=.03
            gw[L[i].grp]+=wt
        sg=sum(gw.values()) or 1
        for g,x in gw.items():c.wt[g]+=x/sg
        D['top']=max(gw,key=gw.get) if gw else None
        for i,k in cnt.items():
            nm=L[i].name;c.cov[nm][f]=c.cov[nm].get(f,0)+k/tot;D['vis'][i]=k/tot
        # 近景质量
        c.quality(f,hits,uv,dr,cz,cam,fx,bx)
        c.camnear(f,o,ok,clip)
        # 位移：跟上一抽样比，看谁在动
        c.moves(f)
        c.pairs_at(f,ok,bx,zn)
        D['bx']=bx;D['keys']=None
        # 主体照度、遮挡放到 subject() 里另走一遍会贵，这里先把候选存下
        c.subj_at(f,ok)
        D.pop('bx');D.pop('hits')
    def moves(c,f):
        w=c.w;keys=[x.key for x in w.L];A=np.concatenate([w.M[:,:3,:].reshape(-1,12)],1)
        if c.prev:
            pk,pA,pf=c.prev
            if pk==keys:mv=np.abs(A-pA).max(1)
            else:
                ix={k:i for i,k in enumerate(pk)};mv=np.array([np.abs(A[i]-pA[ix[k]]).max() if k in ix else 0. for i,k in enumerate(keys)])
            for i in np.nonzero(mv>2e-4)[0]:c.movd.setdefault(w.L[i].name,[]).append(f)
        c.prev=(keys,A,f)
        for a,b in w.dust:
            nm=f'{a}/{b}' if a!=b else a
            if nm in c.movd:c.movd[nm].append(f)
        for x in w.L:
            if x.kind['deform']:c.movd.setdefault(x.name,[]).append(f)
    # ---------- 近景质量 ----------
    def quality(c,f,hits,uv,dr,cz,cam,fx,bx):
        w=c.w;L=w.L;tot=len(dr);by=collections.defaultdict(list)
        for r,h in enumerate(hits):
            if h:by[h[0]].append(r)
        fs,fd,ln,sw=c.Fs[f-1],c.Fd[f-1],c.cam[f-1][1],c.cam[f-1][2]
        q=None
        def blur(z):
            if not fs or z<=0 or fd<=ln/1000:return 0.
            F=ln/1000;return F*F*abs(z-fd)/(fs*z*max(fd-F,1e-6))/(sw/1000)*FW
        c.blur=blur
        if fs:
            z_=[blur(h[1][0]*cz[r]) for r,h in enumerate(hits) if h]
            if len(z_)>.15*tot:c.S[f]['sharp']=(sum(b<5 for b in z_)/tot,min(z_),fd,float(np.median([h[1][0]*cz[r] for r,h in enumerate(hits) if h])))
        for i,rs in by.items():
            x=L[i];co=len(rs)/tot;g=w.g(x)
            zs=[hits[r][1][0]*cz[r] for r in rs];z=float(np.median(zs));bl=blur(z)
            po=[hits[r][1][1] for r in rs];mids=collections.Counter(min(int(g.mi[p]),len(x.slots)-1) for p in po)
            for m,k in mids.items():
                mt=x.slots[m]
                if is_default(mt):
                    e=c.noMat.setdefault(x.ob.name,[0,f,mt.name if mt else None])
                    if k/tot>e[0]:e[:2]=[k/tot,f]
            if co>=.02 and bl<7:
                den={}
                for r in rs[:: max(1,len(rs)//12)]:
                    p=hits[r][1][1];q=c.density(x,g,p,i,abs(hits[r][1][2]));zz=hits[r][1][0]*cz[r]
                    if q:
                        im,dd=q;den.setdefault(im,[]).append(dd/(fx*FW/zz))
                for im,v in den.items():
                    d=float(np.median(v));sh=co*len(v)/max(1,len(rs[:: max(1,len(rs)//12)]));k=(x.ob.data.name if x.ob.data else x.name,im)
                    e=c.tex.setdefault(k,[9e9,0,f,0,x.name])
                    if d<.7 and (.7-d)*sh>e[3]:e[:]=[d,sh,f,(.7-d)*sh,x.name]
            if co>=.012 and z<2.2 and bl<5 and not x.kind['ig']:c.angular(f,x,g,i,z,fx*FW/z,co,bx[i])
    def density(c,x,g,p,i,cosv):
        """这个面上贴图每米多少像素（取最细的那张颜色/粗糙度图）"""
        m=x.slots[min(int(g.mi[p]),len(x.slots)-1)];ti=tex_info(m)
        if not ti:return None
        w=c.w;S=w.M[i][:3,:3];sc=abs(np.linalg.det(S))**(1/3);best=None
        K=(x.ptr,p);me=None
        for im,co,un,s,box in ti:
            px=(im.size[0]*im.size[1])**.5
            if co=='UV':
                k=('uv',p,un);r=g.extra.get(k)
                if r is None:
                    if g.src is None:return None
                    me=me or g.src();po=me.polygons[p];ul=me.uv_layers.get(un) if un else next((u for u in me.uv_layers if u.active_render),me.uv_layers.active)
                    if ul is None:r=0
                    else:
                        U=[ul.uv[l].vector for l in po.loop_indices];a=0
                        for q in range(len(U)):b,d=U[q],U[(q+1)%len(U)];a+=b[0]*d[1]-d[0]*b[1]
                        vv=g.v[list(po.vertices)]@S.T;n=np.zeros(3)
                        for q in range(1,len(vv)-1):n+=np.cross(vv[q]-vv[0],vv[q+1]-vv[0])
                        A=np.linalg.norm(n);r=(abs(a)/A)**.5 if A>1e-14 else 0
                    g.extra[k]=r
                if r<=0:continue
                d=r*s*px
            elif co=='OBJ':d=s*px/max(sc,1e-9)
            elif co=='WORLD':d=s*px
            elif co=='GEN':d=s*px/max(1e-6,float(np.sort(w.dim[i])[1:].mean()))
            else:continue
            if best is None or d>best[1]:best=(im.name,d)
        return best
    def angular(c,f,x,g,i,z,ppm,co,b):
        """轮廓棱角：圆的东西段数不够（弦高>2.2像素）；方的东西大硬边没倒角"""
        if g.np>60000:return
        w=c.w;S=w.M[i][:3,:3]
        if 'ang' not in g.extra:g.extra['ang']=edge_stats(g)
        E=g.extra['ang']
        if E is None:return
        sc=abs(np.linalg.det(S))**(1/3);th,le,wd,fl=E
        mn=np.sort(np.ptp(g.v,0))*sc
        if mn[1]<.012:return
        # 圆弧：相邻两面夹角 6..50 度，弦高 = 宽/2*tan(角/4)
        r=(th>.10)&(th<.90);sag=wd*sc/2*np.tan(th/4)*ppm;bad=r&(sag>2.2)&(le*sc*ppm>12)
        nm=x.ob.name
        if r.any() and bad.sum()>=6 and le[bad].sum()>.25*le[r].sum():
            v=float(np.percentile(sag[bad],80));e=c.lowp.setdefault(nm,[0,f,'',co,z,g.np])
            if v*co**.5>e[0]:e[:]=[v*co**.5,f,f'圆边是折线，拐角凸出约 {v:.1f} 像素，约 {max(3,round(6.283/np.median(th[bad])))} 段',co,z,g.np]
            return
        if any(m.type=='BEVEL' for m in x.ob.modifiers) or any(has_bevel_node(m) for m in x.slots):return
        h=(th>1.0)&(le*sc*ppm>130)
        if g.np<500 and w.dim[i].max()<2.2 and h.sum()>=3 and mn[0]>.006 and co>.02 and z<1.5:
            e=c.lowp.setdefault(nm,[0,f,'',co,z,g.np]);v=co**.5*.8
            if v>e[0]:e[:]=[v,f,f'{int(h.sum())} 条长边是刀切的直角，没有倒角',co,z,g.np]
    # ---------- 镜头贴着、钻进东西 ----------
    def camnear(c,f,o,ok,clip):
        w=c.w;cam=np.array(o);near=np.nonzero(w.valid&w.camok&(w.lo-.25<cam).all(1)&(w.hi+.25>cam).all(1))[0]
        P=c.P;j=c.F.index(f) if f in c.F else 0
        dirs=c.__dict__.setdefault('_dirs',fib(26));C=None
        for i in near:
            x=w.L[i];g=w.g(x)
            if g is None or g.np>1500000 or x.kind['ig']:continue
            m,mi=w.minv(int(i));q=mi@o;L,n,k,d=g.bvh().find_nearest(q)
            if L is None:continue
            dw=(m@L-o).length;cls=x.cls[min(int(g.mi[g.poly(k)]),len(x.cls)-1)]
            if (w.lo[i]<cam).all() and (w.hi[i]>cam).all() and w.diag[i]<2.5 and cls=='solid':
                bk=0;ds=[]
                for u in dirs:
                    h=w.hit1(int(i),o,u,0,1e3,False)
                    if h and h[2]>0:bk+=1;ds.append(h[0])
                if bk>=24:c.inside.setdefault(x.name,[]).append((f,float(np.median(ds))));continue
            if dw<max(.004,clip*.6) and cls=='solid':c.near.append((f,x.name,dw))
        # 上一抽样到这一抽样之间，镜头路线有没有穿过实心面。跟着车走的，换到车的坐标里比
        F=c.done
        if not F:return
        a=F[-1];gs=collections.defaultdict(list);box=np.array(P[a-1:f]);bl,bh=box.min(0)-.05,box.max(0)+.05
        for x in w.L:
            if not w.camok[x.i] or not w.valid[x.i] or x.kind['ig'] or x.kind['deform']:continue
            r=c.mover(x.par or x.ob)
            if r is None:continue
            if r<0:
                if (w.lo[x.i]<bh).all() and (w.hi[x.i]>bl).all():gs[r].append(x.i)
            elif (w.lo[x.i]-.3<cam).all() and (w.hi[x.i]+.3>cam).all():gs[r].append(x.i)
        for r,I in gs.items():
            seg=np.array(P[a-1:f])
            if r>=0:
                if len(gs)>12 and len(I)<3:continue
                j=c.rt[r];A=c.RM[r].astype(float);t=c.TP[j].astype(float)
                try:seg=np.stack([A[f-1]@np.linalg.solve(A[q],P[q]-t[q])+t[f-1] for q in range(a-1,f)])
                except np.linalg.LinAlgError:continue
            mask=np.zeros(len(w.L),bool);mask[I]=True
            for q in range(len(seg)-1):
                if (a+q+1) in c.cuts:continue
                d=seg[q+1]-seg[q];l=np.linalg.norm(d)
                if l<1e-6 or l>1.5:continue
                C=[(t_,i) for t_,i in w.cands(seg[q][None],(d/l)[None],mask)[0] if t_<=l and not (SOFT.search(w.L[i].name.split('/')[-1]) and w.diag[i]<.4)]
                h=w.cast(V(seg[q].tolist()),V((d/l).tolist()),C,0,l) if C else None
                if h:c.crossed.setdefault(w.L[h[0]].name,[]).append(a+q+1)
    def mover(c,o):
        """-1 不动；0 以上是会动的根（c.rt 里的序号）；None 自己另外在动，说不准"""
        m=c.__dict__.setdefault('_mv',{})
        if o.name in m:return m[o.name]
        if not hasattr(c,'_mr'):
            c._mr={};c._ma=set()
            for j,q in enumerate(c.trk):
                if np.ptp(c.TP[j],0).max()>1e-3:c._ma.add(q.name)
            for k,j in enumerate(c.rt):
                if np.ptp(c.TP[j],0).max()>1e-3 or np.ptp(c.RM[k],0).max()>1e-3:c._mr[c.trk[j].name]=k;c._ma.add(c.trk[j].name)
            c._an={q.name for q in c.anim}
        ch=[q.name for q in [o,*anc(o)] if q.name in c._an]
        mv=[n for n in ch if n in c._ma]
        r=-1 if not mv and len(ch)==0 else None if len(ch)!=1 else (c._mr.get(ch[0]) if mv else None if ch[0] not in c._mr and ch[0] in c._ma else -1)
        m[o.name]=r;return r
    # ---------- 穿模 ----------
    def pairs_at(c,f,ok,bx,zn):
        w=c.w;L=w.L;vis=c.S[f]['vis'];t=time.time();first=not c.pairs.get('_init')
        cand=[i for i,k in vis.items() if zn[i]<9 and w.g(L[i]) is not None and 'solid' in L[i].cls and .012<w.diag[i] and not L[i].kind['ig'] and L[i].kind['kind']=='mesh']
        # 屏幕上太小的不查
        cand=[i for i in cand if (bx[i,2]-bx[i,0])*FW>24 or (bx[i,3]-bx[i,1])*FH>24]
        cand.sort(key=lambda i:-vis[i]);cand=cand[:140]
        if len(cand)<2:return
        I=np.array(cand);lo,hi=w.lo[I],w.hi[I]
        ov=(np.minimum(hi[:,None],hi[None])-np.maximum(lo[:,None],lo[None])).min(2);A,B=np.nonzero(np.triu(ov>.003,1))
        todo=[]
        for a,b in zip(A,B):
            i,j=int(I[a]),int(I[b]);x,y=L[i],L[j]
            if x.grp==y.grp or related(x,y):continue
            mv=(x.name in c.movd) or (y.name in c.movd);k=tuple(sorted((x.name,y.name)));p=c.pairs.get(k)
            if p and not mv and p['n']>=1:p['F'].append(f) if p['d']>0 else None;continue
            rel=(w.minv(i)[1]@w.minv(j)[0]);todo.append((0 if mv else 1,-ov[a,b],i,j,k,mv,rel))
        todo.sort(key=lambda t:t[:2]);lim=max(.25,c.a.budget*.3/max(1,c.full))
        for _,_,i,j,k,mv,rel in todo:
            if time.time()-t>lim*(4 if first else 1):c.pcut=True;break
            p=c.pairs.setdefault(k,dict(n=0,d=0,F=[],ds=[],mv=False,f=f,rel=None,chg=False,new=f!=c.F[0]))
            rl=np.array(rel)
            if p['rel'] is not None:
                if np.abs(rl-p['rel']).max()<3e-4:
                    p['n']+=1
                    if p['ds'] and p['ds'][-1][1]>0:p['F'].append(f);p['ds'].append((f,p['ds'][-1][1]))
                    else:p['ds'].append((f,0))
                    continue
                p['chg']=True
            p['rel']=rl;r=penetrate(w,i,j);d=0
            if r:
                d,pt,sm=r;u=c.project(f,pt)
                seen=-.02<u[0]<1.02 and -.02<u[1]<1.02 and u[2]>0
                if seen:
                    cv=np.array(c.cam[f-1][0])[:3,3];dd=pt-cv;l=np.linalg.norm(dd);C=w.cands(cv[None],(dd/l)[None],w.valid&w.camok&ok)[0];h=w.cast(V(cv.tolist()),V((dd/l).tolist()),C,0,l,skip=(i,j));seen=not h or h[1][0]>l-.03
                if not seen:p['n']+=1;p['ds'].append((f,0));p['hid']=True;continue
                if d>p['d']:p.update(d=d,f=f,sm=sm,px=d*c.proj(f)[1]*FW/u[2],big=float(max(w.dim[i].max(),w.dim[j].max())),stick=any(q[2]>2.5*q[1] and d<.45*q[2] for q in(np.sort(w.dim[i]),np.sort(w.dim[j]))),ij=(L[i].name,L[j].name))
                p['F'].append(f)
            p['n']+=1;p['ds'].append((f,d));p['mv']|=mv
        c.pairs['_init']=dict(n=0)
    # ---------- 主体 ----------
    def subj_at(c,f,ok):
        """给每个有希望当主体的装配存一份：屏幕框、可见比例、照度。指定了主体就只算它"""
        w=c.w;D=c.S[f]
        pat=c.pat
        if pat:sets={'*':[x.i for x in w.L if match(x,pat)]}
        else:
            top=list(dict.fromkeys(([D['top']] if D.get('top') else [])+[g for g,_ in c.wt.most_common(2)]));sets={g:[x.i for x in w.L if x.grp==g] for g in top}
        D['subj']={}
        for g,I in sets.items():
            I=[i for i in I if w.valid[i]]
            if I:D['subj'][g]=c.measure(f,I,ok,24 if pat else 12,pat or not D['subj'])
            elif pat:D['subj'][g]=None
    def measure(c,f,I,ok,K,lt=True):
        w=c.w;I=sorted(I,key=lambda i:-w.diag[i])[:80];pts=[];nor=[];own=[];rs=np.random.RandomState(f)
        for i in I:
            g=w.g(w.L[i])
            if g is None:continue
            n=len(g.v);k=200 if len(I)<8 else 60
            if g.np<1500:       # 面少的在面上撒点，顶点不够看
                t=g.tris();q=g.v[t];ar=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)+1e-12;j=rs.choice(len(t),k,p=ar/ar.sum());r=rs.rand(k,2);r=np.where(r.sum(1,keepdims=True)>1,1-r,r);v=q[j,0]+(q[j,1]-q[j,0])*r[:,:1]+(q[j,2]-q[j,0])*r[:,1:]
                if n<=200:v=np.concatenate([v,g.v])
            else:v=g.v[rs.choice(n,min(n,k),False)]
            v=v@w.M[i][:3,:3].T+w.M[i][:3,3];pts.append(v)
        if not pts:return None
        X=np.concatenate(pts);U=c.project(f,X);fr=U[:,2]>1e-3
        if not fr.any():return dict(out=1.,vis=0,area=0,box=None,z=0,by={},ev=None,I=len(I))
        u=U[fr];b=[u[:,0].min(),u[:,1].min(),u[:,0].max(),u[:,1].max()];q=[max(0,b[0]),max(0,b[1]),min(1,b[2]),min(1,b[3])];ar=max(0,q[2]-q[0])*max(0,q[3]-q[1]);inn=fr&(U[:,0]>0)&(U[:,0]<1)&(U[:,1]>0)&(U[:,1]<1);low=fr&(U[:,1]<.2)&(U[:,1]>0)&(U[:,0]>0)&(U[:,0]<1)
        r=dict(out=1-inn.mean(),area=ar,box=[float(x) for x in b],low=float(low.sum()/max(1,inn.sum())),z=float(np.median(U[fr,2])),I=len(I),c=X.mean(0).tolist(),vis=0.,by={},ev=None)
        if not inn.any():return r
        # 朝主体表面打线：在屏幕上落在画内的面上取点
        cam=c.cam[f-1][0][:3,3];Is=set(I);P=X[inn];P=P[rs.permutation(len(P))[:K*2]];d=P-cam;l=np.linalg.norm(d,axis=1);d/=l[:,None]
        C=w.cands(np.repeat(cam[None],len(P),0),d,ok&w.camok);o=V(cam.tolist());vi=tot=0;by=collections.Counter();lit=[];zs=[];fw=V(c.Q[f-1][:,2].tolist());clip=c.cam[f-1][7]
        for a in range(len(P)):
            if tot>=K:break
            dv=V(d[a].tolist());own=None
            for te,i in C[a]:
                if i in Is:
                    h=w.hit1(i,o,dv,clip,l[a]*1.5+1,False)
                    if h and (own is None or h[0]<own[1][0]):own=(i,h)
            if own is None:continue
            tot+=1;zs.append(own[1][0]*float(-dv@fw));h=w.cast(o,dv,[q for q in C[a] if q[1] not in Is],clip,own[1][0]-.002)
            if h:by[w.L[h[0]].name]+=1
            else:
                vi+=1
                if len(lit)<9:lit.append((cam+d[a]*own[1][0],own))
        if tot:r['vis']=vi/tot;r['by']={k:v/tot for k,v in by.most_common(3)}
        r['nray']=tot;r['zs']=zs
        if lit and lt:r['ev']=c.light_at(f,lit,cam)
        return r
    # ---------- 光 ----------
    def emitters(c):
        """自发光大面：每抽样时刻列一次（位置、面积、亮度）"""
        w=c.w
        if getattr(c,'_ef',None)==w.f:return c._e
        E=[]
        for x in w.L:
            em=max(emission(m) for m in x.slots) if x.slots else 0
            if em<=.05 or w.dim[x.i].max()>60:continue
            g=w.g(x)
            if g is None:continue
            if 'area' not in g.extra:
                if g.np>300000:g.extra['area']=None
                else:
                    t=g.tris();a=np.linalg.norm(np.cross(g.v[t[:,1]]-g.v[t[:,0]],g.v[t[:,2]]-g.v[t[:,0]]),axis=1)/2;g.extra['area']=np.bincount(g.mi[g._tp],a,minlength=max(1,len(x.slots)))
            A=g.extra['area']
            if A is None:continue
            s=abs(np.linalg.det(w.M[x.i][:3,:3]))**(2/3);p=sum(emission(m)*A[k]*s for k,m in enumerate(x.slots) if k<len(A))*math.pi
            if p>.02:E.append((p,(w.lo[x.i]+w.hi[x.i])/2,x.i))
        E.sort(key=lambda e:-e[0]);c._ef,c._e=w.f,E[:25];return c._e
    def light_at(c,f,lit,cam):
        w=c.w;Es=[];top=collections.Counter();mask=w.valid
        W=world_light(c.s);ex=2**c.s.view_settings.exposure
        for P,(i,h) in lit:
            # 法线：翻向镜头
            g=w.g(w.L[i]);tr=g.v[g._tri[h[3]]]@w.M[i][:3,:3].T;n=np.cross(tr[1]-tr[0],tr[2]-tr[0]);n/=max(np.linalg.norm(n),1e-15)
            if n@(cam-P)<0:n=-n
            P=P+n*.002;e=0.;S=[]
            for o,M in w.lights:
                d=o.data;pw=light_power(o.evaluated_get(w.dg).data)
                if pw<=0:continue
                ax=-M[:3,2]/max(np.linalg.norm(M[:3,2]),1e-12)
                if d.type=='SUN':L=-ax;r=200.;v=pw*max(0,n@L)
                else:
                    q=M[:3,3]-P;r=np.linalg.norm(q)
                    if r<1e-4:continue
                    L=q/r;v=pw*max(0,n@L)/(4*math.pi*r*r);ca=-(L@ax)*-1 if False else float(-L@ax)
                    if d.type=='AREA':
                        sz=max(d.size,d.size_y if d.shape in('RECTANGLE','ELLIPSE') else d.size)*np.linalg.norm(M[:3,0]);v=pw*max(0,n@L)*max(0,ca)/(math.pi*(r*r+sz*sz/4))
                        if d.spread<3.1 and ca<math.cos(min(1.57,d.spread/2)):v=0
                    if d.type=='SPOT' and ca<math.cos(d.spot_size/2):v=0
                if v>0:S.append((v,L,r,o.name,d.use_shadow))
            for p,q0,ei in c.emitters():
                if ei==i:continue
                q=q0-P;r=np.linalg.norm(q);R=w.diag[ei]/2
                if r<1e-4:continue
                L=q/r;v=p*max(0,n@L)/(4*math.pi*(r*r+R*R));S.append((v,L,max(0,r-R-.01),w.L[ei].name,True))
            S.sort(key=lambda s:-s[0]);tot=sum(s[0] for s in S) or 1;k=0
            for v,L,r,nm,sh in S[:10]:
                if v<tot*.02 and k>1:e+=v*.5;continue
                k+=1
                if sh:
                    C=w.cands(P[None],L[None],mask)[0];C=[q for q in C if w.L[q[1]].kind['vt'] and w.L[q[1]].name!=nm]
                    if w.cast(V(P.tolist()),V(L.tolist()),C,.002,r-.02):continue
                e+=v;top[nm]+=v
            sky=0
            if W>0:
                vis=0
                for u in fib(8):
                    U=np.array(u)
                    if U@n<0:U=-U
                    C=w.cands(P[None],U[None],mask)[0]
                    if not w.cast(V(P.tolist()),V(U.tolist()),C,.002,200):vis+=1
                sky=math.pi*W*vis/8
                if sky>0:top['世界光']+=sky
            Es.append(e+sky)
        E=float(np.mean(Es));return dict(E=E,ev=math.log2(max(E*ex/math.pi,2**-13)),top=[k for k,_ in top.most_common(2)])

# ---------- 几何函数 ----------
_fib={}
def fib(n):
    if n not in _fib:
        g=math.pi*(3-5**.5);_fib[n]=[V((math.cos(g*i)*(1-(1-2*(i+.5)/n)**2)**.5,math.sin(g*i)*(1-(1-2*(i+.5)/n)**2)**.5,1-2*(i+.5)/n)) for i in range(n)]
    return _fib[n]
def light_power(d):
    p=d.energy*2**getattr(d,'exposure',0.);col=d.color;p*=(col[0]*.2126+col[1]*.7152+col[2]*.0722)
    if d.type=='AREA' and not getattr(d,'normalize',True):p*=d.size*(d.size_y if d.shape in('RECTANGLE','ELLIPSE') else d.size)
    try:
        if d.use_nodes and d.node_tree:
            n=next((n for n in d.node_tree.nodes if n.bl_idname=='ShaderNodeEmission'),None)
            if n and not n.inputs['Strength'].is_linked:p*=n.inputs['Strength'].default_value
    except Exception:pass
    return p
def world_light(s):
    w=s.world
    if not w:return 0.
    try:
        t=w.node_tree;b=next((n for n in t.nodes if n.bl_idname=='ShaderNodeBackground' and n.outputs[0].is_linked),None)
        if not b:return 0.
        return const_col(b.inputs['Color'])*const_col(b.inputs['Strength'])
    except Exception:return 0.
def edge_stats(g):
    """每条两面共边：夹角、长度、两面中心距（垂直于边的宽）、是否平直着色"""
    try:
        t=g.tris();v=g.v.astype(np.float64);p=g._tp;n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);A=np.linalg.norm(n,axis=1);n/=np.maximum(A,1e-18)[:,None]
        # 位置相同的点并起来，免得拆开的面漏算
        _,q=np.unique(np.round(v/max(g.diag,1e-9)*2e5).astype(np.int64),axis=0,return_inverse=True);q=q.reshape(-1);tt=q[t]
        e=np.concatenate([tt[:,[0,1]],tt[:,[1,2]],tt[:,[2,0]]]);oe=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);ti=np.tile(np.arange(len(t)),3);es=np.sort(e,1);k=es[:,0].astype(np.int64)*(q.max()+1)+es[:,1];o=np.argsort(k,kind='stable');k=k[o];s=np.nonzero((k[1:]==k[:-1]))[0]
        a,b=o[s],o[s+1];ta,tb=ti[a],ti[b];ok=(p[ta]!=p[tb])&(A[ta]>1e-16)&(A[tb]>1e-16);a,ta,tb=a[ok],ta[ok],tb[ok]
        if not len(a):return None
        th=np.arccos(np.clip((n[ta]*n[tb]).sum(1),-1,1));E0,E1=v[oe[a,0]],v[oe[a,1]];ev=E1-E0;le=np.linalg.norm(ev,axis=1);ed=ev/np.maximum(le,1e-12)[:,None]
        def hgt(tr):  # 三角形在垂直于边方向的高
            d=v[t[tr]]-E0[:,None];d-=np.einsum('nij,nj->ni',d,ed)[...,None]*ed[:,None];return np.linalg.norm(d,axis=2).max(1)
        return th,le,np.minimum(hgt(ta),hgt(tb)),None
    except Exception:return None
def match(x,pat):
    o=x.ob;names=[x.name,o.name];p=o
    while p.parent:p=p.parent;names.append(p.name)
    if x.par:
        p=x.par;names.append(p.name)
        while p.parent:p=p.parent;names.append(p.name)
    return any(fnmatch.fnmatchcase(n.lower(),q.lower()) for n in names for q in pat)
STEM=re.compile(r'[\d._\-+ ]+$')
def stem(n):
    n=n.split('/')[-1];n=re.sub(r'\.\d+$','',n);m=re.match(r'[A-Za-z]{2,}|[\u4e00-\u9fff]{2}',n);return (re.split(r'[_\-. ]',n)[0] if re.search(r'[_\-. ]',n) else STEM.sub('',n)) or n
def related(x,y):
    """本来就是一件东西的两块：同名前缀、同一个集合实例、互为父子"""
    a,b=stem(x.name),stem(y.name)
    if a==b and len(a)>1:return True
    ax={x.ob.name}|{p.name for p in anc(x.ob)};bx={y.ob.name}|{p.name for p in anc(y.ob)}
    if x.ob.name in bx or y.ob.name in ax:return True
    return False
def anc(o):
    while o.parent:o=o.parent;yield o
def penetrate(w,i,j):
    """真三角面相交。返回 (深度米, 位置, 较小物体尺寸) 或 None"""
    gi,gj=w.g(w.L[i]),w.g(w.L[j]);lo=np.maximum(w.lo[i],w.lo[j])-.002;hi=np.minimum(w.hi[i],w.hi[j])+.002
    def part(k,g):
        if g.np>1200000:return None
        t=g.tris()
        if 'tb' not in g.extra:
            v=g.v;A=[];
            for q in range(3):x=v[:,q];a,b,d=x[t[:,0]],x[t[:,1]],x[t[:,2]];A+=[np.minimum(np.minimum(a,b),d),np.maximum(np.maximum(a,b),d)]
            g.extra['tb']=A
        A=g.extra['tb'];mi=w.minv(k)[1];cs=np.array([mi@V((x,y,z)) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]);l0,h0=cs.min(0),cs.max(0);m=np.ones(len(t),bool)
        for q in range(3):m&=(A[2*q]<=h0[q])&(A[2*q+1]>=l0[q])
        # 透明面不算
        cl=np.array([c=='solid' for c in w.L[k].cls])
        if not cl.all():m&=cl[np.minimum(g.mi[g._tp],len(cl)-1)]
        ix=np.nonzero(m)[0];v=None
        if len(ix)>30000 or not len(ix):return None
        u,q=np.unique(t[ix],return_inverse=True);return g.v[u]@w.M[k][:3,:3].T+w.M[k][:3,3],q.reshape(-1,3)
    A=part(i,gi);B=part(j,gj) if A else None
    if not A or not B:return None
    ta=BVHTree.FromPolygons(A[0].tolist(),A[1].tolist(),all_triangles=True);tb=BVHTree.FromPolygons(B[0].tolist(),B[1].tolist(),all_triangles=True);ov=ta.overlap(tb)
    if not ov:return None
    # 深度：一方的点落在另一方里面多深（用三个方向数穿面次数判内外）
    def inside(vs,k):
        g=w.g(w.L[k]);b=g.bvh();m,mi=w.minv(k);best=(0,None);vs=vs[((vs>lo)&(vs<hi)).all(1)]
        if len(vs)>160:vs=vs[np.linspace(0,len(vs)-1,160).astype(int)]
        for p in vs:
            q=mi@V(p.tolist());L,n,_,d=b.find_nearest(q)
            if L is None:continue
            dw=(m@L-V(p.tolist())).length
            if dw<=best[0]:continue
            odd=0
            for u in((.13,.21,.97),(-.88,.33,.34),(.41,-.9,-.12)):
                o=q.copy();c=0;u=V(u)
                while c<40:
                    h=b.ray_cast(o,u)
                    if h[0] is None:break
                    c+=1;o=h[0]+u*max(1e-6,g.diag*1e-6)
                odd+=c%2
            if odd>=3:best=(dw,p)
        return best
    # 补点：相交处的三角面中心也试
    ia=sorted({a for a,_ in ov});ib=sorted({b for _,b in ov})
    def sub(X,ix):return np.concatenate([X[0][np.unique(X[1][ix])],X[0][X[1][ix]].mean(1)])
    d1=inside(np.concatenate([A[0][:4000],sub(A,ia[:400])]),j);d2=inside(np.concatenate([B[0][:4000],sub(B,ib[:400])]),i);d=max(d1,d2,key=lambda q:q[0])
    if d[1] is None:return None
    sm=float(min(np.sort(w.dim[i])[1],np.sort(w.dim[j])[1]));cpt=A[0][A[1][ia]].mean((0,1));return float(d[0]),np.asarray(cpt),sm

# ============ 汇总各项 ============
def hanzi(s):
    s=re.sub(r'[\s，。；：、！？“”‘’《》（）…—,.!?;:"\'()\-｜|]+',' ',s or '');return len(re.findall(r'[\u3400-\u9fff]',s))+len(re.findall(r"[A-Za-z0-9.\-]+",s))
def px_of(c,i,v,z):return float(np.linalg.norm(v))/max(z,.02)*c.proj(i+1)[1]*FW
def carrier(c):
    """画面中央主要是哪件会走的东西（车）；返回相机相对它的位置和朝向"""
    if not c.wt:return None
    g=max(c.wt,key=lambda k:c.wt[k]);T=c.trk
    if c.wt[g]/max(1,len(c.F))<.3:
        own=collections.Counter()
        for n,v in c.cov.items():own[n]+=sum(v.values())
        g=own.most_common(1)[0][0].split('/')[0]
    names={g}
    o=bpy.data.objects.get(g)
    if o is None:o=next((x for x in c.s.objects if c.w.grpc is not None and c.w.group(x)==g),None)
    if o is None:return None
    names={o.name}|{p.name for p in anc(o)}
    for k,j in enumerate(c.rt):
        if T[j].name in names:
            A=c.RM[k].astype(float);A=A/np.maximum(np.linalg.norm(A,axis=1,keepdims=True),1e-9);t=c.TP[j].astype(float)
            if np.linalg.norm(np.diff(t,axis=0),axis=1).max()<1e-5:return None
            Pr=np.einsum('nji,nj->ni',A,c.P-t);sp=lambda X:np.median(np.linalg.norm(np.diff(X,axis=0),axis=1))
            if sp(Pr)>.4*sp(c.P):return None      # 没有跟着它走
            return Pr,np.einsum('nji,njk->nik',A,c.Q),T[j].name
    return None
def rates(P,Q,zf,ppr):
    N=len(P);dp=np.diff(P,axis=0);rv=np.zeros((N-1,3))
    for i in range(N-1):
        q=Matrix((Q[i].T@Q[i+1]).tolist()).to_quaternion();q=q if q.w>=0 else -q;rv[i]=np.array(q.axis)*q.angle if q.angle>1e-9 else 0
    return dp,rv,dp/zf[:-1,None]*ppr[:-1,None],rv*ppr[:-1,None]
def camera(c):
    R=c.R;N=c.N;s=c.s;P,Q=c.P,c.Q;fps=s.render.fps/s.render.fps_base;bad=~np.isfinite(P).all(1)
    if bad.any():R.add(MUST,'镜头',f'第{spans((np.nonzero(bad)[0]+1).tolist())}帧机位是坏值（NaN）',9);return
    # 参照距离：抽样时刻画面中央深度
    zf=np.interp(np.arange(1,N+1),c.F,[c.S[f].get('zc',3.) for f in c.F]) if c.F else np.full(N,3.)
    if N<4:return
    zf=np.log(np.maximum(zf,.25));kz=np.exp(-.5*(np.arange(-45,46)/15)**2);zf=np.exp(np.convolve(np.pad(zf,45,mode='edge'),kz/kz.sum(),'valid'));ppr=np.array([c.proj(i+1)[1]*FW for i in range(N)]);dp,rv,pxv,pxr=rates(P,Q,zf,ppr);sp=np.linalg.norm(dp,axis=1)*fps;an=np.degrees(np.linalg.norm(rv,axis=1))*fps
    for f in c.cuts:sp[max(0,f-2):f-1]=0;an[max(0,f-2):f-1]=0
    R.add(DATA,'镜头',f'速度 中位 {fmt(np.median(sp))} 最大 {fmt(sp.max())} 米/秒（第{int(sp.argmax())+1}帧）；转动 中位 {fmt(np.median(an))} 最大 {fmt(an.max())} 度/秒（第{int(an.argmax())+1}帧）；焦距 {c.Ln.min():.0f}–{c.Ln.max():.0f} 毫米；首帧 {fmt(sp[0])} 米/秒、尾帧 {fmt(sp[-1])} 米/秒')
    # 突跳：一帧内猛地跳开又恢复原速 = 位置跳；速度突然换档 = 起停没缓
    ca=carrier(c);pv2=pr2=None
    AC=lambda U,nm:np.diff(U,axis=0)*(ppr[1:-1,None]/(zf[1:-1,None] if nm=='位置' else 1))      # 加速度，像素/帧²
    if ca:dp2,rv2,pv2,pr2=rates(ca[0],ca[1],zf,ppr);R.add(DATA,'镜头',f'镜头跟着 {short(ca[2])} 走，抖动和突跳按相对它来算')
    calm=lambda f,nm:ca is not None and np.abs(AC(dp2 if nm=='位置' else rv2,nm)[max(0,f-5):f+1]).max(initial=0)<8
    jump=[];kick=[]
    for nm,D,unit in(('位置',pxv,dp),('转角',pxr,rv)):
        a=AC(unit,nm);A=np.linalg.norm(a,axis=1);n=len(A)
        for i in range(n):
            lo,hi=max(0,i-9),min(n,i+10);w=np.concatenate([A[lo:max(lo,i-2)],A[i+3:hi]]);med=np.median(w) if len(w) else 0
            tail=max(np.median(A[i+4:i+10]) if len(A[i+4:i+10]) else 0,np.median(A[max(0,i-8):max(0,i-2)]) if i>3 else 0)
            if tail>.25*A[i]:continue      # 一直在抖，不是跳
            if i+1<n and min(A[i],A[i+1])>9*med+12 and a[i]@a[i+1]<-.5*A[i]*A[i+1]:
                jump.append((i+3,nm,min(A[i],A[i+1]),np.linalg.norm(unit[i+1]-(unit[i]))))    # 第 i+3 帧落到新位置（1 起）
            elif A[i]>12*med+14 and (i==0 or A[i-1]<.35*A[i]) and (i+1>=n or A[i+1]<.35*A[i]):kick.append((i+2,nm,A[i]))
    A_={n:np.linalg.norm(AC(D,n),axis=1) for n,D in(('位置',dp),('转角',rv))}
    def lone(f,n,px):      # 小幅的，后面要真的安静下来才算跳，不然是在抖
        t=A_[n][f+1:f+9];return px>150 or not len(t) or np.median(t)<.1*px
    jump=[x for x in jump if not calm(x[0],x[1]) and lone(*x[:3])];kick=[x for x in kick if not calm(x[0],x[1])]
    J=[]
    for x in sorted(jump):
        if any(f in c.cuts for f in(x[0]-1,x[0],x[0]+1)):continue
        if J and x[0]-J[-1][-1][0]<=2:J[-1].append(x)
        else:J.append([x])
    st=[]
    for g in J:
        m=max(g,key=lambda x:x[2]);f=g[0][0];t='、'.join(dict.fromkeys(f"{n} {v:.3g} {'米' if n=='位置' else '弧度'}" for _,n,_,v in sorted(g,key=lambda x:-x[2])[:2]));back=len({x[0] for x in g if x[1]==m[1]})>1
        if back or m[2]<=150:R.add(MUST if m[2]>50 else LOOK,'镜头',f'第{f}帧镜头一帧突跳：{t}（画面上约 {m[2]:.0f} 像素）{"，下一帧又跳回来，多半是一个坏关键帧" if back else ""}。查这一帧前后的关键帧；故意换位置就在 take.json 写 "cuts":[{f}]',5+min(4,m[2]/50),frames=[f])
        else:st.append((f,t,m[2]))
    if st:R.add(MUST,'镜头',f'镜头一帧换了位置，像剪了一刀：'+'；'.join(f'第{f}帧（{t}，约 {q:.0f} 像素）' for f,t,q in st[:5])+(f' 等 {len(st)} 处' if len(st)>5 else '')+f'。不是故意的就把前后关键帧接顺；是故意的剪辑点，在 take.json 写 "cuts":{json.dumps(sorted(c.cuts|{x[0] for x in st}))}',6,frames=[x[0] for x in st[:8]])
    jf={f for f,*_ in jump};c.brk=c.cuts|jf
    an2=an.copy()
    for f in c.brk:an2[max(0,f-3):f+1]=0
    fa=[i+1 for i in np.nonzero(an2>150)[0]]
    if len(fa)>3:R.add(LOOK,'镜头',f'甩得太快：第{spans(fa)}帧超过 150 度/秒（最快 {an2.max():.0f}，第{int(an2.argmax())+1}帧），画面全糊。不是故意的甩镜就放慢到 60 以内',2,frames=[int(an2.argmax())+1])
    k=[(f,nm,px) for f,nm,px in kick if f not in c.cuts and f+1 not in c.cuts and f-1 not in c.cuts and not any(abs(f-g)<4 for g in jf)]
    if k:
        k.sort(key=lambda x:-x[2]);R.add(LOOK,'镜头',f'镜头在第{"、".join(str(x[0]) for x in k[:6])}帧速度突然换档（最猛一次 {k[0][2]:.0f} 像素/帧），起停没有缓。把关键帧改成缓入缓出；要是撞击、颠簸就不用管',1+min(3,k[0][2]/30),frames=[x[0] for x in k[:8]])
    l=np.log(np.maximum(c.Ln,1e-3));dl=np.diff(l);fd=np.log(np.maximum(c.Fd,1e-3));df=np.diff(fd)
    for d,nm,arr,th,lv in((dl,'焦距',c.Ln,.03,MUST),(df,'对焦距离',c.Fd,.3,LOOK)):
        if nm=='对焦距离' and not (c.Fs>0).any():continue
        for i in range(len(d)):
            nb=np.abs(np.concatenate([d[max(0,i-3):i],d[i+1:i+4]]));f=i+2
            if not {f-1,f,f+1}&c.brk and abs(d[i])>th and abs(d[i])>4*(nb.max() if len(nb) else 0) and f not in c.cuts and f not in jf:R.add(lv,'镜头',f'第{f}帧{nm}一帧从 {arr[i]:.3g} 跳到 {arr[i+1]:.3g}{"毫米" if nm=="焦距" else "米"}。改成十几帧移过去'+('' if nm=='焦距' else '；对焦物体在这一帧换了位置也会这样'),3,frames=[f])
    # 焦点来回抽：旧对焦键没清干净时，焦点每隔几帧跳一下
    if (c.Fs>0).any():
        ext=[(0,fd[0])];dr=0
        for i in range(1,N):
            if i+1 in c.brk or i in c.brk:ext+=[None,(i,fd[i])];dr=0;continue
            e=ext[-1];x=fd[i]-e[1]
            if dr==0:
                if abs(x)>.025:dr=1 if x>0 else -1;ext.append((i,fd[i]))
            elif x*dr>0:ext[-1]=(i,fd[i])
            elif abs(x)>.025:dr=-dr;ext.append((i,fd[i]))
        q=[(b[0]+1,abs(b[1]-a[1]),b[0]-a[0]) for o,a,b in zip(ext,ext[1:],ext[2:]) if o and a and b and b[0]-a[0]<=12]
        if len(q)>=3:
            m=max(q,key=lambda x:x[1]);R.add(MUST if len(q)>=5 and m[1]>.04 and np.mean([x[2] for x in q])<=7 else LOOK,'镜头',f'焦点来回抽：第{q[0][0]}–{q[-1][0]}帧之间反复 {len(q)} 次，平均每 {np.mean([x[2] for x in q]):.0f} 帧一次，最大一次 {(math.exp(m[1])-1)*100:.0f}%（第{m[0]}帧）。多半是旧的对焦关键帧没清：先 cam.data.animation_data_clear()（会连焦距动画一起清）再调 look.camera，或重取最新 look.py',4+min(3,m[1]*10),frames=[x[0] for x in q[:8]])
    if len(set(c.camname))>1:R.add(LOOK,'镜头',f'这一镜里换了机位（{"、".join(dict.fromkeys(c.camname))}），一镜到底的话应该只有一台',2)
    # 停住
    mv=np.linalg.norm(pxv,axis=1)+np.linalg.norm(pxr,axis=1)+np.abs(dl)*FW/2;sl=mv<.06;m=int(.7*fps);i=0;st=[]
    while i<len(sl):
        if sl[i]:
            j=i
            while j<len(sl) and sl[j]:j+=1
            if j-i>m:st.append((i+1,j+1))
            i=j
        else:i+=1
    if st:
        t=sum(b-a for a,b in st);lv=LOOK if c.J.get('still') else (MUST if t/fps>1.5 or t>.5*N else LOOK)
        R.add(lv,'镜头',f'镜头停住不动：第{"、".join(f"{a}-{b}" for a,b in st[:4])}帧，共 {t/fps:.1f} 秒。让它继续慢走，或加一点手持轻晃（故意停就写 "still":true）',4 if lv==MUST else 2,frames=[a for a,b in st])
    # 抖动：减去平滑后的路线
    if N>40:
        k=np.exp(-.5*(np.arange(-24,25)/8)**2);k/=k.sum();cum=np.concatenate([[[0,0,0]],np.cumsum(pxr if pr2 is None else pr2,0)]);cp=np.concatenate([[[0,0,0]],np.cumsum(pxv if pv2 is None else np.einsum('nji,nj->ni',ca[1][:-1],pv2),0)]);T=cum+0;T2=cp
        def hp(X):
            Y=np.pad(X,((24,24),(0,0)),mode='reflect',reflect_type='odd');return X-np.stack([np.convolve(Y[:,q],k,'valid') for q in range(3)],1)
        r=hp(T)+0;r2=hp(T2);ed=6;H=(r+r2[:,[1,0,2]]*np.array([1,-1,0]))[ed:-ed] if N>60 else r;ok=np.ones(len(H),bool)
        for f in c.brk:ok[max(0,f-ed-26):f-ed+26]=False
        for i in np.nonzero(an2>90)[0]:ok[max(0,i-ed-12):max(0,i-ed+12)]=False
        if ok.sum()>30:
            d=H-H.mean(0);sp_=np.abs(np.fft.rfft(d*np.hanning(len(d))[:,None],axis=0))**2;fr=np.fft.rfftfreq(len(d),1/fps);e=sp_.sum(1);al=float(np.sqrt((H[ok]**2).sum(1).mean()));part=lambda q:float(np.sqrt(e[q].sum()/max(e.sum(),1e-12))*al);rms=part(fr>2);hf=part(fr>6);pk=float(fr[fr>2][e[fr>2].argmax()])
            R.add(DATA,'镜头',f'抖动（2 赫兹以上）约 {rms:.1f} 像素均方根，主频 {pk:.1f} 赫兹，其中 6 赫兹以上 {hf:.1f} 像素')
            if rms>28:R.add(LOOK,'镜头',f'晃得太大：均方根 {rms:.0f} 像素（1080p），像样的手持在 3–15。幅度除以 {rms/10:.1f}',2.5)
            V1=(pxr if pr2 is None else pr2)+(pxv if pv2 is None else np.einsum('nji,nj->ni',ca[1][:-1],pv2))[:,[1,0,2]]*np.array([1,-1,0]);a2=(np.diff(V1,n=3,axis=0)**2).sum(1)/70
            for f in c.brk:a2[max(0,f-7):f+3]=0
            loc=np.sqrt(np.convolve(a2,np.ones(24)/24,'same'));b=int(loc.argmax());zz=[i+3 for i in np.nonzero(loc>4)[0]]
            if zz:R.add(LOOK,'镜头',f'抖得太碎：第{spans(zz)}帧每一帧都在乱跳，最厉害第{b+2}帧附近约 {loc[b]:.0f} 像素（1080p），像机器在震，运动模糊会糊成一片。手持晃动用 0.5–3 赫兹的平滑噪声，别逐帧给随机数',2.5+min(2,loc[b]/15),frames=[b+2])
    # 横滚
    ro=[];
    for i in range(N):
        x,z=Q[i][:,0],Q[i][:,2]
        if abs(z[2])<.75:ro.append((math.degrees(math.asin(max(-1,min(1,x[2]/max(1e-6,math.sqrt(max(1e-9,1-z[2]**2))))))),i+1))
    if ro:
        b=max(ro,key=lambda q:abs(q[0]));R.add(DATA,'镜头',f'横滚最大 {b[0]:.1f} 度（第{b[1]}帧）')
        big=[f for q,f in ro if abs(q)>6]
        if big:R.add(LOOK,'镜头',f'画面歪：第{spans(big)}帧横滚超过 6 度，最大 {b[0]:.1f} 度（第{b[1]}帧）。不是故意的就扶正',1.5+abs(b[0])/30,frames=big[:1])
    if c.clipd:
        for n,v in list(c.clipd.items()):
            m=max(v,key=lambda q:q[1])
            if m[1]>.004 and n not in c.crossed:R.add(MUST if m[1]>.02 else LOOK,'镜头',f'近裁剪面切到 {short(n)}：第{srange([q[0] for q in v],c.dstep)}帧，占画面 {m[1]*100:.0f}%。镜头退开，或把近裁剪调到 0.005 米（现在 {c.cam[m[0]-1][7]:.3g}）',4+m[1]*5,frames=[m[0]])
    for n,v in c.inside.items():R.add(MUST,'镜头',f'镜头钻进 {short(n)} 里面：第{srange([q[0] for q in v],c.dstep)}帧。改路线绕开',7,frames=[v[0][0]])
    for n,F in c.crossed.items():
        F=sorted(set(F)|{q[0] for q in c.clipd.get(n,[]) if q[1]>.3})
        if n not in c.inside:R.add(MUST if len(set(c.done)&set(F))<9e9 and vis_big(c,n) and not AIR.search(n.split('/')[-1]) else LOOK,'镜头',f'镜头穿过 {short(n)} 的实心面：第{spans(F)}帧{"，这几帧之间镜头很可能一直在它里面，画面会是黑的" if len(set(F))>1 and max(F)-min(F)>8 else ""}。改路线，或让它真的开着口',5,frames=F[:2])
    nr=collections.defaultdict(list)
    for f,n,d in c.near:nr[n].append((d,f))
    for n,v in nr.items():
        if n in c.crossed or n in c.inside or n in c.clipd:continue
        R.add(LOOK,'镜头',f'镜头离 {short(n)} 只有 {cm(min(v)[0])}（第{min(v)[1]}帧），几乎蹭上',1.5,frames=[min(v)[1]])
def vis_big(c,n):return max(c.cov.get(n,{0:0}).values() or [0])>.01

def subject(c):
    R=c.R;F=c.F
    q=[(c.S[f]['sharp'],f) for f in F if 'sharp' in c.S[f]];x=[(a,f) for a,f in q if a[0]<.02 and a[1]>12]
    if len(x)>=2:
        a,f=max(x,key=lambda v:v[0][1]);far=sum(v[0][2]>1.3*v[0][3] for v in x)>.5*len(x);R.add(MUST if len(x)>.15*len(F) and not far else LOOK,'景深',f'整幅画面没有一处是清楚的：第{srange([v[1] for v in x],c.dstep)}帧（{len(x)}/{len(F)} 个时刻），最糟第{f}帧，对焦 {a[2]:.2f} 米，可画面里的东西多在 {a[3]:.2f} 米，最清楚的地方光斑也有 {a[1]:.0f} 像素。{"对焦落在所有东西后面；要是在拍倒影就不用管，否则" if far else ""}把对焦放到画面里的东西上',4+3*len(x)/len(F),frames=[f])
    if c.pat:g='*';nm='、'.join(c.pat);guess=False
    else:
        if not c.wt:R.add(MUST,'主体','画面里什么都没拍到',9);return
        # 猜：累计居中占比最大，而且多数时刻都量到了
        g=max(c.wt,key=lambda k:c.wt[k]);nm=g;guess=True
        R.add(DATA,'主体',f'没指定主体，按画面中央和对焦猜是 {short(g)}（占居中权重 {c.wt[g]/max(1,len(F))*100:.0f}%；其次 {"、".join(short(k) for k,_ in c.wt.most_common(4)[1:]) or "无"}）。猜错就用 --subject 或 take.json 的 "subject"')
    c.sg=g;roam=guess and c.wt[g]<.4*len(F);S=[(f,c.S[f].get('subj',{}).get(c.S[f].get('top') if guess else g)) for f in F];S=[(f,m) for f,m in S if m];c.sm=S
    if not S:
        if not guess:R.add(MUST,'主体',f'场景里没有叫 {nm} 的可见物体，看看名字对不对',8)
        return
    seen=[(f,m) for f,m in S if m['out']<.98]
    if roam:R.add(DATA,'主体','镜头一路换东西看，没有固定主体；下面的受光按每个时刻画面中央那件算');nm='居中的东西'
    ar=[(m['area'],f) for f,m in S];seen=[(f,m) for f,m in S if m['out']<.98]
    R.add(DATA,'主体',f'{short(nm)}：占画面 {min(ar)[0]*100:.0f}%（第{min(ar)[1]}帧）到 {max(ar)[0]*100:.0f}%（第{max(ar)[1]}帧）；在画内的时刻 {len(seen)}/{len(F)}；没被挡的比例 中位 {np.median([m["vis"] for f,m in seen]) *100 if seen else 0:.0f}%')
    # 虚不虚
    bl=[]
    for f,m in seen:
        fs,fd,ln,sw=c.Fs[f-1],c.Fd[f-1],c.cam[f-1][1],c.cam[f-1][2]
        if fs and fd>ln/1000 and m.get('zs'):Fm=ln/1000;q=sorted((Fm*Fm*abs(z-fd)/(fs*max(z,1e-3)*(fd-Fm))/(sw/1000)*FW,z) for z in m['zs']);b=q[len(q)//8];bl.append((b[0],f,b[1],fd))
    if bl:
        R.add(DATA,'景深',f'主体离焦光斑 {min(bl)[0]:.0f}–{max(bl)[0]:.0f} 像素；光圈 f/{c.Fs[c.Fs>0].min():.1f}–{c.Fs.max():.1f}')
        x=[b for b in bl if b[0]>14]
        if not guess and len(x)>.4*len(bl) and not any(r['cat']=='景深' and r['level']==MUST for r in R.r):
            b=max(x);R.add(MUST if not guess and len(x)>.7*len(bl) and np.median([q[0] for q in x])>25 else LOOK,'景深',f'主体多半时候是虚的：第{srange([q[1] for q in x],c.dstep)}帧，最虚第{b[1]}帧光斑 {b[0]:.0f} 像素（主体 {b[2]:.2f} 米，对焦 {b[3]:.2f} 米）。把对焦挪到主体上，或收光圈',3,frames=[b[1]])
    elif not (c.Fs>0).any():R.add(LOOK,'景深','整镜没开景深，全清楚容易显假。用 look.camera(cam, focus=主体)',1)
    if guess:return
    out=[f for f,m in S if m['out']>.98]
    if out:R.add(MUST if len(out)>.5*len(S) else LOOK,'主体',f'主体不在画内：第{srange(out,c.dstep)}帧（{len(out)}/{len(S)} 个时刻）。镜头对准它，或缩短这一段',3+3*len(out)/len(S),frames=out[:1])
    cut=[(m['out'],f) for f,m in seen if .35<m['out'] and m['area']<.6]
    if len(cut)>.25*len(S):R.add(LOOK,'主体',f'主体被画框切掉一大块：第{srange([f for _,f in cut],c.dstep)}帧，最多切掉 {max(cut)[0]*100:.0f}%',2,frames=[max(cut)[1]])
    ed=[f for f,m in seen if m['area']<.5 and m['out']<.05 and min(m['box'][0],m['box'][1],1-m['box'][2],1-m['box'][3])<.015]
    if len(ed)>.3*len(S):R.add(LOOK,'主体',f'主体贴着画框边：第{srange(ed,c.dstep)}帧。往里收一点',1.2,frames=ed[:1])
    lo=[f for f,m in seen if m['low']>.6]
    if len(lo)>.2*len(S):R.add(LOOK,'主体',f'主体大半落在下方 20% 字幕区：第{srange(lo,c.dstep)}帧。镜头低一点或往下压',2.2,frames=lo[:1])
    sm=[f for f,m in seen if m['area']<.012]
    if len(sm)>.5*len(S):R.add(LOOK,'主体',f'主体太小：多数时刻占不到画面 1.2%。靠近，或换长焦',2)
    oc=[(1-m['vis'],f,m['by']) for f,m in seen if m.get('nray',0)>=6 and m['vis']<.45]
    if len(oc)>=2:
        b=max(oc,key=lambda q:q[0]);who=collections.Counter()
        for _,_,y in oc:who.update(y)
        R.add(MUST if len(oc)>.4*len(S) else LOOK,'主体',f'主体被挡：第{srange([q[1] for q in oc],c.dstep)}帧，最多第{b[1]}帧挡住 {b[0]*100:.0f}%，挡它的是 {"、".join(short(k) for k,_ in who.most_common(3))}。挪开或藏掉',3+3*len(oc)/len(S),frames=[b[1]])

GROUND=re.compile(r'ground|floor|road|street|snow|asphalt|terrain|side ?walk|curb|carpet|rug|地面|地板|雪|路面|地毯|街',re.I)
AIR=re.compile(r'snow|flake|steam|smoke|dust|petal|rain|spark|bokeh|haze|fog|glow|halo|firework|confetti|particle|drop|bubble|lamp|light|bulb|neon|hang|wire|cable|cord|string|chain|curtain|bird|smudge|shadow|stain|decal|雪|灰|尘|汽|烟|雾|花瓣|雨|光|灯|吊|挂|线|绳|链|帘|泡|水|影|印|贴|字',re.I)
DOOR=re.compile(r'门|窗|抽屉|铰|柜|door|window|hinge|drawer|gate|frame|框',re.I)
SOFT=re.compile(r'leaf|rose|flower|gyp|fern|stem|bouquet|cloth|fabric|velvet|curtain|pillow|cushion|towel|coat|scarf|hair|rubber|tire|tyre|wheel|玫瑰|花|叶|布|绒|垫|枕|巾|衣|轮',re.I)
def contacts(c):
    R=c.R;w=c.w;it=[]
    for k,p in c.pairs.items():
        if k=='_init' or not p['ds'] or p['d']<=0:continue
        if any(AIR.search(n.split('/')[-1]) for n in k):continue
        if any(SOFT.search(n.split('/')[-1]) for n in k) and p['sm']<.25:continue       # 花叶、布贴着碰着不算
        d,sm=p['d'],p['sm'];ds=[q for _,q in p['ds']];gr=any(GROUND.search(n) for n in k)
        if d<.006 or d<.06*sm or p['px']<6:continue
        if p['chg'] and (max(ds)-min(ds)>max(.006,.35*d) or (p['new'] and p['mv'])):
            lv=MUST if d>.02 and p['px']>14 and d>.12*sm and not gr and not all(DOOR.search(n) for n in k) and not any(SOFT.search(n) for n in k) else LOOK;why='动的时候穿进去'
            sc=4+min(3,p['px']/30)
        else:
            if d<.02 or d<.25*sm or p['px']<20 or gr or p.get('big',0)>1.6 or p.get('stick') or any(SOFT.search(n) for n in k):continue
            lv=LOOK;why='一直插在一起';sc=1+min(2,p['px']/60)
        it.append((lv,sc,k,p,why))
    # 同一个东西撞好几样，合成一条
    it.sort(key=lambda q:-q[1]);used=collections.defaultdict(list);out=[]
    for x in it:
        a=[stem(n) for n in x[2]];h=next((o for o in out if o['lv']==x[0] and (set(x[2])&set(o['k']) or set(a)==set(map(stem,o['k'])))),None)
        if h:h['more'].append(x)
        else:out.append(dict(lv=x[0],sc=x[1],k=x[2],p=x[3],why=x[4],more=[]))
    for o in out:
        p=o['p'];oth=[n for m in o['more'] for n in m[2] if n not in o['k']];mo=f'；同样的还有 {len(o["more"])} 对（{"、".join(short(n) for n in list(dict.fromkeys(oth))[:3])}）' if o['more'] else ''
        R.add(o['lv'],'穿模',f'{short(o["k"][0])} 和 {short(o["k"][1])} {o["why"]}：第{srange(p["F"],c.dstep)}帧，最深约 {cm(p["d"])}（第{p["f"]}帧，画面上约 {p["px"]:.0f} 像素）{mo}。挪开，或本来就是一体就设成父子',o['sc'],frames=[p['f']])
    if getattr(c,'pcut',False):c.notes.append('挨在一起的物体太多，穿模只查了画面上最大的那些')
def floating(c):
    """用中间一个时刻：放着的小东西下面有没有东西托着；有没有陷进地里"""
    w=c.w;R=c.R;fl={};sk={}
    fs=[c.F[len(c.F)//2],c.F[-1]] if c.left()>14 else [c.F[len(c.F)//2]]
    for f in fs:
        if c.left()<5:c.notes.append('时间不够，悬空只查了一部分');break
        w.collect(f);L=w.L;gp=collections.defaultdict(list)
        for x in L:
            if w.valid[x.i]:gp[x.grp].append(x.i)
        vis=c.S[f].get('vis',{});vn=collections.Counter()
        for i,k in vis.items():
            if i<len(L):vn[L[i].grp]+=k
        t=time.time();ok,bx,zn=c.inview(f);solid=w.valid&np.array([x.cls!=['volume'] for x in L])
        for g,k in vn.most_common(120):
            if time.time()-t>max(3,c.a.budget*.08):break
            I=gp[g];lo,hi=w.lo[I].min(0),w.hi[I].max(0);d=hi-lo;mx=d.max();nm=[L[i].name for i in I]
            if len(I)>300 or mx<.025 or mx>1.6 or k<.0012 or any(n in c.movd for n in nm) or AIR.search(g) or any(AIR.search(n) for n in nm[:5]) or L[I[0]].kind['ig']:continue
            o0=L[I[0]].ob
            if any(getattr(x.ob,'rigid_body',None) for x in [L[I[0]]]):pass
            Is=set(I);near=[int(j) for j in np.nonzero(solid&(w.lo<hi+.012).all(1)&(w.hi>lo-.012).all(1))[0] if int(j) not in Is]
            V_=np.concatenate([w.g(L[i]).v[np.linspace(0,len(w.g(L[i]).v)-1,min(len(w.g(L[i]).v),240 if len(I)<5 else 60)).astype(int)]@w.M[i][:3,:3].T+w.M[i][:3,3] for i in I[:40] if w.g(L[i])] or [np.zeros((0,3))])
            if not len(V_):continue
            touch=False
            for j in near:
                q=w.g(L[j])
                if q is None or q.np>1500000:touch=True;break
                m,mi=w.minv(j);b=q.bvh();S=V_[((V_>w.lo[j]-.012)&(V_<w.hi[j]+.012)).all(1)]
                for p in S[:: max(1,len(S)//60)]:
                    v=V(p.tolist());L_,_,_,_=b.find_nearest(mi@v)
                    if L_ is not None and (m@L_-v).length<.009:touch=True;break
                if touch:break
                # 大物体尖角顶在小东西的面中间：反过来再量
                if w.diag[j]<4*mx:
                    vj=q.v[np.linspace(0,len(q.v)-1,min(len(q.v),200)).astype(int)]@w.M[j][:3,:3].T+w.M[j][:3,3];vj=vj[((vj>lo-.012)&(vj<hi+.012)).all(1)]
                    for i in I[:12]:
                        gi=w.g(L[i])
                        if gi is None:continue
                        m2,mi2=w.minv(i)
                        for p in vj[::max(1,len(vj)//40)]:
                            v=V(p.tolist());z=gi.bvh().find_nearest(mi2@v)[0]
                            if z is not None and (m2@z-v).length<.009:touch=True;break
                        if touch:break
                if touch:break
            base=V_[V_[:,2]<lo[2]+max(.004,.06*d[2])];base=base[::max(1,len(base)//9)][:10]
            if not touch:
                O=np.concatenate([base,[[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]]]);D=np.tile([[0.,0.,-1.]],(len(O),1));C=w.cands(O,D,solid);gap=[]
                for p,q in zip(O,C):
                    h=w.cast(V(p.tolist()),V((0,0,-1)),[z for z in q if z[1] not in Is],0,3,through=False)
                    if h:gap.append((h[1][0],h[0]))
                if gap:
                    m=min(gap)
                    if .012<m[0]<.6 and m[0]>.04*mx:fl[g]=(m[0],L[m[1]].name,f,k,mx,c.project(f,(lo+hi)/2))
            # 陷进地里
            if .03<d[2]<1.4:
                top=np.array([[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,hi[2]+.01]]);big=solid&(w.dim[:,0]>1.5)&(w.dim[:,1]>1.5)&((w.dim[:,2]<np.maximum(w.dim[:,0],w.dim[:,1])*.06)|np.array([bool(GROUND.search(x.name.split('/')[-1])) for x in L]))
                C=[z for z in w.cands(top,np.array([[0.,0.,-1.]]),big)[0] if z[1] not in Is];h=w.cast(V(top[0].tolist()),V((0,0,-1)),C,0,d[2]+.01,through=False) if C else None
                if h:
                    dep=top[0][2]-h[1][0]-lo[2]
                    if dep>max(.02,.3*d[2]) and d[2]-dep>.03 and not GROUND.search(g):sk[g]=(dep/d[2],dep,L[h[0]].name,f,k)
    a=sorted(fl.items(),key=lambda q:-q[1][3]*min(1,q[1][0]*20))
    for g,(gap,on,f,k,mx,_) in a:
        sc=1+min(2.5,k*30+gap*8);R.add(MUST if gap>.03 and k>.012 and mx<.9 else LOOK,'悬空',f'{short(g)} 悬在半空：离下面的 {short(on)} 还有 {cm(gap)}，四周也没碰着东西（第{f}帧，占画面 {k*100:.1f}%）。放下去；本来吊着、粘着就写进 "ignore"',sc,frames=[f],obj=g)
    for g,(r,dep,on,f,k) in sorted(sk.items(),key=lambda q:-q[1][4]):
        if g not in fl:R.add(LOOK,'悬空',f'{short(g)} 陷进 {short(on)} {cm(dep)}（自身高度的 {min(99,r*100):.0f}%，第{f}帧）。抬上来',1+min(2,k*20),frames=[f],obj=g)

def quality(c):
    R=c.R
    G=collections.defaultdict(list)
    for (d,im),(v,sh,f,sc,nm) in c.tex.items():
        if v<.7 and sh>.02:G[re.sub(r'\.\d{3}$','',im)].append((sh*(1-v),v,sh,f,nm))
    for im,q in G.items():
        q.sort(key=lambda x:-x[0]);_,v,sh,f,nm=q[0];mo=f'；用它的还有 {"、".join(short(x[4]) for x in q[1:4])}' if len(q)>1 else ''
        R.add(MUST if v<.2 and sh>.12 else LOOK,'近景',f'贴图糊：{short(nm)} 上的 {short(im)} 每个屏幕像素只有 {v:.2f} 个贴图像素，占画面 {sh*100:.0f}%（第{f}帧）{mo}。{"换 4K 贴图" if v>.3 and max(next((i.size[:] for i in bpy.data.images if re.sub(r"[.][0-9]{3}$","",i.name)==im),(0,0)))<3000 else "贴图重复几遍（调大 Mapping 的缩放）或加一层细节"}，或让它虚掉、暗掉',1+sh*3*(1-v),frames=[f])
    for n,(k,f,mn) in c.noMat.items():
        if k>=.002:R.add(MUST if k>.02 else LOOK,'近景',f'{short(n)} {"用的是没动过的默认灰材质 "+mn if mn else "没有材质"}，占画面 {k*100:.1f}%（第{f}帧）',2+min(4,k*20),frames=[f])
    G=collections.defaultdict(list)
    for n,v in c.lowp.items():G[stem(n)].append((v[0],n,v))
    for q in G.values():
        q.sort(key=lambda x:-x[0]);_,n,(sc,f,why,co,z,np_)=q[0];mo=f'；同类还有 {len(q)-1} 个（{"、".join(short(x[1]) for x in q[1:4])}）' if len(q)>1 else ''
        R.add(LOOK,'近景',f'{short(n)} 离镜头 {z:.2f} 米，{why}（{np_} 面，占画面 {co*100:.0f}%，第{f}帧）。{"加段数" if "折线" in why else "加倒角"}或换扫描模型{mo}',.8+min(2,sc),frames=[f])

def lighting(c):
    R=c.R;w=c.w;s=c.s;S=[(f,m['ev']) for f,m in getattr(c,'sm',[]) if m.get('ev')]
    try:c.w.collect(c.F[0])
    except Exception:pass
    ls=[o for o in s.objects if o.type=='LIGHT' and not o.hide_render];nm={'POINT':'点','SPOT':'聚光','AREA':'面','SUN':'太阳'};cn=collections.Counter(nm[o.data.type] for o in ls)
    if ls:
        top=sorted(ls,key=lambda o:-light_power(o.data))[:4];R.add(DATA,'光',f'灯 {len(ls)} 盏（{"、".join(f"{k}{v}" for k,v in cn.items())}），最强 {"、".join(f"{short(o.name)} {light_power(o.data):.4g}" for o in top)}；世界光 {world_light(s):.3g}')
    ws=[]
    for o in ls:
        d=o.data;p=light_power(d);u=o.matrix_world.to_scale();lim=2000 if d.type=='SUN' else 60000
        sz=d.size*abs(u[0]) if d.type=='AREA' else d.angle if d.type=='SUN' else d.shadow_soft_size
        if p>lim:R.add(LOOK,'光',f'灯 {short(o.name)} 功率 {p:.4g}，离谱，像是写错了位数',2)
        if sz<=1e-5 and p>0:ws.append(o.name)
    if ws:R.add(LOOK,'光',f'{len(ws)} 盏灯尺寸是 0（{"、".join(map(short,ws[:4]))}），影子边会像刀切。点光、聚光给 0.02–0.1 米，面光给真实尺寸',1.2)
    if S:
        ev=np.array([m['ev'] for f,m in S]);tp=collections.Counter(k for f,m in S for k in m['top'][:1]);i,j=int(ev.argmin()),int(ev.argmax())
        R.add(DATA,'光',f'主体受光（粗估，没算反弹和贴图发光）：{ev[i]:+.1f}{'（等于没有直射光）' if ev[i]<-12.5 else ''} 到 {ev[j]:+.1f} 档，中位 {np.median(ev):+.1f}（0=白天正常曝光，夜戏常在 -6 到 -2）；最暗第{S[i][0]}帧，最亮第{S[j][0]}帧；主要靠 {"、".join(short(k) for k,_ in tp.most_common(3)) or "没有直射光"}')
        dk=[f for (f,_),e in zip(S,ev) if e<-10];ht=[f for (f,_),e in zip(S,ev) if e>3.5]
        if len(dk)>.6*len(S):R.add(MUST if not ls and world_light(s)<1e-4 else LOOK,'光',f'主体可能全黑：第{srange(dk,c.dstep)}帧几乎没有直射光（低于 -10 档）。补一盏侧后方的主光，或看小样确认反弹光够不够',3,frames=dk[:1])
        if len(ht)>.15*len(S):R.add(MUST if ev.max()>5.5 and c.pat else LOOK,'光',f'主体可能过曝：第{srange(ht,c.dstep)}帧，最高 {ev[j]:+.1f} 档。把 {short(S[j][1]["top"][0]) if S[j][1]["top"] else "主光"} 减到约 {2**(1-ev[j])*100:.0f}%',2+ev[j]/4,frames=[S[j][0]])
    elif not ls and world_light(s)<1e-4 and not any(emission(m)>.05 for x in w.L for m in x.slots):R.add(MUST,'光','整个场景没有一盏灯，也没有发光的东西，会是全黑',8)
    # 一帧突变：灯的逐帧功率 × 到主体的距离
    if S and c.lp and not c.J.get('flicker'):
        Fs=[f for f,m in c.sm if m.get('c')];C=np.array([m['c'] for f,m in c.sm if m.get('c')]);fr=np.arange(1,c.N+1);X=np.stack([np.interp(fr,Fs,C[:,k]) for k in range(3)],1);E0=np.maximum(np.interp(fr,[f for f,_ in S],[m['E'] for f,m in S]),1e-6);tot=np.zeros(c.N);per={}
        for n,v in c.lp.items():
            o=bpy.data.objects[n];pw=np.array([0 if h else p for p,_,h in v]);
            if o.data.type=='SUN':e=pw*.5
            else:r2=((np.array([q for _,q,_ in v])-X)**2).sum(1);e=pw*(.5/(4*math.pi))/np.maximum(r2,.01)*(4 if o.data.type=='AREA' else 1)
            per[n]=e;tot+=e
        b=np.maximum(tot,E0);r=np.abs(np.log2((b[1:]+E0[1:]*.3)/(b[:-1]+E0[:-1]*.3)));hit=np.array([i for i in np.nonzero(r>1.)[0] if not {i+1,i+2,i+3}&getattr(c,'brk',c.cuts)],int)
        if len(hit):
            i=int(hit[r[hit].argmax()]);n=max(per,key=lambda k:abs(per[k][i+1]-per[k][i]));R.add(LOOK,'光',f'主体亮度一帧内突变{f" {len(hit)} 次，像是在闪" if len(hit)>3 else ""}：第{spans((hit+2).tolist())}帧，最大 {r[i]:.1f} 档，来自 {short(n)}。灯真要闪就在 take.json 写 "flicker":true，否则给 3–8 帧过渡',2.5 if len(hit)<4 else 1.,frames=[i+2])
    # 灯穿帮
    seen={}
    for f in c.F[::max(1,len(c.F)//12)]:
        for o in ls:
            if not o.visible_camera or o.data.type=='SUN' or light_power(o.data)<=0:continue
            p=np.array(o.matrix_world.translation);u=c.project(f,p);d=o.data
            sz=(d.size if d.type=='AREA' else 2*d.shadow_soft_size);z=u[2]
            if z<=0 or not(0<u[0]<1 and 0<u[1]<1) or sz*c.proj(f)[1]*FW/z<3:continue
            if o.name in c.px:continue
            if d.type=='AREA' and (np.array(c.cam[f-1][0])[:3,3]-p)@(-np.array(o.matrix_world)[:3,2])<=0:continue
            cv=c.cam[f-1][0][:3,3];dd=p-cv;l=np.linalg.norm(dd);h=w.cast(V(cv.tolist()),V((dd/l).tolist()),w.cands(cv[None],(dd/l)[None],w.valid&w.camok)[0],0,l-.02)
            if not h:seen.setdefault(o.name,[]).append((f,sz*c.proj(f)[1]*FW/z))
    for n,v in list(seen.items()):R.add(LOOK,'光',f'灯 {short(n)} 在镜头里看得见（第{srange([q[0] for q in v],c.N/12)}帧，约 {max(q[1] for q in v):.0f} 像素宽的白块）。关掉它的“相机可见”（visible_camera=False）',2.5,frames=[v[0][0]])

def motion(c):
    R=c.R;s=c.s;N=c.N;seen=set(c.cov);mv=[n for n in c.movd if n in seen];shown=[n for n in mv if max(c.cov[n].values())>.0008]
    mats={x.as_pointer():x for f in [0] for o in s.objects for x in [k.material for k in o.material_slots] if x and x.node_tree and anim_paths(x.node_tree)}
    nl=len([o for o in s.objects if o.type=='LIGHT' and (anim_paths(o.data) or anim_paths(o))])
    R.add(DATA,'动静',f'画面里在动的物体 {len(shown)} 个'+(f'（{"、".join(short(n) for n in sorted(shown,key=lambda n:-max(c.cov[n].values()))[:6])}）' if shown else '')+f'；会变的材质 {len(mats)} 个；会变的灯 {nl} 盏')
    if not shown:
        if not mats and not nl:R.add(MUST,'动静','只有镜头在动，画面里别的全是死的。加一样会动的：汽、雪、影子、晃的灯、摆的东西',5)
        else:R.add(LOOK,'动静','看得见的物体没有一个在动，只有灯或材质在变。最好再加一样真在动的东西',2)
    elif len(c.F)>8:
        a=[f for f in c.F[1:] if not any(f in c.movd[n] for n in shown)]
        if len(a)*c.dstep>max(90,.35*N) and not mats and not nl:R.add(LOOK,'动静',f'第{srange(a,c.dstep)}帧只有镜头在动，别的都停着',2,frames=a[:1])
    # 瞬移
    sh=s.render.motion_blur_shutter if s.render.use_motion_blur else 0;pos=getattr(s.render,'motion_blur_position','CENTER');T=c.TP;bad=[]
    if N>6 and T.shape[0]:
        d=np.linalg.norm(np.diff(T,axis=1),axis=2);cand=[]
        for j,o in enumerate(c.trk):
            q=d[j];base=np.median(q)
            for i in np.nonzero(q>max(.12,12*base))[0]:
                nb=np.concatenate([q[max(0,i-3):i],q[i+1:i+4]])
                if q[i]>6*max(nb.max() if len(nb) else 0,1e-3):cand.append((j,int(i)))
        by=collections.defaultdict(list)
        for j,i in cand:by[i].append(j)
        vis_=set();
        for n in seen:
            for q in n.split('/'):vis_.add(q)
        for i,J in sorted(by.items())[:120]:
            # 两头都在画外或隐藏的不算
            K=[]
            for j in J:
                o=c.trk[j];ok=False
                if not (o.name in vis_ or any(k.name in vis_ for k in o.children_recursive[:300])):continue
                hc=c.hid.get(o.name)
                for q in(i,i+1):
                    u=c.project(q+1,T[j,q]);h=bool(hc and hc[0].evaluate(q+1)>.5)
                    if -.05<u[0]<1.05 and -.05<u[1]<1.05 and u[2]>0 and not h:ok=True
                if ok:K.append(j)
            if not K:continue
            # 快门开着的那一小段里它有没有在飞
            streak=[]
            for fr in(i+1,i+2):
                a,b=((fr-sh/2,fr+sh/2) if pos=='CENTER' else (fr,fr+sh) if pos=='START' else (fr-sh,fr))
                if sh<=0 or b>N+1:continue
                X=[]
                for t in(a,b):
                    dg,*_=c.at(int(math.floor(t)),t-math.floor(t));X.append({j:np.array(c.px[c.trk[j].name].evaluated_get(dg).matrix_world.translation) for j in K})
                for j in K:
                    m=np.linalg.norm(X[0][j]-X[1][j])
                    if m>.1*np.linalg.norm(T[j,i+1]-T[j,i]):streak.append((c.trk[j],fr,m,T[j]))
            if streak:bad.append((i+2,streak))
    if bad:
        n=collections.Counter();fr=[];mx=0
        for f,st in bad:
            fr.append(f)
            for o,_,m,_ in st:n[o.name]+=1;mx=max(mx,m)
        px=max((m*c.proj(f_)[1]*FW/max(.2,c.project(f_,T_[f_-1])[2]) for _,st in bad for _,f_,m,T_ in st),default=0);cu=all({f-1,f,f+1}&c.cuts for f in fr)
        if not cu and px>25:R.add(MUST if px>250 and mx>.1 else LOOK,'动静',f'瞬移会拖出长丝（运动模糊开着）：第{spans(fr)}帧，{"、".join(short(k) for k,_ in n.most_common(4))}{f" 等 {len(n)} 个" if len(n)>4 else ""}，快门内飞了 {mx:.2f} 米（画面上约 {px:.0f} 像素长）。把跳变卡在两帧正中（第 {fr[0]-.5} 帧）用常值插值，或先藏起来再挪',3.5,frames=fr[:3])

def subs(c):
    R=c.R;p=os.path.join(c.C,'subs',c.a.take+'.json');fps=c.s.render.fps/c.s.render.fps_base;D=c.N/fps
    if not os.path.exists(p):R.add(LOOK,'字幕',f'没有字幕文件 cluster/subs/{c.a.take}.json；没有对白和旁白也写一个空的 {{"cues":[]}}',.5);return
    try:j=json.load(open(p,encoding='utf-8-sig'));Q=j['cues'] if isinstance(j,dict) else j;Q=[q for q in Q if isinstance(q,dict)]
    except Exception as e:R.add(MUST,'字幕',f'字幕文件读不了：{e}',5);return
    if isinstance(j,dict) and isinstance(j.get('seconds'),(int,float)) and abs(j['seconds']-D)>.1:R.add(LOOK,'字幕',f'字幕写的镜长 {j["seconds"]} 秒，实际 {D:.2f} 秒',1.5)
    L=[];g=lambda q,*k:next((q[x] for x in k if isinstance(q.get(x),(int,float))),None);fast=[];slow=[];sh=[];out=[];long_=[];miss=0
    for q in Q:
        a,b=g(q,'t0','start'),g(q,'t1','end')
        if a is None or b is None:miss+=1;continue
        t=(q.get('zh') or '').replace('\n',' ');k=q.get('k','line');n=hanzi(t)
        if b<=a:R.add(MUST,'字幕',f'“{t[:12]}” 结束不晚于开始（{a}–{b} 秒）',4);continue
        if k in('line','narr'):
            r=n/(b-a);L.append((a,b,t,k))
            if r>8:fast.append((r,t,a))
            elif r>6.5:slow.append((r,t,a))
            if b-a<1.2:sh.append((b-a,t,a))
            if n>18:long_.append((n,t,a))
        if b>D+.05 or a<-.01:out.append((b,t or q.get('name') or k))
    e=lambda x:'；'.join(x[:4])+(f' 等 {len(x)} 句' if len(x)>4 else '')
    if miss:R.add(MUST,'字幕',f'{miss} 条字幕没有 t0/t1',3)
    if fast:R.add(MUST,'字幕','读不过来（每秒超过 8 字）：'+e([f'“{t[:10]}”{r:.1f}字/秒（{a:.1f}秒处）' for r,t,a in sorted(fast,reverse=True)])+'。延长或删字',4)
    if slow:R.add(LOOK,'字幕','偏快（每秒超过 6.5 字）：'+e([f'“{t[:10]}”{r:.1f}字/秒（{a:.1f}秒处）' for r,t,a in sorted(slow,reverse=True)]),1.5)
    if sh:R.add(LOOK,'字幕','闪得太短（不到 1.2 秒）：'+e([f'“{t[:10]}”{r:.2f}秒（{a:.1f}秒处）' for r,t,a in sorted(sh)]),1.5)
    if out:R.add(MUST,'字幕',f'超出镜长 {D:.2f} 秒：'+e([f'“{str(t)[:10]}”到 {b:.2f} 秒' for b,t in out]),4)
    if long_:R.add(LOOK,'字幕','一句超过 18 字，会自动拆成两屏：'+e([f'“{t[:10]}…”{n}字' for n,t,a in long_]),1)
    L.sort();ov=[];cl=[]
    for x,y in zip(L,L[1:]):
        if y[0]<x[1]-.02:ov.append(f'“{x[2][:8]}”和“{y[2][:8]}”叠 {x[1]-y[0]:.2f} 秒（{y[0]:.1f}秒处）')
        elif .001<y[0]-x[1]<.08:cl.append(f'{y[0]:.1f}秒处只隔 {y[0]-x[1]:.2f} 秒')
    if ov:R.add(MUST,'字幕','两句叠在一起：'+e(ov),4)
    if cl:R.add(LOOK,'字幕','两句之间太近，像闪一下：'+e(cl)+'。隔开 0.1 秒以上，或干脆接上',.8)
    nn=sum(k=='narr' for *_,k in L);R.add(DATA,'字幕',f'对白 {len(L)-nn} 句，旁白 {nn} 句，字幕占 {sum(b-a for a,b,*_ in L)/D*100:.0f}% 的时间')
    # 一场旁白
    tot=0
    import glob
    for q in glob.glob(os.path.join(c.C,'subs',c.a.take[:2]+'-*.json')):
        try:z=json.load(open(q,encoding='utf-8-sig'));tot+=sum(1 for u in (z['cues'] if isinstance(z,dict) else z) if isinstance(u,dict) and u.get('k')=='narr')
        except Exception:pass
    if tot>8:R.add(LOOK,'字幕',f'这一场旁白已有 {tot} 句，偏多；能让画面说的就删',1)

def perf(c):
    R=c.R;w=c.w;L=w.L;U={};inst=0;sub={};hair=vol=glass=0
    for x in L:
        inst+=1
        if x.ptr in U:continue
        o=x.ob;f=1
        for m in o.modifiers:
            if m.type=='SUBSURF' and m.show_render and m.render_levels>m.levels:f*=4**(m.render_levels-m.levels)
        g=w.geo.get(x.ptr)
        try:
            if g is not None:n=len(g._tri) if g._tri is not None else None
            else:n=0
            if n is None or (n==0 and o.type=='MESH' and x.ptr[0]!='G'):me=o.evaluated_get(w.dg).data;n=len(me.loops)-2*len(me.polygons) if hasattr(me,'polygons') else 0
        except Exception:n=0
        U[x.ptr]=n*f
        if f>1:sub[x.name]=n*f
    tot=sum(U[x.ptr] for x in L);uq=sum(U.values());im={}
    glass=len({x.ob.name for x in L if 'clear' in x.cls})
    for m in {id(m):m for x in {x.ob.name:x for x in L}.values() for m in x.slots if m}.values():
        if m.node_tree:
            q=[m.node_tree];k=0
            while q and k<30:
                t=q.pop();k+=1
                for n in t.nodes:
                    if getattr(n,'image',None):im[n.image.name]=n.image
                    if getattr(n,'node_tree',None):q.append(n.node_tree)
    wt=getattr(c.s.world,'node_tree',None)
    if wt:
        for n in wt.nodes:
            if getattr(n,'image',None):im[n.image.name]=n.image
    tb=lambda i:i.size[0]*i.size[1]*(8 if i.is_float else (1 if i.channels==1 else 4));tex=sum(tb(i) for i in im.values())/1e9
    hair=sum(1 for o in c.s.objects if not o.hide_render and (o.type=='CURVES' or any(p.settings.type=='HAIR' for p in o.particle_systems)));vol=w.skipped['volume']
    inst+=w.dustn;vram=1.2+uq*190/1e9+inst*600/1e9+tex+(.4 if hair else 0);c.vram=vram
    R.add(DATA,'显存',f'三角形 实例化后 {tot/1e6:.1f} 百万、不重复的 {uq/1e6:.1f} 百万，{inst} 个实例；贴图 {len(im)} 张 {tex:.1f}GB；体积 {vol} 个，玻璃类 {glass} 个，毛发 {hair} 个；估显存 {vram:.1f}GB')
    if vram>10:
        b=sorted(im.values(),key=lambda i:-tb(i))[:3];R.add(MUST,'显存',f'估 {vram:.1f}GB，超过 10GB。最大的贴图 {"、".join(f"{short(i.name)} {i.size[0]}×{i.size[1]}" for i in b)}；看不见的东西删掉，远处贴图缩到 1K–2K',5)
    if sub:
        n,v=max(sub.items(),key=lambda q:q[1])
        if v>4e6:R.add(LOOK,'显存',f'{short(n)} 渲染时细分到 {v/1e6:.0f} 百万三角形，降一级',1.5)

def assets(c):
    import checks
    g=collections.defaultdict(list)
    for b in checks.scene(c.J):
        if 'frame_end' in b:continue
        k=re.match(r'(像是人体，要删掉？|缺贴图 missing image|贴图没打包，指着 cluster/ 外面 image not packed:|贴图存的是绝对路径 absolute path:|字体没打包 font not packed:|缺外部库 missing library)\s*(.*)',b);g[k[1] if k else b].append(k[2] if k else '')
    for k,v in g.items():
        lv=LOOK if '人体' in k or '绝对' in k else MUST;t={'贴图存的是绝对路径 absolute path:':'。打包进 blend，或在 take.py 里按 __file__ 找'}.get(k,'')
        c.R.add(lv,'资源',(f'{len(v)} 个：' if len(v)>1 else '')+k+' '+'、'.join(v[:4])+(f' 等 {len(v)} 个' if len(v)>4 else '')+t,4 if lv==MUST else 2)

KIND=[('车',re.compile(r'hearse|yukon|suv|sedan|escalade|car(?!d|p|t|a|e|r|b)|truck|vehicle|灵车|育空|轿车|货车|汽车|车(?!库|道|位|辙|站|票|牌|灯|门|窗)',re.I),('hearse','yukon')),
      ('棺',re.compile(r'casket|coffin|棺|寿板',re.I),('casket','shouban')),('手机',re.compile(r'phone|手机|电话',re.I),('blackphone','cupphone')),('平板',re.compile(r'tablet|ipad|平板',re.I),('tablet',)),
      ('车内饰',re.compile(r'cabin|interior|dash|内饰|仪表|座舱',re.I),('cabin',)),('薄荷糖',re.compile(r'mint|candy|薄荷|糖',re.I),('mints',)),('玫瑰',re.compile(r'rose|bouquet|玫瑰|花束',re.I),('roses',))]
def hero_table(c):
    """hero.py 里的 HERO 表：样 -> (哪台, 文件, 集合)；没有 hero.py 就用内置的"""
    try:
        import ast
        for d in(os.path.join(c.C,'lib'),os.path.dirname(os.path.abspath(__file__))):
            p=os.path.join(d,'hero.py')
            if os.path.exists(p):
                for n in ast.parse(open(p,encoding='utf-8').read()).body:
                    if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='HERO':return ast.literal_eval(n.value)
    except Exception:pass
    return dict(hearse=('s18','hearse.blend',''),cabin=('s04','hearse_cabin.blend',''),casket=('s15','casket.blend',''),roses=('s16','roses.blend',''),blackphone=('s07','blackphone.blend',''),cupphone=('s08','cupphone.blend',''),tablet=('s08','cupphone.blend',''),yukon=('s14','yukon.blend',''),mints=('s19','mints.blend',''),shouban=('s17','shouban.blend',''))
def hero_what(c,col,w):
    """自己加载的，猜是哪一样"""
    if w:return w
    q=(col.name+' '+(os.path.basename(col.library.filepath) if col.library else '')).lower();T=c.ht
    return next((k for k in sorted(T,key=len,reverse=True) if k in q),'')
def hero_start(c):
    """开头就在后台去取各道具的最新版本号，不占时间"""
    c.ht=hero_table(c);c.hs=[(col,n,hero_what(c,col,w),bool(w)) for col,n,w in hero_sets()];src=''
    for p in [os.path.join(c.C,'takes',c.a.take,'take.py')]:
        try:src+=open(p,encoding='utf-8',errors='ignore').read()
        except OSError:pass
    c.hsrc={k for k,v in c.ht.items() if v[1] in src};need={c.ht[w][0] for _,_,w,_ in c.hs if w in c.ht}|{c.ht[k][0] for k in c.hsrc};c.hsha={}
    return sorted(need)
def hero_fetch(c,need):
    """放在临时目录里单独的小仓库取（浅取），不碰大家自己的仓库"""
    import subprocess,tempfile
    if not need:return
    u=git(c,'remote','get-url','origin').stdout.strip()
    if not u:return
    d=os.path.join(tempfile.gettempdir(),'check_hero_sha.git');E=dict(os.environ,GIT_TERMINAL_PROMPT='0');[E.pop(k,None) for k in('GIT_DIR','GIT_WORK_TREE')]
    g=lambda *a,t=20:subprocess.run(['git','--git-dir',d,*a],capture_output=True,text=True,timeout=t,env=E)
    if not os.path.isdir(d):subprocess.run(['git','init','-q','--bare',d],capture_output=True,timeout=10,env=E)
    try:g('fetch','-q','--no-tags','--depth=1','--filter=blob:none',u,*[f'+refs/heads/claude/film-{b}:refs/heads/{b}' for b in need],t=30)
    except Exception:pass
    for k,v in c.ht.items():
        if v[0] in need:
            q=g('rev-parse','-q','--verify',f'refs/heads/{v[0]}:cluster/hero/{v[1]}')
            if q.returncode==0:c.hsha[k]=q.stdout.strip()
def heroes(c):
    """主角道具：版本是不是最新；旧占位还在不在；新道具有没有真的参与渲染"""
    import hashlib
    R=c.R;w=c.w
    if not c.hs and not c.hsrc:return
    if getattr(c,'fetch',None):c.fetch.join(12)
    old=[];unk=[];okk=[]
    def local(k):
        p=os.path.join(c.C,'hero',c.ht[k][1])
        if not os.path.exists(p):return None
        b=open(p,'rb').read();return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
    seen=set()
    for col,n,k,mine in c.hs:
        if k not in c.ht:unk.append(n);continue
        h=col.get('hero_sha') if mine else None;new=c.hsha.get(k);seen.add(k)
        if h:(old if new and h!=new else okk).append(f'{n}（{h[:8]}'+(f'，最新 {new[:8]}）' if new and h!=new else '）'))
        else:
            l=local(k) if k in c.hsrc or col.library else None
            if l and new:
                if l!=new:old.append(f'{n}（本地 cluster/hero/{c.ht[k][1]} {l[:8]}，最新 {new[:8]}）')
                else:okk.append(n)
            else:unk.append(n)
    for k in c.hsrc-seen:
        l,new=local(k),c.hsha.get(k)
        if l and new and l!=new:old.append(f'{k}（本地 cluster/hero/{c.ht[k][1]} {l[:8]}，最新 {new[:8]}）')
    if old:R.add(LOOK,'道具','主角道具不是最新版：'+'、'.join(old[:6])+'。用 hero.py 摆的：hero.py -- refresh；自己加载的：重取 cluster/hero/ 里的文件再存景',3)
    if unk:R.add(LOOK,'道具','不是用 hero.py 摆的，版本没法核对：'+'、'.join(map(short,list(dict.fromkeys(unk))[:6]))+'。建议 hero.py -- add 重摆一次（--replace 旧的）',1)
    # 换了没生效
    if not c.hs:return
    H=w.hero();hn={n for _,n,_,_ in c.hs};vis=set();ov={};pl={}
    for f in sorted({c.F[0],c.F[len(c.F)//2],c.F[-1]}):
        if c.left()<4:break
        w.collect(f);G=collections.defaultdict(list)
        for x in w.L:
            if not w.valid[x.i]:continue
            h=H.get(x.ob.name) or (x.par and H.get(x.par.name))
            G[('H',h) if h else ('O',x.grp)].append(x.i)
        for (t,n),I in G.items():
            if t=='H':vis.add(n)
        for col,n,k,_ in c.hs:
            kd=next((q for q in KIND if k in q[2]),None)
            if not kd:continue
            I=G.get(('H',n));hid=not I
            if I:lo,hi=w.lo[I].min(0),w.hi[I].max(0)
            else:
                P=[o.matrix_world@V(b) for o in col.all_objects if o.type=='MESH' for b in o.bound_box]
                if not P:continue
                P=np.array(P);lo,hi=P.min(0),P.max(0)
            vh=np.prod(np.maximum(hi-lo,1e-3))
            for (t,g),J in G.items():
                if t!='O':continue
                nm=[g]+[w.L[i].name.split('/')[-1] for i in J[:200]];hit=[i for i,q in zip(J[:200],nm[1:]) if kd[1].search(q)]
                if kd[1].search(g):hit=J
                if not hit:continue
                a,b=w.lo[hit].min(0),w.hi[hit].max(0);vo=np.prod(np.maximum(b-a,1e-3));inter=np.prod(np.maximum(np.minimum(b,hi)-np.maximum(a,lo),0));r=inter/max(min(vh,vo),1e-12);z=vo/vh
                near=np.linalg.norm((a+b)/2-(lo+hi)/2)<max(1.5,np.linalg.norm(hi-lo)*.6)
                if .25<z<4 and (r>.55 or (hid and near)):
                    e=ov.setdefault((n,g),[0,f,hid,kd[0]]);e[0]=max(e[0],r);e[2]=e[2] and hid
    inpic=lambda g:any(g==q.split('/')[0] or c.w.grpof.get(q)==g for q in c.cov)
    for (n,g),(r,f,hid,kd) in ov.items():
        if hid:R.add(MUST,'道具',f'换了没生效：新{kd} {short(n)} 没参与渲染（藏着，或集合关了），画面里演的还是旧的 {short(g)}（第{f}帧）。把新的打开渲染，旧的删掉',6,frames=[f])
        else:R.add(MUST if r>.75 and inpic(g) else LOOK,'道具',f'新{kd} {short(n)} 和旧的 {short(g)} 叠在一起（包围盒重叠 {r*100:.0f}%，第{f}帧）。旧占位没删干净：删掉 {short(g)}，动画先接到新的上',5 if r>.75 else 3,frames=[f])
    no=[n for n in hn-vis if not any(k[0]==n for k in ov)]
    R.add(DATA,'道具',f'主角道具 {len(c.hs)} 件：{"、".join(f"{short(n)}"+("" if n in vis else "（这一镜没参与渲染）") for _,n,_,_ in c.hs[:8])}'+('；版本最新' if okk and not old and not unk and c.hsha else '；版本没核对上（取不到远端）' if not c.hsha else ''))

LIBS=('look.py','look_post.py','text3d.py','subs.py','hero.py')
def git(c,*a,t=12):
    import subprocess
    return subprocess.run(['git','-C',c.C,*a],capture_output=True,text=True,timeout=t,env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0'))
def libs(c):
    """公用库是不是 origin/claude/film 的最新版；取不到就跳过"""
    import hashlib
    try:
        t=getattr(c,'fetch',None)
        if t:t.join(6)
        r=git(c,'ls-tree','origin/claude/film:cluster/lib')
        if r.returncode:return
        new={l.split('\t')[1]:l.split()[2] for l in r.stdout.splitlines() if '\t' in l};old=[];mod=[]
        for n in LIBS:
            p=os.path.join(c.C,'lib',n)
            if n not in new or not os.path.exists(p):continue
            b=open(p,'rb').read();h=hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
            if h==new[n]:continue
            q=git(c,'log','--format=','--raw','--no-abbrev','origin/claude/film','--','cluster/lib/'+n) if False else git(c,'log','--format=','--raw','--no-abbrev','origin/claude/film','--',':/cluster/lib/'+n);(old if h in q.stdout else mod).append(n)
        if old or mod:
            A=old+mod;w='；'.join(x for x in(old and '、'.join(old)+' 是旧版',mod and '、'.join(mod)+' 跟总库对不上（旧版或自己改过）') if x)
            c.R.add(LOOK,'资源',f'公用库不是最新：{w}。重取：git fetch origin claude/film && git checkout origin/claude/film -- '+' '.join('cluster/lib/'+n for n in A),2.2)
    except Exception:pass

def output(c,js):
    R=c.R;mu,lo=R.pick(MUST),R.pick(LOOK);T=time.time()-T00
    def group(X):
        g=collections.defaultdict(list)
        for x in X:g[x['cat']].append(x)
        for k in g:g[k].sort(key=lambda x:-x['score'])
        return sorted(g.items(),key=lambda q:-q[1][0]['score'])
    P=lambda *a:print('[check]',*a)
    print();P(f'结论 {c.a.take}：'+('可以交。' if not mu and not lo else f'{len(mu)} 处必须改，{len(lo)} 处建议看一眼。')+f'（{c.N} 帧，抽 {len(c.F)} 个时刻，用时 {time.time()-c.t0:.0f} 秒）')
    n=0
    for lv in(MUST,LOOK):
        X=R.pick(lv)
        if not X:continue
        print(f'—— {lv} ——')
        for k,v in group(X):
            m=8 if lv==MUST else 5
            for x in v[:m]:n+=1;print(f' {n}. [{k}] {x["msg"]}')
            if len(v)>m:print(f'    [{k}] 还有 {len(v)-m} 条类似的，--json 里有全部')
    print(f'—— {DATA} ——')
    for x in R.pick(DATA):print(f' · [{x["cat"]}] {x["msg"]}')
    for x in dict.fromkeys(c.notes):print(f' · [说明] {x}')
    if js:
        p=os.path.join(c.C,'work','check');os.makedirs(p,exist_ok=True);p=os.path.join(p,c.a.take+'.json')
        json.dump(dict(take=c.a.take,frames=c.N,samples=c.F,seconds=round(time.time()-c.t0,1),must=len(mu),look=len(lo),vram_gb=round(getattr(c,'vram',0),1),items=sorted(R.r,key=lambda x:({MUST:0,LOOK:1,DATA:2}[x['level']],-x['score'])),notes=list(dict.fromkeys(c.notes))),open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1,default=float);P('写了',p)
    return 1 if mu else 0

def main():
    A=argparse.ArgumentParser();A.add_argument('take');A.add_argument('--subject');A.add_argument('--json',action='store_true');A.add_argument('--samples',type=int,default=0);A.add_argument('--budget',type=float,default=60);A.add_argument('--debug',action='store_true')
    a=A.parse_args(sys.argv[sys.argv.index('--')+1:]);c=Check(a)
    sb=a.subject or c.J.get('subject') or '';sb=sb if isinstance(sb,list) else str(sb).split(',');c.pat=[q.strip() for q in sb if q.strip()]
    def step(n,f):
        t=time.time()
        try:f(c)
        except Exception as e:
            c.notes.append(f'“{n}”这一项没查成（{type(e).__name__}: {e}），其余照常');c.err=True
            if a.debug:traceback.print_exc()
        if a.debug:print(f'[check] {n} {time.time()-t:.1f}s',flush=True)
    import threading
    need=[]
    try:need=hero_start(c)
    except Exception as e:c.hs=[];c.hsrc=set();c.notes.append(f'主角道具没查成（{e}）')
    def fe():
        try:git(c,'fetch','-q','--no-tags','origin','+refs/heads/claude/film:refs/remotes/origin/claude/film',t=25)
        except Exception:pass
        try:hero_fetch(c,need)
        except Exception:pass
    c.fetch=threading.Thread(target=fe,daemon=True);c.fetch.start()
    if c.N<1:c.R.add(MUST,'资源','take.json 的 frames 不对',9)
    if not c.s.camera:c.R.add(MUST,'镜头','没有机位',9)
    if c.R.r:c.F=[];return output(c,a.json)
    step('资源',assets);c.prep();c.track();c.sample()
    for n,f in(('主体',subject),('镜头',camera),('穿模',contacts),('光',lighting),('动静',motion),('近景',quality),('显存',perf),('悬空',floating),('字幕',subs),('道具',heroes),('公用库',libs)):step(n,f)
    return output(c,a.json)
if __name__=='__main__':
    try:code=main()
    except SystemExit as e:code=3 if e.code else 0
    except BaseException:traceback.print_exc();print('[check] 本脚本自己出错了（退出码 3），不是你的镜有问题；把上面几行发给主编');code=3
    sys.stdout.flush();sys.stderr.flush();os._exit(code)
