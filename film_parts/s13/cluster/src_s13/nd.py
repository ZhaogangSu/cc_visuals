"""render script"""
import numpy as np
def _pad(a,n,ax,wrap):return np.concatenate([np.take(a,np.arange(-n,0)%a.shape[ax] if wrap else np.zeros(n,int),ax),a,np.take(a,np.arange(n)%a.shape[ax] if wrap else np.full(n,a.shape[ax]-1),ax)],ax)
def g1(a,s,axis=-1,mode='nearest'):
    a=np.asarray(a,float);ax=axis%a.ndim;n=max(1,int(4*s+.5));k=np.exp(-.5*(np.arange(-n,n+1)/s)**2);k/=k.sum();p=_pad(a,n,ax,mode=='wrap');return np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),ax,p)
def gaussian_filter(a,s,mode=('nearest','wrap')):return g1(g1(a,s,0,mode[0]),s,1,mode[1])
def maximum_filter(a,size,mode=('nearest','wrap')):
    for ax,z in enumerate(size):
        n=z//2;p=_pad(a,n,ax,mode[ax]=='wrap');a=np.max([np.take(p,np.arange(a.shape[ax])+k,ax) for k in range(z)],0)
    return a
def map_coordinates(a,c,order=1,mode='nearest'):
    y,x=np.asarray(c[0],float),np.asarray(c[1],float);H,W=a.shape;y=np.clip(y,0,H-1);wr=mode=='grid-wrap'
    if not wr:x=np.clip(x,0,W-1)
    y0,x0=np.floor(y).astype(int),np.floor(x).astype(int);fy,fx=y-y0,x-x0;y1=np.minimum(y0+1,H-1);x1=x0+1
    if wr:x0,x1=x0%W,x1%W
    else:x1=np.minimum(x1,W-1)
    return (a[y0,x0]*(1-fx)+a[y0,x1]*fx)*(1-fy)+(a[y1,x0]*(1-fx)+a[y1,x1]*fx)*fy
