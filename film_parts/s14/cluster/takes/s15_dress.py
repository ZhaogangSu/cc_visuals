"""render script"""
import bpy,math,random
from mathutils import Vector,Euler,Quaternion,noise
D=bpy.data;V=Vector;rad=math.radians
def _scn():return bpy.context.scene
def _col():
    c=D.collections.get('街景特效')
    if not c:c=D.collections.new('街景特效');_scn().collection.children.link(c)
    return c
def _ease(t):t=max(0.,min(1.,t));return t*t*(3-2*t)

class S:
    def __init__(s,g,o):s.g=g;s.o=o
    def _vec(s):return s.o.type in('VECTOR','RGBA')
    def _b(a,b,op,r=False):
        if r:a,b=b,a
        g=(a if isinstance(a,S) else b).g;vec=any((isinstance(x,S) and x._vec()) or isinstance(x,(tuple,Vector)) for x in(a,b))
        return g.vm(op,a,b) if vec else g.m(op,a,b)
    def __add__(a,b):return a._b(b,'ADD')
    def __radd__(a,b):return a._b(b,'ADD',1)
    def __sub__(a,b):return a._b(b,'SUBTRACT')
    def __rsub__(a,b):return a._b(b,'SUBTRACT',1)
    def __mul__(a,b):return a._b(b,'MULTIPLY')
    def __rmul__(a,b):return a._b(b,'MULTIPLY',1)
    def __truediv__(a,b):return a._b(b,'DIVIDE')
    def __rtruediv__(a,b):return a._b(b,'DIVIDE',1)
class G:
    """render script"""
    def __init__(s,t):s.t=t;s.x=0
    def put(s,sock,v):
        if isinstance(v,S):s.t.links.new(v.o,sock)
        elif sock.type in('VECTOR','RGBA','ROTATION') and not hasattr(v,'__len__'):sock.default_value=(v,)*len(sock.default_value)
        else:sock.default_value=v
    def __call__(s,kind,ins=None,out=0,**kw):
        n=s.t.nodes.new(kind);s.x+=1;n.location=(s.x%40*170,-(s.x//40)*300)
        for k,v in kw.items():setattr(n,k,v)
        for k,v in(ins or{}).items():
            if v is None:continue
            s.put(n.inputs[k] if isinstance(k,int) else next(i for i in n.inputs if i.name==k and i.enabled),v)
        if not len(n.outputs):return n
        n_out=n.outputs[out] if isinstance(out,int) else next(o for o in n.outputs if o.name in(out,'Factor' if out=='Fac' else out) and o.enabled);r=S(s,n_out);r.n=n;return r
    def m(s,op,a,b=0.,c=None):return s('ShaderNodeMath',{0:a,1:b,**({2:c} if c is not None else{})},operation=op)
    def vm(s,op,a,b=(0,0,0)):
        n=s.t.nodes.new('ShaderNodeVectorMath');n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,S) or hasattr(v,'__len__'):s.put(n.inputs[i],v)
            else:n.inputs[i].default_value=(v,)*3
        return S(s,n.outputs[1] if op in('LENGTH','DISTANCE','DOT_PRODUCT') else n.outputs[0])
    def xyz(s,x=0.,y=0.,z=0.):return s('ShaderNodeCombineXYZ',{0:x,1:y,2:z})
    def sep(s,v):
        a=s('ShaderNodeSeparateXYZ',{0:v});return[S(s,o) for o in a.n.outputs]
    def attr(s,name,kind='FLOAT'):return s('GeometryNodeInputNamedAttribute',{'Name':name},'Attribute',data_type=kind)
    def cmp(s,op,a,b):
        if s.t.bl_idname=='ShaderNodeTree':return s.m(op,a,b)
        return s('FunctionNodeCompare',{0:a,1:b},data_type='FLOAT',operation=op)
    def ramp(s,x,a,b,c=0.,d=1.,smooth=True):return s('ShaderNodeMapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
    def store(s,geo,name,v,kind='FLOAT',dom='POINT'):return s('GeometryNodeStoreNamedAttribute',{'Geometry':geo,'Name':name,'Value':v},data_type=kind,domain=dom)
    def join(s,*gs):
        n=s.t.nodes.new('GeometryNodeJoinGeometry')
        for q in gs:s.t.links.new(q.o,n.inputs[0])
        return S(s,n.outputs[0])
def _tree(name,floats=()):
    t=D.node_groups.new(name,'GeometryNodeTree');t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    for f in floats:t.interface.new_socket(f,in_out='INPUT',socket_type='NodeSocketFloat')
    g=G(t);i=t.nodes.new('NodeGroupInput');o=t.nodes.new('NodeGroupOutput');g.i={s.name:S(g,s) for s in i.outputs if s.name};g.out=lambda v:t.links.new(v.o,o.inputs[0]);return g
def _points(name,P,kinds):
    """render script"""
    me=D.meshes.new(name);me.vertices.add(len(P))
    for k,ty in kinds.items():
        a=me.attributes.new(k,ty,'POINT')
        if ty=='FLOAT_VECTOR':a.data.foreach_set('vector',[c for p in P for c in p[k]])
        else:a.data.foreach_set('value',[p[k] for p in P])
    o=D.objects.new(name,me);_col().objects.link(o);return o
def _mod(o,g,clock,frames,**vals):
    m=o.modifiers.new('动','NODES');m.node_group=g.t;ids={i.name:i.identifier for i in g.t.interface.items_tree if i.in_out=='INPUT'};sk=lambda n:getattr(m.properties.inputs,ids[n])
    for k,v in vals.items():sk(k).value=v
    if 'sec' in ids:
        for f in(range(-1,frames+3) if clock else(0,frames+2)):
            sk('sec').value=float(clock(f) if clock else f/30);sk('sec').keyframe_insert('value',frame=f)
            if 'rate' in ids:sk('rate').value=float((clock(f+.5)-clock(f-.5))*30) if clock else 1.;sk('rate').keyframe_insert('value',frame=f)
        _lin(o)
    return m
def _curves(o):
    ad=getattr(o,'animation_data',None);return[fc for l in ad.action.layers for st in l.strips for b in st.channelbags for fc in b.fcurves] if ad and ad.action else[]
def _lin(o):
    for fc in _curves(o):
        fc.extrapolation='LINEAR'
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def _transp(n=48):
    c=_scn().cycles;c.transparent_max_bounces=max(c.transparent_max_bounces,n)
def _keys(o,path,fs,vals,index=0,interp=1):
    """render script"""
    ad=o.animation_data or o.animation_data_create()
    if not ad.action:ad.action=D.actions.new(o.name+'_动')
    c=ad.action.fcurve_ensure_for_datablock(o,path,index=index);c.keyframe_points.clear();n=len(fs);c.keyframe_points.add(n);c.keyframe_points.foreach_set('co',[x for f,v in zip(fs,vals) for x in(f,float(v))]);c.keyframe_points.foreach_set('interpolation',[interp]*n);c.update();return c

class Path:
    """render script"""
    def __init__(s,root,frames):
        s.root=root;s.N=frames;fc={(c.data_path,c.array_index):c for c in _curves(root)};s.tab=[]
        qu=root.rotation_mode=='QUATERNION';plain=root.parent is None and root.rotation_mode in('XYZ','QUATERNION') and not root.constraints and all('delta' not in k[0] for k in fc)
        now=_scn().frame_current
        for f in range(0,frames+2):
            if plain:
                g=lambda p,i,v:fc[(p,i)].evaluate(f) if(p,i) in fc else v
                s.tab.append((V([g('location',i,root.location[i]) for i in range(3)]),Quaternion([g('rotation_quaternion',i,root.rotation_quaternion[i]) for i in range(4)]).to_euler().z if qu else g('rotation_euler',2,root.rotation_euler[2])))
            else:_scn().frame_set(f);m=root.matrix_world;s.tab.append((m.translation.copy(),m.to_euler().z))
        if not plain:_scn().frame_set(now)
        for i in range(1,len(s.tab)):
            a,b=s.tab[i-1][1],s.tab[i][1];s.tab[i]=(s.tab[i][0],b-round((b-a)/math.tau)*math.tau)
    def at(s,f):
        T=s.tab;f=min(f,len(T)-1.001)
        if f<0:return T[0][0]+(T[1][0]-T[0][0])*f,T[0][1]
        i=int(f);t=f-i;return T[i][0].lerp(T[i+1][0],t),T[i][1]+(T[i+1][1]-T[i][1])*t
    def world(s,f,p):
        o,a=s.at(f);c,n=math.cos(a),math.sin(a);return V((o.x+p[0]*c-p[1]*n,o.y+p[0]*n+p[1]*c,o.z+p[2]))
def _wheels(root):
    bpy.context.view_layer.update();inv=root.matrix_world.inverted();W=[]
    for o in root.children_recursive:
        if o.name.startswith(('WHEEL_','育空_轮_')):W.append(inv@o.matrix_world.translation)
    return W or[V((x,y,.38)) for y in(-1.4,2.8) for x in(.83,-.83)]

def _mat(name):
    m=D.materials.get(name)
    if m:return m,None
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,G(m.node_tree)
def _slush():
    m,g=_mat('特效_雪泥')
    if g:
        s=g('ShaderNodeAttribute',{},'Fac',attribute_name='seed',attribute_type='GEOMETRY');n=g('ShaderNodeTexNoise',{'Vector':g('ShaderNodeTexCoord',{},'Object'),'Scale':160.,'Detail':2.})
        r=g('ShaderNodeValToRGB',{0:s*.8+n*.25});e=r.n.color_ramp.elements;e[0].position=.05;e[0].color=(.10,.085,.07,1);e[1].position=.55;e[1].color=(.70,.72,.75,1);x=e.new(.25);x.color=(.36,.35,.34,1)
        b=g('ShaderNodeBsdfPrincipled',{'Base Color':r,'Roughness':g.ramp(s,.3,.9,.12,.5),'IOR':1.31});t=g('ShaderNodeBsdfTranslucent',{0:r})
        g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:g.ramp(s,.15,.8,.12,.55),1:b,2:t})})
    return m
def _fogmat(name,col,dens,aniso=.6,emit=0.):
    m,g=_mat(name)
    if g:
        d=g('ShaderNodeAttribute',{},'Fac',attribute_name='density');p=g('ShaderNodeTexCoord',{},'Object')
        n=g('ShaderNodeTexNoise',{'Vector':p,'Scale':3.2,'Detail':4.,'Roughness':.62});k=g.ramp(n,.36,.68,.12,1.6)
        v=g('ShaderNodeVolumePrincipled',{'Color':(*col,1),'Density':d*k*dens,'Anisotropy':aniso,'Density Attribute':''})
        t=m.node_tree;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(v.o,o.inputs['Volume'])
    return m

KP=dict(p0='FLOAT_VECTOR',v0='FLOAT_VECTOR',w='FLOAT_VECTOR',t0='FLOAT',life='FLOAT',k='FLOAT',g='FLOAT',size='FLOAT',seed='FLOAT',spin='FLOAT_VECTOR',kind='INT')
def _fly(p,T):
    E=math.exp(-p['k']*T);k=p['k'];v0,w=p['v0'],p['w'];q=p['p0']+w*T+(v0-w)*((1-E)/k);v=w+(v0-w)*E;q.z-=p['g']/k*(T-(1-E)/k);v.z-=p['g']/k*(1-E);return q,v
def _land(p,z,tmax):
    """render script"""
    a=.02;st=.04
    while a<tmax:
        if _fly(p,a)[0].z<z:
            lo,hi=a-st,a
            for _ in range(8):
                m=(lo+hi)/2
                if _fly(p,m)[0].z<z:hi=m
                else:lo=m
            return max(.001,lo)
        a+=st
def _bounce(out,p,z,R,tmax=2.5,rest=1.2,n=2,e=.3,rf=0.):
    """render script"""
    for i in range(n+1):
        T=_land(p,z,tmax);p['life']=T or tmax;out.append(p)
        if T is None:return
        q,v=_fly(p,T);q.z=z+.001;nx=dict(p,p0=q,t0=p['t0']+T,w=V((0,0,0)))
        if i==n or v.length<1.2:
            if rest>0:out.append(dict(nx,v0=V((0,0,0)),g=0.,k=1.,life=rest*(.5+R.random()),spin=V((0,0,0)),flat=rf,**({'p0':V((q.x,q.y,z-p['size']*.42))} if rf>1 else{})))
            return
        nx['v0']=V((v.x*(.35+.3*R.random()),v.y*(.35+.3*R.random()),abs(v.z)*e*(.5+R.random())));p=nx
def _flyfield(g):
    T=g.i['sec']-g.attr('t0');k=g.attr('k');w=g.attr('w','FLOAT_VECTOR');v0=g.attr('v0','FLOAT_VECTOR');gr=g.attr('g');E=g.m('EXPONENT',T*k*-1.);A=(1.-E)/k
    pos=g.attr('p0','FLOAT_VECTOR')+w*T+(v0-w)*A+g.xyz(0.,0.,gr/k*(A-T));vel=w+(v0-w)*E+g.xyz(0.,0.,gr/k*(E-1.))
    live=g('FunctionNodeBooleanMath',{0:g.cmp('GREATER_EQUAL',T,0.),1:g.cmp('LESS_THAN',T,g.attr('life'))},operation='AND');return T,pos,vel,live
def _chunk_meshes():
    """render script"""
    out=[]
    import bmesh
    for i,(sub,sq,am) in enumerate(((1,(1.15,.8,.42),.35),(2,(1,.95,.85),.45),(1,(1.7,.55,.5),.4))):
        n=f'特效_碎块{i}';o=D.objects.get(n)
        if not o:
            bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
            for v in bm.verts:
                c=v.co*(1+am*noise.noise(v.co*1.9+V((i*7,3,1)))+am*.5*noise.noise(v.co*4.3+V((i*3,8,1))));v.co=V((c.x*sq[0],c.y*sq[1],c.z*sq[2]))
            me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.materials.append(_slush());o=D.objects.new(n,me);_col().objects.link(o);o.hide_render=o.hide_viewport=True
            for f in me.polygons:f.use_smooth=i==1
        out.append(o)
    return out
def _debris(name,P,frames,clock,mat=None,meshes=None,streak=0.):
    """render script"""
    for p in P:p.setdefault('flat',0.)
    o=_points(name,P,dict(KP,flat='FLOAT'));g=_tree(name,('sec','rate'));T,pos,vel,live=_flyfield(g);sd=g.attr('seed')
    a=g('GeometryNodeSeparateGeometry',{0:g.i['Geometry'],1:live},domain='POINT')
    a=g.store(a,'_v',vel*g.i['rate'],'FLOAT_VECTOR');a=g.store(a,'age',T/g.attr('life'));fl=g.attr('flat')
    f1=g.m('MINIMUM',fl,1.);e=(g.attr('spin','FLOAT_VECTOR')*T+sd*g.xyz(41.,17.,29.))*(1.-f1)+g.xyz(g.m('SINE',sd*91.)*.18,g.m('SINE',sd*57.)*.18,sd*60.)*f1;a=g.store(a,'_r',e,'FLOAT_VECTOR')
    rot=g('FunctionNodeEulerToRotation',{0:g.attr('_r','FLOAT_VECTOR')});sq=g.m('MAXIMUM',fl-1.,0.);scl=g.attr('size')*g.xyz(1.+sq*.5,1.+sq*.35,1.-sq*.78)
    if streak:rot=g('FunctionNodeAlignRotationToVector',{'Vector':g.attr('_v','FLOAT_VECTOR')},axis='X');scl=g.attr('size')*g.xyz(1.+g.vm('LENGTH',g.attr('_v','FLOAT_VECTOR'))*streak/g.attr('size'),1.,1.)
    a=g('GeometryNodeSetPosition',{'Geometry':a,'Position':pos});ms=[g('GeometryNodeObjectInfo',{'Object':c},'Geometry') for c in(meshes or _chunk_meshes())]
    b=g('GeometryNodeInstanceOnPoints',{'Points':a,'Instance':g.join(*[g('GeometryNodeGeometryToInstance',{0:m}) for m in ms]),'Pick Instance':True,'Instance Index':g.attr('kind','INT'),'Rotation':rot,'Scale':scl})
    b=g('GeometryNodeRealizeInstances',{0:b});b=g.store(b,'velocity',g.attr('_v','FLOAT_VECTOR'),'FLOAT_VECTOR')
    for k in('p0','v0','w','spin','t0','life','k','g','size','flat','_r','_v'):b=g('GeometryNodeRemoveAttribute',{'Geometry':b,'Name':k})
    if mat or not meshes:b=g('GeometryNodeSetMaterial',{'Geometry':b,'Material':mat or _slush()})
    g.out(b);_mod(o,g,clock,frames);return o

KF=dict(tb='FLOAT',lt='FLOAT',p0='FLOAT_VECTOR',v0='FLOAT_VECTOR',w='FLOAT_VECTOR',t0='FLOAT',life='FLOAT',k='FLOAT',g='FLOAT',r0='FLOAT',r1='FLOAT',dens='FLOAT',seed='FLOAT')
def _fog(name,P,frames,clock,mat,voxel=.07,zmin=0.,wob=.75,wscale=1.1,wspeed=1.3,rise=0.):
    for p in P:p.setdefault('tb',0.);p.setdefault('lt',p['life'])
    o=_points(name,P,KF);g=_tree(name,('sec',));T,pos,vel,live=_flyfield(g)
    a=g('GeometryNodeSeparateGeometry',{0:g.i['Geometry'],1:live},domain='POINT');u=(T+g.attr('tb'))/g.attr('lt')
    a=g.store(a,'_r',g.attr('r0')+(g.attr('r1')-g.attr('r0'))*g.m('POWER',u,.6));a=g.store(a,'_d',g.attr('dens')*g.ramp(u,0.,.08)*g.m('POWER',1.-u,1.6))
    a=g('GeometryNodeSetPosition',{'Geometry':a,'Position':pos});a=g('GeometryNodeMeshToPoints',{'Mesh':a,'Radius':.05})
    vol=g('GeometryNodePointsToVolume',{'Points':a,'Density':1.,'Voxel Size':voxel,'Radius':g.attr('_r')});vol.n.inputs['Resolution Mode'].default_value='Size'
    topo=g('GeometryNodeGetNamedGrid',{'Volume':vol,'Name':'density','Remove':True},'Grid')
    P_=g('GeometryNodeInputPosition');wb=g('ShaderNodeTexNoise',{'Vector':P_-g.xyz(0.,0.,g.i['sec']*rise),'W':g.i['sec']*wspeed,'Scale':wscale,'Detail':3.},'Color',noise_dimensions='4D')
    q=P_+(wb-(.5,.5,.5))*wob
    ix=g('GeometryNodeSampleNearest',{'Geometry':a,'Sample Position':q},domain='POINT')
    si=lambda v,k:g('GeometryNodeSampleIndex',{'Geometry':a,'Value':v,'Index':ix},data_type=k,domain='POINT')
    dist=g.vm('LENGTH',q-si(g('GeometryNodeInputPosition'),'FLOAT_VECTOR'))/si(g.attr('_r'),'FLOAT')
    z=g.sep(P_)[2];den=g.ramp(dist,0.,1.,1.,0.)*si(g.attr('_d'),'FLOAT')*g.ramp(z,zmin-.02,zmin+.05)
    f=g.t.nodes.new('GeometryNodeFieldToGrid');f.grid_items.clear() if len(f.grid_items) else None;f.data_type='FLOAT';f.grid_items.new('FLOAT','density');g.put(f.inputs[0],topo);g.put(f.inputs[1],den)
    gr=g('GeometryNodeGridMean',{'Grid':S(g,f.outputs[0]),'Width':1,'Iterations':1});b=g('GeometryNodeStoreNamedGrid',{'Name':'density','Grid':gr})
    b=g('GeometryNodeSetMaterial',{'Geometry':b,'Material':mat});g.out(b);_mod(o,g,clock,frames);return o

def tyre_spray(root,frames,amount=1.,mist=1.,seed=1,f0=None,f1=None,clock=None,slip_gain=1.,spin=None,ground=None,prewarm=1.3,name=None):
    """render script"""
    R=random.Random(seed);path=Path(root,frames);W=_wheels(root);sec=clock or(lambda f:f/30);name=name or '甩雪_'+root.name[:6];rate=lambda f:max(1e-4,(sec(f+.5)-sec(f-.5)))
    gz=path.at(0)[0].z if ground is None else ground;A=[];F=[];a0=-prewarm*30/max(.05,30*rate(0)) if f0 is None else f0;f=a0;end=frames+1 if f1 is None else f1
    acc=[0.]*len(W);accf=[0.]*len(W);yr=max(w.y for w in W)
    while f<end:
        dt=rate(f)*.5;ts=sec(f) if f>=0 or clock is None else sec(0)+f*rate(0)
        ang=path.at(f)[1];fw=V((math.sin(ang),-math.cos(ang),0));side=V((math.cos(ang),math.sin(ang),0))
        for i,w in enumerate(W):
            c=V((w.x,w.y,0));p=path.world(f,c);v=(path.world(f+.25,c)-path.world(f-.25,c))/(rate(f)*.5);v.z=0;p.z=gz
            sp=v.length;fwd=v.dot(fw);sl=v.dot(side);slip=max(0,abs(sl)-.8)*slip_gain;over=spin(f) if spin else 0.;rear=w.y>yr-.5
            if sp<.8 and over<.8:continue
            sd=1 if sl>0 else -1;o=1 if w.x>0 else -1

            acc[i]+=dt*amount*((30*sp if rear else 16*sp)+190*slip+110*over)
            while acc[i]>1:
                acc[i]-=1;t=R.random();q=p+fw*(-.18)+side*(R.uniform(-.13,.13))+v*(-dt*t);big=R.random()
                sz=min(.0115,.0019*(1-big)**-.48)
                if R.random()<slip/(slip+6) :
                    u=R.random();vel=side*sd*(abs(sl)*(.35+.75*R.random())+1.5*R.random())+fw*fwd*(.15+.45*R.random())+V((0,0,(.6+abs(sl)*.62)*(.15+u*u*.95)));q+=side*sd*R.uniform(0,.2)
                else:
                    th=rad(R.triangular(6,42,14));vt=sp+over;vel=fw*(fwd-vt*math.cos(th))*.7+V((0,0,vt*math.sin(th)*.42*(.3+.7*R.random())))+side*(o*abs(R.gauss(0,.05))*sp*.9+R.gauss(0,.35))
                q.z=gz+.02+R.random()*.05
                _bounce(A,dict(p0=q,v0=vel,w=v*.10,t0=ts-dt*t,life=1.,k=.35+.0055/sz,g=9.81,size=sz,seed=R.random(),spin=V([R.gauss(0,16) for _ in range(3)]),kind=R.choice((0,0,1,1,2))),gz+sz*.5,R,rest=.9 if sz>.004 else 0,n=1 if sz>.008 else 0,e=.12,rf=2.)

            accf[i]+=dt*((1.6 if rear else .7)*sp+5.5*slip+6*over)
            while accf[i]>1 and mist>0:
                accf[i]-=1;t=R.random();q=p+v*(-dt*t);q.z=gz+.10
                if R.random()<slip/(slip+2.5):
                    u=R.random()**.8;vel=side*sd*(1.+abs(sl)*(.35+.55*R.random()))+fw*fwd*R.uniform(.1,.45)+V((0,0,(.5+abs(sl)*.52)*(.12+.88*u)));r1=.45+.55*R.random();L=R.uniform(.9,1.7);d=1.5+min(3.,slip*.35);k=1.7;gg=2.3
                else:
                    vel=v*R.uniform(.12,.42)+side*(o*R.uniform(.1,1.3)+R.gauss(0,.4))+V((0,0,R.uniform(.2,1.5)));r1=.32+.5*R.random();L=R.uniform(.7,1.5);d=min(1.3,sp/22+over/8);k=1.6;gg=.5
                F.append(dict(p0=q,v0=vel,w=v*.03+V((0,0,.05)),t0=ts-dt*t,life=L,k=k,g=gg,r0=.13,r1=r1,dens=d*R.uniform(.5,1.2),seed=R.random()))
        f+=.5
    out=[]
    if A:out.append(_debris(name+'_碎',A,frames,clock))
    if F:out.append(_fog(name+'_雾',F,frames,clock,_fogmat(f'特效_雪雾{mist:.2f}',(.93,.95,.98),2.4*mist),zmin=gz))
    print(f'# tyre_spray {name}: 碎块段 {len(A)}，雾团 {len(F)}');return out

def _air(cars,f,sec,p):
    """render script"""
    u=V((0,0,0))
    for P,v,a in cars:
        sp=v.length
        if sp<2:continue
        d=v/sp;q=p-P;x=-q.dot(d);sd=V((-d.y,d.x,0));l=q.dot(sd);h=q.z
        if x<-6 or x>45 or abs(l)>7:continue
        al=abs(l);sg=1 if l>0 else -1;hz=math.exp(-(max(0,h)/1.9)**2)
        b=math.exp(-(x/2.8)**2)*math.exp(-(max(0,al-1.)/1.5)**2)*hz;u+=sd*(sg*sp*.26*b)+V((0,0,sp*.13*b))+d*(sp*.10*b)
        if x>1.5:
            wd=1.15+.10*x;c=math.exp(-(l/wd)**2);k=math.exp(-(x-1.5)/11);u+=d*(sp*.50*c*k*hz)
            s=math.exp(-((al-wd)/1.3)**2)*k;u+=sd*(-sg*sp*.13*s*hz)+V((0,0,sp*(.085*c-.03*s)*k*hz))+noise.noise_vector(V((p.x*.7,p.y*.7,p.z*.9+sec*2.2)))*(sp*.17*k*max(c,s))
    return u
def _paper():
    m,g=_mat('特效_旧报纸')
    if g:
        uv=g('ShaderNodeUVMap');u,v,_=g.sep(uv);sd=g('ShaderNodeObjectInfo',{},'Random');fr=lambda x:g.m('FRACT',x);fl=lambda x:g.m('FLOOR',x)
        cu=u*8.;col=fl(cu);inc=g.cmp('LESS_THAN',g.m('ABSOLUTE',fr(cu)-.5),.43);ln=v*74.;lin=g.cmp('LESS_THAN',fr(ln),.52)
        wn=lambda a,b,s:g('ShaderNodeTexWhiteNoise',{'Vector':g.xyz(a,b,s)},'Value')
        word=g.cmp('GREATER_THAN',wn(fl(u*230.),fl(ln),sd),.22);txt=inc*lin*word
        blk=wn(fl(cu*.5),fl(v*5.+sd*3.),3.);pic=g.cmp('GREATER_THAN',blk,.80);head=g.cmp('LESS_THAN',blk,.20)*g.cmp('GREATER_THAN',fr(v*5.+sd*3.),.62)
        ht=g.cmp('LESS_THAN',fr(v*20.),.62)*g.cmp('GREATER_THAN',wn(fl(u*46.),fl(v*20.),7.),.25);ph=g('ShaderNodeTexNoise',{'Vector':uv,'Scale':9.,'Detail':5.})
        mg=g.cmp('LESS_THAN',g.m('ABSOLUTE',u-.5),.475)*g.cmp('LESS_THAN',g.m('ABSOLUTE',v-.5),.46)*g.cmp('GREATER_THAN',g.m('ABSOLUTE',u-.5),.012)
        ink=((1.-pic)*(1.-head)*txt*.72+pic*(.35+g.ramp(ph,.3,.7,0.,.5))+(1.-pic)*head*ht*.85)*mg
        st=g('ShaderNodeTexNoise',{'Vector':uv,'Scale':2.6,'Detail':5.,'W':sd*9.},noise_dimensions='4D');wet=g.ramp(st,.42,.66)
        c=g('ShaderNodeMix',{'Factor':ink,'A':(.56,.53,.46,1),'B':(.045,.045,.05,1)},'Result',data_type='RGBA');c=g('ShaderNodeMix',{'Factor':wet*.55,'A':c,'B':(.17,.145,.115,1)},'Result',data_type='RGBA')
        b=g('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.85-wet*.45});tr=g('ShaderNodeBsdfTranslucent',{0:c});g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:.28,1:b,2:tr})})
    return m
def _plastic(i):
    m,g=_mat(f'特效_塑料袋{i}')
    if g:
        col=((.80,.82,.84,1),(.035,.036,.04,1),(.72,.60,.38,1))[i];b=g('ShaderNodeBsdfPrincipled',{'Base Color':col,'Roughness':.28,'Specular IOR Level':.6});tr=g('ShaderNodeBsdfTranslucent',{0:col});x=g('ShaderNodeMixShader',{0:.5 if i!=1 else .1,1:b,2:tr})
        lw=g('ShaderNodeLayerWeight',{0:.35},'Facing');g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:g.ramp(lw,0.,.8,.38 if i!=1 else .08,0.),1:x,2:g('ShaderNodeBsdfTransparent')})})
    return m
def _cupmat():
    m,g=_mat('特效_纸杯')
    if g:
        z=g.sep(g('ShaderNodeTexCoord',{},'Object'))[2];s=g.cmp('GREATER_THAN',z,-.012)*g.cmp('LESS_THAN',z,.022);n=g('ShaderNodeTexNoise',{'Vector':g('ShaderNodeTexCoord',{},'Object'),'Scale':26.,'Detail':4.})
        c=g('ShaderNodeMix',{'Factor':s,'A':(.72,.70,.66,1),'B':(.30,.16,.08,1)},'Result',data_type='RGBA');c=g('ShaderNodeMix',{'Factor':g.ramp(n,.52,.7,0.,.7),'A':c,'B':(.14,.11,.08,1)},'Result',data_type='RGBA');g('ShaderNodeOutputMaterial',{0:g('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.5})})
    return m
def _gridmesh(name,rows,uv,mat,closed=False):
    me=D.meshes.new(name);nr,nc=len(rows),len(rows[0]);vs=[p for r in rows for p in r];fc=[]
    for a in range(nr-1):
        for b in range(nc if closed else nc-1):c=(b+1)%nc;fc.append((a*nc+b,a*nc+c,(a+1)*nc+c,(a+1)*nc+b))
    me.from_pydata(vs,[],fc);me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    if uv:
        L=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li,vi in zip(p.loop_indices,p.vertices):L.data[li].uv=((vi%nc)/(nc-1),(vi//nc)/(nr-1))
    return me
def _sheet_mesh(i):
    n=f'特效_报纸{i}';me=D.meshes.get(n)
    if me:return me
    R=random.Random(70+i);w,h=((.58,.38),(.29,.38),(.58,.38))[i];rows=[]
    for a in range(25):
        r=[]
        for b in range(33):
            u,v=b/32-.5,a/24-.5;q=V((u*7+i*9,v*5,i*3.));z=.010*noise.noise(q)+.006*abs(noise.noise(q*2.3))+(abs(u)*.10 if i!=1 else 0)
            e=.004*noise.noise(V((u*30,v*30,i)));r.append((u*w+e*(abs(u)>.49),v*h+e*(abs(v)>.49),z))
        rows.append(r)
    return _gridmesh(n,rows,True,_paper())
def _bag_mesh(i):
    n=f'特效_袋{i}';me=D.meshes.get(n)
    if me:return me
    rows=[];nc=40
    for a in range(26):
        t=a/25;r=[]
        for b in range(nc):
            an=b/nc*math.tau;c,s=math.cos(an),math.sin(an);sq=lambda x:math.copysign(abs(x)**.72,x);w=(.155*min(1,(t*7)**.55)*(1-.42*_ease((t-.62)/.3)+.16*_ease((t-.9)/.1)));d=w*.62
            fold=1+.13*math.sin(an*9+i+3*t)*_ease((t-.45)/.35)+.10*noise.noise(V((c*2.5,s*2.5,t*4+i*5)))+.05*noise.noise(V((c*7,s*7,t*11+i)))
            r.append((sq(c)*w*fold,sq(s)*d*fold,(t-.42)*.40+.012*noise.noise(V((c*3,s*3,i)))*(t>.9)*3))
        rows.append(r)
    return _gridmesh(n,rows,False,_plastic(i),True)
def _cup_mesh():
    me=D.meshes.get('特效_杯')
    if me:return me
    pr=[(.0005,-.052),(.027,-.052),(.0275,-.055),(.0285,-.055),(.034,0),(.0395,.050),(.0415,.051),(.0415,.054),(.0395,.054),(.0380,.050),(.0265,-.047),(.0005,-.047)]
    return _gridmesh('特效_杯',[[(r*math.cos(b/28*math.tau),r*math.sin(b/28*math.tau),z) for b in range(28)] for r,z in pr],False,_cupmat(),True)
def _flutter():
    t=D.node_groups.get('特效_抖布')
    if t:
        g=G(t);return g
    g=_tree('特效_抖布',('sec','amp','curl','fat','seed'));p=g('GeometryNodeInputPosition');x,y,z=g.sep(p);k=g.i['curl']+.001
    c=g.xyz(g.m('SINE',x*k)/k,y,z+(1.-g.m('COSINE',x*k))/k)
    n=g('ShaderNodeTexNoise',{'Vector':p*g.xyz(1.,1.,1.)+g.xyz(g.i['sec']*-2.6,g.i['seed'],0.),'W':g.i['sec']*3.1+g.i['seed'],'Scale':4.2,'Detail':2.},'Color',noise_dimensions='4D')
    q=c*g.xyz(1.,1.,g.i['fat'])+(n-(.5,.5,.5))*g.i['amp'];g.out(g('GeometryNodeSetPosition',{'Geometry':g.i['Geometry'],'Position':q}));return g
def drag_wake(cars,frames,cam=None,n=30,snow=1.,seed=1,clock=None,lat=(1.35,4.6),near=22.,kinds=(.5,.28,.22),ground=None,where=None):
    """render script"""
    R=random.Random(seed*77+5);cars=cars if isinstance(cars,(list,tuple)) else[cars];PS=[Path(c,frames) for c in cars];sec=clock or(lambda f:f/30);main=PS[0];gz=main.at(0)[0].z if ground is None else ground
    cp=[];
    if cam:
        cf={(c.data_path,c.array_index):c for c in _curves(cam)}
        if cam.parent or not cf:
            now=_scn().frame_current
            for f in range(0,frames+1,6):_scn().frame_set(f);cp.append(cam.matrix_world.translation.copy())
            _scn().frame_set(now)
        else:cp=[V([cf[('location',i)].evaluate(f) if('location',i) in cf else cam.location[i] for i in range(3)]) for f in range(0,frames+1,6)]
    IT=[]
    if where:IT=[(V((x,y,gz)),k) for x,y,k in where]
    tr=0
    while len(IT)<n and tr<n*60 and not where:
        tr+=1;f=R.uniform(0,frames);P,a=main.at(f);s=V((math.cos(a),math.sin(a),0));p=P+s*(R.choice((1,-1))*R.uniform(*lat));p.z=gz
        if cp and min((p-c).length for c in cp)>near:continue
        if any((p-q[0]).length<.5 for q in IT):continue
        r=R.random();IT.append((p,0 if r<kinds[0] else 1 if r<kinds[0]+kinds[1] else 2))
    sub=6;SC=[];acts=[]
    for fi in range(0,(frames+2)*sub):
        f=fi/sub;h=max(1e-4,sec(f+.5)-sec(f-.5));SC.append((sec(f),max(1e-5,h/sub),[(P.at(f)[0],(P.at(f+.5)[0]-P.at(f-.5)[0])/h,P.at(f)[1]) for P in PS]))
    out=[];fg=_flutter();up=V((0,0,1))
    for j,(p0,k) in enumerate(IT):
        me=_sheet_mesh(j%3) if k==0 else _bag_mesh(R.choice((0,0,1,2))) if k==1 else _cup_mesh();o=D.objects.new(('报纸','塑料袋','纸杯')[k]+f'_卷{j}',me);_col().objects.link(o);o.rotation_mode='QUATERNION'
        vt=(1.5,1.05,5.5)[k]*R.uniform(.85,1.2);c=9.81/vt**2;r=(.012,.05,.036)[k];lift=(4.2,2.6,7.)[k]*R.uniform(.8,1.25);p=p0+V((0,0,r));v=V((0,0,0));yaw=R.uniform(0,6.28)
        rest=Euler((0,0,yaw)).to_quaternion() if k==0 else Euler((R.choice((1.45,-1.45)),R.uniform(-.3,.3),yaw)).to_quaternion() if k==1 else Euler((1.45,0,yaw)).to_quaternion()
        q=rest.copy();om=V((0,0,0));air=0.;sc=R.uniform(.9,1.1);o.scale=(sc,)*3;sd=R.uniform(0,50);cur=R.uniform(-2,2);last=None;KS=[];MK=[];moved=still=False
        m=None
        if k<2:
            m=o.modifiers.new('抖','NODES');m.node_group=fg.t;ids={i.name:i.identifier for i in fg.t.interface.items_tree if i.in_out=='INPUT'};sk=lambda n:getattr(m.properties.inputs,ids[n]);sk('seed').value=sd
        for fi,(ts,dt,cs) in enumerate(SC):
            u=_air(cs,fi/sub,ts,p);us=u.length;on=p.z<gz+r+.012
            if fi%sub==0:
                f=fi//sub
                if last is None or f==0 or moved or f==frames+1:
                    if KS and still:KS.append((f-1,*last))
                    KS.append((f,p.copy(),q.copy()));still=False
                else:still=True
                last=(p.copy(),q.copy())
                if m and(f%2==0 or f==frames+1):
                    MK.append((f,ts,((.10,.075)[k])*min(1,.10+air*1.1),(cur*(.15+air*2.4)) if k==0 else 0.,1. if k==0 else .55+.45*min(1,air*1.4)))
                moved=False
            if on and us<lift and v.length<.25:v=V((0,0,0));om*=.8;air*=math.exp(-dt*3);
            else:
                moved=True;rel=u-v;v+=rel*(1-math.exp(-c*rel.length*dt));v.z-=9.81*dt;fl=min(1,rel.length/9);air+=(min(1,(rel.length+v.length*.5)/9)-air)*min(1,dt*9)
                if k<2:v+=noise.noise_vector(V((ts*2.3,sd,p.z)))*(dt*6.*min(1,v.length/2))
                if on and us>lift:v.z+=dt*us*(5.,7.,2.2)[k]
                ax=noise.noise_vector(V((sd,ts*.9,3.)))
                if k==2 and on:om=om.lerp(V((-v.y,v.x,0))/r,min(1,dt*20))
                else:om=om.lerp(ax*(26*fl+v.length*1.2),min(1,dt*5))
                p+=v*dt
                if p.z<gz+r:
                    p.z=gz+r;v.z=abs(v.z)*(.05,.05,.35)[k];fr=math.exp(-dt*(9.,5.,1.3)[k]);v.x*=fr;v.y*=fr
                w=om.length
                if w>1e-4:
                    q=(Quaternion(om/w,w*dt)@q).normalized()
            if on and k<2 and us<lift*1.3:
                nrm=q@(up if k==0 else V((0,1,0)));nrm=-nrm if nrm.z<0 else nrm;d=nrm.rotation_difference(up);q=(d.slerp(d,0) if False else type(q)().slerp(d,min(1,dt*9)))@q;q.normalize();om*=math.exp(-dt*8)
        fs=[x[0] for x in KS]
        for i in range(1,len(KS)):
            if KS[i][2].dot(KS[i-1][2])<0:KS[i][2].negate()
        for i in range(3):_keys(o,'location',fs,[x[1][i] for x in KS],i)
        for i in range(4):_keys(o,'rotation_quaternion',fs,[x[2][i] for x in KS],i)
        if m:
            for i,z in enumerate(('sec','amp','curl','fat')):_keys(o,sk(z).path_from_id('value'),[x[0] for x in MK],[x[i+1] for x in MK])
        out.append(o)
    if snow>0:
        F=[];st=2
        for fi in range(0,len(SC),st):
            ts,dt,cs=SC[fi]
            for P,v,a in cs:
                sp=v.length
                if sp<4:continue
                d=v/sp;s=V((-d.y,d.x,0))
                for sg in(1,-1):
                    if R.random()<sp*dt*st*1.5:
                        l=R.uniform(1.2,3.3);q=P-d*R.uniform(-1,5)+s*(sg*l);q.z=gz+.04
                        F.append(dict(p0=q,v0=s*(sg*sp*.13*R.uniform(.4,1.2))+d*(sp*R.uniform(.05,.28))+V((0,0,R.uniform(.2,1.3))),w=s*(-sg*.25)+V((0,0,.02)),t0=ts,life=R.uniform(.8,1.9),k=1.5,g=.7,r0=.10,r1=R.uniform(.3,.75),dens=R.uniform(.2,.75)*min(1,sp/18),seed=R.random()))
        if F:out.append(_fog('路边浮雪',F,frames,clock,_fogmat(f'特效_浮雪{snow:.2f}',(.93,.95,.98),1.1*snow),zmin=gz))
    print(f'# drag_wake: {len(IT)} 件');return out

def _gusts(cars,frames,sec,p,reach=9.):
    """render script"""
    out=[]
    for P in cars:
        b=min(((P.at(f)[0]-p).to_2d().length,f) for f in range(0,frames+1,2))
        if b[0]>reach or b[1]<=0 and (P.at(0)[0]-p).to_2d().length>4:continue
        f=max(.5,min(frames-.5,b[1]));v=(P.at(f+.5)[0]-P.at(f-.5)[0])/max(1e-4,sec(f+.5)-sec(f-.5));out.append((sec(f)+b[0]/60,min(1.3,v.length/28)*math.exp(-(max(0,b[0]-2)/6)**2),v.normalized() if v.length>.1 else V((0,-1,0))))
    return out
def _ring(t,gs,hz,tau,ph=0.):
    """render script"""
    s=V((0,0,0))
    for tc,a,d in gs:
        x=t-tc
        if x>0:s+=d*(a*(1-math.exp(-x*14))*math.exp(-x/tau)*math.cos(x*hz*math.tau+ph))
    return s
def _cloth_tree():
    t=D.node_groups.get('特效_鼓布')
    if t:return G(t)
    g=_tree('特效_鼓布',('sec','gust','seed','px','py','h'));p=g('GeometryNodeInputPosition');x,y,z=g.sep(p);wt=g.ramp(z,.06,.55)
    dr=g.xyz(g.i['px'],g.i['py'],0.);s=g.i['sec']
    n1=g('ShaderNodeTexNoise',{'Vector':p-dr*(s*2.4),'W':s*.9+g.i['seed'],'Scale':1.5,'Detail':1.},'Fac',noise_dimensions='4D');n2=g('ShaderNodeTexNoise',{'Vector':p-dr*(s*5.),'W':s*2.4+g.i['seed'],'Scale':5.5,'Detail':1.},'Fac',noise_dimensions='4D')
    out=g.vm('NORMALIZE',g.xyz(x,y,.35));k=.35+g.i['gust']*2.6
    d=out*((n1-.42)*.13*k+(n2-.5)*.045*k)+dr*(g.i['gust']*.085*g.m('POWER',g.m('MAXIMUM',z,0.),1.2)*(.6+n1));g.out(g('GeometryNodeSetPosition',{'Geometry':g.i['Geometry'],'Position':p+d*wt}));return g
def _mast_tree():
    t=D.node_groups.get('特效_灯杆晃')
    if t:return G(t)
    g=_tree('特效_灯杆晃',('swing','bob','lean'));p=g('GeometryNodeInputPosition');x,y,z=g.sep(p);a=g.ramp(x,.3,3.1,smooth=False);hd=g.cmp('GREATER_THAN',x,2.90);th=g.i['swing']*hd
    c,s=g.m('COSINE',th),g.m('SINE',th);zz=z-5.45;ny=y*c-zz*s;nz=y*s+zz*c+5.45
    g.out(g('GeometryNodeSetPosition',{'Geometry':g.i['Geometry'],'Position':g.xyz(x,ny+g.i['lean']*a*a,nz+g.i['bob']*a*a)}));return g
def _wire_tree():
    t=D.node_groups.get('特效_电线荡')
    if t:return G(t)
    g=_tree('特效_电线荡',('sx','sz','y0','y1'));p=g('GeometryNodeInputPosition');u=(g.sep(p)[1]-g.i['y0'])/(g.i['y1']-g.i['y0']);w=g.m('SINE',u*math.pi);w2=g.m('SINE',u*math.tau)
    g.out(g('GeometryNodeSetPosition',{'Geometry':g.i['Geometry'],'Position':p+g.xyz(g.i['sx']*w,0.,g.i['sz']*(w+w2*.6))}));return g
def _setmod(o,g,fn,frames,step=1,**fixed):
    """render script"""
    m=o.modifiers.new('晃','NODES');m.node_group=g.t;ids={i.name:i.identifier for i in g.t.interface.items_tree if i.in_out=='INPUT'};sk=lambda n:getattr(m.properties.inputs,ids[n])
    for k,v in fixed.items():sk(k).value=v
    fs=list(range(0,frames+2,step));T=[fn(f) for f in fs]
    for k in T[0]:_keys(o,sk(k).path_from_id('value'),fs,[t[k] for t in T])
def sway(frames,cars=(),cam=None,amount=1.,near=45.,seed=1,clock=None,max_cloth=36):
    """render script"""
    cars=cars if isinstance(cars,(list,tuple)) else[cars];PS=[Path(c,frames) for c in cars];sec=clock or(lambda f:f/30);track=[]
    if cam:track=[p for p,_ in Path(cam,frames).tab[::5]] if cam.parent is None and _curves(cam) else[]
    if not track:track=[p for P in PS for p,_ in P.tab[::5]] or[V((0,0,0))]
    dist=lambda p:min((p-t).to_2d().length for t in track);done=[];cl=[];nz=lambda t,s:noise.noise(V((t,s*7.31,s*1.7)))+.5*noise.noise(V((t*2.7,s*3.3,9.)))
    for i,o in enumerate(sorted(D.objects,key=lambda o:o.name)):
        c=o.instance_collection.name if o.type=='EMPTY' and o.instance_collection else ''
        if o.type=='MESH' and o.name.startswith('电线') and not o.name.startswith('电线杆') and o.users_scene:
            y=[b[1] for b in o.bound_box];x=o.bound_box[0][0];mid=V((x,(min(y)+max(y))/2,0))
            if dist(mid)>near+16:continue
            gs=_gusts(PS,frames,sec,mid,16);s=i*.37+seed
            def fn(f,gs=gs,s=s):t=sec(f);r=_ring(t,gs,.75,1.8,s);return{'sx':amount*(.10*nz(t*.8,s)+.03*math.sin(t*4.3+s)+.10*r.length*math.cos(t*4.6+s)),'sz':amount*(.05*nz(t*1.1,s+4)+.10*abs(r.y)*math.sin(t*9+s))}
            _setmod(o,_wire_tree(),fn,frames,y0=min(y),y1=max(y));done.append(o);continue
        if not c or o.hide_render:continue
        p=o.matrix_world.translation.copy()
        if c.startswith(('库_路灯','库_桥下灯','库_信号灯')):
            if dist(p)>near*1.4:continue
            under='桥下' in c;gs=_gusts(PS,frames,sec,V((p.x,p.y,0)),12);s=i*.61+seed;A,B,hz,tau=(.5,1.7,3.1,.9) if under else(.10,.32,1.25,1.5)
            k=amount*A;a=amount*B;fs=list(range(0,frames+2));T=[]
            for f in fs:t=sec(f);r=_ring(t,gs,hz,tau);T.append((rad(k*nz(t*1.3,s)-a*r.y+(amount*.25*r.length*math.sin(t*71) if under else 0)),rad(k*nz(t*1.1,s+3)+a*r.x)))
            for x in(0,1):_keys(o,'delta_rotation_euler',fs,[q[x] for q in T],x)
            done.append(o)
            if '信号灯' in c:
                lc=D.collections.new(o.name+'_晃');src=o.instance_collection;lc.instance_offset=src.instance_offset;inv=o.matrix_world.to_3x3().inverted()
                def fn(f,gs=gs,s=s,inv=inv):t=sec(f);r=inv@_ring(t,gs,.95,1.6);return{'swing':amount*(.075*nz(t*1.2,s)+.20*r.y),'bob':amount*(.018*nz(t*1.9,s+2)+.05*r.length*math.sin(t*12)),'lean':amount*(.03*nz(t*.9,s+5)+.07*r.y)}
                for q in src.objects:
                    z=q.copy();lc.objects.link(z)
                    if q.type=='MESH':_setmod(z,_mast_tree(),fn,frames)
                o.instance_collection=lc
        elif c.startswith('库_窝棚'):
            d=dist(p)
            if d<near:cl.append((d,i,o,p))
    for d,i,o,p in sorted(cl,key=lambda x:x[:2])[:max_cloth]:
        src=o.instance_collection;lc=D.collections.new(o.name+'_晃');lc.instance_offset=src.instance_offset;gs=_gusts(PS,frames,sec,V((p.x,p.y,0)),10);inv=o.matrix_world.to_3x3().inverted();w=(inv@V((.35 if p.x<0 else -.35,-1,0))).normalized();s=i*.83+seed
        def fn(f,gs=gs,s=s):
            t=sec(f);g=sum(a*(1-math.exp(-(t-tc)*12))*math.exp(-(t-tc)/.9) for tc,a,_ in gs if t>tc);return{'sec':t,'gust':amount*(.10+.10*max(0,nz(t*.7,s))+g)}
        for q in src.objects:
            z=q.copy();lc.objects.link(z)
            if q.type=='MESH' and q.name.startswith(('防水布','圆帐篷','毯子')):
                _setmod(z,_cloth_tree(),fn,frames,step=2,seed=s,px=w.x,py=w.y)
        o.instance_collection=lc;done.append(o)
    print(f'# sway: 灯和线 {len(done)-min(len(cl),max_cloth)}，窝棚 {min(len(cl),max_cloth)}');return done

def _hull(vs):
    """render script"""
    P=[]
    for x in(-1,0,1):
        for y in(-1,0,1):
            for z in(-1,0,1):
                if x or y or z:
                    d=V((x,y,z)).normalized();b=max(vs,key=lambda c:c.dot(d))
                    if all((b-q).length>.012 for q in P):P.append(b.copy())
    return P
def _tumble(pts,com,p0,q0,v0,w0,f0,frames,sec,gz,e=.32,mu=.55,vt=45.,roll=1.2,air=None,push=None):
    """render script"""
    from mathutils import Matrix
    P=[p-com for p in pts];n=len(P);I=Matrix(((0,0,0),)*3)
    for r in P:
        L=r.length_squared*.6
        for i in range(3):
            for j in range(3):I[i][j]+=((L if i==j else 0)-.6*r[i]*r[j])/n
    for i in range(3):I[i][i]+=1e-5
    Ii=I.inverted();q=q0.copy();p=p0+q@com;v=v0.copy();w=w0.copy();K=[(f0,p-q@com,q.copy())];calm=0.;c=9.81/vt**2;up=V((0,0,1));small=max(r.length for r in P)
    for f in range(int(f0),frames+1):
        T=max(1e-5,sec(f+1)-sec(f));ns=max(1,math.ceil(T*600));h=T/ns
        if calm<.2:
            for k in range(ns):
                u=air(f+k/ns,p) if air else V((0,0,0));rel=u-v;v+=rel*(1-math.exp(-c*rel.length*h));v.z-=9.81*h;p+=v*h
                if push:v,p=push(f+k/ns,p,v,h)
                W=w.length;hit=False;pen=0.
                if W>45:w*=45/W;W=45
                if W>1e-5:q=(Quaternion(w/W,W*h)@q).normalized()
                qi=q.conjugated();iw=lambda x:q@(Ii@(qi@x))
                if p.z-small<gz+.01:
                    for r0 in P:
                        r=q@r0;z=p.z+r.z-gz
                        if z>0:continue
                        hit=True;pen=max(pen,-z);vc=v+w.cross(r)
                        if vc.z>=0:continue
                        jn=-(1+(e if vc.z<-.7 else 0))*vc.z/(1+iw(r.cross(up)).cross(r).z);v.z+=jn;w+=iw(r.cross(up))*jn;t=v+w.cross(r);t.z=0;tl=t.length
                        if tl>1e-4:
                            t/=tl;jt=min(mu*jn,tl/(1+iw(r.cross(t)).cross(r).dot(t)));v-=t*jt;w-=iw(r.cross(t))*jt
                    p.z+=pen*.5
                if hit:w*=math.exp(-roll*h);v.x*=math.exp(-.25*h);v.y*=math.exp(-.25*h)
                calm=calm+h if hit and v.length<.12 and w.length<.5 else 0. if v.length>.3 else calm
        K.append((f+1,p-q@com,q.copy()))
    return K
def _keypose(o,K,hold=True):
    for i in range(1,len(K)):
        if K[i][2].dot(K[i-1][2])<0:K[i][2].negate()
    o.rotation_mode='QUATERNION'
    if hold and K[0][0]>0:K=[(0,K[0][1],K[0][2])]+K
    fs=[k[0] for k in K]
    for i in range(3):_keys(o,'location',fs,[k[1][i] for k in K],i)
    for i in range(4):_keys(o,'rotation_quaternion',fs,[k[2][i] for k in K],i)
def _hide(o,f_on=None,f_off=None):
    fs=[0];vs=[f_on is not None]
    if f_on is not None:fs.append(f_on);vs.append(False)
    if f_off is not None:fs.append(f_off);vs.append(True)
    for p in('hide_render','hide_viewport'):_keys(o,p,fs,vs,0,0)
def _ember():
    m,g=_mat('特效_火星')
    if g:
        a=g('ShaderNodeAttribute',{},'Fac',attribute_name='age');s=g('ShaderNodeAttribute',{},'Fac',attribute_name='seed');tk=1750.-a*800.+s*250.
        g('ShaderNodeOutputMaterial',{0:g('ShaderNodeEmission',{0:g('ShaderNodeBlackbody',{0:tk}),1:g.ramp(a,.3,1.,1.,.04)*(3.+s*s*15.)})})
    return m
def _sparkmesh():
    o=D.objects.get('特效_火星粒')
    if not o:
        import bmesh
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);me=D.meshes.new('特效_火星粒');bm.to_mesh(me);bm.free();o=D.objects.new('特效_火星粒',me);_col().objects.link(o);o.hide_render=o.hide_viewport=True
    return o
def embers(frame,pos,vel=(0,0,0),n=700,seed=1,frames=None,clock=None,ground=0.,spread=5.,up=4.,over=2,size=1.,name='火星'):
    """render script"""
    frames=frames or _scn().frame_end;sec=clock or(lambda f:f/30);R=random.Random(seed*31+7);v=V(vel);P=[]
    for i in range(n):
        d=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,.8)));d=d.normalized()*spread*R.random()**.6*1.4;b=R.random();sz=(.0008+.0021*b**7)*size;ff=frame+R.random()*over
        p=dict(p0=V(pos)+V([R.gauss(0,.10) for _ in range(3)]),v0=v*R.uniform(.25,1.05)+d+V((0,0,up*R.random())),w=v*.06+V((R.gauss(0,.5),R.gauss(0,.5),.5+R.random())),t0=sec(ff),life=1.,k=1.1+R.random()*2.2,g=R.choice((9.8,7,2.,.4)),size=sz,seed=R.random(),spin=V((0,0,0)),kind=0);p['p0'].z=max(p['p0'].z,ground+.05)
        _bounce(P,p,ground+.004,R,tmax=.35+1.6*R.random()**2,rest=.5,n=2,e=.45)
    return _debris(name,P,frames,clock,_ember(),[_sparkmesh()],streak=1/420)
def _cone_mesh():
    me=D.meshes.get('特效_锥桶')
    if me:return me
    pr=[(.145,.03),(.140,.045),(.128,.12),(.126,.12),(.104,.24),(.105,.242),(.085,.36),(.083,.362),(.066,.46),(.0665,.462),(.030,.69),(.026,.70),(.018,.70)]
    m=D.materials.new('特效_锥桶');m.use_nodes=True;m.node_tree.nodes.clear();g=G(m.node_tree);z=g.sep(g('ShaderNodeTexCoord',{},'Object'))[2];n=g('ShaderNodeTexNoise',{'Vector':g('ShaderNodeTexCoord',{},'Object'),'Scale':14.,'Detail':6.});w=g.cmp('GREATER_THAN',z,.24)*g.cmp('LESS_THAN',z,.36)+g.cmp('GREATER_THAN',z,.46)*g.cmp('LESS_THAN',z,.55)
    c=g('ShaderNodeMix',{'Factor':w,'A':(.72,.13,.02,1),'B':(.62,.62,.60,1)},'Result',data_type='RGBA');c=g('ShaderNodeMix',{'Factor':g.ramp(n,.45,.68,.08,.85)*(1.-z*.7),'A':c,'B':(.06,.05,.045,1)},'Result',data_type='RGBA');g('ShaderNodeOutputMaterial',{0:g('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.48})})
    me=_gridmesh('特效_锥桶',[[V((r*math.cos(b/40*math.tau),r*math.sin(b/40*math.tau),z)) for b in range(40)] for r,z in pr],False,m,True);import bmesh;bm=bmesh.new();bm.from_mesh(me);vs=bmesh.ops.create_cube(bm,size=1)['verts']
    for v in vs:v.co=V((v.co.x*.38,v.co.y*.38,v.co.z*.035+.0175))
    bmesh.ops.bevel(bm,geom=list({e for v in vs for e in v.link_edges}),offset=.012,segments=2,affect='EDGES');bm.to_mesh(me);bm.free();return me
def _mirror_mesh():
    """render script"""
    me=D.meshes.get('特效_货车镜')
    if me:return me
    import bmesh
    def pm(n,c,r,mt):
        m=D.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=mt;return m
    bm=bmesh.new()
    def bx(s,c,mi,bv):
        vs=bmesh.ops.create_cube(bm,size=1)['verts']
        for v in vs:v.co=V((v.co.x*s[0]*(1-.18*(v.co.y>0)),v.co.y*s[1],v.co.z*s[2]*(1-.10*(v.co.y>0))))+V(c)
        r=bmesh.ops.bevel(bm,geom=list({e for v in vs for e in v.link_edges}),offset=bv,segments=3,affect='EDGES')
        for f in{f for v in r['verts'] for f in v.link_faces}|{f for v in vs if v.is_valid for f in v.link_faces}:f.material_index=mi;f.smooth=mi==0
    bx((.24,.13,.46),(0,0,.23),0,.028);bx((.20,.006,.27),(0,-.067,.29),1,.002);bx((.20,.006,.11),(0,-.067,.085),1,.002)
    for a,b,r in(((-.10,.02,.40),(-.30,.05,.42),.013),((-.10,.02,.08),(-.26,.03,.03),.013),((-.30,.05,.42),(-.31,.05,.24),.013)):
        a,b=V(a),V(b);R=(b-a).to_track_quat('Z','Y').to_matrix().to_4x4();R.translation=(a+b)/2;c=bmesh.ops.create_cone(bm,segments=12,radius1=r,radius2=r,depth=(b-a).length,matrix=R,cap_ends=True)['verts']
        for f in{f for v in c for f in v.link_faces}:f.material_index=2;f.smooth=len(f.verts)==4
    me=D.meshes.new('特效_货车镜');bm.to_mesh(me);bm.free();me.materials.append(pm('特效_镜壳',(.02,.02,.022),.42,0));me.materials.append(pm('特效_镜面',(.75,.78,.8),.03,1));me.materials.append(pm('特效_铁管',(.35,.34,.33),.38,1));return me
def _glassmat():
    m,g=_mat('特效_碎玻璃')
    if g:g('ShaderNodeOutputMaterial',{0:g('ShaderNodeBsdfPrincipled',{'Base Color':(.7,.8,.8,1),'Roughness':.05,'Metallic':.85})})
    return m
def _snowkick(name,frame,pos,vel,R,frames,sec,clock,gz,n=260,mist=1.):
    A=[];F=[];v=V(vel);t0=sec(frame)
    for i in range(n):
        b=R.random();sz=min(.010,.0018*(1-b)**-.48);d=V((R.gauss(0,1),R.gauss(0,1),0))*1.6
        _bounce(A,dict(p0=V((pos[0]+R.gauss(0,.18),pos[1]+R.gauss(0,.18),gz+.03+R.random()*.2)),v0=v*R.uniform(.1,.8)+d+V((0,0,R.uniform(.5,4.5))),w=V((0,0,0)),t0=t0+R.random()*.05,life=1,k=.4+.0055/sz,g=9.81,size=sz,seed=R.random(),spin=V([R.gauss(0,16) for _ in range(3)]),kind=R.choice((0,1,1,2))),gz+sz*.5,R,rest=2.5,n=1,e=.12,rf=2.)
    for i in range(int(26*mist)):F.append(dict(p0=V((pos[0]+R.gauss(0,.2),pos[1]+R.gauss(0,.2),gz+R.uniform(.1,.6))),v0=v*R.uniform(.1,.6)+V((R.gauss(0,1.2),R.gauss(0,1.2),R.uniform(.2,2.))),w=v*.03,t0=t0+R.random()*.05,life=R.uniform(.7,1.6),k=1.9,g=.7,r0=.15,r1=R.uniform(.45,.95),dens=R.uniform(.6,1.5),seed=R.random()))
    o=[_debris(name+'_雪',A,frames,clock)]
    if F:o.append(_fog(name+'_雪雾',F,frames,clock,_fogmat('特效_撞雪',(.93,.95,.98),1.3),zmin=gz))
    return o
def _pusher(car,frames,sec,side):
    """render script"""
    P=Path(car,frames);nose=2.95 if car.name.startswith('育空') else 2.45
    def fn(f,p,v,h):
        if f>frames:return v,p
        o,a=P.at(f);fw=V((math.sin(a),-math.cos(a),0));sd=V((math.cos(a),math.sin(a),0));q=p-o;x=q.dot(fw);l=q.dot(sd)
        if p.z-o.z<1.25 and abs(l)<1.25 and -3<x<nose+.35:
            cv=(P.at(f+.5)[0]-P.at(f-.5)[0])/max(1e-4,sec(f+.5)-sec(f-.5));s=v.dot(fw);t=cv.dot(fw)
            if s<t:v=v+fw*(t*1.06-s)
            g=1 if(l if abs(l)>.15 else side)>0 else -1;v=v+sd*(g*h*26.)
            if x>nose-.6:p=p+fw*(nose+.35-x)*min(1,h*60)
            else:p=p+sd*(g*(1.25-abs(l)))*min(1,h*40)
        return v,p
    return fn
def knock(what,frame,pos=None,vel=None,seed=1,frames=None,spin=None,clock=None,ground=0.,rot=0.,snow=1.,burst=1.,spill=True,car=None,fire=1.):
    """render script"""
    R=random.Random(seed*977+3);frames=frames or _scn().frame_end;sec=clock or(lambda f:f/30);C=_col();src=D.objects.get(what) if isinstance(what,str) and pos is None else what if not isinstance(what,str) else None
    q0=Euler((0,0,rad(rot))).to_quaternion();sc=V((1,1,1));p0=V(pos) if pos is not None else None;kind=what if src is None else ''
    if isinstance(what,str) and src is None and pos is None:raise ValueError(f'knock：没有叫 {what} 的物体，按种类用要给 pos')
    if src:
        bpy.context.view_layer.update();p0,q0,sc=src.matrix_world.decompose();src.hide_render=src.hide_viewport=True;cn=src.instance_collection.name if src.instance_collection else src.name;kind=next((k for k in('购物车','火桶','锥桶','后视镜') if k in cn),'')
        for c in src.children_recursive:c.hide_render=c.hide_viewport=True
    push=None
    if car:
        cp_=Path(car,frames);o_,a_=cp_.at(frame);sd_=V((math.cos(a_),math.sin(a_),0));l_=(p0-o_).dot(sd_);push=_pusher(car,frames,sec,l_ or R.choice((1,-1)))
        if vel is None:cv=(cp_.at(frame+.5)[0]-cp_.at(frame-.5)[0])/max(1e-4,sec(frame+.5)-sec(frame-.5));vel=cv*R.uniform(1.12,1.28)+sd_*((1 if l_>0 else -1)*R.uniform(1.,2.6)+l_)+V((0,0,R.uniform(2.6,4.2)))
    v=V(vel if vel is not None else(0,-14,3))
    inst=(src.instance_collection if src else D.collections.get({'购物车':'库_购物车'}.get(kind,'-'))) if kind!='火桶' else None;name=f'撞飞_{kind or src.name}_{seed}';out=[];cargo=[]
    if inst:
        lc=D.collections.new(name);lc.instance_offset=inst.instance_offset;o=D.objects.new(name,None);o.instance_type='COLLECTION';o.instance_collection=lc;vs=[]
        for c in inst.objects:
            if kind=='购物车' and spill and c.instance_collection:cargo.append(c);continue
            if '火焰' in c.name:continue
            z=c.copy();lc.objects.link(z)
            if c.type=='MESH':
                M=c.matrix_basis;me=c.data;st=max(1,len(me.vertices)//4000);vs+=[M@me.vertices[i].co for i in range(0,len(me.vertices),st)]
            if c.type=='LIGHT':z.data=c.data.copy();_keys(z.data,'energy',[0,frame,frame+2,frame+9,frame+40],[c.data.energy*x for x in(1,1,1.8,.5,.06)])
    else:
        me=_drum_mesh() if kind=='火桶' else src.data if src else _cone_mesh() if kind=='锥桶' else _mirror_mesh() if kind=='后视镜' else None
        if me is None:raise ValueError(f'knock：这个场景里没有 {what}')
        o=D.objects.new(name,me);vs=[x.co for x in me.vertices][::max(1,len(me.vertices)//4000)]
        if kind=='火桶':vs=_drum(o,frame,q0.inverted()@(-v if v.length>.1 else V((0,1,0))),R,seed,fire)
    C.objects.link(o);o.scale=sc;vs=[V((x.x*sc.x,x.y*sc.y,x.z*sc.z)) for x in vs];pts=_hull(vs);lo=min(x.z for x in vs);hi=max(x.z for x in vs);mid=lambda i:(min(x[i] for x in vs)+max(x[i] for x in vs))/2
    com=V((mid(0),mid(1),lo+(hi-lo)*{'锥桶':.16,'购物车':.48,'火桶':.42}.get(kind,.5)));sp=v.length;dh=v.normalized() if sp>.01 else V((0,-1,0))
    if spin is None:ax=V((0,0,1)).cross(dh);spin=ax*(sp*R.uniform(.25,.5)*(-1 if kind=='锥桶' else 1))+V((R.gauss(0,1.6),R.gauss(0,1.6),R.gauss(0,3.2)))
    soft=dict(锥桶=(.42,.5,16.),购物车=(.28,.42,40.),火桶=(.30,.42,45.),后视镜=(.30,.45,38.)).get(kind,(.30,.5,40.))
    K=_tumble(pts,com,p0,q0,v,V(spin),frame,frames,sec,ground,soft[0],soft[1],soft[2],roll=.8 if kind=='火桶' else 1.4,push=push);_keypose(o,K);out.append(o)
    for i,c in enumerate(cargo):
        z=c.copy();C.objects.link(z);cc=c.instance_collection;bb=[c.matrix_basis@V(b) for m in cc.objects if m.type=='MESH' for b in m.bound_box];org=c.location.copy();q1=q0@c.matrix_basis.to_quaternion();ps=_hull([b-org for b in bb]);ps=[c.matrix_basis.to_quaternion().conjugated()@x for x in ps]
        vv=v*R.uniform(.55,1.0)+V((R.gauss(0,1.5),R.gauss(0,1.5),R.uniform(.5,3.)));cm=sum(ps,V((0,0,0)))/len(ps);_keypose(z,_tumble(ps,cm,p0+q0@org,q1,vv,V([R.gauss(0,5) for _ in range(3)]),frame,frames,sec,ground,.06,.8,14.,roll=7.,push=push));out.append(z)
    cen=p0+q0@com
    if snow>0 and p0.z<ground+.6:out+=_snowkick(name,frame,p0,v,R,frames,sec,clock,ground,int(260*snow),snow)
    if kind=='火桶' and burst>0:
        zp=.70*sc.z;tk=[sec(k[0]) for k in K];top=p0+V((0,0,zp))
        def mouth(t):
            if t<=tk[0]:return p0+q0@V((0,0,zp))
            i=min(len(K)-1,next((j for j,x in enumerate(tk) if x>=t),len(K)-1));return K[i][1]+K[i][2]@V((0,0,zp))
        fd=dh;sd_=V((-fd.y,fd.x,0));thr=lambda a,b,c,u0,u1:fd*(sp*R.uniform(a,b))+sd_*R.gauss(0,c)+V((0,0,R.uniform(u0,u1)))
        out.append(embers(frame,top,v*.95,int(2600*burst),seed,frames,clock,ground,spread=3.6,up=4.,over=5,name=name+'_火星'))

        A=[]
        for i in range(int(150*burst)):
            sz=min(.034,.0065*(1-R.random())**-.62);_bounce(A,dict(p0=top+V((R.gauss(0,.12),R.gauss(0,.12),R.gauss(-.05,.1))),v0=thr(.55,1.08,1.9,-.5,4.2),w=V((0,0,0)),t0=sec(frame+R.random()*2.5),life=1,k=.35+.0035/sz,g=9.81,size=sz,seed=R.random(),spin=V([R.gauss(0,12) for _ in range(3)]),kind=R.randrange(4)),ground+sz*.45,R,rest=4.,n=2,e=.22)
        out.append(_debris(name+'_炭',A,frames,clock,_coal(),_coalmeshes()))

        A=[]
        for i in range(int(900*burst)):
            sz=.0012+.0042*R.random()**3;vt=R.uniform(.5,1.4);A.append(dict(p0=top+V([R.gauss(0,.15) for _ in range(3)]),v0=thr(.2,1.,1.6,0,4.),w=fd*(sp*.03)+V((R.gauss(0,.25),R.gauss(0,.25),R.uniform(-.1,.7))),t0=sec(frame+R.random()*5),life=R.uniform(1.,3.),k=9.81/vt*.5,g=.35,size=sz,seed=R.random(),spin=V([R.gauss(0,7) for _ in range(3)]),kind=0))
        out.append(_debris(name+'_灰片',A,frames,clock,_ashmat()))

        F=[]
        for i in range(int(110*burst)):
            u=R.random();F.append(dict(p0=top+V((R.gauss(0,.14),R.gauss(0,.14),R.gauss(0,.12))),v0=thr(.12,.95,1.2,-.2,2.8),w=fd*(sp*.03)+V((0,0,.35)),t0=sec(frame+R.random()**1.5*9),life=R.uniform(.9,2.6),k=2.2,g=.05,r0=.07+.06*u,r1=R.uniform(.28,.95),dens=R.uniform(.25,1.5),seed=R.random()))
        out.append(_fog(name+'_灰烟',F,frames,clock,_fogmat('特效_灰烟',(.42,.39,.36),3.2,.72),voxel=.045,zmin=ground,wob=.55,wscale=2.2))

        fF=[];_flame(R,fF,mouth,sec(0)-1.3,tk[0],lambda t:V((.2*noise.noise(V((t*.6,seed,1))),.2*noise.noise(V((t*.5,seed,5))),0)));out.append(_firefog(name+'_火',fF,frames,clock))
        F=[]
        for i in range(int(70*burst)):
            u=R.random();F.append(dict(p0=top+V([R.gauss(0,.07) for _ in range(3)]),v0=thr(.45,1.,1.5*u+.3,.2,3.2),w=fd*(sp*.12)+V((0,0,.8)),t0=sec(frame+R.random()*2.2),life=R.uniform(.10,.17+.16*u),k=3.,g=0.,r0=.055+.05*u,r1=.05+.17*u,dens=1.5-1.1*u,seed=R.random()))
        out.append(_fog(name+'_火团',F,frames,clock,_firemat('特效_火团',9.),voxel=.022,zmin=-9.,wob=.34,wscale=4.5,wspeed=4.))
        l=D.objects.new(name+'_闪',D.lights.new(name+'_闪','POINT'));C.objects.link(l);l.visible_camera=False;l.data.color=(1,.30,.055);l.data.shadow_soft_size=.10;kf=[(0,mouth(0)+V((0,0,.35)))]+[(k[0],mouth(sec(k[0]))+V((0,0,.12)))for k in K]
        for i in range(3):_keys(l,'location',[k[0] for k in kf],[k[1][i] for k in kf],i)
        fs=list(range(0,frames+2));e0=55.*fire;_keys(l.data,'energy',fs,[e0*(1+.4*noise.noise(V((sec(f)*7.,seed,0)))+.25*noise.noise(V((sec(f)*17.,seed,4)))) if f<frame else e0*1.5*math.exp(-(f-frame)/4.5) for f in fs]);out.append(l)
    if kind=='后视镜' and burst>0:
        A=[]
        for i in range(int(130*burst)):sz=.003+.012*R.random()**2.5;_bounce(A,dict(p0=cen+V((R.gauss(0,.08),R.gauss(0,.05),R.gauss(0,.12))),v0=v*R.uniform(.1,.9)+V((R.gauss(0,1.6),R.gauss(0,1.6),R.gauss(.6,1.4))),w=V((0,0,0)),t0=sec(frame),life=1,k=.4+.004/sz,g=9.81,size=sz,seed=R.random(),spin=V([R.gauss(0,22) for _ in range(3)]),kind=0),ground+.004,R,rest=4,n=1)
        out.append(_debris(name+'_碎镜',A,frames,clock,_glassmat()))
    print(f'# knock {name}: 落在 {[round(x,1) for x in K[-1][1]]}');return out
def _coal():
    m,g=_mat('特效_炭')
    if g:
        a=g('ShaderNodeAttribute',{},'Fac',attribute_name='age');sd=g('ShaderNodeAttribute',{},'Fac',attribute_name='seed');p=g('ShaderNodeTexCoord',{},'Object');pt=g('ShaderNodeNewGeometry',{},'Pointiness');n=g('ShaderNodeTexNoise',{'Vector':p,'Scale':55.,'Detail':4.});cr=g('ShaderNodeTexVoronoi',{'Vector':p,'Scale':75.},'Distance',feature='DISTANCE_TO_EDGE')
        k=g.m('MINIMUM',g.ramp(pt,.505,.60)*g.ramp(n,.36,.60)+g.ramp(cr,.06,.0)*g.ramp(n,.50,.64),1.)*g.ramp(sd,.25,.7,.08,1.)*(1.-a*.75);bp=g('ShaderNodeBump',{'Height':n,'Strength':.7,'Distance':.003},'Normal')
        ash=g.ramp(n,.56,.72)*.5;c=g('ShaderNodeMix',{'Factor':ash,'A':(.008,.007,.0065,1),'B':(.13,.12,.11,1)},'Result',data_type='RGBA')
        g('ShaderNodeOutputMaterial',{0:g('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.82,'Specular IOR Level':.25,'Normal':bp,'Emission Color':(1.,.10,.008,1),'Emission Strength':k*7.})})
    return m
def _ashmat():
    m,g=_mat('特效_灰片')
    if g:
        s=g('ShaderNodeAttribute',{},'Fac',attribute_name='seed');c=g('ShaderNodeMix',{'Factor':g.m('POWER',s,2.),'A':(.02,.018,.017,1),'B':(.36,.34,.32,1)},'Result',data_type='RGBA')
        g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:.35,1:g('ShaderNodeBsdfDiffuse',{0:c}),2:g('ShaderNodeBsdfTranslucent',{0:c})})})
    return m
def _coalmeshes():
    """render script"""
    import bmesh
    out=[]
    for i,sq in enumerate(((1.7,.7,.6),(1.,.9,.7),(1.3,1.,.5),(2.4,.55,.45))):
        n=f'特效_炭块{i}';o=D.objects.get(n)
        if not o:
            bm=bmesh.new();bmesh.ops.create_cube(bm,size=1.6);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=9,use_grid_fill=True);R=random.Random(60+i);cut=[(V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized(),R.uniform(.62,.95)) for _ in range(6)]
            for v in bm.verts:
                c=v.co.copy()
                for d,h in cut:c-=d*max(0,c.dot(d)-h)
                c*=1+.10*noise.noise(c*2.5+V((i*9,0,0)))+.07*abs(noise.noise(c*6+V((0,i*9,0))));v.co=V((c.x*sq[0],c.y*sq[1],c.z*sq[2]))
            me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.materials.append(_coal());o=D.objects.new(n,me);_col().objects.link(o);o.hide_render=o.hide_viewport=True
        out.append(o)
    return out
def _drummat():
    """render script"""
    m,g=_mat('特效_烧桶')
    if g:
        uv=g('ShaderNodeUVMap');u,v,_=g.sep(uv);p=g.xyz(g.m('COSINE',u*math.tau)*.29,g.m('SINE',u*math.tau)*.29,v*.88);N=lambda sc,d,off=0.:g('ShaderNodeTexNoise',{'Vector':p+(off,0.,0.),'Scale':sc,'Detail':d,'Roughness':.62},'Fac')
        big=N(4.,6.);fine=N(38.,5.,3.);run=g('ShaderNodeTexNoise',{'Vector':p*(1.,1.,.09),'Scale':26.,'Detail':4.},'Fac');mix=lambda f,a,b:g('ShaderNodeMix',{'Factor':f,'A':a,'B':b},'Result',data_type='RGBA')
        rust=mix(g.ramp(fine,.35,.68),(.050,.018,.007,1),(.21,.078,.022,1));rust=mix(g.ramp(run,.5,.72)*.7,rust,(.028,.014,.009,1));left=g.ramp(v+(big-.5)*.7,.52,.36)*g.ramp(fine,.62,.50);c=mix(left,rust,(.022,.045,.055,1));burnt=g.ramp(v+(big-.5)*.45,.62,.86);c=mix(burnt*.9,c,(.030,.028,.030,1));c=mix(burnt*g.ramp(fine,.55,.70)*.75,c,(.20,.18,.165,1))
        ro=.80-left*.38-g.ramp(run,.55,.7)*.15+burnt*.05;bp=g('ShaderNodeBump',{'Height':fine*.6+big*.6+left*.35,'Strength':.55,'Distance':.0022},'Normal')
        hu=g.m('ABSOLUTE',g.m('FRACT',u*9.)-.5)/9.*1.82;hv=g.m('ABSOLUTE',v-.13)*.88;hole=g.ramp(g.m('SQRT',hu*hu+hv*hv),.0165,.0135);lv=g('ShaderNodeAttribute',{},'Fac',attribute_name='fire',attribute_type='OBJECT')
        inn=g('ShaderNodeAttribute',{},'Fac',attribute_name='里面');c=mix(g.m('MAXIMUM',hole,inn*.85),c,(.010,.008,.007,1));em=(hole*g.ramp(fine,.3,.7,.3,1.)*3.2+inn*g.ramp(v,.80,.45)*.55*g.ramp(big,.35,.65))*lv
        g('ShaderNodeOutputMaterial',{0:g('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':ro,'Metallic':burnt*.25,'Normal':bp,'Emission Color':(1.,.15,.015,1),'Emission Strength':em})})
    return m
def _drum_mesh():
    me=D.meshes.get('特效_油桶')
    if me:return me
    H=.88;R_=.288;nc=144;pr=[];st=70
    rib=lambda z:.010*sum(math.exp(-((z-c)/.013)**2) for c in(.31*H/.88,.59*H/.88))+.0022*sum(math.exp(-((z-c)/.008)**2) for c in(.10,.20,.42,.50,.70,.80))
    pr.append((.001,.018,0));pr+=[(R_*k/6,.018,0) for k in range(1,6)]+[(R_-.006,.018,0),(R_-.002,.004,0),(R_+.005,0,0),(R_+.009,.006,0),(R_+.005,.014,0)]
    for i in range(st+1):z=.02+(H-.04)*i/st;pr.append((R_+rib(z),z,0))
    for a in range(9):t=math.pi*(1.25-1.5*a/8);pr.append((R_+.003+.0085*math.cos(t+math.pi*.0)*-1,H-.008+.0085*math.sin(t),0))
    for i in range(24):z=H-.015-(H-.09)*i/23;pr.append((R_-.0035+rib(z)*.8,z,1))
    rows=[[V((r*math.cos(b/nc*math.tau),r*math.sin(b/nc*math.tau),z)) for b in range(nc)] for r,z,_ in pr];me=_gridmesh('特效_油桶',rows,False,_drummat(),True)
    uv=me.uv_layers.new(name='UVMap');VS=me.vertices
    for q in me.polygons:
        ks=[(vi%nc)/nc for vi in q.vertices];wrap=max(ks)-min(ks)>.5
        for li,vi,k in zip(q.loop_indices,q.vertices,ks):uv.data[li].uv=(k+(1 if wrap and k<.5 else 0),VS[vi].co.z/H)
    at=me.attributes.new('里面','FLOAT','POINT');at.data.foreach_set('value',[float(pr[i//nc][2]) for i in range(len(VS))]);return me
def _drum(o,frame,away,R,seed,fire):
    """render script"""
    o.data=me=o.data.copy();o.shape_key_add(name='好的',from_mix=False);sk=o.shape_key_add(name='压瘪',from_mix=False);a=V((away.x,away.y,0)).normalized();t=V((-a.y,a.x,0));out=[];H=.88;zc=.50+R.uniform(-.04,.05);tw=R.uniform(-.25,.25)
    for i,v in enumerate(me.vertices):
        c=v.co;x,y,z=c.dot(a),c.dot(t),c.z;h=(z-zc-tw*y)/.24;w=math.exp(-abs(h)**2.4);d=.30*w
        lim=.288-d;f=0.
        if x>lim:
            ov=x-lim;fold=abs(noise.noise(V((y*7.+seed,z*11.,0.))))*.045+abs(noise.noise(V((y*17.,z*23.+seed,3.))))*.014;f=min(1,ov/.05);x=lim+ov*.10-fold*f+.02*f
        y*=1+.26*w*(1 if abs(y)>.02 else 1)*(1-.35*f)
        r=_ease((z-.60)/.28);x*=1-.30*r;y*=1+.16*r;x+=-.055*r+.018*noise.noise(V((y*8,seed,z*4)))*r;z-=.050*r*(x+.29)/.58+.030*w;x-=.10*_ease((z-.45)/.45)*1.0
        q=noise.noise_vector(V((c.x*5+seed,c.y*5,c.z*6)))*.010+noise.noise_vector(V((c.x*15,c.y*15+seed,c.z*15)))*.0035;p=a*x+t*y+V((0,0,z))+q*(.4+.6*max(w,r));sk.data[i].co=p;out.append(p)
    _keys(me.shape_keys,'key_blocks["压瘪"].value',[0,frame-1,frame,frame+1,frame+3],[0,0,.55,.93,1]);o['fire']=float(fire);_keys(o,'["fire"]',[0,frame,frame+3,frame+30],[fire,fire,fire*.7,fire*.12])
    return out[::max(1,len(out)//4000)]

def _petalobj():
    import s15kit as K
    o=D.objects.get('特效_花瓣')
    if not o:o=D.objects.new('特效_花瓣',K.petal_mesh());_col().objects.link(o);o.hide_render=o.hide_viewport=True
    return o
def petals_on_snow(spots,frames=None,n=8,spread=.45,seed=1,ground=0.,size=1.25,clock=None):
    """render script"""
    frames=frames or _scn().frame_end;R=random.Random(seed*13+1);P=[];s0=(clock(-2) if clock else -.1)
    for x,y in spots:
        for _ in range(n):P.append(dict(p0=V((x+R.gauss(0,spread),y+R.gauss(0,spread*1.4),ground+.008)),v0=V((0,0,0)),w=V((0,0,0)),t0=s0,life=1e4,k=1.,g=0.,size=size*R.uniform(.8,1.15),seed=R.random(),spin=V((0,0,0)),kind=0,flat=1.))
    return _debris('雪上花瓣',P,frames,clock,None,[_petalobj()])
def drop_roses(root,frames,n=12,f0=None,f1=None,at=None,tail=(0.,3.92,.72),seed=1,petals=4,clock=None,ground=None,size=1.4,make=None):
    """render script"""
    import s15kit as KT
    R=random.Random(seed*51+9);path=Path(root,frames);sec=clock or(lambda f:f/30);gz=path.at(0)[0].z if ground is None else ground;f0=1 if f0 is None else f0;f1=frames-20 if f1 is None else f1
    at=at or[f0+(f1-f0)*(i+.5+R.uniform(-.33,.33))/n for i in range(n)];out=[];P=[];gust=lambda f,p:_air([(path.at(f)[0],(path.at(f+.5)[0]-path.at(f-.5)[0])/max(1e-4,sec(f+.5)-sec(f-.5)),0)],f,sec(max(0,f)),p)*.45;S_=[]
    for i,f in enumerate(at):
        f=int(round(f));o=make(i) if make else KT.rose(R.randrange(4),f'掉落玫瑰_{i}');o.scale=o.scale if make else(size,)*3;vs=[V((x.co.x*o.scale.x,x.co.y*o.scale.y,x.co.z*o.scale.z)) for x in o.data.vertices][::max(1,len(o.data.vertices)//2000)];pts=_hull(vs);com=sum(vs,V((0,0,0)))/len(vs)
        c=V((tail[0]+R.uniform(-.35,.35),tail[1],tail[2]+R.uniform(-.1,.12)));p=path.world(f,c);v=(path.world(f+.5,c)-path.world(f-.5,c))/max(1e-4,sec(f+.5)-sec(f-.5));q=Euler((R.uniform(-.5,.5),R.uniform(-3,3),path.at(f)[1]+R.uniform(-.7,.7)+math.pi*R.randrange(2))).to_quaternion()
        K=_tumble(pts,com,p-q@com,q,v*.93+V((R.gauss(0,.5),R.gauss(0,.5),R.uniform(.2,1.2))),V([R.gauss(0,5) for _ in range(3)]),f,frames,sec,gz-.006,.34,.6,7.5,roll=5.,air=gust);_keypose(o,K);_hide(o,f);out.append(o);L=K[-1][1]+K[-1][2]@com;S_.append((round(L.x,1),round(L.y,1)))
        for _ in range(petals):
            a=R.random();kk=K[min(len(K)-1,int(a*a*14))];pp=kk[1]+kk[2]@com;vv=(K[min(len(K)-1,int(a*a*14)+1)][1]-kk[1])*30/(1 if not clock else 1);vt=R.uniform(1.1,1.7)
            _bounce(P,dict(p0=V((pp.x,pp.y,max(pp.z,gz+.05))),v0=vv*.6+V((R.gauss(0,.9),R.gauss(0,.9),R.uniform(.3,2.))),w=v*.03+V((R.gauss(0,.3),R.gauss(0,.3),0)),t0=sec(kk[0]),life=1,k=9.81/vt,g=9.81,size=R.uniform(1.,1.35),seed=R.random(),spin=V([R.gauss(0,9) for _ in range(3)]),kind=0),gz+.008,R,rest=0,n=0)
            e=P[-1];qq,_v=_fly(e,e['life']);qq.z=gz+.008;P.append(dict(e,p0=qq,t0=e['t0']+e['life'],v0=V((0,0,0)),w=V((0,0,0)),g=0.,k=1.,life=1e4,flat=1.))
    if P:out.append(_debris('掉落花瓣',P,frames,clock,None,[_petalobj()]))
    print('# drop_roses:',list(zip([int(round(f)) for f in at],S_)));return out

def steam_vents(cars,frames,spots=None,cam=None,near=38.,amount=1.,wind=(.35,.12),seed=1,clock=None,height=1.):
    """render script"""
    R=random.Random(seed*19+4);cars=cars if isinstance(cars,(list,tuple)) else[cars];PS=[Path(c,frames) for c in cars];sec=clock or(lambda f:f/30);F=[]
    if spots is None:
        tr=[p for p,_ in(Path(cam,frames) if cam else PS[0]).tab[::5]];q=[o.matrix_world.translation for o in D.objects if o.name.startswith('井盖')];q=sorted((min((p-t).to_2d().length for t in tr),p.x,p.y) for p in q);spots=[(x,y) for d,x,y in q if d<near][:6]
    fps=max(1,round(1/max(1e-3,(sec(1)-sec(0))*30)))
    SC=[(f/2,sec(f/2),[(P.at(f/2)[0],(P.at(f/2+.5)[0]-P.at(f/2-.5)[0])/max(1e-4,sec(f/2+.5)-sec(f/2-.5)),0) for P in PS]) for f in range(0,2*frames+3)];end=SC[-1][1]
    for x,y in spots:
        hit=[(ts,cs) for ff,ts,cs in SC if any((c[0]-V((x,y,c[0].z))).length<5.5 and c[1].length>3 for c in cs)];t=SC[0][1]-4.;t1=min((h[0] for h in hit),default=1e9)
        while t<end:
            t+=R.expovariate(13*amount);a=R.uniform(0,6.28);r=.26*R.random()**.5;L=R.uniform(2.2,4.2)*height**.5
            p=dict(p0=V((x+r*math.cos(a),y+r*math.sin(a),.02)),v0=V((R.gauss(0,.12),R.gauss(0,.12),R.uniform(.9,1.7)*height)),w=V((wind[0]*R.uniform(.5,1.5),wind[1]+R.gauss(0,.12),.42*height)),t0=t,life=L,k=1.3,g=0.,r0=.10,r1=R.uniform(.42,.80),dens=R.uniform(.55,1.2),seed=R.random(),tb=0.,lt=L)
            if hit:
                tg=max(t1+R.uniform(0,.06),t+.02)
                for ts,cs in hit:
                    if ts<tg or ts>t+L:continue
                    T=ts-t;q0,v=_fly(p,T);u=_air(cs,0,ts,q0)
                    if u.length>2.5:
                        U=T/L;l2=max(T+.05,R.uniform(.9,1.7)/(1-U*.6));p2=dict(p,p0=q0,v0=u*R.uniform(.7,1.3)+V((R.gauss(0,1.2),R.gauss(0,1.2),R.uniform(0,1.4))),t0=ts,k=1.5,life=l2*(1-U),tb=U*l2,lt=l2,r1=p['r1']*1.7);p['life']=T;F.append(p);p=p2
                        break
            F.append(p)
    if not F:return[]
    o=_fog('井盖白汽',F,frames,clock,_fogmat(f'特效_白汽{amount:.1f}',(.95,.96,.97),1.7,.45),voxel=.06,zmin=.0,wob=.5,wscale=1.6,wspeed=.7,rise=.8);print(f'# steam_vents: {len(spots)} 处 {[(round(x,1),round(y,1)) for x,y in spots]}');return[o]

def _firemat(name='特效_火',power=22.):
    m,g=_mat(name)
    if g:
        d=g('ShaderNodeAttribute',{},'Fac',attribute_name='density');p=g('ShaderNodeTexCoord',{},'Object');tm=g('ShaderNodeValue');S_=tm.o
        c=S_.driver_add('default_value').driver;c.type='SCRIPTED';c.expression='frame/30'
        n=g('ShaderNodeTexNoise',{'Vector':p*(1.,1.,.42)-g.xyz(0.,0.,tm*1.15),'W':tm*1.2,'Scale':8.5,'Detail':2.5,'Distortion':.5},noise_dimensions='4D');k=d*g.ramp(n,.40,.62,.0,1.35)
        cr=g('ShaderNodeValToRGB',{0:k});e=cr.n.color_ramp.elements;e[0].position=.02;e[0].color=(1.,.055,.003,1);e[1].position=1.;e[1].color=(1.,.52,.14,1);x=e.new(.5);x.color=(1.,.19,.018,1)
        v=g('ShaderNodeVolumePrincipled',{'Color':(.05,.03,.02,1),'Density':k*.5,'Emission Color':cr,'Emission Strength':g.m('POWER',g.m('MAXIMUM',k,0.),1.9)*power,'Density Attribute':''});t=m.node_tree;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(v.o,o.inputs['Volume'])
    return m
def _flame(R,F,p,t0,t1,lean,vel=None,rate=85.,k=1.):
    """render script"""
    t=t0
    while t<t1:
        t+=R.expovariate(rate);u=lean(t);q=p(t);bv=vel(t) if vel else V((0,0,0));a=R.uniform(0,6.28);r=.21*R.random()**.5;c=1-r/.26
        F.append(dict(p0=q+V((r*math.cos(a),r*math.sin(a),0)),v0=V((-r*math.cos(a)*.9,-r*math.sin(a)*.9,.7))+u*.6+bv*.9,w=u+bv*.15+V((0,0,R.uniform(1.3,2.3)*(.6+.6*c)/(1+u.length*.25))),t0=t,life=R.uniform(.28,.62)*(.6+.7*c)*k,k=5.,g=0.,r0=R.uniform(.12,.18),r1=.035,dens=R.uniform(.7,1.25),seed=R.random()))
def _firefog(name,F,frames,clock):return _fog(name,F,frames,clock,_firemat(),voxel=.028,zmin=-9.,wob=.30,wscale=3.4,wspeed=1.6,rise=1.4)
def barrel_fire(frames,cars=(),cam=None,near=40.,amount=1.,seed=1,clock=None,max_n=10,spots=None):
    """render script"""
    cars=cars if isinstance(cars,(list,tuple)) else[cars];PS=[Path(c,frames) for c in cars];sec=clock or(lambda f:f/30);R=random.Random(seed*7+2);F=[];E=[]
    tr=[p for p,_ in(Path(cam,frames).tab if cam else PS[0].tab)[::5]] if cam or PS else[V((0,0,0))];L=[]
    for o in D.objects:
        if o.instance_collection and o.instance_collection.name.startswith('库_火桶') and not o.hide_render:d=min((o.matrix_world.translation-t).to_2d().length for t in tr);L.append((d,o.name,o))
    L=[(V((*o.matrix_world.translation[:2],.80+o.matrix_world.translation.z)),o) for d,_,o in sorted(L,key=lambda x:x[:2]) if d<near][:max_n]+[(V(p),None) for p in spots or()]
    s0=sec(0);end=sec(frames+1);DT=1/60
    for i,(p,o) in enumerate(L):
        gs=_gusts(PS,frames,sec,V((p.x,p.y,0)),9)
        def lean(t):
            u=V((.22*noise.noise(V((t*.6,i,1))),.22*noise.noise(V((t*.5,i,5))),0))
            for tc,a,d in gs:
                x=t-tc
                if x>0:u+=d*(a*6.*math.exp(-x/.45)*min(1,x*12))
            return u
        if o:
            src=o.instance_collection;lc=D.collections.new(o.name+'_火');lc.instance_offset=src.instance_offset;fs=list(range(0,frames+2))
            for q in src.objects:
                if '火焰' in q.name:continue
                z=q.copy();lc.objects.link(z)
                if q.type=='LIGHT':
                    z.data=q.data.copy();fl=[1+.42*noise.noise(V((sec(f)*7.,i*9.1,0)))+.28*noise.noise(V((sec(f)*17.,i*9.1,4)))-.45*min(1,lean(sec(f)).length/6) for f in fs];_keys(z.data,'energy',fs,[q.data.energy*max(.25,x) for x in fl])
                    for a in(0,1):_keys(z,'location',fs,[q.location[a]+.07*noise.noise(V((sec(f)*6.,i*3.,a*5.+1))) for f in fs],a)
            o.instance_collection=lc
        _flame(R,F,lambda t,p=p:p,s0-1.3,end,lean,rate=85*amount)
        t=s0-2.
        while t<end:
            u=lean(t);t+=R.expovariate(9*amount*(1+u.length*3));u=lean(t);E.append(dict(p0=p+V((R.gauss(0,.12),R.gauss(0,.12),.15)),v0=V((R.gauss(0,.5),R.gauss(0,.5),R.uniform(1.4,3.4)))+u*R.uniform(.5,1.2),w=V((R.gauss(.2,.35),R.gauss(0,.35),R.uniform(.5,1.5)))+u*.25,t0=t,life=R.uniform(.5,2.),k=1.6,g=0.,size=.0011+.0017*R.random()**4,seed=R.random(),spin=V((0,0,0)),kind=0))
    if not F:return[]
    out=[_firefog('桶火',F,frames,clock),_debris('桶火星',E,frames,clock,_ember(),[_sparkmesh()],streak=1/420)];print(f'# barrel_fire: {len(L)} 只');return out

def sparks_line(frames,emit,seed=1,rate=2600.,speed=9.,clock=None,ground=0.,cone=.30,walls=None,size=1.,light=260.):
    """render script"""
    sec=clock or(lambda f:f/30);R=random.Random(seed*5+1);P=[];LK={}
    for h in range(0,2*frames+2):
        f=h/2;dt=(sec(f+.5)-sec(f));em=emit(f) or[]
        for j,(p,d,a) in enumerate(em):
            p,d=V(p),V(d).normalized();LK.setdefault(j,[]).append((f,p,a*R.uniform(.55,1.3)));n=rate*dt*a*R.uniform(.5,1.5);n=int(n)+(R.random()<n%1)
            for _ in range(n):
                b=R.random();v=(d+V((R.gauss(0,1),R.gauss(0,1),R.gauss(.25,1)))*cone*(.4+R.random())).normalized()*speed*R.uniform(.35,1.35)
                q=dict(p0=p+V((R.gauss(0,.01),R.gauss(0,.05),R.gauss(0,.03))),v0=v,w=V((0,0,0)),t0=sec(f)+R.random()*dt,life=1.,k=.7+R.random()*1.5,g=9.81,size=(.0009+.0022*b**6)*size,seed=R.random(),spin=V((0,0,0)),kind=0);tm=.12+.85*R.random()**1.7
                if walls:
                    for wx,sg in((walls[0],-1),(walls[1],1)):
                        T=0
                        while T<tm:
                            T+=.012
                            if (_fly(q,T)[0].x-wx)*sg>0:break
                        if T<tm:
                            qq,vv=_fly(q,T);qq.x=wx-sg*.004;q['life']=T;P.append(q);q=dict(q,p0=qq,v0=V((-vv.x*.4,vv.y*.7,vv.z*.7)),t0=q['t0']+T);tm-=T;break
                _bounce(P,q,ground+.003,R,tmax=max(.03,tm),rest=0,n=2,e=.5)
    if not P:return[]
    out=[_debris('刮火花',P,frames,clock,_ember(),[_sparkmesh()],streak=1/300)]
    for j,K in(LK.items() if light else()):
        l=D.objects.new(f'刮火花灯{j}',D.lights.new('刮火花灯','POINT'));_col().objects.link(l);l.visible_camera=False;l.data.color=(1,.58,.24);l.data.shadow_soft_size=.08;fs=[k[0] for k in K]
        for i in range(3):_keys(l,'location',fs,[k[1][i] for k in K],i)
        on={k[0]:k[2] for k in K};al=[x/2 for x in range(0,2*frames+3)];_keys(l.data,'energy',al,[light*on.get(x,0.) for x in al]);out.append(l)
    print(f'# sparks_line: {len(P)} 段');return out

class _Road:
    """render script"""
    def __init__(s,ground=0.,road=None):
        s.g=ground;s.t=None;o=road or D.objects.get('P_近景路面')
        if o:
            from mathutils.bvhtree import BVHTree
            bpy.context.view_layer.update();s.t=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get());s.me=o.data;s.sn=o.data.attributes.get('雪')
    def z(s,x,y):
        if s.t:
            h=s.t.ray_cast(V((x,y,3.)),V((0,0,-1)))
            if h[0]:s.hit=h;return h[0].z
        s.hit=None;return s.g
    def snow(s):
        if s.hit and s.sn:return s.sn.data[s.me.polygons[s.hit[2]].vertices[0]].value
        return .5
def _campath(cam,frames):
    return [p for p,_ in Path(cam,frames).tab[::4]] if cam else[]
def _icemat():
    m,g=_mat('特效_冰碴')
    if g:
        geo=g('ShaderNodeNewGeometry',{},'Position');e=g('ShaderNodeAttribute',{},'Fac',attribute_name='边');sd=g('ShaderNodeAttribute',{},'Fac',attribute_name='色');n=g('ShaderNodeTexNoise',{'Vector':geo,'Scale':60.,'Detail':5.,'Roughness':.65},'Fac');n2=g('ShaderNodeTexNoise',{'Vector':geo,'Scale':420.,'Detail':2.},'Fac');mix=lambda f,a,b:g('ShaderNodeMix',{'Factor':f,'A':a,'B':b},'Result',data_type='RGBA')
        c=mix(g.ramp(sd+(n-.5)*.7,.15,.9),(.085,.072,.060,1),(.55,.58,.61,1));c=mix(g.ramp(n2,.60,.70)*g.ramp(n,.42,.60)*.85,c,(.020,.016,.012,1))
        wet=g.ramp(e,.75,.15);c=mix(wet*.65,c,(.022,.020,.018,1));bp=g('ShaderNodeBump',{'Height':n*.7+n2*.3,'Strength':.45,'Distance':.0025},'Normal')
        b=g('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':g.ramp(n,.35,.65,.10,.46)*(1.-wet*.7)+.02,'IOR':1.31,'Subsurface Weight':.55,'Subsurface Radius':(1.,.9,.8),'Subsurface Scale':.012,'Transmission Weight':g.ramp(sd,.45,.85,.0,.45)*(1.-wet),'Normal':bp})
        a=g.ramp(e+(n-.5)*.35,.02,.30);g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:a,1:g('ShaderNodeBsdfTransparent'),2:b})})
    return m
def _soup(name,VS,FS,attrs,mat,uvs=None):
    import itertools
    me=D.meshes.new(name);me.from_pydata(VS,[],FS);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(FS))
    for k,v in attrs.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
    o=D.objects.new(name,me);_col().objects.link(o);return o
def _tracks(cars,frames):
    """render script"""
    T=[]
    for c in cars:
        P=Path(c,frames);W=_wheels(c);k=max(abs(w.x) for w in W)
        for s in(-k,k):
            L=[];f=0.
            while f<=frames:
                q=P.world(f,V((s,0,0)))
                if not L or (q-L[-1]).to_2d().length>.03:L.append(q)
                f+=.25
            if len(L)>3:T.append(L)
    return T
def slush(y0,y1,cam=None,cars=(),frames=None,x=(-5.6,5.6),density=1.,seed=1,ground=0.,near=11.,road=None):
    """render script"""
    frames=frames or _scn().frame_end;R=random.Random(seed*71+3);RD=_Road(ground,road);cp=_campath(cam,frames);cars=cars if isinstance(cars,(list,tuple)) else[cars];ya,yb=min(y0,y1),max(y0,y1);VS=[];FS=[];E=[];C=[]
    for o in D.objects:
        if o.name.startswith('P_冰碴'):o.hide_render=o.hide_viewport=True
    tr=[(q.x,q.y) for L in _tracks(cars,frames) for q in L[::8] if ya<q.y<yb];ar=(x[1]-x[0])*(yb-ya);d2=lambda px,py:min((((c.x-px)**2+(c.y-py)**2+c.z**2)**.5 for c in cp),default=3.)
    def spot():
        if tr and R.random()<.55:q=R.choice(tr);return q[0]+R.choice((1,-1))*(.19+abs(R.gauss(0,.13))),q[1]+R.uniform(-.2,.2)
        if cl and R.random()<.6:q=R.choice(cl);return q[0]+R.gauss(0,.22),q[1]+R.gauss(0,.35)
        return R.uniform(*x),R.uniform(ya,yb)
    cl=[(R.uniform(*x),R.uniform(ya,yb)) for _ in range(int(ar*.35)+2)]
    def slab(px,py,r,h,nr,nc,rough):
        """render script"""
        base=len(VS);a0=R.uniform(0,6.28);el=R.uniform(.55,1.);sd=R.uniform(0,90);tone=R.random();out=[];zc=RD.z(px,py) if r<.03 else None
        for i in range(nr+1):
            t=i/nr
            for j in range(nc if i else 1):
                a=j/nc*math.tau;ol=1+.34*noise.noise(V((math.cos(a)*1.3,math.sin(a)*1.3,sd)))+.20*noise.noise(V((math.cos(a)*3.3,math.sin(a)*3.3,sd+7)));rr=r*t*ol;ux,uy=rr*math.cos(a),rr*math.sin(a)*el;X=px+ux*math.cos(a0)-uy*math.sin(a0);Y=py+ux*math.sin(a0)+uy*math.cos(a0)
                z=zc if zc is not None else RD.z(X,Y);top=h*(1-t**rough)**.6*(.72+.75*abs(noise.noise(V((X*(.9/r),Y*(.9/r),sd))))+.18*noise.noise(V((X*90,Y*90,sd))));VS.append((X,Y,z+top-.0012*(t>.98)+.0004));E.append(min(1.,(1-t)*3.2));C.append(tone)
        for j in range(nc):FS.append((base,base+1+j,base+1+(j+1)%nc))
        for i in range(1,nr):
            p,q=base+1+(i-1)*nc,base+1+i*nc
            for j in range(nc):k=(j+1)%nc;FS.append((p+j,q+j,q+k,p+k))
    n=0;want=int(min(9000,ar*95*density))
    for _ in range(want*3):
        if n>=want:break
        px,py=spot();d=d2(px,py)
        if not(x[0]<px<x[1] and ya<py<yb) or R.random()>(1. if d<near*.5 else max(.04,1.5-d/near)):continue
        r=min(.026,.0030*(1-R.random())**-.60);slab(px,py,r,r*R.uniform(.16,.34),3 if r<.008 else 5,9 if r<.008 else 16,R.uniform(2.,5.));n+=1
    m=0;want=int(min(700,ar*3.6*density))
    for _ in range(want*3):
        if m>=want:break
        px,py=spot();d=d2(px,py)
        if not(x[0]<px<x[1] and ya<py<yb) or R.random()>max(.10,1.4-d/near/1.3):continue
        r=min(.30,.045*(1-R.random())**-.55);slab(px,py,r,min(.020,.004+r*R.uniform(.03,.075)),13 if d<near else 7,44 if d<near else 22,R.uniform(1.6,3.));m+=1
    o=_soup('近地冰碴',VS,FS,{'边':E,'色':C},_icemat());print(f'# slush: 冰碴 {n}，脏雪 {m}，{len(VS)//1000} 千点');return o
def _watermat():
    """render script"""
    m,g=_mat('特效_积水')
    if g:
        p=g('ShaderNodeNewGeometry',{},'Position');e=g('ShaderNodeAttribute',{},'Fac',attribute_name='边');n=g('ShaderNodeTexNoise',{'Vector':p,'Scale':9.,'Detail':3.},'Fac');n2=g('ShaderNodeTexNoise',{'Vector':p,'Scale':46.,'Detail':3.},'Fac')
        bp=g('ShaderNodeBump',{'Height':n*.7+n2*.12,'Strength':.10,'Distance':.02},'Normal');fr=g('ShaderNodeFresnel',{'IOR':1.33,'Normal':bp});gl=g('ShaderNodeBsdfAnisotropic',{'Color':(1,1,1,1),'Roughness':g.ramp(n2,.55,.75,.012,.06),'Normal':bp});scum=g.ramp(n2,.64,.72)*g.ramp(n,.50,.62)*.6
        body=g('ShaderNodeMixShader',{0:scum*.6,1:g('ShaderNodeBsdfTransparent',{0:(.36,.33,.30,1)}),2:g('ShaderNodeBsdfDiffuse',{0:(.10,.085,.07,1)})});w=g('ShaderNodeMixShader',{0:fr,1:body,2:gl});g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:g.ramp(e,.0,.10),1:g('ShaderNodeBsdfTransparent'),2:w})})
    return m
def _dampmat():
    """render script"""
    m,g=_mat('特效_湿痕')
    if g:
        p=g('ShaderNodeNewGeometry',{},'Position');e=g('ShaderNodeAttribute',{},'Fac',attribute_name='边');u=g('ShaderNodeAttribute',{},'Fac',attribute_name='横');l=g('ShaderNodeAttribute',{},'Fac',attribute_name='长');n=g('ShaderNodeTexNoise',{'Vector':p,'Scale':14.,'Detail':6.,'Roughness':.65},'Fac');st=g('ShaderNodeTexNoise',{'Vector':g.xyz(u*3.2,l*.55,0.),'Scale':5.,'Detail':5.,'Roughness':.6},'Fac')
        zig=g.m('ABSOLUTE',g.m('FRACT',l*17.+g.m('ABSOLUTE',u)*.9)-.5);tread=g.ramp(zig,.10,.22)*g.ramp(st,.38,.55);is_t=g.cmp('GREATER_THAN',l,.0001)
        a=g.ramp(e+(n-.5)*.85+(st-.5)*.7*is_t,.18,.62);film=g.ramp(st+(n-.5)*.4,.50,.62)*is_t
        bp=g('ShaderNodeBump',{'Height':tread*is_t*.6+n*.5,'Strength':.35,'Distance':.003},'Normal');fr=g('ShaderNodeFresnel',{'IOR':1.33,'Normal':bp});gl=g('ShaderNodeBsdfAnisotropic',{'Color':(1,1,1,1),'Roughness':g.ramp(film-(tread*is_t)*.25,.2,.9,.26,.045),'Normal':bp})
        w=g('ShaderNodeMixShader',{0:fr,1:g('ShaderNodeBsdfTransparent',{0:(.34,.31,.28,1)}),2:gl});g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:a,1:g('ShaderNodeBsdfTransparent'),2:w})})
    return m
def wet(cars,frames=None,cam=None,puddles=None,y=None,x=(-5.2,5.2),n=7,seed=1,ground=0.,tracks=True,road=None):
    """render script"""
    frames=frames or _scn().frame_end;R=random.Random(seed*37+5);RD=_Road(ground,road);cars=cars if isinstance(cars,(list,tuple)) else[cars];cp=_campath(cam,frames);TR=_tracks(cars,frames);out=[]
    if puddles is None:
        al=[q for L in TR for q in L];cand=[]
        for _ in range(500):
            if al:q=R.choice(al);px,py=q.x+R.gauss(0,.35),q.y
            else:px,py=R.uniform(*x),R.uniform(*(y or(-10,10)))
            if y and not min(y)<py<max(y) or not x[0]<px<x[1]:continue
            if cp:
                d=min((V((px,py,0))-c).length for c in cp)
                if d>14 or d<1.:continue
            r=R.uniform(.35,.95);cand.append((sum(RD.z(px+r*.5*math.cos(a),py+r*.5*math.sin(a)) for a in(0,1.57,3.14,4.71)),px,py,r))
        puddles=[]
        for _,px,py,r in sorted(cand):
            if all((px-a)**2+(py-b)**2>(r+c+.5)**2 for a,b,c in puddles):puddles.append((px,py,r))
            if len(puddles)>=n:break
    VS=[];FS=[];E=[];WV=[];WF=[];WE=[];WU=[];WL=[];nc=96;nr=22
    for px,py,r in puddles:
        sd=R.uniform(0,90);el=R.uniform(.55,.9);ring=[];zs=sorted(RD.z(px+r*.75*t*math.cos(a),py+r*.75*t*math.sin(a)) for t in(.2,.45,.7,1.) for a in[k*math.tau/16 for k in range(16)]);lv=zs[int(len(zs)*.58)]+.0012
        for wat,k in((1,1.),(0,1.32)):
            A,F_,B=(VS,FS,E) if wat else(WV,WF,WE);base=len(A)
            for i in range(nr+1):
                t=i/nr
                for j in range(nc if i else 1):
                    a=j/nc*math.tau;ol=1+.42*noise.noise(V((math.cos(a)*1.1,math.sin(a)*1.1,sd)))+.20*noise.noise(V((math.cos(a)*3.1,math.sin(a)*3.1,sd)))+.07*noise.noise(V((math.cos(a)*9,math.sin(a)*9,sd)));q=r*k*t*ol;X,Y=px+q*math.cos(a)*el,py+q*math.sin(a);zr=RD.z(X,Y)
                    if wat:dep=lv-zr-.010*max(0,t-.72)/.28;A.append((X,Y,lv-.010*max(0,t-.72)/.28 if RD.t else ground+.0015));B.append(max(0,min(1,dep/.0035)) if RD.t else min(1,(1-t)*9))
                    else:A.append((X,Y,zr+.0011));B.append(min(1,(1-t)*2.6));WU.append(0.);WL.append(0.)
            for j in range(nc):F_.append((base,base+1+j,base+1+(j+1)%nc))
            for i in range(1,nr):
                p,q=base+1+(i-1)*nc,base+1+i*nc
                for j in range(nc):z=(j+1)%nc;F_.append((p+j,q+j,q+z,p+z))
    if tracks:
        for L in TR:
            pts=[q for q in L if (not y or min(y)<q.y<max(y)) and(not cp or min((q-c).length for c in cp)<26)];l=0.;last=None;W=13
            for q0,q1 in zip(pts,pts[1:]):
                d=(q1-q0).to_2d()
                if d.length>.35 or d.length<1e-5:last=None;continue
                d.normalize();nx,ny=-d.y,d.x;l+=(q1-q0).length;base=len(WV);wob=.012*noise.noise(V((l*1.7,q0.x,seed)))
                for j in range(W):
                    u=j/(W-1)*2-1;X=q0.x+nx*(u*.155+wob);Y=q0.y+ny*(u*.155+wob);WV.append((X,Y,RD.z(X,Y)+.0009));WE.append(min(1,(1-abs(u))*3.2));WU.append(u);WL.append(l+.01)
                if last is not None:
                    for j in range(W-1):WF.append((last+j,last+j+1,base+j+1,base+j))
                last=base
    if WV:out.append(_soup('湿痕',WV,WF,{'边':WE,'横':WU,'长':WL},_dampmat()))
    if VS:out.append(_soup('积水',VS,FS,{'边':E},_watermat()))
    for o in out:o.visible_shadow=False
    _transp(24);print(f'# wet: 水洼 {[tuple(round(a,2) for a in p) for p in puddles]}，湿痕 {len(WV)//1000} 千点');return out,puddles
def _dropmat():
    m,g=_mat('特效_水滴')
    if g:
        s=g('ShaderNodeAttribute',{},'Fac',attribute_name='seed');dirty=g('ShaderNodeBsdfTranslucent',{0:(.55,.50,.44,1)});w=g('ShaderNodeBsdfGlass',{'Color':(.93,.92,.90,1),'Roughness':.02,'IOR':1.33});g('ShaderNodeOutputMaterial',{0:g('ShaderNodeMixShader',{0:g.ramp(s,.2,1.,.12,.5),1:w,2:dirty})})
    return m
def splash(root,frames,puddles=None,amount=1.,base=.10,seed=1,clock=None,ground=0.,mist=1.,name=None):
    """render script"""
    R=random.Random(seed*43+9);P=Path(root,frames);W=_wheels(root);sec=clock or(lambda f:f/30);A=[];B=[];F=[];name=name or '溅水_'+root.name[:6];h=.25;f=-8.
    while f<=frames+1:
        dt=max(1e-5,(sec(f+.5)-sec(f-.5))*h) if f>=0 or not clock else h/30;ts=sec(f)
        for w in W:
            c=V((w.x,w.y,0));q=P.world(f,c);v=(P.world(f+.25,c)-P.world(f-.25,c))/(dt/h*.5);v.z=0;sp=v.length
            if sp<4:continue
            fw=v/sp;sd=V((-fw.y,fw.x,0));k=base
            for px,py,r in puddles or():
                e=((q.x-px)**2+(q.y-py)**2)**.5/r
                if e<1:k=max(k,1.1-.5*e*e)
            nb=dt*amount*k*sp*190;nb=int(nb)+(R.random()<nb%1)
            pul=.65+.7*abs(noise.noise(V((f*1.3,w.x*3,w.y))))
            for _ in range(nb):
                s=1 if R.random()<.5 else -1;u=R.random();el=rad(3+R.random()**1.7*31)*pul;az=R.gauss(.95,.24);sz=.00055+.0024*R.random()**5;vv=sp*R.uniform(.16,.50)*(1.-.35*u);d=sd*(s*math.sin(az))+fw*(math.cos(az)*.55);p0=V((q.x,q.y,ground+.008))+sd*(s*.12)+fw*R.uniform(-.10,.05)
                A.append(dict(p0=p0,v0=d*(vv*math.cos(el))+V((0,0,vv*math.sin(el))),w=v*.05,t0=ts+R.random()*dt,life=1.,k=.5+.0024/sz,g=9.81,size=sz,seed=R.random(),spin=V((0,0,0)),kind=0));q_=A[-1];q_['life']=_land(q_,ground+.002,1.4) or 1.4
            nl=dt*amount*max(0,k-.2)*sp*34;nl=int(nl)+(R.random()<nl%1)
            for _ in range(nl):
                s=1 if R.random()<.5 else -1;el=rad(4+R.random()**1.4*24)*pul;az=R.gauss(.98,.16);vv=sp*R.uniform(.26,.46);d=sd*(s*math.sin(az))+fw*(math.cos(az)*.55);p=dict(p0=V((q.x,q.y,ground+.01))+sd*(s*.12),v0=d*(vv*math.cos(el))+V((0,0,vv*math.sin(el))),w=v*.05,t0=ts+R.random()*dt,life=1.,k=1.1,g=9.81,size=R.uniform(.0010,.0026),seed=R.random()*.4,spin=V((0,0,0)),kind=0);p['life']=min(.11+.12*R.random(),_land(p,ground+.002,1.) or 1.);B.append(p)
            nm=dt*mist*(k*sp*3.4+.0);nm=int(nm)+(R.random()<nm%1)
            for _ in range(nm):
                s=1 if R.random()<.5 else -1;F.append(dict(p0=V((q.x,q.y,ground+.06)),v0=sd*(s*sp*R.uniform(.05,.26))+v*R.uniform(.05,.35)+V((0,0,sp*R.uniform(.01,.09))),w=v*.03,t0=ts,life=R.uniform(.25,.8),k=3.,g=.8,r0=.05,r1=R.uniform(.16,.42),dens=R.uniform(.15,.65)*min(1,.35+k),seed=R.random()))
        f+=h
    out=[]
    if A:out.append(_debris(name+'_滴',A,frames,clock,_dropmat(),[_sparkmesh()],streak=1/900))
    if B:out.append(_debris(name+'_条',B,frames,clock,_dropmat(),[_sparkmesh()],streak=1/170))
    if F:out.append(_fog(name+'_水雾',F,frames,clock,_fogmat('特效_水雾',(.90,.91,.92),1.5*mist,.7),voxel=.05,zmin=ground))
    print(f'# splash {name}: 滴 {len(A)}，条 {len(B)}');return out
