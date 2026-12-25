"""render script"""
import sys,os,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
D=sys.argv[1]; H=os.path.dirname(os.path.abspath(__file__)); O=H+'/manicure_table_tex/'; os.makedirs(O,exist_ok=True); R=np.random.default_rng(26)
def L(p,s=None,g=False):
    i=Image.open(f'{D}/{p}').convert('L' if g else 'RGB')
    if s: i=i.resize(s,Image.LANCZOS)
    return np.asarray(i,np.float32)/255
def S(a,n,q=88):
    Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(O+n,quality=q,subsampling=0 if q>89 else 2); print(n,os.path.getsize(O+n)//1024,'KB')
def noise(w,h,cells,oct=5,ro=.55,seed=0):
    r=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); a=1; t=0; c=cells
    for _ in range(oct):
        cx,cy=max(2,int(c)),max(2,int(c*h/w)); g=Image.fromarray(r.random((cy+3,cx+3)).astype(np.float32)); out+=a*np.asarray(g.resize((w,h),Image.BICUBIC)); t+=a; a*=ro; c*=2
        if c>w/2: break
    out/=t; return (out-out.min())/(out.max()-out.min())
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def blur(a,s):
    k=int(3*s)+1; g=np.exp(-.5*(np.arange(-k,k+1)/s)**2); g/=g.sum(); a=a.astype(np.float32)
    for ax in(0,1): b=np.pad(a,[(k,k) if i==ax else (0,0) for i in(0,1)],'edge'); a=sum(w*(b[i:i+a.shape[0]] if ax==0 else b[:,i:i+a.shape[1]]) for i,w in enumerate(g)).astype(np.float32)
    return a
def F(n,s): return ImageFont.truetype(n,s)
INT='/usr/share/fonts/opentype/inter/Inter-%s.otf'; SER='/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'; HAND=H+'/../../fonts/ZhiMangXing-Regular.ttf'; MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'

def top():
    w,h=4096,2048; wd=L('Wood027/Wood027_2K-JPG_Color.jpg'); b=wd[::-1,::-1]; c=np.concatenate([wd,b],1)
    k=ss(np.arange(w),w/2-260,w/2+260)[None,:,None]; c=np.concatenate([wd,np.roll(wd,260,1)],1)*(1-k)+np.concatenate([np.roll(b,-260,1),b],1)*k
    lum=c.mean(2,keepdims=True); c=lum*.30+c*.70; c=c*1.10+.012
    n1=noise(w,h,7,6,.6,1)[...,None]; c=c*(.86+.28*n1)
    X,Y=np.meshgrid((np.arange(w)+.5)/w*90-45,22.5-(np.arange(h)+.5)/h*45); wx=(noise(w,h,60,4,.55,2)-.5)*2; wy=(noise(w,h,60,4,.55,3)-.5)*2; lx=(noise(w,h,16,3,.5,4)-.5)*2; ly=(noise(w,h,16,3,.5,5)-.5)*2
    ace=np.zeros((h,w),np.float32)
    N38=noise(w,h,38,5,.6,8); N60=noise(w,h,110,5,.65,81)
    def bloom(x,y,r,s,rim=.55,wob=.35):
        W_=(slice(max(0,int((22.5-y-r*2)/45*h)),max(1,min(h,int((22.5-y+r*2)/45*h)+2))),slice(max(0,int((x-r*2+45)/90*w)),max(1,min(w,int((x+r*2+45)/90*w)+2))))
        d=np.hypot(X[W_]-x+lx[W_]*r*wob*1.5+wx[W_]*(.10*r+.10),Y[W_]-y+ly[W_]*r*wob*1.5+wy[W_]*(.10*r+.10))/r; pat=ss(N38[W_],.30,.72); e_=min(.30,.10/r)
        tide=ss(d,1.02,.99)*ss(d,1-e_*1.6,.99)*(.35+.9*pat); in_=sum(a_*np.exp(-((d-c_-.05*lx[W_])/(.012+.02/r*.3))**2) for c_,a_ in((.80,.35),(.62,.22),(.45,.15)))*pat; body=ss(d,1.0,.9)*(.12+.55*pat*ss(N60[W_],.35,.75)); ace[W_]=np.maximum(ace[W_],np.clip(tide*(.6+rim)+in_+body,0,1.1)*s)
    for a in[(-30.5,3.6,3.1,.9),(-27,2.4,1.7,.8),(-33,8,2.6,.6),(-24,-5.5,3.3,.8),(-9.2,-13.4,1.55,.75),(-6.9,-9.0,.75,.8),(7.3,-19.5,1.15,.7),(10.6,-7.0,2.2,.55),(3.2,-6.2,1.5,.6),(3.9,-14.6,.42,.7),(-2.5,-19.0,.3,.7),(-4.6,-17.1,.55,.45),(20,-19,2.0,.5),(-15,-19.6,1.4,.7),(-36,-7,1.6,.5),(26,4,1.5,.5),(1.5,1.5,2.5,.45)]: bloom(*a)
    for _ in range(70): bloom(R.normal(-14,16),R.normal(-7,8),R.uniform(.05,.28),R.uniform(.3,.9),.7,.2)
    im=Image.new('L',(w,h)); d=ImageDraw.Draw(im)
    for i in range(420):
        cx,cy=R.normal(-6,3)+30,-60+R.normal(0,2); rr=np.hypot(R.normal(-8,15)-cx,R.normal(-12,6)-cy); a0=R.uniform(110,150); a1=a0+R.uniform(2,14); t=lambda x,y:((x+45)/90*w,(22.5-y)/45*h)
        q=[t(cx+rr*np.cos(np.radians(a)),cy+rr*np.sin(np.radians(a))) for a in np.linspace(a0,a1,14)]; d.line(q,fill=int(R.uniform(15,95)),width=int(R.choice([1,1,2,2,3,5])))
    wipe=blur(np.asarray(im,np.float32)/255,1.1)*(.3+1.1*noise(w,h,30,4,.6,9));
    ace=np.clip(ace+wipe*.8*ss(np.hypot((X+8)/26,(Y+10)/13),1.1,.4),0,1)
    fine=noise(w,h,900,2,.6,11); ace*=.72+.56*fine

    wear=ss(Y+lx*1.3,-17.5,-22.4)*np.exp(-(X/27)**4)*(.45+.8*noise(w,h,24,5,.6,12)); wear=np.clip(wear,0,1)
    bl=np.array([.60,.555,.50]); A_=ace[...,None]*(.55+.6*np.clip(lum/lum.mean(),.4,1.6)*.6); c=c*(1-A_*.58)+bl*A_*.58; c=c*(1-wear[...,None]*.30)+np.array([.40,.31,.245])*wear[...,None]*.30

    sm=L('Smear005/Smear005_2K-JPG_Opacity.jpg',g=True); stain=np.zeros((h,w,4),np.float32)
    def stamp(x,y,cm,rot,col,al):
        px=int(cm/90*w); m=np.asarray(Image.fromarray((sm*255).astype(np.uint8)).resize((px,px)).rotate(rot),np.float32)/255; x0=int((x+45)/90*w-px/2); y0=int((22.5-y)/45*h-px/2); ys,xs=slice(max(0,y0),min(h,y0+px)),slice(max(0,x0),min(w,x0+px)); q=m[ys.start-y0:ys.stop-y0,xs.start-x0:xs.stop-x0,None]*al; c[ys,xs]=c[ys,xs]*(1-q)+np.array(col)*q
    for a in[(9,-13,7,24,(.42,.02,.06),.40),(-13,-8,9,200,(.55,.10,.20),.34),(-24,-15,8,75,(.10,.03,.16),.42),(23,2,8,150,(.45,.02,.03),.34),(4,7,7,300,(.60,.28,.26),.4),(-3,-3,5,120,(.42,.02,.06),.3)]: stamp(*a)

    def ring(x,y,r,wd_,col,al,a0=0,part=1):
        th=np.arctan2(Y-y,X-x); dd=np.abs(np.hypot(X-x,Y-y)*(1+.012*lx)-r); m=ss(dd,wd_,wd_*.25)*(.25+1.1*np.roll(N38,int(r*999),1))*(ss(np.cos(th-a0),1-2*part-.2,1-2*part+.25) if part<1 else 1)*al; m=np.clip(m,0,.95)[...,None]; c[:]=c*(1-m)+np.array(col)*m
    ring(-15.6,3.0,2.75,.17,(.13,.052,.018),.85,1,.8); ring(-12.2,7.6,2.75,.12,(.14,.06,.02),.6,3,.5)
    for x,y,r,col in[(6.7,-7.6,1.3,(.35,.01,.03)),(-7.6,-6.2,1.35,(.55,.2,.22)),(15,4,1.35,(.05,.02,.12)),(9.5,-15.2,1.3,(.5,.05,.12)),(-21,-18,1.4,(.4,.02,.02))]: ring(x,y,r,.06,col,.75,R.uniform(0,6),R.uniform(.3,.7))

    e=np.minimum(np.minimum(X+45,45-X),np.minimum(Y+22.5,22.5-Y)); g=ss(e+wx*.15,.55,.05)*(.3+.7*noise(w,h,50,4,.6,21)); c*=(1-.35*g[...,None])
    S(c,'top_c.jpg',91)

    fp=L('Fingerprints003/Fingerprints003_2K-JPG_Opacity.jpg',(1100,1100),True); fp=np.tile(fp,(2,4))[:h,:w]; sm2=L('Smear002/Smear002_2K-JPG_Roughness.jpg',(1500,1500),True); sm2=np.tile(sm2,(2,3))[:h,:w]; sc=np.tile(L('Scratches003/Scratches003_2K-JPG_Color.jpg',(1300,1300),True),(2,4))[:h,:w]; sc2=np.tile(L('Scratches005/Scratches005_2K-JPG_Color.jpg',(1100,1100),True),(2,4))[:h,:w]
    ro=.30+.16*(n1[...,0]-.5)+.20*fp*noise(w,h,9,4,.6,31)*1.6+.22*(sm2-.3)*ss(noise(w,h,6,4,.6,32),.4,.65)+.33*ace+.12*wear+.12*sc
    pw=1.0*np.exp(-(((X+3)/8.5)**2+((Y+7.5)/4.6)**2))+.8*np.exp(-(((X-14)/9)**2+((Y+17.8)/3)**2))+.45*np.exp(-(((X+12)/14)**2+((Y+15)/6)**2))+.07; pw*=.25+1.35*ss(noise(w,h,26,6,.62,33),.25,.8); pw*=1-.85*ss(noise(w,h,8,3,.5,34)+wipe*1.4,.62,.78); pw*=1-.75*np.exp(-((X/6.5)**6+((Y+17)/5.5)**6)); pw*=.4+1.2*noise(w,h,1300,2,.7,35)
    S(np.dstack([ro,np.clip(pw,0,1),np.clip(sc*1.2+sc2*.8*ss(noise(w,h,5,4,.6,36),.4,.7),0,1)]),'top_m.jpg',90)

def imp():
    a=L('Fingerprints003/Fingerprints003_2K-JPG_Opacity.jpg',(1024,1024),True); b=L('Scratches003/Scratches003_2K-JPG_Color.jpg',(1024,1024),True)*1.6; c=L('SurfaceImperfections014/SurfaceImperfections014_2K-JPG_Opacity.jpg',(1024,1024),True); S(np.dstack([a,b,c]),'imp.jpg',90)

def labels():
    A=Image.new('RGB',(2048,2048)); P=[((238,233,224),(40,34,34)),((24,22,24),(214,180,120)),((236,222,220),(120,20,40)),((205,205,206),(30,30,34)),((250,248,244),(20,20,20))]
    br=['Lirio','ONDA','petal & co','Noreste','MIRTO','Casa Coral','vela','Sol Alto']; nm=['Cereza No. 9','Rosa Vieja 21','Noche 44','Piel 03','Granate 17','Azul Bahia','Dorado 60','Nude 12','Uva 31','Coral 8','Top Coat','Base Coat','Vino 27','Rubor 15','Tinta 50','Perla 02']
    for i in range(16):
        bg,fg=P[i%5]; im=Image.new('RGB',(512,512),bg); d=ImageDraw.Draw(im); b=br[i%8]; f=F(SER if i%3 else INT%'Medium',118 if len(b)<7 else 84); tw=d.textlength(b,font=f); d.text((256-tw/2,120),b,font=f,fill=fg)
        if i%2: d.line((110,262,402,262),fill=fg,width=3)
        f=F(INT%'Regular',40); t=nm[i]; d.text((256-d.textlength(t,font=f)/2,282),t,font=f,fill=fg); f=F(INT%'Regular',26); t='nail lacquer  ·  13 ml  0.44 fl oz'; d.text((256-d.textlength(t,font=f)/2,352),t,font=f,fill=fg)
        a=np.asarray(im,np.float32)/255; n=noise(512,512,40,4,.6,100+i); sc=L('Scratches003/Scratches003_2K-JPG_Color.jpg',(700,700),True)[i*10:i*10+512,i*8:i*8+512]; m=(np.clip(ss(n,.74,.86)*.7+sc*.7,0,1))[...,None]; a=a*(1-m)+(np.array(bg)/255*.7+.12)*m; A.paste(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)),((i%4)*512,(i//4)*512))
    A=A.resize((1536,1536),Image.LANCZOS); A.save(O+'labels.jpg',quality=88)
    M=Image.new('RGB',(2048,2048),(236,232,222)); d=ImageDraw.Draw(M)

    d.rectangle((0,0,1023,639),fill=(243,241,234)); d.rectangle((0,0,1023,170),fill=(176,30,34)); d.text((60,22),'ACETONE',font=F(INT%'ExtraBold',118),fill=(246,242,234)); d.text((60,200),'100% pure  ·  nail polish remover',font=F(INT%'Medium',44),fill=(40,38,40)); d.text((60,262),'DANGER  EXTREMELY FLAMMABLE',font=F(INT%'Bold',46),fill=(176,30,34))
    for k,t in enumerate(['Keep away from heat, sparks and open flame. Use only with','adequate ventilation. Avoid contact with eyes, plastics,','synthetic fabrics and finished surfaces. Not for children.','Net 236 ml (8 fl oz)       Lot 0417-C']): d.text((60,344+k*46),t,font=F(INT%'Regular',33),fill=(60,58,60))

    d.rectangle((1024,0,2047,255),fill=(120,112,116)); d.text((1100,70),'100 / 180',font=F(INT%'Bold',96),fill=(228,222,220));

    d.rectangle((1024,256,1535,639),fill=(222,196,120)); d.ellipse((1150,300,1410,560),outline=(120,52,24),width=10); d.text((1192,370),'té negro',font=F(SER,66),fill=(120,52,24))

    d.rectangle((1536,256,2047,639),fill=(214,208,196));
    for k,t in enumerate(['30s','60s','99s']): d.text((1590+k*150,420),t,font=F(INT%'Medium',48),fill=(110,108,104))

    d.rectangle((0,640,1023,1407),fill=(240,206,206)); d.text((70,690),'Rosa Nails',font=F(SER,130),fill=(150,28,52)); d.text((74,850),'East 149th Street  ·  Bronx',font=F(INT%'Regular',40),fill=(110,40,54))
    for k,t in enumerate(['Name','Date','Time']): d.text((74,960+k*130),t,font=F(INT%'Regular',38),fill=(110,40,54)); d.line((220,1006+k*130,950,1006+k*130),fill=(150,90,100),width=3)
    for k,t in enumerate(['manicure + color','Sat  Jan 9','3:15']): d.text((250,926+k*130),t,font=F(HAND,88),fill=(28,40,120))

    d.rectangle((1024,640,2047,2047),fill=(238,236,228)); y=690
    for t in ['   ROSA NAILS','  E 149 ST  BRONX NY','','12/31      3:42 PM','------------------','MANICURE + COLOR 20.00','GEL REMOVAL       5.00','------------------','SUBTOTAL         25.00','TAX               1.13','TOTAL            26.13','CASH             30.00','CHANGE            3.87','','  THANK YOU  GRACIAS']: d.text((1080,y),t,font=F(MONO,62),fill=(84,80,96)); y+=84
    M.resize((1536,1536),Image.LANCZOS).save(O+'misc.jpg',quality=86)

def coins():
    s=512; H_=np.zeros((s*2,s*4),np.float32)
    def ringtext(d,t,f,r,a0,span,c):
        for i,ch in enumerate(t):
            a=a0+span*(i/(len(t)-1)-.5); g=Image.new('L',(80,80)); ImageDraw.Draw(g).text((40,40),ch,font=f,fill=c,anchor='mm'); g=g.rotate(-np.degrees(a)); x,y=256+r*np.sin(a),256-r*np.cos(a); c_=d[1]; c_.paste(255,(int(x-40),int(y-40)),g.point(lambda v:v))
    T=[('ONE CENT','cent',0),('LIBERTY','wheat',0),('FIVE CENTS','hall',0),('LIBERTY','shield',0),('QUARTER DOLLAR','25',0),('LIBERTY','wheat',0),('ONE DIME','10',0),('LIBERTY','torch',0)]
    for k,(t,m,_) in enumerate(T):
        im=Image.new('L',(s,s)); d=ImageDraw.Draw(im); f=F(INT%'Bold',46); ringtext((d,im),t,f,196,0,.19*len(t),255); ringtext((d,im),'1 9 9 4' if k%3 else '2 0 1 1',F(INT%'Bold',34),200,np.pi,-.5,255)
        if m in('cent','25','10'):
            tt={'cent':'1¢','25':'25','10':'10'}[m]; d.text((256,262),tt,font=F(INT%'ExtraBold',170),fill=230,anchor='mm')
        if m in('wheat','cent','10'):
            for sg in(-1,1):
                for j in range(11):
                    a=np.pi-sg*(.35+j*.19); r=140; x,y=256+r*np.sin(a),256-r*np.cos(a); g=Image.new('L',(60,60)); ImageDraw.Draw(g).ellipse((22,8,38,52),fill=200); im.paste(210,(int(x-30),int(y-30)),g.rotate(-np.degrees(a)+sg*60))
        if m=='hall':
            d.polygon([(130,220),(256,150),(382,220)],fill=220); d.rectangle((130,330,382,352),fill=220)
            for j in range(7): d.rectangle((140+j*37,226,158+j*37,326),fill=200)
        if m=='shield':
            d.polygon([(176,150),(336,150),(336,270),(256,360),(176,270)],fill=170)
            for j in range(5): d.rectangle((186+j*30,215,200+j*30,290),fill=235)
        if m=='torch': d.polygon([(236,230),(276,230),(264,380),(248,380)],fill=210); d.ellipse((222,140,290,232),fill=230)
        a=np.asarray(im,np.float32)/255; a=.55*blur(a,3)+.45*blur(a,1.2); yy,xx=np.mgrid[0:s,0:s]; q=np.hypot(xx-255.5,yy-255.5); a*=ss(q,238,226); wr=noise(s,s,90,3,.6,60+k); sc=L('Scratches003/Scratches003_2K-JPG_Color.jpg',(s,s),True); a=a*(.75+.4*noise(s,s,8,3,.5,70+k))+.05*wr-.12*np.roll(sc,k*60,0); H_[k//4*s:(k//4+1)*s,k%4*s:(k%4+1)*s]=a
    gy,gx=np.gradient(blur(H_,.6)); k=5.0; n=np.dstack([-gx*k,gy*k,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); S(n*.5+.5,'coin_n.jpg',92)

def pads():
    s=1024; cols=[(.50,.008,.03),(.62,.06,.17),(.10,.01,.05),(.75,.30,.30),(.02,.09,.35)]
    def blot(c,seed,n,cells,amt=1.):
        r=np.random.default_rng(seed); yy,xx=np.mgrid[0:s,0:s]/s; wx=(noise(s,s,9,5,.6,seed)-.5); wy=(noise(s,s,9,5,.6,seed+1)-.5); st=noise(s,s,150,3,.6,seed+3)
        for i in range(n):
            col=np.array(cols[r.integers(len(cols)) if i else 0]); x,y=r.uniform(.25,.75,2); a=r.uniform(0,3); u=(xx-x+wx*.22)*np.cos(a)+(yy-y+wy*.22)*np.sin(a); v=-(xx-x+wx*.22)*np.sin(a)+(yy-y+wy*.22)*np.cos(a); q=np.hypot(u/r.uniform(.12,.30),v/r.uniform(.05,.12)); core=ss(q+.35*(st-.5),1.0,.45); halo=ss(q,2.0,1.0)*.35*(1-ss(q,1,.4))
            m=np.clip(core*r.uniform(.6,.97)+halo,0,1)[...,None]*amt; c=c*(1-m)+col*m
        return c
    A=np.zeros((s*2,s*2,3),np.float32); fib=noise(s,s,420,2,.7,5)
    for k in range(4): A[k//2*s:(k//2+1)*s,k%2*s:(k%2+1)*s]=blot(np.array([.16,.38,.66])*(.82+.30*fib[...,None])*(.9+.2*noise(s,s,5,3,.5,k)[...,None]),200+k,[2,4,3,5][k],1)
    S(np.asarray(Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8)).resize((1536,1536),Image.LANCZOS),np.float32)/255,'pads_c.jpg',86)
    for k in range(4): A[k//2*s:(k//2+1)*s,k%2*s:(k%2+1)*s]=blot(np.ones((s,s,3),np.float32)*np.array([.86,.845,.81])*(.96+.06*fib[...,None]),300+k,[1,3,0,2][k],1)
    S(np.asarray(Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8)).resize((1024,1024),Image.LANCZOS),np.float32)/255,'tissue_c.jpg',86)
def lamp():
    import struct
    d=D+'/desk_lamp_arm_01/'; g=json.load(open(d+'desk_lamp_arm_01.gltf')); b=open(d+'desk_lamp_arm_01.bin','rb').read()
    def acc(i):
        a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; t={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]; n={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; return np.frombuffer(b,t,a['count']*n,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
    p=[p for p in g['meshes'][0]['primitives'] if p.get('material',0)==0][0]; V=acc(p['attributes']['POSITION']).astype(np.float32); U=acc(p['attributes']['TEXCOORD_0']).astype(np.float32); T=acc(p['indices']).reshape(-1,3).astype(np.int32)
    u,inv=np.unique(np.round(V,5),axis=0,return_inverse=True); inv=inv.ravel(); par=np.arange(len(u))
    def f(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for t in inv[T]:
        a=f(t[0])
        for k in t[1:]:
            c=f(k)
            if c!=a: par[c]=a
    root=np.array([f(i) for i in range(len(u))]); ids={r:i for i,r in enumerate(np.unique(root))}; comp=np.array([ids[r] for r in root],np.int32); np.savez_compressed(O+'lamp.npz',v=u.astype(np.float32),f=inv[T].astype(np.int32),uv=np.column_stack([U[T.ravel(),0],1-U[T.ravel(),1]]).astype(np.float32),comp=comp)
    for n,s_,q in(('diff',2048,84),('nor_gl',1024,88),('arm',1024,88)): Image.open(f'{d}textures/desk_lamp_arm_01_{n}_2k.jpg').convert('RGB').resize((s_,s_),Image.LANCZOS).save(O+f'lamp_{n}.jpg',quality=q)
def chip(): S(L('Chipboard004/Chipboard004_2K-JPG_Color.jpg',(1024,1024)),'chip.jpg',85); S(L('Plastic013A/Plastic013A_2K-JPG_NormalGL.jpg',(1024,1024)),'plastic_n.jpg',85)
if __name__=='__main__':
    for f in (sys.argv[2].split(',') if len(sys.argv)>2 else ('top','imp','labels','coins','pads','lamp','chip')): globals()[f]()
