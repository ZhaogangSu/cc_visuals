"""render script"""
import bpy, sys, math
import numpy as np
D = bpy.data
OUT = sys.argv[sys.argv.index('--')+1]
assert 'WEAR_坐标' not in D.node_groups, '这个文件已经磨旧过了，请从没磨旧的那份开始'

class G:
    def __init__(s, nt): s.nt = nt; s.N = nt.nodes; s.L = nt.links
    def put(s, sock, v):
        if v is None: return
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        elif hasattr(v, '__len__') and hasattr(sock.default_value, '__len__') and len(sock.default_value) == 4 and len(v) == 3: sock.default_value = (*v, 1)
        else: sock.default_value = v
    def m(s, op, a, b=None, c=None, clamp=False):
        n = s.N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)): s.put(n.inputs[i], v)
        return n.outputs[0]
    def add(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('ADD', r, x)
        return r
    def mul(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('MULTIPLY', r, x)
        return r
    def max(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('MAXIMUM', r, x)
        return r
    def sat(s, a): return s.m('ADD', a, 0.0, clamp=True)
    def inv(s, a): return s.m('SUBTRACT', 1.0, a, clamp=True)
    def rng(s, v, a, b, c=0.0, d=1.0, smooth=True):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
        if a > b: a, b, c, d = b, a, d, c
        for i, x in zip(range(5), (v, a, b, c, d)): s.put(n.inputs[i], x)
        return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def lerp(s, f, a, b):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'FLOAT'; n.clamp_factor = True
        s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return n.outputs[0]
    def vm(s, op, a, b=None):
        n = s.N.new('ShaderNodeVectorMath'); n.operation = op; s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        return n.outputs['Value' if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else 'Vector']
    def xyz(s, v): n = s.N.new('ShaderNodeSeparateXYZ'); s.put(n.inputs[0], v); return n.outputs[0], n.outputs[1], n.outputs[2]
    def vec(s, x, y, z=0.0):
        n = s.N.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)): s.put(n.inputs[i], v)
        return n.outputs[0]
    def noise(s, v, scale, detail=3, rough=.6, stretch=None):
        if stretch: v = s.vm('MULTIPLY', v, stretch)
        n = s.N.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        return n.outputs[0]
    def voro(s, v, scale, stretch=None, feature='F1'):
        if stretch: v = s.vm('MULTIPLY', v, stretch)
        n = s.N.new('ShaderNodeTexVoronoi'); n.feature = feature; s.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = scale
        return n
    def dots(s, v, scale, dens, stretch=None, size=.55):
        """render script"""
        n = s.voro(v, scale, stretch); r = s.xyz(n.outputs['Color'])[0]
        lim = s.mul(s.m('SUBTRACT', r, s.inv(dens)), size)
        return s.m('MULTIPLY', s.m('SUBTRACT', lim, n.outputs['Distance']), 14.0, clamp=True)
    def bump(s, h, dist, strength, normal=None):
        n = s.N.new('ShaderNodeBump'); s.put(n.inputs['Height'], h); n.inputs['Distance'].default_value = dist; n.inputs['Strength'].default_value = strength
        if normal: s.put(n.inputs['Normal'], normal)
        return n.outputs[0]
    def group(s, name): n = s.N.new('ShaderNodeGroup'); n.node_tree = D.node_groups[name]; return n
    def P(s): return s.group('WEAR_坐标').outputs[0]
    def nz(s): return s.xyz(s.N.new('ShaderNodeNewGeometry').outputs['Normal'])[2]

def newgroup(name, outs):
    g = D.node_groups.new(name, 'ShaderNodeTree')
    for n, t in outs: g.interface.new_socket(n, in_out='OUTPUT', socket_type=t)
    o = g.nodes.new('NodeGroupOutput'); return G(g), o

F = 'NodeSocketFloat'
g, o = newgroup('WEAR_坐标', [('P', 'NodeSocketVector')])
oi = g.N.new('ShaderNodeObjectInfo'); tc = g.N.new('ShaderNodeTexCoord')
off = g.vm('MULTIPLY', g.vm('SUBTRACT', oi.outputs['Color'], (1, 1, 1)), (4, 4, 4))
g.put(o.inputs[0], g.vm('ADD', tc.outputs['Object'], off))

g, o = newgroup('WEAR_路泥', [('膜', F), ('泥', F), ('盐', F)])
p = g.P(); x, y, z = g.xyz(p)
n1 = g.noise(p, 3.6, 4, .62); e = g.mul(g.m('SUBTRACT', n1, .5), .62)
st = g.noise(p, 9, 4, .65, (1, 1, .16)); st = g.rng(st, .36, .62)
air = g.noise(p, 7, 3, .6, (.6, .22, 2.2)); air = g.rng(air, .35, .65)
low = g.rng(g.add(z, e), .86, .30)
def wheel(cy): return g.vm('DISTANCE', g.vec(0, g.mul(y, .82), z), (0, cy*.82, .36))
arch = g.rng(g.add(g.m('MINIMUM', wheel(-1.60), wheel(1.50)), g.mul(e, .55)), .66, .36)
rear = g.mul(g.rng(y, 2.05, 2.58), g.rng(g.add(z, e), 1.18, .60, .22, 1.0))
where = g.sat(g.add(g.mul(low, .62), g.mul(arch, .75), g.mul(rear, .62)))
tex = g.add(.30, g.mul(st, .42), g.mul(air, .38))
film = g.sat(g.add(g.mul(where, tex), .035))
g.put(o.inputs[0], film)
wp = g.vm('ADD', p, g.vm('MULTIPLY', g.vec(n1, g.noise(p, 31, 2), g.noise(p, 23, 2)), (.02, .034, .034)))
clump = g.rng(g.noise(p, 13, 3, .65), .42, .66, .12, 1.0)
d1 = g.dots(wp, 78, g.mul(clump, g.sat(g.add(g.mul(where, .50), g.mul(arch, .15)))), (1, .55, 1))
d2 = g.dots(wp, 210, g.sat(g.add(.03, g.mul(where, .62))), (1, .7, 1))
g.put(o.inputs[1], g.max(d1, g.mul(d2, .8)))
sn = g.noise(p, 5.5, 6, .68); band = g.m('SUBTRACT', 1.0, g.mul(g.m('ABSOLUTE', g.m('SUBTRACT', sn, .52)), 24.0), clamp=True)
g.put(o.inputs[2], g.sat(g.mul(where, g.add(g.mul(band, .75), g.mul(g.rng(g.noise(p, 60, 3, .7), .5, .72), .55)))))

FILM = (.205, .19, .168); MUD = (.062, .053, .043); SALT = (.52, .51, .49)

rs = np.random.RandomState(31)
def blur(a, r):
    k = np.exp(-np.linspace(-2, 2, 2*r+1)**2); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), ax, a)
    return a
def finger(a, cx, cy, w, l, ang, amp, ridge=2.6):
    H, W = a.shape; R = int(max(w, l)*1.4)+2
    y0, y1, x0, x1 = max(0, int(cy)-R), min(H, int(cy)+R), max(0, int(cx)-R), min(W, int(cx)+R)
    if y1 <= y0 or x1 <= x0: return
    Y, X = np.mgrid[y0:y1, x0:x1].astype('f'); dx, dy = X-cx, Y-cy; c, s = math.cos(ang), math.sin(ang)
    u = (c*dx+s*dy)/w; v = (-s*dx+c*dy)/l; r = np.sqrt(u*u+v*v)
    m = np.clip((1-r)*4, 0, 1)*(.55+.45*np.sin(2*math.pi*np.sqrt((u*w)**2+(v*l*.7+l*.25)**2)/ridge+1.3*u))
    m *= .55+.45*rs.rand(*m.shape); a[y0:y1, x0:x1] = np.maximum(a[y0:y1, x0:x1], amp*m)
def swipe(a, pts, w, amp):
    H, W = a.shape; Y, X = np.mgrid[0:H, 0:W].astype('f'); P = np.array(pts, 'f'); L = np.linalg.norm(P[1]-P[0]); d = (P[1]-P[0])/L
    t = (X-P[0][0])*d[0]+(Y-P[0][1])*d[1]; q = -(X-P[0][0])*d[1]+(Y-P[0][1])*d[0]+w*.35*np.sin(t/L*2.4)
    hair = np.interp(q, np.linspace(-w*1.5, w*1.5, 90), .35+.65*rs.rand(90))
    m = np.clip((w-np.abs(q))/(w*.35), 0, 1)*np.clip(t/(L*.08), 0, 1)*np.clip((L-t)/(L*.5), 0, 1)*hair
    np.maximum(a, amp*m, out=a)
def image(name, r, gch):
    H, W = r.shape; im = D.images.new(name, W, H, alpha=False, is_data=True); px = np.ones((H, W, 4), 'f')
    px[..., 0] = np.clip(r, 0, 1); px[..., 1] = np.clip(gch, 0, 1); px[..., 2] = 0
    im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack(); return im
W, H = 1536, 512; wipe = np.zeros((H, W), 'f'); prints = np.zeros((H, W), 'f')
for pts, w, amp in (([(930, 330), (1330, 250)], 34, .95), ([(980, 250), (1240, 205)], 24, .7), ([(300, 300), (640, 390)], 40, .8), ([(690, 160), (850, 130)], 18, .8), ([(180, 210), (330, 160)], 15, .7)): swipe(wipe, pts, w, amp)
for bx, by, an in ((880, 300, .2), (610, 250, -.3), (1180, 390, .1), (420, 200, .5), (740, 380, -.1), (1300, 150, -.4), (230, 380, .4)):
    for k in range(rs.randint(2, 5)): finger(prints, bx+k*21+rs.randint(-3, 4), by+abs(k-1.5)*9+rs.randint(-4, 5), 7.5, 11, an+rs.uniform(-.2, .2), rs.uniform(.6, 1))
SMUDGE = image('wear_dash.png', wipe, prints)
W, H = 1024, 232; a = np.zeros((H, W), 'f')
finger(a, 322, 120, 34, 47, .5, 1.0, 5.2)
b = np.zeros((H, W), 'f'); swipe(b, [(318, 122), (560, 84)], 22, .55); swipe(b, [(700, 24), (980, 38)], 13, .35)
finger(b, 905, 205, 28, 38, -.3, .5, 5.2)
MIRR = image('wear_mirror.png', np.maximum(a, b), a)

def tex(g, im, vec):
    n = g.N.new('ShaderNodeTexImage'); n.image = im; n.extension = 'CLIP'; g.put(n.inputs[0], vec)
    s = g.N.new('ShaderNodeSeparateColor'); g.L.new(n.outputs[0], s.inputs[0]); return s.outputs[0], s.outputs[1]

def M(name): m = D.materials[name]; return G(m.node_tree), m.node_tree.nodes.get('Principled BSDF')
def src(sock): return sock.links[0].from_socket if sock.is_linked else (tuple(sock.default_value) if hasattr(sock.default_value, '__len__') else sock.default_value)
def prune(nt):
    """render script"""
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']; keep = set(); todo = list(out)
    while todo:
        n = todo.pop()
        if n.name in keep: continue
        keep.add(n.name); todo += [l.from_node for i in n.inputs for l in i.links]
    for n in [n for n in nt.nodes if n.name not in keep]: nt.nodes.remove(n)

def road(name, base, rough, k=1.0, mud=.85, salt=.55, metal=None, coat=None, filmcol=FILM):
    g, b = M(name); w = g.group('WEAR_路泥'); f = g.sat(g.mul(w.outputs[0], k)); mm = g.mul(w.outputs[1], mud); sa = g.mul(w.outputs[2], salt)
    c = g.mix(f, base, filmcol); c = g.mix(sa, c, SALT); c = g.mix(mm, c, MUD)
    cov = g.max(f, sa, mm)
    g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], g.lerp(cov, rough, .78))
    if metal is not None: g.put(b.inputs['Metallic'], g.inv(g.mul(cov, 1.15)))
    if coat is not None: g.put(b.inputs['Coat Weight'], g.mul(coat, g.inv(g.mul(cov, 1.25))))
    return g, b, cov, c

g, b = M('L_漆_珍珠白'); n = g.N
scar = n['Math.014']; big = src(n['Math.014'].inputs[0])
n['Map Range.004'].inputs[1].default_value = .080; n['Map Range.004'].inputs[2].default_value = .086
n['Map Range.005'].inputs[1].default_value = .040; n['Map Range.005'].inputs[2].default_value = .046
clean = n['Mix.001'].outputs[2]
p = g.P(); x, y, z = g.xyz(p)

dull = g.rng(g.noise(p, 2.1, 3, .6), .42, .66)
clean = g.mix(g.mul(dull, .22), clean, (.60, .57, .50))
front = g.rng(y, -1.7, -2.35)
chips = g.dots(p, 85, g.mul(front, .24), None, .42)
bugs = g.dots(p, 44, g.mul(front, g.rng(z, .36, .50), .46), (1.0, .6, .36), .80)
scr = g.mul(g.rng(g.noise(p, 1.0, 2, .5, (3.2, 3.2, 210)), .60, .66), g.rng(g.noise(p, 5, 2), .50, .62), g.rng(y, -2.15, -2.45), g.rng(z, .72, .62))
clean = g.mix(g.mul(bugs, .72), clean, (.13, .095, .045)); clean = g.mix(g.mul(scr, .75), clean, (.17, .165, .155)); clean = g.mix(chips, clean, (.10, .095, .09))
n['Mix.002'].inputs[0].default_value = 0
g, b, cov, c = road('L_漆_珍珠白', clean, g.lerp(g.max(bugs, scr), g.rng(dull, 0, 1, .34, .46), .72), coat=g.inv(g.max(n['Map Range.004'].outputs[0], bugs, scr)))
g.put(n['Mix.004'].inputs[6], c); g.put(b.inputs['Base Color'], n['Mix.005'].outputs[2])
cr = n['Map Range.001']; cr.inputs[3].default_value = .02; cr.inputs[4].default_value = .16

for name, k, mu, sa, met in (('L_镀铬', .62, .7, .45, 1), ('L_黑塑料', .55, .6, .5, None), ('L_车牌底', .42, .45, .3, None)):
    g, b = M(name); road(name, src(b.inputs['Base Color'].links[0].from_node.inputs[6]), src(b.inputs['Roughness'].links[0].from_node.inputs[2]), k, mu, sa, met)
g, b = M('L_车牌字'); road('L_车牌字', (.015, .02, .06), .5, .22, .25, .15)
g, b = M('L_胶条'); road('L_胶条', (.016, .016, .016), g.rng(g.noise(g.P(), 9, 4), .3, .7, .55, .85), .45, .3, .35)
g, b = M('L_镜面'); road('L_镜面', (.86, .87, .88), .02, .22, .35, .16, 1)

g, b = M('L_轮圈'); p = g.P(); lx = g.N.new('ShaderNodeTexCoord').outputs['Object']; X, Y, Z = g.xyz(lx); r = g.vm('LENGTH', g.vec(0, Y, Z))
bd = g.mul(g.rng(r, .245, .10, .50, 1.0), g.rng(g.noise(p, 11, 5, .7), .30, .62, .35, 1.0)); sl = g.mul(g.rng(g.noise(p, 17, 6, .72), .54, .68), .42); dt = g.dots(p, 150, .20)
c = g.mix(g.mul(bd, .85), (.50, .50, .51), (.055, .045, .036)); c = g.mix(sl, c, (.27, .26, .24)); c = g.mix(g.mul(dt, .6), c, (.34, .33, .31)); cov = g.max(bd, sl, dt)
g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], g.lerp(cov, g.rng(g.noise(p, 20, 4), .35, .7, .16, .36), .8)); g.put(b.inputs['Metallic'], g.inv(g.mul(cov, 1.05)))

g, b = M('L_轮胎'); p = g.P(); X, Y, Z = g.xyz(g.N.new('ShaderNodeTexCoord').outputs['Object']); r = g.vm('LENGTH', g.vec(0, Y, Z))
side = g.rng(r, .366, .350); na = g.noise(p, 7, 5, .68); fine = g.noise(p, 75, 3, .7)
grey = g.mul(side, g.rng(na, .30, .62, .35, 1.0)); mudr = g.mul(g.rng(g.add(r, g.mul(g.m('SUBTRACT', na, .5), .16)), .292, .335), side, g.rng(fine, .36, .56, .3, 1.0)); dt = g.mul(g.dots(p, 95, .34), side)
c = g.mix(g.mul(grey, .85), (.016, .016, .017), (.125, .118, .108)); c = g.mix(g.mul(mudr, .8), c, (.105, .088, .068)); c = g.mix(g.mul(dt, .65), c, (.36, .35, .33))
g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], g.lerp(side, g.rng(na, .4, .6, .28, .7), .88)); g.put(b.inputs['Normal'], g.bump(g.add(mudr, g.mul(dt, .5)), .0015, .5))
g, b = M('L_胎字'); p = g.P(); c = g.mix(g.rng(g.noise(p, 9, 4), .35, .62, .25, .85), (.035, .034, .033), (.165, .158, .146)); g.put(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .8
g, b = M('L_底盘'); p = g.P(); f = g.rng(g.noise(p, 8, 5, .7), .38, .66); g.put(b.inputs['Base Color'], g.mix(g.mul(f, .7), (.012, .011, .01), (.085, .075, .062)))

for name, haze in (('L_尾灯红罩', (.34, .10, .085)), ('L_倒车灯罩', (.42, .41, .38)), ('L_琥珀罩', (.40, .22, .09))):
    g, b = M(name); mc = b.inputs['Base Color'].links[0].from_node if b.inputs['Base Color'].is_linked else None
    base = src(mc.inputs[6]) if mc and mc.type == 'MIX' else src(b.inputs['Base Color'])
    fog = g.rng(g.noise(g.P(), 6, 4), .34, .66, .10, .42); em = b.inputs['Emission Color']; es = src(em)
    g, b, cov, c = road(name, g.mix(g.mul(fog, .55), base, haze), g.add(.16, g.mul(fog, .75)), .42, .5, .45, coat=g.rng(fog, .1, .42, .75, .25))
    g.put(em, g.mix(g.mul(cov, .55), es, (.12, .05, .04)))

def glass(name, cov, rough):
    g, _ = M(name); s2 = g.N['Mix Shader.001']; dif = g.N['Diffuse BSDF']; dif.inputs['Color'].default_value = (.40, .39, .37, 1)
    tl = g.N.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (.42, .41, .39, 1); mx = g.N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .55
    g.L.new(dif.outputs[0], mx.inputs[1]); g.L.new(tl.outputs[0], mx.inputs[2]); g.L.new(mx.outputs[0], s2.inputs[2])
    g.put(s2.inputs[0], cov); g.put(g.N['Glossy BSDF'].inputs['Roughness'], rough)
g, _ = M('L_玻璃'); p = g.P(); x, y, z = g.xyz(p)
back = g.rng(y, 1.25, 1.36); edge = g.rng(g.add(z, g.mul(g.m('SUBTRACT', g.noise(p, 6, 3), .5), .22)), 1.17, .99)
run = g.mul(g.rng(g.noise(p, 1.0, 3, .55, (34, 34, 2.4)), .55, .70), g.rng(g.noise(p, 3.5, 2), .40, .62)); oil = g.rng(g.noise(p, 5, 3, .55, (1, 1.6, .7)), .50, .68)
dt = g.dots(p, 105, g.add(.07, g.mul(edge, .20), g.mul(back, .16)))
cov = g.sat(g.add(.006, g.mul(edge, .055), g.mul(run, .040), g.mul(oil, .007), g.mul(dt, .26), g.mul(back, .015)))
glass('L_玻璃', cov, g.add(.004, g.mul(oil, .11), g.mul(run, .05)))
g, _ = M('L_风挡玻璃'); p = g.P(); x, y, z = g.xyz(p)
v = g.add(g.mul(g.add(y, 1.09), .836), g.mul(g.add(z, -1.03), .548)); arcs = []; radii = []
for px in (.12, -.70):
    u = g.add(x, -px); r = g.vm('LENGTH', g.vec(u, v)); an = g.m('ARCTAN2', v, u); radii.append(r)
    arcs.append(g.mul(g.rng(r, .672, .650), g.rng(r, .10, .13), g.rng(an, .06, .11), g.rng(an, 1.98, 1.90)))
cl = g.max(*arcs); ed = g.mul(cl, g.inv(cl), 4.0); nn = g.noise(p, 6, 4, .65); rr = g.lerp(g.rng(arcs[0], .4, .6), radii[1], radii[0])
chat = g.mul(g.rng(g.noise(g.vec(g.mul(rr, 1.0), g.mul(nn, .05)), 85, 2, .6), .60, .72), g.rng(g.noise(p, 3, 2), .42, .60), cl)
oil = g.rng(g.noise(p, 4.5, 3, .55), .50, .68)
dt = g.dots(p, 110, g.lerp(cl, .40, .045)); film = g.mul(g.inv(cl), g.rng(nn, .32, .66, .010, .055))
cov = g.sat(g.add(.004, film, g.mul(ed, g.rng(nn, .35, .6, .015, .085)), g.mul(chat, .018), g.mul(oil, .004), g.mul(dt, .17)))
glass('L_风挡玻璃', cov, g.add(.003, g.mul(oil, .09), g.mul(g.inv(cl), .2)))
g, _ = M('L_灯罩透明'); w = g.group('WEAR_路泥'); s2 = g.N['Mix Shader.001']
g.put(s2.inputs[0], g.sat(g.add(g.mul(src(s2.inputs[0]), 1.6), g.mul(w.outputs[0], .13), g.mul(w.outputs[1], .30)))); g.N['Glossy BSDF'].inputs['Roughness'].default_value = .12

def leather(name, seat):
    g, b = M(name); p = g.P(); x, y, z = g.xyz(p); c = src(b.inputs['Base Color']); ro = src(b.inputs['Roughness']); nrm = b.inputs['Normal'].links[0].from_node
    nb = g.noise(p, 3.1, 4, .62); nf = g.noise(p, 22, 4, .65)
    if seat:
        dx = g.m('SUBTRACT', g.m('ABSOLUTE', x), .435)
        def blob(cy, ry): return g.rng(g.vm('LENGTH', g.vec(g.mul(dx, 1/.215), g.mul(g.add(y, -cy), 1/ry))), 1.0, .12)
        who = g.lerp(g.mul(g.rng(x, -.05, .05), g.rng(y, .42, .36)), .62, 1.0)
        W = g.mul(g.max(blob(-.20, .25), blob(.80, .23)), who); dent = W
        back = g.mul(g.rng(g.m('ABSOLUTE', dx), .24, .08), g.rng(z, .66, .74), g.rng(z, 1.02, .88), who); W = g.max(W, g.mul(back, .7))
    else: W = g.rng(nb, .46, .66, .0, .28); dent = None
    warp = g.vm('ADD', p, g.vm('MULTIPLY', g.vec(nf, nb, nf), (.012, .012, .012)))
    v1 = g.voro(warp, 125, (1, .5, .8), 'DISTANCE_TO_EDGE').outputs[0]; v2 = g.voro(warp, 330, None, 'DISTANCE_TO_EDGE').outputs[0]
    cz = g.mul(g.sat(g.add(W, .10)), g.rng(nf, .38, .58)); cr = g.max(g.mul(g.rng(v1, .060, .010), g.rng(cz, .28, .62)), g.mul(g.rng(v2, .085, .015), g.rng(cz, .45, .85), .7))
    c = g.mix(g.add(g.mul(W, .42), g.mul(g.rng(nb, .48, .68), .30)), c, (.70, .64, .55), 'MULTIPLY')
    c = g.mix(g.mul(W, g.rng(nf, .45, .62), .35), c, (.17, .165, .17)); c = g.mix(g.mul(cr, .72), c, (.085, .068, .052))
    g.put(b.inputs['Base Color'], c)
    g.put(b.inputs['Roughness'], g.sat(g.add(ro, .10, g.mul(W, g.rng(nf, .4, .6, .6, 1.0), -.27), g.mul(g.rng(nb, .40, .62), .12), g.mul(cr, .2))))
    first = nrm
    while first.inputs['Normal'].is_linked: first = first.inputs['Normal'].links[0].from_node
    if dent is not None:
        folds = g.mul(g.noise(warp, 7.5, 2, .5, (1.0, 2.0, 1.0)), g.add(.15, dent), .22)
        g.put(first.inputs['Normal'], g.bump(g.add(g.mul(dent, -1.0), folds), .040, .75))
    g.put(b.inputs['Normal'], g.bump(g.mul(cr, -1.0), .0009, .8, nrm.outputs[0]))
leather('LI_leather', True); leather('LI_leather2', False)

g, b = M('LI_gripleather'); p = g.P(); g.N['汗印'].outputs[0].default_value = 1.0; nf = g.noise(p, 30, 3)
g.N['Mix.003'].inputs[3].default_value = .13; g.put(g.N['Math.014'].inputs[1], g.rng(nf, .32, .60, .55, 1.0))
g, b = M('LI_wood'); p = g.P(); h = g.noise(p, 26, 4, .6); g.put(b.inputs['Coat Roughness'], g.rng(h, .40, .64, .04, .30)); g.put(b.inputs['Coat Weight'], g.rng(g.noise(p, 60, 4, .7), .30, .46, .35, 1.0))

def plastic(name, dust, lo, hi, hand):
    g, b = M(name); p = g.P(); c = src(b.inputs['Base Color']); up = g.rng(g.nz(), .35, .92)
    nb = g.noise(p, 4.2, 4, .62); sp = g.noise(p, 160, 2, .7)
    du = g.mul(up, g.rng(nb, .32, .62, .45, 1.0), g.rng(sp, .34, .62, .55, 1.0)); gl = g.rng(g.noise(p, 11, 3, .6), .48, .64)
    ro = g.add(g.rng(nb, .34, .66, lo, hi), g.mul(gl, -hand))
    if name == 'LI_dashtop':
        X, Y, Z = g.xyz(p); wp, fp = tex(g, SMUDGE, g.vec(g.m('DIVIDE', g.add(X, .768), 1.536), g.m('DIVIDE', g.add(Y, 1.172), .512)))
        du = g.mul(du, g.inv(g.mul(wp, .92)), g.inv(g.mul(fp, .85))); ro = g.add(ro, g.mul(fp, -.42), g.mul(wp, -.20))
    g.put(b.inputs['Base Color'], g.mix(g.mul(du, dust), c, (.27, .255, .23))); g.put(b.inputs['Roughness'], g.sat(g.add(ro, g.mul(du, .22))))
plastic('LI_dashtop', .42, .42, .70, .14); plastic('LI_dashlow', .22, .40, .72, .14); plastic('LI_black', .30, .26, .58, .10); plastic('LI_trim', .25, .44, .78, .12); plastic('LI_hub', .20, .30, .60, .14)
g, b = M('LI_gloss'); p = g.P(); g.put(b.inputs['Roughness'], g.rng(g.noise(p, 40, 4, .65), .40, .62, .07, .34))
for name, amp in (('LI_trim', .42), ('LI_dashlow', .32)):
    g, b = M(name); p = g.P(); c = src(b.inputs['Base Color']); s_ = g.mul(g.rng(g.noise(p, 7, 5, .7), .52, .72), amp); g.put(b.inputs['Base Color'], g.mix(s_, c, (.15, .125, .095)))

g, b = M('LI_rubber'); p = g.P(); c = src(b.inputs['Base Color']); du = g.mul(g.rng(g.nz(), .3, .9), g.rng(g.noise(p, 70, 4, .7), .42, .62)); sp = g.rng(g.noise(p, 38, 2), .58, .62)
g.put(b.inputs['Base Color'], g.mix(g.mul(sp, .7), g.mix(g.mul(du, .45), c, (.25, .225, .19)), (.045, .024, .011))); g.put(b.inputs['Roughness'], g.lerp(sp, g.rng(g.noise(p, 15, 3), .35, .65, .5, .85), .20))
g, b = M('LI_chrome'); p = g.P(); gr = g.rng(g.noise(p, 55, 5, .72), .46, .66); g.put(b.inputs['Base Color'], g.mix(g.mul(gr, .6), (.74, .73, .71), (.16, .135, .105))); g.put(b.inputs['Roughness'], g.rng(g.noise(p, 33, 5, .7), .34, .66, .10, .46)); g.put(b.inputs['Metallic'], g.inv(g.mul(gr, .6)))
g, b = M('LI_thread'); g.put(b.inputs['Base Color'], g.mix(g.rng(g.noise(g.P(), 19, 4), .38, .62), (.46, .44, .40), (.20, .175, .14)))

g, b = M('LI_ball'); p = g.N.new('ShaderNodeTexCoord').outputs['Object']; c = src(b.inputs['Base Color']); a1 = g.rng(g.noise(p, 42, 4, .65), .40, .66); a2 = g.mul(g.rng(g.noise(p, 1.0, 3, .6, (60, 260, 120)), .57, .66), g.rng(g.noise(p, 55, 2), .45, .60)); a3 = g.rng(g.voro(p, 640).outputs['Distance'], .05, .30)
c = g.mix(g.mul(a1, .75), c, (.62, .47, .30), 'MULTIPLY'); c = g.mix(g.mul(a2, .55), c, (.085, .075, .065)); g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], g.rng(a1, 0, 1, .62, .36)); g.put(b.inputs['Normal'], g.bump(g.add(a3, g.mul(a2, -1.0)), .0004, .5))
g, b = M('LI_redthread'); g.put(b.inputs['Base Color'], g.mix(g.rng(g.noise(g.N.new('ShaderNodeTexCoord').outputs['Object'], 130, 3), .42, .64), (.36, .022, .018), (.10, .024, .018)))

g, b = M('LI_carpet'); p = g.P(); x, y, z = g.xyz(p); c = src(b.inputs['Base Color']); fl = g.rng(z, .52, .40); n6 = g.noise(p, 5.2, 5, .62)
wet = g.mul(g.rng(n6, .50, .44), fl); ring = g.mul(g.m('SUBTRACT', 1.0, g.mul(g.m('ABSOLUTE', g.m('SUBTRACT', n6, .515)), 38.0), clamp=True), fl)
c = g.mix(g.mul(wet, .62), c, (.022, .02, .018)); c = g.mix(g.mul(ring, g.rng(g.noise(p, 90, 2), .35, .6, .3, .75)), c, (.40, .39, .365)); g.put(b.inputs['Base Color'], c); g.put(b.inputs['Roughness'], g.lerp(wet, .95, .38))
for name in ('LI_carpetwet', 'LI_mat'):
    g, b = M(name); n = g.N; n['Math.001'].inputs[1].default_value = .85; mr = n['Map Range.003']; mr.inputs[1].default_value = .40; mr.inputs[2].default_value = .485
    nz = n['Noise Texture'].outputs[0]; wet = g.rng(nz, .485, .41); c = src(b.inputs['Base Color']); g.put(b.inputs['Base Color'], g.mix(g.mul(wet, .6), c, (.022, .02, .018)))
g, b = M('LI_headliner'); p = g.P(); n6 = g.noise(p, 3.3, 4); ring = g.m('SUBTRACT', 1.0, g.mul(g.m('ABSOLUTE', g.m('SUBTRACT', n6, .60)), 45.0), clamp=True); g.put(b.inputs['Base Color'], g.mix(g.mul(ring, .4), src(b.inputs['Base Color']), (.25, .19, .115)))

g, b = M('LI_mirror'); X, Y, Z = g.xyz(g.N.new('ShaderNodeTexCoord').outputs['Object'])
sm, _ = tex(g, MIRR, g.vec(g.m('DIVIDE', g.add(X, .1215), .243), g.m('DIVIDE', g.add(Y, .0275), .055)))
g.put(b.inputs['Roughness'], g.add(.014, g.mul(sm, .30))); g.put(b.inputs['Base Color'], g.mix(g.mul(sm, .38), (.84, .86, .86), (.42, .39, .34)))

BI = D.objects['LINCOLN_BODY'].matrix_world.inverted(); wheels = {'FL': .31, 'FR': .62, 'RL': .93, 'RR': 1.24}
for ob in D.objects:
    if ob.type != 'MESH': continue
    q = ob; w = None
    while q:
        if q.name.startswith('WHEEL_'): w = q.name[-2:]
        q = q.parent
    t = (BI @ ob.matrix_world).translation
    if ob.name in ('REARVIEW_MIRROR', 'STEERING', 'SHIFTER') or 'PHONE' in ob.name: continue
    if w: ob.color = (1+wheels[w]/4, 1, 1, 1)
    elif t.length > 1e-4: ob.color = (1+t.x/4, 1+t.y/4, 1+t.z/4, 1)
for m in D.materials:
    if m.node_tree: prune(m.node_tree)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('存好', OUT)
