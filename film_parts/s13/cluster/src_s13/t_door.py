"""render script"""
import sys;sys.path.insert(0,'/root/w/shell')
from nz import *
W,H=1800,4040;PX=.5
Y,X=np.mgrid[0:H,0:W].astype('f4');Z=(2020-Y*PX)/1000+.02
rust0=load('/root/w/ext/shell/ph/rusty_metal_04/Diffuse_2k.jpg',2048,True);gm=load('/root/w/ext/shell/ph/green_metal_rust/Diffuse_4k.jpg',None,True);gh=load('/root/w/ext/shell/ph/green_metal_rust/Displacement_2k.jpg');gh=cv2.resize(gh if gh.ndim==2 else gh[...,0],(2000,2000),interpolation=cv2.INTER_CUBIC);gm=cv2.resize(gm,(2000,2000),interpolation=cv2.INTER_AREA)
def tile(I,ox,oy):
    I=np.roll(I,(oy,ox),(0,1));I=np.vstack((I,np.roll(I[::-1,::-1],777,1)));n=-(-H//I.shape[0]);m=-(-W//I.shape[1]);return np.tile(I,(n,m)+(1,)*(I.ndim-2))[:H,:W]
def face(side,seed):
    r=np.random.default_rng(seed);inner=side=='in'

    U=(X*PX/1000) if inner else (.9-X*PX/1000)
    col=lambda u:(u*1000/PX) if inner else ((.9-u)*1000/PX)
    row=lambda z:(2020-(z-.02)*1000)/PX
    def spot(u,z,ru,rz,p=2):return np.exp(-(np.abs((U-u)/ru)**p+np.abs((Z-z)/rz)**p))
    big=fbm(H,W,700,6,.55,seed+1);mid=fbm(H,W,160,6,.6,seed+2);fine=fbm(H,W,18,5,.65,seed+3);tiny=fbm(H,W,4,3,.7,seed+4)
    edge=np.minimum(np.minimum(U,.9-U),np.minimum(Z-.02,2.04-Z))

    where=1.25*np.exp(-edge/.006)+.7*np.exp(-edge/.025)+1.5*np.exp(-(Z-.02)/.05)+.7*np.exp(-(Z-.02)/.20)+.85*np.exp(-(.9-U)/.05)*spot(.86,1.05,9,.38)
    lk=(.80,1.06) if inner else (.78,1.32)
    where+=1.0*spot(*lk,.12,.16)+(.9*spot(.80,.91,.07,.10) if inner else .9*spot(.78,1.07,.06,.15))
    if inner:
        for z in(.55,1.55):where+=1.15*spot(.86,z,.10,.035)+.8*spot(.78,z,.06,.03)
        for z in(.35,1.03,1.72):where+=.55*np.exp(-np.abs(np.abs(Z-z)-.027)/.005)
    else:
        where+=.9*np.exp(-np.abs(Z-.295)/.010)+.6*np.exp(-np.abs(Z-1.21)/.012)
        where+=.75*spot(.45,.42,.42,.05)*(fbm(H,W,60,3,.5,seed+21,ax=9)>.4)
    big_w=warp(mid,18*fine,18*np.roll(fine,97,0));F=where*1.05+.42*big_w+.17*fine+.035*tiny+.32*big-1.50
    fl,_=flake(H,W,26,seed+5);F+=.16*(.5-np.minimum(fl,1))
    for _ in range(150 if inner else 210):
        u,z=r.uniform(.02,.88),r.choice((r.uniform(.03,.6),r.uniform(.5,1.3),r.uniform(.03,2.0)),p=(.5,.33,.17));a=r.lognormal(.6,.65);cx,cy=col(u),row(z);R_=int(a*8+6);y0,x0=int(cy)-R_,int(cx)-R_
        if y0<0 or x0<0 or y0+2*R_>=H or x0+2*R_>=W:continue
        q=np.hypot((X[y0:y0+2*R_,x0:x0+2*R_]-cx)*r.uniform(.6,1.2),(Y[y0:y0+2*R_,x0:x0+2*R_]-cy)*r.uniform(.6,1.2))+a*.9*fine[y0:y0+2*R_,x0:x0+2*R_];F[y0:y0+2*R_,x0:x0+2*R_]=np.maximum(F[y0:y0+2*R_,x0:x0+2*R_],.55-.35*q/a)

    S=np.zeros((H,W),'f4')
    def scratch(u,z,ang,L,w,a,curv=0.):
        n=max(8,int(L/6));t=np.linspace(0,1,n);th=ang+curv*t+np.cumsum(r.normal(0,.012,n));x=col(u)+np.cumsum(np.cos(th))*L/n;y=row(z)+np.cumsum(np.sin(th))*L/n
        T=np.zeros((H,W),'u1') if False else None
        P=np.stack((x,y),1);w_=np.clip(np.sin(np.pi*np.clip(t*1.1,0,1))+.15,0,1)
        for i in range(n-1):cv2.line(S,tuple(np.round(P[i]*16).astype(int).tolist()),tuple(np.round(P[i+1]*16).astype(int).tolist()),float(a*w_[i]),w,cv2.LINE_AA,4)
    for _ in range(170):scratch(lk[0]+r.normal(0,.035),lk[1]-.02+r.normal(0,.06),r.uniform(0,6.3),r.uniform(12,130),1,r.uniform(.3,.9),r.normal(0,.8))
    for _ in range(260):scratch(r.uniform(.02,.88),r.beta(1.2,2.2)*1.9+.05,r.choice((0,3.14))+r.normal(0,.35),r.lognormal(4.2,.9),int(r.choice((1,1,2))),r.uniform(.15,.8),r.normal(0,.3))
    for _ in range(26):scratch(r.uniform(.05,.6),r.choice((.40,.44,.62,.93))+r.normal(0,.012),r.normal(0,.03),r.uniform(200,900),int(r.choice((1,2,3))),r.uniform(.4,1),0)
    F=np.maximum(F,(S*1.1-.42)+.18*fine)
    L1,L2,L3,L4=ss(F,-.03,.01),ss(F,.05,.08),ss(F,.16,.19),ss(F,.24,.31)

    brush=fbm(H,W,7,3,.7,seed+6,ax=.35);brush=.6*fbm(H,W,900,7,.75,seed+7,ax=.006)+.4*brush
    coat=fbm(H,W,1100,3,.4,seed+8)+.35*mid
    gray=np.array((.150,.158,.152),'f4')*np.exp(.10*big+.035*brush+.03*fine)[...,None]
    newer=ss(coat,.35,.5)
    gray=lerp(gray,np.array((.108,.120,.121),'f4')*np.exp(.05*brush+.03*big)[...,None],newer*.8)
    if inner:gray=lerp(gray,np.array((.165,.160,.140),'f4')*np.exp(.05*brush)[...,None],.55*ss(Z+.05*big,1.2,1.9))
    g=tile(gm,300 if inner else 900,1200);lum=g.mean(2)/g.mean();gray*=np.clip(lum,.55,1.5)[...,None]**.7
    tone=rust0;ru=tile(tone,200+seed*37,700);ru_l=ru.mean(2,keepdims=True)
    ruc=np.clip(np.array((.115,.043,.017),'f4')*(ru_l/ru_l.mean())**.8*np.exp(.35*mid+.25*fine)[...,None],0,.5);ruc=lerp(ruc,np.array((.20,.085,.025),'f4'),.5*ss(fine+.5*mid,.6,1.8))
    iron=np.array((.24,.23,.215),'f4')*np.exp(.10*tiny+.10*fine)[...,None]
    c=lerp(gray,np.array((.052,.088,.062),'f4')*np.exp(.08*fine)[...,None],L1);c=lerp(c,np.array((.20,.058,.026),'f4')*np.exp(.08*fine)[...,None],L2)

    rub=1.3*spot(*lk,.07,.10)+1.2*np.exp(-(.9-U)/.012)*(np.abs(Z-1.05)<.5)+(1.5*(spot(.86,.55,.09,.016)+spot(.86,1.55,.09,.016)) if inner else 1.1*spot(.78,1.07,.035,.13));rub=np.clip(rub+.35*S,0,1.4)
    bare=ss(rub+.25*mid,.35,.7);c=lerp(c,lerp(ruc,iron,bare),L3);c=lerp(c,ruc,L4*(1-bare*.9))

    src=(L3*(1-bare)*(r.random((H,W))>.6)).astype('f4');src*=ss(blur(L3,5),.12,.6);dec=np.clip(.9945+.0045*grid(1,W,1,14,seed+9)[0],.975,.9993).astype('f4');rn=runs(blur(src,1.2),dec,seed);rn=blur(rn,1.1)*(1-L2);halo=blur(L4*(1-bare),14)
    c=lerp(c,np.array((.13,.050,.018),'f4'),np.clip(rn*.85*ss(fine+mid,-1.2,1.2)+halo*.75,0,.85)*(1-L3))

    hand=spot(.80 if inner else .78,1.02 if inner else 1.14,.15,.24)*ss(mid+.7*big,-1.2,.9)+.55*np.exp(-(.9-U)/.07)*spot(.9,1.15,9,.30)*ss(mid,-1,1);c=lerp(c,np.array((.020,.017,.013),'f4'),np.clip(hand*.62,0,.7)*(1-.6*L3))
    kick=np.exp(-np.maximum(Z-.06,0)/.16)*ss(fbm(H,W,46,5,.6,seed+11,ax=2.6),.2,1.5);sc=np.zeros((H,W),'f4');S*=0
    for _ in range(90):scratch(r.uniform(.05,.85),r.uniform(.06,.34),r.normal(0,.25),r.uniform(40,260),int(r.integers(4,15)),r.uniform(.3,.9),r.normal(0,.5))
    sc=blur(S,2.2)*ss(fine+.6*mid,-.8,.7);c=lerp(c,np.array((.012,.012,.012),'f4'),np.clip(kick*.45+sc*.62,0,.8)*(1-.4*L3))
    damp=ss(Z+.03*mid+.02*big,.34,.04);c*=(1-.38*damp)[...,None]
    dust=ss(fbm(H,W,240,6,.6,seed+12),.3,1.6)*.20;c=lerp(c,np.array((.17,.155,.13),'f4'),dust*(1-hand.clip(0,1)))

    spl=np.zeros((H,W),'f4')
    for _ in range(420):cv2.circle(spl,(int(r.uniform(0,W)),int(row(.03+r.exponential(.12)))),int(r.lognormal(.7,.6))+1,float(r.uniform(.3,1)),-1,cv2.LINE_AA)
    c=lerp(c,np.array((.075,.062,.045),'f4'),blur(spl,.8)*.6)

    tape=np.zeros((H,W),'f4');gum=np.zeros((H,W),'f4');paper=np.zeros((H,W),'f4')
    def strip(u,z,L,w,a,paper_frac=.0,s=0):
        cx,cy=col(u),row(z);ca,sa=np.cos(a),np.sin(a);x=(X-cx)*ca+(Y-cy)*sa;y=-(X-cx)*sa+(Y-cy)*ca;lx,wy=L*1000/PX/2,w*1000/PX/2
        m=((np.abs(x)<lx+3*fine)&(np.abs(y)<wy+.8*tiny)).astype('f4');k=fbm(H,W,40,4,.6,seed+50+s);keep=ss(k,-.9,-.3);np.maximum(tape,m*keep,out=tape);rim=m*np.exp(-np.minimum(lx-np.abs(x),wy-np.abs(y)).clip(0)/5);np.maximum(gum,np.maximum(m*ss(k,.1,1.3)*.6,rim*.9)*ss(k,-1.3,-.4),out=gum)
        if paper_frac:np.maximum(paper,m*(fbm(H,W,70,5,.62,seed+80+s)+(x/lx)*.5>1.-paper_frac*1.2),out=paper)
    N=[(.62,1.505),(.22,1.50),(.60,1.20),(.235,1.215)] if inner else [(.58,1.72),(.24,1.725),(.57,1.41),(.26,1.40)]
    for i,(u,z) in enumerate(N):strip(u,z,r.uniform(.055,.085),.0185,r.choice((.7,-.7,0,1.5))+r.normal(0,.1),.55 if i in(0,3) else .0,i)
    if not inner:strip(.42,1.86,.24,.048,.03,.25,7);strip(.46,.88,.16,.048,-.05,0,8)
    ghost=((np.abs(U-(.42 if inner else .41))<(.195 if inner else .165))&(np.abs(Z-(1.36 if inner else 1.565))<(.150 if inner else .160))).astype('f4');ghost=blur(ghost,2.);c*=(1+.20*ghost*(1-L1))[...,None]
    c=lerp(c,np.array((.155,.112,.052),'f4'),tape*.40);c=lerp(c,np.array((.032,.025,.017),'f4'),gum*.70);c=lerp(c,np.array((.52,.49,.42),'f4')*np.exp(.05*fine)[...,None],paper*.92)

    ro=.50+.05*brush+.06*big+.05*fine;ro=lerp(ro,.40,newer*.5);ro=lerp(ro,.62,L1);ro=lerp(ro,.86+.05*fine,L3);ro=lerp(ro,.30+.06*fine,L3*bare);ro=lerp(ro,.30,np.clip(hand,0,1)*.65);ro=lerp(ro,.72,np.clip(dust*2+spl*.5,0,1));ro=lerp(ro,.42,tape*.6);ro=lerp(ro,.9,paper);ro=lerp(ro,.75,sc*.6)
    me=L3*bare*(1-.8*hand.clip(0,1));me=np.clip(me,0,1)
    drip=np.zeros((H,W),'f4')
    for _ in range(46):
        x=int(r.uniform(20,W-20));z=r.choice((1.98,1.68,1.0,.33)) if inner else r.choice((1.98,1.20,1.24,1.98));y=int(row(z)+r.uniform(0,30));L=int(r.lognormal(4.4,.6));cv2.line(drip,(x,y),(x+int(r.normal(0,2)),min(H-1,y+L)),1.,int(r.integers(4,8)),cv2.LINE_AA);cv2.circle(drip,(x,min(H-1,y+L)),int(r.integers(4,7)),1.7,-1,cv2.LINE_AA)
    hmm=.045*brush+.05*mid+.012*tiny+.30*blur(drip,2.4)-.13*L1-.12*L2-.16*L3+(.10*fine+.06*tiny+.08)*L4*(1-bare)+.45*blur(L4*(1-bare),6)*(1-L3)+.10*tape+.09*gum*(1+fine*.4)+.16*paper-.10*(tile(gh,300 if inner else 900,1200)<.42)
    if not inner:hmm+=.9*np.exp(-((Z-1.21)/.004)**2)*(1+.25*fbm(H,W,14,2,.5,seed+31))*(1-.4*ss(mid,-.3,.5))
    n=f'door_{side}';save(n+'_c',srgb(c),92);save(n+'_n',normal(hmm,PX,1.35),90);save(n+'_r',np.dstack((np.clip(ro,.04,1),me,np.clip(gum+paper,0,1))),86)
    v=(srgb(c)*255).astype('u1')[::4,::4,::-1];nn=(normal(hmm,PX,1.35)*255).astype('u1')[::4,::4,::-1];return np.hstack((v,nn))
k=sys.argv[1];cv2.imwrite(f'/root/w/shell/door_prev_{k}.jpg',face(k,5 if k=='in' else 9))
