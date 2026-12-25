"""render script"""
import numpy as np,os,math,sys,zlib,struct
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));FT=os.path.join(H,'..','..','fonts')
W,HH,PX=72,32,32
rng=np.random.default_rng(57)
def png16(path,a):
    h,w,_=a.shape;b=(np.clip(a,0,1)*65535).astype('>u2');raw=b''.join(b'\2'+((b[i].view('u1').reshape(-1).astype(int)-(b[i-1].view('u1').reshape(-1).astype(int) if i else 0))%256).astype('u1').tobytes() for i in range(h))
    c=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d));open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,16,2,0,0,0))+c(b'IDAT',zlib.compress(raw,9))+c(b'IEND',b''))
def spline(P,step=.02):
    """render script"""
    P=np.array(P,float);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);out=[]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1:i+3];t0=0.;t1=t0+max(1e-3,np.hypot(*(p1-p0)[:2]))**.5;t2=t1+max(1e-3,np.hypot(*(p2-p1)[:2]))**.5;t3=t2+max(1e-3,np.hypot(*(p3-p2)[:2]))**.5
        n=max(2,int(np.hypot(*(p2-p1)[:2])/step));t=np.linspace(t1,t2,n,endpoint=False)[:,None]
        A1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1;A2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2;A3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2;B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3;out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    out.append(P[-2][None]);return np.vstack(out)
def draw(strokes,r0):
    """render script"""
    h,w=HH*PX,W*PX;S=np.full((h,w),-9.,np.float32);O=np.zeros((h,w),np.float32);Q=[spline(s) for s in strokes];tot=sum(len(q) for q in Q);k=0
    for q in Q:
        d=np.gradient(q[:,:2],axis=0);ang=np.arctan2(d[:,1],d[:,0]);n=len(q);s=np.arange(n)*.02
        nib=.80+.34*np.abs(np.sin(ang-math.radians(38)))
        ta=np.minimum(1,.62+s/.7)*np.minimum(1,.42+(s[-1]-s)/1.1) if s[-1]>1 else np.ones(n)
        kx=np.arange(0,s[-1]+1,.45);wob=1+.05*np.interp(s,kx,rng.normal(0,1,len(kx)))
        r=r0*np.clip(q[:,2],.05,3)*nib*ta*wob
        for i in range(n):
            x,y=q[i,0]*PX,(HH-q[i,1])*PX;R=int((r[i]+.45)*PX)+1;x0,x1=max(0,int(x)-R),min(w,int(x)+R+1);y0,y1=max(0,int(y)-R),min(h,int(y)+R+1)
            if x0>=x1 or y0>=y1:continue
            yy,xx=np.mgrid[y0:y1,x0:x1];v=r[i]-np.hypot(xx-x,yy-y)/PX;a=S[y0:y1,x0:x1];m=v>a;a[m]=v[m];O[y0:y1,x0:x1][m]=(k+i)/tot
        k+=n
    return S,O
def put(P,x,y,h,slant=.14):return [(x+(a+slant*b)*h,y+b*h,p) for a,b,p in P]
FOUR=[[(.40,1.02,.9),(.30,.80,1),(.16,.55,1.05),(.045,.355,1.1),(.10,.315,.95),(.34,.335,.85),(.66,.375,.8)],[(.50,.80,1.0),(.485,.55,1.15),(.465,.25,1.2),(.44,-.10,1.0)]]
ZERO=[[(.36,.985,.9),(.20,.93,1),(.055,.66,1.2),(.045,.32,1.2),(.16,.045,1),(.32,.03,.9),(.49,.27,1.1),(.53,.62,1.15),(.43,.92,.9),(.27,1.0,.8),(.17,.93,.6)]]
THREE=[[(.07,.83,.9),(.17,.965,.95),(.34,.985,1),(.455,.86,1.1),(.40,.67,1.1),(.21,.535,.9),(.23,.525,.85),(.43,.46,1.05),(.525,.27,1.25),(.44,.075,1.2),(.24,-.015,1),(.04,.075,.8)]]
def num(seq,x,y,h,adv):
    out=[]
    for c in seq:
        jy=rng.normal(0,.022)*h;jh=h*(1+rng.normal(0,.03));sl=.14+rng.normal(0,.025)
        if c==':':
            for b in(.66,.17):out.append(put([(.08,b,1.3),(.10,b-.012,1.35),(.125,b-.035,1.1)],x,y+jy,h))
            x+=.27*h
        else:
            for s in {'4':FOUR,'0':ZERO,'3':THREE}[c]:out.append([(a+rng.normal(0,.007)*h,b+rng.normal(0,.007)*h,p) for a,b,p in put(s,x,y+jy,jh,sl)])
            x+=adv[c]*h
    return out,x
if __name__=='__main__':
    ADV={'4':.74,'0':.72,'3':.66}
    a,xa=num('4:00',3.2,9.0,11.0,ADV);A,_=draw(a,.30)

    st=[[(1.6,12.6,1.0),(8,13.6,1.15),(16,14.5,1.1),(25,15.6,1.2),(xa+1.4,16.6,1.25),(xa+1.9,16.0,1.2),(22,14.0,1.05),(12,12.3,1.0),(4.2,10.9,.7)]]
    b,xb=num('3:30',xa+4.6,8.4,13.0,ADV)
    ul=[[(xa+4.4,4.2,1.0),(xa+13,4.7,1.1),(xb-6,5.7,1.05),(xb+.8,6.9,.75)]]
    bl=[[(xb+3.6,3.1,1.7),(xb+3.75,3.0,1.8),(xb+3.95,3.05,1.3)],[(xb+5.0,2.2,.6),(xb+5.05,2.2,.5)]]
    B,O=draw(st+b+ul+bl,.33);print('4:00 到',xa,' 3:30 到',xb)
    enc=lambda S:np.clip(.5+S/.8,0,1)
    png16(H+'/ink.png',np.dstack([enc(A),enc(B),O]))

    s=24;q=s*2;im=Image.new('L',(56*q,26*q),0);d=ImageDraw.Draw(im);cx=28*q
    f=lambda n,z:ImageFont.truetype(f'{FT}/{n}.ttf',int(z*q))
    cy=6.6*q
    for sg in(-1,1):
        for i in range(8):
            t=math.radians(-78+i*20);R=5.0*q;px,py=cx+sg*R*math.cos(t),cy-R*math.sin(t);L=1.5*q;w=.36*q
            for off in(-.5,.5):
                a=t+math.pi/2+off;ux,uy=sg*math.cos(a),-math.sin(a);U=np.linspace(0,1,9)
                P=[(px+ux*L*u-uy*w*math.sin(math.pi*u)*k,py+uy*L*u+ux*w*math.sin(math.pi*u)*k) for k,US in((1,U),(-1,U[::-1])) for u in US];d.polygon(P,fill=255)
        d.arc((cx-5.0*q,cy-5.0*q,cx+5.0*q,cy+5.0*q),*((-62,82) if sg>0 else (98,242)),fill=255,width=int(.13*q))
    P=[(cx+(1.15 if i%2==0 else .47)*q*math.sin(i*math.pi/5),cy-3.0*q-(1.15 if i%2==0 else .47)*q*math.cos(i*math.pi/5)) for i in range(10)];d.polygon(P,fill=255)
    d.ellipse((cx-1.05*q,cy-1.5*q,cx+1.05*q,cy+.6*q),outline=255,width=int(.36*q));d.rectangle((cx-.19*q,cy+.5*q,cx+.19*q,cy+3.9*q),fill=255);d.rectangle((cx,cy+2.5*q,cx+1.05*q,cy+2.85*q),fill=255);d.rectangle((cx,cy+3.35*q,cx+.8*q,cy+3.7*q),fill=255)
    def sp(t,y,z,tr,fn='FilmSerif'):
        F=f(fn,z);w=sum(F.getlength(c) for c in t)+tr*q*(len(t)-1);x=cx-w/2
        for c in t:d.text((x,y*q),c,font=F,fill=255);x+=F.getlength(c)+tr*q
    sp('THE CARLYLE',13.4,4.6,.75);sp('NEW YORK',20.4,2.1,.95)
    for a_,b_ in((-17,-10),(10,17)):d.line((cx+a_*q,21.7*q,cx+b_*q,21.7*q),fill=255,width=int(.12*q))
    im.resize((56*s,26*s),Image.LANCZOS).save(H+'/head.png')

    s=10;im=Image.new('L',(124*s,150*s),0);d=ImageDraw.Draw(im)
    for t,x,y in (('Dear Papa,',13,43),('Mel said it would be',20,57),('there by midnight. It is',14,69),('not there and nobody',15,81),('will say why. I am',14,93),('not to worry, he says,',14,105)):d.text((x*s,y*s),t,font=ImageFont.truetype(f'{FT}/ZhiMangXing-Regular.ttf',int(9.5*s)),fill=255)
    im.rotate(1.6,resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.6)).save(H+'/press.png')
    if len(sys.argv)>1:c=np.full((HH*PX,W*PX,3),(235,225,200),np.uint8);c[A>0]=(25,35,70);c[B>0]=(5,15,40);Image.fromarray(c).save(sys.argv[1])
