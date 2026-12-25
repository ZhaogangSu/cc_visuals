"""render script"""
from common18 import *
CUES = {}
def cue(take, shot):
    """render script"""
    return next(c for c in CUES[take]['cues'] if c['shot'] == shot)
def loud(c, t):
    i = int((t - c['t0']) * 30); L = c['loud']; return L[i] if 0 <= i < len(L) else 0.
_st = {}
CAST = json.load(open(os.path.join(CL, 'lib', 'cast.json'), encoding='utf-8'))
def _cast_mat(who, glow=None, name=None):
    """render script"""
    c = CAST[who]; g = c['glow'] if glow is None else glow; col = c['color']; k = c['mat']; rough, metal, coat = {'light': (.4, 0, 0), 'neon': (.25, 0, .5), 'candle': (.5, 0, 0), 'hot': (.5, .7, 0), 'brass': (.28, 1, 0), 'steel': (.26, 1, 0), 'silver': (.2, 1, 0), 'chalk': (.95, 0, 0), 'lacquer': (.12, 0, 1), 'glass': (.05, 0, 1)}[k]
    base = (.05, .045, .045) if k == 'hot' else col; m = mat(name or 'W_' + who, base, rough, metal, 1., tuple(col), coat=coat, bump=.25 if k in ('hot', 'steel', 'brass', 'chalk', 'candle') else 0, bump_scale=45 if k == 'chalk' else 9); n = m.node_tree; N = n.nodes; L = n.links; B = bsdf(m)
    oi = N.new('ShaderNodeObjectInfo'); sp = N.new('ShaderNodeSeparateColor'); L.new(oi.outputs['Color'], sp.inputs[0]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = g; mu.name = 'GLOW'; L.new(sp.outputs[0], mu.inputs[0]); src = mu.outputs[0]
    if k == 'hot':
        tc = next(x for x in N if x.type == 'TEX_COORD'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.2; nz.inputs['Detail'].default_value = 9; nz.inputs['Roughness'].default_value = .62; L.new(tc.outputs['Object'], nz.inputs['Vector']); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .36; mr.inputs[2].default_value = .6; mr.inputs[3].default_value = .3; mr.inputs[4].default_value = 1.; L.new(nz.outputs[0], mr.inputs[0]); m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(src, m2.inputs[0]); L.new(mr.outputs[0], m2.inputs[1]); src = m2.outputs[0]
        ra = N.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].position = .4; ra.color_ramp.elements[0].color = (.9, .012, .001, 1); ra.color_ramp.elements[1].position = .72; ra.color_ramp.elements[1].color = (1, .13, .012, 1); L.new(nz.outputs[0], ra.inputs[0]); L.new(ra.outputs[0], B.inputs['Emission Color'])
    L.new(src, B.inputs['Emission Strength']); return m
def heat(o, keys):
    """render script"""
    if not hasattr(keys, '__len__'): o.color = (keys, keys, keys, 1); return
    for t, v in keys: o.color = (v, v, v, 1); o.keyframe_insert('color', frame=fr(t))
    lin(o)
def style(who):
    """render script"""
    if who in _st: return _st[who]
    if who == 'Sal_pine':
        m = mat('W_Pine', (.62, .42, .22), .62, bump=.35, bump_scale=9, wear=.15, emit=.05, emit_color=(.75, .55, .3)); n = m.node_tree; no = next(x for x in n.nodes if x.type == 'TEX_NOISE'); mp = n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.35, 1, 5); tc = next(x for x in n.nodes if x.type == 'TEX_COORD'); n.links.new(tc.outputs['Object'], mp.inputs[0]); n.links.new(mp.outputs[0], no.inputs['Vector'])
        r = n.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.38, .2, .08, 1); r.color_ramp.elements[1].color = (.78, .56, .32, 1); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .62; n.links.new(no.outputs[0], r.inputs[0]); n.links.new(r.outputs[0], bsdf(m).inputs['Base Color']); _st[who] = dict(material=m, fnt='bold', latin='bold', bevel=.004); return _st[who]
    c = CAST[who]; _st[who] = dict(material=_cast_mat(who), fnt=c['font'], latin=c['latin'], bevel={'Anthony': .012, 'Paul': .006, 'Richie': .005}.get(who, .002)); return _st[who]
def say(who, text, size, depth, loc, rot=(0, 0, 0), **k):
    s = style(who); k = {**dict(material=s['material'], fnt=s['fnt'], latin=s['latin'], bevel=s['bevel'], name='W_' + who), **k}; return words(text, size, depth, loc=loc, rot=rot, **k)
def nametag(who, name, job, loc, rot=(0, 0, 0), size=.16):
    """render script"""
    s = style(who); r, a = words(name, size, size * .16, s['material'], s['fnt'], latin=s['latin'], loc=loc, rot=rot, align='LEFT', bevel=.0015, name='TAG_' + who); r2, b = words(job, size * .62, size * .1, style('标注')['material'], 'medium', loc=(0, 0, -size * .95), align='LEFT', bevel=.001, name='TAG2_' + who); r2.parent = r; return r, a + b

ROAR = '全都往后退'
ROAR_SIZE, ROAR_DEPTH = 1.25, .3
ROAR_POSE = [(-2.9, 1.2, .02, 0, .05, .10), (-1.95, -.9, .02, 0, -.07, -.12), (-3.6, -2.7, .02, 0, .04, .16), (-1.9, -4.7, .02, 0, -.05, -.10), (-3.3, -6.6, .02, 0, .08, .08)]
def roar(final=True, only=None, glow=.16):
    """render script"""
    out = []
    for i, ch in enumerate(ROAR):
        if only is not None and i not in only: continue
        r, L = say('Anthony', ch, ROAR_SIZE, ROAR_DEPTH, (0, 0, 0), bevel=.02, name='ROAR%d' % i); p = ROAR_POSE[i]; r.location = p[:3]; r.rotation_euler = p[3:]; [heat(o, glow) for o in L]; out.append((r, p))
    return out
CHALK_X = -1.13
CHALK_ROT = (0, 0, -math.pi / 2)
WHO_POSE = (-2.4, 4.9, .02, -.28, .10, .12)
def planks(seed=18):
    """render script"""
    r, L = say('Sal_pine', '我只是钉了一块隔板', .34, .05, (0, 0, 0), name='PLANK'); R = random.Random(seed)
    for i, o in enumerate(L): o.parent = None; o.location = (-.95 + (i % 5) * .42 + R.uniform(-.06, .06), -3.75 - (i // 5) * .5 + R.uniform(-.06, .06), .03 + .01 * (i % 3)); o.rotation_euler = (-math.pi / 2 + R.uniform(-.06, .06), 0, R.uniform(-.5, .5))
    return r, L
def leftovers(upto):
    """render script"""
    return {}
def _old_leftovers(upto):
    n = int(upto[-2:]); g = {}
    if n > 1: g['planks'] = planks()
    if n > 2: g['roar'] = roar()
    if n > 6:
        r, L = say('Anthony', '谁', 2.4, .5, WHO_POSE[:3], WHO_POSE[3:], bevel=.03, name='WHO'); [heat(o, .12) for o in L]; g['who'] = (r, L)
    return g
