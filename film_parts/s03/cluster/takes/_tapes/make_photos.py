"""render script"""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import hand
FT=os.path.dirname(os.path.abspath(__file__))+'/../../fonts/'
FALL={'A3':'B1','A4':'A2','A5':'B4','A6':'B3','A7':'B4','A8':'A1'}
def src(k):
    if k in FALL and not os.path.exists('/tmp/q/out/_arc/%05d.jpg'%int(k[1:])): k=FALL[k]
    p=('/tmp/q/out/_arc/%05d.jpg' if k[0]=='A' else '/tmp/q/out/_tapes_src/%05d.jpg')%int(k[1:]);
    if not os.path.exists(p): return None
    im=Image.open(p).convert('RGB')
    if k=='B4':
        q=im.filter(ImageFilter.MaxFilter(27)).filter(ImageFilter.MinFilter(27)).filter(ImageFilter.GaussianBlur(2)); m=Image.new('L',im.size); ImageDraw.Draw(m).polygon([(205,346),(392,310),(500,216),(650,208),(630,235),(560,300),(440,362),(215,362)],fill=255); im=Image.composite(q,im,m.filter(ImageFilter.GaussianBlur(5)))
    return im
A=lambda im:np.asarray(im).astype('float32')/255
I=lambda a:Image.fromarray((np.clip(a,0,1)*255).astype('uint8'))
def crop(im,x0,y0,w,W,H):
    sw,sh=im.size; cw=w*sw; ch=cw*H/W
    if ch>sh*(1-y0): ch=sh*(1-y0); cw=ch*W/H
    x0=min(x0*sw,sw-cw); return im.crop((int(x0),int(y0*sh),int(x0+cw),int(y0*sh+ch))).resize((W,H),Image.LANCZOS)
def grade(a,s,r):
    g=a@np.array((.3,.59,.11),'float32'); g=g[...,None]; S=lambda v,k:(1-k)*v+k*(v*v*(3-2*v))
    a=np.clip(a,0,1)
    if s=='kodak': return S(np.clip(g*.10+a*.90,0,1)**.86,.6)*np.array((1.10,1.0,.80))+np.array((.03,.015,.0))
    if s=='summer': return S(np.clip((g*-.12+a*1.12)*1.18,0,1),.7)*np.array((1.06,1.02,.84))
    if s=='autumn': return S(np.clip(g*.2+a*.8,0,1)**.95,.5)*np.array((1.14,.95,.70))+np.array((.02,.01,0))
    if s=='spring': return S(np.clip(a*1.08,0,1),.4)*np.array((.96,1.05,.94))
    if s=='fade': return (g*.45+a*.55)*np.array((.72,.62,.52))+np.array((.24,.17,.13))
    if s=='magenta': return (g*.35+a*.65)*np.array((.98,.72,.82))+np.array((.13,.06,.09))
    if s=='cyan': return S(np.clip(g*.3+a*.7,0,1),.4)*np.array((.80,.97,1.06))+np.array((.01,.03,.05))
    if s=='digi': return S(np.clip(a*1.06,0,1),.8)*np.array((.96,1.0,1.07))
    if s=='bw': g=S(np.clip((g-.03)*1.25,0,1)**.92,.7); return np.repeat(g,3,2)*np.array((.95,.94,.90))+.03
    if s=='night': return np.clip(a*2.0,0,1)**.80*np.array((1.08,1.0,.86))+np.array((.03,.02,.035))
    if s=='nightd': return np.clip(a*1.7,0,1)**.85*np.array((.92,1.0,1.02))
    if s=='ir': g=np.clip(g*2.2,0,1)**.75; return np.repeat(g,3,2)*np.array((.86,.95,.88))+.02
    return a
def rows(a,r):
    H=a.shape[0]; b=np.ones((H,1,3),'float32')
    for _ in range(9): y=int(r.integers(0,H)); b[y:y+int(r.integers(1,4))]*=np.array((.80,.92,1.0)) if r.random()<.5 else 1.10
    return a*b*(1-.03*(np.arange(H)%5==0))[:,None,None]
def picture(k,c,s,fx,W,H,r,gr):
    im=src(k)
    if im is None: im=I(np.ones((800,1200,3))*.3)
    im=crop(im,*c,W,H).filter(ImageFilter.UnsharpMask(2,50,2)); a=A(im)
    if k[0]=='A' and k!='A6' and s not in('ir','night','nightd'): a=1-np.exp(-np.clip(a,0,1)**2.0*(4.2 if s in('summer','kodak','spring','digi') else 3.2)); a=np.clip(a,0,1)**.5
    a=grade(a,s,r); yy,xx=np.mgrid[-1:1:H*1j,-1:1:W*1j].astype('float32')
    if 'snow' in fx:
        q=Image.new('L',(W,H)); d=ImageDraw.Draw(q)
        for _ in range(260): x,y=r.uniform(0,W),r.uniform(0,H); q_=float(r.choice((1.1,1.6,2.4,4,8),p=(.4,.3,.2,.08,.02))); L=q_*r.uniform(1,2.6); d.ellipse((x-q_,y-L,x+q_,y+L),fill=int(230/q_**.6))
        a=a+(1-a)*A(q.filter(ImageFilter.GaussianBlur(.9)))[...,None]*.85
    if 'rain' in fx:
        dx=np.zeros((H,W),'float32'); q=Image.new('L',(W,H)); d=ImageDraw.Draw(q)
        for _ in range(70): x,y,q_=r.uniform(0,W),r.uniform(0,H),r.uniform(4,17); d.ellipse((x-q_,y-q_*1.3,x+q_,y+q_*1.3),fill=int(r.uniform(120,255)))
        h=A(q.filter(ImageFilter.GaussianBlur(2.2))); gy,gx=np.gradient(h); bl=A(I(a).filter(ImageFilter.GaussianBlur(3.5))); Y,X=np.mgrid[0:H,0:W]; X2=np.clip(X+gx*260,0,W-1).astype(int); Y2=np.clip(Y-gy*300,0,H-1).astype(int); a=bl*(1-h[...,None])+bl[Y2,X2]*h[...,None]*1.15+np.clip(-gy*3,0,.5)[...,None]*h[...,None]
    if 'edge' in fx:
        q=Image.new('L',(W,H),0); ImageDraw.Draw(q).polygon([(0,0),(W*.20,0),(W*.09,H),(0,H)],fill=245); m=A(q.filter(ImageFilter.GaussianBlur(W*.035)))[...,None]; a=a*(1-m)+.03*m
    if 'soft' in fx: a=A(I(a).filter(ImageFilter.GaussianBlur(2.6)))
    if 'shake' in fx: a=sum(np.roll(a,(j//3,j),(0,1)) for j in range(0,16,2))/8
    if 'leak' in fx: a=a+np.exp(-((xx-1.05)/.30)**2)[...,None]*np.array((.75,.28,.05))*(.7+.3*np.sin(yy*3))[...,None]
    n=np.stack([A(I(np.clip(r.normal(.5,.16,(H//2+1,W//2+1)),0,1)).resize((W,H),Image.BICUBIC))-.5 for _ in range(3)],2); n=n*.4+n.mean(2,keepdims=True)*.6; a=a+n*gr*4*(1.1-np.clip(a,0,1)); return a*(1-.26*(xx**2+yy**2)/2)[...,None]
def stamp(a,t,kind,px):
    H,W=a.shape[:2]; q=Image.new('L',(W,H)); f=ImageFont.truetype(FT+'FilmSans.ttf' if kind=='osd' else FT+'NotoSansSC-Bold.otf',int(4.4*px)); d=ImageDraw.Draw(q)
    if kind=='osd': d.text((3*px,2*px),t,font=f,fill=235); return a*(1-A(q)[...,None])+A(q)[...,None]*.92
    b=d.textbbox((0,0),t,font=f); d.text((W-b[2]-5*px,H-b[3]-4*px),t,font=f,fill=255); g=A(q.filter(ImageFilter.GaussianBlur(px*.5)))[...,None]; k=A(q.filter(ImageFilter.GaussianBlur(.18*px)))[...,None]; return 1-(1-np.clip(a,0,1))*(1-k*np.array((1.0,.42,.08)))*(1-.45*g*np.array((1.0,.25,.03)))

P=[('A1',(.10,.02,.72),'kodak','',2007,"5 14 '07",'print'),('A2',(.10,.0,.88),'fade','',2008,"7 22 '08",'print'),('A3',(.0,.0,.88),'bw','rain',2009,'','border'),('A4',(.05,.0,.88),'magenta','',2010,"3  5 '10",'print'),
 ('A5',(.0,.0,.88),'fade','leak',2007,"2 11 '07",'border'),('A1',(.28,.10,.45),'summer','',2012,"6 18 '12",'print'),('A6',(.05,.0,.88),'night','edge',2013,"12 24 '13",'print'),('A7',(.06,.0,.88),'magenta','edge',2009,"4  9 '09",'border'),
 ('A3',(.20,.22,.62),'cyan','rain',2015,"11  2 '15",'print'),('A8',(.06,.0,.88),'kodak','edge',2011,"8 27 '11",'border'),('A5',(.18,.15,.70),'bw','',2017,'','ink'),('A4',(.25,.12,.60),'autumn','',2018,"9 30 '18",'print'),
 ('A6',(.22,.12,.55),'nightd','',2019,'','ink'),('A2',(.36,.20,.50),'spring','',2020,"5 21 '20",'print'),('A7',(.20,.12,.66),'digi','',2022,"12 23 '22",'print'),('A8',(.24,.14,.56),'bw','soft',2010,'','border'),
 ('B1',(.17,.02,.70),'cyan','snow',2008,"1 14 '08",'print'),('B2',(.20,.06,.55),'kodak','',2014,"2  2 '14",'print'),('B3',(.10,.0,.85),'night','snow',2016,"12 24 '16",'print'),('B4',(.12,.12,.72),'digi','edge',2021,"1  9 '21",'print'),
 ('B5',(.0,.10,.80),'fade','snow',2011,"12 31 '11",'border'),('B1',(.32,.12,.42),'bw','',2013,'','print'),('B3',(.28,.18,.45),'nightd','',2024,'','ink'),('B2',(.27,.20,.42),'digi','',2025,'','ink'),
 ('A6',(.10,.05,.7),'ir','',2012,'SEP 03 2012  03:40:12  CAM 2','osd'),('B3',(.14,.06,.7),'ir','snow',2017,'DEC 24 2017  23:51:40  CAM 2','osd'),('A1',(.20,.05,.55),'ir','soft',2015,'APR 11 2015  05:02:33  CAM 1','osd'),('A4',(.1,.05,.6),'fade','shake',2009,"10 30 '09",'print'),
 ('A2',(.2,.1,.55),'kodak','leak',2007,'','pola'),('A8',(.2,.05,.5),'magenta','',2010,'','pola'),('B2',(.27,.1,.45),'cyan','',2012,'','pola')]
def run(put,nz):
    from make_atlas import paper
    for i,(k,c,s,fx,y,st,kind) in enumerate(P):
        if src(k) is None and os.environ.get('SKIP'): continue
        r=np.random.default_rng(3000+i); age=((2026-y)/19); px=8
        if kind in('print','border'):
            w,h=152,101.6; m=5 if kind=='border' else 0; W,H=int((w-2*m)*px),int((h-2*m)*px); a=picture(k,c,s,fx,W,H,r,.055 if s in('bw','night','ir') else .032 if y<2013 else .014)
            if st: a=stamp(a,st,'film',px)
            if m: q=np.ones((int(h*px),int(w*px),3),'float32')*np.array((.93,.91,.86)); q[m*px:m*px+H,m*px:m*px+W]=a; a=q
        elif kind=='ink':
            w,h=200,140; a=paper(r,w,h,6,(.93,.93,.92),age*.5); px=6; W,H=184*px,int(184*px/1.6); p=rows(picture(k,c,s,fx,W,H,r,.02),r)*.80+.12; p=p*(1-.05*nz(r,H,W,30,3)[...,None]); a[7*px:7*px+H,8*px:8*px+W]*=np.clip(p*1.04,0,1)
        elif kind=='osd':
            w,h=130,98; W,H=w*px,h*px; a=picture(k,c,s,fx,W,H,r,.05); a=stamp(a,st,'osd',px)*(1-.14*(np.arange(H)%6<2))[:,None,None]
        else:
            w,h=88,107; W,H=79*px,79*px; a=np.ones((h*px,w*px,3),'float32')*np.array((.92,.905,.86)); p=picture(k,c,s,fx,W,H,r,.02); a[6*px:6*px+H,int(4.5*px):int(4.5*px)+W]=p*.84+np.array((.10,.09,.05)); hand.draw(a,str(y)+' M.B. ?' if i%2 else str(y),14*px,100*px,8*px,'ball_blue' if i%2 else 'felt',px,r,fade=age*.5)
        H,W=a.shape[:2]; Y,X=np.mgrid[0:H,0:W].astype('float32')/px; e=np.minimum(np.minimum(X,w-X),np.minimum(Y,h-Y)); a=a*(1-age*.16*np.array((.2,.6,1.4)))
        a=a*(1-.30*np.exp(-e/.5)*age)[...,None]+(np.array((.80,.77,.70))-a)*(np.exp(-e/.35)*np.clip(nz(r,H,W,40,3)*2.4-.75,0,1)*.8)[...,None]
        for _ in range(r.integers(0,4)):
            x,y0,an,l=r.uniform(0,w),r.uniform(0,h),r.uniform(0,3.14),r.uniform(5,26); dl=(X-x)*np.sin(an)-(Y-y0)*np.cos(an)+np.sin(X*.5)*.25; al=(X-x)*np.cos(an)+(Y-y0)*np.sin(an); f=np.exp(-(dl/.13)**2)*np.exp(-(al/l)**4); a=a+(np.array((.82,.80,.74))-a)*(f*.65)[...,None]
        put('photo',i,a,w,h,y=y,fmt=kind)

    ks=[k for k in('A1','A2','A3','A4','A5','A7','A8','B1','B2','B4','B5') if src(k)]
    for q in range(2):
        r=np.random.default_rng(77+q); w,h,px=203,254,6; a=np.ones((h*px,w*px,3),'float32')*.035
        for row in range(7):
            for c in range(5):
                k=ks[(row//2+q*3+(r.random()<.25))%len(ks)]; W,H=36*px,24*px; x,y=int((6+c*38.4)*px),int((9+row*34.6)*px); p=picture(k,(r.uniform(.05,.3),r.uniform(0,.15),r.uniform(.45,.7)),'bw','',W,H,r,.05)*r.uniform(.55,1.25); a[y:y+H,x:x+W]=np.clip(p,0,1)*.93
        im=I(a); d=ImageDraw.Draw(im); f=ImageFont.truetype(FT+'NotoSansSC-Bold.otf',int(2.6*px))
        for row in range(7):
            y=(9+row*34.6)*px
            for c in range(5): d.text(((9+c*38.4)*px,y+24.6*px),f'{row*5+c+1}',font=f,fill=(190,185,170))
            for j in range(41): X=(7+j*4.75)*px; [d.rounded_rectangle((X,y+o*px,X+2.0*px,y+(o+1.7)*px),radius=3,fill=(205,202,192)) for o in(-3.6,27.8)]
        a=A(im);
        for _ in range(3): c,row=int(r.integers(0,5)),int(r.integers(0,7)); cx,cy=(24+c*38.4)*px,(21+row*34.6)*px; t=np.linspace(0,6.9,60); im=I(a); d=ImageDraw.Draw(im); d.line([(cx+(20+tt*.35)*px*np.cos(tt+2)+r.normal(0,2),cy+(14+tt*.3)*px*np.sin(tt+2)+r.normal(0,2)) for tt in t],fill=(196,30,24),width=int(1.5*px),joint='curve'); a=A(im)
        put('contact',q,a,w,h,y=2008+q*5,fmt='contact')
