"""render script"""
import os,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); FONT=os.path.join(H,'..','..','fonts')
W,HH=1400,2870; MM=1.4
def noise(w,h,cx,cy,rng): return np.asarray(Image.fromarray(rng.random((max(2,cy)+3,max(2,cx)+3)).astype(np.float32)).resize((w+int(3*w/max(2,cx))+1,h+int(3*h/max(2,cy))+1),Image.BICUBIC))[:h,:w]
def fbm(w,h,mm,rng,o=5,r=.55,st=1.,px=MM):
    a=np.zeros((h,w),np.float32); s=0; k=1.
    for i in range(o): a+=k*noise(w,h,int(w/px/mm*2**i),int(h/px/mm/st*2**i),rng); s+=k; k*=r
    return np.clip((a/s-.5)*1.5+.5,0,1)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def blur(a,r):
    k=np.exp(-.5*(np.arange(-int(3*r+1),int(3*r+1)+1)/r)**2); k=(k/k.sum()).astype(np.float32); n=len(k)//2; a=a.astype(np.float32)
    for ax in(0,1):
        p=np.pad(a,[(n,n) if i==ax else (0,0) for i in(0,1)],mode='edge'); a=sum(k[i]*np.take(p,np.arange(i,i+a.shape[ax]),axis=ax) for i in range(len(k)))
    return a
def layer(): im=Image.new('L',(W,HH),0); return im,ImageDraw.Draw(im)
def arr(im): return np.asarray(im,dtype=np.float32)/255
def xy(x,z): return x*MM,HH-z*MM
def save(a,n,q=86): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(os.path.join(H,n),quality=q,subsampling=0 if q>88 else 2)
def shoe(seed,rng,size=285):
    """render script"""
    w,h=int(120*MM),int(310*MM); im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); c=w/2
    pts=[]
    for i in range(72):
        t=i/71; y=t*size*MM; k=t*size
        r=(46*math.sin(min(1,(k+8)/70)*math.pi/2)**.7 if k<110 else 46-13*ss(110,165,k) if k<175 else 33+2*ss(175,215,k)-(max(0,k-250)/36)**2*22); pts.append((c+(r+4*(k<120)-3*(k>150))*MM,y+8))
    L=[(2*c-x+(5*MM if i<30 else 0),y) for i,(x,y) in enumerate(pts)]
    d.polygon(pts+L[::-1],fill=255)
    for k in range(-20,70):
        y=k*9.5*MM;
        for s in(-1,1): d.line([(c,y),(c+s*70*MM,y+30*MM)],fill=0,width=int(3.4*MM))
    d.rectangle((0,150*MM,w,172*MM),fill=0)
    a=arr(im.filter(ImageFilter.GaussianBlur(1.1))); n=fbm(w,h,34,rng,5); a*=ss(.34,.62,n)*(.55+.45*fbm(w,h,5,rng,3)); return a
def stamp(dst,a,x,z,rot,k):
    im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).rotate(rot,expand=True,resample=Image.BICUBIC); px,py=xy(x,z); L=Image.new('L',(W,HH),0); L.paste(im,(int(px-im.width/2),int(py-im.height/2))); return np.maximum(dst,arr(L)*k)
def face(name,seed,inner):
    rng=np.random.default_rng(seed); X,Y=np.meshgrid(np.arange(W)/MM,(HH-1-np.arange(HH))/MM); X=X.astype(np.float32); Y=Y.astype(np.float32)
    col=np.ones((HH,W,3),np.float32); bias=np.full((HH,W),.5,np.float32); gl=np.full((HH,W),.5,np.float32); rs=np.zeros((HH,W),np.float32)
    def tint(m,c): nonlocal col; col*=1-m[...,None]*(1-np.array(c,np.float32))
    big=fbm(W,HH,420,rng,5); mid=fbm(W,HH,90,rng,5); fine=fbm(W,HH,9,rng,4); run=fbm(W,HH,16,rng,4,.6,22.); run2=fbm(W,HH,55,rng,4,.6,14.)

    col*=(1+.20*(big-.5)+.10*(run2-.5))[...,None]
    im,d=layer()
    for q in ([(360,1540,700,1750),(40,900,260,1130)] if inner else [(300,1180,820,1500),(560,300,930,640),(60,1230,230,1500)]):
        x0,y0=xy(q[0],q[3]); x1,y1=xy(q[2],q[1])
        for k in range(5): xx=x0+(x1-x0)*(k+.5)/5; d.line([(xx+rng.normal(0,5),y0+rng.normal(0,42)),(xx+rng.normal(0,12),y1+rng.normal(0,60))],fill=int(rng.uniform(170,255)),width=int((x1-x0)/4.3))
    pt=blur(arr(im),2.2)*(.35+.65*ss(.36,.58,run2)); tint(pt*.75,(.84,.90,.88)); gl-=.10*pt

    dr=ss(.57,.74,run)*ss(700,2050,Y+500*(mid-.5))*ss(.42,.62,noise(W,HH,9,2,rng)); tint(dr*.55,(.52,.47,.38)); gl+=.16*dr
    wh=ss(.60,.72,run)*ss(900,1500,Y)*ss(2000,1300,Y)*.3; col=col+wh[...,None]*.30

    lv=170+150*(fbm(W,HH,240,rng,4)-.5)+34*(mid-.5); wet=ss(20,-30,Y-lv); line=np.exp(-((Y-lv)/7)**2)+.55*np.exp(-((Y-lv+46)/5)**2)+.4*np.exp(-((Y-lv-70*big)/9)**2)
    tint(np.clip(wet*.42,0,1),(.55,.50,.40)); tint(np.clip(line*.42*(.4+mid),0,1),(.44,.33,.19)); gl+=.14*wet; bias+=.10*wet; rs+=.42*line*mid
    mo=np.zeros_like(X); zone=np.clip(ss(420,60,Y+300*(big-.5))*(.35+ss(300,40,np.minimum(X,1000-X)))+ss(1900,2050,Y)*ss(420,120,1000-X),0,1)
    im,d=layer()
    for _ in range(75):
        cx=rng.choice([abs(rng.normal(0,90)),1000-abs(rng.normal(0,110)),rng.uniform(0,1000)]); cz=abs(rng.normal(0,130)) if rng.random()<.8 else rng.uniform(1930,2050); sp=rng.uniform(8,34)
        for _ in range(int(rng.uniform(10,120))):
            px,py=xy(cx+rng.normal(0,sp),cz+rng.normal(0,sp*.9)); r=min(4.5,abs(rng.exponential(.8))+.35); d.ellipse((px-r,py-r*.9,px+r,py+r*.9),fill=int(rng.uniform(50,200)))
    mo=np.clip(blur(arr(im),1.0)+1.1*blur(arr(im),9),0,1)*(.35+.9*fine); tint(np.clip(mo*.74,0,1),(.15,.17,.12)); gl+=.2*np.clip(mo,0,1)

    def smudge(x,z,sx,sz,k):
        m=np.exp(-((X-x)/sx)**2-((Y-z)/sz)**2)*(.35+1.1*mid)*k; tint(np.clip(m,0,1)*.75,(.30,.26,.20)); return m
    g=smudge(100,890 if inner else 1050,80,170,.9)+smudge(30,1160,42,300,.9)+smudge(150,1330 if inner else 1420,130,95,.75)+smudge(60,1640,60,200,.4)
    gl-=.20*np.clip(g,0,1)*(.4+fine)
    bias+=.050*np.exp(-(X/46)**2)*ss(500,900,Y)*ss(1750,1350,Y)+.045*ss(230,60,Y)+.035*np.exp(-((1000-X)/30)**2)

    im,d=layer()
    for _ in range(46 if inner else 60):
        x=abs(rng.normal(40,130)); z=rng.normal(1180,230); a=rng.uniform(-.5,.9)
        for k in range(rng.integers(2,5)):
            px,py=xy(x+k*19*math.cos(a),z+k*19*math.sin(a)); e=rng.uniform(5,8.5)*MM; d.ellipse((px-e*.72,py-e,px+e*.72,py+e),fill=int(rng.uniform(40,120)))
    fp=blur(arr(im),1.6)*(.4+.9*fine); tint(np.clip(fp*.55,0,1),(.35,.31,.25)); gl-=.13*fp

    sh=np.zeros_like(X)
    for x,z,r,k in ([(300,250,-24,.8),(520,310,14,.55),(190,190,-58,.6),(700,165,38,.45)] if inner else [(330,300,-14,.95),(420,240,22,.7),(250,360,-33,.6),(610,280,6,.6),(180,170,-70,.55),(760,200,47,.4)]): sh=stamp(sh,shoe(0,rng,rng.uniform(268,292)),x,z,r,k)
    tint(np.clip(sh*.72,0,1),(.24,.22,.19)); gl+=.18*sh
    im,d=layer()
    for _ in range(30):
        x=rng.uniform(60,900); z=abs(rng.normal(110,110))+25; L=rng.uniform(30,190); a=rng.normal(.05,.28); x0,y0=xy(x,z); x1,y1=xy(x+L*math.cos(a),z+L*math.sin(a)); xm,ym=(x0+x1)/2,(y0+y1)/2+rng.normal(0,9)
        d.line([(x0,y0),(xm,ym),(x1,y1)],fill=int(rng.uniform(80,220)),width=int(rng.uniform(2,8)),joint='curve')
    sc=blur(arr(im),1.3)*(.25+ss(.35,.6,fbm(W,HH,20,rng,4,.6,.25))); tint(np.clip(sc*.8,0,1),(.13,.125,.12)); gl-=.12*sc

    im,d=layer()
    for _ in range(34):
        x=rng.uniform(20,960); z=rng.choice([rng.normal(520,130),rng.normal(830,90),rng.uniform(100,1900)]); L=rng.exponential(75)+14; a=rng.normal(0,.35); x0,y0=xy(x,z); x1,y1=xy(x+L*math.cos(a),z+L*math.sin(a)); d.line([(x0,y0),((x0+x1)/2,(y0+y1)/2+rng.normal(0,3)),(x1,y1)],fill=int(rng.uniform(80,255)),width=int(rng.choice([1,1,2,3])))
    cut=blur(arr(im),.7); bias+=.26*cut

    TP=[(452,1492,18,60,24),(690,1010,190,24,2),(575,700,24,120,-6)] if inner else [(450,1330,150,24,5),(655,1240,24,110,-9)]
    for x,z,w,h,r in TP:
        im=Image.new('L',(int(w*MM)+40,int(h*MM)+40),0); d=ImageDraw.Draw(im); d.rectangle((20,20,20+w*MM,20+h*MM),fill=255); a=arr(im); ed=np.clip(a-blur(a,5),0,1)*2.2
        n=fbm(im.width,im.height,16,rng,4); bdy=a*ss(.30,.52,n); L=np.zeros_like(X); M=np.zeros_like(X); L=stamp(L,bdy,x,z,r,1); M=stamp(M,np.clip(ed*(.3+n),0,1),x,z,r,1)
        tint(L*.38,(.72,.60,.40)); tint(M*.55,(.28,.23,.17)); gl+=.17*L*(fine-.35)*2; P=L*ss(.66,.69,fbm(W,HH,30,rng,5)); col=col*(1-P[...,None]*.6)+P[...,None]*.6*np.array((1.35,1.27,1.08),np.float32); gl+=.25*P

    for z in(330,1025,1720):
        for _ in range(3):
            x=1000-abs(rng.normal(8,16)); L=rng.uniform(60,260); w=rng.uniform(1.2,3.6); m=np.exp(-((X-x-3*np.sin(Y/31))/w)**2)*ss(z+20,z-20,Y)*ss(z-L-60,z-L*.4,Y); tint(np.clip(m,0,1)*.86,(.16,.10,.05)); gl-=.30*m

    for _ in range(60 if inner else 80):
        x=rng.uniform(5,995) if rng.random()<.6 else rng.choice([rng.uniform(2,25),rng.uniform(975,998)]); z=rng.choice([rng.uniform(150,2030),rng.normal(420,150)]); L=rng.uniform(25,190); w=rng.uniform(1.,4.5); m=np.exp(-((X-x-2*np.sin(Y/23+x))/(w*(1+.5*ss(z,z-L,Y))))**2)*ss(z+3,z-3,Y)*ss(z-L,z-L*.3,Y); rs+=.75*m*rng.uniform(.4,1); r=rng.uniform(1.5,7); bias+=.17*np.exp(-(((X-x)/r)**2+((Y-z)/(r*.7))**2))
    save(col*.60,name+'_dirt.jpg',84); save(np.dstack([bias,gl,np.clip(rs,0,1)]),name+'_mask.jpg',86); return col
def note():
    """render script"""
    rng=np.random.default_rng(5); w,h=900,620; px=6.; a=np.ones((h,w,3),np.float32)*np.array((.86,.82,.70),np.float32)
    n=fbm(w,h,60,rng,5,px=px); f=fbm(w,h,1.2,rng,3,px=px); a*=(.90+.16*n+.05*(f-.5))[...,None]
    for y in range(96,h,70): a[y:y+2]*=np.array((.72,.82,.92),np.float32)
    a[:,96:98]*=np.array((1,.66,.62),np.float32)
    im=Image.new('L',(w,h),0); f_=ImageFont.truetype(os.path.join(FONT,'ZhiMangXing-Regular.ttf'),216)
    for i,c in enumerate('随手关门'):
        g=Image.new('L',(300,300),0); ImageDraw.Draw(g).text((150,150),c,font=f_,fill=255,stroke_width=2,anchor='mm'); g=g.rotate((3,-2,4,-3)[i],resample=Image.BICUBIC); im.paste(255,((52,244,438,630)[i],(150,164,140,160)[i]),g)
    m=arr(im.filter(ImageFilter.GaussianBlur(.9)))*(.70+.45*ss(.3,.6,fbm(w,h,4,rng,3,px=px))); a=a*(1-np.clip(m,0,1)[...,None]*.93)+np.clip(m,0,1)[...,None]*.93*np.array((.045,.055,.16),np.float32)
    im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); d.line([(120,505),(420,520),(800,498)],fill=230,width=9,joint='curve'); d.line([(180,530),(500,540),(760,522)],fill=190,width=7,joint='curve'); m=arr(im.filter(ImageFilter.GaussianBlur(1)))[...,None]; a=a*(1-m*.85)+m*.85*np.array((.40,.04,.03),np.float32)
    Y,X=np.mgrid[0:h,0:w]; st=np.exp(-((np.hypot(X-770,(Y-560)*1.1)-92)/7)**2)*.45*(.3+n); a*=1-st[...,None]*np.array((.35,.55,.8),np.float32)
    e=np.minimum(np.minimum(X,w-X),np.minimum(Y,h-Y)); a*=(1-.28*np.exp(-e/26)*(.4+n))[...,None]*np.array((1,.97,.9)); a*=(1-.13*np.exp(-((X-452)/3.)**2))[...,None]
    save(a,'steeldoor_note.jpg',88)
def arc():
    """render script"""
    rng=np.random.default_rng(9); w,h=1024,1520; px=2.; R=np.zeros((h,w),np.float32); G=R.copy(); th=np.arange(w)/w; r=np.arange(h)[:,None]/px+300
    for i in range(120):
        c=rng.choice([1000+rng.normal(-14,9),rng.normal(965,30),rng.uniform(330,1000),rng.normal(720,12)]); a,b=sorted(rng.random(2));
        if rng.random()<.4: a=0
        if b-a<.08: b=a+.1
        wob=c+1.4*np.interp(th,np.linspace(0,1,9),rng.normal(0,1,9)); k=rng.exponential(.30)+.08; wd=rng.choice([.45,.6,.9,1.8]); br=np.interp(th,np.linspace(0,1,60),np.clip(rng.normal(.6,.45,60),0,1))
        R=np.maximum(R,np.exp(-((r-wob)/wd)**2)*ss(a,a+.02,th)*ss(b,b-.05,th)*min(1,k)*br)
    for c,s,k in((985,9,.85),(940,16,.45),(860,26,.30),(700,40,.22),(520,60,.15)): G+=k*np.exp(-((r-c)/s)**2)*(.25+fbm(w,h,150,rng,5,.6,.12,px))*ss(1.0,.72,th+.12*noise(w,h,4,14,rng))
    B=ss(1012,985,r)*(.35+.65*fbm(w,h,120,rng,4,.6,.2,px))*ss(1,.86,th)*ss(300,470,r); G*=.35+1.0*ss(.32,.66,fbm(w,h,12,rng,4,px=px)); save(np.dstack([R,np.clip(G,0,1),B]),'steeldoor_arc.jpg',84)
def rust():
    rng=np.random.default_rng(21); w=1024; a=fbm(w,w,40,rng,6,.62,px=4); b=fbm(w,w,7,rng,5,.6,px=4); c=fbm(w,w,1.6,rng,3,.6,px=4); t=np.clip(.55*a+.3*b+.25*c-.05,0,1)[...,None]
    p=[(0,(.022,.013,.010)),(.35,(.075,.030,.014)),(.55,(.20,.075,.024)),(.72,(.34,.15,.05)),(1,(.50,.27,.11))]; o=np.dstack([np.interp(t[...,0],[q[0] for q in p],[q[1][i] for q in p]) for i in range(3)]); save(o**(1/2.2),'steeldoor_rust.jpg',84)
if __name__=='__main__':
    face('steeldoor_in',2414,True); face('steeldoor_out',2413,False); note(); arc(); rust()
