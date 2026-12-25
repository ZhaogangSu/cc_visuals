"""render script"""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); CC = os.path.join(HERE, '..', 'takes', '_06b', 'cctv')
W, H, ZC = .236, .177, .170
RAD = .46
bulge = lambda x, z: (x*x+z*z)/(2*RAD)

def _rr(w, h, r, nc=9, ns=22):
    """render script"""
    P = []; a, b = w/2-r, h/2-r
    for (cx, cz, t0), (ex, ez) in zip(((a, -b, -90), (a, b, 0), (-a, b, 90), (-a, -b, 180)), ((a, b), (-a, b), (-a, -b), (a, -b))):
        for i in range(nc): t = math.radians(t0+90*i/(nc-1)); P.append((cx+r*math.cos(t), cz+r*math.sin(t)))
        x0, z0 = P[-1]; t = math.radians(t0+90); x1, z1 = ex+r*math.cos(t), ez+r*math.sin(t)
        for i in range(1, ns): P.append((x0+(x1-x0)*i/ns, z0+(z1-z0)*i/ns))
    return P

def _mesh(name, V, F, mat, root, smooth=True, attrs=None, uv=None):
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); m.materials.append(mat)
    bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); bm.free()
    if smooth: m.polygons.foreach_set('use_smooth', [True]*len(m.polygons))
    for k, v in (attrs or {}).items(): m.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, 'f'))
    if uv:
        l = m.uv_layers.new(name='UVMap').data
        for lp in m.loops: l[lp.index].uv = uv(m.vertices[lp.vertex_index].co)
    for v in m.vertices: v.co.z = max(v.co.z, .0002)
    o = bpy.data.objects.new(name, m); root.users_collection[0].objects.link(o); o.parent = root; return o

class _N:
    """render script"""
    def __init__(s, name):
        s.m = bpy.data.materials.new('crt_LOOKED_'+name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('OutputMaterial')
    def n(s, ty, **k):
        x = s.t.nodes.new('ShaderNode'+ty)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def put(s, v, i):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else: i.default_value = v
    def math(s, op, a, b=0., clamp=False): x = s.n('Math', operation=op, use_clamp=clamp); s.put(a, x.inputs[0]); s.put(b, x.inputs[1]); return x.outputs[0]
    def ramp(s, v, a, b, c=0., d=1.):
        x = s.n('MapRange'); [s.put(q, x.inputs[i]) for i, q in enumerate((v, a, b, c, d))]; return x.outputs[0]
    def noise(s, co, sc, det=4., ro=.55): x = s.n('TexNoise'); s.put(co, x.inputs['Vector']); x.inputs['Scale'].default_value = sc; x.inputs['Detail'].default_value = det; x.inputs['Roughness'].default_value = ro; return x.outputs[0]
    def mix(s, f, a, b): x = s.n('Mix', data_type='RGBA'); s.put(f, x.inputs[0]); s.put(a, x.inputs[6]); s.put(b, x.inputs[7]); return x.outputs[2]
    def attr(s, n): x = s.n('Attribute'); x.attribute_name = n; return x.outputs['Fac']
    def bsdf(s, col, rough, **k):
        b = s.n('BsdfPrincipled'); s.put(col, b.inputs['Base Color']); s.put(rough, b.inputs['Roughness'])
        for a, v in k.items(): s.put(v, b.inputs[a.replace('_', ' ')])
        s.t.links.new(b.outputs[0], s.out.inputs[0]); return b
    def bump(s, h, dist, st=1., nrm=None):
        x = s.n('Bump'); s.put(h, x.inputs['Height']); x.inputs['Distance'].default_value = dist; x.inputs['Strength'].default_value = st
        if nrm: s.put(nrm, x.inputs['Normal'])
        return x.outputs[0]

def _plastic():
    g = _N('abs'); co = g.n('TexCoord').outputs['Object']; ge = g.n('NewGeometry'); up = g.n('SeparateXYZ'); g.put(ge.outputs['Normal'], up.inputs[0])
    grime, edge, touch = g.attr('grime'), g.attr('edge'), g.attr('touch')
    big, mid, fine = g.noise(co, 9, 3), g.noise(co, 55, 5, .65), g.noise(co, 420, 3)

    c = g.mix(g.ramp(big, .33, .68), (.50, .43, .29, 1), (.40, .305, .165, 1))
    c = g.mix(g.ramp(mid, .50, .74, 0, .13), c, (.20, .13, .06, 1))
    gm = g.math('MULTIPLY', grime, g.ramp(mid, .28, .62, .35, 1.25), True); c = g.mix(gm, c, (.028, .021, .014, 1))
    hand = g.math('MULTIPLY', touch, g.ramp(mid, .30, .60, .3, 1.), True); c = g.mix(g.math('MULTIPLY', hand, .8), c, (.055, .038, .024, 1))
    worn = g.math('MULTIPLY', edge, g.ramp(mid, .42, .58), True); c = g.mix(g.math('MULTIPLY', worn, .55), c, (.60, .52, .36, 1))

    mp = g.n('Mapping'); g.put(co, mp.inputs[0]); mp.inputs['Rotation'].default_value = (.4, .7, .5); mp.inputs['Scale'].default_value = (14, 420, 60)
    sc = g.math('MULTIPLY', g.ramp(g.noise(mp.outputs[0], 1., 2), .66, .70), g.ramp(big, .45, .6)); c = g.mix(g.math('MULTIPLY', sc, .4), c, (.66, .60, .46, 1))

    top = g.ramp(up.outputs[2], .55, .97); film = g.math('MULTIPLY', top, g.ramp(g.math('ADD', g.math('MULTIPLY', big, .75), g.math('MULTIPLY', g.noise(co, 2600, 2), .25)), .30, .66, .12, .40))
    px = g.n('SeparateXYZ'); g.put(co, px.inputs[0]); rings = 0.
    for x0, y0, r0, st, sd in ((-.092, .0385, .0315, 1., 0.), (-.079, .0430, .0312, .45, 3.)):
        dx, dy = g.math('SUBTRACT', px.outputs[0], x0), g.math('SUBTRACT', px.outputs[1], y0); d = g.math('SQRT', g.math('ADD', g.math('MULTIPLY', dx, dx), g.math('MULTIPLY', dy, dy)))
        wob = g.math('MULTIPLY', g.math('SUBTRACT', big, .5), .0016); e = g.math('ABSOLUTE', g.math('SUBTRACT', g.math('ADD', d, wob), r0)); line = g.math('ADD', g.ramp(e, .0005, .0014, .9, 0), g.ramp(e, .0006, .0024, .32, 0))
        sh = g.n('VectorMath', operation='ADD'); g.put(co, sh.inputs[0]); sh.inputs[1].default_value = (sd, sd, 0)
        rings = g.math('ADD', rings, g.math('MULTIPLY', g.math('MULTIPLY', line, st), g.ramp(g.noise(sh.outputs[0], 26, 2), .40, .56, .12, 1)))
    rings = g.math('MULTIPLY', rings, top, True); film = g.math('MULTIPLY', film, g.math('SUBTRACT', 1., g.math('MULTIPLY', rings, .8)))
    c = g.mix(film, c, (.25, .23, .20, 1)); c = g.mix(g.math('MULTIPLY', rings, .85), c, (.075, .036, .014, 1))
    ro = g.ramp(big, .3, .7, .33, .42); ro = g.math('SUBTRACT', ro, g.math('MULTIPLY', worn, .10)); ro = g.math('SUBTRACT', ro, g.math('MULTIPLY', hand, .08)); ro = g.math('ADD', ro, g.math('ADD', g.math('MULTIPLY', film, .55), g.math('MULTIPLY', gm, .3)), True); ro = g.math('SUBTRACT', ro, g.math('MULTIPLY', rings, .03))
    n = g.bump(g.noise(co, 2200, 2), .00004, .6); n = g.bump(sc, -.00012, 1, n); n = g.bump(big, .0006, .25, n)
    g.bsdf(c, ro, Normal=n, Specular_IOR_Level=.38); return g.m

def _flat(name, col, rough, metal=0., bump=0., dirt=.5):
    g = _N(name); co = g.n('TexCoord').outputs['Object']; m = g.noise(co, 160, 5, .65)
    c = g.mix(g.ramp(m, .42, .68, 0, dirt), (*col, 1), (.07, .055, .04, 1)); g.bsdf(c, g.ramp(m, .3, .7, max(.05, rough-.1), rough+.18), Metallic=metal, Normal=g.bump(m, .0002, bump+.05)); return g.m

def _smears(seed):
    """render script"""
    nx, ny = 1888, 1416; mm = nx/(W*1000); rs = np.random.RandomState(seed); yy, xx = np.mgrid[0:ny, 0:nx].astype(np.float32)
    def vn(c, s):
        r = np.random.RandomState(s); g = r.rand(int(ny/c)+3, int(nx/c)+3).astype(np.float32); u = np.arange(nx)/c; v = np.arange(ny)/c; iu, iv = u.astype(int), v.astype(int)
        fu = u-iu; fu = fu*fu*(3-2*fu); fv = v-iv; fv = (fv*fv*(3-2*fv))[:, None]; a = g[iv]; b = g[iv+1]
        return ((a[:, iu]*(1-fu)+a[:, iu+1]*fu)*(1-fv)+(b[:, iu]*(1-fu)+b[:, iu+1]*fu)*fv).astype(np.float32)
    cloud = .5*vn(260, 1+seed)+.3*vn(90, 2+seed)+.2*vn(28, 3+seed); speck = vn(3.1, 4+seed); grease = np.zeros((ny, nx), np.float32)
    def print_(cx, cy, ang, a, b, st):
        R = int(b*mm*1.25); X, Y = int(cx*mm), int(cy*mm); y0, y1, x0, x1 = max(0, Y-R), min(ny, Y+R), max(0, X-R), min(nx, X+R)
        if y1 <= y0 or x1 <= x0: return
        dx, dy = (xx[y0:y1, x0:x1]-X)/mm, (yy[y0:y1, x0:x1]-Y)/mm; u = dx*math.cos(ang)+dy*math.sin(ang); v = -dx*math.sin(ang)+dy*math.cos(ang)
        d = (u/a)**2+(v/b)**2; k = rs.uniform(-.25, .25); ph = np.hypot(u*1.15, (v-1.5+k*u)*.72+.05*u*u*(v < 0))+.35*np.sin(u*.9+k*9)+.3*np.sin(v*.7)
        rid = .5+.5*np.cos(ph/.50*2*math.pi); body = np.clip((1-d)*3, 0, 1)*np.clip(.25+1.3*cloud[y0:y1, x0:x1], 0, 1)
        blot = np.clip((vn(11, 77)[y0:y1, x0:x1]-.12)*2.2, 0, 1); grease[y0:y1, x0:x1] = np.maximum(grease[y0:y1, x0:x1], st*body*blot*(.28+.72*np.clip(rid*1.5-.25, 0, 1)))

    for q in ((118, 78, .30, 6.6, 9.2, 1.), (127, 71, .22, 6.4, 9., .8), (96, 92, .45, 6.5, 9, .55), (224, 52, 1.2, 8.5, 11.5, .95), (216, 33, 1.0, 8, 11, .5), (31, 150, -.5, 6.6, 9, .45), (60, 40, .1, 6.5, 9, .35), (176, 118, .6, 6.4, 9, .5), (168, 125, .55, 6.4, 8.8, .35), (149, 157, .5, 6.5, 9, .8), (163, 161, .35, 6.4, 9, .7)): print_(*q)
    wipe = np.zeros_like(grease)
    rr = np.hypot(xx/mm-300, yy/mm+70); th = np.arctan2(yy/mm+70, xx/mm-300); line = np.interp(rr, np.arange(0, 420, .4), np.random.RandomState(9+seed).rand(1050)).astype(np.float32); bro = np.interp(rr, np.arange(0, 420, 6.), np.random.RandomState(8+seed).rand(70))
    reg = np.clip((rr-150)/14, 0, 1)*np.clip((262-rr)/9, 0, 1)*np.clip((th-1.95)/.10, 0, 1)*np.clip((2.75-th)/.08, 0, 1); wipe = reg*(.35+.65*line)*(.4+.6*bro)
    ex = np.minimum(xx, nx-xx)/mm; ey = yy/mm; ed = np.exp(-ex/7)*.6+np.exp(-ey/9)*1.0+np.exp(-(ny-yy)/mm/6)*.45
    dust = np.clip((.16+.34*cloud)*(1-.72*reg)+ed*(.35+.7*cloud), 0, 1)*(.45+.75*speck); dust = np.clip(dust-.25*grease, 0, 1)
    hit = rs.rand(ny, nx) > .99965; dust = np.maximum(dust, np.maximum.reduce([np.roll(hit, s, a) for s, a in ((0, 0), (1, 0), (1, 1))])*.9)
    p = np.ones((ny, nx, 4), np.float32); p[..., 0] = np.clip(grease+.10*cloud, 0, 1); p[..., 1] = dust; p[..., 2] = wipe
    im = bpy.data.images.new('crt_smears', nx, ny, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(p.ravel()); im.update(); im.pack(); return im

def _glass(seed):
    g = _N('glass'); uv = g.n('UVMap').outputs[0]; t = g.n('TexImage'); t.image = _smears(seed); t.extension = 'EXTEND'; g.put(uv, t.inputs[0]); s = g.n('SeparateColor'); g.put(t.outputs[0], s.inputs[0]); gr, du, wi = s.outputs
    co = g.n('TexCoord').outputs['Object']; gl = g.n('BsdfPrincipled'); gl.inputs['Base Color'].default_value = (.80, .83, .82, 1); gl.inputs['Transmission Weight'].default_value = 1; gl.inputs['IOR'].default_value = 1.52

    front = g.attr('front'); ro = g.math('ADD', g.math('MULTIPLY', gr, .34), g.math('MULTIPLY', wi, .10)); g.put(g.math('ADD', .025, g.math('MULTIPLY', ro, front)), gl.inputs['Roughness'])
    mp = g.n('Mapping'); g.put(co, mp.inputs[0]); mp.inputs['Rotation'].default_value = (0, .6, 0); mp.inputs['Scale'].default_value = (9, 1, 900)
    g.put(g.bump(g.math('MULTIPLY', g.ramp(g.noise(mp.outputs[0], 1., 2), .70, .73), front), -.00004), gl.inputs['Normal'])
    d = g.n('BsdfDiffuse'); d.inputs[0].default_value = (.30, .275, .23, 1); fac = g.math('MULTIPLY', g.math('ADD', g.math('MULTIPLY', du, .42), g.math('MULTIPLY', gr, .85)), front, True)
    x = g.n('MixShader'); g.put(fac, x.inputs[0]); g.t.links.new(gl.outputs[0], x.inputs[1]); g.t.links.new(d.outputs[0], x.inputs[2]); g.t.links.new(x.outputs[0], g.out.inputs[0]); return g.m

def _picture(start, end, strength):
    """render script"""
    g = _N('picture'); uv = g.n('UVMap').outputs[0]; xy = g.n('SeparateXYZ'); g.put(uv, xy.inputs[0]); u, v = xy.outputs[0], xy.outputs[1]; col = (.05, .07, .06, 1); rows = 192
    if os.path.exists(os.path.join(CC, 'cctv.json')):
        if CC not in sys.path: sys.path.insert(0, CC)
        import screen
        src = screen.screen_material(start, end, 1., 'crt_tmp'); nt = src.node_tree; L = nt.links
        new = {}
        g.m, g.t = src, nt; src.name = 'crt_LOOKED_picture'; g.out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); em = next(n for n in nt.nodes if n.type == 'EMISSION'); col = em.inputs[0].links[0].from_socket; nt.nodes.remove(em)
        uv = g.n('UVMap').outputs[0]; xy = g.n('SeparateXYZ'); g.put(uv, xy.inputs[0]); u, v = xy.outputs[0], xy.outputs[1]
    ln = g.math('SINE', g.math('MULTIPLY', v, rows*math.pi)); ln = g.math('MULTIPLY', ln, ln); ln = g.ramp(ln, 0, 1, .66, 1.1)

    val = g.n('Value'); s = bpy.context.scene
    for f in (1, 1201): val.outputs[0].default_value = (f-1)/170.; val.outputs[0].keyframe_insert('default_value', frame=f)
    for la in g.t.animation_data.action.layers:
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    if val.name in fc.data_path:
                        fc.extrapolation = 'LINEAR'
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    hb = g.math('ABSOLUTE', g.math('SUBTRACT', g.math('FRACT', g.math('SUBTRACT', v, val.outputs[0])), .5)); hum = g.ramp(hb, 0, .16, 1.16, 1.)
    du, dv = g.math('SUBTRACT', u, .5), g.math('SUBTRACT', v, .5); r2 = g.math('ADD', g.math('MULTIPLY', du, du), g.math('MULTIPLY', dv, dv)); vig = g.ramp(r2, .03, .5, 1., .45)
    box = g.math('MULTIPLY', g.ramp(g.math('ABSOLUTE', du), .488, .4925, 1, 0), g.ramp(g.math('ABSOLUTE', dv), .486, .492, 1, 0))
    e = g.math('MULTIPLY', g.math('MULTIPLY', g.math('MULTIPLY', ln, hum), g.math('MULTIPLY', vig, box)), strength)
    g.bsdf((.060, .068, .062, 1), .55, Emission_Color=col, Emission_Strength=g.math('ADD', e, .004)); return g.m

def _tube(name, pts, r, mat, root, res=10):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; c.resolution_u = res; c.use_fill_caps = True; s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for b, p in zip(s.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'
    t = bpy.data.objects.new(name+'_c', c); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); m.name = name; m.materials.clear(); m.materials.append(mat); m.polygons.foreach_set('use_smooth', [True]*len(m.polygons))
    o = bpy.data.objects.new(name, m); root.users_collection[0].objects.link(o); o.parent = root; return o

def _lathe(name, prof, mat, root, loc, seg=48, knurl=0., teeth=24):
    """render script"""
    V, F = [], []
    for r, y in prof:
        for i in range(seg): a = 2*math.pi*i/seg; q = r*(1-(knurl if (i*teeth//seg*2) % 2 == 0 and (i*teeth*2//seg) % 2 and .3 < r/prof[0][0] else 0)); V.append((q*math.cos(a), y, q*math.sin(a)))
    for j in range(len(prof)-1):
        for i in range(seg): a, b = j*seg+i, j*seg+(i+1) % seg; F.append((a, b, b+seg, a+seg))
    F.append(tuple(range((len(prof)-1)*seg, len(prof)*seg))); o = _mesh(name, V, F, mat, root); o.location = loc; return o

def build(start=1, end=150, strength=1.6, cable=True, tape=True, seed=3, **kw):
    rnd = random.Random(seed); root = bpy.data.objects.new('crt', None); root.empty_display_size = .05; bpy.context.scene.collection.objects.link(root); root['screen'] = (0., .012, ZC)
    abs_ = _plastic(); black = _flat('black', (.018, .017, .016), .5, dirt=.45); dark = _flat('hollow', (.004, .004, .004), .9, dirt=0); steel = _flat('steel', (.42, .40, .37), .34, 1., dirt=.6); rubber = _flat('rubber', (.02, .019, .018), .75)

    CZ = .1505; J = [
        (.236, .177, .013, .046, ZC, 1., 0), (.238, .179, .013, .0215, ZC, 1., 0), (.2395, .1805, .0135, .0195, ZC, .95, 0), (.250, .191, .015, .0095, ZC, .42, 0), (.2595, .2005, .014, .0024, ZC, .18, .2),
        (.2615, .2025, .014, .0008, ZC, .10, .9), (.264, .205, .014, .0, ZC, .10, .5), (.275, .219, .015, -.0004, ZC-.004, .06, 0), (.300, .262, .013, -.0006, CZ+.001, .05, 0),
        (.312, .277, .012, .0002, CZ, .05, .5), (.3165, .2815, .013, .0018, CZ, .05, 1.), (.3192, .2842, .014, .0050, CZ, .05, .8), (.320, .285, .0145, .0095, CZ, .06, .1),
        (.320, .285, .0145, .040, CZ, .08, 0), (.320, .285, .0145, .0725, CZ, .25, .1), (.3194, .2844, .0145, .0740, CZ, .7, .3), (.3160, .2810, .013, .0744, CZ, 1., 0), (.3160, .2810, .013, .0764, CZ, 1., 0), (.3182, .2832, .014, .0768, CZ, .7, .3), (.3188, .2838, .0145, .0785, CZ, .25, .1),
        (.3180, .2830, .015, .100, CZ, .08, 0), (.314, .278, .017, .128, CZ-.001, .08, 0), (.304, .266, .021, .150, CZ-.004, .08, 0), (.284, .244, .026, .180, CZ-.012, .1, 0), (.258, .216, .030, .215, CZ-.024, .1, 0), (.232, .192, .030, .250, CZ-.034, .1, 0), (.210, .176, .026, .285, CZ-.041, .1, 0),
        (.204, .171, .022, .312, CZ-.043, .12, .1), (.200, .167, .020, .3185, CZ-.043, .12, .8), (.194, .161, .018, .3215, CZ-.043, .12, .6), (.150, .118, .015, .322, CZ-.043, .15, 0), (.060, .045, .01, .322, CZ-.043, .15, 0)]
    V, F, gr, ed, to = [], [], [], [], []; n = len(_rr(1, 1, .1)); ox = rnd.uniform(0, 9)
    for w, h, r, y, zc, g_, e_ in J:
        for x, z in _rr(w, h, r):
            q = .00035*math.sin(x*31+ox+y*17)*math.sin(z*27+1.3*ox)
            zz = zc+z; V.append((x+q, y+q*.8 if .0 <= y < .3 else y, zz+q)); gr.append(g_); ed.append(e_)
            to.append(max(0, 1-math.hypot((x-.085)/.075, (zz-.034)/.030))*(y < .02)+.8*max(0, 1-math.hypot((abs(x)-.16)/.02, (zz-.16)/.07))*(y < .07))
    for j in range(len(J)-1):
        for i in range(n): a, b = j*n+i, j*n+(i+1) % n; F.append((a, b, b+n, a+n))
    F.append(tuple(range((len(J)-1)*n, len(J)*n))); sh = _mesh('crt_shell', V, F, abs_, root, attrs={'grime': gr, 'edge': ed, 'touch': to})
    for v in sh.data.vertices:
        d = (v.co-Vector((-.158, .004, .290))).length
        if d < .013: v.co += Vector((.7, .35, -.7))*(.013-d)*.26
    top = lambda y: next(a[4]+a[1]/2+(b[4]+b[1]/2-a[4]-a[1]/2)*(y-a[3])/(b[3]-a[3]) for a, b in zip(J[12:], J[13:]) if a[3] <= y <= b[3])

    VV, FF = [], []; ys = [.092, .104, .116, .128, .140, .150, .160, .170]
    for lay, (yo, zo, x0) in enumerate(((0, .0006, .100),)):
        k = len(VV)
        for y in ys: VV += [(-x0, y, top(y)+zo), (x0, y, top(y)+zo)]
        FF += [(k+2*i, k+2*i+1, k+2*i+3, k+2*i+2) for i in range(len(ys)-1)]
    _mesh('crt_gap', VV, FF, dark, root); RV, RF = [], []; G = []
    for i in range(34):
        x = -.1005+i*.201/33; wd = .0016
        prof = [(-wd, .0002), (-wd, .0022), (-wd*.6, .0028), (wd*.6, .0028), (wd, .0022), (wd, .0002)]; k = len(RV)
        for y in ys:
            for a, b in prof: RV.append((x+a, y, top(y)+b)); G.append(.5 if b < .001 else .12)
        RF += [(k+6*j+q, k+6*j+(q+1) % 6, k+6*j+6+(q+1) % 6, k+6*j+6+q) for j in range(len(ys)-1) for q in range(6)]; RF += [tuple(range(k, k+6)), tuple(range(k+6*len(ys)-6, k+6*len(ys)))]
    for ya, yb in ((.0885, .0925), (.1695, .1735)):
        k = len(RV);
        for y, o in ((ya, .0), (ya+.0006, .0028), (yb-.0006, .0028), (yb, .0)):
            for x in (-.1025, .1025): RV.append((x, y, top(y)+o)); G.append(.15)
        RF += [(k, k+1, k+3, k+2), (k+2, k+3, k+5, k+4), (k+4, k+5, k+7, k+6)]
    _mesh('crt_ribs', RV, RF, abs_, root, smooth=False, attrs={'grime': G, 'edge': [0]*len(RV), 'touch': [0]*len(RV)})

    nx, nz = 56, 42; gw, gh = W+.006, H+.006
    def sheet(y0, k=1.):
        P = []
        for j in range(nz+1):
            for i in range(nx+1):
                x, z = gw*(i/nx-.5), gh*(j/nz-.5); P.append((x, y0+bulge(x, z)*k, ZC+z))
        return P
    A = sheet(.0085); B = sheet(.0175, .93); ng = len(A); q = lambda j, i: j*(nx+1)+i; Fr = [(q(j, i), q(j, i+1), q(j+1, i+1), q(j+1, i)) for j in range(nz) for i in range(nx)]
    ring = [q(0, i) for i in range(nx+1)]+[q(j, nx) for j in range(1, nz+1)]+[q(nz, i) for i in range(nx-1, -1, -1)]+[q(j, 0) for j in range(nz-1, 0, -1)]
    FG = Fr+[tuple(ng+x for x in f[::-1]) for f in Fr]+[(ring[i], ring[(i+1) % len(ring)], ring[(i+1) % len(ring)]+ng, ring[i]+ng) for i in range(len(ring))]
    uv = lambda c: (c.x/W+.5, (c.z-ZC)/H+.5)
    go = _mesh('crt_glass', A+B, FG, _glass(seed), root, attrs={'front': [1.]*ng+[0.]*ng}, uv=uv)
    for f in go.data.polygons: f.use_smooth = f.index < 2*len(Fr)
    pi = _mesh('crt_picture', sheet(.0181, .93), Fr, _picture(start, end, strength), root, uv=uv); go.visible_shadow = False
    _mesh('crt_back', [(-.125, .047, ZC-.095), (.125, .047, ZC-.095), (.125, .047, ZC+.095), (-.125, .047, ZC+.095)], [(0, 1, 2, 3)], dark, root)

    yf = -.0006
    for i, x in enumerate((.040, .066, .092)):
        _lathe(f'crt_well{i}', [(.0108, yf+.0008), (.0104, yf-.0003), (.0088, yf-.0003), (.0084, yf+.0008)], dark, root, (x, 0, .030))
        k = _lathe(f'crt_knob{i}', [(.0080, .0), (.0080, -.0075), (.0074, -.0088), (.0062, -.0093), (.0, -.0090)], black, root, (x, yf, .030), 96, .055, 24); k.rotation_euler.y = rnd.uniform(-2.2, 2.2)
        _mesh(f'crt_mark{i}', [(-.0004, -.00945, .0022), (.0004, -.00945, .0022), (.0004, -.0093, .0063), (-.0004, -.0093, .0063)], [(0, 1, 2, 3)], _flat('paint', (.62, .58, .48), .6), k)
    def block(name, w, h, d, r, mat, loc, bv=.0008):
        S_ = [(w, h, r, 0), (w, h, r, -d+bv), (w-bv*.6, h-bv*.6, r, -d+bv*.3), (w-2*bv, h-2*bv, max(r-bv, .0002), -d)]; V, F = [], []
        for a, b, c, y in S_: V += [(x, y, z) for x, z in _rr(a, b, c)]
        for j in range(3):
            for i in range(n): p, q_ = j*n+i, j*n+(i+1) % n; F.append((p, q_, q_+n, p+n))
        F.append(tuple(range(3*n, 4*n))); o = _mesh(name, V, F, mat, root, attrs={'grime': [.6]*n+[.2]*(3*n), 'edge': [0]*n+[.4]*n+[1]*n+[.2]*n, 'touch': [.5]*(4*n)}); o.location = loc; return o
    block('crt_powerwell', .0215, .0135, .0004, .002, dark, (.127, yf, .030), .0001); block('crt_power', .0195, .0115, .0042, .0018, abs_, (.127, yf, .030))
    led = _N('led'); led.bsdf((.02, .10, .03, 1), .25, Emission_Color=(.10, 1., .22, 1), Emission_Strength=2.5); _lathe('crt_led', [(.0016, 0), (.0016, -.0008), (.0011, -.0016), (.0, -.0019)], led.m, root, (.1105, yf, .030), 20)

    block('crt_plate', .040, .0095, .0007, .0012, steel, (-.118, yf, .031), .0002)
    t = bpy.data.curves.new('crt_name', 'FONT'); t.body = 'TELVANE'; t.size = .0068; t.align_x = 'CENTER'; t.align_y = 'CENTER'; t.extrude = .00012; t.space_character = 1.25; t.materials.append(black); o = bpy.data.objects.new('crt_name', t); root.users_collection[0].objects.link(o); o.parent = root; o.location = (-.118, yf-.0008, .031); o.rotation_euler.x = math.pi/2
    if tape:
        TV, TF = [], []; m = 26; r_ = random.Random(seed+5); edge_ = [r_.uniform(-.0012, .0012) for _ in range(8)]
        for i in range(m+1):
            s_ = i/m; x = -.029+.058*s_; lift = .0055*max(0, (s_-.80)/.20)**1.8+.00025*math.sin(s_*19)**2
            for k in range(8): z = -.0095+.019*k/7; TV.append((x+(edge_[k] if i in (0, m) else 0), -.00025-lift*(.6+.4*k/7), z))
        TF = [(i*8+k, i*8+k+1, i*8+k+9, i*8+k+8) for i in range(m) for k in range(7)]
        g = _N('tape'); co = g.n('TexCoord').outputs['Object']; mid = g.noise(co, 130, 5, .65); mp = g.n('Mapping'); g.put(co, mp.inputs[0]); mp.inputs['Scale'].default_value = (900, 1, 60); cr = g.noise(mp.outputs[0], 1, 3)
        g.bsdf(g.mix(g.ramp(mid, .35, .68), (.47, .35, .17, 1), (.20, .125, .055, 1)), .72, Normal=g.bump(cr, .00012, .8)); tp = _mesh('crt_tape', TV, TF, g.m, root); tp.location = (-.050, yf, .030); tp.rotation_euler.y = math.radians(-2.4)
        t = bpy.data.curves.new('crt_ink', 'FONT'); t.body = 'YARD'; f_ = os.path.join(HERE, '..', 'fonts', 'LXGWWenKaiTC-Regular.ttf')
        if os.path.exists(f_): t.font = bpy.data.fonts.load(f_, check_existing=True)
        t.size = .0165; t.shear = .15; t.align_x = 'CENTER'; t.align_y = 'CENTER'; t.offset = .0001; t.materials.append(_flat('ink', (.012, .014, .035), .6, dirt=.1)); o = bpy.data.objects.new('crt_ink', t); root.users_collection[0].objects.link(o); o.parent = root; o.location = (-.053, yf-.0007, .030); o.rotation_euler = (math.pi/2, math.radians(-1.), 0)

    for i, (x, y) in enumerate(((-.128, .03), (.128, .03), (-.085, .245), (.085, .245))):
        z1 = .0095 if y < .1 else .032; V = []; F = []
        for j, (r, z) in enumerate(((.0095, 0), (.0105, .0015), (.0095, z1))): V += [(r*math.cos(a*math.pi/12), r*math.sin(a*math.pi/12), z) for a in range(24)]
        F = [(j*24+a, j*24+(a+1) % 24, j*24+24+(a+1) % 24, j*24+24+a) for j in range(2) for a in range(24)]+[tuple(range(24))]; _mesh(f'crt_foot{i}', V, F, rubber, root).location = (x, y, 0)
    if cable:
        bz = CZ-.043;
        for nm, x, r in (('bnc', -.045, .0062), ('mains', .052, .0085)): _lathe('crt_'+nm, [(r, .0), (r, .012), (r*.75, .013), (r*.72, .027), (r*.4, .029), (0, .029)], steel if nm == 'bnc' else rubber, root, (x, .3215, bz-.02))
        _tube('crt_coax', [(-.045, .348, bz-.02), (-.047, .372, bz-.035), (-.062, .385, .030), (-.095, .372, .0034), (-.150, .335, .0034), (-.205, .350, .0034), (-.262, .392, .0034)], .0031, rubber, root)
        _tube('crt_lead', [(.052, .348, bz-.02), (.054, .378, bz-.04), (.062, .392, .028), (.090, .383, .0038), (.140, .398, .0038), (.196, .386, .0038), (.246, .404, .0038)], .0035, rubber, root)
    return root

def reflect(root, eye, u, v, dist=.9):
    """render script"""
    bpy.context.view_layer.update(); M = root.matrix_world; e = M.inverted() @ Vector(eye); x, z = (u-.5)*W, (v-.5)*H
    p = Vector((x, .0085+bulge(x, z), ZC+z)); n = Vector((x/RAD, -1, z/RAD)).normalized(); d = (e-p).normalized(); return M @ (p+(2*n.dot(d)*n-d)*dist)

def stage():
    """render script"""
    r = build(0, 6); d = bpy.data.lights.new('rake', 'AREA'); d.shape = 'DISK'; d.energy = 1.6; d.color = (1., .80, .56); d.size = .055; o = bpy.data.objects.new('rake', d); bpy.context.scene.collection.objects.link(o)
    o.location = reflect(r, Vector((-.02, .16, .15))+Vector((-.35, -1, .25)).normalized()*.65, .66, .93, .75); o.rotation_euler = (Vector((0, 0, .15))-o.location).to_track_quat('-Z', 'Y').to_euler(); return r
