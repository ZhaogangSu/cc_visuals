"""render script"""
from props18 import *
f1 = 1 / 30
INK = D.materials.get('M_ink') or mat('M_ink', (.012, .012, .013), .5)
def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)): o = D.objects.new(name, None); S.collection.objects.link(o); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o
def lathe(name, prof, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), n=40, smooth=35):
    """render script"""
    vs = [(r * math.cos(6.2831853 * k / n), r * math.sin(6.2831853 * k / n), z) for r, z in prof for k in range(n)]; F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
    me = D.meshes.new(name); me.from_pydata(vs, [], F); me.validate(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update(); me.set_sharp_from_angle(angle=math.radians(smooth)); o = D.objects.new(name, me); S.collection.objects.link(o); me.materials.append(m); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o
def rod(name, p, q, r, m, parent=None, n=14): p, q = V(p), V(q); return lathe(name, [(0, 0), (r, 0), (r, (q - p).length), (0, (q - p).length)], m, parent, p, (q - p).to_track_quat('Z', 'Y').to_euler(), n)
def box(src, xy, z, yaw, tilt=(0, 0), sc=(1, 1, 1)):
    """render script"""
    o = D.objects[src].copy(); S.collection.objects.link(o); o.parent = None; o.matrix_world = Matrix.Translation((*xy, z)) @ Euler((tilt[0], tilt[1], yaw)).to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1)); o.hide_render = False; return o
WAX = ['蜡纸箱白5.066', '蜡纸箱白3.103', '蜡纸箱白0.120', '蜡纸箱白4.081']; FOAM = ['泡沫箱2.126', '泡沫箱6.063', '泡沫箱7.050']; YEL = ['黄纸箱5.069', '黄纸箱7.131']; HGT = {'蜡': .262, '泡': .330, '黄': .299, '鱼': .300, '托': .146}
R = random.Random(18)
def stack(xy, z, yaw, names, jit=.018, twist=.05):
    """render script"""
    for n in names: box(n, (xy[0] + R.uniform(-jit, jit), xy[1] + R.uniform(-jit, jit)), z, yaw + R.uniform(-twist, twist) + (math.pi if R.random() < .5 else 0)); z += HGT[n[0]] + .001
    return z
def frame(o, yaw): x, y = V((math.cos(yaw), math.sin(yaw), 0)), V((-math.sin(yaw), math.cos(yaw), 0)); return lambda a, b, z=0.: V((o[0], o[1], 0)) + x * a + y * b + V((0, 0, z))
def shotgun():
    r = empty('SHOTGUN'); m = mat('SG_BLUED', (.028, .030, .035), .30, metal=.9, bump=.06, bump_scale=70, wear=.13); pol = mat('SG_POLYMER', (.018, .018, .019), .55, bump=.3, bump_scale=120); br = mat('SG_BRASS', (.75, .5, .18), .25, metal=1); X = (0, -math.pi / 2, 0)
    lathe('SG_barrel', [(.0092, .30), (.0092, .0016), (.0100, 0), (.0112, 0), (.0118, .0014), (.0118, .58), (.0150, .60), (.0150, .66), (0, .66)], m, r, rot=X, n=56); lathe('SG_bore', [(.0091, .02), (.0091, .29), (0, .29)], INK, r, rot=X)
    lathe('SG_tube', [(0, .040), (.0095, .040), (.0125, .044), (.0140, .050), (.0140, .072), (.0126, .074), (.0126, .60)], m, r, (0, 0, -.0285), X, n=48); lathe('SG_capring', [(.0147, .056), (.0147, .060)], INK, r, (0, 0, -.0285), X); lathe('SG_bead', [(0, .0052), (.0022, .0046), (.0026, .0024), (.0018, 0), (.0018, -.004)], br, r, (-.012, 0, .0132), n=20)
    for x in (.115, .128): lathe('SG_clampA', [(.0118, x), (.0137, x), (.0137, x + .008), (.0118, x + .008)], m, r, rot=X); lathe('SG_clampB', [(.0126, x), (.0146, x), (.0146, x + .008), (.0126, x + .008)], m, r, (0, 0, -.0285), X)
    prof = [(.0127, .47), (.0200, .474), (.0222, .482)]; [prof.extend([(.0222, .482 + k * .013), (.0238, .485 + k * .013), (.0238, .491 + k * .013), (.0222, .494 + k * .013)]) for k in range(12)]; lathe('SG_foreend', prof + [(.0200, .650), (.0127, .652)], pol, r, (0, 0, -.0285), X, n=48)
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = 'SG_receiver'; o.scale = (.21, .034, .068); o.location = (-.76, 0, -.014); o.parent = r; o.data.materials.append(m); b = o.modifiers.new('b', 'BEVEL'); b.width = .008; b.segments = 3
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = 'SG_stock'; o.scale = (.33, .036, .10); o.location = (-1.02, 0, -.055); o.rotation_euler = (0, -.12, 0); o.parent = r; o.data.materials.append(pol); b = o.modifiers.new('b', 'BEVEL'); b.width = .014; b.segments = 3
    return r, [o for o in D.objects if o.parent == r]
def black_guns(n):
    r, P = black_gun(); out = [(r, P)]
    for i in range(n - 1):
        q = empty('BLACKGUN%d' % i); L = []
        for o in P: c = o.copy(); S.collection.objects.link(c); c.parent = q; L.append(c)
        out.append((q, L))
    return out
def rest_z(top, muzzle, target, back=.07): return top + .034 + back * (target[2] - top) / (V(target).xy - V(muzzle).xy).length
def gun_up(gun, muzzle, target, t_up, seed=0):
    r, L = gun; m = V(muzzle); d = (V(target) - m).normalized(); q = aim(r, m, target, .195)
    def fn(t):
        u = (t - t_up) / .17; e = 0 if u <= 0 else 1 if u > 6 else 1 - math.exp(-3.2 * u) * math.cos(u * 3.4); s = ease((t - t_up - .05) / .16)
        return dict(loc=V(q[0]) + V((0, 0, -.15 * (1 - e))) - d * .09 * (1 - s) + V((.0012 * noise(t, seed, 2.3), 0, .0016 * noise(t, seed + 1, 2.1))), rot=(q[1][0] + .02 * noise(t, seed + 5, .6), q[1][1] - .10 * (1 - e) + .007 * noise(t, seed + 2, 1.7), q[1][2] + .008 * noise(t, seed + 3, 1.5)))
    bake(r, fn, max(0, t_up - .1)); [show(o, max(0, t_up - f1)) for o in L]
