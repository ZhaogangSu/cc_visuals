from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,math,sys
import os;HR=os.path.dirname(os.path.abspath(__file__));O=os.path.join(HR,'tex');F=os.path.join(HR,'..','..','..','fonts','NotoSansSC-Bold.otf');ft=lambda s:ImageFont.truetype(F,s)
R=np.random.RandomState(7)
def n1(n,k,seed):
    r=np.random.RandomState(seed);v=np.zeros(n);a=1.
    for o in range(6):
        p=r.uniform(-1,1,k+3);x=np.linspace(0,k,n,endpoint=False);j=x.astype(int);u=x-j;u=u*u*(3-2*u);v+=a*(p[j]*(1-u)+p[j+1]*u);a*=.5;k*=2
    return v

w,h=768,576;Y,X=np.mgrid[0:h,0:w].astype(float);im=np.zeros((h,w,3))
hz=int(h*.56);t=np.clip(Y/hz,0,1)[...,None]
im=np.array([.16,.30,.62])*(1-t)**1.3+np.array([1.,.62,.28])*t**1.2+np.array([.35,.1,.25])*(4*t*(1-t))*.5
cl=sum(np.outer(n1(h,6*2**0,20+i),np.ones(w))*n1(w,3+i,40+i)[None] for i in range(4));cl=np.clip(cl*.9,0,1)*(1-t[...,0]*.6)
im+=cl[...,None]*np.array([.5,.3,.25])
sx,sy=w*.63,hz-46;d=np.hypot(X-sx,Y-sy);im+=np.exp(-(d/90)**2)[...,None]*np.array([.6,.4,.15]);im=np.where((d<30)[...,None],np.array([1.,.95,.72]),im)
for k,(b,a,c,s) in enumerate([(70,46,(.42,.30,.48),1),(38,34,(.24,.20,.40),2),(12,26,(.10,.12,.24),3)]):
    r=hz-b-a*n1(w,4+2*k,60+s);im=np.where(((Y>r[None])&(Y<hz))[...,None],np.array(c),im)
sea=Y>=hz;u=(Y-hz)/(h-hz);base=np.array([.75,.45,.28])*(1-u[...,None])+np.array([.05,.16,.34])*u[...,None]
wv=np.zeros((h,w))
for i in range(60):
    y0=hz+(R.rand()**1.6)*(h-hz);wv+=np.exp(-((Y-y0-3*np.sin(X/(30+60*R.rand())+i))/(1.2+5*(y0-hz)/(h-hz)))**2)*R.uniform(-.25,.3)
gl=np.exp(-((X-sx)/(18+70*u))**2)*(.5+.5*np.sin(Y*1.9+np.sin(X*.2)))
im=np.where(sea[...,None],base+wv[...,None]*np.array([.6,.6,.7])+gl[...,None]*np.array([1.,.7,.3]),im)
I=Image.fromarray((np.clip(im,0,1)*255).astype('uint8'));D=ImageDraw.Draw(I)
px,py=130,h
pts=[(px+70*(s**1.7),py-400*s) for s in np.linspace(0,1,30)]
for i in range(29): D.line([pts[i],pts[i+1]],fill=(12,12,18),width=int(15-7*i/29))
cx,cy=pts[-1]
for a in range(-200,30,23):
    a=math.radians(a);L=150;q=[(cx+L*s*math.cos(a),cy+L*s*math.sin(a)+110*s*s) for s in np.linspace(0,1,14)]
    for i,(x,y) in enumerate(q):
        l=34*math.sin(math.pi*min(1,.15+i/14));D.line([(x,y),(x-8,y+l)],fill=(12,14,18),width=7);D.line([(x,y),(x+10,y+l*.8)],fill=(12,14,18),width=5)
I=I.filter(ImageFilter.GaussianBlur(1.6)).resize((512,384));I.save(O+'/tv.png')

I=Image.new('RGB',(1024,512),(238,232,214));D=ImageDraw.Draw(I)
D.rectangle((0,0,1024,40),fill=(24,98,58));D.rectangle((0,472,1024,512),fill=(24,98,58));D.rectangle((0,46,1024,54),fill=(196,160,70));D.rectangle((0,458,1024,466),fill=(196,160,70))
D.ellipse((222,70,802,440),fill=(178,24,28),outline=(196,160,70),width=12)
f=ft(150);s='榕潮';b=D.textbbox((0,0),s,font=f,stroke_width=5);D.text((512-(b[2]-b[0])/2-b[0],98),s,font=f,fill=(255,250,235),stroke_width=5,stroke_fill=(255,250,235))
f=ft(88);s='啤 酒';b=D.textbbox((0,0),s,font=f,stroke_width=2);D.text((512-(b[2]-b[0])/2-b[0],290),s,font=f,fill=(250,222,140),stroke_width=2,stroke_fill=(250,222,140))
f=ft(40)
for x in(110,914):
    for i,c in enumerate('福建本地产' if x<500 else '净含量六四'): pass
D.text((60,230),'福 建',font=ft(56),fill=(24,98,58));D.text((845,230),'640ml',font=ft(46),fill=(24,98,58))
a=np.asarray(I).astype(float);a*=(1-.10*R.rand(512,1024,1));I=Image.fromarray(a.astype('uint8'));I.save(O+'/beer.png')

g=np.zeros((512,512,3));Y,X=np.mgrid[0:512,0:512]/512*2*np.pi
p=np.sin(4*X)*np.sin(4*Y);q=np.cos(2*X)+np.cos(2*Y);g[:]=(.17,.02,.035);g[p>.45]=(.42,.24,.07);g[(p<-.5)]=(.06,.03,.12);g[np.abs(q)<.08]=(.40,.25,.08);g*=(.7+.6*R.rand(512,512,1));Image.fromarray((np.clip(g,0,1)*255).astype('uint8')).save(O+'/carpet.png')

n,T=24,400;prof=np.array([.18,.3,.22,.5,.38,.72,.5,.95,.66,.42,.8,1.,.74,.5,.88,.6,.36,.66,.44,.28,.52,.3,.2,.14])
t=np.arange(T)/30;beat=.42+.58*np.exp(-((t*2.1)%1)*2.4);W=np.zeros((T,n))
for i in range(n): W[:,i]=prof[i]*beat*(.80+.20*np.sin(t*9+i*1.7))
Image.fromarray((np.clip(W,.05,1)[::-1]*255).astype('uint8')).convert('RGB').save(O+'/wave.png')

I=Image.new('RGB',(512,512),(246,240,226));D=ImageDraw.Draw(I)
for i in range(-1,5):
    for j in range(5): D.text((i*150+(j%2)*75,j*110+20),'豆浆',font=ft(42),fill=(206,64,44))
I.save(O+'/film.png')
I=Image.new('RGB',(1024,512),(250,246,236));D=ImageDraw.Draw(I)
for x in(256,768):
    D.text((x-116,120),'豆浆',font=ft(116),fill=(196,52,36),stroke_width=2,stroke_fill=(196,52,36));D.text((x-82,270),'现 磨',font=ft(62),fill=(196,52,36))
    D.line((x-120,360,x+120,360),fill=(196,52,36),width=6)
I.save(O+'/cup.png')
