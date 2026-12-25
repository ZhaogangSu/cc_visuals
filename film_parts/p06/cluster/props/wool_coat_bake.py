"""render script"""
import os,sys,math,time,ctypes,subprocess,tempfile,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('WCOUT',HERE+'/wool_coat.npz')
SRC=r'''
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef double D;typedef struct{int a,b;float r,c;int k;}Con;
static D H(const D*g,int ny,int nx,D x,D y){x=(x-.40)/.01;y=(y-5.6)/.01;if(x<0||y<0||x>=nx-1||y>=ny-1)return -1;int i=(int)x,j=(int)y;D u=x-i,v=y-j,a=g[j*nx+i],b=g[j*nx+i+1],c=g[(j+1)*nx+i],d=g[(j+1)*nx+i+1];if(a<0||b<0||c<0||d<0){D m=a;if(b>m)m=b;if(c>m)m=c;if(d>m)m=d;return m;}return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v;}
void run(int n,D*x,D*v,D*w,const int*pid,const int*pi,const int*pj,const int*pw,int nc,Con*C,const D*hg,int hy,int hx,const D*wg,int wy,int ns,const D*seg,int steps,int sub,D rad,D grav,D damp,D fric,D selfr,D wx,D wy_){
 D dt=1./60/sub;D*p=malloc(n*24);int M=1<<17;int*head=malloc(M*4),*nx=malloc(n*4);
 for(int s=0;s<steps*sub;s++){
  for(int i=0;i<n;i++){for(int k=0;k<3;k++){D a=k==2?-grav:0;if(w[i]>0)v[3*i+k]=(v[3*i+k]+a*dt)*(1-damp*dt);p[3*i+k]=x[3*i+k];if(w[i]>0)x[3*i+k]+=v[3*i+k]*dt;}}
  for(int c=0;c<nc;c++){Con*q=C+((s&1)?nc-1-c:c);int a=q->a*3,b=q->b*3;D W=w[q->a]+w[q->b];if(W<=0)continue;D d0=x[a]-x[b],d1=x[a+1]-x[b+1],d2=x[a+2]-x[b+2],l=sqrt(d0*d0+d1*d1+d2*d2)+1e-12;if(q->k==1&&l>q->r)continue;D g=-(l-q->r)/(W+q->c/(dt*dt))/l;D A=g*w[q->a],B=g*w[q->b];x[a]+=A*d0;x[a+1]+=A*d1;x[a+2]+=A*d2;x[b]-=B*d0;x[b+1]-=B*d1;x[b+2]-=B*d2;}
  /* 自碰撞 */
  if(selfr>0){memset(head,-1,M*4);D ih=1/selfr;
   #define HS(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(M-1))
   for(int i=0;i<n;i++){int a=floor(x[3*i]*ih),b=floor(x[3*i+1]*ih),c=floor(x[3*i+2]*ih);unsigned h=HS(a,b,c);nx[i]=head[h];head[h]=i;}
   for(int i=0;i<n;i++){int a=floor(x[3*i]*ih),b=floor(x[3*i+1]*ih),c=floor(x[3*i+2]*ih);
    for(int da=-1;da<=1;da++)for(int db=-1;db<=1;db++)for(int dc=-1;dc<=1;dc++)for(int j=head[HS(a+da,b+db,c+dc)];j>=0;j=nx[j]){if(j<=i)continue;
     if(pid[i]==pid[j]){int e=abs(pi[i]-pi[j]);if(pw[i])e=e<pw[i]-e?e:pw[i]-e;if(e<=2&&abs(pj[i]-pj[j])<=2)continue;}
     D d0=x[3*i]-x[3*j],d1=x[3*i+1]-x[3*j+1],d2=x[3*i+2]-x[3*j+2],l2=d0*d0+d1*d1+d2*d2;if(l2>=selfr*selfr||l2<1e-14)continue;D W=w[i]+w[j];if(W<=0)continue;D l=sqrt(l2),g=.5*(selfr-l)/l/W;
     D t[3];D r0=(x[3*i]-p[3*i])-(x[3*j]-p[3*j]),r1=(x[3*i+1]-p[3*i+1])-(x[3*j+1]-p[3*j+1]),r2=(x[3*i+2]-p[3*i+2])-(x[3*j+2]-p[3*j+2]);D dn=(r0*d0+r1*d1+r2*d2)/l2;t[0]=r0-dn*d0;t[1]=r1-dn*d1;t[2]=r2-dn*d2;D f=.35/W;
     x[3*i]+=w[i]*(g*d0-f*t[0]);x[3*i+1]+=w[i]*(g*d1-f*t[1]);x[3*i+2]+=w[i]*(g*d2-f*t[2]);x[3*j]-=w[j]*(g*d0-f*t[0]);x[3*j+1]-=w[j]*(g*d1-f*t[1]);x[3*j+2]-=w[j]*(g*d2-f*t[2]);}}}
  /* 车和车把 */
  for(int i=0;i<n;i++){if(w[i]<=0)continue;D*q=x+3*i;D nn[3]={0,0,0};int hit=0;D hh=H(hg,hy,hx,q[0],q[1]);
   int jy=(int)((q[1]-5.6)/.01),jz=(int)((q[2]-.10)/.01);
   if(hh>.7&&q[2]<hh+rad&&q[2]>.44){D up=hh+rad-q[2],W=1.262;if(jy>=0&&jy<wy&&jz>=0&&jz<69&&wg[jy*81+jz]>1.255)W=wg[jy*81+jz];D ot=W+rad-q[0];
     if(up<ot||q[0]<1.2){if(up<.12){q[2]+=up<.004?up:.004;nn[2]=1;hit=1;}}else if(ot>0){q[0]+=ot<.004?ot:.004;nn[0]=1;hit=1;}}
   else if(hh<.7&&jy>=0&&jy<wy&&jz>=0&&jz<69){D W=wg[jy*81+jz];if(W>1.255&&q[0]<W+rad&&q[0]>W-.05){D o=W+rad-q[0];q[0]+=o<.004?o:.004;nn[0]=1;hit=1;}}
   for(int k=0;k<ns;k++){const D*g=seg+7*k;D e[3]={g[3]-g[0],g[4]-g[1],g[5]-g[2]};D L=e[0]*e[0]+e[1]*e[1]+e[2]*e[2],t=((q[0]-g[0])*e[0]+(q[1]-g[1])*e[1]+(q[2]-g[2])*e[2])/L;t=t<0?0:t>1?1:t;D r[3];for(int m=0;m<3;m++)r[m]=q[m]-g[m]-t*e[m];D l=sqrt(r[0]*r[0]+r[1]*r[1]+r[2]*r[2])+1e-12,R=g[6]+rad;if(l<R){for(int m=0;m<3;m++){q[m]+=r[m]/l*(R-l);nn[m]=r[m]/l;}hit=1;}}
   if(hit){D d[3],s0=0;for(int m=0;m<3;m++){d[m]=q[m]-p[3*i+m];s0+=d[m]*nn[m];}for(int m=0;m<3;m++)q[m]-=fric*(d[m]-s0*nn[m]);}}
  for(int i=0;i<3*n;i++){v[i]=(x[i]-p[i])/dt;if(v[i]>3)v[i]=3;if(v[i]<-3)v[i]=-3;}
 }free(p);free(head);free(nx);}
'''
def lib():
    d=tempfile.mkdtemp();open(d+'/s.c','w').write(SRC);subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC',d+'/s.c','-o',d+'/s.so','-lm']);return ctypes.CDLL(d+'/s.so')
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
_r=np.random.default_rng(1908);_T=_r.random((32,32,32))*2-1
def nz(x,y,z=0.):
    p=[np.asarray(q,float)+100 for q in np.broadcast_arrays(x,y,z)];i=[np.floor(q).astype(int) for q in p];f=[q-k for q,k in zip(p,i)];f=[t*t*(3-2*t) for t in f];o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):o=o+_T[(i[0]+a)%32,(i[1]+b)%32,(i[2]+c)%32]*(f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])
    return o
class Cloth:
    """render script"""
    def __init__(s):s.R=[];s.X=[];s.idx={};s.n=0;s.con=[];s.meta=[];s.pin=[]
    def grid(s,name,rest,start,cyc=False,bend=1.,press=False,soft=1.):
        nv,nu=rest.shape[:2];I=s.n+np.arange(nu*nv).reshape(nv,nu);s.idx[name]=I;s.n+=nu*nv;R=rest.reshape(-1,3);s.R.append(R);s.X.append(start.reshape(-1,3));J,Q=np.mgrid[:nv,:nu]
        s.meta.append(np.stack([np.full(nu*nv,len(s.idx)),Q.ravel(),J.ravel(),np.full(nu*nv,nu if cyc else 0)],1));K=I-I[0,0]
        S_=start.reshape(-1,3)+0.;SF=np.broadcast_to(np.asarray(soft,float),(nv,nu)).ravel()
        def add(A,B,c,k=0,Q_=R):
            A,B=A.ravel(),B.ravel();c=c*SF[A] if k==1 or Q_ is not R else c;l=np.linalg.norm(Q_[A]-Q_[B],axis=1);s.con.append(np.stack([A+I[0,0],B+I[0,0],l,np.full(len(A),c),np.full(len(A),k)],1))
        def pr(di,dj):
            if cyc:B=np.roll(K,-di,1)[dj:];A=K[:nv-dj];return A,B
            if di>=0:return K[:nv-dj,:nu-di],K[dj:,di:]
            return K[:nv-dj,-di:],K[dj:,:nu+di]
        add(*pr(1,0),2e-8);add(*pr(0,1),1e-8);add(*pr(1,1),1.2e-6);add(*pr(-1,1),1.2e-6)
        for q,c in((2,6e-6),(4,2.5e-5),(7,9e-5)):add(*pr(q,0),c/bend,0 if press else 1,S_ if press else R);add(*pr(0,q),c/bend,0 if press else 1,S_ if press else R)
        return I
    def sew(s,p,q,l=.0):s.con.append(np.stack([np.ravel(p),np.ravel(q),np.full(np.size(p),l),np.full(np.size(p),1e-7),np.zeros(np.size(p))],1).astype(float))
    def run(s,seg,steps,sub=14,rad=.0055,selfr=.0068,grav=9.8,damp=1.6,fric=.8,col=True,chunks=6,log=True):
        x=np.concatenate(s.X).astype(float).copy();v=np.zeros_like(x);w=np.ones(s.n);w[s.pin]=0;c=np.concatenate(s.con);A=np.zeros(len(c),[('a','i4'),('b','i4'),('r','f4'),('c','f4'),('k','i4')])
        for i,k in enumerate('abrck'):A[k]=c[:,i]
        m=np.concatenate(s.meta).astype(np.int32);Z=dict(np.load(OUT));h,W=np.minimum(Z['col/H'].astype(float),.855),Z['col/W'].astype(float).copy()
        W[:,36:69]=np.where(W[:,36:69]>1.255,W[:,36:69],1.264);k_=np.array([1,4,6,4,1])/16.
        for _ in range(4):W[:,36:69]=np.apply_along_axis(lambda q:np.convolve(np.pad(q,2,'edge'),k_,'valid'),0,W[:,36:69])
        mx=lambda q:np.max([np.pad(q,1,'edge')[1+i:len(q)+1+i,1+j:q.shape[1]+1+j] for i in(-1,0,1) for j in(-1,0,1)],0)
        h=np.where(h>.7,mx(h),h);W[:,36:69]=np.maximum(W[:,36:69],mx(mx(np.where(Z['col/W'][:,36:69]>1.255,Z['col/W'][:,36:69],1.264))))
        W[174:]=-9;h[174:]=-1
        if not col:h[:]=-1;W[:]=-9
        seg=np.array(seg,float).reshape(-1,7);L=lib();P=lambda a:a.ctypes.data_as(ctypes.c_void_p);d=ctypes.c_double;mm=[np.ascontiguousarray(m[:,i]) for i in range(4)];t0=time.time()
        for q in range(chunks):
            o=x.copy();L.run(s.n,P(x),P(v),P(w),*[P(a) for a in mm],len(A),P(A),P(h),h.shape[0],h.shape[1],P(W),W.shape[0],len(seg),P(seg),steps//chunks,sub,d(rad),d(grav),d(damp),d(fric),d(selfr),d(0),d(0))
            if log:print(f'{q+1}/{chunks} {time.time()-t0:.0f}s 平均挪 {np.linalg.norm(x-o,axis=1).mean()*1000:.1f}mm z {x[:,2].min():.3f}',flush=True)
        e=c[c[:,4]==0][:s.n];ea,eb=e[:,0].astype(int),e[:,1].astype(int);st=np.linalg.norm(x[ea]-x[eb],axis=1)/np.maximum(e[:,2],1e-9);print('拉伸 99.9%',np.quantile(st,.999).round(3))
        return {n:x[I] for n,I in s.idx.items()}
def store(pre,R_,org):
    old={k:v for k,v in np.load(OUT).items() if not k.startswith(pre+'/')}
    for n,P in R_.items():old[f'{pre}/{n}']=np.round((P-np.array(org))*1e5).astype(np.int32)
    np.savez_compressed(OUT,**old);print('存了',{k:v.shape for k,v in old.items()},os.path.getsize(OUT))
HANDLE=[(.60,7.30,.75,.612,7.42,.95,.0155),(.612,7.42,.95,.65,7.44,1.,.0155),(.65,7.44,1.,1.15,7.44,1.,.0155),(1.15,7.44,1.,1.19,7.42,.95,.0155),(1.19,7.42,.95,1.20,7.30,.75,.0155)]
S3=lambda *q:np.stack(np.broadcast_arrays(*q),-1).astype(float)
def bake_cart():
    C=Cloth();G=.0092;X0,XE,Y0,YL=.585,1.335,6.02,1.50
    xr=lambda y:1.80-.09*sm(0,.9,y-Y0)-.30*sm(1.02,1.25,y-Y0)-.27*sm(1.18,1.46,y-Y0)
    def mg(nu,nv):b,a=np.mgrid[:nv+1,:nu+1];return a/nu,b/nv
    def crest_xy(a,b):CX=.86;return CX-.25+.50*a+.018*(2*a-1)*b,7.395-.05*(2*a-1)**2+.115*b
    KY=.77;YM=lambda y:7.555-(Y0+YL-y)*KY
    def crush(x,y,z):
        q=y-6.7;nr=1-.75*sm(7.12,7.3,y);w=(.040*np.sin(q*23+2.2*x+2.4*nz(x*1.7,q*1.6,3))+.011*np.sin(q*51-x*5+2*nz(x*4,q*3,9)))*(1+.55*nz(x*2.5,q*2.5,1))*nr;y=YM(y)+.02*nz(x*3,q*3,8);x=x+.025*nz(x*4,q*4,5)*np.clip((x-.6)*2,0,1);z=z+w+.012*nz(x*6,q*6,2)
        t=np.maximum(0,x-XE);r=.05;an=np.minimum(math.pi/2,t/r);o=x>XE;x=np.where(o,XE+.012+r*np.sin(an)+w*1.15*np.minimum(1,t/.06),x);z=np.where(o,z-r*(1-np.cos(an))-np.maximum(0,t-r*math.pi/2),z)
        c,s_=math.cos(.05),math.sin(.05);dx,dy=x-.9,y-7.4;return S3(.9+dx*c-dy*s_,7.4+dx*s_+dy*c,z)
    a,b=mg(round(1.16/G),round(YL/G));y=Y0+YL*b;bx,by=X0+(xr(y)-X0)*a,y+.030*np.sin(a*2.6-.4)*(1-b);BR=S3(bx,by,1.10);B=C.grid('body',BR,crush(bx,by,1.105))
    near=lambda x,y:B.ravel()[np.argmin((bx.ravel()[None]-np.ravel(x)[:,None])**2+(by.ravel()[None]-np.ravel(y)[:,None])**2,1)]
    AC=(1.165,7.05);NS=42;LS=.62;NL=round(LS/G);b,a=np.mgrid[:NL+1,:NS];a=a/NS*2*math.pi;b=b/NL;r=(.385-.100*b)/(2*math.pi);cap=.055*(np.sin(a)-.2)*(1-b)**2
    rest=S3(AC[0]+LS*b-cap,AC[1]+r*np.cos(a),1.25+r*np.sin(a));h=(.385-.100*b)/4.12;t=LS*b*.93-cap;th=.009+.010*(1-b);xb=XE+.112;k=xb-AC[0];wr=.019*np.sin(b*27+2.4*np.cos(a)+3*nz(b*4,np.cos(a),4))*(.6+.6*np.exp(-((b-.52)/.16)**2))*sm(.05,.2,b)*(1-sm(.8,.93,b))
    y=YM(AC[1])+h*np.cos(a)*.985-.05*b+.012*np.sin(b*5);u=np.maximum(0,t-k);q=np.minimum(math.pi/2,u/.05);thk=th*np.sin(a)+wr
    x_=np.where(t<k,AC[0]+t,xb+.05*np.sin(q)+thk*np.sin(q));z_=np.where(t<k,1.185+thk,1.185-.05*(1-np.cos(q))-np.maximum(0,u-.05*math.pi/2)+thk*np.cos(q))
    c,s_=math.cos(.05),math.sin(.05);dx,dy=x_-.9,y-7.4;st=S3(.9+dx*c-dy*s_,7.4+dx*s_+dy*c,z_);SV=C.grid('sleeve',st,st,True,.6,press=True,soft=4.)
    a=np.arange(NS)/NS*2*math.pi;C.sew(SV[0],near(AC[0]-.045*np.sin(a),AC[1]+.096*np.cos(a)))
    a,b=mg(round(.50/G),9);cx,cy=crest_xy(a,b);K=C.grid('collar',S3(cx,cy,1.125),crush(cx,cy,1.105)+S3(0,0,.022+.012*b),bend=.45);C.sew(K[0],near(cx[0],cy[0]),.0065)
    print('点',C.n);P=C.run(HANDLE,int(os.environ.get('N',170)));B=P['body'];n=np.cross(np.gradient(B,axis=1),np.gradient(B,axis=0));n/=np.linalg.norm(n,axis=2,keepdims=True);n*=1 if n[...,2].mean()>0 else -1
    q=np.hypot((np.maximum(0,bx-AC[0])*.42+np.minimum(0,bx-AC[0]))/.052,(by-AC[1])/.100);P['body']=B-n*(.013*(1-sm(.72,1.05,q)))[...,None];store('cart',P,(.9,6.3,0))
def bake_collar():
    """render script"""
    C=Cloth();G=.0055;PT=np.array([(6.6,.836),(7.2,.836),(7.27,.862),(7.418,1.0085),(7.430,1.0175),(7.444,1.0225),(7.457,1.018),(7.4635,1.004),(7.465,.98),(7.465,.2)]);t=np.r_[0,np.cumsum(np.hypot(*np.diff(PT,axis=0).T))];t-=t[5]
    tf=np.linspace(-.7,.8,3001);ker=np.exp(-np.linspace(-2.5,2.5,31)**2);ker/=ker.sum();cy,cz=[np.convolve(np.pad(np.interp(tf,t,PT[:,k]),15,'edge'),ker,'valid') for k in(0,1)];ty,tz=np.gradient(cy,tf),np.gradient(cz,tf);l=np.hypot(ty,tz)
    def base(X,s,h):
        X,s=X*.9945-s*.105+.012,s*.9945-X*.105;bk=np.maximum(0,-X-.285);r=.035;an=np.minimum(math.pi/2,bk/r);X=np.where(bk>0,-.285-r*np.sin(an),X);h=h-np.where(bk>0,r*(1-np.cos(an))+np.maximum(0,bk-r*math.pi/2),0);return base0(X,s,h)
    def base0(X,s,h):
        w=sm(.06,.4,s);y,z=np.interp(s,tf,cy),np.interp(s,tf,cz);n_y,n_z=-np.interp(s,tf,tz/l),np.interp(s,tf,ty/l);h=h+w*(.013*np.sin(X*41+s*7+.8+2.2*nz(X*5,s*3))+.006*nz(X*14,s*9,3)+.012);return S3(.90-X*(1-.05*w)-.012*w*nz(s*5,1.1),y+n_y*h,z+n_z*h)
    def mg(nu,nv):b,a=np.mgrid[:nv+1,:nu+1];return a/nu,b/nv
    a,b=mg(round(.50/G),round(.80/G));X,s=(a-.5)*.50,-.36+.80*b;BX,BS=X,s;B=C.grid('back',S3(X,s,0),base(X,s,-.0005*0+0*X));SW=[]
    ro=.0058;S1,S2=-.035,.84;F={}
    for m_,nm,lay in((1,'frontR',.0125),(-1,'frontL',.0062)):
        nv=round((S2-S1)/G);nu=round((.42 if m_>0 else .49)/G);a,b=mg(nu,nv);s=S1+(S2-S1)*b
        xr=np.interp(s,[-.04,.0,.335,.36,.6],[.074,.070,-.022,-.026,-.026]);D=np.interp(s,[-.04,.052,.098,.112,.16,.22,.28,.335,.6],[.004,.010,.112,.117,.100,.074,.040,.003,.002]);W=(.30 if m_>0 else .37)-xr;tot=D+W;d=D-a*tot
        slope=.092/.335;cs=np.where(s<.335,math.cos(math.atan(slope)),1);sn=np.where(s<.335,math.sin(math.atan(slope)),0)
        xf,sf=xr-d,s;e=d*cs;ar=np.clip(e/ro,0,math.pi);pe=np.where(e>0,np.where(e<math.pi*ro,-ro*np.sin(ar),e-math.pi*ro),0);hh=np.where(e>0,ro*(1-np.cos(ar)),0)
        al=d*sn;Xs=np.where(d>0,xr+pe*cs+al*sn*-1+0*a,xf);Ss=np.where(d>0,s+pe*sn+al*cs,sf)

        ux,us=np.where(s<.335,-math.sin(math.atan(slope)),0),np.where(s<.335,math.cos(math.atan(slope)),1);nx,ns=us,-ux;q=-d*ux;Xs=np.where(d>0,xr+q*ux+pe*nx,xf);Ss=np.where(d>0,s+q*us+pe*ns,sf)
        st=base(m_*Xs,Ss,lay+hh);I=C.grid(nm,st,st,bend=14.,press=True,soft=1+38*sm(.015,.09,-d));F[nm]=(I,m_*Xs,Ss,d)
        k=(np.abs(xf[0])>.076)&(np.abs(xf[0])<.25);SW.append((I[0][k],m_*xf[0][k],s[0][k]))
        fl,dr=d.ravel(),np.where(d.ravel()<-.004)[0]
        for s_,dk in((.10,.095),(.10,.05),(.125,.085),(.16,.08),(.16,.045),(.20,.065),(.245,.045),(.29,.025)):
            i=np.argmin((s.ravel()-s_)**2+(fl-dk)**2);j=dr[np.argmin((xf.ravel()[dr]-Xs.ravel()[i])**2+(s.ravel()[dr]-Ss.ravel()[i])**2)];C.sew([I.ravel()[i]],[I.ravel()[j]],.0125)
        if m_>0:FR=(I,xf,s)
        else:FL=(I,-xf,s)
    near=lambda x,y,I=B,GX=BX,GY=BS:I.ravel()[np.argmin((GX.ravel()[None]-np.ravel(x)[:,None])**2+(GY.ravel()[None]-np.ravel(y)[:,None])**2,1)]
    for i,x,y in SW:C.sew(i,near(x,y),.0062)
    bt=[(-.002,.375),(-.002,.62),(-.002,.74)]
    for x,y in bt:
        for dx in(-.006,0,.006):C.sew(near([x+dx],[y],*FR),near([x+dx],[y],*FL),.0076)

    NS=66;LS=.60;NL=round(LS/G);b,a=np.mgrid[:NL+1,:NS];a=a/NS*2*math.pi;b=b/NL;hw=(.385-.100*b)/4.15;Xs=.232+.030*b+.012*np.sin(b*5+1)+hw*np.cos(a);s0=.030-.050*np.sin(a)*(1-b)**2+LS*.94*b
    wr=.017*np.sin(b*29+2.2*np.cos(a)+3*nz(b*4,np.cos(a),4))*(.55+.7*np.exp(-((b-.50)/.17)**2))*sm(.03,.2,b)*(1-sm(.8,.93,b));st=base(Xs,s0,.040+(.007+.010*(1-b))*np.sin(a)+wr);SV=C.grid('sleeve',st,st,True,.7,press=True,soft=4.);C.sew(SV[0],near(np.minimum(Xs[0],.297),s0[0],*FR),.0062)

    Q=np.array([(.082,.060),(.076,.02),(.071,-.03),(.060,-.075),(.034,-.106),(0,-.116),(-.034,-.106),(-.060,-.075),(-.071,-.03),(-.076,.02),(-.082,.060)]);tq=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))];L_=tq[-1];uu=np.linspace(0,L_,400);qx,qs=[np.convolve(np.pad(np.interp(uu,tq,Q[:,k]),20,'reflect',reflect_type='odd'),np.ones(41)/41,'valid') for k in(0,1)]
    gx,gs=np.gradient(qx,uu),np.gradient(qs,uu);gl=np.hypot(gx,gs);ST,FA=.024,.060;nu,nv=round(L_/G),round((ST+FA)/G);a,b=mg(nu,nv);u=a*L_;c=b*(ST+FA);ox,os_=np.interp(u,uu,-gs/gl),np.interp(u,uu,gx/gl);flip=np.sign(ox[0,0]);ox,os_=ox*flip,os_*flip
    e=c-ST+ro*math.pi/2;ar=np.clip(e/ro,0,math.pi);inn=np.where(e<0,-c,-(ST-ro*math.pi/2)-ro*np.sin(ar)+np.maximum(0,e-math.pi*ro));hh=.0165+.003+ro*(1-np.cos(ar))
    end=1+.0*u;Xc,Sc=np.interp(u,uu,qx)+ox*inn,np.interp(u,uu,qs)+os_*inn;e2=np.minimum(u,L_-u);Sc=Sc-0.*e2
    st=base(Xc,Sc,hh);K=C.grid('collar',st,st,bend=2.5,press=True);qa,qb=np.interp(u[0],uu,qx),np.interp(u[0],uu,qs)
    for i,(x,y) in enumerate(zip(qa,qb)):
        if y<-.036:C.sew([K[0,i]],near([x],[y]),.012)
        else:C.sew([K[0,i]],near([x],[y],*(FR if x>0 else FL)),.005 if x>0 else .009)
    C.pin=[*B[:3].ravel(),*[i for q,x,_ in SW for i in q[(x>-.19)&(x<.25)]],*B[(np.abs(BS+.0)<.012)&(BX>-.21)&(BX<.24)],*K[0,(qb<-.036)]];print('点',C.n);P=C.run(HANDLE,int(os.environ.get('N',90)),damp=float(os.environ.get('DMP',5)),sub=16,rad=.0035,selfr=.0050);B=P['back'];n=np.cross(np.gradient(B,axis=1),np.gradient(B,axis=0));n/=np.linalg.norm(n,axis=2,keepdims=True);n*=1 if n[...,2].mean()>0 else -1
    P['back']=B-n*(.0030*sm(.060,.074,np.abs(BX))*sm(-.09,-.05,BS)*(1-sm(.10,.16,BS)))[...,None];store('collar',P,(.90,7.44,0))
if __name__=='__main__':
    for k in sys.argv[1:]:globals()['bake_'+k]()
