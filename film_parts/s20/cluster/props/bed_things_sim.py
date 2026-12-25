"""render script"""
import numpy as np,ctypes as C,subprocess,os,sys
D=sys.argv[1]; os.makedirs(D,exist_ok=True)
SRC=r'''
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef double d;
/* P: 0 steps 1 iters 2 grav 3 damp 4 thick 5 press0 6 press1 7 fric 8 plastfrom 9 R0 10 R1 11 rz 12 kinend 13 boxx 14 boxy 15 ceil 16 relax-from 17 bend plastic yield*/
static int cmpi(const void*a,const void*b){return *(int*)a-*(int*)b;}
void sim(int n,d*x,d*w,d*uv,int m,int*ij,d*rest,d*k,int*ty,int nt,int*tri,int ns,d*sph,int hw,int hh,d*hm,d hx,d hy,d hd,int nk,int*ki,int nkey,d*kp,d*P){
 int steps=P[0],iters=P[1]; d thick=P[4]; d*p=malloc(24*n); d*v=calloc(3*n,8);
 int H=1<<17; int*head=malloc(4*H),*nx=malloc(4*n),*sh=malloc(4*H),*sn=malloc(4*(ns+1)); d*ow=malloc(8*n); memcpy(ow,w,8*n);
 #define HS(a,b,c) ((((a)*73856093)^((b)*19349663)^((c)*83492791))&(H-1))
 d sc=9.0; for(int i=0;i<H;i++)sh[i]=-1; for(int i=0;i<ns;i++){int h=HS((int)floor(sph[4*i]/sc),(int)floor(sph[4*i+1]/sc),(int)floor(sph[4*i+2]/sc));sn[i]=sh[h];sh[h]=i;}
 for(int s=0;s<steps;s++){ d t=(d)s/steps; memcpy(p,x,24*n);
  if(nt){ d pr=P[5]+(P[6]-P[5])*t; for(int f=0;f<nt;f++){int a=tri[3*f],b=tri[3*f+1],c=tri[3*f+2]; d e[3],g[3]; for(int q=0;q<3;q++){e[q]=x[3*b+q]-x[3*a+q];g[q]=x[3*c+q]-x[3*a+q];}
    d N[3]={e[1]*g[2]-e[2]*g[1],e[2]*g[0]-e[0]*g[2],e[0]*g[1]-e[1]*g[0]}; for(int q=0;q<3;q++){v[3*a+q]+=pr*N[q];v[3*b+q]+=pr*N[q];v[3*c+q]+=pr*N[q];}}}
  for(int i=0;i<n;i++){ v[3*i+2]-=P[2]; for(int q=0;q<3;q++){v[3*i+q]*=P[3]; d dv=v[3*i+q]; if(dv>1.2)dv=1.2; if(dv<-1.2)dv=-1.2; if(w[i]>0)x[3*i+q]+=dv;}}
  int kin=t<P[12]; for(int a=0;a<nk;a++){int i=ki[a]; if(kin){w[i]=0; d f=t/P[12]*(nkey-1); int b=(int)f; if(b>nkey-2)b=nkey-2; f-=b; f=f*f*(3-2*f); for(int q=0;q<3;q++)x[3*i+q]=kp[3*(b*nk+a)+q]*(1-f)+kp[3*((b+1)*nk+a)+q]*f;} else w[i]=ow[i];}
  if(thick>0){ for(int i=0;i<H;i++)head[i]=-1; d c=thick; for(int i=0;i<n;i++){int h=HS((int)floor(x[3*i]/c),(int)floor(x[3*i+1]/c),(int)floor(x[3*i+2]/c));nx[i]=head[h];head[h]=i;}
   for(int i=0;i<n;i++){int a=floor(x[3*i]/c),b=floor(x[3*i+1]/c),e=floor(x[3*i+2]/c); for(int A=-1;A<2;A++)for(int B=-1;B<2;B++)for(int E=-1;E<2;E++)for(int j=head[HS(a+A,b+B,e+E)];j>=0;j=nx[j])if(j<i){
     d dx=x[3*i]-x[3*j],dy=x[3*i+1]-x[3*j+1],dz=x[3*i+2]-x[3*j+2],r2=dx*dx+dy*dy+dz*dz; if(r2>=thick*thick||r2<1e-12)continue;
     if(uv[3*i+2]==uv[3*j+2]){d du=uv[3*i]-uv[3*j],dw=uv[3*i+1]-uv[3*j+1]; if(du*du+dw*dw<2.6*thick*thick)continue;} else if(uv[3*i+2]>=10&&uv[3*j+2]>=10){d du=uv[3*i]-uv[3*j],dw=uv[3*i+1]-uv[3*j+1]; if(du*du+dw*dw<9*thick*thick&&(fabs(uv[3*i])>62||uv[3*i+1]<-90||uv[3*i+1]>90))continue;}
     d r=sqrt(r2),W=w[i]+w[j]; if(W==0)continue; d l=.7*(thick-r)/r/W; x[3*i]+=l*w[i]*dx;x[3*i+1]+=l*w[i]*dy;x[3*i+2]+=l*w[i]*dz;x[3*j]-=l*w[j]*dx;x[3*j+1]-=l*w[j]*dy;x[3*j+2]-=l*w[j]*dz;}}}
  for(int it=0;it<iters;it++){
   for(int qq=0;qq<m;qq++){int q=(it&1)?m-1-qq:qq; int i=ij[2*q],j=ij[2*q+1]; d W=w[i]+w[j]; if(W==0)continue; d dx=x[3*i]-x[3*j],dy=x[3*i+1]-x[3*j+1],dz=x[3*i+2]-x[3*j+2],r=sqrt(dx*dx+dy*dy+dz*dz)+1e-9; d l=k[q]*(r-rest[q])/r/W;
     x[3*i]-=l*w[i]*dx;x[3*i+1]-=l*w[i]*dy;x[3*i+2]-=l*w[i]*dz;x[3*j]+=l*w[j]*dx;x[3*j+1]+=l*w[j]*dy;x[3*j+2]+=l*w[j]*dz;}
   for(int i=0;i<n;i++){ if(w[i]==0)continue; d*X=x+3*i;
     if(ns&&uv[3*i+2]!=11){int a=floor(X[0]/sc),b=floor(X[1]/sc),e=floor(X[2]/sc); for(int A=-1;A<2;A++)for(int B=-1;B<2;B++)for(int E=-1;E<2;E++)for(int j=sh[HS(a+A,b+B,e+E)];j>=0;j=sn[j]){d dx=X[0]-sph[4*j],dy=X[1]-sph[4*j+1],dz=X[2]-sph[4*j+2],r=sqrt(dx*dx+dy*dy+dz*dz)+1e-9,R=sph[4*j+3]; if(r<R){d l=(R-r)/r;X[0]+=l*dx;X[1]+=l*dy;X[2]+=l*dz;}}}
     if(P[9]>0&&t<P[16]){d R=P[9]+(P[10]-P[9])*fmin(1,t/(P[16]*.93)); d rz=P[11]*R+(1-P[11])*0; d zc=R*P[11]; d dx=X[0]/R,dy=X[1]/R,dz=(X[2]-zc)/rz,r=sqrt(dx*dx+dy*dy+dz*dz); if(r>1){X[0]/=r;X[1]/=r;X[2]=zc+(X[2]-zc)/r;}}
     if(P[13]>0&&X[1]<P[14]){if(X[0]>P[13])X[0]=P[13]; if(X[0]<-P[13])X[0]=-P[13]; if(X[2]>P[15])X[2]=P[15];}
     d fl=0; if(hm){d a=(X[0]-hx)/hd,b=(X[1]-hy)/hd; if(a>=0&&b>=0&&a<hw-1&&b<hh-1){int A=a,B=b;a-=A;b-=B;fl=(hm[B*hw+A]*(1-a)+hm[B*hw+A+1]*a)*(1-b)+(hm[(B+1)*hw+A]*(1-a)+hm[(B+1)*hw+A+1]*a)*b;}}
     if(X[2]<fl){d fz=P[7]; X[2]=fl; X[0]+=(p[3*i]-X[0])*fz; X[1]+=(p[3*i+1]-X[1])*fz;}
   }}
  for(int i=0;i<3*n;i++)v[i]=x[i]-p[i];
  if(t>P[8])for(int q=0;q<m;q++)if(ty[q]==1){int i=ij[2*q],j=ij[2*q+1]; d dx=x[3*i]-x[3*j],dy=x[3*i+1]-x[3*j+1],dz=x[3*i+2]-x[3*j+2],r=sqrt(dx*dx+dy*dy+dz*dz); if(rest[q]-r>P[17]*rest[q])rest[q]+=.15*(r-rest[q]);}
 }
 memcpy(w,ow,8*n); free(p);free(v);free(head);free(nx);free(sh);free(sn);free(ow);}
'''
open(D+'/s.c','w').write(SRC); subprocess.check_call(['gcc','-O3','-ffast-math','-shared','-fPIC','-o',D+'/s.so',D+'/s.c','-lm']); L=C.CDLL(D+'/s.so')
pd=lambda a:a.ctypes.data_as(C.POINTER(C.c_double)); pi=lambda a:a.ctypes.data_as(C.POINTER(C.c_int))
def run(x,uv,ij,rest,k,ty,tri=None,sph=None,hm=None,kin=None,w=None,**o):
    n=len(x); x=np.ascontiguousarray(x,float).copy(); w=np.ones(n) if w is None else w.copy(); uv=np.ascontiguousarray(uv,float)
    ij=np.ascontiguousarray(ij,np.int32); rest=np.ascontiguousarray(rest,float).copy(); k=np.ascontiguousarray(k,float); ty=np.ascontiguousarray(ty,np.int32)
    rg=np.random.default_rng(5); q=rg.permutation(len(ij)); ij=ij[q].copy();rest=rest[q].copy();k=k[q].copy();ty=ty[q].copy()
    P=np.zeros(20); g=dict(steps=1000,iters=8,grav=.02,damp=.97,thick=0,press0=0,press1=0,fric=.4,plastfrom=2,R0=0,R1=0,rz=1,kinend=0,boxx=0,boxy=0,ceil=0,relax=1,yld=.02); g.update(o)
    for i,a in enumerate('steps iters grav damp thick press0 press1 fric plastfrom R0 R1 rz kinend boxx boxy ceil relax yld'.split()):P[i]=g[a]
    tri=np.zeros((0,3),np.int32) if tri is None else np.ascontiguousarray(tri,np.int32); sph=np.zeros((0,4)) if sph is None else np.ascontiguousarray(sph,float)
    hx=hy=0.;hd=1.;hp=None;hw=hh=0
    if hm is not None: a,hx,hy,hd=hm; a=np.ascontiguousarray(a,float); hh,hw=a.shape; hp=pd(a)
    ki=np.zeros(0,np.int32);kp=np.zeros((2,0,3))
    if kin is not None: ki=np.ascontiguousarray(kin[0],np.int32); kp=np.ascontiguousarray(kin[1],float)
    L.sim(n,pd(x),pd(w),pd(uv),len(ij),pi(ij),pd(rest),pd(k),pi(ty),len(tri),pi(tri),len(sph),pd(sph),hw,hh,hp,C.c_double(hx),C.c_double(hy),C.c_double(hd),len(ki),pi(ki),len(kp),pd(kp),pd(P))
    assert np.isfinite(x).all(); return x
def noise(shape,cell,rg):
    """render script"""
    from scipy.ndimage import zoom
    a=rg.normal(size=(int(shape[0]/cell)+4,int(shape[1]/cell)+4)); return zoom(a,cell,order=3)[:shape[0],:shape[1]]
def cons(idx,uv,ks=1.,kb=.1,ksh=.6,ok=None):
    """render script"""
    A=[]
    for di,dj,k,t in((0,1,ks,0),(1,0,ks,0),(1,1,ksh,0),(1,-1,ksh,0),(0,2,kb,1),(2,0,kb,1)):
        a=idx[:idx.shape[0]-di,max(0,-dj):idx.shape[1]-max(0,dj)]; b=idx[di:,max(0,dj):idx.shape[1]+min(0,dj)]
        A.append(np.c_[a.ravel(),b.ravel(),np.full(a.size,k),np.full(a.size,t)])
    A=np.concatenate(A); A=A[(A[:,0]>=0)&(A[:,1]>=0)]
    if ok is not None:A=A[ok(A[:,0].astype(int),A[:,1].astype(int))]
    ij=A[:,:2].astype(np.int32); return ij,np.linalg.norm(uv[ij[:,0],:2]-uv[ij[:,1],:2],axis=1),A[:,2],A[:,3].astype(np.int32)
def quads(idx,cut=None):
    q=np.c_[idx[:-1,:-1].ravel(),idx[:-1,1:].ravel(),idx[1:,1:].ravel(),idx[1:,:-1].ravel()]; return q[(q>=0).all(1)]

def tissue():
    """render script"""
    rg=np.random.default_rng(11); s=1.7; n=int(200/s)+1; u=(np.arange(n)-(n-1)/2)*s; U,V=np.meshgrid(u,u); idx=np.arange(n*n).reshape(n,n)
    uv=np.c_[U.ravel(),V.ravel(),np.zeros(n*n)]; a=.22; x=np.c_[U.ravel()*np.cos(a)-V.ravel()*np.sin(a)+28,U.ravel()*np.sin(a)+V.ravel()*np.cos(a)+160,(3+2.2*noise((n,n),9,rg)+1.0*noise((n,n),4,rg)).ravel()]
    c=cons(idx,uv,.9,.035,.35)
    pts=[(-55,70),(10,85),(60,50),(-20,30),(45,10),(80,85),(-85,30)]; ki=[];T=[]
    ctr=np.array([[-5,205,30],[8,212,38],[22,196,34],[0,192,14],[30,188,10],[36,214,24],[-22,196,20.]])
    for (a0,b0),tt in zip(pts,ctr):
        i=np.argsort((uv[:,0]-a0)**2+(uv[:,1]-b0)**2)[:9]; ki+=list(i); T.append((x[i],tt+(x[i]-x[i].mean(0))*.7))
    k0=np.concatenate([t[0] for t in T]);k1=np.concatenate([t[1] for t in T]); mid=(k0+k1)/2+[0,0,18]
    y=run(x,uv,*c,kin=(ki,np.stack([k0,mid,k1,k1+[0,0,-6]])),steps=1500,iters=9,grav=.03,damp=.96,thick=2.0,fric=.25,kinend=.55,plastfrom=.3,yld=.03,boxx=400,boxy=112,ceil=1.6)
    return dict(tis_x=y,tis_uv=uv[:,:2],tis_f=quads(idx))
def hmap(x,f=None,d=1.,add=.4):
    from scipy.ndimage import maximum_filter,gaussian_filter
    x0,y0=-150,-150; h=np.zeros((480,320)); a=((x[:,0]-x0)/d).astype(int); b=((x[:,1]-y0)/d).astype(int); ok=(a>=0)&(a<320)&(b>=0)&(b<480); np.maximum.at(h,(b[ok],a[ok]),x[ok,2]+add); h=maximum_filter(h,3); return gaussian_filter(h,1.),x0,y0,d
def strips(T):
    """render script"""
    rg=np.random.default_rng(23); hm=hmap(T['tis_x'],add=.9); hm=(np.maximum(hm[0],.7),)+hm[1:]
    X=[];U=[];IJ=[];R=[];K=[];TY=[]; n0=0; sp=4.; info=[]
    S=[]
    for i in range(11):S.append((rg.uniform(-38,38),rg.uniform(-58,20),np.pi/2+rg.normal(0,.34),rg.uniform(72,108),i*1.1))
    for i in range(9):S.append((rg.uniform(-34,30),rg.uniform(66,96),np.pi/2+rg.normal(0,.55),rg.uniform(62,100),i*1.9+6))
    S+=[(58,132,.5,74,3),(-34,146,2.5,52,2)]
    for r,(cx,cy,an,ln,la) in enumerate(S):
        m=int(ln/sp)+1; t=(np.arange(m)-(m-1)/2)*sp; cu=rg.normal(0,.011)+np.cumsum(rg.normal(0,.0016,m)); th=an+np.cumsum(cu*sp)-(cu*sp).sum()/2; px=np.cumsum(np.cos(th)*sp);py=np.cumsum(np.sin(th)*sp); bow=rg.uniform(-.0022,.0030)
        p=np.c_[px-px.mean()+cx,py-py.mean()+cy,6+la*4.6+bow*t**2*2]; X.append(p);U.append(np.c_[t,np.zeros(m),np.full(m,r)])
        for g,k,ty in((1,1.,0),(2,.5,0),(4,.16,0)):
            i=np.arange(m-g);IJ.append(np.c_[i+n0,i+g+n0]);R.append(np.linalg.norm(p[i+g]-p[i],axis=1));K.append(np.full(m-g,k));TY.append(np.zeros(m-g))
        info.append((n0,m));n0+=m
    y=run(np.concatenate(X),np.concatenate(U),np.concatenate(IJ),np.concatenate(R),np.concatenate(K),np.concatenate(TY),hm=(hm[0]+4.1,)+hm[1:],steps=2600,iters=14,grav=.035,damp=.9,thick=8.5,fric=.35,boxx=60,boxy=72,ceil=26)
    return dict(st_x=y,st_i=np.array(info))
def dense(p,k):
    from scipy.interpolate import CubicSpline
    t=np.arange(len(p)); return CubicSpline(t,p)(np.linspace(0,len(p)-1,(len(p)-1)*k+1))
VT=lambda u,rg=None:84-.075*u+2.2*np.sin(u*.09+.6)+1.1*np.sin(u*.31)+.5*np.sin(u*.93+1)
def pouch(T,S):
    """render script"""
    rg=np.random.default_rng(7); s=1.25; nu=121; u=(np.arange(nu)-60)*s; v=np.concatenate([np.linspace(-105,84,152),np.linspace(84,105,18)]); nv=len(v); kt=151; jc=int(np.argmin(abs(u-16))); jh=int(np.argmin(abs(u+61))); ks=int(np.argmin(abs(v-28)))
    U,V=np.meshgrid(u,v); vt=VT(u); V=np.where(V<=84,-105+(V+105)*(vt+105)/189,105-(105-V)*(105-vt)/21)
    wob=1.4*np.sin(v*.35)+.8*np.sin(v*.97+2)+.4*np.sin(v*2.1)
    P=[];IDX=[];Q=[];CC=[];n0=0;last=None; HF=None

    out={}; allx=[];alluv=[]; F=[];cs=[]; ids={}
    for sh in(0,1):
        idx=np.arange(nu*nv).reshape(nv,nu)+n0; Us=U.copy();
        if sh==0: Us[ks:kt+1]+= (wob[ks:kt+1]*np.linspace(0,1,kt+1-ks)**.4)[:,None]*np.exp(-((u-u[jc])/9)**2)
        uvs=np.c_[Us.ravel(),V.ravel(),np.full(nu*nv,10+sh)]; n0+=nu*nv; ex=[]
        up=np.full(nu,-1); j=np.arange(jh,nu); up[j]=np.arange(len(j))+n0; ex.append(np.c_[Us[kt,j],V[kt,j]+.02,np.full(len(j),10+sh)]); n0+=len(j)
        lo=idx.copy(); hi=idx.copy(); low=lo[:kt+1]; top=hi[kt:].copy(); top[0,jh+1:]=up[jh+1:]
        parts=[]
        if sh==0:
            r=np.arange(ks+1,kt+1); du=np.arange(len(r))+n0; ex.append(np.c_[Us[r,jc]+.02,V[r,jc],np.full(len(r),10)]); n0+=len(r)
            right=low.copy(); right[:, :jc]=-1; right[r,jc]=du; left=low.copy(); left[ks:,jc+1:]=-1; body=low[:ks+1]
            lf=low[ks:].copy(); lf[:,jc+1:]=-1; rt=low[ks:].copy(); rt[:,:jc]=-1; rt[1:,jc]=du; parts=[body,lf,rt]; out['corner']=rt; ids['lf']=lf
        else: parts=[low]
        parts.append(top); ids[('top',sh)]=top; ids[('low',sh)]=low

        hp=idx[kt-2:kt+3,:jh+1]; parts_c=parts+[hp]
        if sh==0: parts_c.append(low[ks-2:ks+1])
        alluv+= [uvs]+ex; uvA=np.concatenate(alluv)
        for q in parts_c:
            q=q.copy(); cs.append(cons(q,uvA,1.,.10,.5))
        for q in parts: F.append(np.c_[quads(q),np.full(len(quads(q)),sh)])
    uv=np.concatenate(alluv); n=len(uv); F=np.concatenate(F); ij,rest,k,ty=[np.concatenate(a) for a in zip(*cs)]
    key=np.minimum(ij[:,0],ij[:,1]).astype(np.int64)*n+np.maximum(ij[:,0],ij[:,1]); _,q=np.unique(key,return_index=True); ij,rest,k,ty=ij[q],rest[q],k[q],ty[q]

    g=nu*nv; fr=np.arange(g); offs=n_f=int((uv[:,2]==10).sum()); a=np.arange(offs);
    seal=(abs(uv[a,0])>68)|(uv[a,1]<-95)|(uv[a,1]>95)
    from scipy.spatial import cKDTree
    B=np.where(uv[:,2]==11)[0]

    isup=np.zeros(n,bool)
    for sh in(0,1): t=ids[('top',sh)]; isup[t[1:].ravel()]=True; isup[t[0,jh+1:]]=True
    key=np.c_[uv[:,:2],isup*500.]; a=a[seal[a]]; dd,ii=cKDTree(key[B]).query(key[a]); ok=dd<.8; sij=np.c_[a[ok],B[ii[ok]]]
    ij=np.r_[ij,sij]; rest=np.r_[rest,np.full(len(sij),.12)]; k=np.r_[k,np.full(len(sij),1.)]; ty=np.r_[ty,np.full(len(sij),2)]
    x=np.c_[uv[:,0],uv[:,1],np.zeros(n)]; e=np.clip(1-(uv[:,0]/68)**2,0,1)*np.clip((uv[:,1]+95)/40,0,1); up=uv[:,2]==10; x[:,2]=.6; x[up,2]=1.2+34*np.sqrt(e[up])*np.clip((112-uv[up,1])/20,0,1); x[:,0]*=.94
    hm=hmap(T['tis_x'],add=.5)

    sp=[]
    for a0,m in S['st_i']: p=dense(S['st_x'][a0:a0+m],3); sp.append(np.c_[p,np.full(len(p),4.75)])
    sp=np.concatenate(sp)

    rt=out['corner']; ki=[];K=[]
    c=rt[-7:,jc:jc+7].ravel(); c=c[c>=0]; p=x[c].copy(); A=np.array([u[jc],28.]); Bp=np.array([70.,80.]); d=(Bp-A)/np.linalg.norm(Bp-A)
    def fold(p,th):
        r=p[:,:2]-A; al=r@d; nr=np.array([-d[1],d[0]]); h=r@nr; q=p.copy(); q[:,:2]=A+al[:,None]*d+(h*np.cos(th))[:,None]*nr; q[:,2]=17*np.clip((75-q[:,0])/40,.35,1)+np.abs(h)*np.sin(th)+5; return q
    ky=[p]+[fold(p,t) for t in(.7,1.4,2.1,2.55,2.55,2.5)]; ki.append(c);K.append(np.stack(ky))
    t0=np.concatenate([ids[('top',s_)][:,-6:].ravel() for s_ in(0,1)]); p=x[t0].copy(); hg=np.array([-66,96.]);
    def sw(p,th,z,sh=1.):
        r=p[:,:2]-hg; q=p.copy(); q[:,0]=hg[0]+sh*(r[:,0]*np.cos(th)-r[:,1]*np.sin(th)); q[:,1]=hg[1]+sh*(r[:,0]*np.sin(th)+r[:,1]*np.cos(th)); q[:,2]=p[:,2]*0+z+(p[:,1]-96)*.3; return q
    ky=[p,sw(p,.12,22,.97),sw(p,.45,30,.92),sw(p,.85,30,.88),sw(p,1.15,24,.85),sw(p,1.3,18,.83),sw(p,1.35,14,.82)]; ki.append(t0);K.append(np.stack(ky))
    quad=F[:,:4]; tr=np.r_[quad[:,[0,1,2]],quad[:,[0,2,3]]]; bk=np.r_[F[:,4],F[:,4]]==1; tr[bk]=tr[bk][:,::-1]; low=~isup[tr].any(1); tr=tr[low]
    y=run(x,uv,ij,rest,k,ty,tri=tr,sph=sp,hm=(hm[0]+.25,)+hm[1:],kin=(np.concatenate(ki),np.concatenate(K,1)),steps=2600,iters=12,grav=.012,damp=.95,thick=1.3,press0=.0035,press1=.0008,fric=.3,kinend=.6,plastfrom=.35,yld=.04)
    return dict(po_x=y,po_uv=uv,po_f=F)
def draft():
    """render script"""
    rg=np.random.default_rng(3); s=1.7; nu=int(184/s)+1; nv=int(267/s)+1; U,V=np.meshgrid((np.arange(nu)-(nu-1)/2)*s,(np.arange(nv)-(nv-1)/2)*s); idx=np.arange(nu*nv).reshape(nv,nu); uv=np.c_[U.ravel(),V.ravel(),np.zeros(nu*nv)]
    x=np.c_[uv[:,0],uv[:,1],(100+9*noise((nv,nu),30,rg)+3*noise((nv,nu),12,rg)).ravel()]
    y=run(x,uv,*cons(idx,uv,1.,.22,.8),steps=4200,iters=14,grav=.004,damp=.93,thick=2.0,fric=.3,R0=166,R1=37,rz=.86,relax=.72,plastfrom=.15,yld=.05)
    return dict(dr_x=y,dr_uv=uv[:,:2],dr_f=quads(idx))
if __name__=='__main__':
    import time; f=D+'/sim.npz'; o=dict(np.load(f)) if os.path.exists(f) else {}; w=sys.argv[2].split(',') if len(sys.argv)>2 else 'tissue strips pouch draft'.split()
    for a in w:
        t=time.time(); r=dict(tissue=tissue,strips=lambda:strips(o),pouch=lambda:pouch(o,o),draft=draft)[a](); o.update(r); k=[z for z in r if z.endswith('_x')][0]; print(a,r[k].shape,r[k].min(0).round(1),r[k].max(0).round(1),round(time.time()-t,1),'s',flush=True)
    np.savez(f,**o)
