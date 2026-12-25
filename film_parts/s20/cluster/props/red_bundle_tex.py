"""render script"""
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, map_coordinates
O=sys.argv[1]; R=np.random.default_rng(11)
def noise(n,s,seed):
    a=np.random.default_rng(seed).normal(size=(n,n)); a=gf(a,s,mode='wrap'); return (a-a.mean())/a.std()
def save(a,name,q=90): Image.fromarray(np.clip(a*255+.5,0,255).astype('u1')).save(f'{O}/{name}',quality=q,subsampling=0)
def nrm(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*k; dy=(np.roll(h,1,0)-np.roll(h,-1,0))*.5*k
    n=np.dstack([-dx,-dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return n*.5+.5

n=2048; T=96; yy,xx=np.mgrid[0:n,0:n].astype('f4'); wob=1.6
u=(xx+wob*noise(n,40,1)+.6*noise(n,9,2))/n*T; v=(yy+wob*noise(n,40,3)+.6*noise(n,9,4))/n*T
def threads(a,b,seed):
    r=np.random.default_rng(seed); i=np.floor(a).astype(int)%T; f=a-np.floor(a)-.5
    wd=r.normal(1,.09,T); wd[r.integers(0,T,5)]*=1.22
    sl=gf(r.normal(size=(T,T*4)),(0,9),mode='wrap'); sl/=sl.std(); w=(wd[i]+.07*sl[i,(b*4).astype(int)%(T*4)])*.5
    prof=np.sqrt(np.clip(1-(f/w)**2,0,1)); tone=r.normal(0,1,T)[i]+.7*sl[i,(b*4).astype(int)%(T*4)]
    ph=r.uniform(0,6.28,T)[i]; tw=np.sin((b*2.6+f*2.4)*6.283+ph+1.3*noise(n,5,seed+50))
    return i,f,prof,tone,tw
iu,fu,pu,tu,wu=threads(u,v,5); iv,fv,pv,tv,wv=threads(v,u,6)
cu=np.cos(np.pi*(v-.5))*np.where(iu%2,1,-1); cv=np.cos(np.pi*(u-.5))*np.where(iv%2,-1,1)
cu=np.cos(np.pi*(np.floor(v)+0*v))*0+np.where((iu+np.floor(v).astype(int))%2==0,1,-1)*np.cos(np.pi*(v-np.floor(v)-.5))**.6
cv=np.where((np.floor(u).astype(int)+iv)%2==0,-1,1)*np.cos(np.pi*(u-np.floor(u)-.5))**.6
hu=pu*.62+cu*.42+.045*wu*pu; hv=pv*.62+cv*.42+.045*wv*pv
hu[pu<=0]=-1; hv[pv<=0]=-1
h=np.maximum(np.maximum(hu,hv),-.35); top=hu>hv
fib=noise(n,1.1,20); hh=gf(h,1.0,mode='wrap')+.035*fib
save(nrm(hh*n/T*.40,1.0),'rb_weave_nor.jpg',88)
ao=np.clip((gf(h,2,mode='wrap')+.35)/1.35,0,1); tone=np.where(top,tu,tv); fibre=.5+.16*fib+.10*np.where(top,wu,wv)
save(np.dstack([ao,.5+.14*tone,np.clip(fibre,0,1)]),'rb_weave_mask.jpg',86)
print('weave ok')

n=2048; yy,xx=np.mgrid[0:n,0:n]/n
dye=.45*noise(n,170,30)+.35*noise(n,60,31)+.22*noise(n,14,32); dye+=.30*gf(R.normal(size=(1,n)),(0,3),mode='wrap')/.16*.35
cr=np.zeros((n,n)); edge=np.zeros((n,n)); w1=noise(n,30,33)*.0009
for k,sg in ((1,1),(2,-1),(3,1)):
    for ax,o in ((xx,yy),(yy,xx)):
        c=k/4+(.0025 if k!=2 else -.001)*np.sin(o*9+k)*.4+w1; d=(ax-c)*1.10*1000
        s=sg*np.where((o*4).astype(int)%2,1,-1); cr+=s*np.exp(-np.abs(d)/1.6)*(.8+.25*noise(n,50,40+k)); edge+=np.exp(-(d/.9)**2)

wr=np.zeros((n,n))
for i in range(130):
    p=R.uniform(0,1,2); a=R.uniform(0,6.28); L=R.uniform(.02,.11); t=((xx-p[0])*np.cos(a)+(yy-p[1])*np.sin(a)); q=(-(xx-p[0])*np.sin(a)+(yy-p[1])*np.cos(a))+.12*t*t/L*R.uniform(-2,2)
    m=(np.abs(t)<L*2)&(np.abs(q)<.02); wr[m]+=(np.exp(-(t/L)**4-np.abs(q)*1100/R.uniform(.7,1.6))*R.uniform(.15,.5)*R.choice([-1,1]))[m]
hand=np.clip(.35+.25*noise(n,90,60)+.12*noise(n,8,61),0,1)
save(np.dstack([np.clip(.5+.17*dye-.10*np.clip(edge,0,1)*0,0,1),np.clip(.5+.30*cr+.22*wr,0,1),np.clip(hand*.6+.4*np.clip(edge,0,1),0,1)]),'rb_cloth.jpg',90)
print('cloth ok')

n=1024; H=2048; yy,xx=np.mgrid[0:H,0:n]; W=44; a=xx/n*W; i=np.floor(a).astype(int); f=a-i-.5; P=128
b=yy/H*P; d=np.where((i//11)%2,1,-1); ph=(b+d*i*1.0)%4; ov=np.clip(np.sin(ph/4*6.283)*1.6+.35,-.6,1)
r=np.random.default_rng(3); t=r.normal(0,1,W)[i]; fl=np.sin((f*7+b*.9)*6.283); pr=np.sqrt(np.clip(1-(f/.52)**2,0,1))
nz=gf(r.normal(size=(H,n)),(3,.7),mode='wrap');nz/=nz.std()
h=pr*.55*(.55+.45*ov)+.03*fl+.03*nz; h=gf(h,1.0,mode='wrap'); sel=np.minimum(xx,n-1-xx)/n*48;
save(nrm(h*n/W*.55,1),'rb_belt_nor.jpg',90); save(np.dstack([np.clip((gf(h,2)+.05)/.6,0,1),np.clip(.5+.10*t+.06*nz,0,1),np.clip(gf(r.normal(size=(H,n)),60,mode='wrap')*60*.35+.5,0,1)]),'rb_belt_mask.jpg',88)

n=1024; br=gf(r.normal(size=(n,n)),(.6,28),mode='wrap');br/=br.std(); sc=np.zeros((n,n))
from PIL import ImageDraw
im=Image.new('L',(n,n));dr=ImageDraw.Draw(im)
for _ in range(420):
    x,y=r.uniform(0,n,2);g=r.normal(0,.6) if r.random()<.6 else r.uniform(0,3.14);L=r.exponential(60);dr.line([x,y,x+L*np.cos(g),y+L*np.sin(g)],fill=int(r.uniform(50,255)),width=1)
sc=gf(np.array(im)/255.,.5); save(np.dstack([np.clip(.45+.10*noise(n,40,70)+.07*br+.08*noise(n,12,71),0,1),sc,np.clip(.4+.2*noise(n,70,72),0,1)]),'rb_metal.jpg',90)
print('done')
