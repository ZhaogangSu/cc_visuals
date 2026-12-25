"""render script"""
import bpy,sys,os,math
import numpy as np
D=bpy.data;T=sys.argv[sys.argv.index('--')+1];OUT=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
pi=math.pi;tau=2*pi;R0=9.86
HT=np.load(T+'/foil_h.npy');HN=len(HT)
def ss(a,b,x):t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def tri(x):return np.abs((x%1)-.5)*4-1
def samp(u,v):
    x=(u%1)*HN-.5;y=((1-v)%1)*HN-.5;x0=np.floor(x).astype(int);y0=np.floor(y).astype(int);fx=x-x0;fy=y-y0;a=lambda i,j:HT[(y0+j)%HN,(x0+i)%HN]
    return (a(0,0)*(1-fx)+a(1,0)*fx)*(1-fy)+(a(0,1)*(1-fx)+a(1,1)*fx)*fy
def jag(seed,x,amps=((.5,1.),(1.3,.6),(3.1,.35),(7.7,.18),(17.,.08))):
    q=np.random.default_rng(seed);return sum(a*np.sin(x*f*q.uniform(.8,1.25)+q.uniform(0,tau)) for f,a in amps)
def normals(P):
    a=np.gradient(P,axis=0);b=np.gradient(P,axis=1);n=np.cross(b,a);return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
def mesh(name,P,mat,uv=None,att=None,wrap=False,smooth=True,flip=False,cap=None):
    """render script"""
    nu,nt=P.shape[:2];i=np.arange(nu-1)[:,None];jn=nt if wrap else nt-1;j=np.arange(jn)[None];k=(j+1)%nt
    F=np.stack([i*nt+j,i*nt+k,(i+1)*nt+k,(i+1)*nt+j],-1).reshape(-1,4)
    if flip:F=F[:,::-1]
    return raw(name,P.reshape(-1,3),F,mat,None if uv is None else uv.reshape(-1,2),{k_:v.reshape(-1) for k_,v in (att or {}).items()},smooth)
QV=2.**20;QU=2.**14
qz=lambda a,k:np.float32(np.round(np.asarray(a,float)*k)/k)
def raw(name,V,F,mat,uv=None,att={},smooth=True):
    F=np.asarray(F);n=F.shape[1];me=D.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',qz(np.asarray(V)*.001,QV).ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',np.int32(F).ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,n,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),n,np.int32))
    if uv is not None:me.uv_layers.new(name='UV').data.foreach_set('uv',qz(uv[F.ravel()],QU).ravel())
    for k,v in att.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',qz(v,256.))
    me.update(calc_edges=True);me.validate();me.materials.append(mat)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    return me

def img(f,cs):i=D.images.load(T+'/'+f);i.name='薄荷糖_'+f;i.colorspace_settings.name=cs;i.pack();return i
IFN=img('foil_n.png','Non-Color');ILB=img('label.jpg','sRGB');ILR=img('label_r.jpg','Non-Color')
class M:
    def __init__(s,n):
        s.m=D.materials.new('LOOK_薄荷糖_'+n)
        if not s.m.node_tree:s.m.use_nodes=True
        s.t=s.m.node_tree;s.t.nodes.clear();s.o=s.n('OutputMaterial')
    def n(s,t,**k):
        a=s.t.nodes.new('ShaderNode'+t)
        for x,y in k.items():setattr(a,x,y)
        return a
    def put(s,sock,v):
        if hasattr(v,'node'):s.t.links.new(v,sock)
        else:sock.default_value=v
    def math(s,op,a,b=0.,c=0.,clamp=False):
        n=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):s.put(n.inputs[i],v)
        return n.outputs[0]
    def noise(s,scale,det=4,rough=.55):
        n=s.n('TexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;s.t.links.new(s.tc(),n.inputs['Vector']);return n.outputs[0]
    def tc(s):
        if not hasattr(s,'_tc'):s._tc=s.n('TexCoord')
        return s._tc.outputs['Object']
    def rng(s,x,a,b,c=0.,d=1.):
        n=s.n('MapRange',interpolation_type='SMOOTHSTEP');s.put(n.inputs[0],x)
        for i,v in enumerate((a,b,c,d)):s.put(n.inputs[i+1],v)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.n('Mix',data_type='RGBA');s.put(n.inputs[0],f);s.put(n.inputs[6],a);s.put(n.inputs[7],b);return n.outputs[2]
    def attr(s,k):return s.n('Attribute',attribute_name=k).outputs['Fac']
    def tex(s,i,out='Color'):return s.n('TexImage',image=i).outputs[out]
    def nmap(s,i,k):n=s.n('NormalMap');s.put(n.inputs['Strength'],k);s.t.links.new(s.tex(i),n.inputs['Color']);return n.outputs[0]
    def bump(s,h,dist,k=1.,nrm=None):
        n=s.n('Bump');n.inputs['Distance'].default_value=dist;s.put(n.inputs['Strength'],k);s.put(n.inputs['Height'],h)
        if nrm:s.t.links.new(nrm,n.inputs['Normal'])
        return n.outputs[0]
    def bsdf(s,**k):
        n=s.n('BsdfPrincipled')
        for a,v in k.items():s.put(n.inputs[a.replace('_',' ')],v)
        return n
    def mixs(s,f,a,b):n=s.n('MixShader');s.put(n.inputs[0],f);s.t.links.new(a,n.inputs[1]);s.t.links.new(b,n.inputs[2]);return n.outputs[0]
    def done(s,x):s.t.links.new(x,s.o.inputs['Surface']);return s.m
def m_foil():
    a=M('锡纸');n2=a.noise(230,6,.65);n3=a.noise(1500,3)
    foil=a.bsdf(Base_Color=a.mix(a.rng(n2,.5,.72),(.925,.928,.93,1),(.80,.79,.77,1)),Metallic=1.,Roughness=a.math('ADD',a.rng(n2,.36,.70,.10,.33),a.math('MULTIPLY',n3,.05)),Normal=a.nmap(IFN,a.attr('皱')))
    fib=a.noise(5200,4,.7);nn=a.bump(fib,.00003,.8,a.nmap(IFN,.6))
    p=a.bsdf(Base_Color=a.mix(a.rng(a.noise(420,5),.42,.75),(.86,.85,.81,1),(.70,.67,.60,1)),Roughness=.62,Specular_IOR_Level=.35,Normal=nn);tr=a.n('BsdfTranslucent');tr.inputs[0].default_value=(.8,.77,.70,1);p2=a.mixs(.16,p.outputs[0],tr.outputs[0])
    edge=a.math('LESS_THAN',a.attr('撕'),a.math('MULTIPLY',a.rng(a.noise(1700,5,.7),.36,.68),.55));back=a.n('NewGeometry').outputs['Backfacing']
    return a.done(a.mixs(a.math('MAXIMUM',back,edge),foil.outputs[0],p2))
def m_label():
    a=M('标签');torn=a.rng(a.math('SUBTRACT',a.attr('撕'),a.math('MULTIPLY',a.rng(a.noise(1100,6,.75),.32,.70),1.25)),.10,-.06);back=a.n('NewGeometry').outputs['Backfacing'];w=a.math('MAXIMUM',torn,back)
    pulp=a.mix(a.rng(a.noise(2600,5,.7),.35,.7),(.90,.885,.84,1),(.77,.745,.68,1));fib=a.noise(4200,5,.75)
    nn=a.bump(fib,.000045,a.math('ADD',.35,a.math('MULTIPLY',w,.65)),a.nmap(IFN,.40))
    return a.done(a.bsdf(Base_Color=a.mix(w,a.tex(ILB),pulp),Roughness=a.math('MAXIMUM',a.math('MULTIPLY',w,.92),a.tex(ILR)),Specular_IOR_Level=.4,Normal=nn).outputs[0])
def m_candy():
    a=M('糖片');g=a.noise(7500,3,.6);g2=a.noise(2100,5,.65);g3=a.noise(330,4,.6);ch=a.attr('崩');pw=a.rng(a.math('ADD',g3,a.math('MULTIPLY',g2,.5)),.68,.90)
    h=a.math('ADD',a.math('MULTIPLY',g,.45),a.math('MULTIPLY',g2,a.math('ADD',.55,a.math('MULTIPLY',ch,2.2))))
    return a.done(a.bsdf(Base_Color=a.mix(pw,(.905,.90,.875,1),(.955,.955,.945,1)),Roughness=a.math('ADD',.46,a.math('MULTIPLY',pw,.40)),Specular_IOR_Level=.42,Subsurface_Weight=.55,Subsurface_Radius=(1.,.86,.72),Subsurface_Scale=.0009,Normal=a.bump(h,.00006,.75)).outputs[0])
def m_fib():a=M('纸毛');return a.done(a.bsdf(Base_Color=(.90,.885,.84,1),Roughness=.9,Subsurface_Weight=.0).outputs[0])
def m_back():
    a=M('衬纸');nn=a.bump(a.noise(5200,4,.7),.00003,.8,a.nmap(IFN,.55));p=a.bsdf(Base_Color=a.mix(a.rng(a.noise(420,5),.42,.75),(.86,.85,.81,1),(.66,.62,.54,1)),Roughness=.6,Specular_IOR_Level=.4,Normal=nn);tr=a.n('BsdfTranslucent');tr.inputs[0].default_value=(.8,.77,.70,1);return a.done(a.mixs(.16,p.outputs[0],tr.outputs[0]))
MF,ML,MC,MP,MB=m_foil(),m_label(),m_candy(),m_fib(),m_back()
def thick(o,mm):
    o.data.materials.append(MB);m=o.modifiers.new('厚度','SOLIDIFY');m.thickness=mm*.001;m.offset=-1;m.material_offset=1;m.material_offset_rim=1;return o

XF=23.1;TH=4.2;TG=math.radians(50);GM=math.radians(76);XG=XF+2.0;NK=np.array([34.2,-2.8,-3.3])
def ringdip(x,a):d=(XF-x)/TH;return -a*np.exp(-((d-np.round(d))/.13)**2)
def head(q):
    nt=int(480*q);nb=int(90*q);ng=int(105*q);t=np.linspace(0,1,nt)
    x=np.r_[np.linspace(9.5,XG,nb),np.full(ng,XG)];p=np.r_[np.zeros(nb),np.linspace(0,1,ng+1)[1:]]
    s=np.r_[np.linspace(9.5,XG,nb),XG+13.2*p[nb:]];nu=len(s);X,Tt=np.meshgrid(x,t,indexing='ij');P=np.repeat(p[:,None],nt,1);S=np.repeat(s[:,None],nt,1)
    gap=np.sqrt(np.clip((s-17.0)/5.4,0,1))*GM;en=ss(17.0,18.5,s);e1=gap+en*jag(1,s)*.055;e2=gap+en*jag(2,s+40)*.055;e1,e2=np.maximum(e1,0),np.maximum(e2,0)
    TT=TG+e1[:,None]+Tt*(tau-e1-e2)[:,None];de=np.minimum(Tt,1-Tt)*(tau-e1-e2)[:,None]*9.7;de=np.where(S<17.0,9,de)
    r=9.66+ringdip(X,.10)*(X<XF-1);w=ss(0,1,P)**1.45;tw=2.1*ss(.30,1.,P);ph=TG+Tt*tau
    env=ss(.04,.45,P)*(1-.55*ss(.55,1.,P));pl=(tri(Tt*9+.35*np.sin(Tt*23+1))+.45*tri(Tt*23+.2+.3*np.sin(Tt*31)))*env*.95
    Y1=r*np.cos(TT);Z1=r*np.sin(TT);rn=1.30+pl
    A1=np.stack([X,(r+pl)*np.cos(TT),(r+pl)*np.sin(TT)],-1);A2=np.stack([X*0,NK[1]+rn*np.cos(ph+tw),NK[2]+rn*np.sin(ph+tw)],-1);W=w[...,None];Q=A1*(1-W)+A2*W;Q[...,0]=X+(NK[0]-XG)*P
    N=normals(Q);cu=.12*np.exp(-de/.75)*ss(18.,20.5,S)*(1-ss(.35,.8,P))*(.65+.35*np.sin(S*1.9+Tt*3));am=.58+.60*ss(17.5,26,S)
    Q=Q+N*(samp(S/60,TT/tau)*am+cu)[...,None]
    uv=np.stack([S/60,TT/tau],-1);return Q,uv,{'撕':de,'皱':.55+.35*ss(17,27,S)},(Q[-1],TT[-1],s[-1],t)
def SS_(q):nb=int(90*q);ng=int(105*q);return np.r_[np.linspace(9.5,XG,nb),XG+13.2*np.linspace(0,1,ng+1)[1:]]
def cuff(q,Q,S_):
    """render script"""
    N=normals(Q);N=N*(1 if (N[3]*Q[3]*(0,1,1)).sum()>0 else -1);k=(S_>17.0)&(S_<XG+4.6);A=[]
    for e,i in((0,1),(-1,-2)):
        p=Q[k,e];d=Q[k,e]-Q[k,i];d/=np.linalg.norm(d,axis=1,keepdims=True);A.append((p,d,N[k,e]))
    P,Dv,Nn=[np.concatenate([a[::-1],b]) for a,b in zip(*A)];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=int(560*q);u=np.linspace(0,l[-1],n);R_=lambda a:np.stack([np.interp(u,l,a[:,c]) for c in range(3)],-1);P=R_(P);Dv=R_(Dv);Nn=R_(Nn)
    w_=max(int(17*q),2);kr=np.exp(-(np.arange(-3*w_,3*w_+1)/w_)**2/2);kr/=kr.sum();sm=lambda a:np.stack([np.convolve(np.pad(a[:,c],3*w_,'edge'),kr,'valid') for c in range(3)],-1);un=lambda a:a/np.linalg.norm(a,axis=1,keepdims=True)
    Nn=un(sm(Nn));Dv=sm(Dv);Dv=un(Dv-(Dv*Nn).sum(1,keepdims=True)*Nn);g=np.random.default_rng(12);tk=np.cumsum(g.uniform(.35,2.1,200));tk=np.r_[0,tk[tk<l[-1]],l[-1]];W=1.9+.35*jag(31,u,((.45,1.),(1.1,.5)))+np.interp(u,tk,g.uniform(-.75,1.35,len(tk)))
    c=np.sort(g.uniform(0,l[-1],15));W=W*(1-.72*np.exp(-np.min(np.abs(u[:,None]-c)/g.uniform(.10,.45,15),axis=1)))+.10*jag(33,u,((5.,1.),(13.,.7),(29.,.4)))
    W=np.clip(W,.25,4.2)*ss(0,2.2,u)*ss(l[-1],l[-1]-2.2,u);am=np.radians(np.clip(98+30*jag(35,u,((.22,1.),(.6,.5))),45,172));nv=max(int(30*q),6);v=np.linspace(0,1,nv);al=am[None]*ss(0,.8,v)[:,None];dv=np.r_[0,np.full(nv-1,1/(nv-1))][:,None]
    X=P[None]+(np.cumsum(np.cos(al)*dv,0)*W)[...,None]*Dv+(np.cumsum(np.sin(al)*dv,0)*W)[...,None]*Nn;uv=np.stack([np.broadcast_to(u/60,al.shape)+.4,(v[:,None]*W)/60+.2],-1);X=X+normals(X)*(samp(uv[...,0],uv[...,1])*1.15*ss(0,.25,v)[:,None])[...,None]
    return X,uv,{'撕':(1-v)[:,None]*W,'皱':np.full(al.shape,.9)},Nn
def curve(u):return np.stack([21.*u,4.2*u+.7*np.sin(u*3.2),12.5*u**1.25-.9*np.sin(u*pi)],-1)
def tail(q,end):
    E,TTe,s0,t=end;nu=int(165*q);nt=len(t);u=np.linspace(0,1,nu);U,Tt=np.meshgrid(u,t,indexing='ij');L=25.
    c=NK+curve(u)
    ip=lambda k,v:np.interp(U,k,v)
    A=ip([0,.08,.52,.68,.86,1],[1.30,1.12,1.18,2.1,3.7,4.3]);B=ip([0,.08,.52,.68,.86,1],[1.30,1.12,1.14,1.25,1.05,.9])
    tw=TG+2.1+8.6*ss(0,.64,U)+.4*U;pl=(tri(Tt*9+.35*np.sin(Tt*23+1))+.45*(1-.85*ss(.5,.82,U))*tri(Tt*23+.2+.3*np.sin(Tt*31)))*ip([0,.5,.78,1],[.43,.43,.55,.34])
    a=(A+pl)*np.cos(Tt*tau);b=(B+pl)*np.sin(Tt*tau)+ss(.58,.95,U)*(.75*np.sin(a*.75+U*4.5)+.35*np.sin(a*1.9-U*7))
    jx=ss(.68,1.,U)*(jag(7,Tt*46)*.75-1.6*np.cos(Tt*tau)*.5);Q=np.stack([c[:,None,0]+jx,c[:,None,1]+a*np.cos(tw)-b*np.sin(tw),c[:,None,2]+a*np.sin(tw)+b*np.cos(tw)],-1)
    N=normals(Q);S=s0+U*L;Q=Q+N*(samp(S/60,TTe[None]/tau)*(1.18+1.3*ss(.55,.85,U)))[...,None]
    Q+=(E-Q[0])[None]*(1-ss(0,.10,U))[...,None]
    d=(1-U)*L;uv=np.stack([S/60,np.broadcast_to(TTe/tau,S.shape)],-1);return Q,uv,{'撕':d,'皱':np.full(S.shape,.9)},(U,Tt,a)
def butt(q):
    nt=int(300*q);pr=np.array([(-16,9.60),(-21.9,9.60),(-22.6,9.45),(-23.05,9.05),(-23.28,8.3),(-23.34,0.05)]);l=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))];s=np.r_[np.linspace(0,6,max(int(18*q),6)),np.linspace(6,l[-1],int(70*q))[1:]]
    x=np.interp(s,l,pr[:,0]);r=np.interp(s,l,pr[:,1]);th=np.linspace(0,tau,nt+1);S,TT=np.meshgrid(s,th,indexing='ij');X=x[:,None]+0*TT;Rr=r[:,None]+ringdip(X,.09)*(S<6)
    k=(TT/tau*11+.19*(9.6-Rr)+.10*np.sin(TT*3))%1;f=ss(9.2,8.0,Rr)*ss(.2,1.6,Rr);X=X-(.42*(k-.5)*ss(0,.06,k)*ss(1,.94,k)+.12*tri(TT/tau*29))*f-.35*ss(2.2,.3,Rr)*np.cos(TT*2)*0
    Q=np.stack([X,Rr*np.cos(TT),Rr*np.sin(TT)],-1);N=normals(Q);N=np.where((Rr<.3)[...,None],(-1.,0,0),N);sg=np.sign((N[2]*Q[2]*(0,1,1)).sum())
    h=samp(S/60+.37,TT/tau);h=np.where(Rr<9,h*ss(0,2,Rr),h);Q=Q+N*(1 if sg>0 else -1)*(h*(.30+.35*f))[...,None];return Q,np.stack([S/60+.37,TT/tau],-1),{'撕':0*S+9,'皱':0*S+.7}
def label(q):
    nt=int(400*q);nu=int(170*q);th=np.linspace(0,tau,nt+1);w=th*9.8;per=lambda f:f(th)
    xe=14.9+1.5*np.sin(th-2.2)+.55*np.sin(2*th+1)+.35*np.sin(5*th+.4)+.22*np.sin(11*th+2)+.15*np.sin(23*th)+.09*np.sin(47*th+1)+.05*np.sin(97*th+3)
    sv=1-(1-np.linspace(0,1,nu))**1.25;x0=-22.15+.10*np.sin(2*th+.5)+.03*np.sin(9*th);X=x0+sv[:,None]*(xe-x0);TT=np.broadcast_to(th,X.shape);d=xe-X
    st=((TT-math.radians(205))%tau)/tau;lift=(.55*np.exp(-d/1.1)+.22*np.exp(-d/4.))*np.clip(.55+.6*np.sin(3*TT+1)+.35*np.sin(7*TT),0.05,1.4)*(1-.92*np.exp(-((TT-1.5*pi)/.55)**2))
    r=9.80+.5*ringdip(X,.12)+.09*ss(.0,.004,st)*ss(.16,.0,st)+lift-.12*ss(-21.4,-22.2,X);Q=np.stack([X,r*np.cos(TT),r*np.sin(TT)],-1);N=Q*(0,1,1)/r[...,None]
    Q=Q+N*(samp(X/60+.11,TT/tau)*.52)[...,None];return Q,np.stack([(24-X)/48,TT/tau+.125],-1),{'撕':d}
def mint(nt,k,seed,chips=()):
    """render script"""
    q=np.random.default_rng(seed);h=TH/2;ro=1.15;m=5*k
    fr=np.linspace(.02,9.42-ro,m,endpoint=False);fh=h-.30*ss(7.0,6.0,fr)+.10*np.exp(-((fr-7.45)/.45)**2);a=np.linspace(0,pi/2,k)
    side=[(x,r) for x,r in zip(fh,fr)]+[(h-ro+ro*math.cos(t),9.42-ro+ro*math.sin(t)) for t in a]+[(.32,9.44),(.20,9.52)];o=side+[(-x,r) for x,r in side[::-1]]
    o=np.array(o);th=np.arange(nt)/nt*tau;X=np.repeat(o[:,:1],nt,1);Rr=np.repeat(o[:,1:],nt,1);P=np.stack([X,Rr*np.cos(th),Rr*np.sin(th)],-1);ch=np.zeros(X.shape)
    n3=lambda P,s,f:sum(np.sin(P@(q.normal(0,1,3)*f*g)+q.uniform(0,tau))/g**.8 for g in(1,1.7,2.9,4.7,7.9) for _ in(0,1))/3.2*s
    for c,n,dp,am in chips:
        n=np.array(n,float);n/=np.linalg.norm(n);d0=(P-np.array(c))@n;Pp=P-d0[...,None]*n;dd=d0+dp+n3(Pp,am,.9)+n3(Pp,am*.30,3.)
        near=np.linalg.norm(P-np.array(c),axis=-1)<8;m=(dd>0)&near;P=P-n*(dd*m)[...,None];ch=np.maximum(ch,ss(0,.12,dd)*m)
    P=P+(n3(P,.022,1.4)+n3(P,.016,5.))[...,None]*np.array([1,0,0])
    for _ in range(26):
        t=q.uniform(0,tau);rr=9*math.sqrt(q.random());c=np.array([rr*math.cos(t),rr*math.sin(t)]);w=q.uniform(.12,.42);g=np.exp(-(np.linalg.norm(P[...,1:]-c,axis=-1)/w)**2)*(P[...,0]>.5);P[...,0]-=g*w*.55;ch=np.maximum(ch,g*.8)
    return P,ch
def rimchip(ang,dep,side=1,am=.16,tilt=.75):y,z=math.cos(ang),math.sin(ang);return ((side*TH/2,9.5*y,9.5*z),(side*tilt,y,z),dep,am)
def rot(P,ax,ang):from_=np.array(P);c,s=math.cos(ang),math.sin(ang);i,j=[(1,2),(2,0),(0,1)][ax];Q=from_.copy();Q[...,i]=c*from_[...,i]-s*from_[...,j];Q[...,j]=s*from_[...,i]+c*from_[...,j];return Q
def grain(q,n,r):
    base=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float);F0=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
    V=base[None]*q.uniform(.55,1.25,(n,6,1))*r[:,None,None];A=np.linalg.qr(q.normal(size=(n,3,3)))[0];V=np.einsum('nij,nkj->nki',A,V);return V,F0
def build(cname,suf,q):
    C=D.collections.new(cname);bpy.context.scene.collection.children.link(C);root=D.objects.new(cname+'_ROOT',None);root.empty_display_size=.02;C.objects.link(root);UP=np.array([0,0,R0])
    def ob(n,me,org=(0,0,0)):
        o=D.objects.new('mints_'+n+suf,me);me.name=o.name;C.objects.link(o);o.parent=root;org=np.array(org,float)
        v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=qz(v.reshape(-1,3)-org*.001,QV);me.vertices.foreach_set('co',v.ravel());o.location=(org+UP)*.001;me.update();return o
    Q,uv,at,end=head(q);nm=normals(Q);fl=(nm[3]*Q[3]*(0,1,1)).sum()<0;Xc,uc,ac,Nc=cuff(q,Q,SS_(q));nc=normals(Xc);f2=(nc[1]*Nc).sum()<0
    def gridF(P,fl,o0):nu,nt=P.shape[:2];i=np.arange(nu-1)[:,None];j=np.arange(nt-1)[None];F=np.stack([i*nt+j,i*nt+j+1,(i+1)*nt+j+1,(i+1)*nt+j],-1).reshape(-1,4)+o0;return F[:,::-1] if fl else F
    H_=ob('锡纸口',raw('a',np.r_[Q.reshape(-1,3),Xc.reshape(-1,3)],np.r_[gridF(Q,fl,0),gridF(Xc,f2,Q.size//3)],MF,np.r_[uv.reshape(-1,2),uc.reshape(-1,2)],{k_:np.r_[at[k_].ravel(),ac[k_].ravel()] for k_ in at}))
    Q2,uv,at,(U,Tt,a)=tail(q,end);o=ob('尾巴',mesh('a',Q2,MF,uv,at,flip=fl),NK);o_t=o;nv=U.size

    B0=np.empty(nv*3,np.float32);o.data.vertices.foreach_get('co',B0);B0=B0.reshape(-1,3);o.shape_key_add(name='Basis');g=(U**1.7).ravel();cv=curve(U).reshape(-1,3)*.001
    ang=.6*g;dy=B0[:,1]-cv[:,1];dz=B0[:,2]-cv[:,2];ab=(a/4.5).ravel()
    for n,dl in(('上下',np.stack([-.0006*g,0*g,.003*g],-1)),('左右',np.stack([-.0006*g,.003*g,0*g],-1)),('拧',np.stack([0*g,dy*(np.cos(ang)-1)-dz*np.sin(ang),dy*np.sin(ang)+dz*(np.cos(ang)-1)],-1)),('角',np.stack([-.0003*g,0*g,.0016*g*np.clip(ab,0,1)**2],-1))):
        k=o.shape_key_add(name=n);k.data.foreach_set('co',qz(B0+dl,QV).ravel());k.slider_min=-2;k.slider_max=2;k.value=0
    Q,uv,at=butt(q);nm=normals(Q);ob('锡纸底',mesh('a',Q,MF,uv,at,flip=(nm[2]*Q[2]*(0,1,1)).sum()<0))
    Q,uv,at=label(q);nm=normals(Q);LQ=Q;L_=ob('标签',mesh('a',Q,ML,uv,at,flip=(nm[2]*Q[2]*(0,1,1)).sum()<0))
    if q==1:thick(H_,.055);thick(o_t,.055);thick(L_,.10)

    chips={0:[rimchip(math.radians(56),2.1,am=.34,tilt=.42),rimchip(math.radians(8),.70,am=.10),rimchip(math.radians(128),.50,-1,am=.1),rimchip(math.radians(105),.45,am=.10,tilt=1.6)],1:[rimchip(math.radians(48),.7)],2:[rimchip(math.radians(75),.5)]}
    TL=lambda P:rot(rot(P,2,math.radians(6.5)),1,math.radians(-3.5))
    n=lambda v:max(int(v*q),40)
    for i in range(3):
        P,ch=mint(n((520,240,120)[i]),(13,5,3)[i] if q==1 else 3,21+i,chips[i] if q==1 else chips[i][:1]);P=rot(P,0,(0,.4,1.1)[i]*0)
        if i==0:P=TL(P)
        x=XF-TH/2-TH*i+(1.15 if i==0 else 0);P2=P+(x,(.05,-.04,.03)[i],(-.02,.03,-.05)[i]);g_=np.zeros(3);ob('糖_%d'%(i+1),mesh('a',P2,MC,None,{'崩':ch},wrap=True,flip=True),(x,0,0))
    P,ch=mint(n(72),2,31);V=[];F=[];nu,nt=P.shape[:2];i=np.arange(nu-1)[:,None];j=np.arange(nt)[None];k=(j+1)%nt;f=np.stack([i*nt+j,(i+1)*nt+j,(i+1)*nt+k,i*nt+k],-1).reshape(-1,4)
    for m in range(3,11):V.append(P.reshape(-1,3)+(XF-TH/2-TH*m,0,0));F.append(f+len(F)*nu*nt)
    ob('糖_后',raw('a',np.concatenate(V),np.concatenate(F),MC,att={'崩':np.zeros(8*nu*nt)}))
    if q==1:
        r=np.random.default_rng(77);nt=LQ.shape[1];V=[];F=[];ns=5
        for _ in range(520):
            j=r.integers(nt);p0=LQ[-1,j]-(r.uniform(0,.25),0,0);rad=p0*(0,1,1);rad/=np.linalg.norm(rad);tg=np.cross((1,0,0),rad);L=.07+.42*r.random()**2.4;d=np.array([1.,0,0])*r.uniform(.3,1)+rad*r.uniform(-.1,.4)+tg*r.normal(0,.45);d/=np.linalg.norm(d);cu=r.normal(0,.5,3);w=np.linspace(0,1,ns)[:,None];c=p0+d*L*w+cu*L*w*w;wd=.011*r.uniform(.6,1.5)*(1-.6*w)
            a_=np.cross(d,(.3,.5,.8));a_/=np.linalg.norm(a_);b_=np.cross(d,a_);ring=np.stack([c+wd*(a_*math.cos(z)+b_*math.sin(z)) for z in(0,tau/3,2*tau/3)],1).reshape(-1,3);o0=len(V)*ns*3
            i=np.arange(ns-1)[:,None]*3;jj=np.arange(3)[None];F.append(np.stack([i+jj,i+(jj+1)%3,i+3+(jj+1)%3,i+3+jj],-1).reshape(-1,4)+o0);V.append(ring)
        ob('纸毛',raw('a',np.concatenate(V),np.concatenate(F),MP))

        n=520;th=np.radians(r.normal(242,42,n));rr=9.2-np.abs(r.normal(0,1.1,n));x=XG+.6+np.abs(r.normal(0,.6,n));P=np.stack([x,rr*np.cos(th),rr*np.sin(th)],-1);sz=.035+.23*r.random(n)**4;n2=220;t2=r.uniform(0,tau,n2);r2=r.uniform(5,8.4,n2);P=np.r_[P,TL(np.stack([np.where(r2<6.6,TH/2-.24,TH/2+.10),r2*np.cos(t2),r2*np.sin(t2)],-1))+(XF-TH/2+1.15,0,0)];sz=np.r_[sz,.02+.07*r.random(n2)**2];V,F0=grain(r,len(P),sz)
        ob('糖粉',raw('a',(V+P[:,None]).reshape(-1,3),(F0[None]+np.arange(len(P))[:,None,None]*6).reshape(-1,3),MC,att={'崩':np.ones(len(P)*6)},smooth=False))
    return C
A=build('HERO_mints','',1.);B=build('HERO_mints_LOD','_LOD',.16)
C1=D.collections.new('HERO_mint_单颗');bpy.context.scene.collection.children.link(C1)
P,ch=mint(420,10,51,[rimchip(.9,.55)]);P=np.stack([P[...,1],P[...,2],P[...,0]+TH/2+.1],-1);o=D.objects.new('mint_单颗',mesh('mint_单颗',P,MC,None,{'崩':ch},wrap=True,flip=True));C1.objects.link(o)
from mathutils import Vector
bpy.context.view_layer.update()
for c in(A,B,C1):
    bb=[o.matrix_world@Vector(v) for o in c.objects if o.type=='MESH' for v in o.bound_box];print('@@',c.name,'点',sum(len(o.data.vertices) for o in c.objects if o.type=='MESH'),'毫米',[(round(min(b[i] for b in bb)*1000,2),round(max(b[i] for b in bb)*1000,2)) for i in range(3)],[(o.name,len(o.data.vertices)) for o in c.objects if o.type=='MESH'])

import bmesh
for n in('mints_糖_1','mints_糖_后','mint_单颗'):b=bmesh.new();b.from_mesh(D.objects[n].data);print('@@ 体积',n,round(b.calc_volume(signed=True)*1e9,1));b.free()
for lc in bpy.context.view_layer.layer_collection.children:lc.exclude=lc.name!='HERO_mints'
S=bpy.context.scene;S.unit_settings.length_unit='MILLIMETERS'
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);print('@@ 存好',os.path.getsize(OUT)/1e6,'MB')
