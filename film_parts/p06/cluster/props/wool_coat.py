"""render script"""
import bpy,bmesh,os,math,random,numpy as np
from mathutils import Vector,Matrix,Euler
from mathutils.geometry import delaunay_2d_cdt
from h19 import *
import h19
_F=os.path.dirname(os.path.abspath(__file__))+'/wool_coat.npz'
ORG={'cart':Vector((.9,6.3,0)),'collar':Vector((.9,7.44,0))}
_sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
_un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-15)

def _cub(P,k,ax,cyc):
    P=np.moveaxis(P,ax,0);n=len(P)
    if cyc:t=np.arange(n*k)/k
    else:t=np.linspace(0,n-1,(n-1)*k+1)
    i=np.floor(t).astype(int);i=i if cyc else np.minimum(i,n-2);f=(t-i).reshape(-1,*[1]*(P.ndim-1));g=(lambda j:P[j%n]) if cyc else (lambda j:np.where(((j>=0)&(j<n)).reshape(-1,*[1]*(P.ndim-1)),P[np.clip(j,0,n-1)],np.where((j<0).reshape(-1,*[1]*(P.ndim-1)),2*P[0]-P[1],2*P[-1]-P[-2])))
    a,b,c,d=g(i-1),g(i),g(i+1),g(i+2);return np.moveaxis(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3),0,ax)
class Surf:
    """render script"""
    def __init__(s,P,cyc=False,k=3,flip=False,smooth=2):
        P=P.astype(float)
        for _ in range(smooth):
            Q=P.copy();P[1:-1]=.5*Q[1:-1]+.25*(Q[:-2]+Q[2:]);Q=P.copy()
            if cyc:P=.5*Q+.25*(np.roll(Q,1,1)+np.roll(Q,-1,1))
            else:P[:,1:-1]=.5*Q[:,1:-1]+.25*(Q[:,:-2]+Q[:,2:])
        s.P=_cub(_cub(P,k,0,False),k,1,cyc);s.cyc=cyc;s.nv,s.nu=s.P.shape[:2];X=np.concatenate([s.P[:,-1:],s.P,s.P[:,:1]],1) if cyc else s.P
        du=np.gradient(X,axis=1);du=du[:,1:-1] if cyc else du;dv=np.gradient(s.P,axis=0);s.N=_un(np.cross(du,dv))*(-1 if flip else 1);s.T=_un(dv)
        s.lu=float(np.median(np.linalg.norm(du,axis=2)))*(s.nu if cyc else s.nu-1);s.lv=float(np.median(np.linalg.norm(dv,axis=2)))*(s.nv-1)
    def at(s,a,b,h=0.):
        a,b=np.atleast_1d(np.asarray(a,float)),np.atleast_1d(np.asarray(b,float));x=(a%1)*s.nu if s.cyc else np.clip(a,0,1)*(s.nu-1)*(1-1e-9);y=np.clip(b,0,1)*(s.nv-1)*(1-1e-9);i,j=x.astype(int),y.astype(int);u,v=(x-i)[:,None],(y-j)[:,None];i%=s.nu;k=(i+1)%s.nu
        g=lambda A:(A[j,i]*(1-u)+A[j,k]*u)*(1-v)+(A[j+1,i]*(1-u)+A[j+1,k]*u)*v;n=_un(g(s.N));return g(s.P)+n*np.reshape(h,(-1,1)),n
    def tan(s,a,b,da=1e-3):p=s.at(np.clip(a-da,0 if not s.cyc else -9,1 if not s.cyc else 9),b)[0];q=s.at(np.clip(a+da,0 if not s.cyc else -9,1 if not s.cyc else 9),b)[0];return _un(q-p)

class _N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF']
    def n(s,k,**p):
        x=s.t.nodes.new(k)
        for a,v in p.items():setattr(x,a,v)
        return x
    def l(s,a,b):s.t.links.new(a,b)
    def f(s,op,a,b=None,c=None,cl=False):
        x=s.n('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if hasattr(v,'node'):s.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        r=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');s.l(x,r.inputs[0])
        for i,v in enumerate((a,b,c,d)):r.inputs[i+1].default_value=v
        return r.outputs[0]
    def noise(s,v,sc,det=3,st=None,ro=.55):
        if st:mp=s.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;s.l(v,mp.inputs[0]);v=mp.outputs[0]
        x=s.n('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;x.inputs['Roughness'].default_value=ro;s.l(v,x.inputs['Vector']);return x.outputs[0]
    def attr(s,k):x=s.n('ShaderNodeAttribute');x.attribute_name=k;return x.outputs['Fac']
    def mix(s,f,a,b):
        x=s.n('ShaderNodeMix',data_type='RGBA');s.l(f,x.inputs[0])
        for i,v in((6,a),(7,b)):
            if hasattr(v,'node'):s.l(v,x.inputs[i])
            else:x.inputs[i].default_value=(*v,1)
        return x.outputs[2]
    def set(s,**k):
        for a,v in k.items():
            i=s.b.inputs[a.replace('_',' ')]
            if hasattr(v,'node'):s.l(v,i)
            else:i.default_value=v
        return s
def _wool():
    g=_N('黑羊毛_LOOK');uv=g.n('ShaderNodeUVMap').outputs[0]
    fib=g.noise(uv,1500,3,(1,.30,1));felt=g.noise(uv,520,4);lump=g.noise(uv,90,3);big=g.noise(uv,5.5,3);wet=g.ramp(g.noise(uv,11,4),.60,.70)
    ed,sd=g.attr('ed'),g.attr('sd');edge=g.ramp(ed,.0045,.0005);rub=g.f('MULTIPLY',edge,g.ramp(g.noise(uv,70,3),.42,.62))
    c=g.mix(g.ramp(fib,.50,.78),(.021,.0205,.0225),(.062,.059,.061));c=g.mix(g.f('MULTIPLY',rub,.55),c,(.085,.080,.077));c=g.mix(g.ramp(big,.35,.7,0,.35),c,(.026,.026,.032));c=g.mix(g.f('MULTIPLY',wet,.7),c,(.011,.011,.013))
    seam=g.ramp(g.f('ABSOLUTE',sd),.0024,.0);puck=g.f('MULTIPLY',g.ramp(g.f('ABSOLUTE',sd),.011,.002),g.f('SUBTRACT',g.noise(uv,150,2,(.35,1,1)),.5))
    h=g.f('ADD',g.f('ADD',g.f('MULTIPLY',fib,.34),g.f('MULTIPLY',felt,.42)),g.f('MULTIPLY',lump,.55));h=g.f('ADD',g.f('SUBTRACT',h,g.f('MULTIPLY',seam,2.6)),g.f('MULTIPLY',puck,1.6))
    bp=g.n('ShaderNodeBump');bp.inputs['Strength'].default_value=.85;bp.inputs['Distance'].default_value=.00055;g.l(h,bp.inputs['Height'])
    g.set(Base_Color=c,Roughness=g.f('SUBTRACT',.93,g.f('MULTIPLY',wet,.22)),Sheen_Weight=g.f('MULTIPLY',g.f('SUBTRACT',1.,g.f('MULTIPLY',wet,.65)),g.ramp(felt,.25,.75,.30,.62)),Sheen_Roughness=.38,Sheen_Tint=(.62,.63,.68,1),Specular_IOR_Level=.30,Normal=bp.outputs[0]);return g.m
def _silk():
    g=_N('衬里缎子_LOOK');uv=g.n('ShaderNodeUVMap').outputs[0];w=g.noise(uv,2600,1,(1,.12,1));cr=g.noise(uv,24,4,(1,.35,1));st=g.noise(uv,7,4)
    bp=g.n('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0010;g.l(g.f('ADD',g.f('MULTIPLY',cr,1.),g.f('MULTIPLY',w,.05)),bp.inputs['Height'])
    g.set(Base_Color=g.mix(g.ramp(st,.35,.7),(.165,.018,.030),(.095,.012,.020)),Roughness=g.f('ADD',.25,g.f('MULTIPLY',st,.16)),Anisotropic=.65,Specular_IOR_Level=.65,Sheen_Weight=.15,Normal=bp.outputs[0]);return g.m
def _horn():
    g=_N('牛角扣_LOOK');tc=g.n('ShaderNodeTexCoord').outputs['Object'];st=g.noise(tc,95,5,(1,.16,1));cl=g.noise(tc,60,3);r=g.attr('rim');scr=g.noise(tc,900,2,(.08,1,1))
    c=g.mix(g.ramp(st,.42,.66),(.020,.013,.009),(.150,.078,.034));c=g.mix(g.ramp(cl,.60,.74,0,.55),c,(.20,.125,.065));c=g.mix(g.f('MULTIPLY',r,.55),c,(.12,.07,.036))
    bp=g.n('ShaderNodeBump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.0002;g.l(g.f('ADD',scr,st),bp.inputs['Height'])
    g.set(Base_Color=c,Roughness=g.f('ADD',g.f('SUBTRACT',.40,g.f('MULTIPLY',r,.26)),g.f('MULTIPLY',g.f('SUBTRACT',scr,.5),.22)),Subsurface_Weight=.12,Subsurface_Scale=.002,IOR=1.54,Normal=bp.outputs[0]);return g.m
def _hairmat():
    """render script"""
    g=_N('那根头发_LOOK');t=g.attr('t');ns=g.n('ShaderNodeTexNoise',noise_dimensions='1D');ns.inputs['Scale'].default_value=9;g.l(t,ns.inputs['W']);v=g.n('ShaderNodeValue');v.name='掺';v.outputs[0].default_value=-.6
    A,B=g.n('ShaderNodeRGB'),g.n('ShaderNodeRGB');A.name,B.name='A','B';c=g.mix(g.ramp(g.f('ADD',ns.outputs[0],v.outputs[0]),.42,.58),A.outputs[0],B.outputs[0]);A.outputs[0].default_value=B.outputs[0].default_value=(*HAIR['brown'][0],1)
    h=g.n('ShaderNodeBsdfHairPrincipled');h.parametrization='COLOR';g.l(c,h.inputs['Color'])
    for k,x in(('Roughness',.26),('Radial Roughness',.35),('Coat',.15),('IOR',1.55),('Random Roughness',.1)):
        if k in h.inputs:h.inputs[k].default_value=x
    g.l(h.outputs[0],g.t.nodes['Material Output'].inputs['Surface']);return g.m
HAIR={'brown':((.235,.090,.030),(.235,.090,.030),-.6),'mixed':((.200,.085,.034),(.56,.55,.53),.02),'grey':((.30,.285,.27),(.60,.60,.60),.05),'silver':((.80,.82,.86),(.88,.90,.93),.3)}

def _attr(d,n,v,dom='POINT'):a=d.attributes.get(n) or d.attributes.new(n,'FLOAT',dom);a.data.foreach_set('value',np.asarray(v,np.float32).ravel())
def _npmesh(name,V,F,mats,mi=None,uv=None,**at):
    me=bpy.data.meshes.new(name);V=np.asarray(V,np.float32);F=np.asarray(F,np.int32);n=len(F);w=F.shape[1];me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(n*w);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(n)*w)
    for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(n,bool))
    if uv is not None:me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32).ravel())
    for k,v in at.items():_attr(me,k,v)
    return bpy.data.objects.new(name,me)
def _shell(name,S,th,mats,free,inner=None,ed=None,sd=None):
    """render script"""
    nv,nu=S.nv,S.nu;cy=S.cyc;B,A=np.meshgrid(np.linspace(0,1,nv),(np.arange(nu)/nu if cy else np.linspace(0,1,nu)),indexing='ij');th=np.broadcast_to(np.asarray(th(A,B) if callable(th) else th,float),(nv,nu))[...,None]
    n=nv*nu;I=np.arange(n).reshape(nv,nu);K=np.roll(I,-1,1) if cy else I[:,1:];J=I if cy else I[:,:-1];O=np.stack([J[:-1],K[:-1],K[1:],J[1:]],-1).reshape(-1,4);c=np.cross(S.P[0,1]-S.P[0,0],S.P[1,0]-S.P[0,0])
    if c@S.N[0,0]<0:O=O[:,::-1]
    V=[(S.P+S.N*th/2).reshape(-1,3),(S.P-S.N*th/2).reshape(-1,3)];F=[O,O[:,::-1]+n];U=np.stack([A*S.lu,B*S.lv],-1).reshape(-1,2);UU=[U,U];m0=inner(A,B)[:-1,:(None if cy else -1)].reshape(-1) if inner else np.zeros(len(O),int);M=[np.zeros(len(O),int),m0]
    E=[(I[0],I[1]),(I[-1],I[-2])] if cy else [(np.r_[I[0,:-1],I[:-1,-1],I[-1,:0:-1],I[:0:-1,0]],np.r_[I[1,:-1],I[:-1,-2],I[-2,:0:-1],I[:0:-1,1]])];P=S.P.reshape(-1,3);N=S.N.reshape(-1,3);T=th.reshape(-1);q=2*n;X=[np.arange(n),np.arange(n)]
    for e,i in E:
        o=P[e]-P[i];o=_un(o-(o*N[e]).sum(1,keepdims=True)*N[e]);L=len(e);R=[e]
        for f in(.25,.5,.75):V.append(P[e]+(o*math.sin(f*math.pi)+N[e]*math.cos(f*math.pi))*T[e,None]/2);UU.append(U[e]+f*.004);X.append(e);R.append(np.arange(q,q+L));q+=L
        R.append(e+n)
        for a,b in zip(R,R[1:]):
            k=np.stack([a,np.roll(a,-1),np.roll(b,-1),b],-1);w=np.concatenate(V)
            if np.cross(w[k[0,1]]-w[k[0,0]],w[k[0,3]]-w[k[0,0]])@(w[k[0,0]]+w[k[0,2]]-2*P[i[0]])<0:k=k[:,::-1]
            F.append(k);M.append(np.zeros(L,int))
    X=np.concatenate(X);F=np.concatenate(F);U=np.concatenate(UU)[F];
    if cy:w=np.ptp(U[...,0],axis=1)>S.lu*.5;U[...,0]=np.where(w[:,None]&(U[...,0]<S.lu*.5),U[...,0]+S.lu,U[...,0])
    g=lambda f,d:np.broadcast_to(f(A,B) if f else d,(nv,nu)).reshape(-1)[X];return _npmesh(name,np.concatenate(V),F,mats,np.concatenate(M),U,free=free(P)[X],ed=g(ed,.05),sd=g(sd,.05))
def _patch(S,f,nu,nv,h,flip=False):
    """render script"""
    y,x=np.mgrid[0:1:nv*1j,0:1:nu*1j];a,b=f(x,y);p,_=S.at(a.ravel(),b.ravel(),np.asarray(h(x,y)+0*x).ravel());Q=Surf(p.reshape(nv,nu,3),k=1,smooth=0);_,n=S.at(a.ravel(),b.ravel())
    if (Q.N.reshape(-1,3)*n).sum()<0:Q.N=-Q.N
    return Q
def _curves(name,P,R,m,**at):
    """render script"""
    if isinstance(P,np.ndarray):sz=[P.shape[1]]*len(P);p=P.reshape(-1,3);r=np.broadcast_to(R,P.shape[:2]).reshape(-1)
    else:sz=[len(q) for q in P];p=np.concatenate(P);r=np.concatenate([np.broadcast_to(a,len(q)) for a,q in zip(R,P)])
    c=bpy.data.hair_curves.new(name);c.add_curves([int(x) for x in sz]);c.attributes['position'].data.foreach_set('vector',p.astype(np.float32).ravel());_attr(c,'radius',r)
    for k,v in at.items():_attr(c,k,v)
    c.materials.append(m);return bpy.data.objects.new(name,c)
def _button(R,H,hole,off,seg=56):
    """render script"""
    ring=lambda r,n,c=(0,0),p=0:[Vector((c[0]+r*math.cos(2*math.pi*(i+p)/n),c[1]+r*math.sin(2*math.pi*(i+p)/n))) for i in range(n)];hc=[(off*a,off*b) for a in(-1,1) for b in(-1,1)];V=[];F=[];
    for r,n in((R,seg),(R*.93,seg),(R*.84,seg),(R*.74,40),(R*.66,40),(R*.5,28)):V+=ring(r,n)
    V+=[Vector((0,0))];hs=[]
    for c in hc:hs.append(range(len(V),len(V)+14));V+=ring(hole,14,c);V+=ring(hole*1.35,14,c,.5)
    v2,_,f2,*_=delaunay_2d_cdt(V,[],[list(range(seg))],1,1e-7);ok=[f for f in f2 if all((sum((v2[i] for i in f),Vector((0,0)))/len(f)-Vector(c)).length>hole*.93 for c in hc)]
    x=np.array([q[:] for q in v2]);r=np.hypot(x[:,0],x[:,1])/R;hd=np.min([np.hypot(x[:,0]-c[0],x[:,1]-c[1]) for c in hc],0);top=H*(.62+.38*_sm(.62,.80,r)-.62*np.where(r>.88,(np.clip(r-.88,0,1)/.12)**2.2,0))-H*.10*(1-_sm(hole,hole*1.4,hd));bot=-H*.30*(1-_sm(.7,1,r)*.8);n=len(x)
    V=np.r_[np.c_[x,top],np.c_[x,bot]];F=[list(f) for f in ok]+[[i+n for i in f[::-1]] for f in ok];cnt={}
    for f in ok:
        for a,b in zip(f,f[1:]+f[:1]):cnt[(a,b)]=1
    F+=[[b,a,a+n,b+n] for a,b in cnt if (b,a) not in cnt];return V,F,np.r_[_sm(.80,.95,r),_sm(.8,.95,r)]

def _sway():
    g=bpy.data.node_groups.get('大衣_风')
    if g:return g
    g=bpy.data.node_groups.new('大衣_风','GeometryNodeTree');I=g.interface;I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('风',in_out='INPUT',socket_type='NodeSocketFloat').default_value=0;I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    A=g.nodes.new;L=g.links.new;gi=A('NodeGroupInput');go=A('NodeGroupOutput');sp=A('GeometryNodeSetPosition');fa=A('GeometryNodeInputNamedAttribute');fa.data_type='FLOAT';fa.inputs[0].default_value='free';po=A('GeometryNodeInputPosition');tm=A('GeometryNodeInputSceneTime')
    def M(op,a,b):
        x=A('ShaderNodeMath');x.operation=op
        for i,v in enumerate((a,b)):
            if hasattr(v,'node'):L(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def V(op,a,b,k='Vector'):
        x=A('ShaderNodeVectorMath');x.operation=op
        for i,v in enumerate((a,b)):
            q=x.inputs['Scale'] if op=='SCALE' and i else x.inputs[i]
            if hasattr(v,'node'):L(v,q)
            else:q.default_value=v
        return x.outputs[0]
    tot=None
    for sc,sp_,am,lean in((1.5,.34,(.042,.032,.010),(.30,.08,.05)),(5.5,1.1,(.011,.008,.003),(0,0,0))):
        n=A('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=0;L(po.outputs[0],n.inputs['Vector']);L(M('MULTIPLY',tm.outputs['Seconds'],sp_),n.inputs['W']);v=V('MULTIPLY',V('ADD',V('SUBTRACT',n.outputs['Color'],(.5,.5,.5)),lean),am);tot=v if tot is None else V('ADD',tot,v)
    L(V('SCALE',tot,M('MULTIPLY',M('POWER',fa.outputs[0],1.35),gi.outputs[1])),sp.inputs['Offset']);L(gi.outputs[0],sp.inputs[0]);L(sp.outputs[0],go.inputs[0]);return g
def _parts(root):return [o for o in root.children_recursive if '风' in o.modifiers]
def wind(root,f0,f1,amp=1.,ramp=20):
    """render script"""
    for o in _parts(root):
        m=o.modifiers['风'];g=m.node_group;k=[i.identifier for i in g.interface.items_tree if i.name=='风'][0];r=min(ramp,(f1-f0)/2)
        for f,v in((f0,0.),(f0+r,amp),(f1-r,amp),(f1,0.)):
            i=getattr(m.properties.inputs,k);i.value=v;i.keyframe_insert('value',frame=f)
    return root
def _hairobj(root):return next(o for o in root.children_recursive if o.name.startswith('那根头发'))
def hair_color(root,keys,cut=True):
    """render script"""
    nt=_hairobj(root).data.materials[0].node_tree
    for f,v in keys:
        a,b,x=HAIR[v] if isinstance(v,str) else v
        for n,q in(('A',(*a,1)),('B',(*b,1)),('掺',x)):s=nt.nodes[n].outputs[0];s.default_value=q;s.keyframe_insert('default_value',frame=f)
    for fc in fcurves(nt):
        for k in fc.keyframe_points:k.interpolation='CONSTANT' if cut else 'LINEAR'
def hair_point(root):o=_hairobj(root);bpy.context.view_layer.update();return o.matrix_world@Vector(o['mid'])

_NPZ=lambda:os.environ.get('WCOUT',_F)
def make(loc=(0,0,0),rot=0,pose='cart',fuzz=1.,hair=True,wet=1.,stand=None,**kw):
    rg=np.random.default_rng(1908);RN=random.Random(1908);Z=np.load(_NPZ());G={k.split('/')[1]:Z[k]*1e-5 for k in Z.files if k.startswith(pose+'/')};cart=pose=='cart';D=bpy.data
    root=D.objects.new('黑大衣_'+pose,None);root.empty_display_size=.1;col=bpy.context.scene.collection;col.objects.link(root);root.location=loc;root.rotation_euler=(0,0,rot);sway=_sway()
    def put(o,wind_=True):
        if o.name not in col.objects:col.objects.link(o)
        o.parent=root
        if wind_:m=o.modifiers.new('风','NODES');m.node_group=sway
        return o
    WOOL,SILK,HORN,HM=_wool(),_silk(),_horn(),_hairmat();THR=_N('扣线_LOOK').set(Base_Color=(.016,.015,.017,1),Roughness=.45,Sheen_Weight=.3).m
    if cart:
        free=lambda P:_sm(.0,.42,.80-P[...,2])*(P[...,0]>.30)+.35*_sm(.0,.10,.985-P[...,2])*(P[...,1]>1.165)
    else:
        free=lambda P:.45*_sm(.04,.5,.98-P[...,2])*(P[...,1]>0)
    TH=.0036;hem=lambda d:TH+.0019*(1-_sm(.034,.040,d));SK=[]
    if cart:
        S=Surf(G['body'],k=3);S.N*=1 if S.N[...,2].mean()>0 else -1;W=Surf(G['sleeve'],True,k=4);W.N*=1 if (W.N*(W.P-W.P.mean(1,keepdims=True))).sum()>0 else -1;K=Surf(G['collar'],k=4);K.N*=1 if K.N[...,2].mean()+K.N[...,1].mean()>0 else -1
        yr=lambda b:6.02+1.50*b;xr=lambda y:1.80-.09*_sm(0,.9,y-6.02)-.30*_sm(1.02,1.25,y-6.02)-.27*_sm(1.18,1.46,y-6.02);wd=lambda b:xr(yr(b))-.585;AF=lambda d,b:1-d/wd(np.asarray(b,float))
        ed=lambda a,b:np.minimum((1-a)*wd(b),np.minimum(b,1-b)*1.5);xs=lambda a,b:.585+wd(b)*a
        def sd(a,b):x=xs(a,b);y=yr(b);q=np.stack([x-(.875+.01*np.sin(y*3)),x-(1.205-.05*(1-b)),np.hypot((x-1.165)/.052,(y-7.05)/.103)*.07-.07]);return np.take_along_axis(q,np.abs(q).argmin(0)[None],0)[0]
        put(_shell('大衣_身',S,lambda a,b:hem(ed(a,b)),[WOOL,SILK],free,lambda a,b:(((1-a)*wd(b)>.075)&(b*1.5>.035)).astype(int),ed,sd));put(_shell('大衣_右袖',W,lambda a,b:hem((1-b)*.62),[WOOL,SILK],free,lambda a,b:((1-b)*.62>.032).astype(int),lambda a,b:np.minimum((1-b)*.62,b*.62+.01),lambda a,b:(((a-.07+.5)%1)-.5)*(.385-.1*b)))
        put(_shell('大衣_领',K,.0046,[WOOL],free,None,lambda a,b:np.minimum(np.minimum(a,1-a)*.5,(1-b)*.085)))

        LP=_patch(S,lambda x,y:(AF(x*(.022+.083*_sm(0,.30,y)*(1-.55*_sm(.72,1,y)))+.0005,.735+.200*y),.735+.200*y),44,90,lambda x,y:.0050+.0050*(1-_sm(0,.12,x))+.0040*_sm(.5,1,x)*(1+.6*np.sin(y*7)));put(_shell('大衣_驳头',LP,.0038,[WOOL],free,None,lambda a,b:np.minimum((1-a)*.1,np.minimum(b,1-b)*.3)))
        FP=_patch(S,lambda x,y:(AF(.205+.165*(1-x),.505-.038*y),.505-.038*y),56,24,lambda x,y:.0046+.0034*y*y+.0025*y*np.sin(x*5+1));put(_shell('大衣_口袋盖',FP,.0040,[WOOL],free,None,lambda a,b:np.minimum(np.minimum(a,1-a)*.165,(1-b)*.057)))
        cov=np.concatenate([W.P[::3,::3].reshape(-1,3),K.P[::3,::3].reshape(-1,3)]);cov2=np.concatenate([LP.P[::2,::2].reshape(-1,3),FP.P[::2,::2].reshape(-1,3)])
        SK=[(S,1,TH/2,.46,None),(W,1,TH/2,.30,None),(K,1,.0023,.13,None),(LP,1,.0019,.07,None),(FP,1,.002,.04,None)]
    else:
        S=Surf(G['back'],k=1);S.N*=1 if S.N[...,2].mean()>0 else -1;xs=np.linspace(-.25,.25,S.nu);K=Surf(G['collar'],k=5,smooth=4);m=K.P.reshape(K.nv,K.nu,3);K.N*=1 if (K.N[-8:]*np.array((0,.4,.6))).sum()+(K.N[-8:,:40]*np.array((0,1,.2))).sum()>0 else -1
        put(_shell('大衣_后片',S,.0034,[SILK,WOOL],free,lambda a,b:np.ones_like(a,int),None,None))
        Ds=lambda s:np.interp(s,[-.04,.052,.098,.112,.16,.22,.28,.335,.6],[.004,.010,.112,.117,.100,.074,.040,.003,.002]);XR=lambda s:np.interp(s,[-.04,.0,.335,.36,.6],[.074,.070,-.022,-.026,-.026]);sb=lambda b:-.035+.875*b;WD={'frontR':.30,'frontL':.37};TT=lambda s,w=.30:Ds(s)+w-XR(s)
        dd=lambda a,b,w=.30:Ds(sb(b))-a*TT(sb(b),w);AD=lambda d,s,w=.30:(Ds(np.asarray(s,float))-d)/TT(np.asarray(s,float),w);BS=lambda s:(np.asarray(s,float)+.035)/.875;FR={}
        def edf(a,b,w=.30):
            s=sb(b);d=dd(a,b,w);t=Ds(s)-d;q=np.where((s>.045)&(s<.115)&(d>.012),(s-(.052+(d-.010)*.451))*.9,9.);return np.maximum(0,np.minimum(np.minimum(t,q),.84-s))
        for nm in('frontR','frontL'):
            w=WD[nm];Q=Surf(G[nm],k=3 if nm=='frontR' else 2,smooth=6);A=int(.6*Q.nu);Q.N*=1 if Q.N[:,A:,1].mean()>0 else -1;FR[nm]=Q;ba=np.meshgrid(np.linspace(0,1,Q.nv),np.linspace(0,1,Q.nu),indexing='ij');Q.side=np.where(dd(ba[1],ba[0],w)>0,-1.,1.)[...,None]
            put(_shell('大衣_'+nm,Q,lambda a,b,w=w:hem(edf(a,b,w))-.0006,[WOOL,SILK],free,lambda a,b,w=w:(dd(a,b,w)<-.075).astype(int),lambda a,b,w=w:edf(a,b,w),lambda a,b,w=w:np.where(sb(b)>.12,dd(a,b,w)+.155,9.)))
        W=Surf(G['sleeve'],True,k=2);W.N*=1 if (W.N*(W.P-W.P.mean(1,keepdims=True))).sum()>0 else -1;put(_shell('大衣_右袖',W,lambda a,b:hem((1-b)*.60),[WOOL,SILK],free,lambda a,b:((1-b)*.60>.032).astype(int),lambda a,b:np.minimum((1-b)*.60,b*.60+.01),lambda a,b:(((a-.07+.5)%1)-.5)*(.385-.1*b)))
        KE=lambda a,b:np.minimum(np.minimum(a,1-a)*.39,(1-b)*.084);put(_shell('大衣_领',K,lambda a,b:.0040+.0012*(1-_sm(.008,.014,KE(a,b))),[WOOL],free,None,KE))
        R,Lf=FR['frontR'],FR['frontL'];lap=lambda w:lambda n:(AD(rg.random(n)*Ds(s:=rg.uniform(.055,.33,n)),s,w),BS(s));bod=lambda n:(rg.uniform(.28,1,n),rg.uniform(.03,.99,n));AF=None
        cov=np.concatenate([K.P[-26::3,::4].reshape(-1,3),W.P[::3,::3].reshape(-1,3)]);cov2=np.concatenate([FR[k].P[:,::3][::3,:int(.33*FR[k].nu/3)].reshape(-1,3) for k in FR])
        SK=[(R,-1,TH/2,.24,lap(.30)),(Lf,-1,TH/2,.12,lap(.37)),(K,1,.0021,.24,lambda n:(rg.random(n),rg.uniform(.30,1,n))),(R,1,TH/2,.12,bod),(Lf,1,TH/2,.14,bod),(W,1,TH/2,.14,None)]

    from mathutils.kdtree import KDTree
    def tree(P):
        t=KDTree(len(P))
        for i,p in enumerate(P):t.insert(p,i)
        t.balance();return t
    T1,T2=tree(cov),tree(cov2)
    def pick(k,n,edge=0.):
        S_,sg,h,_,rf=SK[k];a,b=rf(n) if rf else (rg.random(n),rg.random(n))
        if edge:
            m=rg.random(n)<edge;e=rg.random(n)**2*.02
            if S_ is S and cart:a=np.where(m,1-e,a)
            elif S_ is W:b=np.where(m,1-e*.5,b)
            elif S_ is K:b=np.where(m,1-e,b)
        p,nn=S_.at(a,b);return a,b,p+nn*sg*h,nn*sg
    def open_(k,p,r=.013):
        if SK[k][0] is K or SK[k][0] is W:return np.ones(len(p),bool)
        body=cart or SK[k][1]>0;return np.array([T1.find(q)[2]>r and (not body or SK[k][0] is not S and cart or T2.find(q)[2]>r) for q in p]) if len(p)<6000 else np.ones(len(p),bool)
    fr1=lambda p:free(p)

    if fuzz>0:
        hot=np.array(W.P[int(W.nv*.9):].reshape(-1,3).mean(0)) if cart else R.at(AD(.085,.12),BS(.12))[0][0];hr=.16 if cart else .085;N0=int((170000 if cart else 330000)*fuzz);rad=2.1e-5 if cart else 1.35e-5;Q=[];RR=[];FR_=[]
        for k,(S_,sg,h,w,_) in enumerate(SK):
            n=int(N0*w*2.2);a,b,p,nn=pick(k,n,.10);m=rg.random(n)<np.exp(-((p-hot)**2).sum(1)/hr**2)+.30;a,b,p,nn=a[m],b[m],p[m],nn[m];n=len(a);t=S_.tan(a,b);dn=np.cross(t,nn)*sg;g=np.array([0,0,-1.])-nn*(nn@np.array([0,0,-1.]))[:,None]
            l=(.0006+.0024*rg.random(n)**2.4+(rg.random(n)<.03)*.0022)[:,None];fl=(rg.random(n)<.24)[:,None];l=np.where(fl,rg.uniform(.003,.0075,(n,1)),l);d=_un(nn*np.where(fl,.12,rg.uniform(.15,1.,(n,1)))+rg.normal(0,.55,(n,3))*np.where(fl,1.6,1.)+g*.35+dn*.2);c=rg.normal(0,.5,(n,3));q=[p-nn*.0004]
            for j in range(4):
                d=_un(d+c*.42+rg.normal(0,.20,(n,3)));x=q[-1]+d*l/4;u=((x-p)*nn).sum(1,keepdims=True);q.append(x+nn*(np.maximum(0,.00012-u)-np.where(fl,np.maximum(0,u-.00045),0)) if j else x)
            Q.append(np.stack(q,1));RR.append(np.array([1,.95,.85,.7,.35])*rad*rg.uniform(.7,1.3,(n,1)));FR_.append(np.repeat(fr1(p),5))

            m=int((170 if cart else 210)*w*min(1.5,fuzz));a,b,p,nn=pick(k,m*3,.5);ok=np.flatnonzero(open_(k,p))[:m]
            for i in ok:
                r=rg.uniform(.00035,.00085)*(1.5 if rg.random()<.12 else 1);z=48;ct=p[i]+nn[i]*r*.7;e=_un(rg.normal(0,1,(z,3)));f=_un(np.cross(e,rg.normal(0,1,(z,3))));sq=rg.uniform(.75,1.35,(z,1))
                Q.append(np.stack([ct+(e*math.cos(x)+f*math.sin(x)*sq)*r*(1+.25*rg.random((z,1))) for x in(0,.75,1.5,2.25,3.)],1));RR.append(np.full((z,5),rad*.9));FR_.append(np.full(z*5,fr1(p[i])))
        FM=_N('绒毛_LOOK').set(Roughness=.55,Specular_IOR_Level=.35);x=FM.n('ShaderNodeHairInfo');FM.l(FM.mix(FM.ramp(x.outputs['Random'],.55,1.),(.024,.023,.026),(.115,.110,.108)),FM.b.inputs['Base Color']);put(_curves('大衣_绒毛',np.concatenate(Q),np.concatenate(RR),FM.m,free=np.concatenate(FR_)))

    LQ=[];LR=[];LF=[];vis=[0,0,1,2,3] if cart else [0,1,2,3,4,0,2]
    for i in range(15 if cart else 11):
        k=RN.choice(vis);a,b,p,nn=pick(k,40);j=np.flatnonzero(open_(k,p))[:1]
        if not len(j):continue
        p,nn=p[j[0]],nn[j[0]];long_=i<(5 if cart else 2);l=rg.uniform(.012,.030) if long_ else rg.uniform(.003,.008);n=26 if long_ else 12;t=_un(np.cross(nn,rg.normal(0,1,3)));bt=np.cross(nn,t);cv=rg.uniform(-1,1)*2.6;x=np.linspace(0,1,n);an=np.cumsum(cv*(1+.9*np.sin(x*rg.uniform(4,9)+rg.uniform(0,6))))/n*2.2;q=np.cumsum(np.cos(an)[:,None]*t+np.sin(an)[:,None]*bt,0)*l/n+p+nn*(.0007+.0011*np.abs(np.sin(x*rg.uniform(3,7)+i)))[:,None]
        if long_:
            for h_ in(0,math.pi):LQ.append(q+(t*np.cos(x*l*2600+h_)[:,None]*.2+nn*np.sin(x*l*2600+h_)[:,None]+bt*np.cos(x*l*2600+h_)[:,None])*.00007);LR.append(.00008);LF.append(np.full(n,fr1(p)))
        else:LQ.append(q);LR.append(.00003);LF.append(np.full(n,fr1(p)))
    LM=_N('白线头_LOOK').set(Base_Color=(.62,.60,.55,1),Roughness=.8,Sheen_Weight=.3).m;put(_curves('大衣_线头',LQ,LR,LM,free=np.concatenate(LF)))

    SQ=[];SF=[]
    def stitch(S_,sg,h,a0,b0,a1,b1,sink=.00005):
        p,n_=S_.at(a0,b0);q,_=S_.at(a1,b1);n_=n_*sg
        for x,y,z in zip(p,q,n_):SQ.append(np.array([x+z*(h-.0009),x+z*(h+sink),(x+y)/2+z*(h+sink+.00012),y+z*(h+sink),y+z*(h-.0009)]));SF.append(np.full(5,fr1(x)))
    pit=.0075
    if cart:
        b=np.arange(.02,.72,pit/1.5);stitch(S,1,TH/2+.0009,AF(.0065,b),b,AF(.0065,b+.0017),b+.0017);t=np.arange(.02,.98,pit/.085/6*1.) ;a=np.arange(.02,.98,pit/.5);stitch(K,1,.0023,a,0*a+.92,a+.004,0*a+.92)
        a=np.arange(.04,.96,pit/.165);stitch(FP,1,.002,a,0*a+.88,a+.012,0*a+.88);b=np.arange(.10,.95,pit/.3);stitch(LP,1,.0019,0*b+.93,b,0*b+.93,b+.006)
    else:
        for k in FR:
            w=WD[k];s_=np.arange(.118,.325,pit);stitch(FR[k],-1,TH/2+.0006,AD(Ds(s_)-.0065,s_,w),BS(s_),AD(Ds(s_+.002)-.0065,s_+.002,w),BS(s_+.002));s_=np.arange(.37,.83,pit);stitch(FR[k],1,TH/2+.0006,AD(Ds(s_)-.0065,s_,w),BS(s_),AD(Ds(s_+.002)-.0065,s_+.002,w),BS(s_+.002));t=np.arange(.022,.105,pit);stitch(FR[k],-1,TH/2+.0006,AD(t,.058+(t-.01)*.451,w),BS(.0595+(t-.01)*.451),AD(t+.002,.0585+(t-.01)*.451,w),BS(.0600+(t-.01)*.451))
        a=np.arange(.012,.99,pit/.39);stitch(K,1,.0024,a,0*a+.925,a+.0052,0*a+.925)

        c0,s0=.074,.142
        for i in range(30):
            x=(i/29-.5)*.021
            for sg in(-1,1):stitch(R,-1,TH/2,AD(np.array([c0+x+sg*.0003]),np.array([s0+x*.45])),BS(np.array([s0+x*.45])),AD(np.array([c0+x-sg*.0008]),np.array([s0+x*.45+sg*.0019])),BS(np.array([s0+x*.45+sg*.0019])),.0002)

    a=np.arange(0,1,.0036/.285);a=a+rg.uniform(-.0012,.0012,len(a));e_=TH/2+.00095;rows=[W.at(a+o_,1-dp/.62+0*a,h_)[0] for o_,dp,h_ in((0,.0052,e_-.0006),(.0010,.0044,e_+.00012),(.0040,.0010,e_+.00016),(.0050,.0002,e_*.55),(.0056,.0002,-e_*.55),(.0064,.0010,-e_-.00012),(.0084,.0044,-e_-.0001))];tv=_un(W.at(a,1+0*a)[0]-W.at(a,.985+0*a)[0])
    for j_ in(3,4):rows[j_]=rows[j_]+tv*.0024
    OQ=np.stack(rows,1);put(_curves('大衣_锁边',OQ,np.full(OQ.shape[:2],.00019),_N('锁边线_LOOK').set(Base_Color=(.055,.052,.056,1),Roughness=.38,Sheen_Weight=.3).m,free=np.repeat(fr1(OQ[:,0]),OQ.shape[1])))
    put(_curves('大衣_暗线',SQ,[.00016]*len(SQ),THR,free=np.concatenate(SF)))

    BV=[];BF=[];BR_=[];BX=[];TQ=[];TF=[];nb=0
    def button(p,n,up,R_,H,lost=False):
        nonlocal nb
        n=Vector(n).normalized();q=n.to_track_quat('Z','Y')@Euler((RN.uniform(-.09,.09),RN.uniform(-.09,.09),RN.uniform(0,3))).to_quaternion();M=np.array(q.to_matrix());c=np.asarray(p)+np.array(n)*(.0022+H*.3);f=float(fr1(np.asarray(p)));hl,of=(.00115,.0027) if R_>.01 else (.0008,.0018)
        if lost:
            for i in range(9):
                a=np.asarray(p)+M@np.array([RN.uniform(-.0022,.0022),RN.uniform(-.0022,.0022),0]);d=_un(np.array(n)+rg.normal(0,.55,3));l=rg.uniform(.003,.011);w=rg.normal(0,.6,3);z=[a-np.array(n)*.001]
                for _ in range(9):d=_un(d+w*.25+np.array([0,0,-.12])+rg.normal(0,.15,3));z.append(z[-1]+d*l/9)
                TQ.append(np.array(z));TF.append(np.full(10,f))
            return
        v,F,r=_button(R_,H,hl,of);BF.extend([[i+nb for i in x] for x in F]);BV.append(v@M.T+c);BR_.append(r);BX.append(np.full(len(v),f));nb+=len(v)
        for sx in(-1,1):
            for j in range(4):
                o=(j-1.5)*.00030;y=np.array([-1,-1,-.82,-.4,.4,.82,1,1])*of;z=np.array([-.0022-H*.3,H*.2,H*.60,H*.66+j%2*.0001,H*.66,H*.60,H*.2,-.0022-H*.3]);TQ.append(np.c_[sx*of+o+0*y,y,z]@M.T+c);TF.append(np.full(8,f))
        for j in range(6):an=np.linspace(0,6.3,14)+j;TQ.append(np.c_[.0016*np.cos(an),.0016*np.sin(an),-H*.3-.0004*j+0*an]@M.T+c);TF.append(np.full(14,f))
    if cart:
        for i,b in enumerate((.145,.265,.385,.545,.665)):
            p,n_=S.at(AF(.036,b),b,TH/2+.001);button(p[0],n_[0],0,.013,.0034,lost=i==3)
        for b in(.866,.905,.944):p,n_=W.at(.115,b,TH/2);button(p[0],n_[0],0,.0085,.0028)
    else:
        for i,s_ in enumerate((.375,.50,.62,.74)):p,n_=R.at(AD(-.012,s_),BS(s_),TH/2+.0009);button(p[0],n_[0],0,.013,.0034,lost=i==1)
        for b in(.866,.905,.944):p,n_=W.at(.40,b,TH/2);button(p[0],n_[0],0,.0085,.0028)
    me=bpy.data.meshes.new('大衣_扣子');V=np.concatenate(BV);me.from_pydata(V.tolist(),[],BF);me.materials.append(HORN);_attr(me,'rim',np.concatenate(BR_));_attr(me,'free',np.concatenate(BX));me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.set_sharp_from_angle(angle=.9);me.update();put(bpy.data.objects.new('大衣_扣子',me));put(_curves('大衣_扣线',TQ,[.00015]*len(TQ),THR,free=np.concatenate(TF)))

    if 1:
        def liner(nm,S_,A,B0,out):
            y=np.linspace(0,1,14);P=[];
            for t in y:
                b_=B0+t*(1-B0);p,n_=S_.at(A,np.full(len(A),b_));tv=_un(S_.at(A,np.full(len(A),1.))[0]-S_.at(A,np.full(len(A),.97))[0]);e=np.maximum(0,t-.72)/.28;w=.0009*np.sin(A*90+1.5*np.sin(A*23));P.append(p-n_*(.0031+w[:,None]*t)+tv*(out*e)[:,None])
            Q=Surf(np.array(P),k=2,smooth=0);put(_shell(nm,Q,.0005,[SILK],free))
        a=np.linspace(-.02,.60,70);liner('大衣_袖里',W,a,.90,.0085*np.sin(np.linspace(0,math.pi,70))**.6-.001)
        if cart:
            H0=S.at;hb=type('q',(),{'at':lambda s,a_,b_:H0(a_,1-np.asarray(b_))})();a=np.linspace(.60,.93,90);liner('大衣_摆里',hb,a,.97,.006*np.sin(np.linspace(0,math.pi,90))**.6*(1+.3*np.sin(a*60))-.001)

    if wet>0:
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);bv=np.array([v.co[:] for v in bm.verts]);bf=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free()
        WV=[];WF=[];WX=[];SV=[];SFc=[];SX=[];nd=int((430 if cart else 330)*wet);ng=int((46 if cart else 26)*wet)
        def drop(p,n_,r,V_,F_,X_,ice=False):
            q=np.array(Vector(n_).to_track_quat('Z','Y').to_matrix());v=bv*np.array([1,1,.84])
            if ice:s=rg.random(3)*40;d=np.array([noise.noise(Vector(x*1.6+s))+.6*noise.noise(Vector(x*4.1+s)) for x in bv]);v=bv*(1+.55*d[:,None])*np.array([1.,rg.uniform(.6,1),rg.uniform(.45,.75)])
            else:v=v.copy();v[:,2]=np.maximum(v[:,2],-.62)
            F_.append(bf+len(V_)*len(bv));V_.append(v*r@q.T+p+n_*r*(.52 if not ice else .35));X_.append(np.full(len(bv),fr1(p)))
        for k,(S_,sg,h,w,_) in enumerate(SK):
            m=int(nd*w*5);a,b,p,nn=pick(k,m);cl=np.array([noise.noise(Vector(x*(9 if cart else 26))) for x in p]);keep=(cl>.02)&(rg.random(m)<np.clip(.16+nn[:,2]*.9+.12*(not cart),.08,1));i=np.flatnonzero(keep&open_(k,p,.010))[:int(nd*w)]
            for j in i:r=.00032+.0009*rg.random()**2.6+(.0006 if rg.random()<.05 else 0);drop(p[j]+nn[j]*.0003,nn[j],r,WV,WF,WX)
            for j in i[::max(1,int(nd/ng))]:
                r=rg.uniform(.0009,.0021);drop(p[j]+nn[j]*.0004,nn[j],r,SV,SFc,SX,True);t=_un(np.cross(nn[j],rg.normal(0,1,3)));u=np.cross(nn[j],t)
                for x in rg.random(rg.integers(3,7))*6.28:o=(t*math.cos(x)+u*math.sin(x))*r*1.35;drop(p[j]+o,nn[j],r*rg.uniform(.16,.36),WV,WF,WX)
        WM=_N('水珠_LOOK').set(Base_Color=(1,1,1,1),Roughness=.0,Transmission_Weight=1.,IOR=1.333).m;g=_N('半化的雪_LOOK');tc=g.n('ShaderNodeTexCoord').outputs['Object'];x=g.noise(tc,2200,4);bp=g.n('ShaderNodeBump');bp.inputs['Distance'].default_value=.0003;g.l(x,bp.inputs['Height']);SM=g.set(Base_Color=(.90,.94,.98,1),Roughness=g.ramp(x,.4,.6,.12,.6),Transmission_Weight=.45,IOR=1.31,Subsurface_Weight=.5,Subsurface_Scale=.0015,Normal=bp.outputs[0]).m
        for nm,V_,F_,X_,m_ in(('大衣_水珠',WV,WF,WX,WM),('大衣_半化的雪',SV,SFc,SX,SM)):
            if V_:put(_npmesh(nm,np.concatenate(V_),np.concatenate(F_),[m_],free=np.concatenate(X_)))
    if hair:_strand(put,HM,cart,K,None if cart else R,None if cart else AD,None if cart else BS,SK,free)
    if stand or (stand is None and '运鱼推车' not in D.objects):_dummy(put,cart,np.asarray(Z['col/H'],float))
    bpy.context.view_layer.update();return root
def _strand(put,HM,cart,K,R,AD,BS,SK,free):
    """render script"""
    if cart:P=[*[K.at(a,b,h)[0][0] for a,b,h in((.93,.25,.004),(.88,.62,.0034),(.80,.84,.0032),(.69,.70,.0036),(.60,.45,.004),(.52,.62,.0034),(.46,.93,.005))]];e=P[-1];P+=[e+np.array(x) for x in((.014,.010,-.010),(.022,.013,-.030),(.018,.012,-.050))]
    else:
        L=lambda d,s,h:R.at(AD(d,s),BS(s),-h)[0][0];P=[L(.030,.215,.0034),L(.052,.180,.0030),L(.078,.150,.0030),L(.092,.122,.0034),L(.070,.100,.0036),K.at(.035,.88,.0042)[0][0],K.at(.080,.72,.0036)[0][0],K.at(.120,.78,.0036)[0][0],K.at(.170,.66,.0036)[0][0],K.at(.205,.46,.0044)[0][0]]
        e=P[-1];P+=[e+np.array(x) for x in((.006,.004,.014),(.016,.006,.030),(.019,.004,.048),(.010,.000,.062),(-.006,-.002,.066))]
    P=np.array(P);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.5)];n=220;x=np.linspace(0,t[-1],n);F=[(k,Vector(p)) for k,p in zip(t,P)];q=np.array([h19._cr(F,v)[:] for v in x])
    for _ in range(26):q[1:-1]=.5*q[1:-1]+.25*(q[:-2]+q[2:])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];q=np.stack([np.interp(np.linspace(0,s[-1],n),s,q[:,i]) for i in range(3)],1);u=np.linspace(0,s[-1],n);q+=np.c_[np.sin(u*180),np.cos(u*143+1),np.sin(u*211+2)]*.00045
    def push(c):
        for S_,h in {id(x[0]):(x[0],x[2]) for x in SK}.values():
            B=S_.P[::2,::2].reshape(-1,3);N=(S_.N*getattr(S_,'side',1.))[::2,::2].reshape(-1,3)
            for i in range(n):
                d=q[i]-B;j=(d*d).sum(1).argmin();z=d[j]@N[j]
                if (d[j]@d[j])<.007**2 and z<h+c:q[i]+=N[j]*(h+c-z)
    push(.0011)
    for _ in range(6):q[1:-1]=.5*q[1:-1]+.25*(q[:-2]+q[2:])
    push(.0006);q[1:-1]=.5*q[1:-1]+.25*(q[:-2]+q[2:])
    v=np.linspace(0,1,n);loose=_sm(.72,1,v) if cart else _sm(.66,1,v);o=_curves('那根头发',q[None],(.000035*(1-.55*v**6))[None],HM,free=np.maximum(free(q),.75*loose),t=v);o['mid']=[float(c) for c in q[int(n*.42)]];o['长']=float(s[-1]);put(o)
def _dummy(put,cart,H):
    """render script"""
    st=mat('假车钢',(.22,.23,.24),.38,.9,bump=.2,scale=60);wh=mat('假车白布',(.55,.55,.53),.85);y=lambda v:v-(6.3 if cart else 7.44);c=[Vector((a,y(b),d)) for a,b,d in((-.30,7.30,.76),(-.288,7.42,.95),(-.25,7.44,1.),(.25,7.44,1.),(.288,7.42,.95),(.30,7.30,.76))];cu=bpy.data.curves.new('假车_把','CURVE');cu.dimensions='3D';cu.bevel_depth=.0145;cu.bevel_resolution=6;sp=cu.splines.new('POLY');sp.points.add(5)
    for p,q in zip(sp.points,c):p.co=(*q,1)
    cu.materials.append(st);put(bpy.data.objects.new('假车_把',cu),False);y0,y1=(5.29,7.32) if cart else (6.9,7.32);put(box('假车_面',(0,y((y0+y1)/2),.74),(.72,y1-y0,.11),st,.004),False);O=ORG['cart' if cart else 'collar'];J,I=np.nonzero((H[:-1,:-1]>.7)&(H[1:,1:]>.7)&(H[1:,:-1]>.7)&(H[:-1,1:]>.7));k=J<176;J,I=J[k],I[k];w=H.shape[1];V=np.stack(np.broadcast_arrays(.40+.01*np.arange(w)[None]-O.x,5.6+.01*np.arange(len(H))[:,None]-O.y,np.minimum(H,.855)),-1).reshape(-1,3);n=J*w+I;put(_npmesh('假车_布',V,np.stack([n,n+1,n+w+1,n+w],1),[wh],free=np.zeros(len(V))),False)
