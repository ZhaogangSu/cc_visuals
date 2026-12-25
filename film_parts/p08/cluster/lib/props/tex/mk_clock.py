"""render script"""
import os,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HE=os.path.dirname(os.path.abspath(__file__))+'/'; FT=HE+'../../../fonts/'; S=4096; K=S/276; r=np.random.default_rng(56)
AR='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; HS=FT+'NotoSansSC-Bold.otf'; SE=FT+'NotoSerifSC-Bold.otf'
def noise(n,cell,seed,oct=5):
    q=np.random.default_rng(seed); a=0;t=0;k=1
    for i in range(oct):
        c=max(2,cell/2**i); g=q.random((int(n/c)+3,)*2); b=np.asarray(Image.fromarray((g*255).astype('uint8')).resize((int(g.shape[0]*c)+1,)*2,Image.BICUBIC),float)[:n,:n]/255; a=a+b*k; t+=k; k*=.6
    return a/t
im=Image.new('RGB',(S,S),(214,209,193)); d=ImageDraw.Draw(im); c=S/2
P=lambda R,a:(c+R*K*math.sin(a),c-R*K*math.cos(a)); ink=(26,25,27)
for R,w in((133,.5),(126.5,.35)): d.ellipse((c-R*K,c-R*K,c+R*K,c+R*K),outline=ink,width=int(w*K))
for i in range(60):
    a=i*math.tau/60; big=i%5==0; w=(1.5 if big else .55)/2; r0,r1=(126.6,133); ux,uy=math.cos(a),math.sin(a); A,B=P(r0 if not big else 122.5,a),P(r1,a); d.polygon([(A[0]-ux*w*K,A[1]-uy*w*K),(A[0]+ux*w*K,A[1]+uy*w*K),(B[0]+ux*w*K,B[1]+uy*w*K),(B[0]-ux*w*K,B[1]-uy*w*K)],fill=ink)
f=ImageFont.truetype(AR,int(33*K))
for h in range(1,13): x,y=P(103,h*math.tau/12); d.text((x,y),str(h),font=f,fill=ink,anchor='mm')
T=lambda t,y,mm,p,col=ink: d.text((c,c-y*K),t,font=ImageFont.truetype(p,int(mm*K)),fill=col,anchor='mm')
T('金 雀',56,13,SE,(120,26,22)); T('JINQUE',44.5,5.4,AR); T('QUARTZ',-47,6.0,AR); T('石 英 钟',-56,4.6,HS); [d.text((c+x*K,c+128.9*K),t,font=ImageFont.truetype(AR,int(2.1*K)),fill=ink,anchor='mm') for x,t in((-9,'MADE IN'),(8,'CHINA'))]

b=[(-9,66),(-3,70),(2,69),(8,74),(5,67.5),(10,66),(3,64.5),(-2,62.5)]; d.polygon([(c+x*K,c-y*K) for x,y in b],fill=(120,26,22))
A=np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)),float); yy,xx=np.mgrid[0:S,0:S]; xx=(xx-c)/K; yy=(c-yy)/K; R=np.hypot(xx,yy)
n1=noise(S,900,1); n2=noise(S,160,2); n3=noise(S,40,3,3)
ye=np.clip((R-60)/90,0,1)**1.6*(.55+.7*n1); A=A*(1-ye[...,None]*np.array([.10,.20,.46]))

A=A+(np.clip(n3-.62,0,1)*3*np.clip(1-A.mean(2)/140,0,1)*60)[...,None]

def tide(x0,y0,rad,seed,dep):
    q=noise(S,700,seed,5); D=np.hypot(xx-x0,(yy-y0)*1.25)/rad+(q-.5)*1.5; e=np.exp(-((D-1)/.018)**2)*.8+np.exp(-((D-.93)/.09)**2)*.35*(D<1.0)+.18*(D<1); return e*dep*(R<140)
t=tide(-62,-112,46,5,1)+tide(-40,-128,34,6,.8)+tide(78,-120,30,7,.6); A=A*(1-np.clip(t,0,1)[...,None]*np.array([.24,.36,.55]))
A=A*(1-np.clip(n2-.58,0,1)[...,None]*np.array([.35,.45,.6]))*(1+(n1-.5)[...,None]*.10)

o=np.exp(-((R-7)/5.5)**2)*(.4+n2*.7); A=A*(1-o[...,None]*np.array([.22,.32,.45]))
im=Image.fromarray(np.clip(A,0,255).astype('uint8')); d=ImageDraw.Draw(im)
for i in range(90):
    a=r.uniform(0,6.28); q=r.uniform(8,134)**1; x,y=c+q*K*math.cos(a),c+q*K*math.sin(a)*1; s=r.uniform(.18,.62)*K; d.ellipse((x-s,y-s*r.uniform(.7,1),x+s,y+s),fill=(52,36,22) if r.random()<.7 else (96,74,46))
im.filter(ImageFilter.GaussianBlur(.7)).save(HE+'clock_dial.jpg',quality=80)
h=(.5+(noise(1024,330,21,4)-.5)*.9); y2=np.linspace(138,-138,1024)[:,None]; x2=np.linspace(-138,138,1024)[None]; w=np.exp(-(((x2+58)/60)**2+((y2+108)/45)**2)); h=h*.45+.28+w*.30*np.sin(x2*.33+h*9+y2*.12)*.6; Image.fromarray((np.clip(h,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(2)).save(HE+'clock_dial_h.jpg',quality=88)
for q in('clock_dial.jpg','clock_dial_h.jpg'): print(q,os.path.getsize(HE+q)//1024,'KB')
