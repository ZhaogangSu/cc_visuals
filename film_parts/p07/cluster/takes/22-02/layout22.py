"""render script"""
import math,random,bisect
from mathutils import Vector as V,noise as N
R=random.Random(2202)
def lerp(a,b,t): return a+(b-a)*t
def clamp(x,a=0,b=1): return max(a,min(b,x))
def nz(*p): return N.noise(V((*p,0,0)[:3]))

SEG=[('L',(1.25,-1.05),(-.10,-1.05)),('A',(-.10,-.65),.40,-90,-180),('L',(-.50,-.65),(-.50,-.25)),('A',(-.10,-.25),.40,180,90),('L',(-.10,.15),(.20,.15)),('A',(.20,0),.15,90,0),('L',(.35,0),(.35,-3))]
PTS=[]
for g in SEG:
    if g[0]=='L': a,b=V(g[1]),V(g[2]);L=(b-a).length;PTS+=[(a+(b-a)*(i*.005/L)) for i in range(int(L/.005))]
    else: c,r,a0,a1=V(g[1]),g[2],math.radians(g[3]),math.radians(g[4]);n=int(r*abs(a1-a0)/.005);PTS+=[c+V((math.cos(a0+(a1-a0)*i/n),math.sin(a0+(a1-a0)*i/n)))*r for i in range(n)]
CUM=[0]
for a,b in zip(PTS,PTS[1:]): CUM.append(CUM[-1]+(b-a).length)
def P(s):
    if s<=0: return PTS[0]+(PTS[0]-PTS[1]).normalized()*(-s)
    i=min(bisect.bisect(CUM,s),len(PTS)-1);a=i-1;return PTS[a].lerp(PTS[i],clamp((s-CUM[a])/(CUM[i]-CUM[a])))
def TAN(s): d=P(s+.015)-P(s-.015);return d.normalized()
def at(s,o): t=TAN(s);return P(s)+V((-t.y,t.x))*o
S_JCT=CUM[min(range(len(PTS)),key=lambda i:(PTS[i]-V((.35,0))).length)]
def ys(y): return S_JCT-y

HW,HL=.092,.1335;SH=[]
def sheet(x,y,a,amp=1): SH.append(dict(c=V((x,y)),a=a,ca=math.cos(a),sa=math.sin(a),k=len(SH),cr=[R.uniform(.003,.012)*amp*(2.1 if R.random()<.3 else 1) for _ in range(4)],b=R.uniform(-.0004,.0022),g=len(SH)%3))
s=.17
while s<S_JCT-.30:
    p=at(s,R.uniform(-.008,.008));t=TAN(s);sheet(p.x,p.y,math.atan2(t.y,t.x)-math.pi/2+R.uniform(-.05,.05));s+=.268
sheet(.302,.135,R.uniform(1.52,1.60),.8)
for i,y in enumerate((-.128,-.386,-.644)):
    sheet(.35+R.uniform(-.004,.004),y+R.uniform(-.004,.004),math.pi+R.uniform(-.03,.03),.8)
HC=V((.160,-.300));sheet(HC.x,HC.y,math.pi+.035,.35);HERO=SH[-1];HERO['b']=.0004
print('## 纸',len(SH),'张  路长到路口',round(S_JCT,2))
def loc(h,p): d=p-h['c'];return d.x*h['ca']+d.y*h['sa'],-d.x*h['sa']+d.y*h['ca']
def own(h,p,m):
    x,y=loc(h,p);u,v=x/HW,y/HL
    if abs(u)>1.0001 or abs(v)>1.0001: return None
    z=.0262+h['k']*.00012+h['b']*u*u+.0011*N.noise(V((p.x*9,p.y*9,h['k'])))
    for c,(a,b) in zip(h['cr'],((-1,-1),(1,-1),(1,1),(-1,1))):
        w=max(0,(a*u+b*v)/2-.42)/.58;z+=c*w*w*(m if m else 1)
    return z
def zk(h,p,g):
    z=own(h,p,1.55 if g==h['g'] else 1)
    if z is None: return None
    for j in SH[max(0,h['k']-7):h['k']]:
        if (j['c']-p).length<.17:
            q=zk(j,p,g)
            if q is not None: z=max(z,q+.0007)
    return z
def top(p):
    for h in reversed(SH):
        if (h['c']-p).length<.17 and own(h,p,1) is not None: return h
MARKS=[(.045,.036,.150,.0052),(.092,.030,.178,.0066),(.141,.040,.146,.0050)]
RIPS=[(1,.60,.93,.0023,.10),(2,.72,.90,.0012,-.2),(1,.30,.40,.0009,.3)]
LABELS=[('Madison','Bridge',.105,.021,.021),('Harlem','River',.225,.026,.021),('Mott','Haven',.505,.034,.021),('Cypress','Avenue',1.505,.026,.018),('Bruckner','Boulevard',2.025,.0245,.017),('Bruckner','Blvd',2.865,.0235,.019),('Hunts Point','Avenue',ys(-.205),.0225,.016)]
def hero_w(u,v,z=0): x,y=u-HW,v-HL;return V((HERO['c'].x+x*HERO['ca']-y*HERO['sa'],HERO['c'].y+x*HERO['sa']+y*HERO['ca'],z))
