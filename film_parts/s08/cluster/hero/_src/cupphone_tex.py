"""render script"""
import os,json,math,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));HERE=R+'/hero/_src/cupphone_tex/';SCR=R+'/hero/cupphone_screens/';P09=R+'/lib/props09/tex/'
W,H=1440,3084;K=2
def F(s,b=0):return ImageFont.truetype(R+'/fonts/NotoSansSC-%s.otf'%('Bold' if b else 'Regular'),round(s*K))
DW,DH=74,150;CW=[1,1,.52,1,1]
UI={'his':dict(ts=1.12,n=21,timer_y=664,bars=(300,1000,840,250),col=(.80,.82,.88),bar=(.93,.94,1.)),
    'xiaoyu':dict(ts=1.35,n=19,timer_y=708,bars=(200,1000,1040,390),col=(.45,1.,.72),bar=(.30,1.,.62))}
def tx(u):
    w=[DW*u['ts']*c for c in CW];x=(W-sum(w))/2;o=[]
    for a in w:o.append((x,a));x+=a
    return o
def wall(kind,dim=1.):
    y,x=np.mgrid[0:H,0:W].astype(np.float32);x/=W;y/=W
    def blob(cx,cy,r):return np.exp(-(((x-cx)**2+(y-cy)**2)/r**2))[...,None]
    c=np.array
    if kind=='his':b=c([33,34,56.])+blob(.30,.55,.55)*c([86,46,76.])+blob(.86,1.62,.55)*c([42,34,86.])+blob(.75,.95,.5)*c([14,16,36.])
    else:b=c([7,20,30.])+blob(.80,.35,.62)*c([10,62,74.])+blob(.12,1.35,.60)*c([8,40,66.])+blob(.95,1.95,.45)*c([26,30,58.])
    b=b*dim+np.random.default_rng(5).normal(0,.45,(H,W,1));return Image.fromarray(np.clip(b,0,255).astype(np.uint8)).resize((W*K,H*K),Image.BICUBIC)
class Dr:
    def __init__(s,im):s.i=im.convert('RGB');s.d=ImageDraw.Draw(s.i,'RGBA')
    def t(s,x,y,z,sz,c=(255,255,255),b=0,a='mm'):s.d.text((x*K,y*K),z,font=F(sz,b),fill=c,anchor=a)
    def rr(s,x0,y0,x1,y1,r,c):s.d.rounded_rectangle([x0*K,y0*K,x1*K-1,y1*K-1],r*K,fill=c)
    def o(s,x,y,r,c):s.d.ellipse([(x-r)*K,(y-r)*K,(x+r)*K,(y+r)*K],fill=c)
    def pl(s,P,c):s.d.polygon([(x*K,y*K) for x,y in P],fill=c)
    def ln(s,P,w,c):
        s.d.line([(x*K,y*K) for x,y in P],fill=c,width=round(w*K),joint='curve')
        for p in(P[0],P[-1]):s.o(*p,w/2,c)
    def arc(s,x,y,r,a,b,w,c):s.ln([(x+r*math.cos(math.radians(a+(b-a)*i/40)),y+r*math.sin(math.radians(a+(b-a)*i/40))) for i in range(41)],w,c)
    def out(s):return s.i
def icon(d,k,x,y,s,c,bg):
    if k=='免提':
        d.pl([(x-34*s,y-15*s),(x-17*s,y-15*s),(x+4*s,y-34*s),(x+4*s,y+34*s),(x-17*s,y+15*s),(x-34*s,y+15*s)],c)
        for r in(17,33):d.arc(x+6*s,y,r*s,-46,46,6*s,c)
    if k=='视频':
        d.rr(x-38*s,y-23*s,x+14*s,y+23*s,9*s,c);d.pl([(x+20*s,y-3*s),(x+40*s,y-19*s),(x+40*s,y+19*s),(x+20*s,y+3*s)],c)
    if k=='静音':
        d.rr(x-12*s,y-38*s,x+12*s,y+10*s,12*s,c);d.arc(x,y-4*s,24*s,8,172,6*s,c);d.ln([(x,y+20*s),(x,y+34*s)],6*s,c);d.ln([(x-32*s,y-34*s),(x+30*s,y+32*s)],13*s,bg);d.ln([(x-32*s,y-34*s),(x+30*s,y+32*s)],5.5*s,c)
    if k in('添加','添加通话'):d.ln([(x-28*s,y),(x+28*s,y)],6.5*s,c);d.ln([(x,y-28*s),(x,y+28*s)],6.5*s,c)
    if k in('键盘','拨号键盘'):
        for i in(-1,0,1):
            for j in(-1,0,1):d.o(x+i*23*s,y+j*23*s,6.6*s,c)
    if k=='录音':d.arc(x,y,30*s,0,360,5.5*s,c);d.o(x,y,14*s,c)
    if k=='挂断':
        d.arc(x,y+44*s,56*s,212,328,17*s,c)
        for q in(-1,1):
            a=math.radians(270+q*54);px,py=x+56*s*math.cos(a),y+44*s+56*s*math.sin(a);u=math.radians(270+q*54);n=(math.cos(u),math.sin(u));t=(-n[1],n[0])
            d.pl([(px+n[0]*i+t[0]*j,py+n[1]*i+t[1]*j) for i,j in((9*s,-15*s),(9*s,13*s),(-21*s,13*s),(-21*s,-15*s))],c)
def btn(d,k,x,y,r,on=0,bg=(255,255,255,46),lab=47,labc=(235,238,245)):
    if k=='挂断':bg=(226,48,42);c=(255,255,255);solid=bg
    elif on:bg=(236,238,242);c=(18,20,26);solid=bg
    else:
        c=(248,249,252);p=d.i.getpixel((int(x*K),int(y*K)));a=bg[3]/255;solid=tuple(int(q*(1-a)+w*a) for q,w in zip(p,bg))
    d.o(x,y,r,bg);icon(d,k,x,y,r/88,c,solid);d.t(x,y+r+52,k,lab,labc)
def chili(d,x,y,s):
    C=np.array([(0,0),(16,34),(44,66),(84,92),(132,104)],float);T=np.linspace(0,1,40);from scipy.interpolate import CubicSpline
    f=CubicSpline(np.linspace(0,1,5),C);c=f(T);n=f(T,1);n=np.stack([-n[:,1],n[:,0]],1)/np.linalg.norm(n,axis=1)[:,None];w=(24*np.sqrt(np.clip(T*9,0,1))*(1-T)**.75+1.0)[:,None]
    p=lambda q:[(x+a*s,y+b*s) for a,b in q]
    d.pl(p(np.vstack([c-n*w,(c+n*w)[::-1]])),(222,34,26));d.pl(p(np.vstack([c-n*w,(c-n*w*.15)[::-1]])),(240,64,44));d.ln(p((c-n*w*.52)[7:24]),5*s,(255,168,150))
    d.o(x+1*s,y-3*s,17*s,(84,166,58));d.ln(p([(0,-6),(-7,-20),(-18,-32)]),9*s,(66,140,44))
def status(d,kind,clock):
    c=(250,250,252);y=112
    if kind=='his':
        for i in range(4):d.rr(178+i*22,y+22-(12+i*11),178+i*22+15,y+22,4,c)
        d.rr(1132,y-28,1256,y+27,17,(168,168,186));d.rr(1132,y-28,1152,y+27,9,(238,56,44));d.rr(1260,y-10,1267,y+10,3,(168,168,186))
        d.rr(W/2-228,42,W/2+228,180,69,(0,0,0))
    else:
        d.t(210,y,clock,56,c,1);
        for i in range(4):d.rr(1040+i*20,y+20-(11+i*10),1040+i*20+13,y+20,4,c)
        for r in(12,26,40):d.arc(1160,y+20,r,-135,-45,8,c)
        d.rr(1212,y-24,1306,y+24,14,(120,140,146));d.rr(1212,y-24,1212+60,y+24,14,c);d.rr(1310,y-9,1316,y+9,3,(120,140,146));d.rr(W/2-228,42,W/2+228,180,69,(0,0,0))
def call(kind,static=None):
    d=Dr(wall(kind));status(d,kind,'00:21');u=UI[kind]
    if kind=='his':
        w=F(168,1).getlength('小雨')/K;x0=(W-w-150)/2;d.t(x0,480,'小雨',168,b=1,a='lm');chili(d,x0+w+34,440,1.0)
        for i,k in enumerate(('免提','视频','静音','添加','挂断','键盘')):btn(d,k,298+i%3*422,2010+i//3*470,141,k=='免提')
    else:
        d.t(W/2,400,'免提通话中',50,(150,205,200));d.t(W/2,535,'他的手机',150,b=1)
        for i,k in enumerate(('静音','键盘','免提','添加','视频','录音')):btn(d,k,298+i%3*422,1700+i//3*400,122,k=='免提',(190,235,240,34))
        btn(d,'挂断',W/2,2590,138)
    d.rr(W/2-230,H-46,W/2+230,H-32,7,(245,245,250));i=d.out()
    if static:
        a=np.array(i).astype(float);D=np.array(digits()).astype(float)/255;h0=round(DH*u['ts']);dw0=round(DW*u['ts'])
        for (x,w),ch in zip(tx(u),static):
            q='0123456789:'.index(ch);c=D[:,(q*DW*2):(q+1)*DW*2];dw,h,w,x=dw0*K,h0*K,w*K,x*K;c=cv2.resize(c,(dw,h),interpolation=cv2.INTER_AREA);m=int(round((dw-w)/2));c=c[:,m:m+int(round(w))];X=int(round(x));Y=u['timer_y']*K-h//2;s=a[Y:Y+h,X:X+c.shape[1]];s[:]=s*(1-c[...,None])+np.array(u['col'])**(1/2.2)*255*c[...,None]
        i=Image.fromarray(a.astype(np.uint8));d=Dr(i);x0,y0,w,h=u['bars'];r=np.random.default_rng(2);n=u['n']
        for k in range(n):
            e=.12+.88*r.random()*(1-abs(k-n//2)/(n*.56));q=max(w/n*.48,h*e*.9);cx=x0+(k+.5)*w/n;d.rr(cx-w/n*.24,y0+h/2-q/2,cx+w/n*.24,y0+h/2+q/2,w/n*.24,tuple(int(255*v**(1/2.2)) for v in u['bar']))
        i=d.out()
    return i
def ring():
    d=Dr(wall('his'));status(d,'his','');d.t(W/2,390,'手机',62,(205,205,220));w=F(236,1).getlength('小雨')/K;x0=(W-w-205)/2;d.t(x0,590,'小雨',236,b=1,a='lm');chili(d,x0+w+44,535,1.4)
    for x,k in((356,'提醒我'),(1084,'信息')):
        d.t(x,2370,k,50)
        if k=='信息':d.rr(x-36,2236,x+36,2290,18,(255,255,255));d.pl([(x-22,2284),(x-2,2284),(x-26,2304)],(255,255,255))
        else:d.arc(x,2268,32,0,360,6,(255,255,255));d.ln([(x,2250),(x,2270),(x+14,2278)],6,(255,255,255))
    d.rr(144,2490,1296,2728,119,(255,255,255,70));d.o(263,2609,103,(252,252,254));d.t(800,2609,'滑动来接听',72,(228,226,238))
    g=Dr(Image.new('RGB',(W*K,H*K)));icon(g,'挂断',W/2,H/2,.78,(255,255,255),0);m=g.i.convert('L').rotate(135,center=(W*K/2,H*K/2));m=m.crop([int((W/2-80)*K),int((H/2-80)*K),int((W/2+80)*K),int((H/2+80)*K)]);d.i.paste((40,188,82),(int((263-80)*K),int((2609-80)*K)),m);return d.out()
def lock():
    d=Dr(wall('his',.62));status(d,'his','');d.t(W/2,390,'12月30日 星期三',70,(226,228,238),1);d.t(W/2,610,'23:52',300,(240,241,248),1);d.rr(W/2-230,H-46,W/2+230,H-32,7,(200,200,210));return d.out()
def digits():
    i=Image.new('L',(DW*2*11,DH*2),0);d=ImageDraw.Draw(i);f=ImageFont.truetype(R+'/fonts/NotoSansSC-Regular.otf',132*2//1)
    f=ImageFont.truetype(R+'/fonts/NotoSansSC-Regular.otf',236)
    for k,c in enumerate('0123456789:'):d.text(((k+.5)*DW*2,DH*2*.5+(0 if c!=':' else -12)),c,font=f,fill=255,anchor='mm')
    return i
def rounded(i):
    m=Image.new('L',(W*2,H*2),0);ImageDraw.Draw(m).rounded_rectangle([0,0,W*2-1,H*2-1],226*2,fill=255);o=Image.new('RGB',(W*2,H*2));o.paste(i,(0,0),m);return o

def grime(seed,film):
    w,h=1420,2940;r=np.random.default_rng(seed);oil=np.zeros((h,w),np.float32);Y,X=np.mgrid[0:h,0:w].astype(np.float32)
    def nz(s,sd,sx=1.):
        q=np.random.default_rng(sd).random((int(h/s)+3,int(w/s/sx)+3)).astype(np.float32);return cv2.resize(q,(w,h),interpolation=cv2.INTER_CUBIC)
    N1,N2,N3=nz(140,seed+1),nz(26,seed+2),nz(5,seed+3)
    def finger(cx,cy,a,sz,am,smear=0,ridge=1.):
        cx,cy=cx*20,cy*20;q=int(sz*20*1.9+smear*20);x0,x1,y0,y1=max(0,int(cx-q)),min(w,int(cx+q)),max(0,int(cy-q)),min(h,int(cy+q))
        if x1<=x0 or y1<=y0:return
        x,y=X[y0:y1,x0:x1]-cx,Y[y0:y1,x0:x1]-cy;c,s=math.cos(a),math.sin(a);u,v=x*c+y*s,-x*s+y*c
        if smear:v=np.where(v>0,v/(1+smear/sz),v)
        e=(u/(sz*20*.72))**2+(v/(sz*20))**2;m=1/(1+np.exp(np.minimum(60,(e-.80+(N1[y0:y1,x0:x1]-.5)*.5+(N2[y0:y1,x0:x1]-.5)*.35)*3.2)))

        vv=v*.72+14*np.sin(u/60+seed);rr=np.sqrt((u*1.12)**2+np.where(v<0,vv,vv*.42)**2)+5*(N2[y0:y1,x0:x1]-.5)+42*(N1[y0:y1,x0:x1]-.5)
        rd=.5+.5*np.sin(rr*2*math.pi/9.4);rd=np.clip((rd-.28)*2.2,0,1)*(.55+.9*N3[y0:y1,x0:x1]);k=ridge*(1-min(1,smear/9))
        oil[y0:y1,x0:x1]=np.maximum(oil[y0:y1,x0:x1]*(1-.35*m),m*am*(k*rd+(1-k)*(.26+.30*N3[y0:y1,x0:x1])))

    st=nz(9,seed+4,16);oil+=.16*np.clip((N1-.30)*2.,0,1)*(.45+st)+.05*N2
    def swipe(P,wd,am):
        P=np.array(P)*20;T=np.linspace(0,1,60);c=((1-T)**2)[:,None]*P[0]+(2*T*(1-T))[:,None]*P[1]+(T**2)[:,None]*P[2];m=np.zeros((h,w),np.float32);cv2.polylines(m,[c.astype(np.int32)],False,1.,int(wd*20),cv2.LINE_AA);m=cv2.GaussianBlur(m,(0,0),12)
        d=c[-1]-c[0];a=math.atan2(d[1],d[0]);t=X*-math.sin(a)+Y*math.cos(a);s=.5+.5*np.sin(t/3.1+9*N1)*np.sin(t/7.7+3)
        oil[:]=np.maximum(oil*(1-.55*m),m*am*(.35+.65*s)*(.7+.5*N3))
    for _ in range(4):
        x=r.uniform(30,55);y=r.uniform(70,110);swipe([(x,y),(x+r.uniform(-3,6),y-22),(x-r.uniform(2,16),y-r.uniform(34,52))],r.uniform(7,10),r.uniform(.34,.55))
    B=[(17+i%3*19.5,95+i//3*21) for i in range(6)]+[(36,117),(36,30),(22,50),(50,62)]
    for x,y in B:
        if r.random()<.85:finger(x+r.normal(0,2.4),y+r.normal(0,2.6),r.uniform(-.7,.5),r.uniform(6.6,8.4),r.uniform(.45,.95),smear=r.choice([0,0,0,3,7]))
    for _ in range(9):finger(r.uniform(4,67),r.uniform(18,143),r.uniform(-1.2,1.2),r.uniform(6,8.5),r.uniform(.22,.6),smear=r.choice([0,0,4,9]))
    for _ in range(7):finger(r.choice([1.5,69.5])+r.normal(0,1.5),r.uniform(30,130),r.uniform(-.4,.4),r.uniform(6.5,8.5),r.uniform(.4,.8))
    lo=cv2.GaussianBlur(oil,(0,0),46);oil=(oil-.55*np.clip(lo-.10,0,1))*.78;oil=np.clip(oil,0,1)

    sc=np.zeros((h*2,w*2),np.uint8)
    def scratch(x,y,a,L,b,bend=0):
        P=[]
        for i in range(24):P.append((x,y));x+=math.cos(a)*L*40/24;y+=math.sin(a)*L*40/24;a+=bend/24+r.normal(0,.012)
        cv2.polylines(sc,[np.array(P,np.float32).round().astype(np.int32)],False,int(b*255),1,cv2.LINE_AA)
    for _ in range(330):
        cx,cy=r.choice([0,71]),r.choice([0,147],p=[.35,.65]);scratch((cx+(1 if cx==0 else -1)*abs(r.normal(0,8)))*40,(cy+(1 if cy==0 else -1)*abs(r.normal(0,10)))*40,r.uniform(0,6.28),r.exponential(2.2)+.4,r.uniform(.25,1),r.normal(0,.5))
    for _ in range(150):scratch(r.uniform(0,71)*40,r.uniform(0,147)*40,r.normal(1.2,.9),r.exponential(4)+.5,r.uniform(.12,.5),r.normal(0,.3))
    for _ in range(5):scratch(r.uniform(10,60)*40,r.uniform(20,120)*40,r.uniform(0,3.1),r.uniform(12,34),r.uniform(.45,.8),r.normal(0,.35))
    if film:
        for a,L in((-2.45,15),(-2.0,7),(-2.9,6)):
            for _ in range(2):scratch(66.3*40,142.2*40,a,L,1.,-.25)
    sc=cv2.resize(sc,(w,h),interpolation=cv2.INTER_AREA)

    du=np.zeros((h*2,w*2),np.uint8)
    for _ in range(1500):cv2.circle(du,(int(r.integers(0,w*2)),int(r.integers(0,h*2))),int(r.choice([1,1,1,2,2,3])),int(r.uniform(60,230)),-1,cv2.LINE_AA)
    for _ in range(420):
        s=r.integers(0,4);t=r.random();d=abs(r.normal(0,.9))+1.9;p=[(d,t*147),(71-d,t*147),(t*71,d),(t*71,147-d)][s];cv2.circle(du,(int(p[0]*40),int(p[1]*40)),int(r.choice([1,2,3])),int(r.uniform(80,240)),-1,cv2.LINE_AA)
    for _ in range(16):
        x,y,a=r.uniform(3,68)*40,r.uniform(3,144)*40,r.uniform(0,6.28);P=[]
        for i in range(16):P.append((int(x),int(y)));x+=math.cos(a)*5;y+=math.sin(a)*5;a+=r.normal(0,.22)
        cv2.polylines(du,[np.array(P)],False,int(r.uniform(110,210)),2,cv2.LINE_AA)
    du=cv2.resize(du,(w,h),interpolation=cv2.INTER_AREA);return Image.fromarray(np.dstack([np.clip(oil,0,1)*255,sc,du]).astype(np.uint8))
def main():
    J={'W':W,'H':H,'DW':DW,'DH':DH,'CW':CW}
    for k in('his','xiaoyu'):
        i=rounded(call(k));i.save(P09+f'phone_{k}_ui.png');a=np.array(i)/255.;l=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4);J[k]={**UI[k],'tx':tx(UI[k]),'mean':[round(float(v),4) for v in l.mean((0,1))]}
        grime({'his':11,'xiaoyu':47}[k],k=='xiaoyu').save((HERE if k=='his' else P09)+f'phone_{k}_grime.png')
    digits().save(P09+'phone_digits.png');json.dump(J,open(P09+'phone_ui.json','w'))
    rounded(call('his','06:14')).save(SCR+'通话.png');rounded(ring()).save(SCR+'来电.png');rounded(lock()).save(SCR+'锁屏.png');Image.new('RGB',(W,H)).save(SCR+'黑屏.png');rounded(call('xiaoyu','00:41')).save(P09+'phone_xiaoyu_静态.png');print(J)
if __name__=='__main__':main()
