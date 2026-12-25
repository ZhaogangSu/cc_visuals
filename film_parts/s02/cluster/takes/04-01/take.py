"""render script"""
import bpy, os, sys, math, random, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import s04_common as K, s04_table as TB, s04_cup as CUP, look
T = '04-01'; N = K.FRAMES[T]; END = N/K.FPS; D = bpy.data; S = bpy.context.scene; rnd = random.Random(401)
K.begin(T, smoke=.016); bpy.context.view_layer.update()
V = Vector; UP = V((0, 0, 1)); FELT = TB.FELT; I = Quaternion(); TAU = 2*math.pi
def rot(axis, a): return Quaternion(V(axis), a)
def fall_axis(d): return UP.cross(V((d[0], d[1], 0)).normalized())
def family(o): return [o]+list(o.children_recursive)
def off(o): o.hide_render = o.hide_viewport = True
def gone(o, t): o.hide_render = False; o.keyframe_insert('hide_render', frame=1); o.hide_render = True; o.keyframe_insert('hide_render', frame=int(K.fr(t)))

DIRS = np.random.default_rng(7).normal(size=(420, 3)); DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]
def cloud(objs):
    dg = bpy.context.evaluated_depsgraph_get(); P = []
    for r in objs:
        for o in family(r):
            if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
            e = o.evaluated_get(dg); me = e.to_mesh()
            if me and len(me.vertices): q = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3); M = np.array(e.matrix_world); P.append(q @ M[:3, :3].T+M[:3, 3])
            e.to_mesh_clear()
    return np.concatenate(P) if P else np.zeros((1, 3))
class Body:
    ALL = []
    def __init__(s, objs, c, floor=FELT, pts=None):
        s.o = [(o, o.matrix_world.copy()) for o in objs]; s.c = V(c); s.floor = floor; P = (cloud(objs) if pts is None else pts)-np.array(s.c); s.P = P[np.unique(np.argmax(P @ DIRS.T, axis=0))]; s.ev = []; s.z0 = s.c.z+s.ground(I)-floor; s.r = float(np.hypot(P[:, 0], P[:, 1]).max()); Body.ALL.append(s)
    def ground(s, R): m = R.to_matrix(); return float((s.P @ np.array(m[2])).min())
    def add(s, t0, t1, fn): s.ev.append((t0, t1, fn)); return s
    def at(s, t):
        xy = V((0, 0, 0)); h = 0; R = I.copy()
        for a, b, fn in s.ev:
            if t > a: e, k, q = fn(min(t, b)); xy += e; h += k; R = q @ R
        return V((xy.x, xy.y, s.floor+s.z0+h-s.ground(R)-s.c.z)), R
    def bake(s):
        act = sorted({f for a, b, _ in s.ev for f in range(max(0, int(K.fr(a))), min(N+1, int(K.fr(b))+2))}); pr = {}
        for f in act:
            d, R = s.at((f-1)/K.FPS); M = Matrix.Translation(s.c+d) @ R.to_matrix().to_4x4() @ Matrix.Translation(-s.c)
            for o, m in s.o:
                l, q, _ = (M @ m).decompose(); o.rotation_mode = 'QUATERNION'
                if o in pr and q.dot(pr[o]) < 0: q.negate()
                pr[o] = q; o.location = l; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        for o, _ in s.o:
            for c in K.curves(o):
                for k in c.keyframe_points: k.interpolation = 'LINEAR'
O3 = V((0, 0, 0))
def jump(b, t, v, xy=(0, 0), yaw=0., tip=.1, rock=0., second=.32, drop=0.):
    """render script"""
    a1 = (v+math.sqrt(v*v+2*9.81*max(0, drop)))/9.81; v2 = v*second; a2 = 2*v2/9.81; ax = V((rnd.gauss(0, 1), rnd.gauss(0, 1), 0)).normalized(); sl = V((xy[0], xy[1], 0)); ph = rnd.uniform(0, TAU); tw = .9 if rock else 0; T1 = a1+a2
    def fn(x):
        q = x-t; u = min(1, q/T1) if T1 else 1; w = 1-(1-u)**1.7; k = 0
        if q < a1: h = v*q-4.905*q*q; k = math.sin(math.pi*q/a1)
        elif q < T1: p = q-a1; h = -drop+v2*p-4.905*p*p; k = -.35*math.sin(math.pi*p/a2)
        else: h = -drop
        R = rot(ax, tip*k)
        if rock and q > a1: p = q-a1; al = rock*min(1, p/.05)*math.exp(-5.5*p)*(1-min(1, p/tw))**.5; a = ph+TAU*(2.6*p+2.2*p*p); R = rot((math.cos(a), math.sin(a), 0), al) @ R
        return sl*w, h, R @ rot(UP, yaw*w)
    b.add(t, t+max(T1, a1+tw)+.02, fn); return t+a1
def flutter(b, t, v, xy, yaw, rest=0.):
    """render script"""
    H = .018+.085*v; up = .10+.03*v; vt = rnd.uniform(.24, .36); down = H/vt; sw = rnd.uniform(.010, .022); w0 = rnd.uniform(1.7, 2.5)*TAU; a = rnd.uniform(0, TAU); s_ = V((math.cos(a), math.sin(a), 0)); ax = fall_axis(s_); sl = V((xy[0], xy[1], 0)); amp = rnd.uniform(.32, .6); TT = up+down; dz = rest-b.at(t)[0].z*0-0.
    def fn(x):
        q = x-t; u = min(1, q/TT)
        if q < up: p = q/up; h = H*(1-(1-p)**2.4); e = p
        elif q < TT: p = (q-up)/down; h = H*(1-p)-.006*math.sin(2*w0*(q-up))*p*(1-p)*4*(H > .04); e = min(1, (1-p)/.22)
        else: h = 0; e = 0
        return sl*(1-(1-u)**1.5)+s_*sw*math.sin(w0*q)*e, max(0, h)+rest*u, rot(ax, amp*math.cos(w0*q)*e) @ rot(UP, yaw*u)
    b.add(t, t+TT+.02, fn); return t+TT
def topple(b, t, d, rb, flat=math.pi/2, after=None, dur=.17):
    """render script"""
    ax = fall_axis(d); d = V((d[0], d[1], 0)).normalized()
    def fn(x):
        q = x-t; u = min(1, q/dur); th = flat*u**2.2
        if q > dur: th -= .10*abs(math.sin((q-dur)*32))*math.exp(-(q-dur)*14)
        o = d*rb*(1-math.cos(min(th, math.pi/2))); R = rot(ax, th)
        if after and q > dur: s_ = after(q-dur); n = s_.length; o = o+s_; R = (rot(fall_axis(s_), n/(rb*1.05)) if n > 1e-5 else I) @ R
        return o, 0, R
    b.add(t, t+dur+(1.8 if after else .4), fn)

chair = {n: Body([D.objects['椅子_'+n]], D.objects['椅子_'+n].matrix_world.translation, 0.) for n in ('D_9', 'D_11', 'D_12', 'C_5', 'C_6', 'C_7', 'C_8', 'Paul_3', 'Paul_4')}
def behind(name): a = D.objects['椅子_'+name].matrix_world.to_euler().z; return V((-math.sin(a), math.cos(a), 0))
def flatv(v): return V((v.x, v.y, 0))
def shove(name, t, dist, yaw=0., rock=5, dur=.36):
    """render script"""
    b = chair[name]; d = behind(name); ax = fall_axis(d); foot = d*.27
    def fn(x):
        q = x-t; u = min(1, q/dur); s = dist*(1-(1-u)**2.6) if u > .12 else dist*(1-(.88)**2.6)*(u/.12)**1.6
        a = math.radians(rock)*math.sin(q/.30*math.pi) if q < .30 else math.radians(rock*.28)*abs(math.sin((q-.30)*24))*math.exp(-(q-.30)*9)
        R = rot(ax, a); return d*s+flatv(foot-R @ foot), 0, R @ rot(UP, yaw*(1-(1-u)**2))
    b.add(t, t+1.1, fn); K.sound(t, '折叠椅往后猛推，铁脚刮水磨石', D.objects['椅子_'+name], .9)
def knock_over(name, t, dist):
    """render script"""
    b = chair[name]; o = D.objects['椅子_'+name]; d = behind(name); ax = fall_axis(d); foot = d*.27; hit = t+.72; best = [(b.ground(rot(ax, math.radians(a))), a) for a in range(75, 112)]
    lying = lambda a: float((b.P @ np.array(rot(ax, math.radians(a)).to_matrix()[2])).mean()); rest = math.radians(min(range(75, 112), key=lambda a: lying(a)-b.ground(rot(ax, math.radians(a)))))
    def fn(x):
        q = x-t; u = min(1, q/.34); s = dist*(1-(1-u)**2.4)
        if x < hit: th = math.radians(7)*min(1, q/.16)+(max(0, q-.12)/.60)**2.3*(rest-math.radians(7))
        else: p = x-hit; th = rest-math.radians(9)*abs(math.sin(min(p, .24)*math.pi/.24))-math.radians(2.5)*abs(math.sin(min(max(p-.24, 0), .14)*math.pi/.14))
        R = rot(ax, th); sk = .10*(1-math.exp(-max(0, x-hit)*7)); return d*(s+sk)+flatv(foot-R @ foot), 0, rot(UP, .10*(1-math.exp(-max(0, x-hit)*5))) @ R
    b.add(t, hit+1.0, fn); K.sound(t, '折叠椅往后猛推，铁脚刮水磨石', o); K.sound(hit, '铁折椅仰面砸在水磨石上，哐当', o, 1.3); K.sound(hit+.24, '铁折椅弹一下再落地', o, .6); return hit

def lathe(name, rows, m, seg=96):
    """render script"""
    vs = [(f(a)*math.cos(a), f(a)*math.sin(a), z if not callable(z) else z(a)) for z, f in rows for a in [i*2*math.pi/seg for i in range(seg)]]; k = len(rows); fs = [(j*seg+i, j*seg+(i+1) % seg, (j+1)*seg+(i+1) % seg, (j+1)*seg+i) for j in range(k-1) for i in range(seg)]
    me = D.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(m); me.shade_smooth(); return me
def flatr(r): return lambda a: r
def rib(r): return lambda a: r-.00022*(.5+.5*math.cos(48*a))**2
def crimp(r, d): return (lambda a: .0686-d*(.35+.65*abs(math.cos(3*a))**.6)), flatr(r)
hull0, head0 = D.objects['霰弹_0_壳'].data, D.objects['霰弹_0_底'].data
HULL = lathe('shell_hull', [(.0150, flatr(.0100)), (.0165, rib(.01010))]+[(.0165+.0455*i/6, rib(.01010)) for i in range(1, 7)]+[(.0635, flatr(.01000)), (.0668, flatr(.00985)), (.0684, flatr(.0092)), (.0688, flatr(.0084)), crimp(.0072, .0008), crimp(.0050, .0016), crimp(.0026, .0024), crimp(.0003, .0028)], hull0.materials[0])
HEAD = lathe('shell_head', [(.0012, flatr(.0001)), (.0012, flatr(.0024)), (.0003, flatr(.0029)), (.0006, flatr(.0033)), (.0001, flatr(.0036)), (.0000, flatr(.0106)), (.0004, flatr(.0111)), (.0014, flatr(.0111)), (.0019, flatr(.0107)), (.0024, flatr(.0098)), (.0034, flatr(.0098)), (.0042, flatr(.01025)), (.0118, flatr(.01030)), (.0126, flatr(.01055)), (.0134, flatr(.01030)), (.0160, flatr(.01030)), (.0163, flatr(.0101))], head0.materials[0], 64)
for o in D.objects:
    if o.type == 'MESH' and o.data == hull0: o.data = HULL
    elif o.type == 'MESH' and o.data == head0: o.data = HEAD
for n in ('Paul的浓缩咖啡', '烟灰缸_C', '烟灰缸_D', '咖啡_D'):
    for c in D.objects[n].children:
        if c.type == 'MESH' and not c.name.startswith('细节') and '咖啡面' not in c.name and '渍' not in c.name: q = c.modifiers.new('round', 'SUBSURF'); q.levels = q.render_levels = 2

src_ = D.objects.get('细节_桌上零碎')
if src_:
    me0 = src_.data; par = list(range(len(me0.vertices)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in me0.edges: par[find(e.vertices[0])] = find(e.vertices[1])
    isl = {}
    for i in range(len(par)): isl.setdefault(find(i), []).append(i)
    G = [[ids, [min(me0.vertices[i].co[k] for i in ids) for k in (0, 1)]+[max(me0.vertices[i].co[k] for i in ids) for k in (0, 1)]] for ids in isl.values()]; go = True
    while go:
        go = False
        for a in range(len(G)):
            for b in range(len(G)-1, a, -1):
                p, q = G[a][1], G[b][1]
                if min(p[2], q[2])-max(p[0], q[0]) > -.0005 and min(p[3], q[3])-max(p[1], q[1]) > -.0005: G[a] = [G[a][0]+G[b][0], [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]]; del G[b]; go = True
    for n, (ids, _) in enumerate(sorted(G, key=lambda g: min(g[0]))):
        me = me0.copy(); keep = set(ids); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS'); bm.to_mesh(me); bm.free(); o = D.objects.new(f'零碎_{n}', me); S.collection.objects.link(o); o.matrix_world = src_.matrix_world.copy()
        if src_.material_slots:
            for i, sl in enumerate(src_.material_slots):
                if sl.link == 'OBJECT': o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = sl.material
    print('LITTER', len(G)); inset_gone = src_.name; D.objects.remove(src_)

paper = K.mat('napkin', (.62, .59, .53), .95, bump=.35, bump_scale=420); copper = K.mat('cent', (.36, .17, .085), .42, 1., bump=.5, bump_scale=330); silver = K.mat('quarter', (.50, .49, .46), .34, 1., bump=.5, bump_scale=300); capm = [K.mat('cap_red', (.30, .02, .015), .32, .4, coat=.4), K.mat('cap_gold', (.45, .30, .10), .35, .9), K.mat('cap_white', (.55, .53, .48), .4, .2)]
def ball(x, y, r, sd):
    n, m = 64, 44; vs = []
    for j in range(m+1):
        for i in range(n):
            a, b = i*2*math.pi/n, math.pi*(j/m-.5); d = V((math.cos(a)*math.cos(b), math.sin(a)*math.cos(b), math.sin(b))); q = d*2.1+V((sd, sd*2.3, sd*.7)); f = .72; am = .42
            for _ in range(4): f += am*(abs(noise.noise(q))-.22); q = q*2.05+V((3.1, 1.7, 5.3)); am *= .55
            vs.append(d*r*f)
    lo = min(v.z for v in vs)*.72; vs = [(v.x*1.15, v.y*.95, max(v.z*.8, lo)-lo) for v in vs]; me = D.meshes.new('napkin'); me.from_pydata(vs, [], [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m) for i in range(n)]); me.materials.append(paper); o = D.objects.new('纸团', me); S.collection.objects.link(o); o.location = (x, y, FELT+.0004); o.rotation_euler.z = sd*2.; return o
def coin(x, y, big): r, h = (.01213, .00175) if big else (.00953, .0015); me = lathe('coin', [(0, flatr(.0001)), (0, flatr(r-.0003)), (.0003, flatr(r)), (h-.0003, flatr(r)), (h, flatr(r-.0003)), (h, flatr(r-.0011)), (h-.00022, flatr(r-.0014)), (h-.00022, flatr(.0001))], silver if big else copper, 48); o = D.objects.new('硬币', me); S.collection.objects.link(o); o.location = (x, y, FELT+.0003); o.rotation_euler.z = x*97
def crown(x, y, c, up): fl = lambda r: (lambda a: r+.0007*math.cos(21*a)); me = lathe('cap', [(.0058, flatr(.0001)), (.0058, flatr(.0110)), (.0053, flatr(.0128)), (.0040, flatr(.0135)), (.0018, fl(.0145)), (.0000, fl(.0156)), (.0004, fl(.0150)), (.0020, fl(.0139)), (.0042, flatr(.0129)), (.0052, flatr(.0118)), (.0053, flatr(.0001))], capm[c], 126); o = D.objects.new('瓶盖_散', me); S.collection.objects.link(o); o.location = (x, y, FELT+(.0062 if up else .0004)); o.rotation_euler = (math.pi if up else 0, 0, x*31)
ball(-1.185, -1.965, .021, 1.3); ball(1.815, .365, .019, 4.1); ball(2.16, -.02, .022, 7.7)
for q in ((-1.085, -1.985, 1), (-1.062, -1.958, 0), (-1.108, -2.012, 0), (-.990, -2.205, 1), (2.045, .165, 1), (2.075, .150, 0), (1.605, .305, 1), (1.985, -.035, 0), (.372, 3.352, 1), (.398, 3.372, 0)): coin(*q)
for q in ((-1.035, -1.835, 0, 0), (-1.225, -2.075, 2, 1), (2.03, .02, 1, 0), (1.62, -.02, 0, 1), (.085, 3.165, 1, 0)): crown(*q)
for m in {sl.material for o in D.objects if o.name.startswith('弹盒') for sl in o.material_slots if sl.material}:
    q = m.copy(); q.name = '弹盒纸板'; nt = q.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); g = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], sp.inputs[0]); rp = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = FELT; mr.inputs['From Max'].default_value = FELT+.068; nt.links.new(sp.outputs['Z'], mr.inputs[0]); nt.links.new(mr.outputs[0], rp.inputs[0]); rp.color_ramp.interpolation = 'CONSTANT'
    E_ = rp.color_ramp.elements; E_[0].color = (.105, .016, .012, 1); E_[1].position = .30; E_[1].color = (.42, .33, .20, 1)
    for ps, c in ((.34, (.105, .016, .012, 1)), (.38, (.42, .33, .20, 1)), (.74, (.105, .016, .012, 1))): e = E_.new(ps); e.color = c
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 8; nt.links.new(g.outputs['Position'], nz.inputs[0]); r2 = nt.nodes.new('ShaderNodeMapRange'); r2.inputs['From Min'].default_value = .56; r2.inputs['From Max'].default_value = .70; r2.inputs['To Max'].default_value = .75; nt.links.new(nz.outputs[0], r2.inputs[0]); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(r2.outputs[0], mx.inputs[0]); nt.links.new(rp.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.23, .16, .10, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .82
    for o in D.objects:
        if o.name.startswith('弹盒'):
            for sl in o.material_slots:
                if sl.material == m: sl.material = q

TAB = {'D': V((-1.35, -2.15, FELT)), 'C': V((1.95, .35, FELT)), 'P': V((.22, 3.5, FELT))}; HALF = .350; loose = {k: {} for k in TAB}; kind = {}; dress = D.collections.get('DRESS'); inset = set(dress.all_objects) if dress else set()
SKIP = ('椅子', '牌桌', 'smoke', 'Mel', 'CAM', '细节', '绒布', '散牌', '烟头', '糖', '烟_', 'SMOKE', '空杯'); BOX = [o for o in D.objects if o.name.startswith(('弹盒', '霰弹_盒')) and o.parent is None]
def set_of(k): return [D.objects[n] for n in {'C': ('烟灰缸_C', '烟灰_C', '雪茄_1'), 'D': ('烟灰缸_D', '烟灰_D', '雪茄_2'), 'P': ('烟灰缸_Paul', '烟灰_Paul', '雪茄_0')}[k]]
trays = {k: set_of(k) for k in TAB}; SUNK = .0053
def lift(objs, dz):
    for o in objs: o.matrix_world = Matrix.Translation((0, 0, dz)) @ o.matrix_world
for o in family(D.objects['车钥匙']): off(o)
lighter = D.objects['打火机.001']; lighter.matrix_world = Matrix.Translation((-1.035, -2.385, FELT+.008)) @ Matrix.Rotation(.5, 4, 'Z') @ Matrix.Rotation(math.pi/2, 4, 'X'); D.objects['烟盒.001'].matrix_world = Matrix.Translation((-.03, -.085, 0)) @ D.objects['烟盒.001'].matrix_world
for g in [BOX]+list(trays.values()): lift(g, SUNK)
bpy.context.view_layer.update(); taken = set([D.objects['Paul的浓缩咖啡']]+BOX+sum(trays.values(), []))
def reg(k, n, b, kd): loose[k][n] = b; kind[n] = kd; b.name = n; return b
reg('C', '弹盒', Body(BOX, (1.92, .49, FELT)), 'heavy')
for k, objs in trays.items(): c = objs[0].matrix_world.translation; reg(k, '烟灰缸'+k, Body(objs, (c.x, c.y, FELT)), 'heavy')
CHIPC = {'筹码白': ((.62, .57, .46), (.03, .05, .16)), '筹码红': ((.36, .028, .022), (.62, .57, .46)), '筹码蓝': ((.022, .045, .16), (.62, .57, .46)), '筹码绿': ((.02, .12, .055), (.62, .57, .46))}
RES = {'C': [(1.655, .05, .062), (1.905, .085, .062), (1.775, .035, .055), (2.135, .275, .06)]+[(1.56+.03*i, .24, .022) for i in range(8)]+[(1.79+.027*i, .24+.045*s, .03) for i in range(11) for s in (-1, 1)]+[(1.74, .02, .02)], 'D': [(-1.155, -2.175, .062), (-1.025, -2.215, .062), (-.985, -1.90, .035), (-1.03, -1.90, .035), (-1.08, -1.90, .035)], 'P': [(.23, 3.26, .075)]}
def crowded(k, x, y, r): return any((x-a)**2+(y-b)**2 < (r+c)**2 for a, b, c in RES[k])
for o in list(D.objects):
    if o.parent or o.type not in ('MESH', 'EMPTY') or o.name.startswith(SKIP) or o in taken or o in inset or o.hide_render: continue
    P = cloud([o]); lo = P.min(0); hi = P.max(0); m = (lo+hi)/2
    if not (FELT-.05 < lo[2] < FELT+.12) or hi[2]-lo[2] > .3: continue
    k = next((k for k, c in TAB.items() if abs(m[0]-c.x) < .47 and abs(m[1]-c.y) < .47), None)
    if not k: continue
    n = o.name; mine = n.startswith(('零碎', '纸团', '硬币', '瓶盖_散')); h0 = max(0, lo[2]-(.7192 if mine else .7139))
    if n.startswith('筹码'):
        if n in ('筹码.%03d' % i for i in range(71, 80)): h0 = 0
        off(o)
        if h0 == 0 and crowded(k, m[0], m[1], .02): continue
        q = TB.chip((m[0], m[1], FELT+.0003+h0), (0, 0, o.matrix_world.to_euler().z), *CHIPC[o.material_slots[0].material.name], seed=int(n[-3:]) if '.' in n else 0); q.name = n+'_近'; bpy.context.view_layer.update(); reg(k, n, Body([q], (m[0], m[1], FELT)), 'chip'); continue
    if n.startswith('牌') and '垛' not in n:
        off(o)
        if len(o.data.polygons) != 1 or crowded(k, m[0], m[1], .02): continue
        U = [o.matrix_world @ v.co for v in o.data.vertices]; e = max(((U[i]-U[j]) for i in range(4) for j in range(4) if i != j and .080 < (U[i]-U[j]).length < .095), key=lambda v: v.length, default=V((0, 1, 0)))
        q = TB.card((m[0], m[1], FELT+.0004+h0*1.4), math.atan2(e.y, e.x)-math.pi/2, (rnd.uniform(.0004, .0030), rnd.uniform(.0003, .0024)), o, seed=int(n[-3:]) if '.' in n else 0); q.name = n+'_近'; bpy.context.view_layer.update(); reg(k, n, Body([q], (m[0], m[1], FELT)), 'card'); continue
    if mine and n[0] != '纸' and crowded(k, m[0], m[1], .01) and max(hi[0]-lo[0], hi[1]-lo[1]) < .09: off(o); continue
    if not mine or lo[2] < FELT: lift([o], max(SUNK if not mine else 0, FELT+.0002-lo[2])); bpy.context.view_layer.update()
    kd = 'shell' if n.startswith('霰弹_') and '倒' not in n else 'small' if n.startswith(('硬币', '瓶盖', '霰弹')) else 'heavy' if n.startswith(('Paul的', '咖啡_', '牌垛')) else 'paper' if n.startswith(('零碎', '记分')) else 'mid'
    reg(k, n, Body([o], (m[0], m[1], FELT)), kd)

HP = [(9.10, .6), (10.98, .8), (11.62, .6)]
def ripple(t): a = .22+.18*K.smooth((t-8)/3)+.10*math.exp(-2*abs(t-LANDS))+sum(.75*p*math.exp(-3.2*(t-h)) for h, p in HP if t >= h); return K.lerp(a, .40, K.smooth((t-11.95)/.5))
LANDS = 8.40; CUP.hide_old(); PC = CUP.build(loc=CUP.PAUL, rot=0., fill=1., ripple=ripple, spoon=False, frames=N, phase0=END); cup = PC.root
PC.jump(lambda t: sum(.0011*p*abs(math.sin((t-h)*46))*math.exp(-7*(t-h)) for h, p in HP if h <= t < h+.8), N); bpy.context.view_layer.update(); reg('P', '咖啡一套', Body([cup], (*CUP.PAUL[:2], FELT)), 'heavy')
GL = {}; SLOSH = {}
for i, (k, x, y, fill, beans) in enumerate((('P', .51, 3.22, .20, 0), ('P', -.06, 3.81, .3, 3), ('P', -.10, 3.33, 0, 0), ('C', 2.31, .33, .35, 3), ('C', 2.02, .73, .15, 0), ('C', 1.598, .400, .42, 3), ('C', 1.715, -.060, .28, 0), ('D', -.985, -1.945, .50, 3), ('D', -1.61, -1.81, .3, 0), ('D', -1.41, -2.24, .25, 3), ('D', -.975, -2.305, .55, 3), ('D', -1.17, -1.905, .38, 0))):
    if i < 11:
        for o in family(D.objects[f'空杯_{i}']): off(o)
    g = TB.glass((x, y, FELT), fill=fill, beans=beans, seed=i+1, rot=i*1.3); g.name = f'小杯_{i}'; bpy.context.view_layer.update(); reg(k, g.name, Body([g], (x, y, FELT)), 'glass'); GL[g.name] = g; q = next((c for c in g.children if '酒' in c.name), None); SLOSH[g.name] = (q, [])
    if q:
        q.shape_key_add(name='flat'); zs = [v.co.z for v in q.data.vertices]; z0, z1 = min(zs)+.004, max(zs)
        for nm, ax in (('sx', 0), ('sy', 1)):
            s = q.shape_key_add(name=nm); s.slider_min = -1; s.slider_max = 1
            for j, v in enumerate(q.data.vertices): s.data[j].co = v.co+V((0, 0, .0045*v.co[ax]/.018*max(0, (v.co.z-z0)/(z1-z0))))
for src_n, at_, rz in (('茴香酒瓶_1', (-.985, -2.405), .8),):
    r = D.objects.new('近瓶', None); S.collection.objects.link(r); r.matrix_world = D.objects[src_n].matrix_world.copy()
    for c in D.objects[src_n].children: q = c.copy(); S.collection.objects.link(q); q.parent = r; q.matrix_parent_inverse = c.matrix_parent_inverse.copy(); m_ = q.modifiers.new('r', 'SUBSURF') if '标' not in c.name else None
    bpy.context.view_layer.update(); lo = cloud([r])[:, 2].min(); r.matrix_world = Matrix.Translation((at_[0]-r.location.x, at_[1]-r.location.y, FELT+.0002-lo)) @ r.matrix_world; bpy.context.view_layer.update(); reg('D', '近瓶', Body([r], (*at_, FELT)), 'heavy')
tables = {k: D.objects['牌桌_'+n] for k, n in zip(TAB, ('D', 'C', 'Paul'))}; TJ = {k: [] for k in TAB}; SLAMS = []
def table_jump(k, x): return sum(.0040*p*abs(math.sin((x-t)*30))*math.exp(-(x-t)*11) for t, p in TJ[k] if 0 < x-t < .52)
DROPS = []
def under(k, x, y, placed):
    """render script"""
    h = [.0003]+[q+.0007 for a, b, q in placed if abs(x-a) < .050 and abs(y-b) < .050 and math.hypot(x-a, y-b) < .062]
    for n, b in loose[k].items():
        if '牌垛' in n:
            p = b.c+b.at(99)[0]
            if math.hypot(x-p.x, y-p.y) < .055: h.append(float(b.P[:, 2].max())+p.z-FELT+.0004)
    return max(h)
def cards(k): return sorted((n for n in loose[k] if kind[n] == 'card'), key=lambda n: (loose[k][n].z0, n))
for k in TAB:
    down = []
    for n in cards(k): b = loose[k][n]; b.z0 = under(k, b.c.x, b.c.y, down); down.append((b.c.x, b.c.y, b.z0)); b.lie = b.z0
for L in loose.values():
    for n, b in L.items():
        if n.startswith(('打火机', '零碎')) and b.z0 < .009: b.z0 = .0003
def spray(n, k, t, f):
    """render script"""
    b = loose[k][n]
    if SLOSH[n][0] is None: return
    p = b.c+b.at(t)[0]+V((0, 0, .058))
    for _ in range(int(3+9*f)): a = rnd.uniform(0, TAU); DROPS.append((t+rnd.uniform(0, .05), p+V((.017*math.cos(a), .017*math.sin(a), 0)), V((rnd.uniform(.05, .38)*math.cos(a), rnd.uniform(.05, .38)*math.sin(a), rnd.uniform(.45, 1.25)*(.5+.6*f))), rnd.uniform(.0007, .0020)*rnd.uniform(.7, 1)))
def fist(k, t, at, power=1.):
    """render script"""
    at = V((at[0], at[1], FELT)); SLAMS.append((t, at, power)); to = tables[k]; K.sound(t, '拳头捶牌桌，木板闷响，桌腿一跳', to, power); TJ[k].append((t, power)); nglass = 0; L = loose[k]; pos = {n: (b.c+b.at(99)[0]) for n, b in L.items()}; solid = {n: (p.x, p.y, min(.07 if kind[n] != 'paper' else .022, L[n].r)) for n, p in pos.items() if kind[n] != 'card'}
    def spot(n, p, r, d, far, tries=60):
        for q in range(tries):
            a = math.atan2(d.y, d.x)+rnd.gauss(0, .9+q*.03); l = far*rnd.uniform(.35, 1.25); x, y = p.x+l*math.cos(a), p.y+l*math.sin(a)
            if abs(x-TAB[k].x) > HALF or abs(y-TAB[k].y) > HALF or crowded(k, x, y, r): continue
            if all(m == n or (x-a_)**2+(y-b_)**2 > (r+c_)**2 for m, (a_, b_, c_) in solid.items()): solid[n] = (x, y, r); return x-p.x, y-p.y
        return None
    stacks = {}
    for n, b in L.items():
        if kind[n] == 'chip': stacks.setdefault((round(b.c.x, 2), round(b.c.y, 2)), []).append(n)
    done = set()
    for key, ns in stacks.items():
        ns.sort(key=lambda n: L[n].at(99)[0].z+L[n].c.z); d = flatv(pos[ns[0]]-at); f = power/(1+.95*d.length); t0 = t+.006+d.length*.05+rnd.uniform(0, .03); high = [n for n in ns if L[n].z0+sum(getattr(L[n], 'lost', [0])) > .002]
        if f > .62 and len(high) >= 2:
            for i, n in enumerate(ns):
                b = L[n]; h = b.z0-sum(getattr(b, 'lost', [])); done.add(n)
                if i == 0: solid[n] = (pos[n].x, pos[n].y, .0197); jump(b, t0, .20*f, (0, 0), .2, .05, .05); continue
                s = spot(n, pos[n], .0205, d, .035+.012*i)
                if s is None: b.lost = getattr(b, 'lost', [])+[0]; jump(b, t0+.002*i, .30*f*(1+.05*i), (0, 0), 0, .02, 0, 0); continue
                b.lost = getattr(b, 'lost', [])+[h]; jump(b, t0+.004*i+rnd.uniform(0, .02), rnd.uniform(.45, .95)*f, s, rnd.uniform(-3, 3), rnd.uniform(.4, 1.3)*rnd.choice((-1, 1)), rnd.uniform(.12, .34), .38, h)
        else:
            g = rnd.uniform(0, TAU)
            for i, n in enumerate(ns): done.add(n); jump(L[n], t0, (.24+.022*i)*f, (.0012*i*math.cos(g)*f, .0012*i*math.sin(g)*f) if len(ns) > 1 else (0, 0), rnd.uniform(-.3, .3)*f, .0 if len(ns) > 1 else .15, 0 if len(ns) > 1 else .10*f, 0 if len(ns) > 1 else .3)
    for i, (n, b) in enumerate(L.items()):
        if n in done: continue
        kd = kind[n]; d = flatv(pos[n]-at); r = d.length; f = power/(1+.95*r); u = d/r if r > .001 else V((1, 0, 0)); t0 = t+.006+r*.05+rnd.uniform(0, .045)
        if kd == 'card': continue
        if kd == 'glass':
            s = spot(n, pos[n], .0215, d, .010*f, 12) or (0, 0); v = .46*f*rnd.uniform(.85, 1.1); tl = jump(b, t0, v, s, rnd.uniform(-.5, .5)*f, .05*f, .17*min(1, f), .30); nglass += 1; a = rnd.uniform(0, TAU); SLOSH[n][1].extend([(t0, .55*f, a), (tl, .85*f, a+1.1)])
            if f > .5: spray(n, k, t0+.02, f)
        elif kd == 'heavy': jump(b, t0+.01, .15*f, tip=.01, rock=.016*f, second=.2)
        elif kd == 'shell': jump(b, t0, .20*f, tip=.02, rock=.05*f, second=.2)
        elif kd == 'small': s = spot(n, pos[n], b.r, d, .02*f, 12) or (0, 0); jump(b, t0, .62*f*rnd.uniform(.7, 1.2), s, rnd.uniform(-2, 2)*f, .5*f, 0 if '霰弹' in n else .22*f, .4)
        elif kd == 'paper': jump(b, t0+.015, .30*f*rnd.uniform(.7, 1.2), tip=.05*f, second=.1)
        else: jump(b, t0, .30*f*rnd.uniform(.8, 1.1), tip=.06*f, second=.25)
    down = []
    for n in cards(k):
        b = L[n]; d = flatv(pos[n]-at); r = d.length; f = power/(1+.95*r); t0 = t+.006+r*.05+rnd.uniform(0, .045); go = f >= .30; s = (spot(n, pos[n], .034, d, .02+.05*f) or (0, 0)) if go else (0, 0)
        x, y = pos[n].x+s[0], pos[n].y+s[1]; h = under(k, x, y, down); dz = h-b.lie; b.lie = h; down.append((x, y, h))
        if go: flutter(b, t0, f*rnd.uniform(.45, 1.15), s, rnd.uniform(-.9, .9)*f, rest=dz)
        else: jump(b, t0, .20*f, tip=.03, drop=max(0, -dz)); b.lie = h+max(0, dz)*0 if dz <= 0 else h-dz
    if nglass: K.sound(t+.09, f'{nglass}只小玻璃杯跳起来，落回绒布先磕一下再打转，叮', to, .7*power); K.sound(t+.13, '筹码跳散，一片片落下来，啪嗒啪嗒', to, .7*power)

def metal(name, col, rough):
    """render script"""
    m = K.mat(name, col, rough, 1.); nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (240, 5200, 900); mp.inputs['Rotation'].default_value = (0, 0, .5); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Detail'].default_value = 5
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .35; r.inputs['From Max'].default_value = .7; r.inputs['To Min'].default_value = rough*.6; r.inputs['To Max'].default_value = min(1, rough*1.9); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .0001
    for a, z in ((tc.outputs['Object'], mp.inputs[0]), (mp.outputs[0], n.inputs[0]), (n.outputs[0], r.inputs[0]), (r.outputs[0], b.inputs['Roughness']), (n.outputs[0], bp.inputs['Height']), (bp.outputs[0], b.inputs['Normal'])): nt.links.new(a, z)
    return m
nickel, brass, dark = metal('key_nickel', (.56, .54, .50), .26), metal('key_brass', (.58, .40, .17), .30), metal('key_groove', (.16, .15, .13), .5)
plast = K.mat('key_plastic', (.014, .014, .015), .46, coat=.15, bump=.16, bump_scale=1500); rubber = K.mat('key_rubber', (.035, .035, .037), .75, bump=.1, bump_scale=900)
def flat(name, loops, th, m, bev=.00025, res=2):
    """render script"""
    c = D.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = th/2-bev; c.bevel_depth = bev; c.offset = -bev; c.bevel_resolution = res; c.materials.append(m)
    for P in loops:
        s = c.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u = True
        for q, p in zip(s.points, P): q.co = (p[0], p[1], 0, 1)
    o = D.objects.new(name, c); S.collection.objects.link(o); return o
def ell(x, y, a, b, n=36, p=2.): return [(x+a*math.copysign(abs(math.cos(t))**(2/p), math.cos(t)), y+b*math.copysign(abs(math.sin(t))**(2/p), math.sin(t))) for t in [i*2*math.pi/n for i in range(n)]]
def one_key(R, style):
    """render script"""
    out = []; m = brass if style == 1 else nickel; L = R.uniform(.026, .031); w = .0041; x0 = .017; tip = x0+L; top = []; x = x0+.005
    while x < tip-.004: d = R.choice((.0004, .0011, .0018, .0024)); top += [(x, w-d), (x+.0012, w-d), (x+.0024, w-.0002)]; x += .0034
    head = ell(.0065, 0, .0125, .0118 if style else .0105, 40, 2.6 if style == 1 else 2.)
    cut = [p for p in head if not (p[0] > .016 and abs(p[1]) < w)]; i = max(range(len(cut)), key=lambda q: (cut[q][1] < 0)*1000-abs(cut[q][1]+w)-abs(cut[q][0]-.017)) ; pts = sorted(cut, key=lambda p: math.atan2(p[1], p[0]-.0065) % (2*math.pi))
    blade = [(x0, -w), (tip-.0035, -w), (tip, -.0008), (tip-.002, w*.55)]+top[::-1]+[(x0, w)]
    out.append(flat('key', [pts+blade[:0]+blade if False else pts[:]+[], ell(0, 0, .0030, .0030, 20)], .0021, m)); out.append(flat('key_blade', [[(x0-.004, -w)]+blade[1:]+[(x0-.004, w)]], .0020, m, .0002)); out[-1].location.z = .00002
    for z in (.00098, -.00098): g = flat('key_groove', [[(x0+.001, -.0013), (tip-.004, -.0013), (tip-.003, -.0004), (x0+.001, -.0004)]], .0002, dark, .00002, 0); g.location.z = z; out.append(g)
    if style == 2:
        h = flat('key_head', [ell(.0060, 0, .0175, .0135, 44, 2.8), ell(-.0010, 0, .0036, .0055, 24)], .0072, plast, .0016, 4); out.append(h); q = flat('key_badge', [ell(.0125, 0, .0042, .0042, 28)], .0006, nickel, .00015); q.location.z = .0037; out.append(q)
    return out
def bunch(n):
    R = random.Random(900+n); root = D.objects.new(f'钥匙_{n}', None); S.collection.objects.link(root); parts = []; lay = .0022
    ring = D.curves.new('split_ring', 'CURVE'); ring.dimensions = '3D'; ring.bevel_depth = .00085; ring.bevel_resolution = 3; ring.materials.append(nickel); s = ring.splines.new('POLY'); k = 90; s.points.add(k-1); rr = R.uniform(.0125, .0155)
    for i, q in enumerate(s.points): a = i/(k-1)*4*math.pi*.97; q.co = (rr*math.cos(a), rr*math.sin(a), .0010+.0017*i/k, 1)
    o = D.objects.new('split_ring', ring); S.collection.objects.link(o); parts.append(o); a = R.uniform(0, 6.28); kinds = [2]+[R.choice((0, 1, 0)) for _ in range(R.choice((2, 3, 3)))]
    for st in kinds:
        a += R.uniform(.45, .95); H = D.objects.new('k', None); S.collection.objects.link(H); H.parent = root; H.location = (rr*math.cos(a), rr*math.sin(a), lay); H.rotation_euler = (R.uniform(-.05, .05), R.uniform(.0, .06), a+R.uniform(-.35, .35)); lay += .0016 if st != 2 else .0040
        for p in one_key(R, st): p.parent = H
    a += R.uniform(1.0, 1.6); H = D.objects.new('k', None); S.collection.objects.link(H); H.parent = root; H.location = (rr*math.cos(a), rr*math.sin(a), .0058); H.rotation_euler = (0, .03, a+R.uniform(-.3, .3))
    if n % 2 == 0:
        b = flat('fob', [ell(.032, 0, .027, .0165, 60, 3.0)], .0108, plast, .0034, 5); b.parent = H; e = flat('fob_loop', [ell(.004, 0, .0065, .0050, 28), ell(.0005, 0, .0027, .0027, 18)], .004, plast, .0009, 3); e.parent = H
        for x_, y_, a_, b_ in ((.021, 0, .0055, .0085), (.034, 0, .0048, .0085), (.046, 0, .0042, .0060)): q = flat('fob_btn', [ell(x_, y_, a_, b_, 30, 2.6)], .0016, rubber, .0006, 3); q.parent = H; q.location.z = .0056
    else:
        lm = K.mat(f'tag_{n}', [(.13, .045, .022), (.10, .012, .012), (.045, .028, .018)][n % 3], .5, bump=.5, bump_scale=700); b = flat('tag', [[(-.004, -.006), (.004, -.0068), (.012, -.0125), (.050, -.0135), (.055, -.0110), (.057, 0), (.055, .0110), (.050, .0135), (.012, .0125), (.004, .0068), (-.004, .006)], ell(.0, 0, .0026, .0026, 18)], .0024, lm, .0006, 3); b.parent = H; q = flat('tag_rivet', [ell(.0095, 0, .0034, .0034, 24)], .0030, brass, .0008, 3); q.parent = H; q.location.z = .0004
    return root
def keys(n, k, t, src, p1, p2, spin, yaw):
    """render script"""
    root = bunch(n); bpy.context.view_layer.update(); b = Body([root], (0, 0, 0), FELT); b.z0 = .0002; [K.show_from(c, t) for c in family(root)]; a, p, e = V(src), V((*p1, FELT)), V((*p2, FELT)); fl = (a-p).length/5.0; ax = V((rnd.gauss(0, 1), rnd.gauss(0, 1), 0)).normalized()
    def fn(x):
        q = x-t
        if q < fl: u = q/fl; pos = a.lerp(p, u); h = pos.z-FELT+.24*u*(1-u); R = rot(ax, 2.6*(1-u)) @ rot(UP, yaw-spin*(1-u)*1.6)
        else: r = q-fl; w = 1-math.exp(-r*10); pos = p.lerp(e, w); h = .013*abs(math.sin(r*28))*math.exp(-r*15)*(r < .5); R = rot(ax, .20*math.sin(r*28)*math.exp(-r*15)*(r < .5)) @ rot(UP, yaw+spin*.35*w)
        return flatv(pos), h, R
    b.add(t, t+fl+.62, fn); reg(k, f'钥匙_{n}', b, 'mid'); K.sound(t+fl, '一串车钥匙甩在绒布上，哗啦一声滑开', root, 1.1); return t+fl

fist('D', .34, (-1.30, -2.48), 1.0)
over = knock_over('D_12', .48, .36); SLAMS.append((over, V((.5, -1.9, 0)), .7)); shove('D_9', 1.15, .30, .25)
fist('D', 2.02, (-1.30, -2.48), .8); fist('D', 2.42, (-1.29, -2.47), 1.0); fist('D', 2.86, (-1.27, -2.44), 1.75)
g7 = loose['D']['小杯_7']; topple(g7, 3.06, (.25, 1), .0165, 1.644, lambda q: V((-.085, -.010, 0))*(1-math.exp(-q*3.0))+V((.010*math.sin(q*9)*math.exp(-q*2.6), 0, 0))); spray('小杯_7', 'D', 3.16, 1.); K.sound(3.22, '小酒杯倒在绒布上，骨碌碌滚', GL['小杯_7'], .8)
gone(SLOSH['小杯_7'][0], 3.19)
keys(5, 'D', 3.38, (-.55, -1.35, 1.22), (-1.10, -2.10), (-1.155, -2.175), 3., .6); keys(4, 'D', 3.66, (-.45, -3.0, 1.2), (-1.00, -2.27), (-1.025, -2.215), -3., 2.6); shove('D_11', 3.60, .30, .1)
shove('C_7', 4.24, .34, -.18, 7); shove('C_8', 4.40, .24, .1)
keys(0, 'C', 4.66, (1.05, 1.05, 1.18), (1.60, .14), (1.655, .05), 4., 2.2); keys(1, 'C', 4.98, (1.75, 1.45, 1.2), (1.88, .17), (1.905, .085), -4., .4); keys(2, 'C', 5.24, (2.35, -.95, 1.15), (1.85, .0), (1.775, .035), 3.5, 3.6)
kb = keys(3, 'C', 5.46, (2.95, .75, 1.18), (2.24, .33), (2.135, .275), -3., 5.1)
for i in range(10, -1, -1):
    topple(loose['C'][f'霰弹_{i}'], kb+.03+(10-i)*.030, (0 if i == 0 else rnd.uniform(-.10, .10), 1 if i in (9, 6, 5, 2) else -1), .0106)
    kind[f'霰弹_{i}'] = 'small'
K.sound(kb+.05, '竖着的一排霰弹被撞倒，嗒嗒嗒嗒', D.objects['霰弹_5'], .9); fist('C', 6.06, (2.25, .02), .65); shove('C_6', 6.10, .34, .2)
s0 = loose['C'].pop('霰弹_0'); ROLL = 6.50
def roll(x): q = x-ROLL; u = min(1, q/1.05); s = .215*(1-(1-u)**1.7); s -= .014*math.sin(min(1, max(0, q-1.05)/.5)*math.pi); return V((-s, 0, 0)), 0, rot((0, 1, 0), -s/.0111)
s0.add(ROLL, ROLL+1.6, roll); K.sound(ROLL, '一颗霰弹在绒布上自己滚，咕噜噜', D.objects['霰弹_0'], .8, '周围忽然静了一秒'); K.sound(ROLL+1.05, '霰弹磕在桌子木边上，嗒', D.objects['霰弹_0'], .8)

SW = 7.74; LV = SW+.15; tb = loose['C'].pop('烟灰缸C'); tro = D.objects['烟灰缸_C']; tb.o = tb.o[:1]; r0 = tb.at(SW)[0]; c0 = flatv(tb.c+r0); vx, vy, vz = -1.05, -.10, .55; edge = V((1.50, .515, .0065)); fall_t = (vz+math.sqrt(vz*vz+2*9.81*(FELT+edge.z-.034)))/9.81; LAND = LV+fall_t; heap = [o for o in family(tro) if o.name.startswith('细节_烟头堆_C')]
def tray_path(x):
    """render script"""
    if x < LV: u = max(0, (x-SW)/(LV-SW))**1.7; return c0.lerp(flatv(edge), u), edge.z*K.smooth(u*2.2), I
    q = min(x, LAND)-LV; p = flatv(edge)+V((vx*q, vy*q, 0)); h = edge.z+vz*q-4.905*q*q; R = rot((-.10, .99, 0), -math.pi*min(1, q/fall_t)); h = max(-FELT, h)
    if x > LAND: r = x-LAND; h = -FELT+(.18*(r/.2)*(1-r/.2) if r < .2 else .04*((r-.2)/.1)*(1-(r-.2)/.1) if r < .3 else 0); w = 1-math.exp(-r*5); p = p+V((vx*.16*w, vy*.16*w, 0)); R = rot((1, .3, 0), .5*math.sin(r*21)*math.exp(-r*8)) @ rot((-.10, .99, 0), -math.pi) @ rot(UP, 1.6*w)
    return p, h, R
tb.add(SW, LAND+1.4, lambda x: (tray_path(x)[0]-c0, tray_path(x)[1], tray_path(x)[2]))
K.sound(SW, '黄铜烟灰缸被胳膊扫过绒布', tro, .8); K.sound(LAND, '黄铜烟灰缸扣在水磨石上，当啷', tro, 1.3); K.sound(LAND+.2, '烟灰缸弹起来又落下，嗡嗡打转', tro, .7); SLAMS.append((LAND, V((1.0, .4, 0)), .5))
stuff = []
for o in heap:
    mw = o.matrix_world.copy(); me = o.data; par = list(range(len(me.vertices)))
    def root_(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in me.edges: par[root_(e.vertices[0])] = root_(e.vertices[1])
    grp = {}; pf = {}
    for i in range(len(par)): grp.setdefault(root_(i), []).append(i)
    for p in me.polygons: pf.setdefault(root_(p.vertices[0]), []).append(p)
    big = [g for g in grp.values() if len(g) >= 30]; cen = [sum((me.vertices[i].co for i in g), V())/len(g) for g in big]; join = {}
    for g, c in zip(big, cen): join.setdefault(min(range(len(cen)), key=lambda q: ((cen[q]-c).length if (cen[q]-c).length < .013 else 9, q)), []).extend(g)
    for j, vs_ in list(join.items())[:26]:
        mp = {v: i for i, v in enumerate(vs_)}; F = [p for r in {root_(v) for v in vs_} for p in pf.get(r, [])]; q = D.meshes.new('butt'); q.from_pydata([mw @ me.vertices[v].co for v in vs_], [], [[mp[v] for v in p.vertices] for p in F]); [q.materials.append(m) for m in me.materials]; q.polygons.foreach_set('material_index', [p.material_index for p in F]); q.shade_smooth(); b = D.objects.new('butt', q); S.collection.objects.link(b)
        c = sum((v.co for v in q.vertices), V())/len(q.vertices); q.transform(Matrix.Translation(-c)); b.location = c+r0; stuff.append(b)
    gone(o, SW)
bpy.context.view_layer.update()
for o in stuff:
    P = cloud([o]); c = V(P.mean(0)); b = Body([o], c, FELT, P); b.z0 = max(0, b.z0); t0 = LV+.02+rnd.uniform(0, .07); hp, h1 = tray_path(t0)[0]-c0, tray_path(t0)[1]; v = V((vx*rnd.uniform(.5, 1.5), vy+rnd.gauss(0, .30), vz*.6+rnd.uniform(-.2, .8))); H0 = FELT+b.z0+h1; ft = (v.z+math.sqrt(v.z**2+2*9.81*H0))/9.81; ax = V((rnd.gauss(0, 1), rnd.gauss(0, 1), .3)).normalized(); sp = rnd.uniform(4, 11)
    def fn(x, t0=t0, hp=hp, h1=h1, v=v, ft=ft, ax=ax, sp=sp, b=b, c=c):
        if x < t0: p, h, _ = tray_path(x); return p-c0, h, I
        q = min(x-t0, ft); r = max(0, x-t0-ft); w = 1-math.exp(-r*8); h = max(-FELT-b.z0, h1+v.z*q-4.905*q*q)+.010*abs(math.sin(r*24))*math.exp(-r*12)*(0 < r < .4); return hp+flatv(v)*q+flatv(v)*.07*w, h, rot(ax, sp*q) if r == 0 else rot(UP, sp*ft*.3)
    b.add(SW, LAND+1.0, fn); K.show_from(o, SW)
if D.objects.get('细节_烟B'): gone(D.objects['细节_烟B'], SW+.1)
for o in family(D.objects['烟灰_C'])+family(D.objects['雪茄_1']):
    if o.type != 'EMPTY': gone(o, LV+.20)
for o in (D.objects['烟灰_C'], D.objects['雪茄_1']): b = Body([o], tb.c); b.z0 = 0; b.P = b.P[:1]*0; b.add(0, 0, lambda x: (r0*0, 0, I)); b.ev = list(tb.ev)
pk = loose['C'].pop('烟盒.002'); K.sound(SW+.54, '烟盒掉在地上，啪', D.objects['烟盒.002'], .5)
def packet(x):
    q = max(0, x-SW-.05); a = V((-.13, .02, 0))
    if q < .10: return a*(q/.1), .0065*K.smooth(q/.05), rot(UP, .5*q/.1)
    r = q-.10; ft = .385; u = min(r, ft)/ft; w = 1-math.exp(-max(0, r-ft)*7); return a+V((-.40*u-.07*w, .18*u+.03*w, 0)), .0065-(FELT+.0065)*u*u if u < 1 else -FELT, rot(UP, .5+.8*w) @ rot((0, 1, 0), -math.pi*u)
pk.add(SW+.05, SW+1.6, packet); n5 = '小杯_5'; jump(loose['C'][n5], SW+.07, .06, (.004, -.006), .3, .02, .20, .2); SLOSH[n5][1].append((SW+.07, .9, 1.)); spray(n5, 'C', SW+.08, .4); K.sound(SW+.08, '烟灰缸擦过小酒杯，杯子打转', GL[n5], .6)
fist('C', 7.56, (2.2, .55), .55); shove('C_5', 8.05, .32, -.2)

shove('Paul_4', 8.70, .22, -.1); fist('P', HP[0][0], (.55, 3.80), .6); shove('Paul_3', 9.75, .24, .15); fist('P', HP[1][0], (.55, 3.82), .8); fist('P', HP[2][0], (.55, 3.80), .6)
for k, L in loose.items():
    for n, b in L.items():
        for t_, p_ in TJ[k]: b.add(t_, t_+.53, lambda x, t_=t_, p_=p_: (O3, .0040*p_*abs(math.sin((x-t_)*30))*math.exp(-(x-t_)*11)*(x-t_ < .52), I))
for b in Body.ALL: b.bake()
for n, (q, H) in SLOSH.items():
    if not q: continue
    for f in range(1, N+2):
        t = (f-1)/K.FPS; sx = sy = 0
        for h, a, d in H:
            if t > h: e = a*math.exp(-2.4*(t-h))*math.sin(31*(t-h)); sx += e*math.cos(d+1.3*(t-h)); sy += e*math.sin(d+1.3*(t-h))
        for s, v in (('sx', sx), ('sy', sy)): s = q.data.shape_keys.key_blocks[s]; s.value = max(-1, min(1, v)); s.keyframe_insert('value', frame=f)
FE = D.objects['牌桌_C_绒布'].dimensions.x/2; RIM = .725; WE = max(max(abs((o.matrix_world @ v.co)[i]-TAB['C'][i]) for v in o.data.vertices for i in (0, 1)) for o in D.objects if o.name.startswith('牌桌_C_木边') and o.type == 'MESH')+.004; print('TABLE half', FE, WE)
dropm = TB.m_liquor(); dme = D.meshes.new('drop'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); bm.to_mesh(dme); bm.free(); dme.shade_smooth(); dme.materials.append(dropm)
for t0, p, v, r in DROPS:
    o = D.objects.new('酒滴', dme); S.collection.objects.link(o); K.show_from(o, t0); k = min(TAB, key=lambda k: (TAB[k]-p).length); off_ = lambda q: max(abs(p.x+v.x*q-TAB[k].x), abs(p.y+v.y*q-TAB[k].y))
    q1 = (v.z+math.sqrt(v.z**2+2*9.81*(p.z-FELT)))/9.81; q2 = (v.z+math.sqrt(v.z**2+2*9.81*p.z))/9.81; e_ = off_(q1); fl, zf = (q1, FELT) if e_ < FE else ((v.z+math.sqrt(v.z**2+2*9.81*(p.z-RIM)))/9.81, RIM) if e_ < WE else (q2, 0.)
    for j in range(int(fl*K.FPS)+3):
        q = min(j/K.FPS, fl); land = j/K.FPS >= fl; s = r*(1.5 if land else 1); o.scale = (s, s, r*.38 if land else r*(1+.25*math.sin(q*60))); o.location = p+v*q-UP*4.905*q*q
        if land: o.location.z = zf+r*.30
        o.keyframe_insert('location', frame=int(K.fr(t0))+j); o.keyframe_insert('scale', frame=int(K.fr(t0))+j)
K.sound(2.95, '酒点子溅在绒布上，细细几声', tables['D'], .4)
def bead(name, loc, r, m, t, dur):
    """render script"""
    n, nr = 48, 8; q = rnd.random()*9; R = [r*(1+.34*noise.noise((math.cos(i*TAU/n)*1.3, math.sin(i*TAU/n)*1.3, q))) for i in range(n)]; vs = [(0, 0, .0010)]+[(R[i]*k/nr*math.cos(i*TAU/n), R[i]*k/nr*math.sin(i*TAU/n), .0010*(1-(k/nr)**6)+.00015*noise.noise((k*.6, math.cos(i*TAU/n)*2, q))) for k in range(1, nr+1) for i in range(n)]; at = lambda k, i: 1+(k-1)*n+i % n
    me = D.meshes.new(name); me.from_pydata(vs, [], [(0, at(1, i), at(1, i+1)) for i in range(n)]+[(at(k, i), at(k+1, i), at(k+1, i+1), at(k, i+1)) for k in range(1, nr) for i in range(n)]); me.shade_smooth(); me.materials.append(m); o = D.objects.new(name, me); S.collection.objects.link(o); o.location = (*loc, FELT+.0006); K.show_from(o, t); K.key(o, 'scale', t, (.08, .08, .4)); K.key(o, 'scale', t+dur, (1, 1, 1))
bead('洒酒_D', (-.985, -1.862), .024, K.mat('soaked', (.007, .020, .012), .10, coat=.3), 3.20, .6)

for n in ('D', 'C', 'Paul'): TB.felt_top(n)
for o in [o for o in D.objects if o.name.startswith('细节_绒毛_') and o.name[-1] in 'DCP']: off(o)
fur = {'D': TB.felt_fur((-1.05, -2.09), .24, 120000, seed=5), 'C': TB.felt_fur((1.74, .16), .25, 130000, seed=6), 'P': TB.felt_fur((.24, 3.25), .17, 80000, clear=[(.23, 3.26, .058)], seed=8)}
TB.crumbs((-1.08, -2.12), .20, 170, 5); TB.crumbs((1.74, .16), .20, 190, 7); TB.crumbs((.30, 3.24), .15, 90, 9)
for k, o in [(k, o) for k, o in fur.items()]+list(tables.items()):
    z = o.location.z
    for t_, p_ in TJ[k]:
        for f in range(int(K.fr(t_)), int(K.fr(t_+.55))+1): o.location.z = z+table_jump(k, (f-1)/K.FPS); o.keyframe_insert('location', frame=f)

def mesh(name, v, f, m, loc=(0, 0, 0), bevel=0, smooth=False):
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); o = D.objects.new(name, me); S.collection.objects.link(o); o.location = loc
    if bevel: q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 3
    if smooth: me.shade_smooth()
    return o
def box(name, c, s, m, bevel=.002): x, y, z = (q/2 for q in s); return mesh(name, [(a*x, b*y, d*z) for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, c, bevel)
def tube(name, P, r, m):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new('NURBS'); s.points.add(len(P)-1); s.use_endpoint_u = True; s.resolution_u = 8
    for q, p in zip(s.points, P): q.co = (*p, 1)
    c.materials.append(m); o = D.objects.new(name, c); S.collection.objects.link(o); return o
def disk(name, c, r, h, m): o = TB.lathe(name, [(.00001, h), (r*.8, h), (r, h*.6), (r, 0)], m, 28); o.location = c; o.rotation_euler = (math.pi/2, 0, 0); return o
X, Z, Y = .345, 1.50, 5.598; HX = X-.150
def print_image():
    """render script"""
    pw, ph = 1560, 1080; x, z = np.meshgrid(np.linspace(-.65, .65, pw), np.linspace(-.45, .45, ph)); rb = lambda cx, cz, w, h, r: np.hypot(np.maximum(abs(x-cx)-w+r, 0), np.maximum(abs(z-cz)-h+r, 0))+np.minimum(np.maximum(abs(x-cx)-w+r, abs(z-cz)-h+r), 0)-r
    R = np.random.default_rng(12)
    def nz(cell):
        g = R.random((int(ph/cell)+3, int(pw/cell)+3)); a, b = np.arange(ph)/cell, np.arange(pw)/cell; i, j = a.astype(int), b.astype(int); u, v = (a-i)[:, None], (b-j)[None]; u, v = u*u*(3-2*u), v*v*(3-2*v); return (g[i][:, j]*(1-u)+g[i+1][:, j]*u)*(1-v)+(g[i][:, j+1]*(1-u)+g[i+1][:, j+1]*u)*v
    n1 = nz(220)*.5+nz(90)*.3+nz(34)*.2; n2 = nz(12)*.5+nz(5)*.5; n3 = nz(3); hx = HX-X
    body = np.minimum(rb(0, 0, .094, .235, .022), rb(0, -.20, .100, .040, .010)); hand = np.minimum.reduce([rb(hx, .118, .031, .034, .024), rb(hx, -.092, .031, .034, .024), rb(hx-.006, .012, .0155, .110, .014)]); d = np.minimum(body, hand)+(n2-.5)*.0022
    s = lambda a, b, q: (lambda t: t*t*(3-2*t))(np.clip((q-a)/(b-a), 0, 1)); out = s(-.0012, .0022, d); far = np.clip(1-np.hypot(x*1.0, z*1.25)/.62, 0, 1)
    smoke = np.array([.150, .085, .030]); clean = np.array([.56, .50, .385]); col = clean[None, None]*(1-.13*n1-.07*n2)[..., None]*(1-out[..., None])+smoke[None, None]*(.75+.55*n1+.18*n2)[..., None]*out[..., None]
    al = (1-out)*.93+out*np.clip(far*1.9, 0, 1)*(.72+.22*n1); line = np.exp(-((d-.0010)/.0016)**2)*(.35+.65*s(.35, .65, n1))*(.55+.45*s(-.1, .22, z)); col = col*(1-.80*line[..., None]); al = np.maximum(al, line*.9)
    drip = np.exp(-((x-.071-.002*np.sin(z*60))/.0024)**2)*(z < .115)*np.clip(1-(.115-z)/.20, 0, 1)*.6+np.exp(-((x+.071)/.0020)**2)*(z < -.115)*np.clip(1-(-.115-z)/.09, 0, 1)*.5; col = col*(1-drip[..., None])+np.array([.16, .055, .016])*drip[..., None]
    chipd = s(.70, .74, nz(17)*.75+n3*.25)*(1-out)*.45; col = col*(1-chipd[..., None]*.45); px = np.dstack([np.clip(col, 0, 1)**(1/2.2), np.clip(al, 0, 1)]).astype(np.float32); im = D.images.new('phone_print', pw, ph, alpha=True); im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im
m = K.mat('phone_print', (.5, .45, .35), .82); nt = m.node_tree; b_ = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = print_image(); tx.extension = 'EXTEND'; nt.links.new(tx.outputs[0], b_.inputs['Base Color']); nt.links.new(tx.outputs[1], b_.inputs['Alpha'])
pr_ = mesh('hook_print', [(-.65, 0, -.45), (.65, 0, -.45), (.65, 0, .45), (-.65, 0, .45)], [(0, 1, 2, 3)], m, (X, Y-.0012, Z)); uv = pr_.data.uv_layers.new()
for l, q in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = q
steel = K.mat('hook_steel', (.42, .40, .37), .30, 1., bump=.12, bump_scale=140); black = K.mat('hook_plate', (.13, .125, .115), .42, .85, bump=.15, bump_scale=90); hole = K.mat('hook_hole', (.004, .004, .004), .9); brass = K.mat('hook_lug', (.55, .40, .17), .3, 1.)
box('hook_plate', (X, Y-.004, Z+.115), (.112, .004, .090), black, .0012)
for sx in (-1, 1): disk('hook_keyhole', (X+sx*.026, Y-.0062, Z+.120), .0075, .0003, hole); box('hook_keyslot', (X+sx*.026, Y-.0063, Z+.133), (.0065, .0004, .020), hole, 0)
for sx, sz in ((-1, -.033), (1, -.033), (-1, .033), (1, .033)): disk('hook_screw', (X+sx*.046, Y-.006, Z+.115+sz), .0052, .0032, steel) if (sx, sz) != (1, .033) else disk('hook_hole', (X+.046, Y-.0062, Z+.148), .0030, .0003, hole)
for sx, sz in ((-.071, -.115), (.071, -.115)): disk('hook_hole', (X+sx, Y-.0014, Z+sz), .0048, .0002, hole)
box('hook_foot', (HX, Y-.005, Z+.075), (.030, .007, .060), steel, .002); tube('hook_bar', [(HX, Y-.006, Z+.070), (HX, Y-.030, Z+.068), (HX, Y-.046, Z+.070)], .0058, steel)
for sx in (-1, 1): tube('hook_arm', [(HX, Y-.046, Z+.070), (HX+sx*.014, Y-.048, Z+.069), (HX+sx*.025, Y-.052, Z+.072), (HX+sx*.028, Y-.064, Z+.082), (HX+sx*.029, Y-.068, Z+.100)], .0050, steel); q = D.objects.new('hook_tip', dme); S.collection.objects.link(q); q.data = dme.copy(); q.data.materials[0] = steel; q.scale = (.0062,)*3; q.location = (HX+sx*.029, Y-.068, Z+.100)
rubber = K.mat('hook_rubber', (.018, .017, .016), .6); sheath = K.mat('hook_sheath', (.20, .19, .17), .55); disk('hook_grommet', (X, Y-.0012, Z-.045), .0135, .006, rubber); disk('hook_grommet_in', (X, Y-.0070, Z-.045), .0085, .0004, hole)
W_ = [tube('hook_wire', [(X, Y-.002, Z-.045), (X+.001, Y-.030, Z-.047), (X+.004, Y-.040, Z-.072), (X+.004, Y-.034, Z-.110)], .0062, sheath)]
for dx, ln, m_ in ((-.021, .070, K.mat('wire_r', (.34, .028, .018), .45)), (.004, .096, K.mat('wire_g', (.025, .13, .05), .45)), (.029, .060, K.mat('wire_y', (.48, .33, .04), .45))):
    e = V((X+.004+dx, Y-.040, Z-.110-ln)); W_.append(tube('hook_wire', [(X+.004+dx*.08, Y-.034, Z-.106), (X+.004+dx*.3, Y-.034, Z-.125), (X+.004+dx*1.15, Y-.044, Z-.110-ln*.6), tuple(e)], .0019, m_))
    W_.append(tube('hook_lug', [tuple(e+V((0, 0, .003))), tuple(e-V((0, 0, .008)))], .0030, brass))
    for sx in (-1, 1): W_.append(tube('hook_lug', [tuple(e-V((0, 0, .007))), tuple(e+V((sx*.0042, 0, -.011))), tuple(e+V((sx*.0040, 0, -.020)))], .0013, brass))
piv = V((X, Y-.004, Z-.045))
for w in W_:
    for f in range(1, N+2, 2): t = (f-1)/K.FPS; a = .02*math.sin(t*2.1)+sum(.06*p*math.sin(9*(t-h))*math.exp(-1.4*(t-h)) for h, _, p in SLAMS if t > h); R = Matrix.Rotation(a, 3, 'Y'); w.rotation_euler = (0, a, 0); w.location = piv-R @ piv; w.keyframe_insert('location', frame=f); w.keyframe_insert('rotation_euler', frame=f)
pencil = K.mat('pencil', (.035, .033, .034), .55); fnt = D.fonts.load(os.path.join(os.path.dirname(os.path.dirname(HERE)), 'fonts', 'LXGWWenKaiTC-Regular.ttf'), check_existing=True); hr_ = random.Random(55)
def pencilled(txt, x, z, size, tilt, strike=False):
    """render script"""
    for ch in txt:
        w = size*(.34 if ch in '-1. ' else .54)
        if ch != ' ': c = D.curves.new('pencil', 'FONT'); c.body = ch; c.font = fnt; c.size = size*hr_.uniform(.92, 1.10); c.shear = .18; c.materials.append(pencil); o = D.objects.new('hook_pencil', c); S.collection.objects.link(o); o.location = (x, Y-.0018, z+hr_.uniform(-.05, .05)*size); o.rotation_euler = (math.pi/2, -tilt+hr_.uniform(-.06, .06), 0)
        x += w*hr_.uniform(.94, 1.06); z += w*math.tan(tilt)
    return x, z
for txt, x, z, sz, tl, st in (('555-0142', .142, .150, .050, .07, 0), ('Vinnie 555-0187', .135, .066, .034, -.03, 1), ('555-0119', .150, -.012, .044, .10, 0), ('Sal  555-0163', .138, -.082, .032, .02, 0)):
    x1, z1 = pencilled(txt, X+x, Z+z, sz, tl)
    if st: tube('hook_pencil', [(X+x-.008, Y-.0019, Z+z+.010), ((X+x+x1)/2, Y-.0019, (Z+z+z1)/2+.018), (x1, Y-.0019, z1+.008)], .0008, pencil); tube('hook_pencil', [(x1+.004, Y-.0019, z1+.016), ((X+x+x1)/2, Y-.0019, (Z+z+z1)/2+.009), (X+x+.05, Y-.0019, Z+z+.016)], .0007, pencil)

def wobble(t): return max(.1, 1+sum(-.55*min(1, p)*math.exp(-((t-h)/.045)**2)+.4*p*math.exp(-((t-h-.12)/.05)**2) for h, _, p in SLAMS if t > h))
K.mood(T, level=.010, wobble=wobble)
before = set(D.objects); bpy.ops.import_scene.gltf(filepath=HERE+'/lamp/hanging_industrial_lamp.gltf'); src = next(o for o in D.objects if o not in before and o.type == 'MESH')
src.matrix_world = Matrix.Identity(4)
for o in [o for o in D.objects if o not in before and o != src]: D.objects.remove(o)
src.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 5; low = min(v.co.z for v in src.data.vertices); SC = .74; W0 = 3.13
def swing(t, i): a = .035+.245*K.smooth((t-.34)/.5)*(.86+.14*math.cos(.9*t+i)); return a*math.sin(W0*(t-.34)+(0, .4, -.36)[i]), .055*math.sin(W0*1.03*t+1.3+i)
for i, (k, x, y, u, en) in enumerate((('D', -1.55, -1.93, (.15, 1), 78), ('C', 2.08, .46, (-.72, .69), 78), ('P', .20, 3.80, (1, .25), 52))):
    L = D.objects.new('吊灯_'+k, None); S.collection.objects.link(L); L.location = (x, y, 2.452); L.rotation_mode = 'QUATERNION'; q = src.copy(); S.collection.objects.link(q); q.parent = L; q.scale = (SC,)*3; q.rotation_euler.z = i*1.9
    s = K.light('SPOT', (0, 0, 0), en, (1, .70, .40), .030, None, '吊灯光_'+k, 86); s.data.spot_blend = .30; s.parent = L; s.location = (0, 0, low*SC-.015); u = V((*u, 0)).normalized(); w_ = V((-u.y, u.x, 0)); A1, A2 = V((0, 0, -1)).cross(u), V((0, 0, -1)).cross(w_)
    for f in range(0, N+2):
        a, b_ = swing((f-1)/K.FPS, i); L.rotation_quaternion = rot(A1, a) @ rot(A2, b_); L.keyframe_insert('rotation_quaternion', frame=f)
D.objects.remove(src)
K.light('SPOT', (1.10, 4.95, 2.12), 34, (1, .76, .48), .03, (.40, 5.6, 1.47), '吊灯光_挂钩', 50)
for j in range(12): K.sound(.6+j*1.004, '吊灯链子吱呀一声，荡到头', D.objects['吊灯_'+('D' if j < 4 else 'C' if j < 8 else 'P')], .25)

K.sound(10.6, '杯碟轻轻打颤，瓷碰瓷', cup, .6); K.sound(11.6, '杯碟打颤，越来越近', cup, .9)

OCT = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; OF = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
def seed(name, r, m): me = D.meshes.new(name); me.from_pydata([tuple(c*r for c in v) for v in OCT], [], OF); me.materials.append(m); return me
lint, ash = seed('lint', .0007, K.mat('lint', (.62, .58, .50), 1.)), seed('ash', .0016, K.mat('ashbit', (.36, .35, .34), 1.))
def floaters(me, n, t0, p, sp, v0, life, sink, size):
    for i in range(n):
        o = D.objects.new(me.name, me); S.collection.objects.link(o); a = t0+rnd.uniform(0, .08); q = p+V((rnd.gauss(0, sp), rnd.gauss(0, sp), 0)); v = V((v0[0]*rnd.uniform(.3, 1.3)+rnd.gauss(0, .16), v0[1]+rnd.gauss(0, .16), v0[2]*rnd.uniform(.2, 1.3))); s = rnd.uniform(*size); o.scale = (s, s*rnd.uniform(.5, 1), s*.4); K.show_from(o, a); vt = rnd.uniform(*sink)
        for f in range(int(K.fr(a)), min(N, int(K.fr(a+life)))+1, 2):
            x = max(0, (f-1)/K.FPS-a); e = (1-math.exp(-7*x))/7; o.location = (q.x+v.x*e+.015*math.sin(x*3+i), q.y+v.y*e+.015*math.cos(x*2.3+i), max(.003, q.z+v.z*e-vt*max(0, x-e))); o.rotation_euler = (x*3+i, x*2, 0); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=int(K.fr(a+life))+1)
for h, p, w in SLAMS:
    if p.z > .5: floaters(lint, int(26*w), h, p+V((0, .06, .004)), .13, (0, 0, .9), 1.6, (.01, .06), (.4, 1.3))
floaters(ash, 130, LV+.05, edge, .03, (vx*1.6, vy, .7), 2.2, (.10, .7), (.2, 1.1))
for t, n in ((0., '街风灌进来，大门合页吱一声'), (1.3, '大门自己合上，闷响，门玻璃一震')): K.sound(t, n, D.objects['DOOR_pivot'], .7)
for t in (.2, 2.0, 4.6, 7.8, 9.0): K.sound(t, '十几个男人同时吼，听不清字，英语夹西西里话', None, .8)

hook = (X+.06, Y, Z-.02); eye = (.232, 3.262, .748)
cam = K.camera(T, [
 (0, (.30, -2.56, .955), (-1.02, -2.06, .775), 64, -2), (.6, (.12, -2.56, .92), (-1.02, -2.06, .765), 64, 0), (1.3, (-.28, -2.53, .885), (-1.03, -2.06, .755), 70, 1), (2.0, (-.47, -2.45, .866), (-1.05, -2.055, .752), 74, 0),
 (2.9, (-.53, -2.35, .862), (-1.05, -2.055, .752), 72, -1), (3.6, (-.51, -2.20, .868), (-1.07, -2.13, .742), 72, 1), (4.12, (-.22, -1.86, .885), (-.52, -1.18, .80), 68, 3), (4.62, (.46, -1.02, .90), (1.12, .16, .79), 62, 2),
 (5.0, (1.14, -.36, .885), (1.74, .12, .742), 60, 0), (5.9, (1.21, -.31, .876), (1.79, .135, .738), 62, -1), (6.6, (1.20, -.19, .864), (1.74, .20, .738), 70, 0), (7.4, (1.14, -.04, .855), (1.60, .275, .738), 76, 1), (7.8, (1.09, .01, .862), (1.58, .42, .735), 68, 0),
 (8.15, (1.04, .03, .885), (1.38, .46, .66), 64, -3), (8.6, (1.05, .30, .925), (1.12, 1.30, .74), 60, -3), (9.0, (.97, .98, .955), (.62, 3.2, 1.14), 64, 1), (9.45, (.84, 1.50, .965), hook, 96, 0), (10.4, (.68, 1.92, .985), (.35, 5.4, 1.48), 100, 0),
 (10.85, (.49, 2.26, 1.01), (.27, 3.42, .80), 74, -2), (11.15, (.42, 2.48, 1.03), (.236, 3.24, .742), 70, -2), (11.75, (.32, 2.76, 1.055), (.232, 3.250, .750), 66, -1), (12.5, (.240, 3.115, 1.012), (.232, 3.262, .755), 58, 0)],
 hand=.55, seed=4, shake=[(h, .20*p) for h, _, p in SLAMS])
E_L, E_Q = V((.24001, 3.11475, 1.01102)), Quaternion((.965653, .258418, .006974, .026182))
for f in range(int(K.fr(11.2)), N+2):
    S.frame_set(f); w = K.smooth(((f-1)/K.FPS-11.2)/(END-1/K.FPS-11.2)); cam.location = cam.location.lerp(E_L, w); q = cam.rotation_quaternion.copy(); e = E_Q.copy(); e = -e if q.dot(e) < 0 else e; cam.rotation_quaternion = q.slerp(e, w); cam.data.lens = K.lerp(cam.data.lens, 58, w); cam.data.keyframe_insert('lens', frame=f); cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
look.wear(.6, skip=('白瓷', '近', '毛', 'glass', 'soaked', 'pencil', 'phone_print', 'hook_', 'wire_', 'key_', 'coffee', 'tide', 'china', 'silver', '酒', '钥匙')); F = lambda t: int(K.fr(t))
look.camera(cam, focus=[(1, (-1.0, -2.04, .75)), (F(3.2), (-1.03, -2.05, .745)), (F(3.55), (-1.12, -2.17, .73)), (F(4.3), (.62, .40, .75)), (F(4.75), (1.70, .07, .725)), (F(5.6), (1.80, .08, .725)), (F(6.0), (1.86, .20, .73)), (F(6.5), (1.78, .24, .73)), (F(7.5), (1.57, .24, .73)), (F(7.85), (1.55, .49, .735)), (F(8.2), (1.32, .44, .66)), (F(8.9), (.80, 3.4, 1.0)), (F(9.35), hook), (F(10.4), hook), (F(10.95), eye), (N, eye)], depth=.075, frames=(1, N))
for f in range(int(K.fr(11)), N+1): S.frame_set(f); d_ = cam.data.dof; d_.aperture_fstop = K.lerp(d_.aperture_fstop, 22, K.smooth(((f-1)/K.FPS-11)/1.4)); d_.keyframe_insert('aperture_fstop', frame=f)
S.frame_set(1); look.lowkey(key=['吊灯光_'], fill=.03)
K.finish()
