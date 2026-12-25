import numpy as np
from PIL import Image
from scipy import ndimage as ni
D='/tmp/claude-0/s/922453322876/scratchpad/dl/acg/';R=np.random.default_rng(34)
im=lambda p:np.asarray(Image.open(D+p).convert('L')).astype(np.float32)/255
FP=im('Fingerprints006/Fingerprints006_2K-JPG_Opacity.jpg');DU=im('SurfaceImperfections013/SurfaceImperfections013_2K-JPG_Opacity.jpg');SC=im('Scratches003/Scratches003_2K-JPG_Opacity.jpg');LE=im('Leather037/Leather037_2K-JPG_Displacement.jpg')
save=lambda a,p,q=93:Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save('tex/'+p,quality=q,subsampling=0)
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
def fbm(h,w,s,o=5,sx=1.):
    a=np.zeros((h,w),np.float32);k=1
    for i in range(o):
        q=max(1,s/2**i);n=R.standard_normal((int(h/q)+4,int(w/(q*sx))+4)).astype(np.float32);z=ni.zoom(n,(q,q*sx),order=3)[:h,:w] if q>1 else R.standard_normal((h,w))
        a+=k*z[:h,:w];k*=.55
    return a/a.std()

W,H=4096,1024;P=W/248.;X,Y=np.meshgrid((np.arange(W)+.5)/P-124,31-(np.arange(H)+.5)/P)
gr=np.zeros((H,W),np.float32);BLK={'a':(543,292,85,60,38),'b':(112,783,92,62,-28),'c':(783,600,66,82,0),'d':(790,810,70,70,0),'e':(397,427,120,90,0)}
def stamp(k,x,y,rot,s,g,smear=0):
    cx,cy,rx,ry,_=BLK[k];r=128;pad=np.pad(FP,r);c=pad[cy:cy+2*r,cx:cx+2*r].copy();yy,xx=np.mgrid[-r:r,-r:r];q=np.hypot(xx,yy)/max(rx,ry);c*=1-ss(.85,1.15,q);c=c/np.percentile(c[c>.02],97)
    z=P*20/170*s;c=ni.rotate(ni.zoom(c,z,order=3),rot,reshape=False,order=1)
    if smear:c=.35*c+.9*ni.uniform_filter1d(c,int(smear*P),axis=0,mode='constant',origin=-int(smear*P*.45))
    c=np.clip(c,0,1.2)*g;h,w=c.shape;x0=int((x+124)*P-w/2);y0=int((31-y)*P-h/2);a0,b0=max(0,-y0),max(0,-x0);a1,b1=min(h,H-y0),min(w,W-x0)
    if a1>a0 and b1>b0:t=gr[y0+a0:y0+a1,x0+b0:x0+b1];np.maximum(t,c[a0:a1,b0:b1],out=t)

for a in [('b',-101,-11,20,1.0,.9),('a',-89,-17,-35,1.05,.75),('d',-110,6,10,.95,.5),('c',-77,-20,5,1.,.6),('e',-60,-16,-10,1.1,.55),
          ('a',103,-15,60,1.0,.8),('c',109,2,-20,1.05,.55),('b',88,-19,-60,1.0,.65),('d',24,-22,15,1.,.55),('e',44,-22,170,1.,.40),('c',-22,-26,30,.95,.35),('a',58,23,10,.95,.30)]:stamp(*a)
stamp('b',72,-8,35,1.05,.5,smear=9);stamp('c',-46,12,0,1.0,.28,smear=14)

def arc(cx,cy,r0,r1,a0,a1,seed):
    r=np.hypot(X-cx,Y-cy);t=np.degrees(np.arctan2(Y-cy,X-cx));g=np.random.default_rng(seed);n=4000;l=ni.gaussian_filter1d(g.standard_normal(n),2.2);l/=l.std();l2=ni.gaussian_filter1d(g.standard_normal(n),26);l2/=l2.std()
    u=(r-r0)/(r1-r0);w=np.interp(u,np.linspace(0,1,n),np.clip(.22*l+.6*l2-.15,0,2));e=ss(0,.05,u)*(1-ss(.94,1,u))
    edge=np.exp(-((u-.985)/.006)**2)*.5+np.exp(-((u-.015)/.008)**2)*.45
    ta=t+1.2*np.interp(u,np.linspace(0,1,n),l2);v=ss(a0,a0+16,ta+4*np.sin(r*.35+seed))*(1-ss(a1-24,a1,ta+5*np.sin(r*.23)));return (w*e+edge)*v, e*v
a1,m1=arc(38,-118,92,137,58,126,5);a2,m2=arc(-30,-150,126,172,66,118,9);n1=fbm(H,W,700,4);st=(a1*.8+a2*.6)*(.55+.45*ss(-1,1,n1))
wiped=np.clip(m1+.8*m2,0,1)

for i in range(46):
    x,y=R.uniform(-120,120),R.uniform(-29,29);r=R.uniform(.5,1.9)*(1.6 if R.random()<.12 else 1);q=np.hypot((X-x),(Y-y)*R.uniform(.85,1.1));k=1+.08*np.sin(3*np.arctan2(Y-y,X-x)+x);q/=r*k;st=np.maximum(st,(np.exp(-((q-1)/.12)**2)*.75+.10*(q<1))*R.uniform(.35,1)*(1-.75*wiped))

film=ss(-.2,1.8,fbm(H,W,520,5,1.6))*.16;gr=np.maximum(gr*(1-.65*m1),film*(1-.5*wiped))

d=np.zeros((H,W),np.float32);n=9000;xi=R.integers(0,W,n);yi=R.integers(0,H,n);d[yi,xi]=R.uniform(.3,1,n)**2;d=ni.gaussian_filter(d,.75)*4.2
big=np.zeros((H,W),np.float32);n=420;big[R.integers(0,H,n),R.integers(0,W,n)]=R.uniform(.4,1,n);d=np.maximum(d,ni.gaussian_filter(big,1.7)*13)
li=np.concatenate([DU[300:1324],],0);li=np.concatenate([li,li[::-1,::-1]],1);d=np.maximum(d,ss(.22,.8,li)*.55)
edge=np.minimum(117.5-abs(X),25.3-abs(Y));ed=np.exp(-np.maximum(edge,0)/1.7)*(.5+.5*ss(-1,1,fbm(H,W,120,5)))+.35*np.exp(-np.maximum(Y+25,0)/6.)*ss(-.5,1.5,fbm(H,W,160,5))
du=np.clip(d*(1-.7*wiped)*(.6+.4*ss(-1,1,n1))+ed*.75+.06*ss(-1,2,fbm(H,W,300,6)),0,1)
A=np.stack([gr,du,np.clip(st,0,1)],-1);save(A,'full.jpg');S=np.concatenate([A[:,:2048],A[:,2048:]],0);save(S,'mirror_dirt.jpg',90)

h,w=512,2048;x,y=np.meshgrid(np.linspace(-124,124,w),np.linspace(31,-31,h));rc=19
dx=np.maximum(abs(x)-(119.6-rc),0);dy=np.maximum(abs(y)-(27.3-rc),0);e=np.where((dx>0)&(dy>0),rc-np.hypot(dx,dy),np.minimum(119.6-abs(x),27.3-abs(y)));f=fbm(h,w,70,6);cor=np.exp(-(np.hypot(abs(x)-113,abs(y)-23)/17)**2)
t=1.0+1.0*np.clip(f,-1,3)*.8+5.5*cor*ss(-.9,1.6,fbm(h,w,110,5))*np.where(x<0,1.,.6)*np.where(y<0,1.,.45);b=1-ss(t*.55,t*1.25+.4,e)
sp=np.zeros((h,w));
for i in range(70):
    a=R.uniform(0,2*np.pi);xx=np.sign(np.cos(a))*R.uniform(60,118);yy=np.sign(np.sin(a))*(27-R.exponential(4));r=R.uniform(.15,.7);sp=np.maximum(sp,(1-ss(.6,1.2,np.hypot(x-xx,y-yy)/r))*.8)
save(np.maximum(b,sp),'mirror_silver.jpg',92)

h,w=512,2048;u=np.linspace(0,1,w,endpoint=False)[None].repeat(h,0);v=np.linspace(0,1,h)[:,None].repeat(w,1);tile=lambda a:a*(1-ss(.9,1,u))+np.roll(a,w//2,1)*0+a[:,::-1]*ss(.9,1,u)
n=tile(fbm(h,w,90,5));n2=tile(fbm(h,w,34,5));low=ss(.32,.12,np.minimum(u,1-u))
pol=np.exp(-((v-.062)/.030)**2)*(.35+.65*ss(-1.2,.9,n))+.55*low*ss(.55,.2,v)*ss(-.6,1.4,n)
grs=np.clip(ss(.2,1.8,n2)*.5*low+ss(.6,2,n)*.25,0,1)
sc=np.concatenate([SC[:h],SC[h:2*h][:, ::-1]],1)[:, ::2][:h,:w];nick=np.zeros((h,w));
for i in range(34):
    a,b,r=R.integers(0,w),R.normal(.06,.025)*h,R.uniform(1.2,4);yy,xx=np.mgrid[0:h,0:w];nick=np.maximum(nick,np.exp(-(((xx-a)/r/R.uniform(1,2.5))**2+((yy-b)/r)**2)))
save(np.stack([pol,grs,np.maximum(sc*1.3*ss(-.8,1,n),nick)],-1),'mirror_shell.jpg',92)
save(np.asarray(Image.fromarray((LE*255).astype(np.uint8)).resize((1024,1024),Image.LANCZOS))/255.,'mirror_grain.jpg',90)
