"""render script"""
import sys,os,math,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from spec import P
from hand import Pen,T,smooth
OUT,AD,SC,FD=sys.argv[1:5];ONLY=sys.argv[5:];os.makedirs(OUT,exist_ok=True)
F=lambda n,s:ImageFont.truetype(f'{FD}/{n}.ttf' if os.path.exists(f'{FD}/{n}.ttf') else n,int(s))
SER='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf';SANS='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SER=SER if os.path.exists(SER) else FD+'/CourierPrime.ttf';SANS=SANS if os.path.exists(SANS) else FD+'/Anton.ttf'
scan=cv2.imread(SC+'/Paper005_2K-JPG_Displacement.jpg',0).astype('f4')/255
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);srgb=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.clip(a,1e-6,None)**(1/2.4)-.055)
def nz(W,H,px,seed,oct=1):
    r=np.random.default_rng(seed);a=0;s=0
    for o in range(oct):
        p=max(1.,px/2**o);n=r.random((max(3,int(H/p)+3),max(3,int(W/p)+3))).astype('f4');M=np.float32([[p,0,-p*r.random()],[0,p,-p*r.random()]]);a=a+cv2.warpAffine(n,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)*.5**o;s+=.5**o
    return a/s
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
class Sheet:
    def __init__(s,n,base,seed):
        d=P[n];s.n=n;s.d=d;s.k=k=d['ppm'];s.W=W=round(d['w']*k);s.H=H=round(d['h']*k);s.seed=seed;s.R=np.random.default_rng(seed)
        s.X,s.Y=np.meshgrid((np.arange(W)+.5).astype('f4')/k,(np.arange(H)+.5).astype('f4')/k);s.base=np.array(base,'f4')
        a=1+.045*(nz(W,H,45*k,seed,3)-.5)+.05*(nz(W,H,.9*k,seed+1,2)-.5)+.035*(nz(W,H,1.5,seed+2)-.5);s.C=s.base*a[...,None]
        f=nz(W,H,.35*k,seed+3)*(nz(W,H,3*k,seed+4)>.55);s.C*=(1-.12*(f>.86))[...,None]
        s.E=np.zeros((H,W),'f4');s.INK=np.zeros((H,W),'f4');s.ro=np.full((H,W),.72,'f4');s.PR=np.ones((H,W),'f4')

        w=np.zeros((H,W),'f4');h=np.zeros((H,W),'f4')
        for i,((x0,y0),(x1,y1),st,an) in enumerate(d['cre']):
            l=math.hypot(x1-x0,y1-y0);D=((s.X-x0)*(y1-y0)-(s.Y-y0)*(x1-x0))/l+.5*(nz(W,H,14*k,seed+20+i,3)-.5);br=.35+1.1*nz(W,H,1.1*k,seed+40+i,2)*nz(W,H,9*k,seed+60+i)*2
            w=np.maximum(w,np.exp(-(D/(.16+.42*st*br))**2)*np.clip((nz(W,H,.5*k,seed+80+i,3)-.40+.22*st)*3.4,0,1)*st);w=np.maximum(w,.16*st*np.exp(-(D/1.6)**2)*nz(W,H,.8*k,seed+85+i));h-=np.sign(an)*.45*st*np.exp(-(D/.35)**2)
        s.we=w;q=cv2.warpAffine(scan,cv2.getRotationMatrix2D((1024,1024),37*seed%360,1.),(2048,2048),borderMode=cv2.BORDER_WRAP);z=max(W,H)/2048;q=cv2.resize(q,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)[:H,:W]
        hp=q-cv2.GaussianBlur(q,(0,0),3.5*k);cu=cv2.GaussianBlur(q,(0,0),.25*k)-cv2.GaussianBlur(q,(0,0),1.1*k);s.cu=cu/np.percentile(np.abs(cu),99);s.h=h+hp/np.percentile(np.abs(hp),99)*d.get('crum',.55)
    def print(s,draw,col=(.030,.030,.034),wear=.3,gam=1.):
        """render script"""
        I=Image.new('L',(s.W,s.H),0);draw(ImageDraw.Draw(I),s.k,I);m=np.asarray(I,'f4')/255;s.lay(m,col,wear);return m
    def lay(s,m,col,wear=.3):
        m=cv2.GaussianBlur(m,(0,0),.55);m=ss(.18,.82,m+.16*(nz(s.W,s.H,1.6,s.seed+7)-.5))*(1-wear*np.clip(nz(s.W,s.H,.35*s.k,s.seed+8,3)-.45,0,1)*1.6);s.C*=np.power(np.array(col,'f4')/s.base.max(),m[...,None]);s.PR*=1-m;s.ro-=.12*m
    def wear(s,amt=1.,cr=.55):
        """render script"""
        w=s.we.copy();w=np.maximum(w,np.clip(s.cu-1.0,0,1)*cr*nz(s.W,s.H,.6*s.k,s.seed+9,2)*1.5);w=np.clip(w*amt,0,.93);s.C*=(1-.30*np.clip(cv2.GaussianBlur(s.we,(0,0),.55*s.k)-.6*w,0,1)*nz(s.W,s.H,5*s.k,s.seed+11,3)*1.6)[...,None];s.C=s.C*(1-w[...,None])+np.minimum(s.base*1.06,.86)*w[...,None];s.ro=np.clip(s.ro+.2*w,0,1);d=np.clip(-s.cu-.8,0,1)*.10*cr*2;s.C*=(1-d)[...,None];s.w=w
    def pen(s,seed,rgb,fn,emb=.5):
        p=Pen(s.W,s.H,s.k,seed);fn(p);m=np.clip(p.M*(1+.10*(nz(s.W,s.H,1.8,seed+3)-.5)),0,1.4);s.C*=T(m,rgb);g=np.minimum(p.E,1);s.h-=emb*(.8*cv2.GaussianBlur(g,(0,0),.14*s.k)+.5*cv2.GaussianBlur(g,(0,0),.45*s.k));s.INK=np.maximum(s.INK,m);s.ro-=.22*np.minimum(m,1);return m
    def mark(s,seed,rgb,opq,fn):
        """render script"""
        p=Pen(s.W,s.H,s.k,seed);fn(p);m=np.clip(p.M,0,1.2);m*=.9+.2*nz(s.W,s.H,1.2*s.k,seed+1,2);m=cv2.GaussianBlur(m,(0,0),.05*s.k);a=np.minimum(m,1)[...,None];s.C=s.C*T(m,rgb)*(1-opq*a)+np.array(rgb,'f4')*.62*opq*a;s.INK=np.maximum(s.INK,m*1.3);s.ro-=.25*np.minimum(m,1)
    def ring(s,cx,cy,r,seed,st=.5,col=(.42,.24,.11)):
        """render script"""
        x,y=s.X-cx,s.Y-cy;a=np.arctan2(y,x);D=np.hypot(x,y)+.8*(nz(s.W,s.H,12*s.k,seed,3)-.5);w=nz(s.W,s.H,18*s.k,seed+1,2);l=np.exp(-((D-r)/.45)**2)*ss(.30,.62,w)+.45*np.exp(-np.clip((r-D)/2.2,0,9))*(D<r)*ss(.4,.7,w)+.10*(D<r)*w+.5*np.exp(-((D-r+3.1)/.3)**2)*ss(.55,.75,w)
        s.C*=T(np.clip(l*st*1.5,0,1),col)
    def grease(s,cx,cy,rx,ry,seed,st=1.):
        """render script"""
        D=np.hypot((s.X-cx)/rx,(s.Y-cy)/ry)+.55*(nz(s.W,s.H,7*s.k,seed,4)-.5);a=ss(1.06,.80,D)*st;s.C*=1-a[...,None]*np.array([.17,.21,.33]);s.C*=(1-.09*st*np.exp(-((D-.98)/.03)**2)*nz(s.W,s.H,3*s.k,seed+1)*1.6)[...,None];s.ro-=.18*a;s.oil=np.maximum(getattr(s,'oil',0),a)
    def finger(s,cx,cy,ang,seed,st=.7,w=8.2,l=11.5,col=(.10,.082,.062)):
        """render script"""
        c,q=math.cos(ang),math.sin(ang);x=(s.X-cx)*c+(s.Y-cy)*q;y=-(s.X-cx)*q+(s.Y-cy)*c;b=(np.abs(x)<w*1.5)&(np.abs(y)<l*1.5);m=np.zeros_like(x)
        wx=x+1.3*(nz(s.W,s.H,5*s.k,seed,2)-.5);wy=y+1.3*(nz(s.W,s.H,5*s.k,seed+1,2)-.5);ph=np.where(wy>-1.5,np.hypot(wx*1.05,(wy+1.5)*.62),np.hypot(wx*1.05,(wy+1.5)*1.05))+.05*wx+.02*wy;rd=.5+.5*np.cos(ph*2*math.pi/.50)
        e=np.hypot(x/w,y/l)+.22*(nz(s.W,s.H,4*s.k,seed+2,3)-.5);m=ss(1.,.62,e)*ss(.40,.66,nz(s.W,s.H,4.2*s.k,seed+3,3)+.10*(x/w))*(.22+.78*ss(.25,.75,rd+.5*(nz(s.W,s.H,.25*s.k,seed+4)-.5)))
        m=np.where(b,m,0).astype('f4');sh=np.float32([[1,0,1.3*s.k*c],[0,1,1.3*s.k*q]]);m=np.maximum(m*.85,.35*cv2.GaussianBlur(cv2.warpAffine(m,sh,(s.W,s.H)),(0,0),.35*s.k));s.C*=T(m*st*.62,col);s.ro-=.1*m
    def smear(s,cx,cy,ang,l,w,seed,st=.5,col=(.12,.10,.08)):
        c,q=math.cos(ang),math.sin(ang);x=(s.X-cx)*c+(s.Y-cy)*q;y=-(s.X-cx)*q+(s.Y-cy)*c+1.5*np.sin(x/l*3);n=nz(s.W,s.H,2*s.k,seed,3);st_=nz(int(s.W),s.H,.5*s.k,seed+1);k=ss(1,.3,np.abs(y)/w+.5*(st_-.5))*ss(-.1,.12,x/l)*np.clip(1-x/l,0,1)*(x>-l*.1);s.C*=T(k*(.4+.6*n)*st,col)
    def edges(s,seed,st=.5,col=(.30,.26,.21)):
        w,h=s.d['w'],s.d['h'];e=np.minimum(np.minimum(s.X,w-s.X),np.minimum(s.Y,h-s.Y));cx=np.minimum(s.X,w-s.X);cy=np.minimum(s.Y,h-s.Y);co=np.exp(-np.hypot(cx,cy)/13);n=nz(s.W,s.H,8*s.k,seed,4);m=(np.exp(-e/.5)*.40+np.exp(-e/4)*.10+co*.16)*ss(.38,.72,n)*st+.035*st*ss(.55,.8,nz(s.W,s.H,30*s.k,seed+5,4));s.C*=T(np.clip(m,0,1),col)
    def torn(s,side,depth,seed):
        """render script"""
        k=dict(l=s.X,r=s.d['w']-s.X,t=s.Y,b=s.d['h']-s.Y)[side]-tear(s.n,side,s.Y if side in'lr' else s.X);e=k-depth*(.35+1.1*nz(s.W,s.H,5*s.k,seed,4)*nz(s.W,s.H,22*s.k,seed+1)*2);m=ss(.25,-.25,e+.5*(nz(s.W,s.H,.4*s.k,seed+2,2)-.5));f=.80+.25*nz(s.W,s.H,.3*s.k,seed+3,2);s.C=s.C*(1-m[...,None])+np.array([.80,.775,.70])*f[...,None]*m[...,None];s.ro+=.15*m;s.h+=(nz(s.W,s.H,.3*s.k,seed+4,2)-.5)*.5*m
    def save(s,back=None,q=86,bq=80,bk=.5):
        c=(srgb(np.clip(s.C,0,1))*255+s.R.uniform(-.5,.5,(s.H,s.W,1))).clip(0,255).astype('u1');cv2.imwrite(f'{OUT}/{s.n}.jpg',c[...,::-1],[1,q,3,1]);
        bw,bh=int(s.W*bk),int(s.H*bk);sm=cv2.GaussianBlur(np.minimum(s.INK,1),(0,0),.35*s.k);pr=cv2.GaussianBlur(1-s.PR,(0,0),.5*s.k)
        b=s.base*.97*(1+.05*(nz(s.W,s.H,40*s.k,s.seed+90,3)-.5))[...,None]*(1-np.array([.24,.21,.13])*sm[...,None])*(1-.13*pr)[...,None]
        if back is not None:b*=back[...,None] if back.ndim==2 else back
        b=b*(1-s.w[...,None]*.8)+s.base*1.05*s.w[...,None]*.8;b*=(1-.18*getattr(s,'oil',np.zeros_like(s.w)))[...,None]
        b=cv2.resize(b.astype('f4'),(bw,bh),interpolation=cv2.INTER_AREA);cv2.imwrite(f'{OUT}/{s.n}_b.jpg',(srgb(np.clip(b,0,1))*255).astype('u1')[...,::-1],[1,bq])
        D=np.stack([np.clip(.5+s.h*.28,0,1),np.clip(s.ro,.2,1),np.clip(getattr(s,'oil',np.zeros_like(s.w)),0,1)],-1);z=2048/max(s.W,s.H);D=cv2.resize(D.astype('f4'),None,fx=min(1,z),fy=min(1,z),interpolation=cv2.INTER_AREA);cv2.imwrite(f'{OUT}/{s.n}_d.jpg',(D*255).astype('u1')[...,::-1],[1,88])
        print(s.n,c.shape,[os.path.getsize(f'{OUT}/{s.n}{x}.jpg')//1000 for x in('','_b','_d')],flush=True)
def tear(n,side,t):
    """render script"""
    t=np.asarray(t,'f4');r=np.random.default_rng(sum(map(ord,n+side)));o=0
    for a,l in((1.5,46),(.75,15),(.38,5.2),(.20,2.1)):p=r.uniform(0,6.28,3);o=o+a*(np.sin(t/l*6.28+p[0])+.6*np.sin(t/l*6.28*1.73+p[1])+.4*np.sin(t/l*6.28*2.9+p[2]))/2
    return np.clip(o+1.7,.0,6)
RED=(.60,.018,.030);BLUE=(.035,.060,.34);BLK=(.028,.030,.045)
def homework():
    s=Sheet('homework',(.775,.765,.715),11);k=s.k;C=lambda q:F('CourierPrime',q*k)
    Q=['1. Find the total resistance.','2. Find the current through the lamp.','3. Which fuse protects this circuit?','4. Explain voltage drop in your own words.']
    def res(d,x,y,lw,t):
        d.line([((x+a)*k,(y+b)*k) for a,b in((0,0),(1.6,0),(2.4,-2.4),(4.2,2.4),(6,-2.4),(7.8,2.4),(9.6,-2.4),(11.4,2.4),(12.2,0),(13.8,0))],fill=255,width=lw,joint='curve');d.text(((x+7)*k,(y-6.4)*k),t,font=C(3.6),fill=255,anchor='mm')
    def pr(d,k,I):
        w=max(2,round(.42*k));L=lambda *p:d.line([(a*k,b*k) for a,b in p],fill=255,width=w)
        d.text((17*k,13*k),'AUTOMOTIVE ELECTRICAL  I',font=C(7),fill=255);d.text((17*k,22*k),'Unit 4 Quiz: Series and Parallel Circuits',font=C(4.5),fill=255);d.text((17*k,33*k),'Name',font=C(4.6),fill=255);L((31,37.6),(104,37.6));d.text((108*k,33*k),'Per. 3',font=C(4.6),fill=255)
        for i,q in enumerate(Q):
            y=(50,99,148,199)[i];d.text((17*k,y*k),q,font=C(4.7),fill=255)
            if i<3:
                x0,y0,x1,y1=24,y+16,88,y+38;rs=((34,'2 Ω'),(52,'4 Ω'),(70,'6 Ω')) if i==0 else ((46,'4 Ω'),) if i==1 else ((46,'F1'),);x=x0
                for a,t in rs:L((x,y0),(a,y0));x=a+13.8;(res(d,a,y0,w,t.replace(' Ω','')) if i<2 else (d.rectangle((a*k,(y0-2)*k,(a+13.8)*k,(y0+2)*k),outline=255,width=w),L((a,y0),(a+13.8,y0)),d.text(((a+7)*k,(y0-5.5)*k),t,font=C(3.6),fill=255,anchor='mm')))
                L((x,y0),(x1,y0),(x1,y0+7));L((x1,y0+15),(x1,y1),(x0,y1),(x0,y0+12.6));L((x0,y0),(x0,y0+9.4))
                d.ellipse(((x1-4)*k,(y0+7)*k,(x1+4)*k,(y0+15)*k),outline=255,width=w);q=2.83;L((x1-q,y0+11-q),(x1+q,y0+11+q));L((x1+q,y0+11-q),(x1-q,y0+11+q));L((x0-5,y0+9.4),(x0+5,y0+9.4));d.line(((x0-2.5)*k,(y0+12.6)*k,(x0+2.5)*k,(y0+12.6)*k),fill=255,width=w*3);d.text(((x0+7)*k,(y0+9)*k),'12 V',font=C(4),fill=255)
            else:
                for j in range(4):d.line((17*k,(y+17+j*12)*k,198*k,(y+17+j*12)*k),fill=140,width=max(1,round(.2*k)))
        d.text((108*k,272*k),'- 1 -',font=C(3.6),fill=255,anchor='mm')
    s.print(pr,wear=.45);s.wear(1.)
    def blue(p):
        a=dict(w=.46,jit=1.45,sp=.8,slant=.10,dry=.13)
        p.text((34,36.3),'Wilson Peralta',h=7.2,**a);p.text((107,69),'R = 2 + 4 + 6',h=6.4,rise=.02,**a);p.text((112,81),'= 12 ohm',h=7,rise=.03,press=1.1,**a);p.line([(111,84.2),(130,83.4),(150,83.2)],w=.44)
        p.text((107,117),'I = V / R = 12 / 4',h=6.4,rise=.015,**a);p.text((107,130),'I = 3 A',h=7,**a);p.line([(106,133.5),(120,132.4),(137,132.8)],w=.44);p.text((106,166),'5 A',h=8,press=1.12,**a);p.text((106,178),'(3 A x 1.25 = 3.75)',h=5.6,rise=.02,**a)
        for j,t in enumerate(('Every part in the line uses up some of the','volts. Bad ground = extra drop so the','lamp gets dim. Clean the ground first !!')):p.text((19+j*.8,214.8+j*12.1),t,h=5.9,rise=(.006,-.004,.009)[j],**a)
        p.text((20,95),'2+4',h=3.6,**a)
        for i in range(9):p.line([(150+i*.5,90.5+(i%2)*2.6),(158-i*.3,92.4-(i%2)*2)],w=.4)
    s.pen(5,BLUE,blue,.7)
    def red(p):
        a=dict(kind='felt',w=1.55)
        p.text((151,42),'98',h=29,jit=.9,slant=.14,sp=.45,**a);p.ring((172,28.5),27,20,turns=1.2,rot=-.08,**a)
        for x,y in((13,62),(12,111),(13,160),(12,214)):p.line([(x-3,y),(x,y+4.5),(x+1,y+3),(x+10,y-8)],**a)
        p.text((134,92+99),'Excellent work!',h=8.2,cur=True,slant=.25,rise=.07,kind='felt',w=.85,sp=1.);p.line([(137,197),(160,194.6),(192,193.4)],kind='felt',w=.8)
    s.mark(6,(.62,.020,.030),.10,red)
    s.ring(47,243,39,31,.55);s.grease(178,150,9,6,41,.55);s.grease(186,161,2.5,2,43,.6);s.finger(203,215,.5,51,.95);s.finger(196,233,.35,52,.60);s.finger(9,183,-.4,53,.8);s.finger(98,268,1.5,54,.45);s.smear(150,250,-.2,38,6,55,.55);s.edges(61,.9)

    D=np.hypot(s.X-13,s.Y-9.5);s.C*=T(.5*np.exp(-D/2.2)*nz(s.W,s.H,2*k,63,3),(.45,.25,.12));s.save(q=84)
def paper2():
    P['paper2']=dict(P['homework'],ppm=5.,cre=P['homework']['cre'][:1]);s=Sheet('paper2',(.76,.75,.70),12);k=s.k
    def pr(d,k,I):
        for j in range(26):d.line((17*k,(28+j*9)*k,205*k,(28+j*9)*k),fill=120,width=1)
        d.text((17*k,14*k),'5. Draw your own parallel circuit.',font=F('CourierPrime',4.7*k),fill=255)
    s.print(pr);s.wear();s.edges(3,1.);s.save(q=80)
def magazine():
    s=Sheet('magazine',(.73,.715,.655),23);k=s.k;ph=112.;W,H=s.W,s.H
    a=cv2.imread(AD)[...,::-1].astype('f4')/255;L=a.mean(-1);fm=np.zeros((a.shape[0]+2,a.shape[1]+2),'u1');im=(a*255).astype('u1').copy()
    cv2.floodFill(im,fm,(20,20),0,(1,)*3,(1,)*3,4);cv2.floodFill(im,fm,(1380,20),0,(1,)*3,(1,)*3,4);bg=cv2.GaussianBlur(cv2.morphologyEx(fm[1:-1,1:-1],cv2.MORPH_CLOSE,np.ones((5,5),'u1')).astype('f4'),(0,0),1.2)
    a=lin(a);yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]];a[641:690,628:768]=0.012+.010*nz(140,49,30,1)[...,None];a[637:641,622:770]=.05;b=np.repeat(a[466:546,626:766].mean(-1,keepdims=True),3,-1);b=cv2.GaussianBlur(b,(0,0),2.6);yy_,xx_=np.mgrid[0:80,0:140];f=ss(1.12,.86,np.maximum(np.abs(xx_-70)/54.,np.abs(yy_-40)/24.))[...,None];a[466:546,626:766]=a[466:546,626:766]*(1-f)+b*f*.9
    car=np.clip((a-.012)*2.6,0,1)**1.12;hz=np.exp(-((xx-770)/520.)**2-((yy-430)/330.)**2);b_=np.array([.085,.105,.135])*(.10+1.15*hz)[...,None];a=(car*(1-bg[...,None])+b_*bg[...,None]).astype('f4')
    x0,w=378,800;h=w*ph/s.d['w'];y1=776;a=a[int(y1-h):y1,x0:x0+w];pw,phh=W,round(ph*k);a=np.clip(cv2.resize(a,(pw,phh),interpolation=cv2.INTER_CUBIC),0,1);a=cv2.GaussianBlur(a,(0,0),2.2);a=srgb(a);gy=ss(1.,.72,s.Y[:phh]/ph)*.35+.65;a*=gy[...,None]

    c=1-a;K=np.clip(c.min(-1)*1.22-.16,0,1);ink=[np.clip((c[...,i]-K)/(1-K+.05),0,1) for i in range(3)]+[K];X,Y=s.X[:phh],s.Y[:phh];pt=.40;out=np.ones((phh,W,3),'f4')
    tr=[(.10,.45,.78),(.72,.09,.32),(.92,.80,.06),(.022,.022,.026)]
    for i,(g,an) in enumerate(zip(ink,(15,75,0,45))):
        t=math.radians(an);dx=(.06,-.04,0,0)[i];u=((X+dx)*math.cos(t)+Y*math.sin(t))*2*math.pi/pt;v=(-(X+dx)*math.sin(t)+Y*math.cos(t))*2*math.pi/pt;sc=(np.cos(u)+np.cos(v))/4+.5;g=g*.97;m=np.clip((g-1+sc)*3.0+.5,0,1);m=np.where(g<.02,0,m)*.80+g*.20;out*=1-m[...,None]*(1-np.array(tr[i],'f4'))
    s.C[:phh]*=out;s.PR[:phh]*=out.mean(-1);s.ro[:]=.42;s.ro[:phh]-=.08
    txt=['Park it anywhere and the block goes quiet. The grille is','almost as tall as a kitchen table and just as flat. Nobody','ever called it shy. We drove one across three states in the','rain and it never once felt like it was trying.']
    def pr(d,k,I):
        d.text((9*k,113.2*k),'ESCALADE',font=F('Anton',19.5*k),fill=255);d.text((9.5*k,138*k),'BLACK. TALL. SQUARE ON PURPOSE.',font=F('Anton',4.2*k),fill=255)
        for i,t in enumerate(txt):d.text((9.5*k,(144+i*3.7)*k),t,font=F(SER,2.45*k),fill=235)
        d.text((197*k,(ph+2.2)*k),'CURB & CHROME   47',font=F(SANS,2.*k),fill=220,anchor='ra')
    s.print(pr,wear=.35);s.wear(1.05,.95)
    def red(p):
        a=dict(kind='felt',w=1.75);p.ring((101,63),93,50,turns=1.17,rot=-.02,a0=-1.2,**a)
        p.text((93,137.5),'$',h=17.5,slant=.13,rise=.045,**a);p.text((104.5,137),'1,500',h=17.5,slant=.13,jit=1.,sp=.75,rise=.045,**a);p.line([(97,141.6),(130,139.4),(171,136.6)],**a)
        p.text((116,151.5),'= 1 mo. RENT',h=7.6,slant=.1,sp=.8,rise=.03,kind='felt',w=1.25,jit=1.2)
    s.mark(8,(.86,.016,.022),.86,red)
    def blue(p):p.text((176,150),'x9',h=6,w=.5,jit=1.4);p.line([(176,152.5),(188,151)],w=.45)
    s.pen(9,BLUE,blue,.6)
    s.torn('l',2.6,71);s.torn('b',1.8,74);s.ring(172,96,36,75,.35);s.finger(191,118,.4,76,.8);s.finger(14,100,-.5,77,.9);s.finger(28,152,1.3,78,.5);s.grease(60,132,6,4,79,.5);s.edges(81,1.05)

    B=Image.new('L',(W,H),255);d=ImageDraw.Draw(B);d.rectangle((0,0,int(W*.46),H),fill=70);d.text((12*k,20*k),'WHEELS',font=F('Anton',22*k),fill=210);d.text((12*k,46*k),'22 24 26 INCH',font=F('Anton',9*k),fill=200)
    for j in range(38):d.text((100*k,(8+j*3.8)*k),txt[j%4][:44],font=F(SER,2.45*k),fill=50)
    s.save(back=np.fliplr(lin(np.asarray(B,'f4')/255)),q=80,bk=.33)
def rent():
    s=Sheet('rent',(.76,.690,.455),31);k=s.k;C=lambda q:F('CourierPrime',q*k)
    def pr(d,k,I):
        L=lambda x0,y0,x1,y1,w=.3:d.line((x0*k,y0*k,x1*k,y1*k),fill=255,width=max(1,round(w*k)))
        d.text((12*k,10*k),'RENT DUE',font=F('Anton',17*k),fill=255);d.text((12.5*k,33*k),'AVISO DE RENTA',font=F('Anton',6*k),fill=255);d.text((153*k,13*k),'No. 0412',font=C(5),fill=255,anchor='ra')
        for i,t in enumerate(('HALVORSEN & PIKE REALTY','519 Cyprian St., Office 2','Bronx, New York')):d.text((153*k,(21+i*5)*k),t,font=C(3.7),fill=255,anchor='ra')
        L(12,43,153,43,.7)
        for t,y in(('TENANT',55),('UNIT',67),('MONTH',79),('DUE',91)):d.text((12*k,(y-4)*k),t,font=C(4.4),fill=255);L(37,y,153,y)
        d.text((12*k,101*k),'TOTAL DUE',font=F('Anton',9*k),fill=255);d.rectangle((12*k,114*k,153*k,146*k),outline=255,width=round(.6*k))
        for i,t in enumerate(('[ ] cash   [ ] money order   [ ] check','Late after the 5th. Pagar antes del dia 5.')):d.text((12*k,(152+i*7)*k),t,font=C(4.1),fill=255)
        L(12,196,84,196);d.text((12*k,198*k),'signed',font=C(3.6),fill=255);d.text((153*k,203*k),'TENANT COPY',font=C(3.6),fill=255,anchor='ra')
    s.print(pr,(.045,.075,.105),.5);s.wear(1.)
    def ink(p):
        a=dict(w=.5,jit=1.2,sp=.9,slant=.2,press=1.12,dry=.12)
        p.text((41,53.5),'A. Peralta',h=7.5,**a);p.text((41,65.5),'4C',h=7.5,**a);p.text((41,77.6),'December',h=7.2,**a);p.text((41,89.6),'Dec 1',h=7.2,**a);p.text((32,141),'$1,500',h=23,slant=.16,sp=.95,w=1.15,press=1.25,dry=.05,jit=.9);p.text((132,140),'00',h=8,**a);p.line([(131,142.5),(144,141.4)],w=.5)
        p.line([(14,192),(20,184),(24,193),(30,186),(35,194),(44,188),(52,192),(60,187),(80,191)],w=.55)
    s.pen(15,BLK,ink,.8)
    s.mark(16,(.62,.018,.028),.10,lambda p:p.ring((86,130),66,21,turns=1.22,rot=-.03,kind='felt',w=1.5))
    I=Image.new('L',(round(112*k),round(34*k)),0);d=ImageDraw.Draw(I);d.rounded_rectangle((1.5*k,1.5*k,110*k,32*k),2*k,outline=255,width=round(1.3*k));d.text((56*k,16.6*k),'PAST DUE',font=F('Anton',21*k),fill=255,anchor='mm');J=Image.new('L',(s.W,s.H),0);r=I.rotate(11,expand=True,resample=Image.BICUBIC);J.paste(r,(round(42*k),round(160*k)));m=np.asarray(J,'f4')/255
    n=nz(s.W,s.H,.55*k,17,3);g=ss(.22,.52,n+.35*nz(s.W,s.H,26*k,18,2)-.05);m=cv2.GaussianBlur(m,(0,0),.10*k)*(1.0*g)*(.55+.6*nz(s.W,s.H,35*k,19));s.C*=T(np.clip(m,0,1),(.55,.035,.075));s.INK=np.maximum(s.INK,m*.5)
    s.ring(128,176,38,33,.7);s.finger(156,104,.5,34,.4,col=(.4,.3,.2));s.grease(24,160,5,7,35,.6);s.edges(36,.9);s.save(q=86)
def note():
    s=Sheet('note',(.78,.765,.70),41);k=s.k
    def pr(d,k,I):
        for j in range(15):d.line((0,(20+j*7.4)*k,86*k,(20+j*7.4)*k),fill=120,width=max(1,round(.18*k)))
    s.print(pr,(.30,.45,.62),.6);s.wear(.9,.6)
    def ink(p):
        a=dict(w=.42,cur=True,slant=.30,jit=1.5,dry=.17,press=.95,sp=1.2)
        for i,(x,t) in enumerate(((6,'Wilson,'),(9,'Hay arroz con pollo'),(6,'en la nevera.'),(9,'Aféitate ese bigote!'),(6,'La renta es el día 1.'),(6,'Abrígate, está nevando.'),(20,'Dios te bendiga,'),(38,'Abuela'))):p.text((x,19+i*14.),t,h=(8,6.7,7,6.6,6.6,6.2,6.8,8.4)[i],rise=(.05,.03,.045,.02,.05,.03,.06,.09)[i],**a)
        p.line([(38,123),(52,120.6),(70,119.4)],w=.42)
    s.pen(25,BLK,ink,.7);s.torn('t',1.4,42);s.grease(70,30,8,6,43,.8);s.grease(64,42,2.6,2.2,44,.8);s.finger(12,104,.3,45,.35,col=(.45,.33,.2));s.edges(46,.8);s.save(q=86)
def receipt():
    s=Sheet('receipt',(.80,.79,.755),51);k=s.k;C=lambda q:F('CourierPrime',q*k)
    rows=[('ARROZ GRANO LARGO 5LB','6.49'),('HABICHUELAS 2 @ 1.29','2.58'),('POLLO ENTERO','9.87'),('PLATANOS 4 @ .50','2.00'),('CAFE MOLIDO 10OZ','5.99'),('LIMON','0.79'),('LECHE 1/2 GAL','3.19')]
    def pr(d,k,I):
        for y,q,t in((9,5.4,'SUPERMERCADO'),(15.5,5.4,'LA ESPIGA'),(21.5,3.4,'Bronx, New York'),(26,3.4,'12/19/26  6:42PM  REG 2')):d.text((36*k,y*k),t,font=C(q),fill=255,anchor='mm')
        y=35;f=C(3.25)
        for a,b in rows:d.text((5*k,y*k),a,font=f,fill=255);d.text((67*k,y*k),b,font=f,fill=255,anchor='ra');y+=5.4
        d.text((5*k,y*k),'-'*32,font=f,fill=255);y+=5
        for a,b,q in(('SUBTOTAL','30.91',3.3),('TOTAL','30.91',5.6),('CASH','40.00',3.3),('CHANGE','9.09',3.3)):d.text((5*k,y*k),a,font=C(q),fill=255);d.text((67*k,y*k),b,font=C(q),fill=255,anchor='ra');y+=q*1.7
        d.text((36*k,(y+7)*k),'GRACIAS / THANK YOU',font=f,fill=255,anchor='mm');r=np.random.default_rng(5);x=12
        while x<60:w=r.choice([.3,.3,.6,.9]);d.rectangle((x*k,(y+13)*k,(x+w)*k,(y+26)*k),fill=255);x+=w+r.choice([.3,.5,.8])
    s.print(pr,(.13,.12,.17),.8);s.C*=(1-.05*ss(.45,.75,nz(s.W,s.H,1.2*k,3)*.5+.5*cv2.resize(nz(8,s.H,.5*k,4),(s.W,s.H))))[...,None];s.wear(.55,.9);s.ro-=.2
    s.pen(35,BLUE,lambda p:p.ring((56,86),14,6,w=.45),.6);s.grease(22,120,8,10,52,.7);s.finger(60,150,.3,53,.4,col=(.4,.3,.2));s.torn('t',.5,54);s.edges(56,.6);s.save(q=84)
def label():
    s=Sheet('label',(.70,.665,.60),61);k=s.k;C=lambda q:F('CourierPrime',q*k);m=(s.X>6)&(s.X<99.5)&(s.Y>13)&(s.Y<72);m=cv2.GaussianBlur(m.astype('f4'),(0,0),.05*k);s.C=s.C*(1-m[...,None])+np.array([.80,.79,.765])*m[...,None]*(1+.03*(nz(s.W,s.H,2,66)-.5))[...,None];s.h+=.5*m;s.ro-=.2*m;s.C*=(1-.25*np.exp(-np.abs(m-.5)*9)*(m>.02)*(m<.98))[...,None]
    def pr(d,k,I):
        d.rectangle((6*k,13*k,99.5*k,21*k),fill=255);d.text((9*k,17*k),'FARMACIA CORAL',font=F('Anton',6*k),fill=0,anchor='lm')
        for i,(t,q) in enumerate((('PERALTA, ALTAGRACIA',4.6),('TAKE 1 TABLET BY MOUTH EVERY MORNING',3.35),('TOME 1 TABLETA CADA MANANA',3.35),('QTY 30   REFILLS 2',3.35),('Rx 004417   12/14/26',3.35))):d.text((9*k,(25+i*6.6)*k),t,font=C(q),fill=255)
        r=np.random.default_rng(9);x=10
        while x<62:w=r.choice([.3,.3,.6,.9]);d.rectangle((x*k,60*k,(x+w)*k,69*k),fill=255);x+=w+r.choice([.3,.5,.8])
        d.text((96*k,66*k),'COPAY 4.00',font=C(4),fill=255,anchor='ra')
    s.print(pr,(.05,.05,.055),.5);s.wear(.9,.9);s.ring(90,14,36,62,.6);s.finger(12,50,.2,63,.4,col=(.4,.3,.2));s.torn('b',1.5,64);s.edges(65,.9);s.save(q=84)
if __name__=='__main__':
    for f in(homework,paper2,magazine,rent,note,receipt,label):
        if not ONLY or f.__name__ in ONLY:f()
