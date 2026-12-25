"""render script"""
import os,sys,math,random
SELF=os.path.abspath(__file__) if '__file__' in globals() else ''
MAT_DIR='/opt/重/素材/bar_anisette/'
L,DEP,TH=1.6,.67,.047; YF,YB=-.335,.335; RB=TH/2
PX=2560

CUPS=[(-.662,-.128),(-.590,-.196),(-.520,-.118),(-.405,-.212),(-.352,-.152),(-.298,-.231),(-.168,-.176),(-.115,-.247),(-.040,-.158),(.040,-.226),(.128,-.150),(.312,-.216),(.372,-.176),(.612,-.226)]
BOT=[(.005,.060,.4),(.112,.128,-.9)]; TRAY=(-.232,-.012); LEDGER=(-.500,.085,.20); CARDS=(.455,-.005); COINS=(.472,-.082); DISH=(.222,-.058); HALF=(.245,.075); WHOLE=(.335,.150); TOWEL=(.655,.045)
MBOX=(-.115,-.030,.55); PACK=(-.338,.182,.62); NAP=(.281,-.210,.22); KNIFE=(.327,.078,3.62)

def textures(out):
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    rg=np.random.default_rng(1974); f32=np.float32
    FD='/home/user/vrcg/cluster/fonts/'; FD=os.path.join(os.path.dirname(SELF),'..','fonts','')
    SR='/usr/share/fonts/truetype/'
    def font(n,s):
        for p in(FD+n,SR+'dejavu/'+n,SR+'liberation/'+n):
            if os.path.exists(p):return ImageFont.truetype(p,s)
        raise SystemExit('缺字体 '+n)
    WP=[]
    def rs(a,w,h,m=Image.BICUBIC): return np.asarray(Image.fromarray(a.astype(f32),'F').resize((w,h),m))
    def noise(w,h,cx,cy=None,oct=4,g=.5):
        cy=cy or cx; o=np.zeros((h,w),f32);a=1.;t=0
        for i in range(oct):
            gw,gh=int(cx*2**i)+3,1 if h==1 else int(cy*2**i)+3
            if i and (gw>w*1.5 or gh>h*1.5):break
            o+=a*rs(rg.random((gh,gw)),w,h);t+=a;a*=g
        o/=t
        if WP and o.shape==WP[0].shape and cx<100: o=o[WP[0],WP[1]]
        return o
    def sm(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
    def blur(a,r):
        if r<.4:return a
        h,w=a.shape;k=max(1,int(r/3)); s=rs(a,max(1,w//k),max(1,h//k),Image.BOX) if k>1 else a
        for ax in(0,1):
            n=int(3*r/k)+1;x=np.arange(-n,n+1);g=np.exp(-x*x/(2*(r/k)**2));g/=g.sum();p=[(0,0),(0,0)];p[ax]=(n,n);q=np.pad(s,p,'edge');o=np.zeros_like(s)
            for i,gv in enumerate(g): o+=gv*(q[i:i+s.shape[0]] if ax==0 else q[:,i:i+s.shape[1]])
            s=o
        return rs(s,w,h) if k>1 else s
    def save(rgb,n,q=90): Image.fromarray((np.clip(rgb,0,1)*255+.5).astype(np.uint8)).save(os.path.join(out,n),quality=q,subsampling=1 if q>=90 else 2,optimize=True)
    enc=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,0,None)**(1/2.4)-.055)
    def pen(w,h,ss=1): im=Image.new('L',(w*ss,h*ss),0);return im,ImageDraw.Draw(im)

    W,H=4096,2048
    yy,xx=np.mgrid[0:H,0:W].astype(f32); X=xx/PX-L/2; Sx=yy/PX; Y=YB-(Sx-TH)
    row=lambda y:(TH+YB-y)*PX; col=lambda x:(x+L/2)*PX
    a_,b_=((noise(W,H,18,9,4)-.5)*260+(noise(W,H,120,60,3)-.5)*46 for q in(0,1)); WP+=[np.clip(yy+a_*.7,0,H-1).astype(np.int32),np.clip(xx+b_,0,W-1).astype(np.int32)]
    sap=np.asarray(Image.open(MAT_DIR+'sapele_veneer/Diffuse.jpg').convert('L').rotate(90,expand=True).resize((1280,1280),Image.LANCZOS)).astype(f32)/255
    sap=(sap-blur(np.tile(sap,(1,1)),60))/.05
    dk=Image.open(MAT_DIR+'dark_wood/Diffuse.jpg').convert('L'); dk=np.asarray(dk).astype(f32)/255
    BY=[-9,.021,.190,.352,.523,9]
    lum=np.zeros((H,W),f32); joint=np.zeros((H,W),f32); tone=np.zeros((H,W),f32)
    warp=(noise(W,H,5,3,3)-.5)*26
    for b in range(5):
        a0,a1=int(np.clip(BY[b]*PX,0,H)),int(np.clip(BY[b+1]*PX,0,H))
        if a1<=a0:continue
        ox,oy=rg.integers(0,1280),rg.integers(0,1280); r_=(yy[a0:a1]+oy+warp[a0:a1]).astype(int)%1280; c_=(xx[a0:a1]+ox).astype(int)%2560; c_=np.where(c_<1280,c_,2559-c_)
        g1=sap[r_,c_]
        oy2,ox2=rg.integers(0,1500),rg.integers(0,300); rr=((yy[a0:a1]*.62+warp[a0:a1]*1.2)+oy2)%2047; cc=(xx[a0:a1]*.40+ox2)%2047
        g2=dk[rr.astype(int),cc.astype(int)]
        lum[a0:a1]=.13*g1+(g2-.25)*1.7; tone[a0:a1]=rg.uniform(-.13,.13)
        if a0>0:
            wob=(noise(W,1,60,1,4)[0]-.5)*3; joint=np.maximum(joint,np.exp(-((yy-a0-wob[None])/ (1.1+1.2*noise(W,1,14,1,2)[0][None]))**2))
    big=noise(W,H,6,3,4); mid=noise(W,H,40,20,4); fine=noise(W,H,420,210,3); streak=noise(W,H,18,420,3)
    lum=blur(lum,.6)+tone+(big-.5)*.55+(streak-.5)*.22
    t=np.clip(.40+lum*.86,0,1)[...,None]
    lo=np.array((.020,.0070,.0038));md=np.array((.100,.0300,.0105));hi=np.array((.290,.112,.040))
    C=np.where(t<.5,lo+(md-lo)*(t*2),md+(hi-md)*(t*2-1)).astype(f32)
    Ro=np.full((H,W),.19,f32)+(big-.5)*.10+(mid-.5)*.12; Hh=(streak-.5)*.10+(fine-.5)*.05
    def mixc(m,c,a=1.):
        nonlocal C; m=np.clip(m*a,0,1)[...,None]; C=C*(1-m)+np.asarray(c,f32)*m

    edge=np.abs(Y-(YF+.006)); fr=np.clip((YF+.115-Y)/.115,0,1)
    lost=sm(fr*1.0+(big-.5)*1.5+(mid-.5)*.9+(streak-.5)*.45,.60,.86)*(Y>YF-.055)
    isl=sm(noise(W,H,11,6,5)+(mid-.5)*.35,.655,.70)*.8; lost=np.maximum(lost,isl*(Y>YF))
    rim=np.exp(-((lost-.5)/.22)**2)
    C=C*(1-lost[...,None])+ (C*np.array((1.28,1.22,1.16))+np.array((.020,.013,.008)))*lost[...,None]
    Ro+=lost*.27; Hh-=lost*.40; Hh+=rim*.12
    grease=sm(fr,.60,1.0)*sm(noise(W,H,22,8,4),.26,.62); under=sm(-(Y-YF),-.010,.030)
    grease=np.clip(grease*.95+under*.55,0,1); mixc(grease,(.013,.0088,.0065),.86); Ro=Ro*(1-grease*.55)+.33*grease*.55

    def crackle(cw,ch,seed):
        r2=np.random.default_rng(seed); gx,gy=int(W/cw)+6,int(H/ch)+6; jx,jy=r2.random((gy,gx)).astype(f32),r2.random((gy,gx)).astype(f32)
        u=2+xx/cw+(noise(W,H,90,45,3)-.5)*1.6; v=2+yy/ch+(noise(W,H,90,45,3)-.5)*1.6; iu,iv=np.floor(u).astype(int),np.floor(v).astype(int); d1=np.full((H,W),9,f32); d2=d1.copy()
        for a in(-1,0,1):
            for b in(-1,0,1):
                cu,cv=np.clip(iu+a,0,gx-1),np.clip(iv+b,0,gy-1); d=np.hypot(cu+jx[cv,cu]-u,cv+jy[cv,cu]-v); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1)
        return d2-d1
    crz=sm(noise(W,H,8,5,4),.47,.62)*(1-lost)
    k1=(1-sm(crackle(26,13,5),.015,.085))*crz; k2=(1-sm(crackle(74,30,6),.004,.032))*sm(noise(W,H,5,4,3),.38,.60)
    mixc(k1,(.011,.007,.005),.62); mixc(k2,(.009,.006,.004),.85); Hh-=k1*.32+k2*.55; Ro+=k1*.16+k2*.2

    im,d=pen(W,H)
    for i in range(34):
        x0,y0=rg.uniform(0,W),rg.uniform(60,1880); n=int(rg.uniform(8,40)); y=y0; w=rg.integers(1,3)
        for q in range(n):
            y1=y+rg.normal(0,1.6); d.line((x0+q*14,y,x0+q*14+14,y1),fill=int(255*math.sin(math.pi*(q+.5)/n)**.5),width=int(w)); y=y1
    ck=np.asarray(im.filter(ImageFilter.GaussianBlur(.7))).astype(f32)/255; mixc(ck,(.006,.004,.003),.95); Hh-=ck*1.1; Ro+=ck*.3
    mixc(joint,(.008,.005,.0035),.92); Hh-=joint*1.0; Ro+=joint*.25; mixc(blur(joint,7)*3,(.02,.012,.007),.35)

    def ring(x,y,r,w,a,kind,seed):
        nonlocal C,Ro,Hh
        r2=np.random.default_rng(seed); cx,cy=col(x),row(y); R=(r+.012)*PX; x0,x1,y0,y1=int(max(0,cx-R)),int(min(W,cx+R)),int(max(0,cy-R)),int(min(H,cy+R))
        if x1-x0<4 or y1-y0<4:return
        s=(slice(y0,y1),slice(x0,x1)); dx,dy=(xx[s]-cx)/PX,(yy[s]-cy)/PX; rr=np.hypot(dx,dy); th=np.arctan2(dy,dx)
        ang=np.ones_like(th)
        for q in range(1,7): ang+=r2.normal(-.02,.55/q**.6)*np.cos(q*th+r2.uniform(0,6.3))
        ang=np.clip(ang,0,1.5); off=.00018*np.cos(th*2+r2.uniform(0,6))+.00012*np.cos(th*5+r2.uniform(0,6)); wv=w*(1+.45*np.cos(th+r2.uniform(0,6)))
        n=mid[s]; m=np.exp(-((rr-r-off)/wv)**2)*ang*(.45+1.1*n); m+=.13*(rr<r)*(rr/r)**3*ang*n+.42*np.exp(-((rr-r*.93)/(wv*.4))**2)*ang*n
        if r2.random()<.35: m+=.6*np.exp(-((rr-r-off-.0022)/(wv*.35))**2)*ang
        m=np.clip(m*a,0,.9)*(1-lost[s]*.55)*(.35+.9*sm(mid[s]+(fine[s]-.5)*.5,.30,.62))
        c=np.asarray({'w':(.40,.335,.255),'k':(.010,.007,.006),'s':(.05,.022,.010)}[kind],f32); C[s]=C[s]*(1-m[...,None])+c*m[...,None]
        if kind=='w':Ro[s]+=m*.24
        if kind=='s':Ro[s]=Ro[s]*(1-m)+.09*m; Hh[s]+=m*.45
    sd=0
    for i in range(46):
        x,y=rg.uniform(-.8,.8),rg.triangular(-.29,-.13,.28);
        if i%3==0: c=CUPS[rg.integers(0,14)];x,y=c[0]+rg.normal(0,.045),c[1]+rg.normal(.01,.035)
        big_=rg.random()<.24; ring(x,y,.037+rg.normal(0,.001) if big_ else rg.choice((.0195,.0205,.028)),rg.uniform(.0007,.0019),rg.uniform(.35,.92)**1.9,'w',sd:=sd+1)
    for i in range(9): ring(rg.uniform(-.75,.75),rg.uniform(-.2,.28),rg.choice((.0205,.037,.05)),.0009,rg.uniform(.4,.8),'k',sd:=sd+1)
    for (x,y) in CUPS: ring(x+rg.normal(0,.007),y+rg.normal(0,.007),.0200,.0009,rg.uniform(.5,1.1),'s',sd:=sd+1)
    for (x,y,_) in BOT:
        for q in range(3): ring(x+rg.normal(0,.012),y+rg.normal(0,.012),.0365,.0012,rg.uniform(.7,1.2),'s',sd:=sd+1)

    hz=sm(noise(W,H,14,9,4)+(mid-.5)*.3,.63,.80)*(1-lost)*(Y>YF+.03); mixc(hz,(.26,.19,.125),.13); Ro+=hz*.13

    for i in range(17):
        x=rg.uniform(-.78,.78); onedge=i<12; y=YF+rg.uniform(-.004,.012) if onedge else rg.uniform(-.24,.2); a=rg.normal(math.pi/2,.35) if onedge else rg.uniform(0,3.1)
        if i==0:x,y,a=-.735,YF+.004,1.35
        if i==1:x,y,a=-.470,YF+.006,1.75
        if i==12:x,y,a=TRAY[0]+.085,TRAY[1]-.055,.7
        ln,wd=rg.uniform(.008,.017),rg.uniform(.0030,.0042); cx,cy=col(x),row(y); R=int(.036*PX); x0,x1,y0,y1=int(max(0,cx-R)),int(min(W,cx+R)),int(max(0,cy-R)),int(min(H,cy+R)); s=(slice(y0,y1),slice(x0,x1))
        dx,dy=(xx[s]-cx)/PX,-(yy[s]-cy)/PX; u=dx*math.cos(a)+dy*math.sin(a); v=-dx*math.sin(a)+dy*math.cos(a); v=v+.0008*np.sin(u*260)
        q=np.hypot(np.maximum(np.abs(u)-ln+wd,0),v)+(mid[s]-.5)*.0030+(fine[s]-.5)*.0010
        core=1-sm(q,wd*.62,wd*1.05); halo=(1-sm(q,wd*.9,wd*2.5)); f=rg.uniform(.7,1)
        m=(halo*f*.86)[...,None]; C[s]=C[s]*(1-m)+C[s]*np.array((.30,.17,.12))*m; m=(core*f)[...,None]; C[s]=C[s]*(1-m)+np.array((.0045,.0036,.0032))*m
        blister=np.exp(-((q-wd*1.25)/.0006)**2); Ro[s]+=core*.42*f; Hh[s]+=-core*1.3*f+blister*.35
        ash=sm(fine[s],.60,.75)*core*.35; C[s]=C[s]*(1-ash[...,None])+np.array((.075,.066,.056))*ash[...,None]

    im,d=pen(W,H); im2,d2=pen(W,H)
    for i in range(900):
        x,y=rg.uniform(0,W),rg.uniform(80,1950); a=rg.normal(0,.55) if rg.random()<.6 else rg.uniform(0,3.14); l=rg.lognormal(4.0,.75); k=rg.normal(0,.0022); p=[]
        for q in range(12): p.append((x,y));x+=l/11*math.cos(a);y+=l/11*math.sin(a);a+=k*l/11
        d.line(p,fill=int(rg.uniform(30,190)),width=1)
    def cuts(x,y,n,ang,sp,ln):
        for i in range(n):
            a=ang+rg.normal(0,.07);cx,cy=col(x+rg.normal(0,sp)),row(y+rg.normal(0,sp));l=ln*PX*rg.uniform(.4,1.2)/2;b=rg.normal(0,3);p=[]
            for q in range(9): t_=q/4-1;p.append((cx+l*t_*math.cos(a)-b*(1-t_*t_)*math.sin(a),cy-l*t_*math.sin(a)-b*(1-t_*t_)*math.cos(a)))
            d2.line(p,fill=int(rg.uniform(110,255)),width=int(rg.choice((1,1,2))))
    cuts(.265,.02,26,1.15,.030,.055); cuts(.20,-.13,9,.55,.025,.045); cuts(-.44,-.26,8,.95,.022,.05); cuts(-.70,-.05,7,2.2,.03,.06); cuts(.55,-.28,7,1.3,.02,.04)
    s1=np.asarray(im.filter(ImageFilter.GaussianBlur(.6))).astype(f32)/255*sm(noise(W,H,9,5,3),.3,.6)*1.5; s2=np.asarray(im2.filter(ImageFilter.GaussianBlur(.65))).astype(f32)/255*1.35
    mixc(s1,(.27,.165,.095),.42); Hh-=s1*.30; Ro+=s1*.22
    mixc(blur(s2,2.2),(.24,.12,.055),.32); mixc(s2,(.010,.006,.004),.88); Hh-=s2*1.05; Hh+=(blur(s2,2.2)-s2*.4)*.25; Ro+=s2*.2

    for i in range(120):
        x,y=rg.uniform(20,W-20),(rg.uniform(1700,1880) if i%2 else rg.uniform(150,1800)); r=rg.uniform(1.5,6.5); s=(slice(int(max(0,y-20)),int(min(H,y+20))),slice(int(max(0,x-20)),int(x+20))); q=np.hypot((xx[s]-x)*rg.uniform(.5,1),yy[s]-y)+(fine[s]-.5)*5; m=1-sm(q,r*.5,r*1.2); Hh[s]-=m*.7; C[s]*=1-(m*.55)[...,None]

    wipe=np.zeros((H,W),f32)
    for i in range(16):
        cx,cy=col(rg.uniform(-.9,.9)),row(rg.uniform(-.75,-.40)); r0=rg.uniform(.22,.55)*PX; wd=rg.uniform(.05,.10)*PX; rr=np.hypot(xx-cx,yy-cy); pr=np.interp(np.arange(0,int(wd)+2),np.arange(0,int(wd)+2),rg.random(int(wd)+2)); pr=np.convolve(pr,(.25,.5,.25),'same')
        th=np.arctan2(yy-cy,xx-cx); m=(rr>r0)&(rr<r0+wd-1); idx=np.clip(rr-r0,0,wd-1).astype(int); fd=np.clip(1-np.abs(th+1.57+rg.normal(0,.35))/.42,0,1); wipe[m]=np.maximum(wipe[m]*.6,(pr[idx]*sm(fd,0,.5))[m])
    Ro+=(blur(wipe,1.0)-.22)*.17*(1-lost*.5); mixc(wipe*sm(big,.4,.6),(.20,.165,.125),.055)

    dust=sm(noise(W,H,30,15,5)*.55+noise(W,H,700,350,2)*.45+np.clip((Y-.08)/.25,0,1)*.16-np.clip(-Y-.05,0,.2)*.5,.50,.82)*(Y>YF-.004)
    dt=np.exp(-(((X-TRAY[0]-.02)/.105)**2+((Y-TRAY[1]+.02)/.085)**2)); ad=sm(noise(W,H,900,450,3)+(noise(W,H,60,30,3)-.5)*.7+dt*.22,.80,.90)*dt
    mixc(dust,(.20,.165,.125),.17); Ro+=dust*.22; mixc(ad,(.27,.255,.235),.6); Ro+=ad*.4; Hh+=ad*.25
    speck=sm(noise(W,H,1100,550,2),.80,.90); mixc(speck,(.02,.014,.010),.5)

    for i in range(150):
        c=CUPS[rg.integers(0,14)] if i%4 else BOT[rg.integers(0,2)]; x,y=col(c[0]+rg.normal(0,.045)),row(c[1]+rg.normal(-.01,.045)); r=rg.lognormal(1.5,.6)
        if r>26 or not(30<x<W-30 and 30<y<H-30):continue
        s=(slice(int(max(0,y-30)),int(y+30)),slice(int(max(0,x-30)),int(x+30))); q=np.hypot(xx[s]-x,(yy[s]-y))+(mid[s]-.5)*r*1.2; m=1-sm(q,r*.8,r*1.1); e=np.exp(-((q-r*.92)/1.2)**2); Ro[s]=Ro[s]*(1-m*.8)+.07*m*.8; Hh[s]+=m*.18+e*.3; C[s]*=(1-e*.35-m*.10)[...,None]
    C=C*(1+(fine-.5)*.16)[...,None]
    save(enc(np.clip(C,0,1)),'bar_diff.jpg',90); Hh=Hh-blur(Hh,40); print('高度范围',np.percentile(Hh,(0.1,1,50,99,99.9)))
    save(np.stack((np.clip(Ro,.05,.95),np.clip(.62+Hh*.33,0,1),np.clip(lost,0,1)),-1),'bar_rhl.jpg',85)

    w=1024; g=np.zeros((w,w),f32); Yy,Xx=np.mgrid[0:w,0:w].astype(f32)
    def fp(cx,cy,a,s,al):
        n=int(95*s); y0,x0=int(cy-n),int(cx-n); r2=np.random.default_rng(int(cx*7+cy)); ys,xs=np.mgrid[-n:n,-n:n].astype(f32); u=(xs*math.cos(a)+ys*math.sin(a))/s; v=(-xs*math.sin(a)+ys*math.cos(a))/s
        ds=rs(r2.random((6,6)),2*n,2*n)*9; k=r2.uniform(-10,10); ph=np.hypot(u-k,(v+12)*(.62+.25*(v>0)))+ds; ridge=.5+.5*np.cos(ph*2*math.pi/5.2); env=1-sm(np.hypot(u/50,v/72),.72,1.0)
        pore=rs(r2.random((n//2,n//2)),2*n,2*n); m=np.clip(sm(ridge,.25,.75)*env*(.25+1.1*sm(pore,.3,.6)),0,1)*al; yi=(np.arange(y0,y0+2*n))%w; xi=(np.arange(x0,x0+2*n))%w; g[np.ix_(yi,xi)]=np.maximum(g[np.ix_(yi,xi)],m+env*al*.16)
    for i in range(9): fp(rg.uniform(0,w),rg.uniform(330,760),rg.normal(.25,.5),rg.uniform(.85,1.1),rg.uniform(.35,1))
    sme=sm(noise(w,w,7,16,4),.50,.72)*.26*(.5+noise(w,w,30,200,2)); g=np.maximum(g,sme)
    im,d=pen(w,w)
    for i in range(160): x,y,a,l=rg.uniform(0,w),rg.uniform(0,w),rg.normal(0,.5),rg.lognormal(2.7,.7); d.line((x,y,x+l*math.cos(a),y+l*math.sin(a)),fill=int(rg.uniform(40,170)))
    for i in range(1400): x,y=rg.uniform(0,w),w-1-abs(rg.normal(0,34)); d.line((x,y,x+rg.normal(0,8),y+rg.normal(0,3)),fill=int(rg.uniform(60,220)))
    for i in range(260): x,y=rg.uniform(0,w),614+abs(rg.normal(0,9)); d.line((x,y,x+rg.normal(0,7),y+rg.normal(0,2)),fill=int(rg.uniform(50,190)))
    g=np.maximum(g,np.asarray(im).astype(f32)/255*.8)
    for i in range(46):
        x,y,r=rg.uniform(0,w),rg.uniform(60,960),rg.uniform(4,17); q=np.hypot(Xx-x,(Yy-y)*.92); g=np.maximum(g,np.exp(-((q-r)/1.3)**2)*rg.uniform(.15,.5))
    save(np.repeat(g[...,None],3,2),'glass_smudge.jpg',88)

    A=Image.new('RGB',(2048,1024),(236,226,200)); d=ImageDraw.Draw(A)
    SB='LiberationSerif-Bold.ttf';SRg='LiberationSerif-Regular.ttf';SI='LiberationSerif-Italic.ttf';NB='LiberationSansNarrow-Bold.ttf' if os.path.exists(SR+'liberation/LiberationSansNarrow-Bold.ttf') else 'LiberationSans-Bold.ttf'
    def ct(x,y,s,fn,sz,c,sp=0):
        f=font(fn,sz)
        if sp: wd=sum(d.textlength(q,font=f)+sp for q in s)-sp;x-=wd/2
        else: x-=d.textlength(s,font=f)/2
        if not sp:d.text((x,y),s,font=f,fill=c);return
        for q in s:d.text((x,y),q,font=f,fill=c);x+=d.textlength(q,font=f)+sp
    red=(128,24,22);gold=(170,128,52);ink=(34,28,26)

    d.rectangle((0,0,860,700),fill=(238,228,203)); d.rectangle((18,18,842,682),outline=gold,width=7); d.rectangle((32,32,828,668),outline=red,width=3)
    for i,(cx,cy,r) in enumerate(((330,150,46),(430,128,60),(530,150,46))):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=gold); q=r*.42*(1 if i<2 else -1); d.ellipse((cx-r+q,cy-r-4,cx+r+q,cy+r-4),fill=(238,228,203))
    ct(430,205,'FRATELLI  COPPOLINO',SB,30,ink,5); ct(430,250,'Anisetta',SI,150,red); ct(430,420,'TRE LUNE',SB,82,ink,12)
    d.line((150,525,710,525),fill=gold,width=4); ct(430,540,'liquore dolce d’anice',SI,44,ink); ct(430,612,'70 cl          38% vol.',SRg,32,ink)

    d.rectangle((900,0,1760,700),fill=(20,32,60)); d.rectangle((916,16,1744,684),outline=(196,170,104),width=5)
    for i in range(24): a=i*math.pi/12; d.line((1330+60*math.cos(a),170+60*math.sin(a),1330+(118 if i%2 else 92)*math.cos(a),170+(118 if i%2 else 92)*math.sin(a)),fill=(196,170,104),width=6)
    d.ellipse((1280,120,1380,220),fill=(196,170,104)); ct(1330,300,'VECCHIO MOLO',SB,92,(232,220,186),4); ct(1330,410,'Anice Secco',SI,110,(214,90,60)); ct(1330,560,'DISTILLATO · IMBOTTIGLIATO ALL’ORIGINE',NB,28,(196,170,104),2); ct(1330,610,'75 cl    42% vol.',SRg,34,(232,220,186))

    d.rectangle((0,720,860,860),fill=red);
    for i in range(12): ct(40+i*76,742,'☾' if False else '•',SB,80,gold)
    ct(430,765,'TRE  LUNE',SB,54,(238,228,203),10)
    d.rectangle((900,720,1760,1010),fill=(232,222,198))
    for i in range(8): d.text((930,735+i*32),('Servire liscio, con tre chicchi di caffe tostato:','salute, ricchezza e felicita. Con acqua fredda','il liquore diventa bianco come il latte.','Conservare in luogo fresco e asciutto.','','Lotto 0417 / B       Importato per il consumo','nei circoli e nelle case. Vuoto a rendere.','')[i],font=font(SRg,30),fill=ink)
    a=np.asarray(A).astype(f32)/255; h,w=a.shape[:2]
    pap=noise(w,h,500,250,3);st=noise(w,h,9,5,5);ed=1-np.minimum.reduce([np.clip(np.abs(np.mgrid[0:h,0:w][1]%900)/50.,0,1)*0+1,np.ones((h,w))])
    a=a*(1+(pap-.5)[...,None]*.18); m=sm(st,.52,.74)[...,None]; a=a*(1-m*np.array((.16,.27,.42)));
    im,dd=pen(w,h)
    for i in range(420): x,y=rg.uniform(0,w),rg.uniform(0,h);dd.line((x,y,x+rg.normal(0,22),y+rg.normal(0,9)),fill=int(rg.uniform(30,150)),width=1)
    m=np.asarray(im)[...,None]/255*.5; a=a*(1-m)+np.array((.80,.76,.68))*m; tr=sm(noise(w,h,70,40,4)+0,.76,.80)[...,None]; a=a*(1-tr*.7)+np.array((.82,.78,.70))*tr*.7
    save(a**1.08,'labels.jpg',85)

    A=Image.new('RGB',(2048,1430),(238,232,214)); d=ImageDraw.Draw(A)
    def pip(k,cx,cy,s,c,flip=False):
        f=-1 if flip else 1; P=lambda q:[(cx+x*s,cy+y*s*f) for x,y in q]
        def heart(sg,oy=0):
            q=[]
            for i in range(40): t_=i/40*2*math.pi; q.append((.5*math.sin(t_)**3,oy-sg*(.40*math.cos(t_)-.16*math.cos(2*t_)-.06*math.cos(3*t_)-.03*math.cos(4*t_))))
            return q
        if k=='h': d.polygon(P(heart(1)),fill=c)
        if k=='d': d.polygon(P([(0,-.55),(.2,-.24),(.40,0),(.2,.24),(0,.55),(-.2,.24),(-.40,0),(-.2,-.24)]),fill=c)
        if k=='s': d.polygon(P(heart(-1,-.06)),fill=c)
        if k=='c':
            for x,y in((0,-.27),(-.27,.10),(.27,.10)): d.ellipse((cx+(x-.23)*s,cy+y*s*f-.23*s,cx+(x+.23)*s,cy+y*s*f+.23*s),fill=c)
            d.polygon(P([(-.1,0),(.1,0),(.1,-.2),(-.1,-.2)]),fill=c)
        if k in'sc': d.polygon(P([(0,.05),(.06,.32),(.20,.52),(-.20,.52),(-.06,.32)]),fill=c)
    PP={1:[(0,0)],2:[(0,-2),(0,2)],3:[(0,-2),(0,0),(0,2)],4:[(-1,-2),(1,-2),(-1,2),(1,2)],7:[(-1,-2),(1,-2),(-1,0),(1,0),(-1,2),(1,2),(0,-1)],9:[(x,y) for x in(-1,1) for y in(-2,-.667,.667,2)]+[(0,0)],10:[(x,y) for x in(-1,1) for y in(-2,-.667,.667,2)]+[(0,-1.33),(0,1.33)]}
    for i,(n,k) in enumerate(((7,'h'),(3,'c'),(1,'s'),(10,'d'),(9,'s'),(4,'h'),(2,'c'))):
        ox,oy=i%4*512,i//4*715; c=(176,24,26) if k in'hd' else (26,24,26)
        for x,y in PP[n]: pip(k,ox+256+x*105,oy+357+y*122,(210 if n==1 else 98),c,y>0)
        s='A' if n==1 else str(n); f=font(SB,64); t_=Image.new('RGB',(82,150),(238,232,214)); q=ImageDraw.Draw(t_); q.text((41-q.textlength(s,font=f)/2,0),s,font=f,fill=c); keep=d; d=q; pip(k,41,108,50,c); d=keep; A.paste(t_,(ox+8,oy+22)); A.paste(t_.rotate(180),(ox+512-90,oy+715-172))
    ox,oy=3*512,715; d.rectangle((ox+34,oy+34,ox+478,oy+681),fill=(142,26,28))
    for i in range(-16,34):
        for sg in(1,-1):
            for q in range(0,647,4):
                x=ox+34+((i*36+sg*q)%444); d.point((x,oy+34+q),fill=(236,220,204)); d.rectangle((x,oy+34+q,x+3,oy+37+q),fill=(232,214,198))
    d.rectangle((ox+44,oy+44,ox+468,oy+671),outline=(236,226,208),width=6); d.ellipse((ox+156,oy+257,ox+356,oy+457),fill=(142,26,28),outline=(236,226,208),width=6); pip('s',ox+256,oy+350,110,(236,226,208))
    a=np.asarray(A).astype(f32)/255; h,w=a.shape[:2]; yy2,xx2=np.mgrid[0:h,0:w]; eg=np.minimum(np.minimum(xx2%512,511-xx2%512),np.minimum(yy2%715,714-yy2%715)).astype(f32); n=noise(w,h,90,60,4)
    m=((1-sm(eg+(noise(w,h,300,210,3)-.5)*26+(n-.5)*14,0,16))*.42)[...,None]; a=a*(1-m*np.array((.38,.46,.58))); a*=(1-sm(noise(w,h,12,8,5),.45,.85)*.16)[...,None]*np.array((1,.985,.94)); im,dd=pen(w,h)
    for i in range(700): x,y=rg.uniform(0,w),rg.uniform(0,h);dd.line((x,y,x+rg.normal(0,40),y+rg.normal(0,40)),fill=int(rg.uniform(20,120)))
    a=a*(1-np.asarray(im)[...,None]/255*.28); save(a,'cards.jpg',85)

    w,h=1536,1100; A=Image.new('RGB',(w,h),(226,214,178)); d=ImageDraw.Draw(A)
    for p in(0,768):
        for i in range(27): y=96+i*36; d.line((p+14,y,p+754,y),fill=(150,170,176),width=2)
        for x in(96,470,560,660): d.line((p+x,60,p+x,1064),fill=(186,92,84),width=2)
        d.line((p+14,92,p+754,92),fill=(186,92,84),width=2)
    HW=lambda s:font('LiuJianMaoCao-Regular.ttf',s)
    words=('Anice, 2 cs.','caffe 5 lb','limoni','ghiaccio','carte nuove','Tony - conto','luce','bicchieri 12','sigari','pane','vino, damig.','zucchero','lampadine','Enzo - conto','fiori','tovaglioli','idraulico','latte')
    for p in(0,768):
        d.text((p+110,40),'Dicembre' if p==0 else 'conti',font=HW(50),fill=(52,50,60))
        for i in range(25 if p==0 else 14):
            y=96+i*36+rg.normal(0,1.5); c=(58,58,64) if rg.random()<.75 else (34,44,96); a_=rg.integers(1,28); d.text((p+28,y),f'{min(28,1+i)}/12' if p==0 else '',font=HW(32),fill=c); d.text((p+108+rg.normal(0,5),y-3),words[rg.integers(0,len(words))],font=HW(int(rg.uniform(36,42))),fill=c); v=rg.integers(2,190); d.text((p+(575 if rg.random()<.8 else 480),y-1),f'{v}.{rg.choice(("00","50","25","75"))}',font=HW(36),fill=c)
            if rg.random()<.14: d.line((p+100,y+22,p+430,y+16),fill=c,width=3)
    d.line((768+560,96+14*36,768+740,98+14*36),fill=(50,50,56),width=4); d.text((768+565,96+14*36+4),'612.75',font=HW(46),fill=(50,50,56))
    a=np.asarray(A.filter(ImageFilter.GaussianBlur(.5))).astype(f32)/255; n=noise(w,h,6,5,5); a=a*(1-sm(n,.5,.75)*.13)[...,None]*(1+(noise(w,h,500,360,2)-.5)*.10)[...,None]; yy2,xx2=np.mgrid[0:h,0:w].astype(f32); eg=np.minimum(np.minimum(xx2,w-1-xx2),np.minimum(yy2,h-1-yy2)); m=(1-sm(eg+(n-.5)*60,0,60))[...,None]*.5; a=a*(1-m*np.array((.25,.38,.55))); gut=np.exp(-((xx2-768)/22)**2)[...,None]; a=a*(1-gut*.45)
    for cx,cy,r in((1150,820,122),(1172,806,122)): q=np.hypot(xx2-cx,yy2-cy); m=np.exp(-((q-r+(n-.5)*8)/3.5)**2)*np.clip(.2+n*1.0,0,1); a=a*(1-m[...,None]*np.array((.28,.42,.60)))
    save(a,'ledger.jpg',85)

    w=1024; a=np.ones((w,w,3),f32)*np.array((.80,.77,.69)); Yy,Xx=np.mgrid[0:w,0:w].astype(f32)
    for x0,x1,c in((70,96,(.16,.22,.40)),(108,116,(.16,.22,.40)),(908,934,(.16,.22,.40)),(946,954,(.16,.22,.40))): m=((Xx>x0)&(Xx<x1))[...,None]*(.72+.25*noise(w,w,200,200,2))[...,None]; a=a*(1-m)+np.array(c)*m
    st=sm(noise(w,w,5,5,5),.40,.85); a*=1-st[...,None]*np.array((.16,.23,.33)); st=sm(noise(w,w,9,9,4),.62,.90); a*=1-st[...,None]*np.array((.30,.42,.52)); n=noise(w,w,6,6,3)
    for cx,cy,r in((420,560,120),(640,300,70)): q=np.hypot(Xx-cx,Yy-cy)+(n-.5)*90; m=np.exp(-((q-r)/9)**2)*.5+(q<r)*.18; a*=1-m[...,None]*np.array((.25,.42,.60))
    save(a,'towel.jpg',85)
    A=Image.new('RGB',(1024,1024),(212,196,160)); d=ImageDraw.Draw(A)

    d.rectangle((0,0,640,420),fill=(168,38,26)); d.rectangle((16,16,624,404),outline=(236,206,130),width=6); d.ellipse((205,50,435,280),fill=(236,206,130))
    for i in range(7): x=250+i*23; d.line((x,250,x+rg.normal(0,4),120),fill=(120,60,30),width=8); d.ellipse((x-9,98,x+11,126),fill=(168,38,26))
    f=font(SB,58); d.text((320-d.textlength('FIAMMA D’ORO',font=f)/2,290),'FIAMMA D’ORO',font=f,fill=(244,226,176)); f=font(SRg,30); d.text((320-d.textlength('50 fiammiferi',font=f)/2,356),'50 fiammiferi',font=f,fill=(244,226,176))
    d.rectangle((0,430,640,560),fill=(58,38,32)); d.ellipse((660,10,1016,366),fill=(206,186,140)); d.ellipse((672,22,1004,354),outline=(24,46,92),width=9); d.ellipse((690,40,986,336),outline=(150,34,26),width=4)
    for q,(cx,cy,r) in enumerate(((800,110,20),(838,98,26),(878,110,20))): d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(150,34,26)); k=r*.42*(1 if q<2 else -1); d.ellipse((cx-r+k,cy-r-2,cx+r+k,cy+r-2),fill=(206,186,140))
    f=font(SB,50); d.text((838-d.textlength('TRE LUNE',font=f)/2,150),'TRE LUNE',font=f,fill=(24,46,92)); f=font(SI,38); d.text((838-d.textlength('anisetta',font=f)/2,210),'anisetta',font=f,fill=(150,34,26)); a=np.asarray(A).astype(f32)/255; n=noise(1024,1024,60,60,5); a=a*(1-sm(n,.45,.85)[...,None]*.25); m=sm(noise(1024,1024,130,130,3),.77,.82)[...,None]*.6; a=a*(1-m)+np.array((.72,.66,.54))*m
    sc=np.zeros((1024,1024),f32);
    for i in range(60): x=int(rg.uniform(0,600)); sc[440:550,x:x+int(rg.uniform(10,120))]+=.12*rg.random()
    sc=np.clip(sc*noise(1024,1024,60,300,2),0,.6)[...,None]; a=a*(1-sc)+np.array((.42,.30,.24))*sc
    save(a,'misc.jpg',85)

    h=np.zeros((1024,1024),f32);
    def coin(k,ox,oy):
        im=Image.new('L',(1024,1024),70); q=ImageDraw.Draw(im); q.ellipse((6,6,1018,1018),fill=230); q.ellipse((56,56,968,968),fill=70)
        for i in range(72): a=i*math.pi/36; q.ellipse((512+430*math.cos(a)-8,512+430*math.sin(a)-8,512+430*math.cos(a)+8,512+430*math.sin(a)+8),fill=190)
        if k%2==0: q.polygon([(512+(250 if i%2==0 else 105)*math.sin(i*math.pi/5),480-(250 if i%2==0 else 105)*math.cos(i*math.pi/5)) for i in range(10)],fill=200)
        else:
            f=font(SB,420); s='5' if k==1 else '2'; q.text((512-q.textlength(s,font=f)/2,240),s,font=f,fill=215)
            for sg in(-1,1):
                for i in range(9): a=math.pi/2+sg*(.35+i*.22); x,y=512+335*math.cos(a),512+335*math.sin(a); q.ellipse((x-30,y-16,x+30,y+16),fill=190)
        f=font(SB,64); s='CIRCOLO' if k%2==0 else 'GETTONE'; q.text((512-q.textlength(s,font=f)/2,800 if k%2==0 else 150),s,font=f,fill=190)
        h[oy:oy+512,ox:ox+512]=np.asarray(im.filter(ImageFilter.GaussianBlur(5)).resize((512,512),Image.LANCZOS)).astype(f32)/255
    for k in range(4): coin(k,k%2*512,k//2*512)
    h=h*(.85+.3*noise(1024,1024,20,20,4)); im,dd=pen(1024,1024)
    for i in range(500): x,y=rg.uniform(0,1024),rg.uniform(0,1024);dd.line((x,y,x+rg.normal(0,40),y+rg.normal(0,40)),fill=int(rg.uniform(30,160)))
    save(np.repeat((h-np.asarray(im).astype(f32)/255*.10)[...,None],3,2),'coins.jpg',88)

    w=512; Yy,Xx=np.mgrid[0:w,0:w].astype(f32); x,y=(Xx-255.5)/251,(Yy-255.5)/251; rr=np.hypot(x,y); th=np.arctan2(y,x); k=9; ph=th/(2*math.pi)*k+.13*np.sin(th*2+1)+.10*np.sin(th*3)+.05*np.sin(rr*4+th*2); fr_=np.abs(ph-np.round(ph))*2*math.pi/k*rr
    n=noise(w,w,20,20,4); ves=noise(w,w,2,2,1)*0; an=((th+math.pi)/(2*math.pi)*150); ves=rs(rg.random((9,86)),1024,512)*.65+rs(rg.random((26,190)),1024,512)*.35; ves=ves[np.clip(rr*511,0,511).astype(int),np.clip(an/150*1023,0,1023).astype(int)]
    pulp=np.array((.90,.77,.30))*(.80+.30*ves)[...,None]; pulp=pulp*(1-sm(ves,.62,.8)[...,None]*np.array((.0,.02,.10))); memb=np.array((.93,.89,.68)); a=pulp; m=(1-sm(fr_+(n-.5)*.02,.010,.030))[...,None]; a=a*(1-m)+memb*m
    m=sm(rr+(n-.5)*.05,.80,.845)[...,None]; a=a*(1-m)+np.array((.93,.90,.78))*m; m=(1-sm(rr+(n-.5)*.05,.05,.10))[...,None]; a=a*(1-m)+memb*m; m=sm(rr,.935,.965)[...,None]; a=a*(1-m)+np.array((.90,.66,.08))*m; save(a,'lemon_cut.jpg',88)

    Image.open(MAT_DIR+'rough_linen/nor_gl.jpg').convert('RGB').resize((768,768),Image.LANCZOS).save(os.path.join(out,'linen_nor.jpg'),quality=84)

    for n,k,s,q in(('lemon','diff_2k',1024,88),('lemon','nor_gl_2k',640,85),('round_spectacles','diff_1k',512,85),('round_spectacles','nor_gl_1k',512,85),('round_spectacles','arm_1k',512,85),('stationery_supplies','diff_1k',1024,86),('stationery_supplies','nor_gl_1k',512,82),('cigarette_pack','diff_1k',1024,86),('cigarette_pack','nor_gl_1k',512,82)):
        Image.open(f'{MAT_DIR}{n}/textures/{n}_{k}.jpg').convert('RGB').resize((s,s),Image.LANCZOS).save(os.path.join(out,f'{n}_{k[:-3]}.jpg'),quality=q,optimize=True)

if len(sys.argv)>2 and sys.argv[1]=='--tex': textures(sys.argv[2]); sys.exit(0)

import bpy,bmesh,subprocess,tempfile
import numpy as np
from mathutils import Vector as V,Matrix,Euler,noise as MN
from mathutils.bvhtree import BVHTree
NAME='bar_anisette'; D=bpy.data; pi=math.pi; R=random.Random(1974)
TEX=os.environ.get('ANIS_TEX')
if not TEX:
    TEX=tempfile.mkdtemp(prefix='anis_'); e={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}; subprocess.run(['/usr/bin/env','python3',SELF,'--tex',TEX],check=True,env=e)
for o in list(D.objects): D.objects.remove(o)
for c in list(D.collections): D.collections.remove(c)
S=bpy.context.scene; COL=D.collections.new(NAME); S.collection.children.link(COL)
def upd(): bpy.context.view_layer.update()
def link(o,parent=None):
    COL.objects.link(o)
    if parent: o.parent=parent
    return o
ROOT=link(D.objects.new(NAME+'_ROOT',None)); ROOT.empty_display_size=.1
def slabz(x,y):
    """render script"""
    b=[YB+TH-q for q in(0.0,.021,.190,.352,.523,.72)]; z=0
    for i in range(5):
        if b[i+1]<=y<=b[i]: c=(b[i]+b[i+1])/2;w=(b[i]-b[i+1])/2; z+=-.00022*((y-c)/w)**2+.00012*math.sin(i*2.1+x*2)
    z+=.00035*(MN.noise((x*2.2,y*4,3))); t=max(0,min(1,(YF+.075-y)/.075)); return z-t*t*(.0009+.0006*MN.noise((x*3,0,9)))

def img(n,data=False):
    im=D.images.get(n) or D.images.load(os.path.join(TEX,n)); im.name=n
    if data: im.colorspace_settings.name='Non-Color'
    return im
class M:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.n=s.m.node_tree.nodes; s.l=s.m.node_tree.links; s.n.clear(); s.out=s.n.new('ShaderNodeOutputMaterial')
    def N(s,t,_in=None,**k):
        n=s.n.new('ShaderNode'+t)
        for a,b in k.items(): setattr(n,a,b)
        for a,b in (_in or {}).items():
            i=n.inputs[a]
            if hasattr(b,'links'): s.l.new(b,i)
            else: i.default_value=(*b,1) if isinstance(b,tuple) and len(b)==3 and i.type=='RGBA' else b
        return n
    def ma(s,op,a,b=0.,c=0.,clamp=False): return s.N('Math',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
    def mix(s,f,a,b): return s.N('Mix',{0:f,6:a,7:b},data_type='RGBA').outputs[2]
    def mul(s,f,a,b): return s.N('Mix',{0:f,6:a,7:b},data_type='RGBA',blend_type='MULTIPLY').outputs[2]
    def rng(s,x,a,b,c=0.,d=1.): return s.N('MapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def co(s,k='Object'): return s.N('TexCoord').outputs[k]
    def noi(s,sc,det=4,ro=.55,v=None,st=None,dist=0.):
        v=v or s.co()
        if st: v=s.N('Mapping',{0:v,3:st}).outputs[0]
        return s.N('TexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro,'Distortion':dist}).outputs[0]
    def tex(s,n,data=False,uv=None,ch=None):
        t=s.N('TexImage',image=img(n,data))
        if uv: s.l.new(uv,t.inputs[0])
        return t.outputs[0]
    def bump(s,h,dist,st=1.,nrm=None):
        n=s.N('Bump',{'Height':h,'Distance':dist,'Strength':st});
        if nrm: s.l.new(nrm,n.inputs['Normal'])
        return n.outputs[0]
    def pr(s,**k):
        K={'color':'Base Color','rough':'Roughness','metal':'Metallic','ior':'IOR','nrm':'Normal','trans':'Transmission Weight','sss':'Subsurface Weight','sssr':'Subsurface Radius','ssss':'Subsurface Scale','coat':'Coat Weight','coatr':'Coat Roughness','sheen':'Sheen Weight','em':'Emission Color','es':'Emission Strength','spec':'Specular IOR Level','aniso':'Anisotropic'}
        return s.N('BsdfPrincipled',{K[a]:b for a,b in k.items()}).outputs[0]
    def end(s,sh): s.l.new(sh,s.out.inputs[0]); return s.m
    def rand(s): return s.N('ObjectInfo').outputs['Random']
    def sep(s,x): return s.N('SeparateColor',{0:x}).outputs
def clear(name,ior,tint=(1,1,1),smudge=False,edge=.42,wavy=0.,hot=1.0,inter=False):
    """render script"""
    m=M(name); ro=0.; dirt=None; nrm=None
    if smudge:
        t=m.tex('glass_smudge.jpg',True); g=m.sep(t)[0]; ro=m.ma('MULTIPLY',g,.20); dirt=m.ma('MULTIPLY',g,.035)
    if wavy:
        nrm=m.bump(m.noi(95,2,.5),.0004*wavy,1.)
    if inter:
        a=m.N('Attribute',attribute_type='OBJECT',attribute_name='空').outputs['Fac']; ior=m.ma('ADD',m.ma('MULTIPLY',a,1.52-inter),inter)
    k=dict(color=tint,rough=ro,ior=ior,trans=1.);
    if nrm: k['nrm']=nrm
    g=m.pr(**k)
    if dirt: g=m.N('MixShader',{0:dirt,1:g,2:m.N('BsdfTranslucent',{'Color':(.85,.83,.78)}).outputs[0]}).outputs[0]
    lp=m.N('LightPath'); f=m.ma('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']); fc=m.N('LayerWeight',{'Blend':.5}).outputs['Facing']; fc=m.ma('POWER',fc,2.2)
    c=m.mix(fc,tuple(hot*q for q in tint),tuple(edge*q for q in tint)); tr=m.N('BsdfTransparent',{'Color':c}).outputs[0]
    return m.end(m.N('MixShader',{0:f,1:g,2:tr}).outputs[0])
IG,IL=1.52,1.36
GLASS=clear('小杯玻璃',IG,(.985,1,.992),True,.45,1.); GL_IN=clear('小杯玻璃_贴酒面',1.5,(1,1,1),False,.75,0,1.0,inter=IG/IL)
LIQ=clear('茴香酒面',IL,(.995,.995,.985),False,.8,0,1.03); GBUB=clear('玻璃里的气泡',1/IG,(1,1,1),False,.6); LBUB=clear('酒里的细泡',1/IL,(1,1,1),False,.55)
WATER=clear('台面水渍',1.345,(.96,.95,.92),False,.9)

def mk(name,vs,fs,mats,mi=None,uvs=None,parent=None,smooth=True,obj=True):
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in vs],[],fs)
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uvs is not None:
        u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',np.asarray(uvs,np.float32).ravel())
    if smooth: me.shade_smooth()
    me.validate(); me.update()
    return link(D.objects.new(name,me),parent) if obj else me
def rings(rows,seg,closed0=True,closed1=True,flip=False,uvscale=None,mrow=None,uoff=0.):
    """render script"""
    vs=[];fs=[];uv=[];mi=[]
    P=[]
    for q in rows:
        P.append([(q[0]*math.cos(i*2*pi/seg),q[0]*math.sin(i*2*pi/seg),q[1]) for i in range(seg)] if isinstance(q[0],(int,float)) else q)
    for p in P: vs+=p
    vt=[0.]
    for j in range(1,len(P)): vt.append(vt[-1]+(V(P[j][0])-V(P[j-1][0])).length)
    def U(i,j): return (uoff+i/seg,(P[j][0][2]/.15) if uvscale is None else vt[j]*uvscale)
    for j in range(len(P)-1):
        for i in range(seg):
            a=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if flip: a=a[::-1]
            fs.append([(p%seg)+q*seg for p,q in a]); uv+=[U(p,q) for p,q in a]; mi.append(mrow[j] if mrow else 0)
    for end,j,fl in((closed0,0,not flip),(closed1,len(P)-1,flip)):
        if end:
            c=len(vs); vs.append(tuple(sum(p[k] for p in P[j])/seg for k in range(3)))
            for i in range(seg):
                a=[(j*seg+i,U(i,j)),(j*seg+(i+1)%seg,U(i+1,j)),(c,U(i+.5,j))]
                if fl:a=a[::-1]
                fs.append([q[0] for q in a]); uv+=[q[1] for q in a]; mi.append((mrow[min(j,len(P)-2)]) if mrow else 0)
    return vs,fs,uv,mi
def joinmesh(parts):
    vs=[];fs=[];uv=[];mi=[]
    for a,b,c,d in parts: k=len(vs);vs+=list(a);fs+=[[i+k for i in f] for f in b];uv+=list(c);mi+=list(d)
    return vs,fs,uv,mi
def xf(part,mat): return ([tuple(mat@V(v)) for v in part[0]],)+tuple(part[1:])
_ico={}
def ico(sub):
    if sub not in _ico:
        b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1.); b.verts.ensure_lookup_table(); _ico[sub]=([v.co.copy() for v in b.verts],[[v.index for v in f.verts] for f in b.faces]); b.free()
    return _ico[sub]
def ball(c,r,sub=1,sc=(1,1,1),rough=0.,seed=0,mi=0):
    a,f=ico(sub); vs=[]
    for v in a: k=1+rough*MN.noise((v.x*1.7+seed*3.1,v.y*1.7,v.z*1.7+seed)); vs.append((c[0]+v.x*r*sc[0]*k,c[1]+v.y*r*sc[1]*k,c[2]+v.z*r*sc[2]*k))
    return vs,f,[(0,0)]*(3*len(f)),[mi]*len(f)
def bvh_of(objs):
    upd(); vs=[];fs=[]
    for o in objs:
        k=len(vs); mw=o.matrix_world; vs+=[mw@v.co for v in o.data.vertices]; fs+=[[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,fs)
_bv={}
def bv1(o):
    k=(o.name,tuple(round(q,6) for r in o.matrix_world for q in r))
    if k not in _bv: _bv[k]=bvh_of([o])
    return _bv[k]
def settle(o,below,gap=.00003,every=1):
    """render script"""
    upd(); T=[below] if isinstance(below,BVHTree) else [bv1(q) for q in below]; mw=o.matrix_world.copy(); W=[mw@v.co for v in o.data.vertices if v.index%every==0]; best=None; dn=V((0,0,-1))
    lo=[min(w[i] for w in W) for i in(0,1)]; hi=[max(w[i] for w in W) for i in(0,1)]
    for t in T:
        for w in W:
            h=t.ray_cast(V((w.x,w.y,.5)),dn)[0]
            if h is not None and (best is None or h.z-w.z>best): best=h.z-w.z
    if best is not None: o.location.z+=best+gap
    upd(); return o
def place(o,x,y,rz=0.,z=None,tilt=(0,0)): o.location=(x,y,slabz(x,y) if z is None else z); o.rotation_euler=(tilt[0],tilt[1],rz); return o

m=M('吧台面_老漆'); dif=m.tex('bar_diff.jpg'); r_=m.sep(m.tex('bar_rhl.jpg',True)); fine=m.noi(900,3,.6,st=(1,3,1)); hair=m.noi(60,3,.6,st=(1,26,1)); sc1=m.noi(35,2,.4,st=(1,70,1))
ro=m.ma('ADD',r_[0],m.ma('MULTIPLY',m.ma('SUBTRACT',fine,.5),.16)); ro=m.ma('ADD',ro,m.ma('MULTIPLY',m.rng(sc1,.62,.72),.09)); ro=m.ma('MAXIMUM',ro,.055)
h=m.ma('ADD',r_[1],m.ma('MULTIPLY',fine,.016)); h=m.ma('ADD',h,m.ma('MULTIPLY',hair,.03)); h=m.ma('ADD',h,m.ma('MULTIPLY',m.noi(28,3,.5),.10)); nb=m.bump(h,.0016)
col=m.mul(m.ma('MULTIPLY',m.rng(hair,.35,.62),.35),dif,(.55,.46,.40))
keep=m.ma('SUBTRACT',1.,r_[2]); TOPM=m.end(m.pr(color=col,rough=ro,nrm=nb,ior=1.5,coat=m.ma('MULTIPLY',keep,.45),coatr=m.ma('MULTIPLY',ro,.62)))
def slab(name,x0,x1,nx,u0):
    prof=[(YB,-TH,0.),(YB,-TH*.5,TH*.5),(YB,-.002,TH-.002),(YB-.0006,-.0006,TH-.0006)]; y=YB-.002; n=40; yn=YF+RB
    for i in range(n+1): q=y+(yn-y)*(i/n)**.85; prof.append((q,0,TH+YB-q))
    for i in range(1,21): a=i/20*pi; prof.append((yn-RB*math.sin(a),-RB+RB*math.cos(a),TH+YB-yn+RB*a))
    prof+=[(YB*.5,-TH,.79),(YB,-TH,.80)]; k=len(prof); vs=[];fs=[];uv=[]
    for i in range(nx+1):
        x=x0+(x1-x0)*i/nx
        for (y,z,s) in prof:
            if z>-.001: z+=slabz(x,y)
            elif y<yn:
                w=max(0,(z+RB*1.4)/(RB*1.4)); z+=slabz(x,y)*w; nk=MN.noise((x*42,y*60,z*60)); y+=.0011*max(0,nk-.18)*2.2+.0004*MN.noise((x*9,z*30,1)); z-=.0010*max(0,nk-.25)*2
            vs.append((x,y,z))
    for i in range(nx):
        for j in range(k-1):
            a=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]; fs.append([p*k+q for p,q in a]); uv+=[(u0+((x1-x0)*p/nx)/L,1-prof[q][2]/.8) for p,q in a]
    for i,fl in((0,True),(nx,False)):
        f=[i*k+j for j in range(k-1)]; f=f[::-1] if fl else f; fs.append(f); uv+=[(u0+((x1-x0)*i/nx)/L,1-prof[(q%k)][2]/.8) for q in f]
    return mk(name,vs,fs,TOPM,uvs=uv,parent=ROOT)
TOP=slab('台面',-L/2,L/2,230,0.); slab('台面_接右',L/2+.0004,1.505,50,0.03); slab('台面_接左',-1.505,-L/2-.0004,50,1-.705/L-.05)
TB=bvh_of([TOP])

m=M('烘焙咖啡豆'); rn=m.rand(); n1=m.noi(420,4,.6); n2=m.noi(1600,2,.5); g=m.sep(m.N('VertexColor',layer_name='沟').outputs[0])[0]
c=m.mix(n1,(.030,.0125,.0060),(.085,.036,.016)); c=m.mul(m.ma('MULTIPLY',rn,.6),c,(.45,.40,.38)); c=m.mix(m.ma('MULTIPLY',g,m.rng(n1,.35,.6)),c,(.26,.15,.075))
BEANM=m.end(m.pr(color=c,rough=m.ma('ADD',.30,m.ma('MULTIPLY',n1,.25)),nrm=m.bump(m.ma('ADD',n1,m.ma('MULTIPLY',n2,.4)),.0003),coat=.25,coatr=.2))
def beanmesh(k):
    r=random.Random(k); A,B,C1,C2=.0056*r.uniform(.92,1.08),.0041*r.uniform(.93,1.06),.0033,.0017; nu,nv=30,18; rows=[]
    vs=[];gv=[]
    for j in range(1,nv):
        t=j/nv*pi
        for i in range(nu):
            p=i/nu*2*pi; y=B*math.sin(t)*math.cos(p); zz=math.sin(t)*math.sin(p); x=A*math.cos(t); s=1+.05*MN.noise((x*300+k*7,y*300,zz*2)); z=(C1 if zz>0 else C2)*zz
            gr=0
            if zz<0: d=abs(y-.00055*math.sin(x*480)); gr=math.exp(-(d/.00050)**2)*min(1,(1-abs(x)/A)*5); z+=.0013*gr; z+=.00025*math.exp(-((d-.0012)/.0005)**2)*-1
            vs.append((x*s,y*s,z*s)); gv.append(gr)
    vs+=[(A,0,0),(-A,0,0)]; gv+=[0,0]; fs=[]
    for j in range(nv-2):
        for i in range(nu): fs.append([j*nu+i,(j+1)*nu+i,(j+1)*nu+(i+1)%nu,j*nu+(i+1)%nu])
    e=(nv-2)*nu; fs+=[[(nv-1)*nu,i,(i+1)%nu] for i in range(nu)]+[[(nv-1)*nu+1,e+(i+1)%nu,e+i] for i in range(nu)]
    me=mk(f'豆网格{k}',vs,fs,BEANM,obj=False); b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    a=me.color_attributes.new('沟','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.repeat(np.asarray(gv,np.float32),4)); return me
BEANS=[beanmesh(k) for k in range(5)]

G=D.node_groups.new('酒面_涟漪','GeometryNodeTree'); I=G.interface
I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); SK={}
for n,dv in(('涟漪',.05),('晃X',0.),('晃Y',0.),('相',0.),('半径',.0215)): q=I.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat'); q.default_value=dv; SK[n]=q.identifier
I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
def gn(t,_i=None,**k):
    n=G.nodes.new(t)
    for a,b in k.items(): setattr(n,a,b)
    for a,b in (_i or {}).items(): (G.links.new(b,n.inputs[a]) if hasattr(b,'links') else setattr(n.inputs[a],'default_value',b))
    return n
def gm(op,a,b=0.,c=0.): return gn('ShaderNodeMath',{0:a,1:b,2:c},operation=op).outputs[0]
gi=gn('NodeGroupInput').outputs; go=gn('NodeGroupOutput'); sub=gn('GeometryNodeSubdivisionSurface',{'Mesh':gi['Geometry'],'Level':1}); xyz=gn('ShaderNodeSeparateXYZ',{0:gn('GeometryNodeInputPosition').outputs[0]}).outputs
r=gm('SQRT',gm('ADD',gm('MULTIPLY',xyz[0],xyz[0]),gm('MULTIPLY',xyz[1],xyz[1]))); fr=gm('ADD',gn('GeometryNodeInputSceneTime').outputs['Frame'],gm('MULTIPLY',gi['相'],7.)); kr=gm('MULTIPLY',r,2*pi/.0042); wt=gm('MULTIPLY',fr,.92)
w1=gm('COSINE',gm('SUBTRACT',kr,wt)); w2=gm('MULTIPLY',gm('COSINE',gm('ADD',gm('MULTIPLY',kr,1.27),gm('MULTIPLY',fr,1.31))),.38)

azi=gm('ARCTAN2',xyz[1],xyz[0]); az=gm('ADD',1.,gm('MULTIPLY',gm('SINE',gm('ADD',gm('MULTIPLY',azi,2.),gi['相'])),.22))
dec=gm('DIVIDE',1.,gm('ADD',1.,gm('MULTIPLY',r,75.))); wall=gm('SUBTRACT',1.,gm('POWER',gm('MINIMUM',gm('DIVIDE',r,gi['半径']),1.),8.))
hgt=gm('MULTIPLY',gm('MULTIPLY',gm('ADD',w1,w2),gm('MULTIPLY',dec,az)),gm('MULTIPLY',wall,gm('MULTIPLY',gi['涟漪'],.00042))); tl=gm('ADD',gm('MULTIPLY',xyz[0],gi['晃X']),gm('MULTIPLY',xyz[1],gi['晃Y']))
off=gn('ShaderNodeCombineXYZ',{2:gm('ADD',hgt,tl)}).outputs[0]; sp=gn('GeometryNodeSetPosition',{'Geometry':sub.outputs[0],'Offset':off}); G.links.new(sp.outputs[0],go.inputs[0])

CH=.060
def cup(i,x,y):
    r=random.Random(100+i); E=link(D.objects.new(f'杯_{i+1:02d}',None),ROOT); E.empty_display_size=.03; E.location=(x,y,slabz(x,y)); E.rotation_euler=(0,0,r.uniform(0,6.28))
    E['涟漪']=0.; E['晃X']=0.; E['晃Y']=0.
    for k,mx in(('涟漪',3.),('晃X',.3),('晃Y',.3)): E.id_properties_ui(k).update(min=-mx if k!='涟漪' else 0.,max=mx,soft_min=-mx if k!='涟漪' else 0.,soft_max=mx)
    ch=CH+r.uniform(-.0006,.0006); bt=.0112+r.uniform(-.0012,.0010); F=r.uniform(.0375,.0445); seg=56
    ro=lambda z:.0220+.00175*z/ch; ri=lambda z:ro(z)-(.0025-.0008*z/ch); zc=F+.0010
    o=[(.004,.0011),(.012,.0010),(.0170,.0007),(.0184,.0002),(.0192,0.),(.0203,.00015),(.0213,.0007),(.0219,.0018)]+[(ro(z),z) for z in(.0035,.006,.012,.020,.028,.036,.044,.052,ch-.0024)]
    rm=(ro(ch)+ri(ch))/2;rw=(ro(ch)-ri(ch))/2; o+=[(rm+rw*math.cos(a),ch-.0011+.0011*math.sin(a)) for a in(.35,.85,1.35,1.8,2.3,2.8)]
    inn=[(ri(z),z) for z in(ch-.0024,.052,zc+.0035,zc)]; k=len(o)+len(inn)-1
    f=.0050; b0=ri(bt+f); inn2=[(ri(z),z) for z in np.linspace(zc-.002,bt+f,8)]+[(b0-f+f*math.cos(a),bt+f-f*math.sin(a)) for a in(.3,.6,.9,1.2,1.5)]+[(b0*.55,bt+.0002),(b0*.25,bt+.0005)]
    prof=o+inn+inn2; rows=[]; sd=r.uniform(0,99); e1,e2,p1=r.uniform(-.00012,.00012),r.uniform(0,.00010),r.uniform(0,6)
    for q,(rr,z) in enumerate(prof):
        row=[]
        for s in range(seg):
            a=s*2*pi/seg; d=(.00010*MN.noise((math.cos(a)*1.6+sd,math.sin(a)*1.6,z*55+(9 if q>=len(o)+3 else 0)))+e1*math.cos(2*a+p1)*min(1,z/.03))
            if q<len(o)-6: d+=.00009*(math.exp(-(((a-1.1+pi)%(2*pi)-pi)/.03)**2)+math.exp(-(((a-1.1)%(2*pi)-pi)/.03)**2))
            zz=z+(.00016*math.cos(a+p1)+.00012*MN.noise((math.cos(a)*2,math.sin(a)*2,sd)) if z>ch-.004 else 0); row.append(((rr+d)*math.cos(a),(rr+d)*math.sin(a),zz))
        rows.append(row)
    g=rings(rows,seg,mrow=[0]*k+[1]*(len(prof)-k),uoff=r.random());

    gp=mk(f'杯_{i+1:02d}_杯',*g[:2],[GLASS,GL_IN],mi=g[3],uvs=g[2],parent=E); gp['空']=0.
    if i in(2,7,11):
        a0=r.uniform(0,6.28)
        for v in gp.data.vertices:
            if v.co.z>ch-.004: d=V((v.co.x-rm*math.cos(a0),v.co.y-rm*math.sin(a0))).length; v.co.z-=.0011*math.exp(-(d/.0022)**2)
    P=[ball((r.uniform(-.012,.012),r.uniform(-.012,.012),r.uniform(.0035,bt-.003)),r.uniform(.00016,.00055),2,(1,1,r.uniform(.6,1.3))) for q in range(r.choice((1,2,2,3,4)))]
    b=joinmesh(P); mk(f'杯_{i+1:02d}_玻璃气泡',*b[:2],GBUB,parent=E)

    nf=(2,3,1,2,3,2,1,3,2,0,2,3,1,2)[i]; fl=[]; ang=r.uniform(0,6.28); R0=ri(F); beans=[]
    for q in range(3):
        o_=link(D.objects.new(f'杯_{i+1:02d}_豆{q+1}',BEANS[r.randrange(5)]),E); o_.scale=(r.uniform(.94,1.08),)*3; yaw=r.uniform(0,6.28)
        if q<nf:
            if nf==1: px,py=(R0-.0052)*math.cos(ang),(R0-.0052)*math.sin(ang); yaw=ang+pi/2+r.uniform(-.3,.3)
            else: a=ang+q*(2*pi/nf)+r.uniform(-.2,.2); rr=.0052 if nf==2 else .0066; sx,sy=((R0-.0135)*math.cos(ang*1.7),(R0-.0135)*math.sin(ang*1.7)) if nf==2 else (0.0025*math.cos(ang),.0025*math.sin(ang)); px,py=sx+rr*math.cos(a),sy+rr*math.sin(a); yaw=a+pi/2+r.uniform(-.35,.35)
            z=F-.0004+r.uniform(-.0004,.0003); o_.location=(px,py,z); o_.rotation_euler=((0 if r.random()<.55 else pi)+r.uniform(-.2,.2),r.uniform(-.16,.16),yaw); fl.append((px,py,yaw))
            dv=o_.driver_add('location',2).driver; dv.type='SCRIPTED'
            for nm,idd,pth in(('a',ROOT,'["涟漪"]'),('b',E,'["涟漪"]')): v=dv.variables.new(); v.name=nm; v.targets[0].id=idd; v.targets[0].data_path=pth
            dv.expression=f'{z:.6f}+(a+b)*0.00022*sin(frame*0.92+{r.uniform(0,6):.2f})'
        else:
            for t_ in range(200):
                a=r.uniform(0,6.28); rr=r.uniform(0,R0-.0075); px,py=rr*math.cos(a),rr*math.sin(a)
                if all(math.hypot(px-c[0],py-c[1])>.0092 for c in beans): break
            beans.append((px,py)); o_.location=(px,py,bt+.0022); o_.rotation_euler=((0 if r.random()<.5 else pi)+r.uniform(-.12,.12),r.uniform(-.1,.1),yaw)
            if abs(o_.rotation_euler.x)>2: o_.location.z=bt+.0037

    nr,ns=24,40; Rl=ri(zc)+.00012; rows=[]
    def men(x,y,rr):
        z=F+.0011*math.exp(-max(0,Rl-rr)/.0013)
        for (bx,by,yw) in fl:
            dx,dy=x-bx,y-by; u=(dx*math.cos(yw)+dy*math.sin(yw))/.0056; v=(-dx*math.sin(yw)+dy*math.cos(yw))/.0041; d=(math.hypot(u,v)-1)*.0046; z+=.00055*math.exp(-max(0,d)/.0011) if d>-.0005 else .00055
        return z
    for j in range(1,nr+1):
        t=j/nr; rr=Rl*(t if t<.8 else .8+.2*(1-(1-(t-.8)/.2)**1.7)); rows.append([(rr*math.cos(s*2*pi/ns),rr*math.sin(s*2*pi/ns),men(rr*math.cos(s*2*pi/ns),rr*math.sin(s*2*pi/ns),rr)) for s in range(ns)])
    g=rings(rows,ns,closed0=True,closed1=False,flip=True); lq=mk(f'杯_{i+1:02d}_酒',*g[:2],LIQ,parent=E); lq.data.vertices[-1].co.z=men(0,0,0)
    md=lq.modifiers.new('涟漪','NODES'); md.node_group=G; md.properties.inputs[SK['相']]  if False else None
    getattr(md.properties.inputs,SK['相']).value=r.uniform(0,6.28); getattr(md.properties.inputs,SK['半径']).value=Rl
    for n in('涟漪','晃X','晃Y'):
        dv=lq.driver_add(f'modifiers["涟漪"].properties.inputs.{SK[n]}.value').driver; dv.type='SCRIPTED'
        for nm,idd in(('a',ROOT),('b',E)): v=dv.variables.new(); v.name=nm; v.targets[0].id=idd; v.targets[0].data_path=f'["{n}"]'
        dv.expression='a+b'

    P=[]
    for c in range(r.choice((2,3,4))):
        a=r.uniform(0,6.28)
        for q in range(r.randint(2,7)): a+=r.uniform(.035,.12); s=r.lognormvariate(-7.75,.35); s=min(.0008,s); P.append(ball(((R0-s*.9)*math.cos(a),(R0-s*.9)*math.sin(a),F+.0006-s*.35),s,1))
    for (bx,by,yw) in fl:
        for q in range(r.randint(2,6)):
            a=r.uniform(0,6.28); u,v=.0060*math.cos(a),.0045*math.sin(a); s=min(.0006,r.lognormvariate(-8.0,.35)); X_,Y_=bx+u*math.cos(yw)-v*math.sin(yw),by+u*math.sin(yw)+v*math.cos(yw)
            if math.hypot(X_,Y_)<R0-.001: P.append(ball((X_,Y_,F+.0002-s*.3),s,1))
    for (bx,by) in beans:
        for q in range(5): a=r.uniform(0,6.28); P.append(ball((bx+.0045*math.cos(a),by+.0035*math.sin(a),bt+r.uniform(.002,.0052)),r.uniform(.00012,.0003),1))
    for q in range(6): a,rr=r.uniform(0,6.28),r.uniform(0,.018); P.append(ball((rr*math.cos(a),rr*math.sin(a),r.uniform(bt+.004,F-.002)),r.uniform(.0001,.00022),1))
    b=joinmesh(P); mk(f'杯_{i+1:02d}_细泡',*b[:2],LBUB,parent=E)
    return E,gp,(lq)
ROOT['涟漪']=.06; ROOT['晃X']=0.; ROOT['晃Y']=0.; ROOT.id_properties_ui('涟漪').update(min=0.,max=3.,soft_max=1.5)
CUP=[cup(i,*c) for i,c in enumerate(CUPS)]

BGL=clear('酒瓶玻璃',IG,(.975,1,.985),True,.35,1.6); BGI=clear('酒瓶玻璃_贴酒面',1.5,(1,1,1),False,.7,0,1.,inter=IG/IL)
m=M('酒标纸'); t=m.tex('labels.jpg'); LAB=m.end(m.pr(color=t,rough=m.ma('ADD',.42,m.ma('MULTIPLY',m.noi(300,3),.2)),nrm=m.bump(m.ma('ADD',m.noi(70,3),m.ma('MULTIPLY',m.noi(1500,2),.3)),.00025),spec=.35))
m=M('瓶盖铝'); n=m.noi(180,4); ALU=m.end(m.pr(color=m.mix(m.rng(n,.45,.65),(.62,.43,.17),(.44,.29,.11)),metal=1.,rough=m.ma('ADD',.24,m.ma('MULTIPLY',n,.25)),nrm=m.bump(m.noi(900,3),.00006)))
m=M('糖渍'); n=m.noi(2600,3,.7); v_=m.N('TexVoronoi',{'Vector':m.co(),'Scale':2200.}).outputs[0]; SUG=m.end(m.pr(color=(.86,.80,.66),rough=m.ma('ADD',.12,m.ma('MULTIPLY',n,.5)),trans=.55,ior=1.49,sss=.4,sssr=(.002,.0016,.001),ssss=1.,nrm=m.bump(m.ma('ADD',v_,n),.00035)))
BP=[(.0385,.004),(.0392,.008),(.0392,.150),(.0390,.158),(.0378,.170),(.0345,.184),(.0285,.198),(.0215,.211),(.0165,.224),(.0146,.238),(.0141,.252),(.0141,.258),(.0160,.2595),(.0163,.2625),(.0160,.2650),(.0138,.2660)]+[(.01345,.2675+q*.0014) for q in range(3)]
def bottle(k,x,y,rz,F,uvbox,neck,capon):
    E=link(D.objects.new(f'酒瓶_{k}',None),ROOT); E.location=(x,y,slabz(x,y)); E.rotation_euler=(0,0,rz); seg=72; r=random.Random(k)
    th=.0024; o=[(.006,.0040),(.018,.0034),(.028,.0018),(.0325,.0004),(.0350,0.),(.0372,.0010)]+BP
    for q in range(4): z=.2705+q*.0030; o+=[(.01345,z),(.0143,z+.0008),(.0143,z+.0014),(.01345,z+.0022)]
    zt=.2840; o+=[(.0134,zt-.0012),(.0131,zt-.0003),(.0124,zt),(.0112,zt),(.0104,zt-.0005),(.0101,zt-.0018)]; k0=len(o)
    rin=lambda z:np.interp(z,[p[1] for p in BP],[p[0] for p in BP])-th if z<.262 else .0101
    zz=sorted({.275,.262,.252,.238,.224,.211,.198,.184,.170,.158,F+.0016,F+.0035,.12,.09,.06,.03,.014},reverse=True); inn=[(rin(z),z) for z in zz]; inn+=[(.0340,.0090),(.0300,.0066),(.020,.0072),(.008,.0084)]
    prof=o+inn; js=k0+zz.index(F+.0016); rows=[]
    for q,(rr,z) in enumerate(prof):
        row=[]
        for s in range(seg): a=s*2*pi/seg; d=.00022*MN.noise((math.cos(a)*1.3+k*5,math.sin(a)*1.3,z*22+(5 if q>=k0 else 0)))*min(1,rr/.03)+(.00012*math.exp(-(((a)%pi-1.0)/.02)**2) if q<k0 else 0); row.append(((rr+d)*math.cos(a),(rr+d)*math.sin(a),z))
        rows.append(row)
    g=rings(rows,seg,mrow=[0]*js+[1]*(len(prof)-js)); bo=mk(f'酒瓶_{k}_瓶',*g[:2],[BGL,BGI],mi=g[3],uvs=g[2],parent=E); bo['空']=0.
    Rl=rin(F)+.0001; rw=[[(rr*math.cos(s*2*pi/64),rr*math.sin(s*2*pi/64),F+.0016*math.exp(-(Rl-rr)/.0016)) for s in range(64)] for rr in [Rl*(q/14) for q in range(1,12)]+[Rl-.003,Rl-.0018,Rl-.0009,Rl-.0003,Rl]]; g=rings(rw,64,closed1=False,flip=True); mk(f'酒瓶_{k}_酒',*g[:2],LIQ,parent=E)

    def label(nm,z0,z1,half,uv,rad,seed,lift=.0):
        nx,ny=40,18; vs=[];uvs=[];fs=[]
        for j in range(ny+1):
            for i in range(nx+1):
                u,v=i/nx,j/ny; a=-pi/2+(u-.5)*2*half; z=z0+(z1-z0)*v; w=.00012+.00013*max(0,MN.noise((u*7+seed,v*5,seed*2.))); c=math.hypot(1-u,(1-v)*(z1-z0)/(2*half*rad)); w+=lift*max(0,1-c/.20)**2; w+=lift*.35*max(0,1-math.hypot(u,v)/.12)**2; rr=rad(z)+w if callable(rad) else rad+w; vs.append((rr*math.cos(a),rr*math.sin(a),z))
        for j in range(ny):
            for i in range(nx): a=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; fs.append([q*(nx+1)+p for p,q in a]); uvs+=[(uv[0]+(uv[2]-uv[0])*p/nx,uv[1]+(uv[3]-uv[1])*q/ny) for p,q in a]
        o=mk(nm,vs,fs,LAB,uvs=uvs,parent=E); s=o.modifiers.new('厚','SOLIDIFY'); s.thickness=.00011; s.offset=1; return o
    label(f'酒瓶_{k}_标',.045,.117,.092/2/.0393*1.0,uvbox,.0392,k,.004 if k==1 else .0015)
    b=label(f'酒瓶_{k}_背标',.050,.092,.70,(900/2048,14/1024,1760/2048,304/1024),.0392,k+7,.002); b.rotation_euler.z=pi
    if neck: label(f'酒瓶_{k}_颈标',.2395,.2505,2.6,(0,164/1024,860/2048,304/1024),.01455,k+3,.001)

    sg=72; c=[(.004,.0166),(.0135,.0166),(.0150,.0161),(.0156,.0150),(.0157,.0140)]; rows=[[(q[0]*math.cos(s*2*pi/sg),q[0]*math.sin(s*2*pi/sg),q[1]) for s in range(sg)] for q in c]
    for z in(.0132,.0060): rows.append([((.0157-(.0005 if s%2 else 0))*math.cos(s*2*pi/sg),(.0157-(.0005 if s%2 else 0))*math.sin(s*2*pi/sg),z) for s in range(sg)])
    for rr,z in((.0157,.0052),(.0153,.0046),(.0157,.0040),(.0158,.0003),(.0154,0),(.0151,.0004),(.0149,.0060),(.0147,.0156),(.004,.0158)): rows.append([(rr*math.cos(s*2*pi/sg),rr*math.sin(s*2*pi/sg),z) for s in range(sg)])
    g=rings(rows,sg,flip=True); cp=mk(f'酒瓶_{k}_盖',*g[:2],ALU,parent=E if capon else ROOT,uvs=g[2])
    if capon: cp.location=(0,0,.2690)
    else: cp.rotation_euler=(math.radians(97),0,.7); cp.location=(-.052,-.045,.02); settle(cp,TB)

    nt,nz=110,70; r2=random.Random(k*13); dr=[(r2.uniform(-pi,pi),r2.uniform(.012,.055),r2.uniform(.05,.16)) for q in range(6 if not capon else 2)]; zt0=zt if not capon else .2675; vs=[];keep=[]
    def rad_o(z): return float(np.interp(z,[p[1] for p in o[4:k0-3]],[p[0] for p in o[4:k0-3]]))
    for j in range(nz+1):
        z=zt0+.0002-j/nz*.062
        for i in range(nt):
            a=i*2*pi/nt-pi; t=.0011*(MN.noise((math.cos(a)*3+k,math.sin(a)*3,z*260))+.25)*max(0,1-(zt0-z)/.011) if not capon else .0006*MN.noise((math.cos(a)*4,math.sin(a)*4,z*300))*max(0,1-(zt0-z)/.008)
            for (da,dl,dw) in dr:
                x_=((a-da+pi)%(2*pi)-pi)+.10*MN.noise((z*90,da,0)); l=(zt0-z)/dl
                if l<1.06: w=dw*(1.0-.35*l+(.55*math.exp(-((l-.95)/.10)**2))); t=max(t,(.00055+.0009*math.exp(-((l-.95)/.09)**2))*max(0,1-(x_/w)**2)**.5-.0001)
            t+=.00012*MN.noise((a*30,z*2500,k)) if t>0 else 0; rr=rad_o(z)+max(t,-.0002); vs.append((rr*math.cos(a),rr*math.sin(a),z)); keep.append(t>.00004)
    fs=[]
    for j in range(nz):
        for i in range(nt):
            f=[j*nt+i,(j+1)*nt+i,(j+1)*nt+(i+1)%nt,j*nt+(i+1)%nt]
            if any(keep[q] for q in f): fs.append(f)
    used=sorted({q for f in fs for q in f}); mp={q:i for i,q in enumerate(used)}; mk(f'酒瓶_{k}_糖渍',[vs[q] for q in used],[[mp[q] for q in f] for f in fs],SUG,parent=E)
    return E
bottle(1,*BOT[0],.088,(0,324/1024,860/2048,1),True,False); bottle(2,*BOT[1],.156,(900/2048,324/1024,1760/2048,1),False,True)

AMB=clear('琥珀玻璃',IG,(.93,.62,.27),True,.30,2.5)
def tray():
    seg=176; H_=.034; o=[(.010,.0016),(.040,.0014),(.050,.0006),(.054,0),(.0575,.0010),(.0590,.0040),(.0605,.012),(.0622,.022),(.0632,H_-.004),(.0628,H_-.0016),(.0612,H_-.0003),(.0590,H_),(.0560,H_),(.0540,H_-.0004),(.0526,H_-.0020),(.0510,H_-.007),(.0485,.020),(.0455,.0135),(.040,.0105),(.030,.0100),(.012,.0102)]; rows=[]
    for q,(rr,z) in enumerate(o):
        row=[]
        for s in range(seg):
            a=s*2*pi/seg; d=0
            if 4<q<9: d=-.0011*abs(math.sin(a*11))**.6*(1 if q<8 else .3)
            zz=z
            if 7<q<16: x_=((a+pi/4)%(pi/2)-pi/4)*.057; zz=min(z,H_-.0062+ (0 if abs(x_)>.0052 else -math.sqrt(max(0,.0052**2-x_*x_))*.55+.0) if abs(x_)<.0052 else z) if abs(x_)<.0066 else z
            row.append(((rr+d)*math.cos(a),(rr+d)*math.sin(a),zz))
        rows.append(row)
    g=rings(rows,seg,uvscale=6.6); return mk('烟灰缸',*g[:2],AMB,uvs=g[2],parent=ROOT)
TR=place(tray(),*TRAY,.35); TR.location.z+=.0004
m=M('烟灰'); n=m.noi(260,5,.65); n3=m.noi(1300,3,.6); c=m.mix(m.rng(n,.38,.62),(.035,.032,.030),(.36,.345,.325)); c=m.mul(.6,c,m.mix(n3,(.45,.44,.42),(1.,1.,1.))); ASH=m.end(m.pr(color=c,rough=.95,spec=.15,nrm=m.bump(m.ma('ADD',n3,m.ma('MULTIPLY',n,.7)),.0006)))
vs=[];nr,ns=26,72; rows=[]
for j in range(1,nr+1): rr=.0425*j/nr; rows.append([(rr*math.cos(s*2*pi/ns),rr*math.sin(s*2*pi/ns),(.0104 if rr<.038 else .0104+(rr-.038)*.8)+max(-.0008,.0042*(1-(rr/.044)**2)*(.35+1.1*MN.noise((rr*math.cos(s*2*pi/ns)*60,rr*math.sin(s*2*pi/ns)*60,4)))+.0014*MN.noise((rr*math.cos(s*2*pi/ns)*260,rr*math.sin(s*2*pi/ns)*260,1)))) for s in range(ns)])
g=rings(rows,ns,closed0=True,closed1=False,flip=True); ASHO=mk('烟灰_缸底',*g[:2],ASH,parent=TR)
P=[]
for q in range(90): a,rr=R.uniform(0,6.28),R.uniform(0,.036); P.append(ball((rr*math.cos(a),rr*math.sin(a),.0125+R.uniform(0,.002)),R.lognormvariate(-7.1,.5),1,(1.4,.9,.45),.9,q))
b=joinmesh(P); ASHF=mk('烟灰_碎片',*b[:2],ASH,parent=TR)
m=M('烟嘴纸'); vo=m.N('TexVoronoi',{'Vector':m.co(),'Scale':900.},feature='DISTANCE_TO_EDGE').outputs[0]; n=m.noi(500,3); c=m.mix(m.rng(n,.52,.66),(.62,.33,.12),(.78,.52,.26)); c=m.mul(m.ma('MULTIPLY',m.noi(120,3),.5),c,(.72,.58,.45)); TIP=m.end(m.pr(color=c,rough=.5,nrm=m.bump(m.noi(400,4),.0002)))
m=M('烟纸'); c=m.mul(m.rng(m.noi(140,4),.5,.75,0.,.55),(.82,.80,.75),(.72,.58,.40)); w_=m.N('TexWave',{'Vector':m.co(),'Scale':900.,'Distortion':.6}).outputs[1]; PAP=m.end(m.pr(color=c,rough=.7,sss=.25,sssr=(.002,.0015,.001),ssss=.5,nrm=m.bump(m.ma('ADD',m.ma('MULTIPLY',w_,.15),m.noi(350,4)),.00025)))
m=M('烟焦边'); CHAR=m.end(m.pr(color=m.mix(m.noi(900,3),(.008,.006,.005),(.085,.045,.020)),rough=.85,nrm=m.bump(m.noi(1200,3),.0003)))
m=M('滤嘴芯'); FIL=m.end(m.pr(color=m.mix(m.noi(900,3),(.62,.47,.26),(.40,.24,.10)),rough=.9,nrm=m.bump(m.noi(2500,2),.0003)))
m=M('烟头_红'); em=m.noi(700,4,.7); at=m.N('Attribute',attribute_type='OBJECT',attribute_name='红').outputs['Fac']; k_=m.rng(em,.40,.62); EMB=m.end(m.pr(color=(.03,.015,.01),rough=.9,em=m.mix(k_,(.75,.035,.004),(1.,.30,.045)),es=m.ma('MULTIPLY',at,m.ma('ADD',.8,m.ma('MULTIPLY',k_,9.))),nrm=m.bump(em,.0005)))
def cig(nm,paper,burnt=.002,ash=0.,bend=0.,crush=0.,seed=0,ember=False,filt=.021):
    """render script"""
    r=.00395; seg=20; L0=filt+paper; xs=[0,.0003]+list(np.linspace(.002,filt,8))+[filt+.0001]+list(np.linspace(filt+.002,L0,max(3,int(paper/.0022)))); mt=[0]*9+[1]*(len(xs)-10)
    e=L0; ex=[e+burnt*.4,e+burnt]; xs+=ex; mt+=[2,2]
    if ember: q=list(np.linspace(L0+burnt+.0006,L0+burnt+.0040,6)); xs+=q; mt+=[4]*6
    if ash: q=list(np.linspace(xs[-1]+.0008,xs[-1]+ash,16)); xs+=q; mt+=[3]*16
    rows=[]
    for j,x in enumerate(xs):
        k=r
        if x<filt*.5: k*=1-.06*(1-x/(filt*.5))
        mm=mt[min(j,len(mt)-1)] if j else 0
        if j==0:k*=.93
        row=[]
        for s in range(seg):
            a=s*2*pi/seg; f=1.; w=0
            if mm==3: f=.93+.16*MN.noise((x*420,math.cos(a)*1.4,math.sin(a)*1.4+seed))-.30*max(0,(x-xs[-1]+.0022)/.0022);
            if mm==4: f=.95+.10*MN.noise((x*900,math.cos(a)*3,math.sin(a)*3))
            cr=crush*(math.sin(x*330+seed)*.5+MN.noise((x*160,seed,0))); y=k*f*math.cos(a)*(1+cr*.35); z=k*f*math.sin(a)*(1-abs(cr)*.55)+crush*.0012*MN.noise((x*230,math.cos(a)*2,seed+3.))
            jag=.0010*MN.noise((math.cos(a)*2.5,math.sin(a)*2.5,seed+8)) if mm==2 else 0
            th=bend*max(0,(x-filt*.7))/max(.01,xs[-1]); xx=x+jag; row.append((xx*1.-(1-math.cos(th))*(x-filt*.7)*.9 if bend else xx,y,z+math.sin(th)*(x-filt*.7)*.8 if bend else z))
        rows.append(row)
    g=rings(rows,seg); mi=[]; nq=(len(rows)-1)*seg
    for j in range(len(rows)-1): mi+=[mt[min(j,len(mt)-1)]]*seg
    mi+=[5]*seg+[3 if ash else 2]*seg

    o=mk(nm,g[0],g[1],[TIP,PAP,CHAR,ASH,EMB,FIL],mi=mi,parent=ROOT); b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free(); return o
upd(); TV=[TR,ASHO]
def intray(o,ax,ay,rz,tilt,below):
    w=TR.matrix_world@V((ax,ay,.02)); o.location=w; o.rotation_euler=(0,tilt,rz); return settle(o,below)
stack=[TR,ASHO,TOP]
for q,(ax,ay,rz,ti,pp,be,cr) in enumerate(((-.020,.012,.5,-.10,.006,.35,.55),(.010,.022,2.3,-.14,.010,-.2,.35),(.018,-.012,4.0,-.06,.004,.6,.7),(-.004,-.020,1.2,-.16,.013,.15,.25),(-.026,-.016,5.2,-.10,.003,.3,.8),(.004,.006,3.2,-.22,.008,.5,.5),(-.010,.028,-.35,-.18,.016,-.3,.3))):
    o=cig(f'烟头_{q+1}',pp,.0022,0,be,cr,q+2); intray(o,ax,ay,rz,ti,stack); stack.append(o)
LIT=cig('烟_点着',.030,.0016,.0115,.05,.03,31,True); LIT['红']=1.0; LIT.id_properties_ui('红').update(min=0.,max=4.)

na=.35+pi*1.5; d_=V((math.cos(na),math.sin(na),0)); c_=V((*TRAY,0)); st=c_+d_*.0905; LIT.rotation_euler=(0,.13,na+pi); LIT.location=(st.x,st.y,.05); settle(LIT,[TR],.0)
e=link(D.objects.new('烟_冒烟点',None),LIT); e.location=(.021+.030+.0016+.004,0,.004); e.empty_display_size=.01

m=M('火柴杆'); MW=m.end(m.pr(color=m.mix(m.noi(80,4,st=(1,12,12)),(.60,.42,.22),(.76,.60,.38)),rough=.75,nrm=m.bump(m.noi(200,3,st=(1,14,14)),.0002)))
m=M('火柴头'); MH=m.end(m.pr(color=m.mix(m.noi(500,3),(.30,.018,.012),(.42,.05,.03)),rough=.7,nrm=m.bump(m.noi(1500,3),.0004)))
m=M('印刷纸板'); MISC=m.end(m.pr(color=m.tex('misc.jpg'),rough=m.ma('ADD',.48,m.ma('MULTIPLY',m.noi(90,3),.2)),nrm=m.bump(m.noi(900,3),.00015),spec=.35))
def box(x0,x1,y0,y1,z0,z1,mi=0,uv=None,bev=0):
    vs=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; fs=[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]; u=uv or [None]*6; U=[]
    for q in u: a=q or (.8,.1,.82,.12); U+=[(a[0],a[1]),(a[2],a[1]),(a[2],a[3]),(a[0],a[3])]
    return vs,fs,U,[mi]*6
def match(l=.044,burn=0.,seed=0):
    r=random.Random(seed); n=14; s=.00105; vs=[];fs=[];mi=[]; rows=[]
    for j in range(n+1):
        x=l*j/n; b=max(0,(x-(l-burn))/max(burn,1e-6)) if burn else 0; k=s*(1-.35*b); cz=.0035*b*b; cy=.0015*b*b*r.choice((-1,1)) if j==n else .0010*b*b; rows.append([(x,cy+k*c,cz+k*d) for c,d in((-1,-1),(1,-1),(1,1),(-1,1))])
    vs=[p for q in rows for p in q]
    for j in range(n):
        for i in range(4): fs.append([j*4+i,(j+1)*4+i,(j+1)*4+(i+1)%4,j*4+(i+1)%4]); mi.append(2 if burn and l*(j+1)/n>l-burn*.9 else 0)
    fs+=[[0,1,2,3],[n*4+3,n*4+2,n*4+1,n*4]]; mi+=[0,2 if burn else 0]; e=rows[-1]; c=[sum(p[k] for p in e)/4 for k in range(3)]
    h=ball((c[0]-.0009,c[1],c[2]),.0017 if not burn else .0013,2,(1.35,1,1),.35,seed,2 if burn else 1); return joinmesh([(vs,fs,[(0,0)]*sum(map(len,fs)),mi),h])
def mobj(nm,part,mats,parent=ROOT,smooth=False,bev=0):
    o=mk(nm,part[0],part[1],mats,mi=part[3],uvs=part[2],parent=parent,smooth=smooth); b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free()
    if bev: q=o.modifiers.new('倒角','BEVEL'); q.width=bev; q.segments=2; q.limit_method='ANGLE'; o.data.shade_smooth(); o.modifiers.new('加权','WEIGHTED_NORMAL')
    return o
MB=link(D.objects.new('火柴盒',None),ROOT); place(MB,*MBOX); w2,d2,h2,t=.027,.0175,.0068,.0005; lid=(0,1-420/1024,640/1024,1); sd=(0,1-560/1024,640/1024,1-430/1024)
sl=[box(-w2,w2,-d2,d2,2*h2-t,2*h2,uv=[None,lid,sd,None,sd,None]),box(-w2,w2,-d2,d2,0,t),box(-w2,w2,-d2,-d2+t,t,2*h2-t,uv=[None,None,sd,None,sd,None]),box(-w2,w2,d2-t,d2,t,2*h2-t,uv=[None,None,sd,None,sd,None])]
mobj('火柴盒_套',joinmesh(sl),[MISC],MB,bev=.0003)
op=.026; a,b_=d2-t-.0004,2*h2-t-.0012; dr=[box(-w2+op,w2+op,-a,a,t+.0002,t+.0007),box(-w2+op,w2+op,-a,-a+t,t+.0007,b_),box(-w2+op,w2+op,a-t,a,t+.0007,b_),box(-w2+op,-w2+op+t,-a+t,a-t,t+.0007,b_),box(w2+op-t,w2+op,-a+t,a-t,t+.0007,b_)]; mobj('火柴盒_屉',joinmesh(dr),[MISC],MB,bev=.0002)
P=[]
for q in range(17): f=R.choice((1,1,1,-1)); P.append(xf(match(.043,0,q),Matrix.Translation((op-f*.0215,-.0135+(q%9)*.0034+R.uniform(-.0004,.0004),.0026+.0024*(q//9)+R.uniform(0,.0004)))@Matrix.Rotation(R.uniform(-.05,.05)+(0 if f>0 else pi),4,'Z')))
mobj('火柴_盒里',joinmesh(P),[MW,MH,CHAR],MB,smooth=False)
low=[TOP,TR]
for q,(x,y,rz,bn) in enumerate(((-.100,-.100,.4,0),(-.068,-.125,2.6,0),(-.138,-.120,1.9,.021),(-.165,-.105,-.4,.014),(-.338,-.075,.3,.030),(.015,-.105,2.9,0),(-.245,-.150,.2,.017))):
    o=mobj(f'火柴_{q+1}',match(.044,bn,q+50),[MW,MH,CHAR]); place(o,x,y,rz,.03); settle(o,low); low.append(o)
o=mobj('火柴_9_在缸里',match(.044,.024,77),[MW,MH,CHAR]); o.location=(TRAY[0]+.012,TRAY[1]+.030,.05); o.rotation_euler=(0,-.25,2.2); settle(o,stack)

def sheet(w,h,fn,uvt,uvb,th,rad=0.,nx=10,ny=14):
    """render script"""
    ax=[0,.3*rad,rad]+list(np.linspace(rad,w-rad,nx)[1:-1])+[w-rad,w-.3*rad,w] if rad else list(np.linspace(0,w,nx)); ay=[0,.3*rad,rad]+list(np.linspace(rad,h-rad,ny)[1:-1])+[h-rad,h-.3*rad,h] if rad else list(np.linspace(0,h,ny)); vs=[];uvp=[]
    for sgn in(0,1):
        for y in ay:
            for x in ax:
                X_,Y_=x,y
                if rad:
                    cx=rad if x<rad else (w-rad if x>w-rad else x); cy=rad if y<rad else (h-rad if y>h-rad else y); dx,dy=x-cx,y-cy; m_=max(abs(dx),abs(dy)); q=math.hypot(dx,dy)
                    if q>1e-9: X_,Y_=cx+dx*m_/q,cy+dy*m_/q
                vs.append((X_-w/2,Y_-h/2,fn(X_-w/2,Y_-h/2)-(th if sgn else 0))); uvp.append((X_/w,Y_/h))
    A,B=len(ax),len(ay); n=A*B; fs=[];uv=[];mi=[]; at=lambda u,p:(u[0]+(u[2]-u[0])*p[0],u[1]+(u[3]-u[1])*p[1])
    for j in range(B-1):
        for i in range(A-1):
            f=[j*A+i,j*A+i+1,(j+1)*A+i+1,(j+1)*A+i]; fs.append(f); uv+=[at(uvt,uvp[q]) for q in f]; mi.append(0); g_=[q+n for q in f[::-1]]; fs.append(g_); uv+=[at(uvb,uvp[q-n]) for q in g_]; mi.append(0)
    bd=[i for i in range(A)]+[j*A+A-1 for j in range(1,B)]+[(B-1)*A+i for i in range(A-2,-1,-1)]+[j*A for j in range(B-2,0,-1)]
    for i in range(len(bd)): a,b=bd[i],bd[(i+1)%len(bd)]; f=[a,a+n,b+n,b]; fs.append(f); uv+=[at(uvt,uvp[q%n]) for q in f]; mi.append(0)
    return vs,fs,uv,mi
m=M('纸牌'); CARD=m.end(m.pr(color=m.tex('cards.jpg'),rough=m.ma('ADD',.30,m.ma('MULTIPLY',m.noi(110,4),.28)),nrm=m.bump(m.N('TexVoronoi',{'Vector':m.co(),'Scale':1100.}).outputs[0],.00006),spec=.45))
cell=lambda i:(i%4*.25,1-(i//4+1)*.5,(i%4+1)*.25,1-(i//4)*.5)
def card(nm,face,x,y,rz,below,k1=0.,k2=0.,flip=False,dog=0.,tilt=(0,0)):
    a,b=cell(face),cell(7); a2=(a[2],a[1],a[0],a[3])
    fn=lambda u,v:k1*u*u+k2*v*v+k1*.6*u*v+dog*max(0,(u/.0315+v/.044-1.35))**2
    o=mobj(nm,sheet(.063,.088,fn,b if flip else a,a2 if flip else (b[2],b[1],b[0],b[3]),.0003,.0032),[CARD],smooth=True); q=o.modifiers.new('加权','WEIGHTED_NORMAL'); place(o,x,y,rz,.03,tilt); return settle(o,below)
CD=[TOP]; cx,cy=CARDS
for q,(f,dx,dy,rz,k1,k2,fl,dg) in enumerate(((6,.004,.010,.2,.4,.5,False,0),(5,-.012,-.004,.75,.3,.4,False,0),(0,.020,.004,-.35,.5,.3,True,0),(3,-.004,.016,1.5,.6,.5,False,.002),(4,.012,-.010,.05,.5,.6,False,0),(7,-.016,.008,2.2,.4,.4,True,0),(1,.006,.000,-.8,.6,.6,False,.004),(2,-.022,-.018,.42,.9,.8,False,0))):
    CD.append(card(f'纸牌_{q+1}',f,cx+dx,cy+dy,rz,CD,k1*(.30 if q<7 else .8),k2*(.30 if q<7 else .8),fl,dg*.5))
c13=card('纸牌_9_杯下',0,.385,-.150,.95,[TOP],.02,.02); CD.append(c13)
for q,(f,x,y,rz,fl) in enumerate(((3,.408,-.062,1.75,False),(6,.545,.030,.55,True),(1,.505,-.045,-.25,False))): CD.append(card(f'纸牌_{q+10}',f,x,y,rz,CD,.12,.12,fl,0))

CO=[]
def coaster(nm,x,y,rz,below):
    p=rings([(.004,0),(.0445,0),(.0464,.0003),(.0466,.0008),(.0464,.0013),(.0445,.0015),(.004,.0015)],44); U=[]
    for f in p[1]:
        for i in f: v=p[0][i]; U.append(((838+v[0]/.0466*178)/1024,1-(188-v[1]/.0466*178)/1024) if v[2]>.0004 else (.8,.1))
    vs=[(a,b,c+.0016*max(0,(a*.8+b*.6)/.0466-.35)**2) for a,b,c in p[0]]; o=mobj(nm,(vs,p[1],U,p[3]),[MISC],smooth=True); place(o,x,y,rz,.03); settle(o,below); CO.append(o); return o
for q,(x,y,rz) in enumerate(((.062,-.052,.4),(.066,-.047,2.2),(.057,-.056,3.9),(.071,-.050,1.1))): coaster(f'杯垫_{q+1}',x,y,rz,[TOP]+CO)
for i,rz in((4,.5),(8,2.6)):
    E=CUP[i][0]; x,y=E.location.xy; c=coaster(f'杯垫_{len(CO)+1}',x+R.uniform(-.006,.006),y+R.uniform(-.006,.006),rz,[TOP]); hz=[bvh_of([c]).ray_cast(V((x+.020*math.cos(a),y+.020*math.sin(a),.2)),V((0,0,-1)))[0] for a in np.linspace(0,6.28,24)]; E.location.z=max(p.z for p in hz if p)+.00002

m=M('纸巾'); u=m.co('UV'); wv=m.N('TexVoronoi',{'Vector':u,'Scale':34.},feature='SMOOTH_F1').outputs[0]; pc=m.N('VectorMath',{0:m.co(),1:(.031,-.009,0)},operation='SUBTRACT').outputs[0]; q=m.N('VectorMath',{0:pc},operation='LENGTH').outputs['Value']; wn=m.noi(60,4); q=m.ma('ADD',q,m.ma('MULTIPLY',m.ma('SUBTRACT',wn,.5),.030)); wet=m.rng(q,.036,.032); edge=m.ma('MULTIPLY',m.rng(q,.030,.034),m.rng(q,.040,.035))
c=m.mix(m.ma('MULTIPLY',wet,.55),(.80,.78,.73),(.50,.46,.39)); c=m.mix(m.ma('MULTIPLY',edge,.35),c,(.42,.32,.20)); NAPM=m.end(m.pr(color=c,rough=m.ma('SUBTRACT',.92,m.ma('MULTIPLY',wet,.45)),sss=.3,sssr=(.002,.002,.0015),ssss=.4,nrm=m.bump(m.ma('ADD',wv,m.ma('MULTIPLY',m.noi(900,3),.5)),.0005,.7)))
P=[]
for q in range(4):
    s_=.122-.0012*q; fn=(lambda q:lambda x,y:.00035*q+.0004+max(0,math.hypot(x-.029,y+.0126)-.027)*(.012+.010*q)*(1+.9*MN.noise((x*28,y*28,q*.4)))+.004*max(0,(x*.7-y*.7)/.06-.55)**2*q)(q); v=sheet(s_,s_,fn,(0,0,1,1),(0,0,1,1),.00015,0,20,20); P.append(xf(v,Matrix.Rotation(.012*q,4,'Z')))
nap=mobj('纸巾',joinmesh(P),[NAPM],smooth=True); place(nap,NAP[0],NAP[1],NAP[2])
E12,E13=CUP[11][0],CUP[12][0];
upd(); hz=[bvh_of([nap]).ray_cast(V((E12.location.x+q*math.cos(a),E12.location.y+q*math.sin(a),.2)),V((0,0,-1)))[0] for a in np.linspace(0,6.28,32) for q in(.012,.0192)]; E12.location.z=max(p.z for p in hz if p)-.0001
upd(); hz=[bvh_of([c13]).ray_cast(V((E13.location.x+.019*math.cos(a),E13.location.y+.019*math.sin(a),.2)),V((0,0,-1)))[0] for a in np.linspace(0,6.28,24)]; E13.location.z=max([p.z for p in hz if p])+.00002

def coinmat(nm,c1,c2):
    m=M(nm); h=m.sep(m.tex('coins.jpg',True))[0]; n=m.noi(300,4); c=m.mix(m.rng(h,.62,.34),c1,c2); c=m.mix(m.ma('MULTIPLY',m.rng(n,.5,.7),.35),c,c2); return m.end(m.pr(color=c,metal=1.,rough=m.ma('ADD',.23,m.ma('ADD',m.ma('MULTIPLY',n,.22),m.ma('MULTIPLY',m.rng(h,.6,.3),.2))),nrm=m.bump(h,.00045)))
BR=coinmat('代用币_黄铜',(.66,.46,.19),(.16,.095,.040)); NI=coinmat('代用币_白铜',(.62,.60,.56),(.17,.155,.14))
def coin(k):
    seg=44; rr,t=.0122,.0019; o=[(.004,0),(rr-.0006,0),(rr-.0001,.0002),(rr,.0005),(rr,t-.0005),(rr-.0001,t-.0002),(rr-.0006,t),(.004,t)]; vs,fs,uv,mi=rings(o,seg); U=[]
    ox,oy=(k%2)*.5,(k//2)*.5
    for f in fs:
        for i in f: x,y,z=vs[i]; U.append((ox+.25+(x if z>t/2 else -x)/rr*.246,oy+.25+y/rr*.246))
    return vs,fs,U,mi
cb=[TOP]+CD;
for q,(dx,dy,rz,k,mt) in enumerate(((0,0,.3,0,BR),(.0018,.001,1.9,1,BR),(-.0012,.0022,4.,2,NI),(.0022,-.0010,.8,3,NI),(.031,.006,2.,1,BR),(.022,-.021,.5,2,NI),(-.024,.016,5.,3,NI),(-.030,-.014,3.,0,BR),(.042,-.012,1.2,3,BR))):
    p=coin(k); o=mobj(f'代用币_{q+1}',p,[mt],smooth=True); o.data.shade_auto_smooth() if hasattr(o.data,'shade_auto_smooth') else None; place(o,COINS[0]+dx,COINS[1]+dy,rz,.03,(0,.0) if q!=8 else (0,0)); settle(o,cb); cb.append(o)
o=mobj('代用币_10_斜靠',coin(1),[NI],smooth=True); o.rotation_euler=(.62,0,2.1); o.location=(COINS[0]-.0175,COINS[1]-.0105,.03); settle(o,cb)

m=M('账本页'); PAGE=m.end(m.pr(color=m.tex('ledger.jpg'),rough=.85,spec=.25,nrm=m.bump(m.ma('ADD',m.noi(26,3),m.ma('MULTIPLY',m.noi(1100,2),.08)),.0008)))
m=M('账本_页边'); s=m.N('SeparateXYZ',{0:m.co()}).outputs; w_=m.N('TexNoise',{'Vector':m.N('CombineXYZ',{0:m.ma('MULTIPLY',s[0],8.),1:m.ma('MULTIPLY',s[1],8.),2:m.ma('MULTIPLY',s[2],3800.)}).outputs[0],'Scale':1.,'Detail':2.}).outputs[0]; PEDG=m.end(m.pr(color=m.mix(m.rng(w_,.35,.65),(.30,.22,.13),(.70,.60,.43)),rough=.9,nrm=m.bump(w_,.0005)))
m=M('账本_封皮'); n=m.noi(500,3); COVER=m.end(m.pr(color=m.mix(m.rng(m.noi(45,4),.5,.75),(.012,.030,.022),(.10,.095,.07)),rough=m.ma('ADD',.5,m.ma('MULTIPLY',n,.25)),nrm=m.bump(m.N('TexVoronoi',{'Vector':m.co(),'Scale':1500.}).outputs[0],.0003)))
LB=link(D.objects.new('账本',None),ROOT); place(LB,*LEDGER); PW,PH=.148,.205
def pz(x): a=abs(x); s_=.0125 if x<0 else .0085; return .0034+s_*(1-math.exp(-a/.009))*(1-.30*(a/PW)**2)+.0004
xs=sorted({round(q,5) for q in list(np.linspace(-PW,PW,49))+[.002,-.002,.005,-.005,.009,-.009]}); ny=11; vs=[];fs=[];uv=[];mi=[]; n=len(xs)
wr=lambda x,y:.0009*MN.noise((x*16,y*12,2))*min(1,abs(x)/.03)+(.005*max(0,(x-.105)/.043+(-y-.06)/.043-.6)**2 if x>0 else 0)
for j in range(ny):
    y=-PH/2+PH*j/(ny-1); vs+=[(x,y,pz(x)+wr(x,y)) for x in xs]
for j in range(ny-1):
    for i in range(n-1): f=[j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i]; fs.append(f); uv+=[((vs[q][0]/PW+1)/2,(vs[q][1]/PH+.5)) for q in f]; mi.append(0)
def skirt(idx):
    global vs
    k=len(vs); vs+=[(vs[i][0]*1.004 if abs(vs[i][0])>PW*.99 else vs[i][0],vs[i][1],.0030) for i in idx]
    for a in range(len(idx)-1): fs.append([idx[a],k+a,k+a+1,idx[a+1]]); uv.extend([(0,0)]*4); mi.append(1)
skirt([i for i in range(n)]); skirt([(ny-1)*n+i for i in range(n)][::-1]); skirt([j*n for j in range(ny)][::-1]); skirt([j*n+n-1 for j in range(ny)])
BOOK=mk('账本_页',vs,fs,[PAGE,PEDG],mi=mi,uvs=uv,parent=LB)
mobj('账本_封皮',joinmesh([box(-PW-.004,-.004,-PH/2-.004,PH/2+.004,0,.0028),box(.004,PW+.004,-PH/2-.004,PH/2+.004,0,.0028),box(-.0045,.0045,-PH/2-.004,PH/2+.004,.0003,.0022)]),[COVER],LB,bev=.0006)

def scan(n,pick,mats,parent=ROOT,keep=None):
    b=set(D.objects); bpy.ops.import_scene.gltf(filepath=f'{MAT_DIR}{n}/{n}.gltf'); new=[o for o in D.objects if o not in b]; out=[]
    for o in new:
        if o.type=='MESH' and (pick is None or o.name.startswith(pick)):
            me=o.data; mw=o.matrix_world.copy(); me.transform(Matrix(((mw[0][0],mw[0][1],mw[0][2],0),(mw[1][0],mw[1][1],mw[1][2],0),(mw[2][0],mw[2][1],mw[2][2],0),(0,0,0,1)))); print(o.name,[(q.name,sum(p.material_index==i for p in me.polygons)) for i,q in enumerate(me.materials)]); idx=[keep(me.materials[p.material_index].name) if keep else 0 for p in me.polygons]; me.materials.clear(); [me.materials.append(q) for q in mats]; me.polygons.foreach_set('material_index',idx); me.validate(); out.append((o.name,me))
    for o in new: D.objects.remove(o)
    return out
def pbr(n,extra=1.,rough=.5,armm=False,**k):
    m=M('扫描_'+n); uv=None; nm=m.N('NormalMap',{'Color':m.tex(f'{n}_nor_gl.jpg',True),'Strength':extra}).outputs[0]; q=dict(color=m.tex(f'{n}_diff.jpg'),nrm=nm,rough=rough); q.update(k)
    if armm: a=m.sep(m.tex(f'{n}_arm.jpg',True)); q['rough']=a[1]; q['metal']=a[2]
    return m,q
m,q=pbr('stationery_supplies'); q['rough']=m.ma('ADD',.36,m.ma('MULTIPLY',m.noi(200,3),.25)); PENM=m.end(m.pr(**q))
nm,me=scan('stationery_supplies','stationery_supplies_pencil_used',[PENM])[0]; me.name='铅笔'; o=link(D.objects.new('账本铅笔',me),ROOT); o.location=(LEDGER[0]+.055,LEDGER[1]-.035,.05); o.rotation_euler=(.3,-.03,2.35); settle(o,[BOOK,TOP]); PENC=o
m,q=pbr('round_spectacles',1.,armm=True); SPM=m.end(m.pr(**q)); LENS=clear('老花镜片',1.5,(.99,1,.99),True,.6)
KEEP={}
nm,me=scan('round_spectacles',None,[SPM,LENS],keep=lambda n:1 if ('lens' in n.lower() or 'glass' in n.lower() or 'alpha' in n.lower()) else 0)[0]
if len(me.polygons)>8000:
    o=link(D.objects.new('t',me)); q=o.modifiers.new('d','DECIMATE'); q.ratio=8000/len(me.polygons); upd(); l2=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o); D.meshes.remove(me); me=l2
me.name='老花镜'; SPO=link(D.objects.new('老花镜',me),ROOT); SPO.location=(LEDGER[0]+.020,LEDGER[1]-.004,.06); SPO.rotation_euler=(-.13,.02,-.62); settle(SPO,[BOOK,TOP])
m,q=pbr('cigarette_pack'); q['rough']=m.ma('ADD',.28,m.ma('MULTIPLY',m.noi(160,4),.3)); PKM=m.end(m.pr(**q))
b=bmesh.new()
for a,me in scan('cigarette_pack',None,[PKM]): b.from_mesh(me)
me=D.meshes.new('烟盒'); b.to_mesh(me); b.free(); me.materials.append(PKM)
o=link(D.objects.new('t',me)); q=o.modifiers.new('d','DECIMATE'); q.ratio=.4; upd(); l2=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o); D.meshes.remove(me); me=l2; me.name='烟盒'
for v in me.vertices:
    x,y,z=v.co; v.co.y+=.0016*math.sin(z*45)*(1-(x/.03)**2)+.0010*MN.noise((x*50,z*40,1)); v.co.x+=.0014*MN.noise((z*30,y*30,5))
o=link(D.objects.new('烟盒',me),ROOT); o.rotation_euler=(-pi/2+.0,0,PACK[2]); o.location=(PACK[0],PACK[1],.05); settle(o,[TOP,BOOK],every=2); PK=o
m,q=pbr('lemon',.9); q.update(rough=m.ma('ADD',.30,m.ma('MULTIPLY',m.noi(260,3),.22)),sss=.12,sssr=(.004,.003,.001),ssss=1.); LEMM=m.end(m.pr(**q))
nm,lme=scan('lemon',None,[LEMM])[0]; lme.name='柠檬_整'; ex=[(min(v.co[i] for v in lme.vertices),max(v.co[i] for v in lme.vertices)) for i in range(3)]; lme.transform(Matrix.Translation([-(a+b)/2 for a,b in ex])); print('柠檬尺寸',[round(b-a,4) for a,b in ex],len(lme.polygons))
if len(lme.polygons)>9000:
    o=link(D.objects.new('t',lme)); q=o.modifiers.new('d','DECIMATE'); q.ratio=8000/len(lme.polygons); upd(); l2=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o); D.meshes.remove(lme); lme=l2; lme.name='柠檬_整'
ax=max(range(3),key=lambda i:ex[i][1]-ex[i][0])
o=link(D.objects.new('柠檬',lme),ROOT); place(o,*WHOLE,.6,.06,(1.45,.2)); settle(o,TB)
m=M('柠檬_切面'); t=m.tex('lemon_cut.jpg'); g=m.sep(t); CUT=m.end(m.pr(color=t,rough=.16,sss=.45,sssr=(.006,.004,.0012),ssss=1.,nrm=m.bump(m.ma('ADD',g[2],m.ma('MULTIPLY',m.noi(900,3),.15)),.0009),coat=.4,coatr=.08))
hm=lme.copy(); hm.name='柠檬_半'; b=bmesh.new(); b.from_mesh(hm); no=V([1. if i==ax else 0. for i in range(3)]); r=bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=no*.002,plane_no=no,clear_outer=True); ed=[q for q in r['geom_cut'] if isinstance(q,bmesh.types.BMEdge)]
hm.materials.append(CUT); fc=bmesh.ops.triangle_fill(b,edges=ed,use_beauty=True)['geom']; ul=b.loops.layers.uv.verify(); rm=max((v.co-no*v.co.dot(no)).length for e in ed for v in e.verts); oth=[i for i in range(3) if i!=ax]
for f in fc:
    if isinstance(f,bmesh.types.BMFace):
        f.material_index=1; f.smooth=False
        if f.normal.dot(no)<0: f.normal_flip()
        for l in f.loops: l[ul].uv=(.5+l.vert.co[oth[0]]/rm*.49,.5+l.vert.co[oth[1]]/rm*.49)
b.to_mesh(hm); b.free(); o=link(D.objects.new('半个柠檬',hm),ROOT); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Euler((0,0,-.5)).to_quaternion()@no.rotation_difference(V((-.35,-.80,.52)).normalized())); o.location=(*HALF,.06); settle(o,TB)

m=M('柠檬皮_外'); v_=m.N('TexVoronoi',{'Vector':m.co(),'Scale':620.}).outputs[0]; pore=m.rng(v_,.16,.42); c=m.mix(m.noi(60,3),(.80,.50,.020),(.86,.62,.050)); c=m.mul(m.ma('MULTIPLY',m.ma('SUBTRACT',1.,pore),.35),c,(.8,.55,.2)); PEEL=m.end(m.pr(color=c,rough=.30,sss=.2,sssr=(.003,.002,.0006),ssss=1.,nrm=m.bump(m.ma('ADD',pore,m.ma('MULTIPLY',m.noi(200,3),.8)),.0005)))
m=M('柠檬皮_里'); PITH=m.end(m.pr(color=m.mix(m.noi(220,4),(.80,.74,.55),(.88,.86,.74)),rough=.75,sss=.4,sssr=(.004,.003,.0015),ssss=1.,nrm=m.bump(m.noi(700,4),.0007)))
def peel(k,length,width,rad,pitch,tw):
    r=random.Random(k); nx,ny=46,8; vs=[];fs=[];mi=[]
    for side in(0,1):
        for i in range(nx+1):
            s=i/nx; a=s*length/rad; rr=rad*(1+.25*s); w=width*(math.sin(pi*min(1,max(.0,s*.94+.03)))**.45)*(1+.16*MN.noise((s*7,k,0))); off=.18*width*MN.noise((s*5,k+5.,1))
            for j in range(ny+1):
                t=(j/ny-.5); th=(.0016+.0005*MN.noise((s*9,t*4,k)))*(1-(2*t)**4*.55); q=rr-(th if side else 0)+.0011*(1-(2*t)**2)
                p=V((q*math.cos(a),t*w+off+pitch*s,q*math.sin(a))); vs.append(tuple(Matrix.Rotation(tw*s,3,'X')@p))
    n=(nx+1)*(ny+1); at=lambda i,j:i*(ny+1)+j
    for i in range(nx):
        for j in range(ny): f=[at(i,j),at(i,j+1),at(i+1,j+1),at(i+1,j)]; fs.append(f); mi.append(0); fs.append([q+n for q in f[::-1]]); mi.append(1)
        for j,fl in((0,1),(ny,0)): f=[at(i,j),at(i+1,j),at(i+1,j)+n,at(i,j)+n]; fs.append(f if fl else f[::-1]); mi.append(1)
    for i in(0,nx):
        for j in range(ny): fs.append([at(i,j),at(i,j)+n,at(i,j+1)+n,at(i,j+1)]); mi.append(1)
    return vs,fs,[(0,0)]*sum(map(len,fs)),mi
for q,(x,y,rot,ln,w,rd,pt,tw) in enumerate(((.182,.020,(1.5,.3,.4),.075,.014,.0125,.016,.3),(.276,-.010,(.2,.1,2.0),.050,.013,.017,.004,.5),(.205,.012,(1.3,-.5,2.6),.055,.011,.011,.010,-.4),(-.005,-.262,(.25,.0,.9),.060,.013,.015,.012,.6),(.335,-.040,(-1.4,.4,5.),.045,.012,.013,.006,.2),(.168,.052,(3.0,.2,1.),.038,.012,.020,.0,.3))):
    o=mobj(f'柠檬皮_{q+1}',peel(q+3,ln,w,rd,pt,tw),[PEEL,PITH],smooth=True); o.rotation_euler=rot; o.location=(x,y,.05); settle(o,[TOP]+cb[1:])

m=M('刀片钢'); n=m.noi(120,4,st=(1,1,30)); STL=m.end(m.pr(color=m.mix(m.rng(m.noi(70,4),.5,.72),(.55,.54,.52),(.33,.30,.27)),metal=1.,rough=m.ma('ADD',.20,m.ma('MULTIPLY',n,.25)),aniso=.5,nrm=m.bump(m.noi(60,3,st=(40,1,1)),.00006)))
m=M('刀柄木'); HND=m.end(m.pr(color=m.mix(m.noi(60,4,st=(1,9,9)),(.030,.014,.008),(.12,.055,.028)),rough=m.ma('ADD',.38,m.ma('MULTIPLY',m.noi(200,3),.25)),nrm=m.bump(m.noi(120,3,st=(1,16,16)),.0004)))
K=link(D.objects.new('小刀',None),ROOT); vs=[];fs=[]; sec=[(0,.0080,.0011),(.02,.0082,.0010),(.05,.0074,.0008),(.075,.0052,.0006),(.088,.0026,.0004),(.094,.0004,.0002)]
for x,h,t in sec: vs+=[(x,-t,.0085),(x,t,.0085),(x,t*.55,.0085-h*1.2),(x,0,.0085-h*2),(x,-t*.55,.0085-h*1.2)]
for j in range(len(sec)-1):
    for i in range(5): fs.append([j*5+i,(j+1)*5+i,(j+1)*5+(i+1)%5,j*5+(i+1)%5])
fs+=[[4,3,2,1,0],[(len(sec)-1)*5+i for i in range(5)]]; bl=mobj('小刀_片',(vs,fs,[(0,0)]*sum(map(len,fs)),[0]*len(fs)),[STL],K,bev=.0002)
rows=[]
for x,h,w in((0,.0078,.0052),(-.0015,.0088,.0062),(-.02,.0092,.0068),(-.05,.0085,.0066),(-.08,.0098,.0070),(-.093,.0098,.0066),(-.098,.0078,.0050),(-.099,.004,.0028)): rows.append([(x,w*(abs(math.cos(a))**.7*(1 if math.cos(a)>0 else -1)),.0005+h*(abs(math.sin(a))**.8*(1 if math.sin(a)>0 else -1))) for a in [s*2*pi/22 for s in range(22)]])
g=rings(rows,22); mobj('小刀_柄',g,[HND],K,smooth=True); P=[]
for x in(-.022,-.050,-.076):
    for sg in(-1,1): P.append(ball((x,sg*.0066,.0008),.0024,2,(1,.25,1)))
mobj('小刀_铆钉',joinmesh(P),[ALU],K,smooth=True); K.rotation_euler=(pi/2+.04,0,KNIFE[2]); K.location=(KNIFE[0],KNIFE[1],.0070)
upd(); mz=min((c.matrix_world@v.co).z-slabz(*(c.matrix_world@v.co).xy) for c in K.children for v in c.data.vertices); K.location.z-=mz

m=M('白瓷'); n=m.noi(40,4); crz=m.N('TexVoronoi',{'Vector':m.co(),'Scale':260.},feature='DISTANCE_TO_EDGE').outputs[0]; c=m.mix(m.ma('MULTIPLY',m.rng(crz,.03,.0),.35),(.80,.77,.70),(.42,.31,.20)); c=m.mul(m.rng(n,.52,.75,0.,.5),c,(.75,.62,.46)); POR=m.end(m.pr(color=c,rough=m.ma('ADD',.10,m.ma('MULTIPLY',n,.12)),coat=.5,coatr=.05))
o_=[(.006,.0010),(.022,.0010),(.0235,0),(.0255,0),(.0262,.0012),(.0300,.0028),(.0400,.0075),(.0465,.0125),(.0472,.0136),(.0466,.0143),(.0455,.0140),(.0390,.0100),(.0290,.0058),(.0240,.0048),(.006,.0046)]; rows=[[(rr*(1+.006*math.cos(2*a+1))*math.cos(a),rr*(1+.006*math.cos(2*a+1))*math.sin(a),z) for a in [s*2*pi/72 for s in range(72)]] for rr,z in o_]; g=rings(rows,72); DS=mobj('小碟',g,[POR],smooth=True); place(DS,*DISH)
pile=[DS,TOP]; upd()
for q in range(34):
    out=q>=25; a=R.uniform(0,6.28); rr=.031*math.sqrt(R.random())*(1-.4*q/25) if not out else 0; x,y=(DISH[0]+rr*math.cos(a),DISH[1]+rr*math.sin(a)) if not out else [(DISH[0]+.060,DISH[1]-.022),(DISH[0]-.050,DISH[1]-.037),(DISH[0]-.058,DISH[1]-.020),(.070,-.272),(-.225,-.185),(-.48,-.245),(.425,-.245),(-.635,-.255),(.55,-.105)][q-25]
    o=link(D.objects.new(f'散豆_{q+1}',R.choice(BEANS)),ROOT); o.scale=(R.uniform(.92,1.1),)*3; o.location=(x,y,.05); o.rotation_euler=(R.choice((0,pi))+R.uniform(-.35,.35) if not out else R.choice((0,pi))+R.uniform(-.08,.08),R.uniform(-.3,.3) if not out else 0,R.uniform(0,6.28)); settle(o,pile);
    if not out: pile.append(o)

def puddle(nm,x,y,rad,h,sd,ringr=None):
    ns,nr=56,9; rows=[]
    for j in range(1,nr+1):
        t=j/nr; row=[]
        for s in range(ns): a=s*2*pi/ns; rr=rad*(1+.55*MN.noise((math.cos(a)*1.3+sd,math.sin(a)*1.3,sd))+.18*MN.noise((math.cos(a)*4+sd,math.sin(a)*4,sd*2)))*t; X_,Y_=x+rr*math.cos(a),y+rr*math.sin(a); row.append((X_,Y_,slabz(X_,Y_)+.00002+h*(1-t**5)**.6))
        rows.append(row)
    g=rings(rows,ns,closed1=False,flip=True); return mk(nm,*g[:2],WATER,parent=ROOT)
for q,(x,y,rd,h) in enumerate(((-.555,-.232,.017,.0007),(-.330,-.262,.011,.0006),(.085,-.190,.021,.0008),(.010,-.262,.0055,.0005),(-.075,-.200,.008,.0006),(.170,-.196,.006,.0006),(.660,-.185,.012,.0006),(-.462,-.180,.0045,.0005),(-.625,-.080,.0070,.0006),(.050,.005,.009,.0006))): puddle(f'水渍_{q+1}',x,y,rd,h,q*3.7+1)
for q in range(1):
    P=[]
    for i in(1,4,7,9,13):
        x,y=CUPS[i]; ns=56; r=random.Random(i); rows=[]; a0=r.uniform(0,6.28)
        for k,(dr,hh) in enumerate(((-.0032,0),(-.0024,.0005),(-.0010,.0008),(.0004,.0006),(.0014,.0))):
            row=[]
            for s in range(ns): a=s*2*pi/ns; w=.35+1.2*max(0,MN.noise((math.cos(a)*1.5+i,math.sin(a)*1.5,i*2.))+.35); rr=.0207+dr*w+.0006; X_,Y_=x+rr*math.cos(a),y+rr*math.sin(a); row.append((X_,Y_,slabz(X_,Y_)+.00002+hh*min(1,w)))
            rows.append(row)
        P.append(rings(rows,ns,closed0=False,closed1=False,flip=True))
    b=joinmesh(P); mk('水渍_杯脚',*b[:2],WATER,parent=ROOT)

m=M('糖粒'); SGR=m.end(m.pr(color=(.92,.90,.86),rough=.15,trans=.5,ior=1.5))
P=[]
for q in range(260):
    k=q%5
    if k<2: x,y=TRAY[0]+R.gauss(0,.075),TRAY[1]+R.gauss(-.03,.06); mm=0
    elif k==2: x,y=DISH[0]+R.gauss(0,.06),DISH[1]+R.gauss(-.03,.05); mm=1
    elif k==3: x,y=BOT[0][0]+R.gauss(.02,.07),BOT[0][1]+R.gauss(-.06,.06); mm=2
    else: x,y=R.uniform(-.78,.78),R.uniform(-.32,.30); mm=R.choice((0,1,1))
    if abs(x)>.79 or not -.312<y<.32 or math.hypot(x-TRAY[0],y-TRAY[1])<.066: continue
    s=min(.0011,R.lognormvariate(-8.1,.55)); P.append(ball((x,y,slabz(x,y)+s*.35),s,1,(1.2,.9,.5) if mm!=2 else (1,1,1),.9,q,mm))
b=joinmesh(P); mk('碎屑',*b[:2],[ASH,BEANM,SGR],mi=b[3],parent=ROOT,smooth=False)

for q,(x,y,rz) in enumerate(((.530,-.070,.35),(.553,-.066,-.9),(.150,-.098,1.9))):
    rows=[[(x_,k*math.cos(s*pi/4),k*math.sin(s*pi/4)) for s in range(8)] for x_,k in((-.0325,.0002),(-.026,.0010),(.026,.0010),(.0325,.0002))]; o=mobj(f'牙签_{q+1}',rings(rows,8),[MW],smooth=True); place(o,x,y,rz,.03); settle(o,[TOP]+cb[1:])
rc=mobj('小票',sheet(.066,.118,lambda x,y:.0002+.016*max(0,(y-.004)/.055)**2+.0008*max(0,(y-.004)/.055)*math.sin(y*90+x*30),(.52,.45,.80,.92),(.8,.05,.82,.07),.0001,0,12,20),[PAGE],smooth=True); place(rc,TRAY[0]+.066,TRAY[1]+.045,-.97,.03); settle(rc,TB)

m=M('擦杯布'); uv=m.co('UV'); u2=m.N('Mapping',{0:uv,3:(4.5,6.2,1)}).outputs[0]; nm=m.N('NormalMap',{'Color':m.tex('linen_nor.jpg',True,u2),'Strength':1.6}).outputs[0]; wr=m.noi(220,4,.6)
TOWM=m.end(m.pr(color=m.mul(m.ma('MULTIPLY',m.rng(m.noi(700,3,v=uv),.35,.7),.35),m.tex('towel.jpg'),(.62,.60,.57)),rough=.95,spec=.2,sheen=.25,sss=.12,sssr=(.003,.0025,.002),ssss=.6,nrm=m.bump(wr,.0006,.6,nm)))
nx,ny,tw,tl=52,72,.42,.58; st=[];uvs=[];fs=[]

ds=.0005; ss=np.arange(-.40,.40,ds); th=1.72*np.sin(ss*2*pi/.17+.6+3*ss)+.35*np.sin(ss*2*pi/.41); CX=np.cumsum(np.cos(th))*ds; CY=np.cumsum(np.sin(th))*ds; CX-=CX.mean(); CY-=CY.mean(); an=.72
for j in range(ny+1):
    for i in range(nx+1): x_,y_=(i/nx-.5)*tw,(j/ny-.5)*tl; s_=x_*math.cos(an)-y_*math.sin(an); z_=x_*math.sin(an)+y_*math.cos(an); q=.18+z_*.5; st.append((float(np.interp(s_,ss,CX))+.05*math.sin(z_*7),float(np.interp(s_,ss,CY))*(1+0*q)+.02*math.sin(z_*9+1),z_+.40))
for j in range(ny):
    for i in range(nx): f=[j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i]; fs.append(f); uvs+=[((q%(nx+1))/nx,(q//(nx+1))/ny) for q in f]
tc=mk('布_算',st,fs,TOWM,uvs=uvs);
nn=40; wl=[(1,1,0),(1.05,1.05,.045),(2.0,2.0,.30)]; wv=[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]; wf=[[0,1,2,3]]
for (a_,b_,z_) in wl: wv+=[(.120*a_*(1+.12*math.sin(3*q*2*pi/nn))*math.cos(q*2*pi/nn),.150*b_*math.sin(q*2*pi/nn),z_-.004) for q in range(nn)]
for j in(0,1): wf+=[[4+j*nn+q,4+(j+1)*nn+q,4+(j+1)*nn+(q+1)%nn,4+j*nn+(q+1)%nn] for q in range(nn)]
fl=mk('地_算',wv,wf,TOWM); fl.modifiers.new('c','COLLISION'); fl.collision.thickness_outer=.001; fl.collision.cloth_friction=12
cm=tc.modifiers.new('布','CLOTH'); cs=cm.settings; cs.quality=9; cs.mass=.20; cs.tension_stiffness=25; cs.compression_stiffness=25; cs.shear_stiffness=8; cs.bending_stiffness=.45; cs.bending_damping=1.; cs.air_damping=1.6
cc=cm.collision_settings; cc.distance_min=.002; cc.use_self_collision=True; cc.self_distance_min=.0022; cc.collision_quality=5; cm.point_cache.frame_start=1; cm.point_cache.frame_end=90; S.frame_start,S.frame_end=1,90
for f in range(1,91): S.frame_set(f)
tm=D.meshes.new_from_object(tc.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(tc); D.objects.remove(fl); S.frame_set(1); tm.name='擦杯布'; b=bmesh.new(); b.from_mesh(tm); [bmesh.ops.smooth_vert(b,verts=b.verts,factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True) for q in range(2)]; b.to_mesh(tm); b.free(); P=[v.co for v in tm.vertices]; bb=[(min(p[i] for p in P),max(p[i] for p in P)) for i in range(3)]; print('布',bb)
c_=[(a+b)/2 for a,b in bb]
for v in tm.vertices: v.co.x-=c_[0]; v.co.y-=c_[1]; v.co.z=max(0,v.co.z-bb[2][0])
TW=link(D.objects.new('擦杯布',tm),ROOT); TW.rotation_euler=(0,0,.18); TW.location=(.672,.085,.03); q=TW.modifiers.new('厚','SOLIDIFY'); q.thickness=.0009; q.offset=1; q=TW.modifiers.new('细分','SUBSURF'); q.levels=0; q.render_levels=1; settle(TW,TB); tm.shade_smooth()

USE='''道具 bar_anisette（互助会吧台面近景）
根：bar_anisette_ROOT，原点在台面中心、台面高度；X 沿吧台，正面（客人坐的一边）朝 -Y。1 单位 = 1 米。
放进 club.blend：ROOT.location=(-1.95,2.45,1.075)，rotation_euler=(0,0,90 度)。把原来的「吧台_面」关掉渲染（hide_render），
  原来吧台上的托盘、茴香酒_*、酒瓶、豆罐和 take 里自己排的杯子也要关掉，不然会叠在一起。
主段「台面」长 1.6 米，东西都在它上面；「台面_接左」「台面_接右」只是光台面，把原吧台补满 3.01 米，不要就关掉。
机位：在 -Y 一侧或从 -X 端贴着台面（台面以上 3 到 12 厘米）往 +X 滑，50 到 85 毫米。杯子在前排，瓶、账本、烟盒在后。主光从后面或侧后来，玻璃才亮。
会动的：
  涟漪：ROOT["涟漪"] 是全部杯子的底子（存盘时 .06）；杯_01 … 杯_14 各自的 ["涟漪"] 往上加。0 静，.1 机器在震，.5 有人拍桌，1 重击，最大 3。打关键帧：
        o=bpy.data.objects["杯_05"]; o["涟漪"]=1.0; o.keyframe_insert('["涟漪"]',frame=100)
        波自己往外走（按场景帧号），浮着的豆子跟着点头。驱动器都是简单表达式，不需要允许脚本。
  晃：["晃X"] ["晃Y"]（ROOT 或单杯），酒面斜率，.05 到 .15 是端起来晃。
  举杯：动空物体 杯_NN，杯、酒、豆、泡都跟着。杯子喝空：关掉 杯_NN_酒、_豆*、_细泡，并把 杯_NN_杯["空"]=1（内壁折射改回空气）。
  烟：烟_点着["红"] 0 到 4 是火头亮度，可打关键帧；空物体 烟_冒烟点 给冒烟用（本件不带烟）。
部件：杯_NN（_杯 _酒 _豆1-3 _细泡 _玻璃气泡）；酒瓶_1（开着，盖子「酒瓶_1_盖」在旁边）酒瓶_2；烟灰缸 烟头_1-7 烟_点着；火柴盒 火柴_*；纸牌_1-9（9 压在 杯_13 下）；
  纸巾（杯_12 下）；代用币_1-10；账本 账本铅笔 老花镜 烟盒；柠檬 半个柠檬 柠檬皮_1-6 小刀；小碟 散豆_*；擦杯布；水渍_*；碎屑；牙签 小票。
透明件的影子走「光线类型」直接透过，不需要开焦散。look.wear() 会跳过透明件；建议也跳过本件其余材质（skip=本文件材质名），旧已经做在贴图里了。
'''
t=D.texts.new('用法'); t.write(USE)
for me in D.meshes:
    if not me.users: continue
    a=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); me.vertices.foreach_set('co',np.round(a*2**20)/2**20)
    for u in list(me.uv_layers):
        a=np.empty(len(me.loops)*2,np.float32); u.data.foreach_get('uv',a)
        if not a.any(): me.uv_layers.remove(u)
        else: u.data.foreach_set('uv',np.round(a*2**14)/2**14)
    me.update()
for c in (D.meshes,D.materials,D.images,D.node_groups,D.lights,D.cameras,D.worlds,D.actions):
    for q in list(c):
        if q.users==0: c.remove(q)
for q in list(D.images):
    if q.filepath and not q.packed_file: q.pack()
    q.filepath='//'+q.name
for q in list(D.collections):
    if q is not COL and q.name!=NAME: D.collections.remove(q)
S.frame_start,S.frame_end=1,250; upd()
OUT=os.environ.get('ANIS_OUT') or os.path.join(os.path.dirname(SELF),'..','sets','props',NAME+'.blend'); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True)
dg=bpy.context.evaluated_depsgraph_get(); n=0
for o in COL.objects:
    if o.type=='MESH': e=o.evaluated_get(dg).data; n+=sum(len(p.vertices)-2 for p in e.polygons)
print('完成 物体',sum(o.type=='MESH' for o in COL.objects),'三角面',n,'文件MB',round(os.path.getsize(OUT)/1e6,2),[(i.name,i.size[0],round(i.packed_file.size/1e3)) for i in D.images if i.packed_file])
