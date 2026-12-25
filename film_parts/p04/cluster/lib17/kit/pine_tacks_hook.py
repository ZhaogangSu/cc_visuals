"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
D=bpy.data
SEAMS=(-.0588,.0828,.1926);SPLIT_X=-.194;TOP=.009;TH=.018;HX=.276;HY=.975;BATTENS=(-.70,.16,.74)
def _ob(n): return D.objects.get(n)
def _coll(like=None):
    if like and like.users_collection: return like.users_collection[0]
    c=D.collections.get('PINE_TACKS_HOOK')
    if not c: c=D.collections.new('PINE_TACKS_HOOK');bpy.context.scene.collection.children.link(c)
    return c
def _add(name,me,parent=None,like=None):
    o=_ob(name)
    if o: o.data=me
    else: o=D.objects.new(name,me);_coll(like or parent).objects.link(o);o.parent=parent
    if like: o.hide_render=like.hide_render
    return o
def _curves(idb):
    ad=idb.animation_data
    return [] if not ad or not ad.action else [c for l in ad.action.layers for s in l.strips for b in s.channelbags for c in b.fcurves]

def _n1(x,seed,freq):
    """render script"""
    r=np.random.RandomState(seed);t=r.uniform(-1,1,4096);x=np.asarray(x,float)*freq+1000;i=np.floor(x).astype(int);f=x-i;f=f*f*(3-2*f);return t[i%4096]*(1-f)+t[(i+1)%4096]*f
def _n2(x,y,seed,fx,fy):
    r=np.random.RandomState(seed);t=r.uniform(-1,1,(256,256));x=np.asarray(x,float)*fx+500;y=np.asarray(y,float)*fy+500;i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);i%=256;j%=256;k=(i+1)%256;l=(j+1)%256
    return (t[i,j]*(1-u)+t[k,j]*u)*(1-v)+(t[i,l]*(1-u)+t[k,l]*u)*v

def _joint(i,y):
    y=np.asarray(y,float)
    if i==3:
        t=np.clip((-.30-y)/.675,0,1);return SPLIT_X+.004*_n1(y,31,5)+.0016*_n1(y,32,26)+.0005*_n1(y,33,110),.0026*t**.8*(1+.25*_n1(y,34,14))*(t>0)
    w=(.0016,.0014,.0019)[i]+(.0011,.0009,.0012)[i]*_n1(y,40+i,2.1)+.00055*_n1(y,43+i,8)+.0002*_n1(y,46+i,45)
    return SEAMS[i]+.0011*_n1(y,50+i,1.6),np.maximum(.0002,w)
def gap_at(i,y):
    """render script"""
    a,b=_joint(i,y);return float(a),float(b)
class Wood:
    """render script"""
    def __init__(s,seed,pith,tilt=(0,0),knots=(),ring=.0034,saw=(0,.33)):
        s.seed,s.pith,s.tilt,s.knots,s.saw=seed,pith,tilt,list(knots),saw
        r=np.random.RandomState(seed);w=ring*np.exp(r.normal(0,.28,200))*(1+.35*np.sin(np.arange(200)*.35+seed));s.cum=np.concatenate([[0],np.cumsum(w)])
    def attrs(s,X,Y,Z):
        sh=X.shape;kn=np.zeros(sh+(3,));kn[...,0]=9;best=np.full(sh,9.);bump=np.zeros(sh);Xd=X.copy()
        for kx,ky,R,dead in s.knots:
            dx,dy=X-kx,Y-ky;d=np.hypot(dx,dy*.86)/R;sf=1.15*R*np.exp(-(dy/(2.6*R))**2)*np.exp(-np.abs(dx)/(2.2*R));Xd-=np.sign(dx)*np.minimum(np.abs(dx),sf);bump+=.8*R*np.exp(-(d/1.7)**2)
            m=d<best;best=np.where(m,d,best);kn[m]=np.stack([dx/R,dy*.86/R,np.full(sh,R*(-1 if dead else 1))],-1)[m]
        px=s.pith[0]+s.tilt[0]*Y+.004*_n1(Y,s.seed+1,1.7);pz=s.pith[1]+s.tilt[1]*Y+.004*_n1(Y,s.seed+2,1.3)
        r=np.hypot(Xd-px,Z-pz)+.0016*_n2(X,Y,s.seed+3,9,2.2)+.0005*_n2(X,Y,s.seed+4,45,7)+bump
        return np.interp(r,s.cum,np.arange(len(s.cum))),kn,np.stack([Xd+s.seed*.37,Y,Z],-1)
class Build:
    def __init__(s): s.P=[];s.F=[];s.A={k:[] for k in('ring','saw','kind','kn','nl','gp')};s.n=0
    def grid(s,X,Y,Z,wood,kind,saw,flip=False,nails=None,axes=None):
        """render script"""
        ring,kn,gp=wood.attrs(X,Y,Z);m,n=X.shape;nl=np.zeros((m,n,3));nl[...,0]=1
        if nails is not None and len(nails):
            b=np.full((m,n),9.)
            for q,(nx,ny,sd) in enumerate(nails):
                dx,dy=X-nx,Y-ny;d=dx*dx+dy*dy;k=d<b;b=np.where(k,d,b);nl[k]=np.stack([dx,dy,np.full((m,n),sd)],-1)[k]
        P=np.stack([X,Y,Z],-1).reshape(-1,3);s.P.append(axes(P) if axes else P);q=np.arange(m*n).reshape(m,n)+s.n;f=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,4);s.F.append(f[:,::-1] if flip else f);s.n+=m*n
        for k,v in(('ring',ring),('saw',np.broadcast_to(saw,(m,n))),('kind',np.full((m,n),float(kind)))): s.A[k].append(v.reshape(-1))
        for k,v in(('kn',kn),('nl',nl),('gp',gp)): s.A[k].append(v.reshape(-1,3))
    def mesh(s,name,mat):
        me=_mesh(name,np.concatenate(s.P),np.concatenate(s.F),mat)
        for k,v in s.A.items():
            v=np.concatenate(v).astype(np.float32)
            if v.ndim==1: me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
            else: me.attributes.new(k,'FLOAT_VECTOR','POINT').data.foreach_set('vector',v.ravel())
        return me
def _mesh(name,P,F,mat,smooth=True,uv=None,mi=None):
    """render script"""
    P=np.asarray(P,np.float32);F=np.asarray(F,np.int32);k=F.shape[1];old=D.meshes.get(name)
    me=D.meshes.new(name);me.vertices.add(len(P));me.vertices.foreach_set('co',P.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32))
    for m in(mat if isinstance(mat,(list,tuple)) else[mat]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[F.ravel()].ravel())
    me.polygons.foreach_set('use_smooth',np.full(len(F),smooth));me.update(calc_edges=True);return me
def _inst(V,F,M,T):
    """render script"""
    N=len(T);V=np.asarray(V,float);V=np.broadcast_to(V,(N,)+V.shape[-2:]);P=np.einsum('nij,nvj->nvi',M,V)+T[:,None,:];F=np.asarray(F);return P.reshape(-1,3),(F[None]+np.arange(N)[:,None,None]*V.shape[1]).reshape(-1,F.shape[1])
def _rot(r,N,flat=0.0):
    """render script"""
    a=r.uniform(0,2*np.pi,N);t=r.normal(0,flat,N) if flat else np.arccos(r.uniform(-1,1,N));b=r.uniform(0,2*np.pi,N);c,s=np.cos,np.sin;O,I=np.zeros(N),np.ones(N)
    Z=lambda q:np.stack([np.stack([c(q),-s(q),O],-1),np.stack([s(q),c(q),O],-1),np.stack([O,O,I],-1)],1);X=np.stack([np.stack([I,O,O],-1),np.stack([O,c(t),-s(t)],-1),np.stack([O,s(t),c(t)],-1)],1);return Z(a)@X@Z(b)

class N:
    """render script"""
    def __init__(s,t,k): s.t,s.k=t,k
    def _m(s,op,b=None,c=None,rev=False):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op;L=[s,b,c] if not rev else [b,s,c]
        for i,v in enumerate(L):
            if v is None: continue
            if isinstance(v,N): s.t.links.new(v.k,n.inputs[i])
            else: n.inputs[i].default_value=v
        return N(s.t,n.outputs[0])
    def __add__(s,b): return s._m('ADD',b)
    __radd__=__add__
    def __mul__(s,b): return s._m('MULTIPLY',b)
    __rmul__=__mul__
    def __sub__(s,b): return s._m('SUBTRACT',b)
    def __rsub__(s,b): return s._m('SUBTRACT',b,rev=True)
    def __truediv__(s,b): return s._m('DIVIDE',b)
    def __pow__(s,b): return s._m('POWER',b)
    def __neg__(s): return s*-1
    def abs(s): return s._m('ABSOLUTE')
    def fract(s): return s._m('FRACT')
    def floor(s): return s._m('FLOOR')
    def sin(s): return s._m('SINE')
    def sqrt(s): return s._m('SQRT')
    def max(s,b): return s._m('MAXIMUM',b)
    def min(s,b): return s._m('MINIMUM',b)
    def lt(s,b): return s._m('LESS_THAN',b)
    def step(s,a,b,lo=0.,hi=1.):
        n=s.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP'
        if a>b: a,b,lo,hi=b,a,hi,lo
        for i,v in enumerate((a,b,lo,hi)): n.inputs[i+1].default_value=v
        s.t.links.new(s.k,n.inputs[0]);return N(s.t,n.outputs[0])
class Sh:
    def __init__(s,name):
        s.m=D.materials.new(name);s.t=s.m.node_tree
        if s.t is None: s.m.use_nodes=True;s.t=s.m.node_tree
        s.t.nodes.clear();f=s.t.nodes.new('NodeFrame');f.name='LOOK';s.out=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,k): return s.t.nodes.new('ShaderNode'+k)
    def l(s,a,b): s.t.links.new(a.k if isinstance(a,N) else a,b)
    def attr(s,name,vec=False): q=s.n('Attribute');q.attribute_name=name;return N(s.t,q.outputs['Vector' if vec else 'Fac'])
    def coord(s,k='Object'): return N(s.t,s.n('TexCoord').outputs[k])
    def sep(s,v): q=s.n('SeparateXYZ');s.l(v,q.inputs[0]);return [N(s.t,o) for o in q.outputs]
    def comb(s,*a):
        q=s.n('CombineXYZ')
        for i,v in enumerate(a): s.put(v,q.inputs[i])
        return N(s.t,q.outputs[0])
    def put(s,v,i):
        if isinstance(v,N): s.l(v,i)
        elif isinstance(v,tuple): i.default_value=(*v,1)
        else: i.default_value=v
    def noise(s,v,scale=(1,1,1),det=2.,rough=.5,dist=0.):
        q=s.n('VectorMath');q.operation='MULTIPLY';s.l(v,q.inputs[0]);q.inputs[1].default_value=scale;z=s.n('TexNoise');z.inputs['Scale'].default_value=1;z.inputs['Detail'].default_value=det;z.inputs['Roughness'].default_value=rough;z.inputs['Distortion'].default_value=dist;s.l(q.outputs[0],z.inputs['Vector']);return N(s.t,z.outputs[0])
    def rand(s,v): q=s.n('TexWhiteNoise');q.noise_dimensions='1D';s.l(v,q.inputs['W']);return N(s.t,q.outputs[0])
    def voro(s,v,scale,feat='F1'): q=s.n('TexVoronoi');q.feature=feat;q.inputs['Scale'].default_value=scale;s.l(v,q.inputs['Vector']);return N(s.t,q.outputs['Distance']),N(s.t,q.outputs['Color']) if feat=='F1' else None
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('Mix');q.data_type='RGBA';q.blend_type=mode;q.clamp_factor=True;s.put(f,q.inputs[0]);s.put(a,q.inputs[6]);s.put(b,q.inputs[7]);return N(s.t,q.outputs[2])
    def gain(s,col,g): return s.mix(1.,col,s.comb(g,g,g),'MULTIPLY')
    def bump(s,h,normal=None,strength=1.):
        q=s.n('Bump');q.inputs['Strength'].default_value=strength;q.inputs['Distance'].default_value=1.;s.l(h,q.inputs['Height'])
        if normal: s.l(normal,q.inputs['Normal'])
        return N(s.t,q.outputs[0])
    def bsdf(s,**k):
        q=s.n('BsdfPrincipled')
        for a,v in k.items(): s.put(v,q.inputs[a.replace('_',' ')])
        return N(s.t,q.outputs[0])
    def end(s,sh): s.l(sh,s.out.inputs[0]);return s.m
def _old(name): return D.materials.get('S17_k_'+name)
def wood_mat(board=True):
    """render script"""
    nm='pine_board' if board else 'pine_block'
    if _old(nm): return _old(nm)
    s=Sh('S17_k_'+nm);gp=s.attr('gp',1);ring=s.attr('ring');saw=s.attr('saw');kind=s.attr('kind');kx,ky,kR=s.sep(s.attr('kn',1));nx,ny,ns=s.sep(s.attr('nl',1))
    end=kind.step(1.4,1.6)
    big=s.noise(gp,(14,2.5,14),3);area=s.noise(gp,(60,18,60),2);wav=s.noise(gp,(500,14,500),2);fib=s.noise(gp,(3600,55,3600),3,.6);fine=s.noise(gp,(11000,260,11000),2,.6);pore=s.noise(gp,(2600,110,2600),1)
    rg=ring+(wav-.5)*.22;f=rg.fract();rn=s.rand(rg.floor());late=f.step(.46,.90)*f.step(1.,.965)*(rn*.6+.45)

    torn=area.step(.50,.68)*(1-end)
    c=s.mix(late,(.735,.515,.275),(.490,.225,.072));c=s.mix(big.step(.38,.66)*.45,c,(.70,.43,.19));c=s.gain(c,.80+fib*.28+fine*.14);c=s.mix(pore.step(.655,.70)*late*.7,c,(.20,.085,.03))
    c=s.mix(torn*fib.step(.42,.62)*.5,c,(.86,.68,.44))

    sv=s.comb(saw,0.,0.);n1=s.noise(sv,(95,1,1),1);n2=s.noise(sv,(260,1,1),0);ph=saw/.0033+n1*5.5;t=ph.fract();gr=(1-t.step(.0,.16)*.999)*.75+(t**1.6)*.45;gr=gr*(s.rand(ph.floor())*.9+.25);sc1=s.noise(sv,(1500,1,1),2,.7);deep=n2.step(.64,.74)
    amp=area.step(.30,.62,.35,1.);H=-(gr*amp*.00017)-deep*amp*.00034+(sc1-.5)*amp*(wav*.8+.2)*.00020;c=s.mix(deep*.38*amp,c,(.40,.21,.085));c=s.mix(gr*amp*.12+sc1.step(.60,.75)*amp*.16,c,(.42,.24,.10))
    H=H+late*.00006*(1-end)+(fib-.5)*.00010+(fine-.5)*.00004+torn*(fib-.5)*.00030

    e=s.noise(gp,(5200,5200,5200),2,.7);ec=s.mix(late,(.42,.245,.108),(.215,.085,.028));ec=s.gain(ec,.55+e*.85);c=s.mix(end,c,ec);H=H+end*(e-.5)*.00045

    kr=(kx*kx+ky*ky).sqrt();kw=s.noise(gp,(300,300,300),3);kv=s.noise(gp,(110,110,110),1);q=kr+(kw-.5)*.34+(kv-.5)*.45;R=kR.abs();dead=kR.lt(0.);ins=q.step(1.02,.94);an=s.t.nodes.new('ShaderNodeMath');an.operation='ARCTAN2';s.l(ky,an.inputs[0]);s.l(kx,an.inputs[1]);an=N(s.t,an.outputs[0])
    krg=((q+(kw-.5)*.25)*R/.00052).fract();kc=s.mix(krg.step(.35,.95)*.55,(.185,.066,.021),(.082,.027,.009));kc=s.mix(q.step(.45,.0)*.7,kc,(.05,.016,.006));kc=s.gain(kc,.65+kw*.7)
    halo=q.step(2.1,1.0)*(1-ins);c=s.mix(halo*.70,c,(.36,.125,.030));c=s.mix(ins,c,kc);bark=q.step(.90,.98)*q.step(1.12,1.03)*(dead*.75+.25);c=s.mix(bark,c,(.018,.009,.005))
    ck=((an*1.5+(kw-.5)*1.6+kR*900).sin().abs()).step(.085,.02)*q.step(.88,.60)*q.step(.0,.12);ck2=((an*.5+(kw-.5)*.9+kR*700).sin().abs()).step(.05,.012)*q.step(.98,.8);ck=ck.max(ck2);c=s.mix(ck,c,(.006,.003,.002));H=H*(1-ins*.6)-ck*.0011-bark*.00045+ins*.00022

    nd=(nx*nx+ny*ny).sqrt();ang=ns*6.2832;co=(ang+1.5708).sin();si=ang.sin();ux=nx+co*.0085;uy=ny+si*.0085;ur=(ux*ux+uy*uy).sqrt();side=(nx*co+ny*si).step(.0005,.0045);sm=((ur-.0142).abs()).step(.0011,.0002)*side;crush=(ur).step(.0144,.0135)*side
    pit=nd.step(.0058,.0034);H=H-sm*.00050-crush*.00022-pit*.00055;c=s.mix(sm*.55+pit*.45,c,(.27,.145,.062));c=s.mix(crush*.22,c,(.45,.33,.22))
    ro=.62+fib*.25-late*.10-halo*.24-ins*.22+end*.15-crush*.18
    if board:
        ox,oy,oz=s.sep(s.coord());up=oz.step(.004,.0055)*(1-kind.step(.3,.6));D_=None
        for (x0,y0),(x1,y1),w in PENCIL:
            dx,dy=x1-x0,y1-y0;L=math.hypot(dx,dy);dx/=L;dy/=L;a=(ox-x0)*dx+(oy-y0)*dy;d=((oy-y0)*dx-(ox-x0)*dy+((a*55+x0*90).sin()*.00022)).abs();k=d.step(w,w*.45)*a.step(-.0006,.001)*a.step(L+.0006,L-.001);D_=k if D_ is None else D_.max(k)
        g=s.noise(gp,(1500,1500,1500),3,.7);D_=D_*up*(g+(fib-.5)*.8-gr*amp*.25).step(.30,.52)*.88;c=s.mix(D_,c,(.040,.040,.046));ro=ro-D_*.22

        hd=s.noise(s.coord(),(5,4,5),4,.6);c=s.mix(hd.step(.56,.74)*fib.step(.40,.60)*.30*(1-end),c,(.30,.225,.145))
    nrm=s.bump(H);p=s.bsdf(Base_Color=c,Roughness=ro.max(.24).min(1.),Normal=nrm,Specular_IOR_Level=.35,Subsurface_Weight=.08,Subsurface_Scale=.0007)
    q=p.k.node;q.inputs['Subsurface Radius'].default_value=(1,.6,.32);return s.end(p)
PENCIL=[((-.250,.0520),(.254,.0462),.00042),((-.050,.0494),(.250,.0484),.00030),((.118,.0520),(.1330,.0300),.00045),((.1470,.0530),(.1330,.0300),.00045),((.030,-.115),(.066,-.150),.00050),((.066,-.113),(.031,-.149),.00050),((-.152,-.520),(-.108,-.523),.00040)]
def fibre_mat():
    """render script"""
    if _old('fibre'): return _old('fibre')
    s=Sh('S17_k_fibre');v=s.coord();a=s.noise(v,(2500,90,2500),2);b=s.noise(v,(150,150,150),1);c=s.mix(a.step(.45,.65),(.82,.62,.36),(.60,.335,.125));c=s.gain(c,.72+b*.55);p=s.bsdf(Base_Color=c,Roughness=.72,Specular_IOR_Level=.3);t=s.n('BsdfTranslucent');s.l(s.mix(.6,c,(.88,.68,.42)),t.inputs[0]);m=s.n('MixShader');m.inputs[0].default_value=.52;s.l(p,m.inputs[1]);s.l(t.outputs[0],m.inputs[2]);return s.end(m.outputs[0])
def dust_mat():
    if _old('dust'): return _old('dust')
    s=Sh('S17_k_dust');v=s.coord();a=s.voro(v,1900);b=s.noise(v,(900,900,900),3,.7);r=s.sep(a[1])[0];c=s.mix(r,(.82,.62,.36),(.62,.39,.17));c=s.gain(c,a[0].step(.8,.1,.8,1.05)*(.75+b*.5));p=s.bsdf(Base_Color=c,Roughness=.95,Normal=s.bump(b*.00005),Specular_IOR_Level=.2);t=s.n('BsdfTranslucent');s.l(c,t.inputs[0]);m=s.n('MixShader');m.inputs[0].default_value=.38;s.l(p,m.inputs[1]);s.l(t.outputs[0],m.inputs[2]);return s.end(m.outputs[0])
def resin_mat():
    if _old('resin'): return _old('resin')
    s=Sh('S17_k_resin');v=s.coord();b=s.noise(v,(700,700,700),3);p=s.bsdf(Base_Color=(.93,.52,.13),Roughness=b.step(.45,.75,.04,.22),IOR=1.52,Transmission_Weight=.86,Normal=s.bump(b*.00006));q=p.k.node;q.inputs['Subsurface Weight'].default_value=.0;return s.end(p)
def nail_mat():
    if _old('nail'): return _old('nail')
    s=Sh('S17_k_nail');v=s.coord();n=s.noise(v,(420,420,420),5,.65);w=s.noise(v,(3000,3000,500),2);ru=n.step(.56,.68);c=s.mix(w,(.40,.40,.41),(.56,.56,.56));c=s.mix(n.step(.40,.56)*.5,c,(.20,.195,.20));c=s.mix(ru*.8,c,(.115,.040,.014));p=s.bsdf(Base_Color=c,Metallic=1-ru*.85,Roughness=.27+w*.18+ru*.4,Normal=s.bump((w-.5)*.00005+(n-.5)*.00010));return s.end(p)
def brass_mat():
    if _old('brass'): return _old('brass')
    s=Sh('S17_k_brass');v=s.coord('Generated');o=s.coord();x,y,z=s.sep(o);r=(x*x+y*y).sqrt();oi=s.n('ObjectInfo');rnd=N(s.t,oi.outputs['Random']);q=s.n('VectorMath');q.operation='ADD';s.l(o,q.inputs[0]);s.l(s.comb(rnd,rnd*7,0.),q.inputs[1]);v=N(s.t,q.outputs[0])
    a=s.noise(v,(420,420,420),5,.62);b=s.noise(v,(1900,1900,1900),3,.6);scr=s.noise(v,(9000,300,2000),1);d,_=s.voro(v,620)
    ta=((a-.5)*2.2+r.step(.0034,.0054)*.55+rnd*.40).step(.25,.85);c=s.mix(ta,(.83,.585,.235),(.255,.135,.052));c=s.mix((a+rnd*.10).step(.66,.74)*.75,c,(.035,.026,.020));wear=z.step(.0021,.0029)*b.step(.35,.6);c=s.mix(wear*.6,c,(.90,.68,.32));c=s.mix((r.step(.0050,.00545)*b.step(.52,.6))*.8,c,(.42,.41,.40))
    ro=.17+ta*.27+b*.12-wear*.05+scr.step(.62,.7)*.12;return s.end(s.bsdf(Base_Color=c,Metallic=1-ta*.18,Roughness=ro,Normal=s.bump(d*.00016+(b-.5)*.00005+scr.step(.60,.72)*-.00001)))
def shank_mat():
    if _old('shank'): return _old('shank')
    s=Sh('S17_k_shank');v=s.coord();a=s.noise(v,(900,900,260),4,.6);ru=a.step(.55,.68);c=s.mix(ru,(.42,.41,.40),(.16,.062,.022));return s.end(s.bsdf(Base_Color=c,Metallic=1-ru*.7,Roughness=.32+ru*.4,Normal=s.bump((a-.5)*.00012)))
def velvet_mat():
    if _old('velvet'): return _old('velvet')
    s=Sh('S17_k_velvet');v=s.coord();a=s.noise(v,(1500,1500,1500),2);p=s.bsdf(Base_Color=s.mix(a,(.80,.74,.61),(.62,.54,.40)),Roughness=.8,Sheen_Weight=.5);t=s.n('BsdfTranslucent');t.inputs[0].default_value=(.85,.76,.6,1);m=s.n('MixShader');m.inputs[0].default_value=.4;s.l(p,m.inputs[1]);s.l(t.outputs[0],m.inputs[2]);return s.end(m.outputs[0])
def steel_mat():
    """render script"""
    if _old('forged'): return _old('forged')
    s=Sh('S17_k_forged');v=s.coord();u,w,_=s.sep(s.coord('UV'));a=s.noise(v,(150,150,150),6,.65);b=s.noise(v,(900,900,900),4,.65);d,cc=s.voro(v,430);big=s.noise(v,(38,38,38),3)
    pol=(u+(a-.5)*.05).step(.075,.018);ru=((a-.5)*2+(big-.5)*1.4+.5).step(.42,.78)*(1-pol);sc=s.sep(cc)[0].step(.60,.66)*big.step(.42,.58)*(1-ru)*(1-pol)
    c=s.mix(b,(.115,.108,.105),(.21,.20,.195));c=s.mix(sc,c,(.030,.031,.036));rc=s.mix(b.step(.35,.65),(.085,.026,.010),(.235,.085,.026));c=s.mix(ru,c,rc);c=s.mix(pol,c,(.60,.59,.575));c=s.mix(pol*b.step(.60,.70)*.7,c,(.16,.09,.05))
    dr=s.noise(s.comb(u,w,0.),(60,900,1),2);sl=s.noise(v,(2400,2400,2400),1);H=(a-.5)*.0007*(1-pol*.85)+ru*(b-.5)*.00065-ru*d*.0006+sc*.00012+pol*(dr-.5)*.000012-(b.step(.62,.72)*pol)*.00012
    ro=.46+b*.12+ru*.38-sc*.10;ro=ro*(1-pol)+pol*(.13+dr*.22);p=s.bsdf(Base_Color=c,Metallic=1-ru*.9,Roughness=ro,Normal=s.bump(H));return s.end(p)
def grip_mat():
    if _old('grip'): return _old('grip')
    s=Sh('S17_k_grip');v=s.coord();f=s.noise(v,(1500,45,1500),4,.6);g=s.noise(v,(300,14,300),2);a=s.noise(v,(45,45,45),5,.6);po=s.noise(v,(3800,130,3800),1);c=s.mix(g.step(.35,.65),(.080,.034,.014),(.032,.014,.007));c=s.mix(a.step(.55,.72)*.7,c,(.010,.007,.005));c=s.mix(a.step(.40,.30)*.5,c,(.19,.095,.042));cr=po.step(.66,.71);c=s.mix(cr,c,(.004,.003,.002));p=s.bsdf(Base_Color=c,Roughness=.30+a*.28+cr*.3,Coat_Weight=.18,Coat_Roughness=.28,Normal=s.bump((f-.5)*.0002-cr*.0004+(a-.5)*.0006));return s.end(p)
def bronze_mat():
    """render script"""
    if _old('bronze_raw'): return _old('bronze_raw')
    s=Sh('S17_k_bronze_raw');U,V,_=s.sep(s.coord('UV'));uv=s.comb(U,V,0.);fl=s.attr('flat')
    s1=s.noise(uv,(9,2600,1),2,.6);s2=s.noise(uv,(26,7000,1),2,.6);s3=s.noise(uv,(3,420,1),2);w=s.noise(uv,(2.2,5,1),2,.5);sm=s.noise(uv,(7,34,1),4,.6,.5);gr=s.noise(uv,(420,420,1),4,.65)
    st=s1*.6+s2*.4;c=s.mix(st.step(.38,.62),(.385,.255,.140),(.66,.465,.280));c=s.mix(s3.step(.52,.68)*.45,c,(.33,.205,.110));c=s.mix(w.step(.42,.70)*.30,c,(.40,.235,.135));hz=s.noise(uv,(5,11,1),5,.62);c=s.mix(hz.step(.50,.70)*.35,c,(.25,.165,.100))

    dw=None
    for u0 in WELD_U: d=(U-u0+(V*21).sin()*.0011).abs();dw=d if dw is None else dw.min(d)
    vb=(V-.034).abs();dw=dw.min(vb+fl*9);hn=dw+(gr-.5)*.004+(sm-.5)*.012
    c=s.mix(hn.step(.030,.012)*.45,c,(.50,.235,.085));c=s.mix(hn.step(.015,.009)*.55,c,(.30,.125,.115));c=s.mix(hn.step(.010,.0055)*.6,c,(.150,.105,.085))

    spots=None;hs=None
    for v0,p,o in((.248,.052,.011),(.086,.052,.031)):
        i=((U+o)/p).floor();j=s.rand(i+v0*99);k=s.rand(i+v0*57+.5);dx=((U+o)/p).fract()*p-p/2+(j-.5)*.016;dy=V-v0+(k-.5)*.007;r=(dx*dx+dy*dy).sqrt()+fl*9+(k.lt(.12))*9;a=r.step(.0034,.0026);hl=(r+(gr-.5)*.002).step(.0085,.0033);rim=((r-.0034).abs()).step(.0008,.0001);spots=a if spots is None else spots.max(a);hs=(hl,rim) if hs is None else (hs[0].max(hl),hs[1].max(rim))
    c=s.mix(hs[0]*.38,c,(.24,.125,.080));c=s.mix(spots*.45,c,(.44,.30,.18))

    cp=(sm+(s1-.5)*.35).step(.655,.735)*w.step(.36,.52);pk=hn.step(.0095,.0045)*hn.step(.0025,.0042)*gr.step(.42,.55);cp=(cp*gr.step(.36,.56)*.75).max(pk*.8);c=s.mix(cp,c,(.150,.118,.082))
    sc=s.noise(uv,(150,8,1),1).step(.72,.735)*w.step(.5,.62);dru=V.step(.022,.012)*gr.step(.35,.6)*.5
    H=(s1-.5)*.000030+(s2-.5)*.000018-spots*.00028+hs[1]*.00014+cp*.00006-sc*.00003;ro=.13+st.step(.30,.70)*.20+hz.step(.45,.70)*.13+w*.06+cp*.42+hn.step(.012,.004)*.16+spots*.1+dru
    p=s.bsdf(Base_Color=c,Metallic=1-cp*.9,Roughness=ro.min(.95),Normal=s.bump(H),Anisotropic=.62);tg=s.n('Tangent');tg.direction_type='UV_MAP';tg.uv_map='UVMap';s.l(tg.outputs[0],p.k.node.inputs['Tangent']);return s.end(p)
WELD_U=(1.10,3.10)
def weld_mat():
    if _old('weld'): return _old('weld')
    s=Sh('S17_k_weld');v=s.coord();a=s.noise(v,(260,260,260),4,.6);b=s.noise(v,(1500,1500,1500),3);c=s.mix(a.step(.38,.62),(.60,.36,.165),(.235,.115,.070));c=s.mix(b.step(.62,.70)*.7,c,(.03,.022,.018));return s.end(s.bsdf(Base_Color=c,Metallic=.95,Roughness=.30+a*.25,Normal=s.bump((b-.5)*.00012)))

_R=random.Random(1705)
def _nails():
    """render script"""
    r=random.Random(8);L=[]
    cy=[(-.94,-.78),(-.53,-.37),(-.03,.13),(.42,.58),(.80,.96)]
    for sx in(1,-1):
        for i in range(9):
            y=-.93+i*.2325+r.gauss(0,.006);x=sx*(.2685+r.gauss(0,.0016));L.append((x,y,'cleat' if any(a<y<b for a,b in cy) else 'miss',r.random()))
    ed=(-.262,-.0588,.0828,.1926,.262)
    for by in BATTENS:
        for i in range(4):
            a,b=ed[i],ed[i+1]
            for u in((.13,.5,.87) if b-a>.18 else(.2,.8)): L.append((a+(b-a)*u+r.gauss(0,.004),by+r.uniform(-.013,.013),r.choice(('batten','batten','batten','proud','clinch')),r.random()))
    L+=[(.122,-.052,'bent',.31),(.128,-.066,'miss',.77),(-.021,.338,'bent',.62),(.236,-.262,'miss',.12)]
    return L
NAILS=_nails()
def _woods():
    k=lambda *a:a
    A=Wood(11,(-.150,-.071),(.012,.010),[(-.112,-.395,.0125,1),(-.226,.310,.0085,0),(-.105,.560,.0065,1),(-.170,.800,.0110,0)],.0036,(-.16,.33))
    B=Wood(23,(.034,-.098),(-.010,-.014),[(.018,-.196,.0098,0),(-.030,.260,.0070,1),(.050,-.660,.0125,1),(.031,.610,.0045,0)],.0030,(.03,-.36))
    C=Wood(37,(.030,-.030),(.006,.012),[(.146,.092,.0110,1),(.108,-.330,.0060,0),(.160,-.780,.0088,1),(.120,.520,.0095,0)],.0027,(.13,.31))
    E=Wood(53,(.262,-.062),(-.008,.006),[(.238,-.028,.0060,1),(.222,.420,.0090,0),(.250,-.520,.0075,0)],.0040,(.23,.40))
    return A,B,C,E
WOODS=_woods()
def _pi(x): return np.searchsorted(np.array(SEAMS),x)
_WP=[(-.166,.0,.0,.0006,.012),(.012,-.0009,.0010,-.0006,-.010),(.138,-.0002,-.0008,.0005,.016),(.234,-.0012,.0009,.0004,-.012)]
def top_z(x,y):
    """render script"""
    x,y=np.asarray(x,float),np.asarray(y,float);p=_pi(x);W=np.array(_WP)[p];u=(x-W[...,0])/.10
    return TOP-.0003+W[...,1]+W[...,2]*.7*(np.cos(y*3.1+p*1.7)-1)*.5+W[...,3]*(u*u-1)*.8*np.sign(W[...,3])*0.5+W[...,4]*.055*(x-W[...,0])*y/.5+.00012*_n2(x,y,77,60,12)
def _cols(w,fine=True):
    e=[0,.00035,.0009,.0018,.0032,.0052] if fine else [0,.0008,.0025,.006];n=max(2,int((w-2*e[-1])/(.0030 if fine else .0045)));return np.concatenate([e[:-1],np.linspace(e[-1],w-e[-1],n+1),[w-q for q in e[-2::-1]]])/w
SPLIT_SIDES=[]
def _plank(B,wood,fl,fr,nails,ny,kind0=0):
    y=np.linspace(-HY,HY,ny);y=y+0;yl,yr=fl(y),fr(y)
    chip=lambda s:np.maximum(0,_n1(y,s,190))**2*.0011+np.maximum(0,_n1(y,s+1,40)-.35)*.0022+.00022*np.abs(_n1(y,s+2,390))
    cl,cr=[chip(wood.seed+60+k)*(.25 if f in SPLIT_SIDES else 1) for k,f in((0,fl),(4,fr))]
    def face(z_of,fine,flip,xs):
        w0=float(np.mean(yr-yl));u=_cols(w0,fine);X=yl[:,None]+(yr-yl)[:,None]*u[None];Y=np.repeat(y[:,None],len(u),1);xm=(X*.999+(yl+yr)[:,None]/2*.001);Z=z_of(xm,Y);d=np.minimum(X-yl[:,None],yr[:,None]-X);c=np.where(u[None]<.5,cl[:,None],cr[:,None]);Z=Z-xs*np.clip(1-d/(.0007+c*2),0,1)**1.6*(.00025+c)
        sw=Y+(X-wood.saw[0])**2/(2*wood.saw[1])+(0 if xs>0 else .37);B.grid(X,Y,Z,wood,kind0,sw,flip,nails if xs>0 else None);return X[:,0],Z[:,0],X[:,-1],Z[:,-1]
    zb=lambda x,yy:top_z(x,yy)-TH+.0002*_n2(x,yy,wood.seed+9,40,9)
    a=face(top_z,True,True,1);b=face(zb,False,False,-1)
    for (xt,zt,xb,zb_,fp,sd) in((a[0],a[1],b[0],b[1],True,1),(a[2],a[3],b[2],b[3],False,2)):
        t=np.array([0,.03,.10,.25,.45,.65,.85,.96,1.]);X=xt[:,None]*(1-t)+xb[:,None]*t;Z=zt[:,None]*(1-t)+zb_[:,None]*t;Y=np.repeat(y[:,None],len(t),1);X=X+(1 if fp else -1)*np.sin(np.pi*t)[None]*(.0002+.0004*np.abs(_n2(Y,Z,sd+wood.seed,30,90)))
        B.grid(X,Y,Z,wood,1,Y+(Z+.03)**2/.24+sd,not fp)
    for i,fp in((0,True),(-1,False)):
        u=_cols(float(np.mean(yr-yl)),True);X0=yl[i]+(yr-yl)[i]*u;Y0=np.full(len(u),y[i]);z1=top_z(X0*.999+(yl+yr)[i]/2*.001,Y0);z0=zb(X0,Y0);d=np.minimum(u,1-u)*(yr-yl)[i];c=np.where(u<.5,cl[i],cr[i]);r=np.clip(1-d/(.0007+c*2),0,1)**1.6*(.00025+c);z1=z1-r;z0=z0+r
        t=np.linspace(0,1,9);Z=z1[:,None]*(1-t)+z0[:,None]*t;X=np.repeat(X0[:,None],9,1);Y=np.repeat(Y0[:,None],9,1)+np.sign(y[i])*-1*np.sin(np.pi*t)[None]*.0004*(1+_n2(X,Z,wood.seed+i,400,500));B.grid(X,Y,Z,wood,2,X*.8+Z*.25,not fp)
def _block(B,wood,lo,hi,long='y',cell=.004,nails=None,warp=.0006):
    """render script"""
    lo,hi=np.array(lo,float),np.array(hi,float)
    if long=='x': ax=lambda P:np.stack([P[:,1],-P[:,0],P[:,2]],-1);lo,hi=np.array([-hi[1],lo[0],lo[2]]),np.array([-lo[1],hi[0],hi[2]])
    else: ax=None
    s=wood.seed;g=lambda a,b:np.linspace(a,b,max(4,int((b-a)/cell)+1))
    def pt(X,Y,Z):
        ex=np.minimum(np.minimum(X-lo[0],hi[0]-X)+np.minimum(Z-lo[2],hi[2]-Z),.002)/.002;k=(1-ex)*.0007*(1+_n1(Y,s+5,160));cx,cz=(lo[0]+hi[0])/2,(lo[2]+hi[2])/2
        return X-np.sign(X-cx)*k+warp*_n1(Y,s+6,6),Y+.0004*_n2(X,Z,s+8,300,300)*((np.abs(Y-lo[1])<1e-6)|(np.abs(Y-hi[1])<1e-6)),Z-np.sign(Z-cz)*k
    x,y,z=g(lo[0],hi[0]),g(lo[1],hi[1]),g(lo[2],hi[2])
    for zz,fp in((hi[2],True),(lo[2],False)): Y,X=np.meshgrid(y,x,indexing='ij');X,Y,Z=pt(X,Y,np.full(X.shape,zz));B.grid(X,Y,Z,wood,0,Y+X*X/.5+s,fp,nails if fp else None,ax)
    for xx,fp in((lo[0],True),(hi[0],False)): Y,Z=np.meshgrid(y,z,indexing='ij');X,Y,Z=pt(np.full(Y.shape,xx),Y,Z);B.grid(X,Y,Z,wood,1,Y+Z*Z/.3+s,not fp,None,ax)
    for yy,fp in((lo[1],True),(hi[1],False)): X,Z=np.meshgrid(x,z,indexing='ij');X,Y,Z=pt(X,np.full(X.shape,yy),Z);B.grid(X,Y,Z,wood,2,X+Z*.3,not fp,None,ax)
def _tube(P,rad,seg=12,sq=0.,ph=0.):
    """render script"""
    P=np.asarray(P,float);P=np.concatenate([P[:1],P,P[-1:]]);rad=np.broadcast_to(np.asarray(rad,float),(len(P)-2,));rad=np.concatenate([[1e-5],rad,[1e-5]]);T=np.zeros_like(P);Q=P[1:-1];T[1:-1]=np.gradient(Q,axis=0);T[0]=T[1];T[-1]=T[-2];T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    up=np.cross(T[0],[0,0,1.]);up=up if np.linalg.norm(up)>.1 else np.array([1.,0,0]);V=[];a=np.arange(seg)*2*np.pi/seg+ph;k=1/np.maximum(np.abs(np.cos(a-ph)),np.abs(np.sin(a-ph)));k=1+(k-1)*sq
    for i in range(len(P)): up=up-T[i]*np.dot(up,T[i]);up/=np.linalg.norm(up)+1e-12;w=np.cross(T[i],up);V.append(P[i]+rad[i]*k[:,None]*(np.cos(a)[:,None]*up+np.sin(a)[:,None]*w))
    q=np.arange(len(P)*seg).reshape(-1,seg);r=np.roll(q,-1,1);F=np.stack([q[:-1],r[:-1],r[1:],q[1:]],-1).reshape(-1,4);return np.concatenate(V),F
class Bag:
    def __init__(s): s.P=[];s.F=[];s.n=0;s.m=[]
    def add(s,V,F,m=0): s.P.append(np.asarray(V,float));s.F.append(np.asarray(F)+s.n);s.n+=len(V);s.m+=[m]*len(F)
    def mesh(s,name,mat,smooth=True): return _mesh(name,np.concatenate(s.P),np.concatenate(s.F),mat,smooth,mi=s.m)
def _nail(G,p,ax,L=.040,bend=None,rnd=None):
    """render script"""
    r=rnd or _R;ax=Vector(ax).normalized();p=Vector(p);pts=[];q=p.copy();n=22;d=ax.copy()
    s1=ax.orthogonal().normalized();cr=r.uniform(-.0009,.0009)
    if bend:
        pts=[Vector(b) for b in bend]
    else: pts=[p+ax*(L*i/n)+s1*cr*math.sin(math.pi*i/n*1.3) for i in range(n+1)]
    N_=len(pts);rad=[.00125*(1+(.05 if 1<=i<=6 and i%2 else 0)) for i in range(N_)];rad[-1]=.0002;rad[-2]=.0009 if N_>8 else rad[-2]
    V,F=_tube([tuple(x) for x in pts],rad,10,.0);G.add(V,F)
    a=(pts[0]-pts[1]).normalized();b=a.orthogonal().normalized();c=a.cross(b);V=[];prof=[(.0,-.0002),(.0030,-.0001),(.0032,.0002),(.0032,.0007),(.0029,.00105),(.0014,.00112),(.0,.0011)];tx,ty=r.gauss(0,.05),r.gauss(0,.05);fl=r.uniform(0,6.28)
    for R_,h in prof:
        for k in range(20): t=k*math.pi/10;R2=R_*(1+.05*math.cos(t-fl)+.02*math.sin(3*t+fl));V.append(pts[0]+b*(R2*math.cos(t))+c*(R2*math.sin(t))+a*(h+tx*R2*math.cos(t)+ty*R2*math.sin(t)+(.00006 if (k+int(R_*4000))%2 else 0)))
    q=np.arange(len(prof)*20).reshape(-1,20);rr=np.roll(q,-1,1);G.add([tuple(v) for v in V],np.stack([q[:-1],rr[:-1],rr[1:],q[1:]],-1).reshape(-1,4))
def upgrade_board(ledger=False,bite=None,sawdust=True,ny=781):
    """render script"""
    ob=_ob('PINE_BOARD');root=ob.parent;edge=.2587 if ledger else HX-.0006;A,B_,C,E=WOODS
    J=[lambda y,i=i,s=s:_joint(i,y)[0]+s*_joint(i,y)[1]/2 for i in range(4) for s in(-1,1)]
    def right(y): x=edge-.0004*(1+_n1(y,91,4))-.00015*np.abs(_n1(y,92,300));return x-(0 if bite is None else .0036*np.exp(-((y-bite)/.0062)**4)*(.85+.25*_n1(y,93,900)))
    left=lambda y:-HX+.0005*(1+_n1(y,94,4))
    SPLIT_SIDES[:]=[J[6],J[7]]
    pr=[(A,left,J[6]),(A,J[7],J[0]),(B_,J[1],J[2]),(C,J[3],J[4]),(E,J[5],right)];nl=[(x,y,sd) for x,y,k,sd in NAILS if x<edge];G=Build()
    for w,a,b in pr: m0,m1=float(np.mean(a(np.linspace(-1,1,50)))),float(np.mean(b(np.linspace(-1,1,50))));_plank(G,w,a,b,[n for n in nl if m0-.02<n[0]<m1+.02],ny)
    ob.data=G.mesh('PINE_BOARD_K',wood_mat(True))

    G=Build();r=np.random.RandomState(4)
    for i,y in enumerate(BATTENS): zz=float(np.min(top_z(np.linspace(-.25,.25,60),np.full(60,y))))-TH;_block(G,Wood(70+i,(.02*(i-1),-.05+.02*i),(0,0),[(-y+.004,.09-.13*i,.007,1)],.0032),(-.252+.006*r.rand(),y-.022,zz-.0185),(.246+.008*r.rand(),y+.023,zz-.0003),'x')
    _add('BOARD_BATTENS',G.mesh('BOARD_BATTENS_K',wood_mat(False)),root,ob)
    cl=_ob('BOARD_CLEATS')
    if cl:
        G=Build()
        for s in(-1,1):
            for i,(a,b) in enumerate(((-.94,-.78),(-.53,-.37),(-.03,.13),(.42,.58),(.80,.96))):
                if ledger and s>0: continue
                d=r.uniform(-.006,.006,2);x0,x1=(.2615,.2842) if s>0 else(-.2842,-.2615);zt=.289-TH-.00015+float(np.min(top_z(np.full(40,s*.27),np.linspace(a,b,40))));_block(G,Wood(80+i+5*(s>0),(s*.25,.20+.03*i),(0,0),[(s*.274,(a+b)/2+.03,.006,1)] if i%2 else [],.0036),(x0,a+d[0],.242+r.uniform(-.002,.002)),(x1,b+d[1],zt),'y',.003)
        if ledger: _block(G,Wood(97,(.30,.20),(.004,0),[(.272,-.36,.006,1),(.275,.25,.007,0)],.0033),(.2612,-.974,.262),(.2862,.974,.2965),'y',.003)
        cl.data=G.mesh('BOARD_CLEATS_K',wood_mat(False))

    G=Bag();rr=random.Random(21)
    for x,y,k,sd in NAILS:
        if x>=edge:
            if not ledger or k!='cleat': continue
        z=float(top_z(x,y))-.0004;t=lambda s:rr.gauss(0,s)
        if k=='bent':
            a=sd*6.28;c,s=math.cos(a),math.sin(a);h=.0023;P=[(x-c*l,y-s*l,z+zz) for l,zz in((-.021,h+.0012),(-.019,h+.0009),(-.015,h),(-.010,h-.0004),(-.006,h-.0002),(-.003,h),(-.0012,h-.0004),(-.0003,h-.0013),(0,0),(.0001,-.004),(.0002,-.012))];_nail(G,None or P[0],(0,0,-1),bend=P,rnd=rr);continue
        up={'proud':.0021}.get(k,rr.choice((0.,.0001,.0004)));ax=(t(.05),t(.05),-1);p=(x,y,z+up)
        if k=='clinch':
            a=rr.uniform(0,6.28);zz=z-TH-.0187;b=[(x,y,z+(zz-z)*i/8) for i in range(9)]+[(x+math.cos(a)*l,y+math.sin(a)*l,zz-h) for l,h in((.0005,.0010),(.0013,.0017),(.0028,.0019),(.005,.0016),(.0068,.0011))];_nail(G,p,ax,bend=b,rnd=rr);continue
        _nail(G,p,ax,.040+(.004 if k=='batten' else 0),rnd=rr)
    na=_add('BOARD_NAILS',G.mesh('BOARD_NAILS_K',nail_mat()),root,ob)
    _splinters(root,ob,right);_resin(root,ob)
    if sawdust: _board_dust(root,ob,edge)
    return ob
def _strips(r,base,dirn,up,L,w,th,curl,seg=6):
    """render script"""
    N_=len(base);t=np.linspace(0,1,seg+1);side=np.cross(dirn,up);side/=np.linalg.norm(side,axis=1)[:,None]+1e-9;ww=w[:,None]*np.where(t<.12,.55+t*3.7,(1-(t-.12)/.88)**.6)[None]+1e-5;wob=np.cumsum(r.normal(0,.045,(N_,seg+1)),1)*L[:,None]*.16;wob[:,0]=0
    C=base[:,None]+dirn[:,None]*(t[None,:,None]*L[:,None,None])+up[:,None]*((curl[:,None]*t[None]**2*L[:,None])[...,None])+side[:,None]*wob[...,None];a=C-side[:,None]*ww[...,None]/2;b=C+side[:,None]*ww[...,None]/2;c=C+up[:,None]*(th[:,None]*(1-t[None]*.7))[...,None]
    P=np.stack([a,c,b],2).reshape(-1,3);q=np.arange(N_*(seg+1)*3).reshape(N_,seg+1,3);F=[np.stack([q[:,:-1,i],q[:,:-1,j],q[:,1:,j],q[:,1:,i]],-1).reshape(-1,4) for i,j in((0,1),(1,2),(2,0))];return P,np.concatenate(F)
def _splinters(root,ob,right):
    r=np.random.RandomState(12);G=Bag();fz=Bag()
    def edge_x(i,side,y): a,b=_joint(i,y);return a+side*b/2
    def put(bag,x,y,side,L,w,th,curl,out,seg):
        n=len(x);dy=np.where(r.rand(n)<.5,-1.,1.);d=np.stack([-side*out,dy,np.zeros(n)],-1);d/=np.linalg.norm(d,axis=1)[:,None];up=np.stack([-side*r.uniform(0,.8,n),np.zeros(n),np.ones(n)],-1);up/=np.linalg.norm(up,axis=1)[:,None];z=top_z(x+side*.002,y)-r.uniform(.0001,.0016,n);bag.add(*_strips(r,np.stack([x,y,z],-1),d,up,L,w,th,curl,seg))
    for i in range(5):
        for side in(-1,1):
            if i==4 and side==1: continue
            f=(lambda y:right(y)) if i==4 else (lambda y,i=i,side=side:edge_x(i,side,y));lo,hi=(-.96,-.32) if i==3 else(-.965,.965);k=(hi-lo)/1.93;sd=-1. if i==4 else float(side)

            n=int(46*k);y=r.uniform(lo,hi,n);put(G,f(y),y,sd,np.exp(r.normal(-4.35,.65,n)).clip(.004,.055),r.uniform(.00025,.0011,n),r.uniform(.00006,.0003,n),r.uniform(-.02,.16,n),r.uniform(.01,.10,n),9)

            n=int(2200*k);c=r.uniform(lo,hi,60);y=np.clip(np.where(r.rand(n)<.6,c[r.randint(0,60,n)]+r.normal(0,.006,n),r.uniform(lo,hi,n)),lo,hi);put(fz,f(y),y,sd,np.exp(r.normal(-6.3,.55,n)).clip(.0006,.007),r.uniform(.00004,.00014,n),r.uniform(.00001,.00004,n),r.uniform(-.1,.7,n),r.uniform(.1,1.3,n),4)

    for s in(-1,1):
        n=2600;x=r.uniform(-HX+.002,right(np.array([.9]))[0]-.002,n);low=r.rand(n)<.7;z=top_z(x,np.full(n,s*HY))-np.where(low,TH-r.exponential(.0012,n).clip(0,.01),r.uniform(0,TH,n));d=np.stack([r.normal(0,.35,n),np.full(n,float(s)),np.where(low,-r.uniform(0,.8,n),r.normal(0,.3,n))],-1);d/=np.linalg.norm(d,axis=1)[:,None];u=np.cross(d,r.normal(0,1,(n,3)));u/=np.linalg.norm(u,axis=1)[:,None];L=np.exp(r.normal(-6.0,.6,n)).clip(.0008,.011);fz.add(*_strips(r,np.stack([x,np.full(n,s*(HY-.0006)),z],-1),d,u,L,r.uniform(.00005,.0002,n),r.uniform(.00001,.00005,n),r.uniform(-.3,.5,n),4))

    n=5200;y=r.uniform(-.965,.965,n);x=r.uniform(-.27,.255,n);K=[k for w in WOODS for k in w.knots];m=r.rand(n)<.35;q=r.randint(0,len(K),n);kk=np.array(K);an=r.uniform(0,6.28,n);x=np.where(m,kk[q,0]+np.cos(an)*kk[q,2]*r.uniform(1,2,n),x);y=np.where(m,kk[q,1]+np.sin(an)*kk[q,2]*r.uniform(1,3,n),y);ok=np.ones(n,bool)
    for i in range(4): a,b=_joint(i,y);ok&=np.abs(x-a)>b/2+.0005
    x,y=x[ok].clip(-.27,.255),y[ok];n=len(x);top=r.rand(n)<.5;s=np.where(top,1.,-1.);z=top_z(x,y)-np.where(top,.00005,TH-.00005);d=np.stack([r.normal(0,.12,n),r.choice([-1.,1.],n),np.zeros(n)],-1);u=np.zeros((n,3));u[:,2]=s;fz.add(*_strips(r,np.stack([x,y,z],-1),d,u,np.exp(r.normal(-5.9,.5,n)).clip(.0008,.009),r.uniform(.00004,.00018,n),r.uniform(.00001,.00004,n),r.uniform(.05,.6,n)*np.where(top,.45,1.),4))
    _add('BOARD_SPLINTERS',G.mesh('BOARD_SPLINTERS_K',fibre_mat()),root,ob);_add('BOARD_FUZZ',fz.mesh('BOARD_FUZZ_K',fibre_mat()),root,ob)
def _dome(seg=14,rings=5):
    V=[(math.cos(a*2*math.pi/seg)*math.cos(e),math.sin(a*2*math.pi/seg)*math.cos(e),math.sin(e)) for e in np.linspace(-.35,math.pi/2-.01,rings+1) for a in range(seg)];q=np.arange(len(V)).reshape(-1,seg);r=np.roll(q,-1,1);return np.array(V),np.stack([q[:-1],r[:-1],r[1:],q[1:]],-1).reshape(-1,4)
def _resin(root,ob):
    r=np.random.RandomState(5);V,F=_dome(20,8);T=[];S=[]
    for w in WOODS:
        for kx,ky,R,dead in w.knots:
            for s in(1,-1):
                for _ in range(r.randint(3,9)): a=r.uniform(0,6.28);d=R*r.uniform(.8,1.5);z=.0004+.0014*r.rand()**2;T.append((kx+math.cos(a)*d,ky+math.sin(a)*d*1.2,s));S.append((z*r.uniform(1,1.5),z*r.uniform(1.1,2.6),z*r.uniform(.5,.85)))
    for _ in range(150): w=WOODS[r.randint(4)];T.append((r.uniform(-.27,.25),r.uniform(-.96,.96),r.choice([1,-1])));z=.0002+.0006*r.rand()**2;S.append((z,z*r.uniform(1,4),z*.6))
    T=np.array(T);S=np.array(S);n=len(T);ok=np.ones(n,bool)
    for i in range(4): a,b=_joint(i,T[:,1]);ok&=np.abs(T[:,0]-a)>b/2+S[:,0]
    T,S=T[ok],S[ok];n=len(T);z=top_z(T[:,0],T[:,1])-np.where(T[:,2]>0,.00005,TH-.00005);M=np.zeros((n,3,3));M[:,0,0]=S[:,0]*T[:,2];M[:,1,1]=S[:,1];M[:,2,2]=S[:,2]*T[:,2]
    lob=1+.10*np.sin(np.arctan2(V[:,1],V[:,0])[None]*3+r.uniform(0,6,(n,1)))+.06*np.sin(np.arctan2(V[:,1],V[:,0])[None]*5+r.uniform(0,6,(n,1)));VV=np.stack([V[None,:,0]*lob,V[None,:,1]*lob,np.broadcast_to(V[:,2],(n,len(V)))],-1)
    _add('BOARD_RESIN',_mesh('BOARD_RESIN_K',*_inst(VV,F,M,np.stack([T[:,0],T[:,1],z],-1)),resin_mat()),root,ob)
def _grains(r,P,size,flat=.5):
    """render script"""
    n=len(P);t=np.linspace(-1,1,4);l=size*r.uniform(.6,2.2,n);w=size*r.uniform(.25,.7,n);c=r.uniform(-.5,.9,n)*l;V=np.zeros((n,8,3))
    for i,q in enumerate(t):
        k=1-.45*abs(q)*r.rand(n)
        for j,sg in enumerate((-1,1)): V[:,i*2+j,0]=q*l;V[:,i*2+j,1]=sg*w*k;V[:,i*2+j,2]=c*(q*q-.4)*.7+sg*w*r.uniform(-.3,.3,n)
    M=_rot(r,n,flat);W=np.einsum('nij,nvj->nvi',M,V);low=W[:,:,2].min(1);T=P.copy();T[:,2]-=low*.85;return _inst(V,[(0,1,3,2),(2,3,5,4),(4,5,7,6)],M,T)
def _size(r,n): return np.exp(r.normal(-8.25,.45,n)).clip(.00012,.0011)
def _board_dust(root,ob,edge):
    r=np.random.RandomState(9);X,Y=[],[]
    n=9000;y=r.uniform(-.965,.965,n);i=r.randint(0,4,n);x=np.empty(n)
    for k in range(4): m=i==k;a,b=_joint(k,y[m]);sg=r.choice([-1,1],m.sum());x[m]=a+sg*(b/2+.0008+np.abs(r.normal(0,.007,m.sum())))
    X.append(x);Y.append(y)
    n=5000;X.append(r.uniform(-.27,edge-.003,n));Y.append(r.uniform(-.968,.968,n))
    for sx in(-1,1):
        for sy in(-1,1): n=1700;a=r.exponential(.020,n);b=r.exponential(.028,n);X.append(sx*(HX-.004-a));Y.append(sy*(HY-.004-b))
        n=2200;X.append(sx*(HX-.004-r.exponential(.004,n)));Y.append(r.uniform(-.96,.96,n)+0)
    for nx,ny_,k,sd in NAILS: n=45;a=r.uniform(0,6.28,n);d=.004+r.exponential(.004,n);X.append(nx+np.cos(a)*d);Y.append(ny_+np.sin(a)*d)
    x,y=np.concatenate(X),np.concatenate(Y);cl=_n2(x,y,88,70,40)+.5*_n2(x,y,89,260,190);ok=(cl>-.25)&(np.abs(x+.0085)<edge+.0075)&(np.abs(y)<.972)&(x>-.273)
    for k in range(4): a,b=_joint(k,y);ok&=np.abs(x-a)>b/2+.0004
    x,y=x[ok],y[ok];P=np.stack([x,y,top_z(x,y)-.00004],-1);_add('BOARD_SAWDUST',_mesh('BOARD_SAWDUST_K',*_grains(r,P,_size(r,len(P)),.35),dust_mat(),False),root,ob)
def hollow_dust(amount=1.0,floor=True):
    """render script"""
    iw=_ob('CASKET_INNER_WALL');root=iw.parent;r=np.random.RandomState(14);G=[]
    if floor:
        for k in range(4):
            n=int(2600*amount*(.4 if k==3 else 1));y=r.uniform(-.93,-.32 if k==3 else .93,n);a,b=_joint(k,y);keep=r.rand(n)<b/.0026;G.append(np.stack([a+r.normal(0,.007,n),y],-1)[keep])
        for sx in(-1,1):
            for sy in(-1,1): n=int(1500*amount);G.append(np.stack([sx*(.262-r.exponential(.016,n)),sy*(.955-r.exponential(.030,n))],-1))
            n=int(1700*amount);G.append(np.stack([sx*(.264-r.exponential(.005,n)),r.uniform(-.94,.94,n)],-1))
        q=np.concatenate(G);hit=[(i,h[1].z) for i,(x,y) in enumerate(q) for h in[iw.ray_cast(Vector((x,y,.10)),Vector((0,0,-1)))] if h[0]];q=np.array([(q[i][0],q[i][1],z) for i,z in hit])
        dr=lambda x,y:np.clip((.0075*np.exp(-np.hypot((.266-np.abs(x))/.030,(.962-np.abs(y))/.045)**1.3)*(1+.5*_n2(x,y,61,60,45)))-.0011,-.0006,.02);q[:,2]+=np.maximum(0,dr(q[:,0],q[:,1]))
        P,F=_grains(r,q,_size(r,len(q))*1.15,.6);_add('HOLLOW_SAWDUST',_mesh('HOLLOW_SAWDUST_K',P,F,dust_mat(),False),root,iw)
        B=Bag();m=46
        for sx in(-1,1):
            for sy in(-1,1):
                a=np.linspace(0,.11,m);X,Y=np.meshgrid(sx*(.274-a),sy*(.972-a*1.45),indexing='ij');Z=np.array([(lambda h:h[1].z if h[0] else .03)(iw.ray_cast(Vector((float(x),float(y),.10)),Vector((0,0,-1)))) for x,y in zip(X.ravel(),Y.ravel())]).reshape(m,m);Z=Z+dr(X,Y)+.0002*_n2(X,Y,63,900,900);idx=np.arange(m*m).reshape(m,m);f=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1).reshape(-1,4);B.add(np.stack([X,Y,Z],-1).reshape(-1,3),f if sx*sy>0 else f[:,::-1])
        _add('HOLLOW_DRIFTS',B.mesh('HOLLOW_DRIFTS_K',dust_mat()),root,iw)

def _tack(v):
    """render script"""
    r=np.random.RandomState(300+v);G=Bag();seg=48;fa=[(r.uniform(0,6.28),r.uniform(.2,.95)) for _ in range(15)];pr=[]
    out=[(math.sin(t)/math.sin(1.02),(math.cos(t)-math.cos(1.02))/(1-math.cos(1.02))) for t in np.linspace(.03,1.02,13)];prof=[(.0055*a,.0005+.0026*b) for a,b in out]+[(.00552,.00035),(.00545,.00012),(.0052,.0001),(.0049,.0006),(.0036,.0017),(.0012,.0025)];V=[];cr=(r.uniform(0,6.28),r.uniform(.02,.05))
    for i,(R,z) in enumerate(prof):
        for k in range(seg):
            a=k*2*math.pi/seg;x,y=R*math.cos(a),R*math.sin(a);zz=z
            if i<13:
                for fa_,fr in fa: d=math.hypot(x-.0052*fr*math.cos(fa_),y-.0052*fr*math.sin(fa_));zz-=.00016*max(0,1-(d/.00145)**2)
            o=1+cr[1]*math.cos(a-cr[0])+.012*math.sin(5*a+v);V.append((x*o,y*o,zz+(.00035*math.cos(a-cr[0]-1)*(R/.0055)**3 if v%2 else 0)))
    q=np.arange(len(V)).reshape(-1,seg);rr=np.roll(q,-1,1);G.add(V,np.stack([q[:-1],q[1:],rr[1:],rr[:-1]],-1).reshape(-1,4),0)
    t=np.linspace(0,1,14);b=r.uniform(-.0006,.0006,2)*(3 if v==3 else 1);P=np.stack([b[0]*t**2,b[1]*t**2,.0023-.0118*t],-1);rad=np.where(t<.1,.0012,.00098*(1-.62*(t-.1)/.9));rad[-1]=.00012;V,F=_tube(P,rad,12,.8,.2);G.add(V,F,1)
    if v>=4:
        n=150 if v==4 else 70;a=r.uniform(0,6.28,n);R=np.abs(r.normal(.0024,.0012,n)).clip(.0011,.0050);base=np.stack([np.cos(a)*R,np.sin(a)*R,r.uniform(-.0012,.0010,n)],-1);d=np.stack([np.cos(a)+r.normal(0,.5,n),np.sin(a)+r.normal(0,.5,n),r.normal(-.35,.5,n)],-1);d/=np.linalg.norm(d,axis=1)[:,None];u=np.cross(d,r.normal(0,1,(n,3)));u/=np.linalg.norm(u,axis=1)[:,None];G.add(*_strips(r,base,d,u,r.uniform(.0015,.0065,n),r.uniform(.00004,.00010,n),r.uniform(.00003,.00006,n),r.uniform(-.8,.8,n),6),2)
        m=16;s0=r.uniform(0,6.28);V=[];th=np.linspace(0,3.6 if v==4 else 2.1,m)
        for i,h in enumerate(th):
            R2=.0042+.0016*r.rand()+.0012*math.sin(h*2)
            for j in range(5): w=.0011+(R2-.0011)*j/4;V.append((w*math.cos(h+s0),w*math.sin(h+s0),-.0002-.0009*(j/4)**2+.0005*math.sin(h*5+j)))
        q=np.arange(m*5).reshape(m,5);F=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,4);G.add(V,F,2)
    return G.mesh(f'TACK_K{v}',[brass_mat(),shank_mat(),velvet_mat()])
def tack_mesh(v=0): return D.meshes.get(f'TACK_K{v}') or _tack(v)
def upgrade_tacks():
    """render script"""
    L=[o for o in D.objects if o.name.startswith('TACK_') and o.name[5:].isdigit()];r=random.Random(6)
    for o in sorted(L,key=lambda o:o.name):
        o.data=tack_mesh(r.choice((0,0,1,1,2,2,3,4,5)))
        if not o.animation_data: o.rotation_euler.z=r.uniform(0,6.28)
    return L

CASKET_WORLD=[
 (-.276,.276,-.975,.975,.298,.30,.45,'pine'),(-.283,.283,-.985,.985,.2975,.12,.7,'lining'),(-.345,-.283,-1.045,1.045,.436,.42,.25,'bronze rim'),(.283,.345,-1.045,1.045,.436,.42,.25,'bronze rim'),(-.345,.345,.985,1.045,.436,.42,.25,'bronze rim'),(-.345,.345,-1.045,-.985,.436,.42,.25,'bronze rim'),
 (-.80,.80,-1.30,1.30,.0,.55,.20,'steel table'),(-9,9,-9,9,-.66,.45,.4,'floor')]
_PT=[Vector((.0054*math.cos(k*math.pi/6),.0054*math.sin(k*math.pi/6),.0003)) for k in range(12)]+[Vector((.0032*math.cos(k*math.pi/3),.0032*math.sin(k*math.pi/3),.0024)) for k in range(6)]+[Vector((0,0,.0031)),Vector((0,0,-.0095))]
_COM=Vector((0,0,.0004))
def _ground(W,x,y):
    b=None
    for w in W:
        if w[0]<=x<=w[1] and w[2]<=y<=w[3] and(b is None or w[4]>b[4]): b=w
    return b
def fly(p,e,v,spin,world=None,seconds=2.5,fps=30):
    """render script"""
    W=world or CASKET_WORLD;I=(1.05e-5,1.05e-5,1.15e-5);q=Euler(e).to_quaternion();x=Vector(p)+q@_COM;v=Vector(v);w=Vector(spin);t=0;out=[(0,Vector(p),q.copy())];hits=[];nxt=1/fps;free=False;rest=0;lift0=x.z;last=-1
    while t<seconds:
        g=_ground(W,x.x,x.y);near=x.z-g[4]<.014;dt=1/4800 if near else 1/960
        v.z-=9.81*dt;x+=v*dt;R=q.to_matrix();wl=w.length
        if free or x.z-lift0>.010:
            if wl>1e-4: q=(Quaternion(w/wl,wl*dt)@q).normalized()
        t+=dt;R=q.to_matrix()
        if not free and x.z-lift0>.0105: free=True
        if near and free:
            deep=0;push=None
            for s in _PT:
                r=R@(s-_COM);c=x+r;b=_ground(W,c.x,c.y)
                dz=b[4]-c.z
                if dz<=0: continue
                if dz>.004:
                    k=min((c.x-b[0],-1,0),(b[1]-c.x,1,0),(c.y-b[2],0,-1),(b[3]-c.y,0,1))
                    if k[0]<dz:
                        if push is None or k[0]>push[0]: push=k
                        continue
                u=v+w.cross(r)
                if u.z<0:
                    n=Vector((0,0,1));Ri=R.transposed();iv=lambda a:R@Vector([m/i for m,i in zip(Ri@a,I)]);kn=1+n.dot(iv(r.cross(n)).cross(r));res=b[5] if u.z<-.12 else 0;j=-(1+res)*u.z/kn
                    ut=Vector((u.x,u.y,0));L=ut.length;v+=n*j;w+=iv(r.cross(n*j))
                    if L>1e-5: d=-ut/L;kt=1+d.dot(iv(r.cross(d)).cross(r));jt=min(b[6]*j,L/kt);v+=d*jt;w+=iv(r.cross(d*jt))
                    if u.z<-.12 and t-last>.012: hits.append((t,-u.z,x.x,x.y,b[4],b[7]));out.append((t,x-R@_COM,q.copy()));last=t
                deep=max(deep,dz)
            if deep: x.z+=deep*.6;w*=.9995
            if push is not None:
                k=Vector((push[1],push[2],0));x+=k*(push[0]+1e-5);vn=v.dot(k)
                if vn<0: v-=k*(1.35*vn)
            if v.length<.03 and w.length<3: rest+=dt
            else: rest=0
        if t>=nxt: out.append((nxt,x-q.to_matrix()@_COM,q.copy()));nxt+=1/fps
        if rest>.10: break
    out.sort(key=lambda a:a[0]);return out,hits
def bounce(o,f0,v,spin,world=None,seconds=2.5,fps=30):
    """render script"""
    o.rotation_mode='XYZ';o.keyframe_insert('location',frame=f0-1);o.keyframe_insert('rotation_euler',frame=f0-1);e=o.rotation_euler.copy();K,H=fly(o.location,e,v,spin,world,seconds,fps);lt=-1
    for t,p,q in K:
        if t-lt<.0015: continue
        lt=t;e=q.to_euler('XYZ',e);o.location=p;o.rotation_euler=e;f=f0+t*fps;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    for c in _curves(o):
        if c.data_path in('location','rotation_euler'):
            for k in c.keyframe_points:
                if k.co.x>=f0-1.01: k.interpolation='LINEAR'
    return [(f0+h[0]*fps,*h[1:]) for h in H]
def pop_tacks(when=None,f0=1,frames=45,seed=3,world=None,v=None):
    """render script"""
    r=random.Random(seed);out={}
    if when is None:
        when={}
        for n in range(82):
            o=_ob(f'TACK_{n:02d}')
            if o: x=o.location.x;when[n]=int(f0+1+(r.random()*frames*.3 if n<33 else frames*(.8+.15*r.random()) if n<66 else frames*(.75-.65*x/.28)*.9))
    for n,f in sorted(when.items(),key=lambda a:a[1]):
        o=_ob(f'TACK_{n:02d}');p=o.location
        if v: vel,sp=v(n,p,r)
        else: vel=(r.uniform(.05,.55)*(1 if p.x>0 else -.3),r.gauss(0,.22),r.uniform(1.0,2.1));sp=(r.gauss(0,22),r.gauss(0,22),r.gauss(0,9))
        out[n]=bounce(o,max(2,f),vel,sp,world)
    return out

def hook(parent=None,name='HOOK_K',flakes=True,mouth=.028):
    """render script"""
    r=np.random.RandomState(17);root=_ob(name) or D.objects.new(name,None)
    if not root.users_collection: _coll(parent).objects.link(root)
    root.parent=parent;root.empty_display_size=.02;rb=mouth/2;P=[];n1=90
    for i in range(n1+1): a=math.pi*(1-.06+1.06*i/n1);P.append((rb*math.cos(a)+rb,0,rb*math.sin(a)))
    L0=.196;n2=150
    for i in range(1,n2+1): u=i/n2;P.append((2*rb+.006*math.sin(u*2.2)*u,.0022*math.sin(u*5),u*L0))
    P=np.array(P);P-=P[0];s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);rad=.0041*np.clip(.05+.95*(s/.055)**.72,0,1);rad*=1+.035*_n1(s,5,55)+.02*_n1(s,6,140);rad*=1+.10*np.exp(-((s-s[-1]+.012)/.008)**2)
    seg=36;V,F=_tube(P,rad,seg,.12);c=np.repeat(np.concatenate([P[:1],P,P[-1:]]),seg,0);ang=np.tile(np.arange(seg)/seg,len(P)+2);S=np.repeat(np.concatenate([s[:1],s,s[-1:]]),seg);d=V-c
    k=1+(.055*_n2(S,ang,7,75,5)-.05*np.maximum(0,_n2(S,ang,8,120,7)-.3))*np.clip(S/.04,.1,1);V=c+d*k[:,None];uv=np.stack([S,ang],-1);me=_mesh(name+'_ROD_M',V,F,steel_mat(),uv=uv);o=_add(name+'_ROD',me,root)

    top=Vector(P[-1]);G=Bag();pr=[(.0,-.001),(.0095,-.001),(.0104,-.0002),(.0104,.0012),(.0096,.0020),(.0,.0020)];V=[(top.x+a*math.cos(t),top.y+a*math.sin(t),top.z-.001+z) for a,z in pr for t in np.arange(28)*2*np.pi/28];q=np.arange(len(V)).reshape(-1,28);rr=np.roll(q,-1,1);G.add(V,np.stack([q[:-1],rr[:-1],rr[1:],q[1:]],-1).reshape(-1,4));V,F=_tube([(top.x,top.y,top.z+.028+z) for z in(0,.002,.0032,.0038)],[.0052,.0056,.0048,.0025],20);G.add(V,F);me=G.mesh(name+'_IRON_M',steel_mat());u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',np.full(len(me.loops)*2,.5,np.float32));_add(name+'_IRON',me,root)
    m,sg=70,40;t=np.linspace(-1,1,m);y=.0575*np.sin(t*np.pi/2);R=.0148*(1-np.abs(y/.0580)**9)**.5*(1+.10*np.cos(y*70)-.10*(np.abs(y)/.0575)**2);a=np.arange(sg)*2*np.pi/sg;X=top.x+(R[:,None]*np.cos(a))*.86+.0004*_n2(np.repeat(y[:,None],sg,1),np.repeat(a[None],m,0),3,60,1.5);Z=top.z+.0148+R[:,None]*np.sin(a)*1.0;Y=np.repeat(y[:,None],sg,1)+top.y;q=np.arange(m*sg).reshape(m,sg);rr=np.roll(q,-1,1);F=np.stack([q[:-1],rr[:-1],rr[1:],q[1:]],-1).reshape(-1,4);_add(name+'_GRIP',_mesh(name+'_GRIP_M',np.stack([X,Y,Z],-1).reshape(-1,3),F,grip_mat()),root)
    if flakes:
        G=Bag();n=11;ff=_old('scale')
        if not ff: h=Sh('S17_k_scale');vv=h.coord();a_=h.noise(vv,(900,900,900),3);b=h.bsdf(Base_Color=h.mix(a_,(.62,.60,.56),(.40,.36,.30)),Roughness=.22+a_*.2,Transmission_Weight=.35,Specular_IOR_Level=.7,Normal=h.bump(a_*.0002));ff=h.end(b)
        for _ in range(n):
            i=r.randint(100,len(P)-25);a_=r.uniform(0,6.28);C=Vector(P[i]);nn=Vector((math.cos(a_),math.sin(a_),0));tt=Vector((0,0,1));bb=nn.cross(tt);Rr=rad[i]*1.07;s_=r.uniform(.0012,.0023);ro=r.uniform(0,6.28);V=[]
            for k in range(4):
                for j in range(14): h=j*2*math.pi/14+ro;ra=s_*k/3;uu,ww=ra*math.cos(h),ra*math.sin(h)*1.15;b2=uu/Rr;V.append(tuple(C+(nn*math.cos(b2)+bb*math.sin(b2))*(Rr+.00012+.0005*(k/3)**2*max(0,math.cos(h)))+tt*ww))
            q=np.arange(56).reshape(4,14);rr=np.roll(q,-1,1);G.add(V,np.stack([q[:-1],q[1:],rr[1:],rr[:-1]],-1).reshape(-1,4))
        _add(name+'_SCALES',G.mesh(name+'_SCALES_M',ff),root)
    return root
def pry_hook(H,f0,f1,y=-.105,edge=None,come=26,ry=(-88,-42)):
    """render script"""
    b=_ob('PINE_BOARD_ROOT');C={(c.data_path,c.array_index):c for c in _curves(b)};ev=lambda p,i,f:C[(p,i)].evaluate(f) if (p,i) in C else getattr(b,p)[i]
    if edge is None: edge=max(v.co.x for v in _ob('PINE_BOARD').data.vertices if abs(v.co.y-y)<.004)
    H.parent=b.parent;H.rotation_mode='XYZ';zt=float(top_z(edge-.003,y))-TH;top=ev('rotation_euler',1,f1);a0=ev('rotation_euler',1,f0)
    def tip(f): M=Matrix.LocRotScale(Vector([ev('location',i,f) for i in range(3)]),Euler([ev('rotation_euler',i,f) for i in range(3)]),None);return M@Vector((edge-.0028,y,zt-.0002))
    def k(f,p,a,rz=0): H.location=p;H.rotation_euler=(0,math.radians(a),rz);H.keyframe_insert('location',frame=f);H.keyframe_insert('rotation_euler',frame=f)
    p0=tip(f0)
    for d,off,a,rz in((-come,(-.09,-.05,.30),ry[0]+14,.4),(-int(come*.5),(-.02,-.012,.060),ry[0]-10,.2),(-int(come*.3),(.0035,.003,.022),ry[0]-6,.08),(-3,(.0032,.001,-.004),ry[0]-1,.0)): k(f0+d,p0+Vector(off),a,rz)
    for f in range(f0,f1+1):
        u=(ev('rotation_euler',1,f)-a0)/((top-a0) or 1);k(f,tip(f),ry[0]+(ry[1]-ry[0])*max(0,min(1,u))**.6)
    return H
def splinter_burst(f0,y=-.105,n=60,seed=2,edge=.262):
    """render script"""
    r=np.random.RandomState(seed);root=_ob('PINE_BOARD_ROOT').parent;ms=[]
    for i in range(4):
        me=D.meshes.get(f'CHIP_K{i}')
        if not me: P,F=_strips(r,np.zeros((1,3)),np.array([[0,1.,0]]),np.array([[0,0,1.]]),np.array([(.0011,.002,.006,.012)[i]]),np.array([(.0008,.0009,.0007,.0009)[i]]),np.array([.0002]),np.array([.2]),5);me=_mesh(f'CHIP_K{i}',P,F,fibre_mat())
        ms.append(me)
    for i in range(n):
        o=D.objects.new('chip_k',ms[r.choice(4,p=(.5,.3,.14,.06))]);_coll().objects.link(o);o.parent=root;p=np.array([edge-r.exponential(.006),y+r.normal(0,.05),.299]);v=np.array([r.normal(.02,.12),r.normal(0,.14),r.uniform(.3,1.3)]);w=r.normal(0,14,3);e=r.uniform(0,6,3);t0=f0+int(r.exponential(1.5));tau=.12
        for f,h in((1,True),(t0,False),(t0+24,True)): o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
        for c in _curves(o):
            for k in c.keyframe_points: k.interpolation='CONSTANT'
        for f in range(25):
            t=f/30;d=tau*(1-math.exp(-t/tau));z=p[2]+(v[2]+9.81*tau)*d-9.81*tau*t;o.location=(p[0]+v[0]*d,p[1]+v[1]*d,max(z,.2985 if p[0]+v[0]*d<edge else .1));o.rotation_euler=e+w*d*2;o.keyframe_insert('location',frame=t0+f);o.keyframe_insert('rotation_euler',frame=t0+f)

def upgrade_inner_wall(weld=True):
    """render script"""
    o=_ob('CASKET_INNER_WALL');me=o.data;n=226;co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);R=len(co)//n;g=co.reshape(R,n,3);ref=g[32];u=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(ref[:,:2],axis=0),axis=1))]);tot=u[-1]+np.linalg.norm(ref[-1,:2]-ref[0,:2])
    li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);ls=np.empty(len(me.polygons),np.int32);lt=ls.copy();me.polygons.foreach_get('loop_start',ls);me.polygons.foreach_get('loop_total',lt);U=u[li%n].copy();V=co[li,2].copy();flat=np.zeros(len(co),np.float32)
    for a,k in zip(ls,lt):
        x=U[a:a+k]
        if k>4: U[a:a+k]=co[li[a:a+k],1]+7;V[a:a+k]=co[li[a:a+k],0]+3
        elif x.max()-x.min()>1: x[x<1]+=tot

    uv=me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',np.stack([U,V],-1).astype(np.float32).ravel());at=me.attributes.get('flat') or me.attributes.new('flat','FLOAT','FACE');at.data.foreach_set('value',(lt>4).astype(np.float32));me.materials.clear();me.materials.append(bronze_mat());me.update()
    if weld:
        G=Bag();r=np.random.RandomState(3)
        def bead(P,nr,w):
            """render script"""
            P=np.array(P);s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);m=int(s[-1]/.0006);q=np.linspace(0,s[-1],m);C=np.stack([np.interp(q,s,P[:,i]) for i in range(3)],-1);Nn=np.stack([np.interp(q,s,np.array(nr)[:,i]) for i in range(3)],-1);Nn/=np.linalg.norm(Nn,axis=1)[:,None];T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;S=np.cross(T,Nn);a=np.linspace(0,1,9);ph=q/.0024+.6*_n1(q,4,90);rip=np.abs(ph-np.floor(ph)-.5)*2;wd=w*(1+.14*_n1(q,5,60)+.05*rip);off=.0005*_n1(q,6,22)
            lat=(a*2-1);bow=(1-lat**2);X=C[:,None]+S[:,None]*(lat[None]*wd[:,None]/2+off[:,None])[...,None]+Nn[:,None]*((.0011*bow[None]*(.75+.3*rip[:,None]+.2*_n1(q,8,70)[:,None])-.0002)[...,None])-T[:,None]*((.0011*(1-bow))[None]*np.ones((m,1)))[...,None]*-1
            i=np.arange(m*9).reshape(m,9);G.add(X.reshape(-1,3),np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4))
        for u0 in WELD_U:
            j=int(np.searchsorted(u,u0))-1;f=(u0-u[j])/(u[j+1]-u[j]);rr=range(26,43);P=[g[i,j]*(1-f)+g[i,j+1]*f for i in rr];t=ref[j+1]-ref[j];nr=np.cross(t,[0,0,1.]);nr/=np.linalg.norm(nr);c=np.array(P[8]);nr=nr if np.dot(nr[:2],-c[:2])>0 else -nr;NN=[]
            for i in range(len(P)): d=np.array(P[min(i+1,len(P)-1)])-np.array(P[max(0,i-1)]);k=np.cross(d,t);k/=np.linalg.norm(k);NN.append(k if np.dot(k,nr+np.array([0,0,.6]))>0 else -k)
            bead(P,NN,.0052)
        i=37;P=[(g[i]*.5+g[i-1]*.5)[k%n] for k in range(n+1)];NN=[]
        for k in range(n+1): t=P[(k+1)%n]-P[(k-1)%n];d=g[i,k%n]-g[i-1,k%n];q=np.cross(t,d);q/=np.linalg.norm(q)+1e-9;c=np.array([-P[k%n][0],-P[k%n][1]*.3,.1]);NN.append(q if np.dot(q,c)>0 else -q)
        bead(P,NN,.0046);_add('HOLLOW_WELDS',G.mesh('HOLLOW_WELDS_K',weld_mat()),o.parent,o)
    return o
def upgrade(ledger=False,bite=None,dust=True):
    if _ob('PINE_BOARD'): upgrade_board(ledger,bite,dust)
    upgrade_tacks()
    if _ob('CASKET_INNER_WALL'):
        upgrade_inner_wall()
        if dust: hollow_dust()
