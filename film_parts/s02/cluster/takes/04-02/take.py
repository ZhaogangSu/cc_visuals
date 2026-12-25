"""render script"""
import bpy, bmesh, os, sys, math, random
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'lib'))
import s04_common as K, s04_table as TB, s04_cup as CUP, look
from mathutils import Vector, Matrix, noise
T = '04-02'; D = bpy.data; S = bpy.context.scene; F = K.FRAMES[T]; TING = 2.2
K.begin(T, smoke=.022)
R = random.Random(402); C = Vector((.2304, 3.2595, .7194)); PAUL = Vector((.22, 4.3, 0)); TAU = 2*math.pi
HITS = [(.12, .8), (.62, 1.), (1.02, .55), (1.48, .9), (1.86, .5)]
def hitsum(t, k): return sum(a*math.exp(-k*(t-h)) for h, a in HITS if t >= h)
def ramp(t, *k):
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b: return K.lerp(x, y, K.smooth((t-a)/(b-a)))
    return k[-1][1]
def link(o): S.collection.objects.link(o); return o
def linear(idb):
    for c in K.curves(idb):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
def tree(name):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']
def mesh(name, v, f, mat=None, smooth=True):
    me = D.meshes.new(name); me.from_pydata(v, [], f)
    for p in me.polygons: p.use_smooth = smooth
    if mat: me.materials.append(mat)
    return me
N = J = None
def ma(op, a, b=None):
    q = N('ShaderNodeMath'); q.operation = op
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, bpy.types.NodeSocket): J(x, q.inputs[i])
        else: q.inputs[i].default_value = x
    return q.outputs[0]
def rng(x, a, b, c=0., d=1.):
    q = N('ShaderNodeMapRange'); J(x, q.inputs[0])
    for i, v in enumerate((a, b, c, d)): q.inputs[i+1].default_value = v
    return q.outputs[0]
def gauss(x, c, w): d = ma('DIVIDE', ma('SUBTRACT', x, c), w); return ma('EXPONENT', ma('MULTIPLY', ma('MULTIPLY', d, d), -1.))
def nz(vec, scale, detail=4, dist=0., stretch=None):
    if stretch: mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; J(vec, mp.inputs[0]); vec = mp.outputs[0]
    q = N('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = detail; q.inputs['Distortion'].default_value = dist; J(vec, q.inputs['Vector']); return q
def mix(f, a, b):
    q = N('ShaderNodeMix'); q.data_type = 'RGBA'
    for i, x in ((0, f), (6, a), (7, b)):
        if isinstance(x, bpy.types.NodeSocket): J(x, q.inputs[i])
        else: q.inputs[i].default_value = (*x, 1) if hasattr(x, '__len__') else x
    return q.outputs[2]

def calm(t): return 1. if t < TING else math.exp(-4.2*(t-TING))
def house(t): return 1+.25*noise.noise(Vector((t*13, 3, 1)))*calm(t)
sp, sc = K.mood(T, level=.010, paul=.0, centre=.0, wobble=house); sp.hide_render = sc.hide_render = True
def lamp(kind, loc, aim, e, size, col, *k, angle=60, name='key'):
    o = K.light(kind, loc, e, col, size, aim, name, angle)
    if k:
        for f in range(1, F+2, 3): o.data.energy = e*ramp((f-1)/30, *k); o.data.keyframe_insert('energy', frame=f)
    return o
SHADE = Vector((.20, 3.80, 1.56)); swing = D.objects.new('pendant', None); link(swing); swing.location = SHADE+Vector((0, 0, .9))
v = []; NA = 64
for i in range(13): a = i/12; r = K.lerp(.024, .088, a**.75); v += [(r*math.cos(TAU*j/NA), r*math.sin(TAU*j/NA), -.9+.075*(1-a)) for j in range(NA)]
shade = link(D.objects.new('pendant_shade', mesh('pendant_shade', v, [(i*NA+j, i*NA+(j+1) % NA, (i+1)*NA+(j+1) % NA, (i+1)*NA+j) for i in range(12) for j in range(NA)]))); shade.parent = swing
m, nt, b = tree('shade_inside'); N = nt.nodes.new; J = nt.links.new; tc = N('ShaderNodeTexCoord'); xy = N('ShaderNodeSeparateXYZ'); J(tc.outputs['Object'], xy.inputs[0]); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (1, .74, .42, 1); J(rng(xy.outputs[2], -.9, -.825, 4., 17.), b.inputs['Emission Strength']); shade.data.materials.append(m)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=.024); me = D.meshes.new('bulb'); bm.to_mesh(me); bm.free(); me.materials.append(K.mat('bulb', (0, 0, 0), 1, emit=95, emit_color=(1, .70, .38))); bulb = link(D.objects.new('bulb', me)); bulb.parent = swing; bulb.location.z = -.868
for o in (shade, bulb): o.visible_diffuse = o.visible_shadow = o.visible_volume_scatter = o.visible_camera = False
key = lamp('SPOT', SHADE+Vector((0, 0, .03)), None, 26, .030, (1, .74, .46), angle=33, name='key_pendant'); key.data.spot_blend = .9; key.parent = swing; key.location = (0, 0, -.87); key.rotation_euler = (C+Vector((0, .05, 0))-SHADE).to_track_quat('-Z', 'Y').to_euler(); key.visible_glossy = True
for f in range(1, int(K.fr(4.6))):
    t = (f-1)/30; w = (.75+.25*min(1, hitsum(t, 2.)))*calm(t); swing.rotation_euler = (.030*w*math.cos(t*5.6), .062*w*math.sin(t*5.6), 0); swing.keyframe_insert('rotation_euler', frame=f)
lamp('SPOT', (.55, -.55, 2.35), (-.02, 1.5, .55), 95, .05, (.80, .90, 1), (5.4, 0), (7.2, 1), (11.4, 1), (12.4, 0), angle=70, name='key_back')
lamp('SPOT', (.02, 5.25, 2.15), (.22, 4.40, .75), 7, .05, (.80, .90, 1), (2.6, 0), (3.8, 1), (7, 1), (8.2, 0), (15.8, 0), (16.6, 1), (19.5, 1), (20.6, 0), angle=50, name='key_chair')
ML = (10.2, 0), (11.8, 1), (16.4, 1), (17.2, 0)
lamp('AREA', (2.77, 4.56, 1.02), (2.336, 4.338, .752), 2.1, .10, (1, .68, .36), *ML, name='key_mel')
for q, x, e in ((0, (2.225, 4.622, .845), .16), (1, (2.590, 4.457, .80), .22)):
    o = lamp('AREA', x, (2.336, 4.338, .755), e, .05, (1, .66, .34), *ML, name=f'key_glass_{q}'); o.data.shape = 'RECTANGLE'; o.data.size_y = .20; o.visible_camera = o.visible_volume_scatter = o.visible_diffuse = False
lamp('SPOT', (1.78, 4.80, 1.02), (2.40, 4.74, .77), 9, .03, (.86, .92, 1), *ML, angle=30, name='key_wool')
lamp('AREA', (.62, 3.02, 1.02), (.23, 3.26, .75), .18, .12, (.93, .95, 1), name='key_cup_fill')
lamp('AREA', (.12, 2.55, 1.30), (.23, 3.27, .75), 1.5, .16, (.86, .93, 1), (15.5, 0), (18., 1), name='key_cup_end')

STOP = 1+TING*30
FROZEN = f'(min(frame,{STOP:.0f})+7*(1-exp(-max(frame-{STOP:.0f},0)/9))+max(frame-{STOP:.0f},0)*.045)'
for idb in [D.objects[n].data.shape_keys for n in D.objects.keys() if n.startswith('细节_烟') and D.objects[n].data and getattr(D.objects[n].data, 'shape_keys', None)]+[m.node_tree for m in D.materials if m.name.startswith('烟带')]:
    for d in (idb.animation_data.drivers if idb.animation_data else []): d.driver.expression = d.driver.expression.replace('frame', FROZEN) if 'min(' not in d.driver.expression else d.driver.expression
nt = D.materials['smoke'].node_tree; s = next(n for n in nt.nodes if n.type == 'MAPPING').inputs['Location']; nt.animation_data_clear()
for f in range(1, F+2, 3):
    t = (f-1)/30; q = min(t, TING)*.16+(1-math.exp(-4*max(0, t-TING)))*.04+max(0, t-TING)*.006; s.default_value = (q, q*.6, -q*.8); s.keyframe_insert('default_value', frame=f)

CUP.hide_old()
def rip(t):
    a = (.40+.60*min(1.3, hitsum(t, 3.2)))*(1 if t < TING else math.exp(-1.5*(t-TING))); t2 = max(0, t-TING)
    return .000085*a*(t < 8.8), .00005*a*a*(t < 8.8), .00002*math.exp(-3.2*t2)*(t > TING), 34*t if t < TING else 34*TING+34*t2-1.9*min(t2, 7)**2
P2 = CUP.build(tuple(C), 0., 1., rip, frames=270); P2.drunk(13.); P2.jump(lambda t: hitsum(t, 11)*calm(t)*.0005*abs(math.sin(t*70)), 85)
body, spoon, LEVEL, CZ, rest, lay, yaw = P2.cup, P2.spoon, CUP.LEVEL, C+CUP.FOOT, C+P2.rest, P2.lay, P2.yaw

def spoon_pose(t):
    """render script"""
    if t < TING: u = K.smooth((t-1.15)/(TING-1.15)); w = 1-u; return rest+Vector((.115*w+.010*math.sin(math.pi*u), -.055*w, .098*w**1.15)), math.radians(24+14*w), yaw+math.radians(-34)*w, .5*w
    q = t-TING; a = math.radians(24); hold = .14; dq = max(0, q-hold); ang = a-14.3*dq*dq
    if ang <= lay: tt = dq-math.sqrt((a-lay)/14.3); ang = lay+math.radians(2.4)*abs(math.sin(tt*34))*math.exp(-15*tt)
    return rest+Vector((0, 0, .0008*abs(math.sin(q*48))*math.exp(-16*q))), ang, yaw+math.radians(1.2)*math.sin(q*30)*math.exp(-12*q), 0
for f in range(1, int(K.fr(4))):
    p, a, y, ro = spoon_pose((f-1)/30); spoon.matrix_basis = Matrix.Translation(p-C) @ Matrix.Rotation(y, 4, 'Z') @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(ro, 4, 'X'); spoon.keyframe_insert('location', frame=f); spoon.keyframe_insert('rotation_euler', frame=f)
CLICK = TING+.14+math.sqrt((math.radians(24)-lay)/14.3)

def aim(p): d = PAUL-p; return math.atan2(d.x, -d.y)
def dup(src, loc):
    def cp(o, p):
        n = o.copy(); S.collection.objects.link(n); n.parent = p
        if p: n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        for c in o.children: cp(c, n)
        return n
    r = cp(src, None); r.location = loc; r.animation_data_clear(); return r
D.objects['椅子_Paul_2'].location = (-.68, 2.52, 0)
row = [dup(D.objects[('椅子_C_5', '椅子_C_6', '椅子_C_8', '椅子_D_10')[i % 4]], (x, y, 0)) for i, (x, y) in enumerate([(-.34, 1.46), (.20, 1.36), (-.86, 1.40), (-.10, .62), (.50, .50)])]
for o in row+[D.objects[n] for n in ('椅子_C_5', '椅子_C_6', '椅子_C_7', '椅子_C_8', '椅子_D_9', '椅子_D_12', '椅子_散2', '椅子_Paul_2')]: o.rotation_mode = 'XYZ'; o.rotation_euler.z = aim(o.location)+R.uniform(-.08, .08)
def hitch(o, t0, turn, dist, name):
    """render script"""
    p1 = o.location.copy(); y1 = o.rotation_euler.z; d = PAUL-p1; d.z = 0; d.normalize(); p0 = p1-d*dist; steps = ((t0+.62, .58), (t0+1.02, .42))
    for f in range(int(K.fr(t0))-1, int(K.fr(t0+1.7))+1):
        t = (f-1)/30; u = min(1, max(0, (t-t0)/.44)); u = 1-(1-u)**2.6 if u > 0 else 0; g_ = 0; tilt = 0
        for a, share in steps:
            w = min(1, max(0, (t-a)/.17)); g_ += share*(1-(1-w)**2); tilt += math.radians(2.3)*math.sin(math.pi*min(1, max(0, (t-a+.05)/.22)))
            if t > a+.17: tilt += math.radians(.5)*math.sin((t-a-.17)*55)*math.exp(-16*(t-a-.17))
        o.location = p0+(p1-p0)*g_+Vector((0, 0, .24*math.sin(abs(tilt)))); o.rotation_euler = (tilt, 0, y1+turn*(1-u)+math.radians(.6)*math.sin(t*47)*(0 < u < 1)); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    K.sound(t0, name+'：铁脚在水磨石上拧转，短促的刮擦', o, .7)
    for a, _ in steps: K.sound(a, name+'：往前挪一下，椅脚刮地、落稳', o, .6)
hitch(row[1], 7.55, .95, .15, '正对着他的折椅'); hitch(row[0], 7.95, 1.1, .14, '靠吧台的折椅'); hitch(row[2], 8.35, -1.0, .13, '最边上的折椅'); hitch(row[3], 8.15, -.8, .12, '后排的折椅')

fm = mesh('flake', [(-.5, -.3, 0), (.4, -.45, .12), (.5, .35, -.08), (-.3, .45, .1)], [(0, 1, 2), (0, 2, 3)], K.mat('ash_flake', (.30, .28, .26), .9), False)
for i in range(46):
    o = link(D.objects.new('ash', fm)); o.scale = [R.uniform(.0012, .0030)]*3; x, y = (R.uniform(-.1, .7), R.uniform(2.9, 4.2)) if i < 32 else (R.uniform(1.7, 2.7), R.uniform(3.9, 4.9)); v0 = R.uniform(.012, .035); z0 = R.uniform(.85, 1.35)
    for j in range(0, 46):
        t = j*.5; o.location = (x+.03*math.sin(t*.5+i), y+.025*math.cos(t*.4+i*2), max(.728, z0-v0*t)); o.rotation_euler = (math.sin(t*.7+i), math.cos(t*.6+i), t*.3+i); o.keyframe_insert('location', frame=K.fr(t)); o.keyframe_insert('rotation_euler', frame=K.fr(t))

for n in [o for o in D.objects if o.name.startswith(('空杯_0_', '空杯_1_', '空杯_2_', 'Mel的杯_倒满_', 'Mel的灰毛线背心', '背心扣'))]: n.hide_render = n.hide_viewport = True
FZ = TB.FELT; TB.felt_top('Paul'); TB.felt_top('Mel'); G0 = Vector((2.352, 4.357, FZ))
TB.felt_fur((.27, 3.28), .20, 110000, clear=[(C.x, C.y, .033), (.509, 3.218, .017)]); TB.felt_fur((.47, 3.50), .13, 45000, seed=9, clear=[(.4915, 3.5395, .066)])
TB.felt_fur((2.31, 4.31), .20, 120000, seed=6, clear=[(G0.x, G0.y, .0222)])
TB.crumbs((.36, 3.42), .17, 120, 12); TB.crumbs((2.33, 4.31), .20, 70, 14)
for m in {D.materials[m.name] for m in D.objects['细节_绒布痕迹'].data.materials}:
    nt = m.node_tree; N = nt.nodes.new; J = nt.links.new
    for b in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Alpha'].is_linked]: al = b.inputs['Alpha'].links[0].from_socket; q = nz(N('ShaderNodeNewGeometry').outputs['Position'], 48, 4, .5).outputs[0]; J(ma('MULTIPLY', al, rng(q, .44, .64, .04, .65)), b.inputs['Alpha'])
GL = TB.glass(G0, flip=True, seed=4, rot=.7); GL.name = 'Mel_glass_down'
TB.glass((.509, 3.218, FZ), fill=.03, seed=2); TB.glass((-.058, 3.811, FZ), seed=3); TB.glass((-.097, 3.332, FZ), fill=.10, beans=3, seed=5)

ch = D.objects['椅子_Mel']; ch.location.y -= .30; VX, VY = 2.366, 4.715
m, nt, b = tree('mel_wool'); N = nt.nodes.new; J = nt.links.new; uvn = N('ShaderNodeUVMap').outputs[0]; xy = N('ShaderNodeSeparateXYZ'); J(uvn, xy.inputs[0]); P0 = N('ShaderNodeTexCoord').outputs['Object']
fu = ma('ABSOLUTE', ma('SUBTRACT', ma('FRACT', xy.outputs[0]), .5)); fv = ma('ABSOLUTE', ma('SUBTRACT', ma('FRACT', ma('ADD', xy.outputs[1], ma('MULTIPLY', fu, 1.5))), .5)); vee = ma('MULTIPLY', rng(fv, .06, .34, 1., 0.), rng(fu, .03, .12)); fuzz = nz(P0, 900, 4).outputs[0]
c = mix(rng(nz(P0, 7, 5).outputs[0], .35, .7), (.135, .138, .145), (.20, .20, .205)); c = mix(rng(fuzz, .4, .7, 0., .5), c, (.31, .305, .30)); c = mix(ma('MULTIPLY', ma('SUBTRACT', 1., vee), .7), c, (.022, .022, .026)); J(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; b.inputs['Sheen Weight'].default_value = .45; b.inputs['Sheen Roughness'].default_value = .45
bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .0012; J(ma('ADD', vee, ma('MULTIPLY', fuzz, .35)), bp.inputs['Height']); J(bp.outputs[0], b.inputs['Normal']); wool = m
TOPZ, VEE = .858, .792
def neck(z, s=1): return .0 if z < VEE else (.078+.012*s)*((z-VEE)/(TOPZ-VEE))**(.8-.12*s)
def fold(x, z): h = min(1, max(0, (TOPZ-z)/.10)); return h*(.012*noise.noise(Vector((x*11+z*4+4, z*2.6, 1.7)))+.0045*noise.noise(Vector((x*29-z*9, z*7, 5))))-.007*h*math.exp(-((x+.014+.10*(z-.70))/.022)**2)
def cloth(x, z, off=0.):
    """render script"""
    X = VX+x+.0035*noise.noise(Vector((x*9, z*11, 8)))+.0016*noise.noise(Vector((x*40, z*26, 3))); o = max(0, abs(x)-.135); drop = 5.5*o*o+.003*noise.noise(Vector((x*16, 1, 6)))+.02*x; RR_ = .026
    lean = lambda q: VY-.018+.37*(max(q, .60)-.62); zt = TOPZ-RR_
    if z <= zt: return Vector((X, lean(z)-off+fold(x, z), z-drop*(z-.5)/.35))
    a = min(math.pi, (z-zt)/RR_); return Vector((X, lean(zt)+RR_-(RR_+off)*math.cos(a)+fold(x, z), zt+(RR_+off)*math.sin(a)-drop))
def panel(s):
    """render script"""
    nu, nz_ = 260, 130; v = []; uv = []; z0, z1 = .56, TOPZ+.034
    for j in range(nz_+1):
        z = K.lerp(z0, z1, j/nz_); hem = .0015*math.sin(j*.9+s); a = max(-.004*s, neck(z, s)+.010) if z > VEE else -.004*s; arm = .226-.052*K.smooth((z-.665)/.09); sag = .006*noise.noise(Vector((z*9, s*3., 2)))
        for i in range(nu+1):
            u = i/nu; x = K.lerp(a, arm+sag, u); w = x*TAU/.0072; r = math.sin(w); off = .0016*(math.copysign(abs(r)**.55, r))+.0022*K.smooth((u-.955)/.03)
            v.append(cloth(s*x, z, off)); uv.append((x/.0018, z/.0030))
    f = [(j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i) for j in range(nz_) for i in range(nu)]
    if s < 0: f = [q[::-1] for q in f]
    return v, f, uv
def band(s, lift):
    """render script"""
    nl, nw = 150, 40; v = []; uv = []; W = .0155
    for j in range(nl+1):
        z = K.lerp(.56, TOPZ+.034, j/nl); cx = s*neck(z, s)+(.0035*s if z < VEE else .0035*s)
        for i in range(nw+1): q = i/nw*2-1; e = max(0, 1-abs(q)**9); r = math.sin(q*W*TAU/.0052); v.append(cloth(cx+q*W, z, lift*e+.0009*r*e)); uv.append((q*W/.0013, z/.0024))
    f = [(j*(nw+1)+i, j*(nw+1)+i+1, (j+1)*(nw+1)+i+1, (j+1)*(nw+1)+i) for j in range(nl) for i in range(nw)]; return v, f, uv
def knit(name, v, f, uv, th):
    o = TB.mesh(name, v, f, wool, uv=uv); q = o.modifiers.new('thick', 'SOLIDIFY'); q.thickness = th; q.offset = 1; return o
vest = [knit('mel_vest_front', *panel(-1), .003), knit('mel_vest_front', *panel(1), .003), knit('mel_vest_band', *band(-1, .0040), .0025), knit('mel_vest_band', *band(1, .0085), .0025)]
m, nt, b = tree('horn'); N = nt.nodes.new; J = nt.links.new; P0 = N('ShaderNodeTexCoord').outputs['Object']; J(mix(rng(nz(P0, 160, 4, 1.5, (1, .3, 1)).outputs[0], .35, .65), (.030, .015, .008), (.20, .115, .055)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .22; horn = m
thread = K.mat('thread', (.045, .045, .05), .9)
for k, z in enumerate((.778, .741, .704, .667)):
    c0 = cloth(.0035, z, .0125); t_ = (cloth(.0035, z+.006, .0125)-cloth(.0035, z-.006, .0125)).normalized(); rx = (cloth(.0095, z, .0125)-cloth(-.0025, z, .0125)).normalized(); nn = rx.cross(t_).normalized()
    o = TB.lathe('mel_button', [(.00001, .0010), (.0052, .0010), (.0060, .0017), (.0070, .0024), (.0078, .0022), (.0083, .0012), (.0080, .0002), (.0070, -.0004), (.00001, -.0004)], horn, 64, .004, k); o.matrix_world = Matrix.Translation(c0) @ Matrix((rx, t_, nn)).transposed().to_4x4() @ Matrix.Rotation(R.uniform(-.09, .09), 4, 'X') @ Matrix.Rotation(R.uniform(0, 1), 4, 'Z')
    for q in (-1, 1):
        cu = D.curves.new('thread', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .00042; sp_ = cu.splines.new('POLY'); sp_.points.add(4)
        for i, (x, y_, h) in enumerate(((-.0017, q*.0013, .0006), (-.0014, q*.0008, .0016), (0, 0, .0019), (.0014, -q*.0008, .0016), (.0017, -q*.0013, .0006))): sp_.points[i].co = (x, y_, h, 1)
        cu.materials.append(thread); w = link(D.objects.new('thread', cu)); w.parent = o

mel = GL; faema = D.objects.get('细节_蒸汽') or mel
for (h, a), n in zip(HITS, ('拳头捶在远处的牌桌上，闷响', '椅子撞墙，铁架哐一声', '一把钥匙摔在绒布上', '拳头又捶一下，杯子跟着跳', '椅脚拖地')): K.sound(h, n, sc, a); K.sound(h+.03, 'Paul 的瓷杯在碟子里轻轻一磕', body, .35*a)
K.sound(0, '十几个人同时吵（只听得见嗡嗡一片，像隔着水）', sc, .8, '到2.2秒整个抽空'); K.sound(0, '桌上吊灯的链子吱呀吱呀地晃', swing, .3, '到3秒停'); K.sound(TING, '小勺碰到碟子，叮——清脆，拖一点尾音', spoon, 1., '全场声音在这一下抽空'); K.sound(CLICK, '勺柄落到碟沿上，细细地颤两下', spoon, .5)
K.sound(2.9, '日光灯管的嗡嗡声露出来', D.objects['灯架_4'], .4, '一直到结尾'); K.sound(3.1, '墙上挂钟的秒针，一秒一下', D.objects['CLOCK_second'], .35, '一直到结尾'); K.sound(3.4, '老咖啡机的锅炉咕嘟咕嘟', faema, .45, '一直到结尾，6.5到8.5秒最清楚')
K.sound(5.6, '雪茄头烧着，细细的噼啪', D.objects['烟灰缸_Paul'], .15); K.sound(7.0, '咖啡机泄汽，嘶一声', faema, .4); K.sound(12.6, '灯管的嗡嗡声低下去，几乎全静', mel, .3); K.sound(13.0, '（画外）瓷杯放回碟子', body, .45); K.sound(18.2, '很远的街上，一辆车碾着雪过去', D.objects['DOOR_pivot'], .2)

G = G0+Vector((0, 0, .034)); MA = Vector((2.325, 4.381, .7615)); top = CZ+Vector((0, 0, LEVEL)); q3 = lambda v, a=(0, 0, 0): tuple(Vector(v)+Vector(a))
def turn(p, deg, z): a = math.radians(deg); return p, (p[0]+.75*math.sin(a), p[1]+.75*math.cos(a), z)
keys = [
    (0.0, q3(top, (.009, -.144, .251)), q3(top, (.001, .003, -.006)), 58, 0),
    (1.2, q3(top, (.018, -.156, .212)), q3(top, (.010, -.002, 0)), 76, .8),
    (2.3, q3(top, (.034, -.150, .216)), q3(top, (.016, -.004, -.002)), 75, 1.2),
    (3.2, q3(top, (.043, -.153, .213)), q3(top, (.015, -.002, -.001)), 76, 1.),
    (4.1, q3(top, (.052, -.162, .200)), q3(top, (.016, .000, -.001)), 77, .8),
    (4.95, q3(top, (.056, -.275, .125)), q3(top, (.022, .008, -.004)), 77, .3),
    (5.8, q3(top, (.052, -.360, .058)), q3(top, (.026, .010, -.004)), 80, 0),
    (6.9, q3(top, (.375, -.150, .078)), q3(top, (.004, .010, -.004)), 78, -.5),
    (7.65, q3(top, (.385, .165, .088)), q3(top, (-.004, .004, -.003)), 78, -.4),
    (8.4, q3(top, (.225, .410, .078)), q3(top, (-.008, -.010, -.002)), 78, 0),
    (9.4, q3(top, (.110, .470, .060)), q3(top, (-.018, -.020, .000)), 80, .3),
    (10.2, q3(top, (.165, .500, .080)), q3(top, (.090, -.090, .010)), 80, .2),
    (11.0, *turn((.640, 3.800, .885), 146, .77), 81, -.2),
    (11.7, (1.020, 3.800, .910), (1.900, 3.700, .80), 82, -.4),
    (12.45, (1.500, 3.690, .880), tuple(MA+Vector((-.03, .10, .02))), 84, 0),
    (13.2, (1.880, 3.690, .838), tuple(MA+Vector((0, .02, .004))), 88, .2),
    (14.4, (2.020, 3.770, .822), tuple(MA), 90, .2),
    (15.2, (2.046, 3.803, .817), tuple(MA), 91, .1),
    (15.7, (2.050, 3.822, .817), tuple(MA+Vector((-.012, 0, 0))), 91, .1),
    (16.5, *turn((1.830, 3.790, .855), -12, .80), 87, -.4),
    (17.2, *turn((1.370, 3.795, .872), -58, .79), 82, -.4),
    (17.9, *turn((1.000, 3.770, .858), -98, .76), 79, -.2),
    (18.6, (.810, 3.690, .838), (.375, 3.430, .752), 79, 0),
    (19.5, (.560, 3.610, .925), q3(top, (.030, .040, -.004)), 78, .2),
    (20.7, q3(top, (.110, .270, .235)), q3(top, (.002, .006, -.004)), 80, .4),
    (22.03, q3(top, (.024, .165, .215)), q3(top, (0, .001, -.014)), 84, -.8)]
VF = (2.36, 4.70, .77)
fk = [(0, top), (1.9, q3(top, (.004, -.006, 0))), (2.4, q3(rest, (-.006, -.012, .010))), (2.9, q3(top, (.006, -.012, .002))), (4.1, q3(top, (.006, -.014, .002))), (5.4, q3(top, (0, -.031, .014))), (6.2, q3(top, (0, -.031, .014))), (7.0, q3(top, (.028, 0, .014))), (8.6, q3(top, (.004, .030, .014))), (10.2, q3(top, (.004, .030, .014))), (11.4, (1.75, 3.7, .8)), (12.3, VF), (13.1, VF), (13.9, tuple(G)), (15.8, tuple(G)), (16.6, (1.65, 4.5, .84)), (17.8, (.50, 3.56, .76)), (18.5, (.50, 3.555, .76)), (19.3, q3(top, (.028, .02, .01))), (20.6, q3(top, (0, -.012, 0))), (22, q3(top, (0, -.010, -.010)))]
cam = K.camera(T, keys, hand=.13, seed=4, focus=[(a, tuple(p)) for a, p in fk], shake=[(h, .035*a) for h, a in HITS])
d = cam.data.dof; d.aperture_blades = 9; d.aperture_ratio = 1.25
for f in range(1, F+2, 2):
    S.frame_set(f); t = (f-1)/30; dep = ramp(t, (0, .17), (3, .15), (5.4, .13), (8, .15), (12.5, .14), (13.9, .20), (16, .20), (18, .16), (22, .17)); z = d.focus_distance; d.aperture_fstop = max(1.8, min(22, dep*cam.data.lens**2/(2*.025*z*1000))); d.keyframe_insert('aperture_fstop', frame=f)
S.frame_set(1)
look.wear(.6, skip=('coffee', 'tide', 'china', 'silver', 'bulb', 'shade', '烟', '茴香酒', '咖啡点', '绒毛', '绒布', 'mel_wool', 'horn', '薄荷糖', '近'))
look.lowkey(key=['key_'], fill=.08)
K.finish()
