import numpy as np,cv2
from scipy import ndimage as nd
def grid(h,w,sy,sx,seed,wrap=False):
    """render script"""
    r=np.random.default_rng(seed);gh,gw=int(np.ceil(h/sy)),int(np.ceil(w/sx))
    if wrap:
        gh,gw=max(1,round(h/sy)),max(1,round(w/sx));g=r.normal(0,1,(gh,gw)).astype('f4');p=3;g=np.pad(g,p,'wrap');M=np.array([[w/gw,0,-p*w/gw+.5*w/gw-.5],[0,h/gh,-p*h/gh+.5*h/gh-.5]],'f4')
    else:
        g=r.normal(0,1,(gh+7,gw+7)).astype('f4');M=np.array([[sx,0,-3*sx],[0,sy,-3*sy]],'f4')
    return cv2.warpAffine(g,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def fbm(h,w,s,oct=5,rough=.55,seed=0,ax=1.,wrap=False):
    """render script"""
    o=np.zeros((h,w),'f4');a=1.
    for i in range(oct):
        q=s/2**i
        if q<1.:break
        o+=a*grid(h,w,q,max(1.,q*ax),seed*101+i,wrap);a*=rough
    return (o-o.mean())/o.std()
def ss(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def warp(I,dx,dy):
    h,w=I.shape[:2];Y,X=np.mgrid[0:h,0:w].astype('f4');return cv2.remap(I,X+dx.astype('f4'),Y+dy.astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def blur(I,s):return cv2.GaussianBlur(I,(0,0),s) if s>0 else I
def lerp(a,b,t):
    t=np.asarray(t,'f4')
    if np.ndim(a)==3 or np.ndim(b)==3 or np.size(b)==3:t=t[...,None]
    return a*(1-t)+np.asarray(b,'f4')*t
def lin(c):c=np.asarray(c,'f4');return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4).astype('f4')
def srgb(c):c=np.clip(np.asarray(c,'f4'),0,1);return np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055).astype('f4')
def load(p,size=None,linear=False):
    I=cv2.imread(p,cv2.IMREAD_UNCHANGED)
    if I.dtype==np.uint16:I=I.astype('f4')/65535
    else:I=I.astype('f4')/255
    if I.ndim==3:I=I[:,:,2::-1]
    if size:I=cv2.resize(I,(size,size) if isinstance(size,int) else size,interpolation=cv2.INTER_AREA)
    return lin(I) if linear else I
def save(name,I,q=85,lossless=False):
    """render script"""
    I=(np.clip(I,0,1)*255+np.random.default_rng(1).uniform(0,1,I.shape)*.999).astype('u1') if not lossless else np.round(np.clip(I,0,1)*255).astype('u1')
    if I.ndim==3:I=I[:,:,::-1]
    p=f'/root/w/shell/tx/{name}.webp';cv2.imwrite(p,I,[cv2.IMWRITE_WEBP_QUALITY,101 if lossless else q])
    import os;print(name,I.shape,os.path.getsize(p)//1024,'KB')
def normal(hmm,px_mm,k=1.):
    """render script"""
    hmm=hmm.astype('f4');gx=cv2.Sobel(hmm,cv2.CV_32F,1,0,ksize=3)/8/px_mm*k;gy=cv2.Sobel(hmm,cv2.CV_32F,0,1,ksize=3)/8/px_mm*k
    n=np.dstack((-gx,gy,np.ones_like(gx)));n/=np.linalg.norm(n,axis=2,keepdims=True);return n*.5+.5
def flake(h,w,s,seed,wrap=False):
    """render script"""
    r=np.random.default_rng(seed);gh,gw=max(1,round(h/s)),max(1,round(w/s));pts=[]
    P=np.stack(np.meshgrid(np.arange(gh),np.arange(gw),indexing='ij'),-1).reshape(-1,2)+r.uniform(0,1,(gh*gw,2));P*=(h/gh,w/gw)
    if wrap:P=np.vstack([P+(a*h,b*w) for a in(-1,0,1) for b in(-1,0,1)])
    from scipy.spatial import cKDTree
    Y,X=np.mgrid[0:h,0:w];d,i=cKDTree(P).query(np.stack((Y,X),-1).reshape(-1,2),k=2,workers=4);return ((d[:,1]-d[:,0])/s).reshape(h,w).astype('f4'),i[:,0].reshape(h,w)
def runs(src,decay,seed=0,wob=.6,spread=.35):
    """render script"""
    h,w=src.shape;out=np.zeros_like(src);a=np.zeros(w,'f4');r=np.random.default_rng(seed);d=decay if np.ndim(decay) else np.full(w,decay,'f4')
    for y in range(h):
        if y%3==0:
            j=r.uniform(-1,1);k=np.array((max(0,-j)*wob*.3+spread*.06,1,max(0,j)*wob*.3+spread*.06),'f4');a=np.convolve(a,k/k.sum(),'same')
        a=np.maximum(a*d,src[y]);out[y]=a
    return out
