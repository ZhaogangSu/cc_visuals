#!/usr/bin/env python3
"""render script"""
import os,math,json,random
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H_=os.path.dirname(os.path.abspath(__file__)); OUT=H_+'/tex/'; F=os.path.join(H_,'..','..','fonts')+'/'; os.makedirs(OUT,exist_ok=True)
W,H=1080,2400; META={}
ft=lambda h,b=False: ImageFont.truetype(F+('NotoSansSC-Bold.otf' if b else 'NotoSansSC-Regular.otf'),h)
def grad(stops):
    y=np.linspace(0,1,H); a=np.stack([np.interp(y,[s[0] for s in stops],[s[1][c] for s in stops]) for c in range(3)],-1)
    a=np.repeat(a[:,None],W,1)+np.random.default_rng(1).normal(0,.7,(H,W,1)); return Image.fromarray(a.clip(0,255).astype('uint8'))
def tx(d,x,y,s,h,c=(255,255,255),b=False,a='mm'): d.text((x,y),s,font=ft(h,b),fill=c,anchor=a)
def handset(im,x,y,s,ang,c):
    """render script"""
    k=4; g=Image.new('L',(s*k*2,s*k*2),0); d=ImageDraw.Draw(g); q=s*k
    d.arc((q-.80*q,q-.28*q,q+.80*q,q+1.32*q),208,332,fill=255,width=int(.24*q))
    for sx in(-1,1): d.rounded_rectangle((q+sx*.60*q-.21*q,q-.10*q,q+sx*.60*q+.21*q,q+.34*q),int(.09*q),fill=255)
    g=g.rotate(ang,Image.BICUBIC).resize((s*2,s*2),Image.LANCZOS); im.paste(c,(x-s,y-s),g)
def status(im,clock,batt,sig=(3,2),card2=True,c=(236,240,242)):
    d=ImageDraw.Draw(im); tx(d,64,62,clock,42,c,True,'lm'); x=1010
    d.rounded_rectangle((x-62,44,x,80),10,outline=c,width=4); d.rectangle((x+3,55,x+8,69),fill=c); w=int(50*batt/100); d.rounded_rectangle((x-56,50,x-56+w,74),5,fill=(232,72,56) if batt<=20 else c)
    tx(d,x-78,62,f'{batt}',32,c,True,'rm'); x-=150
    for s in sig[:2 if card2 else 1]:
        for i in range(4): h=9+i*8; d.rounded_rectangle((x-60+i*14,80-h,x-51+i*14,80),2,fill=c if i<s else (112,120,126))
        x-=74
    tx(d,x-8,62,'4G',28,c,True,'rm')
def icon(d,k,x,y,c):
    w=7
    if k=='静音':
        d.rounded_rectangle((x-15,y-40,x+15,y+10),15,outline=c,width=w); d.arc((x-30,y-26,x+30,y+30),0,180,fill=c,width=w); d.line((x,y+30,x,y+44),fill=c,width=w); d.line((x-38,y-38,x+38,y+42),fill=c,width=w)
    elif k=='键盘':
        for i in range(3):
            for j in range(3): d.ellipse((x-34+i*28,y-34+j*28,x-22+i*28,y-22+j*28),fill=c)
    elif k=='免提':
        d.polygon([(x-38,y-14),(x-18,y-14),(x+4,y-36),(x+4,y+36),(x-18,y+14),(x-38,y+14)],fill=c); d.arc((x-10,y-24,x+28,y+24),-55,55,fill=c,width=w); d.arc((x-14,y-42,x+46,y+42),-55,55,fill=c,width=w)
    elif k=='录音': d.ellipse((x-36,y-36,x+36,y+36),outline=c,width=w); d.ellipse((x-14,y-14,x+14,y+14),fill=c)
    elif k=='短信': d.rounded_rectangle((x-40,y-32,x+40,y+22),14,outline=c,width=w); d.polygon([(x-20,y+18),(x+4,y+18),(x-20,y+42)],fill=c)
    elif k=='备注': d.rounded_rectangle((x-30,y-38,x+30,y+38),8,outline=c,width=w); [d.line((x-16,y-16+i*16,x+16,y-16+i*16),fill=c,width=5) for i in range(3)]
    elif k=='返回': d.line([(x+16,y-32),(x-16,y),(x+16,y+32)],fill=c,width=9,joint='curve')
def head(im,x,y,r,ch,bg):
    k=4; g=Image.new('L',(2*r*k,)*2,0); ImageDraw.Draw(g).ellipse((0,0,2*r*k-1,2*r*k-1),fill=255); g=g.resize((2*r,2*r),Image.LANCZOS); im.paste(bg,(x-r,y-r),g); tx(ImageDraw.Draw(im),x,y-4,ch,int(r*1.02),(240,238,230),True)
def disc(im,x,y,r,c):
    k=4; g=Image.new('L',(2*r*k,)*2,0); ImageDraw.Draw(g).ellipse((0,0,2*r*k-1,2*r*k-1),fill=255); im.paste(c,(x-r,y-r),g.resize((2*r,2*r),Image.LANCZOS))
def navbar(d,c=(170,178,182)): d.rounded_rectangle((W/2-150,2360,W/2+150,2368),4,fill=c)
def save(im,n,q=94):
    im.save(OUT+n+'.jpg',quality=q,subsampling=0); a=np.asarray(im).astype(float)/255; L=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); META[n]=[round(float(v),5) for v in L.mean((0,1))]
def dial(n,cnt,miss):
    """render script"""
    im=grad([(0,(20,66,76)),(.45,(34,104,112)),(1,(12,40,50))] if not miss else [(0,(38,43,50)),(.5,(62,68,76)),(1,(24,27,32))]); status(im,'14:52',19); d=ImageDraw.Draw(im)
    if miss: tx(d,W/2,330,'无人接听',92,(255,128,104),True)
    else: tx(d,W/2-34,330,'正在拨号',84,(172,220,216))
    head(im,W//2,590,132,'建',(150,86,52)); d=ImageDraw.Draw(im)
    tx(d,W/2,880,'建平',218,b=True); tx(d,W/2,1048,'+1 646 555 0137',58,(178,196,200)); tx(d,W/2,1130,'美国 纽约　卡1 长途',44,(134,154,160))
    d.rounded_rectangle((216,1222,864,1352),65,fill=(12,24,28) if not miss else (58,34,30)); tx(d,W/2,1284,f'已拨 {cnt} 次',76,(255,206,120) if not miss else (255,190,150),True)
    ks=('静音','键盘','免提','录音') if not miss else('短信','备注','录音','键盘')
    for i,k in enumerate(ks):
        x=168+i*248; disc(im,x,1640,88,(38,76,82) if not miss else (58,62,68)); d=ImageDraw.Draw(im); icon(d,k,x,1640,(228,238,238)); tx(d,x,1776,k,42,(176,194,196))
    if miss:
        disc(im,330,2070,128,(70,74,80)); d=ImageDraw.Draw(im); icon(d,'返回',326,2070,(235,235,235)); tx(d,330,2244,'返回',44,(180,186,190))
        disc(im,750,2070,128,(38,166,92)); handset(im,750,2066,76,135,(255,255,255)); d=ImageDraw.Draw(im); tx(d,750,2244,'重拨',44,(180,220,196))
    else: disc(im,W//2,2070,140,(214,46,40)); handset(im,W//2,2058,86,0,(255,255,255)); d=ImageDraw.Draw(im)
    navbar(d); save(im,n)
def weng(n,ring):
    """render script"""
    im=grad([(0,(26,58,92)),(.5,(52,96,132)),(1,(18,38,64))]); status(im,'1:56',41,(2,0),False); d=ImageDraw.Draw(im)
    tx(d,W/2-(0 if ring else 34),310,'来电' if ring else '正在拨号',80,(196,220,238)); tx(d,W/2,540,'卡莱尔酒店',188,b=True); tx(d,W/2,790,'总机',188,b=True)
    tx(d,W/2,985,'+1 212 555 0176',62,(190,208,224)); tx(d,W/2,1072,'美国 纽约 曼哈顿',46,(150,176,198))
    if ring:
        for i,(k,x) in enumerate((('静音',250),('短信',830))): d.ellipse((x-80,1390,x+80,1550),fill=(64,104,138)); icon(d,k,x,1470,(230,238,244)); tx(d,x,1604,('静音','回短信')[i],44,(190,208,222))
        for x,c,a,s in((270,(214,46,40),0,'拒接'),(810,(36,168,88),135,'接听')): disc(im,x,1990,150,c); handset(im,x,1984,90,a,(255,255,255)); d=ImageDraw.Draw(im); tx(d,x,2202,s,58,(224,232,238))
    else:
        for i,k in enumerate(('静音','键盘','免提')): x=230+i*310; disc(im,x,1500,96,(64,104,138)); d=ImageDraw.Draw(im); icon(d,k,x,1500,(230,238,244)); tx(d,x,1650,k,46,(190,208,222))
        disc(im,W//2,1990,150,(214,46,40)); handset(im,W//2,1978,90,0,(255,255,255)); d=ImageDraw.Draw(im)
    for i in range(3):
        x=270+i*270
        if i==0: d.polygon([(x+16,2322),(x+16,2362),(x-18,2342)],outline=(190,204,216),width=5)
        elif i==1: d.ellipse((x-20,2322,x+20,2362),outline=(190,204,216),width=5)
        else: d.rounded_rectangle((x-18,2324,x+18,2360),5,outline=(190,204,216),width=5)
    save(im,n)

def noise(h,w,cell,rs):
    g=rs.random((max(2,int(h/cell))+3,max(2,int(w/cell))+3)).astype('f'); return np.asarray(Image.fromarray(g).resize((w,h),Image.BICUBIC))
def fbm(h,w,c,rs,o=4): return sum(noise(h,w,max(2,c/2**i),rs)*.5**i for i in range(o))/sum(.5**i for i in range(o))
def finger(A,cx,cy,ang,s,amp,rs,px,drag=0):
    """render script"""
    R=int(11*px*s*(1+drag)); y0,x0=max(0,int(cy)-R),max(0,int(cx)-R); y1,x1=min(A.shape[0],int(cy)+R),min(A.shape[1],int(cx)+R)
    if y1<=y0 or x1<=x0: return
    Y,X=np.mgrid[y0:y1,x0:x1].astype('f'); X=(X-cx)/px/s; Y=(Y-cy)/px/s; c,s_=math.cos(ang),math.sin(ang); u=X*c+Y*s_; v=(-X*s_+Y*c)/(1+drag)
    e=np.sqrt((u/6.6)**2+(v/8.8)**2); n=fbm(y1-y0,x1-x0,px*5,rs,3)-.5; core=np.hypot(u,(v+1.2)*.80); arch=v+.055*u*u; r=np.where(v<1.5,core,core*.55+arch*.55)+n*2.6
    ridge=np.clip(.5+.75*np.sin(r*2*math.pi/.47),0,1); pore=fbm(y1-y0,x1-x0,px*.35,rs,2)
    m=np.clip((1.02-e+n*.45)*4,0,1)*np.clip(.35+1.3*fbm(y1-y0,x1-x0,px*3.5,rs,2)-.25,0,1); k=(.22+.78*ridge*(.55+.7*pore)) if not drag else .55+.35*ridge*(1-min(1,drag))
    A[y0:y1,x0:x1]=np.maximum(A[y0:y1,x0:x1],amp*m*k)
def film(n,seed,wmm,hmm,prints,swipes,crack=None,scr=60,dust=1.0,h=4096):
    rs=np.random.default_rng(seed); r=random.Random(seed); px=h/hmm; w=int(wmm*px); g=np.zeros((h,w),'f')
    base=fbm(h,w,px*22,rs)*fbm(h,w,px*4,rs); g+=np.clip((base-.20)*.9,0,.24)
    for x0,y0,x1,y1,wd,am in swipes:
        L=math.hypot(x1-x0,y1-y0); Y,X=np.mgrid[0:h,0:w].astype('f'); X/=px; Y/=px; ux,uy=(x1-x0)/L,(y1-y0)/L; t=(X-x0)*ux+(Y-y0)*uy; q=-(X-x0)*uy+(Y-y0)*ux+.0035*(t-L/2)**2
        fib=np.interp(q,np.linspace(-20,20,900),np.convolve(rs.random(906),np.ones(7)/7,'valid')); m=np.clip(1.15-np.abs(q)/(wd/2),0,1)*np.clip(t/7,0,1)*np.clip((L-t)/22,0,1); g=np.maximum(g*(1-.65*np.clip(m*2,0,1)),am*m*np.clip(fib*2.6-.8,0,1))
    for x,y,a,s,am,dr in prints: finger(g,x*px,y*px,a,s,am,rs,px,dr)

    k=2; b=Image.new('L',(w,h),0); d=ImageDraw.Draw(b)
    for i in range(int(900*dust)):
        x,y=r.random()*w,r.random()*h; q=abs(r.gauss(0,1.0))+.4; c=int(60+r.random()*150)
        if r.random()<.06: a=r.random()*6; l=r.uniform(.3,1.6)*px; d.line([(x+math.cos(a+j*.25)*l*j/5,y+math.sin(a+j*.25)*l*j/5) for j in range(6)],fill=c,width=1)
        else: d.ellipse((x-q,y-q,x+q,y+q),fill=c)
    for i in range(scr):
        x,y=r.random()*w,r.random()*h; a=r.gauss(1.3,.7); l=r.expovariate(1/6)*px; d.line((x,y,x+math.cos(a)*l,y+math.sin(a)*l),fill=int(30+90*r.random()**2),width=1 if r.random()<.85 else 2)
    b=np.asarray(b).astype('f')/255; Y,X=np.mgrid[0:h,0:w].astype('f'); ed=np.minimum(np.minimum(X,w-1-X),np.minimum(Y,h-1-Y))/px; en=fbm(h,w,px*7,rs)
    b=np.maximum(b,np.clip(1-ed/(.30+1.9*np.clip(en-.42,0,1)*3*dust),0,1)*(.35+.9*fbm(h,w,px*.35,rs,2))*.9*dust)
    cr=np.zeros((h,w),'f'); sh=np.zeros((h//2,w//2,2),'f')
    if crack:
        cx,cy=crack[0]*px,crack[1]*px; rc=random.Random(crack[2]); I=Image.new('L',(w,h),0); d=ImageDraw.Draw(I); rays=[]; na=13
        for i in range(na):
            a=math.radians(94+(176-94)*(i+rc.uniform(.15,.85))/na) if crack[3] else rc.uniform(0,6.28); L=(rc.uniform(9,24) if i%4 else rc.uniform(44,84))*px; p=[(cx,cy)]; t=0; aa=a
            while t<L:
                q=rc.uniform(1.2,3.6)*px; aa=a+(aa-a)*.75+rc.gauss(0,.085); p.append((p[-1][0]+math.cos(aa)*q,p[-1][1]+math.sin(aa)*q)); t+=q
            rays.append(p); [d.line((*p[j],*p[j+1]),fill=int(255*max(.35,1-j/len(p)*.75)),width=4 if j<len(p)*.3 else 3 if j<len(p)*.65 else 2) for j in range(len(p)-1)]
            if L>40*px:
                j=len(p)//2; bb=aa+rc.choice((-1,1))*.5; q=[p[j]]
                for _ in range(7): bb+=rc.gauss(0,.1); q.append((q[-1][0]+math.cos(bb)*2.4*px,q[-1][1]+math.sin(bb)*2.4*px))
                d.line(q,fill=170,width=2)
        for rr in(4.2,8.5,15):
            for p,q in zip(rays,rays[1:]):
                def at(P,R):
                    for a,b_ in zip(P,P[1:]):
                        if math.hypot(b_[0]-cx,b_[1]-cy)>=R: return b_
                if rc.random()<(.95 if rr<9 else .55):
                    u,v=at(p,rr*px*rc.uniform(.85,1.15)),at(q,rr*px*rc.uniform(.85,1.15))
                    if u and v: mx=((u[0]+v[0])/2+rc.gauss(0,.4)*px,(u[1]+v[1])/2+rc.gauss(0,.4)*px); d.line((u,mx,v),fill=225,width=3)
        L_=np.asarray(I).astype('f')/255; halo=np.asarray(I.filter(ImageFilter.GaussianBlur(px*.24))).astype('f')/255; dd=np.hypot(X-cx,Y-cy)/px
        pow_=np.clip(1-dd/5.5,0,1)**1.6*(fbm(h,w,px*.5,rs,3)>.47); cr=np.maximum.reduce([L_,halo*1.5,pow_*.85]).clip(0,1)

        lab=Image.fromarray(((L_<.12)*255).astype('uint8')).resize((w//2,h//2),Image.NEAREST); k=2; it=0; rs2=random.Random(5)
        for p,q in zip(rays,rays[1:]):
            for fr in(.12,.3,.55,.85):
                a=p[int(fr*(len(p)-1))]; b_=q[int(fr*(len(q)-1))]; s=(int((a[0]+b_[0])/4),int((a[1]+b_[1])/4))
                if 0<=s[0]<w//2 and 0<=s[1]<h//2 and math.hypot(s[0]*2-cx,s[1]*2-cy)<26*px and lab.getpixel(s)==255:
                    it+=1; ImageDraw.floodfill(lab,s,it)
        la=np.asarray(lab)
        for i in range(1,it+1):
            m=la==i
            if m.mean()<.02: sh[m]=(rs2.uniform(-1,1),rs2.uniform(-1,1))
    Image.fromarray((np.stack([g,cr,b],-1).clip(0,1)*255).astype('uint8')).save(OUT+n+'.jpg',quality=88,subsampling=0)
    if crack: Image.fromarray((np.dstack([sh*.5+.5,np.full(sh.shape[:2],.5,'f')])*255).astype('uint8')).save(OUT+n+'_碎片.png',optimize=True)
def leak(n,seed,spots):
    """render script"""
    w,h=270,600; rs=np.random.default_rng(seed); Y,X=np.mgrid[0:h,0:w].astype('f'); X/=w; Y/=h; a=.16+.05*fbm(h,w,90,rs)
    a+=sum(.20*np.exp(-((X-(i+.5)/7)/.05)**2-((1-Y)/.022)**2) for i in range(7))+.16*np.exp(-(1-Y)/.05)+.10*np.exp(-Y/.02)+.10*np.exp(-X/.018)+.08*np.exp(-(1-X)/.018)
    for x,y,rx,ry,am in spots: a+=am*np.exp(-((X-x)/rx)**2-((Y-y)/ry)**2)
    Image.fromarray((a.clip(0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(2)).save(OUT+n+'.png')
if __name__=='__main__':
    for c in(316,317): dial(f'redmi_拨号{c}',c,False); dial(f'redmi_无人{c}',c,True)
    weng('weng_来电',True); weng('weng_拨号',False)
    json.dump(META,open(OUT+'redmi_ui.json','w'),ensure_ascii=False,indent=0)
    R=random.Random(3)
    pr=[(38+R.gauss(0,3),144+R.gauss(0,2.5),R.gauss(-.15,.2),R.uniform(.85,1.05),R.uniform(.5,.9),0) for _ in range(5)]+[(R.uniform(8,66),R.uniform(20,150),R.gauss(-.3,.5),R.uniform(.8,1.1),R.uniform(.22,.6),R.choice((0,0,.25))) for _ in range(11)]
    film('redmi_膜',31,73.2,162.2,pr,[(50,136,32,60,15,.55),(24,120,30,42,12,.35),(12,70,60,82,13,.3)],crack=(71.6,1.4,8,1),scr=70,dust=1.2)
    pr=[(R.uniform(8,68),R.uniform(20,150),R.gauss(.3,.5),R.uniform(1.0,1.2),R.uniform(.3,.8),R.choice((0,0,.3))) for _ in range(15)]
    film('weng_膜',77,74.6,160.4,pr,[(24,140,44,58,17,.6),(56,125,48,50,14,.45),(10,100,64,112,15,.35)],scr=170,dust=1.0)
    leak('redmi_漏光',4,[(.02,.02,.16,.05,.35),(1,.99,.2,.05,.45),(0,.62,.05,.09,.22)]); leak('weng_漏光',9,[(0,1,.22,.06,.45),(1,0,.14,.05,.3)])
