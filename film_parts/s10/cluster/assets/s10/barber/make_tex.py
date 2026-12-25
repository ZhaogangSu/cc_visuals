"""render script"""
import sys,os,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as nd
Z=sys.argv[1]; O=os.path.dirname(os.path.abspath(__file__)); rs=np.random.RandomState(52)
def noise(h,w,s,seed,o=4):
    r=np.random.RandomState(seed); a=np.zeros((h,w),'f'); k=1.
    for i in range(o): n=r.rand(max(2,int(h/s)+2),max(2,int(w/s)+2)).astype('f'); a+=k*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC); s=max(2,s/2); k*=.5
    a-=a.min(); return a/a.max()

W,H=2280,1440; PX=6.
im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); mm=lambda *a:[x*PX for x in a]
d.rounded_rectangle(mm(0,0,380,240),radius=34*PX,fill=255); d.rounded_rectangle(mm(11,11,369,229),radius=25*PX,fill=0)
def line(p,w,taper=False):
    n=len(p)
    for i,(x,y) in enumerate(p):
        r=w/2*(1-.65*i/n if taper else 1); d.ellipse(mm(x-r,y-r,x+r,y+r),fill=255)
def bez(p,w,tp=True):
    t=np.linspace(0,1,600)[:,None]; p=np.array(p,'f'); q=(1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]; line(q.tolist(),w,tp)
def orn(m):
    for cx,cy,r,tn,a in((148,76,25,1.6,3.5),(98,80,21,1.5,.3),(50,82,18,1.4,3.3),(158,30,15,1.4,1.2)):
        t=np.linspace(0,1,700); a_=a+tn*2*np.pi*t; rr=r*np.exp(-1.8*t); line([m(cx+q*np.cos(b),cy+q*np.sin(b)) for q,b in zip(rr,a_)],6.2,True)
    for b in(((0,99),(40,104),(70,66),(98,58)),((8,58),(30,52),(44,60),(66,82)),((124,80),(122,60),(126,54),(150,50)),((172,96),(168,66),(176,40),(170,8)),((74,100),(84,106),(110,106),(124,98))): bez([m(*q) for q in b],6)
    for x,y in((22,72),(76,58),(122,99),(166,102),(134,54)): x,y=m(x,y); d.ellipse(mm(x-4,y-4,x+4,y+4),fill=255)
for sx in(1,-1):
    for sy in(1,-1): orn(lambda x,y:(190+sx*x,120+sy*y))
d.rounded_rectangle(mm(42,73,338,167),radius=14*PX,fill=0); d.rounded_rectangle(mm(45,76,335,164),radius=12*PX,fill=255); d.rounded_rectangle(mm(49.5,80.5,330.5,159.5),radius=9*PX,fill=0)
F='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def text(s,cx,cy,h,track=0):
    f=ImageFont.truetype(F,int(h*PX*1.38)); w=sum(f.getlength(c) for c in s)+track*PX*(len(s)-1); x=cx*PX-w/2
    for c in s: b=f.getbbox('H'); d.text((x,cy*PX-(b[1]+b[3])/2),c,font=f,fill=255); x+=f.getlength(c)+track*PX
text('VARLEY',190,110,35,5); text('CHAIR WORKS · NEWARK N.J.',190,145,9.5,1.3)
a=np.array(im)>127; e=nd.distance_transform_edt(a)/PX
h=np.sqrt(np.clip(1-(1-np.clip(e/2.,0,1))**2,0,1)); h=nd.gaussian_filter(h,.35*PX)
yy,xx=np.mgrid[0:H,0:W]/PX
back=.10*((np.sin((xx+yy)*2*np.pi/7)>.55)|(np.sin((xx-yy)*2*np.pi/7)>.55)); back=nd.gaussian_filter(back.astype('f'),.4*PX)
h=np.maximum(h,back); h+=.05*(noise(H,W,40,1)-.5)+.035*(noise(H,W,7,2,2)-.5)
def sole(cx,cy,ang,s=1):
    t=np.radians(ang); u=(xx-cx)*np.cos(t)+(yy-cy)*np.sin(t); v=-(xx-cx)*np.sin(t)+(yy-cy)*np.cos(t); return np.exp(-((u/(50*s))**2+(v/(105*s))**2)**1.6)
wear=np.clip(sole(118,128,6)+sole(262,120,-8)+.5*np.exp(-((yy-234)/14)**2)+.35*sole(190,115,0,1.2),0,1)*(.72+.5*noise(H,W,240,3)); wear=np.clip(wear,0,1)
cap=1.02-.62*wear**1.2+.05*(noise(H,W,60,4)-.5); rub=np.clip((h-cap)/.05+.5,0,1)*np.clip(wear*2.2,0,1); h2=np.minimum(h,cap)
for i in range(70):
    x,y=rs.rand()*380,rs.rand()*240; r=rs.uniform(.6,2.2); h2-=.22*rs.rand()*np.exp(-(((xx-x)/r)**2+((yy-y)/(r*rs.uniform(.6,2)))**2))
dirt=np.clip((nd.gaussian_filter(h2,4*PX)-h2)*2.2+.15,0,1)*(.55+.6*noise(H,W,90,5)); dirt=np.clip(dirt*(1-.45*wear),0,1)
cv2.imwrite(O+'/plate.png',(np.clip(np.dstack([dirt,rub,h2/1.1]),0,1)*255).astype('u1'))

def noseam(p):
    a=cv2.imread(p).astype('f'); n=a.shape[1]; a=np.roll(a,-int(.415*n),1); b=int(.06*n); m=n-int(.045*n); t=np.linspace(0,1,b)[None,:,None]; k=a[:,:m].copy()
    k[:,:b]=k[:,:b]*t+k[:,m-b:m]*(1-t); return cv2.resize(k[:,:m-b],(2048,2048),interpolation=cv2.INTER_AREA)
D=noseam(Z+'/fabric_leather_02/Diffuse.jpg'); R=noseam(Z+'/fabric_leather_02/Rough.jpg')[...,1]; l=(D@np.array([.1,.6,.3],'f')).astype('f'); lo=cv2.GaussianBlur(np.pad(l,200,'wrap'),(0,0),22)[200:-200,200:-200]
hi=l-lo; hi=np.clip((hi-hi.mean())/hi.std(),-1,4); hi=np.clip((cv2.GaussianBlur(hi,(0,0),.7)-.55)/2.6,0,1); lo=(lo-lo.min())/(lo.max()-lo.min())
R=(R-R.min())/(R.max()-R.min())
cv2.imwrite(O+'/leather.jpg',(np.dstack([lo,R,hi])*255).astype('u1'),[1,93,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
for s,t,q in(('leather_red_02/nor_gl','leather_n',93),('rust_coarse_01/Diffuse','rust',90)): cv2.imwrite(f'{O}/{t}.jpg',cv2.imread(f'{Z}/{s}.jpg'),[1,q])
