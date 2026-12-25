"""render script"""
import bpy,bmesh,math,os,random
import numpy as np
from mathutils import Vector as V,Matrix,Euler,noise as MN
D=bpy.data;pi=math.pi
FONTS=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fonts')

def _link(o,col='DRESS'):
    c=D.collections.get(col) or D.collections.new(col)
    if c.name not in bpy.context.scene.collection.children:bpy.context.scene.collection.children.link(c)
    c.objects.link(o);return o
def _upd():bpy.context.view_layer.update()
def _fcs(idb):
    a=idb.animation_data;r=[]
    if a and a.action:
        for l in a.action.layers:
            for s in l.strips:
                for b in s.channelbags:
                    if a.action_slot is None or b.slot_handle==a.action_slot.handle:r+=list(b.fcurves)
    return r
def _path():
    """render script"""
    S=bpy.context.scene;c=S.camera
    if not c:return []
    k=(c.name,S.frame_end)
    if _path.key!=k:
        f={x.array_index:x for x in _fcs(c) if x.data_path=='location'}
        _path.pts=[V([f[i].evaluate(t) if i in f else c.location[i] for i in range(3)]) for t in range(1,S.frame_end+1,4)] if f else []
        _path.key=k
    return _path.pts
_path.key=None;_path.pts=[]
def _clear(p,r,what='',flat=False):
    """render script"""
    p=V(p)
    for q in _path():
        d=q-p
        if flat:d.z=0
        if d.length<r:print('dress_rooms 让开镜头：',what,tuple(round(x,2) for x in p));return False
    return True
class _N:
    """render script"""
    def __init__(s,name,m=None):
        s.m=m or D.materials.new(name)
        if m is None:s.m.use_nodes=True
        s.t=s.m.node_tree;s.b=next((n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'),None);s.out=next(n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL')
    def n(s,ty,ins=None,**k):
        x=s.t.nodes.new('ShaderNode'+ty)
        for a,v in k.items():setattr(x,a,v)
        for a,v in (ins or {}).items():s.p(x.inputs[a],v)
        return x
    def p(s,i,v):
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        elif hasattr(v,'__len__') and i.type=='RGBA' and len(v)==3:i.default_value=(*v,1)
        else:i.default_value=v
    def set(s,**k):
        for a,v in k.items():s.p(s.b.inputs[a.replace('_',' ')],v)
        return s
    def M(s,op,a,b=0.,c=None):
        i={0:a,1:b}
        if c is not None:i[2]=c
        return s.n('Math',i,operation=op).outputs[0]
    def mr(s,v,a,b,c=0.,d=1.,smooth=True):
        if a>b and smooth:a,b,c,d=b,a,d,c
        return s.n('MapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR').outputs[0]
    def obj(s):return s.n('TexCoord').outputs['Object']
    def uv(s):return s.n('TexCoord').outputs['UV']
    def geo(s):return s.n('NewGeometry').outputs['Position']
    def xyz(s,v):return s.n('SeparateXYZ',{0:v}).outputs
    def map(s,v,sc=(1,1,1),loc=(0,0,0),rot=(0,0,0)):return s.n('Mapping',{'Vector':v,'Scale':sc,'Location':loc,'Rotation':rot}).outputs[0]
    def noise(s,v,sc,det=4,ro=.55,dis=0.):return s.n('TexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro,'Distortion':dis}).outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix',data_type='RGBA',blend_type=mode);s.p(x.inputs[0],f);s.p(x.inputs[6],a);s.p(x.inputs[7],b);return x.outputs[2]
    def bump(s,h,st=.3,d=.002,nm=None):
        x=s.n('Bump',{'Height':h,'Strength':st,'Distance':d})
        if nm:s.p(x.inputs['Normal'],nm)
        return x.outputs[0]
    def rgb(s,c):return s.n('SeparateColor',{0:c}).outputs
def _flat(name,c,r=.5,metal=0.,var=.25,sc=12,bmp=0.,**k):
    """render script"""
    m=D.materials.get('DR_'+name)
    if m:return m
    a=_N('DR_'+name);v=a.obj();q=a.noise(v,sc,5,.6)
    a.set(Base_Color=a.mix(a.mr(q,.35,.75,0,var*2),c,[x*.45 for x in c]),Roughness=a.mr(q,.3,.7,max(.02,r-.08),min(1,r+.1)),Metallic=metal)
    if bmp:a.set(Normal=a.bump(a.noise(v,sc*12,2),bmp,.001))
    a.set(**k);return a.m
class _B:
    """render script"""
    def __init__(s):s.v=[];s.f=[];s.mi=[];s.ms=[]
    def add(s,vs,fs,m,T=None):
        if m not in s.ms:s.ms.append(m)
        k=len(s.v);s.v+=[tuple(T@V(v)) if T else tuple(v) for v in vs];s.f+=[tuple(i+k for i in f) for f in fs];s.mi+=[s.ms.index(m)]*len(fs);return s
    def box(s,c,d,m,T=None):
        x,y,z=c;a,b,h=[q/2 for q in d];return s.add([(x+i*a,y+j*b,z+k*h) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,T)
    def lathe(s,prof,m,n=24,T=None):
        vs=[(r*math.cos(2*pi*i/n),r*math.sin(2*pi*i/n),z) for r,z in prof for i in range(n)]
        return s.add(vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)],m,T)
    def tube(s,P,r,m,n=8,T=None,cyc=False):
        P=[V(p) for p in P];rr=r if hasattr(r,'__len__') else [r]*len(P);vs=[];u=None;K=len(P)
        for i,p in enumerate(P):
            d=(P[(i+1)%K]-P[i-1]) if cyc else (P[min(i+1,K-1)]-P[max(i-1,0)]);d.normalize()
            u=(d.orthogonal() if u is None else u-d*u.dot(d)).normalized();w=d.cross(u);vs+=[p+(u*math.cos(2*pi*k/n)+w*math.sin(2*pi*k/n))*rr[i] for k in range(n)]
        fs=[(i*n+k,i*n+(k+1)%n,((i+1)%K)*n+(k+1)%n,((i+1)%K)*n+k) for i in range(K if cyc else K-1) for k in range(n)]
        if not cyc:fs+=[tuple(range(n))[::-1],tuple((K-1)*n+k for k in range(n))]
        return s.add(vs,fs,m,T)
    def mesh(s,name,smooth=True):
        me=D.meshes.new(name);me.from_pydata(s.v,[],s.f)
        for m in s.ms:me.materials.append(m)
        me.polygons.foreach_set('material_index',s.mi)
        if smooth:
            me.shade_smooth()
            try:me.set_sharp_from_angle(angle=math.radians(40))
            except Exception:pass
        return me
    def done(s,name,loc=(0,0,0),rot=(0,0,0),sc=1.,bev=0,smooth=True):
        o=_link(D.objects.new(name,s.mesh(name,smooth)));o.location=loc;o.rotation_euler=rot;o.scale=(sc,)*3
        if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=2;b.limit_method='ANGLE'
        return o
def _card(name,w,h,mat,loc,rot=(0,0,0)):
    """render script"""
    me=D.meshes.new(name);me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)]);l=me.uv_layers.new(name='UV')
    for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))):l.data[i].uv=q
    me.materials.append(mat);o=_link(D.objects.new(name,me));o.location=loc;o.rotation_euler=rot;return o
def _font(name):
    try:return D.fonts.load(os.path.join(FONTS,name),check_existing=True)
    except Exception:return None
def _text(s,size,mat,parent=None,loc=(0,0,0),rot=(0,0,0),font='NotoSerifSC-Bold.otf',ext=.0003,al='CENTER'):
    c=D.curves.new('字_'+s[:8],'FONT');c.body=s;c.size=size;c.extrude=ext;c.align_x=al;c.align_y='CENTER';c.resolution_u=3;f=_font(font)
    if f:c.font=f
    c.materials.append(mat);o=_link(D.objects.new(c.name,c));o.location=loc;o.rotation_euler=rot;o.parent=parent;return o
def _decal(name,w,h,loc,rot,color,alpha_fn,rough=.8,seed=0.,**k):
    """render script"""
    a=_N(name);o=a.obj();e=a.n('VectorMath',{0:a.map(o,(2/w,2/h,1))},operation='LENGTH').outputs['Value'];al=alpha_fn(a,a.map(o,loc=(seed,seed*.7,0)),e)
    a.set(Base_Color=color,Roughness=rough,Alpha=al,**k);c=_card(name,w,h,a.m,loc,rot);c.visible_shadow=False;return c
def _nocast(o):
    for a in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):setattr(o,a,False)
    return o
def _wob(t,s):return (math.sin(t*1.7+s*3.1)+.6*math.sin(t*3.9+s*7.7)+.35*math.sin(t*7.3+s*1.9))/1.95
def _setlin(idb):
    for f in _fcs(idb):
        for k in f.keyframe_points:k.interpolation='LINEAR'
def _emit_mul(m,k):
    """render script"""
    if not m:return
    a=_N('',m);i=a.b.inputs['Emission Strength'] if a.b else next((n.inputs['Strength'] for n in m.node_tree.nodes if n.type=='EMISSION'),None)
    if i is None:return
    if i.is_linked:s=i.links[0].from_socket;a.t.links.new(a.M('MULTIPLY',s,k),i)
    else:i.default_value*=k

def mints(at=(2.12,3.98,.7205),rot=.6,sc=1.,loose=2,crumbs=True,name='薄荷糖'):
    """render script"""
    r=random.Random(26);root=_link(D.objects.new(name,None));root.location=at;root.rotation_euler=(0,0,rot);root.scale=(sc,)*3;R0=.0104;L=.034;out=[root]
    fo=_N(name+'_锡纸');v=fo.obj();vo=fo.n('TexVoronoi',{'Vector':v,'Scale':620.},feature='F1');n1=fo.noise(v,260,5,.7);fo.set(Base_Color=(.86,.86,.84),Metallic=1.,Roughness=fo.mr(n1,.3,.7,.16,.36),Normal=fo.bump(fo.M('ADD',vo.outputs['Distance'],n1),.55,.0006))
    pa=_N(name+'_纸');x=pa.xyz(pa.obj());st=pa.M('PINGPONG',pa.M('ADD',x[0],.0002),.0034);g=pa.mix(pa.mr(st,.0014,.0017),(.80,.82,.77),(.012,.19,.115));band=pa.M('MULTIPLY',pa.M('GREATER_THAN',x[0],-.024),pa.M('LESS_THAN',x[0],-.004));c=pa.mix(band,g,(.82,.83,.78))
    q=pa.noise(pa.obj(),190,5,.7);c=pa.mix(pa.mr(q,.56,.74,0,.75),c,(.72,.70,.62));pa.set(Base_Color=c,Roughness=.38,Normal=pa.bump(q,.25,.0004),Coat_Weight=.25)
    mi=_N(name+'_糖');q=mi.noise(mi.obj(),420,4);mi.set(Base_Color=(.86,.88,.86),Roughness=.55,Subsurface_Weight=.35,Subsurface_Radius=(.004,.004,.004),Subsurface_Scale=.6,Normal=mi.bump(q,.25,.0003))
    n=96;b=_B()
    def skin(S,f,m):
        vs=[]
        for s in S:
            for i in range(n):vs.append(f(s,2*pi*i/n))
        b.add(vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(S)-1) for i in range(n)],m)
    wr=lambda p,k,a:V(p)+V((0,math.cos(a),math.sin(a)))*MN.noise(V(p)*k)*.0004
    def foil(s,a):
        if s<=L:
            lob=.00022*math.cos(2*pi*s/.0042);rr=R0-.0003+lob;e=min(1,max(0,s/.0016));rr*=math.sqrt(e*(2-e)) if s<.0016 else 1;x_=s-L;return wr((x_,rr*math.cos(a),rr*math.sin(a)),330,a)
        t=(s-L)/.028;tw=4.6*t;nk=.0016;k=min(1,t/.26);rr=R0*(1-k)**1.5*(1+.0)+nk*(1-(1-k)**3);fl=max(0,(t-.42)/.58);rr+=.0052*fl**1.25;pl=(.10+.42*min(1,t*3.2))*math.sin(9*a+3*t)*(1 if t<.9 else 1.1)+.16*math.sin(4*a+1.7)
        rr*=1+pl;aa=a+tw;zz=1-.62*fl;y_=rr*math.cos(aa);z_=rr*math.sin(aa)*zz;bend=.0042*t*t;return wr((s-L-(.0025*math.sin(3*a+1)*fl if t>.8 else 0),y_+.006*t*t,z_-bend*1.5),420,a)
    skin([0,.0004,.0008,.0012,.0016]+[.0016+(L-.0016)*i/26 for i in range(1,27)]+[L+.028*i/40 for i in range(1,41)],foil,fo.m)
    jag=[.6*math.sin(a*2+.5)+.35*math.sin(a*5+2)+.5*MN.noise(V((math.cos(a)*3,math.sin(a)*3,7))) for a in [2*pi*i/n for i in range(n)]]
    def paper(s,a):
        i=int(round(a/(2*pi)*n))%n;end=.021+.0032*jag[i];x_=s/.021*end;u=max(0,(x_-end+.0035)/.0035) if s>.012 else 0;rr=R0+.00012+.0011*u*u*(.5+.5*math.sin(a*3+1))+.00010*math.cos(2*pi*x_/.0042);e=min(1,max(0,x_/.0014));rr*=(.72+.28*math.sqrt(e*(2-e))) if x_<.0014 else 1;return wr((x_-L,rr*math.cos(a),rr*math.sin(a)),260,a)
    skin([.0002+.021*i/30 for i in range(30)]+[.021],paper,pa.m)
    o=b.done(name+'_卷',(0,0,R0+.0002));o.parent=root;out.append(o)
    t=_text('PEPPERMINT',.0042,_flat('糖纸字',(.70,.02,.03),.5),o,(-.0243,-R0*.60,R0*.83),(math.radians(36),0,0),'NotoSansSC-Bold.otf',.00002,'LEFT');t.data.offset=.00004;t.location=(-L+.0045,-R0*.60,R0*.83);t.data.size=.0030;out.append(t)
    ring=[(.0040,-.0013),(.0044,-.0021),(.0068,-.0024),(.0090,-.0019),(.0098,-.0006),(.0098,.0006),(.0090,.0019),(.0068,.0024),(.0044,.0021),(.0040,.0013),(.0040,-.0013)]
    for i in range(loose):
        b=_B();b.lathe(ring,mi.m,40);b.tube([(.0068*math.cos(k*pi/18),.0068*math.sin(k*pi/18),.00235) for k in range(36)],.00022,mi.m,5,None,True);q=b.done(name+'_一颗',((.020,-.026,.0025),(-.004,-.031,.0025),(.034,-.014,.0025))[i%3],(0,0,i));q.parent=root;out.append(q)
        if i==1:q.location=(.0295,-.0205,.0060);q.rotation_euler=(.10,.44,.3)
    if crumbs:
        for i in range(3):
            bm=bmesh.new();bmesh.ops.create_grid(bm,x_segments=9,y_segments=9,size=.0042)
            for p in bm.verts:p.co.x*=1+.5*MN.noise(p.co*300+V((i*3,0,0)));p.co.z=.0018+.0022*MN.noise(p.co*330+V((i*5,1,0)))
            me=D.meshes.new(name+'_碎锡纸');bm.to_mesh(me);bm.free();me.materials.append(fo.m);q=_link(D.objects.new(me.name,me));q.parent=root;q.location=((.012,.021,.0005),(-.022,.026,.0005),(.046,-.022,.0005))[i];q.rotation_euler=(0,0,r.uniform(0,6));out.append(q)
    return out
def petal(at=(0,0,0),rot=(0,0,0),sc=1.,name='白玫瑰花瓣'):
    """render script"""
    N,K=44,44;vs=[];uv=[]
    for j in range(K+1):
        v=j/K
        for i in range(N+1):
            u=i/N*2-1;hw=.0215*(math.sin(pi*min(1,v*.86+.055))**.62)*(1-.10*v);hw=max(hw,.0036);top=.046*(1-.13*abs(u)**2.6*v**3+.030*math.exp(-(u/.22)**2)*v**6)
            x=u*hw+.0012*math.sin(v*4);y=v*top;cup=.0125*(u*u)*math.sin(pi*min(1,v*.8+.12))+.0135*(v-.36)**2/.41;cu=max(0,v-.80)/.20;side=max(0,abs(u)-.72)/.28
            z=cup-.0062*cu**1.8*(1+.35*math.sin(u*3+.7))-.0030*side**2*v*(1.2+.5*(u>0))+.0010*math.sin(u*9+1.3)*v*v*(.3+cu)+.0007*MN.noise(V((u*2.3,v*2.6,4.2)))
            y-=.0020*cu**2;vs.append((x,y-.021,z));uv.append((u*.5+.5,v))
    zm=min(p[2] for p in vs);vs=[(x,y,z-zm+.0003) for x,y,z in vs];fs=[(j*(N+1)+i,j*(N+1)+i+1,(j+1)*(N+1)+i+1,(j+1)*(N+1)+i) for j in range(K) for i in range(N)]
    me=D.meshes.get(name)
    if not me:
        a=_N(name);w=a.uv();q=a.xyz(w);ce=a.M('ABSOLUTE',a.M('SUBTRACT',q[0],.5))
        fan=a.M('DIVIDE',a.M('SUBTRACT',q[0],.5),a.M('ADD',q[1],.28));ve=a.noise(a.n('CombineXYZ',{0:a.M('MULTIPLY',fan,34.),1:a.M('MULTIPLY',q[1],2.2)}).outputs[0],1.6,4,.6,.5)
        c=a.mix(a.mr(ve,.35,.7),(.90,.875,.80),(.80,.765,.67));c=a.mix(a.mr(q[1],.30,.0,0,.8),c,(.66,.66,.34));bl=a.noise(w,5.,5,.7);c=a.mix(a.M('MULTIPLY',a.mr(q[1],.35,1.,0,.30),a.mr(bl,.35,.7)),c,(.88,.70,.64))
        br=a.M('MULTIPLY',a.mr(a.n('VectorMath',{0:a.n('VectorMath',{0:w,1:a.n('VectorMath',{0:a.n('TexNoise',{'Vector':w,'Scale':9.}).outputs[1],1:(.10,.10,0)},operation='MULTIPLY').outputs[0]}).outputs[0],1:(.93,.90,0)},operation='DISTANCE').outputs['Value'],.15,.05),.8);c=a.mix(br,c,(.36,.20,.075))
        a.set(Base_Color=c,Roughness=.48,Sheen_Weight=.35,Sheen_Roughness=.4,Subsurface_Weight=.0,Specular_IOR_Level=.32,Normal=a.bump(ve,.30,.0005));tl=a.n('BsdfTranslucent',{'Color':a.mix(.6,c,(.95,.84,.62))});mx=a.n('MixShader',{0:.36,1:a.b.outputs[0],2:tl.outputs[0]});a.t.links.new(mx.outputs[0],a.out.inputs[0])
        me=D.meshes.new(name);me.from_pydata(vs,[],fs);l=me.uv_layers.new(name='UV');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);l.data.foreach_set('uv',np.array(uv,'f4')[vi].ravel());me.shade_smooth();me.materials.append(a.m)
    o=_link(D.objects.new(name,me));o.location=at;o.rotation_euler=rot;o.scale=(sc,)*3;s=o.modifiers.new('厚','SOLIDIFY');s.thickness=.00028;return [o]

def dust(center,size,count=900,r=.0010,glow=.35,color=(1,.86,.66),pools=None,drift=.35,seed=1,name='微尘'):
    """render script"""
    R=np.random.RandomState(seed);me=D.meshes.new(name);p=(R.rand(count,3)-.5)*np.array(size)+np.array(center);me.from_pydata(p.tolist(),[],[])
    at=me.attributes.new('s','FLOAT','POINT');at.data.foreach_set('value',(R.rand(count)**2.2*1.5+.45).astype('f4'));o=_link(D.objects.new(name,me))
    a=_N(name);a.set(Base_Color=color,Roughness=.7,Emission_Color=color,Emission_Strength=glow);a.m.cycles.emission_sampling='NONE'
    g=D.node_groups.new(name,'GeometryNodeTree')
    for d in('INPUT','OUTPUT'):g.interface.new_socket('Geometry',in_out=d,socket_type='NodeSocketGeometry')
    N=g.nodes;L=g.links
    def nd(t,ins=None,**k):
        n=N.new(t)
        for q,v in k.items():setattr(n,q,v)
        for q,v in(ins or {}).items():
            if isinstance(v,bpy.types.NodeSocket):L.new(v,n.inputs[q])
            else:n.inputs[q].default_value=v
        return n
    M=lambda op,x,y=0.:nd('ShaderNodeMath',{0:x,1:y},operation=op).outputs[0]
    vm=lambda op,x,y:nd('ShaderNodeVectorMath',{0:x,1:y},operation=op)
    gi=nd('NodeGroupInput');go=nd('NodeGroupOutput');t=nd('GeometryNodeInputSceneTime').outputs['Seconds'];pos=nd('GeometryNodeInputPosition').outputs[0]
    no=nd('ShaderNodeTexNoise',{'Vector':pos,'W':M('MULTIPLY',t,.055),'Scale':1.6,'Detail':2.},noise_dimensions='4D')
    off=vm('MULTIPLY',vm('SUBTRACT',no.outputs[1],(.5,.5,.5)).outputs[0],(drift*2.2,drift*2.2,drift*1.5)).outputs[0]
    sp=nd('GeometryNodeSetPosition',{'Geometry':gi.outputs[0],'Offset':off});at=nd('GeometryNodeInputNamedAttribute',{'Name':'s'},data_type='FLOAT');sc=next(x for x in at.outputs if x.enabled and x.type=='VALUE')
    if pools:
        tot=None
        for x,y,z,rr in pools:
            ds=vm('DISTANCE',pos,(x,y,z)).outputs['Value'];k=nd('ShaderNodeMapRange',{0:ds,1:rr*.35,2:rr,3:1.,4:0.},interpolation_type='SMOOTHSTEP').outputs[0];tot=k if tot is None else M('MAXIMUM',tot,k)
        sc=M('MULTIPLY',sc,tot)
    ico=nd('GeometryNodeMeshIcoSphere',{'Radius':r,'Subdivisions':1});sm=nd('GeometryNodeSetMaterial',{'Geometry':ico.outputs[0],'Material':a.m})
    ip=nd('GeometryNodeInstanceOnPoints',{'Points':sp.outputs[0],'Instance':sm.outputs[0],'Scale':sc});L.new(ip.outputs[0],go.inputs[0]);o.modifiers.new(name,'NODES').node_group=g
    return [_nocast(o)]
def glare(points,size=.30,strength=.5,color=(1,.80,.55),toward=.10,name='光晕'):
    """render script"""
    cam=bpy.context.scene.camera;out=[]
    if not cam:print('glare：先建机位');return out
    a=_N('DR_'+name);a.t.nodes.remove(a.b);o=a.obj();r=a.n('VectorMath',{0:o},operation='LENGTH').outputs['Value'];oi=a.n('ObjectInfo')
    f=a.M('SUBTRACT',1.,a.M('MINIMUM',r,1.));f=a.M('ADD',a.M('POWER',f,7.),a.M('MULTIPLY',a.M('POWER',f,2.6),.13))
    e=a.n('Emission',{0:oi.outputs['Color'],1:a.M('MULTIPLY',f,oi.outputs['Alpha'])});ad=a.n('AddShader',{0:e.outputs[0],1:a.n('BsdfTransparent').outputs[0]});a.t.links.new(ad.outputs[0],a.out.inputs[0])
    n=28;me=D.meshes.new(name);me.from_pydata([(0,0,0)]+[(math.cos(2*pi*i/n),math.sin(2*pi*i/n),0) for i in range(n)],[],[(0,1+i,1+(i+1)%n) for i in range(n)]);me.materials.append(a.m)
    a.m.cycles.emission_sampling='NONE';_upd()
    for p in points:
        L=p if isinstance(p,bpy.types.Object) else None;c=color
        if L and L.type=='LIGHT':c=tuple(L.data.color)
        o=_link(D.objects.new(name,me));o.location=L.matrix_world.translation if L else p;o.scale=(size,)*3;o.color=(*c,strength)
        q=o.constraints.new('COPY_LOCATION');q.target=cam;q.influence=toward;q=o.constraints.new('TRACK_TO');q.target=cam;q.track_axis='TRACK_Z';q.up_axis='UP_Y'
        fc=next((x for x in _fcs(L.data) if x.data_path=='energy'),None) if L and L.type=='LIGHT' else None
        if fc:
            K=sorted({round(k.co[0]) for k in fc.keyframe_points});mx=max(fc.evaluate(k) for k in K) or 1
            for k in K:o.color[3]=strength*fc.evaluate(k)/mx;o.keyframe_insert('color',index=3,frame=k)
            _setlin(o)
        out.append(_nocast(o))
    return out
def _glassmat(seed=0):
    m=D.materials.get(f'DR_镜框玻璃{seed}')
    if m:return m
    a=_N(f'DR_镜框玻璃{seed}');a.t.nodes.remove(a.b);u=a.uv();sm=a.noise(a.map(u,(1,1.6,1),loc=(seed*3.7,seed,0)),3.2,6,.7);v=a.n('TexVoronoi',{'Vector':a.map(u,(1,1.35,1),loc=(seed*1.3,seed*2.1,0)),'Scale':4.3})
    d=v.outputs['Distance'];keep=a.M('GREATER_THAN',a.rgb(v.outputs['Color'])[0],.62);wv=a.M('SINE',a.M('ADD',a.M('MULTIPLY',d,210.),a.M('MULTIPLY',a.noise(u,9,2),14.)))
    fp=a.M('MULTIPLY',a.M('MULTIPLY',a.mr(d,.17,.08),keep),a.mr(wv,-.3,.6,.25,1.));wipe=a.mr(a.noise(a.map(u,(2,14,1),rot=(0,0,.6),loc=(seed,0,0)),2.,3),.45,.75)
    ro=a.M('ADD',a.M('ADD',.03,a.M('MULTIPLY',fp,.42)),a.M('ADD',a.M('MULTIPLY',a.mr(sm,.45,.75),.18),a.M('MULTIPLY',wipe,.10)));fr=a.n('Fresnel',{'IOR':1.5}).outputs[0]
    gl=a.n('BsdfAnisotropic',{'Color':(1,1,1),'Roughness':ro});df=a.n('BsdfDiffuse',{'Color':(.75,.70,.62)});mx=a.n('MixShader',{0:fr,1:a.n('BsdfTransparent').outputs[0],2:gl.outputs[0]})
    film=a.M('ADD',a.M('MULTIPLY',fp,.10),a.M('MULTIPLY',a.mr(sm,.5,.8),.05));m2=a.n('MixShader',{0:film,1:mx.outputs[0],2:df.outputs[0]});a.t.links.new(m2.outputs[0],a.out.inputs[0]);return a.m
def fingerprints(panes,seed=0):
    """render script"""
    out=[]
    for i,(p,r,w,h) in enumerate(panes):o=_card('镜框玻璃',w,h,_glassmat((i+seed)%4),p,r);o.visible_shadow=False;out.append(o)
    return out

def _blur(a,n):
    for _ in range(n):
        for ax in(0,1):a=(np.roll(a,1,ax)+2*a+np.roll(a,-1,ax))/4
    return a
def _pic(kind,seed=0,W=256,H=320):
    nm=f'DR_旧照_{kind}_{seed}';im=D.images.get(nm)
    if im:return im
    R=np.random.RandomState(seed*17+len(kind));x,y=np.meshgrid(np.linspace(0,1,W),np.linspace(0,1,H));A=W/H
    def nz(s,oct_=4):
        r=np.zeros((H,W));k=1.
        for o in range(oct_):
            n=int(s*2**o)+2;g=R.rand(n+1,n+1);u=x*(n-1);v=y*(n-1);i,j=u.astype(int),v.astype(int);fu,fv=u-i,v-j;fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv)
            r+=k*((g[j,i]*(1-fu)+g[j,i+1]*fu)*(1-fv)+(g[j+1,i]*(1-fu)+g[j+1,i+1]*fu)*fv);k*=.5
        return r/(2-2**(1-oct_))
    def rect(L,a,b,c,d,v):L[(x>=a)&(x<=b)&(y>=c)&(y<=d)]=v
    sky=.55+.35*y+.22*(nz(3)-.5);L=sky.copy()
    if kind=='church':
        hill=.42+.10*np.sin(x*4+1)+.05*nz(6);L[y<hill]=.42;rect(L,.26,.70,.20,.52,.70);L[(np.abs(x-.48)<(.70-y)*1.25)&(y>.52)&(y<.70)]=.60;rect(L,.66,.80,.20,.78,.76);L[(np.abs(x-.73)<(.90-y)*.62)&(y>.78)&(y<.90)]=.40
        rect(L,.44,.52,.20,.36,.14);L[((x-.48)**2+((y-.46)/A)**2)<.0016]=.2;rect(L,.70,.76,.64,.73,.15);L[y<.20]=(.60+.25*nz(14))[y<.20];rect(L,.728,.733,.90,.96,.15);rect(L,.71,.752,.93,.937,.15)
        for i in range(9):rect(L,.02+i*.028,.04+i*.028,.2,.24+.10*R.rand(),.28+.25*R.rand())
    elif kind=='sea':
        L=np.where(y<.46,.40+.25*nz(30)*(1-y)+.35*np.exp(-((x-.6)/.14)**2)*nz(40),L);L[(y>.46)&(y<.46+.11*np.maximum(0,np.sin(x*3.1+.4))+.02*nz(9))]=.34;L[((x-.42)/.13)**2+((y-.30)/.026)**2<1]=.10;L[(np.abs(x-.43)<(.52-y)*.36)&(y>.33)&(y<.52)]=.92;rect(L,.424,.430,.31,.54,.12)
    elif kind=='table':
        L=.30+.18*nz(4);rect(L,.12,.42,.62,.95,.92);rect(L,.26,.28,.62,.95,.35);rect(L,.12,.42,.78,.79,.35);t=y<.46;L[t]=(.80+.10*nz(9))[t]
        for i in range(4):
            for sx in(-1,1):
                cy=.40-.10*i;k=.55+.16*i;cx=.5+sx*(.16+.07*i);e=((x-cx)/(.075*k))**2+((y-cy)/(.022*k))**2;L[e<1]=.97;L[(e>.5)&(e<.62)]=.55
        for i in range(3):cx=.5+.02*R.randn();cy=.38-.10*i;L[(np.abs(x-cx)<.018+.006*i)&(y>cy)&(y<cy+.12)]=.12;L[(np.abs(x-cx)<.007)&(y>cy)&(y<cy+.19)]=.12
    elif kind=='door':
        L=.10+.10*nz(5);rect(L,.34,.70,.16,.84,1.05);L+=.55*np.exp(-(((x-.52)/.26)**2+((y-.5)/.42)**2));q=(y<.16)&(np.abs(x-.52)<.18+(.16-y)*1.3);L[q]+=.35
        for a in((.44,.455,.16,.46),(.44,.60,.29,.31),(.585,.60,.16,.31),(.44,.455,.44,.50)):rect(L,*a,.05)
    elif kind=='car':
        for i in range(6):rect(L,i*.17,i*.17+.165,.36,.62+.22*R.rand(),.34+.3*R.rand())
        for i in range(24):a=.02+(i%12)*.082;b=.44+.13*(i//12);rect(L,a,a+.03,b,b+.06,.14)
        L[y<.36]=(.52+.12*nz(12))[y<.36];rect(L,0,1,.33,.36,.68);L[((x-.5)/.32)**8+((y-.225)/.055)**8<1]=.12;L[((x-.48)/.17)**4+((y-.30)/.055)**4<1]=.16;L[((x-.48)/.145)**4+((y-.30)/.036)**4<1]=.62
        for c in(.29,.71):e=((x-c)/.052)**2+((y-.165)/.042)**2;L[e<1]=.05;L[e<.25]=.75
    else:
        for k in range(4):h=.62-.13*k+.10*np.sin(x*(3+k)+k*2+seed)+.05*nz(5+3*k);L=np.where(y<h,.62-.12*k+.08*nz(20),L)
        for i in range(8):cx=R.rand();b=.10+.30*R.rand();h=.16+.10*R.rand();L[(((x-cx)/(.020))**2+((y-b-h/2)/(h/2))**2<1)]=.10
        rect(L,.55,.74,.34,.44,.80);L[(np.abs(x-.645)<(.52-y)*1.6)&(y>.44)&(y<.50)]=.45;rect(L,.62,.655,.34,.40,.15)
    L=_blur(L,2);L=np.clip(L,0,1.2)*(1-.45*np.clip(((x-.5)/.62)**2+((y-.5)/.62)**2,0,1.4)**1.4)+.05*R.randn(H,W);age=nz(2.5);L=np.clip(.12+.74*L,0,1);L=L*(1-.25*age)+.62*.25*age
    bd=.045;brd=(x<bd)|(x>1-bd)|(y<bd*A)|(y>1-bd*A);rgb=np.stack([L**.88,L**1.02*.93,L**1.22*.79],-1);rgb[brd]=np.array([.80,.74,.60])*(1-.12*age[brd][:,None])
    im=D.images.new(nm,W,H);px=np.ones((H,W,4),'f4');px[...,:3]=np.clip(rgb,0,1);im.pixels.foreach_set(px.ravel());im.update();im.pack();return im
def _picmat(kind,seed=0):
    m=D.materials.get(f'DR_照片_{kind}_{seed}')
    if m:return m
    a=_N(f'DR_照片_{kind}_{seed}');u=a.uv();t=a.n('TexImage',{'Vector':u},image=_pic(kind,seed)).outputs[0];q=a.noise(u,3.5,5,.65);a.set(Base_Color=a.mix(a.mr(q,.5,.8,0,.35),t,(.42,.30,.15)),Roughness=.42);return a.m
KINDS=['church','sea','table','door','hill','car']
def old_photos(spots,frames=True,glass=True,seed=0):
    """render script"""
    r=random.Random(seed);out=[];fm=[_flat('框_黑',(.02,.018,.016),.35),_flat('框_木',(.13,.06,.028),.4,0,.4,20),_flat('框_旧金',(.46,.30,.10),.34,.85,.4,30),_flat('框_木2',(.07,.03,.016),.35,0,.4,20)];mt=_flat('衬纸',(.70,.62,.47),.85,0,.2,8)
    for i,(p,rz,w,h,tl) in enumerate(spots):
        M=Matrix.Translation(p)@Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(pi/2,4,'X')@Matrix.Rotation(tl,4,'Z');k=KINDS[(i+seed)%6]
        if w>h:k=('sea','table','hill','car')[(i+seed)%4]
        o=_card('旧照片',w,h,_picmat(k,(i+seed)//6),(0,0,0));o.matrix_world=M@Matrix.Translation((0,0,.004 if frames else 0));out.append(o)
        if frames:
            b=_B();t=r.choice((.016,.022,.028));m=fm[(i*3+seed)%4];mw=r.choice((.02,.03,.0));W,H=w+2*mw,h+2*mw
            if mw:b.box((0,0,.002),(W,H,.003),mt)
            for s in(-1,1):b.box((s*(W+t)/2,0,.009),(t,H+2*t,.018),m);b.box((0,s*(H+t)/2,.009),(W,t,.0175),m)
            q=b.done('旧镜框',bev=.003);q.matrix_world=M;out.append(q)
        if glass:q=_card('镜框玻璃',w+.02,h+.02,_glassmat(i%4),(0,0,0));q.matrix_world=M@Matrix.Translation((0,0,.008 if frames else .004));q.visible_shadow=False;out.append(q)
    return out

def _obs(*pre):return sorted([o for o in bpy.context.scene.objects if any(o.name.startswith(p) for p in pre)],key=lambda o:o.name)
def _chairs():return [o for o in _obs('椅子_') if o.type=='EMPTY' and o.name.count('_')<=2 and not o.parent and '叠' not in o.name]
def _wool(name,c,plaid=0):
    """render script"""
    m=D.materials.get('DR_呢_'+name)
    if m:return m
    a=_N('DR_呢_'+name);v=a.obj();f=a.noise(v,900,3,.7);q=a.noise(v,7,5,.6);x=a.xyz(v);tw=a.M('SINE',a.M('MULTIPLY',a.M('ADD',x[0],x[2]),1900.));cc=a.mix(a.mr(f,.3,.75),[k*.55 for k in c],[min(1,k*1.5+.004) for k in c]);cc=a.mix(a.mr(q,.4,.8,0,.35),cc,[k*.4 for k in c])
    if plaid:
        for k,w in((x[2],.105),(x[0],.095)):cc=a.mix(a.mr(a.M('PINGPONG',k,w/2),.010,.013,.55,0),cc,[z*.22 for z in c])
    li=a.n('TexVoronoi',{'Vector':a.map(v,(1,1,.35)),'Scale':46.}).outputs['Distance'];cc=a.mix(a.mr(li,.045,.030,0,.5),cc,(.30,.28,.25))
    a.set(Base_Color=cc,Roughness=.92,Specular_IOR_Level=.15,Sheen_Weight=.55,Sheen_Roughness=.45,Sheen_Tint=(*[min(1,k*3+.25) for k in c],1),Normal=a.bump(a.M('ADD',f,a.M('MULTIPLY',tw,.25)),.35,.0012));return a.m
def chairs_mess(amount=1.,keep=('椅子_Mel',),seed=4):
    """render script"""
    out=[]
    for i,o in enumerate(_chairs()):
        if o.name in keep:continue
        r=random.Random(seed*100+i);p=o.location.copy();rz=o.rotation_euler.z;d=V((-math.sin(rz),math.cos(rz),0))
        for k in range(8):
            q=p+d*r.uniform(.02,.20)*amount+V((r.uniform(-.06,.06),r.uniform(-.06,.06),0))*amount;a=rz+r.choice((-1,1))*r.uniform(.08,.62)*amount
            if abs(q.x)<3.28 and abs(q.y)<5.25 and all(math.hypot(c.x-q.x,c.y-q.y)>.36 or c.z>1.35 for c in _path()) and all((c.location-q).length>.50 for c in _chairs() if c is not o):o.location=q;o.rotation_euler.z=a;break
        out.append(o)
    _upd();return out
def _foldcoat(src,seed):
    """render script"""
    r=random.Random(seed);me=src.data.copy();n=len(me.vertices);c=np.empty(n*3,'f4');me.vertices.foreach_get('co',c);c=c.reshape(-1,3);x,y,z=c.T;h=z.max()-z.min();z=z-z.min();ym=np.median(y);zf=h*r.uniform(.50,.60);s=(z-zf)*.98
    x=(x-x.mean());rr=.026;ph=r.uniform(0,6);amp=np.clip(np.abs(s)/.20,0,1);nx=x*(.60+.06*np.cos(s*7+ph));fold=.013*np.sin(x*41+ph+s*3)*amp+.006*np.sin(x*83+ph*2)*amp;t=np.clip((y-ym)*.30,-.028,.028)+.020+fold
    th=np.clip(s/rr,-pi/2,pi/2);ex=np.maximum(0,np.abs(s)-rr*pi/2);py=-np.sin(th)*(rr+t);pz=np.cos(th)*(rr+t)-rr-ex;py=py-np.sign(s)*ex*(.05+.04*np.sin(x*9+ph));sk=r.uniform(-.10,.10);pz=pz+sk*nx
    fr=s>0;py=py-np.where(fr,ex*.30,0);c=np.stack([nx+.04*ex*np.sin(ph),py,pz],1).astype('f4');me.vertices.foreach_set('co',c.ravel());me.update();return me
def coats(n=5,where=None,seed=3):
    """render script"""
    src=[D.objects[k] for k in('大衣_黑','大衣_驼','大衣_格子') if k in D.objects];out=[]
    if not src:print('coats：场景里没有大衣');return out
    st=[_wool('黑',(.016,.016,.019)),_wool('炭灰',(.055,.055,.060)),_wool('驼',(.36,.20,.085)),_wool('藏青',(.012,.017,.038)),_wool('格子',(.13,.10,.070),1),_wool('黑2',(.022,.020,.020))]
    if where is None:where=[('椅子_Paul_1','fold'),('椅子_Paul_3','hang'),('椅子_C_8','fold'),('椅子_D_12','hang'),('椅子_D_9','fold'),('椅子_C_6','hang'),('椅子_散2','fold'),('椅子_Paul_4','fold'),('椅子_D_11','hang')][:n]
    _upd()
    for i,(cn,kind) in enumerate(where):
        ch=D.objects.get(cn)
        if not ch:continue
        r=random.Random(seed*31+i);s=src[0]
        if kind=='fold':
            me=_foldcoat(s,seed*7+i);T=Matrix.Translation((r.uniform(-.03,.03),.222,.850))@Matrix.Rotation(r.uniform(-.06,.06),4,'Z')@Matrix.Scale(-1 if i%2 else 1,4,(1,0,0))
        else:
            me=s.data.copy();N_=len(me.vertices);c=np.empty(N_*3,'f4');me.vertices.foreach_get('co',c);c=c.reshape(-1,3);z=c[:,2]-c[:,2].min();h=z.max();zz=z/h*.90;ph=r.uniform(0,6);low=np.clip(1-zz/.6,0,1)
            c[:,0]=(c[:,0]-c[:,0].mean())*(.84+.05*low)+.025*np.sin(zz*5+ph)*low;c[:,1]=(c[:,1]-np.median(c[:,1]))*.78+.020*np.sin(c[:,0]*26+ph)*low+.05*low;c[:,2]=zz+r.uniform(-.09,.09)*c[:,0]
            me.vertices.foreach_set('co',c.ravel());me.update();T=Matrix.Translation((0,.225,.012))@Matrix.Rotation(r.uniform(-.05,.05),4,'Z')
        for k in range(len(me.materials)):me.materials[k]=st[(i+seed)%len(st)]
        M=ch.matrix_world@T
        if not _clear(M.translation,.40,'大衣 '+cn):D.meshes.remove(me);continue
        o=_link(D.objects.new('搭着的大衣',me));o.parent=ch;o.matrix_parent_inverse=ch.matrix_world.inverted();o.matrix_world=M;out.append(o)
    return out
def fedora(at,rz=0.,color=(.030,.028,.028),sc=1.,tilt=(0,0),name='呢帽'):
    """render script"""
    N_=56;P=[(0,.112),(.030,.113),(.055,.111),(.072,.104),(.081,.090),(.086,.060),(.0905,.030),(.093,.008),(.096,.0035),(.108,.0030),(.126,.0050),(.1395,.0085),(.1420,.0095),(.1415,.0075),(.126,.0030),(.105,.0008),(.092,.0002)]
    b=_B();b.lathe([(max(r,.0004),z) for r,z in P],_wool('帽%.2f'%color[0],color),N_);b.lathe([(.0915,.0045),(.0938,.0060),(.0925,.030),(.0895,.0315)],_flat('帽带',(.012,.011,.012),.3,0,.1,30),N_);o=b.done(name)
    for v in o.data.vertices:
        x,y,z=v.co;t=max(0,(z-.055)/.057)
        v.co.z-=.026*t*math.exp(-(y/.022)**2)*min(1,max(0,(x+.085)/.05));pk=math.exp(-((x-.060)/.035)**2)*t;v.co.y*=1-.34*pk;v.co.x*=1.10;v.co.y*=.94+.0;r=math.hypot(x,y)
        if r>.10:v.co.z+=.010*abs(y/r)**2-.007*max(0,x/r)*(r-.10)/.04
    s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=1;o.location=at;o.rotation_euler=(tilt[0],tilt[1],rz);o.scale=(sc,)*3;return o
def hats(spots=None):
    """render script"""
    out=[]
    if spots is None:spots=[((2.18,.08,.7195),1.9,(.030,.028,.028)),((-.02,3.72,.7195),-.6,(.090,.075,.055))];ch=D.objects.get('椅子_散1');spots+=[(tuple(ch.matrix_world@V((0,-.02,.476))),2.2,(.050,.052,.058))] if ch else []
    for p,rz,c in spots:
        if _clear(p,.32,'帽子'):out.append(fedora(p,rz,c))
    return out
def cane(top,foot,color=(.10,.040,.016),name='拐杖'):
    """render script"""
    f,t=V(foot),V(top);d=(t-f).normalized();h=V((d.y,-d.x,0));h=h.normalized() if h.length>1e-4 else V((1,0,0));m=_flat('拐杖木%.2f'%color[0],color,.25,0,.35,14,Coat_Weight=.6,Coat_Roughness=.12);b=_B();L=(t-f).length
    P=[f+d*(.03+(L-.03)*i/14) for i in range(15)];rr=[.0082+.0022*i/14 for i in range(15)]
    for i in range(1,15):a=pi*1.08*i/14;P.append(t+h*(.052*(1-math.cos(a)))+d*(.052*math.sin(a)));rr.append(.0112-.0010*(i==14))
    b.tube(P,rr,m,14);b.tube([f,f+d*.004,f+d*.028,f+d*.040],[.0115,.0135,.0118,.0092],_flat('橡皮头',(.02,.02,.02),.8),14);b.tube([t-d*.10,t-d*.085],[.0117,.0117],_flat('银箍',(.62,.60,.56),.25,1.),14);return b.done(name)
def canes(spots=None):
    """render script"""
    out=[]
    for t,f in spots or [((1.50,.02,.80),(1.33,-.12,.0)),((.72,3.86,.80),(.93,3.98,.0)),((3.545,1.72,.86),(3.40,1.86,.0))]:
        if _clear(t,.35,'拐杖'):out.append(cane(t,f))
    return out
def smoke(points=None,height=.75,width=.13,density=.55,speed=1.,color=(.80,.82,.86),glow=.05,name='烟缕'):
    """render script"""
    cam=bpy.context.scene.camera;out=[]
    if points is None:_upd();points=[tuple(o.matrix_world.translation+V((.030,.012,.030))) for o in _obs('烟灰缸_') if o.type=='EMPTY']
    em=D.materials.get('DR_烟头火')
    if not em:a=_N('DR_烟头火');q=a.noise(a.obj(),900,3);a.set(Base_Color=(.12,.11,.10),Roughness=.95,Emission_Color=(1,.16,.02),Emission_Strength=a.mr(q,.45,.62,0,9.));em=a.m
    for i,p in enumerate(points):
        if not _clear(V(p)+V((0,0,height*.4)),.25,'烟'):continue
        a=_N(f'{name}_{i}');a.t.nodes.remove(a.b);x=a.xyz(a.obj());h=a.M('DIVIDE',x[2],height);w=a.n('Value');S=bpy.context.scene;fe=S.frame_end+2
        for f in(0,fe):w.outputs[0].default_value=f/30*speed;w.outputs[0].keyframe_insert('default_value',frame=f)
        t=w.outputs[0];lay=a.mr(h,.12,.55)
        def cen(sd,sc):
            v=a.n('CombineXYZ',{0:sd,1:a.M('SUBTRACT',a.M('MULTIPLY',x[2],sc),a.M('MULTIPLY',t,sc*.20)),2:a.M('MULTIPLY',t,.10)}).outputs[0];n=a.M('SUBTRACT',a.noise(v,1.,3,.55,.6),.5);v2=a.n('CombineXYZ',{0:sd+5.,1:a.M('SUBTRACT',a.M('MULTIPLY',x[2],sc*.28),a.M('MULTIPLY',t,sc*.05)),2:0.}).outputs[0];return a.M('ADD',a.M('MULTIPLY',a.M('MULTIPLY',n,lay),width*1.9),a.M('MULTIPLY',a.M('MULTIPLY',a.M('SUBTRACT',a.noise(v2,1.,1),.5),h),width*1.5))
        c1,c2=cen(1.3+i*7,9.),cen(9.1+i*7,11.);den=None
        for c,wd,k in((c1,.0030,.9),(c2,.0024,.7)):
            ww=a.M('ADD',wd,a.M('MULTIPLY',a.M('POWER',a.M('MAXIMUM',h,0.),1.5),width*.20));d=a.mr(a.M('DIVIDE',a.M('ABSOLUTE',a.M('SUBTRACT',x[0],c)),ww),0.,1.,1.,0.);q=a.M('MULTIPLY',a.M('MULTIPLY',d,k),a.M('DIVIDE',wd*1.6,a.M('ADD',ww,wd*.6)));den=q if den is None else a.M('ADD',den,q)
        lo=a.M('MINIMUM',c1,c2);hi=a.M('MAXIMUM',c1,c2);sheet=a.M('MULTIPLY',a.M('MULTIPLY',a.mr(a.M('SUBTRACT',x[0],lo),-.004,.006),a.mr(a.M('SUBTRACT',hi,x[0]),-.004,.006)),.16);den=a.M('ADD',den,sheet)
        den=a.M('MULTIPLY',a.M('MULTIPLY',den,a.mr(h,0.,.02)),a.mr(h,.35,1.,1.,0.));edge=a.mr(a.M('ABSOLUTE',x[0]),width*.7,width,1.,0.);al=a.M('MINIMUM',a.M('MULTIPLY',a.M('MULTIPLY',den,edge),density),.9)
        df=a.n('BsdfDiffuse',{'Color':color});tl=a.n('BsdfTranslucent',{'Color':color});m=a.n('MixShader',{0:.5,1:df.outputs[0],2:tl.outputs[0]});e=a.n('Emission',{0:color,1:glow});ad=a.n('AddShader',{0:m.outputs[0],1:e.outputs[0]});mx=a.n('MixShader',{0:al,1:a.n('BsdfTransparent').outputs[0],2:ad.outputs[0]});a.t.links.new(mx.outputs[0],a.out.inputs[0]);_setlin(a.t);a.m.cycles.emission_sampling='NONE'
        me=D.meshes.new(name);me.from_pydata([(-width,0,0),(width,0,0),(width,0,height),(-width,0,height)],[],[(0,1,2,3)]);me.materials.append(a.m);o=_link(D.objects.new(name,me));o.location=p;_nocast(o);out.append(o)
        if cam:q=o.constraints.new('LOCKED_TRACK');q.target=cam;q.track_axis='TRACK_NEGATIVE_Y';q.lock_axis='LOCK_Z'
        b=_B();b.lathe([(.0001,-.030),(.0040,-.030),(.0040,-.008)],_flat('滤嘴',(.42,.20,.06),.8),14);b.lathe([(.0040,-.008),(.0040,.012)],_flat('烟纸',(.72,.70,.65),.8),14);b.lathe([(.0040,.012),(.0038,.017),(.0025,.019),(.0001,.0195)],em,14);g=b.done('没掐的烟',V(p)+V((-.004,-.001,-.001)),(0,1.25,.5+i));out.append(g)
    return out
def slush(center=(1.90,-4.95),size=(1.15,1.0),wet=.75,bits=90,seed=5):
    """render script"""
    f=D.objects.get('地面')
    if f and wet is not None:f['wet']=float(wet);f.update_tag()
    r=random.Random(seed);sn=D.materials.get('DR_脏雪')
    if not sn:a=_N('DR_脏雪');q=a.noise(a.obj(),160,4,.7);a.set(Base_Color=a.mix(a.mr(q,.45,.7),(.78,.81,.84),(.34,.31,.27)),Roughness=.35,Subsurface_Weight=.4,Subsurface_Radius=(.01,.012,.014),Subsurface_Scale=.7,Normal=a.bump(q,.7,.002));sn=a.m
    prot=[]
    for k in range(5):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1)
        for v in bm.verts:
            d=v.co.normalized();n_=MN.fractal(d*1.7+V((k*5,0,0)),1.,2.,4);v.co=d*(1+.55*n_);v.co.z=max(-.05,v.co.z*.42)
            if k<2 and v.co.z>.15:v.co.z=.15+(.05 if math.sin(v.co.x*11)>0 else 0)
        me=D.meshes.new('雪渣');bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(sn);prot.append(me)
    out=[]
    for i in range(bits):
        x=center[0]+r.gauss(0,.30)*size[0];y=center[1]+abs(r.gauss(0,.42))*size[1]-.35
        if not -5.5<y or abs(x)>3.5 or not _clear((x,y,0),.15,'雪渣'):continue
        o=_link(D.objects.new('雪渣',r.choice(prot[:2] if i<9 else prot)));s=r.uniform(.022,.034) if i<9 else .003+.013*r.random()**3;o.location=(x,y,.0004);o.scale=(s*r.uniform(.8,1.5),s,s*r.uniform(.5,1.));o.rotation_euler=(0,0,r.uniform(0,6.3));out.append(o)
    for i in range(7):
        x=center[0]+r.gauss(0,.32)*size[0];y=center[1]+abs(r.gauss(0,.40))*size[1]-.3;w=r.uniform(.10,.26);sd=r.uniform(0,50)
        out.append(_decal('水洼',w*2,w*1.5,(x,min(4,max(-5.3,y)),.0009+i*.0001),(0,0,r.uniform(0,3)),(.030,.026,.022),lambda a,v,e:a.M('MULTIPLY',a.mr(a.M('ADD',e,a.M('MULTIPLY',a.M('SUBTRACT',a.noise(v,9,4),.5),1.3)),.62,.70,1,0),.62),.03,sd,Specular_IOR_Level=.6))
    return out
def wall_photos(spots=None,seed=1):
    """render script"""
    X=3.598
    if spots is None:spots=[((X,y,z),-pi/2,w,h,t) for y,z,w,h,t in((3.60,1.33,.17,.13,.03),(3.02,1.36,.15,.20,-.02),(3.02,1.68,.20,.15,.015),(2.20,1.74,.16,.21,-.03),(2.16,1.42,.22,.16,.02),(1.62,1.74,.15,.20,.01),(1.62,1.44,.20,.15,-.025),(.50,1.52,.19,.25,.02),(.48,1.86,.18,.13,-.01),(.10,1.76,.15,.20,.03),(.12,1.44,.22,.17,-.02),(-.28,1.62,.17,.23,.01),(-1.25,1.72,.18,.24,-.02),(-1.62,1.55,.24,.18,.03),(-2.02,1.74,.16,.21,-.01),(4.62,1.66,.17,.23,.02),(4.95,1.48,.20,.15,-.03),(4.64,1.30,.20,.15,.01))]
    return old_photos(spots,seed=seed)
def ceiling_stains(seed=2):
    """render script"""
    out=[];r=random.Random(seed)
    for x,y,w,h in((.78,2.75,.95,1.3),(-.35,.55,1.2,.9),(1.55,4.35,1.1,.8),(-.3,-3.1,.9,1.2),(2.2,-.6,.8,.8)):
        sd=r.uniform(0,60)
        def al(a,v,e):
            d=a.M('ADD',e,a.M('MULTIPLY',a.M('SUBTRACT',a.noise(v,2.6,5,.6),.5),1.0));rg=a.M('ADD',a.M('MULTIPLY',a.mr(d,.74,.80,1,0),.30),a.M('MULTIPLY',a.M('MULTIPLY',a.mr(d,.60,.76),a.mr(d,.775,.80,1,0)),.55));return a.M('ADD',rg,a.M('MULTIPLY',a.M('MULTIPLY',a.mr(d,.34,.45),a.mr(d,.455,.48,1,0)),.35))
        out.append(_decal('天花水渍',w,h,(x,y,2.4565),(pi,0,r.uniform(-.3,.3)),(.21,.105,.030),al,.9,sd))
    return out
def club_light(tubes=.42,pool=34.,spread=78,warm=.30,ev=None):
    """render script"""
    S=bpy.context.scene
    for n in('灯管_亮','灯管_旧','灯管_闪'):_emit_mul(D.materials.get(n),tubes)
    fl=D.materials.get('灯管_闪');fc=next(iter(_fcs(fl.node_tree)),None) if fl else None;out=[]
    for i,y in enumerate((-4.24,-2.11,.02,2.15,4.28)):
        l=D.lights.new(f'亮池_{i}','AREA');l.shape='RECTANGLE';l.size=.16;l.size_y=1.15;l.spread=math.radians(spread);e=pool*(.55 if i==1 else .8 if i==0 else 1.);l.energy=e;l.color=((1,.90,.72),(1,.74,.46),(1,.88,.68),(1,.93,.80),(1,.89,.70))[i];o=_link(D.objects.new(l.name,l));o.location=(.35,y,2.345);o.visible_camera=False;out.append(o)
        if i==3 and fc:
            last=None
            for f in range(0,S.frame_end+2):
                v=round(e*(.50+.5*min(1.,fc.evaluate(f)/40)),2)
                if v!=last:l.energy=v;l.keyframe_insert('energy',frame=f);last=v
            for c in _fcs(l):
                for k in c.keyframe_points:k.interpolation='CONSTANT'
    for n in('灯_吧台小灯',):
        o=D.objects.get(n)
        if o:o.data.energy*=1+warm
    if ev is not None:S.view_settings.exposure=ev
    return out
def bar_mess(seed=8):
    """render script"""
    r=random.Random(seed);out=[];co=_flat('硬币',(.48,.46,.42),.3,1.,.3,300);cu=_flat('铜子',(.40,.17,.07),.35,1.,.3,300);be=_flat('豆',(.040,.017,.008),.4,0,.3,200);np_=_flat('纸餐巾',(.74,.72,.67),.95,0,.08,30,.3)
    for cx,cy,z in((-1.80,1.35,1.0755),(-1.78,3.30,1.0755),(.36,3.24,.7196),(1.72,.18,.7196)):
        for i in range(r.randint(4,7)):
            a=r.uniform(0,6);d=r.uniform(.01,.075);q=r.random()<.35;b=_B();R_,h=(.0095,.0013) if q else r.choice(((.0121,.0017),(.0106,.0016)));b.lathe([(.0001,0),(R_,0),(R_,h),(R_*.93,h*1.05),(R_*.90,h*.88),(.0001,h*.88)],cu if q else co,28);out.append(b.done('硬币',(cx+d*math.cos(a),cy+d*math.sin(a),z+i*.00012),(0,0,a)))
        for i in range(r.randint(1,4)):
            a=r.uniform(0,6);b=_B();b.lathe([(.0001,-.0048),(.0026,-.0036),(.0036,0),(.0026,.0036),(.0001,.0048)],be,12);o=b.done('掉的豆',(cx+.12*math.cos(a),cy+.11*math.sin(a),z+.0024),(pi/2,0,a));o.scale=(1,.68,1);out.append(o)
    for i,(x,y,z) in enumerate(((-1.86,1.62,1.0755),(.02,3.24,.7196),(2.16,.62,.7196))):out.append(_tissue((x,y,z+.015),.024,i+30,np_))
    for i,(x,y,z,w) in enumerate(((-1.82,1.95,1.0757,.30),(-1.80,3.05,1.0757,.26),(.30,3.60,.7197,.30))):
        sd=i*3.
        def al(a,v,e):
            vo=a.n('TexVoronoi',{'Vector':a.map(v,(1,1,0)),'Scale':9.}).outputs['Distance'];return a.M('MULTIPLY',a.M('MULTIPLY',a.mr(vo,.165,.178),a.mr(vo,.196,.208,1,0)),a.M('MULTIPLY',a.mr(e,.7,1.,1,0),a.mr(a.noise(v,16,2),.4,.55,0,.75)))
        out.append(_decal('杯底水圈',w,w,(x,y,z),(0,0,i),(.03,.018,.010),al,.04,sd))
    out+=[newspaper((-1.98,3.42,1.0755),.25)];return out
def newspaper(at,rz=0,name='折着的报纸'):
    """render script"""
    m=D.materials.get('DR_报纸')
    if not m:
        a=_N('DR_报纸');v=a.obj();x=a.xyz(v);ln=a.M('GREATER_THAN',a.M('PINGPONG',x[1],.0022),.0011);cl=a.M('GREATER_THAN',a.M('PINGPONG',a.M('ADD',x[0],.0),.0215),.0014);wd=a.mr(a.noise(a.map(v,(420,455,1)),1.,2),.40,.46);hd=a.M('LESS_THAN',x[1],.075);pic=a.M('MULTIPLY',a.M('LESS_THAN',a.M('ABSOLUTE',a.M('ADD',x[0],.030)),.040),a.M('LESS_THAN',a.M('ABSOLUTE',a.M('SUBTRACT',x[1],.028)),.030))
        t=a.M('MULTIPLY',a.M('MULTIPLY',ln,cl),a.M('MULTIPLY',wd,hd));hb=a.M('MULTIPLY',a.M('MULTIPLY',a.M('GREATER_THAN',x[1],.084),a.M('LESS_THAN',x[1],.108)),a.mr(a.noise(a.map(v,(95,14,1)),1.,2,.7),.47,.50));c=a.mix(a.M('MULTIPLY',t,.75),(.60,.565,.48),(.06,.06,.06));c=a.mix(a.M('MULTIPLY',hb,.85),c,(.03,.03,.03));c=a.mix(pic,c,a.mix(a.noise(v,34,5,.6),(.05,.05,.05),(.55,.52,.45)));a.set(Base_Color=c,Roughness=.9);m=a.m
    b=_B()
    for k in range(6):
        n=12;vs=[];w,h=.285-.002*(k%3),.24-.003*(k%2)
        for j in(0,1):
            for i in range(n+1):u=i/n;vs.append((-w/2+w*u+.002*(k%2),-h/2+h*j,.0012+k*.0013+.005*math.sin(pi*u)*(k/5)*(.6+.4*j)+(.004*(u**8))*k/5))
        b.add(vs,[(i,i+1,n+2+i,n+1+i) for i in range(n)],m)
    b.tube([(-.1425,-.12,.0046),(-.1425,.12,.0046)],.0036,m,8);return b.done(name,at,(0,0,rz))

def _fibre_patch(size,h,step,fibres,seed,wd=.00042,over=0.):
    """render script"""
    R=np.random.RandomState(seed);n=int(round((size+2*over)/step));g=(np.stack(np.meshgrid(np.arange(n),np.arange(n)),-1).reshape(-1,2)+.5)*step-(size+2*over)/2;g=g+(R.rand(*g.shape)-.5)*step*.75;m=len(g);lean=(R.rand(m,2)-.5)*h*.50+np.array([.10,.04])*h;H=h*(.84+.24*R.rand(m))
    vs=[];K=fibres;ph=R.rand(m)*6.283
    a=(ph[:,None]+np.arange(K)[None]*2.399);r0=.00035+.00075*np.sqrt((np.arange(K)+.5)/K)[None]*np.ones((m,1));tw=1.5+R.rand(m)[:,None]*1.2;wa=R.rand(m,K)*6.283;hk=H[:,None]*(.80+.34*R.rand(m,K));sp=1.0+1.25*R.rand(m,K)
    L=[]
    for t,wf in((0.,1.),(.45,1.),(.80,.95),(1.,.45)):
        rr=r0*(1+(sp-1)*t**1.6*1.5);x=g[:,0,None]+lean[:,0,None]*t**1.5+rr*np.cos(a+tw*t);y=g[:,1,None]+lean[:,1,None]*t**1.5+rr*np.sin(a+tw*t);z=hk*(t-.16*t**4*sp);dx,dy=np.cos(wa+t*1.4)*wd*wf/2,np.sin(wa+t*1.4)*wd*wf/2;L.append(np.stack([np.stack([x-dx,y-dy,z],-1),np.stack([x+dx,y+dy,z],-1)],2))
    A=np.stack(L,2);N=m*K;A=A.reshape(N,8,3);b=np.arange(N)[:,None]*8;F=np.concatenate([b+np.array([[0,1,3,2]]),b+np.array([[2,3,5,4]]),b+np.array([[4,5,7,6]])],0)
    me=D.meshes.new('绒片');me.vertices.add(N*8);me.vertices.foreach_set('co',A.astype('f4').ravel());me.loops.add(len(F)*4);me.loops.foreach_set('vertex_index',F.ravel().astype('i4'));me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(len(F),dtype='i4')*4);me.update();me.validate();me.shade_smooth()
    at=me.attributes.new('yr','FLOAT','POINT');at.data.foreach_set('value',np.repeat(np.repeat(R.rand(m),K),8).astype('f4'));return me
def _carpet_mat(color,h,tread,worn):
    a=_N('真绒地毯');x=a.xyz(a.obj());p=a.geo();yr=a.n('Attribute',attribute_name='yr').outputs['Fac'];pr=a.n('Attribute',attribute_name='pr',attribute_type='INSTANCER').outputs['Fac'];z=a.mr(x[2],0.,h*1.05,0.,1.,False);X=a.xyz(p)
    c=a.mix(yr,[k*.70 for k in color],[min(1,k*1.32+.004) for k in color]);big=a.noise(p,1.2,6,.65);c=a.mix(1.,c,a.mix(a.mr(big,.32,.7),(.80,.80,.82),(1.12,1.08,1.05)),'MULTIPLY')
    if tread:
        lit=0.
        for k,(rot,lo) in enumerate(((.15,0.),(1.25,3.7),(-.75,8.1))):
            v=a.map(p,(1,.42,0),(lo,lo*.6,0),(0,0,rot));vo=a.n('TexVoronoi',{'Vector':a.n('VectorMath',{0:v,1:a.n('VectorMath',{0:a.n('TexNoise',{'Vector':p,'Scale':7.}).outputs[1],1:(.05,.05,0)},operation='MULTIPLY').outputs[0]}).outputs[0],'Scale':5.});q=a.M('MULTIPLY',a.mr(vo.outputs['Distance'],.18,.32,1,0),a.M('SUBTRACT',a.rgb(vo.outputs['Color'])[k],.5));lit=q if k==0 else a.M('ADD',lit,q)
        f=a.M('ADD',1.,a.M('MULTIPLY',lit,.75*tread));c=a.mix(1.,c,a.n('CombineColor',{0:f,1:f,2:f}).outputs[0],'MULTIPLY')
    if worn:c=a.mix(a.M('MULTIPLY',a.mr(a.noise(p,1.9,6,.7),.48,.72),.55*worn),c,[k*.35+.018 for k in color])
    st=a.n('TexVoronoi',{'Vector':a.map(p,(1,1,0)),'Scale':.9}).outputs['Distance'];c=a.mix(a.M('MULTIPLY',a.mr(a.M('ADD',st,a.M('MULTIPLY',a.noise(p,20,4),.10)),.10,.14,1,0),.45*worn),c,(.030,.011,.009))
    c=a.mix(a.M('MULTIPLY',pr,.42),c,[k*.45 for k in color]);dep=a.M('ADD',.24,a.M('MULTIPLY',a.M('POWER',z,1.2),.95));c=a.mix(1.,c,a.n('CombineColor',{0:dep,1:dep,2:dep}).outputs[0],'MULTIPLY')
    a.set(Base_Color=c,Roughness=.72,Specular_IOR_Level=.22,Sheen_Weight=.10,Sheen_Roughness=.4);tl=a.n('BsdfTranslucent',{'Color':c});mx=a.n('MixShader',{0:.28,1:a.b.outputs[0],2:tl.outputs[0]});a.t.links.new(mx.outputs[0],a.out.inputs[0]);return a.m
def _gn(name):
    g=D.node_groups.new(name,'GeometryNodeTree')
    for d in('INPUT','OUTPUT'):g.interface.new_socket('Geometry',in_out=d,socket_type='NodeSocketGeometry')
    def nd(t,ins=None,**k):
        n=g.nodes.new(t)
        for q,v in k.items():setattr(n,q,v)
        for q,v in(ins or {}).items():
            i=next(s for s in n.inputs if s.enabled and s.name==q) if isinstance(q,str) else n.inputs[q]
            if isinstance(v,bpy.types.NodeSocket):g.links.new(v,i)
            else:i.default_value=v
        return n
    return g,nd,nd('NodeGroupInput'),nd('NodeGroupOutput')
def carpet(area=(-4.5,4.5,0.,12.),press=None,soft=None,color=(.150,.016,.026),height=.0115,z0=0.,tread=1.,worn=1.,holes=(),litter=160,seed=3,name='真绒地毯'):
    """render script"""
    m=_carpet_mat(color,height,tread,worn);out=[];R=np.random.RandomState(seed);T=.12;t=.020
    def lib(nm,meshes):
        c=D.collections.new(nm);b=bpy.context.scene.collection;b.children.link(c)
        for i,me in enumerate(meshes):me.materials.append(m);o=D.objects.new(f'{nm}_{i}',me);c.objects.link(o)
        vl=next(x for x in bpy.context.view_layer.layer_collection.children if x.collection==c);vl.exclude=True;return c
    big=lib(name+'_大片',[_fibre_patch(T,height,.0027,8,seed*10+i) for i in range(4)])
    P=[]
    if press:
        P=[D.objects[p] if isinstance(p,str) else p for p in(press if isinstance(press,(list,tuple)) else [press])];_upd()
        if soft is None:
            c=[p.matrix_world@V(q) for p in P for q in p.bound_box];soft=(min(q.x for q in c),max(q.x for q in c),min(q.y for q in c),max(q.y for q in c))
    x0,x1,y0,y1=area;xs=np.arange(x0+T/2,x1,T);ys=np.arange(y0+T/2,y1,T);g=np.stack(np.meshgrid(xs,ys),-1).reshape(-1,2);keep=np.ones(len(g),bool)
    if soft:
        s=[x0+math.floor((soft[0]-x0)/T+.01)*T,x0+math.ceil((soft[1]-x0)/T-.01)*T,y0+math.floor((soft[2]-y0)/T+.01)*T,y0+math.ceil((soft[3]-y0)/T-.01)*T];s=[max(s[0],x0),min(s[1],x1),max(s[2],y0),min(s[3],y1)];keep&=~((g[:,0]>s[0])&(g[:,0]<s[1])&(g[:,1]>s[2])&(g[:,1]<s[3]))
    for h in holes:keep&=~((g[:,0]>h[0])&(g[:,0]<h[1])&(g[:,1]>h[2])&(g[:,1]<h[3]))
    def scatter(nm,pts,col,isz,ray):
        me=D.meshes.new(nm);me.from_pydata(np.c_[pts,np.full(len(pts),z0)].tolist(),[],[]);o=_link(D.objects.new(nm,me));G,nd,gi,go=_gn(nm);L=G.links;pos=nd('GeometryNodeInputPosition').outputs[0]
        def rnd(lo,hi,sd,ty='FLOAT'):
            n=nd('FunctionNodeRandomValue',data_type=ty);q=[i for i in n.inputs if i.enabled and i.name in('Min','Max')];q[0].default_value,q[1].default_value=lo,hi;n.inputs['Seed'].default_value=sd;return next(i for i in n.outputs if i.enabled)
        M=lambda op,a,b=0.:nd('ShaderNodeMath',{0:a,1:b},operation=op).outputs[0];geo=gi.outputs[0];rot=nd('ShaderNodeCombineXYZ',{2:nd('ShaderNodeMath',{0:M('MULTIPLY',nd('FunctionNodeRandomValue',{'Seed':5}).outputs[1],3.9999),1:0.},operation='FLOOR').outputs[0]});rz=M('ADD',M('MULTIPLY',M('FLOOR',rnd(0.,3.9999,5)),pi/2),rnd(-.10,.10,6) if ray else 0.);rot=nd('FunctionNodeEulerToRotation',{0:nd('ShaderNodeCombineXYZ',{2:rz}).outputs[0]}).outputs[0];sc=nd('ShaderNodeCombineXYZ',{0:1.,1:1.,2:rnd(.93,1.07,7)}).outputs[0];pr=None
        if ray:
            hz=None;nrm=None
            for p in P:
                oi=nd('GeometryNodeObjectInfo',{'Object':p},transform_space='RELATIVE');rc=nd('GeometryNodeRaycast');L.new(oi.outputs['Geometry'],rc.inputs['Target Geometry']);src=next(i for i in rc.inputs if i.name=='Source Position');L.new(nd('ShaderNodeVectorMath',{0:pos,1:(0,0,.5)}).outputs[0],src);next(i for i in rc.inputs if i.name=='Ray Direction').default_value=(0,0,-1);next(i for i in rc.inputs if i.name=='Ray Length').default_value=1.2
                hit=rc.outputs['Is Hit'];pz=nd('ShaderNodeSeparateXYZ',{0:rc.outputs['Hit Position']}).outputs[2];q=nd('GeometryNodeSwitch',input_type='FLOAT');L.new(hit,q.inputs['Switch']);f=[i for i in q.inputs if i.enabled and i.name in('False','True')];f[0].default_value=z0 if hz is None else 0.;L.new(pz,f[1])
                if hz is not None:L.new(hz,f[0])
                hz=q.outputs[0];q=nd('GeometryNodeSwitch',input_type='VECTOR');L.new(hit,q.inputs['Switch']);f=[i for i in q.inputs if i.enabled and i.name in('False','True')];f[0].default_value=(0,0,1);L.new(rc.outputs['Hit Normal'],f[1])
                if nrm is not None:L.new(nrm,f[0])
                nrm=q.outputs[0]
            dz=M('SUBTRACT',z0,hz);pr=nd('ShaderNodeMapRange',{0:dz,1:.002,2:.020,3:0.,4:1.},interpolation_type='SMOOTHSTEP').outputs[0];sp=nd('GeometryNodeSetPosition',{'Geometry':geo,'Offset':nd('ShaderNodeCombineXYZ',{2:M('MULTIPLY',dz,-1.)}).outputs[0]});geo=sp.outputs[0];al=nd('FunctionNodeAlignRotationToVector',{'Rotation':rot,'Vector':nrm},axis='Z');rot=al.outputs[0];sc=nd('ShaderNodeCombineXYZ',{0:1.04,1:1.04,2:M('MULTIPLY',rnd(.90,1.10,7),M('SUBTRACT',1.,M('MULTIPLY',pr,.74)))}).outputs[0]
        ci=nd('GeometryNodeCollectionInfo',{'Collection':col,'Separate Children':True,'Reset Children':True});ip=nd('GeometryNodeInstanceOnPoints',{'Points':geo,'Instance':ci.outputs[0],'Pick Instance':True,'Rotation':rot,'Scale':sc});ix=next(i for i in ip.inputs if i.name=='Instance Index');n=nd('FunctionNodeRandomValue',data_type='INT');q=[i for i in n.inputs if i.enabled and i.name in('Min','Max')];q[0].default_value,q[1].default_value=0,isz-1;n.inputs['Seed'].default_value=9;L.new(next(i for i in n.outputs if i.enabled),ix);geo=ip.outputs[0]
        if pr is not None:

            st=nd('GeometryNodeStoreNamedAttribute',{'Name':'pr'},data_type='FLOAT',domain='POINT');src=ip.inputs['Points'].links[0].from_socket;L.new(gi.outputs[0],st.inputs['Geometry']);v=next(i for i in st.inputs if i.name=='Value' and i.enabled);L.new(pr,v);L.new(st.outputs[0],sp.inputs['Geometry'])
        L.new(geo,go.inputs[0]);o.modifiers.new(nm,'NODES').node_group=G;out.append(o);return o
    if keep.any():scatter(name,g[keep],big,4,False)
    if soft:
        sm=lib(name+'_小片',[_fibre_patch(t,height,.0025,8,seed*10+50+i,over=.0012) for i in range(8)]);nx,ny=round((s[1]-s[0])/t),round((s[3]-s[2])/t);q=np.stack(np.meshgrid(s[0]+(np.arange(nx)+.5)*t,s[2]+(np.arange(ny)+.5)*t),-1).reshape(-1,2);k=np.ones(len(q),bool)
        for h in holes:k&=~((q[:,0]>h[0])&(q[:,0]<h[1])&(q[:,1]>h[2])&(q[:,1]<h[3]))
        scatter(name+'_软区',q[k]+(R.rand(int(k.sum()),2)-.5)*t*.12,sm,8,True)
    if litter:
        r=random.Random(seed);b=_B();ms=[_flat('线头白',(.62,.58,.52),.9,0,.1),_flat('线头黑',(.02,.02,.022),.9,0,.1),_flat('碎叶',(.05,.085,.025),.6,0,.4,80)]
        for i in range(litter):
            c=V((r.uniform(x0,x1),r.uniform(y0,y1),z0+height*r.uniform(.72,1.0)));a=r.uniform(0,6.3);L_=r.uniform(.004,.018)
            if i%5<3:b.tube([c+V((math.cos(a+r.uniform(-.6,.6)*k)*L_*k*.33,math.sin(a+r.uniform(-.6,.6)*k)*L_*k*.33,.0008*math.sin(k*2))) for k in range(4)],.00018,ms[i%5==0],4)
            else:
                w=r.uniform(.0012,.0035);u=V((math.cos(a),math.sin(a),r.uniform(-.4,.4)));v=V((-math.sin(a),math.cos(a),r.uniform(-.4,.4)));b.add([c-u*w-v*w*.6,c+u*w-v*w*.4,c+u*w*.7+v*w*.8,c-u*w*.9+v*w*.5],[(0,1,2,3)],ms[0] if i%5==3 else ms[2])
        out.append(b.done(name+'_杂屑'))
    return out

def _paintmat(name,c,seed=0):
    """render script"""
    m=D.materials.get('DR_铁皮_'+name)
    if m:return m
    a=_N('DR_铁皮_'+name);v=a.obj();rest=a.n('Attribute',attribute_name='rest').outputs['Vector'];v=rest;nz=a.noise(a.map(v,loc=(seed,)*3),75,6,.72);ed=a.n('Attribute',attribute_name='edge').outputs['Fac'];k=a.M('ADD',nz,a.M('MULTIPLY',ed,.30));chip=a.mr(k,.70,.715);pri=a.mr(k,.675,.69)
    sc=a.noise(a.map(v,(14,240,170),rot=(.2,.4,.5)),1.,3,.6);scr=a.M('MULTIPLY',a.mr(sc,.69,.71),a.mr(a.noise(v,32,3),.5,.6));q=a.noise(v,38,5,.65);col=a.mix(a.mr(q,.35,.75,0,.55),c,[x*.45 for x in c]);col=a.mix(a.mr(a.noise(v,17,4),.5,.8,0,.35),col,(.10,.07,.05))
    met=a.mix(a.mr(a.noise(v,150,5,.7),.42,.60),(.30,.29,.28),(.14,.050,.020));col=a.mix(pri,col,(.30,.27,.23));bare=a.M('MAXIMUM',chip,a.M('MULTIPLY',scr,.8));col=a.mix(bare,col,met);h=a.M('SUBTRACT',1.,a.M('MAXIMUM',pri,scr))
    a.set(Base_Color=col,Metallic=a.M('MULTIPLY',bare,.75),Roughness=a.M('ADD',a.mr(q,.3,.7,.22,.42),a.M('MULTIPLY',bare,.18)),Coat_Weight=a.M('MULTIPLY',a.M('SUBTRACT',1.,pri),.5),Coat_Roughness=.12,Normal=a.bump(h,.7,.0006,a.bump(a.noise(v,60,3),.12,.0015)));return a.m
def toy_truck(at=(0,0,0),rot=0.,sc=1.,hit=None,snap=None,color=(.42,.020,.016),bed=(.50,.36,.13),seed=5,name='铁皮玩具卡车'):
    """render script"""
    ms=[_paintmat('红%.2f'%color[0],color,1),_paintmat('斗%.2f'%bed[0],bed,7),_flat('铁皮底',(.085,.080,.075),.45,.8,.4,60),_flat('车橡皮',(.022,.021,.020),.75,0,.5,70,.4),_flat('车镀铬',(.60,.58,.55),.22,1.,.45,80)];VV=[];FF=[];MI=[];TY=[];ED=[]
    def grid(fn,nu,nv,mi,ty,hole=None):
        k=len(VV)
        for j in range(nv+1):
            for i in range(nu+1):u,v=i/nu,j/nv;VV.append(tuple(fn(u,v)));TY.append(ty);ED.append(max(0,1-min(u*nu,(1-u)*nu,v*nv,(1-v)*nv)/1.6))
        for j in range(nv):
            for i in range(nu):
                if hole and hole((i+.5)/nu,(j+.5)/nv):
                    for q in(0,1,nu+1,nu+2):ED[k+j*(nu+1)+i+q]=.8
                    continue
                FF.append((k+j*(nu+1)+i,k+j*(nu+1)+i+1,k+(j+1)*(nu+1)+i+1,k+(j+1)*(nu+1)+i));MI.append(mi)
    L=lambda a,b,t:a+(b-a)*t
    sgn=lambda x:1 if x>=0 else -1

    for s in(-1,1):
        grid(lambda u,v,s=s:(L(-.008,.034-.010*max(0,v-.5)*1.5,u),s*(.0305-.0035*max(0,v-.45)**1.5*2+.0006*math.sin(u*pi)),L(.024,.084,v)),34,44,0,s,lambda u,v:.18<u<.84 and .56<v<.88)
    grid(lambda u,v:(.034-.010*max(0,v-.5)*1.5,L(-.0305,.0305,u)*(1-.10*max(0,v-.45)),L(.024,.084,v)),44,44,0,3,lambda u,v:.12<u<.88 and .60<v<.90 and abs(u-.5)>.03)
    grid(lambda u,v:(-.008,L(-.0305,.0305,u)*(1-.10*max(0,v-.45)),L(.024,.084,v)),44,40,0,4,lambda u,v:.30<u<.70 and .62<v<.84)
    grid(lambda u,v:(L(-.0115,.0305,u),L(-.0305,.0305,v)*.96,.084+.0040*(1-(2*u-1)**2)**.6*(1-(2*v-1)**4)**.5-.0006),36,48,0,5)

    def hood(u,v):
        a=L(-.06,pi+.06,v);y=-math.cos(a);z=math.sin(a);y=sgn(y)*abs(y)**.55;z=abs(z)**.62*sgn(z);w=L(.0245,.0215,u);lo=.0016*max(0,math.sin((u*5.5)*2*pi))*(1 if .15<u<.72 and (v<.17 or v>.83) else 0);return(L(.034,.079,u),y*(w+lo),.028+z*L(.0335,.0300,u))
    grid(hood,44,60,0,6);grid(lambda u,v:(.0792+.0016*math.sin(v*pi)+.0010*(math.sin(u*2*pi*11)>0),L(-.0205,.0205,u)*(1-.16*max(0,v-.75)*4*.5),L(.022,.0570,v)),66,24,4,7)

    for s in(-1,1):
        grid(lambda u,v,s=s:(.056-.0235*math.cos(L(-.10,pi+.12,u)),s*L(.0215,.0405,v),.0168+.0235*math.sin(L(-.10,pi+.12,u))-.0040*v**3),40,12,0,8*s);grid(lambda u,v,s=s:(L(-.010,.0335,u),s*L(.030,.0405,v),.0175-.0025*v**4),30,8,2,9*s)
    grid(lambda u,v:(.0875-.010*(2*u-1)**4,L(-.041,.041,u),L(.0125,.0215,v)+.0),60,6,4,10)

    for s in(-1,1):
        for q in(-1,1):grid(lambda u,v,s=s,q=q:(L(-.084,.080,u),s*.0145+q*.0022,L(.0155,.0235,v)),80,4,2,11)
    grid(lambda u,v:(L(-.080,.076,u),L(-.0175,.0175,v),.0238),70,14,2,11)

    rib=lambda u:.0017*max(0,math.sin(u*pi*2*5.5))**.7
    grid(lambda u,v:(L(-.090,-.0135,u),L(-.0330,.0330,v),.0320),60,44,1,12)
    for s in(-1,1):grid(lambda u,v,s=s:(L(-.090,-.0135,u),s*(.0330+.0035*v+rib(u)*min(1,v*8,(1-v)*8)),L(.0320,.0640,v)),80,26,1,13*s)
    for x,b in((-.0135,.006),(-.090,-.0045)):grid(lambda u,v,x=x,b=b:(x+b*v*.6,L(-.0330-.0035*v,.0330+.0035*v,u),L(.0320,.0640+(.010 if x>-.05 else 0),v)),56,26,1,14 if x>-.05 else 15)
    def rim(pts,r,mi,ty):
        k=len(VV);n=len(pts)
        for i,p in enumerate(pts):
            d=(V(pts[min(n-1,i+1)])-V(pts[max(0,i-1)])).normalized();u=d.orthogonal().normalized() if abs(d.z)>.5 else d.cross(V((0,0,1))).normalized();w=d.cross(u)
            for j in range(8):VV.append(tuple(V(p)+(u*math.cos(j*pi/4)+w*math.sin(j*pi/4))*r));TY.append(ty);ED.append(.75)
        for i in range(n-1):
            for j in range(8):FF.append((k+i*8+j,k+i*8+(j+1)%8,k+(i+1)*8+(j+1)%8,k+(i+1)*8+j));MI.append(mi)
    for s in(-1,1):rim([(L(-.093,-.0115,i/40),s*.0368,.0642) for i in range(41)],.0016,1,13*s)
    rim([(-.0928,L(-.0368,.0368,i/36),.0642) for i in range(37)],.0016,1,15);rim([(.0835,L(-.028,.028,i/20),.0170) for i in range(21)],.0011,2,10)
    for s in(-1,1):
        for r0,x0 in((0,0),):
            k=len(VV);pf=[(.0001,-.006),(.0035,-.0055),(.0062,-.001),(.0066,.0035),(.0058,.0042),(.0050,.0036),(.0001,.0046)]
            for r_,x in pf:
                for j in range(18):VV.append((.0745+x,s*.0275+r_*math.cos(j*pi/9),.0480+r_*math.sin(j*pi/9)));TY.append(16*s);ED.append(.3)
            for i in range(len(pf)-1):
                for j in range(18):FF.append((k+i*18+j,k+i*18+(j+1)%18,k+(i+1)*18+(j+1)%18,k+(i+1)*18+j));MI.append(4)
    co=np.array(VV);ty=np.array(TY);me=D.meshes.new(name);me.from_pydata(VV,[],FF)
    for q in ms:me.materials.append(q)
    me.polygons.foreach_set('material_index',MI);me.attributes.new('edge','FLOAT','POINT').data.foreach_set('value',np.clip(ED,0,1).astype('f4'));me.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',(co*1.).astype('f4').ravel());me.shade_smooth()
    o=_link(D.objects.new(name,me));o.location=at;o.rotation_euler=(0,0,rot);o.scale=(sc,)*3;s=o.modifiers.new('铁皮厚','SOLIDIFY');s.thickness=.00055;s.offset=0

    R=np.random.RandomState(seed);ph=R.rand(12)*6.283;ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1));x,y,z=co.T;H=z.max()
    fold=lambda x,y,k:np.abs(((x*math.cos(ph[k])+y*math.sin(ph[k]))*(26+9*k)+ph[k+1]+.35*np.sin(y*70+ph[k+2]))%2-1)
    def crush(d):
        und=np.exp(-(np.abs(x+.004)/.040)**4);kp=L(1,.075+.40*(1-und)*np.where(x>.03,.80,.95),d);cr=(.0105*fold(x,y,0)+.0055*fold(x,y,1)+.0028*fold(x,y,2))*(1-.45*und);zz=(z-.012)*kp;zz=np.maximum(zz,0)+(.0012+cr)*d;t=np.clip(z/H,0,1)

        buck=(.0105*np.sin(t*pi*3+ph[3]+x*55)+.0040*np.sin(t*pi*7+ph[4]))*np.sin(np.clip(t,0,1)*pi)**.5*d;side=np.abs(y)>.028;ends=np.isin(ty,(3,4,14,15,7))
        yy=y*(1+.20*d*und+.06*d)+np.where(side,np.sign(y)*(buck+.010*t*d*und),0)+.0035*np.sin(x*60+ph[5])*d;xx=x*(1+.05*d)+np.where(ends,buck*1.25+.008*t*d*np.sign(x),0)+.0030*np.sin(y*75+ph[6])*d
        ti=.13*d;zz=zz+np.maximum(0,np.abs(x)-.040)*math.tan(ti)*1.6+(np.where(np.abs(ty)==8,.010*(1-und),0)+np.where(np.abs(ty)==16,.004,0))*d;xx=xx+np.where(np.abs(ty)==16,.014,0)*d;yy=yy+np.where(np.abs(ty)==16,np.sign(y)*.010,0)*d;return np.stack([xx,yy-.006*d,zz+.012*(1-d)],1)
    jam=co.copy();w=ss(-.012,.034,y)*np.exp(-(x/.030)**2);jam[:,1]-=w*(.011+.003*fold(x,z,1));jam[:,2]-=.006*w*np.clip(z/H,0,1);jam[:,2]+=.0035*np.clip((x-.02)/.06,0,1)
    mid=crush(.58);mid[:,2]=np.where(y>0,mid[:,2]*.85,mid[:,2]*1.12);flat=crush(1.);flat[:,2]=np.maximum(flat[:,2],.0006);o.shape_key_add(name='好',from_mix=False)
    for nm,c in(('顶住',jam),('裂',mid),('扁',flat)):k=o.shape_key_add(name=nm,from_mix=False);k.data.foreach_set('co',c.astype('f4').ravel());k.slider_max=1.3
    out=[o];kb=me.shape_keys.key_blocks;TR=.0162
    for i,(wx,s) in enumerate(((.056,-1),(.056,1),(-.060,-1),(-.060,1))):
        b=_B();n=48;pf=[(.0082,-.0062),(.0135,-.0066),(.0156,-.0052),(TR,-.0030),(TR,.0030),(.0156,.0052),(.0135,.0066),(.0082,.0062)];k0=len(b.v);b.lathe(pf,ms[3],n)
        b.v=[(px*(1-.035*(j%2)*(math.hypot(px,py)>.0158)),py*(1-.035*(j%2)*(math.hypot(px,py)>.0158)),pz) for j,(px,py,pz) in enumerate(b.v)]
        for q in(-1,1):b.lathe([(.0088,q*.0060),(.0080,q*.0050),(.0052,q*.0046),(.0044,q*.0066),(.0028,q*.0078),(.0001,q*.0081)],ms[0] if i%2 else ms[4],28)
        b.lathe([(.0018,-.010),(.0018,.010)],ms[2],10);w=b.done('玩具轮',(wx,s*.0325,TR),(pi/2,0,0));w.parent=o;w.rotation_mode='XYZ';out.append(w)
        if snap:
            r=random.Random(seed*9+i);p0=V(w.location);e=V((wx*1.35+r.uniform(-.02,.03),s*.0325+(-1 if s<0 else 1)*r.uniform(.035,.085)-.02,.0072));e.y=e.y if s<0 else min(e.y,.085);a0=V((pi/2,0,0));a1=V((r.uniform(-.12,.12),r.uniform(-.12,.12),r.uniform(-3,3)))
            for f in range(snap,snap+20):t=(f-snap)/19;u=1-(1-t)**2.2;w.location=p0.lerp(e,u)+V((0,0,.032*math.sin(pi*min(1,t*1.7))*(1 if t<.59 else 0)+.004*math.sin(pi*max(0,(t-.59)/.41))));w.rotation_euler=a0.lerp(a1,min(1,t*1.5)**.8);w.keyframe_insert('location',frame=f);w.keyframe_insert('rotation_euler',frame=f)
            _setlin(w)
    b=_B();[b.tube([(ax,-.030,TR),(ax,.030,TR)],.0016,ms[2],8) for ax in(.056,-.060)];ax=b.done('玩具轴');ax.parent=o;out.append(ax)
    if snap:
        hit=hit or snap-18
        for nm,ks in(('顶住',[(0,0),(hit-1,0),(hit+3,.45),(snap-3,1.),(snap-1,1.18),(snap,0)]),('裂',[(0,0),(snap-1,0),(snap,.85),(snap+1,.50),(snap+2,0)]),('扁',[(0,0),(snap-1,0),(snap,.10),(snap+1,.55),(snap+2,1.02),(snap+4,.97),(snap+6,1.)])):
            for f,v in ks:kb[nm].value=v;kb[nm].keyframe_insert('value',frame=f)
        _setlin(me.shape_keys)
        for v,f in((False,0),(True,snap)):ax.hide_render=v;ax.keyframe_insert('hide_render',frame=f)
        ax.hide_render=False
    return out
