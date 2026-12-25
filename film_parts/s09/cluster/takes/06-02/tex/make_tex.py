"""render script"""
import os,random,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); F=os.path.join(H,'..','..','..','fonts')
def ft(n,s): return ImageFont.truetype(os.path.join(F,{'sb':'NotoSerifSC-Bold.otf','s':'NotoSerifSC-Regular.otf','n':'NotoSansSC-Regular.otf','nb':'NotoSansSC-Bold.otf','h':'LXGWWenKaiTC-Regular.ttf','p':'LiuJianMaoCao-Regular.ttf'}[n]),s)
INK=(38,34,40); PEN=(20,44,140); RED=(176,22,26); GOLD=(150,108,48)
def sheet(w,h,c,seed):
    r=random.Random(seed); im=Image.new('RGB',(w,h),c); n=Image.effect_noise((w//3,h//3),14).resize((w,h)).filter(ImageFilter.GaussianBlur(1.2)); im=Image.blend(im,Image.merge('RGB',(n,n,n)),.035); return im,ImageDraw.Draw(im),r
def fbm(w,h,seed,sc=6,oc=5):
    g=np.random.default_rng(seed); a=np.zeros((h,w)); k=1
    for o in range(oc):
        n=sc*2**o; b=g.random((max(2,n*h//w)+1,n+1)); a+=k*np.asarray(Image.fromarray((b*255).astype('uint8')).resize((w,h),Image.BICUBIC),float)/255; k*=.5
    return (a-a.min())/(a.max()-a.min())
def age(im,name,seed,folds=(),stains=0,amt=1.0):
    """render script"""
    w,h=im.size; g=np.random.default_rng(seed); A=np.asarray(im,float)/255; Y,X=np.mgrid[0:h,0:w]; u=X/w; v=Y/h
    rid=np.zeros((h,w))
    for k in range(3): rid=np.maximum(rid,(1-np.abs(2*fbm(w,h,seed+k,3+2*k,3)-1))**26*(.9-.2*k))
    rid*=np.clip(fbm(w,h,seed+9,2,3)*2.2-.75,0,1); H=.5+.22*rid+.12*(fbm(w,h,seed+5,60,3)-.5); M=np.ones((h,w))
    for ax,q in folds:
        d=(v-q if ax=='h' else u-q)*(h if ax=='h' else w)+3*np.sin((X if ax=='h' else Y)/90+seed); z=w/900
        M*=1-.20*np.exp(-(d/(1.6*z))**2)*(.4+.6*fbm(w,h,seed+21,12,4)); M*=1-.055*np.clip(1-d/(60*z),0,1)*(d>0); H+=-.45*np.exp(-np.abs(d)/(7*z))
    M*=1-.10*rid
    tint=np.ones((h,w,3))
    for k in range(stains):
        cx,cy,r=g.uniform(.05,.95)*w,g.uniform(.05,.95)*h,g.uniform(.07,.11)*w; n=fbm(w,h,seed+31+k,5,4); R=np.hypot(X-cx,Y-cy)*(1+.35*(n-.5)); ring=np.exp(-((R-r)/(.0045*w))**2)*(.3+n)+.22*(R<r); tint*=1-(.20*amt*ring)[...,None]*np.array([.45,.75,1.25]); H+=.10*(R<r)*fbm(w,h,seed+41,26,3)
    e=np.minimum.reduce([X,Y,w-1-X,h-1-Y])/w; dirt=np.exp(-e/.012)*fbm(w,h,seed+51,14,4); tint*=1-(.16*amt*dirt)[...,None]*np.array([.7,.9,1.1])
    sm=np.clip(fbm(w,h,seed+61,4,5)-.52,0,1)*.20*amt; tint*=1-sm[...,None]*np.array([.55,.75,1.0])
    A=np.clip(A*M[...,None]*tint,0,1); Image.fromarray((A*255).astype('uint8')).save(f'{H_}/{name}.png'); Image.fromarray((np.clip(H,0,1)*255).astype('uint8')).resize((w*2//3,h*2//3)).save(f'{H_}/{name}_h.png')
H_=H
def ct(d,x,y,t,f,c=INK): d.text((x,y),t,font=f,fill=c,anchor='mm')
def spaced(d,x,y,t,f,c,sp):
    w=sum(d.textlength(a,font=f)+sp for a in t)-sp; x-=w/2
    for a in t: d.text((x,y),a,font=f,fill=c,anchor='lm'); x+=d.textlength(a,font=f)+sp
def loop(d,r,x,y,a,b,c=PEN,w=6,turns=1.15,k=0):
    P=[]; o=r.uniform(0,6)
    for i in range(80):
        t=i/79*turns*2*math.pi+o; g=1+.05*math.sin(1.7*t+o)+.04*i/79; P.append((x+a*g*math.cos(t),y+b*g*math.sin(t)))
    d.line(P,fill=c,width=w,joint='curve')
def hand(im,x,y,t,s,c=PEN,rot=4,f='p'):
    fo=ft(f,s); L=Image.new('L',(int(fo.getlength(t))+60,int(s*1.8)),0); ImageDraw.Draw(L).text((30,s*.9),t,font=fo,fill=255,anchor='lm',stroke_width=max(1,s//40)); L=L.rotate(rot,expand=True,resample=3); im.paste(Image.new('RGB',L.size,c),(int(x),int(y-L.size[1]/2)),L)

im,d,r=sheet(1470,1050,(238,233,220),1)
spaced(d,735,90,'WEDDING RECEPTION',ft('sb',64),INK,10); ct(d,735,160,'ESTIMATE  ·  June  ·  Long Island, New York',ft('s',36),(90,84,84))
d.line((90,205,1380,205),fill=INK,width=4)
for x,t in((220,'GUESTS'),(610,'PER PLATE'),(1125,'TOTAL')): ct(d,x,250,t,ft('nb',34),(110,104,100))
for x,t,z in((220,'312',132),(400,'×',80),(610,'$285.00',90),(830,'=',80),(1125,'$88,920.00',92)): ct(d,x,365,t,ft('sb',z))
d.line((90,480,1380,480),fill=(120,112,104),width=3)
y=555
for a,b in(('String Quartet','extra'),('Band','extra')):
    d.text((110,y),a,font=ft('s',58),fill=INK,anchor='lm'); d.text((1370,y),b,font=ft('s',46),fill=(110,104,100),anchor='rm')
    for x in range(560,1040,18): d.ellipse((x,y+14,x+4,y+18),fill=(120,112,104))
    y+=92
d.line((90,720,1380,720),fill=(120,112,104),width=3); d.text((110,790),'Dinner only. Entrée choice due with reply cards.',font=ft('s',38),fill=(90,84,84),anchor='lm')
d.line((800,960,1370,960),fill=INK,width=3); d.text((800,990),'Signature',font=ft('s',28),fill=(110,104,100),anchor='lm')
loop(d,r,1125,372,262,84,RED,9,1.9); loop(d,r,220,370,140,86,PEN,8,1.2); hand(im,1050,590,'!!',190,RED,-8,'h')
hand(im,150,890,'both??',150,PEN,5); d.line([(500,850),(560,700),(545,575)],fill=PEN,width=6); age(im,'quote',100,(('v',.335),('v',.667)),2,1.0)

im,d,r=sheet(1330,980,(232,230,222),2); spaced(d,665,55,'SEATING CHART',ft('sb',48),INK,8); d.rectangle((500,95,830,150),outline=INK,width=4); ct(d,665,122,'HEAD TABLE',ft('nb',28)); d.rectangle((540,420,790,600),outline=INK,width=4); ct(d,665,510,'DANCE FLOOR',ft('nb',26))
n=1; bad={4,9,17,22}
for j in range(5):
    for i in range(8):
        x=110+i*159; y=235+j*160
        if 480<x<850 and 380<y<640: continue
        d.ellipse((x-46,y-46,x+46,y+46),outline=INK,width=4)
        for k in range(10): a=k*math.pi/5; d.ellipse((x+60*math.cos(a)-7,y+60*math.sin(a)-7,x+60*math.cos(a)+7,y+60*math.sin(a)+7),outline=INK,width=2)
        ct(d,x,y,str(n),ft('sb',44))
        if n in bad:
            for q in range(4): d.line((x-50,y-26+q*16+r.randint(-6,6),x+52,y-20+q*15+r.randint(-8,8)),fill=RED,width=6)
            hand(im,x+20,y-62,str({4:22,9:4,17:31,22:9}[n]),84,RED,6)
        n+=1
d=ImageDraw.Draw(im); d.line([(140,400),(250,470),(330,560)],fill=PEN,width=7); d.line([(330,560),(290,548)],fill=PEN,width=7); d.line([(330,560),(322,520)],fill=PEN,width=7); age(im,'chart',107,(('v',.5),('h',.5)),2,1.0)

im,d,r=sheet(890,1246,(243,238,226),3); d.rectangle((45,45,845,1201),outline=GOLD,width=5); d.rectangle((60,60,830,1186),outline=GOLD,width=2)
for y,t,f,c in((210,'Mr. Richie Palmeri',ft('s',58),INK),(290,'requests the honor of your presence',ft('s',38),INK),(350,'at the marriage of his daughter',ft('s',38),INK)): ct(d,445,y,t,f,c)
spaced(d,445,560,'WEDDING',ft('sb',96),GOLD,14); ct(d,445,760,'in the month of June',ft('s',48)); ct(d,445,840,'Long Island, New York',ft('s',48)); ct(d,445,1020,'Dinner and dancing to follow',ft('s',38),(100,92,90)); age(im,'invite',114,(),1,1.0)

for k in range(4):
    im,d,r=sheet(890,624,(244,239,228),10+k); spaced(d,445,80,'KINDLY REPLY',ft('sb',50),GOLD,8)
    d.text((70,190),'M',font=ft('s',56),fill=INK,anchor='lm'); d.line((130,212,820,212),fill=INK,width=3)
    for i,(x,y,t) in enumerate(((90,300,'accepts'),(480,300,'regrets'),(90,440,'Filet Mignon'),(480,440,'Sea Bass'))):
        d.rectangle((x,y-20,x+40,y+20),outline=INK,width=4); d.text((x+60,y),t,font=ft('s',46),fill=INK,anchor='lm')
    s=[(90,300),((90,440) if k%2==0 else (480,440))]
    for x,y in s: d.line([(x-4,y-6),(x+16,y+20),(x+62,y-46)],fill=PEN,width=9)
    ct(d,445,555,'June  ·  312 guests',ft('s',32),(110,100,96)); age(im,f'rsvp{k}',200+k*5,(),1 if k%2 else 0)

im,d,r=sheet(890,510,(240,236,228),20); d.line((120,330,770,330),fill=INK,width=3); spaced(d,445,215,'String Quartet',ft('s',104),INK,2); spaced(d,445,400,'WEDDINGS',ft('s',44),(90,84,84),14); age(im,'quartet',121,(),1,1.0)
im,d,r=sheet(890,510,(26,26,34),21); spaced(d,445,215,'THE BAND',ft('nb',128),(232,190,84),6); spaced(d,445,390,'WEDDINGS',ft('nb',50),(220,214,204),14); age(im,'band',128,(('v',.13),),1,1.0)

im,d,r=sheet(1050,1550,(246,241,229),30); d.rectangle((40,40,1010,1510),outline=GOLD,width=7); d.rectangle((60,60,990,1490),outline=GOLD,width=2)
spaced(d,525,170,'MENU',ft('sb',150),GOLD,30); d.line((330,275,720,275),fill=GOLD,width=4)
y=380
for t in('Oysters','Baked Clams','Prosciutto di Parma',None,'Lobster Ravioli',None,'Filet Mignon','or Sea Bass',None,'Cannoli'):
    if t is None: ct(d,525,y-12,'·',ft('sb',60),GOLD); y+=66; continue
    ct(d,525,y,t,ft('sb',80)); y+=126
age(im,'menu',135,(('h',.52),),1,0.6)

im,d,r=sheet(960,360,(246,243,234),40); d.rectangle((14,14,946,346),outline=GOLD,width=6); hand(im,60,175,'Wedding · June',112,PEN,2,'h'); age(im,'label',142,(),1,1.0)

w,h=1400,980; n=fbm(w,h,300,5,6); g=np.random.default_rng(3); fi=np.zeros((h,w)); L=Image.new('L',(w,h),0); d=ImageDraw.Draw(L)
for i in range(5200):
    x,y,a,l=g.uniform(0,w),g.uniform(0,h),g.normal(0,.5),g.uniform(8,46); d.line((x,y,x+l*math.cos(a),y+l*math.sin(a)),fill=int(g.uniform(60,200)))
fi=np.asarray(L.filter(ImageFilter.GaussianBlur(.8)),float)/255
A=np.array([.50,.335,.19])*(0.80+.34*n+.16*fi)[...,None]; age(Image.fromarray((np.clip(A,0,1)*255).astype('uint8')),'kraft',310,(('v',.06),('h',.33)),3,1.3)
