"""render script"""
import bpy, sys, math, random, json, os
from mathutils import Vector as V, Matrix, Euler
S = bpy.context.scene; D = bpy.data; FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.dirname(HERE)
fr = lambda t: t * FPS + 1
def begin(seconds, exposure=None):
    S.render.fps = 30; S.render.fps_base = 1; S.frame_start = 1; S.frame_end = round(seconds * FPS)
    if exposure is not None: S.view_settings.exposure = exposure
    hero_casket(); return S.frame_end
def hero_casket():
    """render script"""
    C = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.exists(C + '/hero/casket.blend') or not bpy.data.objects.get('CASKET_ROOT'): return
    if C + '/lib' not in sys.path: sys.path.insert(0, C + '/lib')
    import swap_casket; swap_casket.swap()
    for n in ('CASKET_INTERIOR', 'CASKET_MATTRESS', 'CASKET_FALSE_BOTTOM', 'CASKET_THROW', 'CASKET_CRANK'):
        for o in (list(bpy.data.collections[n].all_objects) if n in bpy.data.collections else ()):
            if o: o.hide_render = True

def ease(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)
def lerp(a, b, u): return a + (b - a) * u
def track(keys, t):
    """render script"""
    K = [(k[0], tuple(k[1]) if hasattr(k[1], '__len__') else (k[1],)) for k in keys]; one = not hasattr(keys[0][1], '__len__'); n = len(K)
    if t <= K[0][0]: r = K[0][1]
    elif t >= K[-1][0]: r = K[-1][1]
    else:
        i = max(j for j in range(n - 1) if K[j][0] <= t); a, b = K[i], K[i + 1]; h = b[0] - a[0]; u = (t - a[0]) / h; r = []
        for c in range(len(a[1])):
            d = (b[1][c] - a[1][c]) / h; m0 = m1 = None
            m0 = 0 if i == 0 else (b[1][c] - K[i - 1][1][c]) / (b[0] - K[i - 1][0]); m1 = 0 if i + 2 >= n else (K[i + 2][1][c] - a[1][c]) / (K[i + 2][0] - a[0])
            if d == 0 : m0 = m1 = 0
            else: m0 = 0 if m0 / d < 0 else math.copysign(min(abs(m0), 3 * abs(d)), d); m1 = 0 if m1 / d < 0 else math.copysign(min(abs(m1), 3 * abs(d)), d)
            r.append((2 * u**3 - 3 * u * u + 1) * a[1][c] + (u**3 - 2 * u * u + u) * h * m0 + (3 * u * u - 2 * u**3) * b[1][c] + (u**3 - u * u) * h * m1)
    return r[0] if one else tuple(r)
def noise(t, seed=0, f=1.): r = random.Random(seed); return sum(a * math.sin(t * f * w * r.uniform(.8, 1.25) + r.uniform(0, 6.283)) for a, w in ((.5, 1.7), (.3, 3.9), (.14, 8.3), (.06, 17.)))

def lin(o):
    A = o.animation_data and o.animation_data.action
    if A:
        for l in A.layers:
            for s in l.strips:
                for b in s.channelbags:
                    for f in b.fcurves:
                        for k in f.keyframe_points: k.interpolation = 'LINEAR'
def bake(o, fn, t0=0, t1=None, step=1):
    """render script"""
    t1 = S.frame_end / FPS if t1 is None else t1; o.rotation_mode = 'XYZ'
    for f in range(round(fr(t0)), round(fr(t1)) + 1, step):
        d = fn((f - 1) / FPS)
        if 'loc' in d: o.location = d['loc']; o.keyframe_insert('location', frame=f)
        if 'rot' in d: o.rotation_euler = d['rot']; o.keyframe_insert('rotation_euler', frame=f)
        if 'scale' in d: s = d['scale']; o.scale = s if hasattr(s, '__len__') else (s, s, s); o.keyframe_insert('scale', frame=f)
        if 'hide' in d: o.hide_render = d['hide']; o.keyframe_insert('hide_render', frame=f)
    lin(o)
def show(o, t0, t1=None):
    """render script"""
    for f, h in ((0, True), (round(fr(t0)), False)) + (((round(fr(t1)), True),) if t1 is not None else ()): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
def anim(data, path, keys, index=-1):
    """render script"""
    for t, v in keys: setattr(data, path, v); data.keyframe_insert(path, frame=fr(t), index=index)
    lin(data) if hasattr(data, 'animation_data') else None

def camera(path, look, lens, hand=1., seed=1, focus=None, fstop=2.8, roll=None, shakes=()):
    """render script"""
    cd = D.cameras.new('CAM18'); c = D.objects.new('CAM18', cd); S.collection.objects.link(c); S.camera = c; cd.clip_start = .02; cd.clip_end = 500; cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; c.rotation_mode = 'QUATERNION'; pq = None
    for f in range(1, S.frame_end + 1):
        t = (f - 1) / FPS; p = V(track(path, t)); q = V(track(look, t)); k = [0, 0, 0]
        for a, s, d in shakes:
            if t >= a: e = s * math.exp(-(t - a) / d); k = [k[i] + e * math.sin((t - a) * (61 + 13 * i) + i * 2.1) for i in range(3)]
        d_ = max(.4, (q - p).length); p = p + V((noise(t, seed), noise(t, seed + 1), noise(t, seed + 2) * .7)) * .018 * hand + V(k) * .012
        q = q + V((noise(t, seed + 3, .8), noise(t, seed + 4, .8), noise(t, seed + 5, .8))) * .009 * hand * d_ + V(k) * .012 * d_
        r = (q - p).to_track_quat('-Z', 'Y'); r = r @ Euler((0, 0, math.radians((track(roll, t) if roll else 0) + .35 * hand * noise(t, seed + 6, .7) + .5 * k[0]))).to_quaternion()
        if pq and r.dot(pq) < 0: r.negate()
        pq = r.copy(); c.location = p; c.rotation_quaternion = r; c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f)
        cd.lens = track(lens, t) if hasattr(lens, '__len__') else lens; cd.keyframe_insert('lens', frame=f); cd.dof.focus_distance = max(.05, ((V(track(focus, t)) if focus else q) - p).length); cd.dof.keyframe_insert('focus_distance', frame=f)
    lin(c); lin(cd); return c

def mat(name, color=(1, 1, 1), rough=.4, metal=0., emit=0., emit_color=None, coat=0., trans=0., ior=1.45, bump=0., bump_scale=60, wear=0.):
    m = D.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior; I['Emission Color'].default_value = (*(emit_color or color), 1); I['Emission Strength'].default_value = emit
    if bump or wear:
        tc = n.nodes.new('ShaderNodeTexCoord'); no = n.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = bump_scale; no.inputs['Detail'].default_value = 6; n.links.new(tc.outputs['Object'], no.inputs['Vector'])
        if bump: bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .004; n.links.new(no.outputs[0], bp.inputs['Height']); n.links.new(bp.outputs[0], I['Normal'])
        if wear: mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .35; mr.inputs['From Max'].default_value = .65; mr.inputs['To Min'].default_value = max(.02, rough - wear); mr.inputs['To Max'].default_value = min(1, rough + wear); n.links.new(no.outputs[0], mr.inputs[0]); n.links.new(mr.outputs[0], I['Roughness'])
    return m
def bsdf(m): return next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
def emit_keys(m, keys):
    """render script"""
    s = bsdf(m).inputs['Emission Strength']
    for t, v in keys: s.default_value = v; s.keyframe_insert('default_value', frame=fr(t))
    lin(m.node_tree)
def light(kind, loc, energy, color=(1, 1, 1), size=1., to=None, spot=45, blend=.4, name='L18'):
    l = D.lights.new(name, kind); l.energy = energy; l.color = color; o = D.objects.new(name, l); S.collection.objects.link(o); o.location = loc
    if kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = math.radians(spot); l.spot_blend = blend
    if to is not None: o.rotation_euler = (V(to) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
HALL = ['顶灯_%d' % i for i in range(5)]
def hall(level, keys=None, fill=None, only=None):
    """render script"""
    for i, n in enumerate(HALL):
        if only is not None and i not in only: continue
        l = D.lights[n]; e = l.energy
        if keys: anim(l, 'energy', [(t, e * k) for t, k in keys])
        else: l.energy = e * level
    if fill is not None:
        for n in D.worlds['夜'].node_tree.nodes:
            if n.type == 'MIX': n.inputs[6].default_value = (fill, fill * 1.04, fill * 1.1, 1)
def tubes(level=None, keys=None):
    """render script"""
    done = set()
    for o in D.collections['灯_吊灯'].objects:
        for o_ in ([o] if o.type == 'MESH' else list(o.instance_collection.objects) if o.instance_collection else []):
            for s in o_.material_slots:
                m = s.material
                if not m or m.name in done or not m.node_tree: continue
                done.add(m.name)
                for n in m.node_tree.nodes:
                    k = 'Strength' if n.type == 'EMISSION' else 'Emission Strength' if n.type == 'BSDF_PRINCIPLED' else None
                    if not k or n.inputs[k].default_value <= 0: continue
                    b = n.inputs[k].default_value
                    if keys:
                        for t, v in keys: n.inputs[k].default_value = b * v; n.inputs[k].keyframe_insert('default_value', frame=fr(t))
                        lin(m.node_tree)
                    else: n.inputs[k].default_value = b * level

_N = 'NotoSansSC-Bold.otf'; _S = 'NotoSerifSC-Bold.otf'
FONT = {'black': _N, 'bold': _N, 'medium': 'NotoSansSC-Regular.otf', 'light': 'NotoSansSC-Regular.otf', 'serif': _S, 'serif-black': _S, 'serif-light': 'NotoSerifSC-Regular.otf'}
MISSING = json.load(open(os.path.join(CL, 'fonts', 'missing.json'), encoding='utf-8'))
def font(k):
    k = FONT.get(k, k); p = os.path.join(CL, 'fonts', k); f = next((x for x in D.fonts if x.get('src') == k), None)
    if not f: f = D.fonts.load(p); f['src'] = k
    return f
_em = {}
def em(f):
    """render script"""
    if f.name not in _em: cu = D.curves.new('em', 'FONT'); cu.body = '国'; cu.font = f; t = D.objects.new('em', cu); S.collection.objects.link(t); bpy.context.view_layer.update(); _em[f.name] = t.dimensions.y / .92; D.objects.remove(t)
    return _em[f.name]
def words(text, size=.4, depth=.08, material=None, fnt='black', loc=(0, 0, 0), rot=(0, 0, 0), align='CENTER', track_=1.05, bevel=.006, name='W', line=1.25, latin=None):
    """render script"""
    root = D.objects.new(name + '_root', None); S.collection.objects.link(root); root.location = loc; root.rotation_euler = rot; out = []; rows = text.split('\n'); dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for r, row in enumerate(rows):
        x = 0; line_ = []
        for ch in row:
            if ch == ' ': x += size * .32; continue
            k = latin if latin and ord(ch) < 0x2e80 else fnt; k = _N if ch in MISSING.get(FONT.get(k, k), '') else k; F = font(k); cu = D.curves.new(name, 'FONT'); cu.body = ch; cu.font = F; cu.size = size / em(F); cu.extrude = max(.0005, depth / 2 - bevel); cu.offset = -bevel; cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.resolution_u = 6; t = D.objects.new('t', cu); S.collection.objects.link(t); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = D.meshes.new_from_object(t.evaluated_get(dg)); adv = t.dimensions.x; D.objects.remove(t); D.curves.remove(cu)
            wide = ord(ch) > 0x2e80; me.transform(Matrix.Rotation(math.pi / 2, 4, 'X')); xs = [v.co.x for v in me.vertices] or [0]; cx = (min(xs) + max(xs)) / 2; w = size if wide else (max(xs) - min(xs)) + size * .1
            if wide: cx = size * .5
            me.transform(Matrix.Translation((-cx, 0, 0))); me.materials.clear(); me.materials.append(material) if material else None; o = D.objects.new(f'{name}_{n}_{ch}', me); S.collection.objects.link(o); o.parent = root; line_.append((o, x + w / 2)); x += w * track_; o['ch'] = ch; o['i'] = n; o['row'] = r; n += 1; o['WORD'] = 1
            for p in me.polygons: p.use_smooth = False
        off = {'CENTER': -x / 2, 'LEFT': 0, 'RIGHT': -x}[align]
        for o, px in line_: o.location = (px + off, 0, -r * size * line); o['home'] = tuple(o.location); out.append(o)
    return root, out

def ripple(xy, t0, r=1.1, amp=.012, life=1.3, name='RIPPLE', z=.004):
    """render script"""
    m = D.materials.get('RIPPLE18') or mat('RIPPLE18', (.55, .6, .62), .04, trans=.85, ior=1.33, coat=1.)
    for j in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.02, major_segments=72, minor_segments=8, location=(*xy, z)); o = bpy.context.object; o.name = name; o.data.materials.append(m)
        a = t0 + j * .11
        def f(t, a=a, j=j): u = (t - a) / life; k = max(0, min(1, u)); return dict(scale=(max(.001, r * (1 - (1 - k) ** 2) * (1 - .18 * j)),) * 2 + (max(.001, amp * 30 * (1 - k) ** 1.5 * (1 if u > 0 else 0)),), hide=not (0 <= u <= 1))
        bake(o, f, max(0, a - .05), min(S.frame_end / FPS, a + life + .1), 1)
def chips(center, t0, n=60, speed=3., up=3.5, size=.02, material=None, seed=0, name='CHIP', spread=6.283, dirz=0.):
    """render script"""
    R = random.Random(seed); m = material or D.materials.get('ICE18') or mat('ICE18', (.8, .88, .92), .08, trans=.7, ior=1.31, coat=.5); L = []
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); b = bpy.context.object; me = b.data; me.materials.append(m); D.objects.remove(b)
    for i in range(n):
        o = D.objects.new(name, me); S.collection.objects.link(o); s = size * R.uniform(.4, 1.5); a = dirz + (R.random() - .5) * spread; v = speed * R.uniform(.25, 1); w = up * R.uniform(.35, 1); c = V(center); r0 = [R.uniform(-9, 9) for _ in range(3)]; T = (w + math.sqrt(w * w + 2 * 9.8 * max(0, c.z))) / 9.8; T2 = T * .35
        def f(t, a=a, v=v, w=w, T=T, T2=T2, r0=r0, s=s):
            u = max(0, t - t0)
            if u < T: q = u; x = v * u; z = c.z + w * u - 4.9 * u * u
            elif u < T + T2: k = u - T; q = u; x = v * T + v * .4 * k; z = 4.9 * k * (T2 - k)
            else: q = T + T2; x = v * T + v * .4 * T2; z = 0
            return dict(loc=(c.x + math.cos(a) * x, c.y + math.sin(a) * x, max(s * .4, z)), rot=[k * q for k in r0], scale=(s, s * .8, s * .6), hide=t < t0)
        bake(o, f, max(0, t0 - .04), min(S.frame_end / FPS, t0 + T + T2 + .1), 1); L.append(o)
    return L
def hide(*names):
    """render script"""
    for o in S.objects:
        if any(o.name.startswith(n) for n in names): o.hide_render = True
    for c in D.collections:
        if c.name in names: c.hide_render = True
