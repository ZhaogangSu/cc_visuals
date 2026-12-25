
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import os,random,math
H0=os.path.dirname(os.path.abspath(__file__)); F=os.path.join(H0,'../../fonts/'); O=os.path.join(H0,'tex/'); os.makedirs(O,exist_ok=True)
b=lambda s:ImageFont.truetype(F+'NotoSansSC-Bold.otf',s); r=lambda s:ImageFont.truetype(F+'NotoSansSC-Regular.otf',s); hw=lambda s:ImageFont.truetype(F+'LXGWWenKaiTC-Regular.ttf',s)
W,H=456,600
def screen(k):
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im); na=k=='na'
    for y in range(H):
        t=y/H; c=(int(20+50*t),int(24+18*t),int(34+20*t)) if na else (int(8+12*t),int(44+58*t),int(84+76*t)); d.line([(0,y),(W,y)],fill=c)
    d.rectangle((0,0,W,58),fill=(6,10,18))
    for j in range(4): d.rectangle((18+j*13,42-j*8,26+j*13,47),fill=(230,240,245) if j<2 else (80,90,100))
    d.text((W/2,28),'4:40',font=b(37),fill=(235,240,245),anchor='mm'); d.rectangle((W-70,17,W-24,41),outline=(230,240,245),width=3); d.rectangle((W-64,23,W-55,35),fill=(255,90,60)); d.rectangle((W-23,24,W-18,34),fill=(230,240,245))
    if na: d.text((W/2,212),'无人接听',font=b(102),fill=(255,238,225),anchor='mm'); d.text((W/2,350),'第11通',font=b(80),fill=(255,170,120),anchor='mm'); d.text((W/2,452),'00:49',font=r(56),fill=(200,200,205),anchor='mm')
    else:
        d.text((W/2,170),'呼叫中',font=b(112),fill=(255,255,255),anchor='mm'); d.text((W/2,310),'第11通',font=b(88),fill=(255,226,120),anchor='mm'); d.text((W/2,430),'00:%02d'%k,font=b(76),fill=(235,248,255),anchor='mm')
        for j in range(3): d.ellipse((W/2-54+j*46,490,W/2-38+j*46,506),fill=(255,255,255) if j<=k%3 else (70,130,170))
    d.rectangle((0,H-60,W,H),fill=(6,10,18)); d.text((20,H-31),'静音',font=r(34),fill=(220,230,235),anchor='lm'); d.text((W-20,H-31),'重拨' if na else '挂断',font=r(34),fill=(255,130,110),anchor='rm'); return im
for i in range(9): screen(41+i).save(O+f's{i}.png')
screen('na').save(O+'s9.png')
R=random.Random(11)
def scrawl(d,x,y,w,h,col,W0):
    P=[]; cx=x; q=random.Random(int(y*7+w)); first=True
    while cx<x+w:
        up=h*(1.0 if first else q.choice((.30,.34,.38,.36,.9,.42))); lo=h*(.32 if q.random()<.14 else 0); wd=h*q.uniform(.20,.36)*(1.5 if first else 1)
        for k in range(13):
            t=k/12*6.283; a=(up+lo)*(.5-.5*math.cos(t))-lo*(k/12); P.append((cx+wd*k/12+up*.30*(.5-.5*math.cos(t))+h*.05*math.sin(t*2),y-a+h*.02*q.uniform(-1,1)))
        cx+=wd; first=False
        if q.random()<.16 and len(P)>40: d.line(P,fill=col,width=wd_(q,W0),joint='curve') if 0 else d.line(P,fill=col,width=W0,joint='curve'); P=[]; cx+=h*.32; first=True
    if len(P)>1: d.line(P,fill=col,width=W0,joint='curve')
def page(cross):
    W,H=900,1440; im=Image.new('RGB',(W,H),(232,224,202)); d=ImageDraw.Draw(im); px=im.load()
    for k in range(9000):
        x,y=R.randrange(W),R.randrange(H); c=R.randrange(-9,6); px[x,y]=tuple(max(0,v+c) for v in px[x,y])
    for y in range(190,H-30,100): d.line((0,y,W,y),fill=(158,180,196),width=3)
    d.line((96,0,96,H),fill=(205,120,115),width=3)
    ink=(24,34,92)
    if cross:
        t=Image.new('L',(W,190),0); ImageDraw.Draw(t).text((130,40),'Funeral Homes',font=hw(108),fill=255); im.paste(ink,(0,0),t.rotate(1.5)); d.line((130,172,770,164),fill=ink,width=6)
    n=0
    for y in range(290,H-30,100):
        if n>(10 if cross else 4): break
        w=R.uniform(230,350); scrawl(d,120,y-12,w,62,ink,6)
        t=Image.new('L',(W,110),0); ImageDraw.Draw(t).text((120+w+30,18),('718 '+'%d%d%d '%(R.randrange(2,9),R.randrange(10),R.randrange(10)) if R.random()<.0 else '718-555-01%02d'%R.randrange(10,99)),font=hw(58),fill=255); im.paste(ink,(0,int(y-88)),t.rotate(R.uniform(-1,1)))
        if cross:
            for q in range(R.choice((2,2,3))):
                y0=y-40+R.uniform(-14,12); P=[(100+k*(750/24)+R.uniform(-3,3),y0+(k-12)*R.uniform(-.6,.1)+9*math.sin(k*.6+q*2+n)) for k in range(25)]; d.line(P,fill=(14,18,54),width=7+n//3,joint='curve')
        n+=1
    return im.filter(ImageFilter.GaussianBlur(.8))
page(True).save(O+'page_r.png'); page(False).save(O+'page_l.png')

W,H=1920,360; im=Image.new('RGB',(W,H),(236,234,228)); d=ImageDraw.Draw(im); red=(178,14,20)
d.rectangle((0,0,W,44),fill=red); d.rectangle((0,H-44,W,H),fill=red)
for i in range(3):
    x=i*640; d.text((x+296,142),'EVIDENCE',font=b(106),fill=red,anchor='mm'); d.text((x+296,232),'DO NOT OPEN',font=b(56),fill=(30,28,30),anchor='mm'); d.rectangle((x+590,44,x+640,H-44),fill=red)
    d.line((x+60,300,x+540,300),fill=(60,60,60),width=3)
scrawl(d,780,298,250,44,(20,26,80),6); im.save(O+'seal.png')

W,H=720,440; im=Image.new('RGB',(W,H),(238,212,96)); d=ImageDraw.Draw(im); d.rectangle((14,14,W-14,H-14),outline=(150,30,20),width=7)
d.text((W/2,92),'BLUEFIN TUNA',font=b(84),fill=(150,24,18),anchor='mm'); d.text((W/2,196),'蓝鳍金枪鱼',font=b(96),fill=(24,22,24),anchor='mm'); d.text((92,330),'$',font=b(120),fill=(24,22,24),anchor='mm'); d.text((W-110,350),'/LB',font=b(70),fill=(24,22,24),anchor='mm')
scrawl(d,170,370,270,110,(20,26,70),13); st=Image.new('L',(W,H),0); q=ImageDraw.Draw(st)
for k in range(5): x,y,a=R.uniform(0,W),R.uniform(H*.3,H),R.uniform(40,130); q.ellipse((x-a,y-a*.7,x+a,y+a*.7),fill=70)
im.paste((120,96,60),(0,0),st.filter(ImageFilter.GaussianBlur(14))); im.save(O+'tag.png')
