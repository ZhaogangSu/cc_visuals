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

def fog(sh, T, clock_keys):
    """render script"""
    x, z = sh.xz(); n = sh.add(sh.mul(sh.noise(5.5, 4), .16), sh.mul(sh.noise(38., 2, seed=2.), .035)); R = sh.val(clock_keys, 'BEZIER'); F = None
    for cx, cz, k in ((-.41, 1.15, 1.), (.43, 1.13, .82)):
        r = sh.f('SQRT', sh.add(sh.f('POWER', sh.sub(x, cx), 2.), sh.f('POWER', sh.mul(sh.sub(z, cz), 1.35), 2.))); f = sh.ss(sh.sub(sh.add(r, n), .1), sh.sub(sh.mul(R, k), .16), sh.mul(R, k), 1., 0.); F = f if F is None else sh.max(F, f)
    low = sh.ss(sh.add(z, sh.mul(n, .5)), 1.10, sh.add(1.16, sh.mul(R, .12)), .55, 0.); return sh.max(F, sh.mul(low, sh.ss(R, 0., .3)))

BREATH = [(6.8, 0.), (9., .16), (13., .27), (17., .36), (19.2, .62), (22., .95), (30., 1.1)]
def breath_keys(t0, dur):
    f = lambda T: float(np.interp(T, *zip(*BREATH))); return [(0, f(t0))]+[(T-t0, v) for T, v in BREATH if t0 < T < t0+dur]+[(dur, f(t0+dur))]

def breath_glass(t0, dur, letters=(), wiped=(), dense=.62, glow=.7, melt=None):
    """render script"""
    s = Sh('车里的哈气'); t = s.clock(0, dur); F = s.mul(fog(s, t, breath_keys(t0, dur)), dense); gr = s.add(s.mul(s.noise(90, 4), .2), -.1); M = 0.; halo = 0.; rim = 0.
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
def cabin_lights(level, head=None):
    """render script"""
    for n, e in (('L_INT_DOME', 5.), ('L_INT_DOME_REAR', 3.), ('L_INT_DOOR_FL', 1.2), ('L_INT_DOOR_FR', 1.2)): U.key(D[n].data, 'energy', [(t, e*v) for t, v in level], 'SINE')
    if head: control('近光', head, 'LINEAR')
def rosary(hits, dur):
    p = pivot('念珠轴', (0., 1.207, 1.318), 'INT_BODY_ROSARY')
    for f in range(1, round(dur*30)+2, 2):
        t = (f-1)/30; a = .9*math.sin(t*3.9)+.5*math.sin(t*2.7+1); b = .5*math.sin(t*4.3+2)
        for (h, ax, amp) in hits:
            if t >= h: s = amp*math.exp(-.55*(t-h))*math.sin(2*math.pi*1.12*(t-h)); a, b = (a+s, b+.3*s) if ax == 'x' else (a+.3*s, b+s)
        p.rotation_euler = (math.radians(a), math.radians(b), 0); p.keyframe_insert('rotation_euler', frame=f)
    return p
def cup(loc, hits, dur):
    """render script"""
    prof = [(.0, .002), (.026, .002), (.027, 0), (.029, .001), (.0385, .088), (.0400, .0905), (.0395, .0925), (.0378, .0915), (.0375, .088), (.0355, .070)]; n = 48; vs = []; fs = []
    for r, z in prof: vs += [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z) for i in range(n)]
    for k in range(len(prof)-1): fs += [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for i in range(n)]
    me = bpy.data.meshes.new('纸杯'); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(U.mat('纸杯纸', (.72, .70, .66), .7)); o = D.new('纸杯', me); U.S().collection.objects.link(o); o.location = loc; adopt(o, body())
    c = 72; R = 14; v2 = [(0, 0, 0)]+[(.0362*k/R*math.cos(2*math.pi*i/c), .0362*k/R*math.sin(2*math.pi*i/c), 0) for k in range(1, R+1) for i in range(c)]; f2 = [(0, 1+i, 1+(i+1) % c) for i in range(c)]+[(1+(k-1)*c+i, 1+k*c+i, 1+k*c+(i+1) % c, 1+(k-1)*c+(i+1) % c) for k in range(1, R) for i in range(c)]
    w = bpy.data.meshes.new('杯里的水'); w.from_pydata(v2, [], f2); w.shade_smooth(); q = D.new('杯里的水', w); U.S().collection.objects.link(q); q.location = (loc[0], loc[1], loc[2]+.079); s = Sh('杯水'); L = s.nt.links
    sp = s.N.new('ShaderNodeSeparateXYZ'); L.new(s.uv.outputs['Object'], sp.inputs[0]); r = s.f('SQRT', s.add(s.f('POWER', sp.outputs[0], 2.), s.f('POWER', sp.outputs[1], 2.))); h = 0.
    for t0, a in hits:
        q1 = s.val([(0, -t0), (dur, dur-t0)]); amp = s.val([(max(0, t0-.04), 0.), (t0, a), (t0+2.6, 0.)], 'SINE'); h = s.add(h, s.mul(amp, s.f('SINE', s.sub(s.mul(r, 900.), s.mul(q1, 26.)))))
    b = s.N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .0012; b.inputs['Strength'].default_value = 1.; s.set(b.inputs['Height'], h); p = s.N.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (.025, .012, .006, 1); p.inputs['Roughness'].default_value = .03; p.inputs['IOR'].default_value = 1.33; L.new(b.outputs[0], p.inputs['Normal']); L.new(p.outputs[0], s.out.inputs[0]); w.materials.append(s.m); adopt(q, body()); return o, q
def port(shift, keys):
    """render script"""
    e = D.new('桥吊挪近', None); U.S().collection.objects.link(e); names = ['桥吊2_架', '桥吊2_灯', '桥吊2_红灯', '吊着的集装箱']+[o.name for o in D if o.name.startswith(('桥吊灯2_', '桥吊补2_'))]
    for n in names:
        if n in D and D[n].parent is None: D[n].parent = e
    for o in bpy.data.collections['码头'].objects:
        if o.name.startswith('垛箱') and o.matrix_world.translation.x > -13 and o.matrix_world.translation.y > 147: o.hide_render = True
    e.location = shift; b = D['吊着的集装箱']; b.animation_data_clear(); U.key(b, 'location', keys, 'BEZIER'); return e
