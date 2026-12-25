"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
D = bpy.data; FELT = .7192; TAU = 2*math.pi
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(name, v, f, mat=None, smooth=True, uv=None):
    m = D.meshes.new(name); m.from_pydata([tuple(p) for p in v], [], f); m.validate(); m.update()
    if smooth: m.polygons.foreach_set('use_smooth', [True]*len(m.polygons))
    if uv:
        l = m.uv_layers.new()
        for q in m.loops: l.data[q.index].uv = uv[q.vertex_index]
    if mat: m.materials.append(mat)
    return link(D.objects.new(name, m))
class G:
    def __init__(s, n): s.m = D.materials.new(n); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.o = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, kind, out=0, props=None, **k):
        x = s.t.nodes.new('ShaderNode'+kind)
        for a, b in (props or {}).items(): setattr(x, a, b)
        for a, b in k.items():
            i = x.inputs[int(a[1:]) if a[1:].isdigit() else a.replace('_', ' ')]
            if hasattr(b, 'is_output'): s.t.links.new(b, i)
            else: i.default_value = (*b, 1) if hasattr(b, '__len__') and len(b) == 3 and i.type == 'RGBA' else b
        return x.outputs[out]
    def M(s, op, a, b=0.): return s.n('Math', props={'operation': op}, _0=a, _1=b)
    def R(s, v, a, b, c=0., d=1.): return s.n('MapRange', props={'interpolation_type': 'SMOOTHSTEP'}, Value=v, From_Min=a, From_Max=b, To_Min=c, To_Max=d)
    def nz(s, v, sc, det=3., r=.55, dist=0.): return s.n('TexNoise', Vector=v, Scale=sc, Detail=det, Roughness=r, Distortion=dist)
    def mixc(s, f, a, b):
        x = s.t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; I = [i for i in x.inputs if i.type == 'RGBA']
        for i, v in ((x.inputs[0], f), (I[0], a), (I[1], b)):
            if hasattr(v, 'is_output'): s.t.links.new(v, i)
            else: i.default_value = (*v, 1) if hasattr(v, '__len__') and len(v) == 3 else v
        return [o for o in x.outputs if o.type == 'RGBA'][0]
    def end(s, sh, disp=None): s.t.links.new(sh, s.o.inputs[0]); return s.m
def cached(f):
    def g(*a):
        k = f.__name__+repr(a)
        if k not in g.c or g.c[k].name not in D.materials: g.c[k] = f(*a)
        return g.c[k]
    g.c = {}; return g

def lathe(name, prof, mat, seg=96, wob=0., seed=0):
    v = []; f = []; n = len(prof)
    for i in range(seg):
        a = TAU*i/seg
        for r, z in prof: w = 1+wob*noise.noise(Vector((math.cos(a)*1.3+seed, math.sin(a)*1.3, z*40))); v.append((r*w*math.cos(a), r*w*math.sin(a), z))
    for i in range(seg):
        for k in range(n-1): a, b = i*n+k, ((i+1) % seg)*n+k; f.append((a, b, b+1, a+1))
    o = mesh(name, v, f, mat); return o

@cached
def m_glass():
    g = G('杯玻璃_近'); p = g.n('TexCoord', 3); s = g.n('Mapping', Vector=p, Scale=(1, 1, .45)); smear = g.R(g.nz(s, 95, 4, .6, 1.2), .50, .70); drip = g.R(g.nz(g.n('Mapping', Vector=p, Scale=(1, 1, .06)), 260, 2), .62, .74)
    r = g.M('ADD', .012, g.M('ADD', g.M('MULTIPLY', smear, .16), g.M('MULTIPLY', drip, .10))); b = g.n('Bump', Strength=.10, Distance=.0004, Height=g.nz(p, 45, 2)); fw = g.n('BsdfPrincipled', Base_Color=(.975, .985, .98), Roughness=r, IOR=1.51, Transmission_Weight=1., Normal=b)
    lp = g.n('LightPath', 1); return g.end(g.n('MixShader', _0=g.M('MULTIPLY', lp, .0), _1=fw, _2=g.n('BsdfTransparent', Color=(.8, .84, .82))))
@cached
def m_liquor(): g = G('茴香酒_近'); return g.end(g.n('BsdfPrincipled', Base_Color=(.97, .96, .92), Roughness=.0, IOR=1.36, Transmission_Weight=1.))
def glass(loc, flip=False, fill=0., beans=0, tilt=(0, 0), seed=1, rot=0.):
    """render script"""
    H = .065; R0, R1 = .0165, .0212; foot = .013; wall = .0021; prof = [(.00001, .0012), (.007, .0011), (.0115, .0006), (.0148, .0), (.0165, .0003), (.0172, .0010), (.0175, .0020)]
    for i in range(1, 13): u = i/12; prof.append((.0175+(R1-.0175)*u, .0020+(H-.0028-.0020)*u))
    prof += [(R1-.0001, H-.0012), (R1-.0006, H-.0002), (R1-.0011, H), (R1-.0017, H-.0004), (R1-wall, H-.0014)]
    inner = lambda z: (R0-wall-.0006)+(R1-wall-R0+wall+.0006)*((z-foot)/(H-foot))**1.1
    for i in range(12, 0, -1): z = foot+.004+(H-.0014-foot-.004)*i/12*.985; prof.append((inner(z), z))
    prof += [(inner(foot+.004)-.0007, foot+.0022), (inner(foot+.004)-.0025, foot+.0009), (inner(foot+.004)-.006, foot+.0002), (.00001, foot)]
    o = lathe('近杯', prof, m_glass(), 96, .004, seed)
    if fill:
        top = foot+.004+fill*(H-foot-.010); e = .00012; p = [(.00001, foot-e), (inner(foot+.004)-.006, foot-e+.0002), (inner(foot+.004)-.0025+e, foot+.0009), (inner(foot+.004)+e, foot+.004)]
        for i in range(1, 9): z = foot+.004+(top-foot-.004)*i/8; p.append((inner(z)+e, z))
        r = inner(top); p += [(r+e, top+.0011), (r-.0004, top+.0006), (r-.0012, top+.0002), (r-.003, top), (r*.5, top), (.00001, top)]
        q = lathe('近杯_酒', p, m_liquor(), 96, .0, seed); q.parent = o; rnd = random.Random(seed)
        for k in range(beans): b = bean((0, 0, 0), rnd.random()); a = TAU*k/3+.4; b.location = (.0062*math.cos(a), .0062*math.sin(a), top-.0006); b.rotation_euler = (rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(0, 6)); b.parent = o
    o.rotation_mode = 'XYZ'; o.rotation_euler = (math.pi*flip+tilt[0], tilt[1], rot); o.location = Vector(loc)+Vector((0, 0, H*flip+.0004)); return o

@cached
def m_bean(): g = G('咖啡豆_近'); p = g.n('TexCoord', 3); return g.end(g.n('BsdfPrincipled', Base_Color=g.mixc(g.nz(p, 420), (.020, .0085, .0035), (.060, .026, .010)), Roughness=g.R(g.nz(p, 300), .3, .7, .24, .5), Coat_Weight=.35, Coat_Roughness=.2, Normal=g.n('Bump', Strength=.5, Distance=.0003, Height=g.nz(p, 700, 5))))
def bean(loc, seed=0.):
    v = []; f = []; nu, nv = 40, 22
    for j in range(nv+1):
        t = math.pi*j/nv
        for i in range(nu):
            a = TAU*i/nu; x = .0056*math.cos(t); y = .0041*math.sin(t)*math.cos(a); z = .0034*math.sin(t)*math.sin(a)
            if z < 0: z *= .42; s = math.sin(x*520)*.00035; z += .0011*math.exp(-((y-s)/.00042)**2)*max(0, 1-(x/.0056)**4)+.0003*math.exp(-((y-s)/.0016)**2)
            q = noise.noise(Vector((x, y, z))*420+Vector((seed*9, 0, 0)))*.00016; v.append((x*(1+q*60), y+q, z+q))
    for j in range(nv):
        for i in range(nu): f.append((j*nu+i, j*nu+(i+1) % nu, (j+1)*nu+(i+1) % nu, (j+1)*nu+i))
    o = mesh('近豆', v, f, m_bean()); o.location = loc; return o
@cached
def m_chip(col, spot):
    g = G('筹码_近'); p = g.n('TexCoord', 3); x = g.t.nodes.new('ShaderNodeSeparateXYZ'); g.t.links.new(p, x.inputs[0]); a = g.n('Math', props={'operation': 'ARCTAN2'}, _0=x.outputs[1], _1=x.outputs[0]); k = g.R(g.M('SINE', g.M('MULTIPLY', a, 6.)), .72, .76); r = g.n('VectorMath', 1, {'operation': 'LENGTH'}, _0=g.n('CombineXYZ', X=x.outputs[0], Y=x.outputs[1])); k = g.M('MULTIPLY', k, g.R(r, .0143, .0145))
    d = g.nz(p, 130, 5, .65); c = g.mixc(k, col, spot); c = g.mixc(g.R(d, .48, .75, 0, .6), c, (.045, .038, .03)); return g.end(g.n('BsdfPrincipled', Base_Color=c, Roughness=g.R(d, .3, .7, .38, .62), Normal=g.n('Bump', Strength=.35, Distance=.0003, Height=g.nz(p, 900, 4))))
def chip(loc, tilt=(0, 0, 0), col=(.36, .028, .022), spot=(.62, .57, .46), seed=0):
    R, T = .0195, .0033; p = [(.00001, .0002), (.0135, .0002), (.0141, .0), (R-.0007, 0), (R-.0002, .0002), (R, .0007), (R, T-.0007), (R-.0002, T-.0002), (R-.0007, T), (.0141, T), (.0135, T-.0002), (.00001, T-.0002)]
    o = lathe('近筹码', p, m_chip(col, spot), 72, .006, seed); o.location = loc; o.rotation_euler = tilt; return o
def card(loc, a=0., bend=(.004, .002), src=None, face=None, seed=0):
    """render script"""
    w, h, r = .0315, .044, .0034; rnd = random.Random(seed); xs = [-w, -w+r*.12, -w+r*.4, -w+r]+[(-1+2*i/12)*(w-r) for i in range(1, 12)]+[w-r, w-r*.4, w-r*.12, w]; ys = [-h, -h+r*.12, -h+r*.4, -h+r]+[(-1+2*i/16)*(h-r) for i in range(1, 16)]+[h-r, h-r*.4, h-r*.12, h]; v = []; uv = []; box = (0, 0, 1, 1)
    if src and src.data.uv_layers: U = [tuple(q.uv) for q in src.data.uv_layers[0].data]; box = (min(u[0] for u in U), min(u[1] for u in U), max(u[0] for u in U), max(u[1] for u in U))
    c = rnd.choice(((1, 1), (-1, 1), (1, -1))); amp = rnd.uniform(.001, .005)
    for y in ys:
        for x in xs:
            X, Y = x, y; ex, ey = abs(x)-(w-r), abs(y)-(h-r)
            if ex > 0 and ey > 0:
                m = max(ex, ey); l = math.hypot(ex, ey); X = math.copysign(w-r+ex*m/l, x); Y = math.copysign(h-r+ey*m/l, y)
            z = bend[0]*(X/w)**2+bend[1]*(Y/h)**2; k = max(0, c[0]*X/w+c[1]*Y/h-1.45); z += amp*k*k*8+.0003*noise.noise(Vector((X*60, Y*60, seed)))
            v.append((X, Y, z)); uv.append((box[0]+(x/w+1)/2*(box[2]-box[0]), box[1]+(y/h+1)/2*(box[3]-box[1])))
    n = len(xs); f = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(len(ys)-1) for i in range(n-1)]
    o = mesh('近牌', v, f, src.data.materials[0] if src else None, uv=uv); o.modifiers.new('t', 'SOLIDIFY').thickness = .0003; o.location = loc; o.rotation_euler = (0, 0, a); return o
@cached
def m_ash():
    g = G('烟灰_近'); p = g.n('NewGeometry'); a = g.n('Attribute', 0, {'attribute_name': 'tint'}); c = g.n('VectorMath', 0, {'operation': 'MULTIPLY'}, _0=a, _1=g.mixc(g.nz(p, 5200, 3), (.55, .54, .53), (1.25, 1.25, 1.25)))
    return g.end(g.n('MixShader', _0=.18, _1=g.n('BsdfPrincipled', Base_Color=c, Roughness=.97, Normal=g.n('Bump', Strength=.5, Distance=.00005, Height=g.nz(p, 9000, 3))), _2=g.n('BsdfTranslucent', Color=c)))
def crumbs(c, r, n, seed=3):
    """render script"""
    rnd = random.Random(seed); v = []; f = []; tint = []; U = rnd.uniform; wipe = U(0, TAU)
    def add(P, F, col): k = len(v); v.extend(P); tint.extend([col]*len(P)); f.extend([tuple(k+a for a in q) for q in F])
    tufts = []
    for _ in range(max(4, n//24)): a = U(0, TAU); q = r*math.sqrt(rnd.random())*.92; tufts.append((c[0]+q*math.cos(a), c[1]+q*math.sin(a), wipe+rnd.gauss(0, .30), U(.03, .11)*r, rnd.random()**2))
    def place(loose):
        if rnd.random() < loose: a = U(0, TAU); q = r*math.sqrt(rnd.random()); return c[0]+q*math.cos(a), c[1]+q*math.sin(a), wipe
        x, y, a, l, _ = rnd.choices(tufts, [.3+t[4] for t in tufts])[0]; u = l*(rnd.expovariate(1.)-.4); w = rnd.gauss(0, l*.22)*(1+.5*abs(u)/l); return x+u*math.cos(a)-w*math.sin(a), y+u*math.sin(a)+w*math.cos(a), a
    def grey(): q = rnd.choices((U(.42, .62), U(.24, .42), U(.08, .2), U(.025, .06)), (4, 4, 1.6, .7))[0]; return (q, q*U(.955, .99), q*U(.90, .97))
    def lie(x, y, z, yaw, tip): m = Euler((rnd.gauss(0, tip), rnd.gauss(0, tip), yaw)).to_matrix(); o = Vector((x, y, FELT+z)); return lambda a, b, h: o+m @ Vector((a, b, h))
    def flake(x, y, yaw, s, col):
        T_ = lie(x, y, U(.0007, .0013), yaw, .35); k = rnd.randint(8, 13); e = U(.45, .95); sd = U(0, 99); st = U(0, TAU); ring = []
        for i in range(k): a = TAU*(i+U(-.32, .32))/k; q = s*(.62+.75*abs(noise.noise(Vector((math.cos(a)*1.4+sd, math.sin(a)*1.4, sd))))+U(-.16, .16)); ring.append((q*math.cos(a), q*e*math.sin(a)))
        bow = U(-.9, .9)/max(s, 1e-5)*.35; h = lambda a, b: bow*(a*math.cos(st)+b*math.sin(st))**2+rnd.gauss(0, s*.07); off = (U(-.2, .2)*s, U(-.2, .2)*s)
        P = [T_(a, b, h(a, b)) for a, b in ring]+[T_(off[0]+(a-off[0])*.5, off[1]+(b-off[1])*.5, h(a*.5, b*.5)) for a, b in ring]+[T_(*off, 0)]
        add(P, [(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)]+[(k+i, k+(i+1) % k, 2*k) for i in range(k)], col)
    def curl(x, y, yaw, l, col):
        T_ = lie(x, y, U(.0008, .0014), yaw+rnd.gauss(0, .5), .25); m = 9; w = l*U(.05, .14); b1, b2 = U(-2.6, 2.6), U(-1.6, 1.6); x_ = y_ = z_ = 0.; a = -b1/2; e = -b2/2; P = []
        for i in range(m+1):
            u = i/m; q = w*(.35+.65*math.sin(math.pi*min(1, .12+u*.8)))*U(.75, 1.2); tw = 1.5*u*b2; nx, ny = -math.sin(a), math.cos(a); P += [T_(x_+nx*q*math.cos(tw), y_+ny*q*math.cos(tw), z_+q*math.sin(tw)), T_(x_-nx*q*math.cos(tw), y_-ny*q*math.cos(tw), z_-q*math.sin(tw))]
            x_ += l/m*math.cos(a)*math.cos(e); y_ += l/m*math.sin(a)*math.cos(e); z_ += l/m*math.sin(e)*.5; a += b1/m; e += b2/m
        add(P, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(m)], col)
    def grit(x, y, s, col, z=.0008):
        T_ = lie(x, y, z, U(0, TAU), 1.5); L_ = [(0, 0, 1)]+[(.9*math.cos(TAU*i/5), .9*math.sin(TAU*i/5), .4) for i in range(5)]+[(.9*math.cos(TAU*(i+.5)/5), .9*math.sin(TAU*(i+.5)/5), -.45) for i in range(5)]+[(0, 0, -1)]; sx, sy, sz = U(.6, 1.3), U(.6, 1.2), U(.4, .9)
        add([T_(*(q*s*U(.65, 1.25)*k for q, k in zip(p_, (sx, sy, sz)))) for p_ in L_], [(0, 1+i, 1+(i+1) % 5) for i in range(5)]+[(1+i, 6+i, 1+(i+1) % 5) for i in range(5)]+[(1+(i+1) % 5, 6+i, 6+(i+1) % 5) for i in range(5)]+[(11, 6+(i+1) % 5, 6+i) for i in range(5)], col)
    for _ in range(int(n*.72)): x, y, a = place(.22); flake(x, y, a+rnd.gauss(0, .8), .0001+.0003*rnd.random()**1.6, grey())
    for _ in range(int(n*.22)): x, y, a = place(.25); curl(x, y, a, .0004+.0010*rnd.random()**2, grey())
    for _ in range(int(n*5)): x, y, a = place(.12); q = U(.12, .5); grit(x, y, U(.00002, .00007), (q, q*.975, q*.94), U(.0005, .0011))
    for _ in range(max(3, int(n*.07))): x, y, a = place(.5); q = U(.6, 1.3); grit(x, y, U(.00010, .00024), (.040*q, .020*q, .010*q))
    for _ in range(max(2, int(n*.022))):
        x, y, a = place(.8); a = U(0, TAU); l = U(.002, .007); m = 16; b = U(-3, 3); w = U(5e-6, 11e-6); col = rnd.choice(((.42, .40, .37), (.05, .05, .055), (.30, .28, .25), (.20, .035, .03))); P = []; z0 = U(.0010, .0014); ph = U(0, 9)
        for i in range(m+1):
            u = i/m; z = z0+.0005*math.sin(u*5+ph)*u; nx, ny = -math.sin(a), math.cos(a); P += [Vector((x+nx*w, y+ny*w, FELT+z)), Vector((x, y, FELT+z+w*1.7)), Vector((x-nx*w, y-ny*w, FELT+z))]; x += l/m*math.cos(a); y += l/m*math.sin(a); a += b/m+rnd.gauss(0, .12)
        add(P, [(3*i+q, 3*i+(q+1) % 3, 3*i+3+(q+1) % 3, 3*i+3+q) for i in range(m) for q in range(3)], col)
    o = mesh('近灰', v, f, m_ash(), False); at = o.data.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT')
    if len(o.data.vertices) == len(tint): at.data.foreach_set('color', np.array([(*q, 1.) for q in tint], np.float32).reshape(-1))
    return o

def felt_color(g, wet, p, hair=None):
    """render script"""
    big = g.nz(p, 5.5, 5, .6, .4); fine = g.nz(p, 1300, 2); c = g.mixc(g.R(big, .35, .68), (.012, .050, .030), (.030, .072, .046)); c = g.mixc(g.R(g.nz(p, 14, 4, .6, 1.), .55, .74, 0., .55), c, (.040, .036, .018)); c = g.mixc(g.R(fine, .35, .7, 0, .35), c, (.075, .12, .085)); W = 0.
    if not wet: return c, W
    k = g.t.nodes.new('ShaderNodeValue'); k.name = 'WETK'; k.outputs[0].default_value = 1.; k = k.outputs[0]; half = lambda v: g.M('SUBTRACT', v, .5)
    lobe = half(g.nz(p, 42, 3, .5)); rag = half(g.nz(p, 260, 3, .7)); thread = half(g.nz(p, 1700, 2, .6)); on = g.R(k, 0., .12)
    for x, y, r in wet:
        rk = g.M('MAXIMUM', g.M('MULTIPLY', k, r), .0004); d = g.n('VectorMath', 1, {'operation': 'DISTANCE'}, _0=g.n('VectorMath', 0, {'operation': 'MULTIPLY'}, _0=p, _1=(1, 1, 0)), _1=(x, y, 0))
        d = g.M('ADD', g.M('ADD', g.M('DIVIDE', d, rk), g.M('MULTIPLY', lobe, 1.0)), g.M('DIVIDE', g.M('ADD', g.M('MULTIPLY', rag, min(.010, r*.3)), g.M('MULTIPLY', thread, min(.006, r*.2))), rk))
        if hair is not None: d = g.M('ADD', d, g.M('DIVIDE', g.M('MULTIPLY', half(hair), min(.005, r*.18)), rk))
        W = g.M('MAXIMUM', W, g.M('MULTIPLY', g.R(d, .30, 1.08, 1., 0.), on))
    return g.mixc(W, c, g.n('VectorMath', 0, {'operation': 'MULTIPLY'}, _0=c, _1=(.40, .46, .43))), W
def wet_grow(keys):
    """render script"""
    for t in [m.node_tree for m in D.materials if m.node_tree]+list(D.node_groups):
        n = t.nodes.get('WETK')
        if n:
            for f, k in keys: n.outputs[0].default_value = k; n.outputs[0].keyframe_insert('default_value', frame=f)
def _press(o, off, wd):
    """render script"""
    for nm, ty, key, a in (('press', 'FLOAT_VECTOR', 'vector', off), ('wd', 'FLOAT', 'value', wd)): o.data.attributes.new(nm, ty, 'POINT').data.foreach_set(key, a.reshape(-1).astype(np.float32))
    t = D.node_groups.new('绒毛倒伏', 'GeometryNodeTree'); t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = lambda k: t.nodes.new(k); L = t.links.new; i, e, sp, a, w, k, mr, sc = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeSetPosition'), N('GeometryNodeInputNamedAttribute'), N('GeometryNodeInputNamedAttribute'), N('ShaderNodeValue'), N('ShaderNodeMapRange'), N('ShaderNodeVectorMath')
    a.data_type = 'FLOAT_VECTOR'; a.inputs[0].default_value = 'press'; w.data_type = 'FLOAT'; w.inputs[0].default_value = 'wd'; k.name = 'WETK'; k.outputs[0].default_value = 1.; sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'
    out = lambda n: next(s for s in n.outputs if s.enabled); L(k.outputs[0], sub.inputs[0]); L(out(w), sub.inputs[1]); L(sub.outputs[0], mr.inputs['Value']); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = .3; sc.operation = 'SCALE'; L(out(a), sc.inputs[0]); L(mr.outputs[0], sc.inputs['Scale'])
    L(i.outputs[0], sp.inputs['Geometry']); L(sc.outputs[0], sp.inputs['Offset']); L(sp.outputs[0], e.inputs[0]); o.modifiers.new('倒伏', 'NODES').node_group = t
def felt_fur(c, r=.16, n=90000, wet=(), clear=(), seed=5, length=.0011):
    """render script"""
    g = G('绒毛_近'); p = g.n('NewGeometry'); col, W = felt_color(g, wet, p, g.n('HairInfo', 5) if wet else None); W2 = g.M('MULTIPLY', W, g.R(g.nz(p, 330, 3), .30, .62, .25, 1.)) if wet else 0.
    b = g.n('BsdfPrincipled', Base_Color=col, Roughness=g.R(W2, 0, 1, .85, .30) if wet else .85, Sheen_Weight=g.R(W, 0, 1, .35, .05) if wet else .35, Sheen_Roughness=.4, Subsurface_Weight=.0); tr = g.n('BsdfTranslucent', Color=col); m = g.end(g.n('MixShader', _0=.22, _1=b, _2=tr))
    R = np.random.default_rng(seed); a = R.uniform(0, TAU, n); q = r*np.sqrt(R.random(n)); X = c[0]+q*np.cos(a); Y = c[1]+q*np.sin(a); K = np.ones(n, bool)
    for s in clear:
        if len(s) == 3: K &= (X-s[0])**2+(Y-s[1])**2 > s[2]**2
    X, Y = X[K], Y[K]; n = len(X); th = R.uniform(0, TAU, n)*.55+4*np.sin(X*23+Y*17)*.6+R.normal(0, .5, n); L = length*R.uniform(.35, 1.5, n); lift = R.uniform(.12, .75, n); wd = np.full(n, 9.)
    for x, y, rr in wet: wd = np.minimum(wd, np.hypot(X-x, Y-y)/rr)
    for s in clear:
        if len(s) == 4: q = np.hypot(X-s[0], Y-s[1]); lift[(q > s[2]) & (q < s[3])] *= .12
    P = np.zeros((n, 4, 3)); cur = R.normal(0, .9, n); off = np.zeros((n, 4, 3)); clump = 3*np.sin(X*900+Y*350)+2*np.sin(Y*1100)
    for k in range(4):
        u = k/3; t = th+cur*u; P[:, k, 0] = X+L*u*np.cos(t); P[:, k, 1] = Y+L*u*np.sin(t); P[:, k, 2] = FELT-.0001+L*lift*np.sin(u*1.9); t2 = t*.55+.45*clump; off[:, k, 0] = X+L*u*np.cos(t2)*1.1-P[:, k, 0]; off[:, k, 1] = Y+L*u*np.sin(t2)*1.1-P[:, k, 1]; off[:, k, 2] = -L*lift*np.sin(u*1.9)*.80
    h = D.hair_curves.new('绒毛'); h.add_curves([4]*n); h.points.foreach_set('position', P.reshape(-1).astype(np.float32)); rad = np.tile(np.array([13e-6, 12e-6, 10e-6, 5e-6]), n); (h.attributes.get('radius') or h.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', rad.astype(np.float32)); h.materials.append(m); o = link(D.objects.new('绒毛', h))
    if wet: _press(o, off, np.repeat(wd, 4))
    return o
def felt_top(table='C', wet=()):
    """render script"""
    o = D.objects[f'牌桌_{table}_绒布']; g = G('绒布_近'); p = g.n('NewGeometry'); c, W = felt_color(g, wet, p); o.data = o.data.copy(); o.data.materials.clear(); b = g.n('Bump', Strength=.7, Distance=.0005, Height=g.nz(p, 1500, 4, .7))
    o.data.materials.append(g.end(g.n('BsdfPrincipled', Base_Color=c, Roughness=g.R(W, 0, 1, .95, .48) if wet else .95, Sheen_Weight=g.R(W, 0, 1, .5, .1) if wet else .5, Normal=b))); return o
def key(loc, target, power=22, size=.07, kelvin=(1., .70, .40), name='KEY', spread=1.3):
    l = D.lights.new(name, 'AREA'); l.shape = 'DISK'; l.size = size; l.energy = power; l.color = kelvin; l.spread = spread; o = link(D.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
