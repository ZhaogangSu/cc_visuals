// 面巾纸揉捏解算（XPBD，单位毫米，步长 1）。20 厘米见方的一张纸，1 毫米一格，真的捏成团：
// 不可伸长（皱纹方向可拉一点）＋带塑性和软化的弯曲（折过的地方留痕、变软）＋自碰撞和摩擦；松手后分成两层薄纸再落地。
// 编译 g++ -O3 -march=native -ffast-math -o sim tissues_sim.cpp ；运行 ./sim 1|2|3|4 out.bin   （4＝盒口撕剩的一角）
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <algorithm>
#include <functional>
using namespace std; typedef float F;
struct V{F x,y,z; V(F a=0,F b=0,F c=0):x(a),y(b),z(c){} V operator+(V o)const{return V(x+o.x,y+o.y,z+o.z);} V operator-(V o)const{return V(x-o.x,y-o.y,z-o.z);} V operator*(F s)const{return V(x*s,y*s,z*s);} void operator+=(V o){x+=o.x;y+=o.y;z+=o.z;} void operator-=(V o){x-=o.x;y-=o.y;z-=o.z;}};
inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} inline V cr(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} inline F len(V a){return sqrtf(dot(a,a));} inline V nrm(V a){return a*(1/max(len(a),1e-9f));}
unsigned rs=1; F rnd(){rs=rs*1664525u+1013904223u;return (rs>>8)/16777216.f;}
F hsh(int x,int y,int s){unsigned h=x*374761393u+y*668265263u+s*2246822519u;h=(h^(h>>13))*1274126177u;h^=h>>16;return (h&0xffffff)/16777216.f;}
F noise(F x,F y,int s){int i=floorf(x),j=floorf(y);F a=x-i,b=y-j;a=a*a*(3-2*a);b=b*b*(3-2*b);return (hsh(i,j,s)*(1-a)+hsh(i+1,j,s)*a)*(1-b)+(hsh(i,j+1,s)*(1-a)+hsh(i+1,j+1,s)*a)*b;}
F fbm(F x,F y,int s){return (noise(x,y,s)-.5f)+.5f*(noise(x*2.1f,y*2.1f,s+1)-.5f)+.25f*(noise(x*4.3f,y*4.3f,s+2)-.5f);}
int NX=200,NY=200,W,H,M,P=1; F h=1,T=.85f;
vector<V> x,p,v,n; vector<F> k0[4],dm[4],stiff,yld,gap,wfix; vector<int> pa,pb; vector<V> xl;
F aB=14,yB=.20f,damp=.975f,g=0,muS=.35f,muF=.6f,creep=0; F zf=-1e9;
int DI[4]={1,0,1,1},DJ[4]={0,1,1,-1};
inline int id(int i,int j,int q=0){return q*M+j*W+i;}
void normals(){for(int q=0;q<P;q++)for(int j=0;j<H;j++)for(int i=0;i<W;i++){V a=x[id(min(i+1,W-1),j,q)]-x[id(max(i-1,0),j,q)],b=x[id(i,min(j+1,H-1),q)]-x[id(i,max(j-1,0),q)];n[id(i,j,q)]=nrm(cr(a,b));}}
void pairs(){ // 邻居表
  const F mg=.55f,c=T+mg; V a(1e9,1e9,1e9),b(-1e9,-1e9,-1e9); int m=x.size(); for(auto&q:x){a.x=min(a.x,q.x);a.y=min(a.y,q.y);a.z=min(a.z,q.z);b.x=max(b.x,q.x);b.y=max(b.y,q.y);b.z=max(b.z,q.z);}
  int gx=(b.x-a.x)/c+3,gy=(b.y-a.y)/c+3,gz=(b.z-a.z)/c+3; static vector<int> st,ix,ce; st.assign((size_t)gx*gy*gz+1,0);ix.resize(m);ce.resize(m);
  for(int i=0;i<m;i++){int X=(x[i].x-a.x)/c+1,Y=(x[i].y-a.y)/c+1,Z=(x[i].z-a.z)/c+1;ce[i]=(Z*gy+Y)*gx+X;st[ce[i]+1]++;}
  for(size_t i=1;i<st.size();i++)st[i]+=st[i-1]; {vector<int> t(st.begin(),st.end()-1);for(int i=0;i<m;i++)ix[t[ce[i]]++]=i;}
  pa.clear();pb.clear(); for(int i=0;i<m;i++){int ci=ce[i],mi=i%M,iu=mi%W,iv=mi/W; for(int dz=-1;dz<=1;dz++)for(int dy=-1;dy<=1;dy++){int c0=ci+(dz*gy+dy)*gx;for(int s=st[c0-1];s<st[c0+2];s++){int k=ix[s];if(k<=i)continue;V d=x[i]-x[k];if(dot(d,d)>c*c)continue;int mk=k%M,du=abs(mk%W-iu),dv=abs(mk/W-iv);if(du*du+dv*dv<16)continue;pa.push_back(i);pb.push_back(k);}}}
  xl=x;}
void step(function<void()> tool,int it=1){
  int m=x.size(); F mv=0; for(int i=0;i<m;i++){p[i]=x[i];v[i]=v[i]*damp;v[i].z-=g;F s=len(v[i]);if(s>.22f)v[i]=v[i]*(.22f/s);if(wfix[i%M]>0)x[i]+=v[i];V d=x[i]-xl[i];mv=max(mv,dot(d,d));}
  if(mv>.05f)pairs();
  for(int r=0;r<it;r++){
  normals();
  // 弯曲（带方向的二阶差分，塑性＋软化）
  for(int q=0;q<P;q++)for(int d=0;d<4;d++){int di=DI[d],dj=DJ[d];F ks=d<2?1.f:.5f;for(int j=abs(dj);j<H-abs(dj);j++)for(int i=di;i<W-di;i++){int c=id(i,j,q),a=id(i-di,j-dj,q),b=id(i+di,j+dj,q);V N=n[c];F C=dot(x[a]+x[b]-x[c]*2,N);F&K=k0[d][c];F e=C-K,y=yld[c%M]*(1-.65f*dm[d][c]);
    if(e>y){F f=(e-y);K+=f*.5f;dm[d][c]=min(1.f,dm[d][c]+f*.5f);}else if(e<-y){F f=(-e-y);K-=f*.5f;dm[d][c]=min(1.f,dm[d][c]+f*.5f);} K-=K*creep; e=C-K;
    F l=-e/(6+aB/(ks*stiff[c%M]*(1-.6f*dm[d][c])));V D=N*l;x[a]+=D;x[b]+=D;x[c]-=D*2;}}
  // 拉伸：u 是起皱方向，拉得动 5%；斜向软
  for(int q=0;q<P;q++){
    for(int o=0;o<2;o++)for(int j=0;j<H;j++)for(int i=o;i<W-1;i+=2){int a=id(i,j,q),b=a+1;V d=x[b]-x[a];F l=len(d),e=l-h;if(e>0)e=e>.05f*h?e-.05f*h*.6f:e*.4f;V D=d*(e/(2*l+1e-9f));x[a]+=D;x[b]-=D;}
    for(int o=0;o<2;o++)for(int j=o;j<H-1;j+=2)for(int i=0;i<W;i++){int a=id(i,j,q),b=a+W;V d=x[b]-x[a];F l=len(d),e=l-h;V D=d*(e/(2*l+1e-9f));x[a]+=D;x[b]-=D;}
    const F L=h*1.41421356f;for(int j=0;j<H-1;j++)for(int i=0;i<W-1;i++){int a=id(i,j,q);for(int s=0;s<2;s++){int A=s?a+1:a,B=s?a+W:a+W+1;V d=x[B]-x[A];F l=len(d),e=(l-L);V D=d*(e/(2*l+1e-9f)*.35f);x[A]+=D;x[B]-=D;}}}
  // 两层之间
  if(P==2)for(int i=0;i<M;i++){V d=x[i+M]-x[i];V N=nrm(n[i]+n[i+M]);F s=dot(d,N);V t=d-N*s;F lo=.14f,hi=gap[i],e=s<lo?lo-s:(s>hi?hi-s:0);V D=N*(e*.5f);F tl=len(t),tm=.05f+hi*.6f;if(tl>tm)D-=t*((tl-tm)/tl*.5f);x[i+M]+=D;x[i]-=D;}
  // 自碰撞＋摩擦
  for(size_t k=0;k<pa.size();k++){int a=pa[k],b=pb[k];V d=x[b]-x[a];F l2=dot(d,d);if(l2>=T*T)continue;F l=sqrtf(l2)+1e-9f,e=(T-l);V N=d*(1/l);V D=N*(e*.5f*.8f);x[a]-=D;x[b]+=D;V r=(x[b]-p[b])-(x[a]-p[a]);r-=N*dot(r,N);F rl=len(r);if(rl>1e-7f){F f=min(1.f,muS*e/rl)*.5f;x[a]+=r*f;x[b]-=r*f;}}
  tool();
  if(zf>-1e8)for(int i=0;i<m;i++)if(x[i].z<zf){F e=zf-x[i].z;x[i].z=zf;F a=x[i].x-p[i].x,b=x[i].y-p[i].y,l=sqrtf(a*a+b*b)+1e-9f,f=min(1.f,(muF*e+.002f)/l);x[i].x-=a*f;x[i].y-=b*f;}
  }
  for(int i=0;i<m;i++){if(wfix[i%M]==0)x[i]=p[i];v[i]=x[i]-p[i];}
}
void init(function<V(F,F)> f){W=NX+1;H=NY+1;M=W*H;x.resize(M);for(int j=0;j<H;j++)for(int i=0;i<W;i++)x[id(i,j)]=f(i*h-NX*h/2,j*h-NY*h/2);p=x;v.assign(M,V());n.assign(M,V());for(int d=0;d<4;d++){k0[d].assign(M,0);dm[d].assign(M,0);}stiff.assign(M,1);yld.assign(M,yB);wfix.assign(M,1);for(int j=0;j<H;j++)for(int i=0;i<W;i++)yld[id(i,j)]=yB*(.55f+1.0f*noise(i/7.f,j/7.f,77));pairs();}
void split(int seed,F edge,F big){ // 分成两层：压花处粘着，边上和几处开胶
  normals();gap.assign(M,.16f);for(int j=0;j<H;j++)for(int i=0;i<W;i++){F e=min(min(i,NX-i),min(j,NY-j))*h;F w=edge*(.35f+1.5f*noise(i/22.f,j/22.f,seed));F t=max(0.f,1-e/w);F o=fbm(i/30.f,j/30.f,seed+9);gap[id(i,j)]=.16f+t*t*big+max(0.f,o-.28f)*4;}
  P=2;x.resize(2*M);n.resize(2*M);v.assign(2*M,V());for(int d=0;d<4;d++){k0[d].resize(2*M);dm[d].resize(2*M);}
  for(int i=0;i<M;i++){V c=x[i];x[i]=c-n[i]*.07f;x[i+M]=c+n[i]*.07f;for(int d=0;d<4;d++){F cu=(gap[i]-.16f)*.03f*(noise((i%W)/11.f,(i/W)/11.f,seed+d)*2.f);k0[d][i+M]=k0[d][i]+cu;k0[d][i]-=cu;dm[d][i+M]=dm[d][i];}}p=x;pairs();}
void stat(const char*s){V a(1e9,1e9,1e9),b(-1e9,-1e9,-1e9);for(auto&q:x){a.x=min(a.x,q.x);a.y=min(a.y,q.y);a.z=min(a.z,q.z);b.x=max(b.x,q.x);b.y=max(b.y,q.y);b.z=max(b.z,q.z);}double su=0,sv=0,vm=0;for(int j=0;j<H-1;j++)for(int i=0;i<W-1;i++){su+=len(x[id(i+1,j)]-x[id(i,j)])/h;sv+=len(x[id(i,j+1)]-x[id(i,j)])/h;}for(auto&q:v)vm+=len(q);int bad=0;for(size_t k=0;k<pa.size();k++)if(len(x[pa[k]]-x[pb[k]])<T*.6f)bad++;printf("%-10s 尺寸 %.1f %.1f %.1f  伸缩 %.3f %.3f  速度 %.4f 对 %zu 太近 %d\n",s,b.x-a.x,b.y-a.y,b.z-a.z,su/(W-1)/(H-1),sv/(W-1)/(H-1),vm/x.size(),pa.size(),bad);fflush(stdout);}
void rot(V ax,F a){ax=nrm(ax);V c;for(auto&q:x)c+=q;c=c*(1.f/x.size());F C=cosf(a),S=sinf(a);for(auto&q:x){V d=q-c;q=d*C+cr(ax,d)*S+ax*(dot(ax,d)*(1-C));}p=x;for(auto&q:v)q=V();pairs();}
void save(FILE*f){fwrite(x.data(),sizeof(V),x.size(),f);}
F sm(F t){t=max(0.f,min(1.f,t));return t*t*(3-2*t);}
// 手：带指棱的椭球，o 朝向
struct Fist{V e1,e2,e3;F a,b,c,rid;int seed;};
void squeeze(const Fist&f,F mu,F cornerfree){for(int i=0;i<(int)x.size();i++){int m=i%M;F cu=W-1-m%W,cv=H-1-m/W;F fr=(cu+cv)*h;if(fr<cornerfree)continue;V q=x[i];F X=dot(q,f.e1)/f.a,Y=dot(q,f.e2)/f.b,Z=dot(q,f.e3)/f.c,r=sqrtf(X*X+Y*Y+Z*Z)+1e-9f;F R=1+f.rid*(sinf(X/r*7.5f+f.seed)*(Y/r>0?1.f:.3f)+.6f*sinf(Z/r*5+Y/r*4+f.seed*2.3f));if(r>R){F k=R/r;V t=q*k;V d=t-q;x[i]=t;V mo=x[i]-p[i];V N=nrm(q);mo-=N*dot(mo,N);F ml=len(mo);if(ml>1e-7f)x[i]-=mo*min(1.f,mu*len(d)/ml);}}}
Fist frame(int s,F a,F b,F c,F rid){rs=s*7919+13;for(int i=0;i<5;i++)rnd();V u=nrm(V(rnd()-.5f,rnd()-.5f,rnd()-.5f)),w=nrm(V(rnd()-.5f,rnd()-.5f,rnd()-.5f));V e2=nrm(cr(u,w));return{u,e2,cr(u,e2),a,b,c,rid,s};}
void drop(int steps,F grav){g=grav;F mn=1e9;for(auto&q:x)mn=min(mn,q.z);zf=mn-1;for(int s=0;s<steps;s++){if(s>steps*2/3)damp=.94f;step([]{});}for(auto&q:x)q.z-=zf;zf=0;}
int main(int c,char**a){int k=atoi(a[1]);FILE*f=fopen(a[2],"wb");F Q=c>3?atof(a[3]):1; int hd[4];
 auto wave=[&](F u,F w,int s,F am){return am*fbm(u/38.f+9,w/38.f+5,s);};
 if(k==1){ // 攥在拳头里的一团：对折着拿的，反复捏三把，一只角从虎口露出来
  init([&](F u,F w){F s=w>0?1:-1;F aw=fabsf(w);F th=1.1f;F r=8,y,z;if(aw<r*th){y=s*r*sinf(aw/r);z=r*(1-cosf(aw/r));}else{y=s*(r*sinf(th)+(aw-r*th)*cosf(th));z=r*(1-cosf(th))+(aw-r*th)*sinf(th);}return V(u+wave(u,w,3,6),y+wave(u,w,4,6),z+wave(u,w,5,16)-35);});
  stat("开始"); struct S{F a,b,c,rid;int st;}sq[]={{31,26,24,.05f,7000},{25,20,17,.10f,3500},{27,19,20,.12f,3000}};F pa_=155,pb_=155,pc_=155;
  for(int r=0;r<3;r++){int n_=sq[r].st*Q;for(int s=0;s<n_;s++){F t=sm(s/(F)n_/.92f);if(r)t=sm(s/(F)n_/.8f);Fist fi=frame(11+r*5,pa_+(sq[r].a-pa_)*t,pb_+(sq[r].b-pb_)*t,pc_+(sq[r].c-pc_)*t,sq[r].rid*t);step([&]{squeeze(fi,.5f,r==0?34*t:34);});}
   stat("捏");pa_=sq[r].a*1.5f;pb_=sq[r].b*1.5f;pc_=sq[r].c*1.5f; for(int s=0;s<500*Q;s++)step([]{});stat("松");}
  split(31,14,2.2f);stat("分层");for(int s=0;s<900*Q;s++)step([]{});rot(V(1,.4f,.2f),2.2f);drop(3500*Q,1.0e-4f);stat("落地");}
 if(k==2){ // 四折起来按过眼睛，再两手拧：中间细，两头散开
  init([&](F u,F w){F r1=.55f,U=u-3.5f;F X,Z;if(U<-r1*1.5708f){X=U;Z=0;}else if(U>r1*1.5708f){X=-(U);Z=2*r1;}else{F t=U/r1+1.5708f;X=-r1*1.5708f+r1*sinf(t);Z=r1*(1-cosf(t));}
    F R2=1.0f+ (2*r1-Z),w2=w+4.5f,Y,zz;F hl=1.6f*1.5708f;if(w2<-hl){Y=w2;zz=Z;}else if(w2>hl){Y=-w2;zz=2*(1.0f+2*r1)-Z;}else{F t=(w2+hl)/(2*hl)*3.14159f;Y=-hl+R2*sinf(t);zz=(1.0f+2*r1)-R2*cosf(t);}
    return V(X+50+.03f*Y+wave(u,w,3,.3f),Y+50+wave(X,Y,4,.5f),zz+wave(X,Y,8,7));});
  stat("折好");for(int s=0;s<600*Q;s++)step([]{});stat("放松");
  V ax=nrm(V(1,.55f,.05f)),e2=nrm(cr(V(0,0,1),ax)),e3=cr(ax,e2);int n_=7500*Q;V cc;for(auto&q:x)cc+=q;cc=cc*(1.f/x.size());for(auto&q:x)q-=cc;p=x;pairs();
  F Lh=0;for(auto&q:x)Lh=max(Lh,fabsf(dot(q,ax)));
  for(int s=0;s<n_;s++){F t=sm(s/(F)n_/.55f),tw=s>n_*.25f?sm((s-n_*.25f)/(n_*.7f)):0;F tw0=s>n_*.25f?sm((s-1-n_*.25f)/(n_*.7f)):0;F dA=(tw-tw0)*3.3f;F Lc=Lh+(36-Lh)*sm((s-n_*.35f)/(n_*.6f));
   step([&]{for(int i=0;i<(int)x.size();i++){V q=x[i];F X=dot(q,ax),Y=dot(q,e2),Z=dot(q,e3);if(X>Lc)X=Lc;if(X<-Lc)X=-Lc;F fl=min(1.f,fabsf(X-4)/38);F tr=80+(8.0f+15*fl*fl-80)*t;F yy=Y-5*t*sinf(X/16);F r=sqrtf(yy*yy+Z*Z)+1e-9f;if(r>tr){F kk=tr/r;yy*=kk;Z*=kk;}
      F w=max(-1.f,min(1.f,(X-4)/26))*dA;F C=cosf(w),S=sinf(w);F y2=yy*C-Z*S,z2=yy*S+Z*C;x[i]=ax*X+e2*(y2+5*t*sinf(X/16))+e3*z2;}});}
  stat("拧");for(int s=0;s<900*Q;s++)step([]{});stat("松");split(57,13,2.6f);for(int s=0;s<900*Q;s++)step([]{});rot(V(1,.55f,.05f),.8f);drop(4000*Q,1.0e-4f);stat("落地");}
 if(k==3){ // 松松攥一下就丢：大瓣翻开
  init([&](F u,F w){return V(u+wave(u,w,13,6),w+wave(u,w,14,6),.0016f*(u*u*.6f+w*w)+wave(u,w,15,30)-10);});for(int i=0;i<W;i++)k0[1][id(i,NY/2)]=.45f;
  int n_=7500*Q;for(int s=0;s<n_;s++){F t=sm(s/(F)n_/.93f);Fist fi=frame(23,150+(36-150)*t,150+(33-150)*t,150+(26-150)*t,.09f*t);V o(6*t,-5*t,0);step([&]{squeeze(fi,.4f,46*t);});}
  stat("捏");for(int s=0;s<900*Q;s++)step([]{});stat("松");split(91,18,4.5f);for(int i=0;i<2*M;i++){int m=i%M;F e=min(min(m%W,NX-m%W),min(m/W,NY-m/W))*h;F t=max(0.f,1-e/45);for(int d=0;d<4;d++){k0[d][i]*=1-.45f*t;}}
  for(int s=0;s<1600*Q;s++)step([]{});rot(V(.3f,1,.1f),.5f);drop(4500*Q,1.0e-4f);stat("落地");}
 if(k==4){fprintf(stderr,"见 5\n");}
 hd[0]=W;hd[1]=H;hd[2]=P;hd[3]=k==3?2:1;fwrite(hd,4,4,f);save(f);
 if(k==3){vector<V> s0=x;creep=4e-4f;damp=.97f;g=.5e-4f;F mx=0;int s=0;for(;s<8000&&mx<5;s++){step([]{});if(s%20==0){mx=0;for(size_t i=0;i<x.size();i++)mx=max(mx,len(x[i]-s0[i]));}}printf("松开 %d 步，最大位移 %.2f\n",s,mx);stat("松开后");save(f);}
 fwrite(gap.data(),4,M,f);for(int d=0;d<4;d++)fwrite(dm[d].data(),4,M,f);fclose(f);}
