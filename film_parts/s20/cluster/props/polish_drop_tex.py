"""render script"""
import numpy as np,sys,os
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as gf
D=sys.argv[1]; R=np.random.default_rng(1315)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def fb(shape,sig,oct=4):
    o=np.zeros(shape); sig=np.array(sig,float)
    for k in range(oct):
        n=gf(R.standard_normal(shape),sig/2**k,mode='wrap'); o+=n/n.std()/1.8**k
    return o/o.std()
def save(a,n,q=93): Image.fromarray((np.clip(a,0,1)*255).astype('u1')).save(f'{D}/{n}',quality=q)

W,H=4096,2048; z=np.linspace(51,6,H)[:,None]; ph=np.linspace(0,2*np.pi,W,endpoint=False)[None]
def n1d(s): n=gf(R.standard_normal(W),s,mode='wrap'); return n/n.std()
n1,n2,n3=n1d(70),n1d(18),n1d(260); wob=fb((H,W),(26,12),3)
edge=26.4+1.3*n3+.75*n1+.35*n2+6.5*np.exp(-((ph-1.9)/.55)**2)+5*np.exp(-((ph-4.05)/.33)**2)
thick=ss(-.35,.5,edge-z+.16*wob)
veil_top=edge+4.2+1.2*n1; st=gf(R.standard_normal((H,W)),(190,5),mode='wrap'); st/=st.std(); st2=gf(R.standard_normal((H,W)),(260,17),mode='wrap'); st2/=st2.std()
veil=ss(0,5.5,veil_top-z+.5*wob)*np.clip(.34+.16*st+.13*st2+.04*wob,0,.9)
im=Image.new('L',(W,H),0); g=ImageDraw.Draw(im); Y=lambda q:(51-q)/45*H
for k in range(15):
    x=R.uniform(0,W); w=R.uniform(6,20); z0=R.uniform(36,44); z1=R.uniform(28,z0-2)
    p=[(x+18*np.sin(t*2.3+k)*t,Y(z0+(z1-z0)*t)) for t in np.linspace(0,1,30)]
    for i,(a,b) in enumerate(p): r=w*(.35+.65*(i/29)**2); g.ellipse((a-r,b-r*1.5,a+r,b+r*1.5),fill=int(150+80*i/29))
drip=gf(np.asarray(im)/255.,2.2)
nk=ss(39.5,42,z)*np.clip(.62+.30*fb((H,W),(60,30),4),0,1)
a=np.maximum.reduce([thick,veil,drip*.95,nk])
im=Image.new('L',(W,H),0); g=ImageDraw.Draw(im)
for k in range(420):
    x=R.uniform(0,W); q=R.uniform(27,41); r=R.exponential(3.2)+1.; g.ellipse((x-r,Y(q)-r,x+r,Y(q)+r*1.1),fill=int(R.uniform(90,250)))
a=np.maximum(a,gf(np.asarray(im)/255.,1.)); save(a[::2,::2],'film.jpg')

W,H=2048,1216; y,x=np.mgrid[:H,:W]; mm=W/27.
c=np.ones((H,W,3))*np.array([.80,.785,.74]); f=fb((H,W),(2,2),2); big=fb((H,W),(120,120),5); c*=(1+.012*f+.035*big)[...,None]
sc=Image.new('L',(W,H),0); g=ImageDraw.Draw(sc)
for k in range(300):
    x0,y0=R.uniform(0,W),R.uniform(0,H); a0=R.normal(.15,.5); l=R.exponential(120)+15; g.line((x0,y0,x0+l*np.cos(a0),y0+l*np.sin(a0)),fill=int(R.uniform(40,200)),width=int(R.choice([1,1,2])))
sc=gf(np.asarray(sc)/255.,.7); c*=(1-.16*sc)[...,None]
d=np.minimum.reduce([x,W-1-x,y,H-1-y])/mm; ew=d+.22*fb((H,W),(16,16),5)
m=lambda k,c2: c*(1-k[...,None])+k[...,None]*np.array(c2)*(1+.05*f[...,None])
c=m(ss(.75,.1,ew),(.66,.63,.57)); c*=(1-.35*ss(.30,.0,d)*ss(-.5,1,big))[...,None]
c=m(.55*ss(.75,1.35,fb((H,W),(26,95),5)),(.70,.68,.63)); al=ss(.0,.05,ew+.03)
r=np.hypot((x-W*.985)/mm,(y-H*.02)/mm*1.25)+.45*fb((H,W),(24,24),5); al*=ss(4.6,4.66,r); c=m(ss(5.5,4.7,r),(.86,.85,.82))
r=np.hypot((x-W*.02)/mm,(y-H*.97)/mm)+.3*fb((H,W),(18,18),5); al*=ss(1.7,1.74,r)
u=(x-W*.70)/mm; v=(y-H*.62)/mm; q=np.hypot(u/3.4,v/2.4+.15*u/3.4); rid=.5+.5*np.sin(2*np.pi*(np.hypot(u+1,v*1.25+5)+.10*fb((H,W),(40,40),3))/.42)
sm=ss(1.05,.6,q+.10*fb((H,W),(12,30),4))*np.clip(rid*.8+.12*f+.12,0,1)*.62; sm=np.maximum(sm,ss(.42,.40,np.hypot((x-W*.42)/mm,(y-H*.28)/mm)+.03*f)); c=m(sm,(.33,.67,.90))
Image.fromarray((np.dstack([np.clip(c,0,1),al])*255).astype('u1'),'RGBA').resize((1536,912),3).save(f'{D}/label.png')

N=2048; mm=N/24.
cr=gf(R.standard_normal((N,N)),(40,4.2),mode='wrap'); cr/=cr.std(); cr2=gf(R.standard_normal((N,N)),(14,2),mode='wrap'); cr2/=cr2.std()
fi=np.zeros((N,N),'f4')
for lay in range(3):
    im=Image.new('L',(N,N),0); g=ImageDraw.Draw(im)
    for k in range(5200):
        x0,y0=R.uniform(0,N,2); a0=R.uniform(0,np.pi); l=R.uniform(60,190); b=R.normal(0,.9); P=[]
        for t in np.linspace(0,1,9): P.append((x0,y0)); x0+=l/9*np.cos(a0+b*t); y0+=l/9*np.sin(a0+b*t)
        g.line(P,fill=int(R.uniform(60,190)),width=int(R.choice([1,2,2])))
    fi+=np.asarray(im)/255.
fi=gf(fi,.8,mode='wrap'); fi=(fi-fi.mean())/fi.std()
yy,xx=np.mgrid[:N,:N]/mm; p=1.5; e=0
for ox,oy in((0,0),(p/2,p/2)): e=np.maximum(e,ss(.36,.20,np.hypot((xx-ox+p/2)%p-p/2,(yy-oy+p/2)%p-p/2)))
save(.5+.075*cr+.03*cr2+.052*fi-.10*e+.02*fb((N,N),(60,60),3),'tissue_h.jpg',92); save(np.clip(.93+.012*fi+.012*cr-.02*e,0,1)[::2,::2],'tissue_c.jpg',90)

N=1536; mm=N/72.; yy,xx=np.mgrid[:N,:N]; X=xx/mm; Yq=(N-1-yy)/mm; s=np.zeros((N,N)); n=fb((N,N),(5,5),4); n6=fb((N,N),(1.5,16),4)
def wipe(cx,cy,L,w,a,k):
    u=(X-cx)*np.cos(a)+(Yq-cy)*np.sin(a); v=-(X-cx)*np.sin(a)+(Yq-cy)*np.cos(a); t=u/L; v=v-1.1*np.sin(2.2*t)
    e=ss(0,.05,t+.01*n)*ss(1.02,.35,t)*ss(1.,.72,abs(v)/w/np.maximum(1-.25*t,.3)+.10*n); b=.5+.5*np.sin(v*9+1.3*np.sin(v*4+k)); return np.clip(e*(.98-.87*np.clip(t,0,1)*b-.15*np.clip(t,0,1)*n6),0,1)
sm0=np.asarray(Image.open(f'{D}/ac/Smear005_2K-JPG_Opacity.jpg').convert('L'))/255.
from scipy.ndimage import map_coordinates
def real(y0,y1,cx,cy,L,a):
    c=sm0[y0:y1,60:1560]; k=1500/L; u=(X-cx)*np.cos(a)+(Yq-cy)*np.sin(a); v=-(X-cx)*np.sin(a)+(Yq-cy)*np.cos(a); return map_coordinates(c,[(y1-y0)/2-v*k,u*k],order=1,cval=0)
s=np.maximum(s,real(1380,1500,38.5,7.6,23,.36)); s=np.maximum(s,real(1270,1350,49,4.6,17,.13))
for cx,cy,r in((14,9,1.25),(15.9,11.6,.45),(12.2,6.2,.28),(60,28,.6),(33.3,5,.22),(20,14.2,.2)): s=np.maximum(s,ss(1.08,.92,np.hypot(X-cx,Yq-cy)/r+.07*n))
save(s,'tissue_stain.jpg',92)

N=2048
def finger(n=420,per=9.,seed=0):
    """render script"""
    q=np.random.default_rng(seed); y,x=np.mgrid[:n,:n]/n*2-1; h=q.uniform(.5,.9); k=q.uniform(-.35,.35)
    ph=y-h*np.exp(-((x-k)/.42)**2)*np.exp(-((y-.05)/.75)**2)+.10*x*y; gy,gx=np.gradient(gf(ph,6)); an=np.arctan2(gy,gx)%np.pi
    f=q.standard_normal((n,n)); m=32; r=np.arange(-m,m+1); ry,rx=np.meshgrid(r,r,indexing='ij'); K=24; idx=np.round(an/np.pi*K).astype(int)%K; ker=[]
    for i in range(K):
        a=i*np.pi/K; u=rx*np.cos(a)+ry*np.sin(a); g=np.exp(-(rx**2+ry**2)/2/7.5**2)*np.cos(2*np.pi*u/per); g-=g.mean(); z=np.zeros((n,n)); z[:2*m+1,:2*m+1]=g; ker.append(np.fft.rfft2(np.roll(z,(-m,-m),(0,1))))
    for _ in range(7):
        F=np.fft.rfft2(f); o=np.zeros((n,n))
        for i in range(K): s_=idx==i; o[s_]=np.fft.irfft2(F*ker[i],(n,n))[s_]
        f=np.tanh(o/o.std()*1.6)
    r=np.hypot(x/.62,y/.86)+.10*gf(q.standard_normal((n,n)),14)/.02*.8*.5; press=np.clip(.60+.45*gf(q.standard_normal((n,n)),30)*106*.5,0,1); pores=gf((q.random((n,n))<.004)*1.,1.2)*9
    return ss(1.,.72,r)*np.clip((.5+.5*f)*press-.5*pores,0,1)
fp=np.zeros((N,N))
for k in range(7):
    from scipy.ndimage import zoom,rotate
    g_=rotate(np.clip(zoom(finger(seed=40+k),2.9,order=1),0,1),R.uniform(-60,60),reshape=False,order=1)*R.uniform(.45,1); n=len(g_); cx,cy=R.integers(0,N,2); iy=(np.arange(n)+cy)%N; ix=(np.arange(n)+cx)%N; fp[np.ix_(iy,ix)]=np.maximum(fp[np.ix_(iy,ix)],g_)
sm=np.clip(.22+.16*fb((N,N),(90,30),5),0,1); save(gf(np.maximum(fp,sm*.55),1),'grease.jpg',90)
im=Image.new('L',(N,N),0); g=ImageDraw.Draw(im)
for k in range(700):
    x0,y0=R.uniform(0,N,2); a=R.normal(0,.5)+(np.pi/2 if R.random()<.25 else 0); l=R.exponential(170)+20; b=R.normal(0,.15); x1,y1=x0+l/2*np.cos(a),y0+l/2*np.sin(a)
    g.line([(x0,y0),(x1,y1),(x1+l/2*np.cos(a+b),y1+l/2*np.sin(a+b))],fill=int(R.uniform(40,255)),width=int(R.choice([1,1,1,2])))
save(gf(np.asarray(im)/255.,.6),'scratch.jpg',88)
