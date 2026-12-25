"""render script"""
import sys,os,json
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from relic_util import *
TMP=os.environ.get('ROSARY_TMP','/tmp/claude-0/s/751512884771/scratchpad/props/rosary');NPZ=TMP+'/r.npz'
HM,OF=3.6,4.2;WR=.30;EYE=.80;EC=.88;HOOK=EC+.5;LK=1.4;RING=1.0;LIP=10.

MT=[(-4.9,8.4),(4.9,8.4),(0,-10.6)];MD=[(-.6,.8),(.6,.8),(0,-1.)];MN=[(c[0]+.75*d[0],c[1]+.75*d[1]) for c,d in zip(MT,MD)]
CT=(0,20.4);CN=[(0,21.15),(0,-19.),(-11.5,6.),(11.5,6.)]
def sm(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def ell(P,a,b): x,y=P[...,0],P[...,1];k=np.sqrt((x/a)**2+(y/b)**2);k2=np.sqrt((x/a**2)**2+(y/b**2)**2);return np.where(k2>1e-6,k*(k-1)/np.maximum(k2,1e-6),-min(a,b))
def circ(P,c,r): return np.hypot(P[...,0]-c[0],P[...,1]-c[1])-r
def box(P,c,h,r=0.): x=np.abs(P[...,0]-c[0])-h[0]+r;y=np.abs(P[...,1]-c[1])-h[1]+r;return np.minimum(np.maximum(x,y),0)+np.hypot(np.maximum(x,0),np.maximum(y,0))-r
def medal_sdf(P):
    d=ell(P,7.0,8.9)
    for c in MT: d=sm(d,circ(P,c,1.32),.8)
    for c in MT: d=np.maximum(d,-circ(P,c,.75))
    return d
def cross_body(P):
    x,y=P[...,0],P[...,1];fl=1.75+.5*ss(5,11,np.abs(y-6)*(y>6)+np.abs(y-6)*.52*(y<=6)) ;fh=1.75+.5*ss(5,11,np.abs(x))
    d=np.minimum(np.maximum(np.abs(x)-fl,np.abs(y+.6)-17.2),np.maximum(np.abs(y-6)-fh,np.abs(x)-10.3))
    for c in((0,17.0),(0,-18.),(-10.6,6),(10.6,6)):
        t=np.array([c[0],c[1]-6])/np.hypot(c[0],c[1]-6);s=np.array([-t[1],t[0]])
        for q,r in((np.array(c)+t*.6,1.45),(np.array(c)+s*1.7-t*.5,1.3),(np.array(c)-s*1.7-t*.5,1.3)): d=sm(d,circ(P,q,r),.7)
    return sm(d,circ(P,(0,6),3.1),.9)
def cross_sdf(P): return np.maximum(sm(cross_body(P),circ(P,CT,1.35),.7),-circ(P,CT,.75))

def chain_spec():
    """render script"""
    S=[]
    for d in range(5):
        S+=[('L',HM)]*10
        if d<4:S.append(('L',OF))
    return S,[OF,HM,HM,HM,OF]
def simulate(seed=2,secs=1.7):
    r=np.random.default_rng(seed);loop,tail=chain_spec();X=[];M=[];C=[];SP=[];EL=[];LINK=[]
    def node(m): X.append(None);M.append(m);return len(X)-1
    def bead(rad):
        a,b=node(.12*(rad/HM)**3),node(.12*(rad/HM)**3);L=2*(rad+HOOK);C.append((a,b,L,L));k=len(EL);EL.append(('bead',a,b,rad));SP.append(({a:.5,b:.5},rad,k));e=(rad+EC)/L
        SP.append(({a:.5+e,b:.5-e},.95,k));SP.append(({a:.5-e,b:.5+e},.95,k));return a,b
    def link(a,b,n):
        for i in range(n):
            c=b if i==n-1 else node(.05);C.append((a,c,.85,LK));LINK.append((a,c,i));a=c
            if i<n-1: SP.append(({c:1.},.75,-1))
    md=[node(.9) for _ in range(3)];k=len(EL);EL.append(('medal',*md));MNa=np.array(MN)
    for i,j in((0,1),(1,2),(0,2)): l=float(np.linalg.norm(MNa[i]-MNa[j]));C.append((md[i],md[j],l,l))
    A=np.linalg.inv(np.c_[MNa,np.ones(3)].T)
    for x in np.arange(-6,6.1,2.):
        for y in np.arange(-8,8.1,2.):
            if (x/6)**2+(y/8)**2<=1: w=A@np.array([x,y,1]);SP.append((dict(zip(md,w)),1.0,k))
    big=lambda q:q[1]>HM
    prev=md[0];pb=True;order=[md[0]]
    for q in loop:
        a,b=bead(q[1]);link(prev,a,3 if pb or big(q) else 1);prev=b;pb=big(q);order+=[a,b]
    link(prev,md[1],3);order.append(md[1]);prev=md[2];pb=True;tn=[md[2]]
    for q in tail:
        a,b=bead(q);link(prev,a,3 if pb or q>HM else 1);prev=b;pb=q>HM;tn+=[a,b]
    cr=[node(1.1) for _ in range(4)];link(prev,cr[0],3);k=len(EL);EL.append(('cross',*cr));cn=np.array(CN)
    for i in range(4):
        for j in range(i): l=float(np.linalg.norm(cn[i]-cn[j]));C.append((cr[i],cr[j],l,l))
    def cw(x,y): t=(y+19)/40.15;return {cr[0]:t,cr[1]:1-t,cr[3]:x/23,cr[2]:-x/23}
    for x,y in [(0,v) for v in np.arange(-18.5,19,2.)]+[(v,6) for v in(-11,-9,-7,-5,-3,3,5,7,9,11)]+[(-2,-18),(2,-18),(-10,8),(-10,4),(10,8),(10,4)]: SP.append((cw(x,y),1.0,k))
    n=len(X);X=np.zeros((n,3));M=np.array(M)

    adj={}
    for a,b,i in LINK: adj.setdefault(a,[]).append(b)
    def walk(a,stop):
        out=[a]
        while a!=stop:
            nx=[b for b in adj.get(a,[])] or [e[2] for e in EL if e[0]=='bead' and e[1]==a];a=nx[0];out.append(a)
        return out
    W=walk(md[0],md[1]);D=lambda a,b:next((hi for p,q,lo,hi in C if {p,q}=={a,b}));s=np.r_[0,np.cumsum([D(a,b) for a,b in zip(W,W[1:])])];s=s/s[-1]

    u=np.linspace(0,1,6001);ph=-np.pi/2-6*np.pi*u;tw=np.sin(np.pi*u)**.6;R=36-11*tw+6*np.sin(ph*.5+seed)*tw+4*np.sin(ph*1.7+2*seed)*tw
    path=np.stack([R*1.25*np.cos(ph)+tw*(13*np.sin(2*np.pi*u*1.5+seed)),58+R*.9*np.sin(ph)+tw*9*np.cos(2*np.pi*u*1.3+seed),7+34*np.sin(np.pi*u)+5*np.sin(4*ph)*tw],-1);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];want=sum(D(a,b) for a,b in zip(W,W[1:]))
    k=want/L[-1]*.985;path[:,:2]=(path[:,:2]-(0,22))*k+(0,22);L=L/L[-1]
    mt=np.array([[p[0],22+p[1],5.] for p in MN]);
    for i,a in enumerate(W): X[a]=[np.interp(s[i],L,path[:,j]) for j in range(3)]
    w=ss(.05,0,s)[:,None];X[W]=X[W]*(1-w)+w*(mt[0]+(X[W]-X[W[0]]));w=ss(.95,1,s)[:,None];X[W]=X[W]*(1-w)+w*(mt[1]+(X[W]-X[W[-1]]));X[md]=mt
    T=walk(md[2],cr[0]);t=np.r_[0,np.cumsum([D(a,b) for a,b in zip(T,T[1:])])];g=mt[2][1]+2.
    for a,q in zip(T[1:],t[1:]): X[a]=(0+.6*np.sin(q*.1),mt[2][1]-min(q,g+4),5.-max(0,q-g-4))
    top=X[cr[0]].copy()
    for a,c in zip(cr,CN): X[a]=top+(c[0],-1.,c[1]-CN[0][1])
    X+=r.normal(0,.25,X.shape)

    col=[];cid=[]
    for a,b,lo,hi in C:
        i=next((i for i,s_ in enumerate(col) if a not in s_ and b not in s_),len(col))
        if i==len(col): col.append(set())
        col[i]|={a,b};cid.append(i)
    cid=np.array(cid);CA=np.array([c[:2] for c in C]);CL=np.array([c[2:] for c in C]);G=[(CA[cid==i,0],CA[cid==i,1],CL[cid==i,0],CL[cid==i,1]) for i in range(len(col))]
    iw=1/M;ns=len(SP);Wt=np.zeros((ns,n));rad=np.zeros(ns);bod=np.zeros(ns,int)
    for i,(w_,q,b) in enumerate(SP):
        for a,v in w_.items(): Wt[i,a]+=v
        rad[i]=q;bod[i]=b if b>=0 else -2-i

    near=np.zeros((ns,ns),bool);nb=[set(np.nonzero(Wt[i])[0]) for i in range(ns)];Adj=np.eye(n,dtype=bool)
    for a,b,_,_ in C: Adj[a,b]=Adj[b,a]=True
    A2=(Adj.astype(int)@Adj.astype(int)@Adj.astype(int)@Adj.astype(int))>0;Wb=(Wt!=0).astype(int);near=(Wb@A2.astype(int)@Wb.T)>0
    solid=np.array([rad[i]>=HM for i in range(ns)]);ok=(bod[:,None]!=bod[None])&(~near|(solid[:,None]&solid[None]));I,J=np.nonzero(np.triu(ok,1));RS=(rad[I]+rad[J]);Wsq=(Wt**2*iw).sum(1)
    PIN=mt.copy();PIN[:,2]=1.2;H=1/2400;V=np.zeros_like(X);gz=np.array([0,0,-9810.])
    for step in range(int(secs/H)):
        tt=step*H;V+=gz*H;V*=(1-(1.2 if tt<.8 else 6. if tt<1.35 else 22.)*H);sp=np.linalg.norm(V,axis=1,keepdims=True);V*=np.minimum(1,900/np.maximum(sp,1e-9));X0=X.copy();X=X+V*H;S0=Wt@X0
        if step%6==0:
            S=Wt@X;m=((S[I]-S[J])**2).sum(1)<(RS+1.6)**2;Ia,Ja,Ra=I[m],J[m],RS[m]
        for it in range(7):
            for a,b,lo,hi in G:
                d=X[b]-X[a];l=np.sqrt((d*d).sum(1))+1e-12;c=np.where(l>hi,l-hi,np.where(l<lo,l-lo,0));k=(c/l/(iw[a]+iw[b]))[:,None]*d;X[a]+=iw[a][:,None]*k;X[b]-=iw[b][:,None]*k
            S=Wt@X;Q=np.zeros_like(S)
            if len(Ia):
                d=S[Ia]-S[Ja];l=np.sqrt((d*d).sum(1))+1e-12;c=np.minimum(l-Ra,0);h=c<0
                if h.any():
                    i,j=Ia[h],Ja[h];nrm=d[h]/l[h][:,None];lam=-c[h]/(Wsq[i]+Wsq[j])*.8;q=nrm*lam[:,None]
                    rel=(S[i]-S0[i])-(S[j]-S0[j]);rel-=nrm*(rel*nrm).sum(1)[:,None];rl=np.linalg.norm(rel,axis=1)+1e-12;q-=rel*(np.minimum(.35*-c[h]/rl,1)/(Wsq[i]+Wsq[j])*.5)[:,None];np.add.at(Q,i,q);np.add.at(Q,j,-q)
            y,z=-S[:,1]+LIP,S[:,2]+LIP;yy,zz=np.maximum(y,0),np.maximum(z,0);hy=np.hypot(yy,zz);sd=np.minimum(np.maximum(y,z),0)+hy-LIP;pen=sd-(rad-.22);h=pen<0
            if h.any():
                nr=np.zeros((h.sum(),3));o=hy[h]>1e-9;nr[:,1]=np.where(o,-yy[h]/np.maximum(hy[h],1e-9),-1.*(y[h]>z[h]));nr[:,2]=np.where(o,zz[h]/np.maximum(hy[h],1e-9),1.*(y[h]<=z[h]))
                q=-pen[h][:,None]*nr;rel=S[h]-S0[h];rel=rel-nr*(rel*nr).sum(1)[:,None];rl=np.linalg.norm(rel,axis=1)+1e-12;q-=rel*np.minimum(1.15*-pen[h]/rl+(rl<.0008),1)[:,None];Q[h]+=q/Wsq[h][:,None]*.8
            X+=iw[:,None]*(Wt.T@Q)
            if tt<.75: X[md]=PIN
        V=(X-X0)/H
        if step%800==0: print('t %.2f v %.1f'%(tt,np.abs(V).max()),X[cr[1]].round(1),X[md[2]].round(1),flush=True)
    S=Wt@X;d=np.linalg.norm(S[I]-S[J],axis=1)-RS;bb=solid[I]&solid[J];e=np.array([np.linalg.norm(X[a]-X[b])-np.clip(np.linalg.norm(X[a]-X[b]),lo,hi) for a,b,lo,hi in C])
    print('珠与珠最深互穿 %.3f mm  其它 %.3f  链长误差 %.3f  末速 %.1f mm/s'%(d[bb].min(),d.min(),np.abs(e).max(),np.abs(V).max()),'x',S[:,0].min().round(),S[:,0].max().round(),'y',S[:,1].min().round(),S[:,1].max().round(),'z',S[:,2].min().round(),S[:,2].max().round())
    return X,EL,LINK,md,cr
def frames(X,EL,LINK,md,cr):
    """render script"""
    r=np.random.default_rng(3);pf=lambda p,x0,x1,y0,y1:unit(np.cross(unit(x1-x0),unit(y1-y0)))
    nm=unit(np.cross(X[md[1]]-X[md[0]],(X[md[0]]+X[md[1]])/2-X[md[2]]));nc=unit(np.cross(X[cr[3]]-X[cr[2]],X[cr[0]]-X[cr[1]]));B=[e for e in EL if e[0]=='bead'];ax=np.array([unit(X[e[2]]-X[e[1]]) for e in B]);n=np.zeros((59,3))
    def run(idx,n0,n1):
        k=len(idx);N=[];v=n0
        for i in idx: v=unit(v-ax[i]*(v@ax[i]));N.append(v)
        if n1 is not None:
            e=unit(n1-ax[idx[-1]]*(n1@ax[idx[-1]]));a=np.arctan2(np.cross(N[-1],e)@ax[idx[-1]],N[-1]@e);a=(a+np.pi/2)%np.pi-np.pi/2
        else: a=0
        for j,i in enumerate(idx):
            t=a*(j+1)/k+r.normal(0,.16);n[i]=N[j]*np.cos(t)+np.cross(ax[i],N[j])*np.sin(t)
    run(list(range(54)),nm,nm);run(list(range(54,59)),nm,nc);NN={}
    for e,v in zip(B,n): NN[e[1]]=NN[e[2]]=v
    for a in md: NN[a]=nm
    for a in cr: NN[a]=nc
    out=[];i=0
    while i<len(LINK):
        k=1
        while i+k<len(LINK) and LINK[i+k][2]>0: k+=1
        n0,n1=NN[LINK[i][0]],NN[LINK[i+k-1][1]];n1=n1 if n0@n1>0 else -n1
        for j in range(k):
            a,b,_=LINK[i+j];t=unit(X[b]-X[a]);v=unit(n0*(1-(j+.5)/k)+n1*(j+.5)/k);v=unit(v-t*(v@t));v=np.cross(t,v) if j%2 else v;out.append((X[a],X[b],v,k,j))
        i+=k
    return n,out,nm,nc

def bead_mesh(rad,tile,rng):
    seg,q=40,24;h=.62;th0=np.arcsin(min(.99,(h+.34)/rad));th=np.linspace(th0,np.pi-th0,q);pr=[(h,rad*.72,.012),(h,rad*np.cos(th0)*.965,.03),(h+.10,rad*np.cos(th0)*1.0,.045)]+[(rad*np.sin(t),rad*np.cos(t),t/np.pi) for t in th];pr+=[(a,-b,1-v) for a,b,v in pr[:3][::-1]]
    a=np.linspace(0,2*np.pi,seg,endpoint=False);P=np.array([[(x*np.cos(t),x*np.sin(t),z) for t in a] for x,z,_ in pr]);d=unit(P);k=1+.016*(fbm(d*1.3+rng.uniform(0,99,3),2)-.5)*2;P=P*k[...,None];P[...,2]*=rng.uniform(.955,1.0);P[...,:2]*=rng.uniform(.99,1.012)
    tx,ty=tile%4,tile//4;F=[];U=[];V=P.reshape(-1,3);uo=lambda u:(tx+.5/512+u*(1-1/512))/4;vo=lambda v:1-(ty+.01+v*.98)/8
    for i in range(len(pr)-1):
        for j in range(seg):
            k2=(j+1)%seg;F.append((i*seg+j,(i+1)*seg+j,(i+1)*seg+k2,i*seg+k2));U+=[(uo(j/seg),vo(pr[i][2])),(uo(j/seg),vo(pr[i+1][2])),(uo((j+1)/seg),vo(pr[i+1][2])),(uo((j+1)/seg),vo(pr[i][2]))]
    return V,F,U,0
def eye_mesh(rad,s,rng):
    """render script"""
    a0=np.radians(rng.uniform(-6,6));t=np.linspace(-np.pi/2+.30,-np.pi/2+2*np.pi-.16,30);E=EYE*rng.uniform(.96,1.04);c=np.stack([E*np.cos(t),0*t,rad+EC+E*np.sin(t)],-1);c[:,1]=np.linspace(-.10,.13,30)
    neck=np.array([(0,0,rad*.6),(0,0,rad*.93),(0,-.02,rad-.03)]);p=np.concatenate([neck,c]);p[:,0]*=np.cos(a0);V,F,U=tube(p,WR,seg=10,n0=(0,1,0))
    if s<0: V=V*(-1,1,-1)
    return V,F,U,1
def ring_mesh(v,rng):
    """render script"""
    t=np.linspace(0,2*np.pi,34,endpoint=False)+.3;w=rng.uniform(.88,.99);p=np.stack([0*t,w*np.cos(t),RING*np.sin(t)],-1);g=rng.uniform(.05,.16);i=np.arange(34);cut=t[-1];p[:,0]+=np.linspace(-g/2,g/2,34);V,F,U=tube(np.concatenate([p,p[:1]+(g*.9,.035,.0)]),WR*.97,seg=10,n0=(1,0,0));return V,F,U,1
PPC,PPM=27.,50.
CELL={'cross':((-14.,-21.),0,0),'crossb':((-14.,-21.),1,0),'medal':((-10.,-13.),2,0),'medalb':((-10.,-13.),2,1)}
def plate(name,sdf,box_,half,H,ppm,org,rel,bev=.55,cell=.26):
    """render script"""
    P,F,rim,d=lattice(sdf,box_,cell);n=len(P);k=np.clip(-d/bev,0,1);pr=.42+.58*np.sqrt(np.maximum(0,1-(1-k)**2));V=[];FF=[];U=[]
    for s,key in((1,'f'),(-1,'b')):
        x=P[:,0]*s;im=H[key];h=samp(im,(x-org[0])*ppm-.5,im.shape[0]-(P[:,1]-org[1])*ppm-.5)*ss(0,.8,-d);V.append(np.c_[P,s*(half*pr+h)])
    uv=[np.c_[(P[:,0]*s-org[0])*ppm,(P[:,1]-org[1])*ppm] for s in(1,-1)]
    for f in F: FF.append(f);U+=[rel['f'](uv[0][i]) for i in f]
    for f in F: g=f[::-1];FF.append(tuple(i+n for i in g));U+=[rel['b'](uv[1][i]) for i in g]
    for a,b in rim: FF.append((b,a,a+n,b+n));U+=[rel['f'](uv[0][b]),rel['f'](uv[0][a]),rel['f'](uv[0][a]),rel['f'](uv[0][b])]
    return np.concatenate(V),FF,U,0

def bead_atlas():
    """render script"""
    from PIL import Image
    r=np.random.default_rng(21);w,h=512,256;A=np.zeros((h*8,w*4,3),np.float32);R=np.zeros((h*8,w*4),np.float32);N=np.zeros((h*8,w*4,3),np.uint8);u,v=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h);v=(v-.01)/.98
    th=v.clip(0,1)*np.pi;a=u*2*np.pi;S=np.stack([np.sin(th)*np.cos(a),np.sin(th)*np.sin(a),np.cos(th)],-1)
    for t in range(32):
        rad=OF if t>=26 else HM;P=S*rad;q,_=np.linalg.qr(r.normal(size=(3,3)));g=P@q if r.random()<.35 else P@np.array([[1,0,0],[0,1,0],[0,0,1]]);off=r.uniform(0,200,3)
        wv=g+2.6*(np.stack([fbm(g*(.30,.30,.12)+off+k*31,3) for k in range(3)],-1)-.5)*(1.,1.,.2);d=np.hypot(wv[...,0]-r.uniform(-9,9),wv[...,1]-r.uniform(3,10));ring=fbm(np.stack([d*1.5,d*0+off[0],wv[...,2]*.03],-1),3)
        st=fbm(np.stack([d*.75+off[1],wv[...,2]*.05,d*0+off[2]],-1),3,.6);dark=ss(r.uniform(.50,.60),r.uniform(.66,.74),st);thin=ss(.60,.70,ring);fib=fbm(g*(7,7,.55)+off,3);pore=ss(.70,.80,vnoise(g*(9,9,1.1)+off))*ss(.35,.6,vnoise(g*.7+off))
        base=np.array([.300,.128,.043])*r.uniform(.78,1.15)*np.array([1,r.uniform(.94,1.06),r.uniform(.85,1.1)]);c=base*(1+.55*(fib-.5))[...,None]*(1-.40*thin)[...,None];hd=np.array([.052,.021,.0095]);c=c*(1-.86*dark[...,None])+hd*.86*dark[...,None];c*=(1-.50*pore)[...,None]
        hole=np.maximum(ss(.20,.085,v),ss(.80,.915,v));hole=np.clip(hole*(.72+.9*(fbm(P*1.6+off,3)-.3)),0,1);c=c*(1-.80*hole[...,None])+np.array([.016,.0105,.007])*.8*hole[...,None]
        film_=fbm(P*.55+off+7,4);c*=(.80+.36*film_)[...,None];wear=ss(.56,.68,fbm(P*.42+off+3,3))*(1-hole);c=c*(1+.20*wear[...,None])

        ht=-.010*pore-.004*(fib-.5)-.006*thin
        for _ in range(r.integers(3,9)):
            p=unit(r.normal(size=3))*rad;q2=np.linalg.norm(P-p,axis=-1);s=r.uniform(.10,.38);m=np.exp(-(q2/s)**2);ht-=m*r.uniform(.01,.04);c*=(1-.35*m)[...,None]
        sc=np.zeros_like(u)
        for _ in range(r.integers(7,16)):
            nn=unit(r.normal(size=3));o=r.uniform(-.8,.8)*rad;p=unit(np.cross(nn,r.normal(size=3)))*rad;m=np.exp(-((P@nn-o)/r.uniform(.018,.04))**2)*ss(r.uniform(.8,2.6),.3,np.linalg.norm(P-p,axis=-1));sc=np.maximum(sc,m)
        ht-=.007*sc;c=c*(1-.25*sc[...,None])+.25*sc[...,None]*np.array([.33,.19,.09])
        ro=.27+.16*(film_-.4)-.05*wear+.36*hole+.20*pore+.16*sc+.10*dark*0+.10*ss(.5,.7,fbm(P*2.4+off,3));y,x=(t//4)*h,(t%4)*w
        gx=np.gradient(ht,axis=1)/(2*np.pi*rad*np.maximum(np.sin(th),.12)/w);gy=np.gradient(ht,axis=0)/(np.pi*rad/h);n=np.stack([-gx,gy,np.ones_like(gx)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);A[y:y+h,x:x+w]=c;R[y:y+h,x:x+w]=ro;N[y:y+h,x:x+w]=((n*.5+.5)*255+.5).clip(0,255)
    Image.fromarray((srgb(A)*255+.5).astype(np.uint8)).save(TMP+'/bead_col.jpg',quality=93,subsampling=0);Image.fromarray((R.clip(0,1)*255).astype(np.uint8)).save(TMP+'/bead_rgh.jpg',quality=92);Image.fromarray(N).save(TMP+'/bead_nrm.jpg',quality=94,subsampling=0)
def text_ring(shape,ppm,org,txt,a,b,size,start,flip=False):
    from PIL import Image,ImageDraw,ImageFont
    h,w=shape;im=Image.new('L',(w,h));f=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf',int(size*ppm*4/3));ang=start
    for ch in txt:
        cw=f.getlength(ch)/ppm;g=Image.new('L',(int(cw*ppm)+40,int(size*ppm*2)),0);ImageDraw.Draw(g).text((20,g.height/2),ch,255,f,anchor='lm');ds=np.hypot(a*np.sin(ang),b*np.cos(ang));ang-=cw/2/ds;x,y=a*np.cos(ang),b*np.sin(ang);rot=np.degrees(np.arctan2(y/b**2,x/a**2))-90;g=g.rotate(rot,Image.BICUBIC,expand=True);px,py=(x-org[0])*ppm-g.width/2,h-(y-org[1])*ppm-g.height/2;im.paste(255,(int(px),int(py)),g);ang-=(cw/2+.13)/ds
    return np.asarray(im,np.float32)/255
def grid(shape,ppm,org): h,w=shape;return np.stack(np.meshgrid((np.arange(w)+.5)/ppm+org[0],(h-np.arange(h)-.5)/ppm+org[1]),-1).astype(np.float32)
def dome(d,r,h): return h*np.sqrt(np.clip(1-(1-np.clip(-d/r,0,1))**2,0,1))
def cap(P,a,b,ra,rb):
    a,b=np.array(a),np.array(b);t=np.clip(((P-a)@(b-a))/((b-a)@(b-a)),0,1);return np.linalg.norm(P-a-t[...,None]*(b-a),axis=-1)-(ra+(rb-ra)*t)
def reliefs():
    from PIL import Image
    from scipy.ndimage import gaussian_filter as G
    r=np.random.default_rng(8);out={}

    sh=(1134,756);P=grid(sh,PPC,(-14,-21));d=cross_body(P);x,y=P[...,0],P[...,1];ins=ss(.62,.80,-d);h=-.26*ins;s_=np.where((np.abs(x)<2.4)&((y<2.6)|(y>9.4)),y,x);t_=np.where((np.abs(x)<2.4)&((y<2.6)|(y>9.4)),x,y-6)
    vine=np.abs(t_-.62*np.sin(s_*1.55))-.17;leaf=np.minimum.reduce([np.hypot((np.mod(s_*1.55/np.pi+k,1)-.5)*np.pi/1.55*.9,t_-q)-.42 for k,q in((.5,.0),(.0,.0))]);b=np.maximum(dome(vine,.17,.16),dome(leaf+.10,.3,.12))*ins*(circ(P,(0,6),3.)>0);h=h+b
    dc=circ(P,(0,6),2.55);a=np.arctan2(y-6,x);h=np.where(dc<0,-.20,h);h=np.maximum(h,np.where(dc<0,-.2+dome(np.maximum(dc+.15,np.hypot(x,y-6)*np.abs(np.sin(a*8))-.30),.22,.17),-9));h=np.maximum(h,-.2+dome(circ(P,(0,6),.95),.95,.34));h=np.maximum(h,-.16+dome(np.abs(dc)-.17,.17,.18)*(dc<.4))
    sc=box(P,(0,12.6),(1.75,.85),.25);h=np.where(sc<0,.02+dome(sc,.2,.05),h);tx=text_ring(sh,PPC,(-14,-21),'INRI',400,400,1.05,np.pi/2)*0
    from PIL import ImageDraw,ImageFont
    im=Image.new('L',(sh[1],sh[0]));ImageDraw.Draw(im).text((14*PPC,sh[0]-(12.6+21)*PPC),'INRI',255,ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf',int(1.55*PPC)),anchor='mm');h=h+.11*np.asarray(im)/255.
    hb=-.0*x+np.where(ins>0,-.16*ins,0)+.05*ins*(fbm(np.stack([x*2.2,y*2.2,0*x],-1),3)-.5)
    out['cross']=(G(h,1.5),d,PPC,P);Pb=P*(-1,1);out['crossb']=(G(hb,1.5),cross_body(Pb),PPC,P)

    sh=(1300,1000);P=grid(sh,PPM,(-10,-13));d=ell(P,7.,8.9);x,y=P[...,0],P[...,1];rim=dome(np.abs(d+.38)-.36,.36,.30);h=-.12*ss(.7,.9,-d)+rim;bead_=np.abs(d+1.95)-.05;h=np.maximum(h,-.12+dome(bead_,.07,.08))
    h=h+.17*text_ring(sh,PPM,(-10,-13),'RUEGA · POR · NOSOTROS',5.55,7.4,.92,np.radians(166))*1
    f=np.full(sh,-9.)
    for e in(.0,):
        A=np.arctan2(y+.4,x);rr=np.hypot(x,y+.4)
        for q in np.linspace(-150,-30,13): f=np.maximum(f,-.12+dome(np.maximum(cap(P,(np.sign(np.cos(np.radians(q)))*2.0,.2),(np.sign(np.cos(np.radians(q)))*2.0+3.2*np.cos(np.radians(q)),.2+4.2*np.sin(np.radians(q))),.05,.11),d+2.1),.10,.10))
    man=np.maximum(np.minimum(cap(P,(0,3.),(0,-4.7),.95,2.05),cap(P,(0,1.9),(0,-1.),1.5,1.7)),-(y+5.1));fold=.09*np.sin(x*5.2/(1+.11*(3-y))+.35*np.sin(y*.9))*ss(2.4,.5,y);f=np.maximum(f,np.where(man<0,-.05+dome(man,1.3,.50)+fold,-9))
    for s in(-1,1): f=np.maximum(f,.02+dome(cap(P,(s*.9,1.9),(s*2.05,.35),.62,.42),.5,.40)-.0)
    for s in(-1,1): f=np.maximum(f,.05+dome(cap(P,(s*2.05,.35),(s*2.35,-.05),.24,.15),.24,.22))
    hd=ell(P-(0,3.55),.98,1.22);f=np.maximum(f,np.where(hd<0,.05+dome(hd,.9,.52),-9));fc=ell(P-(0,3.42),.52,.74);f=f-.17*ss(.06,-.10,fc)
    for k in range(9): q=np.radians(20+k*17.5);f=np.maximum(f,-.12+dome(circ(P,(1.95*np.cos(q),3.55+1.95*np.sin(q)),.13),.13,.14))
    gl=cap(P,(-1.9,-5.1),(1.9,-5.1),.38,.38);f=np.maximum(f,-.05+dome(gl,.38,.26));f=np.where(d<-1.9,f,-9);h=np.maximum(h,f);out['medal']=(G(h,2.6),d,PPM,P)
    b=-.12*ss(.7,.9,-d)+rim
    for k in range(12): q=k*np.pi/6+np.pi/12;c=(5.35*np.cos(q),7.1*np.sin(q));a=np.arctan2(y-c[1],x-c[0]);rr=np.hypot(x-c[0],y-c[1]);b=np.maximum(b,-.12+dome(rr-(.24+.17*np.cos(5*a)),.25,.16))
    M=np.minimum.reduce([cap(P,p,q,w,w) for p,q,w in(((-2.4,-3.2),(-2.1,.9),.27),((2.4,-3.2),(2.1,.9),.27),((-2.1,.9),(0,-2.4),.30),((2.1,.9),(0,-2.4),.30),((-3.,1.6),(3.,1.6),.22),((0,1.6),(0,5.4),.26),((-1.5,4.1),(1.5,4.1),.26),((-3.,-3.3),(-1.8,-3.3),.2),((1.8,-3.3),(3.,-3.3),.2))]);b=np.maximum(b,-.12+dome(M,.26,.24));out['medalb']=(G(b,2.6),d,PPM,P)

    AW,AH=2512,2600;col=np.zeros((AH,AW,3),np.float32)+.12;ro=np.zeros((AH,AW),np.float32)+.5;nr=np.zeros((AH,AW,3),np.uint8)+np.array([128,128,255],np.uint8);H={};UVF={}
    pos={'cross':(0,0),'crossb':(756,0),'medal':(1512,0),'medalb':(1512,1300)}
    for i,(k,(h,d,ppm,P)) in enumerate(out.items()):
        x,y=P[...,0],P[...,1];q=np.stack([x,y,0*x+i*40],-1);h=h*(1-.35*ss(.45,.7,fbm(q*.35,2)));mac=G(h,.16*ppm);fine=h-mac;cav=h-G(h,.30*ppm);hi=ss(.0,.09,cav);lo=ss(-.005,-.085,cav);edge=ss(.7,.12,np.maximum(-d,0));pol=np.clip(np.maximum(hi,edge*.8)*(.55+.8*fbm(q*.8,3)),0,1)
        tar=np.clip(lo*1.05+.42*ss(.42,.68,fbm(q*.6+9,4)),0,1)*(1-.75*pol);cl=np.array([.47,.425,.34])*(1-tar[...,None])+np.array([.035,.028,.021])*tar[...,None];cl=cl*(1-pol[...,None]*.6)+np.array([.66,.61,.52])*pol[...,None]*.6;cl*=(.86+.28*fbm(q*3.1,3))[...,None];rg=.36+.30*tar-.13*pol+.12*(fbm(q*2.2+5,4)-.5)
        s=np.zeros_like(x)
        for _ in range(150):
            a=r.uniform(0,np.pi);c=(r.uniform(x.min(),x.max()),r.uniform(y.min(),y.max()));dx,dy=x-c[0],y-c[1];l=r.uniform(.4,4.);al=dx*np.cos(a)+dy*np.sin(a);pe=-dx*np.sin(a)+dy*np.cos(a)+al*al*r.uniform(-.03,.03);s=np.maximum(s,np.exp(-(pe/r.uniform(.016,.034))**2)*ss(l,l*.6,np.abs(al))*r.uniform(.3,1))
        pit=np.zeros_like(x)
        for _ in range(170):
            c=(r.uniform(x.min(),x.max()),r.uniform(y.min(),y.max()));pit=np.maximum(pit,np.exp(-(((x-c[0])**2+(y-c[1])**2)/r.uniform(.035,.13)**2)**1.4)*r.uniform(.3,1))
        fine=fine-.010*s*(1-lo)-.022*pit+.010*(fbm(q*5,3)-.5);rg=rg+.10*s+.15*pit;cl*=(1-.45*pit)[...,None];X0,Y0=pos[k];a,b=h.shape;col[Y0:Y0+a,X0:X0+b]=cl;ro[Y0:Y0+a,X0:X0+b]=rg;nr[Y0:Y0+a,X0:X0+b]=nmap(fine,ppm);H[k]=mac
        UVF[k]=(lambda X0,Y0,a:(lambda p:((p[0]+X0)/AW,1-(Y0+a-p[1])/AH)))(X0,Y0,a)
    from PIL import Image
    Image.fromarray((srgb(col)*255).astype(np.uint8)).save(TMP+'/metal_col.jpg',quality=92,subsampling=0);Image.fromarray((ro.clip(.05,1)*255).astype(np.uint8)).save(TMP+'/metal_rgh.jpg',quality=92);Image.fromarray(nr).save(TMP+'/metal_nrm.jpg',quality=89,subsampling=0);return H,UVF
def rotm(x,y,z): return np.stack([x,y,z],1)
def prep():
    os.makedirs(TMP,exist_ok=True)
    if not os.path.exists(TMP+'/sim.npz') or 'sim' in sys.argv:
        X,EL,LINK,md,cr=simulate();np.savez(TMP+'/sim.npz',X=X,J=json.dumps([EL,LINK,md,cr]))
    z=np.load(TMP+'/sim.npz');X=z['X'];EL,LINK,md,cr=json.loads(str(z['J']));n,links,nm,nc=frames(X,EL,LINK,md,cr)
    if 'notex' not in sys.argv or not os.path.exists(TMP+'/bead_col.jpg'): bead_atlas()
    H,UV=reliefs();cross=plate('cross',cross_sdf,(-14,-21,14,22),.95,{'f':H['cross'],'b':H['crossb']},PPC,(-14,-21),{'f':UV['cross'],'b':UV['crossb']});medal=plate('medal',medal_sdf,(-8,-12.5,8,10.5),.85,{'f':H['medal'],'b':H['medalb']},PPM,(-10,-13),{'f':UV['medal'],'b':UV['medalb']},cell=.2)
    rng=np.random.default_rng(77);D={'cross':join([cross]),'medal':join([medal])};T=[];ti=list(rng.permutation(26))+list(rng.permutation(26))+list(rng.permutation(26));to=[26,27,28,29,30,31]*2;S=[]
    def bd(rad): t=to.pop() if rad>HM else int(ti.pop());return join([bead_mesh(rad,t,rng),eye_mesh(rad,1,rng),eye_mesh(rad,-1,rng)])
    for i,e in enumerate(e for e in EL if e[0]=='bead'):
        a,b=X[e[1]],X[e[2]];zz=unit(b-a);yy=n[i];xx=np.cross(yy,zz);k='bead_%02d'%(i+1);D[k]=bd(e[3]);S.append((k,k,((a+b)/2).tolist(),rotm(xx,yy,zz).tolist(),'天主经大珠' if e[3]>HM else '圣母经小珠'))
    for i,(a,b,v,k,j) in enumerate(links):
        zz=unit(b-a);xx=np.cross(v,zz);kk='link_%03d'%(i+1);D[kk]=join([ring_mesh(0,rng)]);S.append((kk,kk,((a+b)/2).tolist(),rotm(xx,v,zz).tolist(),'跳环'))
    xx=unit(X[md[1]]-X[md[0]]);yy=np.cross(nm,xx);mm=np.array(MN).mean(0);S.append(('medal','medal',(X[md].mean(0)-xx*mm[0]-yy*mm[1]).tolist(),rotm(xx,yy,nm).tolist(),'圣母小牌'))
    yy=unit(X[cr[0]]-X[cr[1]]);xx=np.cross(yy,nc);S.append(('cross','cross',(X[cr[0]]-yy*CN[0][1]).tolist(),rotm(xx,yy,nc).tolist(),'十字架'))

    W=[];pz=[0.];par=[None]
    def add(name,mesh,length,kind): W.append((name,mesh,par[0],pz[0],kind));par[0]=name;pz[0]=-length
    def lk(k,alt): m='sw_link_%02d'%len([w for w in W if 'link' in w[0]]);v,f,u,q=ring_mesh(0,rng);v=v@np.array([[0,-1,0],[1,0,0],[0,0,1.]]) if alt else v;D[m]=join([(v-(0,0,LK/2),f,u,q)]);add('swing_'+m[3:],m,LK,'link')
    def b_(rad,i): m='sw_bead_%02d'%i;V,F,U,M=bd(rad);L=rad+HOOK;D[m]=(V-(0,0,L),F,U,M);add('swing_bead_%02d'%i,m,2*L,'bead')
    q=[OF]+[HM]*10
    for i,rad in enumerate(q):
        if i==1:[lk(0,j%2) for j in range(3)]
        elif i>1: lk(0,0)
        b_(rad,i+1)
    [lk(0,j%2) for j in range(3)];V,F,U,M=D['medal'];D['sw_medal']=((V-(MN[0][0]*0,MN[0][1],0))@np.array([[1,0,0],[0,0,1.],[0,-1,0]]),F,U,M)

    a=np.array(MN[0]);b=np.array(MN[2]);d=b-a;an=np.arctan2(d[0],-d[1]);c,s=np.cos(-an),np.sin(-an);V2=V.copy();V2[:,:2]=(V[:,:2]-a)@np.array([[c,s],[-s,c]]);D['sw_medal']=(V2@np.array([[1,0,0],[0,0,1.],[0,-1,0]]),F,U,M);add('swing_medal','sw_medal',float(np.hypot(*d)),'medal')
    for i,rad in enumerate([OF,HM,HM,HM,OF]):
        [lk(0,j%2) for j in range(3 if i in(0,1,4) else 1)];b_(rad,12+i)
    [lk(0,j%2) for j in range(3)];V,F,U,M=D['cross'];D['sw_cross']=((V-(0,CN[0][1],0))@np.array([[1,0,0],[0,0,1.],[0,-1,0]]),F,U,M);add('swing_cross','sw_cross',40,'cross')
    np.savez(NPZ,S=json.dumps(S),W=json.dumps(W),**pack(D));print('面',sum(len(D[s[1]][1]) for s in S),sum(len(D[w[1]][1]) for w in W))

def build():
    import bpy,subprocess
    from mathutils import Matrix,Vector
    if not os.path.exists(NPZ) or 'prep' in os.environ.get('ROSARY',''): subprocess.run(['python3',os.path.abspath(__file__),'prep'],check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);Z=np.load(NPZ);S=json.loads(str(Z['S']));W=json.loads(str(Z['W']));U=lambda t:TMP+'/'+t
    w=NT('念珠_橄榄木');w.l(w.img(U('bead_col.jpg')).outputs[0],w.b.inputs['Base Color']);w.set(Roughness=w.img(U('bead_rgh.jpg'),True).outputs[0],Normal=w.normal(U('bead_nrm.jpg'),1.),IOR=1.5,Coat_Weight=.22,Coat_Roughness=.16)
    m=NT('念珠_旧银牌');m.l(m.img(U('metal_col.jpg')).outputs[0],m.b.inputs['Base Color']);m.set(Roughness=m.img(U('metal_rgh.jpg'),True).outputs[0],Normal=m.normal(U('metal_nrm.jpg'),1.),Metallic=1.)
    k=NT('念珠_旧银丝');g=k.n('TexCoord').outputs['Object'];o=k.n('ObjectInfo').outputs['Random'];q=k.n('TexNoise',noise_dimensions='4D');q.inputs['Scale'].default_value=1100;q.inputs['Detail'].default_value=4;k.l(g,q.inputs['Vector']);k.l(k.math('MULTIPLY',o,40.),q.inputs['W']);r=k.n('ValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[0].color=(.09,.072,.052,1);r.color_ramp.elements[1].position=.60;r.color_ramp.elements[1].color=(.56,.51,.42,1);k.l(q.outputs[0],r.inputs[0]);k.set(Base_Color=r.outputs[0],Metallic=1.,Roughness=k.math('SUBTRACT',.56,k.math('MULTIPLY',q.outputs[0],.42)))
    M={'wood':w.m,'plate':m.m,'wire':k.m}
    def col(n): c=bpy.data.collections.new(n);bpy.context.scene.collection.children.link(c);e=bpy.data.objects.new(n,None);e.empty_display_size=.01;c.objects.link(e);return c,e
    c,root=col('rosary')
    for n,me,loc,R,kind in S:
        ob=bpy.data.objects.new('rosary_'+n,b_mesh(Z,me,[M['plate']] if n in('medal','cross') else [M['wood'],M['wire']]));c.objects.link(ob);ob.parent=root;ob.matrix_local=Matrix.Translation(Vector(loc)*.001)@Matrix(R).to_4x4();ob['件']=kind
    c,root=col('rosary_swing');D={}
    for n,me,p,z,kind in W:
        ob=bpy.data.objects.new(n,b_mesh(Z,me,[M['plate']] if kind in('medal','cross') else [M['wood'],M['wire']]));c.objects.link(ob);ob.parent=D[p] if p else root;ob.location=(0,0,z*.001);D[n]=ob
    b_save(os.path.join(HERE,'..','rosary.blend'));l=os.path.join(HERE,'..','rosary_swing.blend')
    if not os.path.lexists(l): os.symlink('rosary.blend',l)
if 'prep' in sys.argv: prep()
elif 'lib' in sys.argv: pass
elif __name__=='__main__' or 'bpy' in sys.modules: build()
