#!/usr/bin/env python3
"""Make the title card and the end credits (1920x1080, 30 fps, silent).  Not needed on the cluster: the finished mp4s are in the repo.
做片头和片尾。集群上不用跑，成品已经在仓库里。片尾名单改了才要重跑：先 credits.py，再 cards.py credits。

  python3 cluster/lib/cards.py title                 -> cluster/cards/title.mp4
  python3 cluster/lib/cards.py credits               -> cluster/cards/credits.mp4  (text from cluster/cards/credits.json)
  python3 cluster/lib/cards.py title --still 80 x.png    one frame, to look at
Needs numpy, pillow, opencv-python(-headless), ffmpeg.
"""
import sys,os,re,json,subprocess as sp
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
C=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));FONTS=os.environ.get('FONTS') or os.path.join(C,'fonts');W,H,FPS=1920,1080,30
FF=os.environ.get('FFMPEG','ffmpeg')
def cormorant(px,wght):f=ImageFont.truetype(os.path.join(FONTS,'CormorantGaramond-wght.ttf'),px);f.set_variation_by_axes([wght]);return f
def serif(px):return ImageFont.truetype(os.path.join(FONTS,'NotoSerifSC-Regular.otf'),px)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
B=lambda im,s,sy=None:cv2.GaussianBlur(im,(0,0),s,sigmaY=sy or s,borderType=cv2.BORDER_REPLICATE)
def noise(rng,h,w,sx,sy,oct=4):
    o=np.zeros((h,w),np.float32);a=1;t=0
    for i in range(oct):
        n=rng.standard_normal((max(4,int(h/sy)+3),max(4,int(w/sx)+3))).astype(np.float32);o+=a*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC);t+=a*a;a*=.55;sx/=2;sy/=2
    return o/np.sqrt(t)
def writer(out,crf=13):
    return sp.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb48le','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int:sws_dither=ed,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
        '-c:v','libx264','-preset','slow','-tune','film','-crf',str(crf),'-x264-params','aq-mode=3','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart','-f','mp4',out+'.part'],stdin=sp.PIPE)
def close(p,out):
    p.stdin.close()
    if p.wait():sys.exit('ffmpeg failed')
    os.replace(out+'.part',out);print(out,round(os.path.getsize(out)/1e6,1),'MB')
def grade(x,rng,grain=.011):
    """linear light -> film-like curve -> 16 bit"""
    x=np.maximum(x,0);x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);x=np.clip(x,0,1)**(1/2.2)
    g=rng.standard_normal((H,W),dtype=np.float32);g=(g+.6*B(g,1.1)*2.2)*.8;x=x+(g*grain*(.35+1.3*np.sqrt(np.clip(x.mean(2),0,1))*(1-.55*x.mean(2))))[...,None]
    return (np.clip(x,0,1)*65535+.5).astype(np.uint16)

# ================================================================ title
# A night street in snow, nobody in it.  The hyphen lights up first, like light under a door; it wakes the letters outwards,
# they stand on the wet road with snow on their shoulders; then they go dark and the hyphen is the last thing to go out.
class Title:
    N=172;Y0=622          # frames, ground line
    def __init__(s):
        r=np.random.default_rng(1230);k=2;big,small=cormorant(158*k,540),cormorant(120*k,640);im=Image.new('L',(W*k,H*k));d=ImageDraw.Draw(im);hy=None
        T=[('T',1),('H',0),('E',0),(' ',0),('U',1),('N',0),('D',0),('E',0),('R',0),('-',2),('G',0),('R',0),('O',0),('U',0),('N',0),('D',0)]
        gap={0:12*k,1:9*k,2:0};x=0;P=[]
        for c,b in T:
            f=big if b==1 else small
            if c==' ':x+=42*k;continue
            if c=='-':P.append((x+9*k,None,'-'));x+=82*k;continue
            bb=f.getbbox(c,anchor='ls');P.append((x-bb[0],f,c));x+=bb[2]-bb[0]+gap[b]
        x0=(W*k-x)/2
        for px,f,c in P:
            if f is None:hy=(x0+px)/k
            else:d.text((x0+px,s.Y0*k),c,font=f,fill=255,anchor='ls')
        L=np.asarray(im.resize((W,H),Image.LANCZOS),np.float32)/255
        s.hx,s.hy,s.hw=hy+26,s.Y0-41,54                      # the hyphen
        yy,xx=np.mgrid[:H,:W].astype(np.float32);s.xx,s.yy=xx,yy;s.L=L
        qx=np.maximum(np.abs(xx-s.hx)-s.hw/2+2,0);qy=np.abs(yy-s.hy);s.hyph=np.clip(2.3-np.hypot(qx,qy)+.5,0,1)
        dx=np.maximum(np.abs(xx-s.hx)-s.hw/2,0)*np.sign(xx-s.hx);dy=yy-s.hy;s.D=np.hypot(dx,dy)
        # letters: rounded stone-like face, lit from the hyphen
        dt=cv2.distanceTransform((L>.5).astype(np.uint8),cv2.DIST_L2,5);hgt=B(np.minimum(dt,6)**.8,.9)
        gx=cv2.Sobel(hgt,cv2.CV_32F,1,0,ksize=3)/8;gy=cv2.Sobel(hgt,cv2.CV_32F,0,1,ksize=3)/8;gr=noise(r,H,W,2,2,1)*.045
        nx,ny=-gx*1.25+gr,-gy*1.25+np.roll(gr,7,0);nz=np.ones_like(nx);q=np.sqrt(nx*nx+ny*ny+1);nx/=q;ny/=q;nz/=q
        lz=95.;v=np.sqrt(dx*dx+dy*dy+lz*lz);s.lam=np.clip((-dx*nx-dy*ny+lz*nz)/v,0,1)/(1+(s.D/360)**1.5);s.amb=np.clip(.55-ny*.9,0,2)
        s.tex=np.clip(1+.07*noise(r,H,W,40,26,4)-.05*np.abs(noise(r,H,W,3,3,1)),.6,1.3)
        # snow lying on the letters
        up=np.clip(L-np.vstack([np.zeros((2,W),np.float32),L[:-2]]),0,1)*(L>.4);flat=cv2.blur(up,(17,3))*3;flat=np.clip(flat-.35,0,1)
        top=(up>.3)&(flat>.05);nn=np.clip(1+.45*noise(r,1,W,34,1,3)[0],.3,1.9);s.cap=[]
        for g in np.linspace(0,1,9):
            c=np.zeros((H,W),np.float32);ys,xs=np.nonzero(top);th=(flat[ys,xs]*6*nn[xs]*g)
            for i in range(20):
                m=np.clip(th-i,0,1);np.maximum.at(c,(np.maximum(ys-i,0),xs),m);np.maximum.at(c,(np.minimum(ys+1,H-1),xs),m*(i==0))
            s.cap.append(np.clip(B(c,1.5)*1.55-.18,0,1))
        s.capn=np.clip(.75+.25*noise(r,H,W,4,3,2),.3,1.3)
        # shadows the letters cast through the mist, away from the hyphen
        R=1500;A=2400;s.pol=(A,R);pm=cv2.warpPolar(np.clip(L,0,1),(R,A),(s.hx,s.hy),R,cv2.WARP_POLAR_LINEAR)
        cu=np.cumsum(pm,1);cu=cu*.055;tr=np.exp(-cu);tr=np.vstack([tr[-60:],tr,tr[:60]]);tr=B(tr,2.0,3.2)[60:-60]
        s.ray=cv2.warpPolar(tr,(W,H),(s.hx,s.hy),R,cv2.WARP_POLAR_LINEAR|cv2.WARP_INVERSE_MAP);s.ray=B(s.ray,1.6)
        s.near=1/(1+(s.D/34)**2)*.55+1/(1+(s.D/150)**2.1)*.17+np.exp(-(s.D/520)**1.35)*.050
        s.mist=[noise(r,H,W+900,420,190,5),noise(r,H,W+900,260,120,5)]
        # ground: trodden snow, wet asphalt showing through, squeezed by perspective
        g=np.maximum(yy-s.Y0,0)+6;px,pz=(xx-W/2)/g*60,5200/g;n1=noise(r,1400,1400,120,120,6);n2=noise(r,1400,1400,26,26,5)
        smp=lambda n,a,b:cv2.remap(n,((px*a+700)%1400).astype(np.float32),((pz*b+300)%1400).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        a=smp(n1,2.2,9);b=smp(n2,2.6,9);fade=np.clip((yy-s.Y0)/130,0,1);
        tr=sum(np.exp(-(np.abs(px-c+3*a)/w)**4) for c,w in((-60,8),(-22,8),(20,7),(56,8),(-34,4)));s.snowg=ss(-.2,.7,.62+.42*a+.30*b-1.15*tr*(1+.25*b))*(.35+.65*np.clip((yy-s.Y0)/60,0,1));s.grit=np.clip(1+.26*smp(n2,21,90)+.16*smp(n2,9,40)*np.clip((yy-s.Y0)/60,0,1),.15,2.2);s.snowt=np.clip(1+(.34*b+.10*smp(n2,7,20))*fade,.2,2);s.gm=(yy>=s.Y0).astype(np.float32)
        s.rx=(smp(n2,4,26)*3.2+smp(n2,9,50)*2)*np.clip((yy-s.Y0)/90,.05,1.6);s.ry=smp(n1,3,22)*10*np.clip((yy-s.Y0)/110,0,1.5)
        # far lamps, out of focus
        q=np.random.default_rng(77);s.lamps=[]
        for side in(-1,1):
            for i in range(13):
                z=1.0+i*.82+q.uniform(-.12,.12)+.75;warm=q.random()
                s.lamps.append((side*(1150+q.uniform(-40,60)),-430+q.uniform(-20,20),z,(1,.46,.13),1.0))
                if warm<.75:s.lamps.append((side*(1400+q.uniform(-160,260)),-150+q.uniform(-70,90),z*1.06,[(1,.74,.42),(.95,.20,.12),(.55,.70,1),(1,.62,.28),(1,.80,.55)][q.integers(5)],q.uniform(.25,.65)))
        s.lamps+=[(-120,-330,9.2,(.12,1,.42),.9),(250,-330,8.0,(.12,1,.42),.8),(-60,-62,12.5,(1,.10,.05),1.4),(-15,-62,12.5,(1,.10,.05),1.4)]
        # snow
        q=np.random.default_rng(5);n=2600;s.sn=dict(x=q.uniform(-1.3,1.3,n),y=q.uniform(0,1,n),z=1/q.uniform(1/7.5,1/.42,n)**1.0,p=q.uniform(0,6.28,n),v=q.uniform(.75,1.3,n),r=q.uniform(.6,1.35,n))
    def back(s,t):
        o=np.zeros((H,W,3),np.float32);o+=np.array([.0030,.0046,.0085],np.float32)*(1.15-.55*np.abs(s.yy-s.Y0)/600)[...,None]
        cam=t*.11;h2=np.zeros((H//2,W//2,3),np.float32)
        for X,Y,z,c,a in s.lamps:
            z=z-cam
            if z<.35:continue
            x,y=(W/2+20+X/z*.92)/2,(s.Y0-26+Y/z*.92)/2;r=6.5+13*min(1,1.9/z);fog=np.exp(-z*.085)
            if x<-60 or x>W/2+60:continue
            x0,x1,y0,y1=[int(v) for v in(max(0,x-r-3),min(W//2,x+r+4),max(0,y-r-3),min(H//2,y+r+4))]
            if x1<=x0 or y1<=y0:continue
            yy,xx=np.mgrid[y0:y1,x0:x1];d=np.hypot(xx-x,yy-y);m=np.clip((r-d)/2.4+.5,0,1)*(.70+.40*np.minimum(d/r,1)**4)      # disc, a little brighter at the rim, as a real lens gives
            tw=1+.05*np.sin(t*9+X);h2[y0:y1,x0:x1]+=(m*a*fog*.062*tw)[...,None]*np.array(c,np.float32)
        h2=h2+B(h2,30)*.8;return o+cv2.resize(h2,(W,H),interpolation=cv2.INTER_LINEAR)
    def frame(s,i):
        t=i/FPS;rng=np.random.default_rng(9000+i)
        hy=ss(.55,1.25,t)*(1-.35*np.exp(-((t-.80)/.045)**2)-.18*np.exp(-((t-.97)/.03)**2))*(1-ss(4.95,5.52,t));dk=np.float32(1-ss(4.3,5.1,t))          # hyphen: catches, steadies
        front=np.clip((t-.95)/1.75,0,1);front=1150*(1-(1-front)**2.2);on=ss(0,1,(front-s.D)/210+.0)
        ofr=ss(3.95,4.95,t)*1250;off=1-ss(0,1,(s.D-(1130-ofr))/260);lit=on*off*(1 if t>.9 else 0)
        master=ss(0,.75,t)*(1-ss(5.45,5.70,t));warm=np.array([1.0,.66,.36],np.float32);cream=np.array([1.0,.86,.68],np.float32);cool=np.array([.56,.72,1.0],np.float32)
        m=.78+.30*np.roll(s.mist[0],int(-t*26),1)[:,300:300+W]+.20*np.roll(s.mist[1],int(t*17),1)[:,300:300+W];m=np.clip(m,.15,2.2)
        up=s.back(t)*dk;glow=s.near*m*hy
        body=ss(.95,2.3,t)*(1-ss(4.1,5.0,t))
        beam=glow*(1-body+body*(.22+.95*s.ray))
        img=up+beam[...,None]*(warm*(.26+.74*np.exp(-s.D/230))[...,None]+cool*(.22*(1-np.exp(-s.D/330)))[...,None])*1.25
        L=s.L[...,None];kx=np.exp(-s.D/330)[...,None];col=cream*(.55+.45*kx)+cool*.42*(1-kx)
        face=(s.lam*1.9*lit*hy**.5*s.tex)[...,None]*col+dk*(s.amb*s.tex*(.010*ss(.2,1.6,t)+.052*lit))[...,None]*cool
        img=img*(1-L)+face*L
        g=ss(.3,4.0,t)*8;a=int(min(7,g));cap=s.cap[a]*(1-(g-a))+s.cap[a+1]*(g-a);cl=(.022*dk*ss(.2,1.6,t)+.78*lit*hy**.5/(1+(s.D/620)**1.6))*s.capn
        img=img*(1-cap[...,None])+(cl[...,None]*(col*.55+cool*.45)*1.1)*cap[...,None]
        hyp=(s.hyph*hy*7.5)[...,None]*np.array([1,.80,.55],np.float32)
        # wet road: mirror of the upper half, broken by ripples and by snow
        mx=(s.xx+s.rx).astype(np.float32);my=np.clip(2*s.Y0-1-s.yy+s.ry-np.abs(s.rx)*.6,0,s.Y0-1).astype(np.float32)
        src=img+hyp;r1=cv2.remap(B(src,1.0,7),mx,my,cv2.INTER_LINEAR);r2=cv2.remap(B(src,5,34),mx,my,cv2.INTER_LINEAR);k=np.clip((s.yy-s.Y0)/190,0,1)[...,None]
        ref=s.grit[...,None]*(r1*(1-k)+r2*k)*(.70-.30*np.clip((s.yy-s.Y0)/420,0,1))[...,None]
        dd=np.hypot((s.xx-s.hx)*.62,(s.yy-s.Y0)*1.9+16);pool=hy*(.30/(1+(dd/70)**1.7)+.030*np.exp(-dd/420))*(.55+.45*s.ray)
        sn=s.snowt[...,None]*(pool[...,None]*(warm*.7+cool*.3)*1.25+dk*np.array([.0085,.0125,.0205],np.float32)*(.6+.4*k)+(.014*lit*np.exp(-(s.yy-s.Y0)/120))[...,None]*cream)
        q=(s.snowg*.92)[...,None];gr=ref*(1-q)+sn*q+ref*q*.10
        mm=s.gm*np.clip((s.yy-s.Y0+1)/7,0,1);img=np.where(s.gm[...,None]>0,src[s.Y0-8:s.Y0-7]*(1-mm[...,None])*(1-0*k)+gr*mm[...,None],img)
        z=1+.030*ss(-.6,6.2,t)*1.0+.0;M=np.array([[z,0,W/2*(1-z)],[0,z,(s.Y0-60)*(1-z)]],np.float32);img=cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)+cv2.warpAffine(hyp,M,(W,H),flags=cv2.INTER_LINEAR)      # the hyphen apart: cubic would ring around it
        img+=s.snow(t,hy,lit)
        # lens: bloom, a faint horizontal streak, vignette
        hi=cv2.resize(np.minimum(img,6),(W//2,H//2),interpolation=cv2.INTER_AREA);bl=B(hi,3)*.045+B(hi,14)*.035+B(hi,60)*.030;st=B(np.maximum(hi-1.2,0),70,1.2)*.10*np.array([1,.7,.5],np.float32)
        img=img*.93+cv2.resize(bl+st,(W,H),interpolation=cv2.INTER_LINEAR)
        img*=(1-.34*((s.xx-W/2)**2/(W/2)**2*.62+(s.yy-H/2)**2/(H/2)**2*.38))[...,None]*master*1.12
        return grade(img,rng)
    def snow(s,t,hy,lit):
        S=s.sn;o=np.zeros((H,W,3),np.float32);far=np.zeros((H,W),np.float32);T0=t+3
        def pos(T):
            z=S['z'];x=S['x']+(.045*T+.022*np.sin(T*1.1*S['v']+S['p']))*1.0/1.0;y=(S['y']+T*.115*S['v']/1.6)%1.0
            X=W/2+((x+1.3)%2.6-1.3)*W*.78/z*1.35;Y=-60+(y*2.6-.80)*H*.9/z+(s.Y0-60)*(1-1/z)*.9;return X,Y,z
        X0,Y0,z=pos(T0-.5/FPS*.55);X1,Y1,_=pos(T0+.5/FPS*.55);ok=(np.abs(Y1-Y0)<80)&(X0>-90)&(X0<W+90)&(Y0>-90)&(Y0<H+90)&(np.abs(X1-X0)<80)
        warm=np.array([1,.74,.46],np.float32);cool=np.array([.55,.70,1.],np.float32)
        for j in np.nonzero(ok)[0]:
            zz=z[j];foc=abs(1/zz-1/2.6);r=max(.75,2.3*S['r'][j]/zz*1.1)+foc*17;x,y=(X0[j]+X1[j])/2,(Y0[j]+Y1[j])/2;sx,sy=(X1[j]-X0[j]),(Y1[j]-Y0[j]);R=r+abs(sy)/2+2.5
            x0,x1,y0,y1=int(max(0,x-R)),int(min(W,x+R+1)),int(max(0,y-R)),int(min(H,y+R+1))
            if x1<=x0 or y1<=y0 or (zz>2.6 and y>s.Y0+190/zz*2):continue
            d=np.hypot(x-s.hx,y-s.hy);E=hy*(.95/(1+(d/95)**1.8)+.055*np.exp(-d/650));e=2.3*S['r'][j]/zz*1.1;amp=min(1,(e*e+.45)/(r*r))*1.5
            yy,xx=np.mgrid[y0:y1,x0:x1];px,py=xx-x,yy-y;l2=sx*sx+sy*sy+1e-6;u=np.clip((px*sx+py*sy)/l2,-.5,.5);dd=np.hypot(px-u*sx,py-u*sy)
            soft=.8+r*.10;m=np.clip((r-dd)/soft+.5,0,1);c=(warm*E*1.7+cool*.042)*amp*(r/(r+np.sqrt(l2)*.5));o[y0:y1,x0:x1]+=m[...,None]*c
        return o
def title(out,still=None):
    s=Title()
    if still is not None:
        cv2.imwrite(out,s.frame(still)[...,::-1]);return
    # threads: numpy/opencv release the lock, 3 workers keep memory small
    from concurrent.futures import ThreadPoolExecutor
    cv2.setNumThreads(1);p=writer(out,18)
    with ThreadPoolExecutor(int(os.environ.get('WORKERS','3'))) as ex:
        n=6
        for a in range(0,s.N,n):
            for f in ex.map(s.frame,range(a,min(s.N,a+n))):p.stdin.write(f.tobytes())
            print(a,end=' ',flush=True)
    close(p,out)
# ================================================================ credits
# Plain columns on the same night: snow still falling, thinly, behind the names.  The hyphen is lit at the start and is again the last thing to go out.
GREY,CREAM=(150,160,178),(236,228,212)
class Face:
    """one face with fallbacks, so that no name shows an empty box"""
    def __init__(s,px,first='NotoSerifSC-Regular.otf'):
        s.f=[]
        for n in(first,'NotoSansSC-Regular.otf','/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
            q=n if n[0]=='/' else os.path.join(FONTS,n)
            if os.path.exists(q):f=ImageFont.truetype(q,px);s.f.append((f,bytes(f.getmask('\uffff')),{}))
    def pick(s,c):
        for f,no,m in s.f:
            if c not in m:m[c]=c.isspace() or bytes(f.getmask(c))!=no
            if m[c]:return f
    def runs(s,t):
        o=[]
        for c in t:
            if ord(c)>0xffff or 0xfe00<=ord(c)<=0xfe0f:continue      # emoji
            f=s.pick(c)
            if f is None:print('no glyph for',repr(c),'in',t);continue
            if o and o[-1][0] is f:o[-1][1]+=c
            else:o.append([f,c])
        return o
    def width(s,t,sp=0):return sum(f.getlength(x) for f,x in s.runs(t))+sp*max(0,len(t)-1)
    def draw(s,d,x,y,t,fill,sp=0):
        for f,q in s.runs(t):
            if sp:
                for c in q:d.text((x,y),c,font=f,fill=fill,anchor='ls');x+=f.getlength(c)+sp
            else:d.text((x,y),q,font=f,fill=fill,anchor='ls');x+=f.getlength(q)
    def center(s,d,y,t,fill,sp=0):s.draw(d,(W-s.width(t,sp))/2,y,t,fill,sp)
def fold(F,t,w):
    o=[];c=''
    for q in re.findall(r'[\u2e80-\uffff]|[^\s\u2e80-\uffff]+\s*|\s+',t):
        while F.width(q)>w:
            k=next(i for i in range(len(q),0,-1) if F.width(c+q[:i])<=w or i==1);o.append(c+q[:k]);c='';q=q[k:]
        if F.width(c+q.rstrip())>w:o.append(c);c=q
        else:c+=q
    return [x.strip() for x in o+[c] if x.strip()]
def small_caps(d,cx,y,px,fill):
    """the film title as on the title card; returns the middle of the hyphen"""
    big,small=cormorant(px,540),cormorant(int(px*.76),640);T=[(c,i in(0,4)) for i,c in enumerate('THE UNDER-GROUND')];ad=lambda c,b:px*.27 if c==' ' else px*.52 if c=='-' else (big if b else small).getlength(c)+px*.045
    x=cx-sum(ad(*q) for q in T)/2;hy=None
    for c,b in T:
        if c=='-':hy=(x+px*.24,y-px*.255)
        elif c!=' ':d.text((x,y),c,font=big if b else small,fill=fill,anchor='ls')
        x+=ad(c,b)
    return hy
def credits(out,still=None):
    J=json.load(open(os.path.join(C,'cards','credits.json'),encoding='utf-8'));im=Image.new('RGB',(W,24000));d=ImageDraw.Draw(im)
    h=small_caps(d,W/2,505,104,CREAM);Face(34).center(d,610,'根据小说《The Under-ground》第六章改编',(205,205,205),5)
    def section(y,head,sub,works,cols,gap,x0,pa,pt):
        """names in columns, as short as they can be with the order kept"""
        Face(34).center(d,y,head,CREAM,5);y+=52;Face(22).center(d,y,sub,GREY,1.5);y+=110;A,T=Face(pa),Face(pt);la,lt,sp_=round(pa*1.4),round(pt*1.4),round(pa*.76);cw=(W-2*x0-gap*(cols-1))/cols
        blocks=[[(l,A,CREAM,la) for l in fold(A,' '.join(w['author'].split()),cw)]+[(l,T,GREY,lt) for l in fold(T,'　'.join(' '.join(t.split()) for t in w['titles']),cw)] for w in works]
        hh=[sum(q[3] for q in b)+sp_ for b in blocks];lo,hi=max(hh)-1,sum(hh)
        def split(m):
            o=[[]];z=0
            for b,k in zip(blocks,hh):
                if z+k>m:o.append([]);z=0
                o[-1].append(b);z+=k
            return o
        while hi-lo>1:
            m=(lo+hi)//2
            if len(split(m))<=cols:hi=m
            else:lo=m
        for c,col in enumerate(split(hi)):
            yy=y
            for b in col:
                for l,F,f,k in b:F.draw(d,x0+c*(cw+gap),yy,l,f);yy+=k
                yy+=sp_
        return y+hi+110
    lic='许可 CC BY 4.0、3.0　creativecommons.org/licenses/by/4.0　';y=section(1290,'片中使用并改动了以下作者的作品',lic+'经 Sketchfab、Objaverse 取得',J['works'],3,64,170,25,20)
    if J.get('sounds'):y=section(y+40,'片中的声音取自以下作者的录音，有剪裁和处理',lic+'经 Freesound 等取得',J['sounds'],4,48,130,23,18)
    y+=20;F=Face(26)
    for t in J['thanks']:
        a,_,b=t.partition('　');F.draw(d,W/2-28-F.width(a)-90,y,a,GREY);F.draw(d,W/2+28-90,y,b,CREAM);y+=50
    y+=90
    for l in [x+'。' for x in J['note'].split('。') if x]:F.center(d,y,l,(200,200,200),2);y+=52
    end=y+560;h2=small_caps(d,W/2,end,84,CREAM);L=(np.asarray(im.crop((0,0,W,end+700))).astype(np.float32)/255)**2.2;total=end-560      # the last title stops in the middle
    hold,tail,ramp=int(3.4*FPS),int(4.2*FPS),30;spd=next(v for v in(3,4,5,6) if hold+tail+ramp+total/v<=45*FPS or v==6);pos=[0]*hold;v=0.;p=0.
    while total-p>.5:      # ease in and out, whole pixels in between so the letters stay sharp
        v=min(v+spd/ramp,spd,max(.25,spd*np.sqrt(min(1,(total-p)/(spd*ramp*.62)))));p=min(total,p+v);p=p if v<spd-1e-6 else round(p);pos.append(p)
    pos+=[total]*tail;N=len(pos);print(f'{len(J["works"])}+{len(J.get("sounds",[]))} authors, strip {end} px, {spd*FPS} px/s, {N/FPS:.1f} s')
    r=np.random.default_rng(31);n=230;S=dict(x=r.uniform(0,W,n),y=r.uniform(0,H,n),z=r.uniform(.25,1,n)**1.5,p=r.uniform(0,6.28,n));yy,xx=np.mgrid[:H,:W].astype(np.float32);base=(np.array([.0016,.0025,.0046],np.float32)*(.5+.9*np.exp(-((xx-W/2)/900)**2-((yy-H*.62)/420)**2))[...,None])
    def glow(im,hx,hy,k,ln):
        a,b=int(max(0,hy-300)),int(min(H,hy+300))
        if k<=0 or b<=a:return
        D=np.hypot(np.maximum(np.abs(xx[a:b]-hx)-ln/2,0),yy[a:b]-hy);im[a:b]+=(np.clip(2.1-D,0,1)*1.6+(.20/(1+(D/9)**2)+.030/(1+(D/70)**2))*np.clip((300-D)/200,0,1))[...,None]*np.array([1,.72,.42],np.float32)*k
    def fr(i):
        t=i/FPS;im=base.copy()
        for x,y,z,p in zip(S['x'],S['y'],S['z'],S['p']):
            rr=1.1+5.5*z*z;X=(x+14*np.sin(t*.7+p)+t*16*z)%(W+40)-20;Y=(y+t*(34+70*z))%(H+40)-20;a,b,c,e=int(max(0,Y-rr-2)),int(min(H,Y+rr+3)),int(max(0,X-rr-2)),int(min(W,X+rr+3))
            if a<b and c<e:im[a:b,c:e]+=(np.clip((rr-np.hypot(xx[a:b,c:e]-X,yy[a:b,c:e]-Y))/(1+rr*.35)+.4,0,1)*(.034 if rr<2.4 else .0105))[...,None]*np.array([.7,.82,1],np.float32)
        o=pos[i];k=int(o);q=np.float32(o-k);s=L[k:k+H]*(1-q)+L[k+1:k+H+1]*q if q else L[k:k+H]
        fin=1-ss(N-2.3*FPS,N-1.3*FPS,i);edge=np.clip(np.minimum(yy[:,:1]/90,(H-yy[:,:1])/90),0,1)[...,None]
        im+=s*edge*np.float32(ss(6,34,i)*fin)
        glow(im,h[0],h[1]-o,ss(2,22,i),104*.36);glow(im,h2[0],h2[1]-o,ss(N-tail-60,N-tail+10,i)*(1-ss(N-1.25*FPS,N-.35*FPS,i)),84*.36)
        im*=np.float32(ss(0,12,i)*(1-ss(N-14,N-1,i)));g=np.random.default_rng(i).standard_normal((H,W,1),dtype=np.float32)*.002
        return (np.clip(np.clip(im,0,1)**(1/2.2)+g,0,1)*65535+.5).astype(np.uint16)
    if still is not None:cv2.imwrite(out,fr(still if still>=0 else N+still)[...,::-1]);return
    from concurrent.futures import ThreadPoolExecutor
    cv2.setNumThreads(1);w=writer(out,20)
    with ThreadPoolExecutor(int(os.environ.get('WORKERS','3'))) as ex:
        for a in range(0,N,6):
            for f in ex.map(fr,range(a,min(N,a+6))):w.stdin.write(f.tobytes())
    close(w,out)
if __name__=='__main__':
    a=sys.argv[1:]
    if not a or a[0] not in('title','credits'):sys.exit(__doc__)
    os.makedirs(os.path.join(C,'cards'),exist_ok=True);out=os.path.join(C,'cards',a[0]+'.mp4');fn=globals()[a[0]]
    if '--still' in a:i=a.index('--still');fn(a[i+2],int(a[i+1]))
    else:fn(out)
