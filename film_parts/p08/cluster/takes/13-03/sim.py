"""render script"""
import math
def simulate(n,h,s,t0,g,rest,dt=1/6000,dur=6,push=.9,stand=None,fps=30):
    th=[math.radians(x) for x in (stand or [1.5]*n)]; w=[0]*n; st=th[:]; R=[math.radians(x) for x in rest]; hit=[None]*n; slap=[None]*n; out=[]; s=s if isinstance(s,(list,tuple)) else [s]*(n-1); K=9e4; C=260; G=1.5*g/h
    N=int(dur/dt); every=round(1/fps/dt)
    for i in range(N):
        t=t0+i*dt
        if i%every==0: out.append((th[:],w[:]))
        a=[0]*n
        for k in range(n):
            a[k]=G*math.sin(max(th[k],0))-.9*(g/9.8)**0*w[k]*abs(w[k])*.12
            if hit[k] is None and k>0: a[k]-=G*math.sin(max(th[k],0))+60*(th[k]-st[k])+8*w[k]
        a[0]+=push*math.exp(-(t-t0)/.25)
        for k in range(n-1):
            q=max(-1,min(1,s[k]/h*math.cos(th[k+1]))); f=th[k+1]+math.asin(q); fp=1-(s[k]/h*math.sin(th[k+1]))/math.sqrt(max(1e-3,1-q*q)); pen=th[k]-f
            if pen>0:
                F=K*pen+C*max(0,w[k]-fp*w[k+1]); a[k]-=F; a[k+1]+=F*max(fp,.15)
                if hit[k+1] is None: hit[k+1]=t
        for k in range(n):
            w[k]+=a[k]*dt; th[k]+=w[k]*dt
            if th[k]>R[k]:
                th[k]=R[k]
                if slap[k] is None: slap[k]=t
                w[k]=-.16*w[k] if w[k]>.5 else 0
    return out,hit,slap
if __name__=='__main__':
    for g in (9.8,3,2.4,2):
        o,h,s=simulate(8,.215,.108,9.15,g,[87.6]*7+[89.4]); print(g,[round(x or 0,2) for x in h],[round(x or 0,2) for x in s])
        for f in range(0,100,6): print('   ',f,[round(math.degrees(x)) for x in o[f][0]])  if g==2.4 else 0
