"""render script"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, noise
D = bpy.data; TAU = 2*math.pi; PAUL = (.2304, 3.2595, .7194); LEVEL = .0372; FOOT = Vector((.0006, -.0004, .0045)); SPOON_AT = (.0432, .0130); SPOON_YAW = math.radians(98)
lerp = lambda a, b, t: a+(b-a)*t
smooth = lambda t: (lambda q: q*q*q*(q*(6*q-15)+10))(min(1, max(0, t)))
def link(o): bpy.context.scene.collection.objects.link(o); return o
def curves(idb):
    a = idb.animation_data and idb.animation_data.action
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if a else []
def linear(idb):
    for c in curves(idb):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
def hide_old():
    for o in D.objects['Paul的浓缩咖啡'].children_recursive: o.hide_render = o.hide_viewport = True
def tree(name):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']
def mesh(name, v, f, mat=None, smooth=True):
    me = D.meshes.new(name); me.from_pydata(v, [], f)
    for p in me.polygons: p.use_smooth = smooth
    if mat: me.materials.append(mat)
    return me
N = J = None
def ma(op, a, b=None):
    q = N('ShaderNodeMath'); q.operation = op
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, bpy.types.NodeSocket): J(x, q.inputs[i])
        else: q.inputs[i].default_value = x
    return q.outputs[0]
def rng(x, a, b, c=0., d=1.):
    q = N('ShaderNodeMapRange'); J(x, q.inputs[0])
    for i, v in enumerate((a, b, c, d)): q.inputs[i+1].default_value = v
    return q.outputs[0]
def gauss(x, c, w): d = ma('DIVIDE', ma('SUBTRACT', x, c), w); return ma('EXPONENT', ma('MULTIPLY', ma('MULTIPLY', d, d), -1.))
def nz(vec, scale, detail=4, dist=0., stretch=None):
    if stretch: mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; J(vec, mp.inputs[0]); vec = mp.outputs[0]
    q = N('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = detail; q.inputs['Distortion'].default_value = dist; J(vec, q.inputs['Vector']); return q
def mix(f, a, b):
    q = N('ShaderNodeMix'); q.data_type = 'RGBA'
    for i, x in ((0, f), (6, a), (7, b)):
        if isinstance(x, bpy.types.NodeSocket): J(x, q.inputs[i])
        else: q.inputs[i].default_value = (*x, 1) if hasattr(x, '__len__') else x
    return q.outputs[2]
def cached(f):
    def g():
        m = D.materials.get(f.__name__[2:]); return m if m and m.get("s04_cup") else f()
    return g

def crv(P, n=7):
    out = []
    for i in range(len(P)-1):
        a, b, c, d = (Vector(P[min(len(P)-1, max(0, i+k))]) for k in (-1, 0, 1, 2))
        for j in range(n): u = j/n; out.append(tuple(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u*u*u)))
    return out+[tuple(P[-1])]
def lathe(P, seg=144, wob=0.):
    v = []; f = []
    for r, z in P: v += [(max(r, 0)*(1+wob*noise.noise(Vector((math.cos(TAU*j/seg), math.sin(TAU*j/seg), z*30))))*math.cos(TAU*j/seg), max(r, 0)*math.sin(TAU*j/seg), z+wob*.02*noise.noise(Vector((math.cos(TAU*j/seg)*1.3, math.sin(TAU*j/seg)*1.3, 4)))) for j in range(seg)]
    for i in range(len(P)-1): f += [(i*seg+j, i*seg+(j+1) % seg, (i+1)*seg+(j+1) % seg, (i+1)*seg+j) for j in range(seg)]
    return v, f
INN = [(.0308, .0562), (.0298, .0543), (.0290, .0440), (.0275, .0300), (.0240, .0160), (.0185, .0098), (.0100, .0079), (.0003, .0076)]
CUP = [(.0003, .0016), (.0140, .0015), (.0155, 0), (.0175, 0), (.0186, .0020), (.0226, .0060), (.0275, .0160), (.0305, .0300), (.0320, .0445), (.0329, .0540), (.0323, .0561)]+INN
SAU = [(.0003, .0026), (.0285, .0024), (.0296, 0), (.0315, 0), (.0335, .0020), (.0360, .0050), (.0480, .0098), (.0608, .0154), (.0626, .0169), (.0622, .0181), (.0604, .0175), (.0500, .0132), (.0350, .0086), (.0248, .0067), (.0206, .0062), (.0186, .0046), (.0003, .0045)]
def wall(z):
    I = crv(INN, 7)
    for (r1, z1), (r2, z2) in zip(I, I[1:]):
        if z2 <= z <= z1: return lerp(r1, r2, (z1-z)/max(1e-9, z1-z2))
    return I[0][0] if z > .05 else I[-1][0]
def disc(rad_, NR, NA, up=lambda q: 0.): return [(0, 0, 0)]+[(rad_*i/NR*math.cos(TAU*j/NA), rad_*i/NR*math.sin(TAU*j/NA), up(i/NR)) for i in range(1, NR+1) for j in range(NA)], [(0, 1+j, 1+(j+1) % NA) for j in range(NA)]+[(1+(i-1)*NA+j, 1+i*NA+j, 1+i*NA+(j+1) % NA, 1+(i-1)*NA+(j+1) % NA) for i in range(1, NR) for j in range(NA)]
def sau(r): return next((lerp(z2, z1, (r-r2)/max(1e-9, r1-r2)) for (r1, z1), (r2, z2) in zip(crv(SAU)[63:], crv(SAU)[64:]) if r2 <= r <= r1), .0087)
def handle():
    Hn = crv([(.0300, .0462), (.0390, .0478), (.0480, .0448), (.0520, .0372), (.0490, .0285), (.0400, .0218), (.0262, .0178)], 9); sg = 24; v = []; az = math.radians(142); ca, sa = math.cos(az), math.sin(az)
    for i, (x, z) in enumerate(Hn):
        a, c = Vector(Hn[max(0, i-1)]), Vector(Hn[min(len(Hn)-1, i+1)]); d = (c-a).normalized(); nrm = Vector((-d.y, d.x)); q = i/(len(Hn)-1); fl = 1+1.1*max(0, 1-q/.13)**2+1.2*max(0, 1-(1-q)/.13)**2; th = .0023*fl; wd = .0046*(1-.18*math.sin(math.pi*q))*(1+.7*(fl-1))
        for j in range(sg): t = TAU*j/sg; px, pz, py = x+nrm.x*th*math.cos(t), z+nrm.y*th*math.cos(t), wd*math.sin(t); v.append((px*ca-py*sa, px*sa+py*ca, pz))
    return v, [(i*sg+j, i*sg+(j+1) % sg, (i+1)*sg+(j+1) % sg, (i+1)*sg+j) for i in range(len(Hn)-1) for j in range(sg)]
def spoon_mesh():
    """render script"""
    n = 72; mM = 17; v = []
    for i in range(n):
        s = i/(n-1); x = .013-.106*s
        neck = lerp(.0019, .0046, smooth((s-.30)/.62)); w = max(.0088*math.sqrt(max(0, 1-((s-.125)/.126)**2)), neck if s > .19 else .0003)
        if s > .955: w = .0046*math.sqrt(max(0, 1-((s-.955)/.0455)**2))+.0002
        z = .0046+.0035*math.sin(math.pi*min(1, max(0, (s-.25)/.75)))-.0015*smooth((s-.8)/.2); dish = .0044*max(0, 1-((s-.125)/.126)**2)**.8
        for j in range(mM): u = j/(mM-1)*2-1; v.append((x, u*w, z+.0002-dish*(1-u*u)-(.0005*u*u*smooth((s-.24)/.1))+.0004*math.exp(-((abs(u)-.72)/.12)**2)*smooth((s-.45)/.2)))
    return v, [(i*mM+j, i*mM+j+1, (i+1)*mM+j+1, (i+1)*mM+j) for i in range(n-1) for j in range(mM-1)]
def settle(v, yw, xy_):
    """render script"""
    top_ = crv(SAU)[63:]; best = None
    def ground(q): return -.0002 if q > .0622 else next((lerp(z2, z1, (q-r2)/max(1e-9, r1-r2)) for (r1, z1), (r2, z2) in zip(top_, top_[1:]) if r2 <= q <= r1), .0175)
    for k in range(-20, 61):
        a = math.radians(k*.25); ca_, sa_ = math.cos(a), math.sin(a); need = -1; mean = 0
        for x, y, z in v[::3]:
            X, Z = x*ca_+z*sa_, -x*sa_+z*ca_-.0011; need = max(need, ground(math.hypot(xy_[0]+X*math.cos(yw)-y*math.sin(yw), xy_[1]+X*math.sin(yw)+y*math.cos(yw)))-Z); mean += Z+.0011
        g_ = need+mean/len(v[::3])
        if best is None or g_ < best[0]: best = (g_, a, need)
    return best[1], best[2]

@cached
def m_bar_china():
    global N, J
    m, nt, b = tree('bar_china'); N = nt.nodes.new; J = nt.links.new
    tc = N('ShaderNodeTexCoord'); P0 = tc.outputs['Object']; xy = N('ShaderNodeSeparateXYZ'); J(P0, xy.inputs[0]); oi = N('ShaderNodeObjectInfo'); iscup = oi.outputs['Object Index']; rad = ma('SQRT', ma('ADD', ma('MULTIPLY', xy.outputs[0], xy.outputs[0]), ma('MULTIPLY', xy.outputs[1], xy.outputs[1]))); an = ma('ARCTAN2', xy.outputs[1], xy.outputs[0])
    soil = nz(P0, 42, 6, .7).outputs[0]; fine = nz(P0, 260, 3).outputs[0]; worn = nz(P0, 170, 5, 1.).outputs[0]
    vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 210; wv = N('ShaderNodeVectorMath'); wv.operation = 'MULTIPLY_ADD'; wv.inputs[1].default_value = (.012, .012, .012); J(nz(P0, 60, 3).outputs[1], wv.inputs[0]); J(P0, wv.inputs[2]); J(wv.outputs[0], vo.inputs['Vector'])
    craze = ma('MULTIPLY', rng(vo.outputs[0], .0, .035, 1., 0.), rng(soil, .45, .68, 0., .42))
    col = mix(rng(soil, .35, .75, 0., .30), (.72, .685, .60), (.55, .49, .39)); col = mix(craze, col, (.23, .15, .08))
    stripe = ma('MAXIMUM', ma('MULTIPLY', ma('MULTIPLY', ma('GREATER_THAN', xy.outputs[2], .0452), ma('LESS_THAN', xy.outputs[2], .0478)), ma('GREATER_THAN', rad, .0305)), ma('MULTIPLY', ma('MULTIPLY', ma('GREATER_THAN', xy.outputs[2], .0436), ma('LESS_THAN', xy.outputs[2], .0442)), ma('GREATER_THAN', rad, .0305)))
    stripe2 = ma('MULTIPLY', ma('GREATER_THAN', rad, .0560), ma('LESS_THAN', rad, .0586)); stripe = ma('ADD', ma('MULTIPLY', ma('MULTIPLY', stripe, ma('LESS_THAN', rad, .0336)), iscup), ma('MULTIPLY', stripe2, ma('SUBTRACT', 1., iscup)))
    patch = rng(nz(P0, 21, 3, .4).outputs[0], .40, .62); rub = ma('MULTIPLY', patch, rng(nz(P0, 300, 4, .3, (1, 1, .35)).outputs[0], .38, .56, .25, 1.))
    col = mix(ma('MULTIPLY', stripe, ma('SUBTRACT', .92, ma('MULTIPLY', rub, .80))), col, (.020, .055, .034))
    h_ = xy.outputs[2]; wide = ma('ADD', .013, ma('MULTIPLY', rng(h_, .022, .056), .052)); sway = ma('ADD', ma('MULTIPLY', ma('SINE', ma('MULTIPLY', h_, 120.)), .030), ma('MULTIPLY', ma('SUBTRACT', soil, .5), .16))
    away = ma('ABSOLUTE', ma('ADD', ma('ADD', an, 1.05), sway)); side = ma('DIVIDE', away, wide); body_ = ma('MULTIPLY', ma('SUBTRACT', 1., rng(side, .78, 1.05)), rng(h_, .0185, .0195)); edge_ = ma('MULTIPLY', body_, rng(side, .45, .92))
    bead = ma('SUBTRACT', 1., rng(ma('SQRT', ma('ADD', ma('POWER', ma('DIVIDE', away, .055), 2.), ma('POWER', ma('DIVIDE', ma('SUBTRACT', h_, .0188), .0021), 2.))), .75, 1.05))
    outer = ma('MULTIPLY', iscup, ma('GREATER_THAN', rad, .0236)); drip = ma('MULTIPLY', ma('MAXIMUM', ma('ADD', ma('MULTIPLY', body_, .34), ma('MULTIPLY', edge_, .42)), ma('MULTIPLY', bead, .95)), outer)
    puddle = ma('MULTIPLY', ma('MULTIPLY', gauss(rad, .0262, .0016), rng(ma('SINE', ma('ADD', an, 2.2)), -.2, .9)), ma('SUBTRACT', 1., iscup)); slop = ma('MULTIPLY', ma('MULTIPLY', gauss(rad, .0375, .0011), rng(soil, .42, .60, 0., .7)), ma('SUBTRACT', 1., iscup))
    wetc = ma('MINIMUM', ma('ADD', ma('ADD', drip, puddle), slop), 1.); col = mix(wetc, col, (.085, .034, .012)); scr = ma('MULTIPLY', rng(nz(P0, 90, 2, 0., (1, 26, 1)).outputs[0], .64, .72), .35); col = mix(scr, col, (.36, .35, .33)); J(col, b.inputs['Base Color'])
    J(ma('ADD', ma('ADD', .085, ma('MULTIPLY', rng(soil, .40, .72), .20)), ma('MULTIPLY', scr, .4)), b.inputs['Roughness']); b.inputs['Subsurface Weight'].default_value = .16; b.inputs['Subsurface Radius'].default_value = (.004, .0025, .0015); b.inputs['Subsurface Scale'].default_value = 1.
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .0004; J(ma('ADD', ma('MULTIPLY', nz(P0, 48, 2).outputs[0], .8), ma('MULTIPLY', craze, -.12)), bp.inputs['Height']); J(bp.outputs[0], b.inputs['Normal']); m["s04_cup"] = 1; return m
@cached
def m_coffee_film():
    global N, J
    m, nt, b = tree('coffee_film'); N = nt.nodes.new; J = nt.links.new; P0 = N('ShaderNodeTexCoord').outputs['Object']
    mxv = N('ShaderNodeVectorMath'); mxv.operation = 'MULTIPLY_ADD'; mxv.inputs[1].default_value = (.011, .011, 0); J(nz(P0, 90, 3).outputs[1], mxv.inputs[0]); J(P0, mxv.inputs[2])
    no = nz(mxv.outputs[0], 105, 7).outputs[0]; cr = N('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .49; e[0].color = (.0055, .0022, .0010, 1); e[1].position = .72; e[1].color = (.15, .066, .021, 1); q = e.new(.57); q.color = (.020, .0085, .0034, 1); J(no, cr.inputs[0]); J(cr.outputs[0], b.inputs['Base Color'])
    J(rng(no, .52, .74, .015, .15), b.inputs['Roughness']); b.inputs['IOR'].default_value = 1.36; m["s04_cup"] = 1; return m
@cached
def m_tide():
    global N, J
    m, nt, b = tree('tide'); N = nt.nodes.new; J = nt.links.new; b.inputs['Base Color'].default_value = (.070, .025, .008, 1); b.inputs['Roughness'].default_value = .20; P0 = N('ShaderNodeTexCoord').outputs['Object']; xy = N('ShaderNodeSeparateXYZ'); J(P0, xy.inputs[0]); no = nz(P0, 130, 5).outputs[0]
    n1 = nz(P0, 46, 4).outputs[0]; brk = nz(P0, 62, 4, .5, (1, 1, .30)).outputs[0]; z = ma('ADD', xy.outputs[2], ma('MULTIPLY', ma('SUBTRACT', n1, .5), .0034)); an = ma('ADD', ma('ARCTAN2', xy.outputs[0], xy.outputs[1]), ma('MULTIPLY', ma('SUBTRACT', n1, .5), .22))
    d = ma('SUBTRACT', LEVEL, z); under = rng(d, -.0002, .00025); fade = lambda k: ma('EXPONENT', ma('DIVIDE', ma('MAXIMUM', d, 0.), -k))
    line = ma('MULTIPLY', ma('MULTIPLY', under, fade(.0011)), rng(brk, .40, .60, .10, .85)); wash = ma('MULTIPLY', ma('MULTIPLY', under, fade(.0075)), rng(brk, .34, .66, .04, .46))
    def run(a, w, z0, z1, k):
        """render script"""
        q = ma('DIVIDE', ma('ABSOLUTE', ma('SUBTRACT', an, a)), ma('ADD', w*.35, ma('MULTIPLY', rng(z, z1, z0), w*.65))); body_ = ma('MULTIPLY', ma('SUBTRACT', 1., rng(q, .7, 1.1)), ma('MULTIPLY', rng(z, z1, z1+.0006), ma('SUBTRACT', 1., rng(z, z0-.0004, z0+.0006))))
        e = ma('SUBTRACT', 1., rng(ma('SQRT', ma('ADD', ma('POWER', ma('DIVIDE', ma('SUBTRACT', an, a), w*.75), 2.), ma('POWER', ma('DIVIDE', ma('SUBTRACT', z, z1), .0011), 2.))), .6, 1.1)); return ma('MULTIPLY', ma('MAXIMUM', ma('MULTIPLY', body_, ma('ADD', .30, ma('MULTIPLY', rng(q, .4, .9), .35))), ma('MULTIPLY', e, .8)), k)
    al = ma('ADD', line, wash)
    for a in ((2.62, .050, LEVEL, .0200, .9), (2.18, .030, LEVEL, .0285, .7), (-2.45, .040, LEVEL, .0165, .8), (-1.72, .028, LEVEL, .0262, .6), (1.35, .045, LEVEL, .0230, .8), (.15, .115, .0560, LEVEL, .75), (.36, .030, .0560, .0420, .6)): al = ma('MAXIMUM', al, run(*a))
    sip = ma('MULTIPLY', ma('SUBTRACT', 1., rng(ma('ABSOLUTE', an), .30, .75)), ma('MULTIPLY', ma('GREATER_THAN', z, LEVEL), rng(brk, .42, .62, 0., .22)))
    foot_ = ma('MULTIPLY', ma('SUBTRACT', 1., rng(z, .0105, .0170)), rng(no, .35, .65, .15, .50)); J(ma('MINIMUM', ma('ADD', ma('ADD', al, sip), foot_), 1.), b.inputs['Alpha']); J(mix(ma('MINIMUM', al, 1.), (.150, .062, .020), (.045, .016, .005)), b.inputs['Base Color']); m["s04_cup"] = 1; return m
@cached
def m_old_silver_plate():
    global N, J
    m, nt, b = tree('old_silver_plate'); N = nt.nodes.new; J = nt.links.new; b.inputs['Metallic'].default_value = 1; P0 = N('ShaderNodeTexCoord').outputs['Object']; xy = N('ShaderNodeSeparateXYZ'); J(P0, xy.inputs[0]); sm = nz(P0, 140, 5).outputs[0]; big_ = nz(P0, 38, 4, .8).outputs[0]
    J(ma('ADD', rng(sm, .38, .68, .10, .30), rng(big_, .52, .66, 0., .14)), b.inputs['Roughness']); tarn = rng(big_, .48, .70, 0., .75); c1 = mix(tarn, (.70, .66, .58), (.27, .20, .13)); J(mix(rng(ma('ADD', xy.outputs[0], ma('MULTIPLY', ma('SUBTRACT', sm, .5), .012)), -.012, -.004, 0., .8), c1, (.13, .060, .024)), b.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .0002; J(nz(P0, 1, 3, 0., (60, 2600, 400)).outputs[0], bp.inputs['Height']); J(bp.outputs[0], b.inputs['Normal']); m["s04_cup"] = 1; return m
@cached
def m_coffee_drop(): m, nt, b = tree('coffee_drop'); b.inputs['Base Color'].default_value = (.020, .008, .003, 1); b.inputs['Roughness'].default_value = .04; m['s04_cup'] = 1; return m

def rings(RAD, at, frames):
    global N, J
    g = D.node_groups.new('rings', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; J = g.links.new
    def val(): return N('ShaderNodeValue').outputs[0]
    gi, go, st = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeSetPosition'); po = N('GeometryNodeInputPosition'); xy = N('ShaderNodeSeparateXYZ'); J(po.outputs[0], xy.inputs[0])
    rr = ma('SQRT', ma('ADD', ma('MULTIPLY', xy.outputs[0], xy.outputs[0]), ma('MULTIPLY', xy.outputs[1], xy.outputs[1]))); th = ma('ARCTAN2', xy.outputs[1], xy.outputs[0]); A1, A2, A3, PH = val(), val(), val(), val()
    grow = ma('ADD', .45, ma('MULTIPLY', rr, .55/RAD)); inward = ma('MULTIPLY', ma('SINE', ma('ADD', ma('MULTIPLY', rr, 1150.), PH)), grow); back = ma('SINE', ma('SUBTRACT', ma('MULTIPLY', rr, 1560.), ma('MULTIPLY', PH, 1.27)))
    lobes = ma('MULTIPLY', ma('COSINE', ma('ADD', ma('MULTIPLY', th, 7.), ma('MULTIPLY', PH, .31))), ma('SINE', ma('ADD', ma('MULTIPLY', rr, 700.), PH))); tiny = ma('SINE', ma('SUBTRACT', ma('MULTIPLY', rr, 2500.), ma('MULTIPLY', PH, 2.1)))
    hh = ma('ADD', ma('ADD', ma('MULTIPLY', inward, A1), ma('MULTIPLY', back, A2)), ma('ADD', ma('MULTIPLY', ma('MULTIPLY', lobes, ma('MULTIPLY', rr, 1/RAD)), ma('MULTIPLY', A2, .8)), ma('MULTIPLY', tiny, A3)))
    hh = ma('MULTIPLY', hh, ma('MINIMUM', ma('MULTIPLY', rr, 700.), 1.)); lip = ma('MULTIPLY', ma('POWER', ma('DIVIDE', rr, RAD), 24.), .0008)
    co = N('ShaderNodeCombineXYZ'); J(ma('ADD', hh, lip), co.inputs[2]); J(gi.outputs[0], st.inputs[0]); J(co.outputs[0], st.inputs['Offset']); J(st.outputs[0], go.inputs[0])
    for f in range(1, frames+2):
        for q, x in zip((A1, A2, A3, PH), at((f-1)/30)): q.default_value = x; q.keyframe_insert('default_value', frame=f)
    linear(g); return g

class Set: pass
def build(loc=PAUL, rot=0., fill=1., ripple=0., spoon=True, frames=660, phase0=0.):
    P = Set(); P.root = link(D.objects.new('paul_cup_set', None)); P.root.empty_display_size = .02; P.root.location = loc; P.root.rotation_euler = (0, 0, rot); P.level = LEVEL
    def put(name, me, at=(0, 0, 0)): o = link(D.objects.new(name, me)); o.parent = P.root; o.location = at; return o
    P.saucer = put('saucer', mesh('saucer', *lathe(crv(SAU), wob=.006), m_bar_china())); P.saucer.pass_index = 0
    v, f = lathe(crv(CUP), wob=.005); hv, hf = handle(); b = len(v); P.cup = put('espresso_cup', mesh('espresso_cup', v+hv, f+[tuple(b+i for i in q) for q in hf], m_bar_china()), FOOT); P.cup.pass_index = 1
    RAD = wall(LEVEL)+.0001; P.coffee = put('coffee_surface', mesh('coffee_surface', *disc(RAD, 60, 128), m_coffee_film()), FOOT+Vector((0, 0, LEVEL)))
    def at(t):
        a = ripple(t) if callable(ripple) else ripple
        return a if hasattr(a, '__len__') else (.000085*a, .00005*a*a, 0., 34.*(t-phase0))
    P.coffee.modifiers.new('rings', 'NODES').node_group = rings(RAD, at, frames)
    BOT = .0092; NZ, NA = 60, 160; w = [(wall(BOT+(.0550-BOT)*i/NZ)-.00028, BOT+(.0550-BOT)*i/NZ) for i in range(NZ+1)]
    P.tide = put('tide_line', mesh('tide_line', *lathe(w, NA), m_tide()), FOOT); P.tide.visible_shadow = False
    P.last = put('last_film', mesh('last_film', *disc(wall(.0100)+.0001, 24, 96, lambda q: .0007*q**14), m_coffee_film()), FOOT+Vector((0, 0, .0100)))
    full = fill > .5; P.coffee.hide_render = not full; P.tide.hide_render = P.last.hide_render = full
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1); me = D.meshes.new('drop'); bm.to_mesh(me); bm.free(); me.materials.append(m_coffee_drop()); P.drops = []
    for p in me.polygons: p.use_smooth = True
    for a, d, s in ((-1.95, .041, .0021), (-1.74, .0455, .0011), (-2.5, .048, .0008), (-2.3, .0395, .0014), (.9, .046, .0015)): o = put('drop', me, (d*math.cos(a), d*math.sin(a), sau(d))); o.scale = (s, s*1.2, s*.42); o.rotation_euler = (0, 0, a); P.drops.append(o)
    v, f = spoon_mesh(); P.yaw = SPOON_YAW; P.lay, z = settle(v, P.yaw, SPOON_AT); P.rest = Vector((*SPOON_AT, z+.0001)); P.spoon = None
    if spoon:
        o = P.spoon = put('teaspoon', mesh('teaspoon', v, f, m_old_silver_plate())); q = o.modifiers.new('thick', 'SOLIDIFY'); q.thickness = .0011; q.offset = 1; q = o.modifiers.new('edge', 'BEVEL'); q.width = .0003; q.segments = 2; q = o.modifiers.new('sub', 'SUBSURF'); q.levels = q.render_levels = 1
        o.matrix_basis = Matrix.Translation(P.rest) @ Matrix.Rotation(P.yaw, 4, 'Z') @ Matrix.Rotation(P.lay, 4, 'Y')
    def jump(fn, last=frames):
        for f in range(1, last+1):
            for o, z in ((P.cup, 0), (P.coffee, LEVEL)): o.location = FOOT+Vector((0, 0, z+fn((f-1)/30))); o.keyframe_insert('location', frame=f)
    def drunk(sec):
        for o, before in ((P.coffee, True), (P.tide, False), (P.last, False)): o.hide_render = not before; o.keyframe_insert('hide_render', frame=1); o.hide_render = before; o.keyframe_insert('hide_render', frame=int(1+sec*30))
    P.jump = jump; P.drunk = drunk; bpy.context.view_layer.update(); return P
