"""render script"""
import os,math,glob
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));C=os.path.dirname(os.path.dirname(H));OUT=H+'/tex/phone_table_'
rd=np.random.default_rng(907)
def fnt(n,s):return ImageFont.truetype(glob.glob(f'{C}/**/{n}*',recursive=True)[0],s)
def scratch():
    N=4096;L=[]
    def layer(n,len_,w,val,bend,dirs):
        a=np.zeros((N,N),np.float32)
        im=Image.new('L',(N,N));d=ImageDraw.Draw(im)
        for i in range(n):
            x,y=rd.uniform(0,N,2);l=len_*rd.lognormal(0,.6);t=rd.choice(dirs)+rd.normal(0,.35);k=rd.normal(0,bend);m=24;P=[]
            for j in range(m+1):P.append((x,y));x+=math.cos(t)*l/m;y+=math.sin(t)*l/m;t+=k/m
            v=int(val*rd.uniform(.25,1))
            for j in range(m):
                q=int(v*math.sin(math.pi*(j+.5)/m)**.5*(rd.random()>.12))
                for ox in(-N,0,N):
                    for oy in(-N,0,N):
                        a0=(P[j][0]+ox,P[j][1]+oy);b0=(P[j+1][0]+ox,P[j+1][1]+oy)
                        if max(a0[0],b0[0])<0 or min(a0[0],b0[0])>N or max(a0[1],b0[1])<0 or min(a0[1],b0[1])>N:continue
                        d.line((a0,b0),fill=q,width=w)
        return im
    R=layer(2600,260,1,210,.5,[.3,1.9,2.6,0.]);r2=layer(260,520,2,230,.35,[.3,.5]);R=Image.fromarray(np.maximum(np.array(R),np.array(r2)))
    G=layer(26,330,4,255,.5,[.4,2.2]).filter(ImageFilter.GaussianBlur(.8))
    B=layer(420,34,2,255,2.5,[0,1,2,3.]);d=ImageDraw.Draw(B)
    for i in range(9000):x,y=rd.uniform(4,N-4,2);r=rd.lognormal(.1,.45);d.ellipse((x-r,y-r,x+r,y+r),fill=int(rd.uniform(90,255)))
    Image.merge('RGB',(R,G,B)).save(OUT+'划痕.png',optimize=True)
def fbm(w,h,cells,seed):
    r=np.random.default_rng(seed);a=np.zeros((h,w),np.float32);s=0
    for i,c in enumerate(cells):
        g=Image.fromarray((r.random((max(2,h*c//w),c))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC);k=.55**i;a+=np.asarray(g,np.float32)/255*k;s+=k
    return a/s
def pad():
    K=26;W,Hh=76*K,127*K;grain=fbm(W,Hh,(500,1100),3);big=fbm(W,Hh,(3,7,20),4)
    ink=Image.new('L',(W,Hh));d=ImageDraw.Draw(ink)
    cx,cy=W//2,int(11*K);r=int(4.2*K);d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=255,width=7);d.ellipse((cx-r+14,cy-r+14,cx+r-14,cy+r-14),outline=255,width=3)
    for i in range(9):
        t=i/8;y=cy+r*.62-t*r*1.2
        for s in(-1,1):
            e=Image.new('L',(120,44));ImageDraw.Draw(e).ellipse((4,8,112,36),fill=255);e=e.rotate(38*s if s>0 else 142,expand=True);e=e.resize((int(e.width*(.62-.25*t)),int(e.height*(.62-.25*t))));ink.paste(255,(int(cx+s*18-(e.width if s<0 else 0)),int(y-e.height)),e)
    d.line((cx,cy+r*.7,cx,cy-r*.62),fill=255,width=5)
    f=fnt('NotoSerif',46) if glob.glob(C+'/**/NotoSerif*',recursive=True) else fnt('NotoSans',44)
    s='EAST SEVENTY-SIXTH STREET';x=cx-sum(f.getlength(c)+15 for c in s)/2
    for c in s:d.text((x,cy+r+26),c,font=f,fill=255);x+=f.getlength(c)+15
    for i in range(9):y=int((31+i*10)*K);d.line((7*K,y,W-7*K,y),fill=70,width=3)
    w=Image.new('L',(W,Hh))
    def write(s,x,y,h,slope,g=255):
        f=fnt('ZhiMangXing' if ord(max(s))>0x3000 else 'LiuJianMaoCao',int(h*K))
        for c in s:
            t=Image.new('L',(int(h*K*1.7),)*2);ImageDraw.Draw(t).text((h*K*.35,h*K*.3),c,font=f,fill=int(g*rd.uniform(.78,1)));t=t.rotate(rd.normal(0,2.6)+slope,Image.BICUBIC);w.paste(255,(int(x*K-h*K*.35),int((y+rd.normal(0,.35))*K-h*K*.3)),t);x+=f.getlength(c)/K*.96;y-=math.tan(math.radians(slope))*f.getlength(c)/K
    write('Wilson',9,27,17,2.5);write('76街 往北',10,47,13.5,1.5);write('外婆家?',12,65,13,3);write('3:30',47,84,11,-2)
    dw=ImageDraw.Draw(w)
    def stroke(P,wd,g):
        for a,b in zip(P,P[1:]):dw.line((*[q*K for q in a],*[q*K for q in b]),fill=int(g*rd.uniform(.7,1)),width=wd);dw.ellipse((b[0]*K-wd/2,b[1]*K-wd/2,b[0]*K+wd/2,b[1]*K+wd/2),fill=int(g*.85))
    stroke([(9+i*.9,44.4-.03*i+.25*math.sin(i*.9)) for i in range(38)],9,225);stroke([(8.4+i*.9,45.6-.05*i+.2*math.sin(i*.7)) for i in range(36)],8,190)
    stroke([(58.5+11.5*math.cos(t*.16+2)*(1+.004*t),90+5.6*math.sin(t*.16+2)*(1+.004*t)) for t in range(86)],8,220)
    for j in range(3):stroke([(14+.21*i+j*.8,101+(3.2+j*.5)*math.sin(i*.32+j*.5)*(1-.2*math.sin(i*.05))) for i in range(150)],6,170)
    w=w.filter(ImageFilter.GaussianBlur(1.1));g=np.asarray(w,np.float32)/255;tooth=np.clip((grain-.30)*4.2,0,1);g=g*(.45+.55*tooth)
    sm=np.asarray(w.filter(ImageFilter.GaussianBlur(40)).transform((W,Hh),Image.AFFINE,(1,0,-60,0,1,-12)),np.float32)/255
    old=Image.new('L',(W,Hh));o=ImageDraw.Draw(old);f=fnt('LiuJianMaoCao',12*K);o.text((13*K,33*K),'咖啡 三杯',font=f,fill=255);o.text((20*K,76*K),'辣条!!',font=f,fill=255);old=np.asarray(old.rotate(3,Image.BICUBIC).filter(ImageFilter.GaussianBlur(4)),np.float32)/255
    col=np.array([.905,.872,.780],np.float32)*(1-.05*(big[...,None]-.5)-.035*(grain[...,None]-.5));e=np.minimum.reduce([np.arange(W)[None]+0*big,(W-1-np.arange(W))[None]+0*big,(Hh-1-np.arange(Hh))[:,None]+0*big])/K
    col*=(1-.10*np.exp(-e/2.2)*(.4+big))[...,None]*np.array([1,.985,.95],np.float32)**(np.exp(-e/3))[...,None]
    a=np.asarray(ink.filter(ImageFilter.GaussianBlur(1)),np.float32)[...,None]/255*.86;col=col*(1-a)+np.array([.20,.235,.225],np.float32)*a
    col*=(1-.13*sm)[...,None];g=g[...,None]*.88;col=col*(1-g)+np.array([.235,.235,.25],np.float32)*g
    Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)).save(OUT+'便签.jpg',quality=93)
    h=.5-.34*np.asarray(w.filter(ImageFilter.GaussianBlur(3)),np.float32)/255-.20*old+.06*(grain-.5)+.05*(big-.5);Image.fromarray((np.clip(h,0,1)*255).astype(np.uint8)).save(OUT+'便签_压痕.png',optimize=True)
if __name__=='__main__':scratch();pad()
