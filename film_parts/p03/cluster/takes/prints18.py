"""render script"""
from common18 import *
import numpy as np
FILM, THICK = .0036, .0055
GROUND = [lambda x, y: 0. * x]
_sm = lambda x: np.clip(x, 0, 1)**2 * (3 - 2 * np.clip(x, 0, 1))
_R = dict(steps=[], sheets=[], mat=None, ring=None, sid=0)

def _vn(x, y, seed):
    i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    def h(a, b): q = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453; return q - np.floor(q)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
def _cover(x, y, amount):
    """render script"""
    x0, y0 = x, y; x, y = x + .16 * (_vn(x * 5, y * 5, 11) - .5), y + .16 * (_vn(x * 5, y * 5, 12) - .5); n = .34 * _vn(x * 2.1, y * 2.1, 1) + .26 * _vn(x * 5.3, y * 5.3, 2) + .22 * _vn(x * 13, y * 13, 3) + .18 * _vn(x * 31, y * 31, 6); c = _sm((n - (1.02 - 1.0 * amount)) / .26 + .5)
    for a, b, r in POOLS: c = c * _sm((np.hypot(x - a, y - b) / r - .62 - .9 * (_vn(x * 9, y * 9, 15) - .5)) / .38 + .5)
    return _firm(c, x0, y0)
def _firm(c, x0, y0):
    for a, b, h, hw, hl in FIRM:
        near = (np.abs(x0 - a) < .5) & (np.abs(y0 - b) < .5)
        if near.any():
            u, v = np.cos(h), np.sin(h); dx, dy = x0[near] - a, y0[near] - b; l, q = dx * u + dy * v, dx * v - dy * u; k = np.hypot(q, np.maximum(0, np.abs(l) - (hl - hw))) + .035 * (_vn(x0[near] * 38, y0[near] * 38, 16) - .5) + .06 * (_vn(x0[near] * 11, y0[near] * 11, 17) - .5) + .10 * (_vn(x0[near] * 4.3, y0[near] * 4.3, 18) - .5); c[near] = np.maximum(c[near], _sm((hw - k) / .03 + .5))
    return c
RING = [.0052]
FIRM = []
POOLS = []
def _edge(e, x, y): return _sm((e - .10) / .45 + .9 * (.6 * _vn(x * 6, y * 6, 8) + .4 * _vn(x * 17, y * 17, 9) - .5))
def _band(w, x, y, band):
    """render script"""
    if not band: return 1.
    h = band / 2 * (.72 + .75 * _vn(x * 1.3, y * 1.3, 41)); return _firm(_sm((h - np.abs(w + .16 * (_vn(x * .9 + 5, y * .9, 42) - .5)) + .16 * (_vn(x * 7, y * 7, 43) - .5) + .06 * (_vn(x * 24, y * 24, 44) - .5)) / .10 + .5), x, y)
def _lump(x, y): return _vn(x * 28, y * 28, 7) * .5 + _vn(x * 55, y * 55, 4) * .5

def _material():
    if _R['mat']: return _R['mat']
    m = next(o for o in S.objects if o.name == '地面').data.materials[0].copy(); m.name = 'WET_SLUSH_WATER'; nt = m.node_tree; L = nt.links; nn = nt.nodes
    def attr(k): a = nn.new('ShaderNodeAttribute'); a.attribute_name = k; return a.outputs['Fac']
    def M(op, a, b=0., clamp=False):
        x = nn.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, b)): L.new(v, x.inputs[i]) if hasattr(v, 'node') else setattr(x.inputs[i], 'default_value', v)
        return x.outputs[0]
    def mix(f, a, b, kind):
        x = nn.new('ShaderNodeMix'); x.data_type = kind; k = (2, 3) if kind == 'FLOAT' else (6, 7); L.new(f, x.inputs[0])
        for i, v in zip(k, (a, b)): L.new(v, x.inputs[i]) if hasattr(v, 'node') else setattr(x.inputs[i], 'default_value', v)
        return x.outputs[0 if kind == 'FLOAT' else 2]
    def noise_(s, d): x = nn.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = s; x.inputs['Detail'].default_value = d; L.new(nn['Geometry'].outputs['Position'], x.inputs['Vector']); return x.outputs[0]
    more = M('ADD', nn['Math.006'].outputs[0], M('MULTIPLY', attr('wet'), .075))
    for k in ('Map Range.001', 'Map Range.002'): L.new(more, nn[k].inputs[0])
    b = nn['Principled BSDF']; dry = attr('dry'); g1 = noise_(210, 3); g3 = noise_(38, 4); g2 = M('ADD', M('MULTIPLY', g3, 1.5), M('SUBTRACT', M('MULTIPLY', g1, 1.6), 1.05), True)
    f = M('ADD', M('MULTIPLY', M('ADD', attr('slush'), M('ADD', M('MULTIPLY', M('SUBTRACT', M('ADD', M('MULTIPLY', g1, .6), M('MULTIPLY', g3, .4)), .5), 1.7), -.42)), 3.), 0., True); f = M('MULTIPLY', f, M('SUBTRACT', 1., dry))
    tone = mix(g2, (.13, .155, .175, 1), (.62, .69, .74, 1), 'RGBA'); L.new(mix(f, nn['Mix.006'].outputs[2], tone, 'RGBA'), b.inputs['Base Color'])
    wetr = mix(dry, nn['Mix.008'].outputs[2], .09, 'FLOAT'); L.new(mix(f, wetr, M('ADD', .16, M('MULTIPLY', g1, .4)), 'FLOAT'), b.inputs['Roughness'])
    bp = nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = .006; L.new(M('MULTIPLY', M('ADD', g1, g3), f), bp.inputs['Height']); L.new(nn['Bump.001'].outputs[0], bp.inputs['Normal']); L.new(bp.outputs[0], b.inputs['Normal']); _R['mat'] = m; return m

class _G:
    def __init__(s, name): s.g = D.node_groups.new(name, 'GeometryNodeTree'); s.nn = s.g.nodes; s.L = s.g.links
    def m(s, op, *a):
        x = s.nn.new('ShaderNodeMath'); x.operation = op
        for i, v in enumerate(a): s.L.new(v, x.inputs[i]) if hasattr(v, 'node') else setattr(x.inputs[i], 'default_value', v)
        return x.outputs[0]
    def v(s, op, *a):
        x = s.nn.new('ShaderNodeVectorMath'); x.operation = op
        for i, q in enumerate(a): s.L.new(q, x.inputs[3 if op == 'SCALE' and i == 1 else i])
        return x.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 'Vector']
    def attr(s, k): a = s.nn.new('GeometryNodeInputNamedAttribute'); a.data_type = 'FLOAT'; a.inputs['Name'].default_value = k; return a.outputs[0]
def _ring():
    """render script"""
    if _R['ring']: return _R['ring']
    q = _G('STEP_RING'); g = q.g; m, v, L, nn = q.m, q.v, q.L, q.nn
    for n, t in (('A', 'Vector'), ('U', 'Vector'), ('T', 'Float'), ('Now', 'Float'), ('P', 'Vector'), ('Amp', 'Float')): g.interface.new_socket(n, in_out='INPUT', socket_type='NodeSocket' + t)
    for n in 'HK': g.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketFloat')
    gi = nn.new('NodeGroupInput').outputs; go = nn.new('NodeGroupOutput'); d = v('SUBTRACT', gi['P'], gi['A']); flat = nn.new('ShaderNodeVectorMath'); flat.operation = 'MULTIPLY'; L.new(d, flat.inputs[0]); flat.inputs[1].default_value = (1, 1, 0); d = flat.outputs[0]
    s = m('MINIMUM', m('MAXIMUM', v('DOT_PRODUCT', d, gi['U']), .03), .26); r = v('LENGTH', v('SUBTRACT', d, v('SCALE', gi['U'], s))); tau = m('SUBTRACT', gi['Now'], gi['T']); on = m('GREATER_THAN', tau, 0.); tp = m('MAXIMUM', tau, 0.)
    x = m('SUBTRACT', r, m('ADD', .035, m('MULTIPLY', tp, .42))); w = m('ADD', .034, m('MULTIPLY', tp, .03)); env = m('EXPONENT', m('MULTIPLY', m('POWER', m('ABSOLUTE', m('DIVIDE', x, w)), 2.), -1.)); wave = m('COSINE', m('MULTIPLY', x, 2 * math.pi / .062))
    amp = m('MULTIPLY', m('MULTIPLY', gi['Amp'], m('EXPONENT', m('MULTIPLY', tp, -1.25))), m('MINIMUM', 1., m('MULTIPLY', tp, 12.))); L.new(m('MULTIPLY', on, m('MULTIPLY', amp, m('MULTIPLY', env, wave))), go.inputs[0])
    L.new(m('MULTIPLY', m('MINIMUM', 1., m('MULTIPLY', tp, 14.)), m('MINIMUM', 1., m('MAXIMUM', 0., m('DIVIDE', m('SUBTRACT', .076, r), .02)))), go.inputs[1]); _R['ring'] = g; return g
class _Sheet:
    """render script"""
    def __init__(s, o, own=None, stay=True):
        s.o = o; s.own = own; q = s.q = _G('WATER_' + o.name); g = q.g; m = q.m; L = q.L
        for d in ('INPUT', 'OUTPUT'): g.interface.new_socket('Geometry', in_out=d, socket_type='NodeSocketGeometry')
        now = q.nn.new('ShaderNodeValue'); s.now = now.outputs[0]; end = S.frame_end / FPS + 1
        for t in (0, end): s.now.default_value = t; s.now.keyframe_insert('default_value', frame=fr(t))
        lin(g); s.P = q.nn.new('GeometryNodeInputPosition').outputs[0]; s.sid = q.attr('sid') if own else None; geo = q.nn.new('NodeGroupInput').outputs[0]; edge = q.attr('edge')
        z = q.nn.new('ShaderNodeValue'); z.outputs[0].default_value = 0; z2 = q.nn.new('ShaderNodeValue'); z2.outputs[0].default_value = 0; s.wave, s.sink = z.outputs[0], z2.outputs[0]; s.wi = m('ADD', 0., 0.).node; s.si = m('ADD', 0., 0.).node; L.new(s.wave, s.wi.inputs[0]); L.new(s.sink, s.si.inputs[0])
        cov = q.attr('slush'); w = m('MULTIPLY', m('MAXIMUM', s.wi.outputs[0], -.0026), m('MULTIPLY', edge, m('SUBTRACT', 1., m('MULTIPLY', .55, cov)))); sk = m('MULTIPLY', m('MINIMUM', 1., s.si.outputs[0]), -.016)
        if own:
            tau = m('SUBTRACT', s.now, q.attr('tj')); tp = m('MAXIMUM', tau, 0.); e = m('MINIMUM', 1., m('DIVIDE', tp, .07)); e = m('MULTIPLY', e, m('ADD', .84, m('MULTIPLY', .16, m('EXPONENT', m('MULTIPLY', tp, -.5)))) if stay else m('EXPONENT', m('MULTIPLY', tp, -.55))); e = m('MULTIPLY', e, edge); k = m('MULTIPLY', e, q.attr('mask'))
            out = m('ADD', 1., m('MULTIPLY', m('MULTIPLY', .55, m('SUBTRACT', 1., q.attr('mask'))), m('EXPONENT', m('MULTIPLY', tp, -5.)))); w = m('ADD', m('MULTIPLY', w, m('SUBTRACT', 1., m('MULTIPLY', .85, k))), m('MULTIPLY', m('MULTIPLY', e, out), q.attr('prof'))); st = q.nn.new('GeometryNodeStoreNamedAttribute'); st.data_type = 'FLOAT'; st.domain = 'POINT'; st.inputs['Name'].default_value = 'dry'; L.new(geo, st.inputs['Geometry']); L.new(k, st.inputs['Value']); geo = st.outputs[0]
        sp = q.nn.new('GeometryNodeSetPosition'); L.new(geo, sp.inputs['Geometry']); co = q.nn.new('ShaderNodeCombineXYZ'); L.new(m('ADD', w, sk), co.inputs[2]); L.new(co.outputs[0], sp.inputs['Offset']); go = q.nn.new('NodeGroupOutput'); L.new(sp.outputs[0], go.inputs[0]); md = o.modifiers.new('water', 'NODES'); md.node_group = g; md.show_viewport = False
        n = len(o.data.vertices); a = np.empty(n * 3, 'f'); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3); s.lo, s.hi = a.min(0), a.max(0)
    def add(s, st):
        h = V(st['heel']); R = .9
        if h.x < s.lo[0] - R or h.x > s.hi[0] + R or h.y < s.lo[1] - R or h.y > s.hi[1] + R: return
        q = s.q; k = q.nn.new('GeometryNodeGroup'); k.node_tree = _ring(); I = k.inputs; I['A'].default_value = st['heel']; I['U'].default_value = st['u']; I['T'].default_value = st['t'] + .03; I['Amp'].default_value = RING[0] if st['ring'] else 0.; q.L.new(s.now, I['Now']); q.L.new(s.P, I['P'])
        s.wave = q.m('ADD', s.wave, k.outputs[0]); q.L.new(s.wave, s.wi.inputs[0]); K = k.outputs[1]
        if s.own: K = q.m('MULTIPLY', K, q.m('GREATER_THAN', q.m('ABSOLUTE', q.m('SUBTRACT', s.sid, float(st['sid']))), .5)); K = q.m('MULTIPLY', K, q.m('GREATER_THAN', st['t'], q.attr('tj')))
        s.sink = q.m('ADD', s.sink, K); q.L.new(s.sink, s.si.inputs[0])
def _mesh(name, co, faces, **attrs):
    co = co.copy(); co[:, 2] += GROUND[0](co[:, 0], co[:, 1]); me = D.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.astype('f').ravel()); me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.astype('i').ravel()); me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, faces.size, 4, dtype='i')); me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool)); me.update(calc_edges=True)
    for k, v in attrs.items(): a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v).astype('f').ravel())
    me.materials.append(_material()); o = D.objects.new(name, me); S.collection.objects.link(o); return o
def _quads(nx, ny, off=0): i = np.arange((nx - 1) * ny).reshape(nx - 1, ny)[:, :-1].ravel(); return np.stack([i, i + ny, i + ny + 1, i + 1], 1) + off

def _spline(P, n=60):
    P = [V((p[0], p[1], 0)) for p in P]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n): u = k / n; o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u**3))
    return o + [P[-2]]
class Path:
    def __init__(s, P):
        s.C = _spline(P); s.S = [0.]
        for a, b in zip(s.C, s.C[1:]): s.S.append(s.S[-1] + (b - a).length)
        s.len = s.S[-1]
    def at(s, q):
        """render script"""
        n = len(s.C); e = min(s.len, max(0, q)); i = min(n - 2, int(np.searchsorted(s.S, e, 'right') - 1)); u = (e - s.S[i]) / max(1e-9, s.S[i + 1] - s.S[i]); d = (s.C[min(i + 8, n - 1)] - s.C[max(0, i - 8)]).normalized(); return s.C[i].lerp(s.C[i + 1], u) + d * (q - e), d
def _grains(p, width, slush, over, density, band=None):
    """render script"""
    R = np.random.default_rng(77); n = int(width * (p.len + 2 * over) * density); s = R.uniform(-over, p.len + over, n); w = R.uniform(-width / 2, width / 2, n); g = np.linspace(-over, p.len + over, 600); A = [p.at(q) for q in g]; cx, cy, dx, dy = [np.interp(s, g, [a[i][j] for a in A]) for i in (0, 1) for j in (0, 1)]
    x, y = cx + dy * w, cy - dx * w; e = np.minimum(np.minimum(s + over, p.len + over - s), width / 2 - np.abs(w)); cv = _cover(x, y, slush) * _edge(e, x, y) * _band(w, x, y, band); k = R.random(n) < cv * (.25 + 1.1 * _vn(x * 9, y * 9, 21) ** 1.5) + .012; x, y, cv, e = x[k], y[k], cv[k], e[k]; n = len(x); size = .0011 + .0030 * R.random(n) ** 3 + .0045 * (R.random(n) < .012)
    f = (1 + 5 ** .5) / 2; I = np.array([(-1, f, 0), (1, f, 0), (-1, -f, 0), (1, -f, 0), (0, -1, f), (0, 1, f), (0, -1, -f), (0, 1, -f), (f, 0, -1), (f, 0, 1), (-f, 0, -1), (-f, 0, 1)]) / 1.9; F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    v = I[None] * R.uniform(.55, 1.25, (n, 12, 1)) * R.uniform(.55, 1.35, (n, 1, 3)); a, b, c = R.uniform(0, 6.283, (3, n, 1)); v = np.stack([v[..., 0] * np.cos(a) - v[..., 1] * np.sin(a), v[..., 0] * np.sin(a) + v[..., 1] * np.cos(a), v[..., 2]], -1); v = np.stack([v[..., 0], v[..., 1] * np.cos(b) - v[..., 2] * np.sin(b), v[..., 1] * np.sin(b) + v[..., 2] * np.cos(b)], -1)
    z = -.001 + (FILM + .001) * _sm(e / .3) + cv * THICK * (.25 + 1.15 * _lump(x, y)); co = (v * size[:, None, None] + np.stack([x, y, z + size * .25], 1)[:, None]).reshape(-1, 3); co[:, 2] += GROUND[0](co[:, 0], co[:, 1]); fa = (F[None] + 12 * np.arange(n)[:, None, None]).reshape(-1, 3)
    me = D.meshes.new('SLUSH_GRAINS'); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.astype('f').ravel()); me.loops.add(fa.size); me.loops.foreach_set('vertex_index', fa.astype('i').ravel()); me.polygons.add(len(fa)); me.polygons.foreach_set('loop_start', np.arange(0, fa.size, 3, dtype='i')); me.update(calc_edges=True)
    for k_, q in (('edge', 1.), ('slush', .5)): me.attributes.new(k_, 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(co), q, 'f'))
    m = D.materials.get('ICE_GRAIN_WATER') or mat('ICE_GRAIN_WATER', (.66, .73, .78), .12, trans=.45, ior=1.31); me.materials.append(m); o = D.objects.new('SLUSH_GRAINS', me); S.collection.objects.link(o); sh = _Sheet(o); sh.grain = True; [sh.add(st) for st in _R['steps']]; _R['sheets'].append(sh); return n
def lay_skin(path, width=1.3, slush=.7, over=.6, res=.010, grains=5000, band=None):
    p = path if isinstance(path, Path) else Path(path); s = np.arange(-over, p.len + over, res); w = np.arange(-width / 2, width / 2 + res / 2, res); A = [p.at(q) for q in s]; c = np.array([a[0][:2] for a in A]); d = np.array([a[1][:2] for a in A])
    x = c[:, None, 0] + d[:, None, 1] * w[None]; y = c[:, None, 1] - d[:, None, 0] * w[None]; e = np.minimum(np.minimum(s + over, p.len + over - s)[:, None], (width / 2 - np.abs(w))[None]).ravel(); x, y = x.ravel(), y.ravel(); ed = _sm(e / .3); wl = np.broadcast_to(w[None], (len(s), len(w))).ravel(); cv = _cover(x, y, slush) * _edge(e, x, y) * _band(wl, x, y, band)
    q = _quads(len(s), len(w))[:, ::-1] if False else _quads(len(s), len(w)); o = _mesh('SLUSH_SKIN', np.column_stack([x, y, -.001 + (FILM + .001) * ed + cv * THICK * (.25 + 1.15 * _lump(x, y))]), q, edge=ed, wet=_sm(e / .6), slush=cv)
    if grains and slush > .05: _grains(p, width, slush, over, grains, band)
    n = o.data.polygons[0].normal.z
    if n < 0: o.data.flip_normals()
    sh = _Sheet(o); [sh.add(st) for st in _R['steps']]; _R['sheets'].append(sh); o['slush'] = slush; o['cover'] = (width, over); sh.path = p; sh.par = (width, slush, over, band); return sh
def _skin_cover(x, y):
    """render script"""
    best = np.zeros(len(x)); wet = np.zeros(len(x))
    for sh in _R['sheets']:
        if sh.own or hasattr(sh, 'grain'): continue
        width, slush, over, band = sh.par; C = np.array([c[:2] for c in sh.path.C]); L_ = np.array(sh.path.S); d = np.sqrt((x[:, None] - C[None, ::6, 0])**2 + (y[:, None] - C[None, ::6, 1])**2); j = d.argmin(1); dist = d.min(1); J = np.minimum(j * 6, len(C) - 2); t_ = C[np.minimum(J + 1, len(C) - 1)] - C[np.maximum(J - 1, 0)]; t_ /= np.linalg.norm(t_, axis=1)[:, None]; wl = (x - C[J, 0]) * t_[:, 1] - (y - C[J, 1]) * t_[:, 0]; a = C[0]; b = C[-1]; e = width / 2 - dist; e = np.where((j <= 1) | (j >= d.shape[1] - 2), np.minimum(e, over - dist), e); wet = np.maximum(wet, _sm(e / .6)); best = np.maximum(best, _cover(x, y, slush) * _edge(e, x, y) * _band(wl, x, y, band))
    return best, wet

_SOLES = dict(
    plain=(.30, [[(-.021, .112), (-.026, .130), (-.034, .155), (-.042, .180), (-.0455, .205), (-.043, .232), (-.035, .258), (-.024, .279), (-.012, .292), (0, .298), (.011, .294), (.023, .281), (.035, .259), (.045, .232), (.0495, .205), (.0475, .178), (.041, .152), (.034, .130), (.029, .112), (.004, .117)],
                 [(-.030, .074), (-.0325, .055), (-.032, .036), (-.027, .018), (-.016, .005), (0, 0), (.016, .005), (.027, .018), (.033, .036), (.034, .055), (.032, .074), (.001, .079)]], (18, 10)),
    pointed=(.32, [[(-.017, .112), (-.022, .135), (-.032, .165), (-.040, .192), (-.0415, .215), (-.037, .243), (-.027, .272), (-.016, .297), (-.007, .314), (.000, .320), (.007, .315), (.017, .298), (.029, .272), (.040, .240), (.045, .212), (.0425, .185), (.034, .158), (.027, .134), (.023, .112), (.003, .118)],
                   [(-.027, .064), (-.029, .048), (-.028, .031), (-.023, .015), (-.013, .004), (0, 0), (.013, .004), (.023, .015), (.029, .031), (.030, .048), (.028, .064), (.001, .070)]], (18, 10)),
    boot=(.315, [[(-.034, .112), (-.039, .140), (-.047, .175), (-.051, .205), (-.050, .238), (-.043, .270), (-.028, .298), (-.010, .312), (.008, .314), (.028, .304), (.045, .280), (.055, .245), (.057, .210), (.053, .175), (.046, .140), (.042, .112)],
                 [(-.037, .090), (-.040, .065), (-.039, .040), (-.033, .018), (-.019, .004), (0, 0), (.019, .004), (.033, .018), (.040, .040), (.041, .065), (.039, .090)]], (15, 10)),
    sneaker=(.285, [[(0, 0), (.018, .004), (.031, .018), (.037, .042), (.036, .075), (.035, .110), (.040, .145), (.047, .180), (.048, .212), (.042, .243), (.030, .267), (.013, .282), (-.006, .285), (-.024, .275), (-.038, .254), (-.045, .225), (-.045, .195), (-.038, .160), (-.029, .125), (-.027, .095), (-.032, .065), (-.034, .040), (-.030, .018), (-.018, .004)]], (99,)))
def _outline(kind, side):
    out = []
    for P, last in zip(*_SOLES[kind][1:]):
        P = np.array(P, float); n = len(P); Q = []; corner = (0, last) if last < 99 else ()
        for i in range(n):
            a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]; a = b if i in corner else a; d = c if (i + 1) % n in corner else d
            for k in range(8): t = k / 8; Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
        Q = np.array(Q); Q[:, 0] *= side; out.append(Q)
    return out
def _sdf(p, Q):
    d2 = np.full(len(p), 1e9); ins = np.zeros(len(p), bool); arc = np.zeros(len(p))
    for k, (a, b) in enumerate(zip(Q, np.roll(Q, -1, 0))):
        ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab + 1e-12), 0, 1); q = ((p - a - t[:, None] * ab)**2).sum(1); m = q < d2; d2 = np.where(m, q, d2); arc = np.where(m, k + t, arc); c = (a[1] > p[:, 1]) != (b[1] > p[:, 1]); xi = a[0] + (p[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) * ab[0]; ins ^= c & (p[:, 0] < xi)
    return np.where(ins, -1, 1) * np.sqrt(d2), arc
_cache = {}
def _sole(kind, side, seed):
    """render script"""
    us = np.arange(-.125, .1251, .0025); vs = np.arange(-.075, .3951, .0025); a, b = np.meshgrid(us, vs, indexing='ij'); p = np.stack([a.ravel(), b.ravel()], 1); L = _SOLES[kind][0]; key = (kind, side)
    if key not in _cache: polys = _outline(kind, side); _cache[key] = (polys, [_sdf(p, q) for q in polys])
    polys, ds = _cache[key]; R = np.random.default_rng(seed); d = np.min([q[0] for q in ds], 0); ph = R.uniform(0, 6.28, 8); wob = sum(np.sin(p[:, 0] * f * math.cos(q) + p[:, 1] * f * math.sin(q) + q * 3) for f, q in zip((55, 80, 120, 170, 240, 330, 90, 140), ph)) / 4; x, y = p[:, 0] * side, p[:, 1]
    g1 = _vn(p[:, 0] * 130 + seed, p[:, 1] * 130, 31) - .5; g2 = _vn(p[:, 0] * 260, p[:, 1] * 260 + seed, 32) - .5; g3 = _vn(p[:, 0] * 38 + seed, p[:, 1] * 38, 33); crumb = .65 * g1 + .5 * g2; d = d + .0018 * crumb - .0010 * wob; mask = _sm((.0012 - d) / .0036) * (1 - .85 * _sm((g3 - .74 + .5 * crumb) / .16) * _sm((d + .030) / .022)); rel = np.zeros(len(p))
    if kind in ('plain', 'pointed'):
        d1, a1 = ds[0]; d2, a2 = ds[1]; rel += .55 * np.exp(-((d1 + .0065) / .0011)**2) * (np.sin(a1 * 2.2) > -.35)
        for q, w in [(-.017, .060), (-.019, .042), (-.013, .024), (0, .015), (.013, .024), (.019, .042), (.017, .060)]: rel += .7 * np.exp(-((x - q)**2 + (y - w)**2) / .0018**2)
        rel += .5 * np.exp(-((d2 + .0135) / .0009)**2) * (y < .03)
    elif kind == 'boot':
        q = np.abs(x) - .000; bars = np.abs(((y + q * .55) / .0235) % 1 - .5) * 2; rel += _sm((bars - .60) / .14) * (d < -.010); edge_ = np.abs((y / .0190) % 1 - .5) * 2; rel += _sm((edge_ - .66) / .12) * (d >= -.010); rel += .8 * np.exp(-((d + .010) / .0014)**2); rel += (np.abs(x) < .0022) * .8
    else:
        z = np.abs(((y + .006 * np.abs(((x / .016) % 1) * 2 - 1)) / .0105) % 1 - .5) * 2; rel += _sm((z - .52) / .16) * (d < -.007); rel += .8 * np.exp(-((d + .007) / .0012)**2); c = np.hypot(x - .002, y - .205); rel = np.where(c < .020, _sm((np.abs((c / .0065) % 1 - .5) * 2 - .55) / .2), rel)
    heave = .55 + .45 * _sm((y - L * .80) / .05) + .3 * _sm((.02 - y) / .03) + .35 * (x > 0)
    rim = heave * np.clip(1 + .45 * wob + .7 * crumb, .3, 1.7) * np.exp(-((d - .0058 - .0016 * wob) / .0046)**2) + .30 * np.exp(-((d - .021 - .004 * wob) / .008)**2); bead = np.zeros(len(p)); allq = np.concatenate(polys)
    for _ in range(26): q = allq[R.integers(len(allq))]; c = np.array([0, .2 if q[1] > .1 else .04]); o = (q - c) / (np.linalg.norm(q - c) + 1e-9); q = q + o * R.uniform(.018, .05); r = R.uniform(.0018, .0045); bead += r * .55 * np.sqrt(np.clip(1 - ((p - q)**2).sum(1) / r**2, 0, 1))
    edge = _sm((np.minimum(.125 - np.abs(p[:, 0]), np.minimum(p[:, 1] + .075, .395 - p[:, 1])) - .024 * _vn(p[:, 0] * 55 + seed, p[:, 1] * 55, 34)) / .024);
    return p, mask, np.clip(rel, 0, 1) * mask, rim, bead, edge, (len(us), len(vs)), L

def prints(path=None, t0=0., dt=.6, stride=.7, kind='plain', backwards=False, ring=True, stay=True, n=None, close=False, skin=True, grains=5000, band=None, width=1.3, slush=.7, gait=.082, toe_out=6., first=1, times=None, feet=None):
    P = Path(path) if path is not None else None; F = []; L = _SOLES[kind][0]
    if feet is None:
        n = n or int(P.len / stride + 1e-6) + 1; Q = [stride * i for i in range(n)] + ([stride * (n - 1)] if close else [])
        for i, q in enumerate(Q): p, d = P.at(q); side = first * (1 if i % 2 == 0 else -1); d = -d if backwards else d; m = p + V((d.y, -d.x, 0)) * side * gait; F.append((m.x, m.y, math.atan2(d.y, d.x) - math.radians(toe_out) * side, side))
    else: F = [tuple(f) for f in feet]
    T_ = times or [t0 + dt * i for i in range(len(F))]
    if skin and P: lay_skin(P, width, slush, grains=grains, band=band)
    out, new = [], []; co, fa, A, off = [], [], {k: [] for k in ('tj', 'prof', 'mask', 'edge', 'slush', 'sid', 'wet')}, 0
    for i, ((x, y, h, side), t) in enumerate(zip(F, T_)):
        u = V((math.cos(h), math.sin(h), 0)); r = V((u.y, -u.x, 0)); heel = V((x, y, 0)) - u * L / 2; _R['sid'] += 1; sid = _R['sid']; new.append(dict(heel=heel, u=u, t=t, ring=ring, sid=sid)); out.append((t, x, y, h))
        p, mask, rel, rim, bead, edge, (nu, nv), _ = _sole(kind, side, sid * 7 + 1); w = np.outer(p[:, 0], r[:2]) + np.outer(p[:, 1], u[:2]) + np.array(heel[:2]); cv, wt = _skin_cover(w[:, 0], w[:, 1]); top = cv * THICK * (.25 + 1.15 * _lump(w[:, 0], w[:, 1])); co.append(np.column_stack([w, -.0004 + (FILM + .0011) * edge + top])); f = _quads(nu, nv, off); fa.append(f); off += len(p)
        down = FILM + .0006 + top - .0010; A['prof'].append(-down * mask + rel * (.0012 + .55 * top) + (rim * (.0028 + .0048 * cv) + bead) * (1 - mask)); A['mask'].append(mask * (1 - .75 * rel * (cv > .2))); A['edge'].append(edge); A['slush'].append(np.clip(cv + .55 * np.clip(rim, 0, 1) * (slush > .05) * (cv > .02), 0, 1)); q = np.clip(p[:, 1] / L, 0, 1); A['tj'].append(t + (1 - q if backwards else q) * min(.20, dt * .33)); A['sid'].append(np.full(len(p), float(sid))); A['wet'].append(wt)
    o = _mesh('SHOE_PRINTS', np.concatenate(co), np.concatenate(fa), **{k: np.concatenate(v) for k, v in A.items()})
    if o.data.polygons[0].normal.z < 0: o.data.flip_normals()
    for sh in _R['sheets']: [sh.add(st) for st in new]
    sh = _Sheet(o, own=True, stay=stay); _R['steps'] += new; [sh.add(st) for st in _R['steps']]; _R['sheets'].append(sh); return out
