"""render script"""
import bpy,math,random,re
import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
V=Vector;D=bpy.data;TAU=2*math.pi
def _fps():r=bpy.context.scene.render;return r.fps/r.fps_base
def _col():
    c=D.collections.get('AIR')
    if not c:c=D.collections.new('AIR');bpy.context.scene.collection.children.link(c)
    return c
def _name(n):
    i=1
    while f'{n}_{i}' in D.objects:i+=1
    return f'{n}_{i}'

def _fcs(b):
    a=b.animation_data
    if not a or not a.action:return []
    A=a.action
    if hasattr(A,'layers') and len(A.layers):
        o=[]
        for l in A.layers:
            for s in l.strips:
                g=s.channelbag(a.action_slot) if a.action_slot else None
                if g:o+=list(g.fcurves)
        return o
    return list(getattr(A,'fcurves',[]))
def _simple(o):
    while o:
        if len(o.constraints) or (o.animation_data and (len(o.animation_data.drivers) or len(o.animation_data.nla_tracks))) or (o.parent and o.parent_type!='OBJECT'):return False
        o=o.parent
    return True
def _mats(o,F):
    """render script"""
    if not _simple(o):
        s=bpy.context.scene;now=s.frame_current;R=[]
        for f in F:s.frame_set(int(math.floor(f)),subframe=f-math.floor(f));R.append(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy())
        s.frame_set(now);return R
    fc={}
    for c in _fcs(o):fc[(c.data_path,c.array_index)]=c
    P=_mats(o.parent,F) if o.parent else None;R=[]
    for i,f in enumerate(F):
        g=lambda p:[fc[(p,k)].evaluate(f) if (p,k) in fc else x for k,x in enumerate(getattr(o,p))]
        m=o.rotation_mode
        if m=='QUATERNION':q=Quaternion(g('rotation_quaternion')).normalized()
        elif m=='AXIS_ANGLE':a=o.rotation_axis_angle;q=Quaternion(a[1:],a[0])
        else:q=Euler(g('rotation_euler'),m).to_quaternion()
        M=Matrix.LocRotScale(V(g('location')),q,V(g('scale')))
        R.append(P[i]@o.matrix_parent_inverse@M if P else M)
    return R
def _val(b,path,F):
    c=next((c for c in _fcs(b) if c.data_path==path),None);return [c.evaluate(f) if c else getattr(b,path) for f in F]

class N:
    def __init__(s,k,sock,vec=None):s.k=k;s.s=sock;s.v=(sock.type=='VECTOR') if vec is None else vec
    def _m(s,op,b=None,c=None,r=False):return s.k.op(op,*((b,s) if r else (s,b)),c)
    def __add__(s,b):return s._m('ADD',b)
    __radd__=__add__
    def __sub__(s,b):return s._m('SUBTRACT',b)
    def __rsub__(s,b):return s._m('SUBTRACT',b,r=True)
    def __mul__(s,b):return s._m('MULTIPLY',b)
    __rmul__=__mul__
    def __truediv__(s,b):return s._m('DIVIDE',b)
    def __rtruediv__(s,b):return s._m('DIVIDE',b,r=True)
    def __lt__(s,b):return s._m('LESS_THAN',b)
    def __gt__(s,b):return s._m('GREATER_THAN',b)
    def __neg__(s):return s*-1.
    def xyz(s):n=s.k.node('ShaderNodeSeparateXYZ',{0:s});return [N(s.k,o) for o in n.outputs[:3]]
    def dot(s,b):return s.k.vm('DOT_PRODUCT',s,b)
    def len(s):return s.k.vm('LENGTH',s)
class K:
    def __init__(s,tree):s.t=tree
    def node(s,typ,inp={},**p):
        n=s.t.nodes.new(typ)
        for a,b in p.items():setattr(n,a,b)
        for i,v in inp.items():s.put(n.inputs[i],v)
        return n
    def put(s,sock,v):
        if v is None:return
        if isinstance(v,N):v=v.s
        if hasattr(v,'is_output'):s.t.links.new(v,sock)
        elif isinstance(v,(int,float)) and sock.type=='VECTOR':sock.default_value=(v,)*len(sock.default_value)
        else:sock.default_value=v
    def out(s,n,i=0):return N(s,n.outputs[i])
    def isv(s,x):return x.v if isinstance(x,N) else isinstance(x,(tuple,list,Vector))
    def op(s,op,a,b=None,c=None):
        if s.isv(a) or s.isv(b):
            if op=='MULTIPLY' and not(s.isv(a) and s.isv(b)):
                v,k=(a,b) if s.isv(a) else (b,a);n=s.node('ShaderNodeVectorMath',operation='SCALE');s.put(n.inputs[0],v);s.put(n.inputs['Scale'],k);return N(s,n.outputs[0])
            return s.vm(op,a,b)
        n=s.node('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)):s.put(n.inputs[i],v)
        return N(s,n.outputs[0])
    def vm(s,op,a,b=None):
        n=s.node('ShaderNodeVectorMath',operation=op);s.put(n.inputs[0],a);s.put(n.inputs[1],b);return N(s,n.outputs[1] if op in('DOT_PRODUCT','LENGTH','DISTANCE') else n.outputs[0])
    def f(s,op,a,b=None,c=None):return s.op(op,a,b,c)
    def mn(s,a,b):return s.op('MINIMUM',a,b)
    def mx(s,a,b):return s.op('MAXIMUM',a,b)
    def exp(s,a):return s.op('EXPONENT',a)
    def ss(s,x,a,b,lo=0.,hi=1.):
        n=s.node('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,lo,hi)):s.put(n.inputs[i],v)
        return N(s,n.outputs[0])
    def vec(s,x=0.,y=0.,z=0.):return N(s,s.node('ShaderNodeCombineXYZ',{0:x,1:y,2:z}).outputs[0])
    def noise(s,p,w,scale=1.,detail=3.,rough=.55,color=False):
        n=s.node('ShaderNodeTexNoise',noise_dimensions='4D');s.put(n.inputs['Vector'],p);s.put(n.inputs['W'],w)
        for a,b in(('Scale',scale),('Detail',detail),('Roughness',rough)):n.inputs[a].default_value=b
        return N(s,n.outputs['Color'],True) if color else N(s,n.outputs[0])
    def fin(s,geo):s.put(s.go,geo);s.ob.modifiers.new('AIR','NODES').node_group=s.t

    def attr(s,name,vec=False):return N(s,s.node('GeometryNodeInputNamedAttribute',{'Name':name},data_type='FLOAT_VECTOR' if vec else 'FLOAT').outputs[0])
    def at(s,geo,name,idx,vec=False):
        T='FLOAT_VECTOR' if vec else 'FLOAT';n=s.node('GeometryNodeSampleIndex',data_type=T,domain='POINT',clamp=True);s.put(n.inputs['Geometry'],geo);s.put(n.inputs['Value'],s.attr(name,vec));s.put(n.inputs['Index'],idx);return N(s,n.outputs[0])
    def store(s,geo,name,val,dom='POINT',vec=None):
        n=s.node('GeometryNodeStoreNamedAttribute',data_type='FLOAT_VECTOR' if (s.isv(val) if vec is None else vec) else 'FLOAT',domain=dom);s.put(n.inputs['Geometry'],geo);s.put(n.inputs['Name'],name);s.put(n.inputs['Value'],val);return n.outputs[0]
    def rnd(s,seed,a=0.,b=1.,vec=False):
        n=s.node('FunctionNodeRandomValue',data_type='FLOAT_VECTOR' if vec else 'FLOAT');I=[i for i in n.inputs if i.enabled];s.put(I[0],a);s.put(I[1],b);n.inputs['Seed'].default_value=seed;return N(s,next(o for o in n.outputs if o.enabled))
def _geo(name,verts,attrs,mat=None):
    """render script"""
    me=D.meshes.new(name);me.from_pydata(verts,[],[])
    for n,a in attrs.items():
        a=np.asarray(a,np.float32);v=a.ndim==2;x=me.attributes.new(n,'FLOAT_VECTOR' if v else 'FLOAT','POINT');x.data.foreach_set('vector' if v else 'value',a.ravel())
    o=D.objects.new(name,me);_col().objects.link(o)
    if mat:me.materials.append(mat)
    t=D.node_groups.new(name,'GeometryNodeTree');t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    k=K(t);gi=t.nodes.new('NodeGroupInput');go=t.nodes.new('NodeGroupOutput');k.go=go.inputs[0];k.ob=o
    return o,k,gi.outputs[0],go.inputs[0]
def _shader(name):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();k=K(t);return m,k,t.nodes.new('ShaderNodeOutputMaterial')
def _keyw(k,rate,fr):
    """render script"""
    n=k.node('ShaderNodeValue');s=n.outputs[0];f0,f1=fr
    for f in(f0-60,f1+60):s.default_value=rate*f/_fps();s.keyframe_insert('default_value',frame=f)
    for c in _fcs(k.t):
        if c.data_path==s.path_from_id('default_value'):
            for q in c.keyframe_points:q.interpolation='LINEAR'
    return N(k,s)
def _src(name,verts,faces,mat):
    """render script"""
    me=D.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat);o=D.objects.new(name,me);_col().objects.link(o);o.hide_render=True;o.hide_viewport=False;o.display_type='BOUNDS';o.location=(0,0,-500);return o
def _pick(k,objs):
    j=k.node('GeometryNodeJoinGeometry')
    for o in objs:
        n=k.node('GeometryNodeObjectInfo',{'Object':o,'As Instance':True},transform_space='ORIGINAL');k.t.links.new(n.outputs['Geometry'],j.inputs[0])
    return j.outputs[0]

_SKIPSHAPE=re.compile('SNOW|LAMP|LIGHT|BEAM|GLOW|HALO|灯光|光柱|影|雾',re.I)
def _hull(root,n=16):
    """render script"""
    if isinstance(root,str):root=D.objects[root]
    I=root.matrix_world.inverted();P=[]
    for o in [root,*root.children_recursive]:
        if o.type!='MESH' or not len(o.data.vertices) or _SKIPSHAPE.search(o.name):continue
        a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);M=np.array(I@o.matrix_world,np.float32);a=a@M[:3,:3].T+M[:3,3]
        e=np.empty(len(o.data.edges)*2,np.int32);o.data.edges.foreach_get('vertices',e);e=e.reshape(-1,2);P.append(a[::3])
        if len(e):
            L=np.linalg.norm(a[e[:,0]]-a[e[:,1]],axis=1);e=e[L>.12]
            for w in(np.linspace(0,1,14) if len(e) else()):P.append(a[e[:,0]]*(1-w)+a[e[:,1]]*w)
    P=np.concatenate(P);lo=np.quantile(P,.002,0);hi=np.quantile(P,.998,0);P=P[((P>lo-.05)&(P<hi+.05)).all(1)];lo,hi=P.min(0),P.max(0)
    w=max(.4,min(-lo[0],hi[0]));P=P[abs(P[:,0])<w+.02];lo[0],hi[0]=-w,w
    i=np.clip(((hi[1]-P[:,1])/(hi[1]-lo[1])*n).astype(int),0,n-1);H=np.array([P[i==j,2].max() if (i==j).any() else hi[2] for j in range(n)])
    return dict(c=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2),hl=(hi[1]-lo[1])/2,hw=(hi[0]-lo[0])/2,z0=lo[2],h=H,root=root)
def _boxhull(b,n=16):
    a,b=b;return dict(c=(0,0),hl=(b[1]-a[1])/2,hw=(b[0]-a[0])/2,z0=a[2],h=np.full(n,b[2]),root=None,at=((a[0]+b[0])/2,(a[1]+b[1])/2))

def _flakes(m):
    """render script"""
    R=np.random.default_rng(77);out=[[],[],[]]
    def star(c,r,arms=3,w=.17):
        q=Euler(R.uniform(0,TAU,3)).to_matrix();v=[];f=[]
        for a in range(arms):
            t=a*math.pi/arms+R.normal()*.06;u=np.array((math.cos(t),math.sin(t),0));p=np.array((-u[1],u[0],0))*w*R.uniform(.7,1.4);b=len(v);l0,l1=R.uniform(.55,1.1,2);z=np.array((0,0,R.uniform(-.2,.2)))
            v+=[-u*l0-p*.35+z,-p,p,-u*l0+p*.35+z,u*l1-p*.35-z,u*l1+p*.35-z];f+=[(b,b+1,b+2,b+3),(b+1,b+4,b+5,b+2)]
        return [tuple(V(c)+q@(V(x)*r)) for x in v],f
    for lod,(n,arm,r) in enumerate(((26,3,(.13,.24)),(6,2,(.22,.36)),(2,1,(.42,.6)))):
        for k in range(6 if lod<2 else 5):
            C=[np.zeros(3)];v=[];f=[];sq=np.array((1,R.uniform(.6,1),R.uniform(.4,.75)))
            while len(C)<n+(k%3)*(2-lod):
                b=C[int(R.integers(len(C)))];d=R.normal(size=3);d/=np.linalg.norm(d);C.append(b+d*sq*R.uniform(.12,.30))
            for c in C:a,b=star(c,R.uniform(*r),arm,.17 if lod<1 else .30 if lod<2 else .55);k0=len(v);v+=a;f+=[tuple(i+k0 for i in x) for x in b]
            A=np.array(v);A-=(A.max(0)+A.min(0))/2;A/=np.quantile(np.linalg.norm(A,axis=1),.9)*2;out[lod].append(_src(f'AIR_FLAKE{lod}{k}',A.tolist(),f,m))
    return out
def _snowmat(bright):
    m,k,o=_shader('AIR_雪片');c=(.93,.95,1.,1);n=lambda t,**i:k.node(t,i).outputs[0]
    tl=n('ShaderNodeBsdfTranslucent',Color=c);df=n('ShaderNodeBsdfDiffuse',Color=(.62,.64,.68,1))
    rf=k.node('ShaderNodeBsdfRefraction',{'Color':c,'Roughness':.62,'IOR':1.12}).outputs[0]
    mx=lambda f,a,b:k.node('ShaderNodeMixShader',{0:f,1:a,2:b}).outputs[0]
    s=mx(.42,mx(.42,tl,df),rf)
    if bright<1:s=mx(1-bright,s,n('ShaderNodeBsdfTransparent'))
    k.t.links.new(s,o.inputs[0]);return m
def snow2(cam,frames=None,box=(),wind=(.55,.30),amount=1.,fall=1.,gust=.55,streak=2.2,far=45.,bright=1.,size=1.,car=None,ground=0.,seed=1,margin=.05):
    s=bpy.context.scene;f0,f1=frames or (s.frame_start,s.frame_end);fps=_fps();bpy.context.view_layer.update()
    F=list(range(int(f0)-2,int(f1)+3));nF=len(F);n=max(nF,16);asp=s.render.resolution_y*s.render.pixel_aspect_y/(s.render.resolution_x*s.render.pixel_aspect_x)
    M=_mats(cam,F);lens=_val(cam.data,'lens',F);tx=[cam.data.sensor_width/2/l*max(1,1/asp if asp>1 else 1) for l in lens];txm=max(tx)
    CP=np.array([m.translation for m in M]);Q=[m.to_quaternion() for m in M];ax=lambda v:np.array([q@V(v) for q in Q]);R_,U_,Fw=ax((1,0,0)),ax((0,1,0)),ax((0,0,-1))
    CV=np.gradient(CP,axis=0)*fps;CW=np.zeros_like(CP)
    for i in range(nF):
        a,b=max(0,i-1),min(nF-1,i+1);d=Q[b]@Q[a].conjugated()
        if d.w<0:d.negate()
        x,g=d.to_axis_angle();CW[i]=np.array(x)*g*fps/(b-a)
    pad=lambda a:np.concatenate([a,np.repeat(np.asarray(a)[-1:],n-nF,0)]) if n>nF else np.asarray(a)
    T=dict(cp=pad(CP),cv=pad(CV),cw=pad(CW),cr=pad(R_),cu=pad(U_),cf=pad(Fw),tx=pad(np.array(tx)))

    far=max(far,16.);DEP=[(.0,4.),(4.,14.),(14.,far)];rho=lambda d:52*amount*(1+(d/3.2)**2)**-.75;LAY=[]
    for j,(a,b) in enumerate(DEP):
        lo=[];hi=[];b1=b*1.1
        for i in range(nF):
            P=np.array([CP[i]]+[CP[i]+b1*(Fw[i]+R_[i]*x*tx[i]+U_[i]*y*tx[i]*asp) for x in(-1,1) for y in(-1,1)]+[CP[i]+Fw[i]*b1]);lo.append(P.min(0));hi.append(P.max(0))
        lo,hi=np.array(lo),np.array(hi);lo[:,2]=np.maximum(lo[:,2],ground-.1);hi[:,2]=np.maximum(hi[:,2],lo[:,2]+.5);L=(hi-lo).max(0)+(1.6 if j else 1.);T[f'c{j}']=pad((lo+hi)/2);LAY.append((a,b,L,int(min(260000,rho(a if j else 1.)*L.prod()))))
    H=[_boxhull(b) if isinstance(b,(tuple,list)) else _hull(b) for b in box];CARS=[]
    for q,h in enumerate(H):
        if h['root']:
            m=_mats(h['root'],F);p=np.array([x@V((*h['c'],0)) for x in m]);d=np.array([x.to_quaternion()@V((0,-1,0)) for x in m]);d[:,2]=0;d/=np.linalg.norm(d,axis=1)[:,None]
            v=(np.gradient(p,axis=0)*fps*d).sum(1);h['z']=0
        else:p=np.repeat([[*h['at'],0.]],nF,0);d=np.repeat([[0.,-1.,0.]],nF,0);v=np.zeros(nF)
        T[f'b{q}p'],T[f'b{q}d'],T[f'b{q}v']=pad(p),pad(d),pad(v);T[f'b{q}h']=np.concatenate([h['h'],np.zeros(n-16)]);h['move']=np.abs(v).max()>.4 if car is None else (h['root'] in car)
    mat=_snowmat(bright);FL=_flakes(mat);o,k0,geo0,_=_geo(_name('AIR_SNOW'),[(0,0,-500)]*n,T,mat);RR=random.Random(seed);wx,wy=wind;W=math.hypot(wx,wy) or 1.;wh=(wx/W,wy/W,0.);ws=(-wy/W,wx/W,0.);joins=[]
    GU=[(gust*a,om,RR.uniform(0,TAU),b) for a,om,b in((.62,.83,.18),(.34,1.9,.30),(.20,3.7,.5))]
    for j,(d0,d1,L,cnt) in enumerate(LAY):
        t=D.node_groups.new(f'{o.name}_层{j}','GeometryNodeTree');t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        k=K(t);geo=t.nodes.new('NodeGroupInput').outputs[0];lout=t.nodes.new('NodeGroupOutput').inputs[0]
        fr=k.out(k.node('GeometryNodeInputSceneTime'),1);g=lambda nm,vec=True,fr_=None:k.at(geo,nm,(fr if fr_ is None else fr_)-F[0],vec)
        def gl(nm,x,vec=True):
            a=k.f('FLOOR',x);w=x-a;return g(nm,vec,a)*(1.-w)+g(nm,vec,a+1.)*w
        cp,cv,cw,cr,cu,cf,tx_=[g(a) for a in('cp','cv','cw','cr','cu','cf')]+[g('tx',False)]
        pt=k.node('GeometryNodeSetID',{0:k.node('GeometryNodePoints',{'Count':cnt}).outputs[0],'ID':k.out(k.node('GeometryNodeInputIndex'))}).outputs[0];sd=seed*100+j*20;r0=k.rnd(sd,0.,1.,True)*tuple(L);q1,q2,q3,q4,q5=[k.rnd(sd+i) for i in range(1,6)]
        gs=(q1+q2+q3-1.5)*2.
        Dm=k.mn(k.exp(gs*.46)*.0040*size,.013*size);sp=(q4*.45+.72+gs*.10)*fall;ph=q5*TAU;om=q3*5.+2.5;am=q2*.022+.004
        C=g(f'c{j}');Lv=tuple(L);half=tuple(L/2)
        def pos(x,base=False):
            t=x/fps;raw=r0+k.vec(t*wx,t*wy,-(sp*t));cell=k.vm('FLOOR',(raw-C+half)/Lv);q=raw-cell*Lv;e0=q
            if base:return q
            lag=t-q.dot(wh)/4.5+q.dot(ws)*.12
            a=b=None
            for A,o_,p_,c_ in GU:z=k.f('SINE',lag*o_+p_)*(A/o_);y=k.f('SINE',lag*o_*1.31+p_*2.1)*(A*c_/o_);a=z if a is None else a+z;b=y if b is None else b+y
            q=q+k.vec(a*wh[0]+b*ws[0],a*wh[1]+b*ws[1],b*.6)+k.vec(k.f('COSINE',om*t+ph)*am,k.f('SINE',om*t+ph)*am,k.f('SINE',om*t*1.7+ph)*am*.4)
            q=q+(k.noise(q,t*.35,.55,1.,color=True)-(.5,.5,.5))*.34
            for i,h in enumerate(H):
                if not h['move']:continue
                P,F2,v=gl(f'b{i}p',x),gl(f'b{i}d',x),gl(f'b{i}v',x,False);l=q-P;u=l.dot(F2);fx,fy,_=F2.xyz();lx,ly,lz=l.xyz();sd_=lx*fy-ly*fx;V8=k.mn(k.f('ABSOLUTE',v)/8.,1.6);sg=k.f('SIGN',v);u=u*sg
                hw,hl,ht=h['hw'],h['hl'],float(h['h'].max());side=F2*0.+k.vec(fy,-(fx*1.),0.)
                g2=lambda x_,w_:k.exp(-((x_/w_)*(x_/w_)))
                fd=u-hl;bow=k.exp(-(k.f('ABSOLUTE',fd)*1.7))*g2(sd_,hw*1.25)*g2(lz-ht*.45,ht*.9)*V8;q=q+(side*(sd_/hw*.42)+k.vec(0.,0.,.34)+F2*sg*.22)*bow
                bk=-(u+hl);wk=k.ss(bk,-1.2,.6)*k.exp(-(k.mx(bk,0.)/4.2))*g2(sd_,hw*1.5+k.mx(bk,0.)*.12)*g2(lz-ht*.4,ht*1.1)*V8
                sw=k.noise(k.vec(bk*.9+t*1.2,sd_*1.1,lz*1.1),t*1.1+i*7.,1.,2.,color=True)-(.5,.5,.5);q=q+(F2*sg*.55+sw*1.7)*wk
            return q,e0

        rel=pos(fr+0.,True)-cp;dep=rel.dot(cf);sl=1.6;far_=k.mx(rel.len()-sl,0.)/3.2;cull=(dep>-sl)*(k.f('ABSOLUTE',rel.dot(cr))<dep*tx_*1.04+sl)*(k.f('ABSOLUTE',rel.dot(cu))<dep*tx_*asp*1.04+sl)*(k.rnd(sd+6)<k.f('POWER',1.+far_*far_,-.75)*(52*amount)/rho(d0 if j else 1.))
        dl0=k.node('GeometryNodeDeleteGeometry',domain='POINT');k.put(dl0.inputs[0],pt);k.put(dl0.inputs[1],cull<.5);pt=dl0.outputs[0]
        pa,_=pos(fr-.5);pb,_=pos(fr+.5);pm,e0=pos(fr+0.);v=(pb-pa)*fps
        ed=k.vm('ABSOLUTE',e0-C).xyz();e=None
        for i in range(3):z=k.ss(ed[i],float(L[i]/2-.45),float(L[i]/2-.05),1.,0.);e=z if e is None else e*z
        rel=pm-cp;dist=rel.len();dep=rel.dot(cf);sx=k.f('ABSOLUTE',rel.dot(cr));sy=k.f('ABSOLUTE',rel.dot(cu));pad_=dep*.035+.07
        rr=(1.+(dist/3.2)*(dist/3.2));rhs=k.f('POWER',rr,-.75)*(52*amount)/rho(d0 if j else 1.)
        keep=k.ss(rhs-k.rnd(sd+6),0.,.05);band=k.ss(dist,d0*.93,d0*1.07) if j else k.ss(dist,.20,.34);band=band*(1.-k.ss(dist,d1*.93,d1*1.07))
        Dm=Dm*k.mn(k.f('POWER',rr,.11),1.65);sc=Dm*e*keep*band
        ok=(dep>.12)*(sx<dep*tx_+pad_)*(sy<dep*tx_*asp+pad_)*(sc>.0004)*(pm.xyz()[2]>ground)
        for i,h in enumerate(H):
            l=pm-g(f'b{i}p');F2=g(f'b{i}d');fx,fy,_=F2.xyz();lx,ly,lz=l.xyz();u=l.dot(F2);sl=k.f('FLOOR',(u+h['hl'])/(2*h['hl'])*16.);top=k.mx(k.at(geo,f'b{i}h',k.mx(sl-1.,0.)),k.mx(k.at(geo,f'b{i}h',k.mn(k.mx(sl,0.),15.)),k.at(geo,f'b{i}h',k.mn(sl+1.,15.))))
            ins=(k.f('ABSOLUTE',u)<h['hl']+margin)*(k.f('ABSOLUTE',lx*fy-ly*fx)<h['hw']+margin)*(lz<top+margin)*(lz>float(h['z0'])-.6);ok=ok*(1.-ins)

        vc=cv+k.vm('CROSS_PRODUCT',cw,rel);vr=v-vc;px=dist*tx_*(2*1.3/1920);ln=vr.len()*(s.render.motion_blur_shutter/fps);kk=k.mn(k.mx(Dm,px)*streak/k.mx(ln,1e-6),1.)
        pt=k.store(pt,'p',pm,vec=True);pt=k.store(pt,'velocity',vc+vr*kk,vec=True);pt=k.store(pt,'d',sc);pt=k.store(pt,'ok',ok)
        dl=k.node('GeometryNodeDeleteGeometry',domain='POINT');k.put(dl.inputs[0],pt);k.put(dl.inputs[1],k.attr('ok')<.5);sp_=k.node('GeometryNodeSetPosition');k.put(sp_.inputs[0],dl.outputs[0]);k.put(sp_.inputs['Position'],k.attr('p',True))

        t=fr/fps;rot=k.rnd(sd+8,-3.14,3.14,True)+(k.rnd(sd+9,0.,1.,True)-(.5,.5,.5))*5.*t
        pt2=k.store(pt,'rot',rot,vec=True);pt2=k.store(pt2,'kind',k.rnd(sd+10,0.,float(len(FL[j]))-.001));k.put(dl.inputs[0],pt2)
        ins=k.node('GeometryNodeInstanceOnPoints',{'Points':sp_.outputs[0],'Instance':_pick(k,FL[j]),'Pick Instance':True});k.put(ins.inputs['Instance Index'],k.f('FLOOR',k.attr('kind')))
        er=k.node('FunctionNodeEulerToRotation');k.put(er.inputs[0],k.attr('rot',True));k.put(ins.inputs['Rotation'],er.outputs[0]);k.put(ins.inputs['Scale'],k.attr('d')*(1.,1.,1.));k.put(lout,ins.outputs[0]);gn=k0.t.nodes.new('GeometryNodeGroup');gn.node_tree=k.t;k0.put(gn.inputs[0],geo0);joins.append(gn.outputs[0])
    jn=k0.node('GeometryNodeJoinGeometry')
    for x in joins:k0.t.links.new(x,jn.inputs[0])
    k0.fin(k0.node('GeometryNodeRealizeInstances',{0:jn.outputs[0]}).outputs[0]);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False;o['点数']=[c for *_,c in LAY];return o

def _steammat(aniso=.6,color=(.97,.975,1.)):
    m=D.materials.get('AIR_汽')
    if m:return m
    m,k,o=_shader('AIR_汽');v=k.node('ShaderNodeVolumePrincipled',{'Color':(*color,1),'Anisotropy':aniso,'Density':1.,'Density Attribute':'density'});k.t.links.new(v.outputs[0],o.inputs['Volume']);return m
def _cardmat():
    m=D.materials.get('AIR_汽卡')
    if m:return m
    m,k,o=_shader('AIR_汽卡');A=lambda n,i='Fac':N(k,k.node('ShaderNodeAttribute',attribute_name=n).outputs[i],i=='Vector')
    q=A('q','Vector');b=A('b','Vector').xyz();a=A('a','Vector').xyz();z=k.out(k.node('ShaderNodeNewGeometry')).xyz()[2]
    rr=q.dot(q);n1=k.noise(q*1.15+k.vec(b[0]*7.3,b[0]*3.1,b[0]),b[1],1.,4.,.6);sh=k.ss(1.-k.f('POWER',rr,.5)*1.25+(n1-.5)*1.7,0.,.95);sh=sh*k.ss(rr,1.,.55);wz=k.ss(z-b[2],.0,.14)
    al=1.-k.exp(-(a[2]*a[0]*1.7*sh*wz));tr=k.node('ShaderNodeBsdfTransparent').outputs[0];c=(.93,.94,.97,1);bs=k.node('ShaderNodeMixShader',{0:.36,1:k.node('ShaderNodeBsdfTranslucent',{0:c}).outputs[0],2:k.node('ShaderNodeBsdfDiffuse',{0:c}).outputs[0]}).outputs[0]
    k.t.links.new(k.node('ShaderNodeMixShader',{0:al,1:tr,2:bs}).outputs[0],o.inputs[0]);return m
def _puffs(name,F,P,mode,vox,ground,erode=1.5,churn=.55,cap=170000):
    """render script"""
    KN=max(1,max(len(p) for p in P));nF=len(F);c=np.zeros((nF,KN,3));a=np.zeros((nF,KN,3));b=np.zeros((nF,KN,3));x=np.zeros((nF,KN,3));x[...,1]=1;lo=np.zeros((nF,3));hi=np.full((nF,3),.1);a[...,:2]=.01;c[...,2]=-400
    for i,p in enumerate(P):
        for j,(ce,r,rl,s,sd,age,d) in enumerate(p):c[i,j]=ce;a[i,j]=(r,rl,s);b[i,j]=(sd,age*churn,ground);x[i,j]=d
        if p:
            C=np.array([q[0] for q in p]);R=np.array([[max(q[1],abs(q[6][m])*q[2]) for m in range(3)] for q in p])*1.22;lo[i]=(C-R).min(0);hi[i]=(C+R).max(0);lo[i,2]=max(lo[i,2],ground-.02);hi[i,2]=max(hi[i,2],lo[i,2]+.1)
    v=max(vox,float((np.maximum(hi-lo,.05).prod(1).max()/cap)**(1/3)));lo=np.floor(lo/v)*v;res=np.maximum(np.ceil((hi-lo)/v),2);hi=lo+res*v
    n=max(nF*KN,nF);z=lambda q:np.concatenate([q,np.zeros((n-len(q),3))]);T=dict(c=c.reshape(-1,3),a=a.reshape(-1,3),b=b.reshape(-1,3),x=x.reshape(-1,3),lo=z(lo),hi=z(hi),res=z(res+1))
    mat=_steammat() if mode=='vol' else _cardmat();o,k,geo,out=_geo(_name(name),[(0,0,-500)]*n,T,mat);fr=k.out(k.node('GeometryNodeInputSceneTime'),1);row=k.mx(k.mn(fr-F[0],float(nF-1)),0.)
    if mode=='vol':
        p=N(k,k.node('GeometryNodeInputPosition').outputs[0]);tot=None
        for j in range(KN):
            i=row*float(KN)+float(j);ce,aa,bb,ax=[k.at(geo,q,i,True) for q in 'cabx'];r,rl,s=aa.xyz();sd,age,_=bb.xyz();q=p-ce;al=q.dot(ax);loc=(q-ax*al)/k.vec(r,r,r)+ax*(al/rl)
            nz=k.noise(q/k.vec(r,r,r)*.95+k.vec(sd*7.3,sd*3.1,sd),age,1.,2.,.62);dn=k.ss(1.-loc.len()+(nz-.52)*erode,0.,.95)*s*k.ss(loc.len(),1.2,.9);tot=dn if tot is None else tot+dn
        tot=tot*k.ss(p.xyz()[2],ground,ground+.05);vc=k.node('GeometryNodeVolumeCube',{'Density':tot,'Min':k.at(geo,'lo',row,True),'Max':k.at(geo,'hi',row,True)})
        for q,w in zip(k.at(geo,'res',row,True).xyz(),('X','Y','Z')):k.put(vc.inputs['Resolution '+w],q)
        k.fin(k.node('GeometryNodeSetMaterial',{'Geometry':vc.outputs[0],'Material':mat}).outputs[0])
    else:
        cam=bpy.context.scene.camera;ci=k.node('GeometryNodeObjectInfo',{'Object':cam},transform_space='ORIGINAL');pt=k.node('GeometryNodePoints',{'Count':KN}).outputs[0];ix=k.out(k.node('GeometryNodeInputIndex'));i=row*float(KN)+ix
        for q in 'cabx':pt=k.store(pt,q,k.at(geo,q,i,True),vec=True)
        sp=k.node('GeometryNodeSetPosition');k.put(sp.inputs[0],pt);k.put(sp.inputs['Position'],k.attr('c',True));dl=k.node('GeometryNodeDeleteGeometry',domain='POINT');k.put(dl.inputs[0],sp.outputs[0]);k.put(dl.inputs[1],k.attr('a',True).xyz()[2]<.0005)
        al=k.node('FunctionNodeAlignRotationToVector',{'Vector':N(k,ci.outputs['Location'],True)-k.attr('c',True)},axis='Z');a2=k.node('FunctionNodeAlignRotationToVector',{'Rotation':al.outputs[0],'Vector':k.attr('x',True)},axis='X',pivot_axis='Z')
        g=6;vv=[(x/g*2-1,y/g*2-1,0) for y in range(g+1) for x in range(g+1)];ff=[(y*(g+1)+x,y*(g+1)+x+1,(y+1)*(g+1)+x+1,(y+1)*(g+1)+x) for y in range(g) for x in range(g)]
        card=D.objects.get('AIR_CARD')
        if not card:card=_src('AIR_CARD',vv,ff,mat);card.data.attributes.new('q','FLOAT_VECTOR','POINT').data.foreach_set('vector',[y for x in vv for y in x])
        A=k.attr('a',True).xyz();ins=k.node('GeometryNodeInstanceOnPoints',{'Points':dl.outputs[0],'Instance':_pick(k,[card]),'Rotation':a2.outputs[0],'Scale':k.vec(A[1]*1.35,A[0]*1.35,1.)})
        k.fin(k.node('GeometryNodeRealizeInstances',{0:ins.outputs[0]}).outputs[0]);o.visible_shadow=False
    o['每帧汽团']=KN;o['体素_米']=round(v,3);o.visible_diffuse=False;return o
def _h(n,k=0,s=0):
    x=math.sin(n*127.1+k*311.7+s*74.7)*43758.5453;return x-math.floor(x)
def _sm(x,a,b):t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
def _tail(root,h=None):
    """render script"""
    I=root.matrix_world.inverted()
    for o in root.children_recursive:
        if o.type=='MESH' and re.search('排气|尾管|exhaust|tailpipe|muffler',o.name,re.I):
            P=[I@o.matrix_world@V(c) for c in o.bound_box];y=max(p.y for p in P);xs=[p.x for p in P];zs=[p.z for p in P];return V(((min(xs)+max(xs))/2,y+.02,(min(zs)+max(zs))/2))
    h=h or _hull(root);return V((h['c'][0]-h['hw']*.55,h['c'][1]+h['hl']-.05,h['z0']+.27))
def exhaust(root,frames=None,offset=None,wind=(.55,.30),s=1.,mode='vol',ground=.0,seed=0,vox=.026,direction=(0,1,-.12),life=2.9):
    """render script"""
    if isinstance(root,str):root=D.objects[root]
    sc=bpy.context.scene;f0,f1=frames or (sc.frame_start,sc.frame_end);fps=_fps();bpy.context.view_layer.update();off=V(offset) if offset else _tail(root);dt=.15;W=V((*wind,0))
    F=list(range(int(f0)-1,int(f1)+2));pre=int(life*fps)+2;FF=list(range(F[0]-pre,F[-1]+2));M=_mats(root,FF);G=[m@off for m in M];R=[m.to_quaternion() for m in M]
    def at(t):x=max(0.,min(len(G)-1.001,t*fps-FF[0]));i=int(x);w=x-i;return G[i].lerp(G[i+1],w),(G[i+1]-G[i])*fps,R[i]
    P=[]
    for f in F:
        t=f/fps;L=[];n1=math.floor(t/dt)
        for n in range(n1-int(life/dt),n1+1):
            t0=(n+.35*_h(n,1,seed))*dt;q=t-t0
            if q<=.01 or q>=life:continue
            p,vc,ro=at(t0);sp=vc.length;run=min(sp/6,1.);d=(ro@V(direction)).normalized();u=(1.9+.9*_h(n,2,seed))*(1+.5*run);e=(1-math.exp(-2.6*q))/2.6
            blow=.55+.45*math.sin(t0*2.1+seed)+.5*(_h(n,3,seed)-.5)
            c=p+d*u*e+vc*(1-math.exp(-3.2*q))/3.2*.55+W*(q-(1-math.exp(-1.6*q))/1.6)+V((0,0,.17*q**1.35*(1-.5*run)))
            wob=.05+.10*q;c+=V((math.sin(q*2.3+n*2.4),math.sin(q*1.9+n*1.7+1),.6*math.sin(q*2.7+n)))*wob*(1-math.exp(-q*2))
            r=(.055+.21*q**.62)*(.8+.45*_h(n,4,seed));rl=r+min(sp*dt*.75,1.1)+u*math.exp(-2.6*q)*dt*.5
            c.z=max(c.z,ground+r*.45);dn=11.*s*max(.12,blow)*(.12/(r+.03))**1.55*_sm(q,.0,.16)*(1-_sm(q,life*.45,life))*(1-.35*run)
            ax=(d*u*math.exp(-2.6*q)+(V((0,0,0)) if sp<.3 else -vc)+W*.2+V((0,1e-4,0))).normalized()
            if dn>.004:L.append((c,r,rl,dn,(n*7+seed)%97+.5,q,ax))
        P.append(L)
    return _puffs('AIR_EXHAUST',F,P,mode,vox,ground)
def manhole(loc,frames=None,kind='lid',wind=(.55,.30),s=1.,mode='vol',seed=0,vox=.042,r=.33,life=None):
    """render script"""
    sc=bpy.context.scene;f0,f1=frames or (sc.frame_start,sc.frame_end);fps=_fps();st=kind=='stack';life=life or(4.6 if st else 4.2);dt=.19;W=V((*wind,0));loc=V(loc);gz=loc.z if not st else 0.;F=list(range(int(f0)-1,int(f1)+2));P=[]
    for f in F:
        t=f/fps;L=[];n1=math.floor(t/dt)
        for n in range(n1-int(life/dt),n1+1):
            t0=(n+.5*_h(n,1,seed))*dt;q=t-t0
            if q<=.01 or q>=life:continue
            a=TAU*_h(n,2,seed);rr=r*math.sqrt(_h(n,3,seed))*(1 if not st else .3);p=loc+V((math.cos(a)*rr,math.sin(a)*rr,.0));low=(not st) and _h(n,5,seed)<.45;g=1+.55*math.sin(t0*.83+seed)+.25*math.sin(t0*2.2);k=1-math.exp(-1.1*q)
            up=(1.9*(1-math.exp(-.9*q))/.9+.25*q) if st else (.05*q if low else .62*(1-math.exp(-.8*q))/.8*(1+.3*_h(n,6,seed))+.10*q)
            sh=(.45 if low else .5+.5*min(1,up/1.2));w=W*(1+.35*math.sin(t0*.7))*sh*(q-k/1.1)*1.15;out=V((math.cos(a),math.sin(a),0))*(.30*k if low else .06*k)
            c=p+w+out+V((0,0,up))+V((math.sin(q*1.7+n*2.1),math.sin(q*1.3+n*1.1),.35*math.sin(q*2+n)))*.10*k*(1+q*.4)
            rad=(.13+.26*q**.75)*(.75+.5*_h(n,4,seed))*(1.15 if st else 1);c.z=max(c.z,gz+rad*(.32 if low else .5));sq=.55 if low else 1.
            dn=5.2*s*max(.15,g)*(.2/(rad+.05))**1.25*_sm(q,0,.3)*(1-_sm(q,life*.4,life))*(1.15 if low else 1)
            ax=(w+out*.5+V((1e-4,0,0 if low else up*.4))).normalized()
            if dn>.004:L.append((c,rad*(sq*.5+.5),rad*(1.5 if low else 1.15),dn,(n*5+seed)%89+.5,q,ax))
        P.append(L)
    return _puffs('AIR_STEAM',F,P,mode,vox,gz,erode=1.65,churn=.42)

def _wheels(root):
    h=_hull(root);cy,hl,hw,cx=h['c'][1],h['hl'],h['hw'],h['c'][0];I=root.matrix_world.inverted();W=[]
    for o in root.children_recursive:
        if o.type=='MESH' and re.search('胎|车轮|TIRE|TYRE|WHEEL',o.name,re.I) and not re.search('方向|STEER|罩|拱|ARCH',o.name,re.I):
            P=[I@o.matrix_world@V(c) for c in o.bound_box];a=[min(p[i] for p in P) for i in range(3)];b=[max(p[i] for p in P) for i in range(3)]
            if .5<b[2]-a[2]<1.1 and .5<b[1]-a[1]<1.1 and b[0]-a[0]<.6 and a[2]<h['z0']+.2:
                c=V(((a[0]+b[0])/2,(a[1]+b[1])/2,(b[2]-a[2])/2))
                if all((c-w).length>.5 for w in W):W.append(c)
    return W if len(W)>=4 else [V((cx+a*hw*.80,cy+b*hl*.60,.35)) for a in(-1,1) for b in(-1,1)]
def splash(car,frames=None,wheels=None,amount=1.,ground=None,mist=True,seed=0,streak=5.):
    """render script"""
    if isinstance(car,str):car=D.objects[car]
    sc=bpy.context.scene;f0,f1=frames or (sc.frame_start,sc.frame_end);fps=_fps();bpy.context.view_layer.update();WH=[V(w) for w in wheels] if wheels else _wheels(car);pre=int(1.3*fps);F=list(range(int(f0)-pre,int(f1)+2));M=_mats(car,F);R=np.random.default_rng(900+seed)
    p0=[];v0=[];t0=[];sz=[];mud=[];P=[[] for _ in range(int(f0)-1,int(f1)+2)]
    for wi,w in enumerate(WH):
        G=[m@V((w.x,w.y,0)) for m in M];rad=w.z;out=1 if w.x>0 else -1
        for i in range(len(F)-1):
            vv=(G[i+1]-G[i])*fps;sp=V((vv.x,vv.y,0)).length;patch=.35+1.3*max(0,math.sin(G[i].x*3.1+G[i].y*1.9+wi)*.6+math.sin(G[i].y*.83+wi*2)*.6)
            nn=R.poisson(min(150,2.6*sp**1.35)*patch*amount)
            if sp<.4:continue
            fw=V((vv.x,vv.y,0)).normalized();sd=V((M[i].to_quaternion()@V((out,0,0))));gz=G[i].z if ground is None else ground
            for _ in range(nn):
                u=R.random();q=G[i].lerp(G[i+1],u)
                if R.random()<.55:th=abs(R.normal(0,.55))+.12;v=fw*sp*(1-math.cos(th))+V((0,0,sp*math.sin(th)*R.uniform(.45,.95)))+sd*R.normal(0,.10)*sp;p=q-fw*rad*math.sin(th)+V((0,0,rad*(1-math.cos(th))))+sd*R.uniform(-.1,.1)
                else:e=abs(R.normal(.32,.25));a=sp*R.uniform(.18,.62);v=sd*a*math.cos(e)+V((0,0,a*math.sin(e)))+fw*sp*R.uniform(0,.25);p=q+sd*.11+fw*R.uniform(-.1,.15)
                p.z=max(p.z,gz)+.012;p0.append(p);v0.append(v);t0.append((F[i]+u)/fps);m=R.random()<.45;mud.append(float(m));sz.append(min(.016,math.exp(R.normal(0,.55))*(.0045 if m else .0026)))
            if mist and sp>2.5 and i%2==0:
                for f in range(max(F[i]+1,int(f0)-1),min(F[i]+int(.8*fps),int(f1)+2)):
                    q=(f-F[i])/fps;r=.10+.42*q**.7;c=G[i]+sd*(.1+.5*sp/8*(1-math.exp(-4*q)))-fw*.1+fw*sp*.12*q+V((0,0,r*.55+.25*sp/8*(1-math.exp(-5*q))-.12*q));P[f-(int(f0)-1)].append((c,r,r+sp/fps*.9,.85*amount*patch*min(1,sp/9)*_sm(q,0,.08)*(1-_sm(q,.15,.8)),i*3%83+wi+.5,q,fw))
    if not p0:p0=[V((0,0,-500))];v0=[V((0,0,0))];t0=[1e6];sz=[.001];mud=[0.]
    m,k,o_=_shader('AIR_泥水') if 'AIR_泥水' not in D.materials else (D.materials['AIR_泥水'],None,None)
    if k:
        md=N(k,k.node('ShaderNodeAttribute',attribute_name='mud').outputs['Fac']);wa=k.node('ShaderNodeBsdfPrincipled');wa.inputs['Base Color'].default_value=(.70,.66,.60,1);wa.inputs['Roughness'].default_value=.06;wa.inputs['Transmission Weight'].default_value=.92;wa.inputs['IOR'].default_value=1.33
        sn=k.node('ShaderNodeBsdfPrincipled');sn.inputs['Base Color'].default_value=(.30,.29,.28,1);sn.inputs['Roughness'].default_value=.38;sn.inputs['Subsurface Weight'].default_value=0;k.t.links.new(k.node('ShaderNodeMixShader',{0:md,1:wa.outputs[0],2:sn.outputs[0]}).outputs[0],o_.inputs[0])
    SR=[]
    for i in range(4):
        n='AIR_DROP%d'%i;x=D.objects.get(n)
        if not x:
            import bmesh;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=1,radius=.5);r=random.Random(i)
            for q in b.verts:q.co*=r.uniform(.72,1.25)
            x=_src(n,[tuple(q.co) for q in b.verts],[tuple(q.index for q in f.verts) for f in b.faces],m);x.data.polygons.foreach_set('use_smooth',[True]*len(x.data.polygons));b.free()
        SR.append(x)
    o,k,geo,out=_geo(_name('AIR_SPLASH'),[tuple(p) for p in p0],dict(v0=np.array(v0),t0=np.array(t0,np.float64)-F[0]/fps,sz=np.array(sz),mud=np.array(mud)),m);t=(k.out(k.node('GeometryNodeInputSceneTime'),1)-F[0])/fps;q=t-k.attr('t0');dg=1.5;ex=k.exp(-(q*dg));v=k.attr('v0',True);S=k.attr('sz');p=N(k,k.node('GeometryNodeInputPosition').outputs[0])
    np_=p+(v+(0,0,9.81/dg))*((1.-ex)/dg)-k.vec(0.,0.,q*(9.81/dg));ve=(v+(0,0,9.81/dg))*ex-(0,0,9.81/dg);kk=k.mn(S*streak/k.mx(ve.len()*sc.render.motion_blur_shutter/fps,1e-6),1.);dead=k.mx(k.mx(q<0.,q>1.25),np_.xyz()[2]<p.xyz()[2]-.02)
    g=k.store(geo,'velocity',ve*kk,vec=True);g=k.store(g,'dead',dead);g=k.store(g,'np',np_,vec=True);g=k.store(g,'kind',k.rnd(5,0.,3.999));dl=k.node('GeometryNodeDeleteGeometry',domain='POINT');k.put(dl.inputs[0],g);k.put(dl.inputs[1],k.attr('dead')>.5)
    sp=k.node('GeometryNodeSetPosition');k.put(sp.inputs[0],dl.outputs[0]);k.put(sp.inputs['Position'],k.attr('np',True));al=k.node('FunctionNodeAlignRotationToVector',{'Vector':k.attr('velocity',True)},axis='Z')
    ins=k.node('GeometryNodeInstanceOnPoints',{'Points':sp.outputs[0],'Instance':_pick(k,SR),'Pick Instance':True,'Rotation':al.outputs[0]});k.put(ins.inputs['Instance Index'],k.f('FLOOR',k.attr('kind')));k.put(ins.inputs['Scale'],k.vec(S,S,S*1.5));k.fin(k.node('GeometryNodeRealizeInstances',{0:ins.outputs[0]}).outputs[0]);o.visible_shadow=False;o['水点']=len(p0)
    r=[o]
    if mist and any(P):r.append(_puffs('AIR_MIST',list(range(int(f0)-1,int(f1)+2)),P,'card',.05,min(p.z for p in p0),churn=2.))
    return r

def headlight_beam(root,frames=None,lamps=None,strength=1.,color=(1.,.93,.80),length=16.,mode='vol',pitch=-1.6,on=None,ground=.0,wind=(.55,.30)):
    """render script"""
    if isinstance(root,str):root=D.objects[root]
    sc=bpy.context.scene;fr=frames or (sc.frame_start,sc.frame_end);bpy.context.view_layer.update();R=[]
    if not lamps:h=_hull(root);lamps=[(h['c'][0]+a*h['hw']*.72,h['c'][1]-h['hl']-.02,h['z0']+.62) for a in(-1,1)]
    gz=ground-root.matrix_world.translation.z
    for i,lp in enumerate(lamps):
        m,k,o_=_shader('AIR_光柱');p=N(k,k.node('ShaderNodeTexCoord').outputs['Object'],True);w=_keyw(k,.35,fr);onv=k.node('ShaderNodeValue');onv.outputs[0].default_value=1.;onv.label='开关'
        for f,v in on or():onv.outputs[0].default_value=v;onv.outputs[0].keyframe_insert('default_value',frame=f)
        def dens(p,det):
            x,y,z=p.xyz();d=k.mx(-y,.02);ta=x/d;tb=z/d;a=k.exp(-(ta*ta/.055))*k.ss(tb,.035,-.012)*k.exp(-(tb*tb/.022));hot=k.exp(-(ta*ta/.008))*k.exp(-((tb+.02)*(tb+.02)/.0016));return (a*.55+hot)/(d*d+.35)*k.exp(-(d/7.5))*k.ss(d,length,length*.55)*k.ss(z,gz-lp[2],gz-lp[2]+.1),d
        nz=lambda p:k.ss(k.noise(p*(1.,.45,1.)+k.vec(0.,w*1.2,0.),w,1.3,2.),.28,.72,.35,1.5)
        L0,Lh,U,B=length,.62*length*.72,.045*length,min(.30*length,lp[2]-gz)
        if mode=='vol':
            d,_=dens(p,1);e=k.node('ShaderNodeEmission',{'Color':(*color,1)});k.put(e.inputs['Strength'],d*nz(p)*N(k,onv.outputs[0])*(.16*strength));k.t.links.new(e.outputs[0],o_.inputs['Volume'])
        else:
            g=k.node('ShaderNodeNewGeometry');vt=k.node('ShaderNodeVectorTransform',vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT');k.t.links.new(g.outputs['Incoming'],vt.inputs[0]);dr=N(k,vt.outputs[0],True)*-1.;_,y,_=p.xyz();st=k.mx(-y,.25)*.16;tot=None
            for j in range(9):d,_=dens(p+dr*(st*(j+.5)),0);tot=d if tot is None else tot+d
            e=k.node('ShaderNodeEmission',{'Color':(*color,1)});k.put(e.inputs['Strength'],tot*st*nz(p)*N(k,onv.outputs[0])*(.16*strength));tr=k.node('ShaderNodeBsdfTransparent').outputs[0]
            ad=k.node('ShaderNodeAddShader',{0:e.outputs[0],1:tr}).outputs[0];k.t.links.new(k.node('ShaderNodeMixShader',{0:N(k,g.outputs['Backfacing']),1:ad,2:tr}).outputs[0],o_.inputs[0])
        a,y0=.03,-.02;q=[(x,y0,z) for z in(-a,a) for x in(-a,a)]+[(x,-L0,z) for z in(-B,U) for x in(-Lh,Lh)];d1=B/.30;q=[(-a,y0,-a),(a,y0,-a),(-a,y0,a),(a,y0,a),(-d1*.45,-d1,-B),(d1*.45,-d1,-B),(-Lh,-L0,-B),(Lh,-L0,-B),(-Lh,-L0,U),(Lh,-L0,U)]
        import bmesh;b=bmesh.new();[b.verts.new(x) for x in q];bmesh.ops.convex_hull(b,input=b.verts);bmesh.ops.recalc_face_normals(b,faces=b.faces);me=D.meshes.new('AIR_BEAM');b.to_mesh(me);b.free();me.materials.append(m);o=D.objects.new(_name('AIR_BEAM'),me);_col().objects.link(o);o.parent=root;o.location=lp;o.rotation_euler=(math.radians(-pitch)*1.,0,0)
        o.visible_shadow=o.visible_diffuse=o.visible_glossy=False;R.append(o)
    return R
