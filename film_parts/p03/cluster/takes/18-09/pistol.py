"""render script"""
import bpy, bmesh, math, random
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V, Matrix
D = bpy.data; MUZZLE_X = .191
GA = math.radians(17); GD = V((-math.sin(GA), 0, -math.cos(GA))); GP = V((-math.cos(GA), 0, math.sin(GA)))
GO = V((21.5, 0, -28))
def _ob(name, bm, m, coll):
    me = D.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = D.objects.new(name, me); coll.objects.link(o); me.materials.append(m) if m else None; return o
def arc(cx, cz, r, a0, a1, n=8): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def prism(P, y0, y1):
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in P]; b = [bm.verts.new((x, y1, z)) for x, z in P]; n = len(P); bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    return bm
def bar(P, x0, x1):
    """render script"""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in P]; b = [bm.verts.new((x1, y, z)) for y, z in P]; n = len(P); bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    return bm
def cyl(c, axis, r, h, n=40, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h); bm.transform(Matrix.Translation(V(c)) @ V(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4()); return bm
def ring(x0, x1, ro, ri, n=72):
    """render script"""
    bm = bmesh.new(); P = [[bm.verts.new((x, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)] for x, r in ((x0, ro), (x1, ro), (x1, ri), (x0, ri))]
    for a in range(4):
        for i in range(n): bm.faces.new((P[a][i], P[a][(i + 1) % n], P[(a + 1) % 4][(i + 1) % n], P[(a + 1) % 4][i]))
    return bm
def join(bms):
    out = bmesh.new()
    for b in bms: me = D.meshes.new('t'); b.to_mesh(me); b.free(); out.from_mesh(me); D.meshes.remove(me)
    return out
_Q = []
def finish(o, root, bev=.6, seg=3, cuts=(), angle=32):
    for c in cuts: b = o.modifiers.new('cut', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.object = c
    if bev: b = o.modifiers.new('bev', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.use_clamp_overlap = True
    o.parent = root; _Q.append((o, list(cuts))); return o
def _flush(sc):
    vl = sc.view_layers[0]; vl.update(); dg = vl.depsgraph; new = []
    for o, cuts in _Q: new.append(D.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg))
    for (o, cuts), me in zip(_Q, new):
        old = o.data; o.modifiers.clear(); o.data = me; D.meshes.remove(old); me.transform(Matrix.Scale(.001, 4)); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update(); me.set_sharp_from_angle(angle=math.radians(180 if 'GRIP_' in o.name else 38))
        for c in cuts: D.objects.remove(c)
    _Q.clear()

def _nodes(name):
    m = D.materials.new(name); m.use_nodes = True; n = m.node_tree; return m, n, next(x for x in n.nodes if x.type == 'BSDF_PRINCIPLED')
def _tex(n, scale, detail=6, vec=None, stretch=None, rough=.6):
    tc = n.nodes.new('ShaderNodeTexCoord'); t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = rough; s = tc.outputs['Object']
    if stretch: mp = n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; n.links.new(s, mp.inputs[0]); s = mp.outputs[0]
    n.links.new(s, t.inputs['Vector']); return t.outputs[0], tc
def _map(n, src, a, b, c, d):
    r = n.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; [setattr(r.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; n.links.new(src, r.inputs[0]); return r.outputs[0]
def _math(n, op, a, b):
    x = n.nodes.new('ShaderNodeMath'); x.operation = op
    for i, s in enumerate((a, b)):
        if isinstance(s, (int, float)): x.inputs[i].default_value = s
        else: n.links.new(s, x.inputs[i])
    return x.outputs[0]
def nickel(name='GUN_NICKEL', base=(.80, .785, .755), rough=.2, brush=(3, 60, 60), frost=True, amount=1.):
    """render script"""
    m, n, b = _nodes(name); L = n.links.new
    fine, tc = _tex(n, 9, 4, stretch=tuple(k * 10 for k in brush)); big, _ = _tex(n, 55, 5); scr, _ = _tex(n, 26, 2, stretch=(2.2, 9, 6)); scr2, _ = _tex(n, 22, 2, stretch=(9, 2, 1.2))
    r = _math(n, 'ADD', _map(n, big, .35, .7, rough - .06, rough + .09), _map(n, fine, .3, .7, -.03, .06)); s = _math(n, 'ADD', _map(n, scr, .70, .74, 0, 1), _map(n, scr2, .67, .71, 0, 1)); r = _math(n, 'ADD', r, _math(n, 'MULTIPLY', s, .14))
    if frost:
        sx = n.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0]); wob, _ = _tex(n, 160, 2)
        for cx, cz, rx, rz, k in ((.060, -.001, .0085, .0068, 1.), (.0775, -.003, .0075, .0062, .7), (.118, .0, .009, .007, .85), (.022, -.0135, .007, .006, .6)):
            dx = _math(n, 'DIVIDE', _math(n, 'SUBTRACT', sx.outputs[0], cx), rx); dz = _math(n, 'DIVIDE', _math(n, 'SUBTRACT', sx.outputs[2], cz), rz); q = _math(n, 'SQRT', _math(n, 'ADD', _math(n, 'MULTIPLY', dx, dx), _math(n, 'MULTIPLY', dz, dz)), 0); w = _map(n, _math(n, 'SINE', _math(n, 'ADD', _math(n, 'MULTIPLY', q, 88.), _math(n, 'MULTIPLY', wob, 26.)), 0), -.3, .4, 0, 1); r = _math(n, 'ADD', r, _math(n, 'MULTIPLY', _math(n, 'MULTIPLY', w, _map(n, q, .7, 1.05, 1, 0)), .26 * k))
    bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22 * amount; bp.inputs['Distance'].default_value = .00012; L(_math(n, 'ADD', _math(n, 'MULTIPLY', fine, .35), _math(n, 'MULTIPLY', s, -1.)), bp.inputs['Height'])
    dark = n.nodes.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.inputs[6].default_value = (*base, 1); dark.inputs[7].default_value = (base[0] * .55, base[1] * .52, base[2] * .47, 1); L(_map(n, big, .66, .9, 0, .11), dark.inputs[0]); b.inputs['Metallic'].default_value = 1; col = dark.outputs[2]
    if frost:
        sep = n.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0]); fv = n.nodes.new('ShaderNodeValue'); fv.name = fv.label = 'FROST'; fv.outputs[0].default_value = 0; ice, _ = _tex(n, 150, 9, rough=.72); edge, _ = _tex(n, 40, 5)
        reach = _math(n, 'ADD', _math(n, 'MULTIPLY', fv.outputs[0], .11), _math(n, 'MULTIPLY', edge, .07)); x = _math(n, 'SUBTRACT', _math(n, 'ADD', sep.outputs[0], reach), .186); mask = _map(n, x, 0, .035, 0, 1); mask = _math(n, 'MULTIPLY', mask, _map(n, ice, .38, .62, .12, .95)); mask = _math(n, 'MULTIPLY', mask, _map(n, fv.outputs[0], 0, .15, 0, 1))
        mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mask, mx.inputs[0]); L(col, mx.inputs[6]); mx.inputs[7].default_value = (.82, .88, .93, 1); col = mx.outputs[2]; L(_math(n, 'SUBTRACT', 1., mask), b.inputs['Metallic']); r = _math(n, 'ADD', r, _math(n, 'MULTIPLY', mask, .4))
        b2 = n.nodes.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = .5; b2.inputs['Distance'].default_value = .0006; L(_math(n, 'MULTIPLY', ice, mask), b2.inputs['Height']); L(bp.outputs[0], b2.inputs['Normal']); bp = b2
    L(col, b.inputs['Base Color']); L(r, b.inputs['Roughness']); L(bp.outputs[0], b.inputs['Normal']); return m
def walnut():
    """render script"""
    m, n, b = _nodes('GUN_WALNUT'); L = n.links.new; tc = n.nodes.new('ShaderNodeTexCoord'); mp = n.nodes.new('ShaderNodeMapping'); mp.vector_type = 'TEXTURE'; mp.inputs['Rotation'].default_value = (0, GA, 0); L(tc.outputs['Object'], mp.inputs[0]); mp2 = n.nodes.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (1, 1, .13); L(mp.outputs[0], mp2.inputs[0])
    def no(s, d, dist=0): t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = s; t.inputs['Detail'].default_value = d; t.inputs['Distortion'].default_value = dist; L(mp2.outputs[0], t.inputs['Vector']); return t.outputs[0]
    g = no(210, 5, 1.2); f = no(1500, 3); r = n.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color = .32, (.012, .0048, .0024, 1); e[1].position, e[1].color = .7, (.135, .050, .018, 1); k = e.new(.5); k.color = (.052, .018, .0075, 1); L(_math(n, 'ADD', _math(n, 'MULTIPLY', g, .8), _math(n, 'MULTIPLY', f, .2)), r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = .55; b.inputs['Coat Roughness'].default_value = .16; bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0002; L(f, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
def plain(name, c, r, me=0.):
    m, n, b = _nodes(name); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = me; return m

def panel(side, m, coll):
    U, Vv, N, M = 78., 19.2, 200, 98; bm = bmesh.new(); G = []
    for i in range(N + 1):
        u = U * i / N; row = []
        for j in range(M + 1):
            q = 2 * j / M - 1; w = Vv - 2.2 * math.exp(-((u - 4) / 9) ** 2) - (1.2 if u > 70 else 1.2 * ((u - 40) / 30) ** 2 if u > 40 else 0); c = 4.5
            du = max(0, c - u, u - (U - c)); w -= c - math.sqrt(max(0, c * c - du * du)); v = q * w
            h = 6.6 * (1 - abs(q) ** 3.2) ** .55 if abs(q) < 1 else 0; ed = min(u, U - u); h = min(h, 6.6 * (1 - (1 - min(1, ed / 5)) ** 2.6) ** .5); h = 1. + h * .74
            el = math.hypot((u - 39) / 23.5, v / 12.2); s = min(math.hypot(u - 7.5, v * 1.0), math.hypot(u - 70.5, v * 1.0)); dia = min(abs(u - 7.5) * .62 + abs(v), abs(u - 70.5) * .62 + abs(v)); bd = min(w - abs(v), ed)
            if el > 1.07 and dia > 9.2 and bd > 2.6:
                p = 2.0; a = ((u * .5 + v) / p) % 1; b_ = ((u * .5 - v) / p) % 1; h -= .6 - .9 * min(abs(a - .5) * -1 + .5, abs(b_ - .5) * -1 + .5) * 1.3
            elif (bd <= 2.6 and bd > 2.1) or 8.6 < dia <= 9.2: h -= .35
            pt = GO + GD * u + GP * v; row.append(bm.verts.new((pt.x, side * (9.3 + h), pt.z)))
        G.append(row)
    for i in range(N):
        for j in range(M): bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
    e = [x for x in bm.edges if x.is_boundary]; r = bmesh.ops.extrude_edge_only(bm, edges=e)['geom']; [setattr(x.co, 'y', side * 9.) for x in r if isinstance(x, bmesh.types.BMVert)]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); return _ob('GUN_GRIP_%s' % ('L' if side > 0 else 'R'), bm, m, coll)
def top_y(): return 9.3 + 1. + 6.6 * .74
def seat(al, root, top, proud):
    """render script"""
    if not al: return
    g = next(o for o in root.children if o.name.startswith('GUN_GRIP_L')); t = BVHTree.FromPolygons([v.co for v in g.data.vertices], [p.vertices[:] for p in g.data.polygons])
    for v in al.data.vertices:
        h = t.ray_cast(V((v.co.x, .05, v.co.z)), V((0, -1, 0)))[0]
        if h: v.co.y = h.y + v.co.y - top + proud
    al.data.update()
def wire(text, m, coll, root, r=.27, name='GUN_AL', k_=.70):
    """render script"""
    A = [[(-12.3, -7), (-7.0, 7.2)], [(-7.3, 7.2), (-1.9, -7)], [(-10.4, -2.1), (-3.9, -2.0)], [(-13.9, -7.05), (-10.7, -6.95)], [(-3.7, -7), (-.3, -7.05)]]; L_ = [[(4.6, 7.0), (4.7, -6.95)], [(4.7, -6.95), (10.2, -7.0), (11.0, -6.2), (11.2, -4.6)], [(3.0, 7.05), (6.4, 6.95)]]; dots = [(1.7, -6.75), (13.4, -6.75)]; up = GP if GD.cross(V((0, -1, 0))).dot(GP) > 0 else -GP
    if text != 'A.L.': return None
    def pt(a, b): v = min(18., abs(b)) / 19.2; return GO + GD * (39 + a * k_ + .3) + up * b * k_
    bm = bmesh.new()
    for P in A + L_:
        q = []
        for (x0, y0), (x1, y1) in zip(P, P[1:]): n = max(2, int(math.hypot(x1 - x0, y1 - y0) / .5)); q += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
        q.append(P[-1]); C_ = [pt(a, b) for a, b in q]; R = []
        for i, c in enumerate(C_):
            t = (C_[min(i + 1, len(C_) - 1)] - C_[max(i - 1, 0)]).normalized(); s_ = t.cross(V((0, 1, 0))).normalized(); w = r * (1 + .10 * math.sin(i * .9 + len(P)) + .05 * math.sin(i * 2.7)) * (.8 if i in (0, len(C_) - 1) else 1)
            R.append([bm.verts.new(c + s_ * w * math.cos(k * math.pi / 4) + V((0, 1, 0)) * r * .8 * min(.72, math.sin(k * math.pi / 4))) for k in range(8)])
        for a, b in zip(R, R[1:]): [bm.faces.new((a[k], b[k], b[(k + 1) % 8], a[(k + 1) % 8])) for k in range(8)]
        bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
    for a, b in dots: c = pt(a, b); me = D.meshes.new('t'); b_ = cyl(tuple(c), (0, 1, 0), .42 * r / .27, 2 * r * .8 * .72, 16); b_.to_mesh(me); b_.free(); bm.from_mesh(me); D.meshes.remove(me)
    return finish(_ob(name, bm, m, coll), root, 0)

def rifling(m, coll, root, x0=190., x1=92.):
    """render script"""
    bm = bmesh.new(); n, k, R = 144, 28, []
    for j in range(k + 1):
        x = x0 - (x0 - x1) * (j / k) ** 1.6; r = []
        for i in range(n):
            a = 2 * math.pi * i / n; ph = (a / (2 * math.pi) * 6 + (x0 - x) / 406 * 6) % 1; w = min(1, max(0, ph / .05)) * min(1, max(0, (.55 - ph) / .05)); q = 5.36 + .28 * w + (.28 * (1 - w) if j == 0 else 0); r.append(bm.verts.new((x, q * math.cos(a), q * math.sin(a))))
        R.append(r)
    for j in range(k):
        for i in range(n): bm.faces.new((R[j][i], R[j][(i + 1) % n], R[j + 1][(i + 1) % n], R[j + 1][i]))
    return finish(_ob('GUN_RIFLING', bm, m, coll), root, 0)
def borematerials():
    """render script"""
    m, n, b = _nodes('GUN_RIFLED'); tc = n.nodes.new('ShaderNodeTexCoord'); sx = n.nodes.new('ShaderNodeSeparateXYZ'); n.links.new(tc.outputs['Object'], sx.inputs[0]); k = _map(n, sx.outputs[0], .1835, .1902, 0, 1); mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; n.links.new(k, mx.inputs[0]); mx.inputs[6].default_value = (.002, .002, .002, 1); mx.inputs[7].default_value = (.42, .41, .40, 1); n.links.new(mx.outputs[2], b.inputs['Base Color']); n.links.new(k, b.inputs['Metallic']); n.links.new(_math(n, 'MULTIPLY', k, .5), b.inputs['Specular IOR Level']); b.inputs['Roughness'].default_value = .3
    p, n, b = _nodes('GUN_PIT'); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; return m, p
def pistol(fnt, coll=None, initials='A.L.', bore=True):
    dest = coll or bpy.context.scene.collection; sc = D.scenes.new('GUNSMITH'); coll = sc.collection; _Q.clear(); root = D.objects.new('PISTOL', None); coll.objects.link(root)
    N1 = nickel(); N2 = nickel('GUN_NICKEL_B', (.74, .72, .69), .3, (30, 30, 30)); BL = plain('GUN_DARK', (.012, .012, .014), .5, .6); ST = nickel('GUN_STEEL', (.62, .61, .6), .27, (20, 20, 20), frost=False); W = walnut(); SV = plain('GUN_SILVER', (.95, .94, .91), .34, 1.); P = {}
    def add(name, bm, m=N1, bev=.6, seg=3, cuts=(), angle=32): o = finish(_ob('GUN_' + name, bm, m, coll), root, bev, seg, [_ob('cut', c, None, coll) for c in cuts], angle); P[name] = o; return o

    sec = [(-11.6, -9.2), (-11.6, 2.2)] + [(-y, z) for y, z in arc(0, .0, 11.6, 11, 74, 9)] + arc(0, 0, 11.6, 74, 11, 9) + [(11.6, 2.2), (11.6, -9.2)]
    ser = []
    for i in range(11):
        for s in (-1, 1): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.transform(Matrix.Translation((7 + i * 3.1, s * 11.75, -1.2)) @ Matrix.Rotation(math.radians(12), 4, 'Y') @ Matrix.Rotation(math.radians(45), 4, 'Z') @ Matrix.Diagonal((1.45, 1.45, 14.6, 1))); ser.append(bm)
    port = prism([(79, -.5), (119, -.5), (119, 14), (79, 14)], -14, 4.5); notch = join([cyl((74, 11.6, -9.2), (0, 1, 0), 3.3, 5, 24), prism([(98, -6.2), (105, -6.2), (105, -12), (98, -12)], 9.4, 13)])
    add('SLIDE', bar(sec, 0, 187), cuts=[join(ser), port, notch] + ([cyl((152, 0, 0), (1, 0, 0), 6.7, 112, 48)] if bore else []), bev=.55); lobe = [(-8.6, -3), (-8.6, -12)] + arc(0, -12.2, 8.6, 180, 360, 14)[1:-1] + [(8.6, -12), (8.6, -3)]
    add('SLIDE_LOWER', bar(lobe, 138.5, 187), bev=.9, cuts=[cyl((165, 0, 0), (1, 0, 0), 7.35, 70, 48)] if bore else ()); add('SLIDE_LINE', join([prism([(42, 2.0), (184, 2.0), (184, 2.45), (42, 2.45)], s * 11.3 - .35, s * 11.3 + .35) for s in (-1, 1)]), BL, 0)
    add('REARFACE', bar([(-9.4, -8.6), (-9.4, 1), (-5, 8.4), (5, 8.4), (9.4, 1), (9.4, -8.6)], -.7, .5), N2, .3); add('FIRINGPIN', cyl((-.8, 0, 1.5), (1, 0, 0), 2.6, 1.), ST, .2)
    add('BARREL', cyl((104, 0, .6), (1, 0, 0), 8.9, 60), ST, .3, cuts=[cyl((146, 0, 0), (1, 0, 0), 5.75, 110, 48)] if bore else ()); add('HOOD', prism([(80.5, 4), (117.5, 4), (117.5, 9.9), (80.5, 9.9)], -8, 3.6), ST, .8)
    add('BUSHING', ring(185.7, 189.1, 9.4, 7.5), N2, .6); add('MUZZLE', ring(167, 191, 7.3, 5.7), ST, .6); RF, PIT = borematerials(); add('BORE', cyl((93 if bore else 174, 0, 0), (1, 0, 0), 6.3 if bore else 5.9, 2), PIT, 0); rifling(RF, coll, root) if bore else None; add('PLUG', cyl((187.2, 0, -12.2), (1, 0, 0), 6.3, 2.2), N2, .7, cuts=[cyl((188.4, 0, -12.2), (1, 0, 0), 2.6, 3)])

    add('REARSIGHT', prism([(3.5, 10.6), (17, 10.6), (15.5, 14), (9, 17.2), (4, 17.2)], -10.2, 10.2), BL, .5, cuts=[prism([(0, 13.6), (22, 13.6), (22, 20), (0, 20)], -1.7, 1.7)]); add('FRONTSIGHT', prism([(166, 10.8), (180.5, 10.8), (178.5, 16.6), (174, 16.6)], -1.7, 1.7), BL, .35); WD = plain('GUN_DOT', (.9, .92, .85), .4); add('DOTS', join([cyl((3.8, s * 5, 14.2), (1, 0, 0), 1.2, .8) for s in (-1, 1)] + [cyl((174.7, 0, 14.4), (1, 0, .3), 1.1, 1.8)]), WD, 0)

    fr_ = [(136.8, -9.5), (136.8, -16.5)] + arc(133.5, -17.5, 3.3, 0, -90, 4) + [(98, -21.6), (60, -23.5), (45, -27), (38, -42), (0, -42), (-6, -30), (-7.5, -20), (-4, -12), (-3, -9.5)]
    add('FRAME', prism(fr_, -9.8, 9.8), bev=1.1, cuts=[prism([(-1, -8), (138, -8), (138, -9.7), (-1, -9.7)], -12, -9.4), prism([(-1, -8), (138, -8), (138, -9.7), (-1, -9.7)], 9.4, 12)])
    out = [(101, -19)] + [(98.5, -24)] + arc(82, -39, 12.4, 28, -80, 9) + [(60, -51.4), (50, -50.2), (43, -47), (39, -40)]; inn = [(45, -36), (47.5, -42.5), (53, -46.2), (62, -47.6)] + arc(81, -38, 9.2, -84, 30, 9) + [(91.5, -27), (90, -19)]
    add('GUARD', prism(out + inn, -6.6, 6.6), bev=1.5, seg=4)

    def core(v0, v1, hw, r, u0, u1):
        S_ = []
        for cx, cy, a in ((v1 - r, hw - r, 0), (v0 + r, hw - r, 90), (v0 + r, -hw + r, 180), (v1 - r, -hw + r, 270)): S_ += arc(cx, cy, r, a, a + 90, 7)
        bm = bmesh.new(); A = [[bm.verts.new((GO + GD * u + GP * v).to_tuple()[:1] + (y,) + ((GO + GD * u + GP * v).z,)) for v, y in S_] for u in (u0, u1)]; n = len(S_); bm.faces.new(A[0]); bm.faces.new(A[1][::-1])
        for i in range(n): bm.faces.new((A[0][i], A[1][i], A[1][(i + 1) % n], A[0][(i + 1) % n]))
        return bm
    add('GRIPCORE', core(-25.5, 18, 9.7, 7.5, -12, 82), bev=.6, angle=50); add('MAINSPRING', core(14, 27.2, 9.2, 5.2, 22, 82.4), N2, .5, angle=50); add('MAGBASE', core(-22, 21, 8.2, 5, 80, 86.5), ST, 1.1, angle=50); add('MAGLIP', core(-24.5, -10, 9.4, 5, 82, 87.5), ST, 1.1, angle=50)
    add('HOUSINGPIN', cyl(tuple(GO + GD * 78 + GP * 21), (0, 1, 0), 1.9, 19.2), ST, .3)

    bt = [(-2, -13), (-9, -13.2), (-18, -10.4), (-27, -6.6), (-33.5, -5.4), (-36, -7.6), (-34, -10.8), (-27, -14.6), (-19, -19.5), (-13.6, -26), (-11.6, -33), (-13.4, -41), (-17, -48), (-16.4, -52), (-6, -50), (0, -30)]
    add('BEAVERTAIL', prism(bt, -8.4, 8.4), bev=3.2, seg=5, angle=25)

    ham = [(0, -9), (-6, -12), (-10, -9), (-16, -2)] + arc(-19.2, 4.6, 6.2, 215, 20, 12) + [(-8, 1.5), (-2, -2)]
    add('HAMMER', prism(ham, -3.6, 3.6), N2, .8, cuts=[cyl((-18.6, 0, 4.2), (0, 1, 0), 3., 12)])

    sst = arc(88, -16, 4., -120, 95, 9) + [(82, -11.2), (72, -10.6), (64, -9.4), (54, -9.2), (53, -14.6), (63, -15.2), (72, -14.8), (80, -17.5)]
    gro = [prism([(55 + 2 * i, -8), (55.8 + 2 * i, -8), (55.8 + 2 * i, -16), (55 + 2 * i, -16)], 14.1, 16) for i in range(4)]
    add('SLIDESTOP', prism(sst, 9.7, 12.4), N2, .7); add('SLIDESTOP_PAD', prism([(64, -9.4), (54, -9.2), (53, -14.6), (63, -15.2)], 12, 14.7), N2, .5, cuts=[join(gro)]); add('SLIDESTOP_PIN', cyl((88, 0, -16), (0, 1, 0), 2.6, 26.2), ST, .5)
    saf = arc(-1.5, -14.5, 4.4, 80, 290, 9) + [(6, -17.4), (14, -14.8), (26, -13.8), (27, -10.6), (14, -10.2), (4, -9.6)]
    add('SAFETY', prism(saf, 9.7, 12.2), N2, .7); add('SAFETY_PAD', prism([(9, -10.1), (26.5, -10.5), (26, -13.9), (9, -14.8)], 11.8, 17.2), N2, .8, cuts=[join([prism([(11 + 2.1 * i, -9), (11.9 + 2.1 * i, -9), (11.9 + 2.1 * i, -10.8), (11 + 2.1 * i, -10.8)], 11, 18) for i in range(7)])]); add('SAFETY_PIN', cyl((-1.5, 0, -14.5), (0, 1, 0), 2.1, 25.6), ST, .4)
    cb = [prism([(38 + 1.5 * i, -25), (38.7 + 1.5 * i, -25), (38.7 + 1.5 * i, -42), (38 + 1.5 * i, -42)], 13., 14) for i in range(9)]
    add('MAGRELEASE', cyl((44.5, 9.6, -34), (0, 1, 0), 4.4, 7.6), ST, .5, cuts=[join(cb)]); add('PINS', join([cyl((56, 0, -29.5), (0, 1, 0), 1.7, 20.1, 20), cyl((8, 0, -20.5), (0, 1, 0), 2., 20.2, 20)]), ST, .25)
    trg = [(56, -22), (71.5, -22)] + [(71 - 3.6 * math.sin(math.pi * i / 8) , -24 - 20 * i / 8) for i in range(9)] + [(67.5, -45), (62.5, -42), (59, -32)]
    add('TRIGGER', prism(trg, -3.2, 3.2), SV, .6, cuts=[cyl((63.3, 0, -28), (0, 1, 0), 1.7, 9, 24), cyl((63.8, 0, -33.2), (0, 1, 0), 1.5, 9, 24), cyl((64.4, 0, -37.8), (0, 1, 0), 1.2, 9, 24)])

    for s in (1, -1):
        finish(panel(s, W, coll), root, 0)
        for u in (7.5, 70.5): c = GO + GD * u; q = 14.2; a = V((c.x, s * q, c.z)); add('SCREW%d%d' % (s, u), cyl(tuple(a), (0, s, 0), 3.7, 3.), ST, .5, cuts=[cyl(tuple(a + V((0, s * 1.5, 0))), (0, s, 0), 1.75, 2.6, 6)]); add('SCREWHOLE%d%d' % (s, u), cyl(tuple(a + V((0, s * .15, 0))), (0, s, 0), 1.7, .4, 6), BL, 0)
    al = wire(initials, SV, coll, root); gr = wire(initials, BL, coll, root, .50, 'GUN_ALCUT'); _flush(sc); q = .8 * .72 / 1000; seat(al, root, .27 * q, .00008); seat(gr, root, .50 * q, .00002)
    for o in list(coll.objects): dest.objects.link(o)
    D.scenes.remove(sc); root['frost_materials'] = [N1.name, N2.name]; root['muzzle_x'] = MUZZLE_X; return root
