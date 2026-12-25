"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
D = bpy.data; S = lambda: bpy.context.scene
P_ = 'night_air_'; TAG = '_LOOKED'

def _coll():
    c = D.collections.get('NIGHT_AIR')
    if not c: c = D.collections.new('NIGHT_AIR'); S().collection.children.link(c)
    return c
def _obj(name, data, parent=None, M=None, seen='cam'):
    o = D.objects.new(name, data); _coll().objects.link(o)
    if parent: o.parent = parent
    if M is not None: o.matrix_basis = M
    if seen == 'cam':
        for a in ('visible_diffuse', 'visible_glossy', 'visible_volume_scatter', 'visible_shadow'): setattr(o, a, False)
    return o
def _mesh(name, V, F, mats=(), mi=None, smooth=False):
    m = D.meshes.new(name); m.from_pydata([tuple(v) for v in V], [], F)
    for x in mats: m.materials.append(x)
    if mi is not None: m.polygons.foreach_set('material_index', np.asarray(mi, 'i'))
    if smooth: m.shade_smooth()
    m.update(); return m
def _drv(owner, path, expr, i=-1, /, **props):
    d = (owner.driver_add(path, i) if i >= 0 else owner.driver_add(path)).driver
    for k, (ob, p) in props.items():
        v = d.variables.new(); v.name = k; v.type = 'SINGLE_PROP'; v.targets[0].id = ob; v.targets[0].data_path = p
    d.expression = expr
def _find(x): return D.objects.get(x) if isinstance(x, str) else x

class G:
    """render script"""
    def __init__(s, nt, clear=True):
        s.t = nt; s.n = nt.nodes
        if clear: s.n.clear()
    def new(s, t, **kw):
        x = s.n.new(t)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None: sock.default_value = v
    def m(s, op, a, b=None, c=None, clamp=False):
        x = s.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.put(x.inputs[i], v)
        return x.outputs[0]
    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def sum(s, *a):
        r = a[0]
        for x in a[1:]: r = s.add(r, x)
        return r
    def ss(s, x, a, b, c=0., d=1., kind='SMOOTHSTEP'):
        r = s.new('ShaderNodeMapRange', interpolation_type=kind)
        for i, v in enumerate((x, a, b, c, d)): s.put(r.inputs[i], v)
        return r.outputs[0]
    def v(s, op, a, b=None, c=None, sc=None):
        x = s.new('ShaderNodeVectorMath', operation=op); s.put(x.inputs[0], a); s.put(x.inputs[1], b)
        if c is not None: s.put(x.inputs[2], c)
        if sc is not None: s.put(x.inputs['Scale'], sc)
        return x.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'Vector']
    def sep(s, a): x = s.new('ShaderNodeSeparateXYZ'); s.put(x.inputs[0], a); return x.outputs
    def xyz(s, a, b, c):
        x = s.new('ShaderNodeCombineXYZ')
        for i, q in enumerate((a, b, c)): s.put(x.inputs[i], q)
        return x.outputs[0]
    def noise(s, p, sc, det=3., rough=.55, w=None):
        x = s.new('ShaderNodeTexNoise')
        if w is not None: x.noise_dimensions = '4D'; s.put(x.inputs['W'], w)
        s.put(x.inputs['Vector'], p); x.inputs['Scale'].default_value = sc; x.inputs['Detail'].default_value = det; x.inputs['Roughness'].default_value = rough; return x.outputs[0]
    def val(s, name, v, expr=None, /, **props):
        x = s.new('ShaderNodeValue'); x.name = x.label = name; x.outputs[0].default_value = v
        if expr: _drv(x.outputs[0], 'default_value', expr, **props)
        return x.outputs[0]
    def out(s, surf=None, vol=None):
        o = s.new('ShaderNodeOutputMaterial'); s.put(o.inputs['Surface'], surf) if surf else None; s.put(o.inputs['Volume'], vol) if vol else None
    def emit(s, col, k): e = s.new('ShaderNodeEmission'); s.put(e.inputs[0], (*col, 1) if isinstance(col, tuple) else col); s.put(e.inputs[1], k); return e.outputs[0]
    def addsh(s, a, b): x = s.new('ShaderNodeAddShader'); s.put(x.inputs[0], a); s.put(x.inputs[1], b); return x.outputs[0]
    def mixsh(s, f, a, b): x = s.new('ShaderNodeMixShader'); s.put(x.inputs[0], f); s.put(x.inputs[1], a); s.put(x.inputs[2], b); return x.outputs[0]
def _mat(name):
    m = D.materials.new(P_+name+TAG); m.use_nodes = True; return m, G(m.node_tree)
def kelvin(T):
    """render script"""
    l = np.arange(380, 781, 5.); B = l**-5/(np.exp(1.4388e7/(l*T))-1); g = lambda m, a, b: np.exp(-.5*((l-m)/np.where(l < m, a, b))**2)
    X = 1.056*g(599.8, 37.9, 31.)+.362*g(442., 16., 26.7)-.065*g(501.1, 20.4, 26.2); Y = .821*g(568.8, 46.9, 40.5)+.286*g(530.9, 16.3, 31.1); Z = 1.217*g(437., 11.8, 36.)+.681*g(459., 26., 13.8)
    x, y, z = (B*X).sum(), (B*Y).sum(), (B*Z).sum(); c = np.array([3.2406*x-1.5372*y-.4986*z, -.9689*x+1.8758*y+.0415*z, .0557*x-.204*y+1.057*z]); c = np.clip(c, 0, None); return tuple(float(q) for q in c/c.max())

def _flake_meshes(mat):
    """render script"""
    c = D.collections.get(P_+'flakes')
    if c: return c
    c = D.collections.new(P_+'flakes'); r = random.Random(606)
    def star(V, F, o, R, M, n=6):
        for a in range(n):
            t = a*math.tau/n+r.uniform(-.06, .06); L = R*r.uniform(.72, 1.); d = Vector((math.cos(t), math.sin(t), 0)); q = Vector((-d.y, d.x, 0)); w = R*.10
            def f(pts): i = len(V); V.extend([o+M @ p for p in pts]); F.append(tuple(range(i, i+len(pts))))
            f([d*L*.03-q*w*.6, d*L*.62-q*w, d*L, d*L*.62+q*w, d*L*.03+q*w*.6])
            for k in (.38, .66):
                for s in (-1, 1): e = d*L*k; f([e, e+(d*.55+q*s*.85)*L*(.44-.25*k), e+d*L*.13])
    for k in range(6):
        V, F = [], []
        if k < 4:
            for i in range((13, 9, 16, 7)[k]):
                u = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .7))); u = u.normalized()*r.random()**.6*.62; star(V, F, u, r.uniform(.26, .52), Matrix.Rotation(r.uniform(0, 6.28), 3, Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()))
        elif k == 4: star(V, F, Vector(), 1., Matrix.Rotation(.2, 3, 'X'))
        else:
            import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=.72)
            for v in b.verts: v.co *= 1+.55*noise.noise(v.co*2.1+Vector((3, 1, 7)))
            V = [v.co.copy() for v in b.verts]; F = [tuple(v.index for v in f.verts) for f in b.faces]; b.free()
        R = max(v.length for v in V); me = _mesh(f'{P_}flake{k}', [v/R for v in V], F, [mat]); c.objects.link(D.objects.new(f'{P_}flake{k}', me))
    return c
def _snow_mat():
    m, g = _mat('snow')

    df = g.new('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value = (.86, .89, .93, 1); tl = g.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (.90, .92, .95, 1)
    rf = g.new('ShaderNodeBsdfRefraction'); rf.inputs['Color'].default_value = (.96, .97, 1, 1); rf.inputs['Roughness'].default_value = .48; rf.inputs['IOR'].default_value = 1.12
    g.out(g.mixsh(.34, g.mixsh(.52, df.outputs[0], tl.outputs[0]), rf.outputs[0])); return m
def _drybox():
    d = []
    if D.collections.get('办公室'): d.append(((9.45, 13.80, 1.2), (3.1, 1.9, 1.45), math.atan2(-.669, .743)))
    if D.collections.get('铁皮棚'): d.append(((-14.4, 16., 2.4), (4.6, 4.9, 2.7), 0.))
    return d
def snow(cam=None, density=180., wind=(-.7, .35), key_light=None, gust=1., eddy=1., size=1., big=1., dry=None, car='LINCOLN_ROOT', floor=0., layers='ABC', seed=0):
    """render script"""
    cam = _find(cam) or S().camera
    for n in ('飘雪', '近雪'):
        for o in [o for o in D.objects if o.name.startswith(n)]: o.hide_render = True; o.hide_viewport = True
    for o in [o for o in D.objects if o.name.startswith('NA_SNOW')]: D.objects.remove(o)
    flakes = _flake_meshes(_snow_mat()); r = random.Random(1200+seed); cd = cam.data
    ng = D.node_groups.new('NA_SNOW', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); g = G(ng); M = g.m
    def rnd(lo, hi, sd):
        x = g.new('FunctionNodeRandomValue', data_type='FLOAT'); s_ = [i for i in x.inputs if i.enabled]; s_[0].default_value = lo; s_[1].default_value = hi; x.inputs['Seed'].default_value = sd+seed*100; return next(o for o in x.outputs if o.enabled)
    def info(ob): x = g.new('GeometryNodeObjectInfo', transform_space='ORIGINAL'); x.inputs[0].default_value = ob; return x
    def rot(v, q): x = g.new('FunctionNodeRotateVector'); g.put(x.inputs[0], v); g.put(x.inputs[1], q); return x.outputs[0]
    t = g.new('GeometryNodeInputSceneTime').outputs['Seconds']; ci = info(cam); C = ci.outputs['Location']; Q = ci.outputs['Rotation']
    ax = [rot(v, Q) for v in ((1, 0, 0), (0, 1, 0), (0, 0, -1))]
    ki = g.new('GeometryNodeCameraInfo'); ki.inputs[0].default_value = cam; TH = M('DIVIDE', cd.sensor_width/2, ki.outputs['Focal Length']); asp = S().render.resolution_y/max(1, S().render.resolution_x); TV = g.mul(TH, asp)
    lens = [cd.lens]
    if cd.animation_data and cd.animation_data.action:
        for la in cd.animation_data.action.layers:
            for st in la.strips:
                for bag in st.channelbags: lens += [k.co.y for fc in bag.fcurves if fc.data_path == 'lens' for k in fc.keyframe_points]
    th = cd.sensor_width/2/max(12, min(lens)); W = Vector((*wind, 0)[:3]); ws = W.length

    tw = t
    for w, a, p in ((.9, .34, 0.), (2.3, .20, 1.7), (5.6, .10, 4.)): tw = g.add(tw, g.mul(M('SINE', g.add(g.mul(t, w), p)), a*gust/w))
    joins = g.new('GeometryNodeJoinGeometry'); col = g.new('GeometryNodeCollectionInfo'); col.inputs[0].default_value = flakes; col.inputs['Separate Children'].default_value = True; col.inputs['Reset Children'].default_value = True
    total = 0

    for li, (nm, d0, d1, share, dmin) in enumerate((('A', .10, 3., 1., .9), ('B', 2.5, 8., .42, 1.5), ('C', 7., 27., .010, 2.6))):
        if nm not in layers: continue
        sd = 40*li; dc = (d0+d1)/2; L = 2*math.sqrt(((d1-d0)/2+.2)**2+(d1*th*1.06)**2*(1+asp*asp))*1.04; n = int(min(150000, L**3*density*share)); total += n
        cen = g.v('ADD', C, g.v('SCALE', ax[2], sc=dc)); D01 = rnd(0., 1., sd+1)

        Dm = M('MINIMUM', g.sub(dmin, g.mul(M('LOGARITHM', M('MAXIMUM', D01, 1e-5), math.e), 1.05*big)), 9.5*max(1, big)); vf = g.mul(M('POWER', Dm, .16), .80); vf = g.mul(vf, rnd(.82, 1.18, sd+2))
        rest = g.xyz(rnd(0., L, sd+3), rnd(0., L, sd+4), rnd(0., L, sd+5)); mv = g.v('ADD', g.v('SCALE', tuple(W), sc=tw), g.xyz(0., 0., g.mul(g.mul(vf, t), -1.)))
        p = g.v('ADD', rest, mv); half = (L/2,)*3; p = g.v('MODULO', g.v('ADD', g.v('MODULO', g.v('ADD', g.v('SUBTRACT', p, cen), half), (L,)*3), (L,)*3), (L,)*3); loc = g.v('SUBTRACT', p, half); x0 = g.v('ADD', loc, cen)
        e = g.v('ABSOLUTE', loc); e = g.sep(e); edge = g.ss(M('MAXIMUM', M('MAXIMUM', e[0], e[1]), e[2]), L/2-.20, L/2-.03, 1., 0.)

        pos = x0
        for i, lam in enumerate((.7, 1.1, 1.8, 2.9, 4.6, 7.4)):
            rr = random.Random(77+i); k = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, .8))).normalized(); a = k.cross(Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1)))).normalized(); kk = math.tau/lam
            amp = eddy*(.10+.26*ws)*(lam/7.4)**.333/(kk*1.1+.6); pos = g.v('ADD', pos, g.v('SCALE', tuple(a), sc=g.mul(M('SINE', g.sum(g.v('DOT_PRODUCT', x0, tuple(k*kk)), g.mul(t, rr.uniform(.4, 1.1)), rr.uniform(0, 6.28))), amp)))
        fw = rnd(6., 15., sd+6); fp = rnd(0., 6.283, sd+7); fa = rnd(.002, .011, sd+8); a_ = g.add(g.mul(t, fw), fp); pos = g.v('ADD', pos, g.xyz(g.mul(M('SINE', a_), fa), g.mul(M('COSINE', a_), fa), 0.))
        pt = g.new('GeometryNodePoints'); pt.inputs['Count'].default_value = n; g.put(pt.inputs['Position'], pos); sid = g.new('GeometryNodeSetID'); g.put(sid.inputs['Geometry'], pt.outputs[0]); g.put(sid.inputs['ID'], g.new('GeometryNodeInputIndex').outputs[0])

        ps = g.new('GeometryNodeInputPosition').outputs[0]; rel = g.v('SUBTRACT', ps, C); dep = g.v('DOT_PRODUCT', rel, ax[2]); LT = lambda a, b: M('LESS_THAN', a, b); ab = lambda a: M('ABSOLUTE', a); OR = lambda *q: q[0] if len(q) == 1 else M('MAXIMUM', q[0], OR(*q[1:])); AND = lambda *q: q[0] if len(q) == 1 else g.mul(q[0], AND(*q[1:]))
        bad = [LT(dep, d0*.8), LT(d1*1.02, dep), LT(g.add(g.mul(M('MAXIMUM', dep, 0.), g.mul(TH, 1.05)), .12), ab(g.v('DOT_PRODUCT', rel, ax[0]))), LT(g.add(g.mul(M('MAXIMUM', dep, 0.), g.mul(TV, 1.05)), .12), ab(g.v('DOT_PRODUCT', rel, ax[1]))), LT(g.sep(ps)[2], floor)]
        for c, h, a in (_drybox() if dry is None else dry):
            q = g.sep(g.v('SUBTRACT', ps, tuple(c))); ca, sa = math.cos(a), math.sin(a); u = g.add(g.mul(q[0], ca), g.mul(q[1], sa)); v = g.sub(g.mul(q[1], ca), g.mul(q[0], sa)); bad.append(AND(LT(ab(u), h[0]), LT(ab(v), h[1]), LT(ab(q[2]), h[2])))
        co = _find(car) if car else None
        if co:
            i_ = info(co); inv = g.new('FunctionNodeInvertRotation'); g.put(inv.inputs[0], i_.outputs['Rotation']); q = g.sep(rot(g.v('SUBTRACT', ps, i_.outputs['Location']), inv.outputs[0])); y = q[1]
            top = M('MAXIMUM', 1.02, M('MINIMUM', M('MINIMUM', g.add(1.09, g.mul(g.add(y, 1.02), .62)), 1.52), g.sub(1.50, g.mul(g.sub(y, 1.0), .58)))); bad.append(AND(LT(ab(q[0]), .97), LT(ab(y), 2.76), LT(q[2], top)))
        de = g.new('GeometryNodeDeleteGeometry'); g.put(de.inputs['Geometry'], sid.outputs[0]); cmp = g.new('FunctionNodeCompare', data_type='FLOAT', operation='GREATER_THAN'); g.put(cmp.inputs[0], OR(*bad)); cmp.inputs[1].default_value = .5; g.put(de.inputs['Selection'], cmp.outputs[0])
        fade = g.mul(g.ss(dep, d0, d0*1.18+.06), g.ss(dep, d1*.86, d1, 1., 0.)); s_ = g.mul(g.mul(Dm, .0005*size), g.mul(fade, edge)); sc = g.xyz(s_, g.mul(s_, rnd(.72, 1.1, sd+9)), g.mul(s_, rnd(.5, .9, sd+10)))
        ro = g.xyz(*[g.add(g.mul(t, rnd(-2.6, 2.6, sd+11+i)), rnd(0., 6.283, sd+14+i)) for i in range(3)]); er = g.new('FunctionNodeEulerToRotation'); g.put(er.inputs[0], ro)
        ins = g.new('GeometryNodeInstanceOnPoints'); g.put(ins.inputs['Points'], de.outputs[0]); g.put(ins.inputs['Instance'], col.outputs[0]); ins.inputs['Pick Instance'].default_value = True

        pk = M('FLOOR', rnd(0., 5.999, sd+17)); pk = g.add(g.mul(LT(Dm, 2.4), pk), g.mul(LT(2.3999, Dm), M('FLOOR', rnd(0., 3.999, sd+18)))); g.put(ins.inputs['Instance Index'], pk); g.put(ins.inputs['Rotation'], er.outputs[0]); g.put(ins.inputs['Scale'], sc); g.put(joins.inputs[0], ins.outputs[0])
    go = g.new('NodeGroupOutput'); g.put(go.inputs[0], joins.outputs[0])
    o = _obj('NA_SNOW', D.meshes.new('NA_SNOW')); o.visible_glossy = False; o.modifiers.new('snow', 'NODES').node_group = ng
    s = S(); s.render.use_motion_blur = True
    if key_light:
        K = [_find(k) for k in (key_light if isinstance(key_light, (list, tuple)) else [key_light])]; xc = D.collections.new('NA_SNOW_skip'); xc.objects.link(o); xc.collection_objects[0].light_linking.link_state = 'EXCLUDE'
        for l in [l for l in s.objects if l.type == 'LIGHT' and l not in K and not l.name.startswith('NA_')]:
            if l.light_linking.receiver_collection is None: l.light_linking.receiver_collection = xc
    print('NA snow', total, '点'); return o

U0, U1, V0, V1 = -1.7, 1.7, -.75, .35
def _beam_image(kind):
    n = P_+'beam_'+kind; im = D.images.get(n)
    if im: return im
    w, h = 1280, 1100; u, v = np.meshgrid((np.arange(w)+.5)/w*(U1-U0)+U0, (np.arange(h)+.5)/h*(V1-V0)+V0); az = np.degrees(np.arctan(u)); el = np.degrees(np.arctan(v/np.sqrt(1+u*u))); E = lambda x, s: np.exp(-(x/s)**2)
    rs = np.random.RandomState(4); wob = sum(a*np.sin(az*f+p) for a, f, p in ((.05, .9, 1.), (.04, 2.1, 3.), (.03, 4.7, .4)))
    if kind == 'low':
        cut = -1.0+.55/(1+np.exp(-(az-.4)/.35)); dn = np.clip(cut-el, 0, None); top = 1/(1+np.exp(-(cut-el)/.085))
        wd = 10.5+7.*np.exp(-dn/3.5)
        I = 1.0*E(az-1.6, 4.6)*E(dn-.6, 1.5)+.42*E(az, wd)*np.exp(-dn/3.3)+.030*E(az, 12.5)*np.exp(-dn/10.)+.065*E(az, 29.)*np.exp(-dn/3.6)+.0035*E(az, 42.)*np.exp(-dn/16.)
        I *= (1+wob)*(1-.10*E(dn-5.2, 1.0)); I = I*top+.0042*E(az, 26.)*E(el, 9.)+.0006*E(az, 45.)
        fr = np.exp(-((el-cut)/.16)**2)*I; c = np.stack([I, I+.05*fr, I+.32*fr], -1)
    else:
        I = .80*E(az, 2.7)*E(el+.15, 1.6)+.24*E(az, 7.5)*E(el+.6, 3.2)+.030*E(az, 17.)*E(el+2, 6.)+.0025*E(az, 40.)*E(el+4, 16.); I *= 1+1.2*wob*np.clip(np.abs(az)/6, 0, 1); c = np.repeat(np.clip(I, 0, None)[..., None], 3, 2)
    edge = np.clip(np.minimum(np.minimum(u-U0, U1-u)/.25, np.minimum(v-V0, V1-v)/.05), 0, 1); c = c*edge[..., None]; px = np.ones((h, w, 4), 'f'); px[..., :3] = c
    im = D.images.new(n, w, h, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im
def _beam(g, kind, d):
    """render script"""
    q = g.sep(d); iz = g.m('DIVIDE', -1., q[2]); u = g.mul(q[0], iz); v = g.mul(q[1], iz); t = g.new('ShaderNodeTexImage'); t.image = _beam_image(kind); t.extension = 'CLIP'
    g.put(t.inputs[0], g.xyz(g.ss(u, U0, U1, 0., 1., 'LINEAR'), g.ss(v, V0, V1, 0., 1., 'LINEAR'), 0.)); return t.outputs[0]
AX = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
LOWX, HIGHX, LZ = .682, .545, .722; YL, YH, YOUT = -2.500, -2.508, -2.685
def _lathe(prof, K=48):
    V = [(r*math.cos(j*math.tau/K), r*math.sin(j*math.tau/K), z) for r, z in prof for j in range(K)]; return V, [(i*K+j, i*K+(j+1) % K, (i+1)*K+(j+1) % K, (i+1)*K+j) for i in range(len(prof)-1) for j in range(K)]
def _ellipsoid(name, rad, mat, K=48, R=24):
    prof = [(math.sin(math.pi*(i+.002)/(R+.004)), math.cos(math.pi*(i+.002)/(R+.004))) for i in range(R+1)]; V, F = _lathe(prof, K); n = len(V); V = [(x*rad[0], y*rad[1], z*rad[2]) for x, y, z in V]; F += [tuple(range(K-1, -1, -1)), tuple(range(n-K, n))]; F = [f[::-1] for f in F]; return _mesh(name, V, F, [mat], smooth=True)
def headlights(beam='low', frame=None, gain=1., temp=3700, air=.012, aim=0., dirt=1., reach=9.5, body='LINCOLN_BODY'):
    """render script"""
    h = D.objects.get('NA_HEAD'); lo, hi = {'off': (0., 0.), 'low': (1., 0.), 'high': (1., 1.)}[beam]
    if h:
        for k, v in (('low', lo), ('high', hi)):
            if frame is None: h[k] = v; continue
            if not h.animation_data: h.keyframe_insert(f'["{k}"]', frame=1)
            now = 0.
            for la in (h.animation_data.action.layers if h.animation_data and h.animation_data.action else []):
                for st in la.strips:
                    for bag in st.channelbags:
                        fc = next((c for c in bag.fcurves if c.data_path == f'["{k}"]'), None); now = fc.evaluate(frame-1) if fc else h[k]
            for df, x in (((0, 0.), (1, .30), (2, .72), (4, 1.)) if v > now else ((0, 0.), (2, .55), (4, .85), (8, 1.))): h[k] = now+(v-now)*x; h.keyframe_insert(f'["{k}"]', frame=frame+df)
            if h.animation_data and h.animation_data.action:
                for la in h.animation_data.action.layers:
                    for st in la.strips:
                        for bag in st.channelbags:
                            for fc in bag.fcurves:
                                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        return h
    B = _find(body); h = _obj('NA_HEAD', None, B); h['low'], h['high'], h['gain'] = lo, hi, float(gain)
    for o in list(D.objects):
        if o.name.startswith('L_LIGHT_近光'): o.data.animation_data_clear(); o.data.energy = 0; o.hide_render = True
        if o.name.startswith(('L_近光透镜', 'L_大灯泡', 'L_大灯碗')): o.hide_render = True
        if o.name.startswith(('光柱_大灯', '光晕_大灯')): o.hide_render = True
    c0 = kelvin(temp); pr = lambda k: dict(v=(h, f'["{k}"]'), g=(h, '["gain"]'))

    def face(name, kind, base, metal, rough, peak):
        m, g = _mat(name); b = g.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = 1.52
        vt = g.new('ShaderNodeVectorTransform', vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT'); g.put(vt.inputs[0], g.new('ShaderNodeNewGeometry').outputs['Incoming']); q = g.sep(vt.outputs[0]); I = g.sep(_beam(g, kind, vt.outputs[0]))[0]
        r = g.v('LENGTH', g.v('MULTIPLY', g.new('ShaderNodeTexCoord').outputs['Object'], (1, 1, 0))); amp = g.val('AMP', 1., 'v**1.6', v=(h, f'["{kind}"]'))
        k = g.mul(g.m('POWER', g.add(I, .00004), .36), peak); front = g.ss(q[2], 0., -.12, 0., 1.)
        if kind == 'low': k = g.mul(k, g.ss(r, .0325, .024, .30, 1.))
        else: a = g.m('ARCTAN2', *g.sep(g.new('ShaderNodeTexCoord').outputs['Object'])[:2]); k = g.mul(k, g.mul(g.ss(g.m('SINE', g.mul(a, 9.)), -.6, .8, .45, 1.), g.ss(r, .050, .012, .35, 1.)))
        g.put(b.inputs['Emission Color'], (c0[0], c0[1]*1.04, c0[2]*1.1, 1)); g.put(b.inputs['Emission Strength'], g.mul(g.mul(k, front), amp)); g.out(b.outputs[0]); return m
    lens = face('projector', 'low', (.012, .013, .015), 0., .03, 85.); bowl = face('bowl', 'high', (.80, .80, .79), 1., .07, 85.)
    chrome, g = _mat('chrome'); b = g.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (.62, .61, .58, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = .16; g.out(b.outputs[0])
    blk, g = _mat('housing'); b = g.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (.015, .015, .016, 1); b.inputs['Roughness'].default_value = .5; g.out(b.outputs[0])
    fil, g = _mat('filament'); b = g.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (.05, .05, .05, 1); g.put(b.inputs['Emission Color'], (*kelvin(temp-200), 1)); g.put(b.inputs['Emission Strength'], g.val('AMP', 0., '260*v**1.6', v=(h, '["high"]'))); g.out(b.outputs[0])
    tube, g = _mat('tube_glass'); f = g.new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.5; gl = g.new('ShaderNodeBsdfAnisotropic'); gl.inputs['Roughness'].default_value = .02; g.out(g.mixsh(f.outputs[0], g.new('ShaderNodeBsdfTransparent').outputs[0], gl.outputs[0]))
    T = lambda x, y, z=LZ: Matrix.Translation((x, y, z)) @ AX; keep = []
    for s, sn in ((1, 'L'), (-1, 'R')):
        V, F = _lathe([(.0004, -.0165), (.008, -.0158), (.016, -.0132), (.023, -.0088), (.029, -.003), (.032, .001)]); o = _obj('NA_projector_'+sn, _mesh('NA_projector', V, [f[::-1] for f in F], [lens], smooth=True), h, T(s*LOWX, YL)); o.visible_glossy = False
        V, F = _lathe([(.0322, .002), (.0325, -.004), (.0345, -.0062), (.037, -.004), (.0375, .004), (.036, .052)]); _obj('NA_ring_'+sn, _mesh('NA_ring', V, [f[::-1] for f in F], [chrome], smooth=True), h, T(s*LOWX, YL), None)
        V, F = _lathe([(.050*(.1+.9*i/9), .036-(.050*(.1+.9*i/9))**2/(4*.0165)) for i in range(10)]+[(.052, -.003), (.0535, .002), (.053, .04)]); o = _obj('NA_bowl_'+sn, _mesh('NA_bowl', V, [f[::-1] for f in F], [bowl], smooth=True), h, T(s*HIGHX, YH)); o.visible_glossy = False
        V, F = _lathe([(.0055, .036), (.0055, .004), (.0042, .0005), (.0006, -.0015)], 20); _obj('NA_tube_'+sn, _mesh('NA_tube', V, [f[::-1] for f in F], [tube], smooth=True), h, T(s*HIGHX, YH))
        V, F = [], []
        N = 150
        for i in range(N+1):
            a = i/N*math.tau*11; c = Vector((.0009*math.cos(a), .0009*math.sin(a), .021-.005*i/N)); u = Vector((math.cos(a), math.sin(a), 0)); w = Vector((0, 0, 1)); V += [c+u*.00016, c+w*.00016, c-u*.00016, c-w*.00016]
            if i: j = 4*i; F += [(j-4+k, j-4+(k+1) % 4, j+(k+1) % 4, j+k) for k in range(4)]
        _obj('NA_filament_'+sn, _mesh('NA_filament', V, F, [fil]), h, T(s*HIGHX, YH))
        for kind, x, W, toe in (('low', LOWX, 3800., 1.6), ('high', HIGHX, 6900., .3)):
            d = D.lights.new(f'NA_{kind}_{sn}', 'SPOT'); d.spot_size = math.radians(130); d.spot_blend = .25; d.shadow_soft_size = .012; d.use_nodes = True
            if hasattr(d, 'use_soft_falloff'): d.use_soft_falloff = True
            q = G(d.node_tree); e = q.new('ShaderNodeEmission'); q.put(e.inputs[0], _beam(q, kind, q.new('ShaderNodeTexCoord').outputs['Normal'])); e.inputs[1].default_value = 1.; q.put(q.new('ShaderNodeOutputLight').inputs[0], e.outputs[0])
            l = _obj(d.name, d, h, Matrix.Translation((s*x, YOUT, LZ)) @ Matrix.Rotation(math.radians(s*toe), 4, 'Z') @ AX @ Matrix.Rotation(math.radians(aim), 4, 'X'), None); l.visible_camera = False
            _drv(d, 'energy', f'{W}*g*v**1.6', **pr(kind)); d.color = c0
            for i, e_ in ((1, .7), (2, 1.6)): _drv(d, 'color', f'{c0[i]:.4f}*max(0,v)**{e_}', i, v=(h, f'["{kind}"]'))

        cv = D.objects.get('L_大灯罩_'+sn)
        if cv and dirt:
            m, g = _mat('glass_dirt_'+sn); P = g.new('ShaderNodeTexCoord').outputs['Object']; z = g.sep(P)[2]; n1 = g.noise(P, 210., 3., .7); n2 = g.noise(P, 26., 4., .65); n3 = g.noise(P, 60., 2.)
            low_ = g.ss(z, .665, .735, 1., 0.); k = g.sum(g.mul(low_, .75), g.mul(g.sub(n2, .5), 1.5), g.mul(g.sub(n1, .5), 1.1)); film = g.mul(g.ss(k, .12, .95), .85*min(1., dirt)); film = g.add(film, .055*dirt); ice = g.ss(g.add(g.mul(low_, 1.1), g.mul(g.sub(n3, .5), 1.4)), .82, 1.05)
            cm = g.new('ShaderNodeMix', data_type='RGBA'); g.put(cm.inputs[0], ice); cm.inputs[6].default_value = (.13, .105, .082, 1); cm.inputs[7].default_value = (.62, .64, .66, 1); df = g.new('ShaderNodeBsdfDiffuse'); g.put(df.inputs[0], cm.outputs[2])
            gw = None
            for kind, x, yy in (('low', LOWX, YL), ('high', HIGHX, YH)):
                r = g.v('LENGTH', g.v('SUBTRACT', P, (s*x, yy, LZ))) ; q = g.mul(g.m('EXPONENT', g.mul(g.m('POWER', g.m('DIVIDE', r, .062), 2.), -1.)), g.val('AMP_'+kind, 0., '9*v**1.6', v=(h, f'["{kind}"]'))); gw = q if gw is None else g.add(gw, q)
            tr = g.new('ShaderNodeBsdfTransparent'); g.out(g.mixsh(film, tr.outputs[0], g.addsh(df.outputs[0], g.emit(c0, gw)))); me = cv.data.copy(); me.materials.clear(); me.materials.append(m); o = _obj('NA_dirt_'+sn, me); o.matrix_world = Matrix.Translation(B.matrix_world.to_3x3() @ Vector((0, -.0018, .0004))) @ cv.matrix_world; mw = o.matrix_world.copy(); o.parent = h; o.matrix_parent_inverse = (B.matrix_world).inverted(); o.matrix_basis = mw
    if air:
        m, g = _mat('beam_air'); v = g.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = air; v.inputs['Anisotropy'].default_value = .62; v.inputs[0].default_value = (.95, .96, 1, 1); g.out(vol=v.outputs[0])
        m2, g = _mat('glow_air'); v = g.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = air*2.2; v.inputs['Anisotropy'].default_value = .80; v.inputs[0].default_value = (.95, .96, 1, 1); g.out(vol=v.outputs[0])
        for nm, rad, y, mt in (('NA_beam_air', (2.3, reach/2+.6, 1.15), -2.45-reach/2, m), ('NA_glow_air', (1.15, .62, .55), -2.95, m2)):
            o = _obj(nm, _ellipsoid(nm, rad, mt), h, Matrix.Translation((0, y, .62)), None); o.visible_shadow = False
    return h

FLICK = '1+.22*sin(frame*.37)+.14*sin(frame*.83+1)+.09*sin(frame*1.9+2)'
def _glowmat(name, col, k, expr=None, /, **p):
    m, g = _mat(name); uv = g.new('ShaderNodeUVMap').outputs[0]; r = g.v('LENGTH', g.v('SUBTRACT', uv, (.5, .5, 0))); r = g.mul(r, 2.); f = g.m('DIVIDE', g.m('POWER', g.sub(1., g.m('MINIMUM', r, 1.)), 2.4), g.add(r, .035)); a = g.val('AMP', k, expr, **p); g.out(g.addsh(g.new('ShaderNodeBsdfTransparent').outputs[0], g.emit(col, g.mul(f, a)))); return m
def _discs(name, P, rad, mat, eye=Vector((0, 10, 1.3)), parent=None):
    """render script"""
    V, F, UV = [], [], []; K = 20
    for p in P:
        p = Vector(p); z = (eye-p).normalized() if not parent else Vector((0, -1, 0)); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x); i = len(V); V += [p+(x*math.cos(a)+y*math.sin(a))*rad for a in (j*math.tau/K for j in range(K))]; F.append(tuple(range(i, i+K))); UV += [(.5+.5*math.cos(a), .5+.5*math.sin(a)) for a in (j*math.tau/K for j in range(K))]
    me = _mesh(name, V, F, [mat]); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(UV, 'f').ravel()); return _obj(name, me, parent)
def _balls(name, P, rad, mats, mi, parent=None):
    q = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]; f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]; V, F, I = [], [], []
    for p, k in zip(P, mi): i = len(V); V += [Vector(p)+v*rad for v in q]; F += [tuple(i+j for j in t) for t in f]; I += [k]*8
    return _obj(name, _mesh(name, V, F, mats, I), parent)
def _emat(name, col, k, expr=None, /, **p): m, g = _mat(name); g.out(g.emit(col, g.val('AMP', k, expr, **p))); return m
def sky(level=1., vis=3000., refinery=(-520., 1050.), plane=1, plane_path=((-640., 1250., 265.), (72., 0., -3.7)), port=True, spots=1., cloud_drift=1.):
    """render script"""
    w = D.worlds.new('NA_SKY'); S().world = w; w.use_nodes = True; g = G(w.node_tree); d = g.new('ShaderNodeTexCoord').outputs['Generated']; q = g.sep(d); z = g.m('MAXIMUM', q[2], 0.); flat = g.v('NORMALIZE', g.xyz(q[0], q[1], .0001))
    p = g.xyz(g.m('DIVIDE', q[0], g.add(z, .10)), g.m('DIVIDE', q[1], g.add(z, .10)), g.val('T', 0., f'frame*{.00016*cloud_drift}')); p = g.v('ADD', p, g.xyz(g.val('TX', 0., f'frame*{.00035*cloud_drift}'), 0., 0.))
    base = g.noise(p, .42, 7., .58); wisp = g.noise(g.v('MULTIPLY', p, (1., 2.1, 1.)), 1.5, 5., .62); cl = g.add(g.mul(base, .72), g.mul(wisp, .28)); cl = g.ss(cl, .30, .70, .38, 1.55); cl = g.add(g.mul(g.sub(cl, 1.), g.ss(z, .0, .12)), 1.)
    tot = None
    rx = Vector((refinery[0], refinery[1], 0)).normalized()

    for i, (v, k, hh, c, ex) in enumerate(((Vector((0, 1, 0)), 1.6, .13, (.0105, .0064, .0036), None), (Vector((-.95, -.3, 0)).normalized(), 1.3, .17, (.0088, .0050, .0027), None), (Vector((.98, -.2, 0)).normalized(), 1.1, .10, (.0058, .0042, .0030), None), (rx, 40., .10, (.0150, .0058, .0016), FLICK))):
        a = g.m('EXPONENT', g.mul(g.sub(g.v('DOT_PRODUCT', flat, tuple(v)), 1.), k)); a = g.mul(a, g.m('EXPONENT', g.m('DIVIDE', z, -hh)))
        if ex: a = g.mul(a, g.val('FLICKER', 1., ex))
        x = g.v('SCALE', c, sc=a); tot = x if tot is None else g.v('ADD', tot, x)
    tot = g.v('ADD', g.v('SCALE', tot, sc=cl), g.v('SCALE', (.00125, .00088, .00066), sc=cl)); tot = g.v('SCALE', tot, sc=g.ss(q[2], -.06, .004, .25, 1.)); b = g.new('ShaderNodeBackground'); g.put(b.inputs[0], tot); b.inputs[1].default_value = level; g.put(g.new('ShaderNodeOutputWorld').inputs[0], b.outputs[0])
    s = S(); s.cycles.transparent_max_bounces = max(s.cycles.transparent_max_bounces, 32); T = lambda dist: math.exp(-3*dist/vis); r = random.Random(77); root = _obj('NA_FAR', None)
    hid = (D.collections.get('码头') is None) or D.collections['码头'].hide_render
    cols = ((1, .62, .27), (1, .86, .62), (.80, .92, 1.))
    if port and not hid:
        for i in range(5):
            tr = D.objects.get(f'桥吊{i}_架'); lm = D.objects.get(f'桥吊{i}_灯')
            if not tr: continue
            V = np.array([tuple(tr.matrix_world @ v.co) for v in tr.data.vertices]); ztop = V[:, 2].max(); a = V[V[:, 2] > ztop-1.5]; P = [a.mean(0)+(0, 0, 1.2)]; j = int(np.argmin(V[:, 1])); P.append(V[j]+(0, 0, 1.5)); k = int(np.argmin(V[:, 0])); P.append((*V[k][:2], V[k][2]+1.5))
            ds = (Vector(P[0])-Vector((0, 10, 0))).length; ex = f'max(0,min(1,5*sin(frame*{math.tau/60:.4f}+{i*1.9:.1f})-2))'; red = _emat(f'red{i}', (1, .035, .012), 0., f'{420*T(ds):.2f}*{ex}'); _balls(f'NA_red{i}', P, .55, [red], [0]*len(P), root); _discs(f'NA_redglow{i}', P, 15., _glowmat(f'redglow{i}', (1, .03, .010), 0., f'{.055*T(ds):.5f}*{ex}'), parent=None)
            o = D.objects.get(f'桥吊{i}_红灯')
            if o:
                for sl in o.material_slots: sl.material = red
            if lm:
                L = np.array([tuple(lm.matrix_world @ v.co) for v in lm.data.vertices]); L = L[:len(L)//8*8].reshape(-1, 8, 3).mean(1); _discs(f'NA_portglow{i}', L, 11., _glowmat(f'portglow{i}', (1, .84, .62), .028*T(ds)))
    if spots:
        P, I = [], []
        for k in range(int(62*spots)):
            back = k % 3 == 2; y = -r.uniform(170, 800) if back else r.uniform(300, 900); P.append((r.uniform(-1.05, 1.05)*abs(y), y, r.choice((9, 12, 26, 30, 33))+r.uniform(-1, 1))); I.append(r.choice((0, 0, 1, 1, 2)))
        _balls('NA_masts', P, .42, [_emat(f'mast{i}', c, 85*T(500)) for i, c in enumerate(cols)], I, root)
        for i, c in enumerate(cols): _discs(f'NA_mastglow{i}', [p for p, j in zip(P, I) if j == i], 7.5, _glowmat(f'mastglow{i}', c, .030*T(500)))
    if refinery:
        X = Vector((*refinery, 0)); ds = X.length; side = Vector((-X.y, X.x, 0)).normalized(); P, I = [], []; blk = _emat('stack', (.0030, .0019, .0012), 1.); V, F = [], []
        for j in range(9):
            c = X+side*r.uniform(-130, 130)+X.normalized()*r.uniform(-50, 60); hh = r.uniform(18, 62); rr = r.uniform(1.5, 4.5); i = len(V); V += [c+Vector((rr*math.cos(a*math.tau/10), rr*math.sin(a*math.tau/10), zz)) for zz in (0, hh) for a in range(10)]; F += [(i+a, i+(a+1) % 10, i+10+(a+1) % 10, i+10+a) for a in range(10)]+[tuple(range(i+10, i+20))]
            for q_ in range(int(hh/5)): P.append(c-X.normalized()*(rr+.5)+side*rr*r.uniform(-1, 1)+Vector((0, 0, 4+q_*5+r.uniform(-.6, .6)))); I.append(r.choice((0, 0, 0, 1, 2)))
        for j in range(60): P.append(X+side*r.uniform(-190, 190)+Vector((0, 0, r.choice((5, 8, 11, 17))))); I.append(r.choice((0, 0, 1)))
        _obj('NA_stacks', _mesh('NA_stacks', V, F, [blk]), root); _balls('NA_refinery', P, .42, [_emat(f'plant{i}', c, 70*T(ds)) for i, c in enumerate(cols)], I, root); _discs('NA_plantglow', P[::6], 22., _glowmat('plantglow', cols[0], .016*T(ds)))
        top = X+side*62+Vector((0, 0, 72)); zf = (Vector((0, 10, 1))-top); zf.z = 0; zf.normalize(); xf = Vector((0, 0, 1)).cross(zf); w_, h_ = 13., 26.
        me = _mesh('NA_flame', [top+xf*a*w_+Vector((0, 0, b*h_-1)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
        m, g = _mat('flame'); uv = g.sep(g.new('ShaderNodeUVMap').outputs[0]); x, y = uv[0], uv[1]; tt = g.val('T', 0., 'frame*.045'); wx = g.noise(g.xyz(g.mul(x, 2.), g.sub(g.mul(y, 2.2), tt), 0.), 1.6, 3.); lean = g.mul(g.m('POWER', y, 1.3), .62); c = g.sum(x, -.32, g.mul(lean, -1.), g.mul(g.mul(g.sub(wx, .5), y), -.75)); wd = g.mul(g.m('POWER', g.m('MAXIMUM', y, .0), .45), g.mul(g.m('POWER', g.sub(1., y), .9), .30)); f = g.ss(g.m('DIVIDE', g.m('ABSOLUTE', c), g.add(wd, .004)), .25, 1., 1., 0.); f = g.mul(f, g.ss(g.noise(g.xyz(g.mul(x, 3.), g.sub(g.mul(y, 3.), g.mul(tt, 1.5)), 3.), 2.2, 3.), .28, .60, .35, 1.)); f = g.mul(f, g.ss(y, .95, .55))
        a = g.val('AMP', 1., f'{62*T(ds):.3f}*({FLICK})'); mx = g.new('ShaderNodeMix', data_type='RGBA'); g.put(mx.inputs[0], g.ss(y, .05, .75)); mx.inputs[6].default_value = (1, .56, .20, 1); mx.inputs[7].default_value = (1, .30, .06, 1); g.out(g.addsh(g.new('ShaderNodeBsdfTransparent').outputs[0], g.emit(mx.outputs[2], g.mul(f, a)))); me.materials.append(m); _obj('NA_flame', me, root)
        _discs('NA_flameglow', [top+Vector((0, 0, 8))], 105., _glowmat('flameglow', (1, .36, .09), 0., f'{.055*T(ds):.5f}*({FLICK})'))
    if plane is not None:
        a, v = map(Vector, plane_path); o = _obj('NA_plane', None, root)
        for i in range(3): _drv(o, 'location', f'{a[i]}+({v[i]/30:.5f})*(frame-{plane})', i)
        ds = a.length; k = T(ds); dr = v.normalized(); sd = Vector((0, 0, 1)).cross(dr); one = lambda n, p, c, amp, ex=None, rg=26., rb=.8: (_balls('NA_'+n, [p], rb, [_emat(n, c, 0., f'{amp*k:.3f}*({ex or 1})')], [0], o), _discs('NA_'+n+'_glow', [p], rg, _glowmat(n+'_glow', c, 0., f'{amp*k*.0005:.6f}*({ex or 1})'), parent=o))
        one('land', dr*14, (1, .90, .74), 300., None, 34.); one('nav', dr*2-sd*17, (1, .03, .01), 90., None, 9., .6); st = '(1 if (int(frame)%36) in (0,1,5,6) else 0)'; one('strobe', dr*-2-sd*17.5, (.86, .93, 1), 1100., st, 26.); one('beacon', Vector((0, 0, 3)), (1, .04, .015), 420., '(1 if int(frame+11)%33<3 else 0)', 16.)
    return root
