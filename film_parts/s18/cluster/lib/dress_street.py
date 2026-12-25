"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector as V
import fx01 as fx
D=bpy.data;pi=math.pi
SODIUM=(1.,.52,.18)

class _G:
    """render script"""
    def __init__(s,nt):s.nt=nt;s.N=nt.nodes;s.L=nt.links
    def n(s,t,**k):
        q=s.N.new(t)
        for a,b in k.items():setattr(q,a,b)
        return q
    def put(s,x,i):
        if isinstance(x,bpy.types.NodeSocket):s.L.new(x,i)
        elif x is not None:i.default_value=x
    def m(s,op,a,b=None,c=None,clamp=False):
        q=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for x,i in zip((a,b,c),q.inputs):s.put(x,i)
        return q.outputs[0]
    def ss(s,x,a,b,lo=0.,hi=1.):
        q=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,z in enumerate((x,a,b,lo,hi)):s.put(z,q.inputs[i])
        return q.outputs[0]
    def mix(s,f,a,b,kind='RGBA'):
        q=s.n('ShaderNodeMix',data_type=kind);I={i.identifier:i for i in q.inputs};suf={'RGBA':'Color','FLOAT':'Float','VECTOR':'Vector'}[kind]
        fix=lambda x:(*x,1) if kind=='RGBA' and isinstance(x,tuple) and len(x)==3 else x
        s.put(f,I['Factor_Float']);s.put(fix(a),I['A_'+suf]);s.put(fix(b),I['B_'+suf]);return next(o for o in q.outputs if o.identifier=='Result_'+suf)
    def noise(s,vec,scale,detail=3.,rough=.5,dim='3D',w=None):
        q=s.n('ShaderNodeTexNoise',noise_dimensions=dim)
        if vec is not None:s.L.new(vec,q.inputs['Vector'])
        for k,v in(('Scale',scale),('Detail',detail),('Roughness',rough)):q.inputs[k].default_value=v
        if w is not None:s.put(w,q.inputs['W'])
        return q.outputs[0]
    def pos(s):return s.n('ShaderNodeNewGeometry').outputs['Position']
    def xyz(s,v):
        q=s.n('ShaderNodeSeparateXYZ');s.L.new(v,q.inputs[0]);return q.outputs
    def vec(s,x=0.,y=0.,z=0.):
        q=s.n('ShaderNodeCombineXYZ')
        for i,a in enumerate((x,y,z)):s.put(a,q.inputs[i])
        return q.outputs[0]
    def time(s):
        """render script"""
        q=s.n('ShaderNodeValue');o=q.outputs[0];fx.key(o,'default_value',[(0,0.),(6000,200.)],interp='LINEAR');return o
def _src(b,name):
    """render script"""
    i=b.inputs[name]
    if i.is_linked:return i.links[0].from_socket
    v=i.default_value;return tuple(v) if hasattr(v,'__len__') else float(v)
def _mats(*pre):return [m for m in D.materials if m.users and m.node_tree and (m.name in pre or m.name.rsplit('.',1)[0] in pre)]
def _emis(name,col,st,glow_fn=None):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();g=_G(m.node_tree);e=g.n('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st
    s=e.outputs[0]
    if glow_fn:
        g.L.new(glow_fn(g),e.inputs[1]);a=g.n('ShaderNodeAddShader');t=g.n('ShaderNodeBsdfTransparent');g.L.new(s,a.inputs[0]);g.L.new(t.outputs[0],a.inputs[1]);s=a.outputs[0]
    g.L.new(s,g.n('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE';return m
def _rays(o,camera=False,glossy=False,diffuse=False,shadow=False,trans=False):
    o.visible_camera,o.visible_glossy,o.visible_diffuse,o.visible_shadow,o.visible_transmission,o.visible_volume_scatter=camera,glossy,diffuse,shadow,trans,False;return o
def _mesh(name,vs,fs,mats,mi=None,smooth=True):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in vs],[],fs)
    for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',mi)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update();return fx.link(D.objects.new(name,me),'DRESS')
class _B:
    """render script"""
    def __init__(s):s.v=[];s.f=[];s.mi=[]
    def add(s,v,f,m):
        k=len(s.v);s.v+=[tuple(a) for a in v];s.f+=[tuple(i+k for i in q) for q in f];s.mi+=[m]*len(f)
    def tube(s,P,r,m=0,n=8):
        P=[V(p) for p in P];v=[];f=[]
        for i,p in enumerate(P):
            d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();u=d.cross(V((0,0,1)) if abs(d.z)<.9 else V((1,0,0))).normalized();w=d.cross(u)
            v+=[p+(u*math.cos(2*pi*k/n)+w*math.sin(2*pi*k/n))*r for k in range(n)]
        for i in range(len(P)-1):f+=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for k in range(n)]
        f+=[tuple(range(n))[::-1],tuple(range(len(v)-n,len(v)))];s.add(v,f,m)
    def lathe(s,prof,c,m=0,n=32):
        v=[V(c)+V((r*math.cos(2*pi*k/n),r*math.sin(2*pi*k/n),z)) for r,z in prof for k in range(n)]
        s.add(v,[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(prof)-1) for k in range(n)],m)
    def slab(s,a,b,c,d,t,m=0,k=6,sag=0.):
        """render script"""
        a,b,c,d=map(V,(a,b,c,d));no=(b-a).cross(d-a).normalized();v=[];f=[];w=k+1
        for h in(0,-t):
            for j in range(w):
                for i in range(w):
                    x,y=i/k,j/k;v.append(a.lerp(b,x).lerp(d.lerp(c,x),y)+no*(h-sag*math.sin(pi*x)*math.sin(pi*y)))
        q=w*w
        for j in range(k):
            for i in range(k):
                p=j*w+i;f+=[(p,p+1,p+w+1,p+w),(q+p,q+p+w,q+p+w+1,q+p+1)]
        for i in range(k):
            for x,y in((i,i+1),(k*w+i+1,k*w+i),((i+1)*w,i*w),(i*w+k,(i+1)*w+k)):f.append((x,q+x,q+y,y))
        s.add(v,f,m)
    def make(s,name,mats):return _mesh(name,s.v,s.f,mats,s.mi)
_tab=np.random.RandomState(13).rand(512,512)
def _vn(x,y,s,k=0):
    X=np.asarray(x)/s+k*17.3+900;Y=np.asarray(y)/s+k*9.1+900;i=np.floor(X).astype(int);j=np.floor(Y).astype(int);u=X-i;v=Y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    g=lambda a,b:_tab[a%512,b%512]
    return (g(i,j)*(1-u)+g(i+1,j)*u)*(1-v)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*v
def _fbm(x,y,s,o=4,k=0):
    r=w=0;a=1.
    for n in range(o):r=r+a*_vn(x,y,s/2**n,k+n);w+=a;a*=.55
    return r/w
def _sm(x,a,b):x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def _ground(names=('walk','road')):
    """render script"""
    from mathutils.kdtree import KDTree
    K=[]
    for n in names:
        o=D.objects[n]
        for v in o.data.vertices:
            p=o.matrix_world@v.co
            if -7<p.x<12 and -13<p.y<27:K.append(p)
    t=KDTree(len(K))
    for i,p in enumerate(K):t.insert((p.x,p.y,0),i)
    t.balance();return lambda x,y:K[t.find((x,y,0))[1]].z

def grade(ev=None,sodium=1.,cool=1.,look='AgX - Medium High Contrast'):
    """render script"""
    S=bpy.context.scene;S.view_settings.look=look
    if ev is not None:S.view_settings.exposure=ev
    c=tuple(fx.lerp(a,b,min(sodium,1.3)) for a,b in zip((1,.87,.72),SODIUM))
    lum=(1*.2126+.87*.7152+.72*.0722)/(c[0]*.2126+c[1]*.7152+c[2]*.0722)
    for o in D.objects:
        if o.type=='LIGHT' and o.data.name.split('.')[0] in('sl','sl0'):
            if o.data.get('ds'):continue
            o.data['ds']=1;o.data.color=c;o.data.energy*=lum**.8
    for m in _mats('ledhead'):
        i=fx.bsdf(m).inputs
        if not i['Emission Color'].is_linked:i['Emission Color'].default_value=(*c,1)
    nt=bpy.context.scene.world.node_tree;x=nt.nodes.get('Mix')
    if x:
        for i in x.inputs:
            if i.identifier=='B_Color' and not i.is_linked:i.default_value=(fx.lerp(.05,.020,cool),fx.lerp(.07,.043,cool),fx.lerp(.10,.112,cool),1)
def night_sky(glow=1.,drift=.004):
    """render script"""
    w=bpy.context.scene.world;g=_G(w.node_tree);d=g.n('ShaderNodeTexCoord').outputs['Generated'];X,Y,Z=g.xyz(d)
    z=g.m('MAXIMUM',Z,0.);k=g.m('ADD',z,.16);t=g.time();p=g.vec(g.m('ADD',g.m('DIVIDE',X,k),g.m('MULTIPLY',t,drift)),g.m('ADD',g.m('DIVIDE',Y,k),g.m('MULTIPLY',t,drift*.4)),g.m('MULTIPLY',t,.003))
    big=g.noise(p,.75,7.,.56);fine=g.noise(p,2.6,6.,.62);n=g.m('ADD',g.m('MULTIPLY',big,.7),g.m('MULTIPLY',fine,.3));den=g.ss(n,.38,.62)
    low=g.m('POWER',g.m('SUBTRACT',1.,z),3.2)
    lit=g.mix(low,(.018,.0145,.0175),(.088,.043,.0175));gap=g.mix(low,(.0032,.0058,.0145),(.030,.0215,.022))
    tex=g.m('ADD',.62,g.m('MULTIPLY',g.ss(g.noise(p,1.7,7.,.6),.35,.68),.7));c=g.mix(den,gap,lit)
    q=g.n('ShaderNodeVectorMath',operation='SCALE');g.L.new(c,q.inputs[0]);g.L.new(g.m('MULTIPLY',tex,glow/.62),q.inputs['Scale'])
    m=w.node_tree.nodes['Mix.001'];g.L.new(q.outputs[0],next(i for i in m.inputs if i.identifier=='B_Color'))

def _halo_mat(name,col,k,near=.5):
    def f(g):
        geo=g.n('ShaderNodeNewGeometry');dt=g.n('ShaderNodeVectorMath',operation='DOT_PRODUCT');g.L.new(geo.outputs['Normal'],dt.inputs[0]);g.L.new(geo.outputs['Incoming'],dt.inputs[1])
        c=g.m('MULTIPLY',g.m('MAXIMUM',dt.outputs['Value'],0.),g.m('SUBTRACT',1.,geo.outputs['Backfacing']))
        a=g.m('ADD',g.m('MULTIPLY',g.m('POWER',c,5.),.030),g.m('ADD',g.m('MULTIPLY',g.m('POWER',c,22.),.12),g.m('POWER',c,160.)))
        return g.m('MULTIPLY',g.m('MULTIPLY',a,k),g.ss(g.n('ShaderNodeLightPath').outputs['Ray Length'],near,near+2.5))
    return _emis(name,col,1.,f)
def halo(loc,r=.8,color=SODIUM,k=1.,name='HALO',mat=None):
    """render script"""
    if 'HALO_BALL' not in D.meshes:
        n,h=48,24;v=[(math.sin(pi*j/h)*math.cos(2*pi*i/n),math.sin(pi*j/h)*math.sin(2*pi*i/n),math.cos(pi*j/h)) for j in range(h+1) for i in range(n)]
        me=D.meshes.new('HALO_BALL');me.from_pydata(v,[],[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(h) for i in range(n)]);me.validate();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(None)
    o=fx.link(D.objects.new(name,D.meshes['HALO_BALL']),'DRESS');o.location=loc;o.scale=(r,r,r);s=o.material_slots[0];s.link='OBJECT';s.material=mat or _halo_mat(name,color,k);return _rays(o,camera=True,glossy=True)
def lamp_glow(cone=1.,halos=1.,color=SODIUM):
    """render script"""
    hm=_halo_mat('LAMP_HALO',color,1.7*halos);H=8.
    def f(g):
        geo=g.n('ShaderNodeNewGeometry');tc=g.n('ShaderNodeTexCoord').outputs['Object'];z=g.xyz(tc)[2];h=lambda v:g.vec(*g.xyz(v)[:2])
        nrm=lambda v:(lambda q:(g.L.new(v,q.inputs[0]),q.outputs[0])[1])(g.n('ShaderNodeVectorMath',operation='NORMALIZE'))
        dt=g.n('ShaderNodeVectorMath',operation='DOT_PRODUCT');g.L.new(nrm(h(geo.outputs['Normal'])),dt.inputs[0]);g.L.new(nrm(h(geo.outputs['Incoming'])),dt.inputs[1])
        c=g.m('POWER',g.m('MAXIMUM',dt.outputs['Value'],0.),2.2);c=g.m('MULTIPLY',c,g.m('SUBTRACT',1.,geo.outputs['Backfacing']))
        v=g.m('ADD',g.m('MULTIPLY',g.ss(z,-H,0.),.35),g.m('POWER',g.ss(z,-H,.4),4.))
        t=g.time();mist=g.m('ADD',.6,g.m('MULTIPLY',g.noise(geo.outputs['Position'],.9,4.,.6,'4D',g.m('MULTIPLY',t,.16)),.8))
        fade=g.m('MULTIPLY',g.ss(g.n('ShaderNodeLightPath').outputs['Ray Length'],1.,6.),g.ss(z,-H,-H+2.5))
        return g.m('MULTIPLY',g.m('MULTIPLY',c,v),g.m('MULTIPLY',mist,g.m('MULTIPLY',fade,.055*cone)))
    cm=_emis('LAMP_CONE',color,1.,f);n=64;me=D.meshes.new('LAMP_CONE');rings=[(.12,-.02),(1.2,-2.5),(2.4,-5.2),(3.6,-H)]
    me.from_pydata([(r*math.cos(2*pi*i/n),r*math.sin(2*pi*i/n),z) for r,z in rings for i in range(n)],[],[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(3) for i in range(n)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(cm)
    for o in [o for o in D.objects if o.type=='LIGHT' and o.data.name.split('.')[0] in('sl','sl0')]:
        p=o.matrix_world.translation;k=.62 if o.data.name.startswith('sl0') else 1.
        if halos:halo(p,1.5*k,name='LAMP_HALO',mat=hm)
        if cone:
            c=fx.link(D.objects.new('LAMP_CONE',me),'DRESS');c.location=p;s=(p.z)/H;c.scale=(s,s,s);_rays(c,camera=True)

def twinkle(frames,mode='breathe',amt=.75,speed=1.):
    """render script"""
    for m in _mats('xl0','xl1','xl2','xl3'):
        b=fx.bsdf(m);ci=int(m.name[2]);g=_G(m.node_tree);e=_src(b,'Emission Strength');t=g.m('MULTIPLY',g.time(),speed);p=g.pos();X,Y,Z=g.xyz(p)
        if mode=='chase':
            s=g.m('SINE',g.m('SUBTRACT',g.m('MULTIPLY',g.m('ADD',g.m('ADD',X,Y),g.m('MULTIPLY',Z,.7)),2*pi/2.4),g.m('MULTIPLY',t,2*pi/1.3)));u=g.ss(s,-.35,.6)
        elif mode=='sparkle':
            s=g.m('SINE',g.m('ADD',g.m('MULTIPLY',g.noise(p,3.1,0.),60.),g.m('MULTIPLY',t,3.1)));u=g.m('SUBTRACT',1.,g.ss(s,.72,.95))
        else:
            s=g.m('SINE',g.m('ADD',g.m('ADD',g.m('MULTIPLY',t,2*pi/3.2),ci*pi/2),g.m('MULTIPLY',g.noise(p,.12,0.),6.)));u=g.ss(s,-.8,.8)
        g.L.new(g.m('MULTIPLY',e,g.m('ADD',1-amt,g.m('MULTIPLY',u,amt*1.35))),b.inputs['Emission Strength'])
    if mode=='breathe':
        for l in D.lights:
            if l.users and l.name.split('.')[0]=='xb':
                i=int(l.name.split('.')[1]) if '.' in l.name else 0;e=l.energy
                for f in range(0,frames+8,8):l.energy=e*(1-amt*.5+amt*.7*(.5+.5*math.sin(f/30*speed*2*pi/3.2+(0,1,2,3)[i%4]*pi/2)));l.keyframe_insert('energy',frame=f)
def neon_flicker(frames,seed=5,drops=None):
    """render script"""
    r=random.Random(seed);drops=drops if drops is not None else sorted(r.randrange(30,max(31,frames-30)) for _ in range(2))
    def amp(f):
        for d in drops:
            if 0<=f-d<11:return (.12,.1,.7,.15,.1,.1,.9,.5,1.1,.9,1.)[f-d]
        return 1+.05*math.sin(f*2.9)+.04*fx.wob(f/6,seed)
    T=[]
    for m in _mats('neon','neonb'):
        i=fx.bsdf(m).inputs['Emission Strength']
        if not i.is_linked:T.append((i,'default_value',i.default_value))
    T+=[(l,'energy',l.energy) for l in D.lights if l.name=='neonl']
    for i,p,e in T:fx.key(i,p,[(f,e*amp(f)) for f in range(0,frames+2)],interp='LINEAR')
def tv_windows(gain=3.):
    """render script"""
    for m in _mats('tv'):
        b=fx.bsdf(m);g=_G(m.node_tree);e=_src(b,'Emission Strength');X,Y,Z=g.xyz(g.pos());h=lambda *a:(lambda q:(g.L.new(g.vec(*a),q.inputs['Vector']),q.outputs['Value'])[1])(g.n('ShaderNodeTexWhiteNoise',noise_dimensions='3D'))
        cx,cy,cz=(g.m('FLOOR',g.m('DIVIDE',a,3.)) for a in(X,Y,Z));id_=h(cx,cy,cz);t=g.m('ADD',g.time(),g.m('MULTIPLY',id_,50.))
        cut=g.m('FLOOR',g.m('ADD',g.m('MULTIPLY',t,.55),g.m('MULTIPLY',g.m('SINE',g.m('MULTIPLY',t,1.3)),.5)));lv=g.m('ADD',.3,g.m('MULTIPLY',h(cut,id_,3.),1.2));fl=g.m('ADD',.8,g.m('MULTIPLY',g.noise(None,1.,2.,.6,'1D',g.m('MULTIPLY',t,3.)),.4))
        g.L.new(g.m('MULTIPLY',g.m('MULTIPLY',e,gain),g.m('MULTIPLY',lv,fl)),b.inputs['Emission Strength']);g.L.new(g.mix(h(cut,id_,9.),(.22,.42,1.),(.62,.62,.72)),b.inputs['Emission Color'])

PROPS=fx.os.path.join(fx.CL,'sets','props_street.blend')
_px={}
def _img(n):
    """render script"""
    n='DS_'+n
    if n not in D.images:
        with D.libraries.load(PROPS,link=False) as (a,b):b.images=[n]
    return D.images[n]
def prop(name,loc,rot=(0,0,0),scale=1.):
    """render script"""
    n='P_'+name;me=D.meshes.get(n)
    if not me:
        with D.libraries.load(PROPS,link=False) as (a,b):b.meshes=[n]
        me=D.meshes[n]
    o=fx.link(D.objects.new(n,me),'DRESS');o.location=loc;o.rotation_euler=rot;o.scale=(scale,)*3;return o
def _height(n,x,y,size):
    """render script"""
    if n not in _px:
        i=_img(n+'_h1k');w,h=i.size;a=np.empty(w*h*i.channels,np.float32);i.pixels.foreach_get(a);_px[n]=a.reshape(h,w,i.channels)[...,0]
    A=_px[n];h,w=A.shape;u=np.asarray(x)/size*w-.5;v=np.asarray(y)/size*h-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);u=u-i;v=v-j;g=lambda a,b:A[b%h,a%w]
    return (g(i,j)*(1-u)+g(i+1,j)*u)*(1-v)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*v
def _tex(g,n,p,size,box=False):
    q=g.n('ShaderNodeVectorMath',operation='SCALE');g.L.new(p,q.inputs[0]);q.inputs['Scale'].default_value=1/size;t=g.n('ShaderNodeTexImage');t.image=_img(n)
    if box:t.projection='BOX';t.projection_blend=.3
    g.L.new(q.outputs[0],t.inputs[0]);return t.outputs[0]
def _flatn(g,c,k):
    """render script"""
    s=g.n('ShaderNodeSeparateColor');g.L.new(c,s.inputs[0]);n=g.n('ShaderNodeVectorMath',operation='NORMALIZE');g.L.new(g.vec(g.m('MULTIPLY',g.m('SUBTRACT',s.outputs[0],.5),2*k),g.m('MULTIPLY',g.m('SUBTRACT',s.outputs[1],.5),2*k),g.m('MAXIMUM',g.m('SUBTRACT',g.m('MULTIPLY',s.outputs[2],2.),1.),.2)),n.inputs[0]);return n.outputs[0]
RECT=(.95,3.05);JOINT=1.524;SET={0:('worn_asphalt',2.,.0065),1:('gravel_concrete_03',2.1,.0022)}
_wetp={}
def _fields(x,y,walk):
    """render script"""
    W=_wetp[walk];h=.7*_fbm(x,y,3.2,4,60+walk)+.3*_fbm(x,y,.55,4,66+walk)
    if not walk:
        ln=0
        for c in(2.35,3.95,6.5,8.1):ln=np.maximum(ln,1-_sm(np.abs(x+.3*_vn(x,y,4.,70)-c-.12),.10,.42))
        h=h+.055*ln*_sm(np.abs(y+16),5,8)+.07*(1-_sm(x+.4*_vn(x,y,.8,71),-1.1,-.3))
    else:
        jx,jy=(np.abs((a/JOINT+.5)%1-.5)*JOINT for a in(x+.1,y+.3));h=h+.02*(1-_sm(np.minimum(jx,jy),.0,.05))
    if 'q' not in W:
        a,b=np.meshgrid(np.linspace(-1.2,11,260) if not walk else np.linspace(-5.2,-1.6,120),np.linspace(-9,24,500));W['q']=0;t=_fields(a,b,walk)[3];W['q']=(np.quantile(t,1-min(.6,.085*W['puddles']*(1. if not walk else .4))),np.quantile(t,1-min(.98,W['wet'])))
    if W['q']==0:return 0,0,0,h
    pud=(h-W['q'][0])/.05;damp=_sm((h-W['q'][1])/.05,-.4,.9);dry=np.zeros_like(h)
    if W['rect'] and not walk:
        r=np.maximum(np.abs(x)-RECT[0],np.abs(y)-RECT[1])+.10*(_fbm(x,y,.28,3,75)-.5);dry=1-_sm(r,-.015,.045)
    return damp,pud,dry,h
def _put(me,x,y,walk):
    d,p,r,_=_fields(x,y,walk)
    for n,v in(('ds_damp',d),('ds_pud',p),('ds_dry',r)):
        a=me.attributes.get(n) or me.attributes.new(n,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(v,np.float32).ravel())
    return d,p,r
def wet_road(wet=.55,puddles=1.,dry_rect=True,tint=(1.,1.)):
    """render script"""
    for walk,name in enumerate(('asphalt_02152','concrete_pavement153')):
        m=D.materials.get(name)
        if not m:continue
        _wetp[walk]=dict(wet=wet if not walk else wet*.6,puddles=puddles,rect=dry_rect);tex,size,_=SET[walk]
        for o in list(D.objects):
            if o.type=='MESH' and any(q==m for q in o.data.materials):
                n=len(o.data.vertices);c=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',c);M=np.array(o.matrix_world);c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3];_put(o.data,c[:,0],c[:,1],walk)
        b=fx.bsdf(m);g=_G(m.node_tree);no=_src(b,'Normal');p=g.pos();X,Y,Z=g.xyz(p);A=lambda n:(lambda q:(setattr(q,'attribute_name',n),q.outputs['Fac'])[1])(g.n('ShaderNodeAttribute'))
        old=m.node_tree.nodes.get('Map Range.001');sn=old.outputs[0] if old else 0.;snc=m.node_tree.nodes.get('Mix.004');free=g.m('SUBTRACT',1.,sn)
        mul=lambda c,f:(lambda q:(g.put(c,q.inputs[0]),g.put(f,q.inputs['Scale']),q.outputs[0])[2])(g.n('ShaderNodeVectorMath',operation='SCALE'))
        H=_tex(g,tex+'_h1k',p,size);col=_tex(g,tex+'_diff',p,size);hs=g.n('ShaderNodeHueSaturation');g.L.new(col,hs.inputs['Color']);hs.inputs['Saturation'].default_value=.45 if not walk else .8
        big=g.noise(p,.37,5.,.6);tone=A('tone');col=mul(hs.outputs[0],g.m('MULTIPLY',g.ss(big,.3,.7,.72,1.28),(1.5 if not walk else .80)*tint[walk]))
        rg=g.m('ADD',g.m('MULTIPLY',_tex(g,tex+'_rough',p,size),.55),.40);nr=_flatn(g,_tex(g,tex+'_nor',p,size),1.15);damp=g.m('MULTIPLY',A('ds_damp'),free);dry=A('ds_dry')
        if not walk:
            c2=_tex(g,'asphalt_02_diff',p,3.);h2=_tex(g,'asphalt_02_h1k',p,3.);ck=g.m('MULTIPLY',g.ss(h2,.30,.12),g.ss(g.noise(p,.5,3.),.42,.56));col=g.mix(ck,mul(col,g.mix(.6,1.,tone,'FLOAT')),(.012,.011,.010))
        else:
            fr=lambda a,o:g.m('MULTIPLY',g.m('ABSOLUTE',g.m('SUBTRACT',g.m('FRACT',g.m('ADD',g.m('DIVIDE',g.m('ADD',a,o),JOINT),.5)),.5)),JOINT);jd=g.m('ADD',g.m('MINIMUM',fr(X,.1),fr(Y,.3)),g.m('MULTIPLY',g.m('SUBTRACT',g.noise(p,22.,4.),.5),.008));j=g.ss(jd,.004,.0075,1.,0.);jb=g.ss(jd,.0,.10,1.,0.)
            v=g.n('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=2.6;g.L.new(p,v.inputs['Vector']);gr=g.xyz(v.outputs['Color'])[0];gum=g.m('MULTIPLY',g.m('LESS_THAN',v.outputs['Distance'],g.m('MULTIPLY',gr,.055)),g.m('GREATER_THAN',gr,.35))
            st=g.ss(g.noise(p,1.4,7.,.65),.40,.66);col=mul(col,g.mix(st,1.08,.62,'FLOAT'));col=mul(col,g.m('SUBTRACT',1.,g.m('MULTIPLY',jb,.22)));col=g.mix(g.m('MULTIPLY',gum,.75),col,(.018,.017,.017));col=g.mix(j,col,(.012,.011,.010))
            sa=g.m('MULTIPLY',g.m('MULTIPLY',g.ss(damp,.02,.3),g.ss(damp,.3,.75,1.,0.)),g.ss(g.noise(p,26.,6.,.75),.42,.68));col=g.mix(g.m('MULTIPLY',sa,.5),col,(.40,.41,.42))

        damp=g.m('MULTIPLY',g.ss(g.m('ADD',damp,g.m('MULTIPLY',g.m('SUBTRACT',.5,H),.7)),.25,.62),g.m('MULTIPLY',g.m('SUBTRACT',1.,dry),free))
        pud=g.m('MULTIPLY',g.ss(g.m('ADD',A('ds_pud'),g.m('MULTIPLY',g.m('SUBTRACT',.5,H),.7)),-.02,.10),g.m('MULTIPLY',g.m('SUBTRACT',1.,g.ss(dry,.0,.3)),free))
        col=mul(col,g.m('SUBTRACT',1.,g.m('MULTIPLY',g.m('MAXIMUM',damp,pud),.52)))
        ro=g.mix(damp,rg,g.m('ADD',.13,g.m('MULTIPLY',H,.22)),'FLOAT');ro=g.mix(pud,ro,.03,'FLOAT');geo=g.n('ShaderNodeNewGeometry').outputs['Normal']

        nr=g.mix(g.m('MULTIPLY',damp,.45),nr,geo,'VECTOR');rip=g.n('ShaderNodeBump');rip.inputs['Strength'].default_value=.05;rip.inputs['Distance'].default_value=.01;g.L.new(g.noise(p,3.,2.,.5,'4D',g.m('MULTIPLY',g.time(),.3)),rip.inputs['Height']);g.L.new(geo,rip.inputs['Normal']);nr=g.mix(pud,nr,rip.outputs[0],'VECTOR')
        if snc:
            sc=next(o for o in snc.outputs if o.enabled and o.type=='RGBA');col=g.mix(sn,col,sc);ro=g.mix(sn,ro,.75,'FLOAT')
            if not isinstance(no,tuple):nr=g.mix(sn,nr,no,'VECTOR')
        g.L.new(col,b.inputs['Base Color']);g.L.new(ro,b.inputs['Roughness']);g.L.new(nr,b.inputs['Normal'])
        o=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
def _patch(src,walk,area,step,name):
    from mathutils.bvhtree import BVHTree
    if walk not in _wetp:wet_road()
    o=D.objects[src];me=o.data;x0,x1,y0,y1=area;tex,size,amp=SET[walk];mw=o.matrix_world;co=[mw@v.co for v in me.vertices];pl=[];pv=[]
    for q in me.polygons:
        c=co[q.vertices[0]]
        if x0-.3<c.x<x1+.3 and y0-.3<c.y<y1+.3:pl.append(tuple(q.vertices))
    if not pl:raise ValueError(f'{name}: 这块区域里没有 {src}')
    use=sorted({i for q in pl for i in q});rm={i:k for k,i in enumerate(use)};bv=BVHTree.FromPolygons([co[i] for i in use],[tuple(rm[i] for i in q) for q in pl])
    at={}
    for n in('tone','snow','wet'):
        v=np.zeros(len(me.vertices),np.float32)
        if n in me.attributes:me.attributes[n].data.foreach_get('value',v)
        at[n]=v[use]
    cs=.04;gx=np.arange(x0,x1+cs,cs);gy=np.arange(y0,y1+cs,cs);C=np.zeros((4,len(gy),len(gx)));hit=np.zeros((len(gy),len(gx)))
    for j,b in enumerate(gy):
        for i,a in enumerate(gx):
            h=bv.ray_cast((a,b,2.),(0,0,-1),4.)
            if h[0] is not None:
                f=[rm[k] for k in pl[h[2]]];C[:,j,i]=(h[0].z,*(at[n][f].mean() for n in('tone','snow','wet')));hit[j,i]=1
    if hit.min()==0:
        z=C[0][hit>0].min();C[0][hit==0]=z-.05
    nx,ny=int((x1-x0)/step)+1,int((y1-y0)/step)+1;X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny));u=(X-x0)/cs;v=(Y-y0)/cs;i=np.clip(u.astype(int),0,len(gx)-2);j=np.clip(v.astype(int),0,len(gy)-2);u=u-i;v=v-j
    Q=[(c[j,i]*(1-u)+c[j,i+1]*u)*(1-v)+(c[j+1,i]*(1-u)+c[j+1,i+1]*u)*v for c in C];H=_height(tex,X,Y,size);d,p,r,_=_fields(X,Y,walk)
    z=amp*(H-.5)
    if not walk:
        ck=_sm(_height('asphalt_02',X,Y,3.),.12,.30);z=z+.0035*(_fbm(X,Y,.5,3,80)-.5)
    else:
        jj=np.minimum(*(np.abs((a/JOINT+.5)%1-.5)*JOINT for a in(X+.1,Y+.3)));z=z-.006*(1-_sm(jj+.006*(_vn(X,Y,.05,81)-.5),.0035,.010))+.003*(_fbm(X,Y,.6,3,82)-.5)
    pm=_sm(p+.7*(.5-H),-.02,.10)*(1-_sm(r,0,.3));z=z*(1-pm)-.10*amp*pm;lift=.62*amp+.0015
    ed=np.minimum(np.minimum(X-x0,x1-X),np.minimum(Y-y0,y1-Y));k=_sm(ed,0,.10);sm=np.clip(Q[2]/.006,0,1);z=Q[0]+(z*(1-.7*sm)+lift)*k-.003*(1-k)
    ix=np.arange(nx*ny).reshape(ny,nx);q=np.stack([ix[:-1,:-1],ix[:-1,1:],ix[1:,1:],ix[1:,:-1]],-1).reshape(-1,4);nm=D.meshes.new(name);nm.vertices.add(nx*ny);nm.vertices.foreach_set('co',np.stack([X,Y,z],-1).astype(np.float32).ravel());nm.loops.add(q.size);nm.loops.foreach_set('vertex_index',q.ravel().astype(np.int32));nm.polygons.add(len(q));nm.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype=np.int32));nm.update(calc_edges=True);nm.polygons.foreach_set('use_smooth',np.ones(len(q),bool));nm.materials.append(D.materials['asphalt_02152' if not walk else 'concrete_pavement153']);nm.validate()
    for n,val in zip(('tone','snow','wet'),Q[1:]):nm.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',val.astype(np.float32).ravel())
    _put(nm,X,Y,walk);print('dress',name,len(q),'面');return fx.link(D.objects.new(name,nm),'DRESS')
def asphalt(area=(-1.3,3.2,-5.,5.),step=.010):
    """render script"""
    return _patch('road',0,area,step,'ASPHALT_NEAR')
def sidewalk(area=(-5.,-1.6,-3.,4.),step=.010):
    """render script"""
    return _patch('walk',1,area,step,'WALK_NEAR')
def _snow_mat():
    m=D.materials.get('CURB_SNOW')
    if m:return m
    m=fx.mat('CURB_SNOW',rough=.6);b=fx.bsdf(m);g=_G(m.node_tree);p=g.pos();at=g.n('ShaderNodeAttribute');at.attribute_name='dirt';H=_tex(g,'snow_03_h1k',p,.9,True)
    c=_tex(g,'snow_03_diff',p,.9,True);hs=g.n('ShaderNodeHueSaturation');g.L.new(c,hs.inputs['Color']);hs.inputs['Saturation'].default_value=.35;hs.inputs['Value'].default_value=1.05
    gr=g.ss(g.noise(p,85.,5.,.75),.56,.68);bl=g.ss(g.noise(p,7.,7.,.68),.38,.66);f=g.m('ADD',g.m('MULTIPLY',at.outputs['Fac'],.8),g.m('ADD',g.m('MULTIPLY',bl,.42),g.m('ADD',g.m('MULTIPLY',gr,.30),g.m('MULTIPLY',g.m('SUBTRACT',.55,H),.5))));f=g.ss(f,.25,1.05)
    g.L.new(g.mix(f,hs.outputs[0],(.022,.0195,.017)),b.inputs['Base Color']);g.L.new(g.m('SUBTRACT',.72,g.m('MULTIPLY',f,.42)),b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value=.25;b.inputs['Subsurface Radius'].default_value=(1.,.9,.8);b.inputs['Subsurface Scale'].default_value=.006
    b1=g.n('ShaderNodeBump');b1.inputs['Strength'].default_value=.8;b1.inputs['Distance'].default_value=.012;g.L.new(H,b1.inputs['Height']);b2=g.n('ShaderNodeBump');b2.inputs['Strength'].default_value=.5;b2.inputs['Distance'].default_value=.003;g.L.new(g.noise(p,240.,4.,.7),b2.inputs['Height']);g.L.new(b1.outputs[0],b2.inputs['Normal']);g.L.new(b2.outputs[0],b.inputs['Normal']);return m
def curb_snow(route=((-1.36,3.6),(-1.36,9.)),width=.42,height=.17,gaps=.35,step=.012,z=-.035,dirty=1.,chunks=1.,seed=2,ground=None):
    """render script"""
    P=[V((a[0],a[1],0)) for a in route];S=[0.]
    for a,b in zip(P,P[1:]):S.append(S[-1]+(b-a).length)
    ns=max(8,int(S[-1]/step));nu=max(8,int(width*1.15/step));s=np.linspace(0,S[-1],ns);px,py=(np.interp(s,S,[getattr(p,k) for p in P]) for k in'xy');tx,ty=np.gradient(px),np.gradient(py);l=np.hypot(tx,ty)+1e-9;tx,ty=tx/l,ty/l;nxv,nyv=ty,-tx
    o1=seed*13.7;gate=_sm(_fbm(s,0*s+o1,1.5,3,seed)-(gaps-.35)*.45,.36,.50);ends=_sm(np.minimum(s,S[-1]-s),0,.45);gate=gate*ends
    w=width*(.45+.8*_fbm(s,0*s+o1+5,.7,4,seed+1))*(.35+.65*gate);h=height*(.35+1.3*_fbm(s,0*s+o1+9,1.1,3,seed+2))*gate;U=np.linspace(-.06,1.1,nu)[None,:]
    off=U*w[:,None];X=px[:,None]+nxv[:,None]*off;Y=py[:,None]+nyv[:,None]*off;prof=np.clip(1-np.abs((U-.28)/np.where(U<.28,.36,.78))**2.1,0,1);H=_height('snow_03',X,Y,.9);lump=_fbm(X,Y,.22,4,seed+4)
    Z=h[:,None]*prof*(.45+1.1*lump)+(H-.45)*.042*np.clip(prof*3,0,1)*np.clip(gate[:,None]*1.6,0,1)-.004-.03*(prof<=0);base=z
    if ground:base=np.array([[ground(a,b) for a,b in zip(r1,r2)] for r1,r2 in zip(X,Y)])
    Z=Z+base;X=X+.03*(_fbm(X,Y,.07,3,seed+6)-.5)*prof;Y=Y+.03*(_fbm(X,Y,.07,3,seed+7)-.5)*prof
    ix=np.arange(ns*nu).reshape(ns,nu);ok=(gate[:-1]>.01)|(gate[1:]>.01);q=np.stack([ix[:-1,:-1],ix[:-1,1:],ix[1:,1:],ix[1:,:-1]],-1)[ok].reshape(-1,4);m=_snow_mat();ob=_mesh('CURB_SNOW',np.stack([X,Y,Z],-1).reshape(-1,3),q.tolist(),[m])
    top=np.clip((Z-base)/np.maximum(h[:,None],.03),0,1);ob.data.attributes.new('dirt','FLOAT','POINT').data.foreach_set('value',(np.clip((1-top)*.95-.12+.25*np.clip(U,0,1),0,1)*dirty).astype(np.float32).ravel())
    r=np.random.RandomState(seed+100);vs=[];fs=[];dv=[];n=int(S[-1]*26*chunks)
    ico=[(0,0,1),(.894,0,.447),(.276,.851,.447),(-.724,.526,.447),(-.724,-.526,.447),(.276,-.851,.447),(.724,.526,-.447),(-.276,.851,-.447),(-.894,0,-.447),(-.276,-.851,-.447),(.724,-.526,-.447),(0,0,-1)]
    tri=[(0,1,2),(0,2,3),(0,3,4),(0,4,5),(0,5,1),(1,6,2),(2,7,3),(3,8,4),(4,9,5),(5,10,1),(2,6,7),(3,7,8),(4,8,9),(5,9,10),(1,10,6),(6,11,7),(7,11,8),(8,11,9),(9,11,10),(10,11,6)]
    for _ in range(n):
        k=r.randint(ns)
        if gate[k]<.2:continue
        sz=.006+.034*r.rand()**4;u=w[k]*(.55+.9*r.rand()**1.6);a,b=px[k]+nxv[k]*u,py[k]+nyv[k]*u;zz=(ground(a,b) if ground else z)+sz*.35;c=len(vs);sc=r.uniform(.55,1.15,3)*sz;t=r.uniform(0,6.28)
        for v in ico:
            e=np.array(v)*sc*r.uniform(.72,1.15);vs.append((a+e[0]*math.cos(t)-e[1]*math.sin(t),b+e[0]*math.sin(t)+e[1]*math.cos(t),zz+e[2]));dv.append(r.rand()*.0+.35*dirty*(e[2]<0)+.1)
        fs+=[tuple(c+i for i in t3) for t3 in tri]
    if vs:
        oc=_mesh('CURB_CHUNKS',vs,fs,[m],smooth=False);oc.data.attributes.new('dirt','FLOAT','POINT').data.foreach_set('value',np.array(dv,np.float32))
    print('dress CURB_SNOW',len(q),'面，冰碴',len(vs)//12);return ob
def street_junk(which='door',seed=8):
    """render script"""
    G=_ground(('walk',));o=[];p=lambda n,x,y,rot,dz=0.:o.append(prop(n,(x,y,G(x,y)+dz),rot))
    if which in('door','all'):p('wooden_crate_02',-4.95,-1.35,(0,0,1.62));p('can_rusted',-4.62,-.62,(0,0,.7));p('cigarette_pack',-4.40,.62,(pi/2,0,.9),.012)
    if which in('curb','all'):p('old_tyre',-1.95,8.35,(pi/2+.05,.03,.4),.09);p('plastic_bottle_gallon',-1.80,7.55,(pi/2,0,1.1),.06);p('cigarette_pack',-1.72,3.35,(pi/2,0,2.2),.012)
    return o
def salt(count=9000,area=(-4.9,-1.6,-3.6,9.),seed=3):
    """render script"""
    r=np.random.RandomState(seed);x0,x1,y0,y1=area;n=count;x=r.uniform(x0,x1,n*4);y=r.uniform(y0,y1,n*4);k=_sm(_fbm(x,y,.7,3,8),.35,.7)*(.35+np.exp(-((x+4.6)**2+(y-2.4)**2)/3));i=np.flatnonzero(r.rand(n*4)<k)[:n];G=_ground(('walk',));vs=[];fs=[]
    for a in i:
        s=r.uniform(.0012,.0034)*(2 if r.rand()<.06 else 1);z=G(x[a],y[a])+s*.6;c=len(vs);t=r.uniform(0,1.6);cs,sn=math.cos(t)*s,math.sin(t)*s
        vs+=[(x[a]+cs,y[a]+sn,z),(x[a]-sn,y[a]+cs,z),(x[a]-cs,y[a]-sn,z),(x[a]+sn,y[a]-cs,z),(x[a],y[a],z+s*.8),(x[a],y[a],z-s*.8)];fs+=[(c+p,c+(p+1)%4,c+4) for p in range(4)]+[(c+(p+1)%4,c+p,c+5) for p in range(4)]
    return _mesh('SALT',vs,fs,[fx.mat('SALT',(.82,.84,.86),.35)],smooth=False)
def manhole_steam(frames,which=(0,1),density=.3,seed=11):
    """render script"""
    P=[(5.2,1.6,0.),(7.6,-5.2,0.),(2.9,-7.4,0.),(4.6,-15.6,0.)];o=[]
    for i in which:o+=fx.steam(P[i],frames,direction=(.1,.12,1),speed=.45,rise=.42,size=(.22,1.05),life=120,rate=9,density=density,color=(1,.97,.93),seed=seed+i,name=f'MANHOLE{i}')
    return o

def hearse_paint(drops=1.,frost=.35,strips=True,flow=0.,frames=None):
    """render script"""
    m=D.materials.get('H_paint')
    if not m:return
    b=fx.bsdf(m);nt=m.node_tree
    for k in('Base Color','Coat Weight','Roughness'):
        for l in list(b.inputs[k].links):nt.links.remove(l)
    for k,v in{'Base Color':(.0012,.0013,.0017,1),'Roughness':.2,'Specular IOR Level':.45,'Coat Weight':1,'Coat Roughness':.012,'Coat IOR':1.7}.items():b.inputs[k].default_value=v
    g=_G(nt);p=g.n('ShaderNodeTexCoord').outputs['Object'];geo=g.n('ShaderNodeNewGeometry');up=g.xyz(geo.outputs['Normal'])[2]
    pe=g.n('ShaderNodeBump');pe.inputs['Strength'].default_value=.05;pe.inputs['Distance'].default_value=.004;g.L.new(g.noise(p,9.,1.),pe.inputs['Height']);nn=pe.outputs[0]
    if drops:
        hs=None
        for sc,th in((62.,.30),(150.,.34)):
            v=g.n('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=sc;g.L.new(p,v.inputs['Vector']);r=g.xyz(v.outputs['Color'])[0];rad=g.m('MULTIPLY',g.m('MAXIMUM',g.m('SUBTRACT',r,.45),0.),th*1.8)
            q=g.m('DIVIDE',v.outputs['Distance'],g.m('MAXIMUM',rad,.001));dome=g.m('MULTIPLY',g.m('SQRT',g.m('MAXIMUM',g.m('SUBTRACT',1.,g.m('MULTIPLY',q,q)),0.)),g.m('DIVIDE',rad,sc));hs=dome if hs is None else g.m('ADD',hs,dome)
        gate=g.m('MULTIPLY',g.ss(g.noise(p,2.3,3.),.40,.60),drops);d=g.n('ShaderNodeBump');d.inputs['Strength'].default_value=1.;d.inputs['Distance'].default_value=.55;g.L.new(g.m('MULTIPLY',hs,gate),d.inputs['Height']);g.L.new(nn,d.inputs['Normal']);nn=d.outputs[0]
    g.L.new(nn,b.inputs['Coat Normal'])
    if frost:
        cr=g.noise(p,130.,6.,.75);f=g.m('MULTIPLY',g.m('MULTIPLY',g.ss(up,.55,.95),g.ss(g.noise(p,3.4,5.,.65),.36,.62)),g.m('MULTIPLY',g.ss(cr,.38,.62),frost))
        g.L.new(g.mix(f,(.0012,.0013,.0017),(.42,.47,.54)),b.inputs['Base Color']);g.L.new(g.m('SUBTRACT',1.,g.m('MULTIPLY',f,.85)),b.inputs['Coat Weight']);g.L.new(g.m('ADD',.2,g.m('MULTIPLY',f,.4)),b.inputs['Roughness'])
    if D.materials.get('H_landau'):fx.bsdf(D.materials['H_landau']).inputs['Roughness'].default_value=.3
    if strips:paint_lights(flow,frames)
def paint_lights(flow=0.,frames=None,k=1.):
    """render script"""
    vs=[];fs=[];mi=[];R=random.Random(4)
    def strip(a,b,w,m):
        a,b=V(a),V(b);u=(b-a).normalized().cross(V((1,0,0))).normalized()*w/2;c=len(vs);vs.extend([a-u,b-u,b+u,a+u]);fs.append((c,c+1,c+2,c+3));mi.append(m)
    strip((-4.4,-10,2.75),(-4.4,12,2.75),.10,0);strip((-4.4,-9,.62),(-4.4,11,.7),.035,1)
    for i in range(9):strip((-4.3,-8.2+i*2.6,.35),(-4.3,-6.8+i*2.6,3.3),.07,2 if i%2 else 1)
    ico=[V(q) for q in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];tri=((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))
    for row,(z,x,st) in enumerate(((1.02,-3.5,.23),(1.95,-3.9,.31),(3.1,-3.9,.27))):
        for i in range(int(20/st)):
            y=-9+i*st;c=len(vs);o=V((x,y,z+.11*abs(math.sin(y*1.45+row))+R.uniform(-.015,.015)));vs.extend(o+q*.022 for q in ico);fs.extend(tuple(c+j for j in t) for t in tri);mi.extend([3+i%4]*8)
    def gate(st):
        def f(g):
            q=g.n('ShaderNodeNewGeometry');a=g.n('ShaderNodeVectorMath',operation='SCALE');g.L.new(q.outputs['Incoming'],a.inputs[0]);g.L.new(g.n('ShaderNodeLightPath').outputs['Ray Length'],a.inputs['Scale'])
            b=g.n('ShaderNodeVectorMath',operation='ADD');g.L.new(q.outputs['Position'],b.inputs[0]);g.L.new(a.outputs[0],b.inputs[1]);X,Y,Z=g.xyz(b.outputs[0])
            return g.m('MULTIPLY',g.m('MULTIPLY',g.m('GREATER_THAN',X,-1.35),g.m('GREATER_THAN',Z,.22)),st)
        return f
    M=[_emis(f'PL{i}',c,1.,gate(s*k)) for i,(c,s) in enumerate((((1,.80,.52),5),((.62,.80,1),4),((1,.55,.2),6),((1,.04,.02),26),((.04,.9,.08),16),((.05,.16,1),34),((1,.5,.08),20)))]
    o=_rays(_mesh('PAINT_LIGHTS',vs,fs,M,mi,False),glossy=True)
    if flow and frames:fx.key(o,'location',[(1,-flow/2),(frames,flow/2)],1,'LINEAR')
    return o

def doorstep(chair=(-4.95,.15,.16),pail=(-4.72,3.3),butts=34,seed=6):
    """render script"""
    r=random.Random(seed);G=_ground(('walk',));out={}
    st=fx.mat('CHAIR_STEEL',(.16,.13,.10),.42,.55);b=fx.bsdf(st);g=_G(st.node_tree);p=g.n('ShaderNodeTexCoord').outputs['Object'];w=g.ss(g.noise(p,24.,7.,.7),.52,.62);g.L.new(g.mix(w,(.20,.17,.13),(.10,.045,.02)),b.inputs['Base Color']);g.L.new(g.m('ADD',.36,g.m('MULTIPLY',w,.45)),b.inputs['Roughness'])
    if chair:
        q=_B()
        for s in(-.205,.205):
            q.tube([(.24,s,.012),(.10,s,.27),(-.03,s,.5),(-.12,s*.97,.70),(-.155,s*.94,.80)],.0115);q.tube([(-.20,s*.9,.012),(.0,s*.9,.26),(.155,s*.9,.44)],.0105);q.tube([(.24,s*1.,.012),(.25,s,.0)],.015,1);q.tube([(-.20,s*.9,.012),(-.21,s*.9,0)],.014,1)
        q.tube([(.165,-.205,.15),(.165,.205,.15)],.008);q.tube([(-.105,-.185,.13),(-.105,.185,.13)],.008);q.tube([(-.155,-.193,.80),(-.163,-.1,.83),(-.163,.1,.83),(-.155,.193,.80)],.0115)
        q.slab((-.17,-.19,.452),(.20,-.20,.462),(.20,.20,.462),(-.17,.19,.452),.014,0,8,.012);q.slab((-.088,-.185,.63),(-.088,.185,.63),(-.155,.18,.80),(-.155,-.18,.80),.008,0,8,.012)
        o=q.make('DS_CHAIR',[st,fx.mat('CHAIR_RUBBER',(.02,.02,.02),.7)]);o.location=(chair[0],chair[1],G(chair[0],chair[1])+.002);o.rotation_euler=(0,0,chair[2]);out['chair']=o
    pa=[fx.mat('BUTT_PAPER',(.62,.59,.53),.8),fx.mat('BUTT_FILTER',(.48,.24,.08),.8),fx.mat('BUTT_ASH',(.03,.03,.03),.95)];q=_B()
    def butt(x,y,z,yaw,pit,L,flat=.75):
        d=V((math.cos(yaw)*math.cos(pit),math.sin(yaw)*math.cos(pit),math.sin(pit)));a=V((x,y,z));rr=.0038
        q.tube([a,a+d*.021],rr,1,7);q.tube([a+d*.021,a+d*(.021+L)+V((0,0,-.0008))],rr*.96,0,7);q.tube([a+d*(.021+L),a+d*(.025+L)],rr*.8,2,6)
    if pail:
        x,y=pail;z=G(x,y);k=_B();k.lathe([(0,.0),(.105,.0),(.108,.01),(.128,.27),(.136,.275),(.138,.282),(.134,.287),(.126,.28),(.121,.21)],(x,y,z),0,40);k.lathe([(.1225,.222),(.08,.229),(.04,.224),(0,.231)],(x,y,z),1,40)
        k.tube([(x+.135*math.cos(a),y+.02+.135*math.sin(a)*.3,z+.262-.13*math.sin(a)) for a in np.linspace(0,pi,14)],.0025,0,6)
        gv=fx.mat('PAIL_ZINC',(.36,.37,.38),.4,.85);sand=fx.mat('PAIL_SAND',(.17,.14,.105),.95);bb=fx.bsdf(sand);gg=_G(sand.node_tree);bp=gg.n('ShaderNodeBump');bp.inputs['Distance'].default_value=.004;gg.L.new(gg.noise(gg.pos(),160.,4.),bp.inputs['Height']);gg.L.new(bp.outputs[0],bb.inputs['Normal'])
        out['pail']=k.make('DS_PAIL',[gv,sand])
        for i in range(19):a,rr=r.uniform(0,6.28),.105*math.sqrt(r.random());butt(x+rr*math.cos(a),y+rr*math.sin(a),z+.262+r.uniform(-.006,.006),r.uniform(0,6.28),-r.uniform(.7,1.4),r.uniform(.006,.022))
    for i in range(butts):
        cx,cy,s=((pail or (-4.7,3.3))+(.38,)) if i%3==0 else (-4.55,2.2,.55) if i%3==1 else ((chair or (-4.95,.15,0))[0]+.45,(chair or (-4.95,.15,0))[1],.35)
        x,y=max(-5.0,cx+r.gauss(0,s*.6)),cy+r.gauss(0,s);butt(x,y,G(x,y)+.0042,r.uniform(0,6.28),r.uniform(-.02,.02),r.uniform(.004,.026))
    out['butts']=q.make('DS_BUTTS',pa)
    if chair:
        k=_B();x,y=chair[0]+.12,chair[1]-.42;k.lathe([(0,.002),(.0285,.002),(.029,.0),(.041,.105),(.0425,.107),(.043,.111),(.0415,.113),(.040,.108),(.029,.02),(0,.02)],(x,y,G(x,y)),0,32);k.lathe([(.034,.036),(.0392,.082)],(x,y,G(x,y)),1,32)
        out['cup']=k.make('DS_CUP',[fx.mat('CUP_PAPER',(.62,.60,.55),.55),fx.mat('CUP_BLUE',(.02,.09,.32),.5)])
    return out
def film_marks(amt=1.,seed=9):
    """render script"""
    o=D.objects.get('bldg_club')
    if not o:return
    k=[i for i,m in enumerate(o.data.materials) if m and m.name=='film'];iv=[]
    for p in o.data.polygons:
        if p.material_index in k and p.normal.x>.7:
            q=[o.matrix_world@o.data.vertices[i].co for i in p.vertices]
            if max(v.z for v in q)-min(v.z for v in q)>.6:iv.append((min(v.y for v in q),max(v.y for v in q),min(v.z for v in q),max(v.z for v in q),max(v.x for v in q)))
    if not iv:return
    iv.sort();P=[list(iv[0])]
    for a in iv[1:]:
        if a[0]-P[-1][1]<.03:P[-1][1]=max(P[-1][1],a[1]);P[-1][2]=min(P[-1][2],a[2]);P[-1][3]=max(P[-1][3],a[3]);P[-1][4]=max(P[-1][4],a[4])
        else:P.append(list(a))
    R=np.random.RandomState(seed);px=.0026
    for n,(y0,y1,z0,z1,x) in enumerate(P):
        if y1-y0<.25:continue
        w=int((y1-y0)/px);h=int((z1-z0)/px);Y,Z=np.meshgrid(y0+(np.arange(w)+.5)*px,z0+(np.arange(h)+.5)*px);G=np.zeros((h,w))
        def dab(cy,cz,a,b,rot,s):
            m=max(a,b)*1.4;i0,i1=max(0,int((cy-m-y0)/px)),min(w,int((cy+m-y0)/px)+1);j0,j1=max(0,int((cz-m-z0)/px)),min(h,int((cz+m-z0)/px)+1)
            if i0>=i1 or j0>=j1:return
            u=Y[j0:j1,i0:i1]-cy;v=Z[j0:j1,i0:i1]-cz;c,t=math.cos(rot),math.sin(rot);q=np.hypot((u*c+v*t)/a,(-u*t+v*c)/b);k=(1-_sm(q,.75,1.08))*(.75+.25*_sm(q,.4,.9))*s;G[j0:j1,i0:i1]=np.maximum(G[j0:j1,i0:i1],k)
        for _ in range(max(1,int((y1-y0)*2.2))):
            cy,cz=R.uniform(y0+.1,y1-.1),R.uniform(1.15,1.65);t=R.uniform(-.5,.5);s=R.uniform(.5,1);sd=R.choice((-1,1))
            at=lambda u,v:(cy+u*math.cos(t)-v*math.sin(t),cz+u*math.sin(t)+v*math.cos(t))
            dab(*at(.018*sd,-.012),.020,.036,t,s*.8);dab(*at(-.022*sd,.0),.017,.030,t,s*.7);dab(*at(0,.026),.038,.014,t,s*.8)
            for f,(u,l) in enumerate(((-.033,.068),(-.011,.080),(.012,.076),(.033,.060))):
                for r0,ln in((.55,.012),(.8,.011),(1.08,.013)):dab(*at(u*sd*(1+.35*r0),.028+l*r0*.92),.0078,ln,t-u*sd*4,s*R.uniform(.5,1))
            dab(*at(.056*sd,.018),.009,.020,t-sd*.8,s*.9)
        smear=_sm(_fbm(Y*1.+Z*.6,Z*2.2-Y*.5,.5,3,20+n),.55,.8)*(.5+.5*_vn(Y*.25+Z,Z*30+Y*9,.6,3))*.30
        dust=.10*_fbm(Y,Z,.35,5,30+n)*(1-_sm(Z,z0,z0+.7))
        g=G*(.55+.45*_fbm(Y,Z,.006,2,5));alpha=np.clip((g*.55+smear+dust)*amt,0,.8)
        e=np.minimum(np.minimum(Y-y0,y1-Y),np.minimum(Z-z0,z1-Z));ed=1-_sm(e+.05*(_vn(Y,Z,.3,41+n)-.5),.01,.085)
        rg=np.sin((np.where(np.minimum(Y-y0,y1-Y)<np.minimum(Z-z0,z1-Z),Z,Y)+.03*_vn(Y,Z,.09,7))*2*pi/.036);wr=ed*(.5+.5*rg)*_sm(_fbm(Y,Z,.35,2,50+n),.38,.62)
        for _ in range(int((y1-y0)*9)):
            cy,cz,r=R.uniform(y0,y1),R.uniform(z0,z1),R.uniform(.004,.014);i0,i1=max(0,int((cy-r-y0)/px)),min(w,int((cy+r-y0)/px)+1);j0,j1=max(0,int((cz-r-z0)/px)),min(h,int((cz+r-z0)/px)+1)
            wr[j0:j1,i0:i1]=np.maximum(wr[j0:j1,i0:i1],np.clip(1-((Y[j0:j1,i0:i1]-cy)**2+(Z[j0:j1,i0:i1]-cz)**2)/r**2,0,1)*.7)
        im=D.images.new(f'FILM{n}',w,h,float_buffer=False);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(np.stack([alpha,wr,_sm(wr,.02,.12),np.ones_like(wr)],-1).astype(np.float32).ravel());im.update();im.pack()
        m=D.materials.new(f'FILM_MARKS{n}');m.use_nodes=True;m.node_tree.nodes.clear();g=_G(m.node_tree);t=g.n('ShaderNodeTexImage');t.image=im;t.extension='EXTEND';g.L.new(g.n('ShaderNodeTexCoord').outputs['UV'],t.inputs[0]);s=g.n('ShaderNodeSeparateColor');g.L.new(t.outputs[0],s.inputs[0])
        def pr(base,ro,nm=None):
            b=g.n('ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(*base,1);b.inputs['Roughness'].default_value=ro
            if nm is not None:g.L.new(nm,b.inputs['Normal'])
            return b.outputs[0]
        bp=g.n('ShaderNodeBump');bp.inputs['Distance'].default_value=.006;g.L.new(s.outputs[1],bp.inputs['Height']);tr=g.n('ShaderNodeBsdfTransparent').outputs[0]
        def mx(f,a,b):
            q=g.n('ShaderNodeMixShader');g.L.new(f,q.inputs[0]);g.L.new(a,q.inputs[1]);g.L.new(b,q.inputs[2]);return q.outputs[0]
        g.L.new(mx(s.outputs[0],mx(s.outputs[2],tr,pr((.003,.003,.0035),.10,bp.outputs[0])),pr((.10,.095,.085),.42)),g.n('ShaderNodeOutputMaterial').inputs[0])
        ob=_mesh(f'FILM_MARKS{n}',[(x+.004,y0,z0),(x+.004,y1,z0),(x+.004,y1,z1),(x+.004,y0,z1)],[(0,1,2,3)],[m],smooth=False);uv=ob.data.uv_layers.new()
        for l,c in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):l.uv=c
        ob.visible_shadow=False

def shot(take,frames,**k):
    """render script"""
    on=lambda n:k.get(n,True)
    if on('grade'):grade()
    if on('night_sky'):night_sky()
    if on('lamp_glow'):lamp_glow()
    if on('wet_road'):wet_road()
    if on('twinkle'):twinkle(frames)
    if on('neon_flicker'):neon_flicker(frames)
    if on('tv_windows'):tv_windows()
    if on('film_marks'):film_marks()
    if on('doorstep'):doorstep()
    if on('asphalt'):asphalt((-1.3,2.6,-4.2,6.),.012)
    if on('sidewalk'):sidewalk((-5.,-1.6,-3.2,4.6),.012)
    if on('curb_snow'):
        for a in(((-1.36,3.5),(-1.36,9.5)),((-1.36,-9.),(-1.36,-3.3))):curb_snow(a)
    if on('street_junk'):street_junk('door')
    if take in('01-01','01-07') and on('manhole_steam'):manhole_steam(frames,(0,1) if take=='01-01' else (0,))
    if take in('01-01','01-04'):
        if on('salt'):salt()
        if on('hearse_paint'):hearse_paint()
