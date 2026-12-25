"""render script"""
import bpy, sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(CL, 'lib')); sys.path.insert(0, HERE)
import s09_kit as K, text3d as T, numpy as np, snow as SN, json
from mathutils import Vector, Matrix, noise
D = bpy.data; F = 648; BEAM = 26.0

S = K.scene(F, exposure=.45, shutter=.16); R = random.Random(603); C = S.collection

cs = [0.0]
for f in range(1, F+3): cs.append(cs[-1]+K.spline([(1, .40), (440, .40), (560, .47), (648, .47)], f))
cs = np.array(cs)
FA, RA = 1.715, 1.345; WB = FA+RA; FH, RH = .795, .825
sf = lambda f: float(np.interp(f, np.arange(len(cs)), cs))

DS = .05; sg = np.arange(-60, 420, DS); fr = np.interp(sg-FA, cs, np.arange(len(cs)))
A = np.array([K.spline([(1, .92), (110, .90), (200, .74), (248, .52), (272, .17), (335, .13), (375, .09), (425, .025), (450, 0), (648, 0)], f) for f in fr])
ph = np.cumsum(DS*2*np.pi/np.interp(sg, [-60, 0, 25, 48, 70, 95, 420], [25, 24, 22, 28, 22, 27, 28]))
osc = np.sin(ph+.6)*(.82+.36*(SN.vn(sg*.045, sg*0, 4)-.5))+.16*np.sin(ph*2.37+1.1)
lane = np.array([K.spline([(1, .5), (150, .5), (290, .2), (345, -.9), (400, -2.75), (442, -3.66), (462, SN.OLD), (648, SN.OLD)], f) for f in fr])
pf = lane+A*osc; pr = pf.copy()
for i in range(1, len(sg)): pr[i] = pr[i-1]+DS*(np.interp(sg[i]+WB, sg, pf)-pr[i-1])/WB
tan = np.gradient(pf, DS); PF = lambda s: float(np.interp(s, sg, pf)); PR = lambda s: float(np.interp(s, sg, pr)); TN = lambda s: float(np.interp(s, sg, tan))

TR = D.objects.new('CAR_TRACK', None); C.objects.link(TR); car = K.lincoln(TR, interior=True, snow=True); BODY = D.objects['LINCOLN_BODY']; bpy.context.view_layer.update(); print('BODY', [round(v, 3) for v in BODY.matrix_world.translation]); K.bump(car, F, 95, .007)
for f in range(0, F+2):
    s = sf(f); xf, xr = PF(s+FA), PR(s-RA); yaw = math.atan2(xf-xr, WB); TR.location = (xr+(xf-xr)*RA/WB, -s, 0); TR.rotation_euler = (0, 0, yaw); TR.keyframe_insert('location', frame=f); TR.keyframe_insert('rotation_euler', frame=f)
    acc = (math.atan2(PF(s+FA+1.5)-PR(s-RA+1.5), WB)-math.atan2(PF(s+FA-1.5)-PR(s-RA-1.5), WB))/3*(12.5**2)
    for k, v in (('travel', s), ('steer', math.degrees(math.atan(TN(s+FA))-yaw)), ('roll', max(-3, min(3, acc*.55))), ('wiper', max(0, math.sin((f % 70)/34*math.pi)) if f % 70 < 34 else 0)): car[K.P[k]] = float(v); car.keyframe_insert('["%s"]' % K.P[k], frame=f)
for p, v in (('low', 1.0), ('tail', 1.0), ('brake', 0.0)): car[K.P[p]] = v
D.objects['CAR_REF'].parent = car; D.objects['CAR_REF'].location = (0, 0, 0)
def light(n, e, c, loc, r=.1): l = D.lights.new(n, 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = r; o = D.objects.new(n, l); C.objects.link(o); o.parent = car; o.location = loc; return o
light('仪表绿', .9, K.DASH, (.40, -.66, .99), .05)
for x in (-.72, .72):
    l = D.lights.new('尾灯照雪', 'SPOT'); l.energy = 26; l.color = (1, .035, .012); l.spot_size = math.radians(125); l.spot_blend = 1; l.shadow_soft_size = .05; o = D.objects.new('尾灯照雪', l); C.objects.link(o); o.parent = car; o.location = (x, 2.86, .70); o.rotation_euler = Vector((x*.15, .75, -.62)).to_track_quat('-Z', 'Y').to_euler()

for n in 'LR': D.objects['L_LIGHT_近光_'+n].hide_render = True

beam = D.lights.new('大灯照雪', 'SPOT'); beam.energy = 1.0; beam.color = (.82, .91, 1); beam.spot_size = math.radians(165); beam.spot_blend = .3; beam.shadow_soft_size = .045; beam.use_nodes = True
nt = beam.node_tree; em = [q for q in nt.nodes if q.type == 'EMISSION'][0]
def M(op, a, b=0.0, clamp=False):
    q = nt.nodes.new('ShaderNodeMath'); q.operation = op; q.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, q.inputs[i])
        else: q.inputs[i].default_value = v
    return q.outputs[0]
tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Normal'], sp.inputs[0])
fw = M('MAXIMUM', M('MULTIPLY', sp.outputs[2], -1.0), .02); hh = M('DIVIDE', sp.outputs[0], fw); vv = M('DIVIDE', M('MULTIPLY', sp.outputs[1], -1.0), fw)
dist = M('MINIMUM', M('DIVIDE', .73, M('MAXIMUM', vv, .012)), 24.0); cutoff = M('MULTIPLY', M('SUBTRACT', vv, .004), 60.0, True); near = M('MULTIPLY', M('SUBTRACT', dist, .55), .8, True)
g1 = M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', hh, .27), 2.0), -1.0)); g2 = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', hh, .75), 2.0), -1.0)), .22)
nt.links.new(M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', M('POWER', dist, 1.75), BEAM), M('MULTIPLY', cutoff, near)), M('ADD', g1, g2)), em.inputs['Strength'])
for x in (-.62, .62): o = D.objects.new('大灯照雪', beam); C.objects.link(o); o.parent = car; o.location = (x, -2.88, .73); o.rotation_euler = Vector((x*.05, -1, 0)).to_track_quat('-Z', 'Y').to_euler()

fil = D.materials.new('尾灯芯'); fil.use_nodes = True; q = fil.node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value = (1, .16, .05, 1); q.inputs['Emission Strength'].default_value = 90
import bmesh
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.016); me = D.meshes.new('尾灯芯'); bm.to_mesh(me); bm.free(); me.materials.append(fil)
for x in (-.70, .70):
    for z in (.77, .88): o = D.objects.new('尾灯芯', me); C.objects.link(o); o.parent = BODY; o.location = (x, 2.515, z)

pt = D.materials['L_漆_珍珠白'].node_tree; q = pt.nodes['Principled BSDF']; mxn = pt.nodes.new('ShaderNodeMath'); mxn.operation = 'MAXIMUM'; mxn.inputs[1].default_value = .62; pt.links.new(q.inputs['Coat Weight'].links[0].from_socket, mxn.inputs[0]); pt.links.new(mxn.outputs[0], q.inputs['Coat Weight'])
D.objects['L_雪_HOOD'].hide_render = True

for x in (-1.9, 1.9): K.area('雪面反光', (x, -4.6, .55), (x*.45, -1.2, 1.1), (2.2, 1.2), 4, (.78, .88, 1), car)

m = D.materials['L_雪'].copy(); m.name = 'L_雪_半化'; nt = m.node_tree; nd = nt.nodes; L = nt.links
P_ = nd['Principled BSDF']; tc = nd.new('ShaderNodeTexCoord'); tc.object = D.objects['CAR_REF']
def nz(sc, det, ro, st=(1, 1, 1)): mp = nd.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; L.new(tc.outputs['Object'], mp.inputs[0]); q = nd.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = ro; L.new(mp.outputs[0], q.inputs[0]); return q.outputs[0]
def ma(op, a, b): q = nd.new('ShaderNodeMath'); q.operation = op; [L.new(v, q.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return q.outputs[0]
def mr(v, a, b, c, d): q = nd.new('ShaderNodeMapRange'); L.new(v, q.inputs[0]); [setattr(q.inputs[i+1], 'default_value', z) for i, z in enumerate((a, b, c, d))]; return q.outputs[0]
sp = nd.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); cover = mr(sp.outputs[1], -1.6, 2.4, -.13, .10)
v = ma('ADD', ma('ADD', ma('MULTIPLY', nz(2.3, 8, .66, (1, .8, 1)), .80), ma('MULTIPLY', nz(9, 4, .6, (1, .45, 1)), .20)), cover)
tr = nd.new('ShaderNodeBsdfTransparent'); mx = nd.new('ShaderNodeMixShader'); L.new(mr(v, .485, .53, 0, 1), mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(P_.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], nd['Material Output'].inputs[0])
cm = nd.new('ShaderNodeMix'); cm.data_type = 'RGBA'; L.new(mr(v, .50, .57, 0, 1), cm.inputs[0]); cm.inputs[6].default_value = (.20, .20, .21, 1); cm.inputs[7].default_value = (.78, .78, .80, 1); L.new(cm.outputs[2], P_.inputs['Base Color']); L.new(mr(v, .50, .56, .12, .65), P_.inputs['Roughness'])
for n in ('L_雪_BODY', 'L_雪_TRUNK'): D.objects[n].material_slots[0].material = m

def surf(x, y):
    z = []
    for n in ('L_BODY_漆面', 'L_TRUNK_漆面'):
        o = D.objects[n]; q = ROOF[n]; h = o.ray_cast(q@Vector((x, y, 3)), q.to_3x3()@Vector((0, 0, -1)))
        if h[0]: z.append((ROOFW[n]@h[1]).z)
    return max(z) if z else 1.45
_c = car.matrix_world.inverted(); ROOFW = {n: _c@D.objects[n].matrix_world for n in ('L_BODY_漆面', 'L_TRUNK_漆面')}; ROOF = {n: q.inverted() for n, q in ROOFW.items()}
rub = D.materials.new('车顶胶条'); rub.use_nodes = True; q = rub.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (.012, .012, .013, 1); q.inputs['Roughness'].default_value = .38
def line(n, pts, rad, up=0.0):
    c = D.curves.new(n, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = rad; c.bevel_resolution = 2; s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(rub); o = D.objects.new(n, c); C.objects.link(o); o.parent = BODY; return o
def rr(hx, y0, y1, r): return [(sx*(hx-r)+r*math.cos(a), (y1-r if sy > 0 else y0+r)+r*math.sin(a)) for sx, sy, k in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in [math.pi/2*(k+j/6) for j in range(7)]]
def dens(P): return [tuple(Vector(P[i]).lerp(Vector(P[(i+1) % len(P)]), j/6)) for i in range(len(P)) for j in range(6)]
P2 = dens(rr(.41, -.20, .30, .055)); line('天窗缝', [(x, y, surf(x, y)+.0005) for x, y in P2+P2[:1]], .0042)
P2 = dens(rr(.385, -.175, .275, .04)); line('天窗内缝', [(x, y, surf(x, y)-.0005) for x, y in P2+P2[:1]], .0022)
for sd in (-1, 1): line('雨槽', [(sd*(.527-.05*max(0, -(y+.1))**1.5), y, surf(sd*.51, y)-.002) for y in np.linspace(-.33, 1.02, 40)], .0055)
zt = surf(.0, 1.12); line('天线座', [(0, 1.09, zt+.004), (0, 1.13, zt+.012), (0, 1.16, zt+.010)], .017); line('天线杆', [(0, 1.13, zt+.015), (0, 1.22, zt+.11), (0, 1.32, zt+.21)], .0026)

cr = SN.Tex('snow_03_Displacement.jpg', 40)
def tracks(x, s, h):
    """render script"""
    a = np.interp(s, sg, pf); b = np.interp(s, sg, pr); d = np.full(x.shape, 9.0); tu = np.full(x.shape, 9.0)
    for q in (b-RH, b+RH, a-FH, a+FH): e = x-q; tu = np.where(np.abs(e) < np.abs(tu), e, tu); d = np.minimum(d, np.abs(e)-.112)
    crumb = cr(x/1.1, s/1.1); fine = cr(x/.92+.31, s/.92+.17); big = SN.fbm(x, s*.8, 2.4, 101); mid = SN.fbm(x, s, 7.5, 102, 2)
    e0 = d; d = d+.060*(big-.5)+.075*(mid-.5)+.034*(crumb-.5)
    fell = SN.ss(.60, .68, SN.fbm(x, s*.7, 3.0, 104))*SN.ss(-.085, -.02, e0); inn = (1-SN.ss(-.014, .012, d))*(1-.95*fell)
    side = np.where(np.abs(x-a) > FH, 1.0, .8); lump = np.clip((SN.fbm(x, s*.8, 3.6, 107)-.28)*2.2, 0, 1); clod = np.clip((.55*fine+.45*SN.fbm(x, s, 9, 108, 2)-.36)*2.6, 0, 1); p = np.maximum(d, 0)
    wd = .036+.040*lump; ridge = side*(.007+.020*lump+.034*clod*(.35+lump))*np.exp(-((p-.036)/wd)**2)
    thr = SN.fbm(x, s*.7, 1.3, 109); spl = side*np.clip(clod-.50+.9*(thr-.5), 0, 1)*.040*np.exp(-p/(.12+.30*thr))*(d > .03)
    slump = -.35*h*np.exp(-p/.05)*(d > 0); floor = .0012+.0016*SN.fbm(x, s, 9, 113, 2)
    return h*(1-inn)+inn*floor+(1-inn)*(ridge+spl+slump), tu, inn
E = cs[F]+3
rows = np.concatenate([np.arange(-45, E+45, .13), np.arange(E+45, E+140, .4), np.arange(E+140, 1000, 3.0)]); xs = np.arange(-8.9, 7.6, .085); X, Y = np.meshgrid(xs, rows); H = SN.height(X, Y); du = X-np.interp(Y, sg, pf)
base = SN.grid('新雪_路面', X, -rows, H, {'th': H, 'du': du}, D.materials['新雪_路面'], C)
u = np.unique(np.round(np.concatenate([np.arange(-1.5, -1.12, .035), np.arange(-1.12, -.54, .011), np.arange(-.54, .54, .045), np.arange(.54, 1.12, .011), np.arange(1.12, 1.501, .035)]), 4))
rw = np.arange(-30, E, .024); U, Y = np.meshgrid(u, rw); X = U+np.interp(Y, sg, pf); H, tu, inn = tracks(X, Y, SN.height(X, Y))
trk = SN.grid('新雪_车辙', X, -rw, H, {'th': H, 'tu': tu, 'inn': inn}, D.materials['新雪_车辙'], C); print('SNOW', len(base.data.vertices), len(trk.data.vertices))
for n in ('新雪_路面', '新雪_车辙'):
    nt = D.materials[n].node_tree; v = nt.nodes['CUT'].outputs[0]
    for f in range(0, F+2): v.default_value = -(sf(f)+FA); v.keyframe_insert('default_value', frame=f)

cl = D.meshes.new('雪泥粒'); q = [(1, 0, 0), (0, 1.2, 0), (-.9, 0, .1), (0, -.8, 0), (0, .1, .7), (.1, 0, -.6)]; cl.from_pydata(q, [], [(a, (a+1) % 4, 4) for a in range(4)]+[((a+1) % 4, a, 5) for a in range(4)]); cl.materials.append(D.materials['脏雪'])
for a, b, n in ((-6, 95, 380), (520, 648, 480)):
    for i in range(n):
        f0 = R.uniform(a, b); sd = R.choice((-1, 1)); ax = R.choice((FA, -RA)); s = sf(f0)+ax-.25; x = (PF(s) if ax > 0 else PR(s))+sd*(FH+R.uniform(-.1, .1)); v = Vector((sd*R.uniform(.1, 1.3)+R.gauss(0, .3), -R.uniform(1.5, 8), R.uniform(.5, 2.4))); r = R.uniform(.004, .017)*R.uniform(.6, 1.2); o = D.objects.new('雪泥', cl); C.objects.link(o); T_ = (v.z+math.sqrt(v.z**2+2*9.8*.04))/9.8; o.rotation_euler = [R.uniform(0, 6) for _ in range(3)]
        for k in range(6): t = T_*k/5; o.location = (x+v.x*t, -s+v.y*t, .05+v.z*t-4.9*t*t); o.keyframe_insert('location', frame=f0+t*30)
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f0-1); o.scale = (r, r, r); o.keyframe_insert('scale', frame=f0)

SRC = ('前车1', '前车2', '后车1')
def drive(src, name, x, s0, v):
    r = D.objects.new(name, None); C.objects.link(r); r.rotation_euler = (0, 0, math.pi)
    for c in D.objects[src].children:
        o = c.copy(); o.parent = r; C.objects.link(o)
    for f in (0, F+1): r.location = (x, -(s0+v*f/30), 0); r.keyframe_insert('location', frame=f)
    for fc in K.fcurves(r):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
for i, (s0, x, v, k) in enumerate(((64, 11.2, -17, 0), (150, 14.93, -19, 1), (262, 11.2, -17, 2), (350, 14.93, -20, 0), (470, 11.2, -18, 1), (560, 14.93, -19, 0), (668, 11.2, -18, 2), (760, 14.93, -19, 0))): drive(SRC[k], '对向%d' % i, x, s0, v)
for n in SRC:
    for o in (D.objects[n], *D.objects[n].children): o.hide_render = True

sn = D.materials.new('飘雪'); sn.use_nodes = True; p = sn.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.9, .92, .96, 1); p.inputs['Roughness'].default_value = .5
for k, (n, vel, top, r0) in enumerate(((7000, (.7, .4, -1.0), 48, .006), (7000, (.2, .8, -.8), 48, .006), (5000, (1.0, .1, -1.2), 48, .006), (26000, (.5, .5, -.9), 21, .008))):
    v = []; fc = []
    for i in range(n):
        c = Vector((R.uniform(-28, 24)-vel[0]*10, -R.uniform(-15, 360), R.uniform(0, top))); q = Matrix.Rotation(R.uniform(0, 6), 3, 'X')@Matrix.Rotation(R.uniform(0, 6), 3, 'Z'); r = r0*R.uniform(.6, 1.6); b0 = len(v)
        v += [tuple(c+q@Vector(p)*r) for p in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, .5), (0, 0, -.5))]; fc += [(b0+a, b0+(a+1) % 4, b0+4) for a in range(4)]+[(b0+(a+1) % 4, b0+a, b0+5) for a in range(4)]
    m = D.meshes.new('飘雪%d' % k); m.from_pydata(v, [], fc); m.materials.append(sn); o = D.objects.new('飘雪%d' % k, m); C.objects.link(o); o.visible_shadow = False
    for f in (0, F+1): o.location = Vector(vel)*f/30; o.keyframe_insert('location', frame=f)
    for c in K.fcurves(o):
        for q in c.keyframe_points: q.interpolation = 'LINEAR'

hz = D.meshes.new('灯前薄雾'); a, b = (-4.5, -19, .02), (4.5, -2.8, 1.7); vv = [(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]; hz.from_pydata(vv, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
hm = D.materials.new('灯前薄雾LOOK'); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear(); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = .012; vs.inputs['Anisotropy'].default_value = .35; nt.links.new(vs.outputs[0], o_.inputs['Volume']); hz.materials.append(hm); o = D.objects.new('灯前薄雾', hz); C.objects.link(o); o.parent = car

CAM = [(1, -5.7, 26, .3, -1.0, 0, .15, -34), (60, -7.0, 30, .2, -2.5, 0, .1, -42), (120, -7.2, 34, 0, -2.7, 0, 0, -45), (200, -7.0, 33, 0, -2.6, 0, 0, -39), (262, -6.5, 30, 0, -2.3, 0, 0, -30), (330, -6.5, 32, -.4, -2.3, 0, -.4, -19), (385, -5.8, 30.5, -.3, -1.6, 0, -.3, -9), (435, -5.9, 27.5, 0, -1.0, 0, 0, 0),
       (495, -11.0, 20.5, .3, -.6, 0, .1, 0), (552, -18.4, 8.4, 1.0, 1.6, .4, .2, 0), (600, -20.8, 1.75, 1.5, 6.5, 1.15, .1, 0), (627, -20.2, .66, 1.6, 10, 1.6, 0, 0), (648, -19.6, .52, 1.55, 12, 1.95, 0, 0)]
P = [K.spline([(c[0], tuple(float(v) for v in c[1:4])) for c in CAM], f) for f in range(F+2)]; Q = [K.spline([(c[0], tuple(float(v) for v in c[4:7])) for c in CAM], f) for f in range(F+2)]
follow = [PR(sf(f)) for f in range(F+2)]; FO = lambda f: follow[f] if 0 <= f <= F+1 else PR(sf(0)+.4*f if f < 0 else sf(F+1)+.47*(f-F-1)); w = 45; xs_ = []
for f in range(F+2): xs_.append(sum(FO(f+j) for j in range(-w, w+1))/(2*w+1))
mixx = [K.spline([(1, .15), (460, .15), (520, 1.0)], f) for f in range(F+2)]; cx = [follow[f]*mixx[f]+xs_[f]*(1-mixx[f]) for f in range(F+2)]
cam = K.camera(F, [(f, (cx[f]+P[f].z, -(sf(f)+P[f].x), P[f].y)) for f in range(F+2)], [(f, (cx[f]+Q[f].z, -(sf(f)+Q[f].x), Q[f].y)) for f in range(F+2)], [(1, 50), (435, 50), (600, 75), (648, 75)], fstop=None, shake=(.014, .07), roll=[(c[0], float(c[7])) for c in CAM], seed=63)
cd = cam.data; cd.clip_start = .05; cd.dof.use_dof = True; cd.dof.aperture_ratio = 1.33
for f in range(0, F+2, 3):
    z = (Vector((cx[f]+P[f].z, -(sf(f)+P[f].x), P[f].y))-Vector((PR(sf(f)), -(sf(f)-2.3), .8))).length; cd.dof.focus_distance = z; cd.dof.aperture_fstop = K.spline([(1, 2.0), (450, 2.0), (560, 4.0), (648, 5.0)], f); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
import look
look.wear(.6, skip=('玻璃', 'L_漆', '尾灯', '漆_', '沥青', '缝', '夜', '路牌', '钠灯'))

for c in json.load(open(os.path.join(CL, 'takes', 's09_subs.json'), encoding='utf-8'))['06-03']:
    if c['k'] == 'line': T.CUES.append(dict(k='line', who=c['who'], zh=c['zh'], en=c['en'], f0=c['start'], f1=c['start']+c['dur']))
    elif c['k'] == 'narr': T.narr(c['zh'], c['start'], c['start']+c['dur'])
T.finish(cam)
