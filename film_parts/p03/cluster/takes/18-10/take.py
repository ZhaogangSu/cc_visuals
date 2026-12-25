import sys, os; HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE_, '..')); from props18 import *; from floor18 import floor, breath, drip; from dress18 import dress, prop, _lib; from prints18 import prints, lay_skin; sys.path.insert(0, HERE_); from fx import *
import look
begin(11); EV = []
for o in D.objects:
    if o.name.startswith('软帘'): o.hide_viewport = True
hide('白大褂铺车', '白大褂', 'WetFloorSign', '件_WetFloorSign_01_i.001', '软帘')
for n in ('灯光_室外', '警车'):
    c = D.collections[n]; c.hide_render = False
    for o in c.all_objects: print('TAKE', n, o.name, o.type, o.hide_render, [round(x, 1) for x in o.matrix_world.translation], round(o.data.energy, 1) if o.type == 'LIGHT' else '')
def ev(t, what, where, force): EV.append(dict(t=round(t, 3), what=what, where=[round(x, 2) for x in where], force=round(force, 2)))

floor(patches=[(-2.6, 8.4, -.6, 11.4), (-2.3, 16.8, 0., 21.2), (-2.6, 28.5, -.6, 33.2)], wet=.46); dress('gate', offset=(-1.75, 0), skip=('hand_truck', 'WetFloor'))

RUN = [(-.6, 8.4), (0, 10.9), (1.75, 17.4), (2.35, 19.9), (2.75, 20.6), (3.15, 21.2), (4.0, 24.4), (5.0, 28.9), (5.55, 31.3), (5.95, 32.0), (6.35, 32.6), (7.2, 35.8), (8.2, 40.6), (9.05, 45.2), (9.6, 48.4)]
XX = [(9, -1.75), (15, -1.35), (20, -1.15), (26, -1.75), (32, -1.55), (39, -2.05), (45, -2.38), (48, -2.40)]
yy = lambda t: track(RUN, t); xx = lambda y: track(XX, y)
F1, F2 = 2.10, 5.35
def foot(t, side, off=0., ax=0.): y = yy(t) + off; x = xx(y); return (x + .075 * side + ax, y, math.pi / 2 + .06 * side + random.Random(int(t * 1000)).uniform(-.18, .18), side)
A = [(.10 + .235 * i) for i in range(7)]; B = [3.12, 3.38, 3.62, 3.86, 4.10, 4.34, 4.58, 4.80]; C_ = [6.30, 6.58, 6.84, 7.08, 7.32, 7.56, 7.80, 8.04, 8.28, 8.52, 8.76, 8.98]
Z1, Z2 = (16.9, 21.0), (28.6, 32.4)
lay_skin([(-1.74, 8.6), (-1.6, 12), (xx(16.7), 16.7)], 1.35, .60, over=.35, res=.012)
lay_skin([(xx(21.2), 21.2), (xx(25), 25), (xx(28.4), 28.4)], 1.35, .60, over=.35, res=.012)
lay_skin([(xx(32.6), 32.6), (xx(36), 36), (xx(39.4), 39.4)], 1.35, .55, over=.35, res=.012); lay_skin([(xx(39.9), 39.9), (xx(43), 43), (xx(46.4), 46.4)], 1.35, .55, over=.35, res=.012)
def run(ts, first, seed, bare=None):
    fe = [foot(t, first * (1 if i % 2 == 0 else -1)) for i, t in enumerate(ts)]
    for k in range(0, len(ts), 4):
        a = [(t, f) for t, f in zip(ts[k:k + 4], fe[k:k + 4])]
        for kind, sel in (('pointed', [x for x in a if x[1][3] != bare]), ('sneaker', [x for x in a if x[1][3] == bare])):
            if sel: prints(kind=kind, feet=[x[1] for x in sel], times=[x[0] for x in sel], skin=False, ring=kind == 'pointed')
    for i, (t, (x, y, h, s)) in enumerate(zip(ts, fe)):
        splash((x, y - .05), t, .55, .26, 16, 9, .0055, seed + i, dirv=(0, 1.6)); swarm_mist((x, y), t, seed + i); ev(t, 'running leather sole slaps water' if s != bare else 'wet sock slaps water', (x, y, 0), .55)
def swarm_mist(xy, t0, seed, n=70, v=3.2):
    q = random.Random(seed + 900); swarm([((xy[0] + q.uniform(-.05, .05), xy[1], .01), (q.uniform(-1.1, 1.1), q.uniform(-.4, 1) * v, q.uniform(.2, 1.9)), t0 + q.uniform(0, .04), q.uniform(.0010, .0030), .8, (1, 1, 1)) for _ in range(n)], 'drop', 'SPRAY')

def fall_zone(z, x0, ts, tf, seed, y_skid, y_fall, side):
    s = Slush((x0 - .95, x0 + .95), z, .0085, .026, lambda X, Y: np.clip(1.15 - .7 * np.clip((np.abs(X - x0) - .45) / .5, 0, 1), 0, 1.15), seed); q = random.Random(seed)
    P = [(x0 + .07 * side + .20 * u ** 2 * side, lerp(y_skid, y_fall, u), lerp(ts, tf, u ** .8)) for u in [i / 14 for i in range(15)]]; s.skid(P, .036)
    P2 = [(x0 - .11 * side - .06 * math.sin(3 * u), lerp(y_skid + .55, y_fall + .1, u), lerp(ts + .10, tf, u ** .8)) for u in [i / 10 for i in range(11)]]; s.skid(P2, .030)

    s.skid([(x0 + .16 * side, y_fall - .1, tf), (x0 + .10 * side, y_fall + .55, tf + .12), (x0 - .02, y_fall + 1.25, tf + .40)], .17); s.dent(x0 - .30 * side, y_fall + .95, .055, .13, .5 * side, tf + .10); s.dent(x0 + .34 * side, y_fall + 1.15, .055, .12, -.6 * side, tf + .15); s.dent(x0 - .16, y_fall + 1.55, .07, .11, .1, tf + .55); s.dent(x0 + .13, y_fall + 1.62, .07, .11, -.1, tf + .62); s.build('SLUSH_fall')
    ev(ts, 'leather sole loses its grip, long squeal', (x0, y_skid, 0), .7); ev(tf, 'a heavy man falls flat in ice water', (x0, y_fall, 0), 1.); ev(tf + .55, 'scrambles up on hands and knees', (x0, y_fall + 1.5, 0), .6)
    for k in range(26):
        u = k / 25; x, y, t = x0 + .08 * side, lerp(y_skid, y_fall, u), lerp(ts, tf, u ** .8); w = random.Random(seed * 100 + k); swarm([((x, y, .01), (w.choice((-1, 1)) * w.uniform(.5, 1.9), w.uniform(.6, 3.4), w.uniform(.5, 1.9)), t + w.uniform(0, .02), w.uniform(.0014, .0050), .5, (1, 1, 1)) for _ in range(34)], 'drop', 'SKIDSPRAY')
    splash((x0, y_fall + .35), tf, 1.25, .85, 40, 22, .0085, seed, dirv=(0, 1.8), ice=90); splash((x0, y_fall + .2), tf + .03, 1.9, .30, 50, 12, .006, seed + 1, dirv=(0, 1.2), ice=40); splash((x0, y_fall + .9), tf + .12, .9, .55, 26, 14, .007, seed + 2, dirv=(0, 1.5))
    for j in range(3): ring((x0, y_fall + .4), tf + .15 * j, 3.2 - .5 * j, .012, 2.0, 2)
xf1, xf2 = xx(19), xx(30.8)
fall_zone(Z1, xf1, 1.68, F1, 21, 17.1, 18.9, 1); fall_zone(Z2, xf2, 4.92, F2, 33, 28.8, 30.5, -1)
burst((xf1, 19.1), F1 + .02, 1500, 2.2, 1.15, .0058, 'scale', 5, (0, 1.9), .03, .5); burst((xf2, 30.8), F2 + .02, 1700, 2.2, 1.25, .0058, 'scale', 6, (0, 1.9), .03, .5)
litter((-2.6, -.6), (8, 46), 1500, .0055, 8, z=.007, kind='scale'); litter((-2.7, -.5), (8, 46), 900, .007, 9, z=.008)
run(A, 1, 300); run(B, -1, 400); run(C_, 1, 500, bare=-1)
for i, t in enumerate(C_): y = yy(t); burst((xx(y), y), t, 90, .7, .45, .0052, 'scale', 700 + i, (0, 2.6), .25, .25)

kinds = [k for k in (_lib().get('plastic_crate_02'), D.objects.get('泡沫箱_空'), _lib().get('plastic_crate_03'), D.objects.get('泡沫箱_空'), D.objects.get('鱼箱_蓝')) if k]; print('TAKE boxes', [(o.name, [round(x, 2) for x in o.dimensions]) for o in kinds])
def stack(cx, cy, tf, seed, side):
    q = random.Random(seed); n = 0; hz = []
    for col in range(2):
        z = 0
        for lev in range(3):
            s = kinds[(seed + n) % len(kinds)]; o = D.objects.new('KNOCKED', s.data); S.collection.objects.link(o); o.scale = s.scale; b = [V(c) for c in s.bound_box]; sc = s.scale.copy(); lo = V([min(p[i] for p in b) * sc[i] for i in range(3)]); hi = V([max(p[i] for p in b) * sc[i] for i in range(3)]); mid = (lo + hi) / 2; h = hi.z - lo.z; o.scale = sc
            c0 = V((cx + q.uniform(-.03, .03), cy + col * .52 + q.uniform(-.02, .02), z + h / 2)); rz = q.uniform(-.12, .12); z += h; t0 = tf + .05 + .07 * col - .015 * lev; vz = q.uniform(.6, 1.8) * (.5 + .4 * lev); vx = side * q.uniform(.4, 1.3); vy = q.uniform(1.6, 3.4) * (.5 + .25 * lev); turns = q.choice((1, 1, 2)) if lev else 1; ax = q.choice((-1, 1))
            T_ = (vz + math.sqrt(vz * vz + 19.6 * max(0, c0.z - h / 2))) / 9.8; T_ = max(.25, T_); rzz = q.uniform(-.7, .7); half = hi - lo
            def f(t, c0=c0, rz=rz, t0=t0, vz=vz, vx=vx, vy=vy, T_=T_, turns=turns, rzz=rzz, mid=mid, half=half):
                u = max(0, t - t0); k = min(1, u / T_); s_ = max(0, u - T_); sl = .35 * (1 - math.exp(-4 * s_)); a = -turns * math.pi / 2 * k ** .9; rest = half.y / 2 if turns % 2 else half.z / 2
                a += .10 * math.exp(-6 * s_) * math.sin(16 * s_) * (s_ > 0); lift = abs(math.sin(a)) * half.y / 2 + abs(math.cos(a)) * half.z / 2; z = max(lift, c0.z + vz * min(u, T_) - 4.9 * min(u, T_) ** 2) if s_ == 0 else lift; c = V((c0.x + vx * (min(u, T_) + sl * .5), c0.y + vy * (min(u, T_) + sl), z)); e = Euler((a, 0, rz + rzz * (k + .3 * (1 - math.exp(-4 * s_)))))
                return dict(loc=c - e.to_matrix() @ mid, rot=tuple(e))
            bake(o, f, max(0, t0 - .1), min(11, t0 + T_ + 1.6)); ev(t0 + T_, 'crate hits the wet floor', (c0.x, c0.y + vy * T_, 0), .6); n += 1; splash((c0.x + vx * T_, c0.y + vy * T_), t0 + T_, .5, .2, 16, 7, .005, 60 + n)
def spill(cx, cy, tf, seed, side, n=13):
    q = random.Random(seed); src = [m for m in (D.meshes.get(k) for k in ('Object_0.028', 'Object_0.029', 'Object_0.004', 'Object_0.028')) if m]
    for k in range(n):
        o = D.objects.new('SPILLED', src[k % len(src)]); S.collection.objects.link(o); o.scale = (.86,) * 3; c0 = V((cx + q.uniform(-.2, .2), cy + q.uniform(-.1, .7), q.uniform(.55, .95))); v = V((side * q.uniform(-1.1, .9), q.uniform(.9, 3.2), q.uniform(.6, 2.2))); t0 = tf + q.uniform(.06, .16); T_ = (v.z + math.sqrt(v.z ** 2 + 19.6 * c0.z)) / 9.8; r0 = V((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(-3, 3))); w = V((q.uniform(-9, 9), q.uniform(-9, 9), q.uniform(-4, 4)))
        def f(t, c0=c0, v=v, t0=t0, T_=T_, r0=r0, w=w):
            u = max(0, t - t0); a = min(u, T_); b = max(0, u - T_); sl = .16 * (1 - math.exp(-5 * b)); e = r0 + w * a; g = 1 - math.exp(-14 * b); z = max(.008, c0.z + v.z * a - 4.9 * a * a) if b == 0 else .008 + .05 * math.exp(-7 * b) * abs(math.sin(17 * b)); near = lambda x: round(x / math.tau) * math.tau
            return dict(loc=(c0.x + v.x * (a + sl), c0.y + v.y * (a + sl), z), rot=(lerp(e.x, near(r0.x + w.x * T_), g), lerp(e.y, near(r0.y + w.y * T_), g), e.z + .5 * w.z * sl))
        bake(o, f, max(0, t0 - .1), min(11, t0 + T_ + 1.2)); show(o, t0); splash((c0.x + v.x * T_, c0.y + v.y * T_), t0 + T_, .3, .12, 8, 4, .004, seed * 50 + k)
    ev(tf + .5, 'wet fish slap on concrete', (cx, cy + 1, 0), .5)
def topple(src, x, y, rz, t0, side, dur=.62):
    if not src: print('TAKE no source for topple'); return
    o = D.objects.new('TOPPLED', src.data); S.collection.objects.link(o); o.scale = src.scale; hw = max(abs(c[0]) for c in src.bound_box) * abs(src.scale[0]); P = V((x + side * hw, y, 0))
    def f(t):
        u = max(0, t - t0); k = min(1, u / dur); b = max(0, u - dur); a = side * (math.pi / 2 * k ** 2.4 - .13 * math.exp(-5 * b) * abs(math.sin(13 * b))); r = Matrix.Rotation(a, 3, 'Y'); sl = side * .22 * (1 - math.exp(-4 * b)); c = P + r @ (V((x, y, 0)) - P) + V((sl, .25 * min(u, dur) + .10 * (1 - math.exp(-4 * b)), 0)); return dict(loc=c, rot=tuple((r @ Matrix.Rotation(rz, 3, 'Z')).to_euler()))
    bake(o, f, max(0, t0 - .1), min(11, t0 + dur + 1.4)); splash((x + side * .8, y), t0 + dur, .7, .3, 20, 10, .006, int(y * 10)); ev(t0 + dur, 'heavy steel thing crashes over', (x, y, 0), .9)
stack(xf1 - .92, 19.5, F1, 0, -1); spill(xf1 - .92, 19.5, F1, 8, -1); topple(_lib().get('hand_truck'), xf1 - .95, 18.55, .15, F1 - .05, -1)
stack(xf2 + 1.05, 31.0, F2, 1, 1); spill(xf2 + 1.05, 31.0, F2, 9, 1)
SCY = 25.6; topple(D.objects.get('台秤'), xx(SCY) + .92, SCY, 0., 4.05, 1)

leather = mat('LOAFER', (.030, .013, .008), .20, bump=.10, bump_scale=260, wear=.08, coat=.8); lining = mat('LOAFER_IN', (.30, .17, .08), .7); solem = mat('LOAFER_SOLE', (.20, .10, .045), .38, wear=.15, bump=.2, bump_scale=60)
def loafer():
    root = D.objects.new('LOAFER', None); S.collection.objects.link(root); L = .305; nu, nv = 60, 36
    W = lambda s: track([(0, .012), (.03, .024), (.12, .033), (.30, .031), (.45, .034), (.64, .047), (.78, .044), (.90, .029), (.97, .013), (1, .002)], s); H = lambda s: track([(0, .056), (.05, .063), (.20, .060), (.36, .056), (.46, .064), (.56, .058), (.70, .044), (.84, .033), (.94, .024), (1, .012)], s); Zs = lambda s: track([(0, .024), (.25, .022), (.45, .010), (.65, .003), (.85, .006), (1, .014)], s)
    vs = []; fs = []; mi = []
    for i in range(nu + 1):
        s = i / nu; w, h, zb = W(s), H(s), Zs(s)
        for j in range(nv):
            a = j / nv * math.tau; c, d = math.cos(a), math.sin(a); p = .72 if d > 0 else .45; x = w * math.copysign(abs(c) ** p, c) * (1 - .10 * max(0, d)); z = zb + (h - zb) * (.42 + .58 * max(0, d) ** .85 if d > 0 else .42 * (1 - abs(d) ** .5)); vs.append((x + .006 * math.sin(s * math.pi), s * L, z))
    for i in range(nu):
        for j in range(nv):
            s = (i + .5) / nu; d = math.sin((j + .5) / nv * math.tau); lim = .66 + 1.0 * max(0, (s - .36) / .13) ** 2
            if .04 < s < .49 and d > lim: continue
            k = (j + 1) % nv; fs.append((i * nv + j, i * nv + k, (i + 1) * nv + k, (i + 1) * nv + j))
    me = D.meshes.new('UPPER'); me.from_pydata(vs, [], fs); me.materials.append(leather); me.materials.append(lining); [setattr(p, 'use_smooth', True) for p in me.polygons]; o = D.objects.new('UPPER', me); S.collection.objects.link(o); o.parent = root; bm = __import__('bmesh').new(); bm.from_mesh(me); __import__('bmesh').ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0026; so.offset = -1; so.material_offset = 1; su = o.modifiers.new('u', 'SUBSURF'); su.levels = su.render_levels = 1
    def slab(name, s0, s1, dz, grow, m):
        n = 48; vs = []
        for top in (0, 1):
            for sd in (1, -1):
                for i in range(n): s = lerp(s0, s1, (i if sd > 0 else n - 1 - i) / (n - 1)); vs.append((sd * (W(s) + grow) + .006 * math.sin(s * math.pi), s * L + (.004 if s > .98 else -.004 if s < .02 else 0), (Zs(s) + .001 if top else (Zs(s) - dz if dz < .015 else 0.))))
        N = 2 * n; fs = [tuple(range(N))[::-1], tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]; me = D.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(m); o = D.objects.new(name, me); S.collection.objects.link(o); o.parent = root; b = o.modifiers.new('b', 'BEVEL'); b.width = .0012; b.segments = 2; b.limit_method = 'ANGLE'
    slab('SOLE', .0, 1., .0055, .0035, solem); slab('HEEL', .0, .245, .03, .0025, mat('LOAFER_HEEL', (.018, .012, .010), .35, coat=.4))
    def band(s0, s1, a0, a1, off, m, n=26, k=6):
        vs = []; fs = []
        for i in range(k + 1):
            for j in range(n + 1):
                a = lerp(a0, a1, j / n); s = lerp(s0, s1, i / k) - .03 * math.sin(a) ** 6; w, h, zb = W(s), H(s), Zs(s); c, d = math.cos(a), math.sin(a); vs.append(((w + off) * math.copysign(abs(c) ** .72, c) * (1 - .10 * d) + .006 * math.sin(s * math.pi), s * L, zb + (h - zb) * (.42 + .58 * max(0, d) ** .85) + off))
        for i in range(k):
            for j in range(n): q = i * (n + 1) + j; fs.append((q, q + 1, q + n + 2, q + n + 1))
        me = D.meshes.new('BAND'); me.from_pydata(vs, [], fs); me.materials.append(m); [setattr(p, 'use_smooth', True) for p in me.polygons]; o = D.objects.new('BAND', me); S.collection.objects.link(o); o.parent = root; so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0025; so.offset = 0
    band(.50, .60, .12, math.pi - .12, .0022, leather)
    c = D.curves.new('SEAM', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .0013; sp = c.splines.new('POLY'); pts = []
    for i in range(61):
        u = i / 60; s = .56 + .33 * math.sin(math.pi * u); a = lerp(.62, math.pi - .62, u); w, h, zb = W(s), H(s), Zs(s); cc, d = math.cos(a), math.sin(a); pts.append((w * math.copysign(abs(cc) ** .72, cc) * (1 - .1 * d) + .006 * math.sin(s * math.pi), s * L, zb + (h - zb) * (.42 + .58 * d ** .85) + .0008))
    sp.points.add(len(pts) - 1)
    for a, b in zip(sp.points, pts): a.co = (*b, 1)
    c.materials.append(leather); o = D.objects.new('SEAM', c); S.collection.objects.link(o); o.parent = root; return root
sh = loafer(); SP = V((xf2 + .17, 31.55, 0)); TS = F2 + .06
def shoe(t):
    u = max(0, t - TS); fly = min(1, u / .42); s = max(0, u - .42); z = 1.35 * u - 4.9 * u * u * .66 if fly < 1 else 0; ang = 9.5 * (1 - math.exp(-u * .75)) / .75; c = V((lerp(xf2, SP.x, fly) + .10 * (1 - math.exp(-2.5 * s)), lerp(30.6, SP.y, fly) + .75 * (1 - math.exp(-2.2 * s)), max(0, z) + .0025)); r = Matrix.Rotation(ang, 3, 'Z'); w = math.exp(-2.2 * s); e = Euler((.9 * (1 - fly) + .05 * w * math.sin(17 * s), .5 * (1 - fly) + .12 * w * math.sin(13 * s + 1), 0)).to_matrix(); p = c - r @ V((.0, .15, 0)); q = (r @ e).to_euler(); return dict(loc=p, rot=tuple(q), hide=t < TS)
bake(sh, shoe)
for o in sh.children: show(o, TS)
for k in range(4): ring((SP.x + .08, SP.y + .3), TS + .42 + .28 * k, .8, .005, 1.1, 2)
splash((SP.x, SP.y), TS + .42, .4, .16, 16, 7, .005, 91); ev(TS + .42, 'lost loafer lands and spins on wet concrete', (*SP[:2], 0), .5)

cm = next((o for o in D.objects if o.name.startswith('软帘')), None); cmat = cm.data.materials[0] if cm and cm.type == 'MESH' and cm.data.materials else mat('STRIP', (.75, .82, .85), .12, trans=.9, ior=1.4); HIT = 9.08; HX = -2.40
for i in range(32):
    x = -3.18 + i * .20; vs = []; n = 46; ww = .125
    for j in range(n + 1):
        for k in range(5): vs.append(((k / 4 - .5) * 2 * ww, .012 * math.cos((k / 4 - .5) * 2.6) + (.012 if i % 2 else 0), -4.46 * j / n))
    me = D.meshes.new('STRIP'); me.from_pydata(vs, [], [(j * 5 + k, j * 5 + k + 1, (j + 1) * 5 + k + 1, (j + 1) * 5 + k) for j in range(n) for k in range(4)]); me.materials.append(cmat); [setattr(p, 'use_smooth', True) for p in me.polygons]; o = D.objects.new('STRIP', me); S.collection.objects.link(o); d = x - HX; near = math.exp(-(d / .55) ** 2); q = random.Random(i); a0 = .10 + .55 * near; w = q.uniform(2.6, 3.2); sgn = 1 if d >= 0 else -1; dl = .05 * abs(d) / .2

    o.shape_key_add(name='B'); k1 = o.shape_key_add(name='bend')
    for v in k1.data: h = -v.co.z / 4.46; v.co.y -= .55 * h ** 3; v.co.z += .10 * h ** 3
    def f(t, a0=a0, w=w, sgn=sgn, near=near, dl=dl, i=i):
        u = max(0, t - HIT - dl); idle = .010 * math.sin(1.4 * t + i); return dict(loc=(x_[i], 47.86, 4.50), rot=(a0 * math.exp(-.55 * u) * math.sin(w * u * .5 + .0) * (1 if u else 0) + idle, -sgn * .13 * near * min(1, u * 5) * math.exp(-.25 * u), .5 * near * sgn * math.exp(-1.2 * u) * math.sin(5 * u)))
    x_ = globals().setdefault('x_', {}); x_[i] = x; bake(o, f, step=1 if near > .01 else 6)
    for fr_i in range(1, S.frame_end + 1) if near > .01 else (): t = (fr_i - 1) / FPS; u = max(0, t - HIT - dl); k1.value = max(-1, min(1, .95 * near * math.exp(-1.1 * u) * math.sin(6 * u))) ; k1.keyframe_insert('value', frame=fr_i)
ev(HIT, 'bursts through the plastic strip curtain', (HX, 47.8, 1.2), .9); burst((HX, 47.6), HIT, 1500, 2.2, 1.5, .0052, 'scale', 44, (0, 2.0), .35, .75);
splash((HX, 47.4), HIT, .9, .4, 24, 12, .006, 46, dirv=(0, 2))

for i, y in enumerate((19.5, 29.5, 39.5)): light('SPOT', (-2.6 + .5 * (i % 2), y, 4.6), 620, (.80, .90, 1), .10, (-1.5, y - 7.6, 0), 74, .7, name='KEY_%d' % i)
def pulse(t, ph): u = (t * 1.55 + ph) % 1; return max(math.exp(-((u - .10) / .035) ** 2), math.exp(-((u - .24) / .035) ** 2), .03)
for nm, col, x, ph in (('KEY_RED', (1, .03, .02), 1.6, 0.), ('KEY_BLUE', (.03, .10, 1), -5.2, .5)):
    for part, loc, to, e, sp in (('far', (x, 62, 2.6), (-1.8, 34, 0), 26000, 40), ('near', (x * .9, 55, 1.7), (-2.0, 46, .2), 3200, 70)):
        l = light('SPOT', loc, e, col, .12, to, sp, .5, name=nm + part); anim(l.data, 'energy', [((k) / FPS, e * pulse(k / FPS, ph)) for k in range(S.frame_end + 1)])

for o in list(D.collections['警车'].all_objects): o.hide_render = True
for o in [o for o in D.collections['灯光_室外'].all_objects if o]:
    if o.name.startswith(('警灯', '钠灯', '壁灯')): o.hide_render = True
nt = D.materials['远窗'].node_tree
for n in nt.nodes:
    if n.type == 'EMISSION':
        for l in list(n.inputs['Strength'].links): nt.links.remove(l)
        n.inputs['Strength'].default_value = .02
hm = D.materials.new('HEADLAMP'); hm.use_nodes = True; hn = hm.node_tree.nodes; hn.clear(); he = hn.new('ShaderNodeEmission'); he.inputs[0].default_value = (1, .90, .74, 1); he.inputs[1].default_value = 30; ho = hn.new('ShaderNodeOutputMaterial'); hm.node_tree.links.new(he.outputs[0], ho.inputs[0])
hd = D.meshes.new('LAMP'); hd.from_pydata([(.085 * math.cos(a * math.tau / 24), 0, .055 * math.sin(a * math.tau / 24)) for a in range(24)], [], [tuple(range(24))]); hd.materials.append(hm)
for i, (x, y, rz) in enumerate(((-4.9, 60.6, -.30), (-2.0, 58.4, -.05), (1.15, 60.2, .22), (4.0, 62.8, .42))):
    M_ = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z'); c = D.objects.new('POLICE_%d' % i, D.objects['警车0'].data); S.collection.objects.link(c); c.matrix_world = M_; b = D.objects.new('POLICE_BAR_%d' % i, D.objects['警车0_灯条'].data); S.collection.objects.link(b); b.matrix_world = M_ @ Matrix.Translation((0, .25, 1.76)); ph = (.0, .37, .62, .85)[i]
    for sl in b.material_slots:
        if sl.material and sl.material.name.startswith('警灯'):
            red = '红' in sl.material.name; m = sl.material.copy(); sl.link = 'OBJECT'; sl.material = m
            for n in m.node_tree.nodes:
                if n.type == 'EMISSION':
                    for l in list(n.inputs['Strength'].links): m.node_tree.links.remove(l)
                    for k in range(210, S.frame_end + 1): n.inputs['Strength'].default_value = .4 + 14 * pulse(k / FPS, ph + (0 if red else .5)); n.inputs['Strength'].keyframe_insert('default_value', frame=k)
    for red in (1, 0):
        l = light('POINT', tuple(M_ @ V((.35 if red else -.35, -.75, 2.05))), 0, (1, .03, .02) if red else (.03, .10, 1), .08, name='KEY_BAR'); anim(l.data, 'energy', [(k / FPS, 150 * pulse(k / FPS, ph + (0 if red else .5))) for k in range(210, S.frame_end + 1)])
    for sx in (-.72, .72):
        h = D.objects.new('HEADLAMP', hd); S.collection.objects.link(h); h.matrix_world = M_ @ Matrix.Translation((sx, -2.44, .80)); light('SPOT', tuple(M_ @ V((sx, -2.50, .80))), 240, (1, .90, .74), .05, tuple(M_ @ V((sx * .9, -12, -.1))), 58, .7, name='KEY_HEAD')

for sx, sy, sd in ((xf1 - .92, 19.6, -1), (xf2 + 1.05, 31.1, 1), (xx(SCY) + 1., SCY, 1)):
    light('AREA', (sx + sd * 1.1, sy + 2.2, 2.4), 95, (.82, .91, 1), .35, (sx, sy, .5), name='KEY_RIM'); light('AREA', (sx - sd * 1.5, sy - 1.3, 1.9), 9, (1, .80, .55), .5, (sx, sy, .5), name='KEY_SIDE')
light('SPOT', (SP.x + .7, SP.y + 2.4, 1.9), 150, (.90, .95, 1), .06, (SP.x + .08, SP.y + .45, .03), 34, .8, name='KEY_SHOE')
tubes(.30); bpy.context.view_layer.update(); L_ = list(D.collections['灯_吊灯'].objects); alive = [min(L_, key=lambda o: (o.matrix_world.translation.xy - V(p)).length + (99 if '灭' in o.name else 0)) for p in ((-6, 38), (0, 30), (6, 42))]
ROWS = {}; TK = [k / FPS for k in range(1, S.frame_end + 1)]
def strike(t, y):
    t0 = 6.9 + max(0, y - 20) / 27 * 1.55 + .10 * math.sin(y * 7); u = t - t0
    if u < 0: return 0.
    if u < .55: return (.9 if math.sin(u * 47 + y) > .35 else .06) * (.35 + u)
    return min(1, .80 + .35 * (u - .55)) * (1 - .10 * (math.sin(t * 60 + y) > .9))
for o in L_:
    o.hide_render = False; y = o.matrix_world.translation.y
    for sl in o.material_slots:
        if not sl.material or not sl.material.name.startswith('灯管_'): continue
        key = (sl.material.name, 'alive' if o in alive else max(-2, math.floor(y / 4.5)))
        if key not in ROWS:
            m = sl.material.copy(); m.name = 'ROWS_%s_%s' % key; ROWS[key] = m
            for n in list(m.node_tree.nodes):
                a = n.inputs['Strength'] if n.type == 'EMISSION' else n.inputs['Emission Strength'] if n.type == 'BSDF_PRINCIPLED' else None
                if not a or (not a.is_linked and a.default_value <= 0): continue
                x = m.node_tree.nodes.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; x.inputs[0].default_value = a.default_value
                if a.is_linked: m.node_tree.links.new(a.links[0].from_socket, x.inputs[0])
                m.node_tree.links.new(x.outputs[0], a)
                for t in TK: x.inputs[1].default_value = max(1. if o in alive else 0., (2.6 if o in alive else 3.) * strike(t, (key[1] + .5) * 4.5 if key[1] != 'alive' else y)); x.inputs[1].keyframe_insert('default_value', frame=fr(t))
        sl.link = 'OBJECT'; sl.material = ROWS[key]
print('TAKE rows', len(ROWS))
for y in (15.7, 20.2, 24.7, 29.2, 33.7, 38.2, 42.7, 46.2):
    l = light('AREA', (-1.5, y, 6.2), 0, (.86, .94, 1), 1.2, (-1.5, y, 0), name='KEY_ROW'); l.data.shape = 'RECTANGLE'; l.data.size = 9.; l.data.size_y = .35; anim(l.data, 'energy', [(t, 230 * strike(t, y) * (.45 if y > 45 else 1)) for t in TK])
D.collections['灯箱招牌'].hide_render = True

def lag(t): return track([(0, 2.6), (1.7, 2.5), (2.4, 3.3), (3.1, 1.9), (4.6, 2.6), (5.5, 3.2), (6.1, 2.4), (6.7, 2.9), (7.4, 3.4), (8.2, 3.6)], t)
YEND = [(8.2, yy(8.2) - 3.6), (8.7, 39.6), (9.2, 42.1), (9.7, 44.3), (10.2, 45.6), (10.6, 46.0), (11, 46.06)]; path = []; lk = []
for k in range(0, 45):
    t = k * .25; y = yy(t); cy = y - lag(t) if t <= 8.2 else track(YEND, t); x = xx(cy + .4) + (.16 * math.sin(t * 1.1) - .10) * track([(0, 1), (8.5, 1), (10, 0), (11, 0)], t)
    path.append((t, (x, cy, track([(0, .46), (1.6, .34), (2.3, .40), (3.4, .46), (5.0, .36), (6.1, .40), (6.7, .42), (7.6, .44), (9.0, .46), (10, .78), (10.7, .96), (11, .97)], t))))
    ly = max(y, cy + 1.7); q = V((xx(min(48, ly)), ly + .25, track([(0, -.02), (2.2, .14), (3.2, -.05), (5.3, .13), (6.0, -.04), (6.6, -.04), (7.3, .16), (8.0, .42), (8.4, .50), (9.0, .66)], t))); ws = track([(0, 0), (5.45, 0), (5.95, 1), (6.55, 1), (6.95, 0), (11, 0)], t); we = track([(0, 0), (8.3, 0), (9.8, 1), (11, 1)], t)
    q = q.lerp(V((SP.x + .08, SP.y + .55, .13)), ws); q = q.lerp(V((-1.75, 58., 1.08)), we); lk.append((t, tuple(q)))
camera(path, lk, [(0, 40), (1.6, 44), (3, 38), (5, 42), (6.0, 46), (6.6, 42), (7.8, 38), (9.2, 40), (11, 46)], hand=1.5, seed=4, roll=[(0, -1.5), (1.7, 1.5), (2.3, -4), (3.2, 1.5), (5.1, -1), (5.6, 4), (6.6, -1), (8.8, 1.5), (9.2, -2), (10.4, 0), (11, 0)], shakes=[(F1, 1.5, .2), (F2, 1.6, .2), (HIT, .7, .2)] + [(t, .22, .07) for t in A + B + C_ if t < 8.6])
look.wear(1.0, skip=('SLUSH', 'WET')); look.lowkey(key=['KEY', '警灯'], fill=.02); hall(1, fill=.0025); look.haze(.010, box=((-8, 6, 0), (6, 66, 6)))
F = lambda t: round(fr(t)); fo = lambda t, p: shoe(t)['loc'] if 5.8 <= t <= 6.6 else p; look.camera(S.camera, focus=[(F(t), tuple(fo(t, p))) for t, p in lk], depth=.36, frames=(1, S.frame_end))
if os.environ.get('FILM_SUBS'): json.dump(sorted(EV, key=lambda e: e['t']), open(os.path.join(HERE_, 'events.json'), 'w'), indent=0)
sub('Anthony', '警察！我在这儿！', 'Police! Over here!', 5.9, 8.2)
finish()
