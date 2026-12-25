"""render script"""
import sys,numpy as np
from scipy.ndimage import map_coordinates as mc,gaussian_filter as gf,zoom,affine_transform as at
from PIL import Image
OUT=sys.argv[1];only=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else None
W,H,Z=480,270,34;A,B=-40,36;DEP=1.15;rng=np.random.default_rng(302);sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
from scipy.interpolate import PchipInterpolator
OPEN=PchipInterpolator([0,4,10,17,25,36],[2.,1.6,.55,-.55,-1.75,-3.1])
def field(n,slope,lo,hi,seed):
    g=np.random.default_rng(seed);k=np.fft.fftfreq(n)*n;kx,ky,kz=np.meshgrid(k,k,k[:n//2+1],indexing='ij');q=np.sqrt(kx**2+ky**2+kz**2);q[0,0,0]=1
    F=np.fft.rfftn(g.standard_normal((n,n,n)))*q**-slope*sm(lo-1,lo,q)*np.exp(-(q/hi)**2);F[0,0,0]=0;a=np.fft.irfftn(F,s=(n,n,n),axes=(0,1,2));return (a/a.std()).astype('f4')
tex=field(128,2.35,2,40,1);fine=field(128,2.0,4,48,2)
psi=[field(48,2.6,1,9,10+i) for i in range(3)];gr=[[np.gradient(np.pad(p,1,'wrap'),axis=i)[1:-1,1:-1,1:-1] for i in range(3)] for p in psi]
curl=np.stack([gr[2][1]-gr[1][2],gr[0][2]-gr[2][0],gr[1][0]-gr[0][1]]);curl/=curl.std()
nx,ny,nz=80,48,14;gx=np.linspace(-1.25,1.25,nx);gy=np.linspace(-.80,.80,ny);gz=np.linspace(0,DEP,nz);G=np.stack(np.meshgrid(gx,gy,gz,indexing='ij')).astype('f4')
def vel(p,t):
    s=t/30;q=np.stack([p[0]*18+t*.05,p[1]*18-t*.12,p[2]*18+t*.10]);c=np.stack([mc(curl[i],q,order=1,mode='grid-wrap') for i in range(3)])
    near=1.35-.55*p[2]/DEP
    return np.stack([(-.62*(1-sm(-10,26,t))+.26*sm(8,40,t))*near+.16*p[0],(.20+.16*sm(0,30,t))*near+.16*p[1],0*p[0]-.10])+c*.23
def fmap(T0):
    res={T0:G.copy()};org=np.array([gx[0],gy[0],0])[:,None,None,None];st=np.array([gx[1]-gx[0],gy[1]-gy[0],gz[1]-gz[0]])[:,None,None,None]
    for sg,end in((-1,A),(1,B)):
        phi=G.copy()
        for k in range(1,(end-T0)*sg+1):
            t=T0+sg*(k-.5);v=vel(G,t);b=G-sg*vel(G-sg*v/60,t)/30;d=phi-G;i=(b-org)/st;phi=b+np.stack([mc(d[j],i,order=1,mode='nearest') for j in range(3)]);res[T0+sg*k]=phi
    return res
MM=[fmap(-36),fmap(4)];print('流动好了',flush=True)
x=(np.arange(W)+.5)/W*2-1;y=(np.arange(H)+.5)/H*1.125-.5625;z=(np.arange(Z)+.5)/Z*DEP;X,Y,Zz=np.meshgrid(x,y,z,indexing='ij');ix=np.stack([(X-gx[0])/(gx[1]-gx[0]),(Y-gy[0])/(gy[1]-gy[0]),Zz/(gz[1]-gz[0])]).astype('f4')
for t in sorted(range(A,B+1),key=lambda t:(only.index(t-A+1) if only and t-A+1 in only else 0)):
    n=t-A+1
    if only and n not in only:continue
    bo=.55*np.exp(-(t/13)**2);w=float(sm(-10,26,t));v=big=0;nn=np.hypot(w,1-w)
    for M,g,o in((MM[0],1-w,0),(MM[1],w,23.7)):
        if g<.002:continue
        p=np.stack([mc(M[t][j],ix,order=1,mode='nearest') for j in range(3)]);q=p*70+o
        v=v+g*(.86*mc(tex,q,order=1,mode='grid-wrap')+0.42*mc(fine,q*2.3+17,order=1,mode='grid-wrap'));big=big+g*mc(tex,p*21+40+o,order=1,mode='grid-wrap')
    v=v/nn;big=big/nn

    if t<=0:s=t/40;d=.62*X+.50*Y+.18*(Zz-.5);c=-2.7+4.7*sm(-1.02,.02,s*1.0+.34*d*(1-sm(-.35,0,s)))
    else:s=t/30;d=.55*X+.75*Y+.25*np.hypot(X,Y)-.1;c=OPEN(np.clip(t-4.*d*sm(0,8,t),0,36))
    rho=np.clip((v+c)*.50,0,2.4)**1.35
    rho*=np.clip(.62+.50*big,.05,1.9)*(3.2*(1-.45*sm(0,26,t))*(1+bo))
    dz=DEP/Z;q0=1/(1+bo)**1.5;lx=-.85+1.55*sm(-30,34,t);ly=.40
    sig=np.zeros((W,H));lit=np.zeros((W,H));amb=np.zeros((W,H));S=np.zeros((Z,W,H),'f4')
    xl=-.75+1.5*sm(6,28,t);lamp=.13+1.12*np.exp(-((X[:,:,0]-xl)/.80)**2-((Y[:,:,0]-.25)/.95)**2)
    for k in range(Z-1,-1,-1):
        S[k]=sig+.5*rho[:,:,k]*dz;sig=at(sig+rho[:,:,k]*dz,[1,1],[lx*dz*W/2,ly*dz*H/1.125],order=1,mode='nearest')
    Tv=np.ones((W,H))
    for k in range(Z):
        a=1-np.exp(-rho[:,:,k]*dz*1.9);L=.62*np.exp(-S[k]*2.3*q0)+.38*np.exp(-S[k]*.25*q0);lit+=Tv*a*L*lamp;amb+=Tv*a*(.45+.35*(Y[:,:,0]/.56*.5+.5)+.2*np.exp(-S[k]*.5));Tv*=1-a
    im=np.stack([1-Tv,lit,amb],-1).transpose(1,0,2)[::-1];im=np.stack([gf(im[...,i],.7) for i in range(3)],-1);im[...,1]=np.sqrt(np.clip(im[...,1],0,1));im=np.clip(im+np.random.default_rng(n).uniform(-.5,.5,im.shape)/255,0,1)
    Image.fromarray((im*255+.5).astype('u1')).save(f'{OUT}/veil_{n:04d}.jpg',quality=88,subsampling=0);print(n,'遮',round(float((1-Tv).mean()),3),'亮',round(float(lit.mean()),3),round(float(lit.std()),3),flush=True)
