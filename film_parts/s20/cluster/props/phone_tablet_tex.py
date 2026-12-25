"""render script"""
import sys,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); ONLY=sys.argv[2:]
F='/usr/share/fonts/opentype/inter/'
def font(n,px): return ImageFont.truetype(F+n+'.otf',max(1,int(round(px))))
CLOCK='4:21'
class C:
    """render script"""
    def __init__(s,w,h,k,bg): s.w,s.h,s.k=w,h,k; s.im=bg if isinstance(bg,Image.Image) else Image.new('RGB',(round(w*k),round(h*k)),bg); s.d=ImageDraw.Draw(s.im,'RGBA')
    def P(s,p): return [(x*s.k,y*s.k) for x,y in p]
    def rr(s,x0,y0,x1,y1,r,fill=None,line=None,lw=0):
        if fill and len(fill)>3 and fill[3]<255:
            X0,Y0,X1,Y1=[round(v*s.k) for v in (x0,y0,x1,y1)]; m=Image.new('L',(2*(X1-X0),2*(Y1-Y0)),0); ImageDraw.Draw(m).rounded_rectangle([0,0,m.width-1,m.height-1],2*r*s.k,fill=fill[3]); m=m.resize((X1-X0,Y1-Y0),Image.LANCZOS); s.im.paste(Image.new('RGB',m.size,fill[:3]),(X0,Y0),m); s.d=ImageDraw.Draw(s.im,'RGBA'); fill=None
            if not line: return
        s.d.rounded_rectangle([x0*s.k,y0*s.k,x1*s.k,y1*s.k],r*s.k,fill=fill,outline=line,width=max(1,round(lw*s.k)) if line else 0)
    def ci(s,x,y,r,fill=None,line=None,lw=0): s.d.ellipse([(x-r)*s.k,(y-r)*s.k,(x+r)*s.k,(y+r)*s.k],fill=fill,outline=line,width=max(1,round(lw*s.k)) if line else 0)
    def po(s,p,fill): s.d.polygon(s.P(p),fill=fill)
    def li(s,p,fill,lw):
        q=s.P(p); s.d.line(q,fill=fill,width=max(1,round(lw*s.k)),joint='curve')
        if len(fill)<4 or fill[3]==255:
            for x,y in (q[0],q[-1]): r=lw*s.k/2; s.d.ellipse([x-r,y-r,x+r,y+r],fill=fill)
    def arc(s,x,y,r,a,b,fill,lw): s.li([(x+r*math.cos(math.radians(a+(b-a)*i/40)),y+r*math.sin(math.radians(a+(b-a)*i/40))) for i in range(41)],fill,lw)
    def tx(s,x,y,t,fn,size,fill,anchor='lm',rot=0,sp=0,halo=None):
        f=font(fn,size*s.k)
        if not rot and not sp and not halo: s.d.text((x*s.k,y*s.k),t,font=f,fill=fill,anchor=anchor); return
        wd=[f.getlength(c)+sp*s.k for c in t]; W=sum(wd); H=size*s.k*1.6; pad=int(size*s.k); L=Image.new('L',(int(W+2*pad),int(H+2*pad)),0); e=ImageDraw.Draw(L); q=pad
        for c,w_ in zip(t,wd): e.text((q,L.height/2),c,font=f,fill=255,anchor='lm'); q+=w_
        lay=[(L,fill)]
        if halo: lay.insert(0,(L.filter(ImageFilter.MaxFilter(2*int(size*s.k*.09)+1)).filter(ImageFilter.GaussianBlur(size*s.k*.05)),halo))
        for m,c in lay:
            m=m.rotate(rot,expand=True,resample=Image.BICUBIC); a=c[3]/255 if len(c)>3 else 1; m=m.point(lambda v:int(v*a)); X=x*s.k-(m.width/2 if anchor[0]=='m' else pad); s.im.paste(Image.new('RGB',m.size,c[:3]),(int(X),int(y*s.k-m.height/2)),m)
        s.d=ImageDraw.Draw(s.im,'RGBA')
def save(im,n,q=93): im.save(f'{OUT}/{n}.jpg',quality=q,subsampling=0); print(n,im.size,os.path.getsize(f'{OUT}/{n}.jpg')//1024,'KB')
def noise(h,w,cell,seed,oct=4,g=.5):
    r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); a=1.;t=0
    for i in range(oct):
        c=max(1.5,cell/2**i); n=r.random((int(h/c)+3,int(w/c)+3),dtype=np.float32); o+=a*np.asarray(Image.fromarray(n).resize((w,h),Image.BICUBIC)); t+=a; a*=g
    return o/t
def bar_status(c,x0,x1,y,s=1.,col=(235,240,240)):
    c.tx(x0,y,CLOCK,'Inter-SemiBold',2.9*s,col)
    b=x1-5.2*s; c.rr(b,y-1.15*s,b+4.5*s,y+1.15*s,.7*s,line=(*col,150),lw=.18*s); c.rr(b+.38*s,y-.78*s,b+.38*s+3.74*s*.38,y+.78*s,.4*s,fill=col); c.rr(b+4.75*s,y-.4*s,b+5.05*s,y+.4*s,.15*s,fill=(*col,150))
    w=b-3.*s
    for i,r in enumerate((.55,1.3,2.05)):
        if i==0: c.ci(w,y+.85*s,.33*s,fill=col)
        else: c.arc(w,y+.95*s,r*s,-135,-45,col,.38*s)
    g=w-5.6*s
    for i in range(4): c.rr(g+i*.82*s,y+1.05*s-(.65+.5*i)*s,g+i*.82*s+.52*s,y+1.05*s,.14*s,fill=col if i<3 else (*col,80))

PW,PH=65.0,140.6
TIMER=dict(x0=6.9,yc=45.2,cw=4.55,ch=9.1,gap=2.1)
def handset(c,x,y,s,col):
    k=c.k*2; n=int(14*s*k); g=np.mgrid[0:n,0:n].astype(np.float32)/k/s-7; Y,X=g; Y=Y-3.6
    r=np.hypot(X,Y); an=np.degrees(np.arctan2(X,-Y)); arc=np.abs(r-5.0)-(.78+.25*(np.abs(an)/45)**2); arc=np.where(np.abs(an)<47,arc,9.)
    d=arc
    for q in (-1,1):
        t_=math.radians(q*47); cx,cy=4.62*math.sin(t_),-4.62*math.cos(t_); u=(X-cx)*math.sin(t_)-(Y-cy)*math.cos(t_); v=(X-cx)*math.cos(t_)+(Y-cy)*math.sin(t_); pad=np.hypot(np.maximum(np.abs(u)-(1.42-.55),0),np.maximum(np.abs(v)-(1.35-.55),0))-.55
        h=np.clip(.5+.5*(pad-d)/.7,0,1); d=pad*(1-h)+d*h-.7*h*(1-h)
    m=Image.fromarray((np.clip(.5-d*s*k,0,1)*255).astype(np.uint8)).resize((n//2,n//2),Image.LANCZOS); c.im.paste(Image.new('RGB',m.size,col),(int(x*c.k-n/4),int((y-.4)*c.k-n/4)),m); c.d=ImageDraw.Draw(c.im,'RGBA')
def phone_ui():
    k=25.6; w,h=round(PW*k),round(PH*k); y,x=np.mgrid[0:h,0:w].astype(np.float32); x/=w; y/=h
    a=np.array((7,13,17),np.float32); b=np.array((12,40,42),np.float32); e=np.array((28,82,66),np.float32)
    t=np.clip(1.15-y*1.25,0,1)[...,None]**1.4; g=np.exp(-(((x-.12)/.75)**2+((y-.22)/.24)**2))[...,None]; g2=np.exp(-(((x-1.)/.6)**2+((y-.62)/.22)**2))[...,None]
    im=a+(b-a)*t+e*g*.62+np.array((10,20,46),np.float32)*g2; im+=np.random.default_rng(1).random((h,w,1))*1.6-.8
    c=C(PW,PH,k,Image.fromarray(np.clip(im,0,255).astype(np.uint8)))
    W=(240,246,244); bar_status(c,6.2,PW-5.2,5.3)

    c.ci(8.,24.6,1.0,fill=(84,226,120)); c.tx(10.6,24.6,'On speaker','Inter-Medium',3.35,(168,205,196))
    c.tx(6.2,34.2,'Wilson','InterDisplay-SemiBold',12.6,W)
    T=TIMER; cx=T['x0']+2*T['cw']+T['gap']/2
    for dy in (-1.25,1.35): c.rr(cx-.42,T['yc']+dy-.42,cx+.42,T['yc']+dy+.42,.42,fill=(205,224,218))

    s=16.6; g=(PW-2*6.2-3*s)/2; ty=88.2
    for i,(n,on) in enumerate((('Mute',0),('Keypad',0),('Speaker',1))):
        x0=6.2+i*(s+g); xc=x0+s/2; yc=ty+s/2
        if on:
            gl=Image.new('L',c.im.size,0); ImageDraw.Draw(gl).rounded_rectangle([(x0-.5)*k,(ty-.5)*k,(x0+s+.5)*k,(ty+s+.5)*k],5*k,fill=120); gl=gl.filter(ImageFilter.GaussianBlur(2.6*k)); c.im.paste(Image.new('RGB',c.im.size,(120,220,170)),(0,0),gl.point(lambda v:int(v*.55))); c.d=ImageDraw.Draw(c.im,'RGBA')
        c.rr(x0,ty,x0+s,ty+s,4.6,fill=(236,248,241) if on else (255,255,255,30)); col=(10,46,36) if on else (222,234,231)
        if n=='Mute':
            c.rr(xc-1.35,yc-4.1,xc+1.35,yc+1.2,1.35,fill=col); c.arc(xc,yc-.1,2.75,8,172,col,.55); c.li([(xc,yc+2.7),(xc,yc+4.)],col,.55); c.li([(xc-1.5,yc+4.1),(xc+1.5,yc+4.1)],col,.55)
        if n=='Keypad':
            for a_ in range(3):
                for b_ in range(3): c.ci(xc+(a_-1)*2.7,yc+(b_-1)*2.7,.82,fill=col)
        if n=='Speaker':
            c.po([(xc-3.9,yc-1.25),(xc-2.3,yc-1.25),(xc-.2,yc-3.2),(xc-.2,yc+3.2),(xc-2.3,yc+1.25),(xc-3.9,yc+1.25)],col); c.li([(xc-3.9,yc-1.25),(xc-2.3,yc-1.25),(xc-.2,yc-3.2),(xc-.2,yc+3.2),(xc-2.3,yc+1.25),(xc-3.9,yc+1.25),(xc-3.9,yc-1.25)],col,.5)
            for r in (1.7,3.2,4.7): c.arc(xc-.2,yc,r,-42,42,col,.62)
        c.tx(xc,ty+s+3.1,n,'Inter-Medium',2.75,(236,248,241) if on else (170,192,188),'mm')
    c.rr(6.2,115.2,PW-6.2,128.6,6.7,fill=(224,49,52)); handset(c,PW/2,121.4,1.05,(255,244,242))
    c.rr(PW/2-10.5,136.,PW/2+10.5,136.75,.37,fill=(225,235,232,190)); save(c.im,'phone_ui',94)
def digits():
    cw,ch=TIMER['cw'],TIMER['ch']; k=56; W=round(cw*k); H=round(ch*k); im=Image.new('L',(W*10,H),0); d=ImageDraw.Draw(im); f=font('InterDisplay-Medium',7.4*k)
    for i in range(10): d.text((W*i+W/2,H/2+.05*k),str(i),font=f,fill=255,anchor='mm') if 0 else d.text((W*i+W/2,H*.82),str(i),font=f,fill=255,anchor='ms')
    save(im,'digits',95)

TW,TH=232.6,162.2
BOX=(96.,51.5,136.,77.9)
def salon_label():
    pass
def map_ui():
    k=17.6; w,h=round(TW*k),round(TH*k); LAND=(35,41,48); BL=(46,53,61); BD=(57,65,74); RD=(92,102,113); RD2=(112,122,132); LB=(176,187,196)
    c=C(TW,TH,k,LAND); rng=np.random.default_rng(7); Y1,Y2=79.,96.
    xs=lambda x,s: (lambda y:x+s*(y-87.5))
    av=[(xs(-26,.10),7.5),(xs(33,.085),7.2),(xs(84,.06),6.2),(xs(151,-.05),6.2),(xs(204,-.33),11.),(xs(262,-.3),8)]
    st=[(-34,-26),(-1.5,5.),(33.5,40.),(Y1,Y2),(124.5,131.),(158.,166.)]
    names=['E 152 St','E 151 St','E 150 St','','E 148 St','E 147 St']
    blocks=[]
    for (a,wa),(b,wb) in zip(av,av[1:]):
        for (s0,s1),(t0,t1) in zip(st,st[1:]):
            y0,y1=s1,t0; q=lambda y,l,a=a,b=b,wa=wa,wb=wb:(a(y)+wa/2) if l else (b(y)-wb/2)
            blocks.append((q,y0,y1))

    c.d.rectangle([0,0,w,h],fill=RD); c.d.rectangle([0,Y1*k,w,Y2*k],fill=RD2)
    a4,w4=av[4]; c.po([(a4(-5)-w4/2,-5),(a4(-5)+w4/2,-5),(a4(170)+w4/2,170),(a4(170)-w4/2,170)],RD2)
    def rpoly(p,r,fill):
        m=Image.new('L',(w//2,h//2),0); ImageDraw.Draw(m).polygon([(x*k/2,y*k/2) for x,y in p],fill=255); m=m.filter(ImageFilter.GaussianBlur(r*k/2)).point(lambda v:max(0,min(255,int((v-118)*12)))).resize((w,h),Image.BICUBIC); c.im.paste(Image.new('RGB',(w,h),fill),(0,0),m); c.d=ImageDraw.Draw(c.im,'RGBA'); return m
    park=(1,3)
    for n,(q,y0,y1) in enumerate(blocks):
        i,j=n//5,n%5; P=[(q(y0,1),y0),(q(y0,0),y0),(q(y1,0),y1),(q(y1,1),y1)]
        if (i,j)==park:
            c.po(P,(34,66,50)); c.li([(q(y1,1)+2,y1-1.5),(q(y0+14,1)+16,y0+13),(q(y0,0)-2,y0+1.5)],(58,92,70),1.1); c.li([(q(y0,1)+2,y0+1.5),(q(y0+14,1)+16,y0+13),(q(y1,0)-2,y1-2)],(58,92,70),1.1)
            for _ in range(46): f=rng.random(); y=y0+3+rng.random()*(y1-y0-6); c.ci(q(y,1)+3+f*(q(y,0)-q(y,1)-6),y,.7+rng.random()*.9,fill=(42,82,60,200))
            continue
        c.po(P,BL)

        ym=(y0+y1)/2
        for row,(r0,r1) in enumerate(((y0+1.1,ym-2.2-rng.random()*2),(ym+2.+rng.random()*2,y1-1.1))):
            x=q((r0+r1)/2,1)+1.3; xe=q((r0+r1)/2,0)-1.3
            while x<xe-3:
                l=min(xe-x,4.2+rng.random()*(16 if rng.random()<.25 else 6));
                if xe-x-l<3: l=xe-x
                f0,f1=(r0,r1-rng.random()*4.5) if row==0 else (r0+rng.random()*4.5,r1); sk=lambda yy:q(yy,1)-q((r0+r1)/2,1)
                if rng.random()>.07:
                    if not (x+l>BOX[0]-1 and x<BOX[2]+1 and f1>BOX[1]-1 and f0<BOX[3]+1):
                        p=[(x+sk(f0),f0),(x+l-.55+sk(f0),f0),(x+l-.55+sk(f1),f1),(x+sk(f1),f1)]
                        if rng.random()<.3 and l>6: m=x+l*.55; yb=f0+(f1-f0)*.55; p=[(x,f0),(x+l-.55,f0),(x+l-.55,f1),(m,f1),(m,yb),(x,yb)] if row==0 else [(x,yb),(m,yb),(m,f0),(x+l-.55,f0),(x+l-.55,f1),(x,f1)]
                        v=int(rng.integers(-3,5)); c.po(p,tuple(u+v for u in BD))
                x+=l

    for x0,x1,yy in ((88.6,95.2,57.),(136.8,144.2,54.)): c.po([(x0,yy),(x1,yy),(x1,77.9),(x0,77.9)],BD)

    for x in np.arange(-2,TW,5.2):
        if all(abs(x+1.3-a(87.5))>wa/2+4 for a,wa in av): c.d.rectangle([x*k,87.3*k,(x+2.6)*k,87.62*k],fill=(160,150,108))
    for a,wa in av[1:5]:
        for yy in (Y1-3.1,Y2+.9):
            for i in range(int(wa/1.05)): x=a(yy+1)-wa/2+.35+i*1.05; c.d.rectangle([x*k,yy*k,(x+.5)*k,(yy+2.2)*k],fill=(150,160,170,150))

    hl=(40,46,54,190)
    for x in (52.,176.): c.tx(x,83.4,'E 149 St','Inter-SemiBold',5.0,(226,233,238),'mm',sp=.12,rot=.01,halo=(70,79,89,200))
    for n,(s0,s1) in zip(names,st):
        if n and 0<s0<150:
            for x in (62.,122.,) if n!='E 148 St' else (118.,): c.tx(x,(s0+s1)/2+.1,n,'Inter-Medium',3.5,LB,'mm',rot=.01,halo=hl)
    for (a,wa),n,y in ((av[1],'Morris Av',108),(av[2],'Courtlandt Av',22),(av[3],'Melrose Av',110),(av[4],'3 Av',57),(av[1],'Morris Av',22),(av[4],'3 Av',138)): c.tx(a(y),y,n,'Inter-Medium',3.5,LB,'mm',rot=-90-math.degrees(math.atan(a(1)-a(0)))*-1 if 0 else 90+math.degrees(math.atan(a(1)-a(0))),halo=hl)

    for x,y,n in ((168.,64.,'Laundromat'),(8.,104.,'Bakery'),(110.,112.,'Pharmacy'),(214.,112.,'Parking'),(5.,63.,'School')):
        c.ci(x,y,1.75,fill=(120,132,146)); c.ci(x,y,.65,fill=(30,36,42)); c.tx(x+2.9,y+.1,n,'Inter-Medium',2.9,(150,161,171),halo=hl,rot=.01)
    c.tx(39.,111.,'','Inter-Medium',3,(1,1,1))

    x0,y0,x1,y1=BOX; gl=Image.new('L',(w//4,h//4),0); ImageDraw.Draw(gl).rectangle([v*k/4 for v in BOX],fill=150); gl=gl.filter(ImageFilter.GaussianBlur(3.*k/4)).resize((w,h),Image.BICUBIC); c.im.paste(Image.new('RGB',(w,h),(214,84,132)),(0,0),gl.point(lambda v:int(v*.5))); c.d=ImageDraw.Draw(c.im,'RGBA')
    c.rr(x0,y0,x1,y1,1.1,fill=(98,40,66),line=(246,140,178),lw=.62)
    xd=(x0+x1)/2-9.; c.d.rectangle([(xd-3.4)*k,(y1-.75)*k,(xd+3.4)*k,(y1+.2)*k],fill=(98,40,66))
    c.tx((x0+x1)/2,y0+6.4,'Nail Salon','Inter-SemiBold',5.6,(255,226,236),'mm')

    bar_status(c,7,TW-6,5.2,1.05)
    c.rr(7,136.5,84,155.5,4.4,fill=(20,24,29,238),line=(255,255,255,22),lw=.15); c.ci(17,146,5.6,fill=(48,140,72)); c.tx(17,146.1,'W','Inter-SemiBold',6.,(236,255,240),'mm'); c.tx(26.,142.8,'Wilson','Inter-SemiBold',4.9,(238,243,246)); c.ci(27.1,149.6,.95,fill=(84,226,120)); c.tx(29.3,149.6,'Live · E 149 St','Inter-Medium',3.35,(156,170,180))
    x=TW-18; c.rr(x,118,x+11,140.6,3.2,fill=(20,24,29,238),line=(255,255,255,22),lw=.15); c.d.rectangle([(x+1.8)*k,129.2*k,(x+9.2)*k,129.35*k],fill=(255,255,255,40))
    for yy in (123.6,135.): c.li([(x+3.4,yy),(x+7.6,yy)],(205,214,221),.55)
    c.li([(x+5.5,121.5),(x+5.5,125.7)],(205,214,221),.55); c.ci(x+5.5,149.8,5.5,fill=(20,24,29,238),line=(255,255,255,22),lw=.15); c.po([(x+5.5,145.9),(x+7.9,152.8),(x+5.5,151.3),(x+3.1,152.8)],(205,214,221))
    c.rr(TW/2-17,TH-3.,TW/2+17,TH-2.25,.37,fill=(225,235,232,170));
    a=np.asarray(c.im).astype(np.float32); a+=np.random.default_rng(3).random(a.shape[:2])[...,None]*1.6-.8; save(Image.fromarray(np.clip(a,0,255).astype(np.uint8)),'map_ui',94)
LABEL=(26.,7.6)
def label():
    k=40; W,H=LABEL; im=Image.new('L',(round(W*k),round(H*k)),0); d=ImageDraw.Draw(im); d.text((.9*k,H*k/2),'Wilson',font=font('Inter-Bold',5.5*k),fill=255,anchor='lm'); g=im.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(9)); save(Image.merge('RGB',(im,g,im)),'label',95)

def finger(n,seed,ang,press,mm=15.):
    """render script"""
    r=np.random.default_rng(seed); y,x=np.mgrid[-1:1:n*1j,-1:1:n*1j].astype(np.float32); ca,sa=math.cos(ang),math.sin(ang); u=(x*ca+y*sa)/.70; v=-x*sa+y*ca
    e=np.sqrt(u*u+v*v); wv=noise(n,n,n/3.2,seed+1,3)-.5; core=(r.normal(0,.1),r.normal(.1,.1)); du,dv=u-core[0],v-core[1]
    kind=r.integers(3); q=np.sqrt(du*du+(dv*.8)**2) if kind==0 else np.sqrt(du*du*1.4+np.clip(dv+.2,0,9)**2*.55+.02)+.25*np.abs(du)*(kind-1)
    rid=.5+.5*np.sin((q+wv*.30)*mm*5.6*r.uniform(.92,1.08))+(noise(n,n,n/60,seed+5,2)-.5)*1.1; rid=np.clip((rid-.36)*2.,0,1)
    m=np.clip((1.-e+(noise(n,n,n/5,seed+2,4)-.5)*.75)*3.2,0,1)*np.clip((1-np.maximum(np.abs(x),np.abs(y)))*6,0,1); blot=np.clip((noise(n,n,n/6,seed+3,6,.62)-.36)*4.,0,1)
    return m*(rid*(.12+.88*blot)+.20*blot)*press
def hands(name,W,H,wmm,hmm,prints,swipes,seed,palms=()):
    r=np.random.default_rng(seed); g=np.zeros((H,W),np.float32); k=W/wmm; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); xx/=k; yy/=k
    n1=noise(H,W,14*k,seed,5); g+=np.clip(n1-.40,0,1)*.55

    ang=r.uniform(-.5,.5)
    for a,s in ((ang,.16),(ang+.22,.10)):
        u=xx*math.cos(a)+yy*math.sin(a); v=-xx*math.sin(a)+yy*math.cos(a); ln=r.random(4096).astype(np.float32); ln=np.convolve(ln,np.hanning(7)/3,'same'); st=np.interp(v+1.2*np.sin(u/37),np.linspace(-hmm-wmm,hmm+wmm,4096),ln); g+=s*np.clip(st-.45,0,1)*3*np.clip((noise(H,W,30*k,seed+9,3)-.42)*5,0,1)
    for (x0,y0,x1,y1,wd,st) in swipes:
        L=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/L,(y1-y0)/L; u=(xx-x0)*ux+(yy-y0)*uy; bow=r.uniform(-.09,.09)*L; v=-(xx-x0)*uy+(yy-y0)*ux-bow*4*np.clip(u/L,0,1)*(1-np.clip(u/L,0,1))
        ln=np.convolve(r.random(512),np.ones(4)/4,'same'); cb=np.interp(v,np.linspace(-wd,wd,512),ln).astype(np.float32); m=np.clip((wd/2-np.abs(v))*.42+(n1-.5)*3.2,0,1)**1.4*np.clip((noise(H,W,7*k,seed+int(x0),4)-.3)*3.4,0,1)*np.clip(u/8,0,1)*np.clip((L-u)/L*1.7,0,1); g=np.maximum(g*(1-.5*m),m*st*np.clip(.25+1.5*(cb-.3),0,1.2))
    for i,(x,y,s,p) in enumerate(prints):
        n=int(s*k*1.25); f=finger(n,seed*100+i*7,r.uniform(-.7,.7),p,s); X,Y=int(x*k-n/2),int(y*k-n/2); x0,y0,x1,y1=max(X,0),max(Y,0),min(X+n,W),min(Y+n,H)
        if x1>x0 and y1>y0: a=f[y0-Y:y1-Y,x0-X:x1-X]; b=g[y0:y1,x0:x1]; g[y0:y1,x0:x1]=np.maximum(b*(1-.6*np.clip(a*2,0,1)),a+b*.25)
    for x,y,a,b,p in palms: e=((xx-x)/a)**2+((yy-y)/b)**2; g=np.maximum(g,p*np.clip((1.15-e)*2,0,1)*np.clip((noise(H,W,1.1*k,seed+31,4)-.38)*3.4,0,1)*np.clip((noise(H,W,9*k,seed+33,3)-.3)*3,0,1))

    D=Image.new('L',(W,H),0); d=ImageDraw.Draw(D); nd=int(wmm*hmm*.30)
    for i in range(nd):
        x,y=r.random()*W,r.random()*H
        if r.random()<.35:
            if r.random()<.5: x=(W-1)*(r.random()<.5)+r.normal(0,1.4*k)
            else: y=(H-1)*(r.random()<.5)+r.normal(0,1.4*k)
        s=np.exp(r.normal(-3.0,.55))*k; v=int(r.uniform(70,235)); d.polygon([(x+s*math.cos(t+r.random()*.5)*r.uniform(.5,1.1),y+s*math.sin(t+r.random()*.5)*r.uniform(.5,1.1)) for t in np.linspace(0,5.5,6)],fill=v)
    for i in range(int(nd*.02)):
        x,y,a=r.random()*W,r.random()*H,r.random()*6.3; p=[]; cu=r.normal(0,.25)
        for j in range(12): p.append((x,y)); a+=cu*.4+r.normal(0,.12); st=r.uniform(.08,.16)*k; x+=st*math.cos(a); y+=st*math.sin(a)
        d.line(p,fill=int(r.uniform(110,210)),width=max(1,int(.022*k)))
    D=D.filter(ImageFilter.GaussianBlur(.5)); dn=np.asarray(D).astype(np.float32)/255; fine=(r.random((H,W),dtype=np.float32)>.9988)*r.random((H,W),dtype=np.float32); dn=np.maximum(dn,np.asarray(Image.fromarray((fine*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))).astype(np.float32)/255*1.6)
    S_=Image.new('L',(W,H),0); d=ImageDraw.Draw(S_)
    for i in range(int(wmm*hmm*.012)):
        x,y,a,L=r.random()*W,r.random()*H,r.normal(.9,.7),r.exponential(6)*k; d.line([(x,y),(x+L/2*math.cos(a),y+L/2*math.sin(a)),(x+L*math.cos(a+.08),y+L*math.sin(a+.08))],fill=int(r.uniform(30,190)),width=1)
    a=np.stack([np.clip(g,0,1),np.clip(dn,0,1),np.asarray(S_).astype(np.float32)/255],-1); save(Image.fromarray((a*255).astype(np.uint8)),name,90)
def hands_phone():
    hands('phone_hands',1956,4100,69.,144.6,[(50,100,15,.75),(33,126,16,.8),(29,118,14,.5),(17,99,13,.42),(52,66,15,.55),(12,140,15,.6),(60,30,14,.45),(38,72,13,.33)],[(44,112,36,58,13,.55),(22,92,50,84,12,.38),(56,60,47,20,12,.42)],11,[(16,14,17,24,.42),(66,128,9,20,.4)])
def hands_tablet():
    hands('tablet_hands',4096,2943,248.5-3,176.4,[(124,92,16,.8),(118,99,15,.6),(131,86,14,.5),(150,70,15,.5),(98,104,16,.55),(228,130,15,.7),(231,141,15,.6),(64,60,15,.4),(8,96,18,.8),(10,78,17,.7),(238,60,18,.75),(180,120,15,.45),(40,140,15,.5),(139,118,14,.4)],[(120,110,152,64,14,.5),(170,96,112,88,13,.42),(90,60,70,118,14,.36),(200,58,150,52,13,.33)],23,[(20,150,26,18,.35),(226,20,24,16,.3)])
for f in (phone_ui,digits,map_ui,label,hands_phone,hands_tablet):
    if not ONLY or f.__name__ in ONLY: f()
