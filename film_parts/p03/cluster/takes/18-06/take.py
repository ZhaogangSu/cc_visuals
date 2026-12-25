import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from props18 import *
from floor18 import floor, floor_z
from dress18 import dress, replace_coarse
import numpy as np
N = begin(12, exposure=1.25); R = random.Random(1806); NF = N; XY = (0, 1, 2)
hide('白大褂铺车', '龙虾_挡路')
OFF0, OFF1 = 5.35, 7.2
POP = 5.2; DRIP = 8.0; WAKE = 9.05

def L_(t):
    for a, b in ((1.0, 2.35), (2.9, 4.75)):
        if a <= t < b: return min(1, (t - a) / .08, (b - t) / .15) * (.72 + .28 * math.sin(t * 19 + 3 * math.sin(t * 5)))
    return 0.

def fc(id_, path, idx, ts, vs, interp=1):
    """render script"""
    ad = id_.animation_data or id_.animation_data_create()
    if not ad.action: ad.action = D.actions.new(id_.name + '_A')
    c = ad.action.fcurve_ensure_for_datablock(id_, path, index=idx); k = c.keyframe_points; k.clear(); k.add(len(ts))
    co = [x for p in zip(ts, vs) for x in p]; k.foreach_set('co', co)
    for p in k: p.interpolation = 'LINEAR' if interp else 'CONSTANT'
    c.update()
def play(o, fn, t0, t1):
    """render script"""
    o.rotation_mode = 'XYZ'; F = list(range(max(1, int(fr(t0))), min(NF, int(fr(t1)) + 1) + 1)); P = [fn((f - 1) / FPS) for f in F]
    for i in range(3): fc(o, 'location', i, F, [p[0][i] for p in P]); fc(o, 'rotation_euler', i, F, [p[1][i] for p in P])
    H = [(f, float(p[2])) for f, p in zip(F, P)]; K = [H[0]] + [b for a, b in zip(H, H[1:]) if a[1] != b[1]]; fc(o, 'hide_render', 0, [k[0] for k in K], [k[1] for k in K], 0)

floor(patches=[(-3.0, 3.7, -1.95, 5.0)], wet=.54); replace_coarse(); dress('tail'); dress('coffin', skip=('wicker', 'wooden_crate', 'plastic_crate', 'broom'))
def puddle():
    a = np.linspace(-.22, .22, 9); ox, oy = [q.ravel() for q in np.meshgrid(a, a)]; best = None
    for x in np.arange(-2.66, -2.38, .04):
        for y in np.arange(4.05, 4.60, .05):
            z = float(np.max(floor_z(x + ox, y + oy))); best = (z, float(x), float(y)) if best is None or z < best[0] else best
    print('TAKE puddle', best); return best[1:]
DX, DY = puddle()
def L_keys(l, path, ks, idx=0): fc(l, path, idx, [fr(t) for t, _ in ks], [v for _, v in ks])
LV = .055
def flick(t):
    f = 1 - .10 * max(0, noise(t, 41, 5.)) - .16 * L_(t) * (.5 + .5 * math.sin(t * 88))
    for a, d in ((1.0, .35), (2.9, .5), (4.45, .4), (4.8, .5)):
        if 0 <= t - a < .5: f *= 1 - d * math.exp(-(t - a) / .08) * (.6 + .4 * math.cos((t - a) * 70))
    return max(.05, f)
def wave(t): return lerp(-2, 49.5, max(0, min(1, (t - OFF0) / (OFF1 - OFF0))) ** .60)
F_ = list(range(1, 225)); TT = [(f - 1) / FPS for f in F_]
for i, n in enumerate(HALL):
    l = D.lights[n]; o = D.objects[n]; e = l.energy * LV * (1 if i != 2 else .75); y1 = 47.5; ln = 143.; c0 = o.location.copy(); lo = []
    for t in TT: w = wave(t); lo.append(-95.5 if t < OFF0 else min(y1 - .05, max(w, lerp(-95.5, 0, min(1, (t - OFF0) / .2)))))
    fc(l, 'size_y', 0, F_, [y1 - a for a in lo]); fc(o, 'location', 1, F_, [(y1 + a) / 2 for a in lo]); fc(l, 'energy', 0, F_, [(e * flick(t) * (y1 - a) / ln if t < OFF1 else 0) for t, a in zip(TT, lo)])
w_ = D.worlds['夜'].node_tree; m_ = next(n for n in w_.nodes if n.type == 'MIX')
for c, k in enumerate((1, 1.04, 1.1)): fc(w_, m_.inputs[6].path_from_id('default_value'), c, F_, [k * (.006 * flick(t) if t < OFF0 else lerp(.006, .0002, min(1, (t - OFF0) / (OFF1 - OFF0)) ** .7)) for t in TT])

def die(td, seed):
    q = random.Random(seed); a = td + q.uniform(-.02, .03); return lambda t: flick(t) if t < a else (0 if t < a + .034 else 1.5 if t < a + .07 else .03 if t < a + .13 else .55 * (q_ := 1) if t < a + .165 else .035 * math.exp(-(t - a - .165) / .35))
def dim(f): return lambda t: .42 * f(t)
def tdead(y):
    lo = 0; k = (max(-2, min(49, y)) + 2) / 51.5; return OFF0 + (OFF1 - OFF0) * k ** (1 / .60)
def strength(m):
    n = next(x for x in m.node_tree.nodes if x.type == 'EMISSION' or (x.type == 'BSDF_PRINCIPLED')); return n.inputs['Strength' if n.type == 'EMISSION' else 'Emission Strength']
def anim_em(m, fn):
    q = m.node_tree
    for n in list(q.nodes):
        k = 'Strength' if n.type == 'EMISSION' else 'Emission Strength' if n.type == 'BSDF_PRINCIPLED' else None
        if not k: continue
        a = n.inputs[k]
        if a.is_linked:
            x = q.nodes.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; q.links.new(a.links[0].from_socket, x.inputs[0]); q.links.new(x.outputs[0], a); a = x.inputs[1]; b = 1.
        elif a.default_value <= 0: continue
        else: b = a.default_value
        fc(q, a.path_from_id('default_value'), 0, F_, [b * fn(t) for t in TT])
SM0 = D.materials['灯管_冷白'].copy(); SM0.name = 'ROW_swing'; rows_ = {}
for o in D.collections['灯_吊灯'].objects:
    y = o.matrix_world.translation.y
    for s in o.material_slots:
        if s.material and s.material.name.split('.')[0] in ('灯管_冷白', '灯管_暖白'):
            key = (s.material.name, math.floor(y / 4) if y > -3 else -1)
            if key not in rows_: m = s.material.copy(); m.name = 'ROW_%s_%d' % key; anim_em(m, dim(die(tdead(y), key[1] + 50))); rows_[key] = m
            s.link = 'OBJECT'; s.material = rows_[key]
BAD = [(o.name, o.users_collection[0].name, [round(x, 1) for x in o.matrix_world.translation]) for o in D.objects if o.type == 'MESH' and any(s.material and s.material.name.startswith('灯管_') for s in o.material_slots)]; print('TAKE leftover tubes', BAD)
OUT = ('远窗', '钠灯亮', '壁灯亮', '警灯', 'ROW_')
for m in list(D.materials):
    if m.node_tree and not m.name.startswith(OUT):
        m.name.startswith('H_tail') and [(m.node_tree.links.remove(i.links[0]) if i.is_linked else None, setattr(i, 'default_value', 0)) for n in m.node_tree.nodes for i in n.inputs if i.name == 'Emission Strength']; yd = {'灯箱': 18, '红字显示': 4, '办公室窗亮': 26, '灯管_冷白': 30, '灯管_暖白': 30}.get(m.name, 3); anim_em(m, die(tdead(yd), len(m.name)) if yd > 3 else lambda t: 1 if t < OFF0 else max(0, 1 - (t - OFF0) / .5))
for n in ('鱼台暖灯', '灵车右暖灯', '坏灯管', '东门漏光', '南门漏光', '门里漏光'):
    o = D.objects.get(n)
    if o: b = o.data.energy; fc(o.data, 'energy', 0, F_, [b * .35 * (flick(t) if t < tdead(o.location.y) else 0) for t in TT])

SWT = min((o for o in D.collections['灯_吊灯'].objects if o.type == 'MESH' and len(o.material_slots) > 1), key=lambda o: (V((o.location.x, o.location.y)) - V((0, 30))).length)
print('TAKE swing', SWT.name, SWT.location[:], SWT.rotation_euler[:])
sm = SM0
for s in SWT.material_slots:
    if s.material and s.material.name.startswith('ROW_'): s.material = sm
TLAST = 7.32; qs = random.Random(5); ST = [(OFF0 + .55 + i * .085, qs.choice((0, .12, 1, 1.2, .5, .9))) for i in range(20)]
def sw(t):
    if t < OFF0 + .5: return flick(t)
    if t > TLAST: return .06 * math.exp(-(t - TLAST) / .3)
    return [v for a, v in ST if a <= t][-1] if t >= ST[0][0] else 1
F_ = list(range(1, 265)); TT = [(f - 1) / FPS for f in F_]; anim_em(sm, dim(sw))
piv = D.objects.new('PIV', None); S.collection.objects.link(piv); L0 = SWT.location.copy(); SWT.animation_data_clear(); piv.location = L0 + V((0, .6, 0)); SWT.parent = piv; SWT.location = (0, -.6, 0)
def fpiv(t):
    a = .03 * noise(t, 3, 2.)
    v = t - OFF0 - .1
    if v > 0: a = 1.05 - math.exp(-v / 1.9) * 1.05 * math.cos(v * 3.6) * (1 if v > 0 else 0) + .0
    return (tuple(L0 + V((0, .6, 0))), (a, 0, .25 * math.sin(t * 1.3) * min(1, max(0, v))), False)
play(piv, fpiv, 0, 12)
sl = light('AREA', (0, 0, -.12), 1, (.9, 1, .95), 1.2, name='SWING_L'); sl.data.shape = 'RECTANGLE'; sl.data.size_y = 1.2; sl.data.size = .3; sl.parent = SWT; fc(sl.data, 'energy', 0, F_, [(80 * sw(t) if t > OFF0 else 0) for t in TT])

def water():
    m = D.materials['water_FLOOR']; n = m.node_tree; K = n.nodes.new; lk = n.links.new
    def M(op, a, b=None, c=None):
        x = K('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: lk(v, x.inputs[i])
        return x.outputs[0]
    ge = K('ShaderNodeNewGeometry'); sx = K('ShaderNodeSeparateXYZ'); lk(ge.outputs['Position'], sx.inputs[0]); X, Y = sx.outputs[0], sx.outputs[1]
    tv = K('ShaderNodeValue'); fc(n, tv.outputs[0].path_from_id('default_value'), 0, [1, NF], [0, (NF - 1) / FPS]); T = tv.outputs[0]; tot = None
    def ring(x, y, t0, v, lam, wd, amp, far):
        nonlocal tot
        d = M('SQRT', M('ADD', M('POWER', M('SUBTRACT', X, x), 2), M('POWER', M('SUBTRACT', Y, y), 2))); u = M('SUBTRACT', T, t0); p = M('SUBTRACT', d, M('MULTIPLY', u, v)); env = M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', p, wd), 2), -1)); h = M('MULTIPLY', M('MULTIPLY', M('SINE', M('MULTIPLY', p, 6.283 / lam)), env), M('GREATER_THAN', u, 0)); h = M('MULTIPLY', h, M('DIVIDE', amp, M('ADD', 1, M('DIVIDE', d, far)))); tot = h if tot is None else M('ADD', tot, h)
    ring(DX, DY, DRIP, .50, .055, .12, .0016, .8); ring(DX, DY, DRIP + .16, .40, .04, .09, .0010, .6); ring(DX, DY, DRIP + 1.35, .46, .05, .11, .0010, .7)
    for old in [x for x in n.nodes if x.type == 'BUMP']:
        to = [l.to_socket for l in old.outputs[0].links]; bp = K('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = 1; lk(tot, bp.inputs['Height']); lk(old.outputs[0], bp.inputs['Normal']); [lk(bp.outputs[0], q) for q in to]
water()

def gunmetal():
    for name, marks in (('GUN_STEEL', 1.), ('GUN_NICKEL_B', .8), ('GUN_NICKEL', 0.)):
        m = D.materials[name]; q = m.node_tree; b = bsdf(m); K = q.nodes.new; lk = q.links.new; tc = K('ShaderNodeTexCoord')
        if marks:
            sx = K('ShaderNodeSeparateXYZ'); lk(tc.outputs['Object'], sx.inputs[0]); cv = K('ShaderNodeCombineXYZ'); lk(sx.outputs[1], cv.inputs[0]); lk(sx.outputs[2], cv.inputs[1]); ln = K('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; lk(cv.outputs[0], ln.inputs[0]); w = K('ShaderNodeTexNoise'); w.noise_dimensions = '1D'; w.inputs['Scale'].default_value = 5200; w.inputs['Detail'].default_value = 3; lk(ln.outputs['Value'], w.inputs['W']); bp = K('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55 * marks; bp.inputs['Distance'].default_value = .00006; lk(w.outputs[0], bp.inputs['Height'])
            if b.inputs['Normal'].is_linked: lk(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
            lk(bp.outputs[0], b.inputs['Normal'])

        ge = K('ShaderNodeNewGeometry'); no = K('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 420; no.inputs['Detail'].default_value = 6; lk(tc.outputs['Object'], no.inputs['Vector']); ad = K('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; lk(no.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = .10; lk(ge.outputs['Pointiness'], ad.inputs[2]); mp = K('ShaderNodeMapRange'); lk(ad.outputs[0], mp.inputs[0]); mp.inputs[1].default_value = .575; mp.inputs[2].default_value = .625; mp.inputs[4].default_value = .75
        mx = K('ShaderNodeMix'); mx.data_type = 'RGBA'; lk(mp.outputs[0], mx.inputs[0]); col = b.inputs['Base Color']; lk(col.links[0].from_socket, mx.inputs[6]) if col.is_linked else setattr(mx.inputs[6], 'default_value', col.default_value); mx.inputs[7].default_value = (.36, .27, .19, 1); lk(mx.outputs[2], col)

cover(); gun, parts = silver_gun(); gunmetal(); ML = .191; M0, M1 = V(ANTHONY_MUZZLE), V(ANTHONY_MUZZLE_HIM); HIM = V(ANTHONY_AT_HIM); BORE = (HIM - M1).normalized()
def turn(t): return track([(0, 0.), (.5, .01), (.95, .16), (1.35, .24), (1.9, .62), (2.3, .93), (2.55, 1.02), (2.8, 1.), (12, 1.)], t)

F = list(range(1, NF + 1))
MAC = M1 + BORE * .150 + V((.008, 0, .004)); HV = (-2.33, 3.78, 1.24)
PATH = [(0, (-1.80, 2.76, 1.40)), (1.2, (-1.69, 3.05, 1.395)), (2.4, (-1.565, 3.45, 1.388)), (3.4, (-1.512, 3.66, 1.38)), (4.2, (-1.486, 3.765, 1.374)), (4.8, (-1.471, 3.835, 1.371)), (5.3, tuple(MAC)), (5.5, (-1.53, 3.84, 1.375)), (6.05, (-2.24, 3.74, 1.28)), (7.25, HV), (7.7, (-2.45, 3.40, 1.22)), (8.2, (-2.55, 2.98, 1.16)), (9.0, (-2.55, 3.04, 1.13)), (10.2, (-2.50, 3.20, 1.11)), (12, (-2.42, 3.43, 1.08))]
LOOK = [(0, (-1.63, 4.2, 1.395)), (1.4, (-1.49, 4.1, 1.385)), (2.6, (-1.43, 4.03, 1.374)), (4.2, (-1.43, 4.03, 1.366)), (5.2, tuple(M1 + V((0, 0, .001)))), (5.42, tuple(M1 + V((-.02, .05, .0)))), (6.0, (-2.05, 6.7, 1.30)), (7.25, (-2.0, 6.7, 1.26)), (7.7, (DX + .05, DY + .5, .5)), (8.05, (DX, DY, .03)), (8.45, (DX, DY + .02, .05)), (9.1, (-1.80, 5.8, 1.17)), (12, (-1.78, 5.8, 1.10))]
LENS = [(0, 90), (2.4, 84), (4.0, 64), (5.3, 50), (6.0, 38), (7.3, 38), (8.0, 45), (9.0, 40), (12, 40)]
FOC = [(0, 2.1), (5.3, .15), (5.5, .17), (6.0, 20), (7.3, 20), (7.8, 2.2), (8.5, 2.0), (9.1, 2.75), (12, 2.45)]
FST = [(0, 4.), (3.0, 6.3), (4.4, 11.), (5.35, 13.), (5.7, 6.), (6.1, 2.8), (7.6, 2.8), (9, 5.6), (12, 5.6)]
def campos(t): return V(track(PATH, t))
def fgun(t):
    u = turn(t); d0 = (V(ANTHONY_AT_WILSON) - M0).normalized(); c = campos(max(0, min(5.3, t - .12))); d1 = (c - M1).normalized(); k = ease((t - 5.4) / .5); d1 = d1.lerp(BORE, k).normalized()
    a0, a1 = math.atan2(d0.y, d0.x), math.atan2(d1.y, d1.x); a0 = a0 - 2 * math.pi if a0 > 0 else a0; a = lerp(a0, a1, u); el = lerp(math.asin(d0.z), math.asin(d1.z), u) - .055 * ease((t - 9.6) / 1.2)
    rage = (.35 + .65 * L_(t)) * (1 if t < 5.2 else .5 if t < 9 else .25); a += .011 * rage * noise(t, 21, 7.) + .005 * L_(t) * math.sin(t * 63); el += .011 * rage * noise(t, 22, 7.5) + .005 * L_(t) * math.sin(t * 71)
    d = V((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); q = d.to_track_quat('X', 'Z') @ Euler((.02 * noise(t, 23, 6.) + .10 * math.sin(u * math.pi), 0, 0)).to_quaternion()
    g0 = M0 - d0 * ML; g1 = M1 - BORE * ML; w = g0.lerp(g1, u) + V((noise(t, 24, 6.), noise(t, 25, 6.) * .5, noise(t, 26, 6.))) * .0010 * (.4 + L_(t)) + V((0, 0, .004 * math.sin(u * math.pi))); return w, q
gun.rotation_mode = 'QUATERNION'; G = [fgun((f - 1) / FPS) for f in F]
for a, b in zip(G, G[1:]):
    if a[1].dot(b[1]) < 0: b[1].negate()
for i in XY: fc(gun, 'location', i, F, [w[i] for w, _ in G]);
for i in range(4): fc(gun, 'rotation_quaternion', i, F, [q[i] for _, q in G])

key = light('SPOT', (-3.75, 3.30, 2.15), 1, (.80, .93, 1), .045, M1, 7, .7, 'KEY'); rim = light('AREA', (-.35, 6.4, 2.9), 1, (1, .62, .30), .22, M1 + V((.02, .08, .01)), name='RIM')
kd = die(OFF0 + .05, 3); rd = die(OFF0 + .30, 9)
kick = light('AREA', (-1.17, 3.90, 1.69), 1, (1, .60, .28), .035, M1, name='KICK'); kick.data.shape = 'DISK'; kick.visible_camera = False
fc(kick.data, 'energy', 0, F_, [.30 * rd(t) if t < 6. else 0 for t in TT])
fc(key.data, 'energy', 0, F_, [110 * kd(t) * (1 + .25 * noise(t, 51, 6.)) if t < 5.6 else 0 for t in TT]); fc(rim.data, 'energy', 0, F_, [16 * rd(t) if t < 6. else 0 for t in TT])

st = light('AREA', (.9, 54, 3.7), 45, (1, .72, .42), .45, (-1.2, 30, 0), name='STREET'); st.data.shape = 'DISK'
_c = campos(DRIP + .15); _p = V((DX, DY + .10, 0)); _k = 5.9 / _c.z; sky = light('AREA', (_p.x + _k * (_p.x - _c.x), _p.y + _k * (_p.y - _c.y), 5.9), 5, (.55, .72, 1), .16, _p, name='SKY'); print('TAKE sky', sky.location[:], 'puddle', DX, DY)
sky.data.shape = 'RECTANGLE'; sky.data.size_y = 1.2; fc(sky.data, 'energy', 0, [1, fr(7.4), fr(7.7), fr(8.8), fr(9.3)], [0, 0, 5, 5, 0]); sky.visible_diffuse = False; sky.visible_volume_scatter = False; WC = D.collections.new('WATER_ONLY'); [WC.objects.link(o) for o in S.objects if o.name.startswith(('WATER_FLOOR', 'DROP', 'DRIP'))]; sky.light_linking.receiver_collection = WC

def mist():
    m = D.materials.new('MIST18'); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); K = n.nodes.new; lk = n.links.new
    tc = K('ShaderNodeTexCoord'); oi = K('ShaderNodeObjectInfo'); no = K('ShaderNodeTexNoise'); no.noise_dimensions = '4D'; no.inputs['Scale'].default_value = 1.5; no.inputs['Detail'].default_value = 5; no.inputs['Distortion'].default_value = .6; lk(tc.outputs['Object'], no.inputs['Vector'])
    ad = K('ShaderNodeMath'); ad.operation = 'MULTIPLY'; ad.inputs[1].default_value = 40; lk(oi.outputs['Random'], ad.inputs[0]); lk(ad.outputs[0], no.inputs['W']); gr = K('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; lk(tc.outputs['Object'], gr.inputs[0])
    mr = K('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .38; mr.inputs['From Max'].default_value = .72; lk(no.outputs[0], mr.inputs[0]); a = K('ShaderNodeMath'); a.operation = 'MULTIPLY'; lk(mr.outputs[0], a.inputs[0]); lk(gr.outputs[1], a.inputs[1]); b = K('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.use_clamp = True; lk(a.outputs[0], b.inputs[0]); lk(oi.outputs['Alpha'], b.inputs[1])
    d = K('ShaderNodeBsdfTranslucent'); d.inputs[0].default_value = (.9, .95, 1, 1); d2 = K('ShaderNodeBsdfDiffuse'); d2.inputs[0].default_value = (.9, .95, 1, 1); s1 = K('ShaderNodeMixShader'); lk(d.outputs[0], s1.inputs[1]); lk(d2.outputs[0], s1.inputs[2]); tr = K('ShaderNodeBsdfTransparent'); s2 = K('ShaderNodeMixShader'); lk(b.outputs[0], s2.inputs[0]); lk(tr.outputs[0], s2.inputs[1]); lk(s1.outputs[0], s2.inputs[2]); o = K('ShaderNodeOutputMaterial'); lk(s2.outputs[0], o.inputs[0]); return m
MIST = mist(); PUFFS = [.15] + [1.0 + i * .34 for i in range(4)] + [2.9 + i * .34 for i in range(5)]
bpy.ops.mesh.primitive_plane_add(size=2); pm = bpy.context.object; me_ = pm.data; me_.materials.append(MIST); D.objects.remove(pm)
for j, tp in enumerate(PUFFS):
    o = D.objects.new('MIST_%d' % j, me_); S.collection.objects.link(o); o.visible_shadow = False; quiet = tp < .9 or tp > 5.3; v = .5 if quiet else R.uniform(1.0, 1.5); ang = R.uniform(-.25, .25); life = 1.25; ro = R.uniform(0, 6)
    dr = V((-1.2, .25 + ang, .05)).normalized() if tp < 1.9 else V((-.45 + ang, -.8, .08)).normalized(); Fp = list(range(max(1, int(fr(tp)) - 1), min(NF, int(fr(tp + life)) + 2)))
    if not Fp: continue
    P = []
    for f in Fp:
        u = max(0, (f - 1) / FPS - tp); s_ = .05 + .30 * (1 - math.exp(-u / .5)) + .10 * u; p = V((-1.30, 4.36, 1.50)) + dr * v * .27 * (1 - math.exp(-u / .42)) + V((-.05 * u, .02, .10 * u)); e = (campos((f - 1) / FPS) - p).to_track_quat('Z', 'Y').to_euler(); P.append((p, (e.x, e.y, e.z + ro + .4 * u), s_, (.85 if not quiet else .4) * min(1, u / .07) * max(0, 1 - u / life) ** 1.5))
    o.rotation_mode = 'XYZ'
    for i in XY: fc(o, 'location', i, Fp, [p[0][i] for p in P]); fc(o, 'rotation_euler', i, Fp, [p[1][i] for p in P]); fc(o, 'scale', i, Fp, [p[2] for p in P])
    fc(o, 'color', 3, Fp, [p[3] for p in P]); fc(o, 'hide_render', 0, [1, Fp[0], Fp[-1]], [1, 0, 1], 0)

SP = mat('SPARK18', (1, .6, .25), .5, emit=60, emit_color=(1, .55, .2)); GLS = mat('GLASS18', (.8, .9, .92), .1, coat=1)
def rain(c, t0, n, m, size, seed, long_=1., hot=True):
    Q = random.Random(seed); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); b = bpy.context.object; me = b.data; me.materials.append(m); D.objects.remove(b)
    for i in range(n):
        o = D.objects.new('RAIN', me); S.collection.objects.link(o); a = Q.uniform(0, 6.283); v = Q.uniform(.1, 1.7); vz = Q.uniform(-4.2, .8); t1 = t0 + Q.uniform(0, .10 if i % 3 else .45); T_ = (vz + math.sqrt(vz * vz + 19.6 * c[2])) / 9.8; s = size * Q.uniform(.5, 1.2); w = Q.uniform(.9, 2.2); T2 = 2 * w / 9.8; cl = Q.uniform(.7, 1.5)
        Fp = [f for f in F if t1 - .04 <= (f - 1) / FPS <= t1 + min(T_ + T2 + .3, cl if hot else 9)]; P = []
        for f in Fp:
            u = max(0, (f - 1) / FPS - t1); x = v * min(u, T_) + v * .5 * max(0, min(u - T_, T2)); z = c[2] + vz * u - 4.9 * u * u if u < T_ else max(.004, w * (u - T_) - 4.9 * (u - T_) ** 2); sz = vz - 9.8 * u if u < T_ else 0; P.append(((c[0] + math.cos(a) * x, c[1] + math.sin(a) * x, max(.004, z)), 1 + (abs(sz) * long_ if hot else 0)))
        if len(Fp) < 2: continue
        for k in XY: fc(o, 'location', k, Fp, [p[0][k] for p in P]); fc(o, 'scale', k, Fp, [s * (p[1] if k == 2 else 1) * (1 if not hot else max(.05, 1 - (i2 / len(P)) ** 2)) for i2, p in enumerate(P)])
        fc(o, 'hide_render', 0, [1, Fp[0], Fp[-1]], [1, 0, 1 if hot else 0], 0)
rain((-1.3, 7.2, 5.9), POP, 80, SP, .0032, 11, 1.4); rain((-1.9, 9.5, 5.9), POP + .02, 40, SP, .0032, 12, 1.4); rain((-1.3, 7.0, 5.9), POP, 40, GLS, .012, 13, hot=False)
fl = light('POINT', (-1.6, 7.0, 5.7), 0, (1, .85, .6), .08, name='FLASH'); fc(fl.data, 'energy', 0, [1, fr(POP) - 1, fr(POP), fr(POP) + 1, fr(POP) + 2, fr(POP) + 3, fr(POP) + 5, fr(POP) + 16], [0, 0, 2600, 900, 1800, 500, 260, 0])

dr_ = D.objects.new('DRIP', D.meshes['ICECHIP'] if 'ICECHIP' in D.meshes else me_); D.objects.remove(dr_)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.004); dp = bpy.context.object; dp.name = 'DRIP'; dp.data.materials.append(mat('DROP18', (.9, .95, 1), .02, trans=1, ior=1.33))
play(dp, lambda t: ((DX, DY, max(-.05, 5.9 - 4.9 * max(0, t - (DRIP - 1.097)) ** 2)), (0, 0, 0), not (DRIP - 1.097 < t < DRIP)), DRIP - 1.2, DRIP + .1)

up = lambda t: ease((t - WAKE) / 1.5); F3 = list(range(round(fr(WAKE)) - 1, NF + 1)); T3 = [(f - 1) / FPS for f in F3]
PV = V((-2.32, 5.72, 5.95)); LZ = 1.72; HL = PV.z - LZ
SWA = [(.055 * math.cos((t - WAKE) * 1.59 + .35) * math.exp(-max(0, t - WAKE) / 7), .02 * math.sin((t - WAKE) * 1.59)) for t in T3]
from dress18 import prop
hp = D.objects.new('LAMP_PIV', None); S.collection.objects.link(hp); hp.location = PV
hl = prop('hanging_industrial_lamp', (0, 0, -HL), scale=.62); hl.parent = hp; hl.name = 'LAMP_COFFIN'
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.004, depth=HL - .83); cd_ = bpy.context.object; cd_.name = 'LAMP_CORD'; cd_.location = (0, 0, -(HL - .83) / 2); cd_.parent = hp; cd_.data.materials.append(mat('CORD18', (.02, .02, .02), .6))
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=.028); bu = bpy.context.object; bu.name = 'LAMP_BULB'; bu.location = (0, 0, -HL + .05); bu.parent = hp; BM = mat('BULB18', (1, .8, .5), .3, emit=1, emit_color=(1, .56, .22)); bu.data.materials.append(BM); bu.visible_shadow = False
co = light('SPOT', (0, 0, -HL + .012), 0, (1, .60, .28), .05, name='COFFIN', spot=128, blend=.55); co.parent = hp
wm = lambda t: 0 if t < WAKE else min(1, (t - WAKE) / 1.1) ** 1.7 * (1 - .5 * math.exp(-((t - WAKE - .35) / .05) ** 2))
fc(co.data, 'energy', 0, [1] + F3, [0] + [28 * wm(t) * (1 + .03 * noise(t, 62, 3.)) for t in T3])
es = bsdf(BM).inputs['Emission Strength']; fc(BM.node_tree, es.path_from_id('default_value'), 0, [1] + F3, [0] + [45 * wm(t) for t in T3])
for i in (0, 1): fc(hp, 'rotation_euler', i, [1] + F3, [SWA[0][i]] + [a[i] for a in SWA])

KICK = []
cd = D.cameras.new('CAM18'); cam = D.objects.new('CAM18', cd); S.collection.objects.link(cam); S.camera = cam; cd.clip_start = .01; cd.clip_end = 500; cd.dof.use_dof = True; cam.rotation_mode = 'QUATERNION'; PP = []; QQ = []; pq = None
for f in F:
    t = (f - 1) / FPS; p = campos(t); q = V(track(LOOK, t)); d = (q - p).length; k = [0., 0., 0.]; near = min(1, max(.07, (p - M1).length / 1.3)); step = math.sin(t * 2 * math.pi * 1.55) * (1 - ease((t - 3.4) / .9)) * near
    for a, s in KICK:
        if t >= a: e = s * math.exp(-(t - a) / .28); k = [k[i] + e * math.sin((t - a) * (17 + 4 * i)) for i in range(3)]
    p += V((noise(t, 1, .4), noise(t, 2, .4) * .4, noise(t, 3, .4) * .7)) * .013 * near + V((.006 * math.sin(t * math.pi * 1.55) * near, 0, .009 * step)) + V(k) * .004
    q += V((noise(t, 4, .35), 0, noise(t, 5, .35))) * .0065 * d + V((k[0], 0, k[1])) * .010 * d
    r = (q - p).to_track_quat('-Z', 'Y') @ Euler((0, 0, math.radians(.6 * noise(t, 6, .35) + .8 * k[2] + track([(0, -1.), (4.5, 1.5), (6.2, -.8), (9, 0), (12, .4)], t)))).to_quaternion()
    if pq and r.dot(pq) < 0: r.negate()
    pq = r.copy(); PP.append(p); QQ.append(r)
for i in XY: fc(cam, 'location', i, F, [p[i] for p in PP])
for i in range(4): fc(cam, 'rotation_quaternion', i, F, [q[i] for q in QQ])
fc(cd, 'lens', 0, F, [track(LENS, (f - 1) / FPS) for f in F]); fz = lambda f: (G[f - 1][1] @ V((ML, 0, 0)) + G[f - 1][0] - PP[f - 1]).dot(QQ[f - 1] @ V((0, 0, -1)))
fc(cd, 'dof.focus_distance', 0, F, [max(.05, fz(f) + .0015) if f <= fr(5.40) else track(FOC, (f - 1) / FPS) for f in F]); fc(cd, 'dof.aperture_fstop', 0, F, [track(FST, (f - 1) / FPS) for f in F])
print('TAKE speed max', max((b - a).length * 30 for a, b in zip(PP, PP[1:])), 'min over 1 s', min((PP[i + 30] - PP[i]).length for i in range(0, 330)))
look.wear(.5, skip=('RIFL', 'GUN_', 'CASKET', 'BRONZE', 'H_', 'MIST', 'SPARK', 'WATER'));
sub('Anthony', '你到底是谁？', 'Who the hell are you?', 1.0, 2.7); sub('Anthony', '我打听了你两天！', 'Two days I been asking!', 2.9, 5.0); sub('他', 'Mel 的朋友。', "A friend of Mel's.", 9.1, 11.4)
finish()
