"""render script"""
import math
from types import SimpleNamespace as NS
F0,F1=-200,450;V0=20.32;DT=1/30.

TURN=[(F0,-5.8),(-18,-5.8),(34,-7.7),(109,-2.5),(200,-10.95),(217,-10.8),(311,-2.35),(402,-10.2),(480,-5.8)]
BRAKE=[(-6,9,.7),(36,17,1),(62,5,.6),(102,20,1),(131,6,.7),(174,22,1),(233,6,.6),(258,24,1),(292,5,.7),(311,4,.6),(331,8,.9),(356,5,.7),(379,9,1),(396,4,.6),(406,20,1)]
def _raw(f):
    for (a,p),(b,q) in zip(TURN,TURN[1:]):
        if a<=f<=b:u=(f-a)/(b-a);return p+(q-p)*(.5-.5*math.cos(math.pi*u))
    return TURN[-1][1]
def _build():
    n=F1-F0+1;g=[math.exp(-(i/6.)**2/2) for i in range(-18,19)];s=sum(g);raw=[_raw(f) for f in range(F0-18,F1+19)]
    x=[sum(g[k]*raw[i+k] for k in range(37))/s for i in range(n)]
    br=[0.]*n;dec=[0.]*n
    for a,d,w in BRAKE:
        for i in range(n):
            f=F0+i;u=min(1,(f-a+1)/2.) if a<=f<a+d else max(0,1-(f-a-d+1)/3.) if a+d<=f<a+d+3 else 0;br[i]=max(br[i],u*w)
    v=[V0]*n;hold=0.
    for i in range(1,n):
        hold+=(br[i]-hold)*.35;f=F0+i;lat=(_raw(f+3)-2*_raw(f)+_raw(f-3))/(9*DT*DT);cap=math.sqrt(max(4.,5.6**2-min(lat*lat,20.)))
        v[i]=v[i-1]+(-cap*.95*hold if br[i]>.05 else min(2.4,(V0+.8-v[i-1])*1.6))*DT if f>-8 else V0
    k0=1-F0;y=[0.]*n;y[k0]=60.
    for i in range(k0+1,n):y[i]=y[i-1]-v[i]*DT
    for i in range(k0-1,-1,-1):y[i]=y[i+1]+v[i+1]*DT
    c=lambda a,i:a[max(0,min(n-1,i))]
    vx=[(c(x,i+1)-c(x,i-1))/2/DT for i in range(n)];ay=[(c(vx,i+1)-c(vx,i-1))/2/DT for i in range(n)];ax=[(c(v,i+1)-c(v,i-1))/2/DT for i in range(n)]
    def spring(tgt,hz,z):
        w=math.tau*hz;p=q=0.;o=[]
        for t in tgt:
            for _ in range(4):q+=(w*w*(t-p)-2*z*w*q)*DT/4;p+=q*DT/4
            o.append(p)
        return o
    roll=spring([-math.radians(.93)*a for a in ay],1.2,.32);pit=spring([-math.radians(.33)*a for a in ax],1.4,.34)
    out=[];sp=0.
    for i in range(n):
        sp+=v[i]*DT/.381;k=ay[i]/v[i]**2
        ar=.0136*ay[i]
        out.append(NS(x=x[i],y=y[i],yaw=math.atan2(vx[i],v[i])-2.843*k+ar,roll=roll[i],pitch=pit[i],brake=br[i],v=v[i],ay=ay[i],steer=4.203*k+.0016*ay[i],spin=sp))
    return out
_T=_build()
def at(f):
    f=max(F0,min(F1,f));i=int(math.floor(f))-F0;u=f-math.floor(f);a=_T[i];b=_T[min(i+1,len(_T)-1)]
    return NS(**{k:getattr(a,k)*(1-u)+getattr(b,k)*u for k in vars(a)})
def set_root(root,f,z=0.):
    """render script"""
    s=at(f);root.location=(s.x,s.y,z);root.rotation_mode='XYZ';root.rotation_euler=(0,0,s.yaw);return s
if __name__=='__main__':
    for f in range(-20,421,10):s=at(f);print(f,*(round(q,2) for q in(s.x,s.y,math.degrees(s.yaw),math.degrees(s.roll),math.degrees(s.pitch),s.brake,s.v,s.ay,math.degrees(s.steer))))
    Q=[at(f) for f in range(1,421)];d=math.degrees;print('侧向最大 %.2fg  侧倾最大 %.1f度  点头最大 %.1f度  偏航最大 %.1f度  前轮最大 %.1f度  刹车最大 %.2fg  车速 %.1f–%.1f  x %.2f–%.2f'%(max(abs(q.ay) for q in Q)/9.81,max(abs(d(q.roll)) for q in Q),max(abs(d(q.pitch)) for q in Q),max(abs(d(q.yaw)) for q in Q),max(abs(d(q.steer)) for q in Q),max(at(f-1).v-at(f).v for f in range(2,421))*30/9.81,min(q.v for q in Q),max(q.v for q in Q),min(q.x for q in Q),max(q.x for q in Q)))
