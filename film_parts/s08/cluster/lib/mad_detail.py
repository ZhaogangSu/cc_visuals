"""render script"""
import bpy,math,os,random
from array import array
from mathutils import Vector as V,Matrix,noise
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=bpy.data;O=D.objects
PITCH=80.3;RW=8.2;SW=12.2;WIDE=(-4,3)
hw=lambda k:9. if k in WIDE else 5.
ss=lambda a,b,t:(lambda x:x*x*(3-2*x))(max(0.,min(1.,(t-a)/(b-a))))
def ns(x,y,z=0.):return noise.noise(V((x+.137,y+.271,z+.419)))
def _col():
    c=D.collections.get('街面细节')
    if not c:c=D.collections.new('街面细节');bpy.context.scene.collection.children.link(c)
    return c
def put(name,me,loc=(0,0,0),rz=0.,sc=1.,color=None,M=None):
    o=O.new(name,me);_col().objects.link(o);sc=(sc,)*3 if isinstance(sc,(int,float)) else sc
    o.matrix_world=(M or Matrix())@Matrix.LocRotScale(V(loc),Matrix.Rotation(rz,3,'Z').to_quaternion(),V(sc))
    if color:o.color=(*color,1)
    return o

_G=None
def ground_z(x,y):
    global _G
    if _G is None:
        _G=[]
        for n in('街面_麦迪逊近','街面_麦迪逊南','街面_麦迪逊北'):
            me=O[n].data;a=array('f',[0.])*(3*len(me.vertices));me.vertices.foreach_get('co',a);nx=1
            while a[3*nx+1]==a[1]:nx+=1
            ny=len(me.vertices)//nx;_G.append((a,nx,ny,a[0],a[3]-a[0],a[1],a[3*nx+1]-a[1]))
    for a,nx,ny,x0,dx,y_,dy in _G:
        u=(x-x0)/dx;v=(y-y_)/dy
        if 0<=u<nx-1 and 0<=v<ny-1:
            i=int(u);j=int(v);u-=i;v-=j;z=lambda i,j:a[3*(j*nx+i)+2]
            return (z(i,j)*(1-u)+z(i+1,j)*u)*(1-v)+(z(i,j+1)*(1-u)+z(i+1,j+1)*u)*v
    return .25

class Q:
    def __init__(s,n):s.m=D.materials.new(n);s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF'];s.o=next(x for x in s.t.nodes if x.type=='OUTPUT_MATERIAL')
    @classmethod
    def of(c,m):s=c.__new__(c);s.m=m;s.t=m.node_tree;s.b=next((x for x in s.t.nodes if x.type=='BSDF_PRINCIPLED'),None);s.o=next(x for x in s.t.nodes if x.type=='OUTPUT_MATERIAL');return s
    def n(s,t,I={},**k):
        x=s.t.nodes.new(t)
        for a,v in k.items():setattr(x,a,v)
        for i,v in I.items():s.i(x.inputs[i],v)
        return x
    def i(s,sock,v):
        if hasattr(v,'outputs'):v=v.outputs[0]
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,sock)
        elif isinstance(v,tuple) and sock.type=='RGBA':sock.default_value=(*v,1) if len(v)==3 else v
        else:sock.default_value=v
    def f(s,op,a,b=0.,c=0.):return s.n('ShaderNodeMath',{0:a,1:b,2:c} if op in('MULTIPLY_ADD','SMOOTH_MIN') else {0:a,1:b},operation=op).outputs[0]
    def mix(s,f,a,b):return s.n('ShaderNodeMix',{0:f,6:a,7:b},data_type='RGBA').outputs[2]
    def noise(s,sc,d=3,vec=None,r=.55):
        x=s.n('ShaderNodeTexNoise',{'Scale':sc,'Detail':d,'Roughness':r})
        if vec is not None:s.i(x.inputs['Vector'],vec)
        return x.outputs[0]
    def r(s,v,a,b,c=0.,d=1.):return s.n('ShaderNodeMapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def pos(s):return s.n('ShaderNodeNewGeometry').outputs['Position']
    def obj(s):return s.n('ShaderNodeTexCoord').outputs['Object']
    def nz(s):return s.xyz(s.n('ShaderNodeNewGeometry').outputs['Normal'])[2]
    def xyz(s,v):return s.n('ShaderNodeSeparateXYZ',{0:v}).outputs
    def ocol(s):return s.n('ShaderNodeObjectInfo').outputs['Color']
    def ornd(s):return s.n('ShaderNodeObjectInfo').outputs['Random']
    def attr(s,n,typ='GEOMETRY'):return s.n('ShaderNodeAttribute',attribute_name=n,attribute_type=typ).outputs['Fac']
    def time(s):
        v=s.n('ShaderNodeValue').outputs[0];d=v.driver_add('default_value').driver;d.type='SCRIPTED';d.expression='frame/30';return v
    def bump(s,h,dist=1.,st=.8):s.i(s.b.inputs['Normal'],s.n('ShaderNodeBump',{'Height':h,'Distance':dist,'Strength':st}));return s
    def set(s,**k):
        for a,v in k.items():s.i(s.b.inputs[a.replace('_',' ')],v)
        return s
def M(name,fn):
    """render script"""
    m=D.materials.get(name)
    if not m:q=Q(name);fn(q);m=q.m
    return m
SNOWC=(.80,.83,.88)
def pm(n,c,rough=.6,metal=0.,snow=0.,**k):
    def f(q):
        base=q.ocol() if c is None else c
        if snow:base=q.mix(q.f('MULTIPLY',q.r(q.f('ADD',q.nz(),q.f('MULTIPLY_ADD',q.noise(9,5,q.pos()),.7,-.35)),.35,.7),snow),base,SNOWC)
        q.set(Base_Color=base,Roughness=rough,Metallic=metal,**k)
    return M(n,f)
def em(n,c,s,sample=False,twinkle=0.):
    def f(q):
        e=q.n('ShaderNodeEmission',{0:c if c else q.ocol(),1:float(s)})
        if twinkle:
            w=q.n('ShaderNodeTexWhiteNoise',{0:q.n('ShaderNodeVectorMath',{0:q.pos(),3:14.},operation='SCALE').outputs[0]},noise_dimensions='3D').outputs[0] if False else q.r(q.noise(11,0,q.pos()),.3,.7)
            q.i(e.inputs[1],q.f('MULTIPLY',float(s),q.f('MULTIPLY_ADD',q.f('SINE',q.f('MULTIPLY_ADD',q.time(),2.6,q.f('MULTIPLY',w,40.))),twinkle*.5,1-twinkle*.5)))
        q.i(q.o.inputs[0],e);q.m.cycles.emission_sampling='AUTO' if sample else 'NONE'
    return M(n,f)
def glint(q,p,keep=1.,far=(4.,14.),scale=210.,rare=.965):
    """render script"""
    d=q.n('ShaderNodeCameraData').outputs['View Distance'];vo=q.n('ShaderNodeTexVoronoi',{'Vector':p,'Scale':scale});g=q.f('MULTIPLY',q.f('MULTIPLY',q.f('GREATER_THAN',q.xyz(vo.outputs['Color'])[0],rare),q.r(vo.outputs['Distance'],.45,.25)),q.f('MULTIPLY',q.r(d,far[1],far[0]),keep))
    no=q.n('ShaderNodeVectorMath',{0:q.n('ShaderNodeVectorMath',{0:q.n('ShaderNodeNewGeometry').outputs['Normal'],1:q.n('ShaderNodeVectorMath',{0:vo.outputs['Color'],1:(.5,.5,.5)},operation='SUBTRACT')},operation='ADD')},operation='NORMALIZE').outputs[0]
    q.set(Coat_Weight=g,Coat_Roughness=.12);q.i(q.b.inputs['Coat Normal'],no);q.b.inputs['Coat IOR'].default_value=1.9
def scan(q,p,name,kind,size,rot=0.):
    """render script"""
    im=_tex(name,kind)
    return q.n('ShaderNodeTexImage',{0:q.n('ShaderNodeMapping',{0:p,'Rotation':(0,0,rot),'Scale':(1/size,)*3})},image=im,projection='BOX',projection_blend=.35).outputs[0] if im else None
def tint(q,t,k,alt):return q.n('ShaderNodeMix',{0:1.,6:t,7:k},data_type='RGBA',blend_type='MULTIPLY').outputs[2] if t is not None else alt
def snowm():
    """render script"""
    def f(q):
        p=q.obj();a=q.noise(3.1,6,p,.6);c=tint(q,scan(q,p,'Snow006','color',1.1),(.90,.92,.96),q.mix(a,(.72,.75,.81),(.86,.88,.92)));q.set(Base_Color=c,Roughness=.7,Subsurface_Weight=.3,Subsurface_Scale=.015);glint(q,p)
        h=q.f('ADD',q.f('MULTIPLY',a,.03),q.f('MULTIPLY',q.noise(38,4,p,.65),.006));d=scan(q,p,'Snow006','disp',1.1);q.bump(h if d is None else q.f('ADD',h,q.f('MULTIPLY',d,.012)))
    return M('细_雪',f)
def dirtym():
    """render script"""
    def f(q):
        p=q.obj();a=q.noise(4.,7,p,.65);b=q.noise(23,5,p,.7);d=q.attr('dirt')
        k=q.r(q.f('ADD',d,q.f('MULTIPLY_ADD',a,.9,-.45)),.25,.95);old=tint(q,scan(q,p,'Snow014','color',1.4),(.80,.80,.83),q.mix(b,(.50,.51,.54),(.70,.72,.77)));mud=tint(q,scan(q,p,'snow_03','color',1.2,.7),(.40,.40,.40),q.mix(b,(.055,.055,.055),(.27,.27,.27)));mud=q.mix(q.n('ShaderNodeRGBToBW',{0:mud}).outputs[0],(.030,.030,.030),(.62,.63,.65));mud=q.mix(q.r(b,.50,.72),mud,(.035,.032,.029));c=q.mix(k,old,mud)
        fr=q.f('MULTIPLY',q.r(q.f('ADD',q.nz(),q.f('MULTIPLY_ADD',b,.8,-.4)),.60,.92),q.r(k,.9,.3));c=q.mix(fr,c,(.78,.81,.86))
        q.set(Base_Color=c,Roughness=q.f('MULTIPLY_ADD',k,-.35,.72));glint(q,p,q.f('SUBTRACT',1.,k))
        h=q.f('ADD',q.f('MULTIPLY',a,.05),q.f('MULTIPLY',b,.012));e=scan(q,p,'Snow014','disp',1.4);q.bump(h if e is None else q.f('ADD',h,q.f('MULTIPLY',e,.035)))
    return M('细_旧雪',f)

class A:
    def __init__(s):s.v=[];s.f=[];s.m=[];s.s=[];s.mats=[];s.at={}
    def q(s,P,m,smooth=False):
        n=len(s.v);s.v+=[tuple(p) for p in P];s.face(range(n,n+len(P)),m,smooth)
    def face(s,F,m,smooth=False):
        if m not in s.mats:s.mats.append(m)
        s.f.append(tuple(F));s.m.append(s.mats.index(m));s.s.append(smooth)
    def box(s,x0,x1,y0,y1,z0,z1,m,b=0.):
        """render script"""
        if not b:
            n=len(s.v);s.v+=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
            for F in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):s.face([n+i for i in F],m)
            return
        c=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);h=((x1-x0)/2,(y1-y0)/2,(z1-z0)/2);b=min(b,*[t*.9 for t in h]);I={};n=len(s.v)
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1):
                    g=(sx,sy,sz)
                    for ax in range(3):I[g,ax]=len(s.v);s.v.append(tuple(c[i]+g[i]*(h[i]-(0 if i==ax else b)) for i in range(3)))
        def F(L):
            P=[V(s.v[i]) for i in L];nn=(P[1]-P[0]).cross(P[2]-P[0]);ce=sum(P,V())/len(P)-V(c);s.face(L if nn.dot(ce)>0 else L[::-1],m)
        for ax in range(3):
            u,w=[i for i in range(3) if i!=ax]
            for sg in(-1,1):
                g=lambda a,b_:tuple(sg if i==ax else a if i==u else b_ for i in range(3));F([I[g(*t),ax] for t in((-1,-1),(1,-1),(1,1),(-1,1))])
            for a in(-1,1):
                for b_ in(-1,1):
                    e=lambda t:tuple(t if i==ax else a if i==u else b_ for i in range(3));F([I[e(-1),u],I[e(1),u],I[e(1),w],I[e(-1),w]])
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1):F([I[(sx,sy,sz),i] for i in range(3)])
    def tube(s,P,r,m,n=6,cap=True):
        """render script"""
        P=[V(p) for p in P];rs=r if hasattr(r,'__len__') else [r]*len(P);b=len(s.v);t=(P[1]-P[0]).normalized();u=t.cross(V((0,0,1)) if abs(t.z)<.9 else V((1,0,0))).normalized()
        for i,p in enumerate(P):
            t=((P[min(i+1,len(P)-1)]-P[max(i-1,0)])).normalized();u=(u-t*u.dot(t)).normalized();w=t.cross(u);s.v+=[tuple(p+(u*math.cos(k*math.tau/n)+w*math.sin(k*math.tau/n))*rs[i]) for k in range(n)]
        for i in range(len(P)-1):
            for k in range(n):j=(k+1)%n;s.face((b+i*n+k,b+i*n+j,b+i*n+n+j,b+i*n+n+k),m,True)
        if cap:s.face([b+k for k in range(n)][::-1],m);e=b+(len(P)-1)*n;s.face([e+k for k in range(n)],m)
    def grid(s,nx,ny,fn,m,close=False,smooth=True):
        b=len(s.v);s.v+=[tuple(fn(i,j)) for j in range(ny) for i in range(nx)]
        for j in range(ny-1):
            for i in range(nx if close else nx-1):k=(i+1)%nx;s.face((b+j*nx+i,b+j*nx+k,b+j*nx+nx+k,b+j*nx+nx+i),m,smooth)
        return b
    def ball(s,c,r,m,n=6,k=4):
        c=V(c);r=(r,)*3 if isinstance(r,(int,float)) else r
        s.grid(n,k+1,lambda i,j:(c.x+r[0]*math.sin(math.pi*(j/k*.98+.01))*math.cos(i*math.tau/n),c.y+r[1]*math.sin(math.pi*(j/k*.98+.01))*math.sin(i*math.tau/n),c.z-r[2]*math.cos(math.pi*(j/k*.98+.01))),m,True)
    def add(s,me,X=Matrix(),mats=None):
        """render script"""
        b=len(s.v);s.v+=[tuple(X@v.co) for v in me.vertices]
        for p in me.polygons:s.face([b+i for i in p.vertices],(mats or me.materials)[p.material_index if not mats else 0],p.use_smooth)
    def mesh(s,name):
        me=D.meshes.new(name);me.from_pydata(s.v,[],s.f)
        for m in s.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',s.m);me.polygons.foreach_set('use_smooth',s.s)
        for k,v in s.at.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
        me.update();return me
_ME={}
def ME(name,fn):
    """render script"""
    if name not in _ME or _ME[name].name not in D.meshes:a=A();fn(a);_ME[name]=a.mesh('细_'+name)
    return _ME[name]
def text(s,size,m,font='NotoSerifSC-Bold.otf',ext=.0,bevel=0.,res=3,space=1.):
    """render script"""
    k=f'字_{s}_{size}_{m.name}_{font}_{ext}'
    if k in _ME:return _ME[k]
    p=os.path.join(R,'fonts',font);c=D.curves.new(k,'FONT');c.font=next((f for f in D.fonts if os.path.basename(f.filepath)==font),None) or D.fonts.load(p);c.body=s;c.size=size;c.extrude=ext;c.bevel_depth=bevel;c.resolution_u=res;c.align_x='CENTER';c.space_character=space
    o=O.new(k,c);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));O.remove(o);D.curves.remove(c)
    me.transform(Matrix.Rotation(math.pi/2,4,'X'));me.materials.clear();me.materials.append(m);me.name='细_'+k;_ME[k]=me;return me
def cap_fn(a,w,d,h,seed,m,nx=9,ny=7,over=.02,z=0.,cx=0.,cy=0.):
    """render script"""
    def g(i,j):
        u=i/(nx-1)*2-1;v=j/(ny-1)*2-1;e=(1-abs(u)**5)*(1-abs(v)**5);n=ns(u*w*3+seed*7.7,v*d*3,seed*3.3)
        ed=max(abs(u),abs(v));return (cx+u*(w/2+over)*(1+.03*n),cy+v*(d/2+over)*(1+.05*n),z+(h*(e**.45)*(1+.35*n) if ed<.999 else -.012-.012*n))
    a.grid(nx,ny,g,m)

GIFT=[(.45,.02,.025),(.02,.14,.07),(.75,.72,.66),(.03,.06,.20),(.50,.30,.08),(.30,.02,.10),(.10,.30,.33)]
CLOTH=[(.30,.02,.03),(.018,.02,.03),(.42,.30,.17),(.04,.08,.19),(.55,.52,.47),(.025,.08,.045),(.16,.05,.13),(.34,.35,.37)]
def _gift(a,w,d,h,rb):
    p=M('细_礼纸',lambda q:q.set(Base_Color=q.mix(q.r(q.noise(5,2,q.obj()),.35,.65,0.,.35),q.ocol(),(.02,.02,.02)),Roughness=.32,Coat_Weight=.3));r=pm('细_缎带'+str(rb),((.75,.56,.24),(.80,.78,.74),(.55,.02,.03))[rb],.25,(.7,0.,0.)[rb],Sheen_Weight=.3);e=.0025;t=.016
    a.box(-w/2,w/2,-d/2,d/2,0,h*.80,p,.003);a.box(-w/2-.004,w/2+.004,-d/2-.004,d/2+.004,h*.78,h,p,.004)
    a.box(-t,t,-d/2-.004-e,d/2+.004+e,0,h+e,r);a.box(-w/2-.004-e,w/2+.004+e,-t,t,0,h+e,r)
    for k in range(5):
        th=k*math.tau/5+.3;c,s_=math.cos(th),math.sin(th);L=min(w,d)*.24
        def g(i,j):
            u=i/8*math.pi*2;x=L*(.5-.5*math.cos(u))*.9;z=h+.006+L*.42*math.sin(u)*(.4+.6*math.sin(u/2));y=(j-.5)*t*1.6;return (x*c-y*s_,x*s_+y*c,max(z,h+.004))
        a.grid(9,2,g,r)
def gift(i):
    w,d,h,b=((.30,.24,.14,0),(.22,.22,.24,1),(.42,.30,.10,2),(.16,.16,.16,0),(.34,.20,.22,1))[i%5];return ME(f'礼盒{i%5}',lambda a:_gift(a,w,d,h,b)),h
def fabric():
    def f(q):
        p=q.obj();w=q.n('ShaderNodeTexWave',{'Vector':p,'Scale':95.,'Distortion':1.5});q.set(Base_Color=q.mix(q.f('MULTIPLY',w.outputs['Fac'],.35),q.ocol(),(.01,.01,.012)),Roughness=.85,Sheen_Weight=.4);q.bump(q.f('MULTIPLY',w.outputs['Fac'],.0015),1.,.6)
    return M('细_布料',f)
def _garment(a,L,seed,flare,sleeve):
    """render script"""
    m=fabric();h=pm('细_铬',(.6,.6,.62),.15,1.);r=random.Random(seed)
    def g(i,j):
        t=j/10;th=i/20*math.tau;half=(.055+.165*ss(0,.10,t))*(1+flare*t);th_=(.018+.035*ss(0,.25,t))*(1+.5*t);fold=1+.30*t*math.sin(th*7+seed)*ss(.2,1,t);y=half*math.cos(th);sag=-.055*abs(math.cos(th))*ss(0,.12,t)*(1-t)
        return (th_*math.sin(th)*fold+.012*math.sin(t*5+seed),y,-L*t+sag+.004*math.sin(th*5))
    a.grid(20,11,g,m,True)
    if sleeve:
        for s in(-1,1):a.tube([(.0,s*.20,-.06),(.01,s*.235,-.20),(.018,s*.235,-.40),(.012,s*.225,-.62)],[.045,.055,.05,.042],m,9)
    a.tube([(0,-.20,-.05),(0,0,.012),(0,.20,-.05)],.006,h,5);a.tube([(0,0,.012),(0,0,.04),(0,.022,.062),(0,.012,.088),(0,-.012,.085)],.0022,h,5)
def garment(i):
    L,fl,sl=((1.05,.25,1),(.72,.05,1),(1.25,.45,0),(.95,.1,1),(.62,.0,1))[i%5];return ME(f'衣{i%5}',lambda a:_garment(a,L,i%5*3.1+1,fl,sl))
def rack(X,x,y,w,z0,seed):
    """render script"""
    r=random.Random(seed);h=1.55
    def f(a):
        c=pm('细_黄铜',(.62,.42,.17),.22,1.)
        for s in(-1,1):a.tube([(s*w/2,0,0),(s*w/2,0,h)],.012,c,8);a.tube([(s*w/2,-.22,.012),(s*w/2,.22,.012)],.012,c,8)
        a.tube([(-w/2,0,h),(w/2,0,h)],.012,c,8)
    put('挂衣杆',ME(f'衣杆{w:.2f}',f),(x,y,z0),M=X);t=-w/2+.10;pal=r.sample(CLOTH,3)
    while t<w/2-.08:
        put('衣',garment(r.randrange(5)),(x+t,y,z0+h-.09),r.uniform(-.13,.13),r.uniform(.95,1.05),r.choice(pal),X);t+=r.uniform(.075,.16)
def _bag(a,w,d,h):
    m=pm('细_皮',None,.32,0.,Coat_Weight=.4);g=pm('细_黄铜',(.62,.42,.17),.22,1.)
    def f(i,j):
        t=j/6;th=(i+.5)/16*math.tau;c,s=math.cos(th),math.sin(th);p=.35;k=1-.22*t;q=lambda v:math.copysign(abs(v)**p,v);sh=(.0 if j in(0,6) else 1.);return (w/2*k*q(c)*(.97+.03*sh),d/2*k*q(s)*(.92+.08*sh),h*t)
    b=a.grid(16,7,f,m,True);a.face([b+6*16+i for i in range(16)],m)
    for s in(-1,1):a.tube([(-w*.22,s*d*.3,h*.97),(-w*.2,s*d*.34,h*1.25),(0,s*d*.35,h*1.42),(w*.2,s*d*.34,h*1.25),(w*.22,s*d*.3,h*.97)],.006,m,6)
    a.box(-.02,.02,-d/2*.95,-d/2*.84,h*.55,h*.68,g,.003)
def _shoe(a):
    m=pm('细_皮',None,.32,0.,Coat_Weight=.4)
    for s in(-1,1):
        def f(i,j):
            t=j/9;th=i/12*math.tau;w=.036*(.75+.5*math.sin(math.pi*min(t*1.1,1)))*(1 if j not in(0,9) else .3);z=.075*(1-ss(0,.65,t))+.012;hh=(.03+.012*(1-t))*(1 if j not in(0,9) else .3);return (s*.05+w*math.cos(th),.12-.25*t,z+hh*(1+math.sin(th))*.8)
        a.grid(12,10,f,m,True);a.tube([(s*.05,.105,.08),(s*.05,.112,0)],[.012,.005],m,7)
def _plinth(a,w,d,h):a.box(-w/2,w/2,-d/2,d/2,0,h,pm('细_展台',(.62,.59,.54),.4),.008)
def goods(X,x,y,z,seed):
    """render script"""
    r=random.Random(seed);h=r.choice((.25,.45,.7,.95));put('展台',ME(f'展台{h}',lambda a:_plinth(a,.42,.42,h)),(x,y,z),r.uniform(-.1,.1),M=X);k=r.random()
    if k<.5:put('包',ME('包%d'%(seed%3),lambda a:_bag(a,*((.30,.13,.21),(.24,.10,.17),(.36,.16,.27))[seed%3])),(x,y,z+h),r.uniform(-.4,.4),1.,r.choice(CLOTH),X)
    elif k<.8:put('鞋',ME('鞋',_shoe),(x,y,z+h),r.uniform(-.7,.7),1.,r.choice(CLOTH),X)
    else:
        t=z+h
        for q in range(3):g,hh=gift(r.randrange(5));s=1-.2*q;put('礼盒',g,(x,y,t),r.uniform(-.5,.5),s*.9,r.choice(GIFT),X);t+=hh*s*.9
def shops(y0,y1,sides=(-1,1)):
    """render script"""
    L=[]
    for i in range(7):
        o=O.get(f'橱窗_{i}')
        if not o:continue
        me=o.data;rz=me.attributes['rz'].data;sc=me.attributes['sc'].data
        for j,v in enumerate(me.vertices):
            c=v.co
            if abs(abs(c.x)-SW)<.4 and y0<=c.y<=y1 and (1 if c.x>0 else -1) in sides:L.append((i,round(c.y,3),1 if c.x>0 else -1,2.5*sc[j].vector[0],Matrix.LocRotScale(c,Matrix.Rotation(rz[j].value,3,'Z').to_quaternion(),None)))
    return sorted(L,key=lambda t:(t[1],t[2]))

def no_people():
    """render script"""
    n=0
    for o in [o for o in O if o.type=='MESH' and o.name.startswith('橱窗_') and o.name.rsplit('_',1)[-1] in('man','ski','jewel')]:
        me=o.data
        if me.get('无人'):continue
        me['无人']=1;kind=o.name.rsplit('_',1)[-1];nm=[m.name if m else '' for m in me.materials]
        kill=lambda s:s.startswith('模特') or (kind in('man','ski') and s.startswith('衣_')) or (kind=='ski' and s.startswith('黑铁'))
        import bmesh
        bm=bmesh.new();bm.from_mesh(me);F=[f for f in bm.faces if kill(nm[f.material_index])];n+=len(F);bmesh.ops.delete(bm,geom=F,context='FACES')
        if kind=='man':
            a=A();r=random.Random(o.name);pl=pm('细_展台',(.62,.59,.54),.4)
            for x in(-1.75,-.75,.45,1.6):
                y=r.uniform(.9,1.3);h=r.choice((.3,.55,.8));a.box(x-.22,x+.22,y-.22,y+.22,.45,.45+h,pl,.008);z=.45+h
                for q in range(r.randint(1,3)):
                    w=.17-.04*q;hh=r.uniform(.10,.2);k=r.randrange(4);c=pm(f'细_盒{k}',GIFT[k],.35);rb=pm('细_缎带0',(.75,.56,.24),.25,.7);a.box(x-w,x+w,y-w*.8,y+w*.8,z,z+hh,c,.004);a.box(x-.014,x+.014,y-w*.8-.003,y+w*.8+.003,z,z+hh+.003,rb);a.box(x-w-.003,x+w+.003,y-.014,y+.014,z,z+hh+.003,rb);z+=hh
            t=a.mesh('tmp');b=len(me.materials)
            for m in t.materials:me.materials.append(m)
            t.polygons.foreach_set('material_index',[p.material_index+b for p in t.polygons]);bm.from_mesh(t);D.meshes.remove(t)
        bm.to_mesh(me);bm.free();me.update()
    return n

NAMES=['ORLA VENN','THISTLE & MOTH','CASIMIR LOOM','BELLWETHER GOODS','HARROW & FINCH','ODETTE MARLO','VESPER ROW','TALLOW & PINE','QUILLON SILVER','LUMEN ATELIER','NORTHLIGHT','MAISON OUBLIE','PEREGRINE HAT CO.','SABLE & SALT','WINTERBOURNE']
def foggy():
    def f(q):
        p=q.obj();x,y,z=q.xyz(p);w=q.xyz(q.pos());r=q.ornd();n=q.noise(2.3,5,q.pos(),.6);fine=q.noise(60,3,q.pos())
        low=q.r(q.f('ADD',z,q.f('MULTIPLY_ADD',n,.9,-.45)),1.0,.42);u=q.f('ABSOLUTE',q.attr('u'));side=q.f('MULTIPLY',q.r(q.f('ADD',u,q.f('MULTIPLY_ADD',n,.5,-.25)),.78,1.02),.8)

        st=q.n('ShaderNodeCombineXYZ',{0:q.f('MULTIPLY',w[1],26.),1:q.f('MULTIPLY',z,.7),2:0.});run=q.r(q.noise(1.,2,st),.60,.70);al=q.f('MULTIPLY',q.f('MAXIMUM',low,side),q.f('SUBTRACT',1.,q.f('MULTIPLY',run,.75)))
        al=q.f('MULTIPLY',al,q.f('MULTIPLY_ADD',fine,.5,.25));al=q.f('MULTIPLY_ADD',al,.55,.004)
        d=q.n('ShaderNodeBsdfDiffuse',{0:(.72,.76,.82)});t=q.n('ShaderNodeBsdfTranslucent',{0:(.72,.76,.82)});a=q.n('ShaderNodeMixShader',{0:.62,1:d,2:t});q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:al,1:q.n('ShaderNodeBsdfTransparent'),2:a}))
    return M('细_玻璃雾',f)
def reflect():
    """render script"""
    def f(q):
        b=q.n('ShaderNodeBump',{'Height':q.noise(.9,1,q.pos()),'Distance':.0008,'Strength':1.});g=q.n('ShaderNodeBsdfGlossy',{0:(.9,.95,1.),'Roughness':.015,'Normal':b});q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:q.f('MULTIPLY_ADD',q.n('ShaderNodeFresnel',{0:1.5}),1.1,.035),1:q.n('ShaderNodeBsdfTransparent'),2:g}))
    return M('细_玻璃反光',f)
BULB={'warm':[(1,.55,.20)],'cool':[(.62,.80,1.)],'multi':[(1,.04,.02),(1,.50,.06),(.05,.8,.15),(.08,.22,1.),(1,.55,.20)]}
def _bulbs(a,P,pal,r=.013):
    for i,p in enumerate(P):
        c=BULB[pal][i%len(BULB[pal])];m=em('细_灯珠_%s%d'%(pal,i%len(BULB[pal])),c,14 if pal!='multi' else 11,twinkle=.55);a.ball(p,(r,r,r*1.5),m,5,3)
def swag(W,seed,pal,drops):
    a=A();r=random.Random(seed);wire=pm('细_电线',(.01,.03,.015),.6);P=[];n=4;y=.20;X=[-W+.15+(2*W-.3)*i/n for i in range(n+1)]
    for s in range(n):
        L=[];d=r.uniform(.22,.34)
        for j in range(13):t=j/12;L.append((X[s]+(X[s+1]-X[s])*t,y+.01*math.sin(j*2.),3.36-d*4*t*(1-t)))
        a.tube(L,.003,wire,4,False);P+=[(p[0],p[1]+.012*math.sin(i*2.4),p[2]-.018) for i,p in enumerate(L[:-1])]
    if drops:
        for k in range(int(2*W/.24)):
            x=-W+.18+k*.24;l=r.uniform(.45,1.25);a.tube([(x,y+.04,3.42),(x+.01,y+.04,3.42-l)],.0022,wire,3,False);P+=[(x+r.uniform(-.01,.01),y+.04,3.42-l+.11*q) for q in range(int(l/.11))]
    _bulbs(a,P,pal,.011);return a.mesh('细_灯串')
def _needles(a,P,m,L=.05,w=.004,seed=1):
    """render script"""
    r=random.Random(seed)
    for p,d in P:
        d=(V(d)+V((r.gauss(0,.45),r.gauss(0,.45),r.gauss(0,.45)))).normalized();s=d.cross(V((r.random()-.5,r.random()-.5,r.random()-.5))).normalized()*w;p=V(p);a.q([p-s,p+s,p+d*L*r.uniform(.7,1.2)],m)
def _wreath(a):
    m=pm('细_松针',(.018,.07,.03),.6);r=random.Random(5);P=[]
    for i in range(1300):t=r.random()*math.tau;p=r.random()*math.tau;d=V((math.cos(t)*math.cos(p),-abs(math.sin(p)) if r.random()<.8 else math.sin(p),math.sin(t)*math.cos(p)));P.append((V((math.cos(t)*.20,0,math.sin(t)*.20))+d*.035,d+V((-math.sin(t),0,math.cos(t)))*.7))
    _needles(a,P,m,.05,.0035);_bulbs(a,[(math.cos(i*.42)*(.20+.03*(-1)**i),-.055,math.sin(i*.42)*(.20+.03*(-1)**i)) for i in range(15)],'warm',.008);b=pm('细_缎带2',(.55,.02,.03),.25)
    for s in(-1,1):a.grid(9,2,lambda i,j:(s*.10*(.5-.5*math.cos(i/8*math.tau)),-.07-.03*j,-.20+.045*math.sin(i/8*math.tau)),b);a.grid(5,2,lambda i,j:(s*(.02+.03*i/4+.028*j),-.07-.004*math.sin(i*2),-.20-.16*i/4),b)
def _tree(a):
    m=pm('细_松针',(.018,.07,.03),.6);r=random.Random(8);P=[];B=[]
    for i in range(3200):
        u=1-math.sqrt(r.random());z=.16+.95*u;t=r.random()*math.tau;R_=.34*(1-u)*(.72+.28*math.cos((u*7%1)*math.pi/2))+.01;k=r.random()**.5;P.append(((math.cos(t)*R_*k,math.sin(t)*R_*k,z-.05*k),(math.cos(t),math.sin(t),-.15)))
    for i in range(60):u=i/60;t=i*2.4;R_=.33*(1-u)+.015;B.append((math.cos(t)*R_,math.sin(t)*R_,.16+.93*u))
    _needles(a,P,m,.06,.004);_bulbs(a,B,'warm',.009);a.tube([(0,0,0),(0,0,.3)],.02,pm('细_展台',(.62,.59,.54),.4),8);a.tube([(0,0,0),(0,0,.14)],[.09,.11],pm('细_黄铜',(.62,.42,.17),.22,1.),14);a.ball((0,0,1.13),.028,em('细_灯珠_warm0',BULB['warm'][0],14),6,4)
def _door(a,seed):
    """render script"""
    f=pm('细_门框',(.016,.016,.018),.32,.3);g=pm('细_黄铜',(.62,.42,.17),.22,1.);w=.50;h=2.55
    for x0,x1,z0,z1 in((-w-.07,-w,0,h+.07),(w,w+.07,0,h+.07),(-w-.07,w+.07,h,h+.07)):a.box(x0,x1,-.12,.06,z0,z1,f,.006)
    for x0,x1,z0,z1 in((-w,-w+.085,.03,h),(w-.085,w,.03,h),(-w+.085,w-.085,h-.10,h),(-w+.085,w-.085,.03,.30)):a.box(x0,x1,-.085,-.035,z0,z1,f,.004)
    a.box(-w+.09,w-.09,-.089,-.084,.06,.27,g);a.q([(-w+.08,-.06,.3),(w-.08,-.06,.3),(w-.08,-.06,h-.1),(-w+.08,-.06,h-.1)],reflect())
    a.tube([(w-.13,-.09,.95),(w-.13,-.135,.97),(w-.13,-.135,1.43),(w-.13,-.09,1.45)],.011,g,8);a.box(w-.075,w-.03,-.092,-.08,1.08,1.16,g,.003)
    a.box(-w-.07,w+.07,-.34,.05,-.05,.03,pm('细_石阶',(.20,.19,.18),.6,0.,.9),.01)
    v=pm('细_门里',(.055,.045,.038),.8);a.q([(-w,.03,.0),(w,.03,.0),(w,.03,.45),(-w,.03,.45)],v)
def _closed(a):
    b=pm('细_牌底',(.60,.55,.45),.5);r=pm('细_牌红',(.42,.015,.012),.45);k=pm('细_电线2',(.05,.05,.05),.5);a.box(-.15,.15,-.004,.004,-.10,.10,r,.003);a.box(-.14,.14,-.0052,-.004,-.09,.09,b);a.box(-.133,.133,-.0060,-.005,-.083,.083,r)
    t=pm('细_牌字',(.85,.82,.74),.5);a.add(text('CLOSED',.080,t),Matrix.Translation((0,-.0066,-.012)));a.add(text('SEE YOU NEXT YEAR',.022,t,'NotoSansSC-Bold.otf'),Matrix.Translation((0,-.0066,-.058)))
    a.tube([(-.12,0,.10),(0,.01,.21),(.12,0,.10)],.0014,k,4)
def backlit(c):
    def f(q):
        x,y,z=q.xyz(q.obj());e=q.n('ShaderNodeEmission',{0:c,1:q.f('MULTIPLY',q.r(q.f('ABSOLUTE',q.f('SUBTRACT',z,.65)),.75,.1,.35,1.),.8)});q.i(q.o.inputs[0],e);q.m.cycles.emission_sampling='NONE'
    return M('细_背光_%02d%02d'%(c[0]*99,c[2]*99),f)
def windows(y0,y1,sides=(-1,1),signs=True,doors=True,skip=(),dim=.4):
    """render script"""
    n=0
    if dim is not None and not bpy.context.scene.get('真夜'):
        for i in range(7):
            m=D.materials.get(f'橱窗灯_{i}');e=m and next((x for x in m.node_tree.nodes if x.type=='EMISSION'),None)
            if e:m['原亮']=m.get('原亮',e.inputs[1].default_value);e.inputs[1].default_value=m['原亮']*dim*(1.,.8,.5,1.1,.6,1.,1.)[i]
    for kind,y,sd,W,X in shops(y0,y1,sides):
        if any(abs(y-s)<3 for s in skip):continue
        n+=1;sid=int(round(y*10))*2+(sd>0);r=random.Random(sid);z0=.45;idx=int(math.floor(y/5.6))+(sd>0)*7;pal=('warm','cool','warm','multi')[idx%4];door=doors and idx%2==0 and kind not in(4,5);dx=W-.78 if r.random()<.5 else -W+.78;clear=lambda x,m=.72:not door or abs(x-dx)>m
        put('灯串',swag(W,sid,pal,kind not in(4,5) and r.random()<.45),M=X)

        a=A();a.q([(-W+.06,.028,z0),(W-.06,.028,z0),(W-.06,.028,3.52),(-W+.06,.028,3.52)],reflect());put('橱窗反光',a.mesh('细_反光'),M=X).visible_shadow=False
        a=A();a.grid(9,5,lambda i,j:((i/8*2-1)*(W-.06),.058,z0+3.07*j/4),foggy());a.at['u']=[(i/8*2-1) for j in range(5) for i in range(9)];o=put('橱窗雾',a.mesh('细_雾'),M=X);o.visible_shadow=False
        if kind in(0,2,3):
            c=((1.,.62,.30),(.55,.75,1.),(1.,.80,.58),(.95,.35,.28))[r.randrange(4)];f=pm('细_门框',(.016,.016,.018),.32,.3);w=.75
            if kind!=3:
                a=A();a.q([(-w,-.012,0),(w,-.012,0),(w,-.012,1.3),(-w,-.012,1.3)],backlit(c))
                for q in((-w-.03,w+.03,-.03,0),(-w-.03,w+.03,1.3,1.33),(-w-.03,-w,0,1.3),(w,w+.03,0,1.3)):a.box(q[0],q[1],-.04,.0,q[2],q[3],f)
                put('背光板',a.mesh('细_背光'),(r.uniform(-.5,.5),2.37,1.95),M=X)
                for s in(-1,1):rack(X,s*(W*.55),1.85,min(1.5,W*.75),z0,sid+s)
        if kind in(1,6):
            a=A()
            for z in(1.72,2.45):a.box(-W*.86,W*.86,2.12,2.135,z-.022,z-.012,em('细_灯条',(1.,.72,.42) if kind==1 else (1.,.55,.25),7))
            put('灯条',a.mesh('细_灯条'),M=X)
        if kind==4:continue

        x=-W+.42;fy=.42
        while x<W-.35:
            if clear(x,.45):
                k=r.random();zz=z0
                if k<.42:
                    for q in range(r.randint(1,3)):
                        g,h=gift(r.randrange(5));s=r.uniform(.9,1.25)*(1-.18*q);put('礼盒',g,(x+r.uniform(-.03,.03),fy+r.uniform(-.02,.1),zz),r.uniform(-.6,.6),s,r.choice(GIFT),X);zz+=h*s
                    if r.random()<.6:g,h=gift(r.randrange(5));put('礼盒',g,(x+.27,fy+.16,z0),r.uniform(-1,1),.9,r.choice(GIFT),X)
                elif k<.62 and kind!=5:put('小圣诞树',ME('圣诞树',_tree),(x,fy+.18,z0),r.random()*6,r.uniform(.9,1.25),M=X)
                elif kind!=5:goods(X,x,fy+.12,z0,sid*3+int(x*10))
            x+=r.uniform(.55,.95)
        a=A();cap_fn(a,2*W-.05,.10,.05,sid,snowm(),40,5,.0,.45,0.,-.0)
        if not door:put('窗台雪',a.mesh('细_窗台雪'),(0,-.02,0),M=X)
        if door:
            put('店门',ME('店门',lambda a:_door(a,0)),(dx,0,.06),M=X);put('CLOSED牌',ME('CLOSED牌',_closed),(dx+.02,-.050,1.50),M=X@Matrix.Translation((dx+.02,-.05,1.5))@Matrix.Rotation(r.uniform(-.07,.07),4,'Y')@Matrix.Translation((-dx-.02,.05,-1.5)))
            put('花环',ME('花环',_wreath),(dx,-.10,2.02),M=X)
        if signs:
            s=NAMES[(idx*4+3)%len(NAMES)];st=idx%3;fo=('NotoSerifSC-Bold.otf','NotoSansSC-Bold.otf','NotoSerifSC-Regular.otf','LXGWWenKaiTC-Regular.ttf')[idx%4];m=(pm('细_黄铜',(.62,.42,.17),.22,1.),em('细_店名亮',(1.,.80,.55),5.),pm('细_店名白',(.72,.70,.66),.4))[st]
            me=text(s,.30,m,fo,.016,.002,space=1.18);w=max(v.co.x for v in me.vertices)*2;k=min(1.,(2*W-.5)/w);hot=sd>0 and 9<y<71;yy=-.018 if hot else -.14;zz=4.14 if hot else 3.86;put('店名_'+s,me,(0,yy,zz),0.,k,M=X)
            if st==0:
                a=A()
                for q in(-1,0,1):
                    p=q*w*k*.36;a.tube([(p,yy,zz+.40),(p,yy-.16,zz+.50),(p,yy-.26,zz+.44)],.008,pm('细_门框',(.016,.016,.018),.32,.3),6);a.tube([(p,yy-.24,zz+.47),(p,yy-.29,zz+.385)],[.02,.045],pm('细_门框',(.016,.016,.018),.32,.3),10,False);a.ball((p,yy-.275,zz+.41),.022,em('细_射灯泡',(1.,.72,.42),40),8,4)
                put('店名射灯',a.mesh('细_射灯'),M=X)
    return n

def _hydrant():
    """render script"""
    def f(a):
        for o in O:
            if o.type=='MESH' and o.parent and o.parent.name=='fire_hydrant_0':a.add(o.data,o.parent.matrix_world.inverted()@o.matrix_world)
        cap_fn(a,.17,.17,.07,3,snowm(),9,9,.0,.775)
    return ME('消防栓',f)
def _plate(a,rows,w,h,c):
    b=pm('细_牌白',(.66,.66,.62),.42,.1);k=pm('细_镀锌',(.33,.34,.35),.42,.8);t=pm('细_牌漆%02d%02d'%(c[0]*99,c[1]*99),c,.45)
    a.box(-w/2,w/2,-.004,0,0,h,b,.0015)
    for x0,x1,z0,z1 in((-w/2+.012,w/2-.012,h-.016,h-.012),(-w/2+.012,w/2-.012,.012,.016),(-w/2+.012,-w/2+.016,.012,h-.012),(w/2-.016,w/2-.012,.012,h-.012)):a.box(x0,x1,-.0046,-.004,z0,z1,t)
    for s,sz,z in rows:a.add(text(s,sz,t,'NotoSansSC-Bold.otf'),Matrix.Translation((0,-.0048,z)))
    for z in(.03,h-.03):a.ball((0,-.005,z),(.007,.004,.007),k,6,3)
def _sign(a,v):
    g=pm('细_杆锈',(.20,.19,.18),.55,.6,.6);a.box(-.024,.024,.0,.028,-.4,2.95,g,.004)
    for i in range(34):a.box(-.004,.004,-.001,0,.1+i*.083,.108+i*.083,pm('细_孔',(.004,.004,.004),.9))
    red=(.45,.012,.012);gr=(.02,.16,.06)
    M_=Matrix.Translation((0,-.003,2.32));b=A();_plate(b,[('NO',.105,.33),('PARKING',.062,.255),('8AM–9:30AM',.038,.185),('MON & THURS',.034,.13),('<———>',.05,.055)],.305,.46,red);a.add(b.mesh('tmp'),M_)
    if v:b=A();_plate(b,[('SNOW ROUTE',.040,.14),('NO STANDING',.034,.085),('DURING EMERGENCY',.022,.045)],.305,.21,red if v==1 else gr);a.add(b.mesh('tmp'),Matrix.Translation((0,-.003,2.08)))
    cap_fn(a,.32,.04,.035,v+5,snowm(),9,5,.005,2.785)
    a.grid(7,6,lambda i,j:(-.15+.30*i/6*(.35+.65*j/5),-.010-.010*ss(0,.4,j/5)*(1+.5*ns(i,j,v)),2.33+.30*(1-j/5)*(.4+.6*ss(6,0,i))),snowm())
def _newsbox(a,i):
    c=((.42,.018,.02),(.015,.07,.22),(.55,.33,.02),(.03,.16,.08))[i];b=pm(f'细_报箱{i}',c,.42,.2,.25);k=pm('细_门框',(.016,.016,.018),.32,.3);w=.215;g=pm('细_镀锌',(.33,.34,.35),.42,.8)
    a.box(-.05,.05,-.05,.05,0,.38,k,.004);a.box(-w,w,-.20,.20,.38,1.10,b,.018);a.box(-w+.03,w-.03,-.212,-.198,.62,1.04,k,.004);a.q([(-w+.05,-.2125,.64),(w-.05,-.2125,.64),(w-.05,-.2125,1.02),(-w+.05,-.2125,1.02)],pm('细_旧报纸',(.36,.34,.29),.7))
    for z,sz in((.965,.045),):a.add(text(('THE COURIER','METRO WEEKLY','HOMES & RENTALS','UPTOWN PRESS')[i],sz*.8,k),Matrix.Translation((0,-.2135,z)))
    for r_ in range(9):a.box(-.15,.15-(r_*7%4)*.03,-.2135,-.213,.92-.028*r_,.928-.028*r_,pm('细_油墨',(.10,.10,.10),.8))
    a.tube([(-.07,-.212,.585),(-.07,-.245,.585),(.07,-.245,.585),(.07,-.212,.585)],.008,g,6);a.box(.09,.17,-.225,-.2,.44,.58,g,.004);a.box(.125,.135,-.227,-.224,.50,.54,k);a.add(text('FREE',.07,pm('细_店名白',(.72,.70,.66),.4),'NotoSansSC-Bold.otf'),Matrix.Translation((-.05,-.2005,.46)));cap_fn(a,.43,.40,.13,i+20,snowm(),11,11,.015,1.10)
def _trash(a,i):
    m=M('细_垃圾袋',lambda q:q.set(Base_Color=q.mix(q.f('MULTIPLY',q.r(q.f('ADD',q.nz(),q.f('MULTIPLY_ADD',q.noise(14,5,q.pos()),1.,-.5)),.5,.8),.8),(.008,.008,.009),SNOWC),Roughness=.24).bump(q.noise(19,4,q.obj(),.6),.02,.9));s=i*9.1
    def g(k,j):
        t=j/15;th=k/26*math.tau;R_=.30*(math.sin(math.pi*min(1.,t*.86+.10))**.62)*(1-.72*ss(.80,.97,t))+.012;f=1+.10*math.sin(th*9+s+t*2)*ss(.35,.95,t)+.16*ns(math.cos(th)*1.5+s,math.sin(th)*1.5,t*2.5)-.05*abs(ns(th*3,t*7,s));zz=.50*t+(.05*math.sin(th*7+s) if j==15 else 0)
        return (R_*f*math.cos(th)*1.08,R_*f*math.sin(th),zz+(.03*math.sin(th*3+s) if j==15 else 0))
    a.grid(26,16,g,m,True);a.tube([(.045*math.cos(q*.7),.045*math.sin(q*.7),.435) for q in range(10)],.007,pm('细_店名白',(.72,.70,.66),.4),5)
    def c(k,j):
        t=j/6;th=k/18*math.tau;R_=.27*math.sin(t*1.45)/math.sin(1.45)*(1+.22*ns(math.cos(th)*2+s,math.sin(th)*2,3.));return (R_*math.cos(th)*1.1,R_*math.sin(th),.53-.235*t**2.2+.03*ns(R_*8,th,s)-(.03 if j==6 else 0))
    a.grid(18,7,c,snowm(),True)
def _bike(a):
    """render script"""
    k=pm('细_轮胎',(.014,.014,.015),.8,0.,.8);c=pm('细_铬旧',(.42,.42,.43),.33,1.);p=pm('细_车漆',(.03,.13,.12),.35,.1,.5,Coat_Weight=.5)
    for x,q in((0,1),(1.03,1)):
        a.grid(40,8,lambda i,j:(x+(.335+.019*math.cos(j/8*math.tau))*math.cos(i/39*math.tau),.019*math.sin(j/8*math.tau),(.335+.019*math.cos(j/8*math.tau))*math.sin(i/39*math.tau)),k);a.grid(40,4,lambda i,j:(x+(.306+.008*(j%2))*math.cos(i/39*math.tau),(-.011,-.011,.011,.011)[j],(.306+.008*(j%2))*math.sin(i/39*math.tau)),c)
        for i in range(28):t=i/28*math.tau;d=.32*(-1)**i;a.tube([(x+.02*math.cos(t+d*2),.028*(-1)**i,.02*math.sin(t+d*2)),(x+.306*math.cos(t),0,.306*math.sin(t))],.0012,c,3,False)
        a.tube([(x,-.05,0),(x,.05,0)],.014,c,8)
        a.grid(16,3,lambda i,j:(x+(.356+.018*math.sin(math.pi*i/15))*math.cos(.5+2.1*i/15),(j-1)*.016,(.352+(.03 if j==1 else 0)*math.sin(math.pi*i/15))*math.sin(.5+2.1*i/15)),snowm())
    H=(.19,0,.62);B_=(.60,0,-.06);S_=(.74,0,.48)
    for s in(-1,1):a.tube([(0,s*.05,0),(.12,s*.05,.38),(.15,0,.46)],.012,p,7);a.tube([(1.03,s*.06,0),(.74,0,.42)],.008,p,6);a.tube([(1.03,s*.06,0),B_],.009,p,6)
    a.tube([(.15,0,.46),(.21,0,.70)],.018,p,8);a.tube([H,B_],.018,p,8);a.tube([H,S_],.016,p,8);a.tube([B_,(.77,0,.60)],.015,p,8)
    a.tube([(.21,0,.70),(.23,0,.78),(.17,0,.80)],.011,c,7);a.tube([(.29,-.29,.80),(.19,-.2,.80),(.17,0,.80),(.19,.2,.80),(.29,.29,.80)],.011,c,7)
    for s in(-1,1):a.tube([(.24,s*.245,.80),(.31,s*.31,.80)],.016,k,8)
    a.tube([(.62,0,.615),(.78,0,.62),(.90,0,.63)],[.02,.05,.085],k,9);cap_fn(a,.26,.12,.06,4,snowm(),9,7,.0,.66,.80)
    for i in range(3):a.tube([(.36+.02*i,.03,.25+.02*i),(.30,.05,-.1),(.2,.08,-.35)],.009,pm('细_锁链',(.10,.10,.11),.4,.8),6)
def _flyer(a,i,rad=.108):
    """render script"""
    pa=pm(f'细_传单{i}',((.62,.58,.44),(.60,.30,.28),(.40,.52,.42))[i],.8);ink=pm('细_传单墨%d'%i,((.42,.02,.015),(.06,.05,.05),(.02,.10,.05))[i],.8);tp=pm('细_胶带',(.55,.53,.46),.25);w,h=.20,.27
    def P(u,v,e=0.):
        k=ss(.55,1.,u/w*2)*ss(.25,1.,-v/h*2)*.05+ss(.6,1.,-u/w*2)*ss(.5,1.,v/h*2)*.025;R_=rad+.003+e+k;t=u/rad*(1-k*3);return (R_*math.sin(t),-R_*math.cos(t),v)
    a.grid(15,8,lambda i_,j:P(-w/2+w*i_/14,-h/2+h*j/7),pa)
    def bend(s,sz,z,f='NotoSansSC-Bold.otf'):
        me=text(s,sz,ink,f);b=len(a.v);a.v+=[P(v.co.x,z+v.co.z,.0012) for v in me.vertices]
        for p in me.polygons:a.face([b+q for q in p.vertices],ink)
    T=(('LUCKY LANTERN','NOODLES · DUMPLINGS'),('NONNA PIA','PIZZA BY THE SLICE'),('JADE KITCHEN','OPEN LATE'))[i];bend(T[0],.021,.085,'NotoSerifSC-Bold.otf');bend(T[1],.0125,.062);bend('FREE DELIVERY',.019,-.105)
    r=random.Random(i)
    for c_ in(-1,1):
        for q in range(9):l=r.uniform(.035,.07);x=c_*.047-.037;z=.040-.0135*q;a.grid(5,2,lambda i_,j:P(x+l*i_/4,z+.0032*j,.0012),ink)
    for z in(-.112,.118):a.grid(13,2,lambda i_,j:P(-w/2-.012+(w+.024)*i_/12,z+.018*j,.0022),tp)
GAPS={}
def _bankh(y,sd):
    """render script"""
    k=round(y/PITCH);e=min(1.,ss(hw(k)+1.6,hw(k)+4.4,abs(y-k*PITCH)));b=math.floor(y/PITCH);r=random.Random(b*2+sd)
    for _ in range(2):c=b*PITCH+r.uniform(17,64);e*=1-(1-.12)*ss(1.25,.45,abs(y-c)*1.)
    return e*(.40+.26*ns(y*.17,sd*5.)+.10*ns(y*.9,sd*9.))
def curb(y0,y1,sides=(-1,1),bank=1.,props=True,skip=()):
    """render script"""
    rnd=random.Random(int(y0*10)*7919+int(y1*10));dm=dirtym();dy=.07 if y1-y0<=70 else .10;NX=17
    for sd in sides:
        y=y0
        while y<y1-.01:
            ye=min(y1,y+12);ny=max(2,int(round((ye-y)/dy))+1);a=A();dirt=[]
            for j in range(ny):
                yy=y+(ye-y)*j/(ny-1);H=_bankh(yy,sd)*bank;ci=math.floor(yy/.29);cr=random.Random(ci*31+sd);cut=cr.uniform(-.075,.075);fu=yy/.29-ci
                for i in range(NX):
                    s=i/(NX-1);x=7.92+1.06*s
                    if s<.62:h=H*ss(0,.60,s)**.8
                    else:
                        q=(s-.62)/.38;e=.45+cut*4;h=H*(1-ss(e-.10,e+.13,q))*(1-.10*q)-.02*(abs(fu-.5)>.46)
                    lump=.05*ns(x*5,yy*5,sd)+.028*ns(x*13,yy*13,sd)+.06*max(0,ns(x*2.6,yy*2.6,sd+4.))
                    x+=.05*ns(yy*1.7,s*3,sd)+.02*ns(yy*9,s*9,sd);g=ground_z(sd*x,yy);k=min(1.,H/.2)
                    a.v.append((sd*x,yy,g+(h+lump*k-.035 if 0<i<NX-1 else -.10)));dirt.append(max(0.,min(1.,(1.12-1.15*ss(.0,.52,s)+.35*ns(yy*.8,s*2,sd+8.)) if s<.62 else .20+.35*ss(.6,1.,(s-.62)/.38))))
            for j in range(ny-1):
                for i in range(NX-1):F=(j*NX+i,j*NX+i+1,(j+1)*NX+i+1,(j+1)*NX+i);a.face(F if sd>0 else F[::-1],dm,True)
            a.at['dirt']=dirt;put('路沿雪堆',a.mesh('细_雪堆'));y=ye

        for i in range(4):
            def ch(a,i=i):
                b=a.grid(9,7,lambda u,v:(lambda t,p,f:(f*math.sin(p)*math.cos(t),f*math.sin(p)*math.sin(t)*.8,f*math.cos(p)*.62))(u/9*math.tau,(.02+.96*v/6)*math.pi,1+.55*ns(math.cos(u/9*math.tau)*1.3+i*5,math.sin(u/9*math.tau)*1.3,v*.5)),dm,True,False);a.at['dirt']=[.35+.25*(q%3) for q in range(len(a.v))]
            ME(f'雪块{i}',ch)
        for _ in range(int((y1-y0)*5*bank)):
            yy=rnd.uniform(y0,y1);H=_bankh(yy,sd)
            if H<.18:continue
            t=rnd.random();x=8.0-abs(rnd.gauss(0,.22)) if t<.7 else 9.0+abs(rnd.gauss(0,.18));s=rnd.uniform(.025,.075)*(1.7 if rnd.random()<.12 else 1);put('雪块',ME(f'雪块{rnd.randrange(4)}',None),(sd*x,yy,ground_z(sd*x,yy)+s*.25),rnd.random()*6,s)

        for v in O['路灯'].data.vertices:
            if abs(v.co.x-sd*8.75)<.1 and y0<=v.co.y<=y1:
                for q in range(rnd.randint(1,2)):i=rnd.randrange(3);put('外卖单',ME(f'传单{i}',lambda a:_flyer(a,i)),(v.co.x,v.co.y,v.co.z+1.38+.30*q),(math.pi if sd<0 else 0)+rnd.uniform(-1.3,1.3)+(math.pi/2 if sd>0 else -math.pi/2)*0,1)
        if not props:continue

        busy=[v.co.y for v in O['路灯'].data.vertices if abs(v.co.x-sd*8.75)<.1]+[v.co.y for n in '123' if O.get(f'树_{n}组') for v in O[f'树_{n}组'].data.vertices if abs(v.co.x-sd*9.1)<.6]+list(skip)
        yy=math.ceil(y0/7.3)*7.3;c=0
        while yy<y1:
            i=int(round(yy/7.3));r=random.Random(i*2+(sd>0)+77);p=yy+r.uniform(-1.5,1.5);k=round(p/PITCH);kind=(i*2+(sd>0)*3)%7
            if abs(p-k*PITCH)>hw(k)+5 and y0<p<y1 and all(abs(p-b)>1.6 for b in busy):
                x=sd*8.72;g=ground_z(x,p);f=lambda:-math.pi/2 if sd>0 else math.pi/2
                if kind in(0,4):put('停车牌',ME(f'停车牌{i%3}',lambda a:_sign(a,i%3)),(x,p,g),(.55 if sd>0 else -.55)+r.uniform(-.1,.1),1).rotation_euler.rotate_axis('X',r.uniform(-.035,.035))
                if kind==4 or kind==2:
                    M_=Matrix.Translation((x+sd*.10,p+.25,g+.18))@Matrix.Rotation(math.pi/2+r.uniform(-.12,.12),4,'Z')@Matrix.Rotation(r.uniform(.12,.3)*sd,4,'X')@Matrix.Rotation(r.uniform(-.08,.05),4,'Y');put('脚踏车',ME('脚踏车',_bike),M=M_)
                if kind==1:
                    for q in range(r.randint(2,4)):t=(i+q)%4;put('报箱',ME(f'报箱{t}',lambda a:_newsbox(a,t)),(sd*(9.12+r.uniform(-.02,.03)),p+q*.52,g-.10+r.uniform(-.03,.03)),f()+r.uniform(-.06,.06),1)
                if kind==3 and all(abs(p-h.matrix_world.translation.y)>3 for h in O if h.name.startswith('fire_hydrant_') and h.type=='EMPTY'):put('消防栓',_hydrant(),(sd*8.92,p,g-.02),r.uniform(-.5,.5)+(0 if sd>0 else math.pi),1.)
                if kind in(5,6):
                    for q in range(r.randint(5,9)):lv=q>5;t=r.randrange(3);put('垃圾袋',ME(f'垃圾袋{t}',lambda a:_trash(a,t)),(sd*(9.05+r.uniform(-.28,.32)),p+r.uniform(-.95,.95)*(1 if not lv else .5),g+(-.04 if not lv else .34)),r.random()*6,r.uniform(.85,1.2))
            yy+=7.3

def ice():
    def f(q):
        g=q.n('ShaderNodeBsdfGlossy',{0:(.95,.97,1.),'Roughness':.05});d=q.n('ShaderNodeBsdfTranslucent',{0:(.62,.72,.80)});a=q.n('ShaderNodeMixShader',{0:.30,1:q.n('ShaderNodeBsdfTransparent',{0:(.80,.88,.93)}),2:d});q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:q.f('MULTIPLY_ADD',q.n('ShaderNodeFresnel',{0:1.6}),.9,.10),1:a,2:g}))
    return M('细_冰',f)
def _icicles(a,w,n,seed,L=.30):
    r=random.Random(seed);m=ice()
    for i in range(n):
        x=r.uniform(-w/2,w/2);l=L*r.random()**1.8+.03;R_=.004+.030*l;b=r.uniform(-.004,.004);k=7
        a.tube([(x+b*q/k*2,.012*ns(i,seed),-l*q/k) for q in range(k+1)],[R_*(1-(q/k))**.8*(1+.16*math.sin(q*2.6+i))+.0012 for q in range(k+1)],m,7)
def streakm():
    def f(q):
        x,y,z=q.xyz(q.obj());v=q.n('ShaderNodeCombineXYZ',{0:q.f('MULTIPLY',q.xyz(q.pos())[1],17.),1:q.f('MULTIPLY',z,.8),2:0.});al=q.f('MULTIPLY',q.f('MULTIPLY',q.r(q.noise(1.,4,v),.42,.68),q.r(z,-1.1,-.05)),q.r(q.f('ABSOLUTE',q.attr('u')),1.,.7))
        q.set(Base_Color=(.018,.016,.014),Roughness=.45);q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:q.f('MULTIPLY',al,.75),1:q.n('ShaderNodeBsdfTransparent'),2:q.b}))
    return M('细_水渍',f)
def _grille(a):
    """render script"""
    g=pm('细_旧铝',(.23,.225,.21),.5,.6,.25);k=pm('细_孔',(.004,.004,.004),.9)
    for x0,x1,z0,z1 in((-.34,.34,.19,.22),(-.34,.34,-.22,-.19),(-.34,-.31,-.19,.19),(.31,.34,-.19,.19),(-.008,.008,-.19,.19)):a.box(x0,x1,-.035,.02,z0,z1,g,.004)
    a.q([(-.31,-.002,-.19),(.31,-.002,-.19),(.31,-.002,.19),(-.31,-.002,.19)],k)
    for i in range(13):z=-.178+i*.0285;a.q([(-.31,-.030,z),(.31,-.030,z),(.31,-.006,z+.020),(-.31,-.006,z+.020)],g);a.q([(-.31,-.030,z-.002),(-.31,-.030,z),(.31,-.030,z),(.31,-.030,z-.002)][::-1],g)
    cap_fn(a,.66,.045,.035,9,snowm(),15,5,.0,.22,0,-.016)
def brick():
    """render script"""
    m=D.materials.get('墙_酒店浅黄砖')
    if not m or m.get('细砖'):return
    m['细砖']=1;q=Q.of(m);bc=q.b.inputs['Base Color'];old=bc.links[0].from_socket;uv=q.n('ShaderNodeUVMap');p=q.pos()
    br=q.n('ShaderNodeTexBrick',{'Vector':uv,'Color1':(.34,.245,.15),'Color2':(.20,.14,.088),'Mortar':(.13,.12,.105),'Scale':1.,'Mortar Size':.0050,'Mortar Smooth':.25,'Bias':.1,'Brick Width':.203,'Row Height':.0677});fac=br.outputs['Fac']
    v=q.n('ShaderNodeMapping',{0:p,'Scale':(1.,1.,.10)});st=q.r(q.noise(1.6,6,v,.65),.42,.72);fine=q.noise(90,4,p,.7);big=q.r(q.noise(.35,3,p),.3,.7,.6,1.12)
    c=q.mix(q.f('MULTIPLY',st,.6),br.outputs['Color'],(.045,.038,.032));c=q.mix(q.f('MULTIPLY',fine,.35),c,(.06,.05,.04));k=q.n('ShaderNodeCombineColor',{0:big,1:big,2:big});c=q.n('ShaderNodeMix',{0:1.,6:c,7:k},data_type='RGBA',blend_type='MULTIPLY').outputs[2]

    sn=q.f('MULTIPLY',q.f('MULTIPLY',fac,q.r(q.noise(1.1,5,p,.65),.54,.68)),.8);c=q.mix(sn,c,SNOWC);q.i(bc,c)
    h=q.f('ADD',q.f('MULTIPLY',fac,-.006),q.f('ADD',q.f('MULTIPLY',fine,.0018),q.f('MULTIPLY',q.noise(4.93,0,uv),.004)));q.bump(h,1.,1.);q.set(Roughness=q.f('MULTIPLY_ADD',st,-.35,.86))
def facade(y0,y1,z0=0.,z1=97.,side=1,ac=.55,skip=(),icicles=1.):
    """render script"""
    if side>0:brick()
    n=0;d=streakm();P=[]
    for i in range(5):
        o=O.get(f'窗户_{i}')
        if not o:continue
        me=o.data;sc=me.attributes['sc'].data;rz=me.attributes['rz'].data
        for j,v in enumerate(me.vertices):
            c=v.co
            if abs(c.x-side*SW)<.06 and y0<=c.y<=y1 and z0<=c.z<=z1 and all(abs(c.y-a)+abs(c.z-b)>1.5 for a,b in skip):P.append((round(c.y,2),round(c.z,2),c.x,rz[j].value,sc[j].vector[0],i))
    for y,z,x,rz_,w,i in sorted(P):
        n+=1;r=random.Random(int(y*100)*131+int(z*100));t=r.randrange(4);X=Matrix.LocRotScale(V((x,y,z)),Matrix.Rotation(rz_,3,'Z').to_quaternion(),None);wk=round(w*1.10,1)
        put('窗台厚雪',ME(f'窗台厚雪{wk}{t}',lambda a:cap_fn(a,wk,.23,(.10,.14,.17,.12)[t],t*3+1,snowm(),25,8,.012)),(0,.015,0),0,(1,1,r.uniform(.8,1.15)),M=X)
        if r.random()<.62*icicles:put('冰柱',ME(f'冰柱{wk}{t}',lambda a:_icicles(a,wk*.95,(7,11,5,15)[t],t+3,(.22,.34,.16,.28)[t])),(0,-.095,-.066),0,(1 if r.random()<.5 else -1,1,r.uniform(.7,1.2)),M=X)
        def sk(a):a.grid(5,2,lambda i,j:((i/4-.5)*wk,-.004,-.07-1.15*j),d);a.at['u']=[i/2-1 for j in range(2) for i in range(5)]
        put('水渍',ME(f'水渍{wk}',sk),M=X)
        if i<3 and r.random()<ac:
            put('空调格栅',ME('空调格栅',_grille),(0,0,-.52),M=X);put('水渍',ME(f'水渍{wk}',sk),(0,-.002,-.66),0,(.4,1,1),M=X)
            if r.random()<.5*icicles:put('冰柱',ME('冰柱小',lambda a:_icicles(a,.5,6,31,.13)),(0,-.03,-.74),M=X)
    return n

def _shell(o,fn,name,mats=None,off=.0):
    """render script"""
    me=o.data;n=len(me.vertices);co=array('f',[0.])*(3*n);me.vertices.foreach_get('co',co);no=array('f',[0.])*(3*n);me.vertex_normals.foreach_get('vector',no);ok=[mats is None or mats((m.name if m else '').lower()) for m in me.materials];T={};a=A();dt=[];m=dirtym();I={}
    def th(i):
        if i not in T:T[i]=fn(co[3*i],co[3*i+1],co[3*i+2],no[3*i],no[3*i+1],no[3*i+2])
        return T[i]
    for p in me.polygons:
        if ok and not ok[min(p.material_index,len(ok)-1)]:continue
        vs=p.vertices
        if max(th(i)[0] for i in vs)<=0:continue
        F=[]
        for i in vs:
            if i not in I:
                t,k=T[i];t=max(t,-.004);I[i]=len(a.v);a.v.append((co[3*i]+no[3*i]*(t+off),co[3*i+1]+no[3*i+1]*(t+off),co[3*i+2]+no[3*i+2]*(t+off)));dt.append(k)
            F.append(I[i])
        a.face(F,m,True)
    if not a.f:return None
    a.at['dirt']=dt;q=put(name,a.mesh('细_'+name));q.parent=o;q.matrix_parent_inverse=Matrix();q.matrix_basis=Matrix();return q
def _attach(o,par):o.parent=par;o.matrix_parent_inverse=Matrix();return o
def hearse_detail(drops=5000,crust=1.,exhaust=True,frames=None,seed=4,root='灵车_根',skip=()):
    """render script"""
    from mathutils.bvhtree import BVHTree
    import bisect
    rt=O[root] if isinstance(root,str) else root;r=random.Random(seed);bpy.context.view_layer.update();iv=rt.matrix_world.inverted();no=('雪','大灯','晕','水珠','亮','光')+tuple(skip)
    al=[o for o in rt.children_recursive if o.type=='MESH' and len(o.data.polygons) and not o.hide_render and not any(k in o.name for k in no)];isw=lambda o:'WHEEL' in o.name.upper() or '轮' in o.name or 'TIRE' in o.name.upper();X={o.name:iv@o.matrix_world for o in al};wheels=[o for o in al if isw(o)];parts=[o for o in al if not isw(o)]
    if not al:return 0
    bb=lambda L:[[f((X[o.name]@V(c))[i] for o in L for c in o.bound_box) for i in range(3)] for f in(min,max)]
    lo,hi=bb(parts or al);top=hi[2]-lo[2];wc=[]
    for o in wheels:a_,b_=bb([o]);wc.append(((a_[1]+b_[1])/2,(a_[2]+b_[2])/2,(b_[2]-a_[2])/2))
    BAD=('tail','lens','lamp','amber','glass','tint','plate','rubber','interior','leather','velvet','headcloth','灯','玻璃','牌');low=lambda m:m.name.lower() if m else ''

    VV=[];FF=[]
    for o in al:
        b=len(VV);T=X[o.name];VV+=[T@v.co for v in o.data.vertices];FF+=[tuple(b+i for i in p.vertices) for p in o.data.polygons]
    bv=BVHTree.FromPolygons(VV,FF);del VV,FF;outer=lambda p,q:bv.ray_cast(p+q*.012,q,1.2)[0] is None
    if crust:
        for o in parts:
            T=X[o.name];N3=T.to_3x3().inverted().transposed()
            def fn(x,y,z,nx,ny,nz):
                p=T@V((x,y,z));q=(N3@V((nx,ny,nz))).normalized();h=p.z-lo[2]
                if h>top*.72 and q.z<.5:return (-.01,0.)
                n1=ns(p.x*2.3,p.y*2.3,p.z*2.3);n2=ns(p.x*9,p.y*9,p.z*9);n3=ns(p.x*27,p.y*27,p.z*27);lw=ss(.46,.05,h);arch=max([ss(R_*1.75,R_*1.05,math.hypot(p.y-c-R_*.7,p.z-cz)) for c,cz,R_ in wc] or [0.]);rear=ss(hi[1]-.45,hi[1]-.08,p.y);t=-.010;d=max(0.,min(1.,.78-.45*rear+.3*n1))
                if q.z>.55 and h<top*.72:t=(.018+.03*n1+.012*n2)*ss(.55,.85,q.z)*(1 if p.y<lo[1]+.4 or rear>0 else .5);d=.05
                t=max(t,-.013+.018*lw*(1+1.2*n1)+.016*n2*lw+.007*n3*lw,-.013+.020*arch*(1+n1)+.012*n2*arch+.006*n3*arch)
                if rear>0:t=max(t,-.013+rear*(.008*ss(top*.55,.2,h)+.016*max(0,n1+.10)+.012*n2+.007*n3))
                if t>0 and not outer(p,q):t=-.01
                return (t*crust,d)
            _shell(o,fn,'车壳雪_'+o.name,lambda s:not any(k in s for k in BAD),.0008)
        for o in wheels:
            a_,b_=bb([o]);c=X[o.name].inverted()@V([(a_[i]+b_[i])/2 for i in range(3)]);T=X[o.name];sc=T.to_scale().x;R_=(b_[2]-a_[2])/2/sc;s=1 if (a_[0]+b_[0])>0 else -1;N3=T.to_3x3().inverted().transposed()
            def fw(x,y,z,nx,ny,nz):
                q=N3@V((nx,ny,nz));rr=(V((x,y,z))-c).length;k=ns(y*6+3,z*6,x*3)
                if q.x*s<.3*q.length:return (-.01,0.)
                return ((.018*ss(.45,.05,abs(rr/R_-.60))*(k+.22)+.006*ns(y*21,z*21,x*9)-.003)*crust,.45+.4*k)
            _shell(o,fw,'轮毂雪_'+o.name,None,.0005)
    wm=M('细_水珠',lambda q:q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:q.f('MULTIPLY_ADD',q.n('ShaderNodeFresnel',{0:1.45}),1.2,.06),1:q.n('ShaderNodeBsdfTransparent',{0:(.80,.82,.85)}),2:q.n('ShaderNodeBsdfGlossy',{'Roughness':.02})})));tot=[]
    for o in parts:
        ok=[not any(k in low(m) for k in('rubber','interior','leather','velvet','headcloth','plate','牌')) for m in o.data.materials] or [True];ar=0;C=[];F=[]
        for p in o.data.polygons:
            if ok[min(p.material_index,len(ok)-1)]:ar+=p.area;C.append(ar);F.append(p.index)
        if F:tot.append((o,ar,C,F))
    A_=sum(t[1] for t in tot) or 1
    for o,ar,C,F in tot:
        a=A();me=o.data;T=X[o.name];N3=T.to_3x3().inverted().transposed()
        for _ in range(int(drops*2*ar/A_)):
            p=me.polygons[F[min(len(F)-1,bisect.bisect(C,r.random()*ar))]];vs=[me.vertices[i].co for i in p.vertices];u,v=r.random(),r.random();j=r.randrange(1,len(vs)-1);s=.0011+.0030*r.random()**3;el=r.uniform(.5,3) if r.random()<.18 else 0
            if u+v>1:u,v=1-u,1-v
            c=vs[0]+(vs[j]-vs[0])*u+(vs[j+1]-vs[0])*v;n=p.normal;w=T@c
            if w.z-lo[2]<.12 or not outer(w,(N3@n).normalized()):continue
            t=n.cross(V((0,0,1)) if abs(n.z)<.95 else V((1,0,0))).normalized();b=n.cross(t);e_=1+el*(1-abs(n.z))
            a.grid(7,3,lambda i,k:c+t*(s*math.cos(i/7*math.tau)*(1,.80,.35)[k])+b*(s*e_*math.sin(i/7*math.tau)*(1,.80,.35)[k])+n*(s*(0,.42,.62)[k]),wm,True);e=len(a.v);a.face([e-7+i for i in range(7)],wm,True)
        if a.f:_attach(put('水珠_'+o.name,a.mesh('细_水珠_'+o.name)),o).matrix_basis=Matrix()
    if exhaust:
        fr=frames or bpy.context.scene.frame_end;pa=_path(rt);B=[];r=random.Random(seed+9);t=-2.5
        while t<fr/30:
            f=t*30+1;p,h=pa(f);sp=(pa(f+1)[0]-pa(f-1)[0])*15;R_=Matrix.Rotation(h,3,'Z');q=R_@V(((lo[0]+hi[0])/2+(hi[0]-lo[0])*.27,hi[1]+.06,lo[2]+.10));b=R_@V((r.uniform(-.1,.1),1,0));v=sp*.72+b*r.uniform(.5,.9);k=min(1,sp.length/6);B.append((t,r.uniform(1.5,2.4)*(1-.35*k),p+q,v,r.uniform(.03,.05),r.uniform(.30,.55)*(1-.25*k),r.random(),r.uniform(.10,.22)));t+=.085
        _puffs('排气白气',B,.20,.10)
    return len(al)
def _path(rt):
    """render script"""
    ad=rt.animation_data;ac=ad.action if ad else None;C={}
    if ac:
        for fc in (list(ac.fcurves) if len(getattr(ac,'fcurves',[])) else [fc for l in ac.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]):C[fc.data_path,fc.array_index]=fc
    l0=rt.location.copy();h0=rt.rotation_euler.z;g=lambda k,f,d:C[k].evaluate(f) if k in C else d
    return lambda f:(V([g(('location',i),f,l0[i]) for i in range(3)]),g(('rotation_euler',2),f,h0))

def _gn(name):
    g=D.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');n=g.nodes;L=g.links.new
    def N(t,I={},**k):
        x=n.new(t)
        for a,v in k.items():setattr(x,a,v)
        for i,v in I.items():
            s=x.inputs[i]
            if hasattr(v,'outputs'):v=v.outputs[0]
            if isinstance(v,bpy.types.NodeSocket):L(v,s)
            else:s.default_value=v
        return x
    at=lambda k,ty='FLOAT':next(s for s in N('GeometryNodeInputNamedAttribute',{'Name':k},data_type=ty).outputs if s.enabled)
    f=lambda op,a,b=0.,c=0.:N('ShaderNodeMath',{0:a,1:b,2:c} if op=='MULTIPLY_ADD' else {0:a,1:b},operation=op).outputs[0]
    v=lambda op,a,b=None:N('ShaderNodeVectorMath',{0:a} if b is None else ({0:a,3:b} if op=='SCALE' else {0:a,1:b}),operation=op).outputs[0]
    def store(geo,k,val):return N('GeometryNodeStoreNamedAttribute',{'Geometry':geo,'Name':k,'Value':val},data_type='FLOAT',domain='INSTANCE').outputs[0]
    return g,N,at,f,v,store
def _camloc(N):
    return N('GeometryNodeObjectInfo',{0:N('GeometryNodeInputActiveCamera').outputs[0]},transform_space='RELATIVE').outputs['Location']
def puffm(dens,amb):
    def f(q):
        uv=q.n('ShaderNodeTexCoord').outputs['UV'];c=q.n('ShaderNodeVectorMath',{0:uv,1:(.5,.5,0)},operation='SUBTRACT').outputs[0];d=q.n('ShaderNodeVectorMath',{0:c},operation='LENGTH').outputs['Value'];u=q.attr('u','INSTANCER');s=q.attr('sd','INSTANCER');x,y,z=q.xyz(uv)
        n=q.noise(1.,4,q.n('ShaderNodeCombineXYZ',{0:q.f('MULTIPLY_ADD',x,2.2,q.f('MULTIPLY',s,37.)),1:q.f('MULTIPLY_ADD',y,2.2,q.f('MULTIPLY',s,91.)),2:q.f('MULTIPLY',u,1.3)}),.58)
        al=q.f('MULTIPLY',q.r(q.f('ADD',d,q.f('MULTIPLY_ADD',n,-.55,.275)),.46,.05),q.r(n,.30,.68));al=q.f('MULTIPLY',q.f('MULTIPLY',al,q.f('MULTIPLY',q.r(u,0.,.10),q.r(u,1.,.25))),q.f('MULTIPLY',q.attr('op','INSTANCER'),dens/.35))
        tl=q.n('ShaderNodeBsdfTranslucent',{0:(.85,.87,.9)});df=q.n('ShaderNodeBsdfDiffuse',{0:(.85,.87,.9)});sh=q.n('ShaderNodeMixShader',{0:.5,1:df,2:tl});q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:q.f('MINIMUM',al,.9),1:q.n('ShaderNodeBsdfTransparent'),2:sh}))
    return M('细_雾团%02d'%int(dens*100),f)
def _puffs(name,B,dens=.35,rise=.3,wind=(.22,-.12,0.),drag=.7):
    """render script"""
    me=D.meshes.new('细_'+name);me.from_pydata([tuple(b[2]) for b in B],[],[])
    for k,i in(('t0',0),('life',1),('r0',4),('r1',5),('sd',6),('op',7)):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',[float(b[i]) for b in B])
    me.attributes.new('vel','FLOAT_VECTOR','POINT').data.foreach_set('vector',[x for b in B for x in b[3]])
    card=ME('雾片%02d'%int(dens*100),lambda a:a.q([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],puffm(dens,0)))
    if not card.uv_layers:card.uv_layers.new(name='UVMap').data.foreach_set('uv',[0,0,1,0,1,1,0,1])
    co=O.get('细_原件_'+card.name) or O.new('细_原件_'+card.name,card);g,N,at,f,v,store=_gn('细_'+name);age=f('SUBTRACT',N('GeometryNodeInputSceneTime').outputs['Seconds'],f('ADD',at('t0'),1/30));u=f('DIVIDE',age,at('life'));al=f('MULTIPLY',f('GREATER_THAN',u,0.),f('LESS_THAN',u,1.));uc=N('ShaderNodeClamp',{0:u}).outputs[0]
    k=f('MULTIPLY',f('SUBTRACT',1.,f('EXPONENT',f('DIVIDE',age,-drag))),drag);sw=N('ShaderNodeCombineXYZ',{0:f('MULTIPLY',f('SINE',f('MULTIPLY_ADD',age,2.1,f('MULTIPLY',at('sd'),40.))),f('MULTIPLY',uc,.10)),1:f('MULTIPLY',f('SINE',f('MULTIPLY_ADD',age,1.7,f('MULTIPLY',at('sd'),70.))),f('MULTIPLY',uc,.10)),2:f('MULTIPLY',f('POWER',uc,1.3),rise*2.)})
    p=v('ADD',v('ADD',N('GeometryNodeInputPosition'),v('SCALE',at('vel','FLOAT_VECTOR'),k)),v('ADD',v('SCALE',wind,age),sw.outputs[0]));sc=f('MULTIPLY',al,f('ADD',at('r0'),f('MULTIPLY',f('SUBTRACT',at('r1'),at('r0')),f('POWER',uc,.6))))
    gi=N('NodeGroupInput');sp=N('GeometryNodeSetPosition',{0:gi,'Position':p});rot=N('FunctionNodeAlignRotationToVector',{'Vector':v('SUBTRACT',_camloc(N),N('GeometryNodeInputPosition'))},axis='Z').outputs[0]
    ip=N('GeometryNodeInstanceOnPoints',{'Points':sp,'Instance':N('GeometryNodeObjectInfo',{0:co}).outputs['Geometry'],'Rotation':rot,'Scale':sc}).outputs[0];geo=store(ip,'u',uc);N('NodeGroupOutput',{0:geo})
    o=put(name,me);o.modifiers.new('GN','NODES').node_group=g;o.visible_shadow=False;o.visible_glossy=False;return o

def _flake(a,i):
    """render script"""
    m=M('细_雪片',lambda q:q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:.5,1:q.n('ShaderNodeBsdfDiffuse',{0:(.9,.92,.95)}),2:q.n('ShaderNodeBsdfTranslucent',{0:(.9,.92,.95)})})));r=random.Random(i+50)
    for _ in range((3,5,7)[i]):
        X=Matrix.Translation(V((r.gauss(0,.30),r.gauss(0,.30),r.gauss(0,.24))))@Matrix.LocRotScale(None,V((r.random()-.5,r.random()-.5,r.random()-.5)).to_track_quat('Z','Y'),V((1,1,1))*r.uniform(.40,.72))
        for k in range(6):
            t=k*math.tau/6;c,s_=math.cos(t),math.sin(t);q=lambda x,y:X@V((x*c-y*s_,x*s_+y*c,0));a.q([q(0,-.11),q(.55,-.10),q(1,0),q(.55,.10),q(0,.11)],m)
            for sg in(-1,1):a.q([q(.42,0),q(.72,sg*.34),q(.60,sg*.06)],m)
def near_snow(box=((-4.,-1.,-3.),(4.,9.,4.)),n=2500,follow=None,r=(.0025,.0075),big=.06,seed=61,fall=1.25,wind=(.65,-.45),turn=1.6,near=.35):
    """render script"""
    lo,hi=V(box[0]),V(box[1]);sz=hi-lo;rd=random.Random(seed);o=None
    for i in range(3):
        N_=n//3;me=D.meshes.new('细_近雪');me.from_pydata([tuple(lo+V((sz.x*rd.random(),sz.y*rd.random(),sz.z*rd.random()))) for _ in range(N_)],[],[]);A_=lambda k,ty,v:me.attributes.new(k,ty,'POINT').data.foreach_set('value' if ty=='FLOAT' else 'vector',v)
        rad=[(r[0]+(r[1]-r[0])*rd.random()**2.4)*(2 if rd.random()<big else 1) for _ in range(N_)];A_('r','FLOAT',rad)
        A_('vel','FLOAT_VECTOR',[c for q in rad for c in(wind[0]*rd.uniform(.5,1.5),wind[1]*rd.uniform(.4,1.6),-fall*rd.uniform(.75,1.15)*(1.12 if q>r[1]*.8 else 1))]);A_('ph','FLOAT_VECTOR',[rd.random()*6.28 for _ in range(3*N_)]);A_('sp','FLOAT_VECTOR',[rd.gauss(0,turn) for _ in range(3*N_)])
        pr=ME(f'雪片{i}',lambda a:_flake(a,i));co=O.get('细_原件_'+pr.name) or O.new('细_原件_'+pr.name,pr);g,N,at,f,v,store=_gn('细_近雪');T=N('GeometryNodeInputSceneTime').outputs['Seconds'];ph=at('ph','FLOAT_VECTOR')
        p=v('ADD',N('GeometryNodeInputPosition'),v('SCALE',at('vel','FLOAT_VECTOR'),T));p=v('ADD',p,v('MULTIPLY',v('SINE',v('ADD',v('MULTIPLY',N('ShaderNodeCombineXYZ',{0:T,1:T,2:T}),(2.3,1.9,1.2)),ph)),(.07,.07,.03)))
        c=N('GeometryNodeObjectInfo',{0:follow},transform_space='RELATIVE').outputs['Location'] if follow else None
        rel=v('SUBTRACT',v('SUBTRACT',p,c) if c else p,tuple(lo));w=N('ShaderNodeVectorMath',{0:rel,1:tuple(sz),2:(0,0,0)},operation='WRAP').outputs[0]
        e=v('SUBTRACT',(.5,.5,.5),v('ABSOLUTE',v('SUBTRACT',v('DIVIDE',w,tuple(sz)),(.5,.5,.5))));e=N('ShaderNodeSeparateXYZ',{0:e}).outputs;ed=f('MINIMUM',f('MULTIPLY',f('MINIMUM',e[0],f('MINIMUM',e[1],e[2])),14.),1.)
        q=v('ADD',w,tuple(lo));q=v('ADD',q,c) if c else q;dist=N('ShaderNodeVectorMath',{0:q,1:_camloc(N)},operation='DISTANCE').outputs['Value'];nr=N('ShaderNodeMapRange',{0:dist,1:near*.5,2:near}).outputs[0]
        sp=N('GeometryNodeSetPosition',{0:N('NodeGroupInput'),'Position':q});rot=N('FunctionNodeEulerToRotation',{0:v('ADD',ph,v('SCALE',at('sp','FLOAT_VECTOR'),T))})
        ip=N('GeometryNodeInstanceOnPoints',{'Points':sp,'Instance':N('GeometryNodeObjectInfo',{0:co}).outputs['Geometry'],'Rotation':rot,'Scale':f('MULTIPLY',at('r'),f('MULTIPLY',ed,nr))}).outputs[0];N('NodeGroupOutput',{0:ip})
        o=put(f'近雪_{i}',me);o.modifiers.new('GN','NODES').node_group=g;o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    return o
def steam(x,y,z=None,size=1.,rate=6.,dens=.45,frames=None,cover=True,seed=1,wind=(.35,-.25,0.)):
    """render script"""
    fr=frames or bpy.context.scene.frame_end;z=ground_z(x,y) if z is None else z;r=random.Random(seed*977+int(x*10)+int(y*10));B=[];t=-4.5
    while t<fr/30:
        g=.65+.35*ns(t*.35,seed);a=r.random()*math.tau;B.append((t,r.uniform(2.6,4.2),(x+.22*math.cos(a),y+.22*math.sin(a),z+.05),(r.gauss(0,.12),r.gauss(0,.12),r.uniform(.9,1.6)*size*g),.10*size,r.uniform(.55,.95)*size,r.random(),r.uniform(.22,.40)*g));t+=1/rate*r.uniform(.7,1.3)
    _puffs('蒸汽',B,dens,.55*size,wind,1.1)
    if cover:
        def f(a):
            i=pm('细_铸铁',(.035,.032,.030),.38,.7);a.tube([(0,0,-.03),(0,0,.012)],.33,i,40);a.grid(41,2,lambda i_,j:((.36+.05*j)*math.cos(i_/40*math.tau),(.36+.05*j)*math.sin(i_/40*math.tau),.010),i)
            for u in range(-4,5):
                for w in range(-4,5):
                    if math.hypot(u,w)<4.3:a.box(u*.066-.022,u*.066+.022,w*.066-.022,w*.066+.022,.012,.019,i,.003)
            for k in range(6):t_=k*math.tau/6;a.ball((.27*math.cos(t_),.27*math.sin(t_),.012),(.016,.016,.004),pm('细_孔',(.004,.004,.004),.9),8,3)
        put('井盖',ME('井盖',f),(x,y,z+.02),seed*.7)
        a=A();u=[]
        for j in range(12):
            for i in range(41):t_=i/40*math.tau;R_=.30+.75*j/11;xx,yy=x+R_*math.cos(t_),y+R_*math.sin(t_);a.v.append((xx,yy,ground_z(xx,yy)+.014-.03*(j==0)));u.append(1-j/11)
        for j in range(11):
            for i in range(40):a.face((j*41+i,j*41+41+i,j*41+42+i,j*41+i+1),_slushm(),True)
        a.at['k']=u;a.at['w']=[0.]*len(u);put('井盖湿圈',a.mesh('细_湿圈')).visible_shadow=False
def snow_dust(frames=None,obj='灵车_根',amount=1.,seed=3,wheels=((-.83,2.84),(.83,2.84)),mist=True):
    """render script"""
    fr=frames or bpy.context.scene.frame_end;rt=O[obj] if isinstance(obj,str) else obj;pa=_path(rt);r=random.Random(seed);G=[];Bm=[]
    for f in range(-24,fr+2):
        p,h=pa(f);s=(pa(f+1)[0]-pa(f-1)[0])*15;v=s.length;k=ss(1.,9.,v)*amount;R_=Matrix.Rotation(h,3,'Z');zz=.12
        if f<1 and v<.1:s=(pa(3)[0]-pa(1)[0])*15;v=s.length;k=ss(1.,9.,v)*amount;p=pa(1)[0]+s*((f-1)/30)
        for wx,wy in wheels:
            for _ in range(int(k*14+r.random())):
                q=p+R_@V((wx+r.gauss(0,.07),wy+.22,0));q.z=ground_z(q.x,q.y)+zz*r.random();b=R_@V((r.gauss(0,.16),1.,0));G.append(((f-1+r.random())/30,r.uniform(.35,.9),q,s*r.uniform(.25,.6)+b*r.uniform(0,.12)*v+V((0,0,r.uniform(.5,2.1)*min(1,v/9))),r.uniform(.002,.007)*(2 if r.random()<.06 else 1)))
            if mist and f%2==0 and r.random()<k:q=p+R_@V((wx,wy+.3,0));q.z=ground_z(q.x,q.y)+.10;Bm.append(((f-1)/30,r.uniform(.8,1.7),q,s*r.uniform(.35,.6)+V((r.gauss(0,.2),0,r.uniform(.15,.6))),.10,r.uniform(.45,.9),r.random(),r.uniform(.10,.24)))
    if mist and Bm:_puffs('雪雾',Bm,.40,.10)
    if not G:return
    me=D.meshes.new('细_雪粉');me.from_pydata([tuple(g[2]) for g in G],[],[])
    for k,i in(('t0',0),('life',1),('r',4)):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',[g[i] for g in G])
    me.attributes.new('vel','FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for q in G for c in q[3]])
    g,N,at,f,v,store=_gn('细_雪粉');age=f('SUBTRACT',N('GeometryNodeInputSceneTime').outputs['Seconds'],f('ADD',at('t0'),1/30));u=f('DIVIDE',age,at('life'));al=f('MULTIPLY',f('GREATER_THAN',u,0.),N('ShaderNodeMapRange',{0:u,1:.55,2:1.,3:1.,4:0.}).outputs[0]);tau=.45
    p=v('ADD',N('GeometryNodeInputPosition'),v('ADD',v('SCALE',at('vel','FLOAT_VECTOR'),f('MULTIPLY',f('SUBTRACT',1.,f('EXPONENT',f('DIVIDE',age,-tau))),tau)),N('ShaderNodeCombineXYZ',{0:f('MULTIPLY',age,.4),1:f('MULTIPLY',age,-.25),2:f('MULTIPLY',f('MULTIPLY',age,age),-1.3)})))
    pr=ME('雪粒',lambda a:a.ball((0,0,0),1.,M('细_雪片',lambda q:None),5,3));co=O.get('细_原件_雪粒') or O.new('细_原件_雪粒',pr);sp=N('GeometryNodeSetPosition',{0:N('NodeGroupInput'),'Position':p})
    N('NodeGroupOutput',{0:N('GeometryNodeInstanceOnPoints',{'Points':sp,'Instance':N('GeometryNodeObjectInfo',{0:co}).outputs['Geometry'],'Scale':f('MULTIPLY',al,at('r'))}).outputs[0]});o=put('雪粉',me);o.modifiers.new('GN','NODES').node_group=g;o.visible_shadow=False;return o

def _slushm():
    """render script"""
    def f(q):
        p=q.pos();a=q.noise(1.7,6,p,.68);b=q.noise(17,5,p,.7);k=q.attr('k');w=q.attr('w');wr=q.f('MULTIPLY',q.r(w,.35,.65),q.r(q.f('ADD',b,q.f('MULTIPLY',a,.4)),.78,.55))
        al=q.r(q.f('ADD',k,q.f('MULTIPLY_ADD',a,1.5,-.75)),.42,.72);c=q.mix(b,(.022,.021,.020),(.075,.072,.068));c=q.mix(q.r(q.f('ADD',b,q.f('MULTIPLY',a,.5)),.80,.98),c,(.42,.43,.46));c=q.mix(q.f('MULTIPLY',wr,.85),c,(.56,.54,.47));q.set(Base_Color=c,Roughness=q.r(b,.35,.65,.10,.45));q.bump(q.f('ADD',q.f('MULTIPLY',b,.006),q.f('MULTIPLY',wr,.003)))
        q.i(q.o.inputs[0],q.n('ShaderNodeMixShader',{0:q.f('MULTIPLY',al,.88),1:q.n('ShaderNodeBsdfTransparent'),2:q.b}))
    return M('细_湿泥',f)
def wet(amount=1.,sparkle=1.):
    """render script"""
    m=D.materials['街上的雪']
    if m.get('湿'):return
    m['湿']=1;q=Q.of(m);p=q.pos();x,y,z=q.xyz(p);ax=q.f('ABSOLUTE',x);road=q.r(ax,7.6,6.6);v=q.n('ShaderNodeMapping',{0:p,'Scale':(1.3,.16,1.)});a=q.noise(.9,6,v,.62);b=q.noise(6.,5,p,.65);k=q.f('MULTIPLY',q.f('MULTIPLY',road,q.r(q.f('ADD',a,q.f('MULTIPLY_ADD',b,.3,-.15)),.50,.66)),amount)
    bc=q.b.inputs['Base Color'];old=bc.links[0].from_socket;q.i(bc,q.mix(q.f('MULTIPLY',k,.62),old,q.mix(b,(.16,.16,.165),(.40,.41,.44))))
    ro=q.b.inputs['Roughness'];o=ro.links[0].from_socket if ro.links else ro.default_value;q.i(ro,q.f('MAXIMUM',q.f('SUBTRACT',o,q.f('MULTIPLY',k,.42)),.14));
    if sparkle:glint(q,p,sparkle)
def stop_line(y=-10.2,cross_w=3.,side_y=None,strength=1.):
    """render script"""
    a=A();K=[];W=[];x0,x1=-7.6,7.6;ya,yb=y-1.2,y+1.0+cross_w+.7;nx=int((x1-x0)/.06);ny=int((yb-ya)/.06)
    for j in range(ny+1):
        yy=ya+(yb-ya)*j/ny
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx;e=min(ss(0,.9,yy-ya),ss(0,.7,yb-yy),ss(0,1.2,7.6-abs(x)));l=abs(yy-y)<.16 and abs(x)<6.9;c=y+1.0<yy<y+1.0+cross_w and abs(x)<7. and (x+7.)%1.2<.55
            a.v.append((x,yy,ground_z(x,yy)+.012));lane=.10*math.cos(x*2.1);K.append(e*(.40+lane+(.10 if l or c else 0))*strength);W.append(1. if l or c else 0.)
    m=_slushm()
    for j in range(ny):
        for i in range(nx):b=j*(nx+1)+i;a.face((b,b+1,b+nx+2,b+nx+1),m,True)
    a.at['k']=K;a.at['w']=W;o=put('停止线',a.mesh('细_停止线'));o.visible_shadow=False;return o

def _tex(name,kind):
    """render script"""
    f=f'{R}/assets/tex/{name}/{kind}.jpg'
    if not os.path.exists(f):return None
    im=D.images.load(f,check_existing=True);im.colorspace_settings.name='sRGB' if kind=='color' else 'Non-Color';return im
def _sm(a,b,x):
    import numpy as np;t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def _vn(x,y,seed,oct=1,gain=.5):
    """render script"""
    import numpy as np
    r=np.random.default_rng(seed).random((256,256),dtype=np.float32);o=0;am=1;tt=0
    for k in range(oct):
        u=x*2**k+k*17.3;v=y*2**k+k*9.1;i=np.floor(u).astype(np.int64);j=np.floor(v).astype(np.int64);f=u-i;g=v-j;f=f*f*(3-2*f);g=g*g*(3-2*g);q=lambda a,b:r[a&255,b&255]
        o=o+am*((q(i,j)*(1-f)+q(i+1,j)*f)*(1-g)+(q(i,j+1)*(1-f)+q(i+1,j+1)*f)*g);tt+=am;am*=gain
    return o/tt
def _streetmat():
    def f(q):
        p=q.pos();x,y,z=q.xyz(p);w=q.attr('worn');d=q.attr('dirt');pr=q.attr('press')
        a=q.noise(2.3,6,p,.62);b=q.noise(16,5,p,.68);c=q.noise(75,3,p,.7);far=q.n('ShaderNodeCameraData').outputs['View Distance']
        def tx(name,kind,sc,rot=0.):
            im=_tex(name,kind)
            return q.n('ShaderNodeTexImage',{0:q.n('ShaderNodeMapping',{0:p,'Rotation':(0,0,rot),'Scale':(1/sc,)*3})},image=im,projection='BOX',projection_blend=.35).outputs[0] if im else None
        mul=lambda t,k,alt:q.n('ShaderNodeMix',{0:1.,6:t,7:k},data_type='RGBA',blend_type='MULTIPLY').outputs[2] if t is not None else alt

        cy=q.n('ShaderNodeValue',name='TRACK_Y').outputs[0];cx=q.n('ShaderNodeValue',name='TRACK_X').outputs[0];wob=q.f('MULTIPLY',q.f('SINE',q.f('MULTIPLY',y,.045)),.05)
        dr=q.f('ABSOLUTE',q.f('SUBTRACT',q.f('ABSOLUTE',q.f('SUBTRACT',q.f('SUBTRACT',x,cx),wob)),.83));e=q.f('ADD',dr,q.f('MULTIPLY_ADD',q.noise(5,6,p,.7),.12,-.06));rut=q.f('MULTIPLY',q.r(e,.15,.09),q.f('LESS_THAN',y,cy))
        tread=q.f('MULTIPLY',q.f('SINE',q.f('MULTIPLY_ADD',y,95.,q.f('MULTIPLY',dr,60.))),rut)

        clean=mul(tx('Snow006','color',1.3,.4),(.88,.90,.94),q.mix(a,(.60,.63,.69),(.80,.82,.86)));gray=mul(tx('snow_02','color',2.1,1.1),(.62,.62,.64),q.mix(b,(.20,.20,.205),(.47,.48,.50)));gray=q.mix(q.f('MULTIPLY',b,.5),gray,(.15,.148,.145));mud=q.n('ShaderNodeRGBToBW',{0:mul(tx('snow_03','color',1.9,.7),(.55,.55,.55),q.mix(b,(.06,.06,.06),(.22,.22,.22)))}).outputs[0];mud=q.mix(mud,(.035,.034,.034),(.50,.51,.53))
        sn=q.mix(q.r(q.f('ADD',pr,q.f('MULTIPLY_ADD',b,.5,-.25)),.25,.85),clean,gray);sn=q.mix(q.r(q.f('ADD',d,q.f('MULTIPLY_ADD',b,.9,-.45)),.30,.95),sn,mud)
        asp=mul(tx('worn_asphalt','color',2.4,.2),(.30,.29,.29),q.mix(c,(.010,.010,.011),(.036,.034,.033)))
        ice=q.r(q.f('ADD',b,q.f('MULTIPLY',a,.35)),.66,.80);asp=q.mix(q.f('MULTIPLY',ice,.8),asp,q.mix(c,(.17,.18,.19),(.42,.44,.47)))
        k=q.r(q.f('ADD',q.f('MAXIMUM',w,q.f('MULTIPLY',rut,.62)),q.f('ADD',q.f('MULTIPLY_ADD',b,.7,-.35),q.f('MULTIPLY_ADD',a,.4,-.2))),.44,.60);base=q.mix(k,sn,asp)
        rs=q.f('SUBTRACT',.72,q.f('MULTIPLY',pr,.22));ra=q.f('MULTIPLY_ADD',q.r(a,.40,.62),-.30,.42);ra=q.f('MULTIPLY_ADD',ice,.12,ra);ro=q.n('ShaderNodeMix',{0:k,2:rs,3:ra},data_type='FLOAT').outputs[0]
        q.set(Base_Color=base,Roughness=q.f('MAXIMUM',ro,.09),Subsurface_Weight=q.f('MULTIPLY',q.f('SUBTRACT',1.,k),.35),Subsurface_Scale=.018);q.b.inputs['Subsurface Radius'].default_value=(.6,.8,1.)
        h=q.f('ADD',q.f('ADD',q.f('MULTIPLY',b,.016),q.f('MULTIPLY',c,.0035)),q.f('ADD',q.f('MULTIPLY',rut,-.03),q.f('MULTIPLY',tread,.004)));h=q.f('ADD',h,q.f('MULTIPLY',k,-.012))
        d1=tx('snow_02','disp',2.1,1.1);d2=tx('Snow006','disp',1.3,.4)
        if d1 is not None and d2 is not None:h=q.f('ADD',h,q.f('MULTIPLY',q.f('SUBTRACT',1.,k),q.f('ADD',q.f('MULTIPLY',d1,q.f('MULTIPLY_ADD',pr,.045,.012)),q.f('MULTIPLY',d2,.010))))
        bp=q.n('ShaderNodeBump',{'Height':h,'Distance':1.,'Strength':.9})
        n1=tx('Snow006','normal',1.3,.4);n2=tx('snow_02','normal',2.1,1.1);n3=tx('worn_asphalt','normal',2.4,.2)
        if n1 is not None and n2 is not None and n3 is not None:q.i(bp.inputs['Normal'],q.n('ShaderNodeNormalMap',{'Color':q.mix(k,q.mix(q.r(pr,.2,.7),n1,n2),n3),'Strength':1.}))
        q.i(q.b.inputs['Normal'],bp)
        glint(q,p,q.f('SUBTRACT',1.,k))
        for v,pth,ex in((cy,'location.y','v-2.84'),(cx,'location.x','v')):
            dv=v.driver_add('default_value').driver;t=dv.variables.new();t.name='v';t.targets[0].id=O['灵车_根'];t.targets[0].data_path=pth;dv.expression=ex
    return M('细_真雪街',f)
LANES=((-1.75,1.),(-1.92,.8),(-1.60,.55),(1.62,.85),(1.80,.6),(-.4,.32))
def _clod(x,y,seed):
    """render script"""
    import numpy as np
    r=np.random.default_rng(seed).random((3,64,64),dtype=np.float32);i=np.floor(x).astype(np.int64);j=np.floor(y).astype(np.int64);best=np.full(x.shape,9.,np.float32);hh=np.zeros(x.shape,np.float32)
    for a in(-1,0,1):
        for b in(-1,0,1):
            u=(i+a)&63;v=(j+b)&63;d=np.sqrt((x-i-a-r[0,u,v])**2+(y-j-b-r[1,u,v])**2);m=d<best;best=np.where(m,d,best);hh=np.where(m,r[2,u,v],hh)
    return np.sqrt(np.clip(1-best/.95,0,1))*(.45+.75*hh)
def _crumbs(xs,ys,H,pr,dirt,seed,per=48):
    """render script"""
    import numpy as np
    rg=np.random.default_rng(seed+70);n=int((ys[-1]-ys[0])*per);c=np.cumsum((pr**2).ravel().astype(np.float64))
    if c[-1]<=0:return
    k=np.searchsorted(c,rg.random(n)*c[-1]);j,i=np.unravel_index(np.clip(k,0,H.size-1),H.shape);B=[]
    for q in range(5):
        a=A();a.ball((0,0,0),1.,_streetmat(),7,5);co=np.array([[x*(1+.55*ns(x*1.4+q*5,y*1.4,z*1.4)+.2*ns(x*4,y*4+q,z*4)),y*(.75+.5*ns(y*1.3,z*1.3,x+q*3)),z*(.62+.3*ns(z*2,x*2,q))] for x,y,z in a.v],np.float32);B.append((co,np.array(a.f,np.int32)))
    s=.008+.022*rg.random(n)**2.2;s=np.where(rg.random(n)<.035,s*2.3,s);s=s*np.where(np.abs(xs[i])>7.2,2.1,1.);t=rg.random(n)*math.tau;nv=len(B[0][0]);w=rg.integers(0,5,n);P=np.stack([b[0] for b in B])[w]*s[:,None,None];C_,S_=np.cos(t)[:,None],np.sin(t)[:,None];X=P[...,0]*C_-P[...,1]*S_+(xs[i]+rg.uniform(-.03,.03,n))[:,None];Y=P[...,0]*S_+P[...,1]*C_+(ys[j]+rg.uniform(-.05,.05,n))[:,None];Z=P[...,2]+(H[j,i]+s*.18)[:,None]
    co=np.stack([X,Y,Z],-1).reshape(-1,3).astype(np.float32);F=(B[0][1][None]+(np.arange(n)*nv)[:,None,None]).reshape(-1,4).astype(np.int32);me=D.meshes.new('细_碎雪块');me.vertices.add(len(co));me.vertices.foreach_set('co',co.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.update(calc_edges=True)
    for a_,v in(('worn',np.zeros(n)),('dirt',np.clip(dirt[j,i]*.8+rg.uniform(-.25,.25,n),0,1)),('press',rg.uniform(.2,.95,n))):me.attributes.new(a_,'FLOAT','POINT').data.foreach_set('value',np.repeat(v,nv).astype(np.float32))
    me.materials.append(_streetmat());put('碎雪块',me)
def _realground(y0,y1,top,lanes,prints,banks,seed):
    import numpy as np
    ground_z(0,0);L=y1-y0;dx=.09 if top else .045;dy=max(dx,L*(24.4/dx)/620000);xs=np.arange(-12.25,12.26,dx,dtype=np.float32);ys=np.arange(y0,y1+dy/2,dy,dtype=np.float32);X,Y=np.meshgrid(xs,ys);H=np.full_like(X,.25)
    for a,nx,ny,gx,ddx,gy,ddy in _G:
        g=np.array(a,np.float32).reshape(ny,nx,3)[...,2];u=(X-gx)/ddx;v=(Y-gy)/ddy;ok=(u>=0)&(v>=0)&(u<nx-1)&(v<ny-1);i=np.clip(u.astype(int),0,nx-2);j=np.clip(v.astype(int),0,ny-2);u=u-i;v=v-j;z=(g[j,i]*(1-u)+g[j,i+1]*u)*(1-v)+(g[j+1,i]*(1-u)+g[j+1,i+1]*u)*v;H=np.where(ok,z,H)
    ax=np.abs(X);k=np.round(Y/PITCH);cr=np.where((k==-4)|(k==3),9.,5.);road=np.maximum(RW-ax,cr-np.abs(Y-k*PITCH));rd=_sm(-.1,.35,road);n1=_vn(X*.9,Y*.9,seed,3);n2=_vn(X*3.1,Y*3.1,seed+1,3);n3=_vn(X*9,Y*9,seed+2,2)
    H+=(.05*(n1-.5)+.034*(n2-.5))+.024*(n3-.5);n4=_vn(X*17,Y*17,seed+4,2);H+=.016*(n4-.5)*_sm(.35,.7,n1);worn=np.zeros_like(X);press=rd*(.22+.55*_sm(.30,.62,_vn(X*.5,Y*.09,seed+3,3)));dirt=np.zeros_like(X)

    dep=np.zeros_like(X);crumb=np.zeros_like(X);H+=.016*(_vn(X*2.1+.5*n1,Y*8.5+3*n1,seed+8,2)-.5)*(1-.8*press)
    for q,(cx,st) in enumerate(lanes):
        w=.55*(_vn(Y*.045+q*7,Y*0+q,seed+10+q,2)-.5)+.08*(_vn(Y*.4,Y*0+q,seed+20+q)-.5);e=np.abs(np.abs(X-cx-w)-.80)+.09*(n2-.5)+.05*(n3-.5);inn=_sm(.17,.07,e);lip=np.exp(-((e-.23)/.065)**2);pat=np.clip(-.15+2.1*_vn(Y*.11+q*3,np.sign(X-cx)*2+q,seed+30+q,3),.12,1.1)
        dep=np.maximum(dep,inn*st*pat);H+=lip*st*(.004+.085*np.maximum(0,n3-.42)+.07*np.maximum(0,n4-.48))*(.25+1.3*n1)*(1-_sm(.3,.8,dep));crumb=np.maximum(crumb,np.exp(-((e-.24)/.12)**2)*st*(1-_sm(.3,.8,dep)));press=np.maximum(press,np.exp(-(e/.42)**2)*.8*st)
    H-=.038*_sm(0,.9,dep);sc_=_vn(X*8,Y*.21,seed+7,3);H+=.030*(sc_-.5)*rd*(1-_sm(.2,.7,dep));press=np.maximum(press,rd*.9*_sm(.52,.74,sc_));worn=np.maximum(worn,.92*dep*rd)

    for kk in sorted(set(k[:,0].tolist())):
        for c in(-1.6,1.5):
            if y0-3<kk*PITCH+c<y1+3:w=.3*(_vn(X*.08+kk,X*0+c,seed+50,2)-.5);e=np.abs(np.abs(Y-kk*PITCH-c-w)-.78)+.10*(n2-.5);inn=_sm(.17,.06,e)*(.5+.5*n1);H-=.05*inn*(1-_sm(.2,.8,dep));worn=np.maximum(worn,.70*inn);press=np.maximum(press,.7*np.exp(-(e/.35)**2))

    if banks:
        gap=_sm(1.4,4.2,np.abs(Y-k*PITCH)-cr);cl=_vn(X*2.1,Y*2.1,seed+60,3);bh=(.22+.26*_vn(Y*.21,np.sign(X)*3+9,seed+61,2))*gap;pr_=_sm(7.35,8.25,ax)*_sm(9.15,8.65,ax);wo=.62*_clod(X*2.6,Y*2.6,seed+63)+.38*_clod(X*6.3+3,Y*6.3,seed+64);H+=bh*pr_*(.45+.70*cl)+gap*pr_*(.17*(wo-.45)+.03*(n4-.5));dirt=np.maximum(dirt,gap*_sm(6.6,7.5,ax)*_sm(8.8,7.9,ax)*(.10+.95*_sm(.40,.72,_vn(X*1.3,Y*1.3,seed+65,3))*(1.1-.6*wo)))
        press=np.where(ax>7.3,press*.4,press);crumb=np.maximum(crumb,.62*gap*pr_);crumb=np.maximum(crumb,.9*gap*np.maximum(np.exp(-((ax-7.3)/.35)**2),np.exp(-((ax-9.1)/.3)**2)))
    dirt=np.maximum(dirt,.62*np.exp(-((dep-.42)/.22)**2)*rd)
    rng=random.Random(seed+5)
    def step(x,y,th,s):
        i0,i1=np.searchsorted(xs,(x-.30,x+.30));j0,j1=np.searchsorted(ys,(y-.32,y+.32))
        if i1-i0<3 or j1-j0<3:return
        xx=X[j0:j1,i0:i1]-x;yy=Y[j0:j1,i0:i1]-y;u=xx*math.cos(th)+yy*math.sin(th);v=-xx*math.sin(th)+yy*math.cos(th);r=np.sqrt((u/(.058+.010*np.sin(v*22)))**2+(v/.155)**2);d=_sm(1.18,.72,r)
        H[j0:j1,i0:i1]+=-.062*s*d+.020*s*np.exp(-((r-1.42)/.24)**2);press[j0:j1,i0:i1]=np.maximum(press[j0:j1,i0:i1],.55*d)
        if s>.95:worn[j0:j1,i0:i1]=np.maximum(worn[j0:j1,i0:i1],.36*d)
    if prints:
        def walk(P,s,sl=.68):
            sd=1
            for (ax_,ay),(bx,by) in zip(P,P[1:]):
                l=math.hypot(bx-ax_,by-ay);t=0
                while t<l:
                    th=math.atan2(by-ay,bx-ax_)-math.pi/2;cx=ax_+(bx-ax_)*t/l;cy=ay+(by-ay)*t/l;step(cx+sd*.10*math.cos(th)+rng.gauss(0,.025),cy+sd*.10*math.sin(th)+rng.gauss(0,.03),th+sd*-.12+rng.gauss(0,.07),s*rng.uniform(.75,1.15));sd=-sd;t+=sl*rng.uniform(.88,1.12)
        for sd in(-1,1):
            for m in range(3):walk([(sd*(10.4+.7*(m-1)+.5*math.sin(yy*.21+m*2)),yy) for yy in range(int(y0),int(y1)+4,3)],(1.,.6,.8)[m])
            for _ in range(max(1,int(L/28))):c=rng.uniform(y0,y1);walk([(sd*11.6,c),(sd*9.4,c+rng.uniform(-1,1)),(sd*4.,c+rng.uniform(1,3)),(-sd*4.,c+rng.uniform(3,6)),(-sd*9.6,c+rng.uniform(5,7))],.9)
        for kk in range(int(math.floor(y0/PITCH)),int(math.ceil(y1/PITCH))+1):
            for c in(-1,1):
                for _ in range(3):yy=kk*PITCH+c*(hw(kk)+rng.uniform(.8,3.2));walk([(-9.6,yy),(0,yy+rng.uniform(-.7,.7)),(9.6,yy+rng.uniform(-.4,.4))],rng.uniform(.6,1.))
    ny,nx=H.shape;me=D.meshes.new('细_真雪街');co=np.stack([X,Y,H],-1).astype(np.float32);i=np.arange(ny*nx).reshape(ny,nx);F=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    me.vertices.add(ny*nx);me.vertices.foreach_set('co',co.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32));me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    for n,v in(('worn',worn),('dirt',dirt),('press',press)):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',np.clip(v,0,1).astype(np.float32).ravel())
    me.materials.append(_streetmat());o=put('真雪街',me)
    _G.insert(0,(array('f',co.ravel().tobytes()),nx,ny,float(xs[0]),float(dx),float(ys[0]),float(dy)))
    if not top:_crumbs(xs,ys,H,crumb,dirt,seed)

    for n in('街面_麦迪逊近','街面_麦迪逊南','街面_麦迪逊北'):
        m=O[n].data;c=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',c);c=c.reshape(-1,3);s=(np.abs(c[:,0])<12.2)&(c[:,1]>y0+.6)&(c[:,1]<y1-.6);c[s,2]-=.45;m.vertices.foreach_set('co',c.ravel());m.update()
    return o
def real_night(y0,y1,view='street',lit=None,lamps=None,dead=None,sky=None,mist=None,lanes=LANES,prints=True,banks=True,ground=True,seed=12):
    """render script"""
    import numpy as np
    dv=dict(lit=.11,lamps=1.7,dead=.12,sky=1.1,mist=(75.,420.)) if view=='top' else dict(lit=.07,lamps=1.,dead=.25,sky=.35,mist=(18.,210.))
    lit,lamps,dead,sky,mist=[dv[k] if v is None else v for k,v in(('lit',lit),('lamps',lamps),('dead',dead),('sky',sky),('mist',mist))]
    S=bpy.context.scene;rnd=random.Random(seed);S['真夜']=1
    bg=next(n for n in S.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.030,.021,.016,1);bg.inputs[1].default_value=sky
    S.world.mist_settings.start,S.world.mist_settings.depth=mist;g=S.compositing_node_group
    if g:
        for n in g.nodes:
            if n.type=='MIX' and n.data_type=='RGBA':n.inputs[7].default_value=(.0060,.0042,.0032,1)
            if n.type=='GLARE':
                for k_,v_ in(('Strength',.18),('Size',.40),('Threshold',2.)):
                    if k_ in n.inputs:n.inputs[k_].default_value=v_
    seen=set();Dd=set()
    for o in sorted((o for o in O if o.name.startswith('路灯光_') and o.type=='LIGHT'),key=lambda o:(round(o.location.y,1),o.location.x)):
        l=o.data
        if l.name not in seen:seen.add(l.name);l['原']=l.get('原',l.energy);l.energy=l['原']*lamps*.55;c=l.color;l.color=(1.,c[1]*.55+.38,c[2]*.55+.30);l.spot_size=math.radians(112);l.spot_blend=1.;l.shadow_soft_size=.16
        if rnd.random()<dead:o.hide_render=True;Dd.add(o.name.split('_')[1])
    for o in O:
        if o.name.startswith(('光晕_','灯头亮_','灯头晕_')):
            if o.name.split('_')[1] in Dd:o.hide_render=True
            else:
                k=.20 if o.name.startswith('光晕_') else .30 if o.name.startswith('灯头亮_') else .16;o.color=[c*k for c in o.color[:3]]+[1]
                if o.name.startswith('灯头亮_'):o.scale=(.45,)*3
    m=D.materials.get('灯晕')
    if m:
        for x in m.node_tree.nodes:
            if x.type=='MATH' and x.operation=='POWER':x.inputs[1].default_value=11.

    for o in O:
        if o.name.startswith('信号灯_'):
            if '_亮' in o.name:
                big=not o.name.split('_亮')[1][1:].startswith('0.62');o.scale=(1.2,)*3 if big else (.19,)*3
                if big and o.animation_data:
                    for fc in o.animation_data.drivers:fc.driver.expression='.3*('+fc.driver.expression+')'
            elif o.type=='LIGHT' and o.data.animation_data and not o.data.get('压'):
                o.data['压']=1
                for fc in o.data.animation_data.drivers:fc.driver.expression='.38*('+fc.driver.expression+')'
    rg=np.random.default_rng(seed)
    for i in range(5):
        o=O.get(f'窗户_{i}')
        if not o:continue
        at=o.data.attributes;n=len(o.data.vertices);on=rg.random(n)<lit;t=rg.random(n)
        for a_,v in(('lit',np.where(on,rg.choice([.10,.22,.40,.75],n)*rg.uniform(.7,1.3,n),0)),('tmp',np.where(rg.random(n)<.12,.97,t*.9)),('blind',rg.choice([0,.2,.45,.8,.95],n))):at[a_].data.foreach_set('value',v.astype(np.float32))
        o.data.update()
    for i in range(7):
        m=D.materials.get(f'橱窗灯_{i}');e=m and next((x for x in m.node_tree.nodes if x.type=='EMISSION'),None)
        if e:m['原亮']=m.get('原亮',e.inputs[1].default_value);e.inputs[1].default_value=m['原亮']*(.16,.10,.07,.12,.2,.2,.12)[i]
    for n,c in(('街上的雪',(.55,.55,.57)),('屋顶的雪',(.62,.63,.66))):
        m=D.materials[n]
        if not m.get('压灰'):m['压灰']=1;q=Q.of(m);b=q.b.inputs['Base Color'];ol=b.links[0].from_socket;q.i(b,q.n('ShaderNodeMix',{0:1.,6:ol,7:c},data_type='RGBA',blend_type='MULTIPLY').outputs[2])

    for n in('停车_雪盖','雪'):
        m=D.materials.get(n)
        if m and not m.get('扫'):
            m['扫']=1;q=Q.of(m);p=q.obj() if n!='雪' else q.pos();a=q.noise(3.3,6,p,.62);b=q.b.inputs['Base Color'];old=b.links[0].from_socket if b.links else tuple(b.default_value)[:3];c=scan(q,p,'Snow006','color',1.1);up=q.r(q.nz(),.25,.6)
            if c is not None:q.i(b,q.mix(up,old,q.n('ShaderNodeMix',{0:1.,6:old,7:c},data_type='RGBA',blend_type='MULTIPLY').outputs[2]))
            d=scan(q,p,'snow_02','disp',1.6);h=q.f('ADD',q.f('MULTIPLY',a,.045),q.f('MULTIPLY',q.noise(31,4,p,.65),.008));h=h if d is None else q.f('ADD',h,q.f('MULTIPLY',d,.022));q.bump(q.f('MULTIPLY',h,up))

    for n,k in(('雪花_街上',.62 if view=='top' else .42),('雪花_半空',.62),('雪花_窗前',.8)):
        o=O.get(n);g=o and o.modifiers[0].node_group
        if g and not g.get('缩'):
            g['缩']=1
            for x in g.nodes:
                if x.bl_idname=='FunctionNodeRandomValue' and x.data_type=='FLOAT':
                    for i in x.inputs:
                        if i.enabled and i.name in('Min','Max'):i.default_value*=k
    wet(.8,0.)
    return _realground(y0,y1,view=='top',lanes,prints,banks,seed) if ground else None
