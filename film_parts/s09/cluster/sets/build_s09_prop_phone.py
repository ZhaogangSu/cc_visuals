"""render script"""
import sys, os, math, random, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DL = '/opt/work/dl_phone'; TX = DL + '/tex'
FONTS = os.path.join(HERE, '..', 'fonts')

AX, AZ = 46.0, 9.2
KEYS = {}
for i, (d, t) in enumerate((('1', ''), ('2', 'ABC'), ('3', 'DEF'), ('4', 'GHI'), ('5', 'JKL'), ('6', 'MNO'), ('7', 'PQRS'), ('8', 'TUV'), ('9', 'WXYZ'), ('STAR', ''), ('0', '+'), ('POUND', ''))):
    KEYS[d] = ((i % 3-1)*14.6, .2-10.5*(i//3)-(.7 if i % 3 != 1 else 0)*-1, 13.4, 8.8, 2.2, {'STAR': '*', 'POUND': '#'}.get(d, d), t)
KEYS['SOFTL'] = (-15.6, 26.8, 11.6, 6.6, 2.4, '-', ''); KEYS['SOFTR'] = (15.6, 26.8, 11.6, 6.6, 2.4, '-', '')
KEYS['SEND'] = (-15.6, 15.6, 11.6, 9.6, 2.6, 'call', ''); KEYS['END'] = (15.6, 15.6, 11.6, 9.6, 2.6, 'end', '')
NAV = (0, 20.6, 17.0, 17.6, 5.2); OKK = (0, 20.6, 8.0, 8.0, 3.2)
FP = (-22.4, 22.4, -46.2, 35.2, 6.5, 3.0)
LENS = (-21.6, 21.6, 25.5, 86.5, 3.2)
LCD = (0, 57.0, 35.2, 44.0); NX, NY = 176, 220
CW, CH, TX0, TY0 = 17, 27, 45, 150
LEG = (-23, 23, -38, 32, 36)
MB = (-27, 27, -54, 54, 20)
ML = (-27, 27, 0, 100, 20)

def paint():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    from scipy import ndimage as nd
    os.makedirs(TX, exist_ok=True); R = np.random.RandomState(604)
    F = lambda n, s: ImageFont.truetype(os.path.join(FONTS, n), s); B_, R_ = 'NotoSansSC-Bold.otf', 'NotoSansSC-Regular.otf'
    def noise(h, w, s, seed, oct=4):
        r = np.random.RandomState(seed); o = np.zeros((h, w)); a = 1; t = 0
        for k in range(oct):
            q = max(1.0, s/2**k); g = r.rand(int(h/q)+4, int(w/q)+4); y, x = np.mgrid[0:h, 0:w]/q; o += a*nd.map_coordinates(g, [y+.5, x+.5], order=1); t += a; a *= .55
        return o/t
    ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
    save = lambda a, n, **k: Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8)).save(f'{TX}/{n}', **k)

    y, x = np.mgrid[0:NY, 0:NX]; v = y/NY; c0, c1 = np.array([178, 208, 222.]), np.array([128, 170, 200.]); bg = c0*(1-v[..., None])+c1*v[..., None]
    q = np.array([8, 4, 8.]); bg = np.floor(bg/q)*q; INK = np.array([16, 24, 48.])
    def text(s, cx, top, size, font=B_, gap=0):
        f = F(font, size); w = sum(round(f.getlength(c))+gap for c in s)-gap; X = round(cx-w/2)
        for c in s:
            m = Image.new('L', (NX, NY)); ImageDraw.Draw(m).text((X, top-f.getbbox('1')[1]), c, font=f, fill=255); bg[np.asarray(m) > 118] = INK; X += round(f.getlength(c))+gap
    text('11:51', 71, 40, 41, gap=1); text('PM', 150, 57, 17, gap=1); text('CONNECTED', 88, 112, 20, gap=1)
    bg[19] = INK; bg[92:93, 12:164] = INK*.6+c0*.4; bg[199] = INK
    for i in range(5):
        a, b = 5+5*i, 3+2*i+1
        if i < 4: bg[16-b:16, a:a+3] = INK
        else: bg[15:16, a:a+3] = INK
    bg[5:16, 148:168] = INK; bg[6:15, 149:167] = c0; bg[8:13, 168:170] = INK
    for i in range(2): bg[7:14, 150+6*i:155+6*i] = INK
    bg = np.floor(np.clip(bg, 0, 255)/q)*q; Image.fromarray(bg.astype(np.uint8)).save(TX+'/lcd.png')
    dg = np.zeros((CH, CW*11)); f = F(B_, 32); t0 = f.getbbox('0')
    for i, c in enumerate('0123456789:'):
        m = Image.new('L', (CW, CH)); b = f.getbbox(c); ImageDraw.Draw(m).text((round((CW-b[2]-b[0])/2), 2-t0[1]), c, font=f, fill=255); dg[:, i*CW:(i+1)*CW] = np.asarray(m) > 118
    save(dg, 'digits.png')

    h, w = 330, 264; y, x = np.mgrid[0:h, 0:w]; u, v = x/w, 1-y/h
    b = .60+.13*(1-v)+sum(.24*np.exp(-((u-c)/.075)**2-(v/.085)**2) for c in (.18, .5, .82)); b -= .17*np.exp(-(((u-.5)/.36)**2+((v-1)/.10)**2)*.7)+.16*(np.abs(u-.5)*2)**5
    b += .20*np.exp(-u/.018)*ss(.55, .95, v)+.09*np.exp(-(((u-.70)/.07)**2+((v-.36)/.05)**2)); b *= .93+.14*noise(h, w, 40, 1, 3); save(b, 'backlight.png')

    p = 32; x0, x1, y0, y1, _ = LENS; w, h = int((x1-x0)*p), int((y1-y0)*p); yy, xx = np.mgrid[0:h, 0:w]/p
    g = np.asarray(Image.open(DL+'/Fingerprints002/Fingerprints002_2K-JPG_Opacity.jpg').convert('L').resize((h, h)))[:, :w]/255*.34
    def finger(cx, cy, rot, rx, ry, st, seed, smear=0):
        X, Y = xx-cx, yy-cy; c, s = math.cos(rot), math.sin(rot); X, Y = X*c+Y*s, -X*s+Y*c; n1 = noise(h, w, 90, seed, 3)-.5; n2 = noise(h, w, 22, seed+1, 4)
        r = np.sqrt((X/rx)**2+(Y/ry)**2)+n1*.35; pad = ss(1.02, .72, r); rr = np.sqrt((X*1.15)**2+(Y*.8+1.5)**2)+n1*2.6+.05*X*Y/3
        rid = ss(.30, .62, .5+.5*np.sin(rr*2*math.pi/.47)); k = pad*(.30+.70*rid)*ss(.28, .60, n2)*st
        if smear: k = nd.gaussian_filter1d(k, smear*p, axis=0)*1.4
        return k
    g = np.maximum.reduce([g, finger(31, 40, -.5, 7.2, 9.6, .95, 11), finger(12.5, 17, .35, 7, 9, .75, 21), finger(24, 24, .1, 8, 10, .55, 31, 2.2), finger(39, 9, -.8, 6.5, 8.5, .8, 41)])
    g += .25*nd.gaussian_filter1d(noise(h, w, 9, 51, 3), 60, axis=1)*ss(.45, .7, noise(h, w, 300, 52, 2))
    S1 = np.asarray(Image.open(DL+'/Scratches005/Scratches005_2K-JPG_Opacity.jpg').convert('L'))/255; sc = np.maximum(S1[:h, :w]*.7, np.rot90(S1)[:h, 300:300+w][:, :w]*.8)
    im = Image.new('L', (w*2, h*2)); d = ImageDraw.Draw(im)
    for i in range(46):
        a = R.normal(1.2, .45); L = R.uniform(2, 17)*p*2; cx, cy = R.rand()*w*2, R.rand()*h*2; k = R.uniform(-.12, .12); P_ = [(cx+math.cos(a+k*t)*L*t, cy+math.sin(a+k*t)*L*t) for t in np.linspace(0, 1, 9)]; d.line(P_, fill=int(R.uniform(60, 230)), width=1 if R.rand() < .8 else 3)
    sc = np.maximum(sc, np.asarray(im.resize((w, h), Image.LANCZOS))/255)
    e = np.minimum(np.minimum(xx, w/p-xx), np.minimum(yy, h/p-yy)); du = np.exp(-e/.55)*ss(.35, .7, noise(h, w, 14, 61))*.9
    im = Image.new('L', (w*2, h*2)); d = ImageDraw.Draw(im)
    for i in range(420):
        cx, cy = R.rand(2)*[w*2, h*2]; r = R.exponential(1.3)+.7; d.ellipse((cx-r, cy-r*R.uniform(.5, 1), cx+r, cy+r), fill=int(R.uniform(90, 255)))
    for i in range(9):
        cx, cy, a = R.rand()*w*2, R.rand()*h*2, R.rand()*6.3; P_ = []
        for t in range(26): P_.append((cx, cy)); a += R.normal(0, .22); cx += math.cos(a)*5; cy += math.sin(a)*5
        d.line(P_, fill=210, width=2)
    du = np.maximum(du, np.asarray(im.resize((w, h), Image.LANCZOS))/255); save(np.dstack([g, sc, du]), 'lens.jpg', quality=90)

    x0, x1, y0, y1, p = LEG; w, h = (x1-x0)*p, (y1-y0)*p; ink = Image.new('L', (w, h)); d = ImageDraw.Draw(ink); wear = np.zeros((h, w)); Y, X = np.mgrid[0:h, 0:w]/p; X = X+x0; Y = y1-Y
    P = lambda a, b: ((a-x0)*p, (y1-b)*p)
    rub = {'5': 1.0, 'SEND': .95, '2': .55, '8': .55, '0': .5, '6': .45, 'END': .6, '1': .5, 'POUND': .08, 'STAR': .10, '7': .2, '9': .25, '4': .4, '3': .3, 'SOFTL': .5, 'SOFTR': .25}
    hs = Image.new('L', (600, 600)); q = ImageDraw.Draw(hs); q.arc((40, 180, 560, 760), 210, 330, fill=255, width=88); q.rounded_rectangle((40, 270, 185, 395), 34, fill=255); q.rounded_rectangle((415, 270, 560, 395), 34, fill=255)
    for n, (cx, cy, kw, kh, r, t, t2) in KEYS.items():
        X0, Y0 = P(cx, cy)
        if t in ('call', 'end'):
            g_ = hs.rotate(0 if t == 'end' else 132, resample=Image.BICUBIC).resize((int(5.6*p),)*2, Image.LANCZOS); b = g_.getbbox(); g_ = g_.crop(b); ink.paste(g_, (int(X0-g_.width/2), int(Y0-g_.height/2)))
        elif t == '-': d.rounded_rectangle((X0-1.5*p, Y0-.32*p, X0+1.5*p, Y0+.32*p), 9, fill=255)
        else:
            f = F(R_ if t not in '*' else B_, int((5.1 if t != '*' else 8)*p)); b = d.textbbox((0, 0), t, font=f); dx = -2.6*p if t2 else 0; d.text((X0+dx-(b[0]+b[2])/2, Y0-(b[1]+b[3])/2), t, font=f, fill=255)
            if t2: f = F(R_, int(2.5*p)); b = d.textbbox((0, 0), t2, font=f); d.text((X0+2.6*p-(b[0]+b[2])/2, Y0+.55*p-(b[1]+b[3])/2), t2, font=f, fill=255)
        rr = np.sqrt(((X-cx-.5)/(kw*.42))**2+((Y-cy+.3)/(kh*.46))**2); wear = np.maximum(wear, rub[n]*np.exp(-rr**2*.9))
    ink = np.asarray(ink)/255.; n1 = noise(h, w, 40, 71, 5); n2 = np.asarray(Image.fromarray((S1*255).astype(np.uint8)).resize((w, w)))/255; n2 = np.vstack([n2, n2])[:h]
    keep = ss(-.10, .10, .60+(n1-.5)*1.7-wear*1.05)*(1-.8*ss(.25, .6, n2)); keep *= .72+.28*noise(h, w, 9, 72)
    du = ss(.56, .8, noise(h, w, 16, 73, 5))*(1-ss(.1, .4, wear)); save(np.dstack([ink*keep, np.maximum(wear, 0), du]), 'keys.jpg', quality=92)

    def mp(M, shapes, slots, seed, hot):
        x0, x1, y0, y1, p = M; w, h = (x1-x0)*p, (y1-y0)*p; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); T = lambda a, b: ((a-x0)*p, (y1-b)*p)
        for (a0, a1, b0, b1, r) in shapes: d.rounded_rectangle((*T(a0, b1), *T(a1, b0)), r*p, outline=255, width=3)
        for (cx, cy, r) in slots: d.ellipse((*T(cx-r, cy+r), *T(cx+r, cy-r)), outline=255, width=2)
        D = nd.distance_transform_edt(np.asarray(im) < 100)/p; n1, n2 = noise(h, w, 34, seed, 5), noise(h, w, 9, seed+1, 4)
        dust = np.exp(-D/.42)*ss(.30, .62, n1)+.55*np.exp(-D/1.3)*ss(.5, .8, n2)+.5*ss(.66, .86, n2)*ss(.5, .7, n1)
        im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
        for i in range(700): cx, cy = R.rand(2)*[w, h]; r = R.exponential(.7)+.3; d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=int(R.uniform(60, 230)))
        dust = np.maximum(dust, np.asarray(im)/255); Y, X = np.mgrid[0:h, 0:w]/p; X = X+x0; Y = y1-Y
        g = np.asarray(Image.open(DL+'/Fingerprints002/Fingerprints002_2K-JPG_Opacity.jpg').convert('L').resize((h, h)))[:, :w]/255
        pol = sum(k*np.exp(-((X-a)/sx)**2-((Y-b)/sy)**2) for a, b, sx, sy, k in hot); save(np.dstack([np.exp(-D/.22)*ss(.42, .72, n1)*.8+pol*.5, dust, np.clip(g*.75+pol*.6, 0, 1)]), f'map{seed}.jpg', quality=91)
    ks = [(c-a/2-.3, c+a/2+.3, e-b/2-.3, e+b/2+.3, r) for c, e, a, b, r, *_ in list(KEYS.values())+[NAV]]
    mp(MB, ks+[(FP[0], FP[1], FP[2], FP[3], 6)], [(9, -42.5, .6)], 81, [(-24, -20, 3, 22, 1), (24, -15, 3, 20, 1), (0, -49, 14, 4, .8)])
    mp(ML, [LENS], [(-20, 14, 2.2), (20, 14, 2.2), (-19.5, 93, 1.7), (19.5, 93, 1.7)], 91, [(0, 97, 16, 5, 1), (-24, 80, 3, 14, .8), (24, 60, 3, 22, .8), (0, 90, 10, 3, .5)])

    dot = 8; w, h = 57*dot, 100*dot; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    def ln(s, y, size, bold=False, cx=None, adv=None):
        f = F(B_ if bold else R_, size); adv = adv or size*.56; x = 28 if cx is None else cx-adv*len(s)/2
        for c in s: d.text((x+adv/2-d.textlength(c, font=f)/2, y), c, font=f, fill=255); x += adv
    for i, s in enumerate(('FLIP PHONE              1', '  BLACK', '  PREPAID', '  TALK + TEXT', 'NO INTERNET')): ln(s, 120+34*i, 27, adv=15.6)
    ln('-'*29, 306, 24, cx=w/2, adv=13.5); ln('PAID CASH', 350, 46, True, w/2, 32); ln('-'*29, 420, 24, cx=w/2, adv=13.5); ln('THANK YOU', 470, 28, cx=w/2, adv=20)
    a = (np.asarray(im) > 110).astype(float); a = a*(1-.35*(np.random.RandomState(5).rand(h, w) > .8)); a *= np.where(np.arange(w) % 113 == 57, .15, 1)
    a = np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((w*3, h*3), Image.NEAREST).filter(ImageFilter.GaussianBlur(1.1)))/255; H, W_ = a.shape; n1 = noise(H, W_, 420, 101, 4); n2 = noise(H, W_, 60, 102, 5)
    fade = ss(.30, .74, n1*.75+n2*.25)*.62+.06; paper = np.array([.80, .765, .69])*(1-.13*ss(.45, .8, noise(H, W_, 700, 103, 4)))[..., None]*(.97+.06*noise(H, W_, 4, 104, 3))[..., None]
    X = np.arange(W_)/W_; paper *= (1-.10*np.exp(-np.minimum(X, 1-X)/.03))[None, :, None]; st = ss(.70, .78, noise(H, W_, 260, 105, 3))[..., None]; paper = paper*(1-st*np.array([.10, .16, .28]))
    k = (a*fade)[..., None]; save(paper*(1-k)+np.array([.24, .20, .25])*k, 'receipt.jpg', quality=92)
    pa = Image.open(DL+'/Paper005/Paper005_2K-JPG_NormalGL.jpg').resize((1024, 1024), Image.LANCZOS).save(TX+'/paper_n.jpg', quality=90)
    Image.fromarray((S1[:1024, :1024]*255).astype(np.uint8)).save(TX+'/scratch.jpg', quality=88)

try: import bpy
except ImportError: paint(); sys.exit()

subprocess.run(['/opt/venv/bin/python', os.path.abspath(__file__)], check=True)
from mathutils import Vector, noise as mn
for db in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    for q in list(db): db.remove(q)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
D = bpy.data; C = D.collections.new('S09_phone'); bpy.context.scene.collection.children.link(C); PRE = 'S09_phone_'; rnd = random.Random(604); MM = .001
def empty(n, parent=None, loc=(0, 0, 0)): o = D.objects.new(PRE+n, None); o.empty_display_size = .01; C.objects.link(o); o.parent = parent; o.location = loc; return o
ROOT = empty('ROOT'); LID = empty('LID', ROOT, (0, AX*MM, AZ*MM)); LID.rotation_euler = (math.radians(-158), 0, 0)
for k, v, mx, ds in (('glow', 1.0, 4.0, '屏幕亮度，1=正常通话'), ('call_seconds', 64.0, 5999.0, '通话秒数，64=01:04'), ('key_glow', 1.0, 6.0, '键盘背光，1=微弱')):
    ROOT[k] = v; ROOT.id_properties_ui(k).update(min=0, max=mx, soft_min=0, soft_max=mx, description=ds); ROOT.property_overridable_library_set(f'["{k}"]', True)

class V:
    def __init__(s, g, o): s.g, s.o = g, o
    def m(s, op, *a, clamp=False):
        n = s.g.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((s,)+a):
            if isinstance(x, V): s.g.links.new(x.o, n.inputs[i])
            else: n.inputs[i].default_value = x
        return V(s.g, n.outputs[0])
    __add__ = __radd__ = lambda s, b: s.m('ADD', b)
    __mul__ = __rmul__ = lambda s, b: s.m('MULTIPLY', b)
    __sub__ = lambda s, b: s.m('SUBTRACT', b)
    __truediv__ = lambda s, b: s.m('DIVIDE', b)
    def __rsub__(s, b): return (s*-1.0)+b
    def __pow__(s, b): return s.m('POWER', b)
    fl = lambda s: s.m('FLOOR'); fr = lambda s: s.m('FRACT'); lt = lambda s, b: s.m('LESS_THAN', b); gt = lambda s, b: s.m('GREATER_THAN', b); mx = lambda s, b: s.m('MAXIMUM', b); mn = lambda s, b: s.m('MINIMUM', b); ab = lambda s: s.m('ABSOLUTE'); cl = lambda s: s.m('ADD', 0.0, clamp=True)
    def ss(s, a, b):
        n = s.g.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.g.links.new(s.o, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b
        if a > b: n.inputs[1].default_value, n.inputs[2].default_value, n.inputs[3].default_value, n.inputs[4].default_value = b, a, 1, 0
        return V(s.g, n.outputs[0])
class G:
    def __init__(s, name):
        s.mat = D.materials.new(PRE+name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.nodes, s.links = s.t.nodes, s.t.links; s.nodes.clear(); s.out = s.n('OutputMaterial')
    def n(s, t, **k):
        q = s.nodes.new('ShaderNode'+t)
        for a, b in k.items(): setattr(q, a, b)
        return q
    def set(s, sock, x):
        if isinstance(x, V): x = x.o
        if hasattr(x, 'links'): s.links.new(x, sock)
        else: sock.default_value = x
    def attr(s, name, typ='GEOMETRY'): q = s.n('Attribute', attribute_type=typ, attribute_name=name); return V(s.t, q.outputs['Fac'])
    def sep(s, c, xyz=False):
        q = s.n('SeparateXYZ' if xyz else 'SeparateColor'); s.set(q.inputs[0], c); return [V(s.t, o) for o in q.outputs]
    def comb(s, *a, xyz=False):
        q = s.n('CombineXYZ' if xyz else 'CombineColor')
        for i, x in enumerate(a): s.set(q.inputs[i], x)
        return q.outputs[0]
    def mix(s, f, a, b):
        q = s.n('Mix', data_type='RGBA'); s.set(q.inputs[0], f); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]
    def img(s, f, vec=None, interp='Linear', cs='Non-Color', box=False, ext='REPEAT'):
        q = s.n('TexImage', interpolation=interp, extension=ext); I = D.images.load(f'{TX}/{f}', check_existing=True); I.colorspace_settings.name = cs; q.image = I
        if not I.packed_file: I.pack()
        if box: q.projection = 'BOX'; q.projection_blend = .3
        if vec is not None: s.set(q.inputs[0], vec)
        return q.outputs[0]
    def uv(s, name): q = s.n('UVMap'); q.uv_map = name; return q.outputs[0]
    def mm(s, k=1.0): q = s.n('TexCoord'); m = s.n('VectorMath', operation='SCALE'); s.links.new(q.outputs['Object'], m.inputs[0]); m.inputs[3].default_value = 1000*k; return m.outputs[0]
    def noise(s, vec, scale, det=3, rough=.55): q = s.n('TexNoise'); s.set(q.inputs['Vector'], vec); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = rough; return V(s.t, q.outputs[0])
    def bump(s, h, dist, nrm=None):
        q = s.n('Bump'); q.inputs['Distance'].default_value = dist*MM; s.set(q.inputs['Height'], h); q.inputs['Strength'].default_value = 1
        if nrm is not None: s.set(q.inputs['Normal'], nrm)
        return q.outputs[0]
    def P(s, **k):
        q = s.n('BsdfPrincipled')
        for a, b in k.items(): s.set(q.inputs[a.replace('_', ' ')], b)
        return q.outputs[0]
    def end(s, sh): s.links.new(sh, s.out.inputs[0]); return s.mat
c4 = lambda *a: (*a, 1.0)

def shell_mat(name, mapf, base=(.0125, .0125, .0135), rough=.50, grain=1.0):
    g = G(name); mm = g.mm(); e, sm = g.attr('edge'), g.attr('seam'); r, d, o = g.sep(g.img(mapf, g.uv('map'))) if mapf else (g.attr('zero'),)*3
    geo = g.n('NewGeometry'); vt = g.n('VectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); g.links.new(geo.outputs['Normal'], vt.inputs[0]); up = g.sep(vt.outputs[0], True)[2].ss(.55, .9)
    r, d, o = r*up, d*up, o*up; n1, n2, n3 = g.noise(mm, .55, 6), g.noise(mm, 2.6, 5, .65), g.noise(mm, .12, 3); scr = g.sep(g.img('scratch.jpg', g.mm(.021), box=True))[0]
    e = e.mx(r*.8); chip = (e*1.02+(n1-.5)*1.15+(n2-.5)*.75).ss(.92, 1.06); pol = (e*1.1+(n1-.5)*.5).ss(.25, .9)
    s_ = (scr*(n3*1.6)).ss(.22, .75); dust = ((sm*(.55+n1)).ss(.42, .95)*n2.ss(.30, .62)).mx(d*.85).cl()*.80
    dust = dust.mx((n2*n1*4.0).ss(1.55, 2.3)*.16)
    col = g.mix((chip*.85).cl(), g.mix(pol*.5, c4(*base), c4(.021, .021, .022)), c4(.20, .195, .185)); col = g.mix(s_*.45, col, c4(.085, .083, .08)); col = g.mix(dust, col, c4(.19, .17, .145))
    ro = (rough+(n1-.5)*.14-pol*.20-o*.13+chip*.16+s_*.05); ro = ro+dust*(.92-ro)
    hgt = g.noise(mm, 6.5, 2, .6)*grain*(1.0-pol*.75)+s_*-.35-chip*1.6+(n2*.8)*dust
    return g.end(g.P(Base_Color=col, Roughness=ro.cl(), IOR=1.49, Normal=g.bump(hgt, .011)))
M_BASE = shell_mat('PLASTIC_BASE', 'map81.jpg'); M_LID = shell_mat('PLASTIC_LID', 'map91.jpg'); M_FACE = shell_mat('PLASTIC_KEYPLATE', 'map81.jpg', (.010, .010, .011), .36, .35)
M_RUB = shell_mat('RUBBER', None, (.016, .0155, .015), .72, .7)

def key_mat():
    g = G('KEY'); u = g.uv('map'); ink, w, du = g.sep(g.img('keys.jpg', u)); mm = g.mm(); n1, n2 = g.noise(mm, 1.1, 5), g.noise(mm, 5, 3); e = g.attr('edge'); gl = g.attr('key_glow', 'OBJECT'); sd = g.attr('seam')
    tint = g.n('Attribute', attribute_type='OBJECT', attribute_name='ink').outputs['Color']; led = g.attr('led', 'OBJECT')
    dust = ((sd*(.5+n1)).ss(.4, .95)*n2.ss(.3, .6)).mx(du*.35).cl(); chip = (e+(n1-.5)*1.3+w*.25).ss(1.0, 1.2)
    col = g.mix(w*.6, c4(.0115, .0115, .0125), c4(.019, .019, .020)); col = g.mix(chip*.6, col, c4(.13, .13, .125)); col = g.mix(ink, col, tint); col = g.mix(dust*.7, col, c4(.18, .16, .135))
    sc = g.sep(g.img('scratch.jpg', g.mm(.03), box=True))[0].ss(.15, .6); col = g.mix(sc*.22, col, c4(.09, .09, .088)); ro = (.46-w*.27+(n1-.5)*.12+sc*.16); ro = ro+dust*(.9-ro)
    return g.end(g.P(Base_Color=col, Roughness=ro.cl(), IOR=1.49, Emission_Color=tint, Emission_Strength=ink*gl*led*(.6+n1*.7)*.075, Normal=g.bump(n2*(1.0-w*.8)+ink*.7, .008)))
M_KEY = key_mat()

def bl_mat():
    g = G('KEYLIGHT'); x, y, z = g.sep(g.mm(), True); gl = g.attr('key_glow', 'OBJECT'); s = None
    for a, b in ((-9, 8), (9, 8), (-9, -17), (9, -17)):
        q = (((x-a)*(x-a)+(y-b)*(y-b))*-.012).m('EXPONENT'); s = q if s is None else s+q
    return g.end(g.P(Base_Color=c4(.5, .52, .55), Roughness=.6, Emission_Color=c4(.70, .85, 1), Emission_Strength=(s*.9+.10)*gl*.55))
M_BL = bl_mat()

def lcd_mat():
    g = G('LCD'); uv = g.uv('map'); U, V_, _ = g.sep(uv, True); u, v = U*float(NX), V_*float(NY); ix, fx, fy = u.fl(), u.fr(), v.fr(); iy = float(NY-1)-v.fl()
    base = g.sep(g.img('lcd.png', uv, 'Closest', 'sRGB'))
    sec = (g.attr('call_seconds', 'OBJECT')+.001).fl(); mi, se = (sec/60.0).fl(), sec.m('MODULO', 60.0)
    lx, ly = ix-float(TX0), iy-float(TY0); cell = (lx/float(CW)).fl(); ins = lx.gt(-.5)*lx.lt(CW*5-.5)*ly.gt(-.5)*ly.lt(CH-.5); is_ = lambda k: (cell-float(k)).ab().lt(.5)
    dg = is_(0)*(mi/10.0).fl().m('MODULO', 10.0)+is_(1)*mi.m('MODULO', 10.0)+is_(2)*10.0+is_(3)*(se/10.0).fl()+is_(4)*se.m('MODULO', 10.0)
    au = (dg*float(CW)+lx-cell*float(CW)+.5)/float(CW*11); av = (float(CH)-ly-.5)/float(CH); a = g.sep(g.img('digits.png', g.comb(au, av, 0.0, xyz=True), 'Closest'))[0]*ins
    base = [c*(1.0-a)+a*k for c, k in zip(base, (.005, .009, .03))]
    ge = g.n('NewGeometry'); vt = g.n('VectorTransform', vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT'); g.links.new(ge.outputs['Incoming'], vt.inputs[0]); vx, vy, vz = g.sep(vt.outputs[0], True)

    gam = (1.12-vy*.75).mx(.45); lift = .010+vy.mx(0.0)**2.0*.16+vx*vx*.045; side = vx.ab(); col = [(c.mx(0.0)**gam)*(1.0-lift)+lift*k for c, k in zip(base, (.62, .80, 1.0))]
    col = [col[0]*(1.0+side*.30+vy*.10), col[1]*(1.0+side*.16), col[2]*(1.0-side*.30-vy*.12)]
    s3 = fx*3.0; ic, sf = s3.fl(), s3.fr(); bar = sf.ss(.10, .20)*sf.ss(.92, .82); row = fy.ss(.03, .09)*fy.ss(.95, .89); notch = 1.0-(sf.lt(.56)*fy.lt(.27)*.88); cellm = bar*row*notch*(1.0/.20)
    cd = g.n('CameraData'); far = V(g.t, cd.outputs['View Distance']).ss(.7, 1.3); chan = [cellm*((ic-float(k)).ab().lt(.5)*.82+.18/3) for k in range(3)]; chan = [c*(1.0-far)+far for c in chan]
    bl = g.sep(g.img('backlight.png', uv, 'Cubic', ext='EXTEND'))[0]; amp = bl*g.attr('glow', 'OBJECT')*(vz.mx(0.0)**.8)*1.35
    e = g.comb(*[c*m*amp*k for c, m, k in zip(col, chan, (.86, .98, 1.12))])
    return g.end(g.P(Base_Color=c4(.012, .013, .016), Roughness=.22, Emission_Color=e, Emission_Strength=1.0))
M_LCD = lcd_mat()

def lens_mat(name, film=False):
    g = G(name); f, s, d = g.sep(g.img('lens.jpg', g.uv('map'))); mm = g.mm(); n1 = g.noise(mm, 1.4, 4); wob = g.noise(mm, .10, 2); L = g.attr('lift') if film else None
    if film: f = f; s = s*.9; d = d.mx((L.ss(.02, .30)*n1.ss(.35, .65)*.8).cl())
    else: f, s, d = f*.12, s*.25, d*.12
    nr = g.bump(wob*3.0+f*.05-s*.25, .03); fr = g.n('Fresnel'); fr.inputs[0].default_value = 1.46; g.links.new(nr, fr.inputs[1]); F_ = V(g.t, fr.outputs[0])
    if film: F_ = (F_+L.ss(.0, .10)*.055+g.attr('rim')*.10).cl()
    tr = g.n('BsdfTransparent'); tr.inputs[0].default_value = c4(.95, .955, .95) if film else c4(.93, .945, .95)
    rf = g.n('BsdfRefraction'); rf.inputs['IOR'].default_value = 1.03; g.set(rf.inputs['Roughness'], .55)
    gl = g.n('BsdfGlossy'); g.set(gl.inputs['Roughness'], (.045+f*.32+n1*.03).cl()); g.links.new(nr, gl.inputs['Normal'])
    du = g.P(Base_Color=c4(.40, .37, .33), Roughness=.9); tl = g.n('BsdfTranslucent'); tl.inputs[0].default_value = c4(.5, .5, .5); m0 = g.n('MixShader'); m0.inputs[0].default_value = .3; g.links.new(du, m0.inputs[1]); g.links.new(tl.outputs[0], m0.inputs[2])
    m1 = g.n('MixShader'); g.set(m1.inputs[0], (f*.24+s*.4).cl()); g.links.new(tr.outputs[0], m1.inputs[1]); g.links.new(rf.outputs[0], m1.inputs[2])
    m2 = g.n('MixShader'); g.set(m2.inputs[0], F_); g.links.new(m1.outputs[0], m2.inputs[1]); g.links.new(gl.outputs[0], m2.inputs[2])
    m3 = g.n('MixShader'); g.set(m3.inputs[0], (d*.80+f*.035+s*.16).cl()); g.links.new(m2.outputs[0], m3.inputs[1]); g.links.new(m0.outputs[0], m3.inputs[2]); return g.end(m3.outputs[0])
M_LENS, M_FILM = lens_mat('LENS'), lens_mat('FILM', True)
def flat(name, col, rough, **k): g = G(name); return g.end(g.P(Base_Color=c4(*col), Roughness=rough, **k))
M_BLACK = flat('BLACKPRINT', (.004, .004, .005), .35); M_HOLE = flat('HOLE', (.002, .002, .002), .9); M_CLOTH = flat('EARMESH', (.02, .02, .02), .8); M_CRUMB = flat('PAPERBITS', (.62, .58, .50), .9); M_LINT = flat('LINT', (.30, .29, .29), .9)
M_STEEL = flat('SCREW', (.30, .29, .28), .38, Metallic=1.0)

def rrect(x0, x1, y0, y1, r, r2=None, step=.35):
    """render script"""
    r2 = r if r2 is None else r2; return fillet([(x0, y0, r), (x1, y0, r), (x1, y1, r2), (x0, y1, r2)], step)
def fillet(poly, step=.35):
    P, N, K = [], [], []; n = len(poly); segs = []
    for i in range(n):
        a, b, c = (np.array(poly[j % n][:2], float) for j in (i-1, i, i+1)); r = poly[i][2]; d1, d2 = (b-a)/np.linalg.norm(b-a), (c-b)/np.linalg.norm(c-b); cr = d1[0]*d2[1]-d1[1]*d2[0]; th = math.acos(max(-1, min(1, d1@d2))); t = r*math.tan(th/2)
        s = 1 if cr > 0 else -1; n1 = np.array([d1[1], -d1[0]]); ctr = b-d1*t-n1*r*s; k = max(4, int(r*th/min(step, .12*max(r, .5)))); a0 = math.atan2(*(n1*s)[::-1])
        segs.append([(ctr+r*np.array([math.cos(a0+s*th*q/k), math.sin(a0+s*th*q/k)]), s*np.array([math.cos(a0+s*th*q/k), math.sin(a0+s*th*q/k)]), (1 if s > 0 else 0)) for q in range(k+1)])
    for i in range(n):
        for p, q, k in segs[i]: P.append(p); N.append(q); K.append(k)
        a, b = segs[i][-1], segs[(i+1) % n][0]; L = np.linalg.norm(b[0]-a[0]); m = int(L/step)
        for j in range(1, m): P.append(a[0]+(b[0]-a[0])*j/m); N.append(a[1]); K.append(0)
    K = np.array(K, float); w = np.hanning(15); w /= w.sum(); K = np.convolve(np.concatenate([K[-7:], K, K[:7]]), w, 'valid'); return np.array(P), np.array(N), K
def finish(name, V, F, mat, parent, attrs={}, uvm=None, origin=(0, 0, 0), flat_top=False, warp=None):
    V = np.array(V, float)
    uvs = V[:, :2].copy()
    if warp: V = warp(V)
    m = D.meshes.new(PRE+name); m.from_pydata(((V-np.array(origin))*MM).tolist(), [], F); m.update(); m.materials.append(mat); m.shade_smooth()
    if flat_top: m.polygons.foreach_set('use_smooth', [abs(p.normal.z) < .9995 for p in m.polygons])
    if uvm:
        M = uvm; q = m.uv_layers.new(name='map'); li = np.zeros(len(m.loops), int); m.loops.foreach_get('vertex_index', li); W = V if warp else uvs
        q.data.foreach_set('uv', np.column_stack([(W[li, 0]-M[0])/(M[1]-M[0]), (W[li, 1]-M[2])/(M[3]-M[2])]).ravel())
    for k, a in attrs.items(): m.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.array(a, float))
    o = D.objects.new(PRE+name, m); C.objects.link(o); o.parent = parent; o.location = [c*MM for c in origin]; return o
def loft(ol, rings, cap0=False, cap1=False, dome=None):
    """render script"""
    P, N, K = ol; n = len(P); V = []; E = []; S = []; F = []
    for z, ins, e, s in rings:
        q = P-N*ins; V += [(a[0], a[1], z) for a in q]; E += list(e*(.42+.58*K)); S += [s]*n
    if dome:
        q = P-N*rings[-1][1]; c = (q.max(0)+q.min(0))/2; z0 = rings[-1][0]
        for k in range(1, dome[1]): t = 1-k/dome[1]; V += [(*(c+(a-c)*t), z0+dome[0]*(1-t*t)) for a in q]; E += [0]*n; S += [0]*n
        V.append((*c, z0+dome[0])); E.append(0); S.append(0)
    R = len(rings)+(dome[1]-1 if dome else 0)
    for r in range(R-1):
        for i in range(n): j = (i+1) % n; F.append((r*n+i, r*n+j, r*n+n+j, r*n+n+i))
    if dome: F += [((R-1)*n+i, (R-1)*n+(i+1) % n, R*n) for i in range(n)]
    if cap0: F.append(tuple(range(n-1, -1, -1)))
    if cap1: F.append(tuple((R-1)*n+i for i in range(n)))
    return V, F, {'edge': E, 'seam': S}
def rnd_rings(z, ins, r, h, up=True, k=7, e=1.0):
    s = 1 if up else -1; return [(z+s*h*math.sin(t), ins+r*(1-math.cos(t)), e*(.35+.65*math.sin(2*t)), 0) for t in np.linspace(0, math.pi/2, k)]
def plate(name, loops, z, th, bev, mat, parent, uvm, warp=None):
    """render script"""
    c = D.curves.new('t', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = th/2-bev; c.bevel_depth = bev; c.bevel_resolution = 3; c.offset = -bev
    for P in loops:
        s = c.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u = True
        for q, p in zip(s.points, P): q.co = (p[0], p[1], 0, 1)
    o = D.objects.new('t', c); C.objects.link(o); bpy.context.view_layer.update(); m = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o)
    V = [(v.co.x, v.co.y, v.co.z+z-th/2) for v in m.vertices]; F = [tuple(p.vertices) for p in m.polygons]; D.meshes.remove(m); return finish(name, V, F, mat, parent, {}, uvm, flat_top=True, warp=warp)
def circle(x, y, r, n=40): return [(x+r*math.cos(t), y+r*math.sin(t)) for t in np.linspace(0, 2*math.pi, n, endpoint=False)]
def lathe_x(name, rings, mat, parent, cy, cz, uvm=None, n=96):
    V = []; E = []; S = []; F = []
    for x, r, e, s in rings:
        for i in range(n): t = 2*math.pi*i/n; V.append((x, cy+r*math.cos(t), cz+r*math.sin(t))); E.append(e); S.append(s)
    for k in range(len(rings)-1):
        for i in range(n): j = (i+1) % n; F.append((k*n+i, k*n+j, k*n+n+j, k*n+n+i))
    F += [tuple(range(n-1, -1, -1)), tuple((len(rings)-1)*n+i for i in range(n))]; return finish(name, V, F, mat, parent, {'edge': E, 'seam': S}, uvm)
def dent(V, spots):
    for p, r, d in spots:
        p = np.array(p); L = np.linalg.norm(V-p, axis=1); k = np.clip(1-L/r, 0, 1)
        for i in np.nonzero(k)[0]: V[i] += (np.array([0, 0, 4])-V[i])*np.array([1, .5, .3])/26*d*(k[i]**1.5)*(.7+.6*mn.noise(Vector(V[i]*1.7)))
    return V
def bow_b(V): V = V.copy(); k = np.clip((-V[:, 1]-28)/22, 0, 1); V[:, 1] -= 1.5*k*k*(1-(V[:, 0]/27)**2); return V
def warp_b(V): return dent(bow_b(V), [((-24.5, -50, 8.8), 2.6, .55), ((25.8, -44, 1), 2.0, .5), ((25.9, 12, 9), 1.4, .30), ((-25.9, 31, 8.9), 1.1, .3)])
def warp_l(V):
    V = V.copy(); k = np.clip((V[:, 1]-74)/22, 0, 1); V[:, 1] += 1.5*k*k*(1-(V[:, 0]/27)**2)
    for p, r, d in (((24.3, 95.5, -.6), 2.6, .6), ((-25.8, 88, -8), 2.4, .55), ((-25.9, 52, -.6), 1.3, .35), ((8, 98.4, -.5), 1.2, .3)):
        L = np.linalg.norm(V-np.array(p), axis=1); q = np.clip(1-L/r, 0, 1)
        for i in np.nonzero(q)[0]: V[i] += (np.array([0, 57, -4.5])-V[i])/np.array([26, 42, 30])*d*q[i]**1.5*(.7+.6*mn.noise(Vector(V[i]*1.7)))
    return V

OB = fillet([(-26, -51, 9.5), (26, -51, 9.5), (26, 52.2, 3.2), (13.5, 52.2, 1.2), (13.5, 40.1, 1.0), (-13.5, 40.1, 1.0), (-13.5, 52.2, 1.2), (-26, 52.2, 3.2)])
bot = [(z, i, e, s) for z, i, e, s in rnd_rings(1.9, .25, 1.9, 1.9, False, 9)][::-1]
V_, F_, A_ = loft(OB, bot+[(3.5, .08, 0, 0), (5.3, .02, .1, .1), (5.5, .03, .75, .6), (5.58, .16, .3, 1), (5.62, .34, 0, 1), (5.75, .34, 0, 1)], cap0=True); finish('BASE_SHELL', V_, F_, M_BASE, ROOT, A_, MB, warp=warp_b)
V_, F_, A_ = loft(OB, [(5.70, .34, 0, 1), (5.80, .34, 0, 1), (5.84, .14, .3, 1), (5.92, 0, .75, .5), (6.15, 0, .1, .1), (7.0, 0, 0, 0)]+rnd_rings(7.9, 0, 1.3, 1.3)+[(9.2, 1.5, .1, 0)]); finish('BASE_RIM', V_, F_, M_BASE, ROOT, A_, MB, warp=warp_b)
P_, N_, _ = OB; fp_o = rrect(*FP[:4], FP[4], FP[5]); plate('BASE_DECK', [P_-N_*1.45, fp_o[0]+fp_o[1]*.16], 9.198, 1.0, .10, M_BASE, ROOT, MB, warp_b)
hole = lambda k, g=.28: (lambda q: q[0]+q[1]*g)(rrect(k[0]-k[2]/2, k[0]+k[2]/2, k[1]-k[3]/2, k[1]+k[3]/2, k[4], step=.3))
plate('KEYPLATE', [fp_o[0]]+[hole(k) for k in list(KEYS.values())+[NAV]]+[circle(9, -42.5, .55, 28)], 8.62, 1.1, .16, M_FACE, ROOT, MB, bow_b)
q = rrect(-21.8, 21.8, -45, 34.5, 5); finish('KEYLIGHT', [(*p, 6.9) for p in q[0]], [tuple(range(len(q[0])))], M_BL, ROOT)
q = circle(9, -42.5, 1.2); finish('MIC_HOLE', [(*p, 7.3) for p in q], [tuple(range(len(q)))], M_HOLE, ROOT, warp=bow_b)
def key(n, k, h, dome, holes=False):
    ol = rrect(k[0]-k[2]/2, k[0]+k[2]/2, k[1]-k[3]/2, k[1]+k[3]/2, k[4], step=.3); r = .55
    V, F, A = loft(ol, [(7.0, .10, 0, 1), (8.1, .05, 0, 1), (8.45, 0, 0, .8), (8.65+h-r, 0, .1, .15)]+rnd_rings(8.65+h-r, 0, r, r, k=7, e=.8), dome=(dome, 9)); V = np.array(V)
    a = [rnd.uniform(-.006, .006) for _ in range(2)]; V[:, 2] += (V[:, 0]-k[0])*a[0]+(V[:, 1]-k[1])*a[1]+rnd.uniform(-.05, .05)
    if n == '5': V[:, 2] -= .10*np.exp(-((V[:, 0]-k[0])**2+(V[:, 1]-k[1])**2)/14)*(V[:, 2] > 8.9)
    o = finish('KEY_'+n, V, F, M_KEY, ROOT, A, LEG[:4], (k[0], k[1], 8.6)); o['ink'] = {'SEND': (.10, .42, .13), 'END': (.52, .05, .035)}.get(n, (.56, .58, .58)); o['led'] = rnd.uniform(.55, 1.15); return o
KO = [key(n, k, .62, .22) for n, k in KEYS.items()]
def nav():
    ol = rrect(NAV[0]-NAV[2]/2, NAV[0]+NAV[2]/2, NAV[1]-NAV[3]/2, NAV[1]+NAV[3]/2, NAV[4], step=.3); n = len(ol[0]); c = np.array(NAV[:2]); rings = [(7.0, .1, 0, 1), (8.4, 0, 0, .8), (8.95, 0, .1, .1)]+rnd_rings(8.95, 0, .6, .5, e=.8)
    V, F, A = loft(ol, rings); V = [tuple(v) for v in V]; O = P0 = ol[0]-ol[1]*.6
    ang = np.arctan2(*(P0-c).T[::-1]); inn = []
    for t in ang:
        q = 4.35; s, co = abs(math.sin(t)), abs(math.cos(t)); r = q/(s**3.4+co**3.4)**(1/3.4); inn.append(c+r*np.array([math.cos(t), math.sin(t)]))
    inn = np.array(inn); base = len(V)-n
    for k, (f, z, e, s) in enumerate(((.25, 9.44, 0, 0), (.5, 9.38, 0, 0), (.75, 9.28, 0, 0), (.95, 9.16, .3, 0), (1, 9.02, .5, .3), (1.02, 8.7, 0, 1), (1.02, 7.2, 0, 1))):
        V += [(*p, z) for p in O+(inn-O)*f]; A['edge'] += [e]*n; A['seam'] += [s]*n; b = base+k*n
        F += [(b+i, b+(i+1) % n, b+n+(i+1) % n, b+n+i) for i in range(n)]
    o = finish('KEY_NAV', V, F, M_KEY, ROOT, A, LEG[:4], (NAV[0], NAV[1], 8.6)); o['ink'] = (.5, .5, .5); o['led'] = .8; return o
q = lathe_x('KEY_5_NUB', [(KEYS['5'][0]+1.15*math.sin(t), max(.02, .26*math.cos(t)**.6), .6, 0) for t in np.linspace(-1.55, 1.55, 15)], M_KEY, D.objects[PRE+'KEY_5'], KEYS['5'][1]-2.9, 9.27, LEG[:4], 20)
q.location = (-KEYS['5'][0]*MM, -KEYS['5'][1]*MM, -8.6*MM); q['ink'] = (.5, .5, .5); q['led'] = 0.0; KO.append(q)
KO += [nav(), key('OK', OKK, .45, -.18)]

def barrel(x0, x1, r, f=.5): return [(x0, r-f-.5, 0, 1)]+[(x0+f*(1-math.cos(t)), r-f+f*math.sin(t), .55, .5*(1-t)) for t in np.linspace(0, math.pi/2, 6)]+[(x0+(x1-x0)*q, r, .10, 0) for q in np.linspace(.1, .9, 7)]+[(x1-f*(1-math.cos(t)), r-f+f*math.sin(t), .55, .5*(1-t)) for t in np.linspace(math.pi/2, 0, 6)]+[(x1, r-f-.5, 0, 1)]
for s, n in ((-1, 'L'), (1, 'R')):
    a, b = sorted((s*13.45, s*25.9)); lathe_x('HINGE_'+n, barrel(a, b, 5.6), M_BASE, ROOT, AX, AZ, MB)
    x = s*25.9; rr = [(x-s*.3, 3.3, 0, 1), (x+s*.02, 3.3, .3, .8), (x+s*.12, 3.1, .5, 0), (x+s*.16, 1.5, 0, 0), (x+s*.17, .2, 0, 0)]; lathe_x('HINGE_CAP_'+n, rr if s > 0 else rr, M_RUB, ROOT, AX, AZ)

def side(name, s, y0, y1, z0, z1, r, h, mat, tilt=0, grooves=()):
    ol = rrect(y0, y1, z0, z1, r, step=.15); V, F, A = loft(ol, [(-.8, 0, 0, 1), (.05, 0, 0, .9)]+rnd_rings(max(.06, h-.35), 0, .35, .35, e=.7), dome=(.08, 8)); V = np.array(V)
    for g in grooves: V[:, 2] -= .20*np.exp(-((V[:, 0]-g)/2.6)**2)*np.clip((V[:, 2]-.1)/(h-.1), 0, 1)
    V[:, 2] += np.clip((V[:, 0]-y0)/(y1-y0), 0, 1)*tilt; W = np.column_stack([s*(25.95+V[:, 2]), V[:, 0], V[:, 1]]); F = [f[::-1] for f in F] if s < 0 else F; return finish(name, W, F, mat, ROOT, A)
def slot(name, s, y0, y1, z0, z1, r):
    ol = rrect(y0, y1, z0, z1, r, step=.15); W = [(s*26.015, *p) for p in ol[0]]; f = tuple(range(len(W))); finish(name, W, [f if s > 0 else f[::-1]], M_HOLE, ROOT)
slot('VOLUME_GAP', -1, 8.8, 27.2, 2.05, 5.0, 1.4); side('VOLUME', -1, 9, 27, 2.25, 4.8, 1.25, .75, M_RUB, 0, (18,))
slot('PORT_GAP', 1, 5.8, 17.2, 1.95, 5.1, 1.2); side('PORT_COVER', 1, 6, 17, 2.15, 4.9, 1.1, .32, M_RUB, .38)

plate('BATTERY_DOOR', [rrect(-20.5, 20.5, -41, 20, 4)[0]], .38, .4, .08, M_BASE, ROOT, MB)
for i, (x, y) in enumerate(((-20, 35), (20, 35), (-18, -45), (18, -45))): q = circle(x, y, 1.7); finish('SCREW_%d' % i, [(*p, -.012) for p in q], [tuple(range(len(q)))[::-1]], M_STEEL, ROOT)

def lid(o): o.rotation_euler = (math.pi, 0, 0); return o
OL = fillet([(-26, 7.2, 3.5), (26, 7.2, 3.5), (26, 97, 9.5), (-26, 97, 9.5)])
top = [(-z, i, e, s) for z, i, e, s in rnd_rings(6.5, .15, 2.3, 2.3, True, 9)][::-1]
V_, F_, A_ = loft(OL, top+[(-5, .05, 0, 0), (-3.5, 0, .1, .1), (-3.3, .02, .75, .6), (-3.22, .16, .3, 1), (-3.18, .34, 0, 1), (-3.05, .34, 0, 1)], cap0=True); lid(finish('LID_BACK', V_, F_, M_LID, LID, A_, ML, warp=warp_l))
V_, F_, A_ = loft(OL, [(-3.10, .34, 0, 1), (-3.0, .34, 0, 1), (-2.96, .14, .3, 1), (-2.88, 0, .75, .5), (-2.6, 0, .1, .1)]+rnd_rings(-1.45, 0, 1.15, 1.15)+[(-.30, 1.35, .1, 0)]); lid(finish('LID_RIM', V_, F_, M_LID, LID, A_, ML, warp=warp_l))
ls = rrect(*LENS, step=.3); caps = [(-20, 14), (20, 14)]; bum = [(-19.5, 93), (19.5, 93)]; ear = [rrect(-6+a, 6-a, 91.0+1.35*i-.38, 91.0+1.35*i+.38, .37, step=.1)[0] for i, a in ((0, .8), (1, 0), (2, .8))]
P_, N_, _ = OL; lid(plate('LID_PANEL', [P_-N_*1.3, ls[0]+ls[1]*.14]+[circle(x, y, 2.05) for x, y in caps]+ear, -.302, 1.6, .13, M_LID, LID, ML, warp_l))
q = rrect(-8, 8, 89, 96, 1); lid(finish('EAR_MESH', [(*p, -1.25) for p in q[0]], [tuple(range(len(q[0])))], M_CLOTH, LID))
def button(name, x, y, r, z0, z1, d):
    ol = (np.array(circle(x, y, r, 48)), np.array(circle(0, 0, 1, 48)), np.ones(48)); V, F, A = loft(ol, [(z0, 0, 0, 1), (z1-.2, 0, 0, .7)]+rnd_rings(z1-.2, 0, .2, .2, e=.6), dome=(d, 5)); return lid(finish(name, V, F, M_RUB, LID, A))
for i, (x, y) in enumerate(caps): button('SCREWCAP_%d' % i, x, y, 1.92, -1.6, -.36+.10*i, .03)
for i, (x, y) in enumerate(bum): button('BUMPER_%d' % i, x, y, 1.5, -.6, .02, .06)
lid(lathe_x('LID_HINGE', barrel(-13.15, 13.15, 5.5), M_LID, LID, 0, 0, ML))
V_, F_, A_ = loft(fillet([(-12.9, -1, .5), (12.9, -1, .5), (12.9, 11, .5), (-12.9, 11, .5)]), [(-z, i, e*.4, s) for z, i, e, s in rnd_rings(5.0, 0, .45, .45, True, 5)][::-1]+[(-3, 0, 0, 0)]+[(z, i, e*.4, s) for z, i, e, s in rnd_rings(-1.0, 0, .45, .45, True, 5)], cap0=True, cap1=True); lid(finish('LID_NECK', V_, F_, M_LID, LID, A_, ML))

x, y, w, h = LCD; SCR = finish('LCD', [(x-w/2, y-h/2, -2.15), (x+w/2, y-h/2, -2.15), (x+w/2, y+h/2, -2.15), (x-w/2, y+h/2, -2.15)], [(0, 1, 2, 3)], M_LCD, LID, {}, (x-w/2, x+w/2, y-h/2, y+h/2)); lid(SCR)
lid(plate('LCD_MASK', [rrect(-21.6, 21.6, 25.5, 86.5, 3)[0], rrect(x-w/2-.45, x+w/2+.45, y-h/2-.45, y+h/2+.45, .5)[0]], -1.75, .30, .02, M_BLACK, LID, None))
lens = plate('LENS', [ls[0]], -.50, 1.2, .22, M_LENS, LID, LENS[:4]); lid(lens)
import bmesh
bm = bmesh.new(); bm.from_mesh(lens.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < .15], context='FACES'); bm.to_mesh(lens.data); bm.free()
def film():
    a, b = 86, 120; x0, x1, y0, y1 = -20.9, 20.95, 26.3, 85.6; V = []; Lf = []; Rm = []; F = []
    for j in range(b+1):
        for i in range(a+1):
            u, v = i/a, j/b; X, Y = x0+(x1-x0)*u, y0+(y1-y0)*v; r = 1.6; cx, cy = min(max(X, x0+r), x1-r), min(max(Y, y0+r), y1-r); d = math.hypot(X-cx, Y-cy)
            if abs(X-cx) > 0 and abs(Y-cy) > 0: k = max(abs(X-cx), abs(Y-cy))/d; X, Y = cx+(X-cx)*k, cy+(Y-cy)*k
            q = max(0, 1-((x1-X)/9.0+(y1-Y)/6.5)); e = min(X-x0, x1-X, Y-y0, y1-Y); w1 = max(0, mn.noise(Vector((X*.16, Y*.16, 4)))-.10)*3
            el = math.exp(-e/.8)*w1*.28; q2 = max(0, 1-((X-x0)/4.5+(Y-y0)/3.5)); z = 1.5*q**1.7+.35*q2**1.6+el
            bub = .06*max(0, 1-math.hypot(X-13.2, Y-79)/1.5)+.05*max(0, 1-math.hypot(X-9.6, Y-81.5)/1.0)+.04*max(0, 1-math.hypot(X+17, Y-30.5)/.9)
            V.append((X-1.0*q*q, Y-.8*q*q, -.455+z+bub)); Lf.append(z+bub*2.4); Rm.append(max(0, 1-e/.14))
    for j in range(b):
        for i in range(a): k = j*(a+1)+i; F.append((k, k+1, k+a+2, k+a+1))
    return lid(finish('FILM', V, F, M_FILM, LID, {'lift': Lf, 'rim': Rm}, LENS[:4]))
FILM = film()

def crumbs(name, spots, parent, lidside=False):
    V = []; F = []
    for (X, Y, Z, spread, n) in spots:
        for _ in range(n):
            a, b = X+rnd.uniform(-1, 1)*spread[0], Y+rnd.uniform(-1, 1)*spread[1]; s = min(.75, .12+rnd.expovariate(6)); m = rnd.randint(5, 8); k0 = len(V); tl = (rnd.uniform(-.6, .6), rnd.uniform(-.6, .6)); t0 = rnd.random()*6
            for i in range(m): t = t0+2*math.pi*i/m; r = s*rnd.uniform(.45, 1)*.5; dx, dy = r*math.cos(t)*1.4, r*math.sin(t)*.7; V.append((a+dx, b+dy, Z+.04+s*.12+dx*tl[0]+dy*tl[1]))
            F.append(tuple(range(k0, k0+m)))
    o = finish(name, V, F, M_CRUMB, parent); md = o.modifiers.new('th', 'SOLIDIFY'); md.thickness = .00005
    return lid(o) if lidside else o
gaps = [(gx, -16, 8.62, (.25, 20), 4) for gx in (-7.3, 7.3)]+[(0, gy, 8.62, (20, .3), 3) for gy in (-4.6, -15.2, -25.7)]+[(0, 9.5, 8.62, (18, .5), 5), (-19, -44, 8.62, (3, 1), 3), (0, 35.3, 8.9, (21, .25), 9), (0, 39.4, 9.2, (13, .4), 5), (20, 34, 8.65, (2, .6), 3)]
crumbs('CRUMBS_BASE', gaps, ROOT); crumbs('CRUMBS_LID', [(0, 25.6, -.42, (20, .2), 8), (21.55, 60, -.42, (.12, 24), 6), (-21.5, 84, -.42, (.3, 2), 3), (19.5, 84.3, -.40, (1.2, .8), 6), (0, 8.6, -.28, (22, .7), 5)], LID, True)
def lint(name, spots, parent, lidside=False):
    c = D.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .011; c.bevel_resolution = 1
    for X, Y, Z, L in spots:
        s = c.splines.new('POLY'); n = 26; s.points.add(n-1); a = rnd.random()*6.3; p = [X, Y]
        for i, q in enumerate(s.points): a += rnd.gauss(0, .24); p[0] += math.cos(a)*L/n; p[1] += math.sin(a)*L/n; q.co = (p[0], p[1], Z+.02+.10*abs(math.sin(i*.25+X)), 1)
    o = D.objects.new('t', c); C.objects.link(o); bpy.context.view_layer.update(); m = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o)
    o = finish(name, [tuple(v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons], M_LINT, parent); return lid(o) if lidside else o
lint('LINT_BASE', [(-7.2, -4.8, 8.7, 5), (7.5, -26, 8.7, 4), (-15, 35.2, 9.2, 6), (12, 9.6, 8.7, 4), (3, 39, 9.2, 5)], ROOT); lint('LINT_LID', [(18.5, 83.5, -.35, 4), (-12, 25.8, -.36, 5), (9, 92, -.3, 4)], LID, True)

def receipt():
    g = G('RECEIPT'); uv = g.uv('map'); nm = g.n('NormalMap'); nm.uv_map = 'map'; nm.inputs[0].default_value = .7; g.set(nm.inputs[1], g.img('paper_n.jpg', uv)); mm = g.mm(); n = g.noise(mm, 3, 4); cr = g.attr('crease'); col = g.mix(cr*.35, g.img('receipt.jpg', uv, cs='sRGB'), c4(.86, .84, .78))
    p = g.P(Base_Color=col, Roughness=(.50+n*.14+cr*.2).cl(), IOR=1.45, Normal=g.bump(n, .006, nm.outputs[0])); t = g.n('BsdfTranslucent'); g.links.new(col, t.inputs[0]); m = g.n('MixShader'); m.inputs[0].default_value = .13; g.links.new(p, m.inputs[1]); g.links.new(t.outputs[0], m.inputs[2]); mat = g.end(m.outputs[0])
    W, H = 57.0, 100.0; a, b = 130, 228; r = random.Random(31); L = []
    for i in range(30): t = r.random()*math.pi; L.append((r.uniform(-28, 28), r.uniform(-50, 50), math.cos(t), math.sin(t), r.uniform(.05, .5)*r.choice((1, 1, -1)), r.uniform(.5, 2.2), r.uniform(8, 40)))
    X0, Y0 = np.meshgrid(np.linspace(-W/2, W/2, a+1), np.linspace(-H/2, H/2, b+1)); Z = np.zeros_like(X0); K = np.zeros_like(X0)
    for x, y, c, s, h, w, ln in L:
        d = (X0-x)*s-(Y0-y)*c; l = (X0-x)*c+(Y0-y)*s; q = np.clip(1-np.abs(l)/ln, 0, 1)**.6; Z += h*q*(np.exp(-np.abs(d)/w)-.4*np.exp(-np.abs(d)/(w*4))); K = np.maximum(K, q*np.exp(-np.abs(d)/.16)*min(1, abs(h)*3))
    d = Y0-9; Z += .9*np.exp(-np.abs(d)/1.6); K = np.maximum(K, np.exp(-np.abs(d)/.22))
    N1 = np.array([[mn.fractal(Vector((x*.09, y*.09, 7)), 1, 2, 4) for x in X0[0]] for y in Y0[:, 0]]); Z += N1*.45; Z -= Z.min()*0
    tear = np.array([mn.fractal(Vector((x*.45, 1, 1)), .8, 2.1, 5)*1.5 for x in X0[0]]); tb = np.array([mn.fractal(Vector((x*.5, 5, 1)), .8, 2.1, 5)*1.0+x*.06 for x in X0[0]]); v = (Y0+H/2)/H; Y1 = Y0+tear*np.clip((v-.94)/.06, 0, 1)+tb*np.clip((.05-v)/.05, 0, 1)

    rot, ox, oy = .30, 15.0, -26.0; c, s = math.cos(rot), math.sin(rot); RX, RY = X0*c-Y1*s+ox, X0*s+Y1*c+oy; e = np.maximum(np.abs(RX)-25, np.abs(RY)-50.5); free = np.clip(e/14, 0, 1); free = free*free*(3-2*free); edge = np.clip((np.abs(X0)/28.5)**6*.5+(np.clip(np.abs(Y0)/50, 0, 1))**5, 0, 1)
    Z = np.maximum(-.25+(Z*.55+.3)*np.clip(e/5, 0, 1)*1.0+free*edge*2.6, -.25)
    V = np.column_stack([X0.ravel(), Y1.ravel(), Z.ravel()]); F = [(j*(a+1)+i, j*(a+1)+i+1, (j+1)*(a+1)+i+1, (j+1)*(a+1)+i) for j in range(b) for i in range(a)]
    o = finish('RECEIPT', V, F, mat, ROOT, {'crease': K.ravel()}, (-W/2, W/2, -H/2, H/2)); o.location = (ox*MM, oy*MM, 0); o.rotation_euler = (0, 0, rot); md = o.modifiers.new('th', 'SOLIDIFY'); md.thickness = .00006; md.offset = 1
receipt()

def drive(o, k):
    o[k] = ROOT[k]; d = o.driver_add(f'["{k}"]').driver; d.type = 'AVERAGE'; v = d.variables.new(); v.targets[0].id = ROOT; v.targets[0].data_path = f'["{k}"]'
drive(SCR, 'glow'); drive(SCR, 'call_seconds')
for o in KO+[D.objects[PRE+'KEYLIGHT']]: drive(o, 'key_glow')
bpy.context.view_layer.update()
obs = [o for o in C.objects if o.type == 'MESH']; pts = lambda f: np.array([o.matrix_world @ Vector(c) for o in obs if f(o.name) for c in o.bound_box])*1000
LID.rotation_euler.x = 0; bpy.context.view_layer.update(); p = pts(lambda n: 'RECEIPT' not in n); print('合上 mm', (p.max(0)-p.min(0)).round(2), p.min(0).round(2)); LID.rotation_euler.x = math.radians(-158); bpy.context.view_layer.update(); p = pts(lambda n: 'RECEIPT' not in n); print('打开 mm', (p.max(0)-p.min(0)).round(2), '面', sum(len(o.data.polygons) for o in obs))
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 's09_prop_phone.blend'), compress=True); print('大小 MB', os.path.getsize(os.path.join(HERE, 's09_prop_phone.blend'))/1e6)
