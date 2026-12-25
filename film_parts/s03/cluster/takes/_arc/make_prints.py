
from PIL import Image, ImageFilter, ImageDraw, ImageFont, ImageOps
import numpy as np, random, os
R='/home/user/vrcg/'; rng=np.random.default_rng(19); rr=random.Random(19); W,H=1140,760
SRC={i:Image.open(f'/tmp/q/out/_arc/{i:05d}.jpg').convert('RGB') for i in range(1,9)}
A=lambda im:np.asarray(im).astype(float)/255
img=lambda a:Image.fromarray((np.clip(a,0,1)*255).astype('uint8'))
yy,xx=np.mgrid[-1:1:H*1j,-1:1:W*1j]
def curve(a,k=1.12): m=np.clip(a,0,1); return m*(1-k*0)+ (m-.5)*(k-1)*np.sin(np.pi*m)
def look(a,s):
    g=a.mean(2,keepdims=True)
    if s=='kodak': return (g*.15+a*.85)**.92*np.array((1.08,1.0,.86))+np.array((.03,.015,0))
    if s=='fade': return ((g*.45+a*.55)*np.array((1.06,.96,.84)))*.74+.17
    if s=='bw': g=np.clip((g-.04)*1.25,0,1)**.95; return np.repeat(g,3,2)*np.array((1.0,.985,.95))
    if s=='digi': return (g*.1+a*.9)*np.array((.95,1.0,1.08))
    if s=='magenta': return (g*.35+a*.65)*np.array((1.10,.90,.98))*.86+np.array((.10,.05,.06))
    if s=='night': return np.clip(a*1.5,0,1)**.85*np.array((1.05,1,.92))
def fx(im,k):
    d=ImageDraw.Draw(im,'RGBA')
    if k=='snow':
        for _ in range(520):
            x,y=rr.uniform(0,W),rr.uniform(0,H); r=rr.choice((1.2,1.6,2.2,3.5,6)); d.ellipse((x-r,y-r*1.2,x+r,y+r*1.2),fill=(250,250,255,int(230/r**.5)))
    if k=='rain':
        for _ in range(700): x,y,l=rr.uniform(0,W),rr.uniform(0,H),rr.uniform(14,38); d.line((x,y,x-l*.12,y+l),fill=(215,225,235,60),width=1)
    if k=='bokeh':
        o=Image.new('L',(W,H),0); ImageDraw.Draw(o).polygon([(0,0),(W*.16,0),(W*.07,H),(0,H)],fill=235); im=Image.composite(Image.new('RGB',(W,H),(9,9,10)),im,o.filter(ImageFilter.GaussianBlur(38)))
    return im

P=[(1,(.12,.02,.70),'kodak','', '05 14 07'),(2,(.10,.0,.88),'fade','','07 22 08'),(3,(.0,.0,.88),'bw','rain','10 30 09'),(4,(.05,.0,.88),'magenta','','03 05 10'),
   (5,(.0,.0,.88),'fade','','02 11 11'),(1,(.28,.10,.45),'digi','','06 18 12'),(6,(.05,.0,.88),'night','snow','12 24 13'),(7,(.06,.0,.88),'magenta','bokeh','04 09 14'),
   (3,(.20,.22,.62),'digi','rain','11 02 15'),(8,(.06,.0,.88),'kodak','bokeh','08 27 16'),(5,(.18,.15,.70),'bw','','05 13 17'),(4,(.25,.12,.60),'kodak','','09 30 18'),
   (6,(.22,.12,.55),'bw','snow','01 19 19'),(2,(.36,.20,.50),'digi','','05 21 20'),(7,(.20,.12,.66),'digi','','12 23 22'),(8,(.24,.14,.56),'bw','','06 06 25')]
f=ImageFont.truetype(R+'cluster/fonts/NotoSansSC-Bold.otf',38)
for i,(k,(x0,y0,w),s,e,st) in enumerate(P):
    im=SRC[k]; sw,sh=im.size; cw=w*sw; ch=min(cw*2/3,sh*(1-y0)); cw=ch*1.5; im=im.crop((int(x0*sw),int(y0*sh),int(x0*sw+cw),int(y0*sh+ch))).resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,60,2))
    im=fx(img(look(A(im),s)),e); a=A(im.filter(ImageFilter.GaussianBlur(.8))); n=rng.normal(0,1,(H//2+1,W//2+1,3)).astype('float32'); n=np.stack([np.asarray(Image.fromarray(n[...,c]).resize((W,H),Image.BICUBIC)) for c in range(3)],2); n=n*.5+n.mean(2,keepdims=True)*.5
    a+=n*(.050 if s in('bw','night') else .030)*(1.1-a); a*=(1-.30*(xx**2+yy**2)/2)[...,None]; im=img(a)
    t=Image.new('RGB',(W,H)); ImageDraw.Draw(t).text((W-250,H-86),st,font=f,fill=(255,105,20)); im=img(1-(1-A(im))*(1-A(t.filter(ImageFilter.GaussianBlur(1.6))))*(1-.35*A(t.filter(ImageFilter.GaussianBlur(7)))))
    p=Image.new('RGB',(1200,800),(228,222,206) if s in('fade','magenta','kodak') else (232,231,226)); p.paste(im,(30,20)); q=A(p)+rng.normal(0,.008,(800,1200,1))
    y2,x2=np.mgrid[0:1:800j,0:1:1200j]; ed=np.minimum(np.minimum(x2,1-x2)*1.5,np.minimum(y2,1-y2)); q*=(1-.22*np.exp(-ed/.012))[...,None]
    for _ in range(rr.randrange(1,4)):
        x,y,an=rr.random(),rr.random(),rr.uniform(0,3.1); dl=np.abs((x2-x)*1.5*np.sin(an)-(y2-y)*np.cos(an)); al=(x2-x)*1.5*np.cos(an)+(y2-y)*np.sin(an); q+=(.30*np.exp(-(dl/.0011)**2)*np.exp(-(al/rr.uniform(.06,.3))**2))[...,None]
    img(q).save(R+f'cluster/lib/s02_archive/{i:02d}.jpg',quality=91)
print('ok')
