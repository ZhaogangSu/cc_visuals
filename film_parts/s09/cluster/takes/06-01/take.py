"""render script"""
import bpy, sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(CL, 'lib'))
import s09_kit as K, text3d as T, look
import bmesh
from mathutils import Vector, Matrix, Euler, Quaternion, noise
D = bpy.data; F = 540
S = K.scene(F, exposure=0.25)
COL = S.collection
rnd = random.Random(601)

V = 20.32/30; LP = 9; SHIFT = 12*30.48+V*LP; X0 = -5.8
for n in ['HEARSE_ROOT']+[o.name for o in D.collections['车流'].objects if o.type == 'EMPTY']:
    for fc in K.fcurves(D.objects[n]):
        if fc.data_path == 'location' and fc.array_index == 1:
            for k in fc.keyframe_points: k.co.y += SHIFT; k.handle_left.y += SHIFT; k.handle_right.y += SHIFT
HR = D.objects['HEARSE_ROOT']
def lift(f): t = max(0, min(1, (f-385)/45)); return .076*(1-t*t*(3-2*t))
def car(f): return Vector((X0, 91.44+SHIFT-V*(f-1), lift(f)))
for fc in K.fcurves(HR):
    if fc.data_path == 'location' and fc.array_index == 2:
        while len(fc.keyframe_points): fc.keyframe_points.remove(fc.keyframe_points[0])
        for f in range(0, F+8): fc.keyframe_points.insert(f, lift(f)).interpolation = 'LINEAR'
R = K.lincoln(parent=HR, snow=True)
P = K.P
R[P['low']] = 1.0; R[P['tail']] = 1.0
K.bump(R, F, period=45, amp=.013)
hv = [fc for fc in K.fcurves(R) if fc.data_path == '["%s"]' % P['heave']][0]; HEAVE = {f: hv.evaluate(f) for f in range(0, F+8)}
K.key(R, P['travel'], [(0, 0.0), (F+1, V*(F+1))], 'LINEAR')
K.key(R, P['steer'], [(f, 1.1*noise.noise(Vector((f*.021, 4.2, 0)))) for f in range(0, F+13, 12)])
wp = []
for c in range(0, F+60, 58): wp += [(c, 0.0), (c+20, 1.0), (c+42, 0.0)]
K.key(R, P['wiper'], wp)
for n_ in ('heave', 'pitch', 'roll'):
    fc = [c for c in K.fcurves(R) if c.data_path == '["%s"]' % P[n_]][0]; a_ = fc.evaluate(F-2); b_ = fc.evaluate(F-1)
    for k in fc.keyframe_points:
        if k.co.x >= F: k.co.y = b_+(b_-a_)*(k.co.x-F+1)
    fc.update()
BM = {n_: (lambda fc: {f: fc.evaluate(f) for f in range(0, F+8)})([c for c in K.fcurves(R) if c.data_path == '["%s"]' % P[n_]][0]) for n_ in ('heave', 'pitch', 'roll')}
HEAVE = BM['heave']
BODY = D.objects['LINCOLN_BODY']; D.objects['L_雪_TRUNK'].hide_render = True; D.objects['L_后备箱内板'].hide_render = True

def pchip(keys, f):
    if len(keys[0][1]) == 1: keys = [(k, (v[0], 0.0)) for k, v in keys]
    n = len(keys)
    if f <= keys[0][0]: return Vector(keys[0][1])
    if f >= keys[-1][0]: return Vector(keys[-1][1])
    i = max(j for j in range(n) if keys[j][0] <= f)
    h = [keys[j+1][0]-keys[j][0] for j in range(n-1)]
    m = len(keys[0][1]); out = []
    for a in range(m):
        d = [(keys[j+1][1][a]-keys[j][1][a])/h[j] for j in range(n-1)]
        def sl(j):
            if j == 0: return d[0]
            if j == n-1: return d[-1]
            if d[j-1]*d[j] <= 0: return 0.0
            w1 = 2*h[j]+h[j-1]; w2 = h[j]+2*h[j-1]
            return (w1+w2)/(w1/d[j-1]+w2/d[j])
        t = (f-keys[i][0])/h[i]; p0 = keys[i][1][a]; p1 = keys[i+1][1][a]
        out.append((1+2*t)*(1-t)**2*p0 + t*(1-t)**2*h[i]*sl(i) + t*t*(3-2*t)*p1 + t*t*(t-1)*h[i]*sl(i+1))
    return Vector(out)
def smooth(keys, sig):
    """render script"""
    raw = {f: pchip(keys, f) for f in range(-40, F+60)}
    for f in range(-40, 1): raw[f] = raw[1]+(raw[2]-raw[1])*(f-1)
    for f in range(F, F+60): raw[f] = raw[F-1]+(raw[F-1]-raw[F-2])*(f-F+1)
    out = {}
    for f in range(0, F+7):
        s = sig(f); w = 0; v = raw[f]*0
        for d in range(-int(3*s), int(3*s)+1):
            g = math.exp(-.5*(d/s)**2); w += g; v = v+raw[min(F+59, max(-40, f+d))]*g
        out[f] = v/w
    return out
def ss(a, b, x): t = max(0, min(1, (x-a)/(b-a))); return t*t*(3-2*t)
def mat(name, color=(.5, .5, .5), rough=.5, metal=0, emit=0, ecol=None, **kw):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Emission Color'].default_value = (*(ecol or color), 1); I['Emission Strength'].default_value = emit
    for k, v in kw.items(): I[k.replace('_', ' ')].default_value = v
    return m, b

def lathe(name, prof, m, loc, seg=64, sm=True):
    me = D.meshes.new(name); vs = []; fs = []
    for r, z in prof:
        for i in range(seg): a = 2*math.pi*i/seg; vs.append((r*math.cos(a), r*math.sin(a), z))
    for j in range(len(prof)-1):
        for i in range(seg): k = (i+1) % seg; fs.append((j*seg+i, j*seg+k, (j+1)*seg+k, (j+1)*seg+i))
    me.from_pydata(vs, [], fs); me.materials.append(m)
    for p in me.polygons: p.use_smooth = sm
    o = D.objects.new(name, me); COL.objects.link(o); o.location = loc; return o
def rod(name, a, b, r, m):
    a, b = Vector(a), Vector(b); me = D.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=16, radius1=r, radius2=r, depth=(b-a).length, cap_ends=True); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = D.objects.new(name, me); COL.objects.link(o); o.location = (a+b)/2; o.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler(); return o
steel, _ = mat('缆_镀锌', (.22, .22, .21), .48, .85); castm, _ = mat('缆_索夹', (.15, .17, .155), .6, .35); snowm, _ = mat('缆_积雪', (.80, .82, .86), .8, Subsurface_Weight=.25, Subsurface_Scale=.02)
cpaint, cp = mat('缆_旧漆', (.20, .225, .21), .5, .15); ct = cp.id_data; wv = ct.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'Y'; wv.inputs['Scale'].default_value = 26; wv.inputs['Distortion'].default_value = .6; tcw = ct.nodes.new('ShaderNodeTexCoord'); bw = ct.nodes.new('ShaderNodeBump'); bw.inputs['Strength'].default_value = .5; bw.inputs['Distance'].default_value = .004
ct.links.new(tcw.outputs['Object'], wv.inputs['Vector']); ct.links.new(wv.outputs[0], bw.inputs['Height']); ct.links.new(bw.outputs[0], cp.inputs['Normal'])

CX = -15.55; CR = .47; Y0, Y1 = 372.0, 590.0
KB = 2.8376e-4
def cable(y): return 8.07+KB*y*y
def slope(y): return 2*KB*y
def frame_at(y): t = Vector((0, 1, slope(y))).normalized(); return Vector((CX, y, cable(y))), t, Vector((0, -t.z, t.y))
def tube(name, f_r, m, ny, na, a0=0, a1=2*math.pi, closed=True):
    v = []; f_ = []; w = na if closed else na+1
    for j in range(ny+1):
        y = Y0+(Y1-Y0)*j/ny; c, t, up = frame_at(y)
        for i in range(w): a = a0+(a1-a0)*i/na; q = f_r(y, a); v.append(tuple(c+Vector((1, 0, 0))*(q*math.cos(a))+up*(q*math.sin(a))))
    for j in range(ny):
        for i in range(na): k = (i+1) % w; f_.append((j*w+i, j*w+k, (j+1)*w+k, (j+1)*w+i))
    me = D.meshes.new(name); me.from_pydata(v, [], f_); me.materials.append(m)
    for p_ in me.polygons: p_.use_smooth = True
    o = D.objects.new(name, me); COL.objects.link(o); return o
oc = D.objects['主缆']; oc.data = oc.data.copy(); bm = bmesh.new(); bm.from_mesh(oc.data); mw_ = oc.matrix_world; keep = [m.name for m in oc.data.materials].index('吊索')
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != keep and all(-20 < (mw_@v.co).x < -14.3 and Y0+.3 < (mw_@v.co).y < Y1-.3 for v in f.verts)], context='FACES'); bm.to_mesh(oc.data); bm.free()
tube('缆_缠丝', lambda y, a: CR, cpaint, 500, 56)
def snow_r(y, a):
    e = max(0, math.sin(a)-.18+.20*noise.noise(Vector((y*.9, a*1.5, 3)))+.10*noise.noise(Vector((y*4.3, a*4, 8)))); gap = ss(-.30, .02, noise.noise(Vector((y*.42, 5, 1))))
    return CR-.006+gap*min(1, e*2.6)*(.075+.05*noise.noise(Vector((y*1.7, a*2, 0)))+.014*noise.noise(Vector((y*11, a*9, 0))))
tube('缆_积雪', snow_r, snowm, 4200, 40, math.radians(-8), math.radians(188), False)
for sx in (-.56, .56):
    v = []; f_ = []; n_ = 2600
    for j in range(n_+1):
        y = Y0+(Y1-Y0)*j/n_; c, t, up = frame_at(y); g = (y/7.62) % 1; c = c+Vector((sx, 0, 0))+up*(1.02-.10*4*g*(1-g)); rr = .011+.012*max(0, noise.noise(Vector((y*2.3, sx*9, 0)))+.05)
        for i in range(8): a = i*math.pi/4; v.append(tuple(c+Vector((1, 0, 0))*rr*math.cos(a)+up*rr*(math.sin(a)*(1.6 if math.sin(a) > 0 else 1))))
    for j in range(n_):
        for i in range(8): k = (i+1) % 8; f_.append((j*8+i, j*8+k, (j+1)*8+k, (j+1)*8+i))
    me = D.meshes.new('缆_扶手绳'); me.from_pydata(v, [], f_); me.materials.append(steel); COL.objects.link(D.objects.new('缆_扶手绳', me))
def along(o, y, off=(0, 0, 0)):
    c, t, up = frame_at(y); M_ = Matrix((Vector((1, 0, 0)), t, up)).transposed().to_4x4(); M_.translation = c+Vector((1, 0, 0))*off[0]+t*off[1]+up*off[2]; o.matrix_world = M_; return o
def inst(src, name): o = D.objects.new(name, src); COL.objects.link(o); return o
bm = bmesh.new()
def cyl(r_, d_, M_, seg=40): bmesh.ops.create_cone(bm, segments=seg, radius1=r_, radius2=r_, depth=d_, cap_ends=True, matrix=M_)
RY = Matrix.Rotation(math.pi/2, 4, 'X')
cyl(.535, .92, RY, 56); cyl(.565, .07, Matrix.Translation((0, .44, 0))@RY, 56); cyl(.565, .07, Matrix.Translation((0, -.44, 0))@RY, 56)
for sx in (-1, 1):
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((sx*.57, 0, 0))@Matrix.Diagonal((.13, .92, .13, 1)))
    for i in range(6): cyl(.024, .30, Matrix.Translation((sx*.60, -.38+i*.152, 0)), 12); cyl(.043, .045, Matrix.Translation((sx*.60, -.38+i*.152, .10)), 6)
band = D.meshes.new('缆_索夹'); bm.to_mesh(band); bm.free(); band.materials.append(castm)
bm = bmesh.new(); cyl(.017, 1.1, Matrix.Translation((-.56, 0, .50))); cyl(.017, 1.1, Matrix.Translation((.56, 0, .50))); post = D.meshes.new('缆_立柱'); bm.to_mesh(post); bm.free(); post.materials.append(steel)
glm = D.materials.new('项链灯_近'); glm.use_nodes = True; gb_ = glm.node_tree.nodes['Principled BSDF']; gb_.inputs['Base Color'].default_value = (.9, .95, 1, 1); gb_.inputs['Emission Color'].default_value = (.80, .91, 1, 1); gb_.inputs['Emission Strength'].default_value = 26; gb_.inputs['Roughness'].default_value = .2
lens_ = lathe('项链灯_灯罩', [(.062, 0), (.075, .03), (.078, .09), (.066, .14), (.036, .172), (0, .18)], glm, (0, 0, 0), 32); base_ = lathe('项链灯_灯座', [(0, -.16), (.05, -.16), (.05, -.05), (.092, -.04), (.096, 0), (.062, .004)], castm, (0, 0, 0), 32); cap_ = lathe('项链灯_雪帽', [(.074, .125), (.080, .150), (.062, .195), (.03, .215), (0, .22)], snowm, (0, 0, 0), 24)
bm = bmesh.new()
for i in range(4):
    a = i*math.pi/2+.4; bmesh.ops.create_cone(bm, segments=6, radius1=.004, radius2=.004, depth=.17, matrix=Matrix.Translation((.092*math.cos(a), .092*math.sin(a), .085)))
for z in (.05, .11, .17):
    t_ = [bm.verts.new((.092*math.cos(i*math.pi/16)*(.75 if z > .15 else 1), .092*math.sin(i*math.pi/16)*(.75 if z > .15 else 1), z+dz)) for dz in (-.004, .004) for i in range(32)]
    for i in range(32): bm.faces.new((t_[i], t_[(i+1) % 32], t_[32+(i+1) % 32], t_[32+i]))
gd = D.meshes.new('项链灯_护网'); bm.to_mesh(gd); bm.free(); gd.materials.append(steel)
for o in (lens_, base_, cap_): o.hide_render = True
k0 = math.ceil(Y0/15.24); k1 = math.floor(Y1/15.24)
for k in range(k0, k1+1):
    y = k*15.24; along(inst(band, '缆_索夹'), y)
    for d_ in (0, 7.62): along(inst(post, '缆_立柱'), y+d_)
    for src in (lens_.data, base_.data, cap_.data, gd): along(inst(src, '项链灯_近件'), y+1.1, (.10, 0, .70)).visible_shadow = src is not lens_.data
    ld = D.lights.new('项链灯_近光', 'POINT'); ld.energy = 75; ld.color = (.80, .91, 1); ld.shadow_soft_size = .075; along(inst(ld, '项链灯_近光'), y+1.1, (.10, 0, .79))
    pc, t, up = frame_at(y+1.1); rod('项链灯_灯杆', pc+Vector((.10, 0, 0))+up*.45, pc+Vector((.10, 0, 0))+up*.56, .02, steel)
for o in [o for o in COL.objects if o.name.startswith('缆_')]:
    c2 = o.copy(); COL.objects.link(c2); m4 = o.matrix_basis.copy(); m4.translation.x -= 2.75; c2.matrix_basis = m4
for n_ in ('项链灯', '项链灯晕'):
    o = D.objects[n_]; o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(o.data); mw_ = o.matrix_world
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: c.x < 0 and Y0-9 < c.y < Y1+9)(mw_@f.calc_center_median())], context='FACES'); bm.to_mesh(o.data); bm.free()

W = lambda f, x, y, z: (f, tuple(Vector((x, y, z))-car(f)))
pos = [W(1, -14.62, 560, cable(560)+.74), W(40, -14.60, 543.5, cable(543.5)+.74), W(75, -14.58, 516, cable(516)+.76), W(108, -14.5, 480, cable(480)+.85), W(138, -14.1, 435, cable(435)+.6),
       W(165, -12.8, 398, 48.0), (190, (-4.3, 30, 23.0)), (212, (-2.6, 18, 9.8)), (235, (-2.0, 11.0, 3.5)), (258, (-1.75, 7.8, 1.15)), (285, (-1.55, 6.5, .80)), (315, (-1.30, 6.0, .82)), (340, (-.85, 5.3, 1.02)),
       (363, (-.25, 3.9, 1.34)), (384, (0, 2.45, 1.37)),
       (398, (.05, 1.56, 1.245)), (410, (.13, 1.27, 1.215)), (424, (.17, 1.125, 1.13)), (442, (.155, 1.075, .985)), (465, (.125, 1.045, .890)), (500, (.108, 1.030, .838)), (540, (.094, 1.018, .800))]
POS = smooth(pos, lambda f: 7.0 if f < 360 else 7.0-3.5*ss(360, 392, f))
ANG = smooth([(1, (-3.5, -15.5)), (60, (-3.5, -14)), (120, (-3, -12.5)), (158, (-5, -16)), (188, (-9, -26)), (215, (-10, -23))], lambda f: 8.0)
TGT = smooth([(150, (0, -4, 1)), (234, (-.4, 1.5, .8)), (262, (.05, 1.5, .78)), (320, (.12, 1.5, .82)), (350, (.06, 1.0, 1.02)), (364, (0, .3, 1.06)), (382, (-.06, .32, .90)), (400, (-.17, .56, .74)), (416, (-.21, .70, .61)), (431, (-.17, .72, .62)), (448, (.0, .71, .67)), (464, (.062, .700, .709)), (500, (.068, .700, .711)), (540, (.071, .700, .712))], lambda f: 7.0 if f < 380 else 5.0)
cd = D.cameras.new('CAM_TAKE'); cam = D.objects.new('CAM_TAKE', cd); COL.objects.link(cam); S.camera = cam
cd.sensor_width = 36; cd.clip_start = .01; cd.clip_end = 20000; cd.dof.use_dof = True; cam.rotation_mode = 'QUATERNION'
n2 = lambda f, k, sp: noise.noise(Vector((f*sp, 6*7.3+k*13.1, k*3.7)))+.5*noise.noise(Vector((f*sp*2.7, 6*3.1+k*5.9, 40+k)))
LENS = smooth([(1, (50,)), (160, (50,)), (205, (64,)), (250, (52,)), (335, (52,)), (376, (36,)), (402, (31,)), (420, (31,)), (442, (50,)), (470, (78,)), (500, (89,)), (540, (94,))], lambda f: 8)
FST = smooth([(1, (1.4,)), (120, (1.8,)), (200, (2.8,)), (260, (2.2,)), (340, (2.4,)), (400, (2.8,)), (440, (5.6,)), (470, (13,)), (540, (15,))], lambda f: 6)
FOC = smooth([(1, (11.0,)), (60, (12,)), (110, (22,)), (150, (45,)), (190, (45,))], lambda f: 8)
CAMP = {}; last = None
for f in range(0, F+6):
    amp = .012+.026*ss(60, 110, f)-.023*ss(190, 250, f)-.0135*ss(385, 430, f)
    p = POS[f]+Vector([n2(f, k, .031) for k in range(3)])*max(.0008, amp)

    kb = .90*ss(385, 425, f); bq = Euler((-math.radians(BM['pitch'][f])*kb, math.radians(BM['roll'][f])*kb, 0)).to_quaternion(); p = bq@p+Vector((0, 0, HEAVE[f]*kb))
    a, e = (math.radians(x) for x in ANG[f]); q1 = Vector((-math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))).to_track_quat('-Z', 'Y')
    q2 = (bq@TGT[f]+Vector((0, 0, HEAVE[f]*kb))-p).to_track_quat('-Z', 'Y'); q = q1.slerp(q2, ss(172, 228, f))
    bank = -4*math.exp(-((f-188)/24)**2)
    q = q @ Euler([math.radians(.16)*n2(f, 3+k, .043) for k in range(2)]+[math.radians(bank+.2*n2(f, 9, .03))]).to_quaternion()
    if last and last.dot(q) < 0: q.negate()
    last = q.copy(); wpos = p+car(f); CAMP[f] = wpos.copy()
    cam.location = wpos; cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    cd.lens = LENS[f][0]; cd.keyframe_insert('lens', frame=f)
    far = (Vector((-.3, 2.55, .85))-p).length if f < 345 else (Vector((-.3, 2.55, .85))-p).length*(1-ss(345, 372, f))+(TGT[f]-p).length*ss(345, 372, f); far += (((Vector((.074, .710, .708))-p).dot(q@Vector((0, 0, -1))))-far)*ss(440, 460, f); near = 4.4
    fd = FOC[f][0]*(1-ss(180, 222, f))+far*ss(180, 222, f)
    cd.dof.focus_distance = max(.05, fd); cd.dof.keyframe_insert('focus_distance', frame=f)
    cd.dof.aperture_fstop = FST[f][0]; cd.dof.keyframe_insert('aperture_fstop', frame=f)

for o_ in (cam, cd):
    for fc in K.fcurves(o_):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

cross = [f for f in range(380, 430) if CAMP[f].y-car(f).y > 1.2 and CAMP[f].y-car(f).y < 1.95]
for n in ('L_后窗',):
    o = D.objects[n]
    for f, h in ((0, False), (cross[0], True), (cross[-1]+1, False)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)

SN = D.objects['SNOW']; blocks = sorted([o for o in D.collections['雪'].objects if o.type == 'MESH'], key=lambda o: o.name)
drift = lambda f: Vector((.25*f-.25, .05*f-.05, -.0366667*f+.04)); best = {}
for f in range(1, F+1, 3):
    c = CAMP[f]-drift(f)-Vector((0, 10, 0)); base = [math.floor((c[i]+.5)/8) for i in range(3)]
    for i in range(-4, 5):
        for j in range(-7, 5):
            for k in range(-3, 4):
                g = (base[0]+i, base[1]+j, base[2]+k); d = (Vector(g)*8+Vector((4, 4, 4))-c); d.y *= .55; d = d.length
                if d < best.get(g, 1e9): best[g] = d
cells = sorted(best, key=lambda g: (round(best[g], 3), g))
for o, g in zip(blocks, cells): o.location = Vector(g)*8+Vector((0, 0, 0))
for o in blocks[len(cells):]: o.hide_render = True
nv = []; nf = []; r2 = random.Random(77)
for i in range(16000):
    f = r2.uniform(1, F); f = int(f if r2.random() < .55 else r2.uniform(180, 430)); a = r2.uniform(0, 6.2832); q_ = .45+5.5*r2.random()**.6
    c = CAMP[f]-drift(f)+Vector((q_*math.cos(a), r2.uniform(-9, 1), q_*math.sin(a))); h_ = r2.uniform(.004, .0095); b0 = len(nv)
    nv += [tuple(c+Vector(d)*h_) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    nf += [tuple(b0+k for k in t) for t in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
nm = D.meshes.new('近雪'); nm.from_pydata(nv, [], nf); nm.materials.append(D.materials['雪花']); no_ = D.objects.new('近雪', nm); COL.objects.link(no_); no_.parent = SN; no_.visible_shadow = False
sm = D.materials['雪花']; nt = sm.node_tree; N = nt.nodes; L = nt.links
out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]; src = out.inputs[0].links[0].from_socket
tc = N.new('ShaderNodeTexCoord'); tc.object = R; sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
def M(op, a, b=None, c=None):
    m = N.new('ShaderNodeMath'); m.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None: continue
        if isinstance(x, (int, float)): m.inputs[i].default_value = x
        else: L.new(x, m.inputs[i])
    return m.outputs[0]
ins = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', sp.outputs[0]), .98), M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', sp.outputs[1]), 2.75), M('LESS_THAN', sp.outputs[2], 1.5)))
mx = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent'); L.new(ins, mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])

D.objects['MINTS'].hide_render = True
CUPX, CUPY, CUPR, RR, BZ0 = .045, .700, .0390, .00985, .664
def mesh(name, v, f, m, parent, smooth_=True):
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m)
    for p_ in me.polygons: p_.use_smooth = smooth_
    o = D.objects.new(name, me); COL.objects.link(o); o.parent = parent; return o
def nz(a, b, c=0): return noise.noise(Vector((a, b, c)))
pv = D.objects.new('糖_支点', None); COL.objects.link(pv); pv.parent = BODY
roll = D.objects.new('糖_卷', None); COL.objects.link(roll); roll.parent = pv

import hero
hero._got['mints.blend'] = (os.path.join(CL, 'hero', 'mints.blend'), 'local')
HM = hero._load('mints', False); HM['hero_as'] = 'mints'; COL.children.link(HM); HP = hero.parts(HM); hr = HP['HERO_mints_ROOT']
hr.parent = roll; hr.matrix_parent_inverse = Matrix.Identity(4); hr.rotation_mode = 'XYZ'; TURN = math.radians(-42); hr.rotation_euler = (0, -math.pi/2, TURN); hr.location = (.00985*math.cos(TURN), .00985*math.sin(TURN), .0303)
tk_ = HP['mints_尾巴'].data.shape_keys.key_blocks

LEAN = math.radians(13); OFF = CUPR-RR/math.cos(LEAN)-math.tan(LEAN)*(.688-BZ0)
for f in range(360, F+6):
    u = (f-1) % 45 if f < F else f-496; hop = math.exp(-u/5.5)*abs(math.sin(u*.62)); w = 6.0*hop
    pv.rotation_euler = (math.radians(-1.5+1.2*math.exp(-u/7)*math.sin(u*.8)), LEAN-math.radians(w), math.radians(5*math.exp(-u/14)*math.sin(u*.3)))
    pv.location = (CUPX+OFF-.0010*hop, CUPY-.004, BZ0+.0022*math.exp(-u/3)*abs(math.sin(u*1.1))); pv.keyframe_insert('rotation_euler', frame=f); pv.keyframe_insert('location', frame=f)
    for_ = noise.noise(Vector((f*.16, 3, 3)))
    for n_, v_ in (('上下', 1.25+.55*math.exp(-u/9)*math.cos(u*1.3)+.10*for_), ('拧', .5), ('角', .7), ('左右', -.95+.40*math.exp(-u/11)*math.sin(u*1.1)+.10*noise.noise(Vector((f*.13, 8, 1))))): tk_[n_].value = v_; tk_[n_].keyframe_insert('value', frame=f)
def in_car(o): bpy.context.view_layer.update(); return BODY.matrix_world.inverted()@o.matrix_world

st = D.objects['INT_BODY_SEATS_REAR']; st.data = st.data.copy(); SMW = in_car(st); IM = SMW.inverted(); DX = -.42; NP = [0]
for q_ in st.data.vertices:
    c = SMW@q_.co; dx = c.x-DX
    if abs(dx) > .42 or c.z < .44: continue
    d2 = (dx/.19)**2+((c.y-.80)/.17)**2; g = math.exp(-d2**1.4); th = math.atan2((c.y-.80), dx); ring = math.exp(-((math.sqrt(d2)-1.15)/.30)**2)
    top = ss(.47, .54, c.z)*(1-ss(.62, .70, c.z)); NP[0] += top*g > .5; dz = top*(-.048*g+.007*ring+(.0045*ring+.0035*g*math.sqrt(d2))*math.sin(th*13+2*nz(c.x*9, c.y*9)))
    bk = math.exp(-((dx/.20)**2+((c.z-.80)/.17)**2)**1.3)*ss(.64, .72, c.z); q_.co = IM@(c+Vector((0, .030*bk+.003*bk*math.sin(c.z*90+3*nz(c.x*8, c.z*8)), dz)))

def lamp_in(name, loc_x, z, size, watts, look, color=(1, .62, .30)):
    o = K.area(name, (loc_x, 0, z), look, size, 0, color, parent=R)
    for f in range(355, F+2):
        lp = LP*(1-max(0, min(1, (f-420)/120))); u = ((f-2-lp+22.5) % 45)/45; y = .7+(-3.6+7.2*u); o.location = (loc_x, y, z); o.rotation_euler = (Vector(look)-o.location).to_track_quat('-Z', 'Y').to_euler()
        o.data.energy = watts*(.55+.45*ss(425, 450, f))*(math.exp(-((y-.15)/(1.25 if y < .15 else 1.7))**2)+.09)*ss(355, 395, f); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.data.keyframe_insert('energy', frame=f)
    return o
lamp_in('桥灯_扫进来', -1.55, 1.75, (.25, .25), 85, (-.15, .75, .62))
rim = K.area('杯架_冷轮廓', (-.12, .12, 1.22), (.04, .72, .70), (.30, .10), .65, (.62, .78, 1.0), parent=BODY)
for f in range(380, F+2, 4): rim.data.energy = K.mono([(380, .65), (510, .65), (536, .22)], f); rim.data.keyframe_insert('energy', frame=f)
K.area('车里_微光', (0, .55, 1.41), (0, .75, .6), (.7, .5), .50, (1, .78, .55), parent=BODY)

def oncoming(f0, w, sg):
    o = K.area('对面车灯_扫进来', (1.55, .1, 1.6), (.07, .7, .70), (.30, .12), 0, (1, .90, .74), parent=R)
    for f in range(400, F+2):
        t = (f-f0)/sg; y = .15+.45*max(-2, min(2, t)); o.location = (1.55, y, 1.62); o.rotation_euler = (Vector((.05, .7, .68))-o.location).to_track_quat('-Z', 'Y').to_euler()
        o.data.energy = w*math.exp(-t*t*(1 if t < 0 else 2.2)); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.data.keyframe_insert('energy', frame=f)
oncoming(480, 34, 9); oncoming(434, 15, 8)

carpet, _ = mat('地毯_黑', (.006, .0055, .005), .95)
for n_ in ('INT_BODY_FLOOR', 'INT_BODY_FLOORMATS', 'INT_BODY_SNOWMELT'):
    for sl in D.objects[n_].material_slots: sl.link = 'OBJECT'; sl.material = carpet

nap, _ = mat('餐巾纸', (.62, .58, .50), .9); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
for v in bm.verts:
    c = v.co.copy(); k = 1+.35*noise.noise(c*2.3)+.22*abs(noise.noise(c*5.1+Vector((3, 0, 0))))+.08*noise.noise(c*13); v.co = Vector((c.x*.026*k, c.y*.026*k, max(-.006, min(.0085+.002*noise.noise(c*4), c.z*.016*k))))
me = D.meshes.new('餐巾纸'); bm.to_mesh(me); bm.free(); me.materials.append(nap); no = D.objects.new('餐巾纸', me); COL.objects.link(no); no.parent = BODY; no.location = (.057, .700, .6555)

sv = []; sf = []; r4 = random.Random(91)
for i in range(42000):
    x = X0+r4.choice((-.82, .82))+r4.gauss(0, .15); y = r4.uniform(150, 335); z = min(.9, r4.expovariate(1/.17)); h_ = r4.uniform(.0010, .0034); b0 = len(sv); c = (x, y, z+.01)
    sv += [(c[0]+d[0]*h_, c[1]+d[1]*h_, c[2]+d[2]*h_) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    sf += [tuple(b0+k for k in t) for t in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
dm = D.materials.new('水花_玻璃'); dm.use_nodes = True; dn = dm.node_tree; db = dn.nodes['Principled BSDF']; db.inputs['Base Color'].default_value = (.75, .78, .82, 1); db.inputs['Roughness'].default_value = .25
dt = dn.nodes.new('ShaderNodeTexCoord'); dt.object = R; ds = dn.nodes.new('ShaderNodeSeparateXYZ'); dn.links.new(dt.outputs['Object'], ds.inputs[0])
def DM(op, a, b):
    m = dn.nodes.new('ShaderNodeMath'); m.operation = op
    for i, x in enumerate((a, b)):
        if isinstance(x, (int, float)): m.inputs[i].default_value = x
        else: dn.links.new(x, m.inputs[i])
    return m.outputs[0]
env = DM('MULTIPLY', DM('POWER', 2.718, DM('MULTIPLY', DM('SUBTRACT', ds.outputs[1], 1.7), -.55)), .75)
dn.links.new(DM('MULTIPLY', DM('GREATER_THAN', ds.outputs[1], 1.72), DM('LESS_THAN', ds.outputs[2], env)), db.inputs['Alpha'])
me = D.meshes.new('水花'); me.from_pydata(sv, [], sf); me.materials.append(dm); o = D.objects.new('水花', me); COL.objects.link(o); o.visible_shadow = False

AR = D.objects['INT_BODY_ARMREST_REAR']; ARM = in_car(AR); AMI = ARM.inverted()
def drop(x, y): h, l, n_, i_ = AR.ray_cast(AMI@Vector((x, y, .80)), Vector((0, 0, -1))); return (ARM@l) if h else None
stm, sb_ = mat('咖啡渍', (.085, .042, .018), .50); st_n = sb_.id_data; an = st_n.nodes.new('ShaderNodeTexNoise'); an.inputs['Scale'].default_value = 210; an.inputs['Detail'].default_value = 6; ar_ = st_n.nodes.new('ShaderNodeMapRange'); ar_.inputs[1].default_value = .34; ar_.inputs[2].default_value = .56; ar_.inputs[4].default_value = .88
at_ = st_n.nodes.new('ShaderNodeTexCoord'); st_n.links.new(at_.outputs['Object'], an.inputs['Vector']); st_n.links.new(an.outputs[0], ar_.inputs[0]); ar_.inputs[1].default_value = .25; ar_.inputs[2].default_value = .75
ed = st_n.nodes.new('ShaderNodeAttribute'); ed.attribute_name = '淡'; mu = st_n.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
st_n.links.new(ar_.outputs[0], mu.inputs[0]); st_n.links.new(ed.outputs['Fac'], mu.inputs[1]); st_n.links.new(mu.outputs[0], sb_.inputs['Alpha'])
def stain(cx, cy, r0, r1, a0, a1, seed):
    v = []; f_ = []; n_ = 90; m_ = 10; ok = []; fade = []; full = a1-a0 > 6.28
    for i in range(n_+1):
        a = a0+(a1-a0)*i/n_; w = .5+.5*noise.noise(Vector((a*2.2, seed, 0)))+.25*noise.noise(Vector((a*9, seed, 3)))
        for j in range(m_+1):
            t_ = j/m_; e_ = (1-t_)**.8 if r0 == 0 else math.sin(math.pi*min(1, max(0, t_)))**1.3; fade.append(.62*e_*(1 if full else min(1, 5*i/n_, 5*(1-i/n_))))
            rr = r0+(r1-r0)*w*1.25*t_; q_ = drop(cx+rr*math.cos(a), cy+rr*math.sin(a)); ok.append(q_ is not None and q_.z > .668); v.append(tuple(q_+Vector((0, 0, .00022))) if q_ else (0, 0, 0))
    for i in range(n_):
        for j in range(m_):
            q4 = (i*(m_+1)+j, i*(m_+1)+j+1, (i+1)*(m_+1)+j+1, (i+1)*(m_+1)+j)
            if all(ok[k] for k in q4) and max(v[k][2] for k in q4)-min(v[k][2] for k in q4) < .003: f_.append(q4)
    o = mesh('咖啡渍', v, f_, stm, BODY); o.data.attributes.new('淡', 'FLOAT', 'POINT').data.foreach_set('value', fade)
stain(.045, .700, .0425, .0520, .5, 3.4, 1); stain(.045, .700, .0430, .0560, 2.3, 4.5, 7); stain(-.004, .745, 0, .0060, 0, 6.2832, 8); stain(.004, .722, 0, .0026, 0, 6.2832, 9); stain(-.004, .790, .0345, .0400, .5, 2.6, 2); stain(-.004, .790, .0350, .0385, 3.6, 4.7, 6); stain(.062, .762, 0, .0085, 0, 6.2832, 3); stain(.030, .772, 0, .0045, 0, 6.2832, 4); stain(.086, .748, 0, .0035, 0, 6.2832, 5)
crm, _ = mat('碎屑', (.38, .26, .15), .9); cw_, _ = mat('糖粉', (.80, .80, .76), .9)
r3 = random.Random(5)
for m_, n_, (cx, cy, sg), (ra, rb) in ((crm, 70, (.045, .765, .035), (.0002, .0009)), (cw_, 160, (.070, .748, .016), (.00010, .00045)), (cw_, 420, (.000, .735, .034), (.00005, .00022)), (crm, 60, (.004, .728, .020), (.0001, .0005))):
    bm = bmesh.new()
    for i in range(n_):
        q_ = drop(r3.gauss(cx, sg), r3.gauss(cy, sg*.6))
        if q_ is None or q_.z < .668: continue
        a = r3.uniform(ra, rb); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=a, matrix=Matrix.Translation(q_+Vector((0, 0, a*.6)))@Euler([r3.uniform(0, 3) for _ in range(3)]).to_matrix().to_4x4()@Matrix.Diagonal((1.3, .8, .7, 1)))
    me = D.meshes.new('碎屑'); bm.to_mesh(me); bm.free(); me.materials.append(m_); o = D.objects.new('碎屑', me); COL.objects.link(o); o.parent = BODY
hm_, _ = mat('白头发', (.85, .84, .80), .35); cu = D.curves.new('白头发', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .00006; cu.bevel_resolution = 2; hp = []
for i in range(60):
    t = i/59; x = .108-.100*t; y = .752+.012*math.sin(t*5.0)+.010*t; q_ = drop(x, y); z = q_.z if q_ and q_.z > .668 else (hp[-1][2] if hp else .682); hp.append((x, y, z+.0002+.0022*max(0, math.sin(t*9))**3))
sp_ = cu.splines.new('POLY'); sp_.points.add(59)
for i, q_ in enumerate(hp): sp_.points[i].co = (*q_, 1)
cu.materials.append(hm_); o = D.objects.new('白头发', cu); COL.objects.link(o); o.parent = BODY

lm = [m for m in st.data.materials if m.name == 'LI_leather'][0].copy(); lm.name = 'LI_leather_旧'; st.data.materials[[m.name for m in st.data.materials].index('LI_leather')] = lm
lt = lm.node_tree; lb = [n for n in lt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; tl = lt.nodes.new('ShaderNodeTexCoord'); vl = lt.nodes.new('ShaderNodeTexVoronoi'); vl.feature = 'DISTANCE_TO_EDGE'; vl.inputs['Scale'].default_value = 75; nl = lt.nodes.new('ShaderNodeTexNoise'); nl.inputs['Scale'].default_value = 9; nl.inputs['Detail'].default_value = 5
vm = lt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; vm.inputs[1].default_value = (.05, .05, .05); lt.links.new(nl.outputs['Color'], vm.inputs[0]); lt.links.new(tl.outputs['Object'], vm.inputs[2]); lt.links.new(tl.outputs['Object'], nl.inputs['Vector']); lt.links.new(vm.outputs[0], vl.inputs['Vector'])
m1 = lt.nodes.new('ShaderNodeMapRange'); m1.inputs[1].default_value = 0; m1.inputs[2].default_value = .045; m1.inputs[3].default_value = 1; m1.inputs[4].default_value = 0; m2 = lt.nodes.new('ShaderNodeMapRange'); m2.inputs[1].default_value = .42; m2.inputs[2].default_value = .60
lt.links.new(vl.outputs['Distance'], m1.inputs[0]); lt.links.new(nl.outputs[0], m2.inputs[0]); mu = lt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; lt.links.new(m1.outputs[0], mu.inputs[0]); lt.links.new(m2.outputs[0], mu.inputs[1])
mc_ = lt.nodes.new('ShaderNodeMix'); mc_.data_type = 'RGBA'; mc_.inputs[7].default_value = (.045, .028, .016, 1); lt.links.new(mu.outputs[0], mc_.inputs[0]); bc = lb.inputs['Base Color']
if bc.is_linked: lt.links.new(bc.links[0].from_socket, mc_.inputs[6])
else: mc_.inputs[6].default_value = bc.default_value
lt.links.new(mc_.outputs[2], bc); bl = lt.nodes.new('ShaderNodeBump'); bl.invert = True; bl.inputs['Strength'].default_value = .6; bl.inputs['Distance'].default_value = .0012; lt.links.new(mu.outputs[0], bl.inputs['Height'])
if lb.inputs['Normal'].is_linked: lt.links.new(lb.inputs['Normal'].links[0].from_socket, bl.inputs['Normal'])
lt.links.new(bl.outputs[0], lb.inputs['Normal'])

tm = D.objects['L_尾灯罩_L'].data.materials[0]; tt_ = tm.node_tree; tb = [n for n in tt_.nodes if n.type == 'BSDF_PRINCIPLED'][0]
def TM(op, a, b=0.0):
    m = tt_.nodes.new('ShaderNodeMath'); m.operation = op
    for i_, x in enumerate((a, b)):
        if isinstance(x, (int, float)): m.inputs[i_].default_value = x
        else: tt_.links.new(x, m.inputs[i_])
    return m.outputs[0]
tq = tt_.nodes.new('ShaderNodeTexCoord'); tx_ = tt_.nodes.new('ShaderNodeSeparateXYZ'); tt_.links.new(tq.outputs['Object'], tx_.inputs[0]); ax = TM('ABSOLUTE', tx_.outputs[0]); az = tx_.outputs[2]
gr = TM('ADD', .40, TM('MULTIPLY', .85, TM('MULTIPLY', TM('ABSOLUTE', TM('SINE', TM('MULTIPLY', ax, 349))), TM('ABSOLUTE', TM('SINE', TM('MULTIPLY', az, 349))))))
def blob(cz, w, k):
    d2 = TM('ADD', TM('POWER', TM('ABSOLUTE', TM('SUBTRACT', ax, .715)), 2), TM('POWER', TM('ABSOLUTE', TM('SUBTRACT', az, cz)), 2)); return TM('MULTIPLY', k, TM('POWER', 2.718, TM('MULTIPLY', d2, -1/w**2)))
tot = TM('MULTIPLY', gr, TM('ADD', .10, TM('ADD', TM('ADD', blob(.765, .026, 3.0), blob(.765, .075, .75)), TM('ADD', blob(.895, .024, 1.8), blob(.895, .070, .5)))))
ec = tb.inputs['Emission Color']; vs_ = tt_.nodes.new('ShaderNodeVectorMath'); vs_.operation = 'SCALE'
tt_.links.new(ec.links[0].from_socket, vs_.inputs[0]); tt_.links.new(tot, vs_.inputs['Scale']); tt_.links.new(vs_.outputs[0], ec)

TK = D.objects['L_TRUNK_漆面']; TKM = in_car(TK); TKI = TKM.inverted()
def tk(x, y):
    a_ = TKI@Vector((x, y, 1.4)); b_ = TKI@Vector((x, y, .8)); h, l, n_, i_ = TK.ray_cast(a_, (b_-a_).normalized()); return TKM@l if h else None
v = []; f_ = []; nx, ny = 150, 90; ok = []
for j in range(ny+1):
    for i in range(nx+1):
        x = -.74+1.48*i/nx; y = 1.64+.80*j/ny; q_ = tk(x, y); t = (y-1.64)/.80
        k = noise.noise(Vector((x*5, y*3, 0)))+.55*noise.noise(Vector((x*15, y*7, 4)))+.25*noise.noise(Vector((x*45, y*30, 7))); h_ = max(0, min(1, (.62-1.55*t+.30*abs(x/.74)**3+.75*k)*2.2)); ok.append(q_ is not None and h_ > .02)
        v.append(tuple(q_+Vector((0, 0, -.002+h_*(.014+.012*k*k+.012*(1-t))))) if q_ else (0, 0, 0))
for j in range(ny):
    for i in range(nx):
        q4 = (j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i)
        if any(ok[k] for k in q4) and all(v[k][2] > .5 for k in q4): f_.append(q4)
TRK = D.objects['TRUNK']; ts = mesh('箱盖_积雪', v, f_, snowm, BODY); wmat = D.materials.new('水珠_水'); wmat.use_nodes = True; wb = wmat.node_tree.nodes['Principled BSDF']; wb.inputs['Base Color'].default_value = (.30, .29, .27, 1); wb.inputs['Roughness'].default_value = .04; wb.inputs['Specular IOR Level'].default_value = .6; wb.inputs['Alpha'].default_value = .55
v = []; f_ = []; r5 = random.Random(12)
for i in range(3400):
    x = r5.uniform(-.70, .70); y = 1.75+.72*r5.random()**.7; q_ = tk(x, y)
    if q_ is None: continue
    a = r5.uniform(.0008, .0030)*(1.6 if r5.random() < .08 else 1); ln = 1+(r5.random() < .16)*r5.uniform(3, 22); b0 = len(v)
    for (rr, zz) in ((1, 0), (.75, .55), (.35, .85)):
        for k in range(8): th = k*math.pi/4; v.append((q_.x+a*rr*math.cos(th), q_.y+a*rr*ln*math.sin(th), q_.z+a*.55*zz))
    for m_ in range(2):
        for k in range(8): f_.append((b0+m_*8+k, b0+m_*8+(k+1) % 8, b0+m_*8+8+(k+1) % 8, b0+m_*8+8+k))
    f_.append(tuple(b0+16+k for k in range(8)))
mesh('箱盖_水珠', v, f_, wmat, BODY)

import mathutils
for li, n_ in enumerate(('岸灯0', '岸灯1', '岸灯2')):
    o = D.objects[n_]; r6 = random.Random(40+li); vs = [q.co.copy() for q in o.data.vertices]; isl = [vs[i:i+8] for i in range(0, len(vs), 8)]; cs = [sum(q, Vector())/8 for q in isl]
    kd = mathutils.kdtree.KDTree(len(cs)); [kd.insert(Vector((c.x, c.y, 0)), i) for i, c in enumerate(cs)]; kd.balance(); keep_ = []; spare = 0
    for c, q in zip(cs, isl):
        den = noise.noise(Vector((c.x/900, c.y/900, 3)))+.6*noise.noise(Vector((c.x/260, c.y/260, 8)))
        if r6.random() < max(.10, min(1, .42+1.5*den)): keep_.append((c, (q[7]-q[0]).length/1.732))
        else: spare += 1
    while spare > 0:
        a_ = cs[r6.randrange(len(cs))]; ang = .35+.5*round(noise.noise(Vector((a_.x/2500, a_.y/2500, 1)))*3)+(math.pi/2 if r6.random() < .45 else 0); st_ = r6.uniform(34, 60); n2_ = r6.randint(10, 34); sz = r6.uniform(1.2, 2.4)
        for k in range(n2_):
            c = Vector((a_.x+math.cos(ang)*st_*k+r6.gauss(0, 3), a_.y+math.sin(ang)*st_*k+r6.gauss(0, 3), a_.z)); hit = kd.find((c.x, c.y, 0))
            if hit[2] > 170: break
            c.z = cs[hit[1]].z; keep_.append((c, sz*r6.uniform(.8, 1.2))); spare -= 1
        spare -= 1
    v = []; f_ = []
    for c, w in keep_:
        far_ = min(1, max(0, (-c.x-1500)/4000)+max(0, (-c.y-900)/2500)); hill = far_*max(0, 45+70*noise.noise(Vector((c.x/1700, c.y/1700, 5)))+25*noise.noise(Vector((c.x/500, c.y/500, 6)))); w = w*min(2.6, math.exp(r6.gauss(-.25, .55)))/2; b0 = len(v); c = c+Vector((0, 0, hill+r6.uniform(0, 14)*far_))
        v += [(c.x+dx*w, c.y+dy*w, c.z+dz*w) for dz in (-1, 1) for dy in (-1, 1) for dx in (-1, 1)]; f_ += [tuple(b0+k for k in t) for t in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    me = D.meshes.new(n_+'_街'); me.from_pydata(v, [], f_); me.materials.append(o.data.materials[0]); o.data = me

S.world.node_tree.nodes['Background'].inputs['Strength'].default_value *= .30
for o in D.collections['灯_桥路灯'].objects:
    if o.type == 'LIGHT' and o.data.type == 'SPOT':
        if o.data.users > 1 and not o.data.get('单'): o.data = o.data.copy()
        o.data.spot_size = math.radians(116); o.data.spot_blend = .75; o.data.color = (1, .60, .27); o.data.energy = (1300 if 200 < o.location.y < 226 else 3200) if o.location.x < 0 else 420
for n_ in ('L_LIGHT_尾_L', 'L_LIGHT_尾_R'): D.objects[n_].data.energy = 5
look.wear(.6, skip=('地毯', 'L_漆', '尾灯', '糖_', '缆_积雪', '咖啡渍', '白头发', '碎屑', 'LI_foil', '水花', '水珠'))
hz = look.haze(.0045, box=((-15, -75, .02), (15, 16, 13)), color=(1, .95, .88)); hz.parent = HR
for f, h in ((0, False), (402, True)): hz.hide_render = h; hz.keyframe_insert('hide_render', frame=f)

print('坑里的点', NP[0]); assert NP[0] > 200
import json
for c in json.load(open(os.path.join(CL, 'takes', 's09_subs.json'), encoding='utf-8'))['06-01']: T.narr(c['zh'], c['start'], c['start']+c['dur'])
T.finish(cam)
