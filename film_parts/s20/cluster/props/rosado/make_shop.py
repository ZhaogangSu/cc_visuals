"""render script"""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,os,sys
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
from make import PINK,DEEP,CREAM,text,F,flower
g=np.random.default_rng(149)
def cloud(w,h,s,o=4):
    a=np.zeros((h,w));k=1;t=0
    for i in range(o):
        c=max(2,s>>i);z=Image.fromarray((g.random((h//c+3,w//c+3))*255).astype('uint8')).resize((w+2*c,h+2*c),3).crop((c,c,c+w,c+h));a+=np.asarray(z)/255*k;t+=k;k*=.55
    return a/t

L=Image.open(D+'/logo_cream.png').crop((120,80,2280,1040));a=np.asarray(L).astype(float);h,w=a.shape[:2]
n=cloud(w,h,40,5);chip=np.clip((n-.705)/.012,0,1);yy,xx=np.mgrid[0:h,0:w];chip*=np.clip((yy-h*.55)/(h*.2),0,1)
gone=(xx>1905+18*np.sin(yy*.7))&(yy>870);al=a[...,3]*(1-chip)*(1-gone);y=cloud(w,h,300,4)
c=np.array(CREAM)*(0.93+.09*y[...,None]);Image.fromarray(np.dstack([c.clip(0,255),al]).astype('uint8'),'RGBA').save(D+'/shop_vinyl.png')
b=np.zeros((h,w))
for _ in range(210):
    r=float(g.choice([3,4,5,7,10,14],p=[.3,.25,.2,.14,.08,.03]));cx,cy=g.random()*w,g.random()*h;i0,i1=int(max(0,cx-r-1)),int(min(w,cx+r+2));j0,j1=int(max(0,cy-r-1)),int(min(h,cy+r+2))
    q=((xx[j0:j1,i0:i1]-cx)**2+(yy[j0:j1,i0:i1]-cy)**2)/r**2;b[j0:j1,i0:i1]=np.maximum(b[j0:j1,i0:i1],np.sqrt(np.clip(1-q,0,1))*r/14)
Image.fromarray((b*255).astype('uint8')).save(D+'/shop_vinyl_bubbles.png')

fl=np.asarray(flower(1400,CREAM,None)).astype(float);ch=np.clip((cloud(1400,1400,50,5)-.715)/.012,0,1);fl[...,3]*=1-ch;fl[...,:3]=np.array(CREAM)*(.92+.10*cloud(1400,1400,400,4)[...,None]);Image.fromarray(fl.clip(0,255).astype('uint8'),'RGBA').save(D+'/shop_flower.png')

W,H=4096,640;im=Image.new('RGBA',(W,H),PINK+(255,));lg=Image.open(D+'/logo_deep.png').crop((120,80,2280,1040)).resize((1260,560),Image.LANCZOS);im.alpha_composite(lg,((W-1260)//2,34));d=ImageDraw.Draw(im);f=ImageFont.truetype(F+'NotoSansSC-Regular.otf',74)
text(d,700,300,'MANICURE',f,16,DEEP+(255,));text(d,700,430,'PEDICURE · UÑAS',f,16,DEEP+(255,));text(d,W-700,300,'E 149TH ST',f,16,DEEP+(255,));text(d,W-700,430,'BRONX, NY',f,16,DEEP+(255,))
x=np.asarray(im.convert('RGB')).astype(float)/255;v=np.linspace(0,1,H)[:,None]
fade=.16*cloud(W,H,700,3)+.10*(1-v);x=x*(1-fade[...,None])+np.array([.97,.86,.86])*fade[...,None]
seam=np.zeros((H,W));seam[:,W//3-2:W//3+2]=seam[:,2*W//3-2:2*W//3+2]=1
run=np.repeat(cloud(W,8,9,4)[3:4],H,0);run=np.clip((run-.66)/.2,0,1)*np.clip((v-.35)/.65,0,1)**1.6
dirt=np.clip(.75*np.clip((v-.80)/.20,0,1)**1.5*(.5+cloud(W,H,60,4))+.32*run+.35*seam,0,.85);x=x*(1-dirt[...,None])+np.array([.17,.13,.10])*dirt[...,None]
Image.fromarray((x*255).clip(0,255).astype('uint8')).save(D+'/shop_sign.jpg',quality=93)
tube=.62+.38*np.exp(-((np.linspace(0,1,H)[:,None]-.27)/.13)**2)+.38*np.exp(-((np.linspace(0,1,H)[:,None]-.73)/.13)**2);xs=np.linspace(0,1,W)[None];tube=tube*(1-.45*np.exp(-((xs-.86)/.05)**2))*(1-.25*(np.abs(xs-.5)>.485))
Image.fromarray((tube/tube.max()*255).astype('uint8')).resize((1024,160)).save(D+'/shop_sign_tubes.png')
