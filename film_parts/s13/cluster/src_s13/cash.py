"""render script"""
import bpy,math,numpy as np
D=bpy.data;L,W=.1558,.0660
def rs(r,n,k):
    """render script"""
    x=np.arange(n)/n*2*np.pi;return sum(r.normal(0,1/(j**.8))*np.cos(j*x+r.uniform(0,7)) for j in range(1,k+1))
class Mesh:
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.mi=[];s.sh=[];s.sd=[];s.n=0;s.sm=[]
    def grid(s,P,uv,sheet,side,mat=0,close=False,flip=False,smooth=True):
        a,b=P.shape[:2];o=s.n;s.v.append(P.reshape(-1,3));s.n+=a*b;i,j=np.meshgrid(np.arange(a-1),np.arange(b if close else b-1),indexing='ij');i=i.ravel();j=j.ravel();k=(j+1)%b;q=np.stack([i*b+j,(i+1)*b+j,(i+1)*b+k,i*b+k],1)
        if flip:q=q[:,::-1]
        s.f.append(q+o);s.uv.append(uv.reshape(-1,2)[q]);s.mi.append(np.full(len(q),mat));s.sm.append(np.full(len(q),smooth));s.sh.append(np.full(a*b,sheet) if np.isscalar(sheet) else sheet.ravel());s.sd.append(np.full(len(q),float(side)))
    def done(s,name,mats):
        me=D.meshes.new(name);v=np.concatenate(s.v);f=np.concatenate(s.f);n=len(f);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f4').ravel());me.loops.add(n*4);me.loops.foreach_set('vertex_index',f.astype('i4').ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(n,dtype='i4')*4)
        for m in mats:me.materials.append(D.materials[m])
        me.polygons.foreach_set('material_index',np.concatenate(s.mi).astype('i4'));me.polygons.foreach_set('use_smooth',np.concatenate(s.sm).astype(bool));l=me.uv_layers.new(name='UV');l.data.foreach_set('uv',np.concatenate(s.uv).astype('f4').ravel())
        me.attributes.new('sheet','FLOAT','POINT').data.foreach_set('value',np.concatenate(s.sh).astype('f4'));me.attributes.new('side','FLOAT','FACE').data.foreach_set('value',np.concatenate(s.sd).astype('f4'));me.update();me.validate();me.use_fake_user=True;return me
def perim(nl,ns,inset=0.,rc=.0012):
    a,b=L/2-inset,W/2-inset;x=np.linspace(-a,a,nl+1);y=np.linspace(-b,b,ns+1)
    return np.concatenate([np.stack([x[:-1],np.full(nl,-b)],1),np.stack([np.full(ns,a),y[:-1]],1),np.stack([x[::-1][:-1],np.full(nl,b)],1),np.stack([np.full(ns,-a),y[::-1][:-1]],1)])
def bundle(name,seed,T,n=62,z0=0.,xb=.03,bend=0.,puff=.09,mess=1.,band='旧橡皮筋_褐',folded=False,double=False,nl=22,ns=9,thin=.62,lean=0.):
    r=np.random.default_rng(seed);M=Mesh();pt=T/n;P0=perim(nl,ns);P1=perim(nl,ns,.0045);P2=perim(nl,ns,.013);N=len(P0)
    t=np.clip(r.gamma(6,1/6,n),.45,2.)*pt;t*=T/t.sum()

    g=np.stack([np.clip(1+.42*rs(r,N,7),.25,2.6) for _ in range(n)])
    for _ in range(int(4*mess)+1):
        k=r.integers(4,n-3);c=r.integers(0,N);w=np.exp(-((np.minimum((np.arange(N)-c)%N,(c-np.arange(N))%N))/5.)**2);g[k]+=w*r.uniform(1.5,4.5)*mess
    H=np.concatenate([np.zeros((1,N)),np.cumsum(t[:,None]*g,0)]);H=H*(T*(1+.05*rs(r,N,4))/H[-1])[None]
    if folded:
        L2=L/2
    ey=r.normal(0,.00055*mess,n)+np.cumsum(r.normal(0,.00012,n));ex=r.normal(0,.0009*mess,n)+np.cumsum(r.normal(0,.00022,n))+np.linspace(-.5,.5,n)*r.normal(0,.004)*mess;er=r.normal(0,.0045*mess,n)
    for k in r.choice(np.arange(2,n-2),max(1,int(5*mess)),replace=False):ex[k]+=r.choice([-1,1])*r.uniform(.002,.0065);er[k]+=r.normal(0,.02)
    sc=r.uniform(-.0009,.0002,(n,2));bx=.0105
    pr=lambda x:np.exp(-((x-xb)/bx)**2)
    prof=lambda x:1-.24*pr(x)+puff*np.clip(np.abs(x-xb)/.075,0,1.4)**1.5*(1 if not folded else .6)
    k2=r.normal(0,.35);tw=r.normal(0,.05)*mess
    def pos(x,y,h,i,o=0.):
        """render script"""
        y=y*(1-.030*pr(x)*(1-abs(2*i/n-1)*.4));e=np.clip((np.abs(y)-.020)/.013,0,1)
        q=(h-T/2)*prof(x);q=q*(1+.20*e*pr(x))-np.sign(q)*0
        z=q+bend*x*x*18+tw*x*y*4+lean*0
        x=x+lean*q-2*bend*18*x*q
        return np.stack([x,y,z],-1)
    if folded:
        def pos(x,y,h,i,o=0.):
            R=.0006+h*(1-.22*np.exp(-((np.abs(x)-.040)/.010)**2)+.16*np.clip((np.abs(x)-.05)/.03,0,1));a=.0035+h*.5*np.pi*.5;s=np.abs(x);y=y*(1-.03*np.exp(-((s-.040)/.010)**2));th=np.clip(x/a,-1,1)*np.pi/2;X=np.where(s<a,-R*np.cos(th)*1.0,(s-a));Z=np.where(s<a,R*np.sin(th),np.sign(x)*R);return np.stack([X-.036,y,Z],-1)
    def uvof(P):return np.stack([P[...,0]/L+.5,P[...,1]/W+.5],-1)
    paper=pt*thin
    for i in range(n):
        c,s_=math.cos(er[i]),math.sin(er[i]);h0=H[i];h1=np.minimum(h0+paper,H[i+1]*.98+h0*.02);sid=float(r.random())
        if i in(0,n-1):sid=float(r.random()*.45+(0 if r.random()<.6 else .55))
        def pl(P):x=P[...,0]*(1+sc[i,0]/L*2);y=P[...,1]*(1+sc[i,1]/W*2);return x*c-y*s_+ex[i],x*s_+y*c+ey[i]
        A=np.stack([pos(*pl(P1),.75*h0+.25*h0.mean(),i),pos(*pl(P0),h0,i),pos(*pl(P0),h1,i),pos(*pl(P1),.75*h1+.25*h1.mean(),i)])
        U=np.stack([uvof(P1),uvof(P0),uvof(P0),uvof(P1)])
        M.grid(A[0:2],U[0:2],sid,0,close=True,flip=True);M.grid(A[1:3],U[1:3],sid,1,close=True,flip=True);M.grid(A[2:4],U[2:4],sid,0,close=True,flip=True)
        if i<3 or i>=n-3:
            nx,ny=46,20;X,Y=np.meshgrid(np.linspace(-L/2,L/2,nx),np.linspace(-W/2,W/2,ny),indexing='ij');G=np.stack([X,Y],-1);x,y=pl(G);top=i>=n-3;hh=(h1 if top else h0)

            ang=np.stack([X,Y],-1).reshape(-1,1,2)-P0[None];w=1/(np.linalg.norm(ang,axis=2)+.0012)**2;hh=((w*hh[None]).sum(1)/w.sum(1)).reshape(X.shape)
            wob=sum(r.normal(0,1/k)*np.sin(k*(X*a+Y*b)*2+r.uniform(0,7)) for k,a,b in((1,22,18),(2,30,-16),(3,-25,38),(4,40,31)))*.00042*mess*(1-.8*pr(X));sg=1 if top else -1
            cru=.0011*np.exp(-np.abs(X-xb-.0045)/.004)+.0011*np.exp(-np.abs(X-xb+.0045)/.004);col=r.choice([0,1])*np.clip((X*r.choice([-1,1])+Y*r.choice([-1,1])*1.1-.092)/.018,0,1)**2*.0065*min(mess,1.4)*(1 if top else .08)
            up=np.clip(np.abs(wob),0,1)+cru*pr(X)*0+col*(1 if (i in(0,n-1)) else .25)+(abs(i-(n-1 if top else 0))==0)*.00005
            Q=pos(x,y,hh,i);dz=np.zeros_like(Q);dz[...,2]=up*sg if not folded else 0;Q=Q+dz;M.grid(Q,uvof(G),sid,0,flip=not top)

    def loop(xc,w,th,mat,skew=0.,seg=72,mark=0,gap=.00025):
        a=np.linspace(0,2*np.pi,seg,endpoint=False);yy=W/2*(1-.022)+gap;co=[];nrm=[]
        X=np.full(seg,xc);S=np.sign(np.cos(a))*np.abs(np.cos(a))**.16;Z=np.sign(np.sin(a))*np.abs(np.sin(a))**.16;x=X+skew*S*yy
        if folded:
            Rm=(.0006+H[-1].mean()*.80)+gap;zt=Rm*Z;c=np.stack([x-.036+.036,S*yy,zt],-1)
        else:
            top=pos(X,np.zeros(seg),np.full(seg,H[-1].mean()),n)[:,2]+gap+.0002;bot=pos(X,np.zeros(seg),np.zeros(seg),0)[:,2]-gap-.0002;c=np.stack([x,S*yy*(1+0*Z),(top+bot)/2+(top-bot)/2*Z],-1)
        t=np.roll(c,-1,0)-np.roll(c,1,0);t[:,0]=0;t/=np.linalg.norm(t,axis=1)[:,None];nn=np.stack([np.zeros(seg),t[:,2],-t[:,1]],-1);jw=1+.16*rs(r,seg,5)*.5
        prof_=[(-w/2,0),(-w/2,th*.8),(-w*.3,th),(w*.3,th),(w/2,th*.8),(w/2,0)];R=np.stack([c+nn*(b*jw[:,None])+np.array([1,0,0])*(q*jw[:,None]) for q,b in prof_],0);M.grid(R,np.zeros(R.shape[:2]+(2,)),.5,0,mat,close=True,flip=True)
    xl=xb if not folded else .004
    loop(xl,.0030,.0011,1,skew=r.normal(0,.05))
    if double:loop(xl+r.uniform(-.002,.002),.0026,.0011,1,skew=r.normal(0,.16),gap=.0010)
    me=M.done(name,['旧钞',band]);v=np.concatenate(M.v);z=v[:,2];lo=np.quantile(z,.004)
    q=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',q);q=q.reshape(-1,3);q[:,2]+=z0-lo;me.vertices.foreach_set('co',q.ravel());me.update();print(name,len(me.polygons),q.min(0).round(4),q.max(0).round(4));return me
def strap(me,name):
    """render script"""
    n=len(me.vertices);v=np.empty(n*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);xs=np.linspace(-.0165,.0165,9);seg=64;a=np.linspace(0,2*np.pi,seg,endpoint=False);R=[]
    S=np.sign(np.cos(a))*np.abs(np.cos(a))**.12;Z=np.sign(np.sin(a))*np.abs(np.sin(a))**.12
    for k,x in enumerate(xs):
        c=v[np.abs(v[:,0]-x)<.006];y0,y1=np.quantile(c[:,1],(.02,.98));z0,z1=c[:,2].min(),c[:,2].max();e=.0003+.0005*(abs(k-4)/4)**6
        R.append(np.stack([np.full(seg,x)+.0004*np.sin(a*3),(y0+y1)/2+((y1-y0)/2+e)*S,(z0+z1)/2+((z1-z0)/2+e)*Z],-1))
    M=Mesh();R=np.stack(R);M.grid(R,np.zeros(R.shape[:2]+(2,)),.5,0,close=True);p=R[:,2:18].copy();c0=R.mean((0,1));p[...,2]+=np.sign(p[...,2]-c0[2])*.0003;p[...,1]+=np.sign(p[...,1]-c0[1])*.0003;p=p*np.array([1,1,1]);p[:,:,0]+=.0008;M.grid(p,np.zeros(p.shape[:2]+(2,)),.5,0)
    m=M.done(name,[]);return m
def loose(name,seed,z0=0.,curl=1.,drape=None):
    """render script"""
    r=np.random.default_rng(seed);nx,ny=64,28;X,Y=np.meshgrid(np.linspace(-L/2,L/2,nx),np.linspace(-W/2,W/2,ny),indexing='ij');z=np.zeros_like(X)
    for _ in range(4):
        a=r.uniform(0,3.14);c=r.uniform(-.035,.035);d=X*math.cos(a)*1.+Y*math.sin(a)-c;z+=r.normal(0,.09)*curl*(np.sqrt(d*d+.0008**2)) if _ else r.normal(0,.10)*curl*np.sqrt(X*X+.0006**2)
    z+=curl*r.normal(0,.9)*X*X*1.2+curl*r.normal(0,1.6)*Y*Y;z+=sum(r.normal(0,1/k)*np.sin(k*(X*r.normal(0,45)+Y*r.normal(0,45))+r.uniform(0,7)) for k in(1,2,3,4))*.0007
    s1,s2=r.choice([-1,1],2);e=np.clip((X*s1+Y*s2*1.1-.080)/.030,0,1);z+=e**2*.016*curl;P=np.stack([X-s1*e**2*.004,Y,z],-1)
    if drape:
        x0,ang=drape;R=.006;s=np.clip(X-x0,0,None);th=np.clip(s/R,0,ang);ex=np.clip(s-R*ang,0,None);px=np.where(X>x0,x0+R*np.sin(th)+ex*math.cos(ang),X);pz=np.where(X>x0,-R*(1-np.cos(th))-ex*math.sin(ang),0);nx_=np.sin(th);nz_=np.cos(th);P=np.stack([px+nx_*z,Y,pz+nz_*z],-1)
    if not drape:P[...,2]+=z0-P[...,2].min()
    M=Mesh();M.grid(P,np.stack([X/L+.5,Y/W+.5],-1),float(r.random()),0);return M.done(name,['旧钞'])

SPEC=[dict(T=.0165,xb=.034,bend=.02,z0=-.0005,n=58),dict(T=.0195,xb=-.036,bend=-.03,z0=-.0005,n=62,double=True,band='旧橡皮筋_红'),dict(T=.0180,xb=.041,bend=.05,z0=.0002,n=59,mess=1.5),dict(T=.0240,xb=-.044,bend=.02,z0=-.0005,n=68,puff=.07),dict(T=.0245,xb=.002,bend=-.04,z0=.0005,n=67,mess=1.7,band='旧橡皮筋_蓝'),dict(T=.0145,xb=.03,bend=.10,z0=-.004,n=49,puff=.12),dict(T=.0150,xb=-.03,bend=.03,z0=-.0005,n=52,mess=2.1,puff=.15,lean=.4),dict(T=.0245,xb=.047,bend=-.02,z0=-.0005,n=68,puff=.06,double=True),dict(T=.0155,z0=.0006,n=49,folded=True),dict(T=.0205,xb=.0,bend=-.07,z0=.0005,n=61,mess=1.9,puff=.13,band='旧橡皮筋_红')]
def all():
    out=[]
    for i,s in enumerate(SPEC):
        me=bundle(f'菜筐_钱捆{i}',100+i,**s);out.append(me);strap(me,f'菜筐_扎钞纸{i}')
        q=dict(s);q['n']=16;bundle(f'菜筐_钱捆{i}_轻',100+i,**q,nl=7,ns=3)
    for i in range(5):loose(f'菜筐_散张{i}',50+i,[.0023,.0006,.013,.0139,.008][i]*.0+.001,curl=(.7,1.,.5,1.3,.9)[i])
    loose('菜筐_搭沿散张0',71,drape=(.012,1.25));loose('菜筐_搭沿散张1',72,drape=(-.02,1.45),curl=.7)
