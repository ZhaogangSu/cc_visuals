"""render script"""
import numpy as np, math
CX,CY=0.,1.33
pi=math.pi
R=lambda x,y:np.hypot(x-CX,y-CY)
def ring(l,r0=None):r0=l/4 if r0 is None else r0;return lambda x,y:np.cos(2*pi*(R(x,y)-r0)/l+pi/2)
def grid(l,rot=0):return lambda x,y:np.cos(pi*((x-CX)*math.cos(rot)+(y-CY)*math.sin(rot))/l)*np.cos(pi*((y-CY)*math.cos(rot)-(x-CX)*math.sin(rot))/l)
def petal(l,n=6,a=.26):return lambda x,y:np.cos(2*pi*R(x,y)/(l*(1+a*np.cos(n*np.arctan2(y-CY,x-CX)))))
def swirl(l,n):return lambda x,y:np.cos(2*pi*R(x,y)/l-n*np.arctan2(y-CY,x-CX))

PATTERNS=[petal(.17),ring(.15,.06),ring(.156,.070),petal(.180),grid(.100,pi/4),swirl(.150,3),petal(.15),ring(.12)]
G=2.4
NS=8

def spread(x,y,rad,n=10):
    """render script"""
    N=len(x)
    for _ in range(n):
        o=np.argsort(y);xs,ys,rs=x[o],y[o],rad[o];dx=np.zeros(N);dy=np.zeros(N)
        for k in range(1,90):
            ax=xs[k:]-xs[:-k];ay=ys[k:]-ys[:-k]
            if ay.min()>.008:break
            d=np.hypot(ax,ay)+1e-9;m=np.maximum(0,(rs[k:]+rs[:-k])*.96-d)*.5;ux,uy=ax/d*m,ay/d*m;dx[k:]+=ux;dy[k:]+=uy;dx[:-k]-=ux;dy[:-k]-=uy
        x[o]+=np.clip(dx,-.002,.002);y[o]+=np.clip(dy,-.002,.002)
    return x,y

def settle(ph,hx,hy,rad,rng):
    x,y=hx.copy(),hy.copy();e=1e-4;n=len(x)
    def pull(x,y,k):
        for _ in range(k):
            f=ph(x,y);gx=(ph(x+e,y)-ph(x-e,y))/(2*e);gy=(ph(x,y+e)-ph(x,y-e))/(2*e);g=gx*gx+gy*gy+60
            dx=-f*gx/g*.5;dy=-f*gy/g*.5;q=np.maximum(1,np.hypot(dx,dy)/.004);x=x+dx/q;y=y+dy/q
        return x,y
    x,y=pull(x,y,45)
    for _ in range(4):x,y=spread(x,y,rad,5);x,y=pull(x,y,3)
    x,y=spread(x,y,rad,4);x+=rng.normal(0,.0005,n);y+=rng.normal(0,.0005,n);st=rng.random(n)<.012;x[st]=hx[st];y[st]=hy[st]
    return np.clip(x,-.315,.315),np.clip(y,1.03,1.62)

def simulate(H,NORM,beats,bars,BR,frames=480,n=2050,sat=1500,seed=803):
    rng=np.random.default_rng(seed)
    hx=rng.uniform(-.305,.305,n*6);hy=rng.uniform(1.04,1.60,n*6)
    w=.5+.5*np.sin(hx*41+2.2*np.sin(hy*23)+1)*np.sin(hy*37+1.8*np.sin(hx*29+2)+.5)+.35*np.sin(hx*97+hy*83);k=np.nonzero(rng.random(n*6)<np.clip(w,.22,1))[0][:n];hx,hy=hx[k],hy[k];n=len(k)
    u_=rng.random(n);rad=np.where(u_<.66,rng.uniform(.0006,.0012,n),np.where(u_<.93,rng.uniform(.0017,.0025,n),rng.uniform(.0034,.0050,n)));thr=(rng.random(n)<.11)&(rad<.003)
    T=[settle(p,hx,hy,rad*(1+1.6*thr),rng) for p in PATTERNS]
    def tang(ph,x,y,e=1e-4):return np.arctan2(ph(x+e,y)-ph(x-e,y),-(ph(x,y+e)-ph(x,y-e)))
    TA=[tang(p,*q) for p,q in zip(PATTERNS,T)]
    q=T[-1];TIGHT=[spread(CX+(q[0]-CX)*k,1.31+(q[1]-1.31)*k,rad,8) for k in(.90,.76,.62,.50)]
    M=n+sat;r=np.zeros(M);r[:n]=rad;x=np.zeros(M);y=np.zeros(M)
    hx0,hy0=spread(hx.copy(),hy.copy(),rad);x[:n]=.45*hx0+.55*T[0][0];y[:n]=.45*hy0+.55*T[0][1]
    HERO=((.196,1.215,.0056),(.216,1.252,.0046),(.150,1.342,.0050));k=len(HERO);rad[:k]=[q[2] for q in HERO];r[:k]=rad[:k];x[:k]=[q[0] for q in HERO];y[:k]=[q[1] for q in HERO];thr[:k]=False
    h=np.zeros(M);vx=np.zeros(M);vy=np.zeros(M);vh=np.zeros(M);s=np.zeros(M);sv=np.zeros(M);air=np.zeros(M,bool);hop=np.zeros(M,int)
    alive=np.zeros(M,bool);alive[:n]=True;fade=np.zeros(M);ses=rng.integers(0,8,M);ses[:n][thr]=rng.integers(14,18,thr.sum());ses[:n][rad>.003]+=18;ang=rng.uniform(0,2*pi,M);ang[:n][thr]=TA[0][thr];fly=rng.choice([8,8,9,9,10,13],M);code=ses.copy()
    lazy=(rng.random(n)<.06)|((rad>.0026)&(rng.random(n)<.45))
    lazy[:3]=True;ses[:3]=(24,20,22)
    f0=np.clip(8*(.0014/np.maximum(r,1e-4)),4.5,13);ax=np.zeros((M,3));ax[:,2]=1;ax[:n]=NORM(x[:n],y[:n]);nxt=n
    A=np.zeros((frames,M,4),'f');B=np.zeros((frames,M,4),'f');A[:,:,3]=-1
    ev=sorted((b,any(abs(b-q)<.05 or abs(b-q-.9091)<.05 for q in bars)) for b in beats);dt=1/(30*NS)
    jit=rng.uniform(0,.012,n);wob=2*pi*f0;done=[np.zeros(n,bool) for _ in ev]
    st={'jump':0,'break':0,'splash':0,'hmax':0.}
    def spawn(i,k,px,py,ph,vX,vY,vH,rr):
        nonlocal nxt
        for q in range(k):
            for _ in range(sat):
                j=nxt;nxt=n+(nxt+1-n)%sat
                if not alive[j]:break
            else:return
            alive[j]=True;fade[j]=0;air[j]=True;hop[j]=9;x[j],y[j],h[j]=px[q],py[q],ph[q];vx[j],vy[j],vh[j]=vX[q],vY[q],vH[q];r[j]=rr[q];s[j]=rng.uniform(-.1,.45);sv[j]=0;ax[j]=ax[i];wob[j]=2*pi*min(16,8*.0012/r[j]);code[j]=rng.choice([8,9])
    for step in range(frames*NS):
        t=step*dt
        if step%NS==0:
            f=step//NS;z=H(np.clip(x,-.334,.334),np.clip(y,1.007,2.06));over=(y<1.006);z=np.where(over,1.226,z)
            fl=(code>=8)&(code<14);R1=np.where(fl,.70,1.);R1[:n]=np.where(thr&fl[:n],1.25,R1[:n]);k=r*np.where(alive,1-np.clip(fade,0,1),0)*R1
            sz=k*np.exp(s);sx=k*np.exp(-.5*s)
            A[f,:,0]=x;A[f,:,1]=y;A[f,:,2]=z+h+np.where(fl,sz,.00005);A[f,:,3]=np.where(alive,code+(ang/(2*pi)%1)*.98,-1)
            nn=ax/np.linalg.norm(ax,axis=1)[:,None];B[f,:,:3]=nn*sz[:,None];B[f,:,3]=sx

        if t<BR:
            for q,(b,acc) in enumerate(ev):
                if not(b<=t<b+.30):continue
                m=(t>=b+np.hypot(x[:n]-CX,y[:n]-CY)/2.6+jit)&~done[q]
                if not m.any():continue
                done[q]|=m;i=np.nonzero(m)[0];kb=max([k for k,w in enumerate(bars) if w<=b+.05],default=0)
                s[i]+=np.where(lazy[i],-.30 if acc else -.16,0)
                i=i[~lazy[i]&~air[i]]
                if not acc and b<bars[-1]:i=i[rng.random(len(i))<.72]
                if not len(i):continue
                last=b>=bars[-1]-.05;a=rng.gamma(11,1/11,len(i))*np.clip((.0018/r[i])**.4,.72,1.18)*np.clip((1.575-y[i])/.07,.1,1)*np.clip((y[i]-1.03)/.07,.15,1)
                hh=np.clip((.0078 if acc else .0062 if last else .0038)*a,.0010,.034);v0=np.sqrt(2*G*hh);tf=2*v0/G
                pb=(b-bars[kb])/.45455;g=.92 if acc else .8;TT=TIGHT[min(3,int(round((b-bars[-1])/.45455)))] if last else T[kb];g=.97 if last else g;tx,ty=TT[0][i],TT[1][i];ang[i]=np.where(thr[i],TA[kb][i],ang[i]);lx=(tx-x[i])*g/tf;ly=(ty-y[i])*g/tf;sc=.0045/tf*(2.5<pb<3.5 and not last);lx=lx+rng.normal(0,1,len(i))*sc;ly=ly+rng.normal(0,1,len(i))*sc;lim=np.maximum(1,np.hypot(lx,ly)/(.6 if last else .24));vx[i]=lx/lim;vy[i]=ly/lim
                vh[i]=v0;h[i]=1e-5;air[i]=True;hop[i]=0;s[i]=.30 if acc else .18;sv[i]=0;code[i]=np.where(rng.random(len(i))<(.22 if acc else .05),rng.choice([11,12],len(i)),fly[i]);st['jump']+=len(i)
                if acc:
                    for j,v in zip(i,v0):
                        if rng.random()<.10:
                            k=int(rng.integers(1,4));fr=np.array([.80,.62,.45])[:k]*rng.uniform(.92,1.06,k);st['break']+=1
                            spawn(j,k,np.full(k,x[j]),np.full(k,y[j]),np.full(k,1e-4),vx[j]*fr,vy[j]*fr,v*fr,r[j]*np.array([.42,.31,.24])[:k]*rng.uniform(.8,1.2,k))

        ay=0.
        if t>=BR:
            u=t-BR;ay=-7.8*min(1,u/.05)*(1 if u<.62 else .2);g=alive&~air
            w=np.where((y>1.05)&(y<1.15)&(u<.30),15.,1.2);mu=.55+.45*np.clip((y-1.05)/.5,0,1)
            vy[g]+=ay*mu[g]*dt;vy[g]-=vy[g]*w[g]*dt;vx[g]+=rng.normal(0,.35,g.sum())*math.sqrt(dt)*.12;x[g]+=vx[g]*dt;y[g]+=vy[g]*dt
            crest=g&(rng.random(M)<dt*np.where((y>1.03)&(y<1.17),13.,1.4)*np.clip(-vy*3,0,1.5))
            c=np.nonzero(crest)[0];vh[c]=rng.uniform(.14,.40,len(c))+.38*rng.random(len(c))**3;h[c]=1e-5;air[c]=True;hop[c]=5;s[c]=.5;code[c]=rng.choice([8,9,11,12],len(c))
            for j in c:
                if j<n and rng.random()<.55:k=int(rng.integers(2,6));spawn(j,k,x[j]+rng.normal(0,.004,k),y[j]+rng.normal(0,.003,k),np.full(k,1e-4),vx[j]+rng.normal(0,.10,k),vy[j]*rng.uniform(.8,1.3,k),vh[j]*rng.uniform(.6,1.35,k),r[j]*rng.uniform(.16,.50,k))
            e=g&(y<1.012);air[e]=True;h[e]=1e-5;hop[e]=9;code[e]=9
        a=air&alive
        if a.any():
            vh[a]-=G*dt*(2.2 if t>BR else 1);h[a]+=vh[a]*dt;x[a]+=vx[a]*dt;y[a]+=vy[a]*dt
            if t>=BR:vy[a]+=ay*.8*dt
            d=np.stack((vx[a],vy[a],vh[a]),1)*np.where(vh[a]<0,-1,1)[:,None];L=np.linalg.norm(d,axis=1)[:,None];w=np.clip(L/.10,0,1);d=d/(L+1e-6)*w+np.array((0,0,1.))*(1-w);ax[a]+=(d-ax[a])*min(1,dt*22)
            i=np.nonzero(a&(h<=0)&(y>1.008))[0]
            if len(i):
                v=-vh[i];h[i]=0
                if t<BR:
                    for j,q in zip(i,v):
                        if q>.17 and j<n and hop[j]==0 and rng.random()<.08:
                            k=int(rng.integers(3,6));an=rng.uniform(0,6.28)+np.arange(k)*6.28/k+rng.normal(0,.3,k);sp=rng.uniform(.035,.10,k);st['splash']+=1
                            spawn(j,k,x[j]+np.cos(an)*r[j]*.8,y[j]+np.sin(an)*r[j]*.8,np.full(k,2e-4),np.cos(an)*sp,np.sin(an)*sp,q*rng.uniform(.38,.72,k),r[j]*rng.uniform(.14,.27,k))
                up=(hop[i]<2)&(v>.05);b=i[up];k=i[~up]
                vh[b]=v[up]*rng.uniform(.26,.44,len(b));vx[b]*=.35;vy[b]*=.35;hop[b]+=1;s[b]=-np.clip(v[up]*1.7,.1,.5);h[b]=1e-5;code[b]=np.where((code[b]>10),8,code[b])
                air[k]=False;vh[k]=0;code[k]=ses[k];s[k]=-np.clip(v[~up]*1.9,.05,.5);ax[k]=NORM(x[k],y[k])
                if t<BR:vx[k]=0;vy[k]=0
            alive[a&(h<-.55)]=False
        g=alive&~air;q=g.copy();q[:n]=False;fade[q]+=dt/.14;d=q&(fade>=1);alive[d]=False
        sv+=(-wob*wob*s-2*np.where(air,.10,.16)*wob*sv)*dt;s+=sv*dt;np.clip(s,-.75,.34 if t<BR else .6,out=s)
    for j in range(M):
        d=A[:,j,3]<0
        if d.any() and not d.all():
            idx=np.where(~d,np.arange(frames),frames*9);idx=np.minimum.accumulate(idx[::-1])[::-1];ok=d&(idx<frames);A[ok,j]=A[idx[ok],j];B[ok,j,:3]=B[idx[ok],j,:3]*1e-3;B[ok,j,3]=0
            last=np.nonzero(~d)[0][-1];A[last+1:,j]=A[last,j];B[last+1:,j,:3]=B[last,j,:3]*1e-3;B[last+1:,j,3]=0
        elif d.all():A[:,j,3]=8;A[:,j,2]=1.0;B[:,j,2]=1e-6
    return A,B,st

def shapes():
    """render script"""
    rng=np.random.default_rng(5);out=[]
    seg,rg=26,13
    def rev(prof,irr,split=None):
        v=[];f=[]
        for i in range(rg+1):
            q,z=prof(i/rg)
            for j in range(seg):b=2*pi*j/seg;k=irr(b);v.append((q*k*math.cos(b),q*k*math.sin(b),z))
        for i in range(rg):
            if split is not None and i==split:continue
            for j in range(seg):f.append((i*seg+j,(i+1)*seg+j,(i+1)*seg+(j+1)%seg,i*seg+(j+1)%seg))
        return np.array(v),f
    def sess(hgt):
        def pr(u):
            i=round(u*rg)
            if i>=rg-1:return (math.sin(1.80)*(rg-i),0.)
            a=i/(rg-2)*1.80;zb=math.cos(1.80);return math.sin(a),hgt*(math.cos(a)-zb)/(1-zb)
        return pr
    hg=(.74,.68,.62,.70,.58,.65,.52,.60);G_=[rng.uniform(0,6.28,4) for _ in range(8)]
    def flat(base,q_):
        for k in range(8):
            g=G_[k];am=(.03,.05,.08,.05,.12,.09,.16,.12)[k]
            out.append((f'水珠{k+base:02d}',*rev(sess(hg[k]*q_),lambda b,g=g,am=am:1+am*(.6*math.cos(2*b+g[0])+.45*math.cos(3*b+g[1])+.12*math.cos(5*b+g[2])),split=rg-2)))
    flat(0,1.)
    fl=((.02,.0,0),(.13,.05,0),(.22,.16,0),(.55,.34,.10),(.62,-.04,.22),(-.12,.02,0))
    for k,(a2,a3,a4) in enumerate(fl):
        g=rng.uniform(0,6.28)
        def pr(u):
            a=u*pi;c=math.cos(a);q=1+a2*(1.5*c*c-.5)+a3*(2.5*c**3-1.5*c)+a4*(35*c**4-30*c*c+3)/8;return math.sin(a)*q,c*q
        out.append((f'水珠{k+8:02d}',*rev(pr,lambda b:1+.03*math.cos(2*b+g))))
    for k,(ln,bend) in enumerate(((3.0,.5),(4.4,-.7),(2.3,.2),(5.4,.9))):
        ph=rng.uniform(0,6,3);v=[];f=[];ns=26;nc=12
        for i in range(ns+1):
            u=i/ns*2-1;e=max(0,1-abs(u)**(2.2+ln*.9))**.5;w=e*(.78+.17*math.sin(u*ln*1.9+ph[0])+.12*math.sin(u*ln*3.3+ph[1]));cx_=u*ln;cy_=bend*(u*u-.3)
            for j in range(nc):
                a=2*pi*j/nc;z=.92*(math.sin(a)+.30)/1.30*w;v.append((cx_,cy_+math.cos(a)*w,max(0,z)))
        for i in range(ns):
            for j in range(nc):f.append((i*nc+j,(i+1)*nc+j,(i+1)*nc+(j+1)%nc,i*nc+(j+1)%nc))
        f+=[tuple(range(nc)),tuple(ns*nc+j for j in range(nc))[::-1]];out.append((f'水珠{k+14:02d}',np.array(v),f))
    seg,rg=64,30;flat(18,.86)
    return out
