import numpy as np,cv2,math
from PIL import Image,ImageDraw,ImageFont
rg=np.random.default_rng(303)
W,H=4096,1632;MM=W/397.0;PI=math.pi
def fn(w,h,wl,rough=.5,oct=5,ax=1.,ay=1.,seed=0):
    """render script"""
    r=np.random.default_rng(seed+977);fx=np.fft.rfftfreq(w)*ax;fy=np.fft.fftfreq(h)[:,None]*ay;f=np.sqrt(fx*fx+fy*fy)*wl
    a=np.where(f<.35,0,1/np.maximum(f,1)**(1+2*(1-rough)))*(f<2**oct);n=np.fft.irfft2(np.fft.rfft2(r.standard_normal((h,w)))*a,s=(h,w));return ((n-n.mean())/n.std()).astype(np.float32)
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def scan(n,k,w,h,s,gray=False,off=(0,0)):
    im=cv2.imread(f'mat/{n}/{n}_2K-JPG_{k}.jpg',0 if gray else 1);im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA);im=np.roll(im,off,(0,1));a=np.tile(im,(h//im.shape[0]+1,w//im.shape[1]+1)+(() if gray else (1,)))[:h,:w];return (a if gray else a[...,::-1]).astype(np.float32)/255
def mix(a,b,m):return a+(b-a)*(m[...,None] if a.ndim==3 else m)
C=lambda *c:np.array(c,np.float32)/255
def F(n,s):return ImageFont.truetype(n,int(s))
def scratches(w,h,n,L,wd,ang,spread,seed,gate=None):
    r=np.random.default_rng(seed);m=np.zeros((h,w),np.float32)
    for i in range(n):
        x,y=r.uniform(0,w),r.uniform(0,h);l=L*r.pareto(1.6)*.5+L*.15;l=min(l,L*5);t=ang+r.normal(0,spread);k=r.normal(0,.25);P=[]
        for q in np.linspace(0,1,12):P.append((x+math.cos(t+k*q)*l*q,y+math.sin(t+k*q)*l*q))
        t_=np.zeros((h,w),np.uint8) if False else None
        cv2.polylines(m,[np.int32(np.array(P)*8)],False,float(r.uniform(.45,1)),max(1,int(round(r.choice([1,1,1,2,2,3])*wd))),cv2.LINE_AA,3)
    g=fn(w,h,26,.6,4,seed=seed);return m*ss(g,-.9,.2)
def nicks(w,h,n,mm,seed,dens=None):
    r=np.random.default_rng(seed);m=np.zeros((h,w),np.uint8);i=0
    while i<n:
        x,y=r.uniform(0,w),r.uniform(0,h)
        if dens is not None and r.random()>dens[int(y),int(x)]:continue
        s=min(3.4,.22*(1+r.pareto(1.5)))*mm;a=r.uniform(0,PI);e=r.uniform(.25,.9);k=r.integers(6,12);P=[]
        for q in range(k):t=q/k*2*PI;R=s*r.uniform(.55,1.2);u,v=R*math.cos(t),R*e*math.sin(t);P.append((x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a)))
        cv2.fillPoly(m,[np.int32(np.array(P)*8)],255,cv2.LINE_AA,3);i+=1
    X_,Y_=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32));a,b=fn(w,h,26,.75,5,seed=seed+90),fn(w,h,26,.75,5,seed=seed+91);return cv2.remap(m.astype(np.float32)/255,X_+a*.16*mm,Y_+b*.16*mm,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def prints(w,h,L,mm,seed):
    """render script"""
    r=np.random.default_rng(seed);out=np.zeros((h,w),np.float32);Y,X=np.mgrid[0:h,0:w].astype(np.float32);wn=fn(w,h,90,.4,3,seed=seed)
    for x,y,a in L:
        dx,dy=X-x,Y-y;u=(dx*math.cos(a)+dy*math.sin(a))/(8*mm);v=(-dx*math.sin(a)+dy*math.cos(a))/(11.5*mm);d=np.sqrt(u*u+v*v);k=(d<1.15);d2=np.sqrt((u*1.25)**2+(v-.25)**2)+.05*wn
        ri=.5+.5*np.sin(d2*2*PI*17);p=ss(1.05-d+.10*wn,0,.35)*(.35+.65*ri)*r.uniform(.6,1);out=np.maximum(out,p*k)
    return out
def normal(hgt,s):
    gx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1))*.5*s;gy=(np.vstack([hgt[1:],hgt[-1:]])-np.vstack([hgt[:1],hgt[:-1]]))*.5*s
    n=np.dstack([-gx,gy,np.ones_like(gx)]);n/=np.linalg.norm(n,axis=2,keepdims=True);return n*.5+.5
def save(a,p,q=92):
    Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(p,quality=q,subsampling=0) if p.endswith('jpg') else Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(p)
RED=C(150,20,20);CR=C(226,212,176);YE=C(214,160,48);BK=C(26,18,16);DR=C(92,12,16)
X=lambda mm_:W/2+mm_*MM
Y=lambda z:(158-z)*MM

def label():
    S2=2;im=Image.new('RGB',(W*S2,H*S2),tuple(int(v*255) for v in RED));d=ImageDraw.Draw(im);t=lambda c:tuple(int(v*255) for v in c)
    x=lambda m:X(m)*S2;y=lambda z:Y(z)*S2;m=MM*S2
    def tx(cx,cz,s,f,h,col,sh=None,out=0,squash=1.,track=0):
        ft=F(f,h*m);ww=[ft.getlength(ch)+track*m for ch in s];w=sum(ww);b=ft.getbbox(s);l=Image.new('L',(int(w+80),int(h*m*1.8)),0);q=ImageDraw.Draw(l);px=40
        for ch,wi in zip(s,ww):q.text((px,h*m*.3),ch,font=ft,fill=255);px+=wi
        l=l.resize((int(l.width*squash),l.height));bb=l.getbbox();l=l.crop((bb[0]-40,bb[1]-40,bb[2]+40,bb[3]+40));o=(int(x(cx)-l.width/2),int(y(cz)-l.height/2))
        a=np.array(l)
        if sh is not None:
            for k in range(int(.9*m)):im.paste(t(sh),(o[0]+k,o[1]+k),l) if k%3==0 else None
        if out:im.paste(t(BK if sh is None else sh),o,Image.fromarray(cv2.dilate(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(out*m)|1,)*2))))
        im.paste(t(col),o,l);return l.width/m
    for c in(0,198.5):

        cx,cz,rw,rh=c,43,47,27
        box=(x(cx-rw),y(cz+rh),x(cx+rw),y(cz-rh))
        d.ellipse((box[0]-1.5*m,box[1]-1.5*m,box[2]+1.5*m,box[3]+1.5*m),fill=t(BK));d.ellipse((box[0]-.9*m,box[1]-.9*m,box[2]+.9*m,box[3]+.9*m),fill=t(CR))
        lay=Image.new('RGB',im.size,t(YE)) if c==0 else lay0.copy()
        mk=Image.new('L',im.size,0);ImageDraw.Draw(mk).ellipse(box,fill=255);q=ImageDraw.Draw(lay)
        if c==0:lay0=lay.copy()
        for k in range(36):
            a0=PI*k/18;
            if k%2==0:q.polygon([(x(cx+8),y(cz+4)),(x(cx+8)+90*m*math.cos(a0),y(cz+4)+90*m*math.sin(a0)),(x(cx+8)+90*m*math.cos(a0+PI/18),y(cz+4)+90*m*math.sin(a0+PI/18))],fill=t(C(226,182,84)))
        q.ellipse((x(cx+8-10),y(cz+4+10),x(cx+8+10),y(cz+4-10)),fill=t(CR))
        hill=lambda a,b,ph,base,col:q.polygon([(x(cx-60),y(0))]+[(x(cx+s),y(base+a*math.sin(s/b+ph)+.8*math.sin(s/3.1+ph*3))) for s in range(-60,61)]+[(x(cx+60),y(0))],fill=t(col))
        hill(7,19,2.2,cz+2,C(112,28,20));hill(5,15,.4,cz-7,BK)
        for s in range(-44,45,5):
            for r_ in range(4):q.ellipse((x(cx+s+r_*1.7)-1.5*m,y(cz-13-r_*3.8)-1.1*m,x(cx+s+r_*1.7)+1.5*m,y(cz-13-r_*3.8)+1.1*m),fill=t(C(134,96,34)))
        im.paste(lay,(0,0),mk)
        tx(c,122,'CAFÉ','Oswald.ttf',11,YE,None,0,1.12,1.6)
        for sgn in(-1,1):d.rectangle((min(x(c+sgn*19),x(c+sgn*50)),y(122.7),max(x(c+sgn*19),x(c+sgn*50)),y(121.6)),fill=t(YE))
        w=tx(c,98,'Loma Brava','AlfaSlabOne-Regular.ttf',23,CR,BK,1.3,.80);print('牌名宽',w)
        tx(c,10.5,'MOLIDO FINO · PARA GRECA','Oswald.ttf',5.2,CR,None,0,1.1,.5)
    for c in(-111,99):
        bx=(x(c-19),y(112),x(c+19),y(30));d.rectangle(bx,fill=t(CR));d.rectangle((bx[0]+.8*m,bx[1]+.8*m,bx[2]-.8*m,bx[3]-.8*m),outline=t(BK),width=int(.35*m))
        L=['PREPARACIÓN','','Llene la greca con agua','hasta la válvula.','Ponga el café sin apretar.','Fuego lento. Cuando suba,','apague y tape.','','Consérvese en lugar','fresco y seco.','','CONTENIDO NETO','1 LIBRA (453 g)','','Tostado y empacado','para Loma Brava']
        for i,s in enumerate(L):tx(c,105-i*4.6,s,'Oswald.ttf',3.0,BK,None,0,1) if s else None
    d.rectangle((0,y(134.6),W*S2,y(131.4)),fill=t(YE));d.rectangle((0,y(130.6),W*S2,y(130.1)),fill=t(CR))
    return np.array(im.resize((W,H),Image.LANCZOS)).astype(np.float32)/255
L=label();L0=L.copy()
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);z=158-yy/MM;s_=(xx-W/2)/MM
n1=fn(W,H,420,.45,6,seed=1);n2=fn(W,H,60,.6,6,seed=2);n3=fn(W,H,700,.4,4,seed=3);nf=fn(W,H,9,.8,3,seed=4);nv=fn(W,H,120,.6,6,1,9,seed=5);nh=fn(W,H,150,.6,6,9,1,seed=6)

hsv_f=ss(n3+.5*np.sin((s_-60)/397*2*PI),-.3,1.8);L=mix(L,L*C(255,205,180)+C(26,20,16),hsv_f*.35);L*=(1+.035*n1+.012*nf)[...,None];L=L*C(255,246,226)
SEAM=-86.
sd=np.abs(s_-SEAM);seam=ss(3.1+.10*n2-sd,0,.12)
bead=lambda c:np.exp(-((z-c)/1.0)**2)

ed=1.5*np.exp(-np.maximum(z-3.2,0)/1.1)+1.3*np.exp(-np.maximum(137.2-z,0)/.9)*(z<138)+.55*bead(75.5)+.5*bead(72.5)+.35*np.exp(-np.abs(sd-3)/.7)
def dent(a,c,w,h):q=((s_-a)/w)**2+((z-c)/h)**2;return np.exp(-(np.sqrt(q)-1)**2*9)*.62+np.exp(-q*2)*.25
de=dent(42,38,13,9)+dent(-38,113,9,6)+dent(14,17,6,4)+dent(-120,60,14,12)+dent(150,90,10,14)
chip=ss(ed+de*.75+.42*n2+.22*n1+.10*nf,1.32,1.42)
dens=np.clip(.12+.5*ss(n1,.3,1.6)+.8*np.exp(-z/18)+.35*np.exp(-np.abs(z-128)/10)+de*.8,0,1)
nk=nicks(W,H,520,MM,11,dens);nk2=nicks(W,H,1500,MM*.42,12,dens)
sc=np.maximum(scratches(W,H,190,9*MM,1,0.05,.35,21),scratches(W,H,120,10*MM,1,PI/2,.5,22));hair=scratches(W,H,900,13*MM,1,0.0,.8,23)
P2=np.clip(np.max([chip,nk,nk2*.9,ss(sc,.35,.8)],0),0,1)
paint=(1-P2)*(1-seam)*ss(137.4-z,0,.15)*ss(z-2.6,0,.2)

tin=mix(C(150,146,138)*np.ones((H,W,1),np.float32),C(104,97,88),ss(n1+.6*nv,-.6,1.5))*(1+.05*nh+.03*nf)[...,None]
rust=scan('Rust006','Color',W,H,.30);rust=rust*C(255,235,215)*1.02
rm=ss(n2*.8+.6*n1+.35*nf+1.1*np.exp(-z/3.0)+1.0*np.exp(-np.abs(z-138)/1.6)+.8*np.exp(-np.abs(sd-2.6)/.8),.55,1.5)
rm=np.maximum(rm,ss(cv2.GaussianBlur(nk,(0,0),2)*1.3+.2*n2,.3,1.)*.55);dark=C(46,34,28)
metal_c=mix(tin,rust,rm*.92)
col=mix(metal_c,L,paint)

pb=cv2.GaussianBlur(paint,(0,0),1.3);col=mix(col,C(178,120,96)*np.ones_like(col),np.clip(paint*(1-pb)*1.6,0,1)*.45)
halo=np.clip(cv2.GaussianBlur((1-paint)*rm,(0,0),7)*1.5,0,1)*paint;col=mix(col,col*C(170,112,70),halo*.75)

col=mix(col,col*.82+.13,np.clip(hair*.5,0,1)*paint*.55)

nb=fn(W,H,330,.35,5,2,1,seed=8);gr=ss(n1*.35+.25*nh+.55*nb+.5*n3+.9*np.exp(-z/9)+.8*np.exp(-np.maximum(131-z,0)/3.5),.5,3.0);col=mix(col,col*C(120,96,74),gr*.72)
drip=np.zeros((H,W),np.float32)
for q,(a,l,w) in enumerate(((27,56,1.5),(31.5,24,1.0),(-62,70,1.7),(-25,17,.9),(88,60,1.4),(160,80,1.6),(-150,40,1.2))):
    c=a+.7*np.sin(z/9+q)+.25*np.sin(z/2.3+q);e=w*(1+.5*np.exp(-((z-(137-l))/2.2)**2));dd=np.abs(s_-c)/e;ins=(z>137-l-1.2)*(z<137);drip=np.maximum(drip,ins*(ss(1-dd,0,.35)*.32+np.exp(-((dd-.86)/.13)**2)*.85)*ss(n2,-1.6,.4))
col=mix(col,col*C(118,78,46)+C(10,6,3),np.clip(drip,0,1)*.62)
wl=7.2+1.5*np.interp(xx[0],np.arange(W),cv2.GaussianBlur(n1[800:801],(0,0),40)[0])[None,:]+.35*n1[700:701]
wet=ss(wl-z,0,.5);ring=np.exp(-((z-wl)/.42)**2)*ss(n2,-1.4,.3);ring2=np.exp(-((z-wl+2.4+.3*n1[300:301])/.3)**2)*ss(n2,-.8,.8)
col=mix(col,col*C(140,112,88),wet*.55);col=mix(col,C(186,174,150)*np.ones_like(col),np.clip(ring*.55+ring2*.35,0,1)*.6);col=mix(col,rust,np.clip(wet*ss(n2+.4*nf,.3,1.4),0,1)*.75)
save(col,'gen/body_c.jpg',93)
fpt=prints(W,H,[(X(a),Y(b),c) for a,b,c in((-58,92,.5),(-53,70,.2),(-55,48,.1),(60,97,-.4),(64,74,-.2),(20,120,.9),(48,62,-.5),(-20,24,1.2),(-10,128,.4),(33,84,2.))],MM,31)
smear=ss(.45*nh+.6*nb+.3*n1,-.2,1.9)
rough=.21+.05*n1+.02*nf+.24*gr+.20*smear*.8+.17*fpt+.25*np.clip(hair*.5,0,1)+.35*np.clip(drip,0,1)+.3*wet+.35*ring
rough=mix(.42+.08*nf+.05*nh,rough,paint);rough=mix(rough,.88+0*rough,rm*(1-paint))
metal=(1-paint)*(1-rm)*.92*(1-.6*gr);orm=np.dstack([np.clip(rough,.12,.95),np.clip(metal,0,1),np.clip(fpt,0,1)]);save(orm,'gen/body_r.jpg',84)
hg=paint*.05+rm*(1-paint)*(.03*nf+.03*n2)+drip*.012+ring*.02+.006*n2*paint+.02*seam;hg-=.02*np.clip(sc,0,1)
hg=cv2.GaussianBlur(hg,(0,0),.7);save(normal(hg,MM*.9),'gen/body_n.jpg',92)

Q=2048;K=1640/2/65.5;c0=Q/2;c1=Q-1640/2
y2,x2=np.mgrid[0:Q,0:Q].astype(np.float32);px,py=(x2-c0)/K,-(y2-c1)/K;r=np.hypot(px,py);th=np.arctan2(py,px);strip=(y2<400)
v=np.where(y2<200,y2/200,(y2-200)/200)
m1=fn(Q,Q,380,.45,6,seed=41);m2=fn(Q,Q,55,.6,6,seed=42);m3=fn(Q,Q,8,.8,3,seed=43);m4=fn(Q,Q,140,.6,5,seed=44)
im=Image.new('L',(Q*2,Q*2),0);d=ImageDraw.Draw(im)
def arc(s,f,h,R,mid,flip=False,trk=.6):
    ft=F(f,h*K*2);ws=[ft.getlength(c)+trk*K*2 for c in s];tot=sum(ws);a=mid+(tot/2/(R*K*2))*(1 if not flip else -1)
    for ch,w in zip(s,ws):
        da=w/(R*K*2);a_=a-da/2 if not flip else a+da/2;t=Image.new('L',(int(h*K*4),)*2,0);ImageDraw.Draw(t).text((t.width/2,t.height/2),ch,font=ft,fill=255,anchor='mm');t=t.rotate(math.degrees(a_)-90 if not flip else math.degrees(a_)+90,Image.BICUBIC);X_,Y_=c0*2+R*K*2*math.cos(a_),c1*2-R*K*2*math.sin(a_);im.paste(255,(int(X_-t.width/2),int(Y_-t.height/2)),t);a=a-da if not flip else a+da
arc('GIRE PARA CERRAR','Oswald.ttf',6.0,45,PI/2);arc('CAFÉ LOMA BRAVA','Oswald.ttf',6.0,45,-PI/2,True)
emb=np.array(im.resize((Q,Q),Image.LANCZOS)).astype(np.float32)/255;emb*=(~strip)
for a0 in(0,PI):
    dd=(th-a0+PI)%(2*PI)-PI;emb=np.maximum(emb,(np.abs(r-45)<.7)*(np.abs(dd)<.22)*1.);emb=np.maximum(emb,(dd<-.20)*(dd>-.31)*(np.abs(r-45)<(dd+.31)*26)*1.)
emb=cv2.GaussianBlur(emb,(0,0),1.6)
base=C(158,26,22)*np.ones((Q,Q,3),np.float32);yr=ss(1.5-np.abs(r-53.4),0,.12)*(~strip);base=mix(base,YE*np.ones_like(base),yr)
fade=ss(m1+.3,-.6,1.6);base=mix(base,base*C(255,190,165)+C(48,38,32),fade*.45);base*=(1+.03*m4+.012*m3)[...,None]

e=np.where(strip,1.35*np.exp(-v/.10)+1.45*np.exp(-(1-v)/.13)+.25,1.6*np.exp(-np.abs(r-62.5)/1.2)+.8*np.exp(-np.abs(r-57)/.7)+.5*np.exp(-np.abs(r-37.6)/.6)+.45*emb+.25*np.exp(-(r/16)**2))
chp=ss(e+.40*m2+.25*m1+.1*m3,1.28,1.4)
if 1:
    ang=np.where(y2<200,x2/Q*PI,x2/Q*PI+PI);fl=.5+.5*np.cos(ang*60);chp=np.maximum(chp,strip*ss(fl+.45*m2+.25*m1+.12*m3,1.18,1.34)*.95)
sc2=np.maximum(scratches(Q,Q,130,11*K,1.2,.6,1.2,51),0);hr2=scratches(Q,Q,900,15*K,1,.2,1.5,52)

ac=np.zeros((Q,Q),np.float32);r5=np.random.default_rng(5)
for i in range(150):
    R=r5.uniform(20,62);a=r5.uniform(0,360);cv2.ellipse(ac,(int(c0*8),int(c1*8)),(int(R*K*8),)*2,0,a,a+r5.uniform(5,55),float(r5.uniform(.3,.9)),1,cv2.LINE_AA,3)
nk=nicks(Q,Q,330,K*.8,53)
pt=1-np.clip(np.max([chp,nk,ss(sc2,.4,.85)],0),0,1)
tin2=mix(C(158,154,146)*np.ones((Q,Q,1),np.float32),C(112,104,94),ss(m1+.4*m4,-.6,1.5))*(1+.03*m3)[...,None];rust2=scan('Rust006','Color',Q,Q,.36)*C(255,235,215)
rm2=ss(m2*.7+.6*m1+.3*m3+np.where(strip,1.2*np.exp(-(1-v)/.12),.5*np.exp(-np.abs(r-57)/1.0)),.75,1.7)
co=mix(mix(tin2,rust2,rm2*.9),base,pt);pb=cv2.GaussianBlur(pt,(0,0),1.6);co=mix(co,C(190,140,116)*np.ones_like(co),np.clip(pt*(1-pb)*1.7,0,1)*.5)
halo=np.clip(cv2.GaussianBlur((1-pt)*rm2,(0,0),8)*1.5,0,1)*pt;co=mix(co,co*C(175,118,76),halo*.7);wh=np.clip(hr2*.5+ac*.6+.25*ss(m4+.8*np.exp(-(r/30)**2),.4,1.8)*(~strip),0,1);co=mix(co,co*.75+.20,wh*pt*.55)
g2=ss(m1*.6+.6*m4+np.where(strip,.3+.9*(1-fl),1.1*np.exp(-np.abs(r-55.6)/1.0)+1.1*np.exp(-np.abs(r-36.6)/.9)),.8,2.2);co=mix(co,co*C(104,82,64),g2*.75);save(co,'gen/lid_c.jpg',93)
fp2=prints(Q,Q,[(c0+a*K,c1-b*K,c) for a,b,c in((18,-30,.3),(-26,18,1.),(34,12,-.6),(-8,-46,1.4),(4,30,.1))],K,61)
ro=.24+.05*m1+.24*g2+.18*fp2+.3*wh+.12*ss(m4,0,1.8);ro=mix(.38+.05*m3+0*ro,ro,pt);ro=mix(ro,.88+0*ro,rm2*(1-pt));save(np.dstack([np.clip(ro,.12,.95),np.clip((1-pt)*(1-rm2)*.92,0,1),0*ro]),'gen/lid_r.jpg',90)
hh=pt*.05+emb*.55+rm2*(1-pt)*(.03*m3+.03*m2)+.006*m2*pt-.02*np.clip(sc2,0,1);save(normal(cv2.GaussianBlur(hh,(0,0),.7),K*.9),'gen/lid_n.jpg',92)

def tape(w,h,word,wmm,hmm,font,size,seed,ink,tilt,wd):
    r=np.random.default_rng(seed);k=w/wmm;a=fn(w,h,300,.5,6,seed=seed);b=fn(w,h,40,.65,5,1,7,seed=seed+1);f=fn(w,h,7,.8,3,seed=seed+2);g=fn(w,h,130,.6,5,seed=seed+3)
    c=C(205,184,134)*np.ones((h,w,3),np.float32);c*=(1+.04*a+.03*b+.03*f)[...,None];Yy,Xx=np.mgrid[0:h,0:w].astype(np.float32);e=np.minimum(np.minimum(Yy,h-Yy),np.minimum(Xx,w-Xx))/k
    dirt=np.clip(1.0*np.exp(-e/1.0)*ss(g,-1.2,.8)+.40*ss(a+.35*g+.1*b,.2,3.2),0,1);c=mix(c,c*C(120,96,72),dirt*.8)
    S=3;im=Image.new('L',(w*S,h*S),0);ft=F(font,size*k*S)
    if font=='Caveat.ttf':ft.set_variation_by_axes([600])
    ws=[ft.getlength(q) for q in word];x=(w*S-sum(ws)*.97)/2;yb=h*S*.745
    for i,(q,wi) in enumerate(zip(word,ws)):
        t=Image.new('L',(int(size*k*S*2.4),)*2,0);ImageDraw.Draw(t).text((t.width*.3,t.height*.62),q,font=ft,fill=255,anchor='ls');sc_=r.uniform(.94,1.07);t=t.resize((int(t.width*sc_),int(t.height*r.uniform(.93,1.08))),Image.BICUBIC).rotate(r.normal(0,3.0),Image.BICUBIC,center=(t.width*.3,t.height*.62))
        o=(int(x-t.width*.3),int(yb+tilt*(x-w*S/2)+r.normal(0,.35*k*S)-t.height*.62));im.paste(255,o,t);x+=wi*.97
    A=np.array(im);A=cv2.dilate(A,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(wd*k*S)|1,)*2));t=np.array(Image.fromarray(A).resize((w,h),Image.LANCZOS)).astype(np.float32)/255

    j1,j2=fn(w,h,170,.4,3,seed=seed+5),fn(w,h,170,.4,3,seed=seed+6);t=cv2.remap(t,Xx+j1*.18*k+.05*k*b,Yy+j2*.18*k,cv2.INTER_LINEAR);t=cv2.GaussianBlur(t,(0,0),.10*k);t=ss(t+.05*f+.05*b,.36,.60)*(.80+.10*a+.09*b);c=mix(c,ink*np.ones_like(c),np.clip(t,0,1)*.93)
    hgt=.5+.10*b+.05*f+.05*a;return c,np.clip(hgt,0,1)
a,ha=tape(2048,610,'RENTA',84,25,'Caveat.ttf',20.5,71,C(28,26,44),-.03,.75);b,hb=tape(2048,414,'no tocar',76,15.4,'Caveat.ttf',13,81,C(34,30,36),.02,.45)
save(np.vstack([a,b]),'gen/tape_c.jpg',92);save(np.vstack([ha,hb]),'gen/tape_h.jpg',88)
p=Image.new('RGB',(2048,2048+816));p.paste(Image.open('gen/body_c.jpg').resize((2048,816)),(0,0));p.paste(Image.open('gen/lid_c.jpg').resize((1024,1024)),(0,816));p.paste(Image.open('gen/tape_c.jpg').resize((1024,512)),(1024,816));p.paste(Image.open('gen/body_r.jpg').resize((2048,816)),(0,1840));p.paste(Image.open('gen/lid_n.jpg').resize((512,512)),(1024,1328));p.save('gen.jpg')
