"""render script"""
import sys;sys.path.insert(0,'/root/w/ext/crates/src')
import numpy as np,glb
from PIL import Image
from scipy.ndimage import gaussian_filter as gf,binary_erosion
from scipy.sparse import coo_matrix,diags
O='/root/w/ext/crates/out/';V,F,U,M,I,J=glb.load('/root/w/ext/crates/dl/fcf07936bd664903bf4a99508208b442/m.glb');tex=np.asarray(I[0].convert('RGB'))/255.;tex=np.where(tex<=.04045,tex/12.92,((tex+.055)/1.055)**2.4);n=tex.shape[0]

_,ix,inv=np.unique(np.round(V,5),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();P=V[ix];f=inv[F];ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]);f=f[ok];F=F[ok];print('点',len(P),'面',len(f),'uv',U.min(0),U.max(0))
samp=lambda u:tex[np.clip((u[:,1]%1)*n,0,n-1).astype(int),np.clip((u[:,0]%1)*n,0,n-1).astype(int)]
C=np.zeros((len(P),3));cnt=np.zeros(len(P));np.add.at(C,inv,samp(U));np.add.at(cnt,inv,1);C/=np.maximum(cnt,1)[:,None]

c=P.mean(0);w,E=np.linalg.eigh(np.cov((P-c).T));ax=E[:,2];q=(P-c)@ax;br=C.sum(1);lo,hi=q<np.quantile(q,.04),q>np.quantile(q,.96);R_B=lambda m:(C[m,0]/(C[m,1]+1e-4)).mean();print('两头红绿比',R_B(lo),R_B(hi))
if R_B(hi)>R_B(lo):ax=-ax
e1=np.cross(ax,[0,0,1.]);e1/=np.linalg.norm(e1);e2=np.cross(e1,ax);B=np.stack([e1,ax,e2],1);Q=(P-c)@B;s=.372/np.ptp(Q[:,1]);Q*=s;Q-=(Q.max(0)+Q.min(0))/2;print('尺寸',np.ptp(Q,axis=0))
if np.linalg.det(B)<0:f=f[:,::-1];F=F[:,::-1]

A=coo_matrix((np.ones(6*len(f)),(f[:,[0,1,1,2,2,0]].ravel(),f[:,[1,0,2,1,0,2]].ravel())),shape=(len(P),)*2).tocsr();A.data[:]=1;A=A+diags(np.ones(len(P)));W=diags(1/np.asarray(A.sum(1)).ravel())@A;S=C.copy()
for _ in range(260):S=W@S
Y=S@[.3,.6,.1];mean=S.mean(0);print('平均色',mean,'亮度范围',np.quantile(Y,(.02,.5,.98)))

wh=C[(C@[.3,.6,.1])>np.quantile(C@[.3,.6,.1],.97)].mean(0);print('白帮',wh);gain=np.array([.70,.72,.58])/wh;t=np.quantile(Y,.6)
G=np.clip((t/np.maximum(Y,1e-3))**.72,.6,3.2)[:,None]*gain;chroma=(S/Y[:,None])/(np.median(S/Y[:,None],0));G=G/np.clip(chroma,.6,1.6)**.85

N=2048;rng=np.random.default_rng(0);im=np.zeros((N,N,3));wt=np.zeros((N,N));a1,a2=U[F[:,1]]-U[F[:,0]],U[F[:,2]]-U[F[:,0]];ar=np.abs(a1[:,0]*a2[:,1]-a1[:,1]*a2[:,0])
k=rng.choice(len(F),6000000,p=ar/ar.sum());r=rng.random((len(k),2));r=np.where(r.sum(1,keepdims=True)>1,1-r,r);b=np.stack([1-r.sum(1),r[:,0],r[:,1]],1);u=np.einsum('ij,ijk->ik',b,U[F[k]])%1;g=np.einsum('ij,ijk->ik',b,G[f[k]]);iy,x=(u[:,1]*N).astype(int)%N,(u[:,0]*N).astype(int)%N
for a in range(3):im[...,a]=np.bincount(iy*N+x,g[:,a],N*N).reshape(N,N)
wt=np.bincount(iy*N+x,minlength=N*N).reshape(N,N).astype(float);full=np.zeros_like(im);have=np.zeros((N,N))
for sg in(1,3,9,30):
    w_=gf(wt,sg);v=np.stack([gf(im[...,a],sg) for a in range(3)],-1)/np.maximum(w_,1e-6)[...,None];m=(have<.5)&(w_>1e-3);full[m]=v[m];have[m]=1
full[have<.5]=G.mean(0);big=np.stack([np.asarray(Image.fromarray((np.clip(tex[...,a],0,1)*65535/256).astype('f4')).resize((N,N),Image.LANCZOS))/255.99 for a in range(3)],-1);big=np.clip(big,0,None);out=big*full
L=out@[.3,.6,.1];out*=(1+.35*np.clip((L-gf(L,2.2))/(gf(L,2.2)+.05),-.5,.5))[...,None];hf=rng.normal(0,1,(N,N));out*=(1+.05*(gf(hf,1.2)/gf(hf,1.2).std()))[...,None]
def save(a,p,q=90):a=np.clip(a,0,1);a=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055);Image.fromarray((a*255).astype('u1')).save(p,quality=q)
out*=np.array([.97,1.13,1.22])*1.12;out[...,2]=np.maximum(out[...,2],.16*out[...,1]);out=out/(1+np.maximum(out-.62,0)*.9);save(out,O+'napa_col.jpg');np.savez_compressed(O+'napa.npz',v=Q,f=f,uv=U[F])

H_,W_=1024,768;th=np.arctan2(Q[:,0],Q[:,2]);qa=np.linalg.norm(np.cross(Q[f[:,1]]-Q[f[:,0]],Q[f[:,2]]-Q[f[:,0]]),axis=1);k=rng.choice(len(f),9000000,p=qa/qa.sum());r=rng.random((len(k),2));r=np.where(r.sum(1,keepdims=True)>1,1-r,r);b=np.stack([1-r.sum(1),r[:,0],r[:,1]],1);p=np.einsum('ij,ijk->ik',b,Q[f[k]]);u=np.einsum('ij,ijk->ik',b,U[F[k]])%1;col=out[(u[:,1]*N).astype(int)%N,(u[:,0]*N).astype(int)%N];ang=np.arctan2(p[:,0],p[:,2]);rad=np.hypot(p[:,0],p[:,2])
full_w=int(W_*2*np.pi/1.9);gx=((ang+np.pi)/(2*np.pi)*full_w).astype(int)%full_w;gy=np.clip(((p[:,1]+.180)/.355*H_).astype(int),-1,H_);m=(gy>=0)&(gy<H_);gx,gy,rad,col=gx[m],gy[m],rad[m],col[m];key=gy*full_w+gx;o=np.lexsort((rad,key));last=np.r_[key[o][1:]!=key[o][:-1],True];top=np.full(H_*full_w,-1.);top[key[o][last]]=rad[o][last];near=rad>top[key]-.0025
w1=np.bincount(key[near],minlength=H_*full_w).astype(float).reshape(H_,full_w);cm=np.stack([np.bincount(key[near],col[near,a],H_*full_w).reshape(H_,full_w) for a in range(3)]+[np.bincount(key[near],rad[near],H_*full_w).reshape(H_,full_w)],-1);R=np.zeros_like(cm);hv=np.zeros((H_,full_w))
gw=lambda a,s:gf(a,s,mode=('nearest','wrap'))
for sg in(.7,2,6,25):
    w_=gw(w1,sg);v=np.stack([gw(cm[...,a],sg) for a in range(4)],-1)/np.maximum(w_,1e-9)[...,None];m=(hv<.5)&(w_>1e-3);R[m]=v[m];hv[m]=1
save(R[::-1,:,:3],O+'napa_unroll.jpg');rel=R[...,3]-gw(R[...,3],38);np.save(O+'napa_unroll.npy',np.concatenate([R[...,:3],rel[...,None]],-1).astype('f4'));print('摊平',R.shape,rel.std())

def section(seed):
    r=np.random.default_rng(seed);h,w=1024,640;Yy,Xx=np.mgrid[0:h,0:w];t=(Yy+.5)/h;x=(Xx+.5)/w*2-1;nz=lambda s:(lambda a:a/a.std())(gf(r.normal(0,1,(h,w)),s))
    env=np.clip(np.minimum(1,((t+.02)/.10))**.45*np.clip((1.03-t)/.16,0,1)**.42,0.02,1);rho=np.abs(x/env+.03*nz(60));core=np.clip(1-(t/.27),0,1);rho2=np.sqrt(rho**2+.0)
    up=np.clip((t-.25)/.6,0,1);tw=np.maximum(0,t-(.78-.0*rho));q=np.sqrt(rho2**2+(tw*2.6)**2)
    ph=q*16+up*(.42*nz((26,7))+.20*nz((10,4)))+.35*nz(28)+.22*np.tanh(x/.2);d=np.abs(ph-np.round(ph))*2;layer=np.round(ph);tk=.86-.50*up;leaf=1/(1+np.exp((d-tk)/.07));shade=np.clip(1-d/tk,0,1)
    rl=np.random.default_rng(seed+9).random(64)[(layer.astype(int))%64];white=np.array([.78,.79,.64]);yel=np.array([.80,.70,.24]);grn=np.array([.46,.56,.13]);kk=np.clip(up*1.5+.12*nz(20)-.05,0,1)[...,None];cl=white*(1-kk)+(yel*(1-np.clip(q-.62,0,.35)[...,None]*2.4)+grn*np.clip(q-.62,0,.35)[...,None]*2.4)*kk;cl=cl*(.84+.22*rl[...,None])*(1+.05*nz(1.3)[...,None])
    gap=np.array([.115,.10,.028])*(1-.5*up[...,None])+np.array([.35,.31,.12])*(.35*up[...,None]);img=cl*leaf[...,None]+gap*(1-leaf[...,None]);cr=1/(1+np.exp((np.abs(x/env)-.55*core**.75+.02*nz(12))/.02))*(t<.27);img=img*(1-cr[...,None])+np.array([.80,.80,.66])*(1+.03*nz(2)[...,None])*cr[...,None]
    br=np.clip(.5+.5*nz(35)-.7,0,1)*.6+np.clip((.035-t)/.02,0,1)*.8;br=np.clip(br+np.clip(np.abs(x/env)-.93,0,.07)*4*.6,0,.85);img=img*(1-br[...,None])+np.array([.24,.13,.045])*br[...,None];hgt=np.maximum(leaf*(.35+.65*np.sqrt(shade)),cr*.95);return img,hgt
for i in(0,1):
    a,h=section(20+i);save(a[::-1],O+f'cut{i}.jpg');np.save(O+f'cut{i}.npy',h.astype('f4'))
