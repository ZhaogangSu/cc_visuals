"""render script"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common18 import *
begin(24)
from doors import *; from roads import *
import time; _t0 = time.time()
def TICK(n): print('TAKE %5.1f s  %s' % (time.time() - _t0, n), flush=True)
EV = []; ev = lambda t, w, p, f: EV.append(dict(t=round(t, 2), what=w, where=[round(x, 2) for x in p], force=f))
T_E, T_D, T_W, T_BLK, T_UP = .55, 5.7, 11.0, 13.8, 14.0
dark(); hide('龙虾箱', '龙虾_爬')
for n in ('金枪鱼台',):
    for o in D.collections[n].objects:
        if not o.parent: o.location.x -= 1.25
bpy.context.view_layer.update(); cover()
from floor18 import *; from dress18 import *
floor(patches=[(-4.3, -.4, -1.2, 3.6)], wet=.42); TICK('floor'); dress('coffin', skip=('WoodenTable', 'container', 'crate', 'wicker', 'broom', 'can_')); dress('nose'); replace_coarse(); TICK('dress')

for T_ in tube_mats(): tube_keys(T_, [(0, 0), (24, 0)])
for o in D.collections['灯箱招牌'].objects:
    if o.name == '西门牌': continue
    for s_ in o.material_slots:
        m = s_.material
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                k_ = 'Strength' if n.type == 'EMISSION' else 'Emission Strength' if n.type == 'BSDF_PRINCIPLED' else None
                if k_: [m.node_tree.links.remove(l_) for l_ in list(n.inputs[k_].links)]; n.inputs[k_].default_value = 0
TICK('set')

vans([(0, 0), (T_E, 0), (T_E + .04, 1.25), (T_E + .2, 1), (5.2, 1), (13.5, .6), (24, .6)], spot_e=42000, glare=20); ev(T_E, 'two vans: headlamps click on', (0, -98, .8), .6); ev(T_E, 'van engines idle, far (until end)', (0, -100, .5), .3)
WAY = V((-1.43, 4.03, 1.36)); GUNS = []; GONE = 6.3
def stack(bearing, dist, kinds, seed, zb, side=-1, slim=1.):
    """render script"""
    q = random.Random(seed); m = V((CAM0[0] + dist * math.sin(rad(bearing)), CAM0[1] + dist * math.cos(rad(bearing)))); d = V((side * math.sin(rad(90 - 3 * seed)), math.cos(rad(90 - 3 * seed)))); pp = V((d.y, -d.x)); c = m - d * (.112 + .255 * slim); yaw = math.atan2(d.y, d.x); L = []; hs = [max(1e-3, crate_size(n)[2]) for n in kinds]; z = zb - .040 - sum(h * .99 for h in hs[:-1]); z0 = z
    for i_, n in enumerate(kinds):
        if i_ == len(kinds) - 1: z = zb + .045
        e = crate(n, (c.x + q.uniform(-.015, .015), c.y + q.uniform(-.015, .015), z), yaw + q.uniform(-.05, .05)); z += hs[i_] * .99; e.scale = (slim, 1, 1); L.append(e)
    if z0 > .01: e = crate('托盘.112', (c.x, c.y, z0 - .14), yaw); e.scale = (.62 * slim, .5, 1); L.append(e)
    for s_ in (-.165, .165): x_ = c + pp * s_; b = crate('wooden_crate_01_lid', (x_.x, x_.y, zb - .038), yaw); b.scale = (.42 * slim, .10, 1.6); L.append(b)
    r, G = black_gun(); m = V((m.x, m.y, zb)); aim_ = m + V((d.x, d.y, .06)) * 4
    def f(t):
        x = t - (T_E + .5) - .28 * seed; k = ease(x / .45) if x > 0 else 0; y = .014 * noise(t, seed * 5, 1.2); p_ = .012 * noise(t, seed * 5 + 1, 1.3); mm = m - V((d.x, d.y, 0)) * .17 * (1 - k); dd = Matrix.Rotation(y, 3, 'Z') @ (aim_ - m); dd.z += p_ * dd.length; l, e_ = aim(r, mm, mm + dd); return dict(loc=l, rot=e_)
    bake(r, f, 0, GONE)
    for o in [c for e in L for c in e.children] + G: show(o, 0, GONE)
    ev(T_E + .6 + .28 * seed, 'pistol slides forward between crates', tuple(m), .35); return m
def crate_size(n): s_ = D.objects[n]; vs = np.array([mw(s_) @ v.co for v in s_.data.vertices]); return vs.max(0) - vs.min(0)
CAM0 = (-2.74, 2.6)
A = stack(165.0, 1.45, ['plastic_crate_02'] * 4, 1, 1.0); B_ = stack(174.8, 2.2, ['plastic_crate_02'] * 4, 2, 1.06, slim=.5); C_ = stack(184.4, 2.8, ['plastic_crate_02'] * 4, 3, .985, side=1, slim=.5)
rim = light('SPOT', (-1.7, -4.5, 3.6), 60, (.85, .93, 1), .12, to=(-2.3, .7, 1.0), spot=34, blend=.7, name='KEY_E'); anim(rim.data, 'energy', [(0, 0), (T_E, 0), (T_E + .1, 70), (5.5, 70), (7, 12)])
TICK('east')

sedan(T_D, 2.3, .6); ev(T_D, 'heavy car door latch, soft click; door swings', (-17, -19.6, .8), .5); ev(0, 'sedan idling outside the south gate (until end)', (-18, -20, .5), .35); ev(T_D + 2.3, 'door reaches its stop', (-16.5, -19.6, .8), .25)
TICK('south')

west([(0, 0), (T_W, 0), (T_W + .04, 1.6), (T_W + .1, 0), (T_W + .3, 0), (T_W + .34, 1.8), (T_W + .42, .2), (T_W + .62, .1), (T_W + .66, 1.1), (T_BLK - .35, 1), (T_BLK - .3, .1), (T_BLK - .22, 1.1), (T_BLK, 1), (T_BLK + .05, 0)], [(0, .5), (9, .9), (10.7, 1.7), (T_BLK, 1.7), (T_BLK + .1, 0)], gust=[(12.0, .26), (21, .2)]); ev(T_BLK, 'breaker drops: all lamps out but the one over the coffin', (0, 40, 5), .8); ev(T_W, 'WEST GATE sign buzzes on', (0, 47.3, 5), .5); ev(12.0, 'plastic strip curtain slaps in the wind', (-1, 47.8, 2), .5)
TICK('west')

gun = silver_gun(); G0 = V(ANTHONY_MUZZLE_HIM); D0 = (V(ANTHONY_AT_HIM) - G0).normalized(); WR_ = G0 - D0 * .191
YK = [(0, 193), (11.4, 193), (11.8, 207), (12.5, 192), (13.0, 206), (17, 206), (22.4, 206), (23.0, 187), (23.5, 201), (24, 194)]
def sg(t):
    y = rad(track(YK, t) + .7 * noise(t, 91, 3.) + .35 * math.sin(t * 57)); p = rad(track([(0, 0), (22, 0), (24, -3.5)], t) + .5 * noise(t, 92, 3.) + .3 * math.sin(t * 66 + 1)); d = V((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))); l, e = aim(gun[0], WR_ + d * .191, WR_ + d * 3); return dict(loc=l, rot=e)
bake(gun[0], sg)
for t in (11.8, 12.5, 22.7, 23.3): ev(t, 'silver pistol swings, small rattle', tuple(G0), .3)
kg = light('SPOT', (-3.5, 5.6, 2.9), 30, (.8, .9, 1), .06, to=tuple(G0), spot=13, blend=.8, name='KEY_G'); anim(kg.data, 'energy', [(0, 0), (10, 0), (11.2, 26), (T_BLK, 22), (T_BLK + .1, 0), (22.1, 0), (22.8, 13), (24, 15)])
st = light('AREA', (-3.05, 6.5, 1.75), 0, (.86, .93, 1), .7, to=tuple(G0), name='KEY_STRIP'); st.data.shape = 'RECTANGLE'; st.data.size_y = .10; st.visible_camera = False; anim(st.data, 'energy', [(0, 0), (9.5, 0), (10.8, 5), (T_BLK, 4), (T_BLK + .1, 0), (22.1, 0), (22.8, 4), (24, 5)])
co = light('AREA', (-1.7, 6.9, 2.6), 10, (1, .62, .3), .9, to=(-1.55, 6.3, 1.0), name='KEY_C'); co.data.shape = 'RECTANGLE'; co.data.size_y = .15; anim(co.data, 'energy', [(0, 6), (10, 8), (13, 9), (16, 24), (19.5, 24), (22, 9), (24, 9)])
TICK('gun')
T_HI, T_LO = 14.15, 22.05
def gone(o, prop='hide_render', a=T_HI, b=None, on=True):
    off = getattr(o, prop); setattr(o, prop, off); o.keyframe_insert(prop, frame=1); setattr(o, prop, on); o.keyframe_insert(prop, frame=round(fr(a)))
    if b: setattr(o, prop, off); o.keyframe_insert(prop, frame=round(fr(b)))
def box(o): c = np.array([mw(o) @ V(b) for b in o.bound_box]); return c.min(0), c.max(0)
KEEP = ('CASKET', 'LID_', 'KEYHOLE', 'PALLET', 'TARP', 'GUN', 'FLOOR', 'WATER_FLOOR', 'DRAIN', '墙', 'ROAD', 'BREATH', 'DRIP', 'VAPOUR', 'HEARSE'); KEEPC = tuple(c.name for c in D.collections if c.name.startswith(('CASKET', 'HEARSE', '棺材台', 'GUN'))); HC = set()
for n_ in KEEPC: HC |= set(D.collections[n_].all_objects)
bpy.context.view_layer.update(); gone_n = []
for o in list(S.objects):
    if o.type not in ('MESH', 'CURVE', 'FONT') or o.hide_render or (o.animation_data and o.animation_data.action and o.animation_data.action.name.startswith('GUN')): continue
    a_, b_ = box(o)
    if o in HC or o.name.startswith(KEEP): pass
    elif a_[0] < 8 and b_[0] > -14 and a_[1] < 15 and b_[1] > -6: gone(o); gone_n.append(o.name)

import bmesh
HX0, HX1, HY0, HY1, HZ = -9., 5.5, -2.5, 14., 4.2; n_h = []
for o in list(S.objects):
    if o.type != 'MESH' or o.hide_render or o.name.startswith(('ROAD', 'LOOK')) or o in HC: continue
    a_, b_ = box(o)
    if b_[2] < HZ or a_[0] > HX1 or b_[0] < HX0 or a_[1] > HY1 or b_[1] < HY0: continue
    n_h.append(o.name)
    if (a_[0] >= HX0 - 2 and b_[0] <= HX1 + 2 and a_[1] >= HY0 - 2 and b_[1] <= HY1 + 2 and a_[2] > HZ - 1) or o.modifiers: o.visible_camera = False; continue
    M_ = mw(o).copy(); Mi = M_.inverted(); parts = []
    for keep_in in (0, 1):
        bm = bmesh.new(); bm.from_mesh(o.data)
        for co_, no_ in (((HX0, 0, 0), (1, 0, 0)), ((HX1, 0, 0), (1, 0, 0)), ((0, HY0, 0), (0, 1, 0)), ((0, HY1, 0), (0, 1, 0))): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Mi @ V(co_), plane_no=(M_.to_3x3().transposed() @ V(no_)).normalized(), dist=1e-5)
        def inside(f): c = M_ @ f.calc_center_median(); return HX0 < c.x < HX1 and HY0 < c.y < HY1 and c.z > HZ
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f) != bool(keep_in)], context='FACES'); me_ = o.data.copy(); bm.to_mesh(me_); bm.free(); parts.append(me_)
    q = o.copy(); q.name = 'HATCH_' + o.name; S.collection.objects.link(q); q.data = parts[1]; q.visible_camera = False; o.data = parts[0]
print('TAKE hatch', len(n_h), sorted({n.split('.')[0] for n in n_h}))
print('TAKE cleared', len(gone_n), sorted({n.split('.')[0] for n in gone_n})[:90])
for o in [gun[0]] + list(gun[0].children_recursive): gone(o, a=T_HI, b=T_LO + .1)

breath((A.x + .10, A.y - .45, 1.16), (-.35, .12, .06), 2.1, n=2, every=2.3, k=.2, seed=1)
breath((-1.30, 4.32, 1.40), (-.32, -.12, .05), 11.3, n=1, every=2.4, k=.3, seed=2); breath((-1.30, 4.32, 1.40), (-.30, -.10, .05), 22.5, n=1, k=.3, seed=3)
for i, (x, y, t) in enumerate(((-2.5, 2.4, 16.9), (-3.9, 4.8, 17.6), (-1.7, 9.0, 18.3))): h_ = drip((x, y, 5.6), t); ev(h_, 'drop from the roof hits the wet floor', (x, y, 0), .25)

X, Y = grid(); HL = [(0, 0), (T_UP + .5, 0), (T_UP + .6, 1), (19.9, 1), (21.2, .3), (22.2, .1), (24, .08)]
def blade(a, b, w0, w1): e, u, v = seg(X, Y, a, b, w0, w1); L_ = math.dist(a, b); return ss(-.02, .07, e), np.clip(u / L_, 0, 1), v
mE, uE, _ = blade((-2.2, -97), (-2.05, 5.15), 3.4, 1.0)
road('ROAD_E', mE, (0, .80, -.60), (.86, .94, 1), 90, .35, uE, [(0, -.05), (T_UP + .6, -.05), (T_UP + 2.0, 1.05)], HL, ('HEARSE',))
mS, uS, _ = blade((-14.5, -2.6), (-2.15, 6.0), 2.7, .9)
road('ROAD_S', mS, (.62, .43, -.65), (1, .50, .08), 85, .5, uS, [(0, -.05), (T_UP + 1.3, -.05), (T_UP + 2.6, 1.05)], HL, ('HEARSE',))
mW, uW, vW = blade((-1.3, 47.5), (-1.62, 7.45), 6.0, 1.1); mW = mW * (.62 + .38 * ss(.10, .30, np.abs(((vW / .42 + .06 * np.sin(Y * 1.1)) % 1) - .5) * 2))
sunW, _ = road('ROAD_W', mW, (0, -.76, -.65), (.12, .34, 1), 110, .35, uW, [(0, -.05), (T_UP + 1.9, -.05), (T_UP + 3.2, 1.05)], HL, ('HEARSE',), sway=.05)
for f in range(1, 721, 2):
    t = (f - 1) / FPS; k = ease((t - 18.0) / 1.2) * (.5 + .5 * math.sin((t - 18.0) * math.tau * .95)) ** 1.6; sunW.data.color = [lerp(a, b, .5 * k) for a, b in zip((.12, .34, 1), (1, .10, .16))]; sunW.data.keyframe_insert('color', frame=f)
lin(sunW.data)
for t, w in ((T_UP + .6, 'east'), (T_UP + 1.3, 'south'), (T_UP + 1.9, 'west')): ev(t, 'low swell: road of light opens from the %s door' % w, (0, 0, 0), .5)
TICK('roads')

CF, MZ = V((-1.62, 6.0, .9)), V(G0)
P = [(0, (-2.66, 2.75, 1.06)), (2.2, (-2.76, 2.6, 1.05)), (4.3, (-2.92, 2.35, 1.07)), (6.5, (-3.50, 1.9, 1.12)), (8.7, (-3.78, 1.1, 1.16)), (10.6, (-3.45, .55, 1.2)), (12.3, (-3.1, .3, 1.24))]
YA = [(0, 175.5), (2.2, 176.5), (3.8, 178), (5.2, 198), (6.4, 209.5), (8.2, 211.5), (9.0, 226), (10.0, 283), (10.9, 337), (11.8, 370), (12.6, 372)]
PI = [(0, -1.5), (4.4, -1.5), (6.4, -2), (9, -2), (11.4, .5), (12.6, .5)]
for t, q_, y_, h_, z_ in ((13.4, CF, 373, 5.75, 1.5), (14.3, CF, 374, 4.7, 3.2), (15.3, CF, 377, 3.2, 6.9), (16.3, CF, 382, 1.7, 11.0), (17.2, CF, 387, .95, 12.9), (18.9, CF, 393, .95, 13.3), (19.9, CF.lerp(MZ, .4), 398, 1.5, 10.9), (20.8, CF.lerp(MZ, .85), 403, 2.1, 6.9), (21.5, MZ, 407, 2.2, 3.6), (22.2, MZ, 409, 1.95, 1.75), (22.9, MZ, 411, 1.6, 1.39), (24, MZ, 412, 1.3, 1.35)):
    yr = rad(y_); P.append((t, (q_.x - h_ * math.sin(yr), q_.y - h_ * math.cos(yr), z_))); YA.append((t, y_)); PI.append((t, -math.degrees(math.atan2(z_ - q_.z, h_)) + (0 if z_ > 1.6 else .6)))
LE = [(0, 62), (4.0, 66), (6.4, 88), (8.2, 96), (9.8, 60), (11.4, 52), (12.8, 50), (14.8, 40), (17, 32), (19, 32), (21.2, 45), (22.4, 62), (24, 80)]
look_ = []
for f in range(1, S.frame_end + 1): t = (f - 1) / FPS; p = V(track(P, t)); y, a = rad(track(YA, t)), rad(track(PI, t)); look_.append((t, tuple(p + 4 * V((math.sin(y) * math.cos(a), math.cos(y) * math.cos(a), math.sin(a))))))
cam = camera(P, look_, LE, hand=.55, seed=77)
print('TAKE view', S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure)
TICK('camera')
look.wear(.6, skip=('ROAD', 'GOBO', 'HEAD', 'EXHAUST', 'CABIN'))
if not os.environ.get('NOHAZE'): look.haze(.009, box=((-22, -99, 0), (14, 52, 5.9)))
TICK('wear+haze')
F_ = lambda t: round(fr(t)); look.camera(cam, focus=[(1, A), (F_(2.5), A), (F_(3.5), (-2.6, -40, 1)), (F_(6), (-16.5, -19.6, .8)), (F_(8.6), (-16.5, -19.6, .8)), (F_(10.6), (0, 47, 3)), (F_(12.2), (0, 47, 3)), (F_(13.0), G0), (F_(14.5), CF), (F_(16), (-1.62, 6, 0)), (F_(20), (-1.62, 6, 0)), (F_(21.6), G0), (720, G0)], depth=.3, frames=(1, 720))
TICK('lookcam')
if os.environ.get('FILM_SUBS'): json.dump(sorted(EV, key=lambda e: e['t']), open(os.path.join(HERE, '18-08', 'events.json'), 'w'), ensure_ascii=False, indent=0)
sub('他', '东门是翁老板的人，要你偿命。', "The east door is Mr. Weng's people. They want your life for his.", 1.4, 4.4)
sub('他', '南门是 Paul Abruzzo 先生的车。', "The south door is Mr. Paul Abruzzo's car.", 5.5, 9.8)
sub('他', '从西门出去，坐25年牢，还能活着出来。', 'Go out the west door: twenty-five years in prison, and you still come out alive.', 11.1, 15.2)
finish()
