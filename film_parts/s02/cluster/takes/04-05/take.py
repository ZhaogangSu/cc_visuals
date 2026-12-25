"""render script"""
import bpy, os, sys, math, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import s04_common as K
import look
import s04_table as TB
import s04_ripple as RP
from mathutils import Vector, Matrix, noise
T = '04-05'; S = bpy.context.scene; D = bpy.data; link = S.collection.objects.link
K.begin(T, smoke=.016); bpy.context.view_layer.update()
R = random.Random(405); END = 16.05; NF = 482
STAND, ASK, DROP, NO = .40, 9.45, 11.2, 12.0
HIS = Vector((1.65, .17)); FAR = {'a': (2.039, .634), 'b': (2.178, .511), 'c': (1.985, .291)}
n1 = lambda *a: noise.noise(Vector((*a, 0, 0, 0)[:3])); sm = K.smooth
def nerves(t):
    """render script"""
    if t < STAND: return 0
    if t < ASK: return (.50+.35*sm((t-5)/3.5))*sm((t-STAND)/.5)*(1+.4*n1(t*1.7, 3))
    if t < NO: return .85*math.exp(-16*(t-ASK))
    return (1.3+.4*sm((t-13)/2))*sm((t-NO)/.10)*(1+.25*n1(t*2.3, 8))
knock = lambda t: math.exp(-1.9*(t-STAND)) if t > STAND else 0

ZF = TB.FELT
def on_c(o): p = o.matrix_world.translation; return 1.4 < p.x < 2.5 and -.2 < p.y < .9 and .6 < p.z < .95
LOOSE = [o for o in D.objects if on_c(o) and o.name.startswith(('牌.', '筹码', '弹盒', '霰弹', '烟盒', '记分便笺', '圆珠笔', '车钥匙', '烟灰', '雪茄', '身.', '灰头', '火.', '环.'))]
for o in [o for o in LOOSE if o.parent not in LOOSE]: o.matrix_world = Matrix.Translation((0, 0, .0053)) @ o.matrix_world
bpy.context.view_layer.update()
def off(o): o.hide_render = o.hide_viewport = True
for o in list(D.objects):
    n = o.name
    if any(n.startswith(f'空杯_{i}') for i in (3, 4, 5, 6)) and o.type != 'EMPTY': off(o)
    if n in ('筹码.074', '筹码.076', '筹码.077', '筹码.079'): off(o)
    if n.startswith(('弹盒', '霰弹_盒')) and o.type != 'EMPTY': off(o)
    elif n == '霰弹_10' or n.startswith('霰弹_10_'): off(o)
    if n in ('牌.020', '牌.021', '牌.022', '牌.023', '牌.024'): o.matrix_world = Matrix.Translation((.035, -.125, 0)) @ o.matrix_world
bpy.context.view_layer.update()

U_ = Vector((.743, .669, 0)); V_ = Vector((-.669, .743, 0)); H3 = Vector((HIS.x, HIS.y, 0))
for i, (d_, l_, how, ang, k) in enumerate(((.735, .040, 'up', 2, 1.), (.772, .014, 'up', -3, .87), (.748, -.020, 'head', 1, 1.), (.800, -.046, 'up', 4, 1.), (.812, .050, 'head', -2, .87), (.838, .000, 'up', 2, 1.), (.662, .022, 'down', 24, 1.), (.690, -.052, 'down', -38, .87), (.655, -.028, 'down', 68, 1.), (.880, .032, 'down', 12, 1.))):
    e = D.objects[f'霰弹_{i}']; c = H3+U_*d_+V_*l_; tl = math.radians(ang)
    if how == 'down': ax = Matrix.Rotation(tl, 3, 'Z') @ U_; M = ax.to_track_quat('Z', 'Y').to_matrix(); c.z = ZF+.0114
    elif how == 'head': M = Matrix.Rotation(math.pi, 3, 'X') @ Matrix.Rotation(i*1.3, 3, 'Z'); c.z = ZF+.0692*k
    else: M = Matrix.Rotation(i*2.1, 3, 'Z'); c.z = ZF+.0003
    e.matrix_world = Matrix.Translation(c) @ M.to_4x4() @ Matrix.Diagonal((1, 1, k, 1))
bpy.context.view_layer.update()
flat = sorted([o for o in D.objects if o.name.startswith('牌.') and on_c(o)], key=lambda o: o.name); XY = list(FAR.values())+[tuple(HIS)]
for i, o in enumerate(flat):
    P = [o.matrix_world @ v.co for v in o.data.vertices]; c = sum(P, Vector())/len(P); e = max((P[1]-P[0], P[2]-P[1]), key=lambda v: v.length); near = min((c.xy-Vector(q)).length for q in XY); off(o)
    if near < .058: continue
    TB.card((c.x, c.y, ZF+.0005+max(0, c.z-ZF)*1.25), math.atan2(e.y, e.x)-math.pi/2, (R.uniform(.0003, .0022), R.uniform(.0002, .0014)), o, seed=i)
CARD = TB.card((1.7475, .172, ZF+.0004), 1.02, (.0009, .0006), flat[7], seed=77); ZC = ZF+.0012
for (x, y), a, z in (((1.60, .02), .3, .0004), ((1.655, .045), 1.35, .0012), ((1.86, .10), 2.2, .0004), ((1.93, .335), .5, .0040), ((2.10, .36), 1.9, .0045)): TB.card((x, y, ZF+z), a, (.0016, .0010), flat[R.randrange(len(flat))], seed=int(x*1000))
for x, y, tl, c in ((1.842, .235, (0, 0, .4), (.36, .028, .022)), (1.858, .252, (.10, .05, 1.), (.02, .05, .20)), (1.575, .235, (0, 0, .2), (.55, .52, .44)), (1.578, .238, (0, 0, .9), (.36, .028, .022)), (2.07, .60, (0, 0, .3), (.02, .13, .06)), (1.80, .455, (0, 0, .3), (.02, .05, .20))):
    TB.chip((x, y, ZF+.0004+(.0034 if abs(x-1.578) < .001 or abs(x-1.858) < .001 else 0)), tl, c, seed=int(x*999))
TB.crumbs((1.72, .20), .16, 140); TB.crumbs((1.95, .42), .25, 160, 9); WET = [(HIS.x-.010, HIS.y-.022, .066), (HIS.x+.034, HIS.y-.022, .058), (HIS.x+.066, HIS.y-.014, .044), (HIS.x-.030, HIS.y+.012, .046)]
TB.felt_top('C', WET); TB.felt_fur((1.74, .21), .20, 210000, WET, clear=[(*q, .0165) for q in XY])
soak = lambda t: .48*sm((t-12.55)/.5)+.52*(1-math.exp(-.75*max(0, t-12.9)))/(1-math.exp(-.75*3.1)) if t > 12.55 else 0
TB.wet_grow([(0, 0)]+[(f, min(1, soak((f-1)/30))) for f in range(376, NF, 2)])

HDC = D.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cards_hd.jpg'))
for m in D.materials:
    for n in (m.node_tree.nodes if m.node_tree else ()):
        if n.type == 'TEX_IMAGE' and n.image and n.image.name == 'cards.jpg': n.image = HDC

def tex(nt, sc, det=4, coord='Object', stretch=None):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det
    if stretch: mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(tc.outputs[coord], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs['Vector'])
    else: nt.links.new(tc.outputs[coord], n.inputs['Vector'])
    return n.outputs[0]
def ramp(nt, x, a, b, c, d):
    m = nt.nodes.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, m.inputs[0])
    for i, v in enumerate((a, b, c, d)): m.inputs[i+1].default_value = v
    return m.outputs[0]
LIQ = TB.m_liquor()
water = K.mat('sweat_water', (1, 1, 1), .0, transmission=1.); water.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.33

def clearshadow(m, a=.86):
    nt = m.node_tree; pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); ou = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); lp = nt.nodes.new('ShaderNodeLightPath'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); tr.inputs[0].default_value = (a, a, a*.97, 1)
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(pr.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs['Surface']); return m
clearshadow(water)
SPILT = K.mat('spilt_liquor', (.985, .965, .90), .02, transmission=1.); SPILT.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.22; clearshadow(SPILT, .8)

SEG = 72; _g = TB.glass((0, 0, 0)); _p = [(math.hypot(v.co.x, v.co.y), v.co.z) for v in _g.data.vertices[:len(_g.data.vertices)//96]]; D.objects.remove(_g)
_t = max(range(len(_p)), key=lambda i: _p[i][1]); HG = _p[_t][1]; _o = _p[4:_t]; _i = _p[_t+2:-4][::-1]
def ro(z): return float(np.interp(z, [q[1] for q in _o], [q[0] for q in _o]))
def inner(z): return float(np.interp(z, [q[1] for q in _i], [q[0] for q in _i]))

up = lambda t: .0044*sm((t-NO+.02)/.22)-.0006*sm((t-13)/3)
cups = {}; LEVEL = {}
def cup(key, x, y, top, yaw):
    root = D.objects.new('CUP_'+key, None); link(root); root.location = (x, y, ZF); root.rotation_euler.z = yaw; g = TB.glass((0, 0, 0), seed=len(cups)+1); g.name = 'CUP_glass_'+key; g.parent = root

    RING = 22; Rt = inner(top)+.00008; V = []; F = []; prev = None
    for j in range(RING, 0, -1):
        u = j/RING; st = len(V)
        for k in range(SEG): t = 2*math.pi*k/SEG; V.append((Rt*u*math.cos(t), Rt*u*math.sin(t), top-.0010*(1-math.exp(-(1-u)*10))))
        if prev is not None: F += [(prev+k, prev+(k+1) % SEG, st+(k+1) % SEG, st+k) for k in range(SEG)]
        prev = st
    V.append((0, 0, top-.0010)); e = len(V)-1; F += [(prev+k, prev+(k+1) % SEG, e) for k in range(SEG)]
    gm = g.data; m2 = gm.materials[0].copy(); m2.name = 'cup_inside_glass_'+key; gm.materials.append(m2); nt = m2.node_tree; pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; mr = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(tc.outputs['Object'], sx.inputs[0]); nt.links.new(sx.outputs[2], gt.inputs[0]); gt.inputs[1].default_value = top; nt.links.new(gt.outputs[0], mr.inputs[0]); mr.inputs[3].default_value = 1.51/1.36; mr.inputs[4].default_value = 1.51; nt.links.new(mr.outputs[0], pr.inputs['IOR']); LEVEL[key] = gt.inputs[1]
    tn = nt.nodes.new('ShaderNodeMix'); tn.data_type = 'RGBA'; I_ = [q for q in tn.inputs if q.type == 'RGBA']; I_[0].default_value = (.95, .865, .66, 1); I_[1].default_value = (.975, .985, .98, 1); nt.links.new(gt.outputs[0], tn.inputs[0]); nt.links.new([q for q in tn.outputs if q.type == 'RGBA'][0], pr.inputs['Base Color'])
    for p in gm.polygons:
        c = p.center; rr = math.hypot(c.x, c.y)
        if c.z > .0125 and c.z < .0625 and rr < (ro(c.z)+inner(c.z))/2: p.material_index = 1
    me = D.meshes.new('liquor_'+key); me.from_pydata(V, [], F); me.materials.append(LIQ); me.polygons.foreach_set('use_smooth', [True]*len(F)); o = D.objects.new('liquor_'+key, me); link(o); o.parent = root; RP.add(o, Rt)
    cups[key] = (root, o, top, Rt)
cup('his', HIS.x, HIS.y, HG-.0052, .3); cup('a', *FAR['a'], .0515, 1.1); cup('b', *FAR['b'], .0475, 2.0); cup('c', *FAR['c'], .0535, 4.2)
def excite(key, amp, fs): RP.excite(cups[key][1], amp, fs, len(key)+ord(key[0]))
calm = lambda t: 1.5*knock(t)*(1 if t < 1.5 else max(0, 1-(t-1.5)/.7))+(.10*math.exp(-6*(t-NO)) if t > NO else 0)
QUIET = list(range(0, 110))+list(range(355, 400))
for k in 'abc': excite(k, calm, QUIET)
shiver = lambda t: 2.1*nerves(t)+1.6*knock(t)+(.20*math.exp(-7*(t-DROP)) if t > DROP else 0)
excite('his', shiver, range(0, NF))
hop = lambda t, s, h: h*abs(math.sin((t-STAND)*26+s))*math.exp(-8*(t-STAND)) if t > STAND else 0
base0 = Vector((HIS.x, HIS.y, ZF))
def cup_at(t): a = nerves(t); return base0+Vector((n1(t*31, 1)*.0004*a, n1(t*29, 5)*.0004*a, abs(n1(t*37, 9))*.0005*a+hop(t, 0, .004)))
K.bake(cups['his'][0], 'location', cup_at, 0, END); K.bake(cups['his'][0], 'rotation_euler', lambda t: (.012*nerves(t)*n1(t*33, 2), .012*nerves(t)*n1(t*27, 6), .3+.05*sm((t-1)/8)+.04*sm((t-NO)/4)), 0, END)
for i, k in enumerate('abc'): p = cups[k][0].location.copy(); K.bake(cups[k][0], 'location', lambda t: p+Vector((0, 0, hop(t, i+1, .003))), 0, 1.6)

BM = TB.bean((0, 0, 0)); bs = Vector((1, 1, 1)); bc = Vector((0, 0, -.0006)); BM.name = 'bean_model'; off(BM); BM = BM.data
for key, (root, liq, top, Rt) in cups.items():
    for j in range(3):
        o = D.objects.new(f'bean_{key}_{j}', BM); link(o); o.parent = root; o.scale = bs; o.rotation_mode = 'QUATERNION'; a = j*2.09+ord(key[0]); rr = .0064+.0010*(j == 1); am = (lambda t: nerves(t)+knock(t)) if key == 'his' else (lambda t: .6*calm(t))
        for f in (range(0, NF) if key == 'his' else QUIET):
            t = (f-1)/30; k = am(t); w = (.35*sm(t/9)+.5*sm((t-NO)/4)) if key == 'his' else 0
            e = Matrix.Rotation(a*2+w+.25*k*n1(t*4, j), 3, 'Z') @ Matrix.Rotation(.12*j+.30*k*n1(t*19, j*3+1), 3, 'X') @ Matrix.Rotation(.30*k*n1(t*17, j*5+2), 3, 'Y')
            o.rotation_quaternion = e.to_quaternion(); o.location = Vector((rr*math.cos(a+w+.08*k*n1(t*3, j)), rr*math.sin(a+w+.08*k*n1(t*3, j+7)), top-.0008+(up(t) if key == 'his' else 0)+.0007*k*n1(t*23, j+4)))-e @ Vector((bc.x*bs.x, bc.y*bs.y, bc.z*bs.z))
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

feet = Vector((.726, .376, 0)); TF = Vector((1.254, -.183, 0)); YAW = math.radians(52); ch = D.objects['椅子_C_7']; piv = D.objects.new('chair_pivot', None); link(piv); mw = ch.matrix_world.copy(); ch.parent = piv; ch.matrix_parent_inverse = Matrix.Translation(-feet) @ mw @ ch.matrix_basis.inverted(); piv.rotation_mode = 'QUATERNION'
ax0 = Vector((.296, .955, 0)); GO = Vector((-.95, .02, 0)); side = Vector((-.669, .743, 0))
for f in range(0, 90):
    t = (f-1)/30; u = t-STAND; go = 1-math.exp(-6.5*u) if u > 0 else 0; up_ = .11*math.sin(math.pi*min(1, u/.36)) if u > 0 else 0
    if u <= 0: ti = .02*math.exp(-((u+.08)/.05)**2)
    elif u < .60: ti = .34*math.sin(math.pi*u/.60)**.7
    else: ti = .06*abs(math.sin((u-.60)*13))*math.exp(-6*(u-.60))
    q = Matrix.Rotation(YAW+.5*go, 3, 'Z') @ Matrix.Rotation(-ti, 3, ax0); piv.location = TF+GO*.26*go+side*.42*go*go+Vector((0, 0, up_)); piv.rotation_quaternion = q.to_quaternion(); piv.keyframe_insert('location', frame=f); piv.keyframe_insert('rotation_quaternion', frame=f)
for o in D.objects:
    if o.name in ('筹码.012', '筹码.026', '筹码.025', '筹码.030', '筹码.037', '筹码.036', '筹码.073', '筹码.075', '牌.013', '牌.012', '牌.019'):
        p = o.matrix_world.translation.copy() if not o.parent else o.location.copy(); q = o.rotation_euler.copy(); s = R.random()*6; dx, dy, dr = R.uniform(-.006, .006), R.uniform(-.006, .006), R.uniform(-.2, .2)
        K.bake(o, 'location', lambda t: p+Vector((dx, dy, 0))*sm((t-STAND)/.18)+Vector((0, 0, hop(t, s, .004))), STAND-.05, 1.6); K.bake(o, 'rotation_euler', lambda t: (q.x, q.y, q.z+dr*sm((t-STAND)/.2)), STAND-.05, 1.6)

def ball(name, seg=20, rings=11):
    v = [(0, 0, 1)]; f = []
    for j in range(1, rings): a = math.pi*j/rings; v += [(math.sin(a)*math.cos(2*math.pi*i/seg), math.sin(a)*math.sin(2*math.pi*i/seg), math.cos(a)) for i in range(seg)]
    v.append((0, 0, -1)); n = len(v)-1
    for i in range(seg):
        k = (i+1) % seg; f += [(0, 1+i, 1+k), (n, n-seg+k, n-seg+i)]
        for j in range(rings-2): a = 1+j*seg; f.append((a+i, a+seg+i, a+seg+k, a+k))
    m = D.meshes.new(name); m.from_pydata(v, [], f); m.polygons.foreach_set('use_smooth', [True]*len(f)); return m
bead = ball('drop'); bead.materials.append(water); lm = ball('liquor_bead'); lm.materials.append(LIQ)
def put(name, mesh, loc, sc): o = D.objects.new(name, mesh); link(o); o.location = loc; o.scale = sc; return o
def vanish(o, t): o.hide_render = True; o.keyframe_insert('hide_render', frame=int(K.fr(t)))

HITP = Vector((1.752, .163, ZC)); g_ = 9.81; ZT = HITP.z+.30; tf = math.sqrt(2*(ZT-HITP.z)/g_); r_ = .0040
d = put('sweat_drop', bead, (HITP.x, HITP.y, ZT), (r_, r_, r_)); K.show_from(d, DROP-tf); K.bake(d, 'location', lambda t: Vector((HITP.x, HITP.y, max(HITP.z+.002, ZT-g_/2*max(0, t-DROP+tf)**2))), DROP-tf, DROP+.03); vanish(d, DROP+.034)
K.bake(d, 'scale', lambda t: (r_*(1-.10*math.sin((t-DROP)*70)), r_*(1-.10*math.sin((t-DROP)*70)), r_*(1.12+.2*math.sin((t-DROP)*70))), DROP-tf, DROP+.03)

def lens_mesh(name, seed, seg=72, rings=14, wob=.20):
    v = [(0, 0, 1)]; f = []
    for j in range(1, rings+1):
        u = j/rings
        for k in range(seg): a = 2*math.pi*k/seg; w = 1+wob*u*u*(noise.noise((math.cos(a)*1.1, math.sin(a)*1.1, seed))+.45*noise.noise((math.cos(a)*2.7, math.sin(a)*2.7, seed+5))); v.append((u*w*math.cos(a), u*w*math.sin(a), (1-u**2.6)**.75))
    for k in range(seg):
        f.append((0, 1+k, 1+(k+1) % seg))
        for j in range(rings-1): a = 1+j*seg; f.append((a+k, a+seg+k, a+seg+(k+1) % seg, a+(k+1) % seg))
    m = D.meshes.new(name); m.from_pydata(v, [], f); m.polygons.foreach_set('use_smooth', [True]*len(f)); m.materials.append(water); return m
bd = put('sweat_bead', lens_mesh('sweat_lens', 3.3), HITP, (.005, .005, .0016)); K.show_from(bd, DROP+.01)
def splat(t):
    u = t-DROP; n = nerves(t) if t > NO else 0
    if u < .06: r = .0035+.0080*sm(u/.06)**.6; h = .0034-.0023*(u/.06)
    else: k = math.exp(-9*(u-.06)); r = .0094+.0021*k*math.cos((u-.06)*34); h = .0021-.0010*k*math.cos((u-.06)*34)
    return (r*(1+.03*n*n1(t*25, 3)), r*.93*(1+.03*n*n1(t*25, 7)), h*(1+.14*n*n1(t*31, 1)))
K.bake(bd, 'scale', splat, DROP, END)
for i in range(16):
    a = i*.393+R.uniform(-.2, .2); v = R.uniform(.10, .30); vz = R.uniform(.40, .95); r = R.uniform(.0005, .0014); fl = 2*vz/g_; q = put(f'splash_{i}', bead, HITP, (r, r, r)); K.show_from(q, DROP+.01)
    K.bake(q, 'location', lambda t: HITP+Vector((math.cos(a)*v*min(fl, max(0, t-DROP)), math.sin(a)*v*min(fl, max(0, t-DROP)), max(0, vz*(t-DROP)-g_/2*(t-DROP)**2) if 0 < t-DROP < fl else 0)), DROP, DROP+.3); K.key(q, 'scale', DROP+fl, (r, r, r)); K.key(q, 'scale', DROP+fl+.05, (r*1.7, r*1.7, r*.55))

RIM = HG; view = math.atan2(-math.sin(math.radians(42)), -math.cos(math.radians(42))); ZL = .0012
def rivulet(j, da, t0, wd, dur, seed):
    """render script"""
    a0 = view+da; NU, NV, NK = 44, 14, 26; F = [(i*(NV+1)+k, (i+1)*(NV+1)+k, (i+1)*(NV+1)+k+1, i*(NV+1)+k+1) for i in range(NU) for k in range(NV)]
    def shape(p):
        zf = RIM-(RIM-ZL)*p; L = max(.0015, RIM-zf); V = []; hd = min(.0065, L*.8)
        for i in range(NU+1):
            u = i/NU; z = RIM+.0003-(L+.0003)*u; dn = z-zf; bulge = math.exp(-((dn-hd*.42)/(hd*.42))**2); wob = noise.noise((z*170, seed, 0)); mid = a0+(.0024*noise.noise((z*75, seed+4, 0))+.0008*wob)/ro(z)
            w = wd*(.62+.30*wob+.75*bulge+.9*math.exp(-(RIM-z)/.0035)); w *= max(.03, min(1, dn/(hd*.30)+.02))**.5; th = .00030+.00012*noise.noise((z*260, seed+9, 0))+(.00125*bulge*min(1, L/.012))
            for k in range(NV+1):
                c = -1+2*k/NV; a = mid+c*w/ro(z); r = ro(max(z, 0))-.00006+th*(1-c*c)**.62; r -= .0014*max(0, (z-(RIM-.0010))/.0013)**2; V.append((r*math.cos(a), r*math.sin(a), z))
        return V
    me = D.meshes.new(f'spill_{j}'); me.from_pydata(shape(0), [], F); me.polygons.foreach_set('use_smooth', [True]*len(F)); me.materials.append(SPILT); o = put(f'spill_run_{j}', me, (0, 0, 0), (1, 1, 1)); o.parent = cups['his'][0]; K.show_from(o, t0)
    for k in range(NK+1): kb = o.shape_key_add(name=f'p{k:02d}', from_mix=False); kb.points.foreach_set('co', np.array(shape(k/NK), np.float32).reshape(-1)); kb.interpolation = 'KEY_LINEAR'
    sk = me.shape_keys; sk.use_relative = False; f0 = sk.key_blocks[0].frame; f1 = sk.key_blocks[-1].frame
    for f in range(int(t0*30), NF):
        x = min(1, max(0, ((f-1)/30-t0)/dur)); p = .30*sm(x/.30)+.12*max(0, min(1, (x-.30)/.35))+.58*max(0, (x-.55)/.45)**1.8; sk.eval_time = f0+(f1-f0)*min(1, p); sk.keyframe_insert('eval_time', frame=f)
for j, q_ in enumerate(((.42, 12.18, .0036, .75), (-.55, 12.55, .0030, 1.0), (1.30, 13.0, .0028, .9), (-.06, 13.25, .0042, .8), (-1.35, 12.9, .0030, .8), (.80, 13.9, .0032, 1.3), (-.95, 14.5, .0030, 2.4), (.16, 14.95, .0030, 2.2))): rivulet(j, *q_, j*7.3)

bead2 = lens_mesh('spat', 8.1, 28, 7); bead2.materials.clear(); bead2.materials.append(SPILT); lm.materials.clear(); lm.materials.append(clearshadow(LIQ.copy(), .85))
for i in range(30):
    t0 = 12.03+(.05*i if i < 9 else .45+(i-9)*.155)+R.uniform(0, .05); a = view+R.uniform(-1.5, 1.9); v = R.uniform(.10, .42); vz = R.uniform(.45, 1.05); r = R.choice((.0009, .0013, .0018, .0025)); p0 = Vector((HIS.x+.013*math.cos(a), HIS.y+.013*math.sin(a), ZF+.062)); e = Vector((math.cos(a), math.sin(a), 0))
    fl = (vz+math.sqrt(vz*vz+2*g_*(p0.z-ZF-.001)))/g_; q = put(f'fling_{i}', lm, p0, (r*.85, r*.85, r*1.25)); K.show_from(q, t0); K.bake(q, 'location', lambda t: p0+e*v*max(0, t-t0)+Vector((0, 0, vz*max(0, t-t0)-g_/2*max(0, t-t0)**2)), t0, t0+fl); vanish(q, t0+fl+.02)
    hit = p0+e*v*fl; c = Matrix.Rotation(-1.02, 3, 'Z') @ Vector((hit.x-1.7475, hit.y-.172, 0))
    if abs(c.x) < .029 and abs(c.y) < .041 and t0+fl < 16: b = put(f'spat_{i}', bead2, (hit.x, hit.y, ZC), (r*1.9, r*1.8, r*.65)); K.show_from(b, t0+fl)
K.bake(cups['his'][1], 'location', lambda t: Vector((0, 0, up(t))), NO-.1, END); K.bake(cups['his'][1], 'scale', lambda t: (1+up(t)*4.6, 1+up(t)*4.6, 1), NO-.1, END)
for f in range(int(K.fr(NO))-3, NF): LEVEL['his'].default_value = cups['his'][2]+up((f-1)/30); LEVEL['his'].keyframe_insert('default_value', frame=f)

cm = CARD.data.materials[0].copy(); cm.name = 'card_soaked'; CARD.data.materials[0] = cm; nt = cm.node_tree; pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); ge = nt.nodes.new('ShaderNodeNewGeometry')
ds = nt.nodes.new('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; ds.inputs[1].default_value = (HIS.x+.004, HIS.y-.004, ZC); nt.links.new(ge.outputs['Position'], ds.inputs[0]); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 85; nz.inputs['Detail'].default_value = 4; nt.links.new(ge.outputs['Position'], nz.inputs['Vector'])
ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .030; nt.links.new(nz.outputs[0], ad.inputs[0]); nt.links.new(ds.outputs['Value'], ad.inputs[2]); mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(ad.outputs[0], mr.inputs[0]); mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0
for f in [0]+list(range(int(12.7*30), NF, 2)):
    t = (f-1)/30; r = .030+.070*(1-math.exp(-.75*max(0, t-12.7))) if f else .01
    for i, k in ((1, -.0022), (2, 0)): mr.inputs[i].default_value = r+k; mr.inputs[i].keyframe_insert('default_value', frame=f)
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; I_ = [i for i in mx.inputs if i.type == 'RGBA']; bc_ = pr.inputs['Base Color']
if bc_.is_linked: nt.links.new(bc_.links[0].from_socket, I_[0])
else: I_[0].default_value = bc_.default_value
I_[1].default_value = (.40, .35, .26, 1); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new([o for o in mx.outputs if o.type == 'RGBA'][0], bc_)
r0 = pr.inputs['Roughness']; rm = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(mr.outputs[0], rm.inputs[0]); rm.inputs[3].default_value = .5 if r0.is_linked else r0.default_value; rm.inputs[4].default_value = .16; nt.links.new(rm.outputs[0], r0)

K.mood(T, level=.05, paul=.35, centre=.25)
lampdir = lambda t: 1+.02*n1(t*3, 1)-.10*sm((t-ASK)/.4)*(1-sm((t-NO)/.15))+(.10*math.exp(-5*(t-NO))*math.cos((t-NO)*30) if t > NO else 0)
k1 = K.light('AREA', (2.80, 1.20, 1.18), 5.5, (1, .80, .55), .26, (1.85, .35, .74), 'back_lamp'); k1.data.shape = 'RECTANGLE'; k1.data.size_y = .62
k2 = K.light('SPOT', (2.35, .85, 1.95), 34, (1, .82, .60), .018, (1.85, .35, .72), 'pendant', 52)
for l, e in ((k1, 3.2), (k2, 12)): K.bake(l.data, 'energy', lambda t: e*lampdir(t), 0, END)
k5 = K.light('AREA', (3.05, 1.45, 1.00), 1.7, (1, .72, .44), 1.5, (1.85, .30, .78), 'back_glow'); k5.data.shape = 'RECTANGLE'; k5.data.size_y = .62
k3 = K.light('AREA', (1.15, .75, 1.5), .5, (.62, .78, 1), .5, (1.7, .2, .74), 'cool_side')

src = Vector((1.36, .42, 1.18)); hub = D.objects.new('watch_glint', None); link(hub); hub.rotation_mode = 'QUATERNION'; hub.location = src; GLN = []
def watchface(l):
    """render script"""
    l.use_nodes = True; nt = l.node_tree; em = next(n for n in nt.nodes if n.type == 'EMISSION')
    def M(op, a, b=0., c=0.):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for q, v in zip(n.inputs, (a, b, c)):
            if hasattr(v, 'is_output'): nt.links.new(v, q)
            else: q.default_value = v
        return n.outputs[0]
    def S(x, a, b, c=0., d=1.):
        n = nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, n.inputs[0])
        for q, v in zip(n.inputs[1:5], (a, b, c, d)): q.default_value = v
        return n.outputs[0]
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Normal'], sx.inputs[0]); z = M('ABSOLUTE', sx.outputs[2]); u = M('DIVIDE', sx.outputs[0], z); v = M('DIVIDE', M('DIVIDE', sx.outputs[1], z), .72)
    r = M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v))); an = M('ARCTAN2', v, u)
    disc = S(r, .040, .046, 1, 0); rim = M('MULTIPLY', S(r, .033, .037), 1.1); tick = M('MULTIPLY', M('MULTIPLY', S(M('COSINE', M('MULTIPLY', an, 12)), .72, .88), S(r, .024, .0255)), S(r, .0305, .032, 1, 0)); dark = tick
    for a, L, w in ((.95, .021, .0013), (2.75, .014, .0019)):
        c, q = math.cos(a), math.sin(a); al = M('ADD', M('MULTIPLY', u, c), M('MULTIPLY', v, q)); ac = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', v, c), M('MULTIPLY', u, q))); dark = M('MAXIMUM', dark, M('MULTIPLY', M('MULTIPLY', S(ac, w, w+.0012, 1, 0), S(al, -.004, -.002)), S(al, L, L+.002, 1, 0)))
    face = M('MULTIPLY', disc, M('MULTIPLY', M('ADD', .62, rim), M('SUBTRACT', 1., M('MULTIPLY', dark, .85))))
    au = M('ABSOLUTE', u); vv = M('SUBTRACT', v, M('MULTIPLY', M('MULTIPLY', u, u), 2.2)); lk = M('MULTIPLY', S(M('PINGPONG', au, .0065), .0011, .0024), S(M('PINGPONG', M('ADD', vv, .0045), .0045), .0006, .0016)); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 55; nt.links.new(tc.outputs['Normal'], nz.inputs['Vector'])
    band = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', lk, S(M('ABSOLUTE', vv), .021, .023, 1, 0)), M('MULTIPLY', S(au, .049, .052), S(au, .07, .135, 1, 0))), S(nz.outputs[0], .40, .62, .08, 1.0))
    nt.links.new(M('ADD', face, band), em.inputs['Strength'])
for ang, of, e_ in ((16., (0, 0), 90), (1.1, (-.105, .062), 60), (.8, (.09, -.085), 50)):
    l = K.light('SPOT', (0, 0, 0), e_, (1, .50, .07), .0012, None, 'glint', ang); l.data.spot_blend = .15; l.parent = hub; l.rotation_euler = (of[1], of[0], 0); l.scale = (1, .55 if ang < 5 else 1, 1); GLN.append(l)
watchface(GLN[0].data)
SP = (1.93, .33, .718); SA = (3.58, 3.28, 1.72)
SB = (3.58, 3.25, 1.64); A_, B_, C_ = [(*FAR[k], .76) for k in 'abc']; SH = (2.21, .668, .75)
KEYS = [(0, (1.70, .20, .74)), (.32, (1.72, .19, .73)), (.50, (1.66, .18, .76)), (.72, (1.80, .24, .72)), (.95, C_), (1.15, (2.02, .45, .72)), (1.35, B_), (1.55, SH), (1.72, SH), (2.12, (3.56, 2.7, 1.45)), (2.35, SA), (2.6, SB), (2.85, SA), (3.02, SA), (3.42, SH), (3.7, A_), (4.0, (1.98, .45, .72)), (4.3, C_), (4.6, (1.80, .28, .72)), (5.0, (1.70, .20, .76)), (5.25, (2.1, .42, .73)), (5.8, B_), (6.1, (1.92, .52, .72)),
        (6.5, (1.75, .18, .72)), (6.9, (1.95, .28, .74)), (7.2, A_), (7.7, (2.1, .40, .72)), (8.0, (1.68, .20, .75)), (8.35, C_), (8.8, B_), (9.12, (1.80, .38, .72)), (9.42, SP), (NO, SP), (12.14, B_), (12.4, (1.72, .19, .74)), (12.7, A_), (13.0, C_), (13.35, (1.66, .18, .77)), (13.7, (1.90, .33, .72)), (14.1, (1.76, .17, .72)), (14.45, (1.90, .33, .73)), (14.8, (1.72, .19, .75)), (15.1, (1.93, .36, .73)), (15.5, (1.88, .30, .72)), (16.1, (1.90, .32, .72))]
for f in range(0, NF):
    t = (f-1)/30; i = max([j for j in range(len(KEYS)) if KEYS[j][0] <= t] or [0]); a = KEYS[i]; b = KEYS[min(i+1, len(KEYS)-1)]; u = sm((t-a[0])/max(.01, b[0]-a[0])); live = (1 if t < ASK else math.exp(-20*(t-ASK))) if t < NO else 1.4
    q = Vector(a[1]).lerp(Vector(b[1]), u); far = (q-src).length; q += Vector((n1(t*7, 3), n1(t*7, 1), n1(t*7, 7)*.6))*.03*far*live
    hub.rotation_quaternion = (q-src).to_track_quat('-Z', 'Y'); hub.keyframe_insert('rotation_quaternion', frame=f)
    for l, e_ in zip(GLN, (90, 60, 50)): l.data.energy = e_*(12*(1-.55*sm((t-12.6)/2.4)) if far < 1.6 else 9); l.data.keyframe_insert('energy', frame=f)

for l in (k2, GLN[0], GLN[1]): l.data.cycles.is_caustics_light = True
for r, liq, _, _ in cups.values():
    for o in r.children_recursive:
        if o.name.startswith(('CUP_glass', 'liquor')): o.cycles.is_caustics_caster = True
for o in D.objects:
    if o.name.startswith(('牌桌_C_绒布', '牌.', '筹码', '近牌')): o.cycles.is_caustics_receiver = True

HD = math.radians(42); PV = Vector((HIS.x, HIS.y, ZF+.034))
def ray(c, hdg, pitch, d=2.): h, p = math.radians(hdg), math.radians(pitch); return tuple(Vector(c)+d*Vector((math.cos(h)*math.cos(p), math.sin(h)*math.cos(p), math.sin(p))))
def on(d, e): e = math.radians(e); return PV-d*Vector((math.cos(HD)*math.cos(e), math.sin(HD)*math.cos(e), -math.sin(e)))

PUSH = [(0, 1.14, 5.5, 3.2, .6, 75), (.45, 1.13, 7.5, 3.2, .5, 75), (1.3, 1.10, 12, 3.2, .5, 75), (1.85, 1.09, 12.3, 3.2, .6, 75), (2.55, 1.075, 12.5, -9.5, 18.3, 75), (3.05, 1.065, 12.5, -9.5, 18.1, 75), (3.85, 1.04, 12.5, 2.8, .8, 75), (4.4, 1.03, 12.5, 3.0, .6, 75), (6.5, .97, 12.5, 3.0, .6, 76), (9.4, .89, 12.5, 3.0, .6, 77), (11.0, .83, 12.5, 3.0, .6, 79), (12.0, .765, 12, 3.1, .65, 81), (13.3, .645, 11, 3.3, .7, 85), (14.6, .53, 9.4, 3.4, .85, 91), (16.0, .455, 8, 3.4, .75, 96)]
KC = [(t, tuple(on(d, e)), ray(on(d, e), 42-r, -e+u), l) for t, d, e, r, u, l in PUSH]
SAINT = Vector((3.58, 3.28, 1.72))
campos = lambda t: Vector(K.spline([(k[0], Vector(k[1])) for k in KC], t))
def fdist(t):
    c = campos(t); a, b, h = (c-PV).length, (c-SAINT).length, (c-HITP).length; w = sm((t-1.95)/.55)*(1-sm((t-3.1)/.6)); g = sm((t-11.0)/.2)*(1-sm((t-11.75)/.3)); return 1/((1-w-g)/a+w/b+g/h)
cam = K.camera(T, KC, hand=.16, seed=5, shake=[(STAND+.02, .13), (NO, .05)], focus=[(i*.1, fdist(i*.1)) for i in range(162)])
dof = cam.data.dof; dof.aperture_ratio = 1.33
for f, n_ in ((0, 11), (60, 9), (84, 4.5), (95, 4.5), (115, 11), (340, 12), (400, 13), (482, 13)): dof.aperture_fstop = n_; dof.keyframe_insert('aperture_fstop', frame=f)

def linked(l, obs):
    c = D.collections.new('only_'+l.name)
    for o in obs: c.objects.link(o)
    l.light_linking.receiver_collection = c
for key, (root, liq, top, Rt) in cups.items():
    p = Vector((root.location.x, root.location.y, ZF+top)) if key != 'his' else Vector((HIS.x, HIS.y, ZF+top)); obs = [liq, D.objects['CUP_glass_'+key]]
    for n_, (dh, de, w, h, e_) in enumerate(((0, 0, .013, .34, .50),)+(((11, 6, .012, .16, .10), (-12, 10, .012, .16, .10), (3, 24, .03, .06, .10)) if key == 'his' else ())):
        l = K.light('AREA', p, e_, (1, .86, .64), w, None, f'strip_{key}_{n_}'); l.data.shape = 'RECTANGLE'; l.data.size_y = h; l.rotation_mode = 'QUATERNION'; linked(l, obs)
        for f in range(0, NF, 4):
            t = (f-1)/30; v = p-campos(max(0, t)); v.z = -v.z; az = math.atan2(v.y, v.x)+math.radians(dh); el = math.asin(v.normalized().z)+math.radians(de); l.location = p+.8*Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))); l.rotation_quaternion = (p-l.location).to_track_quat('-Z', 'Y'); l.keyframe_insert('location', frame=f); l.keyframe_insert('rotation_quaternion', frame=f)
        if key != 'his': K.bake(l.data, 'energy', lambda t: e_*(1+3.*sm((t-12.2)/3.4)), 12, END)

s = K.sound; H = cups['his'][0]
s(.05, '一圈人压低的嗡嗡声', None, .4); s(.05, '灯管电流声', D.objects['灯架_2'], .35); s(.05, '锅炉在墙后低响', None, .25); s(.38, '鞋跟蹬地', piv, .6); s(.40, '折椅铁脚在水磨石上猛地刮过去，刺耳', piv, 1.); s(.42, '膝盖顶到桌底，闷响', H, .8); s(.44, '四只小玻璃杯一起跳，叮叮', H, .7); s(.46, '筹码堆哗地错了一下', D.objects.get('筹码.026'), .5); s(.72, '折椅只剩后腿撑着，铁管吱呀', piv, .5); s(1.00, '折椅前脚落地，哐', piv, .9); s(1.24, '折椅再磕一下', piv, .45); s(1.4, '铰链余颤', piv, .25)
for t in (.62, 1.62, 2.75, 3.35, 4.2, 5.25, 6.1, 7.2, 8.35): s(t, '西装袖子甩动，衣料摩擦', hub, .3)
s(2.1, '金表表带轻响', hub, .25); s(5.0, '金表表带轻响', hub, .22); s(1.6, '酒在杯里晃，三只渐渐平下去', cups['c'][0], .3); s(3.4, '桌底皮鞋跟快速点地，压着，不停', H, .45, note='到 9.45 突然停'); s(3.6, '近处这只小玻璃杯在绒布上细细地打颤，越近越清楚', H, .6, note='到 9.45 突然停'); s(5.0, '咖啡豆碰杯壁，极轻', H, .2)
s(ASK, '杯颤、鞋跟、衣袖、人声一起断掉', H, .0, note='静，只剩灯管和锅炉'); s(10.0, '雪茄烟丝燃着的细响', D.objects.get('火.001'), .15); s(10.6, '有人咽了口唾沫', hub, .2); s(DROP, '一滴汗落在纸牌上，嗒', bd, .6); s(11.6, '挂钟走一格', D.objects['CLOCK_second'], .3)
s(NO, '巴掌按住桌沿，闷响', H, .7); s(NO+.03, '玻璃杯又响起来，比刚才急', H, .9, note='到镜头结束'); s(NO+.05, '鞋跟点地更快', H, .5); s(12.25, '酒漫过杯沿，第一道顺着杯壁淌', H, .4); s(12.8, '又一道淌下去', H, .35); s(12.7, '酒渗进绒布，极轻的滋声', H, .25); s(12.1, '酒珠跳出杯口，噼啪落在绒布和纸牌上', CARD, .35); s(13.6, '几滴酒落在纸牌上，嗒嗒', CARD, .3); s(13.9, '又漫出一股', H, .4); s(13.0, '屋里又嗡嗡议论起来，由远而近', None, .4)
look.wear(.6, skip=('杯', '酒', '绒毛')); bpy.context.view_layer.update()
look.lowkey(key=['back_lamp', 'back_glow', 'pendant', 'glint', 'cool_side', 'strip'], fill=.08)
K.finish()
