"""render script"""
import numpy as np,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); W,Hh=4096,2048; R=np.random.default_rng(13)
def noise(w,h,cell,oct=4):
    a=np.zeros((h,w)); k=1; s=0
    for _ in range(oct):
        g=R.random((max(2,h//cell+2),max(2,w//cell+2))).astype(np.float32); a+=k*np.asarray(Image.fromarray(g).resize((w,h),3)); s+=k; k*=.55; cell=max(2,cell//2)
    return a/s
F=np.zeros((Hh,W)); ppm=W/427.
def print_(cx,cy,ang,a=1.,smear=0):
    n=int(13*ppm)*2; y,x=np.mgrid[-(n//2):n//2,-(n//2):n//2]/ppm; c,s=np.cos(ang),np.sin(ang); u,v=x*c+y*s,-x*s+y*c
    if smear: v=v/(1+smear)
    m=np.clip(1.25-(u/7.2)**2-(v/10.)**2,0,1)**.6; wob=noise(n//2*2,n//2*2,40,3)[:x.shape[0],:x.shape[1]]
    r=np.sqrt((u*1.15)**2+((v+1.5)*.72)**2); ph=2*np.pi*(r+1.1*wob*2+.03*u*v*.2)/.52; ridge=.5+.5*np.sin(ph)
    if smear: ridge=.55+.2*ridge
    p=m*(.32+.68*ridge)*np.clip(noise(n//2*2,n//2*2,30,3)[:x.shape[0],:x.shape[1]]*2.6-.65,0,1)*a
    for i in range(2):
        X=(np.arange(p.shape[1])+int(cx)-p.shape[1]//2)%W; Y=np.arange(p.shape[0])+int(cy)-p.shape[0]//2; ok=(Y>=0)&(Y<Hh)
    F[np.ix_(Y[ok],X)]=np.maximum(F[np.ix_(Y[ok],X)],p[ok])
for g in range(13):
    cx,cy,an=R.uniform(0,W),R.uniform(300,1750),R.uniform(-.6,.6); sm=R.choice([0,0,.6,1.5])
    for i in range(R.integers(2,5)): print_(cx+i*17*ppm*np.cos(an+.2)+R.normal(0,10),cy+i*17*ppm*np.sin(an+.2)+R.normal(0,30),an+R.normal(0,.15),R.uniform(.45,1),sm)
for _ in range(16): print_(R.uniform(0,W),R.uniform(200,1900),R.uniform(-1.5,1.5),R.uniform(.3,.9),R.choice([0,0,1.]))

G=Image.new('L',(W,Hh),0); d=ImageDraw.Draw(G)
for _ in range(1500):
    x,y=R.uniform(0,W),Hh*(1-R.random()**1.4); r=R.lognormal(1.6,.75); e=R.uniform(.8,1.35); v=int(R.uniform(50,190)); d.ellipse([x-r,y-r*e,x+r,y+r*e],outline=v,fill=v//4,width=max(1,int(r*.16)))
for _ in range(90):
    x=R.uniform(0,W); y=R.uniform(0,Hh*.6); L=R.uniform(150,1200); w=R.uniform(3,14); v=int(R.uniform(40,130)); P=[]; q=x
    for j in range(14): q+=R.normal(0,1.6); P.append((q,y+L*j/13))
    d.line([(a-w/2,b) for a,b in P],fill=v,width=2); d.line([(a+w/2,b) for a,b in P],fill=v,width=2); a,b=P[-1]; d.ellipse([a-w*.7,b-w,a+w*.7,b+w],outline=min(255,v+60),width=2)
G=np.asarray(G.filter(ImageFilter.GaussianBlur(.9)),float)/255; G=np.clip(G*(.5+1.1*noise(W,Hh,160,5)),0,1)
base=np.linspace(0,1,Hh)[:,None]; G=np.clip(G+np.clip(noise(W,Hh,220,6)+base*.5-.92,0,1)*1.5,0,1)
B=Image.new('L',(W,Hh),0); d=ImageDraw.Draw(B)
for _ in range(650):
    x,y=R.uniform(0,W),R.uniform(0,Hh); L=R.exponential(110); a=R.normal(0,.5) if R.random()<.7 else R.uniform(0,3.1); d.line([x,y,x+L*np.cos(a),y+L*np.sin(a)],fill=int(R.uniform(60,230)),width=1)
B=np.asarray(B.filter(ImageFilter.GaussianBlur(.5)),float)/255
Image.fromarray((np.clip(np.dstack([F,G,B]),0,1)*255).astype(np.uint8)).save(H+'/tex/teaware_mask.jpg',quality=82,subsampling=0)

f=lambda n,s:ImageFont.truetype(H+'/../../fonts/'+n,s); I=Image.new('L',(2048,512),0); d=ImageDraw.Draw(I)
d.text((70,60),'宏兴',font=f('NotoSerifSC-Bold.otf',150),fill=235); d.text((80,260),'HONGXING',font=f('NotoSansSC-Bold.otf',56),fill=225)
d.text((520,90),'电热水壶  HX-0810',font=f('NotoSansSC-Regular.otf',74),fill=215); d.text((520,200),'220V~ 50Hz  1000W  0.8L',font=f('NotoSansSC-Regular.otf',62),fill=215); d.text((520,300),'注意高温  水位勿超过 MAX',font=f('NotoSansSC-Regular.otf',50),fill=200)
d.text((1560,110),'加热',font=f('NotoSansSC-Bold.otf',84),fill=235); d.text((1560,300),'保温',font=f('NotoSansSC-Bold.otf',84),fill=235)
a=np.asarray(I,float)/255; w=noise(2048,512,60,5); w2=noise(2048,512,8,2); a*=np.clip((w*.6+w2*.4)*7-2.25,0,1)
Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(H+'/tex/teaware_label.jpg',quality=88)
