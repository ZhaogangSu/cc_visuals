"""render script"""
import sys,os,math,random
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as G, zoom
OUT,DL=sys.argv[1:3]; os.makedirs(OUT,exist_ok=True)
FD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts')
FN={'s':'NotoSerifSC-Regular.otf','sb':'NotoSerifSC-Bold.otf','n':'NotoSansSC-Regular.otf','nb':'NotoSansSC-Bold.otf','x':'ZCOOLXiaoWei-Regular.ttf','h':'LiuJianMaoCao-Regular.ttf','k':'LXGWWenKaiTC-Regular.ttf'}
def ft(n,px): return ImageFont.truetype(os.path.join(FD,FN[n]),max(4,int(round(px))))
def fbm(h,w,seed,cell,oc=4,gain=.5):
    g=np.random.default_rng(seed); a=np.zeros((h,w),np.float32); k=1
    for o in range(oc):
        c=max(1.5,cell/2**o); n=g.random((int(h/c)+4,int(w/c)+4)).astype(np.float32)
        b=cv2.resize(n,(int(n.shape[1]*c)+1,int(n.shape[0]*c)+1),interpolation=cv2.INTER_CUBIC); y,x=int(c),int(c); a+=k*b[y:y+h,x:x+w]; k*=gain
    return (a-a.min())/(np.ptp(a)+1e-6)
def cat(P,n=24,closed=False):
    P=[np.array(p,float) for p in P]; Q=[P[-1]]+P+[P[0],P[1]] if closed else [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o.append(Q[-2]); return np.array(o)
class Sheet:
    def __init__(s,w,h,k,seed): s.w,s.h,s.k=w,h,k; s.W,s.H=round(w*k),round(h*k); s.L=[np.zeros((s.H,s.W),np.uint8) for _ in range(3)]; s.r=random.Random(seed); s.seed=seed
    def add(s,l,im): s.L[l]=(255-(255-s.L[l].astype(np.uint16))*(255-im.astype(np.uint16))//255).astype(np.uint8)
    def text(s,l,x,y,t,f,mm,a='mm',sp=0,v=255):
        im=Image.new('L',(s.W,s.H)); d=ImageDraw.Draw(im); F=ft(f,mm*s.k); X,Y=x*s.k,y*s.k
        if sp:
            w=sum(d.textlength(c,font=F)+sp*s.k for c in t)-sp*s.k; X-=w/2 if a[0]=='m' else w if a[0]=='r' else 0
            for c in t: d.text((X,Y),c,font=F,fill=v,anchor='l'+a[1]); X+=d.textlength(c,font=F)+sp*s.k
        else: d.text((X,Y),t,font=F,fill=v,anchor=a)
        s.add(l,np.asarray(im))
    def line(s,l,P,mm=.2,v=255):
        im=np.zeros((s.H,s.W),np.uint8); cv2.polylines(im,[np.round(np.array(P)*s.k*16).astype(np.int32)],False,v,max(1,round(mm*s.k)),cv2.LINE_AA,4); s.add(l,im)
    def circ(s,l,x,y,r,mm=.25,v=255,fill=False):
        im=np.zeros((s.H,s.W),np.uint8); cv2.circle(im,(round(x*s.k*16),round(y*s.k*16)),round(r*s.k*16),v,-1 if fill else max(1,round(mm*s.k)),cv2.LINE_AA,4); s.add(l,im)
    def pen(s,l,P,mm=.55,closed=False,wob=.12,v=235,smooth=True):
        """render script"""
        r=s.r; P=[(x+r.gauss(0,wob),y+r.gauss(0,wob)) for x,y in P]; Q=cat(P,40,closed) if smooth else np.array(P,float); seg=np.hypot(*np.diff(Q,axis=0).T); L=np.r_[0,np.cumsum(seg)]; n=max(4,int(L[-1]*s.k/.6)); u=np.linspace(0,L[-1],n)
        X=np.interp(u,L,Q[:,0])*s.k; Y=np.interp(u,L,Q[:,1])*s.k; im=np.zeros((s.H,s.W),np.uint8); a,b=r.uniform(0,9),r.uniform(0,9)
        for i in range(n):
            t=u[i]; e=min(1,.55+min(t,L[-1]-t)/1.2); p=1+.13*math.sin(t*.55+a)+.08*math.sin(t*1.9+b); c=int(v*(.86+.14*math.sin(t*.8+b)))
            cv2.circle(im,(int(X[i]*16),int(Y[i]*16)),max(8,int(mm*.5*s.k*16*p*e)),c,-1,cv2.LINE_AA,4)
        s.add(l,im)
    def hand(s,l,x,y,t,mm,rot=0,f='h',bold=0,v=235,jit=1):
        """render script"""
        r=s.r; k=s.k; c,sn=math.cos(math.radians(rot)),math.sin(math.radians(rot)); X=0
        for ch in t:
            sc=1+r.uniform(-.07,.07)*jit; F=ft(f,mm*k*sc); w=F.getlength(ch)
            if ch!=' ':
                m=int(mm*k*2.2); im=Image.new('L',(m,m)); ImageDraw.Draw(im).text((m*.35,m*.62),ch,font=F,fill=v,anchor='ls',stroke_width=int(round(bold*k)))
                sh=r.uniform(-.09,.09)*jit; a=np.asarray(im.transform((m,m),Image.AFFINE,(1,sh,-sh*m*.55,0,1,0),Image.BICUBIC).rotate(rot+r.uniform(-3.2,3.2)*jit,Image.BICUBIC,center=(m*.35,m*.62)))
                px=x*k+X*c-m*.35; py=y*k-X*sn-m*.62+r.uniform(-.05,.05)*mm*k*jit; x0,y0=int(px),int(py); A=np.zeros((s.H,s.W),np.uint8)
                xa,ya=max(0,x0),max(0,y0); xb,yb=min(s.W,x0+m),min(s.H,y0+m)
                if xb>xa and yb>ya: A[ya:yb,xa:xb]=a[ya-y0:yb-y0,xa-x0:xb-x0]; s.add(l,A)
            X+=w*(1+r.uniform(-.04,.04)*jit)
    def qmark(s,l,x,y,h,mm=.7,lean=.12):
        P=[(-.30,-.72),(-.18,-.95),(.12,-1.0),(.33,-.80),(.22,-.56),(.02,-.40),(-.02,-.22)]; s.pen(l,[(x+(a-lean*b*.9)*h*.8,y+b*h) for a,b in P],mm); s.pen(l,[(x-.02*h,y),(x+.015*h,y+.02*h),(x-.005*h,y+.03*h)],mm*1.25)
    def loop(s,l,x,y,a,b,turns=1.2,mm=.55,rot=-.05):
        o=s.r.uniform(2.2,3.4); P=[]; n=int(14*turns)
        for i in range(n+1): t=i/n*turns*2*math.pi+o; g=1+.07*i/n+.035*math.sin(1.7*t+o); X,Y=a*g*math.cos(t),b*g*math.sin(t); P.append((x+X*math.cos(rot)-Y*math.sin(rot),y+X*math.sin(rot)+Y*math.cos(rot)))
        s.pen(l,P,mm,wob=.25)
    def tick(s,l,x,y,h,mm=.55): r=s.r; s.pen(l,[(x-h*.35,y-h*.05),(x-h*.05,y+h*.38),(x+h*r.uniform(.6,.95),y-h*r.uniform(.8,1.15))],mm,wob=.1,smooth=False)
    def save(s,name,press=0,penn=.22):
        n=fbm(s.H,s.W,s.seed+7,s.k*.22,2); m=fbm(s.H,s.W,s.seed+8,s.k*5,4); R=s.L[0].astype(np.float32); R*=1-press*np.clip(n*1.5-.75,0,1)*(.4+m); P=s.L[1].astype(np.float32)*(1-penn*n*1.3); P*=1-.6*(n>.93); B=s.L[2].astype(np.float32)*(1-press*np.clip(n*1.4-.7,0,1))
        q=lambda a:(np.clip(a,0,255)/5).round()*5; Image.fromarray(np.dstack([q(R),q(P),q(B)]).astype(np.uint8)).save(f'{OUT}/{name}_ink.png',optimize=True)
def age(name,w,h,seed,k=4,folds=(),rings=(),drops=0,dirt=1.0,grease=(),yellow=.0,thumbs=3):
    W,H=round(w*k),round(h*k); g=np.random.default_rng(seed); Y,X=np.mgrid[0:H,0:W].astype(np.float32)/k; T=np.ones((H,W,3),np.float32); n1=fbm(H,W,seed,18*k,5); n2=fbm(H,W,seed+1,2.2*k,4); n3=fbm(H,W,seed+2,55*k,4)
    def mul(a,c): T[...]=T*(1-np.clip(a,0,1)[...,None]*np.array(c,np.float32))
    mul(.022*n3*dirt+yellow*.45*(.7+.3*n3),(.35,.65,1.25)); mul(.018*n2*dirt,(.8,.9,1))
    e=np.minimum.reduce([X,Y,w-X,h-Y]); mul(dirt*.24*np.exp(-e/.55)*np.clip(n1*1.6-.4,0,1)*(n2*.6+.4),(.75,.86,1.0)); mul(dirt*.035*np.exp(-e/10)*n3,(.6,.8,1.1))
    for ax,p,a in folds:
        d=(Y if ax=='h' else X)-p+.25*np.sin((X if ax=='h' else Y)/17+seed); mul(a*.26*np.exp(-np.abs(d)/.22)*(.2+1.1*n2)*(.3+n1),(.8,.9,1)); mul(a*.035*np.exp(-np.abs(d)/4)*n1,(.7,.85,1))
    for cx,cy,r,s in rings:
        q=np.hypot(X-cx,(Y-cy)*1.015)-r*(1+.012*(n1-.5)); an=np.arctan2(Y-cy,X-cx); gap=np.clip(.62+.55*np.sin(an+1.1)+.30*np.sin(2.3*an+seed)+.5*(n1-.5),0.04,1)
        mul(s*gap*(.75*np.exp(-(q/.34)**2)+.34*np.exp(-((q+1.3)/1.1)**2)*(.4+n2)+.10*(q<0)*n1),(.42,.70,.95))
        q=np.hypot(X-cx-3.1,Y-cy+2.2)-r; mul(s*.30*np.clip(np.sin(an*.5+2),0,1)*np.exp(-(q/.3)**2),(.42,.7,.95))
        for i in range(5): a=g.uniform(0,6.28); R=r+g.uniform(3,16); z=g.uniform(.3,1.3); q=np.hypot(X-cx-R*math.cos(a),Y-cy-R*math.sin(a))-z; mul(s*(.35*(q<0)+.5*np.exp(-(q/.18)**2)),(.42,.7,.95))
    for i in range(drops): cx,cy,z=g.uniform(0,w),g.uniform(0,h),g.uniform(3,9); q=np.hypot(X-cx,Y-cy)*(1+.5*(n1-.5))-z; mul(.07*np.exp(-(q/.35)**2)*n2*1.6+.012*(q<0),(.5,.75,1))
    for i in range(thumbs):
        cx,cy,a=g.uniform(0,w),g.choice([g.uniform(2,14),h-g.uniform(2,14)]),g.uniform(-.6,.6); u=(X-cx)*math.cos(a)+(Y-cy)*math.sin(a); v=-(X-cx)*math.sin(a)+(Y-cy)*math.cos(a); m=np.exp(-((u/6.5)**2+(v/9)**2)**2); mul(.045*dirt*m*n2*n1*2,(.7,.85,1))
    for cx,cy,z,s in grease: q=np.hypot(X-cx,Y-cy)*(1+.8*(n1-.5)); mul(s*(1/(1+np.exp(np.clip((q-z)/.5,-50,50))))*(.8+.2*n2),(.45,.60,.95)); mul(.5*s*np.exp(-((q-z)/.5)**2),(.4,.6,1))
    Image.fromarray((np.clip(T,0,1)*255).astype(np.uint8)).save(f'{OUT}/{name}_age.jpg',quality=88)
P_,PEN,SP=0,1,2

s=Sheet(215.9,279.4,20,1)
s.text(0,21,24,'Banquet Estimate','sb',9.6,'lm'); s.text(0,21,33.2,'WEDDING RECEPTION','nb',3.0,'lm',.75); s.text(0,195,21,'Long Island, New York','s',3.7,'rm'); s.text(0,195,27,'June','s',3.7,'rm')
s.line(0,[(21,39),(195,39)],.55); s.line(0,[(21,40.2),(195,40.2)],.14)
for y,a,b in((49,'Prepared for','Richie Palmeri'),(56,'Event','Wedding reception, evening'),(63,'Guests','312')): s.text(0,21,y,a,'n',3.1,'lm',v=190); s.text(0,55,y,b,'s',4.0,'lm')
s.line(0,[(21,72),(195,72)],.22)
for x,t,a in((21,'DESCRIPTION','lm'),(118,'GUESTS','mm'),(150,'PER PLATE','mm'),(195,'AMOUNT','rm')): s.text(0,x,76.4,t,'nb',2.6,a,.28,215)
s.line(0,[(21,80.6),(195,80.6)],.22)
s.text(0,21,88,'Dinner, per plate','sb',4.3,'lm'); s.text(0,118,88,'312','s',4.3); s.text(0,150,88,'$285.00','s',4.3); s.text(0,195,88,'$88,920.00','s',4.3,'rm')
y=96
for a,b in(('Cocktail hour, one hour','included'),('Raw bar: oysters on the half shell','included'),('Baked clams','included'),('Prosciutto di Parma, 20 lb., carved to order','included'),('First course: lobster ravioli','included'),('Entrée: filet mignon or Chilean sea bass','included'),('Dessert cart, 11 p.m.: cannoli filled to order','included'),('String quartet','not included'),('Band','not included')):
    s.text(0,25,y,a,'s',3.7,'lm'); s.text(0,195,y,b,'s',3.5,'rm',v=205); s.line(0,[(21,y+3.6),(195,y+3.6)],.09,120); y+=7.3
s.line(0,[(21,166),(195,166)],.4); s.text(0,21,170.8,'TOTAL','nb',3.4,'lm',.6)
s.text(0,108,179.2,'312 guests × $285.00 per plate = $88,920.00','sb',7.35)
s.line(0,[(21,192),(195,192)],.4); s.line(0,[(21,193.1),(195,193.1)],.14)
s.text(0,21,208,'Dinner only. Music is not part of this estimate.','s',3.5,'lm',v=225); s.text(0,21,214,'Entrée choices are due with the reply cards.','s',3.5,'lm',v=225)
s.line(0,[(21,252),(98,252)],.2); s.text(0,21,256,'Signature','n',2.7,'lm',v=190); s.line(0,[(118,252),(195,252)],.2); s.text(0,118,256,'Date','n',2.7,'lm',v=190)
s.loop(1,170.5,179.5,25,7.6,1.95,.62); s.loop(1,30.5,179.6,8.2,5.6,1.15,.55)
s.pen(1,[(60,184.8),(84,184.1),(110,184.7),(126,184.0)],.55); s.pen(1,[(127,186.8),(96,186.1),(70,187.1),(62,186.7)],.5)
s.qmark(1,201.5,171,15,.78); s.qmark(1,209.5,169.5,16.5,.82,.2)
s.pen(1,[(168,189),(160,200),(146,212)],.5); s.pen(1,[(150.5,207.6),(146,212),(152,212.6)],.5,smooth=False)
s.hand(1,97,223,"that's before the band!",8.6,3,bold=.05); s.loop(1,40,154.9,22,4.6,1.1,.5,0)
s.pen(1,[(26,162.5),(34,161.9),(45,162.6)],.5); s.hand(1,66,164.6,'both.',7.4,4,bold=.05)
for i in range(6): s.pen(1,[(150+i*2.2,238+s.r.uniform(-1,1)),(153+i*2.2,233+s.r.uniform(-1,1)),(152+i*2.2,240+s.r.uniform(-1,1))],.4)
r=random.Random(5)
for i in range(130): s.circ(0,r.uniform(2,214),r.uniform(2,277),r.uniform(.03,.09),v=r.randint(90,200),fill=True)
s.save('quote',.10); age('quote',215.9,279.4,11,folds=(('h',93.2,1),('h',186.3,1.1)),rings=(),drops=2,thumbs=6,yellow=.05)

s=Sheet(279.4,215.9,12,2)
s.text(0,139.7,13,'Seating Chart','sb',7.4); s.text(0,139.7,20.3,'312 GUESTS  ·  26 TABLES OF 12','n',2.7,'mm',.4,210)
s.line(0,[(10,27),(269.4,27),(269.4,207),(10,207),(10,27)],.4); s.line(0,[(100,33),(180,33),(180,42),(100,42),(100,33)],.35); s.text(0,140,37.6,'HEAD TABLE','nb',2.9,'mm',.4)
s.line(0,[(111,95),(169,95),(169,134),(111,134),(111,95)],.35); s.text(0,140,114.5,'DANCE FLOOR','n',2.8,'mm',.5,200)
def table(l,x,y,n,seats=12,R=8.2):
    if l==0:
        s.circ(0,x,y,R,.3)
        for a in range(seats): t=a*2*math.pi/seats; s.circ(0,x+(R+2.3)*math.cos(t),y+(R+2.3)*math.sin(t),1.35,.18,210)
        s.text(0,x,y,str(n),'nb',4.6)
    else:
        s.loop(1,x,y,R,R*.95,1.12,.5,.1)
        for a in range(seats): t=a*2*math.pi/seats+.1; s.pen(1,[(x+(R+1.4)*math.cos(t),y+(R+1.4)*math.sin(t)),(x+(R+3.4)*math.cos(t),y+(R+3.4)*math.sin(t))],.4,wob=.2,smooth=False)
        s.hand(1,x-2.9*len(str(n))*.75,y+2.6,str(n),8.5,bold=.06)
pos=[(26+i*32.5,60) for i in range(8)]+[(x,y) for y in(92,123,154) for x in(26,57,88,192,223,254)]; n=0; T={}
for x,y in pos:
    n+=1; T[n]=(x,y)
    if n in(13,20,26): table(1,x+1,y+1,n)
    else: table(0,x,y,n)
for x,m in((57,'Band'),(222,'Quartet')):
    s.pen(1,[(x-24,177),(x+24,176),(x+24.5,199),(x-23.5,200),(x-24,176.6)],.55,smooth=False); s.hand(1,x-13,191,m,10.5,3,bold=.08)
s.text(0,140,190,'ENTRANCE','n',2.8,'mm',.5,200); s.line(0,[(120,207),(160,207)],1.4)
for a,b in((4,17),(9,22),(17,4)):
    x,y=T[a]
    for q in range(7): s.pen(1,[(x-6.5+s.r.uniform(-1,1),y-4+q*1.35),(x+6.5+s.r.uniform(-1,1),y-5.2+q*1.45)],.5,smooth=False)
    s.hand(1,x+5.5,y-7,str(b),9.5,6,bold=.08)
x,y=T[11]; s.pen(1,[(x-13,y-12),(x+12,y+13)],.7); s.pen(1,[(x+13,y-12),(x-12,y+12)],.7)
x,y=T[23]; s.pen(1,[(x-12,y-10),(x+13,y+11)],.6); s.pen(1,[(x+11,y-12),(x-12,y+12)],.6)
a,b=T[11],(88,74); s.pen(1,[(98,85),(104,84),(107,78),(106,72)],.5); s.pen(1,[(103.6,75.4),(106,71.6),(108.6,75.2)],.5,smooth=False)
s.hand(1,185,39,'Palmeri',9.5,4,bold=.06); s.pen(1,[(183.5,37.5),(181.4,37.6)],.5,smooth=False); s.loop(1,*T[6],12.6,12,1.2,.5)
s.hand(1,112,146,'cannoli cart here',6.6,3,bold=.04); s.pen(1,[(134,148),(137,155),(139,163)],.45); s.pen(1,[(135.6,160.6),(139,163.6),(140.6,159.8)],.45,smooth=False)
s.save('chart',.12); age('chart',279.4,215.9,21,folds=(('v',139.7,1),('h',108,.9)),rings=((205,150,39,.95),),drops=3,thumbs=5,yellow=.08)

s=Sheet(127,177.8,14,3)
for m,t in((6.5,.45),(8,.16)): s.line(2,[(m,m),(127-m,m),(127-m,177.8-m),(m,177.8-m),(m,m)],t)
for y,t,f,z in((34,'Mr. Richie Palmeri','x',7.6),(46,'requests the honor of your presence','s',4.15),(54,'at the wedding of his daughter','s',4.15)): s.text(0,63.5,y,t,f,z)
s.line(2,[(48,66),(79,66)],.22); s.text(2,63.5,84,'Wedding','x',17); s.line(2,[(48,100),(79,100)],.22)
for y,t,z in((113,'June',6.4),(122.5,'Long Island, New York',4.6),(144,'Cocktail hour, dinner and dancing',4.0),(151,'Kindly reply with the enclosed card','' or 3.6)): s.text(0,63.5,y,t,'s',z)
s.save('invite',.05); age('inviteA',127,177.8,31,dirt=.7,thumbs=2,yellow=.05); age('inviteB',127,177.8,36,dirt=1.1,drops=2,thumbs=4,yellow=.06)

for i in range(14):
    s=Sheet(127,88.9,12,50+i); r=s.r
    s.text(2,63.5,12.5,'Kindly Reply','x',7.4); s.text(0,11,28,'M','x',6.4,'lm'); s.line(0,[(19,30.5),(116,30.5)],.2)
    for x,y,t in((13,43,'accepts with pleasure'),(70,43,'declines with regret'),(13,61.5,'Filet'),(70,61.5,'Sea Bass')): s.line(0,[(x,y-2.1),(x+4.2,y-2.1),(x+4.2,y+2.1),(x,y+2.1),(x,y-2.1)],.22); s.text(0,x+7,y,t,'s',4.6 if y>50 else 3.9,'lm')
    s.text(0,63.5,52.6,'ENTRÉE','n',2.2,'mm',.5,200); s.text(0,44,76,'Number of guests','s',3.7,'mm',v=230); s.line(0,[(62,78),(80,78)],.2)
    w=.42+.2*r.random(); bass=i in(1,4,6,9,12); no=i==10
    if i in(0,3,7,12): s.hand(1,24+r.uniform(0,6),29.4,('r. & Mrs. Palmeri','rs. Palmeri','r. Palmeri','r. & Mrs. Palmeri')[(0,3,7,12).index(i)],8.6+r.uniform(-1,1),r.uniform(0,3),bold=w*.10)
    else:
        x=24+r.uniform(0,8); Q=[]; n=r.randint(9,17)
        for q in range(n): Q.append((x,28.6+(-1)**q*(r.uniform(.5,1.5) if r.random()<.72 else r.uniform(2.5,5))-(4 if q==0 else 0))); x+=r.uniform(1.2,3.1)
        Q.append((x+8,28+r.uniform(-2,1))); s.pen(1,Q,w,wob=.2)
    s.tick(1,72.4 if no else 15.4,42.6,5+r.random()*2,w+.1)
    if no: s.pen(1,[(62,70),(80,80)],w)
    else:
        X=(72.4 if bass else 15.4)
        if i%5==2: s.pen(1,[(X-2.4,59),(X+2.4,64)],w+.1); s.pen(1,[(X+2.5,58.8),(X-2.3,64.2)],w+.1)
        else: s.tick(1,X,61,5+r.random()*2.4,w+.1)
        if i==5: s.pen(1,[(76,61.7),(84,61.2),(95,61.8)],w); s.pen(1,[(94,62.6),(84,62.4),(77,62.9)],w)
        s.hand(1,68,77.4,r.choice('2242312'),9.5,bold=w*.12)
    s.save(f'reply{i:02d}',.05)
for i in range(4): age(f'reply{i}',127,88.9,70+i,dirt=(.6,1,.8,1.2)[i],drops=i%2,thumbs=2+i%2,yellow=.05)

s=Sheet(88.9,50.8,18,80); s.text(0,44.45,21,'String Quartet','x',9.4); s.line(2,[(30,29.5),(59,29.5)],.2); s.text(0,44.45,35.5,'WEDDINGS','s',2.9,'mm',.9); s.save('quartet',.05); age('quartet',88.9,50.8,81,k=6,dirt=.9,thumbs=2,yellow=.04)
s=Sheet(88.9,50.8,18,82); s.text(2,44.45,23,'Band','nb',17,'mm',.4); s.text(0,44.45,38,'WEDDINGS  ·  DANCING','n',2.9,'mm',.6); s.save('band',.05); age('band',88.9,50.8,83,k=6,dirt=1.2,thumbs=2)

s=Sheet(101.6,203.2,18,90); C=50.8
for m,t in((6,.55),(7.6,.16)): s.line(2,[(m,m),(101.6-m,m),(101.6-m,203.2-m),(m,203.2-m),(m,m)],t)
s.text(2,C,27,'Menu','x',15.5); s.line(2,[(33,38.6),(47.6,38.6)],.2); s.line(2,[(54,38.6),(68.6,38.6)],.2); s.line(2,[(C,37),(C+1.6,38.6),(C,40.2),(C-1.6,38.6),(C,37)],.22)
for y,t,z in((53,'Oysters on the Half Shell',5.75),(67.5,'Baked Clams',5.75),(82,'Prosciutto di Parma, 20 lb.,',5.75),(89.6,'Sliced to Order',5.0),(114.5,'Lobster Ravioli',5.75),(129,'Filet Mignon',5.75),(136.6,'or Chilean Sea Bass',5.0),(162,'Cannoli',5.75)): s.text(0,C,y,t,'s',z)
for y in(102,149.3): s.line(2,[(44,y),(49,y)],.2); s.line(2,[(52.6,y),(57.6,y)],.2); s.circ(2,C,y,.55,fill=True)
s.save('menu',.35)
h=np.maximum(s.L[0],s.L[2]).astype(np.float32); h=.55*G(h,1.3)+.45*G(h,3.2); Image.fromarray((255-h*.9).astype(np.uint8)).save(f'{OUT}/menu_h.png',optimize=True)
age('menu',101.6,203.2,91,k=6,dirt=.75,thumbs=3,yellow=.04,grease=((86,184,10.5,.34),(94,170,3.2,.28),(72,193,2.2,.25),(66,186,1.0,.25)))

for i,(L_) in enumerate(((('312 × 285',13,8,34),('= ???',15,20,55)),(('quartet',13,12,27),('or band',13,14,43),('BOTH',17,17,64)),(('tasting #3',12,8,32),('9 cannoli',14,10,54)),(('Filet or',13,12,32),('Sea Bass',13,10,52)))):
    s=Sheet(76,76,12,100+i)
    for t,z,x,y in L_: s.hand(1,x,y,t,z*1.05,3+i,bold=.09)
    if i==1: s.pen(1,[(10,24.5),(30,22.5),(56,24)],.6); s.pen(1,[(12,41),(36,38.5),(60,40)],.6); s.loop(1,35,59,25,9,1.4,.6)
    if i==0: s.pen(1,[(12,60),(34,58),(60,59.4)],.6)
    s.save(f'sticky{i}'); age(f'sticky{i}',76,76,110+i,dirt=.8,thumbs=2)

for i in range(3):
    s=Sheet(79,190,10,120+i); r=s.r; s.text(0,39.5,13,'WEDDING','nb',6.5,'mm',.5); s.text(0,39.5,21,'Long Island, New York','n',3.3); y=33
    s.line(0,[(5,28),(74,28)],.2)
    for a,b in((('TASTING','3'),('CANNOLI','9'),('BAKED CLAMS','1'),('LOBSTER RAVIOLI','1'),('FILET MIGNON','1'),('SEA BASS','1')),(('TASTING','1'),('OYSTERS','6'),('PROSCIUTTO DI PARMA','1'),('CANNOLI','4')),(('REPLY CARDS','312'),('INVITATIONS','312'),('RIBBON','1')))[i]: s.text(0,6,y,a,'n',3.6,'lm'); s.text(0,73,y,b,'n',3.6,'rm'); y+=6.4
    s.line(0,[(5,y),(74,y)],.2); s.text(0,39.5,y+10,'THANK YOU','n',4,'mm',.5)
    b=fbm(s.H,s.W,130+i,120,3); s.L[0]=(s.L[0]*(.55+.45*b)).astype(np.uint8); s.save(f'receipt{i}',.3); age(f'receipt{i}',79,190,140+i,dirt=.8,thumbs=3,yellow=.05,folds=(('h',88,.7),))

age('plain',280,216,150,k=3,dirt=1.3,drops=4,thumbs=6,yellow=.06)

k=10; W,H=3300,2500; g=np.random.default_rng(200); cover={}
def fibers(n,seed,l=(8,60),blur=.7):
    g=np.random.default_rng(seed); a=np.zeros((H,W),np.uint8)
    for i in range(n):
        x,y,t,L,c=g.uniform(0,W),g.uniform(0,H),g.uniform(0,6.28),g.uniform(*l),g.uniform(-.7,.7); P=[(x+L*q*math.cos(t+c*q),y+L*q*math.sin(t+c*q)) for q in(0,.33,.66,1)]; cv2.polylines(a,[np.int32(np.array(P)*16)],False,int(g.uniform(50,220)),1,cv2.LINE_AA,4)
    return G(a.astype(np.float32)/255,blur)
Y,X=np.mgrid[0:H,0:W].astype(np.float32)/k
for nm,sd,wear in(('cover',200,1.0),('inner',230,.4)):
    f1=fibers(26000,sd); f2=fibers(16000,sd+1); n1=fbm(H,W,sd+2,420,6); n2=fbm(H,W,sd+3,36,4); n3=fbm(H,W,sd+4,6,2)
    C=np.array([.415,.255,.185],np.float32)*(1+.20*(n1-.5)+.10*(n2-.5)+.10*(n3-.5))[...,None]; C=C*(1-.30*f1[...,None])+.22*f2[...,None]*np.array([.80,.52,.38])
    D=.5+.16*(f2-f1)+.10*(n3-.5)+.10*(n2-.5); Rg=.66+.10*(n1-.5)+.06*(n3-.5)
    e=np.minimum.reduce([X+1.2 if nm=='cover' else X,Y,330-X,250-Y]); cor=np.minimum(np.hypot(330-X,Y),np.hypot(330-X,250-Y)); fz=fbm(H,W,sd+5,26,4)
    w=np.clip(1.25*np.exp(-e/1.1)+.75*np.exp(-cor/7)+.42*np.exp(-e/5)-.40+.95*(fz-.42),0,1)*wear
    pulp=np.array([.68,.53,.41])*(1+.25*(f2-f1)+.12*(n3-.5))[...,None]; C=C*(1-w[...,None])+pulp*w[...,None]; Rg+=.22*w; D-=.22*w*(fz+.3)
    if nm=='cover':

        sc=np.zeros((H,W),np.uint8)
        for i in range(420):
            x,y=g.uniform(0,W),g.uniform(0,H); a=g.normal(.25,.5); L=g.uniform(20,300)*g.random(); cv2.line(sc,(int(x),int(y)),(int(x+L*math.cos(a)),int(y+L*math.sin(a))),int(g.uniform(40,190)),1,cv2.LINE_AA)
        sc=G(sc.astype(np.float32)/255,.6)*fbm(H,W,207,60,3); C+=.40*sc[...,None]*np.array([.75,.6,.5]); D-=.25*sc

        d=(330-X)+Y-34; d=d+.8*(fz-.5); q=np.exp(-(d/.55)**2)*(.35+.75*fz); C=C*(1-.75*q[...,None])+.75*q[...,None]*pulp; D-=.35*np.exp(-(d/.8)**2)
        for xb in(249,): z=np.exp(-((X-xb)/4.6)**8)*np.clip(1.2-np.minimum(Y,250-Y)/70,0.25,1); C*=(1-.16*z)[...,None]; D-=.20*z; Rg-=.10*z

        q=np.hypot(X-62,(Y-204))*(1+.35*(n1-.5))-29; C*=(1-.24*np.exp(-(q/.7)**2)-.07*(q<0))[...,None]; q=np.hypot(X-71,Y-196)*(1+.3*(n1-.5))-20; C*=(1-.15*np.exp(-(q/.6)**2))[...,None]
        Rg-=.20*np.exp(-(((X-285)/42)**2+((Y-125)/60)**2))*(.5+n2)

        s=Sheet(330,250,k,210); s.hand(1,38,128,'Wedding',62,3.5,bold=.62,v=255,jit=.8); s.pen(1,[(44,146),(100,141),(160,140),(214,135)],2.2,wob=.6,v=255); s.L[1][s.L[1]>120]=255; m=s.L[1].astype(np.float32)/255; m=np.clip(G(m,1.4)*1.15,0,1)*(.90+.10*fbm(H,W,211,9,2)); m*=1-.75*np.clip(sc*2.5+.6*w,0,1)
        C=C*(1-.97*m[...,None])+.97*m[...,None]*np.array([.055,.050,.062]); Rg-=.14*m
    Image.fromarray((np.clip(C,0,1)*255).astype(np.uint8)).resize((W,H) if nm=='cover' else (W//3,H//3),Image.LANCZOS).save(f'{OUT}/{nm}.jpg',quality=84 if nm=='cover' else 80)
    Image.fromarray((np.clip(np.dstack([D,Rg,D]),0,1)*255).astype(np.uint8)).resize((W*2//3,H*2//3) if nm=='cover' else (W//4,H//4),Image.LANCZOS).save(f'{OUT}/{nm}_d.jpg',quality=84)

def tile(a,n,name,q=74):
    im=Image.open(f'{DL}/{a}/{a}_2K-JPG_Displacement.jpg'); A=np.asarray(im,np.float32); A=A if A.ndim==2 else A[...,0]
    if a=='Paper001': A=A[:1900,:1900]; b=120; w=np.linspace(0,1,b)[None]; A[:, :b]=A[:, :b]*w+A[:, -b:]*(1-w); A=A[:, :-b]; w=w.T; A[:b]=A[:b]*w+A[-b:]*(1-w); A=A[:-b]
    A=A-G(A,60,mode='wrap'); lo,hi=np.percentile(A,[.5,99.5]); A=np.clip((A-lo)/(hi-lo),0,1); Image.fromarray((A*255).astype(np.uint8)).resize((n,n),Image.LANCZOS).save(f'{OUT}/{name}.jpg',quality=q)
tile('Paper001',1024,'tooth'); tile('Paper005',1024,'crumple'); tile('Fabric030',768,'weave')

n=512; Y,X=np.mgrid[0:n,0:n]/n; u=X*4; v=Y*4*1.0
best=np.full((2,n,n),9.)
for i in range(-1,6):
    for j in range(-1,6):
        d=np.hypot(u-(i+.5*(j%2)),(v-j)*1.0); a=np.where(d<best[0],d,best[1]); best=np.array([np.minimum(d,best[0]),np.where(d<best[0],best[0],np.minimum(d,best[1]))])
e=best[1]-best[0]; Image.fromarray((np.clip((.19-e)/.05,0,1)*255).astype(np.uint8)).save(f'{OUT}/net.png',optimize=True)
