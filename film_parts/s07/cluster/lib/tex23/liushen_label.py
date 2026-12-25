"""render script"""
import numpy as np,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));F=H+'/../../fonts/';N=2720;P=40
R=np.random.default_rng(195)
def noise(sx,sy=None,n=N,seed=0,octv=1,g=.5):
    """render script"""
    sy=sy or sx;r=np.random.default_rng(seed);m=n//2;q=n/68;out=0
    fx=np.fft.rfftfreq(m)[None];fy=np.fft.fftfreq(m)[:,None];w=np.fft.rfft2(r.standard_normal((m,m)))
    for o in range(octv):a=sx*q/2/2**o;b=sy*q/2/2**o;z=np.fft.irfft2(w*np.exp(-2*np.pi**2*((fx*a)**2+(fy*b)**2)*.18),s=(m,m));out=out+z/z.std()*g**o
    out=out/out.std();return np.asarray(Image.fromarray(out.astype(np.float32)).resize((n,n),Image.BICUBIC))
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
Y,X=np.mgrid[0:N,0:N]/P
edge=np.minimum.reduce([X,Y,68-X,68-Y])

a=noise(9,26,seed=1);b=noise(4,11,seed=2);c=noise(14,5,seed=3);ridge=lambda z,w:np.exp(-(z/w)**2)
loose=sm(noise(17,seed=4)+1.1*sm(edge,16,2)-.25,0,1.2)
h=loose*(.30*ridge(a,.30)*sm(noise(12,seed=5),-.5,.8)+.13*ridge(b,.30)*sm(noise(8,seed=6),0,1)+.10*ridge(c,.22)*sm(noise(9,seed=7),.3,1.2))+.018*noise(2.2,seed=8)*(.3+loose)+.012
for bx,by,br,bh in((6,7,3.4,.62),(11.5,4.2,2.0,.36),(4,13.5,1.7,.30),(61,6.5,3.0,.55),(64,13,2.1,.40),(56,3.6,1.6,.28),(6.5,61,3.2,.58),(12.5,64,2.1,.38),(3.8,54.5,1.6,.28),(54,62.5,2.6,.42),(63,53,2.0,.34)):
    q_=np.hypot((X-bx)*(1+.12*np.sin(by)),Y-by)/br+.10*noise(3,seed=9);h=np.maximum(h,bh*np.clip(1-q_**2,0,1)**.75)
np.save(H+'/liushen_h.npy',np.asarray(Image.fromarray(h.astype(np.float32)).filter(ImageFilter.GaussianBlur(5) if 0 else ImageFilter.BoxBlur(0)).resize((340,340),Image.BOX)).astype(np.float16))

SS=1
def font(n,mm):return ImageFont.truetype(F+n,int(mm*P))
def plate():im=Image.new('L',(N,N),0);return im,ImageDraw.Draw(im)
def text(d,t,x,y,mm,f,tr=0,fill=255):
    ft=font(f,mm);ws=[d.textlength(ch,font=ft) for ch in t];W=sum(ws)+tr*P*(len(t)-1);x=x*P-W/2
    for ch,w in zip(t,ws):d.text((x,y*P),ch,font=ft,fill=fill,anchor='lm');x+=w+tr*P
SB,HB,HR='NotoSerifSC-Bold.otf','NotoSansSC-Bold.otf','NotoSansSC-Regular.otf'
g,d=plate();q=lambda *v:[k*P for k in v]
d.rounded_rectangle(q(2.6,2.6,65.4,65.4),radius=3*P,outline=255,width=int(.75*P));d.rounded_rectangle(q(3.9,3.9,64.1,64.1),radius=2*P,outline=255,width=int(.22*P))
d.rectangle(q(5.0,5.0,63.0,30.5),fill=255);text(d,'六神',34,17.6,21.5,SB,2.2,fill=0)
for y,w in((32.0,.5),(32.9,.18),(57.6,.18)):d.rectangle(q(5,y,63,y+w),fill=255)
text(d,'驱蚊　止痒　祛痱　提神',34,53.6,3.5,HR,.25)
text(d,'净含量',15.5,60.6,2.7,HR,.2)
for s in(-1,1):
    for k,(an,l) in enumerate(((25,6.2),(62,5.2),(-14,4.6))):
        t=np.linspace(0,1,40);an_=np.radians(an);w=.9*np.sin(np.pi*t**.8);x=np.r_[t*l,(t*l)[::-1]];y=np.r_[w,-w[::-1]];x0,y0=34+s*23.2,47.5
        d.polygon([((x0+s*(u*np.cos(an_)-v*np.sin(an_)))*P,(y0-(u*np.sin(an_)+v*np.cos(an_)))*P) for u,v in zip(x-1.5,y)],fill=255)
        d.line([((x0+s*(u*np.cos(an_)))*P,(y0-u*np.sin(an_))*P) for u in(-1.2,l*.75-1.5)],fill=0,width=int(.14*P))
r_,d=plate();text(d,'花露水',34,42.6,12.6,SB,1.6);text(d,'195ml',34,60.6,4.6,HB,.12);text(d,'合格品',52.5,60.6,2.7,HR,.2)
def ink(im,dx,dy,seed):
    v=np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)),np.float32)/255;v=np.roll(v,(dy,dx),(0,1));e=sm(v+.16*noise(.16,seed=seed),.38,.62)
    return e*(.90+.05*noise(5,seed=seed+1)+.05*noise(.12,seed=seed+2)).clip(0,1)*(1-.75*sm(noise(.35,seed=seed+3)+.35*noise(9,seed=seed+4),2.3,2.7))
G,Rd=ink(g,0,0,20),ink(r_,6,-4,30)

edgeN=edge+.55*noise(2.6,seed=40,octv=3)+.25*noise(.5,seed=41)
rub=sm(ridge(a,.16)*sm(noise(12,seed=5),0,1)*loose+.35*noise(.7,.9,seed=42)*sm(noise(12,seed=5),0,1),.62,1.0)
im=Image.open(H+'/scuffs_2k.jpg').convert('L').resize((N,N));scf=sm(np.asarray(im,np.float32)/255+.05*noise(7,seed=43),.42,.62)
bare=np.clip(np.maximum.reduce([sm(-edgeN,-1.0,-.25),rub*.9,scf*.8,sm(noise(3.2,seed=44,octv=4)+.9*sm(np.hypot(X-68,Y-68),24,4)+.5*sm(np.hypot(X,Y),14,2),2.35,2.6)]),0,1)
fade=sm(X+7*noise(16,seed=45),30,66)
def tide(cx,cy,rad,s):
    d_=np.hypot((X-cx)*1.0,(Y-cy)*1.25)-rad+2.1*noise(9,seed=s,octv=3);return sm(-d_,-.2,.6),np.exp(-(d_/.42)**2)+.45*np.exp(-np.clip(-d_,0,99)/2.2)*(d_<0)
ins,ring=0,0
for t in((60,66,24,50),(8,60,13,51),(20,2,10,52),(47,70,13,53)):
    i,e=tide(*t);ins=np.maximum(ins,i);ring=np.maximum(ring,e*(1 if t[2]>12 else .6))
def mix(a,b,t):return a+(b-a)*t[...,None]
C=lambda *v:np.array(v,np.float32)
fib=noise(.12,.5,seed=60)*.5+noise(.5,.12,seed=61)*.5
col=np.ones((N,N,3),np.float32)*C(.83,.775,.60);col*=(1+.030*noise(11,seed=62)+.012*fib)[...,None]
col=mix(col,C(.89,.845,.71),ins*.35);col=mix(col,C(.50,.34,.15),ring*.50);col=mix(col,C(.58,.45,.26),sm(edge,5,0)*.35*(.6+.4*sm(noise(5,seed=63),-1,1)))
g_=mix(np.ones_like(col)*C(.095,.300,.185),C(.290,.470,.330),fade*.75);g_=mix(g_,C(.30,.44,.30),ins*.38);g_=mix(g_,C(.10,.17,.08),ring*.4)
rr=mix(np.ones_like(col)*C(.665,.190,.145),C(.780,.445,.350),fade*.8);rr=mix(rr,C(.74,.40,.31),ins*.35)
bleed=np.asarray(Image.fromarray((Rd*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)),np.float32)/255
col=mix(col,C(.80,.50,.40),np.clip(bleed-Rd,0,1)*ins*.42)
col=mix(col,g_,G*.96);col=mix(col,rr,Rd*.96)
bcol=np.ones_like(col)*C(.80,.76,.66)*(1+.05*fib+.05*noise(1.2,seed=64))[...,None];bcol=mix(bcol,C(.55,.45,.30),ring*.4+.25*sm(noise(2,seed=65),0,1.5));col=mix(col,bcol,bare*.93)
fox=sm(noise(1.1,seed=66)+.4*noise(12,seed=67),2.9,3.5);col=mix(col,C(.42,.25,.11),fox*.35)
Image.fromarray((col.clip(0,1)*255).astype(np.uint8)).save(H+'/liushen_label.jpg',quality=91,subsampling=0)
Image.fromarray((np.stack([bare,np.clip(ins*.5+ring*.5,0,1),np.clip(G+Rd,0,1)*(1-bare)],-1).clip(0,1)*255).astype(np.uint8)).resize((1360,1360),Image.LANCZOS).save(H+'/liushen_mask.jpg',quality=88)
