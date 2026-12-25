"""render script"""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.geometry import tessellate_polygon
import util as U
D = bpy.data.objects
PORT = ((-6, -215, 5),); LANDED = (26, 420, 2.2); CUP = (.40, 1.60, 1.036)
X0, X1, Z0, Z1 = -.74, .74, 1.045, 1.425; PX = .0005
W, H = round((X1-X0)/PX), round((Z1-Z0)/PX); TS = 40.

def body(): return D['LINCOLN_BODY']
def adopt(o, parent):
    """render script"""
    bpy.context.view_layer.update(); m = o.matrix_world.copy(); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted() ; o.matrix_basis = m; return o
def pivot(name, loc, *kids):
    e = D.new(name, None); U.S().collection.objects.link(e); e.location = loc; e.rotation_mode = 'XYZ'
    adopt(e, body()); bpy.context.view_layer.update()
    for k in kids:
        m = D[k].matrix_world.copy(); D[k].parent = e; D[k].matrix_parent_inverse = e.matrix_world.inverted(); D[k].matrix_basis = m
    return e

_G = {}
def _fit():
    if _G: return _G
    bpy.context.view_layer.update(); o = D['L_风挡']; mi = o.matrix_world.inverted(); d = mi.to_3x3() @ Vector((0, 1, 0)); xs = np.linspace(X0, X1, 149); zs = np.linspace(Z0, Z1, 77); P = []; ok = np.zeros((77, 149), bool)
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            r = o.ray_cast(mi @ Vector((x, 0, z)), d)
            if r[0]: P.append((x, z, (o.matrix_world @ r[1]).y)); ok[j, i] = True
    P = np.array(P); f = lambda x, z: np.stack([x**a*(z-1.23)**b for a in (0, 2, 4) for b in range(5)], -1)
    c = np.linalg.lstsq(f(P[:, 0], P[:, 1]), P[:, 2], rcond=None)[0]
    _G.update(y=lambda x, z: f(np.asarray(x, float), np.asarray(z, float)) @ c, ok=ok, xs=xs, zs=zs); return _G
def glass_y(x, z): return float(_fit()['y'](x, z))
def sheet(name, off):
    """render script"""
    g = _fit(); xs, zs, ok = g['xs'], g['zs'], g['ok']; n = len(xs); X, Z = np.meshgrid(xs, zs); Y = g['y'](X, Z); e = 1e-3
    nx = -(g['y'](X+e, Z)-Y)/e; nz = -(g['y'](X, Z+e)-Y)/e; l = np.sqrt(nx**2+nz**2+1); co = np.stack([X+nx/l*off, Y+off/l, Z+nz/l*off], -1).reshape(-1, 3)
    fa = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(len(zs)-1) for i in range(n-1) if ok[j, i] and ok[j, i+1] and ok[j+1, i] and ok[j+1, i+1]]
    me = bpy.data.meshes.new(name); me.from_pydata(co.tolist(), [], fa); uv = me.uv_layers.new(name='UVMap'); vi = np.array([l.vertex_index for l in me.loops])
    u = np.stack([(X.ravel()-X0)/(X1-X0), (Z.ravel()-Z0)/(Z1-Z0)], -1); uv.data.foreach_set('uv', u[vi].ravel().astype(np.float32)); me.shade_smooth()
    o = D.new(name, me); U.S().collection.objects.link(o); adopt(o, body()); return o

class Layer:
    """render script"""
    def __init__(s, name): s.name = name; s.V = np.zeros((H, W), np.float32); s.on = np.full((H, W), 39., np.float32); s.off = np.full((H, W), 39., np.float32)
    def image(s):
        a = np.stack([s.V, s.on/TS, s.off/TS, np.ones_like(s.V)], -1).astype(np.float32); im = bpy.data.images.new(s.name, W, H, alpha=True, float_buffer=True, is_data=True); im.pixels.foreach_set(a.ravel()); im.update(); im.pack(); return im
    def stroke(s, pts, t0, t1, w, off=39.):
        """render script"""
        P = np.array(pts, float); sl = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; T = t0+(t1-t0)*sl/max(sl[-1], 1e-6); R = 2.2*w
        for a, b, ta, tb in zip(P[:-1], P[1:], T[:-1], T[1:]):
            i0, i1 = [int(np.clip((q-X0)/PX, 0, W-1)) for q in (min(a[0], b[0])-R, max(a[0], b[0])+R)]; j0, j1 = [int(np.clip((q-Z0)/PX, 0, H-1)) for q in (min(a[1], b[1])-R, max(a[1], b[1])+R)]
            if i1 <= i0 or j1 <= j0: continue
            x, z = np.meshgrid(X0+np.arange(i0, i1)*PX, Z0+np.arange(j0, j1)*PX); d = b-a; q = np.clip(((x-a[0])*d[0]+(z-a[1])*d[1])/max(d@d, 1e-12), 0, 1); r = np.hypot(x-a[0]-q*d[0], z-a[1]-q*d[1])
            v = np.clip(1-r/(2*w), 0, 1); t = ta+(tb-ta)*q; V = s.V[j0:j1, i0:i1]; O = s.on[j0:j1, i0:i1]; F = s.off[j0:j1, i0:i1]
            m = (v > V) & ~((V >= .5) & (O < t)); m |= (v >= .5) & (V >= .5) & (t < O); m &= v > 0
            O[m] = t[m]; F[m] = off; V[m] = np.maximum(V, v)[m]
    def text(s, txt, fname, x, z, size, times, off=39., zs=1., flip=False, align=0, sweep=.12, soft=3, track=1.):
        """render script"""
        import text3d as T3
        A = [T3._advance(c, T3._font_for(c, fname))*size*track for c in txt]; tot = sum(A); n = max(1, len(txt)-1)
        if len(times) == 2 and len(txt) != 2 or isinstance(times, tuple): times = [times[0]+(times[1]-times[0])*i/n for i in range(len(txt))]
        cx = -align*tot; sg = -1 if flip else 1
        for ch, a, t in zip(txt, A, times):
            if not ch.isspace(): s._glyph(ch, T3._font_for(ch, fname), x, cx+a/2, z, size, zs, sg, t, off, sweep, soft)
            cx += a
        return tot
    def _glyph(s, ch, fn, x, lx, z, size, zs, sg, t, off, sweep, soft):
        import text3d as T3
        cu = bpy.data.curves.new('_g', 'FONT'); cu.body = ch; cu.font = T3.font(fn); cu.size = 1; cu.align_x = 'CENTER'; cu.resolution_u = 5
        o = D.new('_g', cu); me = o.to_mesh(); me.calc_loop_triangles(); vv = np.array([v.co[:2] for v in me.vertices]); tr = [tuple(q.vertices) for q in me.loop_triangles]; o.to_mesh_clear(); D.remove(o); bpy.data.curves.remove(cu)
        if not len(vv): return
        p = np.stack([(x+sg*(lx+vv[:, 0]*size)-X0)/PX, (z+vv[:, 1]*size*zs-Z0)/PX], -1); pad = 14
        i0, j0 = np.floor(p.min(0)).astype(int)-pad; i1, j1 = np.ceil(p.max(0)).astype(int)+pad; m = np.zeros((j1-j0, i1-i0), np.float32)
        for q in tr:
            a, b, c = p[list(q)]-(i0, j0); lo = np.floor(np.min([a, b, c], 0)).astype(int); hi = np.ceil(np.max([a, b, c], 0)).astype(int)+1; X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
            e = lambda u, v: (v[0]-u[0])*(Y-u[1])-(v[1]-u[1])*(X-u[0]); k = np.stack([e(a, b), e(b, c), e(c, a)]); m[lo[1]:hi[1], lo[0]:hi[0]][(k >= -.3).all(0) | (k <= .3).all(0)] = 1
        for _ in range(2):
            for ax in (0, 1): m = sum(np.roll(m, r, ax) for r in range(-soft, soft+1))/(2*soft+1)
        I0, J0, I1, J1 = max(i0, 0), max(j0, 0), min(i1, W), min(j1, H)
        if I1 <= I0 or J1 <= J0: return
        c = m[J0-j0:J1-j0, I0-i0:I1-i0]; V = s.V[J0:J1, I0:I1]; k = c > V; gx = (np.arange(I0, I1)-I0)/(I1-I0); gx = gx if sg > 0 else 1-gx; gz = 1-(np.arange(J0, J1)-J0)/(J1-J0)
        tt = t+sweep*(.7*gx[None, :]+.3*gz[:, None]); s.on[J0:J1, I0:I1][k] = tt[k] if tt.shape == k.shape else t; s.off[J0:J1, I0:I1][k] = off; V[k] = c[k]

def wipe(layer, pivots, t0, t1, a0, a1, reach):
    """render script"""
    X, Z = np.meshgrid(X0+np.arange(W)*PX, Z0+np.arange(H)*PX)
    for (px, pz, sgn) in pivots:
        dx = (X-px)*sgn; dz = (Z-pz)*1.66; a = np.arctan2(dz, dx); r = np.hypot(dx, dz); q = np.clip((a-a0)/(a1-a0), 0, 1); t = t0+(t1-t0)*(np.arccos(1-2*q)/math.pi); m = (r < reach) & (a >= a0-.05) & (a <= a1)
        layer.off[m] = np.minimum(layer.off, t.astype(np.float32))[m]

class Sh:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.N = s.nt.nodes; s.uv = s.N.new('ShaderNodeTexCoord'); s.out = s.N.new('ShaderNodeOutputMaterial')
    def set(s, sock, v): s.nt.links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, 'default_value', v)
    def f(s, op, a, b=0., c=0., clamp=False):
        n = s.N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)): s.set(n.inputs[i], v)
        return n.outputs[0]
    def add(s, a, b): return s.f('ADD', a, b)
    def sub(s, a, b): return s.f('SUBTRACT', a, b)
    def mul(s, a, b): return s.f('MULTIPLY', a, b)
    def max(s, a, b): return s.f('MAXIMUM', a, b)
    def inv(s, a): return s.f('SUBTRACT', 1., a, clamp=True)
    def ss(s, x, lo, hi, o0=0., o1=1.):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        for i, v in enumerate((x, lo, hi, o0, o1)): s.set(n.inputs[i], v)
        return n.outputs[0]
    def val(s, pairs, interp='LINEAR'):
        """render script"""
        n = s.N.new('ShaderNodeValue'); k = n.outputs[0]
        for t, v in pairs: k.default_value = v; k.keyframe_insert('default_value', frame=U.fr(t))
        for la in s.nt.animation_data.action.layers:
            for st in la.strips:
                for c in st.channelbag(s.nt.animation_data.action_slot).fcurves:
                    if c.data_path == k.path_from_id('default_value'):
                        for q in c.keyframe_points: q.interpolation = interp
        return k
    def clock(s, t0, dur): return s.val([(0, t0), (dur, t0+dur)])
    def xz(s):
        n = s.N.new('ShaderNodeSeparateXYZ'); s.nt.links.new(s.uv.outputs['UV'], n.inputs[0]); return s.add(s.mul(n.outputs[0], X1-X0), X0), s.add(s.mul(n.outputs[1], Z1-Z0), Z0)
    def noise(s, scale, detail=3., rough=.55, seed=0., sock='Object'):
        n = s.N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; s.nt.links.new(s.uv.outputs[sock], n.inputs['Vector']); n.inputs['W'].default_value = seed; n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n.outputs[0]
    def pic(s, layer):
        n = s.N.new('ShaderNodeTexImage'); n.image = layer.image(); n.extension = 'EXTEND'; n.interpolation = 'Linear'; s.nt.links.new(s.uv.outputs['UV'], n.inputs[0]); q = s.N.new('ShaderNodeSeparateColor'); s.nt.links.new(n.outputs[0], q.inputs[0])
        return q.outputs[0], s.mul(q.outputs[1], TS), s.mul(q.outputs[2], TS)
    def film(s, alpha, emit, white=(.82, .88, .93), glow=(.62, .8, 1.), bump=None):
        """render script"""
        N, L = s.N, s.nt.links; tr = N.new('ShaderNodeBsdfTransparent'); a = N.new('ShaderNodeBsdfTranslucent'); d = N.new('ShaderNodeBsdfDiffuse'); e = N.new('ShaderNodeEmission'); a.inputs[0].default_value = d.inputs[0].default_value = (*white, 1)
        e.inputs[0].default_value = (*glow, 1); s.set(e.inputs[1], emit); m1 = N.new('ShaderNodeMixShader'); m1.inputs[0].default_value = .4; ad = N.new('ShaderNodeAddShader'); mx = N.new('ShaderNodeMixShader')
        if bump is not None:
            b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = .002; L.new(bump, b.inputs['Height'])
            for q in (a, d): L.new(b.outputs[0], q.inputs['Normal'])
        L.new(a.outputs[0], m1.inputs[1]); L.new(d.outputs[0], m1.inputs[2]); L.new(m1.outputs[0], ad.inputs[0]); L.new(e.outputs[0], ad.inputs[1]); s.set(mx.inputs[0], alpha); L.new(tr.outputs[0], mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], s.out.inputs[0]); s.m.use_backface_culling = False; return s.m

def fog(sh, T, clock_keys, right=.82):
    """render script"""
    x, z = sh.xz(); n = sh.add(sh.mul(sh.noise(5.5, 4), .16), sh.mul(sh.noise(38., 2, seed=2.), .035)); R = sh.val(clock_keys, 'BEZIER'); F = None
    for cx, cz, k in ((-.41, 1.15, 1.), (.43, 1.13, right)):
        r = sh.f('SQRT', sh.add(sh.f('POWER', sh.sub(x, cx), 2.), sh.f('POWER', sh.mul(sh.sub(z, cz), 1.35), 2.))); f = sh.ss(sh.sub(sh.add(r, n), .1), sh.sub(sh.mul(R, k), .16), sh.mul(R, k), 1., 0.); F = f if F is None else sh.max(F, f)
    low = sh.ss(sh.add(z, sh.mul(n, .5)), 1.10, sh.add(1.16, sh.mul(R, .12)), .55, 0.); return sh.max(F, sh.mul(low, sh.ss(R, 0., .3)))

BREATH = [(6.8, 0.), (8.2, .16), (11.5, .27), (15., .36), (17.2, .62), (20., .95), (28., 1.1)]
def breath_keys(t0, dur):
    f = lambda T: float(np.interp(T, *zip(*BREATH))); return [(0, f(t0))]+[(T-t0, v) for T, v in BREATH if t0 < T < t0+dur]+[(dur, f(t0+dur))]

def breath_glass(t0, dur, letters=(), wiped=(), dense=.62, glow=.7, melt=None, right=.82):
    """render script"""
    s = Sh('车里的哈气'); t = s.clock(0, dur); F = s.mul(fog(s, t, breath_keys(t0, dur), right), dense); gr = s.add(s.mul(s.noise(90, 4), .2), -.1); M = 0.; halo = 0.; rim = 0.
    for L in letters:
        V, on, off = s.pic(L); age = s.sub(t, on); th = s.ss(age, 0, .6, .95, .42); k = s.mul(s.ss(age, -.02, .1), s.ss(s.sub(off, t), 0, .6)); M = s.max(M, s.mul(s.ss(s.add(V, gr), th, s.add(th, .22)), k)); halo = s.max(halo, s.mul(s.ss(V, 0, .5), k))
    mk = s.val(melt) if melt else 0.
    for L in wiped:
        V, on, off = s.pic(L); k = s.ss(s.sub(t, on), 0, .04); v = s.add(V, s.mul(gr, s.add(.35, mk))); e = s.sub(.5, s.mul(mk, .3)); c = s.mul(s.ss(v, s.sub(e, .06), s.add(e, .06)), k); F = s.mul(F, s.inv(c)); rim = s.max(rim, s.mul(s.mul(s.ss(v, s.sub(e, .22), s.sub(e, .05)), s.inv(c)), k))
    al = s.max(s.max(s.max(F, s.mul(halo, .3)), s.mul(M, .95)), s.mul(rim, .5)); o = sheet('风挡哈气', -.005); o.data.materials.append(s.film(al, s.add(s.mul(F, .025), s.add(s.mul(M, glow), s.mul(rim, .06))), (.82, .88, .93), (1, .93, .82))); return o

def rock(hits, dur):
    """render script"""
    r = D['LINCOLN_ROOT']; P = {'z': '车身起伏', 'rx': '车身俯仰', 'ry': '车身侧倾'}; prev = None
    for f in range(1, round(dur*30)+2):
        t = (f-1)/30; v = dict(z=0., rx=0., ry=0.)
        for h, amp, fq, dm in hits:
            if t >= h:
                q = t-h; s = 0 if q*dm > 6.5 else math.exp(-dm*q)*math.sin(2*math.pi*fq*q)
                for k, a in amp.items(): v[k] += a*s
        still = not any(v.values())
        if still and prev and f <= dur*30: continue
        prev = still
        for k, n in P.items(): r[n] = v[k]; r.keyframe_insert(f'["{n}"]', frame=f)
def control(name, pairs, interp='BEZIER'):
    """render script"""
    r = D['LINCOLN_ROOT']; path = f'["{name}"]'
    for t, v in pairs: r[name] = float(v); r.keyframe_insert(path, frame=U.fr(t))
    for c in U.curves(r, path):
        for k in c.keyframe_points: k.interpolation = interp
def night(key=.15, rest=.05, sky=.3):
    """render script"""
    for o in D:
        if o.type != 'LIGHT': continue
        n = o.name; e = o.data.energy
        if n.startswith('探照灯E'): o.data.energy = e*key; o.data.size = min(o.data.size, .35) if o.data.type == 'AREA' else 0
        elif n.startswith('探照灯'): o.data.energy = e*rest
        elif n.startswith(('路灯', '招牌灯')): o.data.energy = e*.15
        elif n.startswith(('高杆灯', '监狱灯', '桥吊补')): o.data.energy = e*.12
    w = U.S().world.node_tree; b = w.nodes['Background']; m = w.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = sky
    if b.inputs[1].is_linked: w.links.new(b.inputs[1].links[0].from_socket, m.inputs[0])
    else: m.inputs[0].default_value = b.inputs[1].default_value
    w.links.new(m.outputs[0], b.inputs[1])
def sag(pairs_roll, pairs_z, hits, dur):
    """render script"""
    r = D['LINCOLN_ROOT']; f1 = lambda P, t: P[0][1] if t <= P[0][0] else P[-1][1] if t >= P[-1][0] else next(a[1]+(b[1]-a[1])*U.smooth((t-a[0])/(b[0]-a[0])) for a, b in zip(P, P[1:]) if b[0] >= t)
    for f in range(1, round(dur*30)+2):
        t = (f-1)/30; v = dict(z=f1(pairs_z, t), rx=0., ry=f1(pairs_roll, t))
        for h, amp, fq, dm in hits:
            if t >= h:
                q = t-h
                for k, a in amp.items(): v[k] += a*math.exp(-dm*q)*math.sin(2*math.pi*fq*q)
        for n, k in (('车身起伏', 'z'), ('车身俯仰', 'rx'), ('车身侧倾', 'ry')): r[n] = v[k]; r.keyframe_insert(f'["{n}"]', frame=f)
def slide_snow(hits, dur, seed=5):
    """render script"""
    o = D['L_刚落的雪粒']; me = o.data; n = len(me.vertices); par = list(range(n))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for e in me.edges:
        a, b = map(root, e.vertices)
        if a != b: par[a] = b
    R = [root(i) for i in range(n)]; rnd = random.Random(seed); d = o.matrix_world.inverted().to_3x3() @ Vector((0, .807, -.59)); o.shape_key_add(name='Basis')
    for i, (t, m) in enumerate(hits):
        k = o.shape_key_add(name=f'滑{i}'); w = {r: (0. if rnd.random() < .35 else rnd.random()**1.5) for r in sorted(set(R))}
        for v in range(n): k.data[v].co = me.vertices[v].co + d*(m*w[R[v]])
        for tt, x in ((t, 0.), (t+.12, .35), (t+.5, .8), (t+1.3, 1.)): k.value = x; k.keyframe_insert('value', frame=U.fr(tt))
def cabin_lights(level, head=None):
    """render script"""
    for n, e in (('L_INT_DOME', 1.3), ('L_INT_DOME_REAR', .0), ('L_INT_DOOR_FL', .35), ('L_INT_DOOR_FR', .35)): U.key(D[n].data, 'energy', [(t, e*v) for t, v in level], 'SINE')
    if head: control('近光', head, 'LINEAR')
def rosary(hits, dur):
    p = pivot('念珠轴', (0., 1.207, 1.318), 'INT_BODY_ROSARY')
    for f in range(1, round(dur*30)+2, 2):
        t = (f-1)/30; a = .9*math.sin(t*3.9)+.5*math.sin(t*2.7+1); b = .5*math.sin(t*4.3+2)
        for (h, ax, amp) in hits:
            if t >= h: s = amp*math.exp(-.55*(t-h))*math.sin(2*math.pi*1.12*(t-h)); a, b = (a+s, b+.3*s) if ax == 'x' else (a+.3*s, b+s)
        p.rotation_euler = (math.radians(a), math.radians(b), 0); p.keyframe_insert('rotation_euler', frame=f)
    return p
def cup(loc, hits, dur, tall=1., fill=.079, name='纸杯'):
    """render script"""
    prof = [(.0, .002), (.026, .002), (.027, 0), (.029, .001), (.0385, .088), (.0400, .0905), (.0395, .0925), (.0378, .0915), (.0375, .088), (.0355, .070)]; prof = [(r, z*tall) for r, z in prof]; n = 48; vs = []; fs = []
    for r, z in prof: vs += [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z) for i in range(n)]
    for k in range(len(prof)-1): fs += [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(U.mat('纸杯纸', (.72, .70, .66), .7)); o = D.new(name, me); U.S().collection.objects.link(o); o.location = loc; adopt(o, body())
    c = 72; R = 14; v2 = [(0, 0, 0)]+[(.0362*k/R*math.cos(2*math.pi*i/c), .0362*k/R*math.sin(2*math.pi*i/c), 0) for k in range(1, R+1) for i in range(c)]; f2 = [(0, 1+i, 1+(i+1) % c) for i in range(c)]+[(1+(k-1)*c+i, 1+k*c+i, 1+k*c+(i+1) % c, 1+(k-1)*c+(i+1) % c) for k in range(1, R) for i in range(c)]
    w = bpy.data.meshes.new('杯里的水'); w.from_pydata(v2, [], f2); w.shade_smooth(); q = D.new('杯里的水', w); U.S().collection.objects.link(q); q.location = (loc[0], loc[1], loc[2]+fill*tall); s = Sh('杯水'); L = s.nt.links
    sp = s.N.new('ShaderNodeSeparateXYZ'); L.new(s.uv.outputs['Object'], sp.inputs[0]); r = s.f('SQRT', s.add(s.f('POWER', sp.outputs[0], 2.), s.f('POWER', sp.outputs[1], 2.))); h = 0.
    for t0, a in hits:
        q1 = s.val([(0, -t0), (dur, dur-t0)]); amp = s.val([(max(0, t0-.04), 0.), (t0, a), (t0+2.6*min(1, .5+a/2), 0.)], 'SINE'); h = s.add(h, s.mul(amp, s.f('SINE', s.sub(s.mul(r, 900.), s.mul(q1, 26.)))))
    b = s.N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .0012; b.inputs['Strength'].default_value = 1.; s.set(b.inputs['Height'], h); p = s.N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.025, .012, .006, 1); p.inputs['Roughness'].default_value = .03; p.inputs['IOR'].default_value = 1.33; L.new(b.outputs[0], p.inputs['Normal']); L.new(p.outputs[0], s.out.inputs[0]); w.materials.append(s.m); adopt(q, body()); return o, q
def dash_z(x, y):
    """render script"""
    bpy.context.view_layer.update(); o = D['INT_BODY_DASH']; m = o.matrix_world.inverted(); r = o.ray_cast(m @ Vector((x, y, 1.2)), m.to_3x3() @ Vector((0, 0, -1))); return (o.matrix_world @ r[1]).z
def dash_grit(cup, seed=11):
    """render script"""
    bpy.context.view_layer.update(); o = D['INT_BODY_DASH']; mw = o.matrix_world; mi = mw.inverted(); dn = mi.to_3x3() @ Vector((0, 0, -1)); R = random.Random(seed); link = U.S().collection.objects.link
    def drop(x, y):
        r = o.ray_cast(mi @ Vector((x, y, 1.14)), dn); return (mw @ r[1], (mw.to_3x3() @ r[2]).normalized()) if r[0] else None

    X0, X1, Y0, Y1, st = .0, .66, 1.49, 1.74, .005; nx, ny = round((X1-X0)/st), round((Y1-Y0)/st); hit = {}; P = []; ix = {}; uv = []
    for i in range(nx+1):
        for j in range(ny+1):
            h = drop(X0+i*st, Y0+j*st)
            if h and h[1].z > .5: ix[i, j] = len(P); P.append(tuple(h[0]+h[1]*.0003)); uv.append((i/nx, j/ny))
    F = []
    for i in range(nx):
        for j in range(ny):
            q = [ix.get(k) for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
            if None not in q and max(P[k][2] for k in q)-min(P[k][2] for k in q) < .006: F.append(tuple(q))
    W, H = 1320, 500; gx, gy = np.meshgrid(X0+(np.arange(W)+.5)/W*(X1-X0), Y0+(np.arange(H)+.5)/H*(Y1-Y0)); hand = np.zeros((H, W))
    def cap(a, b, r0, r1, k=1.):
        a, b = np.array(a), np.array(b); d = b-a; t = np.clip(((gx-a[0])*d[0]+(gy-a[1])*d[1])/max(1e-9, d @ d), 0, 1); e = np.hypot(gx-a[0]-t*d[0], gy-a[1]-t*d[1])/(r0+(r1-r0)*t); np.maximum(hand, k*np.clip((1.12-e)/.3, 0, 1), out=hand)
    def print_(cx, cy, rot, m, k):
        c, s_ = math.cos(rot), math.sin(rot); g = lambda x, y: (cx+c*x*m-s_*y, cy+s_*x*m+c*y)
        cap(g(-.022, 0), g(.024, .004), .030, .029, k*.8)
        for x, y, x2, y2, r in ((-.030, .040, -.040, .092, .0088), (-.010, .046, -.013, .108, .0092), (.011, .045, .014, .102, .0090), (.030, .036, .040, .078, .0078)): cap(g(x, y), g(x+(x2-x)*.45, y+(y2-y)*.45), r*.8, r*.85, k*.75); cap(g(x+(x2-x)*.58, y+(y2-y)*.58), g(x2, y2), r*.95, r, k)
        cap(g(-.042, .0), g(-.072, .034), .011, .0095, k)
    print_(.475, 1.545, -.25, 1, 1.); print_(.150, 1.535, .35, -1, .7); cap((.20, 1.60), (.265, 1.565), .010, .014, .6)
    im = bpy.data.images.new('仪表台手印', W, H, is_data=True); im.pixels.foreach_set(np.repeat(hand[:, :, None], 4, 2).astype(np.float32).ravel()); im.pack()
    me = bpy.data.meshes.new('仪表台灰'); me.from_pydata(P, [], F); me.shade_smooth(); ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', [c for l in me.loops for c in uv[l.vertex_index]]); g = D.new('仪表台灰', me); link(g)
    s = Sh('仪表台灰'); L = s.nt.links; tx = s.N.new('ShaderNodeTexImage'); tx.image = im; un = s.N.new('ShaderNodeUVMap'); un.uv_map = 'UVMap'; L.new(un.outputs[0], tx.inputs[0]); p = s.N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.34, .325, .30, 1); p.inputs['Roughness'].default_value = .95; p.inputs['Specular IOR Level'].default_value = .1
    wiped = s.mul(tx.outputs[0], s.ss(s.noise(160, 4, .7), .30, .55)); film = s.mul(s.add(.22, s.mul(s.ss(s.noise(14, 5, .6, 1.), .35, .70), .30)), s.add(.65, s.mul(s.noise(900, 3, .8), .7))); s.set(p.inputs['Alpha'], s.mul(film, s.sub(1., s.mul(wiped, .92)))); L.new(p.outputs[0], s.out.inputs[0]); me.materials.append(s.m); adopt(g, body())
    V = {'g': ([], []), 'w': ([], [])}
    for i in range(2600):
        x, y = R.uniform(.02, .66), 1.50+.24*R.random()**.8
        if R.random() < .5: x, y = R.gauss(.33, .11), R.gauss(1.60, .06)
        if math.hypot(x-cup[0], y-cup[1]) < .031: continue
        h = drop(x, y)
        if not h or h[1].z < .5: continue
        big = R.random() < .035; r = R.uniform(.0007, .0016) if big else .00010+.00042*R.random()**2.2; P, F = V['w' if R.random() < .3 else 'g']; q = h[1].to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), R.uniform(0, 6.3)); b = len(P)
        for rr, zz in ((1., .0), (.95, .45), (.45, .8)):
            for k in range(5): a = 2*math.pi*k/5; e = r*rr*R.uniform(.65, 1.25); P.append(tuple(h[0]+q @ Vector((e*math.cos(a), e*.7*math.sin(a), .0002+r*zz*R.uniform(.5, .9)))))
        F += [(b+j*5+k, b+j*5+(k+1) % 5, b+(j+1)*5+(k+1) % 5, b+(j+1)*5+k) for j in range(2) for k in range(5)]+[tuple(b+10+k for k in range(5))]
    cu = bpy.data.curves.new('棉絮', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .000032; cu.bevel_resolution = 1
    for i in range(46):
        x, y = R.gauss(.33, .14), R.uniform(1.51, 1.70); a = R.uniform(0, 6.3); ln = R.uniform(.004, .022); pts = []; c = R.uniform(-1.6, 1.6)
        for k in range(8):
            h = drop(x, y)
            if not h: break
            pts.append(h[0]+h[1]*(.0004+.0011*math.sin(k/7*math.pi)*R.random())); a += c/8+R.gauss(0, .25); x += ln/8*math.cos(a); y += ln/8*math.sin(a)
        if len(pts) < 5: continue
        sp = cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u = True
        for u, v in zip(sp.points, pts): u.co = (*v, 1)
    cu.materials.append(U.mat('棉絮', (.42, .42, .43), .9)); f = D.new('仪表台棉絮', cu); link(f); adopt(f, body())
    for k, col in (('g', (.11, .095, .08)), ('w', (.62, .62, .60))):
        me = bpy.data.meshes.new('仪表台沙'+k); me.from_pydata(V[k][0], [], V[k][1]); me.materials.append(U.mat('仪表台沙'+k, col, .85)); g = D.new('仪表台沙'+k, me); link(g); adopt(g, body())
    P = []; n = 160; c = (cup[0]-.052, cup[1]-.012)
    for k in range(n):
        for r in (.0262, .0272, .0288, .0296): a = 2*math.pi*k/n; h = drop(c[0]+r*math.cos(a), c[1]+r*math.sin(a)); P.append(tuple(h[0]+h[1]*.0004))
    F = [(k*4+j, ((k+1) % n)*4+j, ((k+1) % n)*4+j+1, k*4+j+1) for k in range(n) for j in range(3)]; me = bpy.data.meshes.new('仪表台旧杯印'); me.from_pydata(P, [], F); g = D.new('仪表台旧杯印', me); link(g); s = Sh('仪表台旧杯印'); L = s.nt.links; p = s.N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.055, .026, .012, 1); p.inputs['Roughness'].default_value = .28; s.set(p.inputs['Alpha'], s.mul(s.ss(s.noise(55, 4, .6, 2.), .40, .62), .85)); L.new(p.outputs[0], s.out.inputs[0]); me.materials.append(s.m); adopt(g, body())
def phone(x, on, jump, off, a, b, power=.55, y=1.700):
    """render script"""
    r = D['cupphone']; sc = D['cupphone_screen']; bpy.context.view_layer.update(); z0 = max(dash_z(x+d, y) for d in (-.07, 0, .07)); th = next((math.radians(t) for t in range(12, 80) if y+.071*math.sin(math.radians(t)) > glass_y(x, z0+.071*math.cos(math.radians(t)))-.016), math.radians(66))
    u = Vector((0, math.sin(th), math.cos(th))); n = Vector((0, -math.cos(th), math.sin(th))); m = Matrix.Identity(4); m.col[0][:3] = u; m.col[1][:3] = (-1, 0, 0); m.col[2][:3] = n; m.translation = Vector((x, y, z0+.0004+.0078*0))+u*.0355; r.matrix_world = m
    M = sc.material_slots[0].material.copy(); sc.material_slots[0].link = 'OBJECT'; sc.material_slots[0].material = M; N = M.node_tree.nodes; L = M.node_tree.links; t0 = N['SCREEN']; im = lambda f: bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), check_existing=True); t0.image = im(a)
    t1 = N.new('ShaderNodeTexImage'); t1.image = im(b); L.new(t0.inputs[0].links[0].from_socket, t1.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; to = [l.to_socket for l in t0.outputs[0].links]; L.new(t0.outputs[0], mx.inputs[6]); L.new(t1.outputs[0], mx.inputs[7])
    for q in to: L.new(mx.outputs[2], q)
    k = mx.inputs[0]
    for t, v in ((0, 0.), (jump, 1.)): k.default_value = v; k.keyframe_insert('default_value', frame=U.fr(t))
    for fc in U.curves(M.node_tree, k.path_from_id('default_value')):
        for q in fc.keyframe_points: q.interpolation = 'CONSTANT'
    for t, v in ((0, 0.), (on, 0.), (on+.14, power*1.12), (on+.4, power), (off-1.1, power), (off-.75, power*.32), (off-.12, power*.3), (off, 0.)): sc['screen_power'] = float(v); sc.keyframe_insert('["screen_power"]', frame=U.fr(t))
    for fc in U.curves(sc, '["screen_power"]'):
        for q in fc.keyframe_points: q.interpolation = 'LINEAR'
    return m.translation+n*.008
def crane_lamps():
    """render script"""
    m = bpy.data.materials.new('桥吊大灯'); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); e = N.new('ShaderNodeEmission'); u = N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], u.inputs[0]); e.inputs[0].default_value = (1., .50, .12, 1); e.inputs[1].default_value = 380.; par = D['桥吊挪近']
    for x, y, z, r in ((30.0, 420, 30.0, .95), (36.5, 423, 36.5, 1.05), (43.0, 427, 32.5, .8)):
        n = 12; V = [(r*math.sin(math.pi*j/6)*math.cos(2*math.pi*i/n), r*math.sin(math.pi*j/6)*math.sin(2*math.pi*i/n), r*math.cos(math.pi*j/6)) for j in range(7) for i in range(n)]; me = bpy.data.meshes.new('桥吊大灯'); me.from_pydata(V, [], [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(6) for i in range(n)]); me.materials.append(m); o = D.new('桥吊大灯', me); U.S().collection.objects.link(o); o.parent = par; o.location = (x, y, z)
def coffee(loc, hits, dur, name='扶手上的咖啡', steam=1., turn=.6):
    """render script"""
    par = []
    def lathe(nm, prof, m, n=192, warp=0.):
        vs = []; fs = []
        for r, z in prof:
            for k in range(n):
                a = 2*math.pi*k/n; q = r*(1+warp*(math.sin(2*a+1)+.4*math.sin(3*a))); lw = U.smooth(max(0, min(1, (z-.1312)/.003))) if r > .036 else 0.; dn = sum(d*math.exp(-(((a-a0+math.pi) % (2*math.pi)-math.pi)/wd)**2) for a0, wd, d in ((3.55, .16, 1.), (4.35, .09, .6), (5.5, .22, .8), (1.2, .12, .7))); sm = math.exp(-(((a-4.75)/.035)**2)); q += lw*(-.0011*dn+.0004*sm); vs.append((q*math.cos(a), q*math.sin(a), z-lw*(.0010*dn-.0003*sm)))
        for j in range(len(prof)-1): fs += [(j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k) for k in range(n)]
        me = bpy.data.meshes.new(nm); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(m); o = D.new(nm, me); U.S().collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, turn); par.append(o); return o
    H_ = .134; R = lambda z: .0295+(.0405-.0295)*z/H_; a = Sh(name+'纸'); L = a.nt.links; p = a.N.new('ShaderNodeBsdfPrincipled'); sp = a.N.new('ShaderNodeSeparateXYZ'); L.new(a.uv.outputs['Object'], sp.inputs[0])
    st = a.ss(a.add(a.noise(38, 5, .6, 3.), a.mul(a.sub(sp.outputs[2], .10), 6.)), .66, .74); cr = a.N.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.inputs[6].default_value = (.66, .63, .57, 1); cr.inputs[7].default_value = (.30, .19, .10, 1); a.set(cr.inputs[0], a.mul(st, .45)); L.new(cr.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .48; p.inputs['Subsurface Weight'].default_value = .25; p.inputs['Subsurface Radius'].default_value = (.004, .003, .002); b = a.N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .0006; b.inputs['Strength'].default_value = .5; a.set(b.inputs['Height'], a.add(a.noise(45, 3), a.mul(a.noise(900, 2), .15))); L.new(b.outputs[0], p.inputs['Normal']); L.new(p.outputs[0], a.out.inputs[0])
    lip = [(.0409+.0020*math.cos(t), H_+.0003+.0020*math.sin(t)) for t in [math.pi*(-.62+1.72*k/13) for k in range(14)]]
    lathe(name, [(0, .003), (.0275, .003), (.0282, .0), (.0295, .0)]+[(R(z), z) for z in (.02, .05, .09, .12, H_-.002)]+lip+[(.0400, H_-.002), (.0394, .122), (.0385, .11), (.036, .08)], a.m, warp=.006)
    k = Sh(name+'套'); L = k.nt.links; p = k.N.new('ShaderNodeBsdfPrincipled'); sp = k.N.new('ShaderNodeSeparateXYZ'); L.new(k.uv.outputs['Object'], sp.inputs[0]); an = k.f('ARCTAN2', sp.outputs[1], sp.outputs[0]); fl = k.f('SINE', k.mul(an, 74.)); cr = k.N.new('ShaderNodeMix'); cr.data_type = 'RGBA'; cr.inputs[6].default_value = (.20, .115, .055, 1); cr.inputs[7].default_value = (.36, .225, .12, 1); k.set(cr.inputs[0], k.add(k.mul(k.noise(210, 5, .7), .8), k.mul(fl, .06))); L.new(cr.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .88
    b = k.N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .0005; b.inputs['Strength'].default_value = .7; k.set(b.inputs['Height'], k.add(k.mul(fl, .5), k.mul(k.noise(600, 3), .5))); L.new(b.outputs[0], p.inputs['Normal']); L.new(p.outputs[0], k.out.inputs[0])
    o = lathe(name+'纸套', [(R(.034)+.0003, .034), (R(.034)+.0018, .034), (R(.06)+.0019, .06), (R(.094)+.0021, .094), (R(.094)+.0005, .094)], k.m, warp=.010); o.rotation_euler[1] = .012
    lv = H_-.0012; rad = .0397; c = 96; Q = 20; v2 = [(0, 0, 0)]+[(rad*j/Q*math.cos(2*math.pi*i/c), rad*j/Q*math.sin(2*math.pi*i/c), .0007*max(0, j/Q-.93)/.07) for j in range(1, Q+1) for i in range(c)]; f2 = [(0, 1+i, 1+(i+1) % c) for i in range(c)]+[(1+(j-1)*c+i, 1+j*c+i, 1+j*c+(i+1) % c, 1+(j-1)*c+(i+1) % c) for j in range(1, Q) for i in range(c)]
    w = bpy.data.meshes.new(name+'水'); w.from_pydata(v2, [], f2); w.shade_smooth(); q = D.new(name+'水', w); U.S().collection.objects.link(q); q.location = (loc[0], loc[1], loc[2]+lv); par.append(q); s = Sh(name+'水'); L = s.nt.links
    sp = s.N.new('ShaderNodeSeparateXYZ'); L.new(s.uv.outputs['Object'], sp.inputs[0]); r = s.f('SQRT', s.add(s.f('POWER', sp.outputs[0], 2.), s.f('POWER', sp.outputs[1], 2.))); h = s.mul(s.noise(30, 2, .5, 1.), .05)
    for t0, amp in hits:
        T = s.val([(0, -t0), (dur, dur-t0)]); A = s.val([(max(0, t0-.05), 0.), (t0+.03, amp), (t0+.7, amp*.55), (t0+2.4, 0.)]); reach = s.ss(s.add(r, s.mul(T, .16)), rad-.004, rad+.004); h = s.add(h, s.mul(s.mul(A, reach), s.f('SINE', s.add(s.mul(r, 1150.), s.mul(T, 52.)))))
    b = s.N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .00045; b.inputs['Strength'].default_value = 1.; s.set(b.inputs['Height'], h); p = s.N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.022, .008, .003, 1); p.inputs['Roughness'].default_value = .035; p.inputs['IOR'].default_value = 1.34; L.new(b.outputs[0], p.inputs['Normal']); L.new(p.outputs[0], s.out.inputs[0]); w.materials.append(s.m)
    rn = random.Random(8); bm = U.mat('咖啡泡', (.16, .075, .03), .12); bm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .55; vs = []; fs = []
    for _ in range(90):
        an = rn.gauss(2.2, .5); d = rad-.0008-abs(rn.gauss(0, .0022)); br = .0003+.0009*rn.random()**3; o0 = len(vs)
        for u in range(5):
            for v in range(10): x = u/4*math.pi/2; y = v/10*2*math.pi; vs.append((d*math.cos(an)+br*math.cos(x)*math.cos(y), d*math.sin(an)+br*math.cos(x)*math.sin(y), br*math.sin(x)*.8))
        fs += [(o0+u*10+v, o0+u*10+(v+1) % 10, o0+(u+1)*10+(v+1) % 10, o0+(u+1)*10+v) for u in range(4) for v in range(10)]
    me = bpy.data.meshes.new('咖啡泡'); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(bm); o = D.new('咖啡泡', me); U.S().collection.objects.link(o); o.location = q.location; par.append(o)
    if steam:
        me = bpy.data.meshes.new('热气'); X, Z = .045, .20; vs = [(x*X, y*X, z*Z) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)]; me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o = D.new('热气', me); U.S().collection.objects.link(o); o.location = q.location+Vector((0, 0, .001)); par.append(o)
        g = Sh('热气'); L = g.nt.links; sp = g.N.new('ShaderNodeSeparateXYZ'); L.new(g.uv.outputs['Object'], sp.inputs[0]); T = g.clock(0, dur); z = sp.outputs[2]; cb = g.N.new('ShaderNodeCombineXYZ'); g.set(cb.inputs[0], g.mul(sp.outputs[0], 1.)); g.set(cb.inputs[1], sp.outputs[1]); g.set(cb.inputs[2], g.sub(g.mul(z, .16), g.mul(T, .014)))
        n = g.N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; L.new(cb.outputs[0], n.inputs['Vector']); g.set(n.inputs['W'], g.mul(T, .22)); n.inputs['Scale'].default_value = 17; n.inputs['Detail'].default_value = 1.6; n.inputs['Roughness'].default_value = .4; n.inputs['Distortion'].default_value = .7
        rr = g.f('SQRT', g.add(g.f('POWER', sp.outputs[0], 2.), g.f('POWER', sp.outputs[1], 2.))); de = g.mul(g.mul(g.ss(n.outputs[0], .42, .82), g.ss(rr, .034, .002)), g.mul(g.ss(z, .0, .02), g.ss(z, .115, .015)))
        v = g.N.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (1, 1, 1, 1); v.inputs['Anisotropy'].default_value = .5; g.set(v.inputs['Density'], g.mul(de, 19.*steam)); L.new(v.outputs[0], g.out.inputs['Volume']); me.materials.append(g.m)
    for o in par: adopt(o, body())
    return par[0]
def hang(b, land, dur, rest, fast=3.0, slow=.75, sway=.28):
    """render script"""
    dt = .1; n = int(land/dt)+1; z = rest[2]; Z = [(land, z)]
    for k in range(1, n+1):
        t = land-k*dt; q = land-t; v = slow+(fast-slow)*U.smooth((q-1.5)/1.8); z = min(z+v*dt, 31.); Z.append((max(t, 0), z))
    b.rotation_mode = 'XYZ'; r0 = b.rotation_euler.copy()
    for t, z in sorted(Z)+[(land+.06, rest[2]-.05), (land+.2, rest[2]), (dur+1, rest[2])]:
        q = max(0., land-t); a = sway*min(1, q/2.5+.0)*(.35+.65*min(1, q/8)); ph = 2*math.pi*(t-land)/5.6
        b.location = (rest[0]+a*math.sin(ph), rest[1]+.7*a*math.sin(ph*.83), z); b.rotation_euler = (r0[0], r0[1], r0[2]+math.radians(2.2*a*math.sin(ph*.6))); b.keyframe_insert('location', frame=U.fr(t)); b.keyframe_insert('rotation_euler', frame=U.fr(t))
    for p in ('location', 'rotation_euler'):
        for c in U.curves(b, p):
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
def landed_lamps(land):
    """render script"""
    b = D['吊着的集装箱']; bx = D['吊箱']; bpy.context.view_layer.update(); mw = b.matrix_world.inverted() @ bx.matrix_world; P = [mw @ Vector(v) for v in bx.bound_box]; top = max(p.z for p in P); vs = [mw @ v.co for v in bx.data.vertices]; up = [v for v in vs if v.z > top-.4]; far = max(up, key=lambda v: v.xy.length); m = Sh('吊具灯'); e = m.N.new('ShaderNodeEmission'); mx = m.N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (1, .42, .07, 1); mx.inputs[7].default_value = (1, .42, .07, 1)
    m.set(mx.inputs[0], m.val([(land+.10, 0.), (land+.14, 1.)])); m.nt.links.new(mx.outputs[2], e.inputs[0]); e.inputs[1].default_value = 40.; m.nt.links.new(e.outputs[0], m.out.inputs[0]); n = 10; r = .30; V = [(r*math.sin(math.pi*j/6)*math.cos(2*math.pi*i/n), r*math.sin(math.pi*j/6)*math.sin(2*math.pi*i/n), r*math.cos(math.pi*j/6)) for j in range(7) for i in range(n)]; F = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(6) for i in range(n)]
    for sg in (1, -1):
        me = bpy.data.meshes.new('吊具灯'); me.from_pydata(V, [], F); me.materials.append(m.m); o = D.new('吊具灯', me); U.S().collection.objects.link(o); o.parent = b; o.location = (sg*far.x*(.9 if sg > 0 else .55), sg*far.y*(.9 if sg > 0 else .55), top+(.25 if sg > 0 else 2.1))
def focus(cam, keys, dur, stop=None):
    """render script"""
    cd = cam.data; ad = cd.animation_data
    if ad and ad.action:
        for la in ad.action.layers:
            for st in la.strips:
                for bag in st.channelbags:
                    for fc in [q for q in bag.fcurves if q.data_path == 'dof.focus_distance']: bag.fcurves.remove(fc)
    sc = U.S(); now = sc.frame_current; P = lambda o: o.matrix_world.translation if hasattr(o, 'matrix_world') else Vector(o)
    for f in range(1, round(dur*30)+2):
        sc.frame_set(f); t = (f-1)/30; m = cam.matrix_world.inverted(); d = [1/max(.08, -(m @ P(o)).z) for _, o in keys]; T = [k[0] for k in keys]
        if t <= T[0]: v = d[0]
        elif t >= T[-1]: v = d[-1]
        else: i = next(i for i in range(len(T)-1) if T[i+1] >= t); v = d[i]+(d[i+1]-d[i])*U.smooth((t-T[i])/(T[i+1]-T[i]))
        if stop: cd.dof.aperture_fstop = float(np.interp(t, *zip(*stop))); cd.dof.keyframe_insert('aperture_fstop', frame=f)
        cd.dof.focus_distance = 1/max(v, 1e-4); cd.dof.keyframe_insert('focus_distance', frame=f)
    sc.frame_set(now)
def jolt(cam, hits, dur):
    """render script"""
    for f in range(1, round(dur*30)+2):
        t = (f-1)/30; z = x = 0.
        for h, a, fq, dm in hits:
            if 0 <= t-h < 7/dm: q = t-h; e = a*math.exp(-dm*q); z += e*math.sin(2*math.pi*fq*q); x += .5*e*math.sin(2*math.pi*fq*.8*q+.6)-.5*e*math.sin(.6)*math.exp(-30*q)
        cam.delta_location = (x, 0, -z); cam.keyframe_insert('delta_location', frame=f)
def port(shift, keys, truck=True):
    """render script"""
    e = D.new('桥吊挪近', None); U.S().collection.objects.link(e); names = ['桥吊2_架', '桥吊2_灯', '桥吊2_红灯', '吊着的集装箱']+[o.name for o in D if o.name.startswith(('桥吊灯2_', '桥吊补2_'))]
    for n in names:
        if n in D and D[n].parent is None: D[n].parent = e
    for o in bpy.data.collections['码头'].objects:
        if o.name.startswith('垛箱') and o.matrix_world.translation.x > -13 and o.matrix_world.translation.y > 147: o.hide_render = True
    e.location = shift; b = D['吊着的集装箱']; b.animation_data_clear(); hang(b, *keys) if isinstance(keys, tuple) else U.key(b, 'location', keys, 'BEZIER'); keys = [(keys[0], keys[2]), (keys[0]+9, keys[2])] if isinstance(keys, tuple) else keys
    if truck:
        a = D['吊箱'].matrix_world.to_3x3(); bb = [Vector(v) for v in D['吊箱'].bound_box]; ax = max((bb[4]-bb[0], bb[3]-bb[0], bb[1]-bb[0]), key=lambda v: (a @ v).length); q = a @ ax; ang = math.atan2(q.y, q.x)
        t = D.new('拖车', None); U.S().collection.objects.link(t); t.parent = e; t.location = (keys[-1][1][0], keys[-1][1][1], 0); t.rotation_euler = (0, 0, ang)
        def bx(n, x, y, z, sx, sy, sz, m):
            vs = [(x+i*sx/2, y+j*sy/2, z+k*sz/2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; me = bpy.data.meshes.new(n); me.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(m); o = D.new(n, me); U.S().collection.objects.link(o); o.parent = t; return o
        st = U.mat('拖车钢', (.03, .03, .035), .6); wh = U.mat('车头漆', (.55, .57, .6), .35, coat=.4); gl = U.mat('车头玻璃', (.01, .012, .015), .08); ru = U.mat('拖车胎', (.012, .012, .012), .9); hl = U.mat('车头大灯', (1, .9, .75), emit=60.); tl = U.mat('拖车尾灯', (1, .03, .01), emit=25.)
        bx('拖车梁', 0, 0, .72, 12.4, 1.0, .3, st); bx('车头', 8.6, 0, 1.95, 2.3, 2.45, 2.5, wh); bx('车头窗', 9.78, 0, 2.45, .06, 2.1, .8, gl); bx('车头窗侧', 9.1, 0, 2.45, .8, 2.5, .7, gl); bx('车头底', 7.6, 0, .75, 5., 1., .4, st)
        for x in (-5.2, -3.9, 5.9, 7.1, 9.2):
            for y in (-1.05, 1.05): bx('胎', x, y, .5, .95, .3, 1., ru)
        for y in (-.9, .9): bx('大灯', 9.8, y, 1.0, .06, .3, .2, hl); bx('尾灯', -6.25, y, .75, .06, .25, .15, tl)
        la = keys[0][0] if len(keys) == 2 else keys[-2][0]
        U.key(t, 'location', [(0, (*t.location[:2], .10)), (la-.03, (*t.location[:2], .10)), (la+.12, (*t.location[:2], -.05)), (la+.4, (*t.location[:2], .03)), (la+.75, (*t.location[:2], 0.))], 'SINE')
    return e
