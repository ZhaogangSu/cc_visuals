"""render script"""
import sys,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as nd
from scipy.spatial import cKDTree
F4=lambda l:np.asarray(l,"f4")
SRC,OUT=sys.argv[1:3]; ONLY=sys.argv[3:]; os.makedirs(OUT,exist_ok=True)
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); srgb=lambda a:np.where(a<=.0031308,a*12.92,1.055*np.clip(a,0,None)**(1/2.4)-.055)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
_c={}
def scan(n,k):
    if (n,k) not in _c:
        a=np.asarray(Image.open(f'{SRC}/{n}_{k}.jpg')).astype('f4'); a/=65535. if a.max()>300 else 255.; _c[n,k]=lin(a).astype('f4') if k=='Diffuse' else a
    return _c[n,k]
class W:
    """render script"""
    def __init__(s,w,h,px,seed):
        s.w,s.h,s.X=w,h,px; s.Y=int(px*h/w); s.m=w/px; s.r=np.random.default_rng(seed)
        s.x=((np.arange(s.X)+.5)*s.m)[None].astype('f4'); s.z=(h-(np.arange(s.Y)+.5)*s.m)[:,None].astype('f4'); s.H=np.zeros((s.Y,s.X),'f4')
    def n(s,size,oct=5,g=.55,sx=1.):
        """render script"""
        o=np.zeros((s.Y,s.X),'f4'); a=1.; t=0
        for i in range(oct):
            c=size/2**i
            if c<s.m*1.5: break
            gx,gy=int(s.w/(c*sx))+4,int(s.h/c)+4; q=s.r.standard_normal((gy,gx)).astype('f4'); u=nd.zoom(q,(min(8,1),)*2) if 0 else q
            yy=(np.arange(s.Y)+.5)*s.m/c+1; xx=(np.arange(s.X)+.5)*s.m/(c*sx)+1
            im=Image.fromarray(u,'F').transform((s.X,s.Y),Image.AFFINE,(s.m/(c*sx),0,1,0,s.m/c,1),Image.BICUBIC)
            o+=a*np.asarray(im); t+=a*a; a*=g
        return o/(1.0*math.sqrt(t))
    def tile(s,n,k,size,ox=0,oy=0,rot=False):
        a=scan(n,k); L=a.shape[0]
        f=s.m/size*L
        if f>1.6: a=nd.zoom(a,(1/f,1/f)+((1,) if a.ndim==3 else ()),order=1); L=a.shape[0]
        def ax(A,p,axis):
            i=np.floor(p).astype(int); f=(p-i).astype('f4').reshape((-1,1,1)[:A.ndim] if axis==0 else (1,-1,1)[:A.ndim]); m=A.shape[axis]; return np.take(A,i%m,axis)*(1-f)+np.take(A,(i+1)%m,axis)*f
        return ax(ax(a,(s.h-s.z[:,0]+oy)/size*L,0),(s.x[0]+ox)/size*L,1)
    def draw(s,fn,ss_=1):
        im=Image.new('L',(s.X,s.Y),0); fn(ImageDraw.Draw(im),lambda x,z:(x/s.m,(s.h-z)/s.m)); return np.asarray(im).astype('f4')/255
    def blur(s,a,m): return nd.gaussian_filter(a,m/s.m)
    def crackle(s,cell,warp=.02):
        """render script"""
        k=int(s.w*s.h/cell**2); P=np.stack([s.r.uniform(-.1,s.w+.1,k),s.r.uniform(-.1,s.h+.1,k)],1); st=2
        xx,zz=np.meshgrid(s.x[0,::st],s.z[::st,0]); wx,wz=s.n(.12,4)[::st,::st]*warp,s.n(.12,4)[::st,::st]*warp
        d,I=cKDTree(P).query(np.stack([xx+wx,zz+wz],-1).reshape(-1,2),k=2,workers=2); e=(d[:,1]-d[:,0]).reshape(xx.shape).astype('f4'); s.cell=np.asarray(Image.fromarray(s.r.standard_normal(k).astype('f4')[I[:,0].reshape(xx.shape)],'F').resize((s.X,s.Y),Image.BILINEAR)); return np.asarray(Image.fromarray(e,'F').resize((s.X,s.Y),Image.BICUBIC))
    def cracks(s,seeds):
        """render script"""
        r=s.r
        def fn(d,P):
            def go(x,z,a,L,w,dep):
                while L>0:
                    st=r.uniform(.006,.022); a+=r.normal(0,.13); a0=a+.6*math.sin(L*9); x2,z2=x+math.cos(a0)*st,z+math.sin(a0)*st
                    d.line([P(x,z),P(x2,z2)],fill=int(255*min(1,.35+w/2)),width=max(1,round(w*.001/s.m*r.uniform(.5,1.5)))); x,z=x2,z2; L-=st
                    if dep<3 and r.random()<.03: go(x,z,a+r.choice([-1,1])*r.uniform(.5,1.1),L*r.uniform(.2,.5),w*.6,dep+1)
                    if not(0<x<s.w and 0<z<s.h): break
            for q in seeds: go(*q,0)
        return s.draw(fn)
def save(w,name,C,rough,H,nstr=1.,q=88):
    """render script"""
    gx=np.gradient(nd.gaussian_filter(H,.6),w.m,axis=1); gy=-np.gradient(nd.gaussian_filter(H,.6),w.m,axis=0); N=np.stack([-gx*nstr,-gy*nstr,np.ones_like(gx)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    Image.fromarray((np.clip(srgb(np.clip(C,0,1)),0,1)*255+.5).astype('u1')).save(f'{OUT}/{name}_col.jpg',quality=q-3,subsampling=2)
    Image.fromarray(((N*.5+.5)*255+.5).astype('u1')).save(f'{OUT}/{name}_nor.jpg',quality=80,subsampling=0)
    Image.fromarray((np.clip(rough,0,1)*255+.5).astype('u1')).resize((w.X//2,w.Y//2),Image.LANCZOS).save(f'{OUT}/{name}_rgh.jpg',quality=85); print(name,w.X,w.Y,'%.2f mm/px'%(w.m*1000),'mean',C.reshape(-1,3).mean(0).round(3),flush=True)

def wall(name,wd,ht,px,seed,damp=.45,peel=.0,dado=1.12,holes=60,ghosts=(),patches=(),cr=(),streaks=(),soot=None,hands=(),tally=None,topwet=0.):
    w=W(wd,ht,px,seed); r=w.r; x,z=w.x,w.z; mm=.001
    big=w.n(1.3,6); mid=w.n(.35,6); fin=w.n(.05,5); col=w.tile('painted_plaster_wall','Diffuse',2.,r.uniform(0,2),r.uniform(0,2)); lum=col.mean(-1,keepdims=True); lum=lum/lum.mean(); lum=np.clip(1+(lum-1)*1.5,.72,1.25)

    up=np.array(lin(F4([.735,.700,.610]))); dn=np.array(lin(F4([.415,.470,.420]))); old=np.array(lin(F4([.60,.615,.585])))
    edge=dado+.007*w.n(.7,2)+.0022*w.n(.08,2); isd=ss(.004,-.004,z-edge)[...,None] if dado else np.zeros((w.Y,w.X,1),'f4'); brush=w.n(.02,4,sx=9.)
    C=(up*(1-isd)+dn*isd)*lum*(1+.10*big+.06*mid)[...,None]*(1+.05*brush[...,None]); C*=1-.10*isd*(np.abs(z-edge)<.02)[...,None]
    R=.86-.34*isd[...,0]+.05*mid+.04*brush; H=(w.tile('painted_plaster_wall','Displacement',2.)-.5)*.004+.00055*w.n(.09,5)+brush*.00009

    lev=damp*(1+.55*w.n(.9,4,sx=1.)[-1:]+.25*w.n(.22,4)[-1:]) + .045*mid+.02*fin; wet=ss(.10,-.18,z-lev); tide=np.zeros_like(wet)
    for k,(o,a) in enumerate(((0,.9),(.11,.5),(.23,.35),(-.13,.4))):
        d=z-(lev+o+.03*w.n(.3,4)); tide+=a*np.exp(-(np.clip(d,0,None)/.004)**2)*np.exp(-(np.clip(-d,0,None)/.05))
    if topwet:
        lt=ht-topwet*(1+.8*w.n(.7,4)[:1]+.3*w.n(.2,3)[:1])+.05*mid; wt=ss(-.06,.10,z-lt); wet=np.maximum(wet,wt*.8); d=lt-z; tide+=.9*np.exp(-(np.clip(d,0,None)/.004)**2)*np.exp(-(np.clip(-d,0,None)/.06))

    ck=w.crackle(.040,.010); cA=w.cell; w.crackle(.016,.004); cB=w.cell
    pot=.55*w.n(.45,3)+.36*w.n(.12,3)+.13*cA+.09*cB+.05*w.n(.03,3)+.75*wet+.35*tide+peel-1.15*ss(1.3,2.4,z)*(0 if topwet else .3); t1,t2=1.02,1.30
    m1=ss(t1-.012,t1+.012,pot); m2=ss(t2-.014,t2+.014,pot); lip1=np.exp(-((pot-t1+.05)/.045)**2)*(1-m1); lip2=np.exp(-((pot-t2+.04)/.05)**2)*(1-m2)
    g=w.tile('grey_plaster_02','Diffuse',1.25,r.uniform(0,1),r.uniform(0,1)); g=g*F4([.80,.82,.88]); o2=old*lum*(1+.12*mid[...,None])*.8
    C=C*(1-m1[...,None])+o2*m1[...,None]; C=C*(1-m2[...,None])+g*m2[...,None]; C*=(1+.30*lip1+.25*lip2)[...,None]; C*=(1-.45*nd.gaussian_filter(m1,2)*(1-m1)*1.2)[...,None]
    R=R*(1-m1)+.88*m1; H+=-.0009*m1-.0032*m2+.0008*lip1+.0012*lip2+m2*(w.tile('grey_plaster_02','Displacement',1.25)-.5)*.006

    zone=ss(.35,.9,w.n(.6,3)+.5*wet); hair=np.exp(-(ck/.0008)**2)*zone*(1-m2); C*=(1-.62*hair)[...,None]; H-=.0006*hair
    big_c=w.cracks(cr); bc=nd.gaussian_filter(big_c,.7); C*=(1-.88*np.clip(bc,0,1))[...,None]; C*=(1-.25*w.blur(big_c,.006)*2).clip(.4,1)[...,None]; H-=.0025*bc

    brown=F4([.62,.46,.28]); C*=1-(1-F4([.60,.56,.50]))*(wet*ss(-.8,.6,mid+.4*big))[...,None]*.85; C*=1-(1-brown)*np.clip(tide,0,1)[...,None]*.75
    bloom=.75*ss(.2,2.2,w.n(.05,6,.75)+.8*mid)*ss(-.02,.10,z-lev)*ss(.30,.08,z-lev); C=C*(1-.55*bloom[...,None])+.55*bloom[...,None]*F4([.60,.60,.57]); H+=.0004*bloom*fin
    mould=.8*ss(.8,2.8,w.n(.06,6,.85)+.9*mid+.6*w.n(.2,3))*np.clip(wet*1.4,0,1); C*=(1-.72*mould)[...,None]; R-=.10*wet

    for sx_,sz,L,wi,ru in streaks:
        dx=x-sx_-.009*w.n(.22,4); t=np.clip((sz-z)/L,0,1); on=ss(sz+.004,sz-.05,z)*(1-t)**1.3; s_=on*np.exp(-(dx/(wi*(1+.8*t)))**2)*(.55+.45*np.clip(w.n(.012,3,sx=1.)[:1]*1.+.6,0,1.3)); c_=F4([.55,.27,.10]) if ru else F4([.38,.34,.28]); C*=1-(1-c_)*np.clip(s_,0,1)[...,None]*.85

    for a,b,c,d_ in ghosts: q=ss(-.003,.003,x-a)*ss(-.003,.003,b-x)*ss(-.003,.003,z-c)*ss(-.003,.003,d_-z); e=w.blur(q,.012)*(1-q); C*=(1+.20*q-.22*e)[...,None]
    for cx,cz,rr in patches:
        q=ss(.010,-.010,np.maximum(np.abs(x-cx+.25*(z-cz))*.8,np.abs(z-cz+.1*(x-cx))*1.15)*.6+.4*np.hypot(x-cx,z-cz)-rr*(1+.22*w.n(.16,3)+.05*brush))*(1-m2); tr=w.n(.10,4,sx=5.); C=C*(1-q[...,None])+q[...,None]*F4([.36,.34,.30])*lum*(1+.12*mid[...,None])*(1+.10*tr)[...,None]; H+=q*(.0007+.0003*tr); R=R*(1-q)+.92*q

    P=np.stack([r.uniform(.05,wd-.05,holes),np.clip(r.normal(1.65,.38,holes),.2,ht-.1),r.uniform(.0011,.0028,holes)],1)
    hole=w.draw(lambda d,p:[d.ellipse([p(a-c,b+c),p(a+c,b-c)],fill=255) for a,b,c in P]); chip=w.draw(lambda d,p:[d.polygon([p(a+c*k*math.cos(t),b+c*k*math.sin(t)) for t,k in zip(np.linspace(0,6.28,9)[:-1],r.uniform(1.5,4.5,8))],fill=255) for a,b,c in P if r.random()<.6]); hole=nd.gaussian_filter(hole,.6)
    C=C*(1-.7*chip[...,None])+.7*chip[...,None]*F4([.46,.44,.40]); C*=(1-.93*hole)[...,None]; H-=.0008*chip+.003*hole
    for a,b,c in P[::4]: t=np.clip((b-z)/r.uniform(.03,.12),0,1); q=(z<b)*(1-t)*np.exp(-((x-a)/.0022)**2); C*=1-(1-F4([.5,.25,.1]))*q[...,None]*.6

    for i in range(7):
        a,b=r.uniform(.1,wd-.1),r.uniform(1.2,2.1); an=r.uniform(-.5,.5)+r.integers(0,2)*1.57; q=nd.gaussian_filter(w.draw(lambda d,p:d.polygon([p(a+u*math.cos(an)-v*math.sin(an),b+u*math.sin(an)+v*math.cos(an)) for u,v in((-.02,-.009),(.018,-.009),(.021,.009),(-.022,.009))],fill=255)),.7); C=C*(1-.65*q[...,None])+.65*q[...,None]*F4([.42,.33,.17]); R=R*(1-q)+.38*q; H+=.0001*q

    for cx,cz,a,b,k in hands: q=np.exp(-((x-cx)/a)**2-((z-cz)/b)**2)*(.6+.4*np.clip(w.n(.05,4)+.5,0,1.5)); C*=1-(1-F4([.40,.36,.29]))*(q*k).clip(0,1)[...,None]; R-=.22*q*k
    if soot: q=np.exp(-((x-soot[0]-.05*w.n(.5,3)*ss(0,1,z-soot[1]))/(.06+.18*np.clip(z-soot[1],0,2)))**2)*ss(-.05,.12,z-soot[1])*np.exp(-np.clip(z-soot[1]-.25,0,9)/.8); C*=(1-.80*np.clip(q*(1+.15*mid),0,1))[...,None]
    if tally:
        tx,tz,n_=tally; ST=((0,1,.8,1),(.4,1,.4,0),(.4,.5,.75,.5),(.12,.6,.12,0),(-.05,0,.9,0)); L=[]
        for i in range(n_):
            u0,v0=tx+(i%6)*.036+r.normal(0,.002),tz-(i//6)*.045+r.normal(0,.002)
            for a,b,c,d_ in ST[:5 if i<n_-1 else 2]: L.append([(u0+(a+(c-a)*t)*.024+r.normal(0,.0004),v0+(b+(d_-b)*t)*.026+r.normal(0,.0004)) for t in np.linspace(0,1,5)])
        q=nd.gaussian_filter(w.draw(lambda d,p:[d.line([p(*a) for a in l],fill=170,width=max(1,round(.0012/w.m))) for l in L]),.5); C*=(1-.62*q)[...,None]

    sp=ss(1.55,2.3,w.n(.010,3)+.5*mid)*ss(.55,.0,z); C*=(1-.5*sp)[...,None]; C*=(.80+.20*ss(0,.10,z)*ss(ht,ht-.12,z)*ss(0,.10,x)*ss(wd,wd-.10,x))[...,None]; C*=F4([.96,.955,.93])*.86
    save(w,name,C,R,H)

def sole(L=.285,W_=.10,px=.0008,kind=0,rs=None):
    """render script"""
    h,w=int(L/px),int(W_/px); y,x=np.mgrid[0:h,0:w].astype('f4'); t=1-y/h; u=(x/w-.5)*2
    c=.12*np.sin(t*3.1)-.05; hw=np.interp(t,[0,.03,.12,.25,.42,.55,.72,.86,.95,1],[.25,.52,.66,.66,.52,.62,.88,.82,.52,.1]); m=ss(1.02,.96,np.abs(u-c)/hw)
    if kind==0: tr=(np.sin(t*2*np.pi*26+np.abs(u)*3.)>.05)*(np.abs(np.sin(u*9))>.18)
    else: tr=((np.sin(t*np.pi*44)*np.sin(u*13))>-.25)
    arch=1-.85*ss(.30,.36,t)*ss(.50,.44,t); return (m*tr*arch).astype('f4')
def floor(name,x0,y0,wd,ht,px,seed,path,tiles=False,steps=(),dry=(),drips=()):
    """render script"""
    w=W(wd,ht,px,seed); r=w.r; X=w.x+x0; Yy=w.z+y0; mid=w.n(.4,6); big=w.n(1.4,5); fin=w.n(.03,4)
    a=w.tile('damaged_concrete_floor','Diffuse',4.5,.4,1.1); b=w.tile('dirty_concrete','Diffuse',3.,1.2,.3); k=ss(-.5,.7,big+.5*mid)[...,None]; ga=a.mean(-1,keepdims=True); a=ga+(a-ga)*.45; C=a*F4([1.62,1.62,1.60])*(1.25-.3*k)+b*.20*k; C=C.mean()*(C/C.mean())**1.25; C*=(1+.10*mid+.06*fin)[...,None]
    R=.62+.5*(w.tile('damaged_concrete_floor','Rough',4.5,.4,1.1)-.6)+.05*mid; H=(w.tile('damaged_concrete_floor','Displacement',4.5,.4,1.1)-.9)*.012+(w.tile('dirty_concrete','Displacement',3.,1.2,.3)-.25)*.003+.0004*fin
    if tiles:
        T=.305; ix=np.floor(X/T); iy=np.floor(Yy/T); h_=np.sin(ix*127.1+iy*311.7)*43758.5; h_-=np.floor(h_); par=((ix+iy)%2)[...,None]; tc=np.array(lin(F4([.62,.58,.48])))*(1-par)+np.array(lin(F4([.36,.27,.22])))*par
        dx=np.minimum(X/T%1,1-X/T%1)*T; dy=np.minimum(Yy/T%1,1-Yy/T%1)*T; d=np.minimum(dx,dy); gone=((h_[...]>.955)|(d<.0009+.002*np.clip(mid-.6,0,1)))|((dx+dy)<.03*np.clip(w.n(.6,2)-.9,0,1)); gm=nd.gaussian_filter(gone.astype('f4'),.8); marb=w.n(.06,5); TC=tc*(1+.10*marb+.16*(h_-.5)+.08*fin)[...,None]*(.85+.35*(b/b.mean()).mean(-1,keepdims=True)*.5)
        C=C*gm[...,None]+TC*(1-gm[...,None]); C*=(1-.5*np.exp(-d/.004)*(1-gm))[...,None]; R=R*gm+(.42+.06*marb)*(1-gm); H=H*gm+(.0022+.0006*(h_-.5)+.0002*mid)*(1-gm)

    D=np.full((w.Y,w.X),9.,'f4')
    for (ax,ay),(bx,by) in zip(path,path[1:]): vx,vy=bx-ax,by-ay; t=np.clip(((X-ax)*vx+(Yy-ay)*vy)/(vx*vx+vy*vy),0,1); D=np.minimum(D,np.hypot(X-ax-t*vx,Yy-ay-t*vy))
    walk=ss(.48,.10,D+.10*mid); C*=(1+.20*walk)[...,None]; R-=.16*walk

    e=np.minimum(np.minimum(w.x,wd-w.x),9); dust=np.clip(ss(.9,.0,e+.15*mid)*.75+.38*ss(.4,1.0,D),0,1)*(.65+.35*np.clip(w.n(.12,5)+.5,0,1.4)); dust*=1-.85*walk; cl=ss(1.35,2.2,w.n(.014,3)+.7*mid)*ss(.35,.0,e); dust=np.clip(dust+.4*cl,0,1)
    DC=F4([.205,.185,.155]); C=C*(1-.62*dust[...,None])+.62*dust[...,None]*DC*(1+.12*fin)[...,None]; R=R*(1-dust)+.95*dust; H=H*(1-.5*dust)+dust*.0005+cl*.0008*(1+fin)

    mud=np.zeros_like(D); wet=np.zeros_like(D); clump=np.zeros_like(D)
    def stamp(dst,s_,cx,cy,an,k):
        im=Image.fromarray((s_*255).astype('u1')); q=.0008/w.m; im=im.resize((max(1,int(im.width*q)),max(1,int(im.height*q))),Image.LANCZOS).rotate(math.degrees(an)-90,expand=True,resample=Image.BICUBIC); a_=np.asarray(im).astype('f4')/255; px_,py=int((cx-x0)/w.m-im.width/2),int((ht-(cy-y0))/w.m-im.height/2)
        X0,Y0=max(0,px_),max(0,py); X1,Y1=min(w.X,px_+im.width),min(w.Y,py+im.height)
        if X1>X0 and Y1>Y0: v=dst[Y0:Y1,X0:X1]; np.maximum(v,a_[Y0-py:Y1-py,X0-px_:X1-px_]*k,out=v)
    def walkprints(pts,dst,kind,f,amp=.10,st=.62):
        P=np.array(pts,'f8'); seg=np.hypot(*np.diff(P,axis=0).T); L=np.concatenate([[0],np.cumsum(seg)]); i=0; s_=r.uniform(0,.2)
        while s_<L[-1]:
            q=F4([np.interp(s_,L,P[:,j]) for j in(0,1)]); q2=F4([np.interp(min(L[-1],s_+.12),L,P[:,j]) for j in(0,1)]); d=q2-q; an=math.atan2(d[1],d[0]) if np.hypot(*d)>1e-3 else an; sd=1 if i%2 else -1; so=sole(kind=kind); so=so if sd>0 else so[:,::-1]
            stamp(dst,so,q[0]+sd*amp*math.sin(an),q[1]-sd*amp*math.cos(an),an+r.normal(-.1*sd,.06),f(s_/L[-1])); s_+=st*r.uniform(.9,1.1); i+=1
    for pts,kind,k0,k1 in dry: walkprints(pts,mud,kind,lambda t:k0+(k1-k0)*t)
    for pts,kind,k0,k1 in steps: walkprints(pts,wet,kind,lambda t:k0*(1-t)**.8+k1);
    patch=ss(-.7,.5,w.n(.05,5)); mud=nd.gaussian_filter(np.clip(mud*1.5*(.45+.55*patch)*(.5+.5*np.clip(w.n(.012,4)+.6,0,1.3)),0,1),.8); C=C*(1-.75*mud[...,None])+.75*mud[...,None]*F4([.135,.095,.060]); R=R*(1-mud)+.93*mud; H+=.0011*mud*(1+.4*fin)
    wet=np.clip(wet*1.35,0,1); puddle=w.blur(wet,.018); wetm=np.clip(ss(.10,.32,puddle+.10*mid*puddle*3)*np.clip(puddle*3.2,0,1)+wet*.6,0,1)
    if len(drips): wetm=np.maximum(wetm,nd.gaussian_filter(w.draw(lambda d,p:[d.ellipse([p(a-x0-q,b-y0+q*.9),p(a-x0+q,b-y0-q*.9)],fill=int(255*k)) for a,b,q,k in drips if q<.05]),1.2))
    for a,b,q,k in drips if len(drips) else ():
        if q>=.05: wetm=np.maximum(wetm,k*ss(.012,-.012,np.hypot((X-a),(Yy-b)*1.5)-q*(1+.35*w.n(.22,4))))
    ring=np.clip(w.blur(wetm,.006)*1.3-wetm,0,1); C*=(1-.52*wetm)[...,None]; C*=(1-.18*ring)[...,None]; R=R*(1-wetm)+(.13+.06*np.clip(fin,0,1))*wetm; H=H*(1-.45*wetm)
    slush=ss(.9,1.6,w.n(.012,4)+1.2*wet)*ss(.55,.9,wet)*(1 if tiles else .0); C=C*(1-.6*slush[...,None])+.6*slush[...,None]*F4([.30,.31,.33]); H+=.0018*slush

    cr=nd.gaussian_filter(w.cracks([(r.uniform(0,wd),r.uniform(0,ht),r.uniform(0,6.28),r.uniform(.8,2.6),r.uniform(1.,2.4)) for _ in range(3 if tiles else 6)]),.7)*(0.0 if tiles else 1); C*=(1-.8*cr)[...,None]; H-=.0022*cr
    if not tiles:
        Q=[(r.normal(.22,.9),r.normal(8.9,1.3),abs(r.normal(0,.0022))+.0008) for _ in range(90)]; red=nd.gaussian_filter(w.draw(lambda d,p:[d.ellipse([p(a-x0-q,b-y0+q),p(a-x0+q*1.1,b-y0-q)],fill=235) for a,b,q in Q]),.6)*.8; C=C*(1-red[...,None])+red[...,None]*F4([.20,.016,.010]); R=R*(1-red)+.35*red
    save(w,name,C,R,H,q=86)
r0=np.random.default_rng(5)
def go(n,f):
    if not ONLY or n in ONLY: f()
go('part',lambda:wall('part',3.76,2.78,4096,11,damp=.42,peel=.02,holes=70,ghosts=((2.86,3.20,1.45,1.93),(2.02,2.13,1.45,1.61)),patches=((2.80,2.18,.075),(2.62,.9,.10)),cr=((2.02,2.18,2.2,.9,1.8),(1.64,2.30,-.4,.75,1.1),(.2,2.7,-1.2,.8,1.3),(3.3,2.6,-1.9,.6,1.)),streaks=((2.24,1.70,.55,.012,1),(1.2,2.72,.8,.02,0),(2.9,2.75,.6,.03,0),(.4,2.7,1.1,.016,1)),hands=((.36,1.24,.10,.13,.9),(1.80,1.05,.07,.45,.7),(.42,1.05,.05,.4,.6)),tally=(2.62,1.58,17)))
go('left',lambda:wall('left',5.33,2.78,2560,12,damp=.62,peel=.10,holes=60,ghosts=((1.55,1.86,1.4,2.0),),patches=((3.3,1.5,.11),(4.4,.9,.08)),cr=((2.6,2.6,-1.3,1.5,1.8),(4.6,2.2,-2.,1.,1.2),(3.4,.1,1.4,.9,1.5)),streaks=((.6,2.7,1.2,.02,0),(2.9,2.66,1.5,.018,1),(3.02,2.66,.8,.010,1),(4.7,2.7,1.9,.03,0),(1.9,2.7,.7,.014,0)),soot=(.91,1.80),topwet=.16))
go('right',lambda:wall('right',5.33,2.78,2048,13,damp=.50,peel=.05,holes=50,cr=((1.6,2.6,-1.5,1.2,1.4),(4.2,2.4,-1.2,1.5,1.8)),streaks=((.5,2.7,1.8,.03,1),(3.2,2.7,.8,.02,0)),topwet=.10))
go('back',lambda:wall('back',3.76,2.78,2048,14,damp=.70,peel=.14,holes=40,cr=((.55,1.72,-2.2,.8,1.9),(1.60,1.72,-1.,1.1,1.6),(2.9,2.7,-1.7,1.2,1.4)),streaks=((.66,1.72,1.2,.03,0),(1.05,1.72,.9,.02,1),(1.46,1.72,1.3,.025,1),(3.6,2.7,2.2,.03,1)),topwet=.12))
go('front',lambda:wall('front',6.02,2.95,2048,15,damp=.35,peel=-.1,holes=40,cr=((2.6,2.8,-1.3,1.5,1.8),),streaks=((1.6,2.8,.7,.02,0),)))
go('frontp',lambda:wall('frontp',3.76,2.95,2048,16,damp=.25,peel=-.12,holes=40,hands=((1.92,1.28,.10,.13,.9),(3.42,1.1,.06,.4,.7)),cr=((3.3,2.4,1.4,.5,1.2),(1.95,2.25,2.,.7,1.2)),soot=(.73,2.2)))
PATHB=((.77,6.0),(.75,6.9),(-.55,7.45),(-.72,8.4),(-.75,9.8),(.1,10.55),(1.0,10.1),(1.02,8.4),(.78,7.0))
go('floorb',lambda:floor('floorb',-1.88,6.27,3.76,5.33,2560,21,PATHB,steps=((((.72,5.9),(.70,6.8),(.10,7.35),(-.60,7.75),(-.70,8.6),(-.68,9.5)),0,.95,.12),(((.88,5.9),(.92,6.9),(1.02,7.7)),1,.75,.05)),dry=(((-.62,9.9),(-.70,8.3),(.3,7.05),(.74,6.3)),0,.5,.25) and ((((-.62,9.9),(-.70,8.3),(.3,7.05),(.74,6.3)),0,.8,.45),(((.9,6.4),(1.08,8.2),(1.0,10.0),(.2,10.8)),1,.55,.8)),drips=[(1.12+r0.normal(0,.16),7.72+r0.normal(0,.16),abs(r0.normal(0,.010))+.003,r0.uniform(.4,1)) for _ in range(60)]+[(1.13,7.60,.10,.9)]))
go('floorf',lambda:floor('floorf',-1.88,.23,3.76,6.04,2048,22,((1.0,.2),(.95,2.),(.55,3.6),(.75,6.4)),tiles=True,steps=((((1.02,.25),(.95,2.),(.6,3.4),(.72,5.9)),0,.9,.55),(((.85,.25),(1.05,2.2),(.80,4.),(.88,5.9)),1,.75,.40),(((1.15,.3),(.9,1.8),(-.1,4.3)),0,.8,.1)),dry=((((.6,6.),(.9,3.),(1.,.4)),0,.4,.6),)))
def jamb():
    """render script"""
    w=W(.5,2.2,1024,31); r=w.r; x,z=w.x,w.z; brush=w.n(.006,3,sx=1.); st=w.n(.25,6); fine=w.n(.012,4); grain=np.asarray(Image.fromarray(w.n(.004,3),'F').resize((w.X,w.Y//24),Image.BICUBIC).resize((w.X,w.Y),Image.BICUBIC)); ck=w.crackle(.010,.003); c1=w.cell
    C=F4([.115,.040,.028])*(1+.22*st+.10*fine+.10*grain)[...,None]; ed=np.minimum.reduce([np.abs(x-e) for e in(.0,.09,.25,.34,.5)]); hz=np.exp(-((z-1.05)/.35)**2)+.9*np.exp(-((z-.25)/.3)**2)
    pot=1.7*np.exp(-ed/.006)*(.35+.65*hz)+.45*st+.35*w.n(.05,4)+.16*c1; m1=ss(1.02,1.06,pot); m2=ss(1.38,1.42,pot); C=C*(1-m1[...,None])+m1[...,None]*F4([.33,.30,.22])*(1+.1*fine)[...,None]; C=C*(1-m2[...,None])+m2[...,None]*F4([.20,.125,.070])*(1+.35*grain)[...,None]
    H=.0001*brush+.00012*grain-.0004*m1-.0003*m2+.0001*np.exp(-((pot-1.0)/.03)**2); hand=np.exp(-((z-1.12)/.28)**2)*ss(-.6,.8,st+fine*.4); C*=1-(1-F4([.45,.42,.38]))*hand[...,None]*.8; R=.42+.10*fine+.08*st-.14*hand+.4*m1; hair=np.exp(-(ck/.00025)**2)*ss(.2,1,w.n(.2,3)); C*=(1-.5*hair)[...,None]; H-=.0001*hair
    scr=w.draw(lambda d,p:[d.line([p(a,b),p(a+q*math.cos(t),b+q*math.sin(t))],fill=160,width=1) for a,b,q,t in zip(r.uniform(0,.5,150),r.uniform(.1,1.5,150),r.uniform(.01,.09,150),r.normal(1.4,.6,150))]); C=C*(1-.5*scr[...,None])+.5*scr[...,None]*F4([.25,.17,.12]); dirt=ss(.25,0,z); C*=(1-.55*dirt)[...,None]; R+=.3*dirt
    save(w,'jamb',C,R,H)
def dial():
    from PIL import ImageFont
    n=2048; im=Image.new('RGB',(n,n),(226,218,196)); d=ImageDraw.Draw(im); c=n/2; f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',178); k=(28,26,25)
    P=lambda a,r:(c+r*math.sin(a),c-r*math.cos(a))
    for i in range(60):
        a=i*math.pi/30; r0,r1,w_=(850,915,17) if i%5==0 else (885,915,6); u=(math.cos(a),math.sin(a)); p,q=P(a,r0),P(a,r1); d.polygon([(p[0]-u[0]*w_/2,p[1]-u[1]*w_/2),(p[0]+u[0]*w_/2,p[1]+u[1]*w_/2),(q[0]+u[0]*w_/2,q[1]+u[1]*w_/2),(q[0]-u[0]*w_/2,q[1]-u[1]*w_/2)],fill=k)
    for h in range(1,13): d.text(P(h*math.pi/6,712),str(h),font=f,fill=k,anchor='mm')
    d.text((c,c+330),'QUARTZ',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',44),fill=(70,60,55),anchor='mm')
    a=np.asarray(im).astype('f4')/255; w=W(1,1,n,41); rr=np.hypot(w.x-.5,w.z-.5); st=w.n(.4,5); a=a*(1-F4([.10,.20,.42])*(ss(.28,.50,rr+.05*st)*.8+.10*(1+st))[...,None]); sp=w.draw(lambda d,p:[d.ellipse([p(x-q,y+q),p(x+q,y-q)],fill=200) for x,y,q in zip(w.r.uniform(.05,.95,70),w.r.uniform(.05,.95,70),w.r.uniform(.0008,.0024,70))]); a*=(1-.6*nd.gaussian_filter(sp,1))[...,None]
    Image.fromarray((np.clip(a,0,1)*255).astype('u1')).resize((1024,1024),Image.LANCZOS).save(f'{OUT}/dial_col.jpg',quality=92)
go('jamb',jamb); go('dial',dial)
