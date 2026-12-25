"""render script"""
from common18 import *
import sys
DRESS_BLEND = os.path.join(CL, 'sets', 'dress18.blend'); _LIB = {}
def _lib():
    if not _LIB:
        with D.libraries.load(DRESS_BLEND, link=False) as (a, b): names = list(a.objects); b.objects = list(names)
        for n, o in zip(names, b.objects): _LIB[n] = o; o.use_fake_user = False
    return _LIB
def props(): return sorted(_lib())
def _src(name):
    """render script"""
    L = _lib()
    if name in L: return L[name]
    import difflib; k = next((n for n in L if n.startswith(name) or name.startswith(n)), None) or next(iter(difflib.get_close_matches(name, list(L), 1, .6)), None); print('DRESS18 no item', name, '->', k or 'nothing')
    if k is None: L[name] = D.objects.new('DRESS_none', D.meshes.new('DRESS_none')); return L[name]
    L[name] = L[k]; return L[k]
def prop(name, loc=(0, 0, 0), rotz=0., scale=1., rot=None):
    o = D.objects.new('DRESS_' + name, _src(name).data); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot or (0, 0, rotz); o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3; o['DRESS'] = 1; return o
def _floor():
    """render script"""
    f = getattr(sys.modules.get('floor18'), 'floor_z', None)
    try: f and float(f(0., 0.)); return f
    except Exception: return None
def sit(o, z=0.):
    """render script"""
    if abs(o.rotation_euler.x) + abs(o.rotation_euler.y) > 1e-4: M = o.rotation_euler.to_matrix(); s = o.scale; o.location.z += z - o.location.z - min((M @ V((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))).z for v in o.data.vertices)
    return o
H = math.pi / 2

SMALL = ('can_rusted', 'rubber_glove_a', 'plastic_bottle_gallon', 'oyster_a', 'fillet_knife', 'can_cond', 'rubber_glove_b', 'bleach_bottle', 'garden_gloves_01', 'concrete_1', 'boning_knife', 'oyster_b', 'foam_0', 'foam_1', 'rag', 'oil_tin', 'foam_2', 'can_fish', 'medical_tape', 'concrete_0', 'news_b', 'paper_b', 'multi_cleaner_5_litre', 'fish_knife', 'hook', 'cigarette_pack', 'rag_2')
LITTER = ('receipt', 'butts', 'news_a', 'scales_b', 'bands', 'paper_c', 'tape_a', 'caps', 'mussels', 'receipt_b', 'ice_few', 'paper_a', 'shells_mixed', 'tape_b', 'foam_crumbs', 'news_b', 'strap_c', 'oyster_a', 'cup_trodden', 'butts')
ZONES = {
 'tail': dict(big=[('pallet', (-3.62, 3.55, 0), (0, 0, 1.5), 1), ('wooden_crate_02', (-3.78, 3.45, .15), (0, 0, 1.68), 1), ('plastic_crate_02', (-3.22, 3.20, .15), (0, 0, .12), 1), ('plastic_crate_02', (-3.20, 3.22, .40), (.02, .05, .34), 1), ('tarp_heap', (-3.70, 3.80, .55), (0, 0, .6), .75), ('wooden_broom', (-3.16, 4.02, .02), (-.22, .10, .3), 1),
                   ('plastic_crate_01', (-1.24, 3.66, 0), (0, 0, .25), 1), ('cardboard_collapsing', (-1.38, 3.12, 0), (0, 0, 1.40), .84), ('rope_coil', (-1.33, 3.36, .02), (0, 0, 1.9), .8)],
              drop=[(('garden_gloves_01', 'can_rusted', 'bleach_bottle', 'rag', 'foam_1', 'paper_b', 'can_cond', 'fish_knife', 'concrete_1', 'cigarette_pack', 'medical_tape', 'foam_0', 'can_fish'), 13, -1.60, -1.10, 2.95, 3.90), (SMALL, 17, -3.95, -3.02, 2.95, 4.15), (('crowbar_01', 'pipe_wrench', 'plank_1', 'machete'), 4, -3.9, -3.1, 3.0, 4.0)],
              flat=[(LITTER, 18, -3.4, -1.1, 2.6, 4.0), (('stain_dark', 'stain_rust', 'stain_blood', 'stain_oil', 'stain_dark'), 5, -3.3, -1.2, 2.7, 4.0), (('scales_a', 'ice_spill'), 4, -3.0, -1.3, 2.6, 3.9)]),
 'basket': dict(big=[('plastic_container', (-3.42, 2.42, 0), (0, 0, 1.45), .85), ('styro_box', (-3.40, 1.84, 0), (0, 0, 1.25), 1), ('styro_lid_half', (-3.36, 1.90, .33), (.05, .08, .4), .9), ('plastic_crate_03', (-3.45, 2.38, .365), (.04, .10, 1.7), 1), ('wooden_bucket_01', (-3.12, 1.42, 0), (0, 0, .9), .8), ('cardboard_flat', (-1.40, 2.10, 0), (0, 0, .15), .85), ('plastic_jerrycan', (-1.24, 2.62, 0), (0, 0, 1.2), .9)],
                drop=[(SMALL, 20, -3.85, -2.98, 1.3, 2.85), (('rag_2', 'can_rusted', 'foam_2', 'concrete_1', 'paper_b', 'can_fish', 'hook', 'garden_gloves_01', 'oil_tin'), 9, -1.62, -1.10, 1.5, 2.85), (('plank_1', 'rusted_hacksaw', 'dustpan'), 3, -3.8, -3.05, 1.5, 2.7)],
                flat=[(LITTER, 18, -3.3, -1.2, 1.5, 3.3), (('scales_a', 'scales_a', 'scales_b', 'ice_spill', 'ice_few', 'scales_b'), 8, -2.95, -1.6, 2.1, 3.3), (('stain_blood', 'stain_dark', 'stain_rust', 'stain_dark'), 4, -2.9, -1.4, 1.8, 3.2)]),
 'nose': dict(big=[('pallet_broken', (.42, -3.42, 0), (0, 0, .22), 1), ('old_military_crate', (.48, -3.36, .15), (0, 0, .42), 1), ('barrel_03', (1.45, -3.0, 0), (0, 0, .7), 1), ('plastic_container', (1.32, -3.95, 0), (0, 0, -.35), .9), ('wooden_bucket_02', (-.42, -2.98, 0), (0, 0, .6), .75), ('metal_trash_can', (1.12, -4.75, 0), (H, 0, .7), 1), ('hose_coil', (-.30, -3.72, 0), (0, 0, 2.4), .8), ('plank_2', (-.52, -2.74, 0), (0, -.62, 1.35), 1), ('plank_0', (.20, -2.60, 0), (0, -.85, 1.2), 1), ('styro_broken', (.72, -2.80, 0), (0, 0, .5), 1), ('fish_crate_ice', (-.10, -4.35, 0), (0, 0, -.3), 1), ('metal_trash_can_lid', (.52, -4.52, 0), (0, H * .97, .3), 1)],
              drop=[(SMALL, 24, -.75, 1.7, -4.5, -2.65), (('crowbar_01', 'plank_1', 'bolt_cutters_01', 'rusted_spade_01', 'wooden_hammer_01', 'plastic_crate_01', 'cardboard_crushed'), 7, -.2, 1.5, -4.2, -2.8)],
              flat=[(LITTER, 18, -2.6, 1.5, -5.2, -2.6), (('stain_dark', 'stain_oil', 'stain_rust', 'stain_dark', 'stain_blood'), 6, -2.4, 1.4, -5.0, -2.6), (('ice_spill', 'scales_a', 'scales_b', 'ice_few'), 6, -2.2, 1.2, -4.8, -2.7)]),
 'aisle': dict(big=[('pallet', (-3.72, .92, 0), (0, 0, 1.62), 1), ('fish_crate', (-3.60, .62, .15), (0, 0, .12), 1), ('fish_crate', (-3.62, .63, .362), (0, 0, .02), 1), ('fish_crate_broken', (-3.58, .60, .574), (.02, .03, .3), 1), ('cardboard_wet', (-3.78, 1.14, .15), (0, 0, 1.2), 1.05), ('styro_ice', (-3.80, 1.16, .50), (.04, -.05, 1.4), .8), ('trashbag', (-3.35, .02, 0), (0, 0, 2), .9), ('tool_cart', (-4.35, -2.35, 0), (0, 0, 1.2), .85), ('sack_flat', (-1.40, -.35, 0), (0, 0, .2), .7), ('cable_tangle', (-1.42, .55, .004), (0, 0, 1.5), .6), ('metal_toolbox', (-1.36, -.95, 0), (0, 0, 1.45), .9)],
               drop=[(SMALL, 18, -4.1, -3.0, .15, 1.5), (('oil_tin', 'can_cond', 'rag', 'pliers', 'measuring_tape_01', 'pipe_wrench', 'foam_1', 'concrete_1', 'garden_gloves_01', 'bleach_bottle'), 10, -1.62, -1.16, -1.3, 1.1), (('plank_0', 'crowbar_01', 'plastic_crate_03', 'plastic_broom'), 4, -3.95, -3.2, .2, 1.4)],
               flat=[(LITTER, 20, -3.3, -1.2, -2.0, 1.8), (('stain_dark', 'stain_oil', 'stain_dark', 'stain_rust', 'stain_dark'), 6, -3.2, -1.3, -2.0, 1.8), (('scales_a', 'ice_few', 'ice_spill', 'scales_b'), 6, -3.0, -1.3, -1.9, 1.7)]),
 'gate': dict(big=[('pallet', (2.75, 42.4, 0), (0, 0, .1), 1), ('pallet', (2.79, 42.38, .146), (0, 0, .18), 1), ('pallet_broken', (2.72, 42.44, .292), (0, 0, .02), 1), ('cement_bag', (2.62, 42.35, .438), (0, 0, .4), 1), ('cement_bag', (2.80, 42.48, .60), (0, .04, 1.3), 1), ('barrel_03', (-2.55, 42.7, 0), (0, 0, 0), 1), ('Barrel_01', (-3.15, 42.35, 0), (0, 0, 2), 1), ('metal_trash_can', (-1.95, 41.75, 0), (0, 0, 1), 1), ('trashbag', (-2.55, 41.75, 0), (0, 0, 1), 1.1), ('trashbag', (-2.95, 41.35, 0), (0, 0, 3), .95), ('old_tyre', (1.92, 41.6, 0), (H, 0, .4), 1), ('old_tyre', (1.98, 41.66, .162), (H, 0, 1.4), 1), ('hand_truck', (3.75, 42.9, 0), (0, 0, 2.6), 1), ('propane_tank', (-2.02, 42.75, 0), (0, 0, 1), 1), ('WetFloorSign_01', (1.72, 40.9, .002), (H * .98, 0, .9), 1), ('hose_coil', (-1.95, 40.75, 0), (0, 0, .4), .8), ('rope_coil', (2.75, 42.4, .77), (0, 0, 1), 1)],
              drop=[(SMALL, 14, 1.6, 3.6, 40.8, 43.3), (SMALL, 14, -3.5, -1.6, 40.8, 43.2), (('plank_2', 'plank_0', 'rusted_spade_01', 'crowbar_01', 'cardboard_crushed', 'plastic_crate_02'), 6, 1.7, 3.4, 41, 43), (('plank_1', 'plank_2', 'cardboard_flat', 'plastic_crate_01'), 4, -3.3, -1.7, 40.9, 43)],
              flat=[(LITTER, 26, -3.4, 3.4, 39.5, 44.5), (('stain_dark', 'stain_oil', 'stain_rust', 'stain_dark'), 7, -3, 3, 39.5, 44.5), (('ice_spill', 'scales_a', 'ice_few'), 7, -2.6, 2.6, 39.5, 44.5)]),
 'coffin': dict(big=[('fish_crate', (-2.45, 6.95, 0), (0, 0, 1.5), 1), ('fish_crate_ice', (-2.46, 6.28, 0), (0, 0, 1.62), 1), ('wooden_bucket_01', (-2.40, 5.72, 0), (0, 0, .4), .9), ('plastic_bottle_gallon', (-2.40, 5.28, 0), (0, 0, 1), 1), ('wicker_basket_02', (-2.44, 6.95, .021), (0, 0, .7), .95), ('small_wooden_table_01', (-1.50, 8.15, 0), (0, 0, .15), 1), ('hanging_industrial_lamp', (-.62, 7.35, .0), (0, 1.35, .4), .6), ('tarp_crumple', (-1.10, 4.72, 0), (0, 0, .6), .7), ('rope_loose', (-1.75, 4.78, .003), (0, 0, .3), .55), ('metal_stool_02', (-.62, 6.75, 0), (0, 0, .5), 1)],
                drop=[(SMALL, 16, -2.75, -2.12, 4.75, 7.4), (SMALL, 10, -1.0, -.45, 4.9, 7.6), (('wooden_hammer_01', 'crowbar_01', 'plank_1', 'plank_0', 'rag', 'sack_empty', 'can_cond', 'can_rusted'), 8, -1.9, -1.0, 7.75, 8.6)],
                flat=[(LITTER, 16, -2.8, -.5, 4.5, 8.3), (('stain_dark', 'stain_rust', 'stain_dark', 'stain_oil'), 5, -2.6, -.5, 4.5, 8.2), (('scales_b', 'ice_few', 'ice_spill'), 4, -2.7, -.6, 4.5, 8)])}
POSES = os.path.join(CL, 'takes', 'dress18_poses.json')
def dress(zone, z_max=9., skip=(), offset=(0, 0)):
    z = ZONES[zone]
    try: P = json.load(open(POSES))
    except Exception as e: print('DRESS18 no poses', e); P = {}
    R = random.Random(zone); out = []; off = V((*offset, 0)); ok = lambda n: not any(k in n for k in skip)
    for n, l, r, s in z['big']:
        if ok(n) and l[2] < z_max and l[2] + _src(n).dimensions.z * .8 * (abs(math.cos(r[0]) * math.cos(r[1]))) < z_max: out.append(prop(n, V(l) + off, rot=r, scale=s)); sit(out[-1], l[2])
    for n, l, r, s in P.get(zone, []):
        if ok(n) and l[2] < z_max: out.append(prop(n, V(l) + off, rot=r, scale=s))
    k = 0
    for names, cnt, x0, x1, y0, y1 in z['flat']:
        for i in range(cnt):
            n = names[i % len(names)]; k += 1; x, y = R.uniform(x0, x1), R.uniform(y0, y1); a = R.uniform(0, 6.28); s = R.uniform(.8, 1.25)
            if (x + 2.3) ** 2 + (y - 2.75) ** 2 < .30 ** 2: x -= .5
            fz = _floor()
            if n.startswith('stain'): fz or (ok(n) and out.append(prop(n, V((x, y, .0006 + .0002 * k)) + off, a, s))); continue
            h = max(-.001, max(float(fz(x + off.x + dx, y + off.y + dy)) for dx, dy in ((0, 0), (.05, 0), (-.05, 0), (0, .05), (0, -.05)))) if fz else 0
            if ok(n): out.append(prop(n, V((x, y, h + .0008 + .00012 * k)) + off, a, s))
    return out
def replace_coarse(area=(-7.6, 6., -8., 9.2), tables=True):
    """render script"""
    bpy.context.view_layer.update(); out = []; R = random.Random(18); x0, x1, y0, y1 = area
    CARD = [('cardboard_box_01', H), ('cardboard_wet', -H), ('cardboard_box_01', -H), ('wooden_crate_01', 0), ('cardboard_wet', H)]; FOAM = [('styro_box', 0), ('styro_box_2', 0), ('styro_box', math.pi), ('styro_box_2', math.pi)]
    MAP = {'鱼箱_灰': [('plastic_container', 0), ('fish_crate', 0)], '鱼箱_蓝': [('plastic_container', 0)], '泡沫箱_空': [('styro_open', 0), ('styro_open', math.pi)], '泡沫箱': FOAM, '蜡纸箱': CARD, '黄纸箱': CARD, '纸箱_开': [('plastic_crate_02', H), ('plastic_container', H)], '白桶': [('wooden_bucket_02', 0)], '蓝桶': [('barrel_03', 0)], '空箱': [('plastic_container', 0)], '翁老板坐的箱': [('wooden_crate_01', 0)], **({'棺材钢台': [('WoodenTable_01', H)]} if tables else {})}
    done = 0; live = set(bpy.context.view_layer.objects)
    for o in list(S.objects):
        if o.type != 'MESH' or o.hide_render or o.get('DRESS') or o.name.startswith('PROP_'): continue
        k = next((k for k in MAP if o.name.startswith(k)), None); w = o.matrix_world.translation
        if not k: continue
        bb = [V(c) for c in o.bound_box]; lo = V([min(c[i] for c in bb) for i in range(3)]); hi = V([max(c[i] for c in bb) for i in range(3)]); c = o.matrix_world @ ((lo + hi) / 2)
        tpl = None if o in live else next((c_ for c_ in o.users_collection if c_.name.startswith('摊_')), None)
        if o not in live and not tpl: continue
        if not tpl and not (x0 < c.x < x1 and y0 < c.y < y1): continue
        if not tpl and k == '泡沫箱' and -6.75 < c.x < -5.9 and 6.1 < c.y < 6.75: o.hide_render = True; o.hide_viewport = True; continue
        n, rz = R.choice(MAP[k]); d = _src(n).dimensions; sc = o.matrix_world.to_scale(); dm = V([(hi[i] - lo[i]) * abs(sc[i]) for i in range(3)])
        if k == '纸箱_开': dm.x *= .80; dm.y *= .84; dm.z *= .72
        q = prop(n); f = (dm.y / d.x, dm.x / d.y) if abs(math.sin(rz)) > .5 else (dm.x / d.x, dm.y / d.y); foot = o.matrix_world @ V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)); jig = R.uniform(-.05, .05) if k not in ('棺材钢台',) else 0
        q.matrix_world = Matrix.Translation(foot) @ o.matrix_world.to_quaternion().to_matrix().to_4x4() @ Matrix.Rotation(rz + jig, 4, 'Z') @ Matrix.Diagonal((f[0] * .985, f[1] * .985, dm.z / d.z, 1)); q.rotation_mode = 'XYZ'; o.hide_render = True; o.hide_viewport = True; out.append(q); done += 1
        if tpl: tpl.objects.link(q); [c_.objects.unlink(q) for c_ in list(q.users_collection) if c_ != tpl]
    print('replace_coarse', done); return out
