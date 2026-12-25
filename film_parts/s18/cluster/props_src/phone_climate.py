

import sys, os, math, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'sets', 'props', 'phone_climate.blend')
RAW = '/opt/重/素材/phone_climate'
FONT = os.path.join(HERE, '..', 'fonts')
TEMPS = (21, 22, 23, 24, 25, 26)

def make_textures(d):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
    os.makedirs(d, exist_ok=True)
    rs = np.random.RandomState(1015); R = random.Random(1015)
    F = lambda n, s: ImageFont.truetype(os.path.join(FONT, n), s)
    def raw(name, kind='Opacity'): return Image.open(f'{RAW}/{name}/{name}_2K-JPG_{kind}.jpg').convert('L')
    def tile(im, w, h, mm_px, tile_mm, ox=0, oy=0):
        """render script"""
        k = max(8, int(tile_mm*mm_px)); im = im.resize((k, k), Image.LANCZOS); o = Image.new('L', (w, h))
        for x in range(-(ox % k), w, k):
            for y in range(-(oy % k), h, k): o.paste(im, (x, y))
        return np.asarray(o, float)/255
    def noise(w, h, cells, octv=4, rough=.55, seed=0):
        r = np.random.RandomState(seed); a = np.zeros((h, w)); amp = 1; tot = 0
        for i in range(octv):
            cx = max(2, int(cells*2**i)); cy = max(2, int(cells*2**i*h/w))
            g = Image.fromarray((r.rand(cy+3, cx+3)*255).astype('uint8')).resize((w, h), Image.BICUBIC); a += amp*np.asarray(g, float)/255; tot += amp; amp *= rough
        return a/tot
    def blur(a, s): return np.asarray(Image.fromarray((np.clip(a, 0, 1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(s)), float)/255
    def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
    def save(name, *ch, q=90):
        c = [Image.fromarray((np.clip(x, 0, 1)*255).astype('uint8')) for x in ch]
        (c[0] if len(c) == 1 else Image.merge('RGB', c)).save(f'{d}/{name}.jpg', quality=q, subsampling=0 if len(c) == 3 else -1)
    fp = raw('Fingerprints009'); fp6 = raw('Fingerprints006'); sc3 = raw('Scratches003'); sc5 = raw('Scratches005'); si = raw('SurfaceImperfections013')

    W, H = 942, 2048; y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    def grad(st): return np.stack([np.interp(y[:, 0], [s[0] for s in st], [s[1][c] for s in st]) for c in range(3)], -1)[:, None, :].repeat(W, 1)
    img = grad([(0, (.020, .045, .110)), (.28, (.055, .125, .235)), (.47, (.27, .30, .40)), (.565, (.86, .52, .33)), (.60, (.93, .62, .40)), (1, (.9, .6, .4))])
    cl = noise(W, H, 2, 6, .6, 5); band = ss(.50, .72, cl)*np.exp(-((y-.44)/.13)**2); img = img*(1-.45*band[..., None])+np.array((.62, .36, .33))*.45*band[..., None]
    sea = .635
    for k, (base, amp, col) in enumerate([(.565, .050, (.50, .36, .38)), (.590, .060, (.31, .25, .32)), (.612, .055, (.165, .155, .225)), (.632, .038, (.070, .080, .125))]):
        n = noise(W, 8, 3+k*2, 6, .5, 20+k)[4]; top = base-amp*(n-.25)*1.6; m = 1/(1+np.exp(-(y-top[None, :])*900)); fog = np.clip((y-top[None, :])/.05, 0, 1)
        c = np.array(col)[None, None]*(1-.35*fog[..., None])+np.array((.66, .43, .36))*.35*fog[..., None]; img = img*(1-m[..., None])+c*m[..., None]
    m = (y > sea); refl = img[::-1][np.clip((H-1-(2*sea*H-np.arange(H))).astype(int), 0, H-1)] if False else None
    dep = np.clip((y-sea)/(1-sea), 0, 1); wat = np.stack([np.interp(dep[:, 0], [0, .06, .3, 1], v) for v in ([.80, .47, .17, .022], [.50, .33, .16, .040], [.36, .29, .20, .075])], -1)[:, None, :].repeat(W, 1)
    rip = np.zeros((H, W))
    for i in range(5):
        fy = (dep+.03)**-.55; rip += np.sin((y-sea)*H*fy*(.16+.07*i)+noise(W, H, 6+4*i, 3, .6, 40+i)*14)/5
    wat *= (1+.42*rip*(1-.5*dep))[..., None]; gl = np.exp(-((x-.60)/(.05+.20*dep))**2)*np.exp(-dep*3.2)*(rip > .12); wat += gl[..., None]*np.array((.55, .33, .16))
    img = np.where(m[..., None], wat, img); im = Image.fromarray((np.clip(img, 0, 1)*255).astype('uint8')); dr = ImageDraw.Draw(im, 'RGBA')
    bx, by = 300, 1418; dr.polygon([(bx-58, by), (bx+64, by-3), (bx+48, by+17), (bx-42, by+17)], fill=(10, 13, 20, 255)); dr.rectangle((bx-14, by-22, bx+22, by), fill=(13, 15, 22, 255)); dr.line((bx-26, by, bx-26, by-58), fill=(12, 14, 20, 255), width=3)
    glow = Image.new('RGB', im.size); g = ImageDraw.Draw(glow); g.ellipse((bx-8, by-20, bx+12, by-6), fill=(255, 190, 96)); g.ellipse((bx-30, by-64, bx-22, by-56), fill=(255, 220, 150))
    for i in range(16): w_ = 16-i*.6; g.line((bx+2-w_+R.uniform(-6, 6), by+24+i*9, bx+2+w_+R.uniform(-6, 6), by+24+i*9), fill=(int(200-9*i), int(130-7*i), int(60-3*i)), width=3)
    im = ImageChops.screen(im, glow); im = ImageChops.screen(im, glow.filter(ImageFilter.GaussianBlur(16)))
    a = np.asarray(im, float)/255+rs.normal(0, .010, (H, W, 1)); im = Image.fromarray((np.clip(a, 0, 1)*255).astype('uint8'))
    sh = Image.new('L', im.size, 0); g = ImageDraw.Draw(sh); g.text((W/2, 330), '12月30日 星期三', font=F('NotoSansSC-Regular.otf', 54), fill=90, anchor='mm'); g.text((W/2, 500), '10:15', font=F('NotoSansSC-Regular.otf', 276), fill=90, anchor='mm')
    im = Image.composite(Image.new('RGB', im.size, (4, 10, 24)), im, sh.filter(ImageFilter.GaussianBlur(14)))
    dr = ImageDraw.Draw(im, 'RGBA'); wh = (255, 255, 255, 250); dr.text((W/2, 330), '12月30日 星期三', font=F('NotoSansSC-Bold.otf', 54), fill=(255, 255, 255, 236), anchor='mm'); dr.text((W/2, 500), '10:15', font=F('NotoSansSC-Regular.otf', 276), fill=wh, anchor='mm', stroke_width=3, stroke_fill=wh)
    for i in range(4): dr.rounded_rectangle((700+i*13, 84-9-i*6, 709+i*13, 84), 3, fill=(255, 255, 255, 240 if i < 3 else 90))
    for i in range(3): r = 9+i*9; dr.arc((776-r, 84-r, 776+r, 84+r), 225, 315, fill=wh, width=5)
    dr.rounded_rectangle((810, 56, 866, 84), 9, outline=(255, 255, 255, 150), width=3); dr.rounded_rectangle((815, 61, 846, 79), 5, fill=wh); dr.rounded_rectangle((869, 65, 873, 75), 2, fill=(255, 255, 255, 150))
    for cx in (150, W-150): dr.ellipse((cx-62, 1810-62, cx+62, 1810+62), fill=(12, 14, 20, 120))
    dr.polygon([(134, 1778), (166, 1778), (162, 1800), (156, 1808), (156, 1842), (144, 1842), (144, 1808), (138, 1800)], fill=wh)
    c = W-150; dr.rounded_rectangle((c-32, 1790, c+32, 1836), 9, fill=wh); dr.polygon([(c-12, 1792), (c-7, 1780), (c+7, 1780), (c+12, 1792)], fill=wh); dr.ellipse((c-15, 1798, c+15, 1828), fill=(30, 34, 44, 255)); dr.ellipse((c-9, 1804, c+9, 1822), fill=wh)
    dr.rounded_rectangle((W/2-165, 2004, W/2+165, 2013), 5, fill=(255, 255, 255, 225)); dr.ellipse((W/2-19, 50, W/2+19, 88), fill=(0, 0, 0, 255)); im.save(f'{d}/lock.jpg', quality=93, subsampling=0)

    W, H = 976, 2048; px = W/70.9; big = noise(W, H, 3, 4, .55, 61); Y, X = np.mgrid[0:H, 0:W]/px
    pr = tile(fp, W, H, px, 107, 300, 90)*ss(.36, .66, big)*1.5+tile(fp6, W, H, px, 90, 100, 700)*.8
    sw = np.zeros((H, W))
    im = Image.new('L', (W, H)); g = ImageDraw.Draw(im)
    for i in range(26):
        cx = R.gauss(30, 9)*px; r = R.uniform(60, 120)*px; y0 = R.uniform(70, 100)*px; ln = R.uniform(18, 48)*px; pts = [(cx+(t-.5)**2*ln*.35+R.uniform(-1, 1), y0+(t-.5)*ln) for t in np.linspace(0, 1, 24)]; g.line(pts, fill=int(R.uniform(40, 120)), width=int(R.uniform(5, 11)*px), joint='curve')
    sw = blur(np.asarray(im, float)/255, 16)*(.55+.9*tile(raw('Smear003', 'Roughness').resize((2048, 2048)), W, H, px, 60)); pr = np.clip(pr*.95+sw*.75, 0, 1)
    scr = np.clip(tile(sc3, W, H, px, 85, 40, 60)*1.5*ss(.35, .6, noise(W, H, 4, 3, .5, 62))+tile(sc5, W, H, px, 60)*.5, 0, 1)
    def specks(w, h, n, rmax, seed, fib=0):
        r = random.Random(seed); im = Image.new('L', (w*2, h*2)); g = ImageDraw.Draw(im)
        for _ in range(n):
            a, b = r.uniform(0, 2*w), r.uniform(0, 2*h); s = rmax*2*r.random()**4+.8; g.ellipse((a-s, b-s*r.uniform(.5, 1), a+s, b+s*r.uniform(.5, 1)), fill=int(r.uniform(90, 255)))
        for _ in range(fib):
            a, b = r.uniform(0, 2*w), r.uniform(0, 2*h); t = r.uniform(0, 6.3); P = [(a, b)]
            for k in range(r.randint(8, 26)): t += r.gauss(0, .28); a += 7*math.cos(t); b += 7*math.sin(t); P.append((a, b))
            g.line(P, fill=int(r.uniform(90, 200)), width=2)
        return np.asarray(im.resize((w, h), Image.LANCZOS), float)/255
    ed = np.minimum.reduce([X, 70.9-X, Y, 148.9-Y]); dust = specks(W, H, 1500, 3.2, 7, 16)*.75+np.exp(-ed/.55)*(.35+.65*(noise(W, H, 40, 3, .7, 63) > .47)); save('glass', pr, scr, dust, q=84)

    S = 1024; k = 4; im = Image.new('L', (S*2, S*2)); g = ImageDraw.Draw(im); q = S*2/30
    def crack(x, y, t, ln, w, lvl=0, col=255):
        step = .28; P = [(x, y)]; n = int(ln/step); bend = R.gauss(0, .010)
        for i in range(n):
            t += bend+R.gauss(0, .055)+(R.choice((-1, 1))*R.uniform(.12, .3) if R.random() < .05 else 0); x += step*math.cos(t); y += step*math.sin(t); f = i/n; g.line((*[c*q for c in P[-1]], x*q, y*q), fill=int(col*(1-.55*f)), width=max(1, int(w*q*(1-.75*f)*R.uniform(.7, 1.3)))); P.append((x, y))
        return P
    hx, hy = 3.4, 2.6; Pm = crack(hx, hy, .98, 22, .20); crack(*Pm[26], 1.42, 8.0, .11, 1, 220); crack(*Pm[47], .55, 5.2, .09, 1, 200); crack(hx, hy, .28, 5.0, .12, 1, 220); crack(hx, hy, 1.62, 4.2, .11, 1, 200)
    for i in range(9): crack(hx+R.gauss(0, .3), hy+R.gauss(0, .3), R.uniform(0, 6.28), R.uniform(.5, 1.6), .09, 1, 235)
    for i in range(34): a_, b_ = hx+R.gauss(0, .55), hy+R.gauss(0, .55); s = R.uniform(.05, .22); g.polygon([((a_+s*math.cos(t))*q, (b_+s*math.sin(t))*q) for t in sorted(R.uniform(0, 6.28) for _ in range(4))], fill=R.randint(110, 255))
    line = np.asarray(im.resize((S, S), Image.LANCZOS), float)/255; off = np.roll(np.roll(line, 5, 1), -3, 0); halo = np.clip(blur(off, 7)*2.6, 0, 1)*ss(.40, .62, noise(S, S, 22, 3, .6, 71)); save('crack', line, halo, blur(line, 1.2), q=90)

    S = 1024; px = S/80; save('grime', tile(fp, S, S, px, 80), np.clip(tile(sc3, S, S, px, 80)*1.6+tile(sc5, S, S, px, 80)*.7, 0, 1), np.clip(tile(si, S, S, px, 80)*1.2, 0, 1), q=82)

    W, H = 3328, 562; px = W/308; Y, X = np.mgrid[0:H, 0:W]/px; X = X-154; Y = 26-Y
    def near(x, y, a, b): return np.exp(-(((X-x)/a)**2+((Y-y)/b)**2))
    hot = np.zeros((H, W))
    for i, p in enumerate((.95, .7, .8, .5, .35)): hot += p*near(-46+23*i, -10, 13, 11)
    for s in (-1, 1): hot += (1. if s < 0 else .5)*(np.exp(-((np.hypot(X-s*128, Y)-22)/7)**2))+.35*near(s*80, 0, 22, 14)
    hot = np.clip(hot, 0, 1); n1 = noise(W, H, 14, 4, .55, 81); pr = tile(fp, W, H, px, 100, 500, 700)*(.18+1.35*hot*ss(.3, .6, n1))+.22*tile(fp6, W, H, px, 90)
    wipe = tile(raw('Smear003', 'Roughness').resize((2048, 2048)).rotate(90), W, H, px, 90); pr = np.clip(pr+.20*wipe*ss(.4, .7, noise(W, H, 5, 3, .5, 82)), 0, 1)
    im = Image.new('L', (W, H)); g = ImageDraw.Draw(im)
    for i in range(2600):
        a, b = R.uniform(0, W), R.uniform(0, H); t = R.gauss(0, .55) if R.random() < .7 else R.uniform(0, 3.14); cv = R.gauss(0, .0035); P = [(a, b)]; ln = R.uniform(4, 34)*px*R.random()
        for k in range(max(3, int(ln/14))): t += cv*14; a += 14*math.cos(t); b += 14*math.sin(t); P.append((a, b))
        g.line(P, fill=int(18+130*R.random()**5), width=1 if R.random() < .93 else 2)
    for (a, b, c, e) in ((-101, 14, -86, 9.5), (-60, -21, -38, -22.5), (22, 21, 49, 19), (101, -14, 108, -20), (-109, 20, -104, 11)): g.line([((a+(c-a)*t+154+R.uniform(-.12, .12))*px, (26-(b+(e-b)*t))*px) for t in np.linspace(0, 1, 9)], fill=235, width=2)
    scr = np.clip(np.asarray(im, float)/255+tile(sc3, W, H, px, 75, 900, 200)*.55, 0, 1)
    gap = np.exp(-np.abs(np.hypot(np.abs(X)-128, Y)-20.6)/.9)
    def boxd(cx, cy, w, h): a = np.abs(X-cx)-w/2; b = np.abs(Y-cy)-h/2; return np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)
    gap = np.maximum(gap, np.exp(-np.abs(boxd(0, -10, 115, 17))/.7));
    for c, w_, h_ in ((-80, 34, 18), (80, 34, 18)): gap = np.maximum(gap, .7*np.exp(-np.abs(boxd(c, 0, w_, h_))/.5))
    low = np.exp(-(Y+26)/2.2); n2 = noise(W, H, 90, 3, .7, 83); dust = np.clip(specks(W, H, 5200, 2.6, 9, 46)*.8+(gap*.9+low*.75)*ss(.36, .62, n2)+.05*noise(W, H, 6, 3, .5, 84), 0, 1); save('panel', pr, scr, dust, q=86)

    W, H = 2048, 970; px = W/190; Y, X = np.mgrid[0:H, 0:W]/px; X = X-95; Y = 45-Y; wob = (noise(W, H, 9, 5, .55, 91)-.5); st = np.zeros((H, W)); wet = np.zeros((H, W))
    for cx, cy, r, p, a0 in ((48, 2, 29, .9, .4), (52, -3, 28.5, .6, 2.2), (-49, 1, 29, .55, 4.0), (45, 5, 29, .4, 5.1)):
        rr = np.hypot(X-cx, Y-cy)+wob*2.2; an = np.arctan2(Y-cy, X-cx); st += p*(np.exp(-((rr-r)/.65)**2)+.28*np.exp(-((rr-r+1.6)/1.8)**2))*ss(-.75, .35, np.cos(an-a0)+wob*1.6)
    for cx, cy, r, p in ((61, -12, 15, .8), (30, 14, 9, .7), (-38, -15, 11, .5), (8, -20, 6, .6), (72, 9, 5, .8)):
        rr = np.hypot((X-cx)*.8, Y-cy)/r+wob*1.9; ins = ss(1.02, .97, rr); st += p*(.42*ins*(.7+.6*noise(W, H, 30, 4, .6, 92))+.85*np.exp(-((rr-.97)/.045)**2)); wet += ins*p
    dst = np.clip(specks(W, H, 5200, 5.5, 11, 30)+.5*ss(.45, .75, noise(W, H, 12, 5, .6, 93))+.6*ss(28, 34, np.abs(Y)), 0, 1); save('cupfloor', np.clip(st, 0, 1), dst, np.clip(wet, 0, 1), q=86)

    S = 512; im = Image.new('RGB', (S, S), (232, 214, 170)); g = ImageDraw.Draw(im); g.ellipse((14, 14, S-14, S-14), outline=(176, 38, 24), width=9)
    P = [(150+u*230-60*math.sin(u*3.0)*(1-u)*.4, 205+150*u**1.7+24*math.sin(u*2.6)) for u in np.linspace(0, 1, 60)]
    for i, (a, b) in enumerate(P): u = i/59; r = 47*(1-u)**.55*(.75+.25*math.sin(min(1, u*6)*1.57)); g.ellipse((a-r, b-r, a+r, b+r), fill=(190, 26, 16))
    for i, (a, b) in enumerate(P[4:44]): r = 8*(1-i/44); g.ellipse((a-r+4, b-r-20*(1-i/50), a+r+4, b+r-20*(1-i/50)), fill=(224, 92, 70))
    g.polygon([(112, 190), (140, 152), (182, 158), (196, 196), (168, 186), (150, 206), (134, 188)], fill=(58, 104, 40)); g.line([(152, 162), (146, 130), (122, 108)], fill=(58, 104, 40), width=15, joint='curve'); a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float)/255
    Yn, Xn = np.mgrid[0:S, 0:S]/S-.5; rr = np.hypot(Xn, Yn)*2; w_ = noise(S, S, 7, 6, .62, 101); sc = np.asarray(sc3.crop((200, 300, 1000, 1100)).resize((S, S)), float)/255
    worn = np.clip(ss(.62, .72, w_+.24*rr**3)+ss(.10, .22, sc)*.9+ss(.55, .61, noise(S, S, 60, 3, .7, 102)+.10*rr)*.55, 0, 1); pap = np.stack([.62+.12*w_, .59+.12*w_, .53+.11*w_], -1); a = a*(.62+.25*noise(S, S, 4, 4, .6, 103)[..., None]); a = a*(1-worn[..., None])+pap*worn[..., None]
    a *= (1-.55*ss(.86, 1., rr+.2*(w_-.5)))[..., None]; Image.fromarray((np.clip(a, 0, 1)*255).astype('uint8')).save(f'{d}/sticker.jpg', quality=90)

    W, H = 684, 1344; im = Image.new('L', (W, H), 238); g = ImageDraw.Draw(im); f = lambda s, b=0: F('NotoSansSC-Bold.otf' if b else 'NotoSansSC-Regular.otf', s); yy = 70
    for t, s, b in (('PARKING RECEIPT', 58, 1), ('LOT 7  ·  84 ST', 40, 0), ('', 20, 0), ('DEC 30 2026   WED', 42, 0), ('IN        06:48 PM', 42, 0), ('PAID TO', 40, 0), ('09:48 PM', 112, 1), ('', 16, 0), ('RATE   3 HR      $12.00', 40, 0), ('CARD            $12.00', 40, 0), ('', 16, 0), ('DISPLAY ON DASH', 48, 1), ('FACE UP', 48, 1)): g.text((W/2, yy), t, font=f(s, b), fill=52, anchor='ma'); yy += int(s*1.32)+10
    for i in range(0, W, 22): g.line((i, 640, i+12, 640), fill=70, width=3)
    xx = 90
    while xx < W-90: w_ = R.choice((3, 3, 6, 9)); g.rectangle((xx, 1150, xx+w_, 1260), fill=50); xx += w_+R.choice((4, 6, 9))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), float)/255; n = noise(W, H, 5, 5, .6, 111); fade = .35+.65*ss(.30, .62, n); a = .93-(.93-a)*fade*(.86+.14*np.sin(np.arange(H)*1.9)[:, None]); a *= .93+.10*n
    cf = np.hypot((np.arange(W)[None]-560)/210, (np.arange(H)[:, None]-1010)/190)+(noise(W, H, 6, 4, .6, 112)-.5)*.9; stn = .16*ss(1.02, .96, cf)+.34*np.exp(-((cf-1)/.035)**2); save('receipt', a*(1-stn*.55), a*(1-stn*.85), a*.96*(1-stn*1.25), q=88)

    W, H = 512, 588; im = Image.new('RGB', (W, H), (226, 232, 226)); g = ImageDraw.Draw(im)
    for i in range(-4, 9): g.polygon([(i*100, 0), (i*100+34, 0), (i*100-150, H), (i*100-184, H)], fill=(18, 112, 74))
    g.rectangle((0, 222, W, 366), fill=(232, 238, 232)); g.text((W/2, 292), 'PEPPERMINT', font=F('NotoSansSC-Bold.otf', 74), fill=(14, 96, 66), anchor='mm'); im.filter(ImageFilter.GaussianBlur(.6)).save(f'{d}/wrapper.jpg', quality=88)

    S = 512; out = Image.new('L', (S*2, S), 90)
    for k, (word, num) in enumerate((('QUARTER DOLLAR', '25'), ('ONE CENT', '1'))):
        im = Image.new('L', (S, S), 90); g = ImageDraw.Draw(im); c = S/2; g.ellipse((3, 3, S-3, S-3), outline=235, width=17)
        for i in range(90): t = i/90*6.2832; g.ellipse((c+226*math.cos(t)-4, c+226*math.sin(t)-4, c+226*math.cos(t)+4, c+226*math.sin(t)+4), fill=170)
        def arc(txt, r, a0, sz, flip=False):
            f_ = F('NotoSansSC-Bold.otf', sz); st_ = sz*.80/r
            for i, ch in enumerate(txt):
                t = a0+(i-(len(txt)-1)/2)*st_*(-1 if flip else 1); gl = Image.new('L', (sz*2, sz*2)); ImageDraw.Draw(gl).text((sz, sz), ch, font=f_, fill=210, anchor='mm'); gl = gl.rotate(-math.degrees(t)-90+(180 if flip else 0), Image.BICUBIC); im.paste(210, (int(c+r*math.cos(t)-sz), int(c+r*math.sin(t)-sz)), gl)
        arc(word, 190, math.pi/2, 40, True); arc('★ 2009 ★' if k else '★ 1998 ★', 190, -math.pi/2, 38)
        for s in (-1, 1):
            for i in range(13):
                t = math.pi/2+s*(.35+i*.17); px_, py_ = c+138*math.cos(t), c+138*math.sin(t)
                for u in (-.55, .55): v = t+s*(1.57)+u; lf = Image.new('L', (64, 64)); ImageDraw.Draw(lf).ellipse((8, 23, 56, 41), fill=195); lf = lf.rotate(-math.degrees(v), Image.BICUBIC); im.paste(195, (int(px_+20*math.cos(v)-32), int(py_+20*math.sin(v)-32)), lf)
        g.text((c, c), num, font=F('NotoSerifSC-Bold.otf', 150), fill=215, anchor='mm'); a = blur(np.asarray(im, float)/255, 2.4); a = a*.86+.14*blur(a, 14)+(noise(S, S, 24, 4, .7, 120+k)-.5)*.05; out.paste(Image.fromarray((np.clip(a, 0, 1)*255).astype('uint8')), (S*k, 0))
    out.save(f'{d}/coins.jpg', quality=90)

if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'tex':
    make_textures(sys.argv[2]); sys.exit()

import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix, Euler, noise as mnoise
from mathutils.bvhtree import BVHTree
NAME = 'phone_climate'; mm = .001; pi = math.pi
FACE = Matrix.Rotation(pi/2, 4, 'X')
CAB = Matrix.Translation((-.048, -.080, .6632)) @ Matrix.Rotation(pi, 4, 'Z')
CLIMATE_IN_CAB = Matrix.Translation((0, -.6591, .9082)) @ Euler((1.1933, 0, pi)).to_matrix().to_4x4()

class Prop: pass
def install(path=OUT, matrix=None, hide_old=True, scene=None):
    """render script"""
    s = scene or bpy.context.scene; before = set(bpy.data.objects)
    with bpy.data.libraries.load(path) as (a, b): b.collections = [NAME]
    c = b.collections[0]; s.collection.children.link(c); P = Prop(); P.col = c; ob = {o.name.split('.')[0]: o for o in c.all_objects}; P.ob = ob
    if hide_old:
        for o in before:
            n = o.name
            if o.name.startswith(('iPhone', '空调面板', '空调键', '旋钮_左温度', '旋钮_右温度', '温度_左', '温度_右', '风量格', '杯架_', '硬币')) or n == '纸巾团': o.hide_render = o.hide_viewport = True
        g = bpy.data.objects.get('面板_灰')
        if g and g.type == 'MESH' and len(g.data.polygons) == 1:
            p = [g.matrix_world @ v.co for v in g.data.vertices]; x0, x1 = min(q.x for q in p), max(q.x for q in p); y0, y1 = min(q.y for q in p), max(q.y for q in p); z = p[0].z
            hx0, hx1, hy0, hy1 = -.0890, -.0070, -.1710, .0110; vs = []; fs = []; uv = []
            for a0, a1, b0, b1 in ((x0, x1, y0, hy0), (x0, x1, hy1, y1), (x0, hx0, hy0, hy1), (hx1, x1, hy0, hy1)):
                i = len(vs); vs += [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)]; fs.append((i, i+1, i+2, i+3))
            me = bpy.data.meshes.new('面板_灰_挖口'); inv = g.matrix_world.inverted(); me.from_pydata([inv @ V(v) for v in vs], [], fs); u = me.uv_layers.new()
            for l in me.loops: w = vs[l.vertex_index]; u.data[l.index].uv = ((w[0]-x0)/(x1-x0), (w[1]-y0)/(y1-y0))
            for m in g.data.materials: me.materials.append(m)
            g.data = me
    P.root = ob[NAME+'_ROOT']; P.root.matrix_world = matrix or CAB; P.phone = ob['手机_ROOT']; P.knob = (ob['旋钮_左'], ob['旋钮_右'])
    P.screen = next(m for m in bpy.data.materials if m.name.startswith('PC_屏') and m.users).node_tree.nodes['亮度'].outputs[0]
    bpy.context.view_layer.update(); return P
def screen(P, keys):
    """render script"""
    for f, v in keys: P.screen.default_value = v; P.screen.keyframe_insert('default_value', frame=f)
def show_temp(P, f, t, side='左'):
    """render script"""
    for k in TEMPS: o = P.ob[f'温度_{side}_{k}']; o.hide_render = o.hide_viewport = (k != t); o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
def show_fan(P, f, n):
    """render script"""
    for k in range(1, 8): o = P.ob[f'风量_{k}']; o.hide_render = o.hide_viewport = k > n; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
def dial(P, frames, side='左', start=21, step=15, dur=3):
    """render script"""
    o = P.knob[0 if side == '左' else 1]; r = math.radians; a = 0; show_temp(P, frames[0]-30, start, side); o.rotation_euler.y = 0; o.keyframe_insert('rotation_euler', index=1, frame=frames[0]-dur-2)
    for i, f in enumerate(frames):
        for g, v in ((f-dur, a), (f-1, a+step*.55), (f, a+step*1.06), (f+2, a+step)): o.rotation_euler.y = r(v); o.keyframe_insert('rotation_euler', index=1, frame=g)
        a += step; show_temp(P, f+1, start+1+i, side)

def build(texdir):
    random.seed(1015); np.random.seed(1015); R = random.Random(1015)
    bpy.ops.wm.read_factory_settings(use_empty=True); D = bpy.data; col = D.collections.new(NAME); bpy.context.scene.collection.children.link(col)
    IMG = {}
    def image(n, data=True):
        if n not in IMG:
            i = D.images.load(f'{texdir}/{n}.jpg'); i.name = 'PC_'+n; i.pack(); i.filepath = f'//{n}.jpg'; IMG[n] = i
            i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        return IMG[n]

    class Mat:
        def __init__(s, name):
            s.m = D.materials.new('PC_'+name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('OutputMaterial'); s._tc = None
        def n(s, k, **p):
            x = s.t.nodes.new('ShaderNode'+k)
            for a, v in p.items(): setattr(x, a, v)
            return x
        def put(s, sock, v):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            elif isinstance(v, (tuple, list)) and sock.type == 'RGBA' and len(v) == 3: sock.default_value = (*v, 1)
            else: sock.default_value = v
        def tc(s, w='Object'):
            if not s._tc: s._tc = s.n('TexCoord')
            return s._tc.outputs[w]
        def M(s, op, a, b=0., c=0., clamp=False):
            x = s.n('Math', operation=op, use_clamp=clamp)
            for i, v in enumerate((a, b, c)): s.put(x.inputs[i], v)
            return x.outputs[0]
        def mul(s, a, b): return s.M('MULTIPLY', a, b)
        def add(s, a, b): return s.M('ADD', a, b)
        def sat(s, a): return s.M('ADD', a, 0., clamp=True)
        def ramp(s, x, a, b, c=0., d=1.):
            r = s.n('MapRange', interpolation_type='SMOOTHSTEP')
            for i, v in enumerate((x, a, b, c, d)): s.put(r.inputs[i], v)
            return r.outputs[0]
        def mix(s, f, a, b):
            x = s.n('Mix', data_type='RGBA'); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]
        def noise(s, sc, det=4, rough=.55, dist=0., vec=None, stretch=None):
            v = vec or s.tc()
            if stretch: mp = s.n('Mapping'); mp.inputs['Scale'].default_value = stretch; s.put(mp.inputs[0], v); v = mp.outputs[0]
            x = s.n('TexNoise'); s.put(x.inputs['Vector'], v)
            for k, q in (('Scale', sc), ('Detail', det), ('Roughness', rough), ('Distortion', dist)): x.inputs[k].default_value = q
            return x.outputs[0]
        def img(s, name, data=True, vec=None, box=None, rot=0., ext='REPEAT'):
            x = s.n('TexImage', image=image(name, data), extension=ext, interpolation='Cubic' if box is None else 'Linear')
            if box: mp = s.n('Mapping'); mp.inputs['Scale'].default_value = (1/box,)*3; mp.inputs['Rotation'].default_value = (0, 0, rot); mp.inputs['Location'].default_value = (.31, .17, .43); s.put(mp.inputs[0], vec or s.tc()); s.put(x.inputs[0], mp.outputs[0]); x.projection = 'BOX'; x.projection_blend = .25
            else: s.put(x.inputs[0], vec or s.tc('UV'))
            return x.outputs[0]
        def rgb(s, c): x = s.n('SeparateColor'); s.put(x.inputs[0], c); return x.outputs[0], x.outputs[1], x.outputs[2]
        def attr(s, n): return s.n('Attribute', attribute_name=n).outputs['Fac']
        def ao(s, d, a=.95, b=.45):
            x = s.n('AmbientOcclusion', samples=4); x.inputs['Distance'].default_value = d; return s.ramp(x.outputs['AO'], a, b)
        def edge(s, a=.10, b=.27):
            v = s.n('SeparateXYZ'); s.put(v.inputs[0], s.tc('Normal')); q = [s.M('ABSOLUTE', o) for o in v.outputs[:3]]; return s.ramp(s.M('MAXIMUM', q[0], s.M('MAXIMUM', q[1], q[2])), 1-a, 1-b)
        def bump(s, h, dist, strength=1., nrm=None):
            x = s.n('Bump'); x.inputs['Distance'].default_value = dist; x.inputs['Strength'].default_value = strength; s.put(x.inputs['Height'], h)
            if nrm: s.put(x.inputs['Normal'], nrm)
            return x.outputs[0]
        def bsdf(s, color, rough, metal=0., normal=None, **k):
            b = s.n('BsdfPrincipled'); s.put(b.inputs['Base Color'], color); s.put(b.inputs['Roughness'], rough); s.put(b.inputs['Metallic'], metal)
            if normal: s.put(b.inputs['Normal'], normal)
            for a, v in k.items(): s.put(b.inputs[a.replace('_', ' ')], v)
            s.t.links.new(b.outputs[0], s.out.inputs[0]); s.b = b; return b.outputs[0]
        def mixsh(s, f, a, b): x = s.n('MixShader'); s.put(x.inputs[0], f); s.t.links.new(a, x.inputs[1]); s.t.links.new(b, x.inputs[2]); s.t.links.new(x.outputs[0], s.out.inputs[0]); return x.outputs[0]
    DUST = (.23, .205, .17)

    x = Mat('壳'); p, sc, du = x.rgb(x.img('grime', box=.08, rot=.5)); e = x.edge(); big = x.noise(38, 5, .6); fine = x.noise(5200, 2, .5)
    wear = x.sat(x.mul(e, x.ramp(big, .34, .66, .35, 1.))); crev = x.mul(x.ao(.0022), x.ramp(x.noise(330, 4, .65), .38, .60))
    c = x.mix(x.mul(big, .5), (.0125, .0125, .0135), (.021, .0205, .020)); c = x.mix(x.mul(wear, .40), c, (.060, .056, .052)); c = x.mix(x.sat(x.mul(x.ramp(sc, .18, .6), .55)), c, (.13, .125, .12)); c = x.mix(x.mul(x.ramp(du, .30, .8), .30), c, DUST); c = x.mix(x.mul(crev, .60), c, DUST)
    r = x.add(x.add(.60, x.mul(x.M('SUBTRACT', big, .5), .22)), x.add(x.mul(wear, -.27), x.add(x.mul(x.ramp(p, .15, .7), -.16), x.mul(crev, .3)))); x.bsdf(c, x.M('MINIMUM', r, 1.), normal=x.bump(x.add(x.mul(fine, x.M('SUBTRACT', 1., x.mul(wear, .85))), x.add(x.mul(sc, -1.6), x.mul(x.noise(420, 3), .5))), .00006, .55), Specular_IOR_Level=.42); CASE = x.m
    x = Mat('壳破口'); g_ = x.noise(900, 6, .72, .4); x.bsdf(x.mix(x.ramp(g_, .35, .7), (.030, .030, .031), (.115, .112, .108)), .82, normal=x.bump(g_, .0004, .9)); CHIP = x.m

    x = Mat('中框'); p, sc, du = x.rgb(x.img('grime', box=.06)); br = x.noise(1500, 3, .5, stretch=(1, 1, .04)); o_ = x.n('SeparateXYZ'); x.put(o_.inputs[0], x.tc()); hit = x.mul(x.ramp(x.M('DISTANCE' if False else 'ADD', o_.outputs[0], x.mul(o_.outputs[2], -1.)), .016, .032), x.ramp(x.noise(800, 5, .7), .40, .62))
    x.bsdf(x.mix(hit, x.mix(x.ramp(sc, .2, .7), (.115, .113, .118), (.33, .325, .32)), (.52, .505, .48)), x.add(x.add(.30, x.mul(br, .14)), x.mul(hit, .22)), 1., normal=x.bump(x.add(x.mul(br, .25), x.mul(x.noise(1300, 5, .7), x.mul(hit, 2.5))), .00012, .6)); FRAME = x.m
    x = Mat('黑胶'); x.bsdf((.006, .006, .006), .8); BLACK = x.m

    x = Mat('屏'); uv = x.tc('UV'); p, sc, du = x.rgb(x.img('glass')); mp = x.n('Mapping'); sx, sy = 70.9/67.3, 148.9/145.3; mp.inputs['Scale'].default_value = (sx, sy, 1); mp.inputs['Location'].default_value = ((1-sx)/2, (1-sy)/2, 0); x.put(mp.inputs[0], uv); pic = x.img('lock', False, mp.outputs[0], ext='CLIP'); lum = x.n('Value'); lum.name = lum.label = '亮度'; lum.outputs[0].default_value = 1.
    mask = x.attr('disp'); em = x.mix(mask, (0, 0, 0), pic); grease = x.ramp(p, .10, .85)
    base = x.mix(x.mul(grease, .055), (.0016, .0017, .0020), (.35, .34, .32)); base = x.mix(x.sat(x.mul(x.ramp(du, .25, .9), .5)), base, (.30, .28, .25)); base = x.mix(x.sat(x.mul(x.ramp(sc, .25, .9), .22)), base, (.5, .5, .5))
    r = x.add(.035, x.add(x.mul(grease, .30), x.add(x.mul(x.ramp(sc, .2, .8), .25), x.mul(du, .5)))); x.bsdf(base, x.M('MINIMUM', r, 1.), Specular_IOR_Level=.55, Emission_Color=em, Emission_Strength=x.mul(x.M('POWER', lum.outputs[0], 1.6), x.add(3.2, x.mul(grease, -.45))), normal=x.bump(sc, .00001, .35)); SCREEN = x.m
    x = Mat('裂纹玻璃'); l_, h_, s_ = x.rgb(x.img('crack', ext='CLIP')); fres = x.n('BsdfPrincipled'); fres.inputs['Base Color'].default_value = (.62, .66, .68, 1); x.put(fres.inputs['Roughness'], .22); x.put(fres.inputs['Normal'], x.bump(s_, .0004, 1.)); fres.inputs['Specular IOR Level'].default_value = 1.; fres.inputs['Coat Weight'].default_value = 1.; tr = x.n('BsdfTransparent'); x.mixsh(x.sat(x.add(x.mul(x.ramp(l_, .06, .55), .92), x.mul(h_, .20))), tr.outputs[0], fres.outputs[0]); CRACK = x.m
    x = Mat('镜头玻璃'); x.bsdf((.004, .005, .009), .03, Coat_Weight=1., Coat_Tint=(.5, .6, 1.)); LENS = x.m
    x = Mat('闪光灯'); x.bsdf((.75, .70, .52), .35); FLASH = x.m
    x = Mat('贴纸'); cc = x.img('sticker', False); p, sc, du = x.rgb(x.img('grime', box=.05)); x.bsdf(x.mix(x.mul(x.ramp(p, .2, .8), .35), cc, (.10, .085, .065)), x.add(.42, x.mul(p, .3)), normal=x.bump(x.add(x.noise(1500, 4, .6), x.mul(sc, -1.5)), .00006, .6)); STICK = x.m

    def rubber(name, floor):
        x = Mat(name); big = x.noise(60, 5, .62, .3); fine = x.noise(3000, 3, .6); p, sc, du = x.rgb(x.img('grime', box=.09)); o_ = x.n('SeparateXYZ'); x.put(o_.inputs[0], x.tc()); z = o_.outputs[2]
        c = x.mix(big, (.0135, .013, .0125), (.027, .0255, .024)); nrm = x.n('SeparateXYZ'); x.put(nrm.inputs[0], x.tc('Normal')); up = nrm.outputs[2]
        dust = x.mul(x.ramp(up, .25, .95), x.ramp(big, .36, .66, .15, .8)); dust = x.sat(x.add(dust, x.mul(x.ao(.006, .9, .35), x.ramp(x.noise(420, 4, .65), .40, .62, 0., .9)))); wet = 0.
        if floor: st, d2, wet = x.rgb(x.img('cupfloor')); dust = x.sat(x.add(x.mul(dust, .35), x.mul(d2, .8)))
        else:
            v_ = x.noise(105, 3, .5, .25, stretch=(1, 1, .055)); st = x.mul(x.ramp(v_, .64, .70), x.ramp(z, -.012, -.020)); st = x.add(st, x.mul(x.ramp(x.M('ABSOLUTE', x.add(v_, -.64)), .012, .0), x.ramp(z, -.012, -.02)))
        rub = x.mul(x.ramp(z, -.004, -.0008), x.ramp(big, .35, .6, .3, 1.)) if not floor else 0.
        c = x.mix(x.mul(dust, .46), c, DUST); c = x.mix(x.sat(x.mul(st, .85)), c, (.052, .023, .009)); r = x.add(.70, x.add(x.mul(dust, .2), x.add(x.mul(rub, -.30), x.add(x.mul(x.sat(st), -.28), x.mul(wet, -.32)))))
        x.bsdf(c, x.M('MAXIMUM', x.M('MINIMUM', r, 1.), .10), normal=x.bump(x.add(x.mul(fine, .5), x.add(x.mul(st, .9), x.add(x.mul(dust, .5), x.mul(sc, -.7)))), .00016, .55), Specular_IOR_Level=.4); return x.m
    RUB = rubber('橡胶', False); MATF = rubber('杯底垫', True)

    def coin_mat(name, c0, c1, cd):
        x = Mat(name); h = x.img('coins'); n = x.noise(420, 5, .65); hs = x.rgb(h)[0]; low = x.ramp(hs, .62, .36); tar = x.sat(x.add(x.mul(low, .75), x.mul(x.ramp(n, .42, .66), .55))); p, sc, du = x.rgb(x.img('grime', box=.04))
        x.bsdf(x.mix(tar, x.mix(x.ramp(sc, .15, .6), c0, c1), cd), x.add(.20, x.add(x.mul(tar, .32), x.mul(p, .15))), x.M('SUBTRACT', 1., x.mul(tar, .35)), normal=x.bump(x.add(hs, x.mul(sc, -.12)), .00030, .9)); return x.m
    SILV = coin_mat('镍币', (.56, .545, .52), (.80, .79, .77), (.115, .10, .082)); COPP = coin_mat('铜币', (.36, .155, .075), (.66, .33, .19), (.075, .036, .022))

    def paper(name, color, emboss=False, back=None, metal=None):
        x = Mat(name); c = color(x); n = x.noise(260, 5, .6); h = x.mul(x.noise(1400, 4, .6), .6); trans = .35
        if emboss: u_ = x.n('Mapping'); u_.inputs['Scale'].default_value = (62, 62, 62); x.put(u_.inputs[0], x.tc('UV')); vo = x.n('TexVoronoi'); vo.inputs['Randomness'].default_value = 0.; x.put(vo.inputs[0], u_.outputs[0]); h = x.add(h, x.mul(x.ramp(vo.outputs[0], .16, .34), .9))
        nm = x.bump(h, .00010 if not emboss else .00022, .6); a = x.bsdf(c, .88 if metal is None else .42, normal=nm, Specular_IOR_Level=.25 if metal is None else .5)
        if metal is None: tl = x.n('BsdfTranslucent'); x.put(tl.inputs[0], c); x.put(tl.inputs[1], nm); x.mixsh(trans, a, tl.outputs[0])
        else: b = x.n('BsdfPrincipled'); x.put(b.inputs['Base Color'], (.80, .80, .79)); b.inputs['Metallic'].default_value = 1.; x.put(b.inputs['Roughness'], x.add(.20, x.mul(n, .22))); x.put(b.inputs['Normal'], x.bump(x.noise(900, 5, .65), .00025, .7)); x.mixsh(x.n('NewGeometry').outputs['Backfacing'], a, b.outputs[0])
        return x.m
    def tissue_c(x): st = x.ramp(x.noise(48, 5, .6, .5), .56, .64); ed = x.mul(x.ramp(x.M('ABSOLUTE', x.add(x.noise(48, 5, .6, .5), -.565)), .018, .0), .5); return x.mix(x.sat(x.add(x.mul(st, .42), ed)), x.mix(x.noise(90, 4), (.70, .685, .655), (.80, .79, .765)), (.36, .205, .10))
    TISS = paper('纸巾', tissue_c, True); RECP = paper('小票', lambda x: x.img('receipt', False)); WRAP = paper('糖纸', lambda x: x.img('wrapper', False), metal=1)
    x = Mat('碎屑'); inf = x.attr('tone'); x.bsdf(x.mix(inf, (.10, .055, .028), (.46, .38, .27)), .8); CRUMB = x.m
    x = Mat('棉絮'); x.bsdf((.42, .41, .40), .9); LINT = x.m

    def piano(name, uvmap, tint=(.0030, .0030, .0034)):
        x = Mat(name); p, sc, du = x.rgb(x.img('panel') if uvmap else x.img('grime', box=.05)); p = x.ramp(p, .06, .75); sw = x.ramp(sc, .05, .75); d_ = x.ramp(du, .16, .8)
        if not uvmap: d_ = x.mul(d_, .3)
        crev = x.mul(x.ao(.0016, .9, .4), x.ramp(x.noise(700, 4, .65), .38, .58)); d_ = x.sat(x.add(d_, x.mul(crev, .7)))
        c = x.mix(x.mul(p, .030), tint, (.45, .43, .40)); c = x.mix(x.mul(sw, .16), c, (.40, .40, .40)); c = x.mix(x.mul(d_, .55), c, DUST)
        wav = x.noise(55, 2, .4); x.bsdf(c, x.M('MINIMUM', x.add(.045, x.add(x.mul(p, .26), x.add(x.mul(sw, .20), x.mul(d_, .55)))), 1.), normal=x.bump(sw, .000012, .7, x.bump(wav, .00006, .5)), Specular_IOR_Level=.5); return x.m
    PIANO = piano('钢琴漆', True); PKEY = piano('键漆', False, (.0065, .0065, .0070))

    x = Mat('滚花金属'); cav = x.attr('cav'); n = x.noise(520, 5, .65); big = x.noise(70, 3); gr = x.sat(x.mul(x.ramp(cav, .30, .85), x.ramp(n, .28, .56, .35, 1.))); pol = x.mul(x.ramp(cav, .22, .02), x.ramp(big, .36, .60, .30, 1.)); p, sc, du = x.rgb(x.img('grime', box=.03))
    c = x.mix(pol, (.105, .103, .108), (.50, .485, .465)); c = x.mix(x.mul(gr, .85), c, (.085, .070, .052)); x.bsdf(c, x.add(x.add(.34, x.mul(pol, -.16)), x.add(x.mul(gr, .5), x.mul(p, .12))), x.M('SUBTRACT', 1., x.mul(gr, .9)), normal=x.bump(x.add(x.mul(n, .4), x.mul(sc, -.8)), .00005, .6)); KNURL = x.m
    x = Mat('亮边'); cav = x.attr('cav'); p, sc, du = x.rgb(x.img('grime', box=.03)); n = x.noise(300, 5, .65); x.bsdf(x.mix(x.sat(x.add(x.mul(cav, .8), x.mul(x.ramp(n, .55, .72), .25))), (.60, .59, .575), (.12, .105, .085)), x.add(.13, x.add(x.mul(p, .28), x.mul(sc, .22))), 1., normal=x.bump(x.mul(sc, -1.), .00003, .6)); RIM = x.m
    x = Mat('旋钮帽'); o_ = x.n('SeparateXYZ'); x.put(o_.inputs[0], x.tc()); rad = x.M('SQRT', x.add(x.mul(o_.outputs[0], o_.outputs[0]), x.mul(o_.outputs[2], o_.outputs[2]))); cb = x.n('CombineXYZ'); x.put(cb.inputs[0], rad); lathe = x.noise(5200, 2, .5, vec=cb.outputs[0]); p, sc, du = x.rgb(x.img('grime', box=.045, rot=.8)); p = x.ramp(p, .1, .7); d_ = x.mul(x.ramp(rad, .0128, .0146), x.ramp(x.noise(600, 4, .65), .40, .60))
    c = x.mix(x.mul(p, .06), (.012, .012, .013), (.4, .38, .35)); c = x.mix(x.mul(x.ramp(sc, .15, .7), .25), c, (.45, .45, .45)); c = x.mix(x.mul(d_, .6), c, DUST); x.bsdf(c, x.add(.24, x.add(x.mul(p, .22), x.mul(d_, .5))), normal=x.bump(x.add(lathe, x.mul(sc, -.5)), .000020, .6)); CAP = x.m
    x = Mat('白刻线'); n = x.noise(1500, 4, .7); x.bsdf(x.mix(x.ramp(n, .42, .60), (.62, .62, .60), (.20, .185, .16)), .6, Emission_Color=(.75, .88, 1.), Emission_Strength=.28); INLAY = x.m
    def glow(name, colr, s, worn=True):
        x = Mat(name); n = x.noise(150, 2); w = x.ramp(x.noise(1700, 4, .7), .30, .44, .35, 1.) if worn else 1.; x.bsdf((.02, .02, .02), .4, Emission_Color=colr, Emission_Strength=x.mul(x.mul(x.ramp(n, .30, .70, .62, 1.12), w), s)); return x.m
    LEG = glow('背光字', (.80, .90, 1.), .95); DIG = glow('段码亮', (.72, .90, 1.), 3.0, False); BLUE = glow('冷端', (.10, .35, 1.), 1.3, False); RED = glow('热端', (1., .12, .04), 1.3, False); AMB = glow('琥珀灯', (1., .40, .05), 2.6, False)
    x = Mat('段码暗'); x.bsdf((.0060, .0064, .0072), .5, Emission_Color=(.72, .90, 1.), Emission_Strength=.006); GHOST = x.m
    x = Mat('屏底'); x.bsdf((.0022, .0024, .0028), .55); LCD = x.m
    x = Mat('茶窗玻璃'); p, sc, du = x.rgb(x.img('grime', box=.05, rot=1.1)); fr = x.n('Fresnel'); fr.inputs[0].default_value = 1.5; gl = x.n('BsdfGlossy'); x.put(gl.inputs['Roughness'], x.add(.04, x.add(x.mul(p, .24), x.mul(sc, .2)))); tr = x.n('BsdfTransparent'); tr.inputs[0].default_value = (.68, .70, .73, 1); df = x.n('BsdfDiffuse'); x.put(df.inputs[0], DUST); a = x.mixsh(fr.outputs[0], tr.outputs[0], gl.outputs[0]); x.mixsh(x.sat(x.add(x.mul(x.ramp(du, .3, .9), .20), x.add(x.mul(sc, .06), x.mul(p, .012)))), a, df.outputs[0]); WIN = x.m

    def empty(name, parent=None, mat=None):
        o = D.objects.new(name, None); o.empty_display_size = .02; col.objects.link(o)
        if parent: o.parent = parent
        if mat is not None: o.matrix_basis = mat
        return o
    def mesh(name, vs, fs, mats, parent, mi=None, uv=None, smooth=True, attrs=None, face=True, sharp=35, loc=(0, 0, 0)):
        """render script"""
        me = D.meshes.new(name); T = (FACE if face else Matrix()) @ Matrix.Scale(mm, 4); a = np.asarray(vs, float); a = np.c_[a, np.ones(len(a))] @ np.array(T).T; me.from_pydata(a[:, :3].tolist(), [], [tuple(int(i) for i in f) for f in fs])
        for m in mats if isinstance(mats, (list, tuple)) else [mats]: me.materials.append(m)
        if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, 'i'))
        me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth) if isinstance(smooth, bool) else np.asarray(smooth, bool))
        if uv is not None: u = me.uv_layers.new(name='UV'); li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li); u.data.foreach_set('uv', np.asarray(uv, 'f')[li].ravel())
        for k, v in (attrs or {}).items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, 'f'))
        if sharp and smooth is True: me.set_sharp_from_angle(angle=math.radians(sharp))
        me.update(); o = D.objects.new(name, me); col.objects.link(o); o.parent = parent; o.location = loc; return o
    def rrect(w, h, r, n=14, sub=1, cx=0, cy=0, p=2.25):
        """render script"""
        P = []; q = [(w/2-r, -h/2+r, -pi/2), (w/2-r, h/2-r, 0), (-w/2+r, h/2-r, pi/2), (-w/2+r, -h/2+r, pi)]
        for i, (x, y, a) in enumerate(q):
            for k in range(n+1): t = a+pi/2*k/n; c, s = math.cos(t), math.sin(t); P.append((cx+x+r*math.copysign(abs(c)**(2/p), c), cy+y+r*math.copysign(abs(s)**(2/p), s)))
            x2, y2, a2 = q[(i+1) % 4]; A = P[-1]; c, s = math.cos(a2), math.sin(a2); B = (cx+x2+r*round(c), cy+y2+r*round(s))
            for k in range(1, sub): P.append((A[0]+(B[0]-A[0])*k/sub, A[1]+(B[1]-A[1])*k/sub))
        return P
    def loft(rings, cap0=True, cap1=True, closed=False):
        """render script"""
        n = len(rings[0][0]); vs = [(x, y, z) for P, z in rings for x, y in P]; fs = []; m = len(rings)
        for i in range(m if closed else m-1):
            a, b = i*n, ((i+1) % m)*n
            for k in range(n): k2 = (k+1) % n; fs.append((a+k, a+k2, b+k2, b+k))
        if cap0: fs.append(tuple(range(n-1, -1, -1)))
        if cap1: fs.append(tuple((m-1)*n+k for k in range(n)))
        return vs, fs
    def plate(name, outer, holes, z0, z1, bev, mat, parent, uv=None, loc=(0, 0, 0), res=3):
        """render script"""
        cu = D.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = (z1-z0)/2-bev; cu.bevel_depth = bev; cu.bevel_resolution = res; cu.offset = -bev
        for P in [outer, *holes]:
            s = cu.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u = True
            for i, (x, y) in enumerate(P): s.points[i].co = (x, y, 0, 1)
        t = D.objects.new('t', cu); bpy.context.scene.collection.objects.link(t); dg = bpy.context.evaluated_depsgraph_get(); me = D.meshes.new_from_object(t.evaluated_get(dg)); D.objects.remove(t); D.curves.remove(cu)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); vs = [(v.co.x, v.co.y, v.co.z+(z0+z1)/2) for v in bm.verts]; fs = [[v.index for v in f.verts] for f in bm.faces]; fl = [abs(f.normal.z) < .9995 for f in bm.faces]; bm.free(); D.meshes.remove(me)
        return mesh(name, vs, fs, mat, parent, uv=[uv(x, y) for x, y, _ in vs] if uv else None, smooth=fl, loc=loc)
    def ribbon(paths, w, z):
        """render script"""
        vs, fs = [], []
        for P in paths:
            P = [V(p) for p in P]; i0 = len(vs)
            for i, q in enumerate(P):
                a = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized(); nn = V((-a.y, a.x))*w/2; vs += [(*(q+nn), z), (*(q-nn), z)]
            fs += [(i0+2*i, i0+2*i+1, i0+2*i+3, i0+2*i+2) for i in range(len(P)-1)]
        return vs, fs
    FNT = {}
    def text(name, body, size, x, y, z, mat, parent, font='NotoSansSC-Bold.otf', loc=(0, 0, 0)):
        f = FNT.setdefault(font, None) or D.fonts.load(os.path.join(FONT, font)); FNT[font] = f; cu = D.curves.new(name, 'FONT'); cu.body = body; cu.font = f; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 3
        t = D.objects.new('t', cu); bpy.context.scene.collection.objects.link(t); me = D.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(t); D.curves.remove(cu); vs = [v.co.copy() for v in me.vertices]; fs = [list(p.vertices) for p in me.polygons]; D.meshes.remove(me)
        c = [(min(v[i] for v in vs)+max(v[i] for v in vs))/2 for i in (0, 1)]; return mesh(name, [(v.x-c[0]+x, v.y-c[1]+y, z) for v in vs], fs, mat, parent, smooth=False, loc=loc)
    def boolean(o, cutter):

        cm = cutter.data.materials[0]; i = o.data.materials.find(cm.name)
        if i < 0: o.data.materials.append(cm); i = len(o.data.materials)-1
        while len(cutter.data.materials) <= i: cutter.data.materials.append(cm)
        cutter.data.polygons.foreach_set('material_index', np.full(len(cutter.data.polygons), i, 'i')); cutter.data.update()
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'MANIFOLD'; m.object = cutter; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        me = D.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg); o.modifiers.clear(); o.data = me; bpy.context.view_layer.update(); D.objects.remove(cutter)
    ROOT = empty(NAME+'_ROOT')

    PH = empty('手机_ROOT', ROOT); W, H, T_ = 71.5, 149.6, 8.2; oy = 1.8+H/2; cw, ch, cr = 75.1, 153.2, 13.6
    rr = lambda dw, n=14, sub=6: rrect(W+dw, H+dw, 12+dw/2, n, sub, 0, oy)
    vs, fs = loft([(rr(-1.0), -T_), (rr(-.35), -T_+.18), (rr(0), -T_+.65), (rr(0), -.95), (rr(-.12), -.62), (rr(-.42), -.42), (rr(-.62), -.40)]); mesh('手机_中框', vs, fs, FRAME, PH)

    g_ = [(rr(-.60, 18, 14), -.55), (rr(-.62, 18, 14), -.32), (rr(-.80, 18, 14), -.14), (rr(-1.2, 18, 14), -.035), (rr(-1.9, 18, 14), 0.), (rr(-4.19, 18, 14), 0.), (rr(-4.21, 18, 14), 0.)]
    vs, fs = loft(g_, cap0=False); n_ = len(g_[0][0]); a = np.array(vs); mesh('手机_屏', vs, fs, SCREEN, PH, uv=np.c_[a[:, 0]/70.9+.5, (a[:, 1]-oy)/148.9+.5], attrs={'disp': [0]*(6*n_)+[1]*n_}, sharp=None)

    S_ = 30; x0, y1 = -W/2+.55, oy+H/2-.55; cg = [(x0+S_*i/24, y1-S_*j/24, .012) for j in range(25) for i in range(25)]; inside = lambda x, y: not (x < -W/2+12 and y > oy+H/2-12 and math.hypot(x+W/2-12, y-oy-H/2+12) > 11.35)
    cf = [f for f in [(j*25+i, j*25+i+25, j*25+i+26, j*25+i+1) for j in range(24) for i in range(24)] if all(inside(*cg[k][:2]) for k in f)]; mesh('手机_裂纹', cg, cf, CRACK, PH, uv=[((x-x0)/S_, 1-(y1-y)/S_) for x, y, _ in cg]).visible_shadow = False

    cc = lambda dw, n=14, sub=8: rrect(cw+dw, ch+dw, cr+dw/2, n, sub, 0, ch/2); zi = -T_-.10; zb = zi-1.55
    ins = lambda d: rr(d); ring = [(cc(-8), zb-.0), (cc(-2.6), zb), (cc(-1.5), zb+.10), (cc(-.75), zb+.36), (cc(-.22), zb+.85), (cc(0), zb+1.6), (cc(.16), zb+4.5), (cc(.05), -1.2), (cc(-.10), -.10), (cc(-.42), .52), (cc(-.95), .82), (cc(-1.7), .90), (cc(-2.5), .84), (cc(-3.05), .58), (cc(-3.35), .10), (cc(-3.4), .03), (rr(.16, 14, 8), -.45), (rr(.16, 14, 8), zi+.5), (rr(-.6, 14, 8), zi), (rr(-6, 14, 8), zi)]
    ring = [(cc(-8), zb), *ring[1:]]
    vs, fs = loft(ring); case = mesh('手机_壳', vs, fs, [CASE], PH)
    def cutter(P, z0, z1, mat=CASE, r=0):
        v, f = loft([(P, z0), (P, z1)]); o = mesh('cut', v, f, mat, PH, smooth=False); return o
    boolean(case, cutter(rrect(26, 42, 9, 10, 1, W/2-3.8-13-.6, oy+H/2-4-21), zb-2, zi+1))
    def slot(x, w, h=2.6): v, f = loft([(rrect(w, h, h/2-.01, 8, 1, x, -4.4), -3), (rrect(w, h, h/2-.01, 8, 1, x, -4.4), 6)]); v = [(a, c, b) for a, b, c in v]; o = mesh('cut', v, [q[::-1] for q in f], CASE, PH, smooth=False); return o
    boolean(case, slot(0, 12.5, 5.2))
    for s in (-1, 1): boolean(case, slot(s*19, 15.5, 2.9))

    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); cx, cy, cz = cw/2-.9, 1.6, -1.1
    for v in bm.verts:
        q = v.co.copy(); d = 1+.17*mnoise.noise(q*1.6+V((3, 1, 7)))+.10*mnoise.noise(q*4.1)+.045*mnoise.noise(q*11)+.02*mnoise.noise(q*27); v.co = V((q.x*6.2, q.y*7.6, q.z*5.0))*d+V((cx, cy, cz))
    v_ = [v.co[:] for v in bm.verts]; f_ = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); boolean(case, mesh('cut', v_, f_, CHIP, PH))
    def tidy(o, ang=38):
        me = o.data; me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(ang)); bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index: e.smooth = False
        bm.to_mesh(me); bm.free()
    tidy(case)

    for nm, sx, y, ln in (('电源', 1, 103, 17), ('音量加', -1, 112, 11.5), ('音量减', -1, 97, 11.5)):
        v, f = loft([(rrect(3.4-i, ln-i, (3.4-i)/2-.01, 8, 1), z) for i, z in ((0, 0), (.05, .28), (.35, .52), (1.0, .62), (1.7, .60))]); v = [(sx*(cw/2-.05+c), y+b, -4.4-sx*a) for a, b, c in v]; mesh('手机_键_'+nm, v, f, CASE, PH)

    Lx, Ly = W/2-3.8-13-.6, oy+H/2-4-21
    v, f = loft([(rrect(23.4, 39.4, 7.8, 10, 1, Lx, Ly), -T_), (rrect(23.4, 39.4, 7.8, 10, 1, Lx, Ly), -T_-.75), (rrect(22.6, 38.6, 7.5, 10, 1, Lx, Ly), -T_-.95), (rrect(22, 38, 7.3, 10, 1, Lx, Ly), -T_-.96)]); mesh('手机_镜头台', v, [q[::-1] for q in f], FRAME, PH)
    circ = lambda r, x=0, y=0, n=48: [(x+r*math.cos(t*2*pi/n), y+r*math.sin(t*2*pi/n)) for t in range(n)]
    for i, y in enumerate((Ly+9.4, Ly-7.0)):
        v, f = loft([(circ(r, Lx+.8, y), -T_-z) for r, z in ((7, .9), (7, 2.1), (6.7, 2.4), (6.1, 2.4), (5.9, 2.1))], cap1=False); mesh(f'手机_镜头圈{i}', v, [q[::-1] for q in f], FRAME, PH); v, f = loft([(circ(5.95, Lx+.8, y), -T_-2.0), (circ(3.2, Lx+.8, y), -T_-2.18), (circ(1.2, Lx+.8, y), -T_-2.22)]); mesh(f'手机_镜片{i}', v, [q[::-1] for q in f], LENS, PH)
    v, f = loft([(circ(2.3, Lx-7.2, Ly+16), -T_-.9), (circ(2.1, Lx-7.2, Ly+16), -T_-1.1)]); mesh('手机_闪光灯', v, [q[::-1] for q in f], FLASH, PH)

    N_ = 96; sx_, sy_, sr = -7.5, 46., 13.; vs = []; uv = []
    for j in range(13):
        for i in range(N_):
            t = i/N_*2*pi; e_ = 1-(.018*(mnoise.noise(V((math.cos(t)*4, math.sin(t)*4, 2)))+.6*mnoise.noise(V((math.cos(t)*15, math.sin(t)*15, 5))))+.12*max(0, 1-abs((t-5.35+pi) % (2*pi)-pi)/.24)); q = j/12*sr*e_; a, b = q*math.cos(t), q*math.sin(t); lift = .9*max(0, (q/sr-.80)/.2)**2*math.exp(-((((t-.85+pi) % (2*pi))-pi)/.35)**2)
            vs.append((sx_-a, sy_+b, zb-.07-lift)); uv.append((.5+a/sr/2, .5+b/sr/2))
    fs = [(j*N_+i, (j+1)*N_+i, (j+1)*N_+(i+1) % N_, j*N_+(i+1) % N_) for j in range(12) for i in range(N_)]; o = mesh('手机_贴纸', vs, [q[::-1] for q in fs], STICK, PH, uv=uv, sharp=None)

    CU = empty('杯架_ROOT', ROOT); L_ = 50.
    def stad(r, n=40, sub=16, waist=0., rib=0.):
        """render script"""
        P = []
        for s in (1, -1):
            for k in range(n+1): t = pi*k/n; P.append((s*r*math.cos(t), s*(L_+r*math.sin(t))))
            for k in range(1, sub): P.append((-s*r, s*L_*(1-2*k/sub)))
        Q = []; c = 0
        for i, (x, y) in enumerate(P):
            w = waist*math.exp(-(y/9.)**4); d = w+rib*(.5+.5*math.cos(i/len(P)*2*pi*56)); nx, ny = (x, y-math.copysign(L_, y)) if abs(y) > L_ else (x, 0); l = math.hypot(nx, ny) or 1; Q.append((x-nx/l*d, y-ny/l*d))
        return Q
    st = lambda r, w=0., b=0.: stad(r, 80, 44, w, b)
    prof = [(39.2, -3.2, 0, 0), (40.3, -2.2, 0, 0), (40.5, -1.1, 0, 0), (40.2, -.35, 0, 0), (39.5, 0, 0, 0), (38.6, .05, 0, 0), (37.9, -.25, 0, 0), (37.4, -.95, 0, 0), (37.15, -2.2, 0, 0), (37.0, -5, 0, 0), (36.9, -8, .8, 0), (36.8, -9.5, 3.2, 0), (36.7, -10.6, 5.2, .35), (36.6, -12, 6.2, .75), (36.2, -22, 6.6, .8), (35.7, -34, 6.8, .8), (35.2, -46, 6.8, .8), (34.9, -53, 6.8, .7), (34.6, -56.5, 6.8, .2), (34.0, -60, 6.8, 0), (32.8, -62.6, 6.8, 0), (31, -64.2, 6.8, 0), (28.5, -65, 6.8, 0)]
    v, f = loft([(st(r, w, b), z) for r, z, w, b in prof], False, False); mesh('杯架_橡胶内胆', v, [q[::-1] for q in f], RUB, CU, face=False, sharp=50)

    nx, ny = 77, 187; X = np.linspace(-34.2, 34.2, nx); Y = np.linspace(-84.2, 84.2, ny); gx, gy = np.meshgrid(X, Y); r = np.hypot(gx, np.maximum(np.abs(gy)-0, 0)*0+np.minimum(np.abs(gy-50), np.abs(gy+50))); bar = lambda d, w, k: np.clip((w-np.abs(d))/k+.5, 0, 1)
    h = -65.6+.9*np.maximum.reduce([bar(r-q, .85, .75) for q in (8, 13.5, 19, 24.5, 30)])*(r < 33)+.7*np.clip((4.2-r)/.8, 0, 1); dd = np.hypot(gx, np.maximum(np.abs(gy)-L_, 0)); h += 6*np.clip((dd-30.5)/4.5, 0, 1)**2; ok = dd < 34.6
    q = lambda j, i: j*nx+i; fs = [(q(j, i), q(j, i+1), q(j+1, i+1), q(j+1, i)) for j in range(ny-1) for i in range(nx-1) if ok[j, i] and ok[j+1, i+1] and ok[j, i+1] and ok[j+1, i]]; vs = np.c_[gx.ravel(), gy.ravel(), h.ravel()]; used = sorted({k for f in fs for k in f}); re = {k: i for i, k in enumerate(used)}
    floor = mesh('杯架_杯底垫', vs[used], [[re[k] for k in f] for f in fs], MATF, CU, uv=np.c_[vs[used][:, 1]/190+.5, -vs[used][:, 0]/90+.5], face=False, sharp=None)
    def floor_z(x, y): return -65.6+.9

    def coin(name, dia, th, mat, uvc, loc, rot, reeds):
        n = 160; prof_ = [(.0, -th/2), (dia/2-1.5, -th/2), (dia/2-1.2, -th/2-.0), (dia/2-.25, -th/2), (dia/2, -th/2+.2), (dia/2, th/2-.2), (dia/2-.25, th/2), (dia/2-1.5, th/2), (0, th/2)]; vs = []; uv = []
        for r_, z in prof_[1:-1]:
            for i in range(n): t = i/n*2*pi; k = r_-(.14*(i % 2) if reeds and r_ > dia/2-.01 else 0); vs.append((k*math.cos(t), k*math.sin(t), z)); s = 1 if z > 0 else -1; uv.append((uvc+.25*r_/(dia/2)*math.cos(t)*.985, .5+s*.5*r_/(dia/2)*math.sin(t)*.985))
        m_ = len(prof_)-2; fs = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m_-1) for i in range(n)]+[tuple(range(n-1, -1, -1)), tuple((m_-1)*n+i for i in range(n))]
        o = mesh(name, vs, fs, mat, CU, uv=uv, face=False, sharp=40); o.location = V(loc)*mm; o.rotation_euler = rot; return o
    zc = -64.7
    def lean(ax, ay, adir, dist, dia, th, bth, bdia):
        """render script"""
        a = math.radians(adir); th_ = math.atan2(bth, dia/2+dist-bdia/2); return (ax+dist*math.cos(a), ay+dist*math.sin(a), zc+dia/2*math.sin(th_)+th/2+.03), (0, th_, a)
    coin('硬币_25分_a', 24.26, 1.75, SILV, .25, (-13, 34, zc+.9), (0, 0, 2.2), 1); coin('硬币_25分_b', 24.26, 1.75, SILV, .25, *lean(-13, 34, -52, 15.5, 24.26, 1.75, 1.78, 24.26), 1); coin('硬币_1分_a', 19.05, 1.52, COPP, .75, *lean(-13, 34, 98, 15., 19.05, 1.52, 1.78, 24.26), 0)
    coin('硬币_1分_b', 19.05, 1.52, COPP, .75, (19.8, 23.5, zc+.8), (0, 0, 1.3), 0); coin('硬币_10分', 17.91, 1.35, SILV, .25, *lean(19.8, 23.5, -100, 12.5, 17.91, 1.35, 1.56, 19.05), 1)
    az = math.radians(-18); ph_ = math.radians(63); coin('硬币_25分_c', 24.26, 1.75, SILV, .25, (26.3*math.cos(az), 50+26.3*math.sin(az), zc+11.6), (0, -ph_, az), 1)

    def crumple(w, h, nu, nv, folds, rad, soft, seed, squash=(1, 1, 1), relax=0):
        rg = np.random.RandomState(seed); u, v = np.meshgrid(np.linspace(-.5, .5, nu), np.linspace(-.5, .5, nv)); P = np.c_[u.ravel()*w, v.ravel()*h, np.zeros(nu*nv)]; P[:, 2] += 1.2*np.sin(P[:, 0]/9+seed)*np.cos(P[:, 1]/11)
        for i in range(folds):
            n = rg.normal(size=3); n[2] *= .8 if i > 3 else .35; n /= np.linalg.norm(n); d = P @ n; c = np.median(d); lim = rad*rg.uniform(.62, 1.12); e = d-c-lim; s = soft*rg.uniform(.6, 1.6); over = s*np.logaddexp(0, e/s); P -= (2*over)[:, None]*n*rg.uniform(.80, .99)
        G = P.reshape(nv, nu, 3)
        for _ in range(relax): G[1:-1, 1:-1] = .5*G[1:-1, 1:-1]+.125*(G[:-2, 1:-1]+G[2:, 1:-1]+G[1:-1, :-2]+G[1:-1, 2:])
        P = G.reshape(-1, 3)*np.array(squash); P -= (P.min(0)+P.max(0))/2; fs = [(j*nu+i, j*nu+i+1, (j+1)*nu+i+1, (j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)]; return P, fs, np.c_[u.ravel()+.5, v.ravel()+.5]
    def btree(o, off=V()): return BVHTree.FromPolygons([o.matrix_world @ v.co+off for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    def drop(o, x, y, z0, z1, on):
        """render script"""
        o.location = V((x, y, z0))*mm; bpy.context.view_layer.update(); T_on = [btree(q) for q in on]; d = 0
        while z0-d > z1 and not any(btree(o, V((0, 0, -(d+.3)*mm))).overlap(t) for t in T_on): d += .3
        o.location.z = (z0-d-.35)*mm; bpy.context.view_layer.update(); print('落', o.name, round(z0-d, 1))
    inner = [D.objects[n] for n in ('杯架_橡胶内胆', '杯架_杯底垫')]
    P, fs, uv = crumple(104, 104, 104, 104, 26, 21, .35, 31, relax=2); P *= 40/max(np.ptp(P[:, 0]), np.ptp(P[:, 1])); ti = mesh('纸巾团', P, fs, TISS, CU, uv=uv, face=False, sharp=None); ti.rotation_euler = (0, 0, .7); drop(ti, 8, 60, -25, -60, inner+[o for o in CU.children if o.name.startswith('硬币')])
    P, fs, uv = crumple(40, 46, 74, 84, 9, 13.5, .10, 57); wr = mesh('糖纸', P, fs, WRAP, CU, uv=uv, face=False, sharp=None); wr.rotation_euler = (.5, -.25, 2.0); drop(wr, -5, 38, 10, -60, inner+[ti]+[o for o in CU.children if o.name.startswith('硬币')])

    nu, nv = 40, 90; vs = []; uv = []
    for j in range(nv):
        for i in range(nu):
            u, v = i/(nu-1), j/(nv-1); zz = -62+v*96; rad_ = 32.0+2.6*min(1, (zz+62)/55); up_ = max(0, zz-2); flat = 1+up_*.018; t = (u-.5)*57/(rad_*flat); x_ = rad_*flat*math.sin(t); y_ = rad_*flat*math.cos(t)-rad_*(flat-1)+.10*up_-.012*up_**2+.5*math.sin(v*9+u*4)*min(1, up_/9)-.9*math.exp(-abs(v-.44)/.02); vs.append((x_, y_, zz-.006*up_**2)); uv.append((u, v))
    rc = mesh('停车小票', vs, [(j*nu+i, j*nu+i+1, (j+1)*nu+i+1, (j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)], RECP, CU, uv=uv, face=False, sharp=None); rc.location = V((0, 50, 0))*mm; rc.rotation_euler = (0, 0, math.radians(178-90))

    bm = bmesh.new(); tone = bm.verts.layers.float.new('tone')
    for i in range(260):
        side = 50 if R.random() < .62 else -50; a = R.uniform(0, 2*pi); q = R.choice((R.uniform(27, 33), R.uniform(0, 31))); x_, y_ = q*math.cos(a), side+q*math.sin(a)
        if abs(y_) < 4: continue
        s = .22+.85*R.random()**3.2; ed_ = max(0, (q-30.5)/4.5); r0 = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s); tn = R.random(); M_ = Matrix.Translation((x_, y_, zc+6*ed_**2-.4+s*.55)) @ Euler((R.uniform(0, 3), R.uniform(0, 3), 0)).to_matrix().to_4x4() @ Matrix.Diagonal((1, R.uniform(.5, 1), R.uniform(.4, .8), 1))
        for v in r0['verts']: v.co = M_ @ (v.co*(1+.35*mnoise.noise(v.co*3+V((i, 0, 0))))); v[tone] = tn
    vs = [v.co[:] for v in bm.verts]; tn = [v[tone] for v in bm.verts]; fs = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); mesh('杯底碎屑', vs, fs, CRUMB, CU, attrs={'tone': tn}, face=False, smooth=False)
    def fibres(name, starts, parent, face, rad=.035):
        vs, fs = [], []
        for (x_, y_, z_, ln) in starts:
            t = R.uniform(0, 6.28); w = 0; n = 22; i0 = len(vs)
            for i in range(n):
                w = .8*w+R.gauss(0, .10); t += w; x_ += ln/n*math.cos(t); y_ += ln/n*math.sin(t); zz = z_+rad+.35*math.sin(i/n*pi)*R.uniform(.6, 1.)
                for k in range(4): a = k*pi/2; vs.append((x_-rad*math.sin(t)*math.cos(a), y_+rad*math.cos(t)*math.cos(a), zz+rad*math.sin(a)))
            fs += [(i0+4*i+k, i0+4*i+(k+1) % 4, i0+4*i+4+(k+1) % 4, i0+4*i+4+k) for i in range(n-1) for k in range(4)]
        return mesh(name, vs, fs, LINT, parent, face=face, sharp=None)
    fibres('杯架_棉絮', [(R.choice((-1, 1))*38.8, R.uniform(-50, 50), .02, R.uniform(3, 8)) for _ in range(7)]+[(R.uniform(-20, 20), R.uniform(30, 70), zc+.3, R.uniform(5, 11)) for _ in range(6)], CU, False)

    AC = empty('空调_ROOT', ROOT, (CAB.inverted() @ CLIMATE_IN_CAB @ FACE.inverted()))
    Wd = lambda cx: rrect(33, 17, 1.6, 6, 1, cx, 0, 2); fanw = rrect(74, 9.2, 1.2, 6, 1, 0, 9.2+.2, 2); keyw = rrect(115.4, 17.0, 1.8, 6, 1, 0, -10.2, 2)
    plate('空调_面板', rrect(308, 52, 4.5, 12, 1), [circ(20.3, s*128, 0, 96)[::-1] for s in (-1, 1)]+[Wd(-80)[::-1], Wd(80)[::-1], fanw[::-1], keyw[::-1]], -4, 0, .45, PIANO, AC, uv=lambda x, y: (x/308+.5, y/52+.5))
    plate('空调_底板', rrect(304, 48, 3, 6, 1), [], -7.5, -4.6, .2, BLACK, AC)
    for s in (-1, 1): v, f = loft([(circ(20.3, s*128, 0, 96), -.6), (circ(20.1, s*128, 0, 96), -4.6)], False, False); mesh(f'空调_旋钮井{"左右"[s > 0]}', v, [q[::-1] for q in f], BLACK, AC)
    for nm, P_ in (('左', Wd(-80)), ('右', Wd(80)), ('中', fanw)): c_ = np.mean(P_, 0); mesh(f'空调_窗底_{nm}', [(*(c_+(np.array(p)-c_)*1.02), -1.75) for p in P_], [range(len(P_))], LCD, AC, smooth=False); mesh(f'空调_窗片_{nm}', [(*(c_+(np.array(p)-c_)*1.01), -.42) for p in P_], [range(len(P_))], WIN, AC, smooth=False).visible_shadow = False

    SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '8': 'abcdefg'}
    def seg7(chs, x, y, z, w=6.3, h=11.6, t=1.35, gp=.17, pitch=8.9):
        vs, fs = [], []
        for i, ch in enumerate(chs):
            ox = x+(i-(len(chs)-1)/2)*pitch; hw, hh = w/2-t/2, h/2-t/2; J = {'a': ((-hw, hh), (hw, hh)), 'b': ((hw, hh), (hw, 0)), 'c': ((hw, 0), (hw, -hh)), 'd': ((-hw, -hh), (hw, -hh)), 'e': ((-hw, 0), (-hw, -hh)), 'f': ((-hw, hh), (-hw, 0)), 'g': ((-hw, 0), (hw, 0))}
            for s in SEG[ch]:
                A, B = map(V, J[s]); u = (B-A).normalized(); n = V((-u.y, u.x)); A, B = A+u*gp, B-u*gp; e = t/2; pts = [A, A+u*e+n*e, B-u*e+n*e, B, B-u*e-n*e, A+u*e-n*e]; i0 = len(vs); vs += [(ox+p.x+.12*p.y, y+p.y, z) for p in pts]; fs.append(range(i0+5, i0-1, -1))
        return vs, fs
    for nm, cx in (('左', -80), ('右', 80)):
        v, f = seg7('88', cx-3.2, 0, -1.62); mesh(f'温度_{nm}_暗段', v, f, GHOST, AC, smooth=False)
        for t in TEMPS: v, f = seg7(str(t), cx-3.2, 0, -1.55); o = mesh(f'温度_{nm}_{t}', v, f, DIG, AC, smooth=False); o.hide_render = o.hide_viewport = t != 21
        text(f'温度_{nm}_单位', '°C', 4.6, cx+11.2, 3.6, -1.55, DIG, AC)

    v, f = [], []
    for k in range(3):
        i0 = len(v); a0 = k*2*pi/3; pts = [(0, 0)]+[(3.1*math.sin(q*pi)*math.cos(a0+q*1.5)*1.0, 3.1*math.sin(q*pi)*math.sin(a0+q*1.5)) for q in (.12, .25, .38, .5, .62, .75, .88)]; v += [(-28+x_, 9.4+y_, -1.55) for x_, y_ in pts]; f.append(range(i0, i0+len(pts)))
    mesh('风量_图标', v, f, DIG, AC, smooth=False)
    for k in range(1, 8):
        x_ = -21+k*6.3; h_ = 1.3+.62*k; q = lambda z: [(x_-2.2, 9.4-2.9, z), (x_+2.2, 9.4-2.9, z), (x_+2.2, 9.4-2.9+h_, z), (x_-2.2, 9.4-2.9+h_, z)]
        mesh(f'风量_暗{k}', q(-1.62), [(0, 1, 2, 3)], GHOST, AC, smooth=False); o = mesh(f'风量_{k}', q(-1.55), [(0, 1, 2, 3)], DIG, AC, smooth=False); o.hide_render = o.hide_viewport = k > 2

    names = ('AUTO', 'AC', 'OFF', '前除霜', '后除霜')
    for i, nm in enumerate(names):
        kx = -46+23*i; ks = empty(f'空调键_{nm}', AC, Matrix.Translation(FACE @ (V((kx, -10.2, 0))*mm))); tilt = R.uniform(-.004, .004); v, f = loft([(rrect(22.5+d, 16.3+d, max(.3, 1.4+d/2), 6, 4, 0, 0, 2), z) for d, z in ((0, -3.4), (0, .55), (-.10, .82), (-.36, 1.05), (-.85, 1.18), (-1.6, 1.20), (-6, 1.05), (-11, .95))]); mesh(f'空调键_{nm}_帽', [(a, b, c+a*tilt) for a, b, c in v], f, PKEY, ks, sharp=60)
        if i < 3: v = text(f'空调键_{nm}_字', {'AC': 'A/C'}.get(nm, nm), 5.0, 0, 1.5, 1.24, LEG, ks)
        else:
            z = 1.24; wv = lambda ox: [(ox+.55*math.sin(t*2*pi), -3.0+6.2*t) for t in np.linspace(0, 1, 13)]; ar = lambda ox: [(ox-1.0, 2.3), (ox, 3.4), (ox+1.0, 2.3)]
            if i == 3: fr_ = [[(-4.6+9.2*t, 3.4+1.2*math.sin(t*pi)) for t in np.linspace(0, 1, 13)]+[(6.0, -2.6)]+[(6.0-12*t, -2.6+.9*math.sin(t*pi)) for t in np.linspace(.05, 1, 12)]+[(-4.6, 3.4)]]
            else: fr_ = [[(x_, y_) for x_, y_ in rrect(11.5, 7.4, 1.1, 4, 1, 0, .8, 2)]+[(5.75, -1.8)]]
            v, f = ribbon(fr_+[wv(o_) for o_ in (-2.6, 0, 2.6)]+[ar(o_) for o_ in (-2.6, 0, 2.6)], .52, z); mesh(f'空调键_{nm}_字', [(a, b+1.6, c) for a, b, c in v], f, LEG, ks, smooth=False)
        on = i < 2; v, f = loft([(rrect(6-d, 1.1-d, .5-d/2, 5, 1, 0, -5.4, 2), z_) for d, z_ in ((0, 1.0), (0, 1.22), (.25, 1.27))]); mesh(f'空调键_{nm}_灯', v, f, AMB if on else GHOST, ks)

    for nm, cx in (('左', -128), ('右', 128)):
        for part, rng, m in (('冷', range(-6, 0), BLUE), ('热', range(1, 7), RED), ('中', (0,), LEG)):
            v, f = [], []
            for k in rng: a = pi/2-math.radians(k*15); i0 = len(v); c_, s_ = math.cos(a), math.sin(a); L0, L1, hw = (21.6, 23.2, .22+.05*abs(k)); v += [(cx+q*c_-e*s_, q*s_+e*c_, .012) for q, e in ((L0, -hw), (L1, -hw), (L1, hw), (L0, hw))]; f.append((i0, i0+1, i0+2, i0+3))
            mesh(f'旋钮刻度_{nm}_{part}', v, f, m, AC, smooth=False)

    NA, per = 360, 5; zz0, zz1 = 3.6, 13.8; nr = 30
    def knob(nm, cx):
        K = empty(f'旋钮_{nm}', AC, Matrix.Translation(FACE @ (V((cx, 0, 0))*mm))); K.rotation_mode = 'XYZ'
        if 'k' not in SH:
            vs, fs, cav, mi = [], [], [], []
            rows = [(19.25, -2.5, .9), (19.35, .5, .7), (19.35, 1.5, .2), (19.15, 1.85, 0), (18.7, 2.0, .1), (18.0, 2.0, .8), (17.65, 2.2, 1), (17.6, 2.7, 1), (17.7, 3.1, 1), (18.35, 3.45, .5)]
            for r_, z, c in rows: vs += [(r_*math.cos(2*pi*i/NA), r_*math.sin(2*pi*i/NA), z) for i in range(NA)]; cav += [c]*NA
            for j in range(nr+1):
                z = zz0+(zz1-zz0)*j/nr; fade = min(1, j/2, (nr-j)/2)
                for i in range(NA):
                    a_, b_ = (i+j) % per, (i-j) % per; g1 = abs(a_/per*2-1); g2 = abs(b_/per*2-1); h_ = min(1-g1 if False else g1, g2); h_ = min(1, h_*1.9) if False else min(.78, max(g1, g2) if False else min(1, 1-max(1-g1, 1-g2)*1.0+.0)); h_ = h_/.78; jit = .05*mnoise.noise(V((i*.09, j*.3, 3))); r_ = 18.35+(.62*h_+jit-.05)*fade; vs.append((r_*math.cos(2*pi*i/NA), r_*math.sin(2*pi*i/NA), z)); cav.append(1-h_*fade if fade == 1 else .5*(1-h_)+.2)
            for r_, z, c in [(18.55, 14.05, .15), (18.6, 14.5, 0), (18.45, 15.0, 0), (17.6, 15.95, 0), (17.2, 16.15, 0), (16.6, 16.2, 0), (15.6, 16.2, 0), (15.35, 16.05, .3), (15.25, 15.6, 1), (15.2, 15.2, 1)]: vs += [(r_*math.cos(2*pi*i/NA), r_*math.sin(2*pi*i/NA), z) for i in range(NA)]; cav += [c]*NA
            nrow = len(vs)//NA; k0 = len(rows); k1 = k0+nr
            for j in range(nrow-1):
                for i in range(NA):
                    a_, b_, c_, d_ = j*NA+i, j*NA+(i+1) % NA, (j+1)*NA+(i+1) % NA, (j+1)*NA+i; fs.append((a_, b_, c_, d_)); mi.append(0 if k0-1 <= j <= k1 else 1)
            SH['k'] = mesh(f'旋钮_{nm}_身', vs, fs, [KNURL, RIM], K, mi=mi, attrs={'cav': cav}, sharp=34).data
            v, f = loft([(circ(r_, n=96), z) for r_, z in ((15.2, 15.0), (15.15, 15.35), (14.9, 15.5), (12, 15.36), (8, 15.22), (4, 15.14), (.6, 15.12))], cap0=False); SH['c'] = mesh(f'旋钮_{nm}_帽', v, f, CAP, K, sharp=None).data
            v, f = [], []
            for i in range(48):
                a = pi/2+i*pi/24; hw = .11; L0 = 18.45 if i % 2 else 18.0; i0 = len(v); v += [(q*math.cos(a)-e*math.sin(a), q*math.sin(a)+e*math.cos(a), z_) for q, e, z_ in ((18.72, -hw, 2.012), (19.13, -hw, 1.875), (19.13, hw, 1.875), (18.72, hw, 2.012))]; f.append((i0, i0+1, i0+2, i0+3))
            i0 = len(v); v += [(e, q, z_) for q, e, z_ in ((7.6, -.42, 15.225), (14.4, -.42, 15.485), (14.4, .42, 15.485), (7.6, .42, 15.225))]; f.append((i0+3, i0+2, i0+1, i0)[::-1]); i0 = len(v); v += [(-.42, 17.55, 16.0), (-.42, 18.38, 15.09), (.42, 18.38, 15.09), (.42, 17.55, 16.0)]; f.append((i0, i0+1, i0+2, i0+3)[::-1]); SH['l'] = mesh(f'旋钮_{nm}_刻线', v, f, INLAY, K, smooth=False).data
        else:
            for a, s in (('身', 'k'), ('帽', 'c'), ('刻线', 'l')): o = D.objects.new(f'旋钮_{nm}_{a}', SH[s]); col.objects.link(o); o.parent = K
        return K
    SH = {}; knob('左', -128); knob('右', 128).rotation_euler.y = math.radians(-30)
    fibres('空调_棉絮', [(R.uniform(-150, 150), R.uniform(-25, -20), .02, R.uniform(3, 7)) for _ in range(6)]+[(-105, -9, .02, 6), (62, 5, .02, 5), (102, 13, .02, 4)], AC, True, .022)

    bpy.context.view_layer.update()
    def tree(o, M=None): me = o.data; M = M or o.matrix_world; return BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    TW = [tree(D.objects[n]) for n in ('杯架_橡胶内胆', '杯架_杯底垫')]; yaw = math.radians(136-180); best = None
    def pose(x, y, z, lean): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw+pi, 4, 'Z') @ Matrix.Rotation(-lean, 4, 'X')
    f_ = pose(0, 0, 0, 0).to_3x3() @ V((0, -1, 0)); w_ = pose(0, 0, 0, 0).to_3x3() @ V((1, 0, 0)); print('屏朝向(ROOT 坐标)', tuple(round(c, 2) for c in f_))
    hit = lambda M: any(tree(case, M).overlap(t) for t in TW)
    for ln in (20, 18, 16, 14, 12, 10, 8):
        for off in np.arange(26, -14, -2.):
            for sd in (0, -4, 4, -8, 8, 12, -12):
                p_ = V((0, -48, 0))*mm+f_*off*mm+w_*sd*mm; M = pose(p_.x, p_.y, -.0585, math.radians(ln))
                if not hit(M): best = (ln, off, sd, p_); break
            if best: break
        if best: break
    print('插好的姿势', best); ln, off, sd, p_ = best; z = -.0585
    while not hit(pose(p_.x, p_.y, z-.0002, math.radians(ln))) and z > -.066: z -= .0002
    o_ = 0
    while o_ < 12 and not hit(pose(*(p_-f_*(o_+.2)*mm).xy, z, math.radians(ln))): o_ += .2
    p_ = p_-f_*o_*mm; PH.rotation_mode = 'QUATERNION'; PH.matrix_basis = pose(p_.x, p_.y, z, math.radians(ln)); print('插入深', round(-z*1000, 1), '仰', ln)

    t = D.texts.new('用法'); t.write(USAGE); bpy.context.view_layer.update(); s = bpy.context.scene; s.collection.children.unlink(col); s.collection.children.link(col)
    os.makedirs(os.path.dirname(OUT), exist_ok=True); D.orphans_purge(do_recursive=True); t.use_fake_user = True; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
    tris = 0; dg = bpy.context.evaluated_depsgraph_get()
    for o in col.all_objects:
        if o.type == 'MESH': n = sum(len(p.vertices)-2 for p in o.data.polygons); tris += n; (n > 6000) and print('  面', o.name, n)
    print('三角面', tris, '物体', len(col.all_objects), '大小MB', round(os.path.getsize(OUT)/1e6, 2))

USAGE = '''phone_climate 用法
最省事（take.py 里）：
  sys.path.insert(0, 仓库/cluster/props_src); import phone_climate as PC
  P = PC.install()                         # 接进 hearse_cab.blend 原位，自动藏掉原来的 iPhone、杯架、空调面板
  PC.screen(P, [(1,1),(39,1),(41,.30),(57,.30),(60,0)])     # 锁屏亮 → 变暗 → 全黑
  PC.dial(P, (74,79,84,89,95))             # 左旋钮五格，21→26 自动跳字
  PC.show_fan(P, 97, 5)                    # 风量亮到 5 格
手工接：append 合集 phone_climate，把 phone_climate_ROOT 放到 (-.048,-.080,.6632)、绕 Z 转 180 度，三样都在原位。
部件：
  手机_ROOT      原点在手机壳下沿正中、玻璃那一面；屏幕朝自己的 -Y，长边朝自己的 +Z。存盘时是插好的姿势（旋转是四元数）。拿起来：沿自己的 +Z 抬 0.15 米。
                 要单独拿到别的场用：取消父级，只带走 手机_ROOT 和它的孩子。
    手机_屏       材质 PC_屏 里名叫“亮度”的 Value 节点：1 亮，.30 暗，0 全黑（直接打关键帧）。
    手机_裂纹（左上角） 手机_壳（右下角缺一块） 手机_贴纸（壳背，红辣椒）
  杯架_ROOT      橡胶内胆、杯底垫、硬币_*、纸巾团、糖纸、停车小票、杯底碎屑
  空调_ROOT      面板。旋钮_左 / 旋钮_右：转 rotation_euler.y，正数=顺时针=升温，一格 15 度。
    温度_左_21 … 温度_左_26、温度_右_21 … 26：一次只显示一个（hide_render）；风量_1 … 7；空调键_*_灯
做旧库：look.wear(1.0, skip=('PC_',))，这件已经自带脏和磨损，别再叠。
'''
if __name__ == '__main__':
    tmp = os.path.join(os.environ.get('PC_TMP', '/opt/重/临时/phone_climate'), 'tex'); env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
    if '--notex' not in sys.argv: subprocess.run(['/usr/bin/env', 'python3', os.path.abspath(__file__), 'tex', tmp], check=True, env=env)
    build(tmp)
