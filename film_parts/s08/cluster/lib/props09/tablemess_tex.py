"""render script"""
import numpy as np,os,sys,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));T=H+'/tex/tm_';FN=os.path.dirname(os.path.dirname(H))+'/fonts/'
def font(f,s):return ImageFont.truetype(FN+f,s)
def fbm(n,seed,base=4,octv=7,rough=.55,m=None):
    g=np.random.default_rng(seed);m=m or n;a=np.zeros((m,n),'f4');w=1.;tot=0
    for o in range(octv):
        k=base*2**o
        if k>n:break
        q=Image.fromarray(g.random((max(2,k*m//n)+1,k+1)).astype('f4')).resize((n,m),Image.BICUBIC);a+=w*np.asarray(q);tot+=w;w*=rough
    return a/tot
def blur(a,r):return np.asarray(Image.fromarray(np.asarray(a,'f4')).filter(ImageFilter.GaussianBlur(r))) if a.dtype!='u1' else a
def ss(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def save(n,rgb,a=None):
    q=np.dstack([np.clip(rgb,0,1)]+([np.clip(a,0,1)] if a is not None else []));Image.fromarray((q*255+.5).astype('u1')).save(T+n+'.png',optimize=False);print(n,q.shape)
def const(c,n,m=None):return np.ones((m or n,n,3),'f4')*np.array(c,'f4')

def ring(name,seed,gap,film,n=2048):
    y,x=np.mgrid[0:n,0:n]/n*2-1;r=np.hypot(x,y);t=np.arctan2(y,x);g=np.random.default_rng(seed)
    wob=(fbm(n,seed,3,6)-.5)*.022;r=r+wob;R=.80;w=.030+.022*(fbm(n,seed+1,3,3)-.5)
    line=np.exp(-((r-R)/w)**2*1.6)*.34+np.exp(-((r-R-w*.7)/.0065)**2)*.95+np.exp(-((r-R+w*.8)/.0055)**2)*.55
    a0=g.uniform(-3,3);d=np.abs((t-a0+math.pi)%(2*math.pi)-math.pi);br=.12+.88*ss(d+(fbm(n,seed+2,5,5)-.5)*1.5,gap,gap+.75);br*=.55+.75*fbm(n,seed+3,4,5)
    a=line*br+film*ss(-r,-R,-R+.05)*(.4+fbm(n,seed+4,6,6))*.5
    b=a0+math.pi;cx,cy=math.cos(b)*(R+.015),math.sin(b)*(R+.015);dr=np.hypot(x-cx,(y-cy))+(fbm(n,seed+5,8,5)-.5)*.05;a+=.45*ss(-dr,-.075,-.055)+.6*np.exp(-((dr-.068)/.006)**2)
    for _ in range(9):
        u=b+g.normal(0,.5);q=R+abs(g.normal(.05,.05));s=.004+.022*g.random()**3;q_=np.hypot(x-q*math.cos(u),y-q*math.sin(u))+(fbm(n,seed+int(u*50)%40,24,3)-.5)*s*.5;a+=.35*ss(-q_,-s,-s*.8)+.55*np.exp(-((q_-s*.85)/(s*.14+.001))**2)
    a*=.72+.5*fbm(n,seed+9,60,4);a*=ss(-np.hypot(x,y),-.995,-.95);col=np.clip(np.stack([.20-.09*a,.105-.065*a,.045-.032*a],2),.004,1);save(name,col**(1/2.2),a*.85)

def prints(name,seed,n=2048):
    g=np.random.default_rng(seed);y,x=np.mgrid[0:n,0:n]/n;a=np.zeros((n,n),'f4');F=[fbm(n,seed+k,4,6) for k in range(3)]
    for k,(cx,cy,rot,s,d) in enumerate(((.22,.30,.35,.092,0),(.44,.20,.12,.098,0),(.665,.25,-.12,.094,0),(.86,.42,-.45,.082,0),(.36,.68,.9,.108,.18),(.70,.76,-.6,.10,0))):
        u=(x-cx)*math.cos(rot)+(y-cy)*math.sin(rot);v=-(x-cx)*math.sin(rot)+(y-cy)*math.cos(rot);v2=v-np.clip(v,0,d);e=np.hypot(u/s,v2/(s*1.35));f=F[k%3]
        ph=np.hypot(u,(v2+s*.35)*.72)+.012*(f-.5)*3;rid=ss(np.sin(ph/s*2*math.pi*10.5),-.25,.5);m=ss(-e-(f-.5)*.55,-1,-.72)*(.30+.9*ss(F[(k+1)%3],.38,.62))
        a=np.maximum(a,m*(rid*(.8 if d==0 else .45)+.16)*g.uniform(.6,1))
    save(name,const((.60,.585,.55),n),a*(.6+.8*fbm(n,seed+8,90,4))*.75)

def oil(name,seed,n=2048):
    y,x=np.mgrid[0:n,0:n]/n;g=np.random.default_rng(seed);h=np.full((n,n),9.,'f4');W=(fbm(n,seed,5,6)-.5)
    for i in range(26):
        s=.10*g.random()**2.6+.006;cx,cy=np.clip(.5+g.normal(0,.13+.1*(i>8),2),.14,.86) if i else (.46,.52);s=.17 if i==0 else s;h=np.minimum(h,(np.hypot(x-cx,(y-cy)*g.uniform(.8,1.3))+W*s*.9)/s)
    b=ss(-h,-1,-.93);a=b*(.30+.35*fbm(n,seed+2,5,6))+.35*b*ss(h,.80,.97);sp=fbm(n,seed+3,170,3);a+=.7*b*ss(sp,.68,.76);col=const((.52,.13,.025),n);col*=(1-.45*ss(h,.8,1)*b)[...,None];col=np.where((sp>.70)[...,None],np.array((.30,.045,.012)),col);save(name,col,a*.8)

def dried(name,seed,n=2048):
    y,x=np.mgrid[0:n,0:n]/n*2-1;r=np.hypot(x,y*1.25)+(fbm(n,seed,3,7)-.5)*.75;a=.10*ss(-r,-.62,-.5)+.42*np.exp(-((r-.60)/.012)**2)+.18*np.exp(-((r-.50)/.02)**2)*fbm(n,seed+1,5,5)
    a*=ss(-np.hypot(x,y),-.99,-.93);save(name,const((.50,.46,.39),n),a*(.5+fbm(n,seed+2,20,5)))

def bag(n=2048,m=2900):
    im=Image.new('RGB',(n,m),(150,26,18));d=ImageDraw.Draw(im);g=np.random.default_rng(7);h=n//2
    d.rectangle((0,0,n,190),fill=(196,142,48));d.rectangle((0,m-190,n,m),fill=(196,142,48))
    d.ellipse((90,520,h-90,520+h-180),fill=(206,150,56));d.ellipse((130,560,h-130,480+h-180),fill=(128,18,14))
    f=font('MaShanZheng-Regular.ttf',265)
    for i,c in enumerate('老槐口'):d.text((h/2+(i-1)*225,960+(-26,18,-12)[i]),c,font=f,fill=(238,208,140),anchor='mm',stroke_width=5,stroke_fill=(70,8,8))
    d.text((h/2,1490),'大 辣 片',font=font('ZCOOLQingKeHuangYou-Regular.ttf',210),fill=(236,196,96),anchor='mm',stroke_width=9,stroke_fill=(84,10,8));d.text((h/2,1690),'香辣味　调味面制品',font=font('NotoSansSC-Bold.otf',62),fill=(236,214,170),anchor='mm')
    for k in range(17):
        x,y=g.uniform(120,h-330),g.uniform(1890,2420);L=g.uniform(220,360);a=g.uniform(-.5,.5);P=[(x+L*u*math.cos(a)-v*math.sin(a),y+L*u*math.sin(a)+v*math.cos(a)) for u,v in((0,-34),(1,-28),(1,30),(0,34))];d.polygon(P,fill=tuple(int(q*g.uniform(.8,1.15)) for q in(176,62,22)),outline=(92,22,10))
        for q in range(4):v=-22+q*15;d.line((x-v*math.sin(a),y+v*math.cos(a),x+L*math.cos(a)-v*math.sin(a),y+L*math.sin(a)+v*math.cos(a)),fill=(120,34,14),width=5)
    d.text((h/2,2560),'净含量 78 克',font=font('NotoSansSC-Regular.otf',58),fill=(240,222,190),anchor='mm')
    x0=h+110;d.rectangle((x0-30,360,n-80,1560),fill=(214,196,160));q=font('NotoSansSC-Regular.otf',40)
    for i,s in enumerate(('产品名称：大辣片（香辣味）','配料：小麦粉、水、植物油、辣椒、','白砂糖、食用盐、花椒、香辛料','贮存：阴凉干燥处，开袋即食','保质期：六个月','生产日期：见封口','','营养成分　　每 100 克','能量　　　　1650 千焦','蛋白质　　　9.8 克','脂肪　　　　18.4 克','碳水化合物　47.0 克','钠　　　　　2380 毫克')):d.text((x0,410+i*82),s,font=q,fill=(70,26,18))
    for i in range(46):x=x0+i*13;d.rectangle((x,1760,x+int(g.integers(3,10)),1960),fill=(40,14,12)) if i<44 else 0
    d.rectangle((0,m-190,n,m),fill=(196,142,48));A=np.asarray(im,'f4')/255
    z=np.arange(m)[:,None];s=(np.sin(z/m*2*math.pi*m/22)>0)*((z<190)|(z>m-190));A=A*(1-.16*s[...,None])
    w=fbm(n,3,3,8,.62,m);cr=np.abs(fbm(n,5,5,6,.5,m)-.5)+.02*(fbm(n,6,60,3,.6,m)-.5);wear=ss(-cr,-.012,-.002)*ss(w,.42,.6)
    A=A*(.80+.30*w[...,None]);A=A*(1-.55*wear[...,None])+.62*.55*wear[...,None];save('bag',A)
    save('bag_r',np.repeat((.46+.20*w+.25*wear)[...,None],3,2))

def candy(name,c,c2,seed,n=2048,m=1500):
    im=Image.new('RGB',(n,m),c);d=ImageDraw.Draw(im)
    for i in range(-3,14):d.line((i*190,0,i*190+300,m),fill=c2,width=34)
    d.rectangle((0,m*.30,n,m*.70),fill=(222,208,178));f=font('ZCOOLXiaoWei-Regular.ttf',250);d.text((n/2,m*.5),'槐花奶糖' if seed==1 else '橘子软糖',font=f,fill=c,anchor='mm')
    A=np.asarray(im,'f4')/255;cr=np.abs(fbm(n,seed+5,6,6,.55,m)-.5);wear=ss(-cr,-.010,-.001);A=A*(.82+.3*fbm(n,seed,4,7,.6,m))[...,None];A=A*(1-.4*wear[...,None])+.72*.4*wear[...,None];save(name,A)

def note(name,seed,paper,lines,n=2048):
    g=np.random.default_rng(seed);im=Image.new('L',(n,n),0);d=ImageDraw.Draw(im)
    for i,(s,x,y,sz) in enumerate(lines):
        t=Image.new('L',(n,sz*2),0);ImageDraw.Draw(t).text((x,sz//3),s,font=font('LiuJianMaoCao-Regular.ttf',sz),fill=225);t=t.rotate(g.uniform(-1,3.5),center=(x,sz),resample=Image.BICUBIC);im.paste(255,(0,y),t);L=ImageDraw.Draw(im);W=int(t.getbbox()[2])
        for k in range(2):
            P=[];c=int((W-x)/20)
            for q in range(c*2+1):P.append((x-30+(W-x+60)*q/(2*c)+g.normal(0,14),y+sz*.80+(-1)**q*sz*(.30+.10*g.random())+g.normal(0,sz*.05)-(q/c-1)*10))
            C=[]
            for a,b,c_ in zip(P,P[1:],P[2:]):
                for u in np.linspace(0,1,9):m1=((a[0]+b[0])/2,(a[1]+b[1])/2);m2=((b[0]+c_[0])/2,(b[1]+c_[1])/2);C.append(tuple((1-u)**2*m1[j]+2*u*(1-u)*b[j]+u*u*m2[j] for j in(0,1)))
            L.line(C,fill=235,width=11+2*k,joint='curve')
    d=ImageDraw.Draw(im);C=[(1180+330*math.cos(t)*(1+.05*math.sin(t*2.3)),1690+130*math.sin(t+.2)+t*3) for t in np.linspace(0,13,240)];d.line(C,fill=190,width=10,joint='curve')
    ink=np.asarray(im.filter(ImageFilter.GaussianBlur(1.3)),'f4')/255*(.60+.55*fbm(n,seed+4,120,3));f=fbm(n,seed,4,8,.7);A=const(paper,n)*(.86+.24*f)[...,None]
    y,x=np.mgrid[0:n,0:n]/n;r=np.hypot(x-.86,y-.20)+(fbm(n,seed+2,4,6)-.5)*.10;A*=(1-.13*ss(-r,-.22,-.20)-.25*np.exp(-((r-.21)/.005)**2))[...,None]
    A*=(1-.18*ss(y,.0,.10)*0-.12*ss(-y,-.12,0))[...,None];ink=np.clip(ink,0,1)[...,None]*.9;save(name,A*(1-ink)+np.array((.055,.065,.16))*ink)
ALL=dict(ring1=lambda:ring('ring1',11,.35,.10),ring2=lambda:ring('ring2',23,1.5,.03),ring3=lambda:ring('ring3',37,.9,.22),prints=lambda:prints('prints',5),oil=lambda:oil('oil',9),dried=lambda:dried('dried',4),bag=bag,
 candy1=lambda:candy('candy1',(126,44,36),(150,72,52),1),candy2=lambda:candy('candy2',(168,104,36),(188,134,62),2),
 note1=lambda:note('note1',3,(.70,.62,.36),(('槐荫街 14',200,190,330),('从桥那边走',240,640,290),('往北三个路口',180,1050,280))),note2=lambda:note('note2',8,(.66,.64,.58),(('白鹭巷',330,300,420),('不是这条',260,900,360))))
if __name__=='__main__':
    os.makedirs(H+'/tex',exist_ok=True)
    for k in(sys.argv[1:] or ALL):ALL[k]()
