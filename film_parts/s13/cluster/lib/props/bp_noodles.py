"""render script"""
import bpy,os,math,random,numpy as np
from mathutils import Vector,Matrix
D=bpy.data; TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex',''); pi=math.pi; mm=.001

def _link(o,par=None):
    bpy.context.scene.collection.objects.link(o)
    if par: o.parent=par
    return o
def _empty(n,loc=(0,0,0),rz=0,par=None):
    e=D.objects.new(n,None); e.empty_display_size=.03; e.location=loc; e.rotation_euler=(0,0,rz); return _link(e,par)
def _mesh(name,V,F,mats,par=None,uv=None,mi=None,smooth=True,attr=None):
    """render script"""
    me=D.meshes.new(name); V=np.asarray(V,float)
    if isinstance(F,np.ndarray): F=[tuple(f) if f[3]!=f[2] else tuple(f[:3]) for f in F.tolist()]
    me.from_pydata(V.tolist(),[],F)
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth))
    if uv is not None:
        l=np.zeros(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',l); u=np.asarray(uv,np.float32)
        me.uv_layers.new(name='UV').data.foreach_set('uv',(u[l] if len(u)==len(V) else u).ravel())
    for k,a in (attr or {}).items():
        a=np.asarray(a,np.float32)
        if a.ndim==2: me.attributes.new(k,'FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[a,np.ones(len(a))].astype(np.float32).ravel())
        else: me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',a)
    me.update(); return _link(D.objects.new(name,me),par)
def _grid(nu,nv,cu=False,cv=False,b=0):
    """render script"""
    i,j=np.meshgrid(np.arange(nu if cu else nu-1),np.arange(nv if cv else nv-1),indexing='ij'); i=i.ravel(); j=j.ravel(); I=(i+1)%nu; J=(j+1)%nv
    return np.c_[i*nv+j,I*nv+j,I*nv+J,i*nv+J]+b
def _key(o,name,V):
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    k=o.shape_key_add(name=name); k.data.foreach_set('co',np.asarray(V,np.float32).ravel()); k.value=0; return k
def _lathe(name,P,m,par=None,n=64,fn=None,**k):
    """render script"""
    P=np.asarray(P,float); a=np.arange(n)*2*pi/n; R=np.repeat(P[None,:,0],n,0)
    if fn: R=R+np.array([[fn(x,j) for j in range(len(P))] for x in a])
    V=np.stack([R*np.cos(a)[:,None],R*np.sin(a)[:,None],np.repeat(P[None,:,1],n,0)],-1).reshape(-1,3); return _mesh(name,V,_grid(n,len(P),True),m,par,**k)
def _sweep(P,r,ns=14):
    """render script"""
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12; u=np.cross(T[0],(0,0,1.)) if abs(T[0][2])<.9 else np.cross(T[0],(1.,0,0)); u/=np.linalg.norm(u); a=np.arange(ns)*2*pi/ns; r=np.broadcast_to(r,(len(P),)); out=[]
    for i in range(len(P)): u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u); w=np.cross(T[i],u); out.append(P[i]+r[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    return np.concatenate(out)
def _cr(P,n):
    """render script"""
    P=np.asarray(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); t=np.linspace(0,1,24)[:,None]; o=[]
    for i in range(1,len(Q)-2): a,b,c,d=Q[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    o=np.concatenate(o); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]; x=np.linspace(0,s[-1],n); return np.c_[[np.interp(x,s,o[:,k]) for k in range(3)]].T
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def _wob(seed,n=9,f=(1,5)):
    """render script"""
    r=np.random.RandomState(seed); k=r.uniform(*f,n)*2*pi; a=r.uniform(0,2*pi,n); p=r.uniform(0,2*pi,n); return lambda x,y:sum(np.sin(k[i]*(np.cos(a[i])*x+np.sin(a[i])*y)+p[i]) for i in range(n))/math.sqrt(n)

class _M:
    """render script"""
    def __init__(s,name,col=(.5,.5,.5),rough=.5,**k):
        s.new=name not in D.materials; s.m=D.materials.get(name) or D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree
        if s.new:
            s.p=s.t.nodes['Principled BSDF']; s.out=s.t.nodes['Material Output']; s.set(Base_Color=(*col,1),Roughness=rough,**k)
    def set(s,**k):
        for a,v in k.items():
            a=a.replace('_',' ')
            if hasattr(v,'links'): s.t.links.new(v,s.p.inputs[a])
            else: s.p.inputs[a].default_value=v
    def n(s,t,o=0,**k):
        """render script"""
        x=s.t.nodes.new('ShaderNode'+t); ins=k.pop('i',{})
        for a,v in k.items(): setattr(x,a,v)
        for a,v in ins.items():
            if hasattr(v,'links'): s.t.links.new(v,x.inputs[a])
            else: x.inputs[a].default_value=v
        return x.outputs[o] if o is not None else x
    def obj(s): return s.n('TexCoord','Object')
    def noise(s,sc,det=4,ro=.6,vec=None,dist=0): return s.n('TexNoise',0,i={'Scale':sc,'Detail':det,'Roughness':ro,'Distortion':dist,'Vector':vec or s.obj()})
    def rng(s,x,a,b,c=0,d=1): return s.n('MapRange',0,interpolation_type='SMOOTHSTEP',i={0:x,1:a,2:b,3:c,4:d})
    def mth(s,op,a,b=0,c=0): return s.n('Math',0,operation=op,i={0:a,1:b,2:c})
    def mix(s,f,a,b,mode='MIX'):
        c=lambda v:v if hasattr(v,'links') else (*v,1); return s.n('Mix',2,data_type='RGBA',blend_type=mode,i={0:f,6:c(a),7:c(b)})
    def bump(s,h,d,st=1.): s.set(Normal=s.n('Bump',0,i={'Height':h,'Distance':d,'Strength':st}))
    def tex(s,p,ext='REPEAT'): i=D.images.load(TX+p,check_existing=True); return s.n('TexImage',0,image=i,extension=ext)
    def at(s,n,o='Fac'): return s.n('Attribute',o,attribute_name=n)
def _thin(name,tint=(.97,.99,.98),rough=.02,ior=1.5,smear=0.):
    """render script"""
    q=_M(name)
    if q.new:
        fr=q.n('Fresnel',0,i={'IOR':ior}); tr=q.n('BsdfTransparent',0,i={0:(*tint,1)}); r=rough
        if smear: r=q.rng(q.noise(38,5,.65,dist=1.2),.45,.7,rough,rough+smear)
        gl=q.n('BsdfAnisotropic',0,i={'Color':(1,1,1,1),'Roughness':r}); f=fr
        if smear: f=q.mth('ADD',fr,q.rng(q.noise(38,5,.65,dist=1.2),.5,.75,0,.05))
        q.t.links.new(q.n('MixShader',0,i={0:f,1:tr,2:gl}),q.out.inputs[0])
    return q.m
def _paint():
    q=_M('bpn_烤漆',(.30,.36,.33),.38)
    if q.new:
        ob=q.obj(); big=q.noise(14,5,.6,ob); sp=q.noise(190,3,.55,ob); edge=q.n('NewGeometry','Pointiness'); chip=q.rng(q.mth('ADD',q.mth('MULTIPLY',edge,2.2),q.mth('MULTIPLY',q.noise(75,5,.65,ob),.62)),1.545,1.58)
        base=q.mix(q.rng(big,.35,.7),(.235,.30,.275),(.36,.41,.365)); base=q.mix(q.rng(q.noise(260,2,.5,ob),.70,.74,0,.8),base,(.10,.07,.05)); q.set(Base_Color=q.mix(chip,base,(.17,.12,.095)),Metallic=q.mth('MULTIPLY',chip,.6),Roughness=q.mth('ADD',q.rng(big,.3,.75,.26,.55),q.mth('MULTIPLY',chip,.2)))
        q.bump(q.mth('SUBTRACT',q.mth('MULTIPLY',sp,.25),chip),.00022)
    return q.m
def _chrome():
    q=_M('bpn_镀镍',(.62,.60,.56),.22,Metallic=1.)
    if q.new: n=q.noise(60,6,.7); p=q.rng(q.noise(420,3,.6),.62,.70); q.set(Base_Color=q.mix(p,q.mix(q.rng(n,.4,.7),(.66,.64,.60),(.42,.38,.31)),(.12,.085,.055)),Roughness=q.mth('ADD',q.rng(n,.3,.72,.12,.42),q.mth('MULTIPLY',p,.3)))
    return q.m
def _rubber(name,col):
    q=_M(name,col,.5)
    if q.new: a=q.noise(46,5,.65); f=q.noise(900,2,.5); d=q.rng(q.noise(22,4,.6),.5,.75); q.set(Base_Color=q.mix(q.mth('MULTIPLY',d,.35),col,(.19,.175,.155)),Roughness=q.rng(a,.3,.7,.34,.68)); q.bump(q.mth('ADD',q.mth('MULTIPLY',f,.4),a),.00012)
    return q.m
def _cloth(tex=True):
    n='bpn_袖带布' if tex else 'bpn_袖带里'; q=_M(n,(.055,.065,.08),.9)
    if q.new:
        uv=q.n('UVMap',0); mp=q.n('Mapping',0,i={0:uv,3:(480,140,1)}); wv=lambda ax:q.n('TexWave','Fac',bands_direction=ax,i={'Vector':mp,'Scale':.56,'Distortion':.5,'Detail':1}); w=q.mth('MAXIMUM',wv('X'),wv('Y')); c=q.tex('bpn_cuff.jpg') if tex else q.mix(q.rng(q.noise(30,5),.35,.7),(.050,.062,.082),(.10,.108,.12))
        q.set(Base_Color=q.mix(q.rng(w,.3,.95,.55,0),c,(.012,.014,.018)),Roughness=.88,Sheen_Weight=.35,Sheen_Roughness=.5); q.bump(q.mth('ADD',w,q.mth('MULTIPLY',q.noise(1500,2),.5)),.00028)
    return q.m

def _rrect(L,W,r,ins,n=7):
    r=max(r-ins,.4*mm); a,b=L/2-ins-r,W/2-ins-r; o=[]
    for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(n): t=(k+i/(n-1))*pi/2; o.append((sx*a+r*math.cos(t),sy*b+r*math.sin(t)))
    return np.array(o)
def _tray(name,L,W,Hh,m,par,wall=1.3,r=9):
    """render script"""
    P=[(12,.0),(4.5,.0),(2.6,.25),(1.1,1.1),(.25,2.6),(0,4.6)]+[(0,z) for z in np.linspace(8,Hh-3.4,5)]+[(-.1,Hh-2.8),(-.75,Hh-2.3),(-1.0,Hh-1.4),(-.8,Hh-.5),(-.1,Hh),(wall-.3,Hh),(wall+.1,Hh-.5),(wall+.2,Hh-1.4)]+[(wall,z) for z in np.linspace(Hh-4,7,4)]+[(wall+.4,4.),(wall+1.6,2.2),(wall+3.4,1.5),(14,1.4)]
    R=[np.c_[_rrect(L,W,r*mm,i*mm),np.full(28,z*mm)] for i,z in P]; V=np.concatenate(R); F=_grid(len(P),28,cv=True)[:,::-1].tolist(); n=len(V)
    F+=[tuple(range(28))[::-1],tuple(range(n-28,n))]; o=_mesh(name,V,F,m,par); return o
def _box(name,c,s,m,par,b=.6):
    """render script"""
    P=[(b,0),(.3*b,.3*b),(0,b),(0,s[2]-b),(.3*b,s[2]-.3*b),(b,s[2])]; V=np.concatenate([np.c_[_rrect(s[0]*mm,s[1]*mm,1.4*b*mm,i*mm,3),np.full(12,z*mm)] for i,z in P])+np.array([c[0],c[1],c[2]-s[2]/2])*mm; F=_grid(6,12,cv=True)[:,::-1].tolist()+[tuple(range(12))[::-1],tuple(range(60,72))]; return _mesh(name,V,F,m,par)
def _screw(par,loc,rot,r=2.4,a=0):
    o=_lathe('螺丝',[(r*mm,0),(r*mm,.35*mm),(.8*r*mm,.9*mm),(.4*r*mm,1.15*mm),(1e-6,1.2*mm)],_chrome(),par,20); o.location=loc; o.rotation_euler=rot; s=_box('螺丝槽',(0,0,1.0),(1.75*r,.62,.5),_M('bpn_槽黑',(.01,.009,.008),.8).m,o,.05); s.rotation_euler=(0,0,a); return o
Z0=.0655
CUFF=(-.045,-.268); BULB=(-.150,-.128)
def _cuff(infl,nu=250,nv=64):
    """render script"""
    L,W=.480,.140; u=np.linspace(0,L,nu); v=np.linspace(-W/2,W/2,nv); U,Vv=np.meshgrid(u,v,indexing='ij'); f0=-2.75
    a,b=.058+.022*(1-infl),.0545-.0185*(1-infl); f=f0+u/.0565
    def T(U,Vv):
        x=np.clip(np.abs((U-.128)/.108),0,1); y=np.clip(np.abs(Vv/.058),0,1); q=np.clip(1-x**4,0,1)**.5*np.clip(1-y**3.2,0,1)**.55; return .0042+(.0330*infl+.0022*(1-infl))*q-.0022*ss(np.abs(Vv),.058,.068)
    Tk=T(U,Vv); under=T(np.clip(U-.0565*2*pi,0,L),Vv)*ss(U,.0565*2*pi-.055,.0565*2*pi-.005); w1,w2=_wob(3,8,(2,7)),_wob(8,9,(5,16)); off=under/2+Tk/2*ss(U,.0565*2*pi-.055,.0565*2*pi-.005)+.0022*ss(U,.30,.355)+.016*ss(U,.43,.48)**2
    th=f0+U/.0565; bl=ss(U,.0,.03)*(1-ss(U,.225,.25)); bl2=np.where(U>.3,.45,1.)
    pk=np.exp(-((np.abs(Vv)-.060)/.007)**2)*bl*infl*.0011*np.sin(U*2*pi/.0125+2.2*w1(U*6,Vv*3))
    cr=(1-infl)*(.0030*w1(U*5,Vv*4)+.0016*np.abs(w2(U*4,Vv*2.2)))*bl2+.0009*w2(U*3,Vv*5)*bl2
    R=off+cr; fl=1+.05*(Vv/.07)**2*(1-infl)+.025*np.sin(3*Vv/.07)
    cx,cz=a*fl*np.cos(th),b*fl*np.sin(th); nx,nz=np.cos(th)/a,np.sin(th)/b; l=np.hypot(nx,nz); nx/=l; nz/=l
    cz=cz-(1-infl)*.013*np.exp(-((cx+.012)/.036)**2)*(np.sin(th)>0)*ss(np.sin(th),0,.7)
    S=[]
    for s in(1,-1): h=R+s*Tk/2+pk*s; S.append(np.stack([cx+nx*h,Vv+.004*np.sin(th*1.3),cz+nz*h],-1))
    zmin=min(x[...,2].min() for x in S)+.0022
    for x in S: x[...,2]-=zmin; x[...,2]=np.where(x[...,2]<.0012,.0002+.0008*np.clip(np.exp((x[...,2]-.0012)/.003),0,1),x[...,2])
    return S,U,Vv
def bp(loc=(0,0,0),rz=0):
    e=_empty('血压计',loc,rz); pt=_paint(); ch=_chrome(); L,W=.344,.098; X=L/2; r_=random.Random(5)
    b=_tray('血压计_底盒',L,W,34,pt,e); b.location=(0,0,2.4*mm)
    for sx in(-1,1):
        for sy in(-1,1): o=_lathe('胶脚',[(1e-6,0),(5.2*mm,0),(5.8*mm,.6*mm),(5.2*mm,2.6*mm),(1e-6,2.6*mm)],_rubber('bpn_黑胶',(.022,.021,.020)),e,24); o.location=(sx*(X-.018),sy*(W/2-.016),0)
    h=36.4*mm; lid=_empty('血压计_盒盖',(X,0,h+1.2*mm),0,e); t=_tray('血压计_盖壳',L,W,25,pt,lid); t.rotation_euler=(0,-pi/2,0); t.location=(25*mm,0,X)

    q=_M('bpn_刻度板',(.8,.8,.7),.42)
    if q.new: n=q.noise(34,5,.65); q.set(Base_Color=q.tex('bpn_scale.jpg','EXTEND'),Roughness=q.rng(n,.3,.75,.24,.6)); q.bump(q.noise(700,3),.00006)
    z1=Z0-.012; py,pz=np.meshgrid(np.linspace(.042,-.042,12),np.linspace(z1,z1+.322,40),indexing='ij'); px=X+.0052+.0004*np.sin(pz*21)*np.sin(py*30); V=np.stack([px,py,pz],-1).reshape(-1,3); _mesh('血压计_刻度板',V,_grid(12,40)[:,::-1],q.m,e,uv=np.c_[(.042-V[:,1])/.084,(V[:,2]-z1)/.322])
    _box('血压计_板背',(1e3*X+7.2,0,1e3*z1+161),(2,85,323),pt,e,.4)
    for y in(-.038,.038):
        for z in(z1+.0045,z1+.3175): _screw(e,(X+.0052,y,z),(0,-pi/2,0),2.1,r_.uniform(0,3))

    tx=X+.0006; gl=_thin('bpn_玻璃管',(.93,.97,.95),.03,1.52); g=_lathe('血压计_玻璃管',[(4.1*mm,Z0-.012),(4.1*mm,Z0+.306)],gl,e,40); g.location=(tx,0,0); g=_lathe('血压计_玻璃管芯',[(2.75*mm,Z0-.012),(2.75*mm,Z0+.306)],gl,e,32); g.location=(tx,0,0)
    hg=_M('bpn_水银',(.80,.80,.79),.045,Metallic=1.).m; rr=2.6; P=[(1e-6,Z0-.012),(rr*mm,Z0-.012)]; top=[(rr,-.95),(2.45,-.45),(2.0,-.05),(1.3,.35),(.6,.52),(.001,.56)]; m_=_lathe('水银柱',P+[(a*mm,Z0+c*mm) for a,c in top],hg,e,32); m_.location=(tx,0,0)
    V=np.zeros(len(m_.data.vertices)*3); m_.data.vertices.foreach_get('co',V); V=V.reshape(-1,3); V[np.arange(len(V))%8>=2,2]+=.300; k=_key(m_,'压',V); k.value=.42
    _lathe('血压计_上管帽',[(1e-6,Z0+.3155),(3*mm,Z0+.3155),(5.4*mm,Z0+.3145),(5.8*mm,Z0+.313),(5.8*mm,Z0+.304),(5.2*mm,Z0+.303),(4.2*mm,Z0+.303)],ch,e,72,lambda a,j:.00022*(math.cos(a*36)>0)*(j in(3,4))).location=(tx,0,0)
    _box('血压计_下管座',(1e3*tx,0,1e3*Z0-14),(12.5,17,11),ch,e,1.)

    _box('血压计_台面',(X*1e3-36,0,24.5),(62,92.5,3),pt,e,.8); _box('血压计_隔板',(X*1e3-67,0,15),(1.4,92.5,21),pt,e,.3)
    c=_lathe('血压计_汞壶',[(17.5*mm,0),(17.5*mm,1.2*mm),(16*mm,1.9*mm),(15.2*mm,2.6*mm),(15.2*mm,9*mm),(14.6*mm,10.2*mm),(13*mm,10.8*mm),(5.4*mm,11.2*mm),(5.2*mm,13.4*mm),(4.6*mm,14*mm),(1e-6,14*mm)],ch,e,64); c.location=(X-.040,.014,.0260)
    for i in range(3): a=i*2.09+.4; _screw(e,(X-.040+.0163*math.cos(a),.014+.0163*math.sin(a),.0276),(0,0,0),1.2,r_.uniform(0,3))
    p_=_cr([(X-.027,.012,.031),(X-.014,.006,.032),(X-.004,.001,.036),(tx,0,Z0-.018)],24); _mesh('血压计_连管',_sweep(p_,.0031,16),_grid(24,16,cv=True),ch,e)
    sw=_empty('汞开关',(X-.018,.034,.026),.5,e); _lathe('汞开关_座',[(6*mm,0),(6*mm,3*mm),(5.2*mm,3.8*mm),(1e-6,3.8*mm)],ch,sw,40); _box('汞开关_柄',(6,0,5),(19,5.2,2.6),_M('bpn_红胶木',(.30,.018,.012),.3).m,sw,.9)
    nz=_lathe('血压计_气嘴',[(6*mm,0),(6*mm,3*mm),(3.6*mm,3.4*mm),(3.2*mm,10*mm),(3.9*mm,11*mm),(3.0*mm,15*mm),(3.9*mm,16*mm),(2.6*mm,20*mm),(1.6*mm,20*mm)],ch,e,32); NZ=Vector((X-.044,-.028,.0405)); nz.location=NZ; nz.rotation_euler=(pi/2,0,0); _box('血压计_嘴座',(NZ.x*1e3,-23,33),(12,11,15),ch,e,.9)

    for y in(-.030,.030):
        for d in(-.0072,0,.0072): o=_lathe('合页',[(1e-6,-3.4*mm),(2.1*mm,-3.4*mm),(2.3*mm,-3*mm),(2.3*mm,3*mm),(2.1*mm,3.4*mm),(1e-6,3.4*mm)],ch,e,20); o.rotation_euler=(pi/2,0,0); o.location=(X+.0022,y+d,h+.0006)
    _box('搭扣底',(-X*1e3-1.0,0,24),(1.4,17,13),ch,e,.4); o=_lathe('搭扣轴',[(1e-6,-9.5*mm),(1.7*mm,-9.5*mm),(1.7*mm,9.5*mm),(1e-6,9.5*mm)],ch,e,18); o.rotation_euler=(pi/2,0,0); o.location=(-X-.0030,0,.0275); _box('搭扣舌',(-X*1e3-2.4,0,20),(1.2,12,12),ch,e,.4); _box('盖上的扣',(X*1e3+12.5,0,1e3*(h+L)+2.6),(13,16,1.5),ch,e,.4)

    cf=_empty('袖带座',(*CUFF,0),-1.22,e); A=[_cuff(x) for x in(.5,1.,0.)]; (So,Si),U,Vv=A[0]; nu,nv=U.shape; pack=lambda S:np.concatenate([S[0].reshape(-1,3),S[1].reshape(-1,3)]); n=nu*nv; F0=_grid(nu,nv); idx=np.arange(n).reshape(nu,nv); ring=np.r_[idx[:,0],idx[-1,1:],idx[-2::-1,-1],idx[0,-2:0:-1]]; F=np.concatenate([F0[:,::-1],F0+n,np.c_[ring,np.roll(ring,-1),np.roll(ring,-1)+n,ring+n]])
    uv=np.c_[U.ravel()/.48,(.5-Vv.ravel()/.14)]; c=_mesh('袖带',pack(A[0][0]),F,[_cloth(),_cloth(False)],cf,uv=np.r_[uv,uv],mi=np.r_[np.zeros(len(F0)),np.ones(len(F0)),np.ones(len(ring))]); _key(c,'鼓',pack(A[1][0])).value=1.; _key(c,'瘪',pack(A[2][0]))

    M=cf.matrix_basis; iu=[int(np.argmin(abs(U[:,0]-x))) for x in(.094,.124)]; jv=2; end=[]
    for S,_,_ in A: end.append([(M@Vector((S[0][i,jv]+S[1][i,jv])/2),(M.to_3x3()@Vector((0,-1,0)))) for i in iu])
    bd=1.05; bv=Vector((math.cos(bd),math.sin(bd),0)); BP=Vector((*BULB,.0235)); rt=.0043
    def _fl(P): P[:,2]=np.maximum(P[:,2],rt+.0002); return P
    def tubes(q):
        (a,da),(b_,db)=q; up=lambda p,z:Vector((p.x,p.y,max(z,rt+.0004)))
        A1=[a-da*.012,a,up(a+da*.022,a.z*.75),up(a+da*.045+Vector((.004,.012,0)),.0),(-.176,-.232,.0052),(-.118,-.168,.0050),(-.040,-.146,.0049),(.045,-.128,.0049),(.105,-.112,.0085),(NZ.x+.006,-.100,.026),(NZ.x+.001,-.078,.0405),(NZ.x,-.060,.0425),(NZ.x,-.034,.0405)]
        tail=BP-bv*.062; B1=[b_-db*.012,b_,up(b_+db*.020,b_.z*.7),up(b_+db*.046+Vector((-.008,-.012,0)),.0),(-.178,-.262,.0049),(-.205,-.225,.0050),tuple(tail-bv*.030-Vector((0,0,.006))),tuple(tail-bv*.010),tuple(tail+bv*.006)]
        return np.concatenate([_sweep(_fl(_cr([tuple(p) for p in Q],120)),rt,14) for Q in(A1,B1)])
    TB=[tubes(q) for q in end]; tb=_mesh('血压计管',TB[0],np.concatenate([_grid(120,14,cv=True),_grid(120,14,cv=True,b=1680)]),_rubber('bpn_胶管',(.055,.020,.014)),e)
    for nme,V in(('鼓',TB[1]),('瘪',TB[2])):
        k=_key(tb,nme,V); d=k.driver_add('value').driver; d.type='AVERAGE'; v=d.variables.new(); v.type='SINGLE_PROP'; v.targets[0].id_type='KEY'; v.targets[0].id=c.data.shape_keys; v.targets[0].data_path=f'key_blocks["{nme}"].value'

    be=_empty('气囊球座',BP,bd,e); bl=lambda x:23.*max(0,1-((x-2)/41.)**2)**.44; P=[(1e-6,43)]+[(bl(x),x) for x in np.linspace(42.6,-36,34)]+[(7.4,-39),(7.0,-41),(7.6,-42),(7.6,-45),(6.2,-46)]
    o=_lathe('气囊球',[(a*mm,z*mm) for a,z in P],_rubber('bpn_黑胶球',(.026,.024,.023)),be,96,lambda a,j:(.00028*math.exp(-(math.sin(a)/.02)**2)-.0011*math.exp(-((a-1.9)/.55)**2-((j-15)/7)**2))*(0<j<33)); o.rotation_euler=(0,pi/2,0)
    va=_empty('放气阀',(-.045,0,0),0,be); o=_lathe('放气阀_身',[(5.8*mm,2*mm),(5.8*mm,-3*mm),(7.2*mm,-3.6*mm),(7.2*mm,-6.5*mm),(5*mm,-7*mm),(5*mm,-13*mm),(3.6*mm,-13.6*mm),(3.2*mm,-17*mm),(3.8*mm,-18*mm),(2.6*mm,-22*mm)],ch,va,40); o.rotation_euler=(0,pi/2,0)
    o=_lathe('放气阀_旋钮',[(2.2*mm,3*mm),(2.2*mm,8*mm),(6*mm,8.3*mm),(6.7*mm,9*mm),(6.7*mm,13.6*mm),(6*mm,14.3*mm),(1e-6,14.3*mm)],ch,va,120,lambda a,j:.0003*(math.cos(a*30)>0)*(j in(3,4))); o.location=(-.010,0,0); o.rotation_euler=(-.35,0,0)
    return e
def pressure(e,keys,hits=(),f0=None,f1=None):
    """render script"""
    o=next(c for c in e.children if c.name.startswith('水银柱')); k=o.data.shape_keys.key_blocks['压']; F,V=zip(*keys)
    for f in range(f0 or int(F[0]),(f1 or int(F[-1]))+1):
        v=float(np.interp(f,F,V)); d=sum(a*4.5*math.exp(-(f-g)/7)*math.sin((f-g)*1.55) for g,a in hits if f>=g); pu=1.1*max(0,math.sin(f*2*pi/24))**6*(60<v<165); k.value=max(0,v+d+pu)/300; k.keyframe_insert('value',frame=f)
def deflate(e,f0,f1):
    """render script"""
    o=next(o for o in e.children_recursive if o.name.startswith('袖带') and o.type=='MESH').data.shape_keys.key_blocks
    for i in range(0,41): t=i/40; s=.62*(1-math.exp(-2.6*t))/(1-math.exp(-2.6))+.38*float(ss(t,.55,.95)); o['鼓'].value=max(0,1-2*s); o['瘪'].value=max(0,2*s-1); [o[n].keyframe_insert('value',frame=f0+(f1-f0)*t) for n in('鼓','瘪')]
def ripple(e,hits,f0,f1,gain=1.):
    """render script"""
    o=next(o for o in e.children if o.name.startswith('面汤')).data.shape_keys.key_blocks; en=lambda f:sum(a*math.exp(-(f-g)/11)*min(1,(f-g)/2) for g,a in hits if f>=g)
    for f in range(f0,f1+1): a=gain*(en(f)+.04); o['圈1'].value=max(-3,min(3,a*math.cos(f*1.25))); o['圈2'].value=max(-3,min(3,a*math.sin(f*1.25))); [o[n].keyframe_insert('value',frame=f) for n in('圈1','圈2')]

BR,BH=.090,.076; ZS=.0475
def _prof():
    """render script"""
    P=np.array([(0,.0125),(.018,.0126),(.030,.0142),(.042,.0188),(.055,.0275),(.067,.0385),(.077,.0515),(.0845,.0640),(.0885,.0748)]); t=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; q=_cr(np.c_[P,np.zeros(len(P))],80)[:,:2]; s=np.linspace(0,1,80); return q,.0026+.0024*(1-s)**1.5,s
def _bowl(e):
    q,th,s=_prof(); T=np.gradient(q,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; nn=np.c_[T[:,1],-T[:,0]]
    n=512; a=np.arange(n)*2*pi/n; ca=2.55; da=(a-ca+pi)%(2*pi)-pi; w=_wob(21,6,(1,3)); at=lambda x,A:np.stack([np.interp(x,s,A[:,k]) for k in range(2)],-1)
    def cut(o): d=da+.012*w(da*14,o*2); return 1-(.052+.016*o)*np.clip(1-(np.abs(d)/(.078+.014*o))**2.2,0,1)**.62-.016*np.clip(1-((d-.115)/.03)**2,0,1)
    rows=[]; uv=[]; ch=[]
    def row(sv,o,v0,rnd=0):
        c=cut(o); x=np.minimum(sv,c); k=(sv>c-.0015)&(c<.995); p=at(x,q)+at(x,nn)*(np.interp(x,s,th)*o/2)[:,None]; p[:,1]+=rnd*(~k); rows.append(np.stack([p[:,0]*np.cos(a),p[:,0]*np.sin(a),p[:,1]],-1)); uv.append(np.c_[a/(2*pi),np.full(n,v0)]); ch.append(k*1.)
    S=np.r_[np.linspace(.30,.86,30),np.linspace(.87,1,34)]
    for x in S: row(x,1,1-.0-(1-(x-.30)/.70*1.)*.7 if True else 0)
    for o in np.linspace(.92,-.92,14): row(1.,o,.995,.0011*math.sqrt(1-o*o))
    for x in S[::-1]: row(x,-1,.3*(x-.0)/1.)
    for x in np.linspace(.28,.004,16): row(x,-1,.3*x)
    V=np.stack(rows,1); nr=V.shape[1]; uv=np.stack(uv,1); r=.0335
    ft=[(.0335,.0128),(.0338,.0060),(.0333,.0012),(.0322,.0002),(.0310,.0004),(.0300,.0016),(.0292,.0085),(.0270,.0100),(.0010,.0102)]; p0=np.hypot(V[0,0,0],V[0,0,1]); ft=[(p0,V[0,0,2])]+[f for f in ft if f[0]<p0+.004]
    F_=np.stack([np.stack([np.full(n,x)*np.cos(a),np.full(n,x)*np.sin(a),np.full(n,z)],-1) for x,z in ft[::-1]],1); V=np.concatenate([F_,V],1); k=len(ft); U=np.concatenate([np.stack([np.c_[a/(2*pi),np.full(n,.302+.004*i)] for i in range(k)],1),uv],1); C=np.concatenate([np.zeros((n,k)),np.stack(ch,1)],1); nr=V.shape[1]
    F=_grid(n,nr,True)[:,::-1]; q_=_M('bpn_青花瓷',(.8,.8,.78),.10,Coat_Weight=.6,Coat_Roughness=.05)
    if q_.new:
        c=q_.at('chip'); no=q_.noise(420,4,.7); q_.set(Base_Color=q_.mix(c,q_.tex('bpn_bowl.jpg'),q_.mix(q_.rng(no,.35,.68),(.40,.355,.28),(.16,.125,.085))),Roughness=q_.mth('ADD',q_.rng(q_.noise(42,5,.65),.35,.75,.07,.30),q_.mth('MULTIPLY',c,.7)),Coat_Weight=q_.mth('SUBTRACT',.6,q_.mth('MULTIPLY',c,.6))); q_.bump(q_.mth('ADD',q_.mth('MULTIPLY',no,q_.mth('MULTIPLY',c,1.)),q_.mth('MULTIPLY',q_.noise(55,2),.35)),.0005)

    P=[]; Uu=U.reshape(-1,2)[F]; last=np.repeat(np.arange(n),nr-1)==n-1; x=Uu[...,0]; x[last]=np.where(x[last]<.5,x[last]+1,x[last]); return _mesh('面碗_瓷',V.reshape(-1,3),F,q_.m,e,uv=Uu.reshape(-1,2),attr={'chip':C.ravel()})
class _H:
    """render script"""
    N=800; d=.00025
    def __init__(s): s.x=(np.arange(s.N)-s.N/2)*s.d; s.X,s.Y=np.meshgrid(s.x,s.x,indexing='ij'); s.R=np.hypot(s.X,s.Y)
    def ij(s,p): return np.clip(np.rint(np.asarray(p)/s.d+s.N/2).astype(int),0,s.N-1)
    def smp(s,A,x,y):
        a,b=np.clip(np.asarray(x)/s.d+s.N/2,0,s.N-1.01),np.clip(np.asarray(y)/s.d+s.N/2,0,s.N-1.01); i,j=a.astype(int),b.astype(int); u,v=a-i,b-j; return (A[i,j]*(1-u)+A[i+1,j]*u)*(1-v)+(A[i,j+1]*(1-u)+A[i+1,j+1]*u)*v
    def blur(s,A,sig): f=np.fft.fftfreq(s.N,s.d); g=np.exp(-2*(pi*sig*f)**2); return np.fft.ifft2(np.fft.fft2(A)*g[:,None]*g[None]).real
def _strands(h,Hm,n,seed):
    """render script"""
    g=np.random.RandomState(seed); out=[]; left=n; st=.0005; ker=np.arange(9)-4; ker=np.exp(-(ker/2.2)**2); ker/=ker.sum(); Rm=.0665; H0=Hm.copy(); CC=.016
    while left>0:
        k=min(left,g.randint(8,34)); left-=k; ln=int(g.uniform(.10,.24)/st); hx,hy=.016,.012; r0=.052*math.sqrt(g.rand()); a0=g.uniform(0,2*pi); p=np.array([hx*.8+r0*math.cos(a0),hy*.8+r0*math.sin(a0)]); th=g.uniform(0,2*pi); kap=0; tgt=g.normal(0,26); G=np.zeros((ln,2)); A=np.zeros(ln)
        for i in range(ln):
            if g.rand()<st/.028: tgt=g.normal(0,38)
            kap+=(tgt-kap)*.022; r=math.hypot(*p); G[i]=p; A[i]=th
            d=(math.atan2(hy-p[1],hx-p[0])-th+pi)%(2*pi)-pi; pull=ss(r,.050,Rm)*75+1.5; th+=(kap+pull*math.sin(d)+(40 if r>Rm and abs(d)>2.6 else 0))*st; p=p+st*np.array((math.cos(th),math.sin(th)))
        t=np.arange(ln)*st; nx,ny=-np.sin(A),np.cos(A); wd=g.uniform(.0030,.0072); ph=g.uniform(0,6,4); spread=1+.55*np.sin(t*2*pi/.075+ph[0])+.35*np.sin(t*2*pi/.031+ph[1]); ends=1+1.6*np.exp(-t/.010)+1.6*np.exp(-(t[-1]-t)/.012)
        for j in range(k):
            o=g.normal(); fr=g.uniform(0,6,3); am=g.uniform(.3,1.)*(2.2 if g.rand()<.10 else 1); off=wd*o*spread*ends*np.cos(.6*np.sin(t*2*pi/.06+fr[2])*g.uniform(0,1.6))+am*.0007*np.sin(t*2*pi/g.uniform(.011,.022)+fr[0])+am*.0011*np.sin(t*2*pi/g.uniform(.03,.06)+fr[1]); a,b=sorted(g.randint(0,ln//7,2)); a,b=int(a),ln-int(b); x,y=(G[a:b,0]+nx[a:b]*off[a:b]),(G[a:b,1]+ny[a:b]*off[a:b]); rr=np.hypot(x,y); f=np.where(rr>.0725,.0725/rr,1); x,y=x*f,y*f; rad=g.uniform(.00037,.00046)
            if j%4==0: Bz=h.blur(Hm,.0028); gx,gy=np.gradient(Bz,h.d)
            for _ in range(3): sx,sy=h.smp(gx,x,y),h.smp(gy,x,y); mx=np.hypot(sx,sy)+1e-9; kk=np.minimum(.0016,.0030*mx)/mx; ks=np.ones(31)/31; x=x-np.convolve(np.pad(sx*kk,15,'edge'),ks,'valid'); y=y-np.convolve(np.pad(sy*kk,15,'edge'),ks,'valid')
            f=np.where(np.hypot(x,y)>.0725,.0725/np.hypot(x,y),1); x,y=x*f,y*f
            I,J=h.ij(x),h.ij(y); z0=np.maximum.reduce([Hm[np.clip(I+u,0,h.N-1),np.clip(J+v,0,h.N-1)] for u in(-1,0,1) for v in(-1,0,1)])+rad*.80; b0=h.smp(H0,x,y); z0=b0+CC*(1-np.exp(-np.maximum(z0-b0,0)/CC)); z=z0.copy()
            for _ in range(3): z=np.maximum(np.convolve(np.pad(z,4,'edge'),ker,'valid'),z0-.00012)
            z=np.convolve(np.pad(z,4,'edge'),ker,'valid')
            for u in(-1,0,1):
                for v in(-1,0,1):
                    dd=(u*u+v*v)*h.d**2
                    if dd<rad*rad: np.maximum.at(Hm,(np.clip(I+u,0,h.N-1),np.clip(J+v,0,h.N-1)),z+math.sqrt(rad*rad-dd))
            out.append((np.c_[x,y,z][::2],rad))
    return out
def _egg(e,h,Hm):
    """render script"""
    c=np.array((-.022,-.024)); nr,na=84,300; a=np.arange(na)*2*pi/na; w=_wob(31,7,(.3,1.1)); R=.0335*(1+.10*np.sin(2*a+.6)+.055*np.sin(3*a+2)+.03*np.sin(5*a+1)+.018*np.sin(11*a)+.012*np.sin(23*a+2))
    for bx,by,br in((-.0262,.0205,.0175),(-.0365,.004,.0150),(-.0105,.0330,.0135)):
        b=bx*np.cos(a)+by*np.sin(a); q=b*b-(bx*bx+by*by-br*br); hit=(q>0)&(b>0); R=np.where(hit,np.minimum(R,b-np.sqrt(np.maximum(q,0))),R)
    for _ in range(2): R=.25*np.roll(R,1)+.5*R+.25*np.roll(R,-1)
    s=np.linspace(0,1,nr)**.85; rr=s[None]*R[:,None]; X=c[0]+rr*np.cos(a)[:,None]; Y=c[1]+rr*np.sin(a)[:,None]; yo=np.array((.004,-.003)); dy=np.hypot(X-c[0]-yo[0],Y-c[1]-yo[1])
    M=np.maximum(Hm,ZS-.0016);
    for _ in range(3): M=np.maximum(np.maximum(np.maximum(M,np.roll(M,4,0)),np.roll(M,-4,0)),np.maximum(np.roll(M,4,1),np.roll(M,-4,1)))
    B=h.blur(M,.0045); zb=h.smp(B,X,Y)+.0002; w2,w3=_wob(5,10,(60,260)),_wob(6,12,(200,700)); fr=ss(s,.72,1.)[None]*np.ones((na,1)); yk=.0085*np.sqrt(np.clip(1-(dy/.0145)**2,0,1))**1.25
    sm=1-.93*(1-ss(dy,.0118,.0175)); t=.0030+(.00050*w2(X,Y)*(1-.3*fr)+.00016*w3(X,Y)*(.35+1.6*fr))*sm+yk*.82;
    t=np.maximum(t*(1-.62*fr),.0007); t[:,-1]=np.maximum(t[:,-1],.0007); zt=zb+t+.0022*fr*w(X*40,Y*40)*.7; zb2=zb+.0022*fr*w(X*40,Y*40)*.7
    cutm=(R<.0325*(1+.10*np.sin(2*a+.6)+.055*np.sin(3*a+2)+.03*np.sin(5*a+1))-.0022)[:,None]*1.; br_=np.clip(ss(s,.70,1.02)[None]*(1.1+.5*w(X*30,Y*30))*(1-cutm)+.35*ss(w3(X,Y),.9,1.8)*(dy>.015),0,1); yf=1-ss(dy,.0125,.0150)
    wh=np.array((.80,.76,.66)); col=wh*(1-.16*ss(w2(X,Y),0,1.5))[...,None]; yc=np.array((.86,.47,.075)); col=col*(1-yf[...,None]*.80)+yc*yf[...,None]*.80; col=col*(1-br_[...,None])+(np.array((.42,.19,.050))*(1-br_[...,None])+np.array((.10,.035,.010))*br_[...,None])*br_[...,None]
    m=7; Vt=[np.stack([X,Y,zt],-1).reshape(-1,3)]; Ct=[col.reshape(-1,3)]; Ex,Ey=X[:,-1],Y[:,-1]; side=[]; sc=[]
    for i in range(1,m+1): f=i/m; bul=.0004*math.sin(pi*f); side.append(np.stack([Ex+np.cos(a)*bul,Ey+np.sin(a)*bul,zt[:,-1]*(1-f)+(zb2[:,-1])*f],-1)); sc.append(np.where((dy[:,-1]<.0142)[:,None],np.array((.88,.36,.030))*(1-.25*abs(f-.5)),col[:,-1]*np.where(cutm>0,1.05,.8)))
    n0=na*nr; V=np.concatenate(Vt+[np.stack(side,1).reshape(-1,3)]); C=np.concatenate(Ct+[np.stack(sc,1).reshape(-1,3)]); F=[_grid(na,nr,True)]; i=np.arange(na); I=(i+1)%na; f1=np.c_[i*nr+nr-1,I*nr+nr-1,n0+I*m,n0+i*m]; F+=[f1,_grid(na,m,True,b=n0)]
    q=_M('bpn_荷包蛋',(.8,.76,.66),.28,Subsurface_Weight=.35,Subsurface_Radius=(.004,.0022,.001),Subsurface_Scale=1.,Coat_Weight=.55,Coat_Roughness=.07)
    if q.new: q.set(Base_Color=q.at('col','Color'),Roughness=q.rng(q.noise(240,4,.6),.35,.7,.16,.46)); q.bump(q.noise(900,3,.6),.00022)

    o=_mesh('荷包蛋',V,np.concatenate(F),q.m,e,attr={'col':C}); I,J=h.ij(X),h.ij(Y); E=np.zeros((h.N,h.N)); E[I,J]=1; return o,h.blur(E,.0004)>.12
def _broth(e,h,Hm,egg,seed):
    g=np.random.RandomState(seed); q,th,s=_prof(); wall=float(np.interp(ZS,q[:,1],q[:,0]))-.0014; nr,na=150,440; a=np.arange(na)*2*pi/na; rr=np.linspace(.0004,1,nr)*wall; X=rr[None]*np.cos(a)[:,None]; Y=rr[None]*np.sin(a)[:,None]
    m=((Hm>ZS+.0002)|egg).astype(float); solid=h.blur(m,.0032); men=h.blur(m,.0009); w=_wob(41,8,(8,30)); w2=_wob(42,12,(70,190)); w3=_wob(43,10,(180,480)); mv=np.clip(1-1.25*h.smp(solid,X,Y),0,1)*(1-ss(rr[None],wall-.0008,wall)*.7)
    skin=lambda X,Y:ss(w(X,Y)+.75*ss(-X,-.01,.045)+.35*ss(Y,0,.05),.30,.62)
    sk=skin(X,Y); wr=sk*(.00016*np.abs(w2(X*1.6,Y*.7))+.00006*w3(X,Y))-.00012*sk*(1-sk)*4
    z=ZS+.0011*np.clip(h.smp(men,X,Y),0,1)*mv**.3+.0013*np.exp(-(wall-rr[None])/.0011)+wr
    k=2*pi/.0115; amp=lambda X,Y,mv:.00036*mv*(.45+.55*np.hypot(X,Y)/wall)*(1+.25*np.sin(3*np.arctan2(Y,X)+.7)); r=np.hypot(X,Y); f1=amp(X,Y,mv)*(1-.5*sk)*np.cos(k*r); f2=amp(X,Y,mv)*(1-.5*sk)*np.sin(k*r)
    V=[np.stack([X,Y,z],-1).reshape(-1,3)]; F=[_grid(na,nr,True)]; MI=[np.zeros(len(F[0]))]; K1=[f1.ravel()]; K2=[f2.ravel()]; SK=[sk.ravel()]; b=na*nr; dr=[]
    def drop(x,y,R):
        nonlocal b
        n=30; p=np.array((1,.985,.95,.88,.74,.5,.02)); hh=min(.00042,.10*R+.00004)*np.clip(1-p**2.6,0,1)**.6+np.where(p>.99,-.00003,.00005); t=np.arange(n)*2*pi/n; el=1+.07*np.sin(2*t+x*999)+.03*np.sin(3*t+y*999); px=x+R*p[None]*np.cos(t)[:,None]*el[:,None]; py=y+R*p[None]*np.sin(t)[:,None]*el[:,None]
        z0=ZS+.0011*np.clip(h.smp(men,px,py),0,1)*np.clip(1-1.25*h.smp(solid,px,py),0,1)**.3+.0002*skin(px,py); M_=np.clip(1-1.25*h.smp(solid,px,py),0,1); r=np.hypot(px,py); V.append(np.stack([px,py,z0+hh[None]],-1).reshape(-1,3)); F.append(_grid(n,7,True,b=b)); MI.append(np.ones(len(F[-1]))); K1.append((amp(px,py,M_)*np.cos(k*r)).ravel()); K2.append((amp(px,py,M_)*np.sin(k*r)).ravel()); SK.append(np.tile(1-p,n)); b+=n*7
    cl=[(g.uniform(-.055,.02),g.uniform(-.055,.055)) for _ in range(7)]
    for i in range(5200):
        R=float(np.clip(np.exp(g.normal(-6.75,.62)),.00045,.0062)); c=cl[g.randint(7)]; x,y=(g.normal(c[0],.013),g.normal(c[1],.013)) if i%3 else (g.uniform(-wall,wall),g.uniform(-wall,wall))
        if math.hypot(x,y)>wall-R-.0012 or len(dr)>230 or h.smp(solid,x,y)>.16 or h.smp(men,x,y)>.02 or any(math.hypot(x-u,y-v)<R+q_+.00015 for u,v,q_ in dr): continue
        if R>.0015 and max(h.smp(men,x+R*math.cos(t),y+R*math.sin(t)) for t in np.arange(8)*pi/4)>.10: continue
        dr.append((x,y,R)); drop(x,y,R)
    q=_M('bpn_面汤水',(.72,.60,.36),.06,Subsurface_Weight=.6,Subsurface_Radius=(.008,.005,.0025),Subsurface_Scale=1.,Specular_IOR_Level=.5,IOR=1.34)
    if q.new:
        k_=q.at('skin'); n=q.noise(120,5,.6); q.set(Base_Color=q.mix(k_,q.mix(q.rng(n,.35,.7),(.66,.525,.285),(.76,.635,.385)),(.80,.71,.50)),Roughness=q.mth('ADD',.035,q.mth('MULTIPLY',k_,q.rng(q.noise(300,4),.3,.7,.13,.38))),Alpha=q.mth('ADD',.84,q.mth('MULTIPLY',k_,.14))); q.bump(q.mth('MULTIPLY',q.noise(520,3,.6,dist=1.5),k_),.00012)
    ol=_M('bpn_油花')
    if ol.new:
        ed=ol.rng(ol.at('skin'),0.,.16,.72,1.); tr=ol.n('BsdfTransparent',0,i={0:ol.mix(ed,(.42,.24,.05),(.97,.80,.42))}); gl=ol.n('BsdfAnisotropic',0,i={'Color':(1,.97,.9,1),'Roughness':.025}); ol.t.links.new(ol.n('MixShader',0,i={0:ol.mth('MULTIPLY',ol.n('Fresnel',0,i={'IOR':1.47}),1.25),1:tr,2:gl}),ol.out.inputs[0])
    V=np.concatenate(V); o=_mesh('面汤',V,np.concatenate(F),[q.m,ol.m],e,mi=np.concatenate(MI),attr={'skin':np.concatenate(SK)}); K1,K2=np.concatenate(K1),np.concatenate(K2)
    for nme,K in(('圈1',K1),('圈2',K2)): W=V.copy(); W[:,2]+=K; kb=_key(o,nme,W); kb.slider_min=-10; kb.slider_max=10
    return o,len(dr)
def _scallion(e,h,Hm,egg,seed):
    g=np.random.RandomState(seed); V=[];F=[];C=[];b=0; M=h.blur(np.maximum(Hm,ZS),.0008)
    for i in range(26):
        for _ in range(60):
            r,a=.06*math.sqrt(g.rand()),g.uniform(0,2*pi); x,y=r*math.cos(a),r*math.sin(a)
            if not egg[h.ij(x),h.ij(y)]: break
        R=g.uniform(.0011,.0026); l=g.uniform(.0015,.0045); n=18; t=np.arange(n)*2*pi/n; oval=g.uniform(.45,1); up=g.rand()<.4; P=[]
        for rr,zz in((R,0),(R,l),(R-.0004,l),(R-.0004,0)): c=np.c_[rr*np.cos(t),oval*rr*np.sin(t),np.full(n,zz)]; P.append(c)
        P=np.stack(P,1).reshape(-1,3); T=Matrix.Rotation(g.uniform(0,6.3),3,'Z')@Matrix.Rotation(g.uniform(.1,.4) if up else g.uniform(1.35,1.6),3,'X'); P=P@np.array(T).T; P[:,2]-=P[:,2].min(); P+=np.array((x,y,float(h.smp(M,x,y))-.0006)); V.append(P); F.append(_grid(n,4,True,True,b)); k=g.rand(); C.append(np.tile(np.array((.10,.17,.030))*(1-k)+np.array((.36,.40,.15))*k,(n*4,1))*g.uniform(.7,1.1)); b+=n*4
    q=_M('bpn_葱花',(.1,.2,.03),.3,Subsurface_Weight=.3,Subsurface_Radius=(.001,.002,.0005),Subsurface_Scale=1.)
    if q.new: q.set(Base_Color=q.at('col','Color'),Roughness=.26)
    return _mesh('葱花',np.concatenate(V),np.concatenate(F),q.m,e,attr={'col':np.concatenate(C)})
def _chop(e):
    q=_M('竹筷',(.36,.21,.095),.42)
    if q.new:
        mp=q.n('Mapping',0,i={0:q.obj(),3:(1,1,.035)}); gr=q.noise(900,4,.6,mp); w=q.rng(q.n('SeparateXYZ',2,i={0:q.obj()}),.0,.075,1,0); sp=q.rng(q.noise(160,4),.62,.74); c=q.mix(q.rng(gr,.3,.7),(.25,.135,.055),(.44,.27,.125)); c=q.mix(q.mth('MULTIPLY',w,.45),c,(.13,.07,.03)); q.set(Base_Color=q.mix(q.mth('MULTIPLY',sp,.5),c,(.07,.04,.02)),Roughness=q.mth('SUBTRACT',q.rng(gr,.3,.7,.40,.62),q.mth('MULTIPLY',w,.25))); q.bump(gr,.00016)
    L=.240; z=np.array([0,.0004,.0012,.004,.03,.08,.13,.15,.17,.2,.232,.2385,.2397,.24]); r=np.interp(z,[0,.0004,.0012,.03,.13,.24],[.0006,.0014,.00195,.0021,.0030,.0036]); r[-3:]*=(.97,.86,.5); sq=ss(z,.125,.155); a=np.arange(28)*2*pi/28; out=[]
    for i,(x,y0,az) in enumerate(((.046,-.075,-.01),(.0546,-.072,.032))):
        R=r[None]*(1-sq[None]+sq[None]*np.minimum(1/np.maximum(abs(np.cos(a)),abs(np.sin(a))),1.22)[:,None]); V=np.stack([R*np.cos(a)[:,None],R*np.sin(a)[:,None],np.repeat(z[None],28,0)],-1).reshape(-1,3); F=_grid(28,14,True).tolist(); o=_mesh(f'竹筷_{i+1}',V,F,q.m,e); d=Vector((math.sin(az),math.cos(az),0))

        RT=.0885; ht=[]; p0=Vector((x,0,0)); B=p0.dot(d); C=p0.dot(p0)-RT*RT; t1,t2=-B-math.sqrt(B*B-C),-B+math.sqrt(B*B-C); s0=-.108; g_=lambda t:float(np.interp(t-s0,z,r)); zr=.0748+.0013; h1,h2=zr+g_(t1),zr+g_(t2); sl=(h2-h1)/(t2-t1); dd=Vector((d.x,d.y,sl)).normalized(); o.location=p0+d*s0+Vector((0,0,h1+sl*(s0-t1))); o.rotation_mode='QUATERNION'; o.rotation_quaternion=dd.to_track_quat('Z','Y')
        out.append(o)
    return out
def noodles(loc=(0,0,0),rz=0,strands=820,seed=7):
    e=_empty('线面碗',loc,rz); _bowl(e); h=_H(); q,th,s=_prof(); wall=np.interp(h.R,q[:,0]-.0013,q[:,1]+.0016,right=.09); g=_wob(12,7,(6,22))
    d=np.hypot((h.X-.018),(h.Y-.012)*1.05); heap=ZS+.0075*np.exp(-(d/.036)**2)-.0095*ss(d,.028,.072)+.0016*g(h.X,h.Y); Hm=np.maximum(wall,heap); H0=Hm.copy(); S=_strands(h,Hm,strands,seed)
    cu=D.curves.new('线面','CURVE'); cu.dimensions='3D'; cu.bevel_depth=1.; cu.bevel_resolution=2; cu.use_fill_caps=True
    for P,r in S:
        n=len(P)
        if n<8: continue
        sp=cu.splines.new('POLY'); sp.points.add(n-1); sp.points.foreach_set('co',np.c_[P,np.ones(n)].astype(np.float32).ravel()); rad=np.full(n,r); rad[[0,-1]]*=.7; sp.points.foreach_set('radius',rad.astype(np.float32)); sp.use_smooth=True
    q=_M('bpn_线面',(.80,.70,.50),.22,Subsurface_Weight=.55,Subsurface_Radius=(.0022,.0014,.0007),Subsurface_Scale=1.,Coat_Weight=.8,Coat_Roughness=.05,Coat_IOR=1.36)
    if q.new:
        n=q.noise(55,4,.6); lo=q.rng(q.n('SeparateXYZ',2,i={0:q.obj()}),ZS-.002,ZS+.010); c=q.mix(q.rng(n,.35,.7),(.76,.63,.39),(.88,.79,.58)); q.set(Base_Color=q.mix(q.mth('SUBTRACT',1.,lo),c,(.70,.55,.30)),Roughness=q.rng(q.noise(180,3),.3,.7,.14,.36)); q.bump(q.noise(700,2),.00009)
    cu.materials.append(q.m); _link(D.objects.new('线面',cu),e)

    T=np.minimum(h.blur(Hm,.0009)+.00005,Hm+.0002); k=2; I=np.arange(0,h.N,k); Z=T[::k,::k]; ok=(h.R[::k,::k]<.0715)&(Z>ZS-.0012); ix=-np.ones(Z.shape,int); fm=ok[:-1,:-1]&ok[1:,:-1]&ok[1:,1:]&ok[:-1,1:]; use=np.zeros(Z.shape,bool); use[:-1,:-1]|=fm; use[1:,:-1]|=fm; use[1:,1:]|=fm; use[:-1,1:]|=fm; ix[use]=np.arange(use.sum()); a,b=np.nonzero(fm)
    gm=_M('bpn_面糊',(.72,.60,.37),.12,Subsurface_Weight=.6,Subsurface_Radius=(.003,.0019,.0009),Subsurface_Scale=1.,Coat_Weight=.9,Coat_Roughness=.04,Coat_IOR=1.36)
    if gm.new: gm.bump(gm.noise(420,3,.6),.00012)
    _mesh('面糊',np.c_[h.x[::k][np.nonzero(use)[0]],h.x[::k][np.nonzero(use)[1]],Z[use]],np.c_[ix[a,b],ix[a+1,b],ix[a+1,b+1],ix[a,b+1]],gm.m,e)
    _,egg=_egg(e,h,Hm); so,nd=_broth(e,h,Hm,egg,3); _scallion(e,h,Hm,egg,5); _chop(e); e['info']=f'面条 {len(cu.splines)} 根，油花 {nd} 个，面堆高出汤面 {(Hm[h.R<.06].max()-ZS)*1000:.1f} 毫米'; return e

def build(loc=(0,0,0),rz=0,what='bp',**k): return dict(bp=bp,noodles=noodles)[what](loc,rz,**k)
OLD=('血压计','血压计管','袖带','面汤','网_面碗','网_碗边蓝')
def dress(z=.95,bp_at=(3.300,2.045),bp_rz=0.,bowl_at=(3.335,2.360),bowl_rz=.12,**k):
    """render script"""
    O=D.objects; old=[O[n] for n in OLD if n in O]+[o for o in O if '竹筷' in o.name]
    bpy.context.view_layer.update(); A_,B_=Vector((3.19,2.23,.951)),Vector((3.45,2.47,1.10))
    for o in O:
        if o.type in('MESH','CURVE') and o not in old and '碎屑' not in o.name:
            c=[o.matrix_world@Vector(v) for v in o.bound_box]
            if all(min(q[i] for q in c)>=A_[i] and max(q[i] for q in c)<=B_[i] for i in range(3)): old.append(o)
    for o in old: o.name='旧_'+o.name; o.location.z-=50; o.hide_render=True
    m=D.materials.get('竹筷')
    if m: m.name='旧竹筷'
    return dict(bp=bp((*bp_at,z),bp_rz),bowl=noodles((*bowl_at,z),bowl_rz,**k))
