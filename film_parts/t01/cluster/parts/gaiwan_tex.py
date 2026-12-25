"""render script"""
import numpy as np, os
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); pi=np.pi
def blur(a,s):
    k=int(s*3+1); x=np.arange(-k,k+1); g=np.exp(-x*x/(2*s*s)); g/=g.sum()
    h,w=a.shape; F=np.fft.rfft(np.concatenate([a[:,-k:],a,a[:,:k]],1),axis=1)
    G=np.fft.rfft(np.pad(g,(0,w+2*k-len(g)))); a=np.fft.irfft(F*G,w+2*k,axis=1)[:,2*k:2*k+w]
    p=np.pad(a,((k,k),(0,0)),'edge'); F=np.fft.rfft(p,axis=0); G=np.fft.rfft(np.pad(g,(0,h+2*k-len(g))))[:,None]; return np.fft.irfft(F*G,h+2*k,axis=0)[2*k:2*k+h]
def smooth(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
class Map:
    def __init__(s,w,h,circ,arc,seed):
        s.w,s.h,s.X,s.Y=w,h,w/circ,h/arc; s.r=np.random.default_rng(seed); s.grease=np.zeros((h,w)); s.stain=np.zeros((h,w)); s.ink=np.zeros((h,w)); s.circ,s.arc=circ,arc
    def noise(s,mm,oct=4,gain=.55):
        out=np.zeros((s.h,s.w)); A=1; T=0
        for o in range(oct):
            nx=max(2,round(s.circ/mm*2**o)); ny=max(2,round(s.arc/mm*2**o))+3
            g=s.r.random((ny,nx)); x=np.arange(s.w)/s.w*nx; y=np.arange(s.h)/s.h*(ny-3)+1; xi=x.astype(int); yi=y.astype(int); fx=x-xi; fy=(y-yi)[:,None]; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy)
            a=g[yi][:,xi%nx]*(1-fx)+g[yi][:,(xi+1)%nx]*fx; b=g[yi+1][:,xi%nx]*(1-fx)+g[yi+1][:,(xi+1)%nx]*fx; out+=A*(a*(1-fy)+b*fy); T+=A; A*=gain
        return out/T
    def win(s,x,y,rx,ry):
        c=np.arange(int((x-rx)*s.X),int((x+rx)*s.X)+1); r=np.arange(max(0,int((y-ry)*s.Y)),min(s.h,int((y+ry)*s.Y)+1)); u,v=np.meshgrid(c/s.X-x,r/s.Y-y); return np.ix_(r,c%s.w),u,v
    def finger(s,x,y,a,w=5.6,l=8.2,drag=0,k=1.):
        ix,u,v=s.win(x,y,14,14); q=s.r
        c,n=np.cos(a),np.sin(a); p,t=u*c+v*n,-u*n+v*c; rag=.05*np.sin(2*np.arctan2(t,p)+q.random()*6)+.035*np.sin(3*np.arctan2(t,p)+q.random()*6)+.05*np.sin(p*2.3+q.random()*6)*np.sin(t*1.9+q.random()*6)
        d=np.hypot(p/w,t/l)+rag; m=smooth(1.06,.80,d)
        wx=p+.9*np.sin(t*.42+q.random()*6)+.35*np.sin(t*1.1+p*.5); wy=t+.7*np.sin(p*.5+q.random()*6)+1.6
        R=np.sqrt((wx*1.15)**2+(np.where(wy>0,wy*.62,wy*1.25))**2); rid=.5+.5*np.sin(2*pi*R/.52+.8*np.sin(np.arctan2(wy,wx)*2)); rid=smooth(.28,.72,rid)
        pr=.55+.45*np.sin(p*.8+q.random()*6)*np.sin(t*.6+q.random()*6); sw=smooth(-.2,1,pr)
        val=m*(rid*(1-drag)+.62*drag)*(.45+.55*sw)*k; s.grease[ix]=np.maximum(s.grease[ix],val)
    def dab(s,x,y,r,v,ch='ink'):
        A=getattr(s,ch); ix,u,w=s.win(x,y,r+.35,r+.35); d=np.hypot(u,w); A[ix]=np.maximum(A[ix],v*smooth(r+.12,r-.14,d))
    def stroke(s,P,w0,w1,v=.8,heap=.25):
        P=np.array(P,float); n=len(P); t=np.linspace(0,n-1,max(24,int(np.hypot(*np.diff(P,axis=0).T).sum()/.09))); i=np.minimum(t.astype(int),n-2); f=(t-i)[:,None]
        g=lambda k:P[np.clip(k,0,n-1)]; Q=.5*(2*g(i)+(g(i+1)-g(i-1))*f+(2*g(i-1)-5*g(i)+4*g(i+1)-g(i+2))*f*f+(3*g(i)-g(i-1)-3*g(i+1)+g(i+2))*f**3)
        u=t/(n-1); j=s.r.random(3)*6
        for (x,y),k in zip(Q,u): s.dab(x,y,(w0+(w1-w0)*np.sin(pi*min(1,k*.96+.03))**.8)*(1+.13*np.sin(k*17+j[0])),v*(1-.18*np.sin(k*9+j[1]))+heap*max(0,k-.8)*3)
    def spots(s,ch,n,r0,r1,v,y0,y1):
        for _ in range(n): s.dab(s.r.uniform(0,s.circ),s.r.uniform(y0,y1),s.r.uniform(r0,r1),v*s.r.uniform(.5,1),ch)
    def save(s,name):
        a=np.stack([s.grease,s.stain,s.ink],-1); Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{H}/tex/gaiwan_{name}.jpg',quality=90,subsampling=0); print(name,a.shape,os.path.getsize(f'{H}/tex/gaiwan_{name}.jpg')//1024,'KB')
def band(m,y0,y1,rep):
    q=m.r; C=m.circ; yc=(y0+y1)/2; hh=(y1-y0)/2; J=lambda a:q.uniform(-a,a)
    for y,w in((y0,.17),(y1,.24)):
        ph=q.random(4)*6; n=int(C/.12)
        for i in range(n+int(3/.12)):
            x=i*.12; a=x/C*2*pi; m.dab(x,y+.10*np.sin(3*a+ph[0])+.07*np.sin(11*a+ph[1])-(.10 if i>n else 0),w*(1+.2*np.sin(23*a+ph[2])),.55+.16*np.sin(7*a+ph[3])+.10*np.sin(41*a))
    L=C/rep; vine=lambda x:yc+hh*.34*np.sin(2*pi*x/(2*L)) if rep%2==0 else yc
    for k in range(rep):
        x0=k*L; sg=1 if k%2==0 else -1
        m.stroke([(x,vine(x)+J(.10)) for x in np.linspace(x0,x0+L+.3,9)],.10,.20,.62,.05)
        cx=x0+L*.5+J(.4); cy=yc-sg*hh*.20+J(.15)
        m.stroke([(cx-1.9,vine(cx-1.9)),(cx-1.0,(vine(cx-1.9)+cy)/2+J(.2)),(cx-.3,cy+sg*.5)],.09,.16,.6)
        n=5; a0=q.random()*6
        for i in range(n):
            a=a0+2*pi*i/n+J(.14); l=1.55*q.uniform(.85,1.12); d=np.array([np.cos(a),np.sin(a)]); e=np.array([-d[1],d[0]]); o=np.array([cx,cy])
            m.stroke([o+d*.35,o+d*l*.6+e*.46,o+d*l+e*.10,o+d*l*.65-e*.46,o+d*.38],.07,.12,.72,.12)
            m.dab(*(o+d*l*.62),.36,.24)
        m.dab(cx,cy,.24,.80)
        for dx,sd,l in((L*.18,1,2.1),(L*.30,-1,1.7),(L*.74,1,1.8),(L*.86,-1,2.2)):
            x=x0+dx+J(.3); y=vine(x); a=sd*(.75+J(.25)); d=np.array([np.cos(a),np.sin(a)]); l*=q.uniform(.8,1.15); e=np.array([-d[1],d[0]]); p=np.array([x,y])
            tip=p+d*l; tip[1]=np.clip(tip[1],y0+.55,y1-.55); m.stroke([p,p+(tip-p)*.5+e*.16*sd,tip],.06,.40*l/2,.66,.10)
        x=x0+L*.97; s2=1 if k%2 else -1; m.stroke([(x,vine(x)),(x+.8,vine(x)+s2*.9),(x+1.7,vine(x)+s2*1.1),(x+1.9,vine(x)+s2*.6),(x+1.4,vine(x)+s2*.5)],.05,.11,.55)
def main():
    import json; A=json.load(open(H+'/tex/gaiwan_arc.json'))
    def ring(m,s0,w,k,n1,n2,off=None):
        y=(np.arange(m.h)/m.Y)[:,None]; d=y-s0-(n1-.5)*w*2.2-(0 if off is None else off); return k*(np.exp(-(d/(w*.28))**2)+.35*np.exp(-np.clip(d,0,None)/(w*1.4))*(d>0)+.0*d)*(.25+1.1*smooth(.3,.75,n2))

    a=A['bowl']; m=Map(4096,2048,290,a['L'],7); n1=m.noise(22,4); n2=m.noise(30,5); n3=m.noise(3,4); y=(np.arange(m.h)/m.Y)[:,None]; x=(np.arange(m.w)/m.X)[None]
    band(m,a['band0'],a['band1'],16); soft=blur(m.ink,.10*m.X); m.ink=np.clip(.72*soft+.28*blur(m.ink,.5*m.X),0,1)*(.72+.5*(m.noise(1.2,3)-.5)+.3*(n2-.5)+.12)
    t=a['tea']
    m.stain+=ring(m,t-1.6,1.5,.62,n1,n2)+ring(m,t-4.2,1.1,.22,m.noise(18,3),m.noise(25,4)); m.stain+=.12*smooth(t-1,t+8,y)*(.4+.8*n3)*(y>t-3)
    lip=a['lip']; sip=np.exp(-((x-175)/26)**2)+.55*np.exp(-((x-60)/16)**2)
    m.stain+=np.exp(-((y-lip-.4-(n3-.5)*1.4)/.75)**2)*(.10+.75*sip)*(.35+.9*smooth(.35,.7,n3))
    for x0,l,w in((178,17,.55),(171,8,.4),(63,11,.5)):
        for i in np.linspace(0,1,120): m.dab(x0+.5*np.sin(i*5+x0),lip-.8-l*i,w*(.6+.7*i**2)*1.0,.16+.14*i,'stain')
        q=m.win(x0+.5*np.sin(5+x0),lip-.8-l,2.5,2.5); d=np.hypot(q[1],q[2]*.8); m.stain[q[0]]+=.30*np.exp(-((d-w*1.6)/.16)**2)
    m.spots('stain',26,.12,.5,.35,a['foot']+4,lip-2)
    m.stain+=.55*np.exp(-((y-a['foot']-.4)/.55)**2)*(.3+.9*n3)
    for xx,yy,an,dr,k in((160,lip-7,.2,0,1),(181,lip-9,-.3,.15,.9),(143,lip-10,.5,.5,.8),(22,lip-8,-.2,.1,.95),(36,lip-22,.4,.7,.6),(230,lip-16,.1,.35,.55),(170,lip+7,.1,.4,.6)): m.finger(xx,yy,an,drag=dr,k=k)
    m.grease=np.clip(blur(m.grease,.6)+.24*smooth(.38,.78,n1)*(.5+.6*n3)+.10*smooth(.5,.8,n3),0,1); m.save('bowl')

    a=A['lid']; m=Map(2048,2048,260,a['L'],11); n1=m.noise(20,4); n2=m.noise(26,5); n3=m.noise(3,4); y=(np.arange(m.h)/m.Y)[:,None]; x=(np.arange(m.w)/m.X)[None]
    ph=[1,4,2]
    for yy,w in((a['line'],.20),(a['line']+1.5,.10)):
        for i in range(int(262/.12)): X=i*.12; an=X/260*2*pi; m.dab(X,yy+.10*np.sin(2*an+1)+.05*np.sin(9*an),w*(1+.2*np.sin(17*an)),.5+.18*np.sin(5*an+2))
    m.ink=.7*blur(m.ink,.7)+.3*blur(m.ink,3); lip=a['lip']
    m.stain+=np.exp(-((y-lip-.3-(n3-.5)*1.5)/.9)**2)*(.15+.8*smooth(.4,.7,n2)); m.stain+=.10*(y<lip)*smooth(.45,.8,n1)*(.4+.8*n3)+.35*np.exp(-((y-a['foot'])/.6)**2)*(.3+.9*n3)
    m.spots('stain',22,.12,.45,.3,2,lip-3)
    for xx,yy,k in((60,lip+15,1),(150,lip+26,.8),(200,lip+12,.7),(100,lip+34,.6)): m.finger(xx,yy,m.r.uniform(-.6,.6),drag=.15,k=k)
    m.grease=np.clip(blur(m.grease,.6)+.25*smooth(.38,.78,n1)*(.5+.6*n3)+.10*smooth(.5,.8,n3),0,1); m.save('lid')

    a=A['saucer']; m=Map(2048,2048,300,a['L'],13); n1=m.noise(20,4); n2=m.noise(26,5); n3=m.noise(3,4); y=(np.arange(m.h)/m.Y)[:,None]; x=(np.arange(m.w)/m.X)[None]
    for i in range(int(302/.12)): X=i*.12; an=X/300*2*pi; m.dab(X,a['line']+.12*np.sin(2*an+1)+.05*np.sin(9*an),.19*(1+.2*np.sin(17*an)),.5+.18*np.sin(5*an+2))
    m.ink=.7*blur(m.ink,.7)+.3*blur(m.ink,3); w=a['well']
    m.stain+=.75*np.exp(-((y-w-(n3-.5)*1.2)/.8)**2)*(.25+smooth(.35,.7,n2))+ring(m,w-6,1.2,.45,n1,smooth(.45,.7,n2)); m.stain+=.30*np.exp(-((y-a['foot'])/.6)**2)*(.3+.9*n3)+.10*smooth(.5,.8,n1)*(y>a['lip'])
    m.spots('stain',40,.12,.7,.32,a['lip'],w)
    for xx,yy,k in((40,a['lip']+4,.9),(62,a['lip']+5,.7),(210,a['lip']+4,.9),(222,a['lip']-5,.7)): m.finger(xx,yy,m.r.uniform(-.6,.6),drag=.2,k=k)
    m.grease=np.clip(blur(m.grease,.6)+.27*smooth(.38,.78,n1)*(.5+.6*n3)+.12*smooth(.5,.8,n3),0,1); m.save('saucer')
if __name__=='__main__': main()
