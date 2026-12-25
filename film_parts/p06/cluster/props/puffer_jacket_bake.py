"""render script"""
import os,math,time,ctypes,subprocess,tempfile,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('OUT',HERE+'/puffer_jacket.npz')
SRC=r'''
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef double D;typedef struct{int a,b;float r,c;int k;}Con;typedef struct{int s,l,s1,l1,s2,l2,s3,l3,s4,l4;float r,c;}Puf;
void run(int n,D*x,D*v,D*w,const int*pid,const int*pi,const int*pj,const int*pw,const int*sf,int nc,Con*C,int nq,const Puf*Q,int ns,const D*seg,int steps,int sub,D rad,D grav,D damp,D fric,D selfr){
 D dt=1./60/sub,dt2=dt*dt;D*p=malloc(n*24);int M=1<<18;int*head=malloc(M*4),*nx=malloc(n*4);int*key=malloc(n*12);
 for(int s=0;s<steps*sub;s++){
  for(int i=0;i<n;i++)for(int k=0;k<3;k++){if(w[i]>0)v[3*i+k]=(v[3*i+k]-(k==2?grav:0)*dt)*(1-damp*dt);p[3*i+k]=x[3*i+k];if(w[i]>0)x[3*i+k]+=v[3*i+k]*dt;}
  for(int c=0;c<nc;c++){Con*q=C+((s&1)?nc-1-c:c);int a=q->a*3,b=q->b*3;D d0=x[a]-x[b],d1=x[a+1]-x[b+1],d2=x[a+2]-x[b+2],l2=d0*d0+d1*d1+d2*d2;if(q->k==1&&l2>q->r*q->r)continue;D W=w[q->a]+w[q->b];if(W<=0)continue;D l=sqrt(l2)+1e-12;D g=-(l-q->r)/(W+q->c/dt2)/l;D A=g*w[q->a],B=g*w[q->b];x[a]+=A*d0;x[a+1]+=A*d1;x[a+2]+=A*d2;x[b]-=B*d0;x[b+1]-=B*d1;x[b+2]-=B*d2;}
  /* 羽绒：面子总在里子外头，沿法线顶开（只顶不拉） */
  for(int c=0;c<nq;c++){const Puf*q=Q+c;D a[3],b[3],m[3],e=0,h=0;for(int k=0;k<3;k++){a[k]=x[3*q->s1+k]+x[3*q->l1+k]-x[3*q->s2+k]-x[3*q->l2+k];b[k]=x[3*q->s3+k]+x[3*q->l3+k]-x[3*q->s4+k]-x[3*q->l4+k];}
   m[0]=a[1]*b[2]-a[2]*b[1];m[1]=a[2]*b[0]-a[0]*b[2];m[2]=a[0]*b[1]-a[1]*b[0];for(int k=0;k<3;k++)e+=m[k]*m[k];if(e<1e-20)continue;e=1/sqrt(e);for(int k=0;k<3;k++){m[k]*=e;h+=m[k]*(x[3*q->s+k]-x[3*q->l+k]);}
   if(h>=q->r)continue;D ws=w[q->s],wl=w[q->l];if(ws+wl<=0)continue;D g=(q->r-h)/(ws+wl+q->c/dt2);if(g>.0012)g=.0012;for(int k=0;k<3;k++){x[3*q->s+k]+=ws*g*m[k];x[3*q->l+k]-=wl*g*m[k];}}
  if(selfr>0){memset(head,-1,M*4);D ih=1/selfr;
   #define HS(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(M-1))
   for(int i=0;i<n;i++){for(int k=0;k<3;k++)key[3*i+k]=(int)floor(x[3*i+k]*ih);if(!sf[i])continue;unsigned h=HS(key[3*i],key[3*i+1],key[3*i+2]);nx[i]=head[h];head[h]=i;}
   for(int i=0;i<n;i++){if(!sf[i])continue;int*K=key+3*i;
    for(int da=-1;da<=1;da++)for(int db=-1;db<=1;db++)for(int dc=-1;dc<=1;dc++)for(int j=head[HS(K[0]+da,K[1]+db,K[2]+dc)];j>=0;j=nx[j]){if(j<=i)continue;
     D d0=x[3*i]-x[3*j],d1=x[3*i+1]-x[3*j+1],d2=x[3*i+2]-x[3*j+2],l2=d0*d0+d1*d1+d2*d2;if(l2>=selfr*selfr||l2<1e-14)continue;
     if(pid[i]==pid[j]){int e=abs(pi[i]-pi[j]);if(pw[i])e=e<pw[i]-e?e:pw[i]-e;if(e<=2&&abs(pj[i]-pj[j])<=2)continue;}
     D W=w[i]+w[j];if(W<=0)continue;D l=sqrt(l2),g=.5*(selfr-l)/l/W;
     D r0=(x[3*i]-p[3*i])-(x[3*j]-p[3*j]),r1=(x[3*i+1]-p[3*i+1])-(x[3*j+1]-p[3*j+1]),r2=(x[3*i+2]-p[3*i+2])-(x[3*j+2]-p[3*j+2]);D dn=(r0*d0+r1*d1+r2*d2)/l2,f=.35/W;D t0=r0-dn*d0,t1=r1-dn*d1,t2=r2-dn*d2;
     x[3*i]+=w[i]*(g*d0-f*t0);x[3*i+1]+=w[i]*(g*d1-f*t1);x[3*i+2]+=w[i]*(g*d2-f*t2);x[3*j]-=w[j]*(g*d0-f*t0);x[3*j+1]-=w[j]*(g*d1-f*t1);x[3*j+2]-=w[j]*(g*d2-f*t2);}}}
  for(int k=0;k<ns;k++){const D*g=seg+7*k;D e[3]={g[3]-g[0],g[4]-g[1],g[5]-g[2]},R=g[6]+rad,lo[3],hi[3];D L=e[0]*e[0]+e[1]*e[1]+e[2]*e[2];for(int m=0;m<3;m++){lo[m]=fmin(g[m],g[m+3])-R;hi[m]=fmax(g[m],g[m+3])+R;}
   for(int i=0;i<n;i++){D*q=x+3*i;if(q[2]<lo[2]||q[2]>hi[2]||q[0]<lo[0]||q[0]>hi[0]||q[1]<lo[1]||q[1]>hi[1]||w[i]<=0)continue;
    D t=((q[0]-g[0])*e[0]+(q[1]-g[1])*e[1]+(q[2]-g[2])*e[2])/L;t=t<0?0:t>1?1:t;D r[3];for(int m=0;m<3;m++)r[m]=q[m]-g[m]-t*e[m];D l=sqrt(r[0]*r[0]+r[1]*r[1]+r[2]*r[2])+1e-12;if(l<R){D d[3],s0=0;D pu=R-l;if(pu>.003)pu=.003;for(int m=0;m<3;m++){r[m]/=l;q[m]+=r[m]*pu;d[m]=q[m]-p[3*i+m];s0+=d[m]*r[m];}for(int m=0;m<3;m++)q[m]-=fric*(d[m]-s0*r[m]);}}}
  for(int i=0;i<n;i++)if(x[3*i+2]<rad&&w[i]>0){x[3*i+2]=rad;for(int m=0;m<2;m++)x[3*i+m]-=.7*(x[3*i+m]-p[3*i+m]);}
  for(int i=0;i<3*n;i++){v[i]=(x[i]-p[i])/dt;if(v[i]>1.6)v[i]=1.6;if(v[i]<-1.6)v[i]=-1.6;}
 }free(p);free(head);free(nx);free(key);}
'''
def lib():
    d=tempfile.mkdtemp();open(d+'/s.c','w').write(SRC);subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC',d+'/s.c','-o',d+'/s.so','-lm']);return ctypes.CDLL(d+'/s.so')
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
RG=np.random.default_rng(739);_T=RG.random((32,32,32))*2-1
def nz(x,y,z=0.):
    p=[np.asarray(q,float)+100 for q in np.broadcast_arrays(x,y,z)];i=[np.floor(q).astype(int) for q in p];f=[q-k for q,k in zip(p,i)];f=[t*t*(3-2*t) for t in f];o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):o=o+_T[(i[0]+a)%32,(i[1]+b)%32,(i[2]+c)%32]*(f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])
    return o
S3=lambda *q:np.stack(np.broadcast_arrays(*q),-1).astype(float)
G=.0055;Q=16

def chair():
    s=[];Y=.205;R=.0115;zt=.8685
    a=np.linspace(0,math.pi/2,5);arc=[(-.05,Y-.045+.045*math.sin(t),zt-.045+.045*math.cos(t)) for t in a]
    P=arc+[(-.02,Y,.45),(.30,Y,.012)]
    for m in(1,-1):
        for p,q in zip(P,P[1:]):s.append((p[0],p[1]*m,p[2],q[0],q[1]*m,q[2],R))
        s.append((.38,.19*m,.45,-.12,.19*m,.012,R))
    s.append((-.05,-Y+.045,zt,-.05,Y-.045,zt,R))
    for z in np.arange(.70,.86,.016):s.append((-.047,-.195,z,-.047,.195,z,.008))
    for x in np.arange(.01,.39,.02):s.append((x,-.195,.452,x,.195,.452,.021))
    return np.array(s)

class Coat:
    def __init__(s):s.X=[];s.M=[];s.con=[];s.sf=[];s.idx={};s.n=0;s.np=0;s.ex={};s.puf=[]
    def add(s,name,X,cyc,pid=None,oi=0,oj=0):
        nv,nu=X.shape[:2];I=s.n+np.arange(nv*nu).reshape(nv,nu);s.n+=nv*nu;s.idx[name]=I;s.X.append(X.reshape(-1,3)+RG.normal(0,.0005,(nv*nu,3)));J,U=np.mgrid[:nv,:nu]
        if pid is None:s.np+=1;pid=s.np
        s.M.append(np.stack([np.full(nv*nu,pid),(U+oi).ravel(),(J+oj).ravel(),np.full(nv*nu,nu if cyc else 0)],1));s.sf.append(np.ones(nv*nu,int));return I,pid
    def link(s,A,B,r,c,k=0):
        A,B,r,c=[np.ravel(q) for q in np.broadcast_arrays(A,B,r,c)];s.con.append(np.stack([A,B,r,c,np.full(len(A),k)],1).astype(float))
    def cloth(s,I,DU,DV,cyc,bend=1.):
        """render script"""
        nv,nu=I.shape
        def rl(di):return (np.roll(I,-di,1),slice(None)) if cyc else (I[:,di:],slice(0,nu-di))
        sumu=lambda k:sum(np.roll(DU,-q,1) for q in range(k)) if cyc else sum(np.pad(DU[:,q:],((0,0),(0,q)),'edge') for q in range(k))
        sumv=lambda k:sum(np.pad(DV[q:],((0,q),(0,0)),'edge') for q in range(k))
        B,c=rl(1);s.link(I[:,c],B,DU[:,c],3e-8);s.link(I[:-1],I[1:],DV[:-1],3e-8);d=np.hypot(DU,DV)
        s.link(I[:-1][:,c],B[1:],d[:-1][:,c],1.5e-6);s.link(B[:-1],I[1:][:,c],d[:-1][:,c],1.5e-6)
        for q,cc in((2,2.5e-5),(4,1.6e-4)):
            B,c=rl(q);s.link(I[:,c],B,sumu(q)[:,c]*.985,cc/bend,1);s.link(I[:-q],I[q:],sumv(q)[:-q]*.985,cc/bend,1)
    def quilt(s,name,mid,out,du,seam,loft,cyc,slack=(1.19,1.15),g=G):
        """render script"""
        nv,nu=mid.shape[:2];gu=np.roll(mid,-1,1)-np.roll(mid,1,1) if cyc else np.gradient(mid,axis=1);nn=np.cross(gu,np.gradient(mid,axis=0));nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-12;out=nn*(1 if (nn*out).sum(-1).mean()>0 else -1)
        S,pid=s.add(name,mid+out*(loft*.32+.0007)[...,None],cyc);L,_=s.add(name+'_in',mid-out*(loft*.18+.0007)[...,None],cyc,pid)
        near=s.dist(seam,cyc);puf=np.clip(near/6.,0,1)
        rowS=seam.mean(1)>.8
        fu=1+(slack[1]-1)*puf;fv=np.full((nv,nu),slack[0]);vs=(seam>0)&~rowS[:,None];fv=np.where(vs,1.03,fv)
        s.cloth(S,du*fu,g*fv,cyc);s.cloth(L,du*(1+.02*puf),np.full((nv,nu),1.03)*g,cyc,3.)
        m=seam>0;s.link(S[m],L[m],.0012,1e-8);k=~m;s.pads(S,L,k,loft,cyc,out,mid);s.ex[name]=(seam,loft,near);return S,L
    def pads(s,S,L,k,loft,cyc,out,mid):
        nv,nu=S.shape;j,i=np.nonzero(k);ip,im=((i+1)%nu,(i-1)%nu) if cyc else (np.minimum(i+1,nu-1),np.maximum(i-1,0));jp,jm=np.minimum(j+1,nv-1),np.maximum(j-1,0)
        A=[(j,ip),(j,im),(jp,i),(jm,i)];n=np.cross(mid[A[0]]-mid[A[1]],mid[A[2]]-mid[A[3]]);f=(n*out[j,i]).sum(-1).mean()<0
        if f:A[0],A[1]=A[1],A[0]
        s.puf.append(np.stack([S[j,i],L[j,i]]+[q for a in A for q in(S[a],L[a])]+[loft[j,i],np.full(len(j),1.2e-5)],1))
    def dist(s,seam,cyc):
        nv,nu=seam.shape;d=np.where(seam>0,0,99.)
        for _ in range(12):
            for a,b in((0,1),(0,-1),(1,1),(1,-1)):
                r=np.roll(d,b,a)
                if a==0:r[0 if b>0 else -1]=99
                elif not cyc:r[:,0 if b>0 else -1]=99
                d=np.minimum(d,r+1)
        return d
def fill(seam_rows,seam,cellid,big,seed):
    """render script"""
    nv,nu=seam.shape;J,U=np.mgrid[:nv,:nu];f=np.zeros(nv);r=seam_rows
    for a,b in zip(r,r[1:]):f[a:b+1]=np.linspace(0,1,b-a+1)
    shp=np.sin(math.pi*np.clip(f,0,1)**1.35)[:,None];rn=np.random.default_rng(seed).uniform(.38,1.22,4000)[cellid%4000]
    return big*np.maximum(shp,0)**.75*rn*(1+.38*nz(U*.11+seed,J*.13,seed)+.16*nz(U*.3,J*.3,seed+4))
PHI=math.radians(-23);SH=.215
def place(s,y,h):
    """render script"""
    c,n=math.cos(PHI),math.sin(PHI);s,y=s*c-y*n,s*n+y*c;y=y+SH;r=.0135+h;t=s/r;q=np.clip(t,-math.pi/2,math.pi/2);rest=np.where(t>math.pi/2,s-r*math.pi/2,np.where(t<-math.pi/2,-s-r*math.pi/2,0))
    P=S3(-.05-r*np.sin(q),y,.8685+r*np.cos(q)-rest);N=S3(-np.sin(q),0*q,np.cos(q));low=np.minimum(0,P[...,2]-.02);P[...,2]-=low;P[...,0]+=low*1.0;return P,N
VC=.185
def build():
    C=Coat();nu,nv=216,Q*10+1;J,U=np.mgrid[:nv,:nu];u=U/(nu-1);v=J*G;cir=.60+(1.175-.60)*sm(0,.19,v)+.05*sm(.3,.9,v)
    side=np.where((u<.25)|(u>.75),1,-1);e=np.minimum(np.abs(u-.25),np.abs(u-.75))*cir;r=.022;Y_=cir/4+r*(math.pi/2-1);ya=np.where(e<r*math.pi/2,Y_-r+r*np.cos(np.minimum(e/r,math.pi/2)),Y_-r-(e-r*math.pi/2))
    y=ya*np.where(u<.5,1,-1);h=.042+r*side*np.sin(np.minimum(e/r,math.pi/2))
    P,N=place(v-VC,y+.004*np.where(u<.5,1,-1),h);out=N*side[...,None]
    PB=P.copy();seam=np.zeros((nv,nu),int);rows=np.arange(0,nv,Q);seam[rows]=1;seam[:,4]=seam[:,nu-5]=1;seam[:,0]=seam[:,-1]=1;seam[:,[round((nu-1)*.25),round((nu-1)*.75)]]=1;cell=np.zeros((nv,nu),int)
    for k in range(10):
        cs=np.r_[4,np.arange(4+(17 if k%2 else 36),nu-10,36),nu-5];cs=cs+np.r_[0,np.random.default_rng(k).integers(-1,2,len(cs)-2),0]
        for q in cs:seam[k*Q:k*Q+Q+1,q]=1
        cell[k*Q:k*Q+Q+1]=k*40+np.searchsorted(cs,U[k*Q:k*Q+Q+1],'right')
    loft=fill(rows,seam,cell,.040,5);dd=C.dist(seam,False);loft=loft*np.clip(dd/3.5,0,1)**.6+.0007
    S,L=C.quilt('body',P,out,cir/(nu-1),seam,loft,False);C.sf[0].reshape(nv,nu)[:, :]=1

    for cs in(np.arange(3,nu//4-3),np.arange(3*nu//4+4,nu-3)):
        mc=(nu//2-1-cs) if cs[0]<nu//2 else (nu*3//2-1-cs);mc=np.clip(mc,0,nu-1);jj=slice(0,84);C.pads(L[jj][:,cs],L[jj][:,mc],np.ones((84,len(cs)),bool),np.full((84,len(cs)),.005),False,N[jj][:,cs],P[jj][:,cs])

    a,b=round(.225/G),round(.79/G);C.link(S[a:b,0],S[a:b,-1],.0045,2e-8);C.link(L[a:b,0],L[a:b,-1],.0045,2e-8);C.ex['zip']=(a,b)

    i0,i1,j0,j1=nu-50,nu-19,round(.50/G),round(.70/G);sub=S[j0:j1+1,i0:i1+1];pv,pu=sub.shape;a,b=np.meshgrid(np.linspace(0,1,pu),np.linspace(0,1,pv));X0=np.concatenate(C.X)[sub];No=out[j0:j1+1,i0:i1+1]
    bul=np.sin(math.pi*a)**.8*(1-b)**.8*.030+.004;K,_=C.add('pocket',X0+No*(bul+.014)[...,None],False,1,i0,j0);g=(cir/(nu-1))[j0:j1+1,i0:i1+1]
    C.cloth(K,g*(1.22-.17*b)*1.02,np.full((pv,pu),G*1.10),False,1.6);edge=np.zeros((pv,pu),bool);edge[:,0]=edge[:,-1]=edge[-1]=True;C.link(K[edge],sub[edge],.0012,1e-8)
    hold=.040*np.exp(-((a-.50)/.15)**2)*np.exp(-(b/.40)**2)+.007*np.sin(math.pi*a)*np.sin(math.pi*np.clip(b,0,1))+.001;m=~edge;C.pads(K,sub,m,hold,False,No,X0);C.ex['pk']=(i0,i1,j0,j1)

    ns=74;nl=round(.57/G/1)+1;nl=Q*6+7+1
    for nm,ub,axis,hh in(('slA',.25,[(.085,.285),(.24,.335),(.42,.315),(.62,.25)],.104),('slB',.75,[(.065,-.250),(-.04,-.215),(-.20,-.17),(-.46,-.13)],.104)):
        J,A=np.mgrid[:nl,:ns];t=J/(nl-1);a=A/ns*2*math.pi;ci=(.43-.155*t**.9)*(1-.12*sm(.93,1,t));k=np.linspace(0,1,len(axis));from_=np.array(axis);T=t*.985
        cs=np.interp(T,k,from_[:,0]);cy=np.interp(T,k,from_[:,1]);d=np.gradient(from_,axis=0);dx=np.interp(T,k,d[:,0]);dy=np.interp(T,k,d[:,1]);l=np.hypot(dx,dy);tw=(1.9 if nm=='slA' else .8)*sm(.30,.80,t);a0=a;a=a+tw;w=ci/4*.93*np.cos(a)
        P,N=place(cs-dy/l*w,cy+dx/l*w,hh+.017*np.sin(a));Pc,_=place(cs-dy/l*w*.8,cy+dx/l*w*.8,hh+0*a);o=P-Pc;o/=np.linalg.norm(o,axis=-1,keepdims=True)+1e-9
        rows=np.r_[np.arange(0,Q*6+1,Q),nl-1];seam=np.zeros((nl,ns),int);seam[rows]=1;cell=(J//Q)*9+(A//25)+900
        for q in range(6):
            for z in(((8+q*11)%ns),((45+q*11)%ns)):seam[q*Q:q*Q+Q+1,z]=1
        loft=fill(rows,seam,cell,.034,11 if nm=='slA' else 23);emp=(1-.85*np.exp(-((t-.46)/.17)**2))*(.62+.38*nz(t*5,np.cos(a)*1.5,ub*9));loft=loft*np.clip(emp,.13,1)*np.clip(C.dist(seam,True)/3.5,0,1)**.6+.0007
        s0,l0=C.quilt(nm,P,o,ci/ns,seam,loft,True,(1.10,1.03))
        a=a0;jv=np.clip(np.round((.175-.105*np.cos(a[0]-(0 if nm=='slA' else math.pi)))/G),0,nv-1).astype(int);iu=np.round(ub*(nu-1)+5*np.sin(a[0])).astype(int);C.link(s0[0],S[jv,iu],.002,1e-8);C.link(l0[0],L[jv,iu],.004,1e-8)
        for I in(s0,l0):C.sf[C.block(I)].reshape(I.shape)[:3]=0

        nr=11;J,A=np.mgrid[:nr,:ns];sP,_=np.concatenate(C.X)[s0[-1]],0;cen=sP.mean(0);dr=sP.mean(0)-np.concatenate(C.X)[s0[-9]].mean(0);dr/=np.linalg.norm(dr);X=cen+(sP-cen)[None]*(.95-.15*np.arange(nr)/nr)[:,None,None]+dr*(np.arange(nr)*.0052)[:,None,None]
        R,_=C.add(nm+'_rib',X,True);C.cloth(R,np.full((nr,ns),(.215-.0)/ns),np.full((nr,ns),G),True,6.);C.link(R[0],s0[-1],.0015,1e-8)

    nh,nw=128,42;W_,Uh=np.mgrid[:nw,:nh];t=Uh/(nh-1);w=W_/(nw-1);an=math.pi*t;r=1-w
    q_=2*t-1;rs=-.035+.265*np.abs(np.sin(an))**.62;ry=.066+.180*np.sign(np.cos(an))*np.abs(np.cos(an))**.80;ls,ly=-.035+.015*np.sin(an),.066-.080*q_;k_=w**.92;sH=rs*(1-k_)+ls*k_;yH=ry*(1-k_)+ly*k_
    PT_,_=place(sH,yH,.092+0*w);P,N=place(sH,yH,.124+.020*np.sin(math.pi*w)*np.sin(an)+.006*nz(t*7,w*4,2));du=np.hypot(np.gradient(sH,axis=1),np.gradient(yH,axis=1))*1.10;gv=np.hypot(np.gradient(sH,axis=0),np.gradient(yH,axis=0))
    seam=np.zeros((nw,nh),int);rows=np.array([0,4,17,29,nw-1]);seam[rows]=1;seam[:,0]=seam[:,-1]=1;cell=np.searchsorted(rows,W_,'right')*7+Uh//43+2000
    seam[4:18,40]=1;seam[4:18,88]=1;seam[17:30,64]=1;seam[29:,36]=1;seam[29:,92]=1
    loft=fill(rows,seam,cell,.024,31);loft=loft*np.clip(C.dist(seam,False)/3.5,0,1)**.6+.0007;H,HL=C.quilt('hood',P,N,du,seam,loft,False,(1.10,1.05),gv)
    for I in(H,HL):f=C.sf[C.block(I)].reshape(I.shape);f[(w>.35)&~((Uh%6==0)&(W_%2==0))]=0
    C.ha=(H[3::7,3::9].ravel(),PT_[3::7,3::9].reshape(-1,3))

    XX=np.concatenate(C.X);hs=HL[2:,4:-4][(np.abs(sH[2:,4:-4])<.05)][::23];fs=S[:, :nu//4].ravel();fs=np.r_[fs,S[:,3*nu//4:].ravel()];nr_=fs[np.argmin(((XX[hs][:,None]-XX[fs][None])**2).sum(-1),1)];C.link(hs,nr_,np.linalg.norm(XX[hs]-XX[nr_],axis=1)*.45,1e-6)
    he=np.r_[HL[:,0],HL[:,-1]];ne=fs[np.argmin(((XX[he][:,None]-XX[fs][None])**2).sum(-1),1)];C.link(he,ne,.016,2e-6)
    C.pin=[];se=v-VC
    for I in(S,L):C.pin.append(I[(np.abs(PB[...,0]+.05)<.025)&(PB[...,2]>.90)&((u<.21)|(u>.79))])
    C.pin=np.concatenate(C.pin);return C
def block(s,I):
    q=0
    for k,b in enumerate(s.X):
        if q==I[0,0]:return k
        q+=len(b)
Coat.block=block
if __name__=='__main__':
    C=build();x=np.concatenate(C.X);n=len(x);v=np.zeros_like(x);w=np.ones(n);c=np.concatenate(C.con);A=np.zeros(len(c),[('a','i4'),('b','i4'),('r','f4'),('c','f4'),('k','i4')])
    for i,k in enumerate('abrck'):A[k]=c[:,i]
    pf=np.concatenate(C.puf);PF=np.zeros(len(pf),[('i','i4',10),('f','f4',2)]);PF['i']=pf[:,:10];PF['f']=pf[:,10:];M=np.concatenate(C.M).astype(np.int32);sf=np.concatenate(C.sf).astype(np.int32);seg=chair();Lb=lib();P=lambda a:a.ctypes.data_as(ctypes.c_void_p);d=ctypes.c_double;mm=[np.ascontiguousarray(M[:,i]) for i in range(4)];t0=time.time()
    na=4000;x=np.r_[x,np.zeros((na,3))-5];v=np.zeros_like(x);w=np.r_[w,np.zeros(na)];M=np.r_[M,np.full((na,4),-1,np.int32)];sf=np.r_[sf,np.zeros(na,np.int32)];mm=[np.ascontiguousarray(M[:,i]) for i in range(4)];nxt=[n];n+=na
    def anc(I,c_,at=None):
        global A
        k=len(I);J_=nxt[0]+np.arange(k);nxt[0]+=k;assert nxt[0]<=n;x[J_]=x[I] if at is None else at;q=np.zeros(k,A.dtype);q['a'],q['b'],q['c']=I,J_,c_;A=np.concatenate([A,q])
    print('点',n,'约束',len(c),flush=True)
    def go(steps,sub=12,damp=2.,fric=.55,grav=9.8,selfr=.0064):Lb.run(n,P(x),P(v),P(w),*[P(a) for a in mm],P(sf),len(A),P(A),len(PF),P(PF),len(seg),P(seg),steps,sub,d(.003),d(grav),d(damp),d(fric),d(selfr))
    def save(st):
        o={}
        for nm,I in C.idx.items():o[nm]=np.round(np.stack([q[I] for q in st])*20000).astype(np.int16)
        for nm in('body','slA','slB','hood'):o[nm+'.seam'],o[nm+'.loft']=C.ex[nm][0].astype(np.int8),(C.ex[nm][1]*1e4).astype(np.int16)
        o['zip'],o['pk'],o['seg']=np.array(C.ex['zip']),np.array(C.ex['pk']),seg;np.savez_compressed(OUT,**o);print('存了',os.path.getsize(OUT))
    T=int(os.environ.get('N',200));go(24,damp=20.,grav=3.);v[:]=0
    B=C.idx['body'].ravel();r_=x[B];on=(np.hypot(r_[:,0]+.05,r_[:,2]-.8685)<.024)&(r_[:,2]>.872)&(np.abs(r_[:,1])<.17);anc(B[on],6e-6);q_=C.pin[(np.abs(x[C.pin][:,0]+.05)<.09)][::2];anc(q_,2e-5);anc(C.ha[0],4e-5,C.ha[1]);print('前襟勾住',len(q_));print('椅背顶上压住',on.sum(),'点')
    for q in range(8):
        o=x.copy();go(T//8,damp=2. if q<5 else 6.);print(f'{q+1}/8 {time.time()-t0:.0f}s 挪 {np.linalg.norm(x-o,axis=1).mean()*1000:.1f}mm z {x[:,2].min():.3f}..{x[:,2].max():.3f} y {x[:,1].min():.3f}..{x[:,1].max():.3f}',flush=True);assert np.isfinite(x).all()
        if q%2:save([x,x])
    st=x.copy();g=np.exp(-(np.linalg.norm((x-np.array([.0,-.12,.62]))/np.array([.14,.2,.22]),axis=1))**2);v+=np.outer(g,[.55,.30,.18])*1.1
    go(6,damp=1.);x[:]=st+(x-st)*(np.exp(-(np.linalg.norm((x-np.array([0,-.10,.60]))/np.array([.22,.26,.32]),axis=1))**2)*.55)[:,None];print('一缩最多挪',(np.linalg.norm(x-st,axis=1).max()*1000).round(1),'mm');save([st,x])
