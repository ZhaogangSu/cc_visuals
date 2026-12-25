"""render script"""
import numpy as np, json, os, sys, math, calendar
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import hand
T=HERE+'/tiles/'; FT=HERE+'/../../fonts/'; F=lambda n,s:ImageFont.truetype(FT+n,int(s)); SANS,SANSB,SERIF='FilmSans.ttf','NotoSansSC-Bold.otf','NotoSerifSC-Regular.otf'
lay={}; LF=HERE+'/layout.json'
if os.path.exists(LF): lay=json.load(open(LF))
def nz(rng,H,W,cell,oct=4):
    o=np.zeros((H,W),'float32'); a=1; s=0
    for k in range(oct):
        c=max(1,cell/2**k); g=rng.random((int(H/c)+3,int(W/c)+3)).astype('float32'); o+=a*np.asarray(Image.fromarray(g).resize((W,H),Image.BICUBIC)); s+=a; a*=.55
    return o/s
def paper(rng,w,h,px,col,age,edge=1.0):
    """render script"""
    W,H=int(w*px),int(h*px); a=np.ones((H,W,3),'float32')*np.array(col,'float32'); n=nz(rng,H,W,18*px/4,4); f=rng.normal(0,1,(H,W)).astype('float32'); yl=np.array((.80,.62,.36),'float32')
    y,x=np.mgrid[0:H,0:W].astype('float32')/px; e=np.minimum(np.minimum(x,w-x),np.minimum(y,h-y)); k=np.clip(age*(.30+.55*(n-.3))+age*.55*np.exp(-e/2.2)*edge+.10*np.exp(-e/.5)*edge,0,.95)[...,None]
    a=a*(1-k)+a*yl*k; a*=(1+f*.012+(nz(rng,H,W,1.2*px,2)-.5)*.05)[...,None]
    for _ in range(rng.poisson(5*age*w*h/3000+.4)):
        cx,cy,r=rng.uniform(0,w),rng.uniform(0,h),rng.uniform(.2,.9); a*=(1-.30*np.exp(-((x-cx)**2+(y-cy)**2)/r**2))[...,None]**np.array((.5,1,1.6))
    sm=np.clip(nz(rng,H,W,14*px,6)-.55,0,1)*1.6*(.35+.65*age); a*=1-(.30*sm)[...,None]*np.array((.8,.95,1.1))
    return a
def put(kind,key,a,w,h,**k):
    name=f'{kind}:{key}'; s='P' if kind.startswith('photo') or kind=='contact' else 'L'
    if name in lay: u=lay[name]['u']
    else: u=max([v['u'] for v in lay.values() if v['s']==s],default=1000)+1
    lay[name]={'s':s,'u':u,'w':round(w,2),'h':round(h,2),**k}; Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(f'{T}{s}.{u}.jpg',quality=92,subsampling=0)
def pil(a,fn):
    im=Image.fromarray((np.clip(a,0,1)*255).astype('uint8')); fn(ImageDraw.Draw(im,'RGBA')); return np.asarray(im).astype('float32')/255
PEN={2007:'ball_blue',2008:'marker',2009:'felt',2010:'ball_black',2011:'marker',2012:'marker_blue',2013:'pencil',2014:'felt',2015:'marker',2016:'ball_blue',2017:'gel',2018:'marker',2019:'marker_red',2020:'felt',2021:'marker_blue',2022:'gel',2023:'marker',2024:'ball_black',2025:'marker',2026:'marker'}
REM=['DOOR','DOOR + STREET','SAME CAR','NOTHING','NOBODY','NIGHT','NO SOUND','SNOW','RAIN','DOOR - WIDE','DUPE','KEEP','HEAT OUT','XMAS','SAME CAR AGAIN','W. SIDE','3 HRS OF DOOR','LENS FOGGED','M.B.','DELIVERY ?']
def hnd(y): r=np.random.default_rng(y); t=(y-2007)/19; return dict(slant=.05+.12*t+r.normal(0,.03),messy=.75+.75*t+r.uniform(-.1,.2),track=1.10+r.uniform(-.05,.08)),max(0,(2026-y)/19)**1.5
def fit(t,h,mx,track): w=hand.width(t,h,track); return h*min(1,mx/w)
def dates(r): m=int(r.integers(1,13)); d=int(r.integers(1,20)); return m,d,d+int(r.integers(2,9))
def spine(kind,y,v,w,h,px,style):
    """render script"""
    r=np.random.default_rng(y*97+v*13+len(kind)*1009); K,age=hnd(y); base=[(.93,.92,.88),(.95,.94,.92),(.90,.88,.80)][int(r.integers(3))]; a=paper(r,w,h,px,base,min(1,age*1.05+.04)); m,d0,d1=dates(r); pen=PEN[y] if v==0 or r.random()<.6 else PEN[int(np.clip(y+r.integers(-3,4),2007,2026))]
    if style=='printed':
        bar=[(150,40,34),(34,70,120),(60,60,64),(30,100,84),(180,120,30)][int(r.integers(5))]
        def fn(d):
            W,H=a.shape[1],a.shape[0]; d.rectangle((0,0,W,int(H*.13)),fill=(*bar,235)); d.rectangle((0,int(H*.155),W,int(H*.175)),fill=(*bar,200)); d.line((W*.27,H*.88,W*.98,H*.88),fill=(90,90,110,120),width=max(1,int(px*.12)))
            d.text((W*.012,H*.19),'DATE',font=F(SANS,1.5*px),fill=(80,80,90,210)); d.text((W*.30,H*.19),'TITLE',font=F(SANS,1.5*px),fill=(80,80,90,210)); d.text((W*.90,H*.19),'NO.',font=F(SANS,1.5*px),fill=(80,80,90,210))
        a=pil(a,fn)
    else:
        if r.random()<.5: a=pil(a,lambda d:d.line((0,a.shape[0]*.9,a.shape[1],a.shape[0]*.9),fill=(120,130,160,90),width=max(1,int(px*.12))))
    W,H=a.shape[1],a.shape[0]; top=.24 if style=='printed' else .10; hh=H*(1-top-.13); b=H*(.88 if style=='printed' else .85); K.update(tilt=r.normal(0,.006),fade=age*.75 if pen.startswith(('ball','marker_','felt')) else age*.35)
    ys=str(y) if v!=2 or r.random()<.5 else "'"+str(y)[2:]; sz=fit(ys,hh,W*.24,K['track']); py={'ball_blue':'marker_blue','ball_black':'marker','pencil':'felt','gel':'felt'}.get(pen,pen) if r.random()<.75 else pen; x=hand.draw(a,ys,W*.015+r.uniform(0,.02)*W,b-r.uniform(0,.06)*H,sz,py,px,r,**K)
    ds=[f'{m}/{d0} - {m}/{d1}',f'{calendar.month_abbr[m].upper()} {d0}-{d1}',f'{m}/{d0}/{str(y)[2:]}'][int(r.integers(3))]; p2=pen if r.random()<.7 else 'ball_black'; s2=fit(ds,hh*.70,W*.30,K['track']); x=hand.draw(a,ds,max(x+W*.03,W*.29),b,s2,p2,px,r,**K)
    ok=[q for q in REM if not(q=='SNOW' and m not in(1,2,3,12)) and not(q=='XMAS' and m!=12) and not(q=='HEAT OUT' and 3<m<11)]; rm=ok[int(r.integers(len(ok)))]; s3=fit(rm,hh*.55,W*.97-(x+W*.04),K['track'])
    xe=x
    if s3>.8*px: xe=hand.draw(a,rm,x+W*.04,b-r.uniform(0,.12)*H,s3,p2,px,r,**K)
    if r.random()<.35 and xe<W*.88: hand.draw(a,'#'+str(int(r.integers(2,60))),W*.90,b-hh*.1,hh*.35,'marker_red',px,r,**K)
    put(kind,f'{y}{"abc"[v]}',a,w,h,y=y)
def labels():
    for y in range(2007,2020):
        for v in range(3): spine('vhs',y,v,148,18.6,10,'printed' if (y+v)%3 else 'plain')
    for y in range(2007,2014):
        for v in range(3): spine('cas',y,v,101,12.4,11,'printed' if (y+v)%2 else 'plain')
    for y in range(2007,2012): spine('mic',y,0,48,8.6,16,'plain')
    for y in range(2008,2018):
        for v in range(3): spine('dv',y,v,58,14.2,13,'printed' if (y+v)%2 else 'plain')
    for y in range(2010,2023):
        for v in range(3): spine('dvd',y,v,178,11.6,8,'plain')
    for y in range(2014,2027):
        for v in range(3): spine('hdd',y,v,92,20,11,'plain')

    for i,(a0,a1,l2,pen) in enumerate(((2007,2008,'NEG. + CONTACTS','marker'),(2009,2010,'LOGS  M.B.','marker'),(2011,2013,'PHOTOS - DOOR','felt'),(2014,2015,'RECEIPTS','marker_blue'),(2016,2018,'PLATES A-M','marker'),(2019,2021,'LOGS / GAS / FOOD','gel'),(2022,2024,'PHOTOS','marker'),(2025,2026,'OPEN','marker_red'))):
        r=np.random.default_rng(500+i); K,age=hnd(a0); w,h,px=86,54,9; a=paper(r,w,h,px,(.93,.91,.85),age); W,H=a.shape[1],a.shape[0]
        def fn(d): d.rectangle((2*px,2*px,W-2*px,H-2*px),outline=(150,40,34,220) if i%2 else (40,60,110,220),width=int(.7*px)); [d.line((5*px,yy*px,W-5*px,yy*px),fill=(110,110,130,130),width=2) for yy in(27,38,48)]
        a=pil(a,fn); K.update(fade=age*.4,tilt=r.normal(0,.01)); s=f'{a0}-{str(a1)[2:]}'; hand.draw(a,s,6*px,25*px,fit(s,15*px,74*px,K['track']),pen,px,r,**K); hand.draw(a,l2,7*px,37*px,fit(l2,7.5*px,72*px,K['track']),pen,px,r,**K); hand.draw(a,f'BOX {i+3}',7*px,47.4*px,5.5*px,'ball_black',px,r,**K); put('box',i,a,w,h,y=a0)

    N=[('WHO PAYS|THE HEAT ?','ball_blue',(.96,.86,.36)),('SAME CAR|3RD TIME','felt',(.96,.86,.36)),('0340|LIGHT ON|0344 OFF','ball_black',(.95,.62,.55)),('M.B.|NO.','marker',(.96,.86,.36)),('CALL|DENTIST','gel',(.62,.82,.60)),('NOT A|FRONT DOOR ?','pencil',(.96,.86,.36)),('19 YRS','marker_red',(.96,.86,.40)),('ASK FOR|MORE TAPE','ball_blue',(.60,.76,.88)),("HOW MANY|CHAIRS ?",'marker',(.96,.86,.36)),('NOTHING|AGAIN','ball_black',(.95,.62,.55))]
    for i,(t,pen,c) in enumerate(N):
        r=np.random.default_rng(700+i); y=2008+i*2; K,age=hnd(y); w,h,px=76,76,7; a=paper(r,w,h,px,c,age*.55,.6); ln=t.split('|'); hh=min(15*px,56*px/len(ln)*.62); K.update(fade=age*.6,tilt=r.normal(.03,.03))
        for k,s in enumerate(ln): hand.draw(a,s,(6+r.uniform(0,4))*px,(26+k*50/len(ln))*px,fit(s,hh,62*px,K['track']),pen,px,r,**K)
        put('note',i,a,w,h,y=y)

    for i,y in enumerate((2007,2009,2011,2013,2015,2017,2019,2021,2023,2025,2026)):
        r=np.random.default_rng(800+i); K,age=hnd(y); w,h,px=96,24,10; a=paper(r,w,h,px,(.86,.77,.56),age*.8,.3); a*=(1-.05*np.clip(nz(r,a.shape[0],a.shape[1],1.1*px,2)-.5,0,1)*4)[...,None]
        K.update(fade=age*.3,tilt=r.normal(0,.02)); hand.draw(a,str(y),r.uniform(10,20)*px,20.5*px,16*px,'marker',px,r,**K); put('year',y,a,w,h,y=y)

    r=np.random.default_rng(1224); w,h,px=104,72,10; a=paper(r,w,h,px,(.95,.94,.90),.10)
    a=pil(a,lambda d:[d.line((0,yy*px,w*px,yy*px),fill=(120,150,190,110),width=2) for yy in range(14,72,8)]+[d.line((9*px,0,9*px,h*px),fill=(200,90,90,120),width=2)]); K,_=hnd(2026); K.update(messy=1.0)
    s='CONFISCATED'; hand.draw(a,s,6*px,36*px,fit(s,20*px,92*px,1.1),'marker',px,r,slant=.08,messy=1.0,track=1.1,tilt=.012); a=pil(a,lambda d:d.line([(6*px+i*9*px,(41-.5*i*.2+(i%2)*.4)*px) for i in range(11)],fill=(12,11,14,235),width=int(1.2*px))); hand.draw(a,'12/24',12*px,58*px,9*px,'ball_black',px,r,slant=.12); hand.draw(a,'1',94*px,66*px,1,'pencil',px,r); put('conf',0,a,w,h)

    for y,m,last in((2026,12,23),(2011,12,31)):
        r=np.random.default_rng(y); w,h,px=210,170,6.2; a=paper(r,w,h,px,(.95,.945,.93),.12 if y==2026 else .8); W,H=a.shape[1],a.shape[0]; cw,ch=28,21; x0,y0=7,34; wk=calendar.Calendar(6).monthdayscalendar(y,m)
        def fn(d):
            d.text((8*px,5*px),calendar.month_name[m].upper(),font=F(SANSB,13*px),fill=(150,28,26,240)); d.text((166*px,7*px),str(y),font=F(SANSB,11*px),fill=(40,40,44,240))
            for c in range(7): d.text(((x0+c*cw+9)*px,26*px),'SMTWTFS'[c],font=F(SANSB,5*px),fill=(60,60,66,230))
            for i,wk_ in enumerate(wk):
                for c,dd in enumerate(wk_):
                    X,Y=(x0+c*cw)*px,(y0+i*ch*(6/6 if len(wk)<6 else .95))*px; d.rectangle((X,Y,X+cw*px,Y+ch*px),outline=(70,70,80,190),width=2)
                    if dd: d.text((X+1.5*px,Y+.8*px),str(dd),font=F(SANSB,7*px),fill=(150,28,26,235) if c==0 or dd==25 else (40,40,46,235))
        a=pil(a,fn)
        for i,wk_ in enumerate(wk):
            for c,dd in enumerate(wk_):
                if dd and dd<=last:
                    X,Y=(x0+c*cw+7)*px,(y0+i*ch+18)*px; hand.draw(a,'X' if r.random()<.8 else '/',X+r.normal(0,1.5)*px,Y,14*px,'marker_red' if y==2026 else 'ball_blue',px,r,slant=.05,messy=1.6,wide=1.25,fade=0 if y==2026 else .5)
                if dd==24 and y==2026: hand.draw(a,'XMAS EVE',(x0+c*cw+2.5)*px,(y0+i*ch+17)*px,3.6*px,'ball_blue',px,r);
        put('cal',y,a,w,h,y=y)

    for i,(bg,c1,c2,c3) in enumerate((((.09,.09,.10),(200,60,40),(225,140,40),(235,205,90)),((.86,.85,.82),(40,60,130),(70,120,180),(150,190,215)),((.42,.06,.06),(230,225,215),(40,40,44),(190,160,90)))):
        r=np.random.default_rng(900+i); w,h,px=191,27,6; a=paper(r,w,h,px,bg,.15,.2)
        def fn(d):
            for k,c in enumerate((c1,c2,c3)): d.rectangle((0,(3.5+k*2.3)*px,w*px,(5.1+k*2.3)*px),fill=(*c,235))
            t=(235,232,225,235) if i!=1 else (30,34,60,235); d.text((8*px,12.6*px),'T-120',font=F(SANSB,9*px),fill=t); d.text((150*px,15*px),'HIGH GRADE',font=F(SANSB,4.6*px),fill=t); d.text((150*px,20.4*px),'VIDEO CASSETTE',font=F(SANS,2.8*px),fill=t)
        a=pil(a,fn); W,H=a.shape[1],a.shape[0]; wr=np.clip(nz(r,H,W,3*px,4)-.60,0,1)*3; a=a*(1-wr[...,None]*.8)+np.array((.62,.57,.50))*wr[...,None]*.8; put('sleeve',i,a,w,h)
if __name__=='__main__':
    np.seterr(all='ignore'); w=sys.argv[1] if len(sys.argv)>1 else 'labels'
    if w=='labels': labels()
    else: import make_photos; make_photos.run(put,nz)
    json.dump(lay,open(LF,'w'),indent=0); print(len(lay),sum(os.path.getsize(T+f) for f in os.listdir(T))/1e6,'MB')
