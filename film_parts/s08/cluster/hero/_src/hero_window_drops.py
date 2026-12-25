"""render script"""
import numpy as np,sys,time
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,zoom
from PIL import Image
W,H,seed,out,wet=float(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]),sys.argv[4],float(sys.argv[5])
PX=float(sys.argv[6]) if len(sys.argv)>6 else .00048
rg=np.random.default_rng(seed);nx,ny=int(W/PX),int(H/PX)
def nz(sx,sy,s):
    a=np.random.default_rng(seed*97+s).normal(size=(int(H/sy)+4,int(W/sx)+4));z=zoom(a,(ny/ (a.shape[0]-3),nx/(a.shape[1]-3)),order=3)[:ny,:nx];return z/z.std()
yy,xx=np.mgrid[0:ny,0:nx].astype(np.float32);xx=(xx+.5)*PX;yb=H-(yy+.5)*PX
e=np.minimum(xx,W-xx);n1=nz(.13,.16,1)*.6+nz(.045,.05,2)*.3+nz(.016,.016,3)*.14
bot=np.exp(-yb/(.17*wet+.02));side=np.exp(-e/(.035*wet+.01))*.75;top=np.exp(-(H-yb)/.05)*.5;corner=np.exp(-np.hypot(e,yb*.6)/(.12*wet+.03))*.8
wetf=np.clip(bot+side*(.5+.5*np.exp(-yb/.7))+top+corner+.16*n1*(bot+side+corner+.25)-.05,0,1.3)
fog=np.clip((wetf-.16)/.62,0,1);fog=fog*fog*(3-2*fog);t0=time.time()

def sprout(n,rmin,rmax,mask,pw=2.6):
    x=rg.uniform(0,W,n);y=rg.uniform(0,H,n);m=mask[np.minimum(ny-1,((H-y)/PX).astype(int)),np.minimum(nx-1,(x/PX).astype(int))];k=rg.random(n)<np.clip(m,0,1);x,y=x[k],y[k]
    return np.stack([x,y,rmin+(rmax-rmin)*rg.random(len(x))**pw],1)
area=W*H;D=sprout(int(area*62000),.0004,.0011,wetf*1.0);clear=np.zeros((ny,nx),np.float32);tr=[];runs=[]
def merge(D):
    for _ in range(3):
        t=cKDTree(D[:,:2]);p=t.query_pairs(2*D[:,2].max()*.98,output_type='ndarray')
        d=np.hypot(*(D[p[:,0],:2]-D[p[:,1],:2]).T);p=p[d<(D[p[:,0],2]+D[p[:,1],2])*.93]
        if not len(p):break
        big=np.where(D[p[:,0],2]>=D[p[:,1],2],p[:,0],p[:,1]);sm=p.sum(1)-big;o=np.argsort(-D[big,2]);used=np.zeros(len(D),bool);kill=np.zeros(len(D),bool)
        for a,b in zip(big[o],sm[o]):
            if kill[a] or kill[b] or used[b]:continue
            v=D[a,2]**3+D[b,2]**3;D[a,:2]=(D[a,:2]*D[a,2]**3+D[b,:2]*D[b,2]**3)/v;D[a,2]=v**(1/3);kill[b]=1;used[a]=1
        D=D[~kill]
    return D
D=merge(D);RC=.0024
for it in range(9):
    D[:,2]*=1+.11*rg.random(len(D));D=merge(D)
    go=np.where(D[:,2]>RC*rg.uniform(.85,1.25,len(D)))[0]
    if len(go)>26:go=rg.choice(go,26,False)
    for g in go:
        if D[g,2]<=0:continue
        x,y,r=D[g];x0=x;ph=rg.uniform(0,6);dr=0;pts=[(x,y,r)]
        stop=rg.uniform(.05,1.)*H if rg.random()<.35 else 9
        while y>r*.8:
            y-=.0012;dr=np.clip(dr*.86+rg.normal(0,.00010),-.0005,.0005);x=np.clip(x+dr+.00006*np.sin(y*60+ph),.002,W-.002);pts.append((x,y,r));near=(abs(D[:,0]-x)<r+D[:,2])&(abs(D[:,1]-y)<r+D[:,2])&(D[:,2]>0);near[g]=False
            if near.any():
                q=np.where(near)[0];r=min(.0034,(r**3+.55*(D[q,2]**3).sum())**(1/3));dr+=float(np.mean(D[q,0]-x))*.03;D[q,2]=0
            r=max(.0011,r-.0000032)
            if rg.random()<.075:tr.append((x+rg.normal(0,.0004),y+r*1.4,rg.uniform(.0003,.0009)))
            if pts[0][1]-y>stop or r<.00125:break
        D[g]=(x,y,r);runs.append(np.array(pts))
    D=D[D[:,2]>0];k=.0
    if tr:D=np.vstack([D,np.array(tr)]);tr=[]

    if it<7:
        N=sprout(int(area*22000),.00025,.0006,wetf);t=cKDTree(D[:,:2]);d,i=t.query(N[:,:2]);D=np.vstack([D,N[d>D[i,2]+N[:,2]]])

for p in runs:
    for x,y,r in p[::1]:
        cx,cy=x/PX,(H-y)/PX;R=r/PX*.66;a0,a1=max(0,int(cy-R-1)),min(ny,int(cy+R+2));b0,b1=max(0,int(cx-R-1)),min(nx,int(cx+R+2))
        if a0>=a1 or b0>=b1:continue
        Y,X=np.ogrid[a0:a1,b0:b1];d=np.sqrt((X-cx)**2+(Y-cy)**2);clear[a0:a1,b0:b1]=np.maximum(clear[a0:a1,b0:b1],np.clip(R-d+.8,0,1))

hx=np.zeros((ny,nx),np.float32);hy=np.zeros_like(hx);cov=np.zeros_like(hx)
D=D[np.argsort(D[:,2])]
for x,y,r in D:
    cx,cy=x/PX,(H-y)/PX;R=r/PX;st=1+.16*min(1,r/.002);a0,a1=max(0,int(cy-R*1.35-2)),min(ny,int(cy+R*1.35+3));b0,b1=max(0,int(cx-R*1.3-2)),min(nx,int(cx+R*1.3+3))
    if a0>=a1 or b0>=b1:continue
    Y,X=np.ogrid[a0:a1,b0:b1];u=(X-cx)/R;v=(Y-cy)/R/st;an=np.arctan2(v,u);s=x*7919+y*104729;wob=1+(.035+.05*min(1,r/.002))*np.sin(2*an+s)+.04*np.sin(3*an+s*1.7);d=np.sqrt(u*u+v*v)/wob
    m=d<1;c=np.clip((1-d)*R+.5,0,1);k=np.clip(d,0,1);sl=.98*k**1.15*(1+.18*np.sign(v)*v*v)
    dd=np.maximum(np.sqrt(u*u+v*v),1e-6);hx[a0:a1,b0:b1]=np.where(m,u/dd*sl,hx[a0:a1,b0:b1]);hy[a0:a1,b0:b1]=np.where(m,v/dd*sl,hy[a0:a1,b0:b1]);cov[a0:a1,b0:b1]=np.maximum(cov[a0:a1,b0:b1],c)
fog*=1-np.clip(clear,0,1)*.94
hal=np.clip(gaussian_filter((cov>.5).astype(np.float32),1.6)*1.7,0,1);fog*=1-.55*hal;g=np.random.default_rng(seed+5).normal(size=(ny,nx)).astype(np.float32);g=gaussian_filter(g,.8);g/=g.std();fog=np.clip(fog*(1+.16*g),0,1)

wx=gaussian_filter(clear,1.2);gx=np.gradient(wx,axis=1);hx=np.where(cov>.2,hx,np.clip(-gx*.9,-.5,.5))
s=lambda a:np.clip(a*127.5+127.5,0,255).astype(np.uint8)
Image.fromarray(np.stack([s(np.clip(hx,-1,1)),s(np.clip(-hy,-1,1)),np.clip(cov*255,0,255).astype(np.uint8)],2)).save(out+'_n.png',optimize=True)
Image.fromarray(np.clip(fog*255,0,255).astype(np.uint8)).save(out+'_f.jpg',quality=90)
print(out,nx,ny,'水珠',len(D),'淌',len(runs),'最大',D[:,2].max(),'秒',round(time.time()-t0,1))
im=np.zeros((ny,nx),np.float32)+.05;im+=.35*fog;im=np.where(cov>.3,.1+.8*np.clip(-hy,0,1)**2,im);Image.fromarray((im*255).clip(0,255).astype(np.uint8)).save(out+'_view.png')
