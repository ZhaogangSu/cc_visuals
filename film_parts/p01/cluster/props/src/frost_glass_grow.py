"""render script"""
import numpy as np,sys,math,time
from PIL import Image
def blur(a,s,wrap=False):
    r=max(1,int(s*3));k=np.exp(-.5*(np.arange(-r,r+1)/s)**2).astype(np.float32);k/=k.sum()
    for ax in(0,1):
        p=[(0,0),(0,0)];p[ax]=(r,r);b=np.pad(a,p,mode='wrap' if wrap else 'edge');o=np.zeros_like(a)
        for i,w in enumerate(k): o+=w*(b[i:i+a.shape[0]] if ax==0 else b[:,i:i+a.shape[1]])
        a=o
    return a
def noise(h,w,cell,rng,wrap=False,oct=4):
    o=np.zeros((h,w),np.float32);A=0
    for k in range(oct):
        c=max(2.,cell/2**k);gh,gw=int(round(h/c)) or 1,int(round(w/c)) or 1;g=rng.random((gh+3,gw+3)).astype(np.float32)
        if wrap:g[gh:gh+3]=g[:3];g[:,gw:gw+3]=g[:,:3]
        y=np.arange(h)*gh/h;x=np.arange(w)*gw/w;yi=y.astype(int);xi=x.astype(int);fy=y-yi;fx=x-xi;fy=(fy*fy*(3-2*fy))[:,None];fx=(fx*fx*(3-2*fx))[None]
        o+=((g[yi][:,xi]*(1-fx)+g[yi][:,xi+1]*fx)*(1-fy)+(g[yi+1][:,xi]*(1-fx)+g[yi+1][:,xi+1]*fx)*fy).astype(np.float32)*.5**k;A+=.5**k
    return o/A
def grow(W,H,seeds,wrap,rng,walkers,steps,m=3.,side=.30,maxgen=4,curl=.012,cover=.34,feed=None,log=''):
    """render script"""
    cap=int(W*H*cover*1.1)+len(seeds)+8;px=np.zeros(cap,np.float32);py=px.copy();ph=px.copy();cu=px.copy();gen=np.zeros(cap,np.int8);ln=np.zeros(cap,np.int32);tb=np.zeros(cap,np.float32);par=np.zeros(cap,np.int32);cnt=np.zeros((cap,3),np.float32);n=0
    occ=np.zeros(W*H,bool);near=np.full(W*H,-1,np.int32);turn=np.array([0,math.pi/3,-math.pi/3],np.float32)
    def cell(x,y):
        xi=np.floor(x).astype(np.int64);yi=np.floor(y).astype(np.int64)
        if wrap:return (yi%H)*W+xi%W,np.ones(len(x),bool)
        ok=(xi>=1)&(xi<W-1)&(yi>=1)&(yi<H-1);return np.where(ok,yi*W+xi,0),ok
    def add(x,y,phi,c_,g,l,p,t):
        nonlocal n
        c,ok=cell(x,y);ok&=~occ[c]
        _,u=np.unique(c,return_index=True);q=np.zeros(len(c),bool);q[u]=True;q&=ok;k=int(q.sum());k=min(k,cap-n);I=np.nonzero(q)[0][:k];s=slice(n,n+k)
        px[s]=x[I]%W if wrap else x[I];py[s]=y[I]%H if wrap else y[I];ph[s]=phi[I];cu[s]=c_[I];gen[s]=g[I];ln[s]=l[I];par[s]=p[I];tb[s]=t;occ[c[I]]=True;ids=np.arange(n,n+k,dtype=np.int32)
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                cc,o2=cell(x[I]+dx,y[I]+dy);o=near[cc];ex=np.floor(x[I])+dx+.5;ey=np.floor(y[I])+dy+.5;d0=np.hypot(ex-x[I],ey-y[I]);qx=ex-px[o];qy=ey-py[o]
                if wrap:qx=(qx+W/2)%W-W/2;qy=(qy+H/2)%H-H/2
                f=o2&((o<0)|(d0<np.hypot(qx,qy)));near[cc[f]]=ids[f]
        n+=k;return I
    S=np.asarray(seeds,np.float32);S=S[np.argsort(S[:,3])];si=0
    wx=rng.random(walkers).astype(np.float32)*W;wy=rng.random(walkers).astype(np.float32)*H;t0=time.time()
    for t in range(steps):
        e=np.searchsorted(S[:,3],t,side='right')
        if e>si:
            q=S[si:e];k=len(q);add(q[:,0],q[:,1],q[:,2],(rng.normal(0,1,k)*curl).astype(np.float32),np.zeros(k,np.int8),np.zeros(k,np.int32),np.full(k,-1,np.int32),t);si=e
        a=rng.random(walkers,dtype=np.float32)*6.2831853;r=2.6;wx+=r*np.cos(a);wy+=r*np.sin(a)
        if wrap:wx%=W;wy%=H
        else:wx=np.where(wx<1,2-wx,np.where(wx>W-2,2*W-4-wx,wx));wy=np.where(wy<1,2-wy,np.where(wy>H-2,2*H-4-wy,wy))
        c,_=cell(wx,wy);h=np.nonzero(near[c]>=0)[0]
        if len(h)==0:continue
        P=near[c[h]];dx=wx[h]-px[P];dy=wy[h]-py[P]
        if wrap:dx=(dx+W/2)%W-W/2;dy=(dy+H/2)%H-H/2
        rel=(np.arctan2(dy,dx)-ph[P]+math.pi)%(2*math.pi)-math.pi;k=np.where(np.abs(rel)<.62,0,np.where(np.abs(rel)<1.75,np.where(rel>0,1,2),3))
        g=gen[P];w=np.where(k==0,1.,side*np.array([1.,.8,.5,.3,.0,0])[g]*((ln[P]>5)&(ln[P]%(3-(g>0))==0)));ok=k<3
        np.add.at(cnt,(P[ok],k[ok]),w[ok])
        up=np.unique(P[ok]);R=cnt[up]>=m;pi_,ki=np.nonzero(R)
        if len(pi_):
            Q=up[pi_];cnt[Q,ki]=-1e9;g=gen[Q]+(ki>0);good=g<=maxgen;Q=Q[good];ki=ki[good];g=g[good];phi=ph[Q]+turn[ki]+cu[Q]*np.where(ki==0,1,0);c2=np.where(ki==0,cu[Q]+rng.normal(0,curl*.05,len(Q)),np.where(ki==1,1,-1)*-np.abs(cu[Q])*.6);d=1.45
            add(px[Q]+d*np.cos(phi),py[Q]+d*np.sin(phi),phi.astype(np.float32),c2.astype(np.float32),g.astype(np.int8),np.where(ki==0,ln[Q]+1,0).astype(np.int32),Q.astype(np.int32),t)

        dead=h[ok|occ[c[h]]];nx=rng.random(len(dead)).astype(np.float32)*W;ny=rng.random(len(dead)).astype(np.float32)*H
        if feed is not None:
            f=feed[np.minimum(ny.astype(int),H-1),np.minimum(nx.astype(int),W-1)];b=rng.random(len(dead))>f;nx[b]=rng.random(b.sum())*W;ny[b]=rng.random(b.sum())*H
        wx[dead]=nx;wy[dead]=ny
        if t%100==0:print(log,t,n,round(n/(W*H),3),round(time.time()-t0,1),flush=True)
        if n>=W*H*cover:break
    return px[:n],py[:n],ph[:n],gen[:n],ln[:n],tb[:n],par[:n]
def raster(W,H,res,wrap,ss=1):
    px,py,ph,gen,ln,tb,par=res;n=len(px);HT=np.zeros(W*H*ss*ss,np.float32);AT=np.full(W*H*ss*ss,1e9,np.float32);w=W*ss;h=H*ss

    mass=np.ones(n,np.float32)
    for lo in range(0,1):
        for i in range(n-1,-1,-1):
            p=par[i]
            if p>=0:mass[p]+=mass[i]
    th=.30+.20*np.log1p(np.minimum(mass,4000))/math.log(4001)*4*np.array([1.,.8,.62,.5,.42])[gen];rad=th*.62
    pp=np.where(par>=0,par,np.arange(n));X0=px[pp];Y0=py[pp];ddx=px-X0;ddy=py-Y0
    far=(np.abs(ddx)>4)|(np.abs(ddy)>4);X0=np.where(far,px,X0);Y0=np.where(far,py,Y0)
    for u in(0.,.5):
        cx=(px*(1-u)+X0*u)*ss;cy=(py*(1-u)+Y0*u)*ss;R=3 if ss==1 else 4
        for oy in range(-R+1,R):
            for ox in range(-R+1,R):
                ix=np.floor(cx).astype(np.int64)+ox;iy=np.floor(cy).astype(np.int64)+oy;d=np.hypot(ix+.5-cx,iy+.5-cy)/ss;v=th*np.clip((rad+.55-d)/.8,0,1);k=v>.02
                if wrap:ix%=w;iy%=h
                else:k&=(ix>=0)&(ix<w)&(iy>=0)&(iy<h)
                j=(iy*w+ix)[k];np.maximum.at(HT,j,v[k]);np.minimum.at(AT,j,tb[k])
    return HT.reshape(h,w),AT.reshape(h,w)
def main(out,W=3072,H=1408,seed=14,redraw=False):
    rng=np.random.default_rng(seed);E=json_edge(W,H,out);S=[]

    P,N=E;L=len(P);i=0
    while i<L:
        a=math.atan2(N[i][1],N[i][0])+rng.normal(0,.45);S.append((P[i][0]+N[i][0]*3,P[i][1]+N[i][1]*3,a,rng.exponential(130)));i+=int(4+rng.exponential(20))
    for _ in range(26):
        x,y=rng.random()*W,rng.random()*H;a=rng.normal(.2,.5);l=rng.integers(40,260);b0=rng.uniform(150,1500)
        for q in np.arange(0,l,7.):S.append((x+math.cos(a)*q+rng.normal(0,1),y+math.sin(a)*q*1.0+.0006*q*q,a+(math.pi/2 if rng.random()<.5 else -math.pi/2)+rng.normal(0,.35),b0+rng.exponential(200)))
    for _ in range(150):
        x,y=rng.random()*W,rng.random()*H;a=rng.random()*6.28;b0=rng.uniform(300,2200)
        for k in range(6 if rng.random()<.5 else 3):S.append((x+3*math.cos(a+k*math.pi/3),y+3*math.sin(a+k*math.pi/3),a+k*math.pi/3,b0))
    S=[s for s in S if 3<s[0]<W-4 and 3<s[1]<H-4]
    if redraw:res=[np.load(out+'/main.npz')[f'arr_{i}'] for i in range(7)]
    else:
        res=grow(W,H,S,False,rng,1000000,3000,m=1.2,side=.5,maxgen=3,curl=.006,cover=.20,log='main');np.savez_compressed(out+'/main.npz',*res)
    HT,AT=raster(W,H,res,False);t=res[5].max();A=np.where(AT<1e8,AT/t,0).astype(np.float32);w=(AT<1e8).astype(np.float32)

    num,den=A*w,w
    fill=np.zeros_like(A);fw=np.zeros_like(A)
    for s in(1.2,4,14,45):
        b=blur(den,s);a=blur(num,s);k=np.clip(1-fw,0,1)*np.clip(b*12,0,1);fill+=k*a/np.maximum(b,1e-6);fw+=k
    A=np.where(w>0,A,fill/np.maximum(fw,1e-5));film=np.clip(blur(HT,5)*1.1,0,1)*(.45+.55*noise(H,W,60,rng))
    Image.fromarray((np.stack([np.clip(A,0,1),np.clip(HT/1.15,0,1),np.clip(film,0,1)],-1)*255+.5).astype(np.uint8)[::-1]).save(out+'/frost_main.png'); print('main ok',HT.max(),(HT>.1).mean())
def json_edge(W,H,out):
    """render script"""
    import json,os
    P=np.array(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'frost_glass_outline.json')))['uv'],float)*[W,H];Q=[]
    for a,b in zip(P,np.roll(P,-1,0)):
        k=max(1,int(np.hypot(*(b-a))));Q+=[a+(b-a)*i/k for i in range(k)]
    Q=np.array(Q);T=np.roll(Q,-6,0)-np.roll(Q,6,0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;N=np.stack([-T[:,1],T[:,0]],1);c=Q.mean(0)
    if ((c-Q)*N).sum()<0:N=-N
    return Q,N
def micro(out,W=1024,seed=5):
    rng=np.random.default_rng(seed);S=[]
    for _ in range(170):
        x,y=rng.random(2)*W;a=rng.random()*6.28;b0=rng.exponential(200)
        for k in range(6):
            if rng.random()<.75:S.append((x+2*math.cos(a+k*math.pi/3),y+2*math.sin(a+k*math.pi/3),a+k*math.pi/3,b0))
    res=grow(W,W,S,True,rng,260000,2600,m=1.2,side=.6,maxgen=3,curl=.004,cover=.21,log='micro');HT,_=raster(W,W,res,True);Image.fromarray((np.clip(HT/1.1,0,1)*255).astype(np.uint8)[::-1]).save(out+'/frost_micro.png');print('micro ok',(HT>.1).mean())
if __name__=='__main__':
    o=sys.argv[1];w=sys.argv[2] if len(sys.argv)>2 else 'all'
    if w in('all','micro'):micro(o)
    if w in('all','main'):main(o)
    if w=='redraw':main(o,redraw=True)
