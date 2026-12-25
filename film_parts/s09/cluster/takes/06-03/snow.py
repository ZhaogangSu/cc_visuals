"""render script"""
import bpy, numpy as np
def vn(x, y, seed=0):
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64); fx = x-xi; fy = y-yi; fx = fx*fx*(3-2*fx); fy = fy*fy*(3-2*fy)
    def h(a, b):
        n = (a*374761393+b*668265263+seed*1274126177) & 0xffffffff; n = ((n ^ (n >> 13))*1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff)/65535.0
    return (h(xi, yi)*(1-fx)+h(xi+1, yi)*fx)*(1-fy)+(h(xi, yi+1)*(1-fx)+h(xi+1, yi+1)*fx)*fy
def fbm(x, y, sc, seed=0, o=3):
    v = 0; a = 1; t = 0
    for i in range(o): v = v+a*vn(x*sc*2**i+17.3*i, y*sc*2**i+5.1*i, seed+i); t += a; a *= .5
    return v/t
class Tex:
    """render script"""
    def __init__(s, name, px=0):
        im = bpy.data.images[name]; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., 0].copy()
        if px: k = h//px; a = a[:px*k, :px*k].reshape(px, k, px, k).mean((1, 3))
        q = np.percentile(a, (2, 98)); s.a = np.clip((a-q[0])/(q[1]-q[0]), 0, 1); s.h, s.w = s.a.shape
    def __call__(s, u, v):
        x = (u % 1)*s.w; y = (v % 1)*s.h; i = x.astype(int); j = y.astype(int); fx = x-i; fy = y-j; fx = fx*fx*(3-2*fx); fy = fy*fy*(3-2*fy); i1 = (i+1) % s.w; j1 = (j+1) % s.h; i %= s.w; j %= s.h
        return (s.a[j, i]*(1-fx)+s.a[j, i1]*fx)*(1-fy)+(s.a[j1, i]*(1-fx)+s.a[j1, i1]*fx)*fy
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
OLD = -3.73; OLDHW = .85
HOLES = []
def rut(d, w, soft): return 1-ss(w/2-soft, w/2+soft, np.abs(d))
def height(x, s, xc=0.0, half=5.6, old=True):
    t = .0135+.0065*(fbm(x, s*.55, .45, 3)-.5)+.007*(fbm(x, s, 3.1, 11)-.5)+.005*(fbm(x, s, 9, 23, 2)-.5)

    wn = s*.94+x*.34+.55*(fbm(x, s, .8, 65)-.5); gust = ss(.50, .62, fbm(x, s*.5, .23, 66)); t = t+.0042*gust*(np.abs(((wn/.31) % 1)-.35)**.8-.3)
    t = t+.0075*np.clip(fbm(x, s, 2.3, 67)-.5, 0, 1)*2

    lee = ss(2.5, 3.6, x-xc) if old else 0
    t = t+lee*.050*np.clip(fbm(x*.8, s*.45+x*.25, .55, 68)-.42, 0, 1)*2.2
    px = xc+3.35+.9*(fbm(x*0, s, .055, 69)-.5)+.16*(fbm(x*0, s, .9, 70)-.5); br = ss(.40, .52, fbm(x*0, s, .13, 75)); lu = fbm(x, s, 4.5, 76)
    t = t+(br*(.022+.075*lu**1.5)*np.exp(-((x-px)/(.10+.08*lu))**2) if old else 0)
    t = t+(.055*ss(half-.2, half+1.9, np.abs(x-xc)))*(.35+1.1*fbm(x, s*.4, .8, 41))
    j = np.abs((s+60+23) % 46-23); t = t-.012*np.exp(-(j/.13)**2)*(.6+fbm(x, s, 1.5, 44))
    if old:
        for sg in (-1, 1):
            d = x-(OLD+sg*OLDHW); d = d+.05*(fbm(x, s*.6, 1.7, 52)-.5); r = rut(d, .33, .085); fill = .55+.9*(fbm(x, s*.5, 1.3, 51)-.5); t = t*(1-r)+r*(.0066+.0040*(fill-.55)+.0030*(fbm(x, s, 7, 57)-.5)); t = t+.007*np.exp(-((np.abs(d)-.23)/.06)**2)*fbm(x, s, 2.5, 61)
        for hx, hs in HOLES: q = np.sqrt((x-hx)**2+(s-hs)**2); t = np.where(q < .9, t*ss(.40, .72, q)-.004*(1-ss(.36, .5, q)), t)
    return t
def grid(name, X, Yv, Z, attrs, mat, coll):
    """render script"""
    n, k = X.shape; co = np.empty((n*k, 3), np.float32); co[:, 0] = X.ravel(); co[:, 1] = np.repeat(Yv, k) if np.ndim(Yv) == 1 else Yv.ravel(); co[:, 2] = Z.ravel()
    i = (np.arange(n-1)[:, None]*k+np.arange(k-1)[None]).ravel(); q = np.stack([i, i+k, i+k+1, i+1], 1).astype(np.int32)
    m = bpy.data.meshes.new(name); m.vertices.add(n*k); m.vertices.foreach_set('co', co.ravel()); m.loops.add(q.size); m.loops.foreach_set('vertex_index', q.ravel()); m.polygons.add(len(q)); m.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); m.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    for a, v in attrs.items(): m.attributes.new(a, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32).ravel())
    m.materials.append(mat); m.update(calc_edges=True); o = bpy.data.objects.new(name, m); coll.objects.link(o); return o
