#!/usr/bin/env python3
"""render script"""
import os,sys,math,random,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from scipy import ndimage as ND
H=os.path.dirname(os.path.abspath(__file__)); FN=os.path.join(H,'..','..','..','fonts')
F=lambda n,s: ImageFont.truetype(os.path.join(FN,n),int(s))
KAI,XING,CAO,MA,SANS,BOLD,SONG='LXGWWenKaiTC-Regular.ttf','ZhiMangXing-Regular.ttf','LiuJianMaoCao-Regular.ttf','MaShanZheng-Regular.ttf','NotoSansSC-Regular.otf','NotoSansSC-Bold.otf','NotoSerifSC-Regular.otf'
def nz(w,h,s,seed,oct=4):
    """render script"""
    r=np.random.default_rng(seed); a=np.zeros((h,w),np.float32); amp=1.; t=0
    for o in range(oct):
        q=max(2.,s/2**o); n=r.random((int(h/q)+3,int(w/q)+3)).astype(np.float32); im=np.asarray(Image.fromarray(n).resize((int(n.shape[1]*q),int(n.shape[0]*q)),Image.BICUBIC))[:h,:w]; a+=amp*im; t+=amp; amp*=.5
    return np.clip(a/t,0,1)
def thin(b):
    """render script"""
    b=np.pad(b,1).astype(np.uint8); ys,xs=np.nonzero(b)
    if not len(ys): return b[1:-1,1:-1]
    y0,y1,x0,x1=ys.min()-1,ys.max()+2,xs.min()-1,xs.max()+2; c=b[y0:y1,x0:x1].copy()
    for _ in range(40):
        n0=c.sum()
        for st in(0,1):
            p=np.pad(c,1); N=[p[:-2,1:-1],p[:-2,2:],p[1:-1,2:],p[2:,2:],p[2:,1:-1],p[2:,:-2],p[1:-1,:-2],p[:-2,:-2]]; B=sum(n.astype(int) for n in N); T=sum(((N[i]==0)&(N[(i+1)%8]==1)).astype(int) for i in range(8)); a,e,o,w=N[0],N[2],N[4],N[6]
            k=(a*e*o==0)&(e*o*w==0) if st==0 else (a*e*w==0)&(a*o*w==0); c[(c==1)&(B>=2)&(B<=6)&(T==1)&k]=0
        if c.sum()==n0: break
    b[:]=0; b[y0:y1,x0:x1]=c; return b[1:-1,1:-1]
class Sheet:
    def __init__(s,mmw,mmh,base,seed):
        s.w,s.h=int(mmw*10),int(mmh*10); s.seed=seed; s.r=random.Random(seed); s.base=np.array(base,np.float32); s.pr=Image.new('RGB',(s.w,s.h),(255,255,255)); s.ink=Image.new('L',(s.w,s.h),0); s.inkc=(26,38,120); s.stamp=Image.new('L',(s.w,s.h),0)
    def print(s,x,y,t,size,col=(40,40,46),fn=SANS,anchor='la'): ImageDraw.Draw(s.pr).text((x*10,y*10),t,font=F(fn,size*10),fill=col,anchor=anchor)
    def line(s,x0,y0,x1,y1,col,w=2): ImageDraw.Draw(s.pr).line([x0*10,y0*10,x1*10,y1*10],fill=col,width=w)
    def hand(s,x,y,t,size,fn=XING,slope=0,tight=.92,jit=1.):
        """render script"""
        px,py=x*10,y*10; r=s.r; wob=r.uniform(0,6)
        for i,c in enumerate(t):
            z=size*10*r.uniform(1-.09*jit,1+.09*jit); f=F(fn,z); L=int(z*2); g=Image.new('L',(L,L),0); ImageDraw.Draw(g).text((L/2,L/2),c,font=f,fill=255,anchor='mm'); g=g.rotate(r.gauss(-1,3.2*jit),Image.BICUBIC)
            adv=f.getlength(c)*tight*r.uniform(1-.05*jit,1+.06*jit); ox=int(px+adv/2-L/2); oy=int(py+size*5+slope*(px-x*10)+math.sin(i*.8+wob)*size*.35*jit+r.gauss(0,size*.22*jit)-L/2)
            s.ink.paste(ImageChops.lighter(s.ink.crop((ox,oy,ox+L,oy+L)),g),(ox,oy)); px+=adv
        return px/10
    def scrawl(s,pts,w=5): ImageDraw.Draw(s.ink).line([(a*10,b*10) for a,b in pts],fill=255,width=w,joint='curve')
    def thumb(s,x,y,seed,a=235):
        """render script"""
        n=260; Y,X=np.mgrid[0:n,0:n]/n-.5; w=nz(n,n,90,seed); d=np.sqrt((X*1.45)**2+(Y+.10+.05*w)**2); rd=np.sin(d*165+8*w+3*np.sin(X*5)); m=(rd>-.35)*(np.sqrt((X/.34)**2+(Y/.46)**2)<1+.12*(w-.5)); m=m*np.clip(1.5*nz(n,n,60,seed+1)+.15,0,1)*np.clip(1.15-X*.8,0,1); g=Image.fromarray((np.clip(m,0,1)*a).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)).rotate(s.r.uniform(-25,25)); b=(int(x*10),int(y*10)); s.stamp.paste(ImageChops.lighter(s.stamp.crop((*b,b[0]+n,b[1]+n)),g),b)
    def seal(s,x,y,lines,rad=17,ring='',seed=1):
        n=int(rad*20); g=Image.new('L',(n,n),0); d=ImageDraw.Draw(g); d.ellipse([4,4,n-5,n-5],outline=255,width=9)
        for i,c in enumerate(ring):
            a=math.radians(-205+230*i/max(1,len(ring)-1)); q=Image.new('L',(60,60),0); ImageDraw.Draw(q).text((30,30),c,font=F(BOLD,34),fill=255,anchor='mm'); q=q.rotate(-math.degrees(a)-90,Image.BICUBIC); cx,cy=n/2+math.cos(a)*n*.385,n/2+math.sin(a)*n*.385; g.paste(ImageChops.lighter(g.crop((int(cx-30),int(cy-30),int(cx+30),int(cy+30))),q),(int(cx-30),int(cy-30)))
        for i,t in enumerate(lines): d.text((n/2,n*(.5+.15*i)),t,font=F(BOLD,n*.095),fill=235,anchor='mm')
        k=np.asarray(g,np.float32)*np.clip(nz(n,n,50,seed)*2.1-.35,0,1); g=Image.fromarray(k.astype(np.uint8)).rotate(s.r.uniform(-14,14),Image.BICUBIC); b=(int(x*10),int(y*10)); s.stamp.paste(ImageChops.lighter(s.stamp.crop((*b,b[0]+n,b[1]+n)),g),b)
    def finish(s,k,folds=(),sweat=(),press=1.,photo=None,pen=2.35):
        """render script"""
        w,h,sd=s.w,s.h,s.seed; Y,X=np.mgrid[0:h,0:w].astype(np.float32)
        if photo is not None: s.pr=ImageChops.multiply(s.pr,photo)
        raw=np.asarray(s.ink,np.float32)/255; sk=thin(raw>.5); d=ND.distance_transform_edt(1-sk); th=pen*(.72+.55*nz(w,h,90,sd+21,4)); ink=np.clip(th-d+.6,0,1)*.93+.07*np.clip(raw,0,1)*(d<th+1.5)

        sw=np.zeros((h,w),np.float32)
        for a,b,c in sweat:
            d=np.sqrt((X/10-a)**2+((Y/10-b)*1.2)**2)/c+.7*(nz(w,h,c*7,sd+int(a))-.5); sw=np.maximum(sw,np.clip((1-d)*5,0,1));
        bl=ND.gaussian_filter(ink,9); wet=np.clip(sw*.85,0,1); ink2=ink*(1-.45*wet)+bl*wet*1.1
        pr=nz(w,h,140,sd+5,5); st=nz(w,h,7,sd+6,2); ink2*=np.clip(.62+.75*pr-.22*(st>.70),.35,1.05)
        ed=np.minimum(np.minimum(X,w-X),np.minimum(Y,h-Y)); warm=np.exp(-ed/34)*(1.5*np.clip(nz(w,h,160,sd+9)-.35,0,1))
        fib=ND.gaussian_filter(np.random.default_rng(sd).normal(0,1,(h,w)).astype(np.float32),1.1)*2.6; cl=nz(w,h,260,sd+2,5)-.5
        P=s.base*(1+.075*cl[...,None])*(1+.013*fib[...,None]); P=P*(1-warm[...,None]*np.array([.10,.15,.24])); grime=np.clip(nz(w,h,320,sd+3,6)-.60,0,1)*1.1; P=P*(1-grime[...,None]*np.array([.22,.27,.33]))
        P=P*(1-sw[...,None]*np.array([.055,.065,.085])); rim=np.clip(sw*(1-sw)*4,0,1)*(cl*.5+.5); P=P*(1-rim[...,None]*np.array([.06,.10,.17]))
        A=P*(np.asarray(s.pr,np.float32)/255); ic=np.array(s.inkc,np.float32); a=np.clip(ink2,0,1)[...,None]*.93; A=A*(1-a)+ic*a
        sta=np.asarray(s.stamp,np.float32)[...,None]/255*.86; A=A*(1-sta)+A*sta*np.array([.88,.13,.11])+sta*np.array([22,2,2])

        ht=-ND.gaussian_filter(ink*(.6+.7*pr),1.6)*46*press+ND.gaussian_filter(ink,6)*9*press+fib*2.0+(nz(w,h,420,sd+11,4)-.5)*26+sw*(nz(w,h,45,sd+12,3)-.5)*60
        cr=np.zeros((h,w),np.float32)
        for ax,p,dp in folds:
            u=(Y if ax=='h' else X); L=(h if ax=='h' else w); v=(X if ax=='h' else Y); d=u-p*L-6*(nz(w,h,500,sd+int(p*99),3)-.5)-.004*(v-v.max()/2)*math.sin(p*40)
            g=np.exp(-(d/4.)**2)*(.35+1.1*nz(w,h,40,sd+13,3)); cr=np.maximum(cr,g*abs(dp)); ht+=dp*70*np.exp(-np.abs(d)/22)*np.sign(dp)*np.sign(dp)
        r=np.random.default_rng(sd+77)
        for _ in range(26):
            x0,y0=r.random()*w,r.random()*h; t=r.random()*math.pi; ln=r.uniform(120,600); c,sn=math.cos(t),math.sin(t); d=(X-x0)*sn-(Y-y0)*c; al=(X-x0)*c+(Y-y0)*sn; m=np.exp(-(np.abs(al)/ln)**3); q=r.uniform(-1,1); ht+=q*20*m*np.exp(-np.abs(d)/16); cr=np.maximum(cr,.26*abs(q)*m*np.exp(-(d/2.4)**2))
        dirt=np.clip(cr,0,1)[...,None]; A=A*(1-dirt*.30)+np.array([238,234,224])*dirt*.30*(1-grime[...,None]*2).clip(0,1); A=A*(1-(np.clip(cr-.55,0,1)*.9)[...,None]*np.array([.35,.40,.45]))
        A=np.clip(A,0,255); Image.fromarray(A.astype(np.uint8)).save(os.path.join(H,f'debt_{k}.jpg'),quality=90,subsampling=0); Image.fromarray(np.clip(128+ht,0,255).astype(np.uint8)).save(os.path.join(H,f'debt_{k}_h.jpg'),quality=90); print(k,w,h)
BLUE,BLACK,NAVY=(28,44,142),(24,24,30),(20,30,92)
def d0():
    s=Sheet(148,210,(243,239,226),3000); s.inkc=BLUE; red=(206,92,84); s.line(12,24,136,24,red,4); s.line(12,25,136,25,red,2)
    for i in range(18): s.line(12,35+i*9.6,136,35+i*9.6,(222,140,132),2)
    s.print(74,14,'信　　笺',5,red,SONG,'mm'); s.hand(56,27,'借　条',15,XING); L=['今借到林国强人民币','叁拾万元整','（￥300,000.00）用于','周转，2026年12月31日','前一次还清。利息照行','里的算。口说无凭，','立此为据。']
    for i,t in enumerate(L): s.hand(26 if i==0 else 15,54+i*13.4,t,12.6 if i!=2 else 12.8,XING,-.012)
    s.hand(48,156,'借款人：',12,XING,-.02); s.hand(86,155,'陈建平',14,CAO,-.03); s.hand(52,174,'2026年6月8日',10.5,XING,-.02); s.thumb(101,150,31); s.finish(0,[('h',.34,1),('h',.67,-.9),('v',.5,.8)],[(122,60,20),(30,196,15)])
def d1():
    s=Sheet(148,196,(236,236,228),3100); s.inkc=BLACK; g=(128,176,150)
    for i in range(12):
        y=14+i*14.6
        for q in(0,10.6): s.line(8,y+q,140,y+q,g,2)
        for j in range(13): s.line(8+j*11,y,8+j*11,y+10.6,g,2)
    s.hand(58,13,'借条',16,CAO); L=['　借到堂叔陈依土','人民币 450000 元','（肆拾伍万元整）','盖楼封顶用。','说好两年还，','先还利息。']
    for i,t in enumerate(L): s.hand(12,40+i*18.5,t,15.5,CAO,.018,.95,1.3)
    s.hand(66,154,'陈建平',18,CAO,-.05); s.hand(58,174,'2024.11.2',11,CAO); s.thumb(112,150,41); s.scrawl([(12,74.5),(44,74),(92,75.4)],7); s.finish(1,[('h',.5,1.1),('v',.33,-.8),('v',.67,.8)],[(20,140,24)],1.25)
def slip(k,seed,bank,no,date,pay,payee,cap,num,memo,base,ink,col,seald,copy):
    s=Sheet(210,99,base,seed); s.inkc=ink; c=col; s.print(105,9,bank,6.2,c,BOLD,'mm'); s.print(105,16.5,'个人转账凭条（'+copy+'）',4.4,c,SONG,'mm'); s.print(150,12.5,'No. '+no,4,(170,44,40),SANS)
    x0,x1=10,200; ys=[24,36,48,60,74,86]
    for y in ys: s.line(x0,y,x1,y,c,3)
    for x in(x0,x1): s.line(x,ys[0],x,ys[-1],c,3)
    s.line(36,24,36,86,c,2); s.line(105,24,105,48,c,2); s.line(131,24,131,48,c,2)
    for y,a,b in((24,'付款人','收款人'),(36,'付款账号','收款账号')): s.print(23,y+6,a,3.4,c,SANS,'mm'); s.print(118,y+6,b,3.4,c,SANS,'mm')
    s.print(23,54,'金额大写',3.4,c,SANS,'mm'); s.print(23,67,'金额小写',3.4,c,SANS,'mm'); s.print(23,80,'用途/附言',3.4,c,SANS,'mm'); s.print(10,89.5,'日期 '+date,3.2,c); s.print(200,89.5,'客户签名：　　　　　　　',3.2,c,SANS,'ra')
    s.hand(40,25.6,pay,8.6,XING); s.hand(134,25.6,payee,8.6,KAI,0,.95,1.8); s.hand(39,38,'****'+str(s.r.randint(1011,9989)),7.4,KAI,0,1); s.hand(134,38,'****'+'8830',7.4,KAI,0,1); s.hand(40,49.2,cap,9.6,XING,0,1.02); s.hand(40,61,'￥'+num,11.8,KAI,-.006,1.02,.6); s.hand(40,75.4,memo,8.6,XING); s.hand(171,87.6,pay,7.6,CAO)
    s.seal(143,50,['转讫',seald],17,bank[:9],seed); return s
def d2(): slip(2,3200,'东湾渔农信用合作社','0073118','2026-12-28','陈美金','陈建平','贰拾捌万陆仟元整','286,000.00','换美金，三天到账',(238,242,246),BLUE,(52,92,136),'2026.12.28','客户联').finish(2,[('v',.33,1),('v',.66,-1)],[(178,72,18),(60,70,13)])
def d3(): slip(3,3300,'闽岬侨乡互助储蓄所','0211906','2026-12-27','郑依弟','陈建平','壹拾陆万捌仟元整','168,000.00','寄给儿子的学费',(246,214,216),NAVY,(150,62,82),'2026.12.27','回单联').finish(3,[('v',.5,1.1),('h',.5,-.7)],[(112,68,22)],.7)
def d4():
    s=Sheet(80,186,(240,238,234),3400); c=(66,62,70); s.print(40,11,'闽岬侨乡互助储蓄所',5.6,c,BOLD,'mm'); s.print(40,19,'自助终端 转账凭条',4.8,c,SANS,'mm');
    for y in(25,101,146): s.print(40,y,'- '*22,3.4,c,SANS,'mm')
    for i,(a,b) in enumerate((('交易时间','2026-12-27 16:42'),('终端号','ZD-0417'),('流水号','000846215'),('付款户名','林＊强'),('收款户名','＊建平'),('收款账号','****　　8830'),('交易类型','实时转账'),('状　　态','交易成功'))): s.print(6,30+i*8.4,a,3.9,c); s.print(74,30+i*8.4,b,3.9,c,SANS,'ra')
    s.print(6,107,'金额（人民币）',4.4,c); s.print(40,123,'500,000.00',12.4,c,BOLD,'mm'); s.print(40,137,'伍拾万元整',6.2,c,SANS,'mm'); s.print(40,153,'请妥善保管  热敏纸字迹会褪',3.2,c,SANS,'mm'); s.inkc=BLUE; s.hand(9,160,'美金没到！！',13,XING,-.05,.88); s.finish(4,[('h',.28,1),('h',.60,-1)],[(14,120,13),(66,30,11)],1.1)
def d5():
    s=Sheet(130,184,(233,226,203),3500); s.inkc=BLACK
    for i in range(19): s.line(0,20+i*8.4,130,20+i*8.4,(142,160,186),2)
    s.line(20,0,20,184,(204,120,116),3); d=ImageDraw.Draw(s.pr)
    for i in range(16): d.ellipse([30,60+i*112,90,120+i*112],fill=(96,88,76))
    s.hand(50,9,'欠　条',14,MA); L=['陈建平欠王依妹','人民币 壹拾贰万','￥120,000 元','是我卖金子的钱，','今年年底还。']
    for i,t in enumerate(L): s.hand(23,33+i*17,t,13,KAI,.01,.95,1.7)
    s.hand(46,124,'陈建平',16,CAO,-.05); s.hand(38,142,'2025年正月初九',11.5,KAI,-.01,.92,1.5); s.hand(24,160,'王依妹 收',10.5,KAI,.03,.95,2); s.thumb(94,118,51,250); s.finish(5,[('h',.5,1.2),('v',.5,-1)],[(98,64,22),(40,172,12)],1.35)

def tone(a,seed):
    """render script"""
    h,w=a.shape; r=np.random.default_rng(seed); a=ND.gaussian_filter(a,2.4)+r.normal(0,9,a.shape); a=ND.gaussian_filter(a,.8); a=(a-118)*1.42+128+18*(nz(w,h,500,seed)-.5); Y,X=np.mgrid[0:h,0:w]; dot=38*np.sin((X+Y)*.62)*np.sin((X-Y)*.62); a=np.where((a>18)&(a<236),a+dot,a); a=np.clip(a,26,250); a[r.random(a.shape)>.9994]=40; a=ND.gaussian_filter(a,.9); a*=1-.10*np.exp(-((X-w*.71)/5)**2); return np.clip(a,0,255)
def frame(s,a,x,y,seed): s.pr.paste(Image.merge('RGB',[Image.fromarray(tone(a,seed).astype(np.uint8))]*3),(int(x*10),int(y*10))); ImageDraw.Draw(s.pr).rectangle([x*10-3,y*10-3,x*10+a.shape[1]+2,y*10+a.shape[0]+2],outline=(60,60,60),width=4)
def bld(d,x,y,w,h,fl,bays,seed,lt=200):
    """render script"""
    r=random.Random(seed); d.rectangle([x,y-h,x+w,y],fill=lt); d.polygon([(x+w,y),(x+w,y-h),(x+w+w*.22,y-h*.93),(x+w+w*.22,y-h*.03)],fill=lt-70); fh=h/fl
    for i in range(int(h/9)): d.line([x,y-i*9,x+w,y-i*9],fill=lt-12)
    for f in range(fl):
        yy=y-f*fh; d.rectangle([x-8,yy-fh-5,x+w+8,yy-fh+7],fill=lt+30)
        for b in range(bays):
            bx=x+w*(b+.16)/bays; bw=w*.68/bays
            if f==0 and b==bays//2: d.rectangle([bx-6,yy-fh*.80,bx+bw+6,yy],fill=70); d.rectangle([bx,yy-fh*.74,bx+bw,yy],fill=38); d.line([bx+bw/2,yy-fh*.74,bx+bw/2,yy],fill=110,width=5); continue
            d.rectangle([bx-5,yy-fh*.76,bx+bw+5,yy-fh*.22],fill=lt+34); d.rectangle([bx,yy-fh*.72,bx+bw,yy-fh*.26],fill=r.randint(46,84)); d.line([bx+bw/2,yy-fh*.72,bx+bw/2,yy-fh*.26],fill=170,width=4); d.polygon([(bx,yy-fh*.72),(bx+bw*.4,yy-fh*.72),(bx,yy-fh*.42)],fill=130)
            if f>0:
                for q in range(9): d.line([bx+bw*q/8,yy-fh*.22,bx+bw*q/8,yy-fh*.02],fill=120,width=3)
                d.line([bx-6,yy-fh*.23,bx+bw+6,yy-fh*.23],fill=90,width=6)
def sky(w,h,hz,a,b,seed):
    g=np.zeros((h,w),np.float32); g[:hz]=np.linspace(a,b,hz)[:,None]; g[:hz]+=(nz(w,hz,300,seed)-.5)*50; g[hz:]=np.linspace(132,96,h-hz)[:,None]+(nz(w,h-hz,60,seed+1,5)-.5)*70; return Image.fromarray(np.clip(g,0,255).astype(np.uint8))
def chair(d,x,y,z,c=58):
    W=lambda q:max(3,int(q*z)); d.rectangle([x-24*z,y-52*z,x+24*z,y-45*z],fill=c+26)
    for a in(-22,22): d.line([x+a*z,y-46*z,x+a*z*1.08,y],fill=c,width=W(5)); d.line([x+a*z*.94,y-52*z,x+a*z*.92,y-112*z],fill=c,width=W(5)); d.line([x+a*z*.74,y-46*z,x+a*z*.72,y-9*z],fill=c-14,width=W(4))
    for q in(108,92,76): d.line([x-21*z,y-q*z,x+21*z,y-q*z],fill=c+8,width=W(6))
    d.line([x-22*z,y-18*z,x+22*z,y-18*z],fill=c,width=W(3)); d.ellipse([x-32*z,y-5*z,x+42*z,y+7*z],outline=None,fill=76);
def d6():
    s=Sheet(178,138,(236,236,232),3600); w,h=1560,960; im=sky(w,h,430,206,226,61); d=ImageDraw.Draw(im); bld(d,560,640,760,600,3,4,5,196); bld(d,-60,600,420,330,2,2,8,150)
    for i in range(6): chair(d,420+i*170,800+(i%2)*8,1.55)
    for i in range(5): chair(d,330+i*215,915-(i%2)*6,1.85,48)
    d.rectangle([0,h-46,w,h],fill=150); frame(s,np.asarray(im,np.float32),11,9,61); s.print(89,111,'一九九八年春节　新厝落成留念',5.6,(58,58,58),KAI,'mm'); s.inkc=(168,30,34); s.hand(14,117,'楼是拿谁的钱盖的？还我120万！',11,XING,-.012,.86); s.finish(6,[('v',.5,1.2),('h',.5,-.8)],[(150,100,18)],1.1)
def d7():
    s=Sheet(148,210,(233,233,230),3700); w,h=1240,960; im=sky(w,h,470,196,224,71); d=ImageDraw.Draw(im); d.polygon([(0,470),(0,400),(170,340),(360,396),(560,372),(760,430),(1240,452),(1240,470)],fill=132)
    d.polygon([(150,640),(210,740),(960,740),(1090,570),(940,610),(330,628)],fill=54); d.polygon([(150,640),(330,628),(940,610),(1090,570),(1086,590),(940,632),(330,648),(156,656)],fill=206); d.rectangle([360,480,600,626],fill=192); d.rectangle([340,462,622,484],fill=84)
    for i in range(4): d.rectangle([378+i*56,506,418+i*56,552],fill=50)
    d.line([760,610,760,250],fill=50,width=11); d.line([760,262,1060,574],fill=70,width=4); d.line([760,262,480,462],fill=70,width=4); d.line([760,330,930,470],fill=60,width=7); d.rectangle([420,410,520,464],fill=150); d.text((960,640),'0618',font=F(BOLD,50),fill=200,anchor='mm')
    for i in range(7): d.ellipse([270+i*96,652,316+i*96,700],outline=30,width=12)
    r=random.Random(4)
    for i in range(300): y=r.randint(745,940); x=r.randint(0,w); d.line([x,y,x+r.randint(20,120),y],fill=r.choice((84,170,190)),width=3)
    d.rectangle([0,890,w,h],fill=138); d.rectangle([80,810,128,900],fill=52); d.line([104,830,250,690],fill=60,width=6); frame(s,np.asarray(im,np.float32),12,14,71); s.print(74,117,'码头　一九九七年',6,(58,58,58),KAI,'mm'); s.inkc=BLUE
    for i,t in enumerate(('船钱是我家垫的','28万，一分没还','林依钗')): s.hand(18+i*8,128+i*20,t,16 if i<2 else 13,XING,-.02,.92,1.2)
    s.finish(7,[('h',.33,-1),('h',.66,1)],[(28,170,20),(128,40,14)],1.2)
def d8():
    s=Sheet(148,210,(237,237,231),3800); w,h=1240,1300; im=sky(w,h,900,212,232,81); d=ImageDraw.Draw(im); bld(d,-120,1000,330,520,3,2,3,140); bld(d,330,1080,560,900,4,3,9,212); bld(d,1010,1010,360,430,2,2,4,156); d.polygon([(300,180),(610,96),(920,180)],fill=120); d.rectangle([560,60,574,110],fill=60)
    for y in(300,330,352): d.line([0,y+40,w,y],fill=70,width=4)
    d.rectangle([1090,250,1112,1120],fill=62); d.polygon([(0,1300),(420,1090),(860,1090),(1240,1300)],fill=168); chair(d,250,1190,1.7); chair(d,980,1180,1.6); frame(s,np.asarray(im,np.float32),12,12,81); s.inkc=(168,30,34); s.scrawl([(76+41*math.cos(t/9-2)*(1+.0022*t),72+60*math.sin(t/9-2)*(1-.0006*t)) for t in range(0,64)],9)
    for i,t in enumerate(('这栋楼抵债！','欠我 ￥350,000')): s.hand(14,150+i*22,t,17,XING,-.02,.92,1.2)
    s.finish(8,[('h',.5,1.2),('v',.5,.8)],[(110,176,20)],1.2)
if __name__=='__main__':
    for k in (sys.argv[1:] or range(9)): globals()[f'd{k}']()
