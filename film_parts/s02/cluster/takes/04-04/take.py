"""render script"""
import bpy, os, sys, math, random, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import s04_common as K, s04_coat, s04_table as TB
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'lib')); import look
from mathutils import Vector, Matrix, Euler, Quaternion, noise
V = Vector; T = '04-04'; D = bpy.data; SC = bpy.context.scene; S5 = K.smooth
K.begin(T, smoke=.022)
def ramp(t, a, b): return S5((t-a)/(b-a))
def pw(t, *k):
    """render script"""
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t < b: return K.lerp(x, y, S5((t-a)/(b-a)))
    return k[-1][1]

def warm(t): return pw(t, (0, 0), (5.5, .12), (10.8, .3), (16.6, 1), (18.2, .95), (19.6, .5), (25, .42))
def hum(t): return K.lerp(1, .62, warm(t))*(1-.3*math.exp(-((t-17.95)/.05)**2))
spP, spC = K.mood(T, level=.03, paul=.45, centre=.9, wobble=hum)
spC.data.spot_size = math.radians(47); spC.data.spot_blend = .16; spC.data.shadow_soft_size = .035
eP, eC = spP.data.energy, spC.data.energy
def mix(a, b, u): return tuple(K.lerp(x, y, u) for x, y in zip(a, b))
K.bake(spC.data, 'energy', lambda t: eC*K.lerp(.8, 1.25, warm(t)), 0, 25, 6); K.bake(spC.data, 'color', lambda t: mix((.93, .95, 1.), (1, .66, .34), warm(t)), 0, 25, 6)
K.bake(spP.data, 'energy', lambda t: eP*K.lerp(.30, .55, warm(t)), 0, 25, 6); K.bake(spP.data, 'color', lambda t: mix((1, .86, .66), (1, .66, .36), warm(t)), 0, 25, 6)

def curves(idb):
    a = idb.animation_data and idb.animation_data.action
    return [c for l in a.layers for st in l.strips for b in st.channelbags if b.slot_handle == idb.animation_data.action_slot.handle for c in b.fcurves] if a else []
def link(o): SC.collection.objects.link(o); return o
def mesh(name, v, f, m, smooth=True):
    me = D.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.materials.append(m); me.update()
    if smooth: me.shade_smooth()
    return link(D.objects.new(name, me))
def tube(name, pts, r, m, res=6):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; c.resolution_u = res; c.use_fill_caps = True
    s = c.splines.new('NURBS'); s.points.add(len(pts)-1); s.use_endpoint_u = True; s.order_u = min(4, len(pts))
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(m); return link(D.objects.new(name, c))

X = s04_coat.build(); C = X['C']
ch2 = D.objects['椅子_Paul_2']; ch2.location = (-.52, 2.62, 0)
felt = D.objects['牌桌_Paul_绒布']; FZ = max((felt.matrix_world @ V(b)).z for b in felt.bound_box)

IOR, POW, R1 = 1.6, -4., .25
R2 = 1/(1/R1-POW/(IOR-1)); HALF = .0345
SUBJ = C+V((0, 0, .66)); G0 = V((.30, 3.30, 1.13)); DIR = (SUBJ-G0).normalized(); LEFT = DIR.cross(V((0, 0, 1))).normalized()*-1; UP = LEFT.cross(DIR)*-1
if UP.z < 0: UP = -UP
def glass_mat():
    """render script"""
    m = D.materials.new('spectacle_lens'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    def vm(op, a, b=None):
        n = N('ShaderNodeVectorMath'); n.operation = op; L(a, n.inputs[0])
        if b is not None: L(b, n.inputs[1])
        return n
    def mth(op, a, b=0.):
        n = N('ShaderNodeMath'); n.operation = op
        for q, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[q].default_value = x
            else: L(x, n.inputs[q])
        return n.outputs[0]
    P = N('ShaderNodeTexCoord').outputs['Object']; eye_ = N('ShaderNodeCombineXYZ'); eye_.name = 'EYE'; q = N('ShaderNodeSeparateXYZ'); L(P, q.inputs[0]); d = N('ShaderNodeSeparateXYZ'); L(vm('SUBTRACT', P, eye_.outputs[0]).outputs[0], d.inputs[0])
    px = mth('SUBTRACT', q.outputs[0], mth('MULTIPLY', mth('SIGN', q.outputs[0]), HALF)); o_ = N('ShaderNodeCombineXYZ'); o_.inputs[2].default_value = 1; o_.name = 'SLOPE'
    L(mth('ADD', mth('DIVIDE', d.outputs[0], d.outputs[2]), mth('MULTIPLY', px, -POW)), o_.inputs[0]); L(mth('ADD', mth('DIVIDE', d.outputs[1], d.outputs[2]), mth('MULTIPLY', q.outputs[1], -POW)), o_.inputs[1])
    w = N('ShaderNodeVectorTransform'); w.vector_type = 'VECTOR'; w.convert_from = 'OBJECT'; w.convert_to = 'WORLD'; L(o_.outputs[0], w.inputs[0]); rp = N('ShaderNodeBsdfRayPortal'); rp.inputs['Color'].default_value = (.95, .965, .955, 1); L(vm('NORMALIZE', w.outputs[0]).outputs[0], rp.inputs['Direction'])
    gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0; fr = N('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.45; face = N('ShaderNodeMixShader'); L(fr.outputs[0], face.inputs[0]); v_ = N('ShaderNodeMixShader'); v_.name = 'VEIL'; v_.inputs[0].default_value = 0; dv = N('ShaderNodeBsdfTranslucent'); dv.inputs[0].default_value = (.8, .8, .8, 1); L(rp.outputs[0], v_.inputs[1]); L(dv.outputs[0], v_.inputs[2]); L(v_.outputs[0], face.inputs[1]); L(gl.outputs[0], face.inputs[2])
    g = N('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value = IOR; g.inputs['Roughness'].default_value = 0; g.inputs['Color'].default_value = (.93, .96, .94, 1); ge = N('ShaderNodeNewGeometry'); clr = N('ShaderNodeBsdfTransparent'); lp = N('ShaderNodeLightPath')
    nl = N('ShaderNodeVectorTransform'); nl.vector_type = 'NORMAL'; nl.convert_from = 'WORLD'; nl.convert_to = 'OBJECT'; L(ge.outputs['Normal'], nl.inputs[0]); nz_ = N('ShaderNodeSeparateXYZ'); L(nl.outputs[0], nz_.inputs[0]); flat = mth('GREATER_THAN', mth('ABSOLUTE', nz_.outputs[2]), .6)
    a = N('ShaderNodeMixShader'); L(flat, a.inputs[0]); L(g.outputs[0], a.inputs[1]); L(face.outputs[0], a.inputs[2])
    b = N('ShaderNodeMixShader'); L(mth('MAXIMUM', mth('MULTIPLY', ge.outputs['Backfacing'], flat), mth('SUBTRACT', 1., lp.outputs['Is Camera Ray'])), b.inputs[0]); L(a.outputs[0], b.inputs[1]); L(clr.outputs[0], b.inputs[2]); o = N('ShaderNodeOutputMaterial'); L(b.outputs[0], o.inputs[0]); return m
LENS_M = {s: glass_mat() for s in (-1, 1)}; steel = K.mat('spectacle_steel', (.72, .70, .66), .22, 1., bump=.05, bump_scale=900); pad = K.mat('nose_pad', (.8, .78, .7), .25, transmission=.7); tip_m = K.mat('temple_tip', (.05, .035, .03), .35, coat=.4)
frame = link(D.objects.new('GLASSES', None)); frame.empty_display_size = .02; frame.rotation_mode = 'QUATERNION'

def basis(left, up, away): return Matrix((left, up, away)).transposed()
def outline(a, s):
    c, n = math.cos(a), math.sin(a); r = (abs(c/.0275)**2.7+abs(n/.0195)**2.7)**(-1/2.7); return r*c, r*n+(.0012*s*c)
def lens(s):
    NR, NA = 26, 96; v = []; f = []
    for face in (0, 1):
        off = len(v)
        for i in range(NR+1):
            for j in range(NA):
                x, y = outline(2*math.pi*j/NA, s); q = max(i, .02)/NR; x *= q; y *= q; rr = x*x+y*y

                z = .0008-(R1-math.sqrt(R1*R1-rr)) if face == 0 else -.0008-(R2-math.sqrt(R2*R2-rr))
                v.append((x+s*HALF, y, z))
        for i in range(NR):
            for j in range(NA):
                a, b, c, d = off+i*NA+j, off+i*NA+(j+1) % NA, off+(i+1)*NA+(j+1) % NA, off+(i+1)*NA+j
                f.append((d, c, b, a) if face == 0 else (a, b, c, d))
        f.append(tuple(off+j for j in range(NA)) if face == 0 else tuple(off+j for j in reversed(range(NA))))
    rim0, rim1 = NR*NA, (NR+1)*NA+NR*NA; n0 = len(v); v += [v[rim0+j] for j in range(NA)]+[v[rim1+j] for j in range(NA)]
    f += [(n0+j, n0+NA+j, n0+NA+(j+1) % NA, n0+(j+1) % NA) for j in range(NA)]
    o = mesh('lens', v, f, LENS_M[s]); o.parent = frame; return o
def check(o):
    if o.data.polygons[26*96//2].normal.z < 0: o.data.flip_normals()
LENS = {s: lens(s) for s in (-1, 1)}
for o in LENS.values(): check(o)
HINGE = {}
for s in (-1, 1): h = HINGE[s] = link(D.objects.new('hinge_%d' % s, None)); h.empty_display_size = .01; h.parent = frame; h.location = (s*.0695, .006, -.0165-(.0032 if s > 0 else 0))
def TEMP(s, name, pts, r, m): o = tube(name, [V(p)-V((s*.0695, .006, -.0165)) for p in pts], r, m); o['temple'] = s; return o
bits = [tube('bridge', [(-.0105, .004, -.001), (-.007, .0075, .002), (0, .0095, .0035), (.007, .0075, .002), (.0105, .004, -.001)], .0009, steel)]
for s in (-1, 1):
    bits += [tube('screw', [(s*.0098, .0040, -.0062), (s*.0098, .0040, .0022)], .0013, steel), tube('screw', [(s*.0585, .0060, -.0085), (s*.0585, .0060, .0016)], .0013, steel),
             tube('endpiece', [(s*.0585, .006, -.0082), (s*.064, .0062, -.0088), (s*.0685, .0062, -.0105), (s*.0695, .006, -.016)], .0011, steel),
             tube('hinge', [(s*.0695, .0035, -.0165), (s*.0695, .0085, -.0165)], .0016, steel),
             TEMP(s, 'temple', [(s*.0695, .006, -.0165), (s*.071, .0045, -.05), (s*.070, -.001, -.085), (s*.067, -.009, -.112)], .0008, steel),
             TEMP(s, 'temple_tip', [(s*.0675, -.0075, -.106), (s*.066, -.014, -.121), (s*.063, -.024, -.134), (s*.060, -.030, -.141)], .0016, tip_m),
             tube('pad_arm', [(s*.0100, .0035, -.0058), (s*.0085, .001, -.0095), (s*.0088, -.003, -.0105)], .0005, steel)]
    p = mesh('pad', [(s*.0088+.0014*math.sin(b)*math.cos(a), -.004+.0058*math.cos(b), -.0108+.0030*math.sin(b)*math.sin(a)) for b in [math.pi*i/8 for i in range(9)] for a in [2*math.pi*j/12 for j in range(12)]],
             [(i*12+j, i*12+(j+1) % 12, i*12+12+(j+1) % 12, i*12+12+j) for i in range(8) for j in range(12)], pad); bits.append(p)
for o in bits: o.parent = HINGE[o['temple']] if 'temple' in o else frame

def cashmere():
    m = K.mat('cashmere', (.125, .085, .058), .95); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    b.inputs['Sheen Weight'].default_value = .8; b.inputs['Sheen Roughness'].default_value = .4; b.inputs['Sheen Tint'].default_value = (1, .8, .6, 1)
    u = N('ShaderNodeUVMap'); sp = N('ShaderNodeSeparateXYZ'); L(u.outputs[0], sp.inputs[0])
    def wave(sock, k):
        a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = k; L(sock, a.inputs[0]); s = N('ShaderNodeMath'); s.operation = 'SINE'; L(a.outputs[0], s.inputs[0]); return s
    w1, w2 = wave(sp.outputs[0], 2*math.pi/.0030), wave(sp.outputs[1], 2*math.pi/.0022); ad = N('ShaderNodeMath'); L(w1.outputs[0], ad.inputs[0]); ad2 = N('ShaderNodeMath'); ad2.operation = 'MULTIPLY'; ad2.inputs[1].default_value = .4; L(w2.outputs[0], ad2.inputs[0]); L(ad2.outputs[0], ad.inputs[1])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 700; L(u.outputs[0], nz.inputs['Vector']); a3 = N('ShaderNodeMath'); L(ad.outputs[0], a3.inputs[0]); L(nz.outputs[0], a3.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22; bp.inputs['Distance'].default_value = .0008; L(a3.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
CASH = cashmere()

def rot(t):
    """render script"""
    n = lambda s, a: noise.noise(V((t*s, a, 4.4))); h = 1-ramp(t, 16.0, 16.9)
    return (h*(.5*n(.8, 1)+pw(t, (10.1, 0), (10.8, 5), (11.7, -.6), (12.4, 0))), h*(.6*n(.7, 2)), h*(.8*n(.9, 3)+pw(t, (10.3, 0), (11.0, -3.5), (12.0, .8), (12.6, 0))))
REST = V((.315, 3.425, FZ+.0197)); LAND = 17.2
B0 = basis(LEFT, UP, DIR); d1 = Matrix.Rotation(math.radians(9), 3, 'Z') @ V((0, -1, 0)); d1 = d1*math.cos(math.radians(17))-V((0, 0, 1))*math.sin(math.radians(17)); l1 = -d1.cross(V((0, 0, 1))).normalized(); u1 = d1.cross(l1)
Q0, Q1 = B0.to_quaternion(), basis(l1, u1, d1).to_quaternion()
STROKES = [(1.10, 1.75, (-.017, .004), (.016, .007)), (2.70, 3.20, (.017, -.005), (-.016, -.007)), (3.30, 3.80, (-.018, -.001), (.017, .000)), (5.30, 5.75, (.016, .012), (-.014, .0125)), (5.85, 6.35, (-.017, .005), (.018, .012)),
           (8.10, 8.50, (-.017, -.0125), (.015, -.013)), (8.60, 9.00, (.019, -.008), (.019, .009)), (9.10, 9.50, (-.019, .009), (-.020, -.008)), (9.55, 9.95, (-.012, .000), (.014, -.004))]
PADK = [(0, (-.010, -.058)), (.65, (-.014, -.040))]
for i, (a, b, p, q) in enumerate(STROKES):
    PADK += [(a, p), (b, q)]; nxt = STROKES[i+1][0] if i+1 < len(STROKES) else 99
    if nxt-b > .5: PADK += [(b+.28, (q[0]*.7, -.043)), (min(nxt-.28, b+2), (.0, -.047))]
PADK += [(11.2, (-.02, -.14))]
def pad_at(t): return V((*(pw(t, *[(a, p[j]) for a, p in PADK]) for j in (0, 1)), 0))
def rubbing(t): return max([math.sin(math.pi*(t-a)/(b-a)) for a, b, _, _ in STROKES if a < t < b] or [0])
def pos(t):
    v = (pad_at(t+.02)-pad_at(t-.02))/.04; w = rubbing(t); n = lambda s, a: noise.noise(V((t*s, a, 8.1))); h = 1-ramp(t, 16.0, 17.0)
    p = G0+(V((n(.6, 1), n(.6, 2), n(.7, 3)))*.0022+LEFT*v.x*.012*w+UP*v.y*.010*w)*h
    u = ramp(t, 16.05, 17.12); q = p.lerp(REST+V((0, 0, .006)), u); q.y += .035*math.sin(math.pi*u); q.z += .02*math.sin(math.pi*u)
    if t > 17.12: q.z = REST.z+.006*(1-min(1, (t-17.12)/(LAND-17.12))**2)
    return q
def quat(t):
    a, b, c = rot(t); q = Q0.slerp(Q1, ramp(t, 16.05, 17.05)) @ Euler((math.radians(a), math.radians(b), math.radians(c))).to_quaternion()
    if t > LAND: e = math.exp(-9*(t-LAND)); q = q @ Euler((math.radians(1.6*e*math.sin(38*(t-LAND))), 0, math.radians(.8*e*math.sin(31*(t-LAND))))).to_quaternion()
    return q
for f in range(0, K.FRAMES[T]+2):
    t = (f-1)/30
    if t < 18.5 or f % 60 == 0:
        frame.location = pos(t); frame.rotation_quaternion = quat(t); frame.keyframe_insert('location', frame=f); frame.keyframe_insert('rotation_quaternion', frame=f)
for s, a, b in ((1, 16.28, 16.62), (-1, 16.62, 16.98)):
    def fold(t, s=s, a=a, b=b): u = min(1, max(0, (t-a)/(b-a))); e = math.exp(-14*max(0, t-b)); return (0, s*math.radians(90)*(u*u*(3-2*u))-(s*.05*e*math.sin(60*(t-b)) if t > b else 0), 0)
    K.bake(HINGE[s], 'rotation_euler', fold, a-.05, b+.5)

def fog(m, strokes, base):
    """render script"""
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    def M(op, a, b=None, c=None, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    def R(v, a, b, c=0., d=1.):
        n = N('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L(v, n.inputs['Value'])
        for k, x in zip(('From Min', 'From Max', 'To Min', 'To Max'), (a, b, c, d)): n.inputs[k].default_value = x
        return n.outputs[0]
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0]); x, y = sp.outputs[0], sp.outputs[1]; fl = N('ShaderNodeCombineXYZ'); L(x, fl.inputs[0]); L(y, fl.inputs[1]); P = fl.outputs[0]
    def nz(scale, det=3):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det; L(P, n.inputs['Vector']); return M('SUBTRACT', n.outputs[0], .5)
    wob = M('ADD', M('MULTIPLY', nz(210), .0100), M('MULTIPLY', nz(900), .0040)); tot = 1.
    for a, b, p, q in strokes:
        px, py, bx, by = p[0]+HALF, p[1], q[0]-p[0], q[1]-p[1]; l2 = bx*bx+by*by
        prog = N('ShaderNodeValue'); so = prog.outputs[0]
        for f in range(int(K.fr(a))-1, int(K.fr(b))+2): so.default_value = S5(((f-1)/30-a)/(b-a)); so.keyframe_insert('default_value', frame=f)
        dx, dy = M('SUBTRACT', x, px), M('SUBTRACT', y, py); h = M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('ADD', M('MULTIPLY', dx, bx), M('MULTIPLY', dy, by)), l2), 0.), so)
        ex, ey = M('SUBTRACT', dx, M('MULTIPLY', h, bx)), M('SUBTRACT', dy, M('MULTIPLY', h, by)); d = M('ADD', M('SQRT', M('ADD', M('MULTIPLY', ex, ex), M('MULTIPLY', ey, ey))), wob)
        k = M('MAXIMUM', R(d, .0050, .0118), M('SUBTRACT', 1., M('MULTIPLY', so, 14.), clamp=True)); tot = M('MULTIPLY', tot, k)
    ax = M('DIVIDE', M('ABSOLUTE', M('SUBTRACT', M('ABSOLUTE', x), HALF)), .0275); ay = M('DIVIDE', M('ABSOLUTE', y), .0195); rho = M('POWER', M('ADD', M('POWER', ax, 2.4), M('POWER', ay, 2.4)), 1/2.4); rho = M('ADD', rho, M('MULTIPLY', nz(120), .55))
    dry = N('ShaderNodeValue'); dry = dry.outputs[0]
    for t_, v_ in ((0, 0.), (3, .05), (6, .14), (10.5, .28), (14, .42), (16, .52)): dry.default_value = v_; dry.keyframe_insert('default_value', frame=K.fr(t_))
    amt = M('MULTIPLY', M('SUBTRACT', M('ADD', R(rho, .40, 1.02, .50, .10), M('MULTIPLY', nz(330), .14)), dry, clamp=True), M('MULTIPLY', tot, base))

    wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'; sc = N('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L(P, sc.inputs[0]); sc.inputs['Scale'].default_value = 91733.; L(sc.outputs[0], wn.inputs['Vector']); cs = N('ShaderNodeSeparateColor'); L(wn.outputs['Color'], cs.inputs[0])
    rad = M('SQRT', M('MULTIPLY', M('LOGARITHM', M('MAXIMUM', cs.outputs[0], .0005), math.e), -2.)); ang = M('MULTIPLY', cs.outputs[1], 2*math.pi); sg = M('MULTIPLY', M('MULTIPLY', rad, amt), .30); jx, jy = M('MULTIPLY', sg, M('COSINE', ang)), M('MULTIPLY', sg, M('SINE', ang))
    for cell, gain, lo, hi in ((.00042, 1000., .02, .16), (.00105, 330., .05, .22)):
        vo = N('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.inputs['Scale'].default_value = 1/cell; L(P, vo.inputs['Vector']); o2 = N('ShaderNodeSeparateXYZ'); L(vo.outputs['Position'], o2.inputs[0]); w = M('MULTIPLY', M('MULTIPLY', R(amt, lo, hi), gain), R(vo.outputs['Distance'], .30, .55, 1., 0.))
        jx = M('ADD', jx, M('MULTIPLY', M('SUBTRACT', x, o2.outputs[0]), w)); jy = M('ADD', jy, M('MULTIPLY', M('SUBTRACT', y, o2.outputs[1]), w))
    sl = nt.nodes['SLOPE']
    for i, j_ in ((0, jx), (1, jy)): L(M('ADD', sl.inputs[i].links[0].from_socket, j_), sl.inputs[i])
    L(M('MULTIPLY', amt, .13), nt.nodes['VEIL'].inputs[0])
fog(LENS_M[1], STROKES, 1.); fog(LENS_M[-1], [], .42)

def fuzz_mat():
    m = D.materials.new('cashmere_fuzz'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new('ShaderNodeBsdfDiffuse'); a.inputs[0].default_value = (.27, .20, .145, 1); b = nt.nodes.new('ShaderNodeBsdfTranslucent'); b.inputs[0].default_value = (.33, .235, .165, 1); x = nt.nodes.new('ShaderNodeMixShader'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(a.outputs[0], x.inputs[1]); nt.links.new(b.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); return m
FUZZ = fuzz_mat()
def fibres(o, n, seed, length=.0024):
    """render script"""
    me = o.data; me.calc_loop_triangles(); R = np.random.default_rng(seed); co = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); tr = np.array([t_.vertices[:] for t_ in me.loop_triangles])
    a, b, c = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]; nn = np.cross(b-a, c-a); ar = np.linalg.norm(nn, axis=1); nn /= ar[:, None]+1e-12; i = R.choice(len(tr), n, p=ar/ar.sum()); r1, r2 = np.sqrt(R.random(n)), R.random(n)
    p = a[i]*(1-r1)[:, None]+b[i]*(r1*(1-r2))[:, None]+c[i]*(r1*r2)[:, None]; N_ = nn[i]*np.sign(R.random(n)-.5)[:, None]; tg = R.normal(0, 1, (n, 3)); tg -= N_*(tg*N_).sum(1)[:, None]; tg /= np.linalg.norm(tg, axis=1)[:, None]; bt = np.cross(N_, tg); L = length*R.gamma(2.2, .45, n); cu = R.normal(0, 1.4, n); P = np.zeros((n, 5, 3))
    for k_ in range(5):
        u = k_/4; P[:, k_] = p+N_*(.0010+L*.55*np.sin(u*1.7))[:, None]+(tg*np.cos(cu*u)[:, None]+bt*np.sin(cu*u)[:, None])*(L*u*.8)[:, None]
    h = D.hair_curves.new('fibres'); h.add_curves([5]*n); h.points.foreach_set('position', P.reshape(-1).astype(np.float32)); rad = np.tile(np.array([11e-6, 11e-6, 10e-6, 8e-6, 4e-6]), n); (h.attributes.get('radius') or h.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', rad.astype(np.float32)); h.materials.append(FUZZ)
    q = link(D.objects.new('fibres', h)); q.parent = o; return q
def pad_mesh(name, sgn, seed, hairs):
    NU, NV = 56, 96; v = []; uv = []; f = []
    def P(i, j, ph):
        q = 2*i/NU-1; u = j/NV; y = .0125-.135*u; w = .0165*math.sqrt(max(0, 1-(1-min(1, u/.13))**2))+.030*S5((u-.08)/.5); x = q*w+.004*math.sin(u*9+seed)
        z = .0042+.0095*(1-q*q)*min(1, (u/.10))*(1-.5*S5((u-.15)/.3))+.040*S5((u-.16)/.8)+(.0030*math.sin(q*7.5+u*10+seed+ph)+.0016*math.sin(q*15-u*6+seed*2+ph*1.3))*S5((u-.09)/.22)+.0009*noise.noise(V((q*4, u*22, seed)))
        return (x, y, -z if sgn > 0 else z+.001)
    for j in range(NV+1):
        for i in range(NU+1): v.append(P(i, j, 0)); uv.append((v[-1][0], v[-1][1]))
    for j in range(NV):
        for i in range(NU): a = j*(NU+1)+i; f.append((a, a+1, a+NU+2, a+NU+1))
    o = mesh(name, v, f, CASH); l = o.data.uv_layers.new(name='UVMap')
    for p in o.data.loops: l.data[p.index].uv = uv[p.vertex_index]
    fz = fibres(o, hairs, int(seed*10))
    o.shape_key_add(name='Basis')
    for n_, ph in (('a', .30), ('b', -.30)):
        k = o.shape_key_add(name=n_)
        for j in range(NV+1):
            for i in range(NU+1): k.data[j*(NU+1)+i].co = P(i, j, ph)
    for f_ in range(0, 345, 2):
        t = (f_-1)/30; vx = (pad_at(t+.03)-pad_at(t-.03)).x/.06; z = max(-1, min(1, vx*7+.35*noise.noise(V((t*1.1, seed, 0)))))
        for n_, val in (('a', max(0, z)), ('b', max(0, -z))): kb = o.data.shape_keys.key_blocks[n_]; kb.value = val; kb.keyframe_insert('value', frame=f_)
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = .0024; so.offset = 0; o.parent = frame; return o
def off(o, t):
    for q in [o]+list(o.children): q.hide_render = False; q.keyframe_insert('hide_render', frame=0); q.hide_render = True; q.keyframe_insert('hide_render', frame=int(K.fr(t)))
wipe = pad_mesh('cardigan_front', 1, .4, 26000); back = pad_mesh('cardigan_back', -1, 2.1, 5000)
for o, dy in ((wipe, 0), (back, .002)): K.bake(o, 'location', lambda t: pad_at(t)+V((HALF, dy, 0)), 0, 11.4); off(o, 11.4)
hold = [pad_mesh('cardigan_hold', 1, 3.3, 16000), pad_mesh('cardigan_hold_back', -1, 5.2, 4000)]
for o in hold: o.rotation_euler = (0, 0, .5); K.bake(o, 'location', lambda t: V((.0745+.16*ramp(t, 15.6, 16.25), -.004-.13*ramp(t, 15.55, 16.2), -.007)), 0, 16.4); off(o, 16.4)

def aside(o, d, t0, dist, turn, dur=.46):
    p0 = o.location.copy(); r0 = o.rotation_euler.z
    def u(t): x = min(1, max(0, (t-t0)/dur)); return .55*S5(x/.42)+.45*S5((x-.52)/.48)
    def rk(t): e = t-t0-dur; return .012*math.exp(-9*e)*math.sin(e*40) if e > 0 else -.03*math.sin(math.pi*min(1, max(0, (t-t0)/dur)))
    K.bake(o, 'location', lambda t: p0+d*dist*u(t)+V((0, 0, .002*math.sin(math.pi*u(t)))), t0-.1, t0+dur+.6); K.bake(o, 'rotation_euler', lambda t: (rk(t)*.6, rk(t)*.5, r0+turn*u(t)), t0-.1, t0+dur+.6)
aside(X['right'], X['out_right'], 17.95, .24, math.radians(-7)); aside(X['left'], X['out_left'], 18.45, .24, math.radians(6), .42); s04_coat.flutter(X, 18.25, .8, .8); s04_coat.flutter(X, 7.2, .35)

CB, CC = 532, 570; TB0, TC0 = (CB-1)/30, (CC-1)/30

H = V((.420, 3.270, TB.FELT)); HG = .065; RM = .0212; AZ = math.radians(10.2); TOC = V((math.cos(AZ), math.sin(AZ), 0)); RIGHT = V((-math.sin(AZ), math.cos(AZ), 0)); UZ = V((0, 0, 1))
def fr_(right, toward): return H+RIGHT*right+TOC*toward
W0 = fr_(.004, .003); wet = [(W0.x, W0.y, .0335), (*fr_(.036, .024)[:2], .0055), (*fr_(-.043, .010)[:2], .0040), (*fr_(-.031, .036)[:2], .0030)]
TB.felt_top('Paul', wet); TB.felt_fur(H, .15, 190000, wet, clear=[(H.x, H.y, .0186, .0222)]); TB.felt_fur((.345, 3.34), r=.17, n=70000, clear=[(H.x, H.y, .15)], seed=8)
TL, TT, TK, FL0, FL1 = 19.10, 19.24, 19.88, 19.10, 19.98
TILT = math.radians(5.5)
def th(t):
    a = (math.pi-TILT)*S5((t-TT)/.44); a += TILT*min(1, max(0, (t-TK+.01)/(FL1-TK)))**1.7
    hold = min(1, max(0, (t-19.02)/.1))*min(1, max(0, (TK-t)/.12)); return a+hold*(.045*S5((t-19.02)/.1)*(1-S5((t-TT)/.2))+.018*noise.noise(V((t*5, 2, 0))))
def clear(t):
    if t < TL: return 0
    q = min(1, max(0, (t-19.42)/(TK-19.42))); return .043*S5((t-TL)/.34)*(1-q)**2.5*(1+2.5*q)
def gmat(t):
    a = th(t); low = HG/2*abs(math.cos(a))+.0195*abs(math.sin(a)); z = clear(t)+low+.0004; side = HG/2*math.sin(a)*S5((t-TL)/.2)
    if t > TK-.02: side = HG/2*math.sin(math.pi-TILT)*(1-min(1, max(0, (t-TK+.01)/(FL1-TK)))**1.7)
    yaw = .4+.5*S5((t-TL)/.75); wob = noise.noise(V((t*4, 7, 0)))*.004*min(1, clear(t)/.02)
    return Matrix.Translation(H+RIGHT*(side+wob)+TOC*(.010*math.sin(math.pi*min(1, clear(t)/.043)/2))+UZ*z) @ Matrix.Rotation(a, 4, TOC) @ Matrix.Rotation(yaw, 4, 'Z')
g = link(D.objects.new('RICHIE_glass', None)); g.empty_display_size = .02; g.rotation_mode = 'QUATERNION'; glass = TB.glass((0, 0, 0), fill=.07, seed=4); glass.name = 'Richie的杯'; glass.parent = g; glass.location = (0, 0, -HG/2); glass.rotation_euler = (0, 0, 0)
lq = [0, None]
def gq(t):
    q = gmat(t).to_quaternion()
    if lq[1] and q.dot(lq[1]) < 0: q.negate()
    lq[1] = q; return q.copy()
K.bake(g, 'location', lambda t: gmat(t).translation, TC0-.2, 20.1); K.bake(g, 'rotation_quaternion', gq, TC0-.2, 20.1)
def show(o, a, b=None):
    """render script"""
    for f, h in ((0, True), (int(round(K.fr(a))), False))+(((int(round(K.fr(b))), True),) if b else ()): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
TP = 19.45
for q in glass.children: show(q, TC0-.3, TP-.02)
def blob(name, r, seed):
    me = TB.lathe(name, [(r*math.sin(math.pi*i/20)*(1-.25*math.cos(math.pi*i/20))+1e-5, -r*math.cos(math.pi*i/20)) for i in range(21)], TB.m_liquor(), 40, .10, seed); me.rotation_mode = 'QUATERNION'; return me
for i, (r, dt, dx, dy) in enumerate(((.0062, 0, .000, .001), (.0036, .035, -.007, .004), (.0021, .06, .008, -.004), (.0014, .02, .0355, .024))):
    o = blob('最后一口', r, i); p0 = gmat(TP+dt) @ V((0, 0, HG/2-.012)); p1 = fr_(dx, dy)+UZ*r*.15; T1 = .105
    def bp(t, p0=p0, p1=p1, dt=dt, r=r): u = min(1, max(0, (t-TP-dt)/T1)); s = max(0, t-TP-dt-T1); return p0.lerp(p1, u)+UZ*((p1.z-p0.z)*(u*u-u))-UZ*(.0016*S5(s/.45)+r*.05*S5(s/.45))
    def bs_(t, dt=dt, r=r):
        s = t-TP-dt-T1
        if s < 0: k = min(1, max(0, (t-TP-dt)/T1)); return (1-.18*k, 1-.18*k, 1+.55*k)
        k = S5(s/.10); return (K.lerp(.82, 2.0, k), K.lerp(.82, 1.9, k), K.lerp(1.5, .14, k))
    K.bake(o, 'location', bp, TP, TP+.9); K.bake(o, 'scale', bs_, TP, TP+.9); show(o, TP+dt, TP+dt+T1+.5)
F0 = int(K.fr(TP+.10)); TB.wet_grow([(0, 0), (F0, 0), (F0+2, .34), (F0+6, .52)]+[(F0+6+i, .52+.48*(1-(1-i/62)**2.2)) for i in range(2, 63, 3)]+[(F0+68, 1)])

beans = []
for i, (r0, r1, dur, rot0, rot1, yaw, spin) in enumerate((((-.004, .003), (-.0405, .019), .62, (.4, .2), (math.pi+.12, .10), .5, 2.7), ((.007, .005), (.0375, .0235), .50, (2.2, -.4), (math.pi*2+.10, .12), 2.1, -2.4), ((.003, -.004), (.0052, -.0035), .22, (1.1, .6), (math.pi-.15, -.1), 1.2, .8))):
    b = TB.bean((0, 0, 0), i*.37); b.name = 'Richie的豆_%d' % i; beans.append(b); td = TP+.015+.02*i; tl = td+.10; loc0 = V((.0062*math.cos(2.1*i+.4), .0062*math.sin(2.1*i+.4), HG/2-.047)); mouth = (gmat(td) @ V((.005*(i-1), .004, HG/2-.012)))
    up_ = .0036 if abs(math.sin(rot1[0]/2)) > .7 else .0030
    def bl(t, i=i, r0=r0, r1=r1, dur=dur, td=td, tl=tl, loc0=loc0, mouth=mouth, up_=up_):
        if t < td: return (gmat(t) @ loc0).lerp(mouth, S5((t-td+.09)/.09))
        a = fr_(*r0)+UZ*.0045
        if t < tl: u = (t-td)/(tl-td); return mouth.lerp(a, u)+UZ*((a.z-mouth.z)*(u*u-u))
        u = min(1, (t-tl)/dur); e = 1-(1-u)**2.6; c_ = fr_(*r1); return V((K.lerp(a.x, c_.x, e), K.lerp(a.y, c_.y, e), H.z+up_+.0009*abs(math.sin(e*math.pi*2))*(1-u)+.0035*max(0, 1-abs((t-tl-.035)/.035))))
    def br(t, td=td, tl=tl, dur=dur, rot0=rot0, rot1=rot1, yaw=yaw, spin=spin): u = min(1, max(0, (t-td)/(tl-td+dur))); e = 1-(1-u)**2.2; x = t-tl-dur; k = .10*math.exp(-9*x)*math.sin(24*x) if x > 0 else 0; return (K.lerp(rot0[0], rot1[0], e)+k, K.lerp(rot0[1], rot1[1], e), yaw+spin*e)
    K.bake(b, 'location', bl, TC0-.3, 21.0); K.bake(b, 'rotation_euler', br, TC0-.3, 21.0)

RT = Matrix.Rotation(AZ+math.radians(45.8), 3, 'Z')
def at(x, y, z=0): return H+RT @ V((x-2.03, y-.13, 0))+UZ*z
TURN = AZ+math.radians(45.8); src = sorted([o for o in D.objects if re.match(r'牌\.0(0[1-9]|1[0-3])$', o.name)], key=lambda o: o.name); rnd = random.Random(4)
TB.glass(fr_(-.074, -.135), fill=.16, beans=3, seed=2); TB.glass(fr_(.076, -.215), fill=.10, beans=3, seed=7)
for i, (x, y, z) in enumerate(((2.099, .193, 0), (2.096, .197, .0034), (2.102, .191, .0068), (2.097, .194, .0102))): TB.chip(at(x, y, .0006+z), (0, 0, i*1.3), seed=i)
TB.chip(at(2.146, .168, .0008), (0, 0, .4), seed=8); TB.chip(at(2.157, .187, .0042), (.16, -.12, 2), (.018, .03, .10), (.6, .55, .45), seed=9); TB.chip(at(1.945, .105, .0008), (0, 0, .9), (.55, .52, .44), (.32, .03, .03), seed=12)
for i, (x, y, a) in enumerate(((1.965, .155, .5), (1.985, .185, -.25), (2.00, .225, 1.1), (2.112, .040, .9), (2.170, .095, -.5), (1.96, .30, .1), (2.18, .29, .8))):
    TB.card(at(x, y, .0010+i*.0005), a+TURN, (rnd.uniform(.001, .005), rnd.uniform(-.001, .004)), src[i], seed=i+3)
TB.crumbs(at(2.06, .11), .12, 240)
for i, (x, y) in enumerate(((-.088, -.335), (-.050, -.352), (.108, -.375))):
    for part in ('壳', '底'):
        q0 = D.objects['霰弹_%d_%s' % (i, part)]; q = link(D.objects.new('远霰弹_%d_%s' % (i, part), q0.data)); q.matrix_world = Matrix.Translation(fr_(x, y)-D.objects['霰弹_%d' % i].matrix_world.translation+UZ*(.7142-TB.FELT+.005)) @ q0.matrix_world
D.objects['空杯_0'].location = (.02, 3.76, D.objects['空杯_0'].location.z)
cupset = {o.parent or o for o in D.objects if o.name.startswith('Paul的浓缩咖啡')}; print('CUPSET', [o.name for o in cupset])
for o in cupset:
    p0 = o.location.copy(); o.keyframe_insert('location', frame=0); o.location = p0+V((-.08, .37, 0)); o.keyframe_insert('location', frame=CB+10)
    for c in curves(o):
        for k in c.keyframe_points: k.interpolation = 'CONSTANT'

CP = V((-1.735, 3.03, 1.0765)); cup = D.objects.get('细节_烛杯'); cw = D.objects.get('细节_蜡烛'); cf = D.objects.get('细节_烛火'); bar_candle = []
for o in (cup, cw, cf):
    if o: q = link(D.objects.new('bar_'+o.name[3:], o.data)); q.location = CP+(o.location-cup.location); q.visible_shadow = o is not cf; bar_candle.append(q)
def flame(t):
    k = 1+.10*noise.noise(V((t*5, 0, 0)))+.05*noise.noise(V((t*14, 3, 0)))
    if t > 20.3: k *= pw(t, (20.3, 1), (20.44, .30), (20.75, .24), (21.5, .62), (22.6, .86), (25, .95))
    return k
if len(bar_candle) == 3: K.bake(bar_candle[2], 'scale', lambda t: (.75+.25*flame(t), .75+.25*flame(t), flame(t)), 0, 25); K.bake(bar_candle[2], 'rotation_euler', lambda t: (.12*noise.noise(V((t*2.2, 5, 0)))+(.5*math.exp(-5*(t-20.3))*math.sin(min(1, (t-20.3)*8)) if t > 20.3 else 0), .1*noise.noise(V((t*2, 9, 0))), 0), 0, 25)
cl = K.light('POINT', CP+V((.004, 0, .055)), 1.1, (1, .52, .18), .006, name='bar_candle_light'); K.bake(cl.data, 'energy', lambda t: 1.1*flame(t), 0, 25)

back_l = K.light('AREA', (.62, -1.55, 2.05), 14, (1, .78, .52), .16, (.35, .15, .55), 'KEY_coat_back'); K.bake(back_l.data, 'energy', lambda t: 14*K.lerp(.55, 1.15, warm(t)), 0, 25, 6); K.bake(back_l.data, 'color', lambda t: mix((.90, .93, 1), (1, .64, .32), warm(t)), 0, 25, 6)
front_l = K.light('AREA', (1.15, 1.75, 1.55), 2.6, (1, .80, .58), .35, tuple(SUBJ), 'KEY_coat_side'); K.bake(front_l.data, 'energy', lambda t: 2.6*K.lerp(.6, 1.6, warm(t)), 0, 25, 6)
fk = K.light('AREA', tuple(G0+DIR*.16+UP*.20-LEFT*.17), .8, (1, .82, .60), .07, tuple(G0+LEFT*HALF), 'KEY_breath'); K.bake(fk.data, 'energy', lambda t: .8*(1-.4*ramp(t, 9, 12))*(1-ramp(t, 16, 17.6)), 0, 25, 6)
tk = K.light('AREA', (-.18, 2.72, 1.42), 6.5, (1, .74, .46), .07, (.385, 3.27, .75), 'KEY_table'); K.bake(tk.data, 'energy', lambda t: 4.6*ramp(t, 15.8, 17.0), 0, 25, 10)
clk = K.light('SPOT', (-2.62, 2.98, 2.12), 5., (1, .80, .54), .03, (-3.57, 2.55, 2.275), 'KEY_clock', 19); clk.data.spot_blend = .35
low = K.light('AREA', (.15, -1.75, .62), 3.2, (1, .76, .48), .10, (.42, .10, .20), 'KEY_floor')
gk = TB.key(tuple(fr_(-.05, -.72)+UZ*.90), tuple(H+UZ*.005), power=2.6, size=.07, name='KEY_glass'); gk.visible_camera = False
def gains(l, a, b, c):
    """render script"""
    d = l.data; cs = [x for x in curves(d) if x.data_path == 'energy']; e = [cs[0].evaluate(f) if cs else d.energy for f in range(0, 752)]
    for f in range(0, 752): d.energy = e[f]*((a(f) if callable(a) else a) if f < CB else b if f < CC else c); d.keyframe_insert('energy', frame=f)
    for x in curves(d):
        if x.data_path == 'energy':
            for k in x.keyframe_points: k.interpolation = 'CONSTANT'
gains(spP, 1, .10, .03); K_ = lambda f: 1-.65*(1-ramp((f-1)/30, .9, 3.2)); gains(spC, K_, .22, .25); gains(back_l, 1, .45, .3); gains(front_l, 1, .25, 0); gains(tk, 1, 0, 0); gains(low, 0, 1, 0); gains(gk, 0, 0, 1); gains(clk, 0, 0, 1)

OBJ = (SUBJ-G0).length; IMG = 1/(1/OBJ-POW); MAG = IMG/OBJ; O1 = G0+LEFT*HALF; EYE = O1+(SUBJ-O1)*MAG; ray = (SUBJ-O1).normalized()
def eye(c, l, u): return O1-ray*c+LEFT*l+UP*u
CLK = V((-3.57, 2.55, 2.28))
keys = [(0, eye(.400, .020, .014), O1-LEFT*.012, 85, 2.5), (1.4, eye(.360, .012, .007), O1.lerp(EYE, .3)-LEFT*.004, 85, 1.5), (3.6, eye(.325, .004, .003), EYE, 85, .5), (6.6, eye(.300, -.005, .000), EYE, 85, -.6), (9.8, eye(.280, -.003, -.002), EYE, 85, -.8), (12.6, eye(.255, .004, -.001), EYE, 85, 0), (15.7, eye(.220, .000, .002), EYE, 85, .6),
        (16.45, (.345, 3.72, 1.15), (.330, 3.33, 1.00), 80, 1), (17.15, (.340, 3.875, 1.00), (.318, 3.42, .755), 75, .6), (17.6, (.341, 3.885, .985), (.320, 3.40, .775), 78, .3),]
def dist(p, q): return (V(p)-V(q)).length
bk = lambda i, q: dist(keys[i][1], q)
foc = [(0, bk(0, O1)), (1.1, bk(1, O1)+.005), (2.1, bk(2, EYE)-.03), (3.6, bk(2, EYE)), (6.6, bk(3, EYE)), (9.8, bk(4, EYE)), (12.6, bk(5, EYE)), (15.7, bk(6, EYE)), (16.45, .43), (17.15, bk(8, REST)), (17.6, bk(9, REST))]
def aim(p, q): return tuple(V(p)+(V(q)-V(p)).normalized())
def cpos(R, h, side=0): return tuple(H+TOC*R+RIGHT*side+UZ*h)
P2 = [(TB0-.1, (.470, 2.13, .122)), (18.3, (.462, 2.09, .124)), (TC0+.1, (.450, 2.04, .127))]; A2 = [(.425, .10, .160), (.425, .10, .163), (.425, .10, .168)]
keysB = [(t, p, aim(p, q), z, 0) for (t, p), q, z in zip(P2, A2, (77, 78, 80))]; focB = [(TB0-.1, 2.02), (TC0+.1, 1.93)]
G_ = [(TC0-.1, cpos(.565, .190, -.006), H+UZ*.042, 85), (19.9, cpos(.545, .182, -.002), H+UZ*.037, 85), (20.9, cpos(.505, .158, .000), H+UZ*.026, 85), (22.0, cpos(.482, .118, .002), H+UZ*.026, 85), (22.95, cpos(.470, .088, .003), H+UZ*.033, 85), (23.42, cpos(.466, .078, .003), None, 90), (24.0, cpos(.464, .076, .003), CLK+V((0, .03, -.17)), 98), (25.05, cpos(.440, .076, .003), CLK+V((0, .03, -.155)), 100)]
keysC = []
for t, p, q, z in G_:
    if q is None: a_, b_ = V(aim(p, H+UZ*.034)), V(aim(p, CLK+V((0, .03, -.17)))); keysC.append((t, p, tuple(a_.lerp(b_, .46)), z, 0))
    else: keysC.append((t, p, aim(p, q), z, 0))
hf = lambda R, h: (V(cpos(R, h))-H-TOC*.016-UZ*.034).length
focC = [(TC0-.1, hf(.565, .190)), (19.9, hf(.545, .182)), (20.9, hf(.505, .158)), (22.0, hf(.482, .118)), (22.95, hf(.470, .088)), (23.35, 1.15), (23.9, 4.35), (25.05, (V(cpos(.44, .076))-CLK).length)]
cam = K.camera(T, keys, fstop=9, hand=.12, focus=foc, seed=4); camB = K.camera(T, keysB, fstop=4, hand=.10, focus=focB, seed=5); camC = K.camera(T, keysC, fstop=8, hand=.08, focus=focC, seed=6)
def fst(f): t = (f-1)/30; return pw(t, (0, 11), (15.8, 10), (16.6, 8), (17.6, 7)) if f < CB else 4. if f < CC else pw(t, (0, 8), (22.9, 8), (23.85, 3.4))
def splice(a, b, f0, f1):
    """render script"""
    B_ = {(c.data_path, c.array_index): c for c in curves(b)}
    for c in curves(a):
        q = B_.get((c.data_path, c.array_index))
        if not q: continue
        for k in c.keyframe_points:
            if f0 <= k.co.x < f1: k.co.y = q.evaluate(k.co.x)
            if k.interpolation != 'CONSTANT': k.interpolation = 'LINEAR'
        j_ = c.keyframe_points.insert(f0-.5, 1.5*q.evaluate(f0)-.5*q.evaluate(f0+1)); j_.interpolation = 'LINEAR'
        for k in c.keyframe_points:
            if abs(k.co.x-(f0-1)) < .01: k.interpolation = 'CONSTANT'
        c.update()
for b, f0, f1 in ((camB, CB, CC), (camC, CC, 9999)): splice(cam, b, f0, f1); splice(cam.data, b.data, f0, f1)
for b in (camB, camC): D.objects.remove(b)
CV = {(c.data_path, c.array_index): c for c in curves(cam)}; FV = next(c for c in curves(cam.data) if c.data_path.endswith('focus_distance')); FP = {round(k.co.x, 1): k for k in FV.keyframe_points}; EY = [m.node_tree.nodes['EYE'] for m in LENS_M.values()]
for f in range(0, CB):
    t = (f-1)/30; c_ = V([CV['location', i].evaluate(f) for i in range(3)]); q_ = Quaternion([CV['rotation_quaternion', i].evaluate(f) for i in range(4)]); p_ = pos(t); r_ = quat(t); e_ = r_.inverted() @ (c_-p_)
    FP[f].co.y = (p_+r_ @ V((HALF*(1-ramp(t, 16.0, 17.0)), 0, -.002))-c_).dot(q_ @ V((0, 0, -1)))
    for n_ in EY:
        for i in range(3): n_.inputs[i].default_value = e_[i]; n_.inputs[i].keyframe_insert('default_value', frame=f)
FV.update()
SC.camera = cam; cam.data.dof.aperture_blades = 0; cam.data.dof.aperture_ratio = 1.33
for f in range(0, 752): cam.data.dof.aperture_fstop = fst(f); cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
for c in curves(cam.data):
    if c.data_path.endswith('aperture_fstop'):
        for k in c.keyframe_points: k.interpolation = 'CONSTANT'
SC.frame_set(1)

K.sound(.2, '对着镜片哈一口气（很轻，近）', frame, .5)
for i, (a, b, p, q) in enumerate(STROKES): K.sound(a, '羊绒布擦镜片，一下，%.1f秒，偶尔带一点吱声' % (b-a), wipe, .45 if i else .55)
for t_ in (2.05, 4.0, 6.6): K.sound(t_, '衣角离开镜片，布料窸窣', wipe, .3)
K.sound(0, '老咖啡机锅炉咕嘟，远处，一直响到19.8，然后只剩挂钟', D.objects['E61_body_shell'], .35); K.sound(0, '日光灯管嗡嗡声，一直', None, .25)
K.sound(10.3, '眼镜拿起来对着光看，镜腿轻轻一响', frame, .3); K.sound(16.05, '羊绒衣角放下，布料擦过', frame, .35)
K.sound(16.62, '左边镜腿合上，细小的一声咔', HINGE[1], .6); K.sound(16.98, '右边镜腿合上，咔', HINGE[-1], .6); K.sound(LAND, '眼镜搁在绒布上，嗒', frame, .9); K.sound(17.7, '灯管闪一下，滋', None, .3)
K.sound(17.95, '折椅橡皮脚在水磨石上蹭出去，中间顿一下（左）', X['right'], .8); K.sound(18.41, '折椅铁架轻轻一晃，停住', X['right'], .35); K.sound(18.45, '折椅橡皮脚蹭出去（右）', X['left'], .8); K.sound(18.87, '折椅铁架一晃，停住', X['left'], .35)
K.sound(FL0, '小玻璃杯从绒布上拿起来', g, .4); K.sound(TP+.105, '一小口酒泼在绒布上，闷，短', g, .6); K.sound(TP+.12, '咖啡豆落在绒布上，两三粒', g, .35); K.sound(FL1, '小玻璃杯倒扣在绒布上，嗒，闷而实，全场最重的一声', g, 1.); K.sound(TK, '杯沿一边先着绒布，极轻', g, .4)
K.sound(20.3, '蜡烛芯噗地一矮', cl, .3)
for i in range(20, 25): K.sound(i+.03, '挂钟秒针走一格，嗒', D.objects['CLOCK_second'], .35 if i < 23 else .55)
look.wear(.6, skip=('cashmere', '_近', '绒')); look.lowkey(key=['spot_centre', 'spot_paul', 'KEY_', 'candle', '烛光'], fill=.08)
K.finish()
