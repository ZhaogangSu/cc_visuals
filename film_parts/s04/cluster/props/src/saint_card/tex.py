"""render script"""
import sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance,ImageChops
O,PH,ACG=sys.argv[1:4];R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),*['..']*4));T=R+'/s04/贴图/'
W,H=1280,2048;rng=np.random.default_rng(35);F=lambda n,s:ImageFont.truetype(T+n+'.ttf',s)
def cloud(w,h,cell,oct=5,seed=1):
    r=np.random.default_rng(seed);a=np.zeros((h,w));k=1.
    for i in range(oct):
        n=max(2,int(w/cell)),max(2,int(h/cell));a+=k*np.asarray(Image.fromarray(r.random(n[::-1]).astype('f4')).resize((w,h),3));k*=.5;cell/=2
    return (a-a.min())/(a.max()-a.min())
def arr(i):return np.asarray(i.convert('RGB')).astype('f4')/255
def img(a):return Image.fromarray((np.clip(a,0,1)*255).astype('uint8'))
yy,xx=np.mgrid[0:H,0:W].astype('f4');edge=np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy,H-1-yy))
def gold(mask,seed):
    """render script"""
    n=cloud(W,H,160,6,seed);g=np.stack([.40+.38*n,.27+.30*n,.075+.14*n],-1);wear=np.clip((cloud(W,H,40,5,seed+9)-.22)/.12,.25,1);return g,(np.asarray(mask).astype('f4')/255*wear)[...,None]
def age(a,seed):
    """render script"""
    L=a.mean(-1,keepdims=True);a=L+(a-L)*.74;a=.026+a*1.08;n=cloud(W,H,700,4,seed)[...,None];a*=np.array([.93,.80,.55])*(1-.16*n)
    st=np.clip(1-edge/(70+110*cloud(W,H,260,5,seed+1)),0,1)[...,None]**1.6;a=a*(1-.62*st)+np.array([.17,.10,.035])*.62*st

    c=1750+.16*(xx-W)+14*(cloud(W,H,120,4,seed+2)-.5);cr=np.exp(-((yy-c)/3.2)**2)*np.clip((xx-W*.62)/200,0,1)*(cloud(W,H,20,3,seed+3)>.42);cr=cr[...,None]*.55
    return a*(1-cr)+np.array([.44,.35,.21])*cr
def frame(d,r1,r2):
    d.rounded_rectangle((r1,r1,W-r1,H-r1),60,outline=255,width=9);d.rounded_rectangle((r2,r2,W-r2,H-r2),46,outline=200,width=3)

m=Image.open(T+'_圣母原图.jpg').convert('RGB');a=arr(m);L=a.max(-1);y,x=np.mgrid[0:a.shape[0],0:a.shape[1]]
g=(a[...,0]-a[...,2])>.22;face=((x/a.shape[1]-.585)/.215)**2+((y/a.shape[0]-.42)/.17)**2<1
k=np.clip((.30-L)/.16,0,1)*(~g)*(~face);k=np.asarray(Image.fromarray((k*255).astype('uint8')).filter(ImageFilter.GaussianBlur(5))).astype('f4')[...,None]/255
a=a*(1-k)+np.clip(np.stack([.022+L*.40,.052+L*.66,.13+L*1.12],-1),0,1)*k;a=a**.92
s=1690/a.shape[0];m=img(a).resize((int(a.shape[1]*s),1690),Image.LANCZOS);x0=int(m.width*.545-W/2);x0=max(0,min(x0,m.width-W));m=m.crop((x0,0,x0+W,1690)).filter(ImageFilter.UnsharpMask(3,60,2))
n=cloud(W,H,500,5,4)[...,None];base=np.array([.045,.065,.125])*(.7+.8*n);base[:1690]=arr(m);k=np.clip((yy-1480)/200,0,1)[...,None];k=k*k*(3-2*k);A=base*(1-k)+np.array([.035,.05,.10])*(.7+.8*n)*k
q=Image.new('L',(W,H),0);d=ImageDraw.Draw(q);frame(d,44,66);d.text((W/2,1790),'Mater Dolorosa',font=F('Pin',158),fill=255,anchor='mm');d.text((W/2,1915),'pray for us',font=F('Pin',92),fill=235,anchor='mm')
gc,gm=gold(q,11);A=A*(1-gm)+gc*gm

img(age(A,21)).filter(ImageFilter.GaussianBlur(.8)).save(O+'/圣卡_圣母.jpg',quality=88)

n=cloud(W,H,520,6,5);v=yy/H;sky=np.stack([.10+.30*n*(1-v)+.20*np.exp(-((v-.55)/.2)**2),.125+.24*n*(1-v)+.12*np.exp(-((v-.58)/.2)**2),.19+.20*n*(1-v)],-1);sky*=(1-.55*(((xx/W-.5)*1.5)**2+((v-.45)*1.1)**2))[...,None]
p=Image.open(PH).convert('RGB');ow,oh=800,1000;s=max(ow/p.width,oh/p.height);p=p.resize((round(p.width*s),round(p.height*s)),Image.LANCZOS);l=(p.width-ow)//2;t=(p.height-oh)//2;p=p.crop((l,t,l+ow,t+oh))
B=img(sky);ma=Image.new('L',(ow*2,oh*2),0);ImageDraw.Draw(ma).ellipse((4,4,ow*2-4,oh*2-4),fill=255);ma=ma.resize((ow,oh),Image.LANCZOS);px,py=(W-ow)//2,320;B.paste(p,(px,py),ma);B=arr(B)
q=Image.new('L',(W,H),0);d=ImageDraw.Draw(q);frame(d,44,66);d.ellipse((px-9,py-9,px+ow+9,py+oh+9),outline=255,width=15);d.ellipse((px-26,py-26,px+ow+26,py+oh+26),outline=190,width=4)
def fit(tx,f,s,w):
    while d.textlength(tx,font=F(f,s))>w:s-=2
    return F(f,s)
d.text((W/2,200),'In Loving Memory of',font=F('Pin',122),fill=250,anchor='mm');d.text((W/2,1480),'Carmelo Bonfiglio',font=fit('Carmelo Bonfiglio','Pin',190,W-190),fill=255,anchor='mm');d.text((W/2,1622),'1935 — 2026',font=F('Barlow',84),fill=255,anchor='mm')
for i,s in enumerate(('Eternal rest grant unto him, O Lord,','and let perpetual light shine upon him.','May he rest in peace. Amen.')):d.text((W/2,1750+i*68),s,font=F('Barlow',50),fill=225,anchor='mm')
gc,gm=gold(q,12);gc=gc*1.12;B=B*(1-gm)+gc*gm
img(age(B,41)).filter(ImageFilter.GaussianBlur(.8)).save(O+'/圣卡_老人.jpg',quality=88)

g=lambda f:np.asarray(Image.open(f'{ACG}/{f}').convert('L').resize((2048,2048),Image.LANCZOS).crop((0,0,1280,2048))).astype('f4')/255
sc=np.clip(g('Scratches003/Scratches003_2K-JPG_Opacity.jpg')*1.9,0,1);im=Image.new('L',(W,H),0);d=ImageDraw.Draw(im)
for i in range(240):
    x,y=rng.uniform(0,W),rng.uniform(0,H);th=rng.normal(.5,.5);l=rng.uniform(80,520);b=rng.normal(0,40);P=[(x+math_*np.cos(th)*l-np.sin(th)*b*4*math_*(1-math_),y+math_*np.sin(th)*l+np.cos(th)*b*4*math_*(1-math_)) for math_ in np.linspace(0,1,14)];d.line(P,fill=int(rng.uniform(50,190)),width=int(rng.integers(1,3)))
sc=np.maximum(sc,np.asarray(im).astype('f4')/255)
oil=np.clip(g('Fingerprints006/Fingerprints006_2K-JPG_Opacity.jpg')*2.2+.42*g('Smear002/Smear002_2K-JPG_Roughness.jpg'),0,1);du=np.clip(g('SurfaceImperfections013/SurfaceImperfections013_2K-JPG_Opacity.jpg')*1.25-.08,0,1)
img(np.stack([sc,oil,du],-1)).save(O+'/圣卡_脏.jpg',quality=84)
