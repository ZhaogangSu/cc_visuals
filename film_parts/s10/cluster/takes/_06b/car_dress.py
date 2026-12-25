"""render script"""
import bpy, math, os
import numpy as np
from mathutils import Vector as V, Matrix, Euler, bvhtree
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'car_tex'); SCAN = os.path.join(HERE, '..', '..', 'assets', 'car'); D = bpy.data
SEATS = ('INT_BODY_SEATS_FRONT', 'INT_BODY_SEATS_REAR', 'INT_BODY_ARMREST_FRONT', 'INT_BODY_ARMREST_REAR')
DOORS = ('FL', 'FR', 'RL', 'RR')

def _col():
    c = D.collections.get('车内细节')
    if not c: c = D.collections.new('车内细节'); bpy.context.scene.collection.children.link(c)
    return c
def _wm(o):
    """render script"""
    return (_wm(o.parent) @ o.matrix_parent_inverse if o.parent else Matrix()) @ o.matrix_basis
def _link(o, parent='LINCOLN_BODY', m=None):
    """render script"""
    _col().objects.link(o); p = D.objects[parent]; o.parent = p; o.matrix_parent_inverse = (_REST[parent]).inverted(); o.matrix_basis = m or Matrix(); return o
_REST = {}
def _rest():
    """render script"""
    _REST['LINCOLN_BODY'] = Matrix()
    b = D.objects['LINCOLN_BODY']
    for d in DOORS:
        o = D.objects['DOOR_'+d]; _REST['DOOR_'+d] = o.matrix_parent_inverse @ Matrix.Translation(o.matrix_basis.to_translation())
def _co(me):
    a = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def _no(me):
    a = np.empty(len(me.vertices)*3, 'f'); me.vertex_normals.foreach_get('vector', a); return a.reshape(-1, 3).astype(float)
def _set(me, c): me.vertices.foreach_set('co', c.astype('f').ravel()); me.update()
def _edges(me):
    e = np.empty(len(me.edges)*2, 'i'); me.edges.foreach_get('vertices', e); return e.reshape(-1, 2)
def _attr(me, name, v):
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype('f'))
def _tree(name):
    o = D.objects[name]; me = o.data; n = len(me.polygons); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, 'i'); me.loop_triangles.foreach_get('vertices', t)
    return bvhtree.BVHTree.FromPolygons(_co(me).tolist(), t.reshape(-1, 3).tolist())
def _mesh(name, P, F, mats, uv=None, mi=None, smooth=True):
    m = D.meshes.new(name); m.from_pydata(np.asarray(P).tolist(), [], [tuple(int(i) for i in f) for f in F])
    for x in mats: m.materials.append(x)
    if mi is not None: m.polygons.foreach_set('material_index', np.asarray(mi, 'i'))
    if smooth: m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), bool))
    if uv is not None:
        l = np.empty(len(m.loops), 'i'); m.loops.foreach_get('vertex_index', l); m.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, 'f')[l].ravel())
    m.update(); return m
def _grid(nu, nv, wrap=False):
    """render script"""
    return [(i*nv+j, i*nv+(j+1) % nv, (i+1)*nv+(j+1) % nv, (i+1)*nv+j) for i in range(nu-1) for j in range(nv if wrap else nv-1)]
def _obj(name, me, parent='LINCOLN_BODY', m=None): return _link(D.objects.new(name, me), parent, m)
def _vn(P, f, seed=0.):
    """render script"""
    P = np.asarray(P)*f; r = np.random.default_rng(int(seed*97)+5); s = 0
    for k in range(7):
        a = r.normal(size=3)*1.3; b = r.normal(size=3)*1.7; s = s+np.sin(P@a+2.1*np.sin(P@b+r.random()*6)+r.random()*6)
    return s/3.4
class N:
    """render script"""
    def __init__(s, name=None, mat=None):
        s.m = mat or D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.N = s.t.nodes; s.L = s.t.links
        if not mat: s.N.clear(); s.out = s.n('OutputMaterial')
        else: s.out = next(n for n in s.N if n.type == 'OUTPUT_MATERIAL')
    def n(s, k, **a):
        x = s.N.new('ShaderNode'+k)
        for p, v in a.items(): setattr(x, p, v)
        return x
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        else: sock.default_value = v
        return s
    def m_(s, op, a, b=0., c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp); s.put(x.inputs[0], a).put(x.inputs[1], b)
        if c is not None: s.put(x.inputs[2], c)
        return x.outputs[0]
    def mul(s, *a):
        x = a[0]
        for b in a[1:]: x = s.m_('MULTIPLY', x, b)
        return x
    def add(s, *a):
        x = a[0]
        for b in a[1:]: x = s.m_('ADD', x, b)
        return x
    def step(s, v, a, b, lo=0., hi=1.):
        x = s.n('MapRange', interpolation_type='SMOOTHSTEP'); s.put(x.inputs['Value'], v).put(x.inputs['From Min'], a).put(x.inputs['From Max'], b).put(x.inputs['To Min'], lo).put(x.inputs['To Max'], hi); return x.outputs[0]
    def tc(s, w='Object'): return s.n('TexCoord').outputs[w]
    def scale(s, v, k, rot=(0, 0, 0), loc=(0, 0, 0)):
        x = s.n('Mapping'); s.put(x.inputs[0], v); x.inputs['Scale'].default_value = k; x.inputs['Rotation'].default_value = rot; x.inputs['Location'].default_value = loc; return x.outputs[0]
    def noise(s, sc, det=3., v=None, ro=.55):
        x = s.n('TexNoise'); s.put(x.inputs['Vector'], v if v is not None else s.tc()); x.inputs['Scale'].default_value = sc; x.inputs['Detail'].default_value = det; x.inputs['Roughness'].default_value = ro; return x.outputs[0]
    def cracks(s, sc, v, w=.06):
        """render script"""
        x = s.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); s.put(x.inputs['Vector'], v); x.inputs['Scale'].default_value = sc; return s.step(x.outputs['Distance'], 0, w)
    def warp(s, v, sc, amp):
        x = s.n('TexNoise'); s.put(x.inputs['Vector'], v); x.inputs['Scale'].default_value = sc; x.inputs['Detail'].default_value = 2; a = s.n('VectorMath', operation='SUBTRACT'); s.put(a.inputs[0], x.outputs['Color']); a.inputs[1].default_value = (.5, .5, .5)
        b = s.n('VectorMath', operation='SCALE'); s.put(b.inputs[0], a.outputs[0]); b.inputs['Scale'].default_value = amp; c = s.n('VectorMath', operation='ADD'); s.put(c.inputs[0], v).put(c.inputs[1], b.outputs[0]); return c.outputs[0]
    def attr(s, name): return s.n('Attribute', attribute_name=name).outputs['Fac']
    def bump(s, h, dist, strength=1., nrm=None):
        x = s.n('Bump'); s.put(x.inputs['Height'], h); x.inputs['Distance'].default_value = dist; s.put(x.inputs['Strength'], strength)
        if nrm is not None: s.put(x.inputs['Normal'], nrm)
        return x.outputs[0]
    def mixc(s, f, a, b, kind='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=kind); s.put(x.inputs[0], f)
        for i, c in ((6, a), (7, b)): s.put(x.inputs[i], c if isinstance(c, bpy.types.NodeSocket) else (*c, 1))
        return x.outputs[2]
    def img(s, f, v, clip=False, data=False):
        x = s.n('TexImage', extension='CLIP' if clip else 'EXTEND'); x.image = D.images.load(os.path.join(TEX if os.path.exists(os.path.join(TEX, f)) else SCAN, f), check_existing=True)
        if data: x.image.colorspace_settings.name = 'Non-Color'
        s.put(x.inputs[0], v); return x.outputs[0]
    def scan(s, f, size, data=True, v=None, blend=.25, off=(0, 0, 0)):
        """render script"""
        x = s.n('TexImage', extension='REPEAT', projection='BOX', projection_blend=blend); x.image = D.images.load(os.path.join(SCAN, f), check_existing=True); x.image.colorspace_settings.name = 'Non-Color'
        s.put(x.inputs[0], s.scale(v if v is not None else s.tc(), (1/size,)*3, (0, 0, 0), off)); return x.outputs[0]
    def princ(s, **k):
        p = s.n('BsdfPrincipled')
        for a, b in k.items():
            i = p.inputs[a.replace('_', ' ')]; s.put(i, (*b, 1) if isinstance(b, tuple) and len(b) == 3 and i.type == 'RGBA' else b)
        return p
    def end(s, sh): s.put(s.out.inputs[0], sh); return s.m
    def mixs(s, f, a, b): x = s.n('MixShader'); s.put(x.inputs[0], f).put(x.inputs[1], a).put(x.inputs[2], b); return x.outputs[0]

    def bsdf(s): return next(n for n in s.N if n.type == 'BSDF_PRINCIPLED')
    def src(s, sock): return sock.links[0].from_socket if sock.is_linked else (tuple(sock.default_value) if hasattr(sock.default_value, '__len__') else sock.default_value)

def _curv(name, it=2, force=False):
    """render script"""
    me = D.objects[name].data
    if me.attributes.get('cd_edge') and me.attributes['cd_edge'].data and 'cd' in me and not force: return
    c, n, e = _co(me), _no(me), _edges(me); k = len(c); cnt = np.maximum(1, np.bincount(e.ravel(), minlength=k)); s = np.zeros((k, 3)); L = np.linalg.norm(c[e[:, 0]]-c[e[:, 1]], axis=1); ln = (np.bincount(e[:, 0], L, k)+np.bincount(e[:, 1], L, k))/cnt
    for a in range(3): s[:, a] = np.bincount(e[:, 0], c[e[:, 1], a], k)+np.bincount(e[:, 1], c[e[:, 0], a], k)
    v = -((s/cnt[:, None]-c)*n).sum(1)/np.maximum(ln, 1e-5)**2*.012
    v = np.clip(v, -1, 1)
    for _ in range(it): v = .5*v+.5*(np.bincount(e[:, 0], v[e[:, 1]], k)+np.bincount(e[:, 1], v[e[:, 0]], k))/cnt
    _attr(me, 'cd_edge', np.clip(v*1.6, -1, 1)); me['cd'] = 1

def _leather(name, crease_all=0.):
    m = D.materials.get(name)
    if not m or 'cd' in m: return
    m['cd'] = 1; s = N(mat=m); b = s.bsdf(); tc = s.tc(); w = s.warp(tc, 28, .022)
    use = s.add(s.attr('cd_use'), crease_all); ed = s.attr('cd_edge'); convex = s.step(ed, .05, .45); hollow = s.step(ed, -.05, -.5)
    patch = s.noise(11, 3); den = s.m_('MULTIPLY', use, s.step(patch, .22, .58), clamp=True); wt = s.warp(tc, 9, .010)
    gh, gc, gr = s.scan('leather_h.png', .34), s.scan('leather_c.jpg', .34), s.scan('leather_r.jpg', .34); kh, kc = s.scan('crease_h.png', .27, v=wt, off=(.37, .11, .63)), s.scan('crease_c.jpg', .27, v=wt, off=(.37, .11, .63)); c1 = s.cracks(48, s.scale(w, (1., 1.6, 1.4)), .16)
    n = s.bump(gh, .0007, s.add(.62, s.mul(convex, -.42))); n = s.bump(kh, .0024, s.add(.10, s.mul(den, .80)), n); n = s.bump(c1, .0011, s.mul(den, .40), n); n = s.bump(s.noise(34, 2), .004, s.add(.08, s.mul(use, .12)), n)
    s.put(b.inputs['Normal'], n)
    col = s.src(b.inputs['Base Color']); hs = s.n('HueSaturation'); s.put(hs.inputs['Color'], col); hs.inputs['Saturation'].default_value = .52; hs.inputs['Value'].default_value = .93; col = s.mixc(1., hs.outputs[0], (.965, .985, 1.), 'MULTIPLY')
    fold = s.step(kc, .56, .82); vein = s.step(gc, .60, .90); line = s.m_('ADD', s.mul(fold, s.add(.10, s.mul(den, .75))), s.mul(vein, .30), clamp=True)
    col = s.mixc(line, col, (.21, .185, .155)); col = s.mixc(s.mul(convex, .30), col, (.70, .665, .60)); seam = s.attr('cd_seam'); col = s.mixc(s.mul(hollow, .42), col, (.17, .15, .125)); col = s.mixc(s.mul(seam, s.add(.35, s.mul(patch, .75))), col, (.085, .070, .052)); s.put(b.inputs['Base Color'], col)
    r = s.src(b.inputs['Roughness']); r = s.add(r, s.mul(convex, -.17), s.mul(use, -.10), s.mul(line, .16), s.mul(s.add(gr, -.5), .30), s.mul(s.step(s.scan('grime.jpg', .55), .10, .5), -.10), .02); s.put(b.inputs['Roughness'], s.m_('MAXIMUM', s.add(r, .07, s.mul(seam, .22)), .30)); b.inputs['Coat Weight'].default_value = 0.; b.inputs['Specular IOR Level'].default_value = .42

def _tune():
    for n in ('LI_leather', 'LI_leather2'): _leather(n, .22 if n[-1] == '2' else 0.)
    def do(name):
        m = D.materials.get(name)
        if not m or 'cd' in m: return None, None
        m['cd'] = 1; s = N(mat=m); return s, s.bsdf()
    up = lambda s: s.step(s.n('SeparateXYZ') and _nz(s), .35, .95)
    _dashtop(do); _headliner(do); _visors(); _belts(do); _wheel(do)
    for name in ('LI_dashlow', 'LI_trim'):
        s, b = do(name)
        if not s: continue
        tc = s.tc(); g = s.cracks(430, tc, .4); n = s.bump(s.scan('leather_h.png', .26), .0008, .55); n = s.bump(g, .0003, .25, n); n = s.bump(s.noise(22, 2), .003, .10, n); s.put(b.inputs['Normal'], n)
        sm, gm = s.scan('smear.jpg', .60, v=s.warp(tc, 3, .10)), s.scan('grime.jpg', .42); dust = s.m_('ADD', s.mul(up(s), s.step(s.add(s.noise(9, 5), s.mul(s.noise(420, 2), .35), s.mul(sm, -.30)), .22, .72), .42 if name == 'LI_dashtop' else .18), s.mul(s.step(gm, .16, .60), .30 if name == 'LI_dashtop' else .12), clamp=True); con = s.step(s.attr('cd_edge'), .08, .5)
        col = s.src(b.inputs['Base Color']);
        col = s.mixc(1., col, (.62, .59, .55) if name == 'LI_dashlow' else (.86, .90, .95), 'MULTIPLY')
        col = s.mixc(dust, col, (.34, .335, .32)); s.put(b.inputs['Base Color'], col); r = s.add(s.src(b.inputs['Roughness']), s.mul(dust, .5), s.mul(con, -.14)); s.put(b.inputs['Roughness'], s.m_('MAXIMUM', s.add(r, .06 if name == 'LI_dashlow' else -.13), .20))
    s, b = do('LI_thread')
    if s: s.put(b.inputs['Base Color'], s.mixc(s.step(s.noise(60, 4), .3, .7), (.26, .235, .19), (.13, .108, .078))); b.inputs['Roughness'].default_value = .85
    s, b = do('LI_wood')
    if s:
        tc = s.tc(); pores = s.noise(300, 2, s.scale(tc, (1, 4, 6)), .7); col = s.src(b.inputs['Base Color']); col = s.mixc(s.mul(s.step(pores, .62, .72), .55), col, (.020, .008, .004)); eye = s.n('TexVoronoi'); s.put(eye.inputs['Vector'], s.warp(tc, 30, .03)); eye.inputs['Scale'].default_value = 46
        col = s.mixc(s.mul(s.step(eye.outputs['Distance'], .20, .0), .5), col, (.035, .012, .005)); s.put(b.inputs['Base Color'], col); b.inputs['Coat Weight'].default_value = 1.
        s.put(b.inputs['Coat Roughness'], s.add(.012, s.mul(s.step(s.noise(16, 4), .52, .80), .05), s.mul(s.step(s.scan('scratch.jpg', .30), .16, .6), .16), s.mul(s.step(s.scan('grime.jpg', .38), .10, .5), .25))); s.put(b.inputs['Coat Normal'], s.bump(s.noise(60, 2), .0009, .10))
    s, b = do('LI_chrome')
    if s:
        sm = s.step(s.noise(26, 5), .46, .74); pit = s.step(s.noise(1300, 2), .70, .78); s.put(b.inputs['Roughness'], s.add(.05, s.mul(sm, .10), s.mul(pit, .3), s.mul(s.scan('smear.jpg', .22), .10), s.mul(s.scan('grime.jpg', .20), .5))); s.put(b.inputs['Base Color'], s.mixc(s.mul(pit, .6), (.80, .80, .81), (.25, .22, .19)))
    s, b = do('LI_carpet')
    if s:
        tc = s.tc(); tuft = s.scan('carpet_h.jpg', .30); gc = s.scan('carpet_c.jpg', .30); salt = s.mul(s.step(s.noise(7, 5), .52, .66), s.step(s.noise(300, 2), .45, .6)); nap = s.step(s.noise(13, 3, s.scale(tc, (1, .4, 1))), .35, .7); n = s.bump(tuft, .0055, 1.); n = s.bump(s.noise(620, 2, None, .75), .0015, .7, n); n = s.bump(s.noise(60, 3), .006, .4, n); s.put(b.inputs['Normal'], n); col = s.src(b.inputs['Base Color'])
        col = s.mixc(s.mul(nap, .28), col, (.30, .285, .26)); col = s.mixc(s.step(tuft, .50, .22, 0, .80), col, (.010, .009, .008)); col = s.mixc(s.mul(s.step(gc, .5, .8), .3), col, (.26, .25, .23)); col = s.mixc(s.mul(salt, .28), col, (.52, .52, .50)); s.put(b.inputs['Base Color'], col); b.inputs['Sheen Weight'].default_value = .55; b.inputs['Sheen Roughness'].default_value = .45
    for name in ('LI_radio', 'LI_climate', 'LI_gloss', 'LI_black'):
        s, b = do(name)
        if s: g = s.m_('ADD', s.mul(s.step(s.scan('grime.jpg', .24), .10, .55), .9), s.mul(s.scan('smear.jpg', .30), .25), clamp=True); s.put(b.inputs['Roughness'], s.add(s.src(b.inputs['Roughness']), s.mul(g, .30))); s.put(b.inputs['Base Color'], s.mixc(s.mul(g, .16), s.src(b.inputs['Base Color']) if b.inputs['Base Color'].is_linked else tuple(b.inputs['Base Color'].default_value)[:3], (.20, .19, .18)))
def _dashtop(do):
    """render script"""
    s, b = do('LI_dashtop')
    if not s: return
    tc = s.tc(); P = s.n('SeparateXYZ'); s.put(P.inputs[0], tc); x, y = P.outputs[0], P.outputs[1]; ed = s.attr('cd_edge'); con, hol = s.step(ed, .06, .45), s.step(ed, -.04, -.4); n1, n2 = s.noise(6, 5), s.noise(420, 3)
    sun = s.mul(s.step(s.add(y, s.mul(s.add(n1, -.5), .10)), -.845, -1.02), s.step(y, .0, -.4)); up = s.step(_nz(s), .55, .97); hand = None
    for cx, cy, sz, a, k in ((-.30, -.775, .20, .5, 1.), (.09, -.755, .19, -.35, .8), (.62, -.80, .20, .9, .9), (-.60, -.76, .19, -.2, .55)):
        u, v = s.add(x, -cx), s.add(y, -cy); c, d = math.cos(a)/sz, math.sin(a)/sz; q = s.n('CombineXYZ'); s.put(q.inputs[0], s.add(s.mul(u, c), s.mul(v, d), .5)).put(q.inputs[1], s.add(s.mul(u, -d), s.mul(v, c), .5)); t = s.mul(s.img('hand.jpg', q.outputs[0], True, True), k); hand = t if hand is None else s.m_('MAXIMUM', hand, t)
    wipe = s.step(s.scan('smear.jpg', .75, v=s.warp(tc, 2.5, .12)), .30, .75); front = s.step(y, -.74, -.70)
    gm = s.step(s.scan('grime.jpg', .46), .12, .55); dust = s.mul(up, s.step(s.add(n1, s.mul(n2, .5), s.mul(sun, .35), s.mul(hol, .4), s.mul(wipe, -.34)), .46, 1.05), s.m_('SUBTRACT', 1., s.mul(hand, .85)), s.m_('SUBTRACT', 1., front)); speck = s.mul(up, s.step(s.noise(1700, 1), .72, .77), .5)
    col = s.mixc(s.step(n1, .3, .7), (.022, .023, .026), (.034, .034, .036)); col = s.mixc(s.mul(sun, .80), col, (.105, .092, .076)); col = s.mixc(s.mul(con, .35), col, (.060, .056, .052)); col = s.mixc(s.m_('ADD', s.mul(dust, .42), s.mul(speck, .4), clamp=True), col, (.30, .285, .26)); col = s.mixc(s.mul(gm, .30), col, (.16, .15, .135)); s.put(b.inputs['Base Color'], col)
    r = s.add(.44, s.mul(sun, .20), s.mul(dust, .38), s.mul(front, -.14), s.mul(con, -.10), s.mul(hand, -.13), s.mul(gm, .14)); s.put(b.inputs['Roughness'], s.m_('MINIMUM', r, .95)); b.inputs['Specular IOR Level'].default_value = .5
    vo = s.n('TexVoronoi', feature='SMOOTH_F1'); s.put(vo.inputs['Vector'], tc); vo.inputs['Scale'].default_value = 520; n = s.bump(s.scan('leather_h.png', .30), .0014, .8); n = s.bump(vo.outputs['Distance'], .0005, .35, n); n = s.bump(s.noise(14, 2), .004, .12, n); s.put(b.inputs['Normal'], n)
def _headliner(do):
    """render script"""
    s, b = do('LI_headliner')
    if not s: return
    tc = s.tc(); P = s.n('SeparateXYZ'); s.put(P.inputs[0], tc); f1, f2 = s.noise(1500, 3, None, .8), s.noise(3600, 1); nap = s.step(s.noise(9, 3, s.warp(s.scale(tc, (1.8, .7, 1)), 3, .3)), .40, .60); stroke = s.step(s.noise(26, 2, s.scale(tc, (1, .12, 1), (0, 0, .5))), .52, .62); lean = s.m_('ADD', s.mul(nap, .6), s.mul(stroke, .5), clamp=True)
    old = s.m_('MAXIMUM', s.step(s.add(P.outputs[1], s.mul(s.add(s.noise(7, 4), -.5), .16)), -.20, -.40), s.mul(s.step(s.noise(2.6, 4), .60, .70), .55)); lint = s.step(s.noise(700, 1), .77, .80)
    col = s.mixc(lean, (.250, .232, .200), (.365, .345, .305)); col = s.mixc(s.step(f1, .55, .25), col, (.085, .076, .062)); col = s.mixc(s.mul(old, .5), col, (.20, .155, .095)); col = s.mixc(s.mul(lint, .6), col, (.55, .54, .52)); s.put(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = 1.; b.inputs['Specular IOR Level'].default_value = .08; b.inputs['Sheen Weight'].default_value = .85; b.inputs['Sheen Roughness'].default_value = .30; b.inputs['Sheen Tint'].default_value = (1., .95, .86, 1)
    n = s.bump(f1, .0016, 1.); n = s.bump(f2, .0005, .8, n); n = s.bump(lean, .0012, .5, n); n = s.bump(s.noise(5, 2), .03, .22, n); s.put(b.inputs['Normal'], n)
def _hull(p):
    p = sorted(map(tuple, p)); h = []
    for it in (p, p[::-1]):
        q = []
        for a in it:
            while len(q) > 1 and (q[-1][0]-q[-2][0])*(a[1]-q[-2][1])-(q[-1][1]-q[-2][1])*(a[0]-q[-2][0]) <= 0: q.pop()
            q.append(a)
        h += q[:-1]
    return np.array(h)
def _visors():
    """render script"""
    if D.materials.get('CD_遮阳板'): return
    s = N('CD_遮阳板'); tc = s.tc(); rim, grip, ed = s.attr('cd_rim'), s.attr('cd_grip'), s.attr('cd_edge'); g = s.scan('leather_h.png', .20); n1 = s.noise(14, 4); dots = s.n('TexVoronoi'); s.put(dots.inputs['Vector'], tc); dots.inputs['Scale'].default_value = 260
    hem = s.step(rim, .0105, .0085); groove = s.mul(s.step(rim, .0070, .0088), s.step(rim, .0118, .0100)); grime = s.m_('ADD', s.mul(grip, s.step(n1, .25, .60)), s.mul(groove, .55), clamp=True)
    col = s.mixc(n1, (.300, .292, .276), (.345, .335, .315)); col = s.mixc(s.mul(grime, .78), col, (.082, .066, .046)); col = s.mixc(s.mul(s.step(s.scan('grime.jpg', .30), .14, .5), .35), col, (.16, .135, .10))
    n = s.bump(g, .0006, .7); n = s.bump(dots.outputs['Distance'], .0005, .5, n); n = s.bump(s.m_('SUBTRACT', s.mul(hem, .4), groove), .0022, 1., n); n = s.bump(s.noise(70, 2, s.scale(tc, (1, 3, 1))), .0016, s.add(.05, s.mul(s.step(rim, .05, .0), .35)), n)
    m = s.end(s.princ(Base_Color=col, Roughness=s.add(.56, s.mul(grip, -.27), s.mul(s.add(s.scan('leather_r.jpg', .3), -.5), .25), s.mul(s.scan('smear.jpg', .3), -.08)), Specular_IOR_Level=.5, Normal=n).outputs[0])
    s = N('CD_遮阳板线'); th = s.end(s.princ(Base_Color=s.mixc(s.noise(90, 3), (.17, .155, .125), (.30, .28, .24)), Roughness=.8, Sheen_Weight=.3).outputs[0])
    for name, inner in (('SUNVISOR', -1), ('SUNVISOR_R', 1)):
        o = D.objects[name]; me = o.data = o.data.copy(); _curv(name); M = o.matrix_parent_inverse @ o.matrix_basis; c = _co(me); k = next(i for i, x in enumerate(me.materials) if x.name.startswith('LI_headliner')); ids = sorted({v for p in me.polygons if p.material_index == k for v in p.vertices}); me.materials[k] = m
        q = c[ids]; o0 = q.mean(0); _, _, vt = np.linalg.svd(q-o0, full_matrices=False); a, b_, nn = vt; W = np.array(M.to_3x3()); nn = nn*(-1 if (W@nn)[2] > 0 else 1)
        h = _hull(np.stack([(q-o0)@a, (q-o0)@b_], 1)); e = np.roll(h, -1, 0)-h; ln = np.linalg.norm(e, axis=1); keep = ln > 1e-6; h, e, ln = h[keep], e[keep], ln[keep]; no = np.stack([-e[:, 1], e[:, 0]], 1)/ln[:, None]
        rim_ = lambda P: ((P[:, None, 0]-h[None, :, 0])*no[None, :, 0]+(P[:, None, 1]-h[None, :, 1])*no[None, :, 1]).min(1); A = np.stack([(c-o0)@a, (c-o0)@b_], 1); _attr(me, 'cd_rim', np.clip(rim_(A), 0, 1))
        w = c@W.T+np.array(M.translation); lo, hi = w[ids].min(0), w[ids].max(0); xi = lo[0] if inner < 0 else hi[0]; xo = hi[0] if inner < 0 else lo[0]; yb = hi[1]; gr = np.exp(-((w[:, 0]-xi)/.055)**2-((w[:, 1]-yb)/.040)**2)+.7*np.exp(-((w[:, 0]-xo)/.05)**2-((w[:, 1]-yb)/.03)**2)+.45*np.exp(-((w[:, 1]-yb)/.012)**2); _attr(me, 'cd_grip', np.clip(gr, 0, 1))

        ang = np.linspace(0, 2*math.pi, 1440, endpoint=False); mid = h.mean(0); R_ = []
        for t in ang:
            d = np.array([math.cos(t), math.sin(t)]); den = no@d; r = np.where(den < -1e-6, (((mid-h)*no).sum(1)-.0095)/np.maximum(-den, 1e-9), 9.); R_.append(mid+d*r.min())
        R_ = np.array(R_); R_ = np.vstack([R_, R_[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R_, axis=0), axis=1))]); N_ = int(L[-1]/.0046); sp = np.linspace(0, L[-1], N_, endpoint=False); px = np.stack([np.interp(sp, L, R_[:, i]) for i in (0, 1)], 1); pe = np.stack([np.interp(sp+.0031, L, R_[:, i], period=L[-1]) for i in (0, 1)], 1); T = _tree(name); P = []; F = []; r = np.random.default_rng(4)
        for u0, u1 in zip(px, pe):
            u1 = u1+r.normal(size=2)*.00015; ps = []
            for t, lift in ((0, -.0003), (.2, .00022), (.5, .00034), (.8, .00022), (1, -.0003)):
                z = o0+a*(u0[0]*(1-t)+u1[0]*t)+b_*(u0[1]*(1-t)+u1[1]*t); hit = T.ray_cast(V(z+nn*.05), V(-nn))
                if hit[0] is None: break
                ps.append(np.array(hit[0])+nn*lift)
            if len(ps) < 5: continue
            d = ps[-1]-ps[0]; d /= np.linalg.norm(d); sd = np.cross(d, nn); b0 = len(P)
            for z, rr in zip(ps, (.6, 1, 1, 1, .6)): P += [z+(math.cos(x)*sd+math.sin(x)*nn)*.00033*rr for x in (0, 1.257, 2.513, 3.77, 5.027)]
            F += [tuple(b0+x for x in f) for f in _grid(5, 5, True)]
        x = D.objects.new('CD_针脚_'+name, _mesh('stitch', P, F, [th])); _col().objects.link(x); x.parent = o
def _belts(do):
    """render script"""
    import heapq
    o = D.objects.get('INT_BODY_BELTS'); s, b = do('LI_beltc')
    if not s or not o: return
    me = o.data; k = next(i for i, x in enumerate(me.materials) if x.name.startswith('LI_beltc')); c = _co(me); nn = _no(me); adj = {}; UV = np.zeros((len(c), 3)); shift = np.zeros_like(c)
    for p in me.polygons:
        if p.material_index != k: continue
        v = p.vertices
        for i in range(len(v)):
            for j in range(i+1, len(v)): d = float(np.linalg.norm(c[v[i]]-c[v[j]])); adj.setdefault(v[i], {})[v[j]] = d; adj.setdefault(v[j], {})[v[i]] = d
    seen = set()
    for st in sorted(adj):
        if st in seen: continue
        def far(src):
            D_ = {x: 0. for x in src}; h = [(0., x) for x in src]
            while h:
                d, x = heapq.heappop(h)
                if d > D_[x]: continue
                for y, l in adj[x].items():
                    if d+l < D_.get(y, 1e9): D_[y] = d+l; heapq.heappush(h, (d+l, y))
            return D_
        A = far([st]); seen |= set(A); e = max(A, key=A.get); B = far([e]); end = [x for x in B if B[x] < .052]; ids = np.array(sorted(A)); q = c[ids]; ax = np.linalg.svd(q-q.mean(0), full_matrices=False)[2][0]; u0 = np.array([B[x] for x in ids])
        for _ in range(3):
            bins = np.linspace(u0.min(), u0.max(), max(4, int(np.ptp(u0)/.022))); ce = [q[np.abs(u0-t) < .016].mean(0) for t in bins if (np.abs(u0-t) < .016).any()]; ce = np.array(ce); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ce, axis=0), axis=1))]); tan = np.gradient(ce, axis=0); tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-9)[:, None]; i = ((q[:, None]-ce[None])**2).sum(2).argmin(1); u0 = L[i]+((q-ce[i])*tan[i]).sum(1)
        res = q-ce[i]-((q-ce[i])*tan[i]).sum(1)[:, None]*tan[i]; side = np.zeros_like(tan); last = None
        for j in range(len(ce)):
            z = res[np.abs(i-j) <= 1]; w_ = np.linalg.svd(z, full_matrices=False)[2][0]; w_ = w_ if last is None or w_@last > 0 else -w_; side[j] = last = w_
        v_ = (res*side[i]).sum(1); half = np.percentile(np.abs(v_), 97); UV[ids] = np.stack([u0, v_*.024/half, np.zeros(len(ids))], 1)
        shift[ids] = nn[ids]*0+np.cross(tan[i], side[i])*(.0016*np.sin(u0*31+v_*40)+.0009*np.sin(u0*83+1)+.0012*(v_/half)**2*np.sin(u0*47))[:, None]
    a = me.attributes.new('cd_web', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', UV.astype('f').ravel()); _set(me, c+shift)
    w = s.n('Attribute', attribute_name='cd_web').outputs['Vector']; P = s.n('SeparateXYZ'); s.put(P.inputs[0], w); u, v = P.outputs[0], P.outputs[1]

    pan = s.m_('PINGPONG', s.add(v, .024), .0048); wob = s.mul(s.add(s.noise(900, 1), -.5), .00035); rib = s.m_('SINE', s.mul(s.add(u, s.mul(pan, 1.25), wob), 6.283/.00155)); rib = s.add(s.mul(rib, .5), .5); yarn = s.add(s.mul(s.m_('SINE', s.mul(v, 6.283/.00062)), .5), .5); val = s.step(pan, .0, .00055); val = s.mul(val, s.step(pan, .0048, .0044)); av = s.m_('ABSOLUTE', v, 0.); sel = s.step(av, .0218, .0226)
    h = s.add(s.mul(rib, s.add(.55, s.mul(yarn, .30)), s.add(.35, s.mul(val, .65))), s.mul(sel, .7)); wear = s.step(s.add(av, s.mul(s.noise(40, 3), .006)), .0200, .0255); dirt = s.step(s.noise(11, 5), .42, .72); fuzz = s.noise(4200, 1)
    old = s.src(b.inputs['Base Color']); base = s.mixc(.35, (.205, .198, .185), old); col = s.mixc(s.step(h, .62, .12), base, (.050, .046, .040)); col = s.mixc(s.mul(wear, .45), col, (.36, .35, .33)); col = s.mixc(s.mul(dirt, .45), col, (.075, .062, .046)); s.put(b.inputs['Base Color'], col)
    s.put(b.inputs['Roughness'], s.add(.50, s.mul(dirt, .18), s.mul(s.step(h, .7, .1), .25))); b.inputs['Specular IOR Level'].default_value = .42; b.inputs['Sheen Weight'].default_value = .22; b.inputs['Sheen Roughness'].default_value = .35; n = s.bump(h, .0007, 1.); n = s.bump(fuzz, .00025, .6, n); s.put(b.inputs['Normal'], n)
def _wheel(do):
    """render script"""
    s, b = do('LI_gripleather')
    if s:
        tc = s.tc(); pn = s.step(s.noise(13, 4), .34, .62); n = s.bump(s.scan('leather_h.png', .20), .0007, s.add(.75, s.mul(pn, -.5))); n = s.bump(s.scan('crease_h.png', .13), .0014, .45, n); s.put(b.inputs['Normal'], n); s.put(b.inputs['Roughness'], s.add(.42, s.mul(pn, -.21), s.mul(s.step(s.scan('grime.jpg', .2), .12, .5), .15))); s.put(b.inputs['Base Color'], s.mixc(1., s.src(b.inputs['Base Color']), (.62, .58, .54), 'MULTIPLY'))
    s, b = do('LI_hub')
    if s:
        g = s.cracks(460, s.tc(), .4); con = s.step(s.attr('cd_edge'), .05, .45); gm = s.step(s.scan('grime.jpg', .26), .12, .5); n = s.bump(s.scan('leather_h.png', .24), .0009, .7); n = s.bump(g, .0003, .3, n); s.put(b.inputs['Normal'], n); s.put(b.inputs['Base Color'], s.mixc(s.mul(gm, .3), s.mixc(s.mul(con, .4), s.src(b.inputs['Base Color']), (.17, .16, .145)), (.05, .042, .034))); s.put(b.inputs['Roughness'], s.add(.58, s.mul(con, -.24), s.mul(gm, .12), s.mul(s.scan('smear.jpg', .3), -.12)))
def _seams():
    """render script"""
    import bmesh
    from mathutils import kdtree
    for name in SEATS[:2]:
        me = D.objects[name].data
        if me.attributes.get('cd_seam'): continue
        k = {i for i, m in enumerate(me.materials) if m and m.name.startswith('LI_thread')}; bm = bmesh.new(); bm.from_mesh(me); tv = [v for v in bm.verts if v.link_faces and v.link_faces[0].material_index in k]; ts = set(tv); kd = kdtree.KDTree(len(tv[::6]))
        for j, v in enumerate(tv[::6]): kd.insert(v.co, j)
        kd.balance(); P = np.array([v.co[:] for v in tv]); lo, hi = P.min(0)-.03, P.max(0)+.03; nr = {v for v in bm.verts if v not in ts and all(lo[i] < v.co[i] < hi[i] for i in range(3)) and kd.find(v.co)[2] < .015}
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.verts[0] in nr and e.verts[1] in nr], cuts=2, use_grid_fill=True); bm.to_mesh(me); bm.free(); me.update()
        c, n = _co(me), _no(me); mi = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', mi); lt = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('loop_total', lt); vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi); th = np.zeros(len(c), bool); th[vi[np.isin(np.repeat(mi, lt), list(k))]] = True
        r = np.nonzero(~th & ((c > lo) & (c < hi)).all(1))[0]; d = np.full(len(c), 1.); d[r] = [kd.find(c[i])[2] for i in r]; w = np.exp(-(d/.0050)**2); pk = np.exp(-((d-.0085)/.0045)**2)*_vn(c, 420, 3); c -= n*(.0021*w+.00055*pk)[:, None]
        c[th] -= .0009*_near(n, c, th, me)[:, :]; _set(me, c); _attr(me, 'cd_seam', np.clip(w+.45*np.exp(-(d/.013)**2), 0, 1))
def _near(n, c, th, me):
    """render script"""
    q = c[th]; a = np.zeros_like(q); up = q[:, 2] < .64; a[up, 2] = 1; a[~up, 1] = -1; return a
def _nz(s):
    x = s.n('SeparateXYZ'); s.put(x.inputs[0], s.n('NewGeometry').outputs['Normal']); return x.outputs[2]
def _bevels():
    for n in ['INT_BODY_PILLARS', 'INT_BODY_BELTS', 'INT_BODY_PAPERS']+[f'INT_DOOR_{d}_{k}' for d in DOORS for k in ('FRAME', 'SEAL')]:
        o = D.objects.get(n)
        if not o or o.modifiers.get('cd'): continue
        b = o.modifiers.new('cd', 'BEVEL'); b.limit_method = 'ANGLE'; b.angle_limit = math.radians(38); b.width = .0006 if n.endswith(('BELTS', 'PAPERS')) else .0032; b.segments = 2 if n.endswith(('BELTS', 'PAPERS')) else 3; b.use_clamp_overlap = True; b.harden_normals = False

def _sit(c, n, x, yc, yb, zb, d_seat, d_back, w=.17, seed=0.):
    """render script"""
    dx = (c[:, 0]-x)/w; near = np.exp(-np.clip(np.abs(dx)-1.1, 0, None)**2*9)
    top = np.clip((n[:, 2]-.25)/.4, 0, 1)*(c[:, 2] < .66)*(c[:, 2] > .46); face = np.clip((-n[:, 1]-.2)/.4, 0, 1)*(c[:, 2] > .60)*(c[:, 2] < 1.02)*(c[:, 1] > yb-.16)*(c[:, 1] < yb+.16)
    dy = (c[:, 1]-yc)/.16; r2 = dx*dx+dy*dy; th = np.arctan2(dy, dx); r = np.sqrt(r2); ring = np.exp(-((r-1.05)/.38)**2)
    c[:, 2] -= top*(d_seat*np.exp(-r2*1.0)-.0016*(d_seat/.016)*ring*np.sin(th*11+2.2*np.sin(th*4+seed)+seed)*(.6+.4*np.sin(th*3+seed)))
    dz = (c[:, 2]-zb)/.17; q2 = dx*dx+dz*dz; q = np.sqrt(q2); tb = np.arctan2(dz, dx); rb = np.exp(-((q-1.0)/.36)**2)
    c[:, 1] += face*(d_back*np.exp(-q2)-.0013*(d_back/.016)*rb*np.sin(tb*9+1.8*np.sin(tb*3+seed)+seed))
    low = np.exp(-((c[:, 2]-.665)/.035)**2)
    c[:, 1] += face*near*low*.0016*np.sin(c[:, 2]*620+3*np.sin(c[:, 0]*24+seed))
    return np.clip(top*np.exp(-r2*.55)+face*np.exp(-q2*.5)+.5*ring*top+.5*face*near*low, 0, 1)
def _seats(front, rear):
    for name, who in ((SEATS[0], [(.44, -.25, .0, .80, .017, .017, 1.), (-.44, -.25, .0, .80, .008, .009, 2.)] if front else []), (SEATS[1], [(-.43, .78, 1.05, .83, .025, .020, 3.), (.43, .78, 1.05, .83, .005, .004, 4.)] if rear else [])):
        me = D.objects[name].data
        if me.attributes.get('cd_use'): continue
        c, n = _co(me), _no(me); u = np.zeros(len(c)); base = [1., .5] if name == SEATS[0] else [1., .4]
        for (x, yc, yb, zb, a, b, sd), k in zip(who, base): u = np.maximum(u, k*_sit(c, n, x, yc, yb, zb, a, b, seed=sd))
        _set(me, c); _attr(me, 'cd_use', np.maximum(u, .10))
    for name in SEATS[2:]:
        me = D.objects[name].data; c = _co(me); _attr(me, 'cd_use', .35+.3*np.clip(_no(me)[:, 2], 0, 1))

def _cloth(name, col, sheen=.5, tw=1500., rough=.9):
    s = N(name); tc = s.tc(); w = s.n('TexWave', wave_profile='SIN', bands_direction='DIAGONAL'); s.put(w.inputs['Vector'], tc); w.inputs['Scale'].default_value = tw/6.28; w.inputs['Distortion'].default_value = .6
    wl = s.scan('wool_c.jpg', .16); n = s.bump(w.outputs['Fac'], .0002, .25); n = s.bump(wl, .0011, .9, n); n = s.bump(s.noise(900, 2), .0006, .5, n); lint = s.step(s.noise(1500, 1), .74, .80); c = s.mixc(s.step(wl, .35, .75), tuple(x*.45 for x in col), tuple(x*2.1 for x in col)); c = s.mixc(s.mul(lint, .35), c, (.30, .29, .28))
    return s.end(s.princ(Base_Color=c, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Normal=n).outputs[0])
def _hide(name, col, rough=.38, edge=(.16, .10, .06), scale=1.):
    """render script"""
    s = N(name); tc = s.tc(); ed = s.step(s.attr('cd_edge'), .05, .5); c1 = s.cracks(210*scale, s.scale(s.warp(tc, 60, .012), (1, 1, 1)), .12); g = s.cracks(900, tc, .35); pn = s.noise(30, 4)
    n = s.bump(s.scan('leather_h.png', .17), .0005, .7); n = s.bump(s.scan('crease_h.png', .12), .0016, .85, n); n = s.bump(c1, .0005, s.mul(s.step(pn, .4, .65), .4), n); c = s.mixc(s.mul(ed, .55), col, edge); c = s.mixc(s.mul(s.step(pn, .5, .8), .35), c, tuple(x*1.8 for x in col))
    return s.end(s.princ(Base_Color=c, Roughness=s.add(rough, s.mul(ed, -.1), s.mul(pn, .16)), Coat_Weight=.15, Coat_Roughness=.3, Normal=n).outputs[0])
def _paper(name, f, rough=.6, thin=.0):
    s = N(name); c = s.img(f, s.tc('UV')); n = s.bump(s.noise(260, 3), .0004, .35); n = s.bump(s.noise(38, 3), .0022, .30, n); return s.end(s.princ(Base_Color=s.mixc(1., c, (.80, .80, .78), 'MULTIPLY'), Roughness=rough, Normal=n).outputs[0])
def _cello():
    s = N('CD_玻璃纸'); n = s.bump(s.noise(300, 3), .0007, .55); f = s.n('Fresnel'); f.inputs[0].default_value = 1.5; s.put(f.inputs['Normal'], n); g = s.n('BsdfAnisotropic'); g.inputs['Roughness'].default_value = .08; s.put(g.inputs['Normal'], n); t = s.n('BsdfTransparent'); t.inputs[0].default_value = (.965, .975, .98, 1)
    return s.end(s.mixs(s.m_('ADD', s.mul(f.outputs[0], 1.3), .04, clamp=True), t.outputs[0], g.outputs[0]))
def _mint_mesh(mat, seed):
    """render script"""
    r = np.random.default_rng(seed); K = 56; prof = [(.0025, .0042), (.0055, .0041), (.0082, .0037), (.0096, .0028), (.0101, .0012), (.0101, -.0012), (.0096, -.0028), (.0080, -.0036), (.003, -.0037)]; th = np.linspace(0, 2*math.pi, K, endpoint=False); P = []
    for a, z in prof:
        q = a*(1-(.05*np.exp(-((th-r.random()*6)/.13)**2)+.03*np.exp(-((th-r.random()*6)/.10)**2))*(a > .009)); P += list(zip(q*np.cos(th), q*np.sin(th), np.full(K, z)))
    F = _grid(len(prof), K, True); F = [f[::-1] for f in F]; F += [tuple(range(K)), tuple(range((len(prof)-1)*K, len(prof)*K))[::-1]]; P = np.array(P); P = P+_vn(P, 700, seed)[:, None]*.00006
    return _mesh('mint', P, F, [mat])
def _mints(cel):
    s = N('CD_薄荷'); sp = s.step(s.noise(1400, 2), .60, .72); pm = s.princ(Base_Color=s.mixc(s.mul(sp, .25), (.80, .81, .80), (.62, .66, .66)), Roughness=s.add(.42, s.mul(sp, .3)), Subsurface_Weight=.35, Subsurface_Scale=.003, Normal=s.bump(s.noise(1100, 3), .00022, .6)); pm.inputs['Subsurface Radius'].default_value = (1, .9, .8); mat = s.end(pm.outputs[0])
    B = V((.0, 0, 0)); z = .6075+.0038
    for i, (x, y, dz, rx, ry) in enumerate(((-.040, -.620, 0, 1, -2), (-.052, -.602, 0, -1, 2), (-.036, -.6045, .0062, 24, 14), (-.0245, -.6115, .0002, 0, 1))): _obj(f'CD_薄荷{i}', _mint_mesh(mat, 40+i), m=Matrix.Translation((x, y, z+dz)) @ Euler((math.radians(rx), math.radians(ry), i*1.3)).to_matrix().to_4x4())
    def wrap(name, seed, size, pos, rz):
        n = 46; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij'); u, v = u.ravel(), v.ravel(); pin = .52+.48*np.exp(-((np.abs(u)-.62)/.16)**2*-1); neck = 1-.60*np.exp(-((np.abs(u)-.60)/.13)**2); P = np.stack([u*size*.92, v*size*.62*neck, np.zeros(n*n)], 1)
        Q = np.stack([u*3, v*3, np.full(n*n, seed*1.7)], 1); fold = np.abs(_vn(Q, 1.1, seed))*.0042+np.abs(_vn(Q, 2.6, seed+1))*.0018; fan = .0016*np.sin(v*16+seed)*np.exp(-((np.abs(u)-.62)/.25)**2); cup = .004*np.exp(-((u/.4)**2))*(v*v); P[:, 2] = fold+fan+cup+.0004; P[:, 0] += .001*_vn(Q, 2, seed+2); P[:, 1] += .0012*_vn(Q, 2, seed+3)
        o = _obj(name, _mesh(name, P, _grid(n, n), [cel]), m=Matrix.Translation(pos) @ Matrix.Rotation(rz, 4, 'Z')); return o
    wrap('CD_糖纸1', 1, .026, (-.044, -.650+.012, .6075), .5); wrap('CD_糖纸2', 2, .025, (-.075, -.598, .6065), 1.9)
def _map():
    cov, sh = _paper('CD_地图封面', 'map_cover.jpg', .45), _paper('CD_地图内页', 'map_sheet.jpg', .7); ed = N('CD_地图纸边'); z = ed.n('SeparateXYZ'); ed.put(z.inputs[0], ed.tc()); wv = ed.m_('FRACT', ed.mul(z.outputs[2], 1500)); ed.end(ed.princ(Base_Color=ed.mixc(ed.step(wv, .55, .75), (.66, .63, .56), (.16, .15, .13)), Roughness=.8).outputs[0])
    W, H = .054, .118; nx, ny = 15, 31; T = []; layers = 5; P = []; F = []; mi = []; uv = []
    def leaf(z0, m, lift, sx, sy, thick=.0011, rot=0.):
        """render script"""
        b = len(P); u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing='ij'); u, v = u.ravel(), v.ravel(); x, y = u*W+sx, v*H+sy; c = np.clip((u+v-1.25)/.75, 0, 1); zt = z0+lift*np.clip((u+1)/2, 0, 1)**2+c*c*.012+.0006*_vn(np.stack([x, y, x*0+z0], 1), 40, z0*999)
        cr, sr = math.cos(rot), math.sin(rot); X, Y = x*cr-y*sr, x*sr+y*cr
        for k, dz in ((0, thick), (1, 0.)):
            P.extend(np.stack([X, Y, zt+dz], 1).tolist()); uv.extend(np.stack([(u+1)/2, (v+1)/2], 1).tolist())
        g = _grid(nx, ny); F.extend([tuple(b+i for i in f)[::-1] for f in g]); mi.extend([m]*len(g)); F.extend([tuple(b+nx*ny+i for i in f) for f in g]); mi.extend([1]*len(g))
        ring = [i*ny for i in range(nx)]+[(nx-1)*ny+j for j in range(1, ny)]+[i*ny+ny-1 for i in range(nx-2, -1, -1)]+[j for j in range(ny-2, 0, -1)]
        for a, q in zip(ring, ring[1:]+ring[:1]): F.append((b+a, b+q, b+nx*ny+q, b+nx*ny+a)); mi.append(2)
    for i in range(layers): leaf(.0002+i*.0021, 0 if i == layers-1 else 1, .0006*i, .0009*math.sin(i*2.3), .0011*math.cos(i*3.1), rot=.006*math.sin(i*1.9))
    return _mesh('map', P, F, [cov, sh, ed.m], uv, mi)
def _ticket():
    n, w = 40, 9; t = np.linspace(0, 1, n); L = .100; ang = np.radians(12+58*np.clip((t-.12)/.88, 0, 1)**.8); y = np.concatenate([[0], np.cumsum(np.cos(ang[:-1]))])*L/n; z = np.concatenate([[0], np.cumsum(np.sin(ang[:-1]))])*L/n
    u = np.linspace(-1, 1, w); P = [(-.0255*a, y[i]+.0016*a*a*t[i], z[i]) for i in range(n) for a in u]; uv = [((a+1)/2, t[i]) for i in range(n) for a in u]
    return _mesh('ticket', P, _grid(n, w), [_paper('CD_停车票', 'ticket.jpg', .55)], uv)
def _cap():
    """render script"""
    wool = _cloth('CD_帽呢', (.013, .013, .016)); band = _cloth('CD_帽带', (.006, .006, .007), .8, 700., .8); s = N('CD_漆皮'); pat = s.end(s.princ(Base_Color=(.004, .004, .005), Roughness=s.add(.10, s.mul(s.step(s.noise(40, 4), .5, .8), .16)), Coat_Weight=1., Coat_Roughness=.04, Normal=s.bump(s.noise(55, 2), .0015, .15)).outputs[0]); s = N('CD_帽扣'); gold = s.end(s.princ(Base_Color=(.62, .50, .27), Metallic=1., Roughness=.24).outputs[0]); cord = _cloth('CD_帽绳', (.010, .010, .011), .3, 2600., .6)
    K = 128; th = np.linspace(0, 2*math.pi, K, endpoint=False); fr = np.clip(np.cos(th), -1, 1)
    prof = [(.90, -.0, 0), (.97, -.002, 0), (1., .001, 0), (1.006, .012, 0), (1.006, .034, 0), (1.0, .040, 0), (1.004, .0415, 1), (1.05, .047, 1), (1.14, .058, 1), (1.23, .070, 1), (1.285, .078, 1), (1.30, .0815, 1), (1.312, .0835, 1), (1.306, .0865, 1), (1.285, .0875, 1), (1.22, .0870, 1), (1.05, .0862, 1), (.8, .0862, 1), (.5, .0868, 1), (.22, .0872, 1), (.02, .0874, 1)]
    P = []; mi = []
    for q, z, m in prof:
        k = np.clip((z-.04)/.045, 0, 1); e = q; P.append(np.stack([.098*e*np.cos(th)*(1+.02*k*fr), .080*e*np.sin(th)*(1+.03*k), z*(1+k*(.16*fr+.02))+k*.0], 1)); mi.append(m)
    P = np.concatenate(P); k = np.clip((P[:, 2]-.05)/.04, 0, 1); P[:, 2] += k*(.0022*_vn(P, 26, 2)-.004*np.exp(-((P[:, 0]+.02)/.05)**2-((P[:, 1]-.02)/.05)**2)); P[:, 1] += k*.0016*_vn(P, 34, 5); P[:, 0] += k*.0016*_vn(P, 34, 6)
    F = [f[::-1] for f in _grid(len(prof), K, True)]; M = [0 if mi[i+1] else 1 for i in range(len(prof)-1) for _ in range(K)]; b = len(P); PP = [P]

    A, R = 41, 13; a = np.linspace(-1.02, 1.02, A); r = np.linspace(0, 1, R)
    for side in (0, -.0022):
        q = [];
        for i in range(A):
            wd = .050*max(0, math.cos(a[i]/1.02*math.pi/2))**.55
            for j in range(R): d = r[j]*wd; q.append((.0985*math.cos(a[i])+d*math.cos(a[i]*.55), .0805*math.sin(a[i])+d*math.sin(a[i]*.55), .006-d*.52-d*d*3.2+side+.0014*math.exp(-((r[j]-.95)/.05)**2)*(side == 0)))
        g = [tuple(b+x for x in f) for f in _grid(A, R)]; F += g if side == 0 else [f[::-1] for f in g]; M += [2]*len(g); PP.append(np.array(q)); b += len(q)
    b0 = b-2*A*R; rim = [i*R+R-1 for i in range(A)]; F += [(b0+x, b0+A*R+x, b0+A*R+y, b0+y) for x, y in zip(rim, rim[1:])]; M += [2]*(A-1)
    def tube(pts, rad, m, K2=10, close=False):
        nonlocal b
        pts = np.asarray(pts, float); n = len(pts); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; up = np.array([0, 0, 1.]); sd = np.cross(t, up); sd /= np.linalg.norm(sd, axis=1)[:, None]; u2 = np.cross(sd, t); p = np.linspace(0, 2*math.pi, K2, endpoint=False)
        q = (pts[:, None]+rad*(np.cos(p)[None, :, None]*sd[:, None]+np.sin(p)[None, :, None]*u2[:, None])).reshape(-1, 3); g = [tuple(b+x for x in f) for f in _grid(n, K2, True)]; F.extend(g); M.extend([m]*len(g)); PP.append(q); b += len(q)
    ta = np.linspace(-1.12, 1.12, 90); base = np.stack([.1012*np.cos(ta), .0830*np.sin(ta), .0125-.004*np.cos(ta*1.3)], 1)
    for ph in (0, math.pi): tube(base+np.stack([.0016*np.cos(ta*70+ph)*np.cos(ta), .0016*np.cos(ta*70+ph)*np.sin(ta), .0016*np.sin(ta*70+ph)], 1), .0017, 3, 8)
    pi_ = np.linspace(0, 2*math.pi, 129); tube(np.stack([.098*1.312*np.cos(pi_)*(1+.02*np.cos(pi_)), .080*1.312*1.03*np.sin(pi_), .0838*(1.02+.16*np.cos(pi_))], 1), .0013, 0, 6)
    for sg in (-1, 1):
        c = np.array([.1010*math.cos(1.13), sg*.0835*math.sin(1.13), .013]); ax = np.array([math.cos(1.13), sg*math.sin(1.13), 0.]); s1 = np.cross(ax, [0, 0, 1.]); rows = [(0, .0072), (.0018, .0074), (.0032, .0062), (.0041, .0040), (.0045, .0005)]
        q = [c+ax*h+rr*(math.cos(x)*s1+math.sin(x)*np.array([0, 0, 1.])) for h, rr in rows for x in np.linspace(0, 2*math.pi, 24, endpoint=False)]; g = [tuple(b+x for x in f) for f in _grid(5, 24, True)]; g = g if sg > 0 else [f[::-1] for f in g]; F += g; M += [4]*len(g); PP.append(np.array(q)); b += len(q)
    me = _mesh('cap', np.concatenate(PP), F, [wool, band, pat, cord, gold], None, M); return me
def _gloves(tree):
    """render script"""
    z = np.load(os.path.join(SCAN, 'gloves.npz')); c, idx, n = z['co'].astype(float), z['idx'], z['n']; F = np.split(idx, np.cumsum(n)[:-1]); mat = _hide('CD_手套皮', (.034, .018, .010)); me = _mesh('gloves', c, F, [mat]); c = c-np.array([c[:, 0].mean(), c[:, 1].mean(), c[:, 2].min()]); c[:, 2] *= .80; c[:, :2] *= .92
    R = np.array(Matrix.Rotation(math.radians(-116), 3, 'Z')); w = c@R.T+np.array((-.345, -.400, 0)); gx, gy = np.linspace(w[:, 0].min(), w[:, 0].max(), 16), np.linspace(w[:, 1].min(), w[:, 1].max(), 16); G = np.array([[max(_drop(tree, a, b, .55), .50) for b in gy] for a in gx]); fx = np.clip((w[:, 0]-gx[0])/(gx[1]-gx[0]), 0, 14.999); fy = np.clip((w[:, 1]-gy[0])/(gy[1]-gy[0]), 0, 14.999); a, b = fx.astype(int), fy.astype(int); fx, fy = fx-a, fy-b
    w[:, 2] += G[a, b]*(1-fx)*(1-fy)+G[a+1, b]*fx*(1-fy)+G[a, b+1]*(1-fx)*fy+G[a+1, b+1]*fx*fy-.0005; _set(me, w); o = _obj('CD_手套', me); _curv(o.name, 1); x = o.modifiers.new('cd', 'SUBSURF'); x.levels = 0; x.render_levels = 2; return o
def _drop(tree, x, y, z=.55, top=.70):
    h = tree.ray_cast(V((x, y, top)), V((0, 0, -1))); return h[0].z if h[0] else z
def _seatfit(tree, x, y, sx, sy):
    """render script"""
    P = [V((x+a, y+b, _drop(tree, x+a, y+b))) for a, b in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))]; n = (P[2]-P[0]).cross(P[3]-P[1]).normalized(); c = sum(P, V())/4; return Matrix.Translation(c) @ V((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()
def _rosary():
    o = D.objects.get('INT_BODY_ROSARY')
    if not o or 'cd' in o: return
    o['cd'] = 1; o.data = o.data.copy(); s = N('CD_念珠木'); tc = s.tc(); g = s.noise(260, 4, s.scale(tc, (1, 1, .25))); c = s.mixc(s.step(g, .35, .7), (.030, .012, .006), (.115, .048, .020)); wood = s.end(s.princ(Base_Color=c, Roughness=s.add(.24, s.mul(s.noise(120, 2), .2)), Coat_Weight=.35, Coat_Roughness=.12, Normal=s.bump(g, .0003, .5)).outputs[0])
    s = N('CD_旧银'); t = s.step(s.noise(420, 4), .38, .66); sil = s.end(s.princ(Base_Color=s.mixc(t, (.11, .10, .09), (.70, .69, .66)), Metallic=1., Roughness=s.add(.42, s.mul(t, -.18))).outputs[0])
    for i, m in enumerate(o.data.materials): o.data.materials[i] = wood if m and m.name.startswith('LI_coffee') else sil

def _foggroup():
    g = D.node_groups.get('CD_FOG')
    if g: return g
    g = D.node_groups.new('CD_FOG', 'ShaderNodeTree'); g.interface.new_socket('fog', in_out='OUTPUT', socket_type='NodeSocketFloat'); v = g.nodes.new('ShaderNodeValue'); v.name = 'FOG'; o = g.nodes.new('NodeGroupOutput'); g.links.new(v.outputs[0], o.inputs[0]); return g
def key_fog(pairs, interp='BEZIER'):
    """render script"""
    g = _foggroup(); s = g.nodes['FOG'].outputs[0]
    for t, v in pairs: s.default_value = v; s.keyframe_insert('default_value', frame=t*30+1)
    for la in g.animation_data.action.layers:
        for st in la.strips:
            cb = st.channelbag(g.animation_data.action_slot)
            for c in (cb.fcurves if cb else []):
                for k in c.keyframe_points: k.interpolation = interp
def _film(name, off, parent, prints, frost, refl=.75):
    """render script"""
    import bmesh
    src = D.objects[name]; bm = bmesh.new(); bm.from_mesh(src.data); M = _REST[parent] @ src.matrix_parent_inverse @ src.matrix_basis if parent != 'LINCOLN_BODY' else src.matrix_basis; bm.transform(M)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5 if name == 'L_风挡' else 9, use_grid_fill=True); me = D.meshes.new(name+'_气'); bd = np.array([v.co[:] for v in bm.verts if v.is_boundary]); bm.to_mesh(me); bm.free(); c = _co(me); d = np.full(len(c), 9.)
    for i in range(0, len(bd), 256): d = np.minimum(d, np.sqrt(((c[:, None]-bd[None, i:i+256])**2).sum(2)).min(1))
    _attr(me, 'cd_rim', d); ax = 0 if name == 'L_风挡' or name == 'L_后窗' else 1; lo, hi = c.min(0), c.max(0); _attr(me, 'cd_low', (c[:, 2]-lo[2])/(hi[2]-lo[2])); corner = np.minimum(c[:, ax]-lo[ax], hi[ax]-c[:, ax]); _attr(me, 'cd_side', corner); _set(me, off(c)); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.clear()
    s = N(name+'_气'); g = s.n('Group'); g.node_tree = _foggroup(); F = g.outputs[0]; tc = s.tc(); rim, low, side = s.attr('cd_rim'), s.attr('cd_low'), s.attr('cd_side'); n1, n2 = s.noise(5.5, 5), s.noise(48, 4); mask = None
    P = s.n('SeparateXYZ'); s.put(P.inputs[0], tc); a, b = P.outputs[ax], P.outputs[2]
    for f, (ca, cb), size, ang, k in prints:
        w, h = size; x = s.add(a, -ca); y = s.add(b, -cb); cs, sn = math.cos(ang), math.sin(ang); u = s.add(s.mul(s.add(s.mul(x, cs), s.mul(y, sn)), 1/w), .5); v = s.add(s.mul(s.add(s.mul(x, -sn), s.mul(y, cs)), 1/h), .5); q = s.n('CombineXYZ'); s.put(q.inputs[0], u).put(q.inputs[1], v); t = s.mul(s.img(f, q.outputs[0], True, True), k); mask = t if mask is None else s.m_('MAXIMUM', mask, t)
    mask = mask if mask is not None else 0.

    front = s.add(s.mul(low, .55), s.mul(s.step(rim, 0., .16), .30), s.mul(n1, .42)); dens = s.step(s.m_('SUBTRACT', s.mul(F, 1.55), front), -.32, .28); dens = s.mul(dens, s.add(.80, s.mul(n2, .34)), s.step(F, 0., .12))
    sm = s.scan('smear.jpg', .55, v=s.warp(tc, 2.2, .16)); gm = s.scan('grime.jpg', .48); haze = s.add(s.mul(s.step(n1, .35, .75), sm, .040), s.mul(s.step(gm, .14, .7), .050)); grease = s.mul(mask, .085)
    alpha = s.m_('MAXIMUM', s.mul(dens, s.add(.80, s.mul(sm, .10)), s.m_('SUBTRACT', 1., s.mul(mask, .88))), s.add(haze, grease))
    if name == 'L_风挡':
        cov = None; arcs = None
        for piv, r1, r0 in (((.12, -1.09, 1.03), .585, .14), ((-.70, -1.08, 1.03), .575, .14)):
            q = s.n('VectorMath', operation='DISTANCE'); s.put(q.inputs[0], tc); q.inputs[1].default_value = piv; r = s.add(q.outputs['Value'], s.mul(s.add(s.noise(7, 2), -.5), .008)); edge = s.mul(s.step(r, r1-.030, r1), s.step(r, r1+.016, r1+.002)); inn = s.step(r, r1+.004, r1-.004); rg = s.n('CombineXYZ'); s.put(rg.inputs[0], s.mul(r, 1.)); ring = s.mul(s.step(s.noise(330, 3, rg.outputs[0], .7), .54, .72), inn, s.step(n1, .30, .62)); a_ = s.add(s.mul(edge, s.step(n2, .25, .62), .22), s.mul(ring, .055)); arcs = a_ if arcs is None else s.m_('MAXIMUM', arcs, a_); cov = inn if cov is None else s.m_('MAXIMUM', cov, inn)
        salt = s.mul(s.m_('SUBTRACT', 1., cov), s.add(.045, s.mul(s.step(s.add(n2, s.mul(gm, .5)), .45, .85), .13))); alpha = s.m_('MAXIMUM', alpha, s.add(arcs, salt))
    fz = 0.
    if frost:
        reach = s.add(s.step(side, .16, .0, .010, .045), s.mul(s.step(low, .30, .0), .010)); cr = s.cracks(95, s.warp(tc, 26, .05), .34); fern = s.add(s.mul(s.m_('SUBTRACT', 1., cr), .6), s.mul(s.noise(240, 4, None, .7), .7)); e = s.m_('DIVIDE', rim, s.add(reach, s.mul(s.add(n2, -.5), .05))); fz = s.mul(s.step(s.add(fern, s.mul(s.m_('SUBTRACT', 1., e, clamp=True), 1.1)), .92, 1.35), s.step(e, 1.3, .75)); alpha = s.m_('MAXIMUM', alpha, s.mul(fz, .80*frost))
    df, tl = s.n('BsdfDiffuse'), s.n('BsdfTranslucent'); col = s.mixc(fz, (.62, .68, .73), (.84, .89, .94)); s.put(df.inputs[0], col).put(tl.inputs[0], col); nb = s.bump(s.noise(700, 2), .0006, .6); s.put(df.inputs['Normal'], nb); tr = s.n('BsdfTransparent'); body = s.mixs(s.m_('MINIMUM', alpha, .96), tr.outputs[0], s.mixs(.62, df.outputs[0], tl.outputs[0])); fr = s.n('Fresnel'); fr.inputs[0].default_value = 1.5; gl = s.n('BsdfAnisotropic'); s.put(gl.inputs['Roughness'], s.add(.012, s.mul(sm, .035))); gl.inputs[0].default_value = (.92, .97, 1., 1); s.put(gl.inputs['Normal'], s.bump(s.noise(3.2, 1), .004, .10))
    me.materials.append(s.end(s.mixs(s.mul(fr.outputs[0], s.m_('SUBTRACT', 1., s.mul(alpha, .9)), refl), body, gl.outputs[0])))
    o = _obj('CD_气_'+name, me, parent); o.visible_shadow = False; o.visible_diffuse = False; return o
def _beads(name, parent, sg, n, seed):
    """render script"""
    r = np.random.default_rng(seed); src = D.objects[name]; M = _REST[parent] @ src.matrix_parent_inverse @ src.matrix_basis; me = src.data; c = np.array([M @ V(v) for v in _co(me)]); me.calc_loop_triangles(); T = np.array([t.vertices[:] for t in me.loop_triangles]); A, B, C = c[T[:, 0]], c[T[:, 1]], c[T[:, 2]]; nn = np.cross(B-A, C-A); ar = np.linalg.norm(nn, axis=1); keep = np.abs(nn[:, 0])/np.maximum(ar, 1e-9) > .5; p = ar*keep; p /= p.sum(); i = r.choice(len(T), n, p=p); a, b = r.random(n), r.random(n); f = a+b > 1; a[f], b[f] = 1-a[f], 1-b[f]
    pos = A[i]+a[:, None]*(B-A)[i]+b[:, None]*(C-A)[i]; no = nn[i]/ar[i][:, None]; no *= (np.sign(no[:, 0])*sg)[:, None]; K, R = 9, 4; rad = .0006+.0021*r.random(n)**3.2; th = np.linspace(0, 2*math.pi, K, endpoint=False); t1 = np.cross(no, [0, 1., 0]); t1 /= np.linalg.norm(t1, axis=1)[:, None]; t2 = np.cross(no, t1); P = []; F = []
    lp = np.linspace(0, math.pi/2*.96, R); sag = 1+.5*r.random(n)
    for k in range(n):
        q = [pos[k]+rad[k]*(math.cos(x)*(math.cos(y)*t1[k]*sag[k]+math.sin(y)*t2[k]))+no[k]*(rad[k]*.55*math.sin(x)+.0004) for x in lp for y in th]; b0 = len(P); P += q; F += [tuple(b0+x for x in g) for g in _grid(R, K, True)]+[tuple(b0+(R-1)*K+j for j in range(K))]
    o = _obj('CD_水珠_'+name, _mesh('beads', P, F, [D.materials['L_水珠']]), parent); o.visible_shadow = False
    low = c[c[:, 2] < c[:, 2].min()+.03]; y0, y1 = low[:, 1].min()+.02, low[:, 1].max()-.02; m = 90; ys = np.linspace(y0, y1, m); xs = np.interp(ys, *(lambda z: (z[:, 1], z[:, 0]))(low[np.argsort(low[:, 1])])); zs = np.interp(ys, *(lambda z: (z[:, 1], z[:, 2]))(low[np.argsort(low[:, 1])])); h = np.clip(.011+.007*_vn(np.stack([ys, ys*0, ys*0], 1), 26, seed)+.003*_vn(np.stack([ys, ys*0, ys*0], 1), 90, seed+1), .002, .03)*np.clip(np.minimum(ys-y0, y1-ys)/.05, .1, 1); S = 9; ph = np.linspace(0, math.pi/2, S)
    P = np.array([(xs[i]+sg*(.0012+h[i]*1.25*math.cos(x)), ys[i], zs[i]-.004+h[i]*1.4*math.sin(x)) for i in range(m) for x in ph]); P += _vn(P, 160, seed)[:, None]*np.array([sg*.0012, 0, .0010]); g = _grid(m, S); _obj('CD_窗沿雪_'+name, _mesh('sill', P, g if sg < 0 else [x[::-1] for x in g], [D.materials['L_雪']]), parent)

def _lights(beam):
    for n, k in (('LI_gauge', 1.25), ('LI_radio', 1.3), ('LI_climate', 1.3)):
        m = D.materials.get(n)
        if m and 'cd_glow' not in m: e = N(mat=m).bsdf().inputs['Emission Strength']; m['cd_glow'] = 1; e.default_value *= k
    d = D.objects.get('L_INT_DASH')
    if d: d.data.energy = .05
    l = D.lights.new('CD_探照', 'SPOT'); l.energy = 420*beam; l.color = (.74, .90, 1.); l.spot_size = math.radians(19); l.spot_blend = .55; l.shadow_soft_size = .16; a, b = V((-2.6, -5.2, 3.5)), V((.02, -.28, .86)); o = D.objects.new('CD_探照', l); _link(o, m=Matrix.Translation(a) @ (b-a).to_track_quat('-Z', 'Y').to_matrix().to_4x4()); o.hide_render = beam <= 0
    g = D.lights.new('CD_仪表光', 'AREA'); g.energy = .035; g.color = (.42, 1., .78); g.shape = 'RECTANGLE'; g.size = .34; g.size_y = .05; q = D.objects.new('CD_仪表光', g); a, b = V((.40, -.735, .90)), V((.42, -.1, .95)); _link(q, m=Matrix.Translation(a) @ (b-a).to_track_quat('-Z', 'Y').to_matrix().to_4x4()); q.visible_camera = False; q.visible_glossy = False
    return o, q

def apply(front=True, rear=True, fog=.05, **kw):
    """render script"""
    return dress(front, rear, fog, **{'beam': 0., 'lights': False, **kw})
def dress(front=True, rear=True, fog=.0, beam=1., props=('ticket',), mints=False, glass=True, frost=1., rear_dent=True, lights=True, wet=True, reflect=.75):
    """render script"""
    if D.collections.get('车内细节'): raise RuntimeError('car_dress.dress() was already called')
    _rest(); _col(); out = {}
    for n in list(SEATS)+['INT_BODY_DASH', 'INT_BODY_STACK', 'INT_BODY_COLUMN', 'GLOVEBOX', 'STEERING', 'INT_BODY_DASH_WOOD', 'INT_BODY_PILLARS']+[f'INT_DOOR_{d}_PANEL' for d in DOORS]:
        if n in D.objects: _curv(n)
    _seams(); [_curv(n, force=True) for n in SEATS[:2]]; _seats(front, rear and rear_dent); _tune(); _bevels(); _rosary()
    if front:
        t = _tree('INT_BODY_SEATS_FRONT'); props = ('cap', 'gloves', 'map', 'ticket') if props is True else tuple(props or ())
        if mints: _mints(_cello())
        if 'cap' in props: out['cap'] = _obj('CD_司机帽', _cap(), m=Matrix.Translation((0, 0, .003)) @ _seatfit(t, -.475, -.205, .07, .07) @ Matrix.Rotation(math.radians(-38), 4, 'Z') @ Matrix.Rotation(math.radians(2), 4, 'X'))
        if 'gloves' in props: out['gloves'] = _gloves(t)
        if 'map' in props: out['map'] = _obj('CD_路线图', _map(), m=Matrix.Translation((0, 0, .0015)) @ _seatfit(t, .01, -.335, .045, .09) @ Matrix.Rotation(math.radians(14), 4, 'Z'))
        if 'ticket' in props: out['ticket'] = _obj('CD_停车票', _ticket(), m=Matrix.Translation((-.083, -.757, .9105)) @ Matrix.Rotation(math.radians(3), 4, 'Y'))
    if glass:
        G = out['glass'] = {}; ins = np.array([0, .6, -.8])*.0045
        if front: G['风挡'] = _film('L_风挡', lambda c: c+ins, 'LINCOLN_BODY', [('swipe.png', (.40, 1.235), (.42, .15), .12, .8), ('hand.jpg', (-.47, 1.17), (.20, .20), .35, .55)], frost, reflect)
        for d in DOORS:
            if (d[0] == 'F' and not front) or (d[0] == 'R' and not rear): continue
            sg = 1 if d[1] == 'L' else -1; pr = {'FL': [('swipe.png', (-.30, 1.13), (.30, .12), -.2, .7)], 'FR': [('hand.jpg', (-.22, 1.155), (.19, .19), -.25, .8)], 'RL': [], 'RR': [('hand.jpg', (.62, 1.165), (.185, .185), .3, .9)]}[d]
            G[d] = _film('L_玻璃_'+d, lambda c, sg=sg: c+np.array([-sg*.0045, 0, -.001]), 'DOOR_'+d, pr, frost, reflect)
            if wet: _beads('L_玻璃_'+d, 'DOOR_'+d, sg, 420, 60+DOORS.index(d))
        if rear: G['后窗'] = _film('L_后窗', lambda c: c+np.array([0, -.003, -.004]), 'LINCOLN_BODY', [], frost)
    _foggroup().nodes['FOG'].outputs[0].default_value = fog; out['fog'] = _foggroup().nodes['FOG'].outputs[0]
    if lights: out['beam'], out['gauge'] = _lights(beam)
    for m in D.materials:
        if m.node_tree and ('cd' in m or m.name.startswith('CD_')) and not m.node_tree.nodes.get('LOOK'): x = m.node_tree.nodes.new('NodeReroute'); x.name = 'LOOK'
    return out
