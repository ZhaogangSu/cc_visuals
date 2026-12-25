"""render script"""
import bpy, os, math, random
from mathutils import Vector as V, noise
D=bpy.data; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SETS=ROOT+'/cluster/sets/'; FPS=30
def f(sec): return int(round(sec*FPS))+1
def append(blend,names):
    """render script"""
    S=bpy.context.scene
    with D.libraries.load(SETS+blend) as (x,y): y.collections=[n for n in names if n in x.collections]
    cs=[c for c in y.collections if c]; ch={c.name for k in cs for c in k.children_recursive}
    for c in cs:
        if c.name not in ch: S.collection.children.link(c)
    return {n:c for n,c in zip([n for n in names],cs)}
def setup(frames, stage='后', hearse=True, casket=True, lid_open=False, rear_open=True):
    S=bpy.context.scene; S.frame_start=1; S.frame_end=frames; S.render.fps=FPS; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.4
    ns={'bpy':bpy,'math':math}; exec(D.texts['market_switch'].as_string(),ns); ns['场'](16,stage); globals()['switch']=ns
    if hearse:
        append('hearse_casket.blend',['HEARSE','CASKET'] if casket else ['HEARSE'])
        if 'DEFROST_REAR' in D.objects: D.objects['DEFROST_REAR'].hide_render=True
        if rear_open: D.objects['DOOR_REAR'].rotation_euler.z=-1.75
        if casket:
            D.objects['CASKET_ROOT'].location=(0,2.05,.75); D.objects['CASKET_ROOT'].parent=D.objects['HEARSE_ROOT']
            for o in D.objects:
                if o.name.startswith('DROPS_'): o.hide_render=True
    S.frame_set(1)
def show(col,on): D.collections[col].hide_render=not on; D.collections[col].hide_viewport=not on
def fcurves(o):
    a=o.animation_data.action if o.animation_data else None
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if a else []
def _hermite(ks,x):
    """render script"""
    if x<=ks[0][0]: return V(ks[0][1])
    if x>=ks[-1][0]: return V(ks[-1][1])
    i=max(k for k in range(len(ks)) if ks[k][0]<=x); a,b=ks[i],ks[i+1]; h=b[0]-a[0]; t=(x-a[0])/h
    def m(j):
        if j==0: return (V(ks[1][1])-V(ks[0][1]))/(ks[1][0]-ks[0][0])*.6
        if j==len(ks)-1: return (V(ks[-1][1])-V(ks[-2][1]))/(ks[-1][0]-ks[-2][0])*.6
        return (V(ks[j+1][1])-V(ks[j-1][1]))/(ks[j+1][0]-ks[j-1][0])
    return V(a[1])*(2*t**3-3*t*t+1)+m(i)*h*(t**3-2*t*t+t)+V(b[1])*(-2*t**3+3*t*t)+m(i+1)*h*(t**3-t*t)
def camera(keys, shake=1.0, fstop=4.0, focus=None, seed=16, name='CAM'):
    """render script"""
    S=bpy.context.scene; c=D.cameras.new(name); o=D.objects.new(name,c); S.collection.objects.link(o); S.camera=o; o.rotation_mode='QUATERNION'
    c.clip_start=.01; c.clip_end=400; c.dof.use_dof=True; c.dof.aperture_fstop=fstop; q0=None
    P=[(k[0],k[1]) for k in keys]; T=[(k[0],k[2]) for k in keys]; Z=[(k[0],(k[3],0,0)) for k in keys]; fo=focus or T
    for x in range(S.frame_start-1,S.frame_end+2):
        n=lambda i,sp: noise.noise(V((x*sp,seed*7.3+i*11.1,.5)))
        p=_hermite(P,x)+V((n(0,.03),n(1,.03),n(2,.045)))*.022*shake; t=_hermite(T,x); d=(t-p).length
        t=t+V((n(3,.035),n(4,.035),n(5,.05)))*.02*shake*max(.4,d*.5); q=(t-p).to_track_quat('-Z','Y')
        if q0 and q.dot(q0)<0: q.negate()
        q0=q; o.location=p; o.rotation_quaternion=q; c.lens=_hermite(Z,x).x; c.dof.focus_distance=max(.03,(_hermite(fo,x)-p).length)
        o.keyframe_insert('location',frame=x); o.keyframe_insert('rotation_quaternion',frame=x); c.keyframe_insert('lens',frame=x); c.dof.keyframe_insert('focus_distance',frame=x)
    S.frame_set(1); return o
def key(o,path,frame,val,interp='BEZIER',index=-1):
    if index>=0: getattr(o,path)[index]=val
    else: setattr(o,path,val)
    o.keyframe_insert(path,index=index,frame=frame)
    if interp!='BEZIER':
        for fc in fcurves(o.id_data):
            for k in fc.keyframe_points:
                if abs(k.co.x-frame)<.01: k.interpolation=interp
def settle(o,frame,drop=.12,tilt=.25,seed=0,dur=14):
    """render script"""
    r=random.Random(f'{seed}{o.name}'); L=V(o.location); R=V(o.rotation_euler[:]); a=r.uniform(-tilt,tilt); b=r.uniform(-tilt,tilt)
    for x,h in((frame-2,True),(frame-1,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=x)
    for x,z,k in((frame-1,drop,1),(frame+4,0,-.35),(frame+6,drop*.10,-.1),(frame+8,0,.12),(frame+dur,0,0)):
        o.location=L+V((0,0,z)); o.rotation_euler=R+V((a*k,b*k,a*k*.3)); o.keyframe_insert('location',frame=x); o.keyframe_insert('rotation_euler',frame=x)
def ripple(x,y,frame,r=.35,h=.004,life=50,z=.006,n=1):
    """render script"""
    m=D.materials.get('S16_WATER') or _water()
    for i in range(n):
        bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.05,major_segments=64,minor_segments=8,location=(x,y,z)); o=bpy.context.object; o.name='RIPPLE'; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth=True
        a=frame+i*9
        for fr,s,zz in((a-1,.001,.001),(a,.03,h*20),(a+life,r,.001)): o.scale=(s,s,zz); o.keyframe_insert('scale',frame=fr)
        for fr,v in((a-1,True),(a,False),(a+life,True)): o.hide_render=v; o.keyframe_insert('hide_render',frame=fr)
def _water():
    m=D.materials.new('S16_WATER'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.02; b.inputs['Transmission Weight'].default_value=1; b.inputs['IOR'].default_value=1.33; return m
def only_near(ymin,ymax):
    """render script"""
    for o in D.objects:
        if o.type in('MESH','EMPTY') and not o.parent and not ymin<o.matrix_world.translation.y<ymax and o.users_collection and o.users_collection[0].name in('码箱','摊位','地上东西','叉车'): o.hide_render=True
def mood(level=.58, side=.20, contrast='AgX - Medium High Contrast', exposure=.0):
    """render script"""
    S=bpy.context.scene; done=S.get('LOOK_BAKED')
    for i in range(5):
        l=D.objects[f'顶灯_{i}'].data; l.energy*=(level/.58 if i==2 else side/.20) if done else (level if i==2 else side)
    v=S.view_settings; v.look=contrast; v.exposure=exposure
    if done: return
    for n in S.world.node_tree.nodes:
        if n.type=='BACKGROUND': n.inputs[1].default_value*=.35
