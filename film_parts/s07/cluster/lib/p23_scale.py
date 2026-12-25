"""render script"""
import bpy,math,random;import numpy as np;from mathutils import Euler,Vector,noise as mn
D=bpy.data;TAU=2*math.pi
def ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
class Nz:
    """render script"""
    def __init__(s,seed):s.g=np.random.default_rng(seed).random((64,64))*2-1
    def __call__(s,x,y,f=1.,o=1):
        r=0;a=1.;w=0
        for k in range(o):
            q=.7+1.13*k;c,z=math.cos(q),math.sin(q);x_,y_=np.asarray(x)*f,np.asarray(y)*f;x_,y_=x_+.22*np.sin(y_*1.9+k),y_+.22*np.sin(x_*1.7+2*k);X=x_*c-y_*z+17.3*k+500;Y=x_*z+y_*c+9.1*k+500;i=np.floor(X).astype(int);j=np.floor(Y).astype(int);u=X-i;v=Y-j;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);g=s.g;i0,i1,j0,j1=i%64,(i+1)%64,j%64,(j+1)%64
            r=r+a*((g[i0,j0]*(1-u)+g[i1,j0]*u)*(1-v)+(g[i0,j1]*(1-u)+g[i1,j1]*u)*v);w+=a;a*=.5;f*=2.03
        return r/w*1.6
def _cdf(w,n):
    """render script"""
    c=np.concatenate([[0],np.cumsum((w[1:]+w[:-1])/2)]);return np.interp(np.linspace(0,c[-1],n),c,np.linspace(0,1,len(w)))
class Form:
    """render script"""
    def __init__(s,L,W,seed,wet,broken=False):
        s.L,s.W,s.wet,s.broken,s.seed=L,W,wet,broken,seed;s.R=random.Random(seed);s.n=[Nz(seed*31+i) for i in range(8)];R=s.R;s.fx=L*.11;k=L/14.5;s.k=k
        s.nrad=11 if k>.6 else 7;s.half=math.radians(63);s.rad=[math.pi-s.half+2*s.half*(i+.5+R.uniform(-.16,.16))/s.nrad for i in range(s.nrad)];s.r0=[R.choice((.10,.14,.2,.34,.5)) for _ in s.rad]
        s.nring=104 if k>.6 else 38;s.nct=92 if k>.6 else 34;s.post=math.radians(74)
        s.years=(.36,.60,.79,.92) if k>.6 else (.55,.85);q=np.linspace(0,1.12,3000);d=1+sum(1.1*np.exp(-((q-y)/.017)**2) for y in s.years);d*=1.18-.3*q;c=np.concatenate([[0],np.cumsum((d[1:]+d[:-1])/2)]);s.q,s.dq=q,d;s.N=c/np.interp(1,q,c)*s.nring
        s.dis=[(R.uniform(.25,.95),R.uniform(2.3,TAU-2.3),R.choice((-1,1))) for _ in range(26)]
        t=np.linspace(-math.pi,math.pi,2049);s.t=t;lo,hi=np.zeros_like(t),np.full_like(t,L)
        for _ in range(40):m=(lo+hi)/2;v=s._in(s.fx+m*np.cos(t),m*np.sin(t));lo=np.where(v,m,lo);hi=np.where(v,hi,m)
        s.R0=lo;s.nib=[(R.uniform(-2.9,2.9),R.uniform(.02,.055),R.uniform(.25,.8)*k) for _ in range(5)]+[(s.rad[2]-TAU if s.rad[2]>math.pi else s.rad[2],.006,2.1*k),(1.05,.085,.62*k)]
        s.miss={R.randrange(s.nct) for _ in range(s.nct//7)}|set(range(int(s.nct*.70),int(s.nct*.75)))
        s.beads=[]
        for _ in range(int(26*wet)):
            a=R.uniform(-math.pi,math.pi);p=math.sqrt(R.uniform(.02,.8));r=min(.62,.11*math.exp(abs(R.gauss(0,.75))))*k**.5;x=s.fx+p*float(np.interp(a,t,s.R0))*math.cos(a);y=p*float(np.interp(a,t,s.R0))*math.sin(a)
            if all(math.hypot(x-b[0],y-b[1])>1.1*(r+b[2]) for b in s.beads):s.beads.append((x,y,r,R.uniform(.24,.48),R.uniform(.80,1.),R.uniform(0,3)))
    def _in(s,x,y):
        a,b=s.L/2,s.W/2;yb=y/(b*(1+.035*np.sin(x*.5+1)+.018*np.sin(x*1.3)));n=np.where(x<0,3.7,2.15);return np.abs(x/a)**n+np.abs(yb)**n+.05*(y/b)*(x/a)<1
    def base(s,th):return np.interp((th+math.pi)%TAU-math.pi,s.t,s.R0)
    def scal(s,th):
        """render script"""
        a=th%TAU;r=np.array(sorted(s.rad));e=np.concatenate([[r[0]-(r[1]-r[0])],r,[r[-1]+(r[-1]-r[-2])]]);i=np.clip(np.searchsorted(e,a)-1,0,len(e)-2);u=np.clip((a-e[i])/(e[i+1]-e[i]),0,1);on=ss(e[0]-.02,e[0]+.12,a)*(1-ss(e[-1]-.12,e[-1]+.02,a));return (np.sqrt(np.abs(np.sin(u*math.pi)))-.62)*.034*on,i
    def edge(s,th):
        """render script"""
        R=s.base(th);sc,_=s.scal(th);R=R*(1+sc)+.05*s.k*s.n[0](np.cos(th)*9,np.sin(th)*9,1,3)
        c,row,on=s.cten(th);u=c%1;i=np.floor(c).astype(int);R=R+on*(np.clip(1-np.abs(u-.5+.12*np.sin(i*5.1))*2.5,0,1)**1.45*np.where(np.isin(i,list(s.miss)),.02,np.where(i%2==0,.36,.25)*(1+.30*np.sin(i*7.7)))-.05)*min(1,s.k*1.3)
        for a,w,d in s.nib:dd=(th-a+math.pi)%TAU-math.pi;R=R-d*np.exp(-np.abs(dd/w)**(2.6 if w>.01 else 1.3))*(1+.35*s.n[1](th*40,0*th,1,2)*(w>.01))
        if s.broken:
            a=s.seed*2.1;pd=.17*s.L;x=np.cos(th-a);cut=np.where(x>.05,(pd+.22*s.L*.3*s.n[2](th*5,0*th,1,3))/np.maximum(x,.05),1e9);R=np.minimum(R,np.maximum(cut,.08*s.L))
        return R
    def cten(s,th):a=(th+math.pi)%TAU-math.pi;p=s.post;return (np.clip(a/p,-1,1)*.5+.5)*(s.nct-1e-6),0,1-ss(p*.93,p,np.abs(a))
    def bend(s,x,y,curl=0,lift=0,twist=0):
        """render script"""
        n=s.n;k=s.k;w=(.10*n[3](x,y,.22/k)+.035*n[4](x,y,.6/k))*k;ax=math.radians(17);c,q=math.cos(ax),math.sin(ax);u,v=x*c+y*q,-x*q+y*c
        r=np.sqrt((x/(s.L/2))**2+(y/(s.W/2))**2);w=w+.30*k*np.clip(r-.62,0,1)**2*4*np.clip(n[5](np.cos(np.arctan2(y,x))*1.1,np.sin(np.arctan2(y,x))*1.1)+.35,0,1.4)
        g=np.linspace(-s.L,s.L,4001);h=g[1]-g[0]
        def arc(f):
            cs,sn=np.cumsum(np.cos(f))*h,np.cumsum(np.sin(f))*h;m=2000;return cs-cs[m],sn-sn[m]
        b=s.W/2;f=curl*math.radians(66)*np.sign(g)*np.clip(np.abs(g)/b-.10,0,1.2)**1.25*np.where(g>0,1.,.72);C,Z=arc(f);z=np.interp(v,g,Z);sl=np.interp(v,g,f);v=np.interp(v,g,C)-w*np.sin(sl);z=z+w*np.cos(sl)
        f=lift*math.radians(58)*np.clip((g+s.L*.12)/(s.L*.62),0,1.1)**1.2;C,Z=arc(f);sl=np.interp(u,g,f);uu=np.interp(u,g,C)-z*np.sin(sl);z=np.interp(u,g,Z)+z*np.cos(sl)
        z=z+twist*1.7*k*(u/(s.L/2))*(v/(s.W/2));return uu*c-v*q,uu*q+v*c,z
    def place(s,x,y,h,**k):
        e=.02;a=np.stack(s.bend(x,y,**k),-1);b=np.stack(s.bend(x+e,y,**k),-1)-a;c=np.stack(s.bend(x,y+e,**k),-1)-a;n=np.cross(b,c);n/=np.linalg.norm(n,axis=-1,keepdims=True);return a+n*np.asarray(h)[...,None]
    def fields(s,x,y):
        th=np.arctan2(y,x-s.fx);r=np.hypot(x-s.fx,y);sc,sec=s.scal(th);p0=r/s.base(th);p=p0/(1+sc*np.clip(p0,0,1.1)**2);k=s.k;n=s.n;a=th%TAU
        th_=.20*k**.7*(1-ss(.25,1.02,p)*.74)
        ph=np.interp(p,s.q,s.N)+.55*n[1](x,y,.8/k)+.16*n[2](x,y,3.1/k)+np.sin(sec*5.3)*.5*ss(.1,.3,p)
        for dp,da,sg in s.dis:
            R=dp*float(s.base(np.array(da)));ph=ph+sg*np.arctan2(p-dp,((a-da+math.pi)%TAU-math.pi)*.8)/TAU
        back=ss(math.radians(84),math.radians(68),np.abs((th+math.pi)%TAU-math.pi))
        crest=(.5+.5*np.sin(ph*TAU));crest=crest**1.7;gone=ss(-.95,-.55,n[6](x,y,2.2/k,2));ring=crest*(1-back*ss(.04,.12,p))*ss(.02,.07,p)*(.35+.65*gone)
        gr=np.zeros_like(x);
        for q,r0 in zip(s.rad,s.r0):
            d=(a-q-.018*n[7](p*5,q*9+0*p)*p)*r;w=(.026+.026*p)*k**.6;gr=np.maximum(gr,np.exp(-(d/w)**2)*ss(r0,r0+.06,p))
        c,_,on=s.cten(th);col=np.floor(c);u=c%1;rows=(p*s.base(th))/(.20*k**.5)+.5*(col%2)+.12*np.sin(col*3.3);v=rows%1;ct=np.sqrt(np.clip(1-((u-.5)*(2.05+.95*v))**2,0,1))*(.35+.65*np.where(v<.82,v/.82,(1-v)/.18))*on*ss(.60,.80,p)*back
        gran=np.clip(n[6](x,y,5/k,2),0,1)*((1-ss(.03,.10,p))+back*(1-ss(.55,.8,p))*.8)
        skin=ss(-.10,.16,(x-s.L*.085)/(s.L*.30)+.50*n[5](x,y,.42/k,3)+.07*n[3](x,y,3.6/k,2)-.02)*(1-ss(.935,.985,p+.02*n[2](x,y,2.4/k)));skin*=ss(-1.05,-.85,n[4](x+9,y,.62/k,3))
        h=(.019*ring+.026*ct*(1-.62*skin)+.006*gran)*k**.5-.034*gr*(1-ss(.96,1.01,p)*.4)*k**.5+.028*skin*k**.5+.0045*skin*n[7](x,y,1.1/k,2)
        yr=sum(np.exp(-((p-q)/.011)**2) for q in s.years)*(1-back*.6);h=h-.004*yr

        F=s.wet*.085*k**.5*np.clip(n[0](x+3,y+5,.34/k,2)-.02,0,.8)-.012;wet=ss(-.004,.004,F-h);lv=np.logaddexp(h/.0035,F/.0035)*.0035;h=np.where(F>h-.02,lv,h)
        for bx,by,br,asp,el,ro in s.beads:
            X,Y=x-bx,y-by;q=np.nonzero(np.hypot(X,Y)<br*1.35)[0];X,Y=X[q],Y[q];X,Y=X*math.cos(ro)+Y*math.sin(ro),(-X*math.sin(ro)+Y*math.cos(ro))/el;d=np.hypot(X,Y)/br*(1+.05*np.sin(3*np.arctan2(Y,X)+ro));R_=(1+asp*asp)/(2*asp);z=(np.sqrt(np.clip(R_*R_-d*d,0,None))-(R_-asp))*br;m=d<1;hh=h[q];wt=wet[q];top=hh.min()+z if len(hh) else z;wt=np.where(m&(top>hh),1,wt);h[q]=np.where(m,np.maximum(top,hh),hh);wet[q]=wt
        blood=(1-ss(.0,.20,np.abs(p-.97)+.22*n[3](x,y,.8/k,3)))*ss(-.1,.5,np.cos(th-math.pi+.55))
        return dict(h=h,t=th_,ring=ring,skin=skin,wet=wet,blood=blood,rho=p,year=yr*(1-back),groove=gr,cten=ct)
class NT:
    def __init__(s,m):m.use_nodes=True;s.t=m.node_tree;s.t.nodes.clear();s.L=s.t.links.new
    def N(s,k,**i):
        n=s.t.nodes.new('ShaderNode'+k)
        for a,v in i.items():
            a=a.replace('_',' ');q=n.inputs[a] if not a.startswith('i') or not a[1:].isdigit() else n.inputs[int(a[1:])]
            if hasattr(v,'is_output'):s.L(v,q)
            else:q.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and q.type=='RGBA' else v
        return n
    def m(s,op,*a):n=s.N('Math',**{'i%d'%i:v for i,v in enumerate(a)});n.operation=op;return n.outputs[0]
    def at(s,k):n=s.N('Attribute');n.attribute_name=k;return n
    def r(s,v,a,b,c=0.,d=1.):n=s.N('MapRange',i0=v,i1=a,i2=b,i3=c,i4=d);n.interpolation_type='SMOOTHSTEP';return n.outputs[0]
    def noise(s,v,f,o=2,r=.5):return s.N('TexNoise',Vector=v,Scale=f,Detail=o,Roughness=r).outputs[0]
    def mix(s,f,a,b):n=s.N('Mix');n.data_type='RGBA';[s.L(x,n.inputs[i]) if hasattr(x,'is_output') else setattr(n.inputs[i],'default_value',(*x,1) if isinstance(x,tuple) else x) for i,x in ((0,f),(6,a),(7,b))];return n.outputs[2]
    def sh(s,f,a,b):return s.N('MixShader',i0=f,i1=a.outputs[0],i2=b.outputs[0])
    def out(s,x):s.L(x.outputs[0],s.N('OutputMaterial').inputs[0])
def _shadow(n,x,col):
    """render script"""
    q=n.N('LightPath').outputs;return n.sh(n.m('MAXIMUM',q['Is Shadow Ray'],q['Is Diffuse Ray']),x,n.N('BsdfTransparent',Color=col))
def _get(name,f):
    m=D.materials.get(name)
    if not m:m=D.materials.new(name);f(NT(m))
    return m
def _m_top(n):
    at=lambda k:n.at(k).outputs['Fac'];P=n.at('flat').outputs['Vector'];ring,skin,wet,blood,year,gro,cten=[at(k) for k in('ring','skin','wet','blood','year','groove','cten')]
    dry=n.m('SUBTRACT',1.,wet);fine=n.noise(P,5.5,4,.62);cloud=n.noise(P,.55,4,.6)
    bu=n.N('Bump',Strength=n.m('MULTIPLY',dry,.35),Distance=.000012,Height=n.noise(P,14.,3,.6)).outputs[0]
    horn=n.mix(n.r(cloud,.3,.7),(.88,.85,.75),(.80,.80,.76));horn=n.mix(n.m('MULTIPLY',year,.30),horn,(.62,.55,.42));horn=n.mix(n.m('MULTIPLY',gro,.18),horn,(.70,.66,.56));horn=n.mix(n.m('MULTIPLY',blood,n.r(n.noise(P,1.6,4,.65),.46,.70,.0,.34)),horn,(.50,.055,.035))
    rough=n.m('ADD',n.m('MULTIPLY',dry,n.m('ADD',.11,n.m('MULTIPLY',fine,.22))),.025);film=n.r(n.noise(P,.42,3),.28,.72,180.,520.)
    g=n.N('BsdfPrincipled',Base_Color=horn,Roughness=rough,IOR=1.5,Transmission_Weight=1.,Thin_Film_Thickness=film,Thin_Film_IOR=1.36,Normal=bu)
    d=n.N('BsdfPrincipled',Base_Color=horn,Roughness=rough,IOR=1.5,Thin_Film_Thickness=film,Thin_Film_IOR=1.36,Normal=bu);tl=n.N('BsdfTranslucent',Color=horn,Normal=bu)
    milk=n.sh(.62,d,tl);k=n.m('ADD',n.m('ADD',n.m('MULTIPLY',ring,.38),n.m('MULTIPLY',cten,.16)),n.m('ADD',n.r(cloud,.3,.75,.14,.34),n.m('MULTIPLY',year,.12)));body=n.sh(n.m('MINIMUM',k,.75),g,milk)

    v=n.N('TexVoronoi',Vector=P,Scale=16.);v2=n.N('VectorMath',i0=v.outputs['Color'],i1=(.5,.5,.5));v2.operation='SUBTRACT';v3=n.N('VectorMath',i0=v2.outputs[0]);v3.operation='SCALE';v3.inputs['Scale'].default_value=.15;v4=n.N('VectorMath',i0=v3.outputs[0],i1=bu);v4.operation='ADD';v5=n.N('VectorMath',i0=v4.outputs[0]);v5.operation='NORMALIZE'
    sil=n.N('BsdfPrincipled',Base_Color=n.mix(n.noise(P,.9,3),(.90,.92,.93),(.93,.89,.78)),Metallic=1.,Roughness=n.m('ADD',n.m('MULTIPLY',fine,.25),.20),Thin_Film_Thickness=n.r(n.noise(P,.6,3),.25,.75,240.,700.),Thin_Film_IOR=1.45,Normal=v5.outputs[0],Coat_Weight=.8,Coat_Roughness=n.m('ADD',n.m('MULTIPLY',dry,.10),.02),Coat_IOR=1.34)
    slime=n.sh(.5,n.N('BsdfPrincipled',Base_Color=(.60,.61,.55),Roughness=n.m('ADD',n.m('MULTIPLY',dry,.18),.05),Normal=bu),n.N('BsdfTranslucent',Color=(.70,.67,.56)))
    sk=n.sh(n.r(n.noise(P,1.0,5,.68),.36,.62,.25,.86),slime,sil)
    vc=n.N('TexVoronoi',Vector=n.N('Mix').outputs[0] if 0 else P,Scale=6.5);sp=n.r(n.m('ADD',vc.outputs['Distance'],n.m('MULTIPLY',n.noise(P,26.,3,.7),.22)),.17,.25,1.,0.);den=n.r(n.noise(P,.5,2),.42,.66);sp=n.m('MULTIPLY',sp,n.m('ADD',n.m('MULTIPLY',den,.8),.08))
    sk=n.sh(sp,sk,n.N('BsdfPrincipled',Base_Color=(.030,.024,.018),Roughness=.3))
    x=n.sh(n.m('MULTIPLY',skin,.94),body,sk);col=n.mix(k,(.90,.88,.80),(.58,.56,.49));col=n.mix(n.m('MULTIPLY',blood,.12),col,(.7,.2,.13));col=n.mix(skin,col,(.40,.39,.35));n.out(_shadow(n,x,col))
def _m_low(n):
    P=n.at('flat').outputs['Vector'];g=n.N('BsdfPrincipled',Base_Color=(.97,.96,.92),Roughness=.09,IOR=1.5,Transmission_Weight=1.,Thin_Film_Thickness=n.r(n.noise(P,.4,2),.3,.7,200.,460.),Thin_Film_IOR=1.36);n.out(_shadow(n,g,(.97,.96,.93)))
def _m_salt(n):n.out(_shadow(n,n.N('BsdfPrincipled',Base_Color=(.97,.97,.97),Roughness=.16,IOR=1.54,Transmission_Weight=.86),(.8,.8,.8)))
def _m_water(n):n.out(_shadow(n,n.N('BsdfPrincipled',Base_Color=(.985,.99,.985),Roughness=.012,IOR=1.333,Transmission_Weight=1.),(.95,.96,.95)))
KEYS=(('卷',dict(curl=1.)),('掀',dict(lift=1.)),('扭',dict(twist=1.)))
def _mesh(name,fm,res,salt):
    nr=max(60,int(fm.nring*5.2*res**.5));na=int((1500 if fm.k>.6 else 620)*res**.5);R=fm.R
    q=np.linspace(0,1,4000);w=np.interp(q,fm.q,fm.dq);rr=_cdf(w,nr+1)[1:]
    t=np.linspace(0,1,8000);a=t*TAU-math.pi;w=.55+1.1*fm.cten(a)[2]+sum(1.7*np.exp(-(((a-g+math.pi)%TAU-math.pi)/.014)**2) for g in fm.rad);th=_cdf(w,na+1)[:-1]*TAU-math.pi
    E=fm.edge(th);T,Rr=np.meshgrid(th,rr);r=Rr*E[None];x=np.concatenate([[fm.fx],(fm.fx+r*np.cos(T)).ravel()]);y=np.concatenate([[0.],(r*np.sin(T)).ravel()]);f=fm.fields(x,y);nt=len(x)

    lowr=np.concatenate([[1.],np.linspace(.992,.05,46)]);Tb,Rb=np.meshgrid(th,lowr);rb=Rb*E[None];xb=np.concatenate([(fm.fx+rb*np.cos(Tb)).ravel(),[fm.fx]]);yb=np.concatenate([(rb*np.sin(Tb)).ravel(),[0.]]);fb=.20*fm.k**.7*(1-ss(.25,1.02,np.hypot(xb-fm.fx,yb)/fm.base(np.arctan2(yb,xb-fm.fx)))*.74)
    X=np.concatenate([x,xb]);Y=np.concatenate([y,yb]);H=np.concatenate([f['h']+f['t'],np.zeros(len(xb))]);H[nt:]=.0;n=nt+len(xb)
    j=np.arange(na);jn=(j+1)%na;F4=[]
    for i in range(nr-1):o=1+i*na;F4.append(np.stack([o+j,o+na+j,o+na+jn,o+jn],1))
    F4=np.concatenate(F4);last=1+(nr-1)*na;low=[np.stack([last+j,nt+j,nt+jn,last+jn],1)]
    for i in range(len(lowr)-1):o=nt+i*na;low.append(np.stack([o+j,o+na+j,o+na+jn,o+jn],1))
    low=np.concatenate(low);o=nt+(len(lowr)-1)*na;tri=np.concatenate([np.stack([0*j,1+j,1+jn],1),np.stack([o+j,0*j+n-1,o+jn],1)])
    quads=np.concatenate([F4,low]);qm=np.concatenate([np.zeros(len(F4),int),np.ones(len(low),int)]);tm=np.concatenate([np.zeros(na,int),np.ones(na,int)])

    SX,SY,SO=[],[],[];sq=[]
    for _ in range(salt):
        an,p=R.uniform(0,TAU),math.sqrt(R.uniform(.03,.85));e=float(fm.base(np.array(an)));cx,cy=fm.fx+p*e*math.cos(an),p*e*math.sin(an);s=R.choice((.05,.06,.08,.10,.15,.20))*fm.k**.5;q_=Euler((R.uniform(0,6),R.uniform(0,6),R.uniform(0,6)) if s<.09 else (R.gauss(0,.12),R.gauss(0,.12),R.uniform(0,6))).to_matrix();v,fc=_cube(R);v=np.array([q_@Vector(c) for c in v])*s*np.array([1,R.uniform(.75,1.),1]);h0=float(fm.fields(np.array([cx]),np.array([cy]))['h'][0]);b=n+sum(len(z) for z in SX);SX.append(np.full(len(v),cx));SY.append(np.full(len(v),cy));v[:,2]+=h0+.2*fm.k**.7*.7+s*.42;SO.append(v);sq.append(fc+b)
    def pos(**k):
        a=fm.place(X,Y,H,**k)
        if not SX:return a
        cx,cy,o=map(np.concatenate,(SX,SY,SO));e=.05;c0=fm.place(cx,cy,0*cx,**k);u=fm.place(cx+e,cy,0*cx,**k)-c0;u/=np.linalg.norm(u,axis=1,keepdims=True);w=fm.place(cx,cy,0*cx+1,**k)-c0;v=np.cross(w,u);return np.concatenate([a,c0+u*o[:,:1]+v*o[:,1:2]+w*o[:,2:]])
    B=pos();z0=B[nt:n,2].min()-.018
    if sq:quads=np.concatenate([quads,*sq]);qm=np.concatenate([qm,np.full(len(quads)-len(qm),2)])
    me=D.meshes.new(name);me.vertices.add(len(B));me.vertices.foreach_set('co',((B-[0,0,z0])*.001).ravel());nq,ntr=len(quads),len(tri);me.loops.add(nq*4+ntr*3);me.loops.foreach_set('vertex_index',np.concatenate([quads.ravel(),tri.ravel()]).astype(np.int32));me.polygons.add(nq+ntr);me.polygons.foreach_set('loop_start',np.concatenate([np.arange(nq)*4,nq*4+np.arange(ntr)*3]).astype(np.int32));me.polygons.foreach_set('material_index',np.concatenate([qm,tm]).astype(np.int32));sm_=np.concatenate([qm,tm])!=2;me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',sm_)
    for k in('ring','skin','wet','blood','year','groove','cten'):v=np.zeros(len(B),np.float32);v[:nt]=f[k];me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
    v=np.zeros((len(B),3),np.float32);v[:n,0],v[:n,1]=X,Y;me.attributes.new('flat','FLOAT_VECTOR','POINT').data.foreach_set('vector',v.ravel())
    for k,q in(('鳞_外',_m_top),('鳞_内',_m_low),('鳞_盐',_m_salt)):me.materials.append(_get(k,q))
    o=D.objects.new(name,me);o.shape_key_add(name='平')
    for k,a in KEYS:s=o.shape_key_add(name=k);s.slider_min,s.slider_max=-1.5,1.5;s.data.foreach_set('co',((pos(**a)-[0,0,z0])*.001).ravel().astype(np.float32));s.value=0
    return o,z0
def _cube(R):
    """render script"""
    import bmesh;bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.13,segments=1,affect='EDGES');bm.verts.ensure_lookup_table();v=[tuple(p.co*(1+R.uniform(-.09,.05))) for p in bm.verts];f=[[w.index for w in p.verts] for p in bm.faces];bm.free();return v,np.array([(q+[q[0]])[:4] if len(q)==4 else q+[q[-1]] for q in f if len(q)==4])
def _root(name,at,rot):r=D.objects.new(name,None);r.empty_display_size=.004;r.location=at;r.rotation_euler=rot;bpy.context.scene.collection.objects.link(r);return r
def _seat(fm,root,o,z0,ground,curl):
    """render script"""
    na,nr=320,64;R=root.matrix_world.copy() if 0 else Euler(root.rotation_euler).to_matrix().to_4x4();R.translation=root.location;th=np.linspace(-math.pi,math.pi,na+1)[:-1];rr=np.linspace(0,1,nr+1)[1:]**.8;E=fm.edge(th);E=np.convolve(np.concatenate([E[-16:],E,E[:16]]),np.ones(33)/33,'valid');O=E+.16+.55*np.clip(fm.n[6](np.cos(th)*1.7,np.sin(th)*1.7,1,2)+.25,0,1.3)
    T,Q=np.meshgrid(th,rr);r=Q*O[None];x=fm.fx+r*np.cos(T);y=r*np.sin(T);d=r-E[None];B=fm.place(x.ravel(),y.ravel(),0*x.ravel(),curl=curl).reshape(*x.shape,3);gap=np.clip(B[...,2]-z0,0,None);hold=.42;edge=np.clip((O[None]-r)/np.maximum(O-E,.05)[None],0,1);inn=np.where(gap<hold,gap-.004,hold*np.exp(-(gap-hold)*3));ge=np.minimum(np.take_along_axis(inn,np.argmin(np.abs(d),0)[None],0)+.10,.30);h=np.where(d<0,np.maximum(inn,.004),ge*edge**1.6);h=np.maximum(h,.0)
    P=[]
    for i in range(nr):
        for j in range(na):
            w=R@Vector((x[i,j]*.001,y[i,j]*.001,0));g=ground(w.x,w.y) if ground else R.translation.z;P.append((w.x,w.y,g+float(h[i,j])*.001-(.00001 if i==nr-1 else 0)))
    c=R@Vector((fm.fx*.001,0,0));P.append((c.x,c.y,(ground(c.x,c.y) if ground else c.z)+.00002));F=[(nr*na,j,(j+1)%na) for j in range(na)]+[(i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na) for i in range(nr-1) for j in range(na)];n0=len(P)
    gz=lambda p:(ground(p[0],p[1]) if ground else R.translation.z)
    P+=[(p[0],p[1],gz(p)-.00003) for p in P[:n0]];F+=[tuple(n0+k for k in reversed(f)) for f in F]+[((nr-1)*na+j,n0+(nr-1)*na+j,n0+(nr-1)*na+(j+1)%na,(nr-1)*na+(j+1)%na) for j in range(na)]
    me=D.meshes.new('鳞_底水');me.from_pydata(P,[],F);me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(_get('鳞_水',_m_water));w=D.objects.new('鳞_底水',me);bpy.context.scene.collection.objects.link(w);w.shape_key_add(name='满');s=w.shape_key_add(name='退');s.value=0
    for i in range(n0):p=P[i];q=c.lerp(Vector(p),.86);g=gz(q);s.data[i].co=(q.x,q.y,g+(p[2]-gz(p))*.22);s.data[n0+i].co=(q.x,q.y,g-.00003)
    root['底水']=w.name
def scale(at=(0,0,0),rot=(0,0,0),curl=.22,wet=.6,lift=0.,twist=0.,seat=None,seed=5,res=1.,salt=9,L=14.5,W=12.8,broken=False,name='鱼鳞'):
    r=_root(name,at,rot);fm=Form(L,W,seed,wet,broken);o,z0=_mesh(name+'_体',fm,res,salt);bpy.context.scene.collection.objects.link(o);o.parent=r;r['体']=o.name;k=o.data.shape_keys.key_blocks;k['卷'].value,k['掀'].value,k['扭'].value=curl,lift,twist
    if seat:_seat(fm,r,o,z0,seat if callable(seat) else None,curl)
    return r
def bend(root,frame=None,curl=None,lift=None,twist=None):
    k=D.objects[root['体']].data.shape_keys.key_blocks
    for n,v in(('卷',curl),('掀',lift),('扭',twist)):
        if v is None:continue
        k[n].value=v
        if frame is not None:k[n].keyframe_insert('value',frame=frame)
def chips(at,seed=1,wet=.5,res=.5):
    R=random.Random(seed);out=[]
    for i,p in enumerate(at):L=R.uniform(2.6,4.6);out.append(scale(p,(0,0,R.uniform(0,TAU)),curl=R.uniform(.1,.7),wet=wet,seed=seed*7+i,res=res,salt=1,L=L,W=L*R.uniform(.82,.95),broken=i%3!=2,name='碎鳞%d'%i))
    return out
