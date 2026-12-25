"""render script"""
import numpy as np,sys
L=.97;VA=.72
JA,JU=58,19
NL,NG,NS,NU=5,9,12,7
NN,NBU=8,7
NF=NL+NG+NS+NU;NB=NN+NS+NBU
SH=.018
def poly(P,n=None,s=None):
    P=np.array(P,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=(np.linspace(0,1,n+1) if s is None else np.asarray(s))*d[-1];return np.stack([np.interp(t,d,P[:,k]) for k in(0,1)],1)
def bez(a,b,c,n): t=np.linspace(0,1,n+1)[:,None];return (1-t)**2*np.array(a)+2*t*(1-t)*np.array(b)+t*t*np.array(c)
def tfi(B,T,Lf,R):
    """render script"""
    n=len(B)-1;m=len(Lf)-1;u=np.linspace(0,1,n+1)[None,:,None];v=np.linspace(0,1,m+1)[:,None,None]
    return (1-v)*B[None]+v*T[None]+(1-u)*Lf[:,None]+u*R[:,None]-((1-u)*(1-v)*B[0]+u*(1-v)*B[-1]+(1-u)*v*T[0]+u*v*T[-1])

D0=.77-VA
def DN(P): P=np.array(P,float);P[...,1]-=D0;return P
def front():
    v=np.linspace(0,VA,JA+1);s=v/VA;ex=-.035-.045*(np.clip(v+D0-.56,0,None)/.21)**1.3
    lo=np.zeros((JA+1,NF+1,2));u=np.linspace(0,1,NF+1)
    sx=.315-.025*s
    lo[...,0]=ex[:,None]*(1-u)+sx[:,None]*u;lo[...,1]=v[:,None]+.004*u*(1-s[:,None])
    k=NL+NG+NS;top=np.concatenate([poly(DN([(-.112,.905),(-.058,.930)]),NL),poly(DN([(-.058,.930),(.034,.952),(.070,.985),(.085,1.015)]),NG)[1:],poly(DN([(.085,1.015),(.225,.965)]),NS)[1:]])
    le=bez(lo[-1,0],*DN([(-.108,.86),(-.112,.905)]),JU);re=bez(lo[-1,k],*DN([(.178,.80),(.225,.965)]),JU)
    return lo,tfi(lo[-1,:k+1],top,le,re)
def back():
    v=np.linspace(0,VA,JA+1);s=v/VA;u=np.linspace(0,1,NB+1);lo=np.zeros((JA+1,NB+1,2));sx=.300-.022*s;lo[...,0]=sx[:,None]*u;lo[...,1]=v[:,None]
    k=NN+NS;top=np.concatenate([bez(*DN([(0,1.0),(.06,1.0),(.080,1.020)]),NN),poly(DN([(.080,1.020),(.232,.970)]),NS)[1:]])
    le=np.stack([np.zeros(JU+1),np.linspace(VA,1.0-D0,JU+1)],1);re=bez(lo[-1,k],*DN([(.195,.80),(.232,.970)]),JU);return lo,tfi(lo[-1,:k+1],top,le,re)
def snap(C,top):
    p0,p1=DN([(-.035,.56),(.068,1.0)]);d=(p1-p0)/np.linalg.norm(p1-p0);n=np.array([-d[1],d[0]]);C=C.copy()
    for j in range(C.shape[0]-(1 if top else 0)):
        h=(C[j]-p0)@n;c=np.where((h[:-1]>0)&(h[1:]<=0))[0]
        if C[j,0,1]<p0[1]+.004 or not len(c): continue
        k=c[0];f=k+h[k]/(h[k]-h[k+1]);r=max(1,int(round(f)));ii=np.arange(C.shape[1],dtype=float);w=np.clip(1-abs(ii-r)/5,0,1)*(ii>0);q=np.clip(ii+(f-r)*w,0,C.shape[1]-1);C[j]=np.stack([np.interp(q,ii,C[j][:,a]) for a in(0,1)],1)
    return C
def build(lift=.0,cy=0.,cx=0.,a=.262,b=.105):
    X=[];F=[];Q=[];P=[];TAG=[]
    def add(p,t=0): X.append(p);TAG.append(t);return len(X)-1
    fl,fu=front();fl=snap(fl,0);kk=NL+NG+NS;b0=fl[-1,:kk+1];fu=snap(fu,1);fu[0]=b0;bl,bu=back()
    z=lambda v:v+lift
    yb=lambda x:-b*np.sqrt(max(0,1-(min(abs(x),a-1e-6)/a)**2))
    def pb(x,v):
        s=max(0,(v-VA)/.25);xx=a*np.sin(min(1,abs(x)/.29)*np.pi/2)*np.sign(x) if 0 else x*a/.29
        y=yb(xx);y=y*(1-s**2*.92);return np.array([xx,y,z(v)])

    ph_=np.linspace(0,np.pi*.75,400);bf=.215;cur=np.stack([a*np.sign(np.cos(ph_))*abs(np.cos(ph_))**.68,bf*np.sin(ph_)**.68],1);cl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cur,axis=0),axis=1))]
    def pf(x,v,sg,off=0):
        s=max(0,(v-VA)/.25);l=np.clip(.302-x,0,None);px,py=np.interp(l,cl,cur[:,0]),np.interp(l,cl,cur[:,1]);tx,ty=np.interp(l+.004,cl,cur[:,0])-px,np.interp(l+.004,cl,cur[:,1])-py;tl=np.hypot(tx,ty)
        w=max(0,s)**1.3;yy=py*(1-w*.93)+.004*w;xx=px*(1-w)+x*w;return np.array([sg*(xx+off*ty/tl*(1-w)),yy+off*(-tx/tl*(1-w)+w),z(v)])
    IDX={};CREASE=[]

    nb=NB;B=np.zeros((JA+1,2*nb+1),int)
    for j in range(JA+1):
        for i in range(-nb,nb+1): q=bl[j,abs(i)];B[j,i+nb]=add(pb(q[0]*np.sign(i),q[1]) if abs(i)<nb else np.array([np.sign(i)*a,0,z(q[1])]))
    k=NN+NS;BU=np.zeros((JU+1,2*k+1),int);BU[0]=B[-1,nb-k:nb+k+1]
    for j in range(1,JU+1):
        for i in range(-k,k+1): q=bu[j,abs(i)];BU[j,i+k]=add(pb(q[0]*np.sign(i),q[1]))
    def quads(G,C,pid,flip,sgn=1):
        for j in range(G.shape[0]-1):
            for i in range(G.shape[1]-1):
                f=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
                if flip:f=f[::-1]
                F.append([G[c] for c in f]);Q.append([C[c] for c in f]);P.append(pid)
    cb=lambda C:np.concatenate([C[:,:0:-1]*[-1,1],C],1)
    quads(B,cb(bl),0,False);quads(BU,cb(bu),0,False)
    LOOP={};EDGE={}
    kf=NL+NG+NS
    for sg in(1,-1):
        G=np.zeros((JA+1,NF+1),int)
        for j in range(JA+1):
            for i in range(NF+1): G[j,i]=B[j,nb+sg*nb] if i==NF else add(pf(*fl[j,i],sg))
        U=np.zeros((JU+1,kf+1),int);U[0]=G[-1,:kf+1]
        for j in range(1,JU+1):
            for i in range(kf+1):
                if j==JU and i>=NL+NG: U[j,i]=BU[JU,k+sg*(NN+i-NL-NG)]
                else: U[j,i]=add(pf(*fu[j,i],sg))
        quads(G,fl,1 if sg>0 else 2,sg>0);quads(U,fu,1 if sg>0 else 2,sg>0);EDGE[sg]=(G,U)

        p0,p1=DN([(-.035,.56),(.068,1.0)]);d=(p1-p0)/np.linalg.norm(p1-p0);n=np.array([-d[1],d[0]])
        for A,C in((G,fl),(U,fu)):
            for j in range(A.shape[0]):
                for i in range(A.shape[1]):
                    c=C[j,i];h=(c-p0)@n
                    if c[1]>p0[1] and abs(h)<.0012: CREASE.append(A[j,i])
                    if c[1]>p0[1] and h>1e-5 and A[j,i] not in IDX and not(A is U and j==JU and i>=NL+NG):
                        m=c-2*h*n;q=pf(m[0],m[1],sg,.013);w=min(1,max(0,h-.0008)/.007);q0=pf(c[0],c[1],sg);X[A[j,i]]=q*w+pf(c[0],c[1],sg,.004)*(1-w);IDX[A[j,i]]=1;TAG[A[j,i]]=1

        lp=[U[j,kf] for j in range(JU,-1,-1)]+[G[JA,i] for i in range(kf+1,NF+1)]+[B[JA,nb+sg*(NB-i)] for i in range(1,NBU)]+[BU[j,k+sg*k] for j in range(0,JU)]
        LOOP[sg]=lp;n=len(lp);P0=np.array([X[i] for i in lp]);c0=P0.mean(0)
        M=54;S=np.zeros((M+1,n),int);S[0]=lp;ang=np.linspace(0,2*np.pi,n,endpoint=False)
        lenv=lambda c:.56+.075*c
        cen=c0.copy();ax=np.array([sg*1.,0,-.15]);ax/=np.linalg.norm(ax);C2=np.zeros((M+1,n+1,2));aa=np.linspace(0,2*np.pi,n+1)
        for r in range(M+1):
            t=r/M;circ=.425-.115*t**.8;C2[r,:,0]=aa/(2*np.pi)*circ;C2[r,:,1]=-lenv(np.cos(aa))*t
            if r==0: continue
            th=np.radians(8+50*min(1,t*2.2));ax=np.array([sg*np.cos(th),0.03,-np.sin(th)]);ax/=np.linalg.norm(ax);cen=cen+ax*(.56/M)
            e1=np.array([0,1.,0]);e2=np.cross(ax,e1);e2*=np.sign(e2[2]);e2/=np.linalg.norm(e2);rr=circ/(2*np.pi)
            ring=cen+rr*(np.cos(ang)[:,None]*e2+np.sin(ang)[:,None]*e1);w=min(1,t*5);w=w*w*(3-2*w);ring=ring*w+(P0-c0+cen)*(1-w)
            for i in range(n): S[r,i]=add(ring[i],2)
        Sx=np.c_[S,S[:,0]];quads(Sx,C2,3 if sg>0 else 4,sg>0);EDGE[('s',sg)]=S

    neck=[EDGE[1][1][JU,i] for i in range(NL,NL+NG+1)]+[BU[JU,k+i] for i in range(NN-1,-NN-1,-1)]+[EDGE[-1][1][JU,i] for i in range(NL+NG-1,NL-1,-1)]
    m=len(neck);H=[0,.012,.024,.034,.043,.054,.065,.076,.088,.099];CO=np.zeros((len(H),m),int);CO[0]=neck;C3=np.zeros((len(H),m,2))
    N0=np.array([X[i] for i in neck]);sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(N0,axis=0),axis=1))];cc=np.array([cx,-.0,0])
    seam=np.r_[0,np.cumsum([.0125]*(m-1))]
    for q,h in enumerate(H):
        for i in range(m):
            e=abs(i-(m-1)/2)/((m-1)/2);ex=np.clip((e-.48)/.27,0,1);ex=ex*ex*(3-2*ex);out=N0[i]*[1,1,0]-np.array([0,.03,0]);out/=np.linalg.norm(out)+1e-9
            hh=h*(1-.42*ex);C3[q,i]=((seam[i]-seam[-1]/2)*(1+hh*1.1),hh)
            if q==0: continue

            T_=N0[min(i+1,m-1)]-N0[max(i-1,0)];T_/=np.linalg.norm(T_);Nn=np.array([N0[i][0]*.9,.16,.02]);Nn/=np.linalg.norm(Nn);el=np.cross(T_,Nn);el/=np.linalg.norm(el);el*=np.sign(el[2]+.4*el[0]*np.sign(N0[i][0]))
            st=.036*(1-ex);up=min(hh,st);dn=max(0,hh-st);DD=(np.array([0,0,-.80])+out*.60)*(1-ex)+el*ex;DD/=np.linalg.norm(DD)
            CO[q,i]=add(N0[i]+np.array([0,0,1.])*up+out*(.05*up+.008*(1-np.exp(-dn/.004)))*(1-ex)+DD*dn+Nn*(.007*ex*min(1,hh/.012)),3)
    quads(CO,C3,5,False)
    X=np.array(X);X[:,0]+=cx;X[:,1]+=cy
    return dict(X=X,F=np.array(F),Q=np.array(Q),P=np.array(P),TAG=np.array(TAG),CR=np.array(CREASE),neck=np.array(neck),GR=EDGE[1][0],UR=EDGE[1][1],GL=EDGE[-1][0],UL=EDGE[-1][1],SR=EDGE['s',1],SL=EDGE['s',-1],B=B,BU=BU,CO=CO)
if __name__=='__main__':
    d=build(lift=.55,cy=-.255,cx=.015);np.savez(sys.argv[1],**d)
    X,F,Q,P=d['X'],d['F'],d['Q'],d['P'];e3=np.linalg.norm(X[F]-X[np.roll(F,-1,1)],axis=2);e2=np.linalg.norm(Q-np.roll(Q,-1,1),axis=2);r=e3/e2
    print('顶点',len(X),'面',len(F),'布面积',round(float(.5*abs((lambda a,b:a[:,0]*b[:,1]-a[:,1]*b[:,0])(Q[:,2]-Q[:,0],Q[:,3]-Q[:,1])).sum()),3),'平米');
    for p in range(6): print(p,'边长毫米',np.percentile(e2[P==p],[0,50,100]).round(4)*1e3,'初始拉伸',np.percentile(r[P==p],[1,50,99]).round(2))
