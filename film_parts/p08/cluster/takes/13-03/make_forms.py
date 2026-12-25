"""render script"""
import os,math,random,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import hand
H0=os.path.dirname(os.path.abspath(__file__)); F=os.path.join(H0,'..','..','fonts')
MW,MH=160,215
FN={'sb':'NotoSerifSC-Bold.otf','s':'NotoSerifSC-Regular.otf','b':'NotoSansSC-Bold.otf','r':'NotoSansSC-Regular.otf','k':'LXGWWenKaiTC-Regular.ttf'}
_f={}
def ft(n,px):
    k=(n,int(px)); _f[k]=_f.get(k) or ImageFont.truetype(os.path.join(F,FN[n]),max(4,int(px))); return _f[k]
def cloud(w,h,cell,seed):
    cell=max(1,int(cell)); r=np.random.default_rng(seed); a=(r.random((h//cell+4,w//cell+4))*255).astype('uint8')
    return np.asarray(Image.fromarray(a).resize(((w//cell+4)*cell,(h//cell+4)*cell),Image.BICUBIC).crop((cell,cell,cell+w,cell+h)),np.float32)/255
def fibers(w,h,n,seed,px,L=1.6):
    r=random.Random(seed); im=Image.new('L',(w,h),128); d=ImageDraw.Draw(im)
    for _ in range(n):
        x,y,a=r.uniform(0,w),r.uniform(0,h),r.uniform(0,6.28); c=r.choice((92,104,152,168)); P=[(x,y)]; k=r.uniform(.4,1.3)
        for _ in range(7): a+=r.uniform(-.55,.55); x+=math.cos(a)*L*k*px/7; y+=math.sin(a)*L*k*px/7; P.append((x,y))
        d.line(P,fill=c,width=max(1,round(.045*px)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.02*px)),np.float32)/255-.5
class Page:
    """render script"""
    def __init__(s,px,box=None):
        s.px=px; s.ox,s.oy,x1,y1=box or (0,0,MW,MH); s.w,s.h=round((x1-s.ox)*px),round((y1-s.oy)*px); s.t=Image.new('L',(s.w,s.h),0); s.d=ImageDraw.Draw(s.t); s.p=Image.new('L',(s.w,s.h),0); s.pd=ImageDraw.Draw(s.p); s.r=np.zeros((s.h,s.w),np.float32)
    def X(s,x): return (x-s.ox)*s.px
    def Y(s,y): return (y-s.oy)*s.px
    def tx(s,x,y,t,f,mm,a='ls',v=235,sp=0,pen=False,sw=0):
        if f=='h': return s.hand(x,y,t,mm*.92,v)
        d=s.pd if pen else s.d; fo=ft(f,mm*s.px)
        if not sp: d.text((s.X(x),s.Y(y)),t,font=fo,fill=v,anchor=a,stroke_width=round(sw*s.px)); return
        W=sum(d.textlength(c,font=fo) for c in t)+sp*s.px*(len(t)-1); q=s.X(x)-(W/2 if a[0]=='m' else 0)
        for c in t: d.text((q,s.Y(y)),c,font=fo,fill=v,anchor='l'+a[1],stroke_width=round(sw*s.px)); q+=d.textlength(c,font=fo)+sp*s.px
    def hand(s,x,y,t,mm,v):
        if not hasattr(s,'pen'): s.pen=hand.Pen(s.p,s.px,31+7*s.k)
        s.pen.write(s.X(x),s.Y(y),t,mm,v,retrace=(6,) if s.k==0 and t.startswith('CHEN') else ())
    def ln(s,x0,y0,x1,y1,w=.18,v=215): s.d.line((s.X(x0),s.Y(y0),s.X(x1),s.Y(y1)),fill=v,width=max(1,round(w*s.px)))
    def rect(s,x0,y0,x1,y1,w=.2,v=220): s.ln(x0,y0,x1,y0,w,v); s.ln(x0,y1,x1,y1,w,v); s.ln(x0,y0,x0,y1,w,v); s.ln(x1,y0,x1,y1,w,v)
    def stroke(s,P,w=.42,v=230):
        P=[(s.X(a),s.Y(b)) for a,b in P]; s.pd.line(P,fill=v,width=max(1,round(w*s.px)),joint='curve')
    def seal(s,cx,cy,D,ring,mid,seed,rot=-9):
        S=round(D*s.px); m=Image.new('L',(S,S),0); d=ImageDraw.Draw(m); w=max(2,S//46)
        d.ellipse((w,w,S-w,S-w),outline=255,width=w); d.ellipse((S*.07,S*.07,S*.93,S*.93),outline=255,width=max(1,w//2)); d.ellipse((S*.31,S*.31,S*.69,S*.69),outline=255,width=max(1,w//2))
        n=len(ring); lat=ord(ring[0])<256; f=ft('sb',S*(.085 if lat else .115)); span=330 if lat else min(310,n*36)
        for i,ch in enumerate(ring):
            a=-90-span/2+span*(i+.5)/n; q=S//4; t=Image.new('L',(q,q),0); ImageDraw.Draw(t).text((q/2,q/2),ch,font=f,fill=255,anchor='mm'); t=t.rotate(-a-90,Image.BICUBIC); m.paste(255,(int(S/2+S*.395*math.cos(math.radians(a))-q/2),int(S/2+S*.395*math.sin(math.radians(a))-q/2)),t)
        d.text((S/2,S/2),mid,font=ft('sb',S*(.13 if ord(mid[0])>255 else .066)),fill=255,anchor='mm')
        a=np.asarray(m.rotate(rot,Image.BICUBIC).filter(ImageFilter.GaussianBlur(.05*s.px)),np.float32)/255; k=cloud(S,S,S/7,seed)*.8+cloud(S,S,.35*s.px,seed+1)*.55; k=np.clip((k-.42)*3.4,.10,1); g=np.linspace(1,.45,S,dtype=np.float32)[None]; a=a*k*g
        x,y=round(s.X(cx)-S/2),round(s.Y(cy)-S/2); x0,y0=max(0,x),max(0,y); x1,y1=min(s.w,x+S),min(s.h,y+S)
        if x1>x0 and y1>y0: s.r[y0:y1,x0:x1]=np.maximum(s.r[y0:y1,x0:x1],a[y0-y:y1-y,x0-x:x1-x])
    def finger(s,p,xx,yy,i):
        """render script"""
        x0,y0,a=((121,83,.5),(24,150,-.4),(130,180,.3),(20,120,.2),(136,150,-.3),(30,170,.4),(128,140,.2),(136,128,.45))[s.k]; u=(xx-x0)*math.cos(a)+(yy-y0)*math.sin(a); v=-(xx-x0)*math.sin(a)+(yy-y0)*math.cos(a)
        h,w=u.shape; r=np.hypot(u/7.2,v/9.6); ph=np.hypot(u,(v+2.2)*.62)+1.5*(cloud(w,h,5*s.px,i+71)-.5)+.09*u; rg=np.clip(.5+1.3*np.sin(ph*6.2832/.52),0,1); m=np.clip((1-r)*4,0,1)*np.clip(.62+.5*u/7,.1,1)*np.clip((cloud(w,h,1.6*s.px,i+72)-.2)*1.9,0,1)
        p*=(1-(.30 if s.k in(0,7) else .22)*m*rg)[:,:,None]*np.ones(3,np.float32)
    def out(s,name,tint,i,skew=.0,q=88):
        px,w,h=s.px,s.w,s.h
        t=s.t.rotate(skew,Image.BICUBIC,center=(s.X(MW/2),s.Y(MH/2))).filter(ImageFilter.GaussianBlur(.035*px)); a=np.asarray(t,np.float32)/255
        a=np.clip((a+(cloud(w,h,.10*px,i+7)-.5)*.42-.30)*2.6,0,1)*(.70+.34*cloud(w,h,3*px,i+17))*(.90+.2*cloud(w,h,26*px,i+27))
        r=random.Random(i); sp=Image.new('L',(w,h),0); d=ImageDraw.Draw(sp)
        for _ in range(int(46*w*h/px/px/MW/MH)+3):
            x,y,z=r.uniform(0,w),r.uniform(0,h),(r.random()**5*.34+.05)*px; d.ellipse((x-z,y-z*r.uniform(.4,1),x+z,y+z),fill=r.randint(60,210))
        a=np.maximum(a,np.asarray(sp.filter(ImageFilter.GaussianBlur(.03*px)),np.float32)/255)
        yy=(np.arange(h,dtype=np.float32)/px+s.oy)[:,None]; xx=(np.arange(w,dtype=np.float32)/px+s.ox)[None]
        sk=(.010,-.013,.008,.016,-.010,.012,-.009,.006)[i//11%8]; ed=np.minimum(xx-1.5-sk*yy, yy-1.2+sk*xx) if sk<0 else np.minimum(xx-.4-sk*yy,215.6-yy-sk*xx)
        a=np.maximum(a,np.clip(-(ed-.10*(cloud(w,h,1.3*px,i+3)-.5))/.12,0,1)*(.80+.2*cloud(w,h,.6*px,i+9))+.20*np.exp(-np.maximum(ed,0)/.5)); a=np.maximum(a,.06*np.exp(-np.abs(xx-(118+i*3%17))/.18))
        p=np.array(tint,np.float32)/255; p=np.broadcast_to(p,(h,w,3)).copy(); f=1+.022*(cloud(w,h,55*px,i+31)-.5)+.016*(cloud(w,h,.4*px,i+32)-.5)+.035*(cloud(w,h,.14*px,i+33)-.5)
        f=f*(1+.15*fibers(w,h,int(w*h/px/px*.55),i+5,px)); e=np.minimum(np.minimum(xx,MW-xx),np.minimum(yy,MH-yy)); f=f*(1-.10*np.exp(-e/3.5)*(.3+cloud(w,h,9*px,i+34)))
        wear=np.zeros((h,w),np.float32)
        c=np.abs(xx-80-.5*np.sin(yy/33+i)); wear=np.maximum(wear,np.exp(-c/.15)); f=f*(1-.20*np.exp(-c/.12)-.055*np.exp(-c/1.0)+.03*np.exp(-np.abs(xx-80.6)/.2))
        a=a*(1-.75*wear*(cloud(w,h,.5*px,i+4)>.42))
        p=p*f[:,:,None]*(1-a[:,:,None]*np.array((.90,.905,.90),np.float32))
        if s.k in(0,2,4,6): ru=np.hypot((xx-14)/5.,(yy-12)/1.0)+.7*(cloud(w,h,1.1*px,i+61)-.5); p=p*(1-np.exp(-ru*ru)[:,:,None]*np.array((.20,.40,.55),np.float32)*(.45+.55*cloud(w,h,.5*px,i+62))[:,:,None])
        s.finger(p,xx,yy,i)
        pn=np.asarray(s.p.filter(ImageFilter.GaussianBlur(.03*px)),np.float32)/255; p=p*(1-np.clip(pn,0,1)[:,:,None]*np.array((.90,.78,.38),np.float32))
        p=p*(1-s.r[:,:,None]*np.array((.22,.80,.78),np.float32))
        Image.fromarray((np.clip(p,0,1)*255).astype('uint8')).save(os.path.join(H0,name),quality=q); print(name,w,h)
US=(0,1,2,3,4,6)
EN=('CERTIFICATE OF DEATH','MEDICAL EXAMINER INTAKE','DEATH REGISTRATION','BURIAL-TRANSIT PERMIT','AUTHENTICATION OF SIGNATURE','CERTIFIED TRANSLATION','AIR WAYBILL','INBOUND DECLARATION')
ZH=('死亡证明','法医收件单','死亡登记','遗体转运许可','签字附加证明','中文翻译件','航空货运单','入境申报单')
def head(g,k):
    g.tx(14,8.2,'FORM %d OF 8'%(k+1),'r',2.3,v=200); g.tx(146,8.2,'%d / 8　No. %06d'%(k+1,random.Random(k+5).randint(10000,990000)),'r',2.6,'rs',v=205)
    if k in US: g.tx(80,18.6,EN[k],'sb',min(9.4,190/len(EN[k])),'ms',sp=.35); g.tx(80,25.2,ZH[k],'s',3.5,'ms',v=205,sp=1.6)
    else: g.tx(80,20.6,ZH[k],'sb',11.4,'ms',sp=1.8); g.tx(80,25.6,EN[k],'s',2.9,'ms',v=215,sp=.35)
    g.ln(12,28.2,148,28.2,.45); g.ln(12,29.1,148,29.1,.14)
def cell(g,n,x0,y0,x1,y1,zh,en,val='',f='k',mm=5,pen=False):
    c=4.3 if zh in('死因','法医签字') and g.big else 2.9; g.rect(x0,y0,x1,y1); us=g.k in US; a,b=(f'{n}. {en}',zh) if us else (f'{n}. {zh}',en); c=c*.92 if us else c
    g.tx(x0+1.4,y0+c+1.3,a,'r',c,v=228); w=g.d.textlength(a,font=ft('r',c*g.px))/g.px; g.tx(x0+1.4+w+c*.8,y0+c+1.2,b,'r',c*(.66 if us else .62),v=190)
    if val:
        a,_,b=val.partition('|'); g.tx(x0+4,y1-1.9,a,f,mm,pen=pen,v=225)
        if b: w=len(a)*(.60 if len(a)>8 else .53)*mm if f=='h' else g.d.textlength(a,font=ft(f,mm*g.px))/g.px; g.tx(x0+7+w,y1-1.9,b,f,mm*(.72 if f=='h' else .58),pen=pen,v=205)
def body(g,k,y,rows):
    n=[10+k*3]
    for hh,cs in rows:
        x=12
        for w,zh,en,*v in cs: cell(g,n[0],x,y,x+w,y+hh,zh,en,*v); x+=w; n[0]+=1
        y+=hh
    y+=5; us=k in US
    EL=('Where death is due to homicide, accident or an undetermined cause, this form shall be completed only after examination.','Each document in the set is verified separately. An incomplete set will not be accepted at the next step.','Signatures and seals must be authenticated and translated before the document is used abroad.','The carrier shall inspect the original of every document before accepting human remains for transport.','No person other than the examiner may enter a cause of death or sign on the line above.','Alterations, erasures or corrections made without initials render this form void.','Retain one copy with the remains at all times. Copies are not a substitute for the original.')
    ZL=('凡属他杀、意外或死因不明者，须查清死因后签发，家属不得自行办理。','逐份核对，缺一份则后续各项不予受理。','签字与公章须附加证明，并译成中文，方为有效。','遗体或骨灰出境，承运人须查验全套文件原件。','死因与签字两栏，除法医外任何人不得填写。','涂改无效。','一份随遗体同行，复印件不能代替原件。')
    for q in range(7):
        if y>196: break
        e,z=EL[(q+k)%7],ZL[(q+k)%7]
        if us: g.tx(14,y,f'{q+1}.  '+e,'s',2.15,v=195); g.tx(18.3,y+3.3,z,'s',1.75,v=165)
        else: g.tx(14,y,f'{q+1}. '+z,'s',2.35,v=190); g.tx(17.3,y+3.6,e,'s',1.75,v=165)
        y+=8.6
    g.tx(14,205,'CLERK 经办' if us else '经办','r',2.4,v=200); g.ln(32,205.4,72,205.4); g.tx(88,205,'DATE 日期' if us else '日期','r',2.4,v=200); g.ln(104,205.4,146,205.4)
def scribble(g,x,y,L,seed):
    r=random.Random(seed); P=[];
    for i in range(70): u=i/69; P.append((x+L*u+1.3*math.sin(u*31+seed),y-1.9*math.sin(u*43+seed)*(1-u*.6)*r.uniform(.8,1.1)))
    g.stroke(P,.38)
def page(k,px,box=None):
    g=Page(px,box); g.big=k==0; g.k=k; head(g,k); D='CHEN, JIANPING|陈建平'
    if k==0:
        cell(g,1,12,32,104,52,'死者姓名','NAME OF DECEDENT'); g.tx(20,44.2,'CHEN, JIANPING','h',8.3,pen=True); g.tx(21,51.0,'陈建平','h',7.0,pen=True); cell(g,2,104,32,148,52,'性别','SEX','M|男','h',9,True)
        cell(g,3,12,52,148,70,'死因','CAUSE OF DEATH'); cell(g,4,12,70,148,92,'法医签字','SIGNATURE OF MEDICAL EXAMINER')
        g.tx(20,65.4,'×','r',5.4,v=225); g.ln(26,65.6,140,65.6,.22); g.tx(20,87.0,'×','r',5.4,v=225); g.ln(26,87.2,140,87.2,.22)
        body(g,k,92,[(15,[(68,'出生地','BIRTHPLACE','FUJIAN|福建','h',6.6,True),(68,'国籍','CITIZENSHIP','CHINA|中国','h',6.6,True)]),(15,[(136,'地址','ADDRESS')]),(15,[(68,'申报人','INFORMANT'),(68,'关系','RELATION')])])
    elif k==1: body(g,k,32,[(18,[(92,'死者姓名','DECEDENT',D,'h',6.6,True),(44,'案号','CASE NO.')]),(16,[(136,'待办','PENDING','Cause of death to be determined|查清死因','s',4.8)]),(16,[(68,'接收','RECEIVED'),(68,'检查','EXAMINED')]),(16,[(136,'死因','CAUSE')])]); g.seal(122,96,36,'MEDICAL EXAMINER · INTAKE','RECEIVED',3)
    elif k==2: body(g,k,32,[(18,[(92,'死者姓名','DECEDENT',D,'h',6.6,True),(44,'登记号','REG. NO.')]),(16,[(136,'凭证','UPON','Signed certificate of death|签好的死亡证明','s',4.8)]),(16,[(68,'登记日','DATE'),(68,'经办','CLERK')])]); g.seal(118,90,38,'DEATH REGISTRATION · FILED','FILED',5,14)
    elif k==3: body(g,k,32,[(18,[(92,'死者姓名','DECEDENT',D,'h',6.6,True),(44,'许可号','PERMIT NO.')]),(16,[(136,'申请人','APPLICANT','Funeral director|殡仪馆','s',4.8)]),(16,[(136,'准予','PURPOSE','Removal of remains from the city|将遗体运出本市','s',4.8)])]); g.seal(124,72,36,'BURIAL-TRANSIT · RELEASE','PERMITTED',8,-20)
    elif k==4: body(g,k,32,[(16,[(136,'签发','ISSUED BY','Authentications clerk|附加证明处','s',4.8)]),(16,[(136,'证明','CERTIFIES','The signature and seal are genuine|签字和公章是真的','s',4.8)]),(16,[(68,'编号','NO.'),(68,'日期','DATE')])]); scribble(g,70,96,52,4); g.seal(112,92,40,'AUTHENTICATION · SIGNATURE','VERIFIED',11,8)
    elif k==5: body(g,k,32,[(16,[(68,'原文','FROM','英文','s',5.4),(68,'译文','INTO','中文','s',5.4)]),(16,[(136,'声明','STATEMENT','译文与原件一致','s',5.4)]),(16,[(136,'译员签字','TRANSLATOR')])]); scribble(g,40,76,44,9); g.seal(120,86,34,'翻译专用章译文核对','译讫',14,-24)
    elif k==6:
        body(g,k,32,[(18,[(46,'始发','FROM','New York|纽约','s',5),(46,'到达','TO','Fuzhou|福州','s',5),(44,'件数','PIECES','1','s',6.2)]),(16,[(136,'品名','NATURE OF GOODS','Human remains|遗体','s',4.8)]),(16,[(136,'承运条件','CONDITION','Complete set of originals required|凭全套原件承运','s',4.8)])]); r=random.Random(4); x=92
        while x<144: b=r.choice((.35,.6,1)); g.d.rectangle((g.X(x),g.Y(172),g.X(x+b),g.Y(184)),fill=235); x+=b+r.choice((.5,.8,1.2))
        g.seal(50,96,34,'AIR CARGO · ACCEPTANCE','ACCEPTED',17,11)
    else:
        cell(g,31,12,32,148,58,'收件地址','CONSIGNEE ADDRESS'); g.tx(80,51.6,'福建省福州市长乐区','k',12.2,'ms',sp=1.1,sw=.12,v=240)
        body(g,k,58,[(16,[(68,'品名','GOODS','遗体／骨灰','s',5.4),(68,'航班','FLIGHT')]),(16,[(136,'验放依据','UPON','死亡证明原件','s',5.4)]),(24,[(80,'经办关员','OFFICER'),(56,'验放章','SEAL')])])
        for a in range(0,360,14): g.d.arc((g.X(108),g.Y(92),g.X(132),g.Y(112)),a,a+8,fill=170,width=max(1,round(.2*g.px)))
    return g
def blur(a,s):
    """render script"""
    k=max(0,int(round((math.sqrt(4*s*s+1)-1)/2))); a=a.astype(np.float64)
    if k<1: return a.astype(np.float32)
    for _ in range(3):
        for ax in(0,1): p=np.pad(a,[(k+1,k) if i==ax else (0,0) for i in(0,1)],mode='edge'); c=np.cumsum(p,axis=ax); n=2*k+1; a=(np.take(c,range(n,c.shape[ax]),ax)-np.take(c,range(0,c.shape[ax]-n),ax))/n
    return a.astype(np.float32)
def lic(noise,ang,n=34):
    """render script"""
    h,w=noise.shape; o=np.zeros_like(noise); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); c,s=np.cos(ang),np.sin(ang)
    for d in range(-n,n+1,2): o+=noise[np.clip(yy+s*d,0,h-1).astype(int),np.clip(xx+c*d,0,w-1).astype(int)]
    return o/len(range(-n,n+1,2))
def addr(px=72):
    """render script"""
    from numpy.random import default_rng
    g=page(7,px,(92,36,132,58)); w,h=g.w,g.h; B=lambda a,s:blur(a,s*px); a=np.asarray(g.t,np.float32)/235
    d=B(a,.16); e=(cloud(w,h,.9*px,1)-.5)*.10+(cloud(w,h,.22*px,2)-.5)*.055+(cloud(w,h,.05*px,3)-.5)*.05*cloud(w,h,1.7*px,4); ink=np.clip((B(a,.035)+e-.5)*7+.5,0,1)
    gy,gx=np.gradient(B(a,.30)); J11,J22,J12=B(gx*gx,.35),B(gy*gy,.35),B(gx*gy,.35); ang=.5*np.arctan2(2*J12,J11-J22)+np.pi/2
    f=lic(default_rng(5).random((h,w)).astype(np.float32),ang); f=(f-f.mean())/f.std(); dry=np.clip((cloud(w,h,3.1*px,8)-.62)*4.5,0,1); fly=np.clip((f-1.15+1.0*(1-dry))*-2.2+0,0,1); fly=1-np.clip((f+1.35*dry-1.75)*2.0,0,1)*.9*dry
    pin=np.clip((cloud(w,h,.045*px,9)-.80)*7,0,1)*np.clip((cloud(w,h,1.4*px,10)-.45)*3,0,1); tone=.86+.12*cloud(w,h,2.2*px,11); dens=ink*fly*(1-.75*pin)*tone
    r=random.Random(3); sp=Image.new('L',(w,h),0); sd=ImageDraw.Draw(sp)
    for _ in range(26): x,y,z=r.uniform(0,w),r.uniform(0,h),(r.random()**3*.08+.012)*px; sd.ellipse((x-z,y-z*.8,x+z,y+z),fill=r.randint(70,190))
    dens=np.maximum(dens,np.asarray(sp,np.float32)/255)

    edge=np.argwhere((d>.35)&(d<.62)); fe=Image.new('L',(w,h),0); fd=ImageDraw.Draw(fe)
    for _ in range(11000):
        y,x=edge[r.randrange(len(edge))]; t=r.uniform(0,6.28); L_=(r.random()**2.*.42+.06)*px*(.35+1.1*float(1 if (x//int(1.7*px)*7+y//int(1.9*px)*13)%5<2 else .35)); c=r.randint(50,150)
        for q in range(6): x2,y2=x+math.cos(t)*L_/6,y+math.sin(t)*L_/6; fd.line((x,y,x2,y2),fill=int(c*(1-q/6.5)),width=max(1,round((.055-.007*q)*px))); x,y=x2,y2; t+=r.uniform(-.4,.4)
    fe=np.asarray(fe.filter(ImageFilter.GaussianBlur(.050*px)),np.float32)/255; bleed=np.maximum(np.clip(dens*.90+.10*ink,0,1),np.maximum(fe*.95,.34*np.clip(B(ink,.26)*1.5,0,1)*(.55+.6*cloud(w,h,.8*px,14))))
    fb=fibers(w,h,int(w*h/px/px*3.2),85,px,1.9); base=1+.05*fb+.012*(cloud(w,h,7*px,12)-.5)+.010*(default_rng(6).random((h,w)).astype(np.float32)-.5)
    for n,k in(('addr.jpg',dens),('addr_wet.jpg',bleed)):
        p=np.array(TINT[7],np.float32)/255*base[:,:,None]*(1-k[:,:,None]*np.array((.90,.905,.90) if n=='addr.jpg' else (.91,.89,.86),np.float32)); Image.fromarray((np.clip(p,0,1)*255).astype('uint8')).save(os.path.join(H0,n),quality=91)
    rl=.5+.42*fb+.10*(cloud(w,h,.12*px,15)-.5)-.05*ink; Image.fromarray((np.clip(rl,0,1)*255).astype('uint8')).save(os.path.join(H0,'addr_relief.jpg'),quality=91); print('addr',w,h)
def plaque(px=40):
    """render script"""
    w,h=64*px,22*px; t=Image.new('L',(w,h),0); d=ImageDraw.Draw(t); f=ft('sb',10.2*px); r=random.Random(8)
    for i,c in enumerate('陈建平'): d.text((w/2+(i-1)*13.6*px,h/2+.1*px),c,font=f,fill=255,anchor='mm')
    a=np.asarray(t.filter(ImageFilter.GaussianBlur(.06*px)),np.float32)/255; dep=np.asarray(t.filter(ImageFilter.GaussianBlur(.16*px)),np.float32)/255; halo=np.asarray(t.filter(ImageFilter.GaussianBlur(.5*px)),np.float32)/255
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)/px; e=np.minimum(np.minimum(xx,64-xx),np.minimum(yy,22-yy)); n=cloud(w,h,1.2*px,2); nail=np.minimum(np.hypot(xx-4.6,yy-11),np.hypot(xx-59.4,yy-11))
    dirt=np.maximum.reduce([a*(.80+.2*n),.42*halo*n,.60*np.exp(-np.maximum(nail-1.7,0)/.55)*(.5+n*.6),.55*np.exp(-e/.8)*n,.30*np.clip((cloud(w,h,9*px,3)-.5)*2,0,1)])
    s=Image.new('L',(w,h),0); sd=ImageDraw.Draw(s)
    for _ in range(150): x,y,l=r.uniform(-6,64),r.gauss(11,6),r.uniform(3,18); sd.line((x*px,y*px,(x+l)*px,(y+l*r.uniform(-.06,.10))*px),fill=r.randint(40,150),width=r.choice((1,1,2)))
    rub=np.clip(np.asarray(s,np.float32)/255+.55*np.exp(-((xx-37)/19)**2-((yy-9)/7)**2),0,1)*(1-a)
    Image.fromarray((np.clip(np.stack([dep,dirt,rub],-1),0,1)*255).astype('uint8')).save(os.path.join(H0,'plaque.png')); print('plaque',w,h)
TINT=((236,233,224),(226,234,222),(238,235,228),(240,230,190),(238,232,214),(236,235,231),(240,222,218),(238,235,226))
if __name__=='__main__':
    for k in range(8): px=24 if k in(0,7) else 12; page(k,px).out(f'form{k+1}.jpg',TINT[k],k*11+3,skew=(.35,-.5,.2,.6,-.25,.1,-.6,.0)[k])
    addr(); plaque()
    px=12; w,h=MW*px,MH*px; yy=(np.arange(h,dtype=np.float32)/px)[:,None]; xx=(np.arange(w,dtype=np.float32)/px)[None]
    r=.5+.55*fibers(w,h,int(MW*MH*.8),3,px)+.20*(cloud(w,h,.2*px,4)-.5)+.12*(cloud(w,h,2*px,5)-.5)
    c=xx-80-.5*np.sin(yy/33); r-=.40*np.exp(-np.abs(c)/.22)
    for q in range(9):
        rr=random.Random(q); a=rr.uniform(0,3.14); x0,y0=rr.uniform(0,MW),rr.uniform(0,MH); u=(xx-x0)*math.cos(a)+(yy-y0)*math.sin(a); v=-(xx-x0)*math.sin(a)+(yy-y0)*math.cos(a); r+=rr.choice((-1,1))*.22*np.exp(-np.abs(v-2*np.sin(u/9))/.18)*np.exp(-(u/rr.uniform(8,24))**2)
    Image.fromarray((np.clip(r,0,1)*255).astype('uint8')).save(os.path.join(H0,'relief.jpg'),quality=88)
    t=.5+.35*(cloud(w,h,1.3*px,21)-.5)+.35*(cloud(w,h,.6*px,22)-.5)+.12*(cloud(w,h,4*px,23)-.5)+.6*fibers(w,h,int(MW*MH*.7),24,px)
    Image.fromarray((np.clip(t,0,1)*255).astype('uint8')).save(os.path.join(H0,'thick.jpg'),quality=86)
