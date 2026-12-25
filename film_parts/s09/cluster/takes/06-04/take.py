"""render script"""
import bpy, sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(CL, 'lib'))
import s09_kit as K, text3d as T, look
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler, noise
D = bpy.data; N = 672; SPEED = 26.0; VF = SPEED/30
S = K.scene(N, exposure=.65)
ROOT = D.objects['LINCOLN_ROOT']; BODY = D.objects['LINCOLN_BODY']; COL = S.collection
rnd = random.Random(604)
F0, RUM, SNAP, ROAD = 431, 505, 512, 626
from mathutils.bvhtree import BVHTree

def link(o, parent=None):
    COL.objects.link(o)
    if parent: o.parent = parent
    return o
def nz(f, k, sp): return noise.noise(Vector((f*sp, k*11.7, k*3.1)))
def curve(o, path, frames_vals, interp='LINEAR', index=-1):
    """render script"""
    for f, v in frames_vals:
        if path.startswith('["'): o[path[2:-2]] = v
        elif index >= 0: getattr(o, path)[index] = v
        else: setattr(o, path, v)
        o.keyframe_insert(path, index=index, frame=f)
    for fc in K.fcurves(o):
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            for k in fc.keyframe_points: k.interpolation = interp
def mesh(name, V, F, mat, parent=None, mi=None, mats=None):
    m = D.meshes.new(name); m.from_pydata(V, [], F); m.update()
    for x in (mats or [mat]): m.materials.append(x)
    if mi: m.polygons.foreach_set('material_index', mi)
    return link(D.objects.new(name, m), parent)
def mat(name, base=(.1, .1, .1), rough=.6, metal=0, emit=None, power=0):
    m = D.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value = (*base, 1); p['Roughness'].default_value = rough; p['Metallic'].default_value = metal
    if emit: p['Emission Color'].default_value = (*emit, 1); p['Emission Strength'].default_value = power
    return m
def boxes(L):
    V = []; F = []
    for (x0, y0, z0, x1, y1, z1) in L:
        b = len(V); V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        F += [tuple(b+i for i in q) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return V, F
def octas(P):
    V = []; F = []
    for (x, y, z, r) in P:
        b = len(V); V += [(x+r, y, z), (x-r, y, z), (x, y+r, z), (x, y-r, z), (x, y, z+r), (x, y, z-r)]
        F += [tuple(b+i for i in q) for q in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    return V, F

XK = [(0, 0), (120, .06), (240, -.07), (360, .05), (F0, 0), (455, .13), (480, .52), (497, .92), (RUM, 1.10), (514, 1.27), (524, .98), (538, .12), (552, -.27), (575, -.10), (600, -.20), (ROAD, -.13), (650, .0), (N+2, 0)]
STK = [(F0, 3), (SNAP-1, 3), (SNAP+4, -62), (SNAP+11, -40), (533, 38), (546, -20), (560, 13), (576, -9), (592, 8), (608, -6), (ROAD, -4), (638, 5), (652, 0), (N+2, 0)]
def xroad(f): return K.spline(XK, f)
def steer(f):
    live = 5*nz(f, 1, .045)+2.5*nz(f, 2, .13)
    if f < F0-6: return live
    if f < F0+4: return live+(3-live)*(f-F0+6)/10
    return 3 if f < SNAP else K.spline(STK, f)
def rum(f):
    return max(0, min(1, (f-RUM+1)/3))*max(0, min(1, (526-f)/5))
ROLL = [(F0, 0), (465, -.6), (495, -1.6), (SNAP-2, -2.0), (SNAP+6, 4.2), (529, 2.0), (540, -2.4), (555, 1.2), (572, -.5), (590, 0)]
def body(f):
    u = f % 58; j = .010*math.exp(-u/7)*math.sin(u*.75)
    h = j+.004*nz(f, 3, .03); p = .25*math.exp(-u/8)*math.cos(u*.7)+.18*nz(f, 4, .025)
    r = .4*nz(f, 5, .02)+(K.spline(ROLL, f) if F0 < f < 590 else 0)
    k = rum(f); s = (-1 if f % 2 else 1)
    h += k*.0045*s*(1+.4*nz(f, 6, .7)); r += k*.28*(1 if f % 4 < 2 else -1); p += k*.12*s
    calm = max(0, min(1, (f-ROAD)/25))
    return h*(1-.6*calm), p*(1-.6*calm), r*(1-.7*calm)
fs = range(0, N+2); X = [xroad(f) for f in range(-1, N+4)]; STG = D.objects['STEERING']
STG.rotation_mode = 'QUATERNION'; q0 = Euler((1.2107963, 0, math.pi)).to_quaternion()
for f in fs:
    ROOT.location = (X[f+1], -VF*f, 0); ROOT.rotation_euler = (0, 0, math.atan((X[f+2]-X[f])/(2*VF))*2.4)
    ROOT.keyframe_insert('location', frame=f); ROOT.keyframe_insert('rotation_euler', frame=f)
    h, p, r = body(f); w = steer(f)
    for k, v in (('heave', h), ('pitch', p), ('roll', r), ('steer', w*.07), ('travel', VF*f)):
        ROOT[K.P[k]] = float(v); ROOT.keyframe_insert('["%s"]' % K.P[k], frame=f)
    STG.rotation_quaternion = q0 @ Quaternion((0, 0, 1), math.radians(w)); STG.keyframe_insert('rotation_quaternion', frame=f)
for fc in K.fcurves(ROOT):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
D.collections['风挡水珠'].hide_render = False; D.collections['风挡水珠'].hide_viewport = False

BALL = D.objects['INT_BODY_BASEBALL']; MIR = D.objects['REARVIEW_MIRROR']; ax = ay = vx = vy = 0.0; G = 88.0; knock = []
mi_ = [i for i, m in enumerate(MIR.data.materials) if m and 'mirror' in m.name][0]; mn = sum((p.normal*p.area for p in MIR.data.polygons if p.material_index == mi_), Vector()); mn = (MIR.matrix_local.to_3x3() @ mn).normalized()
if mn.y < 0: mn = -mn
mc = MIR.matrix_local.translation; want = ((Vector((.03, .35, 1.295))-mc).normalized()+(Vector((.0, 1.55, 1.215))-mc).normalized()).normalized(); m0 = (mn.rotation_difference(want).to_matrix() @ MIR.matrix_local.to_3x3()).to_euler()
for f in range(-60, N+2):
    h, p, r = body(max(f, 0)); drift = max(0, min(1, (f-F0-4)/70)) if f < SNAP else 0
    bias = -.62*drift**1.3; damp = 1.1
    if F0+4 < f < SNAP: damp = -.75
    if SNAP <= f < 526: bias = .55
    if f >= ROAD: damp = 5.0*min(1, (f-ROAD)/14)+1.1
    live = max(0, 1-(f-ROAD+20)/30) if f > ROAD-20 else 1
    for _ in range(8):
        dt = 1/240; vx += (-G*math.sin(ax-bias)-damp*vx+live*(1.6*nz(f, 8, .06)+rum(f)*(60 if f % 4 < 2 else -60)))*dt; vy += (-G*math.sin(ay)-abs(damp)*vy+live*(1.5*nz(f, 9, .05)+math.radians(p)*60))*dt
        ax += vx*dt; ay += vy*dt; q = math.hypot(ax, ay)
        if f < SNAP and abs(ax) > .80: ax = math.copysign(.80, ax); vx *= -.2
        if q > 1.10:
            ax *= 1.10/q; ay *= 1.10/q; vr = (vx*ax+vy*ay)/1.10
            if vr > 1.5: knock.append((f, min(1, vr/9)*(1 if ax > 0 else -1)))
            if vr > 0: vx -= 1.45*vr*ax/1.10; vy -= 1.45*vr*ay/1.10
    if f == SNAP+1: vx += 13.5; vy += 5.5
    if f >= 0:
        BALL.rotation_euler = (ay, -ax, .75*math.sin(f*.021+.4)+.9*nz(f, 10, .02)+(1.6*(1-math.exp(-(f-SNAP)/25))*math.cos((f-SNAP)*.05)*math.exp(-(f-SNAP)/90) if f > SNAP else 0)); BALL.keyframe_insert('rotation_euler', frame=f)
for f in fs:
    a = b = 0.0
    for g_, k in knock:
        if f >= g_: t = f-g_; a += .055*k*math.exp(-t/6)*math.cos(t*1.9); b += .03*k*math.exp(-t/60)
    MIR.rotation_euler = (m0.x+abs(a)*.5, m0.y+a, m0.z+b+rum(f)*.008*(1 if f % 2 else -1)); MIR.keyframe_insert('rotation_euler', frame=f)

def old_ball():
    W, H = 2048, 1024; g = np.random.default_rng(64); me_ = BALL.data
    def fb(cx, cy, oct_=5):
        out = np.zeros((H, W)); amp = 1.0; tot = 0
        for o_ in range(oct_):
            a = g.random((cy+1, cx)); a = np.concatenate([a, a[:, :1]], 1); y = np.linspace(0, cy-1e-6, H); x = np.linspace(0, cx-1e-6, W); yi, xi = y.astype(int), x.astype(int); fy, fx = (y-yi)[:, None], (x-xi)[None]; fy, fx = fy*fy*(3-2*fy), fx*fx*(3-2*fx)
            out += amp*((a[yi][:, xi]*(1-fx)+a[yi][:, xi+1]*fx)*(1-fy)+(a[yi+1][:, xi]*(1-fx)+a[yi+1][:, xi+1]*fx)*fy); tot += amp; amp *= .55; cx *= 2; cy *= 2
        return out/tot
    st = lambda x, a, b: np.clip((x-a)/(b-a), 0, 1)
    c = np.array([.50, .40, .265])[None, None]*np.ones((H, W, 1)); n1, n2, n3 = fb(6, 4, 7), fb(16, 9, 6), fb(90, 50, 4)
    c = c*(.80+.34*n2[..., None]); sweat = st(n1, .40, .66); c = c*(1-.62*sweat[..., None])+np.array([.36, .215, .075])*.62*sweat[..., None]
    grime = st(fb(5, 3, 3), .58, .76)*(.6+.4*n2); c = c*(1-.55*grime[..., None])+np.array([.13, .085, .045])*.55*grime[..., None]
    for _ in range(7):
        x, y, a, w1, w2 = g.uniform(0, W), g.uniform(200, H-200), g.normal(.5, .4), g.uniform(70, 170), g.uniform(18, 55); yy, xx = np.mgrid[0:H, 0:W]; dx = (xx-x+W/2) % W-W/2; dy = yy-y; q1, q2 = (dx*math.cos(a)+dy*math.sin(a))/w1, (-dx*math.sin(a)+dy*math.cos(a))/w2
        k_ = st(1.15-np.hypot(q1, q2)-.55*(fb(24, 60, 3)-.5), 0, .35)*.6; c = c*(1-k_[..., None])+np.array([.27, .235, .185])*k_[..., None]
    ink_ = np.zeros((H, W)); sc = np.zeros((H, W))
    def stroke(A, P_, w, v):
        for (x, y) in P_:
            x0, y0 = int(x), int(y); q = int(w)+2; ys = np.arange(max(0, y0-q), min(H, y0+q+1)); xs = np.arange(x0-q, x0+q+1); d = np.hypot(ys[:, None]-y, xs[None]-x); A[np.ix_(ys, xs % W)] = np.maximum(A[np.ix_(ys, xs % W)], v*np.clip(w+.8-d, 0, 1))
    for i in range(38):
        x, y, a, l_ = g.uniform(0, W), g.uniform(90, H-90), g.normal(.4, .5), g.uniform(10, 90); stroke(sc, [(x+math.cos(a)*t, y+math.sin(a)*t) for t in np.arange(0, l_, .7)], g.uniform(.4, 1.7), g.uniform(.2, .8))
    c = c*(1-.6*sc[..., None])+np.array([.06, .05, .045])*.6*sc[..., None]
    uv = np.zeros(len(me_.vertices)*3); me_.attributes['uvp'].data.foreach_get('vector', uv); uv = uv.reshape(-1, 3); co = np.array([v.co[:] for v in me_.vertices]); mk = np.zeros(len(co), bool); mk[[v for p in me_.polygons if p.material_index == 0 for v in p.vertices]] = True
    q = (co-np.array([0, 0, -.09]))/.027; near = mk & (q @ np.array([-.25, .93, .1]) > .93); u0_, v0_ = np.median(uv[near][:, 0]), np.median(uv[near][:, 1])
    k = np.linalg.lstsq(np.c_[q[near][:, [0, 2]], np.ones(near.sum())], uv[near][:, :2], rcond=None)[0]; du = -k[0]*np.array([W, H]); dv_ = k[1]*np.array([W, H])
    t = np.linspace(0, 1, 2600); X_ = (t-.5)*1.05; Y_ = .16*np.sin(t*34)*(1-.6*t)+.10*np.sin(t*13+1)*np.exp(-3*t)+.10*(t-.5); X_ = X_+.035*np.cos(t*34)
    stroke(ink_, np.array([u0_*W, v0_*H])+X_[:, None]*du+Y_[:, None]*dv_, 2.0, .85); t = np.linspace(0, 1, 900); stroke(ink_, np.array([u0_*W, v0_*H])+((t-.45)*1.1)[:, None]*du+(-.24+.05*np.sin(t*5))[:, None]*dv_, 1.6, .7)
    ink_ *= st(n3, .30, .55)*.8+.1; c = c*(1-ink_[..., None])+np.array([.030, .036, .085])*ink_[..., None]
    im = D.images.new('旧棒球', W, H, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; px = np.ones((H, W, 4), np.float32); px[..., :3] = c; im.pixels.foreach_set(px.ravel()); im.pack(); return im
nt = D.materials['LI_ball'].node_tree; [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0].image = old_ball(); b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = .58
nz_ = nt.nodes.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 900; nz_.inputs['Detail'].default_value = 3; tc = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0004; nt.links.new(tc.outputs['Object'], nz_.inputs['Vector']); nt.links.new(nz_.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
for n_, c_ in (('LI_redthread', (.20, .010, .008)), ('LI_white', (.16, .13, .09))):
    b = [n for n in D.materials[n_].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value = (*c_, 1); b.inputs['Roughness'].default_value = .8
nt = D.materials['LI_gripleather'].node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; tc = nt.nodes.new('ShaderNodeTexCoord'); n5 = nt.nodes.new('ShaderNodeTexNoise'); n5.inputs['Scale'].default_value = 11; n5.inputs['Detail'].default_value = 5; nt.links.new(tc.outputs['Object'], n5.inputs['Vector'])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .44; mr.inputs[2].default_value = .60; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = .34; nt.links.new(n5.outputs[0], mr.inputs[0]); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(b.inputs['Roughness'].links[0].from_socket, mu.inputs[0]); nt.links.new(mr.outputs[0], mu.inputs[1]); nt.links.new(mu.outputs[0], b.inputs['Roughness'])
def darken(n_, c_):
    for b in [n for n in D.materials[n_].node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
        for l_ in list(b.inputs['Base Color'].links): D.materials[n_].node_tree.links.remove(l_)
        b.inputs['Base Color'].default_value = (*c_, 1); b.inputs['Roughness'].default_value = .75
darken('LI_trim', (.030, .028, .026)); darken('L_门框内漆', (.03, .03, .03)); darken('LI_headliner', (.05, .046, .042))
for n_, e_v in (('LI_gauge', .60), ('LI_radio', .10), ('LI_climate', .10)):
    for b in [n for n in D.materials[n_].node_tree.nodes if n.type == 'BSDF_PRINCIPLED']: b.inputs['Emission Strength'].default_value = e_v

Y0, Y1 = 160, -1500
def asphalt():
    m = D.materials.new('夜路_沥青'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); sx = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sx.inputs[0])
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, .12, 1); l.new(tc.outputs['Object'], mp.inputs[0])
    n1 = n.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1; n1.inputs['Detail'].default_value = 6; l.new(mp.outputs[0], n1.inputs['Vector'])
    n2 = n.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60; n2.inputs['Detail'].default_value = 3; l.new(tc.outputs['Object'], n2.inputs['Vector'])

    a = n.new('ShaderNodeMath'); a.operation = 'ADD'; a.inputs[1].default_value = 3.4; l.new(sx.outputs[0], a.inputs[0])
    ab = n.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; l.new(a.outputs[0], ab.inputs[0])
    ad = n.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 2.2; l.new(n1.outputs[0], ad.inputs[0]); l.new(ab.outputs[0], ad.inputs[2])
    mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 7.0; mr.inputs[2].default_value = 7.9; l.new(ad.outputs[0], mr.inputs[0])

    m3 = n.new('ShaderNodeMapping'); m3.inputs['Scale'].default_value = (2.6, .10, 1); l.new(tc.outputs['Object'], m3.inputs[0]); n3 = n.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 1; n3.inputs['Detail'].default_value = 9; l.new(m3.outputs[0], n3.inputs['Vector'])
    r3 = n.new('ShaderNodeMapRange'); r3.inputs[1].default_value = .55; r3.inputs[2].default_value = .72; r3.inputs[4].default_value = .5; l.new(n3.outputs[0], r3.inputs[0]); mxx = n.new('ShaderNodeMath'); mxx.operation = 'MAXIMUM'; l.new(mr.outputs[0], mxx.inputs[0]); l.new(r3.outputs[0], mxx.inputs[1])
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(mxx.outputs[0], mx.inputs['Factor'])
    ci = [i for i in mx.inputs if i.type == 'RGBA']; ci[0].default_value = (.030, .031, .034, 1); ci[1].default_value = (.42, .45, .5, 1)
    l.new([o for o in mx.outputs if o.type == 'RGBA'][0], b.inputs['Base Color'])
    r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = .4; r.inputs[2].default_value = .62; r.inputs[3].default_value = .22; r.inputs[4].default_value = .6
    l.new(n1.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Roughness'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .01; l.new(n2.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m
mesh('夜路_路面', [(-13, Y0, 0), (-13, Y1, 0), (22, Y1, 0), (22, Y0, 0)], [(0, 1, 2, 3)], asphalt())
mesh('夜路_野地', [(-600, Y0, -.25), (-600, Y1-600, -.25), (600, Y1-600, -.25), (600, Y0, -.25)], [(0, 1, 2, 3)], mat('夜路_雪地', (.10, .11, .13), .9))
def paint(n, c):
    m = mat(n, c, .6, 0, c, .10); nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); out = nt.nodes['Material Output']
    def ns(scale, sx, sy, det):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (sx, sy, 1); t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = det; t.inputs['Roughness'].default_value = .7; nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs['Vector']); return t.outputs[0]
    def rg(x, a, b_):
        q = nt.nodes.new('ShaderNodeMapRange'); q.inputs[1].default_value = a; q.inputs[2].default_value = b_; nt.links.new(x, q.inputs[0]); return q.outputs[0]
    chip = rg(ns(9, 1, .35, 8), .33, .45); long_ = rg(ns(1, 1.2, .16, 5), .20, .42); salt = rg(ns(1, 2.0, .45, 7), .54, .74)
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(chip, mu.inputs[0]); nt.links.new(long_, mu.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(salt, mx.inputs[0]); mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (.24, .24, .25, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    ms = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(mu.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs['Surface']); return m
W_ = paint('夜路_白线', (.62, .62, .60)); Yl = paint('夜路_黄线', (.80, .42, .03))
def quads(L, z):
    V = []; F = []
    for x0, x1, ya, yb in L: b = len(V); V += [(x0, ya, z), (x0, yb, z), (x1, yb, z), (x1, ya, z)]; F.append((b, b+1, b+2, b+3))
    return V, F
dash = [(x-.065, x+.065, y, y-3.05) for x in (-1.85, -5.5) for y in [Y0-9.15*i for i in range(int((Y0-Y1)/9.15))]]
dash += [(x-.065, x+.065, y, y-3.05) for x in (9.0, 12.7) for y in [Y0-9.15*i for i in range(int((Y0-Y1)/9.15))]]
mesh('夜路_虚线', *quads(dash+[(-9.25, -9.1, Y0, Y1), (16.3, 16.45, Y0, Y1)], .006), W_)
mesh('夜路_黄线', *quads([(1.725, 1.875, Y0, Y1), (5.2, 5.35, Y0, Y1)], .006), Yl)
mesh('夜路_震动带', *boxes([(1.98, y, .0, 2.42, y-.16, .014) for y in [-330-.32*i for i in range(620)]]), mat('夜路_带', (.09, .09, .095), .5))
steel = mat('夜路_护栏钢', (.42, .43, .45), .38, .9); post = mat('夜路_柱', (.12, .12, .12), .7)
prof = [(0, .45), (.05, .50), (.05, .56), (0, .60), (.05, .65), (.05, .71), (0, .76)]
def rail(x, side):
    V = []; F = []
    for y in (Y0, Y1): V += [(x+side*a, y, z) for a, z in prof]
    n = len(prof); F = [(i, i+1, n+i+1, n+i) for i in range(n-1)]; return V, F
for x, sd in ((3.35, -1), (3.62, 1), (-10.9, 1)): mesh('夜路_护栏', *rail(x, sd), steel)
P_ = [Y0-1.905*i for i in range(int((Y0-Y1+0)/1.905))]
mesh('夜路_护栏柱', *boxes([(3.42, y, -.1, 3.55, y-.1, .78) for y in P_[:640]]+[(-11.1, y, -.1, -10.95, y-.1, .78) for y in P_[:640]]), post)
def retro(name, c, near, far):
    m = mat(name, c, .3, 0, c, 1); nt = m.node_tree; cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs[1].default_value = 8; mr.inputs[2].default_value = 110; mr.inputs[3].default_value = near; mr.inputs[4].default_value = far
    nt.links.new(cd.outputs['View Distance'], mr.inputs[0]); nt.links.new(mr.outputs[0], nt.nodes['Principled BSDF'].inputs['Emission Strength']); return m
refl = retro('夜路_反光片', (1, .50, .06), 9, .8)
STUD = [Y0-1.5-9.15*2*i for i in range(88)]
for x_, c_, n_ in ((-1.85, (.9, .95, 1), '白'), (-5.5, (.9, .95, 1), '白'), (1.60, (1, .55, .06), '黄')):
    mesh('夜路_道钉_'+n_, *boxes([(x_-.05, y-6, .0, x_+.05, y-6.1, .018) for y in STUD]), retro('夜路_道钉_'+n_, c_, 12, 1.0))
def bank(x0, x1, hmax, seed):
    V = []; F = []; C_ = 7; n = 860
    for i in range(n):
        y = Y0-1.1*i
        for j in range(C_):
            u = j/(C_-1); hh = hmax*math.sin(math.pi*min(1, u*1.02))*(.55+.75*noise.noise(Vector((y*.35, seed, u*2)))+.35*noise.noise(Vector((y*1.7, seed, u*6))))
            V.append((x0+(x1-x0)*u+.10*noise.noise(Vector((y*.6, seed+j, 0))), y, max(-.01, hh)))
    for i in range(n-1):
        for j in range(C_-1): k = i*C_+j; F.append((k, k+1, k+C_+1, k+C_))
    o = mesh('夜路_雪堆', V, F, bankm); o.data.polygons.foreach_set('use_smooth', [True]*len(F))
bankm = mat('夜路_脏雪', (.30, .31, .33), .85); nt = bankm.node_tree; nn = nt.nodes.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = 3.5; nn.inputs['Detail'].default_value = 8; tc = nt.nodes.new('ShaderNodeTexCoord'); cr = nt.nodes.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].position = .38; cr.color_ramp.elements[0].color = (.05, .045, .04, 1); cr.color_ramp.elements[1].position = .62; cr.color_ramp.elements[1].color = (.46, .49, .54, 1)
nt.links.new(tc.outputs['Object'], nn.inputs['Vector']); nt.links.new(nn.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
bank(2.62, 3.42, .34, 3); bank(3.55, 4.6, .30, 8); bank(-11.0, -9.35, .42, 5)
mesh('夜路_反光', *boxes([(3.31, y, .62, 3.33, y-.02, .70) for y in P_[:640:6]]), refl)

lens_ = mat('夜路_灯头', (1, .6, .2), .4, 0, K.SODIUM, 60); L_ = []; H_ = []; GAP = 47.0
for i in range(-2, 28):
    y = -GAP*i-20; L_ += [(-12.0, y, 0, -11.84, y-.16, 9.2), (-12.0, y, 9.1, -8.9, y-.1, 9.2)]; H_.append((-9.3, y+.15, 9.0, -8.5, y-.25, 9.08))
    y2 = y-GAP/2; L_ += [(19.2, y2, 0, 19.36, y2-.16, 9.2), (16.3, y2, 9.1, 19.3, y2-.1, 9.2)]; H_.append((15.8, y2+.15, 9.0, 16.6, y2-.25, 9.08))
    if y > -780:
        s = D.lights.new('夜路_灯', 'SPOT'); s.energy = 2600; s.color = K.SODIUM; s.spot_size = math.radians(140); s.spot_blend = .6; s.shadow_soft_size = .22
        o = link(D.objects.new('夜路_灯', s)); o.location = (-8.9, y, 8.95); o.rotation_euler = (0, math.radians(24), 0)
mesh('夜路_灯杆', *boxes(L_), post); mesh('夜路_灯头', *boxes(H_), lens_)

B = []; Q = {0: [], 1: [], 2: [], 3: []}
for i in range(70):
    sd = rnd.choice((-1, 1)); x = sd*rnd.uniform(38, 190); y = rnd.uniform(60, -1450); w = rnd.uniform(10, 34); d = rnd.uniform(14, 50); h = rnd.uniform(6, 16)
    B.append((x-w/2, y-d/2, -.3, x+w/2, y+d/2, h)); k = rnd.choice((0, 0, 1, 1, 2)); fx = x-sd*(w/2+.3)
    for j in range(rnd.randint(2, 6)): Q[k].append((fx, y-d/2+d*(j+.5)/6, h*.8, rnd.uniform(.26, .40)))
    if rnd.random() < .3:
        hh = rnd.uniform(24, 60)
        for j in range(7): Q[1 if rnd.random() < .7 else 0].append((x+rnd.uniform(-1.5, 1.5), y, 4+hh*j/7, .34))
        Q[3].append((x, y, hh+2, .45))
for i in range(230): Q[rnd.choice((0, 0, 0, 1, 1, 2, 3))].append((rnd.choice((-1, 1))*rnd.uniform(30, 420), rnd.uniform(0, -2050), rnd.uniform(1.5, 14), rnd.uniform(.35, .75)))
for i in range(60): Q[rnd.choice((0, 0, 1, 2))].append((rnd.uniform(-260, 260), rnd.uniform(-1650, -2050), rnd.uniform(2, 45), rnd.uniform(1.0, 1.8)))
mesh('夜路_厂房', *boxes(B), mat('夜路_墙', (.05, .055, .065), .85))
for k, c, e in ((0, K.SODIUM, 11), (1, (1, .86, .66), 9), (2, (.55, .8, 1), 8), (3, (1, .03, .015), 9)): mesh('夜路_远灯%d' % k, *octas(Q[k]), mat('夜路_远灯%d' % k, c, .5, 0, c, e))

w = D.worlds.new('夜路_天'); S.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
cr.color_ramp.elements[0].color = (.017, .013, .013, 1); cr.color_ramp.elements[0].position = .0; cr.color_ramp.elements[1].color = (.0022, .0030, .0050, 1); cr.color_ramp.elements[1].position = .42
bg.inputs[1].default_value = .8

hl = mat('夜路_车头灯', (1, 1, 1), .3, 0, (.86, .93, 1), 160); dk = mat('夜路_来车', (.02, .02, .025), .4); amb = mat('夜路_示廓灯', (1, .4, .05), .4, 0, (1, .35, .03), 25)
def oncoming(pf, x, watts, truck=False):
    e = link(D.objects.new('来车%d' % pf, None)); hw = 1.0 if truck else .75; hz = 1.05 if truck else .68; r = .13 if truck else .1
    V, F = boxes([(-hw-r, 0, hz-r, -hw+r, .03, hz+r), (hw-r, 0, hz-r, hw+r, .03, hz+r)]); mesh('来车_灯', V, F, hl, e)
    if truck:
        mesh('来车_身', *boxes([(-1.25, -6, .5, 1.25, -.02, 2.9), (-1.3, -19, 1.1, 1.3, -6.5, 4.0)]), dk, e)
        mesh('来车_示廓', *boxes([(-.9+.45*i-.05, 0, 2.95, -.9+.45*i+.05, .05, 3.03) for i in range(5)]+[(-1.33, -7-2.2*i, 1.15, -1.31, -7.15-2.2*i, 1.27) for i in range(6)]), amb, e)
    else: mesh('来车_身', *boxes([(-.9, -4.6, .3, .9, -.03, .95), (-.75, -3.6, .95, .75, -1.2, 1.45)]), dk, e)
    s = D.lights.new('来车_光', 'SPOT'); s.energy = watts; s.color = (.84, .92, 1); s.spot_size = math.radians(75); s.spot_blend = .9; s.shadow_soft_size = .15
    o = link(D.objects.new('来车_光', s), e); o.location = (0, .1, hz); o.rotation_euler = (math.radians(90), 0, math.radians(8))
    yp = -VF*pf-1.5; v = 25/30.0
    curve(e, 'location', [(f, (x, yp+v*(f-pf), 0)) for f in (0, N+1)])
for a in ((70, 7.2, 5000), (148, 10.9, 5000), (236, 7.2, 5000), (330, 7.2, 5000), (372, 10.9, 5000), (425, 7.2, 5000), (598, 10.9, 4000), (700, 7.2, 3000)): oncoming(*a)
oncoming(514, 6.6, 60000, True)

tl = mat('夜路_尾灯', (1, .02, .01), .4, 0, (1, .02, .01), 30)
for x, d0, k in ((-3.7, 62, 1), (0.1, 118, 2), (-7.3, 95, 3)):
    e = link(D.objects.new('前车', None)); mesh('前车_尾灯', *boxes([(-.8, 0, .75, -.5, .03, .92), (.5, 0, .75, .8, .03, .92)]), tl, e); mesh('前车_身', *boxes([(-.92, -4.6, .3, .92, -.03, 1.05), (-.75, -3.5, 1.05, .75, -.6, 1.5)]), dk, e)
    curve(e, 'location', [(f, (x+.2*nz(f, k, .01), -VF*f-d0-10*nz(f, k+5, .006), 0)) for f in range(0, N+2, 6)], 'BEZIER')
e = link(D.objects.new('后车', None)); mesh('后车_灯', *boxes([(-.85, 0, .60, -.62, .03, .74), (.62, 0, .60, .85, .03, .74)]), hl, e); mesh('后车_身', *boxes([(-.92, .04, .3, .92, 4.6, .95), (-.75, 1.2, .95, .75, 3.6, 1.45)]), dk, e)
curve(e, 'location', [(f, (-.5+.3*nz(f, 21, .01), -VF*f+31+6*nz(f, 22, .008), 0)) for f in range(0, N+2, 6)], 'BEZIER')

snow = mat('夜路_雪花', (.85, .88, .92), .8, 0, (1, .80, .58), .22); P = []
while len(P) < 13000:
    x, y, z = rnd.uniform(-15, 16), rnd.uniform(60, -760), rnd.uniform(.1, 9)
    if -2.4 < x < 3.0 and z < 2.1: continue
    P.append((x, y, z, rnd.uniform(.009, .020)))
o = mesh('夜路_飘雪', *octas(P), snow); curve(o, 'location', [(0, (0, 0, .5)), (N+1, (.8, 0, -.5))])
fm = [mesh('近雪', *octas([(0, 0, 0, r)]), snow).data for r in (.006, .010, .014)]
for o in [o for o in COL.objects if o.name.startswith('近雪')]: D.objects.remove(o)
for i in range(150):
    o = link(D.objects.new('近雪', fm[i % 3]), ROOT); per = rnd.uniform(36, 48); t = -rnd.uniform(0, per)
    while t < N+2:
        x, z = rnd.uniform(-3.2, 3.2), rnd.uniform(.7, 3.0); near = abs(x) < 1.25
        for y, zm, xs in ((-30, 0, 1), (-7, .8, 1), (-2.8, 1.25, 1.02), (-1.1, 1.36, 1.1), (-.35, 1.68, 1.2), (2.5, 1.75, 1.3)):
            f = t+per*(y+30)/32.5; o.location = (x*xs, y, max(z, zm) if near else z); o.keyframe_insert('location', frame=f)
        for f, s in ((t, 0), (t+1.5, 1), (t+per-1.5, 1), (t+per, 0)): o.scale = (s, s, s); o.keyframe_insert('scale', frame=f)
        t += per+.6
    for fc in K.fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

D.objects['FLIP_PHONE'].hide_render = True; D.objects['FLIP_PHONE_OPEN'].hide_render = True
PL = Vector((-.17, -.795, 1.0355)); PR = Euler((0, 0, math.pi+.10)); PM = Matrix.LocRotScale(PL, PR, None)
MAT0 = set(D.materials); PH = K.prop('phone', BODY, PL, PR); PHM = [m.name for m in D.materials if m not in MAT0]
D.objects['S09_phone_LID'].rotation_euler.x = math.radians(-114); REC = D.objects['S09_phone_RECEIPT']; REC.parent = BODY; REC.matrix_parent_inverse = Matrix(); bpy.context.view_layer.update()
LCD = D.objects['S09_phone_LCD']; LM = PH.matrix_world.inverted() @ LCD.matrix_world; lz_ = sum(v.co.z for v in LCD.data.vertices)/len(LCD.data.vertices); PHO = [o for o in PH.children_recursive if o.type == 'MESH']
def scr(x, y, n=0): return LM @ Vector((x, .057+y, lz_+n))
sn = (PM.to_3x3() @ LM.to_3x3() @ Vector((0, 0, 1))).normalized()
def worn_lcd():
    nt = LCD.data.materials[0].node_tree; b = [n for n in nt.nodes if n.type in ('BSDF_PRINCIPLED', 'EMISSION')][0]; sk = b.inputs.get('Emission Strength') or b.inputs['Strength']
    uv = nt.nodes.new('ShaderNodeUVMap'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sx.inputs[0]); u, v = sx.outputs[0], sx.outputs[1]
    def m(op, a, b_=None):
        q = nt.nodes.new('ShaderNodeMath'); q.operation = op
        for i, w in enumerate((a, b_)):
            if w is None: continue
            if hasattr(w, 'links'): nt.links.new(w, q.inputs[i])
            else: q.inputs[i].default_value = w
        return q.outputs[0]
    low = m('POWER', m('MAXIMUM', m('SUBTRACT', 1, v), 0), 1.6); hot = m('MULTIPLY', m('POWER', m('MAXIMUM', m('SUBTRACT', 1, v), 0), 7), m('ADD', .35, m('MULTIPLY', m('COSINE', m('MULTIPLY', m('SUBTRACT', u, .167), 18.85)), .35)))
    ex = m('ABSOLUTE', m('SUBTRACT', m('MULTIPLY', u, 2), 1)); ey = m('ABSOLUTE', m('SUBTRACT', m('MULTIPLY', v, 2), 1)); edge = m('SUBTRACT', 1, m('MINIMUM', .75, m('ADD', m('MULTIPLY', m('POWER', ex, 5), .55), m('MULTIPLY', m('POWER', ey, 6), .45))))
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3.2; n1.inputs['Detail'].default_value = 2; nt.links.new(uv.outputs[0], n1.inputs['Vector'])
    k = m('MULTIPLY', m('MULTIPLY', m('ADD', m('ADD', .42, m('MULTIPLY', low, .75)), hot), edge), m('ADD', .45, m('MULTIPLY', n1.outputs[0], 1.05)))
    if sk.is_linked: k = m('MULTIPLY', sk.links[0].from_socket, k)
    else: k = m('MULTIPLY', sk.default_value, k)
    nt.links.new(k, sk)
worn_lcd()
CALLEND = 286
pl = K.area('手机光', scr(0, 0, .006), scr(0, 0, 1), (.034, .044), .3, (.36, .66, 1), PH); pl.visible_glossy = False
WD = []; f = 30.0
while f < 283:
    if not 150 < f < 164: WD.append(f)
    f += rnd.choice((5, 6, 6, 7, 7, 12))
def talk(f): return max([(.65+.35*math.sin(w*3.1))*math.exp(-(f-w)/4.5) for w in WD if w <= f] or [0]) if f < CALLEND else 0
DASH = D.objects['INT_BODY_DASH']; dv = [DASH.matrix_local @ v.co for v in DASH.data.vertices]; BV = BVHTree.FromPolygons(dv, [tuple(p.vertices) for p in DASH.data.polygons])
def dz(x, y): h = BV.ray_cast(Vector((x, y, 1.2)), Vector((0, 0, -1)), .3); return h[0].z if h[0] else 1.034
def slide(o, p0, e0, off, dn, up, spin0, spin1, lag=0, hop=.02, flut=0, dy=0, bounce=.35, jit=.0018, seed=0):
    """render script"""
    for f in fs:
        a = max(0, min(1, (f-446-lag*3)/(SNAP-446-lag*3))); s = a**2.2; stick = .12*math.sin(f*.55+seed)*a*(1-a)
        x = p0.x-dn*(s+stick); yaw = spin0*s; y = p0.y; z = 0; tip = 0
        t = f-(SNAP+2+lag)
        if t > 0:
            T_ = 15+lag; k = min(1, t/T_); g_ = 1-(1-k)**2.3; x += (dn+up)*g_; yaw += (spin1-spin0)*g_; y += dy*g_; z += hop*4*k*(1-k); tip = flut*math.sin(math.pi*k)
            if t > T_: q = min(1, (t-T_)/12); x -= bounce*.06*math.sin(math.pi/2*q); z += hop*.25*4*q*(1-q); yaw -= .12*bounce*q
            if t > T_+12 and f < 575: x += .012*math.sin((f-554)*.16)*max(0, (575-f)/30)
        k = rum(f); z += k*jit*abs(math.sin(f*2.1+seed)); yaw += k*.02*math.sin(f*1.7+seed)
        yield f, x, y, dz(x, y)+(p0.z-dz(p0.x, p0.y))+z, tip, e0+yaw
for f, x, y, z, tip, yaw in slide(PH, PL, PR.z, 0, .11, .27, .22, -5.55, lag=2, hop=.022, dy=.025, seed=1):
    t = talk(f); on = 1 if f < CALLEND else (max(.70, 1-(f-CALLEND)/60) if f < RUM else 1.05)
    PH['glow'] = float((.48+.40*t)*on); PH['call_seconds'] = float(64+min(f, CALLEND)/30); PH['key_glow'] = float(.30*on)
    for k_ in ('glow', 'call_seconds', 'key_glow'): PH.keyframe_insert('["%s"]' % k_, frame=f)
    pl.data.energy = (.12+.28*t if f < CALLEND else .16*on); pl.data.keyframe_insert('energy', frame=f)
    j = t*.0006*(1 if f % 2 else -1)
    PH.location = (x+j, y, z); PH.rotation_euler = (tip, 0, yaw+j*10); PH.keyframe_insert('location', frame=f); PH.keyframe_insert('rotation_euler', frame=f)

RP = Vector((-.098, -.800, 1.0375))
for f, x, y, z, tip, yaw in slide(REC, RP, math.pi-.22, 0, .09, .345, -.35, 1.75, lag=0, hop=.055, flut=.9, dy=-.02, jit=.004, seed=2):
    REC.location = (x, y, z+.007*max(0, min(1, (f-518)/15))); REC.rotation_euler = (tip*.6, tip, yaw); REC.keyframe_insert('location', frame=f); REC.keyframe_insert('rotation_euler', frame=f)
PAP = D.objects['INT_BODY_PAPERS']
for f, x, y, z, tip, yaw in slide(PAP, Vector((-.02, -.90, 1.034)), 0, 0, .17, .17, 0, 0, lag=1, hop=.018, seed=3):
    PAP.location = (x+.42, 0, z-1.034+.001); PAP.keyframe_insert('location', frame=f)

l = D.objects['L_INT_DASH'].data
if l.animation_data: l.animation_data_clear()
l.energy = .16; l.color = (.25, 1, .72)
K.area('补光_顶', (0, .35, 1.36), (0, -.75, 1.02), (.7, .3), .16, (.42, .58, 1), BODY).visible_glossy = False
K.area('补光_仪表台', (.02, -.50, 1.375), (-.1, -.80, 1.03), (.8, .04), .04, (.62, .76, 1), BODY).visible_glossy = False

RC = D.collections.new('只照内饰'); RC.children.link(D.collections['LINCOLN_INT'])
for o in [BODY]+PHO+[REC]:
    if o.type != 'EMPTY': RC.objects.link(o)
def inlight(name, col, size, seq):
    l_ = D.lights.new(name, 'POINT'); l_.color = col; l_.shadow_soft_size = size; o = link(D.objects.new(name, l_), BODY); o.light_linking.receiver_collection = RC
    for f in fs:
        p, E = seq(f); o.location = p; l_.energy = E*4*math.pi*(p-Vector((0, -.6, 1.1))).length_squared; o.keyframe_insert('location', frame=f); l_.keyframe_insert('energy', frame=f)
    for d_ in (o, l_):
        for fc in K.fcurves(d_):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def passing(pf, x, peak, z, start, half=13):
    def q(f):
        y = -1.5-(VF+25/30)*(pf-f); y = max(-160, min(40, y)); d = math.hypot(x, y); E = peak/(1+(d/half)**2)*max(0, min(1, (f-start)/20))
        if y > 1: E *= max(0, 1-(y-1)/5)
        return Vector((x-X[f+1], y, z+min(1.2, d*.012))), E
    return q
inlight('来车扫光', (.84, .92, 1), .07, passing(514, 6.6, 5.0, 1.62, 425, 25))
inlight('来车扫光2', (.86, .93, 1), .06, passing(330, 7.2, 1.9, 1.25, 270)); inlight('来车扫光3', (.86, .93, 1), .06, passing(425, 7.2, 1.7, 1.25, 378)); inlight('来车扫光4', (.86, .93, 1), .06, passing(598, 9, 1.6, 1.25, 556))
def lamps(j):
    def q(f):
        y = ((-20-GAP*j+VF*f+GAP) % (2*GAP))-GAP; return Vector((-8.9, y, 8.6)), .75*max(0, math.cos(math.pi/2*y/GAP))**2/(1+(y/22)**2)
    return q
def linked(name, objs):
    c = D.collections.new(name)
    for o in objs: c.objects.link(o)
    return c
def pulse(f, back=9): return sum(max(0, math.cos(math.pi/2*(((-20-GAP*j+VF*f-back+GAP) % (2*GAP))-GAP)/GAP))**3 for j in (0, 1))

BC_ = linked('只照棒球', [BALL, MIR])
def ball_warm(f): return Vector((.80, -.72+.25*math.sin(f*.115), 1.46)), (2.4 if 285 < f < F0 else 3.0 if f > 600 else 1.5)+2.6*max(0, pulse(f)-.68)*3
def ball_cold(f): return PH.matrix_basis.translation*0+Vector((-.24, -.62, 1.10)), (1.9+.8*talk(f))*(1 if f < 455 else max(.35, 1-(f-455)/40))
inlight('路灯照球', K.SODIUM, .10, ball_warm); inlight('手机照球', (.34, .62, 1), .03, ball_cold)
for n_ in ('路灯照球', '手机照球'): D.objects[n_].light_linking.receiver_collection = BC_; D.objects[n_].light_linking.blocker_collection = BC_; D.objects[n_].visible_glossy = False

PC_ = linked('只照手机', PHO); q_ = PM @ scr(0, .012, 0)
sl = K.area('手机反光', q_+sn*.26+Vector((-.20, 0, .13)), q_, (.018, .30), 1, (1, .66, .36), BODY); sl.light_linking.receiver_collection = PC_
for f in fs:
    sl.location = q_+sn*.26+Vector((-.24+.16*((f % 54.2)/54.2), 0, .13)); sl.data.energy = .10+.55*pulse(f, 0)*(1 if f < 300 else max(.0, 1-(f-300)/30)); sl.keyframe_insert('location', frame=f); sl.data.keyframe_insert('energy', frame=f)
def rake(f):
    u = (f % 54.2)/54.2; k = 1 if f < 300 else max(0, 1-(f-300)/60); return Vector((PL.x-.46+.10*u, -1.02+.16*u, 1.27)), (.55+1.7*pulse(f, 0))*k
inlight('手机侧后光', (1, .60, .26), .035, rake); D.objects['手机侧后光'].light_linking.blocker_collection = RC
for j in (0, 1): inlight('路灯扫光%d' % j, K.SODIUM, .16, lamps(j))

paper_ = mat('糖纸_蜡纸', (.40, .42, .45), .55)
def coin(i, x, y, rad, th, m_, dn, up, h):
    P_ = [(0, th*.80), (rad*.55, th*.86), (rad*.70, th*.78), (rad*.90, th*.78), (rad*.93, th), (rad*.985, th), (rad, th*.9), (rad, th*.1), (rad*.98, 0)]; n = 56; V = []; F = []
    for q, z in P_: V += [(q*math.cos(2*math.pi*k/n), q*math.sin(2*math.pi*k/n), z) for k in range(n)]
    for a in range(len(P_)-1):
        for k in range(n): F.append((a*n+k, a*n+(k+1) % n, (a+1)*n+(k+1) % n, (a+1)*n+k))
    o = mesh('零钱', V, F, m_, BODY); RC.objects.link(o)
    for f, x_, y_, z, tip, yaw in slide(o, Vector((x, y, dz(x, y)+.0008)), i*1.3, 0, dn, up, .4, 3+i, lag=i % 2, hop=h, flut=1.2, seed=9+i, jit=.003):
        o.location = (x_, y_, z); o.rotation_euler = (tip, 0, yaw); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
nic = mat('零钱_镍', (.30, .29, .27), .42, 1); cop = mat('零钱_铜', (.26, .115, .055), .48, 1)
coin(0, .100, -.762, .01213, .00175, nic, .16, -.105, .03); coin(1, .134, -.778, .00953, .0015, cop, .15, .19, .035); coin(2, .160, -.758, .01213, .00175, nic, .17, .165, .03)
def wrapper(i, x, y, rot, h):
    V = []; F = []; nx, ny = 14, 8; r = random.Random(i)
    for a in range(nx+1):
        for b in range(ny+1):
            u, w = a/nx*2-1, b/ny*2-1; pin = .25+.75*min(1, abs(abs(u)-.62)*5) if abs(u) > .42 else 1
            q = Vector((u*.026, w*.013*pin, 0)); V.append((q.x, q.y, .005*pin*(1-w*w)+.0045*noise.noise(Vector((u*3+i*9, w*3, i)))+.0035))
    for a in range(nx):
        for b in range(ny): k = a*(ny+1)+b; F.append((k, k+1, k+ny+2, k+ny+1))
    o = mesh('糖纸', V, F, paper_, BODY); RC.objects.link(o)
    for f, x_, y_, z, tip, yaw in slide(o, Vector((x, y, dz(x, y))), rot, 0, (.17, .11, .21)[i], (-.10, .24, .17)[i], .8, 5+i, lag=i, hop=h, flut=2.5, seed=4+i, jit=.004):
        o.location = (x_, y_, z); o.rotation_euler = (tip, tip*.5, yaw); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
gm_ = [mat('碎屑_盐', (.55, .55, .55), .6), mat('碎屑_面包', (.22, .13, .06), .8), mat('碎屑_灰', (.16, .15, .14), .95)]
for k_, m_ in enumerate(gm_):
    P = []
    for i in range((70, 60, 420)[k_]):
        x, y = rnd.gauss(-.12, .13) if i % 2 else rnd.uniform(-.6, .2), rnd.uniform(-.90, -.745); q = rnd.uniform(*((.0004, .0010), (.0005, .0013), (.00015, .0004))[k_]); P.append((x, y, dz(x, y)+q*.6, q))
    v, F = octas(P); mesh('碎屑', v, F, m_, BODY)
wrapper(0, .055, -.79, .5, .06); wrapper(1, -.41, -.80, -.4, .05)

sc = PM @ scr(0, 0, 0)
c0 = sc+sn*.088+Vector((.012, 0, .006))
RIG = link(D.objects.new('CAM_RIG', None), BODY)
for f in fs:
    h, p, r = body(f); k = rum(f); q = 0
    dz = -(.35 if f > 260 else .10)*h+k*.0022*(1 if f % 3 else -1)
    RIG.location = (k*.0012*(1 if f % 2 else -1), 0, dz); RIG.rotation_euler = (0, math.radians(-.35*r), 0); RIG.keyframe_insert('location', frame=f); RIG.keyframe_insert('rotation_euler', frame=f)
def at(x, y, d, side=0, up=0): p = PM @ scr(x, y, 0); return p, p+sn*d+Vector((side, 0, up))
a0, b0 = at(.006, -.004, .225, .055, -.012); a1, b1 = at(.004, .010, .205, .075, .004); a2, b2 = at(.004, -.012, .290, .060, .055)
BC = Vector((.004, -.403, 1.226))
POS = [(1, b0), (70, b1), (150, b2), (215, (-.165, -.33, 1.200)), (292, (-.120, -.05, 1.245)), (368, (-.100, .02, 1.248)), (F0, (-.130, .46, 1.250)), (RUM, (-.105, .30, 1.246)),
       (530, (-.030, .17, 1.250)), (590, (.015, .07, 1.262)), (ROAD, (.006, .05, 1.264)), (N, (.004, .01, 1.266))]
TGT = [(1, a0), (70, a1), (150, (-.145, -.795, 1.070)), (215, (-.09, -.80, 1.085)), (292, (.0, -.403, 1.232)), (368, (.004, -.403, 1.232)), (F0, (.128, -.75, 1.150)), (RUM, (.105, -.75, 1.146)),
       (530, (.060, -.75, 1.150)), (590, (.012, -.75, 1.195)), (ROAD, (.005, -.75, 1.205)), (N, (.004, -.75, 1.212))]
LENS = [(1, 66), (70, 70), (150, 62), (215, 58), (292, 72), (368, 70), (F0, 50), (RUM, 50), (530, 48), (590, 50), (ROAD, 52), (N, 55)]
def focus():
    PHP = PM @ scr(0, 0, 0); K_F = [(1, 'p'), (230, 'p'), (258, 'b'), (438, 'b'), (458, 'r'), (487, 'r'), (500, 'b'), (N+1, 'b')]; out = []
    for f in range(0, N+2):
        p, t = K.spline(POS, f), K.spline(TGT, f); a = (t-p).normalized(); d = dict(p=(PHP-p).dot(a), b=(BC+Vector((0, .024, 0))-p).dot(a), r=9.0)
        a_ = [k for k in K_F if k[0] <= f] or K_F[:1]; b_ = [k for k in K_F if k[0] > f] or K_F[-1:]; u = 0 if b_[0][0] == a_[-1][0] else (f-a_[-1][0])/(b_[0][0]-a_[-1][0]); u = u*u*(3-2*u)
        out.append((f, 1/((1-u)/max(.06, d[a_[-1][1]])+u/max(.06, d[b_[0][1]]))))
    return out
FOC = focus()
FST = [(1, 8), (70, 8), (150, 7), (215, 5.6), (292, 5), (378, 5), (F0, 5.6), (RUM, 6.3), (530, 5.6), (N, 5.6)]
cam = K.camera(N, POS, TGT, LENS, focus=FOC, fstop=4.0, parent=RIG, shake=(.0013, .07), roll=[(1, 4), (150, 0), (N, 0)], seed=64)
cam.data.dof.aperture_blades = 0; cam.data.dof.aperture_ratio = 1.33
for f in range(1, N+1, 3): cam.data.dof.aperture_fstop = K.spline(FST, f); cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
look.wear(1.0, skip=(*PHM, '夜路_远灯', '夜路_白线', '夜路_黄线', '夜路_墙', '收据', '碎屑', '近雪', 'LI_ball', '来车', '前车'))

import json
for c in json.load(open(os.path.join(CL, 'takes', 's09_subs.json'), encoding='utf-8'))['06-04']: T.CUES.append(dict(k='line', who=c['who'], zh=c['zh'], en=c['en'], f0=c['start'], f1=c['start']+c['dur']))
T.finish(cam)
