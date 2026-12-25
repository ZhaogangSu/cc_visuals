"""render script"""
import bpy,json,math,os,random,sys
from mathutils import Vector as V, Matrix, Euler, noise, Quaternion
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(H,'..','lib'))
import text3d as T
ROOT=os.path.abspath(os.path.join(H,'..','..'))
TL=json.load(open(os.path.join(H,'tl24.json'),encoding='utf-8'))
O=bpy.data.objects

LOOK={'小雨':dict(glow=1.15),'玛姬':dict(glow=.35),'维多利亚':dict(glow=.6),'他':dict(glow=1.8)}

LIT=[('24-02','小雨','230万',.62,1.62,-.35,.11),('24-02','他','钢板门',-.72,1.93,.3,.085),('24-04','小雨','砍脑壳的',.55,2.18,.2,.10),('24-04','玛姬','后天也不准',-.42,1.06,.12,.095),
     ('24-04','他','好',.33,1.68,-.5,.07),('24-05','他','害怕',-.80,2.22,-.25,.085),('24-05','维多利亚','你害怕吗？',.02,2.30,.1,.065),('24-05','他','不好意思',.62,1.90,.45,.075),
     ('24-06','小雨','75',.78,1.05,.4,.13),('24-06','玛姬','英寸',.02,.98,-.3,.11),('24-06','维多利亚','all right',-.05,1.56,.15,.07)]
F=lambda s:int(round(s*30))+1
def fcs(o): return T._fc(o)
def key(o,path,frames,vals,interp='BEZIER',index=-1):
    """render script"""
    for f,v in zip(frames,vals):
        if index>=0: getattr(o,path)[index]=v
        else: setattr(o,path,v)
        o.keyframe_insert(path,frame=f,index=index)
    for c in fcs(o):
        if c.data_path==path and (index<0 or c.array_index==index):
            for k in c.keyframe_points:
                if frames[0]-.5<=k.co.x<=frames[-1]+.5: k.interpolation=interp
def smooth(a,b,x): x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def show(*names,vis=True):
    """render script"""
    for n in names:
        o=O[n] if isinstance(n,str) else n
        for q in [o]+list(o.children_recursive): q.hide_render=not vis; q.hide_viewport=False
def put(name,loc,rot=None):
    o=O[name]; o.location=loc
    if rot is not None: o.rotation_mode='XYZ'; o.rotation_euler=rot
    return o
def dup(name,link=True):
    """render script"""
    src=O[name] if isinstance(name,str) else name; m={}
    for q in [src]+list(src.children_recursive): c=q.copy(); bpy.context.scene.collection.objects.link(c); m[q]=c
    for q,c in m.items():
        if q.parent in m: c.parent=m[q.parent]; c.matrix_parent_inverse=q.matrix_parent_inverse.copy()
    return m[src]
def _cr(P,ts,t):
    """render script"""
    n=len(ts)
    if n==1 or t<=ts[0]: return P[0].copy()
    if t>=ts[-1]: return P[-1].copy()
    i=max(k for k in range(n-1) if ts[k]<=t); h=ts[i+1]-ts[i]
    def tan(k):
        if k==0: return (P[1]-P[0])/(ts[1]-ts[0])*.5
        if k==n-1: return (P[-1]-P[-2])/(ts[-1]-ts[-2])*.5
        a=(P[k]-P[k-1])/(ts[k]-ts[k-1]); b=(P[k+1]-P[k])/(ts[k+1]-ts[k]); return (a*(ts[k+1]-ts[k])+b*(ts[k]-ts[k-1]))/(ts[k+1]-ts[k-1])
    u=(t-ts[i])/h; return (2*u**3-3*u*u+1)*P[i]+(u**3-2*u*u+u)*h*tan(i)+(-2*u**3+3*u*u)*P[i+1]+(u**3-u*u)*h*tan(i+1)
def bump(m,scale,strength,dist):
    nt=m.node_tree;N=nt.nodes;L=nt.links;p=next(n for n in N if n.type=='BSDF_PRINCIPLED'); z=N.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=scale;tc=N.new('ShaderNodeTexCoord');L.new(tc.outputs['Object'],z.inputs['Vector']);b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=dist;L.new(z.outputs[0],b.inputs['Height']);L.new(b.outputs[0],p.inputs['Normal'])
def mat(n,base,rough=.5,metal=0,emit=0,coat=0,alpha=1):
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value=(*base,1);p['Roughness'].default_value=rough;p['Metallic'].default_value=metal;p['Coat Weight'].default_value=coat;p['Alpha'].default_value=alpha
    if emit:p['Emission Color'].default_value=(*base,1);p['Emission Strength'].default_value=emit
    return m
def box(n,size,m,loc=(0,0,0),rot=(0,0,0),parent=None,bev=.002):
    me=bpy.data.meshes.new(n);x,y,z=[s/2 for s in size];me.from_pydata([(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    me.materials.append(m);o=bpy.data.objects.new(n,me);bpy.context.scene.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=parent
    if bev: b=o.modifiers.new('B','BEVEL');b.width=bev;b.segments=2
    return o
def ground(x,y,z=1.6,names=('鹅绒被','羊绒毯','床笠')):
    """render script"""
    dg=bpy.context.evaluated_depsgraph_get();best=None
    for n in names:
        o=O[n];mi=o.matrix_world.inverted();hit,p,nn,_=o.ray_cast(mi@V((x,y,z)),(mi.to_3x3()@V((0,0,-1))).normalized())
        if hit:
            w=o.matrix_world@p
            if best is None or w.z>best[0].z:best=(w,(o.matrix_world.to_3x3()@nn).normalized())
    return best or (V((x,y,.75)),V((0,0,1)))
def lay(who,text,x,y,rz=0,size=.1,**kw):
    """render script"""
    for a,b in LOOK.get(who,{}).items(): kw.setdefault(a,b)
    if who in('他','维多利亚'): kw.setdefault('mat','brass'); kw.setdefault('color',(.30,.15,.045)); kw['glow']=.12
    kw['glow']=kw.get('glow',.5)*kw.pop('dim',.45); L=T.speak(who,text,start=-60,dur=1,loc=(0,0,0),rot=(0,0,0),size=size,enter='still',stay='still',light=False,**kw); r=random.Random(text+str(x))
    T.LINES.remove(L); bpy.context.view_layer.update(); R=Matrix.Rotation(rz,4,'Z')
    for c in L.chars:
        w=R@V((c['base'][0],c['base'][1],0))+V((x,y,0)); g,n=ground(w.x,w.y); n=(n+V((r.uniform(-.12,.12),r.uniform(-.12,.12),0))).normalized(); q=V((0,0,1)).rotation_difference(n)@Quaternion((0,0,1),rz+r.uniform(-.14,.14)); c['pos'].rotation_mode='QUATERNION'
        c['pos'].location=g+n*(size*.06+.004); c['pos'].rotation_quaternion=q
    return L
def litter(before,skip=()):
    """render script"""
    return {t:lay(w,t,x,y,a,h) for k,w,t,x,y,a,h in LIT if k<before and t not in skip}
def prop(name,loc=(0,0,0),rz=0,scale=1,parts=None,lib=None):
    """render script"""
    cn='PH_'+name; c=bpy.data.collections.get(cn)
    if not c:

        for l in([lib] if lib else ['props24a.blend','props24b.blend']):
            with bpy.data.libraries.load(os.path.join(ROOT,'cluster/sets',l),link=False) as (a,b): b.collections=[cn] if cn in a.collections else []
            if b.collections: break
        c=b.collections[0]
    r=bpy.data.objects.new('P_'+name,None); bpy.context.scene.collection.objects.link(r); new={}
    for o in c.all_objects:
        if parts and not any(k in o.name for k in parts): continue
        q=o.copy(); bpy.context.scene.collection.objects.link(q); new[o]=q
    for o,q in new.items():
        q.parent=new.get(o.parent,r) if o.parent else r
        if o.parent not in new and o.parent: q.matrix_parent_inverse.identity(); q.matrix_basis=o.matrix_world.copy()
    r.location=loc; r.rotation_euler=(0,0,math.radians(rz)); r.scale=(scale,)*3; return r
class Take:
    def __init__(s,id,ev=1.5,sun=None,lamps=.5,motion=True):
        """render script"""
        s.id=id; s.t=TL[id]; s.n=s.t['frames']; sc=s.sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=s.n; sc.render.fps=30; sc.render.use_motion_blur=motion; sc.render.motion_blur_shutter=.5
        sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=ev; random.seed(24); s.rng=random.Random(id)
        cd=bpy.data.cameras.new('CAM'); s.camera=bpy.data.objects.new('CAM',cd); sc.collection.objects.link(s.camera); sc.camera=s.camera; cd.clip_start=.01; cd.clip_end=9000; cd.sensor_width=36; cd.dof.use_dof=True
        for l in('台灯左_灯','台灯右_灯'):
            if l in O: O[l].data.energy*=lamps
        if sun: s.sun(sun[0],sun[1],sun[2] if len(sun)>2 else 6.5)
    def sun(s,az,alt,energy=6.5,frame=None,color=None):
        """render script"""
        o=O['太阳']; o.rotation_mode='QUATERNION'; a,e=math.radians(az),math.radians(alt); d=V((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),-math.sin(e)))
        o.rotation_quaternion=d.to_track_quat('-Z','Y'); o.data.energy=energy
        if color: o.data.color=color
        if frame is not None:
            o.keyframe_insert('rotation_quaternion',frame=frame); o.data.keyframe_insert('energy',frame=frame)
            if color: o.data.keyframe_insert('color',frame=frame)
    def cam(s,K,shake=1.0,breathe=1.0):
        """render script"""
        ts=[k[0] for k in K]; Ps=[V(k[1]) for k in K]; A=[V(k[2]) for k in K]; X=[V((k[3],k[4],0)) for k in K]; Fo=[V(k[5]) if len(k)>5 else V(k[2]) for k in K]; c=s.camera; c.rotation_mode='QUATERNION'; prev=None; s.path=[]
        for f in range(1,s.n+1):
            t=(f-1)/30; p=_cr(Ps,ts,t); a=_cr(A,ts,t); x=_cr(X,ts,t); fo=_cr(Fo,ts,t); d=(a-p).length
            nz=lambda k,r:noise.noise(V((t*r,k*7.3,3.1)))
            p=p+V((nz(1,.55),nz(2,.6),nz(3,.5)))*.006*shake*min(1.5,d); q=(a-p).to_track_quat('-Z','Y')
            q=q@Euler((math.radians(.28*shake*nz(4,.9)+.05*shake*nz(5,3.7)),math.radians(.28*shake*nz(6,.8)+.05*shake*nz(7,4.1)),math.radians(.35*shake*nz(8,.45)))).to_quaternion()
            if prev and q.dot(prev)<0: q=-q
            prev=q; c.location=p; c.rotation_quaternion=q; c.data.lens=max(8,x[0]); c.data.dof.aperture_fstop=max(.8,x[1]); c.data.dof.focus_distance=max(.02,(fo-p).dot(q@V((0,0,-1))))
            c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_quaternion',frame=f); c.data.keyframe_insert('lens',frame=f); c.data.dof.keyframe_insert('aperture_fstop',frame=f); c.data.dof.keyframe_insert('focus_distance',frame=f); s.path.append((p.copy(),q.copy()))
        for o in(c,c.data):
            for fc in fcs(o):
                for k in fc.keyframe_points: k.interpolation='LINEAR'
        return c
    def subs(s,*at):
        """render script"""
        for i,l in enumerate(s.t['lines']):
            t=at[i] if i<len(at) else l['t']; n=len(l['zh'].replace('　','')); T.CUES.append({'k':'line','who':l['who'],'zh':l['zh'].replace('　','，'),'en':l.get('en',''),'f0':F(t),'f1':min(s.n,F(t+max(1.1,n/6+.6)))})
    def say(s,i,zh=None,**kw):
        """render script"""
        l=s.t['lines'][i]; zh=zh or l['zh']; kw.setdefault('en',l.get('en','')); w=l.get('words'); st=F(l['t'])
        if w: w=[(a,b) for a,b in w if a in zh]
        who=kw.pop('who',l['who'])
        for a,b in LOOK.get(who,{}).items(): kw.setdefault(a,b)
        return T.speak(who,zh,start=st,dur=int(l['dur']*30),words=w,end=s.n,**kw)
    def steam(s,at,w=.16,h=.32,n=5,strength=.5,start=1,seed=1):
        """render script"""
        key='STEAM%g'%strength; m=bpy.data.materials.get(key)
        if not m:
            m=bpy.data.materials.new(key);m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;N.clear();out=N.new('ShaderNodeOutputMaterial');mx=N.new('ShaderNodeMixShader');tr=N.new('ShaderNodeBsdfTransparent');ad=N.new('ShaderNodeAddShader');df=N.new('ShaderNodeBsdfDiffuse');tl=N.new('ShaderNodeBsdfTranslucent')
            L.new(df.outputs[0],ad.inputs[0]);L.new(tl.outputs[0],ad.inputs[1]);L.new(tr.outputs[0],mx.inputs[1]);L.new(ad.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0])
            tc=N.new('ShaderNodeTexCoord');oi=N.new('ShaderNodeObjectInfo');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(2.6,1.1,1);cb=N.new('ShaderNodeCombineXYZ')
            tm=N.new('ShaderNodeValue');tm.name='T';dr=tm.outputs[0].driver_add('default_value').driver;dr.expression='frame*-0.022'
            L.new(tm.outputs[0],cb.inputs[1]);L.new(oi.outputs['Random'],cb.inputs[2]);L.new(oi.outputs['Random'],cb.inputs[0]);L.new(cb.outputs[0],mp.inputs['Location']);L.new(tc.outputs['UV'],mp.inputs[0])
            z=N.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=1.6;z.inputs['Detail'].default_value=5;z.inputs['Distortion'].default_value=1.1;L.new(mp.outputs[0],z.inputs['Vector'])
            mr=N.new('ShaderNodeMapRange');mr.inputs[1].default_value=.48;mr.inputs[2].default_value=.78;L.new(z.outputs[0],mr.inputs[0])
            sp=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['UV'],sp.inputs[0])
            def math_(op,a,b):
                q=N.new('ShaderNodeMath');q.operation=op
                for k,v in enumerate((a,b)):
                    if isinstance(v,(int,float)):q.inputs[k].default_value=v
                    else:L.new(v,q.inputs[k])
                return q.outputs[0]
            cx=math_('SUBTRACT',1,math_('POWER',math_('ABSOLUTE',math_('MULTIPLY',math_('SUBTRACT',sp.outputs[0],.5),2),0),1.5)); fy=math_('MULTIPLY',math_('MINIMUM',math_('MULTIPLY',sp.outputs[1],7),1),math_('POWER',math_('SUBTRACT',1,sp.outputs[1]),1.4))
            L.new(math_('MULTIPLY',math_('MULTIPLY',math_('MULTIPLY',mr.outputs[0],cx),fy),strength),mx.inputs[0])
        r=random.Random(seed); out=[]
        for i in range(n):
            me=bpy.data.meshes.new('steam');ww=w*(.8+.5*r.random());hh=h*(.7+.5*r.random());N=8;vs=[((-.5+a)*ww*(1+.7*b/N),0,hh*b/N) for b in range(N+1) for a in(0,1)];me.from_pydata(vs,[],[(2*b,2*b+1,2*b+3,2*b+2) for b in range(N)]);uv=me.uv_layers.new()
            for p in me.polygons:
                for li in p.loop_indices:v=me.loops[li].vertex_index;uv.data[li].uv=(v%2,(v//2)/N)
            me.materials.append(m);o=bpy.data.objects.new('steam',me);bpy.context.scene.collection.objects.link(o);o.location=V(at)+V((r.uniform(-.25,.25)*w,r.uniform(-.25,.25)*w,0));o.visible_shadow=False
            c=o.constraints.new('LOCKED_TRACK');c.target=s.camera;c.track_axis='TRACK_NEGATIVE_Y';c.lock_axis='LOCK_Z';out.append(o)
        return out
    def dust(s,lo,hi,n=120,size=.0007,seed=3,glow=0):
        """render script"""
        r=random.Random(seed);m=mat('dust24',(1,.95,.85),.6,emit=glow);lo,hi=V(lo),V(hi)
        for g in range(4):
            vs=[];fs=[]
            for i in range(n//4):
                p=V([r.uniform(lo[k],hi[k]) for k in range(3)]);a=size*r.uniform(.5,1.6);b=len(vs);vs+=[p+V((a,0,0)),p+V((-a*.5,a*.8,0)),p+V((-a*.5,-a*.8,0)),p+V((0,0,a))];fs+=[(b,b+1,b+2),(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3)]
            me=bpy.data.meshes.new('dust');me.from_pydata(vs,[],fs);me.materials.append(m);o=bpy.data.objects.new('dust',me);bpy.context.scene.collection.objects.link(o);o.visible_shadow=False
            for f in range(1,s.n+31,30):t=f/30;o.location=(.05*math.sin(t*.35+g),.05*math.sin(t*.27+g*2),.012*t*(1 if g%2 else -.6)+.03*math.sin(t*.5+g));o.keyframe_insert('location',frame=f)

import look as _look
_wear0=_look.wear
def _wear24(amount=1.0,skip=(),bevel=.0016,only=None):
    if bpy.data.objects.get('鹅绒被') or bpy.data.objects.get('床笠'):
        skip=(*skip,'墙','天花','线脚','帘','布','棉','绸','绒','毛','被','枕','笠','毯','毛巾','睡袍','银','瓷','灯罩','地毯','LOOK','薯片','羽','feather','down'); amount=min(amount,.25)
    return _wear0(amount,skip=(*skip,'茶桌_'),bevel=bevel,only=only)
if getattr(_look.wear,'__name__','')!='_wear24': _look.wear=_wear24
