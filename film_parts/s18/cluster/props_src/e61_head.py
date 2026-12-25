# -*- coding: utf-8 -*-
"""render script"""
import math, random, sys, os
import numpy as np
SEED = 1961
TEXDIR = '/opt/重/素材/e61_head/成/'
SRC = '/opt/重/素材/e61_head/tex/'
PI = math.pi
try:
    import bpy
except ImportError:
    bpy = None

def make_textures():
    from PIL import Image, ImageDraw, ImageFilter
    os.makedirs(TEXDIR, exist_ok=True)
    rnd = random.Random(SEED); nr = np.random.default_rng(SEED)

    def load(n, kind='Opacity', size=None):
        im = Image.open(f'{SRC}{n}/{n}_2K-JPG_{kind}.jpg').convert('L')
        return im.resize((size, size), Image.LANCZOS) if size else im
    A = lambda im: np.asarray(im, np.float32) / 255
    I = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))

    S = 2048; big = Image.new('L', (S * 2, S * 2)); d = ImageDraw.Draw(big)
    for i in range(5200):
        x, y, a = rnd.uniform(0, 2 * S), rnd.uniform(0, 2 * S), rnd.uniform(0, 2 * PI)
        L = min(1500, rnd.lognormvariate(5.3, .7)); k = rnd.gauss(0, .0016); v = int(min(255, 26 + 210 * rnd.random() ** 5))
        n = max(4, int(L / 30)); pts = []
        for j in range(n):
            pts.append((x, y)); x += math.cos(a) * 30; y += math.sin(a) * 30; a += k * 30
        for ox in (-2 * S, 0, 2 * S):
            for oy in (-2 * S, 0, 2 * S):
                q = [(p + ox, r + oy) for p, r in pts]
                if max(p for p, _ in q) < 0 or min(p for p, _ in q) > 2 * S or max(r for _, r in q) < 0 or min(r for _, r in q) > 2 * S: continue
                d.line(q, fill=v, width=2 if v > 150 else 1)
    sw = A(big.resize((S, S), Image.BOX))
    sw = np.maximum(sw * 1.25, A(load('Scratches003')) * .8)
    br = A(load('Scratches005')) * .8 + A(load('Scratches001')) * .35
    fp = A(load('Fingerprints009')) * 1.25
    Image.merge('RGB', [I(sw), I(br), I(fp)]).resize((1536, 1536), Image.LANCZOS).save(TEXDIR + 'e61_scratch.jpg', quality=90, subsampling=0)

    W, H = 2048, 1024; X0, X1, Z0, Z1 = -.362, .362, .147, .497
    px = lambda x: (x - X0) / (X1 - X0) * W
    pz = lambda z: (Z1 - z) / (Z1 - Z0) * H
    mm = W / 724.
    yy, xx = np.mgrid[0:H, 0:W]
    wx = X0 + (xx + .5) / W * (X1 - X0); wz = Z1 - (yy + .5) / H * (Z1 - Z0)
    g = lambda cx, cz, sx, sz: np.exp(-((wx - cx) / sx) ** 2 - ((wz - cz) / sz) ** 2)
    f2 = A(load('Fingerprints002').resize((1100, 1100))); f2 = np.tile(f2, (1, 2))[:H, :W]
    sm = np.tile(A(load('Smear003', 'Roughness').rotate(90)), (2, 2)); im = I(sm).rotate(-9, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2)); sm = A(im)[1200:1200 + H, 900:900 + W]
    zone = np.clip(g(.30, .46, .07, .05) + g(-.30, .46, .07, .05) + .8 * g(.21, .33, .05, .06) + .6 * g(-.10, .33, .05, .06) + .5 * g(0, .45, .08, .03) + .25, 0, 1)
    R = f2 * zone * .85 + sm * .38
    hand = load('Fingerprints004')
    for cx, cz, h, rot, st in ((.045, .395, .185, 24, .55), (.245, .235, .17, -62, .4)):
        n = int(h * 1000 * mm); im = hand.resize((n, n), Image.LANCZOS).rotate(rot, expand=True, resample=Image.BICUBIC)
        c = Image.new('L', (W, H)); c.paste(im, (int(px(cx) - im.width / 2), int(pz(cz) - im.height / 2))); c = c.filter(ImageFilter.GaussianBlur(.8))
        R = np.maximum(R, A(c) * st * (.55 + .9 * f2))

    rr = np.hypot(wx - .02, (wz - .20)); arc = np.exp(-((rr - .15) / .028) ** 2) * (wz > .2)
    R *= 1 - .7 * arc
    R = np.maximum(R, arc * sm * .5)

    ss = 2; G = Image.new('L', (W * ss, H * ss)); d = ImageDraw.Draw(G)
    def blob(x, y, r, v, el=1.0):
        n = 14; ph = rnd.random() * 9
        q = [(x + r * (1 + .16 * math.sin(3 * t + ph) + .08 * math.sin(5 * t + 2 * ph)) * math.cos(t), y + r * el * (1 + .13 * math.sin(2 * t + ph)) * math.sin(t)) for t in (2 * PI * k / n for k in range(n))]
        d.polygon(q, fill=int(v * .62)); d.line(q + q[:1], fill=v, width=max(1, int(r * .28)))
    for gx, n in ((.155, 520), (-.155, 330)):
        for i in range(n):
            far = rnd.random() ** 1.6
            x = gx + rnd.gauss(0, .022 + .055 * far); z = .205 + rnd.gauss(0, .02 + .05 * far) - .02 * far
            if z < Z0 + .002: z = Z0 + rnd.random() * .02
            r = min(3.0, rnd.lognormvariate(-.75, .62)) * mm * ss
            v = int(rnd.uniform(70, 235)); X, Y = px(x) * ss, pz(z) * ss
            blob(X, Y, r, v, rnd.uniform(.9, 1.35))
            if r > 1.15 * mm * ss and rnd.random() < .5:
                L = rnd.uniform(8, 55) * mm * ss; w = r * .55; xx_ = X
                m = int(L / 6) + 2; q = []
                for k in range(m):
                    xx_ += rnd.gauss(0, .35); q.append((xx_, Y + L * k / m))
                d.line(q, fill=int(v * .5), width=max(1, int(w)))
                d.line([(a - w * .45, b) for a, b in q], fill=int(v * .8), width=1); d.line([(a + w * .45, b) for a, b in q], fill=int(v * .8), width=1)
                blob(q[-1][0], q[-1][1], w * .8, v)
    G = A(G.filter(ImageFilter.GaussianBlur(.7)).resize((W, H), Image.LANCZOS))

    G = np.maximum(G, np.clip((.156 - wz) / .010, 0, 1) * (.35 + .5 * f2) * .8)

    Bm = Image.new('L', (W * ss, H * ss)); d = ImageDraw.Draw(Bm)
    for i in range(620):
        c = rnd.choice(((.30, .24, .05, .06), (.155, .20, .07, .04), (-.155, .20, .07, .04), (-.30, .22, .04, .06), (0, .3, .3, .12)))
        x, z = rnd.gauss(c[0], c[2]), rnd.gauss(c[1], c[3]); r = min(3.2, rnd.lognormvariate(-.3, .55)) * mm * ss; v = int(rnd.uniform(40, 170))
        X, Y = px(x) * ss, pz(z) * ss
        d.ellipse((X - r, Y - r * 1.1, X + r, Y + r * 1.1), outline=v, width=max(1, int(r * .3)), fill=int(v * .25))
    for i in range(46):
        x = rnd.choice((.30, .155, -.155, -.302)) + rnd.gauss(0, .02); z = rnd.uniform(.26, .38); L = rnd.uniform(20, 110) * mm * ss
        q = []; X, Y = px(x) * ss, pz(z) * ss
        for k in range(30): X += rnd.gauss(0, .5); q.append((X, Y + L * k / 30))
        d.line(q, fill=int(rnd.uniform(25, 90)), width=int(rnd.uniform(1, 5) * ss))
    B = A(Bm.filter(ImageFilter.GaussianBlur(1.0)).resize((W, H), Image.LANCZOS)) * (.5 + .8 * f2)
    Image.merge('RGB', [I(R), I(G), I(B)]).save(TEXDIR + 'e61_panel.jpg', quality=90, subsampling=0)

    w = Image.open(SRC + 'walnut.jpg').convert('RGB').rotate(90).resize((1024, 1024)).crop((0, 0, 512, 1024))
    w.save(TEXDIR + 'e61_wood.jpg', quality=90)
    for f in ('e61_scratch', 'e61_panel', 'e61_wood'): print(f, os.path.getsize(TEXDIR + f + '.jpg') // 1024, 'KB')

if bpy is None:
    if __name__ == '__main__': make_textures()
    sys.exit()

import bmesh
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'sets', 'props', 'e61_head.blend')
YP = -.066
COL = ROOT = None
MAT = {}

def attrs(me, stain=None):
    """render script"""
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(n * 3, np.float32); me.vertex_normals.foreach_get('vector', no); no = no.reshape(-1, 3)
    m = len(me.edges); ed = np.empty(m * 2, np.int32); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    c = np.zeros(n); w = np.zeros(n); a, b = ed[:, 0], ed[:, 1]; v = co[a] - co[b]; L2 = np.maximum((v * v).sum(1), 1e-12); L = np.sqrt(L2)
    ka = 2 * (no[a] * v).sum(1) / L2; kb = -2 * (no[b] * v).sum(1) / L2
    np.add.at(c, a, ka * L); np.add.at(w, a, L); np.add.at(c, b, kb * L); np.add.at(w, b, L); c /= np.maximum(w, 1e-9)
    def put(name, val):
        at = me.attributes.new(name, 'FLOAT', 'POINT'); at.data.foreach_set('value', (np.round(np.clip(val, 0, 1) * 16) / 16).astype(np.float32))
    put('edge', (c - 90) / 500); put('cav', (-c - 60) / 260)
    if stain: put('stain', stain(co))

def emit(name, bm, mat, sharp=35, wn=True, recalc=True, stain=None, M=None, parent=None):
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('e61_' + name); bm.to_mesh(me); bm.free()
    return emit_mesh(name, me, mat, sharp, wn, stain, M, parent)

def emit_mesh(name, me, mat, sharp=35, wn=False, stain=None, M=None, parent=None):
    me.materials.append(MAT[mat])
    if sharp is not None:
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    if mat in ('chrome', 'steel', 'brass', 'copper', 'bakelite'): attrs(me, stain)
    ob = bpy.data.objects.new('e61_' + name, me); COL.objects.link(ob); ob.parent = parent or ROOT
    if M is not None: ob.matrix_local = M
    if wn:
        m = ob.modifiers.new('WN', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 60
    return ob

def frame(p, d, up=(0, 0, 1)):
    z = Vector(d).normalized(); u = Vector(up)
    if abs(z.dot(u)) > .98: u = Vector((0, 1, 0))
    x = u.cross(z).normalized(); m = Matrix((x, z.cross(x), z)).transposed().to_4x4(); m.translation = Vector(p); return m

def fillet(pts, r, n=5, closed=True):
    out = []; N = len(pts)
    for i in range(N):
        p = Vector(pts[i]); ri = r[i] if isinstance(r, (list, tuple)) else r
        if (not closed and i in (0, N - 1)) or ri <= 0: out.append(p); continue
        a, b = Vector(pts[i - 1]) - p, Vector(pts[(i + 1) % N]) - p; la, lb = a.length, b.length
        if la < 1e-7 or lb < 1e-7: out.append(p); continue
        a.normalize(); b.normalize(); ang = math.acos(max(-1, min(1, a.dot(b))))
        if ang > PI - .02 or ang < .02: out.append(p); continue
        t = min(ri / math.tan(ang / 2), la * .48, lb * .48); q0, q1 = p + a * t, p + b * t; w = math.sin(ang / 2)
        for k in range(n + 1):
            s = k / n; den = (1 - s) ** 2 + 2 * w * s * (1 - s) + s * s
            out.append((q0 * (1 - s) ** 2 + p * 2 * w * s * (1 - s) + q1 * s * s) / den)
    return out

def add_loft(bm, rings, closed=True, cap0=True, cap1=True):
    vr = [[bm.verts.new(v) for v in r] for r in rings]; n = len(vr[0])
    for a, b in zip(vr, vr[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap0: bm.faces.new(vr[0][::-1])
    if cap1: bm.faces.new(vr[-1])

def add_lathe(bm, prof, M=Matrix(), seg=48, r=.0006, n=3, lob=None):
    pr = fillet(prof, r, n, closed=False) if r else [Vector(p) for p in prof]; rows = []
    for p in pr:
        if p.x < 1e-6: rows.append([bm.verts.new(M @ Vector((0, 0, p.y)))]); continue
        row = []
        for i in range(seg):
            a = 2 * PI * i / seg; rr = lob(a, p.x, p.y) if lob else p.x
            row.append(bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a), p.y))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))

def add_hex(bm, M, af, z0, z1, ch=.0014, hole=0, both=True, ang=0.):
    """render script"""
    Rc = af / math.sqrt(3); h = z1 - z0; seg = 60; zs = [0, .2, .5, 1]
    lo = [z0 + ch * t if both else z0 for t in zs]; hi = [z1 - ch * (1 - t) for t in zs]
    zz = (lo if both else [z0]) + hi; tan = 1.75
    def lob(a, x, z):
        q = (a - ang) % (PI / 3) - PI / 6; hexr = af / 2 / math.cos(q); hexr = min(hexr, Rc * .985)
        lim = af / 2 * .955 + (z1 - z) * tan
        if both: lim = min(lim, af / 2 * .955 + (z - z0) * tan)
        return min(hexr, lim)
    prof = ([(hole, z0)] if hole else [(0, z0)]) + [(Rc, z) for z in zz] + ([(hole, z1)] if hole else [(0, z1)])
    f = lambda a, x, z: x if x < af * .45 else lob(a, x, z)
    add_lathe(bm, prof, M @ Matrix.Rotation(0, 4, 'Z'), seg, 0, lob=f)

def smooth_path(pts, rad=.02, n=8):
    P = [Vector(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]; la, lb = a.length, b.length; a.normalize(); b.normalize()
        ang = math.acos(max(-1, min(1, a.dot(b))))
        if ang > PI - .02: out.append(P[i]); continue
        t = min(rad / math.tan(ang / 2), la * .49, lb * .49); q0, q1 = P[i] + a * t, P[i] + b * t
        for k in range(n + 1):
            s = k / n; out.append(q0 * (1 - s) ** 2 + P[i] * 2 * s * (1 - s) + q1 * s * s)
    out.append(P[-1]); return out

def add_tube(bm, path, r, seg=20, closed=False, cap=True, rf=None):
    P = [Vector(p) for p in path]; N = len(P); T = []
    for i in range(N):
        a = P[i - 1] if (i or closed) else P[i]; b = P[(i + 1) % N] if (i < N - 1 or closed) else P[i]; T.append((b - a).normalized())
    u = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0)); u = (u - T[0] * u.dot(T[0])).normalized(); rings = []
    for i in range(N):
        if i: u = T[i - 1].rotation_difference(T[i]) @ u; u = (u - T[i] * u.dot(T[i])).normalized()
        v = T[i].cross(u); q = rf(i / (N - 1)) if rf else r
        rings.append([P[i] + (u * math.cos(2 * PI * k / seg) + v * math.sin(2 * PI * k / seg)) * q for k in range(seg)])
    if closed:
        vr = [[bm.verts.new(v) for v in r_] for r_ in rings]; vr.append(vr[0])
        for a, b in zip(vr, vr[1:]):
            for i in range(seg): j = (i + 1) % seg; bm.faces.new((a[i], a[j], b[j], b[i]))
    else: add_loft(bm, rings, True, cap, cap)

def add_prism(bm, pts2, z0, z1, M=Matrix(), bev=.0008, n=2):
    P = [Vector(p) for p in pts2]; N = len(P); nor = []; rings = []
    for i in range(N):
        e = (P[(i + 1) % N] - P[i - 1]).normalized(); nor.append(Vector((-e.y, e.x)))
    for z_, s_ in ((z0, 1), (z1, -1)):
        for k in (range(n + 1) if s_ > 0 else range(n, -1, -1)):
            a = PI / 2 * k / n; d, z = bev * (1 - math.sin(a)), z_ + s_ * bev * (1 - math.cos(a))
            rings.append([M @ Vector((*(p + q * d), z)) for p, q in zip(P, nor)])
    add_loft(bm, rings)

def rrect(w, h, r, n=4, cx=0, cy=0):
    return fillet([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], r, n)

def add_screw(bm, M, r=.003, h=.0016, slot=True):
    """render script"""
    add_lathe(bm, [(r, -.001), (r, h * .3), (r * .72, h * .8), (0, h)], M, 24, .0003, 2)
    if slot: add_prism(bm, rrect(r * 1.5, r * .22, .00005, 1), h * .72, h * 1.02, M @ Matrix.Rotation(rng.random() * PI, 4, 'Z'), .00003, 1)

def front(y=YP): return Matrix(((1, 0, 0, 0), (0, 0, -1, y), (0, 1, 0, 0), (0, 0, 0, 1)))
def lathe(name, prof, mat, M=Matrix(), stain=None, parent=None, MO=None, **k):
    bm = bmesh.new(); add_lathe(bm, prof, M, **k); return emit(name, bm, mat, stain=stain, parent=parent, M=MO)

def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def s_box(p, c, h, r):
    q = np.abs(p - np.array(c)) - (np.array(h) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def s_cyl(p, a, b, ra, rb=None, r=.001):
    """render script"""
    a, b = np.array(a, float), np.array(b, float); ax = b - a; L = np.linalg.norm(ax); ax /= L; v = p - a; t = v @ ax
    rad = np.linalg.norm(v - t[..., None] * ax, axis=-1); rb = ra if rb is None else rb; s = (rb - ra) / L
    d1 = (rad - (ra + s * t)) / math.sqrt(1 + s * s); d2 = np.abs(t - L / 2) - L / 2; x, y = d1 + r, d2 + r
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r
def s_cap(p, a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float); ab = b - a; v = p - a; t = np.clip((v @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(v - t[..., None] * ab, axis=-1) - (ra + ((rb if rb is not None else ra) - ra) * t)
def s_poly(u, v, pts):
    d = (u - pts[0][0]) ** 2 + (v - pts[0][1]) ** 2; s = np.ones_like(u); N = len(pts)
    for i in range(N):
        j = i - 1; vi, vj = pts[i], pts[j]; ex, ey = vj[0] - vi[0], vj[1] - vi[1]; wx, wy = u - vi[0], v - vi[1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = v >= vi[1], v < vj[1], ex * wy > ey * wx; s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)
def s_ext(d2, t, c, h, r):
    x, y = d2 + r, np.abs(t - c) - h + r; return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r

def sdf_mesh(name, f, lo, hi, h, ratio=.5, wav=.00005):
    """render script"""
    import openvdb as vdb
    lo = np.array(lo); n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1
    def F(p):
        d = f(p)
        if wav: d = d + wav * (np.sin(p[..., 0] * 210 + 1.3 * np.sin(p[..., 2] * 90)) * np.sin(p[..., 1] * 170 + 1) + .7 * np.sin(p[..., 2] * 260 + p[..., 0] * 120))
        return d
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]; g = np.empty(n, np.float32)
    for i in range(0, n[0], 8):
        X, Y, Z = np.meshgrid(ax[0][i:i + 8], ax[1], ax[2], indexing='ij'); g[i:i + 8] = F(np.stack((X, Y, Z), -1))
    grid = vdb.FloatGrid(4 * h); grid.copyFromArray(np.clip(g, -4 * h, 4 * h)); pts, quads = grid.convertToQuads(isovalue=0.)
    pts = pts * h + lo
    me = bpy.data.meshes.new('e61_' + name); me.from_pydata(pts.tolist(), [], quads[:, ::-1].tolist()); me.update()
    if ratio < 1:
        o = bpy.data.objects.new('tmp', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
        dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); me = m2; me.name = 'e61_' + name
    p = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3); e = .00012
    def grad(p): return np.stack([(F(p + d) - F(p - d)) / (2 * e) for d in np.eye(3) * e], -1)
    for _ in range(3):
        gr = grad(p); p = p - np.clip(F(p) / np.maximum((gr * gr).sum(-1), .2), -h, h)[:, None] * gr
    nn = grad(p); nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
    me.vertices.foreach_set('co', p.ravel()); me.update(); me.shade_smooth()

    fn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3); fc = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', fc); fc = fc.reshape(-1, 3)
    if np.mean((fn * grad(fc)).sum(-1)) < 0: me.flip_normals()
    me.normals_split_custom_set_from_vertices(nn.astype(np.float32)); me.update()
    return me

def text(name, body, M, size, mat='ink', bold=0., parent=None):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.align_x = cu.align_y = 'CENTER'; cu.resolution_u = 3; cu.offset = bold
    ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(M); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); me.name = 'e61_' + name
    me.materials.clear(); return emit_mesh(name, me, mat, None, parent=parent)

class NT:
    def __init__(s, name):
        m = bpy.data.materials.new('e61_LOOK_' + name); m.use_nodes = True; s.m, s.t = m, m.node_tree; s.t.nodes.clear(); MAT[name] = m
        s.out = s.n('ShaderNodeOutputMaterial'); s.b = s.n('ShaderNodeBsdfPrincipled'); s.t.links.new(s.b.outputs[0], s.out.inputs[0]); s.co = s.n('ShaderNodeTexCoord').outputs['Object']
    def n(s, ty, **k):
        nd = s.t.nodes.new(ty)
        for a, b in k.items(): setattr(nd, a, b)
        return nd
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None:
            if hasattr(sock.default_value, '__len__'):
                if not hasattr(v, '__len__'): v = (v,) * len(sock.default_value)
                elif len(sock.default_value) == 4 and len(v) == 3: v = (*v, 1)
            sock.default_value = v
    def m_(s, op, a, b=None, c=None, clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None: s.put(nd.inputs[i], v)
        return nd.outputs[0]
    def add(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m_('ADD', r, b)
        return r
    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m_('MULTIPLY', r, b)
        return r
    def sub(s, a, b): return s.m_('SUBTRACT', a, b)
    def mx(s, a, b): return s.m_('MAXIMUM', a, b)
    def step(s, v, lo, hi, a=0., b=1.):
        nd = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.put(nd.inputs[0], v)
        for i, q in enumerate((lo, hi, a, b)): nd.inputs[i + 1].default_value = q
        return nd.outputs[0]
    def map(s, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0), co=None):
        nd = s.n('ShaderNodeMapping'); s.put(nd.inputs['Vector'], co or s.co); nd.inputs['Scale'].default_value = scale; nd.inputs['Rotation'].default_value = rot; nd.inputs['Location'].default_value = loc; return nd.outputs[0]
    def noise(s, scale, detail=3, co=None, dist=0, rough=.55):
        nd = s.n('ShaderNodeTexNoise'); s.put(nd.inputs['Vector'], co or s.co)
        for k, v in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', dist)): nd.inputs[k].default_value = v
        return nd.outputs[0]
    def mix(s, f, a, b):
        nd = s.n('ShaderNodeMix', data_type='RGBA'); s.put(nd.inputs[0], f); s.put(nd.inputs[6], a); s.put(nd.inputs[7], b); return nd.outputs[2]
    def attr(s, name): return s.n('ShaderNodeAttribute', attribute_name=name).outputs['Fac']
    def bump(s, h, dist, normal=None, strength=1.):
        nd = s.n('ShaderNodeBump'); s.put(nd.inputs['Height'], h); nd.inputs['Strength'].default_value = strength; nd.inputs['Distance'].default_value = dist
        if normal: s.put(nd.inputs['Normal'], normal)
        return nd.outputs[0]
    def ao(s, dist): nd = s.n('ShaderNodeAmbientOcclusion', samples=4); nd.inputs['Distance'].default_value = dist; return nd.outputs['AO']
    def xyz(s, v=None): nd = s.n('ShaderNodeSeparateXYZ'); s.t.links.new(v or s.co, nd.inputs[0]); return nd.outputs
    def img(s, f, vec, box=True, rgb=True, data=True):
        im = bpy.data.images.get(f) or bpy.data.images.load(TEXDIR + f); im.name = f
        if data: im.colorspace_settings.name = 'Non-Color'
        nd = s.n('ShaderNodeTexImage', image=im); s.put(nd.inputs[0], vec)
        if box: nd.projection = 'BOX'; nd.projection_blend = .3
        if not rgb: return nd.outputs[0]
        sp = s.n('ShaderNodeSeparateColor'); s.t.links.new(nd.outputs[0], sp.inputs[0]); return sp.outputs
    def set(s, b=None, **k):
        for a, v in k.items(): s.put((b or s.b).inputs[a.replace('_', ' ')], v)

def water_marks(s, sc=160):
    """render script"""
    v = s.n('ShaderNodeTexVoronoi'); s.put(v.inputs['Vector'], s.co); v.inputs['Scale'].default_value = sc; c = s.n('ShaderNodeSeparateColor'); s.t.links.new(v.outputs['Color'], c.inputs[0])
    d = s.m_('DIVIDE', v.outputs['Distance'], s.add(.35, c.outputs[1])); ring = s.mul(s.step(d, .22, .33), s.step(d, .33, .42, 1, 0))
    return s.mul(s.add(ring, s.mul(s.step(d, .1, .33, 1, 0), .2)), s.step(c.outputs[0], .62, .95), s.step(s.noise(14, 2), .45, .62))

def metal(name, col, rough=.045, haze=.16, film=.16, scr=1., wear=0., under=(.62, .40, .15), grime=1., lime=.5, ox=0., brushed=0., cast=0., wave=None):
    """render script"""
    s = NT(name); T = s.img('e61_scratch.jpg', s.map((1 / .18,) * 3)); big = s.noise(9, 3)
    fp = s.mul(T[2], s.step(big, .40, .62, .15, 1)); lm = s.mul(water_marks(s), lime); mott = s.noise(38, 4)
    e = s.attr('edge'); cv = s.attr('cav'); st = s.attr('stain')
    worn = s.mul(s.step(s.add(e, s.mul(s.sub(s.noise(130, 4), .5), .9), s.mul(s.sub(big, .5), .8)), .45, .75), wear)
    c = s.mix(worn, col, under)
    if ox: c = s.mix(s.mul(s.step(mott, .42, .7), ox), c, tuple(q * .35 for q in col))
    c = s.mix(s.mul(lm, .5), c, (.62, .60, .55))
    g = s.mul(s.step(s.add(s.ao(.005), s.mul(s.sub(s.noise(160, 4), .5), .5), s.mul(cv, -.45)), .28, .72, 1, 0), grime)

    run = s.noise(1, 3, s.map((230, 230, 26))); k = s.mul(s.step(s.add(st, s.mul(s.sub(run, .5), 1.1), s.mul(s.sub(s.noise(210, 3), .5), .7)), .48, .62), s.step(st, .02, .2))
    c = s.mix(s.mul(g, .92), c, (.030, .017, .009)); c = s.mix(s.mul(k, .9), c, s.mix(s.step(run, .4, .7), (.10, .038, .012), (.022, .009, .004)))
    met = s.m_('SUBTRACT', 1, s.m_('MAXIMUM', s.mul(g, .95), s.mul(k, .85)), clamp=True); met = s.mul(met, s.sub(1, s.mul(lm, .45)))
    r = s.add(rough, s.mul(fp, film), s.mul(s.sub(mott, .4), .05), s.mul(worn, .16), s.mul(lm, .35), s.mul(ox, .12)); r = s.mx(r, s.mul(g, .6)); r = s.mx(r, s.mul(k, .24)); r = s.mx(r, .02)
    h = s.add(s.mul(T[0], scr), s.mul(T[1], brushed)); nrm = s.bump(h, .000012)
    if cast: nrm = s.bump(s.noise(900, 2), .00005 * cast, nrm)
    if wave: nrm = s.bump(s.noise(wave[0], 1), wave[1], nrm)
    s.set(Base_Color=c, Metallic=met, Roughness=r, Normal=nrm)
    b2 = s.n('ShaderNodeBsdfPrincipled'); s.set(b2, Base_Color=c, Metallic=met, Roughness=s.m_('ADD', r, .30, clamp=True), Normal=nrm)
    ms = s.n('ShaderNodeMixShader'); s.put(ms.inputs[0], s.m_('ADD', haze, s.mul(fp, .35), clamp=True)); s.t.links.new(s.b.outputs[0], ms.inputs[1]); s.t.links.new(b2.outputs[0], ms.inputs[2]); s.t.links.new(ms.outputs[0], s.out.inputs[0])
    return s

def make_materials():
    metal('chrome', (.60, .605, .61), .035, .13, wear=.75, wave=(26, .00012))
    metal('steel', (.56, .555, .545), .10, .24, film=.18, scr=1.3, brushed=.8, wear=0, wave=(9, .0006))
    metal('grate', (.52, .515, .50), .17, .34, scr=1.8, brushed=.8, lime=1., grime=1.)
    metal('brass', (.60, .39, .15), .20, .3, wear=0, ox=.7, lime=.9)
    metal('copper', (.60, .27, .14), .20, .3, wear=0, ox=.75, lime=.6)

    s = NT('panel'); o = s.xyz(); uv = s.n('ShaderNodeCombineXYZ'); s.put(uv.inputs[0], s.m_('DIVIDE', s.add(o[0], .362), .724)); s.put(uv.inputs[1], s.m_('DIVIDE', s.sub(o[2], .147), .35))
    P = s.img('e61_panel.jpg', uv.outputs[0], box=False); T = s.img('e61_scratch.jpg', s.map((1 / .18,) * 3)); T2 = s.img('e61_scratch.jpg', s.map((1 / .27, 1 / .27, 1 / .27), (0, .9, 0), (.3, 0, .1)))
    cof = s.step(P[1], .12, .55); lim = P[2]; gr = P[0]
    g = s.mul(s.step(s.add(s.ao(.006), s.mul(s.sub(s.noise(150, 4), .5), .5)), .25, .65, 1, 0), .9)
    c = s.mix(s.mul(s.step(s.noise(1, 3, s.map((4, 4, 900))), .35, .7), .16), (.56, .555, .545), (.40, .395, .385))
    c = s.mix(s.mul(lim, .55), c, (.60, .58, .53)); c = s.mix(s.mul(cof, .93), c, s.mix(s.step(P[1], .35, .8), (.13, .055, .018), (.028, .012, .005))); c = s.mix(g, c, (.030, .018, .010))
    met = s.sub(1, s.mx(s.mul(cof, .9), s.mul(g, .95))); met = s.mul(met, s.sub(1, s.mul(lim, .5)))
    r = s.add(.055, s.mul(gr, .30), s.mul(lim, .3), s.mul(s.noise(7, 3), .05)); r = s.mx(r, s.mul(cof, .30)); r = s.mx(r, s.mul(g, .6))
    n = s.bump(s.add(s.mul(T[0], 1.2), s.mul(T2[0], 1.), s.mul(T[1], .9)), .000014); n = s.bump(s.noise(5.5, 1), .0011, n); n = s.bump(P[1], .00012, n)
    s.set(Base_Color=c, Metallic=met, Roughness=r, Normal=n); b2 = s.n('ShaderNodeBsdfPrincipled'); s.set(b2, Base_Color=c, Metallic=met, Roughness=s.m_('ADD', r, .32, clamp=True), Normal=n, Anisotropic=.6)
    ms = s.n('ShaderNodeMixShader'); s.put(ms.inputs[0], s.m_('ADD', .20, s.mul(gr, .45), clamp=True)); s.t.links.new(s.b.outputs[0], ms.inputs[1]); s.t.links.new(b2.outputs[0], ms.inputs[2]); s.t.links.new(ms.outputs[0], s.out.inputs[0])

    s = NT('bakelite'); T = s.img('e61_scratch.jpg', s.map((1 / .11,) * 3)); e = s.attr('edge')
    c = s.mix(s.mul(s.step(s.noise(24, 4), .45, .75), .6), (.012, .010, .009), (.034, .024, .017)); c = s.mix(s.mul(s.step(s.add(e, s.mul(s.sub(s.noise(140, 4), .5), .8)), .35, .8), .5), c, (.075, .058, .044)); c = s.mix(s.mul(s.step(s.ao(.004), .3, .75, 1, 0), .7), c, (.10, .078, .055))
    s.set(Base_Color=c, Roughness=s.add(.16, s.mul(T[2], .35), s.mul(s.noise(45, 3), .12), s.mul(T[0], .3)), IOR=1.6, Normal=s.bump(s.add(T[0], s.mul(s.noise(420, 2), .4)), .00002))

    s = NT('wood'); o = s.xyz(); a = s.m_('ARCTAN2', o[1], o[0]); u = s.n('ShaderNodeCombineXYZ'); s.put(u.inputs[0], s.add(s.mul(s.m_('ABSOLUTE', a), .30), .02)); s.put(u.inputs[1], s.mul(o[2], 5.6))
    col = s.img('e61_wood.jpg', u.outputs[0], box=False, rgb=False, data=False); T = s.img('e61_scratch.jpg', s.map((1 / .13,) * 3))
    pore = s.step(s.noise(1, 4, s.map((900, 900, 38))), .56, .70); hs = s.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); hs.inputs[0].default_value = 1.; s.t.links.new(col, hs.inputs[6]); hs.inputs[7].default_value = (1.05, .56, .30, 1); c = hs.outputs[2]
    c = s.mix(s.step(s.noise(1, 3, s.map((130, 130, 9))), .38, .68, 0, .55), c, (.055, .022, .010)); c = s.mix(s.mul(pore, .7), c, (.012, .006, .003))
    ends = s.mx(s.step(o[2], .012, .034, 1, 0), s.mul(s.step(o[2], .102, .118), .5)); c = s.mix(s.mul(ends, s.step(s.noise(60, 4), .25, .6), .85), c, (.014, .008, .005))
    wo = s.mul(s.step(s.noise(26, 4), .5, .66), s.step(o[2], .045, .085)); c = s.mix(s.mul(wo, .45), c, (.30, .17, .085))
    s.set(Base_Color=c, Roughness=s.add(.22, s.mul(wo, .24), s.mul(T[2], .25), s.mul(ends, .2)), Normal=s.bump(s.add(s.mul(pore, -1.), s.mul(T[0], .5)), .00006), Coat_Weight=s.sub(.55, s.mul(wo, .5)), Coat_Roughness=.16)

    s = NT('rubber'); s.set(Base_Color=s.mix(s.step(s.noise(60, 4), .4, .75), (.013, .013, .013), (.055, .048, .040)), Roughness=s.add(.45, s.mul(s.noise(70, 3), .3)))
    s = NT('dark'); s.set(Base_Color=(.010, .009, .008), Roughness=.75)
    s = NT('ink'); s.set(Base_Color=s.mix(s.step(s.noise(900, 3), .52, .72), (.014, .013, .013), (.13, .11, .08)), Roughness=.5)
    s = NT('red'); s.set(Base_Color=(.36, .022, .014), Roughness=.45)

    s = NT('enamel'); s.set(Base_Color=s.mix(s.step(s.noise(260, 5), .60, .66), (.020, .085, .20), (.05, .03, .02)), Roughness=s.add(.12, s.mul(s.noise(90, 3), .25)))
    s = NT('enamel_w'); s.set(Base_Color=(.62, .60, .53), Roughness=.25)

    s = NT('dial'); o = s.xyz(); r = s.m_('SQRT', s.add(s.mul(o[0], o[0]), s.mul(o[2], o[2]))); age = s.step(s.add(r, s.mul(s.sub(s.noise(75, 5), .5), .028)), .008, .028)
    c = s.mix(age, (.64, .57, .41), (.40, .27, .12)); w = s.noise(48, 2, dist=.8); c = s.mix(s.mul(s.step(w, .50, .53), s.step(w, .53, .60, 1, 0), .55), c, (.24, .13, .05)); c = s.mix(s.step(s.noise(700, 2), .68, .74, 0, .6), c, (.12, .07, .03))
    s.set(Base_Color=c, Roughness=.62)

    s = NT('gauge_glass'); T = s.img('e61_scratch.jpg', s.map((1 / .10,) * 3)); lp = s.n('ShaderNodeLightPath'); tr = s.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.95, .88, .70, 1); ms = s.n('ShaderNodeMixShader'); ms2 = s.n('ShaderNodeMixShader')
    film = s.add(.035, s.mul(T[0], .22), s.mul(T[2], .13), s.step(s.noise(60, 3), .5, .8, 0, .08)); fr = s.n('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.5
    gl = s.n('ShaderNodeBsdfAnisotropic'); gl.inputs['Roughness'].default_value = .03; s.put(gl.inputs['Normal'], s.bump(T[0], .00001)); s.set(Base_Color=(.62, .56, .42), Roughness=.5)
    s.put(ms.inputs[0], film); s.t.links.new(tr.outputs[0], ms.inputs[1]); s.t.links.new(s.b.outputs[0], ms.inputs[2]); s.put(ms2.inputs[0], s.mul(fr.outputs[0], s.sub(1, lp.outputs['Is Shadow Ray']))); s.t.links.new(ms.outputs[0], ms2.inputs[1]); s.t.links.new(gl.outputs[0], ms2.inputs[2]); s.t.links.new(ms2.outputs[0], s.out.inputs[0])

    s = NT('water'); s.set(Base_Color=(1, 1, 1), Transmission_Weight=1., IOR=1.33, Roughness=.0)
    s = NT('sightwater'); s.set(Base_Color=(.16, .11, .045), Roughness=.08)

    s = NT('coffee'); s.set(Base_Color=(.20, .045, .008), Transmission_Weight=.85, IOR=1.34, Roughness=.02); s.b.inputs['Base Color'].default_value = (.17, .032, .005, 1)

    s = NT('brew'); o = s.xyz(); r = s.m_('SQRT', s.add(s.mul(o[0], o[0]), s.mul(o[1], o[1]))); nz = s.noise(120, 5, dist=1.2); cr = s.step(s.add(s.mul(r, 24), s.mul(s.sub(nz, .5), 1.5)), .52, .80); bub = s.n('ShaderNodeTexVoronoi'); s.put(bub.inputs['Vector'], s.co); bub.inputs['Scale'].default_value = 900
    c = s.mix(cr, (.014, .0045, .0015), s.mix(s.step(nz, .35, .65), (.20, .085, .025), (.38, .20, .075))); s.set(Base_Color=c, Roughness=s.add(.03, s.mul(cr, .22)), IOR=1.34, Normal=s.bump(s.mul(cr, bub.outputs['Distance']), .00012))
    s = NT('grounds'); s.set(Base_Color=(.020, .010, .005), Roughness=.9)
    s = NT('milk'); s.set(Base_Color=s.mix(s.step(s.noise(300, 4), .4, .7), (.60, .50, .34), (.30, .19, .095)), Roughness=.7, Normal=s.bump(s.noise(800, 4), .0004), Subsurface_Weight=.15, Subsurface_Scale=.002)

    s = NT('porcelain'); o = s.xyz(); inf = s.n('ShaderNodeObjectInfo').outputs['Random']; r = s.m_('SQRT', s.add(s.mul(o[0], o[0]), s.mul(o[1], o[1]))); T = s.img('e61_scratch.jpg', s.map((1 / .12,) * 3))
    c = s.mix(inf, (.78, .765, .72), (.72, .70, .655)); foot = s.step(o[2], .0006, .0020, 1, 0); c = s.mix(s.mul(foot, .8), c, (.36, .29, .21))
    rim = s.mul(s.step(o[2], .0520, .0545), s.step(s.noise(1, 3, s.map((95, 95, 30))), .50, .66)); c = s.mix(s.mul(rim, .45), c, (.26, .15, .07))
    run = s.mul(s.step(s.noise(1, 3, s.map((120, 120, 12), loc=(0, 0, 3))), .61, .67), s.step(inf, .3, .6), s.step(o[2], .02, .05)); c = s.mix(s.mul(run, .5), c, (.22, .105, .04)); c = s.mix(s.step(s.noise(520, 2), .73, .77, 0, .7), c, (.10, .07, .05)); c = s.mix(s.mul(s.step(s.ao(.006), .35, .8, 1, 0), .4), c, (.30, .22, .14))
    s.set(Base_Color=c, Roughness=s.add(.07, s.mul(T[2], .22), s.mul(foot, .5)), IOR=1.55, Normal=s.bump(s.noise(70, 2), .00018, s.bump(T[0], .000006)), Subsurface_Weight=.12, Subsurface_Radius=(.004, .003, .002), Subsurface_Scale=.6)

rng = random.Random(SEED)
BODY = [(-.362, .147), (.362, .147), (.346, .466), (.262, .497), (-.262, .497), (-.346, .466)]; BRAD = [.060, .060, .075, .10, .10, .075]
def inset(pts, d):
    N = len(pts); P = [Vector(p) for p in pts]; out = []
    for i in range(N):
        e0, e1 = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % N] - P[i]).normalized(); n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x)); k = n0 + n1
        out.append(P[i] + k / max(.2, 1 + n0.dot(n1)) * d)
    return out
def outline(d, n=9): return fillet(inset(BODY, d), [max(.01, r - d) for r in BRAD], n)
def ring_y(d, y, n=9): return [Vector((p.x, y, p.y)) for p in outline(d, n)]

def build_body():
    bm = bmesh.new(); prof = [(-.060, .004), (.150, .004), (.153, .0052), (.156, .004), (.170, .0055), (.212, .0225), (.232, .026)]
    prof += [(.236 + .013 * math.sin(PI * k / 8), .0395 - .013 * math.cos(PI * k / 8)) for k in range(9)] + [(.225, .054), (.186, .058), (.182, .062)]
    add_loft(bm, [ring_y(d, y) for y, d in prof], True, False, True); emit('shell', bm, 'steel', 30)
    bm = bmesh.new(); add_prism(bm, [(p.x, p.y) for p in outline(.0025, 14)], 0, .005, front(YP + .005), .0009, 3); emit('panel', bm, 'panel')
    bm = bmesh.new(); add_tube(bm, ring_y(.0008, YP + .004, 14), .0042, 12, True); emit('panel_trim', bm, 'rubber')
    bm = bmesh.new()
    for x, z in ((-.325, .185), (.325, .185)): add_lathe(bm, [(.0045, 0), (.0045, .0012), (.0072, .0014), (.0066, .0032), (.004, .0045), (0, .005)], front() @ Matrix.Translation((x, z, 0)), 32)
    emit('panel_studs', bm, 'chrome')

def add_punched(bm, x0, x1, y0, y1, z, th, hole, cw, ch, hw, hh, r, tongue=True):
    """render script"""
    nx, ny = round((x1 - x0) / cw), round((y1 - y0) / ch); cw, ch = (x1 - x0) / nx, (y1 - y0) / ny; vs = {}
    def V(x, y, zz):
        k = (round(x, 6), round(y, 6), round(zz, 6))
        if k not in vs: vs[k] = bm.verts.new((x, y, zz))
        return vs[k]
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = x0 + i * cw, x0 + (i + 1) * cw, y0 + j * ch, y0 + (j + 1) * ch; cx, cy = (a + b) / 2, (c + d) / 2
            if not hole(cx, cy): bm.faces.new((V(a, c, z), V(b, c, z), V(b, d, z), V(a, d, z))); continue
            q = fillet([(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)], r, 2 if tongue else 1); m = len(q); n = m // 4
            for ex, zz0, zz1, e2 in ((.0005, z, z - .0005, 0), (0, z - .0005, z - th, 0))[:2 if tongue else 1]:
                A_ = [V(p.x + math.copysign(ex, p.x - cx), p.y + math.copysign(ex, p.y - cy), zz0) for p in q]; B_ = [V(p.x, p.y, zz1) for p in q]
                for k in range(m): bm.faces.new((A_[k], A_[(k + 1) % m], B_[(k + 1) % m], B_[k]))
            T_ = [V(p.x + math.copysign(.0005, p.x - cx), p.y + math.copysign(.0005, p.y - cy), z) for p in q]; C_ = [V(*p, z) for p in ((a, c), (b, c), (b, d), (a, d))]
            for s in range(4):
                sg = T_[s * n:(s + 1) * n]; mid = len(sg) // 2
                for k in range(len(sg) - 1): bm.faces.new((C_[s], sg[k + 1], sg[k]))
                bm.faces.new((C_[s], C_[(s + 1) % 4], T_[((s + 1) * n) % m], sg[-1]))
            if tongue: t = [bm.verts.new(p) for p in ((cx - hw * .95, cy + hh, z - th), (cx + hw * .95, cy + hh, z - th), (cx + hw * .9, cy - hh * .1, z - .0052), (cx - hw * .9, cy - hh * .1, z - .0052))]; bm.faces.new(t[::-1])

def build_base():
    rr = lambda d, z, r=.010: [Vector((p.x, p.y - .030, z)) for p in rrect(.600 - 2 * d, .440 - 2 * d, max(.002, r - d), 5)]
    bm = bmesh.new(); add_loft(bm, [rr(d, z) for d, z in ((.030, .050), (.004, .050), (.001, .0515), (0, .055), (0, .147), (.0008, .1495), (.003, .151), (.0052, .1495), (.006, .147), (.006, .120))], True, True, False); emit('base', bm, 'steel')
    bm = bmesh.new(); bm.faces.new([bm.verts.new(v) for v in rr(.0062, .1215)]); emit('tray_floor', bm, 'dark', wn=False)

    def zone(x, y):
        dy = abs(y + .157)
        return any(abs(x - c) + dy * f < w and dy < .072 for c, w, f in ((-.155, .088, .62), (.155, .088, .62), (0, .044, .9)))
    x0, x1, y0, y1, z = -.2925, .2925, -.2425, -.0685, .1475; bm = bmesh.new(); add_punched(bm, x0, x1, y0, y1, z, .0014, zone, .0117, .0116, .0043, .0036, .0011)
    ed = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        a, b = ed[i], ed[(i + 1) % 4]; f = [bm.verts.new((*p, q)) for p, q in ((a, z - .01), (b, z - .01), (b, z), (a, z))]; bm.faces.new(f)
    emit('grate', bm, 'grate', 30, recalc=False, wn=False)

    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        cx, cy = sx * .298, -.030 + sy * .218; bm = bmesh.new()
        add_loft(bm, [[Vector((p.x + cx + sx * o, p.y + cy + sy * o, z)) for p in rrect(w, w, .0055, 4)] for w, z, o in ((.030, .022, .006), (.034, .0235, .006), (.035, .027, .006), (.040, .085, .003), (.041, .110, .002), (.036, .146, 0), (.034, .1485, 0), (.028, .150, 0))]); emit('leg_%d' % i, bm, 'steel', 28)
        lathe('foot_%d' % i, [(0, 0), (.0135, 0), (.0150, .004), (.0165, .018), (.0165, .0215), (.010, .0225), (0, .0225)], 'chrome', Matrix.Translation((cx + sx * .006, cy + sy * .006, 0)), seg=32)

    yb = -.250; F = front(yb); bm = bmesh.new(); M = F @ Matrix.Translation((-.105, .100, 0)); add_hex(bm, M, .022, 0, .006); add_lathe(bm, [(.0085, .006), (.0085, .016), (.0105, .017), (.0105, .026), (.006, .028), (0, .0285)], M, 32)
    add_tube(bm, smooth_path([(-.105, yb - .021, .100), (-.125, yb - .024, .099), (-.155, yb - .025, .104), (-.172, yb - .025, .1045)], .03), 0, 16, rf=lambda t: .0042 + .0022 * math.sin(min(1, t * 1.02) * PI) ** 2); emit('fill_tap', bm, 'chrome')
    bm = bmesh.new(); M = F @ Matrix.Translation((.118, .094, 0)); add_hex(bm, M, .017, 0, .007); add_lathe(bm, [(.006, .007), (.006, .012), (0, .013)], M, 24); emit('drain_plug', bm, 'chrome')
    knob('base_knob', front(yb) @ Matrix.Translation((.215, .100, 0)), .0165, .006)

    top = lambda x, y: not (abs((x + .2925) % .0117 - .00585) < .0052 and abs((y + .2425) % .0116 - .0058) < .0045 and zone(x, y))
    bm = bmesh.new(); bm2 = bmesh.new()
    for i in range(520):
        c = rng.choice((.155, .155, -.155)); s = rng.choice((.022, .035, .07)); x, y = rng.gauss(c, s), rng.gauss(-.165, s * .7); r = min(.0042, rng.lognormvariate(-6.9, .55))
        if not (-.2405 < y < -.071 and abs(x) < .289) or not top(x, y): continue
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rng.random() * 6, 4, 'Z') @ Matrix.Diagonal((1, rng.uniform(.65, 1), 1, 1)); add_lathe(bm, [(r, 0), (r * .9, r * .13), (r * .6, r * .24), (0, r * .3)], M, 9 if r < .0015 else 16, 0)
    emit('tray_drops', bm, 'coffee', 80, wn=False)
    for i in range(900):
        c = rng.choice((-.155, .155, .06)); x, y = rng.gauss(c, .045), rng.gauss(-.15, .035); r = rng.uniform(.0002, .0006)
        if not (-.2405 < y < -.071 and abs(x) < .289) or not top(x, y): continue
        bmesh.ops.create_cone(bm2, cap_ends=True, segments=4, radius1=r, radius2=r * .5, depth=r * 1.3, matrix=Matrix.Translation((x, y, z + r * .5)) @ Matrix.Rotation(rng.random() * 6, 4, (rng.random(), rng.random(), .3)))
    emit('tray_grounds', bm2, 'grounds', wn=False)

def knob(name, M, R, stem=.01, lobes=12, parent=None):
    """render script"""
    h = R * .78
    def lob(a, x, z): k = max(0, min(1, (x / R - .74) / .2)); return x * (1 - .085 * k * (.5 - .5 * math.cos(lobes * a)) ** 2.4)
    pr = [(0, stem), (R * .55, stem), (R * .82, stem + h * .10), (R * .98, stem + h * .24), (R, stem + h * .40), (R, stem + h * .70), (R * .95, stem + h * .86), (R * .78, stem + h * .95), (R * .60, stem + h * .97), (R * .56, stem + h * .88), (R * .50, stem + h * .88), (R * .46, stem + h * .97), (R * .30, stem + h * 1.0), (0, stem + h)]
    ob = lathe(name, pr, 'bakelite', M, seg=lobes * 8, r=R * .06, n=2, lob=lob, parent=parent)
    bm = bmesh.new(); add_lathe(bm, [(R * .42, 0), (R * .42, stem * .3), (R * .32, stem * .4), (R * .32, stem + .001)], M, 28); add_lathe(bm, [(R * .22, stem + h * .98), (R * .22, stem + h * 1.03), (R * .14, stem + h * 1.10), (0, stem + h * 1.12)], M, 24, .0003); emit(name + '_metal', bm, 'chrome', parent=parent)
    return ob

CY = -.105
def f_group(p):
    """render script"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    sh = [(-.034, .297), (.034, .297), (.036, .306), (.036, .362), (.0175, .411), (-.0175, .411), (-.036, .362), (-.036, .306)]
    plate = s_ext(s_poly(x, z, sh), y, -.0325, .0115, .0028)
    web = s_ext(s_poly(y, z, [(-.036, .4085), (-.060, .4085), (-.090, .318), (-.036, .300)]), x, 0, .0085, .002)
    tube = s_cyl(p, (0, -.0905, .306), (0, -.0555, .4105), .0186, .0180, .0008)
    d = smin(plate, web, .016); d = smin(d, tube, .010)
    disc = s_cyl(p, (0, CY, .2915), (0, CY, .3205), .0460, None, .0034)
    skirt = s_box(p, (0, -.070, .3045), (.030, .032, .0125), .005); disc = smin(disc, skirt, .010)
    d = smin(d, disc, .011)
    d = smin(d, s_box(p, (0, -.045, .285), (.0190, .0205, .024), .003), .004)
    d = smin(d, s_cyl(p, (0, -.045, .264), (0, -.045, .2485), .0185, .0160, .001), .002)
    d = smin(d, s_cyl(p, (.012, -.046, .3035), (.0365, -.046, .3035), .0150, .0142, .001), .005)
    d = smin(d, s_cyl(p, (-.012, -.046, .3035), (-.0335, -.046, .3035), .0125, None, .001), .004)
    d = smin(d, s_cyl(p, (0, -.098, .3385), (0, -.1065, .3355), .0068, None, .0006), .003)
    d = smax(d, -s_cyl(p, (0, CY, .280), (0, CY, .3115), .0372, None, .001), .0015)
    for a in (.62, PI + .62): c, s = math.cos(a), math.sin(a); u, v = x * c + (y - CY) * s, -x * s + (y - CY) * c; d = smax(d, -(np.maximum(np.maximum(np.abs(v) - .0115, z - .2968), -u + .030)), .0014)
    return d

def stain_group(co): return np.clip((.300 - co[:, 2]) / .012, 0, 1) * np.clip((-co[:, 1] - .06) / .02, 0, 1) * .55 + np.clip((.262 - co[:, 2]) / .02, 0, 1) * .4

def group_meshes():
    """render script"""
    me = sdf_mesh('group_body', f_group, (-.050, -.156, .245), (.050, -.018, .415), .00095, .28)
    T = frame((0, -.0555, .4105), Vector((0, .035, .1045))); bm = bmesh.new()
    pr = [(.0172, -.002), (.0172, .0004)]
    for k in range(4): pr += [(.0166, .0008 + k * .0011), (.0173, .0013 + k * .0011)]
    add_lathe(bm, pr + [(.016, .0056), (0, .0056)], T, 48, .0002, 1); add_hex(bm, T, .0355, .0052, .0172, .0030, ang=.2); add_lathe(bm, [(.0135, .017), (.0135, .0186), (.0108, .0190), (.0108, .0205)], T, 40, .0004); add_hex(bm, T, .0212, .0202, .0282, .0018, ang=.55); nuts = bm
    J = frame((0, -.1060, .33568), (0, -.0085, -.0030)); add_lathe(bm, [(.0052, -.001), (.0052, .0030), (.0046, .0038), (.0027, .0038), (.0025, .0012), (0, .0010)], J, 36, .0003)

    L = Matrix.Translation((0, -.045, 0)); add_hex(bm, L, .0300, .2372, .2488, .0016, ang=.1); add_lathe(bm, [(.0130, .238), (.0144, .2372), (.0144, .2222), (.0150, .2216), (.0150, .2204), (.0144, .2198), (.0142, .2062), (.0128, .2052), (0, .2052)], L, 56, .0005)
    add_hex(bm, L, .0250, .1992, .2056, .0014, ang=.4); add_lathe(bm, [(.0095, .1995), (.0088, .1925), (.0068, .1885), (.0030, .1882), (.0028, .1800), (.0016, .1796), (.0016, .1840), (0, .1840)], L, 40, .0004)

    X = frame((.0365, -.046, .3035), (1, 0, 0)); add_lathe(bm, [(.0125, -.001), (.0125, .0010), (.0116, .0014), (.0116, .003)], X, 40, .0003); add_hex(bm, X, .0230, .0022, .0112, .0018, ang=.3); add_lathe(bm, [(.0088, .011), (.0088, .0135), (.0062, .0142), (.0062, .0300), (.0052, .0312), (0, .0314)], X, 36, .0004)
    X2 = frame((-.0335, -.046, .3035), (-1, 0, 0)); add_hex(bm, X2, .0200, .0, .0070, .0016, ang=.15); add_lathe(bm, [(.0060, .0068), (.0060, .0082), (0, .0088)], X2, 28, .0004)

    for sx in (-1, 1): add_lathe(bm, [(.0048, -.001), (.0048, .0042), (.0044, .0048), (.0025, .0048), (.0024, .0020), (0, .0018)], frame((sx * .0268, -.0436, .322), (0, -1, 0)), 28, .0003)

    bt = bmesh.new(); bc = bmesh.new(); be = bmesh.new()
    for z in (.385, .327):
        Y = frame((0, 0, z), (0, -1, 0)); add_hex(bt, Y, .0245, .0105, .0215, .0018, ang=.25 if z > .35 else .6); add_lathe(bc, [(.0070, -.003), (.0070, .0112)], Y, 36, 0); add_lathe(be, [(.0145, 0), (.0145, .0010), (.0125, .0018), (.0074, .0019)], Y, 48, .0003)
    add_lathe(bt, [(.0118, .0085), (.0104, .0100), (.0104, .0110)], frame((0, 0, .385), (0, -1, 0)), 36, .0003)
    return dict(body=me, nuts=nuts, thermo=bt, pipe=bc, esc=be)

def f_pf(p):
    """render script"""
    d = s_cyl(p, (0, 0, .004), (0, 0, -.0125), .0352, None, .0014); b = s_cyl(p, (0, 0, -.009), (0, 0, -.0335), .0332, .0268, .005); d = smin(d, b, .003)
    d = smin(d, s_cap(p, (0, 0, -.0225), (0, 0, -.0240), .0165), .010)
    nk = s_cyl(p, (0, -.024, -.0165), (0, -.0520, -.0232), .0118, .0088, .0012); d = smin(d, nk, .009)
    d = smin(d, s_cyl(p, (0, 0, -.032), (0, 0, -.0432), .0112, .0100, .0008), .004)
    return d
def f_spout(p):
    """render script"""
    d = s_cyl(p, (0, 0, -.0430), (0, 0, -.0545), .0098, .0088, .0015); cut = None
    for s in (-1, 1):
        q = [(s * .0045, 0, -.0500), (s * .0125, 0, -.0528), (s * .0178, 0, -.0590), (s * .0196, 0, -.0660), (s * .0200, 0, -.0790)]; r = [.0078, .0074, .0068, .0062, .0052]
        B = [Vector(v) for v in q]; path = [B[0] * (1 - t) ** 3 + 3 * Vector((s * .0172, 0, -.0500)) * t * (1 - t) ** 2 + 3 * Vector((s * .0200, 0, -.0600)) * t * t * (1 - t) + B[4] * t ** 3 for t in (i / 26 for i in range(27))]
        a = None
        for i in range(26): c = s_cap(p, path[i], path[i + 1], .0078 - .0026 * i / 26, .0078 - .0026 * (i + 1) / 26); a = c if a is None else np.minimum(a, c)
        d = smin(d, a, .004); hole = s_cap(p, (s * .0197, 0, -.068), (s * .0200, 0, -.0900), .0042, .0040); cut = hole if cut is None else np.minimum(cut, hole)
    pl = (-.0772 - p[..., 2]) + .30 * p[..., 1]
    return smax(smax(d, pl, .0008), -cut, .0008)

HD = Vector((0, -math.cos(math.radians(13)), -math.sin(math.radians(13))))
def portafilter(tag, gx, ang, meshes):
    pv = bpy.data.objects.new(f'e61_{tag}_portafilter', None); COL.objects.link(pv); pv.parent = ROOT; pv.empty_display_size = .03; pv.location = (gx, YP + CY, .2905); pv.rotation_euler = (0, 0, ang)
    for k, m in meshes.items(): o = bpy.data.objects.new(f'e61_{tag}_{k}', m.data); COL.objects.link(o); o.parent = pv; o.matrix_basis = m.matrix_basis.copy(); [o.modifiers.new('WN', 'WEIGHTED_NORMAL') for q in m.modifiers]
    return pv

def pf_meshes():
    out = {}; tip = lambda co: np.clip((-.058 - co[:, 2]) / .018, 0, 1) * .85
    out['pf_body'] = emit_mesh('pf_body', sdf_mesh('pf_body', f_pf, (-.040, -.058, -.048), (.040, .040, .008), .0009, .36), 'chrome', None, stain=lambda co: np.clip((-.022 - co[:, 2]) / .014, 0, 1) * .55)
    out['pf_spout'] = emit_mesh('pf_spout', sdf_mesh('pf_spout', f_spout, (-.030, -.014, -.084), (.030, .014, -.040), .0006, .5, wav=.00003), 'chrome', None, stain=tip)
    bm = bmesh.new(); add_hex(bm, Matrix(), .0205, -.0445, -.0385, .0012, ang=.3)
    for a in (.62, PI + .62): M = Matrix.Rotation(a + .5, 4, 'Z'); add_prism(bm, rrect(.0065, .017, .0012, 3, .0375, 0), .0012, .0058, M, .0006, 2)
    H = frame(Vector((0, -.0505, -.02285)), HD); add_lathe(bm, [(.0088, 0), (.0072, .003), (.0068, .012), (.0068, .0150), (.0128, .0155), (.0134, .0165), (.0134, .0225), (.0126, .0235), (.0126, .0245)], H, 48, .0006)
    out['pf_metal'] = emit('pf_metal', bm, 'chrome')

    HM = frame(Vector((0, -.0505, -.02285)) + HD * .0240, HD); w = random.Random(7)
    pr = [(0, 0), (.0118, 0), (.0128, .0012), (.0138, .008), (.0149, .022), (.0151, .036), (.0143, .054), (.0133, .070), (.0134, .080), (.0148, .094), (.0163, .106), (.0166, .113), (.0158, .1195), (.0136, .1238), (.0100, .1252), (0, .1252)]
    xs = np.array([p[1] for p in pr[1:-2]]); rs = np.array([p[0] for p in pr[1:-2]]); tt = np.linspace(0, 1, 60); s0 = np.linspace(0, 1, len(xs)); f3 = [Vector((a, b)) for a, b in zip(np.interp(tt, s0, rs), np.interp(tt, s0, xs))]
    for _ in range(5): f3 = [f3[0]] + [(a + b * 2 + c) / 4 for a, b, c in zip(f3, f3[1:], f3[2:])] + [f3[-1]]
    out['pf_wood'] = lathe('pf_wood', [(0, 0)] + f3 + [(0, .1252)], 'wood', seg=56, r=0, MO=HM, lob=lambda a, x, z: x * (1 + .012 * math.cos(2 * a + .4) + .006 * math.sin(3 * a + z * 60)))
    bm = bmesh.new(); add_lathe(bm, [(.0082, .1238), (.0082, .1262), (.0074, .1268), (.0050, .1268)], HM, 36, .0003); add_lathe(bm, [(.0050, .1262), (.0050, .1282), (.0036, .1296), (0, .1300)], HM, 28, .0004); out['pf_cap'] = emit('pf_cap', bm, 'brass')
    return out

def lever(tag, gx, ang):
    """render script"""
    o = bpy.data.objects.new(f'e61_{tag}_lever', None); COL.objects.link(o); o.parent = ROOT; o.empty_display_size = .03; o.location = (gx + .0585, YP - .046, .3035); o.rotation_euler = (ang, 0, 0)
    bm = bmesh.new(); add_lathe(bm, [(.0068, -.0062), (.0100, -.0058), (.0104, -.0045), (.0104, .0045), (.0100, .0058), (.0068, .0062)], frame((0, 0, 0), (1, 0, 0)), 40, .0006)
    add_lathe(bm, [(.0050, .008), (.0042, .014), (.0036, .030), (.0034, .041), (.0056, .0415), (.0060, .0425), (.0060, .0450), (.0050, .0455)], Matrix(), 32, .0005); add_lathe(bm, [(.0018, 0), (.0018, .012), (.0030, .0122), (.0030, .0145), (0, .0150)], frame((0, 0, 0), (0, -1, -.1)), 20, .0003)
    emit(f'{tag}_lever_arm', bm, 'chrome', parent=o); f3 = [(0, .0452), (.0055, .0452), (.0066, .0468), (.0072, .053), (.0084, .063), (.0100, .074), (.0109, .083), (.0106, .090), (.0088, .0960), (.0055, .0992), (0, .1003)]
    lathe(f'{tag}_lever_grip', f3, 'bakelite', seg=40, r=.004, n=4, parent=o); return o

def build_groups():
    g = group_meshes(); names = {'nuts': ('chrome', 32), 'thermo': ('brass', 32), 'pipe': ('copper', 32), 'esc': ('chrome', 32)}; first = {}
    first['body'] = emit_mesh('g1_body', g['body'], 'chrome', None, stain=stain_group)
    for k, (m, a) in names.items(): first[k] = emit('g1_' + k, g[k], m, a)
    for o in first.values(): o.location = (.155, YP, 0)
    for k, o in first.items():
        q = bpy.data.objects.new('e61_g0_' + k, o.data); COL.objects.link(q); q.parent = ROOT; q.location = (-.155, YP, 0); [q.modifiers.new('WN', 'WEIGHTED_NORMAL') for _ in o.modifiers]
    pm = pf_meshes(); ms = {k: o for k, o in pm.items()}; portafilter('g1', .155, .16, ms); portafilter('g0', -.155, -.42, ms)
    for o in pm.values(): bpy.data.objects.remove(o)
    lever('g1', .155, math.radians(24)); lever('g0', -.155, math.radians(118))

    bm = bmesh.new(); z, y = .2850, YP - .022; add_tube(bm, [(-.090, y, z), (.236, y, z)], .0032, 20)
    for x in (-.086, .085, .222):
        add_prism(bm, rrect(.013, .017, .002, 3), 0, .013, frame((x - .0065, y, z), (1, 0, 0)), .0008, 2); add_screw(bm, frame((x, y - .0083, z + .002), (0, -1, 0)), .0032, .0022)
        add_lathe(bm, [(.0030, 0), (.0030, .022)], frame((x, y, z), (0, 1, 0)), 16, 0); add_lathe(bm, [(.0075, .0205), (.0075, .0222)], frame((x, y, z), (0, 1, 0)), 24, .0003)
    emit('link_bar', bm, 'chrome')

def gauge(name, x, z, major, unit, title, val, red, n):
    """render script"""
    F = front(0); o0 = Matrix.Translation((x, YP, z)); A0, A1 = math.radians(225), math.radians(-45); bm = bmesh.new()
    add_lathe(bm, [(.0335, -.0005), (.0335, .0016), (.0322, .0028), (.0290, .0031), (.0287, .0088), (.0276, .0112), (.0260, .0116), (.0247, .0102), (.0244, .0040)], F, 80, .0007, 2)
    for k in range(3): add_screw(bm, F @ Matrix.Translation((.0311 * math.cos(PI / 2 + k * 2.094), .0311 * math.sin(PI / 2 + k * 2.094), .0029)), .0020, .0012)
    emit(name + '_case', bm, 'chrome', M=o0); lathe(name + '_dial', [(.0248, .0042), (0, .0042)], 'dial', F, seg=64, r=0, MO=o0)
    bm = bmesh.new(); N = 50; f = .00435
    def quad(r0, r1, w, a, zz=f): M = F @ Matrix.Rotation(a, 4, 'Z'); bm.faces.new([bm.verts.new(M @ Vector(p)) for p in ((r0, -w, zz), (r1, -w, zz), (r1, w, zz), (r0, w, zz))])
    def arc(r0, r1, a, b, m, zz=f):
        for k in range(m): p, q = a + (b - a) * k / m, a + (b - a) * (k + 1) / m; bm.faces.new([bm.verts.new(F @ Vector((r * math.cos(t), r * math.sin(t), zz))) for r, t in ((r0, p), (r1, p), (r1, q), (r0, q))])
    for k in range(N + 1): quad(.0216 - (.0044 if k % 10 == 0 else .0031 if k % 5 == 0 else .0018), .0216, .00030 if k % 10 == 0 else .00014, A0 + (A1 - A0) * k / N)
    arc(.0214, .0217, A1, A0, 64); emit(name + '_ticks', bm, 'ink', None, wn=False, M=o0)
    bm = bmesh.new(); arc(.0222, .0233, A0 + (A1 - A0) * red[1], A0 + (A1 - A0) * red[0], 16); emit(name + '_zone', bm, 'red', None, wn=False, M=o0)
    for k in range(6): a = A0 + (A1 - A0) * k / 5; text(f'{name}_n{k}', ('%g' % (major * k)).replace('.', ','), F @ Matrix.Translation((.0143 * math.cos(a), .0143 * math.sin(a), f)), .0050, bold=.00005).matrix_local = o0
    text(name + '_unit', unit, F @ Matrix.Translation((0, -.0088, f)), .0030).matrix_local = o0; text(name + '_title', title, F @ Matrix.Translation((0, .0068, f)), .0024).matrix_local = o0
    bm = bmesh.new(); add_prism(bm, [(-.0068, -.0012), (-.0045, -.0013), (.004, -.0008), (.0200, -.00013), (.0200, .00013), (.004, .0008), (-.0045, .0013), (-.0068, .0012)], .0062, .0066, F, .00008, 1); add_lathe(bm, [(.0027, .0044), (.0027, .0074), (.0018, .0080), (0, .0081)], F, 24, .0003, 2)
    nd = emit(name + '_needle', bm, 'ink', M=o0); lathe(name + '_glass', [(0, .0088), (.0248, .0084)], 'gauge_glass', F, seg=64, r=0, MO=o0)

    nd.rotation_mode = 'XYZ'; ph = [random.Random(n * 10 + i).random() * 6.3 for i in range(5)]; amp = .010 if n == 1 else .030
    for fr in range(1, 152):
        t = (fr - 1) / 150 * 2 * PI; a = A0 + (A1 - A0) * val + amp * (math.sin(31 * t + ph[0]) + .7 * math.sin(47 * t + ph[1]) + .5 * math.sin(11 * t + ph[2]) + .9 * math.sin(2 * t + ph[3]) + .35 * math.sin(63 * t + ph[4]))
        nd.rotation_euler = (0, -a, 0); nd.keyframe_insert('rotation_euler', index=1, frame=fr)
    cyc(nd)

def fcurves(id_):
    ad = id_.animation_data
    if ad and ad.action:
        for ly in ad.action.layers:
            for st in ly.strips:
                for b in st.channelbags: yield from b.fcurves
def cyc(id_, interp='LINEAR'):
    for fc in fcurves(id_):
        fc.modifiers.new('CYCLES')
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else interp

def plaque(name, t, x, z, w=None):
    """render script"""
    w = w or len(t) * .0044 + .013; F = front(); bm = bmesh.new(); add_prism(bm, rrect(w, .0115, .0055, 6, x, z), 0, .0009, F, .0003, 2); emit(name, bm, 'enamel')
    bm = bmesh.new(); P = [F @ Vector((p.x, p.y, .00092)) for p in rrect(w - .0018, .0098, .0047, 6, x, z)]; Q = [F @ Vector((p.x, p.y, .00092)) for p in rrect(w - .0028, .0088, .0042, 6, x, z)]; a, b = [bm.verts.new(p) for p in P], [bm.verts.new(p) for p in Q]
    for i in range(len(a)): j = (i + 1) % len(a); bm.faces.new((a[i], a[j], b[j], b[i]))
    emit(name + '_line', bm, 'enamel_w', None, wn=False); text(name + '_t', t, F @ Matrix.Translation((x, z, .00095)), .0066, 'enamel_w', .00008)

def valve(tag, s):
    """render script"""
    b = Vector((s * .292, YP, .462)); d = Vector((s * .42, -.90, .06)).normalized(); F = front(); bm = bmesh.new()
    add_prism(bm, fillet([(b.x - .021, b.z - .012), (b.x + .021, b.z - .012), (b.x + .021, b.z + .012), (b.x - .021, b.z + .012)], .009, 5), 0, .0050, F, .0012, 3)
    for q in (-.0145, .0145): add_hex(bm, F @ Matrix.Translation((b.x + q, b.z, 0)), .0080, .005, .0088, .0009, ang=q * 40)
    M = frame(b, d); add_lathe(bm, [(.0110, 0), (.0105, .018), (.0090, .026), (.0090, .046), (.0128, .050), (.0140, .056), (.0140, .070), (.0128, .076), (.0100, .078), (.0100, .082)], M, 48, .0014, 3); add_hex(bm, M, .0215, .081, .090, .0016); add_lathe(bm, [(.0075, .090), (.0075, .098)], M, 28)
    j = b + d * .063; od = Vector((s * .80, -.12, -.58)).normalized(); J = frame(j, od); add_lathe(bm, [(.0095, .004), (.0095, .016), (.0088, .017)], J, 36, .0008); add_hex(bm, J, .0205, .0165, .0290, .0016, ang=.2); emit(tag + '_valve', bm, 'chrome', stain=None)
    knob(tag + '_knob', frame(b + d * .092, d), .0295, .010)

    pv = bpy.data.objects.new(f'e61_{tag}_wand', None); COL.objects.link(pv); pv.parent = ROOT; pv.empty_display_size = .03; pb = j + od * .029; pv.location = pb
    lathe(tag + '_ball', [(0, -.004), (.0065, -.0025), (.0082, .002), (.0065, .0066), (.0050, .0080)], 'chrome', frame((0, 0, 0), od), seg=36, r=.0025, n=4, parent=pv)
    if s > 0: pts = [(0, 0, 0), od * .020, (s * .030, -.010, -.055), (s * .034, -.030, -.150), (s * .024, -.062, -.232)]
    else: pts = [(0, 0, 0), od * .020, (s * .030, -.008, -.050), (s * .030, -.020, -.150), (s * .020, -.030, -.205)]
    pts = [Vector(p) for p in pts]; path = smooth_path(pts, .05, 12); bm = bmesh.new(); add_tube(bm, path, .0040, 28); e = path[-1]; ed = (pts[-1] - pts[-2]).normalized(); E_ = frame(e, ed)
    if s > 0: add_lathe(bm, [(.0040, -.030), (.0052, -.0285), (.0052, -.0270), (.0040, -.0255)], E_, 28, .0004); add_lathe(bm, [(.0040, -.006), (.0060, -.0045), (.0066, .001), (.0066, .010), (.0058, .015), (.0034, .0180), (0, .0186)], E_, 40, .0012, 4)
    else: add_lathe(bm, [(.0040, -.004), (.0062, -.002), (.0066, .001), (.0066, .010), (.0058, .0108), (.0050, .0108), (.0050, .002), (0, .002)], E_, 36, .0004)
    emit(tag + '_wand_pipe', bm, 'steel', parent=pv, stain=None)
    if s > 0:
        bm = bmesh.new()
        for k in range(4): a = k * PI / 2 + .5; dd = (E_.to_3x3() @ Vector((math.cos(a) * .7, math.sin(a) * .7, 1))).normalized(); add_lathe(bm, [(.0008, 0), (0, .0001)], frame(E_ @ Vector((math.cos(a) * .0037, math.sin(a) * .0037, .01715)), dd), 12, 0)
        emit('steam_holes', bm, 'dark', None, wn=False, parent=pv)

        n = 56; rows = []; bm = bmesh.new(); r0 = lambda t: .0041 if t < -.0055 else np.interp(t, [-.0055, -.004, .001, .010, .0125], [.0042, .0060, .00665, .00665, .0062])
        for i in range(34):
            t = -.052 + .0635 * i / 33; row = []
            for k in range(n): a = 2 * PI * k / n; q = noise.fractal(Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, t * 120)), 1, 2, 4) + .25 * noise.noise(Vector((math.cos(a) * 5, math.sin(a) * 5, t * 500))); h = -.00012 + .00055 * max(-.1, q + .10 + (t + .02) * 6) * min(1, (t + .052) / .01); row.append(bm.verts.new(E_ @ Vector(((r0(t) + h) * math.cos(a), (r0(t) + h) * math.sin(a), t))))
            rows.append(row)
        for a, b_ in zip(rows, rows[1:]):
            for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b_[(k + 1) % n], b_[k]))
        emit('steam_milk', bm, 'milk', None, wn=False, parent=pv).data.shade_smooth()
        t = bpy.data.objects.new('e61_steam_tip', None); COL.objects.link(t); t.parent = pv; t.empty_display_type = 'SINGLE_ARROW'; t.empty_display_size = .05; t.matrix_local = E_ @ Matrix.Translation((0, 0, .019))

        bm = bmesh.new(); k0 = int(len(path) * .30); add_tube(bm, path[k0:k0 + 9], .0066, 24); emit('steam_grip', bm, 'rubber', parent=pv)

def build_front():
    gauge('gauge_boiler', .298, .402, .5, 'kg/cm²', 'CALDAIA', .47, (.40, .52), 1); gauge('gauge_pump', .300, .326, 3, 'kg/cm²', 'POMPA', .575, (.53, .62), 2)
    x, z = -.302, .345; F = front(); bm = bmesh.new(); add_loft(bm, [[F @ Vector((p.x, p.y, y)) for p in rrect(.0230 - 2 * d, .108 - 2 * d, .0114 - d, 8, x, z)] for d, y in ((-.0035, 0), (-.0030, .0016), (-.0015, .0024), (0, .0018), (.0004, -.0002))], True, False, False); emit('sight_rim', bm, 'chrome')
    bm = bmesh.new(); bm.faces.new([bm.verts.new(F @ Vector((p.x, p.y, .0004))) for p in rrect(.0230, .108, .0114, 8, x, z)]); emit('sight_back', bm, 'dark', None, wn=False); lathe('sight_water', [(0, -.046), (.0040, -.046), (.0040, .014), (0, .0135)], 'sightwater', Matrix.Translation((x, YP - .003, z)), seg=20, r=0); lathe('sight_tube', [(.0050, -.046), (.0050, .046)], 'gauge_glass', Matrix.Translation((x, YP - .003, z)), seg=24, r=0)
    bm = bmesh.new(); [add_hex(bm, frame((x, YP - .003, z + s * .050), (0, 0, -s)), .0125, 0, .007, .001) for s in (-1, 1)]; emit('sight_nuts', bm, 'brass')
    plaque('lbl_max', 'MASSIMO', -.262, .386); plaque('lbl_min', 'MINIMO', -.262, .306); plaque('lbl_vapore', 'VAPORE', .222, .458); plaque('lbl_acqua', 'ACQUA', -.222, .458)
    for s in (-1, 1): lathe('bumper_%d' % (s > 0), [(.0115, 0), (.0115, .006), (.0095, .011), (.004, .013), (0, .0132)], 'rubber', frame((s * .335, YP, .235 if s < 0 else .262), (0, -1, 0)), seg=32, r=.001)
    lathe('peep_rim', [(.0165, 0), (.0165, .0012), (.0150, .0018), (.0145, .0002)], 'chrome', frame((0, YP, .225), (0, -1, 0)), seg=48, r=.0004); lathe('peep', [(.0147, .0003), (0, .0003)], 'dark', frame((0, YP, .225), (0, -1, 0)), seg=32, r=0)
    valve('steam', 1); valve('water', -1)

def f_cup(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; r = np.hypot(x, y)
    zz = [-.01, 0, .003, .006, .014, .026, .040, .0545, .07]; ro = np.interp(z, zz, [.0175, .0178, .0180, .0196, .0247, .0283, .0302, .0314, .0318]); ri = np.interp(z, zz, [.008, .0135, .0135, .0140, .0200, .0243, .0267, .0288, .0295])
    d = smax((r - ro) * .93, z - .0545, .0008); d = smax(d, -z, .0012); d = smax(d, -smax((ri - r) * -.93, .0072 - z, .006), .0014); d = smax(d, -np.maximum(r - .0142, z - .0022), .0008)

    v = np.stack((x - .0355, z - .0320), -1); ell = np.hypot(v[..., 0] / 1.0, v[..., 1] / 1.12); th = np.clip((z - .018) / .03, 0, 1); ear = np.hypot((ell - .0128) * 1.0, y * (.62 - .12 * th)) - (.0026 + .0004 * th); ear = np.maximum(ear, -(r - ri - .0015)); return smin(d, ear, .0035)
def build_cups():
    box = ((-.034, -.034, -.002), (.053, .034, .057)); cup = emit_mesh('cup_under', sdf_mesh('cup_under', f_cup, *box, .0007, .16, wav=.00008), 'porcelain', None); me = sdf_mesh('cup', f_cup, *box, .001, .16, wav=.00008); me.materials.append(MAT['porcelain']); cup.location = (.155, YP + CY, .1475); cup.rotation_euler = (0, 0, -.55)

    R0 = lambda d, z: [Vector((p.x, p.y + .062, z)) for p in rrect(.560 - 2 * d, .262 - 2 * d, .018, 6)]; bm = bmesh.new(); add_loft(bm, [R0(d, z) for d, z in ((.010, .486), (0, .494), (0, .5205), (.0008, .5222), (.0028, .5222), (.0036, .5205), (.0036, .5120))], True, False, False); emit('shelf', bm, 'steel')
    bm = bmesh.new(); add_punched(bm, -.274, .274, -.062, .186, .5125, .0012, lambda x, y: abs(x) < .262 and -.052 < y < .176, .0137, .0138, .0042, .0042, .0014, False); emit('shelf_plate', bm, 'grate', 30, recalc=False, wn=False); bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((-.274, -.062, .500), (.274, -.062, .500), (.274, .186, .500), (-.274, .186, .500))]); emit('shelf_dark', bm, 'dark', None, wn=False)
    bm = bmesh.new(); add_tube(bm, [Vector((p.x, p.y + .062, .5640)) for p in rrect(.556, .258, .03, 8)], .0038, 18, True)
    for x in (-.24, -.08, .08, .24):
        for y in (-.067, .191): add_lathe(bm, [(.0060, .5215), (.0060, .5240), (.0032, .5255), (.0032, .5640)], Matrix.Translation((x, y, 0)), 20, .0004)
    emit('shelf_rail', bm, 'chrome'); h = .0128 + .5; r = random.Random(3); n = 0; spots = []
    for x, y, st in ((.238, -.024, 1), (.166, -.018, 2), (.090, -.028, 1), (.022, -.020, 2), (-.055, -.026, 1), (-.150, -.022, 2), (-.222, -.018, 1), (.205, .055, 2), (.125, .060, 1), (.045, .050, 2), (-.030, .062, 2), (-.110, .052, 1), (-.185, .058, 2), (.170, .135, 1), (.070, .130, 2), (-.080, .134, 1)):
        up = r.random() < .22; x += r.uniform(-.006, .006); y += r.uniform(-.006, .006); a = r.uniform(0, 6.28)
        for k in range(st):
            o = bpy.data.objects.new('e61_cup_%02d' % n, me); n += 1; COL.objects.link(o); o.parent = ROOT
            if k == 0: o.location = (x, y, h if up else h + .0545); o.rotation_euler = (0 if up else PI, 0, a); base = up
            elif base: o.location = (x + .001, y, h + .0370); o.rotation_euler = (r.uniform(-.05, .05), r.uniform(-.05, .05), a + r.uniform(.6, 2.6))
            else: o.location = (x + r.uniform(-.004, .004), y + r.uniform(-.004, .004), h + .1090); o.rotation_euler = (PI, 0, a + r.uniform(.6, 2.6))
    return cup

ZL = .0360; CUPX, CUPY, CUPZ = .155, YP + CY, .1475
def build_drip():
    """render script"""
    pf = bpy.data.objects['e61_g1_portafilter']; pf_m = Matrix.Translation(pf.location) @ Matrix.Rotation(pf.rotation_euler.z, 4, 'Z'); N = 22
    def prof(k):
        K = dict(small=[(1.7, .2), (1.75, -.2), (1.6, -.7), (1.1, -1.15), (0, -1.35)], hang=[(1.7, .2), (1.65, -.6), (1.75, -1.6), (2.15, -2.9), (2.3, -4.0), (1.95, -5.1), (1.1, -5.8), (0, -6.05)], neck=[(1.5, .2), (.85, -.9), (.42, -2.2), (.55, -3.4), (1.55, -4.7), (2.12, -6.1), (1.95, -7.4), (1.1, -8.2), (0, -8.5)], ball=[(.05, -4.2), (.35, -4.6), (1.2, -5.3), (1.95, -6.4), (2.02, -7.5), (1.5, -8.6), (.8, -9.05), (0, -9.2)])[k]
        p = np.array(K); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], N); q = np.stack([np.interp(t, s, p[:, i]) for i in (0, 1)], 1)
        for _ in range(2): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        return q / 1000
    def shape(q): return [Vector((r * math.cos(2 * PI * i / 24), r * math.sin(2 * PI * i / 24), z)) for r, z in q[:-1] for i in range(24)] + [Vector((0, 0, q[-1][1]))]
    base = shape(prof('small')); faces = [(j * 24 + (i + 1) % 24, j * 24 + i, (j + 1) * 24 + i, (j + 1) * 24 + (i + 1) % 24) for j in range(N - 2) for i in range(24)] + [((N - 2) * 24 + (i + 1) % 24, (N - 2) * 24 + i, (N - 1) * 24) for i in range(24)] + [tuple(range(24))]
    tz = -.0772; zl = CUPZ + ZL; hits = []
    for nm, s, T in (('R', 1, (23, 74, 121)), ('L', -1, (47, 98, 139))):
        tip = pf_m @ Vector((s * .0200, -.0008, tz - .0001)); me = bpy.data.meshes.new('e61_drop_' + nm); me.from_pydata(base, [], faces); me.shade_smooth(); me.materials.append(MAT['coffee'])
        rs = bpy.data.objects.new(f'e61_drop_{nm}_rest', me.copy()); COL.objects.link(rs); rs.parent = ROOT; rs.location = tip
        o = bpy.data.objects.new('e61_drop_' + nm, me); COL.objects.link(o); o.parent = ROOT; o.location = tip; o.shape_key_add(name='小')
        for kn, k in (('挂', 'hang'), ('细', 'neck'), ('落', 'ball')):
            kb = o.shape_key_add(name=kn)
            for v, c in zip(kb.data, shape(prof(k))): v.co = c
        KB = o.data.shape_keys.key_blocks; me.shape_keys.name = 'e61_drop_%s_key' % nm
        def key(f, a, b, c, z=0., hide=False):
            KB['挂'].value, KB['细'].value, KB['落'].value = a, b, c; [KB[q].keyframe_insert('value', frame=f) for q in ('挂', '细', '落')]; o.location.z = tip.z - z; o.keyframe_insert('location', index=2, frame=f); o.hide_render = hide; o.keyframe_insert('hide_render', frame=f)
        prev = T[-1] - 150
        for t in T:
            n = 1
            while 4.905 * (n / 30) ** 2 + .0085 < tip.z - zl: n += 1
            g0 = prev + n + 4
            for i in range(9):
                u = i / 8; f = g0 + (t - 5 - g0) * u
                if f >= 1: key(f, .92 * u ** 1.6, 0, 0)
            key(t - 5, .92, 0, 0); key(t - 3, 1, 0, 0); key(t - 1, .5, .5, 0); key(t, 0, 1, 0)
            for i in range(1, n + 1): key(t + i, 0, .25 if i == 1 else 0, .75 if i == 1 else 1, 4.905 * (i / 30) ** 2)
            key(t + n + 1, 0, 0, 0, 0., True); key(t + n + 3, 0, 0, 0, 0., False); hits.append((t + n, o.location.copy())); prev = t

        u = (1 - (T[-1] - 150 + 6)) / max(1, T[0] - 5 - (T[-1] - 150 + 6)); key(1, .92 * max(0, u) ** 1.6, 0, 0); key(151, .92 * max(0, u) ** 1.6, 0, 0); cyc(o); cyc(me.shape_keys)

    bm = bmesh.new(); rad = np.interp(ZL, [.026, .040], [.0243, .0267]) + .0006; add_lathe(bm, [(rad, .0007), (rad - .0009, .0002)] + [(rad * k / 40, 0) for k in range(38, 0, -1)] + [(0, 0)], Matrix(), 72, 0); b = emit('brew', bm, 'brew', None, wn=False); b.data.shade_smooth(); b.location = (CUPX, CUPY, zl); b.shape_key_add(name='平')
    for nm, ph in (('圈A', 0), ('圈B', PI / 2)):
        kb = b.shape_key_add(name=nm); kb.slider_min = -2; kb.slider_max = 2
        for v, q in zip(b.data.vertices, kb.data):
            r = math.hypot(v.co.x, v.co.y); q.co = v.co + Vector((0, 0, .00042 * math.cos(r * 2 * PI / .0062 + ph) * math.exp(-r / .016) * max(0, 1 - (r / rad) ** 6)))
    KB = b.data.shape_keys.key_blocks; b.data.shape_keys.name = 'e61_brew_key'
    for f in range(1, 152):
        A_ = B_ = 0
        for t, _ in hits:
            for off in (-150, 0):
                v = f - (t + off)
                if v >= 0: e = math.exp(-v / 7.); A_ += e * math.cos(v * 1.15); B_ += e * math.sin(v * 1.15)
        KB['圈A'].value, KB['圈B'].value = A_, B_; KB['圈A'].keyframe_insert('value', frame=f); KB['圈B'].keyframe_insert('value', frame=f)
    cyc(b.data.shape_keys)

def build_beads():
    """render script"""
    r = random.Random(77); bm = bmesh.new()
    def bead(p, n, s):
        t = frame(p - n * s * .12, n) @ Matrix.Rotation(r.random() * 6, 4, 'Z') @ Matrix.Diagonal((1, r.uniform(.8, 1.1), 1, 1)); add_lathe(bm, [(s * .95, 0), (s * .97, s * .3), (s * .62, s * .68), (0, s * .82)], t, 8 if s < .0008 else 12, 0)
    for nm, cnt in (('g1_body', 420), ('g0_body', 120)):
        o = bpy.data.objects['e61_' + nm]; me = o.data; ar = np.array([p.area for p in me.polygons]); cs = np.cumsum(ar) / ar.sum(); k = 0
        while k < cnt:
            p = me.polygons[int(np.searchsorted(cs, r.random()))]; n = p.normal; c = p.center
            if n.y > .15 or (n.z < -.5 and r.random() < .4) or c.z < .262: continue
            if noise.noise(c * 45) < r.uniform(-.25, .35): continue
            bead(c + o.location, n.copy(), min(.0017, r.lognormvariate(-7.75, .55))); k += 1
    for i in range(700):
        c = r.choice((.155, .30, .30)); x, z = r.gauss(c, .05), r.gauss(.235, .05)
        if abs(x) > .335 or not .16 < z < .45 or math.hypot(x - .3, z - .326) < .035 or math.hypot(x - .298, z - .402) < .035 or noise.noise(Vector((x * 38, z * 30, 2))) < r.uniform(-.2, .4): continue
        bead(Vector((x, YP, z)), Vector((0, -1, 0)), min(.0016, r.lognormvariate(-7.75, .5)))
    emit('beads', bm, 'water', None, wn=False).data.shade_smooth()

USAGE = '''道具 e61_head：1961 年双头咖啡机，操作面近景用。合集 e61_head，根 e61_head_ROOT（空物体，原点=机器底面中心/吧台面，Z 向上，操作面朝 -Y，单位米）。
【放进 club.blend】把旧机器 E61_root 的 matrix_world 原样给 e61_head_ROOT（位置约 (-3.27,0.02,0.896)，绕 Z 转 +90°，操作面朝 +X），然后把合集 E61 里除 E61_sign_*（顾客面灯牌）、E61_under_*（机身下水管）以外的物体 hide_render=True。外形、尺寸跟旧机器一致，不会穿吧台。
【材质】名字带 LOOK，look.wear() 会自动跳过；不要再对它做旧。镀铬全靠环境照出来：要有一块大的亮面（窗、灯罩）在侧后方，再有暗的屋子让它照。
【会动的】
  e61_drop_R / e61_drop_L   两张嘴的滴：形态键 挂→细→落 + 位置 z + hide_render，150 帧（30fps）自动循环（Cycles 修改器），断开帧 R:23 74 121，L:47 98 139
  e61_drop_R_rest / _L_rest 嘴边一直挂着的小水点，不动
  e61_brew                  杯里液面，形态键 圈A/圈B 跟着每一滴起波（同一循环）
  e61_gauge_boiler_needle / e61_gauge_pump_needle  指针抖，绕局部 Y 转（rotation_euler.y），150 帧循环
  e61_g1_lever（右头，竖着=正在冲） / e61_g0_lever   拨杆，绕局部 X 转：24° 竖起，118° 落下
  e61_g1_portafilter / e61_g0_portafilter   手柄，绕局部 Z 转
  e61_steam_wand / e61_water_wand   蒸汽棒、热水管，原点在球头
  e61_steam_tip             空物体，+Z=喷汽方向；蒸汽从这里起
要错开时间：把动作整体平移（channelbag 里每条 fcurve 的 keyframe_points.co.x += n），两滴、液面一起移。
【最好看的机位】右头在 x=+0.155：相机放在 (0.42,-0.75,0.31) 附近，看 (0.17,-0.15,0.29)，75–100 毫米；前后带上蒸汽棒和两只表。
【可以不要的】e61_cup_under + e61_brew（嘴下面那只杯子）、e61_beads（水珠）。
'''
def slim():
    """render script"""
    for me in bpy.data.meshes:
        n = len(me.vertices); c = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', c); q = 2. ** 22; me.vertices.foreach_set('co', np.round(c * q) / q)
        for a in [a.name for a in me.attributes if a.name in ('UVMap',)]: me.attributes.remove(me.attributes[a])
def main():
    global COL, ROOT
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30; S.unit_settings.system = 'METRIC'
    COL = bpy.data.collections.new('e61_head'); S.collection.children.link(COL); ROOT = bpy.data.objects.new('e61_head_ROOT', None); COL.objects.link(ROOT); ROOT.empty_display_size = .1
    make_materials(); build_body(); build_base(); build_groups(); build_front(); build_cups(); build_drip(); build_beads(); slim()
    t = bpy.data.texts.new('用法'); t.write(USAGE); t.use_fake_user = True
    for im in bpy.data.images: im.pack(); im.filepath = '//' + im.name
    bpy.ops.outliner.orphans_purge(do_recursive=True); S.frame_set(1); os.makedirs(os.path.dirname(OUT), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
    F = sum(len(o.data.polygons) for o in COL.objects if o.type == 'MESH'); U = sum(len(m.polygons) for m in bpy.data.meshes); print('物体', len(COL.objects), '面', F, '不重复面', U, '文件 KB', os.path.getsize(OUT) // 1024, '图', [(i.name, tuple(i.size)) for i in bpy.data.images])
    big = sorted(((len(o.data.polygons), o.name) for o in COL.objects if o.type == 'MESH'), reverse=True)[:14]; print(big)
main()
