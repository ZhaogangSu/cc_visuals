"""render script"""
import json,math,os,random,sys,struct,zlib
import numpy as np
from sum_timing import *
HERE=os.path.dirname(os.path.abspath(__file__)); R=random.Random(56); NR=np.random.default_rng(56)
C=np.array(json.load(open(os.path.join(HERE,'glass_fit.json')))['c'])
def gy(x,z): x=np.asarray(x,float); z=np.asarray(z,float); return sum(C[i*5+b]*x**a*(z-1.23)**b for i,a in enumerate((0,2,4)) for b in range(5))
ZT=np.linspace(1.045,1.425,400); ST=np.r_[0,np.cumsum(np.hypot(np.diff(ZT),np.diff(gy(.30,ZT))))]
z2s=lambda z: np.interp(z,ZT,ST); s2z=lambda s: np.interp(s,ST,ZT)
X0,X1,S0,S1=.03,.59,0.,float(ST[-1]); PX=.00025; W,H=round((X1-X0)/PX),round((S1-S0)/PX)
c_,s_=math.cos(math.radians(EL)),math.sin(math.radians(EL)); E=np.array(EYE)
def onglass(u,v):
    d=np.array((u,c_-v*s_,s_+v*c_)); lo,hi=.1,1.2
    for _ in range(30):
        k=(lo+hi)/2; p=E+d*k
        if p[1]<gy(p[0],p[2]): lo=k
        else: hi=k
    return float(p[0]),float(z2s(p[2])),k

def curve(P,n=14):
    P=np.array(P,float)
    if len(P)<3: return np.linspace(P[0],P[-1],n)
    Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for u in np.linspace(0,1,n,endpoint=False): o.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    return np.array(o+[P[-1]])
G={'3':(.70,[[(.07,.84),(.19,.98),(.43,.96),(.52,.79),(.42,.61),(.23,.53),(.45,.47),(.58,.27),(.46,.06),(.22,-.01),(.02,.12)]]),
 '0':(.74,[[(.42,.95),(.20,.93),(.07,.66),(.07,.30),(.22,.03),(.44,.05),(.58,.34),(.56,.70),(.40,.95),(.27,.97)]]),
 'O':(.74,[[(.36,.98),(.15,.85),(.05,.52),(.10,.16),(.29,.0),(.50,.12),(.60,.48),(.52,.83),(.34,.99),(.22,.93)]]),
 'o':(.78,[[(.34,.90),(.17,.97),(.03,.70),(.06,.24),(.27,-.02),(.52,.14),(.61,.52),(.50,.88),(.27,.93),(.16,.80)]]),
 'c':(.70,[[(.50,.86),(.30,.99),(.10,.78),(.04,.40),(.16,.05),(.37,.02),(.52,.27),(.55,.62),(.46,.84)]]),
 'q':(.76,[[(.25,1.02),(.08,.75),(.08,.33),(.25,.04),(.47,.06),(.60,.40),(.55,.78),(.36,.96),(.20,.91),(.30,.80)]]),
 'i':(.40,[[(.20,1.03),(.205,.7),(.17,.33),(.16,.0)]]),
 'j':(.46,[[(.02,.70),(.13,.84),(.25,.98),(.23,.62),(.24,.28),(.20,.02)]]),
 '1':(.44,[[(.05,.78),(.15,.89),(.23,1.0),(.225,.7),(.21,.35),(.22,-.01)]]),
 'l':(.44,[[(.09,.83),(.17,.92),(.24,1.01),(.21,.65),(.20,.3),(.18,-.02)]]),
 '4':(.80,[[(.37,1.02),(.24,.74),(.04,.36),(.10,.335),(.38,.35),(.68,.38)],[(.50,.68),(.48,.35),(.455,-.05)]]),
 '6':(.72,[[(.50,.98),(.28,.82),(.10,.48),(.08,.17),(.27,.0),(.51,.09),(.56,.31),(.40,.48),(.20,.42),(.09,.27)]]),
 'b':(.72,[[(.47,1.01),(.30,.84),(.13,.52),(.07,.20),(.24,.01),(.49,.06),(.58,.28),(.45,.45),(.24,.43),(.10,.24)]]),
 '8':(.72,[[(.47,.84),(.30,.98),(.12,.86),(.16,.66),(.38,.51),(.53,.27),(.40,.03),(.17,.03),(.08,.24),(.24,.47),(.45,.66),(.50,.88)]]),
 '+':(.80,[[(.05,.46),(.33,.48),(.62,.51)],[(.35,.77),(.34,.5),(.33,.19)]]),
 '=':(.86,[[(.04,.62),(.3,.65),(.64,.66)],[(.06,.34),(.35,.35),(.66,.38)]]),
 '÷':(.88,[[(.03,.46),(.35,.49),(.66,.52)],[(.35,.82),(.356,.80)],[(.35,.17),(.356,.15)]])}
V=np.zeros((H,W),np.float32); ON=np.full((H,W),39.,np.float32); AC=np.zeros((H,W),np.float32); ORD=[]
strokes=[]
def drag(P,t0,t1,w,lift=True):
    P=np.array(P,float); d=np.hypot(*np.diff(P,axis=0).T); sl=np.r_[0,np.cumsum(d)]; tot=max(sl[-1],1e-6); n=max(3,int(tot/.0012)); q=np.linspace(0,tot,n); x=np.interp(q,sl,P[:,0]); y=np.interp(q,sl,P[:,1])
    ph=R.uniform(0,9); x=x+.00022*np.sin(q*190+ph)+.00012*np.sin(q*520+2*ph); y=y+.00022*np.sin(q*170+3*ph)+.00012*np.sin(q*470+ph)
    h=np.unwrap(np.arctan2(np.gradient(y),np.gradient(x))); bend=np.convolve(np.pad(np.abs(np.gradient(h,q)),4,'edge'),np.ones(9)/9,'valid') if n>10 else np.zeros(n)
    slow=1+np.minimum(bend*.010,1.3)+1.2*np.exp(-q/.006)+.9*np.exp(-(tot-q)/.006); t=np.r_[0,np.cumsum((slow[1:]+slow[:-1])/2)]; t=t0+(t1-t0)*t/t[-1]
    ww=w*(1.04+.22*np.exp(-q/.007)+.13*np.sin(q*70+ph)+.05*np.sin(q*230+ph*2)+np.minimum(bend*.0016,.15)-.10*np.clip((slow.max()-slow)/max(1e-6,slow.max()-1),0,1)-((.58*np.exp(-(tot-q)/.0055)+.26*q/tot) if lift else 0))
    for i in range(n-1):
        a=np.array((x[i],y[i])); b=np.array((x[i+1],y[i+1])); r=2.15*w*1.3
        i0,i1=[int(np.clip((g-X0)/PX,0,W-1)) for g in (min(a[0],b[0])-r,max(a[0],b[0])+r)]; j0,j1=[int(np.clip((g-S0)/PX,0,H-1)) for g in (min(a[1],b[1])-r,max(a[1],b[1])+r)]
        X,Y=np.meshgrid(X0+np.arange(i0,i1)*PX,S0+np.arange(j0,j1)*PX); e=b-a; L=max(math.hypot(*e),1e-9); g=np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/L**2,0,1); dx=X-a[0]-g*e[0]; dy=Y-a[1]-g*e[1]
        wl=ww[i]+(ww[i+1]-ww[i])*g; v=np.clip(1-np.hypot(dx,dy)/wl/2,0,1); T=t[i]+(t[i+1]-t[i])*g; sg=np.clip((dy*e[0]-dx*e[1])/L/wl,-1,1)
        v_=V[j0:j1,i0:i1]; o_=ON[j0:j1,i0:i1]; m=((v>v_)&~((v_>=.5)&(o_<T)))|((v>=.5)&(v_>=.5)&(T<o_)); m&=v>0; o_[m]=T[m]; AC[j0:j1,i0:i1][m]=sg[m]; v_[m]=np.maximum(v_,v)[m]
    strokes.append((x,y,t,ww,h))
PAD=.0035; THIN=.0026; log=[]
def put(P,t0,t1,w=PAD,lift=True): log.append((round(t0,2),round(t1,2))); drag([onglass(*p)[:2] for p in P],t0,t1,w,lift)
def write(txt,u,v,h,t0,t1):
    S=[]
    for ch in txt:
        adv,st=G[ch]; a=R.uniform(-.10,.06); k=h*R.uniform(.88,1.07); dy=h*R.uniform(-.05,.06)
        for s in st: S.append([(u+k*(x-a*y),v+dy+k*(y+a*x)) for x,y in curve(s)])
        u+=adv*h
    L=[sum(math.dist(a,b) for a,b in zip(s,s[1:]))+.35*h for s in S]; q=(t1-t0)/sum(L); t=t0
    for s,l in zip(S,L): put(s,t,t+.80*l*q); t+=l*q
    return u
HH=.066; X=-.232; ND=X+.80*HH; r1,r2,r3=.092,.010,-.084
write('3Oo',ND+.004,r1,HH,N300,N300+1.25)
write('+',X,r2+.002,HH*.95,N110-.12,N110+.33); write('1iq',ND,r2,HH,N110+.42,N110+1.2)

BX,BY=.026,.086; put(curve([(BX+.004,BY+.033),(BX-.001,BY-.001),(BX+.003,BY-.032),(BX+.07,BY-.035),(BX+.160,BY-.031),(BX+.166,BY+.002),(BX+.161,BY+.032),(BX+.08,BY+.036),(BX-.004,BY+.031)],10),BOX,BOX+.46,THIN)
put([(BX+.032+.0115*math.cos(1+.42*k),BY+.0125*math.sin(1+.42*k)) for k in range(17)],MAN,MAN+.12,THIN*.8); put(curve([(BX+.045,BY),(BX+.075,BY-.001),(BX+.105,BY+.001)]),MAN+.15,MAN+.22,THIN*.8)
put([(BX+.075,BY+.019),(BX+.058,BY+.001),(BX+.077,BY-.018)],MAN+.25,MAN+.32,THIN*.8); put([(BX+.137,BY+.016),(BX+.104,BY+.001),(BX+.138,BY-.014)],MAN+.35,MAN+.42,THIN*.8)
for k in range(6): a_=BX+.034+.048*(k%3)+R.uniform(-.005,.005); y_=BY+(.050 if k<3 else -.050); put([(a_+R.uniform(-.003,.003),y_+.0095),(a_,y_-.0095)],SIX+.088*k,SIX+.088*k+.055,THIN)
put(curve([(X-.012,r2-.0175),(-.13,r2-.015),(-.07,r2-.016),(.002,r2-.012)]),RULE,RULE+.36)
u=write('4jc',ND-.004,r3,HH*1.06,N410,SIT-.02)
u=write('÷6',u+.012,r3+.002,HH,NDIV,NDIV+.72); u=write('=',u+.004,r3+.002,HH*.92,N68-.1,N68+.22); u0=u; u=write('b8',u+.012,r3+.001,HH*1.04,N68+.30,N68+1.0)
put([(u+.053,r3-.006),(u+.0555,r3+.0015)],TAP,TAP+.05,PAD*1.15,False); TI=len(strokes)-1
cx,cy=(u0+u)/2+.004,r3+.036; put([(cx+(.060+.004*k/60)*math.cos(1.15+k*6.9/60),cy+(.051+.002*math.sin(k/13))*math.sin(1.15+k*6.9/60)) for k in range(61)],RING,RING+.72)

B=[]
pix=lambda x,s:(int(np.clip((s-S0)/PX,0,H-1)),int(np.clip((x-X0)/PX,0,W-1)))
LN=lambda m,sg,lo,hi: float(np.clip(m*math.exp(R.gauss(0,sg)),lo,hi))
for (x,y,t,w,h) in strokes:
    n=len(x); q=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    for i in range(n):
        for side in (1,-1):
            nx,ny=-math.sin(h[i])*side,math.cos(h[i])*side; low=max(0,-ny)
            for _ in range(2 if low>.4 else 1):
              if R.random()<.66+.30*low:
                k=w[i]*R.uniform(1.02,1.15); B.append([x[i]+nx*k,y[i]+ny*k,LN(.00025+.00011*low,.62,.00009,.00115),t[i]+R.uniform(.02,.25)])
        if 0<i<n-1 and y[i]<=y[i-1] and y[i]<=y[i+1]: B.append([x[i]+R.uniform(-.5,.5)*w[i],y[i]-w[i]*1.12,LN(.00095,.22,.0006,.0013),t[i]+R.uniform(.1,.5)])
    for _ in range(3): a=h[-1]+R.uniform(-.8,.8); B.append([x[-1]+math.cos(a)*w[-1]*1.15,y[-1]+math.sin(a)*w[-1]*1.15,LN(.0007,.35,.0003,.0012),t[-1]+R.uniform(0,.15)])
    a=2*w.mean()*q[-1]
    for _ in range(int(a/2.6e-6)):
        i=R.randrange(n); k=R.uniform(-.9,.9)*w[i]; B.append([x[i]-math.sin(h[i])*k,y[i]+math.cos(h[i])*k,LN(.00011,.45,.00006,.00032),t[i]+R.uniform(0,.05)])
B=np.array(B); B=B[np.argsort(B[:,3])]; j=((B[:,1]-S0)/PX).astype(int).clip(0,H-1); i=((B[:,0]-X0)/PX).astype(int).clip(0,W-1)
gone=np.where((V[j,i]>.56)&(ON[j,i]>B[:,3]),ON[j,i],99.)
big=(V[j,i]>.62)&(ON[j,i]<=B[:,3])&(B[:,2]>.00035); B[big,2]=.0002
N=len(B); bx,bs,br,b0=B.T.copy(); b1=gone.copy()

DV=np.zeros((H,W),np.float32); DON=np.full((H,W),39.,np.float32)
def streak(a,b,ta,tb,w):
    r=2.1*w; i0,i1=[int(np.clip((g-X0)/PX,0,W-1)) for g in (min(a[0],b[0])-r,max(a[0],b[0])+r+PX)]; j0,j1=[int(np.clip((g-S0)/PX,0,H-1)) for g in (min(a[1],b[1])-r,max(a[1],b[1])+r+PX)]
    if i1<=i0 or j1<=j0: return
    X_,Y=np.meshgrid(X0+np.arange(i0,i1)*PX,S0+np.arange(j0,j1)*PX); e=(b[0]-a[0],b[1]-a[1]); L=max(e[0]**2+e[1]**2,1e-14); g=np.clip(((X_-a[0])*e[0]+(Y-a[1])*e[1])/L,0,1); v=np.clip(1-np.hypot(X_-a[0]-g*e[0],Y-a[1]-g*e[1])/w/2,0,1); T=ta+(tb-ta)*g
    v_=DV[j0:j1,i0:i1]; o_=DON[j0:j1,i0:i1]; m=(v>v_)&~((v_>=.5)&(o_<T)); o_[m]=T[m]; v_[m]=v[m]
def vnoise(seed,cell):
    g=np.random.default_rng(seed).random((int((S1-S0)/cell)+3,int((X1-X0)/cell)+3))
    def f(x,s):
        a,b=(x-X0)/cell,(s-S0)/cell; i,j=int(max(0,min(a,g.shape[1]-2))),int(max(0,min(b,g.shape[0]-2))); p,q=a-i,b-j; p=p*p*(3-2*p); q=q*q*(3-2*q); return (g[j,i]*(1-p)+g[j,i+1]*p)*(1-q)+(g[j+1,i]*(1-p)+g[j+1,i+1]*p)*q
    return f
pin=vnoise(1,.0035); grip=vnoise(2,.013); side=vnoise(3,.0045); FILM=2.6e-5; DT=1/60; movers=[]; act=[]; extra=[]
alive=np.zeros(N,bool)
def bid(x,s,r,t):
    global bx,bs,br,b0,b1,alive
    bx=np.append(bx,x); bs=np.append(bs,s); br=np.append(br,r); b0=np.append(b0,t); b1=np.append(b1,99.); alive=np.append(alive,True)
rest_grow=[]
for f in range(int(3.5/DT),int((DUR+.1)/DT)):
    t=f*DT; alive=(b0<=t)&(b1>t); warm=1-.13*min(1,max(0,(t-MELT)/.9)); idx=np.nonzero(alive&(br>.00040))[0]
    if f%3==0:

        for a in idx[np.argsort(-br[idx])]:
            if b1[a]<=t: continue
            d=np.hypot(bx-bx[a],bs-bs[a]); near=np.nonzero(alive&(b1>t)&(d<.93*(br+br[a]))&(d>0))[0]
            for q in near:
                if q==a or br[q]>br[a]: continue
                r3=br[a]**3+br[q]**3; k=br[q]**3/r3; bx[a]+=(bx[q]-bx[a])*k*.5; bs[a]+=(bs[q]-bs[a])*k*.5; br[a]=r3**(1/3); b1[q]=t; rest_grow.append((int(a),t,float(br[a])))
        for a in np.nonzero((b0<=t)&(b1>t)&(br>.00085))[0]:
            br[a]*=1+.0030*R.random()
            if br[a]>.00162*(.80+.50*grip(bx[a],bs[a]))*warm and len(act)<26 and all(abs(m['x0']-bx[a])>.0125 for m in movers):
                b1[a]=t; m={'x':float(bx[a]),'s':float(bs[a]),'r':float(br[a]),'v':0.,'k':[],'stop':0.,'on':True,'tr':0.,'x0':float(bx[a]),'s0':float(bs[a]),'wd':R.choice((.55,.7,.9,1.1,1.45)),'go':R.choice((.35,.6,1.,1.6))}; act.append(m); movers.append(m)
    for m in act:
        if not m['on']: continue
        rc=.00131*(.75+.55*pin(m['x'],m['s']))*warm
        if t<m['stop']: m['v']*=.6
        else:
            goal=max(0,(m['r']/rc)**2-1)*.042*m['go']; m['v']+=(min(goal,.17)-m['v'])*.16
            if m['v']<.0012 and R.random()<.05: m['stop']=t+R.uniform(.15,1.1); m['r']*=1.012
        ds=m['v']*DT; ox,os_=m['x'],m['s']
        if ds>1e-6:

            jj,ii=pix(m['x'],m['s']-.003); sl=DV[jj,max(0,ii-14):ii+15]; pull=0.
            if sl.max()>.5 and DON[jj,ii]<t: pull=(np.argmax(sl)-14)*PX*.12
            m['x']+=(side(m['x'],m['s'])-.5)*.85*ds+pull*min(1,ds/.0008); m['s']-=ds
            fresh=V[pix(m['x'],m['s']-m['r'])]<.5 or ON[pix(m['x'],m['s']-m['r'])]>t
            vol=2.0*m['r']**3+(FILM*2*m['r']*ds if fresh else 0)-.9*2*m['r']*ds*1.15e-5
            d=np.hypot(bx-m['x'],bs-m['s']+.3*m['r'])
            for q in np.nonzero((b0<=t)&(b1>t)&(d<br+m['r']*.95))[0]: vol+=2.0*br[q]**3; b1[q]=t
            m['tr']+=ds
            if m['tr']>R.uniform(.0018,.006): m['tr']=0.; r_=LN(.00022,.4,.0001,.00045); vol-=2.0*r_**3; extra.append((m['x']+R.uniform(-.35,.35)*m['r'],m['s']+m['r']*2.2,r_,t+.05))
            m['r']=max(.0005,vol/2.0)**(1/3) if vol>1e-10 else .0004
            m['r']=min(m['r'],.0021)
            streak((ox,os_),(m['x'],m['s']),t-DT,t,m['wd']*m['r']*(.42+.75*(1-math.exp(-(m['s0']-m['s'])/.045)))*(1.75 if not fresh else 1.)*(.52+.10*math.sin(m["s"]*900+m["x"]*3000)+.10*(grip(m["x"],m["s"])-.5)))
        m['k'].append((t,m['x'],m['s'],m['r'],m['v']))
        if m['s']<.012 or m['r']<.00045: m['on']=False
    for e in extra: bid(*e)
    extra=[]

    A=[m for m in act if m['on']]
    for a in range(len(A)):
        for b in range(a):
            p,q=A[a],A[b]
            if p['on'] and q['on'] and math.hypot(p['x']-q['x'],p['s']-q['s'])<.9*(p['r']+q['r']):
                lo,hi=(p,q) if p['s']<q['s'] else (q,p); lo['r']=min(.0022,(lo['r']**3+hi['r']**3)**(1/3)); hi['on']=False; hi['k'].append((t+DT,lo['x'],lo['s'],hi['r']*.3,0))
    act=[m for m in act if m['on']]
print("TAP",*[float(np.mean(g)) for g in strokes[TI][:2]]); print('strokes',len(strokes),'beads',len(bx),'gone',int((b1<99).sum()),'runs',len(movers),'longest',max((m['k'][0][2]-m['k'][-1][2] for m in movers),default=0)); print(log)
keep=(b0<DUR)&(b1-b0>.04)

mk=[];
for i,m in enumerate(movers):
    K=m['k']; end=K[-1][0] if not m['on'] else 99.
    for j,(t,x,s,r,v) in enumerate(K):
        if j%2==0 or j==len(K)-1: mk.append((i,t,x,s,r,v,end))

n=1024; tile=np.zeros((n,n),np.float32); mm=n/40.; rr=np.sort(np.clip(NR.lognormal(math.log(.15),.42,24000),.055,.62))[::-1]; occ=np.zeros((n,n),bool); cnt=0
for r in rr:
    for _ in range(3):
        a,b=NR.integers(0,n,2);
        if occ[b,a]: continue
        k=int(r*mm)+2; yy,xx=np.mgrid[-k:k+1,-k:k+1]; e=1+.25*NR.uniform(-1,1); th=NR.uniform(0,3.14); u_=(xx*math.cos(th)+yy*math.sin(th))*e; w_=(-xx*math.sin(th)+yy*math.cos(th))/e; d=np.hypot(u_,w_)/(r*mm); hgt=np.sqrt(np.clip(1-d*d,0,1))*r
        J=np.ix_((b+np.arange(-k,k+1))%n,(a+np.arange(-k,k+1))%n)
        if (occ[J]&(d<1)).mean()>.06: continue
        tile[J]=np.maximum(tile[J],hgt); occ[J]|=d<1.02; cnt+=1; break
print('mist',cnt,'cover',occ.mean())
q8=lambda a: np.round(np.clip(a,0,1)*255).astype(np.uint8)
q16=lambda a,m: np.round(np.clip(a/m,0,1)*65535).astype(np.uint16)
np.savez_compressed(os.path.join(HERE,'glass_ink.npz'),rect=np.array((X0,X1,S0,S1)),V=q8(V),ON=q16(ON,40.),AC=q8(AC*.5+.5),DV=q8(DV),DON=q16(DON,40.),beads=np.stack([bx,bs,br,b0,b1],1)[keep].astype(np.float32),runs=np.array(mk,np.float32),mist=q8(tile/.62),ZT=ZT,ST=ST)
print('npz MB',os.path.getsize(os.path.join(HERE,'glass_ink.npz'))/1e6)

def png(a,fn):
    h,w=a.shape; raw=b''.join(b'\0'+r.tobytes() for r in a); ch=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); open(fn,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
if '--look' in sys.argv:
    d=sys.argv[sys.argv.index('--look')+1]
    for t in (9.,12.3,13.9):
        a=np.full((H,W),110,np.uint8); a[(V>=.5)&(ON<=t)]=10; a[(DV>=.5)&(DON<=t)]=45
        yy,xx=np.mgrid[-10:11,-10:11]
        for k in np.nonzero((b0<=t)&(b1>t))[0]:
            j,i=pix(bx[k],bs[k]); m=np.hypot(xx,yy)*PX<=max(br[k],PX*.7); j=min(max(j,10),H-11); i=min(max(i,10),W-11); a[j-10:j+11,i-10:i+11][m]=235
        for m in movers:
            K=[k for k in m['k'] if k[0]<=t]
            if K and (m['on'] or m['k'][-1][0]>t): j,i=pix(K[-1][1],K[-1][2]); j=min(max(j,10),H-11); i=min(max(i,10),W-11); a[j-10:j+11,i-10:i+11][np.hypot(xx,yy)*PX<=K[-1][3]]=255
        png(a[::-1],os.path.join(d,'sim_%04d.png'%round(t*100)))
