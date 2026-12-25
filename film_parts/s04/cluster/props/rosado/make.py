"""render script"""
from PIL import Image,ImageDraw,ImageFont
import math,os
D=os.path.dirname(os.path.abspath(__file__));F=os.path.join(D,'../../fonts/')
PINK=(244,166,184);DEEP=(196,40,92);CREAM=(255,246,240)
def flower(size,col,heart):
    n=size*4;im=Image.new('RGBA',(n,n),(0,0,0,0));c=n/2
    for k in range(5):
        a=-math.pi/2+k*math.tau/5;p=[]
        for i in range(97):
            t=i/96*math.pi;r=n*.47*math.sin(t)**.62*(1-.10*math.exp(-((t-math.pi/2)/.13)**2));w=(t-math.pi/2)*.40
            p.append((c+r*math.cos(a+w),c+r*math.sin(a+w)))
        ImageDraw.Draw(im).polygon([(c,c)]+p,fill=col+(255,))
    d=ImageDraw.Draw(im);q=n*.085;d.ellipse((c-q,c-q,c+q,c+q),fill=heart+(255,) if heart else (0,0,0,0))
    return im.resize((size,size),Image.LANCZOS)
def text(d,cx,y,s,f,sp,col):
    w=sum(d.textlength(ch,font=f) for ch in s)+sp*(len(s)-1);x=cx-w/2
    for ch in s:d.text((x,y),ch,font=f,fill=col,anchor='ls');x+=d.textlength(ch,font=f)+sp
    return w
def logo(col,heart,W=2400,H=1200):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im)
    fl=flower(330,col,heart);im.alpha_composite(fl,(W//2-165,90))
    text(d,W/2,800,'ROSADO',ImageFont.truetype(F+'NotoSerifSC-Bold.otf',400),70,col+(255,))
    w=text(d,W/2,1020,'NAILS',ImageFont.truetype(F+'NotoSansSC-Regular.otf',150),110,col+(255,))
    for s in(-1,1):x=W/2+s*(w/2+80);d.line((x,968,x+s*420,968),fill=col+(255,),width=8)
    return im
logo(DEEP,PINK).save(D+'/logo_deep.png');logo(CREAM,None).save(D+'/logo_cream.png')
w=Image.new('RGBA',(2400,1200),(0,0,0,255));w.alpha_composite(logo((255,255,255),None));w.convert('L').save(D+'/logo_mask.png')
c=Image.new('RGBA',(2100,1200),PINK+(255,));L=logo(DEEP,CREAM).resize((1560,780),Image.LANCZOS);c.alpha_composite(L,(270,60))
text(ImageDraw.Draw(c),1050,1010,'E 149TH ST · BRONX, NY',ImageFont.truetype(F+'NotoSansSC-Regular.otf',58),10,DEEP+(255,));c.convert('RGB').save(D+'/card_front.png')
