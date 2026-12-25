"""render script"""
import os,glob,random,math,io
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.abspath(H+'/../..'); LF='/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'; MF='/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf'
def F(s,b=0): return ImageFont.truetype(LF%('Bold' if b else 'Regular'),s)
class Sub:
    """render script"""
    def __init__(s,w,h,bg): s.w,s.h=w,h; s.im=Image.new('RGB',(w,h),bg); s.d=ImageDraw.Draw(s.im)
    def text(s,x,y,t,size,b=0,c=(20,20,20)):
        f=F(size,b); W=int(f.getlength(t))+6; m=Image.new('L',(W*1,size*2),0)
        big=ImageFont.truetype(LF%('Bold' if b else 'Regular'),size*3); L=Image.new('L',(W*3,size*6),0); ImageDraw.Draw(L).text((3,0),t,font=big,fill=255)
        a=np.asarray(L.resize((W*3,size*2),Image.BOX)).astype(float)/255; a=(np.roll(a,1,1)+a+np.roll(a,-1,1))/3; a=np.clip(a*1.12,0,1); cov=a.reshape(size*2,W,3)
        x0,y0=int(x)-1,int(y); B=np.asarray(s.im).astype(float).copy(); h=min(size*2,s.h-y0); w=min(W,s.w-x0)
        B[y0:y0+h,x0:x0+w]=B[y0:y0+h,x0:x0+w]*(1-cov[:h,:w])+np.array(c)*cov[:h,:w]; s.im=Image.fromarray(B.round().astype('uint8')); s.d=ImageDraw.Draw(s.im)
def tiles(im,n):
    for r in range(2):
        for c in range(3): im.crop((c*512,r*512,min(1280,c*512+512),r*512+512)).save(f'{H}/{n}_{c}{r}.png')

COL=[('NO.',26,58),('DATE',84,70),('TIME',154,66),('NAME',220,300),('REMARKS',520,250),('CREW',770,170),('PHOTO',940,134),('PLATE',1074,184)]
Y0,RH=126,38
ROWS='''389|18:00|DEROSA, Angela|Staten Isl.|envelope
390|18:11|VACCARO, Louis|Local 6|w/ spouse
391|18:22|ORSINI, Michael|Family|
392|18:33|PAGANO, Salvatore|Bensonhurst|
393|18:44|PAGANO, Ralph|Bensonhurst|seen 2023
394|18:55|AMATO, Rita|Neighbor|seen 2023
395|19:06|BELLINI, Angela|Staten Isl.|
396|19:17|VITALE, Nicholas|Bensonhurst|
397|19:28|SORRENTO, Lorraine|Bensonhurst|
398|19:39|VITALE, Eugene|Bensonhurst|
399|19:50|VITALE, Peter|Parish|envelope
400|20:01|RUSSO, Frank|Staten Isl.|
401|20:12|DEROSA, Ralph|Staten Isl.|w/ spouse
402|20:23|||??? rode in hearse
403|20:34|FERRANTE, Angela|Staten Isl.|envelope
404|20:45|MANGANO, Eugene|Local 6|
405|20:56|MARCHETTI, Angela|Parish|envelope
406|21:07|FERRANTE, Eugene|Local 6|
407|21:18|GRASSO, Ralph|Parish|
408|21:29|RUSSO, Salvatore|Staten Isl.|
409|21:40|LANZA, Teresa|Neighbor|left 22:05
410|21:51|CAPUTO, Dominic|Family|
411|22:02|SCIARRA, Peter|Local 6|envelope'''.split('\n')
def right():
    q=random.Random(4); s=Sub(1280,1024,(226,228,228)); d=s.d
    for y in range(30): s.d.line((0,y,1280,y),fill=(52+y//2,74+y//2,96+y//2))
    s.text(12,6,'WAKE ARRIVALS   12-29 / 12-30',16,1,(240,242,244))
    for k,x in enumerate((1196,1222,1248)):
        s.d.rectangle((x,6,x+20,24),fill=(196,199,202),outline=(90,95,100)); s.d.line((x+5,19,x+15,19) if k<2 else (x+5,10,x+15,20),fill=(30,30,30),width=2)
        if k==2: s.d.line((x+15,10,x+5,20),fill=(30,30,30),width=2)
    x=12
    for t in('File','Edit','View','Insert','Format','Data','Help'): s.text(x,35,t,16,0,(30,30,30)); x+=F(16).getlength(t)+22
    s.d.line((0,58,1280,58),fill=(170,173,175))
    s.d.rectangle((8,65,92,89),fill=(250,250,250),outline=(120,124,128)); s.text(16,68,'D 403',16,0,(20,20,20)); s.d.rectangle((100,65,1262,89),fill=(250,250,250),outline=(120,124,128))
    s.d.rectangle((0,98,1258,Y0-1),fill=(203,208,206))
    for t,x,w in COL: s.text(x+7,102,t,17,1,(40,44,44)); s.d.line((x+w,98,x+w,990),fill=(176,180,180))
    s.d.line((0,Y0-1,1258,Y0-1),fill=(130,135,135))
    for k,r in enumerate(ROWS):
        y=Y0+k*RH
        if y+RH>992: h_=992-y
        n,t,nm,cr,rm=r.split('|'); hl=n=='402'; s.d.rectangle((26,y,1257,min(991,y+RH-1)),fill=(250,222,92) if hl else ((247,248,248) if k%2 else (238,241,240)))
        s.d.line((26,min(991,y+RH-1),1257,min(991,y+RH-1)),fill=(190,194,194))
        for t_,x,w in COL: s.d.line((x+w,y,x+w,min(991,y+RH-1)),fill=(184,188,188))
        if y+30>992: continue
        c=(150,16,10) if hl else (26,28,30); pl='' if hl or q.random()<.35 else '%s%s%s %04d'%(*(q.choice('ABCDEFGHJKLM') for _ in range(3)),q.randrange(1000,9999))
        for (h_,x,w),v in zip(COL,(n,'12/30',t,nm,rm,cr,'IMG_%04d'%(4100+k*7),pl)): s.text(x+7,y+6,v,20,hl,c)
    y=Y0+13*RH; s.d.rectangle((220,y-1,520,y+RH-1),outline=(24,70,120),width=2); s.d.rectangle((516,y+RH-5,522,y+RH+1),fill=(24,70,120),outline=(250,250,250))
    s.d.polygon([(8,y+12),(8,y+26),(18,y+19)],fill=(40,40,40))
    s.d.rectangle((1259,98,1279,991),fill=(214,217,217)); s.d.rectangle((1261,880,1277,934),fill=(176,181,184),outline=(120,125,128)); s.d.polygon([(1264,112),(1274,112),(1269,105)],fill=(60,60,60)); s.d.polygon([(1264,978),(1274,978),(1269,985)],fill=(60,60,60))
    s.d.rectangle((0,992,1280,1024),fill=(206,209,210)); s.d.line((0,992,1280,992),fill=(140,144,146)); s.text(12,999,'READY',15,0,(40,42,44)); s.text(120,999,'Record 402 of 411',15,0,(40,42,44)); s.text(330,999,'1 name missing',15,1,(150,16,10)); s.text(1140,999,'10:44 PM',16,0,(20,22,24)); s.text(1010,999,'12-30-2026',16,0,(20,22,24))
    s.im.save(H+'/right_full.png'); tiles(s.im,'right')

    f=F(20,1); G=np.zeros((95,34,32,3),'f4'); adv=np.zeros(95,'f4'); big=ImageFont.truetype(LF%'Bold',60)
    for i in range(95):
        ch=chr(32+i); L=Image.new('L',(96,102),0); ImageDraw.Draw(L).text((6,0),ch,font=big,fill=255); a=np.asarray(L.resize((96,34),Image.BOX)).astype('f4')/255; a=np.clip((np.roll(a,1,1)+a+np.roll(a,-1,1))/3*1.12,0,1); G[i]=a.reshape(34,32,3); adv[i]=round(f.getlength(ch))
    np.savez_compressed(H+'/glyphs.npz',G=G,adv=adv)

DARK={'_termfeed/00002':[(.0,.31,.175,.92),(.16,.27,.235,.62),(.68,.24,.86,.41),(.74,.12,.92,.25)],'_termfeed/00003':[(.78,.09,.95,.31),(0,.46,.06,.60)]}
def cctv(p,seed,label,grain=9,q=26,red=1,play=None):
    """render script"""
    g=np.random.default_rng(seed); im=Image.open(p).convert('RGB').resize((352,264),Image.LANCZOS); a=np.asarray(im).astype(float)
    m=Image.new('L',im.size,0); d=ImageDraw.Draw(m)
    for k,q_ in DARK.items():
        if k in p: [d.rectangle([v*n for v,n in zip(b,(352,264)*2)],fill=255) for b in q_]
    m=np.asarray(m.filter(ImageFilter.GaussianBlur(2))).astype(float)[...,None]/255; soft=np.asarray(im.filter(ImageFilter.GaussianBlur(9))).astype(float); a=a*(1-m)+m*(soft*.16+3)
    y=a@np.array([.45,.42,.13]); y=255*(lambda t:1.18*t/(1+.62*t))(np.clip(y/255*1.05,0,1)**.74); am=np.asarray(Image.fromarray((255*np.clip((a[...,0]-a[...,2]-70)/150,0,1)*(a[...,0]>120)).astype('uint8')).filter(ImageFilter.GaussianBlur(1.6))).astype(float)/255; y=(y+80*am*(play is not None))*(.84 if play is not None else 1); y=y+.4*np.asarray(Image.fromarray(np.where(y>176,255,0).astype('uint8')).filter(ImageFilter.GaussianBlur(4))).astype(float)
    n=g.normal(0,1,y.shape); n=n+.6*np.roll(n,1,1); y=14+y*.86+n*grain*(1.15-.5*np.clip(y/255,0,1)); y[g.integers(0,264)]+=10
    c=np.clip(np.stack([y*.97,y*1.0,y*.965],-1),0,255).astype('uint8'); b=io.BytesIO(); Image.fromarray(c).save(b,'JPEG',quality=q,subsampling=2); im=Image.open(b).convert('RGB').resize((512,384),Image.BICUBIC)
    a=np.asarray(im).astype(float); a[1::2]*=.88; im=Image.fromarray(a.clip(0,255).astype('uint8')); d=ImageDraw.Draw(im); f=ImageFont.truetype(MF%'-Bold',17)
    def T(x,y_,t,c=(238,240,238)):
        for dx,dy in((-1,0),(1,0),(0,-1),(0,1)): d.text((x+dx,y_+dy),t,font=f,fill=(0,0,0))
        d.text((x,y_),t,font=f,fill=c)
    T(12,8,label)
    if play is None: d.ellipse((484,13,494,23),fill=(214,40,30))
    else: d.rectangle((380,6,500,29),fill=(12,13,15)); d.polygon([(388,11),(388,25),(400,18)],fill=(255,205,70)); T(406,8,'PLAY x1',(255,205,70)); d.rectangle((12,372,500,376),fill=(60,62,64)); d.rectangle((12,372,12+488*play,376),fill=(225,226,226))
    return im
def left():
    im=Image.new('RGB',(1280,1024),(9,10,12)); d=ImageDraw.Draw(im); f=lambda s:F(s)
    d.rectangle((0,0,1280,31),fill=(40,44,50)); d.text((12,7),'4 CH RECORDER   UNIT 04',font=f(16),fill=(205,210,214)); d.text((860,7),'DISK 71%    -3 C    BATT 12.1 V',font=f(16),fill=(228,170,70)); d.text((1190,7),'REC',font=F(16,1),fill=(230,60,44)); d.ellipse((1232,10,1244,22),fill=(230,50,36))
    d.rectangle((0,996,1280,1024),fill=(26,28,32)); q=random.Random(3)
    for k in range(48):
        if q.random()<.86: d.rectangle((14+k*26,1003,36+k*26,1015),fill=(54,120,70) if q.random()<.85 else (180,66,44))
    d.rectangle((14+37*26-2,999,14+37*26+1,1019),fill=(240,240,240)); im.save(H+'/left_full.png'); tiles(im,'left')
    O=H+'/src/'
    for d_ in('_termfeed','_feed09'):
        os.makedirs(O+d_,exist_ok=True)
        for p in glob.glob('/tmp/q/out/%s/0*.jpg'%d_): Image.open(p).convert('RGB').resize((640,360),Image.LANCZOS).save(O+d_+'/'+os.path.basename(p),quality=88)
    old=R+'/../s03/贴图/feed_%d.png'; tf=[p if os.path.exists(p) else old%i for i,p in((1,O+'_termfeed/00001.jpg'),(3,O+'_termfeed/00002.jpg'),(4,O+'_termfeed/00003.jpg'))]
    fr=sorted(glob.glob(O+'_feed09/000*.jpg')); K=[int(os.path.basename(p)[:5]) for p in fr]
    if fr:
        near=lambda i:fr[min(range(len(K)),key=lambda j:abs(K[j]-i))]
        for i in range(1,41): cctv(near(i),500+i,'CAM 2  CORNER',play=.30+.012*i).save(f'{H}/play_{i:02d}.jpg',quality=88)
    ex=O+'_feed09/00001.jpg'
    for ch,p,l in((1,tf[0],'CAM 1  DOOR'),(2,O+'_termfeed/00004.jpg' if os.path.exists(O+'_termfeed/00004.jpg') else near(40) if fr else old%2,'CAM 2  CORNER'),(3,tf[1],'CAM 3  STREET N'),(4,tf[2],'CAM 4  ROOF')):
        for k in range(1,9): cctv(p,ch*50+k,l).save(f'{H}/ch{ch}_{k:02d}.jpg',quality=88)
    im=Image.new('RGBA',(512,512),(0,0,0,0)); d=ImageDraw.Draw(im); f=ImageFont.truetype(MF%'-Bold',18)
    for k in range(50):
        t='12-30-2026 22:44:%02d'%(7+k) if k<25 else '12-30-2026 22:31:%02d'%(17+k-25)
        for dx,dy in((-1,0),(1,0),(0,-1),(0,1)): d.text((4+256*(k//25)+dx,k%25*20-1+dy),t,font=f,fill=(0,0,0,255))
        d.text((4+256*(k//25),k%25*20-1),t,font=f,fill=(238,240,238,255))
    im.save(H+'/osd.png')

def stains():
    W=512; y,x=np.mgrid[0:W,0:W]/W-.5; g=np.random.default_rng(9); n=np.asarray(Image.fromarray((g.random((9,9))*255).astype('uint8')).resize((W,W),Image.BICUBIC)).astype(float)/255-.5
    n2=np.asarray(Image.fromarray((g.random((60,60))*255).astype('uint8')).resize((W,W),Image.BICUBIC)).astype(float)/255
    r=np.hypot(x*1.15,(y+.05)*.85)+.10*n+.05*np.where(y>.05,(y-.05)*1.4,0); ridge=.5+.5*np.sin(r*2*math.pi*34+n*3); e=np.hypot(x/.36,y/.46)+.25*n; m=np.clip((1-e)/.18,0,1); a=m*(.22+.78*np.clip(ridge*1.5-.25,0,1))*np.clip(.15+1.5*n2-.35*n,0,1)
    Image.fromarray((a*255).clip(0,255).astype('uint8')).save(H+'/print.png')
    hw=R+'/fonts/LXGWWenKaiTC-Regular.ttf'
    def hand(im,L):
        d=ImageDraw.Draw(im); q=random.Random(6)
        for x,y,t,s,c in L:
            f=ImageFont.truetype(hw,s)
            for ch in t:
                o=q.uniform(-2.5,2.5)
                for w in(0,1.3,2.4): d.text((x+w,y+o+w*.3),ch,font=f,fill=c)
                x+=f.getlength(ch)*.97+q.uniform(-1,1)
        return im
    b=(28,34,92); im=Image.new('RGB',(512,512),(238,214,92)); hand(im,[(40,60,'HEAT OUT!!',74,b),(48,160,'since 12/23',58,b),(44,240,'#26-4471',58,b),(50,318,'3rd call',58,b),(60,410,'swap batt 11 pm',46,(150,26,20))]).save(H+'/note.png')
    for n,t in(('tapeL','CAMS'),('tapeR','LIST')): hand(Image.new('RGB',(512,140),(206,190,150)),[(120,18,t,96,(24,24,26))]).save(f'{H}/{n}.png')
right(); left(); stains(); print(len(os.listdir(H)),'files')
