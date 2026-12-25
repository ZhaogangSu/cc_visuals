"""render script"""
import numpy as np,os,sys,time
from scipy.spatial import cKDTree
H=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('TM_OUT',H+'/_tm')

J={'tissue1':(.20,.20,98,98,.0215,(1,1,.85),.0016,.04,.040,1,0),'tissue2':(.20,.20,98,98,.027,(1.15,.95,.8),.0016,.07,.042,2,0),'tissue3':(.20,.20,98,98,.037,(1.3,1,.62),.0015,.12,.036,3,0),
'tissue4':(.20,.20,98,98,.060,(1.25,1,.45),.0014,.2,.034,4,0),'tissue5':(.20,.14,98,70,.022,(1.7,.8,.75),.0016,.06,.034,5,0),
'candy1':(.085,.062,88,64,.021,(1.5,.8,.5),.0009,.03,.016,6,0),'candy2':(.085,.062,88,64,.015,(1.9,.8,.8),.0009,.03,.018,7,0),'candy3':(.085,.062,88,64,.0125,(1.1,1,.9),.0009,.03,.03,8,0),
'bag1':(.24,.165,120,82,.066,(1.0,1.2,.34),.0014,.03,.034,9,1),'bag2':(.24,.165,120,82,.052,(1.05,1.25,.55),.0014,.03,.045,10,1)}
def noise2(ny,nx,g,k):
    from PIL import Image
    return np.asarray(Image.fromarray(g.standard_normal((k+2,k+2)).astype('f4')).resize((nx,ny),Image.BICUBIC))
def run(name):
    w,h,nx,ny,R,ax,th,spring,press,seed,bag=J[name];g=np.random.default_rng(seed*101);t0=time.time();dx=w/(nx if bag else nx-1);dy=h/(ny-1)
    I,Jj=np.meshgrid(np.arange(nx),np.arange(ny))
    if bag:
        a=I/nx*2*np.pi;s=I/nx;X=np.where(s<.5,-w/4+s*w,w/4-(s-.5)*w);Z=np.sin(a)*.007*np.clip(Jj/(ny*.12),0,1);P=np.stack([X,(Jj/(ny-1)-.5)*h,Z],2)
    else:P=np.stack([(I/(nx-1)-.5)*w,(Jj/(ny-1)-.5)*h,np.zeros_like(I,float)],2)
    for k,am in((2,.010),(5,.0035),(12,.0009)) if name[0]=='t' else ((3,.012),(7,.006),(16,.0022)):P[...,2]+=noise2(ny,nx,g,k)*am*(w/.2)
    P=P.reshape(-1,3).astype(float);id_=np.arange(nx*ny).reshape(ny,nx);V=np.zeros_like(P);C=[]
    def add(a,b,L,k,par,plas=False):
        for q in range(par[1]):
            m=(par[0]%par[1])==q
            if m.any():C.append([a[m],b[m],np.full(m.sum(),L),k,plas])
    def pairs(di,dj):
        a=id_[:ny-dj] if dj else id_;b=np.roll(id_,-di,1)[dj:] if bag else None
        if bag:return a.ravel(),b.ravel(),(I[:ny-dj] if dj else I).ravel(),(Jj[:ny-dj] if dj else Jj).ravel()
        i0,i1=max(0,-di),nx-max(0,di);a=id_[:ny-dj or None,i0:i1];b=id_[dj:,i0+di:i1+di];return a.ravel(),b.ravel(),I[:ny-dj or None,i0:i1].ravel(),Jj[:ny-dj or None,i0:i1].ravel()
    for di,dj,k,n,pl in[q for q in((1,0,1.,2,0),(0,1,1.,2,0),(1,1,.45,2,0),(-1,1,.45,2,0),(2,0,.22,4,1),(0,2,.22,4,1),(4,0,.08,8,1),(0,4,.08,8,1),(8,0,.03,16,1),(0,8,.03,16,1),(6,6,.03,12,1),(-6,6,.03,12,1)) if name[0]=='t' or max(abs(q[0]),q[1])<5]:
        a,b,i,j=pairs(di,dj);add(a,b,np.hypot(di*dx,dj*dy),k,((i if di and not dj else j)//1 if n==2 else ((i if di else j)),n),pl)
    seam=None
    if bag:f=np.arange(1,nx//2);seam=np.concatenate([np.stack([id_[j,f],id_[j,nx-f]],1) for j in range(0,7)])
    dirs=g.standard_normal((9,3));dirs/=np.linalg.norm(dirs,axis=1,keepdims=True);dirs=np.concatenate([dirs,-dirs[:5]+g.normal(0,.25,(5,3))]);dirs/=np.linalg.norm(dirs,axis=1,keepdims=True);A=np.array(ax)
    stiff=name[0]!='t';N1=150;N2=24 if stiff else 70;N3=20 if stiff else 60;gr=.00010 if stiff else .00035;far=np.linalg.norm(P/A,axis=1).max();cell=None
    for it in range(N1+N2+N3):
        ph=0 if it<N1 else 1 if it<N1+N2 else 2;V*=.80 if ph<2 else .80
        if ph:V[:,2]-=gr
        if ph==0 and it%25==0:V+=np.stack([noise2(ny,nx,g,9).ravel() for _ in range(3)],1)*dx*(.4 if stiff else .12)
        P0=P.copy();P=P+V;u=min(1,it/(N1*.9));r=far*(1-u)**1.35+R*(1-(1-u)**1.35)
        if it%2==0:
            tr=cKDTree(P);pr=tr.query_pairs(th*1.25,output_type='ndarray');ia,ib=pr[:,0],pr[:,1];di=np.abs(ia%nx-ib%nx);di=np.minimum(di,nx-di) if bag else di;ok=(np.maximum(di,np.abs(ia//nx-ib//nx))*min(dx,dy)>th*1.7);
            if bag:ok&=~((ia//nx<8)&(ib//nx<8))
            ia,ib=ia[ok],ib[ok]
        for s in range(9):
            for a,b,L,k,pl in C:
                d=P[b]-P[a];l=np.sqrt((d*d).sum(1))+1e-12;e=(l-L)/l
                if pl and ph==0:e=np.where(e>0,0,e)
                q=d*(e*.5*k)[:,None];P[a]+=q;P[b]-=q
            if len(ia):
                d=P[ib]-P[ia];l=np.sqrt((d*d).sum(1))+1e-9;m=l<th;q=d[m]*((th-l[m])/l[m]*.32)[:,None];np.add.at(P,ib[m],q);np.add.at(P,ia[m],-q)
            if ph==0:
                Q=P/A
                for n in dirs:o=Q@n-r;m=o>0;Q[m]-=np.outer(o[m]*.6,n)
                P=Q*A
            if seam is not None:m=(P[seam[:,0]]+P[seam[:,1]])/2;P[seam[:,0]]+=(m-P[seam[:,0]])*.7;P[seam[:,1]]+=(m-P[seam[:,1]])*.7
            if ph:
                m=P[:,2]<fl;P[m,2]=fl;P[m,:2]+=(P0[m,:2]-P[m,:2])*.7
                if ph==1:top=fl+press+(np.ptp(P[:,2]) if 0 else 0)+max(0,(N1+N2*.7-it)/(N2*.7))*.03;m=P[:,2]>top;P[m,2]=top+(P[m,2]-top)*.4
        V=np.clip(P-P0,-dx*1.5,dx*1.5);P=P0+V
        if ph==0:P-=P.mean(0)
        if it in(N1-1,):
            fl=np.percentile(P[:,2],.5)-.0005;V*=0;grip=(np.ptp(P,axis=0)*1000).round()
            for c in C:
                if c[4]:d=P[c[1]]-P[c[0]];l=np.linalg.norm(d,axis=1);c[2]=l+(c[2]-l)*spring;c[3]*=2.2
    P[:,2]-=fl;P=P.reshape(ny,nx,3);P[...,:2]-=(P[...,:2].reshape(-1,2).max(0)+P[...,:2].reshape(-1,2).min(0))/2
    e=np.linalg.norm(np.diff(P,axis=1),axis=2)/dx;tr=cKDTree(P.reshape(-1,3));pr=tr.query_pairs(th*.5,output_type='ndarray')
    print(name,'攥紧时',grip,'尺寸mm',(np.ptp(P.reshape(-1,3),axis=0)*1000).round(1),'边长比 %.2f–%.2f'%tuple(np.percentile(e,(1,99))),'太近的点对',len(pr),'秒',round(time.time()-t0),flush=True);os.makedirs(OUT,exist_ok=True);np.save(f'{OUT}/{name}.npy',P.astype('f4'))
if __name__=='__main__':
    for n in(sys.argv[1:] or J):run(n)
    p=H+'/tablemess_mesh.npz';Z=dict(np.load(p)) if os.path.exists(p) else {}
    Z.update({n:np.load(f'{OUT}/{n}.npy') for n in(sys.argv[1:] or J)});np.savez_compressed(p,**Z)
