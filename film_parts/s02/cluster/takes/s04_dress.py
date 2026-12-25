"""render script"""
import bpy, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
D = bpy.data; PI = math.pi; TAU = 2*PI
FELT = .7192
TABLES = {'P': (.22, 3.50, 0), 'C': (1.95, .35, 0), 'D': (-1.35, -2.15, 0), 'M': (2.35, 4.15, 0)}
COL = None; PH = {}
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 's04_props.blend')
def scans():
    """render script"""
    PH.clear()
    with D.libraries.load(LIB, link=False) as (a, b): b.objects = [n for n in a.objects if n.startswith('PH_')]; b.images = [n for n in a.images if n.startswith('PH_') and n not in D.images]
    for o in b.objects: PH[o.name[3:]] = o
def scan(name, loc, rz=0, scale=1, rx=0, parent=None, mats=None):
    o = D.objects.new('细节_'+name, PH[name].data); COL.objects.link(o); o.location = loc; o.rotation_euler = (rx, 0, rz); o.scale = (scale,)*3
    if parent: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o

class B:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.uv = []
    def add(s, v, f, m=0, uv=None, M=None):
        n = len(s.v); s.v += [tuple(M @ Vector(p)) for p in v] if M else [tuple(p) for p in v]
        for q in f:
            s.f.append([n+i for i in q]); s.m.append(m); s.uv += [uv[i] if uv else (0, 0) for i in q]
    avoid = ()
    def ann(s, c, r0, r1, m, i, n=40):
        v = []; uv = []
        for r in (r0, r1): v += [(c[0]+r*math.cos(TAU*k/n), c[1]+r*math.sin(TAU*k/n), c[2]) for k in range(n)]; uv += [(i+.5+.499*r/r1*math.cos(TAU*k/n), .5+.499*r/r1*math.sin(TAU*k/n)) for k in range(n)]
        s.add(v, [(k, n+k, n+(k+1) % n, (k+1) % n) for k in range(n)], m, uv)
    def quad(s, c, w, h, a=0, m=0, i=0, z=None):
        """render script"""
        ca, sa = math.cos(a), math.sin(a); e = .001
        if any(math.hypot(c[0]-x, c[1]-y) < r+max(w, h)*.71 for x, y, r in s.avoid): return
        s.add([(c[0]+x*w/2*ca-y*h/2*sa, c[1]+x*w/2*sa+y*h/2*ca, c[2]) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], m, [(i+e, e), (i+1-e, e), (i+1-e, 1-e), (i+e, 1-e)])
    def tube(s, path, rad, seg=8, m=0, cap=True, sq=1.):
        v = []; f = []; n = len(path); P = [Vector(p) for p in path]; r = rad if hasattr(rad, '__len__') else [rad]*n
        for i, p in enumerate(P):
            t = (P[min(i+1, n-1)]-P[max(i-1, 0)]).normalized(); a = t.orthogonal().normalized() if abs(t.z) > .9 else Vector((-t.y, t.x, 0)).normalized(); b = t.cross(a)
            v += [p+(a*math.cos(TAU*k/seg)+b*math.sin(TAU*k/seg)*sq)*r[i] for k in range(seg)]
        for i in range(n-1): f += [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for k in range(seg)]
        if cap: f += [tuple(range(seg))[::-1], tuple((n-1)*seg+k for k in range(seg))]
        s.add(v, f, m)
    def dome(s, c, rx, ry, h, a=0, seg=10, m=0, M=None, wob=0, seed=0, rings=((1, 0), (.93, .55), (.72, .88), (.38, 1))):
        """render script"""
        v = []; f = []
        for q, z in rings:
            for k in range(seg):
                t = TAU*k/seg; w = 1+wob*noise.noise(Vector((math.cos(t)*1.3+seed*3.7, math.sin(t)*1.3, seed*1.9))) if wob else 1
                x, y = rx*q*w*math.cos(t), ry*q*w*math.sin(t); v.append((c[0]+x*math.cos(a)-y*math.sin(a), c[1]+x*math.sin(a)+y*math.cos(a), c[2]+h*z))
        n = len(rings); v.append((c[0], c[1], c[2]+h*rings[-1][1]))
        for i in range(n-1): f += [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for k in range(seg)]
        f += [((n-1)*seg+k, (n-1)*seg+(k+1) % seg, n*seg) for k in range(seg)]; s.add(v, f, m, None, M)
    def box(s, lo, hi, m=0, bev=0, M=None):
        (a, b, c), (d, e, g) = lo, hi
        if not bev: s.add([(a, b, c), (d, b, c), (d, e, c), (a, e, c), (a, b, g), (d, b, g), (d, e, g), (a, e, g)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, None, M); return
        o = [(a+bev, b), (d-bev, b), (d, b+bev), (d, e-bev), (d-bev, e), (a+bev, e), (a, e-bev), (a, b+bev)]; cx, cy = (a+d)/2, (b+e)/2
        i = [(x+(bev if x < cx else -bev), y+(bev if y < cy else -bev)) for x, y in o]; v = [(x, y, c+bev) for x, y in o]+[(x, y, g-bev) for x, y in o]+[(x, y, g) for x, y in i]+[(x, y, c) for x, y in i]
        q = lambda p, r: [(p*8+k, p*8+(k+1) % 8, r*8+(k+1) % 8, r*8+k) for k in range(8)]; s.add(v, q(0, 1)+q(1, 2)+q(3, 0)+[tuple(range(16, 24)), tuple(range(24, 32))[::-1]], m, None, M)
    def obj(s, name, mats, smooth=True, parent=None, shadow=True):
        me = D.meshes.new('细节_'+name); me.from_pydata(s.v, [], s.f); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(s.uv, dtype='f').ravel()); me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', [smooth]*len(s.f))
        for m in mats: me.materials.append(m)
        o = D.objects.new('细节_'+name, me); COL.objects.link(o); o.visible_shadow = shadow
        if parent: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
        return o

class N:
    def __init__(s, name): s.m = D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
    @classmethod
    def of(cls, m): s = cls.__new__(cls); s.m = m; s.t = m.node_tree; return s
    def put(s, i, v):
        if v is None: return
        if hasattr(v, 'is_output'): s.t.links.new(v, i)
        else: i.default_value = (*v, 1) if hasattr(v, '__len__') and len(v) == 3 and i.type == 'RGBA' else v
    def n(s, kind, out=0, props=None, **k):
        x = s.t.nodes.new('ShaderNode'+kind)
        for a, b in (props or {}).items(): setattr(x, a, b)
        for a, b in k.items(): s.put(x.inputs[int(a[1:]) if a[0] == '_' and a[1:].isdigit() else a.replace('_', ' ')], b)
        return x.outputs[out]
    def M(s, op, a, b=0., c=None): return s.n('Math', props={'operation': op}, _0=a, _1=b, _2=c)
    def V(s, op, a, b=None): return s.n('VectorMath', out=1 if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else 0, props={'operation': op}, _0=a, _1=b)
    def R(s, v, a, b, c=0., d=1.): return s.n('MapRange', props={'interpolation_type': 'SMOOTHSTEP'}, Value=v, From_Min=a, From_Max=b, To_Min=c, To_Max=d)
    def noise(s, vec, scale, detail=2., rough=.5, dist=0.): return s.n('TexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    def scale(s, vec, xyz, loc=(0, 0, 0)): return s.n('Mapping', Vector=vec, Scale=xyz, Location=loc)
    def col(s, f, a, b):
        x = s.t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; I = [i for i in x.inputs if i.type == 'RGBA']; s.put(x.inputs[0], f); s.put(I[0], a); s.put(I[1], b); return [o for o in x.outputs if o.type == 'RGBA'][0]
    def mix(s, f, a, b): return s.n('MixShader', _0=f, _1=a, _2=b)
    def bump(s, h, strength=.3, dist=.001): return s.n('Bump', Strength=strength, Distance=dist, Height=h)
    def bsdf(s, col, rough=.5, metal=0., nrm=None, **k): return s.n('BsdfPrincipled', Base_Color=col, Roughness=rough, Metallic=metal, **({'Normal': nrm} if nrm else {}), **k)
    def clear(s, c=(1, 1, 1)): return s.n('BsdfTransparent', Color=c)
    def end(s, sh, vol=None): o = s.t.nodes.new('ShaderNodeOutputMaterial'); s.t.links.new(sh, o.inputs[0]); return s.m
    def pos(s): return s.n('NewGeometry')
    def obj(s): return s.n('TexCoord', out=3)
    def uv(s):
        """render script"""
        x = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(s.n('TexCoord', out=2), x.inputs[0]); u = s.M('FRACT', x.outputs[0]); i = s.M('FLOOR', x.outputs[0]); v = x.outputs[1]
        p = s.n('CombineXYZ', X=s.M('SUBTRACT', u, .5), Y=s.M('SUBTRACT', v, .5), Z=s.M('MULTIPLY', i, 3.17)); q = s.n('CombineXYZ', X=s.M('SUBTRACT', u, .5), Y=s.M('SUBTRACT', v, .5)); return p, s.M('MULTIPLY', s.V('LENGTH', q), 2.), i, u, v
def band(s, r, c, w): return s.R(s.M('ABSOLUTE', s.M('SUBTRACT', r, c)), 0., w, 1., 0.)
def mul(s, *a):
    x = a[0]
    for b in a[1:]: x = s.M('MULTIPLY', x, b)
    return x
def add(s, *a):
    x = a[0]
    for b in a[1:]: x = s.M('ADD', x, b)
    return s.M('MINIMUM', x, 1.)

def m_ring(name, col, rough, strength):
    s = N(name); p, r, i, u, v = s.uv(); w = s.M('MULTIPLY_ADD', s.noise(p, 3.2, 3), .16, -.08); r = s.M('ADD', r, w)
    a = add(s, mul(s, band(s, r, .80, .055), s.R(s.noise(p, 2.1, 1), .34, .62, .12, 1.)), mul(s, band(s, r, .70, .03), s.R(s.noise(p, 5.3, 1), .5, .7), .5), mul(s, s.R(r, .6, .82, .16, 0.), s.R(s.noise(p, 9, 3), .35, .7)))
    return s.end(s.mix(s.M('MULTIPLY', a, strength), s.clear(), s.bsdf(col, rough)))
def m_burn():
    s = N('烟烫洞'); p, r, i, u, v = s.uv(); r = s.M('ADD', r, s.M('MULTIPLY_ADD', s.noise(p, 7, 3), .34, -.17)); k = s.R(r, .20, .30, 1., 0.); a = add(s, s.R(r, .30, .42, 1., 0.), s.R(r, .3, .95, .62, 0.))
    c = s.col(k, s.col(s.R(r, .34, .7), (.030, .014, .006), (.16, .085, .022)), (.004, .0035, .003)); h = add(s, s.R(r, .18, .3), s.M('MULTIPLY', s.noise(p, 40, 2), .25))
    return s.end(s.mix(a, s.clear(), s.bsdf(c, s.R(r, .28, .4, .32, .95), nrm=s.bump(h, 1., .0012))))
def m_ash():
    s = N('烟灰抹痕'); p, r, i, u, v = s.uv(); g = s.scale(p, (3, 9, 1)); a = mul(s, s.R(r, .25, .98, 1., 0.), s.R(s.noise(g, 1.4, 5, .65), .42, .74), .62)
    return s.end(s.mix(a, s.clear(), s.bsdf(s.col(s.noise(p, 30, 2), (.10, .098, .092), (.42, .41, .39)), .95)))
def m_dent():
    s = N('绒布压痕'); p, r, i, u, v = s.uv(); a = add(s, mul(s, band(s, r, .84, .10), .55), mul(s, s.R(r, .5, .9, .30, 0.), s.R(s.noise(p, 4, 2), .3, .7)))
    return s.end(s.mix(a, s.clear(), s.bsdf((.022, .052, .036), .62)))
def m_stain():
    s = N('天花水渍'); p, r, i, u, v = s.uv(); r = s.M('ADD', r, s.M('MULTIPLY_ADD', s.noise(p, 2.6, 5, .55), .75, -.375)); g = s.noise(s.pos(), 38, 4)
    a = add(s, mul(s, band(s, r, .78, .045), .85), mul(s, band(s, r, .60, .035), .55), mul(s, band(s, r, .42, .05), .4), s.R(r, .1, .82, .30, .0)); a = mul(s, a, s.R(g, .25, .7, .55, 1.), s.R(r, .84, .98, 1., 0.))
    return s.end(s.mix(a, s.clear(), s.bsdf(s.col(s.R(r, .3, .8), (.20, .115, .045), (.11, .052, .017)), .95)))
def m_yellow():
    s = N('天花烟黄'); p, r, i, u, v = s.uv(); a = mul(s, s.R(r, .05, 1., 1., 0.), s.R(s.noise(s.pos(), 2.2, 5), .3, .75, .25, .75), .60); return s.end(s.mix(a, s.clear(), s.bsdf((.23, .125, .035), .9)))
def m_water(name='地上水', tint=(.62, .60, .56), rough=.03):
    s = N(name); f = s.n('Fresnel', IOR=1.34, Normal=s.bump(s.noise(s.pos(), 60, 2), .06, .0006)); sh = s.n('LightPath', out=1)
    return s.end(s.mix(mul(s, f, s.M('SUBTRACT', 1., sh)), s.clear(tint), s.n('BsdfGlossy', Roughness=rough, Color=(1, 1, 1))))
def m_print():
    s = N('湿鞋印'); p, r, i, u, v = s.uv(); x = s.M('SUBTRACT', u, .5); y = v
    def ell(cx, cy, a, b, q=1): return s.R(s.M('SQRT', s.M('ADD', s.M('POWER', s.M('ABSOLUTE', s.M('DIVIDE', s.M('SUBTRACT', x, cx), a)), 2), s.M('POWER', s.M('ABSOLUTE', s.M('DIVIDE', s.M('SUBTRACT', y, cy), b)), 2))), .88, 1., 1., 0.)
    k = add(s, ell(0, .68, .44, .29), ell(.02, .17, .33, .155)); tread = s.R(s.M('SINE', s.M('ADD', s.M('MULTIPLY', y, 118.), s.M('MULTIPLY', s.M('ABSOLUTE', x), 30.))), -.5, .1, .35, 1.)
    n = s.R(s.noise(p, 6, 5, .6), .36, .60); dry = s.R(s.M('MULTIPLY', i, .02), 0., 1., 1., .25); a = mul(s, k, tread, n, dry); f = s.n('Fresnel', IOR=1.36); wet = s.mix(f, s.bsdf((.034, .030, .025), .5), s.n('BsdfGlossy', Roughness=.05))
    return s.end(s.mix(s.M('MULTIPLY', a, .8), s.clear(), wet))
def m_simple(name, a, b, rough=.7, sc=60, bump=.3, bs=200, bd=.0006, metal=0., **k):
    s = N(name); o = s.obj(); return s.end(s.bsdf(s.col(s.R(s.noise(o, sc, 3), .35, .68), a, b), rough, metal, s.bump(s.noise(o, bs, 3), bump, bd), **k))
def m_smoke():
    s = N('烟带'); x = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(s.n('TexCoord', out=2), x.inputs[0]); u, v = x.outputs[0], x.outputs[1]
    t = s.n('Value'); t.node.name = 'T'; d = t.driver_add('default_value').driver; d.expression = 'frame/30'; q = s.n('CombineXYZ', X=s.M('MULTIPLY', u, 2.2), Y=s.M('SUBTRACT', s.M('MULTIPLY', v, 3.4), s.M('MULTIPLY', t, .55)), Z=s.M('FLOOR', s.M('MULTIPLY', v, .0)))
    e = s.M('POWER', s.M('SINE', s.M('MULTIPLY', s.M('FRACT', u), PI)), 1.5); fil = s.R(s.noise(s.scale(q, (4.5, .55, 1)), 1.6, 3, .55, .8), .30, .72, .18, 1.)
    a = mul(s, e, fil, s.R(v, 0., .015), s.R(v, .30, 1., 1., 0.), s.R(v, 0., .55, .30, .13)); sh = s.n('LightPath', out=1); a = mul(s, a, s.M('SUBTRACT', 1., s.M('MULTIPLY', sh, .8)))
    b = s.n('AddShader', _0=s.n('BsdfDiffuse', Color=(.42, .46, .54)), _1=s.n('BsdfTranslucent', Color=(.52, .55, .62))); return s.end(s.mix(a, s.clear(), b))

def remap(name, fn):
    old = D.materials.get(name)
    if not old: return
    m = old.copy(); m.name = name+'_旧'; s = N.of(m); out = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); sh = out.inputs[0].links[0].from_socket
    r = fn(s, sh)
    if r is not None: s.t.links.new(r, out.inputs[0])
    old.user_remap(m)
def img(s, name, vec, per_m, mean=None):
    """render script"""
    x = s.t.nodes.new('ShaderNodeTexImage'); x.image = D.images[name]; x.projection = 'BOX'; x.projection_blend = .25; s.put(x.inputs[0], s.scale(vec, (per_m,)*3)); return s.M('DIVIDE', x.outputs[0], mean) if mean else x.outputs[0]
def tone(s, c, f):
    x = s.t.nodes.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; s.put(x.inputs[0], c); s.put(x.inputs['Scale'], f); return x.outputs[0]
def over(s, b, h, strength, dist):
    """render script"""
    old = lnk(b.inputs['Normal']); bu = s.bump(h, strength, dist)
    if hasattr(old, 'is_output'): s.put(bu.node.inputs['Normal'], old)
    s.put(b.inputs['Normal'], bu)
def pbsdf(s): return next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED')
def lnk(i): return i.links[0].from_socket if i.is_linked else (i.default_value if not hasattr(i.default_value, '__len__') else tuple(i.default_value)[:3])
def chips(s, sh):
    o = s.V('ADD', s.obj(), s.n('CombineXYZ', X=s.M('MULTIPLY', s.n('ObjectInfo', out=5), 37.), Y=0., Z=0.)); a = s.noise(o, 46, 4, .62); g = s.noise(o, 5, 2); e = s.R(g, .40, .66, .10, -.02)
    pb = pbsdf(s); s.put(pb.inputs['Base Color'], tone(s, lnk(pb.inputs['Base Color']), s.M('POWER', img(s, 'PH_旧漆_色', o, 1.9, .272), 2.4))); s.put(pb.inputs['Roughness'], s.M('MULTIPLY_ADD', img(s, 'PH_旧漆_糙', o, 1.9), 1.5, -.33)); over(s, pb, img(s, 'PH_旧漆_高', o, 1.9), .5, .0012)
    a = s.M('SUBTRACT', a, e); bare = s.R(a, .615, .625); lip = s.R(a, .585, .60); rust = s.noise(o, 170, 3); nrm = s.bump(s.M('SUBTRACT', 1., bare), .7, .0004)
    st = s.bsdf(s.col(s.R(rust, .42, .6), (.42, .40, .37), (.13, .045, .016)), s.R(rust, .4, .6, .32, .85), s.R(rust, .42, .6, 1., 0.), nrm); return s.mix(bare, s.mix(s.M('MULTIPLY', lip, .8), sh, s.bsdf((.20, .15, .11), .7)), st)
def prints(s, sh):
    b = pbsdf(s); o = s.V('ADD', s.obj(), s.n('ObjectInfo', out=5)); vo = s.t.nodes.new('ShaderNodeTexVoronoi'); s.put(vo.inputs['Vector'], s.scale(o, (1, 1, .74))); vo.inputs['Scale'].default_value = 78; d = vo.outputs[0]
    c = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(vo.outputs[1], c.inputs[0]); edge = s.M('ADD', d, s.M('MULTIPLY_ADD', s.noise(o, 240, 2), .16, -.08)); k = mul(s, s.R(edge, .24, .42, 1., 0.), s.R(c.outputs[0], .55, .60), s.R(s.noise(o, 330, 3), .36, .60, .15, 1.))
    q = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(o, q.inputs[0]); arch = s.M('ADD', s.M('MULTIPLY', d, 55.), s.M('ADD', s.M('MULTIPLY', q.outputs[2], 5200.), s.M('MULTIPLY', s.noise(o, 120, 1), 26.))); rid = s.R(s.M('SINE', arch), -.4, .6, .35, 1.)
    run = s.R(s.noise(s.scale(o, (190, 190, 14)), 1., 2), .60, .74); r = b.inputs['Roughness']; old = lnk(r); s.put(r, add(s, old, mul(s, k, rid, .20), mul(s, run, .16)))
def film(s, sh):
    b = pbsdf(s); o = s.pos(); s.put(b.inputs['Thin Film Thickness'], s.R(s.noise(o, 75, 4, .6, 1.6), .25, .75, 150., 620.)); b.inputs['Thin Film IOR'].default_value = 1.46; b.inputs['Roughness'].default_value = .05
def liquor(s, sh):
    f = s.n('Fresnel', IOR=1.36); shd = s.n('LightPath', out=1); lw = s.n('LayerWeight', out=1, Blend=.35)
    return s.mix(mul(s, f, s.M('SUBTRACT', 1., shd)), s.clear(s.col(lw, (.93, .95, .90), (.66, .70, .62))), s.n('BsdfGlossy', Roughness=.01, Color=(1, 1, 1)))
def beadmat():
    s = N('水珠'); lw = s.n('LayerWeight', out=1, Blend=.55); f = s.n('Fresnel', IOR=1.34); shd = s.n('LightPath', out=1)
    return s.end(s.mix(mul(s, f, s.M('SUBTRACT', 1., shd)), s.clear(s.col(s.R(lw, .15, .85), (1, 1, 1), (.10, .10, .11))), s.n('BsdfGlossy', Roughness=.01, Color=(1, 1, 1))))
def pane(s, sh):
    nr = s.bump(s.noise(s.pos(), 7, 1), .28, .004)
    for n in s.t.nodes:
        if n.type in ('BSDF_GLOSSY', 'FRESNEL') and not n.inputs['Normal'].is_linked: s.put(n.inputs['Normal'], nr)
def dusty(s, sh):
    o = s.pos(); g = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(s.n('NewGeometry', out=1), g.inputs[0]); a = add(s, s.R(g.outputs[2], .2, .9), mul(s, s.R(s.noise(o, 9, 5, .6), .42, .72), .55)); return s.mix(a, sh, s.bsdf(s.col(s.noise(o, 200, 3), (.09, .066, .040), (.21, .17, .12)), .96))
def skin(s, sh):
    b = pbsdf(s); o = s.obj(); s.put(b.inputs['Base Color'], tone(s, lnk(b.inputs['Base Color']), s.R(img(s, 'PH_皮面_色', o, 2.6, .336), .6, 1.5, .55, 1.35))); s.put(b.inputs['Roughness'], s.R(img(s, 'PH_皮面_糙', o, 2.6), .15, .85, .30, .72)); over(s, b, img(s, 'PH_皮面_高', o, 2.6), .6, .0009)
def feltmat(s, sh):
    b = pbsdf(s); o = s.obj(); c = lnk(b.inputs['Base Color']); n = s.noise(o, 1500, 2, .7); m = s.noise(o, 520, 3); g = add(s, mul(s, n, .6), mul(s, m, .4)); w = s.M('POWER', img(s, 'PH_呢料_色', o, 3.65, .475), 3.6); s.put(b.inputs['Base Color'], tone(s, s.col(s.R(g, .34, .62), s.col(.30, c, (.006, .014, .009)), c), s.M('MULTIPLY', w, .82))); over(s, b, img(s, 'PH_呢料_高', o, 3.65), .4, .0009)
    old = lnk(b.inputs['Normal']); bu = s.bump(g, .55, .0005)
    if hasattr(old, 'is_output'): s.put(bu.node.inputs['Normal'], old)
    s.put(b.inputs['Normal'], bu); b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Roughness'].default_value = .45; b.inputs['Sheen Tint'].default_value = (.55, .75, .60, 1)

def frame_of(k):
    n = {'P': 'Paul', 'C': 'C', 'D': 'D', 'M': 'Mel'}[k]; o = D.objects['牌桌_%s_绒布' % n]; c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector())/8; a = o.matrix_world.to_euler().z
    q = [o.matrix_world @ v.co for v in o.data.vertices]; e = max(((x-y).length for x in q for y in q), default=1.1)/2**.5; return c.x, c.y, a, e/2-.014
def resting(k):
    """render script"""
    x, y, a, h = frame_of(k); R = []
    for o in bpy.context.scene.objects:
        if o.type not in ('MESH', 'CURVE') or o.name.startswith(('牌桌', '细节', '椅子')): continue
        b = [o.matrix_world @ Vector(c) for c in o.bound_box]; z = min(p.z for p in b)
        if not .70 < z < .745: continue
        lo = [min(p[i] for p in b) for i in (0, 1)]; hi = [max(p[i] for p in b) for i in (0, 1)]; c = ((lo[0]+hi[0])/2, (lo[1]+hi[1])/2)
        if abs(c[0]-x) < .5 and abs(c[1]-y) < .5: R.append((*c, max(hi[0]-lo[0], hi[1]-lo[1])/2, o.name))
    return R
def fuzz(k, n, near=()):
    """render script"""
    x, y, a, h = frame_of(k); g = np.random.default_rng(4100+ord(k)); p = g.uniform(-h, h, (n, 2)); m = np.arange(n)
    for (cx, cy, r, frac) in near:
        j = g.random(n) < frac; q = g.normal(0, r, (n, 2)); w = np.array([cx-x, cy-y]); w = np.array([w[0]*math.cos(a)+w[1]*math.sin(a), -w[0]*math.sin(a)+w[1]*math.cos(a)]); p[j] = np.clip(q[j]+w, -h, h)
    L = g.lognormal(math.log(.0017), .45, n).clip(.0007, .006); t = g.uniform(0, TAU, n)*.5+.6; t = np.where(g.random(n) < .5, t, g.uniform(0, TAU, n)); up = g.uniform(.12, .75, n); bend = g.normal(0, .9, n)
    P = np.zeros((n, 4, 3), 'f'); P[:, 0, :2] = p; P[:, 0, 2] = -.0004
    for i in range(1, 4):
        s = L/3; q = t+bend*(i/3); P[:, i, 0] = P[:, i-1, 0]+np.cos(q)*s; P[:, i, 1] = P[:, i-1, 1]+np.sin(q)*s; P[:, i, 2] = P[:, i-1, 2]+s*up*(1.25-.5*i)
    cu = D.hair_curves.new('细节_绒毛_'+k); cu.add_curves([4]*n); at = cu.attributes.get('position') or cu.attributes.new('position', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', P.ravel())
    r = np.repeat(g.uniform(.000014, .000034, n)[:, None], 4, 1)*np.array([1, .95, .8, .35]); ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', r.astype('f').ravel()); cu.materials.append(MAT['fuzz'])
    o = D.objects.new('细节_绒毛_'+k, cu); o.location = (x, y, FELT); o.rotation_euler.z = a; COL.objects.link(o); o.visible_shadow = True

def butt(b, R, c, a, tilt, L=None, bent=None, ash=True, lit=False):
    """render script"""
    L = L or R.uniform(.010, .026); r = .0039; k = R.uniform(-.9, .9) if bent is None else bent; pts = []; rad = []; q = a; p = Vector(c); el = tilt
    def step(d): nonlocal p; p = p+Vector((math.cos(q)*math.cos(el), math.sin(q)*math.cos(el), math.sin(el)))*d; return p.copy()
    F = [p.copy()]+[step(.0052) for _ in range(4)]; b.tube(F, [r*.96, r, r*.98, r, r*1.01], 10, 0, sq=R.uniform(.72, 1))
    Q = [p.copy()]; n = 6
    for i in range(n):
        q += k/n*R.uniform(.4, 1.8); el += R.uniform(-.12, .10); Q.append(step(L/n))
    b.tube(Q, [r*1.03]+[r*R.uniform(.80, 1.06) for _ in range(n)], 10, 1, sq=R.uniform(.62, .95)); C = [p.copy(), step(.0016), step(.0014)]; b.tube(C, [r*.95, r*.86, r*.5], 10, 4 if lit else 2)
    if ash: A = [p.copy()]+[step(.0022) for _ in range(R.randint(1, 5))]; b.tube(A, [r*.8*R.uniform(.7, 1) for _ in A], 8, 3)
    return p.copy()
def flakes(b, R, c, sp, n, z, m, size=(.0006, .0026)):
    for _ in range(n):
        x, y = R.gauss(c[0], sp), R.gauss(c[1], sp); s = R.uniform(*size)*R.uniform(.5, 1); a = R.uniform(0, TAU); q = R.randint(3, 5); h = s*R.uniform(.12, .5)
        v = [(x+s*R.uniform(.6, 1)*math.cos(a+TAU*i/q), y+s*R.uniform(.6, 1)*math.sin(a+TAU*i/q), z+R.uniform(0, h*.4)) for i in range(q)]+[(x, y, z+h)]; b.add(v, [(i, (i+1) % q, q) for i in range(q)], m)
def cards(b, R, spots):
    """render script"""
    src = [o for o in D.objects if o.name.startswith('牌') and o.type == 'MESH' and len(o.data.polygons) == 1 and o.active_material and o.active_material.name == '扑克牌']; src.sort(key=lambda o: o.name)
    if not src: return
    for (x, y, z, a, curl) in spots:
        me = R.choice(src).data; U = [tuple(me.uv_layers[0].data[i].uv) for i in range(4)]; P = [me.vertices[me.loops[i].vertex_index].co.copy() for i in range(4)]; e1, e2 = (P[1]-P[0]).length, (P[3]-P[0]).length; nx, ny = (4, 6) if e1 < e2 else (6, 4); v = []; uv = []; f = []
        for j in range(ny+1):
            for i in range(nx+1):
                s, t = i/nx, j/ny; px, py = (s-.5)*e1, (t-.5)*e2; l = (t if e2 > e1 else s)*2-1; h = curl*(l*l) if curl > 0 else -curl*(1-l*l); d = max(0, s+t-1.62); h += d*d*.05
                v.append((x+px*math.cos(a)-py*math.sin(a), y+px*math.sin(a)+py*math.cos(a), z+h+.0002)); w = [(1-s)*(1-t), s*(1-t), s*t, (1-s)*t]; uv.append((sum(w[q]*U[q][0] for q in range(4)), sum(w[q]*U[q][1] for q in range(4))))
        for j in range(ny): f += [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for i in range(nx)]
        b.add(v, f, 0, uv)
def BUTTS(): return [MAT[k] for k in ('filter', 'paper', 'char', 'ashbit', 'ember')]
def glass_spots(): return [(*(o.matrix_world.translation.xy), .0185) for o in D.objects if o.type == 'EMPTY' and o.name.startswith(('空杯_', '吧台空杯_', 'Mel的杯_倒'))]
def tables():
    R = random.Random(40417); dec = B(); dec.avoid = glass_spots(); bits = B(); card = B(); dm = [MAT['ring'], MAT['burn'], MAT['ash'], MAT['dent'], MAT['ring2']]; i = 0; top = FELT
    for k in 'PCDM':
        x, y, a, h = frame_of(k); rest = resting(k); lay = 0
        def loc(u, v): return x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a)
        def z(): nonlocal lay; lay += 1; return top+.00006+.000012*lay
        for _ in range(26 if k != 'M' else 10):
            u, v = R.uniform(-h, h)*.92, R.uniform(-h, h)*.92; w = R.choice((.040, .040, .042, .075)); dec.quad((*loc(u, v), z()), w, w, R.uniform(0, TAU), 3, i); i += 1
        for (cx, cy, r, nm) in rest:
            if '杯' not in nm or r > .06: continue
            for q in range(R.randint(1, 3) if k != 'M' else 1):
                d = R.uniform(.056, .085); t = R.uniform(0, TAU); w = .050*R.uniform(.98, 1.06)
                if q == 0: dec.ann((cx, cy, z()), .0187, w/2, 0, i); i += 1; continue
                dec.quad((cx+d*math.cos(t), cy+d*math.sin(t), z()), w, w, t, R.choice((0, 0, 4)), i); i += 1
        for _ in range({'P': 9, 'C': 11, 'D': 12, 'M': 2}[k]):
            u, v = R.uniform(-h, h)*.93, R.uniform(-h, h)*.93; w = R.choice((.052, .054, .068, .078)); dec.quad((*loc(u, v), z()), w, w, R.uniform(0, TAU), R.choice((0, 0, 4)), i); i += 1
        for _ in range({'P': 7, 'C': 9, 'D': 11, 'M': 1}[k]):
            e = R.random() < .45; u, v = (R.choice((-1, 1))*h*R.uniform(.86, .96), R.uniform(-h, h)*.8) if e else (R.uniform(-h, h)*.85, R.uniform(-h, h)*.85); w = R.uniform(.011, .017)
            if (Vector(loc(u, v))-Vector((.232, 3.27))).length < .04: continue
            dec.quad((*loc(u, v), z()), w*(2.1 if e else 1), w, a+R.uniform(-.3, .3) if e else R.uniform(0, TAU), 1, i); i += 1
        trays = [(cx, cy, nm) for (cx, cy, r, nm) in rest if nm.startswith('烟灰缸')]
        for (cx, cy, nm) in trays:
            loose, bits = bits, B()
            for _ in range(5):
                t = R.uniform(0, TAU); d = R.uniform(.07, .16); w = R.uniform(.03, .08); dec.quad((cx+d*math.cos(t), cy+d*math.sin(t), z()), w, w*.7, t, 2, i); i += 1
            flakes(loose, R, (cx, cy), .075, 130, top+.0002, 3); flakes(bits, R, (cx, cy), .016, 90, .7335, 3, (.001, .004)); flakes(bits, R, (cx, cy), .02, 26, .735, 2, (.0007, .002))
            for q in range(15 if k != 'P' else 9):
                t = R.uniform(0, TAU); d = R.uniform(.004, .030); lvl = .7375+.0042*(q//5); butt(bits, R, (cx+d*math.cos(t), cy+d*math.sin(t), lvl), t+R.uniform(1.6, 4.6), R.uniform(-.10, .30))
            t = {'P': 2.4, 'C': .9, 'D': 5.1}.get(k, 0); s0 = Vector((cx+.066*math.cos(t), cy+.066*math.sin(t), .7545)); tip = butt(bits, R, s0, t+PI-.12, -.13, .030, .02, True, True); SMOKE.append((tuple(tip), k)); hp = bits.obj('烟头堆_'+k, BUTTS(), parent=D.objects[nm].parent); bits = loose
        flakes(bits, R, (x, y), .22, 90 if k != 'M' else 20, top+.0002, 3, (.0004, .0013))
        if k in 'CD':
            for _ in range(2):
                u, v = R.uniform(-h, h)*.8, R.uniform(-h, h)*.8
                if all((Vector(loc(u, v))-Vector(q[:2])).length > q[2]+.03 for q in rest): butt(bits, R, (*loc(u, v), top+.0040), R.uniform(0, TAU), 0, ash=False)
    cards(card, R, [(2.21, .64, top+.0004, .7, .004), (1.70, .33, top+.0003, 2.3, -.003), (-1.62, -2.36, top+.0003, .4, .004), (-1.13, -1.86, top+.0004, 1.9, -.004), (-1.08, -1.90, top+.0012, 2.4, .003), (2.62, .92, .0012, 1.1, .005), (-.72, -2.62, .0012, .3, .004), (-.71, -2.05, .0010, 2.2, -.003)])
    dec.obj('绒布痕迹', dm, shadow=False); bits.obj('烟头和灰', BUTTS())
    s = B()
    for q in range(230): t = R.gauss(-.6, .5); d = .086+abs(R.gauss(0, .022)); x, y = .232+d*math.cos(t), 3.27+d*math.sin(t); e = R.uniform(.00018, .00042); s.box((x-e, y-e*.8, top), (x+e, y+e*.8, top+e*1.7), 0)
    for q in range(9): t = R.uniform(2.2, 4.4); d = R.uniform(.085, .15); e = R.uniform(.0008, .0026); s.dome((.232+d*math.cos(t), 3.27+d*math.sin(t), top), e, e*R.uniform(.8, 1), e*.22, 0, 12, 2)
    def packet(x, y, a, w, h, torn, seed):
        nx, ny = 14, 8; v = []; uv = []; ca, sa = math.cos(a), math.sin(a)
        for lay in (0, 1):
            for j in range(ny+1):
                for i in range(nx+1):
                    u, q = i/nx-.5, j/ny-.5; px, py = u*w, q*h
                    if torn and i == nx: px += .0022*noise.noise(Vector((j*1.7, seed, lay)))
                    puff = (.0016 if torn else .0034)*max(0, 1-(2*u)**4)*max(0, 1-(2*q)**4)*lay+.0006*noise.noise(Vector((u*9, q*6, seed+lay)))*(1-abs(2*u)**6)*(1 if lay else 0)
                    v.append((x+px*ca-py*sa, y+px*sa+py*ca, top+.0003+max(0, puff)+.0002*lay+(.0035*max(0, u-.32)*8*lay if torn else 0))); uv.append((i/nx, j/ny))
        n = (nx+1)*(ny+1); f = [(k*n+j*(nx+1)+i, k*n+j*(nx+1)+i+1, k*n+(j+1)*(nx+1)+i+1, k*n+(j+1)*(nx+1)+i) for k in (0, 1) for j in range(ny) for i in range(nx)]; s.add(v, f, 1, uv)
    packet(.345, 3.205, .5, .058, .034, True, 3); packet(.372, 3.262, -.35, .012, .034, True, 8); s.obj('糖和咖啡点', [MAT['sugar'], MAT['packet'], MAT['coffee']])
    m = D.materials.get('扑克牌')
    if m and card.f: card.obj('散牌', [m])
    fuzz('P', 52000, [(.232, 3.23, .10, .42)]); fuzz('C', 15000); fuzz('D', 11000); fuzz('M', 15000)

def ribbon_mesh(name, seed, H, w0, w1, mat, waves, n=54, strands=3):
    R = random.Random(seed); b = B(); rows = []; nc = 4
    for s in range(strands):
        ph = R.uniform(0, TAU); tw = R.uniform(1.5, 4.)*R.choice((-1, 1)); f = []; v = []; uv = []; hh = H*R.uniform(.7, 1)
        for i in range(n+1):
            q = (i/n)**1.25; w = (w0+(w1-w0)*q**1.25)*R.uniform(.97, 1.03)*(.55+.45*(s == 0)); th = ph+tw*q; dx, dy = (R.uniform(-1, 1)*0, 0); off = Vector((math.cos(ph*3)*.02*q, math.sin(ph*3)*.02*q, 0))*(H/.8)
            for c in range(nc+1): e = c/nc-.5; v.append((off.x+math.cos(th)*w*e, off.y+math.sin(th)*w*e, hh*q)); uv.append((min(.999, max(.001, c/nc))+s*2, q)); rows.append((q, e, th, w, hh*q, s))
        for i in range(n): f += [(i*(nc+1)+c, i*(nc+1)+c+1, (i+1)*(nc+1)+c+1, (i+1)*(nc+1)+c) for c in range(nc)]
        b.add(v, f, 0, uv)
    o = b.obj(name, [mat], shadow=False); o.shape_key_add(name='Basis'); V0 = np.array(b.v, 'f')
    for j, (k, om, A, ang) in enumerate(waves):
        for part in (0, 1):
            K = o.shape_key_add(name=f'w{j}{part}'); K.slider_min = -1; K.slider_max = 1; co = V0.copy()
            for i, (q, e, th, w, z, s) in enumerate(rows):
                p = k*z+s*.35+j*1.7; g = math.sin(p) if part == 0 else -math.cos(p); m = A*(q**.95)*g; co[i, 0] += m*math.cos(ang); co[i, 1] += m*math.sin(ang); m2 = .75*w*e*g*min(1, q*6); co[i, 0] += -math.sin(th)*m2; co[i, 1] += math.cos(th)*m2
            K.data.foreach_set('co', co.ravel()); d = K.driver_add('value').driver; d.expression = f"{'cos' if part == 0 else 'sin'}(frame*{om/30:.5f})"
    return o
def smoke():
    W = [(9., 2.1, .030, .4), (17., 4.3, .014, 2.0), (31., 7.9, .006, 3.6)]; base = [ribbon_mesh('烟A', 11, .95, .0014, .085, MAT['smoke'], W), ribbon_mesh('烟B', 23, .80, .0013, .070, MAT['smoke'], [(11., 2.5, .024, 1.4), (19., 4.9, .012, 3.0), (27., 6.8, .006, 5.)])]
    for i, (p, k) in enumerate(SMOKE):
        o = base[i] if i < 2 else D.objects.new('细节_烟_'+k, base[0].data)
        if i >= 2: COL.objects.link(o); o.visible_shadow = False
        o.location = p; o.rotation_euler.z = i*2.2; o.scale = (1, 1, 1-.08*i)
    st = ribbon_mesh('蒸汽', 37, .34, .004, .10, MAT['steam'], [(16., 6.5, .012, .8), (29., 12.3, .006, 2.6)], n=30); st.location = (-3.125, .423, 1.078); st.rotation_euler = (.9, .15, 0)
    s2 = D.objects.new('细节_蒸汽_阀', st.data); COL.objects.link(s2); s2.location = (-3.36, .06, 1.42); s2.scale = (.8, .8, .9); s2.visible_shadow = False

def on_floor_ok(x, y, pad=0.):
    if (x-.35)**2+(y-.15)**2 < (1.02+pad)**2 or (x-2.95)**2+(y+3.30)**2 < (.70+pad)**2: return False
    return abs(x) < 3.5 and abs(y) < 5.5
def floor():
    R = random.Random(40423); pr = B(); w = B(); sl = B(); lit = B(); n = 0
    def walk(pts, step=.62, start=0):
        nonlocal n
        P = [Vector(p) for p in pts]; d = 0; side = 1; idx = start
        for a, b in zip(P, P[1:]):
            L = (b-a).length; u = (b-a)/L; an = math.atan2(u.y, u.x)
            while d < L:
                p = a+u*d+Vector((-u.y, u.x))*.085*side+Vector((R.uniform(-.03, .03), R.uniform(-.03, .03)))
                if on_floor_ok(p.x, p.y, .1): pr.quad((p.x, p.y, .0006+.00001*n), .108, .295, an-PI/2+R.uniform(-.16, .16)-side*.08, 0, min(49, int(idx))); n += 1
                if idx < 22 and R.random() < .75 and on_floor_ok(p.x, p.y, .1):
                    for _ in range(R.randint(1, 4)):
                        x, y = p.x+R.gauss(0, .07), p.y+R.gauss(0, .07); s = R.uniform(.003, .013); w.dome((x, y, .0007), s, s*R.uniform(.6, 1), .0007+s*.05, R.uniform(0, PI), 12, 0, None, .35, R.random()*50)
                d += step*R.uniform(.9, 1.1); side = -side; idx += 1.6
            d -= L
    walk([(1.92, -5.15), (1.35, -3.9), (-.35, -2.6)]); walk([(1.80, -5.2), (1.25, -3.6), (1.42, -.9), (1.30, .9), (.95, 2.4)], start=4); walk([(2.02, -5.1), (1.0, -4.2), (-.9, -.7), (-1.25, 1.6)], start=8); walk([(1.7, -4.9), (.4, -4.5), (-1.6, -4.6)], start=10)
    for _ in range(26):
        x, y = R.gauss(1.75, .55), R.gauss(-4.45, .5)
        if on_floor_ok(x, y, .1) and y > -5.5: s = R.uniform(.03, .12); w.dome((x, y, .0006), s, s*R.uniform(.45, .9), .0011, R.uniform(0, PI), 34, 0, None, .75, R.random()*50, ((1, 0), (.975, .6), (.93, .95), (.5, 1)))
    for (x, y) in ((3.30, -4.15), (3.22, -4.35), (3.36, -4.62), (3.12, -4.75), (3.05, -4.25)):
        s = R.uniform(.05, .11); w.dome((x, y, .0006), s, s*.7, .0011, R.uniform(0, PI), 34, 0, None, .7, x*9+y*7, ((1, 0), (.975, .6), (.93, .95), (.5, 1)))
        for _ in range(9): q = R.uniform(.002, .006); w.dome((x+R.gauss(0, .1), y+R.gauss(0, .1), .0006), q, q, .0008, 0, 10, 0)
    for _ in range(85):
        x, y = R.gauss(1.75, .42), R.gauss(-4.72, .38)
        if not on_floor_ok(x, y) or y < -5.45 or (abs(x-1.75) < .28 and y < -4.35 and R.random() < .8): continue
        s = R.uniform(.007, .034)*R.uniform(.5, 1); h = s*R.uniform(.25, .5); sl.dome((x, y, .0004+(.0138 if 1.36 < x < 2.42 and y < -4.76 else 0)), s, s*R.uniform(.5, 1), h, R.uniform(0, PI), 14, 0, None, .8, R.random()*90, ((1, 0), (.96, .35), (.78, .7), (.45, .92), (.2, 1)))
        if s > .011: w.dome((x, y, .0005), s*1.7, s*1.5, .0009, 0, 22, 0, None, .6, R.random()*50, ((1, 0), (.97, .6), (.9, 1), (.5, 1)))
    for (x, y) in ((1.45, -.55), (2.55, -.35), (-.62, -1.55), (-1.95, -1.52), (-.55, -2.95), (.95, 3.05), (-.42, 2.86), (2.86, .55), (1.18, 1.35)): butt(lit, R, (x+R.gauss(0, .05), y+R.gauss(0, .05), .0040), R.uniform(0, TAU), 0, ash=False)
    for (x, y) in ((1.5, -.6), (-.7, -1.6), (.95, 3.0), (-1.9, -1.5)): flakes(lit, R, (x, y), .11, 40, .0004, 3)
    for _ in range(170):
        e = R.random(); x, y = (R.choice((-1, 1))*(3.55-abs(R.gauss(0, .06))), R.uniform(-5.4, 5.4)) if e < .6 else (R.uniform(-3.3, 3.3), 5.55-abs(R.gauss(0, .06)))
        flakes(lit, R, (x, y), .004, 2, .0004, 2 if e < .3 else 3, (.001, .004))
    pr.obj('湿鞋印', [MAT['print']], shadow=False); w.obj('地上水', [MAT['water']], shadow=False); sl.obj('雪泥', [MAT['slush']]); lit.obj('地上碎屑', [MAT['filter'], MAT['paper'], MAT['char'], MAT['ashbit'], MAT['ember']])

def ceiling():
    R = random.Random(40431); st = B(); z = 2.4596
    for i, (x, y, w, h) in enumerate(((-1.95, 4.15, 1.25, 1.0), (-1.55, 3.65, .7, .55), (1.9, -3.1, 1.5, 1.05), (2.75, -2.35, .8, .7), (-2.7, -3.9, 1.3, 1.1), (1.15, 1.25, .75, .6), (-.95, .55, .9, .8), (2.9, 3.0, 1.0, 1.3))): st.quad((x, y, z-.0001*i), w, h, R.uniform(0, TAU), 0, i)
    for i, (x, y, w) in enumerate(((.22, 3.5, 3.0), (1.95, .35, 2.6), (-1.35, -2.15, 2.6), (-1.6, 2.4, 2.4), (2.3, 4.2, 1.8))): st.quad((x, y, z-.0012-.0001*i), w, w, R.uniform(0, TAU), 1, i+20)
    st.obj('天花污渍', [MAT['stain'], MAT['yellow']], shadow=False)
    fl = B(); web = B()
    for i in range(5):
        y0 = (-4.24, -2.11, .02, 2.15, 4.28)[i]
        for _ in range(4):
            x = .35+R.choice((-1, 1))*R.uniform(.045, .066); y = y0+R.uniform(-.55, .55); M = Matrix.Translation((x, y, 2.3985)) @ Euler((PI+R.uniform(-.5, .5), R.uniform(-.4, .4), R.uniform(0, TAU))).to_matrix().to_4x4()
            fl.tube([M @ Vector(p) for p in ((-.0036, 0, 0), (-.0026, 0, .0004), (-.0008, 0, .0006), (.0010, 0, .0006), (.0024, 0, .0004))], [.0004, .0012, .0015, .0013, .0005], 7, 0); fl.dome((.0030, 0, -.0004), .0009, .0011, .0014, M=M, seg=7, m=0)
            for s in (-1, 1):
                fl.add([(0, 0, .0016), (-.0022, s*.0016, .0017), (-.0052, s*.0022, .0012), (-.0044, s*.0005, .0014)], [(0, 1, 2, 3)], 1, None, M)
                for q in (-.0012, .0002, .0014): fl.tube([M @ Vector(p) for p in ((q, s*.0008, 0), (q*1.3, s*.0022, -.0008), (q*1.1, s*.0014, -.0024))], .00009, 3, 0, False)
        for e in (-1, 1):
            c = Vector((.35, y0+e*.625, 2.405))
            for _ in range(9):
                a = c+Vector((R.uniform(-.07, .07), R.uniform(-.01, .01), R.uniform(-.045, .0))); b = c+Vector((R.uniform(-.10, .10), e*R.uniform(.03, .16), .0545)); m = (a+b)/2-Vector((0, 0, R.uniform(.004, .016))); web.tube([a, (a+m)/2-Vector((0, 0, .002)), m, (b+m)/2-Vector((0, 0, .002)), b], R.uniform(.00012, .0003), 3, 0, False)
    fl.obj('死虫', [MAT['fly'], MAT['wing']]); web.obj('蛛网', [MAT['web']], shadow=False)
    pan = B(); cx, cy = -2.42, 4.62; prof = [(.105, .002), (.118, .006), (.150, .085), (.156, .090), (.160, .088), (.158, .084), (.151, .081), (.121, .010), (.105, .0045)]; seg = 40; v = []; f = []
    for r, z_ in prof:
        for k in range(seg): t = TAU*k/seg; d = 1+.012*math.sin(2*t+1)-.05*max(0, math.cos(t-2))**12*(r > .13); v.append((cx+r*d*math.cos(t), cy+r*d*math.sin(t), z_))
    n = len(prof); f = [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for i in range(n-1) for k in range(seg)]+[tuple(range((n-1)*seg, n*seg)), tuple(range(seg))[::-1]]; pan.add(v, f, 0); pan.add([(cx+.135*math.cos(TAU*k/seg), cy+.135*math.sin(TAU*k/seg), .046) for k in range(seg)], [tuple(range(seg))], 1); pan.obj('接水盆', [MAT['enamel'], MAT['water']])
    dr = B(); dr.dome((0, 0, -.0028), .0026, .0026, .0062, seg=10, rings=((.35, .02), (.85, .22), (1, .42), (.7, .68), (.3, .9))); o = dr.obj('水滴', [MAT['bead']]); T = 'fmod(frame/30+1.1,2.9)'; o.location = (cx, cy, 2.41)
    o.driver_add('location', 2).driver.expression = f'max(0.046,2.41-4.905*pow(max(0,{T}-2.1),2))'
    for i in range(3): o.driver_add('scale', i).driver.expression = f'min(1,{T}/2.0)*(1 if {T}<2.79 else 0)'
    rg = B(); pr = [(.0, .0), (.72, .0), (.82, .0016), (.92, 0), (1., .0)]; vv = [(r*math.cos(TAU*k/32), r*math.sin(TAU*k/32), h) for r, h in pr[1:] for k in range(32)]; rg.add(vv, [(i*32+k, i*32+(k+1) % 32, (i+1)*32+(k+1) % 32, (i+1)*32+k) for i in range(3) for k in range(32)]); o = rg.obj('水圈', [MAT['water']]); o.location = (cx, cy, .0464)
    for i in range(2): o.driver_add('scale', i).driver.expression = f'0.002+0.125*min(1,fmod(frame/30+1.1+0.105,2.9)*1.7)'
    o.scale.z = .5

def bar():
    o = next((o for o in bpy.context.scene.objects if o.type == 'MESH' and o.active_material and o.active_material.name.startswith('吧台面') and o.dimensions.y > 2.5 and (o.matrix_world @ Vector(o.bound_box[1])).x > -2.4), None)
    if not o: return
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]; z = max(p.z for p in b)+.0002; x0, x1 = min(p.x for p in b)+.04, max(p.x for p in b)-.04; y0, y1 = min(p.y for p in b)+.05, max(p.y for p in b)-.05; R = random.Random(40439); d = B(); d.avoid = glass_spots()+[(p.x, p.y, max(q.dimensions.x, q.dimensions.y)/2+.004) for q in bpy.context.scene.objects if q.type == 'MESH' and not q.hide_render and not q.name.startswith('细节') and q.dimensions.x < .5 for p in [sum((q.matrix_world @ Vector(c) for c in q.bound_box), Vector())/8] if z < p.z < z+.25 and max(q.dimensions) < .5]
    for i in range(34): w = R.choice((.052, .052, .056, .074, .08)); d.quad((R.uniform(x0+.03, x1-.03), R.uniform(y0, y1), z+.00001*i), w, w, R.uniform(0, TAU), R.choice((0, 0, 1)), i)
    for i in range(7): d.quad((R.uniform(x0, x1), R.uniform(y0, y1), z+.0005), .014, .013, 0, 2, 60+i)
    for i in range(190):
        L = R.uniform(.02, .10)*(1 if R.random() < .85 else 3); a = PI/2+R.gauss(0, .55); c = R.gauss(0, 1.4); x, y = R.uniform(x0, x1), R.uniform(y0, y1); w = R.uniform(.00012, .00045); v = []; q = 5
        for j in range(q+1):
            t = a+c*L*(j/q)*3; e = w*math.sin(PI*(j+.2)/(q+.4)); nx, ny = -math.sin(t), math.cos(t); v += [(x+nx*e, y+ny*e, z+.0003), (x-nx*e, y-ny*e, z+.0003)]; x += math.cos(t)*L/q; y += math.sin(t)*L/q
        if x0-.03 < x < x1+.03 and y0 < y < y1: d.add(v, [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(q)], 3 if R.random() < .7 else 4)
    for i in range(46):
        x, y = R.gauss(-1.86, .10), R.gauss(R.choice((1.62, 2.40, 3.2)), .12); s = R.uniform(.0012, .0045)
        if x0 < x < x1: d.dome((x, y, z), s, s*R.uniform(.75, 1), s*.36, R.uniform(0, PI), 12, 5)
    d.obj('吧台磨痕', [MAT['ringw'], MAT['ring3'], MAT['burn'], MAT['scr'], MAT['scrd'], MAT['bead']], shadow=False)

def m_pane(name, clean=1.):
    s = N(name); p, r, i, u, v = s.uv(); q = s.V('ADD', s.n('CombineXYZ', X=s.M('MULTIPLY', u, 1.17), Y=s.M('MULTIPLY', v, 1.42), Z=0.), s.n('CombineXYZ', X=s.M('MULTIPLY', i, 5.3), Y=0., Z=0.)); e = s.M('MINIMUM', s.M('MINIMUM', u, s.M('SUBTRACT', 1., u)), s.M('SUBTRACT', 1., v))
    n = s.noise(q, 1.7, 5, .6, .5); fog = add(s, s.R(s.M('ADD', v, s.M('MULTIPLY_ADD', n, 1.3, -.65)), .08, .92, .95, .20), s.R(e, .0, .16, .45, 0.)); run = s.R(s.noise(s.scale(q, (52, 1.0, 1)), 1., 3, .55, .7), .58, .70); run = mul(s, run, s.R(v, .55, .95, 1., .1)); wipe = mul(s, s.R(s.noise(s.n('Mapping', Vector=q, Rotation=(0, 0, .5), Scale=(1.1, 3.0, 1)), 1.3, 2), .60, .70), .6)
    fine = s.R(s.noise(q, 420, 1), .3, .7, .75, 1.); fog = mul(s, fog, fine, s.M('SUBTRACT', 1., mul(s, run, .55)), s.M('SUBTRACT', 1., wipe)); dirt = mul(s, s.R(s.noise(q, 16, 5, .65), .52, .8), .25)
    fogsh = s.n('AddShader', _0=s.n('BsdfTranslucent', Color=(.34, .37, .41)), _1=s.n('BsdfDiffuse', Color=(.05, .055, .06))); thru = s.clear((.50, .47, .42)); body = s.mix(s.M('MULTIPLY', add(s, fog, dirt), .62), thru, fogsh); fr = s.n('Fresnel', IOR=1.5, Normal=s.bump(s.noise(q, 3, 1), .10, .01)); sh = s.n('LightPath', out=1)
    return s.end(s.mix(mul(s, fr, s.M('SUBTRACT', 1., sh), s.R(fog, .2, .9, 1., .35)), body, s.n('BsdfGlossy', Roughness=s.R(fog, .1, .8, .02, .30), Color=(1, 1, 1))))
def m_lit(name, c, e, stripes=False):
    s = N(name); p, r, i, u, v = s.uv(); f = s.R(s.M('SINE', s.M('ADD', s.M('MULTIPLY', u, 46.), s.M('MULTIPLY', s.noise(p, 3, 1), 7.))), -1., 1., .55, 1.); g = s.R(s.V('DISTANCE', p, s.n('CombineXYZ', X=.12, Y=-.2, Z=s.M('MULTIPLY', i, 3.17))), .05, .8, 1., .18); return s.end(s.n('Emission', Color=c, Strength=mul(s, f, g, e)))
def m_halo(name, c, e):
    s = N(name); f = s.M('POWER', s.M('SUBTRACT', 1., s.n('LayerWeight', out=1, Blend=.5)), 3.2); cam = s.n('LightPath', out=0); return s.end(s.n('AddShader', _0=s.clear(), _1=s.n('Emission', Color=c, Strength=mul(s, f, e, cam))))
def snowed(m):
    s = N.of(m); out = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL'); g = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(s.n('NewGeometry', out=1), g.inputs[0]); k = s.R(s.M('ADD', g.outputs[2], s.M('MULTIPLY_ADD', s.noise(s.pos(), 7, 4), .5, -.25)), .45, .62); s.t.links.new(s.mix(k, out.inputs[0].links[0].from_socket, s.bsdf((.70, .72, .77), .7)), out.inputs[0])
def street(take):
    for n in ('黑膜0', '黑膜1', '黑膜2', '门_黑膜', '窗外挡光'):
        o = D.objects.get(n)
        if o: o.hide_render = o.hide_viewport = True
    R = random.Random(40447); g = B(); e = .001; Y = -5.650
    for i, (a, b) in enumerate(((-2.8755, -1.708), (-1.6585, -.4915), (-.4415, .7205))): g.add([(a, Y, .645), (b, Y, .645), (b, Y, 2.095), (a, Y, 2.095)], [(3, 2, 1, 0)], 0, [(i+e, e), (i+1-e, e), (i+1-e, 1-e), (i+e, 1-e)])
    g.obj('夜窗', [MAT['pane']], False); piv = D.objects.get('DOOR_pivot'); g = B(); g.add([(1.565, -5.640, 1.005), (2.255, -5.640, 1.005), (2.255, -5.640, 1.995), (1.565, -5.640, 1.995)], [(3, 2, 1, 0)], 0, [(7+e, e), (8-e, e), (8-e, 1-e), (7+e, 1-e)]); g.obj('门玻璃', [MAT['pane']], False, piv)
    M = Matrix.Translation((0, 0, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    def beads(x0, x1, z0, z1, y, n, name, par=None):
        b = B(); k = 0
        while k < n:
            x, z = R.uniform(x0, x1), z0+(z1-z0)*R.random()**1.35; s = R.choice((.0010, .0014, .0020, .0030, .0042)); T = Matrix.Translation((x, y, z)) @ M; q = s*R.uniform(1., 1.7); b.dome((0, 0, 0), s, q, s*.55, 0, 8 if s < .002 else 12, 0, T, .25, k, ((1, 0), (.86, .6), (.45, 1))); k += 1
            if s > .003 and R.random() < .55:
                zz = z; xx = x
                for _ in range(R.randint(5, 14)): zz += R.uniform(.006, .02); xx += R.gauss(0, .0012); r = R.uniform(.0005, .0011); (z0 < zz < z1) and b.dome((0, 0, 0), r, r*1.2, r*.5, 0, 6, 0, Matrix.Translation((xx, y, zz)) @ M, rings=((1, 0), (.6, .8)))
        b.obj(name, [MAT['bead']], True, par, False)
    for i, (a, b) in enumerate(((-2.86, -1.72), (-1.65, -.50), (-.43, .71))): beads(a, b, .66, 2.08, Y+.0004, 420, f'窗水珠{i}')
    beads(1.58, 2.24, 1.02, 1.98, -5.6396, 170, '门水珠', piv)
    for i in range(8):
        x = R.uniform(-2.7, .6); b = B(); b.dome((0, 0, 0), .0034, .0052, .0020, 0, 12, 0, M, .2, i);
        for j in range(16): r = R.uniform(.0005, .0011); b.dome((0, 0, 0), r, r*1.3, r*.5, 0, 6, 0, Matrix.Translation((R.gauss(0, .001), 0, .008+j*.011)) @ M, rings=((1, 0), (.6, .8)))
        if abs(x+1.685) < .04 or abs(x+.465) < .04: x += .1
        o = b.obj(f'滑水珠{i}', [MAT['bead']], shadow=False); o.location = (x, Y+.0005, 1.9); sp = R.uniform(.012, .035); ph = R.uniform(0, 6); z0 = R.uniform(1.2, 1.85); o.driver_add('location', 2).driver.expression = f'{z0:.3f}-{sp:.4f}*(frame/30+0.8*sin(frame/30*1.2+{ph:.2f})/1.2)*0.6'

    s = B(); br, sn, asf, dk, l1, l2, l3, ir, cu, gl = range(10)
    s.box((-22, -8.2, -.25), (22, -5.8, -.06), cu); s.box((-22, -15.2, -.40), (22, -8.2, -.22), asf); s.box((-22, -17.5, -.25), (22, -15.2, -.08), cu); s.box((-24, -18.5, -.3), (24, -17.5, 11), br)
    x = -21.
    while x < 20:
        w = R.uniform(2.6, 4.2); k = R.random(); yb = -17.5
        s.box((x+.05, yb, 3.05), (x+w-.05, yb+.22, 3.35), ir, .02); s.box((x+.05, yb, 3.35), (x+w-.05, yb+.26, 3.44), sn, .03)
        if k < .45: s.quad((0, 0, 0), .01, .01, 0, dk); a, b = x+.3, x+w-1.3; s.box((a, yb, .7), (b, yb+.10, .78), sn, .02); s.add([(a, yb+.05, .8), (b, yb+.05, .8), (b, yb+.05, 2.8), (a, yb+.05, 2.8)], [(0, 1, 2, 3)], R.choice((l1, l1, l3)), [(int(x)+50+e, e), (int(x)+51-e, e), (int(x)+51-e, 1-e), (int(x)+50+e, 1-e)]); [s.box((a+(b-a)*t-.03, yb+.05, .8), (a+(b-a)*t+.03, yb+.10, 2.8), dk) for t in (0, .5, 1)]
        elif k < .8: [s.box((x+.3, yb, .0+.11*j), (x+w-1.2, yb+.05+.02*(j % 2), .11*j+.10), ir) for j in range(24)]
        s.box((x+w-1.05, yb, 0), (x+w-.2, yb+.06, 2.3), dk, .02); s.box((x+w-1.15, yb, -.1), (x+w-.1, yb+.7, .02), sn, .03)
        for f in (4.2, 7.2):
            for t in (.25, .7): a = x+w*t; s.add([(a-.45, yb+.03, f), (a+.45, yb+.03, f), (a+.45, yb+.03, f+1.6), (a-.45, yb+.03, f+1.6)], [(0, 1, 2, 3)], R.choice((dk, dk, l1, l2, dk)), [(int(a)+90+e, e), (int(a)+91-e, e), (int(a)+91-e, 1-e), (int(a)+90+e, 1-e)]); s.box((a-.52, yb, f-.1), (a+.52, yb+.14, f), sn, .03)
        x += w
    for (y0, y1, h) in ((-8.75, -8.15, .30), (-15.3, -14.7, .34)):
        nx = 150; v = []; f = []
        for i in range(nx+1):
            X = -19+38*i/nx
            for j in range(6): t = j/5; q = math.sin(PI*t)**.7*(h*(.45+.9*abs(noise.noise(Vector((X*.8, y0, 1)))))+.10*noise.noise(Vector((X*3.1, t*3, 5)))); v.append((X, y0+(y1-y0)*t+.12*noise.noise(Vector((X*1.3, t, 9))), -.2+max(0, q)))
        f = [(i*6+j, i*6+6+j, i*6+7+j, i*6+1+j) for i in range(nx) for j in range(5)]; s.add(v, f, sn)
    for (cx, cy, a, k) in ((-4.7, -9.75, PI/2, 1.02), (4.3, -9.8, -PI/2, 1.), (-.4, -13.9, PI/2, 1.)): scan('盖布的车', (cx, cy, -.22), a+R.uniform(-.03, .03), k)
    for (cx, cy, a, k) in ((-1.95, -8.15, .4, 1.25), (-1.45, -8.3, 2.1, 1.1), (1.0, -8.1, 1.1, 1.3), (2.6, -16.6, .2, 1.4), (-5.2, -16.7, 3., 1.5)): scan('垃圾袋', (cx, cy, -.10), a, k)
    for n in ('盖布的车', '垃圾袋'):
        for m in PH[n].data.materials: snowed(m)
    lamps = [(-2.15, -8.55), (7.2, -8.5), (-10.5, -8.5), (2.4, -15.45), (-6.3, -15.45)]
    for (lx, ly) in lamps:
        sy = -1 if ly > -12 else 1; s.tube([(lx, ly, -.2), (lx, ly, .5), (lx, ly, .52), (lx, ly, 4.7), (lx, ly+sy*.15, 5.1), (lx, ly+sy*.6, 5.3), (lx, ly+sy*1.3, 5.32)], [.11, .10, .065, .05, .045, .04, .035], 12, ir); s.box((lx-.13, ly+sy*1.5-.32, 5.20), (lx+.13, ly+sy*1.5+.32, 5.34), ir, .03); s.box((lx-.10, ly+sy*1.5-.24, 5.17), (lx+.10, ly+sy*1.5+.24, 5.20), l2+0 if False else 12, .01)
    s.obj('街', [MAT['brick'], MAT['snow'], MAT['asphalt'], MAT['black'], MAT['lit1'], MAT['lit2'], MAT['lit3'], MAT['iron'], MAT['walk'], MAT['carglass'], MAT['car1'], MAT['car2'], MAT['bulb']], False)
    h = B()
    for (x, z, r) in ((-8.6, 2.25, .55), (-3.4, 2.3, .6), (-1.2, 1.9, .42), (1.5, 2.35, .62), (4.9, 2.2, .5), (9.0, 2.3, .6)): h.dome((x, -17.1, z-.07), .07, .07, .14, seg=12, m=1, rings=((.6, 0), (1, .3), (1, .7), (.6, 1))); sg = 18; v = [(x+r*math.sin(PI*(i+.5)/9)*math.cos(TAU*k/sg), -17.0+r*math.sin(PI*(i+.5)/9)*math.sin(TAU*k/sg), z+r*math.cos(PI*(i+.5)/9)) for i in range(9) for k in range(sg)]; h.add(v, [(i*sg+k, (i+1)*sg+k, (i+1)*sg+(k+1) % sg, i*sg+(k+1) % sg) for i in range(8) for k in range(sg)], 0)
    h.obj('门灯光晕', [MAT['halo'], MAT['bulb2']], shadow=False)
    def L(name, kind, loc, E, c, size, aim=None, ang=140):
        l = D.lights.new('细节_'+name, kind); l.energy = E; l.color = c; l.shadow_soft_size = size
        if kind == 'SPOT': l.spot_size = math.radians(ang); l.spot_blend = .9
        o = D.objects.new('细节_'+name, l); COL.objects.link(o); o.location = loc; o.visible_camera = False; l.driver_add('energy').driver.expression = str(E)
        if aim: o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    na = (1., .43, .09); L('钠灯', 'SPOT', (-2.15, -10.0, 5.1), 520, na, .16, (-1.1, -6.2, .4)); L('钠灯对面', 'SPOT', (2.0, -13.6, 5.2), 1100, na, .2, (0, -17., 0), 165)
    fl = []; T = 1+0
    import s04_common as K; secs = K.FRAMES[take]/30+1
    for i in range(5):
        v0 = (.75, .9, 1.05, 1.2, .62)[i]; H = 5.4+v0*secs; n = int(34*H/5.4*(1.5 if i in (1, 2) else 1)); b = B(); y0, y1 = ((-6.5, -6.0), (-8, -6.4), (-10, -7), (-14, -9), (-7.4, -6.2))[i]
        for _ in range(n):
            s_ = R.uniform(.0045, .0105)*(1+.5*(i == 3)); c = Vector((R.uniform(-4.5, 3.8)*(1 if i < 2 else 1.6), R.uniform(y0, y1), R.uniform(-.2, H))); q = Euler((R.uniform(0, TAU), R.uniform(0, TAU), 0)).to_matrix(); m = 6; b.add([c+q @ Vector((s_*R.uniform(.55, 1)*math.cos(TAU*k/m), s_*R.uniform(.55, 1)*math.sin(TAU*k/m), 0)) for k in range(m)]+[c+q @ Vector((0, 0, s_*.35)), c-q @ Vector((0, 0, s_*.35))], [(k, (k+1) % m, m) for k in range(m)]+[((k+1) % m, k, m+1) for k in range(m)])
        o = b.obj(f'雪{i}', [MAT['flake']], shadow=False); o.driver_add('location', 2).driver.expression = f'-{v0}*frame/30'; o.driver_add('location', 0).driver.expression = f'{.10+.03*i:.2f}*sin(frame/{31+7*i}+{i*1.3:.1f})+{(.05, .11, -.06, .16, .02)[i]}*frame/30'; o.driver_add('location', 1).driver.expression = f'0.06*sin(frame/{23+5*i}+{i*2.1:.1f})'

def lathe(b, prof, seg, m=0, wob=0):
    v = []; f = []; n = len(prof)
    for r, z in prof: v += [(r*math.cos(TAU*k/seg)*(1+wob*math.sin(2*TAU*k/seg+z*40)), r*math.sin(TAU*k/seg)*(1+wob*math.sin(2*TAU*k/seg+z*40)), z) for k in range(seg)]
    f = [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for i in range(n-1) for k in range(seg)]; f += [tuple(range(seg))[::-1], tuple((n-1)*seg+k for k in range(seg))]; b.add(v, f, m)
IN = ((.0150, .0110), (.0156, .0138), (.0170, .0155), (.0205, .0163), (.0300, .0172), (.0450, .0184), (.0645, .0199))
def inner(z):
    for (a, r), (b, q) in zip(IN, IN[1:]):
        if z <= b: return r+(q-r)*max(0, (z-a)/(b-a))
    return IN[-1][1]
def swap(o, b, name, smooth=True):
    """render script"""
    me = D.meshes.new('细节_'+name); me.from_pydata(b.v, [], b.f); me.polygons.foreach_set('use_smooth', [smooth]*len(b.f)); me.polygons.foreach_set('material_index', b.m)
    for sl in o.material_slots: me.materials.append(sl.material)
    o.data = me; return me
def glasses():
    P = [(.0002, .0012), (.0125, .0010), (.0148, .0002), (.0163, .0001), (.0171, .0007), (.0175, .0022), (.0177, .006), (.0179, .014), (.0185, .026), (.0198, .046), (.0210, .0615), (.0212, .0640), (.0210, .0648), (.0206, .0651), (.0202, .0649), (.0199, .0643)]+[(r, z) for z, r in IN[::-1][1:]]+[(.0070, .0147), (.0002, .0146)]
    g = B(); lathe(g, P, 56, 0, .0022); gm = None; bn = B(); v = []; f = []; nu, nv = 18, 12
    for i in range(1, nv):
        t = PI*i/nv
        for k in range(nu):
            a = TAU*k/nu; x = .0038*math.sin(t)*math.cos(a); y = .0037*math.sin(t)*math.sin(a); z = .0053*math.cos(t)
            if y > 0: y = y*.42-.0011*math.exp(-((x-.0004*math.sin(z*700))/.00055)**2)*math.sin(t)
            v.append((x, y, z))
    n = len(v); v += [(0, 0, .0053), (0, 0, -.0053)]; f = [(i*nu+k, i*nu+(k+1) % nu, (i+1)*nu+(k+1) % nu, (i+1)*nu+k) for i in range(nv-2) for k in range(nu)]+[(n, (k+1) % nu, k) for k in range(nu)]+[(n+1, (nv-2)*nu+k, (nv-2)*nu+(k+1) % nu) for k in range(nu)]; bn.add(v, f); bm = None
    roots = sorted([o for o in D.objects if o.type == 'EMPTY' and o.name.startswith(('空杯_', '吧台空杯_', 'Mel的杯_倒'))], key=lambda o: o.name)
    for q, root in enumerate(roots):
        ch = list(root.children); G = [o for o in ch if '_杯' in o.name[3:] and o.type == 'MESH' and '豆' not in o.name and '酒' not in o.name]; L = [o for o in ch if '酒' in o.name and o.type == 'MESH']; beans = [o for o in ch if '豆' in o.name]
        for o in G:
            if gm: o.data = gm
            else: gm = swap(o, g, '小酒杯')
        if not L: continue
        o = L[0]; top = max(w.co.z for w in o.data.vertices); full = top > .02; T = top-.0004 if full else .0186+.0008*((q*37 % 10)/10); inv = root.matrix_world.inverted(); C = []
        for j, bean in enumerate(beans):
            if bm: bean.data = bm
            else: bm = swap(bean, bn, '咖啡豆')
            p = inv @ bean.matrix_world.translation; lim = inner(T)-.0056; d = math.hypot(p.x, p.y); k = min(1, lim/max(d, 1e-6)); h = T+(.0004 if full else .0000)+.0002*j
            bean.location = bean.location+bean.parent.matrix_world.to_3x3().inverted() @ (root.matrix_world.to_3x3() @ (Vector((p.x*k, p.y*k, h))-p)); C.append((p.x*k, p.y*k))
        def hgt(x, y, r, R0):
            z = T+.00135*math.exp(-(R0-r)/.0011)
            for cx, cy in C: z += .00055*math.exp(-max(0, math.hypot(x-cx, y-cy)-.0040)/.0009)
            return z
        b = B(); seg = 56; R0 = inner(T)+.00012; rr = [.0010, .003, .005, .007, .009, .0108, .0122, .0134]+[R0-d for d in (.0022, .0015, .0010, .0006, .0003, 0)]; rr = sorted(r for r in rr if r <= R0); v = []; lo = [(z, r) for z, r in IN if z < T-.0004]
        for r in rr: v += [(r*math.cos(TAU*k/seg), r*math.sin(TAU*k/seg), hgt(r*math.cos(TAU*k/seg), r*math.sin(TAU*k/seg), r, R0)) for k in range(seg)]
        for z, r in lo[::-1]: v += [((r+.00012)*math.cos(TAU*k/seg), (r+.00012)*math.sin(TAU*k/seg), z-.0001) for k in range(seg)]
        m = len(rr)+len(lo); f = [(i*seg+k, (i+1)*seg+k, (i+1)*seg+(k+1) % seg, i*seg+(k+1) % seg) for i in range(m-1) for k in range(seg)]; v += [(0, 0, hgt(0, 0, 0, R0)), (0, 0, .0149)]; f += [(m*seg, k, (k+1) % seg) for k in range(seg)]+[(m*seg+1, (m-1)*seg+(k+1) % seg, (m-1)*seg+k) for k in range(seg)]; b.add(v, f); swap(o, b, '酒_'+root.name)

def packs():
    for o in [D.objects.get('烟盒.001'), D.objects.get('烟盒.002')]:
        if not o: continue
        vs = [v.co for v in o.data.vertices]; lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]; b = B(); ax = 0 if hi[0]-lo[0] > hi[1]-lo[1] else 1; L = hi[ax]-lo[ax]; cut = lo[ax]+L*.735; e = .0009
        def part(a0, a1, m, g=0, gz=0):
            l = [lo[0]+g, lo[1]+g, lo[2]+gz]; h = [hi[0]-g, hi[1]-g, hi[2]-gz]; l[ax] = a0; h[ax] = a1; b.box(l, h, m, e)
        part(lo[ax], cut-.0003, 0); part(cut-.006, cut+.004, 2, .0008, .0008); part(cut+.0003, hi[ax], 0)
        l = list(lo); h = list(hi); l[ax], h[ax] = lo[ax]+L*.10, lo[ax]+L*.24; l = [l[i]-(.00012 if i != ax else 0) for i in range(3)]; h = [h[i]+(.00012 if i != ax else 0) for i in range(3)]; b.box(l, h, 1); l[ax], h[ax] = lo[ax]+L*.262, lo[ax]+L*.274; b.box(l, h, 1)
        me = D.meshes.new('细节_白烟盒'); me.from_pydata(b.v, [], b.f); me.polygons.foreach_set('material_index', b.m); [me.materials.append(MAT[k]) for k in ('packw', 'packg', 'foil')]; keep = o.material_slots; o.data = me
        for i, sl in enumerate(o.material_slots): sl.link = 'DATA'
def candle(take):
    p = D.objects.get('圣人像')
    if not p: return
    y = 3.3; z = 1.545; b = B(); b.box((3.508, y-.052, z-.013), (3.599, y+.052, z), 0, .0022); b.box((3.560, y-.010, z-.062), (3.599, y+.010, z-.012), 0, .0025); b.tube([(3.596, y, z-.055), (3.545, y, z-.013)], .005, 8, 0); b.obj('圣像托板', [MAT['wood']])
    x = 3.550; g = B(); P = [(.0002, .0010), (.0200, .0006), (.0222, .0016), (.0240, .006), (.0268, .030), (.0262, .050), (.0276, .0585), (.0272, .0600), (.0262, .0598), (.0250, .050), (.0254, .030), (.0226, .0088), (.0190, .0068), (.0002, .0064)]; lathe(g, P, 48); o = g.obj('烛杯', [MAT['redglass']]); o.location = (x, y, z)
    w = B(); W = [(.0225, .0092), (.0250, .029), (.0246, .0312), (.0225, .0300), (.0150, .0287), (.0060, .0276), (.0018, .0274)]; lathe(w, W, 40, 0, .012); w.tube([(0, 0, .026), (.0003, 0, .031), (.0011, .0003, .0352), (.0020, .0005, .0378)], [.0008, .0008, .0007, .0005], 7, 1); w.dome((0, 0, .02755), .0125, .0118, .0006, 0, 24, 2, None, .2); o = w.obj('蜡烛', [MAT['wax'], MAT['char'], MAT['waxw']]); o.location = (x, y, z)
    f = B(); lathe(f, [(.0001, 0), (.0017, .0012), (.0030, .0046), (.0034, .0076), (.0029, .0120), (.0019, .0170), (.0009, .0218), (.0001, .0258)], 20); o = f.obj('烛火', [MAT['flame']], shadow=False); o.location = (x+.0016, y+.0004, z+.0350)
    o.driver_add('scale', 2).driver.expression = '1+0.07*sin(frame/2.9)+0.06*sin(frame/7.7+1)+0.04*sin(frame/1.7)'; o.driver_add('rotation_euler', 0).driver.expression = '0.07*sin(frame/9.1)+0.04*sin(frame/3.7)'; o.driver_add('rotation_euler', 1).driver.expression = '0.06*sin(frame/11.3+2)+0.03*sin(frame/4.3)'
    l = D.lights.new('细节_烛光', 'POINT'); l.energy = .16; l.color = (1, .50, .16); l.shadow_soft_size = .006; q = D.objects.new('细节_烛光', l); COL.objects.link(q); q.location = (x-.002, y, z+.049); q.visible_camera = False; l.driver_add('energy').driver.expression = '0.16*(1+0.10*sin(frame/2.9)+0.09*sin(frame/7.7+1)+0.05*sin(frame/1.7))'
    if PH.get('铜烛台'):
        me = PH['铜烛台'].data; fi = next(i for i, m in enumerate(me.materials) if 'flame' in m.name or m.name == '没有'); me.materials[fi] = MAT['none']; b = B(); b.box((3.476, 3.958, 1.000), (3.599, 4.082, 1.015), 0, .0025); b.box((3.560, 4.009, .940), (3.599, 4.031, 1.001), 0, .0028); b.obj('教皇像托板', [MAT['wood']]); scan('铜烛台', (3.536, 4.02, 1.015), 1., .92)

def edges():
    for o in bpy.context.scene.objects:
        n = o.name
        if o.type == 'MESH' and ((n.startswith('牌桌_') and '木边' in n) or '_座板' in n or n.startswith(('窗台', '窗框', '吧台_面', '咖啡柜面', '后柜面', '门框'))) and len(o.data.polygons) < 40 and not o.modifiers:
            m = o.modifiers.new('倒角', 'BEVEL'); m.width = .0035 if '座板' not in n else .0012; m.segments = 3; m.limit_method = 'ANGLE'; m.harden_normals = False
        elif o.type == 'CURVE' and n.startswith(('椅子_', '牌桌_', '吧台_脚杠')) and o.data.bevel_depth: o.data.bevel_resolution = max(o.data.bevel_resolution, 5); o.data.resolution_u = max(o.data.resolution_u, 14)
def bottles():
    R = random.Random(40463); bpy.context.view_layer.update()
    for i, o in enumerate(sorted((o for o in D.objects if o.name.startswith('酒瓶_') and '_瓶' in o.name[3:]), key=lambda o: o.name)[:9]):
        b = [o.matrix_world @ Vector(c) for c in o.bound_box]; lo = min(p.z for p in b); h = max(p.z for p in b)-lo; c = sum(b, Vector())/8; k = {'绿': 3, '棕': 1}.get(o.active_material.name[0], R.choice((0, 2, 0))); q = scan(f'酒瓶_{k}', (c.x, c.y, lo), R.uniform(-.7, .7)+PI/2, (h+.012)/PH[f'酒瓶_{k}'].dimensions.z)
        for x in ([o.parent]+list(o.parent.children_recursive) if o.parent else [o]): x.hide_render = x.hide_viewport = True

def clutter():
    R = random.Random(40471); s = B(); names = ['coin', 'copper', 'napkin', 'receipt', 'shell', 'cap', 'match', 'matchred', 'board', 'padp']; top = FELT; bpy.context.view_layer.update()
    def coin(x, y, z, r, h, m, a, tilt=0):
        T = Matrix.Translation((x, y, z)) @ Euler((tilt, 0, a)).to_matrix().to_4x4(); n = 60; v = []; pr = [(1-.02, 0, 0), (1, .12, 1), (1, .88, 1), (.98, 1, 0), (.90, 1, 0), (.87, .86, 0), (.45, .90, 0)]
        for q, u, e in pr: v += [((r*q-(r*.012 if e and k % 2 else 0))*math.cos(TAU*k/n), (r*q-(r*.012 if e and k % 2 else 0))*math.sin(TAU*k/n), h*u) for k in range(n)]
        j = len(pr); s.add(v, [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(j-1) for k in range(n)]+[tuple(range(n))[::-1], tuple((j-1)*n+k for k in range(n))], m, None, T)
    def napkin(x, y, z, w, flat, seed, a):
        n = 36; v = []; P = lambda q: Vector((noise.noise(q), noise.noise(q+Vector((31, 0, 7))), noise.noise(q+Vector((0, 17, 3)))))
        for j in range(n+1):
            for i in range(n+1):
                u, t = i/n-.5, j/n-.5; q = Vector((u*3.1, t*3.1, seed)); d = P(q)*.34+P(q*2.6)*.16+P(q*6)*.06; f = .55+.45*flat; rid = abs(noise.noise(Vector((u*8, t*8, seed+5)))); v.append((w*(u*f+d.x*(1.1-flat)), w*(t*f+d.y*(1.1-flat)), w*(abs(d.z)*1.15*(1.05-flat)+.05*rid)))
        zz = min(p[2] for p in v); T = Matrix.Translation((x, y, z-zz)) @ Matrix.Rotation(a, 4, 'Z'); s.add(v, [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(n) for i in range(n)], 2, None, T)
    def receipt(x, y, z, a, L, seed):
        nx, ny = 6, 34; v = []; uv = []; ca, sa = math.cos(a), math.sin(a)
        for j in range(ny+1):
            t = j/ny
            for i in range(nx+1): u = i/nx-.5; px, py = u*.057, (t-.5)*L; h = .026*max(0, t-.62)**2*4+.006*max(0, .16-t)*6+.0014*noise.noise(Vector((t*7, u*2, seed)))+.0014-.0035*abs(t-.42)*(abs(t-.42) < .05)*8; py -= .020*max(0, t-.78); v.append((x+px*ca-py*sa, y+px*sa+py*ca, z+max(.0003, h))); uv.append((seed+min(.999, max(.001, i/nx)), t))
        s.add(v, [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)], 3, uv)
    def shell(x, y, z, a, up):
        v = []; n = 14; m = 5; T = Matrix.Translation((x, y, z+(.0062 if up else 0))) @ Euler((PI if up else 0, R.uniform(-.25, .25), a)).to_matrix().to_4x4()
        for lay in (1, .9):
            for i in range(m+1):
                t = PI/2*i/m
                for k in range(n): q = TAU*k/n; r = math.cos(t)*lay; v.append((.0092*r*math.cos(q)*(1+.10*math.cos(q)), .0062*r*math.sin(q), .0062*math.sin(t)*lay))
        g = n*(m+1); f = [(o+i*n+k, o+i*n+(k+1) % n, o+(i+1)*n+(k+1) % n, o+(i+1)*n+k) for o in (0, g) for i in range(m) for k in range(n)]+[(k, (k+1) % n, g+(k+1) % n, g+k) for k in range(n)]; s.add(v, f, 4, None, T)
    def cap(x, y, z, a, flip):
        n = 42; v = []; pr = [(.0128, 0), (.0134, .0012), (.0133, .0042), (.0122, .0058), (.0106, .0063), (.0001, .0064)]; T = Matrix.Translation((x, y, z+(.0064 if flip else 0))) @ Euler((PI if flip else 0, .05, a)).to_matrix().to_4x4()
        for i, (r, h) in enumerate(pr): v += [(r*(1+(.055 if i < 2 else .02 if i == 2 else 0)*math.cos(21*TAU*k/n))*math.cos(TAU*k/n), r*(1+(.055 if i < 2 else .02 if i == 2 else 0)*math.cos(21*TAU*k/n))*math.sin(TAU*k/n), h) for k in range(n)]
        s.add(v, [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(5) for k in range(n)], 5, None, T)
    def match(x, y, z, a, burnt):
        L = .041; d = Vector((math.cos(a), math.sin(a), 0)); p = Vector((x, y, z+.0012)); M = Matrix.Translation(p) @ Matrix.Rotation(a, 4, 'Z'); s.box((0, -.00105, -.00105), (L*(.72 if burnt else 1), .00105, .00105), 6, .0002, M)
        if burnt: s.tube([p+d*L*.70, p+d*L*.80+Vector((0, .0006, .0008)), p+d*L*.88+Vector((0, .0016, .0022)), p+d*L*.93+Vector((0, .0024, .0030))], [.0010, .0009, .0007, .0010], 6, 9+1)
        else: s.tube([p+d*(L-.001), p+d*(L+.0008), p+d*(L+.0026), p+d*(L+.0036)], [.0011, .0017, .0016, .0006], 9, 7)
    def book(x, y, z, a, w=.050, h=.038):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'); s.box((-w/2, -h/2, 0), (w/2, h/2, .0006), 8, 0, M); s.box((-w/2+.001, -h/2+.004, .0006), (w/2-.001, h/2-.001, .0028), 6, .0002, M); s.box((-w/2, -h/2, .0028), (w/2, h/2, .0034), 8, 0, M @ Matrix.Translation((0, 0, .0004)) @ Matrix.Rotation(-.06, 4, 'X')); s.box((-w/2, -h/2-.0008, 0), (w/2, -h/2, .0034), 8, 0, M)
    def pad(x, y, z, a):
        n = 12; v = []; uv = []; w, h = .098, .150; ca, sa = math.cos(a), math.sin(a)
        for lay in range(3):
            o = len(v); aa = a+lay*.035; ca, sa = math.cos(aa), math.sin(aa)
            for j in range(n+1):
                for i in range(n+1): u, t = i/n-.5, j/n-.5; c = max(0, u+t-.55); v.append((x+u*w*ca-t*h*sa, y+u*w*sa+t*h*ca, z+.0003+lay*.0005+c*c*.10*(1+lay))); uv.append((40+lay+min(.999, max(.001, i/n)), j/n))
            s.add(v[o:], [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(n) for i in range(n)], 9, uv[o:])
    keep = {'P': [(.232, 3.27, .17), (.22, 3.50, .16)], 'C': [(1.66, .07, .17)], 'D': [], 'M': [(2.35, 4.15, 1)]}
    for k in 'PCD':
        x, y, a, h = frame_of(k); occ = [(q[0], q[1], q[2]+.004) for q in resting(k)]+list(keep[k])
        def spot(r, tries=60, far=0):
            for _ in range(tries):
                u, v = R.uniform(-h+r, h-r), R.uniform(-h+r, h-r); p = (x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a))
                if max(abs(u), abs(v)) > far*h and all(math.hypot(p[0]-q[0], p[1]-q[1]) > q[2]+r for q in occ): occ.append((*p, r*.8)); return p
        P = {'P': (2, 1, 1, 1, 4, 2, 5, 1), 'C': (3, 2, 2, 0, 9, 3, 7, 1), 'D': (2, 2, 2, 1, 7, 3, 6, 1)}[k]
        p = spot(.075, far=.35) if P[3] else None
        if p: pad(*p, top, a+R.uniform(-.6, .6)); scan('铅笔' if k == 'P' else '秃铅笔', (p[0]+.02, p[1]-.01, top+.0024), R.uniform(0, TAU))
        for _ in range(P[1]): p = spot(.06, far=.4); p and receipt(*p, top+.0002, R.uniform(0, TAU), R.uniform(.10, .15), R.randint(1, 30))
        for _ in range(P[2]): p = spot(.045, far=.45); p and napkin(*p, top, R.uniform(.12, .15), R.uniform(.25, .5), R.random()*90, R.uniform(0, TAU))
        for _ in range(P[0]):
            p = spot(.034)
            if p:
                for j in range(R.randint(3, 7)): c = R.choice(((.01213, .00175, 0), (.01213, .00175, 0), (.00953, .00152, 1), (.00896, .00135, 0), (.0106, .00195, 0))); coin(p[0]+R.gauss(0, .013), p[1]+R.gauss(0, .013), top+.0002+.0018*(j//2), c[0], c[1], c[2], R.uniform(0, TAU), R.uniform(-.05, .05)*(j > 1))
        for _ in range(P[4]//2):
            p = spot(.022)
            if p:
                for j in range(R.randint(2, 6)): shell(p[0]+R.gauss(0, .013), p[1]+R.gauss(0, .013), top+.0002, R.uniform(0, TAU), R.random() < .5)
        for _ in range(P[5]): p = spot(.016); p and cap(*p, top+.0002, R.uniform(0, TAU), R.random() < .5)
        p = spot(.032); p and book(*p, top+.0002, R.uniform(0, TAU))
        for _ in range(P[6]): p = spot(.012); p and match(*p, top, R.uniform(0, TAU), R.random() < .7)
        if k == 'C': p = spot(.075, far=.3); p and scan('烟匣_开', (*p, top), R.uniform(0, TAU))
        if k == 'D':
            p = spot(.03); p and scan('橡皮', (*p, top), 1.)
            p = spot(.05); p and scan('圆珠笔', (*p, top+.001), 2.2)
    s.obj('桌上零碎', [MAT[n] for n in names]+[MAT['char']])

MAT = {}; SMOKE = []
def materials():
    M = MAT; M.clear(); S = m_simple
    M['ring'] = m_ring('酒渍圈', (.026, .040, .022), .5, .38); M['ring2'] = m_ring('酒渍圈_茴香', (.20, .23, .19), .7, .42); M['ringw'] = m_ring('吧台水圈', (.36, .30, .24), .55, .34); M['ring3'] = m_ring('吧台黑圈', (.012, .008, .005), .3, .6)
    M['burn'] = m_burn(); M['ash'] = m_ash(); M['dent'] = m_dent(); M['stain'] = m_stain(); M['yellow'] = m_yellow(); M['water'] = m_water(); M['bead'] = beadmat(); M['print'] = m_print(); M['smoke'] = m_smoke(); M['steam'] = M['smoke']
    s = N('绒毛'); r = s.n('HairInfo', out=4); M['fuzz'] = s.end(s.n('AddShader', _0=s.n('BsdfDiffuse', Color=s.col(r, (.030, .075, .050), (.13, .21, .15))), _1=s.n('BsdfTranslucent', Color=(.03, .055, .038))))
    M['filter'] = S('滤嘴', (.52, .24, .07), (.66, .36, .13), .75, 700, .3, 900, .0002); M['paper'] = S('烟纸', (.62, .58, .50), (.74, .71, .64), .85, 300, .8, 420, .0005); M['char'] = S('烟焦', (.010, .009, .008), (.045, .035, .028), .95, 900, .8, 1200, .0004); M['ashbit'] = S('灰片', (.16, .157, .15), (.46, .45, .43), .95, 500, .9, 900, .0006)
    s = N('烟火'); g = s.noise(s.pos(), 900, 2); t = s.n('Value'); t.driver_add('default_value').driver.expression = '2.2+0.8*sin(frame/19)+0.3*sin(frame/7.3)'; M['ember'] = s.end(s.bsdf((.05, .02, .01), .9, Emission_Color=(1, .16, .02, 1), Emission_Strength=mul(s, s.R(g, .38, .62), t)))
    M['slush'] = S('雪泥', (.085, .078, .068), (.40, .41, .42), .22, 90, 1., 160, .003, Coat_Weight=.6, Coat_Roughness=.08); M['enamel'] = S('搪瓷盆', (.55, .53, .47), (.70, .69, .64), .22, 9, .1, 30); M['fly'] = S('虫', (.006, .006, .007), (.03, .026, .022), .35, 900); M['web'] = S('蛛丝', (.30, .27, .22), (.45, .42, .36), .9)
    s = N('虫翅'); M['wing'] = s.end(s.mix(.35, s.clear(), s.bsdf((.35, .30, .22), .2))); s = N('划痕亮'); M['scr'] = s.end(s.mix(.42, s.clear(), s.bsdf((.42, .24, .12), .35))); s = N('划痕暗'); M['scrd'] = s.end(s.mix(.7, s.clear(), s.bsdf((.010, .006, .004), .6)))
    M['pane'] = m_pane('夜窗玻璃'); M['snow'] = S('积雪', (.62, .64, .70), (.78, .80, .84), .7, 6, .6, 14, .03); M['walk'] = S('人行道雪', (.30, .30, .31), (.66, .67, .70), .75, 2.2, .8, 9, .03); M['asphalt'] = S('湿路', (.018, .018, .020), (.22, .22, .235), .28, 1.4, .4, 30, .01); M['iron'] = S('街铁', (.03, .032, .034), (.07, .068, .064), .55, 8); M['black'] = S('街黑', (.010, .010, .011), (.02, .02, .021), .2, 5, 0.); M['carglass'] = S('车窗', (.006, .007, .008), (.012, .013, .014), .06, 5, 0.); M['car1'] = S('车漆灰', (.05, .055, .065), (.06, .065, .075), .25, 5, 0., Coat_Weight=.8); M['car2'] = S('车漆红', (.09, .012, .010), (.11, .016, .012), .25, 5, 0., Coat_Weight=.8)
    s = N('街砖'); o = s.pos(); q = s.n('Mapping', Vector=o, Rotation=(PI/2, 0, 0)); k = s.t.nodes.new('ShaderNodeTexBrick'); s.put(k.inputs['Vector'], q); k.inputs['Scale'].default_value = 4.2
    for a, c in (('Color1', (.15, .055, .034, 1)), ('Color2', (.095, .034, .022, 1)), ('Mortar', (.16, .145, .125, 1))): k.inputs[a].default_value = c
    M['brick'] = s.end(s.bsdf(s.col(s.R(s.noise(o, 1.1, 5), .35, .75), k.outputs[0], (.045, .024, .019)), .9))
    M['lit1'] = m_lit('对面窗_暖', (1, .60, .26), .75); M['lit2'] = m_lit('对面窗_电视', (.42, .60, 1), .10); M['lit3'] = m_lit('对面窗_黄', (1, .76, .42), .95); M['halo'] = m_halo('灯晕', (1, .45, .11), .9)
    for k, n, c, e in (('bulb', '钠灯泡', (1, .42, .08), 30), ('bulb2', '门灯泡', (1, .52, .16), 26)): s = N(n); M[k] = s.end(s.n('Emission', Color=c, Strength=e))
    M['sugar'] = S('糖粒', (.80, .80, .78), (.86, .86, .85), .25, 900, 0.); M['packet'] = S('糖包纸', (.66, .64, .58), (.74, .72, .67), .8, 60, .4, 260, .0004); M['coffee'] = S('咖啡点', (.022, .009, .003), (.03, .012, .004), .08, 50, 0.); M['wood'] = S('托板木', (.055, .024, .011), (.12, .055, .024), .42, 40, .4, 90, .0006)
    M['foil'] = S('锡纸', (.55, .54, .50), (.66, .65, .62), .3, 200, .8, 420, .0004, 1.); M['packg'] = S('烟盒带', (.030, .075, .062), (.045, .10, .085), .4, 120)
    s = N('烟盒白'); o = s.obj(); k = s.R(s.noise(o, 95, 5, .65), .60, .68); M['packw'] = s.end(s.bsdf(s.col(k, s.col(s.R(s.noise(o, 22, 4), .35, .75), (.70, .67, .58), (.56, .50, .39)), (.30, .24, .17)), s.R(s.noise(o, 60, 3), .3, .7, .28, .52), nrm=s.bump(s.noise(o, 130, 3), .25, .0004), Coat_Weight=.25))
    s = N('红烛杯'); sh = s.n('LightPath', out=1); M['redglass'] = s.end(s.mix(sh, s.bsdf((.62, .030, .018), .05, Transmission_Weight=1., IOR=1.5), s.clear((.80, .36, .22))))
    s = N('蜡'); M['wax'] = s.end(s.bsdf((.80, .70, .52), .45, Subsurface_Weight=.6, Subsurface_Radius=(.012, .006, .003), Subsurface_Scale=1., Emission_Color=(1, .38, .09, 1), Emission_Strength=.35)); M['waxw'] = S('蜡油', (.74, .62, .42), (.78, .66, .46), .04, 30, 0.)
    s = N('烛焰'); x = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(s.obj(), x.inputs[0]); h = x.outputs[2]; w = s.n('LayerWeight', out=1, Blend=.35); M['flame'] = s.end(s.mix(mul(s, s.R(h, 0., .007, .12, .95), s.R(w, .3, 1., 1., .25)), s.clear(), s.n('Emission', Color=s.col(s.R(h, .001, .010), (.12, .22, 1), s.col(s.R(h, .012, .025), (1, .62, .22), (1, .36, .06))), Strength=s.R(h, 0., .012, 2., 9.))))
    s = N('旧镍币'); o = s.obj(); M['coin'] = s.end(s.bsdf(s.col(s.R(s.noise(o, 240, 4), .35, .7), (.46, .44, .40), (.17, .15, .12)), s.R(s.noise(o, 500, 2), .3, .7, .24, .5), 1., s.bump(add(s, s.noise(o, 330, 2), mul(s, s.noise(o, 1500, 1), .3)), .9, .0007)))
    s = N('旧铜币'); o = s.obj(); M['copper'] = s.end(s.bsdf(s.col(s.R(s.noise(o, 240, 4), .35, .7), (.42, .17, .075), (.10, .045, .022)), s.R(s.noise(o, 500, 2), .3, .7, .28, .55), 1., s.bump(s.noise(o, 330, 2), .9, .0007)))
    s = N('餐巾纸'); o = s.obj(); h = s.noise(s.scale(o, (1, 1, 1)), 900, 2); c = s.col(s.R(s.noise(o, 26, 4), .56, .68), (.74, .72, .67), (.42, .28, .16)); M['napkin'] = s.end(s.mix(.28, s.bsdf(c, .95, nrm=s.bump(h, .5, .0004)), s.n('BsdfTranslucent', Color=(.6, .56, .48))))
    s = N('小票'); p, r, i, u, v = s.uv(); ln = s.R(s.M('SINE', s.M('MULTIPLY', v, 150.)), .1, .5); cell = s.t.nodes.new('ShaderNodeTexWhiteNoise'); s.put(cell.inputs[0], s.n('CombineXYZ', X=s.M('FLOOR', s.M('MULTIPLY', u, 27.)), Y=s.M('FLOOR', s.M('MULTIPLY', v, 23.9)), Z=i)); ink = mul(s, ln, s.R(cell.outputs[0], .42, .46), s.R(s.M('ABSOLUTE', s.M('SUBTRACT', u, .5)), .40, .43, 1., 0.), s.R(s.noise(p, 190, 1), .38, .52)); M['receipt'] = s.end(s.bsdf(s.col(s.M('MULTIPLY', ink, .72), s.col(s.R(s.noise(p, 5, 4), .5, .75), (.76, .74, .69), (.60, .50, .36)), (.12, .11, .16)), .55, nrm=s.bump(s.noise(p, 9, 4), .3, .002)))
    s = N('记分纸'); p, r, i, u, v = s.uv(); rl = s.R(s.M('SINE', s.M('MULTIPLY', v, 120.)), .965, .995); mg = band(s, u, .5, .006); q = s.V('ADD', p, s.n('CombineXYZ', X=s.M('MULTIPLY', s.noise(p, 14, 2), .10), Y=s.M('MULTIPLY', s.noise(p, 11, 2), .06), Z=0.)); w = band(s, s.noise(s.scale(q, (1, 1.6, 1)), 24, 1.5, .5), .5, .022); g = mul(s, w, s.R(s.M('SINE', s.M('MULTIPLY', v, 60.)), .0, .35), s.R(v, .30, .34), s.R(u, .08, .12), s.R(u, .88, .92, 1., 0.), .75)
    M['padp'] = s.end(s.bsdf(s.col(g, s.col(s.M('MULTIPLY', s.M('MAXIMUM', rl, mg), .45), s.col(s.R(s.noise(p, 4, 4), .55, .8), (.72, .69, .56), (.50, .38, .22)), (.20, .32, .50)), (.075, .075, .085)), .7, nrm=s.bump(s.noise(p, 7, 3), .25, .002)))
    M['shell'] = S('开心果壳', (.50, .38, .23), (.68, .58, .41), .6, 160, .5, 400, .0004); M['cap'] = S('瓶盖旧', (.30, .035, .025), (.50, .46, .38), .33, 140, .4, 260, .0004, .7); M['match'] = S('火柴杆', (.52, .38, .21), (.64, .50, .31), .8, 400, .4, 900, .0003); M['matchred'] = S('火柴头', (.20, .018, .014), (.28, .03, .02), .85, 900, .9, 1400, .0004); M['board'] = S('火柴夹', (.05, .075, .11), (.085, .11, .14), .5, 90, .4, 200, .0004)
    s = N('没有'); M['none'] = s.end(s.clear())
    s = N('雪片'); M['flake'] = s.end(s.n('AddShader', _0=s.n('AddShader', _0=s.n('BsdfDiffuse', Color=(.8, .82, .86)), _1=s.n('BsdfTranslucent', Color=(.6, .62, .66))), _1=s.n('Emission', Color=(1, .62, .30), Strength=.45)))

def looks():
    for n in ('折椅棕漆', '折椅灰漆', '折椅灰漆_浅', '折椅米漆', '折椅绿灰漆'): remap(n, chips)
    remap('小酒杯玻璃', prints); remap('冷咖啡', film); remap('茴香酒', liquor); remap('绿绒布', feltmat); [remap(f'坐垫_{i}', skin) for i in range(4)]; remap('WP_glass_0.11', pane)
    lamp = D.materials.get('旧白搪瓷')
    if lamp:
        m = lamp.copy(); m.name = '灯罩_积灰'; s = N.of(m); out = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL'); s.t.links.new(dusty(s, out.inputs[0].links[0].from_socket), out.inputs[0])
        for o in D.objects:
            if o.name.startswith(('灯架', '灯座')) and o.type == 'MESH':
                for sl in o.material_slots:
                    if sl.material == lamp: sl.material = m
def dress(take):
    global COL
    if D.collections.get('DRESS'): return
    COL = D.collections.new('DRESS'); bpy.context.scene.collection.children.link(COL); SMOKE.clear(); bpy.context.view_layer.update(); materials()
    for part in (scans, looks, glasses, packs, candle, edges, bottles, clutter, tables, smoke, floor, ceiling, bar, street):
        try: part(take) if part in (candle, street) else part()
        except Exception: import traceback; print('DRESS part failed:', part.__name__); traceback.print_exc()
