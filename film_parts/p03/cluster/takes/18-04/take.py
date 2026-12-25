
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from props18 import *
import look, mathutils, mathutils.bvhtree, bmesh; from dress18 import prop, _lib; sys.path.insert(0, os.path.join(CL, 'takes', '18-09')); import cup as CUP
N = begin(15); END = 15.; EV = []; R = random.Random(1804); PI = math.pi; hide('白大褂铺车', '灯光_坏灯管', '对街仓库')
def ev(t, what, where, force): EV.append(dict(t=round(t, 3), what=what, where=[round(x, 2) for x in where], force=round(force, 2)))
CALL, ORDER, DOWN0, DOWN1, SNAP = 4.0, 6.0, 8.2, 10.7, 12.6

hall(1, fill=.006); tubes(.45)
def strip(name, loc, to, sx, sy, e, col): l = light('AREA', loc, e, col, 1, to, name=name); l.data.shape = 'RECTANGLE'; l.data.size = sx; l.data.size_y = sy; l.visible_camera = False; return l
strip('KEY_edge', (-3.5, 5.6, 2.5), (-1.95, 4.15, 1.3), .12, 1.4, 75, (.74, .87, 1)); strip('KEY_streak', (-3.1, 3.5, 1.62), (-1.8, 4.24, 1.35), .045, 1.0, 9, (.8, .9, 1))
sl = strip('KEY_slide', (-1.13, 3.62, 1.455), (-1.80, 4.225, 1.33), .50, .016, .42, (.86, .93, 1))
piv = D.objects.new('LAMP_PIVOT', None); S.collection.objects.link(piv); LP = V((-2.95, 4.75, 6.5)); src = D.objects['吊线灯0']; src.hide_render = True; lamp = D.objects.new('SWING_LAMP', src.data); S.collection.objects.link(lamp); lamp.parent = piv; lamp.location = (6.2, -4.8, -6.5)
bulb = light('POINT', (0, 0, -4.34), 85, (1, .74, .44), .045, name='KEY_bulb'); bulb.parent = piv
hold = lambda t: 1 - ease((t - CALL - .35) / 2.1)
def flamp(t):
    a = .015 + .985 * hold(t); w = 1.75; k = t - SNAP - .12; b = .20 * (1 - math.exp(-k * 1.6)) * math.sin(k * 1.9) if k > 0 else 0
    return dict(loc=LP, rot=(a * .16 * math.sin(w * t + 2.2) + b * .6, a * .30 * math.sin(w * t + .9) - b, .1 * a * math.sin(t)))
bake(piv, flamp)
for t in (.5, 2.3, 4.1, 5.4, 13.4, 14.4): ev(t, 'lamp cord creaks', (-3, 4.15, 4), .35)

cov = cover(); ck = D.objects.new('COVER_KICK', None); S.collection.objects.link(ck); cov = [o for o in cov if o.name.startswith('TARP')]
[D.objects.remove(o) for o in list(S.objects) if o.name.startswith(('PALLET_SLAT', 'PALLET_BEAM'))]
def kick(t): k = t - SNAP - .06; return math.exp(-k * 9) * math.sin(k * 41) if k > 0 else 0
bake(ck, lambda t: dict(loc=(-.004 * kick(t), .002 * kick(t), 0), rot=(0, .0022 * kick(t), 0)), SNAP - .1, SNAP + 1)
TOP = 1.170; CR = V((-2.225, 4.15, 0))
XE = -1.905
z_ = TOP - .024
for k in range(3): d_ = _lib()['wooden_crate_02'].data; zs = max(v.co.z for v in d_.vertices); xs = max(v.co.x for v in d_.vertices); prop('wooden_crate_02', (XE - .02 - xs + (0, -.02, .01)[k], CR.y + (0, .01, -.02)[k], z_ - zs), rotz=(.012, -.05, .02)[k]); z_ -= zs + .002
def wood(name='OLDWOOD', pal=((.034, .027, .021), (.158, .132, .106)), cut_=1., wet_z=None, upright=False):
    """render script"""
    m = D.materials.new(name); m.use_nodes = True; T = m.node_tree; b = bsdf(m); N_ = T.nodes.new; L = T.links.new
    def M(op, a, b_=None, c=None, cl=False):
        x = N_('ShaderNodeMath'); x.operation = op; x.use_clamp = cl
        for i, v in enumerate((a, b_, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def rmp(x, a, b_, c=0., d=1.): r = N_('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; L(x, r.inputs[0]); [setattr(r.inputs[i + 1], 'default_value', v) for i, v in enumerate((a, b_, c, d))]; return r.outputs[0]
    ge = N_('ShaderNodeNewGeometry'); at = N_('ShaderNodeAttribute'); at.attribute_name = 'board'; sh = N_('ShaderNodeVectorMath'); sh.operation = 'MULTIPLY_ADD'; L(at.outputs['Fac'], sh.inputs[0]); sh.inputs[1].default_value = (1.7, .9, 3.1); src_ = ge.outputs['Position']
    if upright is not False:
        s_ = N_('ShaderNodeSeparateXYZ'); c_ = N_('ShaderNodeCombineXYZ'); L(src_, s_.inputs[0]); [L(s_.outputs['XYZ'.index(k)], c_.inputs[i]) for i, k in enumerate(upright)]; src_ = c_.outputs[0]
    L(src_, sh.inputs[2]); P0 = sh.outputs[0]
    def tex(scale, stretch, rot=0., det=4, dist=0., rough=.55):
        mp = N_('ShaderNodeMapping'); mp.vector_type = 'POINT'; mp.inputs['Rotation'].default_value = (0, 0, rot); L(P0, mp.inputs[0]); m2 = N_('ShaderNodeVectorMath'); m2.operation = 'MULTIPLY'; L(mp.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = stretch; x = N_('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = det; x.inputs['Distortion'].default_value = dist; x.inputs['Roughness'].default_value = rough; L(m2.outputs[0], x.inputs['Vector']); return x.outputs[0]
    ring = tex(7, (.10, 1, 1), .02, 3, .5); lines = M('ABSOLUTE', M('SINE', M('MULTIPLY', ring, 95.)))
    fibre = tex(420, (.018, 1, 1), 0, 3); pore = rmp(tex(900, (.035, 1, 1), .01, 1), .60, .70); blot = tex(6, (1, 1, 1), 0, 5); split = rmp(tex(60, (.012, 1, 1), .015, 2, .1), .665, .70)
    cuts = None
    for sc, r_, th in ((70, .9, .715), (85, 1.25, .72), (60, -.75, .72), (90, 1.9, .725), (75, .35, .73)):
        c = rmp(tex(sc, (.012, 1, 1), r_, 0), th, th + .018); cuts = c if cuts is None else M('MAXIMUM', cuts, c)
    sp = N_('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0]); rg = None
    for x0, y0, rr in ((-2.040, 4.015, .0318), (-2.083, 4.075, .0318), (-2.21, 4.03, .042)):
        dx = M('SUBTRACT', sp.outputs[0], x0); dy = M('SUBTRACT', sp.outputs[1], y0); d = M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dy, dy))); k = M('MULTIPLY', rmp(M('ABSOLUTE', M('SUBTRACT', d, rr)), .0014, .0004), rmp(tex(45, (1, 1, 1), 0, 2), .38, .52)); rg = k if rg is None else M('MAXIMUM', rg, k)
    cr = N_('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .12; e[0].color = (*pal[0], 1); e[1].position = .95; e[1].color = (*pal[1], 1); L(M('ADD', M('MULTIPLY', lines, .45), M('MULTIPLY', fibre, .55)), cr.inputs[0])
    def dark(col, f, c): x = N_('ShaderNodeMix'); x.data_type = 'RGBA'; L(f, x.inputs[0]); L(col, x.inputs[6]); x.inputs[7].default_value = (*c, 1); return x.outputs[2]
    col = dark(cr.outputs[0], M('MULTIPLY', rmp(blot, .44, .70), .50), (.040, .029, .020)); col = dark(col, M('MULTIPLY', pore, .7), (.010, .007, .005)); col = dark(col, split, (.004, .003, .002)); col = dark(col, M('MULTIPLY', rg, .7), (.012, .007, .004)); col = dark(col, M('MULTIPLY', cuts, .55 * cut_), (.17, .13, .095)); L(col, b.inputs['Base Color'])
    hgt = M('ADD', M('MULTIPLY', fibre, .35), M('MULTIPLY', lines, .30)); hgt = M('SUBTRACT', hgt, M('ADD', M('MULTIPLY', pore, .5), M('ADD', M('MULTIPLY', cuts, 1.3 * cut_), M('MULTIPLY', split, 2.)))); bp = N_('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = .0008; L(hgt, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    wetm = rmp(blot, .36, .60)
    if wet_z is not None:
        wl = rmp(M('ADD', sp.outputs[2], M('MULTIPLY', M('SUBTRACT', tex(14, (1, 1, 1), 0, 5), .5), .16)), wet_z + .035, wet_z - .02); wetm = M('MAXIMUM', M('MULTIPLY', wetm, .15), wl); L(dark(col, M('MULTIPLY', wl, .72), (.012, .0095, .0075)), b.inputs['Base Color'])
    L(M('ADD', M('MULTIPLY', M('SUBTRACT', 1., wetm), .36), M('ADD', .36, M('MULTIPLY', fibre, .22))), b.inputs['Roughness']); b.inputs['Coat IOR'].default_value = 1.33; b.inputs['Coat Roughness'].default_value = .16; L(M('MULTIPLY', wetm, .22 if wet_z is None else .5), b.inputs['Coat Weight']); L(bp.outputs[0], b.inputs['Coat Normal']); return m
WD = wood(); nz3 = mathutils.noise.noise; H_WATER = TOP - .0015
wat = D.materials.new('PUDDLE_WATER'); wat.use_nodes = True; T_ = wat.node_tree; T_.nodes.clear(); n = T_.nodes.new; fz = n('ShaderNodeFresnel'); fz.inputs[0].default_value = 1.33; gl = n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .015; tr = n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.80, .78, .74, 1); mx = n('ShaderNodeMixShader'); o_ = n('ShaderNodeOutputMaterial'); [T_.links.new(a, b) for a, b in ((fz.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (gl.outputs[0], mx.inputs[2]), (mx.outputs[0], o_.inputs[0]))]
def boards():
    wdt = [.092, .104, .088, .110, .096, .101, .090, .107, .095]; y0 = 3.915; W0 = .74
    def height(x, y, yc, hw, sd):
        q = (y - yc) / hw; h = -.0012 * (1 - q * q) + .0016 * nz3(V((x * 9, y * 14, sd))) + .0005 * nz3(V((x * 40, y * 60, sd))); r = .0035; e = max(0, abs(y - yc) - (hw - r)); h -= r - math.sqrt(max(0, r * r - e * e)); xe = XE - x; h -= .0035 * max(0, 1 - xe / .005) ** 2 + .004 * max(0, 1 - xe / .02) * max(0, nz3(V((y * 55, sd, 1)))); return h
    for bi, w in enumerate(wdt):
        yc = y0 + w / 2; hw = w / 2 - .0022; sd = bi * 7.3; ys = [yc - hw + 2 * hw * (.5 - .5 * math.cos(PI * j / 34)) for j in range(35)]; xs = [XE - W0 * (i / 150) ** 1.6 for i in range(151)]; bm = bmesh.new(); la = bm.verts.layers.float.new('board'); G_ = []
        for i, x in enumerate(xs):
            row = []
            for y in ys: xx = x + (.0035 * nz3(V((y * 70, sd, 5))) + .002 * nz3(V((y * 300, sd, 6)))) * max(0, 1 - (XE - x) / .02); v = bm.verts.new((xx, y, TOP - .0002 + height(x, y, yc, hw, sd))); v[la] = bi + 1.3; row.append(v)
            G_.append(row)
        for i in range(150):
            for j in range(34): bm.faces.new((G_[i][j], G_[i][j + 1], G_[i + 1][j + 1], G_[i + 1][j])).smooth = True
        for ring_ in ([G_[0][j] for j in range(35)], [G_[i][0] for i in range(151)], [G_[i][34] for i in range(151)]):
            dn = [bm.verts.new((v.co.x - .0004, v.co.y, TOP - .022)) for v in ring_]
            for v in dn: v[la] = bi + 1.3
            for j in range(len(ring_) - 1): bm.faces.new((ring_[j], ring_[j + 1], dn[j + 1], dn[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new('CRATE_BOARD'); bm.to_mesh(me); bm.free(); me.materials.append(WD); o = D.objects.new('CRATE_BOARD%d' % bi, me); S.collection.objects.link(o)
        me = D.meshes.new('PUDDLE'); me.from_pydata([(XE - .006, yc - hw + .004, H_WATER), (XE - .006, yc + hw - .004, H_WATER), (XE - W0, yc + hw - .004, H_WATER), (XE - W0, yc - hw + .004, H_WATER)], [], [(0, 1, 2, 3)]); me.materials.append(wat); o = D.objects.new('PUDDLE_WATER%d' % bi, me); S.collection.objects.link(o); y0 += w
import bmesh
boards()
rust = mat('NAIL', (.10, .045, .022), .7, .6, bump=.6, bump_scale=300)
for y in (3.94, 3.985, 4.035, 4.085, 4.13, 4.175, 4.22, 4.27, 4.33, 4.38): bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1, location=(XE - .034 + R.uniform(-.004, .004), y, TOP - .0012)); o = bpy.context.object; o.name = 'NAIL'; o.scale = (.0034, .0032, .0011); o.data.materials.append(rust)

GREY = ((.034, .029, .024), (.150, .128, .104)); WF = wood('OLDWOOD_DECK', GREY, .25, 1.20, 'XZY'); WB = wood('OLDWOOD_BLOCK', ((.030, .025, .020), (.120, .100, .080)), .1, 1.20, 'ZXY'); XP = -1.758; YF = 4.052
def slab(name, x0, x1, z0, z1, y, th, mat_, sd, jag, nx=120, nz=30, vert=False):
    """render script"""
    bm = bmesh.new(); la = bm.verts.layers.float.new('board'); G_ = []; H_ = z1 - z0
    for i in range(nx + 1):
        row = []; u = (i / nx) ** (1.7 if not vert else 1.)
        for j in range(nz + 1):
            q = .5 - .5 * math.cos(PI * j / nz); x = x0 + (x1 - x0) * u; z = z0 + H_ * q; near = max(0, 1 - (x - x0) / (.10 if jag > .02 else .03))
            teeth = abs(((z * 137 + sd) % 1) - .5) * 2; tear = jag * (.35 * abs(nz3(V((z * 28, sd, 2)))) * 2 + .65 * teeth * abs(nz3(V((z * 55, sd, 4)))) * 1.6) * near ** 1.5 if not vert else 0
            lx, lz = (x, z) if not vert else (z, x); d = .0012 * nz3(V((lx * 7, lz * 26, sd))) + .0009 * nz3(V((lx * 10, lz * 130, sd))) + .0005 * nz3(V((lx * 30, lz * 330, sd))); r = .004; ez = min(z - z0, z1 - z); ex = x - x0
            d -= (r - math.sqrt(max(0, r * r - max(0, r - ez) ** 2))) + (r - math.sqrt(max(0, r * r - max(0, r - ex) ** 2))) * (1 if vert or jag < .02 else .3); zz = z + .0025 * nz3(V((x * 11, sd, 9))) * (1 if 0 < j < nz else 1)
            v = bm.verts.new((x + tear, y - d, zz)); v[la] = sd; row.append(v)
        G_.append(row)
    for i in range(nx):
        for j in range(nz): bm.faces.new((G_[i][j], G_[i + 1][j], G_[i + 1][j + 1], G_[i][j + 1])).smooth = True
    for rg_ in ([G_[0][j] for j in range(nz + 1)], [G_[i][nz] for i in range(nx + 1)], [G_[i][0] for i in range(nx + 1)], [G_[nx][j] for j in range(nz + 1)]):
        prev = rg_
        for k in range(1, 5):
            cur = [bm.verts.new((v.co.x + (.0012 * nz3(V((v.co.z * 160, k * 3, sd))) if not vert else 0), y + th * k / 4, v.co.z)) for v in rg_]
            for v in cur: v[la] = sd + .4
            for j in range(len(rg_) - 1): bm.faces.new((prev[j], prev[j + 1], cur[j + 1], cur[j]))
            prev = cur
    if jag > .02:
        for k in range(16):
            z = R.uniform(z0 + .006, z1 - .006); l = R.uniform(.010, .045); w = R.uniform(.0007, .0020); xb = x0 + jag * .75; yb = y + R.uniform(.002, th - .003); tip = bm.verts.new((xb - l, yb + R.uniform(-.005, .005), z + R.uniform(-.006, .006))); b3 = [bm.verts.new((xb + .02, yb + w * math.cos(a), z + w * 1.6 * math.sin(a))) for a in (0, 2.1, 4.2)]
            for q in range(3): bm.faces.new((tip, b3[q], b3[(q + 1) % 3]))
            for v in (tip, *b3): v[la] = sd + k * .11
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat_); o = D.objects.new(name, me); S.collection.objects.link(o); cov.append(o); o.parent = ck; return o
for k, (z1_, w_, x_, jg) in enumerate(((COVER_TOP, .098, XP, .008), (1.202, .094, XP + .006, .075), (1.063, .100, XP - .004, .010), (.920, .096, XP, .01))): slab('PALLET_DECK%d' % k, x_, -.955, z1_ - w_, z1_, YF, .019, WF, 3.7 * k + 1.1, jg)
for k, x_ in enumerate((XP + .012, -1.405, -1.045)): slab('PALLET_BLOCK%d' % k, x_, x_ + .092, .0, COVER_TOP - .010, YF + .0195, .078, WB, 11.3 + 5.1 * k, 0, 24, 150, True)
for z_n in (1.318, 1.272, 1.176, 1.130, 1.036, .990):
    for dx in (.030, .074): bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1, location=(XP + dx + R.uniform(-.004, .004), YF + .0004, z_n + R.uniform(-.004, .004))); o = bpy.context.object; o.name = 'NAIL_P'; o.scale = (.0038, .0012, .0036); o.data.materials.append(rust); o.parent = ck

bm = bmesh.new(); G_ = []
for i in range(91):
    a = i / 90; row = []
    for j in range(61):
        b_ = j / 60; x = -1.722 + .70 * a; edge = ease(a / .10); top = COVER_TOP + (.052 + .014 * nz3(V((a * 6, 1, 3))) + .008 * nz3(V((a * 19, 5, 3)))) * (.35 + .65 * edge)
        if b_ < .48: u = b_ / .48; y = 4.034 - .012 * (1 - u) + .040 * u ** 3; z = lerp(1.20 + .05 * nz3(V((a * 5, 8, 1))) + .02 * math.sin(a * 21), top, math.sin(u * PI / 2))
        else: u = (b_ - .48) / .52; y = 4.074 + .115 * math.sin(u * PI / 2); z = top - .16 * (1 - math.cos(u * PI / 2)) * (.6 + .4 * edge)
        fold = .011 * math.sin(a * 44 + 5 * nz3(V((a * 5, b_ * 2, 7)))) * (1 - .55 * math.sin(min(1, b_ / .48) * PI / 2)) + .006 * nz3(V((a * 16, b_ * 9, 2))) + .0025 * nz3(V((a * 50, b_ * 30, 4)))
        row.append(bm.verts.new((x + .012 * nz3(V((b_ * 5, 3, 9))) * (1 - a), y - fold * (1 if b_ < .48 else .4), z + .5 * fold * (b_ > .3))))
    G_.append(row)
for i in range(90):
    for j in range(60): bm.faces.new((G_[i][j], G_[i][j + 1], G_[i + 1][j + 1], G_[i + 1][j])).smooth = True
me = D.meshes.new('TARP_FOLD'); bm.to_mesh(me); bm.free(); me.materials.append(D.materials['TARP18']); o = D.objects.new('TARP_FOLD', me); S.collection.objects.link(o); o.parent = ck; so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0011
CP = V((-1.955, 4.055, TOP + .001)); cp = CUP.cup(); CM = D.materials[cp['coffee']]
import numpy as np
im_ = D.images['CUP_ART']; Wp, Qp = im_.size; px = np.empty(Wp * Qp * 4, np.float32); im_.pixels.foreach_get(px); px = px.reshape(Qp, Wp, 4); yy, xx = np.mgrid[0:Qp, 0:Wp]; uu, vv = xx / Wp, yy / Qp; CIR = .236; rn = np.random.default_rng(9)
def tint(a, c): px[..., :3] *= 1 - np.clip(a, 0, 1)[..., None] * (1 - np.array(c, np.float32))
wob = .0011 * np.sin(vv * 31) + .0006 * np.sin(vv * 83 + 1); c0 = .592 + wob; half = (.0010 + .0007 * np.clip((.60 - vv) * 6 + .3, 0, 1)) / CIR; dd = np.abs(uu - c0) / half; run = (vv > .47) & (vv < 1.0); tint(np.where(run, np.clip(1.25 - dd, 0, 1) * .42 + np.exp(-((dd - .9) / .22) ** 2) * .38, 0), (.40, .24, .12))
ell = np.hypot((uu - .592 - .0010 * np.sin(.47 * 31)) * CIR / .0022, (vv - .468) * .092 / .0032); tint(np.clip(1.1 - ell, 0, 1) * .5 + np.exp(-((ell - 1) / .16) ** 2) * .55, (.36, .21, .10))
for u0, v0, r0 in ((.655, .80, .0045), (.70, .30, .003), (.565, .34, .0022), (.64, .965, .006), (.735, .62, .0016), (.618, .20, .0012)): e_ = np.hypot((uu - u0) * CIR, (vv - v0) * .092) / r0 + .10 * np.sin(np.arctan2(vv - v0, (uu - u0) * 2.5) * 3 + u0 * 90); tint(np.clip(1.05 - e_, 0, 1) * .16 + np.exp(-((e_ - 1) / .10) ** 2) * .28, (.52, .36, .20))
tint(np.clip(1 - vv / .11, 0, 1) ** 1.5 * .55, (.55, .47, .38)); tint(np.exp(-((uu - .548) * CIR / .00035) ** 2) * .55, (.45, .43, .42)); tint(((uu > .5165) & (uu < .548)) * .05, (.6, .6, .6))
im_.pixels.foreach_set(px.ravel()); im_.update()
for ch_ in cp.children:
    if ch_.name.startswith('CUP_WALL'):
        for v in ch_.data.vertices:
            u_ = (math.atan2(v.co.y, v.co.x) / (2 * PI)) % 1; h_ = v.co.z / .092; g_ = math.exp(-(((u_ - .712) * CIR / .010) ** 2 + ((h_ - .50) * .092 / .015) ** 2)) * .0026 - math.exp(-(((u_ - .712) * CIR / .022) ** 2 + ((h_ - .50) * .092 / .028) ** 2)) * .0009; r_ = math.hypot(v.co.x, v.co.y); k_ = 1 - g_ / r_; v.co.x *= k_; v.co.y *= k_
VA, VP = (CM.node_tree.nodes[k].outputs[0] for k in ('AMP', 'PHASE'))

def coffee_surface():
    T = CM.node_tree; N_ = T.nodes.new; L = T.links.new; bp = next(x for x in T.nodes if x.type == 'BUMP'); b_ = bsdf(CM); tc = N_('ShaderNodeTexCoord').outputs['Object']
    def M(op, a, b=None, c=None):
        x = N_('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def ns(sc, w, det=1.): x = N_('ShaderNodeTexNoise'); x.noise_dimensions = '4D'; x.inputs['Scale'].default_value = sc; x.inputs['Detail'].default_value = det; L(tc, x.inputs['Vector']); L(w, x.inputs['W']); return x
    ph = VP; slow = M('MULTIPLY', ph, .055); bend = ns(38, slow, 2.); sub_ = N_('ShaderNodeVectorMath'); sub_.operation = 'MULTIPLY_ADD'; L(bend.outputs[1], sub_.inputs[0]); sub_.inputs[1].default_value = (.011, .011, 0); L(tc, sub_.inputs[2]); q = sub_.outputs[0]
    def src(x, y, k, sp, am, sd):
        d = N_('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; L(q, d.inputs[0]); d.inputs[1].default_value = (x, y, .0); wv = M('SINE', M('ADD', M('MULTIPLY', d.outputs['Value'], k), M('MULTIPLY', ph, sp))); r_ = N_('ShaderNodeMapRange'); L(ns(30, M('ADD', slow, sd)).outputs[0], r_.inputs[0]); [setattr(r_.inputs[i + 1], 'default_value', v) for i, v in enumerate((.34, .64, .10, 1.))]; return M('MULTIPLY', wv, M('MULTIPLY', r_.outputs[0], am))
    h = M('ADD', M('ADD', src(.017, -.010, 560, 1., 1., 3.), src(-.058, .034, 640, .83, .55, 9.)), M('ADD', src(.030, .062, 470, 1.21, .42, 17.), src(-.012, .006, 210, .42, .8, 23.))); L(M('MULTIPLY', M('MULTIPLY', h, VA), .50), bp.inputs['Height'])
    film = ns(70, slow, 4.); fr_ = N_('ShaderNodeMapRange'); fr_.interpolation_type = 'SMOOTHSTEP'; L(film.outputs[0], fr_.inputs[0]); [setattr(fr_.inputs[i + 1], 'default_value', v) for i, v in enumerate((.50, .58, .012, .075))]; L(fr_.outputs[0], b_.inputs['Roughness']); b_.inputs['Thin Film Thickness'].default_value = 320; b_.inputs['Thin Film IOR'].default_value = 1.40
coffee_surface()
for r_, a_ in ((.0016, 2.2), (.0011, 2.29), (.0013, 5.5), (.0008, 2.12)):
    s_ = next(o for o in S.objects if o.name.startswith('COFFEE_BUBBLE')); o = D.objects.new('COFFEE_BUBBLE_big', s_.data); S.collection.objects.link(o); o.parent = cp; k_ = r_ / (max(s_.data.vertices[0].co.length, 1e-5)); o.scale = (k_, k_, k_ * .8); o.location = ((.0423 - r_) * math.cos(a_), (.0423 - r_) * math.sin(a_), CUP.FILL + .0002)
def shiver(t):
    a = (.80 + .35 * math.sin(t * 2.3) * math.sin(t * 5.1)) * (1 - ease((t - CALL - .35) / 1.5)) + .012; k = t - SNAP - .07; return a + (1.7 * math.exp(-k * 1.5) if k > 0 else 0)
for f in range(1, N + 1):
    t = (f - 1) / FPS; VA.default_value = shiver(t); VA.keyframe_insert('default_value', frame=f); VP.default_value = -t * 21; VP.keyframe_insert('default_value', frame=f)
lin(CM.node_tree)
def fcup(t):
    a = shiver(t) - .012; w = 2 * PI * 9.3 * t; return dict(loc=CP + V((.0006 * a * math.sin(w), .0005 * a * math.cos(w * .93), .0007 * a * abs(math.sin(w)))), rot=(.010 * a * math.sin(w), .009 * a * math.cos(w * 1.07), .55))
bake(cp, fcup); ST = CUP.steam(cp, n=2, strength=1.)
still = lambda t: ease((t - CALL - .3) / 2.0) * (1 - .8 * ease((t - SNAP - .1) / .5))
for i, o in enumerate(ST):
    nd = o.data.materials[0].node_tree.nodes; q_ = 0.
    for f in range(1, N + 1, 3):
        t = (f - 1) / 30; q_ += .1 * (1.15 - .55 * still(t))
        for k, v in (('T', q_ + i * 3.7), ('LEAN', (.55 * noise(t, 20 + i, .7) + .15) * (1 - .8 * still(t))), ('S', (.34, .16)[i] * (1 + .55 * noise(t, 30 + i, .5)))): nd[k].outputs[0].default_value = v; nd[k].outputs[0].keyframe_insert('default_value', frame=f)
    lin(o.data.materials[0].node_tree)
for i in range(42): ev(.1 + i * .108, 'paper cup chatters on wet wood', CP, .35)

gun, GP = silver_gun(); M0 = V((-1.818, 4.225, 1.356)); AIMD = (V((-2.6, 3.985, 1.385)) - M0).normalized(); side = AIMD.cross(V((0, 0, 1))).normalized()
def obey(t):
    """render script"""
    return track([(0, 0), (DOWN0, 0), (DOWN0 + .55, .24), (DOWN0 + .85, .27), (DOWN0 + 1.6, .70), (DOWN0 + 1.9, .73), (DOWN1, 1.), (11.6, 1.03), (SNAP - .10, 1.05), (SNAP, 1.05)], t)
def fgun(t):
    tr_ = .0011 * (1 - .75 * ease((t - CALL) / 2)) if t < SNAP else .0011 + .0022 * math.exp(-(t - SNAP) * 1.2); k = t - SNAP
    if k <= 0: d = obey(t); fw = 0.
    else: u = min(1, k / .085); d = 1.05 * (1 - u) ** 2 - .15 * math.sin(min(1, k / .13) * 1.571) * math.exp(-max(0, k - .13) * 4.5) * math.cos(max(0, k - .13) * 23) - .015; fw = .022 * ease(k / .1)
    pitch = math.radians(19) * d; dr = Matrix.Rotation(-pitch, 3, side) @ AIMD
    m = M0 + V((0, 0, -.088 * d)) + AIMD * (fw + .034 * max(0, d)) + V((noise(t, 3, 2.6), noise(t, 4, 2.6), noise(t, 5, 3))) * tr_
    l, r = aim(gun, m, m + dr); return dict(loc=l, rot=r)
bake(gun, fgun); ev(DOWN0 + .1, 'sleeve and leather give, a small breath out', M0, .2); ev(DOWN0 + 1.0, 'arm sinks again', M0, .2); ev(SNAP + .05, 'pistol snaps back up, slide rattles', M0, 1.)
lg = D.collections.new('GUN_ONLY'); [lg.objects.link(o) for o in GP]; sl.light_linking.receiver_collection = lg
wm = mat('BEAD', (.93, .97, 1), .015, trans=1., ior=1.33)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1); bo = bpy.context.object; bme = bo.data; [setattr(p, 'use_smooth', True) for p in bme.polygons]; bme.materials.append(wm); D.objects.remove(bo)
def bead(name='BEAD'): o = D.objects.new(name, bme); S.collection.objects.link(o); o.parent = gun; return o
for i in range(46):
    o = bead(); s = .00055 * R.uniform(.6, 1) * (2.1 if R.random() < .25 else 1.1); low = R.random() < .3; o.location = (R.uniform(.075, .185), .0084 if low else .01165, R.uniform(-.0165, -.012) if low else R.uniform(-.0085, .0015)); o.scale = (s, s * .55, s * 1.12)

T_RUN, T_LIP, T_FALL = 9.3, 10.9, 11.55; dr_ = bead('DROP'); lip = V((.1862, .0035, -.0214))
def fdrop(t):
    u = ease((t - T_RUN) / (T_LIP - T_RUN)); u = u + .05 * math.sin(u * 12) * u * (1 - u); s = .0011 + .0010 * u + (.0011 * ease((t - T_LIP) / (T_FALL - T_LIP))); st = 1 + .55 * ease((t - T_LIP) / (T_FALL - T_LIP)); return dict(loc=(lerp(.112, lip.x, u), lip.y, lip.z - s * .35 * st), scale=(s * 1.05, s * .95, s * .9 * st), hide=t < 1 or t >= T_FALL)
bake(dr_, fdrop); fd = D.objects.new('FALL', bme); S.collection.objects.link(fd)
bpy.context.view_layer.update(); S.frame_set(round(fr(T_FALL))); p0 = gun.matrix_world @ (lip + V((0, 0, -.0022))); bake(fd, lambda t: dict(loc=p0 - V((0, 0, 4.9 * max(0, t - T_FALL) ** 2)), scale=(.0021, .0021, .0025 + .002 * min(1, max(0, t - T_FALL) * 8)), hide=not (T_FALL <= t and p0.z - 4.9 * (t - T_FALL) ** 2 > TOP)), T_FALL - .1, T_FALL + .6); S.frame_set(1)
ev(T_FALL + math.sqrt(2 * (p0.z - TOP) / 9.8), 'one drop hits the wet crate', (p0.x, p0.y, TOP), .35)
for i in range(16):
    o = D.objects.new('SPRAY', bme); S.collection.objects.link(o); s = R.uniform(.0006, .0017); v = V((R.uniform(-.9, .1), R.uniform(-.6, .3), R.uniform(.3, 1.7))); q0 = M0 + V((R.uniform(-.0, .10), -.012, R.uniform(-.05, .0))); t0 = SNAP + .04 + R.uniform(0, .04)
    bake(o, lambda t, v=v, q0=q0, t0=t0, s=s: dict(loc=q0 + v * max(0, t - t0) - V((0, 0, 4.9 * max(0, t - t0) ** 2)), scale=s, hide=not t0 <= t < t0 + .7), SNAP - .1, SNAP + .9)

hr = D.objects['HEARSE_ROOT']; b0, r0 = hr.location.copy(), hr.rotation_euler.copy()
def fcar(t):
    k = t - SNAP - .03; a = math.exp(-k * 2.6) * math.sin(k * 13) if k > 0 else 0; j = .10 * math.sin(t * 2) * hold(t) * .3; return dict(loc=b0 + V((-.012 * a, 0, .006 * a)), rot=(r0.x + .0025 * a, r0.y + .010 * a + .001 * j, r0.z))
bake(hr, fcar, SNAP - .1); ev(SNAP + .04, 'his back hits the car, body rocks on its springs', (-.4, 4, 1), .8); ev(SNAP + .5, 'springs creak', (0, 3, .5), .3)

caps = []
for k in range(7):
    bm = bmesh.new(); A_ = [R.uniform(0, 6.28) for _ in range(3)]; am = [R.uniform(.05, .28), R.uniform(.03, .16), R.uniform(.02, .08)]; rows = []
    for i in range(1, 9):
        p_ = i / 8 * 1.15; rows.append([bm.verts.new((math.sin(p_) / math.sin(1.0) * math.cos(a) * (1 + sum(am[j] * math.sin((j + 2) * a + A_[j]) for j in range(3))), math.sin(p_) / math.sin(1.0) * math.sin(a) * (1 + sum(am[j] * math.sin((j + 2) * a + A_[j]) for j in range(3))), (math.cos(p_) - math.cos(1.0)) * .75)) for a in [2 * PI * q / 28 for q in range(28)]])
    c_ = bm.verts.new((0, 0, (1 - math.cos(1.0)) * .75))
    for q in range(28):
        bm.faces.new((c_, rows[0][q], rows[0][(q + 1) % 28])); [bm.faces.new((rows[i][q], rows[i + 1][q], rows[i + 1][(q + 1) % 28], rows[i][(q + 1) % 28])) for i in range(7)]
    bm.faces.new(rows[-1][::-1]); me = D.meshes.new('CAP%d' % k); bm.to_mesh(me); bm.free(); [setattr(p, 'use_smooth', len(p.vertices) < 5) for p in me.polygons]; me.materials.append(wm); caps.append(me)
bpy.context.view_layer.update(); hub = [(R.uniform(-2.3, -1.93), R.uniform(3.93, 4.3)) for _ in range(9)]
bvh = [mathutils.bvhtree.BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for o in S.objects if o.name.startswith('CRATE_BOARD')]; cnt = 0
for i in range(420):
    r_ = .00035 + .0030 * R.random() ** 5; hx, hy = R.choice(hub); x, y = (hx + R.gauss(0, .035), hy + R.gauss(0, .03)) if R.random() < .75 else (R.uniform(-2.4, -1.91), R.uniform(3.92, 4.35))
    if math.hypot(x - CP.x, y - CP.y) < .034 or x > XE - .004: continue
    zz = [h[0].z for h in (b.ray_cast(V((x, y, TOP + .05)), V((0, 0, -1)), .06) for b in bvh) if h[0]]
    if not zz or max(zz) < H_WATER + .0001: continue
    o = D.objects.new('WETBEAD', caps[i % 7]); S.collection.objects.link(o); o.location = (x, y, max(zz) - .00012); o.scale = (r_, r_, r_ * R.uniform(.55, .9)); o.rotation_euler.z = R.uniform(0, 6.28); cnt += 1
print('CHK drops', cnt)

hm = D.materials.new('PUDDLE_HALO'); hm.use_nodes = True; T_ = hm.node_tree; T_.nodes.clear(); n = T_.nodes.new; Lk = T_.links.new; tc = n('ShaderNodeTexCoord'); ln = n('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; Lk(tc.outputs['Object'], ln.inputs[0]); ge = n('ShaderNodeNewGeometry'); st = n('ShaderNodeVectorMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = (.12, 1, 1); Lk(ge.outputs['Position'], st.inputs[0]); nz_ = n('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 420; Lk(st.outputs[0], nz_.inputs['Vector']); ad = n('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .55; Lk(nz_.outputs[0], ad.inputs[0]); Lk(ln.outputs['Value'], ad.inputs[2]); mr = n('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; [setattr(mr.inputs[i + 1], 'default_value', v) for i, v in enumerate((.70, 1.18, .30, 1.))]; Lk(ad.outputs[0], mr.inputs[0]); cb = n('ShaderNodeCombineColor'); [Lk(mr.outputs[0], cb.inputs[i]) for i in range(3)]; tr = n('ShaderNodeBsdfTransparent'); Lk(cb.outputs[0], tr.inputs[0]); o_ = n('ShaderNodeOutputMaterial'); Lk(tr.outputs[0], o_.inputs[0])
hme = D.meshes.new('PUDDLE_HALO'); hme.from_pydata([(math.cos(k * PI / 12), math.sin(k * PI / 12), 0) for k in range(24)], [], [tuple(range(24))]); hme.materials.append(hm)
for b0 in [o for o in S.objects if o.name.startswith('NAIL') and not o.name.startswith('NAIL_P')]:
    o = D.objects.new('PUDDLE_HALO', hme); S.collection.objects.link(o); o.location = (b0.location.x + R.gauss(-.002, .003), b0.location.y, TOP + .0007); o.scale = (R.uniform(.016, .026), .0062, 1); o.visible_shadow = False
for b0 in [o for o in S.objects if o.name.startswith('WETBEAD')]:
    r_ = b0.scale.x * R.uniform(1.7, 2.6) + .0012; o = D.objects.new('PUDDLE_HALO', hme); S.collection.objects.link(o); o.location = b0.location + V((R.gauss(0, .0008), 0, .00034)); o.scale = (r_ * R.uniform(1.2, 1.9), r_, r_); o.visible_shadow = False

P = [(0, (-2.110, 3.10, 1.398)), (2.7, (-2.010, 3.36, 1.392)), (4.6, (-2.005, 3.33, 1.388)), (8, (-2.00, 3.27, 1.386)), (12.5, (-1.965, 3.30, 1.382)), (15, (-1.95, 3.27, 1.384))]
A = [(0, (-1.888, 4.055, 1.262)), (2.5, (-1.900, 4.055, 1.252)), (3.9, (-1.847, 4.14, 1.304)), (8, (-1.830, 4.2, 1.312)), (10.7, (-1.832, 4.2, 1.286)), (12.5, (-1.832, 4.2, 1.286)), (13.1, (-1.832, 4.2, 1.312)), (15, (-1.830, 4.2, 1.316))]
CF, GF = CP + V((0, -.020, .088)), M0 + V((.004, -.012, 0)); F = [(0, CF), (2.5, CF), (3.7, GF), (8.2, GF), (10.7, GF + V((0, 0, -.08))), (12.6, GF + V((0, 0, -.08))), (12.75, GF), (15, GF)]
LENS = [(0, 86), (2.4, 90), (4.4, 84), (8, 88), (12.5, 100), (15, 97)]
cam = camera(P, A, LENS, hand=.045, seed=4, focus=F, shakes=[(SNAP + .03, .10, .12)]); do = cam.data.dof; do.aperture_ratio = 1.33
for f in range(1, N + 1, 6): t = (f - 1) / 30; do.aperture_fstop = track([(0, .052), (2.5, .052), (3.9, .042), (15, .042)], t) * track(LENS, t) ** 2 / (50 * (V(track(F, t)) - V(track(P, t))).length); do.keyframe_insert('aperture_fstop', frame=f)
for o in ST: c = o.constraints.new('COPY_ROTATION'); c.target = cam; c.use_x = c.use_y = False

for f in (1, 45, 200, 330, 450):
    S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); c = cam.matrix_world.translation; r = []
    for lx, lz in ((.18, 0), (.14, 0), (.10, 0), (.08, -.03), (.05, 0), (.01, 0), (.0, -.06), (-.015, -.10)):
        p = gun.matrix_world @ V((lx, .013, lz)); h = S.ray_cast(dg, c, (p - c).normalized(), distance=(p - c).length - .02); r.append('%.2f/%.2f:%s' % (lx, lz, h[4].name[:12] if h[0] else 'SEEN'))
    print('CHK cover', f, r)
for m_ in D.materials:
    if m_.name.startswith('S16_') and m_.node_tree:
        for nd in [x for t_ in [m_.node_tree] + [g.node_tree for g in m_.node_tree.nodes if g.type == 'GROUP' and g.node_tree] for x in t_.nodes if x.type in ('BUMP', 'NORMAL_MAP')]: nd.inputs['Strength'].default_value *= .12 if not nd.inputs['Strength'].is_linked else 1
look.wear(.5, skip=('不锈', '钢', '镀锌', 'NAIL', 'GUN', 'S16_', 'CASKET', 'bronze', 'gold', 'TARP', 'BRASS', 'COFFEE', 'BEAD', 'STEAM', 'OLDWOOD', 'PUDDLE', 'CUP')); look.lowkey(key=['KEY_'], fill=.02); look.haze(.014, box=((-6, 4.75, 0), (3, 14, 5)))
for i in range(9): ev(SNAP + .1 + i * .11, 'cup rattles from the jolt', CP, .5 * math.exp(-i * .3))
ev(4.3, 'the hall goes quiet: chatter and cord die away', (-2, 4, 1), .1)
from bpy_extras.object_utils import world_to_camera_view as wv_
for f in (1, 30, 45, 66, 90, 220):
    S.frame_set(f)
    for o in S.objects:
        if o.name == 'HANDLE_HEAD' or o.name in ('CUP_WALL', 'PALLET_DECK0', 'LID_HEAD_SHELL'):
            q_ = [wv_(S, cam, o.matrix_world @ V(k)) for k in o.bound_box]
            print('CHK handle', f, o.name, 'x %.2f..%.2f y %.2f..%.2f' % (min(p.x for p in q_), max(p.x for p in q_), min(p.y for p in q_), max(p.y for p in q_)), [round(x, 2) for x in o.matrix_world.translation])
S.frame_set(1); print('EVENTS ' + json.dumps(sorted(EV, key=lambda e: e['t']), ensure_ascii=False))
narr('Anthony 抓住的人是 Wilson。', .8, 3.4); card('Rosalie', CALL, 6.6); sub('Rosalie', 'Anthony Laviano.', '', CALL, 5.8); sub('Rosalie', '马上把那个东西放下。', 'Put that down this minute.', ORDER, 8.4)
finish()
