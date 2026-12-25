"""render script"""
import bpy, os, json, math, random
from mathutils import Vector, Matrix, Euler, noise
HERE = os.path.dirname(os.path.abspath(__file__)); CLUSTER = os.path.dirname(HERE)
D = bpy.data; FPS = 30
WORDS = json.load(open(HERE+'/s04_words.json', encoding='utf8'))
FRAMES = {'04-01': 375, '04-02': 660, '04-03': 225, '04-04': 750, '04-05': 480, '04-06': 435, '04-07': 360}
CUES = {'04-01': [('04-01_01_narr', 1.2)],
        '04-02': [('04-07_01_paul', 1.6), ('04-09_01_paul', 13.2)],
        '04-03': [('04-11_01_paul', .9), ('04-12_01_richie', 3.3)],
        '04-04': [('04-13_01_paul', .6), ('04-15_01_paul', 10.4), ('04-16_01_narr', 18.1)],
        '04-05': [('04-18_01_anthony', .7), ('04-19_01_paul', 9.9), ('04-20_01_anthony', 11.)],
        '04-06': [('04-23_01_he', 1.3), ('04-25_01_sal', 6.)],
        '04-07': [('04-26_01_he', .8), ('04-26_02_richie', 3.3), ('04-26_03_he', 5.5), ('04-28_01_narr', 9.)]}
def fr(t): return 1+t*FPS
def cue(take, clip): return dict(CUES[take])[clip]
def word_t(take, clip, i): return cue(take, clip)+WORDS[clip]['words'][i][1]

def key(o, path, t, v, interp='BEZIER', index=-1):
    """render script"""
    if index >= 0: getattr(o, path)[index] = v
    elif path.startswith('["'): o[path[2:-2]] = v
    else: setattr(o, path, v)
    o.keyframe_insert(path, frame=fr(t), index=index)
    for c in curves(o):
        if c.data_path == path and (index < 0 or c.array_index == index):
            for k in c.keyframe_points:
                if abs(k.co.x-fr(t)) < .01: k.interpolation = interp
def curves(o):
    a = o.animation_data and o.animation_data.action
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if a else []
def bake(o, path, fn, a, b, step=1):
    """render script"""
    for f in range(int(fr(a)), int(fr(b))+1, step):
        setattr(o, path, fn((f-1)/FPS)); o.keyframe_insert(path, frame=f)
def smooth(x): x = min(1, max(0, x)); return x*x*x*(x*(6*x-15)+10)
def lerp(a, b, u): return a+(b-a)*u
def hide(name, t=None):
    """render script"""
    o = D.collections.get(name) or D.objects.get(name)
    if o: o.hide_render = o.hide_viewport = True
def show_from(o, t):
    """render script"""
    o.hide_render = True; o.keyframe_insert('hide_render', frame=0); o.hide_render = False; o.keyframe_insert('hide_render', frame=int(fr(t)))

def spline(keys, t):
    """render script"""
    if t <= keys[0][0]: return keys[0][1].copy()
    if t >= keys[-1][0]: return keys[-1][1].copy()
    i = next(j for j in range(len(keys)-1) if keys[j+1][0] >= t)
    def m(j):
        if j == 0: return (keys[1][1]-keys[0][1])/(keys[1][0]-keys[0][0])
        if j == len(keys)-1: return (keys[-1][1]-keys[-2][1])/(keys[-1][0]-keys[-2][0])
        return (keys[j+1][1]-keys[j-1][1])/(keys[j+1][0]-keys[j-1][0])
    a, b = keys[i], keys[i+1]; h = b[0]-a[0]; u = (t-a[0])/h; u2 = u*u; u3 = u2*u
    return a[1]*(2*u3-3*u2+1)+m(i)*h*(u3-2*u2+u)+b[1]*(-2*u3+3*u2)+m(i+1)*h*(u3-u2)
def camera(take, keys, fstop=2.8, hand=1., focus=None, seed=1, shake=()):
    """render script"""
    cd = D.cameras.new('CAM_'+take); cam = D.objects.new('CAM_'+take, cd); bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
    cd.sensor_width = 36; cd.clip_start = .005; cd.clip_end = 80; cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.aperture_blades = 7; cam.rotation_mode = 'QUATERNION'
    P = [(k[0], Vector(k[1])) for k in keys]; L = [(k[0], Vector(k[2])) for k in keys]; Z = [(k[0], Vector((k[3], k[4] if len(k) > 4 else 0, 0))) for k in keys]
    q0 = None
    for f in range(0, FRAMES[take]+2):
        t = (f-1)/FPS; n = lambda s, a: noise.noise(Vector((t*s, seed*7.3+a, 1.7)))+.4*noise.noise(Vector((t*s*3.1, seed*3.1+a, 9.2)))
        sh = sum(s*math.exp(-6*(t-a)) for a, s in shake if t >= a); j = lambda a: noise.noise(Vector((t*24, a, seed)))*sh
        p = spline(P, t)+Vector((n(.45, 1), n(.45, 2), n(.5, 3)))*.012*hand+Vector((j(1), j(2), j(3)))*.02
        l = spline(L, t); z = spline(Z, t); d = (l-p)
        q = d.to_track_quat('-Z', 'Y') @ Euler((math.radians(.35*hand*n(.7, 4)+j(4)), math.radians(.35*hand*n(.7, 5)+j(5)), math.radians(z.y+.3*hand*n(.5, 6)+1.5*j(6)))).to_quaternion()
        if q0 and q.dot(q0) < 0: q.negate()
        q0 = q; cam.location = p; cam.rotation_quaternion = q; cd.lens = z.x
        if focus:
            F = [(k[0], Vector(k[1]) if hasattr(k[1], '__len__') else None, k[1]) for k in focus]; G = [(a, Vector(((b-p).length if b else c, 0, 0))) for a, b, c in F]
            cd.dof.focus_distance = max(.03, spline(G, t).x) if len(G) > 1 else max(.03, G[0][1].x)
        else: cd.dof.focus_distance = max(.03, d.length)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f)
    return cam

def begin(take, smoke=.03, second_hand=True):
    """render script"""
    random.seed(take); S = bpy.context.scene; S.frame_start = 1; S.frame_end = FRAMES[take]; S.render.fps = FPS; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5
    if smoke:
        me = D.meshes.new('smoke_box'); x, y, z0, z1 = 3.55, 5.55, .02, 2.44
        v = [(a, b, c) for c in (z0, z1) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]; me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        o = D.objects.new('smoke_box', me); S.collection.objects.link(o); m = D.materials.new('smoke'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new
        out = N('ShaderNodeOutputMaterial'); vs = N('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (.82, .88, 1, 1); vs.inputs['Anisotropy'].default_value = .35
        g = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeMapping'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.1; nz.inputs['Detail'].default_value = 4
        sp = N('ShaderNodeSeparateXYZ'); r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = 2.3; r.inputs['To Min'].default_value = .25; r.inputs['To Max'].default_value = 1.6
        rn = N('ShaderNodeMapRange'); rn.inputs['From Min'].default_value = .45; rn.inputs['From Max'].default_value = .65; a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; b = N('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = smoke; b.name = 'smoke_density'
        K(g.outputs['Position'], mp.inputs[0]); K(mp.outputs[0], nz.inputs['Vector']); K(g.outputs['Position'], sp.inputs[0]); K(sp.outputs['Z'], r.inputs[0]); K(nz.outputs[0], rn.inputs[0]); K(r.outputs[0], a.inputs[0]); K(rn.outputs[0], a.inputs[1]); K(a.outputs[0], b.inputs[0]); K(b.outputs[0], vs.inputs['Density']); K(vs.outputs[0], out.inputs['Volume'])
        s = mp.inputs['Location']; s.default_value = (0, 0, 0); s.keyframe_insert('default_value', frame=1); s.default_value = (.05*FRAMES[take]/FPS, .03*FRAMES[take]/FPS, -.04*FRAMES[take]/FPS); s.keyframe_insert('default_value', frame=FRAMES[take])
        for c in curves(nt):
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
        me.materials.append(m); o.visible_shadow = True
    import s04_dress; s04_dress.dress(take)
    if second_hand:
        h = D.objects['CLOCK_second']; h.rotation_mode = 'XYZ'
        for s_ in range(int(FRAMES[take]/FPS)+2):
            for dt, a in ((-.02, s_-1), (.03, s_+.12), (.09, s_)): h.rotation_euler = (0, a/60*2*math.pi, 0); h.keyframe_insert('rotation_euler', frame=fr(s_+dt))
def tubes(fn, take):
    """render script"""
    for i in range(5):
        root = D.objects[f'灯架_{i}']
        for o in [root]+list(root.children_recursive):
            for sl in o.material_slots:
                m = sl.material
                if not m or not m.node_tree: continue
                em = [n for n in m.node_tree.nodes if n.type == 'EMISSION' or (n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > .5)]
                if not em: continue
                sl.link = 'OBJECT'; sl.material = m = m.copy()
                for n in [n for n in m.node_tree.nodes if n.type == 'EMISSION' or (n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > .5)]:
                    s = n.inputs['Strength' if n.type == 'EMISSION' else 'Emission Strength']; nt = m.node_tree; mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[0].default_value = s.default_value
                    if s.is_linked: l = s.links[0]; src = l.from_socket; nt.links.remove(l); nt.links.new(src, mu.inputs[0])
                    nt.links.new(mu.outputs[0], s)
                    for f in range(0, FRAMES[take]+2): mu.inputs[1].default_value = max(0, fn(i, (f-1)/FPS)); mu.inputs[1].keyframe_insert('default_value', frame=f)
def light(kind, loc, energy, color=(1, .9, .75), size=.2, aim=None, name='L', angle=60):
    l = D.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = math.radians(angle); l.spot_blend = .6
    o = D.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if aim is not None: o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    return o

LOOK = {'04-01': dict(seen=0.14, tube=.9, lit=2, paul=120, centre=8, mel=1.5, win=2, door=1, bar=1, swing=9.),
        '04-02': dict(seen=0.1, tube=.6, lit=3, dim=[(0, 1), (2.6, 1), (4.2, .45), (22, .3)], paul=115, centre=4, mel=3, win=.8, door=.2, bar=.8),
        '04-03': dict(seen=0.09, tube=.6, lit=3, paul=4, centre=120, mel=1.5, win=1.2, door=.2, bar=.5),
        '04-04': dict(seen=0.07, tube=.5, lit=2, dim=[(0, 1), (10.5, .8), (16.8, .4), (25, .25)], paul=115, centre=32, mel=1, win=.6, door=.1, bar=1, warm=[(0, 0), (6, .15), (16.5, 1), (25, 1)]),
        '04-05': dict(seen=0.08, tube=.5, lit=4, paul=115, centre=4, mel=3, win=.6, door=.1, bar=.8),
        '04-06': dict(seen=0.07, tube=.4, lit=0, paul=6, centre=3, mel=1, win=5, door=26, bar=.4),
        '04-07': dict(seen=0.05, tube=.4, lit=4, paul=5, centre=1, mel=.5, win=.3, door=0, bar=2)}
def mood(take, level=.42, paul=1., centre=1., wobble=None, look=None):
    """render script"""
    c = dict(LOOK[take]); c.update(look or {}); link = bpy.context.scene.collection.objects.link
    def curve(p, t):
        if t <= p[0][0]: return p[0][1]
        for (a, x), (b, y) in zip(p, p[1:]):
            if t <= b: return lerp(x, y, smooth((t-a)/(b-a)))
        return p[-1][1]
    def f(i, t):
        if i == 1: return .03
        k = (level*c['tube'] if i == c['lit'] else max(level*c['tube'], c['seen']))*curve(c.get('dim', [(0, 1)]), t)*(1+.05*noise.noise(Vector((t*9, i*3.3, 2))))
        if i == 3 and noise.noise(Vector((t*2.3, 4.4, .5))) > .28: k *= .25+.75*(noise.noise(Vector((t*21, 1.1, 7))) > 0)
        return k*(wobble(t) if wobble else 1)
    tubes(f, take)
    for i in range(5):
        for o in D.objects[f'灯架_{i}'].children_recursive:
            if o.name.startswith('灯管_') and i != c['lit']: o.visible_diffuse = o.visible_volume_scatter = False
    hm = D.materials.new('hood'); hm.use_nodes = True; hb = hm.node_tree.nodes['Principled BSDF']; hb.inputs['Base Color'].default_value = (.22, .23, .19, 1); hb.inputs['Roughness'].default_value = .7
    seen = set(); L = .635; P = [(-.20, -.165), (-.075, -.005), (.075, -.005), (.20, -.165)]
    for i in range(5):
        root = D.objects[f'灯架_{i}']
        for m in [sl.material for o in root.children_recursive for sl in o.material_slots if sl.link == 'OBJECT' and sl.material]:
            if m.name in seen: continue
            seen.add(m.name); nt = m.node_tree
            for n in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
                s = n.inputs['Emission Color']; v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; v.inputs[0].default_value = s.default_value[:3]; v.inputs[1].default_value = (.74, 1, .90)
                if s.is_linked: nt.links.new(s.links[0].from_socket, v.inputs[0])
                nt.links.new(v.outputs[0], s)
        me = D.meshes.new('hood'); me.from_pydata([(x, y, z) for y in (-L, L) for x, z in P], [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (0, 3, 2, 1), (4, 5, 6, 7)]); me.materials.append(hm)
        h = D.objects.new('hood', me); link(h); h.parent = root; h.visible_camera = h.visible_glossy = h.visible_transmission = False
    a = light('SPOT', (-.50, 4.12, 2.34), c['paul']*paul, (1, .74, .43), .035, (.24, 3.45, .7), 'spot_paul', 50); a.data.spot_blend = .25
    b = light('SPOT', (.85, .72, 2.38), c['centre']*centre, (1, .89, .72), .025, (.35, .12, .3), 'spot_centre', 42); b.data.spot_blend = .14
    m = light('SPOT', (2.95, 4.75, 2.34), c['mel'], (1, .86, .64), .03, (2.33, 4.15, .7), 'spot_mel', 46); m.data.spot_blend = .22
    for t, k in c.get('melt', []): m.data.energy = c['mel']*k; m.data.keyframe_insert('energy', frame=fr(t))
    for t, k in c.get('warm', []):
        for o, to in ((a, (1, .60, .25)), (b, (1, .68, .36))):
            if t == 0: o['c0'] = list(o.data.color)
            o.data.color = [lerp(x, y, k) for x, y in zip(o['c0'], to)]; o.data.keyframe_insert('color', frame=fr(t))
    if c.get('swing'):
        e = [o.rotation_euler.copy() for o in (a, b, m)]
        for n, o in enumerate((a, b, m)):
            for q in range(0, FRAMES[take]+2, 2):
                t = (q-1)/FPS; s = math.radians(c['swing'])*(.75+.5*noise.noise(Vector((t*.6, n, 3)))); o.rotation_euler = (e[n].x+s*.45*math.sin(t*4.1+n*1.9), e[n].y+s*math.sin(t*3.7+n*2.3), e[n].z); o.keyframe_insert('rotation_euler', frame=q)
    def area(loc, aim, e, col, sx, sy, name, spread=180):
        o = light('AREA', loc, e, col, sx, aim, name); o.data.shape = 'RECTANGLE'; o.data.size_y = sy; o.data.spread = math.radians(spread); return o
    if c['win']:
        for x in (-2.29, -1.08, .14): area((x, -5.55, 1.7), (x+.7, -2.0, 0), c['win']/3, (.30, .52, 1), 1.05, .7, 'street_window', 80)
    if c['door']: area((1.95, -5.52, .22), (2.7, -2.6, .10), c['door'], (.42, .62, 1), .75, .10, 'door_gap', 110)
    if c['bar']: area((-3.30, 2.55, 1.93), (-3.52, 2.55, 1.0), c['bar'], (1, .52, .20), 2.0, .05, 'bar_shelf').visible_glossy = False
    for j in range(4):
        q = math.pi/4+j*math.pi/2; o = area((.22+1.5*math.cos(q), 3.5+1.5*math.sin(q), 1.85), (.22, 3.5, .75), c['paul']*paul/90, (1, .80, .52), .6, .05, 'glass_line', 50); o.visible_diffuse = o.visible_volume_scatter = False
    return a, b

def mat(name, color, rough=.5, metal=0., emit=0., emit_color=None, coat=0., transmission=0., bump=0., bump_scale=200.):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Transmission Weight'].default_value = transmission
    if emit: b.inputs['Emission Color'].default_value = (*(emit_color or color), 1); b.inputs['Emission Strength'].default_value = emit
    if bump:
        nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump_scale; p = nt.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; c = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(c.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], p.inputs['Height']); nt.links.new(p.outputs[0], b.inputs['Normal'])
    return m

import sys; sys.path.insert(0, CLUSTER+'/lib'); import text3d as T
CAST = {'paul': 'Paul', 'anthony': 'Anthony', 'richie': 'Richie', 'sal': 'Sal', 'he': '他', 'crowd': '众人', 'label': '标注'}
def _cast(who): return T.material(CAST.get(who, who))
def _face(who, ch):
    c = T.CAST.get(CAST.get(who, who), T.CAST['众人']); return T._font_for(ch, c['font' if ord(ch) >= 0x2e80 else 'latin'])
def chars(text, who, size=.1, depth=None, spacing=1.04, material=None, name=None):
    """render script"""
    r = D.objects.new(name or 'line_'+text[:12], None); r.empty_display_size = .05; bpy.context.scene.collection.objects.link(r); x = 0; out = []; m = material or _cast(who)
    depth = depth or max(.004, size*T.CAST.get(CAST.get(who, who), T.CAST['众人'])['weight'])
    for ch in text:
        fn = _face(who, ch); w = T._advance(ch, fn)*size
        if ch in ' \u3000': x += w if ch == '\u3000' else size*.27; continue
        c = D.curves.new('ch_'+ch, 'FONT'); c.body = ch; c.font = T.font(fn); c.size = size; b = min(.0025, size*.012); c.extrude = max(.0005, depth/2-b); c.bevel_depth = b; c.offset = -b*.6; c.bevel_resolution = 1; c.resolution_u = 5; c.align_x = 'CENTER'
        o = D.objects.new('ch_'+ch, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.parent = r
        o.location = (x+w/2, 0, 0); o['x'] = x+w/2; o['ch'] = ch; x += w*spacing; out.append(o)
    for o in out: o.location.x -= x/2; o['x'] = o.location.x
    r['w'] = x; r['h'] = size; r['text'] = text
    return r
def kids(root): return sorted([o for o in root.children if 'ch' in o], key=lambda o: o['x'])
def place(root, loc, toward=None, rot=None, flat=False):
    """render script"""
    root.location = loc
    if rot: root.rotation_euler = rot
    elif toward is not None:
        d = Vector(toward)-Vector(loc); a = math.atan2(d.x, -d.y); root.rotation_euler = (0 if flat else math.pi/2, 0, a)
    return root
def arrive(root, times, how='rise', dur=.22):
    """render script"""
    ks = kids(root); times = times if hasattr(times, '__len__') else [times]*len(ks)
    for i, o in enumerate(ks):
        t = times[min(i, len(times)-1)]; x, y, z = o.location; h = root['h']; show_from(o, t)
        if how == 'drop': key(o, 'location', t, (x, y+h*2.2, z), 'QUAD'); key(o, 'location', t+dur*.6, (x, y, z)); key(o, 'location', t+dur*.8, (x, y+h*.10, z)); key(o, 'location', t+dur*1.1, (x, y, z))
        elif how == 'breathe': key(o, 'scale', t, (.86, .86, .05)); key(o, 'scale', t+dur*2.5, (1, 1, 1)); key(o, 'location', t, (x, y, z-h*.5)); key(o, 'location', t+dur*2.5, (x, y, z))
        elif how == 'shiver':
            for f in range(int(fr(t)), int(fr(t+1.6))): a = math.exp(-(f-fr(t))/22); o.location = (x+a*h*.05*noise.noise((f*.9, i, 0)), y+a*h*.08*noise.noise((f*.9, i, 5)), z); o.keyframe_insert('location', frame=f)
            o.location = (x, y, z); o.keyframe_insert('location', frame=fr(t+1.6))
        else: key(o, 'location', t, (x, y-h*.35, z-h*.1)); key(o, 'location', t+dur, (x, y, z)); key(o, 'scale', t, (1, .02, 1)); key(o, 'scale', t+dur, (1, 1, 1))
def spread(text, t0, t1):
    """render script"""
    n = len([c for c in text if c != ' ']); return [t0+(t1-t0)*i/max(1, n) for i in range(n)]
def leave(root, t, dur=.6, how='sink'):
    """render script"""
    for i, o in enumerate(kids(root)):
        a = t+.05*(i % 5); l = o.location.copy(); key(o, 'location', a, l); key(o, 'location', a+dur, (l.x, l.y-root['h']*(1.2 if how == 'sink' else 3), l.z-.03)); key(o, 'scale', a, (1, 1, 1)); key(o, 'scale', a+dur, (1, .01, 1) if how == 'sink' else (.02, .02, .02))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=int(fr(a+dur))+1)

SUBS = {
 '04-01': [('众人', '肯定是科伦坡家族干的！', "It's the Colombos!", 1.5, 4.0), ('众人', '现在就走！', "Let's go! Now!", 4.6, 6.0), ('众人', '去打谁？', 'Go hit who?', 6.6, 7.9), ('narr', '没有一个人提到报警。', '', 9.6, 12.0)],
 '04-02': [('card', 'Paul', '', 3.2, 7.2), ('Paul', '明天早上9点30分，另外四个家族的老大，都会坐在那座教堂里。', 'Tomorrow at nine-thirty, the bosses of four families will be sitting in that church.', 3.6, 9.3),
           ('Paul', '400个人。我站到他们面前，身边没有棺材，也没有遗体。', "Four hundred people. And there's going to be no body.", 9.6, 14.6),
           ('Paul', '要是让一个吸毒的小偷开走了，那更糟。', "If some junkie took him, that's worse.", 15.0, 18.4), ('Paul', '我就成了把 Mel 弄丢的人。', "Then I'm the guy who lost Mel Bonfiglio.", 18.8, 21.4)],
 '04-03': [('Paul', '你没有熄火。', 'You left it running.', .9, 2.6), ('Richie', '他会冷的，Paul。', 'He was cold, Paul.', 3.4, 5.2)],
 '04-04': [('Paul', '你给他开了26年车。葬礼弥撒开始以前，把他找回来。', "You drove him twenty-six years, so I'm giving you until the Mass.", .8, 5.6),
           ('Paul', '找不回来，教堂不用来了，家也不用回了。', "If you don't, then don't come to the church. Don't go home, either.", 6.0, 10.1),
           ('Paul', '你女儿6月结婚。', "Your daughter's getting married in June.", 11.2, 13.2), ('Paul', '我希望她的婚礼，能好好办。', "I'd like her to have a nice wedding.", 13.8, 16.8)],
 '04-05': [('Anthony', '谁对我们一肚子火？第八大道的翁老板。', "We all know who's mad at us. Old man Weng, on Eighth Avenue.", .8, 4.5), ('Anthony', '他到处说，我们抢了他的钱。', "He's been telling people we robbed him.", 4.9, 7.8),
           ('Paul', '那我们抢了吗？', 'Did we?', 9.4, 11.1), ('Anthony', '当然没有！', 'No!', 12.0, 13.4), ('Anthony', '是他外甥卷了钱跑的！', 'His nephew took off with it.', 13.5, 15.8)],
 '04-06': [('他', 'Dellarosa 先生，灵车装了定位器吗？', 'Mr. Dellarosa, does the car have a tracker?', 1.2, 4.6), ('Sal', '没有。', 'No.', 6.9, 8.1), ('Sal', '没有，没有。', 'No, no.', 8.2, 9.5), ('Sal', '这是灵车，谁会偷灵车？', "It's a hearse. Who steals a hearse?", 9.6, 11.9)],
 '04-07': [('他', '这里有电话吗？', 'Is there a telephone here?', .8, 2.4), ('Richie', '你要打给谁？', 'Who are you gonna call?', 3.0, 4.5), ('他', '我的手机，在灵车的杯架里。', 'My phone is in the cup holder.', 5.2, 8.0)]}
SOUNDS = []
def sound(t, name, obj=None, vol=1., note=''):
    """render script"""
    SOUNDS.append((float(t), name, obj, vol, note))
def finish(cam=None):
    """render script"""
    import json, os
    sc = bpy.context.scene; cam = cam or sc.camera; take = next(k for k in SUBS if k in ' '.join(sys.argv)); T.CUES[:] = [c for c in T.CUES if c['k'] == 'note']
    for who, zh, en, a, b in SUBS[take]:
        if who == 'card':
            n, _, r = (T.CAST[zh].get('id') or zh).partition('　'); T.CUES.append({'k': 'card', 'who': zh, 'name': n, 'role': r, 'f0': fr(a), 'f1': fr(b)})
        elif who == 'narr': T.narr(zh, fr(a), fr(b))
        else: T.CUES.append({'k': 'line', 'who': who, 'zh': zh, 'en': en, 'f0': fr(a), 'f1': fr(b)})
    T.finish(cam)
    if os.environ.get('FILM_SUBS'):
        out = []
        for t, n, o, v, note in sorted(SOUNDS, key=lambda q: q[0]):
            e = {'t': round(t, 3), 'sound': n, 'vol': v, 'note': note}
            if o:
                sc.frame_set(int(fr(t))); dg = bpy.context.evaluated_depsgraph_get(); q = cam.evaluated_get(dg).matrix_world.inverted() @ o.evaluated_get(dg).matrix_world.translation
                e['dist'] = round(q.length, 2); e['pan'] = round(max(-1, min(1, q.x/max(.01, (q.x*q.x+q.z*q.z)**.5))), 2)
            out.append(e)
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'events'); os.makedirs(p, exist_ok=True)
        json.dump(out, open(os.path.join(p, take+'.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); print('EVENTS', len(out))
