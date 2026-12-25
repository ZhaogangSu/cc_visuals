import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
O='/home/user/vrcg/cluster/props/strip_curtain/'; rg=np.random.default_rng(1919)
def blur(a,s,wrap=True):
    h,w=a.shape; s=s if hasattr(s,'__len__') else (s,s)
    fy=np.fft.fftfreq(h)[:,None]; fx=np.fft.rfftfreq(w)[None]; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*np.pi**2*((fy*s[0])**2+(fx*s[1])**2)),a.shape)
def noise(h,w,s): a=blur(rg.standard_normal((h,w)),s); a-=a.mean(); return a/a.std()
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
N=2048

def lines(n,L,ang,curv,w,val,cl=None):
    im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im)
    for _ in range(n):
        if cl is not None and rg.random()<.75: c=cl[rg.integers(len(cl))]; x,y=c[0]+rg.normal(0,c[2]*.35),c[1]+rg.normal(0,c[2]); a0=c[3]+rg.normal(0,.10)
        else: x,y=rg.random(2)*N; a0=rg.normal(0,ang)
        l=rg.lognormal(np.log(L),.7); k=rg.normal(0,curv); m=max(3,int(l/14)); a=a0; P=[]
        for i in range(m): P.append((x,y)); x+=np.sin(a)*l/m; y+=np.cos(a)*l/m; a+=k*l/m+rg.normal(0,.012)
        v=int(255*val*rg.uniform(.25,1)); ww=int(max(1,round(rg.gamma(2,w/2))))
        for ox in(-N,0,N):
            for oy in(-N,0,N):
                Q=[(p+ox,q+oy) for p,q in P]
                if max(q[0] for q in Q)>0 and min(q[0] for q in Q)<N and max(q[1] for q in Q)>0 and min(q[1] for q in Q)<N: d.line(Q,fill=v,width=ww)
    return np.asarray(im,float)/255
cl=[(rg.random()*N,rg.random()*N,rg.uniform(60,260),rg.normal(0,.5)) for _ in range(26)]
hair=lines(5200,170,.22,.0006,1,.5,cl); mid=lines(420,260,.35,.0012,1.6,.9,cl); deep=lines(46,330,.5,.0016,3,1.)
scr=np.clip(blur(hair,.6)*.75+blur(mid,.7)*.9+blur(deep,.8)*1.1,0,1); brk=ss(-1.2,.6,noise(N,N,(7,3))); scr*=.35+.65*brk
haze=blur(hair+mid,9); haze/=haze.max(); scr=np.clip(scr+haze*.16*ss(-.5,1.5,noise(N,N,2)),0,1)
smear=.5+.18*noise(N,N,(110,80))+.11*noise(N,N,(50,30))+.05*noise(N,N,(30,6)); smear=np.clip(smear,0,1)
H=np.zeros((N,N)); occ=np.zeros((N,N),bool)
Y0,X0=np.mgrid[0:N,0:N]
for _ in range(13):
    x,y,l=rg.integers(0,N),rg.integers(0,N),int(rg.uniform(250,1100)); wv=np.cumsum(rg.normal(0,.55,l+1)); wv=blur(np.tile(wv,(1,1)),(0,9))[0]*np.minimum(1,np.arange(l,-1,-1)/40)
    for i in range(0,l,2): c=int(x+wv[i]); a=5+3*i/l; occ[(y+i)%N,np.arange(int(c-a),int(c+a)+1)%N]=True; occ[(y+i+1)%N,np.arange(int(c-a),int(c+a)+1)%N]=True
    rr=rg.uniform(9,15); R=int(rr*2.6); gy,gx=np.mgrid[-R:R+1,-R:R+1]; tail=np.where(gy<0,1/(2.2),1.); q=1-(gx/(rr*np.where(gy<0,np.clip(1+gy/(rr*2.6),.05,1),1)))**2-(gy*tail/rr)**2; ix=np.ix_((y+l+np.arange(-R,R+1))%N,(x+np.arange(-R,R+1))%N); H[ix]=np.maximum(H[ix],np.sqrt(np.clip(q,0,None))*rr/14); occ[ix]|=q>-.2
    for i in rg.integers(0,l,int(l/60)): r=rg.uniform(1.5,4); R=6; gy,gx=np.mgrid[-R:R+1,-R:R+1]; ix=np.ix_((y+i+np.arange(-R,R+1))%N,(int(x+wv[i])+np.arange(-R,R+1))%N); H[ix]=np.maximum(H[ix],np.sqrt(np.clip(1-(gx**2+(gy*.7)**2)/r**2,0,None))*r/14)
for _ in range(230):
    x,y=rg.integers(0,N,2); R=34; ix=np.ix_((y+np.arange(-R,R+1))%N,(x+np.arange(-R,R+1))%N)
    if occ[ix].any() and rg.random()<.8: continue
    gy,gx=np.mgrid[-R:R+1,-R:R+1]; f=0; b=rg.uniform(4,11)
    for _k in range(rg.integers(2,5)): ox,oy=rg.normal(0,b*.75,2); rr=b*rg.uniform(.5,1); f=f+np.exp(-((gx-ox)**2+((gy-oy)*.8)**2)/rr**2)
    q=np.clip((f-.4)/.9,0,1)**.5; H[ix]=np.maximum(H[ix],q*b/14); occ[ix]|=f>.3

for r0,n in((9,90),(6.5,700),(4.4,3000),(2.8,16000),(1.7,26000)):
    for _ in range(n):
        r=r0*rg.uniform(.65,1.35); x,y=rg.integers(0,N,2); R=int(r*1.5+2);
        if occ[y,x]: continue
        yy=(np.arange(y-R,y+R+1))%N; xx=(np.arange(x-R,x+R+1))%N; gy,gx=np.mgrid[-R:R+1,-R:R+1]; e=rg.uniform(.85,1.25); q=1-((gx/r)**2+(gy/(r*e))**2+.18*rg.normal()*gx*gy/r**2*.6)
        ix=np.ix_(yy,xx)
        if (occ[ix]&(q>-.15)).any(): continue
        h=np.sqrt(np.clip(q,0,None))*r/14; H[ix]=np.maximum(H[ix],h); occ[ix]|=q>0
H=blur(H,.7)
Image.fromarray((np.stack((scr,smear,np.clip(H,0,1)),-1)*255).round().clip(0,255).astype(np.uint8)).save(O+'detail.jpg',quality=93,subsampling=0)

h,w=2048,256; z=(1-(np.arange(h)+.5)/h)*4.3; z=z[:,None]; u=((np.arange(w)+.5)/w)[None]; C=[]
for k in range(8):
    n1=noise(h,w,(80,60)); n2=noise(h,w,(24,20)); n3=.85*noise(h,w,(34,16))+.25*noise(h,w,(30,5)); n4=noise(h,w,(5,3)); edge=np.abs(2*u-1)
    hand=np.exp(-((z-1.25-.12*n1)/.36)**2)*(.6+.4*rg.random()); cart=np.exp(-((z-.62-.05*n2)/.20)**2)*.7; rub=ss(.45,1,edge+.10*n2)*ss(3.9,1.8,z)
    milk=.16+rg.uniform(-.08,.10)+.13*n1+.06*n2+.03*n3+.22*hand*(.75+.25*n2)+.18*cart*(.7+.3*n2)+.22*rub+.14*ss(1.0,.1,z)
    milk+=.16*ss(1.2,2.4,n3)*ss(0,1.2,n2)*ss(2.4,1.4,z); milk=np.clip(milk+.03*n4,0,1)
    grime=.09+rg.uniform(-.05,.09)+.12*n1+.55*np.exp(-((z-1.35-.10*n2)/.26)**2)*ss(-.6,1.6,n2+.5*n1)+.65*ss(.55,.0,z+.10*n2+.05*n3)+.30*ss(3.7,4.3,z)+.30*ss(.86,1,edge+.03*n2);
    for _ in range(rg.integers(0,3)):
        x0=rg.uniform(.05,.95); zt=rg.uniform(1.2,4.2); l=rg.uniform(.5,2.4); ww=rg.uniform(.006,.02); wob=np.cumsum(rg.normal(0,.0012,h))[:,None]; t=(zt-z)/l; grime=grime+.20*np.exp(-((u-x0-wob)/ww)**2)*(t>0)*np.clip(1-t,0,1)**.6
    for _ in range(2):
        cx,cz=rg.uniform(.25,.75),rg.uniform(1.05,1.6); a=rg.normal(0,.5); dx=(u-cx)*.3; dz=z-cz; p=dx*np.cos(a)+dz*np.sin(a); q=-dx*np.sin(a)+dz*np.cos(a); grime=grime+.30*np.exp(-(p/.045)**2-(q/.10)**2)*ss(-.5,1,n3)
    grime=np.clip(grime+.04*n4,0,1)
    fog=ss(2.5+.35*n1[:1].mean(),.5,z+.18*n1+.10*n2)*.85+.06*n4
    for _ in range(rg.integers(2,6)):
        x0=rg.uniform(.04,.96); zt=rg.uniform(.6,2.1); l=rg.uniform(.3,1.4); wob=np.cumsum(rg.normal(0,.0016,h))[:,None]; t=(zt-z)/l; fog=fog*(1-.9*np.exp(-((u-x0-wob)/.012)**2)*(t>0)*(t<1))
    C.append(np.stack((milk,grime,np.clip(fog,0,1)),-1))
M=np.concatenate(C,1); Image.fromarray((M*255).round().clip(0,255).astype(np.uint8)).save(O+'macro.jpg',quality=93,subsampling=0)
Image.open(O+'macro.jpg').resize((1024,1024)).save('m_.jpg'); Image.open(O+'detail.jpg').crop((0,0,1024,1024)).save('d_.jpg')
