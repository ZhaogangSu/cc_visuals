// 布料解算：XPBD 小步长。缝边共用顶点；边长、斜向、弯曲三种约束；碰椅子（有向距离场）和自己（点对三角，记住哪一面）
// g++ -O3 -march=native -ffast-math -o cloth cloth.cpp ; ./cloth in.bin out.bin
#include <cstdio>
#include <vector>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <unordered_map>
#include <cstring>
#include <queue>
using namespace std; typedef float R;
struct V{R x,y,z;V(R a=0,R b=0,R c=0):x(a),y(b),z(c){}V operator+(V o)const{return V(x+o.x,y+o.y,z+o.z);}V operator-(V o)const{return V(x-o.x,y-o.y,z-o.z);}V operator*(R s)const{return V(x*s,y*s,z*s);}void operator+=(V o){x+=o.x;y+=o.y;z+=o.z;}void operator-=(V o){x-=o.x;y-=o.y;z-=o.z;}};
static inline R dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V cr(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} static inline R len(V a){return sqrtf(dot(a,a));}
FILE*fi; template<class T> vector<T> rd(){int64_t n;if(fread(&n,8,1,fi)!=1)exit(9);vector<T>v(n);if(n&&fread(v.data(),sizeof(T),n,fi)!=(size_t)n)exit(9);return v;}
static V ctri(V p,V a,V b,V c,R&u,R&v,R&w){V ab=b-a,ac=c-a,ap=p-a;R d1=dot(ab,ap),d2=dot(ac,ap);if(d1<=0&&d2<=0){u=1;v=w=0;return a;}V bp=p-b;R d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3){v=1;u=w=0;return b;}R vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0){v=d1/(d1-d3);u=1-v;w=0;return a+ab*v;}V cp=p-c;R d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6){w=1;u=v=0;return c;}R vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0){w=d2/(d2-d6);u=1-w;v=0;return a+ac*w;}R va=d3*d6-d5*d4;if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0){w=(d4-d3)/((d4-d3)+(d5-d6));v=1-w;u=0;return b+(c-b)*w;}R dn=1/(va+vb+vc);v=vb*dn;w=vc*dn;u=1-v-w;return a+ab*v+ac*w;}
struct SDF{V o;R h;int nx,ny,nz;vector<R>d;
 void build(const vector<V>&T){V lo(9,9,9),hi(-9,-9,-9);for(auto&p:T){lo.x=min(lo.x,p.x);lo.y=min(lo.y,p.y);lo.z=min(lo.z,p.z);hi.x=max(hi.x,p.x);hi.y=max(hi.y,p.y);hi.z=max(hi.z,p.z);}h=.005;R m=.03;o=lo-V(m,m,m);nx=(hi.x-lo.x+2*m)/h+2;ny=(hi.y-lo.y+2*m)/h+2;nz=(hi.z-lo.z+2*m)/h+2;d.assign((size_t)nx*ny*nz,.025f);
  for(size_t t=0;t<T.size();t+=3){V a=T[t],b=T[t+1],c=T[t+2];R q=.022;int x0=max(0.f,(min({a.x,b.x,c.x})-q-o.x)/h),x1=min((R)nx-1,(max({a.x,b.x,c.x})+q-o.x)/h+1),y0=max(0.f,(min({a.y,b.y,c.y})-q-o.y)/h),y1=min((R)ny-1,(max({a.y,b.y,c.y})+q-o.y)/h+1),z0=max(0.f,(min({a.z,b.z,c.z})-q-o.z)/h),z1=min((R)nz-1,(max({a.z,b.z,c.z})+q-o.z)/h+1);
   for(int k=z0;k<=z1;k++)for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){V p=o+V(i*h,j*h,k*h);R u,v,w;R s=len(p-ctri(p,a,b,c,u,v,w));R&e=d[id(i,j,k)];if(s<e)e=s;}}
  vector<char>out(d.size(),0);queue<int64_t>q;q.push(0);out[0]=1;while(!q.empty()){int64_t c=q.front();q.pop();int i=c%nx,j=(c/nx)%ny,k=c/nx/ny;static int D[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};for(auto&e:D){int a=i+e[0],b=j+e[1],g=k+e[2];if(a<0||b<0||g<0||a>=nx||b>=ny||g>=nz)continue;size_t n=id(a,b,g);if(!out[n]&&d[n]>h*.87f){out[n]=1;q.push(n);}}}
  size_t in=0;for(size_t i=0;i<d.size();i++)if(!out[i]&&d[i]>h*.87f){d[i]=-d[i];in++;}fprintf(stderr,"SDF %dx%dx%d 里面 %zu\n",nx,ny,nz,in);}
 size_t id(int i,int j,int k){return ((size_t)k*ny+j)*nx+i;}
 R at(V p){V q=(p-o)*(1/h);int i=floorf(q.x),j=floorf(q.y),k=floorf(q.z);if(i<0||j<0||k<0||i>=nx-1||j>=ny-1||k>=nz-1)return .025;R a=q.x-i,b=q.y-j,c=q.z-k;const R*e=&d[id(i,j,k)];const R*f=e+(size_t)nx*ny;auto L=[&](const R*g){return (1-b)*((1-a)*g[0]+a*g[1])+b*((1-a)*g[nx]+a*g[nx+1]);};return (1-c)*L(e)+c*L(f);}
 V gr(V p){R e=h*.8;V g(at(p+V(e,0,0))-at(p-V(e,0,0)),at(p+V(0,e,0))-at(p-V(0,e,0)),at(p+V(0,0,e))-at(p-V(0,0,e)));R l=len(g);return l>1e-9?g*(1/l):V(0,0,1);}
};
struct C{int v,t;R s;};
int main(int c,char**a){fi=fopen(a[1],"rb");auto par=rd<R>();auto X=rd<R>();auto W=rd<R>();auto E=rd<int>();auto El=rd<R>();auto Ec=rd<R>();auto B=rd<int>();auto Bl=rd<R>();auto Bc=rd<R>();auto T=rd<int>();auto Ch=rd<R>();auto Seg=rd<R>();auto G=rd<R>();auto Vel=rd<R>();auto Rg=rd<int>();auto Sl=rd<int>();fclose(fi);
 int n=X.size()/3;R th=par[0],muC=par[1],muS=par[2];int sub=par[3];R rch=par[4];int NT=par[5];
 vector<V>x(n),p(n),v(n);for(int i=0;i<n;i++){x[i]=V(X[3*i],X[3*i+1],X[3*i+2]);v[i]=Vel.size()?V(Vel[3*i],Vel[3*i+1],Vel[3*i+2]):V();}
 SDF S;vector<V>tc(Ch.size()/3);memcpy(tc.data(),Ch.data(),Ch.size()*4);S.build(tc);
 int nt=T.size()/3;vector<vector<int>>vt(n);for(int t=0;t<nt;t++)for(int k=0;k<3;k++)vt[T[3*t+k]].push_back(t);
 vector<vector<int>>nb(n);for(size_t e=0;e<E.size();e+=2){nb[E[e]].push_back(E[e+1]);nb[E[e+1]].push_back(E[e]);}
 vector<vector<int>>ex(n);for(int i=0;i<n;i++){vector<int>q={i};size_t s=0;for(int r=0;r<3;r++){size_t e=q.size();for(;s<e;s++)for(int j:nb[q[s]])if(find(q.begin(),q.end(),j)==q.end())q.push_back(j);}sort(q.begin(),q.end());ex[i]=q;}
 vector<char>held(n,0);for(int i:Rg)held[i]=1;   // 手扶着的领口，松手前不许横着走
 vector<C>cs;unordered_map<uint64_t,R>side;int ns=Seg.size()/8;FILE*fo=fopen(a[2],"wb");int fr=0;int cell=0;(void)cell;
 for(int s=0;s<ns;s++){R*g=&Seg[8*s];int nf=g[0];R damp=g[1],gz=g[2];int ph=g[3];int save=g[4];R k1=g[5],k2=g[6];(void)k1;bool hold=g[7]>0;
  for(int f=0;f<nf;f++,fr++){R dt=1.f/30/sub;R sf=(f+.5f)/nf;R amax=0;
   for(int q=0;q<sub;q++){
    if(q%5==0){ // 更新近邻
     for(auto&k:cs)if(k.s!=0)side[((uint64_t)k.v<<32)|k.t]=k.s;cs.clear();unordered_map<uint64_t,R>ns2;ns2.reserve(side.size()*2+1000);R cz=.016;auto key=[&](int i,int j,int k){return (uint32_t)((i*73856093)^(j*19349663)^(k*83492791))&65535u;};static vector<int>st,it;st.assign(65537,0);it.resize(n);vector<uint32_t>ky(n);
     for(int i=0;i<n;i++){ky[i]=key(floorf(x[i].x/cz),floorf(x[i].y/cz),floorf(x[i].z/cz));st[ky[i]+1]++;}for(int i=0;i<65536;i++)st[i+1]+=st[i];vector<int>w(st.begin(),st.end()-1);for(int i=0;i<n;i++)it[w[ky[i]]++]=i;
     vector<int>seen(nt,-1);for(int i=0;i<n;i++){int cx=floorf(x[i].x/cz),cy=floorf(x[i].y/cz),cw=floorf(x[i].z/cz);for(int A=-1;A<=1;A++)for(int D=-1;D<=1;D++)for(int F=-1;F<=1;F++){uint32_t h=key(cx+A,cy+D,cw+F);for(int z=st[h];z<st[h+1];z++){int j=it[z];if(j==i)continue;V d=x[j]-x[i];if(dot(d,d)>cz*cz)continue;if(binary_search(ex[i].begin(),ex[i].end(),j))continue;
       for(int t:vt[j]){if(seen[t]==i)continue;seen[t]=i;int*u=&T[3*t];if(binary_search(ex[i].begin(),ex[i].end(),u[0])||binary_search(ex[i].begin(),ex[i].end(),u[1])||binary_search(ex[i].begin(),ex[i].end(),u[2]))continue;R b0,b1,b2;V a0=x[u[0]],a1=x[u[1]],a2=x[u[2]];V cp=ctri(x[i],a0,a1,a2,b0,b1,b2);V dd=x[i]-cp;R l=len(dd);if(l>th+.004f)continue;V N=cr(a1-a0,a2-a0);uint64_t kk=((uint64_t)i<<32)|t;auto f0=side.find(kk);R sg;if(f0!=side.end())sg=f0->second;else sg=(b0>.02f&&b1>.02f&&b2>.02f)?(dot(dd,N)>=0?1:-1):0;ns2[kk]=sg;cs.push_back({i,t,sg});}}}}
     side.swap(ns2);}
    R dd=expf(-damp*dt);
    for(int i=0;i<n;i++){v[i].z-=gz*dt;if(G.size()){R*e=&G[3*(size_t)(ph>=0?ph:0)*n+3*i];if(ph>=0){R env=g[5]>0?sinf(M_PI*min(1.f,sf))*g[5]:1;v[i]+=V(e[0],e[1],e[2])*(dt*env);}}v[i]=v[i]*dd;R sp=len(v[i]);if(sp>3)v[i]=v[i]*(3/sp);p[i]=x[i];x[i]+=v[i]*dt;}
    // 袖筒里有衬有里子，自己撑着一点：当成很小的气压
    for(size_t t=0;t<Sl.size();t+=3){V N=cr(p[Sl[t+1]]-p[Sl[t]],p[Sl[t+2]]-p[Sl[t]])*(par[6]/6*dt*dt);for(int k=0;k<3;k++)x[Sl[t+k]]+=N*W[Sl[t+k]];}
    R idt2=1/(dt*dt);
    for(size_t e=0;e<El.size();e++){int i=E[2*e],j=E[2*e+1];V d=x[i]-x[j];R l=len(d);if(l<1e-9)continue;R cc=l-El[e];R al=(cc<0&&Ec[e]<1e-4f?1e-4f:Ec[e])*idt2;if((int)e>=(int)El.size()-NT)al*=max(1.f,k2);R la=-cc/(W[i]+W[j]+al);d=d*(la/l);x[i]+=d*W[i];x[j]-=d*W[j];}
    for(size_t e=0;e<Bl.size();e++){int i=B[3*e],m=B[3*e+1],j=B[3*e+2];V d=x[i]+x[j]-x[m]*2;R l=len(d);if(l<1e-9)continue;R la=-(l-Bl[e])/(W[i]+W[j]+4*W[m]+Bc[e]*idt2);d=d*(la/l);x[i]+=d*W[i];x[j]+=d*W[j];x[m]-=d*(2*W[m]);}
    for(auto&k:cs){int*u=&T[3*k.t];V a0=x[u[0]],a1=x[u[1]],a2=x[u[2]];R b0,b1,b2;V cp=ctri(x[k.v],a0,a1,a2,b0,b1,b2);V d=x[k.v]-cp;V N=cr(a1-a0,a2-a0);R nl=len(N);if(nl<1e-12)continue;N=N*(1/nl);R h=dot(d,N),l=len(d);V dir;R C_;bool inside=b0>1e-4&&b1>1e-4&&b2>1e-4;if(inside){if(k.s==0)k.s=h>=0?1:-1;dir=N*k.s;C_=h*k.s-th;}else{if(l<1e-7||h*k.s<0)continue;dir=d*(1/l);C_=l-th;}if(C_>=0)continue;if(C_<-.012f)continue;
      R w=W[k.v]+b0*b0*W[u[0]]+b1*b1*W[u[1]]+b2*b2*W[u[2]];R rn=dot((x[k.v]-p[k.v])-((x[u[0]]-p[u[0]])*b0+(x[u[1]]-p[u[1]])*b1+(x[u[2]]-p[u[2]])*b2),dir);R la=-C_/w*.6f;x[k.v]+=dir*(la*W[k.v]);x[u[0]]-=dir*(la*b0*W[u[0]]);x[u[1]]-=dir*(la*b1*W[u[1]]);x[u[2]]-=dir*(la*b2*W[u[2]]);R ee=1-min(1.f,max(0.f,-rn)/(-C_*.6f));la*=ee;p[k.v]+=dir*(la*W[k.v]);p[u[0]]-=dir*(la*b0*W[u[0]]);p[u[1]]-=dir*(la*b1*W[u[1]]);p[u[2]]-=dir*(la*b2*W[u[2]]);
      V rv=(x[k.v]-p[k.v])-((x[u[0]]-p[u[0]])*b0+(x[u[1]]-p[u[1]])*b1+(x[u[2]]-p[u[2]])*b2);rv-=dir*dot(rv,dir);R rl=len(rv);if(rl>1e-9){R fr_=min(1.f,muS*(-C_*.6f)/rl)/w;x[k.v]-=rv*(fr_*W[k.v]);x[u[0]]+=rv*(fr_*b0*W[u[0]]);x[u[1]]+=rv*(fr_*b1*W[u[1]]);x[u[2]]+=rv*(fr_*b2*W[u[2]]);}}
    for(int t=0;t<nt;t++){int*u=&T[3*t];V m=(x[u[0]]+x[u[1]]+x[u[2]])*(1.f/3);R d=S.at(m)-rch;if(d<0){V N=S.gr(m);R q_=min(-d,.004f);for(int k=0;k<3;k++){V&a_=x[u[k]];V&b_=p[u[k]];R rn=max(0.f,-dot(a_-b_,N));a_+=N*q_;b_+=N*max(0.f,q_-rn);}}
      for(int e=0;e<3;e++){int i=u[e],j=u[(e+1)%3];V m=(x[i]+x[j])*.5f;R d=S.at(m)-rch;if(d<0){V N=S.gr(m);R q_=min(-d,.004f);for(int k:{i,j}){R rn=max(0.f,-dot(x[k]-p[k],N));x[k]+=N*q_;p[k]+=N*max(0.f,q_-rn);}}}} // 边中点、面心也查椅子
    for(int i=0;i<n;i++){R d=S.at(x[i])-rch;if(d<0){V N=S.gr(x[i]);R m=min(-d,.004f);R rn=max(0.f,-dot(x[i]-p[i],N));x[i]+=N*m;p[i]+=N*max(0.f,m-rn);V t=x[i]-p[i];t-=N*dot(t,N);R tl=len(t);if(tl>1e-9)x[i]-=t*min(1.f,muC*m/tl);}
      if(x[i].z<.003f){R m=.003f-x[i].z;x[i].z=.003f;V t(x[i].x-p[i].x,x[i].y-p[i].y,0);R tl=len(t);if(tl>1e-9)x[i]-=t*min(1.f,.6f*m/tl);}
      if(hold&&held[i]){x[i].x=p[i].x;x[i].y=p[i].y;}
      v[i]=(x[i]-p[i])*(1/dt);if(q==sub-1)amax=max(amax,len(v[i]));}
   }
   if(fr%15==0){double sv=0;for(auto&u:v)sv+=len(u);fprintf(stderr,"段%d 帧%d 平均速 %.4f 最大 %.2f 接触 %zu\n",s,fr,sv/n,amax,cs.size());}
   fflush(fo);if(save==1||(save==2&&f==nf-1)){fwrite(x.data(),12,n,fo);}
   if(save&&f==nf-1&&s==ns-1){fwrite(v.data(),12,n,fo);}
  }}
 fclose(fo);}
