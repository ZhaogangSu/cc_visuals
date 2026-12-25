"""render script"""
import bpy,math,random,re,sys,os,glob
from mathutils import Vector as V
import look
WARM={'灯_台灯':.065,'灯_吊灯':.28,'灯_壁灯':.36,'灯_画灯':.38,'灯_门厅':.36}
BULB=(('rm_灯泡',.9),('rm_烛泡',.35),('rm_乳白玻璃',.08))
BIG=('墙漆','天花','线脚','大理石','木地板','地毯','丝绒','米色绒')
SKIP=('羊绒','blanket','cloth','毛毯','ipad','lcd','scr','湿','S22','LOOK','脚印','鱼鳞')
BASE=dict(key=1.0,sky=.30,warm=1.0,rest=.08,lamp='灯_台灯.001',window=1.0,haze=.003,wear=.6,soft=1.4,at=None,win='S',one=True,az=13,alt=16,walls=.45,exposure=2.0)
TABLE=dict(az=18,alt=26,soft=1.2,window=.35,lamp='灯_台灯.003')
MOOD={
 '22-01':dict(at=(6.0,.45,0),soft=.9,lamp='灯_台灯.005',warm=.5),
 '桌':TABLE,'22-02':TABLE,
 '22-03':dict(at=(.75,-2.35,.62)),
 '22-04':dict(at=(.6,-1.5,.2)),
 '22-05':dict(at=(.1,-.6,.1),lamp='灯_台灯.003'),
 '22-06':TABLE,
 '22-07':dict(key=.12,sky=.22,lamp='灯_台灯.003'),
 '22-09':dict(key=.06,sky=.05,lamp='',window=.4,haze=.004),
}
_G={};_NOW={}
def _dir(az,alt):
    """render script"""
    a,b=math.radians(az),math.radians(alt);return V((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),-math.sin(b)))
def _toward(at,win='S'): return (V(at)-V((-4.62,-1.21 if win=='S' else 1.21,1.65))).normalized()
def _shut(side,frame=None):
    """render script"""
    for n,y in(('N',1.65),('S',-1.65)):
        o=bpy.data.objects.get('S22_挡光'+n)
        if not o:
            me=bpy.data.meshes.new('S22_挡光');me.from_pydata([(-4.845,y+a*1.25,z) for a,z in((-1,-.3),(1,-.3),(1,3.0),(-1,3.0))],[],[(0,1,2,3)]);m=bpy.data.materials.new('S22_挡光');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0,0,0,1);m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0;me.materials.append(m)
            o=bpy.data.objects.new('S22_挡光'+n,me);bpy.context.scene.collection.objects.link(o);o.visible_camera=o.visible_glossy=False;o.hide_render=n!=side;_G['shut']=side
    L={'N':[],'S':[]}
    for l in bpy.data.objects:
        if l.type=='LIGHT' and l.name.startswith('灯_窗引导'): L['N' if l.matrix_world.translation.y>0 else 'S'].append(l)
    for n in 'NS':
        for o in [bpy.data.objects['S22_挡光'+n]]+L[n]:
            want=(n!=side) if o.type=='MESH' else (n==side)
            if frame: o.hide_render=_G['shut']!=n if o.type=='MESH' else _G['shut']==n;o.keyframe_insert('hide_render',frame=frame-1);o.hide_render=want;o.keyframe_insert('hide_render',frame=frame)
            else: o.hide_render=want
    _G['shut']=side
def aim(frame,at=None,win='S',az=None,alt=None):
    """render script"""
    if _G.get('shut'): _shut('N' if win=='S' else 'S',frame)
    o=_G['sun'];d=_toward(at,win) if at else _dir(az,alt);e=o.rotation_euler.copy();n=d.to_track_quat('-Z','Y').to_euler('XYZ',e)
    o.keyframe_insert('rotation_euler',frame=frame-1);o.rotation_euler=n;o.keyframe_insert('rotation_euler',frame=frame)
def _emit(mn):
    m=bpy.data.materials.get(mn)
    if not m or not m.use_nodes: return None
    for n in m.node_tree.nodes:
        if n.type=='EMISSION': return n.inputs['Strength']
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED': return n.inputs['Emission Strength']
def _world(cam_s,room_s,tint):
    """render script"""
    nt=bpy.context.scene.world.node_tree;N=nt.nodes;L=nt.links;bg=next(n for n in N if n.type=='BACKGROUND');src=next((l.from_socket for l in L if l.to_node==bg and l.to_socket.name=='Color'),None)
    lp=N.new('ShaderNodeLightPath');mx=N.new('ShaderNodeMix');mx.data_type='FLOAT';mx.inputs[2].default_value=room_s;mx.inputs[3].default_value=cam_s
    ad=N.new('ShaderNodeMath');ad.operation='MAXIMUM';L.new(lp.outputs['Is Camera Ray'],ad.inputs[0]);L.new(lp.outputs['Is Glossy Ray'],ad.inputs[1]);L.new(ad.outputs[0],mx.inputs[0]);L.new(mx.outputs[0],bg.inputs['Strength'])
    if src:
        c=N.new('ShaderNodeMix');c.data_type='RGBA';c.blend_type='MULTIPLY';c.inputs[0].default_value=1;c.inputs[7].default_value=(*tint,1);L.new(src,c.inputs[6]);L.new(c.outputs[2],bg.inputs['Color'])
    assert bg.inputs['Strength'].is_linked;return mx.inputs[2],mx.inputs[3]
def _mul(d,k):
    """render script"""
    d.energy*=k;ad=d.animation_data
    if ad and ad.action:
        for fc in (c for ly in ad.action.layers for st in ly.strips for bg in st.channelbags for c in bg.fcurves if c.data_path=='energy'):
            for q in fc.keyframe_points: q.co.y*=k;q.handle_left.y*=k;q.handle_right.y*=k
def day(cam=None,key=None,haze=None,take=None,mood=None,look_='AgX - Medium High Contrast',**k):
    if not take:
        m=next((m for m in(re.search(r'takes/(22-\d\d)/',a) for a in sys.argv) if m),None);take=m and m.group(1)
    if take=='22-08': return None
    p=dict(BASE);p.update(mood if isinstance(mood,dict) else MOOD.get(take or mood,{}));p.update({a:b for a,b in k.items() if b is not None})
    if key is not None: p['key']=key
    if haze is not None: p['haze']=BASE['haze'] if haze is True else float(haze)
    if set(p)-set(BASE): raise TypeError('s22_light.day 没有这个参数：%s'%(set(p)-set(BASE)))
    sc=bpy.context.scene;v=sc.view_settings;v.view_transform='AgX';v.look=look_;v.exposure=p['exposure'];v.gamma=1
    _G.clear();_NOW.clear();_G.update(warm=[],key=[],sky=[],window=[],air=[])
    for n,c in WARM.items():
        q=bpy.data.collections.get(n)
        for o in (q.objects if q else ()):
            if o.type!='LIGHT': continue
            _mul(o.data,c*p['warm']*(1 if o.name==p['lamp'] else p['rest']));o.data.color=(1,.60,.27);o.visible_camera=False;_G['warm'].append((o.data,'energy',o.data.energy))
    for n,s in BULB:
        q=_emit(n)
        if q: q.default_value=s*p['warm'];_G['warm'].append((q,'default_value',q.default_value))
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.name.startswith('灯_窗引导'): o.data.energy=5.3*p['sky'];o.data.color=(.66,.82,1);o.visible_camera=False;_G['sky'].append((o.data,'energy',o.data.energy))
    a,b=_world(.045*p['window'],.90*p['sky'],(.84,.93,1.06));_G['sky'].append((a,'default_value',a.default_value));_G['window'].append((b,'default_value',b.default_value))
    if p['walls']!=1:
        for n,c in(('rm_墙漆',p['walls']),('rm_天花',p['walls']),('rm_线脚漆',(1+p['walls'])/2)):
            m=bpy.data.materials.get(n);q=m and next((q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
            if q and not q.inputs['Base Color'].is_linked: x=q.inputs['Base Color'].default_value;q.inputs['Base Color'].default_value=(x[0]*c,x[1]*c,x[2]*c,1)
    d=_toward(p['at'],p['win']) if p['at'] else _dir(p['az'],p['alt'])
    if p['one']: _shut('N' if p['win']=='S' else 'S')
    l=bpy.data.lights.new('S22_窗光','SUN');l.energy=3.4*p['key'];l.angle=math.radians(p['soft']);l.color=(.80,.91,1);o=bpy.data.objects.new('S22_窗光',l);sc.collection.objects.link(o);o.location=(-9,-1.5,5);o.rotation_euler=d.to_track_quat('-Z','Y').to_euler();_G['key'].append((l,'energy',l.energy));_G['sun']=o
    _G['day']=_G['key']+_G['sky']+_G['window']
    own=_own(take)
    if p['haze']>0 and 'look.haze(' not in own:
        h=look.haze(p['haze'],box=((-4.45,-3.49,.001),(4.5 if take!='22-01' else 7.69,3.49 if take!='22-01' else 1.59,3.04)));h.name='S22_薄雾';q=h.data.materials[0].node_tree.nodes['Principled Volume'].inputs['Density'];_G['air'].append((q,'default_value',q.default_value))
    if 'look.wear(' in own: _big(.6)
    else: wear(p['wear'])
    return o
def _big(amount): look.wear(amount*.4,only=[m.name for m in bpy.data.materials if any(k in m.name for k in BIG)],bevel=0)
def _own(take):
    """render script"""
    p=next((re.sub(r'take\.py$','',a) for a in sys.argv if re.search(r'takes/22-\d\d/take\.py$',a)),None)
    if not p: return ''
    t=''.join(open(f,encoding='utf-8').read() for f in glob.glob(p+'*.py'));c=os.path.join(p,'../22-03/common34.py')
    return t+(open(c,encoding='utf-8').read() if 'common34' in t and os.path.exists(c) else '')
def wear(amount=.6):
    """render script"""
    if amount>0: _big(amount);look.wear(amount,skip=SKIP)
def _curve(items,ks,which=0):
    """render script"""
    for q,p,b in items:
        for f,m in ks: setattr(q,p,b*m);q.keyframe_insert(p,frame=f)
def level(frame,frames=1,**to):
    """render script"""
    for g,m in to.items():
        a=_NOW.get(g,1);_NOW[g]=m
        for q,p,b in _G[g]:
            for f,x in((frame-1,a),(frame-1+max(1,frames),m)): setattr(q,p,b*x);q.keyframe_insert(p,frame=f)
def _spot(name,energy,angle,size,color,blend):
    l=bpy.data.lights.new(name,'SPOT');l.energy=energy;l.spot_size=angle;l.spot_blend=blend;l.shadow_soft_size=size;l.color=color;o=bpy.data.objects.new(name,l);bpy.context.scene.collection.objects.link(o);o.visible_camera=False;o.rotation_mode='QUATERNION';return o
def sun_patch(keys,radius=.46,crystals=9,gain=1.0,window=(-4.62,-1.21,1.75),color=(1,.90,.74)):
    """render script"""
    from s22 import _spl
    w=V(window);D=20;F=[k[0] for k in keys];P=[V((k[1][0],k[1][1],.02)) for k in keys];I=[V((k[2],0,0)) for k in keys]
    o=_spot('S22_云开',1,2*math.atan(radius/(D+5)),.10,color,.35);l=o.data;l.normalize=True
    for f in range(max(1,F[0]),F[-1]+1):
        t=_spl(P,F,f) if len(F)>1 else P[0];e=max(0,_spl(I,F,f).x) if len(F)>1 else I[0].x;d=(t-w).normalized();o.location=w-d*D;o.rotation_quaternion=d.to_track_quat('-Z','Y');l.energy=e*gain*8*4*math.pi*(D+5)**2
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);l.keyframe_insert('energy',frame=f)
    if crystals: glints([(k[0],k[2]*.8,1.2) for k in keys],n=crystals,rainbow=1,seed=7,low=True)
    return o
def _hit(p,d):
    """render script"""
    t=99
    for i,(a,b) in enumerate(((-4.45,4.5),(-3.5,3.5),(0,3.05))):
        if abs(d[i])>1e-5: t=min(t,((b if d[i]>0 else a)-p[i])/d[i])
    return t
def glints(keys,n=30,rainbow=.35,seed=3,low=False,gain=1.0,center=(.1,-.15,1.70)):
    """render script"""
    from s22 import ev,noise
    r=random.Random(seed);out=[];c=V(center)
    for i in range(n):
        az=2*math.pi*(i+r.random()*.7)/n;el=math.radians(r.uniform(-68,-30) if low else r.uniform(-60,28));d=V((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)));p=c+V((d.x,d.y,0))*r.uniform(.15,.42);D=_hit(p,d);w=r.uniform(.045,.10)
        o=_spot('S22_光斑',1,2*math.atan(w/D),.004,(1,.96,.88),.5);o.location=p;o.scale=(1,r.uniform(.25,.5),1);l=o.data;q0=d.to_track_quat('-Z','Y');spin=r.uniform(0,math.pi)
        if r.random()<rainbow:
            l.use_nodes=True;nt=l.node_tree;e=next(x for x in nt.nodes if x.type=='EMISSION');tc=nt.nodes.new('ShaderNodeTexCoord');s=nt.nodes.new('ShaderNodeSeparateXYZ');dv=nt.nodes.new('ShaderNodeMath');dv.operation='DIVIDE';mr=nt.nodes.new('ShaderNodeMapRange');k=math.tan(l.spot_size/2);mr.inputs[1].default_value=-k*.8;mr.inputs[2].default_value=k*.8
            cr=nt.nodes.new('ShaderNodeValToRGB');E=cr.color_ramp.elements;E[0].position=0;E[0].color=(1,.02,.01,1);E[1].position=1;E[1].color=(.10,.03,1,1)
            for x,q in((.22,(1,.35,.01,1)),(.42,(.75,.9,.08,1)),(.6,(.05,1,.3,1)),(.78,(.03,.45,1,1))): E.new(x).color=q
            L=nt.links;L.new(tc.outputs['Normal'],s.inputs[0]);L.new(s.outputs[0],dv.inputs[0]);L.new(s.outputs[2],dv.inputs[1]);L.new(dv.outputs[0],mr.inputs[0]);L.new(mr.outputs[0],cr.inputs[0]);L.new(cr.outputs[0],e.inputs[0])
        a=r.uniform(.5,1.2);E0=gain*2.2*a*4*math.pi*D*D;ph=r.uniform(0,6.3)
        for f in range(max(1,keys[0][0]),keys[-1][0]+1):
            t=f/30;g=ev(f,[(k[0],k[1]) for k in keys]);sw=math.radians(ev(f,[(k[0],k[2]) for k in keys]))
            from mathutils import Euler
            o.rotation_quaternion=Euler((sw*math.sin(t*3.1+ph*.3),sw*math.cos(t*2.7+ph*.3),0)).to_quaternion()@q0@Euler((0,0,spin)).to_quaternion();o.keyframe_insert('rotation_quaternion',frame=f)
            l.energy=E0*max(0,g)*(1+.35*noise(seed+i,t*1.3));l.keyframe_insert('energy',frame=f)
        out.append(o)
    return out

def _through(o):
    if o.name.startswith('S22_挡光'): return o.hide_render
    return o.hide_render or not o.visible_shadow or o.name.startswith(('S22_','LOOK_')) or any('玻璃' in (m.material.name if m.material else '') and '乳白' not in m.material.name for m in o.material_slots)
class _Tree:
    """render script"""
    def __init__(self,sc,dg):
        import numpy as np;from mathutils.bvhtree import BVHTree
        vs=[];ps=[];self.own=[];self.end=[];off=0;c=0
        for o in sc.objects:
            if o.type not in('MESH','CURVE','FONT') or _through(o): continue
            e=o.evaluated_get(dg);m=e.to_mesh()
            if m and 0<len(m.polygons)<400000:
                m.calc_loop_triangles();n=len(m.vertices);A=np.empty(n*3,np.float32);m.vertices.foreach_get('co',A);M=np.array(e.matrix_world,np.float32);vs.append(A.reshape(-1,3)@M[:3,:3].T+M[:3,3]);T=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',T);ps.append(T.reshape(-1,3)+off);off+=n;c+=len(m.loop_triangles);self.own.append(o);self.end.append(c)
            e.to_mesh_clear()
        self.t=BVHTree.FromPolygons(np.concatenate(vs).tolist(),np.concatenate(ps).tolist(),all_triangles=True)
    def cast(self,p,d,far):
        """render script"""
        import bisect
        h,n,i,_=self.t.ray_cast(p,d,far);q=h if h is not None else p+d*far;g=2 if (p.x+4.63)*(q.x+4.63)<0 else 0
        return (h,n,self.own[bisect.bisect_right(self.end,i)],g) if h is not None else (None,None,None,g)
_TREE=[None,None]
def _cast(sc,dg,p,d,far):
    if _TREE[0]!=sc.frame_current: _TREE[:]=[sc.frame_current,_Tree(sc,dg)]
    return _TREE[1].cast(V(p),d,far)
def _lights(sc,dg):
    out=[]
    for o in sc.objects:
        if o.type!='LIGHT' or o.hide_render: continue
        e=o.evaluated_get(dg);d=e.data;c=d.color;lum=.2126*c[0]+.7152*c[1]+.0722*c[2]
        if d.energy*lum>1e-3: out.append((o.name,d.type,d.energy*lum,e.matrix_world.copy(),d))
    return out
def _direct(sc,dg,Ls,p,n):
    """render script"""
    R={};p=p+n*.002
    for nm,ty,P,M,d in Ls:
        ax=-(M.to_3x3()@V((0,0,1))).normalized();E=0
        if ty=='SUN': pts=[None]
        elif ty=='AREA':
            sx=d.size/2;sy=(d.size_y if d.shape in('RECTANGLE','ELLIPSE') else d.size)/2;pts=[M@V((a*sx,b*sy,0)) for a in(-.6,.6) for b in(-.6,.6)]
        else: pts=[M.translation]
        for q in pts:
            if q is None: v=-ax;D=60
            else: v=q-p;D=v.length;v=v/max(D,1e-6)
            cs=n.dot(v)
            if cs<=0: continue
            if ty=='SUN': f=P
            elif ty=='AREA': cl=-v.dot(ax);f=P*max(0,cl)/(math.pi*D*D)/len(pts)
            else:
                f=P/(4*math.pi*D*D)
                if ty=='SPOT' and -v.dot(ax)<math.cos(d.spot_size/2): f=0
            if f*cs<.002: continue
            h,_n,_o,g=_cast(sc,dg,p,v,D-.03)
            if h is None: E+=f*cs*.86**g
        if E>0: R[nm]=E
    return R
def measure(p,n,frame=None,rays=40,_L=None):
    """render script"""
    sc=bpy.context.scene
    if frame is not None: sc.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get();Ls=_L or _lights(sc,dg);p=V(p);n=V(n).normalized();R=_direct(sc,dg,Ls,p,n);sky=_G['sky'][-1][0].default_value*4.1*.93 if _G.get('sky') else 0
    t=n.orthogonal().normalized();b=n.cross(t);S_=B=0;top=sorted(Ls,key=lambda l:-l[2]*(40 if l[1]=='SUN' else 1))[:3]
    for y in(-2.09,-1.21,1.21,2.09):
        for zz in(.4,1.0,1.6,2.3):
            v=V((-4.62,y,zz))-p;D=v.length;v/=D;c=n.dot(v)
            if c>0 and v.x<0 and _cast(sc,dg,p+n*.003,v,D-.02)[0] is None: S_+=sky*c*-v.x*.82*.6/(D*D)*.86
    for i in range(rays):
        z=math.sqrt((i+.5)/rays);a=i*2.399963;w=math.sqrt(1-z*z);d=t*w*math.cos(a)+b*w*math.sin(a)+n*z;h,hn,o,g=_cast(sc,dg,p+n*.003,d,60)
        if h is not None: hn=hn if hn.dot(d)<0 else -hn;B+=sum(_direct(sc,dg,top,h,hn).values())*.35/rays
    main=max(R,key=R.get) if R else '天光';key=R.pop(main,0);fill=sum(R.values())+S_+B
    if main=='天光': key,fill=S_,fill-S_
    L=(key+fill)*.18/math.pi*2**sc.view_settings.exposure;return dict(main=main,key=key,fill=fill,ratio=key/max(fill,1e-4),stop=math.log2(max(L,1e-6)/.18))
def report(cam,frames,nx=7,ny=4,rays=24):
    """render script"""
    sc=bpy.context.scene;now=sc.frame_current
    for f in frames:
        sc.frame_set(f);_TREE[0]=None;dg=bpy.context.evaluated_depsgraph_get();M=cam.evaluated_get(dg).matrix_world;fr=cam.data.view_frame(scene=sc);Ls=_lights(sc,dg);x0,x1=min(v.x for v in fr),max(v.x for v in fr);y0,y1=min(v.y for v in fr),max(v.y for v in fr);z=fr[0].z;print('量光 帧',f,'曝光 %.2f'%sc.view_settings.exposure);all_=[]
        for j in range(ny):
            row=[]
            for i in range(nx):
                d=(M.to_3x3()@V((x0+(x1-x0)*(i+.5)/nx,y1-(y1-y0)*(j+.5)/ny,z))).normalized();h,n,o,g=_cast(sc,dg,M.translation+d*.02,d,60)
                if h is None: row.append(' 窗外');continue
                n=n if n.dot(d)<0 else -n;r=measure(h,n,rays=rays,_L=Ls);row.append('%+5.1f'%r['stop']);all_.append(r['stop'])
            print('量光  ',' '.join(row))
        d=(M.to_3x3()@V((0,0,-1))).normalized();h,n,o,g=_cast(sc,dg,M.translation+d*.02,d,60)
        if h is not None: n=n if n.dot(d)<0 else -n;r=measure(h,n,rays=32,_L=Ls);print('量光   正中 %s：主光 %s，主光比补光 %.1f 倍，%+.1f 档；全画面从 %+.1f 到 %+.1f，沉进暗里（-3 档以下）的占 %d%%'%(o.name,r['main'],r['ratio'],r['stop'],min(all_),max(all_),100*sum(x<-3 for x in all_)/len(all_)))
    sc.frame_set(now)
