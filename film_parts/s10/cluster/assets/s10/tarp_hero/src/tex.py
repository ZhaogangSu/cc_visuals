"""render script"""
import numpy as np, os, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ni
H=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(H,'..'); W,L=4.88,7.32
def save(n,*ch,q=90): Image.fromarray(np.stack([(np.clip(c,0,1)*255+.5).astype(np.uint8) for c in ch],-1)).save(os.path.join(OUT,n),quality=q,subsampling=0)
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def fnoise(shape,beta,seed,lo=None,scale=(1,1)):
    """render script"""
    r=np.random.default_rng(seed); f=np.fft.rfft2(r.standard_normal(shape).astype(np.float32)); ky=np.fft.fftfreq(shape[0])[:,None]*scale[0]; kx=np.fft.rfftfreq(shape[1])[None]*scale[1]
    k=np.sqrt(kx*kx+ky*ky); k0=1/(lo or max(shape)); a=1/np.maximum(k,k0)**beta; a[k<k0*.5]=0; n=np.fft.irfft2(f*a,shape); return (.5+.16*(n-n.mean())/n.std()).astype(np.float32)
def weave(n=1024,k=16):
    r=np.random.default_rng(5); y,x=np.mgrid[0:n,0:n]/n*k; h=np.zeros((n,n)); gap=np.zeros((n,n)); tone=np.zeros((n,n)); h2=[]
    for ax,(a,b) in enumerate(((x,y),(y,x))):
        i=np.floor(a).astype(int)%k; off=r.normal(0,.035,k)[i]; wd=(.455+r.normal(0,.018,k))[i]; d=np.abs(a-np.floor(a)-.5-off-.02*np.sin(2*np.pi*b*r.integers(1,4)/k+i))
        prof=ss(d,wd,wd-.07)*(1-.35*(d/wd)**2); j=np.floor(b).astype(int); over=np.cos(np.pi*(b-.5))*np.where((i+ax)%2,1,-1)
        fib=fnoise((n,n),.3,50+ax,scale=((.06,1.) if ax==0 else (1.,.06))); h2.append((prof,over,d<wd,i,fib))
    (p0,o0,m0,i0,f0),(p1,o1,m1,i1,f1)=h2; z0=np.where(m0,.5+.27*o0+.16*p0+.06*(f0-.5),0); z1=np.where(m1,.5+.27*o1+.16*p1+.06*(f1-.5),0); z=np.maximum(z0,z1); z=np.maximum(z,.16)
    z=ni.gaussian_filter(z,1.6,mode='wrap')
    thin=np.where(m0&m1,.22,np.where(m0|m1,.52,1.)); thin=ni.gaussian_filter(thin.astype(float),1.6,mode='wrap'); tt=r.uniform(0,1,(2,k)); tone=np.where(z0>z1,tt[0][i0],tt[1][i1]); thin+= .10*(tone-.5)+.10*(np.where(z0>z1,f0,f1)-.5)
    save('weave.jpg',z,thin,.5+.5*(ni.gaussian_filter(tone,1.5,mode='wrap')-.5)+.5*(np.where(z0>z1,f0,f1)-.5),q=93)
def folds(X,Y,seed=3):
    """render script"""
    r=np.random.default_rng(seed); h=np.zeros_like(X); c=np.zeros_like(X); cr=[]
    for ax,(A,B,n,S) in enumerate(((X,Y,8,W),(Y,X,16,L))):
        cl=np.zeros_like(X)
        for i in range(1,n):
            wob=sum(r.normal(0,.0035/(q**.5))*np.sin(B*q*1.7+r.uniform(0,6.3)) for q in(1,2,3,5,9,16)); d=A-(S*i/n+r.normal(0,.007)+wob); s=1 if (i+ax)%2 else -1; w=r.uniform(.7,1.2)
            h+=s*w*(np.exp(-np.abs(d)/.011)*.7+.3*np.exp(-(d/.0022)**2)); cl=np.maximum(cl,w*np.exp(-np.abs(d)/.0045))
        cr.append(cl); c=np.maximum(c,cl)
    return h,c,cr
def sheet(X,Y,px,name,seed):
    sh=X.shape; h,c,cr=folds(X,Y); r=np.random.default_rng(seed)
    big=fnoise(sh,1.6,seed+1,lo=1.2/px); mid=fnoise(sh,1.3,seed+2,lo=.12/px); fine=fnoise(sh,.8,seed+3,lo=.012/px); wr=fnoise(sh,1.1,seed+4,lo=.05/px)

    crum=1-np.abs(wr-.5)*9; crum=np.clip(crum,0,1)**2*ss(big,.42,.7)
    H=.5+.16*h+.13*crum+.10*(mid-.5)

    a=fnoise(sh,.45,seed+5,lo=.02/px,scale=(.10,1)); b=fnoise(sh,.45,seed+6,lo=.02/px,scale=(1,.10)); cz=np.maximum(ss(a,.68,.80)*(.4+cr[0]),ss(b,.68,.80)*(.4+cr[1]))
    stress=np.clip(1.25*c*ss(mid,.36,.6)+1.6*np.minimum(cr[0],1)*np.minimum(cr[1],1)+.55*crum*ss(mid,.5,.72)+.35*ss(big,.62,.85),0,1.3); G=np.clip(cz*stress*1.3+.42*np.clip(c-.35,0,1)*ss(fine,.40,.66),0,1)

    edge=np.minimum(np.minimum(X,W-X),np.minimum(Y,L-Y)); lap=np.abs(fnoise(sh,1.8,seed+7,lo=.45/px)-.5); ring=np.exp(-((lap-.05)/.006)**2)*ss(mid,.4,.6)
    D=.55*ss(edge,.75,.02)*ss(mid,.32,.66)+.35*ss(big,.5,.8)*ss(fine,.35,.65)+.25*ring+.30*c*ss(fine,.4,.7)
    sp=ss(fnoise(sh,.55,seed+8,lo=.02/px),.86,.93)*ss(edge,.7,.1); D=np.maximum(D,.9*sp)
    save(name,H,G,D,q=88)
def tyre():
    w,h=4096,512; im=Image.new('L',(w,h),120); d=ImageDraw.Draw(im); F=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',s)

    def txt(t,x,y,s,g,sq=1.0):
        f=F(s); b=f.getbbox(t); q=Image.new('L',(b[2]+8,b[3]+8),0); ImageDraw.Draw(q).text((4,4),t,font=f,fill=255); q=q.resize((int(q.width*sq),q.height)); im.paste(g,(int(x),int(y-q.height/2)),q)
    for y in (70,78,392,400,470): d.line([(0,y),(w,y)],fill=165,width=3)
    for k in range(2): txt('HALDEN',300+k*2048,300,120,205,1.5); txt('NORDKAMM  S/T',1080+k*2048,315,62,195,1.25); txt('325/35 R22  114H',1130+k*2048,205,52,195,1.2)
    txt('TUBELESS   RADIAL   M+S   EXTRA LOAD',150,130,26,180,1.2); txt('MAX LOAD 1180 KG (2601 LBS)  AT 340 KPA (50 PSI) MAX PRESS',2200,130,24,180,1.2); txt('DOT 7X KV 9TRL 2219',1500,130,28,185,1.2); txt('ROTATION',900,232,26,180,1.3)
    a=np.asarray(im,float)/255; y,x=np.mgrid[0:h,0:w]
    s=.045*np.sign(np.sin(x*2*np.pi/w*900))*((y>405)&(y<466)); a=ni.gaussian_filter(a,.8,mode='wrap')+ni.gaussian_filter(s,.8,mode='wrap'); a+=.05*(fnoise((h,w),.7,9,lo=60)-.5); save('side.jpg',a,q=90) if False else Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(os.path.join(OUT,'side.jpg'),quality=88)
def paint(n=2048,sz=.6):
    r=np.random.default_rng(21); q=2; im=Image.new('L',(n*q//2*1,n*q//2*1),0); N=im.width; d=ImageDraw.Draw(im)
    for _ in range(900):
        x,y=r.uniform(0,N,2); a=r.uniform(0,6.28); l=r.gamma(2.,.022)/sz*N; bend=r.normal(0,.6); p=[(x+l*t*np.cos(a+bend*t),y+l*t*np.sin(a+bend*t)) for t in np.linspace(0,1,14)]; g=int(np.clip(r.gamma(1.6,34),18,255))
        for ox in(-N,0,N):
            for oy in(-N,0,N): d.line([(u+ox,v+oy) for u,v in p],fill=g,width=1)
    s=np.asarray(im.resize((n,n)),float)/255; m=np.zeros((n,n)); y0,x0=np.mgrid[0:n,0:n]
    for _ in range(2600):
        R=max(1.2,r.lognormal(.95,.75)); R=min(R,22); cx,cy=r.integers(0,n,2); e=r.uniform(1,2.1); t=r.normal(1.57,.5); k=int(R*3+3); yy,xx=np.mgrid[-k:k+1,-k:k+1]; u=xx*np.cos(t)+yy*np.sin(t); v=-xx*np.sin(t)+yy*np.cos(t); rr=np.sqrt((u/e)**2+v*v)/R; rr*=1+.18*np.sin(np.arctan2(v,u)*r.integers(3,7)+r.uniform(0,6))
        z=ss(rr,1.,.62)*(.55+.45*rr**2)*r.uniform(.4,1); i=(np.arange(cy-k,cy+k+1)%n)[:,None]; j=np.arange(cx-k,cx+k+1)%n; m[i,j]=np.maximum(m[i,j],z)
    m*=.75+.5*fnoise((n,n),.6,8,lo=30); w=np.zeros((n,n))
    for _ in range(420):
        R=r.lognormal(2.5,.5); cx,cy=r.integers(0,n,2); k=int(R*1.5+3); yy,xx=np.mgrid[-k:k+1,-k:k+1]; a=np.arctan2(yy,xx); rr=np.hypot(xx,yy)/R*(1+.1*np.sin(3*a+r.uniform(0,6))+.05*np.sin(7*a)); z=np.exp(-((rr-1)/.09)**2)*r.uniform(.3,1)+.25*ss(rr,1,.9); i=(np.arange(cy-k,cy+k+1)%n)[:,None]; j=np.arange(cx-k,cx+k+1)%n; w[i,j]=np.maximum(w[i,j],z)
    save('paint.jpg',s,m,w,q=90)
if __name__=='__main__':
    weave(); tyre(); paint(); px=W/2400; Y,X=np.mgrid[0:3600,0:2400]*px+px/2; sheet(X.astype(np.float32),Y.astype(np.float32),px,'sheet.jpg',31)
    w=json.load(open(os.path.join(H,'win.json')))
    n=4096; px=(w[2]-w[0])/n; m=int(round((w[3]-w[1])/px)); Y,X=np.mgrid[0:m,0:n]*px+px/2; sheet((X+w[0]).astype(np.float32),(Y+w[1]).astype(np.float32),px,'win.jpg',61)
