"""render script"""
import bpy, os, math, random
import numpy as np
S = os.environ.get('S17_DIR', '/tmp/claude-0/s/585939827411/scratchpad')
PH = S + '/ph'; TEX = S + '/tex_out'

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def mesh(name, v, f, c, mat=None, smooth=False, uv=None):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(j) for j in i) for i in f]); m.update()
    o = bpy.data.objects.new(name, m); c.objects.link(o)
    for x in ([mat] if mat and not isinstance(mat, (list, tuple)) else (mat or [])): m.materials.append(x)
    if uv is not None:
        l = m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, 'f').ravel())
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    return o

def img(path, noncolor=False):
    i = bpy.data.images.load(path, check_existing=True)
    if noncolor: i.colorspace_settings.name = 'Non-Color'
    return i

class N:
    """render script"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True
        s.t = s.m.node_tree; s.p = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED'); s.o = next(n for n in s.t.nodes if n.type == 'OUTPUT_MATERIAL')
    def n(s, typ, inp=None, **kw):
        x = s.t.nodes.new('ShaderNode' + typ)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (inp or {}).items(): s.set(x, k, v)
        return x
    def set(s, x, k, v):
        i = x.inputs[k]
        if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else: i.default_value = v
    def P(s, **kw):
        for k, v in kw.items(): s.set(s.p, k.replace('_', ' '), v)
    def noise(s, scale, detail=3, vec=None, rough=.5, dist=0):
        x = s.n('TexNoise', {'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist})
        if vec: s.set(x, 'Vector', vec)
        return x.outputs[0]
    def ramp(s, fac, *stops):
        x = s.n('ValToRGB', {'Fac': fac}); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (p, c) in enumerate(stops):
            e[i].position = p; e[i].color = (c, c, c, 1) if isinstance(c, (int, float)) else (*c, 1)
        return x.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode)
        s.set(x, 0, f)
        for k, v in ((6, a), (7, b)): s.set(x, k, (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v)
        return x.outputs[2]
    def math(s, op, a, b=0.0, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp); s.set(x, 0, a); s.set(x, 1, b); return x.outputs[0]
    def bump(s, h, dist=.001, strength=1, normal=None):
        x = s.n('Bump', {'Height': h, 'Distance': dist, 'Strength': strength})
        if normal: s.set(x, 'Normal', normal)
        return x.outputs[0]
    def coord(s, k='Object', scale=None, rot=None, loc=None):
        o = s.n('TexCoord').outputs[k]
        if scale is None and rot is None and loc is None: return o
        x = s.n('Mapping', {'Vector': o})
        if scale is not None: x.inputs['Scale'].default_value = scale if hasattr(scale, '__len__') else (scale,) * 3
        if rot: x.inputs['Rotation'].default_value = rot
        if loc: x.inputs['Location'].default_value = loc
        return x.outputs[0]
    def tex(s, path, vec=None, noncolor=False, box=False, ext='REPEAT'):
        x = s.n('TexImage', image=img(path, noncolor), extension=ext)
        if box: x.projection = 'BOX'; x.projection_blend = .15
        if vec: s.set(x, 'Vector', vec)
        return x
    def rgb(s, c, hue=.5, sat=1, val=1):
        return s.n('HueSaturation', {'Color': c, 'Hue': hue, 'Saturation': sat, 'Value': val}).outputs[0]

def pbr(name, tid, size=1.5, val=1, sat=1, tint=None, rough=1, dirt=.35, coord='Object', nor=.8, spec=.4):
    """render script"""
    k = bpy.data.materials.get(name)
    if k: return k
    n = N(name); v = n.coord(coord, 1 / size); d = f'{PH}/{tid}/'
    c = n.tex(d + 'Diffuse.jpg', v, box=True).outputs[0]; c = n.rgb(c, sat=sat, val=val)
    if tint: c = n.mix(1, c, tint, 'MULTIPLY')
    if dirt:
        g = n.ramp(n.noise(1.7, 6, n.coord(coord), .65), (.35, 1 - dirt), (.65, 1.0)); c = n.mix(1, c, g, 'MULTIPLY')
    n.P(Base_Color=c, Specular_IOR_Level=spec)
    if os.path.exists(d + 'Rough.jpg'): n.P(Roughness=n.math('MULTIPLY', n.tex(d + 'Rough.jpg', v, True, True).outputs[0], rough, True))
    if os.path.exists(d + 'nor_gl.jpg') and nor:
        n.P(Normal=n.bump(n.tex(d + 'Rough.jpg' if False else d + 'Diffuse.jpg', v, True, True).outputs[0], .003 * nor, .6))
    return n.m

def box(name, c, lo, hi, mat, bev=.0):
    (a, b, d), (e, f, g) = lo, hi
    v = [(a,b,d),(e,b,d),(e,f,d),(a,f,d),(a,b,g),(e,b,g),(e,f,g),(a,f,g)]
    F = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o = mesh(name, v, F, c, mat)
    if bev: x = o.modifiers.new('b', 'BEVEL'); x.width = bev; x.segments = 2
    return o

_cache = {}
def model(mid, c, loc=(0,0,0), rot=0, scale=1, decimate=None, name=None):
    """render script"""
    if mid not in _cache:
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{PH}/{mid}/{mid}.gltf')
        new = [o for o in bpy.data.objects if o not in old]; ms = [o for o in new if o.type == 'MESH']
        bpy.ops.object.select_all(action='DESELECT')
        for o in ms: o.select_set(True)
        bpy.context.view_layer.objects.active = ms[0]
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
        if len(ms) > 1: bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if decimate:
            d = o.modifiers.new('d', 'DECIMATE'); d.ratio = decimate; bpy.ops.object.modifier_apply(modifier='d')
        co = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0); co -= [(lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2]]; o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
        _cache[mid] = (o.data, hi - lo); o.data.use_fake_user = False
        for x in new:
            try: bpy.data.objects.remove(x)
            except ReferenceError: pass
    d, dim = _cache[mid]; o = bpy.data.objects.new(name or mid, d); c.objects.link(o)
    o.location = loc; o.rotation_euler = (0, 0, rot) if not hasattr(rot, '__len__') else rot; o.scale = (scale,)*3 if not hasattr(scale, '__len__') else scale
    return o
def dims(mid): return _cache[mid][1]
