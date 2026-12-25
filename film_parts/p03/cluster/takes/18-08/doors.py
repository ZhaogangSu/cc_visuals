"""render script"""
from props18 import *
import numpy as np
rad = math.radians; R = random.Random(18)
def mw(o): return o.matrix_world
bpy.context.view_layer.update()

def tube_mats():
    out = []; cache = {}
    for o in D.collections['灯_吊灯'].objects:
        p = mw(o).translation
        for s in o.material_slots:
            if s.material and s.material.name.startswith('灯管'):
                x, y = round(p.x, 1), round(p.y, 1); k = (x, round(y / 4), s.material.name)
                if k not in cache:
                    m = s.material.copy(); n = next(n for n in m.node_tree.nodes if n.type in ('EMISSION', 'BSDF_PRINCIPLED') and n.inputs['Strength' if n.type == 'EMISSION' else 'Emission Strength'].default_value > 0)
                    q = n.inputs['Strength' if n.type == 'EMISSION' else 'Emission Strength']; b_ = q.default_value
                    if q.is_linked: x_ = m.node_tree.nodes.new('ShaderNodeMath'); x_.operation = 'MULTIPLY'; m.node_tree.links.new(q.links[0].from_socket, x_.inputs[0]); m.node_tree.links.new(x_.outputs[0], q); q = x_.inputs[1]; b_ = 1.
                    cache[k] = (x, y, m, q, b_)
                s.link = 'OBJECT'; s.material = cache[k][2]
    return list(cache.values())
def tube_keys(T_, K):
    x, y, m, q, b = T_
    for t, v in K: q.default_value = b * v; q.keyframe_insert('default_value', frame=fr(t))
    lin(m.node_tree)
ON = lambda t, l=1.: [(0, 0), (t, 0), (t + .034, 1.2 * l), (t + .1, .15 * l), (t + .17, .1 * l), (t + .2, 1.1 * l), (t + .3, l)]
def strip_light(x, y, sx, sy, K, col=(.93, 1, .96), z=6.):
    o = light('AREA', (x, y, z), 0, col, 1.); o.data.shape = 'RECTANGLE'; o.data.size = sx; o.data.size_y = sy; anim(o.data, 'energy', K); return o
def dark():
    """render script"""
    hall(0, fill=.012); D.lights['坏灯管'].energy = 0
    for n in ('鱼台暖灯', '灵车右暖灯'): D.lights[n].energy = 0
    for o in D.collections['灯箱招牌'].objects:
        for s in o.material_slots:
            m = s.material
            if m and m.node_tree and not m.get('dim'):
                m['dim'] = 1
                for n in m.node_tree.nodes:
                    for k in ('Strength', 'Emission Strength'):
                        if n.type in ('EMISSION', 'BSDF_PRINCIPLED') and k in n.inputs and not n.inputs[k].is_linked: n.inputs[k].default_value *= .02
    hide('白大褂铺车', '叉车', '运鱼推车', '翁老板坐的箱', '警戒带')

def halo_mat(name, col, e, puff=False):
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); tc = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'; L.new(tc.outputs['Object'], g.inputs[0]); em_ = N.new('ShaderNodeEmission'); em_.inputs[0].default_value = (*col, 1); p = N.new('ShaderNodeMath'); p.operation = 'POWER'; L.new(g.outputs['Fac'], p.inputs[0]); tr = N.new('ShaderNodeBsdfTransparent')
    if puff:
        p.inputs[1].default_value = 1.4; no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.7; no.inputs['Detail'].default_value = 5; oi = N.new('ShaderNodeObjectInfo'); ad = N.new('ShaderNodeVectorMath'); L.new(tc.outputs['Object'], ad.inputs[0]); mu = N.new('ShaderNodeVectorMath'); mu.operation = 'SCALE'; mu.inputs[0].default_value = (31, 17, 9); L.new(oi.outputs['Random'], mu.inputs['Scale']); L.new(mu.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], no.inputs['Vector'])
        r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .38; r.inputs[2].default_value = .72; L.new(no.outputs[0], r.inputs[0]); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; L.new(p.outputs[0], a.inputs[0]); L.new(r.outputs[0], a.inputs[1]); b = N.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; L.new(a.outputs[0], b.inputs[0]); L.new(oi.outputs['Alpha'], b.inputs[1]); em_.inputs[1].default_value = e; mx = N.new('ShaderNodeMixShader'); L.new(b.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em_.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    else:
        p.inputs[1].default_value = 5.; k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.name = 'GAIN'; k.inputs[1].default_value = e; L.new(p.outputs[0], k.inputs[0]); L.new(k.outputs[0], em_.inputs[1]); ad = N.new('ShaderNodeAddShader'); L.new(em_.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], o.inputs[0])
    return m
def disc(loc, r, m, face, name='HALO'):
    me = D.meshes.new(name); n = 28; me.from_pydata([(math.cos(i / n * math.tau), math.sin(i / n * math.tau), 0) for i in range(n)], [], [list(range(n))]); me.materials.append(m); o = D.objects.new(name, me); S.collection.objects.link(o); o.location = loc; o.scale = (r, r, r); o.rotation_euler = (V(face) - V(loc)).to_track_quat('Z', 'Y').to_euler(); o.visible_shadow = False; o.visible_diffuse = False; return o
def vapour(src, drift, face, n=9, life=2.6, r=.5, e=.22, col=(.8, .82, .9), t1=None, t0=0., name='VAP'):
    """render script"""
    m = D.materials.get(name) or halo_mat(name, col, e, True); t1 = S.frame_end / FPS if t1 is None else t1
    for i in range(n):
        o = disc(src, r, m, face, 'VAPOUR'); q = o.rotation_euler.copy(); ph = i / n * life; j = [R.uniform(-1, 1) for _ in range(4)]
        for f in range(1, S.frame_end + 1, 3):
            t = (f - 1) / FPS; u = ((t + ph) % life) / life; k = int((t + ph) / life); s = r * (.25 + .95 * u); o.location = V(src) + V(drift) * u + V((j[0], j[1], j[2])) * .16 * u * r * 2; o.scale = (s, s, s); a = math.sin(math.pi * min(1, u * 1.02)) ** .8 * (1 if t0 <= t <= t1 else 0); o.color = (1, 1, 1, a); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f); o.keyframe_insert('color', frame=f)
            if u < .08: o.scale = (.001,) * 3; o.keyframe_insert('scale', frame=f)
        lin(o)

def crate(src, at_, yaw, name='CRATE'):
    """render script"""
    s = D.objects[src]; vs = np.array([mw(s) @ v.co for v in s.data.vertices]); c = (vs.min(0) + vs.max(0)) / 2; c[2] = vs[:, 2].min(); o = D.objects.new(name, s.data); S.collection.objects.link(o); e = D.objects.new(name + '_E', None); S.collection.objects.link(e); o.parent = e; o.matrix_local = Matrix.Translation(-V(c)) @ mw(s); e.location = at_; e.rotation_euler = (0, 0, yaw); e['size'] = tuple(float(x) for x in vs.max(0) - vs.min(0)); return e
class Wall:
    """render script"""
    def __init__(s, c, target, kinds, us, z, tiers, seed=0, w=.62):
        q = random.Random(seed); s.d = (V(target[:2]) - V(c[:2])).normalized(); s.p = V((s.d.y, -s.d.x)); s.c = V(c[:2]); s.yaw = math.atan2(s.d.y, s.d.x) + math.pi / 2; s.guns = []; s.t = V(target); s.us, s.z = us, z; s.boxes = []
        edges = [us[0] - w - .06] + [None] * 0; cols = [(us[i] + us[i + 1]) / 2 for i in range(len(us) - 1)]; wd = [us[i + 1] - us[i] for i in range(len(us) - 1)]
        cols = [us[0] - w / 2 - .035] + cols + [us[-1] + w / 2 + .035]; wd = [w] + wd + [w]
        for u, w_ in zip(cols, wd):
            zz = 0
            for k in range(tiers + (1 if q.random() < .4 else 0)):
                n = q.choice(kinds); e = crate(n, (0, 0, 0), 0); sx, sy, sz = e['size']; f = (w_ - .055) / sx; e.scale = (f, 1, 1); p = s.c + s.p * (u + q.uniform(-.008, .008)) - s.d * (sy / 2 + q.uniform(0, .03)); e.location = (p.x, p.y, zz); e.rotation_euler = (0, 0, s.yaw + q.uniform(-.025, .025)); zz += sz * .985; s.boxes.append(e)
    def arm(s, stick=.075):
        for u, z in zip(s.us, s.z):
            r, _ = black_gun(); m = s.c + s.p * u + s.d * stick; s.guns.append((r, V((m.x, m.y, z)))); aim(r, (m.x, m.y, z), s.t)
        return s
    def life(s, jerk=None, seed=0, amp=1.):
        """render script"""
        for i, (r, m) in enumerate(s.guns):
            q = random.Random(seed + i); o = q.uniform(.0, .13); a, b = q.uniform(-.13, .13), q.uniform(.02, .07)
            def f(t, i=i, m=m, o=o, a=a, b=b, r=r):
                y = .010 * amp * noise(t, seed + 7 * i, 1.1); p = .008 * amp * noise(t, seed + 7 * i + 3, 1.3);
                if jerk is not None and t > jerk + o: x = t - jerk - o; g = 1 - math.exp(-x / .04); h = math.exp(-x / .5); y += a * g * (.35 + .65 * h) + .02 * h * math.sin(x * 40); p += b * g * h
                d = s.t - m; d = Matrix.Rotation(y, 3, 'Z') @ d; d.z += p * d.length; l, e = aim(r, m, m + d); return dict(loc=l, rot=e)
            bake(r, f)
        return s
FOAM = ['泡沫箱5.026', '泡沫箱5.027']; MIX = ['泡沫箱5.026', '蜡纸箱白1.132', '泡沫箱5.027']
WENG_C, PAUL_C = (.02, 6.02), (-3.62, -.62); TAIL = (-1.06, 3.99, 1.36)
def weng(jerk=None): return Wall(WENG_C, TAIL, MIX, (-.52, -.02, .5), (.93, 1.04, .90), 4, 3, .6).arm().life(jerk, 31)
def paul(jerk=None): return Wall(PAUL_C, TAIL, FOAM, (-.24, .24), (1.10, 1.03), 4, 8, .55).arm().life(jerk, 57)

MZ = V((-1.03, 3.99, 1.36)); WR = MZ + (MZ - V((-2.2, .65, 1.5))).normalized() * .20
def silver(yaw_keys, pitch=None, shake=.4):
    """render script"""
    r, L = silver_gun(); r.rotation_mode = 'XYZ'
    def f(t):
        s_ = shake if not hasattr(shake, '__len__') else track(shake, t); y = rad(track(yaw_keys, t) + s_ * 2.2 * noise(t, 91, 3.2) + s_ * .5 * math.sin(t * 58)); p = rad((track(pitch, t) if pitch else 0) + s_ * 1.6 * noise(t, 92, 3.) + s_ * .45 * math.sin(t * 67 + 1)); d = V((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))); l, e = aim(r, WR + d * .20, WR + d * 3); return dict(loc=l, rot=e)
    bake(r, f); return r

def vans(K, spot_e=60000, glare=60.):
    """render script"""
    lamps = []; hm = halo_mat('HEADHALO', (.86, .93, 1), glare); cm = mat('HEADCORE', (1, 1, 1), .3, emit=0, emit_color=(.9, .95, 1)); emit_keys(cm, [(t, 260 * k) for t, k in K]); g = hm.node_tree.nodes['GAIN'].inputs[1]
    for t, k in K: g.default_value = glare * k; g.keyframe_insert('default_value', frame=fr(t))
    lin(hm.node_tree)
    for i, (cx, cy, yw) in enumerate(((-1.55, -101.6, 4), (1.6, -102.4, -5))):
        van, txt = D.objects['福旺货车%d' % i], D.objects['福旺字%d' % i]; vs = np.array([mw(van) @ V(b) for b in van.bound_box]); c = vs.mean(0); nose = mw(van).to_3x3() @ V((0, 1, 0)); nose = max((nose, -nose), key=lambda v: v.x); a = math.atan2(1, 0) - math.atan2(nose.y, nose.x) + rad(yw); M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((-c[0], -c[1], 0))
        for o in (van, txt): w = M @ mw(o); o.parent = None; o.matrix_world = w
        f = Matrix.Rotation(rad(yw), 3, 'Z') @ V((0, 1, 0)); s = V((f.y, -f.x, 0)); L_ = 3.2
        for k in (-.78, .78):
            p = V((cx, cy, .82)) + f * L_ + s * k; o = disc(p, .13, cm, p + f, 'HEAD'); disc(p + f * .15, 3.4, hm, p + f * 9 + V((0, 0, .05)))
            l = light('SPOT', tuple(p + f * .3), 0, (.86, .93, 1), .1, to=(p.x * .6, 0, .2), spot=16, blend=.8); anim(l.data, 'energy', [(t, spot_e * q) for t, q in K]); lamps.append(l)
    return lamps

def sedan(t0, dur=2.6, warm=1.):
    ds = [D.objects['黑轿车后门'], D.objects['轿车门内板']]; K = lambda t: ease((t - t0) / dur)
    for o in ds:
        w = mw(o).copy(); o.parent = None; o.matrix_world = w; e = w.to_euler(); bake(o, lambda t, e=e: dict(rot=(0, 0, e.z * (.03 + .97 * K(t)))), step=2)
    tt = [t0 + dur * i / 12 for i in range(13)]
    k = light('AREA', (-17.75, -19.85, 1.22), 0, (1, .66, .3), .7, to=(-15.2, -17.8, 0)); anim(k.data, 'energy', [(0, 0)] + [(t, 150 * warm * K(t)) for t in tt]); k.data.spread = rad(120)
    k = light('SPOT', (-17.6, -19.9, 1.0), 0, (1, .66, .3), .25, to=(-9, -9, 0), spot=60, blend=.9); anim(k.data, 'energy', [(0, 0)] + [(t, 1500 * warm * K(t)) for t in tt])
    me = D.meshes.new('CABIN'); me.from_pydata([(-17.66, -20.28, .42), (-17.66, -19.4, .42), (-17.66, -19.4, 1.28), (-17.66, -20.28, 1.28)], [], [(0, 1, 2, 3)]); m = mat('CABIN18', (.4, .25, .12), .6, emit=0, emit_color=(1, .62, .27)); me.materials.append(m); o = D.objects.new('CABIN', me); S.collection.objects.link(o); emit_keys(m, [(0, .1)] + [(t, .1 + 5 * warm * K(t)) for t in tt])
    tm = mat('TAILRED', (.5, .01, .01), .3, emit=9, emit_color=(1, .03, .015))
    vapour((-18.4, -17.55, .35), (.9, .5, 1.5), (-3, 0, 1.4), 10, 2.8, .75, .35, (1, .72, .5), name='EXHAUST')
    D.lights['轿车侧光'].energy *= .5; D.lights['南门外路灯'].energy *= .5

def west(sign, blue, gust=()):
    s0 = D.objects['软帘1.5']; w0 = mw(s0).copy(); ob = [(s0, 0.)]
    for dx in (1.62, 4.86): c = s0.copy(); S.collection.objects.link(c); ob.append((c, dx))
    for i, (o, dx) in enumerate(ob):
        o.parent = None; H = 4.5; pv = V((w0.translation.x + dx, w0.translation.y, H)); rz = w0.to_euler().z
        def f(t, i=i, pv=pv, rz=rz):
            a = .10 + .085 * math.sin(t * 1.25 + i * .7) + .05 * math.sin(t * 2.3 + i * 1.9)
            for g, k in gust: a += k * math.exp(-((t - g) / .8) ** 2)
            M = Matrix.Translation(pv) @ Matrix.Rotation(-a, 4, 'X') @ Matrix.Translation((0, 0, -H)) @ Matrix.Rotation(rz, 4, 'Z'); return dict(loc=M.translation, rot=M.to_euler())
        bake(o, f, step=2)
    sg = D.objects['西门牌']; m = sg.material_slots[0].material.copy(); sg.material_slots[0].link = 'OBJECT'; sg.material_slots[0].material = m; b = bsdf(m); im = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'); m.node_tree.links.new(im.outputs[0], b.inputs['Emission Color']); emit_keys(m, sign)
    for loc, to, sz, k in (((0, 58, 7), (0, 30, 0), 7, 5200), ((-1, 50.5, 4.2), (0, 40, 0), 3, 700)):
        l = light('AREA', loc, 0, (.28, .52, 1), sz, to=to); anim(l.data, 'energy', [(t, k * q) for t, q in blue])
