"""render script"""
import bpy,math,random,re
import numpy as np
from mathutils import Vector,Matrix,Euler,noise
from mathutils.bvhtree import BVHTree
D=bpy.data

ALIAS={'仪表盘':'GAUGES','方向盘_转':'WHEEL_TURN','方向盘_圈':'WHEEL_RIM','拨杆_转向灯':'STALK_SIGNAL','拨杆_雨刷':'STALK_WIPER','后视镜_转':'MIRROR_BALL','帘_留缝_左':'CURTAIN_FRONT_L','帘_留缝_右':'CURTAIN_FRONT_R','帘_留缝_左_环':'CURTAIN_FRONT_L_rings','帘_留缝_右_环':'CURTAIN_FRONT_R_rings','帘_束起_左':'CURTAIN_TIED_L','帘_束起_右':'CURTAIN_TIED_R','侧帘_左':'CURTAIN_SIDE_L','侧帘_右':'CURTAIN_SIDE_R','旋钮_左温度':'KNOB_TEMP_L','旋钮_右温度':'KNOB_TEMP_R','旋钮_中控':'KNOB_CENTER'}
def ob(name,kind=None):
    """render script"""
    if name in ALIAS and any(o.name.startswith(ALIAS[name]) for o in D.objects):name=ALIAS[name]
    p=re.compile(re.escape(name)+r'(\.\d{3})?$');C=[o for o in D.objects if p.match(o.name) and(kind is None or o.type==kind)]
    def on(o):
        while o:
            if o.name.startswith(('HERO_cabin_CAR','HEARSE_ROOT')):return 0
            o=o.parent
        return 1
    return min(C,key=lambda o:(bool(o.hide_render),on(o),len(o.name),o.name)) if C else None
def root():
    h=next((o for o in D.objects if o.name.startswith('HERO_cabin_CAR')),None) or D.objects.get('HEARSE_ROOT')
    if not h:raise RuntimeError('没有 HEARSE_ROOT，先开车厢或 hang_cabin()')
    return h
def car(o):
    """render script"""
    return root().matrix_world.inverted()@o.matrix_world
def verts(o):
    n=len(o.data.vertices);P=np.empty(n*3);o.data.vertices.foreach_get('co',P);M=np.array(car(o));return P.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def bvh(*os):
    V=[];F=[]
    for o in os:
        b=len(V);V+=[Vector(p) for p in verts(o)];F+=[[b+i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V,F)
def add(name,data,parent=0,loc=(0,0,0)):
    o=D.objects.new(name,data);c=D.collections.get('CABIN') or bpy.context.scene.collection;c.objects.link(o);o.parent=root() if parent==0 else parent;o.location=loc;return o
def mesh(name,V,F,mat=None,smooth=True):
    m=D.meshes.new(name);V=np.asarray(V,dtype=np.float32).reshape(-1,3);m.from_pydata(V.tolist() if len(V)<200 else [tuple(v) for v in V.tolist()],[],F)
    if smooth:m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if mat:m.materials.append(mat)
    m.update();return m
def curves(idb):
    a=idb.animation_data and idb.animation_data.action
    return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves] if a else []
def bake(idb,path,F,vals,index=-1,interp='LINEAR'):
    """render script"""
    v0=vals[0];vec=hasattr(v0,'__len__')
    own=idb.id_data;dp=path if own==idb else idb.path_from_id(path);idb.keyframe_insert(path,index=index,frame=F[0]);cs=[c for c in curves(own) if c.data_path==dp and(index<0 or c.array_index==index)]
    A=np.array(vals,dtype=np.float64).reshape(len(F),-1);code=bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items[interp].value
    for c in cs:
        k=c.keyframe_points;k.clear();k.add(len(F));co=np.empty(len(F)*2);co[0::2]=F;co[1::2]=A[:,c.array_index if vec and index<0 else 0];k.foreach_set('co',co);k.foreach_set('interpolation',[code]*len(F));c.update()
class NT:
    """render script"""
    def __init__(s,tree):s.t=tree;s.L=tree.links.new
    def n(s,kind,**k):
        x=s.t.nodes.new('ShaderNode'+kind)
        for a,b in k.items():setattr(x,a,b)
        return x
    def put(s,sock,v):
        if hasattr(v,'is_linked') or hasattr(v,'links'):s.L(v,sock)
        else:sock.default_value=v
    def m(s,op,*v,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp)
        for i,q in enumerate(v):s.put(x.inputs[i],q)
        return x.outputs[0]
    def dot(s,a,b):
        x=s.n('VectorMath',operation='DOT_PRODUCT');s.put(x.inputs[0],a);s.put(x.inputs[1],b);return x.outputs['Value']
    def step(s,x,a,b):
        r=s.n('MapRange',interpolation_type='SMOOTHSTEP');s.put(r.inputs[0],x);s.put(r.inputs[1],a);s.put(r.inputs[2],b);return r.outputs[0]
    def noise(s,vec,scale,detail=3,rough=.55):
        x=s.n('TexNoise');s.put(x.inputs['Vector'],vec);x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;x.inputs['Roughness'].default_value=rough;return x.outputs[0]
    def xyz(s,x,y,z):
        c=s.n('CombineXYZ')
        for i,q in enumerate((x,y,z)):s.put(c.inputs[i],q)
        return c.outputs[0]
def shader(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();t=NT(m.node_tree);t.out=t.n('OutputMaterial');return m,t
def plain(name,col,rough=.6,**k):
    m=D.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough
    for a,v in k.items():p.inputs[a.replace('_',' ')].default_value=v
    return m
def over(t,fac,bsdf):
    """render script"""
    mx=t.n('MixShader');t.put(mx.inputs[0],fac);t.L(t.n('BsdfTransparent').outputs[0],mx.inputs[1]);t.L(bsdf,mx.inputs[2]);t.L(mx.outputs[0],t.out.inputs[0])

def _poly(x,y):return np.stack([np.ones_like(x),x*x,y,x*x*y,y*y,y*y*y,x**4,x*x*y*y],-1)
def glass_outer():
    """render script"""
    W=ob('WINDSHIELD','MESH')
    if W:
        P=verts(W);n=W.data['outer'];c=np.array(W.data['fit'][:]);V=P[:n];F=[tuple(p.vertices) for p in W.data.polygons if max(p.vertices)<n];return V,F,lambda x,y:_poly(np.asarray(x,float),np.asarray(y,float))@c
    B=ob('BODY','MESH');me=B.data;gi=[i for i,m in enumerate(me.materials) if m and m.name.startswith('N_风挡玻璃')]
    if not gi:raise RuntimeError('BODY 上没找到 N_风挡玻璃')
    P=verts(B);F=[tuple(p.vertices) for p in me.polygons if p.material_index in gi];ids=sorted({i for f in F for i in f});nw={a:b for b,a in enumerate(ids)};V=P[ids];F=[tuple(nw[i] for i in f) for f in F]
    e=_poly
    c=np.linalg.lstsq(e(V[:,0],V[:,1]),V[:,2],rcond=None)[0];r=V[:,2]-e(V[:,0],V[:,1])@c;k=r>-.004;c=np.linalg.lstsq(e(V[k,0],V[k,1]),V[k,2],rcond=None)[0]
    f=lambda x,y:e(np.asarray(x,float),np.asarray(y,float))@c;f.c=c
    return V,F,f
def surf(f,x,y,h=0.):
    """render script"""
    x=np.asarray(x,float);y=np.asarray(y,float);d=1e-4;gx=(f(x+d,y)-f(x-d,y))/(2*d);gy=(f(x,y+d)-f(x,y-d))/(2*d);n=np.stack([-gx,-gy,np.ones_like(gx)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
    return np.stack([x,y,f(x,y)],-1)+n*np.asarray(h)[...,None]

BLADES=[(.615,-1.045,.60,180.,89.),(-.02,-1.095,.52,176.,80.)]
def fmesh(name,V,F,mat,attrs={}):
    """render script"""
    m=D.meshes.new(name);F=np.asarray(F,np.int32);k,s=F.shape;m.vertices.add(len(V));m.vertices.foreach_set('co',np.asarray(V,np.float32).ravel());m.loops.add(k*s);m.loops.foreach_set('vertex_index',F.ravel());m.polygons.add(k);m.polygons.foreach_set('loop_start',np.arange(0,k*s,s,dtype=np.int32));m.polygons.foreach_set('use_smooth',np.ones(k,bool))
    for a,v in attrs.items():
        v=np.asarray(v,np.float32);x=m.attributes.new(a,'FLOAT' if v.ndim==1 else 'FLOAT_VECTOR','POINT');x.data.foreach_set('value' if v.ndim==1 else 'vector',v.ravel())
    m.materials.append(mat);m.update(calc_edges=True);m.validate();return m
def _cosb(f):return [1/math.sqrt(1+float((f(px,py+.05)-f(px,py-.05))/.1)**2) for px,py,*_ in BLADES]
def _wiper(bi,f,NP=33):
    """render script"""
    met=D.materials.get('FX_雨刷臂') or plain('FX_雨刷臂',(.016,.016,.017),.42);rub=D.materials.get('FX_雨刷胶') or plain('FX_雨刷胶',(.008,.008,.009),.55);px,py,L,a0,a1=BLADES[bi];cb=_cosb(f)[bi];R=[];F=[];MI=[];c=lambda v:(lambda u:v)
    def loft(ra,rb,n,w,h0,h1,mi,lean=0.,off=0.):
        b=len(R)
        for i in range(n):
            u=i/(n-1);r=ra+(rb-ra)*u;W=w(u)/2;R.extend([(r,off-W,h0(u),lean),(r,off+W,h0(u),lean),(r,off+W*.72,h1(u),0),(r,off-W*.72,h1(u),0)])
        Q=[(b+i*4+k,b+i*4+(k+1)%4,b+i*4+4+(k+1)%4,b+i*4+4+k) for i in range(n-1) for k in range(4)]+[(b,b+3,b+2,b+1),(b+4*n-4,b+4*n-3,b+4*n-2,b+4*n-1)];F.extend(Q);MI.extend([mi]*len(Q))
    loft(.09*L,L,25,c(.0016),c(.0002),c(.0075),1,lean=.0035);loft(.09*L,L,25,c(.0055),c(.0072),c(.0095),1)
    loft(.085*L,L+.006,25,lambda u:.013-.005*abs(2*u-1)**3,c(.0095),lambda u:.0150+.004*(1-abs(2*u-1)**2),0,off=.001)
    loft(.50*L,.60*L,6,c(.019),c(.012),c(.026),0);loft(-.012,.17*L,8,lambda u:.030-.010*u,lambda u:.010+.012*u,lambda u:.030+.012*u,0)
    loft(.16*L,.555*L,12,lambda u:.017-.007*u,lambda u:.026+.006*math.sin(3.1*u)-.004*u,lambda u:.036+.005*math.sin(3.1*u)-.006*u,0);A=np.array(R)
    def pose(x,dr):
        th=math.radians((a0+a1)/2+x*(a0-a1)/2);r=A[:,0];s=A[:,1]+dr*A[:,3];return surf(f,px+r*math.cos(th)-s*math.sin(th),py+(r*math.sin(th)+s*math.cos(th))*cb,A[:,2])
    me=mesh('WIPER',pose(1,1),F,met,smooth=False);me.materials.append(rub);me.polygons.foreach_set('material_index',MI);o=add('WIPER_'+'LR'[bi],me);xs=[1-2*i/(NP-1) for i in range(NP)]
    for dr,xx in((1,xs),(-1,xs[::-1])):
        for x in xx:k=o.shape_key_add(name=f'{dr}_{x:.2f}',from_mix=False);k.interpolation='KEY_LINEAR';k.data.foreach_set('co',pose(x,dr).astype(np.float32).ravel())
    me.shape_keys.use_relative=False;me.shape_keys.eval_time=me.shape_keys.key_blocks[0].frame;return o
def wipers(frames,period=46,wet=.7,clock=None,phase=14,sweep=30,slush=.6,salt=.5,seed=3041):
    FR=list(range(-1,frames+3));clock=clock or(lambda f:f);C=[clock(max(0,min(frames+1,f)))+phase+(f if f<0 else 0) for f in FR];rs=np.random.RandomState(seed);sweep=min(sweep,period)
    for n in('风挡_水珠',):
        o=ob(n)
        if o:o.hide_render=o.hide_viewport=True
    V,Fc,f=glass_outer()
    cosb=_cosb(f)

    g=D.node_groups.new('FX_雨刷时钟','ShaderNodeTree');g.interface.new_socket('t',in_out='OUTPUT',socket_type='NodeSocketFloat');gv=g.nodes.new('ShaderNodeValue');go=g.nodes.new('NodeGroupOutput');g.links.new(gv.outputs[0],go.inputs[0]);gv.outputs[0].default_value=C[1]
    bake(g,f'nodes["{gv.name}"].outputs[0].default_value',FR,C) if False else None
    for a,c in zip(FR,C):gv.outputs[0].default_value=c;gv.outputs[0].keyframe_insert('default_value',frame=a)
    for c in curves(g):
        for k in c.keyframe_points:k.interpolation='LINEAR'
    def wiped(t,vec):
        """render script"""
        cg=t.n('Group');cg.node_tree=g;now=cg.outputs[0];sp=t.n('SeparateXYZ');t.put(sp.inputs[0],vec);age=mask=None;edge=rad=None
        for (px,py,L,a0,a1),cb in zip(BLADES,cosb):
            u=t.m('SUBTRACT',sp.outputs[0],px);v=t.m('DIVIDE',t.m('SUBTRACT',sp.outputs[1],py),cb);mid=math.radians((a0+a1)/2);h=math.radians((a0-a1)/2)
            p=t.m('ADD',t.m('MULTIPLY',u,math.cos(mid)),t.m('MULTIPLY',v,math.sin(mid)));q=t.m('SUBTRACT',t.m('MULTIPLY',v,math.cos(mid)),t.m('MULTIPLY',u,math.sin(mid)))
            r=t.m('SQRT',t.m('ADD',t.m('MULTIPLY',u,u),t.m('MULTIPLY',v,v)));rel=t.m('ARCTAN2',q,p)
            x=t.m('DIVIDE',rel,h,clamp=False);x=t.m('MAXIMUM',t.m('MINIMUM',x,1.),-1.)
            tu=t.m('MULTIPLY',t.m('ARCCOSINE',x),sweep/(2*math.pi))
            A=t.m('MINIMUM',t.m('FLOORED_MODULO',t.m('SUBTRACT',now,tu),period),t.m('FLOORED_MODULO',t.m('ADD',t.m('SUBTRACT',now,sweep),tu),period))
            e=t.m('MINIMUM',t.m('MINIMUM',t.m('SUBTRACT',L,r),t.m('SUBTRACT',r,.09*L)),t.m('MULTIPLY',t.m('SUBTRACT',h,t.m('ABSOLUTE',rel)),r))
            mk=t.m('GREATER_THAN',e,0.);A=t.m('ADD',A,t.m('MULTIPLY',t.m('SUBTRACT',1.,mk),9999.))
            if age is None:age,mask,edge,rad=A,mk,e,r
            else:age=t.m('MINIMUM',age,A);rad=t.m('ADD',t.m('MULTIPLY',rad,mask),t.m('MULTIPLY',r,t.m('SUBTRACT',1.,mask)));edge=t.m('MAXIMUM',edge,e);mask=t.m('MAXIMUM',mask,mk)
        return age,mask,edge,rad
    arm=[ob('WIPER_L','MESH'),ob('WIPER_R','MESH')]
    if not all(arm):arm=[_wiper(i,f) for i in range(2)]
    for o in arm:
        K=o.data.shape_keys;kf=[k.frame for k in K.key_blocks];NP=len(kf)//2;ev=[]
        for c in C:
            u=(c%period)/sweep
            if u>=1:x=kf[0]
            else:
                cv=(1-math.cos(2*math.pi*u))/2*(NP-1);b=0 if u<=.5 else NP;q=cv if u<=.5 else NP-1-cv;i=max(0,min(NP-2,int(q)));x=kf[b+i]+(kf[b+i+1]-kf[b+i])*(q-i)
            ev.append(x)

        bake(K,'eval_time',FR,ev);fix_wrap(K,FR,ev,kf)

    lim=V[:,1].min(),V[:,1].max();gb=BVHTree.FromPolygons([Vector((v[0],v[1],0)) for v in V],Fc)
    def inside(x,y):return gb.ray_cast(Vector((x,y,1)),Vector((0,0,-1)))[0] is not None
    def fan(x,y):
        for (px,py,L,a0,a1),cb in zip(BLADES,cosb):
            u=x-px;v=(y-py)/cb;r=math.hypot(u,v);th=math.degrees(math.atan2(v,u))%360
            if .09*L<r<L and a1<th<a0:return True
        return False
    VV=[];FF=[];cen=[];thr=[];snow=[];nb=0;tot=int(9500*wet)
    for i in range(tot):
        for _ in range(30):
            x=rs.uniform(-.82,.82);y=rs.uniform(*lim)
            if inside(x,y):break
        else:continue
        w=fan(x,y);big=rs.rand();rad=(.0004+.0011*big**3) if w else(.0005+.0009*big if big<.75 else .0012+.0022*((big-.75)/.25)**2)
        n=6 if rad<.001 else 9;rings=((1.,0.),(.80,.30),(.42,.52)) if n==6 else((1.,0.),(.93,.20),(.70,.42),(.36,.56));ph=rs.uniform(0,6.28);el=rs.uniform(1,1.25) if rad<.0015 else rs.uniform(1.05,1.6);lob=rs.uniform(-.14,.14,3)
        ring=[]
        for q,h in rings:
            a=ph+np.arange(n)*2*math.pi/n;k=1+(lob[0]*np.cos(2*a)+lob[1]*np.sin(3*a)+lob[2]*np.cos(a));ring.append(np.stack([np.cos(a)*rad*q*k,np.sin(a)*rad*q*k*el,np.full(n,h*rad*.95)],-1))
        d=np.concatenate(ring+[np.array([[0,0,rad*.58]])]);VV.append((x+d[:,0],y+d[:,1]*.88,d[:,2]));m=len(rings)
        for j in range(m-1):
            for k in range(n):a=nb+j*n+k;b=nb+j*n+(k+1)%n;FF+=[(a,b,b+n),(a,b+n,a+n)]
        for k in range(n):FF.append((nb+(m-1)*n+k,nb+(m-1)*n+(k+1)%n,nb+m*n))
        c=len(d);nb+=c;cen+=[(x,y,0)]*c;thr+=[2+rs.rand()**.75*period*.95]*c;snow+=[1. if rs.rand()<(.22 if w else .06) else 0.]*c
    X,Y,H=(np.concatenate([v[i] for v in VV]) for i in range(3));m,t=shader('FX_挡风水珠')
    at=t.n('Attribute',attribute_name='c');th=t.n('Attribute',attribute_name='k');sn=t.n('Attribute',attribute_name='s');age,mk,_,_=wiped(t,at.outputs['Vector']);since=t.m('SUBTRACT',age,th.outputs['Fac']);vis=t.m('GREATER_THAN',since,0.)
    wa=t.n('BsdfGlass');wa.inputs['IOR'].default_value=1.33;wa.inputs['Roughness'].default_value=.0;ice=t.n('BsdfTranslucent');ice.inputs[0].default_value=(.85,.87,.9,1);ic2=t.n('BsdfDiffuse');ic2.inputs[0].default_value=(.8,.82,.85,1);ad=t.n('MixShader');t.L(ice.outputs[0],ad.inputs[1]);t.L(ic2.outputs[0],ad.inputs[2])
    mx=t.n('MixShader');t.put(mx.inputs[0],t.m('MULTIPLY',sn.outputs['Fac'],t.m('SUBTRACT',1.,t.m('MULTIPLY',t.step(since,2.,14.),.93))));t.L(wa.outputs[0],mx.inputs[1]);t.L(ad.outputs[0],mx.inputs[2]);over(t,vis,mx.outputs[0])
    drops=add('FX_挡风水珠',fmesh('FX_挡风水珠',surf(f,X,Y,H+.0003),FF,m,{'c':cen,'k':thr,'s':snow}));drops.visible_shadow=False

    m,t=shader('FX_挡风水膜');tc=t.n('TexCoord').outputs['Object'];age,mk,edge,rad=wiped(t,tc);age=t.m('MINIMUM',age,999.)
    fresh=t.m('EXPONENT',t.m('DIVIDE',age,-7.));old=t.step(age,0.,float(period))
    ln=t.noise(t.xyz(t.m('MULTIPLY',rad,1.),0.,0.),260,2,.7);lines=t.step(ln,.52,.72);l2=t.step(t.noise(t.xyz(rad,.3,0.),70,1),.60,.70)
    mist=t.step(t.noise(tc,900,2,.7),.52,.68);patch=t.noise(tc,7,4,.6);sp=t.n('SeparateXYZ');t.put(sp.inputs[0],tc);run=t.noise(t.xyz(t.m('MULTIPLY',sp.outputs[0],1.),t.m('MULTIPLY',sp.outputs[1],.05),0.),55,3,.65)
    ins=t.m('ADD',t.m('MULTIPLY',fresh,t.m('ADD',t.m('MULTIPLY',lines,.20*wet),t.m('MULTIPLY',l2,.16*wet))),t.m('ADD',t.m('MULTIPLY',t.m('MULTIPLY',old,mist),.10*wet),t.m('MULTIPLY',lines,.018)))
    dirt=t.m('MULTIPLY',t.step(t.m('ADD',t.m('MULTIPLY',patch,.7),t.m('MULTIPLY',run,.45)),.42,.80),.42*salt);rim=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.step(t.m('ABSOLUTE',t.m('ADD',edge,t.m('MULTIPLY',t.m('SUBTRACT',patch,.5),.012))),.0005,.0065)),.30*salt)
    outs=t.m('ADD',t.m('ADD',dirt,.03*salt),t.m('MULTIPLY',mist,.12*wet));fac=t.m('ADD',t.m('ADD',t.m('MULTIPLY',mk,ins),t.m('MULTIPLY',t.m('SUBTRACT',1.,mk),outs)),rim,clamp=True)
    tl=t.n('BsdfTranslucent');tl.inputs[0].default_value=(.62,.63,.64,1);df=t.n('BsdfDiffuse');df.inputs[0].default_value=(.42,.43,.44,1);a=t.n('MixShader');a.inputs[0].default_value=.4;t.L(tl.outputs[0],a.inputs[1]);t.L(df.outputs[0],a.inputs[2]);over(t,fac,a.outputs[0])
    film=add('FX_挡风水膜',mesh('FX_挡风水膜',surf(f,V[:,0],V[:,1],.0002),Fc,m));film.visible_shadow=False

    sl=None
    if slush>0:
        VV=[];FF=[]
        def ridge(X,Y,wf,sd):
            n=len(X);b=len(VV);q=9;T=np.gradient(np.stack([X,Y],-1),axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9
            for i in range(n):
                w=wf(i/(n-1),i);
                for k in range(q):
                    a=math.pi*k/(q-1);j=1+.55*noise.noise((X[i]*160+sd,Y[i]*160,k*.9))+.3*noise.noise((X[i]*420,Y[i]*420+sd,k*1.7));o=w*math.cos(a)*(1+.3*noise.noise((i*.31,k,sd)));VV.append((X[i]-T[i,1]*o,Y[i]+T[i,0]*o,max(-.0005,w*.62*math.sin(a)*j)))
                    if i and k:c=b+i*q+k;FF.append((c-q-1,c-q,c,c-1))
        def blob(x,y,r,sd):ridge(np.linspace(x-r,x+r,6),np.full(6,y)+np.linspace(-r,r,6)*math.sin(sd),lambda u,i:r*math.sqrt(max(0,1-(2*u-1)**2))+1e-5,sd)
        N=lambda *a:noise.noise(a)
        for bi,((px,py,L,a0,a1),cb) in enumerate(zip(BLADES,cosb)):
            for q,(ang,sd,amp) in enumerate(((a1,-1,1.),(a0,1,1.15))):
                th=math.radians(ang);r=np.linspace(.13*L,L*(1.01 if q==0 else 1.04),170);s=sd*(.011+.004*np.sin(r*37+bi));X=px+r*math.cos(th)-s*math.sin(th);Y=py+(r*math.sin(th)+s*math.cos(th))*cb
                ok=np.array([inside(x,y) and not fan(x,y) for x,y in zip(X,Y)]);w=lambda u,i:1e-5 if not ok[i] else slush*amp*max(0,.0045+.010*u**3*(q==0)+.0085*N(u*7+bi*3,q*5.,sd)+.004*N(u*31,bi,q))
                ridge(X,Y,w,11*bi+q)
                for k in range(46):
                    i=rs.randint(0,170);o=abs(rs.normal(0,.012))+.006;x=X[i]-math.sin(th)*sd*o;y=Y[i]+math.cos(th)*sd*o
                    if ok[i] and inside(x,y) and not fan(x,y):blob(x,y,rs.uniform(.0007,.0024)*(.6+slush),k*1.3)
            for k in range(70):
                th=math.radians(rs.uniform(a1,a0));r=L+abs(rs.normal(0,.004))+.0012;x=px+r*math.cos(th);y=py+r*math.sin(th)*cb
                if inside(x,y) and not fan(x,y):blob(x,y,rs.uniform(.0005,.0019)*(.6+slush),k)
        VV=np.array(VV);m,t=shader('FX_雪泥');tc=t.n('TexCoord').outputs['Object'];nz=t.noise(tc,120,4);cr=t.n('ValToRGB');cr.color_ramp.elements[0].position=.3;cr.color_ramp.elements[0].color=(.17,.165,.16,1);cr.color_ramp.elements[1].position=.62;cr.color_ramp.elements[1].color=(.62,.64,.67,1);t.L(nz,cr.inputs[0])
        p=t.n('BsdfPrincipled');t.L(cr.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.28;p.inputs['Transmission Weight'].default_value=.0;bu=t.n('Bump');bu.inputs['Strength'].default_value=.5;bu.inputs['Distance'].default_value=.0015;t.put(bu.inputs['Height'],t.noise(tc,700,3));t.L(bu.outputs[0],p.inputs['Normal']);tl=t.n('BsdfTranslucent');t.L(cr.outputs[0],tl.inputs[0]);mx=t.n('MixShader');mx.inputs[0].default_value=.35;t.L(p.outputs[0],mx.inputs[1]);t.L(tl.outputs[0],mx.inputs[2]);t.L(mx.outputs[0],t.out.inputs[0])
        sl=add('FX_雪泥',fmesh('FX_雪泥',surf(f,VV[:,0],VV[:,1],VV[:,2]),FF,m))
    return {'arm':arm[0],'arms':arm,'drops':drops,'film':film,'slush':sl}
def fix_wrap(K,FR,ev,kf):
    """render script"""
    for c in curves(K):
        for k,a,b in zip(c.keyframe_points,ev,ev[1:]):
            if b<a-(kf[-1]-kf[0])*.3:k.interpolation='CONSTANT'
        c.update()

def _norm(events):return [(e[0],e[1],e[2] if len(e)>2 else 1.) for e in events]
def _up(o):
    r=[]
    while o:r.append(o);o=o.parent
    return r
def sway(frames,events=(),clock=None,amp=1.,parts=('body','card','curtain','roses'),opened=None,seed=11):
    H=root();ck=clock or(lambda f:f);F=list(range(0,frames+2));cl=lambda f:max(1,min(frames+1,f));C=[ck(cl(f))-(f<1) for f in F];ev=[(ck(cl(f)),k,s) for f,k,s in _norm(events)]
    st={k:[0.,0.] for k in('h','p','r','cx','cy','tw','kx','ky','rx','ry')};out={k:[] for k in st};out['ya']=[]
    def osc(k,w,z,target,dt,imp=0.):
        x,v=st[k];a=w*w*(target-x)-2*z*w*v;v+=a*dt+imp;st[k]=[x+v*dt,v];return a
    nz=lambda s,q,k:noise.noise((s*q,k*7.7+.3,seed*.61));t=C[0]-60.
    for c in C:
        n=max(1,int((c-t)*12+.5));dt=(c-t)/n;d=dt/30
        for _ in range(n):
            if dt<=0:break
            t0=t;t+=dt;s=t/30;lat=.12*nz(s,.45,1)+.06*nz(s,1.3,2);lon=.06*nz(s,.6,3);ih=ip=0.
            for te,kind,k in ev:
                u=t-te
                if kind=='gust' and u>0:lat+=1.6*k*(1-math.exp(-u/3.))*math.exp(-u/34)*(1+.35*nz(s,2.2,4))
                elif kind=='swerve' and u>0:lat+=4.2*k*math.exp(-u/26)*math.sin(u*.21)*(1-math.exp(-u/3.))
                elif kind=='bump':
                    if t0<te<=t:ih+=.075*k;ip+=.034*k
                    if t0<te+5.7<=t:ih+=.075*k;ip-=.040*k
            ah=osc('h',8.,.30,.0011*nz(s,2.6,5)+.0005*nz(s,7.,6),d,ih);ap=osc('p',8.8,.32,.0009*nz(s,1.7,7),d,ip);ar=osc('r',7.2,.26,lat*.0072+.0014*nz(s,1.1,8),d)
            ax=lat+1.3*ar;ay=lon+1.2*ap
            osc('cx',8.4,.05,ax/9.81-st['r'][0],d);osc('cy',8.4,.05,-ay/9.81-st['p'][0]+.02*nz(s,.9,9),d);osc('tw',2.6,.12,.16*nz(s,.35,10)+1.4*ax/9.81,d)
            osc('kx',3.9,.24,.55*ax/9.81,d);osc('ky',3.7,.20,-1.1*ay/9.81+.012*nz(s,.5,12)+.18*lat/9.81,d);osc('rx',15.,.11,-.16*ay/9.81+.0009*ah,d);osc('ry',14.,.11,.22*ax/9.81,d)
        for k in st:out[k].append(.55*math.tanh(st[k][0]*amp/.55) if k in('cx','cy') else st[k][0]*amp)
    g=ob('仪表盘');attached=bool(g) and H in _up(g);Z=[0.]*len(F)
    if 'body' in parts and attached:sg=-1 if abs(abs(H.rotation_euler.z)-math.pi)<.1 else 1;bake(H,'delta_location',F,[(0,0,h) for h in out['h']]);bake(H,'delta_rotation_euler',F,[(sg*a,sg*b,0) for a,b in zip(out['p'],out['r'])])
    if 'card' in parts:
        a,b=ob('圣卡_摆'),ob('圣卡_转')
        if a:bake(a,'delta_rotation_euler',F,list(zip(out['cy'],out['cx'],Z)))
        if b:bake(b,'delta_rotation_euler',F,[(0,0,w) for w in out['tw']])
    if 'curtain' in parts or opened:
        def op(f):
            o=opened or [(0,0)];p=[k for k in o if k[0]<=f];q=[k for k in o if k[0]>f]
            if not p:return o[0][1]
            if not q:return p[-1][1]
            u=(f-p[-1][0])/(q[0][0]-p[-1][0]);return p[-1][1]+(q[0][1]-p[-1][1])*u*u*(3-2*u)
        for n in('帘_留缝_左','帘_留缝_右','帘_束起_左','帘_束起_右','帘_拉开_左','帘_拉开_右'):
            for suf in('','_环'):
                o=ob(n+suf,'MESH')
                if not o or o.hide_render:continue
                me=o.data;P=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3);hang=np.clip((1.70-P[:,2])/1.08,0,1);sg=1 if '左' in n else -1
                if '束起' in n:hang=(hang/.62)*np.clip((P[:,2]-1.03)/.2,0,1)*.35*(hang<.62)+np.clip((1.02-P[:,2])/.4,0,1)*.45
                if not me.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
                ph=P[:,0]*9;W=[.35*(a-out['ky'][max(0,i-5)]) for i,a in enumerate(out['ky'])];wv=np.sin(hang*math.pi)*np.cos(ph*.8)
                J=[] if suf else [('FX_前后',0*hang,.108*hang**1.35*(1+.18*np.sin(ph)),[v*10 for v in out['ky']]),('FX_左右',-.108*hang**1.4,.010*hang*np.sin(ph*2.3+1),[v*10 for v in out['kx']]),('FX_波',0*hang,.108*wv,[v*10 for v in W])]
                if opened and '留缝' in n:J.append(('FX_开',(sg*.60-P[:,0])*.30,0*hang,[op(f)*1. for f in F]))
                for nm,dx,dy,sig in J:
                    k=o.shape_key_add(name=nm,from_mix=False);Q=P.copy();Q[:,0]+=dx;Q[:,1]+=dy;k.data.foreach_set('co',Q.astype(np.float32).ravel());k.slider_min=-10;k.slider_max=10;bake(k,'value',F,sig)
    if 'roses' in parts:
        for n in('ROSES_FULL_ROOT','ROSES_TILTED_ROOT'):
            o=ob(n)
            if o:bake(o,'delta_rotation_euler',F,list(zip(out['rx'],out['ry'],Z)))
    dg=math.degrees;return {'heave':out['h'],**{b:[dg(v) for v in out[a]] for a,b in(('p','pitch'),('r','roll'),('cx','card'),('ky','curtain'))}}
def wheel(frames,turns=(),events=(),clock=None,micro=1.,seed=5):
    w=ob('方向盘_转','EMPTY');ring=ob('方向盘_圈','MESH');n=len(ring.data.vertices);P=np.empty(n*3);ring.data.vertices.foreach_get('co',P);M=np.array(w.matrix_world.inverted()@ring.matrix_world);P=P.reshape(-1,3)@M[:3,:3].T;P-=P.mean(0);ax=Vector(np.linalg.eigh(P.T@P)[1][:,0])
    if ax.z<0:ax=-ax
    if (w.matrix_world.to_3x3()@ax).dot(root().matrix_world.to_3x3()@Vector((0,1,0)))<0:ax=-ax
    ax=(w.matrix_basis.to_3x3()@ax).normalized();ck=clock or(lambda f:f);cl=lambda f:max(1,min(frames+1,f));F=list(range(0,frames+2));T=sorted(turns);ev=[(ck(cl(f)),k,s) for f,k,s in _norm(events)];A=[];x=v=0.;t=ck(1)-30
    def tgt(f):
        if not T or f<=T[0][0]:return T[0][1] if T else 0.
        if f>=T[-1][0]:return T[-1][1]
        i=max(k for k in range(len(T)) if T[k][0]<=f);u=(f-T[i][0])/(T[i+1][0]-T[i][0]);return T[i][1]+(T[i+1][1]-T[i][1])*u*u*(3-2*u)
    for f in F:
        c=ck(cl(f))-(f<1);n=max(1,int((c-t)*12));dt=(c-t)/n;d=dt/30
        for _ in range(n):
            if dt<=0:break
            t0=t;t+=dt;s=t/30;imp=0.
            for te,k,q in ev:
                if t0<te<=t:imp+={'swerve':520.,'gust':55.,'bump':38.}.get(k,0.)*q
            hold=math.floor(s*1.7+noise.noise((s,seed,0)));m=micro*(2.6*noise.noise((hold*1.37,seed*3.1,2.))+.35*noise.noise((s*6,seed,4.)))
            v+=(18.**2*.42*(tgt(f)+m-x)-2*.30*11.6*v)*d+imp;x+=v*d
        A.append(x)
    E=[];e=None
    for a in A:e=Matrix.Rotation(math.radians(a),3,ax).to_euler('XYZ',e) if e else Matrix.Rotation(math.radians(a),3,ax).to_euler('XYZ');E.append(tuple(e))
    bake(w,'delta_rotation_euler',F,E);return A
def knob(frames,moves,side='左',temps=None):
    k=ob(f'旋钮_{side}温度','EMPTY');F=list(range(0,frames+2));A=[]
    for f in F:
        a=0.
        for f0,f1,dg in moves:
            u=max(0,min(1,(f-f0)/max(1,f1-f0)));n=max(1,round(abs(dg)/15));q=u*u*(3-2*u)*n;i=math.floor(q);r=q-i;a+=dg/n*(min(n,i+max(0,min(1,(r-.35)/.3))))
        A.append(a)
    bake(k,'delta_rotation_euler',F,list(zip([0.]*len(F),[0.]*len(F),[math.radians(a) for a in A])) if k.matrix_basis.to_euler().to_quaternion().angle<1e-3 else [tuple((Matrix.Rotation(math.radians(a),3,k.matrix_basis.to_3x3()@Vector((0,0,1)))).to_euler()) for a in A])
    o=ob('温度_'+side)
    if temps and o:
        tot=sum(abs(m[2]) for m in moves) or 1;idx=[min(len(temps)-1,int(round(abs(a)/tot*(len(temps)-1)))) for a in A]
        for i,v in enumerate(temps):
            c=o if i==0 else o.copy()
            if i:
                c.data=o.data.copy();c.name='FX_温度';c.animation_data_clear()
                for q in o.users_collection:q.objects.link(c)
            c.data.body=str(v);bake(c,'hide_render',F,[float(j!=i) for j in idx],interp='CONSTANT')
    return A

def threads(frames,blow=((0,1.),),every=2,seed=9):
    def bl(f):
        p=sorted(blow)
        if f<=p[0][0]:return p[0][1]
        for (a,x),(b,y) in zip(p,p[1:]):
            if f<=b:return x+(y-x)*(f-a)/(b-a)
        return p[-1][1]
    R=[];ks=list(range(0,frames+2+every,every))
    for q,(rt,n,L,col) in enumerate((((.150,-.690,1.035),14,.105,(.72,.69,.63)),((.122,-.688,1.004),12,.075,(.50,.035,.03)),((-.128,-.689,1.020),13,.088,(.72,.69,.63)))):
        cu=D.curves.new('FX_线头','CURVE');cu.dimensions='3D';cu.bevel_depth=.00042;s=cu.splines.new('NURBS');s.points.add(n-1);s.use_endpoint_u=True;s.order_u=4;cu.materials.append(plain('FX_线头',col,.85));W=np.zeros((n,len(ks),4));W[...,3]=1
        for j,f in enumerate(ks):
            b=bl(f)
            for i in range(n):
                u=i/(n-1);a=u*u;fl=b*a;W[i,j,:3]=(rt[0]+L*(fl*(.30*math.sin(f*.78-u*5+q*2+seed)+.25*noise.noise((f*.11,q,u*2)))+.08*u),rt[1]+L*u*(.12+b*(.68+.2*noise.noise((f*.06,q,3)))),rt[2]+L*(fl*.38*math.sin(f*.92-u*6+q)-(1-b*.78)*u*.95+.10*b*u))
        o=add('FX_线头',cu)
        for i in range(n):bake(s.points[i],'co',ks,W[i])
        R.append(o)
    return R
def _drape(names,x0,x1,y0,y1,step,lift,zmin,jump=.012):
    """render script"""
    T=bvh(*[o for o in(ob(n,'MESH') for n in names) if o]);X=np.arange(x0,x1,step);Y=np.arange(y0,y1,step);I=-np.ones((len(X),len(Y)),int);V=[];U=[]
    for i,x in enumerate(X):
        for j,y in enumerate(Y):
            h=T.ray_cast(Vector((x,y,1.45)),Vector((0,0,-1)))
            if h[0] and h[0].z>zmin and abs(h[1].z)>.35:I[i,j]=len(V);V.append(h[0]+h[1]*(lift if h[1].z>0 else -lift))
    F=[(I[i,j],I[i+1,j],I[i+1,j+1],I[i,j+1]) for i in range(len(X)-1) for j in range(len(Y)-1) if min(I[i,j],I[i+1,j],I[i+1,j+1],I[i,j+1])>=0 and max(V[k].z for k in(I[i,j],I[i+1,j],I[i+1,j+1],I[i,j+1]))-min(V[k].z for k in(I[i,j],I[i+1,j],I[i+1,j+1],I[i,j+1]))<jump]
    return V,F
def _paint(name,A):
    h,w=A.shape;im=D.images.new(name,w,h,alpha=False,is_data=True);B=np.ones((h,w,4),np.float32);B[...,:3]=np.clip(A,0,1)[...,None];im.pixels.foreach_set(B.ravel());im.update();im.pack();return im
def _uv(t,tc,x0,x1,y0,y1):
    s=t.n('SeparateXYZ');t.L(tc,s.inputs[0]);return t.xyz(t.m('DIVIDE',t.m('SUBTRACT',s.outputs[0],x0),x1-x0),t.m('DIVIDE',t.m('SUBTRACT',s.outputs[1],y0),y1-y0),0.)
def dust(amount=.6,seed=21):
    x0,x1,y0,y1=-.78,.78,-1.12,-.70;rs=np.random.RandomState(seed);w,h=1560,420;gy,gx=np.mgrid[0:h,0:w];X=x0+gx/w*(x1-x0);Y=y0+gy/h*(y1-y0);A=np.ones((h,w))
    for cx,cy,n,ln,an in((-.30,-.80,3,.11,.25),(.06,-.86,2,.16,-.35),(-.55,-.88,4,.07,.9)):
        for k in range(n):
            ox=cx+k*.019*math.cos(an+1.57);oy=cy+k*.019*math.sin(an+1.57);u=(X-ox)*math.cos(an)+(Y-oy)*math.sin(an);v=-(X-ox)*math.sin(an)+(Y-oy)*math.cos(an)-.03*(u/ln)**2;e=np.clip((.0068-np.abs(v))/.002,0,1)*np.clip((ln/2-np.abs(u)+.004*rs.rand())/.006,0,1);A*=1-.85*e
    for k in range(16):
        a,b,r=rs.uniform(-.6,.6),rs.uniform(-.92,-.74),rs.uniform(-.6,.6);u=(X-a)*math.cos(r)+(Y-b)*math.sin(r);v=-(X-a)*math.sin(r)+(Y-b)*math.cos(r);d=np.hypot(u/.0065,v/.0092);A*=1-np.clip((1-d)*5,0,1)*(.55+.35*np.sin(np.hypot(u,v-.004)*2*math.pi/.0011))
    d=np.hypot(X+.42,Y+.98);A*=1-.8*np.clip((.0035-np.abs(d-.036))/.0015,0,1)
    V,F=_drape(('仪表台_上软包','仪表罩'),x0,x1,y0,y1,.011,.0007,1.0);m,t=shader('FX_浮灰');tc=t.n('TexCoord').outputs['Object'];tx=t.n('TexImage',image=_paint('FX_浮灰',A),extension='EXTEND');t.L(_uv(t,tc,x0,x1,y0,y1),tx.inputs[0])
    big=t.step(t.noise(tc,9,4,.6),.30,.75);gr=t.step(t.noise(tc,1500,2,.7),.42,.66);fac=t.m('MULTIPLY',t.m('MULTIPLY',tx.outputs[0],amount*.55),t.m('MULTIPLY',t.m('ADD',.25,t.m('MULTIPLY',big,.75)),t.m('ADD',.35,t.m('MULTIPLY',gr,.65))),clamp=True);b=t.n('BsdfDiffuse');b.inputs[0].default_value=(.42,.40,.37,1);over(t,fac,b.outputs[0]);R=[add('FX_浮灰',mesh('FX_浮灰',V,F,m))]
    vs=[];fs=[]
    for k in range(int(150*amount/.6)):
        p=V[rs.randint(len(V))];a=rs.uniform(0,6.28);L=rs.uniform(.0015,.007);wd=.00009
        for j in range(5):
            u=j/4-.5;q=(p.x+math.cos(a)*L*u-math.sin(a)*L*.5*(u*u),p.y+math.sin(a)*L*u+math.cos(a)*L*.5*(u*u),p.z+.0004);vs+=[(q[0]-math.sin(a)*wd,q[1]+math.cos(a)*wd,q[2]),(q[0]+math.sin(a)*wd,q[1]-math.cos(a)*wd,q[2]+.0001)]
            if j:c=len(vs);fs.append((c-4,c-3,c-1,c-2))
    R.append(add('FX_绒毛',mesh('FX_绒毛',vs,fs,plain('FX_绒毛',(.62,.60,.56),.9))));return R
def mats(amount=.8,seed=31):
    R=[];rs=np.random.RandomState(seed)
    for nm,x0,x1,pr in(('脚垫_左',.17,.58,((.285,-.60,.10),(.475,-.57,-.16))),('脚垫_右',-.58,-.17,((-.36,-.55,.35),))):
        if not ob(nm):continue
        y0,y1=-.85,-.35;w,h=820,1000;gy,gx=np.mgrid[0:h,0:w];X=x0+gx/w*(x1-x0);Y=y0+gy/h*(y1-y0);A=np.zeros((h,w))
        for cx,cy,r in pr:
            u=(X-cx)*math.cos(r)+(Y-cy)*math.sin(r);v=-(X-cx)*math.sin(r)+(Y-cy)*math.cos(r);wd=np.interp(v,[-.150,-.138,-.09,-.03,.03,.09,.135,.146],[0,.028,.050,.046,.034,.036,.030,0]);ins=np.clip((wd-np.abs(u-.006*np.sin(v*12)))/.0015,0,1);lug=np.where((v>.030)&(v<.050),0,np.clip(np.sin((v+.55*np.abs(u))*2*math.pi/.0135)*3+.9,0,1));A=np.maximum(A,ins*(lug*.95+.12))
        V,F=_drape((nm,),x0,x1,y0,y1,.006,.0016,.39);m,t=shader('FX_泥印');tc=t.n('TexCoord').outputs['Object'];tx=t.n('TexImage',image=_paint('FX_泥印',A),extension='EXTEND');t.L(_uv(t,tc,x0,x1,y0,y1),tx.inputs[0])
        n=t.noise(tc,38,5,.65);fac=t.m('MULTIPLY',tx.outputs[0],t.m('MULTIPLY',t.step(n,.33,.60),amount),clamp=True);wt=t.m('MULTIPLY',t.step(t.noise(tc,11,3),.50,.60),.35*amount);cr=t.n('MixRGB');t.put(cr.inputs[0],t.step(t.noise(tc,90,4),.45,.62));cr.inputs[1].default_value=(.070,.060,.050,1);cr.inputs[2].default_value=(.42,.43,.45,1)
        p=t.n('BsdfPrincipled');t.L(cr.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.22;b=t.n('Bump');b.inputs['Distance'].default_value=.002;b.inputs['Strength'].default_value=.8;t.put(b.inputs['Height'],t.m('ADD',tx.outputs[0],t.m('MULTIPLY',n,.8)));t.L(b.outputs[0],p.inputs['Normal']);over(t,t.m('MAXIMUM',fac,t.m('MULTIPLY',wt,.5)),p.outputs[0]);R.append(add('FX_泥印',mesh('FX_泥印',V,F,m)))
    return R
def belt():
    dg=bpy.context.evaluated_depsgraph_get();T=[]
    for n in('驾驶座_靠背','驾驶座_座垫'):
        o=ob(n,'MESH');T.append((BVHTree.FromObject(o,dg),car(o),car(o).inverted()))
    def push(p,g=.0035):
        nn=None;bd=9
        for tr,M,I in T:
            h=tr.find_nearest(I@p)
            if h[0] is None:continue
            c=M@h[0];nr=(M.to_3x3()@h[1]).normalized();d=(p-c).dot(nr)
            if (p-c).length<bd:bd=(p-c).length;nn=nr
            if d<g and (p-c).length<.12:p=c+nr*g
        return p,nn
    def path(a,b,bulge,n=70,it=260):
        P=[a.lerp(b,i/(n-1))+bulge*math.sin(math.pi*i/(n-1)) for i in range(n)];N=[Vector((0,-1,0))]*n
        for k in range(it):
            Q=P[:]
            for i in range(1,n-1):Q[i]=(P[i-1]+P[i+1])/2
            for i in range(2,n-2):Q[i],nr=push(Q[i]);N[i]=nr if k==it-1 else N[i]
            P=Q
        N[0]=N[1]=N[2];N[-1]=N[-2]=N[-3]
        for _ in range(8):N=[N[0]]+[(N[i-1]+N[i]*2+N[i+1]).normalized() for i in range(1,n-1)]+[N[-1]]
        return P,N
    bk=Vector((.142,.098,.700));VV=[];FF=[]
    for a,b,bu in((Vector((.662,.325,1.362)),bk,Vector((0,-.30,.02))),(bk,Vector((.640,.045,.560)),Vector((0,-.04,.16)))):
        P,N=path(a,b,bu)
        for i,(p,nr) in enumerate(zip(P,N)):
            tn=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();sd=tn.cross(nr).normalized();end=min(1,.35+min(i,len(P)-1-i)*.12)
            for j in range(5):
                u=j/4-.5;VV.append(p+sd*u*.047*end+nr*(.0012+.0012*math.sin(i*.35)*u))
                if i and j:c=len(VV)-1;FF.append((c-6,c-5,c,c-1))
    mt=D.materials.get('N_安全带') or plain('FX_带',(.02,.02,.022),.7);o=add('FX_扣好的安全带',mesh('FX_安全带',VV,FF,mt));s=o.modifiers.new('厚','SOLIDIFY');s.thickness=.0013

    M=Matrix.Translation(bk);v=[(x,y,z) for z in(-.022,.018) for x,y in((-.0012,-.013),(.0012,-.013),(.0012,.013),(-.0012,.013))];h=ob('驾驶座_带扣');r=h and car(h).to_3x3().normalized().to_4x4() or Matrix.Identity(4)
    t=add('FX_插舌',mesh('FX_插舌',[M@r@Vector(q) for q in v],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],plain('FX_钢',(.55,.55,.56),.28,Metallic=1.),smooth=False));return [o,t]
def dent(depth=.013):
    for n in('驾驶座_座垫','驾驶座_座垫缝线'):
        o=ob(n,'MESH')
        if not o or o.data.get('fx_dent'):continue
        P=verts(o);d=np.zeros(len(P))
        for x,y,rx,ry in((.325,-.02,.075,.12),(.465,-.02,.075,.12),(.395,.02,.15,.10)):d=np.maximum(d,depth*np.exp(-((P[:,0]-x)/rx)**2-((P[:,1]-y)/ry)**2))
        d*=np.clip((P[:,2]-.56)/.06,0,1);P[:,2]-=d;I=np.array(car(o).inverted());o.data.vertices.foreach_set('co',(P@I[:3,:3].T+I[:3,3]).astype(np.float32).ravel());o.data['fx_dent']=1;o.data.update()
def motes(frames,box=((-.45,-.62,1.02),(.55,.45,1.50)),n=420,size=1.,speed=1.,clock=None,seed=61):
    rs=np.random.RandomState(seed);ck=clock or(lambda f:f);lo,hi=np.array(box[0]),np.array(box[1]);P=lo+(hi-lo)*rs.rand(n,3);r=rs.uniform(.00011,.00030,n)*size;O=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float);FC=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)];step=8;co=lambda:(P[:,None]+O[None]*r[:,None,None]).reshape(-1,3).astype(np.float32)
    m,t=shader('FX_浮尘');a=t.n('BsdfTranslucent');b=t.n('BsdfDiffuse');a.inputs[0].default_value=b.inputs[0].default_value=(.95,.92,.86,1);x=t.n('AddShader');t.L(a.outputs[0],x.inputs[0]);t.L(b.outputs[0],x.inputs[1]);t.L(x.outputs[0],t.out.inputs[0])
    o=add('FX_浮尘',mesh('FX_浮尘',co(),[tuple(i*6+j for j in f) for i in range(n) for f in FC],m));o.visible_shadow=False;ks=list(range(0,frames+1+step,step));last=ck(0)
    for f in ks:
        c=ck(min(f,frames+1));dt=max(0,c-last)/30*speed;last=c
        for i in range(n):
            v=noise.noise_vector(Vector(P[i]*3.1)+Vector((c*.006,seed,0)));P[i]+=(np.array(v)*.055+(0,.012,-.004))*dt
        k=o.shape_key_add(name=str(f),from_mix=False);k.interpolation='KEY_CATMULL_ROM';k.data.foreach_set('co',co().ravel())
    K=o.data.shape_keys;K.use_relative=False;bake(K,'eval_time',ks,[k.frame for k in K.key_blocks]);return o
def petals(n=6,seed=71):
    rs=np.random.RandomState(seed);T=bvh(*[o for o in(ob(q,'MESH') for q in('后厢_底板','后厢_钢条0.40','后厢_钢条-0.40')) if o]);mt=D.materials.get('S16_petal') or plain('FX_瓣',(.86,.83,.76),.5);R=[]
    for i in range(n):
        s=rs.uniform(.85,1.15);cu=rs.uniform(.6,1.5);V=[];F=[]
        for a in range(9):
            for b in range(9):
                u=a/8;v=b/4-1;w=.020*math.sin(math.pi*min(1,u*.84+.10))**.65;V.append((v*w*s,(u-.5)*.044*s,s*cu*(.008*v*v+.016*(u-.35)**2+.0015*math.sin(5*v+3*u+i))))
                if a and b:c=a*9+b;F.append((c-10,c-9,c,c-1))
        x=rs.choice((-1,1))*rs.uniform(.405,.52);y=rs.uniform(.80,2.3) if i else .86;h=T.ray_cast(Vector((x,y,.95)),Vector((0,0,-1)));o=add('FX_花瓣',mesh('FX_花瓣',V,F,mt),loc=(x,y,(h[0].z if h[0] else .70)+.0015));o.rotation_euler=(rs.uniform(-.12,.12),rs.uniform(-.12,.12)+(math.pi if rs.rand()<.25 else 0),rs.uniform(0,6.28))
        if abs(o.rotation_euler[1])>1:o.location.z+=.012
        R.append(o)
    return R
def details(frames,skip=()):
    """render script"""
    J={'dust':dust,'mats':mats,'belt':belt,'dent':dent,'threads':lambda:threads(frames),'motes':lambda:motes(frames),'petals':petals};return {k:f() for k,f in J.items() if k not in skip}

import os
TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tex','cabin')
def _img(n):
    k='CFX_'+n;i=D.images.get(k)
    if not i:i=D.images.load(os.path.abspath(os.path.join(TEX,n+'.jpg')));i.name=k;i.colorspace_settings.name='Non-Color'
    return i
def _box(t,vec,n,size,rot=(0,0,0)):
    """render script"""
    m=t.n('Mapping');t.put(m.inputs[0],vec);m.inputs['Scale'].default_value=(1/size,)*3;m.inputs['Rotation'].default_value=rot;x=t.n('TexImage',image=_img(n),projection='BOX',projection_blend=.25);t.L(m.outputs[0],x.inputs[0]);return x.outputs[0]
def _flat(t,uv,n):
    x=t.n('TexImage',image=_img(n));t.L(uv,x.inputs[0]);return x.outputs[0]
def _mixc(t,f,a,b,mode='MIX'):
    m=t.n('Mix',data_type='RGBA',blend_type=mode);t.put(m.inputs[0],f);t.put(m.inputs[6],a);t.put(m.inputs[7],b);return m.outputs[2]
def _norm_scan(t,col,st):
    n=t.n('NormalMap');n.inputs['Strength'].default_value=st;t.L(col,n.inputs['Color']);return n.outputs[0]
def _bump(t,h,st,dist,base=None):
    b=t.n('Bump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=dist;t.put(b.inputs['Height'],h)
    if base is not None:t.L(base,b.inputs['Normal'])
    return b.outputs[0]
def _open(m):
    """render script"""
    nt=m.node_tree
    if nt.nodes.get('LOOK'):return None
    ps=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']
    if not ps:return None
    t=NT(nt);p=ps[0];tag=t.n('Value');tag.name='LOOK';g=lambda k:p.inputs[k].links[0].from_socket if p.inputs[k].is_linked else(tuple(p.inputs[k].default_value) if hasattr(p.inputs[k].default_value,'__len__') else p.inputs[k].default_value)
    return t,p,g
def _mats(*names):
    r=[]
    for m in D.materials:
        if m.users and m.node_tree and re.sub(r'\.\d{3}$','',m.name) in names:r.append(m)
    return r
def materials(wear=.6,dust=.5,prints=.6):
    done=[]
    def common(t):
        tc=t.n('TexCoord').outputs['Object'];ge=t.n('NewGeometry');sp=t.n('SeparateXYZ');t.L(ge.outputs['Normal'],sp.inputs[0]);ao=t.n('AmbientOcclusion',samples=3);ao.inputs['Distance'].default_value=.03;return tc,ge.outputs['Pointiness'],sp.outputs[2],t.m('SUBTRACT',1.,t.step(ao.outputs['AO'],.35,.85))
    def dusty(t,tc,up,k):
        return t.m('MULTIPLY',t.m('MULTIPLY',t.step(up,.35,.95),t.step(_box(t,tc,'dust',.55),.06,.42)),dust*k,clamp=True)

    for m in _mats('N_座椅皮','N_黑皮','N_方向盘皮'):
        o=_open(m)
        if not o:continue
        t,p,g=o;tc,pt,up,ao=common(t);seat='座椅' in m.name;whl='方向盘' in m.name;sz=.17 if whl else .26
        col=_box(t,tc,'leather_col',sz);rg=_box(t,tc,'leather_rough',sz);big=t.noise(tc,6.,4,.6);edge=t.step(pt,.505,.545)

        w=t.n('TexNoise');w.inputs['Scale'].default_value=14;t.L(tc,w.inputs['Vector']);ws=t.n('VectorMath',operation='MULTIPLY_ADD');t.L(w.outputs['Color'],ws.inputs[0]);ws.inputs[1].default_value=(.035,.035,.035);t.L(tc,ws.inputs[2]);mp=t.n('Mapping');t.L(ws.outputs[0],mp.inputs[0]);mp.inputs['Scale'].default_value=(24,58,40);vo=t.n('TexVoronoi',feature='DISTANCE_TO_EDGE');vo.inputs['Scale'].default_value=1;t.L(mp.outputs[0],vo.inputs['Vector']);crease=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.step(vo.outputs[0],.0,.10)),t.step(t.noise(tc,4.5,3),.55,.70))
        if not seat:crease=t.m('MULTIPLY',crease,.12)

        q=t.n('Mapping');t.L(ws.outputs[0],q.inputs[0]);q.inputs['Scale'].default_value=(15,95,95);nf=t.noise(q.outputs[0],1.,4,.55);fine=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.step(t.m('ABSOLUTE',t.m('SUBTRACT',nf,.5)),.0,.055)),t.step(t.noise(tc,5.5,3),.42,.62))
        polish=t.m('MULTIPLY',t.step(big,.48,.66),.8 if whl else .5);fg=t.m('MULTIPLY',_box(t,tc,'finger',.19,(.3,.2,.7)),prints)
        base=(.026,.022,.019,1) if not whl else(.020,.018,.017,1);c=_mixc(t,1.,base,t.xyz(*[t.m('ADD',.45,t.m('MULTIPLY',col,2.1))]*3),'MULTIPLY');c=_mixc(t,t.m('MULTIPLY',edge,.55),c,(.085,.070,.058,1));c=_mixc(t,t.m('ADD',t.m('MULTIPLY',crease,.16),t.m('MULTIPLY',fine,.12),clamp=True),c,(.055,.047,.040,1));c=_mixc(t,t.m('MULTIPLY',ao,.75),c,(.006,.005,.004,1));du=dusty(t,tc,up,.30);c=_mixc(t,du,c,(.20,.185,.165,1))
        r=t.m('ADD',.30,t.m('MULTIPLY',rg,.62));r=t.m('SUBTRACT',r,t.m('MULTIPLY',edge,.16));r=t.m('SUBTRACT',r,t.m('MULTIPLY',polish,.15));r=t.m('ADD',r,t.m('MULTIPLY',fg,.22));r=t.m('MINIMUM',t.m('MAXIMUM',t.m('ADD',r,t.m('MULTIPLY',du,.5)),.22),.95)
        n=_norm_scan(t,_box(t,tc,'leather_nor',sz),.75);n=_bump(t,t.m('MULTIPLY',crease,-1.),.24 if seat else .10,.0014,n);n=_bump(t,t.m('MULTIPLY',fine,-1.),.34 if seat else .14,.0008,n);n=_bump(t,t.noise(tc,11,3,.5),.35 if seat else .15,.006,n)
        t.L(c,p.inputs['Base Color']);t.L(r,p.inputs['Roughness']);t.L(n,p.inputs['Normal']);p.inputs['Specular IOR Level'].default_value=.42;done.append(m)

    for m in _mats('N_黑绒'):
        o=_open(m)
        if not o:continue
        t,p,g=o;tc,pt,up,ao=common(t);mp=t.n('Mapping');t.L(tc,mp.inputs[0]);mp.inputs['Scale'].default_value=(9,9,1.6);mp.inputs['Rotation'].default_value=(.0,.12,0);nap=t.step(t.noise(mp.outputs[0],1.,5,.62),.40,.64)
        fold=t.step(pt,.49,.53);v=_box(t,tc,'velvet_col',.42);c=_mixc(t,1.,(.012,.0105,.0115,1),t.xyz(*[t.m('MULTIPLY',t.m('ADD',.35,t.m('MULTIPLY',v,1.9)),t.m('ADD',.55,t.m('MULTIPLY',nap,1.1)))]*3),'MULTIPLY')
        ds=t.m('MULTIPLY',t.m('MULTIPLY',t.step(_box(t,tc,'dust',.38,(.4,0,.2)),.16,.50),t.m('ADD',.25,t.m('MULTIPLY',fold,.75))),dust*.55);fb=t.n('TexVoronoi',feature='F1');q=t.n('Mapping');t.L(tc,q.inputs[0]);q.inputs['Scale'].default_value=(95,95,22);q.inputs['Rotation'].default_value=(.5,.7,.3);t.L(q.outputs[0],fb.inputs['Vector']);fb.inputs['Scale'].default_value=1;lint=t.m('MULTIPLY',t.m('SUBTRACT',1.,t.step(fb.outputs['Distance'],.035,.055)),dust*.8)
        c=_mixc(t,t.m('MAXIMUM',ds,lint,clamp=True),c,(.17,.16,.15,1));c=_mixc(t,t.m('MULTIPLY',ao,.6),c,(.003,.003,.003,1));t.L(c,p.inputs['Base Color']);p.inputs['Roughness'].default_value=.95;p.inputs['Specular IOR Level'].default_value=.15
        t.put(p.inputs['Sheen Weight'],t.m('ADD',.18,t.m('MULTIPLY',nap,.55)));p.inputs['Sheen Roughness'].default_value=.32;p.inputs['Sheen Tint'].default_value=(.50,.46,.47,1);n=_norm_scan(t,_box(t,tc,'velvet_nor',.42),.9);n=_bump(t,nap,.45,.004,n);n=_bump(t,t.noise(tc,1700,2,.6),.35,.0006,n);t.L(n,p.inputs['Normal']);done.append(m)

    cr=ob('CASKET_ROOT')
    for m in _mats('S16_bronze','S16_bronze_lid','S16_gold'):
        o=_open(m)
        if not o:continue
        t,p,g=o;tc,pt,up,ao=common(t);gold='gold' in m.name;co=t.n('TexCoord');co.object=cr;s=t.n('SeparateXYZ');t.L(co.outputs['Object'],s.inputs[0])
        ang=t.m('ARCTAN2',s.outputs[0],t.m('SUBTRACT',s.outputs[2],.16));uv=lambda a,b:t.xyz(t.m('DIVIDE',s.outputs[1],a),t.m('DIVIDE',t.m('MULTIPLY',ang,.40),b),0.)
        br=_flat(t,uv(.62,.34),'brushed_rough');sc=t.step(_box(t,tc,'scratch',.80 if not gold else .35,(.2,.1,.5)),.10,.45);fg=t.step(_box(t,tc,'finger',.21,(.4,.3,.9)),.16,.62);zone=t.step(t.noise(tc,3.1,3,.5),.50,.63);hand=t.m('MULTIPLY',t.m('MULTIPLY',fg,zone),prints);edge=t.step(pt,.51,.56)
        c=g('Base Color');c=_mixc(t,.6,c,_mixc(t,1.,c,t.xyz(*[t.m('ADD',.45,t.m('MULTIPLY',br,1.18))]*3),'MULTIPLY'));c=_mixc(t,t.m('MULTIPLY',edge,.35),c,(.72,.52,.34,1) if not gold else(.86,.66,.38,1));c=_mixc(t,t.m('MULTIPLY',sc,.30),c,(.80,.62,.44,1));c=_mixc(t,t.m('MULTIPLY',hand,.22),c,(.10,.075,.055,1));c=_mixc(t,t.m('MULTIPLY',ao,.65),c,(.030,.020,.012,1));du=dusty(t,tc,up,.30);c=_mixc(t,du,c,(.30,.27,.23,1))
        r=t.m('ADD',g('Roughness'),t.m('MULTIPLY',t.m('SUBTRACT',br,.46),.42));r=t.m('ADD',r,t.m('MULTIPLY',hand,.20));r=t.m('ADD',r,t.m('MULTIPLY',ao,.25));r=t.m('MAXIMUM',t.m('MINIMUM',t.m('ADD',r,t.m('MULTIPLY',du,.5)),.8),.13)
        nl=p.inputs['Normal'].links;n0=nl[0].from_socket if nl else None;n=_bump(t,br,.16,.0006,n0);n=_bump(t,t.m('MULTIPLY',sc,-1.),.30,.0004,n);t.L(c,p.inputs['Base Color']);t.L(r,p.inputs['Roughness']);t.L(n,p.inputs['Normal'])
        if not gold:tg=t.n('Tangent',direction_type='RADIAL',axis='Y');t.L(tg.outputs[0],p.inputs['Tangent']);p.inputs['Anisotropic'].default_value=.55
        done.append(m)

    for m in _mats('N_软塑','N_黑塑料','N_黑塑料细','N_钢琴黑'):
        o=_open(m)
        if not o:continue
        t,p,g=o;tc,pt,up,ao=common(t);soft='软塑' in m.name;pia='钢琴' in m.name;edge=t.step(pt,.51,.56);pr=_box(t,tc,'plastic_rough',.40,(.3,0,.4));sc=t.step(_box(t,tc,'scratch',.24 if not pia else .10,(.2,.1,.5)),.12,.5);fg=t.m('MULTIPLY',t.step(_box(t,tc,'finger',.16,(.4,.3,.9)),.12,.6),prints);du=dusty(t,tc,up,.34 if not pia else .07)
        c=(.005,.005,.006,1) if pia else(.021,.020,.020,1);c=_mixc(t,t.m('MULTIPLY',edge,.0 if pia else .5),c,(.070,.066,.062,1));c=_mixc(t,t.m('MULTIPLY',sc,.0 if pia else .10),c,(.12,.115,.11,1));c=_mixc(t,t.m('MULTIPLY',ao,.7),c,(.005,.0045,.004,1));c=_mixc(t,t.m('MAXIMUM',du,t.m('MULTIPLY',t.m('MULTIPLY',ao,t.step(_box(t,tc,'dust',.2),.1,.5)),dust*(.35 if not pia else .15))),c,(.21,.195,.175,1))
        if pia:r=t.m('ADD',t.m('ADD',.075,t.m('MULTIPLY',fg,.07)),t.m('ADD',t.m('MULTIPLY',sc,.10),t.m('MULTIPLY',du,.7)))
        else:r=t.m('ADD',t.m('ADD',.36 if not soft else .46,t.m('MULTIPLY',t.m('SUBTRACT',pr,.2),.55)),t.m('SUBTRACT',t.m('ADD',t.m('MULTIPLY',fg,.12),t.m('MULTIPLY',du,.4)),t.m('MULTIPLY',edge,.14)))
        t.L(t.m('MINIMUM',t.m('MAXIMUM',r,.05),.95),p.inputs['Roughness']);t.L(c,p.inputs['Base Color'])
        if not pia:n=_norm_scan(t,_box(t,tc,'leather_nor',.13 if soft else .07),.55 if soft else .30);t.L(_bump(t,t.m('MULTIPLY',sc,-1.),.25,.0004,n),p.inputs['Normal'])
        else:t.L(_bump(t,t.m('MULTIPLY',sc,-1.),.10,.00012),p.inputs['Normal']);p.inputs['Coat Weight'].default_value=0
        done.append(m)
    for m in done:
        nt=m.node_tree;live=set();q=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' or n.name=='LOOK']
        while q:
            n=q.pop()
            if n.name in live:continue
            live.add(n.name);q+=[l.from_node for i in n.inputs for l in i.links]
        for n in list(nt.nodes):
            if n.name not in live:nt.nodes.remove(n)
    k=0
    if wear>0:
        import look
        us=set()
        for o in D.objects:
            if o.type=='MESH' and not o.hide_render:us|={m.name for m in o.data.materials if m}
        only=[n for n in us if n[:2] in('N_','H_') and not any(x in n for x in('玻璃','雾','指纹','浮灰','屏','雪','水','字','灯','镜','手机','圣卡','lamp','amber','tail','lens','glass','tint'))]
        k=look.wear(wear,only=only) if only else 0
    print('车厢材质',[m.name for m in done],'其余做旧',k);return done
