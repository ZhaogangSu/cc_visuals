// XPBD cloth: a square cloth is lifted around a box, two pairs of corners are tied (reef knots), then it settles.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include <map>
#include <algorithm>
#include <cstring>
#include <cstdint>
using namespace std; typedef float F;
struct V{double x,y,z;}; V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} V operator*(V a,double s){return{a.x*s,a.y*s,a.z*s};} double len(V a){return sqrt(a.x*a.x+a.y*a.y+a.z*a.z);}
map<string,double> A; double P(const char*k,double d){auto i=A.find(k);return i==A.end()?d:i->second;}
int N,NN; double W,h; vector<F> X,Y,Z,Px,Py,Pz,Vx,Vy,Vz,sg; vector<F> rH,rV,rD1,rD2,crH,crV; vector<int> K,SI; // strand id, s index
double hx,hy,H,Rb; double bs=1; // box half sizes
static inline double ss(double a,double b,double x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
double rnd(){return rand()/(double)RAND_MAX;}
template<class Fn> inline void con(int a,int b,F rest,F al,bool only_c,Fn){ }
static inline void dc(F*__restrict x,F*__restrict y,F*__restrict z,int n,int off,const F*__restrict r,F k,F mul,int st,int stride,int mode){ // constraint i <-> i+off for i=st;i<n;i+=stride
if(stride>1){ static F ax[4096],ay[4096],az[4096],bx[4096],by[4096],bz[4096],rr[4096]; int m=0; for(int i=st;i<n;i+=stride,m++){ax[m]=x[i];ay[m]=y[i];az[m]=z[i];rr[m]=r[i]*mul;} m=0;for(int i=st;i<n;i+=stride,m++){bx[m]=x[i+off];by[m]=y[i+off];bz[m]=z[i+off];}
  for(int i=0;i<m;i++){F dx=bx[i]-ax[i],dy=by[i]-ay[i],dz=bz[i]-az[i];F l=sqrtf(dx*dx+dy*dy+dz*dz)+1e-9f;F c=l-rr[i];if(mode==1)c=c<0?c:0;F s=.5f*k*c/l;dx*=s;dy*=s;dz*=s;ax[i]+=dx;ay[i]+=dy;az[i]+=dz;bx[i]-=dx;by[i]-=dy;bz[i]-=dz;}
  m=0;for(int i=st;i<n;i+=stride,m++){x[i]=ax[m];y[i]=ay[m];z[i]=az[m];} m=0;for(int i=st;i<n;i+=stride,m++){x[i+off]=bx[m];y[i+off]=by[m];z[i+off]=bz[m];} return;}
#pragma GCC ivdep
 for(int i=st;i<n;i+=stride){F dx=x[i+off]-x[i],dy=y[i+off]-y[i],dz=z[i+off]-z[i];F l=sqrtf(dx*dx+dy*dy+dz*dz)+1e-9f;F L=r[i]*mul;F c=l-L; if(mode==1)c=c<0?c:0; F s=.5f*k*c/l; dx*=s;dy*=s;dz*=s; x[i]+=dx;y[i]+=dy;z[i]+=dz;x[i+off]-=dx;y[i+off]-=dy;z[i+off]-=dz;}
}
struct Path{vector<V> p;vector<double> u; void build(vector<V> c){ // catmull-rom centripetal-ish, resampled
  vector<V> q; int n=c.size(); for(int i=0;i+1<n;i++){V a=c[max(i-1,0)],b=c[i],d=c[i+1],e=c[min(i+2,n-1)];for(int t=0;t<20;t++){double s=t/20.;q.push_back((b*2+(d-a)*s+(a*2-b*5+d*4-e)*(s*s)+(b*3-a-d*3+e)*(s*s*s))*.5);}} q.push_back(c[n-1]);
  for(int it=0;it<30;it++){auto r=q;for(size_t i=1;i+1<q.size();i++)r[i]=(q[i-1]+q[i]*2+q[i+1])*.25;q=r;}
  p=q;u.assign(p.size(),0);for(size_t i=1;i<p.size();i++)u[i]=u[i-1]+len(p[i]-p[i-1]);}
 V at(double s,V*t=0){ if(s<=0){V d=(p[1]-p[0])*(1/len(p[1]-p[0]));if(t)*t=d;return p[0]+d*s;} size_t i=upper_bound(u.begin(),u.end(),s)-u.begin(); if(i>=u.size()){i=u.size()-1;} V d=(p[i]-p[i-1])*(1/(u[i]-u[i-1])); if(t)*t=d; return p[i-1]+d*(s-u[i-1]);}};
Path path[4]; 
void img(const char*fn){ // three orthographic shaded views
 const int S=460; vector<unsigned char> im(S*3*S,20); vector<F> zb(S*3*S,-1e9);
 double sc=S/.62; auto pr=[&](int v,int i,double&a,double&b,double&c){double x=X[i],y=Y[i],z=Z[i]; if(v==0){a=x;b=z-.17;c=-y;} else if(v==1){double X1=y,Y1=-x; double ca=.8,sa=.6; double xx=X1*ca+Y1*sa,yy=-X1*sa+Y1*ca; double ce=.87,se=.5; a=xx;b=(z-.17)*ce+yy*se;c=-yy*ce+(z)*se;} else{a=x;b=y;c=z;} a=S/2+a*sc;b=S/2-b*sc;};
 for(int v=0;v<3;v++)for(int j=0;j+1<N;j++)for(int i=0;i+1<N;i++){int q=j*N+i;int T[2][3]={{q,q+1,q+N+1},{q,q+N+1,q+N}};for(auto&t:T){double a[3],b[3],c[3];for(int k=0;k<3;k++)pr(v,t[k],a[k],b[k],c[k]);
  double ux=a[1]-a[0],uy=b[1]-b[0],uz=(c[1]-c[0])*sc,wx=a[2]-a[0],wy=b[2]-b[0],wz=(c[2]-c[0])*sc;double nx=uy*wz-uz*wy,ny=uz*wx-ux*wz,nz=ux*wy-uy*wx;double l=sqrt(nx*nx+ny*ny+nz*nz)+1e-12; if(nz<0){nx=-nx;ny=-ny;nz=-nz;} double sh=max(0.,(-.7*nx-.45*ny+.55*nz)/l)*.85+.12; bool back=(ux*wy-uy*wx)<0;
  int x0=max(0.,floor(min({a[0],a[1],a[2]}))),x1=min(S-1.,ceil(max({a[0],a[1],a[2]}))),y0=max(0.,floor(min({b[0],b[1],b[2]}))),y1=min(S-1.,ceil(max({b[0],b[1],b[2]}))); double ar=ux*wy-uy*wx; if(fabs(ar)<1e-9)continue;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double e1=((x-a[0])*wy-(y-b[0])*wx)/ar,e2=((y-b[0])*ux-(x-a[0])*uy)/ar;if(e1<-.02||e2<-.02||e1+e2>1.02)continue;double d=c[0]+e1*(c[1]-c[0])+e2*(c[2]-c[0]);int o=y*S*3+v*S+x;if(d>zb[o]){zb[o]=d;im[o]=(unsigned char)(255*min(1.,sh*(back?.7:1)));}}}}
 FILE*f=fopen(fn,"wb");fprintf(f,"P5 %d %d 255\n",S*3,S);fwrite(im.data(),1,im.size(),f);fclose(f);}
void dump(const char*fn){FILE*f=fopen(fn,"wb");int n=N;fwrite(&n,4,1,f);for(int i=0;i<NN;i++){F a[3]={X[i],Y[i],Z[i]};fwrite(a,4,3,f);}fclose(f);}
int main(int c,char**v){for(int i=1;i<c;i++){string s=v[i];auto e=s.find('=');if(e!=string::npos)A[s.substr(0,e)]=atof(s.c_str()+e+1);} string out=c>1&&!strchr(v[1],'=')?v[1]:"out/a";
 W=P("W",1.10);N=(int)P("N",367);N|=1;NN=N*N;h=W/(N-1);hx=P("hx",.13);hy=P("hy",.10);H=P("H",.20);Rb=P("Rb",.006);srand(7);
 double D=W/sqrt(2.),dt=1/P("hz",1500),dself=P("d",.75)*h,din=P("din",.36)*h,tb=P("tb",.0009); double dsi=h/sqrt(2.);
 X.resize(NN);Y=Z=Px=Py=Pz=Vx=Vy=Vz=sg=X;rH=rV=rD1=rD2=crH=crV=X;K.assign(NN,-1);SI.assign(NN,0); int smax=(int)(P("smax",.56)/dsi);
 // strands: 0:-x corner(0,0) 1:+x corner(N-1,N-1) 2:-y 3:+y
 for(int j=0;j<N;j++)for(int i=0;i<N;i++){int q=j*N+i;double a=(i+j-(N-1))*dsi,b=(j-i)*dsi; double jig=P("jig",.05); a+=0;double r=jig;X[q]=a*cos(r)-b*sin(r);Y[q]=a*sin(r)+b*cos(r);Z[q]=.001+.0008*rnd()+.0015*sin(a*31+1)*sin(b*27);
  int s0=i+j,s1=2*(N-1)-s0,s2=(N-1-j)+i,s3=2*(N-1)-s2; int m=min({s0,s1,s2,s3}); if(m<=smax){K[q]=m==s0?0:m==s1?1:m==s2?3:2;SI[q]=m;} 
  crH[q]=crV[q]=1; }
 // pressed creases of the drawer (4x4 folding): bend rest shorter across the lines
 for(int k=1;k<4;k++){int l=(N-1)*k/4; for(int t=0;t<N;t++){crH[t*N+l-1]=P("crease",.80);crV[(l-1)*N+t]=P("crease",.80);if(k==2)continue;}}
 Px=X;Py=Y;Pz=Z;
 double r=P("r",.0120); double uin[4],uex[4]; auto mk=[&](int pair,double zc){ double ex=pair?0:1,ey=pair?1:0,nx=-ey,ny=ex; double hb=(pair?hy:hx)*bs+.002,top=H*bs+.004; double q=P("q",1.08)*r, aa=P("aa",2.7)*r; int turns=pair?2:(int)P("k1",1);
  for(int side=0;side<2;side++){double g=side?1:-1; vector<V> c; auto G=[&](double x,double z){c.push_back({ex*x,ey*x,z});}; auto T=[&](double x,double v,double n){double w=P("kr",.16),xx=ex*x+nx*n,yy=ey*x+ny*n; c.push_back({xx*cos(w)-yy*sin(w)+P("ox",.006),xx*sin(w)+yy*cos(w)-P("oy",.004),zc+v+(side?.004:0)*fabs(x)/.1});};
   G(g*hb,0);G(g*hb,top*.33);G(g*hb,top*.66);G(g*hb*.99,top*.97);G(g*(hb*.88),top+.010); if(pair)G(g*(hb*.60),top+(zc-top)*.35);
   T(g*(aa+2.4*r),-1.5*r,0); int i0=c.size(); 
   double x0=g*aa,x1=-g*aa; double hand=pair?-1:1; double st=P("st",2.2)*r; for(int k=0;k<turns;k++){ // helix of 540 degrees around the other strand
     for(int m=0;m<=12;m++){double f=m/12.,th=-M_PI/2+hand*(k%2?-1:1)*3*M_PI*f; if(k&&m==0)continue; if(k+1<turns&&m==12)continue; T(x0+(x1-x0)*f,k*st+q*sin(th),q*cos(th)*1.05);} swap(x0,x1); if(k+1<turns){T(-x1*-1.0*1.0+0*x0,0,0);c.pop_back(); T((x0>0?1:-1)*(aa+1.5*r),k*st+st*.5,0);} }
   double o=x0>0?1:-1; double vt=(turns-1)*st+q; T(o*(aa+3*r),vt+.7*r,0);T(o*(aa+.09),vt+P(pair?"e2":"e1",pair?.035:.02),0);T(o*(aa+.20),vt+P(pair?"f2":"f1",pair?.06:.02),0);T(o*(aa+.35),vt+.06,0);
   Path&p=path[pair*2+side];p.build(c); int per=20; uin[pair*2+side]=p.u[i0*per]; uex[pair*2+side]=p.u[(c.size()-4)*per]; }};
 bs=P("bs0",.965); double sl=P("sl",.018); double SG[2]={P("s1",.86),P("s2",1.15)}; double t=0,Tend=P("T",11.5); double sigw0=P("sw0",.34),sigw1=P("sw1",.42);
 double sigT[2]={1,1}; vector<vector<V>> C(4,vector<V>(smax+1)); vector<vector<double>> U(4,vector<double>(smax+1));
 vector<int> pi,pj; int step=0; double tl=P("tl",.8),t1=1.1,t1e=2.1,t2=2.1,t2e=3.2,tr=3.8,t2f=tr,t3=tr+P("grow",.9),t4=t3; double t1t=t1e,t2t=t2e,t1f=tr; mk(0,H*bs+P("dz1",.024)); mk(1,H*bs+P("dz2",.062)); double se[4]={0,0,0,0},si[4]={0,0,0,0}; Tend=t4+P("relax",2.6);
 printf("path len %.3f %.3f  phases %.2f %.2f %.2f %.2f %.2f %.2f %.2f end %.2f N %d h %.4f\n",path[0].u.back(),path[1].u.back(),t1,t1t,t1f,t2t,t2f,t3,t4,Tend,N,h);
 auto rest=[&](){for(int q=0;q<NN;q++){double s=1;if(K[q]>=0){double w=1-ss(sigw0,sigw1,SI[q]*dsi);s=1+(sigT[K[q]>>1]-1)*w;}sg[q]=s;double e=h*sqrt((s*s+1)/2);rH[q]=rV[q]=e;bool x=K[q]>=0&&K[q]<2;rD1[q]=sqrt(2.)*h*(x?s:1);rD2[q]=sqrt(2.)*h*(x?1:s);if(K[q]<0)rD1[q]=rD2[q]=sqrt(2.)*h;}};
 rest(); double next=0; int fr=0; vector<F> rb2H(NN),rb2V(NN); double kb=P("kb",.05),ksh=P("ksh",.35); vector<int> head,nxt; bool tipfree=false; double muS=.1;
 string ldp=out; double stretchmax=0;
 string ld;for(int i=2;i<c;i++)if(!strncmp(v[i],"load=",5))ld=v[i]+5; if(ld.size()){FILE*f=fopen(ld.c_str(),"rb");int n;if(!f||fread(&n,4,1,f)!=1||n!=N){printf("bad load %d\n",n);return 1;}for(int i=0;i<NN;i++){F a[3];if(fread(a,4,3,f)!=3)return 1;X[i]=a[0];Y[i]=a[1];Z[i]=a[2];}fclose(f);t=P("t0",tr);sigT[0]=SG[0];sigT[1]=SG[1];rest();for(int k=0;k<4;k++){int pr=k>>1;double hb=(pr?hy:hx)*bs;int s0=(int)((D-hb)/dsi);double uu=0;se[k]=0;for(int s=s0-1;s>=0;s--){double w=1-ss(sigw0,sigw1,s*dsi);uu+=dsi*(1+(SG[pr]-1)*w);if(s<=smax){if(uu-sl>uex[k])se[k]=max(se[k],s*dsi);}if(uu-sl>uin[k])si[k]=max(si[k],s*dsi);}}next=t;}
 bool rel=false;
 while(t<Tend){ step++; t+=dt; if(!rel&&t>tr&&!ld.size()){rel=true;dump((out+"_rel.bin").c_str());}
  // schedule
  double shr=ss(tr,t3+.3,t); double s1=1+(SG[0]-1)*ss(.1,1.0,t)+(P("s1e",SG[0])-SG[0])*shr,s2=1+(SG[1]-1)*ss(.1,1.0,t)+(P("s2e",SG[1])-SG[1])*shr; if(step%8==0&&(fabs(s1-sigT[0])+fabs(s2-sigT[1])>1e-6)){sigT[0]=s1;sigT[1]=s2;rest();}
  bs=P("bs0",.965)+(P("bs1",1)-P("bs0",.965))*ss(tr+.1,t3,t);
  muS=t<t2f?P("mu0",.06):P("mu1",.5);
  F gz=t<tr?9.8f:(F)P("g2",9.8);
  F vm=t<t2e?3.f:P("vmax",.8); F damp=1-dt*P("damp",3.);
  for(int q=0;q<NN;q++){F l=sqrtf(Vx[q]*Vx[q]+Vy[q]*Vy[q]+Vz[q]*Vz[q]);F f=damp*(l>vm?vm/l:1);Vx[q]*=f;Vy[q]*=f;Vz[q]=Vz[q]*f-gz*dt;Px[q]=X[q];Py[q]=Y[q];Pz[q]=Z[q];X[q]+=Vx[q]*dt;Y[q]+=Vy[q]*dt;Z[q]+=Vz[q]*dt;}
  // strands: centres
  for(int k=0;k<4;k++){int pr=k>>1;double ta=pr?t2:t1,te=pr?t2e:t1e; double hb=(pr?hy:hx)*bs; double sw=sigT[pr]; bool guided=t<tr;
   static vector<V> M;static vector<int> cnt; M.assign(smax+1,V{0,0,0});cnt.assign(smax+1,0);
   auto each=[&](auto fn){for(int s=0;s<=smax;s++)for(int i=0;i<=s;i++){int j=s-i;int I,J;if(k==0){I=i;J=j;}else if(k==1){I=N-1-i;J=N-1-j;}else if(k==3){I=i;J=N-1-j;}else{I=N-1-i;J=j;} if(K[J*N+I]==k)fn(J*N+I,s);}};
   double sx=k==0?-1:k==1?1:0,sy=k==2?-1:k==3?1:0; if(t>t3+.4)continue;
   if(guided){ int s0=(int)((D-hb)/dsi); double uu=0; vector<double> u(s0+1,0); for(int s=s0-1;s>=0;s--){double w=1-ss(sigw0,sigw1,s*dsi);uu+=dsi*(1+(sw-1)*w);u[s]=uu;}
     double an=ss(0,tl,t)*M_PI/2,w=ss(ta,te,t); se[k]=0;for(int s=0;s<=s0;s++){if(u[s]-sl>uex[k])se[k]=s*dsi;if(u[s]-sl>uin[k])si[k]=s*dsi;}
     for(int s=0;s<=smax&&s<=s0;s++){double us=u[s]-sl*ss(.2,1.,t); V p={sx*(hb+.002+cos(an)*us),sy*(hb+.002+cos(an)*us),.002+sin(an)*us}; if(w>0){V b=path[k].at(us); if(pr)b.z-=P("low",.0)*ss(t2e+.1,tr,t)*ss(.2,.27,b.z);p=p*(1-w)+b*w;} C[k][s]=p;}
     if(step==(int)(2.0/dt))printf("strand %d arc %.3f knot %.3f..%.3f  s ear %.3f in %.3f\n",k,uu,uin[k],uex[k],se[k],si[k]);
   } else { each([&](int q,int s){M[s]=M[s]+V{X[q],Y[q],Z[q]};cnt[s]++;}); vector<V> m(smax+1);for(int s=0;s<=smax;s++)m[s]=M[s]*(1./cnt[s]); 
     for(int s=0;s<=smax;s++){V a{0,0,0};int n=0;for(int e=-2;e<=2;e++)if(s+e>=0&&s+e<=smax){a=a+m[s+e];n++;}C[k][s]=a*(1./n);}
     if(t<t3+.2){int tip=(int)(se[k]*.5/dsi);double st=len(m[tip]-m[tip+(int)(.03/dsi)])/((int)(.03/dsi)*dsi*sw);if(st<1.01){V d{sx,sy,P("up",.3)};d=d*(P("pull",.05)*dt);each([&](int q,int s){if(s<=tip+3&&s>=tip-3){ /* tail of strand k leaves on the far side when the number of half knots is odd */ double o=(pr==0&&((int)P("k1",1)%2))?-1:1; X[q]+=o*d.x;Y[q]+=o*d.y;Z[q]+=d.z;}});}}
   }
   if(!guided&&t<Tend-.5){V a{0,0,0};int n=0;for(int s=(int)(se[k]/dsi);s<=(int)((si[k]-.05)/dsi)&&s<=smax;s++){a=a+M[s];n+=cnt[s];}a=a*(1./max(n,1));F gx=(P("ox",.006)-a.x)*.02,gy=(-P("oy",.004)-a.y)*.02;each([&](int q,int s){double sm=s*dsi;if(sm>se[k]*.6&&sm<si[k]-.02){X[q]+=gx;Y[q]+=gy;}});}
   static vector<V> TG; TG.assign(smax+1,V{0,0,1}); for(int s=1;s<smax;s++){V d=C[k][s-1]-C[k][s+1];double l=len(d);if(l>1e-9)TG[s]=d*(1/l);} TG[0]=TG[1];TG[smax]=TG[smax-1];
   double sq=(1-ss(t3-.1,t3+.4,t))*ss(.1,1.,t); if(sq>0){ double kk=.3*sq; int s0=(int)((D-hb-H*bs*.72)/dsi); double rel=ss(tr,t3,t);
     each([&](int q,int s){double sm=s*dsi; if(s>s0)return; if(!guided&&(sm<se[k]||sm>si[k]))return; double R=r*(1+.1*rel); if(sm<se[k])R+=(se[k]-sm)*P("ear",.95); if(sm>si[k])R+=(sm-si[k])*P("fan",.62); if(guided&&t<ta)R+=(1-ss(.2,1.1,t))*(sm+.01);
       V o=C[k][s],T=TG[s];F dx=X[q]-o.x,dy=Y[q]-o.y,dz=Z[q]-o.z;F ta1=dx*T.x+dy*T.y+dz*T.z;dx-=ta1*T.x;dy-=ta1*T.y;dz-=ta1*T.z;F l=sqrtf(dx*dx+dy*dy+dz*dz);if(l>R){F f=kk*(l-R)/l;X[q]-=dx*f;Y[q]-=dy*f;Z[q]-=dz*f;}
       F La=sm<se[k]?.008:.012+ss(si[k]-.06,si[k]+.04,sm)*P("la",.02); if(fabsf(ta1)>La){F f=kk*(ta1-(ta1>0?La:-La));X[q]-=T.x*f;Y[q]-=T.y*f;Z[q]-=T.z*f;}}); }
  }
  // elastic
  for(int it=0;it<(int)P("it",1);it++){
   for(int cc=0;cc<2;cc++)for(int j=0;j<N;j++){int o=j*N;dc(&X[o],&Y[o],&Z[o],N-1,1,&rH[o],1.f,1.f,cc,2,0);}
   if(step&1)for(int j=0;j<N-1;j++){int o=j*N;dc(&X[o],&Y[o],&Z[o],N,N,&rV[o],1.f,1.f,0,1,0);} else for(int j=N-2;j>=0;j--){int o=j*N;dc(&X[o],&Y[o],&Z[o],N,N,&rV[o],1.f,1.f,0,1,0);}
   for(int j=0;j<N-1;j++){int o=j*N;dc(&X[o],&Y[o],&Z[o],N-1,N+1,&rD1[o],ksh,1.f,0,1,0);dc(&X[o+1],&Y[o+1],&Z[o+1],N-1,N-1,&rD2[o],ksh,1.f,0,1,0);}
   if(step%2==0){for(int cc=0;cc<4;cc++)for(int j=0;j<N;j++){int o=j*N;
      for(int i=cc;i<N-2;i+=4){int q=o+i;rb2H[q]=2*rH[q]*crH[q];} dc(&X[o],&Y[o],&Z[o],N-2,2,&rb2H[o],kb,.999f,cc,4,1);}
    for(int j=0;j<N-2;j++){int o=j*N;for(int i=0;i<N;i++)rb2V[o+i]=2*rV[o+i]*crV[o+i];dc(&X[o],&Y[o],&Z[o],N,2*N,&rb2V[o],kb,.999f,0,1,1);}
    // wider bend
    static vector<F> r5(NN);double kb5=P("kb5",.02);if(kb5>0){for(int cc=0;cc<10;cc++)for(int j=0;j<N;j++){int o=j*N;for(int i=cc;i<N-5;i+=10)r5[o+i]=5*rH[o+i];dc(&X[o],&Y[o],&Z[o],N-5,5,&r5[o],kb5,.985f,cc,10,1);} for(int j=0;j<N-5;j++){int o=j*N;for(int i=0;i<N;i++)r5[o+i]=5*rV[o+i];dc(&X[o],&Y[o],&Z[o],N,5*N,&r5[o],kb5,.985f,0,1,1);}}
   }
  }
  // self collision
  double dm=max(dself,din)*1.0+.0012; if(step%(int)P("nb",8)==1){ pi.clear();pj.clear(); float cs=dm; const int HS=1<<19; static vector<int> st,cell,ord; static vector<short> ix,iy,iz; static vector<F> sx,sy,sz; st.assign(HS+1,0);cell.resize(NN);ord.resize(NN);ix.resize(NN);iy.resize(NN);iz.resize(NN);sx.resize(NN);sy.resize(NN);sz.resize(NN);
    auto hs=[&](int a,int b,int c)->int{return (a+1024+(b+1024)*367+(c+64)*367*331)&(HS-1);}; // neighbours along x stay neighbours in memory
    vector<short> tx(NN),ty(NN),tz(NN); for(int q=0;q<NN;q++){tx[q]=(short)floorf(X[q]/cs);ty[q]=(short)floorf(Y[q]/cs);tz[q]=(short)floorf(Z[q]/cs);cell[q]=hs(tx[q],ty[q],tz[q]);st[cell[q]+1]++;}
    for(int i=0;i<HS;i++)st[i+1]+=st[i]; {vector<int> at(st.begin(),st.end()-1);for(int q=0;q<NN;q++){int p=at[cell[q]]++;ord[p]=q;ix[p]=tx[q];iy[p]=ty[q];iz[p]=tz[q];sx[p]=X[q];sy[p]=Y[q];sz[p]=Z[q];}}
    F d2=dm*dm; static const int nbh[13][3]={{1,0,0},{-1,1,0},{0,1,0},{1,1,0},{-1,-1,1},{0,-1,1},{1,-1,1},{-1,0,1},{0,0,1},{1,0,1},{-1,1,1},{0,1,1},{1,1,1}};
    int zA[4],zB[4];for(int k=0;k<4;k++){zA[k]=(int)((se[k]-.01)/dsi);zB[k]=(int)((si[k]+.03)/dsi);} F d2b=(din+.0012)*(din+.0012); auto test=[&](int p,int r){F dx=sx[r]-sx[p],dy=sy[r]-sy[p],dz=sz[r]-sz[p];F dd=dx*dx+dy*dy+dz*dz;if(dd>d2)return;int q=ord[p],o=ord[r];if(dd>d2b&&K[q]>=0&&K[q]==K[o]&&(t<tr||(SI[q]>zA[K[q]]&&SI[q]<zB[K[q]]&&SI[o]>zA[K[q]]&&SI[o]<zB[K[q]])))return;if(abs(o%N-q%N)<=2&&abs(o/N-q/N)<=2)return; if(K[q]>=0&&K[o]>=0&&K[q]!=K[o]&&(t<t1t||(t<t2t&&(K[q]>1||K[o]>1))))return;pi.push_back(q);pj.push_back(o);};
    for(int p=0;p<NN;p++){int cc=hs(ix[p],iy[p],iz[p]);for(int r=p+1;r<st[cc+1];r++)if(ix[r]==ix[p]&&iy[r]==iy[p]&&iz[r]==iz[p])test(p,r); for(auto&n:nbh){int a=ix[p]+n[0],b=iy[p]+n[1],e=iz[p]+n[2],h2=hs(a,b,e);for(int r=st[h2];r<st[h2+1];r++)if(ix[r]==a&&iy[r]==b&&iz[r]==e)test(p,r);}} }
  size_t np=pi.size(); F di=din; int sA[4],sB[4];for(int k=0;k<4;k++){sA[k]=(int)((se[k]-.01)/dsi);sB[k]=(int)((si[k]+.03)/dsi);} F dram=dself*(t<t2t?.0+ss(t1t,t1t+.4,t):1)*1.f; F dram2=dself*ss(t2t,t2t+.45,t);
  for(size_t e=0;e<np;e++){int a=pi[e],b=pj[e];F dd=dself; if(K[a]>=0&&K[b]>=0){if(K[a]==K[b]){if(t<tr||(SI[a]>sA[K[a]]&&SI[a]<sB[K[a]]&&SI[b]>sA[K[b]]&&SI[b]<sB[K[b]]))dd=di;}else dd=(K[a]>1||K[b]>1)?dram2:dram;}F dx=X[b]-X[a],dy=Y[b]-Y[a],dz=Z[b]-Z[a];F l2=dx*dx+dy*dy+dz*dz;if(l2>=dd*dd||l2<1e-14f)continue;F l=sqrtf(l2);F pen=dd-l;F s=.5f*pen/l*.8f;F nx=dx/l,ny=dy/l,nz=dz/l;
     F rx=(X[b]-Px[b])-(X[a]-Px[a]),ry=(Y[b]-Py[b])-(Y[a]-Py[a]),rz=(Z[b]-Pz[b])-(Z[a]-Pz[a]);F rn=rx*nx+ry*ny+rz*nz;rx-=rn*nx;ry-=rn*ny;rz-=rn*nz;F rl=sqrtf(rx*rx+ry*ry+rz*rz)+1e-12f;F fm=min(1.f,(F)muS*pen/rl)*.5f;
     X[a]+=-dx*s+rx*fm;Y[a]+=-dy*s+ry*fm;Z[a]+=-dz*s+rz*fm;X[b]+=dx*s-rx*fm;Y[b]+=dy*s-ry*fm;Z[b]+=dz*s-rz*fm;}
  // box + ground
  bool belt=P("belt",0)>0;F bg=P("bgap",.006)+.07*(1-ss(P("t0",0)+.05,P("t0",0)+1.1,t));
  F bx=hx*bs-Rb,by=hy*bs-Rb,bz=H*bs*.5-Rb,cz=H*bs*.5+.001; F off=Rb+tb; F mu=t<t2f?P("mug",.06):t<t3+P("tfr",.8)?P("mur",.35):.35; for(int q=0;q<NN;q++){ F x=X[q],y=Y[q],z=Z[q]-cz; F ax=fabsf(x)-bx,ay=fabsf(y)-by,az=fabsf(z)-bz; F nx=0,ny=0,nz=0,pen=0; if(ax<off&&ay<off&&az<off){ F ox=max(ax,0.f),oy=max(ay,0.f),oz=max(az,0.f);F l=sqrtf(ox*ox+oy*oy+oz*oz); if(l>1e-7f){pen=off-l;nx=ox/l*(x<0?-1:1);ny=oy/l*(y<0?-1:1);nz=oz/l*(z<0?-1:1);}else{if(ax>ay&&ax>az){pen=off-ax;nx=x<0?-1:1;}else if(ay>az){pen=off-ay;ny=y<0?-1:1;}else{pen=off-az;nz=z<0?-1:1;}}
      if(pen>0){X[q]+=nx*pen;Y[q]+=ny*pen;Z[q]+=nz*pen;F rx=X[q]-Px[q],ry=Y[q]-Py[q],rz=Z[q]-Pz[q];F rn=rx*nx+ry*ny+rz*nz;rx-=rn*nx;ry-=rn*ny;rz-=rn*nz;F rl=sqrtf(rx*rx+ry*ry+rz*rz)+1e-12f;F f=min(1.f,mu*pen/rl);X[q]-=rx*f;Y[q]-=ry*f;Z[q]-=rz*f;}}
     if(belt){F zb=.098f-.33f*max(Y[q]+(F)hy,0.f),dz=fabsf(Z[q]-zb);if(dz<.0265f&&Y[q]<hy+.03f){F ox=max(fabsf(X[q])-((F)hx-.02f),0.f),oy=max(fabsf(Y[q])-((F)hy-.02f),0.f);F l=sqrtf(ox*ox+oy*oy);if(Y[q]>hy-.02f){oy=0;l=ox;}F g=.02f+bg+max(0.f,(dz-.0205f)/.006f)*.006f;if(l>g){F f=(l-g)/l*.6f;X[q]-=copysignf(ox*f,X[q]);Y[q]-=copysignf(oy*f,Y[q]);F rx=X[q]-Px[q],rz=Z[q]-Pz[q];X[q]-=rx*.05f;Z[q]-=rz*.1f;}}}
     if(Z[q]<.0004f){F pen=.0004f-Z[q];Z[q]=.0004f;F rx=X[q]-Px[q],ry=Y[q]-Py[q];F rl=sqrtf(rx*rx+ry*ry)+1e-12f;F f=min(1.f,.3f*pen/rl);X[q]-=rx*f;Y[q]-=ry*f;}}
  F id=1/dt; for(int q=0;q<NN;q++){Vx[q]=(X[q]-Px[q])*id;Vy[q]=(Y[q]-Py[q])*id;Vz[q]=(Z[q]-Pz[q])*id;}
  if(t>=next){next+=P("every",.5);char b[300];snprintf(b,300,"%s_%03d.pgm",out.c_str(),fr++);img(b);double sm=0,sa=0;for(int j=0;j<N;j++)for(int i=0;i+1<N;i++){int q=j*N+i;double l=sqrt(pow(X[q+1]-X[q],2)+pow(Y[q+1]-Y[q],2)+pow(Z[q+1]-Z[q],2))/rH[q];sa+=l;sm=max(sm,l);}double ke=0;for(int q=0;q<NN;q++)ke+=Vx[q]*Vx[q]+Vy[q]*Vy[q]+Vz[q]*Vz[q];
    printf("t %.2f stretch mean %.3f max %.2f pairs %zu vrms %.3f sig %.2f %.2f nan %d\n",t,sa/(N*(N-1)),sm,np,sqrt(ke/NN),sigT[0],sigT[1],(int)std::isnan(X[0]));fflush(stdout);}
 }
 dump((out+".bin").c_str());img((out+"_end.pgm").c_str());}
