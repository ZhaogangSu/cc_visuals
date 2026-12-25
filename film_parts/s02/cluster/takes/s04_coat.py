"""render script"""
import bpy, os, math, random
import numpy as np
import s04_common as K
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); D = bpy.data
C = Vector((.35, .15, 0)); FRONT = 14; HEM = ((76, 50), (80, 50), (24, 47))
def pol(phi, R, z=0, c=C):
    """render script"""
    a = math.radians(phi); return Vector((c.x-math.sin(a)*R, c.y+math.cos(a)*R, z))
def seat(name, loc, front):
    """render script"""
    o = D.objects[name]; o.rotation_mode = 'XYZ'; a = math.radians(front); o.location = loc; o.rotation_euler = (0, 0, math.atan2(-math.sin(a), -math.cos(a))); return o
def build():
    global COL, hero
    COL = bpy.context.scene.collection
    hero = seat('椅子_C_7', C, FRONT); left = seat('椅子_D_9', pol(148, .74), 26); right = seat('椅子_C_6', pol(-118, .72), -6)
    for o in hero.children_recursive:
        if o.type == 'CURVE': o.data.bevel_resolution = max(o.data.bevel_resolution, 8); o.data.resolution_u = max(o.data.resolution_u, 16)
        elif '脚套' in o.name: m = o.modifiers.new('圆', 'BEVEL'); m.width = .0014; m.segments = 2; m = o.modifiers.new('滑', 'SUBSURF'); m.levels = m.render_levels = 2
    bpy.context.view_layer.update()
    Z = np.load(HERE+'/s04_coat.npz'); V = [Vector(v) for v in Z['v'].tolist()]; F = Z['f'].tolist(); idx = {(i, j): k for i, j, k in Z['idx'].tolist()}; ncol = int(Z['cols']); iout = int(Z['iout']); iin = int(Z['iin'])
    global HOLE, WOOL, HORN, DARK, THREAD
    WOOL = wool(); HOLE = K.mat('coat_twist', (.085, .082, .084), .5); LINING = K.mat('coat_lining', (.010, .003, .004), .38, coat=.1); HORN = horn(); DARK = K.mat('coat_hole', (.003, .003, .003), .9); THREAD = K.mat('coat_thread', (.10, .092, .082), .7)
    coat = mesh('大衣_Richie', V, F, [WOOL, LINING], parent=hero)
    nb = int(Z['nb']); uvs = [(0, 0)]*len(V)
    for (i, j), k in idx.items(): uvs[k] = (i*.0205, -j*.0185)
    for k in range(nb, len(V)): q = (k-nb) % ((len(V)-nb)//2); uvs[k] = ((q % 26 if q % 26 < 14 else 26-q % 26)*.02+.4*(k >= nb+(len(V)-nb)//2), -(q//26)*.018)
    lay_uv(coat, uvs)
    s = coat.modifiers.new('厚', 'SOLIDIFY'); s.thickness = .0050; s.offset = 0; s.material_offset = 1; s.material_offset_rim = 0
    s = coat.modifiers.new('滑', 'SUBSURF'); s.levels = 1; s.render_levels = 2

    coat.data.update(); ctr = sum((V[idx[k]] for k in idx if k[1] < 30), Vector())/max(1, len([k for k in idx if k[1] < 30]))
    flip = sum(1 if coat.data.vertices[k].normal.dot(V[k]-ctr) > 0 else -1 for (i, j), k in idx.items() if 8 < j < 24) < 0
    if flip: coat.data.flip_normals()
    nor = [v.normal.copy() for v in coat.data.vertices]

    cv = [Vector(v) for v in Z['cv'].tolist()]; n = int(Z['cr']); nk_ = len(cv)//n; cf = [[i*n+q, i*n+q+1, (i+1)*n+q+1, (i+1)*n+q] for i in range(nk_-1) for q in range(n-1)]
    col = mesh('大衣_领子', cv, cf, [WOOL], parent=hero); mc = cv[(nk_//2)*n+n-1]-ctr
    if col.data.vertices[(nk_//2)*n+n-3].normal.dot(Vector((mc.x, mc.y, .3))) < 0: col.data.flip_normals()
    lay_uv(col, [((k//n)*.012, .5-(k % n)*.0125) for k in range(len(cv))]); s = col.modifiers.new('厚', 'SOLIDIFY'); s.thickness = .0062; s.offset = 0; s = col.modifiers.new('滑', 'SUBSURF'); s.levels = 1; s.render_levels = 2; cn = [v.normal.copy() for v in col.data.vertices]

    if True:
        from mathutils.bvhtree import BVHTree
        v_, t_, mi_, vn_ = surface(coat); bvh = BVHTree.FromPolygons(v_.tolist(), t_[mi_ == 0].tolist())
    for q, (a, b) in enumerate(Z['buttons'].tolist()):
        if q == 0: continue
        h = bvh.ray_cast(V[a]+nor[a]*.03, -nor[a], .06); e_ = D.objects.new('扯坑', None); e_.empty_display_size = .005; COL.objects.link(e_); e_.parent = hero; e_.location = h[0] or V[a]; e_.scale = (.021, .021, .021); tx_ = D.textures.new('坑%d' % q, 'BLEND'); tx_.progression = 'SPHERICAL'; d_ = coat.modifiers.new('坑%d' % q, 'DISPLACE'); d_.texture = tx_; d_.texture_coords = 'OBJECT'; d_.texture_coords_object = e_; d_.mid_level = 0; d_.strength = -.0042
    bpy.context.view_layer.update(); v_, t_, mi_, vn_ = surface(coat); bvh = BVHTree.FromPolygons(v_.tolist(), t_[mi_ == 0].tolist())
    def on(p, n):
        """render script"""
        h = bvh.ray_cast(p+n*.03, -n, .06); return (h[0], (h[1] if h[1].dot(n) > 0 else -h[1])) if h[0] is not None else (p, n)
    tl_ = ((.10, -.05), (-.13, .12), (.07, .10), (-.06, -.14))
    for q, (a, b) in enumerate(Z['buttons'].tolist()):
        i_, j_ = next(k for k, v0 in idx.items() if v0 == a); al = V[idx[min(ncol-1, i_+1), j_]]-V[idx[i_-1, j_]]; p_, n_ = on(V[a], nor[a])
        if q == 0: hole(p_, n_, al, gape=.0030); continue
        hole(p_-al.normalized()*.006, n_, al); button(p_, n_, tl_[q])
    rows = max(j for i, j in idx if i == iin); jb = 2; p_, n_ = on(V[idx[iin, jb]], nor[idx[iin, jb]]); button(p_, n_, (.22, .16), '多出来的扣子')

    def stitch(P_, on_, r=.00038):
        q = [on_(x) for x in P_]; mid = (q[0][0]+q[1][0])/2+(q[0][1]+q[1][1])*.00055; line([q[0][0]-q[0][1]*.0006, q[0][0]+q[0][1]*.0004, mid, q[1][0]+q[1][1]*.0004, q[1][0]-q[1][1]*.0006], r, HOLE, '明线', hero, False)
    for j in range(0, 49):
        for u in (0, .25, .5, .75): nn_ = nor[idx[ncol-2, j]]; stitch([V[idx[ncol-1, j]].lerp(V[idx[ncol-1, j+1]], x).lerp(V[idx[ncol-2, j]].lerp(V[idx[ncol-2, j+1]], x), .29) for x in (u, u+.155)], lambda x: on(x, nn_))
    vc_, tc_, _, _ = surface(col); bc_ = BVHTree.FromPolygons(vc_.tolist(), tc_.tolist())
    def onc(x, nn_):
        h = bc_.ray_cast(x+nn_*.02, -nn_, .04); return (h[0], h[1] if h[1].dot(nn_) > 0 else -h[1]) if h[0] is not None else (x, nn_)
    for i in range(nk_-1):
        for u in (0, .34, .67): nn_ = cn[i*n+n-2]; stitch([cv[i*n+n-1].lerp(cv[(i+1)*n+n-1], x).lerp(cv[i*n+n-2].lerp(cv[(i+1)*n+n-2], x), .42) for x in (u, u+.2)], lambda x: onc(x, nn_))

    pc = list(range(66, 76)); pv = []; pf = []
    def S_(i, j): return V[idx[i, j]], nor[idx[i, j]]
    for q, i in enumerate(pc):
        e = math.sin(math.pi*q/(len(pc)-1))
        for j, o_ in ((46, .004), (45, .007), (44, .010+.006*e), (43, .009+.013*e), (43, .006+.011*e), (44, .004)): p_, n_ = S_(i, j); pv.append(p_+n_*o_)
    for q in range(len(pc)-1):
        for r in range(5): pf.append([q*6+r, q*6+r+1, q*6+r+7, q*6+r+6])
    pocket = mesh('大衣_口袋', pv, pf, [WOOL], parent=hero); lay_uv(pocket, [((k//6)*.017, .3-(k % 6)*.012) for k in range(len(pv))]); m = pocket.modifiers.new('厚', 'SOLIDIFY'); m.thickness = .003; m.offset = 0; m = pocket.modifiers.new('滑', 'SUBSURF'); m.levels = 1; m.render_levels = 2
    STEEL = K.mat('ring_steel', (.62, .60, .56), .22, 1., bump=.12, bump_scale=900); LEATHER = K.mat('ring_leather', (.16, .065, .025), .55, bump=.35, bump_scale=700)
    p_, n_ = S_(71, 43); mouth = p_.copy(); n_ = Vector((n_.x, n_.y, n_.z*.3)).normalized(); up = (Vector((0, 0, 1))-n_*n_.z).normalized(); sd = up.cross(n_)
    ring = D.objects.new('空钥匙圈', None); ring.empty_display_size = .02; COL.objects.link(ring); ring.parent = hero; ring.matrix_local = Matrix.Translation(p_+n_*.026+up*.002) @ Matrix((sd, up, n_)).transposed().to_4x4()
    for k in range(3):
        z_ = -.004-.0085*k; ov = [((.0032 if k % 2 == 0 else .0008)*math.cos(a), z_+.0056*math.sin(a), (.0008 if k % 2 == 0 else .0032)*math.cos(a)) for a in [i*math.pi/14 for i in range(28)]]; line(ov, .0008, STEEL, '链节', ring)
    sp = [((.0165-.0004*(a > 6.28))*math.sin(a), -.0445+(.0165-.0004*(a > 6.28))*math.cos(a), .0011*(a/6.283-1)) for a in [i*4.1*math.pi/90 for i in range(91)]]; line(sp, .00095, STEEL, '圈', ring, False)
    lv = [(x+.009*math.sin(3.1*y*40)*.06, y, z) for z in (-.0014, .0014) for x, y in ((-.0035, -.060), (.0035, -.060), (.0085, -.072), (.0085, -.100), (.005, -.105), (-.005, -.105), (-.0085, -.100), (-.0085, -.072))]
    tag = mesh('皮牌', lv, [list(range(7, -1, -1)), list(range(8, 16))]+[[i, (i+1) % 8, (i+1) % 8+8, i+8] for i in range(8)], [LEATHER], False, ring); m = tag.modifiers.new('棱', 'BEVEL'); m.width = .0008; m.segments = 2
    vp_, tp_, _, _ = surface(pocket); bp_ = BVHTree.FromPolygons(vp_.tolist(), tp_.tolist())
    for q in range(len(pc)-1):
        for u in (0, .25, .5, .75):
            nn_ = nor[idx[pc[q], 44]]; r_ = [pv[q*6+3].lerp(pv[q*6+9], x).lerp(pv[q*6+2].lerp(pv[q*6+8], x), .32) for x in (u, u+.155)]; g_ = [bp_.ray_cast(x+nn_*.02, -nn_, .05) for x in r_]
            if all(h[0] is not None for h in g_): line([g_[0][0]-nn_*.0005, g_[0][0]+nn_*.0005, (g_[0][0]+g_[1][0])/2+nn_*.0007, g_[1][0]+nn_*.0005, g_[1][0]-nn_*.0005], .00038, HOLE, '明线', hero, False)

    rnd = random.Random(26); W_ = K.mat('coat_bead', (1, 1, 1), .02, transmission=1.); W_.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.33; bm_ = D.meshes.new('bead'); import bmesh; b_ = bmesh.new(); bmesh.ops.create_icosphere(b_, subdivisions=2, radius=1); b_.to_mesh(bm_); b_.free(); bm_.polygons.foreach_set('use_smooth', [True]*len(bm_.polygons)); bm_.materials.append(W_)
    up_ = [k for (i, j), k in idx.items() if j <= 18 and nor[k].z > .30]; lo_ = [k for (i, j), k in idx.items() if j >= 47]
    for q in range(330):
        k = rnd.choice(up_ if q < 230 else lo_); o = D.objects.new('雪水珠', bm_); COL.objects.link(o); o.parent = hero; r_ = rnd.choice((.0006, .0008, .0011, .0015, .0021)); p_, n_ = on(V[k]+Vector((rnd.uniform(-.007, .007), rnd.uniform(-.007, .007), 0)), nor[k]); o.location = p_+n_*(.0012+r_*.5); o.scale = (r_, r_, r_*.85)

    cu_ = [k for k in range(len(cv)) if k % n >= 5 and cn[k].z > .25]
    for q in range(120): k = rnd.choice(cu_); p_, n_ = onc(cv[k]+Vector((rnd.uniform(-.006, .006), rnd.uniform(-.006, .006), 0)), cn[k]); r_ = rnd.choice((.0006, .0009, .0013, .0019)); o = D.objects.new('雪水珠', bm_); COL.objects.link(o); o.parent = hero; o.location = p_+n_*(.001+r_*.5); o.scale = (r_, r_, r_*.85)
    ICE = K.mat('coat_ice', (.86, .90, .95), .32, transmission=.35); ib = ICE.node_tree.nodes['Principled BSDF']; ib.inputs['IOR'].default_value = 1.31; ib.inputs['Subsurface Weight'].default_value = .5; ib.inputs['Subsurface Radius'].default_value = (.002, .002, .002); gr = []
    for q in range(5):
        me = D.meshes.new('雪粒'); b_ = bmesh.new(); bmesh.ops.create_icosphere(b_, subdivisions=3, radius=1)
        for v0 in b_.verts: v0.co *= 1+.42*noise.noise(v0.co*1.3+Vector((q*9, 0, 0)))+.20*noise.noise(v0.co*3.7+Vector((0, q*5, 0)))
        b_.to_mesh(me); b_.free(); me.materials.append(ICE); gr.append(me)
    for c0 in range(34):
        fc_ = c0 % 3 == 0; k = rnd.choice(cu_ if fc_ else up_); m0 = rnd.randint(1, 7)
        for q in range(m0):
            dv_ = Vector((rnd.gauss(0, .006), rnd.gauss(0, .006), 0)); p_, n_ = onc(cv[k]+dv_, cn[k]) if fc_ else on(V[k]+dv_, nor[k]); r_ = rnd.uniform(.0007, .0021)*(1.3 if q == 0 else .8); o = D.objects.new('雪粒', rnd.choice(gr)); COL.objects.link(o); o.parent = hero; o.location = p_+n_*(.0014+r_*.4); o.scale = (r_*rnd.uniform(.8, 1.3), r_, r_*rnd.uniform(.5, .9)); o.rotation_euler = (rnd.random()*6, rnd.random()*6, rnd.random()*6)

    coat.shape_key_add(name='Basis', from_mix=False); sk = coat.shape_key_add(name='颤', from_mix=False)
    for (i, j), k in idx.items():
        if 62 <= i <= 80 and j >= 41: u = (j-41)/9; g = u*u*math.exp(-((i-75)/5.5)**2); sk.data[k].co = V[k]+Vector((.010*math.sin(i*.8), -.030, .012))*g
    sk.value = 0
    HAIR = K.mat('coat_nap', (.020, .020, .023), .45); hair, follow = nap([(coat, sk), (col, None), (pocket, None)], hero, 420000, HAIR)
    return dict(hero=hero, left=left, right=right, coat=coat, collar=col, ring=ring, C=C, pol=pol, hem=[hero.matrix_world @ (V[idx[k]]+Vector((0, 0, -.006))) for k in HEM], pocket=hero.matrix_world @ mouth, chest=hero.matrix_world @ V[Z['buttons'][1][0]], odd=hero.matrix_world @ V[idx[iin, 2]], buttons=[hero.matrix_world @ V[a] for a, b in Z['buttons'].tolist()], bead=bm_, follow=follow, out_left=(pol(110, 1)-C).normalized(), out_right=(pol(-84, 1)-C).normalized())

def mesh(name, v, f, mats, smooth=True, parent=None):
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.update(); o = D.objects.new(name, me); COL.objects.link(o); o.parent = parent
    for m in mats: me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    return o
def wool():
    m = D.materials.new('coat_wool'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']; uv = N('ShaderNodeUVMap'); uv.uv_map = 'cloth'; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/.274,)*3; L(uv.outputs[0], mp.inputs[0])
    def img(n, cs):
        t = N('ShaderNodeTexImage'); t.image = D.images.load(HERE+'/s04_coat_tex/caban_%s_2k.jpg' % n, check_existing=True); t.image.colorspace_settings.name = cs; L(mp.outputs[0], t.inputs[0]); return t.outputs[0]
    def rng(x, *v):
        r = N('ShaderNodeMapRange'); L(x, r.inputs[0])
        for q, a in enumerate(v): r.inputs[q+1].default_value = a
        return r.outputs[0]
    tw = N('ShaderNodeTexWave'); tw.bands_direction = 'DIAGONAL'; tw.wave_profile = 'TRI'; tw.inputs['Scale'].default_value = 440; tw.inputs['Distortion'].default_value = 1.6; tw.inputs['Detail'].default_value = 3; tw.inputs['Detail Scale'].default_value = 3; L(uv.outputs[0], tw.inputs['Vector']); bw = N('ShaderNodeRGBToBW'); L(img('diff', 'sRGB'), bw.inputs[0]); pw = N('ShaderNodeValToRGB'); e = pw.color_ramp.elements; e[0].position = .10; e[0].color = (.0008, .0008, .0011, 1); e[1].position = .50; e[1].color = (.012, .012, .0145, 1); ta = N('ShaderNodeMath'); ta.operation = 'MULTIPLY_ADD'; L(tw.outputs['Fac'], ta.inputs[0]); ta.inputs[1].default_value = .22; tb = N('ShaderNodeMath'); tb.operation = 'SUBTRACT'; L(bw.outputs[0], tb.inputs[0]); tb.inputs[1].default_value = .11; L(tb.outputs[0], ta.inputs[2]); L(ta.outputs[0], pw.inputs[0])

    g = N('ShaderNodeTexCoord'); xy = N('ShaderNodeSeparateXYZ'); L(g.outputs['Object'], xy.inputs[0]); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 16; nz.inputs['Detail'].default_value = 6; L(g.outputs['Object'], nz.inputs['Vector'])
    ad = N('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L(nz.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = -.22; L(xy.outputs['Z'], ad.inputs[2]); w1 = rng(ad.outputs[0], .36, .27, 0, 1); w2 = rng(ad.outputs[0], .74, .80, 0, .6); nz2 = rng(nz.outputs[0], .5, .6, 0, 1); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(w2, mu.inputs[0]); L(nz2, mu.inputs[1]); wet = N('ShaderNodeMath'); wet.operation = 'MAXIMUM'; L(w1, wet.inputs[0]); L(mu.outputs[0], wet.inputs[1])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; L(wet.outputs[0], mx.inputs[0]); L(pw.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.35, .35, .38, 1); L(mx.outputs[2], b.inputs['Base Color']); L(rng(wet.outputs[0], 0, 1, .97, .85), b.inputs['Roughness']); L(rng(wet.outputs[0], 0, 1, .55, .15), b.inputs['Sheen Weight']); b.inputs['Sheen Roughness'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .22
    nm = N('ShaderNodeNormalMap'); nm.uv_map = 'cloth'; nm.inputs['Strength'].default_value = 1.1; L(img('nor_gl', 'Non-Color'), nm.inputs['Color']); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7; bp.inputs['Distance'].default_value = .0012; L(img('disp', 'Non-Color'), bp.inputs['Height']); L(nm.outputs[0], bp.inputs['Normal']); b2 = N('ShaderNodeBump'); b2.inputs['Strength'].default_value = .8; b2.inputs['Distance'].default_value = .00035; L(tw.outputs['Fac'], b2.inputs['Height']); L(bp.outputs[0], b2.inputs['Normal']); L(b2.outputs[0], b.inputs['Normal'])
    return m
def lay_uv(o, uvs):
    l = o.data.uv_layers.new(name='cloth'); vi = np.zeros(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', np.array(uvs, 'f4')[vi].ravel())
def surface(o, key=None):
    """render script"""
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.levels = m.render_levels
    if key: key.value = 1
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles(); n = len(me.vertices); v = np.zeros(n*3, 'f4'); me.vertices.foreach_get('co', v); t = np.zeros(len(me.loop_triangles)*3, 'i4'); me.loop_triangles.foreach_get('vertices', t); mi = np.zeros(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('material_index', mi); vn = np.zeros(n*3, 'f4'); me.vertices.foreach_get('normal', vn); e.to_mesh_clear()
    if key: key.value = 0
    return v.reshape(-1, 3), t.reshape(-1, 3), mi, vn.reshape(-1, 3)
def nap(parts, hero, n, m):
    """render script"""
    r = np.random.default_rng(26); P0 = [];
    A = []; B = []; Cc = []; NN = []; DD = []; T1 = []
    for o, k in parts:
        v, t, mi, vn = surface(o); d = surface(o, k)[0]-v if k else np.zeros_like(v); t = t[mi == 0] if o.name.startswith('大衣_R') else t; a = v[t[:, 0]]; b = v[t[:, 1]]; c = v[t[:, 2]]; ar = np.linalg.norm(np.cross(b-a, c-a), axis=1)/2; ce = (a+b+c)/3
        w = ar*np.where(ce[:, 1] < .17, 1, .25)*np.where(ce[:, 2] > .5, 1.7, 1); q = r.choice(len(t), int(n*w.sum()), p=w/w.sum()); u = r.random((len(q), 2)); fl = u.sum(1) > 1; u[fl] = 1-u[fl]; u0 = u[:, :1]; u1 = u[:, 1:]; mix = lambda z: z[t[q, 0]]*(1-u0-u1)+z[t[q, 1]]*u0+z[t[q, 2]]*u1
        A.append(mix(v)); NN.append(mix(vn)); DD.append(mix(d))
    P = np.concatenate(A); Nn = np.concatenate(NN); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)+1e-9; Dd = np.concatenate(DD); k = len(P)
    tg = r.normal(size=(k, 3)); tg[:, 2] -= .9; tg -= Nn*(tg*Nn).sum(1, keepdims=True); tg /= np.linalg.norm(tg, axis=1, keepdims=True)+1e-9; tg2 = np.cross(Nn, tg)*r.normal(size=(k, 1)); L_ = (.0010+.0026*r.random((k, 1))**2.2); L_[P[:, 2] < .33] *= .55; up = .25+.55*r.random((k, 1))**2; fly = r.random((k, 1)) < .035; L_ = np.where(fly, L_*1.9+.0015, L_); up = np.where(fly, .5+.5*r.random((k, 1)), up)
    pts = np.stack([P-Nn*.0002, P+Nn*L_*up*.5+tg*L_*.35, P+Nn*L_*up*.75+(tg+tg2*.35)*L_*.7, P+Nn*L_*up*.7+(tg+tg2*.8)*L_], 1).reshape(-1, 3)
    npil = 700; pq = r.choice(np.nonzero((P[:, 2] > .45) & (P[:, 1] < .2))[0], npil); hp_ = 26; rad = (.00045+.0007*r.random((npil, 1, 1))**2)
    dirs = r.normal(size=(npil, hp_, 4, 3)); dirs[:, :, 1:] = dirs[:, :, :1]+np.cumsum(dirs[:, :, 1:]*.75, axis=2); dirs /= np.linalg.norm(dirs, axis=3, keepdims=True)
    pil = (P[pq]+Nn[pq]*(rad[:, 0]*.8+.0009))[:, None, None]+dirs*rad[..., None]*(.55+.5*r.random((npil, hp_, 1, 1))); pts = np.concatenate([pts, pil.reshape(-1, 3)]); Dd = np.concatenate([Dd, np.repeat(Dd[pq], hp_, 0)]); k = len(pts)//4
    c = D.hair_curves.new('呢毛'); c.add_curves([4]*k); c.points.foreach_set('position', pts.astype('f4').ravel()); c.points.foreach_set('radius', np.tile(np.array([.000024, .000022, .000017, .000006], 'f4'), k)); at = c.attributes.new('fl', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.repeat(Dd, 4, 0).astype('f4').ravel()); c.materials.append(m); o = D.objects.new('呢毛', c); COL.objects.link(o); o.parent = hero
    g = D.node_groups.new('nap_follow', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); G = g.nodes.new; gi = G('NodeGroupInput'); go = G('NodeGroupOutput'); sp = G('GeometryNodeSetPosition'); na = G('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs[0].default_value = 'fl'; va = G('ShaderNodeValue'); va.name = 'AMOUNT'; va.outputs[0].default_value = 0; mu = G('ShaderNodeVectorMath'); mu.operation = 'SCALE'
    g.links.new(gi.outputs[0], sp.inputs['Geometry']); g.links.new(na.outputs['Attribute'], mu.inputs[0]); g.links.new(va.outputs[0], mu.inputs['Scale']); g.links.new(mu.outputs[0], sp.inputs['Offset']); g.links.new(sp.outputs[0], go.inputs[0]); mo = o.modifiers.new('follow', 'NODES'); mo.node_group = g; print('nap hairs', k); return o, g
def horn():
    m = K.mat('coat_button', (.06, .035, .02), .20, coat=.5); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new; g = N('ShaderNodeTexCoord'); w = N('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 120; w.inputs['Detail'].default_value = 6; w.inputs['Distortion'].default_value = 2.5; r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .38; e[0].color = (.006, .004, .003, 1); e[1].position = .68; e[1].color = (.060, .030, .015, 1); L(g.outputs['Object'], w.inputs['Vector']); L(w.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
    s_ = N('ShaderNodeTexNoise'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (90, 2600, 90); mp.inputs['Rotation'].default_value = (0, 0, .7); L(g.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], s_.inputs['Vector']); s_.inputs['Scale'].default_value = 1; q = N('ShaderNodeMapRange'); q.inputs[1].default_value = .5; q.inputs[2].default_value = .72; q.inputs[3].default_value = .16; q.inputs[4].default_value = .5; L(s_.outputs[0], q.inputs[0]); L(q.outputs[0], b.inputs['Roughness']); return m
def line(pts, r, m, name, par, closed=True):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; sp = c.splines.new('POLY'); sp.points.add(len(pts)-1); sp.use_cyclic_u = closed; sp.use_smooth = True
    for a, b in zip(sp.points, pts): a.co = (*b, 1)
    c.materials.append(m); o = D.objects.new(name, c); COL.objects.link(o); o.parent = par; return o
def button(p, nrm, tilt=(0, 0), name='扣子'):
    """render script"""
    pr = [(.0060, .0028), (.0074, .0029), (.0084, .0036), (.0094, .0044), (.0106, .0047), (.0117, .0043), (.0124, .0033), (.0126, .0022), (.0122, .0010), (.0110, .0002), (.0060, 0)]; m = 72; v = [(r*math.cos(2*math.pi*i/m), r*math.sin(2*math.pi*i/m), z) for r, z in pr for i in range(m)]; f = [list(range(m))]
    for q in range(len(pr)-1): f += [[(q+1)*m+i, (q+1)*m+(i+1) % m, q*m+(i+1) % m, q*m+i] for i in range(m)]
    f.append(list(range(len(pr)*m-1, (len(pr)-1)*m-1, -1)))
    o = mesh(name, v, f, [HORN], True, hero); q = nrm.to_track_quat('Z', 'Y') @ Matrix.Rotation(.35+tilt[0]*3, 3, 'Z').to_quaternion() @ Matrix.Rotation(tilt[0], 3, 'X').to_quaternion() @ Matrix.Rotation(tilt[1], 3, 'Y').to_quaternion(); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; o.scale = (.82,)*3; o.location = p+nrm*.0030
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)): d = mesh('扣孔', [(x*.0024+.0011*math.cos(k*math.pi/8), y*.0024+.0011*math.sin(k*math.pi/8), .00285) for k in range(16)], [list(range(16))], [DARK], False, o)
    rnd = random.Random(int(p.z*1e4))
    for a, b in (((1, 1), (-1, -1)), ((1, -1), (-1, 1))):
        for k in range(5): e = rnd.uniform(-.0005, .0005); e2 = rnd.uniform(-.0005, .0005); h = .0031+.00022*k; line([(a[0]*.0024+e, a[1]*.0024-e, .0022), (a[0]*.0019+e, a[1]*.0019-e, h), (e2, -e2, h+.0003), (b[0]*.0019+e2, b[1]*.0019-e2, h), (b[0]*.0024+e2, b[1]*.0024-e2, .0022)], .00019, THREAD, '扣线', o, False)
    line([(0, 0, -.0055), (0, 0, .001)], .0016, THREAD, '线柱', o, False); return o
def hole(p, nrm, along, L_=.027, gape=.0011):
    """render script"""
    x = (along-nrm*along.dot(nrm)).normalized(); o = D.objects.new('扣眼', None); o.empty_display_size = .01; COL.objects.link(o); o.parent = hero; o.matrix_local = Matrix.Translation(p+nrm*.0004) @ Matrix((x, nrm.cross(x), nrm)).transposed().to_4x4()
    n = 40; h = L_/2; ed = [(-h+L_*i/n, gape*(.45+.55*math.sin(math.pi*i/n))+(.0016 if i > n-4 else 0)) for i in range(n+1)]; v = [(a, b, 0) for a, b in ed]+[(a, -b, 0) for a, b in reversed(ed)]; mesh('缝', v, [list(range(len(v)))], [DARK], False, o); rnd = random.Random(7)
    for a, b in ed:
        for s_ in (1, -1): j_ = rnd.uniform(-.0002, .0002); line([(a, s_*b*.6, -.0004), (a+j_, s_*(b+.0004), .0007), (a+j_, s_*(b+.0017), .0006), (a+j_*2, s_*(b+.0024+j_), -.0005)], .00024, HOLE, '锁边', o, False)
    return o

def flutter(X, t0, amp=1., dur=1.1):
    """render script"""
    sk = X['coat'].data.shape_keys.key_blocks['颤']
    for f in range(int(K.fr(t0))-1, int(K.fr(t0+dur*1.6))+1):
        t = (f-1)/30-t0; sk.value = 0 if t <= 0 else amp*.75*math.exp(-3.2*t/dur)*math.sin(t*21)*min(1, t/.07); sk.keyframe_insert('value', frame=f); av = X['follow'].nodes['AMOUNT'].outputs[0]; av.default_value = sk.value; av.keyframe_insert('default_value', frame=f)
        q = t-.08; X['ring'].rotation_mode = 'QUATERNION'; r0 = X.setdefault('ring0', X['ring'].matrix_local.to_quaternion()); X['ring'].rotation_quaternion = r0 @ Matrix.Rotation(0 if q <= 0 else amp*.16*math.exp(-1.6*q/dur)*math.sin(q*13), 3, 'Z').to_quaternion(); X['ring'].keyframe_insert('rotation_quaternion', frame=f)
def drips(X, drops, end, start=0):
    """render script"""
    G = 9.81; wat = D.materials.new('hem_water'); wat.use_nodes = True; nt = wat.node_tree; nt.nodes.clear(); N = nt.nodes.new; mo = N('ShaderNodeOutputMaterial'); mx = N('ShaderNodeMixShader'); fr_ = N('ShaderNodeFresnel'); fr_.inputs[0].default_value = 1.40; tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.56, .54, .50, 1); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .025
    for a, b in ((fr_.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (gl.outputs[0], mx.inputs[2]), (mx.outputs[0], mo.inputs[0])): nt.links.new(a, b)
    land = {}; out = []
    for h, t in drops:
        p = X['hem'][h]; tl = t+math.sqrt(2*(p.z-.004)/G); land.setdefault(h, []).append(tl); o = D.objects.new('雪水滴', X['bead']); COL.objects.link(o)
        for f in range(int(K.fr(t-1.1)), int(math.ceil(K.fr(tl)))+1):
            q = (f-1)/30-t; g = K.smooth((q+1.1)/1.05); r = .0008+.0017*g; s = 1+.55*math.exp(-((q+.02)/.07)**2)+(min(.35, q*2) if q > 0 else 0)
            o.location = p+Vector((0, 0, -r*s*.7-(.5*G*q*q if q > 0 else 0))); o.scale = (r/s**.5, r/s**.5, r*s); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        K.key(o, 'hide_render', 0, True); o.hide_render = False; o.keyframe_insert('hide_render', frame=max(1, int(K.fr(t-1.1)))); o.hide_render = True; o.keyframe_insert('hide_render', frame=int(math.ceil(K.fr(tl)))); out.append((tl, o))
        rnd = random.Random(int(t*100))
        for k in range(7):
            b = D.objects.new('溅珠', X['bead']); COL.objects.link(b); a = rnd.random()*6.28; vh = rnd.uniform(.12, .38); vz = rnd.uniform(.55, 1.15); r = rnd.uniform(.0005, .0011); b.scale = (r,)*3; T_ = 2*vz/G
            for f in range(int(K.fr(tl)), int(K.fr(tl+T_))+2): q = max(0, (f-1)/30-tl); b.location = (p.x+math.cos(a)*vh*q, p.y+math.sin(a)*vh*q, max(.0025, .003+vz*q-.5*G*q*q)); b.keyframe_insert('location', frame=f)
            b.hide_render = True; b.keyframe_insert('hide_render', frame=0); b.hide_render = False; b.keyframe_insert('hide_render', frame=int(K.fr(tl))+1); b.hide_render = True; b.keyframe_insert('hide_render', frame=int(K.fr(tl+T_))+1)
    for h, p in enumerate(X['hem']):
        R0 = (.108, 0, 0)[h]
        if not R0: continue
        rs = random.Random(h+5)
        for q in range(16): a = rs.random()*6.28; d_ = R0*rs.uniform(1.45, 2.3); r_ = rs.uniform(.0015, .0065); w_ = D.objects.new('溅开的水点', X['bead']); COL.objects.link(w_); w_.location = (p.x+math.cos(a)*d_, p.y+math.sin(a)*d_, .0003); w_.scale = (r_*rs.uniform(.8, 1.3), r_, r_*.28)
        nr, na = 56, 72; vs = [(0, 0)]; hh = [1.]; f_ = []
        for i in range(1, nr+1):
            for a_ in range(na):
                a = 2*math.pi*a_/na; e = 1+.38*noise.noise((math.cos(a)*1.1, math.sin(a)*1.1, h*5.))+.20*noise.noise((math.cos(a)*2.6, math.sin(a)*2.6, h*5.+2)); r = R0*e*i/nr; vs.append((r*math.cos(a)*1.15, r*math.sin(a))); u = 1-i/nr; hh.append(1-(1-min(1, u/.055))**2)
        for a_ in range(na): f_.append([0, 1+a_, 1+(a_+1) % na])
        for i in range(nr-1):
            for a_ in range(na): b = 1+i*na; f_.append([b+a_, b+na+a_, b+na+(a_+1) % na, b+(a_+1) % na])
        base = [Vector((x, y, .0003+.0030*g)) for (x, y), g in zip(vs, hh)]; o = mesh('雪水洼', base, f_, [wat]); o.location = (p.x, p.y, 0); L = land.get(h, [])
        if not L: continue
        rad = np.array([math.hypot(x, y) for x, y in vs]); H = np.array(hh); B = np.array([tuple(v) for v in base]); N = int(end*30)+2; o.shape_key_add(name='Basis')
        for f in range(1, N+1):
            t = (f-1)/30; z = np.zeros(len(vs))
            for tl in L:
                q = t-tl
                if q <= 0 or q > 2.6: continue
                c = .23; lam = .017+.010*min(1, q); front = c*q; w = np.exp(-((rad-front*.62)/(.012+.045*q))**2)*(rad < front+.01); z += .0021*np.exp(-1.7*q)*w*np.sin(2*np.pi*(rad-c*q)/lam)/(1+rad*9)
                back = 2*R0-rad; w = np.exp(-((back-front*.62)/(.012+.05*q))**2); z += .0008*np.exp(-2.0*q)*w*np.sin(2*np.pi*(back-c*q)/lam)
            k = o.shape_key_add(name='f%d' % f, from_mix=False); A = B.copy(); A[:, 2] = np.maximum(.0003, A[:, 2]+z*H); k.data.foreach_set('co', A.astype('f4').ravel())
        sk = o.data.shape_keys; sk.use_relative = False; fr = [k.frame for k in sk.key_blocks]
        for k in sk.key_blocks: k.interpolation = 'KEY_LINEAR'
        sk.eval_time = fr[1]; sk.keyframe_insert('eval_time', frame=1); sk.eval_time = fr[-1]; sk.keyframe_insert('eval_time', frame=N)
        for c_ in K.curves(sk):
            for q in c_.keyframe_points: q.interpolation = 'LINEAR'
    return out
