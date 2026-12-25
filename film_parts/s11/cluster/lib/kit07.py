"""render script"""
import bpy, os, json, math, random, bmesh
from math import sin, cos, pi, radians, exp
from mathutils import Vector, Matrix, Euler, noise
LIB=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(LIB); FPS=30
D=bpy.data
def begin(frames):
    s=bpy.context.scene; s.render.fps=FPS; s.frame_start=1; s.frame_end=frames; s.render.use_motion_blur=True; s.render.motion_blur_shutter=.5
    for o in list(D.objects):
        if o.type=='CAMERA': D.objects.remove(o)
    random.seed(7); return s
F=lambda t: 1+t*FPS
def smooth(x): x=min(1.,max(0.,x)); return x*x*x*(x*(6*x-15)+10)
def lerp(a,b,k): return a+(b-a)*k
def fcurves(idb):
    ad=idb.animation_data; a=ad.action if ad else None
    if not a: return []
    try: return list(a.fcurves)
    except AttributeError: pass
    return [c for l in a.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]
def key(o,path,ks,idx=-1,interp='BEZIER'):
    """render script"""
    for t,v in ks:
        if idx>=0: getattr(o,path)[idx]=v
        else: setattr(o,path,v)
        o.keyframe_insert(path,index=idx,frame=F(t))
    full=path if o is o.id_data else o.path_from_id(path); fr={round(F(t),3) for t,_ in ks}
    for c in fcurves(o.id_data):
        if c.data_path==full and (idx<0 or c.array_index==idx):
            for k in c.keyframe_points:
                if round(k.co[0],3) in fr: k.interpolation=interp
def vis(o,t0=None,t1=None,kids=True):
    """render script"""
    for q in ([o]+list(o.children_recursive) if kids else [o]):
        ks=[]
        if t0 is not None: ks+=[(0,True),(max(t0,.034),False)]
        if t1 is not None: ks+=[(t1,True)]
        for t,v in ks: q.hide_render=v; q.keyframe_insert('hide_render',frame=round(F(t)))
def path(ks,t):
    """render script"""
    vec=not isinstance(ks[0][1],(int,float)); P=[(a,Vector(b) if vec else Vector((b,0,0))) for a,b in ks]
    if t<=P[0][0]: r=P[0][1]
    elif t>=P[-1][0]: r=P[-1][1]
    else:
        i=next(i for i in range(len(P)-1) if P[i][0]<=t<=P[i+1][0]); t0,p0=P[i]; t1,p1=P[i+1]; h=t1-t0; u=(t-t0)/h
        def tan(j):
            if j==0: return (P[1][1]-P[0][1])/(P[1][0]-P[0][0])*.6
            if j==len(P)-1: return (P[-1][1]-P[-2][1])/(P[-1][0]-P[-2][0])*.6
            return (P[j+1][1]-P[j-1][1])/(P[j+1][0]-P[j-1][0])
        r=p0*(2*u**3-3*u*u+1)+tan(i)*h*(u**3-2*u*u+u)+p1*(-2*u**3+3*u*u)+tan(i+1)*h*(u**3-u*u)
    return r if vec else r.x
def shake(t,seed=0,f=.9):
    """render script"""
    return Vector([.72*noise.noise(Vector((t*f,seed*7.1+i*13.7,.3)))+.22*noise.noise(Vector((t*f*3.7,seed*3.3+i*5.1,9.)))+.06*noise.noise(Vector((t*f*11,seed+i*2.9,4.))) for i in range(3)])
def camera(frames,pos,look,lens=32,fstop=2.8,focus=None,roll=0,hand=1.,seed=1,sway=(.012,.35),bumps=()):
    """render script"""
    s=bpy.context.scene; cd=D.cameras.new('镜头'); c=D.objects.new('镜头',cd); s.collection.objects.link(c); s.camera=c; cd.sensor_width=36; cd.clip_start=.004; cd.clip_end=400; cd.dof.use_dof=True; cd.dof.aperture_blades=9
    ev=lambda v,t: path(v,t) if isinstance(v,list) else (Vector(v) if isinstance(v,(tuple,Vector)) else v)
    q0=None; c.rotation_mode='QUATERNION'
    for f in range(0,frames+2):
        t=(f-1)/FPS; p=ev(pos,t); l=ev(look,t); a=shake(t,seed)*hand; b=shake(t,seed+50)*hand; k=sum(e*exp(-(t-tb)*7)*sin((t-tb)*46) for tb,e in bumps if t>=tb)
        p=p+a*sway[0]+Vector((0,0,k*.012)); d=l-p
        q=d.to_track_quat('-Z','Y') @ Euler((radians(b.x*sway[1]+k*.5),radians(b.y*sway[1]),radians(b.z*sway[1]*.7+ev(roll,t)+k*.25))).to_quaternion()
        if q0 and q0.dot(q)<0: q.negate()
        q0=q.copy(); c.location=p; c.rotation_quaternion=q; c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_quaternion',frame=f)
        cd.lens=ev(lens,t); cd.keyframe_insert('lens',frame=f); cd.dof.aperture_fstop=ev(fstop,t); cd.dof.keyframe_insert('aperture_fstop',frame=f)
        z=(D.objects[focus].matrix_world.translation if isinstance(focus,str) else ev(focus,t)) if focus is not None else l
        cd.dof.focus_distance=max(.01,(z-p).dot(q@Vector((0,0,-1)))); cd.dof.keyframe_insert('focus_distance',frame=f)
    return c

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs
def mat(name,color,rough=.4,metal=0,emit=0,ecol=None,coat=0,sss=0,trans=0,bump=0,bscale=300,wear=0):
    m=D.materials.new(name); nt=m.node_tree; I=bsdf(m)
    I['Base Color'].default_value=(*color,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Subsurface Weight'].default_value=sss; I['Transmission Weight'].default_value=trans
    I['Emission Color'].default_value=(*(ecol or color),1); I['Emission Strength'].default_value=emit
    if bump or wear:
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=6; nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
        if bump: q=nt.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value=bump; q.inputs['Distance'].default_value=.001; nt.links.new(n.outputs[0],q.inputs['Height']); nt.links.new(q.outputs[0],I['Normal'])
        if wear:
            r=nt.nodes.new('ShaderNodeMapRange')
            for i,v in enumerate((.3,.7,max(0,rough-wear),min(1,rough+wear))): r.inputs[i+1].default_value=v
            nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],I['Roughness'])
    return m

FONTS={'zh':['NotoSansSC-Bold.otf'],'en':['NotoSansSC-Bold.otf']}
def font(kind):
    """render script"""
    for f in ([kind] if '.' in kind else [])+FONTS.get(kind,FONTS['zh']):
        p=f if os.path.isabs(f) else os.path.join(ROOT,'fonts',f)
        if os.path.exists(p): return D.fonts.load(p,check_existing=True)
def text(body,size=.1,kind='zh',mat_=None,depth=.18,bevel=.012,loc=(0,0,0),rot=(0,0,0),align='CENTER',parent=None,name=None,space=1.0):
    """render script"""
    c=D.curves.new(name or body[:12],'FONT'); c.body=body; c.font=font(kind); c.size=size; c.extrude=size*depth/2; c.bevel_depth=size*bevel; c.bevel_resolution=2; c.space_character=space; c.align_x=align; c.align_y='CENTER'; c.resolution_u=6
    o=D.objects.new(name or body[:12],c); bpy.context.scene.collection.objects.link(o)
    if mat_: c.materials.append(mat_)
    if parent: o.parent=parent
    o.location=loc; o.rotation_euler=rot; return o
def width(o): bpy.context.view_layer.update(); return o.dimensions.x
def row(words,size,kind='en',mat_=None,gap=.30,y=0,parent=None,**k):
    """render script"""
    O=[text(w,size,kind,mat_,parent=parent,align='LEFT',**k) for w in words]; W=[width(o) for o in O]; g=size*gap; x=-(sum(W)+g*(len(W)-1))/2
    for o,w in zip(O,W): o.location=(x,y,0); x+=w+g
    return O
def empty(name='组',loc=(0,0,0),rot=(0,0,0),parent=None):
    e=D.objects.new(name,None); bpy.context.scene.collection.objects.link(e); e.location=loc; e.rotation_euler=rot; e.parent=parent; return e
def words(name):
    """render script"""
    return json.load(open(os.path.join(ROOT,'audio','words07.json')))[name]['words']
def facing(o,target):
    """render script"""
    d=Vector(target)-o.matrix_world.translation; o.rotation_euler=(pi/2,0,math.atan2(d.y,d.x)+pi/2)

def meshobj(name,verts,faces,m=None,smooth_=False,parent=None):
    me=D.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    if smooth_: me.shade_smooth()
    if parent: o.parent=parent
    return o
def box(name,size,loc=(0,0,0),m=None,rot=(0,0,0),bev=.002,parent=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=2,affect='EDGES',profile=.5)
    me=D.meshes.new(name); bm.to_mesh(me); bm.free(); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot
    if m: me.materials.append(m)
    if parent: o.parent=parent
    return o
def lamp(name,kind,loc,power,color=(1,.75,.5),size=.05,rot=(0,0,0),spot=None):
    l=D.lights.new(name,kind); l.energy=power; l.color=color
    if kind=='AREA': l.size=size
    else: l.shadow_soft_size=size
    if spot: l.spot_size=radians(spot); l.spot_blend=.4
    o=D.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; return o

import look as _look
_lookcam=_look.camera
def _clean_camera(cam,*a,**k):
    if k.get('frames'):
        ad=cam.data.animation_data
        if ad and ad.action:
            for l in ad.action.layers:
                for st in l.strips:
                    for bag in st.channelbags:
                        for c in [c for c in bag.fcurves if c.data_path.startswith('dof.')]: bag.fcurves.remove(c)
    return _lookcam(cam,*a,**k)
_look.camera=_clean_camera

BULB_COLOR=(1.,.63,.28); BULB_PERIOD=1.353
