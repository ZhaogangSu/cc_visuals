"""render script"""
import numpy as np,sys,os,subprocess
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import pattern
RHO=.78
def topo(d,Bb=1.6e-4):
    X,F,Q,P,TAG=d['X'],d['F'],d['Q'],d['P'],d['TAG'];n=len(X)
    ed={};dg=[]
    for f,q in zip(F,Q):
        for k in range(4):
            i,j=f[k],f[(k+1)%4];ed.setdefault((min(i,j),max(i,j)),[]).append(np.hypot(*(q[k]-q[(k+1)%4])))
        dg+= [(f[0],f[2],np.hypot(*(q[0]-q[2]))),(f[1],f[3],np.hypot(*(q[1]-q[3])))]
    E=list(ed);El=[np.mean(ed[e]) for e in E];Ec=[1e-6]*len(E)
    for i,j,l in dg: E.append((i,j));El.append(l);Ec.append(.008)
    A=np.zeros(n);a=lambda q:abs((q[2]-q[0])[0]*(q[3]-q[1])[1]-(q[2]-q[0])[1]*(q[3]-q[1])[0])/2
    stiff=np.ones(n)
    for f,q in zip(F,Q): A[f]+=a(q)/4
    m=A*RHO

    for G in(d['GR'],d['GL']): stiff[G[:,:5]]=3
    for G in(d['UR'],d['UL']): stiff[G[:,:14]]=3
    stiff[d['CO']]=4;m[d['CO']]*=1.7
    for G in(d['GR'],d['GL'],d['B']): stiff[G[:4]]=2;m[G[:4]]*=1.7
    for S in(d['SR'],d['SL']): stiff[S[-5:]]=2.2;m[S[-5:]]*=1.7
    for G in(d['UR'],d['UL'],d['BU']): stiff[G[-3:]]=np.maximum(stiff[G[-3:]],2)
    for S in(d['SR'],d['SL']): stiff[S[1:5]]=2.5
    stiff[d['CR']]=.15
    adj=[[] for _ in range(n)];vf=[set() for _ in range(n)]
    for k,f in enumerate(F):
        for i in f: vf[i].add(k)
    for (i,j) in ed: adj[i].append(j);adj[j].append(i)
    B=[];Bl=[];Bc=[];CRS=set(d['CR'].tolist())
    for v in range(n):
        N=adj[v];
        def fc(j): return vf[v]&vf[j]
        done=set()
        for a_ in N:
            for b_ in N:
                if a_<b_ and not(fc(a_)&fc(b_)):
                    if len(N)==4 or (len(N)==3 and len(vf[v])==2 and len(fc(a_))==1 and len(fc(b_))==1):
                        l=.5*(El_[(min(a_,v),max(a_,v))]+El_[(min(b_,v),max(b_,v))]) if 0 else .5*(np.mean(ed[(min(a_,v),max(a_,v))])+np.mean(ed[(min(b_,v),max(b_,v))]))
                        k=Bb*stiff[v]/l**2;r=0
                        if TAG[v] in(1,3) or TAG[a_] in(1,3) or TAG[b_] in(1,3):
                            r=np.linalg.norm(X[a_]+X[b_]-2*X[v]);r=r if r>.0025 else 0;r=min(r,.021);r=0 if v in CRS else r
                        B.append((a_,v,b_));Bl.append(r);Bc.append(1/k)

    from scipy.spatial import cKDTree
    body=np.array([i for i in range(n) if TAG[i]==0]);kt=cKDTree(X[body]);NT=0;cof=set()
    for i in list(np.where(TAG==1)[0])+sorted(cof):
        l,j=kt.query(X[i])
        if i in cof and l>.05: continue
        E.append((i,body[j]));El.append(max(.0065,min(l,.012)));Ec.append(.02);NT+=1
    CO=d['CO'];m_=CO.shape[1];NT0=len(E)-NT;pre=[]
    def link(i,j,c): pre.append((i,j,np.linalg.norm(X[i]-X[j]),c))
    for i in range(m_):
        for a_,b_ in((0,5),(0,9),(1,7),(2,9),(3,6)): link(CO[a_,i],CO[b_,i],.004)
        for a_,b_ in((0,9),(3,9),(9,3)):
            if i+3<m_: link(CO[a_,i],CO[b_,i+3],.01)
    BU=d['BU'];c0=BU.shape[1]//2
    for i in range(-8,9): link(CO[9,m_//2+i],BU[-5,c0+i],.03);link(CO[4,m_//2+i],BU[-4,c0+i],.03)
    for k,(i,j,l,c) in enumerate(pre): E.insert(NT0+k,(i,j));El.insert(NT0+k,l);Ec.insert(NT0+k,c)
    T=[]
    for k,f in enumerate(F): T+= [(f[0],f[1],f[2]),(f[0],f[2],f[3])] if k%2 else [(f[0],f[1],f[3]),(f[1],f[2],f[3])]
    return dict(W=1/m,E=np.array(E),El=np.array(El),Ec=np.array(Ec),B=np.array(B),Bl=np.array(Bl),Bc=np.array(Bc),T=np.array(T),m=m,NT=NT,SL=np.repeat((P==3)|(P==4),2))
def run(X,t,chair,seg,G=None,Vel=None,th=.0048,muc=1.1,mus=.35,sub=16,hold=(),rch=.0055,tag=''):
    f4=lambda a:np.asarray(a,np.float32).ravel();i4=lambda a:np.asarray(a,np.int32).ravel();p='/tmp/claude-0/s/901010009134/scratchpad/n22/cc/_%s'%(tag or os.getpid())
    with open(p+'.in','wb') as h:
        for a in(f4([th,muc,mus,sub,rch,t['NT'],2.4]),f4(X),f4(t['W']),i4(t['E']),f4(t['El']),f4(t['Ec']),i4(t['B']),f4(t['Bl']),f4(t['Bc']),i4(t['T']),f4(chair),f4(seg),f4(G if G is not None else []),f4(Vel if Vel is not None else []),i4(hold),i4(t['T'][t['SL']])): h.write(np.int64(a.size).tobytes());h.write(a.tobytes())
    subprocess.run(['nice','-n','3',os.environ.get('CLOTH','./cloth'),p+'.in',p+'.out'],check=True);A=np.fromfile(p+'.out',np.float32).reshape(-1,len(X),3);os.remove(p+'.in');os.remove(p+'.out');return A
def chair(p): c=np.load(p).copy();c[...,:2]*=-1;return c.reshape(-1,3)
VARL=float(os.environ.get('VARL',5))
BUILD=dict(lift=.66,cy=-.242,cx=.0,b=.125)
def place(X,roll=9.,yaw=-9.,dx=.075):

    c=np.array([0,-.27,1.4]);r,y=np.radians(roll),np.radians(yaw);Ry=np.array([[np.cos(r),0,np.sin(r)],[0,1,0],[-np.sin(r),0,np.cos(r)]]);Rz=np.array([[np.cos(y),-np.sin(y),0],[np.sin(y),np.cos(y),0],[0,0,1]]);return (X-c)@(Rz@Ry).T+c+[dx,0,0]
if __name__=='__main__':
    mode=sys.argv[1];C=chair(sys.argv[2])
    if mode=='drop':
        out=sys.argv[3];sd=int(sys.argv[4]) if len(sys.argv)>4 else 0
        d=pattern.build(**BUILD);t=topo(d);X=d['X'];rng=np.random.default_rng(sd);X=X+rng.normal(0,.0004,X.shape)

        n=len(X);g=np.zeros((2,n,3))
        for A,ax,ay in(('R',5,3.0),('L',-VARL,11)):
            sg=1 if A=='R' else -1;M=d['G'+A];J,I=np.mgrid[0:M.shape[0],0:M.shape[1]];w=(1-I/M.shape[1])*(1-.8*J/pattern.JA);g[0][M]=np.stack([sg*ax*w,ay*w,0*w],-1);g[1][M]=g[0][M]*(.9 if A=='L' else 0)
        for A,v in(('SR',(1.,-1,0)),('SL',(3.5,11,2))): r=np.linspace(0,1,len(d[A]))[:,None,None];g[0][d[A]]=r*np.array(v);g[1][d[A]]=r*np.array(v)*(.8 if A=='SL' else 0)
        X=place(X)
        A=run(X,t,C,[[34,5,9.8,0,1,0,1,1],[22,4,9.8,1,1,0,1,1],[24,2.5,9.8,1,1,0,2,1],[66,2.0,9.8,-1,1,0,12,1],[34,5,9.8,-1,1,0,12,1]],g,hold=np.concatenate([d['CO'][0],d['BU'][-4:,8:-8].ravel()]),tag='drop'+os.path.basename(out))
        d['pid']=d.pop('P');np.savez_compressed(out,P=A[-2],drop=A[:-1:20],**d)
    else:
        z=np.load(sys.argv[3]);d={k:z[k] for k in z.files};t=topo({**d,'P':d['pid'],'X':pattern.build(**BUILD)['X']});X=d['P'];n=len(X)

        hz=np.clip((.95-X[:,2])/.5,0,1)[:,None];g=np.zeros((1,n,3));g[0]=hz*np.array([[5.2,-3.4,0]])
        A=run(X,t,C,[[9,.6,9.8,0,0,1.0,12,1],[5,.5,9.8,-1,0,0,12,1],[45,1.6,9.8,-1,1,0,12,1],[45,3.5,9.8,-1,1,0,12,1]],g,hold=np.concatenate([d['CO'][0],d['BU'][-4:,8:-8].ravel()]),tag='sway')
        np.savez_compressed(sys.argv[4],S=A[:90].astype(np.float32))
