"""render script"""
import bpy, sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(CL, 'lib'))
import s09_kit as K, text3d as T
from mathutils import Vector, Matrix, Euler, Quaternion, noise
D = bpy.data; N = 615; STOP = 590
S = K.scene(N, exposure=0.0, shutter=.4)
root_col = S.collection
rnd = random.Random(605)

def smooth(a, b, x):
    t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def lerp(ks, f):
    """render script"""
    if f <= ks[0][0]: return ks[0][1]
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if f <= b: return u+(v-u)*smooth(a, b, f)
    return ks[-1][1]

def clone(o, dx=0, dy=0, name=None, scale=None):
    c = o.copy(); c.animation_data_clear(); root_col.objects.link(c)
    if name: c.name = name
    c.matrix_world = Matrix.Translation((dx, dy, 0)) @ o.matrix_world
    return c
far = []
for i in (1, 2):
    far.append(clone(D.objects['大道右'], 114*i, 0, f'大道右_接{i}'))
for n in ('对面铁丝网架', '铁丝网'): far.append(clone(D.objects[n], 200, 0))
for n in ('对面铁丝网架', '铁丝网'): far.append(clone(D.objects[n], 145, 24.5))
for i in range(1, 6):
    dx = 36*i
    far.append(clone(D.objects['电线杆.004'], dx))
far.append(clone(D.objects['电线.001'], 142)); far.append(clone(D.objects['电线.001'], 284))
tanks = [o for o in D.objects if o.name.startswith('油罐') and o.type == 'MESH']
for dx in (142, 284):
    for o in tanks: far.append(clone(o, dx))

PX = -98
for o in list(D.objects):
    if o.name.startswith('监狱灯'):
        o.matrix_world = Matrix.Translation((PX, 0, 0)) @ o.matrix_world
for n in ('路灯头.004', '路灯80'): D.objects[n].hide_render = True
prison = D.objects['监狱']; prison.location.x += PX
dl = prison.copy(); root_col.objects.link(dl); dl.name = '德莱尼大楼'
dl.scale = (.30, .55, .62); dl.location = (23-175*.30, 27-27*.55, 0)
far += [prison, dl]
bpy.context.view_layer.update()
plamps = [o for o in D.objects if o.type == 'LIGHT' and o.name.startswith('监狱灯')]
ppoles = [o for o in D.objects if o.name.startswith('监狱灯杆')]
far += plamps+ppoles
for o in plamps:
    x = round(o.matrix_world.translation.x); l = D.lights.new(o.name, 'SPOT'); l.color = (.90, .96, 1.0); l.energy = {67: 95000, 102: 200000, 137: 170000, 172: 60000}.get(x, 0)
    l.spot_size = math.radians(40); l.spot_blend = .45; l.shadow_soft_size = .45; o.data = l
    o.matrix_world = Matrix.Translation(o.matrix_world.translation) @ Vector((.58, -.66, -.56)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()

GLARE = [(0, .05), (84, .05), (92, .75), (94, .45), (100, 1.0), (292, 1.0), (322, .10), (N, .05)]
def glare(l):
    e = l.data.energy
    for f, v in GLARE: l.data.energy = e*v; l.data.keyframe_insert('energy', frame=f)
for o in plamps: glare(o)
for x, y, e in ((97, 20, 1500), (137, 20, 1200)):
    l = K.area(f'照墙{x}', (x+6, y, 15.5), (x-3, 27, 9), (.6, .4), e, (.9, .96, 1.0)); glare(l); far.append(l)

TEX = os.path.join(HERE, 'tex')
class SH:
    """render script"""
    def __init__(s, m):
        s.m = m; m.use_nodes = True; s.nt = m.node_tree; s.N = s.nt.nodes; s.L = s.nt.links
        s.geo = s.N.new('ShaderNodeNewGeometry'); q = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.geo.outputs['Position'], q.inputs[0]); s.X, s.Y, s.Z = q.outputs[:3]; s.P = s.geo.outputs['Position']
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        elif hasattr(v, '__len__') and len(v) == 3 and sock.type == 'RGBA': sock.default_value = (*v, 1)
        else: sock.default_value = v
    def mt(s, op, a, b=0.0):
        q = s.N.new('ShaderNodeMath'); q.operation = op; s.put(q.inputs[0], a); s.put(q.inputs[1], b); return q.outputs[0]
    def rng(s, v, a, b, c=0.0, d=1.0):
        q = s.N.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; s.put(q.inputs[0], v)
        for i, x in enumerate((a, b, c, d)): q.inputs[1+i].default_value = x
        return q.outputs[0]
    def xyz(s, x, y, z=0.0):
        q = s.N.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)): s.put(q.inputs[i], v)
        return q.outputs[0]
    def nz(s, sc, det=5, stretch=(1, 1, 1), rough=.55):
        v = s.N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; s.L.new(s.P, v.inputs[0]); v.inputs[1].default_value = stretch
        q = s.N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = rough; s.L.new(v.outputs[0], q.inputs['Vector']); return q.outputs[0]
    def img(s, f, vec, color=False):
        im = D.images.get(f) or D.images.load(os.path.join(TEX, f)); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
        q = s.N.new('ShaderNodeTexImage'); q.image = im; s.L.new(vec, q.inputs[0]); return q.outputs[0]
    def mixc(s, f, a, b, mode='MIX'):
        q = s.N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = mode; s.put(q.inputs[0], f); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def mix(s, f, a, b): return s.mt('ADD', s.mt('MULTIPLY', a, s.mt('SUBTRACT', 1, f)), s.mt('MULTIPLY', b, f))
    def hsv(s, c, sat, val):
        q = s.N.new('ShaderNodeHueSaturation'); q.inputs['Saturation'].default_value = sat; s.put(q.inputs['Value'], val); s.L.new(c, q.inputs['Color']); return q.outputs[0]
    def bump(s, h, dist, strength=1.0):
        q = s.N.new('ShaderNodeBump'); q.inputs['Distance'].default_value = dist; q.inputs['Strength'].default_value = strength; s.L.new(h, q.inputs['Height']); return q.outputs[0]
    def bsdf(s, c, ro, n=None):
        b = s.N.new('ShaderNodeBsdfPrincipled'); s.put(b.inputs['Base Color'], c); s.put(b.inputs['Roughness'], ro)
        if n: s.L.new(n, b.inputs['Normal'])
        return b.outputs[0]
    def mixs(s, f, a, b):
        q = s.N.new('ShaderNodeMixShader'); s.put(q.inputs[0], f); s.L.new(a, q.inputs[1]); s.L.new(b, q.inputs[2]); return q.outputs[0]
    def out(s, sh):
        o = [n for n in s.N if n.type == 'OUTPUT_MATERIAL'][0]; s.L.new(sh, o.inputs[0])

def concrete():
    """render script"""
    h = SH(D.materials.new('监狱混凝土')); h.N.remove(h.N['Principled BSDF'])
    U = h.mt('ADD', h.X, h.mt('MULTIPLY', h.Y, .83)); v = h.xyz(h.mt('DIVIDE', U, 5.6), h.mt('DIVIDE', h.Z, 5.6)); v2 = h.xyz(h.mt('DIVIDE', U, 1.9), h.mt('DIVIDE', h.Z, 1.9))
    raw = h.hsv(h.img('concrete_wall_008_diff.jpg', v, True), .35, 1.05); fine = h.img('concrete_wall_008_disp.jpg', v2)
    big, mid = h.nz(.22, 6), h.nz(1.5, 8, rough=.68)
    peel = h.rng(h.mt('ADD', h.mt('MULTIPLY', mid, .75), h.mt('MULTIPLY', big, .45)), .565, .590)
    paint = h.mixc(h.rng(big, .35, .65), (.60, .60, .57), (.43, .43, .41))
    c = h.mixc(peel, paint, raw)
    st = h.nz(1.1, 6, (1, 1, .045), .7); st2 = h.nz(4.5, 4, (1, 1, .03), .6)
    stain = h.mt('MULTIPLY', h.rng(st, .50, .68), h.rng(h.nz(.35, 3), .35, .60)); stain = h.mt('MAXIMUM', stain, h.mt('MULTIPLY', h.rng(st2, .58, .74), .55))
    foot = h.mt('MULTIPLY', h.rng(h.mt('ADD', h.Z, h.mt('MULTIPLY', mid, 2.2)), 3.4, .9), .75)
    c = h.mixc(h.mt('MULTIPLY', h.mt('MAXIMUM', stain, foot), .80), c, (.075, .066, .054))
    seam = h.mt('MAXIMUM', h.rng(h.mt('ABSOLUTE', h.mt('SUBTRACT', h.mt('FRACT', h.mt('DIVIDE', U, 3.5)), .5)), .485, .496), h.rng(h.mt('ABSOLUTE', h.mt('SUBTRACT', h.mt('FRACT', h.mt('DIVIDE', h.Z, 2.95)), .5)), .487, .497))
    c = h.mixc(h.mt('MULTIPLY', seam, .8), c, (.05, .047, .042))
    H = h.mt('ADD', h.mt('ADD', h.mt('MULTIPLY', h.img('concrete_wall_008_disp.jpg', v), .6), h.mt('MULTIPLY', fine, .25)), h.mt('ADD', h.mt('MULTIPLY', peel, -.22), h.mt('MULTIPLY', seam, -.8)))
    h.out(h.bsdf(c, h.mt('SUBTRACT', h.mt('ADD', .72, h.mt('MULTIPLY', mid, .2)), h.mt('MULTIPLY', stain, .35)), h.bump(H, .03, .9))); return h.m
CONC = concrete()

def emis(name, col, e):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = e; return m
def mesh(name, verts, faces, mat, parent=None):
    me = D.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(mat)
    o = D.objects.new(name, me); root_col.objects.link(o); o.parent = parent; return o
def principled(name, col, rough, metal=0, coat=0):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; return m
def boxes(name, items, mat, parent=None):
    V, F = [], []
    for (x, y, z), (a, b, c) in items:
        n = len(V); V += [(x+i*a/2, y+j*b/2, z+k*c/2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        F += [tuple(n+q for q in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return mesh(name, V, F, mat, parent)

wall = CONC
def window_mat():
    h = SH(D.materials['监狱窄窗'].copy()); b = [n for n in h.N if n.type == 'BSDF_PRINCIPLED'][0]
    w = h.N.new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '3D'
    h.L.new(h.xyz(h.mt('ROUND', h.mt('DIVIDE', h.X, 1.4)), h.mt('ROUND', h.mt('DIVIDE', h.Z, 2.2))), w.inputs['Vector'])
    h.put(b.inputs['Emission Strength'], h.mt('MULTIPLY', h.rng(w.outputs[0], .52, .95), 2.0)); b.inputs['Emission Color'].default_value = (1, .74, .42, 1); b.inputs['Base Color'].default_value = (.01, .01, .012, 1); return h.m
WM = window_mat()
for o in (prison, dl):
    for sl in o.material_slots: k = sl.material.name; sl.link = 'OBJECT'; sl.material = CONC if k == '漆_监狱墙' else WM
far.append(boxes('门楼', [((97, 26.1, 7.2), (37, 1.8, 14.4)), ((97, 26.0, 14.6), (38, 2.3, .5)), ((97, 26.0, .5), (37.6, 2.3, 1.0)),
                          ((51, 26.2, 5.3), (25, 1.6, 10.6)), ((51, 26.1, 10.8), (26, 2.1, .5))], wall))
it = []
for x in range(77, 243, 7):
    if not 77 < x < 118: it.append(((x, 26.75, 8.5), (.9, .7, 17)))
it += [((160, 26.7, 17.1), (166, .9, .5)), ((160, 26.7, 9.0), (166, .5, .35)), ((48, 26.7, 13.0), (50, .9, .4))]
far.append(boxes('壁柱', it, wall))
lit, dark, bars = [], [], []
for x0, x1, zs in ((119, 240, (3.0, 11.2, 14.4)), (78, 116, (15.8,)), (24, 38, (3, 8.6, 11.4)), (64.5, 72.5, (3, 8.6, 11.4))):
    x = x0+1.2
    while x < x1-1:
        if x0 < 119 or min((x-77) % 7, 7-(x-77) % 7) > 1.0:
            for z in zs:
                (lit if rnd.random() < .55 else dark).append(((x, 26.93, z), (1.3, .06, .95)))
                bars += [((x+q*.26, 26.88, z), (.05, .05, 1.0)) for q in (-2, -1, 0, 1, 2)]+[((x, 26.86, z-.6), (1.6, .3, .14))]
        x += 2.33
far += [boxes('亮窗', lit, emis('亮窗', (1, .78, .45), 3.0)), boxes('暗窗', dark, principled('暗玻璃', (.01, .012, .015), .1)), boxes('窗栅', bars, principled('窗栅', (.03, .03, .03), .5))]
cu = D.curves.new('刀片网圈', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .013; cu.bevel_resolution = 0
sp = cu.splines.new('POLY'); M = 5200; sp.points.add(M-1)
for i in range(M):
    a = i*2*math.pi/9; sp.points[i].co = (22+i*.043, 11.1+.34*math.sin(a), 3.25+.34*math.cos(a), 1)
cu.materials.append(D.materials['漆_镀锌']); co = D.objects.new('刀片网圈', cu); root_col.objects.link(co); far.append(co)

tw, tl = [], []
for x, y in ((117, 17.5), (61, 17.5)):
    tw += [((x+a, y+b, 6), (.35, .35, 12)) for a in (-1.3, 1.3) for b in (-1.3, 1.3)]+[((x, y, h), (2.9, 2.9, .2)) for h in (4, 8)]+[((x, y, 12.1), (4.4, 4.4, .3)), ((x, y, 12.8), (3.4, 3.4, 1.1)), ((x, y, 15.2), (4.8, 4.8, .35))]
    tw += [((x+a, y+b, 14.1), (.18, .18, 1.9)) for a in (-1.6, 0, 1.6) for b in (-1.6, 1.6)]+[((x, y+b, 13.0), (4.4, .06, .06)) for b in (-2.15, 2.15)]
    tl.append(((x, y+.6, 14.9), (2.4, 1.2, .1)))
far += [boxes('岗楼', tw, principled('岗楼漆', (.16, .17, .17), .5)), boxes('岗楼灯', tl, emis('岗楼灯', (1, .8, .5), 12))]

bd = D.objects.new('监狱牌', None); root_col.objects.link(bd); bd.location = (96, 9.6, 3.9); bd.rotation_euler = (0, math.radians(1.2), math.radians(34))
far += [boxes('牌面', [((0, .05, 0), (6.4, .07, 2.3))], principled('牌绿', (.012, .05, .038), .45), bd), boxes('牌腿', [((q, .12, -1.6), (.14, .14, 5.0)) for q in (-2.5, 2.5)], D.materials['漆_镀锌'], bd)]
wh = principled('牌字', (.75, .75, .70), .5)
far.append(boxes('牌边', [((0, 0, 1.08), (6.25, .012, .05)), ((0, 0, -1.08), (6.25, .012, .05)), ((3.1, 0, 0), (.05, .012, 2.16)), ((-3.1, 0, 0), (.05, .012, 2.16))], wh, bd))
for tx, h, z in (('ESSEX COUNTY', .82, .22), ('CORRECTIONAL FACILITY', .50, -.62)):
    c = D.curves.new('牌字', 'FONT'); c.body = tx; c.font = T.font('NotoSansSC-Bold.otf'); c.size = h; c.align_x = 'CENTER'; c.extrude = .004; c.materials.append(wh)
    q = D.objects.new('牌字', c); root_col.objects.link(q); q.parent = bd; q.location = (0, .008, z); q.rotation_euler = (math.pi/2, 0, 0); far.append(q)
def beam(l, n, length, spread, e):
    m = D.materials.new('光柱'+n); m.use_nodes = True; nt = m.node_tree; Nn = nt.nodes; Nn.clear(); L = nt.links
    out = Nn.new('ShaderNodeOutputMaterial'); add = Nn.new('ShaderNodeAddShader'); tr = Nn.new('ShaderNodeBsdfTransparent'); em = Nn.new('ShaderNodeEmission'); em.inputs[0].default_value = (.85, .94, 1, 1)
    lw = Nn.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; tc = Nn.new('ShaderNodeTexCoord'); sx = Nn.new('ShaderNodeSeparateXYZ')
    def mt(op, a, b):
        q = Nn.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    L.new(tc.outputs['Object'], sx.inputs[0]); t = mt('DIVIDE', mt('MULTIPLY', sx.outputs[2], -1), length)
    fac = mt('POWER', mt('MAXIMUM', mt('SUBTRACT', 1, lw.outputs['Facing']), 0), 2.2); fall = mt('MULTIPLY', mt('POWER', mt('MAXIMUM', mt('SUBTRACT', 1, t), 0), 1.6), e)
    L.new(mt('MULTIPLY', fac, fall), em.inputs[1]); L.new(tr.outputs[0], add.inputs[0]); L.new(em.outputs[0], add.inputs[1]); L.new(add.outputs[0], out.inputs[0])
    K2 = 40; r1 = length*math.tan(math.radians(spread)); V_ = [(.35*math.cos(2*math.pi*i/K2), .35*math.sin(2*math.pi*i/K2), 0) for i in range(K2)]+[(r1*math.cos(2*math.pi*i/K2), r1*math.sin(2*math.pi*i/K2), -length) for i in range(K2)]
    o = mesh('光柱'+n, V_, [(i, (i+1) % K2, K2+(i+1) % K2, K2+i) for i in range(K2)], m)
    for p in o.data.polygons: p.use_smooth = True
    o.matrix_world = l.matrix_world.copy(); o.scale = (1, 1, 1); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    st = [q for q in nt.nodes if q.type == 'MATH' and not q.inputs[1].is_linked and abs(q.inputs[1].default_value-e) < 1e-5][0].inputs[1]
    for f, v in GLARE: st.default_value = e*v; st.keyframe_insert('default_value', frame=f)
    return o
for l in plamps:
    x = round(l.matrix_world.translation.x)
    if x in (67, 102, 137, 172): far.append(beam(l, str(x), 30, 14, .42))

heads = boxes('灯头', [((round(l.matrix_world.translation.x)+q, 15.05, 18.05), (.55, .12, .4)) for l in plamps for q in (-.8, 0, .8)], emis('灯头亮', (.9, .96, 1), 160))
far.append(heads)

def rutdist(h):
    y = h.mt('ADD', h.Y, h.mt('MULTIPLY', h.mt('SUBTRACT', h.nz(.35, 3, (.25, 0, 0)), .5), .5))
    return h.mt('ABSOLUTE', h.mt('SUBTRACT', h.mt('ABSOLUTE', h.mt('SUBTRACT', h.mt('ABSOLUTE', h.mt('ADD', y, 7.75)), 2.75)), .81)), y
def mudroad(base=None, relief=False):
    if base: h = SH(base.copy()); old = [n for n in h.N if n.type == 'OUTPUT_MATERIAL'][0].inputs[0].links[0].from_socket
    else: h = SH(D.materials.new('黑泥路')); h.N.remove(h.N['Principled BSDF']); old = None
    va = h.xyz(h.mt('DIVIDE', h.Y, 3.0), h.mt('DIVIDE', h.X, 3.0)); vm = h.xyz(h.mt('DIVIDE', h.Y, 2.25), h.mt('DIVIDE', h.X, 2.25)); vs = h.xyz(h.mt('DIVIDE', h.X, 2.0), h.mt('DIVIDE', h.Y, 2.0))
    asp = h.hsv(h.img('asphalt_02_diff.jpg', va, True), .5, .42); mud = h.hsv(h.img('muddy_tracks_diff.jpg', vm, True), .30, .36); md = h.img('muddy_tracks_disp.jpg', vm); ad = h.img('asphalt_02_disp.jpg', va)
    lane, y = rutdist(h); big, mid = h.nz(.5, 5, (.45, 1, 1)), h.nz(3.2, 7, (.6, 1, 1), .65)
    ruts = h.rng(lane, .34, .10); hump = h.rng(lane, .16, .55)
    m = h.rng(h.mt('ADD', h.mt('ADD', h.mt('MULTIPLY', hump, .32), h.mt('MULTIPLY', md, .55)), h.mt('MULTIPLY', h.mt('SUBTRACT', big, .5), 1.5)), .30, .46)
    pud = h.mt('MULTIPLY', h.rng(h.mt('ADD', h.nz(.62, 4, (.35, 1, 1)), h.mt('MULTIPLY', ruts, .085)), .575, .600), h.rng(md, .52, .40))
    c = h.mixc(m, asp, mud); c = h.mixc(h.mt('MULTIPLY', pud, .8), c, (.008, .007, .006))
    damp = h.rng(big, .38, .62)
    ro = h.mix(m, h.mt('SUBTRACT', h.img('asphalt_02_rough.jpg', va), h.mt('MULTIPLY', damp, .30)), h.mt('SUBTRACT', h.mt('ADD', .40, h.mt('MULTIPLY', mid, .35)), h.mt('MULTIPLY', damp, .22)))
    ro = h.mix(pud, ro, .035)
    H = h.mt('MULTIPLY', h.mt('SUBTRACT', 1, pud), h.mt('ADD', h.mt('ADD', h.mt('MULTIPLY', md, h.mt('MULTIPLY', m, .040)), h.mt('MULTIPLY', ad, .010)), h.mt('ADD', h.mt('MULTIPLY', mid, h.mt('MULTIPLY', m, .022)), 0 if relief else h.mt('MULTIPLY', hump, .035))))
    road = h.bsdf(c, ro, h.bump(H, 1.0, 1.0))
    snow_c = h.hsv(h.img('snow_03_diff.jpg', vs, True), .35, .62); sd = h.img('snow_03_disp.jpg', vs)
    snow_c = h.mixc(h.mt('MULTIPLY', h.rng(mid, .36, .62), .72), snow_c, (.045, .040, .034))
    sn = h.bsdf(snow_c, .72, h.bump(h.mt('ADD', h.mt('MULTIPLY', sd, .06), h.mt('MULTIPLY', mid, .10)), 1.0, 1.0))
    e = h.mt('ADD', h.Y, h.mt('ADD', h.mt('MULTIPLY', h.mt('SUBTRACT', mid, .5), 1.1), h.mt('MULTIPLY', h.mt('SUBTRACT', big, .5), 1.2)))
    sh = h.mixs(h.mt('MAXIMUM', h.rng(e, -2.75, -2.45), h.rng(e, -12.7, -13.0)), road, sn)
    if old: sh = h.mixs(h.rng(h.X, 26.0, 16.0), sh, old)
    h.out(sh); return h.m
def ground(near):
    """render script"""
    h = SH(D.materials.new('院子泥地_近' if near else '院子泥地')); h.N.remove(h.N['Principled BSDF'])
    at = lambda n: (lambda q: (setattr(q, 'attribute_name', n), q.outputs['Fac'])[1])(h.N.new('ShaderNodeAttribute'))
    clear, heap, damp = (at('压'), at('堆'), at('潮')) if near else (0.0, 0.0, 0.0)
    vm = h.xyz(h.mt('DIVIDE', h.X, 2.6), h.mt('DIVIDE', h.Y, 2.6)); va = h.xyz(h.mt('DIVIDE', h.Y, 2.1), h.mt('DIVIDE', h.X, 2.1)); vs = h.xyz(h.mt('DIVIDE', h.X, 1.7), h.mt('DIVIDE', h.Y, 1.7))
    big, mid, fine, grit = h.nz(.42, 5), h.nz(2.6, 6), h.nz(21, 5, rough=.7), h.nz(95, 3, rough=.7)
    md, ad = h.img('muddy_tracks_disp.jpg', vm), h.img('asphalt_02_disp.jpg', va)
    m = h.rng(h.mt('ADD', big, h.mt('MULTIPLY', md, .22)), .50, .72)
    c = h.mixc(m, h.hsv(h.img('asphalt_02_diff.jpg', va, True), .45, .34), h.hsv(h.img('muddy_tracks_diff.jpg', vm, True), .32, .30))
    c = h.mixc(h.mt('MULTIPLY', damp, .62), c, (.007, .0065, .006))
    ro = h.mt('SUBTRACT', h.mt('ADD', .70, h.mt('MULTIPLY', fine, .22)), h.mt('MULTIPLY', damp, h.mt('ADD', .05, h.mt('MULTIPLY', mid, .20))))
    dirt = h.bsdf(c, ro, h.bump(h.mt('ADD', h.mt('ADD', h.mt('MULTIPLY', md, h.mt('MULTIPLY', m, .030)), h.mt('MULTIPLY', ad, .012)), h.mt('MULTIPLY', grit, .006)), 1.0, .9))

    t = h.mt('MULTIPLY', h.rng(h.mt('ADD', h.mt('MULTIPLY', big, .75), h.mt('MULTIPLY', mid, .25)), .40, .66), .024)
    t = h.mt('MULTIPLY', h.mt('MAXIMUM', t, heap), h.mt('SUBTRACT', 1, clear))
    rag = h.mt('ADD', h.mt('MULTIPLY', h.mt('SUBTRACT', fine, .5), .020), h.mt('ADD', h.mt('MULTIPLY', h.mt('SUBTRACT', grit, .5), .016), h.mt('MULTIPLY', h.mt('SUBTRACT', ad, .5), -.012)))
    cov = h.rng(h.mt('ADD', t, rag), .003, .017); cov = h.mt('MULTIPLY', cov, h.rng(t, .0004, .004))
    sc = h.mixc(h.mt('MULTIPLY', h.rng(mid, .42, .70), .55), h.hsv(h.img('snow_03_diff.jpg', vs, True), .30, .52), (.075, .068, .060))
    sc = h.mixc(h.rng(t, .016, .004), sc, (.12, .113, .104))
    sn = h.bsdf(sc, .82, h.bump(h.mt('ADD', h.mt('MULTIPLY', h.img('snow_03_disp.jpg', vs), .022), h.mt('MULTIPLY', fine, .012)), 1.0, .8))
    h.out(h.mixs(cov, dirt, sn)); return h.m
def yard():
    """render script"""
    import numpy as np
    me = yg.data = yg.data.copy(); n = len(me.vertices); co = np.empty(n*3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); X, Y = co[:, 0].copy(), co[:, 1].copy()
    st = lambda a, b, v: (lambda u: u*u*(3-2*u))(np.clip((v-a)/(b-a), 0, 1))
    hot = (np.abs(X) < 6) & (Y > -1.6) & (Y < 19); n1, n2 = np.zeros(n), np.zeros(n)
    for i in np.nonzero(hot)[0]: p = Vector((X[i], Y[i], 3.1)); n1[i] = noise.noise(p*1.3); n2[i] = noise.noise(p*5.0)
    r_ = .28; qx, qy = np.abs(X)-(1.05-r_), np.abs(Y-11.2)-(3.2-r_)
    sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))+np.minimum(np.maximum(qx, qy), 0)-r_+.05*n1+.022*n2
    ins = 1-st(-.09, .13, sd); heap = .036*st(.0, .34, sd)*(1-st(1.0, 3.0, sd+.8*n1))*(.9+.35*n1)
    tr = np.abs(np.abs(X+.07*n1)-.80); span = st(-.5, .4, Y)*(1-st(8.05, 8.35, Y)); rut = (1-st(.09, .22, tr))*span; press = rut*(.55+.45*st(-.25, .25, noise_y(Y)))
    lane = (1-st(1.25, 2.3, np.abs(X)+.4*n1))*span; heap = np.maximum(heap, .017*lane)
    clear = np.clip(np.maximum(ins, press*.93), 0, 1); near_ = np.clip(1-st(.2, 2.2, sd), 0, 1); near_ = np.maximum(near_, lane)
    co[:, 2] = co[:, 2]*(1-np.maximum(.72*near_, 1-st(.1, .8, sd)))-.022*near_+heap*(1-clear)-.024*rut-.006*ins; me.vertices.foreach_set('co', co.ravel()); me.update()
    for nm, v in (('压', clear), ('堆', heap), ('潮', np.maximum(ins, rut*.5))): me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f'))
def noise_y(Y):
    import numpy as np
    return np.sin(Y*2.1+.6)*.5+np.sin(Y*5.3)*.3
yg = D.objects['院子地']; yard()
for n, near in (('院子地', True), ('院子左', False), ('院子右', False), ('院子后', False)):
    m_ = ground(near)
    for sl in D.objects[n].material_slots: sl.link = 'OBJECT'; sl.material = m_
mr = mudroad(D.materials['地面'])
for o in D.objects:
    if o.type == 'MESH' and o.name.startswith('大道右'):
        for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = mr
def relief(x0, x1, y0, y1, st):
    import numpy as np
    im = D.images.get('muddy_tracks_disp.jpg'); w, hh = im.size; px = np.empty(w*hh*4, 'f'); im.pixels.foreach_get(px); g = px.reshape(hh, w, 4)[:, :, 0]
    X = np.arange(x0, x1, st); Y = np.arange(y0, y1, st); XX, YY = np.meshgrid(X, Y, indexing='ij')
    smp = lambda t: g[((XX/t) % 1*hh).astype(int) % hh, ((YY/t) % 1*w).astype(int) % w]
    wave = sum(np.sin(XX*a+YY*b+c)*k for a, b, c, k in ((.9, 1.7, .3, .5), (2.3, -1.1, 2., .3), (.31, 2.9, 4., .5), (4.7, 3.3, 1., .15)))
    lane = np.abs(np.abs(YY+5.0)-.81); hump = np.clip((lane-.15)/.24, 0, 1); hump = hump*hump*(3-2*hump); lip = np.exp(-((lane-.25)/.07)**2)
    z = hump*(.016+.012*wave+.050*(smp(2.25)-.18))+lip*(.016+.020*smp(1.1)); ed = np.clip(np.minimum(YY-y0, y1-YY)/.35, 0, 1)*np.clip(np.minimum(XX-x0, x1-XX)/2, 0, 1)
    z = np.maximum(z*ed+.012*ed-.004*(1-ed), .0)+(ed <= 0)*-.03+.002
    nx, ny = XX.shape; co = np.stack([XX, YY, z], -1).reshape(-1, 3).astype('f'); a = (np.arange(nx-1)[:, None]*ny+np.arange(ny-1)[None]).ravel(); q = np.stack([a, a+ny, a+ny+1, a+1], -1).ravel()
    me = D.meshes.new('泥面'); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(len(q)); me.loops.foreach_set('vertex_index', q.astype('i')); me.polygons.add(len(q)//4); me.polygons.foreach_set('loop_start', np.arange(0, len(q), 4, dtype='i'))
    me.update(calc_edges=True); me.shade_smooth(); me.materials.append(mudroad(relief=True)); o = D.objects.new('泥面', me); root_col.objects.link(o); return o
far.append(relief(66, 214, -7.9, -2.5, .045))

warm, red = [], []
for o in [t for t in D.objects if t.name.startswith('油罐') and t.type == 'MESH']:
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0, x1 = min(p.x for p in P), max(p.x for p in P); y1 = max(p.y for p in P); z1 = max(p.z for p in P)
    for k in range(7):
        a = math.pi*(k+.5)/7; r = (x1-x0)/2-1.0
        warm.append((((x0+x1)/2-r*math.cos(a)*.98, y1-r+r*math.sin(a), z1+.35), (.22, .22, .22)))
    warm.append(((x0+2, y1+.6, 3.2), (.3, .2, .2))); red.append((((x0+x1)/2, y1-r, z1+1.6), (.35, .35, .35)))
boxes('罐顶灯', warm, emis('罐灯_暖', (1, .72, .36), 60)); boxes('罐顶红灯', red, emis('罐灯_红', (1, .05, .02), 60))
for x in (188, 150, 46): far.append(K.area(f'罐区{x}', (x, -24, 13), (x-6, -40, 6), (1, 1), 700, K.SODIUM))

WB = 3.07; RA = 1.35
V = [(1, 17.6), (198, 17.4), (212, 16.9), (266, 6.5), (294, 6.5), (338, 14.5), (376, 14.5), (440, 7.0), (472, 4.1), (556, 3.3), (578, 1.9), (STOP, 0.0)]
SUB = 8
def vel(f): return lerp(V, f)
dist = [0.0]*(N+3)
for f in range(N+1, -1, -1):
    dist[f] = dist[f+1]+sum(vel(f+(i+.5)/SUB) for i in range(SUB))/SUB/30
def kappa(s, k, a):
    r = 2.2; L0 = .45; full = (math.pi/2+a[1])/k-r
    if s < L0: return 0
    s -= L0
    if s < 2*r+full: return k*min(1, s/r, (2*r+full-s)/r)
    s -= 2*r+full
    L = a[2]
    if s < L: return -a[1]/(L/2)*(1-math.cos(2*math.pi*s/L))/2
    return 0

def build(k, a1, L):
    ds = .02; x, y, h = 0.0, -RA+.8, math.pi/2; out = [(x, y, h, 0.0)]
    for i in range(int(240/ds)):
        s = (i+.5)*ds; kp = kappa(s, k, (0, a1, L*2))
        h2 = h+kp*ds/2
        x -= math.cos(h2)*ds; y -= math.sin(h2)*ds; h += kp*ds; out.append((x, y, h, kp))
    return ds, out
lo, hi = .02, .9
for _ in range(26):
    mid = (lo+hi)/2; ds, PATH = build(1/5.9, mid, 6.5)
    if PATH[-1][1] < -5.0: lo = mid
    else: hi = mid
def at(s):
    i = max(0, s)/ds; j = min(int(i), len(PATH)-2); t = i-j
    return [a+(b-a)*t for a, b in zip(PATH[j], PATH[j+1])]
def car(f):
    f = min(N+1, max(0, f)); i = int(f); d = dist[i]+(dist[min(i+1, N+2)]-dist[i])*(f-i)
    x, y, h, k = at(d); fw = Vector((math.cos(h), math.sin(h), 0))
    return Vector((x, y, 0))+fw*RA, h, k, d
print('CAR lane', PATH[-1][1], 'a1', mid, [(f, [round(v, 2) for v in car(f)[0]], round(math.degrees(car(f)[1]))) for f in (1, 150, 194, 250, 284, 335, 400, 440, 470, 500, 530, 560, 590, 615)])

R = K.lincoln(interior=True); R.rotation_mode = 'XYZ'
BODY = D.objects['LINCOLN_BODY']
stand = D.objects['站位_林肯'].matrix_world
for f in range(0, N+2):
    p, h, k, d = car(f); R.location = p; R.rotation_euler = (0, 0, h+math.pi/2)
    if f >= STOP: R.location = stand.translation; R.rotation_euler = (0, 0, math.pi)
    R.keyframe_insert('location', frame=f); R.keyframe_insert('rotation_euler', frame=f)
    acc = (vel(f+1)-vel(f-1))*15
    u = f-STOP; settle = 0
    if u >= -6: settle = 2.0*math.exp(-max(0, u)/6.0)*math.cos(max(0, u)*.50)*smooth(-6, 0, u)
    sp = min(1, vel(f)/9); g = lambda q, w: noise.noise(Vector((f*w, q, 3.3)))
    fade = 1-smooth(598, 611, f)
    joint = (f+4) % 37
    R[K.P['pitch']] = float(acc*.17 - settle*fade +
                                (.18*g(1, .11)+.22*math.exp(-joint/6)*math.cos(joint*.8))*sp)
    R[K.P['heave']] = float((.007*g(2, .13)+.008*math.exp(-joint/6)*math.sin(joint*.8))*sp - .012*max(0, settle)*fade)
    R[K.P['roll']] = float(.5*g(4, .06)*sp + 1.6*k*vel(f)**2/9.8*2.2)
    R[K.P['travel']] = float(dist[0]-d)

    R[K.P['steer']] = float(-math.degrees(math.atan(WB*k)) + 1.0*g(6, .05)*sp*(1 if abs(k) < .01 else 0))
    w = 0.0
    if f < 566:
        c = (f % 38)/38.0; w = math.sin(math.pi*min(1, c/.72))**2
    R[K.P['wiper']] = float(w)
    for q in ('pitch', 'heave', 'roll', 'travel', 'steer', 'wiper'): R.keyframe_insert('["%s"]' % K.P[q], frame=f)
K.key(R, K.P['brake'], [(1, 0), (196, 0), (198, 1), (264, 1), (267, 0), (376, 0), (379, 1), (468, 1), (471, 0), (560, 0), (562, 1), (602, 1), (605, 0)], 'LINEAR')
K.key(R, K.P['low'], [(1, 1.0), (300, 1.6), (440, 1.6), (480, 3.2), (545, 3.0), (572, 1.0), (N, 1.0)], 'LINEAR')

STG = D.objects['STEERING']; sq = STG.rotation_euler.to_quaternion() if STG.rotation_mode != 'QUATERNION' else STG.rotation_quaternion.copy(); STG.rotation_mode = 'QUATERNION'
sgn_ = 1 if (sq @ Vector((0, 0, 1))).y > 0 else -1
for f in range(0, N+2):
    k = car(f)[2]; a_ = -math.degrees(math.atan(WB*k))*15*(1 if f < STOP else 0)+3.5*noise.noise(Vector((f*.06, 21, 2)))*min(1, vel(f)/6)
    STG.rotation_quaternion = sq @ Quaternion((0, 0, 1), math.radians(a_*sgn_)); STG.keyframe_insert('rotation_quaternion', frame=f)

def principled(name, col, rough, metal=0, coat=0):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; return m
sys.path.insert(0, os.path.join(CL, 'sets')); import s09_prop_belt_use as BU
TUG = 240; belt = K.prop('belt', parent=BODY); BU.drop_old(); BU.tug(belt, TUG); blit = BU.lights(K, BODY)
def soft(o, w, seg=4):
    m = o.modifiers.new('倒角', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'NONE'
    for p in o.data.polygons: p.use_smooth = True
    return o

cl = D.objects['INT_BODY_CLUSTER'].data; ni = [i for i, m in enumerate(cl.materials) if m.name.startswith('LI_needle')][0]
for i in {v for p in cl.polygons if p.material_index == ni for v in p.vertices}:
    if .36 < cl.vertices[i].co.x < .46: cl.vertices[i].co = (.4, -.812, .8995)
nd = D.objects.new('时速针', None); root_col.objects.link(nd); nd.parent = BODY; nd.location = (.400, -.791, .8995)
boxes('针', [((0, 0, .022), (.0032, .0012, .060))], emis('针亮', (1, .16, .03), 7), nd)
lag = vel(1)
for f in range(0, N+2):
    lag += (vel(f)-lag)*.45; nd.rotation_euler = (0, math.radians((60-lag*2.237)*2.1+.8*math.sin(f*1.3)*min(1, lag/8)), 0); nd.keyframe_insert('rotation_euler', frame=f)

wd = []; A0, B0 = Vector((.612, 0, 1.392)), Vector((.853, 0, .995)); out_n = Vector((.397, 0, .241)).normalized()
wm = D.materials.new('窗水'); wm.use_nodes = True; b = wm.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = .02; b.inputs['IOR'].default_value = 1.33
VV, FF = [], []
def drop(y, t, rr, ln):
    c = A0.lerp(B0, t); d = (B0-A0).normalized(); n0 = len(VV); K3 = 8
    for i in range(5):
        a = math.pi*i/8
        for k in range(K3): q = 2*math.pi*k/K3; VV.append(c+Vector((0, y, 0))+out_n*(rr*.55*math.sin(a)+.002)+Vector((0, 1, 0))*rr*math.cos(a)*math.cos(q)+d*rr*math.cos(a)*math.sin(q)*(ln if math.sin(q) < 0 else 1))
    for i in range(4):
        for k in range(K3): FF.append((n0+i*K3+k, n0+i*K3+(k+1) % K3, n0+(i+1)*K3+(k+1) % K3, n0+(i+1)*K3+k))
for i in range(420): drop(rnd.uniform(-.62, .10), rnd.uniform(.05, .97), .0012+.0030*rnd.random()**3, 1)
for i in range(26): drop(rnd.uniform(-.62, .10), rnd.uniform(.35, .95), rnd.uniform(.0016, .0030), rnd.uniform(12, 45))
dw = mesh('窗上的水', VV, FF, wm, D.objects['DOOR_FL']); dw.matrix_parent_inverse = Matrix.Translation(-Vector((.9, -1.03, .6)))
for p in dw.data.polygons: p.use_smooth = True

OFF = [(1, (5.0, 2.30, .44)), (50, (5.9, 2.15, .42)), (100, (8.4, .4, .56)), (150, (8.0, -2.2, .74)), (172, (5.7, -2.95, .92)), (192, (2.5, -2.7, 1.12)), (208, (.1, -2.05, 1.24)),
       (222, (-.86, -1.22, 1.24)), (232, (-.80, -.87, 1.205)), (264, (-.79, -.83, 1.195)), (284, (-.55, -1.15, 1.24)), (304, (.45, -1.75, 1.18)), (324, (.75, -1.90, 1.08)), (350, (-4.0, -2.0, 1.10))]
AIM = [(1, (.4, -.9, .66)), (50, (.6, -.6, .74)), (90, (-3, .9, 1.35)), (120, (-5, 4.0, 2.5)), (160, (-5, 4.0, 2.4)), (180, (-3.0, 2.8, 1.8)), (194, (-.6, .4, 1.2)), (210, (-.15, -.32, .85)),
       (222, (-.12, -.325, .74)), (264, (-.125, -.32, .705)), (282, (-.78, -.43, .90)), (322, (-12, -1.2, 1.0)), (346, (-20, -.6, 1.3)), (400, (-40, 1.0, 2.0))]
WPOS = [(308, (59.5, -6.9, 1.1)), (330, (49.5, -7.0, 1.08)), (350, (37.4, -7.1, 1.15)), (372, (21.6, -7.6, 1.4)), (392, (7.4, -8.7, 1.62)), (411, (-1.3, -9.5, 1.75)), (430, (-1.9, -9.3, 1.7)), (456, (-1.4, -7.4, 1.6)), (482, (-1.05, -.8, 1.72)), (500, (-.95, 5.0, 2.1)),
        (524, (-.95, 12.3, 2.5)), (545, (-1.12, 16.9, 2.75)), (556, (-1.3, 16.9, 2.6)), (580, (-1.92, 12.0, 1.72)), (603, (-2.2, 9.5, 1.35)), (N, (-2.2, 9.5, 1.35))]
WAIM = [(340, (-2.0, 0, 3.4)), (384, (-2.0, 0, 3.8)), (412, (-2.0, 0, 4.15)), (440, (-2.0, 0, 4.1)), (N, (-2.0, 0, 4.1))]

def ang(p, t, base):
    d = Vector(t)-Vector(p); y = math.degrees(math.atan2(d.y, d.x))
    while y < base: y += 360
    while y >= base+360: y -= 360
    return y, math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
def trap(a, b, x, q=.28):
    t = min(1, max(0, (x-a)/(b-a))); v = 1/(1-q)
    return v*t*t/(2*q) if t < q else (1-v*(1-t)**2/(2*q) if t > 1-q else v*(t-q/2))
POS, AI = [], []
AK = [(k, *ang(car(k)[0]+K.spline(OFF, k), car(k)[0]+Vector(dict(AIM)[k]), 0)) for k in (222, 264, 282, 322, 346)]
for f in range(0, N+2):
    c, hd, _, _ = car(f); w = smooth(316, 352, f)
    p = (c+K.spline(OFF, f))*(1-w)+K.spline(WPOS, f)*w; POS.append((f, tuple(p)))
    y0, e0 = ang(p, c+K.spline(AIM, f), 0)
    if 264 <= f <= 322: q_ = K.spline([(k, (a_, b_, 0)) for k, a_, b_ in AK], f); m_ = smooth(292, 322, f); y0 = q_[0]*(1-m_)+y0*m_; e0 = q_[1]*(1-m_)+e0*m_
    y1, e1 = ang(p, K.spline(WAIM, f), 0)
    nose = c+Vector((math.cos(hd), math.sin(hd), 0))*1.2+Vector((0, 0, .85)); low = Vector((-.1, 8.0, .05)); g = smooth(496, 540, f)*(1-smooth(556, 596, f)); e = smooth(540, 596, f)
    tg = nose*(1-e)+Vector((0, .6, .85))*e; tg = tg*(1-g*.8)+low*g*.8; y2, e2 = ang(p, tg, -200)
    a, b = trap(336, 408, f), trap(405, 478, f)
    y = y0+(y1-y0)*a; el = e0+(e1-e0)*a; y += (y2-y)*b; el += (e2-el)*b; y, el = math.radians(y), math.radians(el)
    L_ = 9.17 if f > 500 else 6.0 if f > 384 else max(1.0, (c+K.spline(AIM, f)-p).length)
    AI.append((f, tuple(p+Vector((math.cos(y)*math.cos(el), math.sin(y)*math.cos(el), math.sin(el)))*L_)))
LENS = [(1, 40), (92, 35), (185, 37), (206, 42), (220, 52), (232, 66), (264, 76), (284, 46), (304, 34), (350, 34), (404, 32), (436, 33), (470, 35), (510, 32), (548, 29), (584, 35), (N, 35)]

for f in range(0, N+2):
    a = lerp([(1, 1.0), (150, .9), (204, .6), (222, .14), (282, .16), (304, .8), (360, 1.0), (430, .45), (585, .5), (603, 0), (N, 0)], f)
    n = lambda k, sp: noise.noise(Vector((f*sp, 41.7+k*13.1, k*3.7)))+.5*noise.noise(Vector((f*sp*2.9, 9.1+k*5.9, 40+k)))
    p, t = Vector(POS[f][1]), Vector(AI[f][1]); L = (t-p).length
    p += Vector((n(0, .05), n(1, .047), n(2, .061)))*.012*a
    t += Vector((n(3, .055), n(4, .05), n(5, .063)))*.0055*a*L
    p.z = max(.24, p.z); POS[f] = (f, tuple(p)); AI[f] = (f, tuple(t))
FOCUS = [(1, 3.6), (92, 7.0), (138, 9.0), (184, 6.0), (206, 1.9), (220, 1.10), (232, 1.0), (264, .97), (278, 1.0), (302, 5.5), (346, 14), (380, 16), (404, 10.6), (436, 9.6), (462, 9.0), (500, 11.0), (545, 11.0), (580, 9.0), (596, 6.3), (N, 6.3)]
cam = K.camera(N, POS, AI, LENS, focus=[(f, lerp(FOCUS, f)) for f in range(0, N+2)], fstop=2.8, shake=(0, 0), name='CAM_TAKE')
cam.data.clip_start = .03
for f, v in ((0, 2.8), (200, 2.8), (224, 5.6), (264, 5.6), (278, 5.0), (302, 2.8), (N, 2.8)): cam.data.dof.aperture_fstop = v; cam.data.dof.keyframe_insert('aperture_fstop', frame=f)

def show(objs, a=None, b=None):
    """render script"""
    for o in objs:
        for f, v in [(0, a is not None and a > 0)]+([(a, False)] if a else [])+([(b, True)] if b else []):
            o.hide_render = v; o.keyframe_insert('hide_render', frame=f)
def objs(*names): return [o for n in names if n in D.collections for o in D.collections[n].all_objects if not o.hide_render]
show(objs('办公室', '铁皮棚', '散件', '报废车', '压扁的车摞', '盖雨布的车', '压车机', '待装集装箱', '灯_棚', '灯_办公室', '灯_院子'), a=352)
show([o for o in objs('灯_远景') if o not in plamps], b=470)
show(objs('码头'), b=520)
show(far, b=470)

def dim(name, keys):
    l = D.objects[name].data; e = l.energy; o = D.objects[name]
    for f, v in keys: l.energy = e*v; l.keyframe_insert('energy', frame=f)
for n in ('招牌灯0', '招牌灯1', '招牌灯2'):
    d = {'0': 0, '1': 4, '2': 2}[n[-1]]
    dim(n, [(366+d, .0), (367+d, .3), (369+d, .3), (370+d, .05), (374+d, .05), (375+d, .4), (378+d, .1), (380+d, .38), (N, .38)])
D.objects['路灯44'].data.energy = 90
for o in D.collections['灯_院子'].objects:
    if o.type == 'LIGHT' and not o.name.startswith('探照灯D'): o.data.energy *= .14
sl_ = D.lights.new('车灯扫招牌', 'SPOT'); sl_.spot_size = math.radians(17); sl_.spot_blend = .9; sl_.color = (1, .87, .68); sl_.shadow_soft_size = .1
sw = D.objects.new('车灯扫招牌', sl_); root_col.objects.link(sw); sw.rotation_mode = 'QUATERNION'
for f in range(340, 482):
    p = car(f)[0]+Vector((-2.7, 0, .75)); w_ = smooth(420, 446, f)
    t = Vector((lerp([(340, 16), (384, -2.0)], f), 0, lerp([(340, 1.2), (366, 3.4), (384, 5.75), (430, 5.6)], f)))*(1-w_)+Vector((p.x-3.2, 0, 1.3))*w_
    sw.location = p; sw.rotation_quaternion = (t-p).to_track_quat('-Z', 'Y'); sw.keyframe_insert('location', frame=f); sw.keyframe_insert('rotation_quaternion', frame=f)
for f, v in ((340, 0), (356, 3200), (424, 2600), (446, 800), (466, 800), (480, 0)): sl_.energy = v; sl_.keyframe_insert('energy', frame=f)
spot = D.lights.new('恶犬牌灯', 'AREA'); spot.energy = 14; spot.size = .3; spot.color = (1, .9, .75)
so = D.objects.new('恶犬牌灯', spot); root_col.objects.link(so); so.location = (-3.3, -1.5, 3.4); so.rotation_euler = (Vector((-3.66, 0, 1.6))-so.location).to_track_quat('-Z', 'Y').to_euler()
for m in D.materials:
    if m.name == 'LED亮':
        for n in m.node_tree.nodes:
            if n.type in ('BSDF_PRINCIPLED', 'EMISSION'): n.inputs['Emission Strength' if n.type == 'BSDF_PRINCIPLED' else 'Strength'].default_value = 30

rest = D.collections.new('车外受光'); inc = D.collections['LINCOLN_INT']
for l in plamps:
    l.light_linking.receiver_collection = rest
rest.children.link(inc); rest.collection_children[0].light_linking.link_state = 'EXCLUDE'
e_ = blit.data.energy
for f, v in ((206, 0), (218, 1), (268, 1), (288, 0)): blit.data.energy = e_*v; blit.data.keyframe_insert('energy', frame=f)

rim = K.area('勾边', (-2.8, 5.0, 3.6), (0, .5, .8), (1.6, .8), 60, (1, .62, .3), R)
for f, e in ((1, 90), (110, 60), (150, 0), (300, 0), (330, 45), (480, 45), (540, 90), (N, 90)): rim.data.energy = e; rim.data.keyframe_insert('energy', frame=f)

gate_rim = K.area('门口侧后灯', (3.6, -6.5, 4.4), (0, .2, 1.0), (.5, .5), 0, (1, .70, .42))
gate_rim.visible_camera = False
for f, e in ((470, 0), (515, 220), (N, 220)): gate_rim.data.energy = e; gate_rim.data.keyframe_insert('energy', frame=f)

for n in ('INT_DOOR_FL_SEAL', 'L_窗框_FL'):
    o_ = D.objects.get(n)
    if o_: m_ = o_.modifiers.new('细分', 'SUBSURF'); m_.levels = 1; m_.render_levels = 1

for i, o in enumerate(sorted((o for o in D.collections['盖雨布的车'].objects if o.type == 'EMPTY'), key=lambda o: o.name)):
    q = random.Random(f'车{i}'); o.matrix_world = Matrix.Translation(o.matrix_world.translation+Vector((q.uniform(-.25, .25), q.uniform(-.2, 1.3), 0))) @ Matrix.Rotation(math.radians(q.choice((-1, 1))*q.uniform(3, 11)), 4, 'Z') @ o.matrix_world.to_3x3().to_4x4()
for m in D.materials:
    if m.name.startswith('红灯'):
        for nd_ in m.node_tree.nodes:
            if nd_.type in ('BSDF_PRINCIPLED', 'EMISSION'):
                so_ = nd_.inputs['Emission Strength' if nd_.type == 'BSDF_PRINCIPLED' else 'Strength']; e0_ = so_.default_value
                for f in range(300, 520, 6): so_.default_value = e0_*(.12+1.6*max(0, math.sin(f*2*math.pi/48))**2); so_.keyframe_insert('default_value', frame=f)
dg_ = D.objects['牌_内有恶犬']; dg_.rotation_mode = 'XYZ'; r0_ = dg_.rotation_euler.copy()
for f in range(380, 490, 2): dg_.rotation_euler = (r0_.x, r0_.y+math.radians(2.2*math.sin(f*.21)+1.2*math.sin(f*.37)), r0_.z); dg_.keyframe_insert('rotation_euler', frame=f)

TK = D.objects.new('货柜车', None); root_col.objects.link(TK); truck = []
TK.rotation_euler = (0, 0, 0)
box0 = [o for o in D.collections['待装集装箱'].objects if o.name.startswith('装车箱')]
hold = D.objects.new('货柜', None); root_col.objects.link(hold); hold.parent = TK; hold.location = (-9.2, 0, 1.25); hold.rotation_euler = (0, 0, math.pi/2)
for o in box0:
    c = o.copy(); root_col.objects.link(c); c.parent = hold; c.matrix_basis = Matrix.Translation((-15.6, -33, 0)) @ o.matrix_world; truck.append(c)
dk = principled('卡车漆', (.10, .018, .014), .35, 0, .6); bk2 = principled('卡车黑', (.02, .02, .02), .6); chm = principled('卡车铬', (.6, .6, .6), .22, 1)
truck += [soft(boxes('驾驶室', [((-1.4, 0, 2.1), (2.3, 2.35, 2.5)), ((.45, 0, 1.55), (1.7, 1.55, 1.25)), ((-2.3, 0, 3.2), (.9, 2.3, 1.2))], dk, TK), .12),
          boxes('底盘车架', [((-8.2, 0, 1.0), (14.5, 1.0, .35)), ((1.45, 0, .62), (.35, 2.4, .4)), ((-15.2, 0, .75), (.12, 2.3, .5))], bk2, TK), boxes('水箱罩', [((1.32, 0, 1.55), (.08, 1.2, 1.1))]+[((-2.75, q, 2.9), (.16, .16, 3.0)) for q in (-1.15, 1.15)], chm, TK)]
wv_, wf = [], []
for x in (.6, -2.6, -3.9, -13.0, -14.3):
    for y in (-1.05, 1.05):
        n0 = len(wv_); wv_ += [(x+.5*math.cos(2*math.pi*k/24), y+q, .5+.5*math.sin(2*math.pi*k/24)) for q in (-.17, .17) for k in range(24)]
        wf += [(n0+k, n0+(k+1) % 24, n0+24+(k+1) % 24, n0+24+k) for k in range(24)]+[tuple(n0+k for k in range(24)), tuple(n0+24+k for k in range(24))]
truck.append(mesh('卡车轮', wv_, wf, bk2, TK))
truck += [boxes('卡车大灯', [((1.36, q, 1.12), (.06, .26, .17)) for q in (-.88, .88)], emis('卡车大灯亮', (1, .86, .62), 90), TK),
          boxes('示廓灯', [((-1.0, q, 3.42), (.1, .12, .05)) for q in (-.9, -.45, 0, .45, .9)]+[((-3.2-2.9*k, q, 1.3), (.12, .04, .06)) for k in range(5) for q in (-1.24, 1.24)], emis('示廓亮', (1, .38, .04), 30), TK),
          boxes('卡车尾灯', [((-15.32, q, .85), (.05, .3, .12)) for q in (-.95, .95)], emis('卡车尾亮', (1, .02, .01), 22), TK)]
for q in (-.88, .88):
    l = D.lights.new('卡车近光', 'SPOT'); l.energy = 5200; l.color = (1, .84, .60); l.spot_size = math.radians(64); l.spot_blend = .6; l.shadow_soft_size = .09
    o = D.objects.new('卡车近光', l); root_col.objects.link(o); o.parent = TK; o.location = (1.5, q, 1.12); o.rotation_euler = (math.pi/2-math.radians(4), 0, -math.pi/2); truck.append(o)
for f in range(270, 401): TK.location = (POS[337][1][0]+13.5/30*(f-337), -10.6, .02*noise.noise(Vector((f*.12, 5, 1)))); TK.keyframe_insert('location', frame=f)
show(truck, a=272, b=398)

class G:
    """render script"""
    def __init__(s, name):
        s.g = D.node_groups.new(name, 'GeometryNodeTree'); s.g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        s.out = s.g.nodes.new('NodeGroupOutput'); s.t = s.n('GeometryNodeInputSceneTime').outputs['Frame']; s.idx = s.n('GeometryNodeInputIndex').outputs[0]; s.sd = 0
    def n(s, k, **kw):
        o = s.g.nodes.new(k)
        for a, b in kw.items(): setattr(o, a, b)
        return o
    def put(s, sock, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.g.links.new(v, sock)
        else: sock.default_value = v
    def m(s, op, *a):
        o = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate(a): s.put(o.inputs[i], v)
        return o.outputs[0]
    def v(s, op, *a):
        o = s.n('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate(a): s.put(o.inputs[3 if op == 'SCALE' and i == 1 else i], v)
        return o.outputs[0]
    def r(s, lo, hi, id=None):
        s.sd += 1; vec = hasattr(lo, '__len__'); o = s.n('FunctionNodeRandomValue', data_type='FLOAT_VECTOR' if vec else 'FLOAT')
        i = [q for q in o.inputs if q.enabled]; i[0].default_value = lo; i[1].default_value = hi
        for q in i:
            if q.name == 'ID': s.put(q, id if id is not None else s.idx)
            if q.name == 'Seed': q.default_value = s.sd
        return [q for q in o.outputs if q.enabled][0]
    def xyz(s, x, y, z):
        o = s.n('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)): s.put(o.inputs[i], v)
        return o.outputs[0]
    def finish(s, name, count, pos, scale, mat, parent=None, rot=None):
        p = s.n('GeometryNodePoints'); p.inputs['Count'].default_value = count; s.put(p.inputs['Position'], pos)
        ic = s.n('GeometryNodeMeshIcoSphere'); ic.inputs['Subdivisions'].default_value = 1; ic.inputs['Radius'].default_value = 1
        sm = s.n('GeometryNodeSetMaterial'); s.g.links.new(ic.outputs[0], sm.inputs[0]); sm.inputs['Material'].default_value = mat
        io = s.n('GeometryNodeInstanceOnPoints'); s.g.links.new(p.outputs[0], io.inputs['Points']); s.g.links.new(sm.outputs[0], io.inputs['Instance']); s.put(io.inputs['Scale'], scale)
        s.g.links.new(io.outputs[0], s.out.inputs[0])
        o = D.objects.new(name, D.meshes.new(name)); root_col.objects.link(o); o.parent = parent; md = o.modifiers.new('GN', 'NODES'); md.node_group = s.g; return o, md

def spray():
    g = G('溅泥水'); s1 = g.g.interface.new_socket('Speed', in_out='INPUT', socket_type='NodeSocketFloat'); gi = g.n('NodeGroupInput'); sp = gi.outputs['Speed']
    LIFE = 17.0
    ph = g.m('ADD', g.m('DIVIDE', g.t, LIFE), g.r(0, 1)); cyc = g.m('FLOOR', ph); u = g.m('SUBTRACT', ph, cyc); tau = g.m('MULTIPLY', u, LIFE/30)
    id = g.n('ShaderNodeMath', operation='MULTIPLY_ADD'); g.put(id.inputs[0], cyc); id.inputs[1].default_value = 7919; g.put(id.inputs[2], g.idx); id = id.outputs[0]
    sx = g.m('SUBTRACT', g.m('MULTIPLY', g.m('GREATER_THAN', g.r(0, 1, id), .5), 2), 1)
    rear = g.m('GREATER_THAN', g.r(0, 1, id), .38)
    y0 = g.m('ADD', g.m('MULTIPLY', rear, 3.07), -1.72)
    q = g.r(0, 1, id); pw = g.m('POWER', q, 2.2)
    k = g.m('DIVIDE', sp, 15)
    vx = g.m('MULTIPLY', g.m('MULTIPLY', sx, g.m('ADD', .25, g.m('MULTIPLY', pw, 2.6))), k)
    vz = g.m('MULTIPLY', g.m('ADD', .5, g.m('MULTIPLY', g.r(0, 1, id), 3.1)), k)
    vy = g.m('MULTIPLY', sp, g.r(.35, .95, id))
    x = g.m('ADD', g.m('MULTIPLY', sx, g.r(.74, .93, id)), g.m('MULTIPLY', vx, tau))
    y = g.m('ADD', g.m('ADD', y0, g.r(.10, .34, id)), g.m('MULTIPLY', vy, tau))
    z = g.m('ADD', g.r(.03, .22, id), g.m('SUBTRACT', g.m('MULTIPLY', vz, tau), g.m('MULTIPLY', 4.9, g.m('MULTIPLY', tau, tau))))
    big = g.m('ADD', .0022, g.m('MULTIPLY', g.m('POWER', g.r(0, 1, id), 7), .013))
    env = g.m('MULTIPLY', g.m('SMOOTH_MIN', g.m('MULTIPLY', u, 12), g.m('MULTIPLY', g.m('SUBTRACT', 1, u), 4), 0), g.m('GREATER_THAN', z, .004))
    env = g.m('MINIMUM', env, 1); sc = g.m('MULTIPLY', g.m('MULTIPLY', big, env), g.m('MINIMUM', g.m('MULTIPLY', k, 1.5), 1))
    mud = principled('泥水', (.055, .05, .045), .12)
    o, md = g.finish('溅泥水', 5200, g.xyz(x, y, z), g.xyz(sc, g.m('MULTIPLY', sc, 1.7), sc), mud, R)
    for f in range(0, N+2, 3):
        getattr(md.properties.inputs, s1.identifier).value = float(vel(f)); o.keyframe_insert('modifiers["GN"].properties.inputs.%s.value' % s1.identifier, frame=f)
    return o
sprayo = spray(); show([sprayo], b=STOP-20)

def snow(name, L, count, r0, r1, seed):
    g = G(name); g.sd = seed; oi = g.n('GeometryNodeObjectInfo', transform_space='ORIGINAL'); oi.inputs[0].default_value = cam; cp = oi.outputs['Location']
    sec = g.m('DIVIDE', g.t, 30)
    vel3 = g.v('ADD', g.r((-.5, -.5, -.25), (.5, .5, .25)), (-.7, -.5, -1.15))
    ph = g.r(0, 6.28); sway = g.xyz(g.m('MULTIPLY', g.m('SINE', g.m('ADD', g.m('MULTIPLY', sec, 2.1), ph)), .10), g.m('MULTIPLY', g.m('COSINE', g.m('ADD', g.m('MULTIPLY', sec, 1.7), ph)), .10), 0)
    p = g.v('ADD', g.v('ADD', g.r((0, 0, 0), (L, L, L)), g.v('SCALE', vel3, sec)), sway)
    half = (L/2, L/2, L/2); w = g.v('SUBTRACT', g.v('WRAP', g.v('ADD', g.v('SUBTRACT', p, cp), half), (L, L, L), (0, 0, 0)), half)
    a = g.v('ABSOLUTE', w); sep = g.n('ShaderNodeSeparateXYZ'); g.put(sep.inputs[0], a); mx = g.m('MAXIMUM', g.m('MAXIMUM', sep.outputs[0], sep.outputs[1]), sep.outputs[2])
    edge = g.m('MINIMUM', 1, g.m('MULTIPLY', g.m('SUBTRACT', L/2, mx), 6/L))
    ln = g.n('ShaderNodeVectorMath', operation='LENGTH'); g.put(ln.inputs[0], w); near = g.m('MINIMUM', 1, g.m('MAXIMUM', 0, g.m('MULTIPLY', g.m('SUBTRACT', ln.outputs['Value'], .55), 2)))
    pos = g.v('ADD', w, cp); sz = g.n('ShaderNodeSeparateXYZ'); g.put(sz.inputs[0], pos)
    s = g.m('MULTIPLY', g.m('MULTIPLY', g.m('MULTIPLY', g.r(r0, r1), edge), near), g.m('GREATER_THAN', sz.outputs[2], .02))
    return g.finish(name, count, pos, g.xyz(s, s, g.m('MULTIPLY', s, .6)), D.materials['雪花'])[0]
snows = [snow('雪_近', 9.0, 2600, .0014, .0034, 100), snow('雪_远', 34.0, 9000, .003, .0075, 200)]
old = D.objects.get('飘雪')
if old: old.hide_render = True

for f, v in ((0, False), (204, True), (296, False)): snows[0].hide_render = v; snows[0].keyframe_insert('hide_render', frame=f)
S.frame_set(1)

def grime(m):
    o_ = [n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output][0]; old_ = o_.inputs[0].links[0].from_socket
    h = SH(m); tc = h.N.new('ShaderNodeTexCoord'); tc.object = BODY; q = h.N.new('ShaderNodeSeparateXYZ'); h.L.new(tc.outputs['Object'], q.inputs[0]); h.P = tc.outputs['Object']; y_, z_ = q.outputs[1], q.outputs[2]
    a_ = h.nz(3.2, 5, (1, .35, 1)); st_ = h.nz(9, 5, (1, .12, 1.6), .7); fi = h.nz(70, 4, rough=.75)
    beh = h.mt('MAXIMUM', h.mt('MULTIPLY', h.rng(y_, -1.35, -1.15), h.rng(y_, -.1, -1.0)), h.mt('MULTIPLY', h.rng(y_, 1.65, 1.85), h.rng(y_, 2.9, 2.0)))
    top = h.mt('ADD', h.mt('ADD', .40, h.mt('MULTIPLY', beh, .26)), h.mt('MULTIPLY', h.mt('SUBTRACT', a_, .5), .34)); d = h.mt('SUBTRACT', top, z_)
    mud = h.mt('MULTIPLY', h.rng(h.mt('ADD', d, h.mt('MULTIPLY', h.mt('SUBTRACT', st_, .5), .30)), -.04, .26), h.rng(h.mt('ADD', fi, h.mt('MULTIPLY', d, 1.1)), .40, .62))
    salt = h.mt('MULTIPLY', h.mt('MULTIPLY', h.rng(d, -.30, .02), h.rng(h.mt('ADD', fi, h.mt('MULTIPLY', st_, .5)), .60, .95)), .55)
    s1 = h.mixs(salt, old_, h.bsdf((.40, .385, .36), .85)); h.L.new(h.mixs(h.mt('MULTIPLY', mud, .90), s1, h.bsdf(h.mixc(fi, (.055, .047, .039), (.17, .15, .125)), .86, h.bump(fi, .002, .7))), o_.inputs[0])
for m in {sl.material for n in ('LINCOLN',) for o in D.collections[n].all_objects if o.type == 'MESH' for sl in o.material_slots if sl.material and '漆' in sl.material.name}: grime(m)

import look
CARM = {sl.material.name for n in ('LINCOLN', 'LINCOLN_INT') for o in D.collections[n].all_objects if o.type == 'MESH' for sl in o.material_slots if sl.material}
look.wear(.8, skip=(*CARM, '监狱混凝土', '黑泥', '地面', '院子地', '院子泥地', '窗水', '泥水', '织带', '光柱', '图_', '远地'))

for f, v in ((436, .40), (448, .18), (480, .18), (494, .40)): S.render.motion_blur_shutter = v; S.keyframe_insert('render.motion_blur_shutter', frame=f)

T.narr('离监狱不到1公里，有一家废车场。', 390, 483)
T.finish(cam)
