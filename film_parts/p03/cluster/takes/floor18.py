"""render script"""
from common18 import *
import numpy as np, sys
LEVEL = -.001; TILE = dict(worn=2.7, dam=5.3, gar=2.1, crack=3.4, snow=.62); JX, JY = 3.05, 3.66; JOX, JOY = .62, .35
DRAIN = (4.45, 4.65); SPOTS = [(-2.3, 2.7, .75, 1.), (-2.55, -2.75, .95, 1.), (-3.5, 4.35, .95, .9), (-5.4, 3.4, .9, .8), (-1.6, 5.0, .6, .5), (-4.0, -3.6, .8, .7), (1.7, 5.2, .8, .6), (-1.2, -3.9, .7, .6), (-4.7, 7.8, .9, .9), (2.6, -4.3, .9, .6), (-3.9, .5, .55, .55)]
BLOOD = [(-3.4, 4.2, .9), (-2.3, 2.6, .5), (-4.7, 6.2, 1.1), (-1.5, 5.0, .4)]
_sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
_st = {}
def _vn(x, y, seed):
    i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u = u * u * u * (u * (6 * u - 15) + 10); v = v * v * v * (v * (6 * v - 15) + 10)
    def h(a, b): q = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453; return q - np.floor(q)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def _fb(x, y, f, seed, o=4): return sum(_vn(x * f * 2 ** k + 13.7 * k, y * f * 2 ** k - 7.1 * k, seed + k) * .5 ** (k + 1) for k in range(o)) / (1 - .5 ** o)
def _macro(x, y):
    """render script"""
    wx, wy = x + .5 * (_vn(x * .9, y * .9, 31) - .5), y + .5 * (_vn(x * .9, y * .9, 32) - .5); n = .44 * _vn(wx * .43, wy * .37, 1) + .28 * _vn(wx * 1.05, wy * .95, 2) + .16 * _vn(wx * 2.6, wy * 2.4, 3) + .12 * _fb(wx, wy, 6., 4, 3)
    i, j = np.floor((x - JOX) / JX), np.floor((y - JOY) / JY); q = np.sin(i * 41.3 + j * 17.9) * 9371.7; return n + .05 * ((q - np.floor(q)) - .5) + .075 * np.exp(-((np.abs(np.abs(x) - 4.55) / .22) ** 2)) - .03 * np.exp(-(((np.abs(np.abs(x) - 4.55) - .55) / .25) ** 2))
def _tex(name, x, y):
    if name not in _st:
        im = D.images[name]; a = np.empty(im.size[0] * im.size[1] * 4, 'f'); im.pixels.foreach_get(a); _st[name] = a.reshape(im.size[1], im.size[0], 4)[..., 0].copy(); del a; im.buffers_free()
    A = _st[name]; h, w = A.shape; u, v = x * w - .5, y * h - .5; i, j = np.floor(u).astype(int), np.floor(v).astype(int); p, q = u - i, v - j; g = lambda a, b: A[b % h, a % w]; return (g(i, j) * (1 - p) + g(i + 1, j) * p) * (1 - q) + (g(i, j + 1) * (1 - p) + g(i + 1, j + 1) * p) * q
def _joint(x, y, w=.0055):
    d = np.minimum(np.abs((x - JOX + JX / 2) % JX - JX / 2), np.abs((y - JOY + JY / 2) % JY - JY / 2)); return _sm((w + .002 - d) / .003)
def floor_z(x, y, fine=False, wet=None):
    q = _st['q'] if wet is None else wet; x, y = np.asarray(x, float), np.asarray(y, float); z = (_macro(x, y) - q) * .030; z = np.where(z > 0, .0032 * np.tanh(z / .0032), .0100 * np.tanh(z / .0100)) + LEVEL
    if fine: z = z + .0022 * (_tex('FL_worn_disp', x / TILE['worn'], y / TILE['worn']) - .5) + .0030 * (_tex('FL_gar_disp', x / TILE['gar'] + .3, y / TILE['gar']) - .55)
    return z - .008 * _joint(x, y)
def slush_cover(x, y):
    n = .55 * _fb(x, y, 3.1, 60, 4) + .45 * _fb(x, y, 11, 70, 3); m = np.zeros_like(x)
    for a, b, r, k in SPOTS: m = np.maximum(m, k * np.exp(-((np.hypot(x - a, (y - b) * .8) / r) ** 2) * 1.3))
    g = .6 * _vn(x * 34, y * 34, 81) + .4 * _vn(x * 71, y * 71, 82); return _sm((m * 1.15 + (n - .5) * 1.7 + (g - .5) * .55 - .44) / .55)

class _N:
    def __init__(s, name): s.m = D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.N = s.t.nodes; s.L = s.t.links; s.pos = s.N.new('ShaderNodeNewGeometry').outputs['Position']
    def new(s, k, **a): n = s.N.new(k); [setattr(n, i, v) for i, v in a.items()]; return n
    def put(s, v, sock):
        if hasattr(v, 'node'): s.L.new(v, sock)
        else: sock.default_value = v
    def M(s, op, a, b=0., c=None, clamp=False): n = s.new('ShaderNodeMath', operation=op, use_clamp=clamp); s.put(a, n.inputs[0]); s.put(b, n.inputs[1]); c is not None and s.put(c, n.inputs[2]); return n.outputs[0]
    def ramp(s, v, a, b, c=0., d=1.): n = s.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.put(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', q) for i, q in enumerate((a, b, c, d))]; return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'): n = s.new('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.put(f, n.inputs[0]); s.put(a, n.inputs[6]); s.put(b, n.inputs[7]); return n.outputs[2]
    def noise(s, sc, det=3., rough=.55, v=None, w=None):
        n = s.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D' if w is not None else '3D'; n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; s.L.new(v or s.pos, n.inputs['Vector'])
        if w is not None: n.inputs['W'].default_value = 0; n.inputs['W'].keyframe_insert('default_value', frame=1); n.inputs['W'].default_value = w * (S.frame_end - 1) / FPS; n.inputs['W'].keyframe_insert('default_value', frame=S.frame_end); lin(s.t)
        return n.outputs[0]
    def img(s, name, tile, off=(0, 0)): mp = s.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3; mp.inputs['Location'].default_value = (*off, 0); s.L.new(s.pos, mp.inputs[0]); n = s.new('ShaderNodeTexImage', image=D.images[name]); s.L.new(mp.outputs[0], n.inputs[0]); return n.outputs[0]
    def bw(s, c): n = s.new('ShaderNodeRGBToBW'); s.L.new(c, n.inputs[0]); return n.outputs[0]
    def attr(s, k): n = s.new('ShaderNodeAttribute', attribute_name=k); return n.outputs['Fac']
def _water_nodes(q, bump=1., drift=.35):
    """render script"""
    a = q.noise(7.5, 2., .5, w=drift); b = q.noise(31, 2., .5, w=drift * 1.7); bp = q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .20 * bump; bp.inputs['Distance'].default_value = .0022; q.L.new(q.M('ADD', q.M('MULTIPLY', a, .8), q.M('MULTIPLY', b, .12)), bp.inputs['Height'])
    gl = q.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .015; gl.inputs['Color'].default_value = (1, 1, 1, 1); q.L.new(bp.outputs[0], gl.inputs['Normal']); tr = q.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.60, .61, .59, 1); df = q.new('ShaderNodeBsdfDiffuse'); fr_ = q.new('ShaderNodeFresnel'); fr_.inputs[0].default_value = 1.33; q.L.new(bp.outputs[0], fr_.inputs['Normal'])
    pk = q.attr('pink'); q.L.new(q.mix(pk, (.10, .10, .09, 1), (.20, .035, .028, 1)), df.inputs[0]); film = q.ramp(q.noise(3.3, 6., .7), .52, .74, .03, .20); body = q.M('ADD', film, q.M('MULTIPLY', pk, .22), clamp=True); m = q.new('ShaderNodeMixShader'); q.put(body, m.inputs[0]); q.L.new(tr.outputs[0], m.inputs[1]); q.L.new(df.outputs[0], m.inputs[2]); o = q.new('ShaderNodeMixShader'); q.L.new(fr_.outputs[0], o.inputs[0]); q.L.new(m.outputs[0], o.inputs[1]); q.L.new(gl.outputs[0], o.inputs[2]); return o.outputs[0]
def _concrete():
    q = _N('FLOOR_水泥'); b = q.N['Principled BSDF']; I = b.inputs; w1 = q.img('FL_worn_diff', TILE['worn']); d1 = q.img('FL_dam_diff', TILE['dam'], (.37, .11)); g1 = q.img('FL_gar_diff', TILE['gar'], (.3, 0)); big = q.noise(.55, 5., .6); mid = q.noise(2.3, 6., .65); fine = q.noise(240, 2., .6)
    dg = q.bw(d1); gg = q.bw(g1); c = q.mix(q.ramp(big, .38, .62), w1, q.mix(.62, d1, q.mix(1., dg, (1.25, 1.22, 1.14, 1), 'MULTIPLY'))); c = q.mix(.75, c, q.mix(1., gg, (4.4, 4.3, 4.1, 1), 'MULTIPLY'), 'MULTIPLY'); c = q.mix(.8, c, q.mix(1., q.mix(1., dg, dg, 'MULTIPLY'), (38, 37, 35, 1), 'MULTIPLY'), 'MULTIPLY'); c = q.mix(1., c, (1.15, 1.12, 1.06, 1), 'MULTIPLY'); pit = q.ramp(q.noise(95, 3., .6), .66, .73); c = q.mix(q.M('MULTIPLY', pit, .75), c, (.018, .016, .014, 1)); agg = q.ramp(q.noise(130, 2., .5), .67, .72); c = q.mix(q.M('MULTIPLY', agg, .35), c, (.36, .34, .30, 1))
    c = q.mix(q.ramp(mid, .50, .72, 0, .75), c, (.030, .027, .023, 1))
    if D.images.get('tracks.jpg'): tk = q.new('ShaderNodeTexImage', image=D.images['tracks.jpg']); mp = q.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.092,) * 3; q.L.new(q.pos, mp.inputs[0]); q.L.new(mp.outputs[0], tk.inputs[0]); c = q.mix(q.M('MULTIPLY', q.bw(tk.outputs[0]), q.ramp(mid, .3, .6, .25, .8)), c, (.016, .015, .015, 1))
    cr = q.img('FL_crack_disp', TILE['crack'], (.21, .4)); crack = q.M('MULTIPLY', q.ramp(cr, .46, .33), q.ramp(q.noise(.62, 2.), .56, .66)); jt = q.attr('joint'); dark = q.M('MAXIMUM', crack, jt); c = q.mix(q.M('MULTIPLY', dark, .92), c, (.008, .007, .006, 1))

    sx = q.new('ShaderNodeSeparateXYZ'); q.L.new(q.pos, sx.inputs[0]); ax = q.M('ABSOLUTE', sx.outputs[0]); ln = q.M('MULTIPLY', q.ramp(q.M('ABSOLUTE', q.M('SUBTRACT', ax, 4.25)), .053, .047), q.M('MULTIPLY', q.ramp(q.noise(9, 8., .72), .40, .56), q.ramp(gg, .10, .2, .4, 1))); c = q.mix(q.M('MULTIPLY', ln, .85), c, q.mix(mid, (.36, .21, .02, 1), (.20, .12, .02, 1)))
    c = q.mix(q.M('MULTIPLY', q.attr('pink'), q.ramp(mid, .3, .6, .25, .8)), c, (.060, .014, .010, 1))
    z = q.M('ADD', q.M('SUBTRACT', sx.outputs[2], LEVEL), q.M('MULTIPLY', q.M('SUBTRACT', q.M('ADD', q.M('MULTIPLY', q.noise(26, 5., .65), .7), q.M('MULTIPLY', gg, .8)), .47), .0042)); damp = q.ramp(z, .0027, .0002); soak = q.ramp(z, .0033, .0018)
    c = q.mix(q.M('MULTIPLY', soak, .85), c, q.mix(1., q.mix(1., c, c, 'MULTIPLY'), (2.3, 2.2, 2.0, 1), 'MULTIPLY'))
    tide = q.M('MULTIPLY', q.M('MULTIPLY', q.ramp(z, .0021, .0029), q.ramp(z, .0040, .0031)), q.ramp(q.noise(5.5, 6., .7), .45, .7, 0., .55)); c = q.mix(tide, c, (.30, .29, .265, 1)); mud = q.M('MULTIPLY', q.attr('mud'), q.ramp(q.noise(60, 4., .65), .36, .60, .15, 1)); c = q.mix(q.M('MULTIPLY', mud, .72), c, (.020, .018, .015, 1)); q.L.new(c, I['Base Color'])
    r = q.M('ADD', q.M('MULTIPLY', q.bw(q.img('FL_worn_rough', TILE['worn'])), .45), q.M('ADD', .36, q.M('MULTIPLY', fine, .16))); r = q.M('ADD', q.M('MULTIPLY', r, q.M('SUBTRACT', 1., q.M('MULTIPLY', damp, .50))), 0., clamp=True); q.L.new(r, I['Roughness']); q.L.new(q.M('MULTIPLY', damp, q.ramp(q.noise(17, 6., .7), .35, .65, .06, .42)), I['Coat Weight']); I['Coat Roughness'].default_value = .20; I['Coat IOR'].default_value = 1.33
    n1 = q.new('ShaderNodeNormalMap'); n1.inputs[0].default_value = 1.; q.L.new(q.img('FL_worn_nor', TILE['worn']), n1.inputs[1]); h = q.M('ADD', q.M('MULTIPLY', q.bw(q.img('FL_gar_disp', TILE['gar'], (.3, 0))), .0030), q.M('ADD', q.M('MULTIPLY', fine, .0005), q.M('MULTIPLY', dark, -.004))); bp = q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = 1.; q.L.new(h, bp.inputs['Height']); q.L.new(n1.outputs[0], bp.inputs['Normal']); q.L.new(bp.outputs[0], I['Normal']); I['Specular IOR Level'].default_value = .42; return q.m
def _water():
    q = _N('water_FLOOR'); q.N.remove(q.N['Principled BSDF']); q.L.new(_water_nodes(q), q.N['Material Output'].inputs[0]); return q.m
def _bubble(): q = _N('water_BUBBLE'); q.N.remove(q.N['Principled BSDF']); g = q.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .02; t = q.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.93, .92, .89, 1); lw = q.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; m = q.new('ShaderNodeMixShader'); q.L.new(q.ramp(lw.outputs['Facing'], .25, 1., .05, .75), m.inputs[0]); q.L.new(t.outputs[0], m.inputs[1]); q.L.new(g.outputs[0], m.inputs[2]); q.L.new(m.outputs[0], q.N['Material Output'].inputs[0]); return q.m
def _slushmat(name='雪泥_FLOOR'):
    q = _N(name); b = q.N['Principled BSDF']; I = b.inputs; g = q.noise(170, 4., .7); m = q.noise(14, 5., .6); c = q.mix(q.ramp(m, .3, .7), (.23, .25, .26, 1), (.55, .60, .63, 1)); c = q.mix(q.ramp(g, .55, .75, 0, .5), c, (.07, .065, .055, 1)); c = q.mix(q.M('MULTIPLY', q.attr('pink'), .8), c, (.34, .12, .10, 1)); q.L.new(c, I['Base Color']); q.L.new(q.ramp(g, .3, .7, .10, .55), I['Roughness']); I['IOR'].default_value = 1.31; I['Subsurface Weight'].default_value = .25; I['Subsurface Radius'].default_value = (.006, .008, .010); I['Subsurface Scale'].default_value = 1.
    n1 = q.new('ShaderNodeNormalMap'); n1.inputs[0].default_value = 1.; q.L.new(q.img('FL_snow_nor', TILE['snow']), n1.inputs[1]); bp = q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .003; q.L.new(g, bp.inputs['Height']); q.L.new(n1.outputs[0], bp.inputs['Normal']); q.L.new(bp.outputs[0], I['Normal']); sl = q.attr('sl'); al = q.ramp(q.M('ADD', sl, q.M('ADD', q.M('MULTIPLY', q.M('SUBTRACT', g, .5), 1.1), q.M('MULTIPLY', q.M('SUBTRACT', q.noise(48, 4., .6), .5), 1.0))), .30, .52); tr = q.new('ShaderNodeBsdfTransparent'); mx = q.new('ShaderNodeMixShader'); q.L.new(al, mx.inputs[0]); q.L.new(tr.outputs[0], mx.inputs[1]); q.L.new(b.outputs[0], mx.inputs[2]); q.L.new(mx.outputs[0], q.N['Material Output'].inputs[0]); q.L.new(q.mix(q.ramp(sl, .25, .95), q.mix(1., c, (.42, .43, .43, 1), 'MULTIPLY'), c), I['Base Color']); return q.m
def _skin():
    """render script"""
    q = _N('WET_SLUSH_FLOOR'); b = q.N['Principled BSDF']; I = b.inputs; w = _water_nodes(q, .8); g1 = q.noise(210, 3.); g3 = q.noise(38, 4.); dry = q.attr('dry')
    f = q.M('ADD', q.M('MULTIPLY', q.M('ADD', q.attr('slush'), q.M('ADD', q.M('MULTIPLY', q.M('SUBTRACT', q.M('ADD', q.M('MULTIPLY', g1, .6), q.M('MULTIPLY', g3, .4)), .5), 1.7), -.42)), 3.), 0., clamp=True); f = q.M('MULTIPLY', f, q.M('SUBTRACT', 1., dry)); tone = q.M('ADD', q.M('MULTIPLY', g3, 1.5), q.M('SUBTRACT', q.M('MULTIPLY', g1, 1.6), 1.05), clamp=True)
    q.L.new(q.mix(tone, (.13, .15, .165, 1), (.56, .62, .66, 1)), I['Base Color']); q.L.new(q.M('ADD', .16, q.M('MULTIPLY', g1, .4)), I['Roughness']); I['IOR'].default_value = 1.31; bp = q.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = .006; q.L.new(q.M('ADD', g1, g3), bp.inputs['Height']); q.L.new(bp.outputs[0], I['Normal'])
    cl = q.new('ShaderNodeBsdfTransparent'); cl.inputs[0].default_value = (.5, .5, .48, 1); k = q.new('ShaderNodeMixShader'); q.L.new(q.M('MULTIPLY', q.M('MAXIMUM', q.M('SUBTRACT', 1., q.ramp(q.attr('wet'), .1, .6)), q.M('MULTIPLY', dry, .55)), 1.), k.inputs[0]); q.L.new(w, k.inputs[1]); q.L.new(cl.outputs[0], k.inputs[2]); o = q.new('ShaderNodeMixShader'); q.L.new(f, o.inputs[0]); q.L.new(k.outputs[0], o.inputs[1]); q.L.new(b.outputs[0], o.inputs[2]); q.L.new(o.outputs[0], q.N['Material Output'].inputs[0]); return q.m

def _me(name, co, faces, m, smooth=True, **attrs):
    me = D.meshes.new(name); k = faces.shape[1]; me.vertices.add(len(co)); me.vertices.foreach_set('co', np.asarray(co, 'f').ravel()); me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.astype('i').ravel()); me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype='i')); me.polygons.foreach_set('use_smooth', np.full(len(faces), smooth)); me.update(calc_edges=True)
    for n, v in attrs.items(): me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, 'f').ravel())
    me.materials.append(m); o = D.objects.new(name, me); S.collection.objects.link(o); return o
def _grid(nx, ny): i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)[None]).ravel(); return np.stack([i, i + ny, i + ny + 1, i + 1], 1)
def _pink(x, y): n = _fb(x, y, 2.2, 90, 4); return _sm(sum(np.exp(-(np.hypot(x - a, y - b) / r) ** 2) for a, b, r in BLOOD) * 1.2 + (n - .5) * 2.4 - .45) * .6
def _mud(x, y, box):
    """render script"""
    m = np.zeros(len(x)); R = np.random.default_rng(int(abs(box[0] * 100 + box[1] * 10)) + 7); a, b, c, d = box; n = max(2, int((c - a) * (d - b) * .55))
    for _ in range(n):
        px, py, h = R.uniform(a, c), R.uniform(b, d), R.choice([1.57, -1.57, 1.57, .3, 2.8]) + R.normal(0, .35); left = R.uniform(.35, 1.); boot = R.random() < .6
        for k in range(R.integers(2, 6)):
            s = 1 if k % 2 else -1; qx, qy = px + math.cos(h) * .68 * k - math.sin(h) * .09 * s, py + math.sin(h) * .68 * k + math.cos(h) * .09 * s; i = np.where((np.abs(x - qx) < .2) & (np.abs(y - qy) < .2))[0]
            if not len(i): continue
            g = h + s * .1; u = (x[i] - qx) * math.cos(g) + (y[i] - qy) * math.sin(g); v = (-(x[i] - qx) * math.sin(g) + (y[i] - qy) * math.cos(g)) * s; t = u / .29 + .5; w = .052 * np.sqrt(np.clip(1 - ((t - .5) / .53) ** 4, 0, 1)) * (.76 + .30 * _sm((t - .3) / .4)); e = _sm((w - np.abs(v)) / .008) * (1 - .8 * _sm((.055 - np.abs(t - .37)) / .02) * (v < 0)); tr = .35 + .65 * (np.abs(((u + (np.abs(v) * .5 if boot else 0)) / .021) % 1 - .5) > .21); m[i] = np.maximum(m[i], e * tr * left * .82 ** k)
    return m
def _axis(a, b, fa, fb, step, far, keep, m0=None, m1=None):
    """render script"""
    m0, m1 = min(fa, m0 if m0 is not None else fa), max(fb, m1 if m1 is not None else fb); v = np.concatenate([np.arange(a, m0, far), np.arange(m0, fa, step * 2), np.arange(fa, fb, step), np.arange(fb, m1, step * 2), np.arange(m1, b, far), [b]]); k = np.array([q for q in keep if a < q < b]); v = v[np.abs(v[:, None] - k[None]).min(1) > step * .3]; return np.unique(np.concatenate([v, k]))
def _joints(o, p, a, b): return [o + p * k + s for k in range(int((a - o) / p) - 1, int((b - o) / p) + 2) for s in (-.0075, -.0045, .0045, .0075)]
def _merge(name, shapes, xs, ys, zs, sc, rot, tilt, m, smooth=False, pick=None):
    """render script"""
    n = len(xs); pick = np.zeros(n, int) if pick is None else pick; C, F, off = [], [], 0
    for k, (v, f) in enumerate(shapes):
        i = np.where(pick == k)[0]
        if not len(i): continue
        p = v[None] * sc[i][:, None, None]; ca, sa = np.cos(tilt[i, 0])[:, None], np.sin(tilt[i, 0])[:, None]; y, z = p[..., 1] * ca - p[..., 2] * sa, p[..., 1] * sa + p[..., 2] * ca; cb, sb = np.cos(tilt[i, 1])[:, None], np.sin(tilt[i, 1])[:, None]; x, z = p[..., 0] * cb + z * sb, -p[..., 0] * sb + z * cb; c, s = np.cos(rot[i])[:, None], np.sin(rot[i])[:, None]
        C.append(np.stack([x * c - y * s + xs[i][:, None], x * s + y * c + ys[i][:, None], z + zs[i][:, None]], -1).reshape(-1, 3)); F.append((f[None] + (np.arange(len(i)) * len(v))[:, None, None]).reshape(-1, f.shape[1]) + off); off += len(i) * len(v)
    return _me(name, np.concatenate(C), np.concatenate(F), m, smooth) if C else None
def _rock(R, cuts=8, flat=.7, sub=2, lo=.45, hi=.8):
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); bm.verts.ensure_lookup_table(); v = np.array([q.co for q in bm.verts]); f = np.array([[q.index for q in a.verts] for a in bm.faces]); bm.free()
    for _ in range(cuts): a = R.normal(size=3); a /= np.linalg.norm(a); d = v @ a - R.uniform(lo, hi); v = v - a[None] * np.maximum(d, 0)[:, None]
    v[:, 2] *= flat; return v, f
def floor(patches=(), wet=.40, slush=1., dirt=1., res=.005, seed=18, base=.016):
    if 'FL_worn_diff' not in D.images:
        with D.libraries.load(os.path.join(CL, 'sets', 'floor18.blend')) as (a, b): b.images = list(a.images)
    R = np.random.default_rng(seed); gx, gy = np.meshgrid(np.linspace(-5, 5, 160), np.linspace(-9, 12, 330), indexing='ij'); _st['q'] = float(np.quantile(_macro(gx, gy), wet)); CON, WAT = _concrete(), _water(); S.cycles.transparent_max_bounces = max(16, S.cycles.transparent_max_bounces)
    for o in S.objects:
        if o.name in ('地面', '排水沟和线') or o.name.startswith(('冰堆', '鱼鳞', '湿纸片')): o.hide_render = True

    P = np.array(patches, float).reshape(-1, 4); fine = (-5.2, 5.2, -9.5, 12.5) if not len(P) else (max(-5.2, P[:, 0].min() - 2.2), min(5.2, P[:, 2].max() + 2.2), P[:, 1].min() - 2.2, P[:, 3].max() + 2.8)
    if fine[3] - fine[2] > 24: base *= 1.5
    X = _axis(-15, 15, fine[0], fine[1], base, .15, [s * (d + e) for s in (-1, 1) for d, e in ((DRAIN[0], -.004), (DRAIN[0], 0), (DRAIN[1], 0), (DRAIN[1], .004))] + _joints(JOX, JX, -15, 15), -5.2, 5.2); Y = _axis(-96, 48, fine[2], fine[3], base, .30, _joints(JOY, JY, -96, 48), min(-9.5, fine[2]), max(12.5, fine[3])); x, y = [a.ravel() for a in np.meshgrid(X, Y, indexing='ij')]; z = floor_z(x, y); jt = _joint(x, y)
    for a, b, c, d in patches: inn = (x > a + .02) & (x < c - .02) & (y > b + .02) & (y < d - .02); z = np.where(inn, z - .012, z)
    f = _grid(len(X), len(Y)); fx = x[f].mean(1); f = f[~((np.abs(fx) > DRAIN[0]) & (np.abs(fx) < DRAIN[1]))]; _me('FLOOR', np.column_stack([x, y, z]), f, CON, joint=jt, pink=_pink(x, y))
    for a, b, c, d in patches:
        X = np.unique(np.concatenate([np.arange(a, c, res), [c]])); X = X[~((np.abs(X) > DRAIN[0] - .003) & (np.abs(X) < DRAIN[1] + .003))]; Y = np.arange(b, d + res / 2, res); x, y = [q.ravel() for q in np.meshgrid(X, Y, indexing='ij')]; e = _sm(np.minimum(np.minimum(x - a, c - x), np.minimum(y - b, d - y)) / .06); z = floor_z(x, y); z = z + (floor_z(x, y, True) - z) * e; f = _grid(len(X), len(Y)); fx = x[f]; f = f[(fx.max(1) - fx.min(1)) < res * 3]; _me('FLOOR_PATCH', np.column_stack([x, y, z]), f, CON, joint=_joint(x, y), pink=_pink(x, y), mud=_mud(x, y, (a, b, c, d)))

    X = np.array([-15, *np.arange(-5, -DRAIN[1], .175), -DRAIN[1], -DRAIN[0], *np.arange(-4.3, 4.4, .15), DRAIN[0], DRAIN[1], 15.]); Y = np.array([-96, *np.arange(-9, 12, .15), 48.]); x, y = [a.ravel() for a in np.meshgrid(X, Y, indexing='ij')]; f = _grid(len(X), len(Y)); fx = np.abs(x[f].mean(1)); f = f[~((fx > DRAIN[0]) & (fx < DRAIN[1]))]; o = _me('WATER_FLOOR', np.column_stack([x, y, np.full(len(x), LEVEL)]), f, WAT, pink=_pink(x, y)); o.visible_shadow = False
    _drains(patches); _loose(R, patches, slush, dirt); _hook_prints(); [_st.pop(k) for k in [k for k in _st if k != 'q']]; return CON
def _drains(patches):
    iron = mat('GRATE_iron', (.055, .045, .038), .55, metal=.7, bump=.5, bump_scale=90, wear=.2); pit = mat('GRATE_pit', (.02, .018, .015), .8, bump=.6, bump_scale=25); w = DRAIN[1] - DRAIN[0]
    for s in (-1, 1):
        c = s * (DRAIN[0] + DRAIN[1]) / 2; h = w / 2; v, F = [], []
        for y0, y1 in ((-96, 48),): v = [(c - h, y0, .0005), (c - h, y0, -.14), (c + h, y0, -.14), (c + h, y0, .0005), (c - h, y1, .0005), (c - h, y1, -.14), (c + h, y1, -.14), (c + h, y1, .0005)]; F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]
        _me('DRAIN_pit', np.array(v), np.array(F), pit, False); wt = D.materials['water_FLOOR']; _me('DRAIN_water', np.array([(c - h, -96, -.105), (c + h, -96, -.105), (c + h, 48, -.105), (c - h, 48, -.105)]), np.array([[0, 1, 2, 3]]), wt)
        B = np.array([(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)], float); Q = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); L = []
        y = np.arange(-22, 24, .032); fr_ = np.floor(y / .50); L += [((c - h + .012, q, -.030), (w - .024, .011, .0275)) for q, k in zip(y, fr_)]
        for x_ in (c - h + .002, c + h - .014): L.append(((x_, -96, -.036), (.012, 144, .034)))
        L += [((c - h + .01, q, -.034), (w - .02, .020, .032)) for q in np.arange(-22, 24, .5)]; L = np.array(L); C = (L[:, None, 0] + B[None] * L[:, None, 1]).reshape(-1, 3); o = _me('DRAIN_grate', C, (Q[None] + np.arange(len(L))[:, None, None] * 8).reshape(-1, 4), iron, False); b = o.modifiers.new('b', 'BEVEL'); b.width = .0016; b.segments = 1; b.limit_method = 'ANGLE'
def _sss(m, w=.35): I = bsdf(m).inputs; I['Subsurface Weight'].default_value = w; I['Subsurface Radius'].default_value = (.007, .010, .012); I['Subsurface Scale'].default_value = 1.
def _loose(R, patches, slush, dirt):
    def spots(n, k=1.): s = np.array(SPOTS); i = R.choice(len(s), n, p=(s[:, 3] * s[:, 2]) / (s[:, 3] * s[:, 2]).sum()); r = np.abs(R.normal(0, .55, n)) * s[i, 2] * k; a = R.uniform(0, 6.283, n); return s[i, 0] + np.cos(a) * r, s[i, 1] + np.sin(a) * r / .8
    def inpatch(n):
        if not len(patches): return np.zeros(0), np.zeros(0)
        P = np.array(patches, float); A = (P[:, 2] - P[:, 0]) * (P[:, 3] - P[:, 1]); i = R.choice(len(P), n, p=A / A.sum()); return R.uniform(P[i, 0], P[i, 2]), R.uniform(P[i, 1], P[i, 3])
    ok = lambda x: (np.abs(np.abs(x) - 4.55) > .11); area = sum((c - a) * (d - b) for a, b, c, d in patches)
    def scatter(name, x, y, size, shapes, m, sink=.35, tilt=.25, smooth=False, float_=False, var=.42):
        k = ok(x); x, y = x[k], y[k]; n = len(x); s = size * np.exp(R.normal(0, var, n)); z = floor_z(x, y); z = np.maximum(z, LEVEL - s * .5) if float_ else z; _merge(name, shapes, x, y, z + s * sink, s, R.uniform(0, 6.283, n), R.normal(0, tilt, (n, 2)), m, smooth, R.integers(0, len(shapes), n))
    rocks = [_rock(R, 13, .75, 3, .30, .62) for _ in range(6)]; sand = [_rock(R, 3, .75, 1) for _ in range(5)]; grit = mat('FL_grit', (.16, .145, .125), .85, bump=.4, bump_scale=200); ice = mat('FL_ice_water', (.80, .83, .84), .13, trans=.30, ior=1.31, bump=.35, bump_scale=60); _sss(ice)
    n = int(5000 * dirt); x, y = R.uniform(-5, 5, n), R.uniform(-9, 12, n); px, py = inpatch(int(min(16000, 900 * area) * dirt)); scatter('GRIT', np.concatenate([x, px]), np.concatenate([y, py]), .0011, sand, grit)
    tiny0 = [_rock(R, 10, .75, 2, .3, .65) for _ in range(6)]; x, y = spots(int(7000 * slush), 1.25); scatter('ICE_CRUMBS', x, y, .0042, tiny0, ice, .3, .6, float_=True); x, y = spots(60000, 1.5); q = slush_cover(x, y); k = np.where((q > .08) & (q < .75))[0][:int(16000 * slush)]; tiny = [_rock(R, 6, .8, 1, .4, .8) for _ in range(5)]; scatter('ICE_GRAINS', x[k], y[k], .0021, tiny, ice, .5, .7, float_=True); x, y = spots(int(520 * slush), 1.7); scatter('ICE_LUMPS', x, y, .0115, rocks, ice, .35, .6, float_=True)

    a = np.arange(10) * 6.2832 / 10; v = np.concatenate([[(0, 0, .16)], np.stack([np.cos(a) * .92, np.sin(a), np.zeros(10)], 1)]); f = np.array([(0, i + 1, (i + 1) % 10 + 1) for i in range(10)]); sc = mat('FL_scale', (.62, .64, .62), .12, metal=.55, coat=1.); x, y = spots(int(2600 * dirt), 1.6); px, py = inpatch(int(min(1500, 45 * area) * dirt)); scatter('SCALES', np.concatenate([x, px]), np.concatenate([y, py]), .0030, [(v, f)], sc, .12, .22, True, True)

    def sheet(w, h, cr, sd, torn=.15):
        u, v = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(-1, 1, 13), indexing='ij'); u, v = u.ravel(), v.ravel(); e = 1 + torn * (_vn(np.arctan2(v, u) * 5, np.full(len(u), sd * 1.), sd) - .5) * 2 * np.maximum(np.abs(u), np.abs(v)); zz = cr * (_fb(u, v, 1.4, sd, 3) - .5) + cr * 1.2 * np.maximum(0, u * math.cos(sd) + v * math.sin(sd) - .55) ** 2 * 3; q = _grid(13, 13); return np.stack([u * w * e, v * h * e, zz], 1), np.concatenate([q[:, :3], q[:, [0, 2, 3]]])
    paper = [sheet(.05 * k, .034 * k, .0035, i + 3, .35) for i, k in enumerate((1, .6, 1.3, .8))]; n = int(60 * dirt); x, y = R.uniform(-5, 5, n), R.uniform(-9, 12, n); px, py = inpatch(int(1.1 * area)); wp = mat('FL_paper', (.21, .19, .155), .5, coat=.35, bump=.6, bump_scale=45, wear=.2); scatter('PAPER', np.concatenate([x, px]), np.concatenate([y, py]), 1., paper, wp, .003, .02, True, True, .16)
    tape = [sheet(.09, .012, .004, 21, .05), sheet(.05, .012, .005, 22, .1), sheet(.14, .006, .006, 23, .0)]; x, y = R.uniform(-5, 5, int(34 * dirt)), R.uniform(-9, 12, int(34 * dirt)); px, py = inpatch(int(.5 * area)); scatter('TAPE', np.concatenate([x, px]), np.concatenate([y, py]), 1., tape, mat('FL_tape', (.36, .24, .11), .22, coat=.8), .003, .02, True, True, .16)
    fx, fy = (np.concatenate(v) for v in zip((R.uniform(-4.3, 4.3, 60000), R.uniform(-8.5, 11.5, 60000)), inpatch(int(9000 * area ** .5)))); e = np.abs(floor_z(fx, fy) - LEVEL + .0012) < .0004; fx, fy = fx[e], fy[e]; e = _fb(fx, fy, 1.1, 120, 3) > .60; fx, fy = fx[e][-160:], fy[e][-160:]
    if len(fx):
        n = np.clip((np.exp(R.normal(2.6, .7, len(fx)))).astype(int), 4, 70); i = np.repeat(np.arange(len(fx)), n); x = fx[i] + R.normal(0, .016, len(i)) * R.uniform(.4, 2.2, len(fx))[i]; y = fy[i] + R.normal(0, .016, len(i)); s = .0016 * np.exp(R.normal(0, .5, len(i))); k = ok(x) & (floor_z(x, y) < LEVEL + .0005); a = np.arange(8) * 6.2832 / 8; dome = np.concatenate([[(0, 0, .9)]] + [np.stack([np.cos(a) * c_, np.sin(a) * c_, np.full(8, z_)], 1) for c_, z_ in ((.62, .70), (1., 0.))]); q = [(0, j + 1, (j + 1) % 8 + 1) for j in range(8)] + [t for j in range(8) for t in ((j + 1, j + 9, (j + 1) % 8 + 9), (j + 1, (j + 1) % 8 + 9, (j + 1) % 8 + 1))]; _merge('FROTH', [(dome, np.array(q))], x[k], y[k], np.full(k.sum(), LEVEL), s[k], np.zeros(k.sum()), np.zeros((k.sum(), 2)), _bubble(), True).visible_shadow = False
    if slush > 0:
        SM = _slushmat()
        for a, b, r, k in SPOTS:
            r *= 1.45; q = .012; X, Y = np.arange(a - r, a + r, q), np.arange(b - r * 1.25, b + r * 1.25, q); x, y = [g.ravel() for g in np.meshgrid(X, Y, indexing='ij')]; m = slush_cover(x, y) * min(1., slush); z = np.minimum(floor_z(x, y), LEVEL) * 0 + floor_z(x, y) - .0012 + _sm(m * 1.3) * (.003 + .0085 * _tex('FL_snow_disp', x / TILE['snow'], y / TILE['snow']) + .004 * _fb(x, y, 14, 77, 3)); f = _grid(len(X), len(Y)); f = f[(m[f].max(1) > .04) & ok(x[f].mean(1))]
            if len(f): _me('SLUSH_SHEET', np.column_stack([x, y, z]), f, SM, pink=_pink(x, y), sl=m)
def _hook_prints():
    """render script"""
    sk = _skin(); p = sys.modules.get('prints18')
    if p is None:
        try: import prints18 as p
        except Exception: p = None
    if p:
        p._R['mat'] = sk
        if hasattr(p, 'GROUND'): p.GROUND[0] = lambda x, y: np.maximum(floor_z(x, y), LEVEL)
    for o in S.objects:
        if o.name.startswith(('SLUSH_SKIN', 'SHOE_PRINTS')): [setattr(s, 'material', sk) for s in o.material_slots]; o.visible_shadow = False

def _breath_mat():
    if D.materials.get('BREATH_water'): return D.materials['BREATH_water']
    q = _N('BREATH_water'); q.N.remove(q.N['Principled BSDF']); lw = q.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; oi = q.new('ShaderNodeObjectInfo'); sc = q.new('ShaderNodeSeparateColor'); q.L.new(oi.outputs['Color'], sc.inputs[0]); a = q.M('MULTIPLY', q.M('POWER', q.M('SUBTRACT', 1., lw.outputs['Facing']), 2.4), q.ramp(q.noise(8, 6., .6, w=.5), .36, .70)); df = q.new('ShaderNodeBsdfDiffuse'); tl = q.new('ShaderNodeBsdfTranslucent'); [setattr(n.inputs[0], 'default_value', (.88, .92, .96, 1)) for n in (df, tl)]; m = q.new('ShaderNodeMixShader'); m.inputs[0].default_value = .6; q.L.new(df.outputs[0], m.inputs[1]); q.L.new(tl.outputs[0], m.inputs[2]); tr = q.new('ShaderNodeBsdfTransparent'); o = q.new('ShaderNodeMixShader'); q.L.new(q.M('MULTIPLY', a, sc.outputs[0]), o.inputs[0]); q.L.new(tr.outputs[0], o.inputs[1]); q.L.new(m.outputs[0], o.inputs[2]); q.L.new(o.outputs[0], q.N['Material Output'].inputs[0]); return q.m
def _ball(name, m):
    if name not in D.meshes: bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1); o = bpy.context.object; me = o.data; me.name = name; me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); D.objects.remove(o)
    return D.meshes[name]
def breath(loc, dir=(.3, 0, .05), t0=0., n=1, every=2.6, k=.35, life=1.8, size=1., seed=0):
    me = _ball('BREATH', _breath_mat()); out = []; end = S.frame_end / FPS; q = random.Random(seed + int(t0 * 97) + int(loc[0] * 13))
    for j in range(n):
        t1 = t0 + j * every * q.uniform(.9, 1.12)
        for i in range(6):
            a = t1 + i * .075
            if a >= end: continue
            o = D.objects.new('BREATH', me); S.collection.objects.link(o); o.visible_shadow = False; d = V(dir) * q.uniform(.65, 1.1) + V([q.uniform(-.09, .09) for _ in range(3)]) * V(dir).length * 1.4; s0 = q.uniform(.8, 1.25) * size; sq = [q.uniform(.8, 1.3) for _ in range(3)]
            def fn(t, a=a, d=d, s0=s0, sq=sq, i=i): u = max(0., min(1., (t - a) / life)); s = (.03 + .16 * u ** .65) * s0; return dict(loc=V(loc) + d * (1 - math.exp(-1.9 * (t - a if t > a else 0))) / 1.9 * 1.6 + V((0, 0, .11 * u * u)), scale=[s * w for w in sq], rot=(u, i, u * .7), hide=not 0 < u < 1)
            bake(o, fn, max(0, a - 1 / FPS), min(end, a + life + 1 / FPS))
            for u, v in ((0, 0), (.10, 1), (.35, .62), (1, 0)): c = k * v; o.color = (c, c, c, 1); o.keyframe_insert('color', frame=fr(a + u * life))
            lin(o); out.append(o)
    return out
def drip(loc, t0, floor=0., size=.0035, ring=.16):
    m = D.materials.get('DROP_water') or mat('DROP_water', (.9, .95, .97), .01, trans=1., ior=1.33); me = _ball('DROP', m); p = V(loc); T = math.sqrt(max(.001, 2 * (p.z - floor) / 9.81)); hit = t0 + T; o = D.objects.new('DROP', me); S.collection.objects.link(o); grow = 1.1
    def fn(t):
        if t < t0: u = max(0, 1 - (t0 - t) / grow); return dict(loc=p - V((0, 0, size * u * .9)), scale=(size * u + 1e-5, size * u + 1e-5, size * (u + .35 * u ** 4) + 1e-5), hide=u <= 0)
        z = p.z - size - 4.905 * (t - t0) ** 2; return dict(loc=(p.x, p.y, z), scale=(size * .95, size * .95, size * 1.12), hide=t >= hit)
    bake(o, fn, max(0, t0 - grow), min(S.frame_end / FPS, hit + .05))
    if hit < S.frame_end / FPS:
        ripple(p.xy, hit, ring, .0022, .9, z=floor + .0012); q = random.Random(int(t0 * 1000))
        for i in range(9):
            c = D.objects.new('DROPLET', me); S.collection.objects.link(c); a = i * .698 + q.uniform(-.3, .3); v = q.uniform(.12, .34); w = q.uniform(.45, 1.); s = size * q.uniform(.12, .30); life = 2 * w / 9.81
            bake(c, lambda t: (lambda u: dict(loc=(p.x + math.cos(a) * v * u, p.y + math.sin(a) * v * u, floor + w * u - 4.905 * u * u), scale=s, hide=not 0 <= t - hit < life))(max(0, t - hit)), max(0, hit - .04), min(S.frame_end / FPS, hit + life + .05))
    return hit
