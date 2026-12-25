"""render script"""
import numpy as np, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
H=os.path.dirname(os.path.abspath(__file__)); FD=os.path.join(H,'..','..','fonts'); pi=math.pi
W,Hh=4096,1733; mm=W/156.
def font(n,s): return ImageFont.truetype(os.path.join(FD,n),int(s))
def noise(w,h,cell,oct=4,seed=0,rough=.5,ax=1.):
    r=np.random.RandomState(seed); o=np.zeros((h,w),np.float32); a=1; t=0
    for i in range(oct):
        c=max(1.5,cell/2**i); g=r.rand(max(2,int(h/c)+2),max(2,int(w/c/ax)+2)).astype(np.float32)
        o+=a*np.asarray(Image.fromarray(g).resize((w,h),Image.BICUBIC)); t+=a; a*=rough
    return o/t
def layer(): i=Image.new('L',(W,Hh),0); return i,ImageDraw.Draw(i)
def rosette(d,cx,cy,r0,r1,n,m,k,wd=3,v=255,sq=1.):
    """render script"""
    t=np.linspace(0,2*pi,1500)
    for i in range(k):
        p=2*pi*i/k; r=(r0+r1)/2+(r1-r0)/2*(.72*np.sin(n*t+p)+.28*np.sin(m*t-2*p))
        d.line(list(zip((cx+r*np.cos(t))*mm,(cy+r*np.sin(t)*sq)*mm)),fill=v,width=wd)
def wave(d,x0,x1,y0,y1,per,k,wd=3,v=255,vert=False):
    n=int(abs(x1-x0)*6)+2; t=np.linspace(x0,x1,n); c=(y0+y1)/2; a=(y1-y0)/2
    for i in range(k):
        p=2*pi*i/k; q=c+a*(.75*np.sin(2*pi*t/per+p)+.25*np.sin(4*pi*t/per-p)); P=zip(t*mm,q*mm) if not vert else zip(q*mm,t*mm); d.line(list(P),fill=v,width=wd)
def ink(base,mask,col,a=1.):
    m=np.asarray(mask,np.float32)[...,None]/255*a; return base*(1-m)+np.array(col,np.float32)*m
def disc(cx,cy,r,soft=1):
    i,d=layer(); d.ellipse([(cx-r)*mm,(cy-r)*mm,(cx+r)*mm,(cy+r)*mm],fill=255); return i
def border(d,ins=4.2):
    for a,b in((ins,2),(ins+.7,2),(ins+6.2,3)): d.rectangle([a*mm,a*mm,(156-a)*mm,(66-a)*mm],outline=255,width=b)
    e=ins+3.45; w=2.3
    for y in(e,66-e): wave(d,ins+7,156-ins-7,y-w,y+w,7.1,5)
    for x in(e,156-e): wave(d,ins+7,66-ins-7,x-w,x+w,7.1,5,vert=True)
    for x in(e,156-e):
        for y in(e,66-e): rosette(d,x,y,.3,2.9,8,3,5)
def numeral(txt,x,y,size,hatch=True,out=3):
    i,d=layer(); f=font('NotoSerifSC-Bold.otf',size*mm); d.text((x*mm,y*mm),txt,font=f,fill=255,anchor='mm'); ed=ImageChops.subtract(i.filter(ImageFilter.MaxFilter(out*2+1)),i)
    if not hatch: return i
    h,e=layer();
    for q in range(-Hh,W,int(.36*mm)): e.line([(q,0),(q+Hh,Hh)],fill=230,width=4)
    return ImageChops.lighter(ImageChops.multiply(i,h),ed)
def paper(seed,tint):
    n=noise(W,Hh,900,3,seed); f=noise(W,Hh,5,2,seed+1,ax=2.5); b=np.array(tint,np.float32)*(1+(n-.5)[...,None]*.06+(f-.5)[...,None]*.05); return b
def face(side):
    g1,g2,g3=(52,74,62),(92,116,98),(122,112,84); base=paper(3+side,(203,205,186))
    x=np.linspace(0,1,W,dtype=np.float32)[None,:,None]; y=np.linspace(0,1,Hh,dtype=np.float32)[:,None,None]
    in_,d=layer(); d.rectangle([4.2*mm,4.2*mm,151.8*mm,61.8*mm],fill=255)
    base=ink(base,in_,(158,177,154),.78); g=np.exp(-((x-.42)/.2)**2); base=base*(1-g*.22*(np.asarray(in_)[...,None]/255))+np.array((196,184,142),np.float32)*g*.22*(np.asarray(in_)[...,None]/255)

    l,d=layer()
    for i in range(74):
        t=np.linspace(10.6,145.4,900); q=9+i*.66+1.5*np.sin(t*.19+i*.11)*np.cos(t*.043+i*.05)+.5*np.sin(t*.71-i*.23); d.line([(a*mm,b*mm) for a,b in zip(t,q) if 10.6<b<55.4],fill=255,width=2)
    base=ink(base,l,g2,.62)
    l,d=layer(); border(d); base=ink(base,l,g1,.92)
    if side==0:
        cx,cy=108,33
        l,d=layer(); rosette(d,cx,cy,14.8,22.0,24,7,15); rosette(d,cx,cy,13.2,16.2,48,11,6); base=ink(base,l,g1,.80)
        i=disc(cx,cy,13.2); base=ink(base,i,(196,200,180),.94)
        l,d=layer()
        for r,w in((13.2,5),(12.6,2),(22.3,3)): d.ellipse([(cx-r)*mm,(cy-r)*mm,(cx+r)*mm,(cy+r)*mm],outline=255,width=w)
        base=ink(base,l,g1,.9)
        l,d=layer(); rosette(d,42,34,2,19,12,5,14,sq=.72); base=ink(base,l,g3,.62)
        base=ink(base,numeral('20',42,33.4,23).filter(ImageFilter.GaussianBlur(1.2)),(38,58,48),.95)
        base=ink(base,numeral('20',137.5,17,7.5,False),g1,.85); base=ink(base,numeral('20',18.5,49.5,6,False),g1,.8)
        l,d=layer(); d.text((73*mm,17.5*mm),'存单',font=font('NotoSerifSC-Regular.otf',5.2*mm),fill=255,anchor='mm'); base=ink(base,l.filter(ImageFilter.GaussianBlur(5)),g1,.75)
        l,d=layer(); r=np.random.RandomState(4)
        for j,yy in enumerate((24.5,27.3,30.1)):
            q=66.
            while q<80: w=r.uniform(.5,1.5); d.rectangle([q*mm,yy*mm,(q+w)*mm,(yy+.9)*mm],fill=int(r.uniform(120,255))); q+=w+r.uniform(.3,.7)
        q=122.
        for j in range(9): d.text((q*mm,51.5*mm),str(r.randint(10)),font=font('FilmSerif.ttf',3.6*mm),fill=255,anchor='mm'); q+=2.35
        base=ink(base,l.filter(ImageFilter.GaussianBlur(5)),(96,58,48),.7)
    else:
        cx,cy=78,33
        l,d=layer(); rosette(d,cx,cy,1,21,18,5,18,sq=1.); rosette(d,cx,cy,19,23,36,9,8); base=ink(base,l,g1,.78)
        i=disc(cx,cy,9.6); base=ink(base,i,(188,196,174),.9); l,d=layer(); d.ellipse([(cx-9.6)*mm,(cy-9.6)*mm,(cx+9.6)*mm,(cy+9.6)*mm],outline=255,width=5); base=ink(base,l,g1,.9)
        base=ink(base,numeral('20',cx,cy-.4,9.5),(38,58,48),.92)
        for c in(33,123): l,d=layer(); rosette(d,c,33,3,15,10,4,13); rosette(d,c,33,14,16.5,30,7,6); base=ink(base,l,g2,.8); base=ink(base,disc(c,33,3),(180,190,168),.9)
        for a,b in((18.5,17),(137.5,49)): base=ink(base,numeral('20',a,b,6,False),g1,.8)
    base=ink(base,numeral('',1,1,1,False),g1); return Image.fromarray(np.clip(base,0,255).astype(np.uint8)).resize((2048,866),Image.LANCZOS)
face(0).save(H+'/cash_front.jpg',quality=88); face(1).save(H+'/cash_back.jpg',quality=88)

w,h=2048,866; X,Y=np.meshgrid(np.linspace(-78,78,w),np.linspace(-33,33,h)); r=np.random.RandomState(8); ht=np.zeros((h,w)); rub=np.zeros((h,w)); wob=(noise(w,h,160,4,5)-.5)*2.6
def crease(a,b,c,k,wd):
    global ht,rub
    d=a*X+b*Y-c+wob*r.uniform(.3,1); on=np.clip(noise(w,h,240,3,r.randint(999))*2.4-.7,0,1) if k<.8 else 1
    ht+=k*on*(np.exp(-(d/wd)**2)-.35*np.exp(-(d/(wd*4))**2)); rub+=abs(k)*on*np.exp(-(d/(wd*.55))**2)
crease(1,0,.6,1,.55); crease(1,0,-38.5,.6,.5); crease(1,0,39.5,.55,.5); crease(0,1,1.2,.65,.5)
for i in range(34): t=r.uniform(0,pi); a,b=math.cos(t),math.sin(t); crease(a,b,a*r.uniform(-80,80)+b*r.uniform(-34,34),r.choice([-1,1])*r.uniform(.12,.45),r.uniform(.25,.6))

for s in(70,30,14):
    n=noise(w,h,s*2.,1,int(s)); m=noise(w,h,s*2.3,1,int(s)+50); ht+=(np.abs(n-.5)+np.abs(m-.5))*s/70*1.0
ht=ht+.12*noise(w,h,5,2,77); ht=(ht-np.percentile(ht,.5))/(np.percentile(ht,99.5)-np.percentile(ht,.5))
ed=np.minimum(78-np.abs(X),33-np.abs(Y)); ce=np.hypot(78-np.abs(X),33-np.abs(Y))
dirt=.62*np.clip(noise(w,h,420,5,21,.6)*2-.62,0,1)+.55*np.exp(-ed/3.2)*(.4+noise(w,h,120,4,22))+.30*np.exp(-np.abs(X-.6)/2.2)+.35*np.exp(-ce/9)
def ring(cx,cy,R,k):
    global dirt; d=np.hypot(X-cx,Y-cy)-R+(noise(w,h,130,3,int(R*7))-.5)*7; dirt+=k*(np.exp(-(d/.5)**2)+.30*(d<0))
ring(-46,14,13,.30); ring(38,-20,9,.22); ring(66,20,17,.18)
for i in range(120): x,y,q=r.uniform(-78,78),r.uniform(-33,33),r.uniform(.12,.7)**1.5; dirt+=r.uniform(.2,.7)*np.exp(-((X-x)**2+(Y-y)**2)/q**2)
rub=np.clip(rub*.9+.8*np.exp(-ed/.7)+.5*np.exp(-ce/2.6),0,1)*np.clip(noise(w,h,18,3,31)*2.2-.45,.1,1)
Image.fromarray((np.clip(np.stack([ht,dirt,rub],2),0,1)*255).astype(np.uint8)).save(H+'/cash_wear.jpg',quality=90,subsampling=0)

w,h=1536,263; m=w/175; b=np.array((214,206,186),np.float32)*(1+(noise(w,h,6,2,1,ax=3)-.5)[...,None]*.10+(noise(w,h,300,3,2)-.5)[...,None]*.14); S=Image.new('L',(w,h),0); d=ImageDraw.Draw(S)
for y in(3,4,26,27): d.line([(0,y*m),(w,y*m)],fill=200,width=2 if y in(4,26) else 4)
b=ink(b,S.filter(ImageFilter.GaussianBlur(.7)),(70,92,84),.7); S=Image.new('L',(w,h),0); d=ImageDraw.Draw(S)
for cx in(68,142): d.rectangle([(cx-13)*m,8*m,(cx+13)*m,21*m],outline=255,width=5); d.text((cx*m,14.3*m),'已点',font=font('NotoSerifSC-Bold.otf',9*m),fill=255,anchor='mm')
S=S.rotate(1.6,Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.3)); S=np.asarray(S,np.float32)*np.clip(noise(w,h,26,4,7)*2.3-.45,0,1); b=ink(b,S,(150,44,38),.72); Image.fromarray(np.clip(b,0,255).astype(np.uint8)).save(H+'/cash_strap.jpg',quality=88)

D={'0':[[(.5,0),(.15,.2),(.05,.55),(.25,.95),(.6,.95),(.85,.6),(.8,.2),(.5,.02)]],'1':[[(.35,.12),(.55,0),(.5,1)]],'2':[[(.1,.25),(.3,.02),(.7,.05),(.8,.3),(.5,.65),(.05,.98),(.45,.92),(.95,.97)]],'3':[[(.1,.1),(.5,0),(.8,.2),(.4,.45),(.85,.65),(.6,.98),(.05,.9)]],'4':[[(.55,0),(.05,.65),(.95,.6)],[(.65,.35),(.6,1.05)]],'6':[[(.75,.02),(.25,.4),(.1,.8),(.45,1),(.8,.75),(.5,.55),(.15,.75)]],'7':[[(.05,.08),(.9,.03),(.45,1)]],'8':[[(.8,.12),(.4,0),(.15,.22),(.75,.68),(.5,1),(.12,.8),(.75,.3),(.82,.1)]],'5':[[(.8,.03),(.25,.05),(.15,.45),(.6,.4),(.85,.7),(.5,1),(.05,.9)]],'x':[[(.1,.35),(.8,.9)],[(.8,.3),(.1,.95)]],'=':[[(.05,.45),(.85,.4)],[(.08,.7),(.9,.66)]],'v':[[(0,.55),(.3,1),(1.2,-.2)]]}
for idx,rows in enumerate((['20x100','=2000','47v'],['36x2000','72000','v'])):
    w,h=1400,812; m=w/100; r=np.random.RandomState(idx+3); b=np.array((216,207,180),np.float32)*(1+(noise(w,h,5,2,idx)-.5)[...,None]*.07+(noise(w,h,400,4,idx+9)-.5)[...,None]*.20); S=Image.new('L',(w,h),0); d=ImageDraw.Draw(S)
    for y in range(7,58,8): d.line([(0,y*m),(w,(y+.2)*m)],fill=255,width=3)
    b=ink(b,S.filter(ImageFilter.GaussianBlur(.8)),(120,140,156),.45); P=np.zeros((h,w),np.float32)
    for j,tx in enumerate(rows):
        x=(11+j*7+r.uniform(-2,2)); y0=7+j*16.5; s=12.5 if j<2 else 11
        for c in tx:
            for st in D[c]:
                q=np.array(st)*[.62,1]*s+[x,y0]+r.normal(0,.22,(len(st),2)); t=np.linspace(0,len(q)-1,90);
                f=lambda k:np.interp(t,range(len(q)),q[:,k]); a=np.stack([f(0),f(1)],1); ker=np.ones(17)/17; a=np.stack([np.convolve(np.pad(a[:,k],8,mode='edge'),ker,'valid') for k in(0,1)],1)
                L=Image.new('L',(w,h),0); e=ImageDraw.Draw(L); pr=np.interp(np.linspace(0,1,90),np.linspace(0,1,6),r.uniform(.55,1,6))
                for i in range(89): e.line([tuple(a[i]*m),tuple(a[i+1]*m)],fill=int(255*pr[i]),width=int(5+3*pr[i]))
                P=np.maximum(P,np.asarray(L.filter(ImageFilter.GaussianBlur(1.1)),np.float32))
            x+=s*(.72 if c!='1' else .5)+r.uniform(-.3,.6)
    P*=np.clip(noise(w,h,3.5,2,idx+40)*2.6-.55,.15,1); b=ink(b,P,(40,38,41),.95); b*=1-.30*np.clip(noise(w,h,500,4,idx+70)*2-1,0,1)[...,None]
    Image.fromarray(np.clip(b,0,255).astype(np.uint8)).save(H+f'/cash_slip{idx}.jpg',quality=88)
