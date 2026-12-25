"""render script"""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix
ASSET = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'yard')
ICE = (.74, .90, 1.); WARM = (1., .84, .62)
D = bpy.data
S = lambda: bpy.context.scene
X0, X1, Y0, Y1 = -20.4, 20.4, -14., 52.4

class G:
    """render script"""
    def __init__(s, nt): s.nt = nt; s.n = nt.nodes; s.L = nt.links.new
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L(v, sock)
        elif v is not None: sock.default_value = v
    def m(s, op, a, b=None, c=None, clamp=False):
        x = s.n.new('ShaderNodeMath'); x.operation = op; x.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None: s.set(x.inputs[i], v)
        return x.outputs[0]
    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def mx(s, a, b): return s.m('MAXIMUM', a, b)
    def ss(s, v, a, b, lo=0., hi=1.):
        x = s.n.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'
        for k, q in (('Value', v), ('From Min', a), ('From Max', b), ('To Min', lo), ('To Max', hi)): s.set(x.inputs[k], q)
        return x.outputs[0]
    def lin(s, v, a, b, lo=0., hi=1.):
        x = s.n.new('ShaderNodeMapRange')
        for k, q in (('Value', v), ('From Min', a), ('From Max', b), ('To Min', lo), ('To Max', hi)): s.set(x.inputs[k], q)
        return x.outputs[0]
    def noise(s, vec, scale, detail=3., rough=.55, dim='3D', w=None):
        x = s.n.new('ShaderNodeTexNoise'); x.noise_dimensions = dim
        if vec is not None: s.L(vec, x.inputs['Vector'])
        x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough
        if w is not None: s.set(x.inputs['W'], w)
        return x.outputs[0]
    def mix(s, f, a, b):
        x = s.n.new('ShaderNodeMix'); x.data_type = 'RGBA'; s.set(x.inputs[0], f)
        for i, v in ((6, a), (7, b)): s.set(x.inputs[i], (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v)
        return x.outputs[2]
    def fmix(s, f, a, b):
        x = s.n.new('ShaderNodeMix'); x.data_type = 'FLOAT'
        for i, v in ((0, f), (2, a), (3, b)): s.set(x.inputs[i], v)
        return x.outputs[0]
    def bump(s, h, dist, strength=1., normal=None):
        x = s.n.new('ShaderNodeBump'); s.set(x.inputs['Height'], h); s.set(x.inputs['Distance'], dist); s.set(x.inputs['Strength'], strength)
        if normal is not None: s.L(normal, x.inputs['Normal'])
        return x.outputs[0]
    def attr(s, name):
        x = s.n.new('ShaderNodeAttribute'); x.attribute_name = name; return x
    def sep(s, v):
        x = s.n.new('ShaderNodeSeparateXYZ'); s.L(v, x.inputs[0]); return x.outputs
    def geo(s): return s.n.new('ShaderNodeNewGeometry')
    def clock(s, rate=1.):
        """render script"""
        x = s.n.new('ShaderNodeValue'); d = x.outputs[0].driver_add('default_value').driver; d.expression = f'frame*{rate/30:.6f}'; return x.outputs[0]

def coll():
    c = D.collections.get('院子加工')
    if not c: c = D.collections.new('院子加工'); S().collection.children.link(c)
    return c
def obj(name, me, mats=(), co=None):
    for m in mats: me.materials.append(m)
    o = D.objects.new(name, me); (co or coll()).objects.link(o); return o
def ghost(o):
    """render script"""
    for a in ('visible_diffuse', 'visible_glossy', 'visible_volume_scatter', 'visible_shadow'): setattr(o, a, False)
    return o
def grid_mesh(name, xs, ys, z, smooth=True):
    H, W = z.shape; me = D.meshes.new(name); me.vertices.add(W*H); p = np.empty((H, W, 3), np.float32); p[..., 0] = xs[None, :]; p[..., 1] = ys[:, None]; p[..., 2] = z
    i = (np.arange(H-1)[:, None]*W+np.arange(W-1)[None, :]).ravel(); q = np.stack([i, i+1, i+W+1, i+W], 1).astype(np.int32); return _fill(me, p, q, smooth)
def _fill(me, p, q, smooth=True):
    if len(me.vertices) == 0: me.vertices.add(p.size//3)
    me.vertices.foreach_set('co', p.astype(np.float32).ravel()); n = len(q); me.loops.add(n*4); me.loops.foreach_set('vertex_index', q.ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32)*4); me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    return me
def fattr(me, name, a):
    x = me.attributes.get(name) or me.attributes.new(name, 'FLOAT_COLOR', 'POINT'); x.data.foreach_set('color', a.astype(np.float32).ravel())
def sstep(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def fix_bumps():
    """render script"""
    k = 0
    for m in D.materials:
        if not m.node_tree: continue
        for n in list(m.node_tree.nodes):
            if n.type != 'BUMP': continue
            f, h = n.inputs['Filter Width'], n.inputs['Height']
            if f.is_linked and not h.is_linked:
                s = f.links[0].from_socket; m.node_tree.links.remove(f.links[0]); f.default_value = .1; m.node_tree.links.new(s, h); k += 1
    return k

class Field:
    def __init__(s, c):
        s.c = c; s.W = int(round((X1-X0)/c))+1; s.H = int(round((Y1-Y0)/c))+1; s.x = X0+np.arange(s.W)*c; s.y = Y0+np.arange(s.H)*c
        z = lambda: np.zeros((s.H, s.W), np.float32)
        s.rut, s.ridge, s.u, s.v, s.old, s.lane = z(), z(), z(), z(), z(), z(); s.foot = z()
    def noise(s, cell, seed, octv=4, gain=.5):
        out = 0.; tot = 0.; a = 1.
        for k in range(octv):
            c = cell/2**k
            if c < s.c*2: break
            r = np.random.RandomState(seed+k*13); g = r.rand(int((Y1-Y0)/c)+4, int((X1-X0)/c)+4).astype(np.float32)
            u, v = (s.x-X0)/c, (s.y-Y0)/c; iu, iv = u.astype(int), v.astype(int); fu, fv = (u-iu).astype(np.float32), (v-iv).astype(np.float32); fu = fu*fu*(3-2*fu); fv = (fv*fv*(3-2*fv))[:, None]
            A = g[:, iu]*(1-fu)+g[:, iu+1]*fu; out = out+a*(A[iv]*(1-fv)+A[iv+1]*fv); tot += a; a *= gain
        return out/tot
    def blur(s, a, rad):
        r = max(1, int(round(rad/s.c/1.7)))
        for ax in (0, 1):
            for _ in range(3):
                n = 2*r+1; p = np.pad(a, [(r+1, r) if i == ax else (0, 0) for i in (0, 1)], mode='edge'); q = np.cumsum(p, axis=ax, dtype=np.float64)
                a = ((q[n:]-q[:-n]) if ax == 0 else (q[:, n:]-q[:, :-n])).astype(np.float32)/n
        return a
    def sample(s, a, px, py):
        u = np.clip((px-X0)/s.c, 0, s.W-1.001); v = np.clip((py-Y0)/s.c, 0, s.H-1.001); i, j = u.astype(int), v.astype(int); fu, fv = u-i, v-j
        return (a[j, i]*(1-fu)+a[j, i+1]*fu)*(1-fv)+(a[j+1, i]*(1-fu)+a[j+1, i+1]*fu)*fv
    def near(s, a, px, py):
        return a[np.clip(np.rint((py-Y0)/s.c).astype(int), 0, s.H-1), np.clip(np.rint((px-X0)/s.c).astype(int), 0, s.W-1)]
    def track(s, pts, gauge=.80, half=.115, press=1., seed=0, wob=.05):
        """render script"""
        P = np.array(pts, float); P = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
        for i in range(1, len(P)-2):
            t = np.linspace(0, 1, 40, endpoint=False)[:, None]; a, b, c, d = P[i-1:i+3]
            out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        C = np.vstack(out); r = np.random.RandomState(seed); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; ds = s.c*1.5; q = np.arange(0, L[-1], ds)
        C = np.stack([np.interp(q, L, C[:, 0]), np.interp(q, L, C[:, 1])], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-9; N = np.stack([-T[:, 1], T[:, 0]], 1)
        C = C+N*(wob*np.sin(q*.55+r.rand()*6)+wob*.6*np.sin(q*1.37+r.rand()*6))[:, None]
        k = int(math.ceil(.34/s.c)); oy, ox = np.mgrid[-k:k+1, -k:k+1]; ox, oy = ox.ravel(), oy.ravel()
        nu, sm = q/.42, np.random.RandomState(seed+5).rand(int(q[-1]/.42)+3); jag = sm[nu.astype(int)]*(1-nu % 1)+sm[nu.astype(int)+1]*(nu % 1)
        for sg in (-1, 1):
            A = C+N*sg*gauge; ci, cj = np.rint((A[:, 0]-X0)/s.c).astype(int), np.rint((A[:, 1]-Y0)/s.c).astype(int)
            I, J = ci[:, None]+ox, cj[:, None]+oy; dx, dy = X0+I*s.c-A[:, 0:1], Y0+J*s.c-A[:, 1:2]
            al = dx*T[:, 0:1]+dy*T[:, 1:2]; ac = dx*N[:, 0:1]+dy*N[:, 1:2]; ok = (abs(al) <= ds*.75) & (abs(ac) < .32) & (I >= 0) & (I < s.W) & (J >= 0) & (J < s.H)
            I, J, ac, al = I[ok], J[ok], ac[ok], (q[:, None]+al)[ok]; jg = np.broadcast_to(jag[:, None], ok.shape)[ok]
            w = press*(1-sstep(abs(ac), half*.86, half*1.12)); e = press*np.exp(-((abs(ac)-half-.055)/.042)**2)*(.25+1.1*jg)
            s.ridge[J, I] = np.maximum(s.ridge[J, I]*(1-w), e*(1-w)); s.rut[J, I] = np.maximum(s.rut[J, I]*(1-.55*w), w)
            on = w > .02; s.u[J[on], I[on]] = ac[on]/half; s.v[J[on], I[on]] = al[on]+r.rand()*9
        I, J = np.rint((C[:, 0]-X0)/s.c).astype(int), np.rint((C[:, 1]-Y0)/s.c).astype(int); ok = (I >= 0) & (I < s.W) & (J >= 0) & (J < s.H); s.lane[J[ok], I[ok]] += press
    def steps(s, pts, seed=0, stride=.72):
        """render script"""
        P = np.array(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; r = np.random.RandomState(seed); d, sd = .2, 1
        k = int(.24/s.c)+1; oy, ox = np.mgrid[-k:k+1, -k:k+1]
        while d < L[-1]:
            i = min(np.searchsorted(L, d, 'right')-1, len(P)-2); t = (P[i+1]-P[i])/(L[i+1]-L[i]); c = P[i]+t*(d-L[i]); a = math.atan2(t[1], t[0])+sd*.13+r.randn()*.06; n = np.array([-t[1], t[0]]); c = c+n*sd*.10+r.randn(2)*.02
            ci, cj = int(round((c[0]-X0)/s.c)), int(round((c[1]-Y0)/s.c)); I, J = ci+ox, cj+oy; dx, dy = X0+I*s.c-c[0], Y0+J*s.c-c[1]; f = dx*math.cos(a)+dy*math.sin(a); g = -dx*math.sin(a)+dy*math.cos(a)
            sole = np.sqrt(((f-.05)/.10)**2+(g/.052)**2); heel = np.sqrt(((f+.095)/.045)**2+(g/.04)**2); w = 1-sstep(np.minimum(sole, heel), .75, 1.2); e = np.exp(-((np.minimum(sole, heel)-1.45)/.3)**2)*.35
            if ci-k > 0 and cj-k > 0 and ci+k < s.W and cj+k < s.H: s.foot[J, I] = np.maximum(s.foot[J, I], w); s.ridge[J, I] = np.maximum(s.ridge[J, I], e)
            d += stride*(1+r.randn()*.06); sd = -sd

def _old(me):
    n = len(me.vertices); p = np.empty(n*3, np.float32); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3); c = np.zeros((n, 4), np.float32); a = me.color_attributes.get('地')
    if a: a.data.foreach_get('color', c.ravel()) if False else None; b = np.empty(n*4, np.float32); a.data.foreach_get('color', b); c = b.reshape(-1, 4)
    W = int(np.nonzero(np.abs(np.diff(p[:, 1])) > 1e-3)[0][0])+1; return p, c, W, n//W

def _img(name, color=False):
    i = D.images.load(os.path.join(ASSET, name), check_existing=True); i.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; return i
def _height(name):
    """render script"""
    i = _img(name); w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., 0]; i.buffers_free()
    f = max(1, w//1024); a = a[:h//f*f, :w//f*f].reshape(h//f, f, w//f, f).mean((1, 3)); lo, hi = np.percentile(a, (1, 99)); return np.clip((a-lo)/(hi-lo), -.15, 1.15), float(lo), float(hi)
def _tex(a, u, v):
    h, w = a.shape; u = (u % 1)*w-.5; v = (v % 1)*h-.5; i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32); fu, fv = u-i, v-j; i0, i1, j0, j1 = i % w, (i+1) % w, j % h, (j+1) % h
    return ((a[j0, i0]*(1-fu)+a[j0, i1]*fu)*(1-fv)+(a[j1, i0]*(1-fu)+a[j1, i1]*fu)*fv).astype(np.float32)
MAPS = {'snow_02': ((2.0, 0., 0., 0.), (2.7, .65, .37, .71)), 'snow_03': ((1.9, .2, .13, .4), (2.45, -1.0, .61, .08))}
def _uv(x, y, M): s, a, ox, oy = M; c, n = math.cos(a)/s, math.sin(a)/s; return x*c-y*n+ox, x*n+y*c+oy

def ground(level, patch, cell=None):
    near = level == 'near'; F = Field(cell or (.02 if near else .05)); names = ('院子地', '院子左', '院子右', '院子后', '大道近'); obs = [D.objects[n] for n in names if D.objects.get(n)]
    Z = np.zeros((F.H, F.W), np.float32); B = Z.copy(); old = {}
    for o in obs:
        p, c, W, H = _old(o.data); old[o.name] = (p, c, W, H); x, y = p[:W, 0], p[::W, 1]; z = p[:, 2].reshape(H, W); b = c[:, 2].reshape(H, W)
        i0, i1 = np.searchsorted(F.x, x[0]-F.c*.6), np.searchsorted(F.x, x[-1]+F.c*.6); j0, j1 = np.searchsorted(F.y, y[0]-F.c*.6), np.searchsorted(F.y, y[-1]+F.c*.6)
        u = np.clip((F.x[i0:i1]-x[0])/(x[-1]-x[0])*(W-1), 0, W-1.001); v = np.clip((F.y[j0:j1]-y[0])/(y[-1]-y[0])*(H-1), 0, H-1.001); iu, iv = u.astype(int), v.astype(int); fu, fv = u-iu, (v-iv)[:, None]
        for src, dst in ((z, Z), (b, B)): A = src[:, iu]*(1-fu)+src[:, iu+1]*fu; dst[j0:j1, i0:i1] = A[iv]*(1-fv)+A[iv+1]*fv
    YY = F.y[:, None].astype(np.float32); XX = F.x[None, :].astype(np.float32)

    A = [(0, -1.5), (0, 3), (-1.2, 8), (-4, 13), (-7.4, 16.6), (-9.9, 20.4), (-10.9, 27), (-11., 36), (-10.6, 45)]
    Bt = [(.2, -1.5), (.3, 4), (1.4, 8.8), (3.4, 13), (7., 16), (10.8, 17.6), (12.2, 21), (12.3, 28), (12.2, 37), (11.8, 47)]
    for k, t in enumerate((((-20.4, -8.9), (0, -8.7), (20.4, -9.0)), ((-20.4, -8.5), (0, -9.0), (20.4, -8.6)), ((-20.4, -6.3), (0, -6.5), (20.4, -6.2)), ((-20.4, -6.6), (0, -6.2), (20.4, -6.6)))): F.track(t, press=.75, seed=70+k)
    F.track([(20.4, -6.4), (9, -6.3), (4., -5.2), (1.1, -2.6), (.25, 1), (.3, 5)], press=.6, seed=60)
    F.track([(p[0]+.45, p[1]) for p in A], press=.5, seed=1); F.track([(p[0]-.5, p[1]+.3) for p in Bt], press=.5, seed=2)
    F.track([(-.1, -1.5), (-.2, 5), (-1.9, 9.8), (-5.6, 13.6), (-10.5, 15.6), (-18, 16.2)], press=.65, seed=3); F.track([(-11.5, 18.4), (-6, 17.5), (0, 17.7), (5.5, 16.3), (10.5, 16.9), (13, 14)], press=.6, seed=4)
    F.track([(-.3, 0), (-.4, 7), (-.1, 13), (.35, 19)], press=.7, seed=5); F.track([(.1, 1), (.9, 6), (2.9, 10), (5.2, 12.8)], press=.75, seed=6)
    F.track(A, press=.9, seed=7); F.track(Bt, press=.9, seed=8, gauge=.86, half=.135)
    F.track([(-20.4, -5.9), (-9, -6.1), (-4.2, -5.4), (-1.1, -3.1), (-.05, -.4), (0, 2.45)], press=1., seed=9, wob=.012)
    F.steps([(1.6, 1.), (2.2, 4.5), (4.6, 7.4), (7.2, 9.6)], 1); F.steps([(-1.8, 3.2), (-3.6, 7.5), (-5.8, 12), (-6.2, 18.6)], 2); F.steps([(-6.4, 18.8), (-3.6, 19.8), (.6, 19.2), (4., 20.3), (6.8, 18.1)], 3); F.steps([(-1.6, 1.2), (-4.4, 1.6), (-7.2, 1.3)], 4)
    lane = np.clip(F.blur(np.minimum(F.lane, 2)/F.c*.35, .85), 0, 1.4)

    n1 = F.noise(4.6, 3, 5); n2 = F.noise(.9, 11, 5); n3 = F.noise(.22, 23, 3); n4 = F.noise(1.7, 57, 3)
    s = .62+1.5*(n1-.5)+.6*(n2-.5)+.2*(n3-.5)-.50*lane+.30*np.exp(-np.maximum(YY-.05, 0)/1.6)*(YY > 0)+.32*sstep(np.abs(XX), 11.5, 18)+.22*sstep(YY, 17, 21)
    s = np.where(YY < -1.6, .34+1.5*(n1-.5)+.7*(n2-.5)-.7*np.exp(-((YY+7.6)/2.2)**4)+.35*sstep(YY, -4.6, -3.2), s); s = np.clip(s, 0, 1).astype(np.float32)
    churn = np.clip(sstep(lane+.9*(n4-.5)+.25*(n3-.5), .10, .62)+F.ridge+.35*F.foot+.8*sstep(n4, .62, .74), 0, 1).astype(np.float32); layb = sstep(n4+.35*(n3-.5), .44, .56).astype(np.float32)
    keep = np.ones_like(s)
    if patch:
        a0, b0, a1, b1 = patch; d = np.minimum(np.minimum(XX-a0, a1-XX), np.minimum(YY-b0, b1-YY)); keep = (1-sstep(d, -.1, .5)).astype(np.float32); F.rut *= keep; F.ridge *= keep; F.foot *= keep; churn = churn*keep; s = s*keep+.6*(1-keep)

    hs = {}
    for k in MAPS:
        a = _height(k+'_displacement.jpg')[0]; g = [_tex(a, *_uv(XX, YY, M)) for M in MAPS[k]]; hs[k] = g[0]*(1-layb)+g[1]*layb
    td = _height('tread_displacement.jpg')[0]; ht = _tex(td, .49+.41*np.clip(F.u, -1.15, 1.15), F.v/1.08)
    h = hs['snow_02']*(1-churn)+hs['snow_03']*churn; h = h*(1-F.rut)+ht*F.rut
    wet = np.clip(.22*F.rut+.36*lane*(.4+1.2*n1)+.30*(n2-.45)+.55*np.clip(B, 0, 1), 0, 1).astype(np.float32); wet *= keep
    pool = sstep(wet-h, 0., .10)
    base = F.blur(Z, .45); w = sstep(YY, -.2, 1.2)*np.ones_like(XX); base = Z*(1-w)+base*w
    car = np.exp(-np.maximum(np.abs(XX)-1.15, 0)**2/.16)*sstep(YY, -1.2, -.3)*(1-sstep(YY, 3.2, 4.6)); base = base*(1-car)-.004*car
    body = sstep(s, .12, .62)
    rel = (hs['snow_02']-.5)*.050*(1-churn)*(.25+.75*body)+(hs['snow_03']-.35)*.062*churn*(.35+.65*np.clip(s+F.ridge, 0, 1)); rel = rel*(1-F.rut)+(ht-.62)*.030*F.rut
    z = base+keep*(.034*body*(1-.75*churn)*(1-F.rut)+rel+F.ridge*(.018+.05*np.clip(hs['snow_03'], 0, 1))*(1-F.rut)-.006*F.rut-.026*F.foot*body)
    lev = base+((wet-.35)*.062*churn)*(1-F.rut)+(wet-.62)*.030*F.rut-.006*F.rut; z = np.where(pool > .5, np.maximum(z, np.minimum(lev, z+.02)), z).astype(np.float32)
    ridge = np.clip(F.ridge, 0, 1); snow = np.stack([np.clip(s+.35*ridge, 0, 1), wet, F.rut, churn], -1); tyre = np.stack([F.u, F.v, F.foot, layb], -1); mud = np.clip(lane, 0, 1)
    for o in obs:
        p, c, W, H = old[o.name]; me = o.data; R = {'院子地': (-13, 13, -1.5, 26.03, 1), '大道近': (-18, 18, -14, -1.47, 2)}.get(o.name) if near else None
        if R:
            q = R[4] if F.c < .03 else 1; i0, i1 = int(np.rint((R[0]-X0)/F.c)), int(np.rint((R[1]-X0)/F.c)); j0, j1 = int(np.rint((R[2]-Y0)/F.c)), int(np.rint((R[3]-Y0)/F.c)); sl = (slice(j0, j1+1, 1), slice(i0, i1+1, 1))
            zz = z[sl]
            if o.name == '大道近': zz = zz-.012*(1-sstep(YY[sl[0]], -2.6, -1.5))
            me2 = grid_mesh(o.name+'_细', F.x[sl[1]][::q], F.y[sl[0]][::q], zz[::q, ::q])
            for m in me.materials: me2.materials.append(m)
            g = np.zeros(zz[::q, ::q].shape+(4,), np.float32); g[..., 1] = mud[sl][::q, ::q]*.8; g[..., 2] = B[sl][::q, ::q]; g[..., 3] = 1; me2.color_attributes.new('地', 'BYTE_COLOR', 'POINT').data.foreach_set('color', g.ravel())
            fattr(me2, '雪面', snow[sl][::q, ::q]); fattr(me2, '辙', tyre[sl][::q, ::q]); o.data = me2; continue
        px, py = p[:, 0], p[:, 1]; nz = F.sample(z, px, py)
        if o.name == '大道近': k = sstep(py, -2.6, -1.5); nz = nz*k+(p[:, 2]+.02*F.sample(ridge, px, py))*(1-k)
        p[:, 2] = nz; me.vertices.foreach_set('co', p.ravel()); fattr(me, '雪面', np.stack([F.sample(snow[..., k], px, py) for k in range(4)], -1)); T = np.stack([F.near(tyre[..., k], px, py) for k in range(4)], -1); T[:, 0] = 3.; T[:, 3] = F.sample(layb, px, py); fattr(me, '辙', T)
        c[:, 0] = 0; c[:, 1] = F.sample(mud, px, py)*.8; me.color_attributes['地'].data.foreach_set('color', c.ravel()); me.update()
    for n in ('大道左近', '大道右近', '大道左', '大道右'):
        o = D.objects.get(n)
        if not o: continue
        p, c, W, H = _old(o.data); y = p[:, 1]; a = np.zeros_like(c); a[:, 0] = np.clip(c[:, 0]*.8, 0, 1); a[:, 3] = np.exp(-((y+7.6)/2.6)**4); a[:, 1] = .3*a[:, 3]; fattr(o.data, '雪面', a); t = a*0; t[:, 0] = 3; fattr(o.data, '辙', t); c[:, 0] = 0; o.data.color_attributes['地'].data.foreach_set('color', c.ravel())
    ground_mat(); D.materials['地面'].name = '地面_雪'
    m = D.materials.get('脏雪块')
    if m:
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); g = G(m.node_tree); col = b.inputs['Base Color'].links[0].from_socket; g.L(g.mix(.7, col, (.07, .07, .074)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .34

def ground_mat():
    m = D.materials['地面']; g = G(m.node_tree); b = next(x for x in g.n if x.type == 'BSDF_PRINCIPLED'); I = b.inputs
    col, rgh, nor = (I[k].links[0].from_socket for k in ('Base Color', 'Roughness', 'Normal')); P = g.geo().outputs['Position']
    a = g.attr('雪面'); s, w, r = g.sep(a.outputs['Color'])[:3]; ch = a.outputs['Alpha']; t = g.attr('辙'); u, v, ft = g.sep(t.outputs['Color'])[:3]; lb = t.outputs['Alpha']
    def im(name, vec, color=False):
        x = g.n.new('ShaderNodeTexImage'); x.image = _img(name, color); x.interpolation = 'Cubic' if 'disp' in name else 'Linear'; g.L(vec, x.inputs[0]); return x.outputs[0]
    def norm(h, name): lo, hi = _height(name)[1:]; return g.m('DIVIDE', g.sub(h, lo), hi-lo)
    def scan(k):
        """render script"""
        out = []
        for M in MAPS[k]:
            size, ang, ox, oy = M; mp = g.n.new('ShaderNodeMapping'); g.L(P, mp.inputs[0]); mp.inputs[1].default_value = (ox, oy, 0); mp.inputs[2].default_value = (0, 0, ang); mp.inputs[3].default_value = (1/size,)*3; q = mp.outputs[0]
            nx = g.n.new('ShaderNodeVectorMath'); nx.operation = 'MULTIPLY_ADD'; g.L(im(k+'_nor_gl.jpg', q), nx.inputs[0]); nx.inputs[1].default_value = (2, 2, 0); nx.inputs[2].default_value = (-1, -1, 0)
            rt = g.n.new('ShaderNodeVectorRotate'); rt.rotation_type = 'Z_AXIS'; g.L(nx.outputs[0], rt.inputs[0]); rt.inputs['Angle'].default_value = -ang
            out.append((im(k+'_diffuse.jpg', q, True), im(k+'_displacement.jpg', q), im(k+'_rough.jpg', q), rt.outputs[0]))
        A, B = out; return g.mix(lb, A[0], B[0]), norm(g.fmix(lb, A[1], B[1]), k+'_displacement.jpg'), g.fmix(lb, A[2], B[2]), g.mix(lb, A[3], B[3])
    c2, h2, r2, n2 = scan('snow_02'); c3, h3, r3, n3 = scan('snow_03')
    tv = g.n.new('ShaderNodeCombineXYZ'); g.L(g.add(.49, g.mul(g.m('MINIMUM', g.m('MAXIMUM', u, -1.15), 1.15), .41)), tv.inputs[0]); g.L(g.m('DIVIDE', v, 1.08), tv.inputs[1]); ct = im('tread_diffuse.jpg', tv.outputs[0], True); hraw = im('tread_displacement.jpg', tv.outputs[0]); ht = norm(hraw, 'tread_displacement.jpg')
    on = g.ss(g.m('ABSOLUTE', u), 1.16, 1.02); rt = g.mul(r, on)
    mid = g.noise(P, 14., 4., .6); fine = g.noise(P, 75., 3., .65)
    h = g.fmix(rt, g.fmix(ch, h2, h3), ht)
    def grey(c, sat, val): x = g.n.new('ShaderNodeHueSaturation'); x.inputs['Saturation'].default_value = sat; x.inputs['Value'].default_value = val; g.L(c, x.inputs['Color']); return x.outputs[0]
    sn = g.mix(ch, grey(c2, .7, 1.35), grey(c3, .42, .74)); sn = g.mix(g.mul(ch, g.ss(h3, .45, .12)), sn, (.030, .026, .022))
    sn = g.mix(g.ss(ft, .2, .8), sn, (.20, .20, .205)); tc = grey(ct, .55, .50); sn = g.mix(rt, sn, tc)
    k = g.add(g.mul(s, 1.15), g.add(g.mul(g.sub(h, .45), g.add(.35, g.mul(ch, .95))), g.mul(g.sub(fine, .5), .30))); k = g.fmix(rt, k, g.add(g.mul(s, 1.2), g.add(.42, g.mul(g.sub(h, .5), .5))))
    cover = g.ss(k, .30, .50); rim = g.mul(g.ss(k, .10, .36), g.sub(1., cover))
    under = g.mix(g.ss(g.add(w, g.mul(ch, .5)), .02, .35), col, g.mix(.55, col, (.010, .009, .008))); c = g.mix(rim, under, (.085, .088, .094)); c = g.mix(cover, c, sn)
    pool = g.ss(g.sub(g.add(w, g.mul(g.sub(mid, .5), .10)), h), .0, .07); damp = g.ss(g.sub(w, h), -.22, 0.)
    c = g.mix(g.mul(damp, .62), c, (.012, .011, .010)); c = g.mix(pool, c, (.006, .006, .006)); g.L(c, I['Base Color'])
    ro = g.fmix(cover, g.fmix(rim, g.fmix(ch, rgh, .42), .16), g.fmix(ch, r2, g.mul(r3, .8))); ro = g.fmix(rt, ro, .40); ro = g.fmix(damp, ro, .20)
    vo = g.n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260.; g.L(P, vo.inputs['Vector']); vc = g.sep(vo.outputs['Color']); sp = g.mul(g.m('GREATER_THAN', vc[0], .972), g.mul(cover, g.sub(1., damp))); ro = g.fmix(sp, ro, .14); g.L(g.fmix(pool, ro, .03), I['Roughness'])

    def V(op, a, b=None, sc=None):
        x = g.n.new('ShaderNodeVectorMath'); x.operation = op
        for i, q in enumerate((a, b)):
            if q is None: continue
            if isinstance(q, tuple): x.inputs[i].default_value = q
            else: g.L(q, x.inputs[i])
        if sc is not None: g.set(x.inputs['Scale'], sc)
        return x.outputs[0]
    sl = g.mix(ch, n2, n3); N = V('NORMALIZE', V('ADD', nor, V('SCALE', sl, sc=g.mul(g.mul(g.mx(cover, g.mul(ch, .8)), g.sub(1., rt)), 1.0)))); N = g.bump(g.add(g.mul(cover, .5), g.add(g.mul(fine, .16), g.mul(rt, g.mul(ht, 2.2)))), .014, .85, N)
    N = V('NORMALIZE', V('ADD', N, V('SCALE', V('SUBTRACT', vo.outputs['Color'], (.5, .5, .5)), sc=g.mul(sp, 1.1)))); up = g.n.new('ShaderNodeCombineXYZ'); up.inputs[2].default_value = 1; calm = g.bump(g.noise(P, 9., 2.), .003, .2, up.outputs[0]); g.L(V('NORMALIZE', g.mix(pool, N, calm)), I['Normal'])
    g.L(g.fmix(g.mx(sp, pool), .38, .5), I['Specular IOR Level'])

def beam_mat(name, color, length, tan, amp, lamp, base):
    """render script"""
    m = D.materials.new(name); m.use_nodes = True; g = G(m.node_tree); g.n.clear(); tc = g.n.new('ShaderNodeTexCoord').outputs['Object']; geo = g.geo(); r = g.m('ABSOLUTE', g.sep(tc)[2])
    d = g.n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; g.L(geo.outputs['Normal'], d.inputs[0]); g.L(geo.outputs['Incoming'], d.inputs[1]); f = g.m('POWER', g.m('ABSOLUTE', d.outputs['Value']), 1.7)
    ax = g.n.new('ShaderNodeVectorTransform'); ax.vector_type = 'VECTOR'; ax.convert_from = 'OBJECT'; ax.convert_to = 'WORLD'; ax.inputs[0].default_value = (0, 0, -1)
    p = g.n.new('ShaderNodeVectorMath'); p.operation = 'DOT_PRODUCT'; g.L(ax.outputs[0], p.inputs[0]); g.L(geo.outputs['Incoming'], p.inputs[1]); ph = g.add(.55, g.mul(g.m('POWER', g.m('MAXIMUM', g.add(g.mul(p.outputs['Value'], .5), .5), 0.), 3.), 1.9))
    fall = g.m('DIVIDE', 1., g.add(r, .55)); end = g.m('POWER', g.m('SUBTRACT', 1., g.m('DIVIDE', r, length), clamp=True), 1.4); st = g.ss(r, 0., .25)
    mp = g.n.new('ShaderNodeMapping'); g.L(geo.outputs['Position'], mp.inputs[0])
    for i, e in ((0, 'frame*0.0165'), (1, '-frame*0.007'), (2, 'frame*0.034')): mp.inputs[1].driver_add('default_value', i).driver.expression = e
    nz = g.ss(g.noise(mp.outputs[0], .55, 3., .55), .22, .78, .45, 1.35)
    q = g.mul(g.mul(g.mul(f, ph), g.mul(fall, end)), g.mul(st, nz)); A = g.n.new('ShaderNodeValue'); A.name = 'AMP'; A.outputs[0].default_value = amp; follow(A.outputs[0], lamp, amp/max(base, 1e-6))
    _add(g, g.mul(q, A.outputs[0]), color); return m
def _add(g, strength, color):
    e = g.n.new('ShaderNodeEmission'); g.set(e.inputs[0], (*color, 1) if isinstance(color, tuple) else color); g.L(strength, e.inputs[1]); t = g.n.new('ShaderNodeBsdfTransparent'); a = g.n.new('ShaderNodeAddShader'); g.L(e.outputs[0], a.inputs[0]); g.L(t.outputs[0], a.inputs[1])
    o = g.n.new('ShaderNodeOutputMaterial'); g.L(a.outputs[0], o.inputs[0])
def follow(sock, lamp, k):
    """render script"""
    d = sock.driver_add('default_value').driver; v = d.variables.new(); v.name = 'e'; v.type = 'SINGLE_PROP'; t = v.targets[0]; t.id_type = 'LIGHT'; t.id = lamp.data; t.data_path = 'energy'; d.expression = f'e*{k:.8f}'
def cone(name, lamp, length, tan, amp, color, base, r0=.12, squash=1., wall=(0, 0, 0)):
    K, R = 48, 14; rs = [length*(i/(R-1))**1.6 for i in range(R)]; V = [((r0+r*tan)*math.cos(j*math.tau/K), (r0+r*tan)*squash*math.sin(j*math.tau/K), -r) for r in rs for j in range(K)]
    me = D.meshes.new(name); me.from_pydata(V, [], [(i*K+j, i*K+(j+1) % K, (i+1)*K+(j+1) % K, (i+1)*K+j) for i in range(R-1) for j in range(K)]); me.shade_smooth()
    o = ghost(obj(name, me, [beam_mat(name, color, length, tan, amp, lamp, base)])); o.parent = lamp; return o
def halo(name, lamp, rad, amp, color, base, power=5., loc=(0, 0, 0), front=1.):
    """render script"""
    m = D.materials.new(name); m.use_nodes = True; g = G(m.node_tree); g.n.clear(); geo = g.geo(); d = g.n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; g.L(geo.outputs['Normal'], d.inputs[0]); g.L(geo.outputs['Incoming'], d.inputs[1]); c = g.m('ABSOLUTE', d.outputs['Value'])
    s2 = g.sub(1., g.mul(c, c)); rr = g.m('SQRT', g.m('MAXIMUM', s2, 0.)); f = g.m('POWER', g.sub(1., rr), power); f = g.add(f, g.mul(g.m('POWER', g.sub(1., rr), power*5), 4.)); f = g.mul(f, g.sub(1., geo.outputs['Backfacing']))
    ax = g.n.new('ShaderNodeVectorTransform'); ax.vector_type = 'VECTOR'; ax.convert_from = 'OBJECT'; ax.convert_to = 'WORLD'; ax.inputs[0].default_value = (0, 0, -1); p = g.n.new('ShaderNodeVectorMath'); p.operation = 'DOT_PRODUCT'; g.L(ax.outputs[0], p.inputs[0]); g.L(geo.outputs['Incoming'], p.inputs[1])
    f = g.mul(f, g.lin(p.outputs['Value'], -.35*front, .75, .10, 1.)); A = g.n.new('ShaderNodeValue'); A.outputs[0].default_value = amp; follow(A.outputs[0], lamp, amp/max(base, 1e-6)); _add(g, g.mul(f, A.outputs[0]), color)
    me = D.meshes.new(name); K, R = 48, 24; V = [(math.sin(math.pi*i/R)*math.cos(j*math.tau/K), math.sin(math.pi*i/R)*math.sin(j*math.tau/K), math.cos(math.pi*i/R)) for i in range(R+1) for j in range(K)]
    me.from_pydata(V, [], [(i*K+j, (i+1)*K+j, (i+1)*K+(j+1) % K, i*K+(j+1) % K) for i in range(R) for j in range(K)]); me.shade_smooth(); o = ghost(obj(name, me, [m])); o.scale = (rad,)*3; o.parent = lamp; o.location = loc; return o
def air(level, headlights, strength):
    for o in [o for o in D.objects if o.type == 'LIGHT' and o.name.startswith('探照灯')]:
        e = o.data.energy
        if e <= 0: continue
        cone('光柱_'+o.name, o, 11.5 if level == 'near' else 14, .52, .26*strength, ICE, e, squash=.8); halo('光晕_'+o.name, o, 1.5, .85*strength, ICE, e)
    if headlights:
        for n in ('L', 'R'):
            o = D.objects.get('L_LIGHT_近光_'+n)
            if o: cone('光柱_大灯'+n, o, 9., .30, .10*strength, WARM, 260., r0=.07, squash=.45); halo('光晕_大灯'+n, o, .55, .5*strength, WARM, 260., power=4.)
    haze(strength)
    S().cycles.transparent_max_bounces = max(S().cycles.transparent_max_bounces, 40)
def haze(k=1.):
    """render script"""
    for i, (rad, a, top) in enumerate(((62, .20, 30), (135, .30, 60), (300, .36, 130))):
        m = D.materials.new(f'远灰{i}'); m.use_nodes = True; g = G(m.node_tree); g.n.clear(); P = g.geo().outputs['Position']; z = g.sep(P)[2]; f = g.mul(g.m('POWER', g.lin(z, top, 0., 0., 1.), 1.6), a*min(1.4, k)); f = g.mul(f, g.ss(g.noise(P, 4./rad, 3.), .25, .75, .7, 1.2))
        e = g.n.new('ShaderNodeEmission'); g.L(g.mix(g.lin(z, 0., top), (.060, .046, .038), (.040, .031, .028)), e.inputs[0]); t = g.n.new('ShaderNodeBsdfTransparent'); x = g.n.new('ShaderNodeMixShader'); g.L(f, x.inputs[0]); g.L(t.outputs[0], x.inputs[1]); g.L(e.outputs[0], x.inputs[2]); o = g.n.new('ShaderNodeOutputMaterial'); g.L(x.outputs[0], o.inputs[0])
        K = 64; V = [(rad*math.cos(j*math.tau/K), 18+rad*math.sin(j*math.tau/K), h) for h in (-1., top) for j in range(K)]; me = D.meshes.new(m.name); me.from_pydata(V, [], [(j, (j+1) % K, K+(j+1) % K, K+j) for j in range(K)]); ghost(obj(m.name, me, [m]))

def flakes(level, count=None):
    """render script"""
    near = level == 'near'; N = count or (5200 if near else 2600); L = (8., 8., 5.5)
    fm = D.materials.new('近雪花'); fm.use_nodes = True; b = fm.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.86, .89, .93, 1); b['Roughness'].default_value = .6
    ng = D.node_groups.new('近雪', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = ng.nodes; K = ng.links.new
    def mk(t, **kw):
        x = n.new(t)
        for a, v in kw.items(): setattr(x, a, v)
        return x
    def put(s, v):
        if isinstance(v, bpy.types.NodeSocket): K(v, s)
        else: s.default_value = v
    def M(op, a, b_=None, c=None):
        x = mk('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b_, c)):
            if v is not None: put(x.inputs[i], v)
        return x.outputs[0]
    def rnd(lo, hi, seed):
        x = mk('FunctionNodeRandomValue', data_type='FLOAT'); s = [i for i in x.inputs if i.enabled]; put(s[0], lo); put(s[1], hi); x.inputs['Seed'].default_value = seed; return next(o for o in x.outputs if o.enabled)
    def sep(v): x = mk('ShaderNodeSeparateXYZ'); K(v, x.inputs[0]); return x.outputs
    def info(ob):
        x = mk('GeometryNodeObjectInfo', transform_space='ORIGINAL')
        if ob == 'cam': K(mk('GeometryNodeInputActiveCamera').outputs[0], x.inputs[0])
        else: x.inputs[0].default_value = ob
        return x
    t = mk('GeometryNodeInputSceneTime').outputs['Seconds']; C = sep(info('cam').outputs['Location']); q = rnd(.72, 1.3, 2); ph = rnd(0., 6.283, 3); ph2 = rnd(0., 6.283, 4); gust = M('ADD', M('MULTIPLY', M('SINE', M('MULTIPLY', t, .9)), .22), M('MULTIPLY', M('SINE', M('MULTIPLY', t, 2.3)), .07))
    pos = []; edge = None
    for i, (vel, sway, fr) in enumerate(((-.62, .05, 1.7), (.34, .05, 1.3), (-1.25, .02, 2.1))):
        p = M('ADD', rnd(0., L[i], 10+i), M('MULTIPLY', M('MULTIPLY', t, vel), q)); p = M('ADD', p, M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', t, fr), ph if i else ph2)), sway))
        if i == 0: p = M('SUBTRACT', p, gust)
        w = M('FLOORED_MODULO', M('ADD', M('SUBTRACT', p, C[i]), L[i]/2), L[i]); e = M('MULTIPLY', M('MINIMUM', w, M('SUBTRACT', L[i], w)), 4.); edge = e if edge is None else M('MINIMUM', edge, e); pos.append(M('SUBTRACT', M('ADD', w, C[i]), L[i]/2))
    x, y, z = pos; lt = lambda a, k: M('LESS_THAN', a, k); ab = lambda a, c: M('ABSOLUTE', M('SUBTRACT', a, c)); AND = lambda *a: a[0] if len(a) == 1 else M('MULTIPLY', a[0], AND(*a[1:]))

    u = M('ADD', M('ADD', M('MULTIPLY', x, .743), M('MULTIPLY', y, -.669)), 1.52); v = M('ADD', M('ADD', M('MULTIPLY', x, .669), M('MULTIPLY', y, .743)), -16.932)
    dead = [AND(lt(ab(x, -14.4), 4.6), lt(ab(y, 16.), 4.9), lt(z, 5.1)), AND(lt(ab(u, 0.), 3.1), lt(ab(v, -.6), 1.9), lt(z, 2.65)), lt(z, .0)]
    car = D.objects.get('LINCOLN_ROOT')
    if car: c = sep(info(car).outputs['Location']); dead.append(AND(lt(M('ABSOLUTE', M('SUBTRACT', x, c[0])), 1.02), lt(M('ABSOLUTE', M('SUBTRACT', y, c[1])), 2.85), lt(M('SUBTRACT', z, c[2]), 1.56)))
    bad = dead[0]
    for d in dead[1:]: bad = M('MAXIMUM', bad, d)
    cb = mk('ShaderNodeCombineXYZ'); [K(p, cb.inputs[i]) for i, p in enumerate(pos)]; pts = mk('GeometryNodePoints'); pts.inputs['Count'].default_value = N; K(cb.outputs[0], pts.inputs['Position'])
    r = rnd(0., 1., 5); size = M('ADD', .0009, M('MULTIPLY', M('POWER', r, 3.2), .0036)); size = M('MULTIPLY', M('MULTIPLY', size, M('MINIMUM', M('MAXIMUM', edge, 0.), 1.)), M('SUBTRACT', 1., bad))
    ico = mk('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = 1.; ico.inputs['Subdivisions'].default_value = 1; sm = mk('GeometryNodeSetMaterial'); K(ico.outputs[0], sm.inputs['Geometry']); sm.inputs['Material'].default_value = fm
    sc = mk('ShaderNodeCombineXYZ'); K(size, sc.inputs[0]); K(M('MULTIPLY', size, rnd(.6, 1.2, 7)), sc.inputs[1]); K(M('MULTIPLY', size, .45), sc.inputs[2]); rot = mk('ShaderNodeCombineXYZ')
    for i, sp in enumerate((1.3, .9, 2.)): K(M('ADD', M('MULTIPLY', t, sp), rnd(0., 6.28, 20+i)), rot.inputs[i])
    ins = mk('GeometryNodeInstanceOnPoints'); K(pts.outputs[0], ins.inputs['Points']); K(sm.outputs[0], ins.inputs['Instance']); K(rot.outputs[0], ins.inputs['Rotation']); K(sc.outputs[0], ins.inputs['Scale']); go = mk('NodeGroupOutput'); K(ins.outputs[0], go.inputs[0])
    o = obj('近雪', D.meshes.new('近雪')); o.modifiers.new('近雪', 'NODES').node_group = ng; o.visible_shadow = False
    g = D.node_groups.get('飘雪')
    if g and near:
        for x in g.nodes:
            if x.bl_idname == 'GeometryNodePoints': x.inputs['Count'].default_value = 42000
    return o

def _tri(o):
    """render script"""
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
    if not n: return None
    t = np.empty(n*3, np.int32); me.loop_triangles.foreach_get('vertices', t); p = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', p); M = np.array(o.matrix_world); p = p.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
    T = p[t.reshape(-1, 3)]; N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); A = np.linalg.norm(N, axis=1); return T, N/(A[:, None]+1e-12), A/2
def snow_mat():
    m = D.materials.new('积雪'); m.use_nodes = True; g = G(m.node_tree); I = g.n['Principled BSDF'].inputs; P = g.geo().outputs['Position']; f = g.noise(P, 60., 4., .6); c = g.noise(P, 9., 3.)
    g.L(g.mix(g.ss(c, .35, .7), (.44, .46, .49), (.62, .64, .67)), I['Base Color']); I['Roughness'].default_value = .55; g.L(g.bump(g.add(c, g.mul(f, .45)), .014, .9), I['Normal']); return m
def caps(level):
    """render script"""
    c = .045 if level == 'near' else .08; x0, x1, y0, y1 = -20.2, 20.2, -1.8, 48.; W, H = int((x1-x0)/c), int((y1-y0)/c); top = np.full(W*H, -9., np.float32); up = np.zeros(W*H, bool); r = np.random.RandomState(9); obs = []
    for n in ('报废车', '压扁的车摞', '散件', '待装集装箱', '压车机', '办公室', '大门', '围墙', '远景'):
        k = D.collections.get(n)
        if k and not k.hide_render: obs += [o for o in k.objects if o.type == 'MESH' and not o.hide_render and len(o.data.polygons) and (n != '办公室' or '顶' in o.name) and (n != '远景' or o.name == '棚架') and (n != '围墙' or '架' in o.name) and (n != '大门' or '牌' not in o.name)]
    for o in obs:
        if max((o.matrix_world@Vector(b)).z for b in o.bound_box) < .12: continue
        R = _tri(o)
        if R is None: continue
        T, N, A = R; k = np.clip(np.ceil(A*3./(c*c)), 1, 60000).astype(int); idx = np.repeat(np.arange(len(T)), k); a, b = r.rand(len(idx)).astype(np.float32), r.rand(len(idx)).astype(np.float32); f = a+b > 1; a[f], b[f] = 1-a[f], 1-b[f]
        P = T[idx, 0]+(T[idx, 1]-T[idx, 0])*a[:, None]+(T[idx, 2]-T[idx, 0])*b[:, None]; i, j = ((P[:, 0]-x0)/c).astype(int), ((P[:, 1]-y0)/c).astype(int); ok = (i >= 0) & (i < W) & (j >= 0) & (j < H); q = (j*W+i)[ok]; z = P[ok, 2].astype(np.float32); nz = np.abs(N[idx[ok], 2])
        s = np.lexsort((z, q)); q, z, nz = q[s], z[s], nz[s]; last = np.r_[q[1:] != q[:-1], True] if len(q) else np.zeros(0, bool); q, z, nz = q[last], z[last], nz[last]; w = z > top[q]; top[q[w]] = z[w]; up[q[w]] = nz[w] > .72
    top = top.reshape(H, W); up = up.reshape(H, W) & (top > .10); p = np.pad(top, 1, mode='edge'); nb = [p[1:-1, :-2], p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1]]; flat = up & (top-np.minimum.reduce(nb) < c*1.3) & (np.maximum.reduce(nb)-top < c*1.6)
    K = 4 if c < .06 else 2; q = flat.astype(np.float32); d = q.copy()
    for _ in range(K): p = np.pad(q, 1); q = np.minimum.reduce([p[1:-1, 1:-1], p[1:-1, :-2], p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1]]); d += q
    F = Field(.1); GX, GY = np.meshgrid(x0+(np.arange(W)+.5)*c, y0+(np.arange(H)+.5)*c); n = F.sample(F.noise(1.1, 31, 4), np.clip(GX, X0, X1), GY); th = np.sqrt(np.clip(d/(K+1), 0, 1))*np.clip(.06*(n-.30)/.35+.012, 0, .085); th[d < 1] = 0
    p = np.pad(th, 1); th = (p[1:-1, 1:-1]*2+p[1:-1, :-2]+p[1:-1, 2:]+p[:-2, 1:-1]+p[2:, 1:-1])/6; z = top+th-.006; use = flat & (th > .004); f = use[:-1, :-1] & use[1:, :-1] & use[:-1, 1:] & use[1:, 1:]; J, I = np.nonzero(f)
    if not len(I): return
    q = np.stack([J*W+I, J*W+I+1, (J+1)*W+I+1, (J+1)*W+I], 1); u, inv = np.unique(q, return_inverse=True); P = np.stack([GX.ravel()[u], GY.ravel()[u], z.ravel()[u]], 1); obj('物上积雪', _fill(D.meshes.new('物上积雪'), P, inv.reshape(-1, 4).astype(np.int32)), [snow_mat()])
def icicles(level):
    m = D.materials.new('雪_冰棱'); m.use_nodes = True; g = G(m.node_tree); I = g.n['Principled BSDF'].inputs; I['Base Color'].default_value = (.86, .93, .97, 1); I['Roughness'].default_value = .07; I['IOR'].default_value = 1.31; I['Transmission Weight'].default_value = .85; g.L(g.bump(g.noise(g.geo().outputs['Position'], 70., 2.), .004, .6), I['Normal'])
    r = random.Random(17); V, Q = [], []; K = 7 if level == 'near' else 5
    def one(x, y, z, L, R):
        b = len(V); a0 = r.random()*6; lx, ly = r.gauss(0, .012), r.gauss(0, .012)
        for k in range(6):
            t = k/5; rad = R*(1-t)**.8*(1+.13*math.sin(k*2.4+a0))+.0006
            for j in range(K): a = a0+j*math.tau/K; V.append((x+lx*t+rad*math.cos(a), y+ly*t+rad*math.sin(a), z-L*t))
        Q.extend((b+k*K+j, b+(k+1)*K+j, b+(k+1)*K+(j+1) % K, b+k*K+(j+1) % K) for k in range(5) for j in range(K))
    def edge(a, b, dens, L):
        a, b = Vector(a), Vector(b); n = (b-a).length; t = 0
        while t < n:
            p = a.lerp(b, t/n); clump = .5+.5*math.sin(t*2.1+a.x)*math.sin(t*.73+a.y)
            if r.random() < .35+.65*clump: one(p.x+r.gauss(0, .004), p.y+r.gauss(0, .004), p.z, L*(.18+.82*r.random()**2.2)*(.4+.8*clump), .006+.008*r.random())
            t += r.expovariate(dens)
    c, a, n = Vector((10.2, 13.6, 2.50)), Vector((.743, -.669, 0)), Vector((.669, .743, 0))
    edge(c+a*3.0-n*1.235, c-a*3.0-n*1.235, 9, .30); edge((-9.52, 10.9, 4.86), (-9.52, 21.1, 4.86), 5, .34); edge((-19., 10.83, 4.86), (-9.6, 10.83, 4.86), 4, .30); edge((-4.2, -.05, 4.93), (.2, -.05, 4.93), 7, .22); edge((14.42, 26.95, 2.47), (16.78, 26.95, 2.47), 8, .26); edge((13.13, 44.95, 2.45), (13.13, 47.3, 2.45), 6, .2)
    me = D.meshes.new('冰棱'); me.from_pydata(V, [], Q); me.shade_smooth(); obj('冰棱', me, [m])

def tarps():
    from mathutils.kdtree import KDTree
    for o in [o for o in D.objects if o.type == 'MESH' and o.name.startswith(('雨布', '盖布轿车'))]:
        me = o.data
        if me.attributes.get('布边'): continue
        n = len(me.vertices); p = np.empty(n*3, np.float32); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3); ne = len(me.edges); e = np.empty(ne*2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('edge_index', L); b = e[np.bincount(L, minlength=ne) == 1]
        a = np.full((n, 4), 9., np.float32); nb = {}
        for i, j in b.tolist(): nb.setdefault(i, []).append(j); nb.setdefault(j, []).append(i)
        arc, left = {}, set(nb)
        while left:
            s = min(left); path = [s]; left.discard(s)
            while True:
                q = [k for k in nb[path[-1]] if k in left]
                if not q: break
                path.append(q[0]); left.discard(q[0])
            if len(path) < 30: continue
            d = 0.
            for i, k in enumerate(path):
                if i: d += float(np.linalg.norm(p[k]-p[path[i-1]]))
                arc[k] = d
        if arc:
            ks = list(arc); kd = KDTree(len(ks))
            for i, k in enumerate(ks): kd.insert(p[k], i)
            kd.balance(); near = np.zeros(n, bool); near[ks] = True
            for _ in range(5): q = near[e].any(1); near[e[q].ravel()] = True
            for i in np.nonzero(near)[0]: co, k, d = kd.find(p[i]); a[i, 0] = d; a[i, 1] = arc[ks[k]]
        x = me.attributes.new('布边', 'FLOAT_COLOR', 'POINT'); x.data.foreach_set('color', a.ravel())
    for m in D.materials:
        if not m.name.startswith('雨布') or not m.node_tree or m.node_tree.nodes.get('积雪褶'): continue
        g = G(m.node_tree); b = next((x for x in g.n if x.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        I = b.inputs; col, rgh, nor = (I[k].links[0].from_socket for k in ('Base Color', 'Roughness', 'Normal')); geo = g.geo(); P = geo.outputs['Position']; nz = g.sep(geo.outputs['Normal'])[2]; h = g.sep(P)[2]
        f = g.noise(P, 34., 4., .65); c = g.noise(P, 5.5, 4., .6); pt = geo.outputs['Pointiness']
        fold = g.mul(g.ss(pt, .497, .47), g.ss(nz, .12, .5)); hem = g.mul(g.ss(h, .10, .02), g.ss(nz, .3, .7)); top = g.mul(g.ss(nz, .80, .97), g.ss(c, .36, .58)); k = g.mx(g.mx(fold, hem), top); k.node.name = '积雪褶'
        s = g.ss(g.add(k, g.mul(g.sub(f, .5), .9)), .42, .72); wet = g.mul(g.ss(g.noise(P, 2.2, 4., .6), .42, .62), g.ss(h, 1.7, .5))
        at = g.sep(g.attr('布边').outputs['Color']); d, u = at[0], at[1]; du = g.m('PINGPONG', u, .25); dv = g.sub(d, .038); rr = g.m('SQRT', g.add(g.mul(du, du), g.mul(dv, dv))); on = g.m('LESS_THAN', d, .2); ring = g.mul(on, g.mul(g.ss(rr, .021, .019), g.ss(rr, .0095, .0115))); hole = g.mul(on, g.ss(rr, .0115, .0095)); seam = g.mul(on, g.ss(g.m('ABSOLUTE', g.sub(d, .075)), .004, .0015))
        c1 = g.mix(g.mul(wet, .55), col, (.004, .005, .006)); c1 = g.mix(g.mul(seam, .7), c1, (.01, .01, .01)); c1 = g.mix(s, c1, (.56, .59, .63)); c1 = g.mix(ring, c1, (.42, .40, .36)); c1 = g.mix(hole, c1, (.004, .004, .004)); g.L(c1, I['Base Color'])
        r1 = g.fmix(wet, rgh, .13); r1 = g.fmix(s, r1, .6); g.L(g.fmix(ring, r1, .28), I['Roughness']); g.L(ring, I['Metallic']); g.L(g.bump(g.add(g.mul(s, g.add(.6, g.mul(f, .6))), g.add(g.mul(ring, .35), g.mul(seam, -.2))), .018, .9, nor), I['Normal'])

def drv(owner, path, expr, i=-1): (owner.driver_add(path, i) if i >= 0 else owner.driver_add(path)).driver.expression = expr
def bags():
    """render script"""
    r = random.Random(5); m = D.materials.new('塑料袋'); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (.55, .56, .57, 1); I['Roughness'].default_value = .32; I['Transmission Weight'].default_value = .35; I['Alpha'].default_value = .82
    we = D.objects.new('袋风', None); coll().objects.link(we)
    for i, s in enumerate((-3.1, 1.6, -2.2)): drv(we, 'location', f'frame*{s/30:.5f}', i)
    tx = [D.textures.new(f'袋{i}', 'CLOUDS') for i in range(2)]; tx[0].noise_scale = .34; tx[1].noise_scale = .10
    for k, (x, y, z, sc) in enumerate(((-7.35, .06, 3.42, 1.), (3.7, .04, 3.36, .85), (-12.6, .05, 3.5, .9))):
        A, B = 22, 20; V = []
        for j in range(B+1):
            t = j/B; w = .05+.16*math.sin(min(1, t*1.5)*math.pi/2)*(1-.25*t)
            for i in range(A): a = i*math.tau/A; V.append((sc*w*math.cos(a)*(1+.2*math.sin(3*a+k)), sc*.45*w*math.sin(a), sc*(-.46*t+.02*math.sin(5*a+t*7))))
        F = [(j*A+i, j*A+(i+1) % A, (j+1)*A+(i+1) % A, (j+1)*A+i) for j in range(B) for i in range(A) if not (j > B*.7 and r.random() < .10)]
        me = D.meshes.new('塑料袋'); me.from_pydata(V, [], F); me.shade_smooth(); o = obj('塑料袋', me, [m]); o.location = (x, y, z); g = o.vertex_groups.new(name='w')
        for v in me.vertices: g.add([v.index], min(1, .04+max(0, -v.co.z/(.46*sc))**1.3), 'REPLACE')
        for tt, amp in ((tx[0], .20), (tx[1], .07)):
            q = o.modifiers.new('风', 'DISPLACE'); q.texture = tt; q.texture_coords = 'OBJECT'; q.texture_coords_object = we; q.vertex_group = 'w'; q.mid_level = .5; q.strength = amp*sc
        o.rotation_euler = (0, 0, .5*k); drv(o, 'rotation_euler', f'0.75+0.22*sin(frame*0.17+{k})+0.16*sin(frame*0.41+{2*k})', 1); drv(o, 'rotation_euler', f'0.25*sin(frame*0.13+{k})', 0)
def sway():
    """render script"""
    for q in 'ABCDE':
        p = D.objects.get('探照灯'+q); L = [o for o in D.objects if o.type == 'LIGHT' and o.name.startswith(f'探照灯{q}_')]
        if not p or not L: continue
        c = sum((o.matrix_world.translation for o in L), Vector())/len(L); e = D.objects.new('灯杆摆'+q, None); coll().objects.link(e); e.location = (c.x, c.y, 0); I = Matrix.Translation((-c.x, -c.y, 0))
        for o in [p]+L:
            if not o.parent: o.parent = e; o.matrix_parent_inverse = I
        k = ord(q); drv(e, 'rotation_euler', f'0.0035*sin(frame*0.145+{k})+0.0014*sin(frame*0.39+{k*2})', 0); drv(e, 'rotation_euler', f'0.0045*sin(frame*0.118+{k*3})+0.0012*sin(frame*0.33+{k})', 1)
def redlights():
    m = D.materials.get('红灯')
    if m: b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); drv(b.inputs['Emission Strength'], 'default_value', '1.2+45*pow(max(0,sin(frame*0.0838)),3)')
def passing(t0, every, speed=13.):
    """render script"""
    r = D.objects.new('过路车', None); coll().objects.link(r); r.location = (0, -6.4, 0); per = every*30; drv(r, 'location', f'-70+{speed/30:.5f}*fmod(frame+{per*50-t0*30+70/speed*30:.1f},{per:.1f})', 0)
    def em(n, c, e): m = D.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Emission Color'].default_value = (*c, 1); b['Emission Strength'].default_value = e; return m
    lm, tm = em('过路灯', (1, .93, .8), 90), em('过路尾灯', (1, .03, .01), 14); km = D.materials.new('过路车身'); km.use_nodes = True; b = km.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.012, .013, .016, 1); b['Roughness'].default_value = .25
    prof = [(2.3, .28), (2.35, .62), (2.2, .78), (1.1, .92), (.45, 1.40), (-1.2, 1.44), (-2.0, 1.02), (-2.35, .95), (-2.4, .30)]; n = len(prof); V = [(x, s*(.88 if z < .95 else .68), z) for s in (-1, 1) for x, z in prof]
    me = D.meshes.new('过路车身'); me.from_pydata(V, [], [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n)), tuple(range(2*n-1, n-1, -1))]); o = obj('过路车身', me, [km]); o.parent = r
    for s in (-1, 1):
        for x, mt, z, w in ((2.37, lm, .66, .10), (-2.41, tm, .80, .11)): me = D.meshes.new('灯片'); me.from_pydata([(x, s*.62-w, z-.05), (x, s*.62+w, z-.05), (x, s*.62+w, z+.05), (x, s*.62-w, z+.05)], [], [(0, 1, 2, 3)]); q = obj('灯片', me, [mt]); q.parent = r
    d = D.lights.new('过路大灯', 'SPOT'); d.energy = 2600; d.color = (1, .9, .74); d.spot_size = 1.15; d.spot_blend = .7; d.shadow_soft_size = .12; l = D.objects.new('过路大灯', d); coll().objects.link(l); l.parent = r; l.location = (2.5, 0, .68); l.rotation_mode = 'QUATERNION'; l.rotation_quaternion = Vector((1, .16, -.035)).to_track_quat('-Z', 'Y')
    cone('光柱_过路', l, 13, .34, .16, (1, .9, .74), 2600., squash=.4)

def dress(level='near', snow_patch=None, headlights=True, air_strength=1., flake_count=None, only=None, skip=None, cell=None, passing_car=(5.5, 17.)):
    """render script"""
    if skip is None: skip = ('air', 'flakes') if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'props_s10', 'night_air.py')) else ()
    import time; info = {'bumps_fixed': fix_bumps()}
    for k, f in (('ground', lambda: ground(level, snow_patch, cell)), ('caps', lambda: caps(level)), ('ice', lambda: icicles(level)), ('tarps', tarps), ('air', lambda: air(level, headlights, air_strength)), ('sway', sway),
                 ('flakes', lambda: flakes(level, flake_count)), ('bags', bags), ('red', redlights), ('car', lambda: passing_car and passing(*passing_car))):
        if (only is None or k in only) and k not in skip: t = time.time(); f(); info[k] = round(time.time()-t, 1)
    return info
