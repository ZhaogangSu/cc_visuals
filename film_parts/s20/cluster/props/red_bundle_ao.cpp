// how much sky each cloth point sees: shadow maps from 96 directions. ao in.bin out.f32
#include <cstdio>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdlib>
using namespace std; int main(int c,char**v){FILE*f=fopen(v[1],"rb");int N;if(fread(&N,4,1,f)!=1)return 1;vector<float>P(N*N*3);if(fread(P.data(),4,N*N*3,f)!=(size_t)N*N*3)return 1;fclose(f);int S=900;double sc=S/.75;vector<float>ao(N*N,0),A(N*N),B(N*N),C(N*N);double tot=0;int K=96;
for(int k=0;k<K;k++){double z=1-(k+.5)/K*1.25,ph=k*2.399963,r=sqrt(max(0.,1-z*z));double d[3]={r*cos(ph),r*sin(ph),z};double a[3]={-sin(ph),cos(ph),0},b[3]={-z*cos(ph),-z*sin(ph),r};for(int i=0;i<N*N;i++){double x=P[i*3],y=P[i*3+1],q=P[i*3+2]-.13;A[i]=S/2+(x*a[0]+y*a[1])*sc;B[i]=S/2+(x*b[0]+y*b[1]+q*b[2])*sc;C[i]=x*d[0]+y*d[1]+q*d[2];}
 vector<float>zb(S*S,-9);for(int j=0;j+1<N;j++)for(int i=0;i+1<N;i++){int q=j*N+i;int T[2][3]={{q,q+1,q+N+1},{q,q+N+1,q+N}};for(auto&t:T){float ux=A[t[1]]-A[t[0]],uy=B[t[1]]-B[t[0]],wx=A[t[2]]-A[t[0]],wy=B[t[2]]-B[t[0]],ar=ux*wy-uy*wx;if(fabs(ar)<1e-6)continue;int x0=max(0.f,ceil(min({A[t[0]],A[t[1]],A[t[2]]}))),x1=min(S-1.f,floor(max({A[t[0]],A[t[1]],A[t[2]]}))),y0=max(0.f,ceil(min({B[t[0]],B[t[1]],B[t[2]]}))),y1=min(S-1.f,floor(max({B[t[0]],B[t[1]],B[t[2]]})));for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float e1=((x-A[t[0]])*wy-(y-B[t[0]])*wx)/ar,e2=((y-B[t[0]])*ux-(x-A[t[0]])*uy)/ar;if(e1<0||e2<0||e1+e2>1)continue;float dd=C[t[0]]+e1*(C[t[1]]-C[t[0]])+e2*(C[t[2]]-C[t[0]]);zb[y*S+x]=max(zb[y*S+x],dd);}}}
 double w=.5+.5*max(0.,z);tot+=w;for(int i=0;i<N*N;i++){int x=lround(A[i]),y=lround(B[i]);if(x<1||y<1||x>S-2||y>S-2){ao[i]+=w;continue;}float g=9;for(int p=-1;p<=1;p++)for(int q=-1;q<=1;q++)g=min(g,zb[(y+q)*S+x+p]);if(g<C[i]+.0012)ao[i]+=w;}}
 for(auto&x:ao)x/=tot*.5;f=fopen(v[2],"wb");fwrite(ao.data(),4,N*N,f);fclose(f);}
