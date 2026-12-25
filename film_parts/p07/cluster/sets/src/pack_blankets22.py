"""render script"""
import sys,os,json,struct,math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.path.abspath(HERE+'/../../cache');NX,NY=121,161
SOFT=1;PP=.030;PHONE=(.70,-1.15);T_BR,T_GO=80,195;PER=(138/3,111/3,93/3)
def up(A,n,ax):
    """render script"""
    A=np.moveaxis(A,ax,0);m=len(A)
    if m==n: return np.moveaxis(A,0,ax)
    t=np.linspace(0,m-1,n);i=np.minimum(t.astype(int),m-2);f=(t-i).reshape(-1,*[1]*(A.ndim-1)).astype(np.float32)
    a0=np.concatenate([2*A[:1]-A[1:2],A,2*A[-1:]-A[-2:-1]]);p0,p1,p2,p3=a0[i],a0[i+1],a0[i+2],a0[i+3]
    r=.5*(2*p1+(p2-p0)*f+(2*p0-5*p1+4*p2-p3)*f*f+(3*p1-p0-3*p2+p3)*f**3);return np.moveaxis(r,0,ax)
def soft(A,n=1):
    """render script"""
    for _ in range(n):
        for ax in(-3,-2):
            B=np.moveaxis(A,ax,0).copy();C=B.copy();C[1:-1]=.25*B[:-2]+.5*B[1:-1]+.25*B[2:];A=np.moveaxis(C,0,ax)
    return A
def pc2(p,A):
    A=np.asarray(A,np.float32).reshape(len(A),-1,3)
    with open(p,'wb') as h: h.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,A.shape[1],0.,1.,len(A)));h.write(A.astype('<f4').tobytes())
def fringe(A,floor=None,fr=5,dx=.015):
    """render script"""
    A=A.copy();rg=np.random.default_rng(7);out=[]
    for a in(0,1):
        I=[fr-q for q in range(fr+1)] if a==0 else [NY-1-fr+q for q in range(fr+1)];S=A[:,I];M=.5*(S[:,:,1:]+S[:,:,:-1]);R=[]
        for B in(S,M):
            c=B.shape[2];w=rg.normal(0,1,(c,3)).astype(np.float32)*(.0045,.0045,.002);ln=rg.uniform(.86,1.1,c)[None,:,None];D=[B[:,0]]
            for q in range(1,fr+1):
                d=B[:,q]-B[:,q-1];d=d/(np.linalg.norm(d,axis=-1,keepdims=True)+1e-9)*dx;d=d+w*(q/fr)+np.array((0,0,-1.),np.float32)*dx*.55*(q/fr)**.7;d=d/(np.linalg.norm(d,axis=-1,keepdims=True)+1e-9)*dx*ln;p=D[-1]+d
                if floor is not None: p[...,2]=np.maximum(p[...,2],floor)
                D.append(p)
            R.append(np.stack(D,1))
        A[:,I]=R[0];out.append(R[1].transpose(0,2,1,3).reshape(len(A),-1,3))
    return np.concatenate([A.reshape(len(A),-1,3)]+out,1)
def phone(P):
    """render script"""
    from scipy.ndimage import gaussian_filter as gf
    Q=np.stack([gf(P[...,i],1.) for i in range(3)],-1);n=np.cross(np.gradient(Q,axis=1),np.gradient(Q,axis=0));n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9;n=np.where(n[...,2:]<0,-n,n)
    from scipy.spatial import cKDTree
    X=Q.reshape(-1,3);T=cKDTree(X[:,:2]);h=lambda x,y:max((X[k,2] for k in T.query_ball_point((x,y),.014)),default=-1.)
    Z=np.array((.55,.45,.60));Z/=np.linalg.norm(Z);Y=np.array((-.25,-.2,1.))-Z*np.dot((-.25,-.2,1.),Z);Y/=np.linalg.norm(Y);x=np.cross(Y,Z);R=np.stack([x,Y,Z],1);ch=Z[:2]/np.linalg.norm(Z[:2]);best=None;con=np.zeros(P.shape[:2])
    for j in range(8,NY-8):
        for i in range(6,NX-6):
            p=Q[j,i]
            if not(.85<p[0]<1.30 and -2.42<p[1]<-1.95 and p[2]>.58 and n[j,i,2]>.4) or h(p[0],p[1])>p[2]+.012: continue
            sd=[h(p[0]+a*x[0],p[1]+a*x[1])-p[2] for a in(-.05,-.03,.03,.05)];fr=max(h(*(p[:2]+ch*a))-p[2] for a in(.022,.035));bk=max(h(*(p[:2]-ch*a))-p[2] for a in(.02,.035))
            if fr>.022: continue
            c0=p+n[j,i]*.003+Y*.010;vis=True
            for el in(30,45):
                r_=np.array((ch[0]*math.cos(math.radians(el)),ch[1]*math.cos(math.radians(el)),math.sin(math.radians(el))))
                for a,b_ in((-.014,.004),(.014,.004),(-.014,.028),(.014,.028),(0,.015)):
                    q0=c0+x*a+Y*b_+Z*.0055
                    if any(h(*(q0+r_*t_)[:2])>(q0+r_*t_)[2]-.002 for t_ in(.03,.05,.07,.10,.14,.18,.24,.30,.38)): vis=False;break
                if not vis: break
            if not vis: continue
            sc=min(min(sd[:2]),.02)+min(min(sd[2:]),.02)+1.5*min(fr,.014)+min(bk,.03)-.05*abs(p[0]-1.08);con[j,i]=sc
            if best is None or sc>best[0]: best=(sc,j,i)
    _,j,i=best;nn=n[j,i]
    loc=P[j,i]+nn*.003+Y*.010;e=(math.atan2(R[2,1],R[2,2]),-math.asin(R[2,0]),math.atan2(R[1,0],R[0,0]))
    i_,j_=i,j
    return dict(uv=[round(i_*.015,4),round(j_*.015,4)],loc=[round(float(v),5) for v in loc],rot=[round(float(v),5) for v in e],verts=[int((j+a)*NX+i+b) for a in(-1,0,1) for b in(-1,0,1)],depth=round(float(con[j,i]),4),normal=nn.round(3).tolist())
def main(src,t1,src2=None,dense=88,step=14):
    os.makedirs(OUT,exist_ok=True);P=soft(np.load(src)['P'],SOFT);n=len(P)

    fr=np.arange(T_BR+25,T_GO-9);B=[np.ones(len(fr)),(fr-fr.mean())/100]
    for w in PER:
        for k in(1,2):
            a=2*math.pi*k*(fr-T_BR)/w;B+= [np.cos(a),np.sin(a)]
    C=np.linalg.lstsq(np.stack(B,1),P[fr-1].reshape(len(fr),-1).astype(np.float64),rcond=None)[0];C=np.delete(C,1,0).reshape(13,*P.shape[1:])
    C=up(up(C.astype(np.float32),NY,1),NX,2)
    amp=np.sqrt((C[[1,2,5,6,9,10],...,2]**2).sum(0))*2;sc=min(1,PP/np.percentile(amp,90));C[1:]*=sc;print('起伏峰峰 cm 原来',(np.percentile(amp,[50,90,99])*100).round(1),'乘',round(sc,2))
    if src2: P=soft(np.load(src2)['P'],SOFT);n=len(P)

    z=P[...,2].mean((1,2));top=t1-1+int(np.argmax(z[t1-1:t1+80]));l=np.arange(top,top+16);ge=-2*np.polyfit(l,z[l],2)[0]*900;k=math.sqrt(9.81/ge);land=top+int(np.argmax(z[top:]<.30));tau=[t1-1.]
    for f in range(269): u=min(1,max(0,(tau[-1]-land)/25));tau.append(tau[-1]+k+(1-k)*u*u*(3-2*u))
    tau=np.minimum(tau,n-1.001);i0=tau.astype(int);fr_=(tau-i0).astype(np.float32)[:,None,None,None];Q=P[i0]*(1-fr_)+P[i0+1]*fr_;print('空中有效重力 %.1f，时间快 %.2f 倍'%(ge,k))

    zc=Q[...,2].mean((1,2));a=int(np.argmax(zc<.45));b=int(np.argmax(zc<.16));m=Q.mean((1,2))[:,:2];v=np.diff(m,axis=0,prepend=m[:1]);k=np.where(np.arange(270)<a,1,np.exp(-(np.arange(270)-a)/4.))[:,None];Q[...,:2]+=(np.cumsum(v*k,0)+m[0]-m)[:,None,None]
    t=np.arange(270)/a;w=np.where(t<1,t,1+.5*(b/a-1)*(1-(1-np.clip((t-1)/max(b/a-1,1e-6),0,1))**2));w/=w[-1]

    e=Q[-1].reshape(-1,3)[:,:2];c=e.mean(0);row=np.repeat(np.arange(Q.shape[1]),Q.shape[2]);isf=np.minimum(row,Q.shape[1]-1-row)<=Q.shape[1]*.03;best=None
    for ang in np.radians(np.arange(-60,61,5)):
        R=np.array(((math.cos(ang),-math.sin(ang)),(math.sin(ang),math.cos(ang))));q=(e-c)@R.T
        for x in np.arange(-.25,.36,.03):
            for y in np.arange(-1.0,-.40,.03):
                k=np.hypot(q[:,0]+x-PHONE[0],q[:,1]+y-PHONE[1]);h=k.min()
                if h<.13 or q[:,1].min()+y<-2.0: continue
                sc=abs(k[isf].min()-.17)*4+abs(h-.15)+.25*math.hypot(x-.10,y+.75)+.08*abs(ang)
                if best is None or sc<best[0]: best=(sc,ang,x,y,h,k[isf].min())
    _,ang,x,y,h,hf=best;m=Q.mean((1,2))[:,:2];an=w*ang;q=Q[...,:2]-m[:,None,None];co,si=np.cos(an)[:,None,None],np.sin(an)[:,None,None]
    d=np.array((x,y))-c;m=m+w[:,None]*d;Q=np.stack([q[...,0]*co-q[...,1]*si+m[:,0,None,None],q[...,0]*si+q[...,1]*co+m[:,1,None,None],Q[...,2]],-1).astype(np.float32);print('转 %.0f 度，离手机最近 %.2f，流苏离手机 %.2f'%(math.degrees(ang),h,hf));print('落地帧',a,b,'平移',d.round(2),'最高',Q[...,2].max().round(2))
    idx=list(range(0,dense))+list(range(dense+step-1,269,step));idx=sorted(set(idx+[269]));S=[]
    for i in idx:
        s=np.interp(i,(45,75,120,200),(0,.8,4,8))
        if s<.3: S.append(Q[i]);continue
        r=int(3*s);j=np.arange(i-r,i+r+1);j=np.where(j>269,2*269-j,j).clip(0,269);g=np.exp(-.5*((np.arange(i-r,i+r+1)-i)/s)**2);S.append(np.tensordot((g/g.sum()).astype(np.float32),Q[j],1))
    S=up(up(np.stack(S).astype(np.float32),NY,1),NX,2)
    S[...,2]=np.maximum(S[...,2],.0265)
    Cf=fringe(np.concatenate([C[:1],C[:1]+C[1:]]));Cf[1:]-=Cf[:1];pc2(OUT+'/22_sleep.pc2',Cf);pc2(OUT+'/22_throw.pc2',fringe(S,.0265))
    ph=phone(C[0]);print('手机',ph)
    json.dump(dict(phone=ph,nx=NX,ny=NY,fringe=5,extra=1,dx=.015,periods=[165,117,81],throw_frames=[i+1 for i in idx]),open(OUT+'/22_cloth.json','w'))
    mb=sum(os.path.getsize(OUT+'/'+f) for f in os.listdir(OUT) if f.startswith('22_'))/1e6
    z=np.sqrt((C[1:,...,2]**2).sum(0));h=S[-1];print('缓存 %.1f MB'%mb,'样本',len(idx),'起伏(半幅) cm 95%%分位 %.2f 最大 %.2f'%(np.percentile(z,95)*100,z.max()*100),'落定后 x %.2f..%.2f y %.2f..%.2f 高 %.2f'%(h[...,0].min(),h[...,0].max(),h[...,1].min(),h[...,1].max(),h[...,2].max()),'首帧中心高 %.2f'%S[0][...,2].mean())
if __name__=='__main__': main(sys.argv[1],int(sys.argv[2]),*sys.argv[3:4])
