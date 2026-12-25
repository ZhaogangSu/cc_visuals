"""render script"""
import bpy, math, os, sys, random
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); D = bpy.data
sys.path.insert(0, os.path.join(HERE, '..', 'takes', '06-03')); import numpy as np, snow as SN
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.fps = 30; S.frame_end = 648
R = random.Random(63); LW = 3.7333; S0, S1 = -70, 1500
SETTLE = -999.0

def col(n):
    c = D.collections.new(n); S.collection.children.link(c); return c
C = {k: col(k) for k in ('路', '标线', '护栏', '路边', '隔音墙', '灯', '雪', '车流', '远景', '路牌', '房子')}

def obj(n, verts, faces, mat, c, smooth=False, mats=None):
    m = D.meshes.new(n); m.from_pydata(verts, [], faces)
    for q in ([mat] if not isinstance(mat, (list, tuple)) else mat): m.materials.append(q)
    if mats: m.polygons.foreach_set('material_index', mats)
    if smooth: m.polygons.foreach_set('use_smooth', [True]*len(m.polygons))
    m.update(); o = D.objects.new(n, m); C[c].objects.link(o); return o

class Geo:
    def __init__(s): s.v = []; s.f = []; s.m = []
    def box(s, a, b, mi=0, M=None):
        n = len(s.v); P = [Vector((x, y, z)) for z in (a[2], b[2]) for y in (a[1], b[1]) for x in (a[0], b[0])]
        if M: P = [M@p for p in P]
        s.v += [tuple(p) for p in P]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): s.f.append(tuple(n+i for i in q)); s.m.append(mi)
    def quad(s, pts, mi=0):
        n = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(n, n+len(pts)))); s.m.append(mi)
    def tube(s, pts, rad, k=8, mi=0):
        n = len(s.v); pts = [Vector(p) for p in pts]; rs = rad if hasattr(rad, '__len__') else [rad]*len(pts)
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); q = d.to_track_quat('Z', 'Y')
            for j in range(k): s.v.append(tuple(p+q@Vector((math.cos(j*2*math.pi/k)*rs[i], math.sin(j*2*math.pi/k)*rs[i], 0))))
        for i in range(len(pts)-1):
            for j in range(k): s.f.append((n+i*k+j, n+i*k+(j+1) % k, n+(i+1)*k+(j+1) % k, n+(i+1)*k+j)); s.m.append(mi)
        s.f.append(tuple(n+j for j in reversed(range(k)))); s.m.append(mi); e = n+(len(pts)-1)*k; s.f.append(tuple(e+j for j in range(k))); s.m.append(mi)
    def sweep(s, prof, ys, fx=None, mi=0):
        n = len(s.v); k = len(prof)
        for y in ys:
            for j, (x, z) in enumerate(prof):
                dx, dz = fx(y, j) if fx else (0, 0); s.v.append((x+dx, y, z+dz))
        for i in range(len(ys)-1):
            for j in range(k-1): s.f.append((n+i*k+j, n+i*k+j+1, n+(i+1)*k+j+1, n+(i+1)*k+j)); s.m.append(mi)
    def make(s, n, mat, c, smooth=False): return obj(n, s.v, s.f, mat, c, smooth, s.m)

class N:
    def __init__(s, name):
        s.m = D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, ty, **k):
        x = s.t.nodes.new('ShaderNode'+ty)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        else: sock.default_value = v
    def ma(s, op, a, b=0.0, c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp); s.set(x.inputs[0], a); s.set(x.inputs[1], b)
        if c is not None: s.set(x.inputs[2], c)
        return x.outputs[0]
    def mr(s, v, a, b, c=0.0, d=1.0, smooth=True):
        x = s.n('MapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR');
        for i, q in enumerate((v, a, b, c, d)): s.set(x.inputs[i], q)
        return x.outputs[0]
    def noise(s, vec, scale, detail=4, rough=.55, dist=0):
        x = s.n('TexNoise'); s.set(x.inputs['Vector'], vec); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]
    def scale(s, vec, v):
        x = s.n('VectorMath', operation='MULTIPLY'); s.set(x.inputs[0], vec); x.inputs[1].default_value = v; return x.outputs[0]
    def mix(s, f, a, b):
        x = s.n('Mix', data_type='RGBA'); s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]
    def gauss(s, v, w):
        q = s.ma('DIVIDE', v, w); return s.ma('EXPONENT', s.ma('MULTIPLY', s.ma('MULTIPLY', q, q), -1.0))
    def edge(s, vec, scale, w):
        x = s.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); s.set(x.inputs['Vector'], vec); x.inputs['Scale'].default_value = scale; return s.mr(x.outputs[0], w, 0.0)
    def bump(s, h, st, dist, normal=None):
        x = s.n('Bump'); s.set(x.inputs['Height'], h); x.inputs['Strength'].default_value = st; x.inputs['Distance'].default_value = dist
        if normal: s.set(x.inputs['Normal'], normal)
        return x.outputs[0]
    def bsdf(s, **k):
        b = s.n('BsdfPrincipled')
        for a, v in k.items(): s.set(b.inputs[a.replace('_', ' ')], v)
        return b
    def end(s, sh): s.set(s.out.inputs[0], sh.outputs[0]); return s.m

TEX = os.environ.get('S09_TEX', '/opt/work/dl_06-03')
def img(n, P, name, kind, size, rot=0.0, off=0.0):
    f = '%s_%s.jpg' % (name, kind); im = D.images.get(f)
    if not im: im = D.images.load(os.path.join(TEX, f)); im.name = f; im.pack()
    if kind != 'Diffuse': im.colorspace_settings.name = 'Non-Color'
    mp = n.n('Mapping'); n.set(mp.inputs[0], P); mp.inputs['Scale'].default_value = (1/size,)*3; mp.inputs['Rotation'].default_value = (0, 0, rot); mp.inputs['Location'].default_value = (off, off*.7, 0)
    x = n.n('TexImage'); x.image = im; n.set(x.inputs[0], mp.outputs[0]); return x.outputs[0]
def plain(name, c, rough=.6, metal=0, emit=None, e=0, bump=0, bs=8):
    n = N(name); P = n.n('NewGeometry').outputs['Position']; g = n.noise(P, bs, 5)
    cc = n.mix(n.mr(g, .3, .7), (*[x*.55 for x in c], 1), (*c, 1)); k = dict(Base_Color=cc, Roughness=rough, Metallic=metal)
    if emit: k.update(Emission_Color=(*emit, 1), Emission_Strength=e)
    if bump: k['Normal'] = n.bump(g, bump, .02)
    return n.end(n.bsdf(**k))

def lane_u(n, x):
    fr = n.ma('FRACT', n.ma('DIVIDE', n.ma('ADD', x, LW*1.5+LW*40), LW)); return n.ma('MULTIPLY', n.ma('SUBTRACT', fr, .5), LW)

def asphalt(name, tone=1.0, new=False):
    n = N(name); P = n.n('NewGeometry').outputs['Position']; sp = n.n('SeparateXYZ'); n.set(sp.inputs[0], P); x, y = sp.outputs[0], sp.outputs[1]
    au = n.ma('ABSOLUTE', lane_u(n, x)); lon = n.scale(P, (1, .12, 1))
    grain = n.noise(P, 95, 3, .7); stone = n.n('TexVoronoi'); n.set(stone.inputs['Vector'], P); stone.inputs['Scale'].default_value = 70
    big = n.noise(P, .22, 5, .6); mid = n.noise(P, 2.2, 5, .6); strk = n.noise(lon, 1.3, 5, .6)
    sc = img(n, P, 'asphalt_02', 'Diffuse', 1.5); sd = img(n, P, 'asphalt_02', 'Displacement', 1.5); srg = img(n, P, 'asphalt_02', 'Rough', 1.5)
    c = n.mix(1.0, sc, sc); hs = n.n('HueSaturation'); hs.inputs['Value'].default_value = .85*tone; hs.inputs['Saturation'].default_value = .5; n.set(hs.inputs['Color'], sc); c = hs.outputs[0]
    c = n.mix(n.mr(mid, .35, .7, 0, .6), c, (.05*tone, .049*tone, .049*tone, 1)); c = n.mix(n.mr(big, .35, .68, 0, .45), c, (.20*tone, .19*tone, .175*tone, 1))
    trk = n.ma('MULTIPLY', n.gauss(n.ma('SUBTRACT', au, .84), .33), n.mr(strk, .25, .65, .45, 1))
    c = n.mix(n.ma('MULTIPLY', trk, .72), c, (.012, .012, .013, 1))
    oil = n.ma('MULTIPLY', n.gauss(au, .30), n.mr(n.noise(n.scale(P, (1, .35, 1)), .9, 5), .46, .68)); c = n.mix(n.ma('MULTIPLY', oil, .85), c, (.007, .007, .009, 1))
    warp = n.n('VectorMath', operation='MULTIPLY_ADD'); wn = n.n('TexNoise'); n.set(wn.inputs['Vector'], P); wn.inputs['Scale'].default_value = 1.1; wn.inputs['Detail'].default_value = 6
    n.set(warp.inputs[0], wn.outputs[1]); warp.inputs[1].default_value = (1.5, 1.5, 1.5); n.set(warp.inputs[2], P); W = warp.outputs[0]
    crm = n.mr(n.noise(P, .13, 3), .43, .56); cr = n.ma('MULTIPLY', n.edge(W, .42, .012), crm); fine = n.ma('MULTIPLY', n.edge(W, 1.9, .022), n.mr(n.noise(P, .21, 3), .55, .63))
    tar = n.ma('MULTIPLY', n.edge(n.scale(W, (1, .45, 1)), .17, .020), n.mr(n.noise(P, .09, 2), .42, .5))
    joint = n.mr(n.ma('ABSOLUTE', n.ma('SUBTRACT', au, LW/2)), .03, .0)
    if new: cr = n.ma('MULTIPLY', cr, 0.0); fine = cr; tar = cr
    dark = n.ma('MAXIMUM', n.ma('MAXIMUM', cr, fine), n.ma('MULTIPLY', joint, .7)); c = n.mix(n.ma('MULTIPLY', dark, .92), c, (.004, .004, .004, 1)); c = n.mix(tar, c, (.006, .006, .007, 1))

    wet = n.ma('ADD', n.mr(n.noise(n.scale(P, (1, .3, 1)), .33, 6, .62), .42, .62), n.ma('MULTIPLY', trk, .35), clamp=True)
    c = n.mix(n.ma('MULTIPLY', wet, .55), c, n.mix(1.0, c, (.012, .012, .014, 1)))
    ax = n.ma('ABSOLUTE', n.ma('SUBTRACT', x, .45)); edge = n.ma('MAXIMUM', n.mr(ax, 5.4, 8.0, 0, 1), 0)
    mx = n.mr(n.ma('ABSOLUTE', n.ma('SUBTRACT', x, 15.1)), 5.6, 8.2, 0, 1); edge = n.ma('MINIMUM', edge, mx)
    sn = n.mr(n.ma('ADD', n.noise(n.scale(P, (1, .4, 1)), 1.4, 8, .68), n.ma('MULTIPLY', edge, .42)), .70, .92); c = n.mix(n.ma('MULTIPLY', sn, .8), c, (.33, .33, .34, 1))
    salt = n.ma('MULTIPLY', n.mr(n.noise(lon, .8, 7, .7), .52, .75), n.mr(trk, .4, 0)); c = n.mix(n.ma('MULTIPLY', salt, .16), c, (.4, .39, .37, 1))
    ro = n.ma('ADD', n.mr(wet, 0, 1, .74, .17), n.ma('MULTIPLY', n.ma('SUBTRACT', grain, .5), .22)); ro = n.ma('SUBTRACT', ro, n.ma('MULTIPLY', n.ma('MAXIMUM', tar, oil), .15), clamp=True); ro = n.ma('MAXIMUM', ro, n.ma('MULTIPLY', sn, .7))
    h = n.ma('SUBTRACT', n.ma('MULTIPLY', sd, 2.2), n.ma('MULTIPLY', dark, 1.5)); h = n.ma('ADD', h, n.ma('MULTIPLY', sn, .8))
    st = n.n('Bump'); n.set(st.inputs['Height'], h); st.inputs['Distance'].default_value = .007; n.set(st.inputs['Strength'], n.mr(wet, 0, 1, .9, .5))
    return n.end(n.bsdf(Base_Color=c, Roughness=ro, Normal=st.outputs[0], Specular_IOR_Level=.55))

ref = D.objects.new('CAR_REF', None); C['标线'].objects.link(ref); ref.location = (0, 60, 0)

def paint(name, base, film=False):
    """render script"""
    n = N(name); P = n.n('NewGeometry').outputs['Position']; sp = n.n('SeparateXYZ'); n.set(sp.inputs[0], P); oi = n.n('ObjectInfo'); oc = n.n('SeparateColor'); n.set(oc.inputs[0], oi.outputs['Color']); said, wear, ret = oc.outputs
    au = n.ma('ABSOLUTE', lane_u(n, sp.outputs[0])); trk = n.gauss(n.ma('SUBTRACT', au, .84), .36)
    g1 = n.noise(P, 34, 5, .75); g2 = n.noise(P, 3.1, 7, .68); g3 = n.noise(n.scale(P, (1, .25, 1)), 7, 5, .6)
    sm = n.ma('ADD', n.ma('ADD', n.ma('MULTIPLY', g1, .34), n.ma('MULTIPLY', g2, .44)), n.ma('MULTIPLY', g3, .22))
    th = n.ma('ADD', n.ma('ADD', .27, n.ma('MULTIPLY', wear, .19)), n.ma('MULTIPLY', n.ma('MULTIPLY', trk, wear), .10)); keep = n.mr(sm, th, n.ma('ADD', th, .035))
    wn = n.n('TexNoise'); n.set(wn.inputs['Vector'], P); wn.inputs['Scale'].default_value = 2.0; wn.inputs['Detail'].default_value = 5; W = n.n('VectorMath', operation='MULTIPLY_ADD'); n.set(W.inputs[0], wn.outputs[1]); W.inputs[1].default_value = (.7, .7, .7); n.set(W.inputs[2], P)
    ck = n.ma('MULTIPLY', n.edge(W.outputs[0], 1.15, .016), n.mr(wear, .1, .45)); keep = n.ma('MULTIPLY', keep, n.ma('SUBTRACT', 1.0, ck))
    dirt = n.mr(n.noise(P, 1.2, 7, .7), .38, .72); c = n.mix(n.ma('MULTIPLY', dirt, .55), (*base, 1), (*[v*.42 for v in base], 1)); c = n.mix(n.ma('MULTIPLY', trk, .35), c, (.10, .095, .09, 1)); c = n.mix(n.mr(g1, .35, .6, .35, 0), c, (.07, .065, .06, 1))

    tc = n.n('TexCoord', object=ref); q = n.n('SeparateXYZ'); n.set(q.inputs[0], tc.outputs['Object']); d = n.ma('SUBTRACT', n.ma('MULTIPLY', q.outputs[1], -1.0), 2.7)
    lat = n.ma('DIVIDE', n.ma('ABSOLUTE', q.outputs[0]), n.ma('ADD', 1.6, n.ma('MULTIPLY', n.ma('MAXIMUM', d, 0), .52)))
    beam = n.ma('MULTIPLY', n.ma('MULTIPLY', n.mr(d, .3, 4.0), n.mr(d, 30, 9.0)), n.mr(lat, 1.25, .35))
    bead = n.n('TexVoronoi'); n.set(bead.inputs['Vector'], P); bead.inputs['Scale'].default_value = 26; sc = n.n('SeparateColor'); n.set(sc.inputs[0], bead.outputs['Color']); spark = n.ma('MULTIPLY', n.mr(sc.outputs[0], .80, .99), n.mr(bead.outputs[0], .34, .08))
    amt = n.ma('ADD', n.ma('MULTIPLY', n.ma('MULTIPLY', beam, ret), .42), said); em = n.ma('MULTIPLY', amt, n.ma('ADD', .62, n.ma('MULTIPLY', spark, 4.5)))
    ec = n.mix(.42, c, (*[min(1, v*1.12+.05) for v in base], 1))
    hgt = n.ma('ADD', g1, n.ma('MULTIPLY', keep, .8)); nr = n.bump(hgt, .55, .012)
    b = n.bsdf(Base_Color=c, Roughness=n.mr(g2, .3, .7, .28, .6), Normal=nr, Emission_Color=ec, Emission_Strength=em)
    if film:
        tl = n.n('BsdfTranslucent'); n.set(tl.inputs[0], c); ad = n.n('MixShader'); ad.inputs[0].default_value = .45; n.set(ad.inputs[1], b.outputs[0]); n.set(ad.inputs[2], tl.outputs[0]); b = ad
    tr = n.n('BsdfTransparent'); mx = n.n('MixShader'); al = n.ma('MULTIPLY', keep, oi.outputs['Alpha'])
    if film: al = n.ma('MULTIPLY', al, n.mr(g3, .3, .7, .55, .95))
    n.set(mx.inputs[0], al); n.set(mx.inputs[1], tr.outputs[0]); n.set(mx.inputs[2], b.outputs[0]); return n.end(mx)

WHITE = paint('漆_旧白', (.70, .68, .60)); YEL = paint('漆_旧黄', (.74, .46, .075))

ASP = asphalt('沥青_旧'); PAT = asphalt('沥青_补丁', .42, True); PAT2 = asphalt('沥青_补丁灰', 1.7, True)
def ground(n, x0, x1, mat, c='路', z=0.0, step=60):
    ys = [-s for s in range(S0, S1+step, step)]; v = [(x, y, z) for y in ys for x in (x0, x1)]
    return obj(n, v, [(i*2, i*2+2, i*2+3, i*2+1) for i in range(len(ys)-1)], mat, c)
ground('路面', -8.9, 24.4, ASP)
g = Geo(); tarM = plain('灌缝胶', (.009, .009, .01), .22)
for i in range(70):
    s = -40+i*9.5+R.uniform(-3, 3); lane = R.choice((-1, 0, 1, 1, 4, 5, 6, -1.7)); cx = lane*LW*.98+R.uniform(-.4, .4) if lane != 0 else R.uniform(-.7, .7); w = R.choice((1.1, 1.7, 2.6, 3.3)); L = R.choice((1.2, 2.2, 4.5, 9, 14)); z = .004+i*.00002; k = R.uniform(-.03, .03)
    q = [(cx+a*w/2+k*b*L/2+R.uniform(-.04, .04), -(s+b*L/2)+R.uniform(-.05, .05)) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    g.quad([(*p, z) for p in q], R.choice((0, 0, 1)))
    for a in range(4):
        p, r = Vector(q[a]), Vector(q[(a+1) % 4]); d = (r-p).normalized(); nn = Vector((-d.y, d.x))*.045; m = 7
        for j in range(m):
            t0, t1 = j/m, (j+1)/m; f = lambda t: .6+.8*abs(noise.noise(Vector((t*9, i*3.1, a*7.7))))
            A, B = p.lerp(r, t0), p.lerp(r, t1); g.quad([(*(A-nn*f(t0)), z+.002), (*(B-nn*f(t1)), z+.002), (*(B+nn*f(t1)), z+.002), (*(A+nn*f(t0)), z+.002)], 2)
g.make('补丁', [PAT, PAT2, tarM], '路')

g = Geo(); steel = plain('钢_旧', (.22, .21, .2), .42, .9, bump=.3)
for s in range(-60, 700, 46): g.box((-8.6, -s-.06, 0), (7.5, -s+.06, .006), 0)
for x, s in SN.HOLES:
    M = Matrix.Translation((x, -s, 0)); pts = [(x+.36*math.cos(a*math.pi/12), -s+.36*math.sin(a*math.pi/12), .012) for a in range(24)]; g.quad(pts, 1)
    for a in range(-3, 4): g.box((x-.24, -s+a*.075-.015, .012), (x+.24, -s+a*.075+.015, .02), 0)
g.make('缝和井盖', [tarM, steel], '路')

def snowmat(name, kind):
    """render script"""
    n = N(name); P = n.n('NewGeometry').outputs['Position']; at = lambda a: n.n('Attribute', attribute_name=a).outputs['Fac']; th = at('th')
    stone = img(n, P, 'asphalt_snow', 'Displacement', 1.35, .4); thinc = img(n, P, 'asphalt_snow', 'Diffuse', 1.35, .4); crumb = img(n, P, 'snow_03', 'Displacement', 1.1, 1.1); soft = img(n, P, 'snow_02', 'Displacement', 1.9, .7)
    f1 = n.noise(P, 26, 5, .7); f2 = n.noise(P, 5, 6, .7); f3 = n.noise(P, .7, 5, .6); f4 = n.noise(P, 210, 2, .6)
    t = n.ma('ADD', th, n.ma('ADD', n.ma('MULTIPLY', n.ma('SUBTRACT', .5, stone), .011), n.ma('MULTIPLY', n.ma('SUBTRACT', f1, .5), .007)))
    k = n.mr(t, .0015, .0115); wetd = n.mix(.72, thinc, (.018, .017, .016, 1))
    clean = n.mix(n.mr(f2, .35, .7), (.80, .80, .82, 1), (.62, .62, .63, 1)); clean = n.mix(n.mr(n.ma('ADD', n.ma('MULTIPLY', f3, .7), n.ma('MULTIPLY', f1, .3)), .48, .72, 0, .32), clean, (.24, .21, .18, 1)); clean = n.mix(n.mr(f4, .60, .75, 0, .35), clean, (.25, .24, .23, 1))

    pack = n.mr(n.ma('ADD', n.ma('MULTIPLY', n.noise(n.scale(P, (1, .35, 1)), .30, 5, .6), .7), n.ma('MULTIPLY', f2, .3)), .47, .60); clean = n.mix(n.ma('MULTIPLY', pack, .75), clean, (.40, .41, .43, 1))
    lumps = n.noise(P, 7.5, 5, .68); pits = n.n('TexVoronoi'); n.set(pits.inputs['Vector'], P); pits.inputs['Scale'].default_value = 11; pit = n.mr(pits.outputs[0], .05, .55)
    clean = n.mix(n.mr(n.ma('ADD', n.ma('MULTIPLY', lumps, .6), n.ma('MULTIPLY', crumb, .4)), .34, .54, .42, 0), clean, (.27, .275, .29, 1))
    c = n.mix(k, wetd, clean); ro = n.ma('SUBTRACT', n.mr(k, 0, 1, .20, .78), n.ma('MULTIPLY', pack, .30))
    big = n.ma('ADD', n.ma('MULTIPLY', lumps, 1.0), n.ma('ADD', n.ma('MULTIPLY', pit, .35), n.ma('MULTIPLY', crumb, .7))); big = n.ma('MULTIPLY', big, n.ma('MULTIPLY', k, n.mr(pack, 0, 1, 1, .35)))
    hh = n.ma('ADD', n.ma('ADD', n.ma('MULTIPLY', crumb, .55), n.ma('MULTIPLY', soft, .6)), n.ma('ADD', n.ma('MULTIPLY', f1, .6), n.ma('MULTIPLY', f4, .3))); hh = n.ma('ADD', n.ma('MULTIPLY', hh, k), n.ma('MULTIPLY', stone, n.ma('SUBTRACT', 1.0, k)))

    tc = n.n('TexCoord', object=ref); q = n.n('SeparateXYZ'); n.set(q.inputs[0], tc.outputs['Object']); dd = n.ma('SUBTRACT', n.ma('MULTIPLY', q.outputs[1], -1.0), 2.8); lat = n.ma('DIVIDE', n.ma('ABSOLUTE', q.outputs[0]), n.ma('ADD', 1.5, n.ma('MULTIPLY', n.ma('MAXIMUM', dd, 0), .4)))
    bm = n.ma('MULTIPLY', n.ma('MULTIPLY', n.mr(dd, .4, 2.5), n.mr(dd, 24, 4)), n.mr(lat, 1.3, .3)); vo = n.n('TexVoronoi'); n.set(vo.inputs['Vector'], P); vo.inputs['Scale'].default_value = 34; sc = n.n('SeparateColor'); n.set(sc.inputs[0], vo.outputs['Color'])
    sp = n.ma('MULTIPLY', n.ma('MULTIPLY', n.mr(sc.outputs[0], .955, .995), n.mr(vo.outputs[0], .30, .10)), n.ma('MULTIPLY', bm, k))
    b = n.bsdf(Base_Color=c, Roughness=ro, Normal=n.bump(hh, .9, .012, n.bump(big, 1.0, .034)), Specular_IOR_Level=.5, Emission_Color=(.82, .91, 1, 1), Emission_Strength=n.ma('MULTIPLY', sp, 5.0))
    if kind == 'static': return n.end(b)
    y = n.n('SeparateXYZ'); n.set(y.inputs[0], P); cut = n.n('Value'); cut.name = 'CUT'; cut.outputs[0].default_value = 60; past = n.ma('GREATER_THAN', y.outputs[1], cut.outputs[0])
    if kind == 'base': al = n.ma('SUBTRACT', 1.0, n.ma('MULTIPLY', past, n.ma('LESS_THAN', n.ma('ABSOLUTE', at('du')), 1.47)))
    else:

        tu = at('tu'); inn = at('inn'); au = n.ma('ABSOLUTE', tu); yy = n.ma('MULTIPLY', y.outputs[1], 1/.041); saw = lambda v: n.ma('ABSOLUTE', n.ma('SUBTRACT', n.ma('FRACT', v), .5))
        lug = n.mr(saw(n.ma('ADD', yy, n.ma('MULTIPLY', au, 16))), .33, .41); rib = n.mr(n.ma('MINIMUM', n.ma('ABSOLUTE', n.ma('SUBTRACT', au, .022)), n.ma('ABSOLUTE', n.ma('SUBTRACT', au, .062))), .0065, .0035)
        gro = n.ma('MAXIMUM', n.ma('MULTIPLY', lug, n.mr(au, .02, .045)), rib); patch = n.noise(n.scale(P, (1, .3, 1)), 2.6, 6, .68); left = n.ma('MULTIPLY', gro, n.mr(n.ma('ADD', patch, n.ma('MULTIPLY', n.ma('SUBTRACT', f1, .5), .5)), .30, .45)); left = n.ma('MAXIMUM', left, n.mr(n.ma('ADD', patch, n.ma('MULTIPLY', n.ma('SUBTRACT', crumb, .5), .5)), .54, .62))
        ice = n.bsdf(Base_Color=n.mix(n.mr(f1, .3, .7), (.50, .50, .51, 1), (.24, .23, .22, 1)), Roughness=n.mr(f2, .3, .7, .14, .42), Normal=n.bump(n.ma('ADD', n.ma('MULTIPLY', gro, .7), n.ma('MULTIPLY', f1, .8)), .8, .005))
        m2 = n.n('MixShader'); inside = n.mr(inn, .45, .75); n.set(m2.inputs[0], inside); n.set(m2.inputs[1], b.outputs[0]); n.set(m2.inputs[2], ice.outputs[0]); b = m2; al = n.ma('MULTIPLY', past, n.ma('SUBTRACT', 1.0, n.ma('MULTIPLY', inside, n.ma('SUBTRACT', 1.0, left))))
    tr = n.n('BsdfTransparent'); mx = n.n('MixShader'); n.set(mx.inputs[0], al); n.set(mx.inputs[1], tr.outputs[0]); n.set(mx.inputs[2], b.outputs[0]); return n.end(mx)
SNS, SNB, SNT = snowmat('新雪', 'static'), snowmat('新雪_路面', 'base'), snowmat('新雪_车辙', 'track'); SNB.use_fake_user = SNT.use_fake_user = True
def sheet(n, x0, x1, dx, rows, f): s_ = np.array(rows, float); X, Y = np.meshgrid(np.arange(x0, x1+dx/2, dx), s_); H = f(X, Y); return SN.grid(n, X, -s_, H, {'th': H}, SNS, C['雪'])
far = list(np.arange(-50, 360, .28))+list(np.arange(360, 1000, 3.0))
def opp(x, s):
    h = SN.height(x, s, 14.93, 5.6, False); l = np.abs(((x-9.333) % LW)-LW/2); wob_ = .10*(SN.vn(x*0+3, s*.05, 5)-.5)
    return h-(.0085*np.exp(-((l-.82+wob_)/.20)**2)+.006*np.exp(-((l-.70)/.40)**2))*(.45+.9*SN.fbm(x, s*.18, 1.2, 77))
sheet('新雪_对向', 8.3, 24.3, .11, far, opp)
def svc(x, s): h = .03+.03*(SN.fbm(x, s, .8, 90)-.5)+.02*(SN.fbm(x, s, 4, 95)-.5); l = np.abs(x+20.3+.5*(SN.vn(x*0, s*.03, 8)-.5)); return h-.036*np.exp(-((l-.8)/.20)**2)*(.5+SN.fbm(x, s*.3, 1.5, 98))
sheet('新雪_辅路', -23.2, -15.6, .11, [q for q in far if q < 600], lambda x, s: svc(x, s)-.01)

def amp(s): t = min(1, max(0, 1-(s-6)/(SETTLE-6))); return t**1.15
def wob(s, k=0): return amp(s)*(.62*noise.noise(Vector((s*.11, k*7.7, 1)))+.34*noise.noise(Vector((s*.37, k*3.1, 5))))
def strip(g, x, s0, s1, w, k, mi=0, z=.016, straight=False, step=1.0, tilt=0):
    n = max(1, int((s1-s0)/step)); L = len(g.v)
    for i in range(n+1):
        s = s0+(s1-s0)*i/n; dx = 0 if straight else wob(s, k)+tilt*(s-(s0+s1)/2); ww = w*(1 if straight else 1+.35*amp(s)*noise.noise(Vector((s*.8, k, 9))))
        for a, zz in ((-1, .001), (-.94, z), (.94, z), (1, .001)): g.v.append((x+dx+a*ww/2, -s, zz))
    for i in range(n):
        for j in range(3): g.f.append((L+i*4+j, L+i*4+j+1, L+i*4+4+j+1, L+i*4+4+j)); g.m.append(mi)
    g.f.append((L, L+1, L+2, L+3)); g.m.append(mi); e = L+n*4; g.f.append((e+3, e+2, e+1, e)); g.m.append(mi)
old, neat = Geo(), Geo(); studs = Geo()
s = -58.0; i = 0
while s < S1-20:
    for lane, x in ((0, -LW/2), (1, LW/2)):
        G = old if s < SETTLE else neat; a = amp(s)
        strip(G, x+R.uniform(-.13, .13)*a, s+R.uniform(-.6, .6)*a, s+3.05+R.uniform(-.7, .7)*a, .15, lane, 0, tilt=R.uniform(-.045, .045)*a)
        if a > .25 and R.random() < .4: strip(old, x+R.uniform(-.32, .32), s+R.uniform(-1, 2), s+3+R.uniform(-1, 1), .13, lane+9, 0, .008, tilt=R.uniform(-.05, .05))
        studs.box((x-.05, -(s+7.6)-.05, 0), (x+.05, -(s+7.6)+.05, .022));
    for x in (13.07, 16.8): strip(neat, x, s+4, s+7.05, .15, 5, 0, straight=True)
    s += 12.19; i += 1
strip(neat, -LW*1.5, S0, S1, .16, 3, straight=True, step=30); strip(neat, LW*1.5, S0, S1, .16, 4, 1, straight=True, step=30)
strip(neat, 9.33, S0, S1, .16, 0, 1, straight=True, step=30); strip(neat, 20.53, S0, S1, .16, 0, 0, straight=True, step=30)
a = neat.make('标线_旧', [WHITE, YEL], '标线'); a.color = (0, .62, .7, 1); a = studs.make('反光道钉', [WHITE], '标线'); a.color = (0, 0, 2.6, 1)

conc = N('混凝土_护栏'); P = conc.n('NewGeometry').outputs['Position']; st = conc.noise(conc.scale(P, (2, 2, .25)), 1.6, 8, .68); fg = conc.noise(P, 22, 5, .6)
cc = conc.mix(conc.mr(st, .38, .68), (.27, .26, .24, 1), (.095, .09, .085, 1)); z = conc.n('SeparateXYZ'); conc.set(z.inputs[0], P); cc = conc.mix(conc.mr(z.outputs[2], .32, .0, 0, .8), cc, (.05, .047, .044, 1)); CONC = conc.end(conc.bsdf(Base_Color=cc, Roughness=.78, Normal=conc.bump(fg, .5, .01)))
g = Geo(); prof = [(-.30, 0), (-.30, .08), (-.13, .33), (-.08, .81), (.08, .81), (.13, .33), (.30, .08), (.30, 0)]
s = S0
while s < 900:
    g.sweep([(7.9+x, z) for x, z in prof], [-(s+.02), -(s+3.0)], lambda y, j, r=R.uniform(-.02, .02): (r, 0)); s += 3.05
g.make('中央水泥护栏', CONC, '护栏')
g = Geo(); wb = [(0, .46), (.05, .50), (.05, .56), (0, .60), (0, .64), (.05, .68), (.05, .74), (0, .78)]
galv = plain('镀锌板', (.42, .43, .44), .38, .85, bump=.15, bs=5)
for bx, sg in ((-9.0, 1), (24.5, -1)):
    g.sweep([(bx+sg*x, z) for x, z in wb], [-s for s in range(S0, 900, 4)], lambda y, j, k=bx: (.03*noise.noise(Vector((y*.09, k, 0))), .02*noise.noise(Vector((y*.13, k, 4)))))
    for s in range(S0, 900, 2): g.box((bx-sg*.17-.06, -s-.05, 0), (bx-sg*.17+.06, -s+.05, .76));
g.make('波形护栏', galv, '护栏')
g = Geo()
for s in range(S0, 900, 12): g.box((-8.97, -s-.04, .8), (-8.93, -s+.04, .92)); g.box((7.86, -s-.04, .81), (7.94, -s+.04, .92))
a = g.make('护栏反光片', [YEL], '护栏'); a.color = (0, 0, 2.6, 1)
wall = N('隔音墙'); P = wall.n('NewGeometry').outputs['Position']; br = wall.n('TexBrick'); mp = wall.n('Mapping'); mp.inputs['Rotation'].default_value = (0, math.radians(90), math.radians(90)); wall.set(mp.inputs[0], P); wall.set(br.inputs['Vector'], wall.scale(mp, (1, 1, 1))); br.inputs['Scale'].default_value = 1.6
wn = wall.noise(wall.scale(P, (1, 1, .2)), 1.2, 8, .7); w1 = wall.mix(wall.mr(wn, .35, .7), (.20, .165, .13, 1), (.075, .063, .052, 1)); WALL = wall.end(wall.bsdf(Base_Color=w1, Roughness=.85, Normal=wall.bump(wall.noise(P, 9, 6, .7), .7, .03)))
g = Geo()
for i, s in enumerate(range(S0, 900, 5)):
    g.box((-13.45, -(s+4.82), 0), (-13.3, -s-.18, 4.7+.02*(i % 3))); g.box((-13.55, -s-.18, 0), (-13.15, -s+.18, 5.05)); g.box((-13.52, -(s+4.82), 4.7), (-13.22, -s-.18, 4.82))
g.make('隔音墙', WALL, '隔音墙')
snowM = N('脏雪'); P = snowM.n('NewGeometry').outputs['Position']; a1 = snowM.noise(P, 1.7, 8, .72); a2 = snowM.noise(P, 13, 6, .7); c1 = snowM.mix(snowM.mr(a1, .4, .66), (.50, .51, .54, 1), (.20, .19, .185, 1)); c1 = snowM.mix(snowM.mr(a2, .54, .76, 0, .5), c1, (.09, .085, .08, 1))
SNOW = snowM.end(snowM.bsdf(Base_Color=c1, Roughness=.62, Subsurface_Weight=.08, Normal=snowM.bump(a2, .8, .05)))
def bank(n, xc, w, h, seed, dens=.0):
    g = Geo(); ys = [-(S0+i*.45) for i in range(int((640-S0)/.45))]; k = 11
    prof = [(xc+(j/(k-1)-.5)*w, 0) for j in range(k)]
    def fx(y, j):
        t = j/(k-1); e = math.sin(math.pi*t); a = noise.noise(Vector((y*.07, seed, 0)))+.45*noise.noise(Vector((y*.4, seed, 3)))+dens
        z = max(-.03, h*(a*1.5+.22)*e**.7+.10*noise.noise(Vector((y*1.3, t*6, seed)))*e+.05*noise.noise(Vector((y*3.4, t*13, seed)))-.02)
        return (.45*noise.noise(Vector((y*.22, seed, 7)))*w*.4, z)
    g.sweep(prof, ys, fx); return g.make(n, SNOW, '雪', True)
bank('雪埂_右', -8.25, 1.7, .42, 11, .05); bank('雪埂_中', 7.15, 1.15, .30, 23, 0); bank('雪埂_对向内', 8.7, 1.0, .26, 31); bank('雪埂_对向外', 23.7, 1.7, .4, 47, .1); bank('雪_墙根', -12.5, 2.0, .35, 59, .2); bank('雪_沟', 27.5, 4.5, .35, 71, .15)
for o in C['雪'].objects:
    pass
g = Geo()
for i in range(1500):
    s = R.uniform(-40, 640); x = R.choice((-7.6, 6.8, -10.5, 23))+R.gauss(0, .45); r = R.uniform(.02, .09); M = Matrix.Translation((x, -s, r*.5))@Matrix.Rotation(R.uniform(0, 3), 4, 'Z')@Matrix.Rotation(R.uniform(0, 3), 4, 'X'); g.box((-r, -r*.8, -r*.7), (r, r*.8, r*.7), 0, M)
for i in range(5200):
    s = R.uniform(-30, 340); x = R.uniform(-8, 7); r = R.uniform(.007, .030)*R.uniform(.5, 1.2); M = Matrix.Translation((x, -s, .014+r*.4))@Matrix.Rotation(R.uniform(0, 3), 4, 'Z')@Matrix.Rotation(R.uniform(0, 3), 4, 'X')
    if noise.noise(Vector((x*.5, s*.2, 7)))+R.uniform(-.3, .4) > .1: g.box((-r, -r*.7, -r*.5), (r, r*.7, r*.5), 0, M)
g.make('雪块', SNOW, '雪')

so = N('土和枯草'); P = so.n('NewGeometry').outputs['Position']; b1 = so.noise(P, .5, 7, .65); b2 = so.noise(P, 7, 7, .75); b3 = so.noise(P, 40, 3, .7)
c = so.mix(so.mr(b2, .35, .68), (.045, .035, .022, 1), (.17, .13, .07, 1)); c = so.mix(so.mr(b3, .4, .7, 0, .5), c, (.03, .026, .018, 1)); c = so.mix(so.mr(so.ma('ADD', so.ma('MULTIPLY', b1, .75), so.ma('MULTIPLY', b2, .25)), .40, .47), c, so.mix(so.mr(b2, .4, .7), (.46, .47, .50, 1), (.22, .21, .2, 1)))
SOIL = so.end(so.bsdf(Base_Color=c, Roughness=.9, Normal=so.bump(b2, .9, .08)))
ground('路肩土_右', -13.6, -8.9, SOIL, '路边', -.02); ground('路肩土_左', 24.4, 120, SOIL, '路边', -.02); ground('墙外土', -90, -13.6, SOIL, '路边', -.03)
grassM = plain('枯草', (.30, .22, .11), .8, bs=3)
def clump(k):
    r = random.Random(k); g = Geo()
    for i in range(46):
        a = r.uniform(0, 6.28); rr = r.uniform(0, .16); h = r.uniform(.25, .8); b = r.uniform(.05, .45)*h; d = Vector((math.cos(a), math.sin(a), 0)); p = d*rr; sd = Vector((-d.y, d.x, 0))*r.uniform(.004, .008); m = p+d*b*.35+Vector((0, 0, h*.6)); t = p+d*b+Vector((0, 0, h*r.uniform(.75, 1)))
        n = len(g.v); g.v += [tuple(p-sd), tuple(p+sd), tuple(m+sd*.8), tuple(m-sd*.8), tuple(t)]; g.f += [(n, n+1, n+2, n+3), (n+3, n+2, n+4)]; g.m += [0, 0]
    return g.make('草丛%d' % k, grassM, '路边')
def tree(k):
    r = random.Random(100+k); g = Geo()
    def br(p, d, L, rad, dep):
        q = p+d*L; mid = p+d*L*.5+Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0))*L*.05; g.tube([p, mid, q], [rad, rad*.85, rad*.68], 5 if dep > 2 else 3)
        if dep == 0: return
        for i in range(r.choice((2, 3, 3))):
            nd = (d+Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.15, .6)))*.68).normalized(); br(q if i else p+d*L*r.uniform(.6, .95), nd, L*r.uniform(.62, .82), rad*.6, dep-1)
    br(Vector((0, 0, 0)), Vector((r.uniform(-.08, .08), r.uniform(-.08, .08), 1)).normalized(), r.uniform(2.2, 3.2), .14, 5); return g.make('树%d' % k, barkM, '路边')
barkM = plain('树皮', (.085, .066, .05), .9)
def scatter(n, src, pts):
    g = Geo()
    for x, y, z, sc, a in pts:
        w = sc*1.3161/2; n0 = len(g.v); r = [(math.cos(a+t)*sc*.8774, math.sin(a+t)*sc*.8774) for t in (0, 2.0944, 4.18879)]; g.v += [(x+q[0]-300, y+q[1], z) for q in r]; g.f.append((n0, n0+1, n0+2)); g.m.append(0)
    p = g.make(n, SOIL, '路边'); p.location = (300, 0, 0); p.instance_type = 'FACES'; p.use_instance_faces_scale = True; p.show_instancer_for_render = False; p.show_instancer_for_viewport = False; src.parent = p; return p
def gpts(m, xs, k):
    r = random.Random(k); out = []
    while len(out) < m:
        s = r.uniform(-45, 640); x = r.uniform(*r.choice(xs))
        if noise.noise(Vector((x*.35, s*.12, k*.1)))+r.uniform(-.25, .5) > .05: out.append((x, -s, -.02, r.uniform(.7, 1.5), r.uniform(0, 6.28)))
    return out
for k in range(4): scatter('草_撒%d' % k, clump(k), gpts(1200, ((-13.0, -9.2), (-13, -9.2), (24.8, 31), (-9.3, -8.95)), k))
for k in range(4):
    r = random.Random(k+9); P_ = [(r.choice((r.uniform(28, 46), r.uniform(29, 60), r.uniform(-25.5, -23.8))), -r.uniform(-50, 900), -.05, r.uniform(.75, 1.35), r.uniform(0, 6.28)) for i in range(48)]; scatter('树_撒%d' % k, tree(k), P_)

ground('辅路', -23, -15.6, ASP, '房子', -.01); g = Geo(); roofs = [plain('屋顶瓦%d' % i, c, .85, bump=.6, bs=6) for i, c in enumerate(((.11, .10, .10), (.13, .085, .065), (.075, .08, .09)))]; sid = plain('外墙板', (.42, .40, .36), .7); win = plain('窗光', (.2, .15, .1), .3, 0, (1, .62, .28), 5); bulbs = [plain('彩灯%d' % i, c, .4, 0, c, 14) for i, c in enumerate(((1, .10, .05), (.08, .8, .2), (1, .55, .12), (.1, .3, 1)))]
rsn = plain('屋顶雪', (.55, .56, .6), .7); s = -48.0; k = 0
while s < 620:
    w = R.uniform(7.5, 10); d = R.uniform(8.5, 11); h = R.uniform(5.2, 6.4); rh = R.uniform(2, 3); x1 = -26.5-R.uniform(0, 2.5); x0 = x1-d; y0, y1 = -(s+w), -s; o = .35; ri = k % 3
    g.box((x0, y0, 0), (x1, y1, h), 3); ym = (y0+y1)/2; A = [(x0-o, y0-o, h-.1), (x1+o, y0-o, h-.1), (x1+o, ym, h+rh), (x0-o, ym, h+rh)]; B = [(x1+o, y1+o, h-.1), (x0-o, y1+o, h-.1), (x0-o, ym, h+rh), (x1+o, ym, h+rh)]; g.quad(A, ri); g.quad(B, ri); g.quad([(x1, y0, h), (x1, y1, h), (x1, ym, h+rh-.1)], 3)
    up = Vector((0, 0, .04)); f = lambda q, u, v: Vector(q[0]).lerp(Vector(q[1]), u).lerp(Vector(q[3]).lerp(Vector(q[2]), u), v)+up
    for q in (A, B): u = R.uniform(0, .4); g.quad([f(q, u, .05), f(q, u+.5, .02), f(q, u+.55, .55), f(q, u+.1, .7)], 9)
    g.box((x0+2, ym-.9, h), (x0+2.7, ym-.3, h+rh+1), 3); g.box((x1, ym-2.2, 1), (x1+.03, ym-1, 2.4), 4);
    if R.random() < .6: g.box((x1, ym+.8, 3.6), (x1+.03, ym+1.9, 5), 4)
    if R.random() < .5:
        for j in range(26): t = j/25; p = Vector((x1+o+.02, y0-o+(w+2*o)*t, h-.1+rh*(1-abs(2*t-1)))); g.box(tuple(p-Vector((.05,)*3)), tuple(p+Vector((.05,)*3)), 5+j % 4)
    s += w+R.uniform(2.5, 6); k += 1
g.make('人家', roofs+[sid, win]+bulbs+[rsn], '房子')

pole = plain('灯杆_镀锌', (.33, .33, .33), .45, .8); NA = (1.0, .47, .145); lens = plain('钠灯罩', (.8, .5, .2), .3, 0, NA, 55)
def cobra(n, arms):
    g = Geo(); g.tube([(0, 0, 0), (0, 0, .5), (0, 0, 10.4)], [.16, .12, .08], 10)
    for a in arms:
        g.tube([(0, 0, 10.2), (a*.9, 0, 10.95), (a*2.3, 0, 11.2)], .04, 8); g.box((min(a*2.2, a*3.0), -.16, 11.1), (max(a*2.2, a*3.0), .16, 11.3), 0); g.box((min(a*2.35, a*2.9), -.12, 11.04), (max(a*2.35, a*2.9), .12, 11.1), 1)
    m = g.make(n, [pole, lens], '灯'); return m
dbl, rgt, lft = cobra('灯杆_双', (-1, 1)), cobra('灯杆_右', (1,)), cobra('灯杆_左', (-1,))
def put(src, x, s, name): o = D.objects.new(name, src.data); o.location = (x, -s, 0); C['灯'].objects.link(o); return o
spot = D.lights.new('钠灯光', 'SPOT'); spot.energy = 4700; spot.color = NA; spot.spot_size = math.radians(100); spot.spot_blend = 1.0; spot.shadow_soft_size = .22
spot3 = spot.copy(); spot3.energy = 1600; spot2 = spot.copy(); spot2.name = '钠灯光_串'; spot2.energy = 4600; spot2.spot_size = math.radians(120)
def lamp(x, s, L): o = D.objects.new('钠灯', L); o.location = (x, -s, 11.0); C['灯'].objects.link(o)
for s in [-60, -28, 4, 38, 72, 106, 136, 166, 196]: put(dbl, 7.9, s, '灯杆'); lamp(5.2, s, spot); lamp(10.6, s, spot)
ss = list(range(228, 1500, 34))
for i, s in enumerate(ss):
    put(dbl, 7.9, s, '灯杆串'); put(rgt, -9.6, s+15, '灯杆串')
    if s < 500: lamp(5.2, s, spot2); lamp(-6.9, s+15, spot2)
    if s < 460: lamp(10.6, s, spot)
for q in (dbl, rgt, lft): D.objects.remove(q)
yard = D.lights.new('墙头院灯', 'SPOT'); yard.energy = 420; yard.color = (1, .78, .52); yard.spot_size = math.radians(130); yard.spot_blend = 1; yard.shadow_soft_size = .1
for s in (-22, 21, 58, 101, 148, 171, 214, 252):
    o = D.objects.new('墙头院灯', yard); o.location = (-12.7, -s, 5.6); o.rotation_euler = (0, math.radians(-24), 0); C['灯'].objects.link(o)
for s in range(-30, 600, 48): lamp(-19.5, s, spot3)
for l in (spot, spot2): l.cycles.is_caustics_light = False if hasattr(l.cycles, 'is_caustics_light') else False

GS = 332.0; green = plain('路牌绿', (.006, .135, .062), .34); refw = plain('路牌白', (.66, .66, .60), .36); blue = plain('路牌蓝', (.012, .05, .26), .36); redm = plain('路牌红', (.42, .02, .02), .36); g = Geo()
for x in (-10.4, 7.9): g.box((x-.2, -GS-.2, 0), (x+.2, -GS+.2, 9.6))
for y in (-.45, .45):
    for z in (8.9, 9.8): g.tube([(-10.4, -GS+y, z), (7.9, -GS+y, z)], .06, 8)
for i in range(18): x = -10.4+i*1.0166; g.tube([(x, -GS+.45, 8.9), (x+1.0166, -GS+.45, 9.8)], .03, 6); g.tube([(x, -GS-.45, 9.8), (x+1.0166, -GS+.45, 9.8)], .025, 6)
g.make('门架', galv, '路牌')
fp = os.path.join(HERE, '..', 'fonts', 'NotoSansSC-Bold.otf'); FT = D.fonts.load(os.path.abspath(fp)); FT.pack()
def rrect(w, h, r, k=6): return [(sx*(w/2-r)+r*math.cos(a), sy*(h/2-r)+r*math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in [math.pi/2*(a0+i/k) for i in range(k+1)]]
sign = D.objects.new('路牌_ROOT', None); C['路牌'].objects.link(sign); sign.location = (-3.2, -GS+.62, 7.75); sign.rotation_euler = (math.pi/2, 0, math.pi)
SW, SH = 10.4, 4.7
def plate(n, w, h, r, z, mat, loc=(0, 0)):
    p = rrect(w, h, r); o = obj(n, [(x+loc[0], y+loc[1], z) for x, y in p]+[(x+loc[0], y+loc[1], z-.03) for x, y in p], [tuple(range(len(p)))]+[(i, i+len(p), (i+1) % len(p)+len(p), (i+1) % len(p)) for i in range(len(p))], mat, '路牌'); o.parent = sign; return o
plate('牌白边', SW, SH, .35, 0, refw); plate('牌绿底', SW-.16, SH-.16, .29, .012, green)
def word(t, x, y, h, mat, z=.03, al='CENTER', sp=1.0):
    cu = D.curves.new('牌_'+t, 'FONT'); cu.body = t; cu.font = FT; cu.size = h/.733; cu.align_x = al; cu.align_y = 'CENTER'; cu.extrude = .004; cu.space_character = sp; cu.materials.append(mat); o = D.objects.new('牌_'+t, cu); C['路牌'].objects.link(o); o.parent = sign; o.location = (x, y, z); return o
word('Goethals Bridge', 0, .02, .92, refw); word('New Jersey', 0, -1.38, .92, refw); word('WEST', .75, 1.48, .62, refw, sp=1.08)
sh = [(0, .62), (.28, .5), (.52, .6), (.62, .1), (.5, -.35), (0, -.72), (-.5, -.35), (-.62, .1), (-.52, .6), (-.28, .5)]
for sc, mt, z in ((1.0, refw, .02), (.92, blue, .03)): o = obj('州际盾', [(x*sc-1.5, y*sc+1.5, z) for x, y in sh], [tuple(range(len(sh)))], mt, '路牌'); o.parent = sign
o = obj('州际盾红', [(-.5-1.5, .33+1.5, .034), (.5-1.5, .33+1.5, .034), (.48-1.5, .52+1.5, .034), (.27-1.5, .44+1.5, .034), (0-1.5, .56+1.5, .034), (-.27-1.5, .44+1.5, .034), (-.48-1.5, .52+1.5, .034)], [tuple(range(7))], redm, '路牌'); o.parent = sign; word('278', -1.5, 1.42, .40, refw, .04)
for m_ in (green, refw, blue, redm):
    nt = m_.node_tree; L_ = nt.links; P_ = nt.nodes['Principled BSDF'] if 'Principled BSDF' in nt.nodes else [q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'][0]
    ge = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.2, 1, .22); L_.new(ge.outputs['Position'], mp.inputs[0]); a1 = nt.nodes.new('ShaderNodeTexNoise'); a1.inputs['Scale'].default_value = 1.4; a1.inputs['Detail'].default_value = 8; a1.inputs['Roughness'].default_value = .72; L_.new(mp.outputs[0], a1.inputs[0])
    a2 = nt.nodes.new('ShaderNodeTexNoise'); a2.inputs['Scale'].default_value = 4; a2.inputs['Detail'].default_value = 8; a2.inputs['Roughness'].default_value = .75; L_.new(ge.outputs['Position'], a2.inputs[0])
    def rng(v, a, b, c, d): q = nt.nodes.new('ShaderNodeMapRange'); L_.new(v, q.inputs[0]); [setattr(q.inputs[i+1], 'default_value', z) for i, z in enumerate((a, b, c, d))]; return q.outputs[0]
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L_.new(rng(a1.outputs[0], .36, .66, 1, .22), mu.inputs[0]); L_.new(rng(a2.outputs[0], .60, .66, 1, .25), mu.inputs[1]); st_ = nt.nodes.new('ShaderNodeMath'); st_.operation = 'MULTIPLY'; st_.inputs[1].default_value = P_.inputs['Emission Strength'].default_value; L_.new(mu.outputs[0], st_.inputs[0]); L_.new(st_.outputs[0], P_.inputs['Emission Strength'])
    src = P_.inputs['Base Color'].links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L_.new(mu.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (.085, .048, .026, 1); L_.new(src, mx.inputs[7]); L_.new(mx.outputs[2], P_.inputs['Base Color'])
g = Geo()
for i in range(150):
    x = -SW/2+.1+(SW-.2)*i/149; h_ = .03+.09*max(0, noise.noise(Vector((x*.9, 3, 1)))+.45)+.02*noise.noise(Vector((x*6, 1, 1)))
    if h_ > .035: g.box((x-.045, SH/2-.01-max(0, noise.noise(Vector((x*1.7, 8, 2)))-.1)*.35, -.05), (x+.045, SH/2+h_, .05))
o = g.make('牌上积雪', SNOW, '路牌'); o.parent = sign
for x in (-4.4, 0.0, 4.4):
    l = D.lights.new('牌灯', 'AREA'); l.energy = 150; l.size = .5; l.color = (.85, .95, 1); o = D.objects.new('牌灯', l); C['路牌'].objects.link(o); o.parent = sign; o.location = (x*.8, -SH/2-.35, 1.7); o.rotation_euler = (Vector((x*.8, .5, 0))-o.location).to_track_quat('-Z', 'Y').to_euler()

twr = plain('桥塔混凝土', (.5, .5, .5), .7, 0, (.75, .85, 1), .33); cab = plain('拉索', (.5, .5, .5), .5, .3, (.8, .88, 1), .30); redl = plain('航空灯', (1, .05, .02), .4, 0, (1, .04, .01), 60); far = plain('远灯', (1, .7, .4), .4, 0, (1, .62, .3), 22); cold = plain('远灯冷', (.7, .85, 1), .4, 0, (.7, .87, 1), 18); g = Geo()
for ts in (1060, 1330):
    for sd in (-1, 1):
        a, b = Vector((8+sd*17, -ts, 0)), Vector((8+sd*27, -ts, 82)); g.tube([a, b], [2.6, 1.7], 8, 0); g.box(tuple(b-Vector((.6, .6, 0))), tuple(b+Vector((.6, .6, 1.4))), 2)
        for j in range(1, 17):
            for q in (-1, 1): g.tube([a.lerp(b, .46+.033*j), (8+sd*16, -ts+q*j*7.8, 9)], .10, 4, 1)
g.make('戈索尔斯桥', [twr, cab, redl], '远景'); g = Geo()
for i in range(420):
    x = R.uniform(-700, 760); s = R.uniform(900, 1480); h = R.choice((R.uniform(3, 14), R.uniform(3, 14), R.uniform(14, 40))); r = R.uniform(.25, .7)
    if abs(x-8) > 40: g.box((x-r, -s-r, h-r), (x+r, -s+r, h+r), R.choice((0, 0, 0, 1)))
g.make('天边灯', [far, cold], '远景')
W = D.worlds.new('夜'); S.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[0])
e = mr.color_ramp.elements; e[0].position = 0; e[0].color = (.030, .015, .007, 1); e[1].position = .45; e[1].color = (.0055, .0100, .0165, 1); q = e.new(.10); q.color = (.006, .0036, .0022, 1); bg.inputs[1].default_value = 1.0

with D.libraries.load(os.path.join(HERE, 's09_bridge.blend'), link=False) as (a, b): b.objects = [n for n in a.objects if n.split('_')[0] in ('前车1', '前车2', '后车1')]
for o in b.objects:
    C['车流'].objects.link(o); o.animation_data_clear()
for o in [o for o in b.objects if o.type == 'EMPTY']: o.location = (0, 200, 0); o.rotation_euler = (0, 0, 0)
for o in [o for o in b.objects if o.name.endswith('_车身')]:
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .28; me = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.name = o.name

_b = [o for o in b.objects if o.name.endswith('_车身')]; g = Geo(); s = -40.0
while s < 420:
    if R.random() < .72:
        q = R.choice(_b[:2]); o = D.objects.new('过夜车', q.data); C['房子'].objects.link(o); o.matrix_world = Matrix.Translation((-16.9+R.uniform(-.12, .12), -s, 0))@Matrix.Rotation(R.choice((0, math.pi))+R.uniform(-.02, .02), 4, 'Z')@q.matrix_local
    s += R.uniform(6.2, 8)
g = Geo(); g.sweep([(-15.6, 0), (-15.6, .13), (-13.7, .13)], [-s for s in range(S0, 640, 6)]); g.sweep([(-26, .13), (-23.2, .13), (-23.2, 0)], [-s for s in range(S0, 640, 6)])
for s in range(-60, 620, 14): g.box((-26.4, -s-1.6, .12), (-23.0, -s+1.6, .14))
g.make('人行道', CONC, '房子')
for im in D.images:
    if im.size[0] > 512 and im.name.split('_')[0] not in ('asphalt', 'snow'): im.scale(512, 512); im.pack()
for _ in range(4): D.orphans_purge(do_recursive=True)
S.cycles.use_light_tree = True
out = os.path.join(HERE, 's09_road.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=False)
print('SAVED', os.path.getsize(out)/1e6, 'MB', sum(len(m.vertices) for m in D.meshes))
