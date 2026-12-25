"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion,noise
from mathutils.kdtree import KDTree
D=bpy.data;C=bpy.context;PI=math.pi
_HERE=os.path.dirname(os.path.abspath(__file__));_BL=os.path.join(_HERE,'../sets/p21_hats.blend')

def _once(f):
    memo={}
    def g(*a,**k):
        i=(a,tuple(sorted(k.items())))
        if i not in memo:memo[i]=f(*a,**k)
        return memo[i]
    return g
class _N:
    """render script"""
    def __init__(s,name):
        s.mat=D.materials.new('P21帽_'+name);s.mat.use_nodes=True;s.t=s.mat.node_tree;s.t.nodes.clear();s.t.nodes.new('NodeFrame').name='LOOK'
    def __call__(s,kind,props=None,*ins,**kw):
        n=s.t.nodes.new('ShaderNode'+kind)
        for k,v in(props or {}).items():setattr(n,k,v)
        for k,v in [*enumerate(ins),*((k.replace('_',' '),v) for k,v in kw.items())]:
            if v is None:continue
            if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,n.inputs[k])
            else:n.inputs[k].default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and n.inputs[k].type=='RGBA' else v
        return n.outputs
    def m(s,op,a,b=None,c=None,clamp=False):return s('Math',dict(operation=op,use_clamp=clamp),a,b,c)[0]
    def rng(s,v,a,b,c,d):return s('MapRange',dict(interpolation_type='SMOOTHSTEP'),v,a,b,c,d)[0]
    def at(s,name):return s('Attribute',dict(attribute_name=name))['Fac']
    def nz(s,vec,sc,det=3.,rough=.55,dist=0.):return s('TexNoise',None,vec,Scale=sc,Detail=det,Roughness=rough,Distortion=dist)[0]
    def scale(s,vec,xyz):return s('VectorMath',dict(operation='MULTIPLY'),vec,xyz)[0]
    def mix(s,f,a,b):
        n=s.t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
        for i,v in((0,f),(6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,n.inputs[i])
            else:n.inputs[i].default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 else v
        return n.outputs[2]
    def bump(s,h,dist,st=1.,nor=None):return s('Bump',None,Strength=st,Distance=dist,Height=h,Normal=nor)[0]
    def end(s,x):s.t.links.new(x,s.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);return s.mat
def _unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def _mesh(name,V,Q,T=None,mats=(),mi=None,smooth=True):
    """render script"""
    T=np.zeros((0,3),int) if T is None else T;me=D.meshes.new('P21帽_'+name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.astype('f').ravel());me.loops.add(4*len(Q)+3*len(T));me.loops.foreach_set('vertex_index',np.concatenate([Q.ravel(),T.ravel()]).astype('i'))
    me.polygons.add(len(Q)+len(T));me.polygons.foreach_set('loop_start',np.concatenate([np.arange(len(Q))*4,4*len(Q)+np.arange(len(T))*3]).astype('i'))
    for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',mi.astype('i'))
    me.polygons.foreach_set('use_smooth',np.full(len(Q)+len(T),smooth));me.update(calc_edges=True);return me
def _attr(me,name,v):a=me.attributes.new(name,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(v,'f').ravel())
def _put(name,data,parent=None):
    o=D.objects.new('P21帽_'+name,data);c=D.collections.get('P21_帽')
    if not c:c=D.collections.new('P21_帽');C.scene.collection.children.link(c)
    c.objects.link(o);o.parent=parent;return o
def _pose(o,loc,rot_z,tilt,scale):o.location=loc;o.rotation_euler=(*tilt,rot_z);o.scale=(scale,)*3;return o
def show(root,keys):
    """render script"""
    for o in(root,*root.children_recursive):
        for f,v in keys:o.hide_render=not v;o.keyframe_insert('hide_render',frame=f)
        for fc in _fcs(o):
            if fc.data_path=='hide_render':
                for k in fc.keyframe_points:k.interpolation='CONSTANT'
def _fcs(o):
    a=o.animation_data and o.animation_data.action
    return [fc for ly in a.layers for st in ly.strips for b in st.channelbags for fc in b.fcurves] if a else []

_ACT={}
def _act(o,fn):
    """render script"""
    if o.name not in _ACT:
        q=o.matrix_basis.to_quaternion();o.rotation_mode='QUATERNION';o.rotation_quaternion=q;_ACT[o.name]=(o.location.copy(),q,[])
    l0,q0,L=_ACT[o.name];L.append(fn);s=C.scene;last=None
    for f in range(s.frame_start-1,s.frame_end+2):
        l=l0.copy();q=q0.copy()
        for g in L:d,r=g(f);l+=d;q=r@q
        if last and q.dot(last)<0:q.negate()
        last=q.copy();o.location=l;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    for fc in _fcs(o):
        if fc.data_path in('location','rotation_quaternion'):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return o
_Z=Vector((0,0,1))
def turn(root,f0,ang=.9,dur=None,lift=.004):
    """render script"""
    dur=dur or round(10+13*abs(ang));tl=root.matrix_basis.to_quaternion()
    def e(t):
        if t<=0:return 0.
        u=min(1,t);s=lambda x:(lambda y:y*y*y*(y*(6*y-15)+10))(max(0,min(1,x)));return .56*s(u/.54)+.44*s((u-.46)/.54)-.035*math.sin(PI*min(1,u/.16))*(u<.16)+.02*math.exp(-max(0,t-1)*4)*math.sin(max(0,t-1)*7)
    def g(f):
        t=(f-f0)/dur;u=max(0,min(1,t));w=math.sin(PI*u)**2;a=ang*e(t);return Vector((0,0,lift*w)),Quaternion(_Z,a)@Quaternion(Vector((math.cos(f0),math.sin(f0),0)),.035*w)
    return _act(root,g)
def nudge(root,f0,direction=None,ang=.16,keep=.35,slide=.010,r=.095):
    """render script"""
    d=Vector((math.cos(f0*1.7),math.sin(f0*1.7),0)) if direction is None else Vector((*direction[:2],0)).normalized();ax=_Z.cross(d);r*=root.scale[0]
    def g(f):
        t=f-f0
        if t<=0:return Vector((0,0,0)),Quaternion()
        a=max(0,ang*(keep*(1-math.exp(-t/2.))+(1-keep)*(1-math.exp(-t/1.6))*math.exp(-t/7.)*(.55+.45*math.cos(t*.7))));q=Quaternion(ax,a);p=d*r;return p-q@p+d*slide*(1-math.exp(-t/3.)),q
    return _act(root,g)

_NC,_ROW,_SEG,_SID=112,.0037,10,6
def _cat(t):
    t2=t*t;t3=t2*t;return np.stack([-.5*t+t2-.5*t3,1-2.5*t2+1.5*t3,.5*t+2*t2-1.5*t3,-.5*t2+.5*t3],-1),np.stack([-.5+2*t-1.5*t2,-5*t+4.5*t2,.5+4*t-4.5*t2,-t+1.5*t2],-1)
def _samp(G,u,v):
    """render script"""
    nv,nu=G.shape[:2];x=(u%1.)*nu;y=np.clip(v,0,1)*(nv-1);i=np.floor(x).astype(int);j=np.minimum(np.floor(y).astype(int),nv-2);A,dA=_cat(x-i);B,dB=_cat(y-j);p=0;pu=0;pv=0
    for b in range(4):
        J=np.clip(j-1+b,0,nv-1);r=0;ru=0
        for a in range(4):q=G[J,(i-1+a)%nu];r=r+q*A[...,a:a+1];ru=ru+q*dA[...,a:a+1]
        p=p+r*B[...,b:b+1];pu=pu+ru*B[...,b:b+1];pv=pv+r*dB[...,b:b+1]
    return p,_unit(np.cross(pu,pv))
def _poses(kind):
    """render script"""
    with D.libraries.load(_BL) as (a,b):b.meshes=[n for n in a.meshes if n.startswith('毛线_'+kind)]
    ms=sorted(b.meshes,key=lambda m:m.name);P=[];t=[]
    for m in ms:
        c=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',c);P.append(c.reshape(m['nv'],m['nu'],3).astype(float));t.append(m['t']);
    for m in ms:D.meshes.remove(m)
    return np.array(P),t
@_once
def _wool_mat(tone):
    """render script"""
    n=_N('毛线');uv=n('UVMap')[0];s=n('SeparateXYZ',None,uv);u,a=s[0],s[1];av=n.at('毛色');dirt=n.at('脏')
    ph=n.m('MULTIPLY_ADD',a,3.,n.m('MULTIPLY',u,1/.0062));ply=n.m('PINGPONG',ph,.5);ply=n.m('POWER',n.m('MULTIPLY',ply,2.),.55)
    fv=n('CombineXYZ',None,n.m('MULTIPLY_ADD',u,420.,n.m('MULTIPLY',a,4.)),n.m('MULTIPLY_ADD',a,26.,n.m('MULTIPLY',u,-2600.)),av)[0];fib=n.nz(fv,1.,3,.65)
    big=n.nz(n('TexCoord')['Object'],38.,3)
    lo,md,hi=[((.030,.031,.034),(.150,.153,.163),(.46,.46,.47)),((.004,.004,.005),(.016,.016,.018),(.07,.07,.074)),((.006,.008,.016),(.022,.029,.052),(.12,.13,.16))][tone]
    f=n.m('ADD',n.m('MULTIPLY',fib,.75),n.m('ADD',n.m('MULTIPLY',av,.26),n.m('MULTIPLY',big,.22)));c=n('ValToRGB',None,f)
    nd=c[0].node.color_ramp.elements;nd[0].position=.40;nd[0].color=(*lo,1);nd[1].position=.86;nd[1].color=(*hi,1);e=nd.new(.60);e.color=(*md,1)
    c=n.mix(n.m('SUBTRACT',1.,n.m('MULTIPLY_ADD',ply,.60,.40)),c[0],tuple(x*.35 for x in lo));c=n.mix(n.m('MULTIPLY',dirt,.55),c,(.030,.024,.018))
    h=n.m('ADD',ply,n.m('MULTIPLY',fib,.40));b=n('BsdfPrincipled',None,Base_Color=c,Roughness=.88,Sheen_Weight=.22,Sheen_Roughness=.45,Specular_IOR_Level=.18,Normal=n.bump(h,.00042,.9))
    return n.end(b[0])
class _Knit:
    """render script"""
    def __init__(s,G,L,seed=8,fuzz=34000,pills=70):
        r=np.random.default_rng(seed);s.r=r;NR=int(L/_ROW);S=_SEG;K=_SID;U=[];W=[];Z=[];RA=[];ring=[];UV=[];COL=[];off=0;Q=[];uvc=[]
        rad=np.linalg.norm(np.diff(np.concatenate([G,G[:,:1]],1),axis=1),axis=-1).sum(1)/(2*PI)
        a=np.arange(K)
        for j in range(NR):
            v=(j+.5)/NR;R=np.interp(v,np.linspace(0,1,len(rad)),rad);k=1 if R>.066 else 2 if R>.034 else 4 if R>.015 else 8;nc=_NC//k
            if R<.0045:break
            t=(np.arange(nc*S)+0.)/S;c=np.floor(t);fr=t-c;ci=c.astype(int);jt=r.normal(0,1,(nc,4))
            fade=np.clip((R-.03)/.04,0,1)
            w=t*k-fade*.24*np.cos(2*PI*(t*k)/4);rib=fade*np.clip(1.5*np.sin(2*PI*(t*k)/4),-1,1);sgn=np.where(((ci*k)//2)%2==0,1.,-1.) if k<=2 else np.ones(len(t))
            th=2*PI*fr;om=.155*(1+.12*jt[ci,0]);uu=w+k*(om*np.sin(2*th)*1.+.05*jt[ci,1]*np.sin(th)**2);vv=.92*np.cos(th)*(1+.07*jt[ci,2])+.10*jt[ci,3]*np.sin(th)**2
            zz=-sgn*.00085*np.cos(2*th)+.0017*rib
            m=nc*S;U.append(uu/_NC);W.append((j+.5+vv)/NR);Z.append(zz);RA.append(.00126*(1+.09*np.sin(t*2.3+j)+.05*r.normal(0,1,m))*min(1,.62+.38*R/.05)*(1.+.12*np.cos(2*th)));ring.append((off,m))
            i=np.arange(m)[:,None];i2=(i+1)%m;b=(a+1)%K;Q.append(np.stack([np.broadcast_to(off*K+i*K+a,(m,K)),off*K+i2*K+a,off*K+i2*K+b,off*K+i*K+b],-1).reshape(-1,4))
            y0=np.broadcast_to((i+j*777)*.0016,(m,K));y1=y0+.0016;A0=np.broadcast_to(a/K,(m,K));A1=A0+1/K;uvc.append(np.stack([np.stack([y0,A0],-1),np.stack([y1,A0],-1),np.stack([y1,A1],-1),np.stack([y0,A1],-1)],2).reshape(-1,2))
            COL.append(np.repeat(np.clip(.5+.16*r.normal(0,1,nc)+.10*r.normal(),0,1),S));off+=m
        s.U,s.W,s.Z,s.RA,s.COL=(np.concatenate(q) for q in(U,W,Z,RA,COL));s.ring=ring;s.Q=np.concatenate(Q);s.uv=np.concatenate(uvc);s.ny=off
        nx=np.empty(off,int);pv=np.empty(off,int)
        for o,m in ring:q=np.arange(m);nx[o:o+m]=o+(q+1)%m;pv[o:o+m]=o+(q-1)%m
        s.nx,s.pv=nx,pv

        vis=np.where(s.W<.96)[0];s.fi=r.choice(vis,fuzz);n=fuzz;s.fa=r.uniform(-.25,PI+.25,n);s.fl=np.clip(r.gamma(2.,.00085,n),.0006,.0075)[:,None];s.fd=r.normal(0,.75,(n,3));s.fe=r.normal(0,1.1,(n,3))
        pc=r.choice(vis[(s.Z[vis]>.001)&((s.W[vis]<.2)|(np.cos(2*PI*(s.U[vis]-.15))>.2))],pills);per=46;s.pi=np.repeat(pc,per);q=len(s.pi);s.pr=np.repeat(r.uniform(.0006,.0015,pills),per)[:,None];d0=_unit(r.normal(0,1,(q,3)));d1=_unit(np.cross(d0,r.normal(0,1,(q,3))));sq=np.array([1,1,.7]);s.pp=[(d0*math.cos(g)+d1*math.sin(g))*sq*r.uniform(.6,1.1,(q,1)) for g in(0,.8,1.6,2.4)]
        s.fw=_unit(r.normal(0,1,(n+q,3)))
    def strip(s,P,w):
        """render script"""
        a,b,c,e=P;wv=s.fw*w;return np.stack([a-wv,a+wv,b-wv,b+wv,c-wv*.8,c+wv*.8,e],1).reshape(-1,3)
    def at(s,G):
        p,N=_samp(G,s.U,s.W);p=p+N*s.Z[:,None];tg=_unit(p[s.nx]-p[s.pv]);b=_unit(np.cross(tg,N));n2=np.cross(b,tg);q=np.arange(_SID)*2*PI/_SID
        tube=(p[:,None]+s.RA[:,None,None]*(np.cos(q)[None,:,None]*b[:,None]+np.sin(q)[None,:,None]*n2[:,None])).reshape(-1,3)
        i=s.fi;d=b[i]*np.cos(s.fa)[:,None]+n2[i]*np.sin(s.fa)[:,None];o=p[i]+d*s.RA[i][:,None]*.8;g=np.array([0,0,-1.]);d1=_unit(d+s.fd*.6);d2=_unit(d1+s.fe*.7);d3=_unit(d2+s.fe*.8+g*.4);F=[o,o+d1*s.fl*.35,o+(d1+d2)*s.fl*.35,o+(d1+d2+d3)*s.fl*.35]
        i=s.pi;c=p[i]+N[i]*(s.RA[i][:,None]+s.pr*.55);H=[c+x*s.pr for x in s.pp]
        return np.concatenate([tube,s.strip([np.concatenate(x) for x in zip(F,H)],.000032)])
    def mesh(s,G,mat):
        V=s.at(G);o=s.ny*_SID;n=len(s.fw);k=o+np.arange(n)[:,None]*7;Q=np.concatenate([s.Q,k+[0,1,3,2],k+[2,3,5,4]]);T=k+np.array([[4,5,6]]);me=_mesh('毛线帽',V,Q,T,[mat]);r=np.random.default_rng(3)
        _attr(me,'毛色',np.concatenate([np.repeat(s.COL,_SID),np.repeat(np.clip(r.normal(.72,.2,n),0,1),7)]));edge=np.exp(-((s.W-.205)/.03)**2)*.8*(.4+.6*np.sin(s.U*17)**2);_attr(me,'脏',np.concatenate([np.repeat(edge,_SID),np.zeros(n*7)]))
        uv=np.concatenate([s.uv,np.full((8*n+3*n,2),.3)]).astype('f');l=me.uv_layers.new(name='UV');l.data.foreach_set('uv',uv.ravel());return me
def beanie(loc=(0,0,0),rot_z=0,tilt=(0,0),scale=1.,tone=0,on='平面',lod=1.):
    """render script"""
    P,t=_poses(on);L=np.linalg.norm(np.diff(P[0].mean(1)*0+P[0][:,0],axis=0),axis=-1).sum();K=_Knit(P[0],L,fuzz=int(34000*lod),pills=int(70*lod));me=K.mesh(P[-1],_wool_mat(tone));o=_put('毛线帽',me);o.shape_key_add(name='塌定')
    for i in range(len(P)-1):k=o.shape_key_add(name=f'塌{i}');k.data.foreach_set('co',K.at(P[i]).astype('f').ravel());k.value=0
    o['塌的时间']=t;return _pose(o,loc,rot_z,tilt,scale)
def settle(root,f0,f1):
    """render script"""
    t=list(root['塌的时间']);t=[.35*a+.65*i/(len(t)-1) for i,a in enumerate(t)];ks=[root.data.shape_keys.key_blocks[f'塌{i}'] for i in range(len(t)-1)]
    for f in range(int(f0)-1,int(f1)+2):
        x=max(0,min(1,(f-f0)/max(1,f1-f0)));T=(1-(1-x)**1.75);T+=.018*(math.tanh((x-.30)/.02)-math.tanh((x-.30)/.12))+.012*(math.tanh((x-.52)/.02)-math.tanh((x-.52)/.12));T=max(0,min(1,T))
        i=max(j for j in range(len(t)) if t[j]<=T+1e-9);i=min(i,len(t)-2);h=(T-t[i])/(t[i+1]-t[i])
        for j,k in enumerate(ks):k.value=1-h if j==i else h if j==i+1 else 0.;k.keyframe_insert('value',frame=f)
    return root

def _grid(prof,nu,nv,ex=.95,ey=1.05,deform=None):
    """render script"""
    P=np.array(prof,float);L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];s=np.linspace(0,L[-1],nv);v=s/L[-1];t=np.arange(nu)*2*PI/nu;k=np.array([1,2,3,2,1.])/9
    f=lambda c:np.convolve(np.pad(np.interp(s,L,c),2,mode='reflect',reflect_type='odd'),k,'valid');R,Z=np.maximum(f(P[:,0]),2e-4),f(P[:,1]);T,V=np.meshgrid(t,v);G=np.stack([R[:,None]*np.cos(T)*ex,R[:,None]*np.sin(T)*ey,np.repeat(Z[:,None],nu,1)],-1)
    return deform(G,T,V) if deform else G
def _frame(G):
    """render script"""
    du=_unit(np.roll(G,-1,1)-np.roll(G,1,1));dv=_unit(np.gradient(G,axis=0));N=_unit(np.cross(du,dv));return N,du,_unit(np.cross(N,du))
def _gmesh(name,G,mats,mi=None,flip=False):
    nv,nu=G.shape[:2];i=np.arange(nv-1)[:,None]*nu+np.arange(nu);j=np.arange(nv-1)[:,None]*nu+(np.arange(nu)+1)%nu;Q=np.stack([i,j,j+nu,i+nu],-1).reshape(-1,4);return _mesh(name,G.reshape(-1,3),Q[:,::-1] if flip else Q,None,mats,mi)
def _wave(T,Z,s,k=1.):return (np.sin(2*T*k+9*Z+s)+.7*np.sin(3*T*k-14*Z+2.3*s)+.5*np.sin(5*T*k+23*Z+s*3.1))/1.5
_FURS={
 '筒':([(.090,-.002),(.099,.000),(.105,.010),(.109,.028),(.1085,.050),(.105,.069),(.098,.086),(.085,.101),(.064,.112),(.036,.118),(.0005,.120)],18,-.95),
 '翻边':([(.090,-.002),(.101,.000),(.110,.012),(.114,.035),(.115,.058),(.111,.072),(.103,.077),(.094,.073),(.089,.064),(.090,.076),(.089,.092),(.078,.108),(.055,.117),(.028,.120),(.0005,.121)],20,1.0),
 '软':([(.088,-.002),(.095,.000),(.098,.012),(.099,.026),(.108,.036),(.123,.048),(.127,.062),(.119,.078),(.099,.090),(.070,.097),(.035,.099),(.0005,.0985)],16,-.35)}
_PRESS={'筒':[(-1.9,.078,.046,.1),(.35,.060,.034,-1.4)],'翻边':[(-1.3,.045,.040,-.2),(1.9,.110,.045,2.4)],'软':[(-2.4,.070,.050,.5),(.9,.088,.042,-1.8)]}
@_once
def _mink_mat(tone):
    """render script"""
    n=_N('貂毛');h=n('HairInfo');root,mid,tip=[((.0065,.0045,.0038),(.0048,.0037,.0034),(.022,.0165,.0135)),((.030,.016,.010),(.034,.017,.010),(.060,.032,.019)),((.13,.095,.065),(.25,.19,.13),(.07,.045,.03))][tone]
    c=n.mix(n.rng(h['Intercept'],.35,1,0,1),n.mix(n.rng(h['Intercept'],0,.4,0,1),root,mid),tip);c=n('HueSaturation',None,.5,1.,n.m('MULTIPLY',n.rng(h['Random'],0,1,.6,1.5),n.at('皮')),1.,c)[0]
    b=n('BsdfHairPrincipled',dict(parametrization='COLOR'));p=b[0].node
    for k,v in(('Roughness',.20),('Radial Roughness',.42),('Random Roughness',.35),('Coat',.35),('Random Color',.0)):
        if k in p.inputs:p.inputs[k].default_value=v
    n.t.links.new(c,p.inputs['Color']);return n.end(b[0])
def _flat(name,col,rough,bump=.0002,sc=900,sheen=0.,stretch=(1,1,1),var=.35,spec=.3):
    n=_N(name);o=n.scale(n('TexCoord')['Object'],stretch);t=n.nz(o,sc,4);g=n.nz(n('TexCoord')['Object'],30,4);c=n.mix(n.m('MULTIPLY',n.m('ADD',t,g),.5),tuple(x*(1-var) for x in col),tuple(x*(1+var) for x in col))
    return n.end(n('BsdfPrincipled',None,Base_Color=c,Roughness=rough,Sheen_Weight=sheen,Specular_IOR_Level=spec,Normal=n.bump(t,bump))[0])
@_once
def _skin_mat(tone):return _flat('貂底绒',[(.0035,.0026,.0022),(.014,.008,.005),(.075,.055,.038)][tone],1.,.0012,520,stretch=(1,1,.3),spec=.05)
@_once
def _satin(tone=0):
    """render script"""
    n=_N('缎里');o=n('TexCoord')['Object'];w=n.nz(n.scale(o,(60,60,2200)),1.,3);z=n('SeparateXYZ',None,o)[2];st=n.nz(o,45,5);col=[(.040,.010,.012),(.030,.026,.022),(.10,.085,.06)][tone]
    d=n.m('MULTIPLY',n.rng(z,.055,.0,0,1),n.rng(st,.35,.65,.2,1));c=n.mix(n.m('MULTIPLY',d,.7),n.mix(w,tuple(x*.75 for x in col),tuple(x*1.2 for x in col)),(.022,.016,.010))
    return n.end(n('BsdfPrincipled',None,Base_Color=c,Roughness=n.m('MULTIPLY_ADD',d,.2,.34),Specular_IOR_Level=.5,Anisotropic=.6,Normal=n.bump(n.m('ADD',w,n.m('MULTIPLY',st,2.)),.0003,.5))[0])
@_once
def _fur(form,tone,seed,lod):
    r=np.random.default_rng(seed*31+7);prof,ns,phi0=_FURS[form];ph=seed*1.7;press=[(a+(seed%3)*.8*(1 if i else -1),z,R,d) for i,(a,z,R,d) in enumerate(_PRESS[form])]
    def deform(G,T,V):
        c0=G.copy();rr=np.linalg.norm(G[...,:2],axis=-1);side=np.clip(rr/.07,0,1);seam=np.exp(-((np.abs((T*ns/(2*PI)+.12*np.sin(V*9+ph))%1.-.5)-.5)/.075)**2)*side
        seam=seam*np.clip((V-.07)/.08,0,1);N=_frame(G)[0];up=np.clip((G[...,2]-.03)/.07,0,1);G=G-N*(.0032*seam)[...,None]+N*(.0032*_wave(T,G[...,2]*3,ph)*(.35+.65*up))[...,None]
        for a,z,R,d in press:
            b=np.array([math.cos(a)*.1,math.sin(a)*.1,z]);q=np.exp(-(np.linalg.norm(c0-b,axis=-1)/R)**2);G=G-N*(.0065*q)[...,None]
        if form=='软':k=up**1.5;G[...,0]+=.022*k;G[...,1]+=-.012*k;G[...,2]-=.020*k*np.clip(G[...,0]/.12,-.3,1)
        G[...,2]-=.006*up*np.exp(-(G[...,0]**2+G[...,1]**2)/.0025)
        return G
    G=_grid(prof,128,72,deform=deform);N,eu,ev=_frame(G);nv,nu=G.shape[:2]

    H=np.concatenate([G,G[:,:1]],1);ar=np.linalg.norm(np.cross(H[:-1,1:]-H[:-1,:-1],H[1:,:-1]-H[:-1,:-1]),axis=-1);ar[:3]*=.35;cum=np.cumsum(ar.ravel())/ar.sum();n=int(118000*lod);q=np.minimum(np.searchsorted(cum,r.random(n)),ar.size-1);J,I=np.divmod(q,nu);fu,fv=r.random(n),r.random(n)
    def smp(A):I2=(I+1)%nu;return ((A[J,I]*(1-fu)[:,None]+A[J,I2]*fu[:,None])*(1-fv)[:,None]+(A[J+1,I]*(1-fu)[:,None]+A[J+1,I2]*fu[:,None])*fv[:,None])
    p,nn,U,V_=smp(G),_unit(smp(N)),_unit(smp(eu)),_unit(smp(ev));th=(I+fu)*2*PI/nu;v=(J+fv)/(nv-1);rr=np.linalg.norm(p[:,:2],axis=1);top=np.clip((p[:,2]-prof[-1][1]+.022)/.014,0,1)*(rr<.092)
    sg=(th*ns/(2*PI)+.12*np.sin(v*9+ph))%1.-.5;near=np.exp(-((.5-np.abs(sg))/.11)**2)*np.clip(rr/.06,0,1)
    phi=phi0+.38*_wave(th,p[:,2]*5,ph+1)+.95*sg+top*(.45*np.sin(th+ph)-phi0*.75);lift=.31+.10*_wave(th,p[:,2]*9,ph+4,2)+.10*r.normal(0,1,n)
    gd=r.random(n)<.46;ln=np.where(gd,np.clip(r.gamma(20,.00103,n),.011,.033),np.clip(r.gamma(16,.00068,n),.006,.016));ln*=(1-.30*near)*(1+.13*_wave(th,p[:,2]*7,ph+7,2.));ln*=np.clip((v-.0)/.05,.55,1)
    if form=='翻边':groove=np.exp(-((v-.56)/.045)**2);ln*=1-.45*groove
    st=gd&(r.random(n)<.05);lift=np.where(gd,lift+.45*st,lift+.75);ln=np.where(st,ln*1.22,ln)
    for a,z,R,d in press:
        b=np.array([math.cos(a)*.1,math.sin(a)*.1,z]);x=np.linalg.norm(p-b,axis=1)/R;w=1/(1+np.exp((x-.95)*9));phi=phi*(1-w)+(d+.5*np.sin(x*3))*w;lift=lift*(1-w*.72)+.28*np.exp(-((x-1.08)/.13)**2);ln=ln*(1-.06*w)
    def bunch(cell,k):
        """render script"""
        m=max(8,int(k));c=r.choice(n,m,replace=False);t=KDTree(m)
        for i,j in enumerate(c):t.insert(p[j],i)
        t.balance();return c[np.fromiter((t.find(x)[1] for x in p),int,n)]
    lean=np.cos(phi)[:,None]*U+np.sin(phi)[:,None]*V_;d=_unit(lean+nn*np.clip(lift,.06,2.)[:,None]+r.normal(0,.075,(n,3)));K=5;s=np.linspace(0,1,K);sag=np.array([0,0,-1.])
    Q=p[:,None]+(d*ln[:,None])[:,None]*s[None,:,None]+((lean*.30-nn*.20*np.clip(lift,0,1)[:,None]+sag*.10)*ln[:,None])[:,None]*(s**2)[None,:,None];Q+=(r.normal(0,1,(n,3))*ln[:,None]*.05)[:,None]*(np.sin(s*PI*1.4))[None,:,None]
    for cnt,am in((5200*min(1,lod+.3),.52),(900,.30)):
        c=bunch(0,cnt);L=ln/ln[c];w=(am*np.where(gd,1.,.45)*r.uniform(.35,1.15,n))[:,None]*s[None]**1.6;tgt=p[c][:,None]+(Q[c]-p[c][:,None])*np.clip(L,.6,1.35)[:,None,None];w=w*(np.linalg.norm(p-p[c],axis=1)<.016)[:,None];Q=Q*(1-w[...,None])+tgt*w[...,None]

    h=np.einsum('nki,ni->nk',Q-p[:,None],nn);lo=.0006+s*.0012;Q+=np.maximum(0,lo[None]-h)[...,None]*nn[:,None]*(s>0)[None,:,None]

    zl=.0008+.0022*r.random(n)[:,None]*s[None];de=np.maximum(0,zl-Q[...,2]);e=p*np.array([1,1,0]);e=_unit(e);Q[...,2]+=de;Q+=e[:,None]*(de*.55)[...,None]
    hc=D.hair_curves.new('P21帽_貂毛');hc.add_curves([K]*n);hc.attributes['position'].data.foreach_set('vector',Q.astype('f').ravel());rad=np.where(gd,.000082,.000058)[:,None]*np.array([.8,1.,1.05,.72,.07])*(1 if lod>.8 else 1.25 if lod>.4 else 1.7)*r.uniform(.8,1.2,n)[:,None]
    a=hc.attributes.get('radius') or hc.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',rad.astype('f').ravel());a=hc.attributes.new('皮','FLOAT','CURVE');sh=.80+.45*np.exp(-(sg/.16)**2)*0+.35*np.abs(sg)*2-.18*near+.10*np.sin(np.floor(th*ns/(2*PI)+.5)*12.9);a.data.foreach_set('value',np.where(gd,sh,sh*.8).astype('f'));hc.materials.append(_mink_mat(tone))

    zt=prof[-1][1]-.010;LI=_grid([(.0935,-.0015),(.0885,.0005),(.0875,.008),(.0872,.030),(.0872,.031),(.0868,.0315),(.0865,.05),(.080,zt-.025),(.060,zt-.008),(.03,zt-.002),(.0005,zt)],96,40);mi=np.repeat((np.arange(39)>12).astype(int),96)
    rk=np.linalg.norm(LI[...,:2],axis=-1);LI*=1+(.012*np.sin(np.arange(96)*2*PI/96*24)*np.clip((LI[...,2]-.035)/.03,0,1)*np.clip(rk/.05,0,1))[...,None]*np.array([1,1,.0])
    return hc,_gmesh('貂皮板',G,[_skin_mat(tone)]),_gmesh('帽里',LI,[_gros((.012,.011,.012)),_satin(0)],mi,True)
def mink(loc=(0,0,0),rot_z=0,form='筒',tone=0,seed=0,tilt=(0,0),scale=1.,lod=1.):
    """render script"""
    h,b,l=_fur(form,tone,seed,lod);o=_put('貂皮帽',b);_put('貂毛',h,o);_put('貂帽里',l,o);return _pose(o,loc,rot_z,tilt,scale)
@_once
def _gros(col,sweat=0.):
    """render script"""
    n=_N('罗缎');uv=n('SeparateXYZ',None,n('TexCoord')['Object']);ang=n.m('ARCTAN2',uv[1],uv[0]);x=n.m('MULTIPLY',ang,.093);rib=n.m('PINGPONG',n.m('DIVIDE',x,.00105),.5);rib=n.m('POWER',n.m('MULTIPLY',rib,2.),.6);o=n('TexCoord')['Object'];fi=n.nz(n.scale(o,(900,900,4000)),1.,2);big=n.nz(o,36,5);z=uv[2]
    c=n.mix(n.m('MULTIPLY',n.rng(rib,.6,1,0,1),n.rng(big,.45,.7,.1,.6)),n.mix(fi,tuple(q*.7 for q in col),tuple(q*1.25 for q in col)),tuple(q*2.2+.012 for q in col))
    if sweat:e=n.m('MULTIPLY',n.rng(n.m('ABSOLUTE',n.m('SUBTRACT',z,n.m('MULTIPLY_ADD',big,.020,.0065))),.0002,.0022,1,0),n.rng(n.nz(o,14,2),.42,.62,0,sweat));c=n.mix(e,c,(.14,.13,.115))
    return n.end(n('BsdfPrincipled',None,Base_Color=c,Roughness=n.rng(rib,0,1,.62,.40),Specular_IOR_Level=.45,Normal=n.bump(n.m('ADD',rib,n.m('MULTIPLY',fi,.25)),.00028,.8))[0])

@_once
def _felt_mat(tone,worn=1.):
    """render script"""
    n=_N('毡');o=n('TexCoord')['Object'];col=[(.0095,.0092,.0098),(.060,.060,.064),(.105,.062,.034)][tone]
    w=n('TexNoise',None,o,Scale=260.,Detail=2.);wo=n('VectorMath',dict(operation='MULTIPLY_ADD'),w['Color'],(.004,.004,.004),o)[0]
    f1=n.nz(n.scale(wo,(1,1,.25)),1900,3,.6);f2=n.nz(n.scale(wo,(.25,1,1)),1700,3,.6);fib=n.m('MAXIMUM',f1,f2);big=n.nz(o,22,5);mot=n.nz(o,120,4)
    edge,gr,dust=n.at('磨'),n.at('油'),n.at('灰')
    c=n.mix(n.rng(fib,.45,.75,0,1),tuple(x*.55 for x in col),tuple(x*1.75+.004 for x in col));c=n('HueSaturation',None,.5,1.,n.m('MULTIPLY_ADD',n.m('ADD',big,n.m('MULTIPLY',mot,.35)),.45,.70),1.,c)[0]
    c=n.mix(n.m('MULTIPLY',n.m('MULTIPLY',edge,n.rng(n.nz(o,90,4),.38,.62,.15,1)),.55*worn),c,tuple(x*2.4+.035 for x in col));c=n.mix(n.m('MULTIPLY',gr,.60*worn),c,tuple(x*.35 for x in col))
    sp=n('TexVoronoi',None,o,Scale=420.);sk=n.m('MULTIPLY',n.rng(sp['Distance'],.07,.16,1,0),n.m('GREATER_THAN',n('SeparateXYZ',None,sp['Color'])[0],.955));c=n.mix(n.m('MULTIPLY',n.m('ADD',n.m('MULTIPLY',dust,n.rng(n.m('ADD',n.m('MULTIPLY',fib,.6),n.m('MULTIPLY',mot,.4)),.45,.75,.02,.16)),n.m('MULTIPLY',sk,.5)),worn),c,(.21,.19,.165))
    return n.end(n('BsdfPrincipled',None,Base_Color=c,Roughness=n.m('SUBTRACT',.96,n.m('MULTIPLY',gr,.42)),Sheen_Weight=n.m('SUBTRACT',.20,n.m('MULTIPLY',gr,.18)),Sheen_Roughness=.35,Specular_IOR_Level=.12,Normal=n.bump(n.m('ADD',fib,n.m('MULTIPLY',mot,.6)),.00030,.7))[0])
@_once
def _fuzz_mat(col):
    n=_N('绒');h=n('HairInfo');b=n('BsdfPrincipled',None,Base_Color=n.mix(h['Random'],tuple(x*.7 for x in col),tuple(x*2.6+.01 for x in col)),Roughness=.8,Specular_IOR_Level=.2);return n.end(b[0])
def _fuzz(name,G,mat,n,seed,ln,rad,keep=None,flat=.7):
    """render script"""
    r=np.random.default_rng(seed);N,eu,ev=_frame(G);nv,nu=G.shape[:2];H=np.concatenate([G,G[:,:1]],1);ar=np.linalg.norm(np.cross(H[:-1,1:]-H[:-1,:-1],H[1:,:-1]-H[:-1,:-1]),axis=-1);cum=np.cumsum(ar.ravel())/ar.sum();q=np.minimum(np.searchsorted(cum,r.random(n)),ar.size-1);J,I=np.divmod(q,nu);a,b=r.random((2,n,1));I2=(I+1)%nu
    f=lambda A:(A[J,I]*(1-a)+A[J,I2]*a)*(1-b)+(A[J+1,I]*(1-a)+A[J+1,I2]*a)*b
    p,nn,U,V=f(G),_unit(f(N)),f(eu),f(ev)
    if keep is not None:k=r.random(n)<f(keep[...,None])[:,0];p,nn,U,V=p[k],nn[k],U[k],V[k];n=len(p)
    l=np.clip(r.gamma(3.,ln/3,(n,1)),ln*.25,ln*3.2);d=_unit(nn*(1-flat*r.random((n,1)))+U*r.normal(0,.7,(n,1))+V*r.normal(0,.7,(n,1)));d=np.where(((d*nn).sum(1)<.12)[:,None],_unit(d+nn*.35),d);e=_unit(d+r.normal(0,.7,(n,3)));e=np.where(((e*nn).sum(1)<0)[:,None],e-2*(e*nn).sum(1)[:,None]*nn,e);Q=np.stack([p,p+d*l*.5,p+(d+e)*l*.5],1)
    h=D.hair_curves.new('P21帽_'+name);h.add_curves([3]*n);h.attributes['position'].data.foreach_set('vector',Q.astype('f').ravel());x=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');x.data.foreach_set('value',np.tile(np.array([rad,rad*.9,rad*.3],'f'),n));h.materials.append(mat);return h
def _label(lines,w,h,mat_bg,mat_ink,bend,parent):
    """render script"""
    V=[];F=[]
    nx,ny=16,8
    if mat_bg:
        g=np.array([[bend((i/nx-.5)*w,(j/ny-.5)*h,.0004) for i in range(nx+1)] for j in range(ny+1)]);i=np.arange(ny)[:,None]*(nx+1)+np.arange(nx);Q=np.stack([i,i+1,i+nx+2,i+nx+1],-1).reshape(-1,4);_put('帽标',_mesh('帽标',g.reshape(-1,3),Q,None,[mat_bg]),parent)
    for t,sz,y in lines:
        c=D.curves.new('P21帽_字','FONT');c.body=t;c.size=sz;c.align_x='CENTER';c.align_y='CENTER';c.resolution_u=3;o=D.objects.new('字',c);me=D.meshes.new_from_object(o);D.objects.remove(o);D.curves.remove(c)
        for v in me.vertices:v.co=bend(v.co.x,v.co.y+y,.0007)
        me.materials.append(mat_ink);_put('帽标字',me,parent)
@_once
def _leather():
    """render script"""
    n=_N('汗带');o=n('TexCoord')['Object'];s=n('SeparateXYZ',None,o);fr=n.rng(s[1],.02,-.085,0,1);st=n.nz(o,40,5);d=n.m('MULTIPLY',n.rng(n.m('ADD',n.m('MULTIPLY',fr,.6),n.m('MULTIPLY',st,.8)),.45,.80,.12,1),n.rng(s[2],.036,.012,.15,1));ring=n.m('MULTIPLY',n.rng(n.m('ABSOLUTE',n.m('SUBTRACT',d,.55)),.0,.09,1,0),.5)
    g=n('TexVoronoi',None,o,Scale=1500.)[0];c=n.mix(d,(.135,.070,.034),(.022,.012,.008));c=n.mix(ring,c,(.17,.13,.09));return n.end(n('BsdfPrincipled',None,Base_Color=c,Roughness=n.m('MULTIPLY_ADD',st,.3,.26),Specular_IOR_Level=.45,Normal=n.bump(n.m('ADD',n.m('MULTIPLY',g,.5),st),.0004,.5))[0])
GOLD=_once(lambda:_flat('烫金',(.42,.27,.09),.45,.0001,2500,spec=.7))
def _bow_mat():return _gros((.0085,.0085,.0095),.6)
@_once
def _fedora(tone,seed):

    r=np.random.default_rng(seed+40);nu=288;t=np.arange(nu)*2*PI/nu;cs,sn=np.cos(t),np.sin(t);AX,AY=.0885,.0985;ph=seed*2.1
    def crown(x_,y_,off):
        rr=np.hypot(x_,y_);yy=(y_+1)/2;w=.17+.30*yy;d=.0330*np.exp(-(x_/w)**2)*np.clip(1.12-.75*(rr)**5,0,1)*(.70+.30*np.clip(1.4-yy,0,1));return .1120-.0050*(y_)-.0045*rr**6-d+off
    rows=[];tag=[]
    curl=lambda q:q*q*(.0150*np.abs(cs)**1.6+.0040*np.clip(sn,0,1)-.0125*np.clip(-sn,0,1)**1.5+.0016*np.sin(3*t+ph)+.0010*np.sin(5*t+2*ph))
    def brim(q,z):e=q*.060;return np.stack([(AX+e*(1-.05*np.clip(-sn,0,1)))*cs,(AY+e)*sn,z+curl(q)+.0010*q*np.sin(7*t+ph)],-1)
    for q in np.linspace(.10,.955,17):rows.append(brim(q,-.0011));tag.append(0)
    for a in np.linspace(-1.2,1.2,7):b=brim(.965,0);out=np.stack([cs,sn,0*cs],-1);rows.append(b+out*.0014*math.cos(a)+np.array([0,0,1.])*.0011*math.sin(a)*1.0);tag.append(1)
    for q in np.linspace(.955,.06,20):rows.append(brim(q,.0011));tag.append(2)
    for a in np.linspace(0,1,5)[1:]:rows.append(np.stack([(AX+.0036*(1-a)**2)*cs,(AY+.0036*(1-a)**2)*sn,0*cs+.0012+.0040*a**1.5],-1));tag.append(3)
    H0=.0955
    for a in np.linspace(.07,1,30):
        z=H0*a;k=1-.105*a**1.7;tz=z-.0045*a**4*sn;px=np.exp(-(((np.abs(cs*AX*k)-.050)/.026)**2+((sn*AY*k+.074)/.030)**2))*np.clip((z-.032)/.045,0,1)**1.2
        rows.append(np.stack([AX*k*cs*(1-.24*px),AY*k*sn+.0085*px,tz+0*cs],-1));tag.append(3)
    top=rows[-1].copy();kx,ky=.895*AX,.895*AY;TA=np.linspace(0,1,34)
    for a in TA[1:]:
        s=math.cos(a*PI/2)**.80 if a<1 else 0.;s=max(s,.004);x_,y_=s*cs,s*sn;z=crown(x_,y_,0);b=np.clip(a/.30,0,1);b=b*b*(3-2*b)
        base=np.stack([top[:,0]*s,top[:,1]*s,top[:,2]+(z-top[:,2])*(1-(1-b)**2)],-1);px=np.exp(-(((np.abs(base[:,0])-.044)/.024)**2+((base[:,1]+.070)/.026)**2));base[:,2]-=.0050*px;rows.append(base);tag.append(4)
    G=np.array(rows);tag=np.array(tag);i0=int(np.argmax((tag==3)&(G[...,2].mean(1)>.047)))
    for _ in range(14):
        g=G.copy();g[i0:-1]=.5*G[i0:-1]+.25*(G[i0-1:-2]+G[i0+1:]);g[i0:-1]=.5*g[i0:-1]+.25*(np.roll(g[i0:-1],3,1)+np.roll(g[i0:-1],-3,1));G=g
    G[-1,:,2]=G[-2,:,2].mean()
    N=_frame(G)[0];zz=G[...,2];G=G+N*(.0011*_wave(np.broadcast_to(t,zz.shape),zz*2,ph,1.)*(np.isin(tag,(3,4)))[:,None]*np.clip(zz/.05,0,1))[...,None]
    pr=np.linalg.norm(G[...,:2]-G[-1,:,:2].mean(0),axis=-1);pk=(tag==4)&(pr.max(1)<.020);z0=G[np.where(pk)[0][0]-1,:,2];zc=z0.mean()-.0004
    for j in np.where(pk)[0]:q=min(1,pr[j].mean()/.020)**2;G[j,:,2]=zc+(z0-zc)*q
    fing=lambda x,y,z,R:np.exp(-(((np.abs(G[...,0])-x)**2+(G[...,1]-y)**2+(G[...,2]-z)**2)/R**2));grease=np.clip(fing(.045,-.066,.088,.020)*1.1+.5*fing(.04,-.150,.0,.028)+.35*np.exp(-((G[...,1]+.02)/.05)**2-((np.abs(G[...,0])-.055)/.014)**2)*(tag==4)[:,None],0,1)
    wear=np.zeros(zz.shape);wear[tag==1]=1.;wear[np.where(tag==2)[0][:2]]=.55;wear[np.where(tag==0)[0][-2:]]=.4;ridge=np.exp(-((zz-zz[tag==4].max(0)[None])/.0022)**2)*(np.isin(tag,(3,4)))[:,None];wear=np.clip(wear+.40*ridge+.7*fing(.045,-.066,.090,.010),0,1);dust=np.clip(N[...,2],0,1)**2*np.isin(tag,(2,4))[:,None]
    me=_gmesh('礼帽',G,[_felt_mat(tone)]);_attr(me,'磨',wear);_attr(me,'油',grease);_attr(me,'灰',dust);col=[(.0095,.0092,.0098),(.060,.060,.064),(.105,.062,.034)][tone];kp=np.clip(1.-.75*grease-.35*(wear>.9),0,1);kp[tag==0]*=.35;kp[(tag==3)[:,None]&(zz>.004)&(zz<.043)]=0
    fz=_fuzz('毡绒',G,_fuzz_mat(col),64000,seed+5,.00095,.000011,kp)

    zs=np.linspace(0,1,14);R_=[]
    for q in zs:
        z=.0052+.038*q;k=1-.105*(z/H0)**1.7;g=.0009+.0006*q**3+.0004*math.sin(PI*q);R_.append(np.stack([(AX*k+g+.0003*np.sin(6*t+ph))*cs,(AY*k+g)*sn,z-.0045*(z/H0)**4*sn+.0006*np.sin(2*t+ph)],-1))
    edge_in=[x-_unit(x*np.array([1,1,0]))*.0010 for x in(R_[0],R_[-1])];B=np.array([edge_in[0]]+R_+[edge_in[1]]);band=_gmesh('帽带',B,[_bow_mat()])

    V=[];Q=[]
    def slab(path,w0,w1,zc,th=.00055,wob=0.):
        """render script"""
        P=np.array(path);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];nn=np.stack([-T[:,1],T[:,0]],1);m=len(P);b=len(V)*0+sum(len(v) for v in V);U_=np.linspace(-1,1,9);out=[]
        for sd in(1,-1):
            for i in range(m):
                s_,d_=P[i]+nn[i]*th*sd*.5;w=w0+(w1-w0)*i/(m-1)
                for u in U_:
                    z=zc+u*w/2+wob*math.sin(i*.5)*.4;k=1-.105*(z/H0)**1.7;an=PI+s_/AX;rad=np.array([AX*k*math.cos(an),AY*k*math.sin(an)]);nr=np.array([math.cos(an),math.sin(an)*AX/AY]);nr/=np.linalg.norm(nr);dd=d_+.0016-.0004*u*u;out.append((*(rad+nr*dd),z))
        V.append(np.array(out));c=9;f=lambda i,j,s:b+s*m*c+i*c+j
        for i in range(m-1):
            for j in range(c-1):Q.append((f(i,j,0),f(i,j+1,0),f(i+1,j+1,0),f(i+1,j,0)));Q.append((f(i,j,1),f(i+1,j,1),f(i+1,j+1,1),f(i,j+1,1)))
            Q.append((f(i,0,0),f(i+1,0,0),f(i+1,0,1),f(i,0,1)));Q.append((f(i,c-1,0),f(i,c-1,1),f(i+1,c-1,1),f(i+1,c-1,0)))
        for i in(0,m-1):
            for j in range(c-1):Q.append((f(i,j,0),f(i,j,1),f(i,j+1,1),f(i,j+1,0)))
    a=np.linspace(-PI/2,PI/2,9);L_=.026
    for sg in(1,-1):lp=[(0,.0002)]+[(sg*x,.0003) for x in np.linspace(.003,L_-.002,8)]+[(sg*(L_-.002+.0021*math.cos(x)),.0017+.0014*math.sin(x)) for x in a]+[(sg*x,.0031-.0010*(1-x/L_)**2) for x in np.linspace(L_-.002,.0,9)];slab(lp,.0355,.0335,.0242)
    slab([(x,.0041-.0032*(abs(x)/.0075)**4) for x in np.linspace(-.0075,.0075,13)],.0385,.0385,.0242)
    bow=_mesh('帽结',np.concatenate(V),np.array(Q),None,[_bow_mat()])

    sh=[i for i in range(len(G)) if tag[i]>=3];sh=[i for i in sh if G[i,:,2].mean()>.008];NN=_frame(G)[0];inn=lambda i,d:(G[i]-NN[i]*d)[::3];e0=np.stack([AX*cs,AY*sn,0*cs],-1)[::3];ou=_unit(e0)
    LI=[e0+ou*.003+[0,0,-.0012],e0-ou*.0012+[0,0,-.0014],e0-ou*.0028+[0,0,.0006]];lo=[i for i in sh if G[i,:,2].mean()<.041]
    LI+=[inn(i,.0036) for i in lo]+[inn(lo[-1],.0031)+[0,0,.0004],inn(lo[-1],.0025)+[0,0,.0003]];nl=len(LI)-2;LI+=[inn(i,.0025) for i in sh if i>lo[-1]]
    LI=np.array(LI);mi=np.repeat((np.arange(len(LI)-1)>nl).astype(int),LI.shape[1]);li=_gmesh('帽里',LI,[_leather(),_satin(1)],mi,True)
    return me,fz,band,bow,li
def fedora(loc=(0,0,0),rot_z=0,tone=0,seed=0,tilt=(0,0),scale=1.,lod=1.):
    """render script"""
    me,fz,bd,bw,li=_fedora(tone,seed);o=_put('礼帽',me)
    if lod>.3:_put('毡绒',fz,o)
    for x in(bd,bw,li):_put(x.name,x,o)
    if lod>.6:
        c=np.empty(len(li.vertices)*3,'f');li.vertices.foreach_get('co',c);c=c.reshape(-1,3);c=c[c[:,2]>.05]
        def on(x,y,z):q=(c[:,0]-x)**2+(c[:,1]+y-.018)**2;w=1/(q+2e-6)**2;return Vector((x,.018-y,float((c[:,2]*w).sum()/w.sum())-.0006-z))
        _label([('H. Klein & Son',.0085,.007),('HATTERS',.0045,-.001),('Brooklyn, N.Y.',.0050,-.0085)],.06,.034,None,GOLD(),on,o)
    return _pose(o,loc,rot_z,tilt,scale)

@_once
def _tweed_mat(tone):
    """render script"""
    n=_N('人字呢');uv=n('SeparateXYZ',None,n('UVMap')[0]);u,v=uv[0],uv[1];o=n('TexCoord')['Object'];dk,lt,sp=[((.0055,.0055,.0065),(.040,.040,.044),(.16,.15,.14)),((.030,.030,.033),(.15,.15,.155),(.34,.32,.30))][tone]
    wb=n('TexNoise',None,o,Scale=140.,Detail=2.);j=n('SeparateXYZ',None,wb['Color']);u=n.m('MULTIPLY_ADD',j[0],.0007,u);v=n.m('MULTIPLY_ADD',j[1],.0007,v)
    P=.0011;zig=n.m('MULTIPLY',n.m('PINGPONG',u,.0090),1/P);tw=n.m('PINGPONG',n.m('MULTIPLY',n.m('ADD',n.m('MULTIPLY',v,1/P),zig),.25),.5);tw=n.rng(tw,.17,.33,0,1)
    wx=n.m('POWER',n.m('MULTIPLY',n.m('PINGPONG',n.m('MULTIPLY',u,1/P),.5),2.),.6);wy=n.m('POWER',n.m('MULTIPLY',n.m('PINGPONG',n.m('MULTIPLY',v,1/P),.5),2.),.6);th=n('Mix',dict(data_type='FLOAT'),tw,None,wx,wy)[0]
    fib=n.nz(o,1600,3,.65);slub=n.nz(n('CombineXYZ',None,n.m('MULTIPLY',u,60.),n.m('MULTIPLY',v,900.),0.)[0],1.,2);big=n.nz(o,20,4);we,gr=n.at('磨'),n.at('油')
    c=n.mix(tw,dk,n.mix(n.rng(slub,.62,.74,0,.8),lt,sp));c=n.mix(n.m('SUBTRACT',1.,n.m('MULTIPLY_ADD',th,.6,.4)),c,tuple(x*.3 for x in dk));c=n('HueSaturation',None,.5,1.,n.m('ADD',n.m('MULTIPLY',fib,.7),n.m('MULTIPLY_ADD',big,.5,.42)),1.,c)[0]
    c=n.mix(n.m('MULTIPLY',we,n.rng(n.nz(o,110,4),.35,.65,.1,.6)),c,tuple(x*1.6 for x in lt));c=n.mix(n.m('MULTIPLY',gr,.65),c,(.010,.008,.006))
    return n.end(n('BsdfPrincipled',None,Base_Color=c,Roughness=n.m('SUBTRACT',.93,n.m('MULTIPLY',gr,.38)),Sheen_Weight=.15,Specular_IOR_Level=.15,Normal=n.bump(n.m('ADD',n.m('MULTIPLY',th,n.m('SUBTRACT',1.,n.m('MULTIPLY',gr,.6))),n.m('MULTIPLY',fib,.5)),.00038,.85))[0])
@_once
def _cap(tone,seed):

    nu=288;t=np.arange(nu)*2*PI/nu;cs,sn=np.cos(t),np.sin(t);AX,AY=.0880,.0985;ph=seed*1.9;fr=np.clip(-sn,0,1);fw=np.clip((fr-.30)/.62,0,1);fw=fw*fw*(3-2*fw)
    rim=lambda d,z:np.stack([(AX+d)*cs,(AY+d)*sn,z+0*cs],-1);rows=[];

    E=np.stack([(AX+.0145-.004*np.clip(sn,0,1))*cs*(1-.03*fw),AY*sn+.010*np.clip(sn,0,1)*sn-(.036*fw),.050-.004*np.clip(sn,0,1)-.0485*fw+.0022*np.sin(3*t+ph)*(1-fw)],-1)
    B=rim(.0005,0);ou=_unit(np.stack([cs,sn,0*cs],-1))
    for a in np.linspace(0,1,18):
        q=a*a*(3-2*a)*.4+.6*a;p=B*(1-q)+E*q;p=p+ou*(.0085*np.sin(PI*a)*(1-fw))[:,None];p[:,2]+=.0035*np.sin(PI*a)*fw;rows.append(p)
    nE=len(rows)-1
    for a in np.linspace(0,1,44)[1:]:
        s=max(math.cos(a*PI/2),.003);h=.0945;x=E[:,0]*s;y=E[:,1]*s+.012*(1-s)**1.3;r_=1-s;z=E[:,2]+(h-E[:,2])*(1-s**2.35)-.010*fw*math.sin(PI*min(1,a*1.25))**2*(a<.8)
        z=z-.0075*np.exp(-((y-.035)/.034)**2-(x/.042)**2)+.0022*np.sin(y*85+3*np.sin(x*30+ph)+ph)*np.sin(PI*a)*(.35+fw)+.0016*np.sin(x*70+y*30+ph)*math.sin(PI*a);rows.append(np.stack([x,y,z],-1))
    G=np.array(rows);N=_frame(G)[0];i=np.arange(len(G))-nE;ridge=np.where(np.abs(i)<=1,.0012,0)-np.where(np.isin(np.abs(i),(2,3)),.0005,0)
    bk=np.exp(-(((t-PI/2))/.022)**2);G=G+N*(ridge[:,None]-.0009*bk[None]*(i<=0)[:,None])[...,None]
    zz=G[...,2];grease=np.clip(np.exp(-((G[...,0]/.045)**2+((G[...,1]+.118)/.022)**2))*.8*(i>=0)[:,None]+.35*np.exp(-(zz/.012)**2),0,1);wear=np.clip(.75*np.exp(-(i/1.2)**2)[:,None]*np.ones(nu)+.25*np.clip(N[...,2],0,1)**4,0,1)
    me=_gmesh('鸭舌帽',G,[_tweed_mat(tone)]);_attr(me,'磨',wear);_attr(me,'油',grease)
    def uvs(me,G,side):
        nv=len(G);J=np.arange(nv-1)[:,None];I=np.arange(nu)[None];c=[(J,I),(J,I+1),(J+1,I+1),(J+1,I)];arc=t*.093;out=[]
        for j,i_ in c:
            j,i_=np.broadcast_arrays(j,i_);p=G[j,i_%nu];sd=np.broadcast_to(J<side,j.shape);out.append(np.stack([np.where(sd,i_*2*PI/nu*.094,p[...,0]),np.where(sd,p[...,2],p[...,1]*1.05)],-1))
        l=me.uv_layers.new(name='UV');l.data.foreach_set('uv',np.stack(out,2).reshape(-1,2).astype('f').ravel())
    uvs(me,G,nE)

    a=np.linspace(PI*1.055,PI*1.945,97);ca,sa=np.cos(a),np.sin(a);dp=np.clip(-sa,0,1);dp=np.clip((dp-.17)/.83,0,1)**.72;W=[];lay=[]
    def vis(q,z):x=(AX-.001+.008*q*dp)*ca;y=(AY-.001)*sa-.053*q*dp;return np.stack([x,y,z+.0005-.0125*q*dp*(1+.25*q)+.0135*(1-(x/.092)**2)*0-.090*(x**2)*q*dp*1.2+.0065*dp*(1-q)],-1)
    for q in np.linspace(0,.97,14):W.append(vis(q,.0024))
    for b in np.linspace(1.2,-1.2,7):W.append(vis(.97,0)+np.stack([ca*.3,sa,0*ca],-1)*(.0016+.0016*math.cos(b))*dp[:,None]+np.array([0,0,1.])*.0023*math.sin(b))
    for q in np.linspace(.97,0,14):W.append(vis(q,-.0024))
    W=np.array(W);nv,m=W.shape[:2];ix=np.arange(nv-1)[:,None]*m+np.arange(m-1);Q=np.stack([ix,ix+m,ix+m+1,ix+1],-1).reshape(-1,4);vm=_mesh('帽舌',W.reshape(-1,3),Q,None,[_tweed_mat(tone)]);e=np.zeros((nv,m));e[13:21]=.8;_attr(vm,'磨',e);g_=np.zeros((nv,m));g_[8:16]=np.exp(-((a-1.5*PI)/.35)**2)*.8;_attr(vm,'油',g_);uv=np.stack([W[...,0],W[...,1]],-1).reshape(-1,2);l=vm.uv_layers.new(name='UV');l.data.foreach_set('uv',uv[Q.ravel()].astype('f').ravel())

    C_=[]
    def stitch(P,up):
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];s0=np.arange(.004,d[-1]-.004,.0026);f=lambda x:np.stack([np.interp(x,d,P[:,k]) for k in range(3)],-1);A,M_,B_=f(s0),f(s0+.00095),f(s0+.0019);C_.append(np.stack([A+up*.0,A*.8+M_*.2+up*.00035,M_+up*.00042,B_*.8+M_*.2+up*.00035,B_],1))
    zu=np.array([0,0,1.])
    for q in(.86,.80):stitch(vis(q,.0024)[6:-6],zu)
    for off in(3,):stitch(np.concatenate([G[nE+off],G[nE+off][:1]]),0*zu+.0)
    S_=np.concatenate(C_);S_[len(np.concatenate(C_[:2])):]+=np.array([0,0,.0003]);st=D.hair_curves.new('P21帽_明线');st.add_curves([5]*len(S_));st.attributes['position'].data.foreach_set('vector',S_.astype('f').ravel());x=st.attributes.get('radius') or st.attributes.new('radius','FLOAT','POINT');x.data.foreach_set('value',np.full(5*len(S_),.00020,'f'));st.materials.append(_fuzz_mat((.02,.02,.022)))
    col=[(.025,.025,.028),(.10,.10,.105)][tone];fz=_fuzz('呢绒',G,_fuzz_mat(col),42000,seed+9,.0011,.000011,np.clip(1-.7*grease,0,1))

    idx=[i for i in range(len(G)) if i>=2];sub=slice(None,None,3);in_=lambda i,d:(G[i]-N[i]*d)[sub]*np.array([1,1,1.]);cl=lambda P:np.stack([P[:,0],np.maximum(P[:,1],-AY*np.sqrt(np.clip(1-(P[:,0]/AX)**2,0,1))-.002),P[:,2]],-1)
    e0=rim(0,0)[sub];o_=ou[sub];LI=[e0+[0,0,-.0004]-o_*.0002,e0-o_*.0016+[0,0,-.0006],e0-o_*.0026+[0,0,.0010],e0-o_*.0030+[0,0,.014],e0-o_*.0030+[0,0,.028],e0-o_*.0022+[0,0,.0286],e0-o_*.0014+[0,0,.0280]];nl=len(LI)-2
    for i in range(nE+1,len(G)):
        p=cl(in_(i,.0030));
        if p[:,2].min()>.034 or i>nE+14:LI.append(p)
    LI=np.array(LI);mi=np.repeat((np.arange(len(LI)-1)>nl).astype(int),LI.shape[1]);li=_gmesh('帽里',LI,[_gros((.014,.014,.015),.7),_satin(1)],mi,True)
    return me,vm,li,st,fz
def cap(loc=(0,0,0),rot_z=0,tone=0,seed=0,tilt=(0,0),scale=1.,lod=1.):
    """render script"""
    me,vm,li,st,fz=_cap(tone,seed);o=_put('鸭舌帽',me)
    for n_,x in(('帽舌',vm),('帽里',li),('明线',st))+((('呢绒',fz),) if lod>.3 else ()):_put(n_,x,o)
    return _pose(o,loc,rot_z,tilt,scale)
def make(kind='貂皮帽',**k):
    """render script"""
    return {'貂皮帽':mink,'礼帽':fedora,'鸭舌帽':cap,'毛线帽':beanie}[kind](**k)
