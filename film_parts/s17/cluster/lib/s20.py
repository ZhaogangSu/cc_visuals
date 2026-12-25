"""render script"""
import bpy, json, math, os, random
from mathutils import Vector
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))
DATA=json.load(open(ROOT+'/cluster/takes/s20_lines.json',encoding='utf-8'))
def line(i):
    """render script"""
    return next(l for l in DATA['lines'] if l['id']==i)
def begin(frames, blur=True, exposure=None):
    s=bpy.context.scene; s.frame_start=1; s.frame_end=frames; s.render.fps=30; s.render.use_motion_blur=blur; s.render.motion_blur_shutter=.5
    if exposure is not None: s.view_settings.exposure=exposure
    return s
def append(blend, collections):
    """render script"""
    p=f'{ROOT}/cluster/sets/{blend}'
    with bpy.data.libraries.load(p,link=False) as (a,b): b.collections=[c for c in a.collections if c in collections]
    kids={k.name for c in b.collections for k in c.children_recursive}
    for c in b.collections:
        if c.name not in kids: bpy.context.scene.collection.children.link(c)
    return b.collections
def camera(name='CAM', lens=35, fstop=2.8, near=.01):
    d=bpy.data.cameras.new(name); d.lens=lens; d.clip_start=near; d.clip_end=300; d.dof.use_dof=True; d.dof.aperture_fstop=fstop
    c=bpy.data.objects.new(name,d); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera=c; return c
def _cr(p,t):
    """render script"""
    n=len(p)
    if t<=p[0][0]: return list(p[0][1])
    if t>=p[-1][0]: return list(p[-1][1])
    i=max(k for k in range(n-1) if p[k][0]<=t); a,b=p[i],p[i+1]; h=b[0]-a[0]; u=(t-a[0])/h; r=[]
    for k in range(len(a[1])):
        s=(b[1][k]-a[1][k])/h
        m0=((a[1][k]-p[i-1][1][k])/(a[0]-p[i-1][0])+s)/2 if i>0 else s
        m1=((p[i+2][1][k]-b[1][k])/(p[i+2][0]-b[0])+s)/2 if i+2<n else s
        r.append((2*u**3-3*u*u+1)*a[1][k]+(u**3-2*u*u+u)*h*m0+(-2*u**3+3*u*u)*b[1][k]+(u**3-u*u)*h*m1)
    return r
def fly(cam, keys, frames, shake=.006, rot=.12, seed=20, roll=None):
    """render script"""
    K=[(k[0],list(k[1])+list(k[2])+[k[3] if len(k)>3 and k[3] else cam.data.lens, k[4] if len(k)>4 and k[4] else (Vector(k[1])-Vector(k[2])).length]) for k in keys]
    r=random.Random(seed); ph=[[r.uniform(0,6.28) for _ in range(3)] for _ in range(6)]; W=(.55,1.3,2.9); A=(1,.45,.16)
    def nz(i,t): return sum(a*math.sin(6.283*w*t/30+p) for a,w,p in zip(A,W,ph[i]))
    cam.rotation_mode='QUATERNION'; q0=None
    for f in list(range(1,frames+1,2))+[frames]:
        v=_cr(K,f); pos=Vector(v[:3])+Vector([shake*nz(i,f) for i in range(3)]); look=Vector(v[3:6])
        q=(look-pos).to_track_quat('-Z','Y').to_matrix().to_4x4()
        from mathutils import Euler
        e=Euler([math.radians(rot*nz(3+i,f)) for i in range(3)]); e.z+=math.radians(_cr(roll,f)[0]) if roll else 0
        q=(q@e.to_matrix().to_4x4()).to_quaternion()
        if q0 and q0.dot(q)<0: q.negate()
        q0=q; cam.location=pos; cam.rotation_quaternion=q; cam.data.lens=v[6]; cam.data.dof.focus_distance=max(.02,v[7])
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f); cam.data.keyframe_insert('lens',frame=f); cam.data.dof.keyframe_insert('focus_distance',frame=f)
def key(o,path,vals,index=-1,interp=None):
    """render script"""
    import text3d as T
    for f,v in vals:
        if index>=0: getattr(o,path)[index]=v
        else: setattr(o,path,v)
        o.keyframe_insert(path,index=index,frame=f)
    if interp:
        for fc in T._fc(o):
            if fc.data_path==path:
                for k in fc.keyframe_points: k.interpolation=interp
def in_frame(cam,pts,frames,margin=.04,low=.15):
    """render script"""
    from bpy_extras.object_utils import world_to_camera_view as w; s=bpy.context.scene
    for f in frames:
        s.frame_set(f)
        for p in pts:
            v=w(s,cam,Vector(p() if callable(p) else p))
            if not(margin<v.x<1-margin and low<v.y<1-margin and v.z>0): print('LOG out of frame',f,[round(x,2) for x in v])
def prop(name, loc=(0,0,0), rot=(0,0,0), scale=1.0):
    """render script"""
    p=f'{ROOT}/cluster/sets/{name}_s20.blend'; have=set(bpy.data.collections)
    with bpy.data.libraries.load(p,link=False) as (a,b): b.collections=list(a.collections)
    new=[c for c in b.collections if c]; kids={k for c in new for k in c.children_recursive}; top=[c for c in new if c not in kids]
    e=bpy.data.objects.new('PROP_'+name,None); bpy.context.scene.collection.objects.link(e)
    for c in top:
        bpy.context.scene.collection.children.link(c)
        for o in c.all_objects:
            if o.parent is None or o.parent not in set(c.all_objects): m=o.matrix_basis.copy(); o.parent=e; o.matrix_parent_inverse.identity(); o.matrix_basis=m
    e.location=loc; e.rotation_euler=rot; e.scale=(scale,)*3; return e
