import sys, os; HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE_, '..')); from props18 import *; from floor18 import floor, breath, drip; from dress18 import dress, replace_coarse; from prints18 import prints, lay_skin; sys.path.insert(0, HERE_); from fx import *; from fx import _vn
import look
begin(18)
hide('白大褂铺车', '白大褂', 'WetFloorSign', '件_WetFloorSign_01_i', 'Wilson坐的箱', 'Wilson的咖啡杯', '龙虾'); EV = []
for o in D.objects:
    if o.name.startswith('defaultMaterial') and o.matrix_world.translation.y < -5 and abs(o.matrix_world.translation.x) < 6: o.hide_render = True
def ev(t, what, where, force): EV.append(dict(t=round(t, 3), what=what, where=[round(x, 2) for x in where], force=round(force, 2)))

K1, K2 = (-1.90, -4.36), (-1.62, -4.24); KC = (-1.76, -4.30); T1, T2 = .70, .85
BP = (-1.42, -5.32)
JOLT = 10.5

floor(patches=[(-3.0, -6.6, -.1, -3.2), (-2.5, -3.2, -1.1, .6)], wet=.42); replace_coarse()
for z in ('nose', 'aisle', 'basket', 'tail'): dress(z)

def blob(X, Y, x, y, r, s): return np.clip(1.2 - np.clip((np.hypot(X - x, (Y - y) * 1.15) - r) / s, 0, 1) * 1.15, 0, 1.2)
pool = Slush((-2.9, -.7), (-5.2, -3.4), .0075, .025, lambda X, Y: blob(X, Y, *KC, .36, .55), 4)
pool.knee(*K1, .10, T1); pool.knee(*K2, -.07, T2, .10); pool.build('SLUSH_knees')

ts = [5.55, 6.0, 6.55, 7.0, 7.42, 7.82, 8.2, 8.56, 8.9, 9.24, 9.56, 9.86, 10.14, 10.40]; ys = [-3.00 + 6.12 * (i / 13) ** .98 for i in range(14)]; feet = []
for i, y in enumerate(ys):
    u = i / 13; side = 1 if i % 2 else -1; x = track([(0, -1.78), (.35, -1.74), (.75, -1.62), (1, -1.33)], u); feet.append((x - .088 * side + .015 * math.sin(i * 2.3), y, -math.pi / 2 - .10 * side + .07 * math.sin(i * 1.7) - (.5 if i >= 12 else 0), side))

feet += [(-1.60, 3.30, -math.pi / 2 - .75, -1), (-1.98, 3.62, -math.pi / 2 - .35, 1), (-2.02, 4.10, -math.pi / 2 - .2, -1)]; ts += [11.45, 11.95, 12.5]
lay_skin([(-1.80, -3.75), (-1.76, -1.5), (-1.62, 1.2), (-1.55, 3.9)], 1.3, .84)
lay_skin([(-3.75, -2.0), (-3.0, -2.62), (-2.1, -3.12)], .95, .80)
come = [(-3.42, -2.16), (-3.10, -2.62), (-2.60, -2.72), (-2.28, -3.08), (-1.93, -3.22)]; tc_ = [2.55, 3.05, 3.55, 4.05, 4.55]; cf = [(x, y, math.atan2(-.60, 1.) - .25 * (i / 4) ** 2 * 2 + (.10 if i % 2 else -.10), 1 if i % 2 else -1) for i, (x, y) in enumerate(come)]; cf.append((-1.72, -3.28, -math.pi / 2 + .12, 1)); tc_.append(4.95)
st = prints(kind='pointed', feet=cf, times=tc_, skin=False) + prints(kind='pointed', feet=feet, times=ts, backwards=True, skin=False)
litter((-2.9, -.2), (-6.0, 3.6), 200, .006, 3, mask=lambda x, y: .9 if abs(x + 1.7) < .5 else .3)

root = D.objects.new('SHELF', None); S.collection.objects.link(root)
def pine(seed, ply=None, pencil=False):
    """render script"""
    m = D.materials.new('PINE%d' % seed); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.7, 9, 9) if ply is None else (.9, 5.5, 5.5) if ply == 0 else (26, 1.2, 26); mp.inputs['Location'].default_value = (seed * 3.1, seed, 0); L.new(tc.outputs['Object'], mp.inputs[0])
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.2; n.inputs['Detail'].default_value = 7; n.inputs['Distortion'].default_value = .9; L.new(mp.outputs[0], n.inputs['Vector']); wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'Y'; wv.inputs['Scale'].default_value = 1.1; wv.inputs['Distortion'].default_value = 5; wv.inputs['Detail'].default_value = 3; L.new(mp.outputs[0], wv.inputs['Vector']); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .13; L.new(wv.outputs['Fac'], a.inputs[0]); L.new(n.outputs[0], a.inputs[2])
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .30; e[0].color = (.21, .095, .035, 1); e[1].position = .72; e[1].color = (.62, .40, .19, 1); x = e.new(.48); x.color = (.48, .28, .12, 1); L.new(a.outputs[0], r.inputs[0]); g = N.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 5; g.inputs['Detail'].default_value = 5; L.new(tc.outputs['Object'], g.inputs['Vector']); st = N.new('ShaderNodeMapRange'); st.inputs[1].default_value = .42; st.inputs[2].default_value = .66; st.inputs[3].default_value = 1; st.inputs[4].default_value = .42; L.new(g.outputs[0], st.inputs[0]); mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L.new(r.outputs[0], mu.inputs[6]); L.new(st.outputs[0], mu.inputs[7]);
    if ply is not None: [setattr(k_, 'color', c_) for k_, c_ in zip(sorted(e, key=lambda k_: k_.position), ((.40, .25, .13, 1), (.56, .39, .22, 1), (.72, .55, .35, 1)) if ply == 0 else ((.17, .090, .040, 1), (.27, .155, .075, 1), (.38, .24, .13, 1)))]
    out = mu.outputs[2]
    if pencil:
        sx = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sx.inputs[0]); M = lambda op, a_, b_: (lambda nd: (setattr(nd, 'operation', op), [L.new(v_, nd.inputs[i_]) if hasattr(v_, 'node') else setattr(nd.inputs[i_], 'default_value', v_) for i_, v_ in enumerate((a_, b_))], nd.outputs[0])[-1])(N.new('ShaderNodeMath')); X_, Y_ = sx.outputs[0], sx.outputs[1]
        ln = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', Y_, M('ADD', -.045, M('MULTIPLY', X_, .012))), 0), .0011); tk = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', X_, M('ADD', -.02, M('MULTIPLY', Y_, .3))), 0), .0011), M('LESS_THAN', M('ABSOLUTE', M('ADD', Y_, .045), 0), .032)); gr = N.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 600; L.new(tc.outputs['Object'], gr.inputs['Vector']); f_ = M('MULTIPLY', M('MAXIMUM', ln, tk), M('MULTIPLY', gr.outputs[0], 1.35)); mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; L.new(f_, mm.inputs[0]); L.new(out, mm.inputs[6]); mm.inputs[7].default_value = (.045, .045, .05, 1); out = mm.outputs[2]
    L.new(out, b.inputs['Base Color']); b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .12; b.inputs['Roughness'].default_value = .55; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .003; L.new(a.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
import bmesh
def slat(name, x0, x1, y0, y1, z0, z1, seed, torn=(0, 0)):
    q = random.Random(seed); n = 13; bm = bmesh.new(); top = []
    for e, (x, tr) in enumerate(((x0, torn[0]), (x1, torn[1]))):
        top.append([(x + (tr * (q.random() ** 1.6) * (1 if e == 0 else -1)), lerp(y0, y1, i / (n - 1))) for i in range(n)])
    ring_ = top[0] + top[1][::-1]; lo = [bm.verts.new((x, y, z0)) for x, y in ring_]; hi = [bm.verts.new((x, y, z1)) for x, y in ring_]; bm.faces.new(hi[::-1]); bm.faces.new(lo); N = len(ring_)
    for i in range(N): j = (i + 1) % N; bm.faces.new((lo[j], lo[i], hi[i], hi[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(pine(seed)); o = D.objects.new(name, me); S.collection.objects.link(o); o.parent = root; b = o.modifiers.new('b', 'BEVEL'); b.width = .003; b.segments = 2; b.limit_method = 'ANGLE'; return o
def veneers():
    """render script"""
    n = 150; q = random.Random(12); com = lambda s_: [.62 * float(_vn(np.array([i * .06]), np.array([s_ * 1.]), 40 + s_)[0]) + .30 * float(_vn(np.array([i * .22]), np.array([s_ * 1.]), 50 + s_)[0]) for i in range(n)]; ca, cb = com(1), com(2)
    for k in range(7):
        ac = k % 2; ja, jb = (.030, .055) if not ac else (.012, .022); z0, z1 = .018 * k / 7, .018 * (k + 1) / 7 - .00012; ra, rb = [], []
        for i in range(n):
            y = lerp(-.275, .275, i / (n - 1)); h = lambda s_, f: float(_vn(np.array([i * f + k * 9.]), np.array([k * 3.3]), s_)[0]); corner = .20 * max(0, 1 - (y + .275) / .20) ** 1.5; step = .011 * abs(k - 3) * (.4 + h(3, .3)); ra.append((-.86 + .07 * ca[i] + ja * h(5, .9) ** 2 + .3 * step, y + (.0006 * h(8, .5) if i in (0, n - 1) else 0))); rb.append((.86 - corner - .16 * cb[i] - jb * h(6, 1.1) ** 2 - step, y))
        ring_ = ra + rb[::-1]; N = len(ring_); bm = bmesh.new(); lo = [bm.verts.new((x, y, z0)) for x, y in ring_]; hi = [bm.verts.new((x, y, z1)) for x, y in ring_]; bm.faces.new(hi[::-1]); bm.faces.new(lo); [bm.faces.new((lo[(i + 1) % N], lo[i], hi[i], hi[(i + 1) % N])) for i in range(N)]; bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = D.meshes.new('PLY%d' % k); bm.to_mesh(me); bm.free(); me.materials.append(pine(20 + k, ply=ac, pencil=k == 6)); o = D.objects.new('PLY%d' % k, me); S.collection.objects.link(o); o.parent = root
veneers(); slat('CLEAT0', -.60, -.51, -.255, .262, .018, .040, 4, (0, 0)); slat('CLEAT1', .46, .55, -.262, .25, .018, .040, 5, (0, 0))
nailm = mat('NAIL_FX', (.42, .40, .38), .30, metal=1, bump=.3, bump_scale=300, wear=.15); brass = mat('BRASS_FX', (.80, .52, .18), .18, metal=1)
def nail(p, d, bend, L=.075, r=.0021):
    """render script"""
    c = D.curves.new('NAIL', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 2; s = c.splines.new('POLY'); n = 9; s.points.add(n - 1); d, bend = V(d).normalized(), V(bend); pts = [V(p) + d * L * (i / (n - 1)) + bend * L * (i / (n - 1)) ** 2 for i in range(n)]
    for a, b in zip(s.points, pts): a.co = (*b, 1)
    c.materials.append(nailm); o = D.objects.new('NAIL', c); S.collection.objects.link(o); o.parent = root; bpy.ops.mesh.primitive_cylinder_add(radius=.0052, depth=.0016, vertices=14); h = bpy.context.object; h.data.materials.append(nailm); h.parent = root; h.location = pts[-1]; h.rotation_mode = 'XYZ'; h.rotation_euler = (pts[-1] - pts[-2]).to_track_quat('Z', 'Y').to_euler()
q = random.Random(9)
for x in (-.80, -.57, -.54, -.2, .14, .48, .53, .74): nail((x, -.262, .012), (q.uniform(-.3, .3), -1, q.uniform(.3, 1)), (q.uniform(-.6, .6), q.uniform(-.2, .5), q.uniform(-.7, .3)))
for x in (-.56, .50):
    for y in (-.18, .0, .19): nail((x + q.uniform(-.02, .02), y, .035), (q.uniform(-.25, .25), q.uniform(-.25, .25), 1), (q.uniform(-.9, .9), q.uniform(-.9, .9), -.25), .05)
velvet = mat('VELVET_FX', (.060, .004, .009), .95, bump=.9, bump_scale=700); bsdf(velvet).inputs['Sheen Weight'].default_value = .8; bsdf(velvet).inputs['Sheen Tint'].default_value = (.8, .15, .2, 1)
def rag(cx, cy, w, h, seed, over):
    """render script"""
    n = 60; q = random.Random(seed); me = D.meshes.new('RAG'); vs = []; fs = []
    for j in range(n):
        for i in range(n):
            u, v = i / (n - 1) - .5, j / (n - 1); x = cx + u * w * (1 + .25 * math.sin(v * 5 + seed)); y = cy - v * h * over; edge = -.278; nz = lambda f, k: float(_vn(np.array([u * f + seed * 3.7]), np.array([v * f * .7 + k]), seed + k)[0]) - .5; z = .028 + .034 * nz(6, 1) + .016 * nz(15, 2) + .006 * nz(37, 3)
            if y < edge: d = edge - y; y = edge - .012 - .5 * d; z = max(-.012, z - 1.0 * d)
            vs.append((x, y, z))
    for j in range(n - 1):
        for i in range(n - 1):
            u, v = (i + .5) / (n - 1) - .5, (j + .5) / (n - 1); r = max(abs(u) * 2, v) + .22 * (_vn(np.array([u * 9 + seed]), np.array([v * 9.]), seed)[0]);
            if r < 1.02: a = j * n + i; fs.append((a, a + 1, a + n + 1, a + n))
    me.from_pydata(vs, [], fs); me.materials.append(velvet); [setattr(p, 'use_smooth', True) for p in me.polygons]; o = D.objects.new('RAG', me); S.collection.objects.link(o); o.parent = root; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .0014; s = o.modifiers.new('u', 'SUBSURF'); s.levels = s.render_levels = 1
    for k in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0062, segments=16, ring_count=8); t = bpy.context.object; t.scale = (1, 1, .5); t.data.materials.append(brass); t.parent = root; t.location = (cx + (k - 1) * w * .3, cy - .018, .037); [setattr(p, 'use_smooth', True) for p in t.data.polygons]
rag(-.30, -.13, .30, .24, 3, 1.); rag(.27, -.17, .20, .17, 5, 1.); rag(.70, .02, .16, .12, 8, 1.)
def shelf(t):
    u = max(0, t - .98); w = math.exp(-u * .42) * (1 - math.exp(-u * 7)); go = 1 - math.exp(-u * .40)
    return dict(loc=(BP[0] + .10 * go, BP[1] - .15 * go, .016 + .014 * w * math.sin(7.4 * u) + .0018 * math.sin(2.1 * t)), rot=(-.060 * w * math.sin(7.4 * u + .5) + .005 * math.sin(1.7 * t), .030 * w * math.sin(6.3 * u) + .004 * math.sin(1.3 * t + 1), .20 - .13 * go))
bake(root, shelf); ev(1.0, 'the wave hits the plywood board, it rocks, nails scrape', (*BP, 0), .45)

for (x, y), t, k in ((K1, T1, 1.), (K2, T2, .8)):
    splash((x, y), t, .62 * k, .46 * k, 34, 16, .0065, int(t * 100), ice=40); splash((x, y), t + .01, 1.3 * k, .16, 40, 8, .005, int(t * 100) + 1, ice=16); ev(t, 'knee hits ice water', (x, y, 0), k)
    for j in range(4): ring((x, y), t + .16 * j, 3.0 - .45 * j, .013 - .002 * j, 2.8, 2)
for i in range(3): ring((BP[0] + .05, BP[1] + .1), 1.1 + .55 * i, 1.5, .005, 1.7, 2)
for n, (t, x, y, a) in enumerate(st): splash((x, y), t, .16, .045, 12, 5, .0032, n); ev(t, 'leather sole steps in slush', (x, y, 0), .3 + .3 * n / 22)

piv = D.objects.new('CAR_ROCK', None); S.collection.objects.link(piv); piv.location = (0, .8, .45); bpy.context.view_layer.update(); hr = D.objects['HEARSE_ROOT']; CAR = [o for o in D.objects if o.parent == hr and not o.name.startswith('WHEEL')]
for o in CAR: m = o.matrix_world.copy(); o.parent = piv; o.matrix_parent_inverse = piv.matrix_world.inverted(); o.matrix_world = m
print('TAKE car', [o.name for o in CAR])
def rock(t):
    u = max(0, t - JOLT); k = math.exp(-2.1 * u) * math.sin(10.5 * u); return dict(loc=(.018 * k, .8 + .004 * k, .45 - .010 * math.exp(-2.6 * u) * math.sin(13 * u)), rot=(.004 * math.exp(-2 * u) * math.sin(8 * u), .030 * k, .003 * k))
bake(piv, rock, 10.4); dr = D.objects['DOOR_REAR']; r0 = tuple(dr.rotation_euler); dr.rotation_mode = 'XYZ'
bake(dr, lambda t: (lambda u: dict(rot=(r0[0], r0[1], r0[2] - .11 * math.exp(-1.1 * u) * math.sin(4.2 * u))))(max(0, t - JOLT - .04)), 10.3); ev(JOLT, 'back slams into the hearse, body rocks on its springs', (-1.05, 3.1, 1.1), 1.); ev(JOLT + .5, 'tail door creaks on its hinge', (0, 3.9, 1.5), .5)
P = []; q = random.Random(31)
for i in range(700):
    y = q.uniform(-1.6, 3.75); z = q.choice([1.74, 1.05, .45, 1.74]) + q.uniform(-.03, .03); x = {True: -.80, False: -1.06}[z > 1.5]; P.append(((x, y, z), (q.uniform(-1.5, -.2), q.uniform(-.3, .3), q.uniform(-.2, .9)), JOLT + .02 + q.random() ** 2 * .6, q.uniform(.0015, .0045), .25, (1, 1, 1)))
swarm(P, 'drop', 'SHAKEN'); ev(JOLT + .45, 'shaken water drops patter on the floor', (-1.4, 2, 0), .5)
for i in range(9): ring((-1.35 - .5 * q.random(), q.uniform(-.6, 3.6)), JOLT + .45 + .06 * i, .4, .004, .8, 2)
for i, t in enumerate((.22, 2.75, 4.3, 6.8, 8.6, 11.3)):
    p = ((-2.2, -4.9), (-1.35, -4.9), (-1.0, -4.3), (-2.3, -2.2), (-1.9, -.4), (-1.9, 1.4))[i]; ev(drip((*p, 3.0), t - .78), 'drip', (*p, 0), .2)

cover(); gun, gparts = silver_gun(); hid = (ANTHONY_MUZZLE[0], ANTHONY_MUZZLE[1] + .02, COVER_TOP - .16); poses = []
for m, a in ((hid, (-2.6, 4.34, 1.05)), (V(ANTHONY_MUZZLE) + V((0, 0, .004)), (-2.6, 4.30, 1.47)), (ANTHONY_MUZZLE, ANTHONY_AT_WILSON)): poses.append(aim(gun, tuple(m), a))
def rise(t):
    k = ease((t - 13.1) / 2.3); j = ease((t - 15.0) / .9); u = max(0, t - 13.4); s = min(1, u)
    a, b, c = poses; L_ = lerp(V(a[0]), V(b[0]), k).lerp(V(c[0]), j); R_ = V(a[1]).lerp(V(b[1]), k).lerp(V(c[1]), j); return dict(loc=L_ + V((noise(t, 5, 2.6), 0, .7 * noise(t, 6, 3.1))) * .0016 * s, rot=(R_.x, R_.y + .006 * s * noise(t, 7, 2.8), R_.z + .008 * s * noise(t, 8, 1.9)))
bake(gun, rise); ev(13.9, 'leather creak, nickel pistol slides up over wood', ANTHONY_MUZZLE, .35); ev(15.0, 'safety clicks off', ANTHONY_MUZZLE, .5)

def exclude(lamp, names):
    c = D.collections.new('NOT_' + lamp.name); L_ = [o for o in D.objects if o.type == 'MESH' and any(o.name.startswith(n) for n in names)]; [c.objects.link(o) for o in L_]; lamp.light_linking.receiver_collection = c
    for co in c.collection_objects: co.light_linking.link_state = 'EXCLUDE'
CARN = [o.name for o in D.collections['HEARSE'].all_objects if o.type == 'MESH']
light('SPOT', (-3.05, -1.70, 1.35), 105, (.80, .90, 1), .05, (-1.45, -5.0, 0), 62, .6, name='KEY_KNEES')
exclude(D.objects['KEY_KNEES'], CARN)
k = light('SPOT', (-3.0, 8.8, 4.3), 2300, (.80, .90, 1), .08, (-1.75, -1.4, 0), 40, .6, name='KEY_LANE'); exclude(k, CARN)
light('SPOT', (-3.4, 8.6, 3.2), 75, (.80, .90, 1), .20, (-1.0, 1.0, .9), 30, .8, name='KEY_CAR')
g = light('SPOT', (-2.35, 5.35, 1.95), 0, (.86, .93, 1), .035, tuple(ANTHONY_MUZZLE), 26, .7, name='KEY_GUN'); anim(g.data, 'energy', [(0, 9), (18, 9)])
light('SPOT', (-1.3, 7.4, 2.6), 11, (1, .62, .30), .05, (-1.5, 5.6, 1.1), 85, .6, name='KEY_WARM')
c = light('AREA', (-1.02, 3.02, 2.10), 7., (.86, .93, 1), .34, tuple(ANTHONY_MUZZLE), name='KEY_NICKEL'); c.data.shape = 'RECTANGLE'; c.data.size_y = .10; w_ = light('AREA', (-1.75, 4.75, 1.62), 1.6, (1, .56, .24), .10, tuple(ANTHONY_MUZZLE), name='KEY_COFFINRIM'); only = D.collections.new('ONLY_GUN'); [only.objects.link(o) for o in gparts]; c.light_linking.receiver_collection = only; w_.light_linking.receiver_collection = only
D.collections['叉车'].hide_render = True

bpy.context.view_layer.update(); L_ = [o for o in D.collections['灯_吊灯'].objects]; alive = []
for p in ((-6, 31), (0, 43), (-6, 17)): alive.append(min(L_, key=lambda o: (o.matrix_world.translation.xy - V(p)).length + (99 if '灭' in o.name else 0)))
for o in L_: o.hide_render = o not in alive
D.collections['灯箱招牌'].hide_render = True; tubes(.35)

for m in {sl.material for o in D.collections['HEARSE'].all_objects if o.type == 'MESH' for sl in o.material_slots if sl.material and sl.material.node_tree}:
    N = m.node_tree.nodes
    for n in list(N):
        c_, e_ = (n.inputs['Color'], n.inputs['Strength']) if n.type == 'EMISSION' else (n.inputs['Emission Color'], n.inputs['Emission Strength']) if n.type == 'BSDF_PRINCIPLED' else (None, None)
        if not e_ or e_.is_linked or e_.default_value <= 0 or c_.default_value[0] < 2 * c_.default_value[1]: continue
        lp = N.new('ShaderNodeLightPath'); a = N.new('ShaderNodeMath'); a.operation = 'MAXIMUM'; b = N.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = e_.default_value; LK = m.node_tree.links; LK.new(lp.outputs['Is Camera Ray'], a.inputs[0]); LK.new(a.outputs[0], b.inputs[0]); LK.new(b.outputs[0], e_); print('TAKE tail lamp', m.name)
        for t_, v_ in ((0, 1.), (11.6, 1.), (12.6, 0.)): a.inputs[1].default_value = v_; a.inputs[1].keyframe_insert('default_value', frame=fr(t_))

camera([(0, (-1.02, -6.50, .33)), (1.6, (-1.22, -6.46, .32)), (3.4, (-1.60, -6.40, .30)), (5.0, (-2.05, -6.22, .28)), (6.3, (-2.38, -5.35, .56)), (7.7, (-2.48, -3.95, .82)), (9.2, (-2.52, -1.95, .92)), (10.6, (-2.62, -.75, .94)), (12.0, (-2.66, .35, 1.08)), (13.3, (-2.60, 1.70, 1.25)), (14.6, (-2.44, 2.72, 1.335)), (16.0, (-2.30, 3.36, 1.358)), (18, (-1.86, 3.775, 1.372))],
       [(0, (-1.55, -4.80, .03)), (1.6, (-1.60, -4.85, .03)), (3.4, (-1.68, -5.05, .02)), (5.0, (-1.86, -4.55, .02)), (6.3, (-1.78, -3.2, .02)), (7.7, (-1.72, -1.6, .02)), (9.2, (-1.62, 1.0, .02)), (10.25, (-1.42, 2.75, .12)), (10.8, (-1.26, 3.05, .55)), (12.0, (-1.38, 3.8, .95)), (13.3, (-1.50, 4.15, 1.27)), (14.6, (-1.57, 4.22, 1.35)), (16.0, (-1.53, 4.24, 1.354)), (18, (-1.475, 4.235, 1.348))],
       [(0, 46), (3.4, 50), (6.2, 50), (9, 56), (12, 58), (14.6, 68), (18, 96)], hand=.40, seed=11, roll=[(0, 1.0), (6, -.4), (12, 0), (18, .5)], shakes=[(T1, .45, .16), (T2, .25, .14), (JOLT, .35, .16)])
look.wear(1.0, skip=('SLUSH', 'WET')); look.lowkey(key=['KEY'], fill=.02); hall(1, fill=.0025); look.haze(.009, box=((-7, -9, 0), (3.5, 12, 5.8)))
F = lambda t: round(fr(t))
look.camera(S.camera, focus=[(1, (-1.45, -5.1, .03)), (F(1.4), (-1.55, -5.0, .03)), (F(3.2), (-1.62, -5.40, .03)), (F(4.6), (-1.80, -5.30, .03)), (F(5.7), (-1.80, -3.4, .01)), (F(7.6), (-1.74, -1.9, .01)), (F(9.2), (-1.62, .3, .01)), (F(10.4), (-1.30, 2.9, .5)), (F(12.4), (-1.45, 4.07, 1.2)), (F(13.6), ANTHONY_MUZZLE)], depth=.36, frames=(1, S.frame_end))
if os.environ.get('FILM_SUBS'): json.dump(sorted(EV, key=lambda e: e['t']), open(os.path.join(HERE_, 'events.json'), 'w'), indent=0)
sub('Sal', '是他干的！', 'It was him!', 1.3, 3.0); sub('Sal', '我只是钉了一块隔板！', 'I just built the shelf!', 3.6, 6.2)
T.name_card('Anthony', start=F(15.2), end=F(17.7), loc=(0, 0, -5)); sub('Anthony', '全都往后退！', 'Everybody back!', 15.4, 17.7)
finish()
