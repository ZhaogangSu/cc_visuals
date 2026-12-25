"""render script"""
import sys,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy import ndimage as ND
OUT=sys.argv[1]+'/'; rng=np.random.default_rng(20); FB='/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf'
import os
LB='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; LR='/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
def fbm(h,w,s,o=5,seed=0,wrap=True,ax=1,ay=1):
    """render script"""
    r=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); a=1
    for k in range(o):
        n=r.standard_normal((h,w)).astype(np.float32); sg=s/2**k/2.5
        if sg<.6: out+=a*n*.5; break
        n=ND.gaussian_filter(n,(sg*ay,sg*ax),mode='wrap'); out+=a*n/n.std(); a*=.55
    return out/out.std()
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def nrm(H,k,name,q=93):
    """render script"""
    gx=(np.roll(H,-1,1)-np.roll(H,1,1))/2*k; gy=(np.roll(H,1,0)-np.roll(H,-1,0))/2*k; z=1/np.sqrt(gx*gx+gy*gy+1)
    Image.fromarray(((np.stack([-gx*z,-gy*z,z],-1)*.5+.5)*255+.5).clip(0,255).astype('u1')).save(OUT+name,quality=q,subsampling=0)
def save(a,name,q=92): Image.fromarray((a.clip(0,1)*255+.5).astype('u1')).save(OUT+name,quality=q,subsampling=0)
def ink(draw,x,y,w,h,width,col,r,slant=.25,loops=None):
    """render script"""
    n=int(w/(h*.55)) if loops is None else loops; P=[]; X=x
    for i in range(n):
        step=w/n*r.uniform(.7,1.3); up=h*(r.uniform(.8,1.25) if r.random()<.25 else r.uniform(.28,.5)); dn=h*(r.uniform(.3,.6) if r.random()<.15 else .03)
        for t in np.linspace(0,1,14):
            a=t*6.283; P.append((X+step*t+math.sin(a)*step*.32+slant*up*(1-math.cos(a))/2,y-up*(1-math.cos(a))/2+dn*max(0,-math.sin(a))+r.normal()*h*.006))
        X+=step
        if r.random()<.14:
            seg(draw,P,width,col,r); P=[]; X+=w/n*.6
    seg(draw,P,width,col,r)
def seg(d,P,wd,col,r):
    for i in range(len(P)-1):
        v=math.dist(P[i],P[i+1]); k=wd*(1.15-.35*min(1,v/(wd*6)))*r.uniform(.92,1.08); d.line([P[i],P[i+1]],fill=col,width=max(1,round(k))); x,y=P[i]; k/=2.2; d.ellipse((x-k,y-k,x+k,y+k),fill=col)

W,H=8192,704; PX=704/76.
im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); f=ImageFont.truetype(LB,int(52*PX/.716))
def sq(t,x0,x1):
    b=f.getbbox(t); g=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8),0); ImageDraw.Draw(g).text((4-b[0],4-b[1]),t,font=f,fill=255); g=g.resize((x1-x0,int(50*PX)),Image.LANCZOS); im.paste(g,(x0,(H-g.size[1])//2))
sq('CRIME SCENE',150,3850); sq('DO NOT CROSS',4300,8040)
I=np.asarray(im,np.float32)/255

g1=fbm(H,W,60,5,1); g2=fbm(H,W,7,3,2); g3=fbm(H,W,900,4,3)
I=ss(ND.gaussian_filter(I,1.0)+.035*g2,.40,.60)
wear=ss(g1*.55+g2*.45+g3*.55,1.75,2.25); I=I*(1-.80*wear)*(1-.55*ss(g2,2.3,2.8))
def folds(h,w,n,seed,lo,hi,amp):
    r=np.random.default_rng(seed); X=np.arange(w,dtype=np.float32); Y=np.arange(h,dtype=np.float32)[:,None]; Z=np.zeros((h,w),np.float32); L=np.zeros((h,w),np.float32)
    for i in range(n):
        cx,cy=r.uniform(0,w),r.uniform(-.1*h,1.1*h); a=r.choice([r.normal(0,.35),r.uniform(0,3.14)],p=[.55,.45]); R=np.exp(r.uniform(np.log(lo),np.log(hi))); dx=(X-cx+w/2)%w-w/2; dy=Y-cy
        u=dx*math.cos(a)+dy*math.sin(a); v=-dx*math.sin(a)+dy*math.cos(a); v=v+.06*R*np.sin(u/R*3+i); win=np.exp(-(u/R)**4-(v/(R*.45))**2); soft=r.uniform(1.5,4)
        k=r.uniform(.3,1)*amp*r.choice([-1,1]); Z+=k*win*np.sqrt(v*v+soft*soft); L=np.maximum(L,abs(k)/amp*np.exp(-(u/R)**4)*np.exp(-(v/2.4)**2))
    return Z,L
Zc,Lc=folds(H,W,260,5,60,700,.22); I=I*(1-.75*ss(Lc*(1+.5*g2),.62,.95))
sc=np.zeros((H,W),np.float32)
S_=Image.new('L',(W,H),0); d=ImageDraw.Draw(S_)
for i in range(150):
    x,y,a,l=rng.uniform(0,W),rng.uniform(0,H),rng.normal(0,.25),rng.uniform(40,500); d.line([(x+l*t*math.cos(a),y+l*t*math.sin(a)+6*math.sin(t*3+i)) for t in np.linspace(0,1,8)],fill=int(rng.uniform(60,220)),width=int(rng.choice([1,1,2])))
sc=np.asarray(S_.filter(ImageFilter.GaussianBlur(.6)),np.float32)/255*ss(g2,-.8,.6); I*=1-.85*sc
yel=np.array([.93,.66,.022],np.float32); pale=np.array([.96,.80,.22],np.float32); blk=np.array([.022,.021,.024],np.float32)
base=yel*(1+.025*g3[...,None]+.012*g2[...,None]); st=np.clip(.55*ss(Lc,.5,1)+.35*sc,0,1)[...,None]; base=base*(1-st)+pale*st
grime=ss(fbm(H,W,420,6,7)+.5*g1,1.0,2.6)[...,None]*.42; base=base*(1-grime)+np.array([.33,.27,.17])*grime
edge=np.minimum(np.arange(H),np.arange(H)[::-1])[:,None]/PX; eg=(np.exp(-edge/1.3)*(.5+.3*g1))[...,None].clip(0,1)*.35; base=base*(1-eg)+np.array([.28,.22,.13])*eg
C=base*(1-I[...,None])+blk*I[...,None]*(1+.2*g2[...,None]); save(np.concatenate([C[:,2048*k:2048*k+2048] for k in range(4)],0),'tape_ink.jpg',93)
W3=6144; Z,L=folds(H,W3,520,11,40,900,.30); Z+=.9*fbm(H,W3,26,3,12,ax=9)+.28*fbm(H,W3,8,2,13)
D=np.zeros((H,W3),np.float32); r=np.random.default_rng(3)
for i in range(1500):
    cl=fbm; x,y=int(r.uniform(0,W3)),int(H*(1-r.beta(1.1,1.7))); R=float(np.clip(r.lognormal(1.9,.62),3,24))
    if r.random()>.35+.65*(math.sin(x/W3*6.283*3+1)>.1): continue
    q=int(R*1.8)+2; yy,xx=np.mgrid[-q:q+1,-q:q+1]; e=r.uniform(.8,1.0); rr=np.sqrt((xx*e)**2+(yy/(1.0+.25*r.random()))**2)/R*(1+.05*np.sin(np.arctan2(yy,xx)*3+i)); h=np.sqrt(np.clip(1-rr*rr,0,1))*R*.62; ys=np.clip(y+yy,0,H-1); xs=(x+xx)%W3; D[ys,xs]=np.maximum(D[ys,xs],h)
D=ND.gaussian_filter(D,.7)
def rows(A,n): return np.concatenate([A[:,2048*k:2048*k+2048] for k in range(n)],0)
nrm(rows(Z*(D<.4)+D*1.0,3),1.0,'tape_nrm.jpg');

A=[]; pen=[(28,42,120),(22,22,30),(30,45,130)]
for k in range(3):
    r=np.random.default_rng(40+k); im=Image.new('RGB',(4096,1536),(238,235,228)); d=ImageDraw.Draw(im); red=(186,22,26); m=4096/155.
    d.rectangle((0,0,4096,int(7.5*m)),fill=red); d.rectangle((0,1536-int(7.5*m),4096,1536),fill=red)
    for j in range(24): d.polygon([(j*171-60,1536-int(7.5*m)),(j*171+20,1536-int(7.5*m)),(j*171-70,1536),(j*171-150,1536)],fill=(238,235,228))
    f1=ImageFont.truetype(LB,int(15*m/.716)); b=f1.getbbox('EVIDENCE'); d.text((int(6*m),int(10.5*m)-b[1]),'EVIDENCE',font=f1,fill=red)
    f2=ImageFont.truetype(LB,int(3.1*m/.716)); f3=ImageFont.truetype(LB,int(3.4*m/.716)); x2=int(6*m)+b[2]+int(4*m); d.text((int(6*m),int(8.2*m)-10),'',font=f2)
    d.multiline_text((x2,int(11*m)),'DO NOT\nOPEN',font=ImageFont.truetype(LB,int(5.2*m/.716)),fill=red,spacing=24)
    y0=int(35.5*m); y1=int(46*m)
    for (lab,x,y,wd) in(('SEALED BY',6,35.5,62),('DATE',74,35.5,32),('TIME',113,35.5,35),('ITEM NO.',6,46,38),('INITIALS',58,46,28),('CASE NO.',98,46,50)):
        X,Y=x*m,y*m; d.text((X,Y-3.4*m),lab,font=f2,fill=(60,20,22)); lw=d.textlength(lab,font=f2); d.line((X+lw+14,Y,X+wd*m,Y),fill=(60,20,22),width=5)
        if lab=='CASE NO.' and k==1: continue
        ink(d,X+lw+30+r.uniform(0,60),Y-6,(wd*m-lw-60)*r.uniform(.6,.95),(5.6 if lab in('SEALED BY','INITIALS') else 4.0)*m,9,pen[k],r)
    ink(d,x2+5.5*4.4*m,24*m,26*m,13*m,15,pen[k],r,.4,4)
    a=np.asarray(im.resize((2048,768),Image.LANCZOS),np.float32)/255; g=fbm(768,2048,300,6,60+k); h=fbm(768,2048,5,3,70+k)
    st=ss(g+.25*h,.9,2.4)[...,None]*.38; a=a*(1-st)+np.array([.50,.44,.36])*st; a*=1-.018*np.abs(h[...,None])
    sm=ss(fbm(768,2048,160,5,80+k,ax=2),1.2,2.6)[...,None]*.5; a=a*(1-sm)+np.array([.20,.19,.19])*sm
    A.append(a)
save(np.concatenate(A,0),'seal.jpg',93)

r=np.random.default_rng(77); im=Image.new('RGB',(4096,2048),(214,182,124)); d=ImageDraw.Draw(im); m=4096/121.; k_=(44,34,30)
d.text((20*m,5*m),'EVIDENCE',font=ImageFont.truetype(LB,int(9*m/.716)),fill=k_); d.text((82*m,6*m),'HOLD — DO NOT\nREMOVE THIS TAG',font=ImageFont.truetype(LB,int(2.5*m/.716)),fill=k_,spacing=14)
d.line((20*m,17.2*m,117*m,17.2*m),fill=k_,width=9); fs=ImageFont.truetype(LR,int(2.1*m/.716))
for lab,x,y,wd in(('CASE NO.',20,25,46),('ITEM NO.',70,25,47),('DATE',20,33,30),('TIME',54,33,26),('BY',84,33,33),('DESCRIPTION',20,41,97),('',20,49,97),('RELEASED TO',20,56,97)):
    X,Y=x*m,y*m; d.text((X,Y-2.9*m),lab,font=fs,fill=k_); lw=d.textlength(lab,font=fs); d.line((X+lw+12,Y,X+wd*m,Y),fill=(92,74,58),width=4)
    if lab=='RELEASED TO': continue
    ink(d,X+lw+40+r.uniform(0,80),Y-8,(wd*m-lw-80)*r.uniform(.45,.92),r.uniform(4.2,5.6)*m,12,(26,38,108),r)
a=np.asarray(im.resize((2048,1024),Image.LANCZOS),np.float32)/255; fib=fbm(1024,2048,14,4,90,ax=2.2); g=fbm(1024,2048,500,6,91)
a*=1+.022*fib[...,None]+.02*g[...,None]; X,Y=np.meshgrid(np.linspace(0,121,2048),np.linspace(0,60,1024))
wd_=X*.35+Y+4*fbm(1024,2048,350,5,92); w_=ss(wd_,70,72)[...,None]; ring=np.exp(-((wd_-70.5)/1.0)**2)[...,None]; a=a*(1-w_*.30)*(1-ring*.22*np.array([.6,1,1.4]))
sp=ss(fbm(1024,2048,18,2,93),3.0,3.4)[...,None]*.6; a=a*(1-sp)+np.array([.30,.2,.12])*sp
hx,hy=9.5,30; q=np.hypot(X-hx,Y-hy); pt=(q<7.0+.12*np.sin(np.arctan2(Y-hy,X-hx)*9))[...,None]; a=np.where(pt,np.array([.50,.20,.12])*(1+.06*fib[...,None]),a); sh=np.exp(-((q-7.2)/.35)**2)[...,None]*.35; a=a*(1-sh)
save(a,'card.jpg',92)

N=2048; mm=N/500.; P=np.zeros((N,N),np.float32); r=np.random.default_rng(8)
for i in range(34):
    cx,cy,a,l,w=r.uniform(0,N),r.uniform(0,N),r.uniform(-.6,.6),r.uniform(30,90)*mm,r.uniform(12,24)*mm; yy=(np.arange(N,dtype=np.float32)[:,None]-cy+N/2)%N-N/2; xx=(np.arange(N,dtype=np.float32)-cx+N/2)%N-N/2; u=xx*math.cos(a)+yy*math.sin(a); v=-xx*math.sin(a)+yy*math.cos(a); v=v+.12*u*np.sin(u/l*2+i)
    P=np.maximum(P,r.uniform(.25,.6)*np.exp(-(u/l)**4-(v/w)**4))
br=ND.gaussian_filter(r.standard_normal((N,N)).astype(np.float32),(1.2,26),mode='wrap'); br/=br.std(); P*=ss(br+.9*fbm(N,N,300,5,31),-1.4,1.8)
FPm=np.zeros((N,N),np.float32)
def fp(cx,cy,ang,R,s,patt):
    q=int(R*1.5); yy,xx=np.mgrid[-q:q+1,-q:q+1].astype(np.float32); u=xx*math.cos(ang)+yy*math.sin(ang); v=-xx*math.sin(ang)+yy*math.cos(ang); rr=np.random.default_rng(int(cx*7+cy))
    n1,n2=[ND.gaussian_filter(rr.standard_normal(u.shape),q/4)*q/2.2 for _ in(0,1)]; ph=np.hypot((u+n1)*(1.25 if patt else 1),(v+n2)*.8+(R*.35 if patt else 0))+(.35*np.arctan2(v,u) if patt==2 else 0)*2
    rid=.5+.5*np.cos(6.283*ph/(.52*mm)); e=ss(1-np.hypot(u/(R*.72),v/R),0,.22); gr=ND.gaussian_filter(rr.standard_normal(u.shape),3); gr/=gr.std(); return q,ss(rid+.28*gr,.42,.8)*e*s*ss(gr*.6+ND.gaussian_filter(rr.standard_normal(u.shape),12)*24,-1.1,.6)
for i in range(16):
    cx,cy,a0=r.uniform(0,N),r.uniform(0,N),r.normal(0,.5)
    for j in range(int(r.choice([1,3,4,4]))):
        x=cx+j*19*mm*math.cos(a0)+r.normal()*2*mm; y=cy+j*19*mm*math.sin(a0)-[0,7,8,1][j]*mm+r.normal()*2*mm; q,h=fp(x,y,a0+r.normal(0,.12),r.uniform(9.5,12)*mm,r.uniform(.6,1),int(r.integers(0,3))); ys=(int(y)+np.arange(-q,q+1))%N; xs=(int(x)+np.arange(-q,q+1))%N; FPm[np.ix_(ys,xs)]=np.maximum(FPm[np.ix_(ys,xs)],h)
P=np.clip(P*.75+FPm*(.35+1.1*P),0,1)
im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im)
for i in range(330):
    x,y,a,l=r.uniform(0,N),r.uniform(0,N),r.choice([r.normal(0,.12),r.uniform(0,3.14)]),r.exponential(28)*mm
    for ox in(-N,0,N): d.line([(x+ox+l*t*math.cos(a+.15*t),y+l*t*math.sin(a+.15*t)) for t in np.linspace(0,1,7)],fill=int(r.uniform(50,255)),width=int(r.choice([1,1,1,2])))
G=np.asarray(im.filter(ImageFilter.GaussianBlur(.5)),np.float32)/255
B=np.zeros((N,N),np.float32)
for i in range(70):
    x0=r.uniform(0,N); y0=r.uniform(0,N); l=r.uniform(40,300)*mm; w=r.uniform(1.2,3.6)*mm; ys=np.arange(int(l)); c=x0+np.cumsum(r.normal(0,.10,len(ys))+.05*np.sin(ys/90)); ww=w*(.75+.25*np.cos(ys/l*5))*np.sqrt(np.clip(1.02-ys/l,0,1)**.3)
    for y,cx,wk in zip(ys,c,ww):
        xs=np.arange(int(cx-2*w),int(cx+2*w)+1); q=np.abs(xs-cx); B[int(y0+y)%N,xs%N]=np.maximum(B[int(y0+y)%N,xs%N],np.exp(-((q-wk)/(.45*mm))**2)*.75+.10*(q<wk))
salt=ss(fbm(N,N,10,3,55)+.8*fbm(N,N,220,4,56),2.2,3.3); B=np.clip(ND.gaussian_filter(B,.8)*(.45+.35*fbm(N,N,60,4,57)).clip(0,1.2)+.9*salt,0,1)
save(np.stack([P,G,B],-1),'bronze_ov.jpg',92)

N=1024; Y,X=np.mgrid[0:N,0:N]/N; u=(X-.5)*2; v=1-Y; V=np.zeros((N,N))
t=np.arctan2(u*1.0,v+.10); w=t*21+fbm(N,N,300,4,60)*.55; V=np.maximum(np.exp(-((w/math.pi-np.round(w/math.pi))/.085)**2),.6*np.exp(-((w*2.03/math.pi-np.round(w*2.03/math.pi))/.10)**2)*ss(v,.3,.7))*ss(v,-.05,.2); br=fbm(N,N,120,5,61)
save(np.stack([.75*V*(.7+.3*fbm(N,N,40,3,62)).clip(0,1.3),(.5+.16*br).clip(0,1),(.5+.17*fbm(N,N,26,4,63,ay=3)).clip(0,1)],-1),'petal.jpg',92)
print('ok',[(f,os.path.getsize(OUT+f)//1024) for f in sorted(os.listdir(OUT))])
