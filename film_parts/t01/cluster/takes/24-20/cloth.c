#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define NU 245
#define NV 141
#define N (NU*NV)
#define JF 10
typedef float f;
static const f h=.012f; f P[N][3],Q[N][3],Ve[N][3],w[N]; f G[100][131]; f *Hu; int hx,hy; f hs=0;
#define ID(i,j) ((j)*NU+(i))
static f bil(f*A,int nx,int ny,f x,f y){ if(x<0)x=0;if(y<0)y=0;if(x>nx-1.001f)x=nx-1.001f;if(y>ny-1.001f)y=ny-1.001f;int i=x,j=y;f u=x-i,v=y-j;return (1-v)*((1-u)*A[j*nx+i]+u*A[j*nx+i+1])+v*((1-u)*A[(j+1)*nx+i]+u*A[(j+1)*nx+i+1]);}
static f field(f x,f y){ f g=bil(&G[0][0],131,100,(x+1.3f)/.02f,(y-.66f)/.02f); f hh=0; f a=(x+1.26f)/.006f-.5f,b=(y-.78f)/.006f-.5f; if(a>0&&b>0&&a<hx-1&&b<hy-1) hh=bil(Hu,hx,hy,a,b); f t=.752f+hh*hs; return hh*hs>.002f&&t>g?t:g;}
static void con(int a,int b,f L,f al,f s){ f d[3]={P[a][0]-P[b][0],P[a][1]-P[b][1],P[a][2]-P[b][2]}; f l=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9f,W=w[a]+w[b]; if(W==0)return; if(l<L)al+=2.5f; f c=(l-L)/(W+al)/l*s; for(int k=0;k<3;k++){P[a][k]-=w[a]*c*d[k];P[b][k]+=w[b]*c*d[k];}}
/* 只在被压短时起作用的抗弯 */
static void bend(int a,int b,f L,f al){ f d[3]={P[a][0]-P[b][0],P[a][1]-P[b][1],P[a][2]-P[b][2]}; f l=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9f,W=w[a]+w[b]; if(W==0||l>=L)return; f c=(l-L)/(W+al)/l; for(int k=0;k<3;k++){P[a][k]-=w[a]*c*d[k];P[b][k]+=w[b]*c*d[k];}}
#define HS 65536
static int head[HS],nxt[N];
static inline unsigned hsh(int x,int y,int z){return ((unsigned)(x*73856093)^(unsigned)(y*19349663)^(unsigned)(z*83492791))&(HS-1);}
static void selfc(f D){ f inv=1/D; memset(head,-1,sizeof head); static int cx[N][3]; for(int i=0;i<N;i++){for(int k=0;k<3;k++)cx[i][k]=(int)floorf(P[i][k]*inv);unsigned q=hsh(cx[i][0],cx[i][1],cx[i][2]);nxt[i]=head[q];head[q]=i;}
 for(int a=0;a<N;a++) for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++) for(int b=head[hsh(cx[a][0]+x,cx[a][1]+y,cx[a][2]+z)];b>=0;b=nxt[b]){ if(b>=a)continue; if(cx[b][0]!=cx[a][0]+x||cx[b][1]!=cx[a][1]+y||cx[b][2]!=cx[a][2]+z)continue; int di=abs(a%NU-b%NU),dj=abs(a/NU-b/NU); if(di<=2&&dj<=2)continue;
  f d[3]; f l2=0; for(int k=0;k<3;k++){d[k]=P[a][k]-P[b][k];l2+=d[k]*d[k];} if(l2>=D*D||l2<1e-12f)continue; f W=w[a]+w[b]; if(W==0)continue; f l=sqrtf(l2),c=(D-l)/l/W*.7f; for(int k=0;k<3;k++){P[a][k]+=w[a]*c*d[k];P[b][k]-=w[b]*c*d[k];}
  /* 摩擦：相对切向位移打折 */ f r[3],rn=0; for(int k=0;k<3;k++){r[k]=(P[a][k]-Q[a][k])-(P[b][k]-Q[b][k]);rn+=r[k]*d[k]/l;} for(int k=0;k<3;k++){f tt=(r[k]-rn*d[k]/l)*.12f; P[a][k]-=w[a]/W*tt; P[b][k]+=w[b]/W*tt;} } }
static f ss(f a,f b,f x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
static f Eof(f t){ return .33f*ss(.10,1.55,t)+.36f*ss(1.35,3.00,t)+.31f*ss(2.75,4.30,t);}
static f Esp(f t){ return (Eof(t+.03f)-Eof(t-.03f))/.06f; }
int main(int ac,char**av){ FILE*fi=fopen("field.bin","rb"); int dd[2]; if(!fread(dd,4,2,fi))return 1; hy=dd[0];hx=dd[1]; Hu=malloc(4*hx*hy); if(!fread(Hu,4,hx*hy,fi)||!fread(G,4,13100,fi))return 1; fclose(fi);
 FILE*fo=fopen("out.bin","wb"); f E1=2.40f,E0=1.10f; unsigned sd=7;
 for(int j=0;j<NV;j++)for(int i=0;i<NU;i++){ int a=ID(i,j); f u=(i-(NU-1)/2.f)*h,au=fabsf(u); f y,up; if(j>=JF){y=E1-(j-JF)*h;up=.010f;}else{y=E1-(JF-j)*h;up=.026f;} f x,z; if(au<1.03f){x=u;z=.78f+up;}else{f q=au-1.03f; f R=.08f+up; f an=q/R; if(an>1.5708f){x=1.03f+R;z=.70f-(q-R*1.5708f);}else{x=1.03f+R*sinf(an);z=.70f+R*cosf(an);} if(u<0)x=-x;} sd=sd*1103515245+12345; f rn=((sd>>16)&1023)/1023.f-.5f; P[a][0]=x;P[a][1]=y;P[a][2]=z+rn*.002f; w[a]=1; Ve[a][0]=Ve[a][1]=Ve[a][2]=0; }
 int SUB=30; f dt=1/30.f/SUB; int F0=170+70, FR=265; f gu[2]={-.50f,.42f};
 static f tail[NU][3];
 for(int fr=-F0;fr<FR;fr++){ for(int sb=0;sb<SUB;sb++){ f t=fr+(f)(sb)/SUB; hs=ss(-F0,-F0+25,t);
   f gy[2],gz[2]; int grip=1; f tt=t/30; f gx3=1.0f,gy3=E1,gz3=.80f; int g3=(tt>4.85f&&tt<6.55f); { f q=ss(4.9f,6.35f,tt); gx3=1.0f-.30f*q; gy3=E1-.44f*q; gz3=.785f+.235f*ss(0,.30f,q)*(1-ss(.72f,1.0f,q))+.055f*q; }
   for(int g=0;g<2;g++){ if(t<-60){ f q=ss(-F0+30,-80,t); gy[g]=E1+(E0-E1)*q; gz[g]=.80f+.07f*ss(-F0+28,-F0+40,t)*(1-ss(-82,-62,t)); } else { f lag=g?0:.10f; f tq=tt-lag; gy[g]=E0+(E1+.012f-E0)*Eof(tq); f sp=Esp(tq); gz[g]=.80f+.055f*ss(.0f,.35f,sp)*(1-ss(3.9f,4.4f,tq))+.03f*ss(.02f,.3f,tq)*(1-ss(3.9f,4.4f,tq)); } }
   { f b=.150f*ss(1.42f,1.74f,gy[1])*(1-ss(2.14f,2.38f,gy[1])); gz[1]+=b; gz[0]+=.05f*ss(1.1f,1.25f,gy[0])*(1-ss(1.8f,2.0f,gy[0])); }
   if((t>=-60&&t<0.5f)||tt>4.55f) grip=0;
   for(int a=0;a<N;a++){ w[a]=1; if(a/NU==NV-1){ int i=a%NU; f u=fabsf((i-(NU-1)/2.f)*h); if(u<.93f)w[a]=0; }}
   if(grip) for(int g=0;g<2;g++) for(int j=JF-3;j<=JF+3;j++)for(int i=0;i<NU;i++){ f u=(i-(NU-1)/2.f)*h; if(fabsf(u-gu[g])<.09f) w[ID(i,j)]=0; }
   if(g3) for(int j=JF-3;j<=JF+3;j++)for(int i=0;i<NU;i++){ f u=(i-(NU-1)/2.f)*h; if(fabsf(u-1.0f)<.045f) w[ID(i,j)]=0; }
   for(int a=0;a<N;a++){ f dr=expf(-dt*1.6f); f v2=0; for(int k=0;k<3;k++){Ve[a][k]*=dr; v2+=Ve[a][k]*Ve[a][k];} if(v2>9){f s=3/sqrtf(v2);for(int k=0;k<3;k++)Ve[a][k]*=s;} memcpy(Q[a],P[a],12); if(w[a]>0){Ve[a][2]-=9.8f*dt; for(int k=0;k<3;k++)P[a][k]+=Ve[a][k]*dt;} }
   if(grip) for(int g=0;g<2;g++) for(int j=JF-3;j<=JF+3;j++)for(int i=0;i<NU;i++){ f u=(i-(NU-1)/2.f)*h; if(fabsf(u-gu[g])<.09f){ int a=ID(i,j); f an=(j-JF)*.5236f; /* 捏着的那一折 */ f ty=gy[g]+.010f*(cosf(an)-1)-fabsf(j-JF)*h*.75f, tz=gz[g]-.007f*sinf(an); f tx=u*(1-.02f*Eof(tt)); f T_[3]={tx,ty,tz}; for(int k=0;k<3;k++){f d=T_[k]-P[a][k]; f m=.0022f; d*=.15f; if(d>m)d=m; if(d<-m)d=-m; P[a][k]+=d;} } }
   if(g3){ f q=ss(4.9f,6.35f,tt), an=q*3.0f; /* 沿 (.56,.83) 的方向翻过来 */ f nx=.563f,ny=.826f; for(int j=JF-3;j<=JF+3;j++)for(int i=0;i<NU;i++){ f u=(i-(NU-1)/2.f)*h; if(fabsf(u-1.0f)<.045f){ int a=ID(i,j); f lx=u-1.0f, ly=-fabsf(j-JF)*h; f al=lx*nx+ly*ny, pe=-lx*ny+ly*nx; f T_[3]={gx3+al*cosf(an)*nx-pe*ny,gy3+al*cosf(an)*ny+pe*nx,gz3+al*sinf(an)+(j<JF?-.004f:.004f)*cosf(an)}; for(int k=0;k<3;k++){f d=T_[k]-P[a][k]; f m=.0022f; d*=.15f; if(d>m)d=m; if(d<-m)d=-m; P[a][k]+=d;} } } }
   int rev=sb&1;
   for(int jj=0;jj<NV;jj++){ int j=rev?NV-1-jj:jj; for(int i=0;i<NU;i++){ int a=ID(i,j); if(j+1<NV)con(a,ID(i,j+1),h,0,1); if(i+1<NU)con(a,a+1,h,0,1); if(i+1<NU&&j+1<NV){con(a,ID(i+1,j+1),h*1.41421f,6,1);con(a+1,ID(i,j+1),h*1.41421f,6,1);} } }
   for(int j=0;j<NV;j++)for(int i=0;i<NU;i++){ int a=ID(i,j); if(j+2<NV&&!(j<JF&&j+2>JF))bend(a,ID(i,j+2),2*h*.998f,2.5f); if(i+2<NU)bend(a,a+2,2*h*.998f,2.5f); if(j+4<NV&&!(j<JF&&j+4>JF))bend(a,ID(i,j+4),4*h*.985f,7); if(i+4<NU)bend(a,a+4,4*h*.985f,7); }
   selfc(.0105f);
   for(int a=0;a<N;a++){ if(w[a]==0&&a/NU!=NV-1)continue; f*p=P[a]; f th=.006f; f H=0; f ax=fabsf(p[0]); f pen=0,n[3]={0,0,1};
     if(ax<1.10f+th&&p[1]>.66f&&p[1]<2.95f){ /* 床：上面是高度场，两侧是立面 */
        f e=.012f; H=field(ax<1.03f?p[0]:(p[0]>0?1.03f:-1.03f),p[1])+th; if(ax<1.03f&&H-p[2]>1.106f-ax&&p[2]>.24f){pen=1.106f-ax;n[0]=p[0]>0?1:-1;n[1]=n[2]=0;} else if(ax<1.03f){ if(p[2]<H){ f gx=(field(p[0]+e,p[1])-field(p[0]-e,p[1]))/(2*e),gy_=(field(p[0],p[1]+e)-field(p[0],p[1]-e))/(2*e); if(gx>3)gx=3;if(gx<-3)gx=-3;if(gy_>3)gy_=3;if(gy_<-3)gy_=-3; f l=sqrtf(1+gx*gx+gy_*gy_); n[0]=-gx/l;n[1]=-gy_/l;n[2]=1/l; pen=(H-p[2])*n[2]; } }
        else { f top=field(p[0]>0?1.03f:-1.03f,p[1]); f R=.07f+th; f ccx=1.03f,ccz=top-.07f; f dx=ax-ccx,dz=p[2]-ccz; if(dz>0){ f l=sqrtf(dx*dx+dz*dz)+1e-9f; if(l<R){pen=R-l;n[0]=(p[0]>0?1:-1)*dx/l;n[1]=0;n[2]=dz/l;} } else if(dx<R&&p[2]>.24f){pen=R-dx;n[0]=p[0]>0?1:-1;n[1]=0;n[2]=0;} } }
     if(p[2]<.012f){pen=.012f-p[2];n[0]=n[1]=0;n[2]=1;}
     if(pen>0){ for(int k=0;k<3;k++)p[k]+=n[k]*pen; f r[3],rn=0; for(int k=0;k<3;k++){r[k]=p[k]-Q[a][k];rn+=r[k]*n[k];} f tl=0; for(int k=0;k<3;k++){r[k]-=rn*n[k];tl+=r[k]*r[k];} tl=sqrtf(tl)+1e-9f; f q=(.30f*pen+.00003f)/tl; if(q>1)q=1; for(int k=0;k<3;k++)p[k]-=r[k]*q; }
     for(int s=-1;s<=1;s+=2){ f dx=p[0]-s*1.07f,dy=p[1]-.74f; f l=sqrtf(dx*dx+dy*dy); if(l<.078f&&l>1e-6f){p[0]+=dx/l*(.078f-l);p[1]+=dy/l*(.078f-l);} } }
   for(int a=0;a<N;a++)for(int k=0;k<3;k++)Ve[a][k]=(P[a][k]-Q[a][k])/dt;
    { static f V2[N][3]; for(int j=0;j<NV;j++)for(int i=0;i<NU;i++){int a=ID(i,j);f m[3]={0,0,0};int c=0; if(i){for(int k=0;k<3;k++)m[k]+=Ve[a-1][k];c++;} if(i+1<NU){for(int k=0;k<3;k++)m[k]+=Ve[a+1][k];c++;} if(j){for(int k=0;k<3;k++)m[k]+=Ve[a-NU][k];c++;} if(j+1<NV){for(int k=0;k<3;k++)m[k]+=Ve[a+NU][k];c++;} for(int k=0;k<3;k++)V2[a][k]=.75f*Ve[a][k]+.25f*m[k]/c;} memcpy(Ve,V2,sizeof Ve);}
   if(fr<-65||fr>200||(fr>-60&&fr<-5)) for(int a=0;a<N;a++)for(int k=0;k<3;k++)Ve[a][k]*=.9985f;
  }
  if(fr>=0){fwrite(P,12,N,fo);} if((fr+F0)%20==0){ f mv=0,ms=0; for(int a=0;a<N;a++){f v=0;for(int k=0;k<3;k++)v+=Ve[a][k]*Ve[a][k]; if(v>mv)mv=v;} for(int j=JF;j+1<NV;j++){int a=ID(100,j),b=ID(100,j+1);f l=0;for(int k=0;k<3;k++)l+=(P[a][k]-P[b][k])*(P[a][k]-P[b][k]);ms+=sqrtf(l)/h;} printf("%d vmax %.2f 拉伸 %.3f y边 %.2f z %.2f\n",fr,sqrtf(mv),ms/(NV-1-JF),P[ID(160,JF)][1],P[ID(160,JF)][2]);fflush(stdout);} }
 fclose(fo); }
