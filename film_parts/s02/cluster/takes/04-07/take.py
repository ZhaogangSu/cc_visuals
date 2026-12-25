"""render script"""
import bpy, os, sys, math, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import s04_common as K
from mathutils import Vector, Matrix, Euler, noise
T = '04-07'; D = bpy.data; S = bpy.context.scene
K.begin(T, smoke=.022)
V = Vector; NF = K.FRAMES[T]; end = NF/K.FPS

slot = D.objects['投币电话_位置_04吧台上']; root = D.objects['投币电话_根']
PM = slot.matrix_world.copy(); root.matrix_world = PM.copy(); bpy.context.view_layer.update()
def W(x, y=None, z=None): return PM @ (V(x) if y is None else V((x, y, z)))
def Win(p): return PM.inverted() @ V(p)
PH = D.objects['PHONE_root']; coll = PH.users_collection[0]
still = D.objects.new('p_static', None); coll.objects.link(still); still.matrix_world = PM.copy()
def shove(t):
    """render script"""
    u = min(1, t/.62); x = .085*(1-u)**1.7; k = max(0, t-.62); a = -.016*math.exp(-9*k)*math.cos(k*30)*(t > .62)-.004*min(1, t*9)*(t <= .62); return x, a
def shove_m(t): x, a = shove(t); pv = V((-.095, 0, 0)); return Matrix.Translation(V((x, 0, 0))+pv) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation(-pv)
root.rotation_mode = 'QUATERNION'
for f in range(0, 61): root.matrix_world = PM @ shove_m(max(0, (f-1)/30)); root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_quaternion', frame=f)
root.matrix_world = PM.copy(); bpy.context.view_layer.update()
def add(o, parent=still): coll.objects.link(o); o.parent = parent; return o
for n in ('PHONE_cord_armor', 'PHONE_cord_core'): K.hide(n)
for n in ('餐巾盒_餐巾', '餐巾盒_餐巾盒'): D.objects[n].matrix_world = Matrix.Translation((.10, .24, 0)) @ D.objects[n].matrix_world

def steel_hose():
    m = K.mat('p_hose', (.50, .49, .47), .27, 1.); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    a = N('ShaderNodeAttribute'); a.attribute_name = 'groove'; c = N('ShaderNodeTexCoord'); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 90; n.inputs['Detail'].default_value = 6; L(c.outputs['Object'], n.inputs['Vector'])
    r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .42; r.inputs['From Max'].default_value = .72; L(n.outputs[0], r.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.52, .50, .47, 1); mx.inputs[7].default_value = (.035, .026, .018, 1); L(a.outputs['Fac'], mx.inputs[0])
    m2 = N('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[7].default_value = (.20, .13, .075, 1); L(mx.outputs[2], m2.inputs[6]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .55; L(r.outputs[0], mu.inputs[0]); L(mu.outputs[0], m2.inputs[0]); L(m2.outputs[2], b.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .2; rr.inputs['To Max'].default_value = .5; L(n.outputs[0], rr.inputs[0]); L(rr.outputs[0], b.inputs['Roughness'])
    return m
def WIPED(M, w, s, g, L, N, n3):
    """render script"""
    e = M('ADD', M('ADD', s.outputs['Z'], g.outputs[0]), M('MULTIPLY', M('SUBTRACT', n3.outputs[0], .5), .012)); q = N('ShaderNodeMapRange'); q.inputs['From Min'].default_value = -.002; q.inputs['From Max'].default_value = .002; q.inputs['To Min'].default_value = 1; q.inputs['To Max'].default_value = 0; L(e, q.inputs[0]); return q.outputs[0]
def dusty_bakelite():
    """render script"""
    m = K.mat('p_bakelite', (.010, .009, .009), .2, coat=.4); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    def M(op, x, y):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    c = N('ShaderNodeTexCoord').outputs['Object']; s = N('ShaderNodeSeparateXYZ'); L(c, s.inputs[0])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 260; n.inputs['Detail'].default_value = 8; L(c, n.inputs['Vector']); n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 38; n2.inputs['Detail'].default_value = 4; L(c, n2.inputs['Vector'])
    st = N('ShaderNodeMapping'); st.inputs['Scale'].default_value = (1400, 1400, 14); L(c, st.inputs[0]); n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 1; L(st.outputs[0], n3.inputs['Vector'])
    d = M('ABSOLUTE', M('SUBTRACT', s.outputs['X'], M('ADD', M('MULTIPLY', s.outputs['Z'], .10), .001)), 0); d = M('ADD', d, M('MULTIPLY', M('SUBTRACT', n3.outputs[0], .5), .007))
    r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .0025; r.inputs['From Max'].default_value = .0120; L(d, r.inputs[0])
    q = N('ShaderNodeMapRange'); q.inputs['From Min'].default_value = .34; q.inputs['From Max'].default_value = .66; q.inputs['To Min'].default_value = .12; q.inputs['To Max'].default_value = .85; L(M('ADD', M('MULTIPLY', n.outputs[0], .5), M('MULTIPLY', n2.outputs[0], .5)), q.inputs[0])
    g = nt.nodes.new('ShaderNodeValue'); g.name = 'wipe_to'; w = None
    for t, z in ((0, .14), (2.38, .10), (2.62, .0), (2.86, -.085), (2.95, -.09)): g.outputs[0].default_value = -z; g.outputs[0].keyframe_insert('default_value', frame=K.fr(t))
    r_ = M('MAXIMUM', r.outputs[0], WIPED(M, w, s, g, L, N, n3)); f = M('MULTIPLY', r_, q.outputs[0]); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.016, .015, .014, 1); mx.inputs[7].default_value = (.058, .052, .044, 1); L(f, mx.inputs[0]); L(mx.outputs[2], b.inputs['Base Color'])
    L(M('ADD', M('MULTIPLY', f, .55), .13), b.inputs['Roughness']); L(M('SUBTRACT', .5, M('MULTIPLY', f, .6)), b.inputs['Coat Weight'])
    return m
HOSE, BAKE = steel_hose(), dusty_bakelite()

def G(m):
    """render script"""
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; o = nt.nodes['Principled BSDF']
    def put(x, i, v):
        if isinstance(v, bpy.types.NodeSocket): L(v, x.inputs[i])
        else: x.inputs[i].default_value = v
    def M(op, a, b=0.): x = N('ShaderNodeMath'); x.operation = op; put(x, 0, a); put(x, 1, b); return x.outputs[0]
    def R(v, a, b, c=0., d=1.):
        x = N('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'
        for i, q in enumerate((v, a, b, c, d)): put(x, i, q)
        return x.outputs[0]
    def X(f, a, b): x = N('ShaderNodeMix'); x.data_type = 'RGBA'; put(x, 0, f); put(x, 6, (*a, 1) if isinstance(a, tuple) else a); put(x, 7, (*b, 1) if isinstance(b, tuple) else b); return x.outputs[2]
    c = N('ShaderNodeTexCoord').outputs['Object']
    def T_(scale, detail=4., rough=.55, stretch=None, dist=0.):
        x = N('ShaderNodeTexNoise'); v = c
        if stretch: q = N('ShaderNodeMapping'); L(c, q.inputs[0]); q.inputs['Scale'].default_value = stretch; v = q.outputs[0]
        L(v, x.inputs['Vector']); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]
    def edge(r, lo=.995, hi=.90):
        """render script"""
        a = N('ShaderNodeBevel'); a.samples = 6; a.inputs['Radius'].default_value = r; g = N('ShaderNodeNewGeometry'); d = N('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L(a.outputs[0], d.inputs[0]); L(g.outputs['Normal'], d.inputs[1]); return R(d.outputs['Value'], lo, hi)
    def bump(h, st, dist, base=None): x = N('ShaderNodeBump'); L(h, x.inputs['Height']); x.inputs['Strength'].default_value = st; x.inputs['Distance'].default_value = dist; base and L(base, x.inputs['Normal']); L(x.outputs[0], o.inputs['Normal']); return x.outputs[0]
    return o, L, M, R, X, T_, edge, bump, N
def iron():
    """render script"""
    m = K.mat('p_iron', (.012, .012, .013), .3); o, L, M, R, X, T_, edge, bump, N = G(m)
    big, mid, fine = T_(17, 5, .62, None, .5), T_(75, 6, .6), T_(420, 5, .65); e = edge(.012, .997, .955)
    flake = M('ADD', T_(13, 9, .66, None, .35), M('MULTIPLY', M('SUBTRACT', mid, .5), .10)); wear = M('ADD', flake, M('MULTIPLY', e, .16))
    chip = R(wear, .592, .598); halo = R(wear, .560, .596); bare = R(M('ADD', wear, M('MULTIPLY', M('SUBTRACT', fine, .5), .03)), .622, .630); rim = M('MULTIPLY', R(wear, .582, .592), M('SUBTRACT', 1., chip))
    hair = M('MULTIPLY', M('MULTIPLY', R(T_(1., 2, .5, (9, 9, 1900)), .73, .76), R(big, .48, .62)), .45); hair2 = M('MULTIPLY', R(T_(1., 2, .5, (1300, 300, 14)), .71, .735), R(mid, .5, .62)); scr = M('MAXIMUM', hair, hair2)
    grease = T_(22, 3, .5, (1, 1, 1.5), .3)
    c = X(R(fine, .35, .7), (.010, .010, .011), (.022, .020, .019)); c = X(M('MULTIPLY', halo, .7), c, (.055, .022, .009)); c = X(chip, c, X(R(mid, .4, .62), (.15, .034, .014), (.24, .075, .032))); c = X(bare, c, X(R(T_(120, 6, .65), .46, .62), (.42, .40, .375), (.12, .055, .025))); c = X(M('MULTIPLY', rim, .5), c, (.07, .068, .065)); c = X(M('MULTIPLY', scr, .4), c, (.12, .16, .15))
    L(c, o.inputs['Base Color']); L(M('MAXIMUM', bare, M('MULTIPLY', scr, .4)), o.inputs['Metallic'])
    r = M('ADD', R(grease, .32, .70, .24, .38), M('MULTIPLY', fine, .10)); r = M('ADD', M('MULTIPLY', r, M('SUBTRACT', 1., chip)), M('MULTIPLY', chip, R(bare, 0., 1., .82, .30))); L(r, o.inputs['Roughness'])
    h = M('SUBTRACT', M('ADD', M('MULTIPLY', T_(230, 3, .5), .22), M('MULTIPLY', fine, .10)), M('ADD', chip, M('MULTIPLY', scr, .15))); bump(M('ADD', h, M('MULTIPLY', rim, .35)), .8, .0006); o.inputs['Coat Roughness'].default_value = .10; L(M('MULTIPLY', M('SUBTRACT', 1., chip), .35), o.inputs['Coat Weight']); return m
def steel(name, finger=False):
    """render script"""
    m = K.mat(name, (.55, .54, .52), .3, 1.); o, L, M, R, X, T_, edge, bump, N = G(m); grain = T_(1., 3, .6, (55, 55, 2600) if not finger else (2600, 55, 55)); smear = T_(26, 4, .6, (1, 1, 5.), .1) if not finger else T_(130, 3, .5); spot = T_(330, 4, .6); e = edge(.0016)
    dirt = M('MULTIPLY', R(spot, .62, .76), R(smear, .42, .62)); s = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeTexCoord').outputs['Object'], s.inputs[0])
    if finger:
        oc = N('ShaderNodeSeparateColor'); L(N('ShaderNodeObjectInfo').outputs['Color'], oc.inputs[0]); use, lx, lz = oc.outputs[0], M('SUBTRACT', oc.outputs[1], .5), M('SUBTRACT', oc.outputs[2], .5); x_, z_ = s.outputs[0], s.outputs[2]
        d = M('POWER', M('ADD', M('POWER', M('ABSOLUTE', M('SUBTRACT', x_, M('MULTIPLY', lx, .0022)), 0), 2.4), M('POWER', M('ABSOLUTE', M('ADD', M('SUBTRACT', z_, M('MULTIPLY', lz, .0020)), .0004), 0), 2.4)), 1/2.4)
        worn = M('MULTIPLY', R(M('ADD', d, M('MULTIPLY', M('SUBTRACT', smear, .5), .006)), .0074, .0026), use)
        q3 = N('ShaderNodeMath'); q3.operation = 'MAXIMUM'; L(M('ABSOLUTE', x_, 0), q3.inputs[0]); L(M('ABSOLUTE', z_, 0), q3.inputs[1]); lean = M('ADD', M('MULTIPLY', M('MULTIPLY', x_, lx), 260.), M('MULTIPLY', M('MULTIPLY', z_, lz), 260.)); grime = M('MULTIPLY', R(M('ADD', q3.outputs[0], M('ADD', M('MULTIPLY', M('SUBTRACT', spot, .5), .0016), M('MULTIPLY', lean, .0008))), .00745, .0084), R(M('ADD', lean, M('MULTIPLY', spot, .5)), -.25, .45, .25, 1.))
        c = X(M('MULTIPLY', grime, .9), X(worn, X(R(smear, .35, .65), (.30, .29, .27), (.24, .23, .21)), (.60, .59, .57)), (.022, .017, .012)); r = M('ADD', M('ADD', R(worn, 0., 1., .46, .17), M('MULTIPLY', M('SUBTRACT', smear, .45), .16)), M('MULTIPLY', grime, .35))
    else:
        c = X(M('MULTIPLY', dirt, .7), X(R(smear, .35, .7), (.50, .49, .47), (.475, .46, .44)), (.10, .055, .028)); r = M('ADD', R(smear, .3, .72, .08, .17), M('MULTIPLY', dirt, .28))
    c = X(M('MULTIPLY', e, R(T_(85, 5, .65), .38, .62, .12, .75)), c, (.74, .73, .71)); L(c, o.inputs['Base Color']); L(r, o.inputs['Roughness']); bump(M('ADD', M('MULTIPLY', grain, .5), M('MULTIPLY', spot, .3)), .05 if not finger else .14, .00012)
    if finger:
        w = N('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.rings_direction = 'Y'; w.inputs['Scale'].default_value = 330; w.inputs['Distortion'].default_value = 5; w.inputs['Detail Scale'].default_value = .8; oi = N('ShaderNodeObjectInfo'); q = N('ShaderNodeMapping'); L(N('ShaderNodeTexCoord').outputs['Object'], q.inputs[0]); z = N('ShaderNodeVectorMath'); z.operation = 'SCALE'; z.inputs[0].default_value = (.007, 0, .006); L(M('SUBTRACT', oi.outputs['Random'], .5), z.inputs['Scale']); L(z.outputs[0], q.inputs['Location']); L(q.outputs[0], w.inputs['Vector'])
        L(M('MULTIPLY', worn, .85), o.inputs['Coat Weight']); L(M('ADD', M('MULTIPLY', w.outputs['Fac'], .22), .06), o.inputs['Coat Roughness'])
    return m
def varnish():
    """render script"""
    src = D.objects['吧台_面'].material_slots[0].material; m = src.copy(); m.name = 'p_bar'; o, L, M, R, X, T_, edge, bump, N = G(m); bc = o.inputs['Base Color'].links[0].from_socket; ro = o.inputs['Roughness'].links[0].from_socket if o.inputs['Roughness'].is_linked else o.inputs['Roughness'].default_value; nr = o.inputs['Normal'].links[0].from_socket if o.inputs['Normal'].is_linked else None
    pore = M('MULTIPLY', R(T_(1., 3, .6, (1500, 45, 60)), .62, .70), R(T_(30, 3), .40, .62)); hair = M('MAXIMUM', R(T_(1., 2, .5, (16, 1700, 16), .15), .715, .735), R(T_(1., 2, .5, (1500, 60, 16), .3), .72, .738)); fleck = R(T_(900, 3, .6), .72, .77); smear = T_(16, 5, .62, (1, 1.7, 1), 1.4)
    splash = T_(48, 3, .5, None, .3); ring = M('MULTIPLY', R(splash, .640, .652), R(splash, .672, .658))
    c = X(M('MULTIPLY', pore, .75), bc, (.012, .006, .003)); c = X(M('MULTIPLY', ring, .30), c, (.20, .14, .09)); c = X(M('MULTIPLY', fleck, .6), c, (.24, .22, .19)); L(c, o.inputs['Base Color'])
    q = M('ADD', ro, M('MULTIPLY', M('SUBTRACT', smear, .48), .38)); q = M('ADD', q, M('MULTIPLY', M('MAXIMUM', ring, fleck), .30)); q = M('ADD', q, M('MULTIPLY', hair, .16)); L(M('MAXIMUM', M('MINIMUM', q, .9), .07), o.inputs['Roughness'])
    bump(M('SUBTRACT', M('MULTIPLY', T_(9, 2), .8), M('ADD', M('MULTIPLY', pore, .5), M('MULTIPLY', hair, .35))), .35, .0003, nr); s_ = D.objects['吧台_面'].material_slots[0]; s_.link = 'OBJECT'; s_.material = m
varnish()
old = [D.objects['PHONE_cardtxt'+x] for x in ('', '.001', '.002', '.003', '.004')]
for o, (body, w_, z_) in zip(old, (('LOCAL CALLS 25¢', .046, .4302), ('Lift the receiver, deposit a coin, then dial.', .0615, .4243), ('In an emergency dial 911. No coin is needed.', .0615, .4197), ('This telephone does not receive calls.', .0530, .4151), ('718-555-0126', .030, .4072))):
    o.hide_render = o.hide_viewport = True; tc = D.curves.new('p_cardline', 'FONT'); tc.body = body; tc.font = K.T.font('NotoSansSC-Bold.otf'); tc.size = .004; tc.align_x = 'CENTER'; tc.extrude = .00004; tc.resolution_u = 4; tc.materials.append(o.material_slots[0].material); to = add(D.objects.new('p_cardline', tc), PH); bpy.context.view_layer.update(); tc.size *= w_/to.dimensions.x; bpy.context.view_layer.update(); to.location = (.037, -.0793, z_-to.dimensions.y*.36); to.rotation_euler = o.rotation_euler
IRON, STEEL, KEYM = iron(), steel('p_steel'), steel('p_key', True)
INK = K.mat('p_ink', (.016, .016, .018), .4); o_, L_, M_, R_, X_, T__, edge_, bump_, N_ = G(INK); oc_ = N_('ShaderNodeSeparateColor'); L_(N_('ShaderNodeObjectInfo').outputs['Color'], oc_.inputs[0]); geo_ = N_('ShaderNodeTexCoord'); L_(M_('SUBTRACT', 1., M_('MULTIPLY', oc_.outputs[0], R_(T__(620, 4, .65), .34, .60, .45, .97))), o_.inputs['Alpha'])
random.seed(75); USED = {0: .92, 1: 1., 2: .72, 4: .97, 10: .85, 3: .28, 5: .22, 6: .34, 7: .16, 8: .25, 9: .05, 11: .08}
for i_, u_ in USED.items():
    k_ = D.objects[f'PHONE_key_{i_}']; co_ = (u_, random.uniform(.05, .95), random.uniform(.05, .8), 1); k_.color = co_
    for t_ in k_.children: t_.color = co_; t_.material_slots[0].link = 'OBJECT'; t_.material_slots[0].material = INK
for o in PH.children_recursive:
    for s_ in o.material_slots:
        n = s_.material.name if s_.material else ''; q = IRON if n == 'WP_paint' else (KEYM if o.name.startswith('PHONE_key_') else STEEL) if n.startswith('WP_steel') and not o.name.startswith(('PHONE_scratch', 'PHONE_hs_')) else None
        if q: s_.link = 'OBJECT'; s_.material = q

hs = D.objects['PHONE_handset']
for o in [hs]+list(hs.children):
    if 'ferrule' not in o.name:
        for s_ in o.material_slots: s_.link = 'OBJECT'; s_.material = BAKE
P0 = PM.inverted() @ hs.matrix_world; p0 = P0.translation.copy(); fer = P0.inverted() @ V((-.0595, -.105, .247)); PHR = PM.inverted() @ PH.matrix_world
def glide(keys, t):
    """render script"""
    if t >= keys[-1][0]: return keys[-1][1].copy()
    t = max(t, keys[0][0]); i = next(j for j in range(len(keys)-1) if keys[j+1][0] >= t); h = [b[0]-a[0] for a, b in zip(keys, keys[1:])]; out = V((0, 0, 0))
    for a in range(3):
        g = [(q[1][a]-p[1][a])/w for p, q, w in zip(keys, keys[1:], h)]
        def m(j):
            if j == 0: return g[0]
            if j == len(g): return g[-1]
            if g[j-1]*g[j] <= 0: return 0
            w1, w2 = 2*h[j]+h[j-1], h[j]+2*h[j-1]; return (w1+w2)/(w1/g[j-1]+w2/g[j])
        u = (t-keys[i][0])/h[i]; out[a] = keys[i][1][a]*(2*u**3-3*u*u+1)+m(i)*h[i]*(u**3-2*u*u+u)+keys[i+1][1][a]*(3*u*u-2*u**3)+m(i+1)*h[i]*(u**3-u*u)
    return out
LIFT = 3.30
HP = [(0, p0), (LIFT-.10, p0), (LIFT+.07, p0+V((0, -.001, .011))), (LIFT+.16, p0+V((0, -.006, .013))), (LIFT+.40, p0+V((-.006, -.052, .010))), (LIFT+.75, V((-.110, -.245, .420))), (LIFT+1.15, V((-.195, -.375, .535))), (LIFT+1.45, V((-.215, -.400, .575))), (LIFT+1.75, V((-.213, -.398, .568))), (20, V((-.213, -.398, .568)))]
HR = [(0, V()), (LIFT, V()), (LIFT+.40, V((-.16, .02, 0))), (LIFT+.75, V((-.30, .20, .35))), (LIFT+1.15, V((-.12, .38, .85))), (LIFT+1.5, V((-.02, .42, 1.0))), (20, V((-.02, .42, 1.0)))]
def hand(t):
    p = glide(HP, t); e = glide(HR, t); w = K.smooth((t-LIFT)/.5); n = lambda a: noise.noise(V((t*1.7, a, 3.1)))+.35*noise.noise(V((t*7.5, a, 6.3)))
    if 2.38 < t < 2.90: k = math.sin(math.pi*(t-2.38)/.52); p = p+V((.0006*math.sin(t*39), .0012, -.0012))*k; e = e+V((.010, .012*math.sin(t*23), .006))*k
    p = p+V((n(1), n(2), n(3)))*.0035*w; e = e+V((n(4), n(5), n(6)))*.02*w
    return Matrix.Translation(p) @ Euler(e, 'XYZ').to_matrix().to_4x4() @ P0.to_3x3().to_4x4()
hs.rotation_mode = 'QUATERNION'; hs.matrix_parent_inverse = Matrix(); qp = None
for f in range(0, NF+2):
    hs.matrix_basis = PHR.inverted() @ hand((f-1)/30)
    if qp and hs.rotation_quaternion.dot(qp) < 0: hs.rotation_quaternion.negate()
    qp = hs.rotation_quaternion.copy(); hs.keyframe_insert('location', frame=f); hs.keyframe_insert('rotation_quaternion', frame=f)
for n in ('PHONE_hook', 'PHONE_hook2'):
    o = D.objects[n]; l = o.location.copy()
    for dt, z in ((-.02, 0), (.05, .0072), (.09, .0055), (.13, .0066), (.18, .006)): K.key(o, 'location', LIFT+dt, l+V((0, 0, z)))

R = .0040; NN = 72; GL = V((-.038, -.082, .204))
PA = [(-.038, -.082, .204), (-.038, -.096, .14), (-.030, -.128, .05), (.005, -.156, R), (.08, -.150, R), (.165, -.112, R), (.235, -.092, R), (.285, -.112, R), (.285, -.160, R), (.225, -.196, R), (.13, -.215, R), (.03, -.228, R), (-.06, -.215, R), (-.112, -.172, .012), (-.105, -.135, .08), (-.070, -.112, .18), (-.0595, -.105, .247)]
def path(P, n):
    P = [V(p) for p in P]; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; out = []
    for i in range(1, len(Q)-2):
        a, b, c, d = Q[i-1:i+3]
        for k in range(60): u = k/60; out.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    out.append(P[-1]); L = [0.]
    for a, b in zip(out, out[1:]): L.append(L[-1]+(b-a).length)
    res = []; j = 0
    for i in range(n):
        s = L[-1]*i/(n-1)
        while j < len(L)-2 and L[j+1] < s: j += 1
        res.append(out[j].lerp(out[j+1], min(1, (s-L[j])/max(1e-9, L[j+1]-L[j]))))
    return res, L[-1]
C0, LEN = path(PA, NN); seg = LEN/(NN-1); X = np.array([tuple(c) for c in C0]); Xp = X.copy(); SUBS_ = 10; dt = 1/30/SUBS_; ROPE = []
def ends(t):
    m = shove_m(max(0, t)); h = m @ hand(max(0, t)); d = (h.to_3x3() @ V((0, 0, -1))).normalized(); e = h @ fer; g = m @ GL; gd = (m.to_3x3() @ V((0, -.22, -.97))).normalized()
    return [tuple(g), tuple(g+gd*seg)], [tuple(e+d*seg), tuple(e)]
def project(X, i, j, L, k=1.):
    d = X[j]-X[i]; l = np.linalg.norm(d, axis=1, keepdims=True); c = d*(1-L/np.maximum(l, 1e-9))*.5*k; X[i] += c; X[j] -= c
UU = np.array([0, .25, .5, .75]); SI = np.repeat(np.arange(NN-1), 4); SU = np.tile(UU, NN-1)[:, None]; IA, IB = np.triu_indices(len(SI), 1); keep = (SI[IB]+SU[IB, 0])-(SI[IA]+SU[IA, 0]) >= 3; IA, IB = IA[keep], IB[keep]
def apart(X, D0=.0081):
    """render script"""
    P = X[SI]*(1-SU)+X[SI+1]*SU; d = P[IB]-P[IA]; q = np.einsum('ij,ij->i', d, d); h = np.nonzero(q < D0*D0)[0]
    if not len(h): return
    l = np.sqrt(q[h])[:, None]; n = d[h]/np.maximum(l, 1e-6); c = n*(D0-l)*.5; ia, ib = IA[h], IB[h]; acc = np.zeros_like(X); w = np.zeros((len(X), 1))
    for ii, sg in ((ia, -1), (ib, 1)):
        for off, ww in ((0, 1-SU[ii]), (1, SU[ii])): np.add.at(acc, SI[ii]+off, sg*c*ww); np.add.at(w, SI[ii]+off, ww*ww)
    acc[:2] = acc[-2:] = 0; X += acc/np.maximum(w, 1.)
ev, od = np.arange(0, NN-1, 2), np.arange(1, NN-1, 2)
for f in range(-30, NF+2):
    for s_ in range(SUBS_):
        t = (f-1+(s_+1)/SUBS_)/30; vel = (X-Xp)*.992; ground = X[:, 2] < R+.0008; vel[ground, :2] *= .80; Xp = X.copy(); X = X+vel; X[:, 2] -= 9.81*dt*dt
        a, b = ends(t)
        for it in range(14):
            X[:2] = a; X[-2:] = b
            project(X, ev, ev+1, seg); project(X, od, od+1, seg)
            q = np.arange(NN-2); l = np.linalg.norm(X[2:]-X[:-2], axis=1, keepdims=True); mn = seg*1.955; w = np.where(l < mn, 1-mn/np.maximum(l, 1e-9), 0)*(X[2:]-X[:-2])*.18
            for o_ in range(3): k_ = q[o_::3]; X[k_] += w[k_]; X[k_+2] -= w[k_]
            if it in (5, 9, 12): apart(X)
            X[:, 2] = np.maximum(X[:, 2], R); sx = shove(max(0, t))[0]; inb = (np.abs(X[:, 0]-sx) < .099) & (X[:, 2] < .53) & (X[:, 1] > -.082) & (X[:, 1] < .02); inb[:2] = inb[-2:] = False; X[inb, 1] = -.082
        X[:2] = a; X[-2:] = b
    if f >= 0: ROPE.append(X.copy())
print('ROPE', round(LEN, 3), 'stretch at end', round(float(np.linalg.norm(np.diff(X, axis=0), axis=1).sum()/LEN), 3), 'finite', bool(np.isfinite(X).all()))
cu = D.curves.new('p_hose_path', 'CURVE'); cu.dimensions = '3D'; cu.twist_mode = 'MINIMUM'; sp_ = cu.splines.new('NURBS'); sp_.points.add(NN-1); sp_.order_u = 4; sp_.use_endpoint_u = True; sp_.resolution_u = 5; cu.resolution_u = 5; cu.use_path = True
sp_.points.foreach_set('co', [x for p in ROPE[0] for x in (*p, 1.)]); co_ = add(D.objects.new('p_hose_path', cu)); co_.hide_render = True
sp_.points[0].keyframe_insert('co', frame=0)
act = cu.animation_data.action; bag = act.layers[0].strips[0].channelbags[0]
for c_ in list(bag.fcurves): bag.fcurves.remove(c_)
RA = np.array(ROPE); fr_ = np.arange(len(ROPE), dtype=float)
for i in range(NN):
    for ax in range(3):
        fc = bag.fcurves.new(f'splines[0].points[{i}].co', index=ax); fc.keyframe_points.add(len(fr_)); fc.keyframe_points.foreach_set('co', np.stack([fr_, RA[:, i, ax]], 1).ravel()); fc.keyframe_points.foreach_set('interpolation', [1]*len(fr_)); fc.update()
PITCH, SUB, SIDES = .0031, 6, 14; n = int(LEN*.9985/PITCH)*SUB+1; v = []; g = []
for i in range(n):
    r = (.0032, .0037, .00388, .00388, .0037, .0032)[i % SUB]
    for k in range(SIDES): a = 2*math.pi*k/SIDES; v.append((i*PITCH/SUB, r*math.cos(a), r*math.sin(a))); g.append(1. if i % SUB in (0, 5) else 0.)
me = D.meshes.new('p_hose'); me.from_pydata(v, [], [(i*SIDES+k, i*SIDES+(k+1) % SIDES, (i+1)*SIDES+(k+1) % SIDES, (i+1)*SIDES+k) for i in range(n-1) for k in range(SIDES)]); me.materials.append(HOSE); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.attributes.new('groove', 'FLOAT', 'POINT').data.foreach_set('value', g)
hose = add(D.objects.new('p_hose', me)); md = hose.modifiers.new('bend', 'CURVE'); md.object = co_; md.deform_axis = 'POS_X'

random.seed(47); raw = K.mat('p_raw', (.42, .24, .12), .75, bump=.4, bump_scale=700); lac = K.mat('p_curl', (.16, .055, .022), .25, coat=.5)
def gouge(x0, x1, y, w, z=.00025, amp=.0016, seed=0):
    v = []; m = int((x1-x0)/.003);
    for i in range(m+1):
        x = lerp_(x0, x1, i/m); yy = y+amp*noise.noise(V((x*9, seed, 0)))+.0004*noise.noise(V((x*120, seed, 3))); ww = w*(.35+.9*abs(noise.noise(V((x*38, seed, 7)))))*min(1, i/6, (m-i)/6+.15)
        v += [(x, yy-ww, z), (x, yy+ww, z)]
    me = D.meshes.new('p_gouge'); me.from_pydata(v, [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(m)]); me.materials.append(raw); return add(D.objects.new('p_gouge', me))
lerp_ = K.lerp
gouge(.093, .52, -.066, .0017, seed=1); gouge(.090, .47, .058, .0014, seed=2)
for i in range(9): x = random.uniform(.10, .3); gouge(x, x+random.uniform(.05, .2), -.066+random.uniform(-.006, .02), random.uniform(.00018, .0004), .0002, .003, 10+i)
for i in range(26):
    n = 7; r = random.uniform(.0008, .0022); w = random.uniform(.0004, .0010); turn = random.uniform(2.5, 5); me = D.meshes.new('p_curl'); me.from_pydata([(r*math.cos(a)*(1-.05*j), s*w, r+r*math.sin(a)*(1-.05*j)) for j in range(n) for a in [turn*j/(n-1)-1.5] for s in (-1, 1)], [], [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(n-1)]); me.materials.append(random.choice((lac, lac, raw)))
    o = add(D.objects.new('p_curl', me)); x = random.uniform(.10, .40); o.location = (x, -.066+random.gauss(-.004, .009), .0003); o.rotation_euler = (0, 0, random.uniform(0, 6.28))

coin = K.mat('p_coin', (.50, .49, .46), .3, 1.); o_, L_, M_, R_, X_, T__, edge_, bump_, N_ = G(coin); rel = T__(420, 4, .6); L_(X_(R_(rel, .40, .62), (.12, .10, .08), (.62, .60, .56)), o_.inputs['Base Color']); bump_(R_(T__(260, 2, .5), .40, .60), .6, .0002)
for x, y, z, rx, a in ((.205, -.018, 0, 0, .4), (.226, -.006, .0009, .075, 1.9), (.168, .012, 0, 0, 2.7)):
    n = 90; pr = [(0, .0013), (.0108, .0013), (.0111, .00175), (.0118, .00175), (.0121, .0015), (.0121, .0002), (.0119, 0)]; v = [(0, 0, .0013)]+[((r-(.00012 if r == .0121 and k % 2 else 0))*math.cos(2*math.pi*k/n), (r-(.00012 if r == .0121 and k % 2 else 0))*math.sin(2*math.pi*k/n), h) for r, h in pr[1:] for k in range(n)]
    fc = [(0, 1+k, 1+(k+1) % n) for k in range(n)]+[(1+j*n+k, 1+(j+1)*n+k, 1+(j+1)*n+(k+1) % n, 1+j*n+(k+1) % n) for j in range(len(pr)-2) for k in range(n)]
    me = D.meshes.new('p_quarter'); me.from_pydata(v, [], fc); me.materials.append(coin); o = add(D.objects.new('p_quarter', me)); o.location = (x, y, z+.0002); o.rotation_euler = (rx, 0, a)

idx = {**{str(i+1): i for i in range(9)}, '0': 10}; DIAL = [(idx[ch], t) for ch, t in zip('5550147', (10.30, 10.46, 10.61, 10.80, 10.97, 11.14, 11.40))]
rest = {i: D.objects[f'PHONE_key_{i}'].location.copy() for i, _ in DIAL}
for i, t in DIAL:
    o = D.objects[f'PHONE_key_{i}']; l = rest[i]
    for dt_, y in ([(-.035, 0), (.008, .0043), (.018, .0040), (.060, .0041), (.092, -.0007), (.112, .0002), (.13, 0)] if t < 11.3 else [(-.045, 0), (.010, .0045), (.03, .0041), (.2, .0044), (.4, .0042), (.6, .0044)]): K.key(o, 'location', t+dt_, l+V((0, y, 0)))

def lift(t, a, d=.35): return K.smooth((t-a)/d)
up_t = {2: 9.30, 1: 9.42, 3: 9.52, 0: 9.72, 4: 9.95}
def tube(i, t):
    base = .045*(1+.06*noise.noise(V((t*9, i*3.3, 2)))); u = lift(t, up_t[i], .3); hi = .40*(1+.03*noise.noise(V((t*9, i*3.3, 2))))
    if 0 < t-up_t[i] < .34: u *= .45+.55*(noise.noise(V((t*26, i*5.1, 7))) > -.12)
    if i == 1: return .03+.30*u*(t < up_t[1]+.5)
    return base+(hi-base)*u
K.tubes(tube, T)
def ramp(o, pts):
    for t, e in pts: l = getattr(o, 'data', o); l.energy = e; l.keyframe_insert('energy', frame=K.fr(t))
k1 = K.light('AREA', W(.60, -.20, .40), 2.0, (1, .70, .40), .13, W(.0, -.10, .25), 'k_lamp'); ramp(k1, [(0, 1.7), (2.2, 1.9), (4.6, 1.5), (5.4, .50), (8.36, .50), (8.52, 1.5), (8.8, 1.2), (12, 1.0)])
k2 = K.light('AREA', W(-.42, .16, .46), 1.0, (.55, .74, 1), .10, W(.0, -.1, .15), 'k_rim'); ramp(k2, [(0, 1.0), (5.0, .5), (9.5, .5), (10, 1.0), (12, 1.0)])
k6 = K.light('AREA', W(-.30, -.155, .62), .5, (1, .74, .47), .055, W(.037, -.082, .335), 'k_keys'); ramp(k6, [(0, 0), (4.6, 0), (5.6, .30), (8.36, .30), (8.52, .75), (12, .75)])
k3 = K.light('AREA', W(-.34, -.30, .62), .25, (1, .80, .55), .05, W(-.056, -.14, .37), 'k_edge'); ramp(k3, [(0, .05), (1.8, .15), (2.4, .55), (4.4, .45), (5.4, .03), (12, .03)]); k3.data.shape = 'RECTANGLE'; k3.data.size, k3.data.size_y = .035, .42
glint = K.light('AREA', W(-.42, -1.25, .47), .10, (1, .68, .36), .10, W(.03, -.08, .33), 'refl_lamp'); ramp(glint, [(0, .05), (5, .10), (8.36, .10), (8.52, .16), (8.8, .10)])

random.seed(11); GL_ = []; ROWS = [(z, 8.50+.11*i, (1, .60, .28) if i < 3 else (1, .72, .42) if i < 6 else (.82, .92, 1), 10 if i < 6 else 8, .044 if i < 6 else .032) for i, z in enumerate((.22, .38, .54, .70, .86, 1.02, 1.18, 1.32))]
def globe(p, col, e, r, a, tube=0):
    n = 12; v = [(r*math.sin(math.pi*i/8)*math.cos(2*math.pi*k/n)*(1+tube*9), r*math.sin(math.pi*i/8)*math.sin(2*math.pi*k/n), r*math.cos(math.pi*i/8)) for i in range(9) for k in range(n)]
    me = D.meshes.new('p_globe'); me.from_pydata(v, [], [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(8) for k in range(n)]); m = D.materials.new('p_globe屏'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); nt.links.new(em.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; me.materials.append(m)
    o = add(D.objects.new('p_globe', me)); o.location = p; o.rotation_euler = (0, 0, math.atan2(p[0], -p[1])); o.visible_shadow = False; o.visible_diffuse = False; o.visible_volume_scatter = False
    for t, q in ((0, 0), (a, 0), (a+.04, 1.3), (a+.08, .25 if tube else .9), (a+.15, 1.1), (a+.3, 1), (12, 1)): em.inputs[1].default_value = e*q; em.inputs[1].keyframe_insert('default_value', frame=K.fr(t))
    GL_.append((a, o)); return o
for k_, (z, a0, col, e, r_) in enumerate(ROWS):
    for q_ in range(8):
        th = math.radians(5+5.2*q_+(k_ % 2)*2+random.uniform(-1.5, 1.5)); rr = random.uniform(2.6, 3.0); o = globe((-rr*math.sin(th), -rr*math.cos(th), z+random.uniform(-.02, .02)), col, e*random.uniform(.8, 1.15), r_, a0+.03*q_, k_ > 5 and .22); o.visible_camera = False

for j_, (x, y, z, w_, h_, e, col, a) in enumerate(((-.15, -2.0, .42, .16, .10, .10, (1, .70, .40), 8.72), (-.62, -2.5, .62, .18, .10, .14, (1, .74, .44), 9.02), (-1.05, -2.7, .88, .20, .11, .18, (1, .76, .48), 9.30), (-.45, -3.0, 1.12, 1.15, .05, .22, (.78, .92, 1), 9.62), (-1.30, -3.1, 1.34, 1.15, .05, .26, (.80, .93, 1), 9.95))):
    l = K.light('AREA', W(x, y, z), 0, col, w_, W(.04, -.08, .30), f'refl_{j_}'); l.data.shape = 'RECTANGLE'; l.data.size, l.data.size_y = w_, h_; ramp(l, [(0, 0), (a, 0), (a+.05, e*1.2), (a+.09, e*(.9 if j_ < 3 else .15)), (a+.16, e*(1 if j_ < 3 else 1.1)), (a+.3, e), (12, e)])
sp = K.light('SPOT', (.22, 3.5, 2.38), 8, (1, .78, .5), .06, (.22, 3.5, .7), 'spot_paul', 78); ramp(sp, [(0, 4), (9.02, 4), (9.12, 26), (9.3, 22)])
sq = K.light('SPOT', (-1.35, -2.15, 2.38), 3, (1, .78, .5), .06, (-1.35, -2.15, .7), 'spot_cards', 74); ramp(sq, [(0, 3), (9.12, 3), (9.27, 30), (9.45, 26)])
lamp = D.objects['灯_吧台小灯']; ramp(lamp, [(0, 2.0), (8.38, 2.0), (8.52, 8), (8.8, 6.5)])
sh = next(n for n in D.objects['吧台小灯_灯罩'].material_slots[0].material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']; e0 = sh.default_value
for t, k in ((0, .45), (8.38, .45), (8.52, 1.25), (8.8, 1.05)): sh.default_value = e0*k; sh.keyframe_insert('default_value', frame=K.fr(t))

for j, (z, a, e) in enumerate(((.935, 8.66, 6), (1.30, 8.98, 6), (1.64, 9.30, 5))):
    l = K.light('AREA', (-3.20, 2.55, z), e, (1, .66, .33), .03, None, f'tier_{j}'); l.data.shape = 'RECTANGLE'; l.data.size, l.data.size_y = 2.2, .03; l.visible_glossy = False
    d = V((-.30, 0, .22)).normalized(); x = V((0, 1, 0)); l.rotation_euler = Matrix((x, (-d).cross(x), -d)).transposed().to_euler()
    ramp(l, [(0, e*.02), (a, e*.02), (a+.16, e*1.15), (a+.34, e), (12, e)])
bulbs = sorted([o for o in D.objects if o.name.startswith('彩灯泡')], key=lambda o: -o.matrix_world.translation.y)
for i, o in enumerate(bulbs):
    m = o.material_slots[0].material.copy(); o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']; e = b.default_value; a = 9.36+.5*i/len(bulbs)
    for t, k in ((0, .05), (a, .05), (a+.08, 3.2), (a+.3, 1.9), (12, 1.7)): b.default_value = e*k; b.keyframe_insert('default_value', frame=K.fr(t))

random.seed(407); dm = D.meshes.new('p_mote'); r = .00022; dm.from_pydata([(r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)], [], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); dm.materials.append(K.mat('p_mote', (.45, .40, .33), .9))
for i in range(130):
    o = add(D.objects.new('p_mote', dm)); p = V((random.uniform(-.22, .34), random.uniform(-.34, .03), random.uniform(.02, .62))); s = random.uniform(.5, 1.5); o.scale = (s, s, s); d = V((random.uniform(-.02, .02), random.uniform(-.02, .02), random.uniform(-.016, .010)))
    for t in range(0, 15, 2): o.location = p+d*t*.8+V((noise.noise((t*.5, i, 0)), noise.noise((t*.5, i, 4)), noise.noise((t*.5, i, 8))))*.03; o.keyframe_insert('location', frame=K.fr(t))

for i in range(46):
    o = add(D.objects.new('p_mote', dm)); u = random.random(); t0 = 2.40+.42*u; p = V((-.056+random.gauss(0, .009), -.150, .455-.17*u)); vx, vy = random.gauss(.008, .012), -random.uniform(.004, .03); s = random.uniform(.25, .8); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=K.fr(t0)-1); o.scale = (s, s, s); o.keyframe_insert('scale', frame=K.fr(t0))
    for k in range(0, 9): a = k*.3; o.location = p+V((vx*a*(1+.3*a), vy*a, -.035*a-.012*a*a))+V((noise.noise((a, i, 0)), noise.noise((a, i, 4)), 0))*.012; o.keyframe_insert('location', frame=K.fr(t0+a))

for n in [o for o in D.objects if o.name.startswith('吧台空杯_3_')]:
    l = n.location.copy()
    for t, d in ((.60, 0), (.64, .0011), (.70, 0), (.75, .0005), (.80, 0)): K.key(n, 'location', t, l+V((0, 0, d)))

C = [
 (0,    (.392, -.262, .038), (.262, -.120, .004), 75, .10, (.285, -.140, .006), 1.),
 (.9,   (.340, -.420, .058), (.165, -.112, .018), 72, .10, (.170, -.195, .008), 1.),
 (1.6,  (.170, -.560, .110), (.020, -.130, .078), 68, .10, (.0, -.220, .02), 1.),
 (2.25, (.075, -.900, .350), (-.022, -.110, .345), 70, .09, (-.056, -.150, .37), 2.2),
 (3.10, (.050, -.880, .385), (-.024, -.110, .352), 72, .09, (-.056, -.150, .38), 2.2),
 (3.75, (.085, -.840, .405), (-.026, -.100, .356), 71, .10, (-.056, -.120, .40), 2.2),
 (4.70, (.140, -.700, .395), (-.014, -.085, .345), 71, .11, (-.050, -.095, .38), 1.8),
 (5.60, (.185, -.510, .365), (.006, -.080, .318), 72, .11, (.02, -.085, .34), 1.),
 (6.90, (.200, -.400, .335), (.022, -.080, .312), 76, .10, (.03, -.085, .335), 1.),
 (8.15, (.215, -.330, .300), (.040, -.080, .312), 78, .10, (.040, -.085, .325), 1.),
 (8.90, (.265, -.480, .185), (.112, -.040, .270), 72, .13, (.092, -.085, .30), .55),
 (9.55, (.255, -.500, .215), (.110, -.020, .330), 70, .13, (.075, -.085, .33), .55),
 (10.05, (.200, -.440, .300), (.060, -.080, .345), 74, .12, (.040, -.085, .335), 1.),
 (10.45, (.150, -.380, .345), (.036, -.080, .322), 78, .10, (.037, -.085, .335), 1.),
 (11.15, (.110, -.330, .345), (.026, -.080, .314), 82, .09, (.026, -.085, .330), 1.),
 (end,  (.070, -.262, .336), (.016, -.081, .315), 88, .07, (.015, -.087, .326), 1.)]
cd = D.cameras.new('CAM_'+T); cam = D.objects.new('CAM_'+T, cd); S.collection.objects.link(cam); S.camera = cam; cam.rotation_mode = 'QUATERNION'
cd.sensor_width = 36; cd.clip_start = .004; cd.clip_end = 80; cd.dof.use_dof = True; cd.dof.aperture_blades = 0; cd.dof.aperture_ratio = 1.33
tr = lambda i: [(k[0], W(k[i])) for k in C]; sc = lambda i: [(k[0], V((k[i], 0, 0))) for k in C]
CP, CL, CF, CZ, CH, CS = tr(1), tr(2), tr(5), sc(3), sc(4), [(k[0], V((k[6], 0, 0))) for k in C]; q0 = None
for f in range(0, NF+2):
    t = (f-1)/30; n = lambda s, a: noise.noise(V((t*s, 51.1+a, 1.7)))+.4*noise.noise(V((t*s*3.1, 21.7+a, 9.2))); h = max(0, glide(CH, t).x)
    p = glide(CP, t)+V((n(.45, 1), n(.45, 2), n(.5, 3)))*.012*h; d = glide(CL, t)-p
    q = d.to_track_quat('-Z', 'Y') @ Euler((math.radians(.9*h*n(.7, 4)), math.radians(.9*h*n(.7, 5)), math.radians(.8*h*n(.5, 6)))).to_quaternion()
    if q0 and q.dot(q0) < 0: q.negate()
    q0 = q; cam.location = p; cam.rotation_quaternion = q; cd.lens = glide(CZ, t).x
    z_ = cd.dof.focus_distance = max(.03, (glide(CF, t)-p).dot(d.normalized())); cd.dof.aperture_fstop = max(2.8, min(13, 16*glide(CS, t).x*cd.lens**2/(.05*(z_*1000)**2)))
    for o, pth in ((cam, 'location'), (cam, 'rotation_quaternion'), (cd, 'lens'), (cd.dof, 'focus_distance'), (cd.dof, 'aperture_fstop')): o.keyframe_insert(pth, frame=f)

if os.environ.get('S04_CHECK'):
    for f in (*range(1, 90, 12), *range(94, 154, 4), 200, 300):
        A = RA[f]; t = (f-1)/30; sx = shove(t)[0]; ins = (np.abs(A[2:-2, 0]-sx) < .095) & (A[2:-2, 2] < .53) & (A[2:-2, 1] > -.0815+.0035) & (A[2:-2, 1] < .075); l = np.linalg.norm(np.diff(A, axis=0), axis=1); hm = (shove_m(t) @ hand(t)).inverted(); loc = np.array([tuple(hm @ V(a)) for a in A[:-4]]); hit = (np.abs(loc[:, 0]) < .020) & (np.abs(loc[:, 2]) < .10) & (np.abs(loc[:, 1]) < .02); mid = A[NN//4:-NN//4]; chord = A[0]+(A[-1]-A[0])*np.linspace(0, 1, NN)[:, None]
        F_ = np.concatenate([A[:-1]+(A[1:]-A[:-1])*u for u in (0, .33, .67)]); ix = np.concatenate([np.arange(NN-1)+u for u in (0, .33, .67)]); dd = np.linalg.norm(F_[:, None]-F_[None], axis=2); dd[np.abs(ix[:, None]-ix[None]) < 4] = 9; print(f'ROPE self f{f} closest strands {dd.min()*1000:.1f}mm (touch = 7.8)')
        cv = np.linalg.norm(A[2:]-2*A[1:-1]+A[:-2], axis=1)/np.linalg.norm((A[2:]-A[:-2])/2, axis=1)**2
        print(f'ROPE f{f} below bar {max(0, (R-A[:, 2].min())*1000):.2f}mm in shell {int(ins.sum())} in handset {int(hit.sum())} stretch {l.max()/seg:.3f} sag {float((chord[:, 2]-A[:, 2]).max())*100:.1f}cm lying {(A[:, 2] < R+.001).mean()*100:.0f}% tightest bend r {1000/cv.max():.0f}mm speed handset end {np.linalg.norm(RA[f][-1]-RA[f-1][-1])*30:.2f} middle {np.linalg.norm(RA[f][NN//2]-RA[f-1][NN//2])*30:.2f} m/s')
if os.environ.get('S04_CHECK'):
    from bpy_extras.object_utils import world_to_camera_view as W2C
    S.render.resolution_x, S.render.resolution_y = 1920, 1080
    for f in (262, 270, 280, 290, 300, 310, 330, 350):
        S.frame_set(f); cl = Win(cam.matrix_world.translation); hit = []
        for a, o in GL_:
            g_ = V(o.location); y0 = -.0805; m_ = V((g_.x, 2*y0-g_.y, g_.z)); u = (y0-cl.y)/(m_.y-cl.y); q = cl+(m_-cl)*u; w_ = W2C(S, cam, W(q))
            if 0 < w_.x < 1 and 0 < w_.y < 1 and abs(q.x) < .095 and .24 < q.z < .53: hit.append((a < (f-1)/30, -.003 < q.x < .077 and .287 < q.z < .387, round(q.z, 2)))
        print('GLINT', f, 'lamps lit whose image is in the picture', sum(h[0] for h in hit), 'on the key plate', sum(h[0] and h[1] for h in hit), 'heights', sorted({h[2] for h in hit if h[0]}))
    for f in range(1, NF+1, 9):
        S.frame_set(f); y = [W2C(S, cam, hs.matrix_world @ V(b)) for b in hs.bound_box]; vis = all(v.z > 0 for v in y) and min(v.x for v in y) < 1 and max(v.x for v in y) > 0 and min(v.y for v in y) < 1 and max(v.y for v in y) > 0
        dg = bpy.context.evaluated_depsgraph_get(); m = cam.matrix_world; near = []
        for u, w in ((.5, .5), (.2, .5), (.8, .5), (.5, .2), (.5, .8), (.85, .85), (.15, .85), (.85, .2)):
            h, l, _, _, o, _ = S.ray_cast(dg, m.translation, m.to_quaternion() @ V(((u-.5)*36/cd.lens, (w-.5)*20.25/cd.lens, -1))); g = m.translation.copy(); k = 0
            while h and o.name.startswith(('smoke', 'p_mote', 'p_hose_path')) and k < 4: g = l+(l-m.translation).normalized()*.001; h, l, _, _, o, _ = S.ray_cast(dg, g, (l-m.translation).normalized()); k += 1
            near.append(f'{o.name[:16]}@{(l-m.translation).length:.2f}' if h else '-')
        print('VIEW', f, 'handset' if vis else '       ', 'f/%.1f z%.2f' % (cd.dof.aperture_fstop, cd.dof.focus_distance), ' '.join(near))

PO = D.objects['PHONE_vault']; HO = D.objects['PHONE_hook']
for t, n, o, v in ((0, '沉重的铁壳电话在木吧台上拖过最后一掌宽，铁脚刮木头', PO, 1), (.0, '套着金属软管的电话线拖在台面上，哗啦啦的细碎金属声', hose, .6), (.62, '铁壳电话停住，铁脚咚地落稳', PO, 1), (.64, '旁边的小玻璃杯被震得叮一声', D.objects['吧台空杯_3_杯.001'], .4), (.66, '电话里的铃碗被震出很轻的一声余音', PO, .3), (.95, '软管在木头上慢慢停下来，最后一格金属扣咔', hose, .35),
    (2.38, '羊毛大衣袖子从胶木听筒上抹过去，沙的一声', hs, .6), (2.40, '听筒在叉簧里被压得轻轻磕了一下铁壳', hs, .3), (2.9, '灰落在木头上，几乎听不见', hs, .1), (LIFT-.08, '手握住胶木听筒', hs, .3), (LIFT, '听筒离开叉簧，铁钩弹起，咔嗒', HO, 1), (LIFT+.06, '弹簧余颤', HO, .4), (LIFT+.35, '金属软管从吧台上被提起来，一节一节离开木头', hose, .7), (LIFT+.9, '软管荡一下，磕在铁壳上', hose, .5), (4.7, '听筒贴到耳朵边，里面有很轻的拨号音', hs, .4),
    (8.38, '吧台小灯拧亮，嗒', lamp, .6), (8.66, '酒柜最下一层灯亮，继电器嗒', D.objects['酒瓶_10'], .5), (8.98, '酒柜第二层灯亮，嗒', D.objects['酒瓶_10'], .5), (9.30, '酒柜最上一层灯亮，嗒', D.objects['酒瓶_10'], .5), (9.36, '彩灯一颗颗通电，极细的一串嗒嗒声', bulbs[14], .3), (9.02, '牌桌灯亮，嗒', sq, .6)): K.sound(t, n, o, v)
for i, a in sorted(up_t.items(), key=lambda q: q[1]): K.sound(a, '日光灯管跳两下，亮不起来，灭了' if i == 1 else '日光灯启辉器叮叮两下，灯管嗡地亮了', D.objects[f'灯架_{i}'], .6)
for j, (i, t) in enumerate(DIAL): K.sound(t, '不锈钢按键按到底，咔，听筒里一声按键音' if j < 6 else '最后一颗钢键按到底，按住不放', D.objects[f'PHONE_key_{i}'], .8)
K.sound(11.44, '听筒里“嘟——”地响起来，一直响到切（接 05 场）', hs, 1)
sys.path.insert(0, K.CLUSTER+'/lib'); import look; look.wear(.6, skip=('p_bakelite', 'p_hose', 'p_iron', 'p_steel', 'p_key', 'p_bar', 'p_coin', 'p_ink', 'p_mote', 'smoke'))
K.finish()
