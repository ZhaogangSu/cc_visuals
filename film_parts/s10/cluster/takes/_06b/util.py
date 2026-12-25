"""render script"""
import bpy, math, json, os, random
from mathutils import Vector, Matrix, Euler, noise
FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__)); TAKES = os.path.dirname(HERE); LIB = os.path.join(os.path.dirname(TAKES), 'lib')
S = lambda: bpy.context.scene
fr = lambda t: t*FPS+1

def setup(take_dir):
    """render script"""
    j = json.load(open(os.path.join(take_dir, 'take.json'), encoding='utf-8')); s = S(); s.frame_start = 1; s.frame_end = j['frames']; s.render.fps = FPS
    p = os.path.join(take_dir, 'lines.json'); L = []
    if os.path.exists(p):
        W = json.load(open(os.path.join(HERE, 'words.json'), encoding='utf-8'))
        for l in json.load(open(p, encoding='utf-8')):
            w = W[l['id']]; L.append({**w, **l, 'words': [[a, b+l['at'], c+l['at']] for a, b, c in w['words']], 'end': l['at']+w['dur']})
    return j['frames'], L

def curves(ob, path):
    """render script"""
    ad = ob.animation_data
    if not ad or not ad.action: return []
    out = []
    for la in ad.action.layers:
        for st in la.strips:
            cb = st.channelbag(ad.action_slot)
            if cb: out += [c for c in cb.fcurves if c.data_path == path]
    return out

def key(ob, path, pairs, interp='BEZIER', index=-1):
    """render script"""
    for t, v in pairs:
        if index >= 0:
            a = getattr(ob, path); a[index] = v
        else: setattr(ob, path, v)
        ob.keyframe_insert(path, frame=fr(t), index=index)
    for c in curves(ob, path):
        for k in c.keyframe_points: k.interpolation = interp
    return ob

def smooth(t): t = max(0, min(1, t)); return t*t*t*(t*(6*t-15)+10)

def _spline(P, t):
    """render script"""
    n = len(P)
    if t <= P[0][0]: return P[0][1].copy()
    if t >= P[-1][0]: return P[-1][1].copy()
    i = next(i for i in range(n-1) if P[i+1][0] >= t); t0, a = P[i]; t1, b = P[i+1]; h = t1-t0; u = (t-t0)/h
    m = lambda k: (P[k+1][1]-P[k-1][1])/(P[k+1][0]-P[k-1][0]) if 0 < k < n-1 else ((P[1][1]-P[0][1])/(P[1][0]-P[0][0]) if k == 0 else (P[-1][1]-P[-2][1])/(P[-1][0]-P[-2][0]))
    u2, u3 = u*u, u*u*u
    return a*(2*u3-3*u2+1)+m(i)*h*(u3-2*u2+u)+b*(3*u2-2*u3)+m(i+1)*h*(u3-u2)

def camera(keys, frames, shake=1., fstop=2.8, seed=0, name='cam'):
    """render script"""
    s = S(); cd = bpy.data.cameras.new(name); c = bpy.data.objects.new(name, cd); s.collection.objects.link(c); s.camera = c
    cd.sensor_width = 36; cd.clip_start = .01; cd.clip_end = 3000; cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    K = [(k[0], Vector(k[1]), Vector(k[2]), k[3], Vector(k[4]) if len(k) > 4 and k[4] is not None else Vector(k[2]), k[5] if len(k) > 5 else 0) for k in keys]
    A = [(k[0], k[1]) for k in K]; B = [(k[0], k[2]) for k in K]; L = [(k[0], Vector((k[3], k[5], 0))) for k in K]; F = [(k[0], k[4]) for k in K]
    nz = lambda ch, f, t: noise.noise(Vector((t*f, ch*17.3+seed*5.1, seed*3.7)))
    c.rotation_mode = 'QUATERNION'; last = None
    for f in range(0, frames+2):
        t = (f-1)/FPS; p = _spline(A, t); q = _spline(B, t); lr = _spline(L, t); fo = _spline(F, t)
        p = p+Vector([shake*(.012*nz(i, .45, t)+.0022*nz(i+5, 2.6, t)) for i in range(3)])
        r = (q-p).to_track_quat('-Z', 'Y').to_matrix() @ Euler([math.radians(shake*(.45*nz(i+10, .5, t)+.10*nz(i+15, 3.1, t))) for i in range(3)]).to_matrix() @ Matrix.Rotation(math.radians(lr[1]), 3, 'Z')
        x = r.to_quaternion()
        if last and x.dot(last) < 0: x.negate()
        last = x; c.location = p; c.rotation_quaternion = x; cd.lens = max(8, lr[0]); cd.dof.focus_distance = max(.05, (fo-p).length)
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f)
    return c

def flicker(light, base, t0, t1, seed=0, depth=.8):
    """render script"""
    r = random.Random(seed); t = t0; light = getattr(light, 'data', light); light.energy = base; light.keyframe_insert('energy', frame=fr(t0)-1)
    while t < t1:
        light.energy = base*(1-depth*(r.random() < .45)*r.random()); light.keyframe_insert('energy', frame=fr(t)); t += r.uniform(.04, .16)
    light.energy = base; light.keyframe_insert('energy', frame=fr(t1))

def swing(ob, axis, t0, amp_deg, freq=.8, damp=.35, until=30., base=None):
    """render script"""
    ob.rotation_mode = 'XYZ'; b = ob.rotation_euler[axis] if base is None else base
    ob.rotation_euler[axis] = b; ob.keyframe_insert('rotation_euler', index=axis, frame=fr(t0))
    n = int((until-t0)*FPS/2)
    for i in range(1, n):
        t = i*2/FPS; ob.rotation_euler[axis] = b+math.radians(amp_deg)*math.exp(-damp*t)*math.sin(2*math.pi*freq*t); ob.keyframe_insert('rotation_euler', index=axis, frame=fr(t0+t))

def mat(name, color=(.8, .8, .8), rough=.5, metal=0., emit=0., emit_color=None, coat=0., alpha=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; i = b.inputs
    i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal; i['Coat Weight'].default_value = coat; i['Alpha'].default_value = alpha
    if emit: i['Emission Color'].default_value = (*(emit_color or color), 1); i['Emission Strength'].default_value = emit
    return m

def light(loc, energy, color=(1, 1, 1), size=.2, kind='AREA', at=None, name='L06b'):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    elif kind in ('POINT', 'SPOT'): d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); S().collection.objects.link(o); o.location = loc
    if at is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(at)-Vector(loc)).to_track_quat('-Z', 'Y')
    return o

def hide(*names):
    """render script"""
    for n in names:
        c = bpy.data.collections.get(n)
        if c: c.hide_render = True
