"""render script"""
import bpy,math,random
from mathutils import Vector,Matrix
D=bpy.data;PI=math.pi;FPS=30
ROW=(-11.5,-6.0,0.0,6.0,11.5)
def _F(s): return int(round(s*FPS))+1
def _link(o,c='HALL_KIT'):
    k=D.collections.get(c)
    if not k: k=D.collections.new(c);bpy.context.scene.collection.children.link(k)
    k.objects.link(o);return o
def _curves(idb):
    a=(idb.id_data if isinstance(idb,bpy.types.NodeSocket) else idb).animation_data
    return [f for l in a.action.layers for s in l.strips for b in s.channelbags for f in b.fcurves] if a and a.action else []
def _anim(idb,path,keys,n=1):
    """render script"""
    keys=sorted({k[0]:k for k in keys}.values(),key=lambda k:k[0])
    for f,v,_ in keys: setattr(idb,path,v);idb.keyframe_insert(path,frame=f)
    M={k[0]:k[2] for k in keys}
    for fc in _curves(idb):
        if fc.data_path==(idb.path_from_id(path) if isinstance(idb,bpy.types.NodeSocket) else path):
            for p in fc.keyframe_points: p.interpolation=M.get(int(round(p.co.x)),'LINEAR')

class _M:
    def __init__(s): s.V=[];s.F=[];s.I=[];s.S=[];s.U=[]
    def add(s,V,F,mi,smooth=True,uv=None):
        b=len(s.V);s.V+=[tuple(v) for v in V];s.F+=[tuple(b+i for i in f) for f in F];s.I+=[mi]*len(F);s.S+=[smooth]*len(F);s.U+=[uv[i] for f in F for i in f] if uv else [(0,0)]*sum(len(f) for f in F)
    def box(s,lo,hi,mi,bev=0):
        (a,b,c),(d,e,f)=lo,hi
        if not bev:
            s.add([(x,y,z) for x in(a,d) for y in(b,e) for z in(c,f)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mi,False);return
        import bmesh
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(((a+d)/2,(b+e)/2,(c+f)/2))@Matrix.Diagonal((d-a,e-b,f-c,1)));bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES',profile=.6);bm.verts.index_update();s.add([v.co for v in bm.verts],[[v.index for v in p.verts] for p in bm.faces],mi,False);bm.free()
    def tube(s,P,r,mi,n=8,cap=True,uv=None,closed=False):
        P=[Vector(p) for p in P];m=len(P);V=[];U=[];prev=None
        for i,p in enumerate(P):
            t=((P[(i+1)%m]-P[i-1]) if closed else (P[min(m-1,i+1)]-P[max(0,i-1)])).normalized()
            if prev is None: prev=Vector((0,0,1)) if abs(t.z)<.9 else Vector((1,0,0))
            a=(prev-t*prev.dot(t)).normalized();b=t.cross(a);prev=a;q=r[i] if isinstance(r,(list,tuple)) else r
            V+=[p+(a*math.cos(k*2*PI/n)+b*math.sin(k*2*PI/n))*q for k in range(n)];U+=[(i/(m-1) if m>1 else 0,uv or 0)]*n
        F=[(i*n+k,i*n+(k+1)%n,(i+1)%m*n+(k+1)%n,(i+1)%m*n+k) for i in range(m if closed else m-1) for k in range(n)]
        if cap and not closed: F+=[tuple(range(n-1,-1,-1)),tuple(range((m-1)*n,m*n))]
        s.add(V,F,mi,True,U)
    def lathe(s,prof,mi,c=(0,0,0),n=32,wob=None):
        V=[((r+(wob(k,z) if wob else 0))*math.cos(k*2*PI/n)+c[0],(r+(wob(k,z) if wob else 0))*math.sin(k*2*PI/n)+c[1],z+c[2]) for r,z in prof for k in range(n)]
        s.add(V,[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(prof)-1) for k in range(n)],mi)
    def obj(s,name,mats,loc=(0,0,0),parent=None):
        o=_link(D.objects.new(name,s.mesh(name,mats)));o.location=loc;o.parent=parent;return o
    def mesh(s,name,mats):
        me=D.meshes.new(name);me.from_pydata(s.V,[],s.F)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index',s.I);me.polygons.foreach_set('use_smooth',s.S);u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',[c for q in s.U for c in q]);me.update();return me
class _X:
    """render script"""
    def __init__(s,t,k): s.t=t;s.k=k
    def op(s,o,b=None,c=None):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=o
        for i,v in enumerate((s,b,c)):
            if v is None: continue
            if isinstance(v,_X): s.t.links.new(v.k,n.inputs[i])
            else: n.inputs[i].default_value=v
        return _X(s.t,n.outputs[0])
    def __add__(s,b): return s.op('ADD',b)
    __radd__=__add__
    def __mul__(s,b): return s.op('MULTIPLY',b)
    __rmul__=__mul__
    def __sub__(s,b): return s.op('SUBTRACT',b)
    def inv(s): return s.op('MULTIPLY_ADD',-1.0,1.0)
    def ss(s,a,b,c=0.,d=1.):
        n=s.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.t.links.new(s.k,n.inputs[0])
        if a>b: a,b,c,d=b,a,d,c
        for i,v in enumerate((a,b,c,d)): n.inputs[i+1].default_value=v
        return _X(s.t,n.outputs[0])
def _node(t,ty,**kw):
    n=t.nodes.new(ty)
    for k,v in kw.items(): setattr(n,k,v)
    return n
def _set(t,sock,v):
    if isinstance(v,_X): t.links.new(v.k,sock)
    elif isinstance(v,tuple) and len(v)==3: sock.default_value=(*v,1) if len(sock.default_value)==4 else v
    else: sock.default_value=v
def _noise(t,vec,scale,det=4,rough=.6,dist=0,stretch=None):
    if stretch:
        m=_node(t,'ShaderNodeMapping');t.links.new(vec.k,m.inputs[0]);m.inputs['Scale'].default_value=stretch;vec=_X(t,m.outputs[0])
    n=_node(t,'ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=dist;t.links.new(vec.k,n.inputs['Vector']);return _X(t,n.outputs[0])
def _mix(t,f,a,b):
    n=_node(t,'ShaderNodeMix',data_type='RGBA');_set(t,n.inputs[0],f);_set(t,n.inputs[6],a);_set(t,n.inputs[7],b);return _X(t,n.outputs[2])
def _new(name):
    m=D.materials.new(name);t=m.node_tree;t.nodes.clear();p=_node(t,'ShaderNodeBsdfPrincipled');o=_node(t,'ShaderNodeOutputMaterial');t.links.new(p.outputs[0],o.inputs[0]);return m,t,p,o
def _paint(name,col,rough=.42,chip=.5,dirt=.6,metal=False,grease=0.,edge=.0022,spec=.5):
    """render script"""
    n='HL_'+name+'_LOOK'
    if n in D.materials: return D.materials[n]
    m,t,p,_=_new(n);tc=_X(t,_node(t,'ShaderNodeTexCoord').outputs['Object']);g=_node(t,'ShaderNodeNewGeometry')
    big=_noise(t,tc,2.3,5,.62,.4);mid=_noise(t,tc,17,6,.7,.3);fine=_noise(t,tc,140,3,.6);scr=_noise(t,tc,34,2,.5,0,(1,.04,1));scr2=_noise(t,tc,41,2,.5,0,(1,1,.05))
    bv=_node(t,'ShaderNodeBevel');bv.samples=4;bv.inputs['Radius'].default_value=edge*2.2;d=_node(t,'ShaderNodeVectorMath',operation='DOT_PRODUCT');t.links.new(bv.outputs[0],d.inputs[0]);t.links.new(g.outputs['Normal'],d.inputs[1]);ed=_X(t,d.outputs['Value']).ss(.995,.90)
    sx=_node(t,'ShaderNodeSeparateXYZ');t.links.new(g.outputs['Position'],sx.inputs[0]);Z=_X(t,sx.outputs['Z']);nn=_node(t,'ShaderNodeSeparateXYZ');t.links.new(g.outputs['Normal'],nn.inputs[0]);up=_X(t,nn.outputs['Z']).ss(.45,.95)
    ch=(ed*(mid*1.1+.18)+(mid*.55+big*.45).ss(.60,.68)*.8+(scr.op('MAXIMUM',scr2)).ss(.70,.76)*.55)*chip;ch=ch.ss(.24,.34)
    rust=(mid*.6+fine*.4).ss(.42,.58);bare=_mix(t,rust,(.20,.19,.18),(.115,.042,.016))
    c=_mix(t,(big*.8+fine*.2).ss(.3,.7),tuple(x*.62 for x in col),tuple(min(1,x*1.08) for x in col))
    run=_noise(t,tc,20,4,.6,.2,(1,1,.07)).ss(.50,.72)*.55*dirt
    c=_mix(t,run,c,(.045,.032,.022));c=_mix(t,ch,c,bare)
    splash=Z.ss(.85,.08)*(mid*.8+.35)*dirt;dust=up*(big*.9+.15)*dirt*.75;c=_mix(t,(splash+dust).op('MINIMUM',.82),c,(.105,.092,.076))
    if grease: gr=((mid*.5+big*.5).ss(.36,.60)*grease);c=_mix(t,gr,c,(.010,.008,.006))
    _set(t,p.inputs['Base Color'],c)
    r=(mid-.5)*.34+rough+(splash+dust)*.32+ch*.12
    if grease: r=r+gr*(-.22)
    _set(t,p.inputs['Roughness'],r.op('MAXIMUM',.12).op('MINIMUM',.95));_set(t,p.inputs['Metallic'],((dust+splash).op('MINIMUM',1.).inv()*.95 if metal else ch*rust.inv()*.8));p.inputs['Specular IOR Level'].default_value=spec
    b=_node(t,'ShaderNodeBump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=.0012;_set(t,b.inputs['Height'],ch*-.8+fine*.16+big*1.2+mid*.2);t.links.new(bv.outputs[0],b.inputs['Normal']);t.links.new(b.outputs[0],p.inputs['Normal']);return m

def _tube_mat():
    n='HL_phosphor_LOOK'
    if n in D.materials: return D.materials[n]
    m,t,p,o=_new(n);oi=_node(t,'ShaderNodeObjectInfo');sc=_node(t,'ShaderNodeSeparateColor');t.links.new(oi.outputs['Color'],sc.inputs[0]);A,B,E=(_X(t,sc.outputs[i]) for i in range(3));warm=_X(t,oi.outputs['Alpha'])
    uv=_node(t,'ShaderNodeSeparateXYZ');t.links.new(_node(t,'ShaderNodeUVMap').outputs[0],uv.inputs[0]);u,k=_X(t,uv.outputs[0]),_X(t,uv.outputs[1])
    at=_node(t,'ShaderNodeAttribute',attribute_type='OBJECT',attribute_name='hl_tint');de=_node(t,'ShaderNodeAttribute',attribute_type='OBJECT',attribute_name='hl_dead');dead=k.op('COMPARE',_X(t,de.outputs['Fac']),.1)
    e=(u-.5).op('ABSOLUTE')*2
    lv=_mix(t,k.op('GREATER_THAN',2.5),A,B)*dead.inv();lv=lv*e.ss(.90,.985).op('MULTIPLY_ADD',-.72,1.)*((k*7.3).op('FRACT')*.16+.88)
    lp=_node(t,'ShaderNodeLightPath');vis=_X(t,lp.outputs['Is Camera Ray']).op('MAXIMUM',_X(t,lp.outputs['Is Transmission Ray']))
    col=_mix(t,warm,(.95,.90,1.0),(1.,1.,1.));cm=_node(t,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');cm.inputs[0].default_value=1;t.links.new(col.k,cm.inputs[6]);t.links.new(at.outputs['Color'],cm.inputs[7])
    e1=_node(t,'ShaderNodeEmission');t.links.new(cm.outputs[2],e1.inputs[0]);_set(t,e1.inputs[1],lv*vis*24)
    e2=_node(t,'ShaderNodeEmission');e2.inputs[0].default_value=(1,.30,.055,1);_set(t,e2.inputs[1],e.ss(.925,1.0)*E*vis*2.2)
    _set(t,p.inputs['Base Color'],_mix(t,e.ss(.93,.99),(.56,.56,.53),(.06,.055,.05)));p.inputs['Roughness'].default_value=.22
    a1=_node(t,'ShaderNodeAddShader');a2=_node(t,'ShaderNodeAddShader');t.links.new(p.outputs[0],a1.inputs[0]);t.links.new(e1.outputs[0],a1.inputs[1]);t.links.new(a1.outputs[0],a2.inputs[0]);t.links.new(e2.outputs[0],a2.inputs[1]);t.links.new(a2.outputs[0],o.inputs[0])
    m.cycles.emission_sampling='NONE';return m
def _chain(M,x,y,z0,z1,mi,dx=0,dy=0,sag=0):
    """render script"""
    n=max(2,int((z1-z0)/.027))
    for i in range(n):
        q=(i+.5)/n;c=Vector((x+dx*q,y+dy*q+sag*math.sin(q*PI),z0+(z1-z0)*q));a=(i%2)*PI/2+.3;ax=Vector((math.cos(a),math.sin(a),0));P=[c+ax*(.0055*math.copysign(min(1,abs(math.cos(w))*1.5),math.cos(w)))+Vector((0,0,.0165*math.sin(w))) for w in(j*2*PI/8 for j in range(8))];M.tube(P,.0014,mi,4,closed=True)
def _fixture_mesh(kind):
    n=f'HL_fixture{kind}'
    if n in D.meshes: return D.meshes[n]
    g=lambda a,b:D.materials.get(a) or _paint(b,(.6,.6,.57));M=_M();R=random.Random(kind)
    prof=[(-.170,.012),(-.168,.030),(-.125,.062),(-.082,.036),(-.080,.034),(-.045,.066),(0,.036),(.045,.066),(.080,.034),(.082,.036),(.125,.062),(.168,.030),(.170,.012)]
    th=.0012;V=[];ny=2
    for y in(-.62,.62): V+=[(x,y,z) for x,z in prof]
    m=len(prof);M.add(V,[(i,i+1,m+i+1,m+i) for i in range(m-1)],0,False);M.add([(x,y,z+th) for x,y,z in V],[(i+1,i,m+i,m+i+1) for i in range(m-1)],0,False)
    for y in(-.62,.62): M.box((-.17,y-.001,.012),(.17,y+.001,.088),0)
    M.box((-.062,-.56,.066),(.062,.56,.120),0,.004);M.box((-.030,-.36,.120),(.030,-.24,.146),3,.003)
    for k,x in enumerate((-.12,-.04,.04,.12)):
        zz=.014
        M.tube([(x,-.585+1.17*i/14,zz) for i in range(15)],.0128,1,12,uv=k+1)
        for s in(-1,1): M.tube([(x,s*.585,zz),(x,s*.598,zz)],.0131,2,12);M.box((x-.013,min(s*.598,s*.614),-.004),(x+.013,max(s*.598,s*.614),.045),3)
    for y in [-.6+1.2*i/9 for i in range(10)]:
        M.tube([(-.172,y,.030),(-.170,y,-.012),(-.158,y,-.024),(.158,y,-.024+R.uniform(-.003,.001)),(.170,y,-.012),(.172,y,.030)],.0016,2,5)
    for x in(-.16,-.055,.055,.16): M.tube([(x,-.612,-.022),(x,-.2,-.024+R.uniform(-.004,.001)),(x,.612,-.022)],.0014,2,5)
    for y in(-.45,.45):
        if kind==2 and y>0: _chain(M,.02,y,.12,.45,2);continue
        for s in(-1,1): _chain(M,s*.055,y,.115,.30,2,dx=-s*.055)
        _chain(M,0,y,.30,.90,2)
    c=[Vector((0,-.30,.146)),Vector((.03,-.31,.22)),Vector((.05,-.37,.34)),Vector((.012,-.44,.46)),Vector((-.010,-.452,.62)),Vector((.014,-.45,.78)),Vector((.0,-.46,.92))];M.tube(c,.0042,3,6)
    return M.mesh(n,[g('漆_白钢架','housing'),_tube_mat(),g('镀锌','zinc'),_paint('blackplastic',(.02,.02,.02),.5,.05)])
class Hall:
    def __init__(s,far_dark,seed,detail,side,spread):
        s.R=random.Random(seed);s.spread=math.radians(spread);s.far=far_dark;s.fx=[];s.lights=[];S=bpy.context.scene;img=D.images.get('LOOK_TUBES')
        if not img: raise RuntimeError('hall_lights_forklift needs the aged market.blend (image LOOK_TUBES)')
        px=list(img.pixels);wd=img.size[0];s.power=[]
        for i in range(5):
            o=D.objects[f'顶灯_{i}'];l=o.data;o.hide_render=True;s.power.append(l.energy/l.size_y*4*8)
        s.power=[s.power[2]*(1 if i==2 else side) for i in range(5)]
        for o in sorted((o for o in D.collections['灯_吊灯'].objects if o.name.startswith('工矿灯')),key=lambda o:(round(o.location.x,1),o.location.y)):
            x,y,z=o.location;r=round((x+12)/6);r=min(4,max(0,r));i=min(35,max(0,int((y+96-1.3*(r%2))//4)));c=[px[((r+5)*wd+i)*4+k] for k in range(3)];q=max(c)
            R=random.Random(f'{r}/{i}');c=[v/q for v in c] if q>.1 else [.80+R.uniform(-.06,.06),.95,.88+R.uniform(-.1,.1)]
            c[1]=max(c[1],.93*max(c[0],c[2]));m_=max(c);c=[v/m_ for v in c]
            if c[0]>.9 and c[2]>.8 and R.random()<.5: c=[1,.86,.80]
            if '暖' in o.name: c=[1,.72,.42]
            o['hl_tint']=c;o['hl_dead']=float(R.choice((0,0,0,1,4)));o.color=(0,0,0,1)
            if detail: o.data=_fixture_mesh(2 if '灭' in o.name and r in(1,2) else 1)
            o.visible_shadow=False
            s.fx.append(dict(o=o,row=r,y=y,on=q>.1,gain=q if q>.1 else .85,tint=c,dead='灭' in o.name,light=None,r=R))
        S.cycles.use_light_tree=True
        s.static()
    def _light(s,f):
        if f['light']: return f['light'].data
        n=f"HL_{f['row']}_{f['y']:.0f}";l=D.lights.new(n,'AREA');l.shape='RECTANGLE';l.size=.30;l.size_y=1.16;l.spread=s.spread;o=_link(D.objects.new(n,l));m=f['o'];o.location=m.location+Vector((0,0,-.03));o.rotation_euler=(0,0,m.rotation_euler.z);o.visible_camera=False;f['light']=o;f['full']=s.power[f['row']]*f['gain']*.94*(.12+.82*(s.spread/PI)**1.6);l.color=f['tint'];return l
    def _off(s,f):
        f['o'].animation_data_clear();f['o'].color=(0,0,0,1)
        if f['light']: l=f['light'].data;D.objects.remove(f['light']);D.lights.remove(l);f['light']=None
    def static(s,level=1.0):
        """render script"""
        for f in s.fx:
            s._off(f)
            if not f['on'] and f['y']>s.far: q=.011*level*f['r'].uniform(.5,1.5);f['o'].color=(q,q,0,.7)
            if f['on'] and f['y']>s.far and level>0: l=s._light(f);l.energy=f['full']*level;f['o'].color=(level,level,0,1)
    def _start(s,t0,R):
        """render script"""
        dl=R.uniform(.0,.28)+(R.uniform(.7,1.9) if R.random()<.16 else 0);ev=[]
        def ball(d):
            t=d+R.uniform(.35,.75);E=[(0,0)];n=R.choice((1,2,2,3))
            for _ in range(n): E+=[(t,R.uniform(.35,.8)),(t+R.choice((1,1,2,3))/FPS,0)];t+=R.uniform(.14,.42)
            E.append((t,.70));return E,t
        a,ta=ball(0);b,tb=ball(R.uniform(.04,.45));T=sorted({t for t,_ in a+b}|{0});g=lambda E,t:[v for u,v in E if u<=t+1e-6][-1]
        for t in T: A,B=g(a,t),g(b,t);ev.append((t+dl,A,B,.8 if t<max(ta,tb) else 0.,0.,'CONSTANT'))
        z=max(ta,tb);ev[-1]=(*ev[-1][:5],'LINEAR')
        for k in(1.5,4,9,18,40): q=1-math.exp(-k/11);ev.append((z+dl+k,.70+.30*q,.70+.30*q,0.,q,'LINEAR'))
        return [(t0+e[0],*e[1:]) for e in ev]
    def banks(s,keys,add=(),fill_middle=True):
        B=[]
        for k in keys:
            if isinstance(k,dict): B.append((*k['y'],sorted(k['keys'])))
            else: a,b,t,l=k;B.append((a,b,[(t,l)] if t<=0 else [(0,0),(t,l)]))
        extra=set()
        for r,y in add: extra.add(id(min((f for f in s.fx if f['row']==r),key=lambda f:abs(f['y']-y))))
        if fill_middle:
            for a,b,K in B:
                M=[f for f in s.fx if f['row']==2 and a<=f['y']<b]
                if M and max(l for _,l in K)>0 and not any(f['on'] or id(f) in extra for f in M): extra.add(id(min(M,key=lambda f:abs(f['y']-(a+b)/2))))
        for f in s.fx:
            s._off(f);K=next((K for a,b,K in B if a<=f['y']<b),None)
            if K is None or max(l for _,l in K)<=0: continue
            if not(f['on'] or id(f) in extra):
                q=.011*f['r'].uniform(.5,1.5);_anim(f['o'],'color',[(max(1,_F(t+(1.3 if t>0 else 0))),(q*v,q*v,0,.7),'LINEAR') for t,v in K]+[(_F(t+1.2),(q*K[i][1],)*2+(0,.7),'LINEAR') for i,(t,v) in enumerate(K[1:]) if t>.2]);continue
            l=s._light(f);R=f['r'];ev=[];lev=lambda t:s._lev(K,t)
            starts=[K[i][0] for i in range(1,len(K)) if K[i-1][1]<=0<K[i][1]];on0=K[0][1]>0
            base=[(0,1.,1.,0.,1.,'LINEAR')] if on0 else [(0,0.,0.,0.,0.,'CONSTANT')]
            if starts: base+=[(starts[0]-1/FPS,*base[0][1:5],'CONSTANT')]
            for i,t in enumerate(starts):
                e=s._start(t,R);nx=starts[i+1] if i+1<len(starts) else 1e9;base+=[x for x in e if x[0]<nx]
            for t,v in K:
                if t>0 and t not in starts:
                    q=[x for x in base if x[0]<=t];n=[x for x in base if x[0]>t];p=q[-1]
                    if n and p[5]=='LINEAR': w=(t-p[0])/(n[0][0]-p[0]);p=tuple(p[i]+(n[0][i]-p[i])*w for i in range(5))+('LINEAR',)
                    base=sorted(base+[(t,*p[1:])],key=lambda x:x[0])
            C=[];E=[];T=[]
            for t,a,b,e,w,ip in base:
                v=lev(t);dead=f['o']['hl_dead'];wa,wb=(.25,.5) if dead in(1.,2.) else((.5,.25) if dead in(3.,4.) else(.5,.5));fr=max(1,_F(t));C.append((fr,(a*v,b*v,e,w),ip));E.append((fr,f['full']*v*(a*wa+b*wb),ip));T.append((fr,[f['tint'][i]*((.95,.90,1.0)[i]*(1-w)+w) for i in range(3)],ip))
            _anim(f['o'],'color',C);_anim(l,'energy',E);_anim(l,'color',T)
        s.B=B;return s
    def sounds(s):
        """render script"""
        out=[]
        for f in s.fx:
            k=_curves(f['o'])
            if not f['light'] or not k: continue
            E={int(p.co.x):p.co.y for c in k if c.array_index==2 for p in c.keyframe_points};A=sorted({(int(p.co.x),p.co.y) for c in k if c.array_index in(0,1) for p in c.keyframe_points});x,y=ROW[f['row']],round(f['y'],1);on=False
            for fr in sorted(E):
                if E[fr]>.5 and not on: out.append((round((fr-1)/FPS,2),x,y,'relay'));on=True
                elif E[fr]<=.5 and on: out.append((round((fr-1)/FPS,2),x,y,'hum'));on=False
            out+=[(round((fr-1)/FPS,2),x,y,'tink') for fr,v in A if v>0 and E.get(fr,0)>.5]
        return sorted(set(out))
    @staticmethod
    def _lev(K,t):
        p=K[0]
        for k in K:
            if k[0]>t: return p[1]+(k[1]-p[1])*(t-p[0])/(k[0]-p[0]) if p[1]>0 and k[1]>0 else p[1]
            p=k
        return p[1]
    def fill(s,keys,signs=.5):
        """render script"""
        A=lambda b:[(_F(t),b*v,'LINEAR') for t,v in keys]
        for l in list(D.lights):
            if l.name.startswith('S16_BULB') or l.name in('鱼台暖灯','灵车右暖灯'): _anim(l,'energy',A(l.energy))
        for n in D.worlds['夜'].node_tree.nodes:
            if n.type=='BACKGROUND' and not n.inputs['Strength'].is_linked: _anim(n.inputs['Strength'],'default_value',A(n.inputs['Strength'].default_value))
        for nm in('灯管_暖白','灯箱','办公室窗亮','壁灯亮','远窗','红字显示','S16_HAZE','S16_BREATH'):
            m=D.materials.get(nm);e=next((n for n in m.node_tree.nodes if n.type=='EMISSION'),None) if m and m.node_tree else None
            if not e: continue
            t=m.node_tree;k=e.inputs['Strength'];f=t.nodes.new('ShaderNodeMath');f.operation='MULTIPLY'
            if k.is_linked: t.links.new(k.links[0].from_socket,f.inputs[0])
            else: f.inputs[0].default_value=k.default_value
            t.links.new(f.outputs[0],k);_anim(f.inputs[1],'default_value',A(signs if nm in('灯箱','办公室窗亮','远窗') else 1.))
            if nm in('灯箱','办公室窗亮','S16_HAZE'):
                g=_node(t,'ShaderNodeSeparateXYZ');t.links.new(_node(t,'ShaderNodeNewGeometry').outputs['Position'],g.inputs[0]);f2=t.nodes.new('ShaderNodeMath');f2.operation='MULTIPLY';t.links.new(f.outputs[0],f2.inputs[0]);t.links.new(_X(t,g.outputs['Y']).ss(s.far-22,s.far+14).k,f2.inputs[1]);t.links.new(f2.outputs[0],k)
        return s
    def mist(s,density=.003,y=(-34,34),x=(-8,8),top=6.6):
        """render script"""
        m=D.materials.new('HL_mist_LOOK');t=m.node_tree;t.nodes.clear();v=_node(t,'ShaderNodeVolumeScatter');v.inputs['Density'].default_value=density;v.inputs['Color'].default_value=(.94,.97,1,1);v.inputs['Anisotropy'].default_value=.35;t.links.new(v.outputs[0],_node(t,'ShaderNodeOutputMaterial').inputs['Volume'])
        M=_M();M.box((x[0],y[0],.02),(x[1],y[1],top),0);o=M.obj('HL_mist_haze',[m]);o.visible_shadow=False;return o
def hall_night(far_dark=-30,seed=17,detail=True,side=.36,spread=140):
    """render script"""
    return Hall(far_dark,seed,detail,side,spread)
def clutter(y0=-30,y1=46,seed=5):
    """render script"""
    R=random.Random(seed);M=_M();Y0=math.ceil(y0/6)*6;Y1=math.floor(y1/6)*6
    for x in(-6.22,.22,6.22):
        M.tube([(x,y,6.735+R.uniform(-.006,.006)) for y in range(Y0,Y1+1,3)],.0135,0,8)
        for y in range(Y0+2,Y1,4): M.box((x-.055,y-.055,6.70),(x+.055,y+.055,6.755),0,.004)
    for x,n in((-3.35,4),(3.1,3),(-8.7,2)):
        for c in range(n):
            P=[];dx=R.uniform(-.05,.05)
            for y in range(Y0,Y1,6):
                sag=R.uniform(.05,.16)+(R.uniform(.2,.42) if R.random()<.14 else 0)
                for k in range(8): q=k/8;P.append((x+dx+R.uniform(-.004,.004)+.05*math.sin(q*PI)*R.uniform(-1,1),y+6*q,6.78-sag*4*q*(1-q)))
            M.tube(P,R.choice((.005,.0065,.009)),1 if c else 2,6)
    for x,y,l in((-3.3,12.1,1.2),(3.1,18.0,.8),(-3.4,24.0,1.6),(3.2,6.0,.6),(-3.3,-6.0,1.0)):
        a=R.uniform(0,6);M.tube([(x+.05*math.sin(q*3+a)*q,y+.06*math.sin(q*2.2)*q,6.76-l*q) for q in(0,.15,.3,.45,.6,.75,.9,1)],.0045,1,6)
    return M.obj('HL_clutter',[D.materials.get('镀锌') or _paint('zinc',(.5,.5,.5),metal=True),_paint('cable',(.018,.017,.016),.55,.03,.8),_paint('cable2',(.35,.075,.018),.55,.03,.9)])

_FM={'lambert40':'body','lambert62':'body','lambert39':'body','lambert8':'rim','lambert4':'tyre','lambert10':'frame','lambert14':'mast','lambert47':'mast','lambert48':'mast','lambert32':'mast','lambert49':None,'lambert46':None,'lambert45':None,'lambert72':'chain','lambert18':'sheave','lambert21':'sheave','lambert17':'steel','lambert66':'steel','lambert67':'steel','lambert1':'steel','lambert51':'steel','lambert74':'seat','lambert34':'plastic','lambert25':'lens','lambert56':'lens','lambert63':'red','lambert64':'lens'}
def _fmat(k):
    return dict(body=lambda:_paint('fk_body',(.46,.105,.012),.44,1.0,1.15),frame=lambda:_paint('fk_frame',(.050,.050,.052),.46,.66,.75),mast=lambda:_paint('fk_mast',(.030,.030,.031),.44,.80,.6,grease=.45),chain=lambda:_paint('fk_chain',(.16,.14,.12),.34,.5,.25,True,.85),sheave=lambda:_paint('fk_sheave',(.30,.27,.22),.36,.5,.3,True,.6),steel=lambda:_paint('fk_steel',(.27,.26,.25),.38,.6,.6,True,.2),rim=lambda:_paint('fk_rim',(.33,.31,.25),.5,.7,1.),tyre=lambda:_paint('fk_tyre',(.020,.019,.018),.82,.02,1.1,spec=.3),seat=lambda:_paint('fk_seat',(.022,.020,.019),.48,.12,.6),plastic=lambda:_paint('fk_plastic',(.026,.026,.028),.52,.15,.7),lens=lambda:_paint('fk_lens',(.17,.17,.155),.10,.02,.9),red=lambda:_paint('fk_red',(.30,.012,.008),.2,.02,.6))[k]()
def _fork_mat():
    """render script"""
    n='HL_fork_LOOK'
    if n in D.materials: return D.materials[n]
    m,t,p,_=_new(n);tc=_X(t,_node(t,'ShaderNodeTexCoord').outputs['Object']);x=_node(t,'ShaderNodeSeparateXYZ');t.links.new(tc.k,x.inputs[0]);Y,Z=_X(t,x.outputs[1]),_X(t,x.outputs[2])
    big=_noise(t,tc,7,6,.68,.5);sc=_noise(t,tc,420,3,.7,.3,(1,.035,.3));sc2=_noise(t,tc,38,6,.7,1.2,(1,.22,.4));fine=_noise(t,tc,230,3,.6)
    paint=(Z*2.1+big*.9).ss(.72,.98);rub=((sc*.35+sc2*.65).ss(.40,.66))*Z.ss(.16,.03,.25,1.);c=_mix(t,big.ss(.35,.62),(.040,.020,.012),(.026,.023,.022));c=_mix(t,rub,c,(.20,.19,.18));c=_mix(t,paint,c,(.022,.022,.023));_set(t,p.inputs['Base Color'],c)
    _set(t,p.inputs['Metallic'],(paint.inv()*(rub*.45+.55)));_set(t,p.inputs['Roughness'],(rub*-.30+big*.25+.52)*paint.inv()+paint*.45)
    b=_node(t,'ShaderNodeBump');b.inputs['Strength'].default_value=.5;b.inputs['Distance'].default_value=.0009;_set(t,b.inputs['Height'],sc*.18+big*1.+fine*.25+sc2*.3);bv=_node(t,'ShaderNodeBevel');bv.samples=4;bv.inputs['Radius'].default_value=.004;t.links.new(bv.outputs[0],b.inputs['Normal']);t.links.new(b.outputs[0],p.inputs['Normal']);return m
def _fork(M,x,mi,w=.109):
    """render script"""
    T=.038;H=.76;Yb=-.677;L=1.07;Ro=.075;cy,cz=Yb+T-Ro,.002+Ro;out=[(Yb+T,H),(Yb+T,.30)];inn=[(Yb,H),(Yb,.30)]
    for k in range(9): a=k*PI/16;out.append((cy+Ro*math.cos(a),cz-Ro*math.sin(a)));inn.append((cy+(Ro-T)*math.cos(a),cz-(Ro-T)*math.sin(a)))
    n=10
    for i in range(1,n+1): q=i/n;y=cy-(L-.10)*q;th=T-(T-.011)*max(0,(q-.35)/.65);out.append((y,.002));inn.append((y,.002+th))
    N=len(out);V=[];
    for s in(-1,1):
        for P in(out,inn):
            for i,(y,z) in enumerate(P): q=max(0,(i-(N-3))/2);V.append((x+s*w/2*(1-.42*q*q),y,z))
    F=[]
    for i in range(N-1): a,b,c,d=i,N+i,2*N+i,3*N+i;F+=[(a,a+1,b+1,b),(d,d+1,c+1,c),(a,c,c+1,a+1),(b,b+1,d+1,d)]
    F+=[(0,N,3*N,2*N),(N-1,3*N-1,4*N-1,2*N-1)];M.add(V,F,mi,False)
    for z in(.70,.20): M.box((x-.045,Yb+T-.002,z),(x+.045,Yb+T+.030,z+.032),mi,.003)
    M.tube([(x,Yb+.012,.76),(x,Yb+.012,.792)],.011,mi,10);M.tube([(x-.022,Yb+.012,.790),(x+.022,Yb+.012,.790)],.006,mi,8)
def _leafchain(M,P,mi,w=.024,pitch=.01905):
    """render script"""
    P=[Vector(p) for p in P];pts=[P[0]];acc=0;pos=P[0].copy()
    for a,b in zip(P,P[1:]):
        L=(b-a).length;u=(b-a)/L;d=pitch-acc
        while d<=L: pts.append(a+u*d);d+=pitch
        acc=L-(d-pitch)
    h=.0088;t=.0026;out=[(-.5,1),(-.18,.72),(.18,.72),(.5,1)]
    for i in range(len(pts)-1):
        a,b=pts[i],pts[i+1];u=(b-a).normalized();n=Vector((0,-u.z,u.y));c=(a+b)/2;l=(b-a).length;prof=[]
        for k in range(5): g=PI/2-k*PI/4;prof.append((l/2+h*math.cos(g)*.95,h*math.sin(g)))
        prof.append((0,-h*.74))
        for k in range(5): g=-PI/2-k*PI/4;prof.append((-l/2+h*math.cos(g)*.95,h*math.sin(g)))
        prof.append((0,h*.74));m=len(prof)
        for x in((-.0105,-.0035,.0035,.0105) if i%2 else(-.0070,0,.0070)):
            V=[c+Vector((x+s_*t/2,0,0))+u*q+n*r for s_ in(-1,1) for q,r in prof];M.add(V,[tuple(range(m-1,-1,-1)),tuple(range(m,2*m))]+[(k,(k+1)%m,m+(k+1)%m,m+k) for k in range(m)],mi,False)
        M.tube([a-Vector((w/2+.001,0,0)),a+Vector((w/2+.001,0,0))],.0034,mi,7)
def _soft(P,n=6):
    """render script"""
    P=[Vector(p) for p in P];Q=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]];o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for k in range(n): u=k/n;o.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u*u*u))
    return o+[P[-1]]
class Forklift:
    def __init__(s,o): s.o=o
    def beacon(s,stop_frame=None,start=1,rpm=105,watts=360,coast=2.5,sag=6.0,at=(.0,1.337,2.273)):
        """render script"""
        S=bpy.context.scene;end=S.frame_end;root=_link(D.objects.new('HL_beacon',None));root.parent=s.o;root.location=at
        am=D.materials.get('HL_amber_LOOK')
        if not am:
            am,t,p,o=_new('HL_amber_LOOK');p.inputs['Base Color'].default_value=(1,.33,.012,1);p.inputs['Roughness'].default_value=.12;p.inputs['Transmission Weight'].default_value=1;p.inputs['IOR'].default_value=1.58
            tc=_X(t,_node(t,'ShaderNodeTexCoord').outputs['Object']);_set(t,p.inputs['Roughness'],_noise(t,tc,45,5,.7).ss(.45,.75,.07,.38));tr=_node(t,'ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(1,.36,.03,1);mx=_node(t,'ShaderNodeMixShader');lp=_node(t,'ShaderNodeLightPath');t.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);t.links.new(p.outputs[0],mx.inputs[1]);t.links.new(tr.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],o.inputs[0])
        M=_M();M.lathe([(0,.0),(.066,.0),(.068,.004),(.068,.020),(.062,.026),(.060,.030),(0,.030)],0,n=48);M.lathe([(.064,.022),(.066,.027),(.062,.033)],1,n=48)
        for k in range(3): a=k*2*PI/3+.4;M.tube([(.058*math.cos(a),.058*math.sin(a),.02),(.058*math.cos(a),.058*math.sin(a),.034)],.004,0,6)
        M.obj('HL_beacon_base',[_paint('fk_plastic',(.026,.026,.028),.52,.15,.7),_paint('gasket',(.012,.012,.012),.8,0)],parent=root)
        M=_M();rib=lambda k,z:.0011*(1 if k%2 else -1) if .036<z<.125 else 0
        OP=[(.058,.030),(.0585,.036),(.0575,.060),(.0565,.090),(.054,.118),(.047,.134),(.032,.144),(.012,.148),(.0005,.148)];M.lathe(OP,0,n=96,wob=rib);M.lathe([(max(.0004,r-.0028),z-.0022) for r,z in OP][::-1],0,n=96);dome=M.obj('HL_beacon_dome',[am],parent=root)
        rot=_link(D.objects.new('HL_beacon_rotor',None));rot.parent=root
        M=_M();n=20;V=[];m=8
        for i in range(m+1):
            q=i/m;rr=.036*q;x0=-.026+.030*q*q
            V+=[(x0,rr*math.cos(k*2*PI/n),.078+rr*math.sin(k*2*PI/n)*.95) for k in range(n)]
        M.add(V,[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(m) for k in range(n)],0);M.tube([(-.012,0,.030),(-.012,0,.046)],.022,1,20);M.box((-.030,-.006,.040),(-.022,.006,.074),1);mi=D.materials.get('HL_mirror_LOOK')
        if not mi: mi,t,p,_=_new('HL_mirror_LOOK');p.inputs['Base Color'].default_value=(.82,.80,.76,1);p.inputs['Metallic'].default_value=1;p.inputs['Roughness'].default_value=.14
        M.obj('HL_beacon_mirror',[mi,_paint('blackplastic',(.02,.02,.02),.5,.05)],parent=rot)
        bm_,t,p,o=_new('HL_beaconbulb_LOOK');p.inputs['Base Color'].default_value=(.6,.5,.35,1);p.inputs['Emission Color'].default_value=(1,.62,.27,1);bm_.cycles.emission_sampling='NONE';M=_M();M.lathe([(.0005,.066),(.0045,.068),(.006,.076),(.0048,.084),(.0005,.088)],0,n=14);M.tube([(0,0,.032),(0,0,.067)],.005,1,10);bulb=M.obj('HL_beacon_bulb',[bm_,_paint('fk_steel',(.27,.26,.25),.38,.6,.6,True,.2)],parent=root)
        l=D.lights.new('HL_beacon','SPOT');l.spot_size=math.radians(58);l.spot_blend=1;l.shadow_soft_size=.02;l.color=(1,.40,.045);lo=_link(D.objects.new('HL_beacon_beam',l));lo.parent=rot;lo.location=(.064,0,.078);lo.rotation_euler=Vector((1,0,-.10)).to_track_quat('-Z','Y').to_euler();lo.scale=(1,1,1)
        g=D.lights.new('HL_beacon_glow','POINT');g.shadow_soft_size=.05;g.color=(1,.38,.03);go=_link(D.objects.new('HL_beacon_glow',g));go.parent=root;go.location=(0,0,.20)
        dome.visible_shadow=False;f1=stop_frame or end+60;w=rpm*2*PI/60/FPS;a=.7;K=[(start,a,'LINEAR')]
        n=int(min(sag*FPS,f1-start)) if stop_frame else 0;f0=f1-n;tau=coast*FPS/3.2;q=lambda x:1-.66*(x*x*(3-2*x))
        if f0>start: a+=w*(f0-start);K.append((f0,a,'LINEAR'))
        for f in range(f0+1,f1+1): a+=w*q((f-f0-.5)/n);K.append((f,a,'LINEAR'))
        if n: w*=q(1.)
        if stop_frame:
            A=a
            for k in range(3,int(coast*FPS)+1,3): K.append((f1+k,A+w*tau*(1-math.exp(-k/tau)),'LINEAR'))
        rot.rotation_mode='XYZ'
        for f,v,_ in K: rot.rotation_euler=(0,0,v);rot.keyframe_insert('rotation_euler',frame=f)
        for fc in _curves(rot):
            for q in fc.keyframe_points: q.interpolation='LINEAR'
        L=[(start,1.,'LINEAR'),(max(start+1,f0),1.,'LINEAR'),(f1,.42 if n else 1.,'LINEAR')]+([(f1+2,.24 if n else .55,'LINEAR'),(f1+5,.08,'LINEAR'),(f1+9,.02,'LINEAR'),(f1+15,0.,'LINEAR')] if stop_frame else [])
        _anim(l,'energy',[(f,watts*v,i) for f,v,i in L]);_anim(g,'energy',[(f,2.2*v,i) for f,v,i in L]);_anim(p.inputs['Emission Strength'],'default_value',[(f,60*v,i) for f,v,i in L]);s.beam=lo;s.rotor=rot;s.root=root;return s
def forklift(name='叉车0',move=(0,0),turn=0.):
    """render script"""
    o=D.objects[name];o.location.x+=move[0];o.location.y+=move[1];o.rotation_euler.z+=turn;me=o.data=o.data.copy();import bmesh
    names=[m.name.split('.')[0] if m else '' for m in me.materials];kill={i for i,n in enumerate(names) if n in _FM and _FM[n] is None}
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in kill],context='FACES');bm.to_mesh(me);bm.free()
    for i,n in enumerate(names): me.materials[i]=_fmat(_FM.get(n) or 'plastic')
    M=_M();_fork(M,-.317,0);_fork(M,.327,0);f=M.obj('HL_forks',[_fork_mat()],parent=o)
    M=_M()
    for sx in(-1,1):
        x=sx*.327;c=Vector((x,-.509,2.190));r=.090;P=[(x-sx*.03,-.300,.52),(x-sx*.02,-.330,.70),(x,-.400,1.0),(x,-.416,1.5),(x,-.419,2.0)]+[(x,c.y+r*math.cos(a),c.z+r*math.sin(a)) for a in(k*PI/10 for k in range(0,11))]+[(x,-.600,1.9),(x+sx*.004,-.604,1.5),(x+sx*.010,-.600,1.2),(x+sx*.004,-.585,.98),(x-sx*.02,-.575,.90)]
        for d in(0,): M.tube([(p[0]+d,p[1],p[2]) for p in P],.0082,0,10)
        for a,b in((P[0],P[1]),(P[-1],P[-2])): a,b=Vector(a),Vector(b);u=(b-a).normalized();M.tube([a-u*.012,a+u*.045],.0108,1,12);M.tube([a-u*.030,a-u*.012],.0130,1,6)
    for x in(-.170,.170):
        c=Vector((x,-.425,2.02));r=.046;_leafchain(M,[(x,-.471,.985),(x,-.471,2.02)]+[(x,c.y-r*math.cos(a),c.z+r*math.sin(a)) for a in(k*PI/10 for k in range(1,10))]+[(x,-.379,2.02),(x,-.379,1.05)],2)
        M.tube([(x-.020,c.y,c.z),(x-.014,c.y,c.z)],.050,3,28);M.tube([(x-.014,c.y,c.z),(x+.014,c.y,c.z)],.036,3,28);M.tube([(x+.014,c.y,c.z),(x+.020,c.y,c.z)],.050,3,28);M.tube([(x-.034,c.y,c.z),(x+.034,c.y,c.z)],.012,1,14)
        M.tube([(x,-.471,.985),(x,-.471,.955)],.0125,1,6);M.tube([(x,-.471,.955),(x,-.471,.850)],.0075,1,10);M.tube([(x,-.471,.905),(x,-.471,.892)],.0125,1,6);M.tube([(x,-.471,.892),(x,-.471,.880)],.0125,1,6);M.box((x-.032,-.625,.858),(x+.032,-.450,.880),4,.002)
    for i,x in enumerate((.040,.066)):
        M.tube(_soft([(x,-.40,1.98),(x+.001,-.452,1.96),(x+.002,-.474,1.88),(x+.004+.004*i,-.480,1.60),(x-.006+.012*i,-.486,1.32),(x-.010+.016*i,-.505,1.10),(x-.004+.010*i,-.545,.93),(x,-.610,.875)]),.0075,0,10);M.tube([(x,-.592,.886),(x,-.620,.868)],.0105,1,6);M.box((x-.012,-.415,1.965),(x+.012,-.392,1.995),1,.002)
    M.box((-.20,-.405,1.955),(.20,-.385,1.99),4,.003)
    h=M.obj('HL_hoses',[_paint('fk_hose',(.030,.029,.028),.50,.02,.8,grease=.25),_paint('fk_zinc',(.40,.36,.27),.34,.4,.4,True,.3),_paint('fk_leafchain',(.30,.27,.23),.33,.5,.3,True,.55),_paint('fk_sheave',(.30,.27,.22),.36,.5,.3,True,.6),_fmat('mast')],parent=o)
    k=Forklift(o);k.forks=f;k.hoses=h;return k
