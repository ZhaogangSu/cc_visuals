
"""render script"""
import bpy, bmesh, math
import numpy as np
D = bpy.data; SL = .36
_T = np.array([(0, .006, -.030, .007), (.012, .032, -.046, .018), (.03, .058, -.060, .029), (.06, .094, -.079, .041), (.10, .131, -.099, .053), (.15, .164, -.119, .065), (.22, .190, -.139, .078), (.30, .200, -.152, .086), (.40, .205, -.160, .088), (.50, .191, -.155, .082), (.60, .163, -.138, .070), (.70, .126, -.111, .054), (.80, .087, -.079, .037), (.88, .061, -.056, .025), (.95, .052, -.048, .0155), (1.0, .056, -.052, .009)])
_s = np.linspace(0, 1, 801); _tab = [np.interp(_s, _T[:, 0], _T[:, k]) for k in (1, 2, 3)]
def _sm(a):
    k = np.hanning(61); k /= k.sum(); p = np.concatenate([2 * a[0] - a[30:0:-1], a, 2 * a[-1] - a[-2:-32:-1]]); q = np.convolve(p, k, 'valid'); u = np.clip(_s / .05, 0, 1); return a * (1 - u) + q * u
_tab = [_sm(a) for a in _tab]
EYE = (.166, .062); EYE_R = .0118 / SL
def step(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def s_op(z): return .345 - np.where(z > .02, 5.0, 5.2) * (z - .02) ** 2
def s_pre(z): return .252 - 4.6 * (z + .015) ** 2
def z_mouth(s): return -.012 - .46 * s + .6 * s * s
def _relief(s, z):
    d = s_op(z) - s; h = .0048 * step(d, -.0012, .0022) * np.exp(-np.maximum(d, 0) / .10)
    d2 = s_pre(z) - s; h = h + .0030 * step(d2, -.001, .002) * np.exp(-np.maximum(d2, 0) / .05); h = h - .0016 * np.exp(-((d + .003) / .0022) ** 2)
    e = np.hypot(s - EYE[0], z - EYE[1]) / EYE_R; h = h + .0030 * np.exp(-((e - 1.22) / .16) ** 2) - .013 * step(e, 1.12, .75)
    m = (s < .125) * step(s, .13, .10); q = z - z_mouth(s); h = h + m * (-.0085 * np.exp(-(q / .0026) ** 2) + .0034 * np.exp(-((q - .0095) / .0055) ** 2) + .0030 * np.exp(-((q + .0085) / .005) ** 2))
    mx = np.exp(-(((s - .098) / .030) ** 2 + ((z + .034 + .35 * (s - .098)) / .0095) ** 2) ** 2); h = h + .0028 * mx
    for a, b in ((.088, .062), (.105, .066)): h = h - .0060 * np.exp(-(((s - a) / .0042) ** 2 + ((z - b) / .0032) ** 2))
    cut = np.exp(-((z - np.interp(s, _s, _tab[1]) - .016) / (.0098 * np.sqrt(np.clip(1 - ((s - .50) / .125) ** 2, 1e-4, 1)))) ** 4) * (abs(s - .50) < .124); return h - .022 * cut * step(abs(s - .50), .124, .10)
def surf(s, v, side=1, relief=True, lift=0.):
    """render script"""
    s = np.asarray(s, float); v = np.asarray(v, float); t, b, w = (np.interp(s, _s, a) for a in _tab); z = b + (t - b) * (v + 1) / 2; y = w * np.maximum(0, 1 - np.abs(v) ** 2.25) ** .58
    if relief: y = y + _relief(s, z) * np.clip((1 - np.abs(v)) / .06, 0, 1)
    return np.stack([s, side * (y + lift), z], -1) * SL
def v_of(s, z): t, b = np.interp(s, _s, _tab[0]), np.interp(s, _s, _tab[1]); return np.clip((z - b) / (t - b) * 2 - 1, -1, 1)
def frame_(s, v, side):
    e = 2e-3; P = surf(s, v, side); a = surf(np.minimum(s + e, 1), v, side) - surf(np.maximum(s - e, 0), v, side); b = surf(s, np.minimum(v + .02, .999), side) - surf(s, np.maximum(v - .02, -.999), side); a /= np.linalg.norm(a, axis=-1)[..., None] + 1e-12; n = np.cross(b, a) * side; n /= np.linalg.norm(n, axis=-1)[..., None] + 1e-12
    n = np.where((n[..., 1] * side < 0)[..., None], -n, n); return P, a, n, np.cross(n, a)
def _fbm(p, seed, n=5):
    r = np.random.default_rng(seed); o = 0
    for i in range(n):
        for _ in range(3): k = r.normal(size=p.shape[-1]) * 1.9 ** i; o = o + np.sin(p @ k + r.uniform(0, 6.28)) * .62 ** i / 3
    return o
def colour(s, z, v, seed=0):
    """render script"""
    t = (np.asarray(v) + 1) / 2; C = np.array([(.80, .76, .70), (.74, .56, .47), (.50, .14, .075), (.27, .026, .014), (.105, .009, .007), (.030, .005, .005)]); K = [0, .20, .42, .64, .84, 1.]; t2 = np.clip(t + .05 * _fbm(np.stack([s * 14, z * 22], -1), seed), 0, 1); c = np.stack([np.interp(t2, K, C[:, i]) for i in range(3)], -1)
    head = step(s, .34, .10)[..., None]; c = c * (1 - .28 * head) + np.array((.30, .030, .020)) * .28 * head; pl = (step(s, .10, .19) * step(z, .06, -.02) * step(z, -.15, -.06) * (s < s_op(z)))[..., None]; c = c * (1 - .55 * pl) + np.array((.62, .30, .23)) * .55 * pl; mo = np.clip(_fbm(np.stack([s * 95, z * 130], -1), seed + 7), 0, 1)[..., None] * head; c = c * (1 - .55 * mo) + np.array((.14, .010, .010)) * .55 * mo; sp_ = np.clip(_fbm(np.stack([s * 160, z * 150], -1), seed + 8) - .25, 0, 1)[..., None] * head; c = c + sp_ * np.array((.30, .16, .12)) * .8; b = np.exp(-(((s - s_op(z) - .004) / .008) ** 2))[..., None] * .55; c = c * (1 - b) + np.array((.16, .010, .012)) * b
    return np.clip(c * (1 + .13 * _fbm(np.stack([s * 60, z * 80], -1), seed + 3)[..., None]), .004, .95)
def _mesh(name, co, faces, m, root, coll, col=None, uv=None, smooth=True):
    co = np.asarray(co, np.float32); faces = np.asarray(faces, np.int32); k = faces.shape[1]; me = D.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.ravel()); me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', [smooth] * len(faces))
    if col is not None: a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1))], 1).astype(np.float32).ravel())
    if uv is not None: u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', np.asarray(uv, np.float32)[faces.ravel()].ravel())
    me.materials.append(m); o = D.objects.new(name, me); coll.objects.link(o); o.parent = root; return o
def grid(a, b, wrap=False):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if wrap else b - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % b; return np.stack([i * b + j, (i + 1) * b + j, (i + 1) * b + k, i * b + k], 1)

def _m(name):
    m = D.materials.get(name)
    if m: return m, None, None, None
    m = D.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; return m, n, b, n.links.new
def _n(n, kind, **k):
    x = n.nodes.new('ShaderNode' + kind)
    for a, v in k.items():
        if a[0] == '_': setattr(x, a[1:], v)
        else: x.inputs[a.replace('__', ' ')].default_value = v
    return x
def _ma(n, op, a, b=0.):
    x = n.nodes.new('ShaderNodeMath'); x.operation = op
    for i, q in enumerate((a, b)):
        if isinstance(q, (int, float)): x.inputs[i].default_value = q
        else: n.links.new(q, x.inputs[i])
    return x.outputs[0]
def _mr(n, src, a, b, c, d): x = n.nodes.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'; [setattr(x.inputs[i + 1], 'default_value', q) for i, q in enumerate((a, b, c, d))]; n.links.new(src, x.inputs[0]); return x.outputs[0]
def m_skin():
    m, n, b, L = _m('SNAPPER_SKIN')
    if not n: return m
    at = _n(n, 'Attribute', _attribute_name='Col'); L(at.outputs['Color'], b.inputs['Base Color']); tc = _n(n, 'TexCoord'); no = _n(n, 'TexNoise', Scale=900, Detail=4); L(tc.outputs['Object'], no.inputs['Vector']); vo = _n(n, 'TexVoronoi', Scale=640); L(tc.outputs['Object'], vo.inputs['Vector']); big = _n(n, 'TexNoise', Scale=60, Detail=5); L(tc.outputs['Object'], big.inputs['Vector'])
    h = _ma(n, 'ADD', _ma(n, 'MULTIPLY', no.outputs[0], .35), _ma(n, 'ADD', _ma(n, 'MULTIPLY', _mr(n, vo.outputs['Distance'], .0, .35, 0, 1), .30), _ma(n, 'MULTIPLY', big.outputs[0], 1.4))); bp = _n(n, 'Bump', Strength=.8, Distance=.0009); L(h, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); L(_mr(n, big.outputs[0], .35, .65, .22, .5), b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = .6; L(_mr(n, no.outputs[0], .32, .66, .12, .40), b.inputs['Coat Roughness']); b.inputs['Coat IOR'].default_value = 1.36; L(_mr(n, big.outputs[0], .40, .72, .10, .55), b.inputs['Metallic']); b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (1, .25, .15); b.inputs['Subsurface Scale'].default_value = .004; return m
def m_scale():
    """render script"""
    m, n, b, L = _m('SNAPPER_SCALE')
    if not n: return m
    at = _n(n, 'Attribute', _attribute_name='Col'); ge = _n(n, 'NewGeometry'); rnd = ge.outputs['Random Per Island']; uv = _n(n, 'UVMap', _uv_map='UV'); sp = _n(n, 'SeparateXYZ'); L(uv.outputs[0], sp.inputs[0]); a, c = sp.outputs[0], sp.outputs[1]
    q = _ma(n, 'SQRT', _ma(n, 'ADD', _ma(n, 'POWER', _ma(n, 'ABSOLUTE', _ma(n, 'SUBTRACT', a, .30)), 2.), _ma(n, 'POWER', _ma(n, 'ABSOLUTE', _ma(n, 'MULTIPLY', c, .52)), 2.)))
    rings = _ma(n, 'SINE', _ma(n, 'MULTIPLY', q, 125.)); rad_ = _ma(n, 'SINE', _ma(n, 'MULTIPLY', _ma(n, 'ARCTAN2', c, _ma(n, 'SUBTRACT', a, .1)), 34.)); bp = _n(n, 'Bump', Strength=.45, Distance=.00007); L(_ma(n, 'ADD', rings, _ma(n, 'MULTIPLY', rad_, .5)), bp.inputs['Height']); tc = _n(n, 'TexCoord'); no = _n(n, 'TexNoise', Scale=240, Detail=4); L(tc.outputs['Object'], no.inputs['Vector']); b2 = _n(n, 'Bump', Strength=.35, Distance=.0006); L(no.outputs[0], b2.inputs['Height']); L(bp.outputs[0], b2.inputs['Normal']); L(b2.outputs[0], b.inputs['Normal'])
    hs = _n(n, 'HueSaturation'); L(at.outputs['Color'], hs.inputs['Color']); L(_ma(n, 'ADD', _ma(n, 'MULTIPLY', rnd, .010), .495), hs.inputs['Hue']); L(_ma(n, 'ADD', _ma(n, 'MULTIPLY', _ma(n, 'FRACT', _ma(n, 'MULTIPLY', rnd, 7.31)), .30), .82), hs.inputs['Value']); sil = _n(n, 'Mix', _data_type='RGBA'); sil.inputs[7].default_value = (.70, .46, .36, 1); L(hs.outputs[0], sil.inputs[6]); L(_ma(n, 'MULTIPLY', _mr(n, q, .12, .50, .24, 0), _mr(n, _ma(n, 'FRACT', _ma(n, 'MULTIPLY', rnd, 13.7)), .2, 1., .25, 1.)), sil.inputs[0])
    edge = _n(n, 'Mix', _data_type='RGBA', _blend_type='MULTIPLY'); L(sil.outputs[2], edge.inputs[6]); edge.inputs[7].default_value = (.42, .24, .22, 1); L(_mr(n, a, .84, 1., 0, .65), edge.inputs[0]); g0 = _n(n, 'TexNoise', Scale=750, Detail=2); L(_n(n, 'TexCoord').outputs['Object'], g0.inputs['Vector']); rim = _ma(n, 'MULTIPLY', _ma(n, 'MULTIPLY', _mr(n, a, .70, .84, 0, 1), _mr(n, a, .93, 1., 1, 0)), _mr(n, g0.outputs[0], .52, .62, 0, 1))
    gl = _n(n, 'Mix', _data_type='RGBA'); gl.inputs[7].default_value = (.96, .88, .80, 1); L(edge.outputs[2], gl.inputs[6]); L(_ma(n, 'MULTIPLY', rim, .8), gl.inputs[0]); L(gl.outputs[2], b.inputs['Base Color']); L(_ma(n, 'ADD', .36, _ma(n, 'MULTIPLY', rim, .6)), b.inputs['Metallic'])
    L(_ma(n, 'SUBTRACT', _ma(n, 'ADD', .27, _ma(n, 'MULTIPLY', _ma(n, 'FRACT', _ma(n, 'MULTIPLY', rnd, 5.17)), .15)), _ma(n, 'MULTIPLY', rim, .12)), b.inputs['Roughness'])
    b.inputs['Coat IOR'].default_value = 1.36
    s1 = _n(n, 'TexNoise', Scale=42, Detail=4, Distortion=.9); L(tc.outputs['Object'], s1.inputs['Vector']); s2 = _n(n, 'TexNoise', Scale=170, Detail=3, Distortion=.6); L(tc.outputs['Object'], s2.inputs['Vector']); L(_mr(n, s1.outputs[0], .38, .62, .10, .75), b.inputs['Coat Weight']); L(_ma(n, 'ADD', _mr(n, s1.outputs[0], .40, .64, .26, .10), _mr(n, s2.outputs[0], .35, .65, 0, .14)), b.inputs['Coat Roughness'])
    b3 = _n(n, 'Bump', Strength=.7, Distance=.0011); L(s2.outputs[0], b3.inputs['Height']); L(bp.outputs[0], b3.inputs['Normal']); L(b3.outputs[0], b.inputs['Coat Normal'])
    return m
def m_membrane():
    m, n, b, L = _m('SNAPPER_FIN')
    if not n: return m
    out = next(x for x in n.nodes if x.type == 'OUTPUT_MATERIAL'); tc = _n(n, 'TexCoord'); no = _n(n, 'TexNoise', Scale=130, Detail=6); L(tc.outputs['Object'], no.inputs['Vector']); cr = _n(n, 'ValToRGB'); e = cr.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .3, (.22, .018, .012, 1), .75, (.62, .13, .07, 1); L(no.outputs[0], cr.inputs[0]); L(cr.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .3; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .08
    bp = _n(n, 'Bump', Strength=.5, Distance=.0006); L(no.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); tl = _n(n, 'BsdfTranslucent'); L(cr.outputs[0], tl.inputs[0]); tr = _n(n, 'BsdfTransparent'); tr.inputs[0].default_value = (1, .72, .62, 1); m1 = _n(n, 'MixShader'); m1.inputs[0].default_value = .45; L(b.outputs[0], m1.inputs[1]); L(tl.outputs[0], m1.inputs[2]); m2 = _n(n, 'MixShader'); L(_mr(n, no.outputs[0], .35, .7, .42, .12), m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(tr.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs[0]); return m
def m_ray():
    m, n, b, L = _m('SNAPPER_RAY')
    if n: b.inputs['Base Color'].default_value = (.46, .13, .08, 1); b.inputs['Roughness'].default_value = .28; b.inputs['Coat Weight'].default_value = .7; b.inputs['Subsurface Weight'].default_value = .5; b.inputs['Subsurface Radius'].default_value = (1, .4, .25); b.inputs['Subsurface Scale'].default_value = .003
    return m
def m_eye():
    m, n, b, L = _m('SNAPPER_EYE')
    if not n: return m
    uv = _n(n, 'UVMap', _uv_map='UV'); sp = _n(n, 'SeparateXYZ'); L(uv.outputs[0], sp.inputs[0]); x, y = sp.outputs[0], sp.outputs[1]; r = _ma(n, 'SQRT', _ma(n, 'ADD', _ma(n, 'MULTIPLY', x, x), _ma(n, 'MULTIPLY', y, y))); xp = _ma(n, 'ADD', x, _ma(n, 'MULTIPLY', _ma(n, 'MINIMUM', x, 0.), -.16)); rp = _ma(n, 'SQRT', _ma(n, 'ADD', _ma(n, 'MULTIPLY', xp, xp), _ma(n, 'MULTIPLY', y, y))); an = _ma(n, 'ARCTAN2', y, x); cb = _n(n, 'CombineXYZ'); L(_ma(n, 'MULTIPLY', an, 5.), cb.inputs[0]); L(_ma(n, 'MULTIPLY', r, 1.6), cb.inputs[1]); no = _n(n, 'TexNoise', Scale=2.2, Detail=8, Roughness=.7); L(cb.outputs[0], no.inputs['Vector'])

    nv = _n(n, 'CombineXYZ'); rs = _ma(n, 'MAXIMUM', r, .02); L(_ma(n, 'DIVIDE', x, rs), nv.inputs[0]); L(_ma(n, 'DIVIDE', y, rs), nv.inputs[1]); L(_ma(n, 'MULTIPLY', r, .55), nv.inputs[2])
    def rad(sc, det): q = _n(n, 'TexNoise', Scale=sc, Detail=det, Roughness=.65); L(nv.outputs[0], q.inputs['Vector']); return q.outputs[0]
    fib, fat, lob = rad(17., 6), rad(5., 3), rad(1.7, 3); wob = _ma(n, 'ADD', _ma(n, 'MULTIPLY', _ma(n, 'SUBTRACT', lob, .5), .34), _ma(n, 'MULTIPLY', _ma(n, 'SUBTRACT', fib, .5), .16)); r2 = _ma(n, 'ADD', rp, _ma(n, 'MULTIPLY', wob, _mr(n, rp, .47, .60, 0., 1.)))
    cr = _n(n, 'ValToRGB'); e = cr.color_ramp; E = e.elements; E[0].position, E[0].color = .43, (.0012, .0014, .0020, 1); E[1].position, E[1].color = 1., (.025, .006, .005, 1)
    for p, c in ((.475, (.05, .018, .006, 1)), (.495, (.62, .40, .15, 1)), (.545, (.46, .19, .055, 1)), (.64, (.27, .035, .014, 1)), (.82, (.15, .012, .008, 1)), (.93, (.04, .006, .005, 1))): k = E.new(p); k.color = c
    L(r2, cr.inputs[0]); hs = _n(n, 'HueSaturation', Saturation=.55); L(cr.outputs[0], hs.inputs['Color']); L(_ma(n, 'ADD', _mr(n, fib, .36, .64, .25, 1.35), _mr(n, fat, .55, .75, 0, .5)), hs.inputs['Value']); sn = _n(n, 'TexNoise', Scale=2.6, Detail=5, Distortion=1.2); L(uv.outputs[0], sn.inputs['Vector']); vn = _n(n, 'TexNoise', Scale=4.5, Detail=3, Distortion=2.5); L(uv.outputs[0], vn.inputs['Vector']); on = _mr(n, rp, .50, .60, 0, 1)
    sp1 = _n(n, 'Mix', _data_type='RGBA'); sp1.inputs[7].default_value = (.022, .008, .007, 1); L(hs.outputs[0], sp1.inputs[6]); L(_ma(n, 'MULTIPLY', on, _mr(n, sn.outputs[0], .54, .70, 0, .8)), sp1.inputs[0]); sp2 = _n(n, 'Mix', _data_type='RGBA'); sp2.inputs[7].default_value = (.17, .006, .006, 1); L(sp1.outputs[2], sp2.inputs[6]); L(_ma(n, 'MULTIPLY', on, _mr(n, _ma(n, 'ABSOLUTE', _ma(n, 'SUBTRACT', vn.outputs[0], .5)), 0, .022, .75, 0)), sp2.inputs[0]); L(sp2.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .38; L(_mr(n, rp, .47, .52, 0, .45), b.inputs['Metallic']); L(_mr(n, rp, .45, .52, 0, .5), b.inputs['Specular IOR Level'])
    bp = _n(n, 'Bump', Strength=.5, Distance=.0003); L(fib, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
def m_cornea():
    m, n, b, L = _m('SNAPPER_CORNEA_GLASS')
    if n: b.inputs['Base Color'].default_value = (.97, .97, .95, 1); b.inputs['Transmission Weight'].default_value = .985; b.inputs['IOR'].default_value = 1.36; b.inputs['Roughness'].default_value = .012; tc = _n(n, 'TexCoord'); no = _n(n, 'TexNoise', Scale=210, Detail=2); L(tc.outputs['Object'], no.inputs['Vector']); bp = _n(n, 'Bump', Strength=.35, Distance=.0004); L(no.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def m_lid():
    m, n, b, L = _m('SNAPPER_LID')
    if not n: return m
    out = next(x for x in n.nodes if x.type == 'OUTPUT_MATERIAL'); b.inputs['Base Color'].default_value = (.17, .050, .036, 1); b.inputs['Roughness'].default_value = .3; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .03; b.inputs['Subsurface Weight'].default_value = .6; b.inputs['Subsurface Scale'].default_value = .002
    gl = _n(n, 'BsdfGlossy', Roughness=.04); tr = _n(n, 'BsdfTransparent'); tr.inputs[0].default_value = (.95, .88, .84, 1); fr = _n(n, 'Fresnel', IOR=1.38); tc = _n(n, 'TexCoord'); no = _n(n, 'TexNoise', Scale=260, Detail=3); L(tc.outputs['Object'], no.inputs['Vector']); bp = _n(n, 'Bump', Strength=.5, Distance=.0004); L(no.outputs[0], bp.inputs['Height']); L(bp.outputs[0], gl.inputs['Normal']); L(bp.outputs[0], fr.inputs['Normal'])
    a = _n(n, 'MixShader'); u_ = _n(n, 'UVMap', _uv_map='UV'); su = _n(n, 'SeparateXYZ'); L(u_.outputs[0], su.inputs[0]); L(_mr(n, su.outputs[0], .30, .95, .92, .05), a.inputs[0]); L(tr.outputs[0], a.inputs[1]); L(b.outputs[0], a.inputs[2]); c = _n(n, 'MixShader'); L(fr.outputs[0], c.inputs[0]); L(a.outputs[0], c.inputs[1]); L(gl.outputs[0], c.inputs[2]); L(c.outputs[0], out.inputs[0]); return m

def _tubes(paths, r0, r1, seg=6):
    """render script"""
    P = np.asarray(paths); n, k, _ = P.shape; T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2)[..., None] + 1e-12; up = np.array((0, 1., 0)); A = np.cross(T, up); A /= np.linalg.norm(A, axis=2)[..., None] + 1e-9; B = np.cross(T, A); th = np.arange(seg) * 2 * np.pi / seg; t = np.linspace(0, 1, k)[None, :, None, None]; R = (np.asarray(r0).reshape(-1, 1, 1, 1) * (1 - t) + np.asarray(r1).reshape(-1, 1, 1, 1) * t)
    V_ = P[:, :, None] + R * (np.cos(th)[None, None, :, None] * A[:, :, None] + np.sin(th)[None, None, :, None] * B[:, :, None]); f = grid(k, seg, True); return V_.reshape(-1, 3), np.concatenate([f + i * k * seg for i in range(n)])
def fin(name, path, n_sp, n_soft, parts, wave=.0012, sub=6, K=18, scallop=.26, seed=0, r=.0009):
    """render script"""
    N = n_sp + n_soft; rg = np.random.default_rng(seed); js = np.linspace(0, N - 1, (N - 1) * sub + 1); a = np.linspace(0, 1, K); fr_ = js % 1; cut = np.where(js < n_sp - .5, 1 - scallop * np.sin(np.pi * fr_) ** .8, 1 - .05 * np.sin(np.pi * fr_)) * (1 - .035 * rg.random(len(js)) * (js >= n_sp)); G = np.array([path(j, a * c) for j, c in zip(js, cut)]); G[..., 1] += (wave * np.sin(np.pi * 2 * js + 1)[:, None] * a[None] + wave * 1.4 * np.sin(js * 1.7 + seed)[:, None] * a[None] ** 2); parts['mem'].append((G.reshape(-1, 3), grid(len(js), K)))
    def off(j, y): p = path(j, a); p = p.copy(); p[:, 1] += y + wave * np.sin(np.pi * 2 * j + 1) * a + wave * 1.4 * np.sin(j * 1.7 + seed) * a ** 2; return p
    if n_sp: parts['ray'].append(_tubes([off(j, 0) for j in range(n_sp)], [r * 1.25] * n_sp, [.00012] * n_sp, 8))
    if n_soft:
        L_ = []; w = np.clip((a - .35) / .65, 0, 1)
        for j in range(n_sp, N):
            for d in (-.30, -.10, .10, .30): q = np.array([path(min(max(j + d * x, 0), N - 1), np.array([y]))[0] for x, y in zip(w, a)]); q[:, 1] += wave * np.sin(np.pi * 2 * j + 1) * a + wave * 1.4 * np.sin(j * 1.7 + seed) * a ** 2; L_.append(q)
        parts['ray'].append(_tubes(L_, [r * .62] * len(L_), [.00016] * len(L_), 5))
def snapper(name='SNAPPER', side=1, bend=.10, tail_up=.10, seed=0, coll=None, dorsal=.62):
    coll = coll or bpy.context.scene.collection; root = D.objects.new(name, None); coll.objects.link(root); rg = np.random.default_rng(seed)
    def pose(P):
        P = np.array(P, float); q = P[:, 0] / SL - .42; P[:, 2] += SL * bend * q * q * np.where(q > 0, 1, .4); P[:, 1] += side * SL * tail_up * np.where(q > .1, (q - .1) ** 2 * 1.6, 0); return P
    put = lambda nm, co, f, m, **k: _mesh(name + '_' + nm, pose(co), f, m, root, coll, **k)

    a, b = 420, 150; u = np.concatenate([np.linspace(0, .36, 300) ** 1.0, np.linspace(.36, 1, 121)[1:]]); v = np.sin(np.linspace(-1, 1, b) * np.pi / 2); s_, v_ = np.meshgrid(u, v, indexing='ij'); s_, v_ = s_.ravel(), v_.ravel(); P = surf(s_, v_, side); z = P[:, 2] / SL; c = colour(s_, z, v_, seed); dm = np.exp(-((z - z_mouth(s_)) / .003) ** 2) * (s_ < .118); c = c * (1 - .88 * dm[:, None]); e = np.hypot(s_ - EYE[0], z - EYE[1]) / EYE_R; c = c * (1 - .7 * np.exp(-((e - 1.02) / .13) ** 2))[:, None]
    cb = np.interp(s_, _s, _tab[1]); cu = np.exp(-((z - cb - .016) / (.0092 * np.sqrt(np.clip(1 - ((s_ - .50) / .125) ** 2, 1e-4, 1)))) ** 4) * (abs(s_ - .5) < .124); lip = np.exp(-((np.abs(z - cb - .016) - .0112) / .0028) ** 2) * (abs(s_ - .5) < .12); c = c * (1 - lip[:, None] * .6) + np.array((.78, .62, .56)) * lip[:, None] * .6; c = c * (1 - cu[:, None]) + np.array((.075, .004, .006)) * cu[:, None]; f = grid(a, b); o = put('SKIN', P, f if side < 0 else f[:, ::-1], m_skin(), col=c); root['body'] = o.name
    P2 = surf(s_[::1], v_, -side, relief=False); put('UNDER', P2[:], f, m_skin(), col=c)

    def lay(rows, ds, keep, sz, hh, seed2):
        S, V_, H = [], [], []
        for r, v0 in enumerate(rows):
            s = np.arange(.05, 1.004, ds) + (ds / 2 if r % 2 else 0); s = s + rg.normal(size=len(s)) * ds * .035; vv = np.full(len(s), v0) + rg.normal(size=len(s)) * .004; z = np.interp(s, _s, _tab[1]) + (np.interp(s, _s, _tab[0]) - np.interp(s, _s, _tab[1])) * (vv + 1) / 2; k = keep(s, z, vv) & (rg.random(len(s)) > .012) & (s < 1.004); S.append(s[k]); V_.append(vv[k]); H.append(np.full(k.sum(), hh[r]))
        s, vv, H = (np.concatenate(x) for x in (S, V_, H)); s = np.minimum(s, .999); P, t, n, b_ = frame_(s, vv, side); dep = (np.interp(s, _s, _tab[0]) - np.interp(s, _s, _tab[1])) / .365; z = P[:, 2] / SL
        A_, B_ = 7, 7; aa, bb = np.meshgrid(np.linspace(0, 1, A_), np.linspace(-1, 1, B_), indexing='ij'); aa, bb = aa.ravel(), bb.ravel(); wd = np.where(aa < .45, .80 + .2 * (aa / .45), np.sqrt(np.clip(1 - ((aa - .45) / .56) ** 2, 0, 1)) ** .85); Ls = ds * SL * 2.0 * sz * (1 + rg.normal(size=len(s)) * .05) * np.clip(dep, .62, 1); Hs = H * SL * np.clip(dep, .3, 1) * 2.1 * (1 + rg.normal(size=len(s)) * .05); tilt = .066 + rg.normal(size=len(s)) * .011 + (rg.random(len(s)) < .012) * .12; roll = rg.normal(size=len(s)) * .012
        x = (aa[None] - .55) * Ls[:, None]; y = bb[None] * wd[None] * Hs[:, None] / 2; h = .00012 + aa[None] * Ls[:, None] * tilt[:, None] - (y ** 2) * 6. + y * roll[:, None] - .10 * (np.maximum(aa - .6, 0)[None] ** 2) * Ls[:, None]
        Q = P[:, None] + t[:, None] * x[..., None] + b_[:, None] * y[..., None] + n[:, None] * h[..., None]; f = grid(A_, B_); F = (f[None] + (np.arange(len(s)) * A_ * B_)[:, None, None]).reshape(-1, 4); c = colour(s, z, vv, seed); tz = np.repeat(c, A_ * B_, 0); return Q.reshape(-1, 3), F, tz, np.tile(np.stack([aa, bb], 1), (len(s), 1))
    ph = np.linspace(-1, 1, 400); arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ph) * .1825, np.diff(.088 * np.maximum(0, 1 - np.abs(ph) ** 2.25) ** .58)))]); nr = 27; ar = np.linspace(.012, .988, nr) * arc[-1]; rows = np.interp(ar, arc, ph); hh = np.full(nr, arc[-1] / nr)
    belly = lambda s, z: (np.abs(z - np.interp(s, _s, _tab[1]) - .016) > .0125) | (abs(s - .5) > .124); body = lay(rows, 1 / 60., lambda s, z, v: (s > s_op(z) + .001) & belly(s, z), 1., hh, 1)
    nr2 = 44; rows2 = np.interp(np.linspace(.06, .94, nr2) * arc[-1], arc, ph); gate = lambda s, z, v: (s < s_op(z) - .012) & (np.hypot(s - EYE[0], z - EYE[1]) > EYE_R * 1.75) & (((s > s_pre(z) + .008) & (z < .10)) | ((s > .155) & (s < s_pre(z) - .016) & (z < .035) & (z > -.085)) | ((s > .20) & (z > .085))); cheek = lay(rows2, 1 / 92., gate, 1., np.full(nr2, arc[-1] / nr2), 2)
    for nm, (co, f, c, uv) in (('SCALES', body), ('CHEEK', cheek)): put(nm, co, f, m_scale(), col=c, uv=uv)

    ls = np.arange(.36, .985, 1 / 60.); lz = np.interp(ls, _s, _tab[0]) * (.56 - .40 * step(ls, .45, .95)); lv = v_of(ls, lz); P, t, n, b_ = frame_(ls, lv, side); tb = [np.array([p + tt * (k - .5) * .0046 + nn * (.0004 + .0003 * math.sin(k * 3.1)) for k in np.linspace(0, 1, 6)]) for p, tt, nn in zip(P, t, n)]; co, f = _tubes(tb, [.00042] * len(tb), [.00026] * len(tb), 6); put('LATERAL', co, f, m_scale(), col=np.tile((.34, .09, .055), (len(co), 1)), uv=np.zeros((len(co), 2)))

    parts = dict(mem=[], ray=[]); top = lambda s: np.interp(s, _s, _tab[0]); bot = lambda s: np.interp(s, _s, _tab[1])
    nd = 24; hd = np.array([.052, .088, .112, .118, .114, .108, .102, .096, .091, .088, .094, .098, .101, .103, .104, .104, .103, .101, .098, .093, .086, .077, .066, .052]); bs = np.concatenate([np.linspace(.315, .60, 10), np.linspace(.622, .86, 14)])
    def dorsal_(j, a): s0 = np.interp(j, range(nd), bs); h = np.interp(j, range(nd), hd); lean = np.interp(j, [0, 9, 10, 23], [.75, .95, .85, 1.15]) * (1.25 - .45 * dorsal); x = s0 + h * a * math.sin(lean) + .015 * a * a; return np.stack([x, side * (-.004 - .10 * h * a - .9 * h * h * a * a), np.full_like(a, top(s0) - .004) + h * a * math.cos(lean)], 1) * SL
    fin('DORSAL', dorsal_, 10, 14, parts, seed=seed + 1)
    na = 11; ha = np.array([.030, .062, .068, .105, .118, .112, .102, .092, .082, .072, .060]); ba = np.linspace(.665, .815, na)
    def anal(j, a): s0 = np.interp(j, range(na), ba); h = np.interp(j, range(na), ha); lean = .85; return np.stack([s0 + h * a * math.sin(lean), side * (-.003 - .12 * h * a), np.full_like(a, bot(s0) + .004) - h * a * math.cos(lean)], 1) * SL
    fin('ANAL', anal, 3, 8, parts, seed=seed + 2)
    nt = 17
    def tail(j, a): q = j / (nt - 1) * 2 - 1; ang = q * .62; L_ = .185 + .075 * abs(q) ** 1.5; z0 = -.050 + .104 * (q + 1) / 2; return np.stack([.985 + L_ * a * math.cos(ang), side * (.02 * np.sin(a * 2.4 + q) * a - .015 * a), z0 + L_ * a * math.sin(ang)], 1) * SL
    fin('TAIL', tail, 0, nt, parts, seed=seed + 3, sub=5, r=.0010)
    def pect(j, a): q = j / 13; L_ = .285 * (1 - .74 * q ** .85); ang = -.10 - .62 * q; s = .352 + .004 * q + L_ * a * math.cos(ang); z = -.028 - .036 * q + L_ * a * math.sin(ang); p = surf(s, v_of(s, z), side, relief=False) / SL; return np.stack([s, p[:, 1] + side * (.0065 + .030 * a - .012 * a * a + .010 * np.sin(q * 5) * a), z], 1) * SL
    fin('PECT', pect, 0, 14, parts, wave=.0007, seed=seed + 4, r=.0007)
    def pelv(j, a): q = j / 5; L_ = .19 * (1 - .45 * q); ang = -.42 - .28 * q; s0 = .375 + .03 * q; return np.stack([s0 + L_ * a * math.cos(ang), side * (.012 - .02 * a), bot(s0) + .010 + L_ * a * math.sin(ang)], 1) * SL
    fin('PELV', pelv, 1, 5, parts, seed=seed + 5)
    for k, m in (('mem', m_membrane()), ('ray', m_ray())):
        o_ = 0; co, fs = [], []
        for c_, f_ in parts[k]: co.append(c_); fs.append(np.asarray(f_) + o_); o_ += len(c_)
        put('FIN_' + k, np.concatenate(co), np.concatenate(fs), m)

    es, ez = EYE; cen, t, n, b_ = frame_(np.array([es]), v_of(np.array([es]), np.array([ez])), side); w = np.interp(es, _s, _tab[2]); y0 = float(surf(np.array([es]), v_of(np.array([es]), np.array([ez])), side, relief=False)[0, 1]); nn = np.array((-.10, side, .22)); nn /= np.linalg.norm(nn); tx = np.array((1, 0, 0)) - nn * nn[0]; tx /= np.linalg.norm(tx); bz = np.cross(nn, tx) * side; c0 = np.array((es * SL, y0, ez * SL)); Re = EYE_R * SL; c0 = c0 - nn * .0033
    qr, th = np.meshgrid(np.linspace(0, 1, 26), np.arange(64) * 2 * np.pi / 64, indexing='ij'); qr, th = qr.ravel(), th.ravel(); X, Y = qr * np.cos(th), qr * np.sin(th); disc = lambda h, k: c0 + (tx[None] * X[:, None] + bz[None] * Y[:, None]) * Re * k + nn[None] * h[:, None]
    f = grid(26, 64, True); put('EYE', disc(.0008 - .0022 * (1 - qr ** 2) * (qr > .0) * .5, 1.06), f, m_eye(), uv=np.stack([X * 1.06, Y * 1.06], 1)); put('CORNEA', disc(.0002 + .0041 * np.sqrt(np.clip(1 - (qr * .97) ** 2, 0, 1)), 1.04), f, m_cornea())

    q2, t2 = np.meshgrid(np.linspace(0, 1, 18), np.arange(160) * 2 * np.pi / 160, indexing='ij'); q2, t2 = q2.ravel(), t2.ravel(); wd = .36 + .05 * np.cos(t2 - 2.7) + .018 * np.sin(3 * t2 + seed) + .010 * np.sin(7 * t2); rr = 1.27 - wd * q2; X, Y = rr * np.cos(t2), rr * np.sin(t2)
    hs_ = (.0030 * np.exp(-((rr - 1.22) / .16) ** 2) - .013 * step(rr, 1.12, .75)) * SL + .0033; hc_ = .0002 + .0041 * np.sqrt(np.clip(1 - (np.minimum(rr / 1.04, 1) * .97) ** 2, 0, 1)); hh_ = np.logaddexp(hs_ * 4000, hc_ * 4000) / 4000 - .00012 + .0006 * np.sin(np.pi * q2) ** .7 - .0004 * (q2 < .03)
    put('LID', disc(hh_, 1.), grid(18, 160, True), m_lid(), uv=np.stack([q2, t2], 1))
    for q in root.children:
        if q.name.split('_')[-1].startswith(('CORNEA', 'LID')): q.visible_shadow = False
    root['parts'] = [o.name for o in root.children]; return root
