"""render script"""
import sys,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter as G,zoom,map_coordinates
O=sys.argv[1];q=np.random.default_rng(2160);L=60.;N=2048
def facets(n,q,aniso=1.):
    """render script"""
    p=q.random((n,2));h=q.normal(0,1,n);P=np.concatenate([p+(i,j) for i in(-1,0,1) for j in(-1,0,1)]);H=np.tile(h,9);k=(np.abs(P-.5)<.72).all(1)
    f=LinearNDInterpolator(P[k]*(1,aniso),H[k]);g=(np.arange(N)+.5)/N;y,x=np.meshgrid(g,g,indexing='ij');return f(np.c_[x.ravel(),y.ravel()*aniso]).reshape(N,N)
def fb(q,n,s,beta=2.,ax=1.,ay=1.):
    k=np.fft.fftfreq(n)*n;kx,ky=np.meshgrid(k*ax,k*ay);r=np.hypot(kx,ky);r[0,0]=1;a=np.where((r>=s[0])&(r<s[1]),r**(-beta/2-.5),0);z=np.fft.ifft2(np.fft.fft2(q.normal(size=(n,n)))*a).real;return z/z.std()
px=L/N

w=1/(1+np.exp(-1.6*fb(q,N,(1,7))));warp=[fb(q,N,(2,14))*.45/px for _ in(0,1)]
h=.150*facets(150,q)+.060*facets(900,q)*(.35+.9*w)+.020*facets(5200,q)*(.2+1.1*w)
yy,xx=np.meshgrid(np.arange(N),np.arange(N),indexing='ij');h=map_coordinates(h,[yy+warp[0],xx+warp[1]],order=1,mode='wrap')
h=G(h,1.0,mode='wrap')+.0016*G(fb(q,N,(60,500),1.2),.6,mode='wrap')
def nrm(h,px):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))/(2*px);dy=(np.roll(h,1,0)-np.roll(h,-1,0))/(2*px);n=np.stack([-dx,-dy,np.ones_like(h)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);return Image.fromarray(np.uint8(np.round(n*127.5+127.5)))
nrm(h,px).save(O+'/foil_n.png',optimize=True);np.save(O+'/foil_h.npy',np.float32(h[::2,::2]))
print('锡纸坡度 rms',np.hypot(*np.gradient(h,px)).std())

W,H=2048,2584;mm=W/48.;R=lambda v:int(round(v*mm));CR=(238,234,221);GR=(24,82,66);RD=(150,38,34);im=Image.new('RGB',(W,H),CR);d=ImageDraw.Draw(im)
F=lambda n,s:ImageFont.truetype(n,int(s*mm));IB='/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf';
import os,glob
IB=IB if os.path.exists(IB) else '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf';IM='/usr/share/fonts/opentype/inter/Inter-Medium.otf'
C=60.63
for k in(0,1):
    yc=H*(.25+.5*k)
    d.rectangle([0,yc-R(7.6),W,yc+R(7.6)],fill=GR)
    for s in(-1,1):d.rectangle([0,yc+s*R(8.7)-R(.32),W,yc+s*R(8.7)+R(.32)],fill=RD)
    x=R(40.6)
    for ch in 'PEPPERMINT'[::-1]:d.text((x,yc-R(1.0)),ch,font=F(IM,6.4),fill=CR,anchor='rm');x-=d.textlength(ch,font=F(IM,6.4))+R(1.15)
    d.text((R(40.2),yc+R(5.2)),'PRESSED SUGAR MINTS',font=F(IM,2.0),fill=(214,214,196),anchor='rm')
    y=yc+H*.25
    if k==0:
        for i,t in enumerate(('INGREDIENTS: SUGAR, CORN SYRUP, STEARIC ACID,','NATURAL PEPPERMINT OIL. KEEP COOL AND DRY.','23 PIECES   NET WT 1.3 OZ (37 g)')):d.text((R(43),y+R(-2.4+2.3*i)),t,font=F(IM,1.45),fill=(52,66,60),anchor='rm')
a=np.asarray(im).astype(np.float32)/255

def nz(s,beta=2.,ax=1.,ay=1.):z=zoom(fb(q,1024,s,beta,ax,ay),(H/1024,W/1024),order=1);return z[:H,:W]
X=24-np.arange(W)/mm;ph=((23.1-X)/4.2)%1;ridge=np.exp(-((ph-.5)/.20)**2)[None]
rub=nz((2,40));scr=nz((3,260),1.3,1,16);fine=nz((60,500),.8);fib=nz((30,420),1.)
wear=np.clip((.62*ridge+.55*rub+.42*scr+.50*fine-1.30)*1.9,0,1)
cr=facets(420,np.random.default_rng(9));cr=np.abs(np.roll(cr,1,1)+np.roll(cr,-1,1)+np.roll(cr,1,0)+np.roll(cr,-1,0)-4*cr);cr=zoom(cr,(H/N,1),order=1)[:H,:W];cr=G(cr,1.0);cr=np.clip(cr/np.percentile(cr,99.3),0,1)*(nz((3,20))>-.3)
wear=np.clip(wear+cr*np.clip(.55+.5*fine,0,1),0,1)
a*=(1+.030*fine+.025*rub)[...,None];paper=np.stack([.885+.02*fib,.865+.02*fib,.815+.022*fib],-1);a=a*(1-wear[...,None]*.93)+paper*wear[...,None]*.93
dirt=np.clip(.35*nz((2,60))+.25*fine-.12,0,1)*.24;stain=np.clip(nz((1,9))-1.15,0,1)*.12;a*=1-(dirt+stain)[...,None]*np.array([.75,.9,1.15])
Image.fromarray(np.uint8(np.clip(a,0,1)*255)).save(O+'/label.jpg',quality=93)
rg=np.clip(.34+.30*wear+.10*dirt+.05*fine+.06*scr.clip(0,2),0,1);Image.fromarray(np.uint8(rg*255)).resize((1024,1292)).save(O+'/label_r.jpg',quality=92)
