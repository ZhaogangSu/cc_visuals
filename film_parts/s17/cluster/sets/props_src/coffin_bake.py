import numpy as np, cv2, os, sys
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as EDT
S='/tmp/claude-0/s/585939827411/scratchpad'; O=S+'/coffin2/t/'; rg=np.random.default_rng(20); HIN=S+'/c/20-07/dl/hin/'; WHAT=sys.argv[1:] or ['wood','atlas','scr','gold','k1']
def nz(h,w,sy,sx,seed):
    """render script"""
    r=np.random.default_rng(seed); a=r.standard_normal((int(h//max(1,sy/3))+4,int(w//max(1,sx/3))+4)).astype('f4')
    a=G(a,1.1); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC); return (a-a.mean())/a.std()
def fbm(h,w,s,seed,o=5,st=1,g=.55):
    t=0
    for i in range(o): t=t+nz(h,w,max(1,s/2**i),max(1,s*st/2**i),seed+i)*g**i
    return t/t.std()
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def save(n,a,q=88): cv2.imwrite(O+n,a,[cv2.IMWRITE_JPEG_QUALITY,q] if n.endswith('jpg') else [cv2.IMWRITE_PNG_COMPRESSION,9]); print(n,a.shape,round(os.path.getsize(O+n)/1e6,2),flush=True)
def u16(a): return (((np.clip(a,0,1)*65535).astype('u2')>>4)<<4)

def wood():
    D=cv2.imread(HIN+'Diffuse.jpg').astype('f4'); P=cv2.imread(HIN+'Displacement.jpg',0).astype('f4'); s=D.shape[0]/1932.
    B=[2,148,296,444,593,742,890,1040,1187,1336,1486,1634,1782,1930]
    def board(i,flipv=False,flipu=False,roll=0,a=9,b=9):
        y0,y1=int((B[i]+a)*s),int((B[i+1]-b)*s); d,p=D[y0:y1],P[y0:y1]
        if flipv: d,p=d[::-1],p[::-1]
        if flipu: d,p=d[:,::-1],p[:,::-1]
        return np.roll(d,roll,1),np.roll(p,roll,1)
    W,HM=6144,.64; MM=2200/W; H=int(HM*1000/MM)
    def solid(parts):
        """render script"""
        ov=int(26/MM); tot=sum(w for *_,w in parts); f=(H+ov*(len(parts)-1))/(tot/MM); L=[]; ref=np.array([88.,128.,172.])
        for (d,p),w in parts:
            h=int(w/MM*f)+1; d=cv2.resize(d,(W,h),interpolation=cv2.INTER_CUBIC); p=cv2.resize(p,(W,h),interpolation=cv2.INTER_CUBIC)
            lo=cv2.GaussianBlur(d,(0,0),110); L.append((d-lo*.86+ref*.86*(.6+.4*lo/lo.mean((0,1))),p-cv2.GaussianBlur(p,(0,0),110)))
        A,Q=L[0]
        for d,p in L[1:]:
            e=((A[-ov:]-d[:ov])**2).sum(-1).astype('f4'); e=cv2.GaussianBlur(e,(0,0),2); c=e.copy()
            for x in range(1,W): q=c[:,x-1]; c[:,x]+=np.minimum(q,np.minimum(np.r_[1e12,q[:-1]],np.r_[q[1:],1e12]))
            path=np.empty(W,int); path[-1]=c[:,-1].argmin()
            for x in range(W-2,-1,-1):
                j=path[x+1]; l=max(0,j-1); path[x]=l+c[l:j+2,x].argmin()
            m=ss(np.arange(ov)[:,None]-path[None],-7,7)[...,None].astype('f4')
            A=np.vstack([A[:-ov],A[-ov:]*(1-m)+d[:ov]*m,d[ov:]]); Q=np.vstack([Q[:-ov],Q[-ov:]*(1-m[...,0])+p[:ov]*m[...,0],p[ov:]])
        A,Q=A[:H],Q[:H]
        if len(A)<H: A=np.pad(A,((0,H-len(A)),(0,0),(0,0)),'edge'); Q=np.pad(Q,((0,H-len(Q)),(0,0)),'edge')
        fib=nz(H,W,1.2,60,5)*3.2+nz(H,W,2.4,150,6)*2.6+nz(H,W,1,14,7)*2.2; t=1+.07*fbm(H,W,900,8,3,4)
        return (A+fib[...,None])*t[...,None],Q+fib*.8
    def marks(h,seed,saw=1.):
        """render script"""
        yy,xx=np.mgrid[0:H,0:W].astype('f4'); v=yy*MM; u=xx*MM; r=np.random.default_rng(seed)
        w=v+6*nz(H,W,900,2500,seed)+2*nz(H,W,300,900,seed+1)+60; tw=43.; k=np.floor(w/tw); fr=w/tw-k; tr=r.uniform(-.16,.16,60)[(k%60).astype(int)]; plane=tr+.13*(2*fr-1)**2
        ch=.016*np.sin(u/8.7*2*np.pi+3*k)*ss(nz(H,W,120,500,seed+2),.6,1.6)
        ph=(u+.23*(v-320)+.00035*(v-320)**2+3.4*nz(H,W,500,260,seed+3))/6.3; am_=.6+.4*nz(H,W,60,220,seed+9); sv=.15*(np.abs((ph%1)*2-1)**1.6)*am_+.03*nz(H,W,60,9,seed+4)
        left=ss(nz(H,W,130,900,seed+5)+.35*nz(H,W,30,160,seed+6)-tr*2.,.25,1.0)*saw
        return h*.016+plane*(1-left)+ch*(1-left)+(sv-.10)*left, left
    def resin(n,seed):
        r=np.random.default_rng(seed); m=np.zeros((H//2,W//2),'f4')
        for _ in range(n):
            x,y=r.integers(200,W//2-200),r.integers(20,H//2-20); l=r.uniform(8,45)/MM/2
            cv2.ellipse(m,(int(x),int(y)),(int(l),int(r.uniform(.5,1.4)/MM/2)+1),r.uniform(-1.5,1.5),0,360,1,-1)
            for _ in range(r.integers(0,5)): cv2.circle(m,(int(x+r.normal()*l),int(y+r.normal()*9)),int(r.uniform(.6,2.0)/MM/2)+1,1.,-1)
        return cv2.resize(G(m,1.0),(W,H))
    def boardset(tag,parts,seed,saw,joints=()):
        A,Q=solid(parts); h,left=marks(Q,seed,saw); R=resin(16,seed)
        A*=(1-.05*left)[...,None]; A=A*(1-R[...,None]*np.array([.75,.45,.18])); h=h+R*.35
        A*=(1+.05*np.clip(h/.3,-1,1))[...,None]
        A*=1-ss(fbm(H,W,700,seed+30,5,2),.7,2.4)[...,None]*np.array([.26,.20,.14])
        for j,hw in joints:
            d=np.abs(np.arange(H)[:,None]*MM-j-1.5*np.sin(np.arange(W)[None]*MM/700.)); l=1-ss(d,.25,.75+hw); A*=(1-.72*l)[...,None]; h=h-l*.7
        save(f'cedar_{tag}.jpg',np.clip(A*1.10,0,255).astype('u1'),84); np.save(O+f'h_{tag}.npy',cv2.resize(h.astype('f4'),(1100,320),interpolation=cv2.INTER_AREA))
        save(f'cedar_{tag}_h.jpg',np.clip(128+h*150,0,255).astype('u1'),88); save(f'cedar_{tag}_r.jpg',np.clip(cv2.resize(R,(W//4,H//4))*255,0,255).astype('u1'),80)
    boardset('floor',[(board(7,True),150),(board(3,False,False,900),205),(board(10,True,False,2100),185),(board(5,False,True,500),150)],41,.8)
    boardset('side',[(board(5,True,False,300),160),(board(9,False,True,1400),170),(board(7,False,True,2600),165),(board(3,True,True,3000),160)],77,.55,joints=((213,.25),(418,.15)))

def atlas():
    px=1.25; AW,AH=1760,3440; J=np.zeros((AH,AW),'f4'); DU=np.zeros_like(J); SM=np.zeros_like(J); T=np.zeros_like(J); U=np.arange(AW)*px
    row=lambda m:int(m*1000/px)
    h=nz(AH,AW,3.2,260,1)*.012+nz(AH,AW,7,500,2)*.016+nz(AH,AW,28,300,3)*.05
    def joint(v0,slope,dep=.16,step=.10,u0=0,u1=2200,bow=1.2,seed=0):
        """render script"""
        r=np.random.default_rng(seed+int(v0*7)); c=(v0*1000+slope*(U-1100)+bow*np.sin(U/2200*np.pi*r.uniform(1,2.4)+r.uniform(0,6)))/px; a,b=int(c.min()-60),int(c.max()+60); d=(np.arange(a,b)[:,None]-c[None])*px
        gate=(ss(U,u0-1,u0+12)*(1-ss(U,u1-12,u1+1)))[None]; am=(1+.55*np.interp(U,np.linspace(0,2200,24),r.uniform(-1,1,24)))[None]*gate
        h[a:b]-=(dep*np.exp(-(d/2.0)**2)+.05*np.exp(-(d/9)**2))*am; h[a:b]+=step*np.exp(-np.abs(d)/45)*np.sign(d)*.5*(1-np.exp(-(d/2.0)**2))*np.interp(U,np.linspace(0,2200,9),r.uniform(-1,1,9))[None]*gate
        J[a:b]=np.maximum(J[a:b],np.exp(-(d/1.05)**2)*np.clip(am,0,1))
    def plug(u,v,w=22,hh=22,rot=0.,sgn=1.,rnd=False):
        """render script"""
        c,r=int(u/px),int(v*1000/px); k=34; yy,xx=np.mgrid[-k:k+1,-k:k+1]*px; ca,sa=np.cos(rot),np.sin(rot); X,Y=ca*xx+sa*yy,-sa*xx+ca*yy
        d=(np.hypot(X,Y)-w/2) if rnd else np.maximum(np.abs(X)-w/2,np.abs(Y)-hh/2); s_=np.s_[r-k:r+k+1,c-k:c+k+1]
        if r<k or c<k or h[s_].shape!=d.shape: return
        h[s_]+=sgn*.085*(1-ss(d,-3,1.5))-.10*np.exp(-(d/1.5)**2); J[s_]=np.maximum(J[s_],np.exp(-(d/.95)**2)*.9)
    for q,v0 in enumerate((0,.68)):
        joint(v0+.215+.012*q,-.012 if q else .010,seed=q); joint(v0+.425-.014*q,.014 if q else -.008,.12,seed=q+5)
        for u in np.linspace(170,2030,7):
            plug(u+rg.normal()*9,v0+.250+.012*q+rg.normal()*.002,24,20,rg.normal()*.05,rg.choice([1,-1,.6])); plug(u+130+rg.normal()*9,v0+.462-.014*q+rg.normal()*.002,20,20,rg.normal()*.05,rg.choice([1,-1,.6]))
        for vv in (.06,.105,.5,.56):
            for u in(62,2126): plug(u+rg.normal()*3,v0+vv+rg.normal()*.004,17,17,0,rg.choice([1,-1]),True)
    for v,sl in((.20,.008),(.545,-.004),(.90,-.009)): joint(1.36+v,sl,.14,seed=int(v*100))
    for u in np.linspace(240,1960,6):
        for v in(.235,.580,.865): plug(u+rg.normal()*14+(v>.5)*90,1.36+v+rg.normal()*.002,22,20,rg.normal()*.06,rg.choice([1,-1,.7]))
    for v in(.165,.395): joint(3.60+v,.006,.13,u0=-20,u1=1320,seed=int(v*90))
    for _ in range(34):
        u,v=rg.integers(60,AW-60),rg.integers(50,row(2.9)); r=rg.uniform(5,13)/px; yy,xx=np.mgrid[-40:41,-40:41]; d=np.hypot(xx/1.25,yy)/r; h[v-40:v+41,u-40:u+41]+=rg.choice([.10,-.08,.06])*np.exp(-d**4)-.05*np.exp(-((d-1)/.18)**2)
    soft=G(h,1.25)
    def sag(v0,sgn,amp=.42,w=15,u0=0,u1=2200,seed=0):
        """render script"""
        r=np.random.default_rng(seed); n1=np.interp(U,np.linspace(0,2200,60),G(r.standard_normal(60),1.0)*1.6); edge=w*np.clip(1+.5*n1+.16*np.interp(U,np.linspace(0,2200,190),r.standard_normal(190)),.3,2.5)
        gate=ss(U,u0,u0+10)*(1-ss(U,u1-10,u1)); am=np.clip(np.interp(U,np.linspace(0,2200,30),r.uniform(.05,1.3,30)),0,1.3)*gate; d=(np.arange(0,70)*px)[:,None]
        f=amp*am[None]*(ss(d,-2,1)*(1-ss(d,edge[None]*.6,edge[None]*1.35)))
        for _ in range(int(9*(u1-u0)/2200)+1):
            c=r.uniform(u0+20,u1-20); L=r.uniform(16,55); b=r.uniform(2.2,4.2); f=np.maximum(f,r.uniform(.25,.5)*np.where(d<4,1.35,1.)*(1-ss(d,L*.4,L))*np.exp(-((U[None]-c-1.5*np.sin(d/9))/b)**2))
        idx=row(v0)+np.arange(70)*sgn; ok=(idx>=0)&(idx<AH); T[idx[ok]]+=f[ok]; DU[idx[ok]]=np.maximum(DU[idx[ok]],(f/.42)[ok])
    for v0,sg_,sd in((.012,1,1),(.692,1,2),(1.372,1,3),(2.418,-1,4),(2.52,1,5),(2.78,1,6)): sag(v0,sg_,seed=sd)
    for u0,w_,v0 in((0,220,3.02),(240,220,3.02),(480,220,3.02),(720,220,3.02),(980,920,3.02),(0,640,3.615),(720,560,3.615),(1340,800,3.60),(1340,800,3.82),(1340,800,4.02)): sag(v0+.01,1,.30,10,u0,u0+w_,seed=u0+int(v0*100))
    nib=np.zeros_like(h); k=2600; nib[rg.integers(0,AH,k),rg.integers(0,AW,k)]=rg.uniform(.2,1,k); nib=G(nib,.8)/.25
    save('atlas_h.png',u16((soft+G(T,1.3)+nib*.05+1.5)/3))
    def hand(u,v,ang,L,sc=1.,a=1.):
        lay=np.zeros((420,420),'f4'); c=np.array([210.,210.]); d=np.array([np.cos(ang),np.sin(ang)]); n=np.array([-d[1],d[0]]); jit=rg.uniform(-12,12,5)
        for f in range(rg.integers(2,5)):
            fa=rg.uniform(.15,1); p=c+n*((f-1.5)*19+rg.normal()*2.5)*sc/px+d*jit[f]*1.6/px; l_=L*rg.uniform(.6,1.1)/px
            for i in range(12):
                t=i/11; q=p+d*l_*t+n*7*np.sin(t*1.5+f*.2)*L/200; cv2.ellipse(lay,(int(q[0]),int(q[1])),(max(2,int(9*sc/px)),max(2,int(6.6*sc/px))),float(np.degrees(ang)),0,360,float((1-.75*t)*fa),-1)
        lay=G(lay,1.6); r0,c0=int(v*1000/px)-210,int(u/px)-210; y0,x0=max(0,-r0),max(0,-c0); y1,x1=min(420,AH-r0),min(420,AW-c0); s_=np.s_[r0+y0:r0+y1,c0+x0:c0+x1]; SM[s_]=np.maximum(SM[s_],lay[y0:y1,x0:x1]*a)
    for u in(210,330,900,1010,1620,1740,1990): hand(u,1.41,np.pi/2+rg.normal()*.3,rg.uniform(20,110)); hand(u+rg.normal()*60,2.36,-np.pi/2+rg.normal()*.3,rg.uniform(20,110))
    for v0 in(0,.68):
        for _ in range(9): hand(rg.uniform(60,2140),v0+rg.uniform(.3,.6),rg.uniform(0,6.28),rg.uniform(10,220),a=rg.uniform(.4,1))
    for u,v in((90,3.72),(560,3.95),(520,3.70),(120,4.02),(60,3.30),(330,3.25),(1200,3.12),(1650,3.13)): hand(u,v,rg.uniform(0,6.28),rg.uniform(10,120),a=rg.uniform(.5,1))
    SM=np.clip(SM*(.62+.35*nz(AH,AW,5,5,9)),0,1); SM=np.maximum(SM,ss(fbm(AH,AW,260,21,4,3.),.8,2.2)*(.5+.5*np.sin(nz(AH,AW,8,700,22)*3))*.34); dr=np.zeros_like(h)
    for _ in range(70): cv2.circle(dr,(int(rg.integers(0,AW)),int(rg.integers(0,AH))),int(rg.uniform(2,7)),float(rg.uniform(.3,.8)),1)
    SM=np.maximum(SM,G(dr,.6)); save('atlas_m.jpg',(np.clip(np.stack([DU,SM,J],-1),0,1)*255).astype('u1'),88)

def scr():
    n=2048; sc=np.zeros((n,n),'f4')
    def ln(x,y,a,L,v,cur):
        t=np.linspace(0,1,24); p=np.stack([x+np.cos(a+cur*t)*L*t,y+np.sin(a+cur*t)*L*t],1)
        for ox in(0,-n,n):
            for oy in(0,-n,n):
                q=p+[ox,oy]
                if q[:,0].max()<0 or q[:,1].max()<0 or q[:,0].min()>n or q[:,1].min()>n: continue
                cv2.polylines(sc,[np.round(q*16).astype('i4').reshape(-1,1,2)],False,float(v),1,cv2.LINE_AA,4)
    for _ in range(1500): ln(*rg.uniform(0,n,2),rg.normal()*.35+(rg.random()<.25)*rg.uniform(0,3.14),rg.exponential(150)+30,rg.uniform(.08,.35),rg.normal()*.5)
    for _ in range(45): ln(*rg.uniform(0,n,2),rg.uniform(0,6.28),rg.exponential(160)+40,rg.uniform(.6,1),rg.normal()*.5)
    save('scratch.jpg',(np.clip(sc,0,1)*255).astype('u1'),82)

def gold():
    n=4096; z=n/2048; mm=400/n; nq=lambda sy,sx,sd,sh=(n,n):nz(*sh,sy*z,sx*z,sd)
    m=cv2.imread(S+'/tex_out/shou_mask.png',cv2.IMREAD_UNCHANGED); print('mask',m.shape,m.min(),m.max()); m=m if m.ndim==2 else (m[...,3] if m.shape[2]==4 and m[...,:3].std()<1 else m[...,:3].max(-1))
    m=cv2.resize(m.astype('f4')/m.max(),(n,n),interpolation=cv2.INTER_CUBIC); m=G(m,3.); yy,xx=np.mgrid[0:n,0:n].astype('f4')
    m=cv2.remap(m,xx+(nq(90,90,51)*2.2+nq(16,16,52)*.3)*z,yy+(nq(90,90,53)*2.2+nq(16,16,54)*.3)*z,cv2.INTER_LINEAR); sd=((EDT(m>.5)-EDT(m<=.5))*mm).astype('f4')
    mh=cv2.resize(G(m,5.),(2048,2048),interpolation=cv2.INTER_AREA); cs,_=cv2.findContours((mh>.5).astype('u1'),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); L=[]
    for q in cs:
        q=q[:,0].astype(float)
        if len(q)<80: continue
        q=np.stack([np.real(np.fft.ifft(np.fft.fft(q[:,k])*np.exp(-(np.fft.fftfreq(len(q))*14)**2))) for k in(0,1)],1); L.append((q[::5]+.5)/2048)
    np.savez(O+'gold_outline.npz',*L); np.save(O+'gold_inside.npy',cv2.resize((EDT(mh>.5)*400/2048).astype('f4'),(1024,1024))); print('outline loops',len(L),sum(map(len,L)))
    bole=ss(sd+.12*nq(9,9,55),-.9,-.3)
    col=np.zeros((n,n,3),'f4'); cov=np.zeros((n,n),'f4'); lh=np.zeros((n,n),'f4'); ro=np.full((n,n),.5,'f4'); od=np.ones((n,n),'f4')
    cells=[(i,j) for j in range(-1,13) for i in range(-1,13)]; cells.sort(key=lambda c:c[0]*1.0+c[1]*.35+rg.normal()*.8); side=40.
    for k,(i,j) in enumerate(cells):
        cx,cy=(i+.5)*36+rg.normal()*2.2+(j%2)*7,(j+.5)*36+rg.normal()*2.2; a=rg.normal()*.09; y0,y1=[int(np.clip(v/mm,0,n)) for v in(cy-36,cy+36)]; x0,x1=[int(np.clip(v/mm,0,n)) for v in(cx-36,cx+36)]
        if y1-y0<8 or x1-x0<8: continue
        b=np.s_[y0:y1,x0:x1]; X,Y=xx[b]*mm-cx,yy[b]*mm-cy; p=np.cos(a)*X+np.sin(a)*Y; q=-np.sin(a)*X+np.cos(a)*Y; sh=X.shape; e=side/2-np.maximum(np.abs(p),np.abs(q)); e=e+nq(9,9,900+k,sh)*.28+np.minimum(0,nq(34,34,1300+k,sh)+1.1)*2.4
        wr=np.zeros(sh,'f4'); tear=np.zeros(sh,'f4'); w1,w2=nq(60,60,3000+k,sh),nq(24,24,4000+k,sh)
        for _ in range(rg.integers(7,16)):
            an=rg.uniform(0,np.pi); dl=np.cos(an)*p+np.sin(an)*q-rg.uniform(-22,22)+w1*rg.uniform(-1.6,1.6); al=-np.sin(an)*p+np.cos(an)*q-rg.uniform(-15,15); wr+=rg.uniform(.3,1)*np.exp(-(dl/rg.uniform(.12,.32))**2)*np.exp(-(al/rg.uniform(5,17))**2)
        for _ in range(rg.integers(0,4)):
            an=rg.uniform(0,np.pi); dl=np.cos(an)*p+np.sin(an)*q-rg.uniform(-18,18)+w2*1.1; al=-np.sin(an)*p+np.cos(an)*q-rg.uniform(-18,18); tear=np.maximum(tear,np.exp(-(dl/rg.uniform(.2,.6))**2)*np.exp(-(al/rg.uniform(3,9))**2))
        al=ss(e,-.05,.12)*(1-ss(tear,.45,.6)); new=al>.5; ex=cov[b]*al; c=np.array([rg.uniform(.98,1.),rg.uniform(.69,.75),rg.uniform(.26,.33)])*rg.uniform(.93,1.); tint=1+.05*nq(40,40,2000+k,sh)
        col[b]=np.where(new[...,None],c*tint[...,None]*(1+.07*(ex>.5))[...,None],col[b]); lh[b]=lh[b]*(1-.45*al)+al*(.5+wr)+al*.9*np.exp(-np.clip(e,0,9)/.35); ro[b]=np.where(new,rg.uniform(.25,.40)+.10*np.clip(wr,0,1),ro[b]); cov[b]=np.maximum(cov[b],al); od[b]=np.where(new,k/len(cells),od[b])
    rub=fbm(n,n,240*z,61,6); edge=np.exp(-np.clip(sd,0,99)/2.2); wear=ss(rub*.9+1.6*edge+.6*nq(3,60,62)+.35*nq(1.5,1.5,63)+.45*nq(14,14,69),2.75,3.1)
    wx,wy=nq(26,26,71)*9,nq(26,26,72)*9; cr1=nq(9,9,73); cr2=nq(4.5,4.5,74); sm=lambda a:cv2.remap(a,xx+wx,yy+wy,cv2.INTER_LINEAR); crink=np.clip(1-np.abs(sm(cr1))/.22,0,1)**2*ss(nq(60,60,75),-.6,.9)+.55*np.clip(1-np.abs(sm(cr2))/.25,0,1)**2*ss(nq(50,50,76),-.3,1.1)
    kk=1100; pin=np.zeros((n,n),'f4')
    for x,y,r in zip(rg.uniform(0,n,kk),rg.uniform(0,n,kk),.12+rg.exponential(.16,kk)): cv2.circle(pin,(int(x*16),int(y*16)),int(r/mm*16),1.,-1,cv2.LINE_AA,4)
    pin=np.maximum(G(pin,.6),ss(nq(3.5,3.5,64)+.8*nq(70,70,65),3.1,3.4))
    g=ss(sd+.07*nq(5,5,66),-.9,-.6); au=np.clip(g*cov*(1-wear*.93)*(1-np.clip(pin,0,1)),0,1)
    thin=(ss(rub+.5*nq(6,40,77),.1,1.7)*.10)[...,None]; col=col*(1-thin)+thin*np.array([.80,.30,.08]); bc=np.array([.30,.055,.022])*(1+.16*nq(30,30,67))[...,None]
    save('gold_c.jpg',(np.clip(bc+(col-bc)*ss(au,.1,.6)[...,None],0,1)**(1/2.2)*255)[...,::-1].astype('u1'),84)
    save('gold_m.jpg',(np.stack([bole,np.clip(ro+.12*thin[...,0]+.05*nq(20,20,78),.12,1),au],-1)*255).astype('u1'),88)
    save('gold_o.png',(cv2.resize(od,(1024,1024),interpolation=cv2.INTER_NEAREST)*255).astype('u1'),92)
    hh=bole*.42+au*(.03*np.clip(lh,0,3)*.5+.016*crink)+nq(30,30,68)*.012*bole; fold=sum(a_*np.abs(cv2.remap(nq(k_,k_,80+i_),xx+wx*.6,yy+wy*.6,cv2.INTER_LINEAR)) for i_,(k_,a_) in enumerate(((70,.014),(14,.002)))); hh=hh+g*fold*ss(nq(120,120,90),-1.3,.4); save('gold_h.png',u16(cv2.resize(G(hh,.8),(2048,2048),interpolation=cv2.INTER_AREA)/.8))
def k1():
    """render script"""
    os.makedirs(O+'k1',exist_ok=True)
    for f in ('atlas_h.png','atlas_m.jpg','scratch.jpg','gold_c.jpg','gold_m.jpg','gold_o.png','gold_h.png','cedar_floor.jpg','cedar_floor_h.jpg','cedar_floor_r.jpg','cedar_side.jpg','cedar_side_h.jpg','cedar_side_r.jpg'):
        a=cv2.imread(O+f,-1); s=min(1.,1024/max(a.shape[:2])); save('k1/'+f,cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST if f=='gold_o.png' else cv2.INTER_AREA),85)
for w in WHAT: globals()[w]()
