

import sys,os,math,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import numpy as np
OUT,HF,AD=sys.argv[1:4];CF=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','fonts');os.makedirs(OUT,exist_ok=True)
R=random.Random(301);N=np.random.default_rng(301)
def F(n,s,w=None):
    p=os.path.join(HF,n+'.ttf');f=ImageFont.truetype(p if os.path.exists(p) else os.path.join(CF,n),s)
    if w:
        try:f.set_variation_by_axes([w])
        except Exception:pass
    return f
def noise(w,h,sc,seed=0):
    r=np.random.default_rng(seed);a=Image.fromarray((r.random((max(2,h//sc),max(2,w//sc)))*255).astype('uint8')).resize((w,h),Image.BICUBIC);return np.asarray(a)/255.
def paper(w,h,base,seed,stain=.06):
    a=np.ones((h,w,3))*np.array(base);n=noise(w,h,90,seed)*.6+noise(w,h,14,seed+1)*.25+noise(w,h,2,seed+2)*.15
    return Image.fromarray(np.clip(a*(1-stain+stain*2*(n[...,None]-.5)*1.3),0,255).astype('uint8'))
def hand(d,xy,s,f,fill,jit=2,sp=0):
    x,y=xy
    for c in s:
        d.text((x+R.uniform(-jit*.3,jit*.3),y+R.uniform(-jit,jit)),c,font=f,fill=fill);x+=d.textlength(c,font=f)+sp
    return x
def wob(d,pts,fill,w,j=1.5):
    q=[]
    for(a,b),(c,e) in zip(pts,pts[1:]):
        n=max(2,int(math.hypot(c-a,e-b)/18))
        q+=[(a+(c-a)*i/n+R.uniform(-j,j),b+(e-b)*i/n+R.uniform(-j,j)) for i in range(n)]
    q.append(pts[-1]);d.line(q,fill=fill,width=w,joint='curve')

W,H=1536,1984;im=paper(W,H,(243,240,229),1);d=ImageDraw.Draw(im);ink=(38,48,112);pr=(45,45,48);cv=lambda s,w=500:F('Caveat',s,w)
d.text((120,95),'AUTOMOTIVE ELECTRICAL  I',font=F('CourierPrime',52),fill=pr);d.text((120,165),'Unit 4 Quiz: series and parallel circuits',font=F('CourierPrime',36),fill=pr)
d.text((120,240),'Name',font=F('CourierPrime',38),fill=pr);d.line((240,280,820,280),fill=pr,width=2);hand(d,(262,212),'Wilson Peralta',cv(74,600),ink)
d.text((860,240),'Period 3',font=F('CourierPrime',38),fill=pr);y=350
def res(x,y):
    d.line([(x,y),(x+14,y-18),(x+36,y+18),(x+58,y-18),(x+80,y+18),(x+102,y-18),(x+116,y)],fill=pr,width=4)
Q=['1. Find the total resistance.','2. Find the current through the lamp.','3. Which fuse protects this circuit?','4. Explain voltage drop in your own words.']
A=[['R = 2 + 4 + 6 = 12 ohm'],['I = V / R = 12 / 4','I = 3 A'],['5 A  (3 A x 1.25 = 3.75)'],['Every part in the line uses up some of','the volts. Bad ground = extra drop, so','the lamp gets dim. Clean the ground!']]
for i,q in enumerate(Q):
    d.text((120,y),q,font=F('CourierPrime',38),fill=pr);x0,y0=150,y+90
    if i<3:
        d.rectangle((x0,y0,x0+470,y0+200),outline=pr,width=4);d.rectangle((x0+60,y0-26,x0+178,y0+26),fill=(243,240,229));res(x0+61,y0)
        if i!=1:d.rectangle((x0+270,y0-26,x0+390,y0+26),fill=(243,240,229));res(x0+271,y0)
        d.ellipse((x0+440,y0+70,x0+500,y0+130),fill=(243,240,229),outline=pr,width=4);d.line((x0+449,y0+79,x0+491,y0+121),fill=pr,width=3);d.line((x0+491,y0+79,x0+449,y0+121),fill=pr,width=3)
        d.rectangle((x0-20,y0+80,x0+20,y0+120),fill=(243,240,229));d.line((x0-34,y0+82,x0+34,y0+82),fill=pr,width=4);d.line((x0-16,y0+116,x0+16,y0+116),fill=pr,width=7);d.text((x0+38,y0+82),'12 V',font=F('CourierPrime',32),fill=pr)
        for k,a in enumerate(A[i]):hand(d,(730,y+90+k*82),a,cv(78,550),ink)
        y+=370
    else:
        for k,a in enumerate(A[i]):d.line((120,y+150+k*92,1400,y+150+k*92),fill=(150,160,190),width=2);hand(d,(130,y+72+k*92),a,cv(80,550),ink)
red=(196,18,22);wob(d,[(80,470),(104,505),(165,405)],red,8);wob(d,[(80,840),(104,875),(165,775)],red,8);wob(d,[(80,1210),(104,1245),(165,1145)],red,8)
L=Image.new('L',(620,460),0);l=ImageDraw.Draw(L);l.text((120,0),'98',font=F('PermanentMarker',300),fill=255);L=L.rotate(9,resample=Image.BICUBIC)
im.paste(Image.new('RGB',L.size,red),(930,-10),L);d=ImageDraw.Draw(im)
for k in range(2):wob(d,[(1205+(265+k*9)*math.cos(t/10+.4)*1.0,205+(172-k*7)*math.sin(t/10+.4)) for t in range(0,66)],red,8,1)
hand(d,(1090,800),'Excellent!',cv(104,700),red)
a=np.asarray(im).astype(float);g=(noise(W,H,120,8)>.72)*noise(W,H,30,9)*.10
yy,xx=np.mgrid[0:H,0:W];o=np.exp(-(((xx-1220)/130)**2+((yy-1690)/90)**2)*1.2)*(.4+.6*noise(W,H,12,10))
rd=np.hypot(xx-330,yy-1560);cup=np.exp(-((rd-268-7*noise(W,H,70,11))/6.5)**2)*(.35+.65*noise(W,H,90,12))+np.exp(-((rd-259)/20)**2)*.18+(rd<262)*.05
a=a*(1-cup.clip(0,1)[...,None]*np.array([.30,.45,.62]));a=a*(1-g[...,None])*(1-o[...,None]*np.array([.55,.62,.72]));Image.fromarray(a.clip(0,255).astype('uint8')).save(f'{OUT}/homework.jpg',quality=88)

def inkline(name,s,w,h,f,weight=0,x=10,y=0,lat=None):
    I=Image.new('L',(w,h),0);dd=ImageDraw.Draw(I);xx=x
    for c in s:
        ff=lat if (lat and ord(c)<0x2000) else f;t=Image.new('L',(h*2,h*2),0);ImageDraw.Draw(t).text((h//2,h//2+y),c,font=ff,fill=255,stroke_width=weight,stroke_fill=255);t=t.rotate(R.uniform(-2.5,2.5),resample=Image.BICUBIC)
        I.paste(255,(int(xx-h//2),int(-h//2+R.uniform(-3,3))),t);xx+=dd.textlength(c,font=ff)+R.uniform(-1,2)
    print(name,int(xx),w);n=noise(w,h,3,7)*.35+.75;Image.fromarray((np.asarray(I)*np.clip(n,0,1)).astype('uint8')).save(f'{OUT}/{name}.png')
inkline('ink_renta','RENTA',1024,280,F('PermanentMarker',250),0,40,-60)

W,H=2000,1400;ph=Image.open(AD).convert('RGB');k=ph.size[0]/1400;q=ph.crop([int(v*k) for v in(620,634,770,692)])
q=Image.new('RGB',q.size,(74,76,80)).filter(ImageFilter.GaussianBlur(1));ph.paste(q,(int(620*k),int(634*k)));bx=[int(v*k) for v in(645,482,752,528)];ph.paste(ph.crop(bx).filter(ImageFilter.GaussianBlur(4*k)),bx[:2])
sh=Image.new('L',ph.size,0);z=ImageDraw.Draw(sh);z.ellipse([int(v*k) for v in(400,835,1130,900)],fill=235);sh=sh.filter(ImageFilter.GaussianBlur(9*k));ph=Image.composite(Image.new('RGB',ph.size,(6,6,8)),ph,sh)
ph=ph.crop([int(v*k) for v in(240,120,1430,953)]).resize((2000,1400),Image.LANCZOS)
b=np.asarray(ph.filter(ImageFilter.GaussianBlur(1.2))).astype(float)/255;b=np.clip((b-.06)*1.55,0,1)**.62
yy,xx=np.mgrid[0:H,0:W]
def dots(ang,p=9.):
    a=math.radians(ang);u=(xx*math.cos(a)+yy*math.sin(a))*2*math.pi/p;v=(-xx*math.sin(a)+yy*math.cos(a))*2*math.pi/p;return(np.cos(u)+np.cos(v))/4+.5
o=np.stack([np.clip((b[...,i]-dots(g))*3.2+.5,0,1)*.42+b[...,i]*.58 for i,g in enumerate((15,75,0))],-1)
o=o*np.array([.93,.90,.82])+np.array([.045,.045,.05])*(1-o)
im=Image.fromarray((o*255).clip(0,255).astype('uint8'));d=ImageDraw.Draw(im);d.text((96,70),'CADILLAC ESCALADE',font=F('Anton',120),fill=(238,234,222));d.text((100,214),'BIGGER.  TALLER.  SQUARE ON PURPOSE.',font=F('Anton',46),fill=(238,234,222))
cw=(205,16,20)
for k in range(3):wob(d,[(905+(668+k*13)*math.cos(t/11+.7),805+(520-k*12)*math.sin(t/11+.7)) for t in range(0,75-k*9)],cw,15,3)
t=Image.new('L',(760,330),0);q=ImageDraw.Draw(t);q.text((20,30),'$1,500',font=F('PermanentMarker',192),fill=255);wob(q,[(26,286),(575,264)],255,15,3);wob(q,[(70,312),(500,296)],255,12,3);t=t.rotate(7,expand=True,resample=Image.BICUBIC);im.paste(Image.new('RGB',t.size,cw),(1265,40),t)
a=np.asarray(im).astype(float);cre=np.zeros((H,W))
for k in range(16):
    an=R.uniform(0,math.pi);px,py=R.uniform(0,W),R.uniform(0,H);ds=np.abs((xx-px)*math.sin(an)-(yy-py)*math.cos(an)+26*(noise(W,H,150,300+k)-.5));cre=np.maximum(cre,np.exp(-(ds/R.uniform(1.5,3.2))**2)*(noise(W,H,50,330+k)>.42)*R.uniform(.35,.8))
for y0 in(H//2,):cre=np.maximum(cre,np.exp(-((yy-y0-6*(noise(W,H,90,360)-.5))/4)**2)*.85)
a=a*(1-cre[...,None]*.8)+np.array([226,220,204])*cre[...,None]*.8
g=np.exp(-(((xx-330)/150)**2+((yy-1180)/120)**2))*(.35+.65*noise(W,H,14,371))*.75+(noise(W,H,170,372)>.70)*noise(W,H,40,373)*.16;a*=(1-g[...,None]*np.array([.75,.82,.92]))
e=np.minimum.reduce([xx-30-46*noise(W,H,60,380)-16*noise(W,H,11,381),W-24-20*noise(W,H,90,382)-xx,yy-22-34*noise(W,H,70,383)-12*noise(W,H,9,384),H-26-54*noise(W,H,80,385)-14*noise(W,H,10,386)-yy])
fb=np.clip(1-(e-22-22*noise(W,H,7,387))/7,0,1);a=a*(1-fb[...,None])+np.array([232,226,210])*fb[...,None]
al=(np.clip(e/2+.5,0,1)*255).astype('uint8');Image.fromarray(a.clip(0,255).astype('uint8')).save(f'{OUT}/magazine.jpg',quality=90);Image.fromarray(al).save(f'{OUT}/magazine_a.png')

W,H=2512,1080;a=np.ones((H,W,3))*np.array([150,14,16.]);im=Image.fromarray(a.astype('uint8'));d=ImageDraw.Draw(im);cr=(232,212,170);an=lambda s:F('Anton',s)
d.rectangle((0,70,W,84),fill=cr);d.rectangle((0,H-110,W,H-96),fill=cr)
for c in(W//2,0,W):
    d.text((c,238),'CAFÉ',font=an(262),fill=cr,anchor='mm');d.text((c,H-150),'MOLIDO FINO  ·  TUESTE OSCURO',font=an(54),fill=cr,anchor='mm')
for c in(W//4,3*W//4):
    for k,(dx,dy,r) in enumerate(((0,-60,25),(130,40,-35),(-120,60,70),(20,130,-10))):
        t=Image.new('L',(300,300),0);q=ImageDraw.Draw(t);q.ellipse((60,90,240,210),fill=255);q.line([(66+i*17,150+14*math.sin(i*.62)) for i in range(11)],fill=0,width=12);t=t.rotate(r,resample=Image.BICUBIC);im.paste(Image.new('RGB',t.size,(70,26,14)),(c+dx-150,480+dy-150),t)
a=np.asarray(im).astype(float);n=noise(W,H,60,40)*.5+noise(W,H,9,41)*.5;fade=.82+.3*noise(W,H,200,42);a*=fade[...,None]
yy=np.arange(H)[:,None]/H;edge=np.exp(-yy*26)+np.exp(-(1-yy)*20);rust=np.clip((n+edge*.45-.86)*9,0,1)
I=Image.new('L',(W,H),0);dd=ImageDraw.Draw(I)
for k in range(150):x,y=R.uniform(0,W),R.uniform(0,H);l=R.uniform(10,130);t=R.uniform(-.5,.5)+(0 if R.random()<.7 else 1.4);dd.line((x,y,x+l*math.cos(t),y+l*math.sin(t)),fill=R.randint(60,220),width=R.choice((1,1,2,3)))
s=np.asarray(I)/255.
a=a*(1-s[...,None])+np.array([190,176,160])*s[...,None];a=a*(1-rust[...,None])+(np.array([92,48,26])*(.6+.7*noise(W,H,5,44))[...,None])*rust[...,None]
Image.fromarray(a.clip(0,255).astype('uint8')).save(f'{OUT}/can.jpg',quality=88);Image.fromarray((np.clip(.32+.5*rust+.25*n,0,1)*255).astype('uint8')).resize((1256,540)).save(f'{OUT}/can_r.jpg')

im=paper(1000,520,(246,245,240),50,.03);d=ImageDraw.Draw(im);c=F('CourierPrime',46);d.rectangle((0,0,1000,86),fill=(40,92,150));d.text((40,20),'PHARMACY',font=F('Anton',46),fill=(245,245,245))
for i,t in enumerate(('A. PERALTA','TAKE 1 TABLET BY MOUTH','EVERY MORNING','TOME 1 TABLETA CADA MANANA','QTY 30    REFILLS 2')):d.text((40,112+i*66),t,font=c,fill=(30,30,34))
for x in range(760,960,7):d.rectangle((x,130,x+R.choice((2,3,5)),330),fill=(20,20,20))
im.save(f'{OUT}/pill.jpg',quality=88)
W,H=1100,1420;im=paper(W,H,(240,236,240),60);d=ImageDraw.Draw(im);d.text((90,90),'RENT NOTICE',font=F('Anton',150),fill=(40,40,46));d.text((92,280),'AVISO DE RENTA',font=F('Anton',72),fill=(90,90,96))
for i,t in enumerate(('TENANT   A. PERALTA','MONTH    JANUARY','DUE      JAN 1')):d.text((92,430+i*84),t,font=F('CourierPrime',58),fill=(40,40,46))
d.text((92,740),'TOTAL DUE',font=F('Anton',74),fill=(40,40,46));d.text((92,835),'$1,500',font=F('Anton',235),fill=(24,24,28))
for i in range(4):d.line((92,1200+i*52,92+R.uniform(620,900),1200+i*52),fill=(170,168,176),width=8)
for k in range(3):wob(d,[(395+(355+k*10)*math.cos(t/10+.5),990+(165-k*7)*math.sin(t/10+.5)) for t in range(0,70-k*8)],(205,16,20),13,2)
im.save(f'{OUT}/rent.jpg',quality=88)

W,H=780,1600;im=Image.fromarray((np.ones((H,W,3))*np.array([34,35,38])).astype('uint8'));d=ImageDraw.Draw(im);f=F('Anton',40);g=F('Anton',30);wh=(222,222,216)
d.text((390,58),'DIGITAL MULTIMETER',font=F('Anton',42),fill=wh,anchor='mm');cx,cy=390,880
for i,(t,c) in enumerate((('OFF',wh),('V~',wh),('V=',wh),('mV',wh),('Ω',(240,190,40)),('BEEP',(240,190,40)),('Hz',wh),('uA',(220,60,50)),('mA',(220,60,50)),('10A',(220,60,50)))):
    a=math.radians(-90+i*36);d.text((cx+290*math.cos(a),cy+280*math.sin(a)),t,font=f if t!='Ω' else ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',42),fill=c,anchor='mm');d.line((cx+215*math.cos(a),cy+215*math.sin(a),cx+240*math.cos(a),cy+240*math.sin(a)),fill=c,width=6)
for x,t in((130,'10A'),(303,'mA'),(477,'COM'),(650,'V Ω')):d.text((x,1330),t.replace('Ω',''),font=g,fill=wh,anchor='mm')
d.text((390,1555),'CAT III  600 V',font=g,fill=(230,190,50),anchor='mm')
a=np.asarray(im).astype(float)*(.85+.3*noise(W,H,40,70))[...,None]+(noise(W,H,3,71)>.93)[...,None]*14;Image.fromarray(a.clip(0,255).astype('uint8')).save(f'{OUT}/dmm.jpg',quality=88)

W,H=1200,1540;n=noise(W,H,18,80)*.55+noise(W,H,8,81)*.35+noise(W,H,40,82)*.3;a=np.where(n>.66,224,24).astype('uint8');im=Image.fromarray(a).filter(ImageFilter.GaussianBlur(1.6)).convert('RGB');d=ImageDraw.Draw(im)
d.rounded_rectangle((330,260,870,620),24,fill=(236,232,220),outline=(20,20,20),width=8);d.text((600,330),'COMPOSITION',font=F('Anton',62),fill=(20,20,20),anchor='mm')
for y in(430,500,570):d.line((380,y,820,y),fill=(90,90,90),width=3)
hand(d,(392,366),'Wilson P.  Auto Shop',cv(54,600),ink);a=np.asarray(im).astype(float);w=np.clip((noise(W,H,5,84)*.5+noise(W,H,70,85)*.6-.72)*5,0,1)*.4;a=a*(1-w[...,None])+150*w[...,None];Image.fromarray(a.astype('uint8')).save(f'{OUT}/compbook.jpg',quality=86)

W,H=1600,1200;im=Image.fromarray((np.array([58,46,46])*(.75+.5*noise(W,H,7,90)*.5+.25*noise(W,H,80,91))[...,None]).clip(0,255).astype('uint8'));d=ImageDraw.Draw(im)
for y in range(0,H,12):d.line((0,y,W,y),fill=(44,38,40),width=1)
for r in range(4):
    for k in range(6):
        x,y=70+k*262,40+r*300;lit=(r,k) in((1,1),(2,4),(3,2));d.rectangle((x-12,y-14,x+142,y+194),fill=(112,112,116));d.rectangle((x,y,x+130,y+180),fill=(232,170,92) if lit else R.choice(((26,32,44),(36,44,58),(20,24,34))));d.line((x,y+90,x+130,y+90),fill=(120,120,124),width=8);d.rectangle((x-16,y+186,x+146,y+204),fill=(196,206,222))
for r in range(4):
    y=236+r*300;d.rectangle((560,y,1140,y+10),fill=(24,22,24));d.rectangle((560,y-6,1140,y),fill=(200,210,226))
    for x in range(560,1141,26):d.line((x,y-90,x,y),fill=(24,22,24),width=4)
    d.line((560,y-90,1140,y-90),fill=(24,22,24),width=7);d.line((620,y,1060,y+300),fill=(24,22,24),width=12);d.line((660,y,1100,y+300),fill=(24,22,24),width=12)
im.filter(ImageFilter.GaussianBlur(2)).save(f'{OUT}/outside.jpg',quality=85)
