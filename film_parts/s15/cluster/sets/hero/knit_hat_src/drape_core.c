#include <math.h>
#include <string.h>
static double gz(double x,double y){return 2.6*sin(x*.071+1)*cos(y*.083)+1.6*sin(x*.13-y*.11+2)+1.0*sin(x*.05+y*.19);}
/* one substep. n particles; nc constraints ci,cj,L,c,mode; nk contact pairs; pin targets by weight pw */
void sub(int n,double*P,double*V,int nc,int*ci,int*cj,double*L,double*c,int*mode,int nt,int*ti,int*tj,double tl,int nk,int*ki,int*kj,double Hc,
 double dt,double drag,double mu,double muc,const double*acc,const double*pt,const double*pw,int its,double damp,double*Q){
 double e0=exp(-drag*dt);
 for(int i=0;i<n;i++)for(int k=0;k<3;k++){V[3*i+k]=(V[3*i+k]+(acc[3*i+k]+(k==2?-9810.:0))*dt)*e0;Q[3*i+k]=P[3*i+k]+V[3*i+k]*dt;if(pw[i]>0)Q[3*i+k]+=(pt[3*i+k]-Q[3*i+k])*pw[i];}
 for(int it=0;it<its;it++){
  for(int q0=0;q0<nc;q0++){int q=(it&1)?nc-1-q0:q0;double*a=Q+3*ci[q],*b=Q+3*cj[q];double d0=a[0]-b[0],d1=a[1]-b[1],d2=a[2]-b[2];double l=sqrt(d0*d0+d1*d1+d2*d2)+1e-9,e=l-L[q];if(mode[q]&&e>0)continue;
   double k=e/l/(2+c[q]/(dt*dt));d0*=k;d1*=k;d2*=k;a[0]-=d0;a[1]-=d1;a[2]-=d2;b[0]+=d0;b[1]+=d1;b[2]+=d2;}
  for(int q=0;q<nt;q++){double*a=Q+3*ti[q],*b=Q+3*tj[q];double d0=a[0]-b[0],d1=a[1]-b[1],d2=a[2]-b[2];double l=sqrt(d0*d0+d1*d1+d2*d2)+1e-9;if(l<tl)continue;double k=(l-tl)/l*.15;d0*=k;d1*=k;d2*=k;a[0]-=d0;a[1]-=d1;a[2]-=d2;b[0]+=d0;b[1]+=d1;b[2]+=d2;}
  for(int q=0;q<nk;q++){double*a=Q+3*ki[q],*b=Q+3*kj[q];double d0=a[0]-b[0],d1=a[1]-b[1],d2=a[2]-b[2];double l2=d0*d0+d1*d1+d2*d2;if(l2>=Hc*Hc)continue;double l=sqrt(l2)+1e-9,k=(Hc-l)/l*.30;d0*=k;d1*=k;d2*=k;a[0]+=d0;a[1]+=d1;a[2]+=d2;b[0]-=d0;b[1]-=d1;b[2]-=d2;
   double*pa=P+3*ki[q],*pb=P+3*kj[q];for(int k2=0;k2<3;k2++){double r=((a[k2]-pa[k2])-(b[k2]-pb[k2]))*muc;a[k2]-=r;b[k2]+=r;}}
  for(int i=0;i<n;i++){double*a=Q+3*i;double p=gz(a[0],a[1])+2.2-a[2];if(p>0){a[2]+=p;a[0]-=(a[0]-P[3*i])*mu;a[1]-=(a[1]-P[3*i+1])*mu;}}
 }
 for(int i=0;i<n;i++){double s=0;for(int k=0;k<3;k++){V[3*i+k]=(Q[3*i+k]-P[3*i+k])/dt*damp;s+=V[3*i+k]*V[3*i+k];}s=sqrt(s);if(s>1200)for(int k=0;k<3;k++)V[3*i+k]*=1200/s;}
 memcpy(P,Q,sizeof(double)*3*n);
}
