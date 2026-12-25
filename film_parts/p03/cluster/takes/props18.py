"""render script"""
from stage18 import *
import sys
sys.path.insert(0, os.path.join(CL, 'lib')); import text3d as T, look

def sub(who, zh, en, t0, t1): T.speak(who, zh, en, start=round(fr(t0)), dur=round((t1 - t0) * FPS), loc=(0, 0, -5))
def narr(zh, t0, t1): T.narr(zh, round(fr(t0)), round(fr(t1)))
def card(who, t0, t1): T.name_card(who, start=round(fr(t0)), end=round(fr(t1)))
def finish(): T.finish(S.camera)

def _pistol():
    sys.path.insert(0, os.path.join(CL, 'takes', '18-09')); import pistol as P; b = set(D.objects); r = P.pistol(font('serif-black')); return r, [o for o in D.objects if o not in b and o.type == 'MESH']
def silver_gun():
    """render script"""
    return _pistol()
def black_gun():
    r, L = _pistol(); m = D.materials.get('GUNBLACK') or mat('GUNBLACK', (.022, .023, .026), .38, metal=.85, bump=.06, bump_scale=90, wear=.12)
    for o in L:
        for s in o.material_slots: s.material = m
    return r, L
def aim(root, muzzle, target, length=.191, roll=0.):
    """render script"""
    d = (V(target) - V(muzzle)).normalized(); q = d.to_track_quat('X', 'Z') @ Euler((roll, 0, 0)).to_quaternion(); root.rotation_mode = 'XYZ'; root.location = V(muzzle) - d * length; root.rotation_euler = q.to_euler(); return tuple(root.location), tuple(root.rotation_euler)

COVER_TOP = 1.345
ANTHONY_MUZZLE = (-1.56, 4.24, 1.363)
ANTHONY_AT_WILSON = (-2.6, 4.32, 1.40)
ANTHONY_MUZZLE_HIM = (-1.43, 4.03, 1.363)
ANTHONY_AT_HIM = (-2.2, .65, 1.5)
def cover():
    """render script"""
    w = mat('PALLET18', (.2, .13, .08), .8, bump=.7, bump_scale=22, wear=.12); n = w.node_tree; B = bsdf(w); tc = next(x for x in n.nodes if x.type == 'TEX_COORD'); mp = n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 9, 24); gr = n.nodes.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 3; gr.inputs['Detail'].default_value = 9; gr.inputs['Distortion'].default_value = .7; ds = n.nodes.new('ShaderNodeTexNoise'); ds.inputs['Scale'].default_value = 5; ds.inputs['Detail'].default_value = 5; oi = n.nodes.new('ShaderNodeObjectInfo'); L_ = n.links.new
    va = n.nodes.new('ShaderNodeVectorMath'); L_(tc.outputs['Object'], va.inputs[0]); L_(oi.outputs['Random'], va.inputs[1]); L_(va.outputs[0], mp.inputs[0]); L_(mp.outputs[0], gr.inputs['Vector']); L_(va.outputs[0], ds.inputs['Vector']); cr = n.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .32; e[0].color = (.035, .022, .014, 1); e[1].position = .7; e[1].color = (.24, .165, .105, 1); L_(gr.outputs[0], cr.inputs[0]); mx = n.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .85; dr = n.nodes.new('ShaderNodeValToRGB'); dr.color_ramp.elements[0].position = .38; dr.color_ramp.elements[0].color = (.16, .14, .13, 1); dr.color_ramp.elements[1].position = .6; L_(ds.outputs[0], dr.inputs[0]); L_(cr.outputs[0], mx.inputs[6]); L_(dr.outputs[0], mx.inputs[7]); L_(mx.outputs[2], B.inputs['Base Color']); L_(gr.outputs[0], next(x for x in n.nodes if x.type == 'BUMP').inputs['Height'])
    t = mat('TARP18', (.012, .013, .014), .42, bump=.6, bump_scale=7, wear=.15); R = random.Random(4); out = []
    def box(n, c, d, m, r=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=r); o = bpy.context.object; o.name = n; o.scale = d; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = .004; b.segments = 2; o.data.materials.append(m); out.append(o); return o
    z = COVER_TOP - .055
    for i in range(9): box('PALLET_SLAT', (-1.36 + R.uniform(-.006, .006), 4.075, z), (.80, .019, .098), w, (0, R.uniform(-.008, .008), 0)) if i != 5 else None; z -= .148
    for x in (-1.72, -1.36, -1.0): box('PALLET_BEAM', (x, 4.115, COVER_TOP / 2 - .01), (.075, .06, COVER_TOP - .02), w)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=80, size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = 'TARP'
    for v in o.data.vertices: x, y = v.co.x * .86, (v.co.y + .5) * (COVER_TOP - .03); k = 1 - y / COVER_TOP; v.co = (-1.36 + x, 4.165 + .035 * math.sin(x * 23 + 2) * k + .02 * math.sin(x * 51 + y * 4) * k, y + .015 + .008 * math.sin(x * 17))
    for f in o.data.polygons: f.use_smooth = True
    o.data.materials.append(t); out.append(o); return out
WENG_GUNS = [((-.35, 5.95, .95), 0), ((.05, 6.2, 1.02), 0), ((.35, 6.0, .9), 0)]
PAUL_GUNS = [((-3.75, -.55, 1.12), 0), ((-3.45, -.75, 1.05), 0)]
SHOTGUN = (-3.3, 3.62, 1.75)
