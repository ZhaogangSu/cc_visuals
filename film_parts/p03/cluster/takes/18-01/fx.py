"""render script"""
import sys, os
from common18 import *
def _mix(name, body=.10, rough=.02, tint=(.8, .9, .95), gain=1.):
    """render script"""
    m = D.materials.get(name)
    if m: return m
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); tr = N.new('ShaderNodeBsdfTransparent'); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough; df = N.new('ShaderNodeBsdfTranslucent'); df.inputs['Color'].default_value = (*tint, 1); fr_ = N.new('ShaderNodeFresnel'); fr_.inputs[0].default_value = 1.33
    g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.use_clamp = True; g.inputs[1].default_value = gain; L.new(fr_.outputs[0], g.inputs[0]); a = N.new('ShaderNodeMixShader'); a.inputs[0].default_value = body; L.new(tr.outputs[0], a.inputs[1]); L.new(df.outputs[0], a.inputs[2]); b = N.new('ShaderNodeMixShader'); L.new(g.outputs[0], b.inputs[0]); L.new(a.outputs[0], b.inputs[1]); L.new(gl.outputs[0], b.inputs[2]); L.new(b.outputs[0], o.inputs[0]); return m
def ring(xy, t0, r=1., amp=.012, life=1.2, waves=3, z=.004):
    """render script"""
    me = D.meshes.get('RING%d' % waves)
    if not me:
        n, seg = 34, 72; vs = []; fs = []
        for i in range(n + 1):
            u = i / n; rr = .30 + .70 * u; h = math.sin(math.pi * u) ** 1.0 * math.sin(math.tau * waves * u) * (.35 + .65 * u)
            for j in range(seg): a = j / seg * math.tau; vs.append((rr * math.cos(a), rr * math.sin(a), h))
        for i in range(n):
            for j in range(seg): k = (j + 1) % seg; fs.append((i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k, i * seg + k))
        me = D.meshes.new('RING%d' % waves); me.from_pydata(vs, [], fs); me.materials.append(_mix('WATER_FILM', .0, .03, gain=1.6)); [setattr(p, 'use_smooth', True) for p in me.polygons]
    o = D.objects.new('RING', me); S.collection.objects.link(o)
    def f(t): u = (t - t0) / life; k = min(1, max(0, u)); s = r * (.08 + .92 * (1 - (1 - k) ** 1.7)); return dict(loc=(*xy, z + amp * (1 - k)), scale=(s, s, max(1e-4, amp * (1 - k) ** 1.6)), hide=not 0 <= u < 1)
    bake(o, f, max(0, t0 - .05), min(S.frame_end / FPS, t0 + life + .05)); return o
_ng = {}
def _group(kind):
    if kind in _ng: return _ng[kind]
    g = _ng[kind] = D.node_groups.new('SWARM', 'GeometryNodeTree'); I = g.interface; I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes; L = g.links; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    def at(n, ty): a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs['Name'].default_value = n; return a.outputs[0]
    def M(op, a, b=None, c=None, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L.new(x, n.inputs[i])
        return n.outputs[0]
    def scl(v, s): n = N.new('ShaderNodeVectorMath'); n.operation = 'SCALE'; L.new(v, n.inputs[0]); L.new(s, n.inputs['Scale']); return n.outputs[0]
    T = N.new('GeometryNodeInputSceneTime').outputs['Seconds']; T = M('SUBTRACT', T, 1 / FPS); t0, tl, k, s, die = (at(n, 'FLOAT') for n in ('t0', 'tl', 'k', 's', 'die')); v = at('v', 'FLOAT_VECTOR'); ax = at('ax', 'FLOAT_VECTOR'); raw = M('SUBTRACT', T, t0); u = M('MINIMUM', M('MAXIMUM', raw, 0.), tl)
    e = M('DIVIDE', M('SUBTRACT', 1., M('EXPONENT', M('MULTIPLY', M('MULTIPLY', k, u), -1.))), k); gk = M('DIVIDE', 9.8, k); dz = M('MULTIPLY', gk, M('SUBTRACT', e, u)); cx = N.new('ShaderNodeCombineXYZ'); L.new(dz, cx.inputs[2]); ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; L.new(scl(v, e), ad.inputs[0]); L.new(cx.outputs[0], ad.inputs[1])
    sp = N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(ad.outputs[0], sp.inputs['Offset']); on = M('MULTIPLY', M('GREATER_THAN', raw, 0.), M('LESS_THAN', raw, die)); ip = N.new('GeometryNodeInstanceOnPoints'); L.new(sp.outputs[0], ip.inputs['Points']); oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = _piece(kind); oi.inputs['As Instance'].default_value = True; L.new(oi.outputs['Geometry'], ip.inputs['Instance'])
    rt = N.new('FunctionNodeEulerToRotation'); L.new(scl(ax, M('SUBTRACT', tl, u)), rt.inputs[0]); L.new(rt.outputs[0], ip.inputs['Rotation']); L.new(M('MULTIPLY', s, on), ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0]); return g
def _fall(z, w, k, floor):
    f = lambda u: z + (w + 9.8 / k) * (1 - math.exp(-k * u)) / k - 9.8 / k * u - floor
    a, b = 0., 6.
    if z - floor <= 1e-4 and w <= 0: return .02
    a = .01
    for _ in range(40):
        m = (a + b) / 2
        if f(m) > 0: a = m
        else: b = m
    return a
def _piece(kind):
    o = D.objects.get('PIECE_' + kind)
    if o: return o
    if kind == 'drop': bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((.8, .8, 1.25, 1))); m = _mix('WATER_DROP', .62, .02, tint=(.92, .96, 1), gain=2.6); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    elif kind == 'ice': bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((1, .8, .55, 1))); m = mat('ICE_FX', (.82, .9, .94), .08, trans=.55, ior=1.31, coat=.5)
    elif kind == 'splinter': bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((3.2, .5, .25, 1))); m = mat('SPLINTER_FX', (.72, .5, .27), .7)
    else:
        n = 10; vs = [(0, 0, .16)] + [(math.cos(a / n * math.tau), .82 * math.sin(a / n * math.tau), 0) for a in range(n)]; me = D.meshes.new('SCALE'); me.from_pydata(vs, [], [(0, i + 1, (i + 1) % n + 1) for i in range(n)]); o = D.objects.new('x', me); S.collection.objects.link(o); m = mat('SCALE_FX', (.86, .88, .9), .13, metal=1, emit=.10, emit_color=(.75, .85, 1))
    o.name = 'PIECE_' + kind; o.data.materials.append(m); o.location = (0, 0, -30); o.hide_render = True; return o
def swarm(P, kind='drop', name='SWARM', floor=.006):
    """render script"""
    me = D.meshes.new(name); me.from_pydata([tuple(p[0]) for p in P], [], []); A = {n: me.attributes.new(n, 'FLOAT', 'POINT') for n in ('t0', 'tl', 'k', 's', 'die')}; av = me.attributes.new('v', 'FLOAT_VECTOR', 'POINT'); aa = me.attributes.new('ax', 'FLOAT_VECTOR', 'POINT')
    for i, (p, v, t0, s, k, sp) in enumerate(P):
        tl = _fall(p[2], v[2], k, floor); A['t0'].data[i].value = t0; A['tl'].data[i].value = tl; A['k'].data[i].value = k; A['s'].data[i].value = s; A['die'].data[i].value = tl if kind == 'drop' else 99; av.data[i].vector = v; aa.data[i].vector = sp
    o = D.objects.new(name, me); S.collection.objects.link(o); md = o.modifiers.new('swarm', 'NODES'); md.node_group = _group(kind); return o
def splash(xy, t0, r=.5, h=1., n=22, jets=10, size=.011, seed=0, dirv=(0, 0), ice=0, z=.01):
    """render script"""
    q = random.Random(seed); P = []; w0 = math.sqrt(19.6 * h)
    for i in range(n):
        a = (i + q.uniform(-.3, .3)) / n * math.tau; f = q.uniform(.45, 1); w = w0 * f; vr = r * 9.8 / (2 * w0) * q.uniform(.6, 1.25); r0 = r * .25
        for j in range(jets):
            g = 1 - .62 * j / jets; e = q.uniform(-.05, .05); P.append(((xy[0] + r0 * math.cos(a), xy[1] + r0 * math.sin(a), z), (vr * g * math.cos(a + e) + dirv[0] * q.uniform(.6, 1), vr * g * math.sin(a + e) + dirv[1] * q.uniform(.6, 1), w * (g + q.uniform(-.03, .03))), t0 + q.uniform(0, .02), size * (1.35 - .8 * j / jets) * q.uniform(.6, 1.2), .25, (3, 2, 1)))
    for i in range(int(n * jets * .8)):
        a = q.uniform(0, math.tau); w = w0 * q.uniform(.15, 1.15); vr = q.uniform(.1, 1.7) * r * 4.9 / w0 * 1.3; P.append(((xy[0] + .2 * r * math.cos(a), xy[1] + .2 * r * math.sin(a), z), (vr * math.cos(a) + dirv[0] * q.uniform(.3, 1.1), vr * math.sin(a) + dirv[1] * q.uniform(.3, 1.1), w), t0 + q.uniform(0, .05), size * q.uniform(.18, .6), .7, (1, 2, 3)))
    swarm(P, 'drop', 'SPLASH')
    if ice: burst(xy, t0, ice, r * 2.2, h * .8, size * 1.6, 'ice', seed + 1, dirv, z)
def burst(xy, t0, n, r, h, size, kind='scale', seed=0, dirv=(0, 0), z=.03, spread=0., drag=None):
    q = random.Random(seed); P = []; w0 = math.sqrt(19.6 * h); k = drag or (1.5 if kind == 'scale' else .3)
    for i in range(n):
        a = q.uniform(0, math.tau); w = w0 * q.uniform(.1, 1.1); vr = q.uniform(.1, 1) * r * 9.8 / (2 * w0); o = (q.uniform(-1, 1) * spread, q.uniform(-.2, .2) * spread, q.uniform(0, 1) * spread)
        P.append(((xy[0] + o[0], xy[1] + o[1], z + o[2]), (vr * math.cos(a) + dirv[0] * q.uniform(.5, 1.1), vr * math.sin(a) + dirv[1] * q.uniform(.5, 1.1), w), t0 + q.uniform(0, .04), size * q.uniform(.5, 1.4), k, tuple(q.uniform(-16, 16) for _ in range(3))))
    return swarm(P, kind, 'BURST_' + kind)

import numpy as np
def _vn(x, y, seed):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - xi, y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def h(a, b): n = (a * 374761393 + b * 668265263 + seed * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy
def fbm(x, y, seed=0, oct=5): return sum(_vn(x * 2 ** i, y * 2 ** i, seed + 17 * i) * .5 ** (i + 1) for i in range(oct)) / (1 - .5 ** oct)
def _ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def sole(kind, u, v, L=.30):
    """render script"""
    s = u / L + .5; w = np.zeros_like(s)
    if kind == 'pointed':
        a = np.where(s > .40, .049 * np.sqrt(np.clip(1 - ((s - .66) / .27) ** 2, 0, 1)) , 0); tip = np.where(s > .74, .046 * np.clip((1.02 - s) / .28, 0, 1) ** .8, 0); w = np.maximum(a, tip); w = np.where((s > .38) & (s < .5), np.maximum(w, .020), w); hl = np.where(s < .25, .034 * np.sqrt(np.clip(1 - ((.13 - s) / .15) ** 2 * (s < .13), 0, 1)), 0); w = np.where((s > -.0) & (s < .25), hl, w)
    else:
        w = .050 * np.sqrt(np.clip(1 - ((s - .5) / .52) ** 4, 0, 1)) * (.80 + .30 * _ss((s - .3) / .4))
    r = np.clip((w - np.abs(v - .006 * np.sin(np.clip(s, 0, 1) * math.pi))) / .010 + .25, 0, 1); r[(s < -.03) | (s > 1.05)] = 0
    if kind == 'boot': r = r * (.55 + .45 * (np.abs(((s * 9) % 1) - .5) > .20))
    if kind == 'sneaker': r = r * (.55 + .45 * (np.abs((((s * L + np.abs(v) * .8) * 60) % 1) - .5) > .22))
    return r
_sg = None
def _slush_group():
    global _sg
    if _sg: return _sg
    g = _sg = D.node_groups.new('SLUSH', 'GeometryNodeTree'); I = g.interface; I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes; L = g.links; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    def at(n): a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = 'FLOAT'; a.inputs['Name'].default_value = n; return a.outputs[0]
    T = N.new('GeometryNodeInputSceneTime').outputs['Seconds']; mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; s = N.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; L.new(T, s.inputs[0]); s2 = N.new('ShaderNodeMath'); s2.operation = 'ADD'; s2.inputs[1].default_value = 1 / FPS; L.new(at('tp'), s2.inputs[0]); L.new(s2.outputs[0], s.inputs[1]); L.new(s.outputs[0], mr.inputs['Value']); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = .075
    m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; L.new(mr.outputs[0], m.inputs[0]); L.new(at('dz'), m.inputs[1]); c = N.new('ShaderNodeCombineXYZ'); L.new(m.outputs[0], c.inputs[2]); sp = N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(c.outputs[0], sp.inputs['Offset'])
    w = N.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; L.new(mr.outputs[0], w.inputs[0]); L.new(at('wt'), w.inputs[1]); st = N.new('GeometryNodeStoreNamedAttribute'); st.data_type = 'FLOAT'; st.domain = 'POINT'; st.inputs['Name'].default_value = 'dry'; L.new(sp.outputs[0], st.inputs['Geometry']); L.new(w.outputs[0], st.inputs['Value']); L.new(st.outputs[0], go.inputs[0]); return g
_sh = None
def _shove():
    global _sh
    if _sh: return _sh
    g = _sh = D.node_groups.new('ICE_SHOVE', 'GeometryNodeTree'); I = g.interface; I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes; L = g.links; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = 'FLOAT'; a.inputs['Name'].default_value = 'tp'; v = N.new('GeometryNodeInputNamedAttribute'); v.data_type = 'FLOAT_VECTOR'; v.inputs['Name'].default_value = 'off'; vo = next(o for o in v.outputs if o.enabled and o.name == 'Attribute'); ao = next(o for o in a.outputs if o.enabled and o.name == 'Attribute')
    T = N.new('GeometryNodeInputSceneTime').outputs['Seconds']; s = N.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; L.new(T, s.inputs[0]); L.new(ao, s.inputs[1]); mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L.new(s.outputs[0], mr.inputs['Value']); mr.inputs['From Min'].default_value = .02; mr.inputs['From Max'].default_value = .14
    m = N.new('ShaderNodeVectorMath'); m.operation = 'SCALE'; L.new(vo, m.inputs[0]); L.new(mr.outputs[0], m.inputs['Scale']); sp = N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(m.outputs[0], sp.inputs['Offset']); L.new(sp.outputs[0], go.inputs[0]); return g
def slush_mat():
    import prints18; return prints18._material()
class Slush:
    """render script"""
    def __init__(s, xr, yr, res=.009, thick=.026, mask=None, seed=0):
        nx, ny = int((xr[1] - xr[0]) / res) + 1, int((yr[1] - yr[0]) / res) + 1; s.xr, s.yr, s.res, s.nx, s.ny, s.th = xr, yr, res, nx, ny, thick; s.X, s.Y = np.meshgrid(xr[0] + np.arange(nx) * res, yr[0] + np.arange(ny) * res)
        n = fbm(s.X * 2.2 + 7, s.Y * 2.2, seed); f = fbm(s.X * 14, s.Y * 14, seed + 3, 4); g = fbm(s.X * 48, s.Y * 48, seed + 9, 2); m = mask(s.X, s.Y) if mask else 1.
        ex = np.minimum(np.minimum(s.X - xr[0], xr[1] - s.X), np.minimum(s.Y - yr[0], yr[1] - s.Y)); m = m * _ss(ex / .22); raw = n + .85 * (m - 1) + .20 * f - .26; s.raw = raw; k = _ss(raw / .60); s.k = k; s.H = -.004 + k * .004 + thick * .62 * k ** 1.6 * (.45 + .75 * f) + k * .004 * (g - .5); s.DZ = np.zeros_like(s.H); s.TP = np.full_like(s.H, 1e3); s.WT = np.zeros_like(s.H)
    def _win(s, x, y, r):
        i0, i1 = max(0, int((x - r - s.xr[0]) / s.res)), min(s.nx, int((x + r - s.xr[0]) / s.res) + 2); j0, j1 = max(0, int((y - r - s.yr[0]) / s.res)), min(s.ny, int((y + r - s.yr[0]) / s.res) + 2); return (slice(j0, j1), slice(i0, i1)) if i1 > i0 and j1 > j0 else None
    def _put(s, w, inside, t, rim=None, floor=.0015):
        H = s.H[w]; dz = np.where(inside > .02, (np.minimum(H, floor) - H) * inside, 0) + (rim * s.k[w] if rim is not None else 0); new = (inside > .02) | (rim is not None and (rim > 2e-4)); new = np.broadcast_to(new, H.shape); old = s.TP[w] < 900; up = new & (~old | (inside > .3)); s.DZ[w] = np.where(up, dz, s.DZ[w]); s.TP[w] = np.where(up, np.where(old, np.minimum(s.TP[w], t), t), s.TP[w]); s.WT[w] = np.where(up, np.clip(inside, 0, 1) * _ss(s.k[w] * 3), s.WT[w])
    def _loc(s, w, x, y, a): dx, dy = s.X[w] - x, s.Y[w] - y; return -math.sin(a) * dx + math.cos(a) * dy, math.cos(a) * dx + math.sin(a) * dy
    def press(s, kind, x, y, a, t, foot=1, L=.30):
        w = s._win(x, y, .30)
        if w is None: return
        u, v = s._loc(w, x, y, a); q = L / .30; i = sole(kind, u / q, v * foot / q); far = np.hypot(u / (L * .62), v / (.085 * q)); s._put(w, i, t, .011 * np.exp(-((far - 1) / .17) ** 2) * (i < .05))
    def dent(s, x, y, rx, ry, a, t):
        w = s._win(x, y, max(rx, ry) * 2); u, v = s._loc(w, x, y, a); r = np.hypot(u / ry, v / rx) + .10 * (fbm(s.X[w] * 18, s.Y[w] * 18, 5, 3) - .5); s._put(w, np.clip((1 - r) / .22, 0, 1), t, .030 * np.exp(-((r - 1.17) / .16) ** 2) * (r > 1))
    def knee(s, x, y, a, t, slide=.12):
        """render script"""
        w = s._win(x, y, .55); u, v = s._loc(w, x, y, a); n = fbm(s.X[w] * 26, s.Y[w] * 26, 5, 4) - .5; n2 = fbm(s.X[w] * 70, s.Y[w] * 70, 8, 2) - .5
        r = np.hypot(u - np.clip(u, -.38, -.07), v * (1 + .25 * np.sin(u * 31))) / .040 + .95 * n + .35 * n2; s._put(w, np.clip((1 - r) / .55, 0, 1) * (.45 + .4 * _ss((u + .38) / .3)), t + .05, .007 * np.exp(-((r - 1.25) / .25) ** 2) * (r > 1), .004)
        r = np.hypot(u - np.clip(u, -.03, slide), v) / (.066 + .010 * np.clip(u / slide, 0, 1)) + .50 * n + .22 * n2; push = _ss((u - .3 * slide) / slide)
        s._put(w, np.clip((1 - r) / .34, 0, 1) * (.72 + .28 * _ss((u + .06) / .10)), t + .16 * np.clip(u / slide, 0, 1), (.004 + .020 * push * (1 + 2.2 * n)) * np.exp(-((r - 1.22) / (.16 + .16 * push)) ** 2) * (r > 1))
    def skid(s, P, wd=.05, taper=.25):
        """render script"""
        for (x0, y0, t0), (x1, y1, t1) in zip(P, P[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / .03))
            for q in range(n):
                f = q / n; x, y, t = lerp(x0, x1, f), lerp(y0, y1, f), lerp(t0, t1, f); w = s._win(x, y, wd * 2.2)
                if w is None: continue
                r = np.hypot(s.X[w] - x, s.Y[w] - y) / wd; s._put(w, np.clip((1 - r) / .3, 0, 1), t, .010 * np.exp(-((r - 1.25) / .2) ** 2) * (r > 1))
    def ice(s, name, per_m2=15000, size=(.0035, .024)):
        """render script"""
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib')); import ice as I
        r = np.random.RandomState(77 + s.nx); n = int((s.xr[1] - s.xr[0]) * (s.yr[1] - s.yr[0]) * per_m2); x = r.uniform(*s.xr, n); y = r.uniform(*s.yr, n)
        def at(A, x, y): return A[np.clip(((y - s.yr[0]) / s.res + .5).astype(int), 0, s.ny - 1), np.clip(((x - s.xr[0]) / s.res + .5).astype(int), 0, s.nx - 1)]
        k, raw = at(s.k, x, y), at(s.raw, x, y); keep = r.rand(n) < np.where(raw > 0, .22 + .9 * k, .20 * np.exp(np.minimum(raw, 0) / .10)); x, y, k, raw = x[keep], y[keep], k[keep], raw[keep]; n = len(x)
        rad = .5 * (size[0] + (size[1] - size[0]) * r.beta(1.1, 3.2, n)) * (.55 + .45 * np.clip(k * 1.6, 0, 1)); H = at(s.H, x, y); lay = r.rand(n) ** 1.6; z = np.maximum(H, .0005) + rad * r.uniform(-.1, .6, n) + .013 * k * lay
        wt, tp, dz = at(s.WT, x, y), at(s.TP, x, y), at(s.DZ, x, y); gy, gx = np.gradient(s.WT); a = r.uniform(0, math.tau, n); dx, dy = -at(gx, x, y) + .02 * np.cos(a), -at(gy, x, y) + .02 * np.sin(a); L = np.hypot(dx, dy) + 1e-9; dx /= L; dy /= L; d = np.zeros(n); live = wt > .12
        for _ in range(45): live &= at(s.WT, x + dx * d, y + dy * d) > .12; d += live * .006
        d = np.where(wt > .12, d + r.uniform(0, .030, n), 0); stay = (wt > .12) & (r.rand(n) < .13); d[stay] = 0; hit = tp < 900; ox, oy = dx * d, dy * d; oz = np.where(d > 0, np.maximum(at(s.H, x + ox, y + oy) + np.maximum(at(s.DZ, x + ox, y + oy), 0), 0) + rad * .5 + .014 * r.rand(n) - z, np.where(stay, rad * .4 - z, dz)); off = np.stack([ox, oy, oz], 1) * hit[:, None]
        fl = r.rand(n) < .28; Rm = np.where(fl[:, None, None], I._rot(r, n, flat=.35), I._rot(r, n)); kind = np.where(fl, I.NL + r.randint(0, I.NF, n), r.randint(0, I.NL, n))
        big = rad > .0042; print('TAKE ice', name, n, int(big.sum()))
        for lod, m in ((0, big), (1, ~big)):
            o = I._pieces(name + '_ICE%d' % lod, np.stack([x, y, z], 1)[m], Rm[m], rad[m], kind[m], np.zeros(m.sum()), r.rand(m.sum()), None, lod)
            if not o: continue
            o.data.attributes.new('tp', 'FLOAT', 'POINT').data.foreach_set('value', np.where(hit, tp, 1e3)[m].astype(np.float32)); o.data.attributes.new('off', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', off[m].astype(np.float32).ravel()); md = o.modifiers.new('shove', 'NODES'); md.node_group = _shove(); o.modifiers.move(len(o.modifiers) - 1, 0)
    def build(s, name='SLUSH'):
        nx, ny = s.nx, s.ny; me = D.meshes.new(name); me.vertices.add(nx * ny); co = np.stack([s.X, s.Y, s.H], -1).astype(np.float32); me.vertices.foreach_set('co', co.ravel()); ii = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
        k = s.k.ravel(); keep = (k[ii] + k[ii + 1] + k[ii + nx] + k[ii + nx + 1]) > 0; ii = ii[keep]; F = np.stack([ii, ii + 1, ii + nx + 1, ii + nx], -1).astype(np.int32); me.loops.add(F.size); me.polygons.add(len(F)); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 4); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(F), dtype=bool))
        for n, A in (('tp', s.TP), ('dz', s.DZ), ('wt', s.WT), ('slush', np.clip(s.k * 1.05, 0, 1)), ('wet', _ss(s.k * 2))): me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', A.astype(np.float32).ravel())
        s.ice(name)
        me.materials.append(slush_mat()); o = D.objects.new(name, me); S.collection.objects.link(o); md = o.modifiers.new('slush', 'NODES'); md.node_group = _slush_group(); return o
def litter(xr, yr, n, size=.012, seed=0, z=.012, kind='ice', mask=None):
    """render script"""
    q = random.Random(seed); P = []
    while len(P) < n:
        x, y = q.uniform(*xr), q.uniform(*yr)
        if mask and q.random() > mask(x, y): continue
        s = size * q.uniform(.3, 1.5) * (1 + 1.2 * (q.random() < .06)); P.append(((x, y, z), (0, 0, 0), -9., s, 1., (0, 0, q.uniform(-200, 200))))
    return swarm(P, kind, 'LITTER')
