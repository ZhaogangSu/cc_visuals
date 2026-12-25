"""render script"""
import random
def L(t):
    K=[(0,.55),(.12,1),(1.9,.95),(2.35,.45),(2.7,.28),(4.3,.30),(4.55,1),(6.25,.95),(6.6,.5),(6.72,0),(9.27,0),(9.3,1),(10.1,.85),(10.45,.35),(10.9,.12),(11.2,.08)]
    if t<=0:return K[0][1]
    for (a,x),(b,y) in zip(K,K[1:]):
        if t<=b:return x+(y-x)*(t-a)/(b-a)
    return K[-1][1]
def pulses(seed,rate,phase=0):
    r=random.Random(seed);t=.04+phase;out=[];n=r.randint(4,6)
    while t<11.2:
        a=L(t)
        if a>.02:out.append((round(t,3),a*r.uniform(.72,1.05)))
        n-=1;t+=r.uniform(.86,1.14)/rate
        if n<=0:t+=r.uniform(.16,.34);n=r.randint(4,7)
        if 6.7<t<9.3:t=9.31+phase*.6;n=5
    return out
def press(P,t,dn=.045,up=.10):
    v=0
    for t0,a in P:
        u=t-t0
        if -dn<u<=0:v=max(v,a*(1-(u/dn)**2))
        elif 0<u<up:v=max(v,a*(1-u/up)**1.5*(1+1.5*u/up))
    return min(v,1.15)
JOLT=[(.30,.45),(.95,1.),(1.75,.5),(3.45,.22),(4.62,.7),(5.7,.55),(9.33,1.25),(9.95,.6)]
KICK=dict(p3=.55,p2=4.93,p1=9.36)
CORK=4.98
