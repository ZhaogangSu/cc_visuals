"""render script"""
import os,math,random,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); TX=H+'/tex/'; FD=os.path.join(H,'..','..','fonts')+'/'
ft=lambda n,s:ImageFont.truetype(FD+n,s); SN,SB,SR='NotoSansSC-Regular.otf','NotoSansSC-Bold.otf','NotoSerifSC-Bold.otf'
def noise(w,h,cell,seed,oct=4):
    r=np.random.RandomState(seed); a=np.zeros((h,w),np.float32); s=0
    for o in range(oct):
        c=max(2,cell/2**o); g=Image.fromarray((r.rand(int(h/c)+3,int(w/c)+3)*255).astype(np.uint8)).resize((w,h),Image.BICUBIC); k=.55**o; a+=np.asarray(g,np.float32)/255*k; s+=k
    return a/s
def mul(im,f,col=(0,0,0)):
    a=np.asarray(im,np.float32); f=np.clip(f,0,1)[...,None]; return Image.fromarray(np.clip(a*(1-f)+np.array(col,np.float32)*f,0,255).astype(np.uint8))
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def scale():
    k=16; W,Hh=84*k,322*k; im=Image.new('RGB',(W,Hh),(222,219,204)); d=ImageDraw.Draw(im); y0=Hh-12*k; ink=(28,28,30); red=(150,26,22); cx=W//2
    d.rectangle((cx-5.6*k,5*k,cx+5.6*k,Hh-4*k),fill=(236,235,226))
    for x in(cx-7*k,cx+7*k): d.line((x,y0-300*k,x,y0),fill=ink,width=5)
    for m in range(0,301,2):
        y=y0-m*k; L=(9.5 if m%20==0 else 7 if m%10==0 else 4.4)*k; d.line((cx-7*k-L,y,cx-7*k,y),fill=ink,width=6 if m%10==0 else 4)
        if m%20==0: d.text((cx-7*k-L-1.2*k,y),str(m),font=ft(SB,int(5.6*k)),fill=red if m in(140,) else ink,anchor='rm')
    for q in range(0,401,5):
        y=y0-q/10*7.50062*k
        if y<y0-300*k: break
        L=(9.5 if q%20==0 else 7 if q%10==0 else 4.4)*k; d.line((cx+7*k,y,cx+7*k+L,y),fill=ink,width=6 if q%10==0 else 4)
        if q%20==0: d.text((cx+7*k+L+1.2*k,y),str(q//10),font=ft(SB,int(5.6*k)),fill=ink,anchor='lm')
    d.text((9*k,4.6*k),'mmHg',font=ft(SB,int(4.6*k)),fill=ink,anchor='lm'); d.text((W-9*k,4.6*k),'kPa',font=ft(SB,int(4.6*k)),fill=ink,anchor='rm')

    for i,c in enumerate('榕宁牌'): d.text((W-8*k,(212+i*10)*k),c,font=ft(SR,8*k),fill=red,anchor='mm')
    for i,c in enumerate('台式血压计'): d.text((W-8*k,(246+i*7)*k),c,font=ft(SN,int(4.6*k)),fill=ink,anchor='mm')
    d.text((8*k,Hh-6*k),'No. 8706142',font=ft(SN,int(3*k)),fill=ink,anchor='lm')
    im=im.filter(ImageFilter.GaussianBlur(.9)); n=noise(W,Hh,900,1); f=noise(W,Hh,60,2,5); im=mul(im,.30*ss(n,.42,.72)+.06*f,(168,138,82))
    e=np.minimum.reduce([np.tile(np.arange(W),(Hh,1)),np.tile(W-1-np.arange(W),(Hh,1)),np.tile(np.arange(Hh)[:,None],(1,W)),np.tile(Hh-1-np.arange(Hh)[:,None],(1,W))]).astype(np.float32); im=mul(im,.34*np.exp(-e/(2.2*k))*ss(f,.3,.7),(70,48,26))
    g=noise(W,Hh,26,5,3); im=mul(im,.75*ss(g,.80,.86),(92,58,30)); d=ImageDraw.Draw(im,'RGBA'); r=random.Random(4)
    for _ in range(46): x,y=r.uniform(0,W),r.uniform(0,Hh); a=r.gauss(1.5,.35); l=r.uniform(30,420); d.line((x,y,x+l*math.cos(a),y+l*math.sin(a)),fill=(110,100,80,r.randint(30,90)),width=r.choice((1,1,2)))
    im.save(TX+'bpn_scale.jpg',quality=88)
def cuff():
    W,Hh=4096,1196; k=W/480; im=Image.new('RGB',(W,Hh),(47,58,74)); d=ImageDraw.Draw(im); r=random.Random(2)
    R=lambda a,b,c,e,**q:d.rectangle((a*k,b*k,c*k,e*k),**q)
    R(385,26,472,114,fill=(38,42,49)); R(385,26,472,114,outline=(24,27,33),width=5)
    R(232,30,372,110,fill=(56,67,82))
    lab=(205,203,190); d.text((130*k,40*k),'榕宁',font=ft(SR,int(15*k)),fill=lab,anchor='mm'); d.text((130*k,56*k),'成人用　臂围 22–32 cm',font=ft(SN,int(6.4*k)),fill=lab,anchor='mm')
    d.text((130*k,112*k),'此处对准动脉',font=ft(SB,int(6.6*k)),fill=lab,anchor='mm'); d.polygon([(126*k,118*k),(134*k,118*k),(130*k,126*k)],fill=lab); R(24,66,236,67,fill=lab)
    a=np.asarray(im,np.float32); f=noise(W,Hh,9,3,3)[...,None]; b=np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)),np.float32); im=Image.fromarray(np.clip(b*(.80+.36*f),0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
    for y in(7,10.5,129.5,133):
        x=5
        while x<475: d.line((x*k,y*k+r.uniform(-1,1),(x+2.1)*k,y*k+r.uniform(-1,1)),fill=(118,126,136),width=5); x+=3
    for x in(5,234,383,474):
        y=8
        while y<132: d.line((x*k,y*k,x*k+r.uniform(-1,1),(y+2.1)*k),fill=(118,126,136),width=5); y+=3
    n=noise(W,Hh,520,8); m=noise(W,Hh,120,9); im=mul(im,.42*ss(n,.46,.74),(112,112,108)); im=mul(im,.30*ss(m,.58,.78),(26,26,28)); e=np.minimum(np.arange(Hh),Hh-1-np.arange(Hh))[:,None].astype(np.float32); im=mul(im,.5*np.exp(-e/14)*ss(m,.35,.6),(140,142,142))
    d=ImageDraw.Draw(im,'RGBA')
    for _ in range(420): x,y,a,l=r.uniform(0,W),r.uniform(0,Hh),r.uniform(0,6.3),r.uniform(8,46); d.arc((x,y,x+l,y+l*.6),a*57,a*57+r.uniform(60,200),fill=(170,172,170,r.randint(40,130)),width=1)
    im.save(TX+'bpn_cuff.jpg',quality=88)
def bowl():
    W,Hh=4096,1024; r=random.Random(12); ho=int(Hh*.7); ink=Image.new('L',(W*2,Hh*2),0); d=ImageDraw.Draw(ink)
    def stroke(P,w,a):
        n=len(P)
        for i in range(n-1):
            t=i/(n-1); q=w*math.sin(math.pi*min(1,.12+t*.95))**.7*(1-.55*t); steps=max(2,int(math.hypot(P[i+1][0]-P[i][0],P[i+1][1]-P[i][1])/2))
            for j in range(steps): u=j/steps; x=P[i][0]*(1-u)+P[i+1][0]*u; y=P[i][1]*(1-u)+P[i+1][1]*u; q_=max(1.2,q); [d.ellipse((x+o-q_,y-q_,x+o+q_,y+q_),fill=a) for o in(0,2*W,-2*W) if -40<x+o<2*W+40]
    def leaf(x,y,a,l,w,b,c=170): stroke([(x+l*t*math.cos(a+b*t),y-l*t*math.sin(a+b*t)) for t in np.linspace(0,1,14)],w,c)
    def line(y,w,a):
        ph=[r.uniform(0,6) for _ in range(3)]; P=[(x,y+2.2*math.sin(x*2*math.pi/W+ph[0])+1.5*math.sin(x*5*math.pi/W+ph[1])) for x in range(0,2*W+9,8)]
        for i in range(len(P)-1): d.line((*P[i],*P[i+1]),fill=int(a*(.8+.2*math.sin(i*.03+ph[2]))),width=int(w*(1+.25*math.sin(i*.017+ph[1]))))
    H2=ho*2; line(26,17,205); line(62,6,165); line(H2-120,8,175); line(H2-84,14,200); line(H2-10,10,190)
    for c in range(6):
        x=(c+.5)*2*W/6+r.uniform(-60,60); y=H2-190+r.uniform(-14,14)
        for i in range(11): a=math.pi/2+(i-5)*.21+r.uniform(-.1,.1); leaf(x+(i-5)*13,y,a,r.uniform(420,800)*(1-.35*abs(i-5)/5),r.uniform(9,17),-(i-5)*.17+r.uniform(-.2,.2),r.randint(125,215))
        for s in(-1,1):
            fx,fy=x+s*r.uniform(250,340),y-r.uniform(420,600); stroke([(x+s*20,y),(x+s*120,y-260),(fx,fy)],6,165)
            for p in range(5): leaf(fx,fy,p*1.2566+r.uniform(-.2,.2),r.uniform(80,115),19,.5,r.randint(110,180))
            for p in range(5): d.ellipse((fx+r.uniform(-14,14)-5,fy+r.uniform(-14,14)-5,fx+9,fy+9),fill=235)
        for i in range(5): leaf(x+r.uniform(-260,260),y+34,r.choice((.12,3.0)),r.uniform(90,220),10,.1,140)
    line(H2+34,8,170); line(H2+62,18,200); line(2*Hh-110,9,160)
    ink=ink.resize((W,Hh),Image.LANCZOS); a=np.asarray(ink,np.float32)/255; blur=np.asarray(ink.filter(ImageFilter.GaussianBlur(5)),np.float32)/255; edge=np.clip(a-blur,0,1); a=np.clip(a*.80+edge*.65+.22*blur,0,1)*(.72+.5*noise(W,Hh,46,5))
    base=np.array((219,222,214),np.float32); im=np.ones((Hh,W,3),np.float32)*base*(.965+.05*noise(W,Hh,300,6))[...,None]; blue=np.array((24,42,104),np.float32); a=np.clip(a,0,.96)[...,None]; im=im*(1-a)+(blue*(1.0-.35*a))*a; im=Image.fromarray(np.clip(im,0,255).astype(np.uint8))
    sp=noise(W,Hh,7,9,2); im=mul(im,.8*ss(sp,.90,.94),(70,50,34)); im=mul(im,.12*ss(noise(W,Hh,240,10),.5,.8),(150,130,92)); d=ImageDraw.Draw(im,'RGBA')
    for i in range(70): x,y=r.uniform(0,W),r.uniform(0,Hh); a=r.uniform(0,6.3); l=r.uniform(20,150); d.line((x,y,x+l*math.cos(a),y+l*math.sin(a)),fill=(120,116,104,r.randint(20,60)),width=1)
    im.save(TX+'bpn_bowl.jpg',quality=90)
if __name__=='__main__': scale(); cuff(); bowl()
