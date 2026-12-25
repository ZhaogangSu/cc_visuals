"""render script"""
import numpy as np,sys,math,os
from PIL import Image,ImageDraw,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));O=H+'/door_inner_tex/';TEX=H+'/../../tex/14/';rng=np.random.default_rng(1403)
def nz(h,w,cy,cx,o=5,ro=.55):
    a=0;A=0
    for k in range(o):
        g=rng.random((max(2,int(h/cy*2**k)+3),max(2,int(w/cx*2**k)+3)));a=a+np.asarray(Image.fromarray((g*255).astype('u1')).resize((w,h),Image.BICUBIC),'f4')/255*ro**k;A+=ro**k
    return a/A

W,HH=4096,512
im=Image.open(sys.argv[1]).convert('L');w0=im.size[0];g=np.asarray(im,'f4')/255;row=int(w0*.24);g=g[row:row+int(w0*.114)];g=np.concatenate([g,g[:,::-1]],1)[:, :int(w0*1.14)]
g=np.asarray(Image.fromarray((g*255).astype('u1')).resize((W,HH),Image.LANCZOS),'f4')/255;lo=np.asarray(Image.fromarray((g*255).astype('u1')).filter(ImageFilter.GaussianBlur(60)),'f4')/255;d=(g-lo);d=d/d.std()
yy=(np.arange(HH)/HH)[:,None];xx=(np.arange(W)/W)[None]*10
warp=nz(HH,W,300,900,4);fig=np.sin((yy*5.+warp*7.+.35*np.sin(xx*.9))*6.28);fig=.5+.5*fig;pore=(nz(HH,W,2.2,70,2)>.66).astype('f4')*.8*nz(HH,W,60,200,3)
v=np.clip(.52+d*.13+(fig-.5)*.42+(nz(HH,W,90,500)-.5)*.7-pore*.55,0,1)[...,None]
c0,c1,c2=np.array([.030,.011,.006]),np.array([.115,.045,.020]),np.array([.27,.125,.055]);col=np.where(v<.5,c0+(c1-c0)*v*2,c1+(c2-c1)*(v*2-1))

crk=Image.new('L',(W*2,HH*2),0);dr=ImageDraw.Draw(crk);lift=Image.new('L',(W*2,HH*2),0);dl=ImageDraw.Draw(lift)
def split(x,y,L,w,dl_=True):
    p=[];a=0;n=int(L/6)
    for i in range(n):
        a=a*.86+rng.normal(0,.05);y+=a*6*.5+(rng.normal(0,1.6) if rng.random()<.06 else 0);t=i/n;ww=w*(math.sin(math.pi*min(1,t*1.15+.02))**.6)*(.65+.6*rng.random());p.append((x+i*6,y,ww))
    for (x0,y0,w0_),(x1,y1,w1) in zip(p,p[1:]):
        dr.line((x0,y0,x1,y1),fill=255,width=max(1,int(round(w0_))))
        if dl_:dl.line((x0,y0,x1,y1),fill=150,width=int(w0_*5+6))
        if rng.random()<.02 and L>300:split(x0,y0,L*.16,max(1,w*.4),False)
S=W*2/1.14
for y,z,L,w in((.33,.60,.155,7),(.47,.27,.12,5),(.215,.42,.07,4),(.72,.74,.21,6),(.60,.36,.05,3),(.98,.5,.09,4)):split(y*S,z*HH*2,L*S,w)
for _ in range(420):
    x=(rng.normal(.36,.13) if rng.random()<.75 else rng.uniform(0,1.14))*S;y=rng.beta(.7,.9)*HH*2;L=rng.exponential(55)+18;a=rng.normal(math.pi/2,.32);n=int(L/5)
    for i in range(n):
        x1=x+5*math.cos(a);y1=y+5*math.sin(a);a+=rng.normal(0,.16);dr.line((x,y,x1,y1),fill=int(80+rng.random()*70),width=1 if rng.random()<.8 else 2);x,y=x1,y1
C=np.asarray(crk.resize((W,HH),Image.LANCZOS),'f4')/255;Lf=np.asarray(lift.filter(ImageFilter.GaussianBlur(7)).resize((W,HH),Image.LANCZOS),'f4')/255*(.4+.9*nz(HH,W,40,60,4))
chip=np.clip((Lf*1.5+nz(HH,W,26,40,5)*1.05-1.05)*9,0,1);ed=np.minimum(yy,1-yy);chip=np.maximum(chip,np.clip((nz(HH,W,18,50,5)-.60-ed*5)*10,0,1))
raw=np.array([.36,.205,.095])*(.8+.5*d[...,None]*.12);col=col*(1-chip[...,None])+raw*chip[...,None]*.75;col=col*(1-.93*np.clip(C*1.2,0,1)[...,None]);col=np.clip(col+Lf[...,None]*np.array([.055,.036,.022])*(1-C[...,None]),0,1)
srgb=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.power(np.maximum(a,1e-6),1/2.4)-.055)
Image.fromarray((srgb(col)*255).astype('u1')[::-1]).save(O+'trim_diff.jpg',quality=91)
Image.fromarray((np.stack([C,np.clip(Lf,0,1),chip],-1)*255).astype('u1')[::-1]).save(O+'trim_crack.jpg',quality=93,subsampling=0)

for n,s in(('leather014_h',1024),('dust014_a',1024),('scratch003_a',1024),('finger009_a',1024),('lint013_a',768)):Image.open(TEX+n+'.jpg').convert('L').resize((s,s),Image.LANCZOS).save(O+n+'.jpg',quality=88)
print({f:os.path.getsize(O+f) for f in os.listdir(O)})
