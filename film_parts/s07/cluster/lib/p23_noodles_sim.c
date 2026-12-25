// 面条的慢速松弛：细绳（长度、弯曲）、线段对线段碰撞带粘滞摩擦、碗的剖面距离场、一只半边蛋、会涨的底、会降的汤。单位毫米。
// 只在重算 p23_noodles.npz 时用：python3 p23_noodles.py bake
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef double D;
#define GR 280
#define GZ 300
static float sdf[GR][GZ];
static D HS=.5;
static D sd(D r,D z,D*nr,D*nz){D a=r/HS,b=(z+10)/HS;if(a<0)a=0;if(b<0)b=0;if(a>GR-2)a=GR-2.001;if(b>GZ-2)b=GZ-2.001;int i=a,j=b;D u=a-i,v=b-j;
 D p=sdf[i][j],q=sdf[i+1][j],s=sdf[i][j+1],t=sdf[i+1][j+1];*nr=((q-p)*(1-v)+(t-s)*v)/HS;*nz=((s-p)*(1-u)+(t-q)*u)/HS;D l=hypot(*nr,*nz)+1e-9;*nr/=l;*nz/=l;return p*(1-u)*(1-v)+q*u*(1-v)+s*(1-u)*v+t*u*v;}
static D sm(D x){x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
void set_bowl(const D*P,int n){for(int i=0;i<GR;i++)for(int j=0;j<GZ;j++){D r=i*HS,z=j*HS-10,b=1e9;int in=0;for(int k=0;k<n;k++){D x0=P[2*k],y0=P[2*k+1],x1=P[2*((k+1)%n)],y1=P[2*((k+1)%n)+1];D dx=x1-x0,dy=y1-y0,t=((r-x0)*dx+(z-y0)*dy)/(dx*dx+dy*dy+1e-12);if(k<n-1){t=t<0?0:t>1?1:t;D d=hypot(r-x0-t*dx,z-y0-t*dy);if(d<b)b=d;}if((y0>z)!=(y1>z)&&r<(x1-x0)*(z-y0)/(y1-y0)+x0)in=!in;}sdf[i][j]=in?-b:b;}}
// 段对段最近点
static D segseg(const D*p1,const D*q1,const D*p2,const D*q2,D*s_,D*t_,D*n){D d1[3],d2[3],r[3];for(int k=0;k<3;k++){d1[k]=q1[k]-p1[k];d2[k]=q2[k]-p2[k];r[k]=p1[k]-p2[k];}
 D a=d1[0]*d1[0]+d1[1]*d1[1]+d1[2]*d1[2],e=d2[0]*d2[0]+d2[1]*d2[1]+d2[2]*d2[2],f=d2[0]*r[0]+d2[1]*r[1]+d2[2]*r[2],s,t;
 if(a<1e-9&&e<1e-9){s=t=0;}else if(a<1e-9){s=0;t=f/e;}else{D c=d1[0]*r[0]+d1[1]*r[1]+d1[2]*r[2];if(e<1e-9){t=0;s=-c/a;}else{D b=d1[0]*d2[0]+d1[1]*d2[1]+d1[2]*d2[2],den=a*e-b*b;s=den>1e-6*a*e?(b*f-c*e)/den:.5;s=s<0?0:s>1?1:s;t=(b*s+f)/e;if(t<0){t=0;s=-c/a;}else if(t>1){t=1;s=(b-c)/a;}}}
 s=s<0?0:s>1?1:s;t=t<0?0:t>1?1:t;D l=0;for(int k=0;k<3;k++){n[k]=r[k]+s*d1[k]-t*d2[k];l+=n[k]*n[k];}l=sqrt(l);*s_=s;*t_=t;return l;}
typedef struct{int a,b;}Pair;
static Pair*PR;static int NPR,CAP;
/* kind: 0 面 1 鸡丝 2 葱(单点)  ; seg i 由点 i→i+1，last[i]=1 表示这段不存在(葱点的“段”长度为零) */
int run(int n,D*x,D*xp,const int*sid,const int*fst,const int*len,int ns,const int*kind,const D*r0,const D*r1,const D*dl,const D*rest,const D*guide,
        int steps,D g0,D g1,D grav,D damp,const D*lump,const D*lev,D*egg,int eggon,int active,D*maxv){
 /* lev: 底0,底1,拱0,拱1,汤0,汤1 ; lump: 128x128 高低不平, 2毫米一格 ; egg: 中心3, 四元数wxyz, 半轴3, 速度3, 质量 */
 static int*head=0,*nxt=0;static D*xo=0;static int cap=0;enum{HB=1<<17};
 if(n+8>cap){cap=n+8;head=realloc(head,HB*sizeof(int));nxt=realloc(nxt,cap*sizeof(int));xo=realloc(xo,cap*3*sizeof(D));}
 if(!PR){CAP=4000000;PR=malloc(CAP*sizeof(Pair));}
 D*rad=malloc(ns*sizeof(D)),*rl=malloc(ns*sizeof(D));D cell=7.0,mv=0;
 #define HSH(a,b,c) ((unsigned)((a)*73856093^(b)*19349663^(c)*83492791)&(HB-1))
 for(int st=0;st<steps;st++){D g=g0+(g1-g0)*(st+1)/steps;
  for(int s=0;s<ns;s++){D q=kind[s]?0:sm((g*1.35-dl[s])/1.0);rad[s]=r0[s]+(r1[s]-r0[s])*q;rl[s]=rest[s]*(1+(kind[s]?0:.13)*q);}
  D fl=lev[0]+(lev[1]-lev[0])*g,dome=lev[2]+(lev[3]-lev[2])*g,soup=lev[4]+(lev[5]-lev[4])*g;
  memcpy(xo,x,n*3*sizeof(D));mv=0;
  for(int i=0;i<n;i++){if(sid[i]>=active)continue;D wet=x[3*i+2]<soup?.45:1;for(int k=0;k<3;k++){D v=(x[3*i+k]-xp[3*i+k])*damp;if(v>.35)v=.35;if(v<-.35)v=-.35;if(k==2)v-=grav*wet;xp[3*i+k]=x[3*i+k];x[3*i+k]+=v;if(fabs(v)>mv)mv=fabs(v);}}
  for(int s=0;s<active;s++)if(guide[s]>0&&g>.2){int f=fst[s],m=len[s];D over=0;for(int i=0;i<m;i++)if(hypot(x[3*(f+i)],x[3*(f+i)+1])>90)over+=rl[s];if(over<20+((s*37)%30))for(int i=0;i<m*2/5;i++){D*p=x+3*(f+i),r=hypot(p[0],p[1])+1e-6,lim=93;if(r<lim){D w=guide[s]*sm((g-.2)/.3)*(1-2.4*i/m);p[0]+=p[0]/r*w;p[1]+=p[1]/r*w;if(r>68&&r<89&&p[2]<83)p[2]+=w*1.4;}}}
  if(eggon){for(int k=0;k<3;k++){D v=egg[10+k]*.9;if(k==2)v-=grav;v=v>.2?.2:v<-.2?-.2:v;egg[10+k]=v;egg[k]+=v;}
   // 面顶起来时蛋先歪后滑一截
   D dg=(g1-g0)/steps,h=sm((g-.35)/.25);egg[0]-=7*dg*h;egg[1]-=22*dg*h;D w=.62*dg*h,w2=.30*dg*h,a=egg[3],b=egg[4],c=egg[5],d=egg[6];egg[3]=a-.5*(w*b+w2*c);egg[4]=b+.5*(w*a+w2*d);egg[5]=c+.5*(w2*a-w*d);egg[6]=d+.5*(w*c-w2*b);}
  if(st%8==0){for(int i=0;i<HB;i++)head[i]=-1;NPR=0;
   for(int i=0;i<n;i++){if(sid[i]>=active)continue;int e=(i+1<n&&sid[i+1]==sid[i]);if(!e&&len[sid[i]]>1)continue;int j=e?i+1:i;D c[3];for(int k=0;k<3;k++)c[k]=.5*(x[3*i+k]+x[3*j+k]);int a=floor(c[0]/cell),b=floor(c[1]/cell),d=floor(c[2]/cell);
    for(int A=-1;A<2;A++)for(int B=-1;B<2;B++)for(int C=-1;C<2;C++){unsigned h=HSH(a+A,b+B,d+C);for(int q=head[h];q>=0;q=nxt[q]){int qe=(q+1<n&&sid[q+1]==sid[q])?q+1:q;D m[3]={.5*(x[3*q]+x[3*qe]),.5*(x[3*q+1]+x[3*qe+1]),.5*(x[3*q+2]+x[3*qe+2])};
      if((int)floor(m[0]/cell)!=a+A||(int)floor(m[1]/cell)!=b+B||(int)floor(m[2]/cell)!=d+C)continue;D dd=(c[0]-m[0])*(c[0]-m[0])+(c[1]-m[1])*(c[1]-m[1])+(c[2]-m[2])*(c[2]-m[2]);D R=rad[sid[i]]+rad[sid[q]]+3.6;if(dd>R*R)continue;if(sid[q]==sid[i]&&abs(q-i)<5)continue;if(NPR<CAP){PR[NPR].a=i;PR[NPR].b=q;NPR++;}}}
    unsigned h=HSH(a,b,d);nxt[i]=head[h];head[h]=i;}}
  for(int it=0;it<2;it++){
   for(int s=0;s<active;s++){int f=fst[s],m=len[s];D kb=kind[s]==1?1.6:.06;
    for(int i=f;i<f+m-1;i++){D*a=x+3*i,*b=a+3,d[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]};D l=sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9,c=.5*.9*(l-rl[s])/l;for(int k=0;k<3;k++){a[k]+=c*d[k];b[k]-=c*d[k];}}
    for(int o=2;o<4;o++)for(int i=f;i<f+m-o;i++){D*a=x+3*i,*b=a+3*o,d[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]};D l=sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9,L=rl[s]*o*(kind[s]==1?.995:.985);if(l<L){D hard=l<L*.86?.35:kb*.4;D c=.5*hard*(l-L)/l;for(int k=0;k<3;k++){a[k]+=c*d[k];b[k]-=c*d[k];}}}}
   for(int q=0;q<NPR;q++){int i=PR[q].a,j=PR[q].b;int ie=(i+1<n&&sid[i+1]==sid[i])?i+1:i,je=(j+1<n&&sid[j+1]==sid[j])?j+1:j;D s,t,N[3];D R=(rad[sid[i]]+rad[sid[j]])*(.97-.09*g);D l=segseg(x+3*i,x+3*ie,x+3*j,x+3*je,&s,&t,N);if(l>=R)continue;if(l<1e-5){N[0]=0;N[1]=0;N[2]=l=1e-5;}
    D dep=(R-l)*.42;for(int k=0;k<3;k++)N[k]/=l;D wa=1-s,wb=s,wc=1-t,wd=t;D W=wa*wa+wb*wb+wc*wc+wd*wd;if(i==ie){wa=1;wb=0;W=1+wc*wc+wd*wd;}if(j==je){wc=1;wd=0;W=wa*wa+wb*wb+1;}
    D T[3],tn=0;for(int k=0;k<3;k++){T[k]=wa*(x[3*i+k]-xo[3*i+k])+wb*(x[3*ie+k]-xo[3*ie+k])-wc*(x[3*j+k]-xo[3*j+k])-wd*(x[3*je+k]-xo[3*je+k]);}
    D dn=T[0]*N[0]+T[1]*N[1]+T[2]*N[2];for(int k=0;k<3;k++){T[k]-=dn*N[k];tn+=T[k]*T[k];}tn=sqrt(tn)+1e-9;D fr=.55*dep/tn;if(fr>.8)fr=.8;
    for(int k=0;k<3;k++){D c=(dep*N[k]-fr*.5*T[k])/W;x[3*i+k]+=wa*c;if(ie!=i)x[3*ie+k]+=wb*c;x[3*j+k]-=wc*c;if(je!=j)x[3*je+k]-=wd*c;}}
   D Q[9],*E=egg;if(eggon){D w=E[3],a=E[4],b=E[5],c=E[6];D m[9]={1-2*(b*b+c*c),2*(a*b-w*c),2*(a*c+w*b),2*(a*b+w*c),1-2*(a*a+c*c),2*(b*c-w*a),2*(a*c-w*b),2*(b*c+w*a),1-2*(a*a+b*b)};memcpy(Q,m,sizeof Q);}
   D F[3]={0,0,0},Tq[3]={0,0,0};
   for(int i=0;i<n;i++){if(sid[i]>=active)continue;D*p=x+3*i,R=rad[sid[i]];
    D rr=hypot(p[0],p[1])+1e-9,nr,nz,d=sd(rr,p[2],&nr,&nz);
    if(d<R){D c=R-d;D fr=.35;D tx=p[0]-xo[3*i],ty=p[1]-xo[3*i+1],tz=p[2]-xo[3*i+2];p[0]+=p[0]/rr*nr*c-fr*tx;p[1]+=p[1]/rr*nr*c-fr*ty;p[2]+=nz*c-fr*tz*(nz<.5);}
    if(kind[sid[i]]==2&&rr>80){p[0]*=1-.1*(rr-80)/rr;p[1]*=1-.1*(rr-80)/rr;}
    if(rr<86){int a=(p[0]+128)/2,b=(p[1]+128)/2;if(a>=0&&b>=0&&a<128&&b<128){D u=rr/86,z=fl+dome*(1-u*u)+lump[a*128+b]*(.6+.9*g)*(1-u*u*u*u)+R;if(p[2]<z){D c=z-p[2];p[2]+=c>.25?.25:c;p[0]-=.4*(p[0]-xo[3*i]);p[1]-=.4*(p[1]-xo[3*i+1]);}}}
    if(p[2]<R)p[2]=R;
    if(kind[sid[i]]==2&&rr<82&&p[2]<soup+.3)p[2]+=(soup+.3-p[2])*.3;
    if(eggon){D v[3]={p[0]-E[0],p[1]-E[1],p[2]-E[2]};D h[3]={Q[0]*v[0]+Q[3]*v[1]+Q[6]*v[2],Q[1]*v[0]+Q[4]*v[1]+Q[7]*v[2],Q[2]*v[0]+Q[5]*v[1]+Q[8]*v[2]};
     if(h[2]<R){D A=E[7]+R,B=E[8]+R,C=E[9]+R;D qx=h[0]/A,qy=h[1]/B,qz=h[2]/C,m=sqrt(qx*qx+qy*qy+qz*qz);if(m<1&&m>1e-4){D G[3]={qx/A/m,qy/B/m,qz/C/m};D gl=G[0]*G[0]+G[1]*G[1]+G[2]*G[2];D c=(1-m)/gl;D l3=sqrt(gl);c*=l3;if(c>.5)c=.5;
       D W[3];for(int k=0;k<3;k++){G[k]/=l3;}for(int k=0;k<3;k++)W[k]=Q[3*k]*G[0]+Q[3*k+1]*G[1]+Q[3*k+2]*G[2];for(int k=0;k<3;k++){p[k]+=.6*c*W[k];F[k]-=.6*c*W[k];}
       Tq[0]-=.6*c*(v[1]*W[2]-v[2]*W[1]);Tq[1]-=.6*c*(v[2]*W[0]-v[0]*W[2]);Tq[2]-=.6*c*(v[0]*W[1]-v[1]*W[0]);}}}}
   if(eggon){D im=1/E[13];for(int k=0;k<3;k++){D c=F[k]*im*(k==2?1:.25);E[k]+=c;E[10+k]+=c*.5;}D w[3];for(int k=0;k<3;k++){w[k]=Tq[k]*im/320*(k==2?.2:1);w[k]=w[k]>.002?.002:w[k]<-.002?-.002:w[k];}
     D a=E[3],b=E[4],c=E[5],d=E[6];D q[4]={a-.5*(w[0]*b+w[1]*c+w[2]*d),b+.5*(w[0]*a+w[1]*d-w[2]*c),c+.5*(w[1]*a+w[2]*b-w[0]*d),d+.5*(w[2]*a+w[0]*c-w[1]*b)};D l=sqrt(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]);for(int k=0;k<4;k++)E[3+k]=q[k]/l;}
  }}
 *maxv=mv;free(rad);free(rl);return NPR;}
