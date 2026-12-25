"""render script"""
import bpy, math, random, json, os
from mathutils import Vector, noise, Quaternion
FPS=30
def setup(frames):
    s=bpy.context.scene; s.frame_start=1; s.frame_end=frames; s.render.fps=FPS; s.render.use_motion_blur=True; s.render.motion_blur_shutter=.5
    s.render.film_transparent=False; s.frame_set(1); random.seed(26); return s
def hide(*pats,col=True):
    """render script"""
    for o in bpy.data.objects:
        if any(p in o.name for p in pats): o.hide_render=o.hide_viewport=True
    if col:
        for c in bpy.data.collections:
            if any(p in c.name for p in pats): c.hide_render=c.hide_viewport=True
def ease(t): t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
def mono(keys,f):
    """render script"""
    F=[k[0] for k in keys]; V=[Vector(k[1]) if hasattr(k[1],'__len__') else k[1] for k in keys]; n=len(F)
    if f<=F[0]: return V[0]
    if f>=F[-1]: return V[-1]
    if hasattr(V[0],'__len__'): return Vector([mono([(a,v[i]) for a,v in zip(F,V)],f) for i in range(len(V[0]))])
    d=[(V[i+1]-V[i])/(F[i+1]-F[i]) for i in range(n-1)]; m=[d[0]]+[0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1,n-1)]+[d[-1]]
    i=max(j for j in range(n-1) if F[j]<=f); h=F[i+1]-F[i]; t=(f-F[i])/h
    return (2*t**3-3*t*t+1)*V[i]+(t**3-2*t*t+t)*h*m[i]+(-2*t**3+3*t*t)*V[i+1]+(t**3-t*t)*h*m[i+1]
def camera(frames,pos,look,lens=35,focus=None,fstop=2.8,roll=0,shake=1.0,seed=1,name='CAM',clip=(.02,3000),sensor=36):
    """render script"""
    d=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,d); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o
    d.sensor_width=sensor; d.clip_start,d.clip_end=clip; d.dof.use_dof=True; o.rotation_mode='QUATERNION'; q0=None
    val=lambda k,f: mono(k,f) if isinstance(k,(list,tuple)) else k
    N=lambda f,s,k: noise.noise(Vector((f*s,seed*7.13,k*3.7)))
    for f in range(1,frames+1):
        p=mono(pos,f); l=mono(look,f); q=(l-p).to_track_quat('-Z','Y')
        a=.0045*shake; q=q@Quaternion((1,0,0),a*(N(f,.035,1)+.35*N(f,.12,2)))@Quaternion((0,1,0),a*(N(f,.03,3)+.35*N(f,.11,4)))@Quaternion((0,0,1),math.radians(val(roll,f))+a*.6*N(f,.025,5))
        if q0 and q0.dot(q)<0: q.negate()
        q0=q; b=.006*shake
        o.location=p+Vector((b*N(f,.03,6),b*N(f,.03,7),b*(N(f,.04,8)+.3*N(f,.13,9)))); o.rotation_quaternion=q
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
        d.lens=val(lens,f); d.keyframe_insert('lens',frame=f); d.dof.focus_distance=val(focus,f) if focus is not None else (l-p).length; d.dof.keyframe_insert('focus_distance',frame=f)
        d.dof.aperture_fstop=val(fstop,f); d.dof.keyframe_insert('aperture_fstop',frame=f)
    for x in(o,d): linear(x)
    return o
def curves(idb):
    a=idb.animation_data.action if idb.animation_data else None
    if not a: return []
    return [fc for l in a.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
def linear(idb):
    for fc in curves(idb):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
def key(ob,path,pairs,interp='BEZIER',index=-1):
    """render script"""
    for f,v in pairs:
        if index<0: setattr(ob,path,v)
        else: getattr(ob,path)[index]=v
        ob.keyframe_insert(path,frame=f,index=index)
    for fc in curves(ob):
        if fc.data_path==path:
            for k in fc.keyframe_points: k.interpolation=interp
def exposure(pairs):
    s=bpy.context.scene
    for f,v in pairs: s.view_settings.exposure=v; s.keyframe_insert('view_settings.exposure',frame=f)
def light(name,kind,loc,to=None,energy=10,size=.5,color=(1,1,1),size_y=None):
    l=bpy.data.lights.new(name,kind); l.energy=energy; l.color=color
    if kind=='AREA':
        l.size=size
        if size_y: l.shape='RECTANGLE'; l.size_y=size_y
    elif kind!='SUN': l.shadow_soft_size=size
    o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc
    if to is not None: o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    o.visible_camera=False; return o
def emit(name,color,strength,alpha=1):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes; N.clear(); e=N.new('ShaderNodeEmission'); o=N.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value=(*color,1); e.inputs[1].default_value=strength; m.node_tree.links.new(e.outputs[0],o.inputs[0]); return m
def words(name,start_frame):
    """render script"""
    p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'s26_words.json'); return [(w,start_frame+a*FPS) for w,a,b in json.load(open(p,encoding='utf-8'))[name]]
