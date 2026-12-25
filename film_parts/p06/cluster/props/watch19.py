"""render script"""
import bpy,math,random
import numpy as np
from scipy.ndimage import gaussian_filter
from h19 import *
import jasmine as _J
N,npmesh,quads,ss,n1,n2,simple=_J.N,_J.npmesh,_J.quads,_J.ss,_J.n1,_J.n2,_J.simple
MM=.001

def scr():
    im=bpy.data.images.get('LOOK表划痕')
    if im:return im
    H=2048;rg=random.Random(36);out=np.zeros((H,H,4),np.float32);out[...,3]=1
    def stroke(A,x,y,a,L,bend,w):
        m=max(4,int(L*H/40*1.5));s=np.linspace(0,1,m);an=a+bend*s;X=x+np.cumsum(np.cos(an))*L/m;Y=y+np.cumsum(np.sin(an))*L/m;i=((Y/40+.5)*H).astype(int);j=((X/40+.5)*H).astype(int);k=(i>=0)&(i<H)&(j>=0)&(j<H);A[i[k],j[k]]=np.maximum(A[i[k],j[k]],(w*np.sin(np.pi*(.04+.92*s))**.5)[k])
    a0=np.zeros((H,H));a1=a0.copy();a2=a0.copy()
    for _ in range(24):
        r=rg.uniform(15.6,18);t=rg.gauss(-.6,.9);d=rg.uniform(0,math.pi)
        for _ in range(rg.randint(5,22)):stroke(a0,r*math.cos(t)+rg.gauss(0,1.),r*math.sin(t)+rg.gauss(0,1.),d+rg.gauss(0,.22),rg.uniform(.4,2.6),rg.gauss(0,.12),rg.uniform(.25,.9))
    for t,d,L in((-.35,1.1,3.6),(-.52,.75,2.2),(.9,2.5,2.8),(2.45,.35,1.9),(-2.0,2.9,3.1),(-1.1,.2,1.6)):stroke(a1,16.9*math.cos(t)-L/2*math.cos(d),16.9*math.sin(t)-L/2*math.sin(d),d,L,.10,1.)
    for x,y,d,L,w in((-9,3,.42,13,.8),(-7,1.2,.36,8,.5),(3,-10,1.25,7,.65),(6,5,2.2,4.5,1.),(6.6,4.6,2.3,2.4,.8),(-3,-6,.1,5,.4)):stroke(a2,x,y,d,L,rg.uniform(-.12,.12),w)
    for cx,cy,q in((8,6,46),(-6,-8,30),(1,11,18)):
        d=rg.uniform(0,3)
        for _ in range(q):stroke(a2,rg.gauss(cx,2.2),rg.gauss(cy,1.8),d+rg.gauss(0,.35),rg.uniform(.3,2.2),rg.gauss(0,.2),rg.uniform(.1,.45))
    for c,(A,s) in enumerate(((a0,.6),(a1,1.15),(a2,.6))):b=gaussian_filter(A,s);out[...,c]=np.clip(b/(b.max()*.8),0,1)
    im=bpy.data.images.new('LOOK表划痕',H,H);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(out.ravel());im.update();im.pack();return im
def topmap(g):
    """render script"""
    mp=g.n('Mapping');g.put(mp.inputs['Vector'],g.n('TexCoord').outputs['Object']);mp.inputs['Scale'].default_value=(25,25,25);mp.inputs['Location'].default_value=(.5,.5,0);t=g.n('TexImage');t.image=scr();t.extension='EXTEND';g.put(t.inputs[0],mp.outputs[0]);s=g.n('SeparateColor');g.put(s.inputs[0],t.outputs[0]);return s.outputs
def steel(nm,polish):
    """render script"""
    def f(g):
        R,G,_=topmap(g);d=g.at('d');co=g.n('TexCoord').outputs['Object'];sm=g.noise(300,4);fine=g.noise(2600,3);c=g.mix(g.rng(sm,.4,.7),(.60,.585,.555),(.53,.505,.465));grime=g.m2('MULTIPLY',d,g.rng(g.noise(700,4),.30,.55,.35,1.))
        g.put(g.b.inputs['Metallic'],g.m2('SUBTRACT',1.,g.m2('MULTIPLY',grime,.92)));c=g.mix(grime,c,(.030,.022,.014))
        if polish:
            ro=g.m2('ADD',g.rng(sm,.38,.72,.055,.17),g.m2('MULTIPLY',R,.18));nb=g.bump(g.m2('ADD',g.m2('MULTIPLY',R,.35),G),.55,-.00002);nb=g.bump(sm,.10,.00012,nb)
        else:
            s=g.n('SeparateXYZ');g.put(s.inputs[0],co);v=g.n('CombineXYZ');rad=g.m2('SQRT',g.m2('ADD',g.m2('MULTIPLY',s.outputs[0],s.outputs[0]),g.m2('MULTIPLY',s.outputs[1],s.outputs[1])))
            g.put(v.inputs[0],g.m2('MULTIPLY',g.m2('ARCTAN2',s.outputs[1],s.outputs[0]),.0022));g.put(v.inputs[1],g.m2('MULTIPLY',s.outputs[2],1.));g.put(v.inputs[2],rad);br=g.noise(16000,3,v.outputs[0]);ro=g.rng(br,.3,.7,.20,.40);nb=g.bump(br,.28,.000025);nb=g.bump(G,.5,-.00002,nb)
        g.B(Base_Color=c,Roughness=g.m2('ADD',ro,g.m2('MULTIPLY',grime,.5)),Normal=nb)
    return simple(nm,f)
def _leather(g):
    w,d,sd,bk,sw=[g.at(k) for k in('w','d','sd','bk','sw')];co=g.n('TexCoord').outputs['Object'];uv=g.n('Attribute',attribute_name='uvs').outputs['Vector']
    vo=g.n('TexVoronoi',feature='DISTANCE_TO_EDGE');g.put(vo.inputs['Vector'],uv);vo.inputs['Scale'].default_value=1750;vo.inputs['Randomness'].default_value=.9;peb=g.rng(vo.outputs[0],.0,.22);n=g.noise(420,5,uv);n_=g.noise(130,4,uv);fi=g.noise(5200,3,uv)
    wr=g.m2('MULTIPLY',w,g.rng(n,.34,.60));c=g.mix(g.rng(n_,.35,.68),(.120,.050,.019),(.070,.028,.011));c=g.mix(g.m2('MULTIPLY',wr,.85),c,(.31,.165,.075));c=g.mix(g.m2('MULTIPLY',g.m2('SUBTRACT',1.,peb),.45),c,(.030,.013,.006))
    ti=g.m2('ADD',sw,g.m2('MULTIPLY',g.m2('SUBTRACT',g.noise(240,4,uv),.5),.55));c=g.mix(g.m2('MULTIPLY',g.rng(ti,.42,.62),.62),c,(.030,.014,.007));c=g.mix(g.m2('MULTIPLY',g.rng(g.m2('ABSOLUTE',g.m2('SUBTRACT',ti,.47)),.0,.045,1,0),.30),c,(.36,.27,.17))
    c=g.mix(g.m2('MULTIPLY',d,.9),c,(.017,.009,.005));c=g.mix(g.m2('MULTIPLY',bk,.9),c,g.mix(n,(.30,.17,.085),(.17,.085,.036)));c=g.mix(g.m2('MULTIPLY',sd,.75),c,g.mix(g.noise(1500,4,uv),(.20,.105,.048),(.060,.028,.013)))
    ro=g.m2('ADD',g.rng(n,.3,.7,.36,.56),g.m2('MULTIPLY',d,.2));ro=g.m2('SUBTRACT',ro,g.m2('MULTIPLY',wr,.08));nb=g.bump(peb,.42,.00006);nb=g.bump(n,.35,.00010,nb);nb=g.bump(fi,.22,.00003,nb);g.B(Base_Color=c,Roughness=ro,Normal=nb,Specular_IOR_Level=.45)
def _thread(g): n=g.noise(900,3);g.B(Base_Color=g.mix(g.rng(n,.35,.65),(.42,.33,.20),(.15,.095,.05)),Roughness=.8,Normal=g.bump(g.noise(6500,2),.8,.00005))
def _dial(g):
    r=g.at('r');n=g.noise(170,5);sp=g.noise(900,3);c=g.mix(g.m2('MULTIPLY',g.rng(r,.55,1.05),g.rng(n,.3,.7,.4,1.)),(.80,.765,.66),(.60,.47,.27));c=g.mix(g.m2('MULTIPLY',g.rng(sp,.69,.76),.5),c,(.34,.22,.10));g.B(Base_Color=c,Roughness=.48,Normal=g.bump(g.noise(5200,2),.10,.00003))
def _ink(g): g.B(Base_Color=(.018,.016,.015),Roughness=.42)
def _lume(g): g.B(Base_Color=g.mix(g.noise(1600,3),(.56,.50,.30),(.40,.31,.15)),Roughness=.8,Normal=g.bump(g.noise(5000,2),.7,.00005))
def _red(g): g.B(Base_Color=(.42,.045,.025),Roughness=.32)
def _dark(g): g.B(Base_Color=(.020,.021,.026),Roughness=g.rng(g.noise(900,3),.3,.7,.16,.30),Coat_Weight=.5,Coat_Roughness=.06)
def _glass(g):
    R,G,B=topmap(g);sm=g.noise(110,3);nb=g.bump(B,.45,-.000012);nb=g.bump(sm,.05,.0002,nb);g.B(Base_Color=(.985,.985,.965),Transmission_Weight=1.,IOR=1.49,Normal=nb,Roughness=g.m2('ADD',g.rng(g.noise(210,4),.48,.72,.0,.035),g.m2('MULTIPLY',B,.10)))
    tr=g.n('BsdfTransparent');g.put(tr.inputs[0],(.95,.95,.93));lp=g.n('LightPath');g.t.links.new(g.shmix(lp.outputs['Is Shadow Ray'],g.b.outputs[0],tr.outputs[0]),g.out.inputs[0])

def turned(par,name,pts,mt,n=256,dent=None):
    """render script"""
    P=[];D=[];q=[np.array(p[:2],float) for p in pts]
    for i,p in enumerate(pts):
        rf=p[2]
        if i in(0,len(pts)-1) or rf<=0:P.append(q[i]);D.append(p[3]);continue
        a,b=q[i-1]-q[i],q[i+1]-q[i];la,lb=np.linalg.norm(a),np.linalg.norm(b);e=min(rf,la*.42,lb*.42);A,B=q[i]+a/la*e,q[i]+b/lb*e
        for t in(-.12,0,.2,.4,.6,.8,1,1.12):
            if t<0:v=A-a/la*(-e*.12)
            elif t>1:v=B+b/lb*e*.12
            else:v=A*(1-t)**2+2*q[i]*t*(1-t)+B*t*t
            P.append(v);D.append(p[3])
    P=np.array(P);A=np.linspace(0,2*math.pi,n,endpoint=False);R=np.repeat(P[:,0:1],n,1);Z=np.repeat(P[:,1:2],n,1)
    if dent:R,Z=dent(R,Z,A)
    V=np.stack([R*np.cos(A),R*np.sin(A),Z],2).reshape(-1,3);return npmesh(name,V*MM,quads(n,len(P),True),mt,par,{'d':np.repeat(D,n),'r':(R/15.).ravel()})
def spline(pts,m):
    """render script"""
    P=np.array(pts,float);E=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(len(P)-1):
        t=np.linspace(0,1,40,endpoint=False)[:,None];a,b,c,d=E[i:i+4];o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    o=np.vstack(o+[P[-1:]]);l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]);s=np.linspace(0,l[-1],m);return np.stack([np.interp(s,l,o[:,k]) for k in range(o.shape[1])],1),l[-1]
def tubing(par,name,path,rad,mt,na=16,closed=False,d=0.,flat_=1.):
    """render script"""
    P=np.asarray(path,float);T=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);up=np.array((0,0,1.)) if abs(T[:,2]).max()<.95 else np.array((1.,0,0));X=np.cross(T,up);X/=np.linalg.norm(X,axis=1,keepdims=True);Y=np.cross(X,T);A=np.linspace(0,2*math.pi,na,endpoint=False);r=np.broadcast_to(rad,len(P))[:,None,None]
    V=P[:,None]+r*(X[:,None]*np.cos(A)[None,:,None]+Y[:,None]*np.sin(A)[None,:,None]*flat_);F=quads(na,len(P),True);
    if closed:b=(len(P)-1)*na;i=np.arange(na);j=(i+1)%na;F=np.concatenate([F,np.stack([b+i,b+j,j,i],1)])
    return npmesh(name,V.reshape(-1,3)*MM,F,mt,par,{'d':np.full(len(P)*na,d)})

NVV=87
def strap(par,name,sgn,pts,T0,T1,W0,W1,holes=(),creases=(),tip=False,seed=1,sweat=(),stitch=(4.,0.),dents=(),side=0.):
    """render script"""
    c,L=spline(pts,2000);tn=np.gradient(c,axis=0);tn/=np.linalg.norm(tn,axis=1,keepdims=True);sl=np.linspace(0,L,2000);ov=T0/2
    ns=int((L+ov)/.17);s=np.linspace(-ov,L,ns);s[:24]=-ov*np.cos(np.linspace(0,math.pi/2,24))+0.;s[24:]=np.linspace(.2,L,ns-24)
    if not tip:s[-24:]=L-ov*.72+ov*.72*np.sin(np.linspace(0.02,math.pi/2,24));s[24:-24]=np.linspace(.2,L-ov*.74,ns-48)
    else:s[-40:]=L-9+9*np.sin(np.linspace(0,math.pi/2,40));s[24:-40]=np.linspace(.2,L-9.2,ns-64)
    T=T0+(T1-T0)*ss(3,L*.55,s);T=T*np.sqrt(np.clip(1-(np.clip(-s,0,None)/ov)**2,.0004,1))
    W=(W0+(W1-W0)*ss(0,L*.8,s))/2
    if tip:W=W*np.clip(1-(np.clip(s-(L-9),0,None)/9.0)**2.3,.0004,1)**.5;T=T*(1-.35*ss(L-3,L,s))
    else:T=T*np.sqrt(np.clip(1-(np.clip(s-(L-ov*.72),0,None)/(ov*.72))**2,.0004,1))
    c[:,1]=np.maximum(c[:,1],np.interp(sl,s,T)/2*np.abs(tn[:,0])+.04)
    a=np.linspace(-1,1,NVV);v=np.sign(a)*(1-(1-np.abs(a))**1.7);ed=(1-np.abs(v)**11)**(1/2.4);ed[0]=ed[-1]=.12;s_,v_=np.meshgrid(s,v,indexing='ij');W_,T_=W[:,None],T[:,None];y=v_*W_*(1+.012*n1(s_*.35+np.sign(v_)*5,seed))
    hid=np.zeros(s_.shape,bool);kill=np.zeros((ns-1,NVV-1),bool);cs=(s_[:-1,:-1]+s_[1:,1:])/2;cy=(y[:-1,:-1]+y[1:,1:])/2;rim=np.zeros(s_.shape);S2=s_.copy()
    for hs,hy,ha,hb in holes:
        k=((cs-hs)/ha)**2+((cy-hy)/hb)**2<1;kill|=k;tv=np.zeros(s_.shape,int)
        for i,j in((0,0),(0,1),(1,0),(1,1)):tv[i:ns-1+i,j:NVV-1+j]+=k
        b=(tv>0)&(tv<4);q=np.arctan2((y-hy)/hb,(S2-hs)/ha);S2=np.where(b,hs+ha*np.cos(q),S2);y=np.where(b,hy+hb*np.sin(q),y);dd=np.sqrt(((S2-hs)/ha)**2+((y-hy)/hb)**2);rim=np.maximum(rim,np.exp(-np.clip(dd-1,0,None)/.35))

    top=np.zeros(s_.shape);dirt=np.zeros(s_.shape)
    for s0,dep,wd,slant,x0,x1 in creases:
        q=S2-s0-slant*v_-.55*n1(v_*3.1+s0,seed+int(s0*10))-.18*n1(v_*9+s0,seed+3);m=ss(x0-.12,x0+.15,v_)*(1-ss(x1-.15,x1+.12,v_));g=np.exp(-(q/wd)**2)*m*(.75+.35*n1(v_*6,seed+int(s0*7)));top-=dep*g;top+=dep*.33*np.exp(-((np.abs(q)-wd*2.1)/(wd*1.0))**2)*m;dirt=np.maximum(dirt,g*min(1,dep*4.2))
    for s0,wd,dep in dents:q=np.exp(-(np.abs(S2-s0)/wd)**4)*(np.abs(v_)<.97);top-=dep*q;dirt=np.maximum(dirt,.38*q)
    ins=(W_-np.abs(y));gr=np.exp(-((ins-1.55)/.30)**2)*(s_>stitch[0]-1.5)*(s_<L-stitch[1]);top-=.13*gr;dirt=np.maximum(dirt,.45*gr);top+=.16*(1-np.abs(v_)**2.2)*(T_/T0)+.05*n2(s_*.35,v_*3,seed+8);top-=.22*rim;dirt=np.maximum(dirt,.85*rim)
    top*=np.clip(T_/T0*1.4,0,1);dirt=np.maximum(dirt,.5*ss(1.5,-1.,s_))
    i=np.interp(S2.clip(0,L),sl,np.arange(2000));cy_=np.interp(i,np.arange(2000),c[:,0])+np.minimum(S2,0)*tn[0,0];cz=np.interp(i,np.arange(2000),c[:,1])+np.minimum(S2,0)*tn[0,1];ty=np.interp(i,np.arange(2000),tn[:,0]);tz=np.interp(i,np.arange(2000),tn[:,1])
    sway=side*(S2.clip(0,L)/L)**2
    def put(h):return np.stack([y+sway,sgn*(cy_-tz*h),cz+ty*h],2)
    up=put(T_/2*ed+top*np.clip(ed*1.3-.3,0,1));dn=put(-T_/2*ed);V=np.concatenate([up.reshape(-1,3),dn.reshape(-1,3)]);K=ns*NVV;f=quads(NVV,ns);kf=~kill.ravel();f=f[kf];F=[f,f[:,::-1]+K]
    e=[np.stack([np.arange(ns-1)*NVV+j,np.arange(1,ns)*NVV+j],1) for j in(0,NVV-1)]+[np.stack([i*NVV+np.arange(NVV-1),i*NVV+np.arange(1,NVV)],1) for i in(0,ns-1)]
    e=np.concatenate(e)
    if kill.any():
        E={}
        for q in quads(NVV,ns)[~kf]:
            for x,z in zip(q,np.roll(q,-1)):
                k=(min(x,z),max(x,z));E[k]=E.get(k,0)+1
        e=np.concatenate([e,np.array([k for k,n in E.items() if n==1])])
    F.append(np.stack([e[:,0],e[:,1],e[:,1]+K,e[:,0]+K],1));F=np.concatenate(F)
    if sgn>0:F=F[:,::-1]
    edge=ss(.80,1.,np.abs(v_));hump=ss(.02,.16,top)*.5;sw=np.zeros(s_.shape)
    for s0,v0,rs,rv in sweat:sw=np.maximum(sw,np.clip(1.15-np.sqrt(((s_-s0)/rs)**2+((v_-v0)/rv)**2)*.65,0,1.2))
    bend=ss(.012,.05,np.abs(np.gradient(np.arctan2(tz[:,0],ty[:,0]),s)))[:,None]*np.ones(NVV);two=lambda a,b=None:np.concatenate([a.ravel(),(a if b is None else b).ravel()])
    o=npmesh(name,V*MM,F,simple('LOOK皮带',_leather),par,{'w':two(np.clip(edge*.9+hump+bend*.45+.35*ss(L-14,L,s_)*tip,0,1)),'d':two(dirt,dirt*0),'sd':two(ss(.5,.25,np.repeat(ed[None],ns,0))),'bk':two(s_*0,s_*0+1),'sw':two(sw,sw*0)})
    at_=o.data.attributes.new('uvs','FLOAT_VECTOR','POINT');q=np.stack([y,s_,s_*0],2).reshape(-1,3);at_.data.foreach_set('vector',(np.concatenate([q,q+[40,0,0]])*MM).astype(np.float32).ravel())
    if (V[:,2].min()<-.02):print('表带穿桌',name,round(float(V[:,2].min()),3))
    def at(ss_,yy,h=0.):
        i=np.clip(ss_,0,L)/L*1999;cy=np.interp(i,np.arange(2000),c[:,0]);cz=np.interp(i,np.arange(2000),c[:,1]);ty=np.interp(i,np.arange(2000),tn[:,0]);tz=np.interp(i,np.arange(2000),tn[:,1]);w=np.interp(ss_,s,W);t=np.interp(ss_,s,T);ov_=np.clip(ss_-L,0,None);return np.stack([np.asarray(yy)*1.+side*(np.clip(ss_,0,L)/L)**2,sgn*(cy+ty*ov_-tz*h),cz+tz*ov_+ty*h],-1),w,t

    rg=random.Random(seed);VV=[];FF=[];m=9;na=8;k=0
    for sd_ in(-1,1):
        x=stitch[0]
        while x<L-stitch[1]-3:
            w=float(np.interp(x+1,s,W));ln=2.05+rg.uniform(-.15,.15);u=np.linspace(0,1,m);yy=sd_*(w-1.55)+(u-.5)*.22*sd_+rg.uniform(-.05,.05);h=float(np.interp(x,s,T))/2*.985+.02+.13*np.sin(np.pi*u)-.10;loose=(sd_==1 and abs(x-stitch[0]-15)<1.6 and tip)
            if loose:h=h+u**1.5*1.3;yy=yy+u*1.1
            p,_,_=at(x+ln*u,yy,h);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True);X=np.cross(t,(0,0,1.));X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-9;Y=np.cross(X,t);r=(.25*np.sqrt(np.clip(1-(2*u-1)**6,.03,1)))[:,None,None]*(.62 if loose else 1);A=np.linspace(0,2*math.pi,na,endpoint=False)
            VV.append((p[:,None]+r*(X[:,None]*np.cos(A)[None,:,None]+Y[:,None]*np.sin(A)[None,:,None])).reshape(-1,3));FF.append(quads(na,m,True)+k);k+=m*na;x+=2.95
    npmesh(name+'_线',np.concatenate(VV)*MM,np.concatenate(FF),simple('LOOK缝线',_thread),par);return at,L
def keeper(par,at,s0,skew,wd=4.6,seed=1):
    """render script"""
    p0,w,t=at(np.array([s0]),np.array([0.]));w=float(w[0])+.35;t=float(t[0]);na=96;A=np.linspace(0,2*math.pi,na,endpoint=False);pr=np.linspace(0,2*math.pi,18,endpoint=False);c,s=np.cos(A),np.sin(A);ex=.24;V=[];wv=[]
    for q in pr:
        off=np.sign(math.cos(q))*abs(math.cos(q))**.45*wd/2;h=.55+.55*np.sign(math.sin(q))*abs(math.sin(q))**.6;yy=np.sign(c)*np.abs(c)**ex*(w+h);zz=np.sign(s)*np.abs(s)**.42*(t/2+.25+h);x=s0+off+skew*yy+.12*n1(A*2,seed)*0
        P,_,_=at(x,yy,zz);V.append(P);wv.append(np.full(na,.25+.75*(abs(math.cos(q))>.8)))
    V=np.array(V);f=quads(na,18,True);b=17*na;i=np.arange(na);j=(i+1)%na;f=np.concatenate([f,np.stack([b+i,b+j,j,i],1)]);o=npmesh('W_KEEPER',V.reshape(-1,3)*MM,f,simple('LOOK皮带',_leather),par,{'w':np.array(wv).ravel()*.9,'d':np.zeros(na*18),'sd':np.zeros(na*18),'bk':np.zeros(na*18),'sw':np.zeros(na*18)+.1})
    q=np.stack([np.tile(A*7,18),np.repeat(pr*1.2,na),np.zeros(na*18)+seed*20],1);o.data.attributes.new('uvs','FLOAT_VECTOR','POINT').data.foreach_set('vector',(q*MM).astype(np.float32).ravel());return float(V[...,2].min())

def hand(par,name,l,tail,w,z,mt,lume=None):
    """render script"""
    o=[(-w*.55,-tail),(w*.55,-tail),(w*.62,-tail*.3),(w,l*.12),(w*.82,l*.86),(0,l),(-w*.82,l*.86),(-w,l*.12),(-w*.62,-tail*.3)];m=[(0,-tail*.9),(0,l*.97)];n=len(o);h=.10+.10*min(1,w)
    V=[(x,y,0) for x,y in o]+[(x,y,h*.45) for x,y in o]+[(x*.12,y*.97,h) for x,y in o];F=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[(i+n,(i+1)%n+n,(i+1)%n+2*n,i+2*n) for i in range(n)]+[tuple(range(2*n,3*n))]
    a=mesh(name,[(x*MM,y*MM,q*MM) for x,y,q in V],F,mt);a.parent=par;a.location=(0,0,z*MM)
    if lume:
        y0,y1,k=lume;p=[(-k,y0),(k,y0),(k*.8,y1-k),(0,y1),(-k*.8,y1-k)];b=mesh(name+'_光',[(x*MM,y*MM,(h+.03)*MM) for x,y in p]+[(x*MM,y*MM,0) for x,y in p],[(0,1,2,3,4)]+[(i,i+5,(i+1)%5+5,(i+1)%5) for i in range(5)],simple('LOOK夜光',_lume));b.parent=a
    return a
def make(loc=(0,0,0),rot=0,time=2.9,curl=1.,tail=100.,fast=False,**kw):
    r=_J.root_('WATCH19',loc,rot);r['time']=float(time);r['sec']=-1.;pol,bru=steel('LOOK表钢抛光',True),steel('LOOK表钢拉丝',False);S=bpy.context.scene
    r.id_properties_ui('time').update(min=0.,max=48.,description='小时');r.id_properties_ui('sec').update(min=-1.,max=1e5,description='-1 跟着 time；否则秒')

    turned(r,'W_CASE',[(.01,0,0,0),(13.6,0,.15,0),(14.0,.35,.15,.4),(14.0,.85,.1,1.),(16.4,.85,.2,.5),(17.5,1.7,.5,0),(17.72,2.6,.6,0),(17.72,5.35,.16,.0),(17.35,5.72,.1,.6),(16.9,5.78,.05,1.),(16.9,6.2,0,1.)],bru)
    def dent(R,Z,A):
        for a0,w,d in((-.42,.035,.17),(-.50,.018,.10),(1.22,.026,.12),(3.6,.030,.10)):k=d*np.exp(-(((A-a0+math.pi)%(2*math.pi)-math.pi)/w)**2)*ss(6.2,6.7,Z)*ss(16.4,17.4,R);R=R-k;Z=Z-k*.5
        return R,Z
    arc=[(18.0-1.75*(1-math.cos(t)),6.55+1.22*math.sin(t)) for t in np.linspace(0,math.pi/2,14)]
    turned(r,'W_BEZEL',[(16.85,5.95,0,1.),(17.6,5.95,.08,.8),(18.0,6.12,.10,.15)]+[(a,b,0,0) for a,b in arc]+[(15.92,7.77,.08,0),(15.72,7.60,.06,.8),(15.68,6.9,.05,1.),(15.68,4.8,0,0)],pol,360,dent)

    out=[(10,5.55),(15,5.5),(18.2,5.15),(20.8,4.15),(22.4,2.55),(22.62,1.35),(22.1,.72),(20.6,.70),(18,.95),(10,1.2)]
    C,_=spline(out,64);C=np.concatenate([C,[[10,3.4]]]);n=len(C)
    for sx in(-1,1):
        for sy in(-1,1):
            V=[];F=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
            for x0,x1 in((9.12,9.12),(12.05,11.45)):V+=[(sx*(x0+(x1-x0)*float(ss(14,22.6,y)))*MM,sy*max(y,math.sqrt(16.4**2-x0*x0))*MM,z*MM) for y,z in C]
            if sx*sy<0:F=[f[::-1] for f in F]
            o=mesh('W_LUG',V,F,pol,smooth=True);o.parent=r;m=o.modifiers.new('b','BEVEL');m.width=.42*MM;m.segments=4;m.limit_method='ANGLE';m.angle_limit=.9;m.harden_normals=True;o.data.attributes.new('d','FLOAT','POINT').data.foreach_set('value',[.55*float(ss(17.6,16.8,abs(v[1])/MM)) for v in V])
    for sy in(-1,1):tubing(r,'W_BAR',[(x,sy*20.45,2.55) for x in(-9.6,-9.,-8.9,8.9,9.,9.6)],[.45,.45,.75,.75,.45,.45],pol,20,d=.3)

    na=30*8;A=np.linspace(0,2*math.pi,na,endpoint=False);pr=[(1.2,17.4,0),(1.2,18.45,0),(1.95,18.5,0),(2.22,18.65,.6),(2.36,18.9,1),(2.38,19.6,1),(2.36,20.6,1),(2.20,20.95,.7),(1.9,21.15,0),(1.2,21.28,0),(.02,21.32,0)];V=[];dd=[]
    for a,x,k in pr:
        fl=np.clip(np.cos(A*30)*1.5,-1,1);R=a+.13*k*fl;V.append(np.stack([np.full(na,x),R*np.cos(A),R*np.sin(A)+3.55],1));dd.append(k*ss(.2,-.8,fl)*.95)
    npmesh('W_CROWN',np.concatenate(V)*MM,quads(na,len(pr),True),pol,r,{'d':np.concatenate(dd)})

    turned(r,'W_DIAL',[(.01,4.9,0,0),(5,4.9,0,0),(10,4.9,0,0),(13,4.9,0,0),(15.2,4.88,0,0)],simple('LOOK字盘',_dial),160);turned(r,'W_REHAUT',[(14.95,4.86,0,.7),(15.0,5.0,.05,.4),(15.56,6.5,0,0)],bru,200)
    ink=simple('LOOK表墨',_ink);V=[];F=[]
    for i in range(60):
        a=i*math.pi/30;w,r0,r1=(.24,12.75,14.55) if i%5==0 else (.065,13.75,14.55);b=len(V)
        for x,y in((-w,r0),(w,r0),(w,r1),(-w,r1)):V.append((x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a),4.925))
        F.append((b,b+1,b+2,b+3))
    npmesh('W_TICKS',np.array(V)*MM,F,ink,r);fn=T.font('FilmSans.ttf')
    def word(s,x,y,z,sp=1.):
        c=bpy.data.curves.new('W_字','FONT');c.body=s;c.font=fn;c.size=z*MM;c.space_character=sp;c.align_x='CENTER';c.align_y='CENTER';c.resolution_u=6;c.materials.append(ink);o=bpy.data.objects.new('W_字',c);S.collection.objects.link(o);o.parent=r;o.location=(x*MM,y*MM,4.925*MM)
    for h in range(1,13):a=h*math.pi/6;word(str(h),10.7*math.sin(a)*(1. if h!=12 else 1),10.55*math.cos(a),3.7)
    word('RIDGEWAY',0,5.5,1.62,1.12);word('SHOCK RESISTANT',0,-5.3,.82,1.1)

    dk=simple('LOOK表针',_dark);hh=hand(r,'W_HH',8.2,2.0,.86,5.10,dk,(2.4,7.0,.42));mm=hand(r,'W_HM',13.0,2.4,.64,5.42,dk,(3.6,11.3,.30));hs=hand(r,'W_HS',13.6,4.2,.13,5.80,simple('LOOK秒针',_red))
    turned(r,'W_CAP',[(.95,5.0,0,0),(.95,5.40,.05,0),(.62,5.42,.03,0),(.62,5.98,.12,0),(.01,6.06,0,0)],pol,40);turned(hs,'W_HSC',[(.9,-.02,0,0),(.9,.13,.04,0),(.01,.15,0,0)],simple('LOOK秒针',_red),40)
    st='t*3600' if fast else 'floor(t*3600+.001)'
    for o,ex in((hh,'-t*.5235987756'),(mm,'-t*6.283185307'),(hs,f'(-({st}) if s<0 else -s)*.1047197551')):
        d=o.driver_add('rotation_euler',2).driver;d.type='SCRIPTED'
        for nm,k in(('t','time'),('s','sec')):
            if nm=='s' and o is not hs:continue
            v=d.variables.new();v.name=nm;v.type='SINGLE_PROP';v.targets[0].id=r;v.targets[0].data_path=f'["{k}"]'
        d.expression=ex

    R0=15.66;dome=lambda q,h:h*(1-(q/R0)**2);o_=[(q,7.52+dome(q,1.40),0,0) for q in np.linspace(.01,15.1,34)]+[(15.42,7.52+dome(15.42,1.4)-.08,0,0),(R0,7.32,0,0),(R0,6.55,0,0)]+[(q,6.55+dome(q,1.25),0,0) for q in np.linspace(15.3,.01,30)]
    g=turned(r,'W_GLASS',o_,simple('LOOK表蒙',_glass),200);g.data.flip_normals()

    cu=curl;y0=20.45;l6=tail;kt=tail/100
    a6,L6=strap(r,'W_STRAP6',-1,[(y0,2.55),(24.5,2.75),(30,2.0),(y0+17.5*kt,1.42),(y0+27.5*kt,1.55),(y0+37.5*kt,2.6+.5*cu),(y0+45.5*kt,2.4+.5*cu),(y0+55.5*kt,1.35+.7*cu),(y0+67.5*kt,1.25+3.4*cu),(y0+l6-13-4*cu,1.22+8.0*cu),(y0+l6-3-9.5*cu,1.2+14.*cu)],3.6,2.1,17.7,15.0,
        holes=[(l6-16-6.5*i,(.05,-.04,.03,0,.05,-.03,.02)[i],(1.0,1.0,1.0,1.42,1.05,1.,1.)[i],(.92,.92,.95,1.02,.93,.92,.92)[i]) for i in range(7)],
        creases=[(5.2,.20,.30,.5,-1,1),(7.4,.13,.24,-.4,-1,.5),(9.0,.10,.22,.3,-.4,1),(l6-37.2,.26,.34,.35,-1,1),(l6-39.0,.15,.24,-.5,-1,.35),(l6-34.0,.17,.26,.25,-.9,1),(l6-31.2,.11,.22,-.3,.0,1),(l6-43.5,.12,.24,.5,-1,.2),(l6-24.,.10,.22,.4,-1,.6),(28.,.08,.24,-.6,-.2,1),(33.,.07,.2,.5,-1,.1)],
        tip=True,seed=6,sweat=[(4,-.2,13,1.6),(l6-35.5,.3,8.5,1.1)],stitch=(4.5,9.5),dents=[(l6-27.6,.62,.20)],side=2.2)
    a12,L12=strap(r,'W_STRAP12',1,[(y0,2.55),(24.5,2.75),(31,2.3),(40,2.0),(50,2.55),(60,2.75),(70,2.75),(81,2.45),(86,2.3)],3.6,2.5,17.7,15.4,
        holes=[(63.2,0,1.75,1.05)],creases=[(4.8,.19,.30,-.4,-1,1),(6.9,.13,.24,.5,-.6,1),(17.,.11,.25,.5,-1,.4),(19.5,.14,.26,-.3,-.5,1),(24.,.09,.22,.4,-1,1),(33.,.08,.2,-.5,-1,.2)],seed=12,sweat=[(3,.3,12,1.7),(47,-.4,8,1.)],stitch=(4.5,13.),side=-1.2)
    z1=keeper(r,a12,54.0,.0,seed=2);z2=keeper(r,a12,41.5,.055,seed=4)

    e,_,_=a12(np.array([L12-1.1]),np.array([0.]));bx,by,bz=e[0];q=[]
    for i in range(96):
        t=i/96*2*math.pi;c,s=math.cos(t),math.sin(t);x=math.copysign(abs(c)**.42,c)*9.0;y=math.copysign(abs(s)**.42,s)*6.1;q.append((bx+x,by+5.2+y,max(1.32,bz-.9+.9*(1-(y/6.1)**2)*.6)))
    tubing(r,'W_BUCKLE',q,1.22,pol,18,True,flat_=.86);tubing(r,'W_PIN',[(bx+x,by,bz) for x in np.linspace(-8.9,8.9,8)],.62,pol,14,d=.3)
    s=np.linspace(0,1,24);tp=[(bx+.15*math.sin(3*k),by-1.0+13.0*k,bz+1.05+.75*math.sin(math.pi*min(1,k*1.25))*(1-k)+(-(bz+1.05)+2.80)*k**3) for k in s];tubing(r,'W_TONGUE',tp,.78*(1-.35*s**4),pol,16,flat_=.8)
    r['占高']=max(0.,-min(z1,z2));
    if min(z1,z2)<-.05:print('表带圈穿桌',round(min(z1,z2),2))
    return r
def key_time(r,kv,prop='time',interp='LINEAR'):
    for f,v in kv:r[prop]=float(v);r.keyframe_insert(f'["{prop}"]',frame=f)
    for fc in fcurves(r):
        if fc.data_path==f'["{prop}"]':
            for k in fc.keyframe_points:k.interpolation=interp
