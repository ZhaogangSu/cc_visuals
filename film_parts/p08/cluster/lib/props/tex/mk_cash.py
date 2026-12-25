"""render script"""
import numpy as np,sys,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__)); CL=os.path.abspath(HERE+'/../../..'); W,H=1400,592; S=2; w,h=W*S,H*S
FT=CL+'/fonts/NotoSerifSC-Bold.otf'; F=lambda k:ImageFont.truetype(FT,k)
def nz(r,W_,H_,sc,oc=5,asp=None):
    o=np.zeros((H_,W_)); a=1; t=0
    for i in range(oc):
        n=max(2,int(sc*2**i)); m=r.random((max(2,int(n*(asp or H_/W_))),n)); o+=a*np.asarray(Image.fromarray((m*255).astype('uint8')).resize((W_,H_),Image.BICUBIC),float)/255; t+=a; a*=.55
    return o/t
def plate(back):
    """render script"""
    lay=[Image.new('L',(w,h),0) for _ in range(3)]; U,M,C=[ImageDraw.Draw(i) for i in lay]
    ln=lambda d,x,y,c,k=2:d.line(list(zip(x.tolist(),y.tolist())),fill=c,width=k)
    x=np.linspace(150,w-150,1500); t=np.linspace(0,2*np.pi,2000)
    for i in range(64):
        y0=150+i*(h-300)/63; ln(U,x,y0+13*np.sin(x/47+i*.35)+7*np.sin(x/19-i*.6),120,3)
    def ros(d,cx,cy,R,n,c,m=16,a=.13,q0=.25,k=2,sy=1.):
        for q in np.linspace(q0,1,m): rr=R*q*(1+a*np.cos(n*t+q*7)+.035*np.cos(3*n*t-q*4)); ln(d,cx+rr*np.cos(t),cy+sy*rr*np.sin(t),c,k)

    b0,b1=58,170
    for z in(b0,b1): M.rectangle((z,z,w-z,h-z),outline=250,width=9 if z==b0 else 6)
    M.rectangle((b0+19,b0+19,w-b0-19,h-b0-19),outline=190,width=3); fr=Image.new('L',(w,h),0); f=ImageDraw.Draw(fr); f.rectangle((b0,b0,w-b0,h-b0),fill=105); f.rectangle((b1,b1,w-b1,h-b1),fill=0); lay[1].paste(Image.fromarray(np.maximum(np.asarray(lay[1]),np.asarray(fr)))); M=ImageDraw.Draw(lay[1])
    mid=(b0+b1)/2; am=(b1-b0)/2-16
    for ph in np.linspace(0,2*np.pi,7)[:-1]:
        u=np.linspace(b1,w-b1,3000)
        for yy in(mid,h-mid): ln(M,u,yy+am*np.sin(u/24+ph)*(.75+.25*np.cos(u/9)),225,3)
        u=np.linspace(b1,h-b1,1500)
        for xx in(mid,w-mid): ln(M,xx+am*np.sin(u/24+ph)*(.75+.25*np.cos(u/9)),u,225,3)

    cx,cy=w*(.5 if back else .47),h*.5; rx,ry=365,430; ov=Image.new('L',(w,h),0); o=ImageDraw.Draw(ov); yy=np.arange(-ry,ry,7)
    for v in yy: q=rx*(1-(v/ry)**2)**.5; o.line((cx-q,cy+v,cx+q,cy+v),fill=205,width=4)
    r=np.random.default_rng(8+back)
    for i in range(6): a=i*np.pi/3+.3; ros(o,cx+95*np.cos(a),cy+125*np.sin(a),190,5+i%3,235,10,.22,.2,4)
    ros(o,cx,cy,300,16,30,7,.1,.15,7,1.18); ros(o,cx,cy,170,8,15,4,.2,.3,8,1.1)
    ma=Image.new('L',(w,h),0); ImageDraw.Draw(ma).ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=255); hal=Image.new('L',(w,h),0); ImageDraw.Draw(hal).ellipse((cx-rx-52,cy-ry-52,cx+rx+52,cy+ry+52),fill=255)
    lay[0].paste(0,(0,0),hal); lay[1].paste(ov,(0,0),ma); M=ImageDraw.Draw(lay[1]); U=ImageDraw.Draw(lay[0])
    M.ellipse((cx-rx-8,cy-ry-8,cx+rx+8,cy+ry+8),outline=250,width=13)
    for i in range(96): a=i/96*2*np.pi; M.ellipse((cx+(rx+31)*np.cos(a)-11,cy+(ry+31)*np.sin(a)-11,cx+(rx+31)*np.cos(a)+11,cy+(ry+31)*np.sin(a)+11),outline=215,width=4)

    bx=w*.785; ros(U,bx,h*.5,330,14,200,24,k=3); ros(M,bx,h*.5,330,14,95,9,k=3)
    M.text((bx,h*.5-(0 if back else 30)),'100' if back else '壹佰',font=F(265 if back else 215),fill=250,anchor='mm',stroke_width=13,stroke_fill=0)
    if not back:
        M.text((bx,h*.665),'道 具 券',font=F(74),fill=235,anchor='mm',stroke_width=7,stroke_fill=0)
    M.text((cx,h-b1-34),'影视道具  不作流通',font=F(40),fill=230,anchor='mm',stroke_width=5,stroke_fill=0)

    for sx in(0,1):
        for sy in(0,1):
            ex,ey=(268 if sx==0 else w-268),(212 if sy==0 else h-212); P=[(ex+(178+13*np.cos(12*a))*np.cos(a),ey+(112+11*np.cos(12*a))*np.sin(a)) for a in t[::8]]; M.polygon(P,fill=225); M.line(P,fill=0,width=5); P=[(ex+158*np.cos(a),ey+94*np.sin(a)) for a in t[::8]]; M.line(P,fill=40,width=4)
            M.text((ex,ey-6),'100',font=F(124),fill=10,anchor='mm')

    px=w*(.235 if not back else .70);
    if not back:
        C.rectangle((px-62,b1+8,px+62,h-b1-8),fill=170)
        for i in range(60): y0=b1+8+i*(h-2*b1-16)/60; C.line((px-62,y0,px+62,y0+34),fill=250,width=7); C.line((px+62,y0,px-62,y0+34),fill=70,width=4)
        C.rectangle((px-74,b1+8,px-68,h-b1-8),fill=230); C.rectangle((px+68,b1+8,px+74,h-b1-8),fill=230)
        lay[0].paste(0,(int(px-76),b1,int(px+76),h-b1))
    return [np.asarray(i.resize((W,H),Image.LANCZOS),float)/255 for i in lay]
PL=None
def face(v,back):
    global PL
    if PL is None: PL=[plate(False),plate(True)]
    r=np.random.default_rng(900+v*2+back); rv=np.random.default_rng(70+v); N=lambda sc,oc=5:nz(r,W,H,sc,oc)
    U,M,C=[a.copy() for a in PL[back]]
    if not back:
        im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); s=f'DJ {rv.integers(1000,9999)} {rv.integers(1000,9999)}'
        d.text((w*.745,h*.205),s,font=F(62),fill=250,anchor='mm'); d.text((w*.30,h*.80),s,font=F(58),fill=250,anchor='lm') if v%2 else None; M=np.maximum(M*(1-np.asarray(im.filter(ImageFilter.MaxFilter(9)).resize((W,H)),float)/255*.6),np.asarray(im.resize((W,H),Image.LANCZOS),float)/255)
    X,Y=np.meshgrid(np.arange(W)/W,np.arange(H)/H); A=W/H; wear=N(5,6); fib=N(210,2); stain=N(2,5); grime=N(8,5); age=(.35,.55,.8,.5,1.,.65,.9,.45)[v]
    fold=np.zeros((H,W)); hard=np.zeros((H,W))
    for p,s in((.5+r.normal(0,.01),1),(.25+r.normal(0,.02),.7),(.75+r.normal(0,.02),.6),(r.uniform(.08,.92),.45)): q=X-p-.004*np.sin(Y*5+p*9)-.03*(r.random()-.5)*(Y-.5); fold=np.maximum(fold,s*np.exp(-(q/.0028)**2)); hard+=s*.10*np.tanh(q/.004)*np.exp(-np.abs(q)/.03)
    q=Y-.5-.006*np.sin(X*4)-r.normal(0,.015); fold=np.maximum(fold,.9*np.exp(-(q/.0062)**2)); hard+=.09*np.tanh(q/.01)*np.exp(-np.abs(q)/.07)
    for _ in range(int(16+40*age)):
        a,b,c=r.uniform(0,1),r.uniform(0,1),r.uniform(0,np.pi); dx,dy=(X-a)*A,(Y-b); q=dx*np.sin(c)-dy*np.cos(c); l=dx*np.cos(c)+dy*np.sin(c); L=r.uniform(.05,.3); e=np.exp(-(l/L)**2); fold=np.maximum(fold,.5*np.exp(-(q/.0045)**2)*e); hard+=.05*np.tanh(q/.006)*np.exp(-np.abs(q)/.05)*e
    edge=np.minimum.reduce([X*A,(1-X)*A,Y,1-Y]); cor=np.minimum.reduce([np.hypot((X-i)*A,Y-j) for i in(0,1) for j in(0,1)])
    rub=np.clip(1.12-.85*fold*(.4+wear)-np.clip((wear-.57)*4.5*age,0,.55)-.35*np.exp(-cor/.10)*age,0,1)*(.80+.34*fib)*(1-.22*age)
    P=np.array((206,208,186.))*(1-.05*rv.random())+rv.normal(0,3,3)
    a=np.ones((H,W,1))*P; a*=(1-.13*age*np.clip(stain-.42,0,1)*3-.06*(fib-.5))[...,None]
    ink=np.array((40,54,48.) if not back else (42,84,62.)); un=np.array((122,146,122.) if not back else (112,150,118.)); cc=np.array((150,62,48.))
    mul=lambda a,k,c,o:a*(1-(k*o)[...,None]*(1-c/np.array((206,208,186.))))
    a=mul(a,U,un,.80*rub); a=mul(a,C,cc,.88*rub); a=mul(a,M,ink,.93*rub)

    th=np.exp(-(((X-.06)*A/.30)**2+((Y-.55)/.35)**2))+np.exp(-(((X-.95)*A/.28)**2+((Y-.45)/.35)**2)); a*=(1-(.26*age*th*(.3+grime)+.34*np.exp(-edge/.022)*(.3+grime)*age+.30*np.exp(-cor/.07)*age+.20*np.clip(fold,0,1)*np.clip(grime-.4,0,1)*2)[...,None]*np.array((.92,1,1.12)))
    a*=(1+hard)[...,None]
    im=Image.fromarray(np.clip(a,0,255).astype('uint8')); ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    if v in(1,4,6) and not back:
        t_=Image.new('RGBA',(330,130),(0,0,0,0)); e=ImageDraw.Draw(t_); e.text((165,60),('','6-14','','','欠 2','','×37')[v],font=ImageFont.truetype(CL+'/fonts/'+HW,76) if HW else F(70),fill=(34,48,120,165),anchor='mm'); t_=t_.rotate(rv.uniform(-14,18),expand=True,resample=Image.BICUBIC); ov.alpha_composite(t_,(int(W*.52),int(H*(.56 if v==4 else .22))))
    if v in(2,5,6) and back==(v==5):
        t_=Image.new('RGBA',(200,200),(0,0,0,0)); e=ImageDraw.Draw(t_); e.ellipse((14,14,186,186),outline=(160,30,30,190),width=8); e.text((100,96),'点讫',font=F(62),fill=(160,30,30,190),anchor='mm'); k=np.asarray(t_).copy(); k[...,3]=(k[...,3]*np.clip(nz(rv,200,200,14,3)*2.2-.45,0,1)).astype('uint8'); t_=Image.fromarray(k).rotate(rv.uniform(-40,40),expand=True,resample=Image.BICUBIC); ov.alpha_composite(t_,(int(W*rv.uniform(.55,.72)),int(H*.42)))
    im.paste(ov,(0,0),ov); return im.filter(ImageFilter.GaussianBlur(.4))
HW=next((f for f in os.listdir(CL+'/fonts') if any(k in f for k in('MaShan','Kai','Hand','ZhiMang','LongCang','LiuJian'))),None)
def edge():
    """render script"""
    r=np.random.default_rng(5); EW,EH=2816,832; n=104; th=r.lognormal(0,.28,n); th/=th.sum(); e=np.r_[0,np.cumsum(th)]*EH
    x=np.arange(EW)/EW; per=lambda k,a:sum(a/(i**.9)*np.sin(2*np.pi*(i*x+r.random())) for i in r.integers(1,k,5)); w0=per(9,3.0); Y=np.arange(EH)[:,None]+w0[None]*np.sin(np.linspace(0,np.pi,EH))[:,None]
    ti=np.clip(np.searchsorted(e,np.clip(Y,0,EH-.01).ravel(),'right')-1,0,n-1).reshape(EH,EW); f=(Y-e[ti])/(e[ti+1]-e[ti])
    tone=np.clip(r.normal(.86,.12,n),.45,1.06); tone[r.random(n)<.13]*=.62; tone*=1-.10*np.convolve(r.normal(0,1,n+8),np.ones(9)/3,'valid')
    row=lambda k:sum(.6**i*np.asarray(Image.fromarray(r.random((n,k*2**i)).astype('f')).resize((EW,n),Image.BICUBIC,box=(0,0,k*2**i,n)),float) for i in range(4))/2.18
    L=row(14); L=(L-.5)*.42; short=np.clip((row(9)-.36)/.05,0,1)*.6+.4; short[r.random(n)<.5]=1
    xi=np.broadcast_to(np.arange(EW),ti.shape); v=tone[ti]+L[ti,xi]; gap=np.clip(np.minimum(f,1-f)/.20,0,1); g0=r.uniform(.25,.8,n+1); g0[r.random(n+1)<.12]=.05; dk=np.where(f<.5,g0[ti],g0[ti+1]); v*=dk+(1-dk)*gap; v*=short[ti,xi]; v*=.93+.14*r.random((EH,EW))
    big=nz(r,EW,EH,7,5); v*=1-.42*np.clip(big-.52,0,1)*2.2; v*=1-.10*(1-np.sin(np.linspace(0,np.pi,EH))[:,None])
    warm=np.clip(r.normal(.5,.3,n),0,1)[ti][...,None]; c=np.array((226,225,204.))*warm+np.array((206,216,198.))*(1-warm); ink=((r.random(n)<.2)[ti]*np.clip(L[ti,xi]/.06+.3,0,1))[...,None]*.7; c=c*(1-ink)+np.array((128,152,132.))*ink
    a=np.clip(c*v[...,None],0,255); k=128; a[:,-k:]=a[:,-k:]*(1-np.linspace(0,1,k))[None,:,None]+a[:,:k][:,::-1]*np.linspace(0,1,k)[None,:,None]; return Image.fromarray(a.astype('uint8')[::-1])
if __name__=='__main__':
    k=sys.argv[1:] or['face','edge']
    if 'edge' in k: edge().save(HERE+'/cash_edge.jpg',quality=88)
    if 'face' in k:
        o=Image.new('RGB',(W*2,H*8))
        for v in range(8):
            a,b=face(v,False),face(v,True); o.paste(a,(0,H*(7-v))); o.paste(b,(W,H*(7-v)))
            if v==3: q=Image.new('RGB',(W,H*2)); q.paste(a,(0,0)); q.paste(b,(0,H)); q.save(CL+'/takes/13-06/bill.jpg',quality=88)
        o.save(HERE+'/cash_face.jpg',quality=80)
