"""render script"""
import bpy, math, os, random
from mathutils import Vector, Matrix, Euler, noise
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FPS = 30
D = bpy.data

def scene(frames, exposure=0.0, look='AgX - Medium High Contrast', shutter=0.5):
    S = bpy.context.scene
    S.render.fps = FPS; S.frame_start = 1; S.frame_end = frames
    S.view_settings.view_transform = 'AgX'
    S.view_settings.look = look
    S.view_settings.exposure = exposure
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = shutter
    S.render.use_compositing = False; S.render.use_sequencer = False
    return S

def hide(*names):
    """render script"""
    for n in names:
        c = D.collections.get(n)
        if c: c.hide_render = True; c.hide_viewport = True
        o = D.objects.get(n)
        if o: o.hide_render = True

def lincoln(parent=None, interior=True, snow=False, drops=False):
    """render script"""
    p = os.path.join(ROOT, 'sets', 's09_lincoln.blend')
    with D.libraries.load(p, link=False) as (a, b):
        b.collections = [n for n in ('LINCOLN', 'LINCOLN_INT') if n in a.collections]
    for c in b.collections:
        if c and c.name not in bpy.context.scene.collection.children and not any(c.name in q.children for q in D.collections):
            bpy.context.scene.collection.children.link(c)
    if not interior: hide('LINCOLN_INT')
    for n, on in (('雪_车身', snow), ('风挡水珠', drops)):
        c = D.collections.get(n)
        if c: c.hide_render = not on; c.hide_viewport = not on
    r = D.objects['LINCOLN_ROOT']
    if parent: r.parent = parent; r.location = (0, 0, 0)
    bpy.context.view_layer.update()
    return r

P = dict(door_fl='门_前左', door_fr='门_前右', door_rl='门_后左', door_rr='门_后右', hood='引擎盖', trunk='后备箱',
         travel='行驶_米', steer='方向_度', pitch='车身俯仰', roll='车身侧倾', heave='车身起伏', wiper='雨刷',
         low='近光', tail='示宽尾灯', brake='刹车灯', reverse='倒车灯')

def key(obj, prop, pairs, interp='BEZIER'):
    """render script"""
    path = '["%s"]' % prop if prop in obj.keys() else prop
    for f, v in pairs:
        if path.startswith('["'): obj[prop] = type(obj[prop])(v)
        else: setattr(obj, prop, v)
        obj.keyframe_insert(path, frame=f)
    for fc in fcurves(obj):
        if fc.data_path == path:
            for k in fc.keyframe_points: k.interpolation = interp

def fcurves(obj):
    ad = obj.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags: out += list(bag.fcurves)
    return out

def _cr(p0, p1, p2, p3, t):
    return 0.5*((2*p1) + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t + (3*p1-p0-3*p2+p3)*t*t*t)

def spline(keys, f):
    """render script"""
    ks = sorted(keys, key=lambda k: k[0])
    V = lambda v: Vector(v) if hasattr(v, '__len__') else v
    if f <= ks[0][0]: return V(ks[0][1])
    if f >= ks[-1][0]: return V(ks[-1][1])
    for i in range(len(ks)-1):
        f0, v0 = ks[i]; f1, v1 = ks[i+1]
        if f0 <= f <= f1:
            t = (f-f0)/(f1-f0); a = V(v0); b = V(v1)
            def slope(j):
                if j == 0 or j == len(ks)-1: return a*0
                (fa, va), (fb, vb) = ks[j-1], ks[j+1]
                return (V(vb)-V(va))*(1.0/(fb-fa))
            m0 = slope(i)*(f1-f0); m1 = slope(i+1)*(f1-f0)
            h = t*t*(3-2*t);
            return a*(2*t**3-3*t*t+1) + m0*(t**3-2*t*t+t) + b*(-2*t**3+3*t*t) + m1*(t**3-t*t)

def mono(keys, f):
    """render script"""
    ks = sorted(keys, key=lambda k: k[0])
    if f <= ks[0][0]: return ks[0][1]
    for (f0, v0), (f1, v1) in zip(ks, ks[1:]):
        if f <= f1: t = (f-f0)/(f1-f0); return v0+(v1-v0)*t*t*(3-2*t)
    return ks[-1][1]

def camera(frames, pos, target, lens, focus=None, fstop=2.8, parent=None, shake=(0.004, 0.12), roll=None, seed=6, name='CAM_TAKE', ease_ends=True):
    """render script"""
    cd = D.cameras.new(name); c = D.objects.new(name, cd); S = bpy.context.scene
    S.collection.objects.link(c); S.camera = c
    if parent: c.parent = parent
    cd.sensor_width = 36; cd.clip_start = 0.01; cd.clip_end = 20000
    cd.dof.use_dof = fstop is not None
    if fstop: cd.dof.aperture_fstop = fstop
    c.rotation_mode = 'QUATERNION'; last = None
    n = lambda f, k, sp: noise.noise(Vector((f*sp, seed*7.3+k*13.1, k*3.7))) + 0.5*noise.noise(Vector((f*sp*2.7, seed*3.1+k*5.9, 40+k)))
    for f in range(0, frames+2):
        p = spline(pos, f); t = spline(target, f)
        p = p + Vector((n(f, 0, .031), n(f, 1, .029), n(f, 2, .035)))*shake[0]
        q = (t-p).to_track_quat('-Z', 'Y')
        e = Euler([math.radians(shake[1])*n(f, 3+i, .043) for i in range(3)])
        q = q @ e.to_quaternion()
        if roll: q = q @ Euler((0, 0, math.radians(spline(roll, f)))).to_quaternion()
        if last and last.dot(q) < 0: q.negate()
        last = q.copy()
        c.location = p; c.rotation_quaternion = q
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f)
        cd.lens = spline(lens, f) if isinstance(lens, (list, tuple)) else lens
        cd.keyframe_insert('lens', frame=f)
        if cd.dof.use_dof:
            cd.dof.focus_distance = max(.05, mono(focus, f) if focus else (t-p).length)
            cd.dof.keyframe_insert('focus_distance', frame=f)
    return c

def area(name, loc, look, size, watts, color=(1, 1, 1), parent=None, spread=None):
    l = D.lights.new(name, 'AREA'); l.energy = watts; l.color = color
    l.shape = 'RECTANGLE'; l.size, l.size_y = (size if hasattr(size, '__len__') else (size, size))
    if spread: l.spread = math.radians(spread)
    o = D.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

SODIUM = (1.0, 0.52, 0.18); COLD = (0.72, 0.87, 1.0); DASH = (0.1, 1.0, 0.55)

def sweep(parent, frames, period=45.0, watts=60, color=SODIUM, phase=0.0, side=-1, height=4.2, reach=9.0, start=1, end=None):
    """render script"""
    o = area('SWEEP', (side*2.6, 0, height), (0, 0, 1.0), (.5, .5), watts, color, parent)
    for f in range(0, frames+2):
        u = ((f/period+phase) % 1.0); y = -reach + 2*reach*u
        o.location = (side*2.6, y, height)
        o.rotation_euler = (Vector((0, y*.15, .9))-o.location).to_track_quat('-Z', 'Y').to_euler()
        e = watts*max(0, math.sin(math.pi*u))**1.5
        if end and f > end: e = 0
        if f < start: e = 0
        o.data.energy = e
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.data.keyframe_insert('energy', frame=f)
    return o

def bump(root, frames, period=45, amp=.012, seed=3):
    """render script"""
    for f in range(0, frames+2):
        u = f % period
        h = amp*math.exp(-u/7.0)*math.sin(u*0.75) + .004*noise.noise(Vector((f*.03, seed, 0)))
        root[P['heave']] = float(h); root[P['pitch']] = float(.25*math.exp(-u/8.0)*math.cos(u*.7)+.15*noise.noise(Vector((f*.025, seed, 9)))); root[P['roll']] = float(.35*noise.noise(Vector((f*.02, seed, 5))))
        for k in ('heave', 'pitch', 'roll'): root.keyframe_insert('["%s"]' % P[k], frame=f)

def prop(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """render script"""
    p = os.path.join(ROOT, 'sets', 's09_prop_%s.blend' % name)
    with D.libraries.load(p, link=False) as (a, b): b.collections = ['S09_' + name]
    bpy.context.scene.collection.children.link(b.collections[0])
    r = next(o for o in b.collections[0].all_objects if o.name.split('.')[0] == 'S09_%s_ROOT' % name)
    if parent: r.parent = parent
    r.location = loc; r.rotation_euler = rot
    bpy.context.view_layer.update()
    return r
