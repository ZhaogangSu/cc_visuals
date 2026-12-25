
"""render script"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector as V, Matrix
D = bpy.data; H, RB, RT, FILL = .092, .0305, .0445, .0845
def _wall(z): return RB + (RT - RB) * z / H
def art():
    if D.images.get('CUP_ART'): return D.images['CUP_ART']
    W, Q = 2048, 1024; im = np.zeros((Q, W, 4), np.float32); im[...] = (.86, .87, .85, 1); B = np.array((.018, .085, .33, 1), np.float32); y, x = np.mgrid[0:Q, 0:W]; v = y / Q; u = x / W
    KEY = np.array([[int(c) for c in r] for r in ('11111110', '10000010', '10111010', '10101010', '10100010', '10111110', '10000000', '11111111')], bool)
    def band(a, b, n):
        m = (v >= a) & (v < b); im[m] = B; p = (b - a) * .16; k = (v >= a + p) & (v < b - p); r = 7 - np.clip(((v - a - p) / (b - a - 2 * p) * 8).astype(int), 0, 7); c = ((u * n * 8) % 8).astype(int); im[k & KEY[r, c]] = (.86, .87, .85, 1)
    band(.76, .93, 21.55); band(.05, .19, 17.6); im[(abs(v - .725) < .006) | (abs(v - .222) < .006)] = B
    for i in range(4):
        c = (i + .5) / 4; d = (u - c + .5) % 1 - .5; X = d * 1.55 * 3.; k = (abs(d) < .055) & (v > .27) & (v < .66); im[k & ((abs(d) / .055 * 3.5) % 1 < .55)] = B; im[(abs(d) < .068) & ((abs(v - .675) < .018) | (abs(v - .255) < .018))] = B
        c = i / 4; d = (u - c + .5) % 1 - .5; X = d * 2.6; Y = (v - .465); R = np.hypot(X, Y); im[(abs(R - .165) < .011)] = B; a = np.arctan2(Y, X); im[(abs(R - .195 - .012 * np.sin(a * 26)) < .010) & (abs(np.cos(a * 13)) > .35)] = B
        for j in range(3): im[(R < .14) & (abs(Y - (j - 1) * .062 - .02 * np.sin(X * 48)) < .013)] = B
    n = np.random.default_rng(5).normal(0, .012, (Q // 4, W // 4)).repeat(4, 0).repeat(4, 1); im[..., :3] = np.clip(im[..., :3] * (1 + n[..., None]), 0, 1)
    i = D.images.new('CUP_ART', W, Q, float_buffer=False); i.colorspace_settings.name = 'sRGB'; s = im.copy(); s[..., :3] = np.where(s[..., :3] < .0031308, s[..., :3] * 12.92, 1.055 * np.maximum(s[..., :3], 1e-6) ** (1 / 2.4) - .055); i.pixels.foreach_set(s.ravel()); i.pack(); return i
def _lathe(P, seg, name, m, root, coll, seam=0., wob=0.):
    """render script"""
    def R_(r, k): a = 6.2831853 * k / seg; d = min(a, 6.2831853 - a) if a > 3 else a; return r + (seam * min(1, max(0, (.17 - a) / .012)) if a < .2 else 0) + wob * (math.sin(a * 2 + .6) + .6 * math.sin(a * 5 + 2) + .35 * math.sin(a * 13 + r * 900))
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UV'); R = [[bm.verts.new((R_(r, k) * math.cos(6.2831853 * k / seg), R_(r, k) * math.sin(6.2831853 * k / seg), z + (wob * .8 * math.sin(6.2831853 * k / seg * 3 + 1) if z > .05 else 0))) for k in range(seg)] for r, z in P]
    for i in range(len(P) - 1):
        for k in range(seg):
            f = bm.faces.new((R[i][k], R[i][(k + 1) % seg], R[i + 1][(k + 1) % seg], R[i + 1][k])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uv].uv = (a / seg, P[b][1] / H)
    me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o = D.objects.new(name, me); coll.objects.link(o); o.parent = root; return o
def _mat(name, c, r): m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m, m.node_tree, b
def cup(coll=None, full=True):
    coll = coll or bpy.context.scene.collection; root = D.objects.new('COFFEE_CUP', None); coll.objects.link(root)
    m, n, b = _mat('CUP_PAPER', (.9, .9, .88), .42); t = n.nodes.new('ShaderNodeTexImage'); t.image = art(); n.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Coat Weight'].default_value = .55; b.inputs['Coat Roughness'].default_value = .2; b.inputs['Coat IOR'].default_value = 1.44; b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Scale'].default_value = .0015
    no = n.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 420; tc = n.nodes.new('ShaderNodeTexCoord'); n.links.new(tc.outputs['Object'], no.inputs['Vector']); bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .0002; n.links.new(no.outputs[0], bp.inputs['Height']); n.links.new(bp.outputs[0], b.inputs['Normal'])
    _lathe([(RB - .004, .0035), (RB - .0012, .0), (RB, .0004), (RB + .0002, .004)] + [(_wall(z), z) for z in np.linspace(.006, H - .001, 14)], 288, 'CUP_WALL', m, root, coll, seam=.00042, wob=.00007)
    w, n, wb = _mat('CUP_WHITE', (.86, .855, .83), .42); L = n.links.new; tc = n.nodes.new('ShaderNodeTexCoord')
    def nz(sc, det, st=None):
        t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; v = tc.outputs['Object']
        if st: mp = n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; mp.inputs['Rotation'].default_value = (.2, .4, .7); L(v, mp.inputs[0]); v = mp.outputs[0]
        L(v, t.inputs['Vector']); return t.outputs[0]
    f1, f2, f3 = nz(2600, 3, (1, .16, .5)), nz(700, 6), nz(55, 4); ad = n.nodes.new('ShaderNodeMath'); L(f1, ad.inputs[0]); L(f2, ad.inputs[1]); bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .00016; L(ad.outputs[0], bp.inputs['Height']); L(bp.outputs[0], wb.inputs['Normal'])
    mr = n.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; [setattr(mr.inputs[q + 1], 'default_value', x) for q, x in enumerate((.56, .70, 0, .5 if full else .06))]; L(f3, mr.inputs[0]); mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.86, .855, .83, 1); mx.inputs[7].default_value = (.44, .27, .13, 1); L(mr.outputs[0], mx.inputs[0]); L(mx.outputs[2], wb.inputs['Base Color']); wb.inputs['Subsurface Weight'].default_value = .3; wb.inputs['Subsurface Scale'].default_value = .0012; wb.inputs['Coat Weight'].default_value = .3; wb.inputs['Coat Roughness'].default_value = .3
    lip = [(_wall(H) + .0014 + .0017 * math.cos(a), H - .0006 + .0017 * math.sin(a)) for a in np.linspace(-2.2, 3.5, 20)]
    _lathe(lip, 288, 'CUP_LIP', w, root, coll, seam=.00030, wob=.00009)
    if not full: _lathe([(_wall(z) - .0006, z) for z in np.linspace(H - .0002, .007, 10)] + [(RB - .001, .0062), (RB * .5, .006), (.0001, .006)], 96, 'CUP_INSIDE', w, root, coll); return root
    _lathe([(_wall(z) - .0006, z) for z in (H - .0002, .088, FILL, .078)], 128, 'CUP_INSIDE', w, root, coll)
    k, n, b = _mat('COFFEE', (.010, .0042, .0018), .015); b.inputs['IOR'].default_value = 1.62; tc = n.nodes.new('ShaderNodeTexCoord'); L = n.links.new
    def M(op, a, b_, c=None):
        x = n.nodes.new('ShaderNodeMath'); x.operation = op
        for i, s in enumerate((a, b_, c)):
            if s is None: continue
            if isinstance(s, (int, float)): x.inputs[i].default_value = s
            else: L(s, x.inputs[i])
        return x.outputs[0]
    ln = n.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(tc.outputs['Object'], ln.inputs[0]); r = ln.outputs['Value']; vs = {}
    for q in ('AMP', 'PHASE'): vs[q] = n.nodes.new('ShaderNodeValue'); vs[q].name = vs[q].label = q; vs[q].outputs[0].default_value = 0
    wv = M('SINE', M('ADD', M('MULTIPLY', r, 820.), vs['PHASE'].outputs[0]), 0); wv2 = M('SINE', M('SUBTRACT', M('MULTIPLY', r, 820.), vs['PHASE'].outputs[0]), 0); damp = M('ADD', .35, M('MULTIPLY', r, 15.)); h = M('MULTIPLY', M('MULTIPLY', M('ADD', wv, M('MULTIPLY', wv2, .45)), vs['AMP'].outputs[0]), damp)
    bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .00022; L(h, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .0405; mr.inputs[2].default_value = .0432; L(r, mr.inputs[0]); mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mr.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (.010, .0042, .0018, 1); mx.inputs[7].default_value = (.11, .045, .014, 1); L(mx.outputs[2], b.inputs['Base Color'])
    R = _wall(FILL) - .0005; s = _lathe([(.00001, 0), (.01, 0), (.02, 0), (.03, 0), (R - .0025, 0), (R - .001, .00025), (R, .0011)], 96, 'COFFEE_SURFACE', k, root, coll); s.location.z = FILL
    bb, _, b = _mat('COFFEE_BUBBLE', (.62, .40, .2), .05); b.inputs['Transmission Weight'].default_value = .7; b.inputs['IOR'].default_value = 1.1; Rn = random.Random(4)
    for i in range(46):
        a = Rn.gauss(2.4, .5) if i < 22 else Rn.gauss(5.4, .3); q = Rn.uniform(.0003, .0009); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=q); me = D.meshes.new('BUBBLE'); bm.to_mesh(me); bm.free(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(bb); o = D.objects.new('COFFEE_BUBBLE', me); coll.objects.link(o); o.parent = root; d = R - q - Rn.random() ** 2 * .005; o.location = (d * math.cos(a), d * math.sin(a), FILL + .0002)

    wd, _, b = _mat('CUP_DEW', (.95, .9, .85), .02); b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.33; me = D.meshes.new('CUP_DEW'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1); bm.to_mesh(me); bm.free(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(wd)
    for i in range(130):
        a = Rn.uniform(0, 6.283); z = FILL + .0016 + Rn.random() ** 1.6 * .0048; q = Rn.uniform(.00018, .00055); o = D.objects.new('CUP_DEW', me); coll.objects.link(o); o.parent = root; d = _wall(z) - .0006; o.location = (d * math.cos(a), d * math.sin(a), z); o.scale = (q * .6, q, q * 1.15); o.rotation_euler = (0, 0, a)
    rn, _, b = _mat('COFFEE_RUN', (.09, .035, .012), .08); b.inputs['Coat Weight'].default_value = 1; a0 = 1.18; V_, F_ = [], []
    for i in range(40):
        u = i / 39; z = H - .003 - .034 * u; h_ = .0007 + .0004 * math.sin(u * 9) + (.0011 * max(0, (u - .86) / .14) if u > .86 else 0); h_ *= math.sqrt(max(0, 1 - ((u - .93) / .07) ** 2)) if u > .93 else 1; a = a0 + .02 * math.sin(u * 5) + .008 * math.sin(u * 17)
        for k_ in range(9): t = k_ / 8 * 2 - 1; aa = a + t * h_ / _wall(z); rr = _wall(z) + .00008 + h_ * .55 * math.sqrt(max(0, 1 - t * t)); V_.append((rr * math.cos(aa), rr * math.sin(aa), z))
    for i in range(39):
        for k_ in range(8): F_.append((i * 9 + k_, i * 9 + k_ + 1, i * 9 + k_ + 10, i * 9 + k_ + 9))
    me = D.meshes.new('COFFEE_RUN'); me.from_pydata(V_, [], F_); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(rn); o = D.objects.new('COFFEE_RUN', me); coll.objects.link(o); o.parent = root
    root['coffee'] = k.name; return root
def steam(root, coll=None, n=3, h=.17, w=.24, strength=1.):
    """render script"""
    coll = coll or bpy.context.scene.collection; out = []
    for i in range(n):
        W = w * (1 + .1 * i); m = D.materials.new('STEAM%d' % i); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; o_ = N('ShaderNodeOutputMaterial'); mix = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); ad = N('ShaderNodeAddShader'); df = N('ShaderNodeBsdfTranslucent'); em = N('ShaderNodeEmission'); df.inputs[0].default_value = (.9, .93, .96, 1); em.inputs[0].default_value = (.85, .9, 1, 1); em.inputs[1].default_value = .10; L(df.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(tr.outputs[0], mix.inputs[1]); L(ad.outputs[0], mix.inputs[2]); L(mix.outputs[0], o_.inputs[0])
        uv = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(uv.outputs['UV'], sp.inputs[0]); tv = N('ShaderNodeValue'); tv.name = 'T'; sv = N('ShaderNodeValue'); sv.name = 'S'; sv.outputs[0].default_value = strength
        def M(op, a, b=0., c=None):
            x = N('ShaderNodeMath'); x.operation = op
            for j, s in enumerate((a, b, c)):
                if s is None: continue
                if isinstance(s, (int, float)): x.inputs[j].default_value = s
                else: L(s, x.inputs[j])
            return x.outputs[0]
        z = sp.outputs[1]; lv = N('ShaderNodeValue'); lv.name = 'LEAN'; lv.outputs[0].default_value = 0; x = M('SUBTRACT', M('MULTIPLY', M('SUBTRACT', sp.outputs[0], .5), W / .085), M('MULTIPLY', lv.outputs[0], M('POWER', M('MAXIMUM', z, 0.), 1.35))); cb = N('ShaderNodeCombineXYZ'); L(M('MULTIPLY', x, 2.1), cb.inputs[0]); L(M('SUBTRACT', M('MULTIPLY', z, 1.5), M('MULTIPLY', tv.outputs[0], .55)), cb.inputs[1]); cb.inputs[2].default_value = i * 7.3
        ns = N('ShaderNodeTexNoise'); ns.noise_dimensions = '4D'; ns.inputs['Scale'].default_value = 1.7; ns.inputs['Detail'].default_value = 4; ns.inputs['Roughness'].default_value = .5; ns.inputs['Distortion'].default_value = 1.1; L(cb.outputs[0], ns.inputs['Vector']); L(M('MULTIPLY', tv.outputs[0], .16), ns.inputs['W'])
        ridge = M('SUBTRACT', 1., M('MULTIPLY', M('ABSOLUTE', M('SUBTRACT', ns.outputs[0], .5)), 9.)); ridge = M('POWER', M('MAXIMUM', ridge, 0.), 1.6); ridge = M('MAXIMUM', ridge, M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', 1., M('MULTIPLY', z, 4.)), 0.), .55)); wid = M('ADD', .2, M('MULTIPLY', z, .27)); side = M('MAXIMUM', M('SUBTRACT', 1., M('POWER', M('DIVIDE', M('ABSOLUTE', x), wid), 2.)), 0.); fade = M('MULTIPLY', M('MINIMUM', M('MULTIPLY', z, 60.), 1.), M('POWER', M('MAXIMUM', M('SUBTRACT', 1., z), 0.), 1.3)); a = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', ridge, side), fade), M('MULTIPLY', sv.outputs[0], .34)); L(a, mix.inputs[0])
        me = D.meshes.new('STEAM'); me.from_pydata([(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2, 0, h), (-W / 2, 0, h)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UV'); [setattr(u.data[j], 'uv', c) for j, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); o = D.objects.new('STEAM%d' % i, me); coll.objects.link(o); o.parent = root; o.location = ((i - 1) * .006, (i - 1) * .012, FILL + .002); o.visible_shadow = False; out.append(o)
    return out
