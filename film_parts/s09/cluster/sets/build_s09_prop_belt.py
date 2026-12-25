"""render script"""
import bpy, math, os, random, sys
import numpy as np
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.dirname(HERE); D = bpy.data
for o in list(D.objects): D.objects.remove(o)
for c in list(D.collections): D.collections.remove(c)
COL = D.collections.new('S09_belt'); bpy.context.scene.collection.children.link(COL)
RN = random.Random(2004); NP = np.random.default_rng(2004); PRE = 'S09_belt_'
def V(*a): return np.array(a, float)
def nrm(v): return v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def sst(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def link(o, parent=None):
    COL.objects.link(o); o.parent = parent; return o
def empty(n, parent=None, size=.03):
    o = D.objects.new(PRE+n, None); o.empty_display_size = size; return link(o, parent)
ROOT = empty('ROOT', None, .1)

def img(name, a, srgb=False):
    h, w = a.shape[:2]; im = D.images.new(name, w, h, alpha=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    p = np.ones((h, w, 4), np.float32); p[..., :3] = a if a.ndim == 3 else a[..., None]
    im.pixels.foreach_set(p.ravel()); im.update()
    f = os.path.join(bpy.app.tempdir, name+'.jpg'); im.file_format = 'JPEG'; im.filepath_raw = f; im.save(quality=90); D.images.remove(im)
    im = D.images.load(f); im.name = name; im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; im.pack(); im.filepath_raw = '//'+name+'.jpg'; return im
WEB_W, TILE = .047, .024
def weave():
    W, H = 1536, 768; x = (np.arange(W)+.5)/W*47.0; y = (np.arange(H)+.5)/H*24.0
    X, Y = np.meshgrid(x, y); ENDS = 144; pitch = 44.0/ENDS; PICK = 1.2
    xi = (X-1.5)/pitch; i = np.floor(xi); fx = xi-i-.5
    grp = np.floor(i/16).astype(int); k = i-grp*16; k = np.where(grp % 2 == 0, k, 15-k)
    jit = NP.normal(0, .10, ENDS+80); ji = jit[np.clip(i.astype(int)+20, 0, ENDS+79)]
    amp = 1+NP.normal(0, .09, ENDS+80); ai = amp[np.clip(i.astype(int)+20, 0, ENDS+79)]
    ph = ((Y/PICK+k*.5+ji) % 4)/4
    fl = np.where(ph < .62, np.clip(np.sin(np.pi*ph/.62), 0, 1)**.55, 0)
    rnd = np.sqrt(np.clip(1-(fx*1.9)**2, 0, 1))
    fil = .5+.5*np.sin((fx*7.5+ .35*np.sin(Y*2.2+i*1.7)+ i*.37)*2*np.pi)
    h = (fl*.78+.10)*rnd*ai+fil*.055*rnd
    weft = (.16+.14*np.cos(2*np.pi*Y/PICK))*(1-fl*rnd); h = np.maximum(h, weft)

    d = np.minimum(X, 47-X); e = sst(1.75, 1.35, d)
    he = .52+.30*np.abs(np.sin(np.pi*(Y/PICK+d*.55)))**.7+.10*np.sin(2*np.pi*d/.25); he *= np.clip(d/.5, 0, 1)**.5
    gap = np.exp(-((d-1.6)/.13)**2); h = h*(1-e)+he*e-.30*gap; h = np.clip(h, 0, 1.2)
    mm = 47.0/W; my = 24.0/H; DEP = .17
    gx = np.gradient(h*DEP, axis=1)/mm; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*DEP/(2*my)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    tone = NP.normal(0, 1, ENDS+80)[np.clip(i.astype(int)+20, 0, ENDS+79)]
    return n*.5+.5, np.stack([np.clip(h, 0, 1), np.clip(.5+tone*.16, 0, 1), fl*rnd], -1)
wn, wh = weave(); I_N = img('belt_weave_nor', wn); I_H = img('belt_weave_hgt', wh)

class SH:
    def __init__(s, name, col=(.5, .5, .5), rough=.5, metal=0, **k):
        m = s.m = D.materials.new(PRE+name); m.use_nodes = True; s.N = m.node_tree.nodes; s.L = m.node_tree.links; s.b = s.N['Principled BSDF']
        s.b.inputs['Base Color'].default_value = (*col, 1); s.b.inputs['Roughness'].default_value = rough; s.b.inputs['Metallic'].default_value = metal
        for a, v in k.items(): s.b.inputs[a.replace('_', ' ')].default_value = v
    def put(s, v, sock):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, tuple): sock.default_value = (*v, 1) if len(sock.default_value) == 4 else v
        else: s.L.new(v, sock)
    def mt(s, op, a, b=0., c=None):
        n = s.N.new('ShaderNodeMath'); n.operation = op; s.put(a, n.inputs[0]); s.put(b, n.inputs[1])
        if c is not None: s.put(c, n.inputs[2])
        return n.outputs[0]
    def rng(s, v, a, b, c=0., d=1.):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        for q, x in zip((0, 1, 2, 3, 4), (v, a, b, c, d)): s.put(x, n.inputs[q])
        return n.outputs[0]
    def mix(s, f, a, b):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; s.put(f, n.inputs[0]); s.put(a, n.inputs[6]); s.put(b, n.inputs[7]); return n.outputs[2]
    def co(s, uv=None, scale=(1, 1, 1), rot=(0, 0, 0)):
        if uv: t = s.N.new('ShaderNodeUVMap'); t.uv_map = uv; o = t.outputs[0]
        else: t = s.N.new('ShaderNodeTexCoord'); o = t.outputs['Object']
        n = s.N.new('ShaderNodeMapping'); n.inputs['Scale'].default_value = scale; n.inputs['Rotation'].default_value = rot; s.L.new(o, n.inputs[0]); s.map = n; return n.outputs[0]
    def nz(s, co, scale, det=4, rough=.55):
        n = s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; s.L.new(co, n.inputs['Vector']); return n.outputs[0]
    def tex(s, im, co):
        n = s.N.new('ShaderNodeTexImage'); n.image = im; s.L.new(co, n.inputs[0]); return n.outputs[0]
    def rgb(s, c):
        n = s.N.new('ShaderNodeSeparateColor'); s.L.new(c, n.inputs[0]); return n.outputs
    def attr(s, name):
        n = s.N.new('ShaderNodeAttribute'); n.attribute_name = name; return n.outputs[0]
    def bump(s, h, dist, st=1., nor=None):
        n = s.N.new('ShaderNodeBump'); n.inputs['Distance'].default_value = dist; n.inputs['Strength'].default_value = st; s.L.new(h, n.inputs['Height'])
        if nor: s.L.new(nor, n.inputs['Normal'])
        return n.outputs[0]
    def to(s, v, name): s.put(v, s.b.inputs[name])
UVM = []
def webmat(name):
    s = SH(name, rough=.5); uv = s.co('web', (1, 1/TILE, 1)); UVM.append(s.map); r = s.rgb(s.tex(I_H, uv))
    nm = s.N.new('ShaderNodeNormalMap'); nm.uv_map = 'web'; nm.inputs['Strength'].default_value = 1.; s.L.new(s.tex(I_N, uv), nm.inputs[1])
    w = s.rgb(s.attr('wear')); m = s.co('metre'); n1 = s.nz(m, 38, 5); n2 = s.nz(m, 260, 3); n3 = s.nz(m, 9, 3)
    c = s.mix(r[0], (.011, .011, .0122), (.092, .092, .098)); c = s.mix(s.mt('MULTIPLY', r[1], .55), c, s.mix(r[0], (.015, .0148, .0155), (.135, .131, .130)))
    pol = s.mt('MULTIPLY', w[0], s.rng(n1, .34, .62)); fade = s.mt('MULTIPLY', s.rng(n3, .4, .7), .35)
    c = s.mix(s.mt('MULTIPLY', r[2], s.mt('ADD', s.mt('MULTIPLY', pol, .45), fade)), c, (.17, .16, .15))
    dirt = s.mt('MULTIPLY', w[1], s.rng(n1, .42, .66)); c = s.mix(s.mt('MULTIPLY', dirt, .6), c, (.060, .046, .030))
    st = s.rng(s.nz(m, 21, 2), .66, .70); c = s.mix(s.mt('MULTIPLY', st, .5), c, (.018, .012, .008)); s.to(c, 'Base Color')
    s.to(s.mt('SUBTRACT', s.mt('ADD', s.rng(n2, .3, .7, .46, .60), s.mt('MULTIPLY', r[0], -.06)), s.mt('MULTIPLY', pol, .20)), 'Roughness')
    s.to(s.bump(s.mt('ADD', n1, s.mt('MULTIPLY', w[2], -1.2)), .0006, .55, nm.outputs[0]), 'Normal')
    s.b.inputs['Sheen Weight'].default_value = .25; s.b.inputs['Sheen Roughness'].default_value = .45; s.b.inputs['Specular IOR Level'].default_value = .55
    return s.m
M_SH, M_LAP, M_PIL = webmat('webA'), webmat('webB'), webmat('webC')
M_FUZZ = SH('fuzz', (.16, .155, .15), .6, Sheen_Weight=.5).m
def plastic(name, col, worn, r=.42):
    s = SH(name, rough=r); o = s.co(); g = s.nz(o, 2600, 2); a = s.nz(o, 90, 6); big = s.nz(o, 26, 3)
    sc = s.nz(s.co(None, (30, 900, 60), (0, .3, .5)), 1.0, 2); sc2 = s.nz(s.co(None, (700, 50, 40), (0, -.6, .2)), 1.0, 2); sc = s.mt('MAXIMUM', s.rng(sc, .70, .76), s.rng(sc2, .71, .77))
    e = s.rgb(s.attr('wear')); ed = s.mt('MULTIPLY', e[0], s.rng(a, .38, .60)); du = s.mt('MULTIPLY', e[1], s.rng(a, .30, .62))
    c = s.mix(s.rng(big, .35, .7), col, tuple(x*1.45+.002 for x in col)); c = s.mix(s.mt('MULTIPLY', ed, .75), c, worn); c = s.mix(s.mt('MULTIPLY', sc, .35), c, worn); c = s.mix(s.mt('MULTIPLY', du, .7), c, (.10, .082, .060))
    s.to(c, 'Base Color'); s.to(s.mt('ADD', s.mt('SUBTRACT', s.rng(a, .3, .7, r-.08, r+.12), s.mt('MULTIPLY', ed, .14)), s.mt('MULTIPLY', du, .3)), 'Roughness')
    s.to(s.bump(s.mt('SUBTRACT', s.mt('MULTIPLY', g, s.mt('SUBTRACT', 1., s.mt('MULTIPLY', ed, .8))), s.mt('MULTIPLY', sc, .8)), .00012, .75), 'Normal'); return s.m
M_BLK = plastic('plastic_black', (.0105, .0105, .0115), (.050, .049, .048)); M_SOFT = plastic('plastic_soft', (.014, .014, .015), (.045, .044, .042), .55)
M_RED = plastic('plastic_red', (.42, .010, .006), (.56, .10, .07), .34); M_TRIM = plastic('plastic_trim', (.30, .285, .255), (.42, .40, .36), .5)
def steelmat(name, col, r, dirt=.5):
    s = SH(name, col, r, 1); o = s.co(); a = s.nz(o, 120, 6); w = s.rgb(s.attr('wear'))
    s1 = s.nz(s.co(None, (2600, 60, 60), (0, 0, .06)), 1., 3); s2 = s.nz(s.co(None, (60, 60, 2400), (0, .5, .0)), 1., 2); sc = s.mt('MAXIMUM', s.rng(s1, .60, .70), s.rng(s2, .66, .73))
    pit = s.rng(s.nz(o, 900, 2), .69, .74); rub = s.mt('MULTIPLY', w[0], s.rng(a, .30, .58))
    c = s.mix(rub, col, (.60, .54, .44)); c = s.mix(s.mt('MULTIPLY', pit, .8), c, (.10, .055, .03)); c = s.mix(s.mt('MULTIPLY', w[1], s.mt('MULTIPLY', s.rng(a, .4, .65), dirt)), c, (.06, .045, .03)); s.to(c, 'Base Color')
    s.to(s.mt('ADD', s.rng(a, .3, .7, r-.05, r+.08), s.mt('ADD', s.mt('MULTIPLY', sc, .16), s.mt('MULTIPLY', rub, .16))), 'Roughness')
    s.to(s.bump(s.mt('SUBTRACT', s.mt('MULTIPLY', a, .25), s.mt('MULTIPLY', sc, .35)), .00006, .8), 'Normal'); return s.m
M_CHR = steelmat('chrome', (.68, .68, .69), .16); M_STEEL = steelmat('steel', (.42, .41, .40), .38, .9)
M_CRUMB = SH('crumb', (.42, .25, .10), .85, Subsurface_Weight=.15).m; M_SALT = SH('salt', (.80, .78, .74), .4).m; M_PAINT = SH('press_paint', (.62, .58, .54), .55).m
M_TAG = SH('label', (.52, .50, .46), .7).m; M_THR = SH('thread', (.05, .05, .053), .6).m

def obj(name, v, f, mats, parent=None, wear=None, ang=35, mi=None, uv=None):
    me = D.meshes.new(PRE+name); me.from_pydata([tuple(map(float, p)) for p in v], [], f)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    if mi is not None: me.polygons.foreach_set('material_index', mi)
    if ang: me.set_sharp_from_angle(angle=math.radians(ang))
    if wear is not None:
        a = me.color_attributes.new('wear', 'FLOAT_COLOR', 'POINT'); w = np.ones((len(v), 4), np.float32); w[:, :3] = np.clip(wear, 0, 1); a.data.foreach_set('color', w.ravel())
    me.update(); return link(D.objects.new(PRE+name, me), parent)
def grid(nr, nc, off=0, cyc=True, flip=False):
    F = []
    for i in range(nr-1):
        for j in range(nc if cyc else nc-1):
            a, b = i*nc+j, i*nc+(j+1) % nc; q = (a, b, b+nc, a+nc); F.append(tuple(off+x for x in (q[::-1] if flip else q)))
    return F
def rrect(w, h, r, n=6, m=3):
    """render script"""
    r = min(r, w/2-1e-6, h/2-1e-6); P = []
    for sx, sy, q0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        P += [(sx*(w/2-r)+r*math.cos(math.pi/2*(q0+k/n)), sy*(h/2-r)+r*math.sin(math.pi/2*(q0+k/n))) for k in range(n+1)]
    out = []; N = len(P)
    for i in range(N):
        a, b = P[i], P[(i+1) % N]; out.append(a)
        if i % (n+1) == n: out += [(a[0]+(b[0]-a[0])*k/(m+1), a[1]+(b[1]-a[1])*k/(m+1)) for k in range(1, m+1)]
    return out
def loft(rings, cap=(True, True)):
    n = len(rings[0]); v = [p for r in rings for p in r]; f = grid(len(rings), n)
    if cap[0]: f.append(tuple(range(n))[::-1])
    if cap[1]: f.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    return v, f
def plate(name, loops, t, bev, mat, parent, wearf=None, res=3):
    """render script"""
    cu = D.curves.new('tmp', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(1e-6, t/2-bev); cu.bevel_depth = bev; cu.bevel_resolution = res; cu.offset = -bev
    for P in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(P)-1); sp.use_cyclic_u = True
        for p, q in zip(sp.points, P): p.co = (*q, 0, 1)
    o = D.objects.new('tmp', cu); COL.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(dg).to_mesh()
    v = [(p.co.x, -p.co.z, p.co.y) for p in m.vertices]; f = [tuple(p.vertices) for p in m.polygons]; D.objects.remove(o)
    import bmesh
    bm = bmesh.new(); B = [bm.verts.new(p) for p in v]
    for q in f:
        try: bm.faces.new([B[i] for i in q])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update()
    v = [tuple(p.co) for p in bm.verts]; f = [tuple(x.index for x in q.verts) for q in bm.faces]; bm.free()
    return obj(name, v, f, mat, parent, np.array([wearf(p) if wearf else (.4, .3, 0) for p in v]), 40)
def bez(P, n=8):
    """render script"""
    out = []; N = len(P)
    for i in range(N):
        p, a, b = (np.array(P[j % N][:2], float) for j in (i, i-1, i+1)); r = P[i][2]; da, db = nrm(a-p), nrm(b-p)
        for k in range(n+1): t = k/n; out.append(tuple((1-t)**2*(p+da*r)+2*t*(1-t)*p+t*t*(p+db*r)))
    return out
def boolean(o, cut):
    m = o.modifiers.new('b', 'BOOLEAN'); m.object = cut; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); me = D.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me; D.objects.remove(cut)
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(30))

nF = nrm(V(.11, -.92, .39)); a_ = nrm(V(.46, .39, .80)); aB = nrm(a_-nF*(a_@nF)); xB = np.cross(nF, aB)
MOUTH = V(.222, -.158, .618); BL = .104
def mat4(o, x, y, z): return Matrix(((x[0], y[0], z[0], o[0]), (x[1], y[1], z[1], o[1]), (x[2], y[2], z[2], o[2]), (0, 0, 0, 1)))
MB = mat4(MOUTH-aB*BL, xB, nF, aB)
def tf(M, P): M = np.array(M); return np.asarray(P)@M[:3, :3].T+M[:3, 3]
SINK = Matrix.Translation((0, 0, -.007))@Matrix.Rotation(math.radians(5), 4, 'Y')
pn = nrm(V(-.92, 0, -.39)); pu = nrm(V(-.39, 0, .92)); RT = math.radians(24)
rX = math.cos(RT)*V(0, 1, 0)-math.sin(RT)*pu; rZ = np.cross(rX, pn); RING0 = V(.668, .138, 1.176); MR = mat4(RING0, rX, pn, rZ)
if np.linalg.det(np.array(MR)[:3, :3]) < 0: raise SystemExit('ring frame')
ZS = BL+.0235; BAR = .0085

def crom(P, n=60):
    P = np.array(P, float); P = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
    for i in range(1, len(P)-2):
        p0, p1, p2, p3 = P[i-1:i+3]; t0 = 0; t1 = t0+np.linalg.norm(p1-p0)**.5; t2 = t1+np.linalg.norm(p2-p1)**.5; t3 = t2+np.linalg.norm(p3-p2)**.5
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1; A2 = (t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2; A3 = (t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
        B1 = (t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2 = (t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3; out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    return np.vstack(out+[P[-2:-1]])
class Path:
    """render script"""
    def __init__(s, P, W, cup=0., wav=0., seed=0, narrow=()):
        C = crom(P); s.d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); s.C = C; s.L = s.d[-1]; s.W = W; s.cup = cup; s.wav = wav; s.seed = seed; s.narrow = narrow
    def at(s, t):
        """render script"""
        E = .03; L = s.L; Lr = s.Lr; e = E/Lr; q = np.where(t < e, t*Lr, np.where(t > 1-e, L-(1-t)*Lr, E+(t-e)/(1-2*e)*(L-2*E)))
        g = lambda x: np.stack([np.interp(x, s.d, s.C[:, k]) for k in range(3)], -1)
        c = g(q); T = nrm(g(np.minimum(q+.0012, L))-g(np.maximum(q-.0012, 0))); r = q/L
        ks = [w[0] for w in s.W]; w = np.stack([np.interp(r, ks, [nrm(np.array(x[1]))[k] for x in s.W]) for k in range(3)], -1)
        w = nrm(w-T*np.sum(w*T, -1, keepdims=True)); return c, T, w, np.cross(w, T), r, q
    def pt(s, t, u, h):
        """render script"""
        c, T, w, n, r, q = s.at(t); env = sst(0, .12, r)*sst(1, .88, r)
        k = s.cup*1e-3*env*(1-u*u)+s.wav*1e-3*env*(np.sin(q*34+s.seed+u*1.3)*u*.8+np.sin(q*71+s.seed*2.1)*np.abs(u)*u*.35+.25*np.sin(q*19+s.seed))
        for a, b, m in s.narrow: k = k+m*1e-3*np.exp(-((r-a)/b)**2)*np.cos(u*math.pi*2.2+1)
        return c+w*(u*WEB_W/2)[:, None]+n*(h+k)[:, None]
NU = 22; us = np.linspace(-1, 1, NU+1); us = np.sign(us)*(1-(1-np.abs(us))**1.25)
SEC = [(u, .0006*(1 if abs(u) < .965 else .72)) for u in us*.985]+[(1.0, .0002), (1.0, -.0002)]+[(u, -.0006*(1 if abs(u) < .965 else .72)) for u in us[::-1]*.985]+[(-1.0, -.0002), (-1.0, .0002)]
def strap(name, states, mat, wearf, hairs=0, extra=None):
    """render script"""
    base = states['Basis']
    for p in states.values():
        if isinstance(p, Path): p.Lr = base.L
    L = base.L; near = np.linspace(0, .03, 34); ts = np.concatenate([near, np.linspace(.03, L-.03, max(12, int((L-.06)/.0045)))[1:-1], L-near[::-1]])/L; nr, nc = len(ts), len(SEC)
    T = np.repeat(ts, nc); U = np.tile([s[0] for s in SEC], nr); H = np.tile([s[1] for s in SEC], nr)
    f = grid(nr, nc); mi = [0]*len(f); nv = nr*nc

    ht, hu, hh, hf = [], [], [], []; hr = np.random.default_rng(len(name)*7+hairs)
    for i in range(hairs):
        t0 = hr.uniform(.0, 1); edge = hr.random() < .72; u0 = (1 if hr.random() < .5 else -1)*(1-.03*hr.random()) if edge else hr.uniform(-1, 1); sd = 1 if hr.random() < .5 else -1
        ln = hr.gamma(2.2, .00042); th = hr.uniform(0, 6.28); cur = hr.normal(0, 1.1); r = hr.uniform(.000010, .000022); pt = [0., 0., 0.]; a = th; el = hr.uniform(.2, 1.1); b0 = nv+len(ht)
        for k in range(4):
            wd = r*(1-k/4.5)
            for q in (-1, 1): ht.append(t0+(pt[0]+q*wd*math.sin(a))/L); hu.append(u0+(pt[1]-q*wd*math.cos(a))/(WEB_W/2)); hh.append(sd*(.00055 if not edge else .0002)+pt[2])
            st = ln/3; pt[0] += st*math.cos(a)*math.cos(el); pt[1] += (abs(math.sin(a))*math.copysign(1, u0) if edge else math.sin(a))*st*math.cos(el); pt[2] += sd*st*math.sin(el)*(.5 if edge else 1); a += cur*.5; el -= .22
        hf += [(b0+2*k, b0+2*k+1, b0+2*k+3, b0+2*k+2) for k in range(3)]
    T = np.concatenate([T, np.clip(ht, 0, 1)]); U = np.concatenate([U, hu]); H = np.concatenate([H, hh]); f += hf; mi += [1]*len(hf); mats = [mat, M_FUZZ]
    if extra:
        eT, eU, eH, ef, em = extra(L); off = len(T); T = np.concatenate([T, eT]); U = np.concatenate([U, eU]); H = np.concatenate([H, eH]); f += [tuple(off+x for x in q) for q in ef]; mi += [2]*len(ef); mats.append(em)
    V0 = base.pt(T, U, H); W = np.array([wearf(t*L, u, L) for t, u in zip(T, U)]); o = obj(name, V0, f, mats, ROOT, W, 60, mi); me = o.data
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    for nm, uv in (('web', np.stack([U*.5+.5, T*L], -1)), ('metre', np.stack([U*WEB_W/2, T*L], -1))):
        l = me.uv_layers.new(name=nm); l.data.foreach_set('uv', uv[li].astype(np.float32).ravel())
    o.shape_key_add(name='Basis')
    for k, p in states.items():
        if k == 'Basis': continue
        sk = o.shape_key_add(name=k); co = p.pt(T, U, H) if isinstance(p, Path) else p(V0, T, U, H); sk.data.foreach_set('co', co.astype(np.float32).ravel()); sk.slider_min = -2; sk.slider_max = 2
    print('STRAP', name, 'len', round(L, 3), {k: round(p.L, 3) for k, p in states.items() if isinstance(p, Path)}, 'verts', len(T)); return o

TG = lambda x, y, z: tf(MB, [x, y, z])
def tmat(o, n, z): z = nrm(V(*z)); n = V(*n); n = nrm(n-z*(n@z)); return mat4(V(*o), np.cross(n, z), n, z)
ML = MB@Matrix.Translation((0, 0, BL))
MT = {'HANG': tmat((.688, -.012, .790), (-.50, -.80, .40), (.30, .22, .92)), 'MID': tmat((.470, -.300, .700), (-.10, -.95, .30), (.42, .30, .84)), 'READY': ML@Matrix.Translation((0, 0, .046))}
RG = lambda x, y, z: tf(MR, [x, y, z])
def tgm(M): return lambda x, y, z: tf(M or ML, [x, y, z-BL])
SL = -.0355

def shoulder(mid, M=None, **k):
    TG = tgm(M); xB = np.array(M or ML)[:3, 0]
    P = [TG(0, -.0012, ZS-.0005), TG(0, .0030, ZS+.0025), TG(0, .0052, ZS+BAR), TG(.000, .0062, ZS+.021)]+mid+[RG(0, .0215, SL-.030), RG(0, .0110, SL-.0125), RG(0, .0050, SL+.0010), RG(0, -.0015, SL+.0012)]
    return Path(P, [(0, -xB), (.05, -xB), (.30, k.pop('wm', nrm(V(.75, -.18, -.64)))), (.58, nrm(V(.72, -.05, -.66))), (.80, nrm(V(.42, .45, -.60))), (.955, rX), (1, rX)], **k)
A0, A1 = TG(0, .0062, ZS+.021), RG(0, .0215, SL-.030)
def chord(t, sag=(0, 0, 0), skew=0., M=None): b = 4*t*(1-t)*(1+skew*(1-2*t)); A = tgm(M)(0, .0062, ZS+.021); return A+(A1-A)*t+V(*sag)*b
SH_SL = shoulder([chord(t, (-.012, -.030, -.100), .25) for t in (.08, .18, .3, .42, .54, .66, .78, .9)], cup=2.4, wav=2.6, seed=1.3, narrow=((.05, .035, .8),))
SH_TI = shoulder([chord(t) for t in (.12, .3, .5, .7, .88)], cup=.5, wav=.18, seed=.4, narrow=((.04, .03, .5), (.96, .03, .4)))
SH_BO = shoulder([V(.262, -.215, .745), V(.318, -.243, .835), V(.392, -.228, .930), V(.478, -.182, 1.020), V(.565, -.090, 1.105), V(.622, .010, 1.148)], cup=1.6, wav=.7, seed=.9, wm=nrm(V(.70, -.10, -.64)))
SH_X = {'HANG': shoulder([chord(t, (.006, -.012, -.02), .2, MT['HANG']) for t in (.2, .4, .6, .8)], MT['HANG'], cup=2., wav=1.6, seed=2.0),
        'MID': shoulder([chord(t, (.0, -.03, -.06), .2, MT['MID']) for t in (.12, .3, .5, .7, .88)], MT['MID'], cup=2., wav=1.5, seed=1.6),
        'READY': shoulder([chord(t, (-.008, -.022, -.055), .25, MT['READY']) for t in (.08, .18, .3, .42, .54, .66, .78, .9)], MT['READY'], cup=2., wav=1.8, seed=1.3)}
def flut(a, m, tw):
    def g(V0, T, U, H): b = np.sin(math.pi*m*T)*sst(0, .06, T)*sst(1, .94, T); return V0+(nF*a)[None]*b[:, None]+(nF*tw)[None]*(U*np.sin(math.pi*(m+1)*T)*sst(0, .06, T)*sst(1, .94, T))[:, None]
    return g
MSINK = np.array(MB@SINK@MB.inverted())
def sink(rev=False):
    def g(V0, T, U, H): w = (1-T)**2 if not rev else (1-T)**3; return V0+(V0@MSINK[:3, :3].T+MSINK[:3, 3]-V0)*(w*sst(1, .9, T))[:, None]
    return g
def sh_wear(s, u, L):
    e = abs(u); d = L-s
    return (.30+.55*math.exp(-((s-.10)/.09)**2)+.75*math.exp(-(d/.20)**2)+.35*sst(.80, 1, e), .20+.65*sst(.7, 1, e)*(.4+.6*math.exp(-((s-.25)/.2)**2))+.25*math.exp(-(s/.06)**2), .8*math.exp(-((s-.062)/.0022)**2)+.7*math.exp(-((s-.071-.006*u)/.0016)**2)+.5*math.exp(-((d-.055-.004*u)/.002)**2))
O_SH = strap('WEB_SHOULDER', {'Basis': SH_SL, 'TIGHT': SH_TI, 'BODY': SH_BO, **SH_X, 'SINK': sink(), 'FLUT1': flut(.005, 1, .001), 'FLUT2': flut(.003, 2, .004)}, M_SH, sh_wear, 3600)

def lap(mid, M=None, **k):
    TG = tgm(M); xB = np.array(M or ML)[:3, 0]
    P = [TG(0, .0012, ZS-.0005), TG(0, -.0030, ZS+.0025), TG(-.001, -.0062, ZS+BAR-.001), TG(-.010, -.0105, ZS+.0150)]+mid+[V(.690, -.118, .515), V(.697, -.100, .475), V(.699, -.085, .430)]
    zB = np.array(M or ML)[:3, 2]; nM = np.array(M or ML)[:3, 1]; wq = np.cross(nrm(V(.92, .05, -.25)), nM); wq = wq*(1 if wq@-xB > 0 else -1)
    return Path(P, [(0, -xB), (.035, -xB), (.10, nrm(wq-.5*xB)), (.17, nrm(wq)), (.24, nrm(wq)), (.45, k.pop('wm', V(.05, .92, -.36))), (.7, V(-.10, .95, -.10)), (.88, V(0, .95, -.28)), (1, V(0, .95, -.32))], **k)
LP_SL = lap([V(.292, -.170, .642), V(.322, -.205, .588), V(.372, -.236, .545), V(.440, -.246, .5265), V(.520, -.228, .5315), V(.590, -.196, .549), V(.645, -.160, .5655), V(.676, -.134, .552)], cup=1.2, wav=1.1, seed=2.2, narrow=((.07, .04, .5),))
LP_TI = lap([V(.302, -.155, .640), V(.360, -.156, .625), V(.440, -.156, .608), V(.530, -.153, .590), V(.610, -.149, .575), V(.648, -.144, .568), V(.676, -.132, .552)], cup=.6, wav=.2, seed=.2, narrow=((.06, .03, .5),))
LP_BO = lap([V(.300, -.205, .660), V(.350, -.255, .672), V(.440, -.285, .678), V(.530, -.268, .665), V(.610, -.215, .625), V(.655, -.165, .580), V(.680, -.135, .552)], cup=1.2, wav=.6, seed=.6)
LP_X = {'HANG': lap([V(.712, -.040, .775), V(.716, -.060, .72), V(.712, -.075, .64), V(.704, -.085, .57)], MT['HANG'], cup=1.8, wav=1.6, seed=2., wm=V(.05, .92, -.30)),
        'MID': lap([V(.545, -.300, .715), V(.590, -.275, .672), V(.630, -.225, .624), V(.660, -.175, .585), V(.680, -.138, .553)], MT['MID'], cup=1.6, wav=1.4, seed=2.),
        'READY': lap([V(.330, -.160, .660), V(.375, -.195, .612), V(.440, -.215, .570), V(.520, -.210, .550), V(.590, -.186, .556), V(.645, -.156, .5665), V(.676, -.134, .552)], MT['READY'], cup=1.8, wav=1.8, seed=2.2)}
def lp_wear(s, u, L): e = abs(u); return (.35+.5*math.exp(-((s-.1)/.1)**2)+.35*sst(.8, 1, e), .30+.6*sst(.65, 1, e)+.4*math.exp(-((s-.22)/.1)**2), .8*math.exp(-((s-.050+.004*u)/.002)**2)+.6*math.exp(-((s-.058)/.0016)**2))
O_LP = strap('WEB_LAP', {'Basis': LP_SL, 'TIGHT': LP_TI, 'BODY': LP_BO, **LP_X, 'SINK': sink(True), 'FLUT1': flut(.0025, 1, .001), 'FLUT2': flut(.0018, 2, .002)}, M_LAP, lp_wear, 2400)

xp = lambda z: float(np.interp(z, [.42, .90, 1.0, 1.10, 1.14, 1.18, 1.25], [.738, .735, .727, .700, .690, .677, .640]))
def pillar(off, **k):
    P = [RG(0, .0015, SL+.0012), RG(0, -.0035, SL+.0008), RG(0, -.0062, SL-.0100)]+[V(xp(z)-off(z), .146, z) for z in (1.085, 1.03, .96, .88, .80, .72, .64, .585)]
    return Path(P, [(0, -rX), (.03, -rX), (.16, V(0, -1, 0)), (1, V(0, -1, 0))], **k)
PL_SL = pillar(lambda z: .011+.010*math.exp(-((z-.86)/.10)**2), cup=1.6, wav=1.5, seed=3); PL_TI = pillar(lambda z: .009, cup=.4, wav=.15, seed=3)
O_PL = strap('WEB_PILLAR', {'Basis': PL_SL, 'TIGHT': PL_TI}, M_PIL, lambda s, u, L: (.35+.6*math.exp(-(s/.25)**2)+.3*sst(.8, 1, abs(u)), .3+.6*sst(.7, 1, abs(u)), .6*math.exp(-((s-.05)/.002)**2)), 1500)

PIV = empty('BUCKLE_PIVOT', ROOT); PIV.matrix_world = MB; BK = empty('BUCKLE', PIV)
bpy.context.view_layer.update()
def ring3(w, d, r, z, dy=0., n=6, m=5): return [(x, y+dy, z) for x, y in rrect(w, d, r, n, m)]
Z0 = BL-.064
prof = [(.026, .014, .005, Z0-.0002), (.0300, .0168, .0060, Z0), (.0322, .0186, .0066, Z0+.0012), (.0345, .0196, .0070, Z0+.004), (.0400, .0216, .0074, Z0+.012), (.0450, .0232, .0076, Z0+.021), (.0474, .0240, .0076, Z0+.030), (.0482, .0243, .0074, Z0+.040), (.0484, .0243, .0072, Z0+.052), (.0480, .0240, .0070, Z0+.0595), (.0470, .0230, .0066, Z0+.0622), (.0450, .0210, .0058, Z0+.0636), (.0420, .0180, .0046, Z0+.0640)]
R_ = [ring3(*p) for p in prof]+[ring3(w, d, r, z, -.0030) for w, d, r, z in ((.0330, .0068, .0014, BL), (.0318, .0056, .0010, BL-.0005), (.0312, .0050, .0008, BL-.0016), (.0310, .0048, .0007, BL-.016))]
v, f = loft(R_); f[-1] = f[-1][::-1]*1 if False else f[-1]
def bw(p):
    x, y, z = p; e = max(sst(.0195, .0238, abs(x)), sst(BL-.007, BL, z)); return (.25+.75*e, .25+.75*sst(BL-.002, BL-.006, z)*(abs(x) < .0170 and abs(y+.003) < .0035)+.3*sst(Z0+.02, Z0, z), 0)
SHELL = obj('BUCKLE_SHELL', v, f, M_BLK, BK, np.array([bw(p) for p in v]), 30)
bpy.context.view_layer.update()

BZ = BL-.0185; BW, BH = .0320, .0200
def tol(w, h, r, y): return [(x, y, BZ+z) for x, z in rrect(w, h, r, 6, 2)][::-1]
cv, cf = loft([tol(BW+.0008, BH+.0008, .0030, .0080), tol(BW+.0008, BH+.0008, .0030, .0112), tol(BW+.0030, BH+.0030, .0040, .0126), tol(BW+.0030, BH+.0030, .0040, .0160)])
cut = obj('cut', cv, cf, M_BLK, BK); bpy.context.view_layer.update(); boolean(SHELL, cut)

BTN = empty('BUTTON', BK, .01); BTN.location = (0, 0, BZ)
br = [ring for ring in ([(x, y, z) for x, z in rrect(w, h, r, 6, 2)][::-1] for w, h, r, y in [(BW, BH, .0026, .0084), (BW, BH, .0026, .0112), (BW-.0004, BH-.0004, .0026, .0118), (BW-.0014, BH-.0014, .0024, .01235), (BW-.0028, BH-.0028, .0020, .01255), (BW-.0060, BH-.0056, .0018, .01240), (BW-.0120, BH-.0100, .0014, .01215), (BW-.022, BH-.0150, .0008, .01205)])]
v, f = loft(br); obj('BUTTON_CAP', v, f, M_RED, BTN, np.array([(sst(.0118, .0125, p[1])*(.5+.5*max(sst(.010, .0155, abs(p[0])), sst(.006, .0095, abs(p[2])))), .9*sst(.0118, .0112, p[1])+.35, 0) for p in v]), 45)
cu = D.curves.new('tmp', 'FONT'); cu.body = 'PRESS'; cu.font = D.fonts.load(os.path.join(CL, 'fonts', 'NotoSansSC-Bold.otf')); cu.size = .0072; cu.space_character = 1.12; cu.align_x = cu.align_y = 'CENTER'; cu.extrude = .00016; cu.bevel_depth = .00006; cu.bevel_resolution = 1; cu.resolution_u = 6
to = D.objects.new('tmp', cu); COL.objects.link(to); tm = to.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
v = [(-p.co.x, .01212+p.co.z+.0030*(p.co.x/.016)**2*.12, p.co.y) for p in tm.vertices]; f = [tuple(p.vertices) for p in tm.polygons]; D.objects.remove(to)
s = SH('press_worn', rough=.5); q = s.rng(s.nz(s.co(), 420, 5), .42, .54); s.to(s.mix(q, (.46, .022, .014), (.60, .56, .50)), 'Base Color'); obj('PRESS', v, f, s.m, BTN, None, 35)

for sx in (-1, 1):
    vv, ff = [], []
    for k in range(6):
        z = Z0+.020+k*.0030; w = np.interp(z, [p[3] for p in prof], [p[0] for p in prof])/2; r = loft([[(sx*(w-.0004+a), y, z+b) for a, b in ((0, -.0007), (.0007, -.0004), (.0009, 0), (.0007, .0004), (0, .0007))] for y in np.linspace(-.0062, .0062, 5)])
        o0 = len(vv); vv += r[0]; ff += [tuple(o0+i for i in q) for q in r[1]]
    obj('BUCKLE_GRIP_%s' % 'LR'[sx > 0], vv, ff, M_BLK, BK, np.array([(.9, .5, 0)]*len(vv)), 30)

SP = [(0, 0, Z0+.004), (0, 0, Z0-.012), (-.002, -.0005, Z0-.030), (-.009, -.002, Z0-.050), (-.020, -.004, Z0-.072), (-.030, -.006, Z0-.098)]
C = crom(SP, 24); n = len(C); rr = []
for i, c in enumerate(C):
    t = i/(n-1); Tn = nrm(C[min(i+1, n-1)]-C[max(i-1, 0)]); X = nrm(V(1, 0, 0)-Tn*Tn[0]); Yv = np.cross(Tn, X); rib = .5+.5*math.cos(i*2*math.pi/7.0); w = .0232+.0022*rib-.002*t; d = .0098+.0020*rib
    rr.append([tuple(c+X*x+Yv*y) for x, y in rrect(w, d, .0042, 5, 2)][::-1])
v, f = loft(rr); obj('BUCKLE_STALK', v, f, M_SOFT, PIV, np.array([(.5, .6, 0)]*len(v)), 50)

TGE = empty('TONGUE', ROOT)
for n, par, M in (('HANG', ROOT, MT['HANG']), ('MID', ROOT, MT['MID']), ('READY', BK, Matrix.Translation((0, 0, BL+.046))), ('LATCH', BK, Matrix.Translation((0, 0, BL)))):
    e = empty('AT_'+n, par, .01); e.matrix_local = M; c = TGE.constraints.new('COPY_TRANSFORMS'); c.name = n; c.target = e
bpy.context.view_layer.update()
oz = -.020
out = bez([(-.0112, oz, .002), (.0112, oz, .002), (.0112, .0045, .003), (.0185, .0105, .004), (.0315, .0130, .005), (.0318, .0370, .0085), (-.0318, .0370, .0085), (-.0315, .0130, .005), (-.0185, .0105, .004), (-.0112, .0045, .003)])
slot = [(x, z+.0235) for x, z in rrect(.0510, .0078, .0030, 6, 3)]; hole = [(x, z-.011) for x, z in rrect(.0125, .0095, .0015, 4, 1)]
def tw(p): x, y, z = p; return (.35+.65*sst(.010, .0, abs(z-.004))+.5*sst(.027, .0315, abs(x)), .35+.4*sst(.014, .010, abs(z-.014)), 0)
plate('TONGUE_PLATE', [out, slot, hole], .0024, .00055, M_CHR, TGE, tw, 4)

so_ = bez([(-.0290, .0150, .004), (.0290, .0150, .004), (.0288, .0345, .0070), (-.0288, .0345, .0070)]); si = [(x, z+.0235) for x, z in rrect(.0490, .0060, .0026, 6, 3)]
plate('TONGUE_SLEEVE', [so_, si], .0062, .0016, M_BLK, TGE, lambda p: (.3+.7*sst(.024, .029, abs(p[0]))+.4*sst(.026, .034, p[2]), .3, 0), 5)

vv, ff, mi = [], [], []
def crumb(c, r, m):
    q = 7; pts = []; o0 = len(vv)
    for a in range(1, q-1):
        for b in range(q): th, ph = math.pi*a/(q-1), 2*math.pi*b/q; d = Vector((math.sin(th)*math.cos(ph), math.sin(th)*math.sin(ph), math.cos(th))); k = r*(1+.55*noise.noise(d*1.7+Vector(c)*900)+.25*noise.noise(d*4+Vector(c)*700)); vv.append((c[0]+d.x*k, c[1]+d.y*k*.7, c[2]+d.z*k*.8))
    ff.extend(grid(q-2, q, o0)); ff.append(tuple(o0+x for x in range(q))[::-1]); ff.append(tuple(o0+(q-3)*q+x for x in range(q))); mi.extend([m]*((q-3)*q+2))
for i in range(46):
    side = RN.random(); x = RN.uniform(-1, 1)*(BW/2+.0008); z = -(BH/2+.0007) if side < .6 else (BH/2+.0007)
    if side > .82: x = math.copysign(BW/2+.0009, x); z = RN.uniform(-1, 1)*BH/2
    crumb((x, RN.uniform(.0114, .0124), BZ+z), RN.uniform(.00018, .00062)*(1.2 if side < .6 else .7), RN.random() < .22)
for i in range(26): sx = RN.choice((-1, 1)); crumb((sx*RN.uniform(.0118, .0152), -.003+RN.uniform(-.0016, .0016), BL-RN.uniform(.0004, .003)), RN.uniform(.00025, .0009), RN.random() < .2)
obj('CRUMBS', vv, ff, [M_CRUMB, M_SALT], BK, None, 60, mi)

RE = empty('RING', ROOT); RE.matrix_world = MR; bpy.context.view_layer.update()
ro = bez([(-.0330, -.0520, .010), (.0330, -.0520, .010), (.0335, -.0270, .012), (.0190, .0165, .013), (-.0190, .0165, .013), (-.0335, -.0270, .012)]); rs = [(x, z+SL) for x, z in rrect(.0515, .0085, .0040, 6, 3)]
o = plate('RING_COVER', [ro, rs], .0090, .0032, M_BLK, RE, lambda p: (.2+.8*math.exp(-((p[2]-SL+.007)/.006)**2), .4*sst(-.03, .01, p[2])+.2, 0), 6); o.location = (0, .0015, 0)
v, f = loft([[(x, y, z) for x, z in rrect(2*r, 2*r, r, 9, 0)][::-1] for r, y in ((.0125, .004), (.0125, .0070), (.0120, .0082), (.0108, .0088), (.0060, .0092), (.001, .0093))]); obj('RING_CAP', v, f, M_BLK, RE, np.array([(.6, .4, 0)]*len(v)), 40)
AD = empty('ADJUSTER', ROOT); AD.matrix_world = mat4(V(.672, .138, 1.165), V(0, 1, 0), pn, nrm(np.cross(V(0, 1, 0), pn))); bpy.context.view_layer.update()
def slab(name, w, h, r, prof_, mat, par, c=(0, 0, 0), wear=(.4, .4, 0)):
    v, f = loft([[(x+c[0], y+c[1], z+c[2]) for x, z in rrect(w-2*i, h-2*i, max(.0006, r-i), 6, 2)][::-1] for i, y in prof_]); return obj(name, v, f, mat, par, np.array([wear]*len(v)), 40)
slab('ADJUST_RAIL', .040, .165, .009, ((0, -.022), (0, -.0105), (.0008, -.0092), (.0022, -.0086)), M_TRIM, AD)
slab('ADJUST_SLOT', .012, .130, .004, ((0, -.010), (.0004, -.0083), (.001, -.0081)), M_BLK, AD); slab('ADJUST_BUTTON', .026, .016, .004, ((0, -.010), (0, -.0045), (.0007, -.0036), (.002, -.0032)), M_TRIM, AD, (0, 0, .032), (.9, .5, 0))

RT0 = V(xp(.575)-.0005, .146, .575); RC = empty('RETRACTOR', ROOT); RC.matrix_world = mat4(RT0, V(0, 1, 0), V(-1, 0, 0), V(0, 0, 1)); bpy.context.view_layer.update()
plate('RETRACT_BEZEL', [bez([(-.036, -.040, .008), (.036, -.040, .008), (.036, .016, .008), (-.036, .016, .008)]), [(x, z+.004) for x, z in rrect(.054, .011, .003, 5, 2)]], .0050, .0018, M_TRIM, RC, lambda p: (.4+.5*sst(.012, .003, abs(p[2]-.004)), .6, 0)).location = (0, .001, 0)
RW = empty('RATCHET', RC, .01); RW.location = (-.0310, .0065, -.022); PW = empty('PAWL', RC, .01); PW.location = (-.0310, .0065, -.0385)
teeth = [(r*math.cos(t), r*math.sin(t)) for k in range(18) for r, t in ((.0085, 2*math.pi*k/18), (.0108, 2*math.pi*(k+.12)/18), (.0106, 2*math.pi*(k+.30)/18))]
plate('RATCHET_WHEEL', [teeth, [(x, z) for x, z in rrect(.005, .005, .0024, 5, 0)]], .0022, .0002, M_STEEL, RW, lambda p: (.8*sst(.008, .0105, math.hypot(p[0], p[2])), .6, 0), 1)
plate('PAWL_ARM', [bez([(-.0025, -.0030, .001), (.0030, -.0030, .001), (.0110, .0035, .0008), (.0088, .0072, .0004), (.0010, .0030, .001), (-.0025, .0030, .001)], 4)], .0024, .0002, M_STEEL, PW, None, 1)

PROPS = {'tight': (0., 0, 1.15, '0 松垂在空座上，1 绷直；可冲到 1.1 再回来'), 'body': (0., 0, 1, '1 绕着看不见的体形，离靠背约 20 厘米；与 tight 相加不要超过 1'), 'sink': (0., -1, 1.6, '扣子下沉：1 = 沉 7 毫米、歪 5 度，带子跟着走'),
         'flut1': (0., -2, 2, '细颤一：整条鼓，1 = 5 毫米'), 'flut2': (0., -2, 2, '细颤二：两段对扭，1 = 3 毫米'), 'plug': (1., 0, 1, '1 已系好（默认）；0 没系，锁舌垂在门柱边；0.67 对准扣口；0.67→1 插进去。没插到底时 tight、sink 留在 0'), 'press': (0., 0, 1, '红按钮按下 2.5 毫米'), 'lock': (0., 0, 1, '收紧器：棘轮转 40 度、卡爪咬上')}
for k, (v0, lo, hi, d) in PROPS.items(): ROOT[k] = v0; ROOT.id_properties_ui(k).update(min=lo, max=hi, soft_min=lo, soft_max=hi, description=d)
def drv(idb, path, expr, names, idx=-1):
    fc = idb.driver_add(path, idx) if idx >= 0 else idb.driver_add(path); d = fc.driver; d.type = 'SCRIPTED'
    for n in names: x = d.variables.new(); x.name = n; x.targets[0].id = ROOT; x.targets[0].data_path = '["%s"]' % n
    d.expression = expr
PL = {'HANG': 'max(0,1-3*plug)', 'MID': 'max(0,1-abs(3*plug-1))', 'READY': 'max(0,1-abs(3*plug-2))'}
for o in (O_SH, O_LP, O_PL):
    for kb in o.data.shape_keys.key_blocks[1:]:
        if kb.name in PL: drv(kb, 'value', PL[kb.name], ['plug'])
        else: drv(kb, 'value', kb.name.lower(), [kb.name.lower()])
for n, e in (('MID', 'min(1,max(0,3*plug))'), ('READY', 'min(1,max(0,3*plug-1))'), ('LATCH', 'min(1,max(0,3*plug-2))')): drv(TGE.constraints[n], 'influence', e, ['plug'])
drv(BK, 'location', '-0.007*sink', ['sink'], 2); drv(BK, 'rotation_euler', '%.6f*sink' % math.radians(5), ['sink'], 1); drv(BTN, 'location', '-0.0025*press', ['press'], 1)
drv(RW, 'rotation_euler', '%.5f*lock' % math.radians(-40), ['lock'], 1); drv(PW, 'rotation_euler', '%.5f*(1-lock)' % math.radians(22), ['lock'], 1)
def uvexpr(base, st): return '+'.join(['1']+['%.5f*%s' % (p.L/base.L-1, PL.get(k) or k.lower()) for k, p in st.items()]).replace('+-', '-')
SX, LX = {'TIGHT': SH_TI, 'BODY': SH_BO, **SH_X}, {'TIGHT': LP_TI, 'BODY': LP_BO, **LP_X}
for m, u, b, st in ((M_SH, UVM[0], SH_SL, SX), (M_LAP, UVM[1], LP_SL, LX)): drv(m.node_tree.nodes[u.name].inputs['Scale'], 'default_value', '%.5f*(%s)' % (1/TILE, uvexpr(b, st)), ['tight', 'body', 'plug'], 1)
tot = lambda k: (SX[k].L-SH_SL.L+LX[k].L-LP_SL.L)/TILE
drv(M_PIL.node_tree.nodes[UVM[2].name].inputs['Location'], 'default_value', '+'.join('%.4f*%s' % (tot(k), PL.get(k) or k.lower()) for k in SX).replace('+-', '-'), ['tight', 'body', 'plug'], 1)

for m in list(D.materials):
    if m.users == 0: D.materials.remove(m)
bpy.context.view_layer.update()
bad = [o.name for o in COL.objects if o.type == 'MESH' and o.data.validate(verbose=False)]
print('OBJ', len(COL.objects), 'faces', sum(len(o.data.polygons) for o in COL.objects if o.type == 'MESH'), 'fixed', bad)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 's09_prop_belt.blend'), compress=True)
