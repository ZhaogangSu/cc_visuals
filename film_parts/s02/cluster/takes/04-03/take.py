"""render script"""
import bpy, os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import s04_common as K, s04_coat
from mathutils import Vector, noise
T = '04-03'; D = bpy.data; COL = bpy.context.scene.collection
K.begin(T, smoke=.03)
def hum(t): return (.8 if t > 5.4 else 1)*(1-.5*math.exp(-((t-5.8)/.05)**2)-.3*math.exp(-((t-5.98)/.03)**2))
K.mood(T, level=.035, paul=.8, centre=.9, wobble=hum)
sys.path.insert(0, K.CLUSTER+'/lib'); import look
X = s04_coat.build(); C = X['C']; pol = X['pol']; hem = X['hem']
DR = [(0, .42), (0, 1.55), (0, 2.75), (0, 3.75), (0, 5.02), (0, 5.95), (0, 6.75)]
land = s04_coat.drips(X, DR, 7.5)
s04_coat.flutter(X, 3.72, 1., 1.0);

def at(k, t): return K.spline([(a, Vector((b, 0, 0))) for a, b in k], t).x
b = X['chest']; pk = X['pocket']; h0 = hem[0]; top = X['odd']
B = X['buttons']
PH = [(0, 43), (.9, 36), (2.0, 27), (2.9, 8), (3.7, -14), (4.9, -22), (6.0, -26), (7.5, -30)]
RR = [(0, 1.42), (.9, .98), (2.0, .82), (2.9, .92), (3.7, .98), (4.9, 1.06), (6.0, 1.12), (7.5, 1.02)]
ZZ = [(0, 1.10), (.9, .98), (2.0, .86), (2.9, .72), (3.7, .57), (4.9, .40), (6.0, .27), (7.5, .20)]
LK = [(0, (.35, .16, .79)), (.9, tuple(top.lerp(B[0], .8))), (2.0, tuple(B[1].lerp(B[2], .45))), (2.9, tuple(B[3].lerp(pk, .45))), (3.7, tuple(pk+Vector((0, 0, -.05)))), (4.6, tuple(h0+Vector((0, 0, .02)))), (5.45, (h0.x, h0.y, .10)), (6.2, (h0.x, h0.y, .035)), (7.5, (h0.x, h0.y, .045))]
def cam_at(t): return pol(at(PH, t), at(RR, t), at(ZZ, t))
def look_at(t): return K.spline([(a, Vector(q)) for a, q in LK], t)
keys = [(t, cam_at(t), look_at(t), 85, .8*math.sin(t*.8)) for t in [i*.25 for i in range(31)]]
cam = K.camera(T, keys, fstop=5, hand=.30)
for c in K.curves(cam.data):
    if 'dof' in c.data_path:
        for lay in cam.data.animation_data.action.layers:
            for st in lay.strips:
                for bag in st.channelbags:
                    if c in list(bag.fcurves): bag.fcurves.remove(c); break
        break

rnd = random.Random(403); ASH = K.mat('ash', (.62, .60, .57), .9); fl = []
for k in range(4):
    v = [(math.cos(a)*(.6+.4*rnd.random()), math.sin(a)*(.45+.4*rnd.random()), .25*rnd.uniform(-1, 1)) for a in [i*math.pi/3 for i in range(6)]]; me = D.meshes.new('ash%d' % k); me.from_pydata(v+[(0, 0, .12)], [], [(i, (i+1) % 6, 6) for i in range(6)]); me.materials.append(ASH); fl.append(me)
for i in range(260):
    o = D.objects.new('灰_%d' % i, fl[i % 4]); COL.objects.link(o); s_ = rnd.choice((.0006, .0008, .0011, .0015)); o.scale = (s_,)*3; a = rnd.random()*6.283; z0 = rnd.uniform(.05, 2.15); R = .95*math.sqrt(rnd.random())*(.35+.65*(1-z0/2.4)); sp = rnd.uniform(.02, .06); q = rnd.random()*50; e0 = [rnd.random()*6 for _ in range(3)]; w_ = [rnd.uniform(-1.6, 1.6) for _ in range(3)]
    def pos(t): return Vector((C.x+R*math.cos(a)+.10*noise.noise((t*.35, q, 0)), C.y+R*math.sin(a)+.10*noise.noise((t*.35, q, 9)), .03+z0-sp*t+.05*noise.noise((t*.5, q, 4))))
    K.bake(o, 'location', pos, 0, 7.6, 12); K.bake(o, 'rotation_euler', lambda t: tuple(e+x*t for e, x in zip(e0, w_)), 0, 7.6, 38)
    if min((pos(t/10)-cam_at(t/10)).length for t in range(76)) < .30: o.hide_render = True

key = K.light('SPOT', pol(-80, 1.25, 1.42), 75, (1, .80, .55), .03, (.37, .24, .66), 'coat_key', 40); key.data.spot_blend = .6
for f in range(0, 229): key.data.energy = 75*(1+.03*noise.noise(Vector((f*.31, 2, 7))))*hum((f-1)/30); key.data.keyframe_insert('energy', frame=f)
k = K.light('AREA', pol(150, .95, 1.55), 1.6, (.60, .76, 1), .12, (.35, .15, .80), 'coat_rim'); k.visible_glossy = False
k = K.light('AREA', pol(20, 2.3, 1.2), .22, (1, .74, .48), .5, tuple(b), 'coat_front')

me = D.meshes.new('远处灯管'); me.from_pydata([(-1.1, -.75, 0), (1.1, -.75, 0), (1.1, .75, 0), (-1.1, .75, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new().data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); lamp = D.objects.new('远处灯管', me); COL.objects.link(lamp)
m = D.materials.new('LOOK_lamp'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; tc = N('ShaderNodeUVMap'); xy = N('ShaderNodeSeparateXYZ'); L(tc.outputs[0], xy.inputs[0])
def bell(x, w, pw):
    a = N('ShaderNodeMath'); a.operation = 'SUBTRACT'; L(x, a.inputs[0]); a.inputs[1].default_value = .5; c = N('ShaderNodeMath'); c.operation = 'ABSOLUTE'; L(a.outputs[0], c.inputs[0]); r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; L(c.outputs[0], r.inputs[0]); r.inputs[1].default_value = w; r.inputs[2].default_value = 0; q = N('ShaderNodeMath'); q.operation = 'POWER'; L(r.outputs[0], q.inputs[0]); q.inputs[1].default_value = pw; return q.outputs[0]
q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; hx = N('ShaderNodeMath'); hx.operation = 'MULTIPLY_ADD'; L(bell(xy.outputs[0], .5, 1.3), hx.inputs[0]); hx.inputs[1].default_value = .035; L(bell(xy.outputs[0], .042, 1.6), hx.inputs[2]); L(hx.outputs[0], q.inputs[0]); L(bell(xy.outputs[1], .5, .9), q.inputs[1]); st = N('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = 7; L(q.outputs[0], st.inputs[0]); e = N('ShaderNodeEmission'); e.inputs[0].default_value = (.60, .76, 1, 1); L(st.outputs[0], e.inputs[1]); out = N('ShaderNodeOutputMaterial'); L(e.outputs[0], out.inputs[0]); me.materials.append(m)
lamp.location = (-.87, -1.08, .66); lamp.rotation_euler = (Vector((h0.x, h0.y, .1))-lamp.location).to_track_quat('Z', 'Y').to_euler(); lamp.visible_camera = False; lamp.visible_shadow = False
for o in D.objects:
    if '灭火' in o.name: o.hide_render = True
look.wear(.6, skip=('coat_wool', 'coat_nap', 'coat_twist', 'coat_thread', 'coat_button', 'ash', 'smoke'))
f_ = lambda t: int(K.fr(t))
look.camera(cam, focus=[(1, top), (f_(.5), top), (f_(1.0), B[0]), (f_(1.9), B[2]), (f_(2.6), B[3]), (f_(3.3), pk+Vector((0, 0, -.03))), (f_(4.3), pk+Vector((0, 0, -.05))), (f_(4.8), h0), (f_(5.2), h0), (f_(5.8), Vector((h0.x, h0.y, .01))), (225, Vector((h0.x, h0.y, .01)))], depth=.05, frames=(1, 225))
look.lowkey(key=['coat_'], fill=.10)

for (h, t), (tl, o) in zip(DR, land): K.sound(tl, '一滴雪水落进地上的小水洼，很轻的“嗒”', o, .7 if h != 2 else .5)
K.sound(0, '日光灯镇流器的嗡嗡声，铺满整镜，5.4 秒以后更清楚', D.objects['灯架_3'], .5); K.sound(0, '老咖啡机锅炉的闷响，很远', None, .25)
K.sound(3.75, '湿呢子衣角颤了一下，布料轻轻摩擦', X['coat'], .5); K.sound(3.86, '空钥匙圈和短链子碰了一声，很细', X['ring'], .6); K.sound(4.1, '钥匙圈又晃了两下，停住', X['ring'], .3)
K.sound(5.8, '灯管跳了一下，嗡声断一拍又接上', D.objects['灯架_3'], .7); K.sound(5.98, '灯管又轻跳一下', D.objects['灯架_3'], .4); K.sound(6.8, '没有人笑，也没有人动；全屋只剩嗡嗡声', None, .3)
K.finish()
