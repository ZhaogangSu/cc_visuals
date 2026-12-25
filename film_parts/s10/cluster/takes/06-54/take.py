"""render script"""
import sys, os, bpy, math, random, bmesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '_06b')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import util as U, text3d as T3D, yard_dress as Y, look
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
frames, _ = U.setup(HERE)
nrs = np.random.RandomState(614); S = bpy.context.scene; KEY = (-9.6, 13.6, 3.3)

def sub_(who, zh, en_, t0, t1):
    for ch in zh+en_:
        for fn_ in ('NotoSansSC-Bold.otf', 'NotoSansSC-Regular.otf', 'NotoSerifSC-Bold.otf', 'NotoSerifSC-Regular.otf'): T3D._W.setdefault((ch, fn_), 1. if ord(ch) > 0x2E80 else .55)
    T3D.speak(who, zh, en=en_, start=int(U.fr(t0)), dur=int((t1-t0)*30)).leave(int(U.fr(t1)))
sub_('Kessler', '叫 Wilson，家住布朗克斯。是个好孩子。', 'Wilson. From the Bronx. Good kid.', 1.0, 4.4)
sub_('他', '他说过要去哪儿吗？', 'Did he say where he would go?', 4.9, 6.9)
sub_('Kessler', '他说他要回去问他外婆。', 'He said he was gonna ask his grandmother.', 7.3, 9.9)
sub_('他', '今天晚上还有别的人来问过这辆灵车吗？', 'Has anyone else come here tonight, asking about the car?', 10.5, 14.1)
sub_('Kessler', 'Anthony 手下的 Dom 和 Joey，', "Two of Anthony's guys, Dom Fusco and the little one, Joey.", 14.5, 17.0)
sub_('Kessler', '比你们早到10分钟。', 'Ten minutes before you.', 17.2, 19.2)
sub_('Kessler', '他们连 Mel 的遗体怎么样了，都没有问一句。', "They didn't even ask how Mel was.", 19.6, 23.2)

X0, X1, Y0, Y1 = -6.0, 8.4, -3.0, 17.6
Y.dress('near', snow_patch=(X0+.35, Y0+.35, X1-.35, Y1-.35), flake_count=5200, air_strength=.35, cell=.04, passing_car=(5.2, 60.))
U.hide('码头', '灯_远景', '待装集装箱', 'LINCOLN_INT', '站位')
for o in bpy.data.objects:
    if o.type == 'MESH' and any(c.name == '散件' for c in o.users_collection):
        b = [o.matrix_world @ Vector(c) for c in o.bound_box]; cx = sum(v.x for v in b)/8; cy = sum(v.y for v in b)/8
        if -3 < cx < 3.4 and -2 < cy < 17: o.hide_render = True

RC = Vector((0., 11.2)); RL, RW = 6.4, 2.1; RA = math.radians(2.2)
def axis(a, b, lo, hi, fine, coarse):
    f = lambda p, q, d: np.linspace(p, q, int(round((q-p)/d))+1); return np.concatenate([f(a, lo, coarse)[:-1], f(lo, hi, fine), f(hi, b, coarse)[1:]])
gx = axis(X0, X1, .2, 2.2, .004, .016); gy = axis(Y0, Y1, 6.9, 10.7, .004, .016); NX, NY = len(gx), len(gy)
ix = lambda x: int(np.clip(np.searchsorted(gx, x), 0, NX-1)); iy = lambda y: int(np.clip(np.searchsorted(gy, y), 0, NY-1))
Z = lambda v=0.: np.full((NY, NX), v, np.float32)
sst = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def vnoise(cell, seed, octv=1):
    """render script"""
    out = Z(); amp = 1.; tot = 0
    for k in range(octv):
        c = cell/2**k; r = np.random.RandomState(seed+k*7); g = r.rand(int((Y1-Y0)/c)+4, int((X1-X0)/c)+4).astype(np.float32)
        u = (gx-X0)/c; v = (gy-Y0)/c; iu = u.astype(int); iv = v.astype(int); fu = u-iu; fv = v-iv; fu = fu*fu*(3-2*fu); fv = (fv*fv*(3-2*fv))[:, None]
        a = g[iv][:, iu]*(1-fu)+g[iv][:, iu+1]*fu; b = g[iv+1][:, iu]*(1-fu)+g[iv+1][:, iu+1]*fu
        out += amp*(a*(1-fv)+b*fv); tot += amp; amp *= .5
    return out/tot

S.frame_set(1); dg = bpy.context.evaluated_depsgraph_get()
bvs = [BVHTree.FromObject(bpy.data.objects[n], dg) for n in ('院子地', '大道近')]; cs = .15
cu, cv = int((X1-X0)/cs)+3, int((Y1-Y0)/cs)+3; gz = np.zeros((cv, cu), np.float32)
for j in range(cv):
    for i in range(cu):
        h = [q[0].z for q in (b.ray_cast(Vector((X0+i*cs, Y0+j*cs, 2)), Vector((0, 0, -1))) for b in bvs) if q[0]]; gz[j, i] = max(h) if h else 0
def bilinear(g, c):
    u = (gx-X0)/c; v = (gy-Y0)/c; iu = u.astype(int); iv = v.astype(int); fu = u-iu; fv = (v-iv)[:, None]
    return (g[iv][:, iu]*(1-fu)+g[iv][:, iu+1]*fu)*(1-fv)+(g[iv+1][:, iu]*(1-fu)+g[iv+1][:, iu+1]*fu)*fv
for _ in range(2): gz = (np.pad(gz, 1, mode='edge')[:-2, 1:-1]+np.pad(gz, 1, mode='edge')[2:, 1:-1]+np.pad(gz, 1, mode='edge')[1:-1, :-2]+np.pad(gz, 1, mode='edge')[1:-1, 2:]+2*gz)/6
GZ = bilinear(gz, cs).astype(np.float32)
for n in ('院子地', '大道近', '碎石', '脏雪块', '脏雪块街'):
    o = bpy.data.objects.get(n)
    if not o: continue
    m = o.data; k = len(m.vertices); c = np.empty(k*3, np.float32); m.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    d = np.minimum.reduce([c[:, 0]-X0, X1-c[:, 0], c[:, 1]-Y0, Y1-c[:, 1]]); c[:, 2] -= sst(d, .75, 1.3)*.13; m.vertices.foreach_set('co', c.ravel()); m.update()

OLD, RIMO, HEAVY = Z(), Z(), Z()
def foot(x, y, ang, L, left, depth, bars):
    """render script"""
    r = L*.85; i0, i1, j0, j1 = ix(x-r), ix(x+r), iy(y-r), iy(y+r)
    if i1-i0 < 3 or j1-j0 < 3: return
    A, B = np.meshgrid(gx[i0:i1]-x, gy[j0:j1]-y); u = (A*math.cos(ang)+B*math.sin(ang))/L; v = (-A*math.sin(ang)+B*math.cos(ang))/L*(1 if left else -1); j = nrs.uniform(-1, 1, 4)
    v = v+.03*u*u*(1+j[0]); el = lambda cu, cv, ru, rv: 1-np.sqrt(((u-cu)/ru)**2+((v-cv)/rv)**2)
    sole = np.maximum(np.maximum(el(.20, .0, .30, .175), el(.37, -.02, .13, .115)), np.maximum(el(-.02, .01, .20, .115), el(-.36, .0, .145, .125)))+.05*j[1]*np.sin(u*9+j[2]*3)*np.cos(v*11)
    m = sst(sole, -.02, .12)*np.where((u > -.215) & (u < -.17), .45, 1)*(1-bars*(np.sin((u*L+.4*np.abs(v)*L)/.021*2*math.pi) > .25)*(np.abs(v) < .14))*(.82+.35*sst(u, .1, .5))*depth*(.85+.15*j[3])
    drag = np.exp(-((v-.02)/.07)**2)*sst(u, -.75, -.5)*(1-sst(u, -.5, -.42))*.35*depth; m = np.maximum(m, drag); wall = np.exp(-((sole+.16)/.13)**2)*(1+.6*sst(u, .2, .5))*depth*(1-sst(sole, -.02, .1))
    OLD[j0:j1, i0:i1] = np.maximum(OLD[j0:j1, i0:i1], m); RIMO[j0:j1, i0:i1] = np.maximum(RIMO[j0:j1, i0:i1]*(1-m), wall)
def path_steps(pts, stride, width, seed):
    """render script"""
    P = [(i, Vector((*p, 0))) for i, p in enumerate(pts)]; q = []; n = (len(P)-1)*60
    for i in range(n+1): q.append(U._spline(P, i/60))
    r = random.Random(seed); out = []; acc = 0; nxt = stride*.3; left = True
    for a, b in zip(q, q[1:]):
        acc += (b-a).length
        if acc >= nxt:
            an = math.atan2(b.y-a.y, b.x-a.x); s = 1 if left else -1; w = width*(1+r.uniform(-.3, .3))
            out.append((b.x-math.sin(an)*s*w, b.y+math.cos(an)*s*w, an+s*r.uniform(.08, .22), left)); left = not left; nxt = acc+stride*r.uniform(.86, 1.12)
    return out

BIG = [(-1.25, -3.4), (-1.3, 1.), (-1.05, 4.3), (.3, 6.35), (1.36, 7.9), (1.42, 11.), (1.36, 13.9), (.45, 15.25), (-.75, 15.05), (-1.44, 13.6), (-1.50, 11.2), (-1.47, 8.6), (-1.6, 6.), (-1.62, 3.), (-1.6, -3.4)]
SML = [(-1.5, -3.4), (-1.55, 1.4), (-1.3, 4.9), (.2, 7.0), (1.70, 8.4), (1.72, 12.), (1.68, 14.4), (.7, 15.8), (-1., 15.6), (-1.80, 14.2), (-1.78, 11.9), (-1.82, 9.4), (-1.95, 6.5), (-1.92, 3.), (-1.85, -3.4)]
for x, y, a, l in path_steps(BIG, .80, .115, 1): foot(x, y, a, .335, l, 1.05, .30)
for x, y, a, l in path_steps(SML, .50, .075, 2): foot(x, y, a, .265, l, .95, .20)

XX, YY = np.meshgrid(gx, gy); ru = (YY-RC.y)*math.cos(RA)-(XX-RC.x)*math.sin(RA); rv = (XX-RC.x)*math.cos(RA)+(YY-RC.y)*math.sin(RA)
wob = (vnoise(1.3, 10, 2)-.5)*.17+(vnoise(.33, 11, 2)-.5)*.10+(vnoise(.07, 12, 2)-.5)*.045
q1 = np.abs(ru)-RL/2+.24; q2 = np.abs(rv)-RW/2+.24; sd = np.sqrt(np.maximum(q1, 0)**2+np.maximum(q2, 0)**2)+np.minimum(np.maximum(q1, q2), 0)-.24

ex = np.sqrt(((XX+.62)/.20)**2+((YY-7.78)/.42)**2)-1; EXH = np.clip(.5-(ex*.25+wob*1.6)/.07, 0, 1).astype(np.float32); sd = np.minimum(sd, 9)
sd = (sd+wob).astype(np.float32); RECT = np.clip(.5-sd/.09, 0, 1); LIP = np.exp(-np.clip(sd, 0, 9)/.07)*sst(sd, -.03, 0)
EXW = np.exp(-np.clip(ex*.25+wob*1.6, 0, 9)/.06); RUT, RIDGE, UU, VV, NEAR = Z(), Z(), Z(), Z(), Z()
def track(py, px, half, press, y_from, y_to, gauge=.80, seed=0):
    """render script"""
    c = np.interp(gy, py, px); yy = np.linspace(Y0-3, Y1+3, 1400); cc = np.interp(yy, py, px); k = np.ones(81)/81
    for _ in range(3): cc = np.convolve(np.pad(cc, 40, mode='edge'), k, 'valid')
    c = np.interp(gy, yy, cc)
    g = np.gradient(c, gy); L = np.cumsum(np.sqrt(1+g*g)*np.gradient(gy)); jag = vnoise(.38, 70+seed, 2)
    for sg in (-1, 1):
        ac = (XX-(c[:, None]+sg*gauge*np.sqrt(1+g*g)[:, None]))/np.sqrt(1+g*g)[:, None]; on = sst(YY, y_from-.06, y_from+.06)*(1-sst(YY, y_to-.06, y_to+.06))
        w = press*(1-sst(np.abs(ac), half*.84, half*1.14))*on; e = press*np.exp(-((np.abs(ac)-half-.055)/.042)**2)*np.clip(jag*2.4-.45, .1, 1.5)*on
        RIDGE[:] = np.maximum(RIDGE*(1-w), e*(1-w)); RUT[:] = np.maximum(RUT, w); NEAR[:] = np.maximum(NEAR, press*np.exp(-np.clip(np.abs(ac)-half, 0, 9)/.13)*on); b = w > .01; UU[b] = (ac/half)[b]; VV[b] = np.broadcast_to(L[:, None], ac.shape)[b]
hy = [-3.4, -2.6, 0., 3., 6., 8., 9.]; hx = [1.62, 1.22, .84, .60, .20, .10, .06]
track(hy, [v+.05 for v in hx], .118, .72, -4, 12.9, seed=1)
track(hy, hx, .118, 1., -4, 12.95, seed=2)
track([-3.4, -3., -1.6, -.4, 2.6], [-1.35, -1.05, -.42, -.05, 0.], .115, 1., -4, 2.45, .79, seed=3)
def sweep(pts, half, press, gauge=.80, seed=0):
    """render script"""
    P = [(i, Vector((*p, 0))) for i, p in enumerate(pts)]; n = (len(P)-1)*40; q = [U._spline(P, i/40) for i in range(n+1)]; jag = vnoise(.38, 70+seed, 2)
    for sg in (-1, 1):
        L = 0.; e_ = []
        for a, b in zip(q, q[1:]): d = (b-a).normalized(); e_.append((a+Vector((-d.y, d.x, 0))*sg*gauge, d))
        best = Z(9.); along = Z(); end = Z()
        for k, (c, d) in enumerate(e_):
            i0, i1, j0, j1 = ix(c.x-.55), ix(c.x+.55), iy(c.y-.55), iy(c.y+.55); L += (c-e_[k-1][0]).length if k else 0
            if i1-i0 < 2 or j1-j0 < 2: continue
            A, B = np.meshgrid(gx[i0:i1]-c.x, gy[j0:j1]-c.y); s = A*d.x+B*d.y; o = -A*d.y+B*d.x; ok = (np.abs(s) < .10) & (np.abs(o) < np.abs(best[j0:j1, i0:i1]))
            best[j0:j1, i0:i1][ok] = o[ok]; along[j0:j1, i0:i1][ok] = (L+s)[ok]; end[j0:j1, i0:i1][ok] = min(1, k/8, (len(e_)-1-k)/8)
        w = press*(1-sst(np.abs(best), half*.84, half*1.14))*end; e = press*np.exp(-((np.abs(best)-half-.055)/.042)**2)*np.clip(jag*2.4-.45, .1, 1.5)*end
        RIDGE[:] = np.maximum(RIDGE*(1-w), e*(1-np.minimum(RUT, 1))*(1-RECT)); b = (w > .01) & (w > RUT); UU[b] = (best/half)[b]; VV[b] = along[b]; RUT[:] = np.maximum(RUT, w*(1-RECT)); NEAR[:] = np.maximum(NEAR, .7*press*np.exp(-np.clip(np.abs(best)-half, 0, 9)/.13)*end)
sweep([(.45, 3.9), (.10, 5.3), (-.75, 6.9), (-2.1, 8.5), (-3.5, 9.7), (-4.7, 10.4)], .118, .80, seed=4)
RUT *= 1-.6*OLD
DIRT = np.clip(NEAR*(.35+1.3*vnoise(.5, 91, 3))+.35*sst(vnoise(1.7, 95, 3), .55, .8), 0, 1)

edge = np.minimum.reduce([XX-X0, X1-XX, YY-Y0, Y1-YY])+(vnoise(1.1, 31, 3)-.5)*1.5; FADE = sst(edge, .15, .95)
low = (vnoise(1.4, 41, 3)-.5)*.034+(vnoise(.22, 42, 3)-.5)*.016
CAR = np.exp(-np.maximum(np.abs(XX)-.80, 0)**2/.05)*sst(YY, -1.7, -1.3)*(1-sst(YY, 3.2, 3.5))
THK = FADE*(1-.75*CAR); base = GZ-.045+.05*FADE-.012*CAR
vx = np.empty((NY, NX, 3), np.float32); vx[..., 0] = gx; vx[..., 1] = gy[:, None]; vx[..., 2] = base
idx = np.arange(NX*NY, dtype=np.int32).reshape(NY, NX); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
sm = bpy.data.meshes.new('新雪'); sm.vertices.add(NX*NY); sm.vertices.foreach_set('co', vx.ravel()); sm.loops.add(q.size); sm.loops.foreach_set('vertex_index', q.ravel())
sm.polygons.add(len(q)); sm.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); sm.update(calc_edges=True); sm.shade_smooth()
snow = bpy.data.objects.new('新雪', sm); S.collection.objects.link(snow)
def attr(n, *ch):
    a = sm.attributes.new(n, 'FLOAT_COLOR', 'POINT'); d = np.stack([np.broadcast_to(c, (NY, NX)).astype(np.float32) for c in ch]+[Z(1)]*(4-len(ch)), -1); a.data.foreach_set('color', d.ravel())
attr('A', np.maximum(RECT, 0), sd, LIP); attr('B', OLD, RIMO, RUT); attr('C', RIDGE, low+.05, THK); attr('E', UU, VV, DIRT); attr('F', EXH, EXW)

mt = bpy.data.materials.new('新雪'); mt.use_nodes = True; mt.displacement_method = 'BOTH'; nt = mt.node_tree; N = nt.nodes; LK = nt.links; N.clear()
def lnk(v, s):
    if isinstance(v, (int, float)): s.default_value = v
    elif isinstance(v, tuple): s.default_value = v
    else: LK.new(v, s)
def M(op, a, b=0., c=None, clamp=False):
    n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; lnk(a, n.inputs[0]); lnk(b, n.inputs[1])
    if c is not None: lnk(c, n.inputs[2])
    return n.outputs[0]
add = lambda a, b: M('ADD', a, b); sub = lambda a, b: M('SUBTRACT', a, b); mul = lambda a, b: M('MULTIPLY', a, b); mx = lambda a, b: M('MAXIMUM', a, b); inv = lambda a: sub(1., a)
def mr(v, a, b, c=0., d=1., smooth=True):
    n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'; n.clamp = True
    for s, q in zip(n.inputs[:5], (v, a, b, c, d)): lnk(q, s)
    return n.outputs[0]
def at(n):
    a = N.new('ShaderNodeAttribute'); a.attribute_name = n; s = N.new('ShaderNodeSeparateColor'); LK.new(a.outputs['Color'], s.inputs[0]); return s.outputs
geo = N.new('ShaderNodeNewGeometry'); POS = N.new('ShaderNodeTexCoord').outputs['Object']; sx_ = N.new('ShaderNodeSeparateXYZ'); LK.new(POS, sx_.inputs[0]); PX, PY = sx_.outputs[0], sx_.outputs[1]
def nz(scale, det=2., rough=.5):
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; LK.new(POS, n.inputs['Vector']); return n.outputs[0]
tv = N.new('ShaderNodeValue'); tv.name = 'TIME'; T = tv.outputs[0]
for f, v in ((1, 0.), (frames+1, frames/30)): T.default_value = v; T.keyframe_insert('default_value', frame=f)
for la in nt.animation_data.action.layers:
    for st in la.strips:
        for cb in st.channelbags:
            for c in cb.fcurves:
                c.extrapolation = 'LINEAR'
                for k in c.keyframe_points: k.interpolation = 'LINEAR'
A_, B_, C_, E_, F_ = at('A'), at('B'), at('C'), at('E'), at('F'); SD = A_[1]; AS = os.path.join(HERE, '..', '..', 'assets', '06-54')
def tex(name, tile, rot=0., color=False):
    im = bpy.data.images.load(os.path.join(AS, name), check_existing=True); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/tile, 1/tile, 1); mp.inputs['Rotation'].default_value = (0, 0, rot); LK.new(POS, mp.inputs[0]); n = N.new('ShaderNodeTexImage'); n.image = im; LK.new(mp.outputs[0], n.inputs[0]); return n.outputs[0]
def mixc(f, a, b):
    n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; lnk(f, n.inputs[0]); lnk(a, n.inputs[6]); lnk(b, n.inputs[7]); return n.outputs[2]
def tint(c, v): return mixc(1., c, c) if v is None else mul_c(c, v)
def mul_c(c, v):
    n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1.; lnk(c, n.inputs[6]); lnk(v, n.inputs[7]); return n.outputs[2]
crust = tex('snow_02_disp_2k.jpg', 1.9, .4); clods = tex('snow_03_disp_2k.jpg', 1.15, 1.1); aggr = tex('asphalt_02_disp_2k.jpg', 1.6); aspc = tex('asphalt_02_diff_2k.jpg', 1.6, 0., True)
flake = mr(nz(150, 3, .65), .34, .66, smooth=False); patch = mr(nz(5, 5, .6), .32, .68, smooth=False); speck = add(add(mul(flake, .52), mul(patch, .26)), mul(aggr, .22))
mid = nz(16, 5, .62); grain = nz(60, 4, .7); fine = nz(420, 2, .6); shard = N.new('ShaderNodeTexVoronoi'); shard.inputs['Scale'].default_value = 85; LK.new(POS, shard.inputs['Vector']); ice = shard.outputs['Distance']
rag = add(mul(sub(mid, .5), .85), mul(sub(grain, .5), .42))
hole = lambda f: mr(sub(speck, f), -.02, .05)
rp = N.new('ShaderNodeTexWave'); rp.bands_direction = 'X'; rp.wave_profile = 'SAW'; mp_ = N.new('ShaderNodeMapping'); mp_.inputs['Rotation'].default_value = (0, 0, math.radians(38)); LK.new(POS, mp_.inputs[0]); LK.new(mp_.outputs[0], rp.inputs['Vector'])
for k_, v_ in (('Scale', 3.1), ('Distortion', 5.5), ('Detail', 3.), ('Detail Scale', 1.1), ('Detail Roughness', .55)): rp.inputs[k_].default_value = v_
ripple = mul(rp.outputs['Factor'] if 'Factor' in rp.outputs else rp.outputs['Fac'], mr(nz(1.1, 3), .42, .62))
pl = N.new('ShaderNodeTexVoronoi'); pl.inputs['Scale'].default_value = 27; pl.inputs['Randomness'].default_value = 1.; LK.new(POS, pl.inputs['Vector']); ps = N.new('ShaderNodeSeparateColor'); LK.new(pl.outputs['Color'], ps.inputs[0])
pe = N.new('ShaderNodeTexVoronoi'); pe.feature = 'DISTANCE_TO_EDGE'; pe.inputs['Scale'].default_value = 27; LK.new(POS, pe.inputs['Vector']); plate = mul(add(mul(ps.outputs[0], .8), .2), mr(pe.outputs['Distance'], .02, .10))
crys = nz(900, 2, .7); broke = mx(mx(mul(B_[1], .9), mul(A_[2], .75)), mul(C_[0], .8))
fR = mr(T, 0., 24., .02, .25, False); fO = mr(T, 0., 24., .10, .38, False); fT = mr(T, 0., 24., .10, .38, False)
eR = mr(add(A_[0], mul(rag, 1.1)), .38, .60); eO = mr(add(B_[0], mul(rag, .13)), .12, .50); eT = mr(add(B_[2], mul(rag, .75)), .36, .68); eX = mr(add(F_[0], mul(rag, 1.1)), .4, .62)
inR0 = mr(A_[0], .3, .7); TH = mul(.053, C_[2]); rel = add(mul(sub(crust, .5), .030), mul(mul(sub(clods, .45), .030), add(.25, mul(E_[2], .9)))); body = mx(add(add(TH, mul(sub(C_[1], .05), C_[2])), mul(rel, C_[2])), mul(C_[2], .004))
dR = mul(eR, inv(mul(fR, .3))); dO = mul(eO, inv(fO)); dT = mul(eT, inv(mul(fT, .45))); dX = mul(eX, .97)
deep = mx(mx(dR, dO), mx(dT, dX)); bare = mx(mx(mul(eR, hole(add(fR, mr(add(SD, mul(rag, .10)), mul(add(.10, patch), -.62), .0, 0., .36)))), mul(mul(eO, mr(B_[0], .30, .62)), mul(hole(add(fO, .10)), .95))), mx(mul(eT, hole(fT)), mul(eX, hole(mr(T, 0., 24., .10, .4, False)))))
au = M('ABSOLUTE', E_[0]); lug = mr(M('PINGPONG', add(E_[1], mul(au, .055)), .019), .0045, .0085); rib = mr(M('PINGPONG', add(au, .16), .33), .035, .075)
tread = mul(mul(mul(lug, rib), mr(au, .98, .86)), mul(B_[2], mr(add(patch, mul(sub(mid, .5), .6)), .22, .45)))
lip = add(mul(A_[2], .5), add(mul(F_[1], .4), mul(C_[0], .9)))
h = mul(body, inv(deep)); h = add(h, mul(mul(A_[2], inv(deep)), mul(add(mid, .2), .012))); h = add(h, mul(mul(mul(B_[1], inv(fO)), inv(deep)), mul(add(mid, .15), .020))); h = add(h, mul(mul(C_[0], C_[2]), mul(add(mul(clods, .6), mul(mid, .7)), .026)))
cov = inv(mul(bare, .92)); h = add(h, mul(mul(sub(grain, .5), .009), cov)); h = add(h, mul(mul(mul(inv(ice), .0035), lip), cov)); h = add(h, mul(mul(sub(fine, .5), .0014), cov))
h = add(h, mul(mul(tread, inv(inR0)), .010)); h = add(h, mul(mul(sub(aggr, .5), .012), mr(deep, .6, 1.)))
h = add(h, mul(mul(ripple, .0065), mul(cov, mul(C_[2], inv(mx(broke, E_[2])))))); h = add(h, mul(mul(mul(plate, broke), .013), mul(cov, inv(mul(deep, .7))))); h = add(h, mul(mul(sub(crys, .5), .0011), cov))
ds = N.new('ShaderNodeDisplacement'); ds.inputs['Midlevel'].default_value = 0; ds.inputs['Scale'].default_value = 1; lnk(h, ds.inputs['Height'])

inR = mr(A_[0], .3, .7); margin = mul(inR, mr(add(SD, mul(rag, .16)), -.24, -.06)); roll = mul(mul(inR, mr(B_[2], .3, .7)), mul(mr(add(patch, mul(sub(mid, .5), .8)), .25, .6), add(.35, mul(.65, mul(lug, rib))))); wet = mx(mx(margin, mul(inv(inR), .95)), mul(roll, .85))
dry = mixc(mr(add(mul(patch, .6), mul(mid, .4)), .40, .62), mul_c(aspc, (.21, .205, .20, 1)), mul_c(aspc, (.40, .395, .385, 1))); wetc = mul_c(aspc, (.075, .072, .072, 1)); mud = mixc(mid, (.008, .0065, .005, 1), (.038, .027, .018, 1))
dry = mixc(mul(mr(nz(1.3, 5, .7), .42, .7), .55), dry, (.012, .012, .012, 1)); gr = mixc(wet, dry, wetc); gr = mixc(mul(mul(inv(inR), .8), mr(clods, .25, .6)), gr, mud)
oil = 0.
for ox, oy, o_r in ((.70, 8.24, .058), (.60, 8.33, .017), (.80, 8.15, .012), (.53, 8.19, .013), (.12, 13.0, .19), (.36, 12.72, .045), (-.14, 12.62, .03), (-.10, 9.75, .085), (.06, 9.62, .025)):
    oil = mx(oil, mr(add(M('SQRT', add(M('POWER', sub(PX, ox), 2.), M('POWER', sub(PY, oy), 2.))), mul(sub(mid, .5), o_r*.8)), o_r*.86, o_r*1.12, 1., 0.))
oil = mul(oil, inR); gr = mixc(mul(oil, .9), gr, (.004, .0035, .003, 1))
pool = mul(mx(margin, mul(inv(inR), mr(B_[2], .45, .85))), mr(add(add(mul(patch, .55), mul(mid, .45)), mul(sub(.5, aggr), .8)), .50, .60))

thin = mr(body, .006, .040, 1., 0.); soak = mx(mul(lip, mr(mid, .35, .6)), mul(mr(deep, .15, .7), .85))
sn = mixc(mr(add(mul(crust, .5), mul(patch, .5)), .25, .75), (.58, .61, .66, 1), (.82, .84, .87, 1)); sn = mixc(mul(mr(add(mul(grain, .6), mul(patch, .4)), .56, .74), .45), sn, (.30, .30, .30, 1)); sn = mixc(mul(thin, .7), sn, (.17, .18, .195, 1)); sn = mixc(mul(soak, .72), sn, (.135, .145, .16, 1)); sn = mixc(mul(mx(eO, mul(B_[1], .45)), mul(inv(fO), .95)), sn, (.050, .055, .063, 1))
spat = mr(add(mul(E_[2], .75), mul(sub(add(mul(fine, .3), mul(grain, .7)), .5), 2.4)), .72, .95); sn = mixc(mul(spat, .85), sn, (.060, .048, .037, 1))
pb = N.new('ShaderNodeBsdfPrincipled'); I = pb.inputs; lnk(mixc(bare, sn, gr), I['Base Color'])
rg = add(mul(inv(wet), .92), mul(wet, mr(mid, .35, .65, .20, .50))); rg = add(mul(rg, inv(pool)), mul(pool, .04)); rs = sub(.80, mul(mx(soak, mul(lip, .8)), mr(ice, .10, .45, .58, .25))); rs = sub(rs, mul(mr(crust, .55, .8), .18)); lnk(add(mul(inv(bare), rs), mul(bare, mul(rg, inv(mul(oil, .90))))), I['Roughness'])
lnk(mul(inv(bare), add(.25, mul(mx(lip, thin), .5))), I['Subsurface Weight']); I['Subsurface Radius'].default_value = (.6, .85, 1.); I['Subsurface Scale'].default_value = .014

vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260; LK.new(POS, vo.inputs['Vector'])
def V(op, a, b=None):
    n = N.new('ShaderNodeVectorMath'); n.operation = op; lnk(a, n.inputs[0])
    if b is not None: lnk(b, n.inputs[1])
    return n
rn = V('NORMALIZE', V('ADD', V('SUBTRACT', vo.outputs['Color'], (.5, .5, .5)).outputs[0], (0, 0, .55)).outputs[0]).outputs[0]
gl = 0.
for lp in (KEY, (-.6, 3.6, .72), (.6, 3.6, .72)):
    hv = V('NORMALIZE', V('ADD', V('NORMALIZE', V('SUBTRACT', lp, geo.outputs['Position']).outputs[0]).outputs[0], geo.outputs['Incoming']).outputs[0]).outputs[0]
    gl = add(mr(V('DOT_PRODUCT', rn, hv).outputs['Value'], .982, .9975), gl)
gl = mul(mul(gl, mr(vo.outputs['Distance'], .10, .30, 1., 0.)), inv(bare))
I['Emission Color'].default_value = (.82, .93, 1, 1); lnk(mul(gl, 2.2), I['Emission Strength'])
lnk(add(.12, mul(mx(mx(inv(bare), wet), oil), .38)), I['Specular IOR Level'])
om = N.new('ShaderNodeOutputMaterial'); LK.new(pb.outputs[0], om.inputs[0]); LK.new(ds.outputs[0], om.inputs[2]); sm.materials.append(mt)

def ico(k):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=k, radius=1); v = np.array([q.co[:] for q in b.verts], np.float32); f = np.array([[q.index for q in t.verts] for t in b.faces], np.int32); b.free(); return v, f
ICO = {k: ico(k) for k in (1, 2, 3)}
def crumbs(name, pts, mat, k=1, cuts=5, flat=.75):
    """render script"""
    n = len(pts); IV, IF = ICO[k]; nv = len(IV); v = np.repeat(IV[None], n, 0).copy()
    for _ in range(cuts):
        d = nrs.normal(0, 1, (n, 3)).astype(np.float32); d /= np.linalg.norm(d, axis=1)[:, None]; over = np.maximum(np.einsum('nkc,nc->nk', v, d)-nrs.uniform(.12, .72, (n, 1)).astype(np.float32), 0); v -= over[..., None]*d[:, None]
    if k > 1:
        for fq, am in ((5., .07), (11., .035)):
            w_ = nrs.normal(0, fq, (3, 3)); ph = nrs.uniform(0, 6.28, (n, 1, 3)); v *= (1+am*np.sin(v @ w_+ph).sum(-1))[..., None].astype(np.float32)
    a = nrs.uniform(0, 6.283, n); ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]; st = nrs.uniform(.65, 1.35, (n, 1)); X_, Y_, Z_ = v[..., 0]*st, v[..., 1], v[..., 2]*flat
    v = np.stack([X_*ca-Y_*sa, X_*sa+Y_*ca, Z_], -1)*pts[:, 3][:, None, None]+pts[:, None, :3]
    f = (IF[None]+(np.arange(n)*nv)[:, None, None]).reshape(-1, 3).astype(np.int32); m = bpy.data.meshes.new(name); m.vertices.add(n*nv); m.vertices.foreach_set('co', v.astype(np.float32).ravel())
    m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); m.update(calc_edges=True)
    m.shade_smooth() if k == 1 else m.set_sharp_from_angle(angle=.6); m.materials.append(mat)
    o = bpy.data.objects.new(name, m); S.collection.objects.link(o)
def slush(name, clean, dirt, share, rough):
    """render script"""
    m = U.mat(name, clean, rough); nt_ = m.node_tree; n_ = nt_.nodes; l_ = nt_.links.new; b = n_['Principled BSDF']; g = n_.new('ShaderNodeNewGeometry'); a = n_.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 90; a.inputs['Detail'].default_value = 5; l_(g.outputs['Position'], a.inputs['Vector'])
    k = n_.new('ShaderNodeMapRange'); k.inputs[1].default_value = share-.12; k.inputs[2].default_value = share+.12; l_(a.outputs[0], k.inputs[0]); x = n_.new('ShaderNodeMix'); x.data_type = 'RGBA'; l_(k.outputs[0], x.inputs[0]); x.inputs[6].default_value = (*dirt, 1); x.inputs[7].default_value = (*clean, 1); l_(x.outputs[2], b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value = .35; b.inputs['Subsurface Radius'].default_value = (.7, .9, 1.); b.inputs['Subsurface Scale'].default_value = .006
    u = n_.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .0015; u.inputs['Strength'].default_value = .8; l_(a.outputs[0], u.inputs['Height']); l_(u.outputs[0], b.inputs['Normal']); return m
SURF = GZ+.005+(.059+low)*THK; w = np.exp(-(np.clip(np.abs(sd), 0, 1)/.045)**2)+np.exp(-np.clip(-sd, 0, 9)/.22)*(sd < 0)*.05+RIMO*.12*FADE+RIDGE*.35*FADE+NEAR*.04*FADE
w = w*np.gradient(gx)[None, :]*np.gradient(gy)[:, None]; w = (w/w.sum(dtype=np.float64)).ravel().astype(np.float64); w /= w.sum(); pk = nrs.choice(w.size, 16000, p=w); pj, pi = np.unravel_index(pk, RECT.shape); r = nrs.gamma(2., .0021, len(pk))+.002
low_ = np.clip(np.maximum(RECT, RUT)[pj, pi], 0, 1); pz = SURF[pj, pi]*(1-low_)+(GZ[pj, pi]+.006)*low_
crumbs('雪粒', np.stack([gx[pi]+nrs.uniform(-.006, .006, len(pk)), gy[pj]+nrs.uniform(-.006, .006, len(pk)), pz+r*.35, r], 1), slush('雪粒', (.60, .63, .67), (.30, .30, .30), .42, .6))
k_ = len(pk); w2 = (np.exp(-(np.clip(sd-.01, -1, 1)/.05)**2)+RIDGE*.8*FADE+EXW*.5*(1-EXH))*np.gradient(gx)[None, :]*np.gradient(gy)[:, None]; w2 = w2.ravel().astype(np.float64); w2 /= w2.sum(); pk = nrs.choice(w2.size, 5000, p=w2); pj, pi = np.unravel_index(pk, RECT.shape); r = np.minimum(nrs.gamma(1.4, .0024, len(pk))+.0018, .013)
low_ = np.clip(np.maximum(RECT, RUT)[pj, pi], 0, 1); pz = SURF[pj, pi]*(1-low_)+(GZ[pj, pi]+.006)*low_
crumbs('冰碴', np.stack([gx[pi], gy[pj], pz+r*.2, r], 1), slush('冰碴', (.42, .46, .50), (.12, .11, .10), .46, .22), 2, 8, .6)
zone = np.exp(-(np.clip(np.abs(XX-1.2)-1.1, 0, 9)/.5)**2-(np.clip(np.abs(YY-8.7)-1.9, 0, 9)/.5)**2)*.94+.06
w3 = (RIMO*(1-np.clip(OLD, 0, 1))*.55+np.exp(-(np.clip(sd-.025, -1, 1)/.04)**2)*1.1+RIDGE*.7+NEAR*.03)*FADE*zone*np.gradient(gx)[None, :]*np.gradient(gy)[:, None]; w3 = w3.ravel().astype(np.float64); w3 /= w3.sum(); pk = nrs.choice(w3.size, 4200, p=w3); pj, pi = np.unravel_index(pk, RECT.shape); r = np.minimum(nrs.gamma(1.7, .0042, len(pk))+.0035, .024)
low_ = np.clip(np.maximum(RECT, RUT)[pj, pi], 0, 1); pz = SURF[pj, pi]*(1-low_)+(GZ[pj, pi]+.006)*low_
crumbs('踩碎的雪块', np.stack([gx[pi], gy[pj], pz+r*.12, r], 1), slush('踩碎的雪块', (.70, .73, .78), (.44, .45, .47), .36, .62), 2, 9, .7)
def litter(n, sx, sy, r0, cap):
    out = []
    for uu in (-2.0, 1.75):
        for vv in (-.80, .80):
            a = uu+nrs.normal(0, sx, n)+nrs.uniform(-.1, .1); b = vv+nrs.normal(0, sy, n); r = np.minimum(nrs.gamma(1.1, r0, n)+.0015, cap)
            x = RC.x+b*math.cos(RA)-a*math.sin(RA); y = RC.y+a*math.cos(RA)+b*math.sin(RA); out += [(x[i], y[i], float(GZ[iy(y[i]), ix(x[i])])+.004+r[i]*.2, r[i]) for i in range(n)]
    return np.array(out)
crumbs('轮拱掉的冰', litter(150, .17, .075, .0032, .015), slush('脏冰', (.40, .42, .44), (.05, .04, .032), .50, .30), 2, 10, .6)
crumbs('碎沥青', litter(130, .30, .13, .0026, .011), slush('碎沥青', (.045, .043, .041), (.012, .012, .012), .5, .85), 2, 9, .8)
crumbs('碎砖', litter(16, .30, .14, .0030, .010), slush('碎砖', (.21, .065, .035), (.07, .03, .02), .5, .9), 2, 8, .8)

key = U.light(KEY, 190, (.70, .86, 1.), .45, at=(.6, 9.2, 0), name='主光_棚口工作灯'); key.visible_camera = False
look.lowkey(key=['主光_棚口工作灯'], fill=.02)
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name.startswith('L_LIGHT_近光'): o.data.energy = 40
for x_ in (-.6, .6):
    b_ = U.light((x_, 3.60, .72), 900, (1., .70, .40), .05, 'SPOT', at=(x_*2.6, 11.4, .26), name='主光_林肯近光'); L_ = b_.data; L_.spot_size = math.radians(62); L_.spot_blend = 1.; b_.scale = (1, .30, 1); b_.visible_camera = False
    L_.use_nodes = True; q_ = L_.node_tree; e_ = next(n for n in q_.nodes if n.type == 'EMISSION'); tc_ = q_.nodes.new('ShaderNodeTexCoord'); m_ = q_.nodes.new('ShaderNodeMapping'); m_.inputs['Scale'].default_value = (16, 5, 1); n_ = q_.nodes.new('ShaderNodeTexNoise'); n_.inputs['Scale'].default_value = 1.; n_.inputs['Detail'].default_value = 3
    k_ = q_.nodes.new('ShaderNodeMapRange'); k_.inputs[1].default_value = .3; k_.inputs[2].default_value = .72; k_.inputs[3].default_value = .35; k_.inputs[4].default_value = 1.5
    q_.links.new(tc_.outputs['Normal'], m_.inputs[0]); q_.links.new(m_.outputs[0], n_.inputs['Vector']); q_.links.new(n_.outputs[0], k_.inputs[0]); q_.links.new(k_.outputs[0], e_.inputs['Strength'])
sp_ = U.light((8.7, 13.0, 2.25), 7, (1, .56, .24), .35, at=(5.6, 10.4, 0), name='office_spill')
b0 = sp_.location.copy()
for f in range(1, 301, 3):
    t = (f-1)/30; a = .30*math.exp(-t*.28)*math.sin(t*5.0); sp_.location = b0+Vector((a*.75, -a*.66, 0)); sp_.keyframe_insert('location', frame=f)
U.flicker(sp_, 7, 0., 2.2, 5, .55)

cam = U.camera([
    (0.0, (1.80, 11.30, .34), (.95, 8.45, .06), 56, (1.45, 9.85, .02)),
    (4.5, (1.73, 10.95, .33), (.80, 8.05, .06), 55, (1.36, 9.30, .02)),
    (8.3, (1.62, 10.65, .35), (.60, 7.60, .06), 53, (1.02, 8.50, .02)),
    (11.3, (1.56, 10.42, .42), (.50, 7.40, .05), 51, (1.00, 8.15, .02)),
    (13.4, (1.85, 9.90, 1.35), (.35, 8.25, 0), 50, (.8, 8.3, 0)),
    (16.0, (2.05, 9.35, 5.10), (.10, 9.10, 0), 43, (.1, 9.1, 0)),
    (19.0, (1.65, 8.60, 11.4), (.08, 8.57, 0), 40, (.1, 8.6, 0)),
    (21.8, (1.20, 7.10, 17.4), (.10, 7.08, 0), 40, (.1, 7.1, 0)),
    (24.1, (.95, 6.10, 21.6), (.10, 6.07, 0), 40, (.1, 6.1, 0)),
], frames, shake=.35, fstop=5., seed=14); cam.data.dof.aperture_ratio = 1.33

def snow_on_bumper():
    b = [BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()) for o in bpy.data.collections['LINCOLN'].objects if o.type == 'MESH' and o.name.startswith(('L_BODY', 'L_防擦条', 'L_下格栅', 'L_格栅'))]; ob = [o.matrix_world.copy() for o in bpy.data.collections['LINCOLN'].objects if o.type == 'MESH' and o.name.startswith(('L_BODY', 'L_防擦条', 'L_下格栅', 'L_格栅'))]
    xs = np.arange(-.95, .951, .011); ys = np.arange(3.0, 3.66, .009); H = np.full((len(ys), len(xs)), np.nan)
    for m_, t_ in zip(ob, b):
        inv_ = m_.inverted(); d_ = (inv_.to_3x3() @ Vector((0, 0, -1))).normalized(); nm = m_.to_3x3()
        for j_, y_ in enumerate(ys):
            for i_, x_ in enumerate(xs):
                h_ = t_.ray_cast(inv_ @ Vector((x_, y_, .645)), d_)
                if h_[0] is None: continue
                w_ = m_ @ h_[0]
                if .36 < w_.z < .64 and (nm @ h_[1]).normalized().z > .55 and not (H[j_, i_] > w_.z): H[j_, i_] = w_.z
    V_, F_l, ID = [], [], {}
    for j_ in range(len(ys)):
        for i_ in range(len(xs)):
            if H[j_, i_] == H[j_, i_]:
                ed = min(1, sum(1 for a in (-2, -1, 1, 2) for q_ in ((j_+a, i_), (j_, i_+a)) if 0 <= q_[0] < len(ys) and 0 <= q_[1] < len(xs) and abs(H[q_]-H[j_, i_]) < .02)/8); w_ = noise.noise(Vector((xs[i_]*5, ys[j_]*9, 3)))
                ID[j_, i_] = len(V_); V_.append((xs[i_], ys[j_], H[j_, i_]+max(-.004, (.016+.022*w_+.004*noise.noise(Vector((xs[i_]*60, ys[j_]*60, 0))))*ed**1.5-.003)))
    for (j_, i_), a in ID.items():
        q_ = [ID.get(k) for k in ((j_, i_), (j_, i_+1), (j_+1, i_+1), (j_+1, i_))]
        if None not in q_ and max(V_[k][2] for k in q_)-min(V_[k][2] for k in q_) < .05: F_l.append(q_)
    m_ = bpy.data.meshes.new('雪_保险杠'); m_.from_pydata(V_, [], F_l); m_.shade_smooth(); m_.materials.append(slush('雪_保险杠', (.70, .73, .77), (.36, .34, .32), .36, .6)); S.collection.objects.link(bpy.data.objects.new('雪_保险杠', m_)); return len(F_l)
print('保险杠积雪', snow_on_bumper())
def road_dirt():
    """render script"""
    n = 0
    for m in {q.material for o in bpy.data.collections['LINCOLN'].objects for q in o.material_slots if q.material}:
        if not m.node_tree or not any(k in m.name for k in ('漆', '镀铬', '黑塑料', '底盘', '车牌', '灯罩', '胶', '轮', '胎')): continue
        g = Y.G(m.node_tree); heavy = .55 if '灯罩' in m.name else 1.
        for b in [q for q in g.n if q.type == 'BSDF_PRINCIPLED']:
            P = g.geo().outputs['Position']; z = g.sep(P)[2]; a = g.noise(P, 5., 5., .65); d = g.noise(P, 85., 3., .7); mp = g.n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (30, 3, 22); g.L(P, mp.inputs[0]); st = g.noise(mp.outputs[0], 1., 3.)
            k = g.add(g.ss(z, .85, .28, 0., .85), g.add(g.mul(g.sub(a, .5), 1.1), g.add(g.mul(g.sub(d, .5), 1.0), g.mul(g.sub(st, .5), .5)))); f = g.mul(g.ss(k, .45, 1.05), heavy*.85)
            for nm, v in (('Base Color', (.088, .074, .060)), ('Roughness', .88), ('Metallic', 0.)):
                I_ = b.inputs[nm]; src = I_.links[0].from_socket if I_.is_linked else (tuple(I_.default_value) if nm == 'Base Color' else I_.default_value); g.L(g.mix(f, src, v) if nm == 'Base Color' else g.fmix(f, src, v), I_)
            if '灯罩' not in m.name and '漆' in m.name: b.inputs['Coat Weight'].default_value *= .4
            n += 1
    return n
look.wear(1.0); print('车身泥', road_dirt())
look.haze(.0011, box=((-24, -14, -.4), (24, 40, 9)))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'props_s10')); import night_air as A
A.snow(cam, density=150)
T3D.finish(cam)
