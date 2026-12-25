"""render script"""
import numpy as np, pickle, sys
RIM=51.; CAPR=7.2; TILT=np.radians(5.); FRONT=5.0; OPEN=15.5
L_STEM,L_HAIR=17.,14.5; S0,S1=L_STEM,L_STEM+L_HAIR; DROOP=np.radians(7.)
def zax(x): return RIM+CAPR/np.cos(TILT)-(x-FRONT)*np.tan(TILT)

_s=np.linspace(-1,S1+3,1400); _a=TILT+DROOP*np.clip((_s-S0)/L_HAIR,0,1.2)**1.5
_ds=_s[1]-_s[0]; _i0=np.argmin(abs(_s)); _cx=np.cumsum(np.cos(_a))*_ds; _cz=-np.cumsum(np.sin(_a))*_ds
_cx+=OPEN-_cx[_i0]; _cz+=zax(OPEN)-_cz[_i0]
def cen(s): return np.interp(s,_s,_cx),np.interp(s,_s,_cz),np.interp(s,_s,_a)
def s_of(x,z):
    s=np.interp(x,_cx,_s)
    for _ in range(3): cx,cz,a=cen(s); s=np.clip(s+(x-cx)*np.cos(a)-(z-cz)*np.sin(a),_s[0],_s[-1])
    cx,cz,a=cen(s); return s,(x-cx)*np.sin(a)+(z-cz)*np.cos(a),(x-cx)*np.cos(a)-(z-cz)*np.sin(a)
KA=[S0,S0+1.5,S0+5,S0+9,S1-2.5,S1]
_g=np.exp(-(np.arange(-90,91)*_ds/.75)**2/2); _g/=_g.sum()
_tab=[np.convolve(np.pad(np.interp(_s,KA,v),90,mode='edge'),_g,'valid') for v in([1.45,1.5,1.72,1.72,1.42,1.2],[1.45,1.4,1.12,.95,.80,.62])]
def bundle(s): return np.interp(s,_s,_tab[0]),np.interp(s,_s,_tab[1])
def ridge(ph,s):
    r=0
    for n,p,a in((17,.3,.5),(23,1.9,.45),(31,4.1,.35),(9,2.2,.5)): r=r+a*np.sin(n*ph+p+.22*np.sin(.7*s+n))
    return r
def coat(x,y,z):
    s,w,e=s_of(x,z); a,b=bundle(s); ph=np.arctan2(w/b,y/a)
    tongue=S0+3.2+1.6*np.sin(2*ph+1)+.9*np.sin(5*ph+.4)
    wet=1/(1+np.exp(-(s-tongue)/.45)); fade=np.clip((S1-1.2-s)/4,0,1)
    t=-.16+.27*wet+.10*np.clip((s-S0-6)/6,0,1)*wet; lo=np.where(w<0,1+.10*wet,1.)
    A=a+t+.030*ridge(ph,s)*(.35+.65*fade)*(1-.35*wet)*np.clip(fade+.1,0,1); B=(b+t+.030*ridge(ph,s)*np.clip(fade+.1,0,1))*lo
    c=1.0; q=np.clip(s-(S1-c+.12),0,None); q=q*q/(q+.12)/c+np.maximum(e,0)
    return (np.sqrt((y/A)**2+(w/B)**2+q**2)-1)*np.minimum(A,B)
XA,ZA,AA=cen(S1-1.4)
def bisect(f,o,d,far=4.,n=80):
    """render script"""
    t=np.linspace(0,far,n); lo=np.zeros(len(o)); hi=np.full(len(o),far); done=np.zeros(len(o),bool)
    for i in range(1,n):
        v=f(*(o+d*t[i]).T); k=(~done)&(v>0); lo[k],hi[k]=t[i-1],t[i]; done|=k
        if done.all(): break
    for _ in range(16):
        m=(lo+hi)/2; v=f(*(o+d*m[:,None]).T); hi=np.where(v>0,m,hi); lo=np.where(v>0,lo,m)
    return (lo+hi)/2
def under(x):
    s,_,_=s_of(x,ZA); cx,cz,a=cen(s); return float(cz-bisect(coat,np.array([[cx,0,cz]]),np.array([[0,0,-1.]]))[0])
R0=1.25; ZT=under(XA)+.55
def pivot(L):
    k=np.clip((L-.75)/2.2,0,1); k=k*k*(3-2*k); rho=.42+.75*k; return XA-R0-rho,under(XA-R0-rho)-rho,.40+1.0*k
NT,NF,NL,SEG=30,26,104,56
PH=np.arange(SEG)*2*np.pi/SEG
def prof_clean(z,r):
    z=np.maximum.accumulate(np.asarray(z,float)); k=np.concatenate([[True],np.diff(z)>1e-7]); return z[k],np.asarray(r)[k]
def levels(z,r,z0,n,g=(.42,.07)):
    """render script"""
    zz=[];q=np.linspace(0,1,12)
    for a,b in zip(range(len(z)-1),range(1,len(z))): zz.append(np.stack([z[a]+(z[b]-z[a])*q[:-1],r[a]+(r[b]-r[a])*q[:-1]],1))
    P=np.concatenate(zz+[[[z[-1],r[-1]]]]); k=P[:,0]>=z0; P=P[k]; P[0,0]=z0
    ds=np.hypot(*np.diff(P,axis=0).T); rm=(P[1:,1]+P[:-1,1])/2; w=ds/(g[0]*np.minimum(rm,.9)+g[1]+.05*np.clip(P[1:,0]*0,0,1)); c=np.concatenate([[0],np.cumsum(w)]); c/=c[-1]
    u=np.linspace(0,1,n+1)[:-1]+0; return np.interp(u,c,P[:,0]),np.interp(u,c,P[:,1]),P[-1,0]
def smooth(z,r):
    """render script"""
    for _ in range(2):
        q=r.copy(); q[2:-3]=.25*r[1:-4]+.5*r[2:-3]+.25*r[3:-2]; r=q
    return z,r
def hang(z,r):
    """render script"""
    z,r=smooth(*prof_clean(z,r)); L=z[-1]
    gd=np.arange(-.6,L+.02,.01); tb=np.where(gd<0,R0*np.sqrt(np.clip(1-(gd/.6)**2,0,1)),np.interp(gd,z,r)); w=np.exp(-(np.arange(-45,46)*.01/.14)**2/2); w/=w.sum()
    sm=np.convolve(np.pad(tb,45,mode='edge'),w,'valid'); k=np.clip((gd-1.2)/.6,0,1); tb=sm*(1-k)+tb*k; ts=np.gradient(tb,.01)
    def drop(x,y,zz):
        d=ZT-zz; rr=np.hypot(x-XA,y); R=np.interp(d,gd,tb); sl=np.clip(np.interp(d,gd,ts),-4,4); v=(rr-R)/np.sqrt(1+sl**2)
        v=np.where(d>L,np.hypot(rr,d-L),v); return np.where(d<-.6,np.hypot(rr,-.6-d),v)
    PX,PZ,K=pivot(L-.45)
    def f(x,y,zz):
        a,b=coat(x,y,zz),drop(x,y,zz); q=np.clip((x-XA+.4)/1.3,0,1); k=K+(min(K,.35)-K)*q*q*(3-2*q); _,ww,_=s_of(x,zz); j=np.clip((.35-ww)/.75,0,1); k=np.maximum(k*j*j*(3-2*j),1e-3); h=np.clip(1-abs(a-b)/k,0,None); return np.minimum(a,b)-h*h*k/4
    O,D=[],[]
    sp,_,_=s_of(PX,PZ); sp=float(sp); cx,cz,ap=cen(sp); d0=np.hypot(cx-PX,cz-PZ)
    for s in np.linspace(S0+.15,sp,NT,endpoint=False):
        x,zz,a=cen(s); n=np.array([np.sin(a),0,np.cos(a)]); O.append(np.repeat([[x,0,zz]],SEG,0)); D.append(np.cos(PH)[:,None]*n+np.sin(PH)[:,None]*np.array([0,1.,0]))
    a0=np.arctan2(cz-PZ,cx-PX)
    for i in range(NF+1):
        u=i/NF; a=a0*(1-u); e=np.array([np.cos(a),0,np.sin(a)]); w=u*u*(3-2*u); dd=d0*(1-w)+(XA-PX)*w
        O.append(np.repeat([[PX+e[0]*dd,0,PZ+e[2]*dd]],SEG,0)); D.append(np.cos(PH)[:,None]*e+np.sin(PH)[:,None]*np.array([0,1.,0]))
    zl,rl,zt=levels(z,r,ZT-PZ,NL)
    near=zl<max(ZT-PZ,0)+2.4; far=~near
    for zz in zl[1:][near[1:]]: O.append(np.repeat([[XA,0,ZT-zz]],SEG,0)); D.append(np.cos(PH)[:,None]*np.array([1.,0,0])+np.sin(PH)[:,None]*np.array([0,1.,0]))
    O=np.concatenate(O);D=np.concatenate(D); t=bisect(f,O,D); P=[O+D*t[:,None]]
    k=far.copy(); k[0]=False
    for zz,rr in zip(zl[k],rl[k]): P.append(np.stack([XA+rr*np.cos(PH),rr*np.sin(PH),np.full(SEG,ZT-zz)],1))
    P=np.concatenate(P); x,zz,a=cen(S0+.1)
    Q=P.reshape(-1,SEG,3); i=np.arange(len(Q))[:,None,None]; w=np.clip((i-(NT-9))/6,0,1)*np.clip((NT+NF+46-i)/46.,0,1)**2
    for _ in range(34):
        m=.25*(np.roll(Q,1,1)+np.roll(Q,-1,1))+.25*(np.concatenate([Q[:1],Q[:-1]])+np.concatenate([Q[1:],Q[-1:]])); Q=Q+.6*w*(m-Q)
    P=Q.reshape(-1,3)
    return np.concatenate([P,[[x,0,zz],[XA,0,ZT-zt]]])
def skin_faces(nr,seg):
    q=np.arange(nr*seg).reshape(nr,seg); a=q[:-1]; b=q[1:]; F=np.stack([a,np.roll(a,-1,1),np.roll(b,-1,1),b],-1).reshape(-1,4)
    t=nr*seg; T=[[t,int(q[0,(j+1)%seg]),int(q[0,j])] for j in range(seg)]+[[t+1,int(q[-1,j]),int(q[-1,(j+1)%seg])] for j in range(seg)]
    return F,np.array(T)

SW=dict(z=5.2,R=21.,Rl=150.,ang=np.radians(24.),x=float(XA),y=0.)
def base(x,y):
    dx,dy=x-SW['x'],y-SW['y']; c,s=np.cos(SW['ang']),np.sin(SW['ang']); u=dx*c+dy*s; v=-dx*s+dy*c
    return SW['z']-v*v/2/SW['R']-u*u/2/SW['Rl']
LC2=27000/(1.03*9810.)
def sessile(V,th):
    """render script"""
    def shoot(b):
        n=1500; ds=np.pi/b/n*1.1; r=z=p=v=0.; P=[(0.,0.)]
        for _ in range(n*3):
            k=2*b+z/LC2-(np.sin(p)/r if r>1e-9 else b); p2=p+k*ds/2; r+=np.cos(p2)*ds; dz=np.sin(p2)*ds; z+=dz; v+=np.pi*r*r*dz; p+=k*ds; P.append((r,z))
            if p>=th: break
        return v,P
    lo,hi=.02,6.
    for _ in range(34):
        m=np.sqrt(lo*hi); v,P=shoot(m)
        if v>V: lo=m
        else: hi=m
    P=np.array(P); return P[:,0],P[-1,1]-P[:,1]
NR2,SEG2=110,64; PH2=np.arange(SEG2)*2*np.pi/SEG2
def vol(z,r): return float(np.sum(np.pi*abs(np.diff(z))*(r[1:]**2+r[1:]*r[:-1]+r[:-1]**2)/3))
def rev(r,h,foot=True,wob=0.,nub=0.):
    """render script"""
    if foot: r=np.concatenate([r,r[-1]*np.linspace(.97,0,14)]); h=np.concatenate([h,np.zeros(14)])
    ds=np.hypot(np.diff(r),np.diff(h)); rm=(r[1:]+r[:-1])/2; w=ds/(.35*np.minimum(rm,1.)+.07);
    if foot: w[-14:]*=.22
    c=np.concatenate([[0],np.cumsum(w)]); u=np.linspace(0,1,NR2+2)*c[-1]; R=np.interp(u,c,r); H=np.interp(u,c,h)
    R1,H1=R[1:-1],H[1:-1]; k=1+wob*(.6*np.sin(2*PH2+.7)+.45*np.sin(3*PH2+2.1)+.25*np.sin(5*PH2))
    x=SW['x']+R1[:,None]*np.cos(PH2)*k+nub*(1-np.exp(-H1))[:,None]*.5; y=R1[:,None]*np.sin(PH2)*k+nub*(1-np.exp(-H1))[:,None]*.3
    q=np.exp(-np.clip(H1,0,None)/2.)[:,None]; z=H1[:,None]+SW['z']+(base(x,y)-SW['z'])*q
    P=np.stack([x,y,np.broadcast_to(z,x.shape)],-1).reshape(-1,3)
    return np.concatenate([P,[[SW['x']+nub*.5*(1-np.exp(-H[0])),nub*.3*(1-np.exp(-H[0])),H[0]+SW['z']],[SW['x'],0,H[-1]+SW['z']]]])
def smax(a,b,k): h=np.clip(1-abs(a-b)/k,0,None); return np.maximum(a,b)+h*h*k/4
def main(run,low,up,out):
    d=pickle.load(open(run,'rb')); Hs=d['H']; T=Hs[-1][0]; tt=np.array([h[0]-T for h in Hs]); st=[q for q in d['static'] if q[1][-1]>1.35]
    print('attach',XA,ZT,'first static V',st[0][0],'T',T)

    seq=[(-T-1-.12*(len(st)-i),)+tuple(q[1:]) for i,q in enumerate(st)]; Lp=seq[-1][1][-1]; rp=1e9
    for t,h in zip(tt,Hs):
        L=h[1][-1];
        if abs(L-Lp)>.09*(1+max(0,L-7)*.35) or abs(np.log(h[3]/rp))>.16 or t==tt[-1]: seq.append((t,h[1],h[2])); Lp=L; rp=h[3]
    print('hang keys',len(seq)); A=np.array([hang(z,r) for _,z,r in seq]); ta=np.array([q[0] for q in seq])
    U=pickle.load(open(up,'rb')); sq=[];Lp=1e9
    for h in U:
        L=h[1][-1]
        if Lp-L>.28 or h is U[-1] or (sq and h[0]-sq[-1][0]>.5): sq.append(h); Lp=L
    print('up keys',len(sq)); B=np.array([hang(h[1],h[2]) for h in sq]); tb=np.array([h[0] for h in sq])

    F=pickle.load(open(low,'rb')); zl=ZT-SW['z']; tf=np.array([h[0] for h in F]); tip=np.array([h[1][-1] for h in F]); tc=float(np.interp(zl,tip,tf)); V=vol(F[0][1],F[0][2])
    print('touch after %.4f s, speed %.0f mm/s, V %.2f'%(tc,np.interp(tc,tf,[0]+list(np.diff(tip)/np.maximum(np.diff(tf),1e-9))),V))
    C,tcs=[],[]
    for t in list(np.linspace(0,tc*.98,16)):
        h=F[int(np.argmin(abs(tf-t)))]; z,r=smooth(*prof_clean(h[1],h[2])); C.append(rev(r,zl-(z+(np.interp(t,tf,tip)-z[-1])),foot=False)); tcs.append(t)
    h=F[int(np.argmin(abs(tf-tc)))]; z,r=smooth(*prof_clean(h[1],h[2])); hf=z[-1]-z; v0=float((tip[-1]-tip[-8])/(tf[-1]-tf[-8])); Lf=hf[0]
    N=9
    for i in range(1,N+1):
        sh=Lf*(i/N)**1.0*1.0; dt=sh/v0; g=np.concatenate([np.linspace(0,1,60)**1.5*.6,np.linspace(.6,Lf+.5,260)[1:]]); rf=np.interp(g+sh,hf[::-1],r[::-1],right=0.)
        k=hf<sh; Va=max(vol(hf[k],r[k]) if k.sum()>1 else .02,.02); th=np.radians(150-52*min(1,1.5*i/N)); rs,hs=sessile(Va,th)
        o=np.argsort(hs,kind='stable'); rs2=np.interp(g,hs[o],rs[o],right=0.); R=np.where(rs2>0,smax(rf,rs2,.35),rf); R[(rs2<=0)&(rf<=0)]=0
        top=np.max(g[R>0]); m=g<=top; g2=np.append(g[m],top+.02); R2=np.append(R[m],0.)
        if i==N: break
        C.append(rev(R2[::-1],g2[::-1],wob=.01*i/N)); tcs.append(tc+dt)
    tl=tc+Lf/v0; Rr,tr=None,tl

    ths=np.radians([98,86,75,65,56,48,42,37,33,29,26]); S_=[sessile(V,a) for a in ths]; Rt=np.array([s[0][-1] for s in S_]); print('radii',Rt.round(2),'heights',[round(float(s[1][0]),2) for s in S_])
    R=float(Rt[2]); t=0.; tm=[];Rm=[]
    while t<8: th=np.interp(R,Rt,ths); tm.append(t);Rm.append(R); R+=.45*th**3*.01+.10*np.exp(-t/.02)*.0; t+=.01
    for t in(0.,.008,.02,.035,.06,.09,.13,.18,.25,.34,.46,.62,.85,1.15,1.55,2.1,2.9,4.,5.6,7.9):
        R=np.interp(t,tm,Rm); th=np.interp(R,Rt,ths); rs,hs=sessile(V,th); x=rs/rs[-1]
        J=lambda q:sum((-1)**m*(q/2)**(2*m)/np.prod(np.arange(1,m+1,dtype=float))**2 for m in range(14))
        am=.15*np.exp(-(t/.22)**.8)+.05*np.exp(-t/1.1); am2=.03*np.exp(-t/.09)
        dh=(am*J(3.8317*x)+am2*J(7.0156*x))*np.clip(hs/hs[0],0,1)**.45*min(1.,hs[0]*.6); nb=.34*np.exp(-(rs/(.30+.35*min(1,t/.5)))**2)*np.exp(-t/.26)
        hh=np.maximum(hs+dh+nb,0); hh*=V/vol(hh,rs) if 0 else 1.
        v=abs(np.sum(np.pi*(rs[1:]**2-rs[:-1]**2)*(hh[1:]+hh[:-1])/2)) if th<np.radians(90) else V; hh=hh*(V/v)
        C.append(rev(rs,hh,wob=.012+.012*min(1,t/1.5),nub=.5*np.exp(-t/.5))); tcs.append(tl+t)
    C=np.array(C); print('fall keys',len(C),'last R',R)
    F1,T1=skin_faces(NT+NF+NL,SEG); F2,T2=skin_faces(NR2,SEG2)
    np.savez_compressed(out,hang=A.astype('f4'),t_hang=ta,up=B.astype('f4'),t_up=tb,fall=C.astype('f4'),t_fall=np.array(tcs),F1=F1,T1=T1,F2=F2,T2=T2,t_touch=tc,XA=XA,ZT=ZT)
if __name__=='__main__': main(*sys.argv[1:5])
