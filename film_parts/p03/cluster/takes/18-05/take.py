import time; _t = time.time()
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, '..')); sys.path.insert(0, H_); import block as BL; from props18 import *; from floor18 import *; from prints18 import *; from dress18 import *
import common18; _hc = common18.hero_casket
def _safe():
    try: _hc()
    except AttributeError:
        bpy.context.view_layer.update()
        for n in ('CASKET_INTERIOR', 'CASKET_MATTRESS', 'CASKET_FALSE_BOTTOM', 'CASKET_THROW', 'CASKET_CRANK'):
            for o in (D.collections[n].all_objects if n in D.collections else ()):
                if o: o.hide_render = True
common18.hero_casket = _safe
begin(14); hide('白大褂铺车', '湿纸片', '打包带', '冰堆', '鱼鳞'); SEC = 14.
replace_coarse(); floor(patches=[(-3.4, -7.5, -1.75, 1.7)], wet=.62, slush=.35, dirt=.06, res=.008)
dress('tail'); dress('basket'); dress('aisle', skip=('toolbox', 'strap')); dress('nose')

P = Path(BL.PATH); FT = BL.feet(); CP, CL_, CZ = BL.CP, BL.CL, BL.CZ
POOLS += [(-2.02, 1.34, .20), (-2.06, 1.50, .22), (-2.26, 1.62, .2)]
import prints18 as PR; PR.THICK = .0085; PR.RING[0] = .0024
PUD = [(f[1] - .30, f[2] + .02, .21) for f in FT[1:BL.NS - 1:2]]; POOLS += PUD
for i_, f in enumerate(FT): FIRM.append((f[1], f[2], f[3], .15 if i_ >= BL.NS else .16, .25 if i_ >= BL.NS else .27))
FIRM.append((-2.2, .95, 1.3, .13, .24)); lay_skin(P, 2.3, .70, over=1.5, grains=2400, band=.40); W = prints(BL.PATH, kind='plain', times=[f[0] for f in FT], feet=[f[1:] for f in FT], dt=BL.DT, skin=False); print('TAKE steps', [tuple(round(v, 2) for v in w) for w in W])
def fine_snow():
    """render script"""
    n = 0
    for m in D.materials:
        if not (m.use_nodes and any(x.type == 'ATTRIBUTE' and x.attribute_name == 'slush' for x in m.node_tree.nodes)): continue
        for x in m.node_tree.nodes:
            if x.type == 'BUMP' and abs(x.inputs['Distance'].default_value - .006) < 1e-4: x.inputs['Distance'].default_value = .0030; n += 1
            if x.type == 'MATH' and x.operation == 'MULTIPLY' and not x.inputs[1].is_linked and abs(x.inputs[1].default_value - 3.) < 1e-4: x.inputs[1].default_value = 1.9; n += 1
            if x.type == 'BSDF_GLOSSY' and x.inputs['Roughness'].default_value < .02: x.inputs['Roughness'].default_value = .07; n += 1
            if x.type == 'BUMP' and abs(x.inputs['Distance'].default_value - .0022) < 1e-4: x.inputs['Strength'].default_value *= .3; n += 1
            if x.type == 'MIX':
                for s_ in x.inputs:
                    if s_.type == 'RGBA' and not s_.is_linked and abs(s_.default_value[0] - .13) < .002 and abs(s_.default_value[1] - .15) < .006: s_.default_value = (.10, .115, .12, 1); n += 1
                    elif s_.type == 'RGBA' and not s_.is_linked and .555 < s_.default_value[0] < .625: s_.default_value = (.46, .51, .54, 1); n += 1
        nt = m.node_tree; b = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None); s_ = b and b.inputs['Base Color']
        if s_ and s_.is_linked:
            g = nt.nodes.new('ShaderNodeNewGeometry'); a = nt.nodes.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 7.; a.inputs['Detail'].default_value = 7.; a.inputs['Roughness'].default_value = .68; nt.links.new(g.outputs['Position'], a.inputs['Vector'])
            c = nt.nodes.new('ShaderNodeValToRGB'); e = c.color_ramp.elements; e[0].position = .36; e[0].color = (.20, .20, .19, 1); e[1].position = .60; e[1].color = (1, 1, 1, 1); nt.links.new(a.outputs[0], c.inputs[0])
            x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1.; nt.links.new(s_.links[0].from_socket, x.inputs[6]); nt.links.new(c.outputs[0], x.inputs[7]); nt.links.new(x.outputs[2], s_); n += 1
    print('TAKE fine snow', n)
fine_snow()
def walker(t): return V((*BL.walker(t), 0))
def clear_lane(x0=-3.45, x1=-1.42, y0=-7.6, y1=2.35):
    """render script"""
    bpy.context.view_layer.update(); n = 0
    for o in list(S.objects):
        if not o.get('DRESS') or o.hide_render: continue
        B = [o.matrix_world @ V(c) for c in o.bound_box]; a = [min(p[i] for p in B) for i in (0, 1)]; b = [max(p[i] for p in B) for i in (0, 1)]
        if a[0] < x1 and b[0] > x0 and a[1] < y1 and b[1] > y0: o.hide_render = True; o.hide_viewport = True; n += 1
    print('TAKE cleared', n)
clear_lane()

SHIFT = V((.95, -.12, 0)); D.objects['龙虾箱'].location += SHIFT; D.objects['龙虾爬_根'].location += SHIFT
LB = D.objects['龙虾_挡路']; LB.parent = None; LB.animation_data_clear(); LP = V((-2.30, -2.38, .002)); LOB_OFF = math.pi / 2; st = {}
def lobster(t):
    d = walker(t) - LP; want = math.atan2(d.y, d.x) + LOB_OFF; st.setdefault('a', want); e = (want - st['a'] + math.pi) % (2 * math.pi) - math.pi; near = ease((t - 1.2) / 1.5); st['a'] += max(-.05, min(.05, e * .06)) * near; back = .09 * ease((t - 3.1) / 1.2)
    return dict(loc=LP + V((back + .010 * noise(t, 5, .8), .015 * noise(t, 6, .6), 0)), rot=(0, 0, st['a'] + .05 * noise(t, 7, 1.2)))
bake(LB, lobster)

cover(); GUN, GP = silver_gun(); A = aim(GUN, ANTHONY_MUZZLE, ANTHONY_AT_WILSON); _m, _a = V(ANTHONY_MUZZLE_HIM), V(ANTHONY_AT_HIM); B = aim(GUN, _m + (_a - _m).normalized() * .085, ANTHONY_AT_HIM); B = (B[0], tuple(a + ((b - a + math.pi) % (2 * math.pi) - math.pi) for a, b in zip(A[1], B[1])))
GK = [(0, 0), (8.55, 0), (8.85, 1.03), (9.25, .86), (9.6, .97), (10.0, .90), (10.4, .28), (10.9, .08), (11.5, .06), (11.8, 1.02), (12.4, .94), (13.1, .99), (14, .97)]
def gun(t):
    k = track(GK, t); sh = .010 * noise(t, 31, 3.2) + .005 * noise(t, 32, 7); return dict(loc=[lerp(a, b, k) for a, b in zip(A[0], B[0])], rot=[lerp(a, b, k) + s for a, b, s in zip(A[1], B[1], (0, sh * .5, sh))])
bake(GUN, gun)
print('TAKE built %.0f s' % (time.time() - _t))

hall(1, fill=.006); tubes(.30)
for i_, o in enumerate(sorted(D.collections['灯_吊灯'].objects, key=lambda o: (round(o.matrix_world.translation.y, 1), round(o.matrix_world.translation.x, 1)))):
    if i_ % 3: o.visible_glossy = False
    elif o.parent is None: o.scale = [v * 1.7 for v in o.scale]
K1 = light('SPOT', (-2.25, -12.5, 2.1), 2600, (.86, .93, 1), .10, (-2.5, -1.2, 0), 24, .9, 'KEY_EAST'); K2 = light('SPOT', (-1.35, 9.2, 2.25), 4200, (.86, .93, 1), .12, (-2.35, .3, 0), 26, .9, 'KEY_TAIL'); K3 = light('SPOT', (-1.75, 2.75, 2.45), 520, (.86, .93, 1), .12, (-1.45, 4.0, 1.37), 11, .7, 'KEY_GUN')
anim(K1.data, 'energy', [(0, 2600), (5.0, 2600), (7.2, 40), (14, 40)]); anim(K2.data, 'energy', [(0, 60), (3.9, 60), (5.7, 4200), (14, 4200)]); K1.visible_camera = K2.visible_camera = False

cam = camera(CP, CL_, CZ, hand=.3, seed=5)
look.wear(1.0); look.lowkey(key=['KEY'], fill=.05)
look.camera(cam, focus=[(round(fr(k * .31)), (*BL.walker(k * .31 - .1), 0)) for k in range(25)] + [(243, (-2.2, .95, 0)), (330, (-2.2, .98, 0)), (420, (-2.15, 1.02, 0))], depth=.14, frames=(1, 420))
sub('他', '这件事跟孩子没有关系。', 'The boy has nothing to do with this.', 8.5, 11.0); sub('他', '他只是偷了一辆车。', 'He stole a car.', 11.3, 13.5); print('TAKE all %.0f s' % (time.time() - _t)); finish()
