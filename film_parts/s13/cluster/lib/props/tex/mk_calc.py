"""render script"""
import os,math
W,H=150,200
PX=26.6; CX=[-53.2+PX*i for i in range(5)]; CY=[17,-7.5,-32,-56.5,-81]
_L=[['MU','MRC','M-','M+','÷'],['%','7','8','9','×'],['+/-','4','5','6','−'],['▶','1','2','3','+'],['AC','0','00','.','=']]

WEAR={'0':.93,'1':.90,'00':.80,'=':.95,'+':.86,'5':.55,'2':.62,'3':.45,'.':.5,'6':.35,'AC':.55,'×':.5,'4':.4}
KEYS=[(t,CX[c],CY[r],21.4,18.8,'o' if t=='AC' else ('d' if t in '0123456789.' or t=='00' else 'g'),WEAR.get(t,.07)) for r,q in enumerate(_L) for c,t in enumerate(q)]
KEYS=[k if k[0]!='00' else (*k[:5],'d',k[6]) for k in KEYS]
COL={'d':(38,39,41),'g':(112,112,108),'o':(176,66,28)}; BODY=(158,152,136)
LENS=(0,68,134,42); WIN=(0,67,116,25.5)
if __name__=='__main__':
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
    HE=os.path.dirname(os.path.abspath(__file__))+'/'; FT=HE+'../../../fonts/'; S=20; r=np.random.default_rng(6)
    AR='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; HS=FT+'NotoSansSC-Bold.otf'; F=lambda p,mm: ImageFont.truetype(p,int(mm*S))
    def noise(w,h,cell,seed,oct=4):
        q=np.random.default_rng(seed); a=0;t=0;k=1
        for i in range(oct):
            c=max(2,cell/2**i); g=q.random((int(h/c)+3,int(w/c)+3)); b=np.asarray(Image.fromarray((g*255).astype('uint8')).resize((int(g.shape[1]*c)+1,int(g.shape[0]*c)+1),Image.BICUBIC),float)[:h,:w]/255; a=a+b*k; t+=k; k*=.6
        return a/t
    X=lambda x:(x+W/2)*S; Y=lambda y:(H/2-y)*S; w,h=W*S,H*S
    im=Image.new('RGB',(w,h),BODY); d=ImageDraw.Draw(im); n=noise(w,h,900,1); n2=noise(w,h,70,2)
    A=np.asarray(im,float); A=A*(1+(n-.5)[...,None]*.16)*np.array([1,1-.02,1-.06])

    ring=Image.new('L',(w,h),0); dr=ImageDraw.Draw(ring)
    for t,x,y,kw,kh,c,we in KEYS: dr.rounded_rectangle((X(x-kw/2-1.6),Y(y+kh/2+1.6),X(x+kw/2+1.6),Y(y-kh/2-1.6)),50,fill=int(120+100*we))
    ring=np.asarray(ring.filter(ImageFilter.GaussianBlur(22)),float)/255*np.clip(n2*1.9-.45,0,1); A=A*(1-ring[...,None]*.62)+np.array([42,33,22])*ring[...,None]*.5
    im=Image.fromarray(np.clip(A,0,255).astype('uint8')); d=ImageDraw.Draw(im)
    def ink(txt,x,y,font,col,wear,seed,anchor='mm',stroke=0):
        """render script"""
        m=Image.new('L',im.size if False else (int(34*S),int(26*S)),0); q=ImageDraw.Draw(m); q.text((m.width/2,m.height/2),txt,font=font,fill=255,anchor=anchor,stroke_width=stroke)
        a=np.asarray(m,float)/255; k=noise(m.width,m.height,150,seed,5); yy,xx=np.mgrid[-1:1:m.height*1j,-1:1:m.width*1j]; k=k-.16*np.exp(-(xx**2+yy**2)*5)+.04
        th=np.quantile(k,wear) if wear>.02 else -1; a*=np.clip((k-th)*22,0,1)*(1-.35*wear)+(.05 if wear<.9 else .025); m=Image.fromarray((a*255).astype('uint8')); im.paste(Image.new('RGB',m.size,col),(int(X(x)-m.width/2),int(Y(y)-m.height/2)),m)
    for i,(t,x,y,kw,kh,c,we) in enumerate(KEYS):
        base=np.array(COL[c],float); d.rounded_rectangle((X(x-kw/2),Y(y+kh/2),X(x+kw/2),Y(y-kh/2)),36,fill=COL[c]); big=t in '0123456789.' or t=='00'

        box=(int(X(x-kw/2)),int(Y(y+kh/2)),int(X(x+kw/2)),int(Y(y-kh/2))); a=np.asarray(im.crop(box),float); yy,xx=np.mgrid[-1:1:a.shape[0]*1j,-1:1:a.shape[1]*1j]; g=np.exp(-((xx-.08)**2+(yy-.12)**2)*2.2)*we; q=noise(a.shape[1],a.shape[0],60,50+i); a=a*(1+g[...,None]*.35*q[...,None])+g[...,None]*10; e=np.clip((np.maximum(abs(xx),abs(yy))-.74)*4,0,1)*q; a=a*(1-e[...,None]*.35)+np.array([92,82,66])*e[...,None]*.32; im.paste(Image.fromarray(np.clip(a,0,255).astype('uint8')),box[:2])
        fc=(232,230,222) if c!='g' else (24,24,26)
        if c=='o': fc=(240,236,225)
        if t=='▶':
            q=ImageDraw.Draw(im); a0,b0=X(x),Y(y); q.polygon([(a0-60,b0-46),(a0-60,b0+46),(a0+52,b0)],fill=fc)
        else: ink(t,x,y+.3,F(AR,13.5 if t in '÷×−+=' else 12.2 if big else 6.4),fc,we,100+i)
    d=ImageDraw.Draw(im)
    def small(t,x,y,mmh,col=(52,50,46),f=HS,anchor='mm'): d.text((X(x),Y(y)),t,font=F(f,mmh),fill=col,anchor=anchor)
    small('恒 达',-56,41.6,4.2); small('HENGDA',-39,41.5,3.6,f=AR); small('HD-1200',52,41.5,3.4,f=AR); small('双电源 · 12 位',8,41.4,2.6)
    for x,t in((-42,'F'),(-36,'4'),(-30,'2'),(-24,'0'),(-18,'A'),(24,'↑'),(30,'5/4'),(36,'↓')): small(t,x,30.0,2.2,f='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')

    x,y,a,b=LENS; d.rounded_rectangle((X(x-a/2-.3),Y(y+b/2+.3),X(x+a/2+.3),Y(y-b/2-.3)),40,fill=(17,17,18)); d.rounded_rectangle((X(x-a/2+2),Y(y+b/2-2),X(x+a/2-2),Y(y-b/2+2)),30,outline=(120,104,62),width=5)
    small('ELECTRONIC CALCULATOR',-37,85.6,2.3,(172,164,140),AR); small('12 DIGITS',47,85.6,2.3,(172,164,140),AR); small('TWO WAY POWER',45,50.0,1.9,(130,124,108),AR)

    q=np.random.default_rng(4); im=im.filter(ImageFilter.GaussianBlur(.8)); im.save(HE+'calc_top.jpg',quality=84)
    R=np.full((h//2,w//2),150.); R+=(noise(w//2,h//2,300,8)-.5)*60
    for i,(t,x,y,kw,kh,c,we) in enumerate(KEYS):
        x0,y0,x1,y1=[int(v/2) for v in(X(x-kw/2),Y(y+kh/2),X(x+kw/2),Y(y-kh/2))]; yy,xx=np.mgrid[-1:1:(y1-y0)*1j,-1:1:(x1-x0)*1j]; g=np.exp(-((xx-.08)**2+(yy-.12)**2)*2.0)*(.25+we); R[y0:y1,x0:x1]=165-g*105+(noise(x1-x0,y1-y0,40,70+i)-.5)*50
    Image.fromarray(np.clip(R,0,255).astype('uint8')).save(HE+'calc_top_r.jpg',quality=85)

    b=Image.new('RGB',(w//2,h//2),(132,127,113)); a=np.asarray(b,float)*(1+(noise(w//2,h//2,300,11)-.5)[...,None]*.25); b=Image.fromarray(a.astype('uint8')); d=ImageDraw.Draw(b); s2=10
    d.rounded_rectangle((420,1180,1080,1560),14,fill=(186,182,168)); fo=lambda m,p=HS: ImageFont.truetype(p,int(m*s2)); y=1200
    for t,m in(('恒达牌电子计算器',5),('型号 HD-1200    12 位',3.6),('电源 太阳能 + 1.5V 5号电池×1',3.4),('S/N 0731 4486',3.4),('温州恒达办公用品厂（虚构）'.replace('（虚构）',''),3.2)): d.text((450,y),t,font=fo(m),fill=(40,38,34)); y+=int(m*s2*1.75)
    d.text((720,560),'OPEN ▽',font=fo(3.2,'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),fill=(96,92,82),anchor='mm'); b.save(HE+'calc_bot.jpg',quality=84)

    p=Image.new('RGB',(1440,1700),(96,66,30)); d=ImageDraw.Draw(p); q=np.random.default_rng(3); cu=(120,96,36)
    for i in range(70):
        x,y=[int(v)*20 for v in(q.integers(2,70),q.integers(2,83))]; P=[(x,y)]
        for k in range(q.integers(3,8)):
            l=int(q.integers(2,16))*20; dx,dy=[(1,0),(0,1),(-1,0),(0,-1),(1,1),(-1,1)][q.integers(6)]; x=min(1420,max(20,x+dx*l)); y=min(1680,max(20,y+dy*l)); P.append((x,y))
        d.line(P,fill=cu,width=9)
        for x,y in(P[0],P[-1]): d.ellipse((x-13,y-13,x+13,y+13),fill=(150,146,134)); d.ellipse((x-4,y-4,x+4,y+4),fill=(20,14,8))
    for t,x,y,kw,kh,c,we in KEYS:
        X0,Y0=(x+72)*10,(75-y)*10+0; d.ellipse((X0-48,Y0-48,X0+48,Y0+48),fill=(24,22,22))
        for k in range(-4,5): d.line((X0-44,Y0+k*10,X0+44,Y0+k*10),fill=(70,56,24),width=3)
    for i in range(18): d.text((q.integers(30,1300),q.integers(20,1650)),f'{"RCDJ"[q.integers(4)]}{q.integers(1,40)}',font=ImageFont.truetype(AR,26),fill=(206,200,180))
    d.text((760,70),'HD-1200 MAIN  V2.1',font=ImageFont.truetype(AR,36),fill=(206,200,180)); p.filter(ImageFilter.GaussianBlur(.6)).save(HE+'calc_pcb.jpg',quality=84)

    c=Image.new('RGB',(912,1000),(20,60,44)); d=ImageDraw.Draw(c); d.rectangle((0,0,912,210),fill=(170,132,52)); d.rectangle((0,210,912,226),fill=(214,208,190))
    for k in(0,456): d.text((k+228,560),'山鹰',font=ImageFont.truetype(HS,150),fill=(220,214,196),anchor='mm'); d.text((k+228,690),'R6P  1.5V',font=ImageFont.truetype(AR,54),fill=(220,214,196),anchor='mm'); d.text((k+228,110),'+',font=ImageFont.truetype(AR,150),fill=(28,30,26),anchor='mm'); d.text((k+228,860),'5号 碳性电池',font=ImageFont.truetype(HS,38),fill=(200,194,176),anchor='mm')
    a=np.asarray(c,float); k=np.clip(noise(912,1000,120,5)*1.8-.95,0,1)[...,None]; a=a*(1-k*.6)+np.array([120,112,96])*k*.5; Image.fromarray(a.astype('uint8')).save(HE+'calc_cell.jpg',quality=84)
    for f in sorted(os.listdir(HE)):
        if f.startswith('calc_'): print(f,os.path.getsize(HE+f)//1024,'KB')
