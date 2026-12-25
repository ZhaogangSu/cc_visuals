"""render script"""
import sys, os, bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, noise, bvhtree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '_06b'))
import util as U
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import text3d as T, look, car_dress as C
frames, lines = U.setup(HERE)
C.dress(front=True, rear=True, fog=.06, beam=0, mints=False, rear_dent=False, lights=False)
D = bpy.data; SC = bpy.context.scene; fr = U.fr; V = Vector; rnd = random.Random(618)
bpy.context.view_layer.update()
ROOT = D.objects['LINCOLN_ROOT']; BODY = D.objects['LINCOLN_BODY']; W = ROOT.matrix_world.copy(); WI = W.inverted()
T0 = 9.3; CATCH = 9.95
U.hide('办公室', '灯_办公室', '压车机', '散件')

def link(o, parent=None, m=None):
    """render script"""
    SC.collection.objects.link(o)
    if parent: o.parent = parent
    if m is not None: o.matrix_basis = m if parent else W @ m
    return o
def interp(ob, kind):
    for path in {c.data_path for c in T._fc(ob)}:
        for c in U.curves(ob, path):
            for k in c.keyframe_points: k.interpolation = kind
def ease(a, b, t): return U.smooth((t-a)/(b-a))

MEL = V((-.42, .80, 0)); seat = D.objects['INT_BODY_SEATS_REAR']; me = seat.data
A = np.array(WI @ seat.matrix_world); Ai = np.linalg.inv(A)
co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); c = co @ A[:3, :3].T + A[:3, 3]
dx, dy = (c[:, 0]-MEL.x)/.17, (c[:, 1]-MEL.y)/.15; r2 = dx*dx+dy*dy; th = np.arctan2(dy, dx); low = np.clip((.66-c[:, 2])/.05, 0, 1)*(c[:, 2] > .45)
thigh = sum(np.exp(-((c[:, 0]-MEL.x-q*.088)/.055)**2) for q in (-1, 1))*np.clip((.86-c[:, 1])/.12, 0, 1)*np.clip((c[:, 1]-.50)/.10, 0, 1)
seatb = np.exp(-(((c[:, 0]-MEL.x)/.17)**2+((c[:, 1]-.835)/.095)**2)**1.3)
c[:, 2] -= low*(.0085*thigh+.020*seatb - .0022*np.exp(-((np.sqrt(r2)-1.05)/.33)**2)*np.sin(th*9+np.sin(th*4)*1.7))
bz = (c[:, 2]-.86)/.15; bx = (c[:, 0]-MEL.x)/.17; back = np.clip((c[:, 1]-.97)/.05, 0, 1)
c[:, 1] += back*.014*np.exp(-(bx*bx+bz*bz))
X0 = -.355; win = np.exp(-(np.abs(c[:, 0]-X0)/.135)**2.6)
E = np.empty(len(me.edges)*2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); isl = np.arange(len(c))
while True:
    q = isl.copy(); np.minimum.at(q, E[:, 0], isl[E[:, 1]]); np.minimum.at(q, E[:, 1], isl[E[:, 0]]); q = q[q]
    if (q == isl).all(): break
    isl = q
lowisl = np.zeros(len(c), bool); hi = np.zeros(len(c)); np.maximum.at(hi, isl, c[:, 2]); lowisl = hi[isl] < .62
g = lowisl & (c[:, 1] > .885); d_ = c[g, 1]-.885; k_ = .30; rnd_ = np.clip(d_/.186, 0, 1)
shut_ = c.copy()
for cc, q in ((shut_, .22), (c, 1.)): cc[g, 1] = .885+d_*(1-q*win[g]*(1-k_)); cc[g, 2] -= q*win[g]*.020*rnd_**2*(cc[g, 2] > .47)
b_ = ~lowisl & (c[:, 1] > .94); lo = np.clip((.74-c[:, 2])/.20, 0, 1); lo = lo*lo*(3-2*lo); shut_[b_, 1] += .22*(win*lo*.030)[b_]; c[b_, 1] += (win*lo*.030)[b_]; OPEN = c @ Ai[:3, :3].T + Ai[:3, 3]; c = shut_
e_ = np.empty(len(c)); me.attributes['cd_edge'].data.foreach_get('value', e_); cn_ = np.maximum(1, np.bincount(E.ravel(), minlength=len(c)))
for _ in range(14): e_ = .4*e_+.6*(np.bincount(E[:, 0], e_[E[:, 1]], len(c))+np.bincount(E[:, 1], e_[E[:, 0]], len(c)))/cn_
C._attr(me, 'cd_edge', e_)
co = c @ Ai[:3, :3].T + Ai[:3, 3]; me.vertices.foreach_set('co', co.ravel()); me.update()
C._attr(me, 'cd_use', np.clip(.12+.88*low*np.exp(-r2*.42)+.35*low*thigh+.75*back*np.exp(-(bx*bx+bz*bz)*.45)+.5*win*np.exp(-((c[:, 1]-.93)/.05)**2), 0, 1))
TREE = bvhtree.BVHTree.FromPolygons([V(x) for x in c], [tuple(p.vertices) for p in me.polygons])
seat.shape_key_add(name='Basis'); sk = seat.shape_key_add(name='give'); sk.data.foreach_set('co', OPEN.ravel());
for t_, v_ in ((0, 0), (10.75, 0), (11.40, 1)): sk.value = v_; sk.keyframe_insert('value', frame=fr(t_))
def ground(x, y): return TREE.ray_cast(V((x, y, 1.0)), V((0, 0, -1)))
RR = .0100
XR = -.360
def rest(y, x=XR, yaw=None):
    z = [ground(x+dx, y+dy) for dx in (-.016, 0, .016) for dy in (-.004, .004)] if yaw is None else [ground(x+math.cos(yaw)*a-math.sin(yaw)*b, y+math.sin(yaw)*a+math.cos(yaw)*b) for a in (-.033, -.02, -.008, .006, .02) for b in (-.006, 0, .006)]
    return max((h[0].z for h in z if h[0] is not None), default=.40)+RR
YS = .800; CANDY = V((XR, YS, rest(YS)))
CUP = V((-.058, .703, .6742)); LAND = V((-.270, .752, rest(.752, -.270)))
print('SLOT', [(round(y, 3), round(rest(y)-RR, 3)) for y in [.80+.01*i for i in range(26)]])

s = C.N('座皮'); use, ed, tc = s.attr('cd_use'), s.attr('cd_edge'), s.tc(); wt = s.warp(tc, 9, .008); pol = s.step(use, .30, .95); patch = s.step(s.noise(9, 3), .30, .66)
n = s.bump(s.scan('leather_h.png', .21), .0011, s.add(.95, s.mul(pol, -.45))); n = s.bump(s.scan('crease_h.png', .19, v=wt, off=(.37, .11, .63)), .0040, s.add(.14, s.mul(use, patch, .75)), n)
n = s.bump(s.noise(1., 4, s.scale(s.warp(tc, 14, .02), (26, 95, 60)), .6), .0026, s.mul(use, .40), n); n = s.bump(s.noise(30, 2), .004, .16, n)
base = s.mixc(s.noise(4.5, 4), (.30, .302, .298), (.375, .375, .368)); base = s.mixc(s.mul(pol, .55), base, (.405, .398, .378)); fold = s.step(s.scan('crease_c.jpg', .19, v=wt, off=(.37, .11, .63)), .55, .95)
base = s.mixc(s.mul(fold, s.add(.12, s.mul(use, .34))), base, (.17, .155, .13)); base = s.mixc(s.mul(s.step(ed, -.08, -.45), .40), base, (.165, .155, .14)); base = s.mixc(s.mul(s.step(ed, .10, .6), .28), base, (.46, .435, .39))
ro = s.add(.50, s.mul(pol, -.15), s.mul(s.add(s.scan('leather_r.jpg', .21), -.5), .22), s.mul(s.scan('smear.jpg', .45), -.07)); SKIN = s.end(s.princ(Base_Color=base, Roughness=ro, Specular_IOR_Level=.46, Normal=n).outputs[0])
for o_ in (seat, D.objects['INT_BODY_ARMREST_REAR']):
    if o_ is not seat: o_.data = o_.data.copy()
    for i_, m_ in enumerate(o_.data.materials):
        if m_ and m_.name == 'LI_leather': o_.data.materials[i_] = SKIN

mir = D.objects['REARVIEW_MIRROR']; mc = V((0, -.415, 1.345)); SEATV = V((-.250, .81, .570)); C0 = V((.045, .56, 1.262))
n = ((C0-mc).normalized()+(SEATV-mc).normalized()).normalized(); xx = V((0, 0, 1)).cross(n).normalized(); yy = n.cross(xx)
gm = [i for i, m in enumerate(mir.data.materials) if m.name == 'LI_mirror'][0]; gv = {v for p in mir.data.polygons if p.material_index == gm for v in p.vertices}
G = [mir.data.vertices[i].co for i in gv]; gx = [min(v.x for v in G), max(v.x for v in G)]; gy = [min(v.y for v in G), max(v.y for v in G)]; gz = max(v.z for v in G)
MM = Matrix((( xx.x, yy.x, n.x, mc.x), (xx.y, yy.y, n.y, mc.y), (xx.z, yy.z, n.z, mc.z), (0, 0, 0, 1)))
mir.parent = BODY; mir.matrix_parent_inverse = Matrix(); mir.matrix_basis = MM
pl = mc+n*gz; REF = Matrix.Translation(pl) @ (Matrix.Identity(3)-2*Matrix([[n[i]*n[j] for j in range(3)] for i in range(3)])).to_4x4() @ Matrix.Translation(-pl)
on = lambda x, y, z=0.: MM @ V((x, y, gz+z))
print('MIRROR', gx, gy, gz, 'n', n[:])
gl = D.materials['LI_mirror'].node_tree.nodes['Principled BSDF'].inputs; gl['Base Color'].default_value = (.93, .945, .945, 1); gl['Roughness'].default_value = .0

m2 = lambda p: REF @ V(p)
cy = on((gx[0]+gx[1])/2, (gy[0]+gy[1])/2)
TOP = V((XR+.004, .925, .575))
HOLL = V((-.330, .81, .555))
K = [
 (0.0, C0, cy+V((.020, 0, -.030)), 50, cy, 0),
 (1.5, V((.042, .39, 1.274)), cy+V((.012, 0, -.018)), 50, cy, 0),
 (3.1, V((.036, .14, 1.292)), cy+V((.005, 0, -.010)), 50, cy, 0),
 (4.5, V((.026, -.060, 1.310)), cy+V((0, 0, -.004)), 54, cy, 0),
 (5.3, V((.016, -.215, 1.328)), cy+V((0, 0, -.001)), 60, cy, 0),
 (6.3, m2((-.030, -.300, 1.300)), m2((-.250, .81, .590)), 60, m2(HOLL), .35),
 (7.2, m2((-.090, -.03, 1.165)), m2((-.235, .80, .592)), 57, m2(HOLL), .9),
 (8.2, m2((-.130, .13, .990)), m2((-.195, .77, .605)), 50, m2(HOLL), 1),
 (9.2, m2((-.150, .205, .880)), m2((-.172, .745, .628)), 47, m2(CUP), 1),
 (10.0, m2((-.185, .240, .815)), m2((-.180, .745, .640)), 47, m2(CUP.lerp(LAND, .4)), 1),
 (10.5, m2((-.245, .335, .735)), m2((-.295, .815, .565)), 60, m2((-.310, .83, .56)), 1),
 (11.05, m2((-.292, .440, .690)), m2((-.350, .905, .542)), 72, m2((XR, .925, .545)), 1),
 (11.5, m2((-.325, .570, .685)), m2((-.358, .945, .510)), 60, m2((XR, .945, .53)), 1),
 (12.15, m2((-.348, .79, .655)), m2((-.358, .990, .43)), 45, m2((XR, .97, .46)), 1),
 (12.8, m2((-.357, .925, .580)), m2((-.359, 1.015, .37)), 40, m2((XR, .98, .42)), 1),
 (13.7, m2((-.357, .935, .520)), m2((-.360, 1.030, .28)), 40, m2((XR, .985, .35)), 1)]
cd = D.cameras.new('cam'); cam = D.objects.new('cam', cd); SC.collection.objects.link(cam); SC.camera = cam
cd.sensor_width = 36; cd.clip_start = .004; cd.clip_end = 3000; cd.dof.use_dof = True; cam.rotation_mode = 'QUATERNION'
sp = [[(k[0], V(k[i])) for k in K] for i in (1, 2, 4)]; ls = [(k[0], V((k[3], k[5], 0))) for k in K]
nz = lambda ch, f, t: noise.noise(V((t*f, ch*17.3+3.1, 6.6)))
def jolt(t):
    if t < T0: return 0.
    if t < CATCH: return .30*math.sin(2*math.pi*7.2*t)*(.6+.4*math.sin(2*math.pi*2.4*(t-T0)))*min(1, (t-T0)*8)
    u = t-CATCH; return 1.25*math.exp(-3.1*u)*math.cos(2*math.pi*2.1*u)*min(1, u*14+.2) + .05*math.sin(2*math.pi*9.3*t)
BODY.rotation_mode = 'XYZ'; b0 = BODY.rotation_euler.copy(); bl0 = BODY.location.copy()
KC = None; last = None; FX = Matrix.Diagonal((-1, 1, 1))

FO = [(0, 0), (4.0, 0), (5.1, 1)]
def fomix(t):
    for (a, x), (b, y) in zip(FO, FO[1:]):
        if t <= b: return x+(y-x)*ease(a, b, t)
    return FO[-1][1]
FS = [(0, 5.6), (1.9, 5.6), (3.2, 18), (4.5, 18), (5.3, 9), (7.2, 8), (9.0, 12), (10.5, 13), (12.3, 13), (14, 13)]
for f in range(0, frames+2):
    t = (f-1)/30; p, q, fo = [U._spline(s, t) for s in sp]; le = U._spline(ls, t); a = .30
    if t < 6.3: fo = cy.lerp(m2(HOLL), fomix(t))
    p = p+V([a*(.010*nz(i, .4, t)+.0014*nz(i+5, 2.3, t)) for i in range(3)])
    j_ = jolt(t); p = p+V((j_*.0009, 0, abs(j_)*.0005))
    up = V((0, 0, 1)).lerp((REF.to_3x3() @ V((0, 0, 1))), max(0, min(1, le.y))).normalized(); fw = (q-p).normalized()
    fw = (fw+V([.0035*nz(i+10, .45, t)+.0006*nz(i+15, 2.9, t) for i in range(3)])).normalized()
    rt = fw.cross(up).normalized(); uu = rt.cross(fw); R = Matrix((rt, uu, -fw)).transposed(); d = (p-pl).dot(n)
    if KC is None and d < .013: KC = f
    M4 = Matrix.Translation(p) @ R.to_4x4()
    if KC is not None: M4 = REF @ M4
    M4 = W @ M4; R = M4.to_3x3(); R = R @ FX if KC is not None else R
    x = R.to_quaternion()
    if last and x.dot(last) < 0 and f != KC: x.negate()
    if f == KC:
        for pth in ('location', 'rotation_quaternion', 'scale'): cam.keyframe_insert(pth, frame=f-.6)
    last = x; cam.location = M4.translation; cam.rotation_quaternion = x; cd.lens = le.x; cd.dof.focus_distance = max(.03, (fo-p).dot(fw))
    cam.scale = (-1 if KC is not None else 1, 1, 1)
    for j in range(len(FS)-1):
        if FS[j][0] <= t <= FS[j+1][0]: cd.dof.aperture_fstop = FS[j][1]+(FS[j+1][1]-FS[j][1])*(t-FS[j][0])/(FS[j+1][0]-FS[j][0])
    for g in ([f] if f != KC else [f-.45, f]):
        cam.keyframe_insert('location', frame=g); cam.keyframe_insert('rotation_quaternion', frame=g); cam.keyframe_insert('scale', frame=g)
    cd.keyframe_insert('lens', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
interp(cam, 'LINEAR'); print('THROUGH THE GLASS at frame', KC, (KC-1)/30)
def until_glass(o):
    for f, v in ((1, False), (KC-1, False), (KC, True)): o.hide_render = v; o.keyframe_insert('hide_render', frame=f)
for o in (mir, D.objects['INT_BODY_MIRROR_STEM'], D.objects['INT_BODY_ROSARY']): until_glass(o)

class N:
    def __init__(s, name):
        s.m = D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('OutputMaterial')
    def n(s, k, **a):
        x = s.t.nodes.new('ShaderNode'+k)
        for q, v in a.items(): setattr(x, q, v)
        return x
    def put(s, sock, v):
        if hasattr(v, 'links'): s.t.links.new(v, sock)
        else: sock.default_value = v
        return s
    def math(s, op, a, b=0., c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp); s.put(x.inputs[0], a); s.put(x.inputs[1], b)
        if c is not None: s.put(x.inputs[2], c)
        return x.outputs[0]
    def mix(s, f, a, b):
        x = s.n('MixShader'); s.put(x.inputs[0], f); s.put(x.inputs[1], a); s.put(x.inputs[2], b); return x.outputs[0]
    def val(s, pairs, interp='BEZIER'):
        x = s.n('Value');
        for t, v in pairs: x.outputs[0].default_value = v; x.outputs[0].keyframe_insert('default_value', frame=fr(t))
        for c in T._fc(s.t):
            for k in c.keyframe_points: k.interpolation = interp
        return x.outputs[0]
    def noise(s, scale, detail=6, vec=None, rough=.55):
        x = s.n('TexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough
        s.put(x.inputs['Vector'], vec or s.n('TexCoord').outputs['Object']); return x.outputs[0]
    def step(s, v, a, b):
        x = s.n('MapRange', interpolation_type='SMOOTHSTEP'); s.put(x.inputs[0], v); s.put(x.inputs[1], a); s.put(x.inputs[2], b); return x.outputs[0]
    def princ(s, **a):
        x = s.n('BsdfPrincipled')
        for k, v in a.items(): s.put(x.inputs[k.replace('_', ' ')], v)
        return x
    def ramp(s, f, a, b):
        x = s.n('Mix', data_type='RGBA'); s.put(x.inputs[0], s.step(f, .3, .7)); x.inputs[6].default_value = a; x.inputs[7].default_value = b; return x.outputs[2]
    def end(s, sh): s.put(s.out.inputs[0], sh); return s.m

w2, h2 = (gx[1]-gx[0])/2, (gy[1]-gy[0])/2; gcx, gcy = (gx[0]+gx[1])/2, (gy[0]+gy[1])/2
def film(name, z, mat):
    m = D.meshes.new(name); P = []; nseg = 64; rad = h2*.55
    for i in range(nseg):
        a = 2*math.pi*i/nseg; sx, sy = math.copysign(1, math.cos(a)), math.copysign(1, math.sin(a)); P.append((gcx+sx*(w2-rad-.0015)+math.cos(a)*rad, gcy+sy*(h2-rad-.0012)+math.sin(a)*rad, 0))
    m.from_pydata(P, [], [list(range(nseg))]); m.materials.append(mat); o = link(D.objects.new(name, m), BODY, MM @ Matrix.Translation((0, 0, gz+z))); until_glass(o); return o
s = N('镜面雾气'); dry = s.val([(0, .34), (1.1, .20), (1.4, .20), (3.2, .92), (3.8, 1.2)]); tc = s.n('TexCoord').outputs['Object']
sp_ = s.n('SeparateXYZ'); s.put(sp_.inputs[0], tc); q1 = s.math('DIVIDE', sp_.outputs[0], w2); q2 = s.math('DIVIDE', sp_.outputs[1], h2*1.6)
rr = s.math('ADD', s.math('MULTIPLY', q1, q1), s.math('MULTIPLY', q2, q2)); edge = s.math('ADD', s.math('MULTIPLY', s.noise(75, 8, tc, .68), .55), s.math('SUBTRACT', .52, s.math('MULTIPLY', rr, .34)))
a = s.math('MULTIPLY', s.step(edge, dry, s.math('ADD', dry, .22)), .93)
fine = s.noise(2600, 1, tc); a = s.math('MULTIPLY', a, s.math('ADD', s.math('MULTIPLY', fine, .5), .75), clamp=True)
wipe = s.math('MULTIPLY', s.step(s.noise(22, 5, tc), .50, .75), s.val([(0, .05), (3.8, .03), (5.2, 0)])); a = s.math('MAXIMUM', a, wipe)
fog = s.princ(Base_Color=(.70, .74, .77, 1), Roughness=.85, Emission_Color=(.80, .86, .95, 1), Emission_Strength=.022)
film('FOG', .0004, s.end(s.mix(a, s.n('BsdfTransparent').outputs[0], fog.outputs[0])))

nn = lambda a, b, c: noise.noise(V((a, b, c)))
ROLL = link(D.objects.new('MEL_ROLL', None), BODY, Matrix.Translation(CANDY)); ROLL.rotation_mode = 'QUATERNION'
hr = next((o for o in D.objects if o.get('hero_part') == 'HERO_mints_ROOT'), None)
if hr is None:
    with bpy.data.libraries.load(os.path.join(HERE, '..', '..', 'hero', 'mints.blend'), link=False) as (src, dst): dst.collections = ['HERO_mints']
    SC.collection.children.link(dst.collections[0]); hr = D.objects['HERO_mints_ROOT']
hr.parent = ROLL; hr.matrix_parent_inverse = Matrix(); hr.matrix_basis = Matrix.Translation((-.010, 0, -.0099)) @ Matrix.Diagonal((1, -1, 1, 1))
s = N('白糖'); pr = s.princ(Base_Color=(.90, .90, .87, 1), Roughness=.55, Subsurface_Weight=.25, Subsurface_Scale=.002); bp = s.n('Bump'); s.put(bp.inputs['Height'], s.noise(2200, 3)).put(bp.inputs['Distance'], .0002).put(bp.inputs['Strength'], .5); s.put(pr.inputs['Normal'], bp.outputs[0]); MINT = s.end(pr.outputs[0])
import bmesh
for o in [o for o in D.objects if o.name.startswith('MINTS')]: D.objects.remove(o, do_unlink=True)

LIP, SLIP, TL = 11.05, 11.45, CATCH+.283; YL = .932; LEAN = math.radians(17)
XA = Matrix.Rotation; path = lambda u: V((LAND.x+(XR-LAND.x)*(1-(1-u)**1.5), LAND.y+(YL-LAND.y)*u, 0))
arc = [0.]
for i in range(60): arc.append(arc[-1]+(path((i+1)/60)-path(i/60)).length)
SPL = math.radians(6)
q0 = lambda l_: (XA(-(math.pi/2+l_), 3, 'Y') @ XA(math.radians(35), 3, 'X')).to_quaternion()
def flat_q(yaw, spin, tip=0): return (XA(yaw, 3, 'Z') @ XA(tip, 3, 'Y') @ XA(spin, 3, 'X')).to_quaternion()
qL = flat_q(math.radians(34), SPL+arc[-1]/RR)
for f in range(1, frames+2):
    t = (f-1)/30
    if t < CATCH: j_ = jolt(t); p_ = CUP+V((.0012*j_, .0010*jolt(t+.03), .0015*abs(j_))); q_ = q0(LEAN+.05*j_)
    elif t < TL:
        u = t-CATCH; v = u/(TL-CATCH); p_ = CUP.lerp(LAND, v**1.35); p_.z = CUP.z+1.04*u-.5*9.81*u*u; q_ = q0(LEAN).slerp(qL, U.smooth(min(1, v*1.05)))
        if v > .8: p_.z = max(p_.z, rest(p_.y, p_.x))
    elif t < LIP:
        u = (t-TL)/(LIP-TL); w_ = u**.92; p_ = path(w_); b1, b2 = (t-TL)/.115, (t-TL-.115)/.07; hop = .011*4*b1*(1-b1) if b1 < 1 else (.0035*4*b2*(1-b2) if b2 < 1 else 0)
        yw = math.radians(34-40*U.smooth(u)); g1 = rest(p_.y, p_.x, yw); p_.z = g1+.0018*(1-U.smooth(u))+(rest(YL)-g1)*U.smooth(max(0, (u-.85)/.15))+hop; q_ = flat_q(yw, SPL+(arc[-1]-arc[min(60, int(w_*60))]-(arc[min(60, int(w_*60)+1)]-arc[min(60, int(w_*60))])*(w_*60-int(w_*60)))/RR, math.radians(5)*math.sin(b1*7)*math.exp(-3*b1))
    else:
        tip = 0; drop = 0
        if t < SLIP: u = t-LIP; y = YL+.0022*math.sin(u*17)*math.exp(-5*u)+.006*max(0, (u-.2)/(SLIP-LIP-.2))**2
        else: u = t-SLIP; y = YL+.006+min(.024, .20*u+.10*u*u); tip = min(1.15, 5.2*u*u+.6*u); drop = .176*min(1, u/.57)**2.2
        y1 = YL+.006; p_ = V((XR, y, rest(min(y, y1)) if t < SLIP else rest(y1)-drop)); q_ = flat_q(math.radians(-6), SPL-(y-YL)/RR, tip)
    if f > 1 and q_.dot(ql_) < 0: q_.negate()
    ql_ = q_.copy(); ROLL.location = p_; ROLL.rotation_quaternion = q_
    ROLL.keyframe_insert('location', frame=f); ROLL.keyframe_insert('rotation_quaternion', frame=f)
    if T0-.1 <= t <= 12.6:
        j_ = jolt(t); BODY.rotation_euler = (b0.x+math.radians(.10*j_), b0.y+math.radians(.34*j_), b0.z); BODY.location = bl0+V((0, 0, .0016*j_)); BODY.keyframe_insert('rotation_euler', frame=f); BODY.keyframe_insert('location', frame=f)
interp(ROLL, 'LINEAR')
rg = random.Random(7)
lint = D.meshes.new('缝里碎屑'); bm = bmesh.new()
for i in range(170):
    x_ = rg.uniform(-.60, -.13); y_ = .931+rg.gauss(0, .0045); g_ = ground(x_, y_)
    if g_[0] is None: continue
    rr_ = .00018+.0011*rg.random()**3; M_ = Matrix.Translation((x_, y_, g_[0].z+rr_*.4)) @ Matrix.Rotation(rg.random()*6, 4, V((rg.random(), rg.random(), 1))) @ Matrix.Diagonal((rr_*rg.uniform(1, 3), rr_*rg.uniform(.4, .8), rr_*rg.uniform(.3, .7), 1)); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1, matrix=M_)
bm.to_mesh(lint); bm.free(); lint.materials.append(U.mat('碎屑', (.16, .135, .10), .9)); link(D.objects.new('缝里碎屑', lint), BODY, Matrix())

ys = np.arange(.56, .925, .002); prof_ = np.array([np.mean([(lambda h: h[0].z if h[0] else .5)(ground(x_, y_)) for x_ in (-.62, -.24, -.20)]) for y_ in ys]); sm_ = np.convolve(np.pad(prof_, 12, 'edge'), np.ones(25)/25, 'valid'); dv = sm_-prof_
pleat = [ys[i] for i in range(3, len(ys)-3) if dv[i] > .0006 and dv[i] == dv[max(0, i-8):i+9].max()]; print('PLEATS', [round(float(p_), 3) for p_ in pleat])
P = []; F = []; K_, R_n = 6, 5
for yp in pleat:
    for side in (-.0045, .0045):
        x_ = -.655
        while x_ < -.165:
            a_ = ground(x_, yp+side); e_ = ground(x_+.0034, yp+side); x0_ = x_; x_ += .0050+rg.uniform(-.0002, .0002)
            if a_[0] is None or e_[0] is None: continue
            p0, p1 = V((x0_, yp+side, a_[0].z)), V((x0_+.0034, yp+side+rg.uniform(-.0003, .0003), e_[0].z)); b0_ = len(P)
            for i in range(R_n):
                u = i/(R_n-1); q = p0.lerp(p1, u); q.z += .00030*math.sin(math.pi*u)-.00012; rad_ = .00046*(.55+.45*math.sin(math.pi*u))
                P += [(q.x, q.y+rad_*math.cos(2*math.pi*j/K_), q.z+rad_*math.sin(2*math.pi*j/K_)) for j in range(K_)]
            F += [(b0_+i*K_+j, b0_+i*K_+(j+1) % K_, b0_+(i+1)*K_+(j+1) % K_, b0_+(i+1)*K_+j) for i in range(R_n-1) for j in range(K_)]
if P: m = D.meshes.new('针脚'); m.from_pydata(P, [], F); m.materials.append(U.mat('针脚线', (.46, .45, .41), .7)); m.polygons.foreach_set('use_smooth', [True]*len(F)); link(D.objects.new('针脚', m), BODY, Matrix())

bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[max(bm.faces, key=lambda q: q.calc_center_median().z)], context='FACES'); m = D.meshes.new('well'); bm.to_mesh(m); bm.free(); m.materials.append(U.mat('座下黑', (.006, .006, .007), .95))
link(D.objects.new('座下黑', m), BODY, Matrix.Translation((XR, .985, .36)) @ Matrix.Diagonal((.36, .075, .20, 1)))

for o in list(D.objects):
    if o.name.startswith(('L_水珠', 'L_刚落', 'CD_水珠', 'CD_气')): o.visible_shadow = False

def lamp(name, a, b, e, col, size, spot):
    l = U.light(W @ V(a), e, col, size, 'SPOT', at=W @ V(b), name=name); l.data.spot_size = math.radians(spot); l.data.spot_blend = .35; return l
def dim(d, pairs):
    e = d.energy
    for t, v in pairs: d.energy = e*v; d.keyframe_insert('energy', frame=fr(t))
CW, WM = (.62, .80, 1), (1, .68, .40)
LAMP = V((.50, .875, 1.160))

moon = U.light(W @ V((.80, .70, 1.215)), 11., (.60, .77, 1), .022, 'SPOT', at=W @ V((-.27, .80, .585)), name='窗外冷灯'); moon.data.spot_size = math.radians(30); moon.data.spot_blend = .75

key_ = U.light(W @ LAMP, 5.5, WM, .030, 'SPOT', at=W @ CUP, name='阅读灯'); key_.data.spot_size = math.radians(8.5); key_.data.spot_blend = 1.; key_.rotation_mode = 'QUATERNION'
for f in range(1, frames+2, 2):
    SC.frame_set(f); g_ = (WI @ ROLL.matrix_world.translation); g_.z = min(max(g_.z, .55), .69); key_.rotation_quaternion = (W.to_3x3() @ (g_-LAMP)).to_track_quat('-Z', 'Y'); key_.keyframe_insert('rotation_quaternion', frame=f)
SC.frame_set(1)
SAG = [(0, 1), (T0, 1), (T0+.05, .25), (T0+.18, .5), (T0+.30, .22), (T0+.44, .55), (T0+.56, .25), (CATCH, .3), (CATCH+.10, 1.5), (CATCH+.35, 1.1), (CATCH+.8, 1.25), (12.2, 1.2), (12.9, .4)]
dim(moon.data, [(0, 1), (12.0, 1), (12.95, 0)])
dim(key_.data, SAG[:-2]+[(12.2, 1.2), (12.95, 0)]); D.objects['L_INT_DOME_REAR'].data.energy = 0
dash = D.objects['L_INT_DASH'].data; dash.energy = .10; dim(dash, [(0, .5), (T0, .5), (T0+.05, .1), (T0+.18, .3), (T0+.30, .1), (T0+.44, .3), (CATCH, .15), (CATCH+.1, 2.6), (CATCH+.4, 2.), (12.2, 2.), (12.95, 0)])
cold = U.light(W @ V((-.1, -.70, 1.36)), .045, (.42, .62, 1), .55, 'AREA', at=W @ V((-.30, .95, .70)), name='冷补').data; cold.shape = 'DISK'
rim = U.light(W @ V((.34, -.80, 1.43)), .55, (.80, .88, 1), .03, 'AREA', at=W @ V((.02, -.41, 1.27)), name='珠光'); rim.data.spread = math.radians(50); rim.visible_camera = False
for d_ in (cold, rim.data): dim(d_, [(0, 1), (12.2, 1), (12.95, 0)])
glow = U.light(W @ V((.36, -.55, 1.12)), .07, (.80, .95, .88), .12, 'AREA', at=W @ V((-.30, .95, .70)), name='仪表反光').data
dim(glow, [(0, 0), (CATCH, 0), (CATCH+.07, 1.5), (CATCH+.16, .3), (CATCH+.24, 1.25), (CATCH+.5, 1.), (12.2, 1.), (12.95, 0)])
for n_, v in (('灯_院子', .010), ('灯_大门', .012), ('灯_大道', .02)):
    for o in D.collections[n_].objects:
        if o.type == 'LIGHT': o.data.energy *= v; dim(o.data, [(0, 1), (12.2, 1), (12.95, 0)])

for m_ in D.materials:
    if m_.name.startswith(('LED亮', '路灯亮')): m_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .5 if m_.name.startswith('LED') else 1.4
    if m_.name.startswith('漆_') and m_.node_tree:
        for n_ in m_.node_tree.nodes:
            if n_.type == 'EMISSION' and not n_.inputs[1].is_linked: n_.inputs[1].default_value *= .06
for o in D.objects:
    if o.type == 'MESH' and o.name.startswith(('探照灯', '招牌灯架')): o.hide_render = True
nt_ = SC.world.node_tree
for bg in [x for x in nt_.nodes if x.type == 'BACKGROUND']:
    st = bg.inputs[1]
    if st.is_linked:
        mu = nt_.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .10; nt_.links.new(st.links[0].from_socket, mu.inputs[0]); nt_.links.new(mu.outputs[0], st)
    else: st.default_value *= .10
for n_ in ('L_水珠', 'L_刚落的雪粒'):
    me_ = D.objects[n_].data; lab = np.arange(len(me_.vertices)); ed_ = np.empty(len(me_.edges)*2, int); me_.edges.foreach_get('vertices', ed_); ed_ = ed_.reshape(-1, 2)
    while True:
        lo_ = lab.copy(); m_ = np.minimum(lab[ed_[:, 0]], lab[ed_[:, 1]]); np.minimum.at(lo_, ed_[:, 0], m_); np.minimum.at(lo_, ed_[:, 1], m_); lo_ = lo_[lo_]
        if (lo_ == lab).all(): break
        lab = lo_
    ids = np.unique(lab); gone = np.isin(lab, ids[np.random.default_rng(58).random(len(ids)) > .3]); bm = bmesh.new(); bm.from_mesh(me_); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(gone)[0]], context='VERTS'); bm.to_mesh(me_); bm.free()
arm = D.objects['INT_BODY_ARMREST_FRONT']; hg = W @ Matrix.Translation((0, .10, .62)); arm.matrix_world = hg @ Matrix.Rotation(math.radians(84), 4, 'X') @ hg.inverted() @ arm.matrix_world
if D.objects.get('CD_气_L_风挡'): D.objects['CD_气_L_风挡'].hide_render = True
st_ = D.objects['INT_BODY_MIRROR_STEM']; st_.data = st_.data.copy()
for i_, m_ in enumerate(st_.data.materials):
    if m_ and m_.name == 'LI_white': st_.data.materials[i_] = D.materials['LI_black']
ro_ = D.objects['INT_BODY_ROSARY']; pv_ = W @ V((.02, -.405, 1.315)); ro_.matrix_world = Matrix.Translation(pv_) @ Matrix.Scale(.80, 4) @ Matrix.Translation(-pv_) @ ro_.matrix_world
def tone(name, col, rough=None, bump=None):
    m_ = D.materials.get(name)
    if m_ is None or not m_.node_tree or not any(n_.type == 'BSDF_PRINCIPLED' for n_ in m_.node_tree.nodes): return m_
    t_ = m_.node_tree; p_ = next(n_ for n_ in t_.nodes if n_.type == 'BSDF_PRINCIPLED'); b_ = p_.inputs['Base Color']
    mx = t_.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*col, 1)
    if b_.is_linked: t_.links.new(b_.links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = b_.default_value
    t_.links.new(mx.outputs[2], b_)
    if rough is not None:
        for l_ in list(p_.inputs['Roughness'].links): t_.links.remove(l_)
        p_.inputs['Roughness'].default_value = rough
    return m_
fs_ = D.objects['INT_BODY_SEATS_FRONT']; fk = SKIN.copy(); fk.name = '座皮前'; tone('座皮前', (.24, .225, .21))
for i_, m_ in enumerate(fs_.data.materials):
    if m_ and m_.name.startswith('LI_leather'): fs_.data.materials[i_] = fk
tone('LI_trim', (.50, .47, .44)); tone('LI_dashlow', (.42, .36, .31)); tone('LI_dashtop', (.80, .74, .70))
s = C.N('绒顶'); tc = s.tc(); pile = s.noise(1500, 3, None, .7); lay = s.noise(7, 4, s.warp(tc, 5, .05))
hd = s.end(s.princ(Base_Color=s.mixc(s.step(lay, .38, .64), (.150, .128, .106), (.205, .178, .150)), Roughness=.97, Specular_IOR_Level=.12, Sheen_Weight=.55, Sheen_Roughness=.35, Sheen_Tint=(.75, .66, .55, 1), Normal=s.bump(pile, .0011, .9, s.bump(lay, .004, .25))).outputs[0])
s = C.N('安全带织纹'); tc = s.tc(); sx_ = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(tc, sx_.inputs[0])
def wave(v_, k_):
    a_ = s.t.nodes.new('ShaderNodeMath'); a_.operation = 'MULTIPLY'; s.t.links.new(v_, a_.inputs[0]); a_.inputs[1].default_value = k_; b_ = s.t.nodes.new('ShaderNodeMath'); b_.operation = 'SINE'; s.t.links.new(a_.outputs[0], b_.inputs[0]); return b_.outputs[0]
rib = s.mul(s.add(s.mul(wave(s.add(sx_.outputs[0], s.mul(sx_.outputs[1], .35)), 3300), .5), .5), s.add(s.mul(wave(s.add(sx_.outputs[2], sx_.outputs[1]), 2100), .4), .6))
bl_ = s.end(s.princ(Base_Color=s.mixc(rib, (.050, .046, .042), (.150, .140, .125)), Roughness=.74, Specular_IOR_Level=.35, Normal=s.bump(rib, .0007, .9)).outputs[0])
for o in D.objects:
    if o.type == 'MESH' and o.name.startswith('INT_'):
        for i_, m_ in enumerate(o.data.materials):
            if m_ and m_.name in ('LI_headliner', 'LI_beltc'): o.data.materials[i_] = hd if m_.name == 'LI_headliner' else bl_
look.wear(.5, skip=('LOOK', 'LI_', 'L_', '针脚', '碎屑', '绒顶', '安全带', '藏青', 'LI_leather', '镜面', 'LI_domelens', 'LI_clear', 'CD_', 'L_风挡', '座皮', '白糖', '锡纸', '糖纸', '座下', 'LI_mirror', 'CD_', '地面', '雪'))
look.haze(.008, box=((-.80, -1.25, .36), (.80, .82, 1.45)))
D.objects['LOOK_HAZE'].matrix_world = W
he_, ri_ = '他', 'Richie'
def sub(who, zh, en, a, b): T.speak(who, zh, en=en, start=fr(a), dur=(b-a)*30).leave(int(fr(b)))
sub(he_, 'Mel 给我打电话的时候说，', 'When he telephoned me, he said:', .2, 2.5)
sub(he_, '我的棺材里不能有别人。', 'nobody else in the box.', 2.5, 4.75)
sub(ri_, '他早就料到了。这个老混蛋。', 'He knew. That old son of a bitch.', 4.85, 7.25)
sub(ri_, '因为他自己以前就这么干过。', 'Because he used to do it.', 7.3, 9.9)
T.finish(cam)
