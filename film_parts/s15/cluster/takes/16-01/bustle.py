"""render script"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector as V, Matrix, noise
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'lib'))
import text3d as T
D=bpy.data; PI=math.pi
_SP={}

def _S(): return bpy.context.scene
def _col():
    c=D.collections.get('BUSTLE') or D.collections.new('BUSTLE')
    if c.name not in _S().collection.children: _S().collection.children.link(c)
    return c
def obj(n,data,parent=None,loc=(0,0,0),rot=(0,0,0)): o=D.objects.new(n,data); _col().objects.link(o); o.parent=parent; o.location=loc; o.rotation_euler=rot; return o
def env(f,s,tau=26): return 1.0 if s is None or f<=s else math.exp(-(f-s)/tau)
def frames(step=2): S=_S(); return range(S.frame_start-1,S.frame_end+2+step,step)
_KEYS={}; _ICE=[]
def kf(idb,path,f,val):
    """render script"""
    for i,v in enumerate(val if hasattr(val,'__len__') else (val,)): _KEYS.setdefault((idb,path,i),{})[f]=float(v)
def key(o,f,loc=None,rot=None,scale=None,hide=None):
    if loc is not None: kf(o,'location',f,loc)
    if rot is not None: kf(o,'rotation_euler',f,rot)
    if scale is not None: kf(o,'scale',f,scale)
    if hide is not None: kf(o,'hide_render',f,hide); kf(o,'hide_viewport',f,hide)
def flush():
    """render script"""
    if _ICE: _pour()
    bags={}
    for (idb,path,i),ks in _KEYS.items():
        b=bags.get(idb)
        if b is None:
            ad=idb.animation_data or idb.animation_data_create(); a=D.actions.new('B_'+idb.name); sl=a.slots.new(id_type=idb.id_type,name=idb.name); ad.action=a; ad.action_slot=sl
            b=bags[idb]=a.layers.new('L').strips.new(type='KEYFRAME').channelbag(sl,ensure=True)
        c=b.fcurves.new(path,index=i); fr=sorted(ks); c.keyframe_points.add(len(fr)); co=[]
        for f in fr: co+=(f,ks[f])
        c.keyframe_points.foreach_set('co',co); step='hide' in path
        for k in c.keyframe_points: k.interpolation='CONSTANT' if step else 'LINEAR'
        c.update()
    _KEYS.clear(); _S().frame_set(_S().frame_current)
def mat(n,col,rough=.5,metal=0,coat=0,trans=0,em=0,ior=1.45,alpha=1):
    m=D.materials.get(n)
    if m: return m
    m=D.materials.new(n); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal
    I['Coat Weight'].default_value=coat; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior; I['Alpha'].default_value=alpha
    if em: I['Emission Color'].default_value=(*col,1); I['Emission Strength'].default_value=em
    return m
def mesh(n,v,f,m,smooth=False):
    me=D.meshes.new(n); me.from_pydata(v,[],f); me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return me
def disc(n,r,z,m,seg=64,dome=0,rings=1):
    v=[(0,0,z+dome)]; f=[]
    for k in range(1,rings+1):
        a=k/rings
        for i in range(seg): t=2*PI*i/seg; v.append((r*a*math.cos(t),r*a*math.sin(t),z+dome*math.sqrt(max(0,1-a*a))))
    for i in range(seg): f.append((0,1+i,1+(i+1)%seg))
    for k in range(rings-1):
        for i in range(seg): a=1+k*seg; j=(i+1)%seg; f.append((a+i,a+seg+i,a+seg+j,a+j))
    return mesh(n,v,f,m,True)
def foam(): return sorted((o.data for o in D.objects if o.name.startswith('泡沫箱') and not o.name.startswith('泡沫箱_') and o.type=='MESH' and len(o.data.polygons)==14),key=lambda m:m.name)[:12]
def kicks(r,stop,first=None,gap=(70,130)):
    """render script"""
    f=first if first is not None else _S().frame_start-r.randint(5,60); out=[]
    while f<_S().frame_end and (stop is None or f<stop): out.append(f); f+=r.randint(*gap)
    return out
def swing(f,ks,w,tau,stop,amp=1):
    """render script"""
    s=0
    for i,k in enumerate(ks):
        t=(f-k)/30
        if t>0: s+=(1 if i%2 else -1)*math.exp(-t/tau)*math.sin(w*t)
    return amp*s*env(f,stop,30)

def _links(ends,m):
    """render script"""
    w=.0025; Lc=.025; W=.0068; pitch=Lc-2*w-.0004; path=[]
    for i in range(28):
        t=2*PI*i/28; path.append((W*math.cos(t),W*math.sin(t)+(Lc/2-W)*(1 if math.sin(t)>=0 else -1)))
    vs=[];fs=[]
    for A,B in ends:
        d=B-A; n=max(1,round(d.length/pitch)); st=d/n; q=d.to_track_quat('Y','Z').to_matrix()
        for k in range(n):
            M=q@Matrix.Rotation((k%2)*PI/2+.12*math.sin(k*2.3),3,'Y'); c=A+st*(k+.5); b=len(vs)
            for i in range(28):
                p=V((path[i][0],path[i][1],0)); u=V((path[(i+1)%28][0]-path[i-1][0],path[(i+1)%28][1]-path[i-1][1],0)).normalized(); o_=V((u.y,-u.x,0))
                for j in range(8): a=2*PI*j/8; vs.append(tuple(c+M@(p+o_*w*math.cos(a)+V((0,0,w*math.sin(a))))))
            fs+=[(b+i*8+j,b+((i+1)%28)*8+j,b+((i+1)%28)*8+(j+1)%8,b+i*8+(j+1)%8) for i in range(28) for j in range(8)]
    return mesh('PAN_CHAIN',vs,fs,m,True)
def _split(me):
    """render script"""
    if me.name in _SP: return _SP[me.name]
    out=[]
    for low in(False,True):
        b=bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b,geom=[f for f in b.faces if (max(v.co.z for v in f.verts)<=1.80)!=low or (not low and me.materials[f.material_index].name in('灰漆','白塑料','红塑料'))],context='FACES')
        if low:
            zi=[m_.name for m_ in me.materials].index('镀锌'); seen=set(); Q={}; kill=[]
            for v0 in b.verts:
                if v0 in seen: continue
                isl=[v0]; seen.add(v0)
                for v in isl:
                    for e_ in v.link_edges:
                        w_=e_.other_vert(v)
                        if w_ not in seen: seen.add(w_); isl.append(w_)
                if len(isl)==8 and isl[0].link_faces and isl[0].link_faces[0].material_index==zi and 1.2<isl[0].co.z<1.66: c_=sum((v.co for v in isl),V())/8; Q.setdefault((c_.x>-.0072 if abs(c_.x)<.01 else c_.x>0,c_.y>0),[]).append(c_); kill+=isl
            ends=[(min(c_,key=lambda q:q.z),V((0,0,1.622))+V((min(c_,key=lambda q:q.z).x,min(c_,key=lambda q:q.z).y,0))*.018) for c_ in Q.values() if len(c_)>10]
            if len(ends)==4: bmesh.ops.delete(b,geom=kill,context='VERTS'); lm=_links(ends,me.materials[zi]); b.from_mesh(lm)
            print('PAN CHAIN',me.name,len(ends),[len(c_) for c_ in Q.values()])
        m=D.meshes.new(me.name+('_PAN' if low else '_HEAD')); b.to_mesh(m); b.free()
        for x in me.materials: m.materials.append(x)
        out.append(m)
    ix={m.name:i for i,m in enumerate(me.materials)}; vs=lambda n:[me.vertices[i].co for p in me.polygons if p.material_index==ix[n] for i in p.vertices]
    red=vs('红塑料'); wh=[v for v in vs('白塑料') if v.z>1.75]; mn=lambda a,k:min(v[k] for v in a); mx=lambda a,k:max(v[k] for v in a)
    d=(((mn(wh,0)+mx(wh,0))/2,min(mn(red,1),mn(wh,1))-.003,(mn(wh,2)+mx(wh,2))/2),(mx(wh,2)-mn(wh,2))/2)
    _SP[me.name]=(*out,d); return _SP[me.name]
_DIAL={}
def _dial(r):
    k=round(r,3)
    if k in _DIAL: return _DIAL[k]
    blk=mat('DIAL_INK',(.01,.01,.012),.5); v=[];f=[]
    for i in range(100):
        a=2*PI*i/100; lo=.80 if i%10==0 else .85 if i%5==0 else .885; hw=.010 if i%10==0 else .005; n=len(v)
        for rr,s in((lo,-1),(lo,1),(.93,1),(.93,-1)): v.append((rr*r*math.sin(a)+s*hw*r*math.cos(a),rr*r*math.cos(a)-s*hw*r*math.sin(a),.0006))
        f.append((n+3,n+2,n+1,n))
    g=mat('DIAL_GLASS',(1,1,1),0,0,0,1,ior=1.05); txt=[]
    def lab(t,s,p):
        c=D.curves.new('DIAL_'+t,'FONT'); c.body=t; c.font=T.font('NotoSansSC-Bold.otf'); c.size=s; c.align_x='CENTER'; c.align_y='CENTER'; c.materials.append(blk); txt.append((c,p))
    for i in range(10): a=2*PI*i/10; lab(str(i*5),r*.19,(r*.66*math.sin(a),r*.66*math.cos(a),.0007))
    lab('LB',r*.17,(0,-r*.36,.0007))
    nd=mesh('NEEDLE',[(-.028*r,-.24*r,0),(.028*r,-.24*r,0),(.010*r,.86*r,0),(-.010*r,.86*r,0),(-.028*r,-.24*r,.0012),(.028*r,-.24*r,.0012),(.010*r,.86*r,.0012),(-.010*r,.86*r,.0012)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat('DIAL_RED',(.6,.012,.01),.35))
    dm=mat('DIAL',(.62,.59,.48),.35,0,.3)
    if not dm.get('old'): _old(dm,(.62,.59,.48),(.24,.15,.07),(.66,.80),(.25,.5),18)
    _DIAL[k]=(disc('DIAL_FACE',r*.97,0,dm),mesh('DIAL_TICKS',v,f,blk),txt,nd,disc('DIAL_HUB',r*.07,.0062,blk),disc('DIAL_GLASS',r*.99,.007,g,64,.006,6)); return _DIAL[k]
def _old(m,base,under,at=(.60,.66),rough=(.34,.75),sc=26):
    """render script"""
    nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord')
    def nz(sc,det=6,st=None):
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=.62; v=tc.outputs['Object']
        if st: p=N.new('ShaderNodeMapping'); p.inputs['Scale'].default_value=st; L.new(v,p.inputs[0]); v=p.outputs[0]
        L.new(v,n.inputs['Vector']); return n.outputs[0]
    def mr(x,a,b_,c,d): n=N.new('ShaderNodeMapRange'); L.new(x,n.inputs[0]); [setattr(n.inputs[k+1],'default_value',v) for k,v in enumerate((a,b_,c,d))]; return n.outputs[0]
    def mx(f,a,c): n=N.new('ShaderNodeMix'); n.data_type='RGBA'; L.new(f,n.inputs[0]); [L.new(q,n.inputs[k]) if hasattr(q,'links') else setattr(n.inputs[k],'default_value',(*q,1)) for k,q in((6,a),(7,c))]; return n.outputs[2]
    chip=mr(nz(sc),*at,0,1); run=mr(nz(34,4,(1,.12,1)),.54,.72,0,.55); c=mx(run,base,(.17,.085,.035)); c=mx(mr(nz(9,3),.45,.75,0,.4),c,tuple(q*.45 for q in base)); L.new(mx(chip,c,under),b.inputs['Base Color'])
    L.new(mr(nz(60,4),.35,.65,*rough),b.inputs['Roughness']); bp=N.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.0007; L.new(chip,bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal']); m['old']=1
def _drum(r):
    """render script"""
    if ('drum',r) in _DIAL: return _DIAL['drum',r]
    pm=mat('DRUM_ENAMEL',(.33,.36,.33),.4,0,.25); bm_=mat('DRUM_NICKEL',(.50,.47,.42),.24,1)
    if not pm.get('old'): _old(pm,(.33,.36,.33),(.055,.028,.015)); _old(bm_,(.50,.47,.42),(.16,.10,.05),(.62,.72),(.16,.52),48)
    def lathe(n,P,m,seg=96):
        v=[(q*math.cos(2*PI*i/seg),q*math.sin(2*PI*i/seg),z) for q,z in P for i in range(seg)]; f=[(k*seg+i,(k+1)*seg+i,(k+1)*seg+(i+1)%seg,k*seg+(i+1)%seg) for k in range(len(P)-1) for i in range(seg)]; me=mesh(n,v,f,m,True); me.set_sharp_from_angle(angle=.9); return me
    a=lathe('DRUM_BEZEL',[(r*q,z) for q,z in((.955,.004),(.965,.012),(1.0,.0165),(1.045,.0165),(1.075,.0125),(1.085,.004),(1.085,-.010))],bm_)
    c=lathe('DRUM_CASE',[(r*q,z) for q,z in((1.06,-.006),(1.14,-.0065),(1.185,-.010),(1.205,-.018),(1.21,-.030),(1.21,-.088),(1.19,-.101),(1.13,-.110),(.72,-.118),(.70,-.126),(.20,-.128),(.001,-.128))],pm)
    b=bmesh.new()
    for i in range(6):
        t=PI/6+i*PI/3; M=Matrix.Translation((r*1.135*math.cos(t),r*1.135*math.sin(t),-.0045)); bmesh.ops.create_cone(b,cap_ends=True,segments=20,radius1=.0052,radius2=.0040,depth=.0036,matrix=M)
    s_=D.meshes.new('DRUM_SCREWS'); b.to_mesh(s_); b.free(); s_.materials.append(bm_)
    b=bmesh.new()
    for sy,h in((1,.055),(-1,.030)): bmesh.ops.create_cone(b,cap_ends=True,segments=28,radius1=.021,radius2=.015,depth=h,matrix=Matrix.Translation((0,sy*(r*1.19+h/2-.006),-.055))@Matrix.Rotation(-sy*PI/2,4,'X'))
    k=D.meshes.new('DRUM_NECK'); b.to_mesh(k); b.free(); k.materials.append(bm_); _DIAL['drum',r]=(a,c,s_,k); return _DIAL['drum',r]
def scale(src,parent,loc,rotz,stop,seed,first=None,amp=1,fish=None,toss_from=None,toss_at=None,base=.14,load=.12):
    """render script"""
    r=random.Random(f'scale{seed}'); hi,lo,(dc,dr)=_split(src); top=obj('SCALE_TOP',None,parent,V(loc)+V((0,0,6.6))); yaw=obj('SCALE_YAW',None,top,(0,0,-6.6),(0,0,rotz)); obj('SCALE_HEAD',hi,yaw)
    hub=obj('SCALE_HUB',None,yaw,(0,0,1.80)); obj('SCALE_PAN',lo,hub,(0,0,-1.80)); d=obj('SCALE_DIAL',None,yaw,dc,(PI/2,0,0)); fc,tk,tx,nd,hb,gl=_dial(dr)
    obj('DIAL_FACE',fc,d); obj('DIAL_TICKS',tk,d); obj('DIAL_HUB',hb,d); obj('DIAL_GLASS',gl,d).visible_shadow=False
    for c,p in tx: obj('DIAL_NUM',c,d,p)
    [obj(q.name,q,d) for q in _drum(dr)]; n=obj('NEEDLE',nd,d,(0,0,.004)); ks=kicks(r,stop,first)
    if toss_at: ks=sorted([k for k in ks if abs(k-toss_at)>40]+[toss_at])
    lv=[base+(load if toss_at and k>=toss_at else 0)+(0 if k==toss_at else r.uniform(-.035,.035)) for k in ks]; a1=r.uniform(.05,.075)*amp; ph=r.uniform(0,6)
    for f in frames(2):
        x=swing(f,ks,4.0,1.9,stop,a1); y=swing(f-5,ks,3.7,2.1,stop,a1*.6);
        td=(f-toss_at)/30 if fish and toss_at else -1; tl=0 if td<=0 else (1-math.exp(-td*7)*math.cos(td*9)); key(hub,f,rot=(x+.030*tl,y+.085*tl,swing(f,ks,1.7,2.5,stop,a1*1.4)))
        key(top,f,rot=(-x*.10,-y*.10,0))
        w=base
        for k,l in zip(ks,lv):
            t=(f-k)/30
            if t>0: w=l+(w-l)*math.exp(-t*2.6)*math.cos(t*10.5)
        w+=.0035*env(f,stop,14)*math.sin(f*.9+ph); key(n,f,rot=(0,0,-2*PI*w))
    if fish and toss_at:
        own=callable(fish); rest=V((.085,.004,-.754)) if own else V((.02,0,-.735)); e=(.0,0,3.02) if own else (.05,0,1.2+r.uniform(-.3,.3)); toss(fish,parent,toss_from,V(loc)+V((0,0,1.055)),toss_at,(.05,0,rotz+e[2]),vanish=True); q=obj('FISH_IN_PAN',None if own else fish,hub,rest,e)
        for o in (fish(q) if own else [q]): key(o,_S().frame_start-2,hide=True); key(o,toss_at,hide=False)
        for k,z in((toss_at,0),(toss_at+3,.022),(toss_at+6,0)): key(q,k,loc=rest+V((0,0,z)))
    return top
def toss(me,parent,a,b,land,rot,vanish=False,dur=17):
    """render script"""
    a,b=V(a),V(b); own=callable(me); o=obj('TOSSED',None if own else me,parent); vis=me(o) if own else [o]; T0=dur/30; vz=(b.z-a.z+4.9*T0*T0)/T0
    for i in range(dur+1):
        t=i/30; u=i/dur; p=a.lerp(b,u); p.z=a.z+vz*t-4.9*t*t; key(o,land-dur+i,loc=p,rot=(rot[0]+(1-u)*1.1,rot[1]-(1-u)*2.2,rot[2]+(1-u)*1.5))
    for q in vis:
        key(q,min(_S().frame_start,land-dur)-2,hide=True); key(q,land-dur,hide=False)
        if vanish: key(q,land,hide=True)
    return o

_CH=[]
def _ice_mat():
    """render script"""
    m=D.materials.get('ICE_CHUNK')
    if m: return m
    m=mat('ICE_CHUNK',(.93,.975,1),.03,0,0,1,ior=1.31); nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']; out=next(n for n in N if n.type=='OUTPUT_MATERIAL')
    tc=N.new('ShaderNodeTexCoord'); oi=N.new('ShaderNodeObjectInfo'); ad=N.new('ShaderNodeVectorMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=(31,17,47); L.new(oi.outputs['Random'],ad.inputs[0]); L.new(tc.outputs['Object'],ad.inputs[2])
    def nz(sc,det): n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; L.new(ad.outputs[0],n.inputs['Vector']); return n.outputs[0]
    def mr(x,a,b_,c,d): n=N.new('ShaderNodeMapRange'); L.new(x,n.inputs[0]); [setattr(n.inputs[k+1],'default_value',v) for k,v in enumerate((a,b_,c,d))]; return n.outputs[0]
    def mix(f,a,c): n=N.new('ShaderNodeMixShader'); (L.new(f,n.inputs[0]) if hasattr(f,'links') else setattr(n.inputs[0],'default_value',f)); L.new(a,n.inputs[1]); L.new(c,n.inputs[2]); return n.outputs[0]
    bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.2; bp.inputs['Distance'].default_value=.05; L.new(nz(3,2),bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=7; L.new(ad.outputs[0],vo.inputs['Vector']); mx=N.new('ShaderNodeMath'); mx.operation='MAXIMUM'; L.new(mr(nz(1.5,5),.42,.62,.35,.85),mx.inputs[0]); L.new(mr(vo.outputs['Distance'],.10,.22,.9,0),mx.inputs[1])
    d=N.new('ShaderNodeBsdfDiffuse'); t=N.new('ShaderNodeBsdfTranslucent'); g=N.new('ShaderNodeBsdfGlossy'); f=N.new('ShaderNodeFresnel'); f.inputs['IOR'].default_value=1.31; g.inputs['Roughness'].default_value=.06; [setattr(q.inputs[0],'default_value',(.82,.90,.95,1)) for q in(d,t)]
    L.new(mix(mx.outputs[0],b.outputs[0],mix(f.outputs[0],mix(.5,d.outputs[0],t.outputs[0]),g.outputs[0])),out.inputs[0]); N.new('NodeFrame').name='LOOK'; return m
def _chunks():
    if _CH: return _CH
    m=_ice_mat(); r=random.Random(5)
    for i in range(12):
        b=bmesh.new(); q=V((1,r.uniform(.6,1),r.uniform(.4,.8)))
        for _ in range(12): d=V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized()*r.uniform(.42,.56); b.verts.new((d.x*q.x,d.y*q.y,d.z*q.z))
        bmesh.ops.convex_hull(b,input=b.verts); bmesh.ops.delete(b,geom=[v for v in b.verts if not v.link_faces],context='VERTS'); bmesh.ops.subdivide_edges(b,edges=b.edges,cuts=2,use_grid_fill=True)
        for _ in range(3): bmesh.ops.smooth_vert(b,verts=b.verts,factor=.42,use_axis_x=True,use_axis_y=True,use_axis_z=True)
        me=D.meshes.new('ICE_CHUNK'); b.to_mesh(me); b.free(); me.materials.append(m)
        for p in me.polygons: p.use_smooth=True
        _CH.append(me)
    return _CH
def ice(target,frame,n=70,spread=(.35,.30),frm=(1.1,-.5,.75),size=(.008,.03),seed=0,spray=7,floor=.86):
    """render script"""
    _ICE.append((V(target),frame,n,spread,frm,size,seed,spray,floor))
ROLL_OFF=()
def _pour():
    S=_S(); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); jobs=[]
    for t,frame,n,spread,frm,size,seed,spray,floor in _ICE:
        r=random.Random(f'ice{seed}{frame}')
        for i in range(n):
            p=t+V((r.gauss(0,spread[0]*.5),r.gauss(0,spread[1]*.5),0)); h=S.ray_cast(dg,p+V((0,0,.55)),V((0,0,-1)),distance=1.0); s=r.uniform(*size)*(1 if r.random()<.8 else 1.4)
            p.z=(h[1].z if h[0] else floor)+s*.25; a=t+V(frm)+V((r.gauss(0,.10),r.gauss(0,.10),r.gauss(0,.08))); db=(p-a)*r.uniform(.02,.12); db.z=0; g=S.ray_cast(dg,p+db+V((0,0,.2)),V((0,0,-1)),distance=.5); q=p+db; q.z=(g[1].z if g[0] else p.z)+s*.25
            if q.z<p.z-.12: q=p.copy()
            if ROLL_OFF and s>.0055 and any(w[0] and w[4].name.startswith(ROLL_OFF) for w in(h,g)):
                q=None
                for _ in range(8):
                    a_=r.uniform(0,2*PI); d_=r.uniform(.05,.17); c_=S.ray_cast(dg,V((p.x+d_*math.cos(a_),p.y+d_*math.sin(a_),p.z+.12)),V((0,0,-1)),distance=.4)
                    if c_[0] and not c_[4].name.startswith(ROLL_OFF) and c_[1].z>.74: q=c_[1]+V((0,0,s*.25)); break
                if q is None: continue
            jobs.append((p,q,a,s,int(frame+r.gauss(0,spray*.5)),r.randint(9,13),V((r.uniform(-3,3),r.uniform(-3,3),r.uniform(-3,3))),r.uniform(.01,.07),i%12,2 if n>40 else 3))
    _ICE.clear()
    for p,q,a,s,land,dur,R0,hb,ci,st in jobs:
        T0=dur/30; vz=(p.z-a.z+4.9*T0*T0)/T0; o=obj('ICE',_chunks()[ci]); o.scale=(s,)*3
        for k in range(0,dur,st): t1=k/30; w=a.lerp(p,k/dur); w.z=a.z+vz*t1-4.9*t1*t1; key(o,land-dur+k,loc=w)
        key(o,land-dur,rot=R0*3); key(o,land,loc=p,rot=R0); key(o,land+3,loc=p.lerp(q,.5)+V((0,0,hb))); key(o,land+6,loc=q,rot=R0*.7); key(o,land+9,loc=q+V((0,0,hb*.12))); key(o,land+11,loc=q)
        key(o,min(S.frame_start,land-dur)-2,hide=True); key(o,land-dur,hide=False)

def conveyor(parent,x,y0,stop,seed,L=3.8,z=.72):
    r=random.Random(f'conv{seed}'); st=mat('TRACK_STEEL',(.42,.43,.44),.33,1); rub=mat('TRACK_ROLL',(.55,.56,.57),.22,1); v=[];f=[]
    def bx(a,b):
        n=len(v); v.extend([(a[0],a[1],a[2]),(b[0],a[1],a[2]),(b[0],b[1],a[2]),(a[0],b[1],a[2]),(a[0],a[1],b[2]),(b[0],a[1],b[2]),(b[0],b[1],b[2]),(a[0],b[1],b[2])]); f.extend([(n+3,n+2,n+1,n),(n+4,n+5,n+6,n+7),(n,n+1,n+5,n+4),(n+1,n+2,n+6,n+5),(n+2,n+3,n+7,n+6),(n+3,n,n+4,n+7)])
    for s in(-1,1):
        bx((s*.27-.012,0,z-.07),(s*.27+.012,L,z+.012))
        for y in(.25,L/2,L-.25): bx((s*.27-.02,y-.02,0),(s*.27+.02,y+.02,z-.07))
    for y in(.25,L/2,L-.25): bx((-.27,y-.012,.22),(.27,y+.012,.25))
    root=obj('TRACK',mesh('TRACK',v,f,st),parent,(x,y0,0)); v=[];f=[]
    for i in range(int(L/.105)):
        y=.06+i*.105; n=len(v)
        for k in range(12):
            a=2*PI*k/12
            for q in(-.255,.255): v.append((q,y+.022*math.cos(a),z-.022+.022*math.sin(a)))
        f.extend([(n+2*k,n+2*k+1,n+(2*k+3)%24,n+(2*k+2)%24) for k in range(12)])
    obj('ROLLERS',mesh('ROLLERS',v,f,rub,True),root); F=foam(); N=3; room=L-N*.68-.08; ks=kicks(r,stop,_S().frame_start+r.randint(-20,14),(46,84)); st=[min(room/max(3,len(ks)),.5)*r.uniform(.8,1.1) for _ in ks]; bs=[]
    for i in range(N):
        gap=(N-1-i)*.05; b=obj('TRACK_BOX',r.choice(F),root,(r.uniform(-.02,.02),0,z+.002),(0,0,PI/2+r.uniform(-.03,.03))); bs.append((b,.36+i*.68,r.uniform(1,3)*i,r.uniform(-.02,.02)))
    for fr in frames(2):
        for b,y,lag,wob in bs:
            p=0
            for k,s in zip(ks,st):
                t=(fr-k-lag)/30
                if t>0: p+=s*(1-math.exp(-t*2.8))
            key(b,fr,loc=(b.location.x,min(y+p,L-.34-(.68*(N-1)-(y-.36))),z+.002+.0015*math.sin(fr*1.7+lag)*(1 if any(0<fr-k<14 for k in ks) else 0)))
    return root
def push_box(parent,x,y,stop,seed,at=None):
    """render script"""
    r=random.Random(f'push{seed}'); F=foam(); root=obj('PUSH',None,parent,(x,y,0)); H=4
    for c in(0,1):
        for k in range(H): obj('STACK',r.choice(F),root,(c*.70+r.uniform(-.02,.02),r.uniform(-.02,.02),k*.33),(0,0,r.uniform(-.03,.03)))
    at=at if at is not None else _S().frame_start+r.randint(20,170); b=obj('PUSHED',r.choice(F),root)
    if stop is not None and at>stop-16: at=stop-16
    for f,u in [(at+i,(i/20)**2*(3-2*i/20)) for i in range(21)]: key(b,f,loc=(.70*(1-u),.02*u,H*.33+.002),rot=(0,0,.07*math.sin(u*PI)+.03*u))
    return root

def crawl(o,stop,seed,reach=.05):
    """render script"""
    r=random.Random(f'lob{seed}'); L=V(o.location); E=V(o.rotation_euler[:]); ph=r.uniform(0,99); s=0; h=V((-math.sin(E.z),math.cos(E.z),0)); n0=noise.noise(V((ph,1,0)))
    for f in frames(3):
        go=max(0,noise.noise(V((f*.022,ph,2)))+.18)*env(f,stop,20); s+=go*.55; key(o,f,loc=L+h*reach*math.sin(s)+V((0,0,.004*go*abs(math.sin(s*7)))),rot=E+V((.05*go*math.sin(s*9),.05*go*math.sin(s*7+1),.22*math.sin(s*.8+n0))))

def hose(loc,rotz,stop,seed):
    """render script"""
    r=random.Random(f'hose{seed}'); root=obj('HOSE',None,None,loc,(0,0,rotz)); g=D.materials.get('绿水管') or mat('HOSE',(.02,.18,.06),.4); c=D.curves.new('HOSE','CURVE'); c.dimensions='3D'; c.bevel_depth=.013; c.bevel_resolution=3; sp=c.splines.new('BEZIER'); pts=[(-1.9,.75,.014),(-1.5,-.25,.014),(-.95,.28,.014),(-.45,-.06,.014),(0,0,.03)]; sp.bezier_points.add(len(pts)-1)
    for b,p in zip(sp.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    c.materials.append(g); obj('HOSE',c,root); wm=mat('HOSE_WATER',(.92,.97,1),.03,0,0,1,ior=1.33); noz=obj('NOZZLE',None,root,(0,0,.03)); v=[];f=[]
    for i in range(23):
        u=i/22; x=u*1.7; zc=max(.006,.012+.16*u-.62*u*u) if u<.35 else .006; w=.010+.17*max(0,u-.18)**1.2; h=max(.004,.010*(1-u))
        for k in range(8): a=2*PI*k/8; v.append((x,w*math.cos(a)*(1+.18*math.sin(u*23+k)),zc+h*math.sin(a)))
        if i: n=(i-1)*8; f.extend([(n+k,n+(k+1)%8,n+8+(k+1)%8,n+8+k) for k in range(8)])
    jet=obj('JET',mesh('JET',v,f,wm,True),noz)
    for fr in frames(3):
        e=env(fr,stop,9); q=.10+.90*e; key(jet,fr,scale=(q*(1+.04*math.sin(fr*1.9)),(.25+.75*e)*(1+.09*math.sin(fr*2.3)),.3+.7*e)); key(noz,fr,rot=(0,0,.16*noise.noise(V((fr*.05,seed*3.1,0)))*e+.05*e*math.sin(fr*.5)))
    dm=_drop(wm)
    for i in range(34):
        o=obj('SPATTER',dm,noz); s=r.uniform(.004,.011); per=r.randint(9,15); f0=_S().frame_start-r.randint(0,per); x0=r.uniform(.35,.75); vx=r.uniform(.8,2.4); vy=r.uniform(-.9,.9); o.scale=(s,s,s*1.5); T0=per/30; vz=4.9*T0
        while f0<_S().frame_end+2:
            if stop is not None and f0>stop+4: key(o,f0,hide=True); key(o,_S().frame_start-20,hide=False); break
            for k in range(0,per,3): t=k/30; key(o,f0+k,loc=(x0+vx*t,vy*t,.01+vz*t-4.9*t*t))
            f0+=per
    return root
def _drop(m):
    me=D.meshes.get('DROP')
    if me: return me
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=2,radius=1); me=D.meshes.new('DROP'); b.to_mesh(me); b.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    return me

def sway(o,pivot,stop,seed,amp=.03,L=4.3,gap=(130,220)):
    r=random.Random(f'sway{seed}'); mw=o.matrix_world.copy(); p=obj('SWAY',None,None,pivot); bpy.context.view_layer.update(); o.parent=p; o.matrix_parent_inverse=Matrix.Translation(-V(pivot)); ks=kicks(r,stop,None,gap); w=math.sqrt(9.8/L); a=r.uniform(0,PI)
    for f in frames(3): s=swing(f,ks,w,5,stop,amp); q=swing(f-9,ks,w,5,stop,amp*.4); key(p,f,rot=(s*math.cos(a)-q*math.sin(a),s*math.sin(a)+q*math.cos(a),0))
    return p
def knock(o,stop,seed,turn=None):
    """render script"""
    r=random.Random(f'card{seed}'); E=V(o.rotation_euler[:]); ks=kicks(r,stop,None,(60,150)); a=r.uniform(.08,.16)
    for f in frames(2):
        z=0
        if turn:
            t=(f-turn)/30; z=PI if t<0 else PI*math.exp(-t*5)*math.cos(t*9)
        key(o,f,rot=E+V((swing(f,ks,17,.35,stop,a),swing(f,ks,13,.4,stop,a*.5),swing(f,ks,7,.6,stop,a*1.4)+z)))
def beacon(parent,loc,stop,seed=0,power=60,far=False):
    m=mat(f'BEACON_{seed}',(1,.32,.02),.3,em=1); ip=f'nodes["Principled BSDF"].inputs[{list(m.node_tree.nodes["Principled BSDF"].inputs).index(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"])}].default_value'; obj('BEACON',disc('BEACON',.06,0,m,24,.11,6),parent,loc); l=D.lights.new('BEACON','POINT'); l.color=(1,.35,.04); l.shadow_soft_size=.06; obj('BEACON_L',l,parent,V(loc)+V((0,0,.24))); S=_S()
    for f in range(S.frame_start-1,S.frame_end+2):
        p=(f+seed*5)%16
        if p in(0,3,4,15) or f==S.frame_start-1 or f==stop:
            on=p<4 and (stop is None or f<stop); kf(l,'energy',f,power if on else 0); kf(m.node_tree,ip,f,30 if on else .3)
def forklift(P,stop=None,seed=1,layers=6):
    """render script"""
    import s16 as K
    r=random.Random(f'fork{seed}'); F=foam(); root=obj('FORK',None); obj('FORK_TRUCK',D.objects['叉车0'].data,root); pal=sorted((o.data for o in D.objects if o.name.startswith('托盘') and o.type=='MESH'),key=lambda m:m.name)[0]; obj('FORK_PALLET',pal,root,(0,-1.28,.20))
    for k in range(layers):
        for i in(-1,1):
            for j in(-1,1):
                if k==layers-1 and i*j<0: continue
                obj('FORK_BOX',r.choice(F),root,(i*.335+r.uniform(-.015,.015),-1.28+j*.235+r.uniform(-.015,.015),.345+k*.33),(0,0,r.uniform(-.04,.04)))
    film=mat('CAB_FILM',(.62,.66,.68),.45,alpha=.92); x,y0,y1,z0,z1=.52,-.42,.85,.95,2.2; obj('CAB_FILM',mesh('CAB_FILM',[(-x,y0,z0),(x,y0,z0),(x,y1,z0),(-x,y1,z0),(-x,y0,z1),(x,y0,z1),(x,y1,z1),(-x,y1,z1)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],film),root)
    beacon(root,(0,.35,2.36),stop,seed=90+seed,power=90); h=D.lights.new('FORK_HEAD','SPOT'); h.energy=260; h.spot_size=1.1; h.spot_blend=.5; h.color=(1,.95,.85); obj('FORK_HEAD',h,root,(.45,-.45,2.1),(math.radians(62),0,PI))
    if stop: kf(h,'energy',stop,260); kf(h,'energy',stop+3,0)
    a0=0
    for f in range(P[0][0]-2,P[-1][0]+3):
        p=K._hermite(P,f); d=K._hermite(P,f+1)-K._hermite(P,f-1)
        if d.length>.004: a0=math.atan2(d.x,-d.y)
        key(root,f,loc=p+V((0,0,.012*min(1,d.length*8)*noise.noise(V((f*.4,3,seed))))),rot=(0,0,a0))
    return root

STALLS=[(-1,38,'摊位_mix_+38'),(1,38,'摊位_snap_+38'),(-1,29,'摊位_eel_+29'),(1,29,'摊位_clam_+29'),(-1,20,'摊位_cod_+20'),(1,20,'摊位_scal_+20'),(1,11,'摊位_扇贝老头_+11'),(-1,5.5,None),(1,2,'摊位_灵车右侧_+2'),(1,-9,'摊位_lob_-9'),(-1,-14.6,'摊位_mix_-15'),
        (1,-26,'摊位_snap_-26'),(-1,-26,'摊位_lob_-26'),(1,-35,'摊位_cod_-35'),(-1,-35,'摊位_clam_-35'),(1,-44,'摊位_mix_-44'),(-1,-44,'摊位_snap_-44'),(1,-53,'摊位_eel_-53'),(-1,-53,'摊位_scal_-53'),
        (1,-62,'摊位_clam_-62'),(-1,-62,'摊位_cod_-62'),(1,-71,'摊位_snap_-71'),(-1,-71,'摊位_mix_-71'),(1,-80,'摊位_lob_-80'),(-1,-80,'摊位_eel_-80'),(1,-89,'摊位_cod_-89'),(-1,-89,'摊位_snap_-89')]
def _boxes(it,M):
    out=[]
    for o in it:
        if o.type!='MESH' or o.hide_render: continue
        q=[M@o.matrix_world@V(c) for c in o.bound_box]; a=[min(p[k] for p in q) for k in range(3)]; b=[max(p[k] for p in q) for k in range(3)]
        if b[2]>.07 and a[2]<1.9 and b[0]-a[0]<7 and b[1]-a[1]<7: out.append((a[0],a[1],b[0],b[1]))
    return out
def _free(bs,x0,y0,x1,y1): return not any(a<x1 and c>x0 and b<y1 and d>y0 for a,b,c,d in bs)
def build(ymin,ymax,stop=None,seed=16,extras=True):
    bpy.context.view_layer.update(); out=[]; skip={o for n in('大棚','BUSTLE','地上东西','停车场') if n in D.collections for o in D.collections[n].all_objects}; room=[o for o in _S().objects if o.type=='MESH' and o not in skip]; world=_boxes(room,Matrix())
    fish={}
    for i,(side,y,name) in enumerate(STALLS):
        if not ymin<=y<=ymax: continue
        s=stop(y) if stop else None; s=None if s is None else int(s); r=random.Random(f'{seed}{side}{y}'); n0=set(_col().objects); k=f'{seed}{side}{y}'
        if name is None: _benny(s,k); out.append(dict(y=y,side=side,stop=s,objs=[o for o in _col().objects if o not in n0])); continue
        e=D.objects[name]; src=e.instance_collection; M=e.matrix_world.copy(); root=obj(f'STALL_{side}_{y}',None,None,e.location,e.rotation_euler); mv=[o for o in src.objects if o.name.startswith(('挂秤','价牌'))]; lob=[o for o in src.objects if '活' in o.name][:9]
        c=D.collections.new(src.name+'_STILL')
        for o in src.objects:
            if o not in mv and o not in lob: c.objects.link(o)
        for q in src.children: c.children.link(q)
        e.instance_collection=c; bs=_boxes(src.objects,Matrix())+[(min(a,c_)-0,min(b,d_),max(a,c_),max(b,d_)) for a,b,c_,d_ in (((M.inverted()@V((q[0],q[1],0)))[:2]+(M.inverted()@V((q[2],q[3],0)))[:2]) for q in world)]
        fs=sorted((o.data for o in src.objects if o.name.startswith('Object_0') and .3<max(o.dimensions)<.95),key=lambda m:m.name)
        for o in mv:
            if o.name.startswith('挂秤'): ta=_S().frame_start+r.randint(25,190); ta=ta if s is None else min(ta,s-25); scale(o.data,root,o.location,o.rotation_euler.z,s,k,fish=fs[0] if fs and ta>_S().frame_start else None,toss_from=(3.1,.6,1.7),toss_at=ta if fs and ta>_S().frame_start else None)
            else:
                q=obj('PRICE',o.data,root,o.location,o.rotation_euler); q.scale=o.scale; tn=_S().frame_start+r.randint(20,220) if r.random()<.5 else None; knock(q,s,k+o.name,tn if tn is None or s is None or tn<s-8 else None)
        for o in lob: q=obj('LOBSTER',o.data,root,o.location,o.rotation_euler); q.scale=o.scale; crawl(q,s,k+o.name,.035)
        for j in range(2):
            f=_S().frame_start+r.randint(10,120)+j*r.randint(90,170)
            if f<_S().frame_end and (s is None or f<s-6): ice(M@V((.75,(-1.45,1.15)[(i+j)%2]+r.uniform(-.5,.5),.95)),f,n=36,spread=(.5,.8),frm=tuple(M.to_3x3()@V((1.3,.2,.7))),size=(.018,.045),seed=k+str(j))
        if extras:
            done=False; y0s=[-1.9,-2.6,-1.2,-3.4,-.4,.4]
            if i%2==0 or y==11:
                for x in(-1.0,-1.2,-1.45,-1.7):
                    for y0 in y0s:
                        if not done and _free(bs,x-.34,y0-.1,x+.34,y0+3.9): conveyor(root,x,y0,s,k); bs.append((x-.34,y0-.1,x+.34,y0+3.9)); done=True
            if not done:
                for x in(-.9,-1.2,-1.5):
                    for y0 in(-3.0,3.0,-3.6,3.6,-2.2,2.2,0):
                        if not done and _free(bs,x-.38,y0-.28,x+1.08,y0+.28): push_box(root,x,y0,s,k); done=True
            if i%3==0:
                for hx,hy in((2.3,-3.6),(2.3,3.6),(1.9,0),(2.6,-2)):
                    p=V((side*hx,y+hy,0))
                    if _free(world,min(p.x,p.x-side*1.9)-.1,p.y-.5,max(p.x,p.x+side*1.9)+.1,p.y+.8): hose(p,PI if side>0 else 0,s,i); break
        out.append(dict(y=y,side=side,stop=s,objs=[o for o in _col().objects if o not in n0]))
    near=lambda y:(int(stop(y)) if stop and stop(y) is not None else None)
    for n in('吊线灯0','吊线灯1','吊线灯2','吊线灯3','吊线灯4'):
        o=D.objects.get(n)
        if o is None: continue
        vs=[v.co for p in o.data.polygons if o.data.materials[p.material_index].name.startswith('灯管') for v in(o.data.vertices[j] for j in p.vertices)]; c=sum((V(v) for v in vs),V())/len(vs)
        if ymin<=c.y<=ymax: sway(o,(c.x,c.y,6.5),near(c.y),n,.045)
    for o in list(D.objects):
        if o.name.startswith('铁钩') and ymin<=o.matrix_world.translation.y<=ymax: p=max((o.matrix_world@V(c) for c in o.bound_box),key=lambda q:q.z); sway(o,p,near(p.y),o.name,.22,.26,(60,140))
    for n,z,q in(('叉车0',2.36,1),('叉车5',2.36,2)):
        o=D.objects[n]; p=o.matrix_world.translation
        if ymin<=p.y<=ymax: beacon(None,(p.x,p.y+(-.35 if q==1 else 0),z),near(p.y),q,45)
    flush(); return out
def _benny(s,k):
    """render script"""
    S=_S(); snap=PAN_FISH or D.objects['Object_0.1069'].data
    for n,sd,fi in(('挂秤_Benny','benny',snap),('挂秤.007','b7',None)):
        o=D.objects[n]; o.hide_render=True; o.hide_viewport=True; ta=BENNY_TOSS if fi and (s is None or BENNY_TOSS<s-20) else None
        scale(o.data,None,o.location,o.rotation_euler.z,s,k+sd,fish=fi if ta else None,toss_from=(-7.9,6.9,1.9),toss_at=ta,amp=.9)
    for n in('价牌0.001','价牌1.002','价牌2'): knock(D.objects[n],s,k+n)
BENNY_TOSS=203; PAN_FISH=None
