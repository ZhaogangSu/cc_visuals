"""render script"""
import sys, os; _h = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(_h, '..'), _h]; from props18 import *
import bmesh; from pistol import pistol; from cup import cup, steam
import time; _T = [time.time()]
def tick(n): t = time.time(); print('TAKE %5.1f s  %s' % (t - _T[0], n)); _T[0] = t
import common18; common18.sys = sys
rad = math.radians; N = begin(18); END = N / FPS; COL = S.collection; HIT = 13.8
C = V((-3.0, 2.62, .50))
def rod(r, h, loc, m=None, n=12):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=h); me = D.meshes.new('ROD'); bm.to_mesh(me); bm.free(); me.materials.append(m) if m else None; o = D.objects.new('ROD', me); COL.objects.link(o); o.location = loc; return o
at = lambda x, y, z=0.: C + V((x, y, z))
W = lambda x, y, z=0.: tuple(at(x, y, z))
hide('白大褂铺车', '白大褂', '筐里红鲷'); COVER = cover(); from floor18 import floor; from dress18 import dress; floor(patches=[(-3.4, 1.9, -1.5, 3.7)]); dress('tail', skip=('plastic_crate',)); S.cycles.max_bounces = max(S.cycles.max_bounces, 8); S.cycles.transmission_bounces = max(S.cycles.transmission_bounces, 8); S.cycles.transparent_max_bounces = max(S.cycles.transparent_max_bounces, 16)
tick('before: light warm lamp over the cup  cold  po')

hall(1, keys=[(0, .11), (7.6, .11), (10.5, .05), (13.4, .012), (18, .012)], fill=.008); tubes(0)
key = light('POINT', W(-.46, .16, .52), 1, (1, .70, .38), .03, W(.03, 0, .03), name='KEY'); anim(key.data, 'energy', [(0, 3.4), (7.5, 3.4), (8.4, 2.2), (10.2, .10), (18, .04)])
bounce = light('AREA', W(.5, -.5, .5), 1, (1, .84, .62), .5, W(0, 0, .03), name='BOUNCE'); bounce.visible_glossy = False; anim(bounce.data, 'energy', [(0, .7), (7.5, .7), (10, .08), (18, .02)])
cold = light('SPOT', W(.75, 1.05, .62), 1, (.60, .78, 1), .05, W(.02, 0, .03), spot=34, blend=.7, name='COLD'); anim(cold.data, 'energy', [(0, 0), (7.6, 0), (10.4, 9), (18, 7)])
def env(t): return track([(9.3, 0.), (9.9, .35), (11.2, .7), (12.5, 1.), (18, 1.)], t)
def flash(t, ph): x = (t * 1.05 + ph) % 1; return env(t) * (math.exp(-((x - .13) / .055) ** 2) + .85 * math.exp(-((x - .30) / .07) ** 2) + .05)
RED, BLUE = (1, .03, .015), (.025, .11, 1); BST = 9.75
def pulse(t, blue): return 0 if t < (BST + .55 if blue else BST - .1) else flash(t, .5 if blue else 0.)
POL = [((-2.9, 9.2, 2.7), (-2.6, 2.7, .4), 0, 480, .2, 26), ((-1.7, 9.4, 2.7), (-2.6, 2.7, .4), 1, 1100, .2, 26), ((-1.75, 3.55, .74), (-2.3, 2.72, .38), 0, 7, .05, 60), ((-2.80, 3.55, .74), (-2.3, 2.72, .38), 1, 15, .05, 60), ((-2.3, 3.95, 1.0), (-3.0, 2.6, .5), 1, 9, .06, 40), ((-2.55, 3.9, .9), (-3.0, 2.6, .5), 0, 4, .06, 40), ((-2.2, 7.5, 2.4), (-.9, 4.2, 1.1), 0, 60, .06, 26), ((-2.0, 7.6, 2.4), (-.9, 4.2, 1.1), 1, 130, .06, 26)]
for p, q, bl, e, sz, sp in POL:
    l = light('SPOT', p, 0, BLUE if bl else RED, sz, q, spot=sp, blend=.8, name='POLICE'); anim(l.data, 'energy', [(0, 0)] + [(f / FPS, e * pulse(f / FPS, bl)) for f in range(276, N + 1)])
def glow(name, col, x, y, z, w, h, bl, gain):
    """render script"""
    m = D.materials.new(name); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); o_ = n.nodes.new('ShaderNodeOutputMaterial'); e = n.nodes.new('ShaderNodeEmission'); t = n.nodes.new('ShaderNodeBsdfTransparent'); mx = n.nodes.new('ShaderNodeMixShader'); tc = n.nodes.new('ShaderNodeTexCoord'); gr = n.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'QUADRATIC_SPHERE'; e.inputs[0].default_value = (*col, 1); L = n.links.new; L(tc.outputs['Object'], gr.inputs[0]); L(gr.outputs[1], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o_.inputs[0])
    me = D.meshes.new(name); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = D.objects.new(name, me); COL.objects.link(o); o.location = (x, y, z); o.scale = (w, h, 1); o.rotation_euler = (C + V((0, 0, .08)) - o.location).to_track_quat('Z', 'Y').to_euler(); o.visible_camera = o.visible_diffuse = o.visible_shadow = False
    for f in range(276, N + 1): e.inputs[1].default_value = gain * pulse((f - 1) / FPS, bl); e.inputs[1].keyframe_insert('default_value', frame=f)
    e.inputs[1].default_value = 0; e.inputs[1].keyframe_insert('default_value', frame=1); lin(n)
glow('GLOW_RED', RED, -3.35, 5.6, 2.75, 1.0, .75, 0, 34); glow('GLOW_BLUE', BLUE, -2.45, 5.6, 2.75, 1.0, .75, 1, 60)
BULB = mat('FARBULB', (1, .8, .55), .5, emit=60, emit_color=(1, .66, .34)); BULBC = mat('FARBULB_C', (1, 1, 1), .5, emit=45, emit_color=(.72, .86, 1))
for i, (x, y, z, w_) in enumerate(((-4.2, 17, 1.9, 1), (-.7, 19, 2.4, 1), (-3.3, 25, 1.6, 1), (-1.45, 14, 1.75, 1), (-5.2, 30, 2.3, 0), (-6.5, 9.5, 1.8, 1))):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=.032); me = D.meshes.new('FARBULB'); bm.to_mesh(me); bm.free(); me.materials.append(BULB if w_ else BULBC); o = D.objects.new('FARBULB', me); COL.objects.link(o); o.location = (x, y, z); rod(.004, 5.8 - z, (x, y, (5.8 + z) / 2 + .03), None, 6)
for i, (x, col, bl) in enumerate(((-3.35, RED, 0), (-2.95, BLUE, 1), (-1.55, RED, 0), (-1.15, BLUE, 1))):
    m = mat('GLOW_CAR%d' % i, col, .5, emit=0, emit_color=col); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=.16); me = D.meshes.new('GLOW_CAR'); bm.to_mesh(me); bm.free(); me.materials.append(m); o = D.objects.new('GLOW_CAR', me); COL.objects.link(o); o.location = (x, 45.5 + (i // 2) * .8, 1.75); emit_keys(m, [(0, 0)] + [(f / FPS, (420 if bl else 260) * pulse(f / FPS, bl)) for f in range(276, N + 1)])
for nm, p, e, c_, w, h_, bl in (('GUNHELD_KEY', (-2.30, 3.62, 1.92), 1.6, (.86, .93, 1), .04, .45, None), ('GUNHELD_RED', (-2.05, 5.10, 1.72), 9, RED, .05, .5, 0), ('GUNHELD_BLUE', (-.95, 3.05, 1.78), 16, BLUE, .05, .5, 1)):
    l = light('AREA', p, 0, c_, w, tuple(V(ANTHONY_MUZZLE_HIM) + V((.01, .07, 0))), name=nm); l.data.shape = 'RECTANGLE'; l.data.size_y = h_; l.data.spread = rad(40)
    if bl is None: anim(l.data, 'energy', [(0, 0), (11.3, 0), (11.95, e), (12.9, e), (13.2, 0), (18, 0)])
    else:
        anim(l.data, 'energy', [(0, 0)] + [(f / FPS, e * pulse(f / FPS, bl) * (11.3 < f / FPS < 13.2)) for f in range(276, N + 1)]); x0, y0, z0 = p
        for f in range(330, 400): k = ((f / FPS * 1.05 + (.5 if bl else 0)) % 1 - .22) / .25; l.location = (x0 + .30 * k, y0 + .22 * k, z0); l.keyframe_insert('location', frame=f)
        lin(l)
sw = light('AREA', (-2.75, 1.96, .80), 0, (1, .95, .88), .035, (-2.19, 2.665, .405), name='GUNSWEEP'); sw.data.shape = 'RECTANGLE'; sw.data.size_y = .24; anim(sw.data, 'energy', [(0, 0), (15.2, 0), (15.9, 1.1), (17.5, 1.1), (18, .7)])
for f in range(450, N + 1): sw.location.x = lerp(-2.80, -1.98, ease((f / FPS - 15.2) / 2.8)); sw.keyframe_insert('location', frame=f)
lin(sw)
GKEYS = [(0, 0), (12.2, 0), (13.3, 1), (18, 1)]
for nm, p, e, c_, w, h_, tw in (('GUNKEY', (-2.95, 3.40, 1.18), 4.2, (1, .955, .89), .05, .55, 0), ('GUNEDGE', (-1.62, 3.30, .74), 3.4, (.86, .93, 1), .03, .30, 0), ('GUNSOFT', (-2.78, 1.80, .86), .95, (.93, .96, 1), .16, .34, 0), ('GUNTOP', (-2.42, 3.02, 1.52), 5.5, (.93, .97, 1), .05, .60, 0), ('ICEBACK', (-2.36, 3.42, .60), 6.5, (.80, .91, 1), .60, .12, 0), ('GUNRAKE_A', (-2.74, 3.02, .56), 1.0, (1, .93, .86), .03, .16, 0), ('GUNRAKE_B', (-1.86, 2.98, .56), 1.0, (.92, .95, 1), .03, .16, 0), ('GRIPWARM', (-1.93, 2.06, .66), 1.3, (1, .74, .48), .07, .07, 0)):
    l = light('AREA', p, 1, c_, w, {'ICEBACK': (-2.29, 2.66, .372), 'GRIPWARM': (-2.18, 2.665, .405)}.get(nm, (-2.29, 2.75, .44)), name=nm); l.data.shape = 'RECTANGLE'; l.data.size_y = h_; l.data.spread = rad({'ICEBACK': 60, 'GRIPWARM': 24}.get(nm, 110)); anim(l.data, 'energy', [(t, e * k) for t, k in GKEYS])
tick('before: the table a fish crate')

def board_mat(name, a, b, wet):
    m = D.materials.new(name); m.use_nodes = True; n = m.node_tree; L = n.links.new; P = bsdf(m); tc = n.nodes.new('ShaderNodeTexCoord'); oi = n.nodes.new('ShaderNodeObjectInfo'); mp = n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.055, 1, 1); L(tc.outputs['Object'], mp.inputs[0]); ad = n.nodes.new('ShaderNodeVectorMath'); L(mp.outputs[0], ad.inputs[0]); sc = n.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 9; L(oi.outputs['Random'], sc.inputs[0]); L(sc.outputs[0], ad.inputs[1])
    def no(s, d, dist, vec): t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = s; t.inputs['Detail'].default_value = d; t.inputs['Distortion'].default_value = dist; L(vec, t.inputs['Vector']); return t.outputs[0]
    g = no(130, 8, .6, ad.outputs[0]); r = n.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .36, (*a, 1), .68, (*b, 1); L(g, r.inputs[0]); L(r.outputs[0], P.inputs['Base Color']); w = no(16, 3, .3, tc.outputs['Object'])
    mr = n.nodes.new('ShaderNodeMapRange'); [setattr(mr.inputs[i + 1], 'default_value', v) for i, v in enumerate((.42, .58, .055, .42 if wet else .5))]; L(w, mr.inputs[0]); L(mr.outputs[0], P.inputs['Roughness']); bm_ = n.nodes.new('ShaderNodeMapRange'); [setattr(bm_.inputs[i + 1], 'default_value', v) for i, v in enumerate((.42, .58, .06, .7))]; L(w, bm_.inputs[0])
    bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0012; L(bm_.outputs[0], bp.inputs['Strength']); L(g, bp.inputs['Height']); L(bp.outputs[0], P.inputs['Normal']); P.inputs['Specular IOR Level'].default_value = .6; return m
WOOD = board_mat('CRATE_WET', (.008, .006, .005), (.052, .034, .022), True); WOOD2 = board_mat('CRATE_TIER', (.012, .008, .006), (.075, .046, .028), True); IRON = mat('NAIL', (.25, .17, .12), .5, metal=.8)
def board(x0, x1, y0, y1, z0, z1, m=WOOD, bev=.0022, rot=0., along='X'):
    me = D.meshes.new('BOARD'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); a, b, c = x1 - x0, y1 - y0, z1 - z0; s = (a, b, c) if along == 'X' else (b, a, c) if along == 'Y' else (c, b, a)
    bmesh.ops.scale(bm, vec=s, verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges, offset=min(bev, min(s) * .3), segments=2, affect='EDGES'); bm.to_mesh(me); bm.free(); me.materials.append(m); o = D.objects.new('BOARD', me); COL.objects.link(o); o.location = at((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); o.rotation_euler = {'X': (0, 0, rot), 'Y': (0, 0, math.pi / 2 + rot), 'Z': (0, math.pi / 2, rot)}[along]; return o
R = random.Random(9); X, Y0, Y1 = .295, -.262, .285; k = 5; w_ = (Y1 - Y0) / k
for i in range(k):
    board(-X, X, Y0 + i * w_ + .0014, Y0 + (i + 1) * w_ - .0014, -.019, 0, rot=R.uniform(-.002, .002))
    for sx in (-1, 1):
        for q in (.25, .75):
            rod(.0032, .002, W(sx * (X - .018), Y0 + (i + q) * w_, .0002), IRON, 16)
for j in range(4):
    z1 = -.022 - j * .118; z0 = max(-.497, z1 - .108); board(-X + .006, X - .006, Y0 + .004, Y0 + .02, z0, z1); board(-X + .006, X - .006, Y1 - .02, Y1 - .004, z0, z1); board(Y0 + .02, Y1 - .02, -X + .006, -X + .02, z0, z1, along='X') if 0 else None
    for sx in (-1, 1): o = board(0, Y1 - Y0 - .044, 0, .014, z0, z1); o.location = at(sx * (X - .013), (Y0 + Y1) / 2, (z0 + z1) / 2); o.rotation_euler = (0, 0, math.pi / 2)
for sx in (-1, 1): board(sx * (X - .045) - .018, sx * (X - .045) + .018, Y0 - .009, Y0 + .004, -.497, -.022, along='Z')

WATER = mat('MELT', (.96, .98, 1), .01, trans=1., ior=1.33); SCALE = mat('SCALE', (.75, .72, .72), .18, metal=.6, coat=1)
def blob(name, m, seg=14, rings=8):
    me = D.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1); bm.to_mesh(me); bm.free(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(m); return me
DEWM = D.materials.new('MELT_DEW'); DEWM.use_nodes = True; _n = DEWM.node_tree; _n.nodes.clear(); _o, _x, _t, _g, _f = (_n.nodes.new('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfGlossy', 'Fresnel')); _t.inputs[0].default_value = (.96, .97, .98, 1); _g.inputs['Roughness'].default_value = .01; _f.inputs[0].default_value = 1.36
for a, b in ((_f.outputs[0], _x.inputs[0]), (_t.outputs[0], _x.inputs[1]), (_g.outputs[0], _x.inputs[2]), (_x.outputs[0], _o.inputs[0])): _n.links.new(a, b)
DEW = blob('DEW', DEWM); DROP = blob('DROP', WATER); DISC = blob('SCALEDISC', SCALE, 10, 5)
for i in range(210):
    x, y = R.uniform(-X + .01, X - .01), R.uniform(Y0 + .01, Y1 - .01); z = 0.
    if -.105 < x < .215 and -.105 < y < .095 or math.hypot(x + .17, y - .10) < .055: continue
    s = R.choice((.0008, .0012, .0016, .0022, .003)) * R.uniform(.8, 1.25); o = D.objects.new('DROP', DROP if i % 9 else DISC); COL.objects.link(o); o.location = at(x, y, z + s * .1); o.scale = (s * R.uniform(.9, 1.5), s, s * .42) if i % 9 else (.0026, .0022, .00025); o.rotation_euler = (0, 0, R.uniform(0, 6))
tick('before: the place laid for him')

NP = mat('NAPKIN', (.80, .79, .76), .9, bump=.35, bump_scale=900); NX, NZ = .045, .0052; _n = NP.node_tree; _tc = _n.nodes.new('ShaderNodeTexCoord'); _c = None
def stain(n, cx, cy, r0, w, a, prev):
    """render script"""
    def M(op, x, y=0.):
        q = n.nodes.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: n.links.new(v, q.inputs[i])
        return q.outputs[0]
    sp = n.nodes.new('ShaderNodeSeparateXYZ'); n.links.new(_tc.outputs['Object'], sp.inputs[0]); dx, dy = M('SUBTRACT', sp.outputs[0], cx), M('SUBTRACT', sp.outputs[1], cy); no = n.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 70; no.inputs['Detail'].default_value = 5; n.links.new(_tc.outputs['Object'], no.inputs['Vector']); d = M('ADD', M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dy, dy))), M('MULTIPLY', M('SUBTRACT', no.outputs[0], .5), .0035)); q = M('DIVIDE', M('SUBTRACT', d, r0), w); ring_ = M('EXPONENT', M('MULTIPLY', M('MULTIPLY', q, q), -1.)); br = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', no.outputs[0], .40), 6.), .12), 1.); inn = M('MULTIPLY', M('LESS_THAN', d, r0), .10); f = M('MULTIPLY', M('ADD', M('MULTIPLY', ring_, br), inn), a); mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; n.links.new(f, mx.inputs[0]); mx.inputs[7].default_value = (.36, .19, .08, 1)
    if prev is None: mx.inputs[6].default_value = (.80, .79, .76, 1)
    else: n.links.new(prev, mx.inputs[6])
    return mx.outputs[2]
_c = stain(_n, -.030, -.014, .0315, .0011, .85, None); _c = stain(_n, .004, .001, .0325, .0016, .55, _c); _n.links.new(_c, bsdf(NP).inputs['Base Color'])
def napkin(x0, x1, y0, y1, z0, th, seed):
    """render script"""
    A, B_ = 150, 96; bm = bmesh.new(); G = []; g = random.Random(seed); ph = [g.uniform(0, 6) for _ in range(4)]
    for i in range(A + 1):
        row = []
        for j in range(B_ + 1):
            u, v = i / A, j / B_; x, y = lerp(x0, x1, u), lerp(y0, y1, v); ed = min(x - x0, x1 - x, y - y0, y1 - y); z = th * max(0, 1 - max(0, 1 - ed / .0022) ** 2) ** .5; bd = min(x - x0, x1 - x, y - y0, y1 - y)
            z += .00045 * math.sin(x * 47 + ph[0]) * math.sin(y * 39 + ph[1]) + .0003 * math.sin(x * 110 + y * 60 + ph[2]); z -= .00035 if .0085 < bd < .0125 and (int((x + y) / .0018) % 2 == 0) else 0
            z -= .0007 * math.exp(-((x) / .0016) ** 2) + .0007 * math.exp(-((x - (x0 + x1) / 2 - .03) / .0014) ** 2)
            row.append(bm.verts.new((x, y, max(0, z))))
        G.append(row)
    for i in range(A):
        for j in range(B_): bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])).smooth = True
    me = D.meshes.new('NAPKIN'); bm.to_mesh(me); bm.free(); me.materials.append(NP); o = D.objects.new('NAPKIN', me); COL.objects.link(o); o.location = at(0, 0, z0); return o
napkin(-.088, .198, -.090, .080, .0002, .0026, 1); napkin(-.0872, .1968, -.0905, .0785, .0026, .0026, 2)
CUP = cup(); CUP.location = at(0, 0, NZ); CUP.rotation_euler = (0, 0, -2.25); ST = steam(CUP, n=3, strength=.75)
CUP2 = cup(full=False); t2 = 4.25
def slide2(t): u = min(1, max(0, (t - t2) / 1.05)); d = max(0, t - t2 - 1.05); x = .120 + .42 * (1 - u) ** 2.2; return dict(loc=at(x, 0, NZ if x < .165 else lerp(NZ, .0006, min(1, (x - .165) / .04))), rot=(0, (-.045 * math.exp(-d / .10) * math.cos(d * 38) if d > 0 else -.02 * u), .35 + .5 * (1 - u)), hide=False)
bake(CUP2, slide2, t2 - .04, t2 + 1.8)
PL = mat('LID_PLASTIC', (.82, .83, .82), .22, coat=.3); prof = [(.0472, .0002), (.0478, .0014), (.0472, .0034), (.0462, .0042), (.0460, .0092), (.0448, .0106), (.0425, .0100), (.0418, .0062), (.0405, .0052), (.012, .0054), (.0002, .0056)]
from cup import _lathe
LID = D.objects.new('LID', None); COL.objects.link(LID); _lathe(prof, 96, 'LID_BODY', PL, LID, COL); LID.location = at(-.172, .098, 0); LID.rotation_euler = (0, .0, .4)
for i in range(16): a, q = R.uniform(0, 6.283), R.uniform(0, .037); s_ = R.uniform(.0006, .0016); o = D.objects.new('DROP', DROP); COL.objects.link(o); o.location = LID.location + V((q * math.cos(a), q * math.sin(a), .0056)); o.scale = (s_, s_, s_ * .45)

ST_W = board_mat('STIRRER', (.42, .27, .14), (.62, .44, .26), False); o = board(-.045, .095, -.0605, -.0545, NZ + .0002, NZ + .0016, ST_W, .0005)

def sachet():
    w, h = .062, .040; A, B_ = 90, 60; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UV'); G = []
    for i in range(A + 1):
        G.append([])
        for j in range(B_ + 1):
            u, v = i / A, j / B_; X_, Y_ = (u - .5) * w, (v - .5) * h; ed = min(u, 1 - u) * w; e2 = min(v, 1 - v) * h; k_ = max(0, min(1, (ed - .006) / .010)); k2 = max(0, min(1, e2 / .009)); z = .0009 + .0052 * (ease(k_) * (1 - (1 - k2) ** 2)) * (1 + .10 * math.sin(X_ * 260 + 1) * math.sin(Y_ * 300)) + (.00022 * math.sin(Y_ * 2600) if ed < .006 else 0) + .0003 * math.sin(X_ * 700 + Y_ * 420) * k_ * (1 - k_) * 4; G[-1].append(bm.verts.new((X_, Y_, z)))
    for i in range(A):
        for j in range(B_):
            f = bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / A, b / B_)
    me = D.meshes.new('SACHET'); bm.to_mesh(me); bm.free(); import numpy as np; W_, H_ = 620, 400; im = np.ones((H_, W_, 4), np.float32); im[..., :3] = (.90, .90, .88); y, x = np.mgrid[0:H_, 0:W_]; u, v = x / W_, y / H_; bl = (.10, .27, .58)
    im[(abs(v - .82) < .045) | (abs(v - .18) < .045) | (abs(v - .74) < .008) | (abs(v - .26) < .008), :3] = bl; d = np.hypot((u - .5) * 1.55, v - .5); im[(abs(d - .17) < .010), :3] = bl
    for j in (-1, 0, 1): im[(d < .14) & (abs(v - .5 - j * .06 - .018 * np.sin(u * 60)) < .013), :3] = bl
    g_ = D.images.new('SACHET_ART', W_, H_); g_.pixels.foreach_set(im.ravel()); g_.pack(); m = mat('SACHET', (.9, .9, .88), .55); n = m.node_tree; tx = n.nodes.new('ShaderNodeTexImage'); tx.image = g_; n.links.new(tx.outputs[0], bsdf(m).inputs['Base Color']); me.materials.append(m); o = D.objects.new('SACHET', me); COL.objects.link(o); return o
SG = sachet(); t1 = 2.0
def slide1(t): u = min(1, max(0, (t - t1) / .9)); x = .025 - .40 * (1 - u) ** 2.3; return dict(loc=at(x, -.0325 - .0, NZ if x > -.05 else lerp(NZ, .0004, min(1, (-.05 - x) / .05))), rot=(0, 0, .42 * (1 - u) ** 1.3 - .05 * math.sin(u * 3.14)))
bake(SG, slide1, t1 - .04, t1 + 1)
co = D.materials[CUP['coffee']].node_tree; amp, pha = co.nodes['AMP'].outputs[0], co.nodes['PHASE'].outputs[0]
THUD = [8.95, 9.75, 10.35, 10.9, 11.4, 11.9, 12.4, 12.9]
def trem(t): return .13 * math.exp(-t / .7) + .10 * math.exp(-max(0, t - t1 - .8) / .2) * (t > t1 + .8) + .22 * math.exp(-max(0, t - t2 - 1.0) / .3) * (t > t2 + 1.0) + sum((.55 + .06 * i) * min(1, (t - a) / .05) * math.exp(-(t - a) / .38) for i, a in enumerate(THUD) if 0 <= t - a < 2.4) + track([(0, .008), (8.8, .01), (10.5, .10), (12.8, .2), (18, .1)], t)
for f in range(1, N + 1): amp.default_value = trem((f - 1) / FPS); amp.keyframe_insert('default_value', frame=f)
for t in (0, END): pha.default_value = -t * 26; pha.keyframe_insert('default_value', frame=fr(t))
lin(co)
for i in range(3):
    n = D.materials['STEAM%d' % i].node_tree; v, lv, sv = (n.nodes[k].outputs[0] for k in ('T', 'LEAN', 'S')); acc = 3 + i * 5.
    for f in range(1, N + 1, 2):
        t = (f - 1) / FPS; acc += 2 / FPS * track([(0, 1.05), (7.4, 1.05), (8.0, .35), (9, .5), (18, .7)], t); v.default_value = acc; v.keyframe_insert('default_value', frame=f); lv.default_value = track([(0, 0), (7.4, .0), (8.5, 1.05), (9.6, .92), (18, 1.05)], t) + .06 * math.sin(t * 2.1 + i); lv.keyframe_insert('default_value', frame=f); sv.default_value = .75 * track([(0, 1), (7.6, 1), (10, .6), (18, .5)], t); sv.keyframe_insert('default_value', frame=f)
    lin(n)
tick('before: the pistol')

B = V((-2.3, 2.75, 0)); ICE = .372; PHI, TH = rad(-20), rad(70)
GUN = pistol(font('serif')); GUN.rotation_mode = 'QUATERNION'
def gunrot(th, lean=0.):
    n = V((math.sin(PHI), -math.cos(PHI), 0)); r_ = V((math.cos(PHI), math.sin(PHI), 0)); x = -math.cos(th) * r_ - math.sin(th) * V((0, 0, 1)); M = Matrix((x, n, x.cross(n))).transposed(); return Matrix.Rotation(lean, 3, r_) @ M
TIP = V((.189, 0, -.004)); HOLE = V((-2.322, 2.690, ICE - .046)); LIE = V((-2.324, 2.682, ICE - .042)); TOP = .46; T0 = HIT - .43
def lying():
    f = V((-math.cos(PHI) * math.cos(rad(33)), -math.sin(PHI) * math.cos(rad(33)), -math.sin(rad(33)))); sd = V((0, 0, 1)).cross(f).normalized(); return Matrix.Rotation(rad(36), 3, f) @ Matrix((f, sd, f.cross(sd))).transposed()
def gunpose(t):
    if t < HIT:
        u = max(0, t - T0) / (HIT - T0); th = TH - 2 * math.pi * (1 - u) * 1.0; M = gunrot(th, lerp(.5, .10, u)); cen = V((.085, 0, -.03)); end = HOLE - gunrot(TH, .10) @ TIP + gunrot(TH, .10) @ cen; H = .5 * 9.8 * (HIT - T0) ** 2; c_ = end + V((0, 0, H * (1 - u * u) + .0)) + V((.24, .22, 0)) * (1 - u); return c_ - M @ cen, M
    d = t - HIT; w = math.exp(-d / .13) * math.sin(d * 52); k = min(1, max(0, d - .10) / TOP); e = d - .10 - TOP; g_ = k ** 2.3 - (.055 * math.exp(-e / .11) * abs(math.sin(e * 21)) if e > 0 else 0)
    q = (gunrot(TH + .055 * w * (1 - k), .10 + .03 * w * (1 - k))).to_quaternion().slerp(lying().to_quaternion(), g_); M = q.to_matrix(); return HOLE.lerp(LIE, g_) - M @ TIP + V((0, 0, .008 * math.exp(-d / .08) * math.cos(d * 40) - .0025 * ease((d - .8) / 3.4))), M
def held(t):
    """render script"""
    d = (V(ANTHONY_AT_HIM) - V(ANTHONY_MUZZLE_HIM)).normalized(); edge = V(ANTHONY_MUZZLE_HIM) - d * .046 + V((0, 0, -.018)); side = d.cross(V((0, 0, 1))).normalized(); tf = 12.93
    def pose(t):
        k = 1 - ease((t - 12.3) / .3); d_ = (d + V((.012 * noise(t, 5, 1.6), 0, .016 * noise(t, 4, 1.4))) * k).normalized(); a = track([(0, 0), (12.25, 0), (12.45, .13), (12.58, .10), (tf + .1, .95)], t); xc = track([(0, .145), (12.5, .145), (tf + .1, .055)], t); M = Matrix.Rotation(-a, 3, side) @ d_.to_track_quat('X', 'Z').to_matrix(); return edge - M @ V((xc, 0, -.018)), M
    if t <= tf: return pose(t)
    cm = V((.085, 0, -.03)); p0, M0 = pose(tf); p1, _m1 = pose(tf - .034); u = t - tf; c0 = p0 + M0 @ cm; v = (c0 - (p1 + _m1 @ cm)) / .034; M = Matrix.Rotation(-6.5 * u, 3, side) @ M0; return c0 + v * u - V((0, 0, 4.9 * u * u)) - M @ cm, M
pq = None
for f in range(round(fr(10.5)), N + 1):
    t = (f - 1) / FPS; p, M = gunpose(t) if t >= T0 else held(t); q = M.to_quaternion()
    if pq and q.dot(pq) < 0: q.negate()
    pq = q.copy(); GUN.location = p; GUN.rotation_quaternion = q; GUN.keyframe_insert('location', frame=f); GUN.keyframe_insert('rotation_quaternion', frame=f)
lin(GUN)
for o in GUN.children:
    for f, h_ in ((1, True), (round(fr(10.5)), False), (round(fr(13.26)), True), (round(fr(T0)), False)): o.hide_render = h_; o.keyframe_insert('hide_render', frame=f)
for n in GUN['frost_materials']:
    v = D.materials[n].node_tree.nodes['FROST'].outputs[0]
    for t, a in ((0, 0), (HIT + .2, 0), (15.3, .45), (18, 1.)): v.default_value = a; v.keyframe_insert('default_value', frame=fr(t))
    lin(D.materials[n].node_tree)

G2 = random.Random(21)
for i in range(40):
    x = G2.uniform(.01, .165); z = G2.uniform(-.0075, .001) if i % 3 else G2.uniform(-.019, -.011); y = .0117 if z > -.009 else (.0099 if x < .136 else .0085)
    if z < -.0095 and (x < .03 or .05 < x < .095): continue
    s = G2.choice((.0004, .0006, .0008, .0011, .0014)); o = D.objects.new('GUNDROP', DEW); COL.objects.link(o); o.parent = GUN; o.location = (x, y, z); o.rotation_euler = (0, 0, 0); a = G2.uniform(14.0, 16.6); sc = (s * G2.uniform(1., 1.5), s * .55, s); bake(o, lambda t, a=a, sc=sc: dict(scale=[max(1e-5, k * ease((t - a) / 1.1)) for k in sc], hide=t < a), 13.9, 18, 6)
for i, (z, a, sp) in enumerate(((-.0035, 14.7, .05), (-.006, 15.6, .04), (-.001, 16.4, .055), (-.0045, 17.1, .06))):
    o = D.objects.new('GUNRUN', DEW); COL.objects.link(o); o.parent = GUN
    bake(o, lambda t, z=z, a=a, sp=sp: (lambda x: dict(loc=(x, .0118, z + .0006 * math.sin(x * 300)), scale=(.0030, .0009, .0014), hide=not (a < t and x < .15)))(.012 + sp * max(0, t - a) * (1 + .5 * math.sin(t * 5))), 14.5, END, 1)
tick('before: the ice answers')

ICEM = mat('ICECHIP', (.86, .93, .97), .07, trans=.65, ior=1.31, coat=.4)
shard = []
for k in range(6):
    g_ = random.Random(k); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
    for v in bm.verts: v.co *= g_.uniform(.65, 1.2)
    me = D.meshes.new('SHARD'); bm.to_mesh(me); bm.free(); me.materials.append(ICEM); shard.append(me)
def burst(n, size, sp, up, seed, spread0=0.):
    Q = random.Random(seed); src = V((HOLE.x, HOLE.y, ICE + .005))
    for i in range(n):
        o = D.objects.new('ICEBURST', Q.choice(shard)); COL.objects.link(o); s = size * Q.uniform(.4, 1.6); a = Q.uniform(0, 6.283); v = sp * Q.uniform(.1, 1); w = up * Q.uniform(.35, 1); d = V((math.cos(a), math.sin(a), 0)); s0 = src + d * Q.uniform(0, .025); spin = [Q.uniform(-14, 14) for _ in range(3)]; el = .3
        zf = ICE + .004; T_ = (w + math.sqrt(max(0, w * w + 2 * 9.8 * (s0.z - zf)))) / 9.8; e_ = s0 + d * v * T_ - B; onice = math.hypot(e_.x, e_.y) < .235
        if not onice: zf = s * .4; T_ = (w + math.sqrt(w * w + 2 * 9.8 * (s0.z - zf))) / 9.8
        rest = s0 + d * v * T_
        if not onice and math.hypot(rest.x - B.x, rest.y - B.y) < .33: rest = B + (rest - B).normalized() * .36
        def f(t):
            u = t - HIT
            if u < T_: p = s0 + d * v * u; z = s0.z + w * u - 4.9 * u * u; r_ = [k * u for k in spin]
            else: k_ = min(1, (u - T_) / .16); sl = .25 * v * .16 * (1 - (1 - k_) ** 2) * (0 if onice else 1); p = V((rest.x, rest.y, 0)) + d * sl; z = zf + (4 * k_ * (1 - k_)) * .02; r_ = [k * (T_ + .08 * k_) for k in spin]
            return dict(loc=(p.x, p.y, z), rot=r_, scale=(s, s * .8, s * .65), hide=u < 0)
        bake(o, f, HIT - .034, min(END, HIT + T_ + .2), 1)
burst(120, .0062, 1.5, 2.6, 1); burst(150, .0026, 2.2, 3.4, 2); burst(70, .0085, .45, 1.1, 3)
def jolt(o, vec, spin, delay=0.):
    """render script"""
    l0 = o.location.copy(); q0 = o.rotation_quaternion.copy(); piv = V((0, .19 * o['hd'], 0))
    for f in range(round(fr(HIT)) - 1, round(fr(HIT + 2.2)) + 1):
        t = (f - 1) / FPS; d = t - HIT - delay
        if d <= 0: q, l = Euler((0, 0, 0)).to_quaternion(), V()
        else:
            hop = max(0, 1 - ((d - .10) / .10) ** 2) if d < .2 else .2 * max(0, 1 - ((d - .27) / .07) ** 2); s_ = ease(d / .2); fl = math.exp(-d / .42) * math.sin(d * 34) * (1 if d > .18 else 0); q = Euler((spin[0] * s_ + .035 * fl, spin[1] * s_ + .10 * hop * (1 if vec[0] < 0 else -1), spin[2] * s_ + .015 * fl)).to_quaternion(); l = V((vec[0] * s_, vec[1] * s_, vec[2] * s_ + .030 * hop))
        o.location = l0 + l + piv - q @ piv; o.rotation_quaternion = q @ q0; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
    lin(o)
from snapper import snapper
F1 = snapper('SNAPPER_A', 1, bend=.12, tail_up=.16, seed=5); F2 = snapper('SNAPPER_B', -1, bend=-.10, tail_up=.14, seed=11); BK = D.objects['碎冰筐']
def lie(root, side, hd, x, y, z, yaw, rollx=0., pitch=0.):
    """render script"""
    root['hd'] = hd; M = Matrix(((0, 0, side * hd), (hd, 0, 0), (0, side, 0))); M = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(rollx, 3, 'Y') @ Matrix.Rotation(pitch, 3, 'X') @ M; root.rotation_mode = 'QUATERNION'; root.location = (x, y, z); root.rotation_quaternion = M.to_quaternion()
lie(F1, 1, 1, -2.453, 2.600, ICE + .014, rad(-10), rad(-9), rad(13)); lie(F2, -1, 1, -2.134, 2.600, ICE + .013, rad(13), rad(-9), rad(13))

import numpy as np
from mathutils.bvhtree import BVHTree
def zi(x, y):
    q = math.hypot(x, y); return ICE + .006 - .016 * (q / .25) ** 2 + .0045 * math.sin(x * 41 + 1.3) * math.sin(y * 37) + .003 * math.sin(x * 83 + y * 51) - .012 * math.exp(-((x + .025) ** 2 + (y + .015) ** 2) / .0006)
me = BK.data.copy(); BK.data = me; bm = bmesh.new(); bm.from_mesh(me); kill = [f for f in bm.faces if '冰' in me.materials[f.material_index].name]; bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
def ice_mat(name, trans, col, rlo, rhi):
    m = mat(name, col, .1, trans=trans, ior=1.31); n = m.node_tree; b = bsdf(m); L = n.links.new; ge = n.nodes.new('ShaderNodeNewGeometry'); mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value, mr.inputs[4].default_value = rlo, rhi; L(ge.outputs['Random Per Island'], mr.inputs[0]); L(mr.outputs[0], b.inputs['Roughness'])
    no = n.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 13; no.inputs['Detail'].default_value = 5; L(ge.outputs['Position'], no.inputs['Vector']); st = n.nodes.new('ShaderNodeMapRange'); st.interpolation_type = 'SMOOTHSTEP'; [setattr(st.inputs[k + 1], 'default_value', v) for k, v in enumerate((.60, .74, 0, .85))]; gl = []
    for gx, gy in ((-2.40, 2.665), (-2.235, 2.655)):
        ds = n.nodes.new('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; ds.inputs[1].default_value = (gx, gy, ICE); L(ge.outputs['Position'], ds.inputs[0]); g_ = n.nodes.new('ShaderNodeMapRange'); [setattr(g_.inputs[k + 1], 'default_value', v) for k, v in enumerate((.015, .075, .20, 0))]; L(ds.outputs['Value'], g_.inputs[0]); gl.append(g_.outputs[0])
    a1 = n.nodes.new('ShaderNodeMath'); L(gl[0], a1.inputs[0]); L(gl[1], a1.inputs[1]); a2 = n.nodes.new('ShaderNodeMath'); L(no.outputs[0], a2.inputs[0]); L(a1.outputs[0], a2.inputs[1]); L(a2.outputs[0], st.inputs[0])
    mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (.74, .20, .165, 1); L(st.outputs[0], mx.inputs[0]); L(mx.outputs[2], b.inputs['Base Color'])
    f = n.nodes.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 330; f.inputs['Detail'].default_value = 3; L(ge.outputs['Position'], f.inputs['Vector']); vo = n.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 620; L(ge.outputs['Position'], vo.inputs['Vector']); bb = n.nodes.new('ShaderNodeMapRange'); [setattr(bb.inputs[k + 1], 'default_value', v) for k, v in enumerate((.10, .26, trans * .25, trans))]; L(vo.outputs['Distance'], bb.inputs[0]); L(bb.outputs[0], b.inputs['Transmission Weight'])
    bp = n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .45; bp.inputs['Distance'].default_value = .0009; L(f.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
CLEAR = ice_mat('ICE_CLEAR', .72, (.93, .97, .995), .01, .09); MILK = ice_mat('ICE_MILK', .12, (.93, .965, .985), .03, .22); bsdf(MILK).inputs['Subsurface Weight'].default_value = .5; bsdf(MILK).inputs['Subsurface Radius'].default_value = (.5, .8, 1); bsdf(MILK).inputs['Subsurface Scale'].default_value = .006; SLUSH = ice_mat('ICE_SLUSH', .05, (.82, .84, .87), .05, .3)
def slush():
    A = 90; vs, fs = [], []
    for i in range(A + 1):
        for j in range(72): q = .262 * i / A; a = j * math.pi / 36; x, y = q * math.cos(a), q * math.sin(a); vs.append((x, y, zi(x, y) - .007))
    for i in range(A):
        for j in range(72): a, b = i * 72 + j, i * 72 + (j + 1) % 72; fs.append((a, a + 72, b + 72, b))
    m_ = D.meshes.new('SLUSH'); m_.from_pydata(vs, [], fs); [setattr(p, 'use_smooth', True) for p in m_.polygons]; m_.materials.append(SLUSH); o = D.objects.new('SLUSH', m_); COL.objects.link(o); o.location = (B.x, B.y, 0); return o
slush(); rs = np.random.default_rng(12); base = []
for k in range(14):
    bm = bmesh.new(); pts = rs.normal(size=(11 + k % 5, 3)); pts /= np.linalg.norm(pts, axis=1)[:, None]; pts *= rs.uniform(.65, 1.1, (len(pts), 1)) * (1, rs.uniform(.5, .95), rs.uniform(.16, .5)); [bm.verts.new(q) for q in pts]; r_ = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.index_update(); base.append((np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces]))); bm.free()
def heap(name, n, m, med, lo, hi, dz0, dz1, clump=0., where=None, flat=1.):
    VV, FF, off = [], [], 0
    for i in range(n):
        if where: x, y = where()
        else: q = .259 * math.sqrt(rs.random()); a = rs.random() * 6.2832; x, y = q * math.cos(a), q * math.sin(a)
        s_ = min(hi, max(lo, med * math.exp(rs.normal() * .55))); v, f = base[rs.integers(14)]; A_ = Matrix.Rotation(rs.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rs.normal() * .8, 3, 'X') @ Matrix.Rotation(rs.normal() * .8, 3, 'Y'); z = zi(x, y) + rs.uniform(dz0, dz1) + clump * max(0, math.sin(x * 57 + 2) * math.sin(y * 63 + 1)); VV.append((v * s_ * (1, 1, flat)) @ np.array(A_).T + (x, y, z)); FF.append(f + off); off += len(v)
    VV = np.concatenate(VV).astype(np.float32); FF = np.concatenate(FF).astype(np.int32); m_ = D.meshes.new(name); m_.vertices.add(len(VV)); m_.vertices.foreach_set('co', VV.ravel()); m_.loops.add(FF.size); m_.loops.foreach_set('vertex_index', FF.ravel()); m_.polygons.add(len(FF)); m_.polygons.foreach_set('loop_start', np.arange(0, FF.size, 3, dtype=np.int32)); m_.update(calc_edges=True); m_.materials.append(m); o = D.objects.new(name, m_); COL.objects.link(o); o.location = (B.x, B.y, 0); return o
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib')); import ice
_zv = np.vectorize(zi); ZB = ICE - .055
def HI(x, y): q = np.hypot(x, y); return np.where(q < .258, _zv(x, y) + .007 - ZB, .258 - q - .001)
TUB = ice._build('ICE_TUB', HI, HI, (-.262, .262, -.262, .262), (B.x, B.y, ZB), 0, 7, (.005, .021), .5, .42, 300000, False, 1.5); tick('shared ice')
il = light('AREA', (B.x, B.y - .02, ICE - .0035), 1, (.90, .96, 1), .40, (B.x, B.y - .02, 2), name='ICEGLOW'); il.data.shape = 'DISK'; anim(il.data, 'energy', [(0, .15), (12.2, .15), (13.3, .6), (18, .6)])
BLOODY = mat('MELT_FILM', (.96, .80, .77), .015, trans=1., ior=1.333, bump=.25, bump_scale=38); sh = D.objects['SLUSH']; m_ = sh.data.copy(); m_.materials.clear(); m_.materials.append(BLOODY)
for v in m_.vertices: v.co.z += -.0045 + .0010 * math.sin(v.co.x * 71 + 1) * math.sin(v.co.y * 64)
o = D.objects.new('MELT_FILM', m_); COL.objects.link(o); o.location = sh.location; o.visible_shadow = False
D.objects.remove(sh)
ring = lambda: (lambda a, q: (-.025 + math.cos(a) * q * 1.2, -.015 + math.sin(a) * q))(rs.random() * 6.283, abs(rs.normal()) * .013 + .012)
for o in (heap('ICE_RIM1', 190, CLEAR, .0062, .003, .012, .006, .024, 0, ring), heap('ICE_RIM2', 420, MILK, .0026, .001, .005, .004, .026, 0, ring)): show(o, HIT)

chipm = []
for k in range(5): v, f = base[k]; m_ = D.meshes.new('CRUMB'); m_.from_pydata(v.tolist(), [], f.tolist()); m_.materials.append(CLEAR); chipm.append(m_)
for F, sd in ((F1, 1), (F2, 2)):
    g = random.Random(sd); Mw = Matrix.LocRotScale(F.location, F.rotation_quaternion, F.scale); bd_ = D.objects[F['body']].data; tree = BVHTree.FromPolygons([Mw @ v.co for v in bd_.vertices], [p.vertices[:] for p in bd_.polygons]); c_ = Mw @ V((.19, 0, .01)); inv = Mw.inverted(); done = 0
    for _ in range(1500):
        h_, nn, _i, _d = tree.ray_cast(V((c_.x + g.uniform(-.13, .13), c_.y + g.uniform(-.24, .24), 1)), V((0, 0, -1)))
        if h_ is None or h_.z < ICE + .006 or nn.z < .25: continue
        done += 1
        if done > 150: break
        ice_ = done % 15 == 0; s_ = g.uniform(.0014, .0042) if ice_ else g.choice((.0006, .0008, .0011, .0016)) * g.uniform(.8, 1.2); o = D.objects.new('FISHCRUMB' if ice_ else 'FISHDROP', g.choice(chipm) if ice_ else DEW); COL.objects.link(o); q = (nn if nn.z > 0 else -nn).to_track_quat('Z', 'Y').to_matrix().to_4x4(); o.parent = F; o.matrix_parent_inverse = Matrix(); o.matrix_basis = inv @ (Matrix.Translation(h_ + nn * s_ * (.3 if ice_ else .05)) @ q @ Matrix.Diagonal((s_, s_ * .9, s_ * (.8 if ice_ else .5), 1)))

S.frame_set(N); bpy.context.view_layer.update(); GM = GUN.matrix_world.copy(); GI = GM.inverted(); gs = [o for o in GUN.children if o.name.startswith(('GUN_SLIDE', 'GUN_FRAME'))]; VV, FF = [], []
for o in gs: k0 = len(VV); VV += [o.matrix_world @ v.co for v in o.data.vertices]; FF += [[i + k0 for i in p.vertices] for p in o.data.polygons]
gt = BVHTree.FromPolygons(VV, FF); g = random.Random(77); got = 0
for _ in range(6000):
    h_, nn, _i, _d = gt.ray_cast(V((g.uniform(-2.36, -2.15), g.uniform(2.62, 2.78), ICE + .2)), V((0, 0, -1)), .3)
    if h_ is None or h_.z < ICE + .001 or h_.z > ICE + .012 + abs(g.gauss(0, .016)): continue
    got += 1; s_ = g.uniform(.0016, .0056); o = D.objects.new('GUNCHIP', g.choice(chipm)); COL.objects.link(o); o.parent = GUN; o.matrix_parent_inverse = Matrix(); o.matrix_basis = GI @ (Matrix.Translation(h_ + nn * s_ * .3) @ nn.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(g.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((s_, s_, s_ * .6, 1))); show(o, HIT + .1 + TOP)
    if got >= 60: break
near = [v for v in VV if abs(v.z - ICE) < .012]
def ridge(): v = g.choice(near); a = g.uniform(0, 6.283); q = .004 + abs(g.gauss(0, .008)); return v.x - B.x + q * math.cos(a), v.y - B.y + q * math.sin(a)
for o in (heap('ICE_RIM3', 420, CLEAR, .0066, .003, .013, .004, .017, 0, ridge), heap('ICE_RIM4', 900, MILK, .0032, .001, .007, .002, .016, 0, ridge)): show(o, HIT + .08 + TOP)
S.frame_set(1)
jolt(F1, (-.010, .0, .003), (0, -.05, .04)); jolt(F2, (.012, .003, .0), (0, .05, -.04), .02)
bz = BK.location.copy(); bake(BK, lambda t: (lambda d: dict(loc=(bz.x, bz.y, bz.z + (.006 * abs(math.sin(d * 24)) * math.exp(-d / .12) if d > 0 else 0)), rot=(.012 * math.exp(-d / .15) * math.sin(d * 40) if d > 0 else 0, 0, 0)))(t - HIT), HIT - .034, HIT + 1)
ripple((B.x, B.y), HIT + .02, r=.95, amp=.010, life=1.5)
tick('before: camera')

GC = V((-2.250, 2.690, .412))
def orb(a, r, z): a = rad(a); return tuple(GC + V((r * math.sin(a), -r * math.cos(a), z - GC.z)))
MZ = V(ANTHONY_MUZZLE_HIM)
MQ = tuple(MZ + V((.012, .05, -.012)))
def ray(p, q, d): p, q = V(p), V(q); return tuple(p + (q - p).normalized() * d)
P = [(0, W(.15, -.19, .20)), (2.2, W(.05, -.25, .20)), (4.6, W(-.09, -.30, .19)), (6.8, W(-.16, -.21, .185)), (8.6, W(-.06, -.150, .165)), (10.2, W(.03, -.155, .15)), (11.05, W(.03, -.19, .155)), (11.98, (-2.55, 3.20, 1.342)), (12.92, (-2.53, 3.22, 1.338)), (HIT, orb(-36, .84, .70)), (14.8, orb(-27, .76, .60)), (16.2, orb(-13, .66, .565)), (18, orb(3, .60, .565))]
Q = [(0, W(-.01, .005, .075)), (2.2, W(.02, -.005, .05)), (4.6, W(.05, .0, .045)), (6.8, W(.02, .0, .068)), (8.6, ray(W(-.06, -.150, .165), W(0, .005, .087), .5)), (10.2, ray(W(.03, -.155, .15), W(0, .012, .087), 1.2)), (10.8, ray(W(.03, -.18, .153), W(.01, .03, .09), 2.2)), (11.95, MQ), (12.88, MQ), (13.36, (-2.32, 2.80, .62)), (HIT + .03, W(.70, .13, -.03)), (14.8, tuple(GC + V((.02, 0, .015)))), (18, tuple(GC + V((.030, .0, .018))))]
LENS = [(0, 46), (4.6, 40), (7, 44), (8.6, 55), (11.05, 55), (12.0, 118), (12.85, 118), (13.4, 40), (HIT, 40), (15, 54), (18, 62)]
FO = [(0, W(0, -.02, .088)), (2.2, W(.01, -.03, .05)), (4.6, W(.03, -.03, .05)), (6.8, W(0, -.02, .088)), (8.6, W(0, -.01, .088)), (11.05, W(0, -.01, .088)), (12.12, tuple(MZ + V((0, .03, 0)))), (12.92, tuple(MZ + V((0, .03, 0)))), (13.42, W(.72, .2, .4)), (HIT, tuple(GC)), (18, tuple(GC + V((.06, -.02, .03))))]
cam = camera(P, Q, LENS, hand=.10, seed=9, focus=FO, fstop=5.6, shakes=[(HIT, .40, .13)])
for t, v in ((0, 6.3), (7, 6.3), (8.6, 5.6), (11.4, 5.6), (12.3, 5.6), (12.9, 5.6), (13.4, 5), (14.2, 7), (15, 8), (18, 9)): cam.data.dof.aperture_fstop = v; cam.data.dof.keyframe_insert('aperture_fstop', frame=fr(t))
lin(cam.data)
def face(o):
    for f in range(1, N + 1, 3):
        d = V(track(P, (f - 1) / FPS)) - C; o.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2 - CUP.rotation_euler.z); o.keyframe_insert('rotation_euler', frame=f)
    lin(o)
for o in ST: face(o)
tick('before: subtitles')

tick('camera')
look.wear(.6, skip=('GUN', 'SNAPPER', 'FARBULB', 'MELT', '钢', '不锈', 'CUP', 'COFFEE', 'NAPKIN', 'ICE', 'SACHET', 'STEAM', 'GLOW', 'STIRRER', '冰', 'NAIL', 'LID'))
look.lowkey(key=['KEY', 'BOUNCE', 'COLD', 'POLICE', 'GUN', '顶灯'], fill=.08)
tick('look')
if os.environ.get('CHK9'):
    from collections import Counter; bpy.context.view_layer.update()
    for f in (366, 380, 540):
        S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = cam.matrix_world; hw = 18 / cam.data.lens; cn = {}
        for a in range(24):
            for b in range(14):
                d = M.to_3x3() @ V(((a + .5) / 12 - 1) * hw * V((1, 0, 0)) + ((b + .5) / 7 - 1) * hw * .5625 * V((0, 1, 0)) - V((0, 0, 1))); o0 = M.translation + d.normalized() * .02
                for _ in range(12):
                    h, p, _n1, _i, ob, _m = S.ray_cast(dg, o0, d)
                    if not h or not (ob.hide_render or 'STEAM' in ob.name or 'GLOW' in ob.name): break
                    o0 = p + d.normalized() * .001
                if h: cn.setdefault(ob.name, []).append(((p - M.translation).length, a, b))
        for k, v in sorted(cn.items(), key=lambda x: -len(x[1]))[:22]: print('TAKE hit f%d' % f, k, len(v), 'dist %.2f' % min(q[0] for q in v), 'cols %d-%d rows %d-%d' % (min(q[1] for q in v), max(q[1] for q in v), min(q[2] for q in v), max(q[2] for q in v)))
    dg = bpy.context.evaluated_depsgraph_get()
    for F in (F1, F2):
        o = D.objects[F['body']]; tr = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
        for g in GUN.children:
            if not g.data.vertices: print('TAKE EMPTY PART', g.name); continue
            q = [g.matrix_world @ v.co for v in list(g.data.vertices)[::max(1, len(g.data.vertices) // 300)]]; m = min(((x - n[0]).dot(n[1]) if (x - n[0]).length > 1e-6 else 0, tuple(round(z, 3) for z in x)) for x in q for n in [tr.find_nearest(x)]); print('TAKE gun-fish', F.name, g.name, '%.4f' % m[0], m[1]) if m[0] < .004 else None
card('Paul', .8, 3.8); sub('Paul', '放了那个孩子，跟我们回家。', "Let the kid go. Come home with us.", .8, 3.8); sub('Paul', '我们坐下来，喝杯咖啡。', "We'll sit down, we'll have a coffee.", 4.2, 7.0); narr('在黑手党里，“回家喝杯咖啡”是天底下最可怕的一句话。', 7.7, 12.2)
finish()
