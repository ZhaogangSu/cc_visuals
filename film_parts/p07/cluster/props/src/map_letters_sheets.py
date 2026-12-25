"""render script"""
import random,math
import layout22 as Y
from layout22 import V,at,TAN,HERO,HC,SH,HW,HL,N
_r=random.Random(91)
def _s(x,y,a,amp=1): SH.append(dict(c=V((x,y)),a=a,ca=math.cos(a),sa=math.sin(a),k=len(SH),cr=[_r.uniform(.002,.010)*amp*(2.0 if _r.random()<.3 else 1) for _ in range(4)],b=_r.uniform(-.0004,.0022),g=len(SH)%3))
SH.clear()
for i in range(13): s=.100+.2555*i;p=at(s,_r.uniform(-.006,.006));t=TAN(s);_s(p.x,p.y,math.atan2(t.y,t.x)-math.pi/2+_r.uniform(-.035,.035))
_s(.302,.118,_r.uniform(1.53,1.60),.8)
for y in(-.095,-.350,-.605): _s(.35+_r.uniform(-.004,.004),y,math.pi+_r.uniform(-.025,.025),.8)
HERO['k']=len(SH);SH.append(HERO)
_m={}
def zk(h,p,g=None):
    """render script"""
    key=(h['k'],round(p.x*4e4),round(p.y*4e4))
    if key in _m: return _m[key]
    z=Y.own(h,p,1)
    if z is not None:
        for j in SH[max(0,h['k']-3):h['k']]:
            if h is HERO or (j['c']-p).length>.21: continue
            x,y=Y.loc(j,p);cx,cy=max(-HW*.9999,min(HW*.9999,x)),max(-HL*.9999,min(HL*.9999,y));d=math.hypot(x-cx,y-cy)
            if d>.05: continue
            q=zk(j,j['c']+V((cx*j['ca']-cy*j['sa'],cx*j['sa']+cy*j['ca'])))
            if q is not None: z=max(z,q+.0009-max(0,d-.007)*.10)
    _m[key]=z;return z
