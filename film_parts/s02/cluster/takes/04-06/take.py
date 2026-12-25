"""render script"""
import bpy, os, sys, math, random, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import s04_common as K
import look
import s04_table as TB
import s04_ripple as RP
T = '04-06'; D = bpy.data; S = bpy.context.scene; END = 14.5; NF = 437; TEX = os.path.join(HERE, 'tex')
PKME = D.objects['烟盒.002'].data.copy(); PKME.materials[0] = PKME.materials[0].copy()
K.begin(T, smoke=.014); R = random.Random(406); bpy.context.view_layer.update()
def img(n, data=False): i = D.images.load(os.path.join(TEX, n+'.jpg'), check_existing=True); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i

def link(o): S.collection.objects.link(o); return o
def mesh(name, v, f, m=None):
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.update(); o = link(D.objects.new(name, me)); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    if m: me.materials.append(m)
    return o
def box(name, size, m, bevel=.001, parent=None, loc=(0, 0, 0), seg=3):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=size, verts=b.verts)
    if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=seg, profile=.5, affect='EDGES')
    me = D.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(m); o = link(D.objects.new(name, me)); o.location = loc; o.parent = parent
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40)); return o
def ico(name, r, m, warp=0):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)
    for v in b.verts: v.co *= r*(1+warp*noise.noise(v.co*1.7))
    me = D.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); return me
def n3(x, y, z): return noise.noise(Vector((x, y, z)))
def wire(name, pts, r, m, t0, t1):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 2; s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = link(D.objects.new(name, c)); c.materials.append(m); K.key(c, 'bevel_factor_end', t0, 0.); K.key(c, 'bevel_factor_end', t1, 1.); K.show_from(o, t0); return o

def nodes(nt):
    N = nt.nodes.new; L = nt.links.new
    def ma(op, a, b=None):
        q = N('ShaderNodeMath'); q.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): q.inputs[i].default_value = x
            else: L(x, q.inputs[i])
        return q.outputs[0]
    return N, L, ma

bpy.context.view_layer.update(); st = D.objects['Sal的矮凳']; M0 = st.matrix_world.copy(); low = [v.co for v in st.data.vertices if (M0@v.co).z < .03]; top = max((M0@v.co).z for v in st.data.vertices)
FEET = {}
for sx in (-1, 1):
    for sy in (-1, 1): q = [M0@c for c in low if c.x*sx > 0 and c.y*sy > 0]; FEET[sx, sy] = sum(q, Vector())/len(q)
order = sorted(FEET, key=lambda k: FEET[k].x); FOOT = FEET[order[0]].copy(); FAR_ = FEET[(-order[0][0], -order[0][1])]; side = [FEET[k] for k in FEET if k not in (order[0], (-order[0][0], -order[0][1]))]; FOOT.z = 0
back = Vector((-.785, .62, 0)); rgt0 = Vector((-.62, -.785, 0)); F = lambda r, z, d=0: FOOT+rgt0*r+back*d+Vector((0, 0, z))
HANKY = F(.105, 0, .010); HROT = 4.044

def swap(m, a, new, data=False):
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and a in n.image.name: n.image = img(new, data)
sm_ = st.data.materials[0]; swap(sm_, 'stool_diff', 'stool_diff'); swap(sm_, 'stool_rough', 'stool_rough', True); swap(sm_, 'stool_nor', 'stool_nor', True)
nt = sm_.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = -.022
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .004; mr.inputs['From Max'].default_value = .012; mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0; L = nt.links.new
L(tc.outputs['Object'], sx.inputs[0]); L(tc.outputs['Object'], nz.inputs['Vector']); L(nz.outputs[0], ad.inputs[0]); L(sx.outputs['Z'], ad.inputs[2]); L(ad.outputs[0], mr.inputs[0])
for s_, dark in (('Base Color', (.045, .028, .018, 1)), ('Roughness', (.42,)*3+(1,))):
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; w = nt.nodes.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = .8; L(mr.outputs[0], w.inputs[0]); L(w.outputs[0], mx.inputs[0]); L(b.inputs[s_].links[0].from_socket, mx.inputs[6]); mx.inputs[7].default_value = dark; L(mx.outputs[2], b.inputs[s_])

b = sm_.node_tree.nodes['Principled BSDF']; mx0 = b.inputs['Base Color'].links[0].from_node; src_ = mx0.inputs[6].links[0].from_socket; N, L, ma = nodes(nt); bw = N('ShaderNodeRGBToBW'); L(src_, bw.inputs[0])
def mr_(x, a, b_, c=0., d=1.): q = N('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; L(x, q.inputs[0]); [setattr(q.inputs[i+1], 'default_value', v) for i, v in enumerate((a, b_, c, d))]; return q.outputs[0]
def cm_(f_, x, y):
    q = N('ShaderNodeMix'); q.data_type = 'RGBA'; L(f_, q.inputs[0])
    for i, v in ((6, x), (7, y)):
        if hasattr(v, 'is_output'): L(v, q.inputs[i])
        else: q.inputs[i].default_value = (*v, 1)
    return q.outputs[2]
ob_ = N('ShaderNodeTexCoord').outputs['Object']; ge = N('ShaderNodeNewGeometry'); up_ = N('ShaderNodeSeparateXYZ'); L(ge.outputs['True Normal'], up_.inputs[0]); zs_ = N('ShaderNodeSeparateXYZ'); L(ob_, zs_.inputs[0]); n_c = N('ShaderNodeTexNoise'); n_c.inputs['Scale'].default_value = 70; n_c.inputs['Detail'].default_value = 7; n_c.inputs['Roughness'].default_value = .62; L(ob_, n_c.inputs['Vector']); g_c = N('ShaderNodeTexNoise'); g_c.inputs['Detail'].default_value = 5; mpg = N('ShaderNodeMapping'); mpg.inputs['Scale'].default_value = (130, 130, 130); L(ob_, mpg.inputs[0]); L(mpg.outputs[0], g_c.inputs['Vector'])
kick = ma('MULTIPLY', mr_(up_.outputs[2], -.15, .75), ma('MULTIPLY', mr_(zs_.outputs[2], .05, .06), mr_(zs_.outputs[2], .26, .27, 1, 0))); chip = mr_(ma('ADD', n_c.outputs[0], ma('MULTIPLY', kick, .30)), .705, .725); chip = ma('MULTIPLY', chip, kick)
paint = cm_(mr_(bw.outputs[0], .05, .6), (.030, .017, .011), (.075, .042, .026)); bare = cm_(mr_(g_c.outputs[0], .35, .65), (.16, .105, .062), (.30, .21, .13)); L(cm_(chip, paint, bare), mx0.inputs[6])
cb_ = N('ShaderNodeBump'); cb_.inputs['Strength'].default_value = .9; cb_.inputs['Distance'].default_value = .00025; L(ma('SUBTRACT', 1., chip), cb_.inputs['Height']); L(b.inputs['Normal'].links[0].from_socket, cb_.inputs['Normal']); L(cb_.outputs[0], b.inputs['Normal'])
fl = D.objects['地面'].data.materials[0]; nt = fl.node_tree; L = nt.links.new
for n in list(nt.nodes):
    if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('Terrazzo013'):
        n.image = img('terrazzo_col'); dn = nt.nodes.new('ShaderNodeTexImage'); dn.image = img('terrazzo_disp', True); L(n.inputs['Vector'].links[0].from_socket, dn.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .0012; L(dn.outputs[0], bp.inputs['Height'])
        for b in [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED']:
            if b.inputs['Normal'].is_linked: L(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
            L(bp.outputs[0], b.inputs['Normal'])
        break

TAPS = []; t = .08
while t < 4.62: TAPS.append((t, (.0052+.0022*noise.noise(Vector((t*1.3, 5, 1))))*(1.25 if R.random() < .16 else 1))); t += .205+.05*noise.noise(Vector((t*2.1, 1, 8)))+(.13 if R.random() < .10 else 0)
TAPS.append((4.70, .0068)); STOP = 4.70
TAPS += [(8.30, .003), (8.72, .0036), (8.95, .0045), (9.16, .005)]; t = 9.35
while t < 14.5: TAPS.append((t, .0060+.0022*noise.noise(Vector((t*1.3, 5, 1))))); t += .178+.035*noise.noise(Vector((t*2.1, 1, 8)))
def lift(t):
    for i, (a, h) in enumerate(TAPS):
        gap = a-(TAPS[i-1][0] if i else a-.2); up = min(.15, gap*.70)
        if a-up <= t < a: x = (t-a+up)/up; return h*(1-(2*x**.8-1)**2)
        if a <= t < a+.045: x = (t-a)/.045; return h*.13*4*x*(1-x)
    return 0.
ax = (side[0]-side[1]).normalized(); piv = Vector((FAR_.x, FAR_.y, 0)); arm = (FOOT-piv)-ax*(FOOT-piv).dot(ax)
if (Matrix.Rotation(.01, 3, ax)@arm).z < 0: ax = -ax
st.rotation_mode = 'XYZ'
for f in range(0, NF):
    t = (f-1)/30; m = Matrix.Translation(piv)@Matrix.Rotation(lift(t)/arm.length, 4, ax)@Matrix.Translation(-piv)@M0; st.location = m.translation; st.rotation_euler = m.to_euler('XYZ'); st.keyframe_insert('location', frame=f); st.keyframe_insert('rotation_euler', frame=f)
for c in K.curves(st):
    for k in c.keyframe_points: k.interpolation = 'LINEAR'
for i, (a, h) in enumerate(TAPS):
    if a < END: K.sound(a, '木凳脚磕在水磨石上，嗒', st, min(1, h/.007), '脚边有薄薄一层水，带一点湿声')

Z = np.load(os.path.join(HERE, 'hanky.npz')); HP = Z['p'].astype(float); hn = int(round(HP.shape[1]**.5)); HL = float(Z['L'])
HF = [(j*hn+i, j*hn+i+1, (j+1)*hn+i+1, (j+1)*hn+i) for j in range(hn-1) for i in range(hn-1)]
def linen(name, base, wet, trans, weave=1., cloth=True):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L, ma = nodes(nt); b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; uv = N('ShaderNodeUVMap'); wa = N('ShaderNodeAttribute'); wa.attribute_name = 'wet'; W = wa.outputs['Fac']
    def mr(x, a, b_, c=0., d=1.): q = N('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; L(x, q.inputs[0]); [setattr(q.inputs[i+1], 'default_value', v) for i, v in enumerate((a, b_, c, d))]; return q.outputs[0]
    def nz(sc, det=4, dist=0.): n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Distortion'].default_value = dist; L(uv.outputs[0], n.inputs['Vector']); return n.outputs[0]
    def mix(f_, x, col, mode='MIX'):
        q = N('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = mode; L(f_, q.inputs[0])
        for i, v in ((6, x), (7, col)):
            if hasattr(v, 'is_output'): L(v, q.inputs[i])
            else: q.inputs[i].default_value = (*v, 1)
        return q.outputs[2]
    ni = N('ShaderNodeTexImage'); ni.image = img('cloth_nor', True); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (HL/.291, HL/.281, 1); L(uv.outputs[0], mp.inputs[0]); L(mp.outputs[0], ni.inputs[0]); nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = weave; L(ni.outputs[0], nm.inputs['Color'])
    col = mix(mr(nz(2.6, 5, .6), .52, .74, 0, .55), base, tuple(x*y for x, y in zip(base, (.90, .84, .72))))
    sx = N('ShaderNodeSeparateXYZ'); L(uv.outputs[0], sx.inputs[0]); U, V_ = sx.outputs[0], sx.outputs[1]; eu = ma('MINIMUM', U, ma('SUBTRACT', 1., U)); ev = ma('MINIMUM', V_, ma('SUBTRACT', 1., V_)); ed = ma('MULTIPLY', ma('MINIMUM', eu, ev), HL*1000); hgt = ma('MULTIPLY', nz(60, 5), .25)
    if cloth:
        al = ma('ADD', ma('MULTIPLY', ma('LESS_THAN', eu, ev), V_), ma('MULTIPLY', ma('GREATER_THAN', eu, ev), U)); ph = ma('FRACT', ma('MULTIPLY', al, HL*1000/2.1)); dash = ma('MULTIPLY', mr(ma('ABSOLUTE', ma('SUBTRACT', ph, .5)), .30, .36, 1, 0), mr(ma('ABSOLUTE', ma('SUBTRACT', ed, 3.7)), .16, .30, 1, 0)); hem = mr(ed, 4.2, 4.6, 1, 0)
        puck = ma('MULTIPLY', ma('SINE', ma('MULTIPLY', al, 6.2832*HL*1000/2.1)), mr(ma('ABSOLUTE', ma('SUBTRACT', ed, 3.9)), .2, 2.2, .35, 0)); hgt = ma('ADD', ma('ADD', hgt, ma('MULTIPLY', hem, .9)), ma('ADD', puck, ma('MULTIPLY', dash, .5))); col = mix(dash, col, (.93, .92, .88)); col = mix(ma('MULTIPLY', mr(ma('ABSOLUTE', ma('SUBTRACT', ed, 4.4)), .15, .7, 1, 0), .35), col, (.45, .43, .40), 'MULTIPLY')
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .00035; L(hgt, bp.inputs['Height']); L(nm.outputs[0], bp.inputs['Normal'])
    col = mix(W, col, wet); L(col, b.inputs['Base Color']); L(mr(W, 0, 1, .9, .30), b.inputs['Roughness']); L(bp.outputs[0], b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value = .35; b.inputs['Sheen Weight'].default_value = .10; b.inputs['Sheen Roughness'].default_value = .4
    tl = N('ShaderNodeBsdfTranslucent'); L(col, tl.inputs[0]); L(bp.outputs[0], tl.inputs['Normal']); mx = N('ShaderNodeMixShader'); L(ma('MULTIPLY', mr(W, 0, 1, trans, trans*.8), ma('SUBTRACT', 1., ma('MULTIPLY', hem, .45)) if cloth else 1.), mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); last = mx.outputs[0]
    if cloth: tp = N('ShaderNodeBsdfTransparent'); tp.inputs[0].default_value = (.90, .91, .92, 1); m2 = N('ShaderNodeMixShader'); L(ma('MULTIPLY', mr(W, .35, 1, .03, .42), ma('SUBTRACT', 1., ma('MULTIPLY', hem, .5))), m2.inputs[0]); L(last, m2.inputs[1]); L(tp.outputs[0], m2.inputs[2]); last = m2.outputs[0]
    L(last, out.inputs[0]); return m
def cloth(name, shape, m, loc, rot, sc, wet=True):
    o = mesh(name, [tuple(p) for p in shape], HF, m); o.location = loc; o.rotation_euler = rot; o.scale = (sc,)*3; me = o.data; u = me.uv_layers.new(name='UVMap'); q = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', q); I, J = np.arange(hn*hn) % hn, np.arange(hn*hn)//hn; u.data.foreach_set('uv', (np.stack([q % hn, q//hn], 1)/(hn-1)).ravel())
    cd = np.hypot(I, J)/(hn-1)*HL; ns = np.array([n3(p[0]*40, p[1]*40, 3)+.5*n3(p[0]*130, p[1]*130, p[2]*90) for p in shape]); z = np.asarray(shape)[:, 2]
    w = np.maximum(np.clip((.080+.030*ns-cd)/.022, 0, 1), np.clip((.0085+.007*ns-z)/.006, 0, 1)) if wet else np.zeros(hn*hn); w = w*w*(3-2*w); at_ = me.attributes.new('wet', 'FLOAT', 'POINT'); at_.data.foreach_set('value', w.astype('f4'))
    e = np.minimum(np.minimum(I, hn-1-I), np.minimum(J, hn-1-J))/(hn-1)*HL; vg = o.vertex_groups.new(name='hem'); vg.add([int(i) for i in np.nonzero(e < .0042)[0]], 1., 'REPLACE'); so = o.modifiers.new('s', 'SUBSURF'); so.levels = so.render_levels = 2 if wet else 1; so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = .0008 if wet else .0002; so.offset = 0
    if wet: so.vertex_group = 'hem'; so.thickness_vertex_group = .36
    return o
hk = cloth('hanky', HP[0], linen('linen', (.76, .745, .70), (.30, .31, .32), .42, .9), HANKY, (0, 0, HROT), 1.); hk.shape_key_add(name='a', from_mix=False); LT = ((0, 0), (.5, .10), (1.5, .16), (4.6, .26), (6.7, .30), (6.95, .52), (7.5, .62), (10, .75), (14.5, 1))
for i in range(1, len(HP)):
    sk = hk.shape_key_add(name='open%d' % i, from_mix=False); sk.value = 0; sk.data.foreach_set('co', HP[i].ravel())
    for f in range(0, NF, 3): t = (f-1)/30; x = float(np.interp(t, [q[0] for q in LT], [q[1] for q in LT]))*(len(HP)-1); sk.value = max(0, 1-abs(x-i)); sk.keyframe_insert('value', frame=f)

DROPS = [2.55, 7.35]; DRIP = F(-.030, 0, .055); FALL = .22
def ripples(o, slots, wave, speed, decay, width):
    """render script"""
    nt = D.node_groups.new('ripples', 'GeometryNodeTree'); nt.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); nt.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L, ma = nodes(nt)
    gi = N('NodeGroupInput'); go = N('NodeGroupOutput'); sp = N('GeometryNodeSetPosition'); po = N('GeometryNodeInputPosition'); at_ = N('GeometryNodeInputNamedAttribute'); at_.data_type = 'FLOAT'; at_.inputs['Name'].default_value = 'free'; tot = 0.
    for c, hits in slots:
        ds = N('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; L(po.outputs[0], ds.inputs[0]); ds.inputs[1].default_value = c; r = N('ShaderNodeValue').outputs[0]; am = N('ShaderNodeValue').outputs[0]
        x = ma('SUBTRACT', ds.outputs['Value'], r); g = ma('MULTIPLY', ma('COSINE', ma('MULTIPLY', x, 2*math.pi/wave)), ma('EXPONENT', ma('MULTIPLY', ma('MULTIPLY', x, x), -1/width**2))); tot = ma('ADD', ma('MULTIPLY', g, am), tot)
        for f in range(0, NF):
            t = (f-1)/30; h = [(t-a, A) for a, A in hits if t >= a]; u, A = h[-1] if h else (9, 0); r.default_value = u*speed; am.default_value = A*math.exp(-decay*u)*min(1, u/.03+.3) if u < 2.5 else 0
            r.keyframe_insert('default_value', frame=f); am.keyframe_insert('default_value', frame=f)
    for c in K.curves(nt):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
    cb = N('ShaderNodeCombineXYZ'); L(ma('MULTIPLY', tot, at_.outputs['Attribute']), cb.inputs['Z']); L(gi.outputs[0], sp.inputs['Geometry']); L(cb.outputs[0], sp.inputs['Offset']); L(sp.outputs[0], go.inputs[0]); o.modifiers.new('ripples', 'NODES').node_group = nt
def water_mat(name, tint, soft=None):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L, ma = nodes(nt); co = N('ShaderNodeTexCoord').outputs['Object']
    tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .02; fn = N('ShaderNodeFresnel'); fn.inputs[0].default_value = 1.36; a = N('ShaderNodeMixShader'); L(fn.outputs[0], a.inputs[0]); L(tr.outputs[0], a.inputs[1]); L(gl.outputs[0], a.inputs[2]); out = N('ShaderNodeOutputMaterial')
    if soft:
        nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2/soft; nz.inputs['Detail'].default_value = 5; L(co, nz.inputs['Vector']); le = N('ShaderNodeVectorMath'); le.operation = 'LENGTH'; L(co, le.inputs[0]); mr = N('ShaderNodeMapRange'); mr.inputs['From Max'].default_value = .1; L(ma('SUBTRACT', ma('MULTIPLY', nz.outputs[0], 1.5), ma('DIVIDE', le.outputs['Value'], soft)), mr.inputs[0]); cl = N('ShaderNodeBsdfTransparent'); e = N('ShaderNodeMixShader'); L(mr.outputs[0], e.inputs[0]); L(cl.outputs[0], e.inputs[1]); L(a.outputs[0], e.inputs[2]); a = e
    L(a.outputs[0], out.inputs[0]); return m
na, nr = 150, 100; v = [(0, 0, .0014)]; free = [1.]
for i in range(1, nr+1):
    for j in range(na):
        a = 2*math.pi*j/na; q = Vector((math.cos(a), math.sin(a), 0)); Rm = .118*(1+.55*noise.noise(q*1.3+Vector((3, 1, 0)))+.22*noise.noise(q*3.7)+.08*noise.noise(q*9))+.045*max(0, q.dot(Vector((-.9, .43, 0)))); u = i/nr
        v.append((q.x*Rm*u, q.y*Rm*u, .0003+.0013*(1-u**9)**.5)); free.append(1-u**5)
f = [(0, 1+j, 1+(j+1) % na) for j in range(na)]+[(1+(i-1)*na+j, 1+i*na+j, 1+i*na+(j+1) % na, 1+(i-1)*na+(j+1) % na) for i in range(1, nr) for j in range(na)]
pud = mesh('puddle', v, f, water_mat('melt_water', (.50, .49, .47))); pud.location = (FOOT.x, FOOT.y, 0); pud.visible_shadow = False; at_ = pud.data.attributes.new('free', 'FLOAT', 'POINT'); at_.data.foreach_set('value', free)
ripples(pud, [(Vector((0, 0, 0)), [(a, h*.20) for a, h in TAPS[i::4]]) for i in range(4)]+[(DRIP-FOOT, [(a+FALL, .0017) for a in DROPS])], .013, .30, 3.6, .016)
n = 48; r = .088; seat = mesh('wet_seat', [(0, 0, 0)]+[(math.cos(2*math.pi*i/n)*r, math.sin(2*math.pi*i/n)*r, 0) for i in range(n)], [(0, 1+i, 1+(i+1) % n) for i in range(n)], water_mat('seat_water', (.42, .42, .43), r)); seat.visible_shadow = False
ctr = sum(FEET.values(), Vector())/4; seat.parent = st; seat.matrix_parent_inverse = M0.inverted(); seat.location = (ctr.x-.012, ctr.y+.01, top+.0012)

ice = K.mat('ice_glass', (.90, .95, 1), .22, transmission=.85, bump=.4, bump_scale=500); ice.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.31; sm = [ico('slush%d' % i, 1, ice, .5+.2*i) for i in range(3)]; salt = box('salt', (1, 1, .8), K.mat('road_salt', (.75, .74, .70), .5, transmission=.3), .18); salt.scale = (0, 0, 0); salt.hide_render = True
for i in range(90):
    ic = i < 16; o = link(D.objects.new('slush', sm[i % 3] if ic else salt.data)); a = R.uniform(0, 6.28); r = R.uniform(.035, .15) if ic else R.uniform(.03, .34)**1.0; q = R.uniform(.0012, .0042) if ic else R.uniform(.0004, .0012); o.location = (FOOT.x-.02+math.cos(a)*r, FOOT.y+math.sin(a)*r, .0012 if ic else q*.4); o.rotation_euler = (0 if ic else R.uniform(-.4, .4), 0, a*3)
    if ic: K.key(o, 'scale', 0, (q, q*.8, q*.6), 'LINEAR'); K.key(o, 'scale', END, (q*.75, q*.6, q*.32), 'LINEAR')
    else: o.scale = (q, q*R.uniform(.6, 1), q)
wm = K.mat('drop', (1, 1, 1), .0, transmission=1.); wm.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.33; drop = link(D.objects.new('drop', ico('drop', .0032, wm)))
for f in range(0, NF):
    t = (f-1)/30; nx = min([a for a in DROPS if a+FALL >= t], default=99); u = t-nx; z0 = .240
    if u < 0: s = max(.02, 1+u*.6); drop.location = (DRIP.x, DRIP.y, z0-.003*s); drop.scale = (s*.85, s*.85, s*1.1)
    else: drop.location = (DRIP.x, DRIP.y, max(.001, z0-4.9*u*u)); drop.scale = (.8, .8, 1.5)
    drop.keyframe_insert('location', frame=f); drop.keyframe_insert('scale', frame=f)

FR = max(math.hypot((M0@c).x-FOOT.x, (M0@c).y-FOOT.y) for c in low if ((M0@c).xy-FOOT.xy).length < .05)*.80; SPR = []; rs_ = random.Random(77)
for i, (a, h) in enumerate(TAPS):
    for j in range(11):
        k = min(1.35, h/.0055); th = rs_.uniform(0, 6.283); sp_ = k*rs_.uniform(.10, .42); vz = k*rs_.choice((.22, .34, .5, .68))*rs_.uniform(.75, 1.2); q = Vector((math.cos(th), math.sin(th), 0)); SPR.append((a, j, i % 3, FOOT+q*FR+Vector((0, 0, .0016)), q*sp_+Vector((0, 0, vz)), rs_.choice((.00028, .00038, .0005, .0007, .00095)), 2*vz/9.81))
for b_ in range(3):
    for j in range(11):
        o = link(D.objects.new('spray', drop.data)); mine = [s_ for s_ in SPR if s_[1] == j and s_[2] == b_]
        for f in range(0, NF):
            t = (f-1)/30; on_ = [s_ for s_ in mine if 0 <= t-s_[0] < s_[6]]
            if on_: a, _, _, p0, ve, r_, _ = on_[-1]; u = t-a; vv_ = ve+Vector((0, 0, -9.81*u)); o.location = p0+ve*u+Vector((0, 0, -4.905*u*u)); st_ = 1+.35*min(1, vv_.length); o.scale = Vector((1, 1, st_))*(r_/.0032); o.rotation_euler = vv_.to_track_quat('Z', 'Y').to_euler()
            else: o.location = (FOOT.x, FOOT.y, -.03); o.scale = (.1, .1, .1)
            for c_ in ('location', 'scale', 'rotation_euler'): o.keyframe_insert(c_, frame=f)
        for c in K.curves(o):
            for k_ in c.keyframe_points: k_.interpolation = 'CONSTANT' if 'rotation' in c.data_path else 'LINEAR'
K.sound(.35, '细水珠从凳脚底下溅出来，落回水里，沙沙的', pud, .2, '跟着每一下磕'); K.sound(9.4, '细水珠又溅起来', pud, .2, '跟着每一下磕')
for a in DROPS: K.sound(a+FALL, '一滴雪水落进地上的水洼', pud, .5 if a > 5 else .25, '全屋最静的时候' if a > 5 else '')
K.sound(STOP+.02, '凳脚停死，木头受力吱一声', st, .5); K.sound(6.85, '湿棉布慢慢松开', D.objects['hanky'], .12)

NF5 = NF; STAND, ASK, DROP, NO = -9, -8, -7, -6; LIVE = list(range(140, 200))+list(range(325, NF)); sm = K.smooth; hop = lambda t, s, h: 0.
HIS = Vector((1.65, .17)); FAR = {'a': (2.039, .634), 'b': (2.178, .511), 'c': (1.985, .291)}
n1 = lambda *a: noise.noise(Vector((*a, 0, 0, 0)[:3])); sm = K.smooth
nerves = lambda t: 1.55*(1+.25*n1(t*2.3, 8)); knock = lambda t: 0.
ZF = TB.FELT
def on_c(o): p = o.matrix_world.translation; return 1.4 < p.x < 2.5 and -.2 < p.y < .9 and .6 < p.z < .95
LOOSE = [o for o in D.objects if on_c(o) and o.name.startswith(('牌.', '筹码', '弹盒', '霰弹', '烟盒', '记分便笺', '圆珠笔', '车钥匙', '烟灰', '雪茄', '身.', '灰头', '火.', '环.'))]
for o in [o for o in LOOSE if o.parent not in LOOSE]: o.matrix_world = Matrix.Translation((0, 0, .0053)) @ o.matrix_world
bpy.context.view_layer.update()
def off(o): o.hide_render = o.hide_viewport = True
for o in list(D.objects):
    n = o.name
    if any(n.startswith(f'空杯_{i}') for i in (3, 4, 5, 6)) and o.type != 'EMPTY': off(o)
    if n in ('筹码.074', '筹码.076', '筹码.077', '筹码.079'): off(o)
    if n.startswith(('弹盒', '霰弹_盒')) and o.type != 'EMPTY': off(o)
    elif o.parent is None and n.startswith('霰弹_') and n[3:].isdigit(): o.matrix_world = Matrix.Translation((.26, .42, 0)) @ o.matrix_world
    if n in ('牌.020', '牌.021', '牌.022', '牌.023', '牌.024'): o.matrix_world = Matrix.Translation((.035, -.125, 0)) @ o.matrix_world
bpy.context.view_layer.update()
flat = sorted([o for o in D.objects if o.name.startswith('牌.') and on_c(o)], key=lambda o: o.name); XY = list(FAR.values())+[tuple(HIS)]
for i, o in enumerate(flat):
    P = [o.matrix_world @ v.co for v in o.data.vertices]; c = sum(P, Vector())/len(P); e = max((P[1]-P[0], P[2]-P[1]), key=lambda v: v.length); near = min((c.xy-Vector(q)).length for q in XY); off(o)
    if near < .058: continue
    TB.card((c.x, c.y, ZF+.0005+max(0, c.z-ZF)*1.25), math.atan2(e.y, e.x)-math.pi/2, (R.uniform(.0003, .0022), R.uniform(.0002, .0014)), o, seed=i)
CARD = TB.card((1.7475, .172, ZF+.0004), 1.02, (.0009, .0006), flat[7], seed=77); ZC = ZF+.0012
for (x, y), a, z in (((1.60, .02), .3, .0004), ((1.655, .045), 1.35, .0012), ((1.86, .10), 2.2, .0004), ((1.93, .335), .5, .0040), ((2.10, .36), 1.9, .0045)): TB.card((x, y, ZF+z), a, (.0016, .0010), flat[R.randrange(len(flat))], seed=int(x*1000))
for x, y, tl, c in ((1.842, .235, (0, 0, .4), (.36, .028, .022)), (1.858, .252, (.10, .05, 1.), (.02, .05, .20)), (1.575, .235, (0, 0, .2), (.55, .52, .44)), (1.578, .238, (0, 0, .9), (.36, .028, .022)), (2.07, .60, (0, 0, .3), (.02, .13, .06)), (1.80, .455, (0, 0, .3), (.02, .05, .20))):
    TB.chip((x, y, ZF+.0004+(.0034 if abs(x-1.578) < .001 or abs(x-1.858) < .001 else 0)), tl, c, seed=int(x*999))
TB.crumbs((1.72, .20), .16, 140); TB.crumbs((1.95, .42), .25, 160, 9);
WET = [(HIS.x-.014, HIS.y-.020, .0411), (HIS.x+.030, HIS.y-.012, .0372), (HIS.x+.058, HIS.y+.004, .0263), (HIS.x-.030, HIS.y+.012, .0294)]
TB.felt_top('C', WET); TB.felt_fur((1.74, .21), .17, 120000, WET, clear=[(*q, .0165) for q in XY])

def tex(nt, sc, det=4, coord='Object', stretch=None):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det
    if stretch: mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(tc.outputs[coord], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs['Vector'])
    else: nt.links.new(tc.outputs[coord], n.inputs['Vector'])
    return n.outputs[0]
def ramp(nt, x, a, b, c, d):
    m = nt.nodes.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, m.inputs[0])
    for i, v in enumerate((a, b, c, d)): m.inputs[i+1].default_value = v
    return m.outputs[0]
LIQ = TB.m_liquor()
def clearshadow(m, a=.86):
    nt = m.node_tree; pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); ou = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); lp = nt.nodes.new('ShaderNodeLightPath'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); tr.inputs[0].default_value = (a, a, a*.97, 1)
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(pr.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs['Surface']); return m
SPILT = K.mat('spilt_liquor', (.985, .965, .90), .02, transmission=1.); SPILT.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.22; clearshadow(SPILT, .8)

SEG = 72; R0, R1, HG, GFOOT, WALL = .0165, .0212, .064, .013, .0021
ro = lambda z: R0+(R1-R0)*max(0, min(1, (z-.0017)/(HG-.0045)))**1.15
def inner(z): return (R0-WALL-.0006)+(R1-R0+.0006)*max(0, (z-GFOOT)/(HG-GFOOT))**1.1
cups = {}
def cup(key, x, y, top, yaw):
    root = D.objects.new('CUP_'+key, None); link(root); root.location = (x, y, ZF); root.rotation_euler.z = yaw; g = TB.glass((0, 0, 0), seed=len(cups)+1); g.name = 'CUP_glass_'+key; g.parent = root

    RING = 22; Rt = inner(top)+.00008; V = []; F = []; prev = None
    for j in range(RING, 0, -1):
        u = j/RING; st = len(V)
        for k in range(SEG): t = 2*math.pi*k/SEG; V.append((Rt*u*math.cos(t), Rt*u*math.sin(t), top-.0010*(1-math.exp(-(1-u)*10))))
        if prev is not None: F += [(prev+k, prev+(k+1) % SEG, st+(k+1) % SEG, st+k) for k in range(SEG)]
        prev = st
    V.append((0, 0, top-.0010)); e = len(V)-1; F += [(prev+k, prev+(k+1) % SEG, e) for k in range(SEG)]
    gm = g.data; m2 = gm.materials[0].copy(); m2.name = 'cup_inside_glass_'+key; gm.materials.append(m2); nt = m2.node_tree; pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; mr = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(tc.outputs['Object'], sx.inputs[0]); nt.links.new(sx.outputs[2], gt.inputs[0]); gt.inputs[1].default_value = top; nt.links.new(gt.outputs[0], mr.inputs[0]); mr.inputs[3].default_value = 1.51/1.36; mr.inputs[4].default_value = 1.51; nt.links.new(mr.outputs[0], pr.inputs['IOR'])
    for p in gm.polygons:
        c = p.center; rr = math.hypot(c.x, c.y)
        if c.z > .0125 and c.z < .0625 and rr < (ro(c.z)+inner(c.z))/2: p.material_index = 1
    me = D.meshes.new('liquor_'+key); me.from_pydata(V, [], F); me.materials.append(LIQ); me.polygons.foreach_set('use_smooth', [True]*len(F)); o = D.objects.new('liquor_'+key, me); link(o); o.parent = root; RP.add(o, Rt); cups[key] = (root, o, top, Rt)
cup('his', HIS.x, HIS.y, .0610, .3); cup('a', *FAR['a'], .0515, 1.1); cup('b', *FAR['b'], .0475, 2.0); cup('c', *FAR['c'], .0535, 4.2)
def excite(key, amp, fs): RP.excite(cups[key][1], amp, fs, len(key)+ord(key[0]))
calm = lambda t: 1.5*knock(t)*(1 if t < 2.6 else max(0, 1-(t-2.6)/.7))+(.10*math.exp(-6*(t-NO)) if t > NO else 0)
QUIET = [0]
for k in 'abc': excite(k, lambda t: .03, [0])
shiver = lambda t: .72*nerves(t)+1.6*knock(t)+(.20*math.exp(-7*(t-DROP)) if t > DROP else 0)
excite('his', shiver, LIVE)
hop = lambda t, s, h: h*abs(math.sin((t-STAND)*26+s))*math.exp(-8*(t-STAND)) if t > STAND else 0
base0 = Vector((HIS.x, HIS.y, ZF));
def cup_at(t): a = nerves(t); return base0+Vector((n1(t*31, 1)*.0004*a, n1(t*29, 5)*.0004*a, abs(n1(t*37, 9))*.0005*a+hop(t, 0, .004)))
K.bake(cups['his'][0], 'location', cup_at, 0, END); K.bake(cups['his'][0], 'rotation_euler', lambda t: (.012*nerves(t)*n1(t*33, 2), .012*nerves(t)*n1(t*27, 6), .3+.09), 0, END)
for i, k in enumerate('abc'): p = cups[k][0].location.copy(); pass

BM = TB.bean((0, 0, 0)); bs = Vector((1, 1, 1)); bc = Vector((0, 0, -.0006)); BM.name = 'bean_model'; off(BM); BM = BM.data
for key, (root, liq, top, Rt) in cups.items():
    for j in range(3):
        o = D.objects.new(f'bean_{key}_{j}', BM); link(o); o.parent = root; o.scale = bs; o.rotation_mode = 'QUATERNION'; a = j*2.09+ord(key[0]); rr = .0064+.0010*(j == 1); am = (lambda t: nerves(t)+knock(t)) if key == 'his' else (lambda t: .6*calm(t))
        for f in (LIVE if key == 'his' else QUIET):
            t = (f-1)/30; k = am(t); w = .85 if key == 'his' else 0
            e = Matrix.Rotation(a*2+w+.25*k*n1(t*4, j), 3, 'Z') @ Matrix.Rotation(.12*j+.30*k*n1(t*19, j*3+1), 3, 'X') @ Matrix.Rotation(.30*k*n1(t*17, j*5+2), 3, 'Y')
            o.rotation_quaternion = e.to_quaternion(); o.location = Vector((rr*math.cos(a+w+.08*k*n1(t*3, j)), rr*math.sin(a+w+.08*k*n1(t*3, j+7)), top-.0008+.0004*k*n1(t*23, j+4)))-e @ Vector((bc.x*bs.x, bc.y*bs.y, bc.z*bs.z))
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

H = cups['his'][0]
def put(name, me, loc, sc): o = link(D.objects.new(name, me)); o.location = loc; o.scale = sc; return o
def rivulet(j, da, wd, p, seed):
    a0 = math.atan2(-.500, .185)+da; NU, NV = 44, 14; RIM = .0640; ZL = .0012; zf = RIM-(RIM-ZL)*p; L = max(.0015, RIM-zf); V = []; hd = min(.0065, L*.8); F = [(i*(NV+1)+k, (i+1)*(NV+1)+k, (i+1)*(NV+1)+k+1, i*(NV+1)+k+1) for i in range(NU) for k in range(NV)]
    for i in range(NU+1):
        u = i/NU; z = RIM+.0003-(L+.0003)*u; dn = z-zf; bulge = math.exp(-((dn-hd*.42)/(hd*.42))**2); wob = n3(z*170, seed, 0); mid = a0+(.0024*n3(z*75, seed+4, 0)+.0008*wob)/ro(z)
        w = wd*(.62+.30*wob+.75*bulge+.9*math.exp(-(RIM-z)/.0035)); w *= max(.03, min(1, dn/(hd*.30)+.02))**.5; th = .00030+.00012*n3(z*260, seed+9, 0)+(.00125*bulge*min(1, L/.012))
        for k in range(NV+1): c = -1+2*k/NV; a = mid+c*w/ro(z); r = ro(max(z, 0))-.00006+th*(1-c*c)**.62; r -= .0014*max(0, (z-(RIM-.0010))/.0013)**2; V.append((r*math.cos(a), r*math.sin(a), z))
    o = mesh(f'spill_run_{j}', V, F, SPILT); o.parent = H; o.rotation_euler.z = -.39
for j, q_ in enumerate(((.42, .0036, 1.), (-.55, .0030, .62), (1.30, .0028, 1.), (-1.35, .0030, .8), (.05, .0026, .33))): rivulet(j, *q_, j*7.3)
K.sound(5.15, '甩过去：屋里的嗡嗡声一下子涌上来', None, .4); K.sound(5.25, '小玻璃杯在绒布上急急地打颤，酒碰着杯壁', H, .8, '到 6.2 秒'); K.sound(5.6, '桌底皮鞋跟快速点地', H, .5, '到 6.2 秒'); K.sound(5.7, '金表表带轻响', H, .25); K.sound(6.2, '甩回来：声音一下子收掉', None, .3); K.sound(11.3, '那只杯子还在颤，虚在后面', H, .3, '到镜头结束')

PACK = Vector((1.815, .000, ZF+.0008)); CEND = Vector((1.935, -.715, .905)); d = CEND-PACK; base = math.atan2(d.x, -d.y); PSC = 1.20
src = link(D.objects.new('pack_src', PKME)); off(src); dent = lambda p: Vector((n3(p.x*42, p.y*42, 3), n3(p.x*42, p.y*42, p.z*42+9), n3(p.x*38+5, p.y*38, 7)))*.0022+Vector((0, 0, 1))*(-.0010*max(0, 1-abs(n3(p.x*30, p.y*30, 21))*14))+Vector((.0035*max(0, p.y/.042)**2*n3(1, 5, 3), 0, 0))
b = bmesh.new(); b.from_mesh(src.data); uvl = b.loops.layers.uv[0]
for fc in b.faces:
    u = sum((l[uvl].uv for l in fc.loops), Vector((0, 0)))/len(fc.loops)
    if u.x > .49 and u.y < .38:
        for v in fc.verts: v.co.z += (.012-v.co.z)*.10; v.co.x *= .97
bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > .012], cuts=5, use_grid_fill=True); bmesh.ops.triangulate(b, faces=[q for q in b.faces if len(q.verts) > 4]); bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > .006], cuts=2, use_grid_fill=True)
for v in b.verts: v.co += dent(v.co)
me = D.meshes.new('pack_worn'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(38)); pm_ = src.data.materials[0].copy(); pm_.name = 'pack_card'; me.materials.clear(); me.materials.append(pm_)
swap(pm_, '_diff', 'pack_diff'); swap(pm_, '_nor', 'pack_nor', True); swap(pm_, 'rough', 'pack_rough', True); pb_ = pm_.node_tree.nodes['Principled BSDF']; [pm_.node_tree.links.remove(l) for l in list(pb_.inputs['Metallic'].links)]; pb_.inputs['Metallic'].default_value = 0
for o in D.objects:
    if o.name.startswith('烟盒'): off(o)
pk = link(D.objects.new('pack', None)); body = link(D.objects.new('pack_body', me)); body.parent = pk; body.scale = (PSC,)*3

pk.matrix_world = Matrix.Translation(PACK)@Matrix.Rotation(base+math.radians(27), 4, 'Z')@Matrix.Rotation(math.radians(-3), 4, 'X')@Matrix(((1, 0, 0, 0), (0, 0, 1, -.012*PSC), (0, -1, 0, .042*PSC), (0, 0, 0, 1)))
def cig(par, loc, rot, ln=.083, lit=False, burnt=0.):
    r = .0039; n = 24; m = 22; v = []; f = []; uvs = []
    for j in range(m+1):
        for i in range(n): a = 2*math.pi*i/n; q = r*(1+.05*n3(j*.5, math.cos(a)*1.5, math.sin(a)*1.5+loc[0]*99)); v.append((q*math.cos(a), q*math.sin(a)+.0005*math.sin(j*.28), ln*j/m))
    f = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m) for i in range(n)]+[tuple(range(n))[::-1], tuple(m*n+i for i in range(n))]; me = D.meshes.new('cig'); me.from_pydata(v, [], f); me.materials.append(pm_); me.materials.append(FIB); me.materials.append(TOB); u = me.uv_layers.new(name=src.data.uv_layers[0].name)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4; p.material_index = 0 if len(p.vertices) == 4 else (1 if p.vertices[0] < n+1 and max(p.vertices) < n else 2)
        for k, l in enumerate(p.loop_indices):
            if len(p.vertices) == 4: j, i = divmod(p.index, n); jj = j+(k > 1); ii = i+(k in (1, 2)); xx = ln*jj/m; u.data[l].uv = (.425-.14*xx/.021 if xx <= .021 else .275-.25*(xx-.021)/.062, .81+.17*ii/n)
    o = link(D.objects.new('cig', me)); o.parent = par; o.location = loc; o.rotation_euler = rot; return o
FIB = K.mat('cig_fibre', (.86, .82, .72), .95, bump=.8, bump_scale=1800); TOB = K.mat('cig_tob', (.17, .08, .03), .95, bump=1., bump_scale=1300)
for x, z, out_, lean in ((-.0045, .0150, .020, .05), (.0062, .0146, .011, -.04)): cig(pk, (x*PSC*1.0, -.0225*PSC-out_, z*PSC*.92), (math.radians(-90)+.02, 0, lean))

film = D.materials.new('cellophane_glass'); film.use_nodes = True; nt = film.node_tree; nt.nodes.clear(); N, L, ma = nodes(nt); co = N('ShaderNodeTexCoord').outputs['Object']; n_a = N('ShaderNodeTexNoise'); n_a.inputs['Scale'].default_value = 60; n_a.inputs['Detail'].default_value = 3; n_a.inputs['Distortion'].default_value = 1.2; L(co, n_a.inputs['Vector']); vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 75; L(co, vo.inputs['Vector'])
bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .0012; L(ma('ADD', n_a.outputs[0], ma('MULTIPLY', ma('MINIMUM', vo.outputs[0], .12), 3.)), bp.inputs['Height']); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .06; L(bp.outputs[0], gl.inputs['Normal']); fn = N('ShaderNodeFresnel'); fn.inputs[0].default_value = 1.5; L(bp.outputs[0], fn.inputs['Normal']); tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.97, .97, .96, 1); mx = N('ShaderNodeMixShader'); L(ma('MULTIPLY', fn.outputs[0], 1.5), mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); ou = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], ou.inputs[0])
bb = [Vector(c) for c in src.bound_box]; X_ = .0232; Z0, Z1 = -.0004, .0246; per = [];
for (x0, z0), (x1, z1), n in (((-X_, Z0), (X_, Z0), 26), ((X_, Z0), (X_, Z1), 12), ((X_, Z1), (-X_, Z1), 26), ((-X_, Z1), (-X_, Z0), 12)): per += [(x0+(x1-x0)*i/n, z0+(z1-z0)*i/n) for i in range(n)]
v = []; f = []; NV = 30; n = len(per)
for i, (x, z) in enumerate(per):
    tear = -.004+.006*n3(i*.23, 3, 1)+.0025*n3(i*.9, 7, 1)
    for j in range(NV): p = Vector((x, .0424+(tear-.0424)*j/(NV-1), z)); p += dent(p); q = Vector((x/X_, 0, (z-.012)/.0125)); lift_ = .0004+.0009*max(0, n3(i*.31, j*.35, 5))+.0045*max(0, j/(NV-1)-.86)*max(0, n3(i*.19, 2, 6)+.3)*7; v.append(tuple(p+q*lift_))
f = [(i*NV+j, ((i+1) % n)*NV+j, ((i+1) % n)*NV+j+1, i*NV+j+1) for i in range(n) for j in range(NV-1)]; ce = mesh('cellophane', v, f, film); ce.parent = pk; ce.scale = (PSC,)*3; ce.visible_shadow = False

for (x, y, a, ln) in ((-.052, -.062, .5, .034), (.060, -.050, 2.3, .029), (.078, .030, 4.1, .031)): q = PACK+Vector((x, y, .0042)); o = cig(None, tuple(q), (math.pi/2, 0, a), ln)
TB.crumbs((PACK.x+.02, PACK.y+.01), .15, 190, 21); TB.felt_fur((PACK.x+.02, PACK.y+.02), .13, 60000, seed=8, clear=[(PACK.x, PACK.y, .03)])
rc = cloth('receipt', HP[0], linen('receipt_paper', (.70, .68, .62), (.6, .6, .55), .12, .15, False), PACK+Vector((.115, .045, .0005)), (0, 0, 2.), .33, False)
rgt = Vector((math.cos(base), math.sin(base), 0)); P = lambda r, z: PACK+rgt*r+Vector((0, 0, z))
K.T.note('卫星定位器\n15万美元的灵车通常都装', at=P(.062, .092), to=P(.026, .070), start=K.fr(12.0), end=K.fr(14.4))

bpy.context.view_layer.update(); loc = P(-.0342, .066)+Vector((0, .002, 0)); red = K.mat('red_dot_glass', (.02, .0, .0), .3, emit=1., emit_color=(1, .03, .01)); rd = link(D.objects.new('red_dot', ico('red_dot', .0007, red))); rd.location = loc
rl = K.light('POINT', loc+Vector((-.004, -.004, .001)), 0, (1, .04, .01), .002, name='red_glow'); es = red.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for i in range(0, NF): t = (i-1)/30; k = K.smooth((t-13.92)/.07)*(1-.75*K.smooth((t-14.22)/.18)); es.default_value = 5*k; es.keyframe_insert('default_value', frame=i); rl.data.energy = .0009*k; rl.data.keyframe_insert('energy', frame=i)
K.sound(13.92, '极轻的一声电子“嘀”，像烟头嘶地一亮', rd, .3); K.sound(10.9, '镜头甩开，衣料擦过', None, .2); K.sound(11.3, '折椅背上的铁管轻轻一响', D.objects['椅子_C_6'], .15); K.sound(12.4, '塑封膜自己松开，窸的一声', pk, .2)

K.mood(T, level=.012, paul=.2, centre=.08, wobble=lambda t: 1. if 5.25 <= t < 6.36 or t >= 11.13 else .1)
tube = lambda t: 1+.03*n3(t*14, 2, 2)-(.55 if n3(t*2.1, 4.4, 3) > .33 and n3(t*23, 1, 7) > 0 else 0)
kf = K.light('SPOT', (3.36, -4.22, .92), 26, (.74, .86, 1), .035, tuple(F(.03, 0)), 'door_tube', 30); K.bake(kf.data, 'energy', lambda t: 46*tube(t), 0, END)
sh = K.light('AREA', (3.40, -3.86, .30), .55, (.70, .84, 1), .16, tuple(FOOT), 'floor_sheen'); wr = K.light('SPOT', (2.0, -4.1, .75), 1.6, (1, .62, .32), .05, tuple(F(.02, .03)), 'warm_side', 26); wr.data.energy = 10
K.light('AREA', (2.80, 1.20, 1.18), 5.5, (1, .80, .55), .26, (1.85, .35, .74), 'back_lamp').data.shape = 'RECTANGLE'; D.lights['back_lamp'].size_y = .62; K.light('SPOT', (2.35, .85, 1.95), 34, (1, .82, .60), .018, (1.85, .35, .72), 'pendant', 52); K.light('AREA', (1.15, .75, 1.5), .5, (.62, .78, 1), .5, (1.7, .2, .74), 'cool_side')
K.light('SPOT', (2.62, -.22, 1.12), 3.2, (1, .80, .56), .05, tuple(PACK+Vector((0, 0, .05))), 'pack_side', 15); K.light('AREA', (1.47, .66, ZF+.11), .9, (1, .62, .24), .10, (HIS.x, HIS.y, ZF+.035), 'cup_glow')
K.light('AREA', (3.05, 1.45, 1.00), 1.7, (1, .72, .44), 1.5, (1.85, .30, .78), 'back_glow').data.shape = 'RECTANGLE'; D.lights['back_glow'].size_y = .62
for n_ in ('back_lamp', 'back_glow', 'pendant', 'cool_side', 'pack_side', 'cup_glow'):
    l = D.lights[n_]; e_ = l.energy
    for t, on in ((0, 0), (5.25, 1), (6.36, 0), (11.13, 1)): l.energy = e_*on; l.keyframe_insert('energy', frame=math.ceil(K.fr(t)-1e-6))
    for c in K.curves(l):
        for k in c.keyframe_points: k.interpolation = 'CONSTANT'
wsrc = Vector((1.36, .42, 1.18))
for i, (of, ang, e_) in enumerate((((0, 0, 0), 5.5, 190), ((.05, .03, 0), 2.6, 160), ((-.05, .05, .02), 1.4, 140))):
    l = K.light('SPOT', tuple(wsrc), e_, (1, .50, .07), .002, None, 'glint', ang); l.data.spot_blend = .22; l.scale = (1, .55, 1)
    for f_ in range(140, 200): t = (f_-1)/30; q = Vector((1.66, .19, .77)).lerp(Vector((1.72, .34, .72)), .5+.5*math.sin(t*5.2))+Vector(of)+Vector((n1(t*7, 3), n1(t*7, 1), 0))*.04-wsrc; l.rotation_euler = q.to_track_quat('-Z', 'Y').to_euler(); l.keyframe_insert('rotation_euler', frame=f_)

for i, (x, y, z, r, c, e_) in enumerate(((3.50, -2.10, .34, .003, (1, .45, .12), 90), (3.46, -1.35, .52, .004, (1, .6, .25), 60), (3.44, -.55, .30, .003, (1, .35, .08), 70), (3.40, .9, .78, .004, (1, .6, .3), 60), (2.9, 2.2, .62, .004, (1, .5, .2), 60), (3.46, 3.27, 1.45, .005, (1, .55, .2), 80), (2.62, 4.0, .80, .004, (1, .6, .3), 60), (1.2, 5.3, 1.2, .005, (1, .7, .45), 50), (.45, 3.3, .76, .003, (1, .3, .06), 90), (.05, 3.65, .80, .004, (1, .62, .3), 60), (-.9, 4.9, 1.05, .006, (.6, .8, 1), 30), (-1.75, 2.5, 1.14, .005, (1, .66, .35), 60), (-1.85, 3.2, 1.22, .005, (1, .7, .4), 60), (1.05, 4.3, 1.25, .004, (.5, 1, .6), 30))):
    o = link(D.objects.new('far_light_%d' % i, ico('far_light_%d' % i, r, K.mat('far_glass_%d' % i, (0, 0, 0), .5, emit=e_, emit_color=c)))); o.location = (x, y, z); o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_volume_scatter = False; m = o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f_ in range(130, NF, 4): m.default_value = e_*(1+.35*n3(f_*.11, i*3.3, 1)); m.keyframe_insert('default_value', frame=f_)

KA = [(0, F(.035, .125, .74), F(.052, .042), 85, -1.), (2.2, F(.046, .095, .60), F(.052, .032), 85, -.5), (4.7, F(.052, .072, .470), F(.048, .022), 85, 0), (5.2, F(.052, .071, .462), F(.048, .022), 85, 0), (6.45, F(.050, .069, .448), F(.046, .021), 85, 0), (8.3, F(.036, .064, .420), F(.041, .018), 85, .4), (10.9, F(.006, .066, .370), F(.033, .016), 85, 1.), (11.4, F(-.004, .068, .365), F(.033, .016), 85, 1.)]
Cc = Vector((HIS.x, HIS.y, ZF+.030)); KB = [(5.0, Cc+Vector((.185, -.500, .125)), Cc, 90, 0), (6.4, Cc+Vector((.160, -.440, .112)), Cc, 92, 0)]
lk = P(-.010, .049); KC = [(11.0, Vector((2.02, -1.02, .735)), P(0, .030), 95, 1.), (11.55, Vector((2.00, -.97, .860)), P(-.006, .050), 95, .4), (12.2, Vector((1.985, -.90, .905)), lk, 92, 0), (END+.1, CEND, lk, 88, 0)]
def pose(Q, t): p, l, z = (K.spline([(k[0], fn(k)) for k in Q], t) for fn in (lambda k: Vector(k[1]), lambda k: Vector(k[2]), lambda k: Vector((k[3], k[4], 0)))); return p, l, z.x, z.y
W1, W2, W3 = 5.25, 6.36, 11.13; keys = []; foc = []; fst = []
for f_ in range(0, NF):
    t = (f_-1)/30; yaw = 0
    if t < W1 or W2 <= t < W3:
        p, l, z, r_ = pose(KA, t); fo = (F(.03, .02, .012)-p).length if t > 2 else K.lerp((HANKY+Vector((0, 0, .03))-p).length, (F(.03, .02, .012)-p).length, K.smooth(t/2)); N_f = 11
        if t < W1: yaw = 100*max(0, (t-W1+.26)/.26)**3
        elif t < W3-.3: yaw = 100*max(0, 1-(t-W2)/.34)**3
        else: yaw = -80*((t-W3+.3)/.3)**3
    elif t < W2: p, l, z, r_ = pose(KB, t); fo = (Cc+Vector((.0, -.012, .012))-p).length; N_f = 7; yaw = -100*max(0, 1-(t-W1)/.34)**3-100*max(0, (t-W2+.26)/.26)**3
    else: p, l, z, r_ = pose(KC, t); fo = (P(0, .05)+Vector((0, -.012, 0))-p).length; N_f = 7; yaw = 60*max(0, 1-(t-W3)/.3)**3
    q = Matrix.Rotation(math.radians(yaw), 3, 'Z')@(l-p); keys.append((t, tuple(p), tuple(p+q), z, r_+.05*yaw*math.exp(-abs(yaw)/60))); foc.append((t, fo)); fst.append(N_f)
cam = K.camera(T, keys, fstop=8, hand=.16, seed=6, focus=foc); dof = cam.data.dof; dof.aperture_ratio = 1.33; dof.aperture_blades = 0
for f_, v_ in enumerate(fst): dof.aperture_fstop = v_; dof.keyframe_insert('aperture_fstop', frame=f_)
for o in [o for o in D.objects if o.name in ('墙_东', '踢脚_东') or o.name.startswith('细节_街')]: off(o)
bk = K.mat('night_snow', (.002, .002, .003), 1.); bk.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0; mesh('night_card', [(3.62, -7, -.5), (3.62, 7, -.5), (3.62, 7, 3), (3.62, -7, 3)], [(0, 1, 2, 3)], bk)
look.wear(.6, skip=('linen', 'receipt', 'cig_', 'ash', 'salt', 'laces', 'wet', '杯', '酒', '绒毛', 'liquor', 'night')); bpy.context.view_layer.update()
look.lowkey(key=['door_tube', 'floor_sheen', 'warm_side', 'back_lamp', 'back_glow', 'pendant', 'cool_side', 'pack_side', 'cup_glow', 'glint', 'red_glow'], fill=.08)
K.finish()
