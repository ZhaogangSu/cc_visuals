"""render script"""
import bpy, os, sys, math, tempfile, zipfile, shutil, functools, time, urllib.request
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import s09_pendulum as PD
print = functools.partial(print, flush=True); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
D = bpy.data; S = bpy.context.scene; P_ = 'S09_baseball_'; COL = D.collections.new('S09_baseball'); S.collection.children.link(COL)
S.unit_settings.system = 'METRIC'; TMP = tempfile.mkdtemp(); RNG = np.random.default_rng(2004)
DL = '/opt/work/dl_baseball/Leather025'; DISP = DL+'/Leather025_2K-JPG_Displacement.jpg'
if not os.path.exists(DISP):
    os.makedirs(DL, exist_ok=True); z = os.path.join(TMP, 'l.zip')
    rq = urllib.request.Request('https://ambientcg.com/get?file=Leather025_2K-JPG.zip', headers={'User-Agent': 'Mozilla/5.0'})
    open(z, 'wb').write(urllib.request.urlopen(rq).read()); open(DISP, 'wb').write(zipfile.ZipFile(z).read('Leather025_2K-JPG_Displacement.jpg'))

def empty(name, loc=(0, 0, 0), parent=None, size=.01):
    o = D.objects.new(P_+name, None); COL.objects.link(o); o.location = loc; o.parent = parent; o.empty_display_size = size; return o
def mesh(name, V, F, mats, parent=None, loc=(0, 0, 0), smooth=True, mi=None):
    m = D.meshes.new(P_+name); m.from_pydata((np.round(np.asarray(V, float)*2**21)/2**21).tolist(), [], F if isinstance(F, list) else F.tolist()); m.update()
    for x in mats: m.materials.append(x)
    if smooth: m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), bool))
    if mi is not None: m.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    o = D.objects.new(P_+name, m); COL.objects.link(o); o.parent = parent; o.location = loc; return o
def attr(o, name, val):
    a = o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(val, np.float32))
def grid_faces(nr, nc, closed=True, base=0):
    r, c = np.meshgrid(np.arange(nr-1), np.arange(nc if closed else nc-1), indexing='ij'); c2 = (c+1) % nc
    return (np.stack([r*nc+c, r*nc+c2, (r+1)*nc+c2, (r+1)*nc+c], -1).reshape(-1, 4)+base)
def tube(path, rad, sides=8, caps=True):
    """render script"""
    p = np.asarray(path, float); n = len(p); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-12
    u = np.cross(t[0], [0.31, .9, .27]); u /= np.linalg.norm(u); U = [u]
    for i in range(1, n): u = u-t[i]*(u@t[i]); u /= np.linalg.norm(u); U.append(u)
    U = np.array(U); W = np.cross(t, U); a = np.arange(sides)*2*np.pi/sides
    r = np.broadcast_to(np.asarray(rad, float).reshape(-1, 1) if np.ndim(rad) == 1 else rad, (n, sides))
    V = p[:, None]+r[..., None]*(U[:, None]*np.cos(a)[None, :, None]+W[:, None]*np.sin(a)[None, :, None]); F = grid_faces(n, sides).tolist()
    if caps: F += [list(range(sides))[::-1], [(n-1)*sides+i for i in range(sides)]]
    return V.reshape(-1, 3), F
class Bag:
    def __init__(s): s.V = []; s.F = []; s.n = 0; s.A = []; s.M = []
    def add(s, V, F, a=0.0, m=0): s.V.append(V); s.F += [[i+s.n for i in f] for f in F]; s.n += len(V); s.A.append(np.full(len(V), a) if np.ndim(a) == 0 else a); s.M += [m]*len(F)
    def make(s, name, mats, **k): o = mesh(name, np.concatenate(s.V), s.F, mats, mi=s.M, **k); attr(o, 'v', np.concatenate(s.A)); return o
def st(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x*12.92, 1.055*x**(1/2.4)-.055)
def save_img(name, a, color, q=92, png=False):
    h, w = a.shape[:2]; px = np.ones((h, w, 4), np.float32); px[..., :3] = a if a.ndim == 3 else a[..., None]
    im = D.images.new('tmp', w, h); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(px.ravel()); fp = os.path.join(TMP, name+('.png' if png else '.jpg'))
    im.filepath_raw = fp; im.file_format = 'PNG' if png else 'JPEG'; im.save(quality=q); D.images.remove(im)
    im = D.images.load(fp); im.name = P_+name; im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; im.pack(); im.filepath = '//'+name; print('贴图', name, w, h, os.path.getsize(fp)//1024, 'KB')
    if CACHE: shutil.copy(fp, CACHE)
    return im
CACHE = os.environ.get('S09_TEX_CACHE')
def cached(tag, names, color, fn):
    fs = [os.path.join(CACHE or '', n+'.jpg') for n in names]
    if not (CACHE and all(map(os.path.exists, fs))): return fn()
    o = []
    for n, f, c in zip(names, fs, color): im = D.images.load(f); im.name = P_+n; im.colorspace_settings.name = 'sRGB' if c else 'Non-Color'; im.pack(); im.filepath = '//'+n; o.append(im)
    return o
def up(a, H, W):
    h, w = a.shape[:2]; y = np.clip((np.arange(H)+.5)*h/H-.5, 0, h-1.001); x = ((np.arange(W)+.5)*w/W-.5) % w; yi = y.astype(int); xi = x.astype(int); fy = (y-yi)[:, None]; fx = (x-xi)[None]; x2 = (xi+1) % w
    if a.ndim == 3: fy = fy[..., None]; fx = fx[..., None]
    r0 = a[yi]; r1 = a[yi+1]; return ((r0[:, xi]*(1-fx)+r0[:, x2]*fx)*(1-fy)+(r1[:, xi]*(1-fx)+r1[:, x2]*fx)*fy).astype(np.float32)
_lat = np.random.default_rng(9).random((64, 64, 64), np.float32)
def noise3(p, octaves=4, gain=.5):
    out = 0; amp = 1; tot = 0; p = np.asarray(p, np.float32)
    for o in range(octaves):
        q = p*2**o+17.3*o; i = np.floor(q).astype(np.int32); f = q-i; f = f*f*(3-2*f); a = i & 63; b = (i+1) & 63; r = 0
        for dx, X in ((0, a), (1, b)):
            for dy, Y in ((0, a), (1, b)):
                for dz, Z in ((0, a), (1, b)):
                    r = r+_lat[X[..., 0], Y[..., 1], Z[..., 2]]*(f[..., 0] if dx else 1-f[..., 0])*(f[..., 1] if dy else 1-f[..., 1])*(f[..., 2] if dz else 1-f[..., 2])
        out = out+amp*r; tot += amp; amp *= gain
    return out/tot

class NT:
    def __init__(s, name):
        s.m = D.materials.new(P_+name); s.m.use_nodes = True; s.t = s.m.node_tree; s.p = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED'); s.out = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL')
    def n(s, typ, _in=None, **kw):
        x = s.t.nodes.new('ShaderNode'+typ)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (_in or {}).items(): s.set(x.inputs[k], v)
        return x
    def set(s, sock, v):
        if hasattr(v, 'node'): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, a, b=0.0, clamp=False): x = s.n('Math', operation=op, use_clamp=clamp); s.set(x.inputs[0], a); s.set(x.inputs[1], b); return x.outputs[0]
    def ramp(s, v, a, b, lo=0.0, hi=1.0): return s.n('MapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b): x = s.n('Mix', data_type='RGBA'); s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]
    def noise(s, vec, scale, detail=3): return s.n('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail}).outputs[0]
    def bump(s, h, dist, strength=1.0, nrm=None):
        x = s.n('Bump', {'Height': h, 'Distance': dist, 'Strength': strength})
        if nrm is not None: s.set(x.inputs['Normal'], nrm)
        return x.outputs[0]
    def P(s, **kw):
        for k, v in kw.items(): s.set(s.p.inputs[k.replace('_', ' ')], v)
    @property
    def obj(s): return s.n('TexCoord').outputs['Object']
def c4(*c): return (*c, 1.0)

ROOT = empty('ROOT', size=.03); GN = Vector((0, .547, -.837)).normalized()
J = Vector((0, .0887, -.060))
MIR = empty('MIRROR', J, ROOT, .02); NECK_Y = .0745

R = 24.0
def seam(t, A=.40): a = np.pi/2-(np.pi/2-A)*np.cos(t); b = t/2+A*np.sin(2*t); return np.stack([np.sin(a)*np.cos(b), np.sin(a)*np.sin(b), np.cos(a)], -1)
tt = np.linspace(0, 4*np.pi, 40001); cc = seam(tt); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cc, axis=0), axis=1))]; NS = 4320; NST = 108; SLEN = sl[-1]*R; PITCH = SLEN/NST
ts = np.interp(np.arange(NS)*sl[-1]/NS, sl, tt); C = seam(ts); C /= np.linalg.norm(C, axis=1)[:, None]
T = np.roll(C, -1, 0)-np.roll(C, 1, 0); T -= C*(T*C).sum(1)[:, None]; T /= np.linalg.norm(T, axis=1)[:, None]; B = np.cross(C, T)
ROT = np.array(Matrix.Rotation(.62, 3, 'X') @ Matrix.Rotation(.35, 3, 'Y')); C, T, B = C@ROT.T, T@ROT.T, B@ROT.T
print('缝长 %.1f 毫米，%d 针，针距 %.2f' % (SLEN, NST, PITCH), '顶点到缝', round(math.acos(float((C@[0, 0, 1]).max()))*R, 1), '毫米')
def field(p):
    sh = p.shape[:-1]; q = p.reshape(-1, 3).astype(np.float32); idx = np.empty(len(q), np.int32); c_ = C.astype(np.float32).T
    for i in range(0, len(q), 60000): idx[i:i+60000] = (q[i:i+60000]@c_).argmax(1)
    d = np.arcsin(np.clip((q*B[idx]).sum(1), -1, 1))*R; ang = np.arccos(np.clip((q*C[idx]).sum(1), -1, 1))*R; d = np.sign(d)*ang
    s = idx*SLEN/NS+(q*T[idx]).sum(1)*R; return d.reshape(sh), s.reshape(sh)
SKEW = .80
WH = 2.15
def macro(d, s, p):
    a = np.abs(d); u = ((s+.0)/PITCH) % 1; w = np.cos(2*np.pi*(u-.5))
    h = .30*np.exp(-((a-1.15)/.85)**2)*(1-.30*w)-.42*np.exp(-(a/.30)**2)-.10*np.exp(-((a-3.2)/.9)**2)
    h += .22*(noise3(p*1.7+9, 2)-.5)*2
    for c, r, dep in (((.55, .74, .38), .30, .42), ((-.86, .10, -.50), .24, .30), ((.2, -.9, -.39), .27, .35), ((-.30, .62, -.72), .20, .26)):
        c = np.array(c)/np.linalg.norm(c); g = np.arccos(np.clip(p@c, -1, 1)); h = h-dep*st(r-g, 0, r*.8)*(.6+.8*noise3(p*9+4, 2))
    return h

NQ = 128; g = np.tan(np.linspace(-np.pi/4, np.pi/4, NQ+1)); gu, gv = np.meshgrid(g, g, indexing='ij'); one = np.ones_like(gu)
V = np.concatenate([np.stack(x, -1).reshape(-1, 3) for x in ((gu, gv, one), (gv, gu, -one), (one, gu, gv), (-one, gv, gu), (gv, one, gu), (gu, -one, gv))]); V /= np.linalg.norm(V, axis=1)[:, None]
F = np.concatenate([grid_faces(NQ+1, NQ+1, False, k*(NQ+1)**2) for k in range(6)])[:, ::1]
key, first, inv = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True); V = V[first]; F = inv.reshape(-1)[F]
nf = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); fl = (nf*V[F[:, 0]]).sum(1) < 0; F[fl] = F[fl][:, ::-1]
dv, sv = field(V); BV = V*(R+macro(dv, sv, V))[:, None]/1000

W, H = (1024, 512) if os.environ.get('S09_FAST') else (4096, 2048)
def sphere(h, w):
    th = (np.arange(h)+.5)/h*np.pi; ph = (np.arange(w)+.5)/w*2*np.pi-np.pi
    return np.stack([np.sin(th)[:, None]*np.cos(ph)[None], np.sin(th)[:, None]*np.sin(ph)[None], np.repeat(-np.cos(th)[:, None], w, 1)], -1).astype(np.float32)
def ball_tex():
    ql = sphere(H//4, W//4); q = sphere(H, W)

    c_ = C.astype(np.float32); cl = np.empty(ql.shape[:2], np.int32)
    for i in range(0, H//4, 32): cl[i:i+32] = (ql[i:i+32].reshape(-1, 3)@c_.T).argmax(1).reshape(-1, W//4)
    ci = np.repeat(np.repeat(cl, 4, 0), 4, 1); best = np.full((H, W), -2, np.float32); bi = ci.copy()
    for o_ in range(-9, 10):
        k = (ci+o_) % NS; dt = (q*c_[k]).sum(-1); m = dt > best; best[m] = dt[m]; bi[m] = k[m]
    d = np.sign((q*B[bi].astype(np.float32)).sum(-1))*np.arccos(np.clip(best, -1, 1))*R; s = bi*(SLEN/NS)+(q*T[bi].astype(np.float32)).sum(-1)*R; ad_ = np.abs(d)
    print('缝距算完', int(time.time()-T0))
    def L(sc, o_, off=0, g_=.5): return up(noise3(ql*sc+off, o_, g_), H, W)
    n1, n2, n3 = L(1.6, 4, 3), L(4.5, 5, 11), L(13, 4, 23); n4 = noise3(q*70, 3)
    im = D.images.load(DISP); lw, lh = im.size; lea = np.empty(lw*lh*4, np.float32); im.pixels.foreach_get(lea); lea = lea.reshape(lh, lw, 4)[..., 0]; D.images.remove(im); lea = (lea-lea.mean())/lea.std()
    def smp(u, v):
        x = (u*lw) % lw; y = (v*lh) % lh; xi = x.astype(int) % lw; yi = y.astype(int) % lh; fx = x-np.floor(x); fy = y-np.floor(y); a = lea; x2 = (xi+1) % lw; y2 = (yi+1) % lh
        return (a[yi, xi]*(1-fx)+a[yi, x2]*fx)*(1-fy)+(a[y2, xi]*(1-fx)+a[y2, x2]*fx)*fy
    w3 = np.abs(q)**6; w3 /= w3.sum(-1, keepdims=True); k = R/52.0
    leather = (w3[..., 0]*smp(q[..., 1]*k, q[..., 2]*k)+w3[..., 1]*smp(q[..., 0]*k+.37, q[..., 2]*k)+w3[..., 2]*smp(q[..., 0]*k+.11, q[..., 1]*k+.6)).astype(np.float32); del w3
    uu = (s/PITCH) % 1; side = d > 0

    def du(x): return ((x+.5) % 1-.5)*PITCH
    hole = np.exp(-(((ad_-WH)/.34)**2+(du(uu-.5+SKEW/PITCH)/.34)**2)); line = np.exp(-(du(uu-.5+SKEW/PITCH*ad_/WH)/.42)**2)*st(WH+.3-ad_, 0, .5)
    h = .020*leather*(.45+.8*n3)*(1-.55*st(n1, .5, .7))-.42*hole-.13*line+.020*(n4-.5)

    h -= .035*st(4.6-ad_, 0, 2.2)*st(ad_, 1.9, 2.6)*np.exp(-(du(uu-.5+SKEW/PITCH+.10*(n3-.5))/.22)**2)

    scr = np.zeros((H, W), np.float32); gouge = np.zeros((H, W), np.float32)
    def stroke(A, pts, w_, val, soft=.6):
        for i in range(len(pts)):
            p0 = pts[i]; th = math.acos(max(-1, min(1, -p0[2]))); y = th/np.pi*H; x = (math.atan2(p0[1], p0[0])+np.pi)/(2*np.pi)*W; r = w_/R/np.pi*H*1.8+1.5; rx = min(W/2-1, r/max(.05, math.sin(th)))
            ys = np.arange(max(0, int(y-r)), min(H, int(y+r)+2)); xs = np.arange(int(x-rx), int(x+rx)+2) % W
            dd = np.arccos(np.clip(q[np.ix_(ys, xs)]@np.asarray(p0, np.float32), -1, 1))*R; vv = val[i] if np.ndim(val) else val
            A[np.ix_(ys, xs)] = np.maximum(A[np.ix_(ys, xs)], vv*np.clip(1-(dd/w_-1+soft)/soft, 0, 1))
    def arc(c, a, l, bend=0.0, n=40):
        c = np.array(c, float); c /= np.linalg.norm(c); e = np.cross([0, 0, 1], c); e /= np.linalg.norm(e); f_ = np.cross(c, e); o = []
        for i in range(n): u = (i/(n-1)-.5)*l/R; v = bend*u*u*R; x = c+e*(math.cos(a)*u-math.sin(a)*v)+f_*(math.sin(a)*u+math.cos(a)*v); o.append(x/np.linalg.norm(x))
        return o
    for i in range(90):
        c = RNG.normal(size=3); l = RNG.uniform(2, 14); n = int(l*22); stroke(scr, arc(c, RNG.normal(.5, .7), l, RNG.normal(0, .02), n), RNG.uniform(.05, .13), RNG.uniform(.25, 1)*np.clip(np.sin(np.linspace(0, np.pi, n))*1.5, 0, 1))
    for c, a, l, n in (((.62, .70, .30), .3, 7, 5), ((-.35, .85, -.2), 1.1, 5, 4), ((-.9, .1, -.4), .2, 8, 6), ((.1, -.95, -.35), .9, 6, 5), ((.8, -.5, .1), -.4, 5, 3)):
        for j in range(n*3):
            cc_ = np.array(c)+RNG.normal(0, .07, 3); stroke(gouge, arc(cc_, a+RNG.normal(0, .12), l*RNG.uniform(.3, 1), 0, 120), RNG.uniform(.07, .22), RNG.uniform(.3, 1))
    gouge *= st(n4, .25, .55); h -= .035*scr+.10*gouge*(.5+n4)
    crack = st(.035-np.abs(L(9, 4, 41, .6)-.5), 0, .03)*st(n2, .50, .62); h -= .035*crack*(.4+n4)

    ph = q@np.array([.30, .93, .10], np.float32)
    base = np.array([.50, .385, .225], np.float32)*np.where(side, 1.0, .90)[..., None]*np.where(side[..., None], 1, np.array([1.0, .965, .90], np.float32))
    c = base*(.66+.62*n2)[..., None]*(1+.03*np.clip(leather, -2.5, 2))[..., None]
    oil = st(n1, .46, .66)*(.55+.45*n3); c *= 1-oil[..., None]*np.array([.42, .53, .66], np.float32)
    grime = st(n2*.55+n3*.45, .50, .66)*st(n4, .2, .6); near = np.exp(-(ad_/1.9)**2); g_ = np.clip(.50*grime+.55*near*(.4+n3)+.7*hole+.9*np.exp(-(ad_/.30)**2)+.4*line*near+.35*np.clip(-leather, 0, 2)*.5*(.4+oil), 0, .93)
    c = c*(1-g_[..., None])+np.array([.060, .040, .024], np.float32)*g_[..., None]
    c = c*(1-.55*crack[..., None])+np.array([.05, .033, .02], np.float32)*.55*crack[..., None]
    c = c*(1-.55*scr[..., None])+np.array([.10, .07, .045], np.float32)*.55*scr[..., None]
    gg = np.clip(gouge, 0, 1)[..., None]*.62; c = c*(1-gg)+(np.array([.42, .35, .26], np.float32)*(.45+.8*n4[..., None]))*gg
    grn = np.clip(st(np.sin(8*0+n1*9), .82, .98)*st(n3, .52, .7), 0, 1)*.35; c = c*(1-grn[..., None])+np.array([.10, .115, .045], np.float32)*grn[..., None]

    ink = np.zeros((H, W), np.float32); ic = np.array([-.42, .88, .20]); ic /= np.linalg.norm(ic); ie = np.cross([0, 0, 1], ic); ie = -ie/np.linalg.norm(ie); iu = np.cross(ie, ic)*1.0; iu = iu if iu[2] > 0 else -iu
    def on(x, y): p = ic+ie*(x/R)+iu*(y/R); return p/np.linalg.norm(p)
    a = np.linspace(0, 2*np.pi, 1500); stroke(ink, [on(9.2*math.cos(t), 6.4*math.sin(t)) for t in a], .26, .9); stroke(ink, [on(8.3*math.cos(t), 5.6*math.sin(t)) for t in a[::1]], .10, .7)
    t = np.linspace(0, 1, 1500); X = (t-.5)*12.6; Y = 2.0*np.sin(t*31)*(1-.45*t)*(.6+.4*np.sin(t*9+1))+.12*X; X = X+.55*np.cos(t*31+.5); stroke(ink, [on(x, y) for x, y in zip(X, Y)], .30, .30+.6*np.abs(np.sin(t*31*.5+.4)))
    t = np.linspace(0, 1, 500); stroke(ink, [on((x-.45)*10, -3.4+.9*math.sin(x*3)) for x in t], .30*1.0, .8*np.sin(np.pi*t)**.4)
    keep = st(n3*.6+n4*.4, .40, .60)*st(L(3.1, 3, 77), .36, .60); ink = ink*(.24+.76*keep)*(1-.8*np.clip(gouge+scr, 0, 1))*np.clip(1+.35*leather, .3, 1.3); ink = np.clip(ink, 0, .8)[..., None]
    c = c*(1-ink)+(c*np.array([.18, .30, .72], np.float32)+np.array([.008, .016, .050], np.float32))*ink
    halo = np.exp(-(np.arccos(np.clip(q@ic.astype(np.float32), -1, 1))*R/8.5)**4)[..., None]*.10; c = c*(1-halo)+c*np.array([.6, .75, 1.05], np.float32)*halo

    top = np.arccos(np.clip(q[..., 2], -1, 1))*R; rust = np.exp(-(top/2.6)**2)*(.5+n3)*.8; run = np.clip(rust, 0, .8)[..., None]; c = c*(1-run)+np.array([.10, .040, .014], np.float32)*run
    c = c*(.88+.24*n4)[..., None]
    rough = np.clip(.62-.27*oil+.10*(n3-.5)+.12*(n4-.5)+.18*gouge+.06*scr+.10*grime-.02*leather-.05*ink[..., 0], .22, .92)
    I_C = save_img('皮_颜色', srgb(c), True, 92); I_R = save_img('皮_粗糙', rough, False, 86)
    sin_ = np.maximum(.02, np.sin((np.arange(H)+.5)/H*np.pi))[:, None]; px_ = np.pi*R/H
    gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*px_*sin_); gy = np.gradient(h, axis=0)/px_; nn = np.stack([-gx, -gy, np.ones_like(h)], -1); nn[:6] = nn[-6:] = (0, 0, 1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    print('法线坡度 95%%: %.2f' % np.percentile(np.hypot(gx, gy), 95)); I_N = save_img('皮_法线', nn*.5+.5, False, 93)
    return I_C, I_R, I_N
I_C, I_R, I_N = cached('ball', ('皮_颜色', '皮_粗糙', '皮_法线'), (True, False, False), ball_tex)

m = NT('leather'); uvn = m.n('UVMap', uv_map='UV').outputs[0]
def tex(m, im, uv): return m.n('TexImage', {'Vector': uv}, image=im, extension='REPEAT', interpolation='Cubic').outputs[0]
nm = m.n('NormalMap', {'Color': tex(m, I_N, uvn), 'Strength': 1.0}, uv_map='UV').outputs[0]
m.P(Base_Color=tex(m, I_C, uvn), Roughness=tex(m, I_R, uvn), Normal=m.bump(m.noise(m.obj, 9000, 2), .00002, .5, nm), Specular_IOR_Level=.42, Sheen_Weight=.10, Sheen_Roughness=.5, Subsurface_Weight=.06, Subsurface_Scale=.0008); M_LEA = m.m

PIV_L = Vector((.0032, NECK_Y, -.0660)); PIV = empty('PIVOT', PIV_L, ROOT, .012); LEN = PD.LENGTH; EYE_Z = -(LEN-.0240-.0062)
SPIN = empty('SPIN', (0, 0, EYE_Z), PIV, .008); BC = np.array([0, 0, -(LEN+EYE_Z)])
ball = mesh('BALL', BV+BC, F, [M_LEA], SPIN); uv = ball.data.uv_layers.new(name='UV')
uvv = np.stack([(np.arctan2(V[:, 1], V[:, 0])+np.pi)/(2*np.pi), np.arccos(np.clip(-V[:, 2], -1, 1))/np.pi], -1); fu = uvv[F]; wrap = (fu[..., 0].max(1)-fu[..., 0].min(1)) > .5; fx = fu[..., 0]; fx[wrap] = np.where(fx[wrap] < .5, fx[wrap]+1, fx[wrap]); fu[..., 0] = fx
pole = np.hypot(V[F][..., 0], V[F][..., 1]) < 1e-6
for i, j in zip(*np.nonzero(pole)): fu[i, j, 0] = np.delete(fu[i, :, 0], j).mean()
uv.data.foreach_set('uv', (np.round(fu*2**16)/2**16).reshape(-1).astype(np.float32))

m = NT('redthread'); a = m.n('Attribute', attribute_name='v').outputs['Fac']; o = m.obj
col = m.mix(m.ramp(a, .0, 1.0), c4(.215, .016, .011), c4(.085, .014, .010)); col = m.mix(m.math('MULTIPLY', m.ramp(m.noise(o, 420, 4), .50, .70), .75), col, c4(.045, .022, .014)); col = m.mix(m.math('MULTIPLY', m.ramp(m.noise(o, 1500, 2), .58, .75), .5), col, c4(.30, .11, .075))
m.P(Base_Color=col, Roughness=.62, Sheen_Weight=.35, Sheen_Roughness=.4, Specular_IOR_Level=.35, Normal=m.bump(m.noise(o, 5200, 3), .00006, .8)); M_RED = m.m
bg = Bag(); fz = Bag(); rs = np.random.default_rng(108)
def surf(d_, s_, lift):
    i = int(round(s_/SLEN*NS)) % NS; ds = s_-round(s_/SLEN*NS)*SLEN/NS; p = C[i]*math.cos(d_/R)+B[i]*math.sin(d_/R)+T[i]*ds/R; p /= np.linalg.norm(p); a_ = abs(d_)
    hh = float(macro(np.array(d_), np.array(s_), p)); return p*(R+hh+lift)
broken = {(17, 1), (18, 1), (18, -1), (43, -1), (71, 1), (72, 1), (96, -1)}; TR = .185
def strands(path, bag, v, r=TR, turns=5.0, sides=6, phase=0.0, taper=False):
    p = np.asarray(path); n = len(p); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; e = p/np.linalg.norm(p, axis=1)[:, None]; b = np.cross(t, e); b /= np.linalg.norm(b, axis=1)[:, None]; e = np.cross(b, t)
    for k in (0, 1):
        w = phase+np.pi*k+np.linspace(0, turns*2*np.pi, n); f_ = np.ones(n) if not taper else np.linspace(1, 1.8, n); q_ = p+(e*np.cos(w)[:, None]+b*np.sin(w)[:, None])*(r*.72*f_)[:, None]
        X, Fc = tube(q_/1000+BC, r*(np.ones(n) if not taper else np.linspace(1, .45, n))/1000, sides); bag.add(X, Fc, v)
for i in range(NST):
    for sd in (-1, 1):
        s1 = (i+.5)*PITCH; s0 = s1-SKEW; j = rs.normal(0, .07, 3); u = np.linspace(0, 1, 15); v = float(np.clip(rs.beta(1.6, 2.2), 0, 1)); w_ = WH+rs.normal(0, .06)
        if (i, sd) in broken:
            for a0, a1, hgt in ((0, .36, 1.5+rs.random()), (1, .72, .8+rs.random()*.8)):
                uu_ = np.linspace(a0, a1, 12); q_ = np.linspace(0, 1, 12); pt = [surf(sd*w_*(1-x), s0+(s1-s0)*x+rs.normal(0, .02), -.30+.50*min(1, y*4)+hgt*y**2.2) for x, y in zip(uu_, q_)]; strands(pt, bg, .15, turns=2.2, taper=True)
                e_ = np.array(pt[-1]); dr = e_-np.array(pt[-3]); dr /= np.linalg.norm(dr)
                for _ in range(9): g0 = dr+rs.normal(0, .55, 3); L_ = rs.uniform(.5, 1.7); bend = rs.normal(0, .5, 3); X, Fc = tube(np.array([e_+(g0*x+bend*x*x)*L_ for x in np.linspace(0, 1, 7)])/1000+BC, .022/1000, 4); fz.add(X, Fc, .1)
            continue
        slack = max(0, rs.normal(0, .06))
        pt = [surf(sd*w_*(1-x)+j[0]*x*(1-x), s0+j[1]*.5+(s1-s0)*x+j[2]*x*(1-x), .17+slack*math.sin(math.pi*x)-.75*max(0, 1-x/.13)**1.5-.55*max(0, (x-.84)/.16)**1.5) for x in u]; strands(pt, bg, v, phase=rs.random()*6)
        if rs.random() < .55:
            for _ in range(rs.integers(1, 4)):
                e_ = np.array(pt[rs.integers(3, 12)]); g0 = e_/np.linalg.norm(e_)*.5+rs.normal(0, .6, 3); L_ = rs.uniform(.25, .8); bend = rs.normal(0, .5, 3); X, Fc = tube(np.array([e_+(g0*x+bend*x*x)*L_ for x in np.linspace(0, 1, 5)])/1000+BC, .016/1000, 3); fz.add(X, Fc, .1)
sti = bg.make('STITCHES', [M_RED], parent=SPIN); fzo = fz.make('STITCH_FUZZ', [M_RED], parent=SPIN)

def metal(name, colr, dark, rough, scale=900):
    m = NT(name); o = m.obj; n = m.ramp(m.noise(o, scale*.35, 4), .42, .66); m.P(Base_Color=m.mix(n, c4(*colr), c4(*dark)), Metallic=m.ramp(n, 0, 1, 1.0, .55), Roughness=m.ramp(m.noise(o, scale, 3), .3, .7, rough, rough+.28), Normal=m.bump(m.noise(o, scale*3, 3), .00003, .6)); return m.m
M_BR = metal('brass', (.56, .37, .15), (.10, .060, .028), .24); M_ST = metal('steel', (.46, .45, .43), (.09, .065, .045), .28)
bg = Bag(); rr = 2.35; wr = .52
a = np.linspace(-np.pi/2+.10, 1.5*np.pi-.34, 64); pth = np.stack([rr*np.cos(a), 0*a, rr*np.sin(a)], -1); shank = np.array([[0, 0, z] for z in np.linspace(-7.6, -rr-.35, 10)]); X, Fc = tube(np.r_[shank, pth]/1000, wr/1000, 14); bg.add(X, Fc)
z = np.linspace(-6.3, -rr-.9, 160); w = z*2*np.pi/.75; X, Fc = tube(np.stack([.56*np.cos(w), .56*np.sin(w), z], -1)/1000, .10/1000, 5); bg.add(X, Fc)
pr = [(0, .1), (1.1, .1), (2.35, -.02), (2.6, -.16), (2.6, -.34), (2.4, -.45), (0, -.45)]; a = np.arange(48)*2*np.pi/48; zc = -5.75
X = np.array([[r_*math.cos(t), r_*math.sin(t), zc+z_] for r_, z_ in pr for t in a])/1000; bg.add(X, grid_faces(len(pr), 48).tolist()); eye = bg.make('SCREW_EYE', [M_BR], parent=SPIN)

m = NT('cord'); o = m.obj; uvc = m.n('UVMap', uv_map='UV').outputs[0]; a = m.n('Attribute', attribute_name='v').outputs['Fac']
wv = m.n('TexWave', {'Vector': uvc, 'Scale': 1.0, 'Distortion': 1.2, 'Detail': 2.0, 'Detail Scale': 2.0}, wave_type='BANDS', bands_direction='DIAGONAL').outputs[1]
col = m.mix(m.ramp(m.noise(o, 260, 4), .35, .68), c4(.27, .195, .115), c4(.10, .066, .038)); col = m.mix(m.math('MULTIPLY', m.ramp(wv, .5, .0), .55), col, c4(.035, .023, .014)); col = m.mix(m.ramp(a, .55, 1.0, 0.0, .85), col, c4(.038, .026, .018))
m.P(Base_Color=col, Roughness=.74, Sheen_Weight=.3, Sheen_Roughness=.45, Specular_IOR_Level=.3, Normal=m.bump(m.math('ADD', wv, m.math('MULTIPLY', m.noise(o, 6000, 3), .5)), .00006, .9)); M_CORD = m.m
CR = .80
def braid(path, bag, uvs, pitch=4.6, r=CR, v=0.0, sides=8, per=14):
    """render script"""
    p = np.asarray(path, float); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(8, int(L_[-1]/pitch*per)); x = np.linspace(0, L_[-1], n); p = np.stack([np.interp(x, L_, p[:, k]) for k in range(3)], -1)
    for _ in range(2): p[1:-1] = (p[:-2]+2*p[1:-1]+p[2:])/4
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u_ = np.cross(t[0], [.2, .95, .1]); u_ /= np.linalg.norm(u_); U = [u_]
    for i in range(1, n): u_ = u_-t[i]*(u_@t[i]); u_ /= np.linalg.norm(u_); U.append(u_)
    U = np.array(U); W_ = np.cross(t, U); vv = np.broadcast_to(np.asarray(v, float), (len(np.atleast_1d(v)),)); vv = np.interp(x, np.linspace(0, L_[-1], len(vv)), vv) if len(vv) > 1 else np.full(n, vv[0])
    for k in range(3):
        w = 2*np.pi*(x/pitch+k/3); q_ = p+U*(r*.62*np.sin(w))[:, None]+W_*(r*.50*np.sin(2*w))[:, None]; X, Fc = tube(q_/1000, r*.50/1000, sides); uvs.append(np.stack(np.broadcast_arrays((x/.42)[:, None], (np.arange(sides)/sides*3)[None]), -1).reshape(-1, 2)); bag.add(X, Fc, np.repeat(vv, sides))
def set_uv(o, uvs):
    uv = np.concatenate(uvs); l = o.data.uv_layers.new(name='UV'); vi = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', (np.round(uv[vi]*256)/256).reshape(-1).astype(np.float32))
def fray(bag, uvs, p, d_, n=26, l=5.0, spread=.35, seed=1):
    r_ = np.random.default_rng(seed)
    for _ in range(n):
        g0 = np.array(d_)+r_.normal(0, spread, 3); b_ = r_.normal(0, .35, 3); L_ = l*r_.uniform(.5, 1); X, Fc = tube(np.array([np.array(p)+r_.normal(0, .25, 3)*0+(g0*x+b_*x*x+np.array([0, 0, -.35*x*x]))*L_ for x in np.linspace(0, 1, 8)])/1000, .035/1000, 4); bag.add(X, Fc, .1); uvs.append(np.zeros((len(X), 2)))
bg = Bag(); uvs = []; EZ = EYE_Z*1000
zt = EZ+rr-wr
x = np.linspace(0, 1, 40); top_z = -.4; kn = EZ+rr+7.0
main = np.stack([.18*np.sin(x*7), .12*np.sin(x*5+1), top_z+(kn-top_z)*x], -1); braid(main, bg, uvs, v=np.r_[.55, np.full(14, .1), .5])
a = np.linspace(0, 2*np.pi, 40); lp = np.stack([1.55*np.sin(a)*0, 1.35*np.sin(a), (kn+zt-.9)/2+(kn-zt+.9)/2*np.cos(a)], -1); braid(lp, bg, uvs, v=.45, r=CR*.95)
a = np.linspace(0, 2*np.pi*4.1, 150); braid(np.stack([(CR*1.75)*np.cos(a), (CR*1.95)*np.sin(a), kn-1.6+5.6*a/a[-1]+.25*np.sin(a*1.3)], -1), bg, uvs, v=.35)
e = np.array([1.5, -.9, kn+4.2]); tg = np.array([e+np.array([1.5*x_+1.6*x_*x_, -1.6*x_, 1.8*x_-4.6*x_*x_]) for x_ in np.linspace(0, 1.25, 14)]); braid(tg, bg, uvs, v=.2); fray(bg, uvs, tg[-1], (tg[-1]-tg[-3])/np.linalg.norm(tg[-1]-tg[-3])*.8, 34, 4.2, .33)
cord = bg.make('CORD', [M_CORD], parent=PIV); set_uv(cord, uvs)

def plastic(name, base=(.013, .013, .014), rough=.40, grain=1450, depth=.00005):
    m = NT(name); o = m.obj; vo = m.n('TexVoronoi', {'Vector': o, 'Scale': grain, 'Randomness': 1.0}, feature='SMOOTH_F1').outputs[0]
    w = m.n('Attribute', attribute_name='wear').outputs['Fac']; g0 = m.n('Attribute', attribute_name='plain').outputs['Fac']
    gz = m.n('SeparateXYZ', {0: m.n('NewGeometry').outputs['Normal']}).outputs[2]; up_ = m.ramp(gz, .35, .95); nn = m.noise(o, 90, 5); nf = m.noise(o, 2600, 2)
    dust = m.math('MULTIPLY', up_, m.ramp(m.math('ADD', m.math('MULTIPLY', nn, .6), m.math('MULTIPLY', nf, .5)), .42, .72, .05, .55))
    pit = m.math('MULTIPLY', m.ramp(vo, .55, .85), .22); sc = m.math('MULTIPLY', m.ramp(m.noise(m.n('Mapping', {'Vector': o, 'Scale': (220, 900, 2600), 'Rotation': (0, .3, .2)}).outputs[0], 1.0, 2), .66, .74), .35)
    col = m.mix(m.math('ADD', dust, pit, True), c4(*base), c4(.13, .115, .095)); col = m.mix(m.math('MULTIPLY', sc, .5), col, c4(.07, .068, .065))
    ro = m.math('SUBTRACT', m.ramp(nn, .3, .7, rough-.05, rough+.14), m.math('MULTIPLY', w, .20)); ro = m.math('ADD', ro, m.math('MULTIPLY', dust, .5), True)
    amt = m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('MULTIPLY', w, .65)), m.math('SUBTRACT', 1.0, g0)); hh = m.math('SUBTRACT', m.math('MULTIPLY', m.math('MULTIPLY', vo, -1.0), amt), m.math('MULTIPLY', sc, .4))
    m.P(Base_Color=col, Roughness=ro, Normal=m.bump(hh, depth, 1.0), Specular_IOR_Level=.5); return m.m
M_PL = plastic('plastic'); M_PL2 = plastic('plastic_smooth', (.010, .010, .011), .30, 2600, .00002)
def lathe_box(prof, ax, ay, az, org, n=64, ex=4.0):
    """render script"""
    a = np.arange(n)*2*np.pi/n; c_, s_ = np.cos(a), np.sin(a); V = []
    for w_, h_, z_ in prof: x = w_*np.sign(c_)*np.abs(c_)**(2/ex); y = h_*np.sign(s_)*np.abs(s_)**(2/ex); V.append(np.array(org)+x[:, None]*ax+y[:, None]*ay+z_*az)
    F = grid_faces(len(prof), n).tolist(); return np.concatenate(V), F+[list(range(n))[::-1], [(len(prof)-1)*n+i for i in range(n)]]
gn = np.array(GN); gx_ = np.array([1., 0, 0]); gy_ = np.cross(gn, gx_)
bg = Bag(); X, Fc = lathe_box([(.0106, .0128, .0000), (.0108, .0130, .0003), (.0104, .0126, .0007)], gx_, gy_, gn, (0, 0, 0), ex=2.6); bg.add(X, Fc, 0, 2)
X, Fc = lathe_box([(.0092, .0113, .0006), (.0094, .0115, .0010), (.0094, .0115, .0030), (.0091, .0112, .0034)], gx_, gy_, gn, (0, 0, 0), ex=2.8); bg.add(X, Fc, 0, 1)
X, Fc = lathe_box([(.0112, .0138, .0022), (.0117, .0143, .0028), (.0118, .0144, .0075), (.0114, .0140, .0092), (.0100, .0124, .0112), (.0078, .0096, .0126), (.0060, .0066, .0134)], gx_, gy_, gn, (0, 0, 0), 72, 3.2); bg.add(X, Fc, 0, 0)
sp = gn*.0062+gx_*.0118
a = np.arange(28)*2*np.pi/28; ring = lambda r_, x_: np.array([sp+gx_*x_+gy_*r_*math.cos(t)+gn*r_*math.sin(t) for t in a])
hexr = np.array([.00125*math.cos(math.pi/6)/math.cos((t % (math.pi/3))-math.pi/6) for t in a]); hx = lambda x_, k_=1: np.array([sp+gx_*x_+(gy_*math.cos(t)+gn*math.sin(t))*h_*k_ for t, h_ in zip(a, hexr)])
bg.add(np.concatenate([ring(.0026, -.001), ring(.0026, .0004), ring(.0023, .0007), hx(.0007), hx(-.0008), hx(-.0009, .01)]), grid_faces(6, 28).tolist(), 0, 1)
b0 = gn*.0125; b1 = np.array([0, .030, -.046]); b2 = np.array([0, .056, -.0600]); b3 = np.array(J)-[0, .0045, 0]; u = np.linspace(0, 1, 48)[:, None]; arm = (1-u)**3*b0+3*u*(1-u)**2*b1+3*u*u*(1-u)*b2+u**3*b3
ur = u[:, 0]; X, Fc = tube(arm, .0058-.0012*np.sin(np.pi*np.clip(ur*1.15, 0, 1))+.0011*np.exp(-((ur-1)/.10)**2)+.0009*np.exp(-(ur/.06)**2), 32); bg.add(X, Fc, 0, 0)
u_, v_ = np.meshgrid(np.linspace(.02, np.pi-.02, 24), np.arange(32)*2*np.pi/32, indexing='ij'); bl = np.stack([np.sin(u_)*np.cos(v_), np.cos(u_), np.sin(u_)*np.sin(v_)], -1).reshape(-1, 3)*.0072+np.array(J); bg.add(bl, grid_faces(24, 32).tolist(), 0, 1)
m = NT('adhesive'); m.P(Base_Color=c4(.10, .085, .05), Roughness=.35, Transmission_Weight=.0, Alpha=1.0); M_AD = m.m
stem = bg.make('STEM', [M_PL2, M_ST, M_AD], parent=ROOT); attr(stem, 'wear', np.full(len(stem.data.vertices), .3)); stem.data.set_sharp_from_angle(angle=math.radians(38))

bg = Bag(); uvs = []; iy = np.interp(NECK_Y, arm[:, 1], np.arange(48)); ac = np.array([np.interp(iy, np.arange(48), arm[:, k]) for k in range(3)]); tn = np.array([np.interp(iy, np.arange(48), np.gradient(arm, axis=0)[:, k]) for k in range(3)]); tn /= np.linalg.norm(tn); sx_ = np.array([1., 0, 0]); sz_ = np.cross(sx_, tn); sz_ = sz_ if sz_[2] > 0 else -sz_
rad = float(np.interp(iy, np.arange(48), .0058-.0012*np.sin(np.pi*np.clip(ur*1.15, 0, 1))+.0011*np.exp(-((ur-1)/.10)**2)))*1000+CR*.92; print('缠绳处杆半径+绳', round(rad, 2), '中心', ac*1000)
def ringpt(t, off, r_): return ac*1000+tn*off+(sx_*math.cos(t)+sz_*math.sin(t))*r_
pt = []
for t in np.linspace(-np.pi/2, -np.pi/2+2*np.pi*5.5, 360):
    k = (t+np.pi/2)/(2*np.pi); off = -4.3+1.72*k+.45*math.sin(t*.5+1); r_ = rad+.10*math.sin(3.1*t)
    if k > 4: off = 2.6-(k-4)*3.6; r_ = rad+CR*1.55*st(np.array(k), 4, 4.25)
    pt.append(ringpt(t, off, r_))
braid(pt, bg, uvs, v=.35); kp = np.array(PIV_L)*1000
a = np.linspace(0, 2*np.pi*2.3, 90); braid(np.stack([kp[0]+1.35*np.cos(a)+.3*np.sin(2*a), kp[1]+1.25*np.sin(a), kp[2]+.7-1.7*a/a[-1]+.5*np.sin(a*1.5)], -1), bg, uvs, v=.5)
braid(np.array([ringpt(-np.pi/2-.55, -1.2, rad), ringpt(-np.pi/2-.2, -.6, rad+.5), kp+[-.5, 0, .7], kp+[0, 0, -.3]]).repeat(1, 0), bg, uvs, v=.4)
braid(np.array([ringpt(-np.pi/2+.7, 1.6, rad), ringpt(-np.pi/2+.3, .8, rad+.5), kp+[.5, 0, .7], kp+[0, 0, -.2]]), bg, uvs, v=.4)
tg = np.array([kp+[-1.2-2.6*x_-.8*x_*x_, -1.0*x_, .1+1.0*x_-5.2*x_*x_] for x_ in np.linspace(0, 1.5, 16)]); braid(tg, bg, uvs, v=.25); fray(bg, uvs, tg[-1], (tg[-1]-tg[-3])/np.linalg.norm(tg[-1]-tg[-3])*.8, 34, 4.0, .3, 5)
wrap_ = bg.make('CORD_WRAP', [M_CORD], parent=ROOT); set_uv(wrap_, uvs)

HW, HH = .1225, .0310; NO = 384
def outline(inset=0.0, n=NO):
    a = np.arange(n)*2*np.pi/n; ex = 5.2; c_, s_ = np.cos(a), np.sin(a); x = HW*np.sign(c_)*np.abs(c_)**(2/3.9); z = HH*np.sign(s_)*np.abs(s_)**(2/3.9)
    z = z*(1-.10*(x/HW)**2)+.0016*np.where(z > 0, 1, .35)*(1-(x/HW)**2); p = np.stack([x, z], -1)
    q_ = np.repeat(np.concatenate([p, p[:1]]), 1, 0); l_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q_, axis=0), axis=1))]; w = np.linspace(0, l_[-1], n+1)[:-1]; p = np.stack([np.interp(w, l_, q_[:, k]) for k in (0, 1)], -1)
    for _ in range(3): p = (np.roll(p, 1, 0)+2*p+np.roll(p, -1, 0))/4
    t = np.roll(p, -1, 0)-np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; return p+np.stack([-t[:, 1], t[:, 0]], -1)*inset
G_Y = .0197
prof = [(5.6, 14.0), (5.6, 18.2), (5.3, 18.9), (4.9, 19.7), (4.3, 20.45), (3.4, 21.0), (2.4, 21.1), (1.5, 20.8), (.75, 20.1), (.28, 19.1), (.06, 17.8), (0, 16.2), (0, 14.2), (.0, 13.35), (.10, 13.22), (.34, 13.12), (.36, 12.85), (.12, 12.74), (.02, 12.60), (.02, 11.5), (.25, 9.6), (.8, 7.8), (1.8, 6.1), (3.4, 4.6), (5.8, 3.3)]
bk = [(.74, 2.2), (.62, 1.2), (.50, .45), (.38, -.1), (.27, -.6), (.19, -1.1), (.145, -1.5)]
V_ = []; plain = []
for ins, y in prof: p = outline(ins/1000); V_.append(np.stack([p[:, 0], np.full(NO, y/1000), p[:, 1]], -1)); plain.append(np.full(NO, 1.0 if ins >= 4.9 and y > 13 else 0.0))
pb = outline(.0058)
for k_, y in bk: p = pb*np.array([k_, .35+.65*k_]); V_.append(np.stack([p[:, 0], np.full(NO, y/1000), p[:, 1]], -1)); plain.append(np.zeros(NO))
a = np.arctan2(pb[:, 1]/HH, pb[:, 0]/HW)
for r_, y in ((.0125, -2.4), (.0112, -5.2), (.0102, -5.8), (.0092, -5.6), (.0084, -3.6)): V_.append(np.stack([r_*np.cos(a), np.full(NO, y/1000), r_*np.sin(a)], -1)); plain.append(np.full(NO, .6))
nr = len(V_); X = np.concatenate(V_); Fc = grid_faces(nr, NO); hs = mesh('HOUSING', X, Fc.tolist(), [M_PL], MIR)
import bmesh
def outward(o):
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
outward(hs); nv = np.empty(len(hs.data.polygons)*3); hs.data.polygons.foreach_get('normal', nv); pc = np.empty_like(nv); hs.data.polygons.foreach_get('center', pc); nv = nv.reshape(-1, 3); pc = pc.reshape(-1, 3); sel = np.abs(pc[:, 1]-.0162) < .0012
if (nv[sel]*(pc[sel]*[1, 0, 1])).sum(1).mean() < 0: hs.data.flip_normals(); print('壳法线翻正')
attr(hs, 'plain', np.concatenate(plain)); wx = np.exp(-(((X[:, 0]+.0)/.034)**2)) ; attr(hs, 'wear', np.clip(st(-X[:, 2], .012, .030)*(.35+.65*wx)+.75*st(X[:, 0], .085, .118)+.4*st(-X[:, 0], .095, .12), 0, 1))

LEV = empty('LEVER', (0, .0150, -.0290), MIR, .006); b_ = []
def tongue(w0, w1, prof_, ny=40):
    V = []; n = ny
    for i, (z_, t0, y0) in enumerate(prof_):
        w_ = w0+(w1-w0)*i/(len(prof_)-1); a = np.arange(n)*2*np.pi/n; x = w_*np.sign(np.cos(a))*np.abs(np.cos(a))**(2/5); y = t0*np.sign(np.sin(a))*np.abs(np.sin(a))**(2/3.0); V.append(np.stack([x, y0+y, np.full(n, z_)], -1))
    return np.concatenate(V), grid_faces(len(prof_), n).tolist()+[list(range(n)), [(len(prof_)-1)*n+i for i in range(n)][::-1]]
pf = [(.003, 1.5, 0), (-.0015, 1.5, 0), (-.0030, 1.45, .1), (-.0042, 1.35, .3), (-.0046, 1.75, .35), (-.0051, 1.75, .4), (-.0055, 1.35, .5), (-.0062, 1.32, .6), (-.0066, 1.72, .65), (-.0071, 1.72, .72), (-.0075, 1.30, .8), (-.0082, 1.28, .95), (-.0086, 1.66, 1.0), (-.0091, 1.6, 1.1), (-.0096, 1.2, 1.2), (-.0100, .85, 1.25), (-.0102, .4, 1.3)]
X, Fc = tongue(.0125, .0098, [(z_, t_/1000, y_/1000) for z_, t_, y_ in pf]); lv = mesh('LEVER_TAB', X, Fc, [M_PL2], LEV); outward(lv); attr(lv, 'wear', np.clip(st(-X[:, 2], .003, .008), 0, 1))
X, Fc = tongue(.0150, .0148, [(.003, .0026, 0), (-.0008, .0026, 0), (-.0012, .0023, 0)]); col_ = mesh('LEVER_COLLAR', X, Fc, [M_PL], MIR, (0, .0150, -.0297)); outward(col_); attr(col_, 'plain', np.ones(len(X)))

GW, GH = .240, .080; GI = .0053
def glass_tex():
    TW, TH = (768, 256) if os.environ.get('S09_FAST') else (3072, 1024); xs = (np.arange(TW)+.5)/TW*GW-GW/2; zs = (np.arange(TH)+.5)/TH*GH-GH/2; XX, ZZ = np.meshgrid(xs, zs); XX = XX.astype(np.float32); ZZ = ZZ.astype(np.float32); PX = np.stack([XX, ZZ, 0*XX], -1)
    gp = outline(GI, NO)

    ed = np.full((TH//4, TW//4), 9, np.float32); xl, zl = XX[1::4, 1::4], ZZ[1::4, 1::4]
    for p in gp[::1]: ed = np.minimum(ed, np.hypot(xl-p[0], zl-p[1]))
    ed = np.kron(ed, np.ones((4, 4), np.float32))*1000; ed = (np.roll(ed, 2, 0)+np.roll(ed, -2, 0)+np.roll(ed, 2, 1)+np.roll(ed, -2, 1))/4
    e1, e2, e3 = noise3(PX*70+3, 4), noise3(PX*420+8, 4), noise3(PX*2600+1, 3)

    low = st(ZZ, .008, -.024)*.8+.35*st(np.abs(XX), .08, .115); reach = .15+2.3*st(e1, .52, .76)*(.3+low)+2.2*(e2-.5)*(.4+low)+.7*(e3-.5); black = st(reach-ed, -.05, .40); isl = st(e2*.6+e1*.4, .640, .70)*st(7.5-ed, 0, 5)*(.3+low); black = np.clip(np.maximum(black, isl*.9), 0, 1)*(.80+.2*e3); tan = np.clip(st(reach+1.0-ed, -.1, 1.0)-black, 0, 1)
    for i in range(46):
        x, z = RNG.uniform(-.108, .108), RNG.uniform(-.024, .024); r_ = RNG.uniform(.05, .22)/1000; black = np.maximum(black, .75*np.clip(1.4-np.hypot(XX-x, ZZ-z)/r_, 0, 1)*(1 if abs(z) > .013 else .4))

    def poly(P0, P1, P2, n=260): t = np.linspace(0, 1, n)[:, None]; return (1-t)**2*np.array(P0)+2*t*(1-t)*np.array(P1)+t*t*np.array(P2)
    smear = np.zeros((TH, TW), np.float32)
    def swipe(path, w_, amp, seed):
        nonlocal smear
        p = np.asarray(path); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; bd = np.full((TH//2, TW//2), 9, np.float32); bu = np.zeros_like(bd); bw = np.zeros_like(bd); xl, zl = XX[::2, ::2], ZZ[::2, ::2]; tg_ = np.gradient(p, axis=0); tg_ /= np.linalg.norm(tg_, axis=1)[:, None]
        for i in range(len(p)): dx, dz = xl-p[i, 0], zl-p[i, 1]; r_ = np.hypot(dx, dz); m_ = r_ < bd; bd[m_] = r_[m_]; bu[m_] = L_[i]; bw[m_] = (-dx*tg_[i, 1]+dz*tg_[i, 0])[m_]
        f = noise3(np.stack([bw*2600, bu*16, np.full_like(bw, seed)], -1), 4, .62); env = st(w_-np.abs(bw), 0, w_*.35)*(bd < w_*1.15); fade = (.30+.70*np.exp(-bu/(L_[-1]*.5)))*st(L_[-1]*(1-.25*f)-bu, 0, L_[-1]*.30); r_ = amp*env*fade*st(f, .30, .72); r_ = np.maximum(r_, 0); smear = np.maximum(smear, np.kron(r_, np.ones((2, 2), np.float32)))
    swipe(poly((-.040, -.011), (-.006, .016), (.047, .004)), .0078, .95, 1.7); swipe(poly((.030, .012), (.055, .006), (.082, -.012)), .0050, .38, 8.1); swipe(poly((-.095, .010), (-.075, .013), (-.050, .008)), .0060, .20, 4.4)
    def thumb(cx, cz, rot, amp, w_=.0070, l_=.0098):
        nonlocal smear
        x = (XX-cx)*math.cos(rot)+(ZZ-cz)*math.sin(rot); z = -(XX-cx)*math.sin(rot)+(ZZ-cz)*math.cos(rot); r_ = np.hypot(x, z*.72+.0022*np.exp(-(x/.003)**2)); rg = .5+.5*np.sin(r_*2*np.pi/.00046+5*(noise3(np.stack([x*160, z*160, 0*x+cx*99], -1), 2)-.5)); smear = np.maximum(smear, amp*st(1-np.hypot(x/w_, z/l_), 0, .30)*(st(rg, .30, .75)*.8+.08)*st(e2, .25, .55))
    thumb(-.043, -.013, .5, .85); thumb(.089, -.006, -.35, .55); thumb(.074, -.014, -.2, .30)
    smear = (smear*2+np.roll(smear, 1, 0)+np.roll(smear, 1, 1))/4
    dust = .10*st(e1, .3, .8)+.12*st(3.2-ed, 0, 3)*st(ZZ, .0, -.02)+.30*st(e3, .70, .82)*st(e2, .35, .7)
    for i in range(520):
        x, z = RNG.uniform(-.115, .115), RNG.uniform(-.027, .027); r_ = RNG.uniform(.03, .10)/1000; ix = int((x+GW/2)/GW*TW); iz = int((z+GH/2)/GH*TH); s_ = slice(max(0, iz-3), iz+4), slice(max(0, ix-3), ix+4); dust[s_] = np.maximum(dust[s_], .95*np.clip(1.5-np.hypot(XX[s_]-x, ZZ[s_]-z)/r_, 0, 1))
    for i in range(26):
        x, z, t = RNG.uniform(-.11, .11), RNG.uniform(-.025, .025), RNG.uniform(0, 6.3); l_ = RNG.uniform(.6, 2.4)/1000; b_ = RNG.normal(0, 130)
        for u in np.linspace(-1, 1, 70): px, pz = x+u*l_*math.cos(t)-b_*(u*l_)**2*math.sin(t), z+u*l_*math.sin(t)+b_*(u*l_)**2*math.cos(t); ix = int((px+GW/2)/GW*TW); iz = int((pz+GH/2)/GH*TH); dust[max(0, min(TH-1, iz)), max(0, min(TW-1, ix))] = .7
    return save_img('镜面_油印灰黑斑', np.stack([np.clip(smear, 0, 1), np.clip(dust, 0, 1), np.clip(black, 0, 1)], -1), False, 95)
I_G, = cached('glass', ('镜面_油印灰黑斑',), (False,), lambda: (glass_tex(),))

V_ = [np.array([[0, 0, 0]])]
for ins, y in ((1.62, 0), (.27, -.42), (.0, -.62), (.0, -2.6)): p = outline(GI+ins/1000, NO); V_.append(np.stack([p[:, 0], np.full(NO, y/1000), p[:, 1]], -1))
X = np.concatenate(V_); Fc = [[0, 1+(i+1) % NO, 1+i] for i in range(NO)]; mi = [0]*NO
for k_ in range(3): f_ = grid_faces(2, NO, True, 1+k_*NO); Fc += f_.tolist(); mi += [1 if k_ == 0 else 2]*NO
Fc.append([1+3*NO+i for i in range(NO)]); mi.append(2)
m = NT('mirror'); o = m.obj; sx3 = m.n('SeparateXYZ', {0: o}); uvw = m.n('CombineXYZ', {0: m.math('ADD', m.math('DIVIDE', sx3.outputs[0], GW), .5), 1: m.math('ADD', m.math('DIVIDE', sx3.outputs[2], GH), .5)}).outputs[0]
tx = m.n('TexImage', {'Vector': uvw}, image=I_G, extension='EXTEND', interpolation='Cubic').outputs[0]; sp3 = m.n('SeparateColor', {0: tx}); sm, du_, bk_ = sp3.outputs[0], sp3.outputs[1], sp3.outputs[2]

m.P(Base_Color=m.mix(bk_, c4(.80, .835, .815), c4(.012, .010, .008)), Metallic=m.math('SUBTRACT', 1.0, bk_, True), Roughness=m.ramp(bk_, 0, 1, .004, .25), Coat_Weight=1.0, Coat_IOR=1.52, Coat_Roughness=m.ramp(sm, 0, 1, .004, .16))
gnv = m.n('NewGeometry').outputs['Normal']; upv = m.n('VectorTransform', {0: (0.0, 0.0, 1.0)}, vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD').outputs[0]; sca = m.n('VectorMath', {0: upv}, operation='SCALE'); sca.inputs['Scale'].default_value = .028
m.P(Coat_Normal=m.n('VectorMath', {0: m.n('VectorMath', {0: gnv, 1: sca.outputs[0]}, operation='ADD').outputs[0]}, operation='NORMALIZE').outputs[0])
hz = m.n('BsdfPrincipled', {'Base Color': c4(.78, .80, .77), 'Metallic': 1.0, 'Roughness': .20}); fl_ = m.n('BsdfDiffuse', {'Color': c4(.30, .28, .25)})
mx = m.n('MixShader', {0: m.math('ADD', m.math('MULTIPLY', sm, .42), .012), 1: m.p.outputs[0], 2: hz.outputs[0]}); mx2 = m.n('MixShader', {0: m.math('MULTIPLY', du_, .16), 1: mx.outputs[0], 2: fl_.outputs[0]}); m.t.links.new(mx2.outputs[0], m.out.inputs[0]); M_MI = m.m
m = NT('mirror_bevel'); m.P(Base_Color=m.mix(m.ramp(m.noise(m.obj, 900, 3), .55, .75), c4(.55, .62, .58), c4(.10, .11, .10)), Metallic=1.0, Roughness=.09); M_BV = m.m
m = NT('mirror_edge'); m.P(Base_Color=c4(.010, .022, .017), Roughness=.35); M_ED = m.m
gl = mesh('GLASS', X, Fc, [M_MI, M_BV, M_ED], MIR, (0, G_Y, 0), smooth=False, mi=mi); outward(gl)
if gl.data.polygons[0].normal.y < 0: gl.data.flip_normals(); print('镜片法线翻正')
for p in list(gl.data.polygons)[NO:NO*2]: p.use_smooth = True

ROOT.location = PD.MOUNT; PD.aim(MIR, (.38, .25, 1.22), (0, 1.52, 1.225), (0, G_Y, 0)); ROOT.location = (0, 0, 0); MIR.rotation_euler = MIR.rotation_quaternion.to_euler(); MIR.rotation_mode = 'XYZ'

bpy.context.view_layer.update(); tot = 0; allp = []
for o in COL.objects:
    if o.type == 'MESH':
        tot += len(o.data.polygons); a = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation); allp.append(a); print('%-26s 面 %7d  低 %s 高 %s' % (o.name, len(o.data.polygons), (a.min(0)+PD.MOUNT).round(4), (a.max(0)+PD.MOUNT).round(4)))
from mathutils.bvhtree import BVHTree
def bvh(*ns): V = []; F = []; [(F.extend([[i+len(V) for i in p.vertices] for p in o.data.polygons]), V.extend([o.matrix_world@v.co for v in o.data.vertices])) for o in ns]; return BVHTree.FromPolygons(V, F)
B1 = bvh(hs, gl, lv, col_); print('静止时 绳/球 与镜壳相交面对数', len(bvh(cord).overlap(B1)), len(bvh(ball).overlap(B1)), '；缠绳与镜壳', len(bvh(wrap_).overlap(B1)))
import bmesh as _b
bb = _b.new(); _b.ops.create_uvsphere(bb, u_segments=48, v_segments=24, radius=R/1000+.0001)
for ax_ in ('Y', 'X'):
    for sg in (1, -1):
        for g_ in np.arange(.1, 1.5, .02):
            r_ = Matrix.Rotation(sg*g_, 4, ax_); t_ = bb.copy(); t_.transform(Matrix.Translation(PIV_L) @ r_ @ Matrix.Translation((0, 0, -LEN))); n_ = len(BVHTree.FromBMesh(t_).overlap(B1)); t_.free()
            if n_: print('球碰到镜壳：绕%s %+.2f 弧度' % (ax_, sg*g_)); break
PIV.rotation_euler = (0, 0, 0); print('用时', int(time.time()-T0)); print('总面数', tot, '镜片法线(车身)', [round(v, 3) for v in MIR.matrix_world.to_3x3()@Vector((0, 1, 0))])
D.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0
out = os.path.join(HERE, 's09_prop_baseball.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('存', out, os.path.getsize(out)//1024, 'KB')
