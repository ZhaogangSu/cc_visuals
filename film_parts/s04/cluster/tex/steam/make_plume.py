"""render script"""
import sys,numpy as np
from scipy.ndimage import map_coordinates as mc,gaussian_filter as gf
from PIL import Image
OUT=sys.argv[1];NX,NZ=52,128;H=.004;DT=1/60;WARM,LOOP,XF=110,150,30
rng=np.random.default_rng(31)
u=np.zeros((3,NX,NX,NZ),'f4');T=np.zeros((NX,NX,NZ),'f4')
I=np.stack(np.meshgrid(np.arange(NX),np.arange(NX),np.arange(NZ),indexing='ij')).astype('f4')
r=np.hypot(I[0]-(NX-1)/2,I[1]-(NX-1)/2)*H;src=np.exp(-(r/.0062)**2)[:,:,:3]
k=[np.fft.fftfreq(n)*2*np.pi for n in(NX,NX)]+[np.fft.rfftfreq(NZ)*2*np.pi];K=np.stack(np.meshgrid(*k,indexing='ij')).astype('f4')
S_=np.sin(K);k2=(S_**2).sum(0);k2[k2<1e-6]=1e9
edge=np.clip(np.minimum.reduce([I[0],I[1],NX-1-I[0],NX-1-I[1]])/6,0,1)*np.clip((NZ-1-I[2])/10,0,1)
samp=lambda a,p:mc(a,p,order=1,mode='nearest')
def adv(q,back,fwd):
    a=samp(q,back);b=samp(a,fwd);c=a+.5*(q-b);lo=np.minimum(q.min(),0);return np.clip(c,min(lo,a.min()),max(q.max(),a.max()))
def grad(a):return np.stack(np.gradient(a))
NP=9000;life=2.6;P=np.zeros((0,3),'f4');A=np.zeros(0,'f4');M=np.zeros(0,'f4');out=[]
W_,H_=320,640
def splat(x,z,w,sg):
    px=(x/(NX-1))*W_;pz=(z/(NZ-1))*H_;ix=np.floor(px-.5).astype(int);iz=np.floor(pz-.5).astype(int);fx=px-.5-ix;fz=pz-.5-iz;im=np.zeros(W_*H_)
    for a in(0,1):
        for b in(0,1):
            X=ix+a;Z=iz+b;ok=(X>=0)&(X<W_)&(Z>=0)&(Z<H_);im+=np.bincount(X[ok]+W_*Z[ok],(w*(fx if a else 1-fx)*(fz if b else 1-fz))[ok],W_*H_)
    return im.reshape(H_,W_)
for f in range(WARM+LOOP+XF):
    for s in range(2):
        t=(f*2+s)*DT
        puff=1+.35*np.sin(t*5.1)+.25*np.sin(t*12.7+1)+.10*np.sin(t*23.1+4)
        off=.05*np.array([np.sin(t*2.3)+.6*np.sin(t*5.9+2),np.cos(t*1.9)+.6*np.sin(t*4.7)])
        d=u*DT/H;back=I-d;fwd=I+d
        un=np.stack([adv(u[i],back,fwd) for i in range(3)]);T=adv(T,back,fwd)*np.exp(-DT*.55)
        T[:,:,:3]=np.maximum(T[:,:,:3],src*puff);un[2,:,:,:3]=un[2,:,:,:3]*(1-src)+src*.34*puff
        for i in(0,1):un[i,:,:,:3]+=src*off[i]*.12
        un[2]+=DT*3.3*T
        w=np.stack([np.gradient(un[2],axis=1)-np.gradient(un[1],axis=2),np.gradient(un[0],axis=2)-np.gradient(un[2],axis=0),np.gradient(un[1],axis=0)-np.gradient(un[0],axis=1)])
        m=np.sqrt((w**2).sum(0));g=grad(m);g/=np.sqrt((g**2).sum(0))+1e-4;up=np.clip((I[2]-9)/34,0,1)*.15
        un+=up*np.stack([g[1]*w[2]-g[2]*w[1],g[2]*w[0]-g[0]*w[2],g[0]*w[1]-g[1]*w[0]])
        un*=edge;F=np.fft.rfftn(un,axes=(1,2,3));D=(S_*F).sum(0)/k2;u=np.fft.irfftn(F-S_*D,s=(NX,NX,NZ),axes=(1,2,3)).astype('f4')
        n=int(NP/2);a=rng.random(n)*2*np.pi;q=np.sqrt(rng.random(n))*.0050/H
        P=np.concatenate([P,np.stack([(NX-1)/2+q*np.cos(a),(NX-1)/2+q*np.sin(a),rng.random(n)*1.6],1).astype('f4')]);A=np.concatenate([A,np.zeros(n,'f4')]);M=np.concatenate([M,np.full(n,max(.2,puff),'f4')])
        v=np.stack([samp(u[i],P.T) for i in range(3)],1)*DT/H;mid=P+v/2;v=np.stack([samp(u[i],mid.T) for i in range(3)],1)*DT/H
        P=P+v+rng.standard_normal(P.shape).astype('f4')*(.022+.05*np.clip(A,0,1.5))[:,None]*.55;A+=DT
        ok=(A<life)&(P[:,2]<NZ+4);P,A,M=P[ok],A[ok],M[ok]
    if f>=WARM:
        wt=M*np.clip(1-A/life,0,1)**1.5*np.clip(A/.05,.0,1);im=[]
        for ax in(0,1):
            a=splat(P[:,ax],P[:,2],wt,0)[:,:];im.append(.55*gf(a,1.0)+.45*gf(a,2.4))
        out.append(np.stack(im).astype('f4'))
    if f%20==0:print(f,len(P),float(np.abs(u).max()),flush=True)
out=np.stack(out);sc=np.percentile(out[:,:,40:200].max(axis=(2,3)),60);print('峰值',sc)
for i in range(LOOP):
    a=out[i+XF] if i<LOOP-XF else out[i+XF]*(1-(i-LOOP+XF+1)/XF)+out[i-LOOP+XF]*((i-LOOP+XF+1)/XF)
    a=np.sqrt(np.clip(a/sc,0,1))[:,::-1]
    im=np.stack([a[0],a[1],a[0]*0],-1);im[:3]=0;im[:,:2]=0;im[:,-2:]=0
    Image.fromarray((im*255+.5).astype('u1')).save(f'{OUT}/plume_{i+1:04d}.jpg',quality=88,subsampling=0)
print('完')
