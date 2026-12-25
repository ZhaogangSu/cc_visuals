"""render script"""
import bpy,json,math,os,random,sys
from mathutils import Vector,Matrix,Euler,noise
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0,ROOT+'/cluster/lib')
import text3d as T
FPS=30
def sec(t): return 1+round(t*FPS)
def begin(take):

    import look
    base={m.name for m in bpy.data.materials};w0=getattr(look,'_wear0',look.wear);look._wear0=w0
    def wear(amount=1.0,skip=(),bevel=.0016,only=None):
        mine={m.name for m in bpy.data.materials}-base
        return w0(amount,skip,bevel,(mine&set(only) if only else mine) or {'-'})
    look.wear=wear
    S=bpy.context.scene;j=json.load(open(f'{ROOT}/cluster/takes/{take}/take.json',encoding='utf-8'))
    S.frame_start=1;S.frame_end=j['frames'];S.render.fps=FPS;S.render.fps_base=1;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5;S.frame_set(1);return S
def switch(no,seg):
    g={'__name__':'market_switch'};exec(bpy.data.texts['market_switch'].as_string(),g);r=g['场'](no,seg)
    if '飘雪' in bpy.data.collections: bpy.data.collections['飘雪'].hide_render=True
    return r
def show(col,on):
    c=bpy.data.collections[col];c.hide_render=not on;c.hide_viewport=not on;return c
def append(blend,*cols):
    with bpy.data.libraries.load(f'{ROOT}/cluster/sets/{blend}',link=False) as (a,b): b.collections=[c for c in cols if c in a.collections]
    miss=set(cols)-{c.name.split('.')[0] for c in b.collections if c};assert not miss,f'没有集合 {miss}'
    for c in b.collections: bpy.context.scene.collection.children.link(c)
    bpy.context.view_layer.update();return b.collections
def fcurves(o): return T._fc(o)
def key(o,path,kv,interp='BEZIER',easing=None,index=-1):
    """render script"""
    for f,v in kv:
        if index<0: setattr(o,path,v);o.keyframe_insert(path,frame=f)
        else: getattr(o,path)[index]=v;o.keyframe_insert(path,index=index,frame=f)
    for fc in fcurves(o):
        if fc.data_path==path and (index<0 or fc.array_index==index):
            for k in fc.keyframe_points:
                k.interpolation=interp
                if easing:k.easing=easing
def _cr(P,t):
    """render script"""
    n=len(P)
    if t<=P[0][0]:return P[0][1]
    if t>=P[-1][0]:return P[-1][1]
    i=max(k for k in range(n-1) if P[k][0]<=t);t0,a=P[i];t1,b=P[i+1];h=t1-t0
    def m(k):
        if k==0:return (P[1][1]-P[0][1])/(P[1][0]-P[0][0])
        if k==n-1:return (P[-1][1]-P[-2][1])/(P[-1][0]-P[-2][0])
        return (P[k+1][1]-P[k-1][1])/(P[k+1][0]-P[k-1][0])
    u=(t-t0)/h;return a*(2*u**3-3*u*u+1)+m(i)*h*(u**3-2*u*u+u)+b*(3*u*u-2*u**3)+m(i+1)*h*(u**3-u*u)
def camera(path,look,lens=35,focus=None,fstop=2.8,hand=1.,seed=19,roll=None,clip=(.02,400)):
    """render script"""
    S=bpy.context.scene;c=bpy.data.cameras.new('CAM');o=bpy.data.objects.new('CAM',c);S.collection.objects.link(o);S.camera=o
    c.sensor_width=36;c.clip_start,c.clip_end=clip;c.dof.use_dof=True;o.rotation_mode='QUATERNION'
    vec=lambda K:[(1+t*FPS,Vector(v)) for t,v in K];num=lambda K:[(1+t*FPS,float(v)) for t,v in K] if isinstance(K,(list,tuple)) else [(1,float(K))]
    P,L,F=vec(path),vec(look),vec(focus or look);Z,A,W=num(lens),num(fstop),num(roll or 0);q0=None
    for f in range(S.frame_start-1,S.frame_end+2):
        s=f/FPS;nz=lambda k,r:noise.noise(Vector((s*r,k*7.3+seed,.5)))+.5*noise.noise(Vector((s*r*2.7,k*3.1+seed,2.5)))
        p=_cr(P,f)+Vector([nz(k,.7)*.012*hand for k in range(3)]);d=_cr(L,f)-p
        q=d.to_track_quat('-Z','Y')@Euler((nz(4,.9)*.006*hand,nz(5,.9)*.006*hand,nz(6,.6)*.005*hand+_cr(W,f))).to_quaternion()
        if q0 and q0.dot(q)<0:q.negate()
        q0=q;o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        c.lens=_cr(Z,f);c.dof.focus_distance=max(.03,(_cr(F,f)-p).length);c.dof.aperture_fstop=_cr(A,f)
        for k in('lens','dof.focus_distance','dof.aperture_fstop'):c.keyframe_insert(k,frame=f)
    for d in(o,c):
        for fc in fcurves(d):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return o
def words(clip,t0):
    """render script"""
    j=json.load(open(f'{ROOT}/cluster/audio/words/{clip}.json',encoding='utf-8'));return [(w,sec(t0+a)) for w,a,b in j['words']]
def span(clip,t0):
    """render script"""
    w=json.load(open(f'{ROOT}/cluster/audio/words/{clip}.json',encoding='utf-8'))['words'];return sec(t0+w[0][1]),max(8,round((w[-1][2]-w[0][1])*FPS))
def mat(name,color=(.5,.5,.5),rough=.5,metal=0.,emit=0.,trans=0.,ior=1.45,coat=0.,alpha=1.,bump=0.,scale=40.):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];I=b.inputs
    for k,v in(('Base Color',(*color,1)),('Roughness',rough),('Metallic',metal),('Emission Color',(*color,1)),('Emission Strength',emit),('Transmission Weight',trans),('IOR',ior),('Coat Weight',coat),('Alpha',alpha)):I[k].default_value=v
    if bump:
        tc=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=8;bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.01
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']);nt.links.new(n.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],I['Normal'])
        r=nt.nodes.new('ShaderNodeMapRange');r.inputs[3].default_value=max(0,rough-.15);r.inputs[4].default_value=min(1,rough+.15);nt.links.new(n.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],I['Roughness'])
    return m
def mesh(name,verts,faces,mt=None,col=None,smooth=False,bevel=0.,loc=(0,0,0)):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in verts],[],faces);me.update();o=bpy.data.objects.new(name,me);(col or bpy.context.scene.collection).objects.link(o);o.location=loc
    if mt:me.materials.append(mt)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if bevel:b=o.modifiers.new('b','BEVEL');b.width=bevel;b.segments=3
    return o
def box(name,loc,size,mt=None,bevel=.003,rot=(0,0,0)):
    x,y,z=[s/2 for s in size];o=mesh(name,[(a,b,c) for a in(-x,x) for b in(-y,y) for c in(-z,z)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mt,bevel=bevel);o.location=loc;o.rotation_euler=rot;return o
def lathe(name,prof,mt=None,loc=(0,0,0),n=64):
    """render script"""
    V=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z in prof for i in range(n)];F=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(prof)-1) for i in range(n)]
    return mesh(name,V,F,mt,smooth=True,loc=loc)
def light(name,kind,loc,energy,color=(1,1,1),size=.3,at=None,angle=1.2,cam=False):
    l=bpy.data.lights.new(name,kind);l.energy=energy;l.color=color;o=bpy.data.objects.new(name,l);bpy.context.scene.collection.objects.link(o);o.location=loc
    if kind=='AREA':l.size=size
    else:l.shadow_soft_size=size
    if kind=='SPOT':l.spot_size=angle;l.spot_blend=.6
    if at is not None:o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    o.visible_camera=cam;return o
def snow(center,size=(16,16,7),n=5000,speed=1.1,wind=(.35,.1),r=(.003,.0075),seed=5,layers=3,slow=None):
    """render script"""
    S=bpy.context.scene;R=random.Random(seed);m=mat('雪片',(.95,.97,1),.7);N=S.frame_end+4
    k=[(1+t*FPS,v) for t,v in slow] if slow else [(1,1.)];acc=[0.]
    for f in range(1,N+1):acc.append(acc[-1]+_cr(k,f)/FPS)
    out=[]
    for L in range(layers):
        sp=speed*(.8+.25*L);H=size[2]+sp*acc[-1];V=[];F=[];dx,dy=wind[0]*(1+.3*L),wind[1]*(1-.4*L);X,Y=size[0]+abs(dx)*acc[-1]*2,size[1]+abs(dy)*acc[-1]*2
        for i in range(int(n/layers*H/size[2]*X*Y/size[0]/size[1])):
            c=Vector((R.uniform(-X/2,X/2),R.uniform(-Y/2,Y/2),R.uniform(0,H)));a=R.uniform(*r);q=Euler([R.uniform(0,6.3) for _ in range(3)]).to_matrix();b=len(V)
            V+=[c+q@Vector((a*math.cos(t*math.pi/3),a*math.sin(t*math.pi/3),a*.25*(-1)**t)) for t in range(6)];F.append(tuple(range(b,b+6)))
        o=mesh(f'SNOW{L}',V,F,m);o.visible_shadow=False;out.append(o);step=3 if slow else S.frame_end+1
        for f in [0]+list(range(step,N+step,step)):
            t=acc[min(f,N)];o.location=Vector(center)+Vector((dx*t,dy*t,-sp*t));o.keyframe_insert('location',frame=f)
        for fc in fcurves(o):
            for p in fc.keyframe_points:p.interpolation='LINEAR';
            fc.extrapolation='LINEAR'
    return out
def settle(line,ground,frame,seed=1,dur=14,spread=.3):
    """render script"""
    r=random.Random(seed);bpy.context.view_layer.update()
    for i,c in enumerate(line.chars):
        p=c['pos'];f=frame+r.uniform(0,8);M=line.root.matrix_world;w=M@Vector(c['base']);t=Vector((w.x+r.uniform(-spread,spread),w.y+r.uniform(-spread,spread),ground+.03*line.size));q=M.inverted()
        p.rotation_mode='QUATERNION';q0=p.rotation_quaternion.copy();p.keyframe_insert('location',frame=f);p.keyframe_insert('rotation_quaternion',frame=f)
        p.location=q@t;p.rotation_quaternion=(M.to_quaternion().inverted()@Euler((r.uniform(-.06,.06),r.uniform(-.06,.06),r.uniform(-.9,.9))).to_quaternion());p.keyframe_insert('location',frame=f+dur);p.keyframe_insert('rotation_quaternion',frame=f+dur)
        for fc in fcurves(p):
            for k in fc.keyframe_points:
                if abs(k.co.x-f)<.02:k.interpolation='QUAD';k.easing='EASE_IN'

def heroes(hearse=None,casket=True):
    """render script"""
    import hero,hashlib;hero.binfile=lambda p,s:''
    r={}
    for k,f,on in(('hearse','hearse.blend',hearse is not None),('casket','casket.blend',casket)):
        if not on:continue
        p=f'{ROOT}/cluster/hero/{f}';d=open(p,'rb').read();hero._got[f]=(p,hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest())
        r[k]=hero.add(k,at=(-1.55,6.3,.66),rotz=180) if k=='casket' else hero.add(k,at=hearse[:3],rotz=hearse[3] if len(hearse)>3 else 0)
    bpy.context.view_layer.update();return r
