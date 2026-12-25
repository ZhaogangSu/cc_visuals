"""render script"""
import numpy as np
AXF,AXR,TYRE_R,ARCH_R=2.10,-1.60,.3815,.425
def ss(t):
    t=np.clip(t,0,1);return t*t*t*(t*(t*6-15)+10)
def pos(t,p=2.5):return np.maximum(t,0)**p
def smax(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k;return np.maximum(a,b)+h*h*h*k/6
def smin(a,b,k):return -smax(-a,-b,k)
def roof_base(y):
    """render script"""
    y=np.asarray(y,float);ln=1.607+.475*(.93-y);return smin(1.87+0*y,ln,.24)+4*pos(y-.90)-.03*pos((-2.35-y)/.6)
def roof_c(y):
    """render script"""
    y=np.asarray(y,float);return roof_base(y)+.045*ss((.15-y)/1.75)
def low_side(y,z):
    """render script"""
    s=.950-.052*pos((.80-z)/.5,2.5)-.055*pos((z-.80)/.28,3)
    mid=ss((y+1.45)/.5)*ss((1.90-y)/.5)
    s=s-.011*np.exp(-((z-.555)/.085)**2)*mid+.004*np.exp(-((z-.44)/.05)**2)*mid
    s=s+.0035*np.exp(-((z-.905)/.030)**2)
    r=np.minimum(np.hypot(y-AXF,z-TYRE_R),np.hypot(y-AXR,z-TYRE_R));g=1-ss((r-.44)/.30)
    s=s+(.946-s)*g
    return s-.105*pos((y-1.9)/1.15)-.045*pos((-1.6-y)/1.45)
def up_side(y,z):
    """render script"""
    t=(z-1.08)/.57;f=ss((y+.4)/1.3)
    return .884-.030*t-(.088+.028*f)*pos(t,2.2)-.45*pos(-t,2.5)-.035*pos((y-.75)/.85)-.026*pos((-1.6-y)/1.45)
def crest(a,w,r):
    """render script"""
    return smax(1-(np.sqrt(a*a+r*r)-r)/w,0*a,.16)
def hood_top(x,y):
    a=np.abs(x)
    return .022*crest(a,.27,.013)*ss((y-1.88)/.22)+1.102-.090*pos((y-1.72)/1.2,1.8)-.046*(a/.9)**2.4+.011*(1-ss((a-(.42-.06*(y-1.8)))/.075))*ss((y-1.5)/.5)
def nose_y(x,z):
    a=np.abs(x);return .009*crest(a,.17,.012)*ss((z-.78)/.10)+3.05-.29*(a/.93)**2.4-.085*pos((z-.56)/.5)-.03*pos((.44-z)/.2)
def tail_y(x,z):
    a=np.abs(x);return -2.99+.025*(a/.68)**2+.030*pos((z-.95)/.8)-.055*ss((.625-z)/.045)\
        -.0046*ss((z-.971)/.030)*(1-ss((z-1.04)/.62))*(1-ss((a-.54)/.10))
WFIT=(1.693160797731487,-.07181486577569035,.27454406038189316,-.0736908863483324,-.2982802400887506,-.09575580208522305,-.20263891378426827,-.08115303184005697)
def ws_z(x,y):
    """render script"""
    a2=np.minimum(np.abs(x),.95)**2;v=.675-y;q=np.clip(v,-1.30,-.25);c=WFIT
    z=c[0]+c[1]*a2+c[2]*q+c[3]*a2*q+c[4]*q*q+c[5]*q**3+c[6]*a2*a2+c[7]*a2*q*q
    return z+(v-q)*(c[2]+c[3]*a2+2*c[4]*q+3*c[5]*q*q+2*c[7]*a2*q)
def wind(x,y,z):return (z-ws_z(x,y))*.89
def F(x,y,z):
    """render script"""
    x,y,z=np.broadcast_arrays(*[np.asarray(v,float) for v in(x,y,z)]);a=np.abs(x);t=tail_y(x,z)-y
    lo=smax(a-low_side(y,z),z-hood_top(x,y),.125)
    lo=smax(lo,y-nose_y(x,z),.15);lo=smax(lo,t,.13)
    up=smax(a-up_side(y,z),z-(roof_c(y)-.040*(a/.75)**2.3),.13)
    up=smax(up,wind(x,y,z),.05);up=smax(up,t,.10)
    return smin(lo,up,.035)
def grad(p,h=2e-4):
    p=np.asarray(p,float);x,y,z=p[...,0],p[...,1],p[...,2]
    g=np.stack([F(x+h,y,z)-F(x-h,y,z),F(x,y+h,z)-F(x,y-h,z),F(x,y,z+h)-F(x,y,z-h)],-1);return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-12)
def ray(o,d,far=5.0,steps=160):
    """render script"""
    o,d=np.broadcast_arrays(np.asarray(o,float),np.asarray(d,float));d=d/np.linalg.norm(d,axis=-1,keepdims=True);f=lambda s:F(*np.moveaxis(o+d*s[...,None],-1,0))
    s=np.zeros(o.shape[:-1]);hi=np.full(s.shape,np.nan);lo=s.copy();ds=far/steps
    for i in range(1,steps+1):
        c=np.full(s.shape,i*ds);inn=(f(c)<0)&np.isnan(hi);hi=np.where(inn,c,hi);lo=np.where(inn,c-ds,lo)
    for _ in range(30):
        m=(lo+hi)/2;v=f(m)>0;lo=np.where(v,m,lo);hi=np.where(v,hi,m)
    p=o+d*((lo+hi)/2)[...,None];return p,grad(p)
def _q(ax,u,v,s0,sg,far):
    u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float));o=np.zeros(u.shape+(3,));k=[i for i in range(3) if i!=ax];o[...,k[0]]=u;o[...,k[1]]=v;o[...,ax]=s0
    d=np.zeros(3);d[ax]=sg;p,n=ray(o,d,far,int(far/.02));return p[...,ax],n
def side(y,z):return _q(0,y,z,1.1,-1,1.1)
def top(x,y):return _q(2,x,y,2.0,-1,1.9)
def front(x,z):return _q(1,x,z,3.3,-1,3.6)
def rear(x,z):return _q(1,x,z,-3.3,1,1.6)
def offset(p,n,d):return np.asarray(p)+np.asarray(n)*d
def mirror(p):return np.asarray(p)*np.array([-1,1,1])

def rpoly(pts,n=10):
    """render script"""
    out=[];m=len(pts)
    for i in range(m):
        p=np.array(pts[i][:2],float);r=pts[i][2];a=np.array(pts[i-1][:2],float)-p;b=np.array(pts[(i+1)%m][:2],float)-p;la,lb=np.linalg.norm(a),np.linalg.norm(b);a/=la;b/=lb
        if r<=0:out.append(p);continue
        th=np.arccos(np.clip(a@b,-1,1));t=min(r/np.tan(th/2),la*.49,lb*.49);r=t*np.tan(th/2);c=p+(a+b)/np.linalg.norm(a+b)*r/np.sin(th/2)
        s=p+a*t-c;e=p+b*t-c;w=np.arccos(np.clip(s@e/(np.linalg.norm(s)*np.linalg.norm(e)),-1,1))
        for q in np.linspace(0,1,n):out.append(c+(np.sin((1-q)*w)*s+np.sin(q*w)*e)/np.sin(w))
    return np.array(out)
def resample(P,n,closed=True):
    P=np.asarray(P,float);Q=np.vstack([P,P[:1]]) if closed else P;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];t=np.linspace(0,s[-1],n,endpoint=not closed)
    return np.stack([np.interp(t,s,Q[:,i]) for i in range(Q.shape[1])],1)
_za=np.linspace(1.0,1.62,63);_ya=np.full(63,1.3)
for _i in range(60):_ya=_ya+(ws_z(up_side(_ya,_za),_ya)-_za)*1.2
def a_line(z,back):
    """render script"""
    z=np.asarray(z,float);g=np.gradient(_ya,_za);return np.interp(z,_za,_ya-back*np.sqrt(1+g*g))
def top_line(y,base):return base-.86*(1.87-roof_base(np.minimum(y,.9))+.47*np.maximum(np.asarray(y,float)-.9,0))
def _front_door(base,back,yr,zb,yf,r):
    """render script"""
    ys=np.linspace(yr,1.55,900);zt=top_line(ys,base);hit=np.argmax(a_line(zt,back)<ys);yh,zh=ys[hit],zt[hit]
    zq=np.linspace(1.0,zh,200);yq=a_line(zq,back);P=[(yr,zb,r)]
    if yf is None:P+=[(float(a_line(zb,back)),zb,r*.7)];z0=zb+.05
    else:
        zk=float(zq[np.argmax(yq<yf)]);P+=[(yf,zb,r),(yf,zk,.09)];z0=zk+.09
    P+=[(float(a_line(z,back)),float(z),0) for z in np.linspace(z0,zh-.05,10)]+[(yh,zh,.10)]+[(y,float(top_line(y,base)),0) for y in np.linspace(yh-.12,yr+.09,18)]+[(yr,float(top_line(yr,base)),r)]
    return rpoly(P)
def _box(x0,x1,z0,z1,r):return rpoly([(x0,z0,r),(x1,z0,r),(x1,z1,r),(x0,z1,r)])
def _arch(yc):
    a=np.linspace(-.20,np.pi+.20,120);return np.stack([yc+ARCH_R*np.cos(a),TYRE_R+ARCH_R*np.sin(a)],1)
WS_B=lambda t:1.842-.247*np.abs(t)**2.3
WS_T=lambda t:1.027-.068*np.abs(t)**2.2
def _ws():
    q=np.linspace(-1,1,41);return np.array([(.782*t,WS_B(t)) for t in q]+[(.625*t,WS_T(t)) for t in q[::-1]])
HOOD_R=lambda t:1.895-.250*np.abs(t)**2.3
HOOD_F=lambda t:2.885-.125*np.abs(t)**2.4
def _hood():
    q=np.linspace(-1,1,41);return np.array([(.800*t,HOOD_R(t)) for t in q]+[(.655*t,HOOD_F(t)) for t in q[::-1]])
YD=(1.585,.28,-.66)
_tl=lambda y,b:float(top_line(y,b))
def _rear_side(y0,y1,z0,base,r):
    """render script"""
    return rpoly([(y0,z0,r[0]),(y1,z0,r[1]),(y1,_tl(y1,base),r[2])]+[(y,_tl(y,base),0) for y in np.linspace(y1-.09,y0+.12,10)]+[(y0,_tl(y0,base),r[3])])
EDGES={
 'windshield':('z',_ws()),'hood':('z',_hood()),
 'door_f':('x',_front_door(1.665,.046,YD[1],.365,YD[0],.035)),'door_r':('x',_rear_side(YD[2],YD[1],.365,1.665,(.05,.035,.02,.05))),
 'win_f':('x',_front_door(1.608,.098,YD[1]+.075,1.125,None,.03)),'win_r':('x',_rear_side(YD[2]+.065,YD[1]-.070,1.125,1.608,(.035,.03,.03,.05))),
 'win_side':('x',rpoly([(-2.62,1.125,.06),(-.76,1.125,.04),(-.76,1.608,.05),(-2.62,1.608,.09)])),
 'rear_door':('y-',_box(-.66,.66,.62,1.70,.055)),'rear_glass':('y-',_box(-.50,.50,1.125,1.575,.055)),
 'head_lamp':('y+',rpoly([(.52,.752,.014),(.812,.776,.022),(.806,.385,.007),(.828,.372,.007),(.853,.730,.10),(.878,.800,.03),(.872,.889,.014),(.52,.825,.014)])),
 'tail_lamp':('y-',rpoly([(.705,.72,.02),(.872,.72,.03),(.864,.98,.10),(.812,1.14,.10),(.772,1.42,.025),(.705,1.42,.02)])),
 'grille':('y+',rpoly([(-.07,.505,.03),(.07,.505,.03),(.405,.700,.07),(.440,.872,.03),(-.440,.872,.03),(-.405,.700,.07)])),
 'arch_f':('x',_arch(AXF)),'arch_r':('x',_arch(AXR))}
def outline(name,n=240,grow=0.):
    P=EDGES[name][1];cl=not name.startswith('arch')
    P=resample(P,n,cl)
    if grow:
        T=np.roll(P,-1,0)-np.roll(P,1,0) if cl else np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);N=np.stack([T[:,1],-T[:,0]],1)
        A=np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1));P=P+N*(grow if A>0 else -grow)
    return P
def lift(axis,uv):
    """render script"""
    uv=np.asarray(uv,float);u,v=uv[...,0],uv[...,1]
    if axis=='x':w,n=side(u,v);return np.stack([w,u,v],-1),n
    if axis=='z':w,n=top(u,v);return np.stack([u,v,w],-1),n
    w,n=(front if axis=='y+' else rear)(u,v);return np.stack([u,w,v],-1),n
def edge(name,n=240,grow=0.):return lift(EDGES[name][0],outline(name,n,grow))
def fill2d(P,nu,nv):
    """render script"""
    P=np.asarray(P);Q=np.vstack([P,P[:1]]);v0,v1=P[:,1].min(),P[:,1].max();e=(v1-v0)*1e-4;G=np.zeros((nv,nu,2))
    for j,v in enumerate(np.linspace(v0+e,v1-e,nv)):
        a,b=Q[:-1],Q[1:];m=(a[:,1]>v)!=(b[:,1]>v);X=a[m,0]+(v-a[m,1])*(b[m,0]-a[m,0])/(b[m,1]-a[m,1]);G[j,:,0]=np.linspace(X.min(),X.max(),nu);G[j,:,1]=v
    return G
def fill(name,nu=60,nv=40,grow=0.):return lift(EDGES[name][0],fill2d(outline(name,600,grow),nu,nv))

def _wsn(x,y):
    h=1e-3;n=np.stack([-(ws_z(x+h,y)-ws_z(x-h,y))/(2*h),-(ws_z(x,y+h)-ws_z(x,y-h))/(2*h),1+0*np.asarray(x,float)],-1);return n/np.linalg.norm(n,axis=-1,keepdims=True)
WIPERS={'L':dict(x=-.565,r=(.115,.655),sweep=84.),'R':dict(x=.565,r=(.095,.470),sweep=84.)}
def _wxy(w,r,a):return w['x']-np.sign(w['x'])*r*np.cos(a),WS_B(w['x']/.782)+.030-.872*r*np.sin(a)
def _park():
    for w in WIPERS.values():
        r=np.linspace(*w['r'],60)
        for d in np.arange(-25,40,.25):
            x,y=_wxy(w,r,np.radians(d))
            if (y<=WS_B(x/.782)-.016).all():w['park']=float(d);break
_park()
def wiper_point(k,r,ang=0.,lift=0.):
    """render script"""
    w=WIPERS[k];x,y=_wxy(w,np.asarray(r,float),np.radians(w['park']+ang));n=_wsn(x,y);return np.stack([x,y,ws_z(x,y)],-1)+n*(np.asarray(lift,float)[...,None]-.003),n
if __name__=='__main__':
    np.set_printoptions(precision=3,suppress=True)
    for y in(2.6,2.1,1.4,.9,.3,-.5,-1.6,-2.5,-2.8):print('y',y,'side z=.3 .4 .6 .8 1.0 1.06 1.3 1.5 1.65:',side(y,np.array([.3,.4,.6,.8,1.0,1.06,1.3,1.5,1.65]))[0],'顶',top(np.array([0,.4,.7,.8]),y)[0])
    X=np.array([0,.3,.5,.7,.85,.88]);print('x',X)
    for z in(.3,.5,.7,.8,.9,1.0):print('前 z',z,front(X,z)[0])
    for z in(.5,.65,.8,1.0,1.3,1.42,1.6,1.7,1.75):print('后 z',z,rear(X,z)[0])
    for k in EDGES:
        P,N=edge(k);print(k,'nan',int(np.isnan(P).sum()),P.min(0),P.max(0))
