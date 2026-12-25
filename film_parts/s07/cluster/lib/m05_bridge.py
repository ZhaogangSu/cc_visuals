"""render script"""
import bpy,math,random,os
import numpy as np
from mathutils import Vector as V,Matrix

TOWERS=(137.,-137.)
LANES_W=(10.73,14.39,18.05)
HEARSE_Y=14.39
LANES_E=(-10.73,-14.39,-18.05)
LANE_W=3.66
ROAD=(7.05,23.53)
LINES=(8.9,12.56,16.22,19.88)
DASH=(12.19,3.05)
LAMP_STEP=45.72; LAMP_Z=10.4
LAMP_X0=11.
GANTRY=(('W',88.),('W',-196.),('E',-60.))
JOINTS=(247.,-247.)
WATER_Z=-41.; TOP_Z=42.
LEAN=math.tan(math.radians(5))
SPEED=dict(W=(27.,0,22.),E=(27.,25.,22.5))
LIB=os.path.dirname(os.path.abspath(__file__)); D=bpy.data; pi=math.pi

def _vn(x,y,k=0):
    xi=np.floor(x).astype(np.int64);yi=np.floor(y).astype(np.int64);fx=x-xi;fy=y-yi;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
    def h(a,b):
        n=(a*374761393+b*668265263+k*974711)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return ((n^(n>>16))&0xffff)/65535.
    return (h(xi,yi)*(1-fx)+h(xi+1,yi)*fx)*(1-fy)+(h(xi,yi+1)*(1-fx)+h(xi+1,yi+1)*fx)*fy
def _fbm(x,y,k=0,o=4,r=.5):
    x=np.asarray(x,float);y=np.asarray(y,float);s=0;a=1;t=0
    for i in range(o): s=s+a*_vn(x*2**i+i*17.3,y*2**i+i*9.1,k+i);t+=a;a*=r
    return s/t
def _ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

class Buf:
    def __init__(s): s.v=[];s.f=[];s.m=[]
    def add(s,v,f,m=0):
        n=len(s.v);s.v+=[tuple(p) for p in v];s.f+=[tuple(i+n for i in q) for q in f];s.m+=[m]*len(f)
    def box(s,c,d,m=0,ch=0,R=None):
        """render script"""
        a,b,h=d[0]/2,d[1]/2,d[2]/2
        if ch:
            P=[(-a+ch,-b),(a-ch,-b),(a,-b+ch),(a,b-ch),(a-ch,b),(-a+ch,b),(-a,b-ch),(-a,-b+ch)];v=[]
            for z,i in((-h,ch),(-h+ch,0),(h-ch,0),(h,ch)): v+=[(x*(1-i/a),y*(1-i/b),z) for x,y in P]
            f=[(r*8+j,r*8+(j+1)%8,r*8+8+(j+1)%8,r*8+8+j) for r in range(3) for j in range(8)]+[tuple(range(8))[::-1],tuple(range(24,32))]
        else:
            v=[(x,y,z) for z in(-h,h) for x,y in((-a,-b),(a,-b),(a,b),(-a,b))];f=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)]
        c=V(c);s.add([c+(R@V(p) if R else V(p)) for p in v],f,m)
    def tube(s,P,r,m=0,n=8,cap=True):
        """render script"""
        P=[V(p) for p in P];r=[r]*len(P) if not hasattr(r,'__len__') else r;v=[];a=None
        for i,p in enumerate(P):
            t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
            a=t.orthogonal().normalized() if a is None else (a-t*a.dot(t)).normalized();b=t.cross(a)
            v+=[p+(a*math.cos(2*pi*j/n)+b*math.sin(2*pi*j/n))*r[i] for j in range(n)]
        f=[(i*n+j,i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j) for i in range(len(P)-1) for j in range(n)]
        if cap: f+=[tuple(range(n))[::-1],tuple(range((len(P)-1)*n,len(P)*n))]
        s.add(v,f,m)
    def lathe(s,c,prof,m=0,n=16):
        """render script"""
        v=[(c[0]+r*math.cos(2*pi*j/n),c[1]+r*math.sin(2*pi*j/n),c[2]+z) for r,z in prof for j in range(n)];k=len(prof)
        s.add(v,[(i*n+j,i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j) for i in range(k-1) for j in range(n)]+[tuple(range((k-1)*n,k*n))],m)
    def prism(s,prof,x0,x1,m=0,cap=True,xs=None):
        """render script"""
        X=xs or[x0,x1];k=len(prof);v=[(x,y,z) for x in X for y,z in prof]
        f=[(i*k+j,i*k+k+j,i*k+k+(j+1)%k,i*k+(j+1)%k) for i in range(len(X)-1) for j in range(k)]
        if cap: f+=[tuple(range(k)),tuple(range((len(X)-1)*k,len(X)*k))[::-1]]
        s.add(v,f,m)
    def mesh(s,name,mats,smooth=None):
        me=D.meshes.new(name);me.from_pydata(s.v,[],s.f)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index',s.m)
        import bmesh;b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
        if smooth is not None: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.set_sharp_from_angle(angle=math.radians(smooth))
        me.update();return me
def _grid(name,X,Y,Z,mats,attr=None,mask=None):
    """render script"""
    a,b=X.shape;I=np.arange(a*b).reshape(a,b);q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1)
    if mask is not None: q=q[mask[:-1,:-1]|mask[1:,:-1]|mask[1:,1:]|mask[:-1,1:]]
    q=q.reshape(-1,4);use=np.unique(q);mp=np.zeros(a*b,int);mp[use]=np.arange(len(use));q=mp[q]
    me=D.meshes.new(name);co=np.stack([X,Y,Z],-1).reshape(-1,3)[use]
    me.vertices.add(len(co));me.vertices.foreach_set('co',co.astype('f').ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype('i'))
    me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i'));me.update(calc_edges=True)
    if len(me.polygons) and me.polygons[0].normal.z<0: me.flip_normals()
    me.polygons.foreach_set('use_smooth',[True]*len(q))
    for k,x in(attr or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',x.reshape(-1)[use].astype('f'))
    for m in mats: me.materials.append(m)
    return me

class Sh:
    def __init__(s,name,root,inst=False):
        s.m=D.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.o=s.n('OutputMaterial')
        tc=s.n('TexCoord');tc.object=root;s.p=tc.outputs['Object'];s.root=root
        x=s.n('SeparateXYZ');s.lk(s.p,x.inputs[0]);s.x,s.y,s.z=x.outputs
    def n(s,k,**p):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in p.items(): setattr(x,a,b)
        return x
    def lk(s,v,i):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        elif v is not None: i.default_value=v
    def f(s,op,a,b=None,c=None,cl=False):
        x=s.n('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)): s.lk(v,x.inputs[i])
        return x.outputs[0]
    def mul(s,*a):
        r=a[0]
        for b in a[1:]: r=s.f('MULTIPLY',r,b)
        return r
    def add(s,*a):
        r=a[0]
        for b in a[1:]: r=s.f('ADD',r,b)
        return r
    def inv(s,a): return s.f('SUBTRACT',1.,a)
    def ss(s,x,a,b,c=0.,d=1.):
        m=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)): s.lk(v,m.inputs[i])
        return m.outputs[0]
    def noise(s,sc,det=4,ro=.55,st=None,dist=0,off=0):
        v=s.p
        if st or off:
            mp=s.n('Mapping');s.lk(v,mp.inputs[0]);mp.inputs['Scale'].default_value=st or(1,1,1);mp.inputs['Location'].default_value=(off,off*.7,0);v=mp.outputs[0]
        n=s.n('TexNoise');s.lk(v,n.inputs['Vector'])
        for k,q in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',dist)): n.inputs[k].default_value=q
        return n.outputs[0]
    def vor(s,sc,feat='F1',dim='3D',v=None,out=0):
        n=s.n('TexVoronoi',feature=feat,voronoi_dimensions=dim);s.lk(v or s.p,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;return n.outputs[out]
    def mix(s,f,a,b):
        m=s.n('Mix',data_type='RGBA');s.lk(f,m.inputs[0])
        for v,i in((a,6),(b,7)): s.lk((*v,1.) if isinstance(v,tuple) else v,m.inputs[i])
        return m.outputs[2]
    def attr(s,n,obj=False): return s.n('Attribute',attribute_name=n,attribute_type='OBJECT' if obj else 'GEOMETRY').outputs['Fac']
    def knob(s,k):
        """render script"""
        v=s.n('Value');v.label=k;_drv(v.outputs[0],'default_value',s.root,k);return v.outputs[0]
    def bump(s,h,dist,st=1.,nrm=None):
        b=s.n('Bump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=dist;s.lk(h,b.inputs['Height']);s.lk(nrm,b.inputs['Normal']) if nrm else None;return b.outputs[0]
    def out(s,col,ro,me=0.,nrm=None,**k):
        b=s.n('BsdfPrincipled');s.lk((*col,1.) if isinstance(col,tuple) else col,b.inputs['Base Color']);s.lk(ro,b.inputs['Roughness']);s.lk(me,b.inputs['Metallic'])
        if nrm: s.lk(nrm,b.inputs['Normal'])
        for a,v in k.items(): s.lk((*v,1.) if isinstance(v,tuple) and 'Color' in a else v,b.inputs[a.replace('_',' ')])
        s.t.links.new(b.outputs[0],s.o.inputs[0]);return s.m
def _drv(owner,path,root,key,mult=1.):
    fc=owner.driver_add(path);d=fc.driver;d.type='SUM';w=d.variables.new();w.name='k';w.targets[0].id=root;w.targets[0].data_path=f'["{key}"]'
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    g=fc.modifiers.new('GENERATOR');g.coefficients=(0.,mult)

def _mats(root,nm):
    M={};S=lambda k:Sh(f'{nm}_{k}',root)

    s=S('road');d=s.f('ABSOLUTE',s.y)
    wob=s.mul(s.f('SUBTRACT',s.noise(.9,3),.5),.05);dd=s.add(d,wob)
    big=s.noise(.11,4,.6);mid=s.noise(.8,5,.62);fine=s.noise(9,5,.7);lng=s.noise(1.1,5,.62,(.035,1.,1.),.4);lng2=s.noise(3.6,4,.6,(.05,1.,1.),0,31)
    grit=s.vor(21);grit2=s.vor(48)
    u=s.f('SUBTRACT',s.f('PINGPONG',s.f('SUBTRACT',d,LINES[0]),LANE_W/2),0.)
    tr=s.f('EXPONENT',s.mul(s.f('POWER',s.f('DIVIDE',s.f('SUBTRACT',u,.93),.36),2.),-1.));inl=s.mul(s.ss(d,LINES[0]-.2,LINES[0]+.4),s.ss(d,LINES[3]+.2,LINES[3]-.4));tr=s.mul(tr,inl,s.ss(lng,.25,.55,.35,1.))

    def band(c,w,e=.012): return s.ss(s.f('ABSOLUTE',s.f('SUBTRACT',s.add(d,s.mul(wob,.35)),c)),w/2+e,w/2-e)
    ph=s.f('FLOORED_MODULO',s.x,DASH[0]);dash=s.mul(s.ss(ph,-.0,.03),s.ss(ph,DASH[1]+.03,DASH[1]))
    lw=.17;pd=s.mul(s.add(band(LINES[1],lw),band(LINES[2],lw)),dash);pw=s.add(pd,band(LINES[3]+.05,lw));py=band(LINES[0]-.05,lw);pa=s.f('ADD',pw,py,cl=True)
    wn=s.add(s.mul(mid,.5),s.mul(fine,.35),s.mul(s.inv(grit),.22));wear=s.ss(wn,.56,.47,0.,1.);keep=s.f('MAXIMUM',wear,s.ss(big,.62,.45,0.,.35));chip=s.ss(grit2,.16,.30,.35,1.)
    paint=s.mul(pa,keep,chip)

    cv=s.n('Mapping');s.lk(s.p,cv.inputs[0]);cv.inputs['Scale'].default_value=(.10,.23,0);nn=s.n('TexNoise');s.lk(s.p,nn.inputs['Vector']);nn.inputs['Scale'].default_value=.9;nn.inputs['Detail'].default_value=5;mx=s.n('VectorMath',operation='MULTIPLY_ADD');s.lk(nn.outputs[1],mx.inputs[0]);mx.inputs[1].default_value=(.22,.22,0);s.lk(cv.outputs[0],mx.inputs[2])
    ck=s.vor(1.,'DISTANCE_TO_EDGE','2D',mx.outputs[0]);gate=s.ss(big,.47,.52);seal=s.mul(s.ss(ck,.012,.008),gate);crack=s.mul(s.ss(ck,.0022,.0008),s.inv(gate),s.ss(mid,.45,.55))

    side=s.f('MAXIMUM',s.ss(d,LINES[0]+.1,ROAD[0]+.2),s.ss(d,LINES[3]-.1,ROAD[1]-.7));sw=s.add(s.mul(lng,.55),s.mul(lng2,.25),s.mul(fine,.25))
    salt=s.mul(s.ss(sw,.44,.66),s.inv(s.mul(tr,.85)),s.add(.34,s.mul(side,.75)));salt=s.f('MAXIMUM',salt,s.mul(s.ss(s.add(sw,s.mul(side,.22)),.60,.74),side,.95))
    salt=s.f('MULTIPLY',salt,s.ss(grit,.55,.12,.45,1.15),cl=True)

    wet=s.mul(s.ss(s.add(s.mul(big,.7),s.mul(lng,.4)),.52,.66),s.add(s.mul(tr,.9),.12));wet=s.f('MULTIPLY',wet,s.inv(s.mul(salt,.8)),cl=True)
    oil=s.mul(s.ss(u,1.35,1.83),inl,s.ss(lng2,.38,.62),.5)
    c=s.mix(s.ss(grit2,.1,.55),(.060,.058,.055),(.030,.030,.031));c=s.mix(s.ss(mid,.35,.7,0,.6),c,(.075,.071,.066));c=s.mix(s.mul(tr,.35),c,(.085,.082,.078));c=s.mix(oil,c,(.012,.011,.010))
    c=s.mix(s.f('ADD',seal,crack,cl=True),c,(.006,.006,.006))
    pc=s.mix(s.f('DIVIDE',py,s.f('MAXIMUM',pa,.001),cl=True),(.62,.61,.57),(.62,.36,.045));pc=s.mix(s.ss(lng2,.4,.7,0,.55),pc,(.16,.15,.14));c=s.mix(paint,c,pc)
    c=s.mix(s.mul(salt,.80),c,(.50,.50,.49));c=s.mix(s.mul(wet,.55),c,(.012,.012,.013))
    r=s.add(s.ss(fine,.3,.7,.66,.86),s.mul(tr,-.16),s.mul(paint,-.20),s.mul(salt,.1));r=s.f('SUBTRACT',r,s.mul(seal,.38));r=s.n('Mix').outputs[0] if 0 else s.add(s.mul(r,s.inv(wet)),s.mul(wet,s.ss(mid,.3,.7,.10,.30)))
    h=s.add(s.mul(s.inv(grit),s.f('SUBTRACT',1.,s.mul(wet,.75)),.9),s.mul(fine,.8),s.mul(paint,.55),s.mul(salt,.5),s.mul(seal,.7),s.mul(crack,-1.6))
    M['road']=s.out(c,r,nrm=s.bump(h,.022,.8),Specular_IOR_Level=.5)

    def conc(k,a,b,streak=1.):
        s=S(k);g=s.noise(.5,6,.62);st=s.noise(2.2,5,.65,(1.,1.,.10));f=s.noise(14,4,.6);br=s.noise(5.,3,.5,(.12,1.,1.4),0,9)
        up=s.n('SeparateXYZ');s.lk(s.n('NewGeometry').outputs['Normal'],up.inputs[0]);uz=up.outputs[2]
        ao=s.n('AmbientOcclusion',samples=4);ao.inputs['Distance'].default_value=.45;cv=s.ss(ao.outputs[1],.85,.35)
        c=s.mix(s.ss(g,.3,.7),a,b);c=s.mix(s.mul(s.ss(st,.50,.72),.55*streak),c,(.055,.046,.038));c=s.mix(s.mul(cv,.7),c,(.030,.026,.022))
        du=s.mul(s.ss(uz,.4,.95),s.ss(s.add(s.mul(g,.5),s.mul(f,.5)),.38,.58));c=s.mix(s.mul(du,.8),c,(.62,.62,.61))
        lo=s.mul(s.ss(s.z,.75,.02),s.ss(s.z,-.4,-.05),s.ss(s.add(s.mul(st,.6),s.mul(f,.4)),.38,.6));c=s.mix(s.mul(lo,.75),c,(.46,.455,.44))
        r=s.add(s.ss(f,.3,.7,.42,.62),s.mul(du,.3),s.mul(cv,.2));h=s.add(s.mul(br,1.),s.mul(f,.35),s.mul(du,.7))
        return s.out(c,r,nrm=s.bump(h,.018,.6))
    M['conc']=conc('conc',(.30,.29,.27),(.21,.205,.195));M['tower']=conc('tower',(.42,.41,.385),(.32,.315,.30),.8)
    def paint(k,a,ro,me=0.,edge=(.33,.31,.29),am=.5):
        """render script"""
        s=S(k);g=s.noise(1.3,5,.6);f=s.noise(22,3,.55);up=s.n('SeparateXYZ');s.lk(s.n('NewGeometry').outputs['Normal'],up.inputs[0])
        pt=s.n('NewGeometry').outputs['Pointiness'];ed=s.mul(s.ss(pt,.53,.60),s.ss(g,.4,.6),am);c=s.mix(s.ss(g,.35,.7,0.,.5),a,tuple(q*.6 for q in a));c=s.mix(ed,c,edge)
        du=s.mul(s.ss(up.outputs[2],.55,.98),s.ss(s.add(s.mul(g,.6),s.mul(f,.4)),.42,.56));sl=s.mul(s.ss(s.noise(3.,5,.65,(1.,1.,.2),0,4),.52,.72),s.ss(s.z,6.,0.),.4);c=s.mix(s.f('MAXIMUM',s.mul(du,.75),sl),c,(.55,.55,.54))
        return s.out(c,s.add(ro,s.mul(s.f('SUBTRACT',g,.5),.3),s.mul(du,.4),s.mul(sl,.3)),me,s.bump(s.add(f,s.mul(du,2.)),.006,.5))
    M['steel']=paint('steel',(.115,.125,.13),.36);M['galv']=paint('galv',(.36,.37,.38),.38,.75);M['girder']=paint('girder',(.075,.10,.115),.42);M['signback']=paint('signback',(.30,.31,.31),.45,.6)

    s=S('cable');w=s.noise(6.,3,.6);M['cable']=s.out(s.mix(s.ss(w,.35,.7),(.50,.50,.49),(.27,.27,.27)),s.ss(w,.3,.7,.24,.44),.92,s.bump(w,.01,.4))
    s=S('collar');M['collar']=s.out((.035,.035,.037),s.ss(s.noise(5),.3,.7,.35,.6))

    s=S('snow');g=s.noise(1.6,5,.6);f=s.noise(16,5,.7);gr=s.vor(26);dirt=s.attr('dirt');dn=s.f('MULTIPLY',dirt,s.ss(s.add(s.mul(g,.5),s.mul(f,.5)),.36,.58),cl=True)
    c=s.mix(s.ss(gr,.0,.6),(.80,.80,.80),(.68,.69,.71));c=s.mix(dn,c,(.105,.096,.086));c=s.mix(s.mul(s.ss(f,.62,.72),dirt),c,(.03,.028,.026))
    M['snow']=s.out(c,s.ss(g,.3,.7,.55,.85),nrm=s.bump(s.add(s.mul(f,1.2),s.inv(gr)),.045,.8),Subsurface_Weight=.12,Subsurface_Radius=(.12,.10,.09))

    s=S('glue');g=s.noise(3,4);M['glue']=s.out((.20,.165,.10),s.ss(g,.3,.7,.10,.34),nrm=s.bump(g,.05,.5),Transmission_Weight=.35,IOR=1.45,Coat_Weight=.6)
    s=S('joint');g=s.noise(7,5,.65);M['joint']=s.out(s.mix(s.ss(g,.42,.62),(.24,.23,.22),(.085,.045,.024)),s.ss(g,.3,.7,.26,.62),.8,s.bump(g,.012,.5))
    s=S('black');M['black']=s.out((.004,.004,.004),.7)

    s=S('sign');g=s.noise(1.2,5,.6);dr=s.noise(3.,5,.65,(1.,1.,.12));f=s.noise(30,3);c=s.mix(s.ss(g,.3,.7,0,.6),(.004,.125,.068),(.006,.088,.052));c=s.mix(s.mul(s.ss(dr,.52,.74),.55),c,(.30,.31,.30))
    M['sign']=s.out(c,s.ss(dr,.3,.7,.26,.50),nrm=s.bump(f,.006,.4))
    s=S('legend');dr=s.noise(3.,5,.65,(1.,1.,.12));M['legend']=s.out(s.mix(s.ss(dr,.5,.74,0,.6),(.78,.78,.75),(.30,.30,.29)),.34)
    s=S('yellow');M['yellow']=s.out(s.mix(s.ss(s.noise(3.,5,.65,(1,1,.15)),.5,.75,0,.6),(.70,.36,.012),(.30,.25,.18)),.36)

    def em(k,col,st,key):
        s=S(k);e=s.n('Emission');e.inputs[0].default_value=(*col,1);s.lk(s.mul(s.knob(key),st),e.inputs[1]);s.t.links.new(e.outputs[0],s.o.inputs[0]);return s.m
    M['lens']=em('lens',WARM,38.,'lamp');M['beacon']=em('beacon',(1.,.03,.012),14.,'beacon');M['washlens']=em('washlens',(1.,.80,.58),10.,'wash')

    s=S('water');a=s.noise(.16,5,.55,(1.,.55,1.),.6);b=s.noise(.7,4,.55,(1.,.6,1.));M['water']=s.out((.0035,.007,.010),s.ss(s.noise(.05),.35,.7,.05,.16),nrm=s.bump(s.add(a,s.mul(b,.3)),1.6,.8),Specular_IOR_Level=.6)
    return M
WARM=(1.,.60,.27)

class _Kit:
    def __init__(s,name,root,L,near,seed): s.name,s.root,s.L,s.near=name,root,L,near;s.r=random.Random(seed);s.np=np.random.default_rng(seed);s.col=root.users_collection[0]
    def put(s,n,data,M=None):
        o=D.objects.new(f'{s.name}_{n}',data);s.col.objects.link(o);o.parent=s.root
        if M is not None: o.matrix_basis=M
        return o
    def isnear(s,x,g=0): return s.near[0]-g<=x<=s.near[1]+g
T=lambda x,y=0,z=0,rz=0,sx=1,sy=1,sz=1:Matrix.Translation((x,y,z))@Matrix.Rotation(rz,4,'Z')@Matrix.Diagonal((sx,sy,sz,1))

def _parapet(M,side,far=False,L=10.):
    """render script"""
    b=Buf();g=.018 if not far else 0
    P=[(0,-.35),(.45,-.35),(.45,1.03),(.42,1.07),(.20,1.07),(.17,1.03),(.115,.36),(.03,.12),(0,.08)]
    P=P[::-1];c=.03;Q=[(y+(c if y<.3 else -c),z-(c if z>1 else 0)) for y,z in P]
    b.prism(P,-L/2+g+c,L/2-g-c,0,cap=far)
    if not far:
        for sx in(-1,1):
            x0=sx*(L/2-g-c);x1=sx*(L/2-g);k=len(P);b.add([(x0,*p) for p in P]+[(x1,*q) for q in Q],[(j,(j+1)%k,k+(j+1)%k,k+j) for j in range(k)]+[tuple(range(k,2*k))],0)
    n=6 if far else 10
    for z,r in((1.36,.045),(1.62,.052)): b.tube([(-L/2,.30,z),(L/2,.30,z)],r,1,n,cap=False)
    for i in range(4):
        x=-L/2+1.25+2.5*i;b.box((x,.31,1.34),(.055,.13,.58),1,ch=0 if far else .012)
        if not far:
            b.box((x,.31,1.083),(.24,.21,.026),1,ch=.006)
            for u in(-1,1):
                for w in(-1,1): b.lathe((x+u*.085,.31+w*.07,1.096),[(.018,0),(.018,.03),(.009,.034)],1,6)
            b.box((x,.262,1.36),(.10,.02,.12),1,ch=.005)
    if not far:
        for z in(1.36,1.62): b.tube([(-L/2-.16,.30,z),(-L/2+.16,.30,z)],.062,1,10)
    v=b.v
    if side<0: b.v=[(x,-y,z) for x,y,z in v]
    return b.mesh('m05_parapet'+('_far' if far else ''),[M['conc'],M['galv']],40)
def _fence(M,far=False):
    b=Buf();L=10.
    b.box((0,0,.10),(L-.03,.22,.5),0,ch=.02)
    for i in range(4):
        x=-L/2+1.25+2.5*i;b.tube([(x,0,.3),(x,0,2.45),(x,-.12,2.62)],.038,1,6 if far else 8)
        if not far: b.box((x,0,.362),(.2,.16,.02),1,ch=.004)
    for z in(.55,2.35): b.tube([(-L/2,0,z),(L/2,0,z)],.026,1,6,cap=False)
    for i in range(0 if far else 66): b.tube([(-L/2+.075+i*.15,-.03,.52),(-L/2+.075+i*.15,-.03,2.38)],.0085,1,4,cap=False)
    return b.mesh('m05_fence',[M['conc'],M['steel']],40)
def _lamp(M):
    """render script"""
    b=Buf();b.box((0,0,.02),(.52,.52,.04),0,ch=.01)
    for i in range(4):
        a=pi/4+i*pi/2;c=(.27*math.cos(a),.27*math.sin(a),.04);b.lathe(c,[(.036,0),(.036,.04),(.030,.045)],0,6);b.lathe((c[0],c[1],.08),[(.016,0),(.016,.06),(.010,.065)],0,6)
    b.lathe((0,0,.04),[(.17,0),(.15,.03),(.125,.05),(.122,.3)],0,16)
    H=LAMP_Z-.12;b.tube([(0,0,.1),(0,0,2.5),(0,0,5.),(0,0,H-.9)],[.118,.105,.092,.070],0,14)
    b.box((.112,0,.75),(.03,.13,.28),0,ch=.012)
    A=[(0,0,H-.95),(0,-.05,H-.55),(0,-.28,H-.20),(0,-.75,H-.02),(0,-1.5,H+.05),(0,-2.15,H+.07)];b.tube(A,[.072,.062,.056,.05,.045,.042],0,10)
    b.lathe((0,0,H-1.02),[(.085,0),(.085,.12),(.06,.16)],0,12)
    b.box((0,-2.45,H+.09),(.30,.74,.085),0,ch=.022);b.box((0,-2.20,H+.145),(.16,.26,.06),0,ch=.015)
    for i in range(5): b.box((-.10+.05*i,-2.60,H+.148),(.010,.34,.035),0)
    b.box((0,-2.52,H+.040),(.23,.46,.018),1,ch=.005)
    b.lathe((0,-2.2,H+.17),[(.045,0),(.045,.05),(.03,.065)],0,10)
    G=[(.42,-.005),(.40,.03),(.335,.055),(.30,.045)];b.add([(r*math.cos(a)*(1+.10*math.sin(3*a+1)+.06*math.sin(5*a)),r*math.sin(a)*(1+.08*math.cos(2*a)+.05*math.sin(7*a)),z) for r,z in G for a in [2*pi*j/28 for j in range(28)]],[(i*28+j,i*28+(j+1)%28,i*28+28+(j+1)%28,i*28+28+j) for i in range(3) for j in range(28)],2)
    return b.mesh('m05_lamp',[M['galv'],M['lens'],M['glue']],35)

def _text(K,s,h,col):
    f=D.fonts.get('m05_sign.ttf') or D.fonts.load(f'{LIB}/m05_sign.ttf',check_existing=True)
    c=D.curves.new('m05_txt','FONT');c.body=s;c.font=f;c.size=h/.70;c.extrude=.006;c.bevel_depth=.0025;c.bevel_resolution=0;c.resolution_u=3;c.align_x='CENTER';o=D.objects.new('m05_txt',c);K.col.objects.link(o)
    bpy.context.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);D.curves.remove(c);me.materials.clear();me.materials.append(col);return me
def _panel(K,M,n,w,h,lines,at,face,arrows=0,mat='sign',leg='legend',r=.18):
    """render script"""
    R=Matrix(((0,0,1),(1,0,0),(0,1,0))) if face>0 else Matrix(((0,0,-1),(-1,0,0),(0,1,0)))
    base=Matrix.Translation(at)@R.to_4x4();b=Buf()
    def rr(w,h,r,z,k=6): return [(sx*(w/2-r)+r*math.cos(a0+pi/2*i/k),sy*(h/2-r)+r*math.sin(a0+pi/2*i/k),z) for sx,sy,a0 in((1,1,0),(-1,1,pi/2),(-1,-1,pi),(1,-1,1.5*pi)) for i in range(k+1)]
    A=rr(w-.02,h-.02,r,0);B=rr(w,h,r,-.01);C=rr(w,h,r,-.05);k=len(A);b.add(A+B+C,[(j,(j+1)%k,k+(j+1)%k,k+j) for j in range(k)]+[(k+j,k+(j+1)%k,2*k+(j+1)%k,2*k+j) for j in range(k)]+[tuple(range(k))],0);b.add(C,[tuple(range(k))[::-1]],1)
    A=rr(w-.10,h-.10,r-.04,.004);B=rr(w-.17,h-.17,r-.07,.004);b.add(A+B,[(j,(j+1)%k,k+(j+1)%k,k+j) for j in range(k)],2)
    for i in range(max(2,int(w/1.4))): b.box(((-.5+(i+.5)/max(2,int(w/1.4)))*w,0,-.10),(.09,h*.94,.10),1)
    if mat=='sign':
        for i in range(1,int(h/.6)): b.box((0,-h/2+i*.6,.0015),(w-.24,.006,.003),3)
    for i in range(arrows):
        x=(i-(arrows-1)/2)*LANE_W;y=-h/2+.52;b.add([(x+p[0]*.42,y+p[1]*.42,z) for z in(.012,.003) for p in((-.17,.8),(.17,.8),(.17,-.05),(.62,.30),(.62,-.12),(0,-.72),(-.62,-.12),(-.62,.30),(-.17,-.05))],[tuple(range(9)),*[(j,(j+1)%9,9+(j+1)%9,9+j) for j in range(9)]],2)
    K.put(f'sign_{n}',b.mesh('m05_sign',[M[mat],M['signback'],M[leg],M['black']],30),base)
    for i,(s,hh,y) in enumerate(lines): K.put(f'sign_{n}_t{i}',_text(K,s,hh,M[leg]),base@Matrix.Translation((0,y,.006)))
def _gantry(K,M,side,x,i):
    sg=1 if side=='W' else -1;y0,y1=ROAD[0]-.22,ROAD[1]+.22;b=Buf();Z0,Z1=6.6,8.0;w=.75
    ch=[(-w/2,Z0),(w/2,Z0),(w/2,Z1),(-w/2,Z1)]
    for a,z in ch: b.tube([(a,y0-.3,z),(a,y1+.3,z)],.075,0,10)
    n=13;Y=[y0+(y1-y0)*k/n for k in range(n+1)]
    for k in range(n+1):
        for q in range(4): p,s=ch[q],ch[(q+1)%4];b.tube([(p[0],Y[k],p[1]),(s[0],Y[k],s[1])],.034,0,6)
        if k<n:
            for q in(1,3): p,s=ch[q],ch[(q+1)%4];(p,s) if k%2 else (s,p);p,s=(p,s) if k%2 else (s,p);b.tube([(p[0],Y[k],p[1]),(s[0],Y[k+1],s[1])],.034,0,6)
            p,s=(ch[0],ch[1]) if k%2 else (ch[1],ch[0]);b.tube([(p[0],Y[k],p[1]),(s[0],Y[k+1],s[1])],.030,0,6)
    for y in(y0,y1):
        for a in(-w/2,w/2):
            b.tube([(a*1.5,y,1.09),(a*1.5,y,4.5),(a,y,6.2),(a,y,Z1+.12)],.115,0,12);b.box((a*1.5,y,1.10),(.40,.40,.05),0,ch=.012);b.lathe((a*1.5,y,1.085),[(.27,0),(.24,.03),(.17,.055),(.12,.12)],1,18)
        for z0,z1 in((1.6,3.),(3.,4.4)): b.tube([(-w*.75,y,z0),(w*.75,y,z1)],.035,0,6);b.tube([(w*.75,y,z0),(-w*.75,y,z1)],.035,0,6)
    f=sg
    fx=f*(w/2+.32)
    for y in(y0+2.6,(y0+y1)/2,y1-2.6): b.box((f*(w/2+.75),y,Z0-1.02),(1.1,.05,.05),0);b.tube([(f*(w/2+.1),y,Z0),(f*(w/2+1.2),y,Z0-1.0)],.025,0,6)
    b.box((f*(w/2+1.22),(y0+y1)/2,Z0-1.0),(.06,y1-y0-4.,.05),0)
    for k in range(4): b.box((f*(w/2+1.24),y0+3+(y1-y0-6)*k/3,Z0-.93),(.16,.50,.11),0,ch=.02);b.box((f*(w/2+1.20),y0+3+(y1-y0-6)*k/3,Z0-.868),(.10,.42,.012),2)
    me=b.mesh('m05_gantry',[M['galv'],M['glue'],M['lens']],40)
    if sg<0: me.transform(Matrix.Diagonal((1,-1,1,1)));me.flip_normals()
    K.put(f'gantry_{i}',me,T(x));zc=(Z0+Z1)/2+.05
    if side=='W' and x>0:
        _panel(K,M,f'{i}a',7.4,3.5,[('NEW JERSEY',.72,.55),('THRU TRAFFIC',.40,-.30)],(x+fx,LANES_W[0]+1.6,zc),1,2);_panel(K,M,f'{i}b',5.4,3.1,[('WEST',.42,.72),('Elizabeth',.62,-.12),('NEXT RIGHT',.36,-.92)],(x+fx,LANES_W[2]+1.05,zc-.2),1)
    elif side=='W': _panel(K,M,f'{i}a',6.6,2.9,[('NEW JERSEY',.62,.45),('ALL LANES',.40,-.42)],(x+fx,LANES_W[0]+1.5,zc-.2),1);_panel(K,M,f'{i}b',5.6,2.9,[('Newark',.62,.40),('EXIT  1 MILE',.38,-.50)],(x+fx,LANES_W[2]+.9,zc-.2),1)
    else: _panel(K,M,f'{i}a',7.2,3.1,[('NEW YORK',.70,.42),('Staten Island',.46,-.50)],(x-fx if 0 else x+fx,LANES_E[1]+.2,zc-.1),-1)
    for k in range(2):
        l=D.lights.new(f'{K.name}_signlight','AREA');l.shape='RECTANGLE';l.size=5.;l.size_y=.12;l.color=(1.,.86,.68);_drv(l,'energy',K.root,'lamp',55.);l['e0']=55.
        yy=sg*(y0+4+(y1-y0-8)*k);d=V((-f*.75,0,1.9)).normalized();o=K.put(f'signlight_{i}{k}',l,Matrix.Translation((x+f*(w/2+1.2),yy,Z0-.84))@d.to_track_quat('-Z','X').to_matrix().to_4x4());_axis(o,V((0,1,0)),d)
def _axis(o,ax,d):
    """render script"""
    z=-d;x=(ax-z*ax.dot(z)).normalized();y=z.cross(x);m=Matrix((x,y,z)).transposed().to_4x4();m.translation=o.matrix_basis.translation;o.matrix_basis=m

def _towers(K,M):
    b=Buf();cab=[Buf(),Buf()];an=Buf();gl=Buf();bc=Buf();wl=Buf()
    def leg(tx,y0,s,z0,z1):
        """render script"""
        rows=[];Z=[z0,z0+.4,-10.,-3.,1.5,1.5,1.62,1.62,9.,9.,9.12,9.12,19.,19.,19.12,19.12,30.,30.,30.12,30.12,z1-.6,z1-.45,z1]
        for i,z in enumerate(Z):
            t=(z-z0)/(z1-z0);a=2.15-.75*t;w=1.02-.20*t;k=.16
            g=.06 if i in(5,6,9,10,13,14,17,18) else 0
            if i==len(Z)-1: g=.16
            a-=g;w-=g;y=y0+s*LEAN*z;rows.append([(tx+p,y+q,z) for p,q in((-a+k,-w),(a-k,-w),(a,-w+k),(a,w-k),(a-k,w),(-a+k,w),(-a,w-k),(-a,-w+k))])
        n=8;b.add([p for r in rows for p in r],[(i*n+j,i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j) for i in range(len(Z)-1) for j in range(n)]+[tuple(range((len(Z)-1)*n,len(Z)*n))],0)
    for ti,tx in enumerate(TOWERS):
        for sd in(1,-1):
            yo=28.7 if sd>0 else -25.6;yi=sd*5.25
            for y0,s in((yo,sd),(yi,-sd)):
                leg(tx,y0,s,WATER_Z+1.8,TOP_Z);yt=y0+s*LEAN*TOP_Z
                bc.lathe((tx,yt,TOP_Z+.02),[(.16,0),(.16,.12),(.22,.14),(.22,.46),(.12,.56)],0,14)
                yb=y0+s*LEAN*WATER_Z;gl.lathe((tx,yb,WATER_Z+1.78),[(2.9,0),(2.75,.12),(2.45,.26),(2.1,.62)],0,40)
                wl.box((tx+2.9,y0+s*LEAN*1+0,.05),(.5,.7,.28),0,ch=.04)

                ye=(27.35 if sd>0 else -24.25) if s==sd else sd*6.35
                for dx in(1,-1):
                    main=(dx<0)==(tx>0)
                    for c in range(9):
                        z1=19.5+c*2.45;xe=tx+dx*((18.+c*13.6) if main else(17.+c*11.4));p=V((tx+dx*1.35,y0+s*LEAN*z1,z1));q=V((xe,ye,.35));L=(q-p).length;near=K.isnear(xe,20) or K.isnear(tx,20)
                        N=10;P=[p.lerp(q,k/N)-V((0,0,4*(L*.0028)*(k/N)*(1-k/N))) for k in range(N+1)];cab[ti].tube(P,.082,0,8 if near else 6)
                        u=(P[-2]-P[-1]).normalized();an.tube([q-u*.5,q+u*1.7,q+u*1.78],[.17,.17,.12],0,12);an.tube([q+u*1.78,q+u*2.3],[.115,.105],1,10);an.lathe((xe,ye,-.02),[(.34,0),(.32,.08),(.2,.12)],0,12)
                        w=(P[1]-P[0]).normalized();an.tube([p-w*.2,p+w*.9],[.16,.14],0,10)

            a=yi-sd*LEAN*(-5);c=yo+sd*LEAN*(-5);b.box((tx,(a+c)/2,-5.6),(3.4,abs(c-a),3.0),0,ch=.18)
            b.box((tx,(yo+yi)/2,WATER_Z+.2),(11,abs(yo-yi)+3,3.2),0,ch=.35)
    K.put('towers',b.mesh('m05_towers',[M['tower']],35));K.put('anchors',an.mesh('m05_anchors',[M['galv'],M['collar']],40));K.put('glue_towers',gl.mesh('m05_glue',[M['glue']],60));K.put('beacons',bc.mesh('m05_beacons',[M['beacon']],40));K.put('washlens',wl.mesh('m05_wash',[M['steel']],40))
    for i in(0,1): K.put(f'cables_{i}',cab[i].mesh('m05_cables',[M['cable']],50))

    for ti,tx in enumerate(TOWERS):
        for y0,s in((28.7,1),(5.25,-1),(-25.6,-1),(-5.25,1)):
            l=D.lights.new(f'{K.name}_wash','SPOT');l.spot_size=math.radians(34);l.spot_blend=.9;l.shadow_soft_size=.18;l.color=(1.,.80,.60);_drv(l,'energy',K.root,'wash',5200.);l['e0']=5200.;p=V((tx+6.8,y0+s*.4,.6));q=V((tx+1.2,y0+s*LEAN*27,27.));K.put(f'wash_{ti}{int(s)}{int(y0)}',l,Matrix.Translation(p)@(q-p).to_track_quat('-Z','Y').to_matrix().to_4x4())

def _deck(K,M):
    L=K.L/2
    for sd,n in((1,'W'),(-1,'E')):
        X=np.linspace(-L,L,int(K.L/5)+1);Y=np.linspace(ROAD[0]-.02,ROAD[1]+.02,9)*sd;X,Y=np.meshgrid(X,Y,indexing='ij');K.put(f'road_{n}',_grid('m05_road',X,Y,X*0,[M['road']]))
        b=Buf();hi=27.3 if sd>0 else 24.1;P=[(6.45,-.36),(hi,-.36),(hi,-.05),(hi-.02,-.01),(ROAD[1]+.3,-.01),(ROAD[1]+.3,-.02),(ROAD[0]-.3,-.02),(6.45,-.02)];b.prism([(y*sd,z) for y,z in P],-L,L,0)
        for y in(7.3,hi-.9):
            for z,w,h in((-.42,.6,.06),(-1.35,.03,1.8),(-2.27,.75,.07)): b.box((0,y*sd,z),(2*L,w,h),1)
        x=-L+2
        while x<L: b.box((x,sd*(7.3+hi-.9)/2,-1.05),(.32,hi-9.,1.1),1);x+=4.57
        K.put(f'deck_{n}',b.mesh('m05_deck',[M['conc'],M['girder']],35))
        b=Buf();x=-L+20
        while x<L:
            if abs(x)>240:
                ym=sd*(7+hi)/2
                for q in(-1,1): b.box((x,ym+q*5.2,(WATER_Z-3.6)/2),(1.7,1.9,-WATER_Z-3.6),0,ch=.2)
                b.box((x,ym,-3.0),(2.1,hi-8.,1.35),0,ch=.15)
            x+=50
        K.put(f'piers_{n}',b.mesh('m05_piers',[M['conc']],35))

        X=[-L+5+10*i for i in range(int(2*L/10))];hiN=_parapet(M,1);hiF=_parapet(M,1,True);fn,ff=(_fence(M),_fence(M,True)) if sd>0 else (None,None)
        for i,x in enumerate(X):
            nr=K.isnear(x,15);j=lambda a:K.r.uniform(-a,a)
            K.put(f'rail_{n}o{i}',hiN if nr else hiF,T(x+j(.006),sd*(ROAD[1]+j(.008)),j(.004),(0 if sd>0 else pi)+j(.0006)));K.put(f'rail_{n}i{i}',hiN if nr else hiF,T(x+j(.006),sd*(ROAD[0]+j(.008)),j(.004),(pi if sd>0 else 0)+j(.0006)))
            if sd>0: K.put(f'fence_{i}',fn if nr else ff,T(x,27.08+j(.01),0,j(.001)))

    def fing(big,dense=True):
        b=Buf();w=ROAD[1]-ROAD[0]
        if big:
            for s in(-1,1): b.box((s*.40,w/2,.003),(.42,w,.02),0,ch=.004)
            b.box((0,w/2,-.09),(.42,w,.02),1);n=int(w/.11)
            for k in range(n):
                y=(k+.25)*.11;b.add([(-.20,y-.018,.013),(.13,y-.008,.013),(.13,y+.012,.013),(-.20,y+.022,.013),(-.20,y-.018,-.05),(.13,y-.008,-.05),(.13,y+.012,-.05),(-.20,y+.022,-.05)],[(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3)],0);y+=.055
                b.add([(.20,y-.022,.013),(-.13,y-.012,.013),(-.13,y+.008,.013),(.20,y+.018,.013),(.20,y-.022,-.05),(-.13,y-.012,-.05),(-.13,y+.008,-.05),(.20,y+.018,-.05)],[(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3)],0)
            for s in(-1,1):
                for k in range(int(w/.4)): b.lathe((s*.50,.2+k*.4,.012),[(.024,0),(.024,.006),(.016,.010)],0,6)
        else:
            for s in(-1,1): b.box((s*.075,w/2,.002),(.075,w,.016),0,ch=.003);b.box((s*.26,w/2,.0015),(.28,w,.006),2)
            b.box((0,w/2,-.006),(.085,w,.012),1)
        return b.mesh('m05_joint',[M['joint'],M['black'],M['conc']],35)
    B1,B2=fing(1),fing(0);xs=[(x,B1) for x in JOINTS]+[(x,B2) for x in np.arange(-L+20,L,50) if abs(x)>255]+[(t+q,B2) for t in TOWERS for q in(-3.2,)]+[(x,B2) for x in(91.4,45.7,0.,-45.7,-91.4,-182.8,182.8)]
    for i,(x,m) in enumerate(xs):
        for sd in(1,-1): K.put(f'joint_{i}{"W" if sd>0 else "E"}',m,T(x,sd*ROAD[0],0,0,1,1) if sd>0 else T(x,-ROAD[0],0,pi))

def _snowband(K,M,n,x0,x1,dx,wall,dirn,wmax,hmax,k,z0=0.,dirt=1.,ny=16):
    """render script"""
    X=np.arange(x0,x1+dx,dx);S=np.linspace(0,1,ny)**1.15;W=wmax*(.30+.95*_ss(.30,.72,_fbm(X/9.,X*0+3,k)))*(.75+.5*_fbm(X/1.3,X*0,k+5));W*=.12+.88*_ss(.30,.44,_fbm(X/21.,X*0+8,k+9));H=hmax*(.35+.9*_fbm(X/5.,X*0+1,k+2))*np.clip(W/wmax*1.3,.05,1.2)
    XX,SS=np.meshgrid(X,S,indexing='ij');WW=W[:,None]*np.ones(ny);D0=SS*WW;prof=(1-SS**1.7)**1.25*(1-.35*np.exp(-(SS/.16)**2))
    lump=_fbm(XX*2.2,D0*2.6,k+11,5,.58)-.5;Z=H[:,None]*prof*(1+1.1*lump)+.05*lump*(1-SS)**.5*np.clip(SS*8,0,1);Z=np.maximum(Z,0)-.012*(SS>.995)-.004+z0
    dt=dirt*np.clip(_ss(.25,1.,SS)*1.1+.30*_fbm(XX/2.,D0,k+20)-.05,0,1);me=_grid('m05_snow',XX+(_fbm(XX*3,D0*3,k+30)-.5)*.06,wall+dirn*(D0+.004+.10*(_fbm(XX*1.7,SS*3,k+40)-.5)*np.clip(SS*3,0,1)),Z,[M['snow']],{'dirt':dt});return K.put(n,me)
def _snow(K,M):
    a,b=K.near;L=K.L/2
    for sd,s in((1,'W'),(-1,'E')):
        f=1 if sd>0 else 2.2
        for w,d,wm,hm,k,c in((ROAD[1]-.01,-1,1.9,.42,1,'o'),(ROAD[0]+.01,1,.95,.26,2,'i')):
            q=k+(10 if sd<0 else 0)
            for i,(x0,x1,dx,ny) in enumerate(((a,b,.13*f,16 if f==1 else 9),(-L,a,.9,7),(b,L,.9,7))):
                if x1-x0>2: _snowband(K,M,f'snow_{s}{c}{i}',x0,x1,dx,sd*w,sd*d,wm,hm,q,ny=ny)

    x=np.arange(-L,L+.5,.5);y=np.linspace(ROAD[1]+.46,27.0,12);X,Y=np.meshgrid(x,y,indexing='ij');Z=.02+.13*_fbm(X/3,Y/1.2,55,4)+.05*np.abs((Y-25.4)/1.6)**2;K.put('snow_path',_grid('m05_snowpath',X,Y,Z,[M['snow']],{'dirt':X*0+.06}))

    for sd,yy,c in((1,ROAD[1]+.31,'Wo'),(1,ROAD[0]-.31,'Wi'),(-1,-ROAD[0]+.31,'Ei')):
        x=np.arange(a,b,.16);s=np.linspace(-1,1,6);X,S_=np.meshgrid(x,s,indexing='ij');h=_ss(.44,.62,_fbm(X/3.5,X*0+yy,61))*.07*(.5+_fbm(X*2,S_*2,62));Z=1.064+h*(1-S_**2)**.6-.004;K.put(f'snowcap_{c}',_grid('m05_cap',X,yy+S_*(.10+.02*_fbm(X*2,S_,63)),Z,[M['snow']],{'dirt':X*0+.05},mask=h>.008))

    ico=[];t=(1+5**.5)/2;iv=np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)])/1.9;fa=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    R=K.np;me=[]
    for v in range(3):
        n=420;e=R.exponential(.55,n);inner=R.random(n)<.25;yy=np.where(inner,ROAD[0]+.3+e*.8,ROAD[1]-.5-e*1.1);yy=np.where(R.random(n)<.18,R.uniform(ROAD[0],ROAD[1],n),yy);yy=np.clip(yy,ROAD[0]+.1,ROAD[1]-.1);xx=R.uniform(-6,6,n);sz=.010+R.exponential(.011,n);sz=np.minimum(sz,.075)
        P=[];F=[]
        for i in range(n):
            q=iv*(1+R.uniform(-.28,.28,(12,1)))*sz[i]*np.array([1.,1.,.75]);P.append(q+[xx[i],yy[i],sz[i]*.45]);F+=[(a_+i*12,b_+i*12,c_+i*12) for a_,b_,c_ in fa]
        m=D.meshes.new('m05_crumbs');m.from_pydata(np.concatenate(P).tolist(),[],F);m.materials.append(M['snow']);m.polygons.foreach_set('use_smooth',[True]*len(F));m.attributes.new('dirt','FLOAT','POINT').data.foreach_set('value',np.repeat(R.choice([.0,.1,.9],n,p=[.6,.25,.15]),12).astype('f'));me.append(m)
    x=a+6;i=0
    while x<b: K.put(f'crumbs_{i}',me[K.r.randrange(3)],T(x,0,0,0,K.r.choice((-1,1))));x+=12;i+=1

def _lamps(K,M):
    me=_lamp(M);n=0;k=math.ceil((-K.L/2+4-LAMP_X0)/LAMP_STEP);r=K.r
    while LAMP_X0+k*LAMP_STEP<K.L/2-4:
        x=LAMP_X0+k*LAMP_STEP;k+=1
        for sd in(1,-1):
            m=Matrix.Translation((x+(0 if sd>0 else LAMP_STEP/2),sd*(ROAD[1]+.31),1.07))@Matrix.Rotation((0 if sd>0 else pi)+r.gauss(0,.018),4,'Z')@Matrix.Rotation(r.gauss(0,.006),4,'X')@Matrix.Rotation(r.gauss(0,.006),4,'Y')
            if abs(m.translation.x)>K.L/2-2: continue
            K.put(f'lamppost_{n}',me,m);c=r.uniform(-1,1);e=2600.*r.uniform(.82,1.12)
            l=D.lights.new(f'{K.name}_lamp','SPOT');l.spot_size=math.radians(148);l.spot_blend=.55;l.shadow_soft_size=.13;l.color=(1.,WARM[1]+.045*c,WARM[2]+.05*c);_drv(l,'energy',K.root,'lamp',e);l['e0']=e
            K.put(f'lamplight_{n}',l,m@Matrix.Translation((0,-2.52,LAMP_Z-.12-.02)));n+=1
def _extras(K,M):
    """render script"""
    b=Buf()
    for i,(x,txt) in enumerate(((52.,(('BRIDGE',.17,.24),('ICES BEFORE',.13,-.02),('ROAD',.17,-.28))),(-150.,(('KEEP',.22,.14),('RIGHT',.22,-.20))))):
        p=(x,ROAD[1]+.31,1.07);b.tube([p,(p[0],p[1],p[2]+2.3)],.032,0,8);b.box((x,p[1],1.08),(.2,.2,.02),0)
        me=1.;R=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_4x4();base=Matrix.Translation((x+.05,p[1],3.0));q=Buf();h=.62
        A=[(h*math.cos(a+d),h*math.sin(a+d),z) for z,k in((0,1),(-.012,1)) for a in(0,pi/2,pi,1.5*pi) for d in(-.07,.07)];q.add(A,[tuple(range(8)),tuple(range(8,16))[::-1]]+[(j,(j+1)%8,8+(j+1)%8,8+j) for j in range(8)],0);A2=[(p_[0]*.94,p_[1]*.94,.002) for p_ in A[:8]]+[(p_[0]*.90,p_[1]*.90,.002) for p_ in A[:8]];q.add(A2,[(j,(j+1)%8,8+(j+1)%8,8+j) for j in range(8)],1)
        K.put(f'warn_{i}',q.mesh('m05_warn',[M['yellow'],M['black']],30),base@R)
        for j,(s,hh,y) in enumerate(txt): K.put(f'warn_{i}_{j}',_text(K,s,hh*.8,M['black']),base@R@Matrix.Translation((0,y*.85,.004)))
    x=K.near[0]
    while x<K.near[1]:
        for y in(ROAD[1]-.36,ROAD[0]+.36):
            b.box((x,y,-.004),(.62,.42,.012),2)
            for k in range(9): b.box((x-.27+.0675*k,y,.004),(.022,.40,.014),1)
            for s in(-1,1): b.box((x,y+s*.21,.005),(.64,.03,.018),1)
        x+=15.24
    K.put('smalls',b.mesh('m05_smalls',[M['galv'],M['joint'],M['black']],40))
    b=Buf();r=K.r
    for i in range(int((K.near[1]-K.near[0])/16)):
        x,y=r.uniform(*K.near),r.choice((r.uniform(ROAD[0]+.2,ROAD[1]-.2),r.uniform(ROAD[1]-1.6,ROAD[1]-.3)));a=r.uniform(0,6.28);k=r.uniform(-1.6,1.6);P=[V((x,y,.012))];n=9;l=r.uniform(.25,.9)/n
        for j in range(n): a+=k*l+r.uniform(-.12,.12);P.append(P[-1]+V((math.cos(a)*l,math.sin(a)*l,0)));P[-1].z=.010+.05*math.sin(pi*(j+1)/n)*r.random()
        b.tube(P,.0042,0,5)
    K.put('fibres',b.mesh('m05_fibres',[M['collar']],60))

def build(name='BRIDGE',length=1100,near=(-260,200),base=True,seed=503,lamp=1.,wash=.5,beacon=1.,car=1.):
    root=D.objects.new(name,None);bpy.context.scene.collection.objects.link(root);root.empty_display_size=5
    for k,v in(('lamp',lamp),('wash',wash),('beacon',beacon),('car',car)): root[k]=float(v)
    L=float(length);near=(max(near[0],-L/2),min(near[1],L/2));root['m05_near']=near;root['m05_length']=L
    K=_Kit(name,root,L,near,seed);M=_mats(root,name);_deck(K,M);_towers(K,M);_lamps(K,M);_snow(K,M);_extras(K,M)
    for i,(s,x) in enumerate(GANTRY):
        if abs(x)<L/2-5: _gantry(K,M,s,x,i)
    if base:
        b=Buf();w=max(260,L*.4);b.add([(-L*.75,-w,WATER_Z),(L*.75,-w,WATER_Z),(L*.75,w,WATER_Z),(-L*.75,w,WATER_Z)],[(0,1,2,3)],0);K.put('water',b.mesh('m05_water',[M['water']]))
    bpy.context.view_layer.update();return root
def fit_lights(root,s=None):
    """render script"""
    bpy.context.view_layer.update();s=s or root.matrix_world.to_scale().x
    for o in root.children_recursive:
        if o.type!='LIGHT': continue
        l=o.data;l['r0']=l.get('r0',l.shadow_soft_size if l.type!='AREA' else l.size)
        if l.type!='AREA': l.shadow_soft_size=l['r0']*s
        if l.animation_data:
            for fc in l.animation_data.drivers:
                for m in fc.modifiers: m.coefficients=(0.,l['e0']*s*s)

CARS=('sedan','suv','hatch','van','box','semi')
def _loft(b,St,m_body,m_glass):
    """render script"""
    k=0;rows=[]
    for x,w,zb,hb,wr,hr in St:
        c=hr-hb>.12;P=[(0,zb),(w*.86,zb),(w*.97,zb+.10),(w,zb+.30*(hb-zb)),(w*.995,zb+.72*(hb-zb)),(w*.955,hb)]+([(wr+.05,hr-.10),(wr-.06,hr-.02),(0,hr+.015)] if c else[(wr,hr-.012),(wr*.7,hr),(0,hr+.012)]);rows.append(([(x,y,z) for y,z in P]+[(x,-y,z) for y,z in P[1:-1][::-1]],c))
    n=len(rows[0][0]);v=[p for r,_ in rows for p in r];f=[];m=[]
    for i in range(len(rows)-1):
        a,c=rows[i][1],rows[i+1][1]
        for j in range(n):
            f.append((i*n+j,i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j));win=j in(5,10);top=j in(6,7,8,9)
            m.append(m_glass if (win and a and c) or (a!=c and(top or win)) else m_body)
    b0=len(b.f);b.add(v,f,m_body);b.m[b0:]=m;b.add(rows[0][0],[tuple(range(n))],m_body);b.add(rows[-1][0],[tuple(range(n))[::-1]],m_body)
def _wheel(b,x,y,r,w,s):
    n=18;R=[(r*.55,-w/2),(r*.94,-w/2),(r,-w/2+.03),(r,w/2-.03),(r*.94,w/2),(r*.66,w/2),(r*.62,w/2-.05),(r*.2,w/2-.03),(.001,w/2-.02)];v=[(x+q*math.cos(2*pi*j/n),y+s*h,r+q*math.sin(2*pi*j/n)) for q,h in R for j in range(n)]
    b.add(v,[(i*n+j,i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j) for i in range(5) for j in range(n)],2);b.add(v,[(i*n+j,i*n+(j+1)%n,i*n+n+(j+1)%n,i*n+n+j) for i in range(5,8) for j in range(n)],3)
def _car(kind,mats):
    """render script"""
    b=Buf();wh=[];wd=.90
    if kind in('sedan','suv','hatch'):
        S={'sedan':(2.38,.90,.24,.92,.62,1.45,[(-2.38,.80,.42,.86,.70,.90),(-2.28,.86,.30,.92,.76,.98),(-1.75,.90,.24,.96,.78,1.02),(-1.72,.90,.24,.96,.77,1.03),(-1.02,.905,.22,.95,.60,1.40),(-.2,.91,.22,.93,.62,1.45),(.35,.91,.22,.92,.60,1.42),(1.05,.90,.22,.92,.76,.96),(1.08,.90,.22,.92,.76,.95),(1.95,.87,.24,.80,.70,.84),(2.28,.80,.28,.66,.62,.70),(2.38,.70,.36,.56,.52,.58)]),
           'suv':(2.40,.95,.30,1.10,.70,1.76,[(-2.40,.82,.48,1.04,.72,1.08),(-2.33,.90,.36,1.10,.78,1.16),(-2.30,.92,.34,1.10,.78,1.17),(-2.02,.95,.30,1.11,.68,1.70),(-.8,.96,.28,1.09,.72,1.78),(.25,.96,.28,1.07,.70,1.74),(.95,.95,.28,1.07,.82,1.12),(.98,.95,.28,1.07,.82,1.11),(1.95,.92,.30,.98,.76,1.02),(2.30,.85,.36,.86,.70,.90),(2.40,.76,.44,.74,.60,.76)]),
           'hatch':(2.08,.86,.24,.90,.60,1.50,[(-2.08,.76,.42,.88,.66,.92),(-2.02,.83,.32,.93,.70,.99),(-2.0,.84,.30,.93,.70,1.00),(-1.72,.86,.26,.94,.60,1.42),(-.7,.87,.24,.92,.63,1.51),(.2,.87,.24,.90,.61,1.47),(.95,.86,.24,.90,.73,.95),(.98,.86,.24,.90,.73,.94),(1.65,.83,.26,.80,.68,.84),(1.98,.77,.30,.68,.60,.72),(2.08,.68,.38,.56,.50,.58)])}[kind]
        l,wd,_,hb,_,_,St=S;_loft(b,St,0,1);r=.33 if kind!='suv' else .37;ax=(-l*.60,l*.60);wh=[(a,r) for a in ax];zt=hb-.10;tw=.34
        for s in(-1,1): b.box((-l+.035,s*(wd-.27),zt),(.09,tw,.15),4,ch=.02);b.box((l-.17,s*(wd-.27),hb*.66),(.20,.34,.13),5,ch=.03);b.box((.78 if kind!='hatch' else .70,s*(wd+.07),hb+.05),(.16,.18,.13),0,ch=.03)
        b.box((-l+.01,0,hb*.62),(.03,.36,.16),7);b.box((-l+.03,0,.40),(.10,1.35,.13),6,ch=.02);b.box((l-.02,0,hb*.50),(.10,.95,.17),6,ch=.02);b.box((-l+.02,0,hb+.02),(.05,.5,.03),4)
    elif kind=='van':
        l,wd=2.85,1.0;_loft(b,[(-2.85,.96,.42,1.15,.86,2.12),(-2.80,.99,.36,1.15,.88,2.2),(-1.,1.0,.34,1.15,.88,2.25),(.9,1.0,.34,1.15,.86,2.22),(1.35,1.0,.34,1.13,.82,2.1),(2.05,.97,.34,1.12,.80,1.18),(2.08,.97,.34,1.12,.80,1.17),(2.70,.90,.38,.95,.72,1.0),(2.85,.80,.46,.80,.62,.84)],0,1);wh=[(-1.75,.36),(1.85,.36)]
        b.m=[0 if m==1 and max(b.v[i][0] for i in f)<.85 else m for f,m in zip(b.f,b.m)]
        for s in(-1,1): b.box((-2.84,s*.90,1.25),(.05,.12,.42),4,ch=.015);b.box((2.68,s*.68,.80),(.20,.30,.18),5,ch=.03);b.box((1.45,s*1.10,1.25),(.14,.18,.26),6,ch=.03)
        b.box((-2.86,0,.46),(.12,1.7,.14),6,ch=.02);b.box((-2.86,0,1.2),(.012,.02,1.7),6);b.box((-2.86,-.3,.95),(.02,.32,.16),7)
    else:
        sm=kind=='semi';X=6.2 if sm else 1.3
        _loft(b,[(X,1.05,.55,1.55,.98,2.5),(X+.08,1.10,.50,1.55,1.0,2.62),(X+1.2,1.10,.50,1.55,.98,2.60),(X+1.75,1.08,.50,1.53,.92,1.62),(X+1.78,1.07,.50,1.53,.92,1.60),(X+2.7,1.0,.52,1.35,.86,1.42),(X+2.85,.92,.58,1.15,.76,1.2)],0,1)
        if sm: b.box((X-.35,0,2.6),(1.2,2.1,2.3),0,ch=.12)
        l0,l1=(-10.4,X-1.1) if sm else(-4.1,X-.08);H=(1.15,4.05) if sm else(.95,3.35);b.box(((l0+l1)/2,0,sum(H)/2),(l1-l0,2.5,H[1]-H[0]),7,ch=.045)
        for s in(-1,1):
            for z in H: b.box(((l0+l1)/2,s*1.255,z+(.09 if z==H[0] else -.09)),(l1-l0-.1,.03,.12),3)
            for i in range(int((l1-l0)/1.2)): b.box((l0+.6+1.2*i,s*1.256,sum(H)/2),(.05,.016,H[1]-H[0]-.3),7)
            b.box((l0-.02,s*.95,H[0]-.10),(.06,.36,.13),4,ch=.015);b.box((l0-.02,s*1.12,H[1]-.08),(.04,.12,.06),4);b.box((X+2.72,s*.74,.95),(.2,.30,.2),5,ch=.03);b.box((X+1.5,s*1.3,1.9),(.14,.18,.5),6,ch=.03);b.box((l0-.012,s*.62,sum(H)/2),(.03,1.16,H[1]-H[0]-.22),3,ch=.01);b.box((l0-.05,s*.28,sum(H)/2),(.03,.035,H[1]-H[0]-.2),6)
        b.box(((l0+X+2)/2,0,.86),(X+1.5-l0,.9,.22),6);b.box((l0+.05,0,.55),(.12,2.2,.12),3,ch=.02);b.box((l0-.03,0,H[1]-.08),(.03,.5,.05),4)
        wh=[(X+2.05,.50)]+([(4.3,.50),(5.6,.50),(-8.2,.50),(-9.5,.50)] if sm else[(-2.6,.48)]);wd=1.2
        if sm:
            for s in(-1,1): b.box((-2.5,s*1.05,.75),(6.,.04,.55),7)
    for x,r in wh:
        for s in(-1,1): _wheel(b,x,s*(wd-.15),r,.24,s)
    return b.mesh('m05_car_'+kind,mats,38)
_LEN=dict(sedan=4.8,suv=4.8,hatch=4.2,van=5.7,box=8.3,semi=19.5)
def _carmats(root,nm):
    out={};S=lambda k:Sh(f'{nm}_{k}',root)
    def em(k,col,st):
        s=S(k);b=s.n('BsdfPrincipled');b.inputs['Base Color'].default_value=(*[c*.5 for c in col],1);b.inputs['Roughness'].default_value=.12;b.inputs['Emission Color'].default_value=(*col,1);s.lk(s.mul(s.knob('car'),st),b.inputs['Emission Strength']);s.t.links.new(b.outputs[0],s.o.inputs[0]);return s.m
    s=S('car_glass');g=s.out((.008,.009,.010),.06,0.,Coat_Weight=.5);s=S('car_tyre');t=s.out((.016,.016,.016),.75);s=S('car_chrome');c=s.out((.55,.55,.56),.22,.95);s=S('car_trim');k=s.out((.018,.018,.019),.5);s=S('car_box');n=s.noise(1.,5,.65,(1,1,.2));bx=s.out(s.mix(s.ss(n,.42,.72),(.62,.62,.60),(.25,.24,.22)),.42)
    P=[]
    for i,(col,ro) in enumerate((((.012,.013,.016),.16),((.50,.50,.49),.22),((.16,.17,.18),.2),((.18,.012,.012),.2),((.02,.045,.11),.2),((.30,.29,.26),.24))):
        s=S(f'car_paint{i}');o=s.n('TexCoord').outputs['Object'];x=s.n('SeparateXYZ');s.lk(o,x.inputs[0]);q=s.n('TexNoise');s.lk(o,q.inputs['Vector']);q.inputs['Scale'].default_value=3.;q.inputs['Detail'].default_value=5
        sl=s.mul(s.ss(s.add(x.outputs[2],s.mul(s.f('SUBTRACT',q.outputs[0],.5),1.)),.95,.30),.65);P.append(s.out(s.mix(sl,col,(.32,.315,.30)),s.add(ro,s.mul(sl,.5)),0.,s.bump(s.noise(30,2),.004,.3),Coat_Weight=.7,Coat_Roughness=.06))
    return P,[g,t,c,em('car_tail',(1.,.018,.008),9.),em('car_head',(1.,.90,.74),30.),k,bx]
def traffic(root,frames,seed=5,density=1.,lights=14,speed=None):
    """render script"""
    f0,f1=frames if hasattr(frames,'__len__') else(1,frames);sc=bpy.context.scene;fps=sc.render.fps/sc.render.fps_base;r=random.Random(seed);nm=root.name;L=root['m05_length']/2;near=root['m05_near'];col=root.users_collection[0]
    sp=speed or SPEED;P,rest=_carmats(root,nm);cache={};out=[];T_=(f1-f0)/fps
    def me(k,i):
        if(k,i) not in cache: cache[k,i]=_car(k,[P[i],*rest])
        return cache[k,i]
    for side,sg,lanes in(('W',-1,LANES_W),('E',1,LANES_E)):
        for li,y in enumerate(lanes):
            v=sp[side][li]
            if not v: continue
            gap=(62,52,46)[li]/density;s=-L-v*T_ - r.uniform(0,40)
            while s<L-12:
                k=r.choices(CARS,(34,30,14,9,7,6) if li else(42,36,17,5,0,0))[0];ln=_LEN[k];s+=ln/2+gap*(.35+r.expovariate(1/.65));
                if s>L-12: break
                c=D.objects.new(f'{nm}_car_{side}{li}_{len(out)}',me(k,r.randrange(6) if k!='semi' else r.choice((0,1,3,4))));col.objects.link(c);c.parent=root;c.rotation_euler=(0,0,0 if sg>0 else pi);c['lane']=f'{side}{li}';c['v']=v;c['kind']=k
                yy=y+r.uniform(-.32,.32);w=r.uniform(.03,.10);ph=r.uniform(0,6.28);sv=v*r.uniform(.995,1.005) if 0 else v
                for f,t in((f0,0.),(f1,T_)): c.location=(sg*(s+sv*t),yy,0);c.keyframe_insert('location',index=0,frame=f)
                c.location.y=yy
                fc=[q for q in _curves(c) if q.data_path=='location'][0];fc.extrapolation='LINEAR'
                for q in fc.keyframe_points: q.interpolation='LINEAR'

                lim=L-ln/2-1;tin=(-lim-s)/v;tout=(lim-s)/v;c.hide_render=c.hide_viewport=False
                for t,h in((0,s<-lim or s>lim),(tin,False),(tout,True)):
                    if 0<=t<=T_: c.hide_render=h;c.keyframe_insert('hide_render',frame=f0+math.ceil(t*fps))
                out.append(c);s+=ln/2

    mid=(near[0]+near[1])/2
    def score(c):
        best=1e9
        for t in(0,T_*.33,T_*.66,T_): x=c['x0']+(c['v'] if c['lane'][0]=='E' else -c['v'])*t;best=min(best,max(near[0]-x,x-near[1],0)+.15*abs(x-mid))
        return best
    for c in out: c['x0']=[q for q in _curves(c) if q.data_path=='location'][0].evaluate(f0)
    for c in sorted(out,key=score)[:lights]:
        k=c['kind'];ln=_LEN[k];hx={'box':4.2,'semi':9.0}.get(k,ln/2-.05);tx={'box':-4.2,'semi':-10.5}.get(k,-ln/2-.06);tz=.95 if k in('box','semi') else .78
        h=D.lights.new(nm+'_head','SPOT');h.spot_size=math.radians(62);h.spot_blend=.75;h.shadow_soft_size=.10;h.color=(1.,.90,.74);h['e0']=1500.;_drv(h,'energy',root,'car',1500.);o=D.objects.new(c.name+'_head',h);col.objects.link(o);o.parent=c;o.matrix_basis=Matrix.Translation((hx+.12,0,.70))@V((1,0,-.115)).to_track_quat('-Z','Y').to_matrix().to_4x4()
        a=D.lights.new(nm+'_tail','AREA');a.shape='RECTANGLE';a.size=1.4;a.size_y=.14;a.color=(1.,.02,.008);a['e0']=9.;_drv(a,'energy',root,'car',9.);o=D.objects.new(c.name+'_tail',a);col.objects.link(o);o.parent=c;o.matrix_basis=Matrix.Translation((tx,0,tz));_axis(o,V((0,1,0)),V((-1,0,-.35)).normalized())
        for o in c.children: _follow_hide(o,c)
    return out
def _curves(o):
    from bpy_extras import anim_utils
    return [f for ly in o.animation_data.action.layers for st in ly.strips for b in st.channelbags for f in b.fcurves] if o.animation_data and o.animation_data.action else []
def _follow_hide(o,c):
    for q in _curves(c):
        if q.data_path=='hide_render':
            for k in q.keyframe_points: o.hide_render=bool(k.co.y);o.keyframe_insert('hide_render',frame=k.co.x)
def count(root):
    """render script"""
    n=0;by={};C={}
    for o in root.children_recursive:
        if o.type=='MESH':
            if o.data not in C: C[o.data]=sum(len(p.vertices)-2 for p in o.data.polygons)
            n+=C[o.data];k=o.name[len(root.name)+1:].split('_')[0];by[k]=by.get(k,0)+C[o.data]
    return n,dict(sorted(by.items(),key=lambda t:-t[1]))
