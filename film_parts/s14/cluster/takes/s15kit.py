"""render script"""
import bpy,math,random,bmesh
from mathutils import Vector,Matrix,Euler,noise
D=bpy.data;rad=math.radians
def scn():return bpy.context.scene
def start(frames):
    """render script"""
    S=scn();S.frame_start=1;S.frame_end=frames;S.render.fps=30;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5;return S
def obj(prefix):return next(o for o in D.objects if o.name.startswith(prefix))
def hearse():return obj('灵车_整车') if any(o.name.startswith('灵车_整车') for o in D.objects) else obj('HEARSE_ROOT')
def yukon():return obj('育空_ROOT')
def curves(o):
    out=[]
    for ad in (getattr(o,'animation_data',None),):
        if ad and ad.action:
            for l in ad.action.layers:
                for st in l.strips:
                    for b in st.channelbags:out+=list(b.fcurves)
    return out
def linear(o):
    for fc in curves(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def path(o,frames,fn,step=1):
    """render script"""
    o.rotation_mode='XYZ'
    for f in range(0,frames+2,step):
        l,r=fn(f);o.location=l;o.rotation_euler=[rad(a) for a in r];o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    linear(o)
def wheels(root,frames,dist,r=.37):
    """render script"""
    for o in root.children_recursive:
        if o.name.startswith(('WHEEL_','育空_轮_')):
            b=o.rotation_euler.copy();o.rotation_mode='XYZ'
            for f in range(0,frames+2):o.rotation_euler=(b.x-dist(f)/r,b.y,b.z);o.keyframe_insert('rotation_euler',frame=f)
            linear(o)
def ease(t):t=max(0,min(1,t));return t*t*(3-2*t)
def smooth(pts,f):
    """render script"""
    n=len(pts);vec=lambda v:Vector(v) if hasattr(v,'__len__') else v
    if f<=pts[0][0]:return vec(pts[0][1])
    if f>=pts[-1][0]:return vec(pts[-1][1])
    i=next(i for i in range(n-1) if pts[i][0]<=f<=pts[i+1][0]);f0,p0=pts[i];f1,p1=pts[i+1];p0,p1=vec(p0),vec(p1);h=f1-f0;t=(f-f0)/h
    m0=(p1-vec(pts[i-1][1]))/(f1-pts[i-1][0])*h if i>0 else (p1-p0);m1=(vec(pts[i+2][1])-p0)/(pts[i+2][0]-f0)*h if i<n-2 else (p1-p0)
    return p0*(2*t**3-3*t*t+1)+m0*(t**3-2*t*t+t)+p1*(-2*t**3+3*t*t)+m1*(t**3-t*t)
def camera(frames,pos,tgt,mm=28,roll=None,shake=.006,shake_hz=1.7,dof=None,fstop=2.8,seed=1,clip=(.02,2500)):
    """render script"""
    S=scn();c=D.objects.new('CAM',D.cameras.new('CAM'));S.collection.objects.link(c);S.camera=c;d=c.data;d.sensor_width=36;d.clip_start,d.clip_end=clip;c.rotation_mode='QUATERNION';q0=None
    val=lambda v,f:v(f) if callable(v) else v
    if dof is not None:d.dof.use_dof=True;d.dof.aperture_fstop=fstop
    for f in range(0,frames+2):
        s=val(shake,f);t=f/30*shake_hz;n=lambda k:noise.noise(Vector((t+k*17.3,seed*3.1,k*5.7)))+.45*noise.noise(Vector((t*3.1+k*9.1,seed,k)))
        p=Vector(val(pos,f))+Vector((n(1),n(2),n(3)))*s;g=Vector(val(tgt,f));dist=max(.3,(g-p).length);g=g+Vector((n(4),n(5),n(6)))*s*min(6,dist)*.55
        q=(g-p).to_track_quat('-Z','Y')@Matrix.Rotation(rad((val(roll,f) if roll else 0)+n(7)*s*60),4,'Z').to_quaternion()
        if q0 and q0.dot(q)<0:q.negate()
        q0=q.copy();c.location=p;c.rotation_quaternion=q;c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f)
        if callable(mm):d.lens=mm(f);d.keyframe_insert('lens',frame=f)
        if callable(dof):d.dof.focus_distance=max(.05,dof(f));d.dof.keyframe_insert('focus_distance',frame=f)
    if not callable(mm):d.lens=mm
    if dof is not None and not callable(dof):d.dof.focus_distance=dof
    linear(c);linear(d);return c
def key(o,prop,f,v,interp='LINEAR'):
    """render script"""
    setattr(o,prop,v);o.keyframe_insert(prop,frame=f)
    for fc in curves(o):
        for k in fc.keyframe_points:
            if abs(k.co.x-f)<.01:k.interpolation=interp
def show(objs,f_on=None,f_off=None):
    """render script"""
    for o in objs:
        ks=[]
        if f_on is not None:ks+=[(0,True),(f_on,False)]
        else:ks+=[(0,False)]
        if f_off is not None:ks+=[(f_off,True)]
        for f,h in ks:o.hide_render=h;o.hide_viewport=h;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
        for fc in curves(o):
            if 'hide' in fc.data_path:
                for k in fc.keyframe_points:k.interpolation='CONSTANT'
def light(name,kind,loc,energy,col=(1,1,1),size=.1,rot=(0,0,0),parent=None,**kw):
    l=D.objects.new(name,D.lights.new(name,kind));scn().collection.objects.link(l);l.location=loc;l.rotation_euler=[rad(a) for a in rot];l.data.energy=energy;l.data.color=col
    if kind=='AREA':l.data.shape='RECTANGLE';l.data.size,l.data.size_y=(size if hasattr(size,'__len__') else (size,size))
    else:l.data.shadow_soft_size=size
    for k,v in kw.items():setattr(l.data,k,v)
    l.visible_camera=False
    if parent:l.parent=parent
    return l
def mat(name,col=(.5,.5,.5),rough=.5,metal=0,emit=0,ecol=None,**kw):
    m=D.materials.new(name);m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*(ecol or col),1);b.inputs['Emission Strength'].default_value=emit
    for k,v in kw.items():b.inputs[k].default_value=v
    return m
def box(name,size,m,loc=(0,0,0),bevel=.004,parent=None):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);[setattr(v,'co',Vector((v.co.x*size[0],v.co.y*size[1],v.co.z*size[2]))) for v in bm.verts]
    if bevel:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bevel,segments=2,affect='EDGES',profile=.6)
    me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(m);o=D.objects.new(name,me);scn().collection.objects.link(o);o.location=loc
    if parent:o.parent=parent
    return o
def rose(i,name='rose'):
    """render script"""
    o=D.objects.new(name,D.objects[f'ROSE_{i%4}'].data);scn().collection.objects.link(o);o.scale=(1.4,)*3;return o
def petal_mesh():
    m=D.meshes.get('KIT_PETAL')
    if m:return m
    bm=bmesh.new();G=[]
    for j in range(6):
        r=[]
        for i in range(5):
            u=i/4*2-1;v=j/5;w=.016*math.sin(math.pi*min(1,v*.82+.12))**.7;r.append(bm.verts.new((u*w,v*.040-.02,.006*u*u+.010*(v-.4)**2*4-.003*math.sin(v*6))))
        G.append(r)
    for a,b in zip(G,G[1:]):
        for i in range(4):bm.faces.new((a[i],a[i+1],b[i+1],b[i])).smooth=True
    m=D.meshes.new('KIT_PETAL');bm.to_mesh(m);bm.free();m.materials.append(mat('KIT_PETAL',(.93,.90,.84),.55,**{'Subsurface Weight':.25}));return m
def petals(n,frames,fn,seed=1,name='petal',parent=None,step=1):
    """render script"""
    out=[]
    for i in range(n):
        o=D.objects.new(name,petal_mesh());scn().collection.objects.link(o)
        if parent:o.parent=parent
        for f in range(0,frames+2,step):
            l,r,s=fn(i,f,random.Random(seed*1000+i));o.location=l;o.rotation_euler=r;o.scale=(s,)*3
            for p in('location','rotation_euler','scale'):o.keyframe_insert(p,frame=f)
        linear(o);out.append(o)
    return out
def wreck_amount(keys):
    """render script"""
    for o in D.objects:
        if o.type=='MESH' and o.data.shape_keys and '撞毁' in o.data.shape_keys.key_blocks:
            b=o.data.shape_keys.key_blocks['撞毁']
            for f,v in keys:b.value=v;b.keyframe_insert('value',frame=f)
def snow_near(limit=1.5):
    """render script"""
    for t in D.node_groups:
        for q in t.nodes:
            if q.bl_idname=='FunctionNodeCompare' and abs(q.inputs[1].default_value-1.6)<.01:q.inputs[1].default_value=limit
def sparks(on=False):
    if '火花' in D.collections and not on:
        for o in list(D.collections['火花'].all_objects):o.hide_render=o.hide_viewport=True
def voice(take,line_id):
    """render script"""
    import json,os
    p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','audio','15.words.json')
    l=next(x for x in json.load(open(p,encoding='utf-8'))[take] if x['id']==line_id);return l['start'],l['end'],[(w[0],w[1]) for w in l['words']]
